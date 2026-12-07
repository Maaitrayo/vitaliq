param(
    [string]$Psql = 'C:\Program Files\PostgreSQL\18\bin\psql.exe'
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $Psql -PathType Leaf)) {
    throw "psql.exe was not found at '$Psql'. Pass its full path with -Psql."
}

$sql = @'
DO $check$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'vitaliq'
          AND (NOT rolcanlogin OR rolsuper OR rolcreatedb OR rolcreaterole
               OR rolreplication OR rolbypassrls)
    ) OR EXISTS (
        SELECT 1 FROM pg_auth_members
        WHERE member = (SELECT oid FROM pg_roles WHERE rolname = 'vitaliq')
    ) THEN
        RAISE EXCEPTION 'Existing vitaliq role does not match the expected login privileges. Review it before retrying.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM pg_database
        WHERE datname IN ('vitaliq', 'vitaliq_test')
          AND pg_get_userbyid(datdba) <> 'vitaliq'
    ) THEN
        RAISE EXCEPTION 'An existing project database has a different owner. Review ownership before retrying.';
    END IF;
END
$check$;

SELECT NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vitaliq') AS create_role
\gset
\if :create_role
    BEGIN;
    CREATE ROLE vitaliq LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
    \password vitaliq
    COMMIT;
\endif

SELECT format('CREATE DATABASE %I OWNER vitaliq', name)
FROM (VALUES ('vitaliq'), ('vitaliq_test')) AS expected(name)
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = name)
\gexec

SELECT datname AS database, pg_get_userbyid(datdba) AS owner
FROM pg_database
WHERE datname IN ('vitaliq', 'vitaliq_test')
ORDER BY datname;
'@

$sql | & $Psql -X -h 127.0.0.1 -p 5432 -U postgres -d postgres -W -v ON_ERROR_STOP=1 -f -
if ($LASTEXITCODE -ne 0) {
    throw "PostgreSQL setup failed (psql exit code $LASTEXITCODE). Review the error above before retrying."
}
