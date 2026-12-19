# Error Handling Standards

Errors flow one direction in this solution: **services throw typed exceptions**, the global middleware translates them to HTTP responses. Controllers contain no `try/catch`. Repositories let EF exceptions bubble.

For DTO-shape validation see `validation.md`. For controller patterns see `api-design.md`.

---

## Exception types and HTTP mapping

All custom exceptions live in `Cefalo.AttendanceManagement.Common.Exceptions/`. The mapping is implemented in `Api/Cefalo.AttendanceManagement.Api/Utility/ExceptionResponseUtility.cs`.

| Exception | HTTP status | When to throw |
|---|---|---|
| `BadRequestException` | 400 | Input is well-formed but a business rule rejects it (e.g., insufficient leave balance, invalid status transition) |
| `ForbiddenException` | 403 | Caller is authenticated but not allowed (e.g., manager approving outside their team). Has a default message — pass a more specific one when useful |
| `NotFoundException` | 404 | Generic "the thing you asked about does not exist" |
| `NotFoundPreConditionFailedException` | 412 | Record-id-aware not-found — most "id-N does not exist" cases use this. Constructor takes the `int id` and produces `"Record with id 'N' was not found in the system"` |
| `SettingsNotFoundException` | 404 | Specific subtype: a required configuration entry is missing |
| `DbUpdateException` | 400 (when SQL 2601 unique-key or 547 FK violation) / 500 (anything else) | Do not throw directly — let EF raise it. The middleware extracts a friendly message via `SqlException.Number` |
| Any other unhandled `Exception` | 500 | Generic `ProblemDetailDto` body. No stack trace outside dev. |

**Do not** add a new exception type unless the semantics genuinely differ from the five above. The list is intentionally narrow.

---

## How the middleware works

`AttendanceManagementExceptionConfiguration.UseAttendanceManagementExceptions` wires `app.UseExceptionHandler` and:

1. Reads the unhandled exception from `IExceptionHandlerPathFeature`.
2. Calls `ExceptionResponseUtility.GetStatusCodeFromException(exception)` to compute `(statusCode, message)`.
3. Builds a `ProblemDetails` and maps it to `ProblemDetailDto` via AutoMapper.
4. Logs the exception with the request path.
5. Sets `Access-Control-Allow-Origin: *` (necessary because ASP.NET Core clears response headers on exception), the status code, `Content-Type: application/json`, and writes the serialised body.
6. In `dev`, includes `exception.StackTrace` in `Detail`. In other environments, that field is `null`.

The middleware is wired in `Startup.Configure` early in the pipeline so it catches everything from controllers, filters, and downstream middleware.

---

## Where to throw

### Service layer — yes

The service is the only layer that throws domain exceptions deliberately:

```csharp
public async Task<LeaveApplicationDetailDto> ApproveAsync(int id, CurrentUser approver)
{
    var app = await _repo.GetByIdAsync(id);
    if (app is null)
        throw new NotFoundPreConditionFailedException(id);

    if (app.Status != LeaveStatus.Requested)
        throw new BadRequestException("Only Requested applications can be approved.");

    if (!await _userService.CanApproveAsync(app.UserId, approver))
        throw new ForbiddenException();

    // ... transition + persist + publish
}
```

Use `ErrorMessages` const strings from `Cefalo.AttendanceManagement.Common.Consts` for messages that surface to the user — keep the inline strings limited to one-off cases.

### Controller layer — no

Controllers do **not** throw and do **not** catch. The two narrow exceptions:

1. The base controller's `BadRequest("field", "message")` helper for cross-field semantic errors detected after model binding (e.g., route-vs-body id mismatch). See `validation.md`.
2. Returning `ActionResult` short-circuits like `Forbid()`, `NotFound()`, `BadRequest()` — but in this codebase those almost never appear; throwing the typed exception from the service is the standard.

### Repository layer — almost never

Repositories should let exceptions bubble. The two patterns that exist:

