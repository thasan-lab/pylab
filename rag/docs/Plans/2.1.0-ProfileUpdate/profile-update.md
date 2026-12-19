# 2.1.0 ProfileUpdate Migration Plan

## Summary

Wire `Database/Scripts/2.1.0-ProfileUpdate.sql` into the application's automatic startup migration pipeline so it is applied exactly once against the `CefaloHrPortal` database, using the existing EF Core 8 Code-First migration mechanism already invoked from `Startup.cs`.

## Goal

- Apply the 18 batched `UPDATE [dbo].[Profile]` statements in `2.1.0-ProfileUpdate.sql` on application startup.
- Guarantee run-once semantics via `__EFMigrationsHistory`.
- Preserve atomicity (all-or-nothing) without double-wrapping transactions.
- Avoid introducing a new migration framework (no DbUp / FluentMigrator) — reuse the existing EF Core convention already used elsewhere in `Cefalo.AttendanceManagement.DB/Migrations/`.

## Background / Established Facts

- Stack: .NET / EF Core 8, SQL Server, target database `CefaloHrPortal`.
- Startup migration runner: `dbContext.Database.Migrate()` in `Api/Cefalo.AttendanceManagement.Api/Startup.cs` (~line 67), gated by config flag `AttendanceManagement:MigrateDatabaseOnStartup`.
- EF Core migrations live under `Cefalo.AttendanceManagement.DB/Migrations/`.
- Connection string `AttendanceManagementContext` already targets `CefaloHrPortal`. There is a separate `UNISContext` which must NOT receive this script.
- Existing precedent for raw SQL execution inside migrations is `migrationBuilder.Sql(...)`.
- Script characteristics:
  - Header: `USE [CefaloHrPortal]; GO`
  - Single explicit `BEGIN TRANSACTION` … `COMMIT TRANSACTION` wrapper.
  - 18 batches separated by `GO` of the form `UPDATE [dbo].[Profile] SET [EmployeeId] = CASE [UserId] WHEN ... END, [DepartmentCode] = CASE [UserId] WHEN ... END WHERE [UserId] IN (...)`.
  - Each batch's `WHERE [UserId] IN (...)` confines the `CASE` NULL fallthrough — non-listed rows are untouched.
  - The final batch intentionally sets `EmployeeId = NULL` for UserIds `1439`, `1472`, `1562`.

## Approach

### Step 1 — Add an empty EF Core migration

Generate a new migration in `Cefalo.AttendanceManagement.DB/Migrations/` named, e.g.:

- `Cefalo.AttendanceManagement.DB\Migrations\20260511000000_Apply_2_1_0_ProfileUpdate.cs`
- `..._Apply_2_1_0_ProfileUpdate.Designer.cs`

Generate via:

```
dotnet ef migrations add Apply_2_1_0_ProfileUpdate ^
  --project Cefalo.AttendanceManagement.DB ^
  --startup-project Api/Cefalo.AttendanceManagement.Api ^
  --context AttendanceManagementContext
```

The EF model is unchanged, so:

