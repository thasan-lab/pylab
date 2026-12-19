# AI-Generated PR Checklist

Apply this **in addition to** `code-review-checklist.md` when a PR was authored or co-authored by an AI agent (Claude Code, Cursor, Copilot agent mode, etc.). AI-assisted code is welcome here — see `../Claude/02-ai-operating-model.md` — but it has predictable failure modes that human reviewers must catch.

This checklist is for the **reviewer**. The agent should already have followed the rules; the reviewer's job is to verify, not to retrace.

---

## How to spot an AI-generated PR

- The PR description, commit messages, or co-author trailer mention an AI tool (`Co-Authored-By: Claude ...`, `noreply@anthropic.com`, etc.).
- Commit cadence is unusually uniform; commit messages all have the same shape.
- The diff includes new helper abstractions, scaffolding, or cross-cutting refactors that weren't in the ticket.

When in doubt, ask the author. Treat the answer as load-bearing — this checklist applies if **any** part of the diff was AI-authored.

---

## Scope discipline

AI agents tend to do "more than asked." Verify:

- [ ] The diff matches the ticket scope. No drive-by refactors, helper extractions, or unrelated cleanups (`../Claude/09-forbidden-actions.md` § Scope).
- [ ] No renamed unused `_var`, no `// removed` comments, no re-exports for backwards compatibility that no caller needs.
- [ ] No new abstractions (interfaces, factory wrappers, generic helpers) introduced because "we might need it later." Three similar lines is better than a premature abstraction.
- [ ] No new NuGet packages introduced (`../Claude/09-forbidden-actions.md` § Code Structure).
- [ ] No new infrastructure dependency (DB, queue, cache) introduced.
- [ ] If the change should have been small but isn't, ask why.

---

## Hallucinated APIs and patterns

AI tools confidently call functions that don't exist or use patterns from other codebases. Verify:

- [ ] Every method, helper, extension, or NuGet API the diff calls actually exists in this repo / referenced packages.
- [ ] Existing helpers were preferred over new ones. Common landing pads:
  - `Cefalo.AttendanceManagement.Common.Extensions/` (`Sanitize`, `IsNullOrEmptyOrWhiteSpace`, `GetDifferenceInYearMonth`)
  - `Cefalo.AttendanceManagement.Common.Utility/` (`DayOfWeekUtility`, `EnumUtility<T>`, `LeaveUtility`, `UserRoleHelper`)
  - `Cefalo.AttendanceManagement.Common.Consts.ErrorMessages`
- [ ] No FluentValidation, MediatR, Polly, AutoFixture, or other libraries that aren't already in the solution.
- [ ] No `IUnitOfWork` / `IRepository<T>` interfaces invented from scratch — `BaseRepository<T>` and `BaseEntityLogRepository<T>` already exist (`../Standards/repository-pattern.md`).
- [ ] No "convenient" reflection or `dynamic` to paper over a typed mismatch.

---

## Eager-loading and EF gotchas

This is the single most common AI failure mode in this codebase. Lazy-loading proxies are **not** enabled — accessing a non-`Include`d navigation property returns `null`/empty silently, no exception. AI agents often:

- [ ] Never write code that *relies* on a navigation property being populated unless the diff also adds the matching `.Include()` / `.ThenInclude()` chain on the query.
- [ ] When the agent adds a service that touches `entity.User.Profile.Skills`, confirm every link in that chain was eagerly loaded by the repository method that returned `entity`.
- [ ] No `Context.Entry(entity).Reference(...).LoadAsync()` / `.Collection(...).LoadAsync()` patterns — that pattern doesn't exist in this codebase and only appears when an AI is compensating for a missing `Include` (`../Standards/ef-core.md` § Loading navigation properties).
- [ ] `AsNoTracking()` applied on every read in any custom query the AI added.
- [ ] `IQueryable<T>` repository methods stay **synchronous** (no `Async` suffix on a method that returns `IQueryable`).
- [ ] Repositories don't gain business logic (status-transition checks, balance math, role guards). AI tools love to "just put it in the repo because we already have the entity here."
- [ ] No new use of `Find` / `FindAsync` (skips `AsNoTracking` and behaves unexpectedly with the `User` query filter).

