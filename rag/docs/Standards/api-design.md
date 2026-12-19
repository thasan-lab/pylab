# API Design Standards

Rules for adding or modifying HTTP endpoints in the `Cefalo.AttendanceManagement.Api` project. The API is the HTTP boundary — controllers orchestrate HTTP, services orchestrate domain.

For the architectural framing see `../Architecture/api-layer.md`. For DTO and validation rules see `validation.md`.

---

## Base controller

Every controller inherits `AttendanceManagementControllerBase`:

```csharp
[Authorize(PolicyName.StandardUser)]
public class LeaveApplicationsController : AttendanceManagementControllerBase
{
    private readonly ILeaveApplicationService _leaveApplicationService;

    public LeaveApplicationsController(ILogger logger, ILeaveApplicationService svc)
        : base(logger)
    {
        _leaveApplicationService = svc;
    }
}
```

The base class provides:

- `Logger` — Serilog `ILogger` scoped to the controller.
- `GetCurrentUserId()`, `GetCurrentUserRole()`, `GetLoggedInUser()`, `CheckIfUserIsHrOrAdmin()`, `HasTeamPersmission()` — claims-reading helpers.
- `Ok<T>(PagedList<T>)` — writes the `X-Pagination` response header and returns the items array as the body.
- `ExportToExcel(...)`, `ExportToPdf(...)`, `ExportToZip(...)` — file-response helpers used by report endpoints.
- `[ApiController]` and `[ApiConventionType(typeof(AttendanceManagementApiConvention))]` are applied at the base level, so every controller inherits automatic 400 validation responses and method-name-prefix-based status code documentation.

Do not re-apply `[ApiController]` or `[ApiConventionType]` on a derived controller.

---

## Routing

- Apply `[Route("api/[controller]")]` at the **class** level.
- Use HTTP-verb attributes per action with relative templates: `[HttpGet("{id}")]`, `[HttpPost]`, `[HttpPut("{id}")]`, `[HttpDelete("{id}")]`.
- Avoid fully-literal route strings on each action (e.g. `[HttpGet("Api/LeaveApplications/{id}")]`). Existing controllers are inconsistent on this — new controllers use the class-level `[Route]` style.
- External-facing endpoints live under `Controllers/External/` and are routed under `api/External/`. They use `[ApiKeyAuthFilter]` instead of JWT (see `authorization.md`).

---

## Verbs and naming

| HTTP verb | Action prefix | Purpose |
|---|---|---|
| `GET` | `Get`, `GetAll` | Read endpoints — typed body |
| `POST` | `Create` | Insert — return `Created("", dto)` |
| `PUT` | `Update` | Full update — return `Ok(dto)` |
| `PATCH` | usually `*StatusChange` | Targeted partial update — see `LeaveStatusChangeDto` |
| `DELETE` | `Delete` | Remove — return `NoContent()` or `Ok()` |

Method-name prefixes feed the API convention (`AttendanceManagementApiConvention`) which infers status codes and hides them from documentation. **Do not add `[ProducesResponseType]` per action** — the convention covers `200/201/204/400/401/403/404/412/500`.

---

## Return types

- `ActionResult<T>` for actions that produce a typed body.
- `ActionResult` for void / status-only responses.
- **Never return a domain entity.** Always a DTO. The controller calls a service that returns a DTO; the controller returns it. Mapping never happens in the controller.

```csharp
[HttpGet("{id}")]
public async Task<ActionResult<LeaveApplicationDetailDto>> GetByIdAsync(int id)
{
    var dto = await _leaveApplicationService.GetByIdAsync(id);
    return Ok(dto);
}
```

For list endpoints, return `ActionResult<IEnumerable<TDto>>` and pass a `PagedList<TDto>` to the base `Ok<T>(PagedList<T>)` overload — pagination metadata flows through the `X-Pagination` header.

---

## Pagination

- Every list endpoint paginates. Use `PagedList<T>` from `Cefalo.AttendanceManagement.Common.Collections` and the base `Ok<T>(PagedList<T>)` overload. The body is the items array; metadata (`TotalCount`, `PageSize`, `CurrentPage`, `TotalPages`, `HasNext`, `HasPrevious`) goes into the `X-Pagination` header as JSON.
- Filter DTOs inherit `PaginationParameter` (`PageNumber`, `PageSize` ≤ 100, `SearchValue`). Examples: `ApplicationFilter`, `AttendanceFilter`, `LeaveStatisticsFilter` — all in `Cefalo.AttendanceManagement.Common.Model`.
- Do **not** return an unbounded `List<T>` from a `GetAll` endpoint.
- Materialize through `PagedList<T>.ToPagedListAsync(IQueryable, pageNumber, pageSize)` in the service so EF generates a `SKIP/TAKE` SQL query.

---

## Authorization

| Attribute | Use it for |
|---|---|
| `[Authorize(PolicyName.StandardUser)]` | Default for authenticated endpoints (any role except Guest) |
| `[Authorize(PolicyName.IsHrOrAdmin)]` | HR/Admin-only actions |
| `[Authorize(PolicyName.IsHrOrAdminOrTeam)]` | HR / Admin / Team-permission users |
| `[Authorize(PolicyName.IsHrOrAdminOrTeamOrEm)]` | HR / Admin / Team / EM |
| `[Authorize(PolicyName.HasTeamPermission)]` | Team or EM roles |
| `[AllowAnonymous]` | Login / refresh endpoints only |
| `[ApiKeyAuthFilter]` | External endpoints under `api/External/` — bypasses JWT |

