# Forbidden Actions

These are hard stops. Do not do any of the following under any circumstances unless the user explicitly instructs otherwise in the same message.

## Git
- Do not push directly to `master` or `Dev` branches
- Do not force-push to any shared branch
- Do not use `--no-verify` to skip commit hooks
- Do not amend commits that have already been pushed

## Database & Migrations
- Do not modify or delete existing migration files
- Do not drop columns or tables directly — always via a new migration
- Do not bypass the `IsDeleted` global query filter on the `User` entity
- Do not hard-delete `User` records — only soft-delete via `IsDeleted = true`
- Do not run `dotnet ef database drop` or destructive SQL without explicit user confirmation

## Security
- Do not commit secrets, passwords, API keys, or connection strings to any file
- Do not commit real values to `appsettings.prod.json` or `appsettings.dev.json`
- Do not remove or weaken `[Authorize]` attributes without explicit instruction
- Do not expose internal exception details in API responses

## Code Structure
- Do not return domain entities from controllers — always use DTOs
- Do not add business logic inside repositories
- Do not add `try/catch` blocks in controllers — the global exception middleware handles all unhandled exceptions
- Do not introduce a new NuGet package without asking the user first
- Do not add a new infrastructure dependency (new DB, queue, cache) without asking the user first

## Scope
- Do not refactor code outside the scope of the current task
- Do not change existing migration files even to fix a typo
