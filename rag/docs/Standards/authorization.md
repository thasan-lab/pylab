# Authorization Standards

Authorization in this solution has three pieces: JWT bearer authentication, named role-based policies, and an API-key filter for external endpoints. This document is the rulebook for picking the right attribute and reading caller identity.

For the JWT signing/validation configuration see `Api/Cefalo.AttendanceManagement.Api/Configuration/AttendanceManagementAuthenticationConfiguration.cs`. For policy definitions see `AttendanceManagementAuthorizationConfiguration.cs`.

---

## Authentication scheme

- **JWT Bearer**, HS256, 30-day lifetime. Issued by this API itself — there is no external identity provider.
- The signing secret comes from `AttendanceManagement:AuthenticationConfiguration:Secret` in configuration. Override via environment variable in non-local environments. Never commit secrets — see `../Claude/09-forbidden-actions.md`.
- Token validation parameters (`AttendanceManagementAuthenticationConfiguration.cs`):
  - `ValidateIssuerSigningKey = true`
  - `ValidateIssuer = false`, `ValidateAudience = false`
  - `ValidateLifetime = true`, `ClockSkew = TimeSpan.Zero`
  - `RequireHttpsMetadata = false` (HTTPS termination is the gateway's job)
- Google OAuth is an alternative login path (`GoogleJsonWebSignature.ValidateAsync`). It produces the same kind of token via the auth controller — downstream code does not branch on auth method.

### Token claims

| Claim | Source | Used for |
|---|---|---|
| `ClaimTypes.NameIdentifier` | userId | `GetCurrentUserId()` on the base controller |
| `ClaimTypes.Role` | int string of `Role` enum | `[Authorize(PolicyName.X)]` policies, `GetCurrentUserRole()` |
| `ClaimTypes.Email` | email | logging, audit |
| `name`, `displayName` | display info | UI helpers |
| `hasTeamManagerPermission` | bool string | `HasTeamPersmission()` on the base controller |

---

## Roles

Defined in `Cefalo.AttendanceManagement.Common.Enum.ModelValue.Role`:

| Value | Role |
|---|---|
| 1 | Admin |
| 2 | HR |
| 3 | User |
| 4 | Team |
| 5 | Guest |
| 6 | EM |

The `Role` enum value is serialised to the token as its integer string (`Role.Admin.ConvertToIntegerString()` → `"1"`). The `[Authorize]` policy machinery compares against those integer strings — do **not** put role names in tokens.

---

## Policy attributes

| Policy constant | Roles permitted | Use it for |
|---|---|---|
| `PolicyName.StandardUser` | Admin, HR, User, Team, EM | Default for authenticated endpoints (any role except Guest) |
| `PolicyName.IsHrOrAdmin` | Admin, HR | HR/Admin-only actions (e.g., approving leave on behalf of someone else) |
| `PolicyName.IsHrOrAdminOrTeam` | Admin, HR, Team | HR/Admin or team-permission users (e.g., team-scoped reports) |
| `PolicyName.IsHrOrAdminOrTeamOrEm` | Admin, HR, Team, EM | Same as above plus engineering manager |
| `PolicyName.HasTeamPermission` | Team, EM | Endpoints scoped to people who manage a team |

Attribute usage on controllers:

```csharp
[Authorize(PolicyName.StandardUser)]
public class LeaveApplicationsController : AttendanceManagementControllerBase
{
    // class-level attribute = default for every action

    [HttpPut("{id}")]
    [Authorize(PolicyName.IsHrOrAdmin)] // narrower override for this action
    public async Task<ActionResult<...>> UpdateAsync(...) { ... }
}
```

**Always reference `PolicyName` constants** from `Api/Cefalo.AttendanceManagement.Api/Utility/Constants/PolicyName.cs`. Do not hardcode role values, claim strings, or `[Authorize(Roles = "1,2")]`.

### Adding a new policy

1. Add the constant in `PolicyName.cs`.
2. Register the policy in `AttendanceManagementAuthorizationConfiguration.cs`:
   ```csharp
   .AddPolicy(PolicyName.NewPolicy, policy =>
       policy.RequireRole(Role.Admin.ConvertToIntegerString(), Role.HR.ConvertToIntegerString()))
   ```
3. Apply via `[Authorize(PolicyName.NewPolicy)]`.

Do not introduce ad-hoc policies inline on a controller. Centralised registration is what keeps the role matrix readable.

---

## `[AllowAnonymous]`

Use only on authentication endpoints — login, refresh, password reset, Google sign-in. Every other endpoint must be authenticated.

---

## API-key filter for external endpoints

External-facing endpoints (under `Controllers/External/` and routed at `api/External/`) bypass JWT and use `[ApiKeyAuthFilter]` instead.

```csharp
[ApiKeyAuthFilter]
[Route("api/External/[controller]")]
public class ExternalLeaveController : AttendanceManagementControllerBase { ... }
```

The filter reads the `X-Api-Key` header (constant: `AuthConstant.ApiKeyHeaderName`) and compares it against the `X-Api-Key` environment variable. Mismatch or missing → `401 Unauthorized`.

Notes:

- The API key is set per environment via the `X-Api-Key` env var. Never commit it.
- External endpoints are versioned independently — they can evolve without breaking internal clients.
- Do not stack `[Authorize]` and `[ApiKeyAuthFilter]` on the same action. External clients do not have JWTs.

---

## Reading caller identity in a controller

Use the helpers on `AttendanceManagementControllerBase` — never read claims directly:

```csharp
var userId   = GetCurrentUserId();        // int from ClaimTypes.NameIdentifier
var role     = GetCurrentUserRole();      // Role enum from ClaimTypes.Role
var hasTeam  = HasTeamPersmission();      // bool from "hasTeamManagerPermission"
var current  = GetLoggedInUser();         // CurrentUser { Id, Role, HasTeamPersmission }
var isHrAdmin = CheckIfUserIsHrOrAdmin(); // bool
```

Pass `CurrentUser` to the service when business rules depend on the caller (see `LeaveApplicationsController.CreateAsync`):

```csharp
var currentUser = GetLoggedInUser();
return Created("", await _leaveApplicationService.CreateOrUpdateAsync(dto, currentUser));
```

---

## Reading caller identity in a service

- **Don't read `HttpContext` directly inside a service.** The service receives the caller as a parameter from the controller.
- The exception is the **audit pipeline**: `AttendanceManagementContext.SaveChangesAsync` reads the static `CurrentLoggedInUser.UserId`, which is set by middleware. Do not add new consumers of that static — see `../Claude/05-coding-standards.md` § Known Issues. For new audit/user-context needs prefer injecting `IHttpContextAccessor` directly into the consumer.

---

## Authorisation that policies cannot express

When the rule depends on data — "the approver must manage the applicant's current team" — the controller passes `CurrentUser` to the service, and the service throws `ForbiddenException` after checking. Example:

```csharp
public async Task ApproveAsync(int applicationId, CurrentUser approver)
{
    var app = await _leaveApplicationRepo.GetByIdAsync(applicationId)
        ?? throw new NotFoundPreConditionFailedException(applicationId);

    if (!await _userService.CanApproveAsync(app.UserId, approver))
        throw new ForbiddenException("You are not authorised to approve this application.");

    // ... transition + save
}
```

See `error-handling.md` for the full typed-exception map.

---

## CORS

CORS is configured in `AttendanceManagementCorsConfiguration`. Allowed origins per environment are bound from configuration. Do not edit the policy inline; add origins to the appsettings of the relevant environment. CORS is a public surface — review changes carefully.

---

## Forbidden patterns

- `[Authorize(Roles = "1,2")]` — hardcoded role string. Use `PolicyName` constants.
- Reading `HttpContext.User.Claims` inside a service. Pass `CurrentUser` from the controller.
- Removing `[Authorize]` from an existing endpoint without explicit instruction (see `../Claude/09-forbidden-actions.md`).
- Exposing `[AllowAnonymous]` on anything other than authentication endpoints.
- Putting JWT alongside `[ApiKeyAuthFilter]` on the same action.
- Embedding the API key or JWT secret in any committed file.

---

## See also

- `api-design.md` — applying policies in controllers, the base-controller helpers.
- `error-handling.md` — `ForbiddenException` for data-dependent authorisation failures.
- `validation.md` — input validation runs before authorisation; the two are independent.
- `../Claude/05-coding-standards.md` § Authentication & Authorization.
