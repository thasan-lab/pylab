# CFAA-1249 — Prepend `SET ANSI_NULLS` / `SET QUOTED_IDENTIFIER` to Profile Update SQL Scripts

## Metadata
- **Ticket**: [CFAA-1249](https://cefalo.atlassian.net/browse/CFAA-1249)
- **Jira Summary**: [BE]: Update profile table to include DepartmentId instead of DepartmentCode
- **Type**: Task
- **Status**: Open
- **Assignee (Jira)**: Sayeef Mahmud (sayeef.mahmud@cefalo.com)
- **Priority**: Not set in Jira
- **Date Planned**: 2026-05-12
- **Planned By**: abdullah.anik@cefalo.com

## Business Context
The two SQL scripts under `Database/Scripts/` are deployed against SQL Server to backfill the new `Profile.DepartmentId` column (the migration that replaced `DepartmentCode` — see commit `b0534dde`). SQL Server requires `SET QUOTED_IDENTIFIER ON` and `SET ANSI_NULLS ON` for certain operations (filtered indexes, computed columns, indexed views) and as best practice for any persisted DDL/DML script. Without those settings explicit at the top of the file, behaviour depends on the executing client's session defaults, which has caused failures during ad-hoc deployments. Standardising the file headers eliminates that risk.

This is a small, mechanical, non-functional fix. No schema or runtime code changes.

## Acceptance Criteria
1. Each SQL script in `Database/Scripts/` begins with the following two lines, in this exact order, before any other content (including the existing `-- Generated on ...` comments):
   ```
   SET ANSI_NULLS ON;
   SET QUOTED_IDENTIFIER ON;
   ```
2. Both scripts continue to execute successfully end-to-end against a clean SQL Server target.
3. No other content of either script is altered (no whitespace, encoding, line-ending, or logic changes).
4. Change is delivered on a bugfix branch off `Dev` and opened as a PR targeting `Dev`.

## Scope & Boundaries
### In Scope
- `Database/Scripts/2.1.0-ProfileUpdate.sql`
- `Database/Scripts/2.1.1-PopulateDepartmentId.sql`

### Out of Scope
- `Database/Scripts/2.1.0-GenerateBatchedProfileUpdateSql.ps1` — PowerShell generator, not a SQL script. If a regeneration ever occurs, update the generator separately (tracked as a follow-up, not this ticket).
- Any C#/EF Core migration files.
- Any change to the script bodies, batch sizes, or values being inserted/updated.

### Assumptions
- The two `.sql` files listed are the only SQL scripts the ticket refers to (verified via directory listing on 2026-05-12).
- Existing scripts use UTF-8 (no BOM) line endings consistent with the repo; the edit must preserve current encoding/EOL.
- `Dev` is the integration branch per `Docs/Core/03-development-workflow.md`; branches are named `bugfix/<TICKET>-<short-desc>`.

## Architecture & Design Decisions
- These are deployment SQL scripts, not EF Core migrations — the "do not modify migration files" rule in `Docs/Core/09-forbidden-actions.md` does not apply.
- Both `SET` statements are placed as the first two lines of the file (before any existing `-- Generated on ...` comment), so they take effect for the entire batch regardless of what follows.
- Trailing semicolons are included for consistency with the user-provided spec and modern T-SQL style.

## Impacted Areas
| Layer | Project / Location | File(s) | Change Type |
|---|---|---|---|
| Database deployment scripts | `Database/Scripts/` | `2.1.0-ProfileUpdate.sql` | Modify (prepend 2 lines) |
| Database deployment scripts | `Database/Scripts/` | `2.1.1-PopulateDepartmentId.sql` | Modify (prepend 2 lines) |

## Implementation Steps

1. **Create the bugfix branch off `Dev`**
   - From an up-to-date `Dev`:
     ```
     git checkout Dev
     git pull
     git checkout -b bugfix/CFAA-1249-sql-ansi-quoted-identifier-headers
     ```
   - Acceptance test: `git status` shows branch `bugfix/CFAA-1249-sql-ansi-quoted-identifier-headers`, working tree clean.

2. **Prepend the two SET statements to `2.1.0-ProfileUpdate.sql`**
   - File: `Database/Scripts/2.1.0-ProfileUpdate.sql`
   - Current line 1 begins with: `-- Generated on 2026-05-06 17:07:53`
   - Insert two new lines at the very top of the file, before that comment, so the new file begins:
     ```
     SET ANSI_NULLS ON;
     SET QUOTED_IDENTIFIER ON;
     -- Generated on 2026-05-06 17:07:53
     -- Source: C:\Users\Cefalo\Downloads\employee-id-data.csv
     ...
     ```
   - Do not touch any other line. Preserve existing CRLF/LF line endings and file encoding.
   - Acceptance test: `git diff Database/Scripts/2.1.0-ProfileUpdate.sql` shows exactly +2 lines at the top, 0 deletions, and no other hunks.

3. **Prepend the two SET statements to `2.1.1-PopulateDepartmentId.sql`**
   - File: `Database/Scripts/2.1.1-PopulateDepartmentId.sql`
   - Current line 1 begins with: `-- Generated on 2026-05-12`
   - Insert the same two lines at the top so the file now begins:
     ```
     SET ANSI_NULLS ON;
     SET QUOTED_IDENTIFIER ON;
     -- Generated on 2026-05-12
     -- Populates Profile.DepartmentId where NULL by resolving DepartmentCode against the Department table
     -- Batch size: 15

     USE [CefaloHrPortal];
     ...
     ```
   - Preserve line endings and encoding.
   - Acceptance test: `git diff Database/Scripts/2.1.1-PopulateDepartmentId.sql` shows exactly +2 lines at the top, 0 deletions, no other hunks.

4. **Verify aggregate diff**
   - Run `git diff --stat Dev...HEAD` — expect exactly 2 files changed, 4 insertions, 0 deletions.

5. **Commit**
   - Stage only the two SQL files (do NOT use `git add -A`):
     ```
     git add Database/Scripts/2.1.0-ProfileUpdate.sql Database/Scripts/2.1.1-PopulateDepartmentId.sql
     ```
   - Commit message (follow repo convention seen in recent history, e.g. `feat/CFAA-1245: ...`):
     ```
     fix/CFAA-1249: Prepend ANSI_NULLS and QUOTED_IDENTIFIER settings to profile update SQL scripts
     ```

6. **Open the PR (target `Dev`)**
   - Title: `fix/CFAA-1249: Prepend ANSI_NULLS and QUOTED_IDENTIFIER to profile update SQL scripts`
   - Body should explain *why* (ensure deterministic behaviour regardless of client session defaults) and reference CFAA-1249.

## Database / Migration Plan
NONE — no EF Core migration, no schema change. Only deployment-time SQL script headers are updated.

## API Contract (if applicable)
N/A.

## Validation Rules
N/A.

## Authorization
N/A.

## Error Handling
N/A. If either script previously relied on the client default for `QUOTED_IDENTIFIER`/`ANSI_NULLS` being OFF, behaviour now becomes explicit and ON. A quick smoke read of both files shows standard `UPDATE`/`INSERT` patterns; no string literals or computed columns where the change in semantics would matter.

## Testing Plan
Manual verification only (no automated test layer for raw deployment SQL):

1. **Static check** — open each modified file; confirm lines 1 and 2 are exactly:
   ```
   SET ANSI_NULLS ON;
   SET QUOTED_IDENTIFIER ON;
   ```
   and line 3 is the previously-first line.

2. **Execution smoke test (local dev DB)** —
   - Restore or use a local `CefaloHrPortal` dev database in the pre-script state (DepartmentId NULL).
   - Execute `2.1.0-ProfileUpdate.sql` then `2.1.1-PopulateDepartmentId.sql` in SSMS / `sqlcmd`.
   - Confirm both run to completion with no errors and row counts match prior runs.

3. **Encoding/EOL check** — `git diff` shows only the two added lines per file; no "whole-file rewrite" hunks indicating an encoding change.

Reference: `Docs/Standards/testing.md`, `Docs/Setup/database-setup.md`.

## Definition of Done Checklist
(Per `Docs/Core/11-definition-of-done.md` — items not applicable to a SQL-only change are marked N/A.)

- [ ] `dotnet build` passes with no errors or new warnings (no .NET code changed — expected pass)
- [N/A] Async naming, `_camelCase`, DTO-only controller returns, repository purity
- [N/A] AutoMapper, DI registrations
- [N/A] EF Core migration (no schema change)
- [N/A] `[Authorize]` review (no endpoints touched)
- [ ] No secrets or connection strings committed (verify `USE [CefaloHrPortal];` line is unchanged and no new secrets introduced)
- [ ] No existing migration files modified
- [N/A] Test project updates
- [ ] Branch up to date with `Dev` before opening the PR
- [ ] PR description explains *why* (deterministic SET options for deployment scripts), references CFAA-1249

## Open Questions
NONE.
