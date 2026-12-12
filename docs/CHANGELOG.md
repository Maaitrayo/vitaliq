# VITALIQ changelog

## 2026-12-07 · VTL-E01-T001 prerequisites verified

- Verified the planning baseline, ignore rules, installed tools, PostgreSQL listener and disk headroom. Recorded owner-run setup and authentication checks for T002.

## 2026-12-05 · Planning baseline for owner review

- Inspected the initial repository and the expanded Apple Health export locally. Recorded schema, units, structural counts and coverage in the [data dictionary](DATA_DICTIONARY.md).
- Audited Windows, both runtime toolchains and the PostgreSQL listener. Documented outstanding owner-run checks and supplied a proposed Conda manifest in the [environment audit](ENVIRONMENT_AUDIT.md).
- Drafted the [14-epic roadmap](PROJECT_PLAN.md), [decision log](DECISIONS.md) and [progress ledger](PROJECT_STATUS.md). Each epic has a branch, prerequisite, acceptance tests and owner review gate.

## 2026-12-07 — VTL-E01-T002 project environment verified

**Task:** Capture the Windows dependency resolutions and verify isolated PostgreSQL app and test access.

**Changed:**
- `conda-win-64.lock` — records the resolved Conda builds for Windows.
- `apps/dashboard/package.json` and `apps/dashboard/package-lock.json` — declare and lock frontend dependencies.
- `scripts/setup-postgres.ps1` and `.env.example` — provide repeatable Windows database setup and a local configuration template.
- `docs/ENVIRONMENT_AUDIT.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — record verification and the epic review gate.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** Next.js, React, TypeScript, Tailwind, shadcn CLI, Recharts, Lucide, and Playwright as declared in the frontend manifest.

## 2026-12-07 — VTL-E02-T001 storage contract and migration

**Task:** Define the PostgreSQL storage contract and generate the initial Alembic revision.

**Changed:**
- `backend/app/models/` — defines source, import, workout, observation and activity summary storage with lineage and uniqueness constraints.
- `backend/app/database.py`, `backend/alembic.ini` and `backend/alembic/` — configure PostgreSQL access and add baseline revision `2a412d4bfa46`.
- `tests/test_storage_contract.py` — verifies revision replay, model parity and constraints in a disposable schema.
- `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — record the storage contract, Epic 1 merge and T001 review status.

**Verification:** Alembic reported one head and rendered both SQL directions. The storage integration test passed on an isolated PostgreSQL 18 cluster and on the local `vitaliq_test` database in a disposable schema. The developer approved T001 on 2026-12-08.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — VTL-E02-T002 local API and health probes

**Task:** Start the local FastAPI service with validated settings and liveness and readiness endpoints.