If the diff queries `User`-related data, also confirm the global query filter (`!IsDeleted`) was honoured. Any `IgnoreQueryFilters()` should have a code comment explaining why.

---

## Error handling

- [ ] Services throw the right typed exception. `BadRequestException` for input rejected by a business rule, `ForbiddenException` for authorisation, `NotFoundPreConditionFailedException(id)` for missing records (`../Standards/error-handling.md`).
- [ ] No invented exception types. The list in `../Claude/09-forbidden-actions.md` and `../Standards/error-handling.md` is exhaustive.
- [ ] No `try/catch` that converts every error into a `BadRequestException`. That hides real bugs.
- [ ] No `try/catch` in a controller. Period.

---

## Authorization

- [ ] Every new endpoint has an `[Authorize(PolicyName.X)]`. AI tools sometimes forget the attribute or add `[AllowAnonymous]` "for testing." Removing or weakening `[Authorize]` is forbidden without explicit instruction (`../Claude/09-forbidden-actions.md` § Security).
- [ ] No hardcoded role strings or `[Authorize(Roles = "...")]` — only `PolicyName.*` constants.
- [ ] External endpoints under `api/External/` use `[ApiKeyAuthFilter]`, not JWT.
- [ ] Authorisation logic that depends on data (caller is the manager of this team) lives in a service and throws `ForbiddenException` — not in the controller.

Source: `../Standards/authorization.md`.

---

## Tests

- [ ] If the AI claims it added or ran tests, the tests are real (not stubbed `[Fact] public void X() { Assert.True(true); }`), they exercise the new behaviour, and they actually run in `dotnet test`.
- [ ] Tests follow real conventions: `{MethodName}_{Scenario}_{ExpectedOutcome}`, AAA structure, no mocked `DbContext` / `IQueryable<T>` / `IMapper` (`../Standards/testing.md`).
- [ ] No `Assert.NotNull(x); Assert.NotNull(x);` filler or tautological assertions.
- [ ] Integration tests against a real DB, not the in-memory provider.

If the AI says "the build passes," verify locally. AI agents have a habit of declaring victory mid-stream.

---

## Migrations

- [ ] No existing migration file was edited. AI tools occasionally "fix a typo" in a prior migration — that is forbidden (`../Claude/09-forbidden-actions.md`, `../Setup/migration-guide.md`).
- [ ] One new migration, named `{PascalCaseDescription}` without a timestamp.
- [ ] `Down()` exists and reverses `Up()`.
- [ ] No raw SQL for schema changes; migration builder APIs only.

---

## Comments and docstrings

AI tools love to over-comment. Verify:

- [ ] Comments explain the **why** of non-obvious decisions, not the **what** (`../CLAUDE.md` § Doing tasks).
- [ ] No multi-paragraph docstrings on simple methods.
- [ ] No comments referencing the ticket number, the AI tool, or the prompt that generated the code.
- [ ] No `// TODO: revisit later` left in the diff.

---

## Definition-of-done parity

Run through `../Claude/11-definition-of-done.md` regardless of who authored the code, but verify these AI-prone items explicitly:

- [ ] `dotnet build` passes locally — no new warnings.
- [ ] DI registrations exist for every new service / repository (it's easy for an agent to add the class but forget the registration).
- [ ] Controller returns DTOs, not entities.
- [ ] AutoMapper mappings live in `MappingProfile`, not as inline `Mapper.Map<>(...)` configurations scattered through services.

---

## Trust-but-verify mantra

A summary from an AI agent ("I added X and ran the tests") describes intent, not outcome. Always check the actual diff and re-run the relevant commands. Do not approve based on the PR description alone.

---

## See also

- `code-review-checklist.md` — the base review checklist (apply both)
- `../Claude/02-ai-operating-model.md` — what AI agents may do autonomously
- `../Claude/09-forbidden-actions.md` — hard stops
- `../Standards/ef-core.md` — eager-vs-lazy loading rule
- `../Standards/error-handling.md` — typed-exception map
