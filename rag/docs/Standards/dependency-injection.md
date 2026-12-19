# Dependency Injection

All services and repositories are registered through ASP.NET Core's built-in DI container. This document is the contract for adding or modifying registrations in this solution.

For the architecture overview see `../Architecture/overview.md`. For repository registration specifics see `repository-pattern.md`. For service layer conventions see `../Architecture/service-layer.md`.

---

## Where registrations live

All application-level service and repository registrations belong in one place:

```
Api/Cefalo.AttendanceManagement.Api/Configuration/AttendanceManagementDependencyConfiguration.cs
```

This file contains a single extension method — `AddAttendanceManagementServicesAndRepositories` — called from `Startup.ConfigureServices`. Cross-cutting concerns (auth, CORS, logging, EF contexts, MassTransit) each have their own `Configuration/*.cs` file; do not mix them into `AttendanceManagementDependencyConfiguration`.

The sync service has a parallel file:

```
SyncServices/Cefalo.AttendanceSyncService/Configuration/AttendanceSyncServiceDependencyConfiguration.cs
```

---

## Lifetime rules

| Lifetime | When to use |
|---|---|
| `AddScoped` | **Default for everything** — services, repositories, DbContext wrappers, email services. Scoped lifetime matches the HTTP request boundary and ensures a single `DbContext` instance is shared across all repositories in the same request. |
| `AddSingleton` | Only for stateless, thread-safe infrastructure that is expensive to construct (e.g. a configured HTTP client factory, an in-memory cache). Must be explicitly justified with a comment. |
| `AddTransient` | Avoid. Transient lifetimes break the shared `DbContext` assumption and can cause context disposal issues within a single request. |

**Default to `AddScoped`.** If you think you need `AddSingleton` or `AddTransient`, re-read the rule above and confirm it applies.

---

## Registration pattern

Register the interface against the concrete implementation. Never register the concrete class directly:

```csharp
// correct
services.AddScoped<ILeaveApplicationRepository, LeaveApplicationRepository>();
services.AddScoped<ILeaveApplicationService, LeaveApplicationService>();

// wrong — exposes the concrete type to consumers
services.AddScoped<LeaveApplicationService>();
```

Register in interface/implementation pairs, repository first, then service:

```csharp
services.AddScoped<IFooRepository, FooRepository>();
services.AddScoped<IFooService, FooService>();
```

---

## Factory registrations (sync service only)

The sync service partially wires some services that have dependencies the background host does not provide (e.g. `IHttpContextAccessor`). In those cases use the factory overload and pass `null` for unused constructor parameters:

```csharp
services.AddScoped<IUserService>(sp =>
{
    var mapper = sp.GetRequiredService<IMapper>();
    var userRepo = sp.GetRequiredService<IUserRepository>();
    return new UserService(mapper, null, userRepo, null, null, null, null, null);
});
```

Keep factory registrations confined to the sync service configuration. In the API, all constructor dependencies should be resolvable from the container — if a service has a dependency that cannot be registered, that is a design smell.

---

## Adding a new service or repository

1. Create the interface and implementation following the layer conventions (`repository-pattern.md`, `../Architecture/service-layer.md`).
2. Open `AttendanceManagementDependencyConfiguration.cs`.
3. Add the pair in alphabetical order within the relevant group (email services, repositories, services):
   ```csharp
   services.AddScoped<IFooRepository, FooRepository>();
   services.AddScoped<IFooService, FooService>();
   ```
4. Run `dotnet build` — a missing registration shows up as a runtime exception, not a compile error, so build and smoke-test the affected endpoint.

---

## What not to do

- Do not register a concrete class without an interface.
- Do not use `AddTransient` for repositories or services.
- Do not call `services.BuildServiceProvider()` inside a registration — this creates a second container and breaks scoped lifetimes.
- Do not register the same interface twice. The last registration wins silently, which hides bugs. If you see a duplicate, remove it.
- Do not add business logic or configuration parsing inside a factory lambda — keep them to minimal constructor wiring.
- Do not reference `AttendanceManagementDependencyConfiguration` from any layer other than the API startup.

---

## DbContext registration

DbContexts are registered separately in `AttendanceManagementContextConfiguration.cs`, not in the dependency configuration file. Do not re-register them in `AttendanceManagementDependencyConfiguration`. The scoped `IAttendanceManagementDbContext` and `IUNISContext` wrappers are registered in `AttendanceManagementDependencyConfiguration` because they are application-level contracts, not infrastructure setup:

```csharp
services.AddScoped<IAttendanceManagementDbContext, AttendanceManagementContext>();
services.AddScoped<IUNISContext, UNISContext>();
```

---

## See also

- `repository-pattern.md` — repository interface and registration conventions.
- `../Architecture/service-layer.md` — service layer rules and constructor injection guidelines.
- `unit-of-work.md` — why a single scoped `DbContext` is the unit of work and how transactions are handled.
- `../Core/04-architecture-rules.md` — layer boundary rules that govern what can depend on what.