**Changed:**
- `backend/app/database.py` — validates PostgreSQL environment settings with Pydantic.
- `backend/app/main.py` — scopes database sessions to readiness requests, rolls back failures, and checks PostgreSQL and Alembic head.
- `tests/test_api_health.py` — covers startup validation, probe responses, error redaction and rollback.
- `README.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — document startup, probe behavior and review status.

**Verification:** Seven tests passed. The loopback service returned liveness 200 and readiness 503 against the unmigrated app database. Readiness returned 200 against a disposable test schema at Alembic head. The developer applied the baseline locally, confirmed readiness 200, and approved T002.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — Ignore local VS Code settings

**Task:** Include the existing `.gitignore` change on the epic branch.

**Changed:**
- `.gitignore` — ignores local `.vscode/` settings.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — Epic 2 verification and approval

**Task:** Record verification and developer approval of the database and backend foundation.

**Changed:**
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — record the completed tasks, PostgreSQL migration and API probe verification, and the pending Epic 2 PR and merge.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — Epic 2 closeout and Epic 3 kickoff

**Task:** Record the Epic 2 merge and open Epic 3 for export inspection and streaming intake.

**Changed:**
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — close Epic 2 after PR #2 merged at `ff9f59d`, open Epic 3, and record the original ZIP as the first subtask's prerequisite.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None


## 2026-12-08 — Scope Epic 3 to extracted Apple Health exports

**Task:** Update the intake plan for the owner-supplied extracted folder.

**Changed:**
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — remove the ZIP gate, define the expanded XML input and update acceptance criteria and downstream verification.
- `docs/DECISIONS.md` and `docs/DATA_DICTIONARY.md` — record the owner’s input decision and identify the prior expanded inventory as historical.
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — record the two dated inputs and plan a comparison of both exports.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — VTL-E03-T001-S01 expanded export inspector

**Task:** Compare the December 5 and December 8 Apple Health exports locally.

**Changed:**
- `scripts/inspect-apple-health-export.py` — stream the primary XML in each dated folder, compare aggregate counts, and check size and SHA-256 before and after each scan.
- `tests/test_export_inspection.py` — cover direct versus nested counts, aggregate comparisons, and output privacy with synthetic exports.
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — record developer approval and completion of the inspection on 2026-12-08.
- `docs/DATA_DICTIONARY.md` — records the verified export comparison.

**Verification:** The developer reported one synthetic test passed. Both XML scans completed with matching pre- and post-scan sizes and SHA-256 checks. December 5 matched the baseline. December 8 totals were 13,442 direct records, four workouts and three activity summaries higher. Both exports contained 49 distinct direct record types.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — VTL-E03-T001-S02 expanded XML input validation

**Task:** Validate the location, size and stability of the primary XML before accepting inspection results.

**Changed:**
- `backend/app/ingestion/input.py` — provides shared read-only selection, a provisional 2 GiB ceiling and file stability checks.
- `scripts/inspect-apple-health-export.py` — uses the validated file handle for hashing and streaming.
- `tests/test_export_input.py` and `tests/test_export_inspection.py` — exercise the input contract and the inspector's normal entry point.
- `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — record the input contract and review status.

**Verification:** Seven tests passed. The symlink case was skipped because Windows denied symlink creation. Both dated exports passed validation and reproduced the S01 aggregate counts and size and SHA-256 checks. The developer approved S02 and closed T001 on 2026-12-08.

**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — VTL-E03-T002 streaming export staging

**Task:** Stream an expanded Apple Health export into recoverable local staging.

