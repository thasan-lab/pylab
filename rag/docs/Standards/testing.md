# Testing Standards

This document is the rulebook for tests in the `attendance-app-backend` solution. It mirrors the rules in `../Claude/07-testing-rules.md` and adds layer-specific guidance.

> **Current state:** No test projects exist in this repository yet. When the first one is introduced, follow the structure below. Until then, validate changes via `dotnet build` and manual API exercise.

---

## Test projects

| Project | Purpose |
|---|---|
| `Cefalo.AttendanceManagement.Services.Tests` | Unit tests for the service layer |
| `Cefalo.AttendanceManagement.Repositories.Tests` | Unit/integration tests for repositories that own non-trivial query logic |
| `Cefalo.AttendanceManagement.Api.IntegrationTests` | End-to-end API tests through `WebApplicationFactory` against a real database |

Naming follows `<TargetProject>.Tests` for unit tests and `<TargetProject>.IntegrationTests` for the integration suite.

---

## Framework and tooling

- **xUnit** for the test runner.
- **Moq** (or `NSubstitute`, whichever the first test project picks) for mocking dependencies in unit tests.
- **FluentAssertions** is acceptable for readability; vanilla `Assert.Equal` is also fine. Pick one per project, do not mix.
- **`Microsoft.AspNetCore.Mvc.Testing.WebApplicationFactory<TStartup>`** for integration tests.
- **Real SQL Server** for integration tests — see § Database below. Do not use the EF in-memory provider; it does not enforce relational constraints, query filters, or migrations the way SQL Server does.
- **AutoFixture** is acceptable for test-data generation but not required.

Do not introduce a new mocking or assertion library beyond the ones the first test project picks. Adding a NuGet package requires user approval per `../Claude/09-forbidden-actions.md`.

---

## What to test

### Service layer (the primary unit-test target)

- Business rules — eligibility, balance computation, status transitions.
- Authorisation logic that lives in services (rules a `[Authorize(PolicyName.X)]` cannot express).
- Orchestration sequences — repository calls, transaction boundaries, event publishing order (persist → commit → publish, never the other way around).
- Error paths — that the right typed exception is thrown for the right input.

Mock:
- Repositories (the interfaces, not concrete classes).
- External clients: `IPublisher<TEvent>`, `IEmailSenderService`, Google auth client, file/zip helpers.
- `IMapper` is **not** mocked — real `MappingProfile` runs in tests via:
  ```csharp
  var config = new MapperConfiguration(c => c.AddProfile<MappingProfile>());
  var mapper = config.CreateMapper();
  ```
  Mapping is part of the service's behaviour. Mocking `IMapper` lets shape bugs through.

### Repository layer

Test repositories **only** when they contain non-trivial query logic — multiple filters, complex joins, projections, pagination boundaries. Examples worth testing:

- `LeaveApplicationRepository.GetAllByFilterAsQueryable` — date-overlap predicate is fiddly.
- `UserRepository` — global query filter behaviour around `IsDeleted`.

Skip:

- Plain CRUD (`AddAsync`, `UpdateAsync`, `RemoveAsync`) — that is framework code, the base classes already enforce `AsNoTracking()` and audit log stamps.
- `GetByIdAsync` with a single-`Include` chain — covered by the integration suite.

Repository tests run against a **real** EF Core context, not a mock. See § Database below.

### API/Integration layer

Cover controllers via integration tests, not unit tests. The goals:

- A request with the right shape and JWT reaches the right service method.
- The HTTP status code and response body match the documented contract.
- Authorisation policies admit/deny the expected roles.
- The global exception middleware translates each typed exception correctly (400/403/404/412/500).
- DTO-level data annotations actually reject invalid input (auto-400).

Run integration tests against a real SQL Server (containerised in CI, local SQL on the dev box). Do **not** mock the `DbContext` or repositories in integration tests — that defeats the point.

### What not to test

- AutoMapper mappings as a unit (no `Mapper.Map<X>(...)` round-trip tests). Mappings are exercised through the services that use them. If something is wrong with a map, a service test will catch it.
- Simple property getters/setters on entities or DTOs.
- Built-in EF Core query filter behaviour (e.g., that `IsDeleted` filters work) — that is framework responsibility. Test the integration of *your* code with the filter, not the filter itself.
- Generated migrations.

---

## Test naming

