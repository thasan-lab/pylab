# Troubleshooting

Symptom-driven diagnostics for the most common local issues. If your problem is not here and the team has hit it before, add it.

For setup walkthroughs see `local-development.md`, `database-setup.md`, `migration-guide.md`. For runtime rules see `../Claude/06-database-rules.md` and the topic standards in `../Standards/`.

---

## Build & restore

### `dotnet ef` not found
```
Could not execute because the specified command or file was not found.
```
Install the global tool:
```bash
dotnet tool install --global dotnet-ef --version 8.0.*
# or update if already installed
dotnet tool update --global dotnet-ef --version 8.0.*
```

### `error MSB1009: Project file does not exist`
Path issue. Either `cd` into the right directory or pass the full project path. The EF tooling needs both `--project Cefalo.AttendanceManagement.DB` and `--startup-project Api/Cefalo.AttendanceManagement.Api`.

### Solution restore picks the wrong .NET SDK
Check `dotnet --info`. The repo targets `net8.0`. If you have multiple SDKs installed, pin via a `global.json` at the repo root — but do **not** commit it unless the team agrees. A new NuGet/SDK pin counts as an infrastructure change (`../Claude/09-forbidden-actions.md`).

---

## Database connection

### `A network-related or instance-specific error... server was not found or was not accessible`
SQL Server isn't running or isn't on `localhost,1433`.
- Local install: start the SQL Server service.
- Docker: `docker compose ps` — is `cefalo-hr-portal-mssql` healthy?
- Firewall: confirm port `1433` is open.

### `Login failed for user 'sa'`
Password mismatch between the connection string and the SQL Server. Check:
- `appsettings.dev.json` `ConnectionStrings`
- `DockerCompose/.env` `MSSQL_SA_PASSWORD`
They must match.

### `Cannot open database "CefaloHrPortal" requested by the login`
The database doesn't exist yet. Either:
- Restore the seed backup (`database-setup.md` § Option A/B), or
- Apply migrations to create the schema: `dotnet ef database update --project Cefalo.AttendanceManagement.DB --startup-project Api/Cefalo.AttendanceManagement.Api`.

### `The certificate chain was issued by an authority that is not trusted`
Trust the dev cert: `dotnet dev-certs https --trust`. For local SQL Server the connection strings already use `Encrypt=false`; if you flipped it to `true`, flip it back.

### Container DB starts but the API can't reach it
If you run the API outside the container, its connection string must point at `localhost,1433` (the container publishes the port). If you run the API inside the container (`all` profile), the connection string must point at `cefalo-hr-portal-mssql,1433` — that's the service hostname inside the compose network.

---

## Migrations

### `Build started... Build failed`
EF tooling builds the startup project before scaffolding. Run `dotnet build` to see the real error, then re-run the EF command.

### `Unable to create an object of type 'AttendanceManagementContext'`
The startup project doesn't expose a usable host. Make sure the EF command passes `--startup-project Api/Cefalo.AttendanceManagement.Api`.

