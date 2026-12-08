# VITALIQ project status

**2026-12-08 · Export inspection and streaming intake · 23.5% implementation complete**

| Item | Current state |
|---|---|
| Active epic | VTL-E03 is IN_PROGRESS on `epic/vtl-e03-export-intake` |
| Active task | VTL-E03-T001 · Qualify expanded XML input |
| Completed epics | 2 of 14 |
| Task review | VTL-E03-T001-S01 is COMPLETED and developer-approved. The synthetic test passed, both XML scans completed, both integrity checks matched, and December 5 matched the recorded baseline. |
| Remaining epics | VTL-E03 through VTL-E14. VTL-E04 through VTL-E14 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | VTL-E02 approved and merged into `main` in PR #2 at `ff9f59d` |
| T001 verification | Alembic identified one head (`2a412d4bfa46`) and rendered upgrade and downgrade SQL. Migration replay, model parity and synthetic constraint checks passed on a temporary PostgreSQL 18 cluster and on the local `vitaliq_test` database in a disposable schema |
| Local database connectivity | After an initial authentication failure, both `vitaliq` and `vitaliq_test` accepted the configured app credentials on port 5432. The cause of the first failure was unconfirmed |
| T002 verification | Seven API and storage tests passed. Uvicorn on loopback returned liveness 200 and readiness 503 before migration. Readiness returned 200 against a disposable PostgreSQL test schema at head. The developer applied the baseline to the local app database, confirmed readiness 200, and approved T002 |
| Intake prerequisite | Both expanded exports are in `data/inbox/apple-health/`. Primary XML sizes are 601,666,490 bytes in `apple_health_export_051226` and 607,847,280 bytes in `apple_health_export_081226`. |
| Next action | Plan VTL-E03-T001-S02 input validation and resource limits. |

## Epic 2 implementation report

- **Storage:** Alembic baseline `2a412d4bfa46` is the single head. Upgrade and downgrade SQL rendered. PostgreSQL verification exercised upgrade, downgrade, re-upgrade, model parity, and constraints for source identity, workout associations, repeat imports, and observation revisions.
- **Backend:** All seven API and storage tests passed. The loopback service returned `200` for liveness and `503` for readiness before the baseline was installed. The API returned readiness `200` against PostgreSQL at head. The owner applied the baseline to the local app database and confirmed readiness `200`.
- **Failures and follow-up:** The initial authentication failure did not recur during retesting. Existing databases need the baseline applied before readiness succeeds.
- **Approval and merge** — The owner approved both tasks and Epic 2 on 2026-12-08. PR #2 merged into `main` at `ff9f59d`, closing Epic 2 and clearing the dependency for Epic 3.

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **8 / 34 × 100 = 23.5%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
