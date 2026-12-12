# vitaliq
VITALIQ is a local-first dashboard for understanding sleep, recovery, training, and activity from Apple Health and Apple Watch data. The [roadmap](docs/PROJECT_PLAN.md#epic-index) covers a unified morning view, interactive training charts, readiness score evaluation, and optional AI summaries.

## Run the local backend

From the repository root in PowerShell, activate the `vitaliq` Conda environment and start FastAPI on loopback.

```powershell
conda activate vitaliq
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

The API reads `PGHOST`, `PGPORT`, `PGUSER`, `PGDATABASE` and `PGPASSWORD` from the ignored root `.env`. Process environment values take precedence. Use `.env.example` as the template and keep credentials in the local file. The default target is `vitaliq` at `127.0.0.1:5432`. Tests use `VITALIQ_TEST_DATABASE`, which defaults to `vitaliq_test`.

```powershell
curl.exe -i http://127.0.0.1:8000/health
curl.exe -i http://127.0.0.1:8000/ready
```

| Probe | Response |
|---|---|
| `GET /health` | `200 {"status":"ok"}` while the service is running, including during a database outage. |
| `GET /ready` | `200 {"status":"ready"}` when PostgreSQL responds and its installed revision matches Alembic head. Otherwise, `503 {"status":"unavailable"}`. |

The API starts without applying migrations. To prepare an intended local database, review the generated SQL and confirm the database target before running `python -m alembic -c backend/alembic.ini upgrade head`. See the [migration contract](docs/DATA_DICTIONARY.md#postgresql-storage-contract--vtl-e02-t001).

## Run the local dashboard

Keep FastAPI running at `http://127.0.0.1:8000` in its own terminal. In a second PowerShell terminal, run these commands from the repository root to enter the dashboard directory and install its dependencies on a fresh checkout. Run `npm.cmd ci` again when the lockfile changes.

```powershell
Set-Location apps/dashboard
npm.cmd ci
```

### Development mode

Use this when editing the dashboard. Next.js refreshes the page when source files change and compiles routes as you open them, so the first visit to a page can take longer.

```powershell
npm.cmd run dev -- --port 3000
```

### Production mode

Use this for everyday browsing, testing the built dashboard, or comparing load times. Build once, then start the dashboard from that build. This avoids development-time compilation when you open a page. The dashboard still fetches current data from FastAPI.

```powershell
npm.cmd run build
npm.cmd run start -- --port 3000
```

Start only after the build succeeds. On later launches, run just the start command if the build is still current. Rebuild after pulling or editing dashboard code. Importing new Apple Health data alone requires no dashboard rebuild. [Next.js CLI reference](https://nextjs.org/docs/app/api-reference/cli/next#next-start-options)

### Switch modes or return to port 3000

Both modes above open at [http://127.0.0.1:3000](http://127.0.0.1:3000). Press `Ctrl+C` in the dashboard terminal to stop the current server, even if it was running on a test port such as 3001. Run the command for the mode you want from `apps/dashboard`. Leave FastAPI and PostgreSQL running. To return to the original development setup, run `npm.cmd run dev -- --port 3000`.

## Stage an expanded Apple Health export

Place the extracted export folder under the ignored `data/inbox/apple-health/` directory. From the repository root, run the following command with the folder you want to stage. Use `--serve` to start the loopback API after staging succeeds.

```powershell
python -m backend.app.ingestion data/inbox/apple-health/apple_health_export_081226
python -m backend.app.ingestion data/inbox/apple-health/apple_health_export_081226 --serve
```

The command checks that the configured database is at Alembic head. It prints a run ID, aggregate counts and whether it reused a successful run for the same XML bytes. To retry a failed or interrupted run, run the same command again. Staging is private to intake and has no effect on a published snapshot.

## Promote a staged run

After applying the reviewed migrations to the intended database, use the run ID from the staging report:

```powershell
python -m backend.app.ingestion --promote-run 1
```

The JSON report includes the attempt ID, outcome, reconciliation counts, and rejection reasons. Run the same command after an interruption or a recoverable failure. If promotion already succeeded, the command returns the saved report with `"reused": true`. [Reconciliation and recovery](docs/DATA_DICTIONARY.md#atomic-promotion--vtl-e04-t002)

In an interactive terminal, staging shows XML bytes read and promotion shows staged positions prepared. Promotion then displays reconciliation and commit status. The progress display uses stderr. Stdout contains the JSON report for redirects and scripts.

## Reset all VITALIQ data

Preview the configured database, schema, and affected tables first:

```powershell
python scripts/reset-database.py
```

Stop any active imports. To erase all VITALIQ data, pass the exact database name shown in the preview. For the default database:

```powershell
python scripts/reset-database.py --confirm vitaliq
```

The reset clears staged and published data and import history, and restarts application IDs. It preserves the database schema, Alembic history, and original XML files. To rebuild, stage and promote the December 8 export first, then stage and promote December 5 using the run IDs printed by the staging commands above.
