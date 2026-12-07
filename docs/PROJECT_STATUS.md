# VITALIQ project status

**2026-12-07 · Database and backend foundation · 14.7% implementation complete**

| Item | Current state |
|---|---|
| Active epic | VTL-E02 is IN_PROGRESS on epic/vtl-e02-database-backend |
| Active task | VTL-E02-T001 is IN_REVIEW |
| Completed epics | 1 of 14 |
| In-progress / blocked tasks | T001 awaits developer review. T002 awaits T001 review and authorization |
| Remaining epics | VTL-E02 through VTL-E14. VTL-E03 through VTL-E14 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | VTL-E01 approved and merged in PR #1 at `6450d7a` |
| T001 verification | Alembic identified one head (`2a412d4bfa46`) and rendered upgrade and downgrade SQL. Migration replay, model parity and synthetic constraint checks passed on a temporary PostgreSQL 18 cluster and on the local `vitaliq_test` database in a disposable schema |
| Local database connectivity | After an initial authentication failure, both `vitaliq` and `vitaliq_test` accepted the configured app credentials on port 5432. The cause of the first failure was unconfirmed |
| Later prerequisite | Place the original Apple Health ZIP in data/inbox/apple-health/ before E03 archive qualification |
| Next action | Developer reviews T001 before opening VTL-E02-T002 |

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **5 / 34 × 100 = 14.7%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
