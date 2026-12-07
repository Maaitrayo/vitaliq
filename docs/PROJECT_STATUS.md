# VITALIQ project status

**2026-12-07 · Environment and repository foundation · 5.9% implementation complete**

| Item | Current state |
|---|---|
| Active epic | VTL-E01 is IN_PROGRESS on epic/vtl-e01-foundation |
| Active task | VTL-E01-T001 is COMPLETED. VTL-E01-T002 is next and NOT_STARTED |
| Completed epics | 0 of 14 |
| In-progress / blocked tasks | None |
| Remaining epics | VTL-E01 through VTL-E14. VTL-E02 through VTL-E14 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | Verified both T001 subtasks. Git protection, runtime locations, PostgreSQL listener and disk headroom passed |
| Current setup gaps | Named Conda environment, frontend dependency resolution and authenticated PostgreSQL app/test access are pending under T002 |
| Later prerequisite | Place the original Apple Health ZIP in data/inbox/apple-health/ before E03 archive qualification |
| Next action | Begin T002 with the owner-run Conda setup and smoke test in the [environment audit](ENVIRONMENT_AUDIT.md). Prepare the npm manifest before owner installation |

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **2 / 34 × 100 = 5.9%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
