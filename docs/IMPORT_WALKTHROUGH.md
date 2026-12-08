# From Apple Health XML to PostgreSQL

Yes, VITALIQ parses the file and loads it into PostgreSQL. It splits that work into **staging** and **promotion**. Staging saves what Apple exported in a form PostgreSQL can inspect. Promotion decides what each record means and whether it adds anything to the published data. Both sets of tables are in the same local database.

## Follow the data

```mermaid
flowchart LR
    XML["Apple Health export.xml"] --> Parse["Validate and parse XML"]
    Parse --> Stage["Staging tables<br/>Raw fields and parent-child links"]
    Stage --> Normalize["Normalize values, units, times, and identities"]
    Normalize --> Compare["Compare with existing observations and revisions"]
    Compare --> Publish["Publish valid rows and run membership"]
    Compare --> Report["Count duplicates and rejected records"]
    Publish --> Report
    Migrate["Alembic migration files"] -.->|"Prepare table structure"| Stage
    Migrate -.->|"Prepare table structure"| Publish
```

### 1. Staging saves the export as rows

Apple's XML might contain this synthetic record:

```xml
<Record type="HKQuantityTypeIdentifierOxygenSaturation"
        sourceName="Example Watch" unit="%" value="0.975"
        startDate="2026-12-08 08:00:00 +0530"
        endDate="2026-12-08 08:00:00 +0530"/>
```

The parser saves the record's attributes as JSON in `staged_element`. It also records the run ID, the element's position in the file, and its parent position if it belongs to a workout or another staged element. At this point the value is still the original text `"0.975"`.

The file hash identifies the exact XML bytes. Stage the same bytes twice and the CLI can return the existing successful run ID. Two XML files with different bytes can still contain the same measurements. Promotion checks that separately.

### 2. Normalization gives each record a consistent meaning

The normalizer uses a list of supported measurement types and their export units. Here is what comes out of the example above.

| Field | Apple export | Published representation |
|---|---|---|
| Measurement | Oxygen saturation, `"0.975"` with unit `%` | Original value and unit retained. Canonical value `"97.5"` in percentage points. |
| Start time | `2026-12-08 08:00:00 +0530` | `2026-12-08 02:30:00 UTC`, with the supplied offset saved separately as `330` minutes. |
| Source | `Example Watch` | A reference to a source row identified by the export source name and optional device. |

Keeping both forms lets you compare normalized readings and still inspect the original export value. The rules depend on the type. Distance can convert from kilometers to meters. A sleep stage keeps a category such as `HKCategoryValueSleepAnalysisAsleepREM`. A numeric zero stays zero. Missing values and unsupported units produce rejection codes and remain available in staging.

### 3. Promotion decides what to publish

A **run ID** identifies a staging session. An **observation** identifies one logical sample. A **revision** stores one version of that sample. The same observation can appear in several runs.

| What a later export contains | What promotion does |
|---|---|
| The same heart-rate sample, now spelled `70.0` instead of `70`, with matching source, times, and other revision fields | Reuses the existing observation and revision. Records that the later run also contained it. |
| A reading at the same time from a different source | Stores a separate observation. The source is part of the identity. |
| The same valid source-scoped sync ID, with a higher sync version changing the value from `70` to `72` at the same interval | Keeps one observation with two revisions, so both values remain traceable. |
| A heart-rate record with an unsupported export unit | Adds an `unsupported_unit` rejection to the report. The staged record remains available for inspection. |

When Apple supplies a usable sync ID and version, VITALIQ uses them to recognize revisions. Otherwise it derives an identity from the source, measurement type, UTC interval, and normalized measurement. Without a sync ID, a different value at the same time can be a separate sample. The importer has no reliable evidence that it replaces the earlier value.

## What goes into each table

```mermaid
flowchart TD
    F["import_file<br/>XML hash"] --> R["import_run<br/>Staging status"]
    R --> S["staged_element<br/>Original attributes"]
    R --> P["promotion_attempt<br/>Publication status and report"]
    R --> M["import_run_member<br/>Rows found in this run"]
    M --> V["observation_revision<br/>Raw and canonical values"]
    M --> W["workout"]
    M --> A["activity_summary"]
    V --> O["observation<br/>Logical identity and interval"]
    O --> SRC["source<br/>Source name and device"]
    O -.->|"Optional workout association"| W
    W --> C["workout_child<br/>Events, statistics, and other details"]
```

Promotion writes the published rows, run membership, and success report in one transaction. If publication fails before it commits, PostgreSQL rolls back those writes together. The staged rows and earlier published data are still there. A failed attempt can be recorded separately so you can retry the same staging run.

## Where Alembic fits

**PostgreSQL stores the data. Alembic applies versioned changes to the structure of the database.** A migration might create a table, add an index, or add a rule such as allowing only one successful promotion per staging run.

The repository has a latest migration revision called **head**. The database records which revision it has applied in `alembic_version`. Here is what each command does for a database still at the Epic 3 staging revision.

| Command | Effect |
|---|---|
| `python -m alembic -c backend/alembic.ini current` | Reads the installed revision. Epic 3 staging used `02170c3a3f96`. |
| `python -m alembic -c backend/alembic.ini upgrade head` | Applies the pending migrations. In this case it adds `promotion_attempt` and a staged parent lookup index, then records revision `7939627f88f1`. Your existing staging run stays in place. |
| `python -m backend.app.ingestion --promote-run 1` | Reads the already-staged run `1` and publishes eligible data. |

The error `schema_revision_mismatch` means the CLI checked the configured database and found a revision different from the repository's head. It stopped before promotion began. Confirm that the configured database is the one where you staged run `1` before applying migrations.

## Read a promotion report

Suppose run `1` stages two equivalent heart-rate records and one heart-rate record with an unsupported unit. An excerpt from the first promotion report would look like this:

```json
{
  "run_id": 1,
  "attempt_id": 1,
  "status": "succeeded",
  "reused": false,
  "counts": {
    "staged": 3,
    "accepted": 1,
    "duplicates": 1,
    "rejected": 1,
    "new_observations": 1
  },
  "reasons": {
    "unsupported_unit": 1
  }
}
```

`succeeded` means that the valid rows and report were committed. The report still accounts for the duplicate and rejected records. If you promote run `1` again, `reused` becomes `true` and the counts describe the original successful attempt. The retry adds zero observations.

To see both sides in pgAdmin, run these read-only queries against the same database:

```sql
SELECT run_id, kind, count(*) AS staged_rows
FROM staged_element
WHERE run_id = 1
GROUP BY run_id, kind
ORDER BY kind;

SELECT id AS attempt_id, status, report
FROM promotion_attempt
WHERE run_id = 1
ORDER BY id;
```

The first query includes staged child rows such as metadata. The report's `staged` counter includes records, workouts, and activity summaries, with child metadata counted through its parent. [Exact report field definitions](DATA_DICTIONARY.md#atomic-promotion--vtl-e04-t002)