**Changed:**
- `backend/app/ingestion/` — streams supported XML, serializes intake by file hash, preserves attempt outcomes, and provides an opt-in launcher that starts the API after intake succeeds.
- `backend/app/models/__init__.py` and `backend/alembic/versions/02170c3a3f96_add_import_staging.py` — add a run-scoped staging table with ordered parent links.
- `tests/test_export_intake.py` — covers staging, failures, retries, exclusions, launcher behavior and the full-export benchmark.
- `README.md`, `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — document operation, the staging contract and verification.

**Verification:** Twenty regression tests passed. The opt-in benchmark was skipped in the regression run and passed separately. Windows denied symlink creation for one existing input test. Alembic rendered both SQL directions and passed live migration replay in the test database. The December 8 benchmark matched 1,283,178 direct records, 1,346 workouts and 777 summaries in 283.92 s, with 92.9 MiB peak importer working set and 836.1 MiB staging relation growth. The developer accepted the synchronous startup delay and signed off on T002 on 2026-12-08.

**Local application verification:** The developer staged the December 8 export as run 1 (`reused: false`) and confirmed the staged rows in pgAdmin. The CLI reported 1,283,178 direct records, 1,346 workouts and 777 activity summaries. The developer approved Epic 3 on 2026-12-08. PR creation and merge are pending.

**Unchanged:** Existing direct FastAPI startup and probe behavior.
**Execution model:** Approved synchronous intake before API launch in the opt-in `--serve` command.
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — VTL-E04-T001 Normalize measurements and identities

**Task:** Normalize staged Apple Health records for later promotion.

**Changed:**
- `backend/app/ingestion/normalization.py` — Converts verified type/unit pairs, preserves the raw measurement and original offsets, derives source-scoped identity and revision keys, and returns countable rejection reasons.
- `tests/test_observation_normalization.py` — Exercises the measurement, time, identity, conflict, and staged XML contracts on synthetic inputs.
- `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md`, and `docs/PROJECT_STATUS.md` — Record the normalization rules, Epic 3 merge, Epic 4 progress, and test results.

**Verification:** All 27 focused tests passed. The full suite passed 47 tests, including PostgreSQL checks. Windows symlink creation and the opt-in full-export benchmark were skipped. The developer signed off on 2026-12-08.

**Unchanged:** Intake, CLI, and database schema.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — VTL-E04-T002 Promote validated runs atomically

**Task:** Publish staged Apple Health runs with repeatable reconciliation and recoverable attempts.

**Changed:**
- `backend/app/ingestion/promotion.py` and `backend/app/ingestion/__main__.py` — Add batched normalization, transactional publication, and the `--promote-run` command with JSON reporting.
- `backend/app/models/__init__.py` and `backend/alembic/versions/` — Add promotion attempts, enforce one successful promotion per staged run, and index staged parent lookups.
- `tests/test_import_promotion.py` — Verify PostgreSQL replay, overlap, revisions, links, rollback, retry, concurrency, and CLI reporting.
- `README.md`, `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md`, and `docs/PROJECT_STATUS.md` — Record operation, recovery, and verification.

**Verification:** The initial suite passed 53 tests with two skips. Alembic rendered upgrade and downgrade SQL. A disposable-schema check promoted 25,000 pre-migration synthetic records, reconciled 25,000 duplicates without adding observations, and replayed both migrations. The final suite passed 56 tests with the same two skips. The developer signed off on T002 after confirming the corrected local rebuild on 2026-12-08.

**Unchanged:** Existing staging and API startup behavior.
**Execution model:** Approved synchronous promotion serialized by a PostgreSQL advisory lock.
**Breaking changes:** No CLI break. Apply migrations before running against a database at the previous Alembic head.
**New dependencies:** None

## 2026-12-08 — Apple Health import walkthrough

**Task:** Explain Alembic, staging, normalization, and promotion for a first-time reader.

**Changed:**
- `docs/IMPORT_WALKTHROUGH.md` — Adds architecture and table diagrams, synthetic examples, and read-only inspection queries.

**Unchanged:** Application code and database schema.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — Show Apple Health CLI progress

**Task:** Show progress when staging or promoting an export in an interactive terminal.

**Changed:**
- `backend/app/ingestion/__main__.py`, `backend/app/ingestion/service.py`, and `backend/app/ingestion/promotion.py` — Display byte and record preparation progress, with separate messages for lock waits, reconciliation, and commits. Keep progress on stderr and reports on stdout.
- `tests/test_export_intake.py` and `tests/test_import_promotion.py` — Verify interactive and non-interactive output and replay behavior.
- `README.md` and `docs/PROJECT_STATUS.md` — Document progress and record the developer's successful local promotion of run 1.

**Verification:** The full suite passed 53 tests with two skips. The Windows symlink test and opt-in full-export staging benchmark were skipped.

**Local follow-up:** The developer verified terminal progress on the December 5 export. Its promotion exposed an overlap issue. A read-only comparison found 1,079 of 1,279 sampled records matched all compared measurement fields but differed in their device address. The full device string participates in source identity.

**Unchanged:** Database schema and import semantics.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-08 — Repair source identity across Apple Health exports

**Task:** Match overlapping exports when the Apple Health device description contains a different object address.

**Changed:**
- `backend/app/ingestion/normalization.py` and `backend/app/ingestion/promotion.py` — Use one source-key rule for observations, workouts, and summaries. Omit the leading Apple `HKDevice` object address from the key while retaining the original description.
- `tests/test_observation_normalization.py` and `tests/test_import_promotion.py` — Verify equivalent addresses reuse published identities and distinct device descriptions stay distinct.
- `docs/DATA_DICTIONARY.md` and `docs/PROJECT_STATUS.md` — Record the source identity rule and overlap verification.

**Verification:** The full suite passed 55 tests with two skips. Windows symlink creation and the opt-in staging benchmark were skipped.

**Full overlap replay:** Both real staged runs were copied into a disposable PostgreSQL schema. December 8 published 1,271,751 observations. December 5 added 1 observation, recognized 1,262,165 duplicates, and reported zero ambiguous effort links. The test schema was removed after verification.

**Unchanged:** Database schema and previously published rows in the local application database.
**Execution model:** Unchanged
**Breaking changes:** Published rows keyed using the old device address require recovery before using the corrected importer on that database.
**New dependencies:** None

## 2026-12-08 — Add a full VITALIQ data reset

**Task:** Provide a preview-first script to clear local application data before rebuilding.

**Changed:**
- `scripts/reset-database.py` — Previews the target and clears the listed application tables and their owned ID sequences in one transaction after explicit database-name confirmation.
- `tests/test_database_reset.py` — Verifies preview, confirmation, table coverage, sequence reset, and preservation of migration history and unrelated tables.
- `README.md` — Documents reset and rebuild steps.

**Verification:** The full suite passed 56 tests with two skips. The confirmed reset was tested in a disposable PostgreSQL schema. The preview was also verified against the configured local application database.

**Local rebuild verification:** The developer ran the confirmed reset and rebuilt from December 8 followed by December 5. Both runs matched the corrected disposable replay. December 5 added 1 observation, recognized 1,262,165 duplicates, and reported zero ambiguous effort links.

**Unchanged:** Schema, Alembic history, and original XML files.
**Execution model:** Unchanged
**Breaking changes:** A confirmed reset permanently clears all application data and import history.
**New dependencies:** None

## 2026-12-09 — Expose import status and coverage

**Task:** Implement the VTL-E05-T001 read-only import history and coverage APIs.

**Changed:**
- `backend/app/api/imports.py` and `backend/app/main.py` — Serve cursor-paginated history, global attempt and publication status, and per-run staged counts with sanitized validation summaries.
- `backend/app/schemas/imports.py` — Define typed responses and synthetic OpenAPI examples.
- `tests/test_api_imports.py` — Cover empty history, pagination, running and failed attempts, staged counts, and error redaction.
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Record the Epic 4 merge and T001 completion.

**Verification:** The full suite passed 59 tests with two skips using a writable pytest temporary directory. A read-only detail request over more than one million top-level positions returned HTTP 200 in 3.95 seconds with a transaction-local 10-second limit for the count query.

**Developer sign-off:** The developer verified pagination, the latest successful publication, and run detail against the local imports and approved T001 on 2026-12-09.

**Unchanged:** Database schema, staging, and promotion.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-09 — Expose metric and overview query contracts

**Task:** Implement VTL-E05-T002 versioned read APIs for metric metadata, observations, and daily coverage.

**Changed:**
- `backend/app/api/metrics.py` and `backend/app/main.py` — Register the metric catalog, cursor-paginated observations, and daily overview.
- `backend/app/schemas/metrics.py` and `backend/app/services/metrics.py` — Define the response contract and query published observations by metric and local date window.
- `backend/app/api/read_route.py` and `backend/app/api/imports.py` — Share the existing error redaction and cache control for local read routes.
- `tests/test_api_metrics.py` — Cover revisions, sparse and multi-source windows, pagination, daylight-saving transitions, and indexed queries.
- `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document the API and record T002 completion.

