# Validation Standards

Validation in this solution is split between **input validation** (shape of the request) and **business validation** (rules that depend on stored data). The two layers run in different places and use different tools.

For error responses see `error-handling.md`. For DTO conventions see `../Claude/05-coding-standards.md`.

---

## Two layers, two responsibilities

| Layer | Where it runs | What it catches | Failure mode |
|---|---|---|---|
| Input validation | `[ApiController]` model binding (before any service code) | Missing required fields, malformed types, length/range/enum violations, cross-field date comparisons | Auto-400 with the validation error list |
| Business validation | Service layer | Eligibility, balance, status transitions, cross-row uniqueness, role-based authorisation beyond what `[Authorize]` can express | `throw new BadRequestException(...)` / `ForbiddenException(...)` / `NotFoundPreConditionFailedException(...)` |

If you find yourself adding a runtime "is this string null" check inside a service for a field that already has `[Required]` on the DTO, delete the check. The framework rejected the request before the service was reached.

---

## Input validation — data annotations on DTOs

This codebase **does not use FluentValidation**. All input validation is data annotations on the DTO, evaluated by the `[ApiController]` filter. The base controller already has `[ApiController]` applied.

### Allowed annotations

| Attribute | Use it for |
|---|---|
| `[Required]` | Non-nullable, must be present in the JSON body |
| `[MaxLength(N)]` | Strings — typically mirrors the entity column length |
| `[MinLength(N)]` | Strings — rare, only when there is a real lower bound |
| `[Range(min, max)]` | Numeric bounds |
| `[EnumDataType(typeof(MyEnum))]` | When the DTO carries the enum as `int` (so the JSON is a number) |
| `[StringLength(maximum, MinimumLength = ...)]` | When you need both bounds in one attribute |
| `[EmailAddress]` | Email fields |
| `[DataType(DataType.Date)]` | Hint to the model binder; rarely needed since `DateTime` is parsed natively |
| `[DateMoreThan("OtherProperty")]` | Custom — `ToDate ≥ FromDate` style cross-field date comparison |

### Custom: `[DateMoreThan]`

Defined in `Cefalo.AttendanceManagement.Common.Validations.DateMoreThanAttribute`. Validates that the decorated `DateTime` property is **≥** the named comparison property. Both null = success; either null and the other not = success (so it composes with `[Required]`, which catches the null case if needed).

```csharp
public class LeaveApplicationDto : BaseApplication
{
    [Required]
    public DateTime FromDate { get; set; }

    [Required]
    [DateMoreThan(nameof(FromDate), ErrorMessage = "ToDate must be on or after FromDate.")]
    public DateTime ToDate { get; set; }
}
```

When you need a new cross-field rule, add a new attribute alongside `DateMoreThanAttribute` in `Common/Validations/`. Keep them small, focused, and reflection-driven the same way `DateMoreThanAttribute` is.

### Where to put annotations

- On the **DTO**, not the entity. Entities only carry simple persistence-shape annotations (`[Required]`, `[MaxLength]`) for EF model building — see `ef-core.md`.
- For DTOs that map to existing entities, mirror the entity's column constraints on the DTO. If the entity says `[MaxLength(150)]`, the input DTO should too.

### `BaseApplication` already validates

`Cefalo.AttendanceManagement.DataTransferObjects.Common.BaseApplication` has `[Required]` on `UserId`, `FromDate`, `ToDate`. Application DTOs that inherit it (`LeaveApplicationDto`, `RemoteWorkApplicationDto`, etc.) already get those checks for free — do not re-decorate.

### What auto-400 looks like

When binding fails, ASP.NET Core returns a 400 with a JSON body containing the validation errors keyed by property name. The shape is the standard `ValidationProblemDetails`. Frontend already consumes this — do not customise the shape per controller.

### Manual `BadRequest("field", "message")` — the narrow exception

`AttendanceManagementControllerBase` exposes:

```csharp
protected BadRequestObjectResult BadRequest(string fieldName, string message)
{
    ModelState.AddModelError(fieldName, message);
    return BadRequest(ModelState);
}
```

Use it only for cross-field semantic errors detected after model binding — the canonical example is route-vs-body id mismatch:

```csharp
[HttpPut("{id}")]
public async Task<ActionResult<LeaveApplicationDetailDto>> UpdateAsync(int id, [FromBody] LeaveApplicationDto dto)
{
    if (id != dto.Id)
        return BadRequest(nameof(dto.Id), "The value in request and body do not match");

    return Ok(await _service.UpdateAsync(dto));
}
```

Anything more sophisticated belongs in the service layer as a `BadRequestException` throw.

---

## Business validation — service layer throws typed exceptions

Once the service is reached, the input shape is valid. The service is responsible for everything that requires reading state to decide:

- "Does this user have enough remaining balance?"
- "Is this leave application in a status that allows transition to Approved?"
- "Is the manager approving an application from their own team?"
- "Does this team name already exist?"
- "Is the referenced settings row present?"

The pattern is **always** `throw a typed exception`. Never return `null`, `false`, or an error code to signal a business failure.

```csharp
public async Task<LeaveApplicationDetailDto> ApproveAsync(int id, CurrentUser approver)
{
    var app = await _repo.GetByIdAsync(id)
        ?? throw new NotFoundPreConditionFailedException(id);

    if (app.Status != LeaveStatus.Requested)
        throw new BadRequestException("Only Requested applications can be approved.");

    if (!await _userService.CanApproveAsync(app.UserId, approver))
        throw new ForbiddenException(); // default message

    // ...
}
```

The mapping between exception type and HTTP status code is in `error-handling.md`. The global middleware does the translation.

---

## What to validate where — checklist

Before adding a check, ask:

1. **Can a data annotation cover this?** If yes, put it on the DTO and delete any service-layer mirror.
2. **Does this depend on stored data?** If yes, it is business validation — service layer, throw a typed exception.
3. **Is this just a null guard on a `[Required]` property?** Delete it. The framework already rejected the request.
4. **Is this an authorization check?** If a `[Authorize(PolicyName.X)]` attribute can express it, use that. If not (e.g., "only the manager of this user's team"), put it in the service and throw `ForbiddenException`.

---

## Anti-patterns

- **Manual `if (string.IsNullOrEmpty(dto.X)) return BadRequest(...);`** in a controller for a `[Required]` field — already covered.
- **Re-checking `[MaxLength]` constraints in services** — already enforced at the API boundary.
- **Returning a `ValidationResult`-style object from a service.** Services throw; they do not return validation containers.
- **Catching `ValidationException` in middleware to re-shape the response** — the standard `ValidationProblemDetails` is the contract. Don't fork it.
- **Adding FluentValidation.** It is not used here, do not introduce it. Adding a NuGet dependency requires user approval per `../Claude/09-forbidden-actions.md`.

---

## Filters and pagination input

Filter DTOs (`ApplicationFilter`, `AttendanceFilter`, etc., in `Common/Model/`) inherit `PaginationParameter`. The page-size cap (≤ 100) is enforced inside `PaginationParameter` itself — do not re-validate page size in services or controllers.

---

## See also

- `error-handling.md` — typed exceptions and the global middleware.
- `api-design.md` — controller-level patterns (no `try/catch`, base-controller helpers).
- `../Claude/05-coding-standards.md` — DTO suffix conventions and the `UpsertDto` pattern.
- `Cefalo.AttendanceManagement.Common/CLAUDE.md` — full reference for the shared validation/utility/exceptions library.
