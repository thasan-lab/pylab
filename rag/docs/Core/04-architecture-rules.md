# Architecture Rules

The hard rules you must follow when writing code. For the descriptive picture (project layout, patterns, integrations, configuration, logging) see `Docs/Architecture/overview.md` and the per-layer files there.

> Layer-specific topic standards: `../Standards/api-design.md`, `../Standards/repository-pattern.md`, `../Standards/unit-of-work.md`, `../Standards/ef-core.md`, `../Standards/automapper.md`, `../Standards/validation.md`, `../Standards/error-handling.md`, `../Standards/authorization.md`.

## Dependency direction (must)

```
API ──► Services ──► Repositories ──► DB
                                       │
                                       ▼
                                   DomainModel ◄── DTOs ◄── Common
```

- API does **not** reference Repositories or DB directly.
- Services do **not** reference DB directly.
- Repositories do **not** reference API or Services.
- DomainModel has **no** dependencies on other projects in the solution.

## Layer responsibilities (must)

- **Controllers**: HTTP concerns only — routing, auth attributes, model binding, response shape. No business logic. No `try/catch`. Inherit `AttendanceManagementControllerBase`. See `Docs/Architecture/api-layer.md`.
- **Services**: business logic, validation, orchestration, transactions. Throw typed domain exceptions. See `Docs/Architecture/service-layer.md`.
- **Repositories**: data access only. No business logic. `AsNoTracking()` on reads. No lazy loading. See `Docs/Architecture/repository-layer.md`.
- **DTOs**: cross the API boundary. Domain entities **never** leave a controller.

## Dependency injection (must)

- All services and repositories are registered in `AttendanceManagementDependencyConfiguration`.
- Services and repositories are `AddScoped<I, Impl>()`. No singletons or transient registrations for these.
- Configuration POCOs are bound from `IConfiguration` and registered as `AddSingleton`. Do not inject `IOptions<T>` and do not read `IConfiguration` directly in services or repositories.

## Transactions (must)

- **No Unit of Work class exists.** Do not add one — see `Docs/Architecture/unit-of-work.md` for the rationale.
- Do not perform external I/O (Kafka publish, HTTP, file writes) while a DB transaction is open.
- For the full transaction pattern (single vs. multi-entity vs. bulk import) see `../Standards/unit-of-work.md`.

## Errors (must)

- Services throw `BadRequestException` (400), `ForbiddenException` (403), or `NotFoundPreConditionFailedException` (412) for domain-rule violations.
- Controllers do not contain `try/catch` for domain errors. The global exception middleware translates them.
- `try/catch` is acceptable in infrastructure code (Kafka consumer, file I/O, sync) where you must log and recover.

## Async (must)

- Every I/O method is `async Task<T>` / `async Task` and ends in `Async`.
- Synchronous methods are limited to: pure computation, enum helpers, and `IQueryable<T>`-returning composition methods.
- No `.Result`, no `.Wait()`. No `ConfigureAwait(false)` in service or repository code.

## Authentication & authorization (must)

- Use `[Authorize(PolicyName.X)]`. Do not hardcode role values or claim strings in controllers.
- External endpoints under `api/External/` use `[ApiKeyAuthFilter]`, not JWT.
- Do not weaken or remove `[Authorize]` attributes without explicit instruction (see `Docs/Core/09-forbidden-actions.md`).

## Database (must)

- Two contexts: `AttendanceManagementContext` (read/write), `Cefalo.AttendanceSource.DB` (UNIS, **read-only**).
- Do not add write operations to the UNIS context.
- Soft delete is for `User` only. Other entities are hard-deleted.
- All EF mapping (FKs, indexes, column types) lives in `IEntityTypeConfiguration<T>` classes — not on the entity.
- See `Docs/Architecture/database.md` for full detail.

## Where to look for descriptive content

| Topic | File |
|---|---|
| Big picture, project layout, integrations | `Docs/Architecture/overview.md` |
| Controllers, routing, auth attributes, exports | `Docs/Architecture/api-layer.md` |
| Services, business logic, exceptions | `Docs/Architecture/service-layer.md` |
| Repositories, base hierarchy, query rules | `Docs/Architecture/repository-layer.md` |
| Why there is no Unit of Work | `Docs/Architecture/unit-of-work.md` |
| DbContexts, entity base hierarchy, migrations | `Docs/Architecture/database.md` |
| Recorded decisions and their rationale | `Docs/Architecture/Adr/` — use `_template.md` for new entries |