**Verification:** 62 tests passed with two skips. Both queries used the existing metric/start-time index on 100,000 synthetic observations. Read-only local checks returned HTTP 200 for the observation page and the 31-day overview.

**Developer sign-off:** The developer checked pagination, daily coverage, and the out-of-window sleep-goal result, and approved T002 on 2026-12-09.

**Unchanged:** Database schema, staging, and promotion.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-09 — Epic 6 dashboard overview
**Task:** Explain the planned dashboard and assess Apple Health and Fitness coverage.

**Changed:**
- `docs/VTL-E06-responsive-overview-and-design-system.md` — Added a screen sketch, architecture diagram, scope comparison and review criteria.

**Unchanged:** Approved project plan and application code.
**Execution model:** unchanged
**Breaking changes:** none
**New dependencies:** none

## 2026-12-09 — Build the responsive application shell
**Task:** Implement VTL-E06-T001, the responsive dashboard shell and accessible navigation.

**Changed:**
- `apps/dashboard/app/` and `apps/dashboard/components/` — Add the Overview and Data Management routes, graphite and teal design tokens, and keyboard-accessible navigation.
- `apps/dashboard/lib/backend-readiness.ts` — Read the local backend readiness endpoint through Next.js with a bounded timeout and no-store fetching.
- `apps/dashboard/package.json`, `apps/dashboard/tsconfig.json`, `apps/dashboard/postcss.config.mjs` and `.gitignore` — Add dashboard build and run setup and ignore generated files.
- `apps/dashboard/playwright.config.ts` and `apps/dashboard/tests/ui/` — Check the production shell at desktop, iPhone and iPad profiles using synthetic readiness responses.
- `docs/DASHBOARD_DESIGN.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document the design and local review workflow, record the Epic 5 merge and open Epic 6.

**Verification:** The production build and seven Playwright tests passed. The suite verified layout, contrast and focus across all three profiles and synthetic readiness through failure and recovery. Sequential Tab order was verified in Chromium. The WebKit profiles verified focus, Enter activation and touch navigation.

**Developer sign-off:** The developer confirmed the local Data Management readiness recheck returned Ready and approved T001 on 2026-12-09.

**Unchanged:** FastAPI, ingestion and database schema.
**Execution model:** The Next.js dashboard is a separate loopback process. The backend and importer execution models remain unchanged.
**Breaking changes:** None
**New dependencies:** None

## 2026-12-09 — Connect the morning overview and import management
**Task:** Implement VTL-E06-T002 using the existing local read APIs for today’s coverage, import history and reports.

**Changed:**
- `apps/dashboard/app/` and `apps/dashboard/components/` — Show today’s sample availability and import status, retain links to successful reports, and add paginated history and run details.
- `apps/dashboard/lib/` — Share private loopback reads, validate consumed API responses and use the laptop’s local calendar day for coverage and freshness.
- `apps/dashboard/playwright.config.ts` and `apps/dashboard/tests/ui/` — Cover synthetic import transitions, partial and empty coverage, report lookup and failure states.
- `docs/DASHBOARD_DESIGN.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document the workflow and record verification for review.

