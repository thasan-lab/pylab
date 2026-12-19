# AttendanceManagement Stack

Detailed breakdown of every project in the main `AttendanceManagement` stack. For the high-level dependency map see `overview.md`.

---

## Cefalo.AttendanceManagement.DomainModel

Entity classes only. No EF configuration, no business logic, no DTOs.

### BaseEntity hierarchy

```
BaseEntity                          — Id (int PK)
  └── BaseEntityWithLog             — + Created, LastModified, CreatorId, LastModifierId (nav: Creator, LastModifier)
        └── BaseEntityOfUserWithLog — + UserId (nav: User)
              └── BaseUserApplicationEntity       — + FromDate, ToDate, Description
                    └── BaseUserApplicationStatusEntity  — + Status (ApplicationStatus enum)
```

- Entities with audit tracking (who created/modified and when) inherit `BaseEntityWithLog`.
- User-owned application entities (leave, remote work, extra work, etc.) inherit `BaseUserApplicationEntity` or `BaseUserApplicationStatusEntity` depending on whether they carry a workflow `Status`.
- `IAuditable` marks entities that participate in audit log creation.

### Domain entities

One file per aggregate root at the project root. Navigation properties reference other entities by type; EF configuration lives in `DB/Configurations/`.

---

## Cefalo.AttendanceManagement.Common

Shared library referenced by every layer. Nothing here should import from `DomainModel`, `DB`, `Repositories`, or `Services`.

| Folder | Contents |
|---|---|
| `Enum/` | All application enums (e.g. `ApplicationStatus`, `LeaveType`). `EnumExtensions.cs` adds helper methods. `ModelValue/` holds enums that are stored as string/int values in the DB. |
| `Exceptions/` | Typed exception classes: `BadRequestException`, `NotFoundException`, `ForbiddenException`, `NotFoundPreConditionFailedException`, `SettingsNotFoundException`. The global exception middleware maps these to HTTP status codes. |
| `Model/` | Shared filter and pagination models used by both services and repositories: `ApplicationFilter`, `AttendanceFilter`, `LeaveStatisticsFilter`, `PaginationParameter`, `UserTeamFilter`, etc. |
| `Collections/` | `PagedList<T>` — the standard paginated result wrapper. |
| `Extensions/` | `DatetimeExtensions`, `StringExtensions`. |
| `Utility/` | `DateTimeUtility`, `DayOfWeekUtility`, `EnumUtility`, `LeaveUtility`, `ListUtility`, `StringUtility`, `UserRoleHelper`. |
| `Validations/` | `DateMoreThanAttribute` — custom data annotation for cross-field date validation. |
| `Consts/` | `ErrorMessages` — centralised error message strings. |

---

## Cefalo.AttendanceManagement.DB

EF Core context and schema ownership for the main database.

| File / Folder | Contents |
|---|---|
| `AttendanceManagementContext.cs` | The primary `DbContext`. Owns all `DbSet<T>` properties and applies global query filters (e.g. `IsDeleted` on `User`). |
| `IAttendanceManagementDbContext.cs` | Interface used by repositories so the context can be mocked in tests. |
| `AttendanceManagementContextFactory.cs` | `IDesignTimeDbContextFactory` implementation — used by `dotnet ef` CLI tooling only, not at runtime. |
| `CurrentLoggedInUser.cs` | Middleware-populated holder for the current user's id, injected into the context to stamp audit fields. |
| `Configurations/` | One `IEntityTypeConfiguration<T>` file per entity. Column types, indexes, FK constraints, and value conversions live here — not in the entity class itself. |
| `Migrations/` | EF Core migration files. Never edit these manually. |

---

## Cefalo.AttendanceManagement.DataTransferObjects

All DTOs used by the API — both request (command) and response objects. Organised into one folder per domain:

`Attendance`, `Audit`, `Authentication`, `AvailableResource`, `Billing`, `Client`, `Common`, `Converter`, `Employee`, `EmployeeCertification`, `Error`, `External`, `ExtraWork`, `File`, `FundApplicationStatus`, `Holiday`, `Leave`, `Noc`, `OfficeDayChangeApplication`, `OfficeDaysHistory`, `Profile`, `RemoteWork`, `Setting`, `Skill`, `SkillDevFundApplication`, `Team`, `TeamEngagementFund`, `TeamHistory`, `Training`, `User`, `UserAdditionalInformation`, `UserTraining`

Rules:
- Controllers receive and return DTOs only — never domain entities.
- AutoMapper mappings for these types live in `Services/Mapping/MappingProfile.cs`.
- Validation attributes (`[Required]`, `[MaxLength]`, etc.) belong on the DTO, not the entity.

---

## Cefalo.AttendanceManagement.Repositories

Data access layer. The only code permitted to query EF Core directly.

| File / Folder | Contents |
|---|---|
| `IAttendanceManagementRepository.cs` | Generic CRUD contract — the root interface for all repositories. |
| `BaseRepository.cs` | Generic implementation: CRUD operations, `AsNoTracking` on all reads, `BeginTransactionAsync`. |
| `BaseEntityLogRepository.cs` | Extends `BaseRepository` with audit-aware write methods (`AddWithLogAsync`, `UpdateWithLogAsync`, etc.) that stamp `Created`, `LastModified`, `CreatorId`, `LastModifierId`. |
| `<Domain>/` | One folder per domain (e.g. `LeaveApplication/`), each containing a typed interface and concrete class. |
| `Extensions/` | Repository-level extension methods. |

