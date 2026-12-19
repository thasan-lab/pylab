# Repository Layer

Repositories (`Cefalo.AttendanceManagement.Repositories`, `Cefalo.AttendanceSource.Repository`) are the only code allowed to talk to EF Core. Services consume them through interfaces.

## Base hierarchy

```
IAttendanceManagementRepository<TEntity>          (generic CRUD contract)
  └── BaseRepository<TEntity>                     (generic CRUD impl)
        └── BaseEntityLogRepository<TEntity>      (audit-aware add/update)
```

- `BaseRepository<TEntity>` provides generic CRUD, `BeginTransactionAsync`, and applies `AsNoTracking()` on read paths by default.
- `BaseEntityLogRepository<TEntity>` extends it with helpers that set `Created` / `LastModified` / `CreatorId` / `LastModifierId` correctly when adding or updating entities derived from `BaseEntityWithLog`.

## Per-domain repositories

Each domain entity gets a typed interface and implementation:

```
ILeaveApplicationRepository : IAttendanceManagementRepository<LeaveApplication>
{
    // domain-specific query methods
    IQueryable<LeaveApplication> GetAllAsQueryable();
    Task<int> GetPendingCountForUserAsync(int userId);
}

LeaveApplicationRepository : BaseEntityLogRepository<LeaveApplication>, ILeaveApplicationRepository
```

Both files live together in `Repositories/LeaveApplication/`. Register the binding in `AttendanceManagementDependencyConfiguration`:

```csharp
services.AddScoped<ILeaveApplicationRepository, LeaveApplicationRepository>();
```

## What goes in a repository

- Single-entity queries by id, by foreign key, by simple predicate.
- Domain-specific queries: filtered/paginated lists, joins across navigation properties, projections.
- Transaction starters (`BeginTransactionAsync`).
- `IQueryable<T>` exposure for caller-side composition (see below).

## What does not go in a repository

- **Business logic of any kind.** Eligibility, rule checks, status transitions, balance calculations — all of that is the service's job.
- Mapping to DTOs — repositories return entities; AutoMapper runs in services.
- Authorization decisions.
- HTTP concerns.

## Query rules

- **`AsNoTracking()` on every read.** The base class enforces this for the generic methods. When you write a custom query, call `AsNoTracking()` explicitly unless the entity will be modified and saved in the same scope.
- **No lazy loading.** Even though navigation properties are declared `virtual`, the codebase treats lazy loading as a bug. Eagerly load via `.Include()` / `.ThenInclude()`.
- **Eager projection.** Project to the smallest shape the caller needs. Avoid `Include` chains when a `Select` would do.
- **Soft delete.** Only `User` is soft-deleted (global query filter). Use `.IgnoreQueryFilters()` *only* in admin/HR scenarios that must surface deleted users, and document why with a code comment.

## Returning IQueryable

When the caller needs to compose filters/sorts/paging that depend on request input, expose an `IQueryable<T>`:

```csharp
public IQueryable<LeaveApplication> GetAllAsQueryable() =>
    _context.LeaveApplications.AsNoTracking();
```

The method stays **synchronous** — async-ifying an `IQueryable` factory is meaningless and wrong. The caller materialises with `ToListAsync()` / `FirstOrDefaultAsync()` later. Convention: name these methods `GetAllAsQueryable` (or `GetXxxAsQueryable` when scoped).

## Transactions

For multi-entity writes, services start a transaction through any of the involved repositories:

```csharp
await using var tx = await _leaveApplicationRepo.BeginTransactionAsync();
// repo calls
await tx.CommitAsync();
```

There is no Unit of Work class — the DbContext is the unit of work. See `unit-of-work.md`.

For high-volume bulk imports use `TransactionScope` with `TransactionScopeAsyncFlowOption.Enabled` so the ambient transaction flows across awaits.

## UNIS repositories

`Cefalo.AttendanceSource.Repository` mirrors the structure for the read-only UNIS context. **Do not add write operations there.** UNIS data lands in the main database via the sync service; nothing else writes to UNIS from this codebase.

## Async naming

All async methods end with `Async`. Synchronous methods are limited to:

- `IQueryable<T>`-returning composition methods.
- Pure computation helpers.

## Testing notes

Per `Docs/Core/07-testing-rules.md`, repositories are tested only when they contain non-trivial query logic (multiple filters, complex joins). Simple CRUD does not need a test — that's framework territory. Integration tests cover the realistic surface via controllers + a real database.