**Verification:** The production build and 12 Playwright tests passed. A read-only iPhone WebKit check against the local FastAPI and PostgreSQL services verified the overview, coverage, report, history and narrow layout with existing imports.

**Unchanged:** FastAPI, ingestion and database schema.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-09 — Select an overview coverage date
**Task:** Add historical daily coverage selection to VTL-E06-T002, with today as the default.

**Changed:**
- `apps/dashboard/app/page.tsx` and `apps/dashboard/app/globals.css` — Add the calendar picker, show the selected day and retain it on refresh.
- `apps/dashboard/lib/local-day.ts` and `apps/dashboard/lib/backend-api.ts` — Validate the selected date and use the existing one-day API window.
- `apps/dashboard/tests/ui/` — Verify the default day, older coverage, invalid dates and refresh behavior.
- `docs/DASHBOARD_DESIGN.md` and `docs/PROJECT_STATUS.md` — Document the date picker and record verification.

**Verification:** The production build and all 13 Playwright tests passed. The local iPhone WebKit check showed no observations for today and published coverage for December 8, 2026. Refresh retained the historical selection.

**Developer sign-off:** The developer checked historical coverage and the empty default day in the local dashboard, then approved VTL-E06-T002 on 2026-12-09.

**Unchanged:** Backend, import history and publication freshness rules.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-09 — Calculate daily heart series and baselines
**Task:** Implement VTL-E07-T001 daily cardiovascular calculations.

**Changed:**
- `backend/app/analytics/heart.py` — Calculate per-source daily values, sample counts and prior-only baselines, match SDNN reference hours and expose recorded workout zone definitions.
- `tests/analytics/test_heart.py` — Verify hand-calculated values, coverage edge cases and zone scope.
- `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document formulas, the Epic 6 merge and the results for T001 review.

**Verification:** Eight focused tests passed. The full backend suite passed 70 tests with two skips.
**Developer sign-off:** The developer approved VTL-E07-T001 on 2026-12-09.
**Unchanged:** API, dashboard, ingestion and database schema.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-10 — Publish cardiovascular views
**Task:** Implement VTL-E07-T002 so Heart and Overview agree on daily values and coverage.

**Changed:**
- `backend/app/api/metrics.py`, `backend/app/schemas/metrics.py` and `backend/app/services/metrics.py` — Publish private cardiovascular series, reference periods and supported workout coverage from the latest revisions.
- `apps/dashboard/app/heart/` and the Overview page — Add date-linked trends and daily readings with separate sources and fixed `Asia/Kolkata` reporting.
- `tests/fixtures/heart.json`, API tests and browser tests — Cross-check both views against the same synthetic measurements and workout coverage.
- `docs/DASHBOARD_DESIGN.md`, `docs/DATA_DICTIONARY.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document reporting windows, metric limits and verification.