For the full repository contract and query rules see `../Standards/repository-pattern.md`.

---

## Cefalo.AttendanceManagement.Services

All business logic. Services orchestrate repositories, apply rules, map entities to DTOs, publish events, and trigger emails.

| File / Folder | Contents |
|---|---|
| `BaseService.cs` | Base class with shared helpers available to all services (e.g. current user resolution). |
| `<Domain>/` | One folder per domain, each containing an interface and implementation. |
| `Mapping/MappingProfile.cs` | Single AutoMapper profile for the entire stack. All entity↔DTO mappings live here. |
| `Mapping/PagedListConverter.cs` | AutoMapper type converter for `PagedList<TSource>` → `PagedList<TDestination>`. |
| `Export/` | `IManageExportService` / `ManageExportService` — coordinates Excel and PDF export across domains. |
| `TeamReport/` | Domain-specific report generators (`ExcelLeaveReportGenerator`, `PdfLeaveReportGenerator`, `PdfNocReportGenerator`). |
| `Utility/` | Internal service utilities. |

For service layer rules see `../Architecture/service-layer.md`.

---

## Cefalo.AttendanceManagement.EmailService

Per-domain email service implementations. Each domain that sends email has its own service under `Services/<Domain>/`.

| File / Folder | Contents |
|---|---|
| `IMailClient.cs` / `MailClient.cs` | Low-level SMTP wrapper. |
| `IEmailSenderService.cs` | Common interface for all domain email services. |
| `EmailSenderServiceBase.cs` | Base class with shared email construction helpers. |
| `EmailSenderServiceStrategy.cs` | Strategy router — dispatches to the correct domain email service based on context. |
| `Services/Leave/` | `ILeaveEmailService`, `LeaveEmailService` |
| `Services/ExtraWork/` | `IExtraWorkEmailService`, `ExtraWorkEmailService` |
| `Services/RemoteWork/` | `IRemoteWorkEmailService`, `RemoteWorkEmailService` |
| `Services/Noc/` | `INocEmailService`, `NocEmailService` |
| `Services/SkillDevFund/` | `ISkillDevEmailService`, `SkillDevEmailService` |
| `Services/TeamEngagementFund/` | `ITeamEngagementFundEmailService`, `TeamEngagementFundEmailService` |
| `Services/OfficeDayChange/` | `IOfficeDayChangeEmailService`, `OfficeDayChangeEmailService` |
| `Converters/` | Email-specific data converters. |
| `Helper/` | Email construction helpers. |
| `Model/` | Email model classes (recipients, template data). |

---

## Cefalo.AttendanceManagement.MessageBroker

Kafka integration. Thin layer — event contracts and a generic publisher.

| File / Folder | Contents |
|---|---|
| `IPublisher.cs` | `IPublisher<TEvent>` — the interface services use to publish domain events. |
| `Publisher.cs` | Kafka-backed implementation registered as `AddScoped(typeof(IPublisher<>), typeof(Publisher<>))`. |
| `Contracts/BaseEvent.cs` | Base class for all Kafka event contracts. |
| `Contracts/LeaveEvent.cs` | Leave application domain event. |
| `Contracts/ExtraWorkingHourEvent.cs` | Extra working hour domain event. |
| `Contracts/UnpaidLeavesEvent.cs` | Unpaid leave domain event. |
| `Contracts/UserEvent.cs` | User lifecycle domain event. |
| `KafkaConfig.cs` | Kafka connection configuration POCO. |

---

## Cefalo.AttendanceManagement.Api

The ASP.NET Core host. Owns startup, middleware, and controller definitions. Contains no business logic.

| Folder | Contents |
|---|---|
| `Configuration/` | One extension method file per cross-cutting concern: `AttendanceManagementDependencyConfiguration` (services and repos), `AttendanceManagementContextConfiguration` (EF contexts), `AttendanceManagementAuthenticationConfiguration`, `AttendanceManagementAuthorizationConfiguration`, `AttendanceManagementCorsConfiguration`, `AttendanceManagementSwaggerConfiguration`, `AttendanceManagementLoggerConfiguration`, `AttendanceManagementMasstransitConfiguration`, `AttendanceManagementExceptionConfiguration`, `AttendanceManagementStaticFilesConfiguration`. |
| `Configuration/Model/` | Strongly-typed configuration POCOs (`AttendanceManagementConfigurationData`, `ClientConfiguration`). |
| `Controllers/` | One controller per domain, all inheriting `AttendanceManagementControllerBase`. The `External/` subfolder holds controllers exposed to third-party callers. |
| `Utility/` | API-level utilities (e.g. claims extraction helpers). |
| `Media/` | Static assets and report templates. |
| `Startup.cs` | Registers middleware pipeline and calls all `Configuration/` extension methods. |

---

## See also

- `overview.md` — full project map and dependency diagram
- `attendance-source.md` — the UNIS integration stack
- `sync-service.md` — the background sync worker
- `../Standards/dependency-injection.md` — registration rules for services and repositories
- `../Standards/repository-pattern.md` — repository contract and base class usage
- `../Architecture/service-layer.md` — service layer rules
