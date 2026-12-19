# Repository Pattern

Repositories are the only code allowed to talk to EF Core. Services consume them through interfaces. This document is the contract for adding or modifying a repository in this solution.

For the architecture-level overview see `../Architecture/repository-layer.md`. For EF query rules see `ef-core.md`. For transactions see `unit-of-work.md`.

---

## Base hierarchy

```
IAttendanceManagementRepository<TEntity>          (generic CRUD contract)
  └── BaseRepository<TEntity>                     (generic CRUD impl, AsNoTracking on reads)
        └── BaseEntityLogRepository<TEntity>      (audit-aware add/update — sets Created/LastModified/CreatorId/LastModifierId)
```

- `BaseRepository<TEntity>` covers: `FindByExpression(Async)`, `AnyBaseAsync`, `FirstOrDefaultBaseAsync`, `SingleOrDefaultBaseAsync`, `RemoveBaseAsync`, `AddAsync`, `UpdateBaseAsync`, `UpdateRangeAsync`, `GetAllAsQueryable`, `BeginTransactionAsync`. It applies `AsNoTracking()` on every read.
- `BaseEntityLogRepository<TEntity>` extends it with `AddWithLogAsync`, `AddRangeWithLogAsync`, `GetByIdWithLogAsync`, `GetAllWithLogAsync`, `UpdateWithLogAsync` — all of which include `Creator` / `LastModifier` and stamp the audit fields.

Inherit `BaseEntityLogRepository<TEntity>` for any entity that derives from `BaseEntityWithLog`. Use `BaseRepository<TEntity>` for entities that sit at the plain `BaseEntity` level (e.g. `AuditLog`).

---

## Per-domain shape

Every domain entity gets a typed interface and a concrete class, both in the same folder:

```
Repositories/LeaveApplication/
├── ILeaveApplicationRepository.cs
└── LeaveApplicationRepository.cs
```

The interface extends `IAttendanceManagementRepository<TEntity>` and adds domain-specific query methods:

```csharp
public interface ILeaveApplicationRepository : IAttendanceManagementRepository<LeaveApplication>
{
    IQueryable<LeaveApplication> GetAllByFilterAsQueryable(ApplicationFilter filter);
    IQueryable<LeaveApplication> GetAllByLeaveStatisticsFilterAsQueryable(LeaveStatisticsFilter filter);
}

public class LeaveApplicationRepository
    : BaseEntityLogRepository<LeaveApplication>, ILeaveApplicationRepository
{ ... }
```

Register in `AttendanceManagementDependencyConfiguration`:

```csharp
services.AddScoped<ILeaveApplicationRepository, LeaveApplicationRepository>();
```

---

## What goes in a repository

- Single-entity queries by id, foreign key, or simple predicate.
- Domain-specific queries: filtered/paginated lists, joins through navigation properties, projections.
- `IQueryable<T>` exposure for caller-side composition (see below).
- Transaction starters (`BeginTransactionAsync`).

## What does **not** go in a repository

- **Business logic of any kind.** Eligibility, balance calculations, status transitions, role checks — all of those belong in the service. If you are tempted to add an `if` that decides "should this happen", stop and put it in the service.
- **Mapping to DTOs.** Repositories return entities. AutoMapper runs in services. See `automapper.md`.
- **Authorization decisions.** Services and controllers handle that.
- **HTTP / claims / `HttpContext` access.** None of those are visible from the repository layer.
- **Inline `try/catch`.** Let exceptions propagate to the global middleware.

---

## Query rules (summary — full rules in `ef-core.md`)

- **`AsNoTracking()` on every read.** Base methods do this; custom queries must do it explicitly.
- **No lazy loading.** Lazy-loading proxies are not enabled. Load nav properties via `.Include()` / `.ThenInclude()`. A missing include returns `null`/empty — silently — so think of it as a correctness bug.
- **Eager projection.** When the caller needs a small slice, prefer `.Select(...)` over `Include`. AutoMapper's `ProjectTo<TDto>` is fine in services that already own the query composition.
- **Filtered includes** (`.Include(u => u.TeamHistories.Where(...))`) are encouraged when only a subset of a collection is relevant.
- **`AsSplitQuery()`** when multiple parallel collection includes would cartesian-explode.
- **`User` global query filter** — the `IsDeleted` filter is on by default. Use `.IgnoreQueryFilters()` only in admin/HR scenarios that must surface deleted users, with a comment explaining why.

---

## Returning `IQueryable<T>`

When the caller needs to compose filters/sorts/paging that depend on request input, expose an `IQueryable<T>` so the SQL is built once at the outermost layer:

