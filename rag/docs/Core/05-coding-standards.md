# Coding Standards

> Detailed, layer-specific rules live in `Docs/Standards/`. Pull in the relevant file when the task touches that surface.

| Topic | File |
|---|---|
| Naming, async, nullability, DI, logging | `../Standards/csharp.md` |
| Controllers, routing, pagination, file downloads | `../Standards/api-design.md` |
| Repositories, base hierarchy, `IQueryable` | `../Standards/repository-pattern.md` |
| EF Core queries, eager/lazy loading, migrations | `../Standards/ef-core.md` |
| Transactions, no-UoW rationale | `../Standards/unit-of-work.md` |
| AutoMapper, `MappingProfile`, `ProjectTo` | `../Standards/automapper.md` |
| DTO validation, data annotations | `../Standards/validation.md` |
| Typed exceptions, global middleware | `../Standards/error-handling.md` |
| JWT, policies, API-key filter | `../Standards/authorization.md` |
| Test structure, mocking, AAA | `../Standards/testing.md` |

## Event Publishing

- Use `IPublisher<TEvent>` (from `MessageBroker`) for publishing domain events via Kafka/MassTransit.
- All event contracts extend `BaseEvent`.
- Register as `AddScoped(typeof(IPublisher<>), typeof(Publisher<>))` — already done in `AttendanceManagementDependencyConfiguration`.
- Publish **after** `CommitAsync` returns — never inside an open DB transaction.

## Known Issues to Avoid Repeating

- **Static current-user state:** `CurrentLoggedInUser.UserId` is set by middleware and read in `DbContext`. Do not add further consumers of this static state — prefer `IHttpContextAccessor` injection for any new audit/user-context needs.
- **Field naming inconsistency:** Existing code mixes `this.fieldName` and `_fieldName`. All new code must use `_fieldName`.
- **Route inconsistency:** Existing controllers have mixed route styles. New controllers must use a class-level `[Route]` + per-action HTTP method attributes.