1. `BaseRepository.RemoveBaseAsync` and `UpdateBaseAsync` throw `NotFoundPreConditionFailedException(id)` when the record is missing. That is intentional — the repository is the only layer that can know the row is missing without a separate read.
2. `BaseRepository.RemoveBaseAsync` throws a bare `Exception` if `SaveChangesAsync` returns an unexpected affected-row count. **Do not copy this pattern.** New code that needs to assert a save outcome should throw a specific typed exception (or simply trust EF; it throws `DbUpdateConcurrencyException` if no rows were affected).

### Infrastructure-adjacent code — `try/catch` is acceptable

Kafka consumers, file I/O, sync jobs, scheduled Hangfire tasks, and middleware may use `try/catch` when the failure must be **logged and recovered from** rather than propagated. Always log with structured Serilog templates and re-throw if you cannot recover.

---

## Forbidden patterns

- **`try/catch` in a controller action.** The middleware exists for this. If you need to translate a third-party exception into a domain exception, do it in the service.
- **Catching `Exception` and re-throwing as `BadRequestException`.** That hides real bugs as user errors and breaks logging. Let unknowns propagate to the 500 path.
- **Returning `null` to mean "not found".** Throw `NotFoundPreConditionFailedException(id)` (or `NotFoundException` if no id is involved).
- **Returning `bool` / `int` error codes from services.** Services either return data or throw.
- **Writing to `Response.Body` directly from a controller** to "shape" an error. Use the typed exception so the middleware-shaped JSON stays consistent for the frontend.
- **Catching `DbUpdateException` to inspect `SqlException.Number` inline.** That logic lives in `ExceptionResponseUtility.SetDbUpdateExceptionData`. Keep it there.
- **Throwing `BadRequestException` for shape errors that data annotations could catch.** Put the annotation on the DTO instead — see `validation.md`.

---

## Logging on the error path

- The middleware logs every unhandled exception once, with the request path and the exception object: `logger.Error(exception, "Something went wrong for request {requestPathVariable}", path)`.
- Do not also log the same exception inside the service. That double-logs and clutters the trail.
- If a service catches and recovers (infra layer), log at `Warning` or `Error` with structured properties, then continue. Re-throwing means the middleware will log too — which is fine for the unrecovered case.

---

## ProblemDetailDto

The shape returned to the client is `Cefalo.AttendanceManagement.DataTransferObjects.Error.ProblemDetailDto` — a thin wrapper over the standard `ProblemDetails` (status, title, instance, detail). Do not version this shape per controller. Do not include sensitive context (stack traces, internal ids of unrelated entities, raw SQL) in production responses.

The `Detail` field carries the stack trace **only in dev** (`isDev: true` passed from `Startup`).

---

## Quick reference

| Situation | What to do |
|---|---|
| User submits leave starting in the past | Throw `BadRequestException("Cannot apply leave for past dates.")` |
| Approver tries to approve their own application | Throw `ForbiddenException("You cannot approve your own application.")` |
| Caller asks for `LeaveApplication` id 999 that does not exist | Throw `NotFoundPreConditionFailedException(999)` |
| Settings row missing during a working-days calculation | Throw `SettingsNotFoundException(...)` |
| Unique-index violation on `Team.Name` | Let EF throw `DbUpdateException` — middleware turns it into a friendly 400 |
| Kafka publish fails inside `LeaveApplicationService.ApproveAsync` | Service-level `try/catch`, log at `Error`, decide whether to swallow (best-effort notification) or rethrow (must succeed) |
| Controller receives a route-id mismatch with the body id | `return BadRequest(nameof(dto.Id), "The value in request and body do not match");` |

---

## See also

- `validation.md` — DTO data annotations and the input-vs-business validation split.
- `api-design.md` — controller-level rules (no `try/catch`).
- `Cefalo.AttendanceManagement.Common/CLAUDE.md` — full table of exception types.