Always reference `PolicyName` constants from `Api/Cefalo.AttendanceManagement.Api/Utility/Constants/PolicyName.cs`. Do not hardcode policy strings or role values inside controller files. See `authorization.md` for the full mapping.

Apply `[Authorize]` at the **class** level for the most-restrictive policy that covers the typical action, then narrow per action with another `[Authorize]` if a particular endpoint needs it (see `LeaveApplicationsController` for an example of a class-level `[Authorize(PolicyName.StandardUser)]` plus per-action `[Authorize(PolicyName.IsHrOrAdmin)]`).

---

## Validation and binding

- DTOs carry data annotations (`[Required]`, `[MaxLength]`, `[EnumDataType]`, `[DateMoreThan]`). The `[ApiController]` attribute auto-returns 400 with the validation error list when binding fails.
- Do not write manual `ModelState.IsValid` checks — they are redundant. The exception is using `BadRequest("field", "message")` from the base controller for cross-field semantic errors detected after binding (e.g., `id` mismatch in route vs. body — see `LeaveApplicationsController.UpdateAsync`).
- See `validation.md` for the canonical rules.

---

## Error handling

- Controllers contain **no `try/catch`**. The global exception middleware (`AttendanceManagementExceptionConfiguration`) translates:
  - `BadRequestException` → 400
  - `ForbiddenException` → 403
  - `NotFoundException` → 404
  - `NotFoundPreConditionFailedException` → 412
  - Anything else → 500 with a generic `ProblemDetailDto` (no internal stack details outside dev).
- Throw the appropriate typed exception from the **service layer**; the controller stays clean. See `error-handling.md`.

---

## File downloads

- Use `ExportToExcel`, `ExportToPdf`, `ExportToZip` from the base controller. They set the `content-disposition` and `X-AttachmentName` headers correctly and return a `FileContentResult`.
- Templates live in `Api/Cefalo.AttendanceManagement.Api/media/report-templates/`. Reuse them rather than building a workbook from scratch.
- For large exports (yearly reports across the full org) enqueue a Hangfire job rather than blocking the HTTP request. See `../Claude/10-performance-guidelines.md`.

---

## Versioning

- No formal versioning scheme is in use. External-facing endpoints under `api/External/` are intentionally separated so they can evolve independently of internal endpoints; they are not URL- or header-versioned today.
- Breaking changes to internal endpoints are coordinated with the frontend team — do not silently rename a route or change a DTO shape.

---

## Swagger

- Swagger UI is available at `/swagger` when `EnableSwagger: true` (dev/test). Disabled in production.
- Endpoints are auto-discovered. XML doc comments on controllers and DTOs improve the rendered output. Add them when the endpoint or DTO has non-obvious semantics.

---

## Patterns to copy

### Standard CRUD controller

```csharp
[Authorize(PolicyName.StandardUser)]
[Route("api/[controller]")]
public class FoosController : AttendanceManagementControllerBase
{
    private readonly IFooService _fooService;

    public FoosController(ILogger logger, IFooService fooService) : base(logger)
        => _fooService = fooService;

    [HttpGet]
    public async Task<ActionResult<IEnumerable<FooDto>>> GetAllAsync([FromQuery] FooFilter filter)
        => Ok(await _fooService.GetAllAsync(filter));

    [HttpGet("{id}")]
    public async Task<ActionResult<FooDto>> GetByIdAsync(int id)
        => Ok(await _fooService.GetByIdAsync(id));

    [Authorize(PolicyName.IsHrOrAdmin)]
    [HttpPost]
    public async Task<ActionResult<FooDto>> CreateAsync([FromBody] FooUpsertDto dto)
        => Created("", await _fooService.CreateAsync(dto));

    [Authorize(PolicyName.IsHrOrAdmin)]
    [HttpPut("{id}")]
    public async Task<ActionResult<FooDto>> UpdateAsync(int id, [FromBody] FooUpsertDto dto)
    {
        if (id != dto.Id) return BadRequest(nameof(dto.Id), "The value in request and body do not match");
        return Ok(await _fooService.UpdateAsync(dto));
    }

    [Authorize(PolicyName.IsHrOrAdmin)]
    [HttpDelete("{id}")]
    public async Task<ActionResult> DeleteAsync(int id)
    {
        await _fooService.DeleteAsync(id);
        return NoContent();
    }
}
```

### Paginated list endpoint

```csharp
[HttpGet]
public async Task<ActionResult<IEnumerable<LeaveApplicationDetailDto>>> GetAllAsync([FromQuery] ApplicationFilter filter)
{
    var page = await _leaveApplicationService.GetAllAsync(filter);
    return Ok(page); // base controller handles X-Pagination
}
```

---

## Anti-patterns

- Returning a domain entity from a controller. Always DTOs.
- `try/catch` in a controller action.
- `[ProducesResponseType]` per action — the convention handles documented status codes.
- Hardcoding role strings (`[Authorize(Roles = "1,2")]`). Use `PolicyName` constants.
- Building a `List<T>` and returning it without pagination.
- Reading or writing `HttpContext.Session` — the API is stateless. Authenticated state is on the JWT.

---

## See also

- `../Architecture/api-layer.md` — architectural framing.
- `validation.md` — DTO validation rules.
- `error-handling.md` — typed-exception → HTTP status mapping.
- `authorization.md` — JWT, policies, and the API-key filter.
- `automapper.md` — controllers do not map; services do.
