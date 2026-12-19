# Local Development Setup

End-to-end checklist for getting the HR Portal Backend running on a developer machine. For per-task workflow (branching, commits) see `../Claude/03-development-workflow.md`. For coding rules see `../Claude/05-coding-standards.md` and the topic standards in `../Standards/`.

---

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| .NET SDK | 8.0.x | Solution targets `net8.0` across every project |
| Visual Studio 2022 / Rider / VS Code | latest | Any works; pick the one you're fastest in |
| `dotnet ef` global tool | 8.0.x | `dotnet tool install --global dotnet-ef --version 8.0.*` |
| SQL Server | 2019+ (Express is fine) | Local install **or** containerised — see `database-setup.md` |
| Docker Desktop | latest | Optional unless you want the containerised dev stack |
| Git | 2.40+ | |

Verify:
```bash
dotnet --info
dotnet ef --version
git --version
```

---

## 1. Clone and restore

```bash
git clone <repo-url> attendance-app-backend
cd attendance-app-backend
dotnet restore
dotnet build
```

Build must pass with **no errors and no new warnings** — that is part of the Definition of Done (`../Claude/11-definition-of-done.md`).

---

## 2. Database

You have two options. Pick one and stick with it for the session.

### Option A — Local SQL Server (recommended for day-to-day work)
Install SQL Server Developer / Express, create the `CefaloHrPortal` and `UNIS` databases (or let migrations create the main one), and update connection strings if your local SA credentials differ from the defaults in `appsettings.json`.

### Option B — Containerised stack (recommended for first-time setup)
Use the `DockerCompose/` stack — see `database-setup.md` for the full walkthrough.

Either way, finish by following `database-setup.md` to set up the schema and seed data.

---

## 3. Configuration

Two appsettings files matter locally:

| File | Purpose |
|---|---|
| `Api/Cefalo.AttendanceManagement.Api/appsettings.json` | Defaults — localhost connection strings, dev secrets placeholders |
| `Api/Cefalo.AttendanceManagement.Api/appsettings.dev.json` | Personal overrides — connection strings, ports, feature flags |

Default ASP.NET Core environment is `Development`, so `appsettings.json` + `appsettings.dev.json` both load. **Never commit real secrets** — see `../Claude/09-forbidden-actions.md`. If you need to set a secret locally, prefer `dotnet user-secrets` or environment variables over editing `appsettings.dev.json`.

### Key settings to know

| Setting | Default | What it does |
|---|---|---|
| `AttendanceManagement:MigrateDatabaseOnStartup` | `true` (dev) | EF Core applies pending migrations when the API starts |
| `EnableSwagger` | `true` (dev) | Swagger UI at `/swagger` |
| `AttendanceManagement:EmailConfiguration:SendEmail` | `false` (dev) | Disable SMTP; events still publish to Kafka but nothing sends |
| `Kafka:Host` | `hello` (placeholder) | Override per environment via env var |
| `AttendanceManagement:AuthenticationConfiguration:Secret` | placeholder | JWT signing key — override via env var in non-local environments |

---

## 4. Run the API

```bash
cd Api/Cefalo.AttendanceManagement.Api
dotnet run
```

By default the API binds to `https://localhost:5001`. Watch the console for:

- `Now listening on: https://localhost:5001`
- A burst of EF Core SQL output if `MigrateDatabaseOnStartup` was `true` and there are pending migrations.

### Diagnostic endpoints (dev only)

| URL | Purpose |
|---|---|
| `https://localhost:5001/swagger` | Swagger UI for every controller |
| `https://localhost:5001/hangfire` | Hangfire dashboard for background jobs |

Both are gated behind `EnableSwagger` / dev-only middleware. They are off in prod.

---

## 5. Smoke-test the API

1. Open Swagger at `/swagger`.
2. Hit `POST /Api/Authentication/login` with a known dev user (ask the team for seeded credentials).
3. Copy the returned JWT into the **Authorize** dialog (`Bearer <token>`).
4. Call `GET /Api/Users/me` (or any `[Authorize(PolicyName.StandardUser)]` endpoint) — you should get a 200 with a DTO.

If you get 401, the JWT or secret is wrong. If you get 500, check the API console — the global exception middleware logs the request path and exception. See `../Standards/error-handling.md` for the typed-exception → HTTP map.

---

## 6. Connect a frontend (optional)

The companion HR Portal frontend runs on `http://localhost:3000` and is allowed by the default CORS policy in `appsettings.json` under `ClientConfiguration:Hosts`. If you change the frontend port, add it there.

---

## Editor setup notes

- The repo includes a `Cefalo.AttendanceManagement.sln.DotSettings` file for Rider/ReSharper. Respect it.
- `.editorconfig` is not enforced by tooling but the conventions in `../Standards/csharp.md` are. Match existing file style when editing.
- Do not enable nullable reference types per project — see `../Standards/csharp.md` § Target framework.

---

## Common first-day blockers

| Symptom | Where to look |
|---|---|
| `dotnet ef` not found | Install the global tool — see Prerequisites above |
| Build fails with missing project ref | Run `dotnet restore` then `dotnet build` again |
| API exits immediately on startup with a SQL connection error | `database-setup.md` § Connection issues |
| Swagger 404 in dev | `EnableSwagger: true` is missing in your `appsettings.dev.json` |
| 401 on every request after login | JWT secret mismatch — check `appsettings.dev.json` overrides |
| EF migrations applied a column you didn't expect | Pull `Dev`, then `dotnet ef database update`. Never edit a migration — see `migration-guide.md` |

For more, see `troubleshooting.md`.

---

## See also

- `database-setup.md` — SQL Server setup and seed-data restore
- `migration-guide.md` — EF Core migrations end-to-end
- `test-run-guide.md` — how to run tests once they exist
- `troubleshooting.md` — symptom-driven diagnostics
- `../Claude/03-development-workflow.md` — branch/commit conventions
- `../Claude/11-definition-of-done.md` — what "done" means before opening a PR
