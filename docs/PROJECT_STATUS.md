# VITALIQ project status

**2026-12-07 · Environment and repository foundation · 14.7% implementation complete**

| Item | Current state |
|---|---|
| Active epic | VTL-E01 is READY_FOR_APPROVAL on epic/vtl-e01-foundation |
| Active task | None. VTL-E01-T001 and VTL-E01-T002 are COMPLETED |
| Completed epics | 0 of 14 |
| In-progress / blocked tasks | None |
| Remaining epics | VTL-E01 through VTL-E14. VTL-E02 through VTL-E14 are LOCKED. [Ordered index](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | VTL-E01-T002. Owner verified Conda imports, clean npm install, initial PostgreSQL setup and safe rerun. Both SQLAlchemy connections returned the expected database and role |
| Current setup gaps | None for E01 acceptance. The audit records installed versions and maintenance patch targets |
| Later prerequisite | Place the original Apple Health ZIP in data/inbox/apple-health/ before E03 archive qualification |
| Next action | Commit and push T002 after owner authorization. PR creation requires separate permission. E02 stays locked until E01 is approved and merged |

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **5 / 34 × 100 = 14.7%** (rounded). A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
