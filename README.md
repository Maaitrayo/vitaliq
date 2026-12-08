# vitaliq
AI-powered personal health intelligence platform that transforms Apple Health and Apple Watch data into actionable insights on sleep, recovery, cardiovascular health, activity, and long-term wellness.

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

## Stage an expanded Apple Health export

Place the extracted export folder under the ignored `data/inbox/apple-health/` directory. From the repository root, run the following command with the folder you want to stage. Use `--serve` to start the loopback API after staging succeeds.

```powershell
python -m backend.app.ingestion data/inbox/apple-health/apple_health_export_081226
python -m backend.app.ingestion data/inbox/apple-health/apple_health_export_081226 --serve
```

The command checks that the configured database is at Alembic head. It prints a run ID, aggregate counts and whether it reused a successful run for the same XML bytes. To retry a failed or interrupted run, run the same command again. Staging is private to intake and has no effect on a published snapshot.
