# Database Setup

The HR Portal uses two SQL Server databases. This document is the walkthrough for getting both running locally. For migrations see `migration-guide.md`. For DB rules and entity hierarchy see `../Claude/06-database-rules.md` and `../Standards/ef-core.md`.

---

## The two databases

| Database | EF Context | Mode | Source of truth |
|---|---|---|---|
| `CefaloHrPortal` | `AttendanceManagementContext` | Read/write | This repo's migrations |
| `UNIS` | `Cefalo.AttendanceSource` context | **Read-only** from this app | Owned by another team — restored from a backup file |

A single transaction cannot span both contexts (they are separate `DbContext`s). UNIS is read-only here; the sync service in `SyncServices/Cefalo.AttendanceSyncService` is the only path that pulls UNIS data into the main DB. See `../Standards/ef-core.md` § Contexts.

---

## Connection strings

Defaults live in `Api/Cefalo.AttendanceManagement.Api/appsettings.json`:

```json
"ConnectionStrings": {
  "AttendanceManagementContext": "Data Source=localhost,1433;Initial Catalog=CefaloHrPortal;User ID=sa;Password=StrongPassword@123;Encrypt=false;",
  "AttendanceSourceContext":     "Data Source=localhost,1433;Initial Catalog=UNIS;User ID=sa;Password=StrongPassword@123;Encrypt=false;"
}
```

Override locally in `appsettings.dev.json` if your SA password differs. Do **not** commit a real password — see `../Claude/09-forbidden-actions.md`.

For non-local environments connection strings are injected via environment variables at startup.

---

## Option A — Local SQL Server install

1. Install **SQL Server 2019 Developer/Express** and **SQL Server Management Studio (SSMS)** or **Azure Data Studio**.
2. Enable mixed-mode auth and set the `sa` password to match your `appsettings.dev.json`.
3. Create the empty database (the API can also create it on first run if `MigrateDatabaseOnStartup: true`):
   ```sql
   CREATE DATABASE CefaloHrPortal;
   ```
4. Acquire `CefaloHrPortal.bak` (and the UNIS backup, if you need it) from the team and **restore** them in SSMS:
   - Right-click *Databases* → *Restore Database…* → *Device* → select the `.bak`.
   - Pick the matching database name (`CefaloHrPortal` / `UNIS`).
5. Update `appsettings.dev.json` connection strings if your server name or port differs.

---

## Option B — Containerised SQL Server (recommended for first-time setup)

The `DockerCompose/` folder ships everything you need.

### One-time setup

1. **Create a development cert** (the backend needs HTTPS):
   ```bash
   dotnet dev-certs https -ep DockerCompose/hrportal-backend/devcert.pfx -p <pfxPassword>
   dotnet dev-certs https --trust
   ```
2. **Create the `.env` file:**
   ```bash
   cp DockerCompose/sample.env DockerCompose/.env
   ```
   Edit it:
   ```env
   MSSQL_SA_PASSWORD=<at-least-8-chars-mixed-case-and-digit>
   ASPNETCORE_PFX_PASS=<the-pfx-password-you-just-set>
   ```
3. **Place the seed backup**: copy `CefaloHrPortal.bak` to `DockerCompose/mssql-server/CefaloHrPortal.bak`. Without this the container starts an empty DB and you'll have no seed data.

### Start / stop

| OS | Up | Down |
|---|---|---|
| Windows | `DockerCompose/compose-up-win.bat` | `DockerCompose/compose-down-win.bat` |
| Linux/macOS | `DockerCompose/compose-up-linux.sh` | `DockerCompose/compose-down-linux.sh` |

Profiles in `compose.yaml`:
- `onlydatabase` — just `mssql-server` (use this if you run the API outside the container with `dotnet run`)
- `all` — `mssql-server` + `hr-portal-backend`

Container ports:
- MSSQL: `1433` → `1433`
- Backend: `5001` → `5001` (HTTPS)

### Verify

```bash
docker exec -it cefalo-hr-portal-mssql /opt/mssql-tools/bin/sqlcmd \
  -S localhost -U sa -P "$MSSQL_SA_PASSWORD" \
  -Q "SELECT name FROM sys.databases;"
```

You should see at least `master`, `tempdb`, `model`, `msdb`, and (after restore) `CefaloHrPortal`.

---

## Apply migrations

If you used a fresh empty database, apply migrations to bring the schema up to date:

```bash
dotnet ef database update \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api \
  --connection "<your-connection-string>"
```

`dotnet ef database update` is destructive in the sense that it can apply schema changes — per `../Claude/02-ai-operating-model.md` it requires explicit user confirmation when run by an AI agent.

Or just run the API: `MigrateDatabaseOnStartup: true` (default in dev) will apply pending migrations on startup.

For the full migration workflow see `migration-guide.md`.

---

## UNIS database notes

- UNIS is **read-only**. Never add write operations to the `Cefalo.AttendanceSource` repositories — see `../Standards/repository-pattern.md` § UNIS repositories and `../Claude/09-forbidden-actions.md`.
- For local development, you may not need a real UNIS DB — most endpoints work without it. If you do need it, restore the UNIS backup the same way you restored the main DB.
- The sync service (`SyncServices/Cefalo.AttendanceSyncService`) reads from UNIS and writes to the main DB via Hangfire jobs. Run it as a separate process when you need fresh sync data.

---

## Audit logging

The main DB context overrides `SaveChangesAsync` to write `AuditLog` rows for entities that implement `IAuditable`. The `AuditLog` table is populated automatically — there is nothing extra to configure. See `../Standards/ef-core.md` § Saving and the audit pipeline.

---

## Soft delete

Only the `User` entity is soft-deleted (`IsDeleted` flag + global EF query filter). All other entities are hard-deleted. Do not bypass the filter except in admin/HR scenarios that must surface deleted users — see `../Claude/06-database-rules.md` and `../Standards/ef-core.md` § Query filters.

---

## Eager loading reminder

Lazy-loading proxies are **not** enabled in this codebase. Even though navigation properties are declared `virtual`, accessing one that wasn't `Include`d returns `null`/empty silently. Always load explicitly with `.Include()` / `.ThenInclude()`. The full rule lives in `../Standards/ef-core.md` § Loading navigation properties — eager only, never lazy.

---

## Connection issues

| Symptom | Likely cause | Fix |
|---|---|---|
| `A network-related or instance-specific error` | SQL Server is not running | Start the service / `docker compose up` |
| `Login failed for user 'sa'` | Password mismatch between `.env` and `appsettings.dev.json` | Sync them |
| `Cannot open database "CefaloHrPortal"` | DB doesn't exist yet | Run `dotnet ef database update`, or set `MigrateDatabaseOnStartup: true` |
| `The certificate chain was issued by an authority that is not trusted` | dev cert not trusted | `dotnet dev-certs https --trust` |
| `Encrypt=true` errors | TLS handshake to local SQL Server | Keep `Encrypt=false` in local connection strings (it is the default in `appsettings.json`) |

For more, see `troubleshooting.md`.

---

## See also

- `local-development.md` — running the API once the DB is up
- `migration-guide.md` — adding, applying, reverting migrations
- `../Claude/06-database-rules.md` — DB rules
- `../Standards/ef-core.md` — query rules including eager-vs-lazy loading
- `../Standards/unit-of-work.md` — transactions on top of `DbContext`
