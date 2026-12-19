# Sync Service

Documents the `Cefalo.AttendanceSyncService` background worker. For the full solution map see `overview.md`.

---

## What it does

The sync service is a .NET Worker Service that runs as a long-lived background process. It periodically polls the UNIS biometric system for new attendance records and writes them into the main `AttendanceManagement` database. It is the only process that writes UNIS-sourced data into the main schema.

It does not expose any HTTP endpoints.

---

## Project structure

| File / Folder | Contents |
|---|---|
| `AttendanceDataSyncService.cs` | The `BackgroundService` host. Creates a DI scope per execution cycle and delegates work to `IServiceHelper`. |
| `Helpers/ServiceHelper.cs` | Orchestrates the sync loop — resolves services from the scope, determines the time window to sync, and calls `IAttendanceService` methods. Tracks `PreviousDataCheckedOn` to avoid re-processing already-synced records. |
| `Helpers/TimerHelper.cs` | Interval and scheduling utilities used by `ServiceHelper`. |
| `Configuration/AttendanceSyncServiceDependencyConfiguration.cs` | DI registrations for the sync service. See below. |
| `Model/` | Configuration POCOs (e.g. `AttendanceSyncServiceSettings`) bound from `appsettings.json`. |
| `Exceptions/` | Sync-specific exception types. |
| `Program.cs` | Host builder entry point — wires Serilog, configuration, and calls `AddAttendanceSyncServiceDependency`. |

---

## Execution model

`AttendanceDataSyncService` inherits `BackgroundService` and overrides `ExecuteAsync`. On each run it:

1. Creates a new DI scope via `IServiceScopeFactory`.
2. Resolves `IServiceHelper` from the scope.
3. Calls `DoWorkAsync`, which runs a `while (!stoppingToken.IsCancellationRequested)` loop.
4. Inside the loop, `ServiceHelper` computes the sync window, fetches UNIS records via `IAttendanceSourceService`, and persists them via `IAttendanceService`.
5. Any unhandled exception is caught at the `AttendanceDataSyncService` level and logged via Serilog — the service continues running.

The sync interval and look-back window are controlled by `AttendanceSyncServiceSettings` in `appsettings.json`.

---

## Dependency injection

The sync service reuses services and repositories from the main stack but does **not** use `AttendanceManagementDependencyConfiguration`. It has its own `AttendanceSyncServiceDependencyConfiguration` because:

- It only needs a subset of the main stack's registrations.
- Some services have constructor dependencies (e.g. `IHttpContextAccessor`, email services) that are not meaningful in a background worker context — those are passed as `null` via factory registrations.

### Factory registrations

Where a service has dependencies unavailable in the background worker, the factory overload is used:

```csharp
services.AddScoped<IUserService>(sp =>
{
    var mapper = sp.GetRequiredService<IMapper>();
    var userRepo = sp.GetRequiredService<IUserRepository>();
    return new UserService(mapper, null, userRepo, null, null, null, null, null);
});

services.AddScoped<IAttendanceService>(sp =>
{
    var mapper = sp.GetRequiredService<IMapper>();
    var attendanceRepo = sp.GetRequiredService<IAttendanceRepository>();
    var userService = sp.GetRequiredService<IUserService>();
    var officeTimingService = sp.GetRequiredService<IOfficeTimingService>();
    var attendanceSourceService = sp.GetRequiredService<IAttendanceSourceService>();
    var workingDayService = sp.GetRequiredService<IWorkingDaysAndMonthCalculationService>();
    return new AttendanceService(mapper, attendanceRepo, userService, null, null, null, null,
        officeTimingService, null, null, attendanceSourceService, null, null, workingDayService, null);
});
```

The `null` arguments correspond to service dependencies (email senders, HTTP context, etc.) that the sync service never exercises. If those code paths are reached at runtime it will throw — do not extend the sync service to call methods that depend on those nulled-out services.

---

## Configuration

`AttendanceSyncServiceSettings` is bound from `appsettings.json` and registered as `IOptions<AttendanceSyncServiceSettings>`. It controls:

- The polling interval (how often the sync loop wakes up).
- The look-back window (how far back to re-check for missed records).

Do not read `IConfiguration` directly inside `ServiceHelper` or `AttendanceDataSyncService` — use the bound settings POCO.

---

## What it does not do

- It does not expose any API endpoints.
- It does not write to the UNIS database.
- It does not send emails or publish Kafka events.
- It does not run database migrations — `AttendanceManagementContext` migrations are applied by the API on startup (when `MigrateDatabaseOnStartup` is enabled).

---

## See also

- `overview.md` — full solution map
- `attendance-source.md` — the UNIS stack this service consumes
- `attendance-management.md` — the main stack whose services this reuses
- `../Standards/dependency-injection.md` — DI rules, including factory registration guidance
