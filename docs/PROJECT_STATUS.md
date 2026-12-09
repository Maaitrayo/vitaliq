# VITALIQ project status

**2026-12-09 · Responsive overview and design system · 47.1% approved**

| Item | Current state |
|---|---|
| Active epic | VTL-E06 is READY_FOR_APPROVAL on `epic/vtl-e06-dashboard-foundation`. |
| Active task | None. Both VTL-E06 tasks are COMPLETED. |
| Completed epics | 5 of 14 |
| Task review | The developer signed off on both VTL-E06 tasks on 2026-12-09. |
| Remaining epics | VTL-E06 through VTL-E14. VTL-E07 through VTL-E14 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | VTL-E05 merged into `main` in PR #5 at `d7eb664`. |
| T001 verification | Alembic identified one head (`2a412d4bfa46`) and rendered upgrade and downgrade SQL. Migration replay, model parity and synthetic constraint checks passed on a temporary PostgreSQL 18 cluster and on the local `vitaliq_test` database in a disposable schema |
| Local database connectivity | After an initial authentication failure, both `vitaliq` and `vitaliq_test` accepted the configured app credentials on port 5432. The cause of the first failure was unconfirmed |
| T002 verification | Seven API and storage tests passed. Uvicorn on loopback returned liveness 200 and readiness 503 before migration. Readiness returned 200 against a disposable PostgreSQL test schema at head. The developer applied the baseline to the local app database, confirmed readiness 200, and approved T002 |
| Intake prerequisite | Both expanded exports are in `data/inbox/apple-health/`. Primary XML sizes are 601,666,490 bytes in `apple_health_export_051226` and 607,847,280 bytes in `apple_health_export_081226`. |
| T002 benchmark | 283.92 s elapsed, 92.9 MiB peak importer working set, and 836.1 MiB staging relation growth. |
| Next action | Open the Epic 6 PR for review and merge before starting Epic 7. |

## Epic 2 implementation report

- **Storage:** Alembic baseline `2a412d4bfa46` is the single head. Upgrade and downgrade SQL rendered. PostgreSQL verification exercised upgrade, downgrade, re-upgrade, model parity, and constraints for source identity, workout associations, repeat imports, and observation revisions.
- **Backend:** All seven API and storage tests passed. The loopback service returned `200` for liveness and `503` for readiness before the baseline was installed. The API returned readiness `200` against PostgreSQL at head. The owner applied the baseline to the local app database and confirmed readiness `200`.
- **Failures and follow-up:** The initial authentication failure did not recur during retesting. Existing databases need the baseline applied before readiness succeeds.
- **Approval and merge** — The owner approved both tasks and Epic 2 on 2026-12-08. PR #2 merged into `main` at `ff9f59d`, closing Epic 2 and clearing the dependency for Epic 3.

## Epic 3 implementation report

- **Input and staging** — Both dated exports reproduced the S01 totals after path, size and stability validation. The full December 8 staging run matched 1,283,178 direct records, 1,346 workouts and 777 activity summaries.
- **Verification and follow-up** — Twenty regression tests passed, plus the separate full-export benchmark. One Windows symlink test was skipped for lack of creation privileges. The developer ran intake against the local application database and confirmed staged rows in pgAdmin. Run 1 was a new run and matched all three benchmark counts.
- **Approval and merge** — The developer approved Epic 3 on 2026-12-08 after confirming local staging in pgAdmin. PR #3 merged into `main` at `c1c836b`.

## Epic 4 implementation report

