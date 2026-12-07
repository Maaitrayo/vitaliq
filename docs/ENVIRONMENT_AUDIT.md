# Windows development environment audit

**2026-12-05 · Gate pending owner setup.** The host reports Windows build 10.0.26300.0. The brief specifies an i5, 16 GB RAM and MX230 with 2 GB VRAM. The design requires CPU and disk. GPU drivers are outside the dependency set.

## Read-only findings

Checks covered executable discovery, direct binary versions, registered Conda environments, base package metadata, both common named-environment locations, repository manifests, npm global listing, Windows services and a non-interactive PostgreSQL connection. No credentials were read or printed.

| Requirement | Status | Evidence and target |
|---|---|---|
| Git for Windows | OUTDATED | 2.47.1.windows.2 works. Use a maintained x64 build. [Windows releases](https://git-scm.com/install/windows) |
| Node.js | OUTDATED | 24.13.0 satisfies Next.js 16's Node minimum of 20.9. Use patched 24.x LTS, e.g. 24.23.0. [Next requirements](https://nextjs.org/docs/app/getting-started/installation) · [Node 24 release](https://nodejs.org/en/blog/release/v24.23.0) |
| npm | INSTALLED | npm.cmd 11.6.2. Use npm 11 with the selected Node distribution |
| Conda | INSTALLED | Anaconda under the user profile, Conda 26.1.1, discoverable by full path. Use Anaconda Prompt or shell hook |
| Python via Conda | INSTALLED | Base 3.13.9. Standalone Python 3.12.8 is also on PATH. Project target is Conda Python 3.12 |
| Named environment | MISSING | Only base registered, no vitaliq directory in either conventional envs location. [Manifest](../environment.yml) |
| PostgreSQL binaries and client | OUTDATED | postgres and psql 18.3 under Program Files, outside PATH. Adopt supported 18.x patch (18.7 at review). [Version table](https://www.postgresql.org/support/versioning/) |
| Server service and listener | INSTALLED | postgresql-x64-18 running. pg_isready on localhost:5432 accepts connections. Live server patch needs authenticated SHOW server_version |
| App role, database, permission to provision and authenticated connection | NEEDS_VERIFICATION | Both vitaliq/vitaliq and postgres/postgres non-interactive probes reached password authentication. Existence, privileges and successful SQL queries require owner login |
| Optional pgAdmin | INSTALLED | Bundled executable product version 9.14 |
| PostgreSQL extensions | INSTALLED | No optional extension required. Built-in SQL features suffice |
| Frontend project packages | MISSING | No package.json, lockfile, app directory or local node_modules. Global npm lists unrelated CLIs only |
| Backend project packages | MISSING | Target environment absent. Base inventory below provides context only |
| Exact Windows solve, npm peer resolution, build and disk headroom | NEEDS_VERIFICATION | No project install/lock or build exists. Drive probe gave no usable free-space figure |

| Required backend distribution | Conda base version | Project compatibility target |
|---|---|---|
| FastAPI / Uvicorn | absent / absent | 0.115+ below 1 / 0.30+ below 1 |
| Pydantic / SQLAlchemy | 2.12.4 / 2.0.43 | 2.10+ below 3 / 2.0.x |
| Alembic / psycopg | 1.18.5 / absent | 1.14+ below 2 / 3.2+ below 4 |
| Pandas / NumPy | 2.3.3 / 2.3.5 | 2.2+ below 3 / 2.x |
| lxml | 5.3.0 | 6.x |
| Pytest / HTTPX | 8.4.2 / 0.28.1 | 8–9 / 0.27–0.28 |

| Frontend dependency group (all missing locally) | Proposed compatible family |
|---|---|
| Next.js App Router, React, React DOM | Latest maintained compatible patch of Next 16 and React 19.2 within their major lines. Verify security support before locking. [Next 16](https://nextjs.org/blog/next-16) |
| TypeScript, declarations | TS 5, Node 24 types, React/DOM 19 types |
| Tailwind / PostCSS | Tailwind 4, matching @tailwindcss/postcss 4, PostCSS 8 |
| shadcn/ui | Project-local shadcn CLI, generated components in the dashboard at E06. Verify CLI version, peer resolution and component build |
| Recharts / Lucide | Recharts 3, lucide-react compatible with React 19, exact resolved version in lock |
| Frontend checks | Playwright Test 1.x, TypeScript compiler. Install browsers for approved UI tests |

## Owner-run setup after roadmap approval

These are instructions for the owner. The root [environment.yml](../environment.yml) is a proposed solver input. A Windows solve and import smoke test are still required. Preserve existing environments. Use the repository root in PowerShell.

1. Update existing binaries as appropriate. For Git use `winget upgrade --id Git.Git -e`. For the selected Node line use `winget show --id OpenJS.NodeJS.LTS -e --versions` and, if listed, `winget install --id OpenJS.NodeJS.LTS -e --version 24.23.0`. The signed 24.x Windows installer is an alternative if winget only offers a different major. For an existing PostgreSQL service, review other users of the cluster and confirm a restorable backup before scheduling a minor update using the matching 18.x installer. On a new machine use `winget install --id PostgreSQL.PostgreSQL.18 -e --interactive`. Keep the data directory outside the repository. [Node 24 downloads](https://nodejs.org/en/download/archive/v24) · [PostgreSQL Windows installer](https://www.postgresql.org/download/windows/)
2. From Anaconda PowerShell Prompt, run the commands below. In ordinary PowerShell on this host enable Conda for the current session first with `(& "$env:USERPROFILE\anaconda3\Scripts\conda.exe" shell.powershell hook) | Out-String | Invoke-Expression`. On a new machine without Conda, `winget install --id Anaconda.Miniconda3 -e` is an alternative.

```powershell
conda env create --dry-run -f environment.yml
conda env create -f environment.yml
conda activate vitaliq
python --version
python -c "import sys,fastapi,uvicorn,pydantic,sqlalchemy,alembic,psycopg,pandas,numpy,lxml.etree,pytest,httpx; print(sys.prefix)"
conda list -n vitaliq
```

For an approved dependency change, edit the manifest, run `conda env update -n vitaliq -f environment.yml`, repeat the checks, then record exact Windows builds using `conda list -n vitaliq --explicit`. Review output for private channel credentials before saving an approved lock.

3. From the repository root, the owner runs the following commands in Anaconda Prompt or Command Prompt. The first install generates package-lock.json from the dashboard manifest. A clean install then replays the lock. Use the project-local shadcn CLI for component setup when E06 opens.

```cmd
cd apps\dashboard
npm.cmd install
npm.cmd ci
npm.cmd ls --depth=0
npm.cmd exec -- next --version
npm.cmd exec -- tsc --version
npm.cmd exec -- shadcn --version
npm.cmd exec -- playwright --version
cd ..\..
```

Install Playwright browsers when running the approved UI tests.

4. Check the native Windows service and open an interactive admin connection. Inspect existing roles and databases before provisioning. The owner needs cluster provisioning privileges or assistance from its administrator.

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
Get-Service postgresql-x64-18
& "$pgBin\pg_isready.exe" -h 127.0.0.1 -p 5432
& "$pgBin\psql.exe" -X -h 127.0.0.1 -U postgres -d postgres -W
```

In psql run `SHOW server_version;`, `\du` and `\l`, then enter `\q` to return to PowerShell. From the repository root, run the setup script twice. Expect the first run to create any missing objects and the second to list the same database owners. Only a newly created role needs a new password prompt.

```powershell
.\scripts\setup-postgres.ps1
.\scripts\setup-postgres.ps1
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
git check-ignore -- .env
```

5. Keep PostgreSQL bound to loopback with password authentication. Fill in `PGPASSWORD` in the ignored `.env` locally. Store only the app role password there. The file is a backend configuration template for E02, which must explicitly load it. The setup script and the current smoke test use interactive prompts. For tests explicitly target `vitaliq_test` and verify the database identity before migrations.

```powershell
& "$pgBin\psql.exe" -X -h 127.0.0.1 -U vitaliq -d vitaliq -W -c "select current_database(), current_user"
& "$pgBin\psql.exe" -X -h 127.0.0.1 -U vitaliq -d vitaliq_test -W -c "select current_database(), current_user"
python -c "from sqlalchemy import create_engine,text; e=create_engine('postgresql+psycopg://'); c=e.connect(); print(c.execute(text('select current_database(), current_user')).one()); c.close()"
```

**Readiness decision.** Planning review can proceed. E01 is the owner-assisted setup and verification gate. Before application development, record successful project imports, a clean npm resolution, target database identity and permissions, service/binary versions and a usable disk budget. Credentials stay on the laptop. Original ZIP validation has a separate E03 gate.

## 2026-12-07 prerequisite verification

VTL-E01-T001 verified the planning baseline at 0a03fff on the epic branch and local origin/main. Synthetic ZIP, expanded GPX, processed XML, database dump, report and root/nested environment paths were ignored. The tracked-file check found no exports or environment secrets.

Git 2.47.1.windows.2, Node 24.13.0, npm 11.6.2, Conda 26.1.1, base Python 3.13.9 and PostgreSQL binaries 18.3 were reconfirmed. The service listens on 127.0.0.1:5432 and its data directory is on C:. DriveInfo reported 63.3 GiB free on C: and 408.4 GiB free on D:, both above the provisional 5 GiB threshold. The named Conda environment is absent in the conventional locations and the dashboard manifest is absent. A noninteractive app login reached password authentication.

T002 owns the Conda solve, npm manifest and lock, owner-run installations and authenticated app/test database checks. Use the existing Conda installation. Retain the audit's patched Node 24 and PostgreSQL 18 targets for owner-run updates. Git already supports the repository workflow. The audit includes its optional maintenance update command.

## T002 Conda import verification

The owner created vitaliq on win-64 with Python 3.12.16. The initial pandas import picked up dateutil from the Windows user site and failed on its missing six dependency. Running the full import check with `python -s` passed and loaded dateutil from the Conda environment.

To apply the same isolation to tests and app launches, run `conda env config vars set -n vitaliq PYTHONNOUSERSITE=1` and reactivate vitaliq. Then rerun the standard smoke test above. This setting is specific to the named environment.

The owner confirmed the standard smoke test after reactivation returned `All imports OK`. From the repository root in Anaconda Prompt, run `conda list -n vitaliq --explicit` to review the package URLs. If they use public channels and contain no credentials or private URLs, save them with `conda list -n vitaliq --explicit > conda-win-64.lock`. The lock captures package builds. The isolation setting still needs to be applied when creating a fresh environment from it.

The owner generated the win-64 explicit lock. Review found 126 package URLs, all under public conda-forge paths. The owner ran both npm install and npm ci successfully, each adding 306 packages and reporting zero vulnerabilities. The npm listing showed all declared dependencies and flagged two extraneous entries, @emnapi/runtime and @img/sharp-wasm32. The clean lock replay succeeded.

After confirming both PostgreSQL databases exist, run this command in the activated Conda environment. Enter the app role password at the local prompt. Repeat the command with the final argument changed to `vitaliq_test`. Each run verifies the database and role using SQLAlchemy and keeps the password out of command history.

The owner verified PostgreSQL server 18.3 and ran the setup script successfully. Both databases were created with owner `vitaliq`. An authorized SQLAlchemy check using the ignored local `.env` returned `('vitaliq', 'vitaliq')` and `('vitaliq_test', 'vitaliq')`. The owner confirmed a second setup run listed the same owners without requesting a new app password.

```cmd
python -c "import sys; from getpass import getpass; from sqlalchemy import URL, create_engine, text; db=sys.argv[1]; url=URL.create('postgresql+psycopg', username='vitaliq', password=getpass('PostgreSQL password: '), host='127.0.0.1', port=5432, database=db); engine=create_engine(url); conn=engine.connect(); row=conn.execute(text('select current_database(), current_user')).one(); conn.close(); print(row); assert row == (db, 'vitaliq')" vitaliq
```
