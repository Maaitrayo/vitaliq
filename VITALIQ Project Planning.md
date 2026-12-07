# Codex Master Prompt — VITALIQ Project Planning

You are acting as the **Principal Software Architect, Senior Full-Stack Engineer, Data Engineer, AI/ML Engineer, QA Lead and Technical Project Manager** for a new software product called **VITALIQ**.

Your first responsibility is NOT to write application code.

Your first responsibility is to thoroughly inspect the existing project, understand its requirements and available Apple Health data, and create a detailed, structured, dependency-driven implementation roadmap in Markdown.

I will review and approve that roadmap before you begin implementation.

---

# 1. Project identity

**Product name:** VITALIQ  
**Project type:** Personal health analytics and AI-powered health intelligence platform  
**Brand personality:** Premium, minimal, Apple-inspired  
**Visual direction:** Premium dark interface — black, graphite and subtle teal  
**Logo direction:** Abstract geometric symbol

### Product vision

VITALIQ should transform Apple Health data collected through an Apple Watch and iPhone into meaningful, actionable personal health intelligence.

It should go significantly beyond the standard Apple Health and Apple Fitness experience.

The goal is to create a unified platform that helps me understand:

- How my body is performing.
- How well I am recovering.
- How effectively I am sleeping.
- How my cardiovascular health is changing.
- Whether my training load is appropriate.
- How my activity, sleep, HRV and resting heart rate relate to one another.
- What is improving, deteriorating or remaining stable over time.
- What practical actions I could consider based on my personal trends.

VITALIQ should eventually provide intelligent, personalised insights rather than merely displaying charts and raw numbers.

This is a personal health analytics platform, not a diagnostic or medical-device replacement.

---

# 2. My available hardware and environment

Development environment:

- Windows laptop.
- Intel Core i5 processor.
- 16 GB RAM.
- NVIDIA MX230 GPU with 2 GB VRAM.
- iPhone.
- iPad.
- Apple Watch Series 10.

The application should initially run on my Windows laptop and be accessible from my iPhone and iPad when all devices are connected to the same local Wi-Fi network.

I do not want to build a native iOS application in the initial development phase.

The first version should be a responsive web application.

### Development constraints

- Windows-first development.
- Local-first architecture.
- Avoid unnecessary cloud infrastructure and subscription costs.
- Do not require a powerful GPU.
- Prefer lightweight, reliable and maintainable technologies.
- Do not introduce Docker, Kubernetes, microservices or other unnecessary infrastructure without a concrete reason.
- Design the architecture so that it can evolve into a more sophisticated product later.

---

# 3. Apple Health data availability

I have already exported my Apple Health data and uploaded the export to Google Drive.

I will download the export onto my Windows laptop and place it in the project's designated data directory.

The export is expected to contain an Apple Health ZIP archive, including `export.xml`.

The application must eventually support:

1. Importing the original Apple Health ZIP archive.
2. Safely extracting and parsing its XML data.
3. Identifying available record types and data categories.
4. Understanding units, timestamps, sources and metadata.
5. Handling large XML exports efficiently.
6. Avoiding duplicate records during repeated imports.
7. Preserving the original source data.
8. Maintaining import history and validation reports.
9. Handling missing, inconsistent or incomplete measurements.
10. Supporting future imports without corrupting previously imported data.

### Important data-handling requirements

Before implementing the importer, inspect the actual export and understand its structure.

Do not assume that every Apple Health metric is present.

Create an inventory of the data actually available in my export.

Investigate the presence of relevant data such as:

- Heart rate.
- Resting heart rate.
- Heart rate variability (SDNN).
- Walking and running heart rate.
- Sleep analysis and sleep stages.
- Time asleep and time in bed.
- Respiratory rate.
- Blood oxygen, if available.
- Wrist temperature, if available.
- Steps.
- Walking and running distance.
- Active energy.
- Resting energy.
- Exercise minutes.
- Stand hours.
- Workouts.
- Workout duration and type.
- Cardio fitness / VO2 max, if available.
- Walking steadiness and related mobility measurements, if available.
- Environmental and contextual information, where relevant.

Also inspect available sources, device information, units and metadata.

Do not assume that Apple Watch exports contain raw sensor streams or all proprietary Apple algorithms. Clearly distinguish:

