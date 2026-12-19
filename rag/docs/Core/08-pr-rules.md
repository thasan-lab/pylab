# PR Rules

> Reviewer checklists: `../Review/code-review-checklist.md`, `../Review/ai-generated-pr-checklist.md`, `../Review/release-checklist.md`.
>
> Opening a PR auto-populates `.github/pull_request_template.md` — fill in every section and tick the author checklist before requesting review.

## Branch naming
See `Docs/Core/03-development-workflow.md` § Branch naming — `feat/`, `fix/`, `hotfix/` prefixes, hyphens, lowercase.

## Target branch
- All PRs target `Dev` — never target `master` directly
- `master` is updated only via release/hotfix merges from `Dev`

## PR size
- Aim for PRs that change one concern
- If a task requires both a migration and feature code, that is one PR
- If a task balloons beyond ~500 lines of non-generated code, split it and discuss with the team

## PR description must include
- **What** changed (one sentence)
- **Why** it changed (the business reason or ticket context)
- **How to test** — steps a reviewer can follow to verify the feature manually
- Link to the Jira ticket (CFAA-XXXX)

## Before opening a PR
- Branch is up to date with `Dev`
- `dotnet build` passes
- Definition of Done checklist complete (see `Docs/Core/11-definition-of-done.md`)
- No debug code, commented-out blocks, or TODO comments left in the diff

## Do not
- Open draft PRs and leave them — either it's ready for review or it isn't
- Merge your own PR without at least one approval
- Resolve reviewer comments as "won't fix" without a reply explaining why
