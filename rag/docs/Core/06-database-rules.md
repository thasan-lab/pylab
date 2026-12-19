# Database Rules

> Detailed rules: `../Standards/ef-core.md` (queries, eager-vs-lazy loading, includes, projection, query filters), `../Standards/unit-of-work.md` (transactions), `../Standards/repository-pattern.md` (where DB access is allowed).
>
> Setup walkthroughs: `../Setup/database-setup.md` (getting SQL Server up locally), `../Setup/migration-guide.md` (generating, applying, reverting migrations).

## Migrations
- Generate with: `dotnet ef migrations add {PascalCaseDescription} --project Cefalo.AttendanceManagement.DB --startup-project Api/Cefalo.AttendanceManagement.Api`
- Name format: `{PascalCaseDescription}` — descriptive, no timestamps in the name (EF adds the timestamp prefix automatically)
- Good: `AddNoticePeriodColumnsToSettingsTable`, `AddStartedColumnInTeamTable`
- Bad: `Migration1`, `Fix`, `UpdateSchema`
- Every migration must have a correct `Down()` method — migrations must be reversible
- Never modify an existing migration file, even to fix a typo — create a new one instead
- Migrations apply automatically on startup when `AttendanceManagement:MigrateDatabaseOnStartup: true`

## Entity configuration
- All relationship and constraint configuration goes in `IEntityTypeConfiguration<T>` classes under `Cefalo.AttendanceManagement.DB/Configurations/`
- Use Fluent API for: foreign keys, indexes, table names, column types, constraints
- Use data annotations only for simple property-level constraints (`[Required]`, `[MaxLength]`) on entity classes
- One configuration class per entity

## Soft delete
- Only the `User` entity uses soft delete (`IsDeleted` flag + global EF query filter)
- All other entities are hard-deleted
- Never bypass the `User` global query filter — use `.IgnoreQueryFilters()` only in explicit admin/HR scenarios where deleted users must be shown, and document why

## Query patterns
- Apply `AsNoTracking()` on all read-only queries (base repository methods enforce this)
- Never load navigation properties via lazy loading — use `.Include()` / `.ThenInclude()` explicitly
- For caller-side query composition, return `IQueryable<T>` synchronously from a method named `GetAllAsQueryable` or similar

## Transactions
Full pattern with code examples → `../Standards/unit-of-work.md`. Summary:
- Single-entity: `DbContext.SaveChangesAsync()` — no explicit transaction.
- Multi-entity: `await using var tx = await _repo.BeginTransactionAsync()`.
- Bulk import: `TransactionScope` with `TransactionScopeAsyncFlowOption.Enabled`.
- No Unit of Work class — do not add one.

## Two databases
- `AttendanceManagementContext` — main database, read/write
- `Cefalo.AttendanceSource.DB` (UNIS) — legacy system, **read-only**; never add write operations to this context
