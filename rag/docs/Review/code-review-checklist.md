# Code Review Checklist

Use this when reviewing a PR against `Dev`. Skip checks that don't apply to the diff. Source-of-truth rules live in `../Claude/` and `../Standards/` — this is a reviewer's quick reference, not a re-derivation.

> AI-assisted PRs have an additional checklist: `ai-generated-pr-checklist.md`. Use both when reviewing those.
>
> The author should already have filled in `.github/pull_request_template.md` and ticked the author checklist there. Confirm that as your first step.

---

## Before reading the diff

- [ ] PR targets `Dev` (never `master`).
- [ ] Branch name follows `feat/`, `fix/`, or `hotfix/CFAA-XXXX-short-description` (`../Claude/03-development-workflow.md`).
- [ ] PR description includes **what**, **why**, **how to test**, and the Jira link (`../Claude/08-pr-rules.md`).
- [ ] Diff is reviewable — under ~500 lines of non-generated code, one concern. If not, ask the author to split.
- [ ] Branch is up to date with `Dev`. If not, ask for a rebase before deep review.
- [ ] CI is green. If red, the author should fix before review effort goes in.

---

## Code-level

### Naming, async, language conventions
- [ ] All new async methods end with `Async`.
- [ ] All new private injected fields use `_camelCase`. No new `this.fieldName` style.
- [ ] One class per file; filename matches the type.
- [ ] No `.Result` / `.Wait()` / `.GetAwaiter().GetResult()` in services or repositories.
- [ ] No `ConfigureAwait(false)` in service or repository code.
- [ ] No null guards on `[Required]` DTO fields inside services (the `[ApiController]` filter already rejected the request).

Source: `../Standards/csharp.md`, `../Claude/05-coding-standards.md`.

### Exception handling
- [ ] Services throw typed exceptions (`BadRequestException` / `ForbiddenException` / `NotFoundPreConditionFailedException`) — never return `null`/`false` for error states.
- [ ] No `try/catch` in controllers.
- [ ] No `try/catch` that swallows an exception and returns a sentinel value (in any layer except infra-adjacent code that must log-and-recover).
- [ ] No bare `throw new Exception(...)` for domain errors.

Source: `../Standards/error-handling.md`.

### Validation
- [ ] DTO data annotations cover all input-shape rules (`[Required]`, `[MaxLength]`, `[EnumDataType]`, `[DateMoreThan]`).
- [ ] Business validation lives in the service, not the controller.
- [ ] No FluentValidation introduced.

Source: `../Standards/validation.md`.

### Logging
- [ ] Structured templates, not interpolated strings (`Logger.Information("Approved {leaveId} for {userId}", id, userId)`).
- [ ] No `Console.WriteLine` in request-path code.
- [ ] No full DTOs at `Information`. Ids and counts only.

Source: `../Standards/csharp.md` § Logging.

---

## Architecture

- [ ] API → Services → Repositories → DB. The PR doesn't violate dependency direction.
- [ ] No domain entities returned from controllers — DTOs only.
- [ ] No business logic in repositories (eligibility checks, status transitions, balance math).
- [ ] AutoMapper mappings live in `Services/Mapping/MappingProfile.cs`, organised in a `Create<Domain>Maps()` method.
- [ ] New services and repositories registered as `AddScoped<I..., ...>()` in `AttendanceManagementDependencyConfiguration`.

Source: `../Claude/04-architecture-rules.md`, `../Standards/repository-pattern.md`, `../Standards/automapper.md`.

---

## EF Core / database

- [ ] Read queries call `AsNoTracking()` (custom queries, not just base methods).
- [ ] No reliance on lazy loading. Every navigation property used downstream is loaded via `.Include()` / `.ThenInclude()`.
  - Lazy-loading proxies are **not** enabled here. `virtual` nav properties without an explicit `Include` return `null` / empty silently — a missing include is a correctness bug, not a perf bug. (`../Standards/ef-core.md` § Loading navigation properties.)