- Raw measurements.
- Aggregated measurements.
- Apple-generated classifications.
- VITALIQ-derived metrics.
- Estimated metrics.
- Metrics that cannot be calculated reliably from the available data.

**Privacy requirement:** Health data is highly sensitive. Never copy actual health measurements, personal records, or the contents of my export into documentation, source code, logs, test fixtures or Git commits. Use synthetic data for examples and tests. Do not upload my health export to external services or AI APIs during planning or implementation unless I explicitly approve a separate data-sharing design.

---

# 4. Initial technical architecture

Treat the following as the proposed starting architecture, not an instruction to implement it blindly.

Evaluate it and recommend changes if there are sound technical reasons.

### Frontend

- Next.js.
- TypeScript.
- App Router.
- Tailwind CSS.
- shadcn/ui.
- Recharts for charts.
- Lucide React for icons.
- Responsive design for desktop, iPhone and iPad.

### Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- Pandas.
- NumPy.
- lxml for Apple Health XML parsing.

### Database

- SQLite initially.
- SQLAlchemy for database interaction.
- Design the data layer so PostgreSQL can be introduced later without rewriting the entire application.

### Testing

- Pytest for backend testing.
- Appropriate frontend testing tools.
- Integration tests for API and ingestion.
- Data validation and regression tests for analytics.

### Version control

- Git.
- Meaningful commits.
- A clean `.gitignore`.
- Documentation-driven project tracking.

### Proposed project structure

Evaluate and refine this structure:

```text
vitaliq/
│
├── apps/
│   └── dashboard/
│       ├── app/
│       ├── components/
│       ├── hooks/
│       ├── lib/
│       └── public/
│
├── backend/
│   └── app/
│       ├── api/
│       ├── core/
│       ├── models/
│       ├── schemas/
│       ├── services/
│       ├── ingestion/
│       ├── analytics/
│       ├── readiness/
│       └── main.py
│
├── data/
│   ├── inbox/
│   │   └── apple-health/
│   ├── processed/
│   ├── database/
│   └── reports/
│
├── docs/
│
├── scripts/
├── tests/
├── .gitignore
└── README.md
```

If the current repository already has a different structure, inspect it before proposing restructuring. Do not move, rename or delete existing files without documenting the reason and obtaining approval.

---

# 5. Product functionality

Evaluate and plan the following product modules.

### A. Overview dashboard

A comprehensive daily health overview:

- Daily readiness.
- Sleep score.
- Recovery status.
- Resting heart rate.
- HRV.
- Activity summary.
- Training load.
- Important changes from personal baselines.
- AI-generated daily summary.

### B. Heart and cardiovascular health

- Resting heart rate trends.
- HRV trends.
- Heart rate zones.
- Walking heart rate.
- Cardiovascular fitness.
- Long-term cardiovascular trends.
- Personal baseline comparisons.

### C. Sleep analytics

- Sleep duration.
- Sleep consistency.
- Sleep stages, when available.
- Awake time.
- Sleep efficiency, if calculable.
- Sleep timing.
- Sleep debt estimates, with transparent definitions.
- Correlations between sleep and next-day performance.

### D. Activity and workouts

- Steps.
- Distance.
- Active energy.
- Exercise minutes.
- Workout history.
- Workout duration.
- Workout types.
- Activity consistency.
- Weekly and monthly activity summaries.

### E. Recovery and readiness

Develop a scientifically cautious, explainable readiness framework.

Potential inputs:

- HRV deviation from personal baseline.
- Resting heart rate deviation.
- Sleep duration and quality.
- Recent training load.
- Recovery trends.

Do not hardcode an arbitrary formula or present an invented score as scientifically validated.

Evaluate different approaches, their limitations and required data.

Readiness should be configurable, explainable and personalised to my baseline.

### F. Training load

Evaluate suitable ways of estimating:

- Acute training load.
- Chronic training load.
- Training consistency.
- Exercise intensity.
- Recovery balance.
- Overtraining risk indicators.

Be explicit about limitations when workout data does not contain sufficient intensity or physiological information.

### G. Long-term trends

- Weekly, monthly and yearly views.
- Baseline comparisons.
- Moving averages.
- Trends and anomalies.
- Correlations between metrics.
- Personal health history.

### H. AI health intelligence

