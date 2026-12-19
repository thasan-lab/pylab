# C# Standards

Language-level conventions for the `attendance-app-backend` solution. These are the rules every C# file must follow regardless of which layer it lives in.

For layer-specific patterns see the sibling files in this folder. For the broader coding standards see `../Claude/05-coding-standards.md`.

---

## Target framework

- .NET 8.0 across every project in the solution.
- C# language version: whatever the SDK ships by default — do not pin `<LangVersion>` per-project.
- Nullable reference types are **not** enabled solution-wide. Do not turn `<Nullable>enable</Nullable>` on inside an existing project — null-flow annotations are inconsistent with the rest of the codebase. New projects may opt in if they have no public surface shared with the rest of the solution.

---

## Naming

| Element | Style | Example |
|---|---|---|
| Class, interface (with `I` prefix), struct, enum, method, property, public const | `PascalCase` | `LeaveApplicationService`, `ILeaveApplicationRepository`, `GetByIdAsync` |
| Local variable, parameter | `camelCase` | `leaveApplication`, `userId` |
| Private injected field | `_camelCase` (underscore prefix) | `_leaveApplicationRepository` |
| Async method | suffix `Async` | `GetByIdAsync`, `BeginTransactionAsync` |
| Type-suffix conventions | see `../Claude/05-coding-standards.md` § Specific Suffixes | `*Service`, `*Repository`, `*Controller`, `*Dto`, `*Configuration`, `*Exception` |

### Field-naming caveat
Older code uses bare `camelCase` private fields with explicit `this.` qualification. **Do not introduce new `this.fieldName` style fields.** All new private injected fields use the `_camelCase` convention. When you touch an old constructor and add a new dependency, leave the surrounding fields alone — only the new field follows the new rule.

### File and namespace layout
- One public type per file. The filename matches the type name exactly (`LeaveApplicationService.cs`).
- Namespaces mirror the project + folder structure: `Cefalo.AttendanceManagement.<Layer>.<Domain>`.
- Each domain concept gets its own subfolder under the layer project (`Services/LeaveApplication/`, `Repositories/User/`).
- Interfaces co-locate with their single implementation in the same folder.

---

## Async / await

- Every I/O-bound method is `async Task` / `async Task<T>` and ends with `Async`.
- The only methods that may stay synchronous are:
  - Pure computation helpers (no allocations involving I/O).
  - Methods that return `IQueryable<T>` for caller-side composition — async-ifying an `IQueryable` factory is meaningless. Name them `GetAllAsQueryable` or `Get<Domain>AsQueryable`. See `repository-pattern.md` and `ef-core.md`.
  - Enum / display-name helpers in `Common/Utility/`.
- **Never** call `.Result`, `.Wait()`, or `.GetAwaiter().GetResult()` inside services or repositories. They deadlock under load and hide cancellation.
- **Do not** add `ConfigureAwait(false)` in service/repository code. ASP.NET Core has no synchronization context to escape. The exception middleware (`AttendanceManagementExceptionConfiguration`) is the only place it appears today, and that is intentional.
- Do not swallow `OperationCanceledException` or `TaskCanceledException`. If a caller cancels, propagate.

---

## Nullability and defensive code

- Trust framework guarantees. Do not validate that `[Required]` DTO properties are non-null inside services — the `[ApiController]` model-binding layer rejects the request before the service runs. See `validation.md`.
- Do not add null checks on injected dependencies in constructors. DI will fail at startup if a binding is missing.
- Validate at **system boundaries only**: query-string parsing, file uploads, third-party API responses, deserialized message-broker payloads.
- Never return `null` to signal an error. Throw a typed domain exception instead — see `error-handling.md`.

---

## Exceptions

- Throw the typed exceptions from `Cefalo.AttendanceManagement.Common.Exceptions/`:
  - `BadRequestException` (400)
  - `ForbiddenException` (403)
  - `NotFoundPreConditionFailedException` (412)
  - `NotFoundException` (404), `SettingsNotFoundException` (404)