- [ ] Filtered includes used when only a subset of a related collection is needed.
- [ ] `AsSplitQuery()` considered for queries with multiple parallel collection includes.
- [ ] Heavy reads project to a small DTO (`Select` or `ProjectTo<TDto>`) instead of `Include`-and-map.
- [ ] `IQueryable<T>`-returning repository methods are synchronous and named `*AsQueryable`.
- [ ] `User` global query filter respected; any `IgnoreQueryFilters()` is justified by a comment.

### Migrations
- [ ] If schema changed, exactly one new migration exists with a `{PascalCaseDescription}` name.
- [ ] No existing migration files modified.
- [ ] `Down()` reverses `Up()` correctly.
- [ ] FK delete behaviour is `Restrict` unless a comment explains the cascade.
- [ ] No raw SQL for schema changes (`Sql("...")`); migration builder APIs only.
- [ ] Default values for new non-null columns make sense for existing rows.

Source: `../Claude/06-database-rules.md`, `../Setup/migration-guide.md`, `../Standards/ef-core.md`.

---

## API / controllers

- [ ] New controller inherits `AttendanceManagementControllerBase`.
- [ ] Class-level `[Route("api/[controller]")]`; per-action HTTP-verb attributes with relative templates.
- [ ] No `[ProducesResponseType]` per action — the API convention covers them.
- [ ] List endpoints use `PagedList<T>` and the base `Ok<T>(PagedList<T>)` overload.
- [ ] Action names use `Get` / `GetAll` / `Create` / `Update` / `Delete` prefixes so the API convention picks the right status codes.

Source: `../Standards/api-design.md`.

---

## Authorization & security

- [ ] Every new endpoint has the appropriate `[Authorize(PolicyName.X)]` (or `[ApiKeyAuthFilter]` for `api/External/`).
- [ ] No hardcoded role values or claim strings; only `PolicyName` constants.
- [ ] No `[AllowAnonymous]` on anything other than auth endpoints.
- [ ] No secrets, passwords, API keys, or connection strings in committed files (including `appsettings.dev.json` / `appsettings.prod.json`).
- [ ] No user-input concatenated into SQL (raw SQL is rare here; if present, parameterised).
- [ ] No internal exception details surfaced beyond the `ProblemDetailDto` shape.

Source: `../Standards/authorization.md`, `../Claude/09-forbidden-actions.md`.

---

## Testing

- [ ] If a test project exists for the changed layer, new logic has corresponding tests.
- [ ] Service tests cover the happy path **and** every typed-exception throw.
- [ ] No mocked `DbContext` / `IQueryable<T>` / `IMapper`.
- [ ] Test names follow `{MethodName}_{Scenario}_{ExpectedOutcome}`.

Source: `../Standards/testing.md`.

---

## Performance

- [ ] List endpoints paginate. No unbounded `List<T>` returns.
- [ ] No `SaveChangesAsync` inside a `foreach` loop; batch and save once.
- [ ] No external I/O (Kafka publish, HTTP, file write) inside an open DB transaction.
- [ ] Domain events publish **after** `CommitAsync`, never inside the transaction.
- [ ] Long-running work (large exports, year-end carry-forward, sync) is enqueued via Hangfire, not blocking the HTTP request.

Source: `../Claude/10-performance-guidelines.md`, `../Standards/unit-of-work.md`.

---

## Diff hygiene

- [ ] No commented-out code, debug `Console.WriteLine`, or stray `TODO` comments.
- [ ] No unrelated formatting changes that bloat the diff.
- [ ] No new NuGet packages without prior team agreement (`../Claude/09-forbidden-actions.md`).
- [ ] No `*.user`, `bin/`, `obj/`, or local-only files committed.

---

## Definition of Done

Before approving, confirm the author ticked every relevant box in `../Claude/11-definition-of-done.md`. The DoD is the canonical "shippable" gate.

---

## See also

- `ai-generated-pr-checklist.md` — additional checks for AI-assisted PRs
- `release-checklist.md` — what runs at release time
- `../Claude/08-pr-rules.md` — PR shape and process rules
- `../Claude/11-definition-of-done.md` — the canonical "ready to merge" list