**Verification:** The backend suite passed 72 tests with two existing skips. The production dashboard build and all 19 Playwright checks passed. Two read-only windows against locally published data returned HTTP 200 within the database timeout.
**Developer sign-off:** The developer approved VTL-E07-T002 on 2026-12-10.
**Unchanged:** Ingestion and database schema.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-10 — Reconcile sleep intervals into nights
**Task:** Implement VTL-E08-T001 nightly sleep reconciliation.

**Changed:**
- `backend/app/analytics/sleep.py` — Reconcile Apple Health sleep intervals into wake-dated nights with stage totals, conflict flags, nap classification and coverage-aware efficiency.
- `tests/analytics/test_sleep.py` — Verify synthetic source overlaps, local midnight and DST, gaps, naps and in-bed coverage.
- `docs/DATA_DICTIONARY.md`, `docs/DECISIONS.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Record the reconciliation policy, Epic 7 merge, and T001 review and verification.

**Verification:** All 12 focused tests passed. The full backend suite passed 84 tests with two existing skips.
**Developer sign-off:** The developer approved VTL-E08-T001 on 2026-12-10.
**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-10 — Publish nightly and longitudinal sleep views
**Task:** Implement VTL-E08-T002 so Overview and Sleep agree on the selected wake date.

**Changed:**
- `backend/app/api/metrics.py`, `backend/app/schemas/metrics.py`, `backend/app/services/metrics.py`, `backend/app/analytics/sleep.py` and `backend/app/main.py` — Publish the private sleep report with coverage, timing variation and optional owner-configured shortfall.
- `apps/dashboard/app/sleep/`, Overview and main navigation — Add a date-linked sleep summary, stage timeline and duration history with text equivalents.
- Backend and browser tests and `tests/fixtures/sleep.json` — Verify the API and dashboard against shared synthetic sleep records.
- `docs/DATA_DICTIONARY.md`, `docs/DASHBOARD_DESIGN.md`, `docs/DECISIONS.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document formulas, limits, configuration and verification.

**Verification:** The backend suite passed 94 tests with two existing skips. The production build and all 25 Playwright checks passed. Local sleep requests returned HTTP 200 within the dashboard timeout, and a read-only iPhone WebKit check confirmed that the selected night matched the Overview summary.
**Developer sign-off:** The developer approved VTL-E08-T002 on 2026-12-10.
**Unchanged:** N/A
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-11 — Reconcile activity intervals and summaries
**Task:** Implement VTL-E09-T001 daily activity reconciliation across devices with independent ring checks.

