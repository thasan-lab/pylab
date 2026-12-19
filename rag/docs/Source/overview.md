# Source Overview

This document maps every project in the solution to its responsibility. For deep-dives on individual stacks see the sibling files in `Docs/Source/`.

---

## Two stacks

The solution is split into two independent stacks that share some projects:

| Stack | Purpose |
|---|---|
| **AttendanceManagement** | The main HR Portal — business logic, API, email, messaging |
| **AttendanceSource / UNIS** | Read-only integration with the UNIS biometric attendance system |

The two stacks are connected by `AttendanceSource.Service`, which is consumed by both the API and the sync service.

---

## Project map

### AttendanceManagement stack

| Project | Type | Responsibility |
|---|---|---|
| `Cefalo.AttendanceManagement.DomainModel` | Class library | Entity classes and the `BaseEntity` hierarchy |
| `Cefalo.AttendanceManagement.Common` | Class library | Shared utilities, enums, exceptions, filters, extensions — used by all layers |
| `Cefalo.AttendanceManagement.DB` | Class library | EF Core context, entity configurations, migrations |
| `Cefalo.AttendanceManagement.DataTransferObjects` | Class library | All request and response DTOs, organised by domain folder |
| `Cefalo.AttendanceManagement.Repositories` | Class library | Data access — base repository classes and all domain-specific repositories |
| `Cefalo.AttendanceManagement.Services` | Class library | Business logic, AutoMapper profile, export services |
| `Cefalo.AttendanceManagement.EmailService` | Class library | Email templates and per-domain email service implementations |
| `Cefalo.AttendanceManagement.MessageBroker` | Class library | Kafka publisher and event contracts |
| `Cefalo.AttendanceManagement.Api` | ASP.NET Core Web API | Controllers, startup, DI wiring, middleware, static file hosting |

### AttendanceSource / UNIS stack

| Project | Type | Responsibility |
|---|---|---|
| `Cefalo.AttendanceSource.UNISDomainModel` | Class library | Raw UNIS database entity models (interfaces and concrete EF entities) |
| `Cefalo.AttendanceSource.DomainModel` | Class library | Mapped UNIS models used internally (`TbUser`, `TbTaResult`, etc.) |
| `Cefalo.AttendanceSource.DataTransferObject` | Class library | DTOs for UNIS data (`TUserDto`) |
| `Cefalo.AttendanceSource.DB` | Class library | `UNISContext` — read-only EF Core context for the UNIS database |
| `Cefalo.AttendanceSource.Repository` | Class library | `AttendanceSourceBaseRepository`, `TUserRepository`, `TEnterRepository` |
| `Cefalo.AttendanceSource.Service` | Class library | `IAttendanceSourceService` — bridges UNIS data into the main app |

### Background services

| Project | Type | Responsibility |
|---|---|---|
| `Cefalo.AttendanceSyncService` | .NET Worker Service | Polls UNIS via `AttendanceSourceService` and writes attendance records to the main DB |

### Tooling / migration runners

| Project | Type | Responsibility |
|---|---|---|
| `Cefalo.AttendanceManagement.LegacyDataMigration` | Console app | One-off tool for migrating legacy attendance data into the main schema |
| `Cefalo.AttendanceSource.DataMigration` | Console app | One-off tool for migrating UNIS source data |

---

## Dependency flow

```
Api
 ├── Services
 │    └── Repositories
 │         └── DB
 │              └── DomainModel
 ├── DataTransferObjects
 ├── Common
 ├── EmailService
 ├── MessageBroker
 └── AttendanceSource.Service
      ├── AttendanceSource.Repository
      │    └── AttendanceSource.DB
      │         └── UNISDomainModel / DomainModel
      └── AttendanceSource.DataTransferObject

AttendanceSyncService
 ├── Services (partial — via factory registrations)
 ├── Repositories (partial)
 └── AttendanceSource.Service
```

All layers reference `Common`. `DomainModel` and `DataTransferObjects` do not reference any other application project — they sit at the base of the dependency graph.

---

## See also

- `attendance-management.md` — detail on each project in the main stack
- `attendance-source.md` — detail on the UNIS integration stack
- `sync-service.md` — detail on the background sync worker
- `../Architecture/overview.md` — architectural patterns and layer rules
