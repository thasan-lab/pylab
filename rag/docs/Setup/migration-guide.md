# Migration Guide

Step-by-step for adding, applying, and (rarely) reverting EF Core migrations against the `AttendanceManagementContext`. The DB rules are in `../Claude/06-database-rules.md`; the EF query rules are in `../Standards/ef-core.md`.

---

## Hard rules (read first)

- **Never modify an existing migration file**, even to fix a typo. Add a follow-up migration.
- **Every migration must have a correct `Down()`.** Reversibility is not optional.
- **Drop columns/tables only via a new migration.** No raw SQL against production.
- **Do not run `dotnet ef database drop`** or destructive SQL without explicit user confirmation — see `../Claude/02-ai-operating-model.md` and `../Claude/09-forbidden-actions.md`.
- The `Cefalo.AttendanceSource.DB` (UNIS) context is **read-only**. Do not generate migrations against it.

---

## Where migrations live

| Item | Path |
|---|---|
| Migration files | `Cefalo.AttendanceManagement.DB/Migrations/` |
| Context | `Cefalo.AttendanceManagement.DB/AttendanceManagementContext.cs` |
| Entity configurations | `Cefalo.AttendanceManagement.DB/Configurations/` |
| Startup project for EF tooling | `Api/Cefalo.AttendanceManagement.Api` |

---

## Add a migration

1. Make the entity / configuration change in `Cefalo.AttendanceManagement.DomainModel` and `Cefalo.AttendanceManagement.DB/Configurations/`.
2. Build to confirm the model is valid:
   ```bash
   dotnet build
   ```
3. Generate the migration:
   ```bash
   dotnet ef migrations add {PascalCaseDescription} \
     --project Cefalo.AttendanceManagement.DB \
     --startup-project Api/Cefalo.AttendanceManagement.Api
   ```
4. Open the generated `*.cs` migration and review:
   - The `Up()` does what you intended.
   - The `Down()` reverses `Up()` correctly.
   - Default values for non-null columns added to existing tables make sense (don't break old rows).
   - Foreign keys default to `OnDelete: Restrict` unless you have a documented reason to cascade — see `../Standards/ef-core.md` § Cascade defaults.

### Naming

| Good | Bad |
|---|---|
| `AddNoticePeriodColumnsToSettingsTable` | `Migration1` |
| `AddStartedColumnInTeamTable` | `Fix` |
| `RenameLeaveTypeEnumValues` | `UpdateSchema` |

EF prepends a UTC timestamp automatically — do not include it in the name. Use `PascalCase`, no spaces, no underscores. (Older migrations in this repo use spaces in filenames — that is legacy. New migrations follow the rule above.)

---

## Apply migrations

### Auto-apply on startup
When `AttendanceManagement:MigrateDatabaseOnStartup: true` (default in dev/test) the API applies pending migrations during startup. This is **off** in production — production migrations are applied as part of the deploy pipeline.

### Manual apply (local)
```bash
dotnet ef database update \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```

`dotnet ef database update` requires **explicit user confirmation** when an AI agent suggests running it (per `../Claude/02-ai-operating-model.md`).

### Apply up to a specific migration
```bash
dotnet ef database update <MigrationName> \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```

Use the migration name without the timestamp prefix.

---

## Revert a migration (rare; never on shared environments)

Only do this on your **local** database while a feature branch is in flight.

```bash
# Roll the database back to a specific migration (everything after is reversed)
dotnet ef database update <PreviousMigrationName> \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api

# Then remove the unwanted migration files (only if the migration has not been pushed)
dotnet ef migrations remove \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```

Rules:

- **Never roll back the dev/test/prod database.** That destroys data.
- **Never `migrations remove`** a migration that has already been merged to `Dev` or applied to a shared DB. Add a new compensating migration instead.

---

## Inspecting and listing migrations

```bash
dotnet ef migrations list \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```

This prints every migration with a `(Pending)` or `(Applied)` marker against the configured connection string.

---

## Generating a SQL script (for review / handoff)

```bash
dotnet ef migrations script <FromMigration> <ToMigration> \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api \
  --output ./Docs/migration-script.sql --idempotent
```

Use this when handing a schema change to ops, or when reviewing a destructive change before running it.

---

## Migration patterns by intent

### Add a non-null column to an existing table
- Provide a sensible default in the migration so existing rows backfill correctly.
- Confirm no existing query relies on the column being null.

### Drop a column or table
- Stage it: first migration removes app-layer references; second migration drops the column. (Single-shot drops are fine in this codebase today, but plan staging if the column is in active use during deploy.)
- Make the `Down()` recreate the column shape correctly — including indexes/FKs.

### Rename a column
- Use `RenameColumn` in the migration. EF's default scaffolding may emit a drop+create; replace it with a rename so data isn't lost.
- Update every entity / configuration / DTO mapping that referenced the old name.

### Add an index
- Define indexes in the entity's `IEntityTypeConfiguration<T>` (Fluent API). EF picks them up — do not add `[Index]` to the entity. See `../Standards/ef-core.md` § Mapping configuration.
- For high-cardinality columns add the index explicitly; do not rely on convention.

### Add a foreign key
- Default delete behaviour is `Restrict` in this codebase. Use `OnDelete(DeleteBehavior.Restrict)` unless cascade is genuinely correct, and comment why.
- Make sure the navigation property exists on the principal entity if the configuration uses `WithMany`.

### Change a `User` query filter
The `User` global query filter (`!IsDeleted`) is set in `OnModelCreating`. Changing it touches every query — review the impact carefully and discuss before merging.

---

## Reviewing a migration in a PR

| Check | Why |
|---|---|
| `Down()` reverses `Up()` | Reversibility is mandatory |
| No raw `Sql("...")` for schema changes | Use `Migration*` builder APIs |
| FK delete behaviour is `Restrict` (or comment justifies cascade) | Cascade has bitten this project before |
| No data-rewrite logic that could time out on a large table | Bulk updates need a separate plan |
| Migration name follows `{PascalCaseDescription}` | EF adds the timestamp |
| Existing migration files were **not** modified | Hard rule |

These appear in `../Review/code-review-checklist.md` § Database too.

---

## Auto-apply caveat for production

Production sets `MigrateDatabaseOnStartup: false` — migrations are applied as part of the deploy. If you add a long-running migration, coordinate with ops before merging because the deploy will pause on it.

---

## See also

- `../Claude/06-database-rules.md` — DB rules
- `../Standards/ef-core.md` — entity configuration, indexes, query filters
- `../Claude/02-ai-operating-model.md` — when AI agents must confirm before applying
- `database-setup.md` — getting a local DB ready in the first place
- `troubleshooting.md` — common migration errors