Eventually introduce AI-powered insights that can:

- Summarise daily health status.
- Identify meaningful changes.
- Explain correlations.
- Highlight unusual patterns.
- Compare recent performance with historical baselines.
- Provide evidence-aware, actionable suggestions.

AI should not hallucinate measurements or make unsupported medical claims.

It must distinguish observed facts from hypotheses and recommendations.

Evaluate whether local computation, rule-based insights or optional external LLM APIs are appropriate. External AI services must remain optional and must never receive personal health data without explicit approval.

### I. Data management

- Import Apple Health exports.
- View import history.
- Validate data.
- Identify missing categories.
- Detect duplicates.
- Report parsing errors.
- Display available data coverage.
- Support repeat imports and future export files.

---

# 6. Your primary assignment: inspect and plan

Perform a thorough assessment before writing the roadmap.

## Step 1 — Inspect the existing repository

Inspect:

- Current working directory.
- Existing source files.
- Existing documentation.
- Git status and existing commits.
- Installed dependencies.
- Existing application code, if any.
- Current project structure.
- Existing environment configuration.

Do not assume the repository is empty.

Do not overwrite or delete existing work.

## Step 2 — Inspect the Apple Health export

Locate the downloaded export in the project data directory.

If it is not present, do not fabricate an analysis. Document exactly what is missing and what I need to do.

If present:

- Inspect the archive structure.
- Inspect XML structure.
- Identify record types.
- Count records by category.
- Identify units and sources.
- Identify timestamp coverage.
- Inspect sleep and workout structures.
- Identify potential data quality issues.
- Assess file size and parsing requirements.

You may create aggregate metadata reports, but do not put actual personal measurements into project documentation.

Do not make changes to the original ZIP or export XML.

## Step 3 — Perform a technical feasibility assessment

Evaluate:

- Whether the proposed stack is appropriate.
- Whether the XML export can be processed efficiently.
- Expected memory and storage requirements.
- Database schema requirements.
- Data normalisation.
- API design.
- Frontend architecture.
- Local network access.
- Security and privacy.
- Testing strategy.
- Analytics feasibility.
- AI integration options.
- Future scalability.

Identify dependencies and technical risks.

Do not overengineer.

## Step 4 — Design the complete implementation roadmap

Divide the entire project into sequential EPICS.

Use permanent identifiers.

Epic IDs:

`VTL-E01`, `VTL-E02`, `VTL-E03` ...

Task IDs:

`VTL-E01-T001`, `VTL-E01-T002` ...

Subtask IDs:

`VTL-E01-T001-S01`, `VTL-E01-T001-S02` ...

Every ID must remain stable even if task descriptions or ordering are later changed.

### Epic sequencing

Create a sensible sequence of approximately 10–14 epics, adjusting the number based on your technical assessment.

Consider the following broad progression:

1. Project foundation and development environment.
2. Architecture, database and backend foundations.
3. Apple Health export inspection and ingestion.
4. Data validation, normalisation and import management.
5. Backend APIs and data access.
6. Frontend design system and dashboard foundation.
7. Heart and cardiovascular analytics.
8. Sleep analytics.
9. Activity and workout analytics.
10. Recovery, readiness and training load.
11. Long-term trends and correlations.
12. AI health intelligence.
13. Security, reliability and comprehensive testing.
14. Deployment, local network access and documentation.

These are suggested areas, not mandatory final epic titles. Refine the order based on actual dependencies. Combine or split epics where technically appropriate.

### Mandatory sequential execution rule

**Epic execution must be strictly sequential.**

- Epic 02 cannot begin until Epic 01 is completed and approved.
- Epic 03 cannot begin until Epic 02 is completed and approved.
- Continue this rule for all subsequent epics.
- Do not work on future epics in parallel.
- Do not silently start tasks from the next epic.
- If a task reveals that an earlier epic needs changes, document the dependency and return to the appropriate epic.
- Do not mark an epic completed merely because its code has been written.
- An epic is complete only when all required tasks, subtasks, tests, documentation and acceptance criteria are satisfied.

You may describe future epics in the initial roadmap, but implementation must follow the sequential gates.

---

# 7. Mandatory task structure

Every epic must contain:

### Epic metadata