```csharp
public IQueryable<LeaveApplication> GetAllAsQueryable() =>
    Context.LeaveApplication
        .Include(t => t.User)
            .ThenInclude(u => u.TeamHistories.Where(th => th.ToDate == null || th.ToDate >= DateTime.Today))
            .ThenInclude(th => th.Team)
        .AsNoTracking();
```

Rules:

- Method is **synchronous**. Async-ifying an `IQueryable` factory is meaningless.
- Naming convention: `GetAllAsQueryable`, `GetAllByFilterAsQueryable`, `GetAllByLeaveStatisticsFilterAsQueryable`.
- Apply `Include`/`AsNoTracking()` inside the repository. The caller composes filters and materialises with `ToListAsync` / `FirstOrDefaultAsync` / `PagedList<T>.ToPagedListAsync(...)`.
- The base class provides a generic `GetAllAsQueryable()` that returns `Context.Set<TEntity>().AsQueryable()`. Override it (with `new`) when the domain repository needs default `Include` chains.

---

## Transactions

`DbContext` is the unit of work. There is no separate `IUnitOfWork` interface, and there should not be one. See `unit-of-work.md` for the full discussion.

For multi-entity writes the service starts a transaction via any of the involved repositories — they share the scoped `DbContext`:

```csharp
await using var tx = await _leaveApplicationRepo.BeginTransactionAsync();
// repo calls
await tx.CommitAsync();
```

For bulk imports use `TransactionScope` with `TransactionScopeAsyncFlowOption.Enabled` so the ambient transaction flows across awaits.

---

## Async naming and synchronous escape hatches

- Every async method ends with `Async`.
- Synchronous methods are limited to:
  - `IQueryable<T>`-returning factories (`GetAllAsQueryable`).
  - Pure helpers that do no I/O.

Do not add a sync wrapper around an async method. Do not call `.Result` or `.GetAwaiter().GetResult()`.

---

## UNIS repositories

`Cefalo.AttendanceSource.Repository` mirrors this structure for the read-only UNIS context. **Do not add write operations there.** UNIS data lands in the main DB via the sync service; nothing else writes to UNIS from this codebase.

---

## Concrete example — adding a new repository

1. Create the folder `Repositories/<Domain>/`.
2. Add the interface:
   ```csharp
   public interface IFooRepository : IAttendanceManagementRepository<Foo>
   {
       Task<Foo> GetWithBarAsync(int id);
   }
   ```
3. Add the class — inherit `BaseEntityLogRepository<Foo>` (or `BaseRepository<Foo>` if `Foo` is not `BaseEntityWithLog`):
   ```csharp
   public class FooRepository : BaseEntityLogRepository<Foo>, IFooRepository
   {
       public FooRepository(IAttendanceManagementDbContext ctx) : base(ctx) { }

       public async Task<Foo> GetByIdAsync(int id) => await GetByIdWithLogAsync(id);
       public async Task<IEnumerable<Foo>> GetAllAsync() => await GetAllWithLogAsync();
       public async Task<Foo> AddAsync(Foo entity) => await AddWithLogAsync(entity);
       public async Task<Foo> UpdateAsync(Foo entity) => await UpdateWithLogAsync(entity);
       public async Task<bool> RemoveAsync(int id) => await RemoveBaseAsync(id);
       public Task<bool> AnyAsync(Expression<Func<Foo, bool>> p) => AnyBaseAsync(p);
       public Task<Foo> FirstOrDefaultAsync(Expression<Func<Foo, bool>> p) => FirstOrDefaultBaseAsync(p);
       public Task<Foo> SingleOrDefaultAsync(Expression<Func<Foo, bool>> p) => SingleOrDefaultBaseAsync(p);

       public async Task<Foo> GetWithBarAsync(int id) =>
           await Context.Foo.Include(f => f.Bar).AsNoTracking().FirstOrDefaultAsync(f => f.Id == id);
   }
   ```
4. Register in `AttendanceManagementDependencyConfiguration`:
   ```csharp
   services.AddScoped<IFooRepository, FooRepository>();
   ```

---

## Anti-patterns

- A repository method that calls another repository — repositories share the `DbContext`, but they should not orchestrate one another. Orchestration is the service's job.
- A repository method whose name encodes a business decision (`ApproveLeaveApplicationAsync`). Repositories execute storage operations, not domain transitions.
- A `try/catch` inside a repository method that swallows the exception and returns `null` or `false`. Throw a typed exception (or, more commonly, just let EF's exception bubble).
- Manual `_context.SaveChangesAsync()` inside a `foreach` — batch writes and save once.

---

## See also

- `../Architecture/repository-layer.md` — architectural framing of this layer.
- `ef-core.md` — query rules including the explicit-eager-loading convention.
- `unit-of-work.md` — why there is no `IUnitOfWork` and how transactions are handled.
- `automapper.md` — repositories return entities; mapping happens in services.
