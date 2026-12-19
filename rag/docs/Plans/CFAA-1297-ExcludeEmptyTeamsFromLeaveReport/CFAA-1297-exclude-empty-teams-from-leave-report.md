# CFAA-1297 — AI-Web [BE]: Exclude Teams with No Members from Leave Report

## Metadata
- **Ticket**: [CFAA-1297](https://cefalo.atlassian.net/browse/CFAA-1297)
- **Type**: Task
- **Priority**: Not specified
- **Date Planned**: 2026-06-03
- **Planned By**: nandan.bhowmick@cefalo.com

---

## Business Context

When HR or admins open the Leave Report generation UI it fetches the list of teams from `GET /api/Teams/Active`. This endpoint currently returns every team where `IsActive = true`, including teams that have no current members (i.e. all `TeamHistory` records for that team either have a non-null `ToDate` that is in the past, or there are no `TeamHistory` rows at all).

Selecting such an empty team and generating a report produces a valid but completely blank output — wasted effort for the report generator and confusing for the user. The desired fix is to allow callers to opt in to excluding those empty teams by passing a query parameter `excludeEmptyTeams=true`.

**Why a query parameter instead of changing the default?**
The endpoint is consumed in at least two distinct contexts: the Leave Report UI (which wants empty-team filtering) and other places in the application (e.g. `AreAllTeamIdsValid` calls `GetActiveTeamsAsync()` internally, and other frontend flows may call the endpoint without the param). Making the filtering behaviour opt-in via a query parameter means existing callers that omit the parameter continue to receive the current unfiltered list of active teams, while the Leave Report UI explicitly passes `excludeEmptyTeams=true` to get the filtered list.

**What counts as an "empty" team?**
A team is considered non-empty when it has at least one `TeamHistory` record satisfying `th.User.IsActive && (th.ToDate == null || th.ToDate >= DateTime.Today)`. This definition is identical to the predicate already used in `GetActiveTeamMembersByTeamIdsAsync` and `GetTeamsWithMembersAsQueryable`.

**What has already been done on the branch?**
- `GetActiveTeamsWithMembersAsync()` has been added to `ITeamRepository` and implemented in `TeamRepository`.
- `GetActiveTeamsAsync()` in `TeamService` has been updated to call the new repository method unconditionally.

The remaining work is to thread the `excludeEmptyTeams` opt-in through the controller, service interface, and service implementation so the filtering is conditional rather than unconditional.

---

## Acceptance Criteria

1. `GET /api/Teams/Active` with no query parameters (or `excludeEmptyTeams=false`) returns the current behaviour: all teams where `IsActive = true`, regardless of membership — existing callers are unaffected.
2. `GET /api/Teams/Active?excludeEmptyTeams=true` returns only teams where `IsActive = true` AND at least one `TeamHistory` record satisfies `th.User.IsActive && (th.ToDate == null || th.ToDate >= DateTime.Today)`.
3. Teams with `IsActive = true` but zero qualifying `TeamHistory` rows are excluded only when `excludeEmptyTeams=true` is passed.
4. The existing `includeEM` query parameter continues to work correctly in combination with `excludeEmptyTeams` — both filters compose.
5. `AreAllTeamIdsValid` and any other internal caller of `GetActiveTeamsAsync()` are unaffected (they call without `excludeEmptyTeams`, so they receive the unfiltered result).
6. The response shape (`TeamDto`) is unchanged — no new fields, no removed fields.
7. `dotnet build` passes with no errors or new warnings.

---

## Scope & Boundaries

### In Scope
- Add `bool excludeEmptyTeams = false` parameter to `ITeamService.GetActiveTeamsAsync`.
- Update `TeamService.GetActiveTeamsAsync` to branch on the new parameter: when `true`, call the existing `GetActiveTeamsWithMembersAsync()` repository method; when `false` (default), call `GetAllAsync()` (the original path).
- Add `[FromQuery] bool excludeEmptyTeams = false` to `TeamsController.GetActiveTeamsAsync` and pass it through to the service call.
- `ITeamRepository.GetActiveTeamsWithMembersAsync()` and `TeamRepository.GetActiveTeamsWithMembersAsync()` are already implemented — no further changes needed there.

### Out of Scope
- Changes to `GetAllTeamsAsync`, `GetAllAsync`, or any other service/repository method.
- Pagination or other query-parameter changes on the endpoint.
- Any frontend changes.
- Removing or deprecating the existing `includeEM` filter.

### Assumptions
- The global `IsDeleted` query filter on `User` is already active and will automatically exclude soft-deleted users when navigating through `TeamHistory.User`, so no explicit `!th.User.IsDeleted` guard is needed.
- "Active member" means exactly `th.User.IsActive && (th.ToDate == null || th.ToDate >= DateTime.Today)` — consistent with the rest of the codebase.
- `AreAllTeamIdsValid` should continue to validate against all active teams, not just those with members. Keeping the default as `false` preserves this validation correctness.
- The `GetActiveTeamsWithMembersAsync()` repository method already on the branch is correct and does not need changes — it is used only when `excludeEmptyTeams=true`.

---

## Architecture & Design Decisions

**Why thread the parameter down to the service rather than filtering in the controller?**
Filtering in the controller would mean placing business logic in the HTTP layer — a forbidden pattern (`Docs/Core/09-forbidden-actions.md`, `Docs/Core/04-architecture-rules.md`). The controller must remain a thin orchestrator. The conditional branch (which data source to call) is a service-layer concern.

**Why not add a second service method?**
A second method would require a new entry on `ITeamService`, a second controller action, and potentially a second route — all for what is semantically the same endpoint with an opt-in filter. The query-parameter approach is the established pattern in this codebase (see `includeEM` on the same endpoint) and keeps the API surface stable.

**Why does the `false` path call `GetAllAsync()` rather than a dedicated "active teams only" repository method?**
`GetAllAsync()` is the original code path. The service already applies `Where(t => t.IsActive)` on its result. Keeping that path unchanged means existing callers that omit `excludeEmptyTeams` observe zero behavioral difference.

**Type note — why `IEnumerable<T>` is the declared type in the service:**
Both `GetAllAsync()` (returns `IEnumerable<Team>`) and `GetActiveTeamsWithMembersAsync()` (returns `List<Team>`) are assigned to a local `IEnumerable<DomainModel.Team>` variable. The EM filter and `OrderBy` produce a new LINQ query over the already-materialized in-memory collection — no additional database round-trips occur. A single `.ToList()` at the `OrderBy` step materializes the final ordered sequence for `Mapper.Map<List<TeamDto>>`. No intermediate `.ToList()` calls are needed because the collections are already in memory.

**Impact on `AreAllTeamIdsValid`:**
This method calls `GetActiveTeamsAsync()` with no arguments — it uses the `false` default and hits the original code path. No behavioral change.

**Layer touches:** Service interface, service implementation, and controller action. Repository is already done. DI registrations and `TeamDto` mapping are untouched.

---

## Impacted Areas

| Layer | Project | File(s) | Change Type |
|---|---|---|---|
| Service — Interface | `Cefalo.AttendanceManagement.Services` | `Team/ITeamService.cs` | Modify — add `bool excludeEmptyTeams = false` parameter |
| Service — Implementation | `Cefalo.AttendanceManagement.Services` | `Team/TeamService.cs` | Modify — conditional branch on `excludeEmptyTeams` |
| API — Controller | `Cefalo.AttendanceManagement.Api` | `Controllers/TeamsController.cs` | Modify — add `[FromQuery] bool excludeEmptyTeams = false`, pass to service |

Already done (no further changes needed):

| Repository — Interface | `Cefalo.AttendanceManagement.Repositories` | `Team/ITeamRepository.cs` | Done — `GetActiveTeamsWithMembersAsync()` signature already present |
| Repository — Implementation | `Cefalo.AttendanceManagement.Repositories` | `Team/TeamRepository.cs` | Done — implementation already present |

No changes to:
- `AttendanceManagementDependencyConfiguration.cs` — DI registrations are unchanged
- Any DTO, mapping profile, or migration

---

## Implementation Steps

### Step 1 — Revert `GetActiveTeamsAsync` in `TeamService` and add the `excludeEmptyTeams` branch

**File:** `Cefalo.AttendanceManagement.Services/Team/TeamService.cs`

The current branch implementation unconditionally calls `GetActiveTeamsWithMembersAsync()`. Replace the method body so the new repository method is only called when `excludeEmptyTeams = true`, and the original `GetAllAsync()` path is restored as the default.

```csharp
// CURRENT on branch (always excludes empty teams — must be changed)
public async Task<IEnumerable<TeamDto>> GetActiveTeamsAsync(int? filterByEmId = null)
{
    var teams = await teamRepository.GetActiveTeamsWithMembersAsync();

    if (filterByEmId.HasValue)
    {
        teams = teams.Where(t => t.Client?.EngineeringManagerId == filterByEmId.Value).ToList();
    }

    teams = teams.OrderBy(t => t.Name).ToList();

    var teamDtos = Mapper.Map<List<TeamDto>>(teams);

    return teamDtos;
}
```

Replace with:

```csharp
// NEW — opt-in filtering; default path is unchanged
public async Task<IEnumerable<TeamDto>> GetActiveTeamsAsync(int? filterByEmId = null, bool excludeEmptyTeams = false)
{
    IEnumerable<DomainModel.Team> teams;

    if (excludeEmptyTeams)
    {
        teams = await teamRepository.GetActiveTeamsWithMembersAsync();
    }
    else
    {
        var allTeams = await teamRepository.GetAllAsync();
        teams = allTeams.Where(t => t.IsActive);
    }

    if (filterByEmId.HasValue)
    {
        teams = teams.Where(t => t.Client?.EngineeringManagerId == filterByEmId.Value);
    }

    var teamDtos = Mapper.Map<List<TeamDto>>(teams.OrderBy(t => t.Name).ToList());

    return teamDtos;
}
```

**Why only one `.ToList()` at the end:**
- Both branches (`GetActiveTeamsWithMembersAsync()` returning `List<Team>`, and `GetAllAsync()` returning `IEnumerable<Team>`) produce already-materialized, in-memory collections. All subsequent LINQ calls (`.Where(...)`, `.OrderBy(...)`) execute in memory — no additional database round-trips and no deferred execution concerns. The single `.ToList()` at the `OrderBy` step creates the concrete `List<T>` that `Mapper.Map<List<TeamDto>>` requires.

**Design notes:**
- The `else` branch is identical to the original implementation in behavior — `GetAllAsync()` + `Where(t => t.IsActive)`.
- `AreAllTeamIdsValid()` calls `GetActiveTeamsAsync()` with no arguments — it hits the `else` branch and is fully unaffected.
- The EM filter and the ordering are applied the same way in both paths, so there is no duplication.

**Coding standards:**
- Services work with materialized lists; no `IQueryable` escapes the repository layer (`feedback_iqueryable_layer.md`).
- No business logic in repositories (`Docs/Core/04-architecture-rules.md` § Layer responsibilities).

**Acceptance test:** `dotnet build` passes. `AreAllTeamIdsValid` call site is untouched and its behavior is unchanged.

---

### Step 2 — Add `bool excludeEmptyTeams = false` to `ITeamService.GetActiveTeamsAsync`

**File:** `Cefalo.AttendanceManagement.Services/Team/ITeamService.cs`

Update the interface signature from:

```csharp
Task<IEnumerable<TeamDto>> GetActiveTeamsAsync(int? filterByEmId = null);
```

To:

```csharp
Task<IEnumerable<TeamDto>> GetActiveTeamsAsync(int? filterByEmId = null, bool excludeEmptyTeams = false);
```

**Design notes:**
- Using a default value of `false` means all existing call sites (controller, `AreAllTeamIdsValid`, any other consumer of `ITeamService`) compile and behave identically without modification.

**Acceptance test:** `dotnet build` passes. No other file requires a change because of the default value.

---

### Step 3 — Thread `excludeEmptyTeams` through `TeamsController.GetActiveTeamsAsync`

**File:** `Api/Cefalo.AttendanceManagement.Api/Controllers/TeamsController.cs`

Update the controller action from:

```csharp
[HttpGet]
[Route("Active")]
public async Task<ActionResult<IEnumerable<TeamDto>>> GetActiveTeamsAsync([FromQuery] bool includeEM = false)
{
    var filterByEmId = includeEM ? GetCurrentUserId() : (int?)null;
    var teams = await _teamService.GetActiveTeamsAsync(filterByEmId);
    return Ok(teams);
}
```

To:

```csharp
[HttpGet]
[Route("Active")]
public async Task<ActionResult<IEnumerable<TeamDto>>> GetActiveTeamsAsync(
    [FromQuery] bool includeEM = false,
    [FromQuery] bool excludeEmptyTeams = false)
{
    var filterByEmId = includeEM ? GetCurrentUserId() : (int?)null;
    var teams = await _teamService.GetActiveTeamsAsync(filterByEmId, excludeEmptyTeams);
    return Ok(teams);
}
```

**Design notes:**
- `[FromQuery]` with a default value of `false` means existing callers that do not pass the parameter receive exactly the same result as before.
- Both `includeEM` and `excludeEmptyTeams` are independent boolean flags and compose correctly.
- No try/catch, no business logic — the controller stays thin.

**Coding standards:**
- No business logic in the controller (`Docs/Core/09-forbidden-actions.md`).
- No `[ProducesResponseType]` per action — the API convention handles documented status codes (`Docs/Standards/api-design.md` § Verbs and naming).
- `[Authorize]` remains at the class level — no change needed.

**Acceptance test (manual — Swagger or Postman against dev DB):**
1. `GET /api/Teams/Active` — returns all `IsActive = true` teams including those with no members. Identical to pre-branch behaviour.
2. `GET /api/Teams/Active?excludeEmptyTeams=true` — excludes teams with no current active members.
3. `GET /api/Teams/Active?includeEM=true&excludeEmptyTeams=true` — both filters compose: only teams matching the logged-in EM's client AND having at least one active member.
4. `GET /api/Teams/Active?includeEM=true` — original EM filter only, no membership filter.

---

### Commit Checkpoints

Steps 1–3 are tightly coupled (the interface change, implementation, and controller must move together to avoid a compilation break) and are small enough to ship in a single commit.

> **Commit checkpoint — Phase 1 (Service + Controller wiring)**
> `git commit -m "fix(team): make empty-team exclusion opt-in via excludeEmptyTeams query param"`
> Verify: `dotnet build` passes before committing.

---

## Database / Migration Plan

NONE — this change adds no new columns, tables, or constraints. The repository method `GetActiveTeamsWithMembersAsync()` already on the branch introduces no schema changes.

---

## API Contract

### Endpoint

| Method | Route | Auth Policy | Response DTO |
|---|---|---|---|
| GET | `/api/Teams/Active` | `[Authorize]` (default — any authenticated user) | `IEnumerable<TeamDto>` |

### Query Parameters

| Parameter | Type | Default | Behaviour |
|---|---|---|---|
| `includeEM` | `bool` | `false` | When `true`, filters results to teams whose `Client.EngineeringManagerId` matches the currently authenticated user's ID. Unchanged from existing behaviour. |
| `excludeEmptyTeams` | `bool` | `false` | When `true`, excludes teams that have no `TeamHistory` record satisfying `th.User.IsActive && (th.ToDate == null || th.ToDate >= DateTime.Today)`. New behaviour. |

### Response Shape (unchanged)

```json
[
  {
    "id": "int",
    "name": "string",
    "teamEmail": "string",
    "clientEmail": "string",
    "isActive": "bool",
    "isRemoteWorkDisabled": "bool",
    "clientId": "int | null",
    "client": "ClientDto | null",
    "officeWeekDays": "string",
    "started": "datetime",
    "creatorId": "int | null",
    "creator": "UserDto | null",
    "lastModifierId": "int | null",
    "lastModifier": "UserDto | null",
    "created": "datetime | null",
    "lastModified": "datetime | null"
  }
]
```

---

## Validation Rules

NONE — no new or modified DTOs. `excludeEmptyTeams` is a `bool` query parameter bound directly from the URL by model binding. No FluentValidation changes required.

---

## Authorization

No change. The endpoint retains `[Authorize]` at the controller class level (any authenticated user). No policy escalation is required. The new query parameter does not represent a privilege boundary.

---

## Error Handling

No new error scenarios introduced. Both code paths return an empty list when no qualifying teams exist — not an exception. This is consistent with the existing behaviour.

---

## Testing Plan

No test project currently exists in this repository. When the first test project is introduced the following tests should be added.

### Service layer — `TeamServiceTests.cs`
Location: `Cefalo.AttendanceManagement.Services.Tests/Team/TeamServiceTests.cs`

| Test name | Scenario | Assert |
|---|---|---|
| `GetActiveTeamsAsync_WhenExcludeEmptyTeamsFalse_CallsGetAllAsync` | `excludeEmptyTeams = false` (default) | `teamRepository.GetAllAsync()` is called; `GetActiveTeamsWithMembersAsync()` is NOT called |
| `GetActiveTeamsAsync_WhenExcludeEmptyTeamsTrue_CallsGetActiveTeamsWithMembersAsync` | `excludeEmptyTeams = true` | `teamRepository.GetActiveTeamsWithMembersAsync()` is called; `GetAllAsync()` is NOT called |
| `GetActiveTeamsAsync_DefaultPath_ReturnsOnlyActiveTeams` | `excludeEmptyTeams = false`; repo returns 2 active + 1 inactive team | Service returns only the 2 active `TeamDto`s |
| `GetActiveTeamsAsync_ExcludeEmptyPath_ReturnsTeamsWithMembers` | `excludeEmptyTeams = true`; repo returns 2 teams | Service returns 2 `TeamDto`s |
| `GetActiveTeamsAsync_WithFilterByEmId_FiltersOnTopOfMembershipCheck` | `excludeEmptyTeams = true`, `filterByEmId` set; repo returns 3 teams, 1 matching EM | Service returns 1 `TeamDto` |
| `AreAllTeamIdsValid_InternallyCallsDefaultPath_UnaffectedByNewParam` | Calls `AreAllTeamIdsValid` — internally calls `GetActiveTeamsAsync()` with no args | `GetAllAsync()` is called (not the membership-filtered method) |

Mocking strategy:
- Mock `ITeamRepository`. Set up both `GetAllAsync()` and `GetActiveTeamsWithMembersAsync()` to return controlled test data.
- Use a real `IMapper` wired with `MappingProfile` (per `Docs/Standards/testing.md` — do not mock `IMapper`).
- Mock `IOfficeDaysHistoryRepository`, `ITeamHistoryService`, `ISettingsService` as no-op stubs.

### Repository layer — `TeamRepositoryTests.cs`
Location: `Cefalo.AttendanceManagement.Repositories.Tests/Team/TeamRepositoryTests.cs`

`GetActiveTeamsWithMembersAsync` qualifies for a repository test because it contains a non-trivial filtered include and an `Any(...)` predicate. Run against a real EF Core in-memory or SQLite test context.

| Test name | Scenario | Assert |
|---|---|---|
| `GetActiveTeamsWithMembersAsync_WhenTeamHasActiveCurrentMember_IncludesTeam` | 1 active team + 1 TeamHistory (ToDate = null, User.IsActive = true) | Result contains 1 team |
| `GetActiveTeamsWithMembersAsync_WhenTeamHasOnlyExpiredMembers_ExcludesTeam` | 1 active team + 1 TeamHistory (ToDate < today) | Result is empty |
| `GetActiveTeamsWithMembersAsync_WhenTeamHasInactiveUser_ExcludesTeam` | 1 active team + 1 TeamHistory (ToDate = null, User.IsActive = false) | Result is empty |
| `GetActiveTeamsWithMembersAsync_WhenTeamIsInactive_ExcludesTeam` | 1 team with IsActive = false + 1 active TeamHistory | Result is empty |
| `GetActiveTeamsWithMembersAsync_WhenTeamHasMixedHistories_IncludesTeam` | 1 team + 1 expired history + 1 current active history | Result contains 1 team |

---

## Definition of Done Checklist

- [ ] `dotnet build` passes with no errors or new warnings
- [ ] All new async methods use the `Async` suffix (no new async methods — existing `GetActiveTeamsAsync` retains suffix)
- [ ] All new private fields use `_camelCase` (no new fields introduced)
- [ ] No domain entities returned from controllers — DTOs only (unchanged)
- [ ] No business logic in repositories (the membership-presence predicate lives in the repository's WHERE clause, not in a domain rule)
- [ ] New AutoMapper mappings added to `MappingProfile` (none required)
- [ ] New services/repositories registered in `AttendanceManagementDependencyConfiguration` (no new registrations needed)
- [ ] All new endpoints have appropriate `[Authorize]` attributes (no new endpoints — existing `[Authorize]` at class level unchanged)
- [ ] Migration is reversible with a correct `Down()` method (not applicable — no schema change)
- [ ] Tests written and passing (no test project exists yet; test cases specified above for when one is created)
- [ ] Branch is up to date with `Dev`
- [ ] `GET /api/Teams/Active` (no params) verified against dev DB to return same result as before the branch
- [ ] `GET /api/Teams/Active?excludeEmptyTeams=true` verified to exclude teams with no current active members

---

## Open Questions

1. **`AreAllTeamIdsValid` behavior:** This method validates submitted team IDs against the active-teams list. With `excludeEmptyTeams = false` as the default it continues to validate against all active teams (including empty ones). If a team is active but has no members a user could still submit its ID and it would pass validation — though the generated report would be blank. Confirm with PO: should `AreAllTeamIdsValid` also reject empty-team IDs (i.e. call with `excludeEmptyTeams = true`)? If yes, the call site in `TeamService.AreAllTeamIdsValid` must be updated.

2. **Frontend call site:** The Leave Report UI currently calls `GET /api/Teams/Active` without any new parameter. To realise the benefit of this ticket the frontend must be updated to pass `?excludeEmptyTeams=true` when populating the team picker for Leave Report generation. Confirm this is tracked in a companion frontend ticket or that it is in scope for the same PR.