- Strip any auto-generated DDL from `Up`/`Down`.
- Leave the `ModelSnapshot` file untouched (no schema delta — the snapshot must remain byte-identical to the previous migration's snapshot to avoid implying schema change).
- Verify `Designer.cs` carries the same target model hash as the prior migration.

### Step 2 — Embed the SQL script as a resource

Edit `Cefalo.AttendanceManagement.DB\Cefalo.AttendanceManagement.DB.csproj` to embed the existing SQL file via `<Link>` so the source-of-truth path stays under `Database/Scripts/`:

```xml
<ItemGroup>
  <EmbeddedResource Include="..\Database\Scripts\2.1.0-ProfileUpdate.sql"
                    Link="Migrations\Scripts\2.1.0-ProfileUpdate.sql"
                    LogicalName="Cefalo.AttendanceManagement.DB.Migrations.Scripts.2.1.0-ProfileUpdate.sql" />
</ItemGroup>
```

The explicit `LogicalName` keeps the resource lookup string stable regardless of folder restructuring.

### Step 3 — Implement `Up(MigrationBuilder mb)`

In the new migration class:

1. Load the embedded resource stream by `LogicalName` from the executing assembly.
2. Read it as UTF-8 text.
3. Strip the leading `USE [CefaloHrPortal]` statement and its trailing `GO` (defensive — EF Core runs against the already-open `AttendanceManagementContext` connection; switching DB context inside a migration is wrong).
4. Strip the explicit `BEGIN TRANSACTION` and `COMMIT TRANSACTION` lines. EF Core wraps each migration in its own transaction by default; nesting a manual `BEGIN`/`COMMIT` inside the EF-managed transaction interferes with rollback semantics.
5. Split the remaining text on `^\s*GO\s*$` using `RegexOptions.IgnoreCase | RegexOptions.Multiline`.
6. For each non-empty, non-whitespace batch, call `mb.Sql(batch)`. Do NOT pass `suppressTransaction: true` — we want EF Core's transaction wrapping each batch within the migration's overall transaction.

Pseudocode sketch (informational — not to be committed verbatim without review):

```csharp
public partial class Apply_2_1_0_ProfileUpdate : Migration
{
    private const string ResourceName =
        "Cefalo.AttendanceManagement.DB.Migrations.Scripts.2.1.0-ProfileUpdate.sql";

    protected override void Up(MigrationBuilder migrationBuilder)
    {
        var asm = typeof(Apply_2_1_0_ProfileUpdate).Assembly;
        using var stream = asm.GetManifestResourceStream(ResourceName)
            ?? throw new InvalidOperationException($"Embedded resource not found: {ResourceName}");
        using var reader = new StreamReader(stream);
        var sql = reader.ReadToEnd();

        // Strip USE [...] header
        sql = Regex.Replace(sql, @"^\s*USE\s*\[[^\]]+\]\s*;?\s*$",
            string.Empty, RegexOptions.IgnoreCase | RegexOptions.Multiline);

        // Strip explicit transaction wrappers — EF Core manages the migration tx.
        sql = Regex.Replace(sql, @"^\s*BEGIN\s+TRANSACTION\s*;?\s*$",
            string.Empty, RegexOptions.IgnoreCase | RegexOptions.Multiline);
        sql = Regex.Replace(sql, @"^\s*COMMIT\s+TRANSACTION\s*;?\s*$",
            string.Empty, RegexOptions.IgnoreCase | RegexOptions.Multiline);

        var batches = Regex.Split(sql, @"^\s*GO\s*$",
            RegexOptions.IgnoreCase | RegexOptions.Multiline);

        foreach (var batch in batches)
        {
            if (!string.IsNullOrWhiteSpace(batch))
            {
                migrationBuilder.Sql(batch);
            }
        }
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        // Data migration — no automated reverse. See runbook below.
    }
}
```

### Step 4 — `Down`

Leave `Down` empty. The script is a data correction over Profile rows; original `EmployeeId` / `DepartmentCode` values are not preserved anywhere in this migration, so a reliable rollback is not possible. Document this in a code comment.

### Step 5 — Idempotency

EF Core records the migration ID in `__EFMigrationsHistory` on successful application. Subsequent boots will see the entry and skip the migration. No additional guard is required.

### Step 6 — Failure handling

- EF Core wraps the migration in a transaction; any failure rolls back all 18 updates atomically.
- Startup throws — the app does not come up with a partially applied data fix.
- Operators can temporarily set `AttendanceManagement:MigrateDatabaseOnStartup=false` in the affected environment's `appsettings.{Environment}.json` (or its overriding config source) and investigate without blocking deploys of unrelated services.

## Risks & Verifications

| Risk | Mitigation / Verification |
|---|---|
| `CASE` expression returns NULL for non-targeted UserIds, silently nulling unrelated rows. | Each batch is gated by `WHERE [UserId] IN (...)` matching the `CASE [UserId] WHEN ...` list. Confirmed by inspection of the SQL. |
| Final batch sets `EmployeeId = NULL` for `1439`, `1472`, `1562`. | This is intentional per data prep. Call out in PR description so reviewer doesn't flag it as a bug. |
| Migration runs against the wrong context (e.g. `UNISContext`). | Add the migration only to `AttendanceManagementContext`. Verify `dotnet ef migrations list --context UNISContext` does not list it. The `Migrate()` call wired to this context in `Startup.cs` is the only invocation path. |
| `USE [CefaloHrPortal]` left in the script would switch the connection's current DB inside a pooled connection. | Stripped at runtime before splitting. |
| Nested `BEGIN TRANSACTION` inside EF's migration transaction. | Explicit transaction lines stripped before execution. |
| Resource not embedded (typo in csproj `LogicalName`). | After build, inspect with `Cefalo.AttendanceManagement.DB.dll` resources (e.g. via `ildasm` or `Assembly.GetManifestResourceNames()` in a smoke test). If absent, `Up` throws a clear `InvalidOperationException`. |
| Snapshot drift if migration accidentally includes DDL. | Diff `AttendanceManagementContextModelSnapshot.cs` before/after `dotnet ef migrations add` — it must be unchanged. |
| Long-running update locks Profile. | 18 small batches each scoped to a short `IN (...)` list — locks are brief. Run during a low-traffic window if possible. |

## Operator Runbook / Rollback

- To skip the migration in an environment (pre-deploy): set `AttendanceManagement:MigrateDatabaseOnStartup=false` and apply the script out-of-band via SSMS if/when desired.
- To re-run after a successful application (e.g. someone restored an older DB backup and wants the fix re-applied):
  1. Stop the app.
  2. `DELETE FROM __EFMigrationsHistory WHERE MigrationId = '<the timestamped id>_Apply_2_1_0_ProfileUpdate';`
  3. Restart the app — `Migrate()` will re-apply.
- To revert the data: restore the pre-migration backup of the `Profile` table. There is no automated `Down`.

## Out of Scope

- Introducing a new SQL migration framework (DbUp, FluentMigrator, RoundhousE).
- Changing the `UNISContext` migration pipeline.
- Modifying the contents of `2.1.0-ProfileUpdate.sql` itself.
- Backfilling historical audit/log entries for the changed rows.
- Reversible `Down` logic for the data change.

## Critical Files for Implementation

- `Database/Scripts/2.1.0-ProfileUpdate.sql`
- `Cefalo.AttendanceManagement.DB/Cefalo.AttendanceManagement.DB.csproj`
- `Cefalo.AttendanceManagement.DB/Migrations/20260511000000_Apply_2_1_0_ProfileUpdate.cs` (new)
- `Cefalo.AttendanceManagement.DB/Migrations/AttendanceManagementContextModelSnapshot.cs` (must remain unchanged)
- `Api/Cefalo.AttendanceManagement.Api/Startup.cs` (existing `Migrate()` invocation — no edit needed; verification point only)
