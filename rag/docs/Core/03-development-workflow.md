# Development Workflow

> **Step-by-step setup walkthroughs** (prerequisites, DB setup, running the API, troubleshooting) live in `../Setup/`. This file is the per-task reference for branching, commits, and the build/migration commands.

## Build & restore
```bash
dotnet build
dotnet restore
```

## Run the API locally
```bash
cd Api/Cefalo.AttendanceManagement.Api && dotnet run
```
Database migrations apply automatically on startup when `AttendanceManagement:MigrateDatabaseOnStartup` is `true`.

## Docker (local dev)
Requires a `.env` file with MSSQL credentials and a dev cert at `DockerCompose/hrportal-backend/devcert.pfx`.

```bash
# Windows
DockerCompose/compose-up-win.bat
DockerCompose/compose-down-win.bat

# Linux
DockerCompose/compose-up-linux.sh
DockerCompose/compose-down-linux.sh
```

## Migrations
Generate a new migration:
```bash
dotnet ef migrations add {PascalCaseDescription} \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```
- Naming rules, examples, and migration constraints — see `Docs/Core/06-database-rules.md`.
- Applying migrations (`dotnet ef database update`) requires explicit user confirmation — see `Docs/Core/02-ai-operating-model.md`.

## Diagnostics endpoints (dev only)
- **Swagger UI:** `/swagger` when `EnableSwagger: true` in appsettings
- **Hangfire dashboard:** `/hangfire` for background job monitoring

## Branch naming
- Features: `feat/CFAA-{ticketNumber}-short-description`
- Bug fixes: `fix/CFAA-{ticketNumber}-short-description`
- Hotfixes: `hotfix/CFAA-{ticketNumber}-short-description`
- All lowercase after the prefix; use hyphens, not underscores
- Branch from `Dev`, never from `master`

## Commit conventions
- `feature: ...` for new functionality
- `fix: ...` for bug fixes
- `chore: ...` for maintenance (config, deps, docs)
- Lowercase imperative mood after the prefix
- Subject line under ~72 chars; longer detail in the body when needed

## Target branch for PRs
- All PRs target `Dev` — never `master` directly
- `master` is updated only via release/hotfix merges from `Dev`
