# Test Run Guide

How to execute tests in this solution. Test rules and what to test live in `../Claude/07-testing-rules.md` and `../Standards/testing.md` — this document is purely operational.

> **Current state:** No test projects exist in the solution yet. The first test project should land under one of the names below. Until then, validate via `dotnet build` and manual API exercise (see `local-development.md` § Smoke-test the API).

---

## Expected test projects

| Project | Lives under | Purpose |
|---|---|---|
| `Cefalo.AttendanceManagement.Services.Tests` | `Tests/` | xUnit unit tests for service-layer business rules |
| `Cefalo.AttendanceManagement.Repositories.Tests` | `Tests/` | xUnit tests for non-trivial repository queries (real EF context) |
| `Cefalo.AttendanceManagement.Api.IntegrationTests` | `Tests/` | xUnit integration tests through `WebApplicationFactory<Startup>` against a real SQL Server |

When the first test project lands it must be added to `Cefalo.AttendanceManagement.sln`:
```bash
dotnet sln add Tests/Cefalo.AttendanceManagement.Services.Tests/Cefalo.AttendanceManagement.Services.Tests.csproj
```

---

## Run all tests

```bash
dotnet test
```

This restores, builds, and executes every test project in the solution. Run from the repo root.

### Useful flags

| Flag | When |
|---|---|
| `--logger "console;verbosity=detailed"` | Print each test name as it runs |
| `--filter "FullyQualifiedName~LeaveApplication"` | Subset by name match |
| `--filter "Category=Integration"` | Subset by `[Trait("Category", "Integration")]` |
| `--collect:"XPlat Code Coverage"` | Emit a `coverage.cobertura.xml` per project |
| `--no-build` | Skip rebuild (after a previous successful `dotnet test`) |

### Run a single test project

```bash
dotnet test Tests/Cefalo.AttendanceManagement.Services.Tests
```

### Run a single test method

```bash
dotnet test --filter "FullyQualifiedName=Cefalo.AttendanceManagement.Services.Tests.LeaveApplicationServiceTests.ApproveLeaveApplicationAsync_WhenBalanceInsufficient_ThrowsBadRequestException"
```

---

## Database for integration / repository tests

- Integration tests run against a **real** SQL Server. Do not use the EF in-memory provider — see `../Standards/testing.md` § Database.
- Connection string for tests comes from `Api/Cefalo.AttendanceManagement.Api/appsettings.test.json`. Override via env var (`ASPNETCORE_ENVIRONMENT=Test`) or directly in the test fixture.
- Each test class either:
  - Spins up a fresh database, **or**
  - Wraps each test in a `TransactionScope` that rolls back in `DisposeAsync`. The latter is cheaper and is the default pattern.
- Migrations run as part of test bootstrap. Do not seed via raw SQL — seed via the same `DbContext` the SUT uses.

### Containerised SQL for tests
The simplest setup is the `DockerCompose/` MSSQL container with the `onlydatabase` profile:

```bash
DockerCompose/compose-up-win.bat   # or compose-up-linux.sh
```

Then point `appsettings.test.json` at `localhost,1433` with the `.env` SA password. See `database-setup.md`.

---

## Watch mode (dev loop)

```bash
dotnet watch test --project Tests/Cefalo.AttendanceManagement.Services.Tests
```

Re-runs the tests on file save. Pair with a focused `--filter` so the loop stays under a few seconds.

---

## CI

CI runs `dotnet build` followed by `dotnet test` on every PR (target branch `Dev`). A failing build or any failing test blocks merge. Treat warnings as build failures going forward — the Definition of Done says no new warnings (`../Claude/11-definition-of-done.md`).

---

## What to test (recap)

The full rules are in `../Standards/testing.md`. Quick recap:

- **Service layer:** business rules, status transitions, balance/eligibility, the typed-exception throws (`BadRequestException`, `ForbiddenException`, `NotFoundPreConditionFailedException`).
- **Repository layer:** non-trivial queries only (multiple filters, complex joins, pagination boundaries). Skip simple CRUD.
- **API/integration:** route + auth + status code contract. `[Authorize(PolicyName.X)]` admits/denies the expected roles. The global exception middleware translates exceptions correctly.

What **not** to test: AutoMapper mappings in isolation, simple property getters, EF query-filter behaviour itself, generated migrations.

### Eager-loading reminder for tests
Lazy-loading proxies are not enabled. If a service test consumes an entity built from a real `DbContext`, navigation properties that weren't `Include`d will be `null`/empty — exactly like in production. Don't paper over this in tests by pre-populating navs in memory; the bug is the missing `Include` in the SUT. See `../Standards/ef-core.md` § Loading navigation properties.

---

## Forbidden test patterns

- Mocking `DbContext` or `IQueryable<T>`. Use a real EF stack against a real DB.
- Mocking `IMapper`. Run `MappingProfile` for real — see `../Standards/automapper.md`.
- Sharing mutable state between tests via static fields.
- `Thread.Sleep` waits. Use deterministic waits (mock the clock if needed).
- `async void` test methods.

---

## See also

- `../Standards/testing.md` — what to test, how to structure, anti-patterns
- `../Claude/07-testing-rules.md` — the canonical testing rules
- `database-setup.md` — getting a real SQL Server up for integration tests
- `local-development.md` — smoke-testing the API by hand until tests exist
