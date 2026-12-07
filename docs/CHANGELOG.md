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