### `Migration X has already been applied`
You ran `dotnet ef database update` and the DB has migrations newer than the branch you just checked out. Either:
- Roll your local DB back: `dotnet ef database update <PreviousMigration>`
- Or drop and recreate the local DB and re-apply (only if you don't care about local data; never on shared environments — see `migration-guide.md`).

### `The model for context has pending changes`
You changed an entity / configuration but didn't generate a migration. Run:
```bash
dotnet ef migrations add {PascalCaseDescription} --project Cefalo.AttendanceManagement.DB --startup-project Api/Cefalo.AttendanceManagement.Api
```

### `Cannot drop column 'X' because it is referenced by a foreign key`
Your `Down()` (or `Up()`) is dropping a column without removing the FK first. Add explicit FK removal in the migration before the column drop.

---

## Runtime — API

### API starts then exits immediately
Read the console. The most common causes:
- Connection string wrong (see § Database connection).
- A migration failed mid-apply.
- A startup-bound config section is missing — check `appsettings.dev.json` for any required key.

### 401 on every request after login
- The JWT secret in the issuing call doesn't match the validator. Both come from `AttendanceManagement:AuthenticationConfiguration:Secret`. If you overrode it via env var on one side, do it on the other side too.
- Token is expired (30-day default). Re-login.
- Clock skew on the dev machine. Token validation has `ClockSkew = TimeSpan.Zero`.

### 403 on an endpoint that should let you in
- Check the `[Authorize(PolicyName.X)]` attribute against your role and `PolicyName.cs`. The policy table is in `../Standards/authorization.md` § Policy attributes.
- Decode the JWT (e.g. jwt.io) and verify `role` is the **integer string** of the enum value (`"1"` for Admin, `"2"` for HR…). The codebase compares against integer strings, not names.

### 500 with `ProblemDetailDto` and a stack in `Detail`
The global exception middleware caught something unexpected. The stack is included only in dev. Use the `instance` (request path) and `title` to triage. See `../Standards/error-handling.md`.

### 500 with `Cannot insert duplicate key row in object` 
A unique-index violation is propagating as a generic 500 because something wrapped the `DbUpdateException`. Don't catch it — let it bubble. The middleware turns it into a friendly 400 (`SqlException.Number == 2601`).

### `NullReferenceException` when reading a navigation property
Almost always a missing `Include`. Lazy-loading proxies are **not** enabled — see `../Standards/ef-core.md` § Loading navigation properties — eager only, never lazy. Find the query that produced the entity and add the `.Include()` / `.ThenInclude()` chain. Don't add a `null` guard around the access — the data was supposed to be there.

### Empty collection where data should be
Same root cause: the collection nav was not `Include`d, so EF returns an empty `ICollection<T>` rather than throwing. Fix by adding the include in the repository.

---

## Runtime — Hangfire

### Hangfire dashboard returns 404
- `EnableSwagger`/`EnableHangfireDashboard` style flag is off, or you're hitting the prod build (dashboard is dev-only).

### A job is enqueued but never runs
- Check the `/hangfire` dashboard for the job's status.
- Hangfire uses memory storage in dev (`Hangfire.MemoryStorage`) — restarting the API drops the queue. That is intentional locally.

---

## Runtime — Kafka / email

### Email is never sent
Default in dev: `AttendanceManagement:EmailConfiguration:SendEmail = false`. The Kafka event still publishes; the standalone `EmailService` listener is what calls SMTP. Set `SendEmail: true` in `appsettings.dev.json` and ensure the `EmailService` is running (it's a separate process).

### `Connection refused` to Kafka
Default `Kafka:Host` in `appsettings.json` is the placeholder `hello`. Override in `appsettings.dev.json` or via env var. If you don't have a Kafka broker running locally, leave it as-is — the service will log connection errors but the API still works for non-email flows.

---

## Tests (when they exist)

### Tests pass locally, fail in CI
- CI uses a fresh DB. Your local DB likely has rows that mask a bad query. Wrap each test in `TransactionScope` that rolls back, or use a per-class fresh DB. See `../Standards/testing.md` § Database.
- Time-zone drift: CI uses UTC. Use `DateTime.UtcNow` everywhere in production code (already a project rule).

### `Microsoft.EntityFrameworkCore.InMemory` showing up in tests
That provider does not enforce relational constraints, query filters, or migrations correctly. The standard here is real SQL Server for integration / repository tests. See `../Standards/testing.md` § Database.

---

## Docker

### `compose-up-*` script fails on first run
- Did you create `DockerCompose/.env`? (`cp DockerCompose/sample.env DockerCompose/.env`).
- Did you create `DockerCompose/hrportal-backend/devcert.pfx`? (`dotnet dev-certs https -ep ...`).
- Is Docker Desktop running?

### `mssql-server` container is `unhealthy`
- Password too weak (must be 8+ chars, mixed case, digit).
- Mounted volume permissions on Linux/macOS — `mssql-data` may need to be wiped: `docker volume rm cefalo-hr-portal_mssql-data`.
- Backup file too large for the start_period — bump it in `compose.yaml` or restore manually after start.

---

## Git

### Pre-commit hook fails
Don't bypass with `--no-verify`. Read the hook output, fix the underlying issue, re-stage, re-commit. See `../Claude/09-forbidden-actions.md`.

### `error: failed to push some refs ... non-fast-forward`
Pull `Dev` and rebase your branch:
```bash
git fetch origin
git rebase origin/Dev
```
Force-pushing to a shared branch is forbidden. Force-pushing to your own feature branch (after a rebase) is fine.

---

## Still stuck?

- Re-read the relevant standards file (`../Standards/`) and the matching architecture file (`../Architecture/`).
- Check Hangfire and the API console for the actual stack trace — don't guess from the symptom.
- Ask the team. Add the resolution back to this file once you find it.

---

## See also

- `local-development.md` — first-day setup
- `database-setup.md` — DB walkthrough
- `migration-guide.md` — EF migrations end-to-end
- `test-run-guide.md` — running the test suite (when it exists)
- `../Standards/error-handling.md` — typed-exception → HTTP status map
- `../Standards/ef-core.md` — query rules including the eager-loading convention
