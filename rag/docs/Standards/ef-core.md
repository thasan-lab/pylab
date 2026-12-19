# EF Core Standards

Rules for writing Entity Framework Core code. EF is only allowed inside the `Repositories` projects and the `DB` projects (context + configurations + migrations). Services, controllers, and DTOs **never** touch a `DbSet<T>` directly.

For the broader DB rules see `../Claude/06-database-rules.md`. For repository structure see `repository-pattern.md`.

---

## Contexts

| Context | Project | Mode |
|---|---|---|
| `AttendanceManagementContext` | `Cefalo.AttendanceManagement.DB` | Read/write — main HR Portal schema |
| `Cefalo.AttendanceSource` (UNIS) | `Cefalo.AttendanceSource.DB` | **Read-only** — legacy mirror |

- Services depend on the abstraction `IAttendanceManagementDbContext` via repositories. Do not inject `AttendanceManagementContext` directly outside the repository layer.
- A single transaction cannot span both contexts. Don't try.
- Never add write operations to the UNIS context. Sync runs in `AttendanceSyncService`.

---

## Tracking — `AsNoTracking` is the default for reads

The base repository methods (`GetByIdAsync`, `GetAllAsync`, `FirstOrDefaultAsync`, `SingleOrDefaultAsync`, `FindByExpressionAsync`, `AnyAsync`) all call `AsNoTracking()` on the read path. Match that in every custom query.

```csharp
// good
var apps = await Context.LeaveApplication
    .Include(t => t.User)
    .AsNoTracking()
    .Where(predicate)
    .ToListAsync();

// bad — tracker will hold every entity for the lifetime of the request
var apps = await Context.LeaveApplication.Where(predicate).ToListAsync();
```

The only time tracking is appropriate is when you **read an entity in order to mutate and save it in the same scope** (the typical `UpdateAsync` flow already does this in `BaseRepository.UpdateBaseAsync`). In that case the entity must not have come through `AsNoTracking()` — otherwise EF cannot apply the change.

---

## Loading navigation properties — eager only, never lazy

This codebase **does not enable lazy-loading proxies**. `services.AddDbContext<>` is configured without `.UseLazyLoadingProxies()`, and the `Microsoft.EntityFrameworkCore.Proxies` package is not installed. Even though navigation properties on every entity are declared `virtual` (so the codebase *could* opt in later), in practice:

- Accessing a navigation property that was not `Include`d returns `null` for references and an empty collection for `ICollection<T>` — there is no transparent round-trip to the database.
- Treat a missing-include bug as a correctness bug, not a performance bug. The `null` will surface as a `NullReferenceException` or, worse, as silently empty data in a DTO.

### Rules
1. **Always load navigation properties explicitly** with `.Include()` / `.ThenInclude()` at the point you compose the query.
2. **Never call `Context.Entry(entity).Reference(...).LoadAsync()` or `.Collection(...).LoadAsync()`** — that pattern is not used anywhere in this codebase and only exists to compensate for missing `Include`s. Fix the query instead.
3. **Project early.** When the caller only needs three fields, prefer `.Select(x => new SomeDto { ... })` over `Include` + map. AutoMapper's `ProjectTo<TDto>(...)` is also acceptable in services that own the query composition.
4. **Filter inside `Include`** when you only want a subset of a related collection — EF supports filtered includes since EF Core 5:
   ```csharp
   .Include(u => u.TeamHistories.Where(th => th.ToDate == null || th.ToDate >= DateTime.Today))
       .ThenInclude(th => th.Team)
   ```
   This pattern is already used in `LeaveApplicationRepository` for current-team resolution.
5. **`AsSplitQuery()` for cartesian-explosion shapes.** Multiple parallel `Include`s with collection navigations (e.g., a user with both `LeaveApplications` and `RemoteWorkApplications`) blow up into a Cartesian product. Add `.AsSplitQuery()` before `.AsNoTracking()` for those reads. Use the EF warning log in dev to spot the explosions; do not blanket-apply split queries.
6. **Don't `Include` if you immediately project away the navigation.** It just wastes the join.

### When you see lazy-loading code
If you find code that *relies* on virtual navigation properties resolving on access, that is a bug — even if the call site happens to work because the entity is still tracked from a prior fetch. Fix it by adding the explicit `Include`.

---

## Query filters

- The `User` entity has a global query filter: `modelBuilder.Entity<User>().HasQueryFilter(u => !u.IsDeleted)`.
- Every query against `User` (and any join through `User`) honours this filter.
- To explicitly surface deleted users (admin/HR scenarios), call `.IgnoreQueryFilters()` and add a one-line comment explaining why. Do not bypass the filter as a workaround for a join-cardinality issue.
- All other entities are hard-deleted — no global filter, no `IsDeleted` flag.

