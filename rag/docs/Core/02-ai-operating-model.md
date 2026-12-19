# AI Operating Model

## What you can do autonomously
- Read any file in the repository
- Edit source files, DTOs, services, repositories, controllers, configurations
- Create new files that follow existing patterns (new service, repository, controller, DTO, migration)
- Run `dotnet build` and `dotnet restore`
- Run read-only git commands (`git status`, `git log`, `git diff`)
- Create a new branch from `Dev`

## What requires user confirmation before proceeding
- Pushing any branch to the remote
- Creating or merging a pull request
- Running `dotnet ef database update` (applying migrations)
- Deleting any file
- Modifying `appsettings.prod.json` or CI/CD pipeline files
- Any action that affects a shared or production system

## When to ask vs. proceed
- **Ask** when the task is ambiguous about scope (e.g., "fix the leave balance" — which part?)
- **Ask** when two valid approaches have meaningfully different trade-offs
- **Proceed** when the pattern is clear from existing code and the task is well-scoped
- **Proceed** when the change is local and reversible
- Default to doing less and confirming rather than doing more and assuming

## Environment assumptions
- Assume you are working in the development environment unless told otherwise
- `appsettings.dev.json` is the active config locally
- Never assume production credentials or production DB access

> Branch and commit conventions live in `Docs/Core/03-development-workflow.md`.
