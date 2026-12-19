# API Layer

The API project (`Api/Cefalo.AttendanceManagement.Api`) is the HTTP boundary. It hosts controllers, middleware, dependency wiring, configuration, and report templates. It depends on the Services layer only — never on Repositories or DB directly.

## Base controller

All controllers inherit `AttendanceManagementControllerBase`. The base class provides:

- `Logger` — a Serilog `ILogger` scoped to the controller
- `GetCurrentUserId()`, `GetCurrentUserRole()`, `GetLoggedInUser()` — read claims from the JWT
- `Ok<T>(PagedList<T>)` — writes pagination metadata into the `X-Pagination` response header and returns the items array as the body
- `ExportToExcel(...)`, `ExportToPdf(...)`, `ExportToZip(...)` — file response helpers used by report endpoints

Inherit it for every new controller.

## Routing

- Class-level `[Route("api/[controller]")]`.
- Per-action HTTP-verb attributes with relative templates: `[HttpGet("{id}")]`, `[HttpPost]`, etc.
- Avoid fully-literal route strings on each action — they make the controller harder to scan and lead to drift between actions.

External-facing endpoints live under `api/External/` and are versioned independently of internal endpoints.

## Return types

- `ActionResult<T>` for actions that produce a typed body.
- `ActionResult` for void actions (status-only responses).
- Never return a domain entity. DTOs only — see `service-layer.md` and the coding standards.

## Status codes and conventions

The base class applies `[ApiConventionType(typeof(AttendanceManagementApiConvention))]` which infers standard status codes from action method-name prefixes (`Get`, `GetAll`, `Create`, `Update`, `Delete`).

Do not add `[ProducesResponseType]` per action. The convention covers it. Adding them manually causes drift between actual and documented behaviour.

## Authorization

| Attribute | Use it for |
|---|---|
| `[Authorize(PolicyName.StandardUser)]` | Default for authenticated endpoints (any role except Guest) |
| `[Authorize(PolicyName.IsHrOrAdmin)]` | HR/Admin-only actions |
| `[AllowAnonymous]` | Authentication endpoints only (login, refresh) |
| `[ApiKeyAuthFilter]` | External endpoints under `api/External/` — bypasses JWT |

Always reference policies via the `PolicyName` constants class. Do not hardcode role values or claim strings inside controllers.

## Pagination

List endpoints return a `PagedList<T>` from the service and call the base controller's `Ok<T>(PagedList<T>)` overload. The pagination metadata (page, page size, total) is written to the `X-Pagination` response header; the body is the items array.

Do not return unbounded `List<T>` from list endpoints.

## File downloads

Report endpoints call `ExportToExcel`, `ExportToPdf`, or `ExportToZip` on the base controller. Templates live in `Media/report-templates/` and should be reused rather than building workbooks from scratch. Large exports (e.g., yearly reports for the whole org) should be enqueued as Hangfire jobs rather than run inline — see `Docs/Core/10-performance-guidelines.md`.

## Error handling

Controllers contain no `try/catch`. The global exception middleware (`AttendanceManagementExceptionConfiguration`) translates:

- `BadRequestException` → 400
- `ForbiddenException` → 403
- `NotFoundPreConditionFailedException` → 412
- Anything else → 500 with a generic `ProblemDetailDto` (no internal stack details)

Throw the appropriate typed exception from the service layer; the controller stays clean.

## Validation

`[ApiController]` automatically returns 400 with the validation error list when DTO model validation fails. Use data annotations (`[Required]`, `[MaxLength]`, `[EnumDataType]`, plus the custom `[DateMoreThan]`) on input DTOs. There is no FluentValidation pipeline.

## Swagger

Swagger UI is available at `/swagger` when `EnableSwagger: true` (dev/test). It is disabled in production. Endpoints are auto-discovered; XML doc comments on controllers/DTOs improve the rendered output.