---

## `IQueryable<T>` from repositories

Repositories may expose `IQueryable<T>` for caller-side composition. Rules:

- The method is **synchronous**. Naming convention: `GetAllAsQueryable` or `Get<Domain>AsQueryable`.
- Apply `Include` chains and `AsNoTracking()` inside the repository — the caller composes filters, sorts, and paging on top.
- The caller materialises with `ToListAsync()` / `FirstOrDefaultAsync()` / `PagedList<T>.ToPagedListAsync(...)`.
- See `repository-pattern.md` for the full pattern.

```csharp
// repository
public IQueryable<LeaveApplication> GetAllAsQueryable() =>
    Context.LeaveApplication
        .Include(t => t.User)
            .ThenInclude(u => u.TeamHistories.Where(th => th.ToDate == null || th.ToDate >= DateTime.Today))
            .ThenInclude(th => th.Team)
        .AsNoTracking();

// service
var page = await PagedList<LeaveApplication>.ToPagedListAsync(
    _leaveApplicationRepo.GetAllAsQueryable().Where(x => x.Status == LeaveStatus.Requested),
    filter.PageNumber,
    filter.PageSize);
```

---

## Mapping configuration — `IEntityTypeConfiguration<T>`

- Every entity has a sibling `*Configuration` class in `Cefalo.AttendanceManagement.DB/Configurations/`.
- Use Fluent API for: foreign keys, indexes, table names, column types, check constraints, cascade behaviour, query filters.
- Use data annotations (`[Required]`, `[MaxLength(N)]`) on the entity itself only for simple property-level constraints.
- One configuration class per entity. Filename: `<Entity>Configuration.cs`. Apply each one explicitly inside `OnModelCreating` — no `ApplyConfigurationsFromAssembly` here, registrations are explicit on purpose so a missing config fails loudly.
- Inherit `BaseEntityWithLogConfiguration<T>` for entities that derive from `BaseEntityWithLog` so the audit-relationship configuration is shared.

### Cascade defaults
- Default delete behaviour for FKs is **`Restrict`** (see `LeaveApplicationConfiguration`). Do not change to `Cascade` without documenting why in a code comment — accidental cascade deletes have bitten this project before.

---

## Migrations

Migration generation command, naming rules, naming examples, reversibility requirements, and auto-apply-on-startup behaviour → `../Claude/06-database-rules.md`.

---

## Saving and the audit pipeline

- `AttendanceManagementContext.SaveChangesAsync` overrides `SaveChanges`/`SaveChangesAsync` to capture an `AuditLog` row for every changed entity that implements `IAuditable`.
- Implement `IAuditable` on entities that should be audit-logged (`User`, `LeaveApplication`, `RemoteWorkApplication`, etc.). The override does the rest.
- Audit relies on `CurrentLoggedInUser.UserId` (a static set by middleware). Do not add new consumers of that static state — see `../Claude/05-coding-standards.md` § Known Issues.

---

## Performance touchpoints

- Pagination: always use `PagedList<T>.ToPagedListAsync(IQueryable, ...)`. Never return unbounded lists.
- Indexes belong in the entity's configuration class, not as `[Index]` on the entity. High-cardinality columns (e.g. `User.Email`) are uniquely indexed in `AttendanceManagementContext.OnModelCreating`.
- For batch writes (UNIS sync, leave carry-forward, bulk import) use `AddRangeAsync` and a single `SaveChangesAsync`, optionally inside a `TransactionScope` — see `unit-of-work.md`.
- Do not `SaveChangesAsync` inside a `foreach` loop. Build the change set, save once.

---

## Forbidden patterns

- `.UseLazyLoadingProxies()` and the `Microsoft.EntityFrameworkCore.Proxies` package — do not introduce them.
- `.Single(...)` / `.First(...)` without an Async suffix on a DbSet (synchronous EF call).
- `Context.Database.ExecuteSqlRaw(...)` for schema changes — use a migration.
- `Find` / `FindAsync` on a tracked context when the entity will be returned to the API layer (it skips `AsNoTracking`).

---

## See also

- `repository-pattern.md` — repository base classes and the `IQueryable` exposure pattern.
- `unit-of-work.md` — transactions on top of a `DbContext`.
- `../Claude/06-database-rules.md` — the canonical DB / migration rules.
- `../Claude/10-performance-guidelines.md` — pagination and query-performance guardrails.
