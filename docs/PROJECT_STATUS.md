# VITALIQ project status

**2026-12-08 · Normalization and import management · 32.4% approved**

| Item | Current state |
|---|---|
| Active epic | VTL-E04 is IN_PROGRESS on `epic/vtl-e04-import-management`. |
| Active task | None. VTL-E04-T001 is COMPLETED. |
| Completed epics | 3 of 14 |
| Task review | The developer signed off on VTL-E04-T001 on 2026-12-08. The full suite passed 47 tests, with two skips. |
| Remaining epics | VTL-E04 through VTL-E14. VTL-E05 through VTL-E14 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | VTL-E03 approved and merged into `main` in PR #3 at `c1c836b`. |
| T001 verification | Alembic identified one head (`2a412d4bfa46`) and rendered upgrade and downgrade SQL. Migration replay, model parity and synthetic constraint checks passed on a temporary PostgreSQL 18 cluster and on the local `vitaliq_test` database in a disposable schema |
| Local database connectivity | After an initial authentication failure, both `vitaliq` and `vitaliq_test` accepted the configured app credentials on port 5432. The cause of the first failure was unconfirmed |
| T002 verification | Seven API and storage tests passed. Uvicorn on loopback returned liveness 200 and readiness 503 before migration. Readiness returned 200 against a disposable PostgreSQL test schema at head. The developer applied the baseline to the local app database, confirmed readiness 200, and approved T002 |
| Intake prerequisite | Both expanded exports are in `data/inbox/apple-health/`. Primary XML sizes are 601,666,490 bytes in `apple_health_export_051226` and 607,847,280 bytes in `apple_health_export_081226`. |
| T002 benchmark | 283.92 s elapsed, 92.9 MiB peak importer working set, and 836.1 MiB staging relation growth. |
| Next action | Plan VTL-E04-T002. |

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
- **Follow-up** — Walking double support awaits verification of its XML percentage scale. Full-export promotion and bounded reconciliation are T002 work.

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **11 / 34 × 100 = 32.4%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