- **VTL-E04-T001 verification** — All 27 focused tests passed. The full suite passed 47 tests against the project environment, including PostgreSQL storage and intake tests. Windows symlink creation and the opt-in full-export benchmark were skipped.
- **VTL-E04-T002 verification** — Six integration tests covered repeated input, byte-different replay, overlap, revisions, effort links, rollback, retry, concurrent runs, and CLI output. The full suite passed 53 tests. Upgrade and downgrade SQL rendered. The Windows symlink test and opt-in full-export staging benchmark were skipped.
- **Migration and volume check** — A disposable schema promoted 25,000 synthetic records staged before the new migrations. A second run reconciled 25,000 duplicates and added zero observations. Promotion, replay, and a subsequent downgrade/re-upgrade check took 36.24 seconds.
- **Local promotion** — The developer reported successful promotion of staging run 1 as attempt 1. The report reconciled 1,287,004 staged positions into 1,274,243 accepted, 1,339 duplicates, and 11,422 rejected. It showed 1,272,120 new observations and 3,039 linked positions. Rejections were 11,380 `unsupported_type` and 42 `ambiguous_fingerprint`. Runtime and resource use were not measured.
- **CLI progress** — The full suite passed again with 53 tests and two skips. Integration tests verified interactive progress on stderr, parseable JSON on stdout, quiet non-interactive output, and saved-report replay.
- **December 5 overlap discrepancy** — Local promotion of run 2 succeeded but reported 1,064,238 new observations against the already published December 8 export. In a read-only sample of 1,279 top-level December 5 records, all had matching measurement fields in December 8. For 1,079, the device strings matched only after removing hexadecimal address values. The original source key hashed the full device string, so export-specific addresses prevented matching.
- **Source identity correction** — Observations, workouts, and summaries now use a shared source-key rule that excludes the leading `HKDevice` address. The full suite passed 55 tests with two skips. December 8 produced 1,271,751 observations in a disposable test schema, 369 fewer than the original run. The local application database still holds the earlier publications.
- **Full overlap replay** — After December 8, the corrected December 5 promotion reconciled all 1,273,549 staged positions. It added 1 observation and 0 revisions, recognized 1,262,165 duplicates, and rejected 11,383 positions. It linked 3,394 positions and reported zero ambiguous effort links, compared with 2,510 on the original local run. Copy, replay, and cleanup took 40 minutes 30 seconds. The test schema was removed.
- **Local rebuild verified** — After a full reset, the developer staged and promoted December 8 as run 1, then December 5 as run 2. Both promotion reports matched the disposable replay. Run 1 added 1,271,751 observations and run 2 added 1, for a combined 1,271,752. The developer signed off on T002 on 2026-12-08.
- **Follow-up** — Walking double support awaits verification of its XML percentage scale.

## Epic 5 implementation report

- **VTL-E05-T001 verification** — The full suite passed 59 tests with two skips using a writable pytest temporary directory. Contract checks ran against disposable PostgreSQL schemas. A read-only detail request over more than one million top-level positions initially hit the two-second timeout. It returned HTTP 200 in 3.95 seconds after the count query received a transaction-local 10-second limit.
- **VTL-E05-T002 verification** — The full suite passed 62 tests with two skips after creating the pytest temporary directory's parent. PostgreSQL used the existing metric/start-time index for both queries on 100,000 synthetic observations. The one-day observation page and daily coverage queries took 0.615 ms and 0.370 ms in the focused run. Read-only local checks returned HTTP 200 for a 100-sample observation page in 0.394 seconds and a 31-day, two-metric overview in 0.278 seconds. The local check recorded only status and timing.
- **Approval and merge** — The developer signed off on both tasks on 2026-12-09. PR #5 merged into `main` at `d7eb664`.

## Epic 6 implementation report

- **VTL-E06-T001** — The production build and all seven Playwright tests passed. Desktop Chromium verified sequential Tab order, skip navigation and keyboard activation. The iPhone 13 and iPad (gen 7) WebKit profiles verified visible focus on explicitly focused links, Enter activation, and touch navigation. All three profiles verified current-page labels, contrast, 44 px targets and layout without horizontal overflow. Physical iOS devices were outside this run.
- **Readiness** — A synthetic FastAPI-compatible service exercised loading, HTTP 503, and recovery after an explicit recheck. The browser kept requests on the dashboard origin, and the production readiness page sent `private` and `no-store` cache directives.
- **Developer sign-off** — The developer opened Overview, followed Check service status to Data Management, and confirmed that Check again returned Ready against the local database. The developer approved T001 on 2026-12-09.
- **VTL-E06-T002** — The production build and 12 Playwright tests passed. Synthetic cases covered processing, staging without publication, publication after refresh, prior-report access during failure, partial and empty coverage, malformed responses, service errors, history pagination, missing reports, year-end rollover, narrow layout, same-origin requests and private cache headers.
- **Read-only local check** — The iPhone WebKit profile opened the Overview, followed the last successful report, and returned to Data Management. Today’s coverage, staged counts, history and readiness rendered against the local FastAPI service and PostgreSQL. The check used existing imports and recorded only pass/fail outcomes.
- **Historical coverage** — The production build and all 13 Playwright tests passed after adding the date picker. Checks covered the default date, previous-day samples, selection across refresh and reload, and invalid dates. A read-only iPhone WebKit check against the local database confirmed that today had no samples, December 8, 2026 displayed published coverage, and refreshing kept December 8 selected.
- **Developer sign-off** — The developer checked published coverage on several historical dates and confirmed the default date correctly showed no observations. The developer approved T002 on 2026-12-09.
- **Review and merge** — Epic 6 is ready for approval. The PR from `epic/vtl-e06-dashboard-foundation` to `main` is pending. Physical iOS device verification remains in the release acceptance plan.

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **16 / 34 × 100 = 47.1%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
