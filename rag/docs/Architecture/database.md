# Database

Two EF Core contexts, one schema-owning project per context, and one set of migrations per context. This document covers the contexts, the entity hierarchy, and how schema changes flow through the system. For day-to-day rules see `Docs/Core/06-database-rules.md`.

## Contexts

| Context | Project | Mode |
|---|---|---|
| `AttendanceManagementContext` | `Cefalo.AttendanceManagement.DB` | Read/write — owns the HR Portal schema |
| `Cefalo.AttendanceSource` context | `Cefalo.AttendanceSource.DB` | **Read-only** — mirrors the legacy UNIS database |

UNIS is owned by another team. We never write to it from this codebase. Sync runs as a Hangfire job in `AttendanceSyncService`, which reads from UNIS and writes into the main HR Portal DB.

## Entity hierarchy

All entities live in `DomainModel/BaseEntity/` (or the equivalent in `Cefalo.AttendanceSource.DomainModel`).

```
BaseEntity                                → Id (int)
  └── BaseEntityWithLog                   → + Created, LastModified, CreatorId, LastModifierId
        └── BaseUserApplicationEntity     → + UserId, FromDate, ToDate, Description
              └── BaseUserApplicationStatusEntity   → + Status
```

Inherit the deepest base class that fits the entity. Most domain entities (Team, LeaveType, etc.) sit at `BaseEntityWithLog`. Approval-flow entities (LeaveApplication, ExtraWorkApplication, RemoteWorkApplication, NocApplication, OfficeDayChangeApplication) sit at `BaseUserApplicationStatusEntity`.

### Auditing
Entities that need automatic audit log rows implement `IAuditable`. The override of `SaveChangesAsync` in `AttendanceManagementContext` inspects the change tracker and emits audit entries before the underlying save.

### Soft delete
Only `User` is soft-deleted. The `IsDeleted` flag plus a global EF query filter excludes deleted users from every query by default. To explicitly surface deleted users (admin/HR scenarios) call `.IgnoreQueryFilters()` and add a comment explaining why.

All other entities are hard-deleted.

## Mapping configuration

Every entity has a sibling `IEntityTypeConfiguration<T>` class under `Cefalo.AttendanceManagement.DB/Configurations/`. Schema concerns live there:

- Foreign keys, indexes, table names, column types
- Constraints (unique, check)
- Relationship cardinality and delete behaviour
- Query filters

Entity classes themselves carry only simple property-level data annotations (`[Required]`, `[MaxLength]`). Prefer Fluent API in the configuration class for anything else.

One configuration class per entity. Filename matches the entity name + `Configuration` suffix.

## Migrations

Generate a new migration:

```bash
dotnet ef migrations add {PascalCaseDescription} \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```

EF prefixes the timestamp automatically; do not include it in your name.

| Good | Bad |
|---|---|
| `AddNoticePeriodColumnsToSettingsTable` | `Migration1` |
| `AddStartedColumnInTeamTable` | `Fix` |
| `RenameLeaveTypeEnumValues` | `UpdateSchema` |

### Hard rules

- **Never modify an existing migration file**, even to fix a typo. Add a follow-up migration instead.
- **Every migration must have a correct `Down()` method.** Reversibility is not optional.
- **Drop columns/tables only via a new migration.** No raw SQL against production.
- **Apply migrations** with `dotnet ef database update` — but this requires explicit user confirmation per the AI operating model.

### Auto-apply on startup
When `AttendanceManagement:MigrateDatabaseOnStartup` is `true` the API applies pending migrations during startup. This is on in dev/test, off in production (production migrations are applied as part of the deploy pipeline).

## Connection strings

Connection strings are configured under `AttendanceManagement` in appsettings:

- `ConnectionString` — main HR Portal DB
- `UnisConnectionString` — read-only UNIS DB

Real values for non-local environments are injected via environment variables at startup. **Never commit real connection strings** to any appsettings file.

## Two-DB caveats

- A single transaction cannot span both contexts. Don't try.
- The UNIS context is registered in DI but no repositories on it expose write operations. Keep it that way.
- The sync job is the only path between the two databases. If you find yourself querying UNIS from request-path code, the data is probably already in the main DB — check there first.

## Performance touchpoints (cross-reference)

For query performance rules (AsNoTracking, no lazy loading, pagination, IQueryable composition) see `Docs/Core/10-performance-guidelines.md`.