**Changed:**
- `backend/app/analytics/activity.py` — Apply device priority per metric, retain whole disjoint records, distinguish zero from missing evidence, and flag coverage gaps and ring discrepancies.
- `tests/analytics/test_activity.py` — Verify overlap handling, day boundaries, standing classifications, separate units and ring comparison outcomes.
- `docs/DATA_DICTIONARY.md`, `docs/DECISIONS.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Document the activity policy, Epic 8 merge, and Epic 9 progress.

**Verification:** All 13 focused tests passed. The full backend suite passed 107 tests with two skips for the opt-in export benchmark and Windows symlink permissions.
**Developer sign-off:** The developer approved VTL-E09-T001 on 2026-12-11.
**Unchanged:** Ingestion, storage, API, and dashboard.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-11 — Deliver workout history and activity views
**Task:** Implement VTL-E09-T002 daily and period movement reporting, workout history, and the Overview activity summary.

**Changed:**
- `backend/app/api/metrics.py`, `backend/app/schemas/activity.py`, `backend/app/services/activity.py`, `backend/app/services/metrics.py` and `backend/app/analytics/activity.py` — Publish private activity and workout reports using latest observations, reconciled daily values, and parent-linked workout details.
- `apps/dashboard/app/activity/`, the Overview page, navigation, styles, and backend client — Add date-linked movement summaries and workout history with device filtering and pagination.
- Backend and dashboard tests and `tests/fixtures/activity.json` — Check daily and period consistency, workout detail provenance, missing values, and stable pagination with a shared synthetic fixture.
- `docs/DATA_DICTIONARY.md`, `docs/DASHBOARD_DESIGN.md`, `docs/PROJECT_PLAN.md` and `docs/PROJECT_STATUS.md` — Record reporting windows, device filters, verification and review status.

**Verification:** The backend suite passed 108 tests with two existing skips. The production dashboard build and all 31 Playwright tests passed. The Windows test servers needed to be stopped after all browser tests finished. Local published-data checks confirmed matching daily values and counts across scopes, and iPhone WebKit confirmed the date-linked view on the local publication.
**Developer sign-off:** The developer approved VTL-E09-T002 on 2026-12-11.
**Unchanged:** Ingestion and database schema.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-11 — Add activity rings and workout trends
**Task:** Implement VTL-E09-T002-S02 with selected-day goal rings and month-to-date activity charts.

**Changed:**
- `backend/app/services/activity.py` and `backend/app/schemas/activity.py` — Return imported Move, Exercise and Stand goals and reconciled daily trend points from the existing activity report.
- `apps/dashboard/app/activity/`, `apps/dashboard/app/globals.css` and `apps/dashboard/lib/backend-api.ts` — Show goal rings, a selectable chart, and a table of daily values.
- Backend and dashboard tests and `tests/fixtures/activity.json` — Verify progress above goal, invalid and missing fields, trend gaps, and filtered workout counts.
- `docs/PROJECT_PLAN.md`, `docs/PROJECT_STATUS.md`, `docs/DATA_DICTIONARY.md` and `docs/DASHBOARD_DESIGN.md` — Record S01 and S02, chart inputs, and dashboard navigation.

**Verification:** The backend suite passed 109 tests with two existing skips. The production build and all 34 Playwright tests passed. A read-only iPhone WebKit check rendered all three imported goals and the 30-day November trend. The Activity period request now allows eight seconds after observed full-month responses exceeded five seconds.
**Unchanged:** Ingestion, database schema and workout history behavior.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-11 — Fix Activity chart hydration across locales
**Task:** Fix the date and number formatting mismatch reported during VTL-E09-T002-S02 review.

**Changed:**
- `apps/dashboard/app/activity/activity-visuals.tsx` and `activity-metrics.tsx` — Use explicit `en-IN` formatting on the server and browser, with UTC for trend dates.
- `apps/dashboard/tests/ui/activity.spec.ts` — Check that the server-rendered date survives hydration and the trend still updates in a browser using `de-DE`.

**Verification:** Reproduced the mismatch before the fix when the browser changed the server-rendered `1 Dec 2026` to `01.12.2026`. The production build and all 37 Playwright checks passed after the fix. The regression passed in Chromium and the iPhone and iPad WebKit profiles.
**Developer sign-off:** The developer approved VTL-E09-T002-S02 and the hydration fix on 2026-12-11.
**Unchanged:** Backend calculations and other dashboard formatting.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-11 — Estimate training load with workout coverage
**Task:** Implement VTL-E10-T001 using published workout durations, linked effort and recorded heart-rate zones.

**Changed:**
- `backend/app/analytics/load.py`, `backend/app/services/activity.py`, `backend/app/services/metrics.py`, and `backend/app/schemas/activity.py` — Report recent volume, separate recorded and estimated effort load, and zone exposure by matching bounds. Include workout, day and week coverage and suppress the prior weekly average for sparse reference periods.
- `apps/dashboard/app/activity/` and `apps/dashboard/lib/backend-api.ts` — Show the comparison and coverage in the Activity period view using the selected workout device.
- Backend and browser tests and `tests/fixtures/activity.json` — Verify windows, duration through pauses, effort conflicts and missingness, zone coverage, and the filtered dashboard.
- `docs/DATA_DICTIONARY.md`, `docs/DASHBOARD_DESIGN.md`, `docs/DECISIONS.md`, `docs/PROJECT_PLAN.md`, and `docs/PROJECT_STATUS.md` — Record the method, coverage limits, Epic 9 merge and T001 review status.

**Verification:** All 18 focused backend tests passed. The full backend suite passed 112 tests with two existing skips. The production build and all 40 Playwright checks passed. On Windows, the two test servers needed to be stopped after the browser checks finished. The first local period request timed out during concurrent verification. Three read-only retests returned HTTP 200 in 0.90–3.73 seconds with private cache headers. An iPhone WebKit read-only check rendered workout volume and recorded zones without horizontal overflow.
**Developer sign-off:** The developer approved VTL-E10-T001 on 2026-12-11.
**Unchanged:** Ingestion, database schema, and workout history behavior.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-11 — Show recovery indicators against personal baselines
**Task:** Implement VTL-E10-T002 and evaluate a combined score on synthetic inputs.

**Changed:**
- `backend/app/readiness.py`, the readiness schemas, and the existing reports — Compare same-source HRV and resting heart rate, eligible primary sleep duration, and completed-day training load. Return evidence counts, direction and reasons.
- `apps/dashboard/app/page.tsx`, `apps/dashboard/app/recovery-indicators.tsx`, and the dashboard client — Show the four comparisons and link to Activity on the last completed workout date.
- Backend and browser tests — Verify date cutoffs, coverage, zero spread, monotonic changes and sensitivity to weighting on synthetic cases.
- `docs/DECISIONS.md`, `docs/DATA_DICTIONARY.md`, `docs/DASHBOARD_DESIGN.md`, `docs/PROJECT_PLAN.md`, and `docs/PROJECT_STATUS.md` — Record the component rules, synthetic composite results and review status.

**Verification:** The 22 focused backend checks passed. The final full backend suite passed 119 tests with two existing skips. The production build and all 43 Playwright tests passed. The two Windows test servers needed to be stopped after the browser checks finished. An initial Heart request against the local publication returned 503 during concurrent verification. On retry, Heart, Sleep and Activity returned HTTP 200 with private cache headers in 0.73–2.11 seconds. iPhone WebKit rendered all four domains and the evidence link without horizontal overflow.
**Developer sign-off:** The developer approved VTL-E10-T002 on 2026-12-12.
**Unchanged:** Ingestion, database schema, and Activity training-load calculations.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-12 — Expand the recovery and dashboard roadmap
**Task:** Plan a unified dashboard, one explainable Recovery Readiness score, interactive training charts, and optional evidence-backed summaries.

**Changed:**
- `docs/PROJECT_PLAN.md` — Add E15 and E16 with task and subtask contracts. Put both before E12 and extend E12 to support validated chart links.
- `docs/DASHBOARD_DESIGN.md` and `docs/DECISIONS.md` — Record the daily overview design, training graph interactions and the score publication decision.
- `docs/PROJECT_STATUS.md` and `README.md` — Record the expanded scope and current progress.

**Verification:** Checked the epic order, task and subtask IDs, progress totals, and Markdown diff.
**Unchanged:** Application code and analytics.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-12 — Number future epics in execution order
**Task:** Align the upcoming epic numbers with the order of their dependencies.

**Changed:**
- `docs/PROJECT_PLAN.md` — Assign E12 to vitals and readiness, E13 to the dashboard and training charts, E14 to summaries and optional AI, E15 to privacy and reliability, and E16 to the local release. Update planned branch names, task IDs, subtask IDs and dependencies.
- `docs/PROJECT_STATUS.md`, `docs/DASHBOARD_DESIGN.md`, `docs/DECISIONS.md`, and `docs/VTL-E06-responsive-overview-and-design-system.md` — Update references to the new numbering.

**Verification:** Checked consecutive epic IDs, dependency order, branch prefixes and task references.
**Developer sign-off:** The developer approved the revised roadmap on 2026-12-12.
**Unchanged:** E01–E11 identifiers, the approved work count, and application code.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None

## 2026-12-12 — Document dashboard run modes
**Task:** Explain when to run the dashboard in development or production mode and how to switch on port 3000.

**Changed:**
- `README.md` — Add setup, development, production build and startup instructions, including when to reuse or rebuild a production build.

**Developer sign-off:** The developer approved the dashboard run mode documentation.
**Unchanged:** Application code and runtime configuration.
**Execution model:** Unchanged
**Breaking changes:** None
**New dependencies:** None
