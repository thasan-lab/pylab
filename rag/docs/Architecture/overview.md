# Architecture Overview

This document describes the high-level shape of the HR Portal Backend solution. For per-layer details see the sibling files under `Docs/Architecture/`. For the rules you must follow when writing code, see `Docs/Core/04-architecture-rules.md`.

## Layered structure

The solution is split into separate .NET projects, one per layer or cross-cutting concern. Layers depend strictly downward.

| Layer | Projects |
|---|---|
| API | `Api/Cefalo.AttendanceManagement.Api` |
| Services | `Cefalo.AttendanceManagement.Services`, `Cefalo.AttendanceManagement.EmailService`, `Cefalo.AttendanceSource.Service` |
| Repositories | `Cefalo.AttendanceManagement.Repositories`, `Cefalo.AttendanceSource.Repository` |
| Database | `Cefalo.AttendanceManagement.DB` (EF Core context + migrations), `Cefalo.AttendanceSource.DB` |
| Domain Models | `Cefalo.AttendanceManagement.DomainModel`, `Cefalo.AttendanceSource.DomainModel` |
| DTOs | `Cefalo.AttendanceManagement.DataTransferObjects` |
| Common | `Cefalo.AttendanceManagement.Common` (enums, exceptions, utilities) |
| Messaging | `Cefalo.AttendanceManagement.MessageBroker` (Kafka message contracts) |
| Sync | `Cefalo.AttendanceSyncService` (background sync from legacy UNIS system) |

## Dependency direction

```
API ──► Services ──► Repositories ──► DB (EF Core)
                                       │
                                       ▼
                                   DomainModel ◄──── DTOs ◄──── Common
```

Rules:
- API references Services. **API does not reference Repositories or DB directly.**
- Services reference Repositories and other Services.
- Repositories reference DB and DomainModel.
- DomainModel has no dependencies on any other project in the solution. It is the stable core.
- DTOs reference DomainModel only for shared enums; controllers and services map between the two via AutoMapper.
- Common is a leaf — referenced by anyone but references nothing.

For the rationale behind this shape see `adr/0001-use-onion-architecture.md`.

## Two databases

There are two EF Core contexts:

- **`AttendanceManagementContext`** — the main HR Portal database. Read/write.
- **`Cefalo.AttendanceSource.DB`** — the legacy UNIS database. **Read-only** from this system. Never add write operations here. Sync from UNIS into the main DB happens in `AttendanceSyncService` via Hangfire.

See `database.md` for the DB rules and entity hierarchy.

## Cross-cutting concerns

- **Dependency injection.** All registrations live in a single `AttendanceManagementDependencyConfiguration` extension method. New services and repositories must be added there.
- **Authentication.** JWT Bearer (HS256, 30-day lifetime) issued by this API. Google OAuth is an alternative login path. See `api-layer.md`.
- **Authorization.** Role-based via `PolicyName` constants (`StandardUser`, `IsHrOrAdmin`, etc.). External endpoints under `api/External/` use `[ApiKeyAuthFilter]` instead of JWT.
- **Validation.** Data annotations on DTOs + `[ApiController]` produces automatic 400 responses. No FluentValidation.
- **Error handling.** Services throw typed domain exceptions (`BadRequestException`, `ForbiddenException`, `NotFoundPreConditionFailedException`). The global exception middleware translates them to `ProblemDetailDto` JSON responses. Controllers do not contain `try/catch`.
- **Configuration.** Section-bound POCOs registered as `AddSingleton`. Do not consume `IConfiguration` directly in services or repositories.
- **Logging.** Serilog with async file writing (7-day retention) and a Loki sink for long-term storage.

## External integrations

- **UNIS (legacy).** Read-only EF Core context (`Cefalo.AttendanceSource.DB`). Sync runs as a Hangfire job; request-path code should query the locally mirrored data, not UNIS.
- **Kafka.** MassTransit publishes domain events (user created, leave applied, leave approved, extra working hours). The standalone `EmailService` subscribes and sends notifications. Topics follow `cefalo.hrportal.user.*`. Auth is SASL/Plain — the host in committed config is a placeholder, overridden per environment.
- **Google OAuth.** `GoogleJsonWebSignature.ValidateAsync` for token validation; an alternative login path alongside email/password.
- **SMTP.** Gmail-style config. Disabled in dev by default (`SendEmail: false`).
- **File generation.** EPPlus / ClosedXML for Excel, iText7 for PDF, CsvHelper for CSV, ImageSharp for avatars. Excel templates live in `Api/Cefalo.AttendanceManagement.Api/Media/report-templates/`.

## Background jobs

Hangfire owns scheduled and retryable work:
- UNIS attendance sync
- Year-end leave carry-forward
- Email retries
- Any long-running export

The dashboard is at `/hangfire` in non-prod environments.

## Configuration files

| File | Purpose |
|---|---|
| `appsettings.json` | Defaults (localhost) |
| `appsettings.dev.json` | Development overrides |
| `appsettings.test.json` | Test environment |
| `appsettings.prod.json` | Production |

Sensitive values (Kafka credentials, JWT secret, API keys) are overridden via environment variables at startup, not committed to any appsettings file.

Key sections under the `AttendanceManagement` root: connection strings, JWT secret, CORS origins, feature flags (`SendEmail`, `EnableSwagger`, `MigrateDatabaseOnStartup`). Plus top-level `Serilog`, `Hangfire`, and Kafka sections.

## Where to look next

| You want to know about… | Read |
|---|---|
| What goes in a controller | `api-layer.md` |
| Where business logic lives | `service-layer.md` |
| How data access is organised | `repository-layer.md` |
| Why there is no Unit of Work class | `unit-of-work.md` |
| DbContexts, entities, migrations | `database.md` |
| The "why" behind an architectural choice | `adr/` |
