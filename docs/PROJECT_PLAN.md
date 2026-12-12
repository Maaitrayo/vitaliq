# VITALIQ implementation roadmap

**Roadmap · updated 2026-12-12 · 16 sequential epics · 32 tasks · 22 subtasks · implementation 25/44 (56.8%).**

VITALIQ is a personal, local-first web application for understanding changes in sleep, recovery, cardiovascular fitness and activity from an iPhone and Apple Watch. The first useful interaction is a morning check. The owner exports Health data on the iPhone, finishes placing the extracted `apple_health_export` folder in `data/inbox/apple-health/` on the Windows laptop, starts VITALIQ and opens the dashboard. The dashboard shows which export succeeded, what period it covers, and how recent observations compare with personal history. The owner can inspect the evidence behind a summary.

## Starting point and data evidence

The repository on `main` tracked an initial README and .gitignore at `f69b269`. Before planning, .gitignore already had local changes and the planning brief was untracked. No application source, project dependencies, migrations, tests, prior roadmap or local settings file was present. Existing ignore rules cover the inbox, processed data, database, reports, ZIP, export.xml and private environment files. Preserve the owner's work when baselining planning on main.

An expanded export already exists. Its primary XML is 601,666,490 bytes with 1,269,736 direct records, 49 direct record types, 1,342 workouts and 774 activity summaries across a 778-day span of dated records/workouts. The XML parsed to completion locally. Sleep stages, SDNN, fitness estimates, training effort and zone structures make several requested analyses feasible. Source overlap, incomplete coverage and missing in-bed classifications limit others. Per-type counts, units, days, structure and exclusions are in the [data dictionary](DATA_DICTIONARY.md).

## Requirements and architecture

| Product requirement | Planned result | Epic |
|---|---|---|
| Data management | Morning intake, validation, history, repeat imports, missing categories, previous successful snapshot | E03–E06 |
| Daily overview | A unified morning dashboard for recovery, sleep, training and activity, with plain-language comparisons, freshness and drill-down | E06, E10, E12–E13, E14 |
| Cardiovascular | HR, resting/walking HR, SDNN, zone and VO₂ estimates with units, coverage and prior baselines | E07 |
| Sleep | Nightly duration, stages, timing, awakenings where observed, consistency, conditional debt and efficiency | E08 |
| Activity | Steps, distance, energy, exercise, standing, workouts and weekly/monthly summaries | E09 |
| Readiness and training | Explainable recovery components, qualified overnight vitals, one readiness score if validated and approved, and interactive load comparisons | E10, E12–E13 |
| History | Weekly/monthly/yearly trends, personal departures and explicitly exploratory lagged associations | E11 |
| AI intelligence | Deterministic local summary and optional provider-independent synthesis with evidence references and links to interactive charts | E14 |
| Local operation | Trustworthy laptop startup, restore and private Wi-Fi access on iPhone and iPad | E15–E16 |

**Confirmed by the owner.** One Windows laptop runs a Next.js/TypeScript App Router dashboard with Tailwind, shadcn/ui, Recharts and Lucide React. A Python/FastAPI backend uses Pydantic, SQLAlchemy, Pandas, NumPy and lxml. Conda manages the named `vitaliq` environment. PostgreSQL stores app data. Alembic manages reviewed migrations. Local storage and deterministic analytics cover the core product. Mobile Safari uses the responsive web interface. Installation belongs to the owner.

**Proposed implementation.** A single local ingestion process and a single backend codebase share the data model. Starting the app queues completed inbox files for processing by one worker. The browser sees progress via the API, with the last successful snapshot available throughout. Keep a local-only intake entry point for retry. The frontend calls same-origin routes. Backend and database listen on loopback. Enable a single authenticated HTTPS entry point for home Wi-Fi only after security verification. Avoid cloud storage, telemetry of private data, hosted fonts, GPU inference and third-party chart requests.

**Quality requirements.** Use bounded memory, atomic promotion, stable sample identities, typed responses and explicit units, time zones, coverage and provenance. Every metric must distinguish missing from zero. Every derived score requires a versioned formula, assumptions, limitations and confidence. Every chart needs an accessible text equivalent. Production records, measurements, precise timestamps and free text stay out of Git, logs, fixtures and external services. Use synthetic fixtures for automated tests. Never delete inputs or apply destructive migrations without explicit approval.

### Proposed repository layout

| Future path | Purpose |
|---|---|
| apps/dashboard/{app,components,lib,public} | App Router routes, accessible components, typed fetches, local assets. Add hooks when reused |
| backend/app/{api,core,models,schemas,services} | HTTP contracts, settings, SQLAlchemy entities, validation and orchestration |
| backend/app/{ingestion,analytics,readiness} | Input handling, repeatable domain calculations, explainable recovery logic |
| backend/alembic, tests, scripts | Reviewed migrations, synthetic regression suite and Windows startup |
| data/inbox/apple-health, data/processed, data/reports | Immutable originals, optional temporary staging artifacts and private aggregate reports |
| Native PostgreSQL service | Managed cluster data directory outside the Git checkout. Keep any database dumps in an ignored private location |
| docs, environment.yml | Persistent planning, evidence, decisions and owner-run Conda specification |

Create paths in the epic that needs them. The existing export stays in place. Exact package targets, PostgreSQL configuration and owner commands are in the [environment audit](ENVIRONMENT_AUDIT.md).

## Feasibility, risks and decisions still needed

