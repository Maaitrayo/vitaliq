# VITALIQ project status

**2026-12-12 · Recovery, readiness and training load · 56.8% of expanded roadmap approved**

| Item | Current state |
|---|---|
| Active epic | VTL-E10 is IN_PROGRESS on `epic/vtl-e10-recovery-load`. |
| Task status | VTL-E10-T001 is COMPLETED. VTL-E10-T002 is COMPLETED. |
| Completed epics | 9 of 16 |
| Remaining epics | E10 → E11 → E12 → E13 → E14 → E15 → E16. All epics after E10 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | VTL-E09 merged into `main` in PR #9 at `005052b`. |
| Next action | Epic 10 review and merge. |

The expanded roadmap adds overnight vitals and score feasibility in E12, a unified dashboard and interactive training-load graph in E13, and evidence-linked optional chart requests in E14. The approved implementation count is still 25 work items. The total grew from 35 to 44.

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
- **Review and merge** — PR #6 merged Epic 6 into `main` at `fe6e15d`. Physical iOS device verification remains in the release acceptance plan.

## Epic 7 implementation report

- **VTL-E07-T001** — The developer approved the plan and authorized test execution. The calculation uses the selected time zone, keeps stored sources separate, and matches SDNN history by local hour. The [data dictionary](DATA_DICTIONARY.md#daily-heart-series-and-baselines--vtl-e07-t001) records the units, formulas and coverage rules.
- **Verification** — All 8 synthetic heart tests passed, including the 28-day cutoff, exclusion of current and future values, outliers, missing days, mixed sources, zero baseline spread, local date assignment and workout zone scope. The full backend suite passed 70 tests with 2 skips for the opt-in export benchmark and Windows symlink permissions. A writable temporary directory and disabled pytest cache resolved a workspace cache warning.
- **Developer sign-off** — The developer approved VTL-E07-T001 on 2026-12-09. The developer confirmed separate source series and fixed `Asia/Kolkata` reporting for the heart and overview views in VTL-E07-T002.
- **VTL-E07-T002** — The Heart page and cardiovascular overview use the same private API, source series and `Asia/Kolkata` reporting dates. Trend details show the prior reference period and missing observations. Workout details report supported recorded zone time and the sample count for linked running heart rate.
- **Backend verification** — The full suite passed 72 tests with two existing skips. Initial checks on published data hit the two-second statement timeout. The latest-revision query now uses a lateral lookup per filtered observation. The two retested local windows returned HTTP 200 in 1.36 and 0.87 seconds, and one window exercised both supported and insufficient zone coverage. The local checks recorded timings and aggregate status only.
- **Dashboard verification** — The production build and all 19 Playwright checks passed. Desktop Chromium and the iPhone and iPad WebKit profiles verified date navigation, matching values and reference windows, sparse fitness data, workout coverage, service failure and narrow layouts. The cross-view check used the same synthetic fixture as the backend contract tests. Physical-device checks remain in the release acceptance plan.
- **Developer sign-off and merge** — The developer approved VTL-E07-T002 on 2026-12-10. PR #7 merged both approved tasks into `main` at `b1adfb6`.

## Epic 8 implementation report

- **VTL-E08-T001** — The developer approved the plan and authorized test execution. The calculation reconciles overlapping classifications, assigns the primary sleep episode to its local wake date, and retains naps, secondary overnight episodes and missing coverage. The [data dictionary](DATA_DICTIONARY.md#sleep-interval-reconciliation--vtl-e08-t001) records episode thresholds, conflict rules and efficiency requirements.
- **Focused verification** — All 12 synthetic sleep tests passed. Cases cover published category normalization, cross-midnight attribution, DST transitions, duplicate and conflicting stages, source precedence, naps, multi-day gaps and in-bed denominator requirements.
- **Backend verification** — The full suite passed 84 tests with two skips for Windows symlink permissions and the opt-in export benchmark. The first run could not create pytest's temporary directory under `.pytest_cache`. The rerun used a fresh ignored directory under `data/processed`.
- **Developer sign-off** — The developer approved VTL-E08-T001 on 2026-12-10.
- **VTL-E08-T002** — The developer approved the plan and authorized test execution. Sleep and Overview share the selected wake date. Sleep adds a stage timeline, episode and coverage details, 28 days of duration history, and seven-day timing variation. Optional shortfall uses an owner-set target. The [data dictionary](DATA_DICTIONARY.md#nightly-and-longitudinal-sleep-report--vtl-e08-t002) records the formulas and evidence requirements.
- **Backend verification** — The full suite passed 94 tests with two existing skips for Windows symlink permissions and the opt-in export benchmark. The first historical request hit the two-second database limit. The query plan used the existing metric index and latest-revision index, and Sleep now has a transaction-local 3.5-second query limit. Retested historical timeline, Overview summary and latest timeline requests returned HTTP 200 in 1.36, 0.97 and 0.93 seconds respectively, with private cache headers. The historical night matched the Overview summary. The read-only check recorded aggregate outcomes only.
- **Dashboard verification** — The production build and all 25 Playwright tests passed across desktop Chromium and the iPhone and iPad WebKit profiles. Playwright used the installed project-local browser cache. A read-only iPhone WebKit check against the local publication confirmed matching sleep duration, an accessible timeline, private cache policy and no horizontal overflow.
- **Developer sign-off and merge** — The developer approved VTL-E08-T002 on 2026-12-10. PR #8 merged both approved tasks into `main` at `e83ff70`.

## Epic 9 implementation report

- **VTL-E09-T001** — The developer approved implementation and test execution on 2026-12-11. Daily reconciliation uses device priority independently per metric, reports partial coverage, and compares active energy, exercise minutes and stood hours with imported ring summaries. The [data dictionary](DATA_DICTIONARY.md#daily-activity-reconciliation--vtl-e09-t001) defines the calculation and coverage flags.
- **Focused verification** — All 13 synthetic activity tests passed. They cover source precedence, disjoint and partially overlapping intervals, midnight boundaries, measured zero, separate units, repeated stand hours and ring comparison outcomes. The local export was checked for ring field names and the active-energy unit.
- **Backend verification** — The full suite passed 107 tests with two skips for the opt-in export benchmark and Windows symlink permissions.
- **Developer sign-off** — The developer approved VTL-E09-T001 on 2026-12-11.
- **VTL-E09-T002** — The developer approved implementation and test execution on 2026-12-11. Activity and Overview share the selected day's reconciled movement totals. Activity also shows week-to-date and month-to-date coverage and paginated workouts with recorded duration, elapsed time, statistics, effort provenance, and device filters.
- **Backend verification** — The full suite passed 108 tests with two skips for the opt-in export benchmark and Windows symlink permissions. Initial longer requests hit the two-second PostgreSQL timeout. A set-based latest-revision lookup reduced the measured November query from about 1.57 to 0.78 seconds. Retests against published data returned HTTP 200 for both daily and period scopes. The full November period request took 3.75 seconds end to end. Selected-day totals and workout counts agreed between scopes on each checked date, and the responses used `no-store`.
- **Dashboard verification** — The production build and all 31 Playwright tests passed across Chromium and the iPhone and iPad WebKit profiles. On Windows, the two Playwright test servers needed to be stopped after the tests finished before the runner returned its summary. A read-only iPhone WebKit check against published data confirmed matching daily steps, visible period summaries, workout history availability and no horizontal overflow.
- **Developer sign-off** — The developer approved the original workout history and activity views on 2026-12-11. This work is now tracked as VTL-E09-T002-S01 at `fc8d004`.
- **VTL-E09-T002-S02** — The developer approved implementation and verification of imported Move, Exercise and Stand rings, with selectable month-to-date trends.
- **Visualization verification** — The backend suite passed 109 tests with two existing skips. The production build and all 34 Playwright tests passed across desktop, iPhone and iPad profiles. The Windows test servers needed to be stopped after the tests finished before the runner printed its summary. On the local publication, iPhone WebKit rendered all three imported goals and the 30-day November trend without horizontal overflow.
- **Full-month response time** — Local November responses took up to 5.92 seconds before the dashboard timeout was adjusted. Profiling measured about one second for the observation query, with most remaining time spent preparing and reconciling observations. The Activity period request now allows eight seconds, and the November dashboard check passed.
- **Hydration verification and sign-off** — Activity renders dates and numbers consistently across server and browser locales. All 37 Playwright tests passed, including the locale mismatch regression on desktop, iPhone and iPad profiles. The developer approved S02 and the hydration fix on 2026-12-11.

## Epic 10 implementation report

- **VTL-E10-T001** — The developer approved implementation and test execution. Activity shows observed workout volume, separate recorded and estimated effort load, and zone exposure by matching recorded bands. The [data dictionary](DATA_DICTIONARY.md#training-load--vtl-e10-t001) records the reference windows and coverage rules.
- **Backend verification** — All 18 focused tests passed. The full suite passed 112 tests with two existing skips for Windows symlink permissions and the opt-in export benchmark. The first local month-end period request timed out during concurrent verification. A follow-up measured 0.12 seconds for training load in isolation. Three read-only period API retests returned HTTP 200 in 0.90–3.73 seconds and sent `no-store`.
- **Dashboard verification** — The production build and all 40 Playwright checks passed across desktop Chromium and iPhone and iPad WebKit. The Windows test servers needed to be stopped after the browser checks finished. A read-only iPhone WebKit check against the local publication showed workout volume and recorded zone exposure with private cache headers and no horizontal overflow.
- **Developer sign-off** — The developer approved VTL-E10-T001 on 2026-12-11.
- **VTL-E10-T002** — The developer approved implementation and test execution. Overview reports the four component comparisons and their coverage. The [synthetic evaluation](DECISIONS.md#synthetic-composite-evaluation-for-vtl-adr-013) records how missing evidence and weight changes affected the candidate composite.
- **Backend verification** — All 22 focused checks passed. The final full backend suite passed 119 tests with two existing skips. An initial Heart request against the local publication returned 503 during concurrent verification. On retry, Heart, Sleep and Activity returned HTTP 200 with private cache headers in 0.73–2.11 seconds.
- **Dashboard verification** — The production build and all 43 Playwright tests passed across desktop Chromium and iPhone and iPad WebKit. The Windows test servers needed to be stopped after the browser checks finished. A read-only iPhone WebKit check against the local publication rendered all four domains without horizontal overflow and verified the prior-day Activity link target.
- **Developer sign-off** — The developer approved VTL-E10-T002 on 2026-12-12.

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 22 undivided tasks plus 22 subtasks under 10 parent tasks, giving **44 units**. Completed units / total units × 100 = **25 / 44 × 100 = 56.8%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
