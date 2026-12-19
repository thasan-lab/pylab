# ADR-0001: Layered architecture with a separated DomainModel project

- **Status:** Accepted
- **Date:** 2024-01-01 *(documented retroactively — predates this ADR file)*
- **Deciders:** Initial backend team
- **Tags:** architecture, project-structure

## Context

The HR Portal Backend has multiple concerns that need to be cleanly separated:

- HTTP / API surface
- Business logic (leave eligibility, balance calculations, approval flows)
- Data access (EF Core, two SQL Server databases)
- Domain entities shared across all of the above
- Cross-cutting infrastructure (Kafka messaging, Hangfire jobs, email)

We needed a project layout that:

1. Prevents the API project from reaching directly into EF Core — controllers were getting fat in earlier prototypes.
2. Keeps the domain model stable and dependency-free, so it can be referenced by every other project without creating cycles.
3. Lets us test business logic in isolation from EF Core and ASP.NET Core.
4. Is approachable for new .NET engineers without a heavy education tax.

The codebase also integrates with a legacy SQL Server system (UNIS) via a separate read-only `DbContext`, which we wanted to keep visibly distinct from the main DB.

## Decision

We use a **layered architecture** with the following project breakdown and dependency direction:

```
API ──► Services ──► Repositories ──► DB (EF Core)
                                       │
                                       ▼
                                   DomainModel ◄── DTOs ◄── Common
```

Concretely:

- `DomainModel` projects have **no dependencies** on any other project in the solution. They are the stable core.
- `Repositories` and `DB` projects own data access; nothing above the Services layer references them.
- `Services` host business logic and orchestration. Controllers do not.
- `API` references Services only.
- Cross-cutting projects (`Common`, `MessageBroker`, `DataTransferObjects`) are leaves — referenced by others, depending on as little as possible.
- A second pair of `Cefalo.AttendanceSource.*` projects mirrors the same shape for the read-only UNIS context.

We do **not** practice strict onion architecture. In strict onion, repository *interfaces* would live alongside the domain (in the inner ring) and the EF Core implementation in the outer ring would depend inward. In our codebase, repository interfaces and implementations both live in the Repositories project. We accepted the looser shape because:

- The codebase is not swapping persistence engines, ever. The flexibility strict onion buys is not exercised.
- Co-locating interface and implementation reduces friction when adding a new repository — one folder, two files, done.

## Consequences

### What this gets us

- **Clear boundaries.** A controller cannot accidentally call `_context.LeaveApplications` because the `DB` project isn't referenced from `API`. The compiler enforces it.
- **Stable domain.** `DomainModel` rarely changes shape, so cycles are impossible.
- **Testable services.** Business logic is reachable in unit tests by mocking repository interfaces — no EF Core, no HTTP.
- **Predictable file locations.** New engineers learn "controllers in API, business logic in Services, queries in Repositories" in their first day.
- **Mirrored structure for UNIS.** The legacy integration uses the same shape, which lowers the cognitive cost of working across both.

### What this costs us

- **Boilerplate.** Every domain has a controller, a service interface + impl, a repository interface + impl, plus DTO and AutoMapper entries. Adding a CRUD resource is several files.
- **Cross-project navigation.** Following a feature end-to-end means jumping projects. IDE "go to definition" handles this well, but reviewers often have to open more files.
- **DTO/entity mapping overhead.** AutoMapper hides some of it but mapping bugs do happen and are not always caught at compile time.
- **No dependency inversion at the persistence boundary.** Replacing EF Core would mean rewriting both the interface and implementation in the Repositories project — a hypothetical we accept.

## Alternatives considered

- **Strict onion architecture (Clean Architecture).** Repository interfaces in the domain layer, implementations in an outer "infrastructure" project depending inward. Rejected: the dependency-inversion benefit is theoretical for a system that will never swap its data store, and the extra project + reference shuffle costs more than it saves.
- **Vertical slice architecture (one folder per feature, no horizontal layers).** Rejected for this codebase because the team already had layered .NET muscle memory, the domain has heavy cross-feature shared logic (leave balances touched by many features), and we wanted easy reuse of base controller / base repository patterns.
- **Single-project monolith.** Rejected because nothing prevents an API class from grabbing a DbContext directly. We've seen this go badly in earlier projects.
- **Domain-Driven Design with aggregates and a richer domain layer.** Rejected as over-engineered for the current size and complexity of the HR domain. Entities are mostly anemic and it's working fine.

## Notes

- This ADR documents a decision that predates this file. Subsequent ADRs should be written in advance of the change, not retroactively.
- Closely related: there is no Unit of Work class — see `Docs/Architecture/unit-of-work.md`. Adding one would warrant a new ADR.
- Revisit if: we add a third storage backend, the domain logic grows complex enough that anemic entities become a maintenance burden, or we move to a service-per-bounded-context split.