| Issue | Design decision, evidence and verification |
|---|---|
| Large XML on 16 GB RAM | Reading one input stream already sufficed for the inventory. Use bounded parser state plus one write batch. Clearing completed siblings matters with lxml. Stream the expanded primary XML directly. Initial engineering target is under 1 GiB peak importer working set at the current scale. Measure peak RSS and wall time on the i5 at E03. [lxml parsing](https://lxml.de/parsing.html) |
| Storage and growth | Existing extracted input occupies 1.10 GB decimal. Budget several additional GB for tables, indexes, staging, WAL and a restoreable backup. Start with a provisional 5 GiB free beyond preserved inputs on the relevant volumes, measure actual peak plus margin, and revise before further imports. Preserve supplied export folders. No GPU capacity dependency |
| Repeated cumulative exports | File hashes catch byte-identical inputs only. Source-scoped identities, normalized fingerprints, revisions and per-run membership address partial overlap. Benchmark indexed set operations and queries before introducing partitions, caches or services |
| Normalization | Keep source value/unit and offset alongside canonical quantity and instant. Separate categories, dates and duration. Test overlap priority, overnight sleep and workout child links. Avoid summing watch and phone blindly |
| Data integrity | Stage by run with bounded writes. Publish transactionally. Keep error codes and attempt history after rollback. A review of Alembic-generated SQL precedes migration. Test on isolated PostgreSQL. [Alembic migration review](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) |
| UI and performance | Use server-side date filters/pagination and daily aggregates. Send chart-ready time bins to Safari. Capture render/interaction and query timings at real cardinalities before adding materialized summaries |
| Scientific limits | Sampling is irregular, fitness and sleep stages are estimates, in-bed data is absent, and device use changes over time. Use within-person comparisons, sample counts, minimum coverage and suppression. Show sleep debt only with a confirmed target. A descriptive recovery panel is feasible before a composite score |
| Privacy and network | Restrict data and credentials to the owner's Windows account. No internet-facing endpoint. Use single-owner authentication and trusted TLS on private Wi-Fi. Verify reachable ports on physical devices. Keep API keys backend-only and external AI disabled by default |
| AI feasibility | Local templates require no model and are sufficient for a daily summary. Evaluate Gemini and OpenAI on the same synthetic evidence. Validate output against computed facts and measure cost. Model terms may preclude the personal use case even with consent. See [decision log](DECISIONS.md) |
| Test strategy | Pytest for calculations, XML intake, failure paths and PostgreSQL integration. TypeScript/build checks plus Playwright for UI workflows. Synthetic cohorts cover DST, overlaps, sparse wear, missingness and revisions. Local private acceptance checks retain aggregate outcomes only |

**Owner inputs by gate.** Before E01, approve the roadmap and the owner-run setup workflow. During E01, verify PostgreSQL admin access locally, app/test credentials and disk headroom. For E03, supply the extracted Apple Health folder in the ignored inbox. Before analytics sign-off, choose reporting time zone/travel policy, sleep target if desired and a policy for conflicting sources. E14 needs a provider-eligibility and data-sharing decision only if external AI is desired. E16 needs access to the home Wi-Fi, iPhone and iPad.

**Deferred scope.** Native iOS, background HealthKit sync, cloud hosting, multi-user sharing, raw ECG interpretation, route maps, diagnostic or overtraining-risk prediction, and reconstruction of vendor algorithms. Continuous all-day strain, live training targets, and a habit journal are separate product decisions. The current source is the Apple Health export. A direct WHOOP connection would require a separate data-source decision. E12 owns score feasibility and the publication decision. Local model inference requires its own feasibility decision. The morning file-drop workflow remains the release target.

## Epic index

Each branch starts at updated `main` after the preceding approved PR has merged. Open one PR from the named branch back to `main`. The owner explicitly accepts the epic and authorizes the next one before its branch opens.

Follow the table from top to bottom. E11 establishes date-aligned history and personal comparisons. E12 qualifies the vitals and settles the score contract. E13 builds the dashboard and interactive training charts from that evidence. E14 adds summaries and optional AI chart links. E15 verifies the integrated local workflow and E16 packages it for private use. Epic IDs and branch names through E11 are retained.

| ID | Epic | Branch | Status |
|---|---|---|---|
| VTL-E01 | Environment and repository foundation | `epic/vtl-e01-foundation` | COMPLETED |
| VTL-E02 | Database and backend foundation | `epic/vtl-e02-database-backend` | COMPLETED |
| VTL-E03 | Export inspection and streaming intake | `epic/vtl-e03-export-intake` | COMPLETED |
| VTL-E04 | Normalization and import management | `epic/vtl-e04-import-management` | COMPLETED |
| VTL-E05 | Data access and local APIs | `epic/vtl-e05-data-api` | COMPLETED |
| VTL-E06 | Responsive overview and design system | `epic/vtl-e06-dashboard-foundation` | COMPLETED |
| VTL-E07 | Heart and cardiovascular analytics | `epic/vtl-e07-heart` | COMPLETED |
| VTL-E08 | Sleep analytics | `epic/vtl-e08-sleep` | COMPLETED |
| VTL-E09 | Activity and workouts | `epic/vtl-e09-activity-workouts` | COMPLETED |
| VTL-E10 | Recovery, readiness and training load | `epic/vtl-e10-recovery-load` | IN_PROGRESS |
| VTL-E11 | Long-term trends and associations | `epic/vtl-e11-trends` | LOCKED |
| VTL-E12 | Overnight vitals and recovery readiness | `epic/vtl-e12-vitals-readiness` | LOCKED |
| VTL-E13 | Unified dashboard and interactive training charts | `epic/vtl-e13-unified-dashboard` | LOCKED |
| VTL-E14 | Optional AI health intelligence | `epic/vtl-e14-optional-ai` | LOCKED |
| VTL-E15 | Privacy, reliability and system verification | `epic/vtl-e15-reliability` | LOCKED |
| VTL-E16 | Windows release and private Wi-Fi access | `epic/vtl-e16-local-release` | LOCKED |

## Work packages

Each task inherits its epic branch, privacy constraints and entry gate. Its test and documentation rows are required acceptance evidence. Subtasks inherit their parent task's criteria. A task without separately listed subtasks is a single verifiable unit.

### VTL-E01 · Environment and repository foundation

| Epic metadata | Review contract |
|---|---|
| Objective | Make the laptop a reproducible development host. |
| Description and technical scope | Owner setup covers both runtimes, PostgreSQL, package resolution and Git boundaries. |
| Business value | Future sessions can reproduce a working system without risking personal files. |
| Dependency | Owner approval of this roadmap |
| Entry criteria | Approved planning baseline available on main. Owner authorizes E01 setup. |
| Exit criteria | All E01 checks pass on Windows, including authenticated SQLAlchemy access. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `COMPLETED` |

#### VTL-E01-T001 · Verify prerequisites and protect the inbox

Repeat the environment audit with the owner and reconcile existing work before setup.

| Task contract | Details |
|---|---|
| Implementation | Check executables by absolute path, service status, available disk and protected paths. Preserve the existing ignore edits and planning prompt. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | docs/ENVIRONMENT_AUDIT.md, .gitignore |
| Acceptance | Every mandatory item has evidence or a named remediation in T002. Tracked-file listing excludes the export and secrets. |
| Tests | Run git check-ignore on ZIP, expanded files, reports and .env variants. Check git ls-files and the audited tool versions. |
| Documentation | Record detected versions, patch decisions and outstanding access checks. |
| Status | `COMPLETED` |

- `VTL-E01-T001-S01` · `COMPLETED` · Verify the Git baseline and ignore coverage with synthetic paths.
- `VTL-E01-T001-S02` · `COMPLETED` · Verify runtime locations, PostgreSQL listener and available disk.

#### VTL-E01-T002 · Resolve dependencies and verify the project environment

Give the owner reproducible inputs and verify their installation before writing product code.

| Task contract | Details |
|---|---|
| Implementation | Owner creates vitaliq from environment.yml, installs dashboard dependencies and provisions app/test databases. Capture a reviewed win-64 resolution and npm lock. |
| Dependencies | VTL-E01-T001 verified and current epic open |
| Expected files or modules | environment.yml, apps/dashboard/package{,-lock}.json, docs/ENVIRONMENT_AUDIT.md |
| Acceptance | Fresh project installs resolve, all imports pass, app and test credentials reach the intended databases, and the Windows package versions are recorded. |
| Tests | Run the audit smoke commands, npm ci from the lock and select current_database() through SQLAlchemy for both targets. |
| Documentation | Record commands, test database safeguard, disk budget and sanitized verification results. |
| Status | `COMPLETED` |

- `VTL-E01-T002-S01` · `COMPLETED` · Resolve and verify the named Conda environment.
- `VTL-E01-T002-S02` · `COMPLETED` · Resolve the frontend package set and replay the lockfile.
- `VTL-E01-T002-S03` · `COMPLETED` · Verify isolated database ownership and authenticated connectivity with the owner.

### VTL-E02 · Database and backend foundation

| Epic metadata | Review contract |
|---|---|
| Objective | Establish the typed API process and the persistent data model. |
| Description and technical scope | Define observation identity, workout associations, import lineage and reviewed migrations. |
| Business value | Later imports can be replayed and traced to their source without losing data. |
| Dependency | VTL-E01 completed, explicitly approved and merged into main |
| Entry criteria | Verified E01 dependency and connectivity evidence. |
| Exit criteria | A fresh test database migrates to head and the backend answers a local readiness probe. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `COMPLETED` (owner approved on 2026-12-08, merged into `main` in PR #2 at `ff9f59d`) |

#### VTL-E02-T001 · Define the storage contract and migration

Translate the observed hierarchy into relational keys, times, units and lineage.

| Task contract | Details |
|---|---|
| Implementation | Create SQLAlchemy models, Alembic baseline, uniqueness constraints and metric/time indexes. Distinguish file identity, import attempts, logical samples and revisions. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/models, backend/alembic, docs/DATA_DICTIONARY.md |
| Acceptance | Schema can link a nested effort to a workout and distinguish separate sources, repeat attempts and superseded observations. |
| Tests | Migrate an empty test database, exercise constraints, verify revision head and perform migration replay in a disposable database. |
| Documentation | Map fields, nullability, identity and migration recovery. |
| Status | `COMPLETED` |

#### VTL-E02-T002 · Start the local API with checked configuration

Expose a lightweight service health contract for later UI and operator checks.

| Task contract | Details |
|---|---|
| Implementation | Pydantic settings validate environment values. Scope SQLAlchemy sessions per request and roll back on failure. Expose /health and /ready on loopback. |
| Dependencies | VTL-E02-T001 verified and current epic open |
| Expected files or modules | backend/app/main.py, backend/app/core, backend/app/api |
| Acceptance | Liveness is independent of database health. Readiness fails cleanly for unavailable DB or unexpected schema revision. |
| Tests | Test startup, successful SELECT, failed connection and redacted error responses. |
| Documentation | Document local launch, port, environment variables and health responses. |
| Status | `COMPLETED` |

### VTL-E03 · Export inspection and streaming intake

| Epic metadata | Review contract |
|---|---|
| Objective | Accept the morning export safely and preserve the original. |
| Description and technical scope | Inspect the supplied expanded export and stage recognized objects from its primary XML with bounded memory. ZIP intake is out of scope. |
| Business value | A large export can be read on the laptop while preserving its provenance and excluding private sidecars. |
| Dependency | VTL-E02 completed, explicitly approved and merged into main |
| Entry criteria | Schema available and owner supplies the extracted Apple Health folder locally. |
| Exit criteria | Expanded export inspection and local benchmark recorded. Staging completes or fails without publishing partial data. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `COMPLETED` (owner approved and PR #3 merged at `c1c836b`) |

#### VTL-E03-T001 · Qualify expanded XML input

Inspect the fresh expanded export and compare aggregate structure with the December 5 inventory before implementing the reader.

| Task contract | Details |
|---|---|
| Implementation | Inspect the primary XML in each dated export folder locally. Require a nonempty regular `export.xml` directly inside the selected folder under `data/inbox/apple-health/`, with a provisional 2 GiB ceiling. Check file identity, size and modification time across the read. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | docs/DATA_DICTIONARY.md, backend/app/ingestion |
| Acceptance | The primary XML at the fixed path is selected for streaming. Source remains read-only. CDA, ECG, profile and location payloads are excluded. |
| Tests | Use synthetic fixtures for a valid folder, a missing primary XML, sidecar exclusion, a path outside the inbox, and an unstable or oversized XML. Check primary XML size and hash locally before and after inspection. |
| Documentation | Record aggregate XML characteristics and the chosen input limits. |
| Status | `COMPLETED` |

- `VTL-E03-T001-S01` · `COMPLETED` · Developer approved on 2026-12-08. Both XML scans completed with matching pre- and post-scan fingerprints, and December 5 matched the recorded baseline. [Aggregate comparison](DATA_DICTIONARY.md#expanded-export-comparison--vtl-e03-t001-s01--2026-12-08).
- `VTL-E03-T001-S02` · `COMPLETED` · Developer approved on 2026-12-08. Seven tests passed, one Windows symlink test was skipped, and both local scans reproduced the S01 results.

#### VTL-E03-T002 · Stream and stage an import attempt

Make startup process a newly placed export while keeping ingestion on the laptop.

| Task contract | Details |
|---|---|
| Implementation | Use one local intake entry point for manual retry and synchronous, opt-in `--serve` startup. Hash complete input, stream XML in batches of up to 1,000 elements with lxml, clear processed siblings, reject entity declarations, and disable external DTD loading and network access. Keep recognized parent-child context in run-scoped PostgreSQL staging. |
| Dependencies | VTL-E03-T001 verified and current epic open |
| Expected files or modules | backend/app/ingestion, backend/app/services, tests/ingestion |
| Acceptance | Records, summaries and workouts reconcile to input counts. Interrupted or malformed files leave an identifiable failed attempt. One worker processes each file at a time. |
| Tests | Benchmark elapsed time, peak working set and disk growth for the full local input. Test interrupted streams, internal Apple DTD declarations, external references, unknown tags and nested efforts using synthetic inputs. |
| Documentation | Document staging lifecycle, memory budget, exclusions and safe error codes. |
| Status | `COMPLETED`. The developer accepted the synchronous startup delay on 2026-12-08. Twenty regression tests passed. The December 8 benchmark matched all expected top-level counts in 283.92 s with 92.9 MiB peak importer working set and 836.1 MiB staging relation growth. |

### VTL-E04 · Normalization and import management

| Epic metadata | Review contract |
|---|---|
| Objective | Publish an accurate, repeatable snapshot. |
| Description and technical scope | Normalize source observations and reconcile overlapping exports, corrections and simultaneous imports. |
| Business value | The next morning’s import can add new history without inflating yesterday's totals. |
| Dependency | VTL-E03 completed, explicitly approved and merged into main |
| Entry criteria | E03 staging contract and counts available. |
| Exit criteria | Replay, failure, concurrency and overlapping-export checks pass. Previous committed data remains readable. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `COMPLETED`. Both tasks are complete. PR #4 merged into `main` at `b1935bc`. |

#### VTL-E04-T001 · Normalize measurements and identities

Make units and source times comparable while retaining their original meaning.

| Task contract | Details |
|---|---|
| Implementation | Map only verified type/unit combinations. Store original value/unit, canonical value, source identity, UTC time and supplied offset. Prefer source-scoped sync IDs/version where valid. Otherwise use a versioned canonical fingerprint and handle ambiguous collisions explicitly. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/ingestion, backend/app/models, docs/DATA_DICTIONARY.md |
| Acceptance | Unknown units and conflicts remain countable with reasons. Null, categorical values and genuine zero stay distinct. |
| Tests | Table-driven synthetic cases for percent conventions, DST, differing sources, identical time/different value, sync revisions and missing metadata. |
| Documentation | Publish identity, conversion and quarantine rules. |
| Status | `COMPLETED`. The full suite passed 47 tests with two skips. The developer approved T001 on 2026-12-08. |

#### VTL-E04-T002 · Promote validated runs atomically

Support exact replay, overlapping exports and reports without hiding legitimate revisions.

| Task contract | Details |
|---|---|
| Implementation | Serialize promotion, constrain identities in PostgreSQL, compare nested effort links, upsert in one transaction and record per-run reconciliation. Keep failed attempt history outside rollback. Absence from a later export is insufficient evidence for deletion. |
| Dependencies | VTL-E04-T001 verified and current epic open |
| Expected files or modules | backend/app/services, backend/app/ingestion, tests/integration |
| Acceptance | Repeated input adds zero logical samples. Overlap adds only new observations or revisions. A failed or concurrent run never exposes a mixed snapshot. |
| Tests | Test identical XML replay, XML with different bytes but equivalent records, partial overlap, revised records, injected failures and simultaneous imports. Reconcile staged, accepted, linked, duplicate and rejected counts. |
| Documentation | Document retry semantics, report codes, coverage and recovery procedure. |
| Status | `COMPLETED`. The full suite passed 56 tests with two skips. The developer confirmed the corrected local rebuild and signed off on 2026-12-08. |

### VTL-E05 · Data access and local APIs

| Epic metadata | Review contract |
|---|---|
| Objective | Give the dashboard a small, stable read contract. |
| Description and technical scope | Define typed import history, validation, coverage and date-bounded observation queries. |
| Business value | Every view can explain the age, provenance and coverage of its data. |
| Dependency | VTL-E04 completed, explicitly approved and merged into main |
| Entry criteria | Committed import and validation contracts available. |
| Exit criteria | Validated APIs return bounded, documented responses for complete, partial and empty histories. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `COMPLETED`. Both tasks are complete and PR #5 merged into `main` at `d7eb664`. |

#### VTL-E05-T001 · Expose import status and coverage

Show whether a morning export is processing, current, stale or failed.

| Task contract | Details |
|---|---|
| Implementation | Expose paged import runs, per-category counts, newest successful import and sanitized validation summaries. Restrict selection to server-assigned identifiers. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/api/imports, backend/app/schemas |
| Acceptance | Clients can distinguish latest attempt from last successful data and see unsupported categories. |
| Tests | Contract tests cover failed latest attempt, empty history, pagination bounds and sanitized errors. |
| Documentation | OpenAPI includes synthetic empty-history and run-detail examples. |
| Status | `COMPLETED`. The developer verified the local API against the existing imports and signed off on 2026-12-09. |

`GET /imports` returns up to 20 runs by default and accepts limits from 1 to 100. Pass the returned `next_before_id` as `before_id` to fetch older runs. Each page includes the global latest attempt and latest successful publication. Clients can use the publication's finish time to assess freshness.

`GET /imports/{run_id}` returns top-level staged counts by category once staging succeeds, plus allowlisted issue and promotion counts. Unsupported measurements are represented by the `unsupported_type` count. Missing runs return 404, invalid parameters return 422, and database errors return 503. Import responses use `Cache-Control: no-store`.

#### VTL-E05-T002 · Expose metric and overview query contracts

Serve date ranges and local-day buckets consistently across modules.

| Task contract | Details |
|---|---|
| Implementation | Define typed metric metadata and null-reason/coverage envelope. Use parameterized bounded queries indexed on type and date. Extend the same contract as analytics become available. |
| Dependencies | VTL-E05-T001 verified and current epic open |
| Expected files or modules | backend/app/api, backend/app/services, tests/api |
| Acceptance | Valid date windows return predictable ordering, units and coverage. Invalid bounds receive explicit validation errors. |
| Tests | Exercise empty, sparse, multi-source and timezone-boundary responses. Inspect query plan on representative volume. |
| Documentation | Versioned routes and synthetic examples are available in OpenAPI. See the date and pagination contract below. |
| Status | `COMPLETED`. The developer checked observation pagination, overview coverage, and the empty sleep-goal response against the local imports and signed off on 2026-12-09. |

- `GET /api/v1/metrics` lists supported metric IDs, value kinds, and canonical units. Numeric measurements use exact decimal strings in responses. Categorical measurements use string tokens with a null unit.
- `GET /api/v1/metrics/{metric_id}/observations` returns the highest published revision per observation in ascending `(start_at, id)` order. It defaults to 100 samples and accepts limits from 1 to 500. Keep the metric and date window fixed across pages. Pass `next_cursor.start_at` and `next_cursor.id` as `after_start_at` and `after_id`. A null cursor marks the last page.
- `GET /api/v1/overview` takes up to eight repeated `metric_id` parameters and returns one coverage bucket per metric per local day. A day with no samples has count zero and reason `no_observations`. A measured zero counts as a sample. Counts include all sources without inferring wear time or summing measurement values.
- Both data endpoints require `start_date`, `end_date`, and an IANA `timezone`. Windows span 1–31 local days. The start is inclusive and the end exclusive. Each sample belongs to the local day of its start instant, including across daylight-saving changes. The window does not split intervals across days.

### VTL-E06 · Responsive overview and design system

| Epic metadata | Review contract |
|---|---|
| Objective | Make the morning workflow usable on all three screen sizes. |
| Description and technical scope | Build the dark Next.js shell, import status and capability-aware overview with typed API access. |
| Business value | The owner can tell at a glance what imported successfully and which cards have evidence. |
| Dependency | VTL-E05 completed, explicitly approved and merged into main |
| Entry criteria | E05 OpenAPI contracts available with synthetic cases. |
| Exit criteria | Responsive overview and data-management view pass keyboard, contrast and viewport checks. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `COMPLETED`. Both tasks were approved and PR #6 merged into `main` at `fe6e15d`. |

#### VTL-E06-T001 · Build the responsive application shell

Create the graphite/teal layout, abstract geometric mark and accessible navigation.

| Task contract | Details |
|---|---|
| Implementation | Use App Router, TypeScript, Tailwind, local shadcn components and Lucide. Keep data requests same-origin through the UI server, with private responses excluded from shared caches. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | apps/dashboard/app, components, lib |
| Acceptance | Desktop, iPhone and iPad layouts retain focus visibility, labels and usable touch targets. |
| Tests | Playwright at three viewports, keyboard navigation, loading/error paths and a contrast check. |
| Documentation | [Dashboard shell](DASHBOARD_DESIGN.md) records tokens, routes, breakpoints and local asset policy. |
| Status | `COMPLETED`. The developer checked the local dashboard and readiness recheck, then signed off on 2026-12-09. |

#### VTL-E06-T002 · Connect overview and import management

Show today's data availability, import time, status, report and coverage. Add heart, sleep, activity and recovery cards as their epics land.

| Task contract | Details |
|---|---|
| Implementation | Use E05 contracts and typed error/empty states. Keep previous successful snapshot accessible while a new import runs. Pair chart lines with textual units and alternatives. |
| Dependencies | VTL-E06-T001 verified and current epic open |
| Expected files or modules | apps/dashboard/app, components, tests/ui |
| Acceptance | A morning import moves from processing to current data. Stale, missing and failed states are distinct and understandable. |
| Tests | Test synthetic successful, partial, failed and empty mornings plus narrow layout and refresh. |
| Documentation | [Dashboard design and workflow](DASHBOARD_DESIGN.md) documents routes, morning workflow and freshness labels. |
| Status | `COMPLETED`. The production build, browser checks and read-only local review passed. The developer verified historical coverage and signed off on 2026-12-09. |

### VTL-E07 · Heart and cardiovascular analytics

| Epic metadata | Review contract |
|---|---|
| Objective | Explain changes in heart measurements against personal history. |
| Description and technical scope | Surface resting HR, SDNN, walking HR, fitness and supported workout HR coverage. |
| Business value | The owner can interpret changes with measurement context and sample counts. |
| Dependency | VTL-E06 completed, explicitly approved and merged into main |
| Entry criteria | E06 overview contract available. |
| Exit criteria | Heart detail and overview agree on values, units, window and coverage. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `COMPLETED`. Both tasks are complete. PR #7 merged into `main` at `b1adfb6`. |

#### VTL-E07-T001 · Calculate daily heart series and baselines

Distinguish sampled heart rate from Apple resting/walking summaries and fitness estimates.

| Task contract | Details |
|---|---|
| Implementation | Use type-specific aggregation, prior-only robust baselines and counts. Anchor SDNN comparisons to comparable time windows where coverage permits. Preserve recorded workout zone definitions. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/analytics/heart, tests/analytics |
| Acceptance | Calculations have documented units, source policy, minimum days and missing-data behavior. |
| Tests | Use hand-calculated synthetic baselines, outliers, missing days, mixed-source samples and zero baseline spread. |
| Documentation | Document formulas, inclusion windows and limits of inferred intensity. |
| Status | `COMPLETED` · Developer approved on 2026-12-09. |

#### VTL-E07-T002 · Publish cardiovascular views

Add resting HR, HRV, walking HR, fitness and available workout HR-zone summaries with context.

| Task contract | Details |
|---|---|
| Implementation | Surface observed and derived provenance. Only display zone time when definitions, units and interval coverage support it. |
| Dependencies | VTL-E07-T001 verified and current epic open |
| Expected files or modules | backend/app/api, apps/dashboard/app/heart, overview |
| Acceptance | Each trend shows sample support and reference period. Unavailable running HR or zone coverage has an explicit reason. |
| Tests | Cross-check API and UI against the same fixture, including sparse fitness history. |
| Documentation | Add metric explanations and interpretation limits. |
| Status | `COMPLETED` · Developer approved on 2026-12-10. |

### VTL-E08 · Sleep analytics

| Epic metadata | Review contract |
|---|---|
| Objective | Build nights from classified sleep intervals. |
| Description and technical scope | Resolve overlaps, overnight attribution and incomplete stages before calculating summaries. |
| Business value | Sleep duration remains interpretable even when the watch records only part of a night. |
| Dependency | VTL-E07 completed, explicitly approved and merged into main |
| Entry criteria | Heart and dashboard contracts approved. Sleep labels documented. |
| Exit criteria | Nightly stages and durations reconcile on synthetic cross-midnight and overlap cases. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `COMPLETED`. PR #8 merged into `main` at `e83ff70`. |

#### VTL-E08-T001 · Reconcile sleep intervals into nights

Resolve source precedence, overlapping stages, awake periods and naps with a documented night boundary.

| Task contract | Details |
|---|---|
| Implementation | Union asleep intervals, separate unspecified sleep, retain unknown periods and assign the night to wake date in the selected reporting zone. Make boundary and nap choices explicit. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/analytics/sleep, tests/analytics |
| Acceptance | No minute is counted twice. Conflicting stages are tagged. Missing in-bed evidence suppresses efficiency. |
| Tests | Use synthetic midnight, DST, naps, duplicate sources, conflicting stages and multi-day gaps. |
| Documentation | See [sleep interval reconciliation](DATA_DICTIONARY.md#sleep-interval-reconciliation--vtl-e08-t001) for night assignment, conflicts and denominator requirements. |
| Status | `COMPLETED` · Developer approved on 2026-12-10. |

#### VTL-E08-T002 · Publish nightly and longitudinal sleep views

Show duration, stages, awake time, timing, consistency and optional sleep-debt estimate.

| Task contract | Details |
|---|---|
| Implementation | Render a stage timeline and rolling bedtime/wake variation. Use an owner-confirmed target for a bounded duration-shortfall estimate. Provide component indicators before proposing a sleep score. |
| Dependencies | VTL-E08-T001 verified and current epic open |
| Expected files or modules | backend/app/api, apps/dashboard/app/sleep, overview |
| Acceptance | Duration and components reconcile. In-bed, efficiency, debt or composite metrics lacking prerequisites show a reason. |
| Tests | Check single night, incomplete stages, no goal, missing night and transitions across midnight. |
| Documentation | See the [sleep report definitions](DATA_DICTIONARY.md#nightly-and-longitudinal-sleep-report--vtl-e08-t002) and [dashboard workflow](DASHBOARD_DESIGN.md#morning-workflow). |
| Status | `COMPLETED` · Developer approved on 2026-12-10. |

### VTL-E09 · Activity and workouts

| Epic metadata | Review contract |
|---|---|
| Objective | Summarize movement and training sessions without inflating totals. |
| Description and technical scope | Combine source-aware daily activity with workout detail and longer summaries. |
| Business value | The owner can distinguish general movement from structured exercise. |
| Dependency | VTL-E08 completed, explicitly approved and merged into main |
| Entry criteria | Sleep and prior API/UI foundations approved. |
| Exit criteria | Daily, weekly and monthly totals reconcile to a documented source policy. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `COMPLETED`. PR #9 merged into `main` at `005052b`. |

#### VTL-E09-T001 · Reconcile activity intervals and summaries

Resolve Watch/phone overlap separately for steps, distance, energy, exercise and standing.

| Task contract | Details |
|---|---|
| Implementation | Define per-type source priority and overlap handling. Use ring summaries as an independent cross-check. Flag partial intervals or discrepancies instead of assuming a uniform rate. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/analytics/activity, tests/analytics |
| Acceptance | Multi-device overlap never doubles the synthetic total. Different energy and stand measures retain separate units. |
| Tests | Exercise overlap, disjoint sources, day boundaries, partial days and measured zero. |
| Documentation | See [daily activity reconciliation](DATA_DICTIONARY.md#daily-activity-reconciliation--vtl-e09-t001) for precedence, coverage and ring comparisons. |
| Status | `COMPLETED` · Developer approved on 2026-12-11. |

#### VTL-E09-T002 · Deliver workout history and activity views

Expose type, duration, recorded statistics, effort source and weekly/monthly consistency.

| Task contract | Details |
|---|---|
| Implementation | Link workout children by parent, retain explicit duration units, distinguish recorded duration from elapsed span and expose bounded history pages. |
| Dependencies | VTL-E09-T001 verified and current epic open |
| Expected files or modules | backend/app/api, apps/dashboard/app/activity, overview |
| Acceptance | Session counts and period summaries match the fixture and preserve missing effort or intensity. |
| Tests | Test duplicate efforts, multisession days, partial periods, absent statistics and iPhone filtering. |
| Documentation | See [activity and workout reports](DATA_DICTIONARY.md#activity-and-workout-reports--vtl-e09-t002) and the [dashboard workflow](DASHBOARD_DESIGN.md#morning-workflow). |
| Status | `COMPLETED` · Both subtasks approved on 2026-12-11. |

##### VTL-E09-T002-S01 · Publish workout history and activity totals

Published daily and period totals, the Overview activity card, and filtered workout history. `COMPLETED` · Developer approved on 2026-12-11 at `fc8d004`.

##### VTL-E09-T002-S02 · Add activity rings and workout trends

| Subtask contract | Details |
|---|---|
| Implementation | Show independent Move, Exercise and Stand goal rings from imported summaries and month-to-date charts for steps, exercise minutes and workout counts. |
| Acceptance | Show actual and goal with units, preserve missing observations and above-goal values, and apply the workout-device filter to workout counts only. Provide a text equivalent for the charts. |
| Tests | Verify goal conflicts and absent values, recorded zero, date gaps, over-goal progress and filtered counts. |
| Documentation | See [activity rings and trends](DATA_DICTIONARY.md#activity-rings-and-trends--vtl-e09-t002-s02). |
| Status | `COMPLETED` · Developer approved on 2026-12-11. |

### VTL-E10 · Recovery, readiness and training load

| Epic metadata | Review contract |
|---|---|
| Objective | Explain personal recovery and load with explicit uncertainty. |
| Description and technical scope | Evaluate component-based readiness and effort-aware training summaries before exposing a score. |
| Business value | The owner can inspect why a signal changed and judge its reliability. |
| Dependency | VTL-E09 completed, explicitly approved and merged into main |
| Entry criteria | Heart, sleep and workout metrics approved with coverage rules. |
| Exit criteria | Approved methods pass reference calculations and insufficient-history tests. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `IN_PROGRESS`. The owner opened VTL-E10 after the VTL-E09 merge and approved T001 implementation. |

#### VTL-E10-T001 · Estimate load with available effort coverage

Compare duration-only volume, compatible session effort × duration, and recorded zone exposure where adequate.

| Task contract | Details |
|---|---|
| Implementation | Separate actual and estimated effort scales. Do not mix incompatible units. Compare short and long trailing windows in matching units. Report coverage and sensitivity to sparse weeks. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/analytics/load, apps/dashboard/app/activity |
| Acceptance | Load output identifies method, source, windows, exercise consistency and coverage. Duration-only fallback is labeled volume. |
| Tests | Test same duration/different effort, missing intensity, paused workouts, gaps and sparse chronic history. |
| Documentation | Document method selection, assumptions and why load alone cannot establish overtraining. |
| Status | `COMPLETED`. The developer signed off on 2026-12-11. The [data dictionary](DATA_DICTIONARY.md#training-load--vtl-e10-t001) records methods and coverage. |

#### VTL-E10-T002 · Evaluate readiness and recovery indicators

Offer explainable HRV, resting HR, sleep and recent-load deviations from prior personal baselines.

| Task contract | Details |
|---|---|
| Implementation | Compare transparent component flags with a configurable composite on synthetic cases. Choose component-only by default. Require approved formula, weights, sensitivity checks and versioning for any numeric score. |
| Dependencies | VTL-E10-T001 verified and current epic open |
| Expected files or modules | backend/app/readiness, backend/app/api, apps/dashboard/app, docs/DECISIONS.md |
| Acceptance | Each signal identifies contributing observations, direction, baseline and confidence. Insufficient evidence yields an explicit reason. No clinical prediction. |
| Tests | Check conflicting signals, missing domains, zero spread, insufficient baseline and monotonic changes in reference cases. |
| Documentation | Record decision, formula or rationale for withholding a score and interpretation boundaries. |
| Status | `COMPLETED`. The developer signed off on 2026-12-12. The [data dictionary](DATA_DICTIONARY.md#recovery-indicators--vtl-e10-t002) records the component comparisons. |

### VTL-E11 · Long-term trends and associations

| Epic metadata | Review contract |
|---|---|
| Objective | Reveal reproducible changes across time. |
| Description and technical scope | Build calendar summaries and exploratory comparisons using aligned local dates. |
| Business value | The owner can compare periods and inspect the evidence behind an apparent association. |
| Dependency | VTL-E10 completed, explicitly approved and merged into main |
| Entry criteria | All input domain series and method versions approved. |
| Exit criteria | Window, pairing, lag, missingness and coverage are visible for every comparison. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `LOCKED` |

#### VTL-E11-T001 · Aggregate history and detect departures

Expose week, month and year views, moving summaries and prior-baseline deviations.

| Task contract | Details |
|---|---|
| Implementation | Use consistent reporting zone and explicit calendar boundaries. Distinguish partial periods and flag material shifts only under documented support and spread rules. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/analytics/trends, apps/dashboard/app/trends |
| Acceptance | Recomputed periods agree with daily history and cannot silently use future data. |
| Tests | Test partial weeks, leap dates, timezone boundaries, trend reversals and constant series. |
| Documentation | Document comparison windows, anomaly labels and coverage thresholds. |
| Status | `NOT_STARTED` |

#### VTL-E11-T002 · Compare paired metrics with explicit lag

Compare sleep with next-day activity/recovery and other prespecified pairs.

| Task contract | Details |
|---|---|
| Implementation | Align by local date, pair available days, report pair count, lag and rank correlation. Suppress sparse/constant series. Label exploratory selection and confounding. |
| Dependencies | VTL-E11-T001 verified and current epic open |
| Expected files or modules | backend/app/analytics/trends, backend/app/api, apps/dashboard/app/trends |
| Acceptance | Same-day and next-day comparisons align to the intended dates. UI labels associations as exploratory. |
| Tests | Verify known positive/negative pairs, missing days, constant series and off-by-one lag. |
| Documentation | Document pairing, sample policy and limits on causal interpretation. |
| Status | `NOT_STARTED` |

### VTL-E12 · Overnight vitals and recovery readiness

| Epic metadata | Review contract |
|---|---|
| Objective | Provide one explainable daily Recovery Readiness score when the available Apple Health evidence supports it. |
| Description and technical scope | Qualify overnight vitals by source and wake date. Evaluate a single composite against the E10 component view. Publish the approved score or show why a score is unavailable alongside the individual indicators. |
| Business value | The owner can see what changed overnight, how it compares with personal history and what supports the headline result. |
| Dependency | VTL-E11 completed, explicitly approved and merged into main |
| Entry criteria | E07–E11 analytics and coverage rules are available. The owner approves a local evidence audit and the score evaluation criteria. |
| Exit criteria | Qualified vitals have reproducible personal baselines. The owner reviews whether the score can publish. Both outcomes leave a usable component view. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `LOCKED` |

#### VTL-E12-T001 · Qualify and expose overnight vitals

Check usable coverage before adding overnight measurements to the daily dashboard.

| Task contract | Details |
|---|---|
| Implementation | Audit overnight heart rate, HRV, respiratory rate, wrist temperature and blood oxygen. Align eligible samples to the primary sleep window and wake date. Keep measurement methods, units and sources separate. Publish a supported comparison or a reason for its absence. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/analytics, backend/app/api, backend/app/schemas, tests/analytics, docs/DATA_DICTIONARY.md |
| Acceptance | Each published value identifies source, wake date, unit, observation count and prior comparison when supported. Baselines use only earlier evidence. |
| Tests | Cover duplicate and overlapping sources, unsupported units, missing nights, overnight boundaries, sparse sampling and device changes. Audit local coverage and retain aggregate findings only. |
| Documentation | Record eligible metrics, source and sample rules, baseline windows, coverage limits and excluded signals. |
| Status | `NOT_STARTED` |

- `VTL-E12-T001-S01` · `NOT_STARTED` · Audit overnight source, unit and coverage availability against agreed criteria.
- `VTL-E12-T001-S02` · `NOT_STARTED` · Expose supported vitals with personal baselines and explicit coverage reasons.

#### VTL-E12-T002 · Evaluate and gate one Recovery Readiness score

Use one daily headline score for recovery and readiness, with inspectable contributing signals.

| Task contract | Details |
|---|---|
| Implementation | Evaluate a transparent candidate against E10 components under predefined coverage and sensitivity criteria. Propose a scale, eligible inputs, weights, baseline windows, missingness rules and handling of conflicting signals. An approved score returns a deterministic versioned value, evidence label and component explanations. A decision to withhold it returns the individual indicators and a reason. |
| Dependencies | VTL-E12-T001 verified and current epic open |
| Expected files or modules | backend/app/readiness.py, backend/app/schemas/readiness.py, backend/app/api, tests/analytics, docs/DECISIONS.md |
| Acceptance | The owner approves the formula and publication criteria before a number appears. Each result can be reproduced from dated evidence. Sparse history, incompatible sources and missing inputs have explicit reasons. The score describes personal trends and does not prescribe workouts or predict clinical outcomes. |
| Tests | Hand-check reference cases and exercise monotonic inputs, conflicting signals, zero spread, sparse or systematically missing domains, weight changes and source changes. Measure score availability and sensitivity on local historical data and record aggregate results. |
| Documentation | Record evaluation criteria, results, formula version or rationale for withholding, data needs and supported interpretations. |
| Status | `NOT_STARTED` |

- `VTL-E12-T002-S01` · `NOT_STARTED` · Evaluate candidate formulas, weight sensitivity and how often the available history supports a comparison.
- `VTL-E12-T002-S02` · `NOT_STARTED` · Record the owner’s publication decision and deliver the approved score contract or the component view with an explicit unavailable reason.

### VTL-E13 · Unified dashboard and interactive training charts

| Epic metadata | Review contract |
|---|---|
| Objective | Let the owner understand the day at a glance and inspect the numbers with a tap. |
| Description and technical scope | Refine Overview into a mobile-first experience for Recovery, Sleep, Training and Activity. Add an interactive load graph using E10 methods and E11 date-aligned history. Reuse the local chart and data stack. |
| Business value | The owner can see what changed, how much evidence is available, and where to inspect a trend. |
| Dependency | VTL-E12 completed, explicitly approved and merged into main |
| Entry criteria | The E12 score decision and evidence fields are stable. The owner reviews the mobile layout and chart interactions. |
| Exit criteria | The dashboard and chart views work on laptop, iPhone and iPad profiles with local data. Values, dates, baselines and coverage agree with drill-down views. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `LOCKED` |

#### VTL-E13-T001 · Design and build the daily overview

Put the takeaway, primary number and time period first. Make sources and supporting values easy to open.

| Task contract | Details |
|---|---|
| Implementation | Use a distinct VITALIQ visual design with legible typography, consistent hierarchy and accessible states. Share one selected date and show data freshness. Feature readiness or its component view, the primary sleep for the selected wake date, recent training and Activity rings. Link to overnight vitals, baselines, sources and workout details. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | apps/dashboard/app, apps/dashboard/components, apps/dashboard/lib, apps/dashboard/tests/ui, docs/DASHBOARD_DESIGN.md |
| Acceptance | On a supported phone viewport, the user can find the selected date and main takeaway and reach evidence in one tap from the relevant card. Dates and metrics agree across destinations. Text distinguishes limited, missing and stale data. |
| Tests | Review desktop and mobile layouts, keyboard and touch use, date continuity, contrast, empty states and sparse data. Exercise the score-unavailable view and any approved numeric view. |
| Documentation | Record hierarchy, responsive behavior, detail links and coverage states. |
| Status | `NOT_STARTED` |

- `VTL-E13-T001-S01` · `NOT_STARTED` · Review phone and desktop mockups using synthetic scenarios for a typical, sparse and stale day.
- `VTL-E13-T001-S02` · `NOT_STARTED` · Implement the reviewed overview with date-preserving drill-down and accessible fallback states.

#### VTL-E13-T002 · Build the interactive training-load graph

Show how recent workout demand compares with personal history and which workouts contributed.

| Task contract | Details |
|---|---|
| Implementation | On each plotted date, show seven days of observed load through that day beside the comparable weekly average from the preceding 28 days. Provide date, range and method controls, hover, tap and keyboard inspection, and workout drill-down. Keep recorded effort, estimated effort and duration-only volume in separate series. Keep heart-rate zone bands comparable. Label gaps, partial coverage and date cutoffs. |
| Dependencies | VTL-E13-T001 verified and current epic open |
| Expected files or modules | backend/app/analytics/load.py, backend/app/services/activity.py, apps/dashboard/app/activity, apps/dashboard/tests/ui, tests/analytics |
| Acceptance | Chart values reconcile with E10 totals for the same dates, method and device filter. Points expose date, unit, value, reference and coverage, with equivalent information in an accessible table. Graphs work locally before E14. |
| Tests | Verify point-to-total agreement, date boundaries, method switches, device filters, sparse references, incompatible zones, and keyboard and touch use on phone and tablet profiles. |
| Documentation | Define chart quantities, reference windows, coverage states and navigation to workout records. |
| Status | `NOT_STARTED` |

- `VTL-E13-T002-S01` · `NOT_STARTED` · Verify chart-ready recent and reference series against E10 load calculations.
- `VTL-E13-T002-S02` · `NOT_STARTED` · Build and test the interactive graph, evidence table and workout drill-down.

### VTL-E14 · Optional AI health intelligence

| Epic metadata | Review contract |
|---|---|
| Objective | Turn computed evidence into a readable daily summary. |
| Description and technical scope | Start with a deterministic local summary and add a provider-neutral, opt-in adapter for permitted data. Link summaries to interactive charts. |
| Business value | Core insights remain available offline and every observation is traceable. |
| Dependency | VTL-E13 completed, explicitly approved and merged into main |
| Entry criteria | Approved analytics contracts plus terms review before any external experiment. |
| Exit criteria | Offline summaries pass factual checks. Adapter tests demonstrate data minimization, consent boundaries and fallback. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `LOCKED` |

#### VTL-E14-T001 · Generate local evidence-backed summaries

Build a small evidence bundle from versioned analytics and render a deterministic summary.

| Task contract | Details |
|---|---|
| Implementation | Whitelist aggregate fields and reference IDs. Label observations, hypotheses and practical non-clinical suggestions. Attach period, method, uncertainty and relevant chart links. Summarize how the day differs from personal history and where evidence is limited. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/services/insights, apps/dashboard/app, tests/insights |
| Acceptance | All numbers trace to computed facts. Missing evidence produces a shorter summary. Relevant charts open at the date and metric referenced. |
| Tests | Test absent inputs, conflicting signals, stale imports and unverifiable claims. |
| Documentation | Document evidence schema and wording policy. |
| Status | `NOT_STARTED` |

#### VTL-E14-T002 · Implement optional provider selection and controls

Support Gemini and OpenAI adapters over one typed summary contract, with a future local adapter possible.

| Task contract | Details |
|---|---|
| Implementation | Use backend-only AI_ENABLED, AI_PROVIDER and AI_MODEL plus provider key. Default off. Block personal inputs on free tiers. Enforce approved purpose/payload, token budget, timeout, schema and fact validation. Validate model-suggested charts against approved metric and chart IDs, date ranges and the supplied evidence. The application renders computed data with local charts. Fall back locally on refusal, error, quota or unsupported use. |
| Dependencies | VTL-E14-T001 verified and current epic open |
| Expected files or modules | backend/app/services/insights, backend/app/core, docs/DECISIONS.md |
| Acceptance | Local mode makes zero network calls. Mock adapters satisfy the same contract. Any live experiment needs an eligible project and synthetic inputs. Actual data requires a separately approved eligible design. |
| Tests | Use fake transports for quota errors, malformed JSON, invented measurements, disallowed payloads and disabled AI. Reject unknown chart IDs, dates outside the evidence window and chart requests without supporting data. |
| Documentation | Record reviewed terms, quotas, pricing date and approval scope. Document optional key setup. |
| Status | `NOT_STARTED` |

- `VTL-E14-T002-S01` · `NOT_STARTED` · Validate input eligibility, evidence minimization and output checks.
- `VTL-E14-T002-S02` · `NOT_STARTED` · Exercise both provider adapters and offline fallback with synthetic contracts.
- `VTL-E14-T002-S03` · `NOT_STARTED` · Validate evidence-linked chart requests and render them with local chart components.

### VTL-E15 · Privacy, reliability and system verification

| Epic metadata | Review contract |
|---|---|
| Objective | Prove the full local workflow is recoverable and privacy-preserving. |
| Description and technical scope | Review sensitive boundaries, test resource limits and verify restoration before LAN release. |
| Business value | Failed imports, network errors or laptop restarts should leave history usable. |
| Dependency | VTL-E14 completed, explicitly approved and merged into main |
| Entry criteria | Functional epics approved and an isolated synthetic test database available. |
| Exit criteria | Integrated regression, privacy, performance and restore evidence is reviewed. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Large / `LOCKED` |

#### VTL-E15-T001 · Verify privacy and access boundaries

Review filesystem permissions, local endpoints, redacted logging, backend secrets, browser caches and external traffic.

| Task contract | Details |
|---|---|
| Implementation | Require a single-owner authenticated session for LAN access, protected cookies over TLS, same-origin mutations, private data responses and explicit host/origin policy. Keep importer and PostgreSQL local. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | backend/app/core, backend/app/api, apps/dashboard, tests/security |
| Acceptance | Unauthorized clients cannot read health payloads. Logs, fixtures, caches and tracked files pass privacy checks. |
| Tests | Test session expiry, unauthenticated requests, origin rejection, redaction and offline traffic using synthetic data. |
| Documentation | Record threat model, secret rotation and residual risks. |
| Status | `NOT_STARTED` |

#### VTL-E15-T002 · Exercise recovery, throughput and end-to-end regressions

Test from morning drop through dashboard, including interruption and restore.

| Task contract | Details |
|---|---|
| Implementation | Run representative synthetic volume and local full-size benchmark, compare peak memory, disk and elapsed time with E03 budget. Restore pg_dump into an isolated test database. Reconcile checksums and derived counts. |
| Dependencies | VTL-E15-T001 verified and current epic open |
| Expected files or modules | tests/integration, tests/ui, docs/PROJECT_STATUS.md |
| Acceptance | Interrupted import can retry. A restored database reproduces expected history and metrics. Dashboard stays usable during ingestion. |
| Tests | Run pytest, frontend build/type checks, Playwright, repeat import, DB outage, restore and concurrent reads. |
| Documentation | Attach sanitized results and restore procedure to the epic report. |
| Status | `NOT_STARTED` |

- `VTL-E15-T002-S01` · `NOT_STARTED` · Rehearse backup and restore against the isolated target.
- `VTL-E15-T002-S02` · `NOT_STARTED` · Run the workflow and resource regression suite.

### VTL-E16 · Windows release and private Wi-Fi access

| Epic metadata | Review contract |
|---|---|
| Objective | Deliver the owner's morning routine on laptop, iPhone and iPad. |
| Description and technical scope | Package local startup, authenticated LAN access, backup and operator documentation. |
| Business value | The owner can use and recover the system independently on the home network. |
| Dependency | VTL-E15 completed, explicitly approved and merged into main |
| Entry criteria | E15 security and restore sign-off plus access to devices and trusted Wi-Fi. |
| Exit criteria | Owner verifies the release workflow on all three devices and approves the final PR. |
| Definition of Done | Meet the exit criteria and the shared approval, test, report and merge requirements below. |
| Complexity / status | Medium / `LOCKED` |

#### VTL-E16-T001 · Package Windows startup and restricted device access

Start PostgreSQL, loopback backend and dashboard in the correct order, then process inbox inputs.

| Task contract | Details |
|---|---|
| Implementation | Document one local launch action, startup health checks, a trusted HTTPS endpoint for devices and Windows Firewall Private-profile rule restricted to the local subnet. Validate certificate trust. Keep DB and backend ports off LAN. |
| Dependencies | Current epic entry criteria and owner authorization |
| Expected files or modules | scripts, apps/dashboard, README.md |
| Acceptance | Devices can authenticate over trusted Wi-Fi. Restart/import is repeatable and only the intended UI endpoint is reachable. |
| Tests | Check actual iPhone/iPad Safari and Windows browser, certificate trust, private/public profile behavior and laptop reboot. |
| Documentation | Document IP/hostname changes, certificate setup, firewall scope and troubleshooting. |
| Status | `NOT_STARTED` |

#### VTL-E16-T002 · Rehearse handoff and approve release

Walk the owner through fresh extracted folder placement, previous snapshot access, import validation, trends and backup.

| Task contract | Details |
|---|---|
| Implementation | Use a fresh morning export locally. Verify safe rerun and freshness indicator. Record limitations, recovery steps and remaining deferred work. |
| Dependencies | VTL-E16-T001 verified and current epic open |
| Expected files or modules | README.md, docs/PROJECT_STATUS.md, docs/CHANGELOG.md |
| Acceptance | Owner can complete the routine, identify stale or incomplete data and find restore instructions. Final release PR is reviewed. |
| Tests | Perform the operator checklist end to end, keep only sanitized pass/fail evidence. |
| Documentation | Publish the owner guide, final epic report, version and accepted limitations. |
| Status | `NOT_STARTED` |

## Shared Definition of Done and session handoff

1. At session start read this plan, [status](PROJECT_STATUS.md) and [decisions](DECISIONS.md). Confirm the authorized epic, branch, preceding merge and next incomplete task. Work inside one epic.
2. Test each acceptance condition, inspect the diff, update the task and subtask statuses and record verified evidence and failures in status. Update the dictionary for schema/metric changes, decisions for changed assumptions, and [changelog](CHANGELOG.md) for completed milestones.
3. If an earlier dependency fails, document its ID and impact, pause the dependent task and return to the earlier epic for an approved correction. Assign new permanent IDs to discovered work. Keep existing IDs stable across edits. Record rationale and owner approval for deferrals.
4. A branch with verified tasks, passing tests, docs, acceptance evidence and an implementation report can enter `READY_FOR_APPROVAL`. The report identifies results, failures, residual risks and the PR. Explicit owner acceptance and merge into main close the epic as `COMPLETED`. Start the next only after authorization. Code changes alone never close a gate.
5. Task/subtask states are `NOT_STARTED`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, `COMPLETED` and `DEFERRED`. Epics additionally support `LOCKED` and `READY_FOR_APPROVAL`. Track counts from verified leaf work only. This revision has 22 undivided tasks and 22 subtasks under 10 other tasks, giving 44 units. Planning outputs are outside the denominator.
