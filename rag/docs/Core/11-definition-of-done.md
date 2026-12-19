# Definition of Done

> Reviewer-side companion: `../Review/code-review-checklist.md` (and `ai-generated-pr-checklist.md` for AI-assisted PRs).

Before reporting a task as complete, verify every item below.

## Code
- [ ] `dotnet build` passes with no errors and no new warnings
- [ ] All new async methods end with the `Async` suffix
- [ ] All new private fields use `_camelCase` naming
- [ ] No domain entities are returned from controllers — DTOs only
- [ ] No business logic added to repositories
- [ ] New AutoMapper mappings added to `MappingProfile` in `Services/Mapping/`

## Architecture
- [ ] New services registered as `AddScoped<IXxxService, XxxService>()` in `AttendanceManagementDependencyConfiguration`
- [ ] New repositories registered in the same dependency configuration
- [ ] No cross-layer violations (API does not reference Repositories directly, etc.)

## Database
- [ ] If schema changed, a new migration exists with a descriptive name (`{timestamp}_{PascalCaseDescription}`)
- [ ] No existing migration files were modified
- [ ] Migration is reversible (a `Down()` method exists and is correct)

## Security
- [ ] All new endpoints have the appropriate `[Authorize]` attribute
- [ ] No secrets or connection strings committed to any file

## Tests
- [ ] If a test project exists for the changed layer, new logic has corresponding tests

## PR Readiness
- [ ] Branch is up to date with `Dev`
- [ ] PR description explains *why* the change was made, not just what changed