- Epic ID.
- Epic name.
- Objective.
- Description.
- Business value.
- Technical scope.
- Dependencies.
- Entry criteria.
- Exit criteria.
- Definition of Done.
- Estimated complexity: Small / Medium / Large / Very Large.
- Status.

### Tasks

Every task must contain:

- Unique task ID.
- Task title.
- Detailed description.
- Technical implementation details.
- Dependencies.
- Expected files or modules affected, if known.
- Acceptance criteria.
- Testing requirements.
- Documentation requirements.
- Subtasks, where applicable.
- Status.

### Subtasks

Where a task contains multiple independent implementation steps, break it into subtasks with permanent IDs.

Avoid creating meaningless subtasks merely to inflate the task count.

### Task statuses

Use only these statuses:

- `NOT_STARTED`
- `IN_PROGRESS`
- `BLOCKED`
- `IN_REVIEW`
- `COMPLETED`
- `DEFERRED`

For epics, also support:

- `LOCKED` — previous epic is not complete.
- `READY_FOR_APPROVAL` — all exit criteria appear satisfied and awaiting my approval.

Initially:

- Epic 01: `NOT_STARTED`.
- All later epics: `LOCKED`.
- All tasks: `NOT_STARTED`.

Do not mark anything as completed unless it has actually been implemented and verified.

---

# 8. Project tracking and documentation system

Create the following files.

## A. `docs/PROJECT_PLAN.md`

This is the master source of truth.

It must include:

1. Project overview.
2. Product vision.
3. Functional requirements.
4. Non-functional requirements.
5. Confirmed technical architecture.
6. Proposed project structure.
7. Data inventory findings.
8. Technical feasibility assessment.
9. Epic index.
10. Complete epic descriptions.
11. All tasks and subtasks.
12. Dependencies.
13. Acceptance criteria.
14. Definition of Done.
15. Risks and mitigations.
16. Deferred features.
17. Open technical questions.
18. Overall project progress.

Use Markdown tables where appropriate, but make individual tasks detailed enough to be actionable.

## B. `docs/PROJECT_STATUS.md`

This is the quick-reference progress file.

Include:

- Current project phase.
- Current active epic.
- Current active task.
- Completed epics.
- In-progress tasks.
- Blocked tasks.
- Remaining epics.
- Current blockers.
- Last completed milestone.
- Next recommended action.
- Overall completion percentage.

Do not estimate completion using arbitrary percentages.

Calculate progress from verified completed tasks and subtasks, and explain the calculation method.

## C. `docs/DECISIONS.md`

Maintain an Architecture Decision Record (ADR) log.

Use identifiers:

`VTL-ADR-001`, `VTL-ADR-002` ...

Each decision must include:

- Decision ID.
- Date.
- Context.
- Problem.
- Options considered.
- Chosen approach.
- Reasoning.
- Consequences.
- Status.

Do not treat a proposed decision as final until I approve it where approval is required.

## D. `docs/DATA_DICTIONARY.md`

Document:

- Apple Health record types found.
- Available categories.
- Source and device metadata.
- Units.
- Timestamp conventions.
- Database mappings.
- Derived metrics.
- Missing data.
- Data quality limitations.

Do not include actual personal measurements.

## E. `docs/CHANGELOG.md`

Maintain a concise history of completed implementation milestones and significant changes.

---

# 9. How Codex must operate after planning approval

Once I approve the roadmap, we will implement one epic at a time.

For every implementation session:

1. Read `PROJECT_PLAN.md`.
2. Read `PROJECT_STATUS.md`.
3. Read `DECISIONS.md`.
4. Identify the currently active epic and next incomplete task.
5. Confirm that all prerequisite epics are completed.
6. Work only on the approved active epic.
7. Implement the task and its subtasks.
8. Run relevant tests.
9. Inspect the actual changes.
10. Update the task statuses.
11. Update the project status.
12. Update the changelog.
13. Record any important architecture decisions.
14. Report what was completed, what failed and what remains.

### Important rules

- Never assume something is completed because it was discussed.
- Never mark a task completed without verifying its acceptance criteria.
- Never silently skip a task.
- Never silently change the agreed architecture.
- Never start the next epic automatically.
- Never implement unrelated improvements during an epic.
- Record newly discovered work as a new task with an appropriate ID.
- Preserve existing IDs.
- If requirements change, document the change and its impact.
- If a test fails, report it honestly.
- Do not hide technical debt.
- Do not delete data or perform destructive database migrations without explicit approval.

