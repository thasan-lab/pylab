# AttendanceSource / UNIS Stack

Documents the read-only integration with the UNIS biometric attendance system. For the high-level dependency map see `overview.md`.

---

## What UNIS is

UNIS is an external biometric attendance system that maintains its own database of users and time-entry records. This codebase does **not** write to UNIS — it only reads from it. The data flows in one direction: UNIS → `AttendanceSourceService` → main application (via the sync service or direct API calls).

---

## Project breakdown

### Cefalo.AttendanceSource.UNISDomainModel

Raw EF entity models that map directly to the UNIS database schema. These are the shapes of the tables as they exist in the UNIS system — this project does not own the schema.

| File | Description |
|---|---|
| `UNISModels/TUser.cs` | UNIS user record |
| `UNISModels/TEnter.cs` | Biometric time-entry record |
| `UNISModels/THistoryUser.cs` | Historical user data |
| `UNISModels/TEmploye.cs` | Employee record |
| `UNISModels/TAuditServer.cs` | UNIS audit log |
| `UNISModels/TPasswdHistory.cs` | Password history (UNIS-internal) |
| `UNISModels/IUserCard.cs` | Interface for card-based identification |
| `UNISModels/IUserFinger.cs` | Interface for fingerprint identification |

Do not add business logic or application-specific properties here. These classes mirror the external schema.

---

### Cefalo.AttendanceSource.DomainModel

Mapped domain models used internally by the `AttendanceSource` layer. These are the application's own representation of UNIS data, decoupled from the raw schema.

| File | Description |
|---|---|
| `TbUser.cs` | Application-facing user model sourced from UNIS |
| `TbTaResult.cs` | Processed attendance result |
| `TbEventLog.cs` | Event log entry |
| `TbUserCustomfield.cs` | Custom field metadata |
| `TbUserCustominfo.cs` | Custom field values per user |

---

### Cefalo.AttendanceSource.DataTransferObject

DTOs for data transferred from the UNIS layer into the main application.

| File | Description |
|---|---|
| `TUserDto.cs` | DTO representing a UNIS user, consumed by services in the main stack |

---

### Cefalo.AttendanceSource.DB

Read-only EF Core context for the UNIS database.

| File | Contents |
|---|---|
| `UNISContext.cs` | `DbContext` scoped to the UNIS database. All `DbSet<T>` properties here are read-only by convention. |
| `IUNISContext.cs` | Interface used by repositories and the sync service for testability. |
| `Configurations/` | EF entity configurations that map `UNISDomainModel` entities to the UNIS schema columns. |

**Never add write operations through this context.** Any data that originates from UNIS and needs to persist in the main database must go through the sync service and be written via `AttendanceManagementContext`.

---

### Cefalo.AttendanceSource.Repository

Repositories scoped to the UNIS context. Follows the same structural conventions as the main repository layer but is entirely read-only.

| File | Contents |
|---|---|
| `IAttendanceSourceRepository.cs` | Generic read-only repository contract for UNIS entities. |
| `AttendanceSourceBaseRepository.cs` | Base implementation with `AsNoTracking` reads. No write methods. |
| `TUser/TUserRepository.cs` | Queries UNIS user records (`TbUser`). |
| `TEnter/TEnterRepository.cs` | Queries biometric time-entry records (`TEnter`). |

---

### Cefalo.AttendanceSource.Service

The bridge between the UNIS data layer and the rest of the application.

| File | Contents |
|---|---|
| `IAttendanceSourceService.cs` | Service contract consumed by `AttendanceService` and the sync service. |
| `AttendanceSourceService.cs` | Implementation — reads from `TUserRepository` and `TEnterRepository`, maps to application models, applies business-level transformations (e.g. computing check-in/check-out from raw swipe events). |
| `Mapping/` | AutoMapper profile (`AttendanceSourceMappingProfile`) for UNIS entity → application model mappings. Registered separately from the main `MappingProfile`. |
| `Enum/` | UNIS-specific enums. |
| `Extensions/` | Service-level extension methods scoped to the UNIS domain. |

This service is registered as `AddScoped<IAttendanceSourceService, AttendanceSourceService>()` in both `AttendanceManagementDependencyConfiguration` (API) and `AttendanceSyncServiceDependencyConfiguration` (sync service).

---

## Data flow summary

```
UNIS Database (external, read-only)
        │
        ▼
  UNISContext  ──────────────────────────────────────────────┐
        │                                                     │
  TUserRepository                                      TEnterRepository
        │                                                     │
        └──────────────────┬──────────────────────────────────┘
                           │
                  AttendanceSourceService
                           │
              ┌────────────┴────────────┐
              │                         │
       AttendanceService          SyncService
       (API — on-demand)     (background — periodic)
              │                         │
              ▼                         ▼
     API response DTOs       AttendanceManagementContext
                                  (writes to main DB)
```

---

## See also

- `overview.md` — full project map and dependency diagram
- `sync-service.md` — how the sync service consumes this stack on a schedule
- `attendance-management.md` — the main application stack