- Do not catch these in services or controllers — the global middleware translates them to `ProblemDetailDto` JSON. See `error-handling.md`.
- Do **not** throw bare `Exception`, `ApplicationException`, or `InvalidOperationException` for domain errors.
- `try/catch` is only acceptable in infrastructure-adjacent code (Kafka consumers, file I/O, sync jobs, middleware) where the failure must be logged and recovered from rather than propagated.

---

## Collections and LINQ

- Prefer `IEnumerable<T>` / `IReadOnlyList<T>` for return types when the caller does not need to mutate.
- Materialize EF Core queries with `ToListAsync()` / `FirstOrDefaultAsync()` / `SingleOrDefaultAsync()` — never `.ToList()` on an `IQueryable<T>` returned from EF.
- Do not enumerate an `IEnumerable<T>` parameter twice. If you need to, call `.ToList()` once and reuse the list.
- Use `Any()` rather than `Count() > 0` for existence checks.

---

## Strings, dates, primitives

- Use string interpolation (`$"...{value}..."`) over `string.Format` for new code.
- Use the helpers in `Cefalo.AttendanceManagement.Common.Extensions/`:
  - `string.Sanitize()`, `string.IsNullOrEmptyOrWhiteSpace()`
  - `DateTime?.Sanitize()`, `DateTime.GetDifferenceInYearMonth()`
- All persisted timestamps are `DateTime.UtcNow` (audit logs, `Created`, `LastModified`). Do not store `DateTime.Now` — the `BaseEntityLogRepository` writes UTC.
- `decimal` for money-like and partial-day quantities (e.g., `LeaveApplication.TotalNumberOfWorkingDays`). Never `float` or `double` for those.

---

## Logging

- Inject `Serilog.ILogger`. Controllers expose it through `AttendanceManagementControllerBase.Logger`.
- Use **structured templates**, not interpolated strings:
  - Good: `Logger.Information("Approved leave {leaveApplicationId} for user {userId}", appId, userId)`
  - Bad: `Logger.Information($"Approved leave {appId} for user {userId}")`
- Do not log full DTOs at `Information`. Prefer ids and counts. PII goes through `Debug` at most.
- No `Console.WriteLine` in request-path code. The DbContext writes EF SQL to console in `#if DEBUG` builds — that is the only sanctioned use.

---

## Records, pattern matching, modern syntax

- File-scoped namespaces are accepted but not required. Match the existing file's style when editing.
- Records may be used for new internal value-shaped types (filters, immutable result objects). Do **not** convert existing entity classes to records — EF Core entities must remain mutable classes.
- Pattern matching, `switch` expressions, target-typed `new()` are all encouraged for readability where they improve over the alternative.
- Top-level statements: avoid in production projects. `Program.cs` uses the explicit `Main` style for consistency with the rest of the solution.

---

## Dependency injection

- Constructor injection only. No property injection, no service-locator calls (`HttpContext.RequestServices.GetService<T>()`) inside services or repositories.
- Lifetimes: services, repositories, and `IPublisher<>` are `Scoped`. Configuration POCOs are `Singleton`. See `../Claude/04-architecture-rules.md`.
- Register every new service and repository inside `AttendanceManagementDependencyConfiguration`. Do not scatter registrations.

---

## Cross-cutting hygiene

- One responsibility per method. If a method has both `And` and a transaction-control parameter, split it.
- Keep methods short enough that the AAA / parameter-checking / business-rule sections are visible without scrolling.
- Comments explain **why** something is non-obvious — not what the code does. See the root `CLAUDE.md` guidance.
- No region directives for grouping unrelated members. Existing `#region` blocks (e.g., in `BaseEntityLogRepository`) are tolerated; do not add new ones for new code.

---

## See also

- `../Claude/05-coding-standards.md` — the canonical naming and project-structure rules.
- `ef-core.md` — query rules including eager-vs-lazy loading.
- `repository-pattern.md`, `unit-of-work.md`, `api-design.md`, `validation.md`, `error-handling.md`, `authorization.md`, `testing.md` — peer documents in this folder.