Format: `{MethodName}_{Scenario}_{ExpectedOutcome}`.

```
ApproveLeaveApplicationAsync_WhenBalanceInsufficient_ThrowsBadRequestException
GetAllByFilterAsQueryable_WhenDateRangeOverlapsApplication_IncludesIt
CreateAsync_AsHrApplyingForAnotherUser_PersistsForThatUser
```

Use the same case-style for files (`LeaveApplicationServiceTests.cs`).

---

## Arrange-Act-Assert

Every test follows AAA with visible separation (blank lines or comments). Don't share mutable state between tests via static fields or class fixtures unless the fixture is read-only by construction.

```csharp
[Fact]
public async Task ApproveLeaveApplicationAsync_WhenBalanceInsufficient_ThrowsBadRequestException()
{
    // Arrange
    var repo = new Mock<ILeaveApplicationRepository>();
    var balance = new Mock<ILeaveBalanceService>();
    repo.Setup(r => r.GetByIdAsync(1)).ReturnsAsync(new LeaveApplication { /* ... */ });
    balance.Setup(b => b.HasEnoughAsync(It.IsAny<int>(), It.IsAny<LeaveType>(), It.IsAny<decimal>()))
           .ReturnsAsync(false);
    var sut = new LeaveApplicationService(_mapper, repo.Object, /* ... */);

    // Act
    Func<Task> act = () => sut.ApproveAsync(1, _approver);

    // Assert
    await act.Should().ThrowAsync<BadRequestException>();
}
```

---

## Database for integration / repository tests

- Each test class gets a fresh database, or the same database with a transaction rolled back per test. The cheap default is **transaction-per-test**: open a `TransactionScope` in `IAsyncLifetime.InitializeAsync`, dispose it without `Complete()` in `DisposeAsync`.
- Migrations run as part of test bootstrap. Do not seed via raw SQL — seed via the same `DbContext` the SUT uses.
- Connection string for tests comes from `appsettings.test.json` (already wired into the appsettings ladder). Never reuse the dev or prod connection string for tests.
- Cross-context (UNIS) tests are out of scope unless and until that surface grows write operations — which it must not (see `ef-core.md`).

---

## Mocking guidance

- Mock at the **interface** boundary (`ILeaveApplicationRepository`, `IPublisher<TEvent>`, `IEmailSenderService`). Never mock concrete classes.
- One mock per dependency. Re-using a single Mock-builder helper across many tests trades clarity for keystrokes — usually a bad trade.
- Verify the **important** interactions, not every call:
  - Persist before publish: `repo.Verify(r => r.UpdateAsync(...), Times.Once);` then `publisher.Verify(p => p.PublishAsync(...), Times.Once);` — order verified by the call sequence.
  - Authorisation enforced: assert the expected exception, not "the repo was not called".

---

## Async tests

- Tests are `public async Task` — never `async void`.
- For exception assertions on async methods use `await act.Should().ThrowAsync<T>()` (FluentAssertions) or `await Assert.ThrowsAsync<T>(act)` (xUnit native).
- `CancellationToken.None` is fine in tests. Do not introduce timeouts unless the SUT under test exercises cancellation.

---

## Coverage

- No hard coverage threshold today. Aim for behavioural coverage of business rules, not line coverage.
- New service methods should ship with at least one test for the happy path and one for each typed-exception throw.
- Integration tests cover the realistic surface — favour adding an integration test over splitting a service into ten unit tests with deep mocks.

---

## Anti-patterns

- **Testing private methods.** If a private method needs a dedicated test, it probably wants to be a separate type.
- **Mocking `DbContext` or `IQueryable`**. Use the real EF Core stack against a real database. Mocking `Where`/`Include` chains never matches what EF actually generates.
- **Tests that assert against AutoMapper output by listing every property.** Use a focused assertion (`dto.UserName.Should().Be(entity.User.Name)`).
- **Sharing state between tests** via static collections. Each test arranges its own data.
- **`Thread.Sleep` waits.** Use deterministic waits (mock the clock if needed) or restructure the SUT.

---

## See also

- `../Claude/07-testing-rules.md` — the canonical testing rules.
- `repository-pattern.md` — what repositories should expose for tests to compose against.
- `error-handling.md` — exception types every service test will assert against.
- `automapper.md` — why mapping should not be unit-tested in isolation.
