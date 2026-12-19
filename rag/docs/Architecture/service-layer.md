# Service Layer

The Services projects (`Cefalo.AttendanceManagement.Services`, `Cefalo.AttendanceManagement.EmailService`, `Cefalo.AttendanceSource.Service`) own the business logic. Controllers orchestrate HTTP concerns; services orchestrate domain concerns.

## Shape of a service

- An `I[Name]Service` interface and a concrete `[Name]Service` class.
- Both files live in the same folder, organised by domain (e.g., `Services/LeaveApplication/ILeaveApplicationService.cs` and `LeaveApplicationService.cs`).
- Concrete services inherit `BaseService`, which exposes the injected `IMapper`.
- Dependencies arrive via constructor injection. Private fields use the `_camelCase` convention.

## Dependency registration

All services are registered as scoped:

```csharp
services.AddScoped<ILeaveApplicationService, LeaveApplicationService>();
```

Add the registration to `AttendanceManagementDependencyConfiguration`. Do not register services elsewhere.

## What goes in a service

- **Business rules**: balance checks, eligibility rules, status-transition validation, role-based authorization beyond what attributes can express.
- **Domain validation**: cross-field checks (date ranges, conditional required fields) that depend on stored data.
- **Orchestration**: calling multiple repositories, publishing Kafka events, sending email, starting transactions for multi-entity writes.
- **Mapping**: invoke `IMapper` from `BaseService`. AutoMapper profiles are centralised in `MappingProfile` under `Services/Mapping/`.

## What does not go in a service

- Pure data access without business semantics — that's the repository's job.
- Direct DbContext/EF calls — go through a repository.
- HTTP concerns: status codes, route binding, claims reading. Those are controller-level concerns; services receive plain values.
- `try/catch` for expected domain errors. Throw a typed exception instead (see below).

## Error handling

Services throw, they do not return error codes. The exception types live in `Common/Exceptions/`:

| Exception | HTTP status | Use when |
|---|---|---|
| `BadRequestException` | 400 | Input is well-formed but a business rule rejects it (e.g., insufficient leave balance) |
| `ForbiddenException` | 403 | Caller is authenticated but not allowed (e.g., manager approving outside their team) |
| `NotFoundPreConditionFailedException` | 412 | Referenced entity does not exist |

Do not return `null` or boolean success flags for error conditions. The global exception middleware in the API layer translates these to `ProblemDetailDto` responses.

`try/catch` is acceptable in infrastructure-adjacent services (Kafka consumer, file I/O, sync jobs) where the failure must be logged and recovered from rather than propagated.

## Transactions

The DbContext is the unit of work. For multi-entity operations the service layer starts a transaction via the repository's `BeginTransactionAsync` helper:

```csharp
await using var tx = await _leaveApplicationRepo.BeginTransactionAsync();
// multiple repo calls
await tx.CommitAsync();
```

Bulk imports use `TransactionScope` with `TransactionScopeAsyncFlowOption.Enabled`. See `unit-of-work.md` for the full picture.

Keep transactions short: do not perform external I/O (Kafka publish, HTTP, file writes) while a DB transaction is open.

## Event publishing

Domain events flow through Kafka via the generic `IPublisher<TEvent>` interface (from the `MessageBroker` project). All event contracts extend `BaseEvent`. The publisher is already registered in `AttendanceManagementDependencyConfiguration` as `AddScoped(typeof(IPublisher<>), typeof(Publisher<>))`.

Publish *after* the DB transaction commits, not inside it. If a side effect must run on commit, use the standard pattern: persist first, then publish.

## Email

Email is published as a domain event over Kafka and consumed by the standalone `EmailService` project. Services do not call SMTP directly.

## Async

Every service method that performs I/O is `async Task<T>` / `async Task` and ends with the `Async` suffix. Do not use `.Result` or `.Wait()`. `ConfigureAwait(false)` is not used in service code (ASP.NET Core has no sync context to escape).

## Testing notes

Services are the primary unit-test target — see `Docs/Core/07-testing-rules.md`. Mock repositories and external dependencies (Kafka publisher, email sender, Google auth client). Integration tests go through controllers with a real database; do not write integration tests against services in isolation.