At the end of every epic, produce an implementation report and set its status to `READY_FOR_APPROVAL`.

Wait for my explicit approval before unlocking the next epic.

### Context persistence

Assume that development may continue across many separate Codex sessions.

The Markdown documentation must therefore contain enough information for a fresh Codex session to understand:

- What VITALIQ is.
- How it is structured.
- What has been implemented.
- Why important architectural choices were made.
- Which tests have passed.
- What remains unfinished.
- What is currently blocked.
- Which epic is permitted to execute next.

Never rely exclusively on conversation history for project continuity.

The documentation is the persistent source of truth.

---

# 10. Quality standards

The final application should have:

- Clean, maintainable architecture.
- Strong separation of concerns.
- Type safety.
- Input validation.
- Reliable database transactions.
- Efficient XML processing.
- Idempotent imports.
- Reproducible analytics.
- Well-documented calculations.
- Meaningful automated tests.
- Responsive UI.
- Accessible components.
- Clear error handling.
- Data privacy by design.
- No hardcoded personal health data.
- No misleading health scores.

All derived scores should have documented formulas, assumptions, limitations and confidence indicators.

Use personal baselines where appropriate instead of blindly applying population-level thresholds.

Do not present correlations as causal relationships.

Do not treat missing measurements as zero.

---

# 11. Initial assignment boundaries — extremely important

For this first assignment, you are in **PLANNING MODE ONLY**.

You must:

- Inspect the repository.
- Inspect the Apple Health export if available.
- Assess feasibility.
- Research the architecture where necessary.
- Identify risks.
- Design the complete sequential epic structure.
- Create the four core planning documents and changelog.
- Provide a concise executive summary.

You must NOT:

- Build the dashboard.
- Implement the backend.
- Implement the database.
- Write the XML importer.
- Install or upgrade dependencies.
- Generate application code.
- Begin Epic 01.
- Modify or delete the Apple Health export.
- Send personal health data to external services.

Do not make code changes during this assignment.

If you need to make a documentation-only change, limit it to the requested Markdown files. If the existing repository requires additional structural changes, describe them in the roadmap rather than executing them.

---

# 12. Final deliverable

When the planning assignment is complete, provide:

1. A summary of the existing repository.
2. A summary of the Apple Health export inspection.
3. The recommended architecture.
4. The complete epic sequence.
5. The total number of epics, tasks and subtasks.
6. The main technical risks.
7. Any missing information or prerequisites.
8. The location of every Markdown document created.
9. The proposed first task in Epic 01.
10. Confirmation that no implementation has started.

Finish with:

**VITALIQ planning is ready for review. No implementation has started. Awaiting explicit approval to begin Epic 01.**

Do not begin implementation until I explicitly approve the roadmap.

# Additional Requirements — Technology Decisions, LLM and Environment Setup

This section supplements and overrides conflicting technology assumptions in the original project instructions.

## A. Confirmed technology decisions

The following are my confirmed preferences:

**Frontend**
- Next.js
- TypeScript
- App Router
- Tailwind CSS
- shadcn/ui
- Recharts
- Lucide React

**Backend**
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Pandas
- NumPy
- lxml

**Python environment management**
- Use Conda for all Python development.
- Environment name: `vitaliq`.
- Create an `environment.yml` file.
- Do not use Python's built-in `venv` for this project.
- Document all Conda environment creation, activation and dependency update commands.
- Ensure dependencies are compatible with Windows.

**Database**
- PostgreSQL is the confirmed database.
- Do not use SQLite as the primary database.
- Use SQLAlchemy for database access.
- Evaluate Alembic for database migrations.
- Document PostgreSQL installation, service verification, database creation and connection configuration.
- Use environment variables for database credentials.
- Never commit database passwords or secrets.

## B. LLM provider and AI integration

I am considering Google Gemini because it provides a free API usage tier.

My preferred initial model is:

`gemini-3.1-flash-lite`

Evaluate its current:
- Free-tier availability.
- Rate limits.
- Token limits.
- API capabilities.
- Pricing after the free allowance.
- Data usage and privacy terms.

