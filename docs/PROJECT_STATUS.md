# VITALIQ project status

**2026-12-05 · Planning review · 0% implementation complete**

| Item | Current state |
|---|---|
| Current phase | Initial assessment and roadmap delivered for owner review |
| Active epic / active task | None authorized. VTL-E01 is NOT_STARTED. First proposed task is VTL-E01-T001, verify prerequisites and protect the inbox |
| Completed epics | 0 of 14 |
| In-progress / blocked tasks | None. All 28 tasks and 11 subtasks are NOT_STARTED |
| Remaining epics | VTL-E01 plus VTL-E02 through VTL-E14. The latter 13 are LOCKED. [Ordered index and branch names](PROJECT_PLAN.md#epic-index) |
| Last completed milestone | Planning-only repository and environment audit, read-only export inventory and roadmap preparation |
| Current blockers | Explicit roadmap approval before E01. Named environment and frontend dependencies missing. Authenticated PostgreSQL access and capacity unverified. These are E01 setup items |
| Later prerequisite | Original Apple Health ZIP required in data/inbox/apple-health/ to qualify archive handling in E03. Expanded XML is present and inventoried |
| Next action | Owner reviews roadmap and proposed ADRs, then explicitly authorizes E01. Baseline the planning materials and agreed ignore rules on main before opening epic/vtl-e01-foundation |
| Verification to date | Read-only XML counting pass completed. Tool versions, service, listener and ignore coverage checked. No application test suite exists yet |

## Calculation

Use verified **leaf work items**. Count each undivided task once and each subtask of a divided task once. There are 23 undivided tasks plus 11 subtasks under 5 parent tasks, giving **34 units**. Completed units / total units × 100 = **0 / 34 × 100 = 0%**. A parent and its children never both earn credit. A deferred or blocked unit earns no credit. Change the denominator only for documented, approved scope changes. Epic approval/merge state is tracked separately.

## Session handoff

Read [the master plan](PROJECT_PLAN.md), this file and [the decision log](DECISIONS.md). Confirm the explicit authorization and preceding merge before opening an epic branch. Update this page with the active IDs, tested acceptance criteria, failures, pending owner decisions and next allowed action at the end of each session. The [environment audit](ENVIRONMENT_AUDIT.md) contains owner-run setup and login checks. The [dictionary](DATA_DICTIONARY.md) contains aggregate inventory only.
