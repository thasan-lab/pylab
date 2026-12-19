# AutoMapper Standards

AutoMapper is the only object-to-object mapper in the solution. It runs in the **service layer** — controllers and repositories never invoke `IMapper`.

---

## Where mappings live

- A single AutoMapper `Profile` class: `Cefalo.AttendanceManagement.Services/Mapping/MappingProfile.cs`.
- Inside that class, mappings are organised by domain in private `Create<Domain>Maps()` methods called from the constructor:

```csharp
public MappingProfile()
{
    CreateUserMaps();
    CreateLeaveApplicationMaps();
    CreateLeaveBalanceMaps();
    // ...
}

private void CreateLeaveApplicationMaps()
{
    CreateMap<LeaveApplicationDto, LeaveApplication>();
    CreateMap<LeaveApplication, LeaveApplicationDetailDto>()
        .ForMember(d => d.UserName, o => o.MapFrom(s => s.User.Name));
}
```

- Add new mappings **inside an existing `Create<Domain>Maps()` method** if one exists for the domain, or add a new `Create<NewDomain>Maps()` method and wire it from the constructor in alphabetical-ish order (matching the surrounding style).
- Do not create per-domain `Profile` subclasses. Keeping all mappings in one file avoids scattering related shape decisions.

---

## How `IMapper` is consumed

- Services inherit `BaseService`, which exposes the injected `IMapper` as a property:
  ```csharp
  public class LeaveApplicationService : BaseService, ILeaveApplicationService
  {
      public LeaveApplicationService(IMapper mapper, ...) : base(mapper) { ... }

      private LeaveApplication ToEntity(LeaveApplicationDto dto) =>
          Mapper.Map<LeaveApplication>(dto);
  }
  ```
- Do **not** inject `IMapper` directly into a service — go through `BaseService`. New services must inherit `BaseService` even if they only do mapping (it is fine to inherit and not use it elsewhere; that is the convention).
- Controllers do not use `IMapper`. The service returns the DTO already mapped.
- Repositories do not use `IMapper`. They return entities. (See `repository-pattern.md`.)

---

## Mapping rules

- **Direction is explicit.** Use `CreateMap<Source, Destination>()`. Add `.ReverseMap()` only when both directions are actually needed and shape symmetry holds — most insert/update DTOs need both directions; most read DTOs do not.
- **Null mappings:** AutoMapper's default null behaviour is sufficient. Do not configure `NullSubstitute` globally — handle the null in the service if it matters.
- **Ignore unmapped destination members** that are intentionally not populated by the map. Use `.ForMember(d => d.X, o => o.Ignore())` so the configuration assertion passes (see § Validation below).
- **Computed members** belong on the DTO as expression-bodied properties (`LeaveStatusDisplayName => Status.GetDisplayName()`). Don't compute them in `MapFrom` unless the value depends on a nav property only available during map.
- **Conditional mapping** (`.Condition(...)`) is preferred over post-map `if` blocks in the service when the rule is purely shape-based.

---

## Projecting through EF Core

`Mapper.Map<List<TDto>>(entityList)` materialises every entity, including unused fields and unrequested navigations. For list endpoints that come straight out of a repository `IQueryable<T>`, prefer **`ProjectTo<TDto>(...)`** so the SQL only selects the columns the DTO needs:

```csharp
var query = _leaveApplicationRepo.GetAllAsQueryable().Where(x => x.UserId == userId);
var page = await PagedList<LeaveApplicationDetailDto>.ToPagedListAsync(
    query.ProjectTo<LeaveApplicationDetailDto>(Mapper.ConfigurationProvider),
    filter.PageNumber, filter.PageSize);
```

Notes on `ProjectTo`:
- It only works on `IQueryable<T>`. After `.ToListAsync()` you must use `Mapper.Map<...>`.
- It does not run custom `IValueResolver` instances or any code that depends on a runtime context — keep maps used through `ProjectTo` purely shape-based.
- It composes with `Include`/`Where`/`OrderBy` written before it. EF turns the projection into the `SELECT` list.

If the DTO has computed display-name fields (very common in this codebase), keep them as expression-bodied properties on the DTO so they evaluate after materialisation, not inside SQL.

---

## What not to map

- **Domain entities to domain entities.** If you find yourself mapping `LeaveApplication` → `LeaveApplication`, you are working around something — fix the underlying issue.
- **DTOs to DTOs.** Compose the right DTO directly; AutoMapper is for crossing the entity/DTO boundary.
- **Manual loops** to map element-by-element. Use `Mapper.Map<List<TDest>>(list)` or `ProjectTo`.

---

## Validation

- AutoMapper configuration is asserted at startup (the convention is `AssertConfigurationIsValid` during integration test bootstrap when the test project lands — see `testing.md`). Until tests exist, keep maps clean by:
  - Mapping every DTO destination property explicitly or letting name-matching handle it.
  - `.Ignore()`-ing intentional gaps so they are visible in code review.
- A startup-time `AssertConfigurationIsValid()` check is **not** wired today; add it only if/when tests guard against false positives. Until then, verify maps by exercising the endpoint.

---

## DI registration

AutoMapper is wired by the standard extension method during startup — services are registered as `Scoped`:

```csharp
services.AddAutoMapper(typeof(MappingProfile).Assembly);
```

Keep it in the existing call inside `AttendanceManagementDependencyConfiguration` — no per-feature registrations.

---

## Common patterns to copy

| Need | Pattern |
|---|---|
| Read DTO with a flattened nav-property field | `.ForMember(d => d.UserName, o => o.MapFrom(s => s.User.Name))` |
| Insert + update from one DTO | `CreateMap<UpsertDto, Entity>();` (no reverse — service builds the read DTO from the saved entity) |
| Round-trip insert DTO with display-name properties | `CreateMap<EntityDto, Entity>().ReverseMap();` — display-name is a DTO property, not a mapped one |
| Enum stored as int, read as string | Expression-bodied DTO property using `enumValue.GetDisplayName()` (from `Common.Enum.EnumExtensions`) |
| Custom serialization (e.g. comma-separated `OfficeWeekDays`) | `MapFrom` with helpers from `Common.Utility` (`DayOfWeekListToString` / `StringToDayOfWeekList`) |

---

## See also

- `../Claude/05-coding-standards.md` — DTO and mapping conventions.
- `repository-pattern.md` — repositories return entities only.
- `validation.md` — DTO validation runs before mapping; the service receives well-formed input.