Also evaluate OpenAI as an alternative, including its economical models and current API pricing.

Do not assume that a ChatGPT subscription provides free OpenAI API usage.

### Initial provider decision

The proposed default is Google Gemini.

However:
- Use synthetic data for free-tier experimentation.
- Never transmit actual personal Apple Health records through an API free tier.
- Before using real health information with any external provider, document its data-handling terms and obtain my explicit approval.
- Keep AI functionality optional.
- Core analytics must function without an LLM API.

### Provider-independent architecture

Design an abstraction layer that supports multiple LLM providers.

For example:

- Gemini provider.
- OpenAI provider.
- Future local LLM provider.

Provider selection must be configurable through environment variables.

Suggested configuration:

`AI_PROVIDER=gemini`

`AI_MODEL=gemini-3.1-flash-lite`

`AI_ENABLED=true`

Do not hardcode API keys or provider-specific logic throughout the application.

Create a secure backend-only configuration for API credentials.

The AI layer must receive only the minimum necessary aggregated and relevant information. Never send the original Apple Health export or entire personal health database to an LLM.

## C. Mandatory pre-development environment and dependency audit

Before Epic 01 begins, perform a comprehensive development-environment audit.

Do not assume that required software or dependencies are already installed.

Inspect the availability and versions of:

**System tools**
- Git.
- Node.js.
- npm.
- Conda or Miniconda/Anaconda.
- Python through Conda.
- PostgreSQL server.
- PostgreSQL client tools (`psql`).
- Optional database management software such as pgAdmin.

**Frontend**
- Node.js compatibility with the selected Next.js version.
- Next.js.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.
- Recharts.
- Lucide React.
- Other required frontend dependencies.

**Backend**
- Conda environment.
- Python version.
- FastAPI.
- Uvicorn.
- Pydantic.
- SQLAlchemy.
- Alembic.
- Pandas.
- NumPy.
- lxml.
- Pytest.
- Any other required packages.

**Database**
- PostgreSQL installation and version.
- Whether the PostgreSQL service is running.
- Whether the required database can be created.
- Whether local application connectivity works.
- Required extensions, if any.

### Dependency audit deliverable

Create:

`docs/ENVIRONMENT_AUDIT.md`

It must contain:

1. Required software.
2. Installed software and detected versions.
3. Missing dependencies.
4. Incompatible or outdated versions.
5. Required installation or upgrade actions.
6. Recommended compatible versions.
7. Verification commands.
8. Environment setup instructions.
9. PostgreSQL configuration instructions.
10. A final readiness assessment.

Use these statuses:

- `INSTALLED`
- `MISSING`
- `OUTDATED`
- `INCOMPATIBLE`
- `NEEDS_VERIFICATION`

Do not install, upgrade or uninstall software during the initial planning assignment.

If anything is missing, document the exact installation commands and ask for my approval before modifying the environment.

### Environment readiness gate

Before implementation starts, all mandatory dependencies must be verified.

If a required dependency is missing, Epic 01 must include the necessary setup tasks and cannot be marked complete until the environment is verified.

Do not proceed with application implementation on the assumption that the environment will work.

## D. Update the project architecture and roadmap

Update all relevant planning documents to reflect:

- Conda instead of venv.
- PostgreSQL instead of SQLite.
- Alembic database migrations.
- LLM provider abstraction.
- Gemini as the proposed initial provider.
- OpenAI as an alternative provider.
- API privacy and cost considerations.
- Environment and dependency audit.
- Updated project setup instructions.

Ensure all epic dependencies, tasks, subtasks, acceptance criteria and architecture decisions reflect these changes.

The initial assignment remains PLANNING MODE ONLY.

Do not begin implementation or install dependencies until I review and approve the updated roadmap. You should not create environment or install dependencies, for conda generate the yml or proper lock file and tell me what to do. I will be setting up the environment myself. similar for the fornt end related dependencies.

Also state the branch name for every epic, every epic will be done in its own branch.
main -> epic-branch-name -> PR into main -> merged into main -> next epic branch name.
you can ask me questions if needed while creating this roadmap.

Note:
for now the system will be like, lets say today I want to check my stats in the morning so, in the morning I will export the health data from my iphone and place it in the designated data directory in this laptop, then run the application to process the data and see all the stats.