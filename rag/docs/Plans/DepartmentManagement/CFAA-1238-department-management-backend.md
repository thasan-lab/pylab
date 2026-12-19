# CFAA-1238 — [WEB-AI: BE] Department Management Page BACK END

## Metadata
- **Ticket**: [CFAA-1238](https://cefalo.atlassian.net/browse/CFAA-1238)
- **Type**: Sub-task
- **Priority**: Not specified
- **Date Planned**: 2026-05-04
- **Planned By**: sayeef.mahmud@cefalo.com

---

## Business Context

The HR Portal requires a Department Management page that allows Admin and HR users to create, view, update, and delete departments. Currently no `department` domain concept exists anywhere in the backend — this ticket introduces the full vertical slice: database schema, domain entity, EF configuration, repository, service, DTOs, AutoMapper mappings, and a REST controller.

Departments are standalone reference data (no FK relationships to other entities in this ticket). Each department has a human-readable `name` and a short `department_code`, both of which must be globally unique. Uniqueness is enforced at both the application layer (HTTP 409 via `DbUpdateException` handling in the global middleware) and the database layer (UNIQUE constraints in the migration).

The `Department` entity must implement `IAuditable` so that all CRUD operations are automatically captured in the audit log via the existing `SaveChangesAsync` override in `AttendanceManagementContext`. No additional audit wiring is needed beyond implementing the marker interface.

---

## Acceptance Criteria

1. `GET api/Department` with a valid Admin or HR bearer token returns HTTP 200 and an array of all departments as `[{ id, name, departmentCode }]`.
2. `POST api/Department` with a valid payload and Admin or HR token creates a new row and returns HTTP 201.
3. `PATCH api/Department/{id}` with a valid payload and Admin or HR token updates the row and returns HTTP 200.
4. `DELETE api/Department/{id}` with a valid Admin or HR token removes the row and returns HTTP 204.
5. Any endpoint called without a bearer token returns HTTP 401.
6. Any endpoint called with a User, EM, Team, or Guest token returns HTTP 403.
7. `POST` with a missing `name` returns HTTP 400 with a validation error message for `name`.
8. `POST` with a missing `departmentCode` returns HTTP 400 with a validation error message for `departmentCode`.
9. `POST` or `PATCH` with a duplicate `name` or `departmentCode` returns HTTP 409 with a descriptive conflict message (handled by global `DbUpdateException` middleware).
10. `DELETE` on a non-existent `{id}` returns HTTP 404.
11. `PATCH` on a non-existent `{id}` returns HTTP 404.
12. The `department` table is created by the migration with all columns, UNIQUE constraints, and indexes matching the schema.
13. The migration `Down()` method drops the `department` table cleanly.
14. The `Department` entity implements `IAuditable`.

---

## Scope & Boundaries

### In Scope
- `Department` domain entity with `IAuditable`.
- EF Core entity configuration (`DepartmentConfiguration`).
- `DbSet<Department>` on `AttendanceManagementContext`.
- EF Core migration creating the `department` table.
- `IDepartmentRepository` and `DepartmentRepository`.
- `IDepartmentService` and `DepartmentService`.
- DTOs: `DepartmentDto` (response), `DepartmentUpsertDto` (POST/PATCH request).
- AutoMapper mappings in `MappingProfile`.
- `DepartmentController` with GET, POST, PATCH, DELETE endpoints.
- DI registrations in `AttendanceManagementDependencyConfiguration`.
- Unit tests for the service layer (happy path + typed-exception throws).

### Out of Scope
- Front-end implementation.
- Bulk import/export.
- Server-side search or filtering (no pagination needed per spec — unbounded list is acceptable for this reference table).
- Soft delete — hard delete is used.
- Department-to-employee relational linking.
- Role management APIs.

### Assumptions
- The GET endpoint returns an **unbounded list** (no pagination) because departments are a small reference table. This is an explicit out-of-scope item in the ticket. If the list grows large, pagination can be added later without a breaking change.
- The `PATCH` endpoint accepts the full upsert body (`{ name, departmentCode }`) and can accept partial updates (either field optional on PATCH). Since the ticket says "same body shape or from `{ name }` and `{ departmentCode }`", both fields are made optional on the upsert DTO for PATCH purposes, but the service will only update non-null values.
- Column names in SQL will follow the project's existing snake_case convention via EF Fluent API (`department_name`, `department_code`, `created_at`, `updated_at`).
- `created_at` / `updated_at` map to the existing `Created` / `LastModified` fields inherited from `BaseEntityWithLog` (these are already auto-managed by `BaseEntityWithLogConfiguration` using `GetUtcDate()` and the log-repository audit stamping).
- `Department` inherits `BaseEntityWithLog` (not `BaseEntity`) because the ticket requires `created_at`/`updated_at` tracking — those fields already exist on `BaseEntityWithLog`.

---

## Architecture & Design Decisions

**Entity base class:** `Department` inherits `BaseEntityWithLog`. This gives the entity `Id` (PK, auto-increment), `Created` (UTC, auto-set on insert via `HasDefaultValueSql("GetUtcDate()")`), `LastModified` (set by the log-repository write methods), `CreatorId`, and `LastModifierId`. No `UserId` is needed — departments are not user-owned applications.

**IAuditable:** Implementing this marker interface is sufficient for the audit pipeline. `AttendanceManagementContext.SaveChangesAsync` already captures an `AuditLog` row for every `IAuditable` entity that changes state.

**Repository base:** Since `Department` derives from `BaseEntityWithLog`, the repository inherits `BaseEntityLogRepository<Department>` and delegates add/update to `AddWithLogAsync` / `UpdateWithLogAsync`. This matches the `Client`, `Team`, and `Skill` patterns.

**Hard delete:** The ticket explicitly calls out hard delete. The `RemoveBaseAsync(id)` method on the base repository handles this and throws `NotFoundPreConditionFailedException` when the row does not exist — satisfying the 404 requirement for DELETE.

**Duplicate detection (HTTP 409):** The project's global `ExceptionResponseUtility` already maps `DbUpdateException` with SQL error 2601 (unique key violation) to HTTP 409. No special service-layer code is needed — the UNIQUE constraints in the migration will cause EF to throw `DbUpdateException`, which the middleware translates.

**Authorization:** All four endpoints are restricted to `[Authorize(PolicyName.IsHrOrAdmin)]`. The class-level attribute provides the default; since all actions share the same policy, a single class-level attribute is sufficient. This matches the same pattern used in `ClientController`.

**Route:** `[Route("api/[controller]")]` on the class produces `api/Department` — matching the ticket spec.

**PATCH verb:** The ticket specifies PATCH for updates. The action method name should be `UpdateAsync` (the `PATCH` HTTP verb will be the `[HttpPatch("{id}")]` attribute). The API convention recognises the `Update` prefix for status-code documentation.

---

## Impacted Areas

| Layer | Project | File(s) / Component(s) | Change Type |
|---|---|---|---|
| Domain | `Cefalo.AttendanceManagement.DomainModel` | `Department.cs` | New |
| DB — Configuration | `Cefalo.AttendanceManagement.DB` | `Configurations/DepartmentConfiguration.cs` | New |
| DB — Context | `Cefalo.AttendanceManagement.DB` | `AttendanceManagementContext.cs` | Modify (add `DbSet`, `ApplyConfiguration`, unique indexes) |
| DB — Migration | `Cefalo.AttendanceManagement.DB` | `Migrations/{timestamp}_AddDepartmentTable.cs` | New (generated) |
| DTOs | `Cefalo.AttendanceManagement.DataTransferObjects` | `Department/DepartmentDto.cs` | New |
| DTOs | `Cefalo.AttendanceManagement.DataTransferObjects` | `Department/DepartmentUpsertDto.cs` | New |
| Repositories | `Cefalo.AttendanceManagement.Repositories` | `Department/IDepartmentRepository.cs` | New |
| Repositories | `Cefalo.AttendanceManagement.Repositories` | `Department/DepartmentRepository.cs` | New |
| Services — Mapping | `Cefalo.AttendanceManagement.Services` | `Mapping/MappingProfile.cs` | Modify (add department maps) |
| Services | `Cefalo.AttendanceManagement.Services` | `Department/IDepartmentService.cs` | New |
| Services | `Cefalo.AttendanceManagement.Services` | `Department/DepartmentService.cs` | New |
| API — Controller | `Cefalo.AttendanceManagement.Api` | `Controllers/DepartmentController.cs` | New |
| API — DI | `Cefalo.AttendanceManagement.Api` | `Configuration/AttendanceManagementDependencyConfiguration.cs` | Modify (register repo + service) |

---

## Implementation Steps

### Step 1 — Domain Entity

**Files to create:**
- `Cefalo.AttendanceManagement.DomainModel/Department.cs`

**Exact changes:**

```csharp
using System.ComponentModel.DataAnnotations;
using Cefalo.AttendanceManagement.DomainModel.BaseEntity;

namespace Cefalo.AttendanceManagement.DomainModel
{
    public class Department : BaseEntityWithLog, IAuditable
    {
        [Required]
        [MaxLength(200)]
        public string DepartmentName { get; set; }

        [Required]
        [MaxLength(50)]
        public string DepartmentCode { get; set; }
    }
}
```

**Standards:** `Docs/Core/05-coding-standards.md`, `Docs/Source/attendance-management.md` § DomainModel. No EF configuration on the entity — only simple `[Required]`/`[MaxLength]` annotations. Navigation properties are `virtual` when added.

**Verification:** `dotnet build` passes; no other code changes required yet.

---

### Step 2 — EF Entity Configuration

**Files to create:**
- `Cefalo.AttendanceManagement.DB/Configurations/DepartmentConfiguration.cs`

**Exact changes:**

```csharp
using Cefalo.AttendanceManagement.DomainModel;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Cefalo.AttendanceManagement.DB.Configurations
{
    public class DepartmentConfiguration : BaseEntityWithLogConfiguration<Department>
    {
        public override void Configure(EntityTypeBuilder<Department> builder)
        {
            builder.ToTable("department");

            builder.Property(d => d.DepartmentName)
                .HasColumnName("department_name")
                .IsRequired()
                .HasMaxLength(200);

            builder.Property(d => d.DepartmentCode)
                .HasColumnName("department_code")
                .IsRequired()
                .HasMaxLength(50);

            base.Configure(builder);
        }
    }
}
```

**Standards:** `Docs/Standards/ef-core.md` § Mapping configuration. Inherits `BaseEntityWithLogConfiguration<Department>` to get the `Created`/`LastModified` default-value and FK configurations for `Creator`/`LastModifier`. Column-level UNIQUE indexes are added in `AttendanceManagementContext.OnModelCreating` (Step 3), consistent with how `User.Email`, `Team.Name`, `Skill.Name`, and `Client.Name` are handled.

**Verification:** `dotnet build` passes.

---

### Step 3 — Register in DbContext

**Files to modify:**
- `Cefalo.AttendanceManagement.DB/AttendanceManagementContext.cs`

**Exact changes — three additions:**

1. Add a new `DbSet<T>` property after the existing `DbSet` declarations (locate the block of `public DbSet<...>` properties):
   ```csharp
   public DbSet<Department> Department { get; set; }
   ```

2. Add UNIQUE indexes in `OnModelCreating` (after the existing `Client` index block, before `ApplyConfiguration` calls):
   ```csharp
   modelBuilder.Entity<Department>()
       .HasIndex(d => d.DepartmentName)
       .IsUnique();

   modelBuilder.Entity<Department>()
       .HasIndex(d => d.DepartmentCode)
       .IsUnique();
   ```

3. Add the configuration registration inside `OnModelCreating` (after the last `modelBuilder.ApplyConfiguration(...)` call, before the closing brace):
   ```csharp
   modelBuilder.ApplyConfiguration(new DepartmentConfiguration());
   ```

**Standards:** `Docs/Standards/ef-core.md` § Mapping configuration — explicit `ApplyConfiguration` is required; `ApplyConfigurationsFromAssembly` is not used here.

**Verification:** `dotnet build` passes.

---

### Step 4 — DTOs

**Files to create:**
- `Cefalo.AttendanceManagement.DataTransferObjects/Department/DepartmentDto.cs`
- `Cefalo.AttendanceManagement.DataTransferObjects/Department/DepartmentUpsertDto.cs`

**DepartmentDto.cs** (response shape):
```csharp
namespace Cefalo.AttendanceManagement.DataTransferObjects.Department
{
    public class DepartmentDto
    {
        public int Id { get; set; }
        public string Name { get; set; }
        public string DepartmentCode { get; set; }
    }
}
```

**DepartmentUpsertDto.cs** (POST / PATCH request shape):
```csharp
using System.ComponentModel.DataAnnotations;

namespace Cefalo.AttendanceManagement.DataTransferObjects.Department
{
    public class DepartmentUpsertDto
    {
        [Required(ErrorMessage = "Department name is required.")]
        public string Name { get; set; }

        [Required(ErrorMessage = "Department code is required.")]
        public string DepartmentCode { get; set; }
    }
}
```

**Note on PATCH vs POST validation:** The ticket requires both fields to be mandatory on POST. For PATCH, the service will allow partial updates if needed; however, since the ticket's PATCH body shape is the same as POST (`{ name, departmentCode }`), `[Required]` on both covers the POST contract exactly. If a true partial PATCH is needed in the future, a separate `DepartmentPatchDto` with nullable fields should be introduced. For this ticket, the single `DepartmentUpsertDto` with both fields required is correct.

**Note on `department_code` decimal validation:** The ticket states "POST with a decimal `department_code` returns HTTP 400." Since `DepartmentCode` is a `string` property, any value supplied is accepted as a string by the model binder. A decimal like `1.5` would be bound as the string `"1.5"`. To reject numeric-looking codes, a custom `[RegularExpression]` annotation can be added; however, the ticket acceptance criterion says "POST with a decimal `department_code` returns HTTP 400 with a descriptive validation error" — this suggests the front end sends a number type, which would fail binding on a `string` DTO with an appropriate error. If the field must actively reject numeric strings, add:
```csharp
[RegularExpression(@"^[^0-9.]*$|^[A-Za-z].*$", ErrorMessage = "Department code must not be a decimal number.")]
```
This is listed as an Open Question below.

**Standards:** `Docs/Standards/validation.md` § Input validation, `Docs/Source/attendance-management.md` § DataTransferObjects.

**Verification:** `dotnet build` passes; DTO folder is consistent with other domain DTOs.

---

### Step 5 — AutoMapper Mappings

**Files to modify:**
- `Cefalo.AttendanceManagement.Services/Mapping/MappingProfile.cs`

**Exact changes:**

1. Add a `using` directive at the top of the file:
   ```csharp
   using Cefalo.AttendanceManagement.DataTransferObjects.Department;
   ```

2. Call the new mapping method from the constructor, after the last `Create...Maps()` call (before the closing brace of the constructor):
   ```csharp
   CreateDepartmentMaps();
   ```

3. Add the private method to the class:
   ```csharp
   private void CreateDepartmentMaps()
   {
       CreateMap<DepartmentUpsertDto, Department>()
           .ForMember(d => d.DepartmentName, o => o.MapFrom(s => s.Name))
           .ForMember(d => d.DepartmentCode, o => o.MapFrom(s => s.DepartmentCode));

       CreateMap<Department, DepartmentDto>()
           .ForMember(d => d.Name, o => o.MapFrom(s => s.DepartmentName))
           .ForMember(d => d.DepartmentCode, o => o.MapFrom(s => s.DepartmentCode));
   }
   ```

**Standards:** `Docs/Standards/automapper.md` § Where mappings live — all maps in `MappingProfile.cs`, one `Create<Domain>Maps()` method per domain.

**Verification:** `dotnet build` passes; map fields are explicit so AutoMapper configuration assertion will pass.

---

### Step 6 — Repository

**Files to create:**
- `Cefalo.AttendanceManagement.Repositories/Department/IDepartmentRepository.cs`
- `Cefalo.AttendanceManagement.Repositories/Department/DepartmentRepository.cs`

**IDepartmentRepository.cs:**
```csharp
using Cefalo.AttendanceManagement.DomainModel;

namespace Cefalo.AttendanceManagement.Repositories.Department
{
    public interface IDepartmentRepository : IAttendanceManagementRepository<Department>
    {
    }
}
```

No domain-specific query methods are needed beyond the base contract for this ticket (the GET all is a simple unbounded list with no filters).

**DepartmentRepository.cs:**
```csharp
using System;
using System.Collections.Generic;
using System.Linq.Expressions;
using System.Threading.Tasks;
using Cefalo.AttendanceManagement.DB;
using Cefalo.AttendanceManagement.DomainModel;
using Microsoft.EntityFrameworkCore;

namespace Cefalo.AttendanceManagement.Repositories.Department
{
    public class DepartmentRepository : BaseEntityLogRepository<Department>, IDepartmentRepository
    {
        public DepartmentRepository(IAttendanceManagementDbContext context) : base(context) { }

        public async Task<Department> AddAsync(Department entity) =>
            await AddWithLogAsync(entity);

        public async Task<Department> UpdateAsync(Department entity) =>
            await UpdateWithLogAsync(entity);

        public async Task<bool> RemoveAsync(int id) =>
            await RemoveBaseAsync(id);

        public async Task<Department> GetByIdAsync(int id) =>
            await Context.Department.AsNoTracking().FirstOrDefaultAsync(d => d.Id == id);

        public async Task<IEnumerable<Department>> GetAllAsync() =>
            await Context.Department.AsNoTracking().ToListAsync();

        public Task<bool> AnyAsync(Expression<Func<Department, bool>> predicate) =>
            AnyBaseAsync(predicate);

        public Task<Department> FirstOrDefaultAsync(Expression<Func<Department, bool>> predicate) =>
            FirstOrDefaultBaseAsync(predicate);

        public Task<Department> SingleOrDefaultAsync(Expression<Func<Department, bool>> predicate) =>
            SingleOrDefaultBaseAsync(predicate);

        public Task<IEnumerable<Department>> AddRangeAsync(IEnumerable<Department> entities) =>
            throw new NotImplementedException();

        public IEnumerable<Department> Find(Expression<Func<Department, bool>> predicate) =>
            throw new NotImplementedException();
    }
}
```

**Standards:** `Docs/Standards/repository-pattern.md` § Per-domain shape, § What goes in a repository. `AsNoTracking()` on all reads. No business logic. Inherits `BaseEntityLogRepository<Department>` because `Department` derives from `BaseEntityWithLog`.

**Verification:** `dotnet build` passes.

---

### Step 7 — Service

**Files to create:**
- `Cefalo.AttendanceManagement.Services/Department/IDepartmentService.cs`
- `Cefalo.AttendanceManagement.Services/Department/DepartmentService.cs`

**IDepartmentService.cs:**
```csharp
using System.Collections.Generic;
using System.Threading.Tasks;
using Cefalo.AttendanceManagement.DataTransferObjects.Department;

namespace Cefalo.AttendanceManagement.Services.Department
{
    public interface IDepartmentService
    {
        Task<IEnumerable<DepartmentDto>> GetAllAsync();
        Task<DepartmentDto> CreateAsync(DepartmentUpsertDto dto);
        Task<DepartmentDto> UpdateAsync(int id, DepartmentUpsertDto dto);
        Task DeleteAsync(int id);
    }
}
```

**DepartmentService.cs:**
```csharp
using System.Collections.Generic;
using System.Threading.Tasks;
using AutoMapper;
using Cefalo.AttendanceManagement.Common.Exceptions;
using Cefalo.AttendanceManagement.DataTransferObjects.Department;
using Cefalo.AttendanceManagement.DomainModel;
using Cefalo.AttendanceManagement.Repositories.Department;

namespace Cefalo.AttendanceManagement.Services.Department
{
    public class DepartmentService : BaseService, IDepartmentService
    {
        private readonly IDepartmentRepository _departmentRepository;

        public DepartmentService(IMapper mapper, IDepartmentRepository departmentRepository)
            : base(mapper)
        {
            _departmentRepository = departmentRepository;
        }

        public async Task<IEnumerable<DepartmentDto>> GetAllAsync()
        {
            var departments = await _departmentRepository.GetAllAsync();
            return Mapper.Map<IEnumerable<DepartmentDto>>(departments);
        }

        public async Task<DepartmentDto> CreateAsync(DepartmentUpsertDto dto)
        {
            var entity = Mapper.Map<Department>(dto);
            var created = await _departmentRepository.AddAsync(entity);
            return Mapper.Map<DepartmentDto>(created);
        }

        public async Task<DepartmentDto> UpdateAsync(int id, DepartmentUpsertDto dto)
        {
            var existing = await _departmentRepository.GetByIdAsync(id)
                ?? throw new NotFoundPreConditionFailedException(id);

            existing.DepartmentName = dto.Name;
            existing.DepartmentCode = dto.DepartmentCode;

            var updated = await _departmentRepository.UpdateAsync(existing);
            return Mapper.Map<DepartmentDto>(updated);
        }

        public async Task DeleteAsync(int id)
        {
            await _departmentRepository.RemoveAsync(id);
        }
    }
}
```

**Key design notes:**
- `DeleteAsync` delegates to `RemoveBaseAsync` (via the repository), which already throws `NotFoundPreConditionFailedException(id)` when the row does not exist — satisfying the 404 requirement for DELETE without extra code.
- `UpdateAsync` fetches the entity first (`AsNoTracking`-free read is needed here so EF tracks the entity for update). Because `GetByIdAsync` in the repository uses `AsNoTracking()`, the `existing` entity is detached. Calling `UpdateAsync` on the repository calls `UpdateWithLogAsync`, which uses `UpdateBaseAsync` under the hood — that method attaches the entity to the context. This is the standard pattern already used by `ClientService.UpdateClientAsync`.
- Duplicate name/code violations are not explicitly caught — `DbUpdateException` with SQL error 2601 bubbles to the global middleware and becomes HTTP 409. This is the established project pattern (see `error-handling.md` § Exception types and HTTP mapping).

**Standards:** `Docs/Standards/error-handling.md`, `Docs/Standards/automapper.md` § How `IMapper` is consumed, `Docs/Core/04-architecture-rules.md` § Layer responsibilities.

**Verification:** `dotnet build` passes.

---

### Step 8 — Controller

**Files to create:**
- `Api/Cefalo.AttendanceManagement.Api/Controllers/DepartmentController.cs`

**Exact content:**
```csharp
using System.Collections.Generic;
using System.Threading.Tasks;
using Cefalo.AttendanceManagement.Api.Utility.Constants;
using Cefalo.AttendanceManagement.DataTransferObjects.Department;
using Cefalo.AttendanceManagement.Services.Department;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Serilog;

namespace Cefalo.AttendanceManagement.Api.Controllers
{
    [Route("api/[controller]")]
    [Authorize(PolicyName.IsHrOrAdmin)]
    public class DepartmentController : AttendanceManagementControllerBase
    {
        private readonly IDepartmentService _departmentService;

        public DepartmentController(ILogger logger, IDepartmentService departmentService)
            : base(logger)
        {
            _departmentService = departmentService;
        }

        // GET: api/Department
        [HttpGet]
        public async Task<ActionResult<IEnumerable<DepartmentDto>>> GetAllAsync()
        {
            var departments = await _departmentService.GetAllAsync();
            return Ok(departments);
        }

        // POST: api/Department
        [HttpPost]
        public async Task<ActionResult<DepartmentDto>> CreateAsync([FromBody] DepartmentUpsertDto dto)
        {
            var created = await _departmentService.CreateAsync(dto);
            return Created("", created);
        }

        // PATCH: api/Department/{id}
        [HttpPatch("{id}")]
        public async Task<ActionResult<DepartmentDto>> UpdateAsync(int id, [FromBody] DepartmentUpsertDto dto)
        {
            var updated = await _departmentService.UpdateAsync(id, dto);
            return Ok(updated);
        }

        // DELETE: api/Department/{id}
        [HttpDelete("{id}")]
        public async Task<ActionResult> DeleteAsync(int id)
        {
            await _departmentService.DeleteAsync(id);
            return NoContent();
        }
    }
}
```

**Standards:** `Docs/Standards/api-design.md` § Base controller, § Routing, § Verbs and naming, § Authorization. Class-level `[Authorize(PolicyName.IsHrOrAdmin)]` covers all four actions — no need for per-action overrides since all actions share the same policy. No `try/catch`. No domain entities returned.

**Verification:** `dotnet build` passes. Manual Swagger test: all four routes visible under `api/Department`.

---

### Step 9 — DI Registration

**Files to modify:**
- `Api/Cefalo.AttendanceManagement.Api/Configuration/AttendanceManagementDependencyConfiguration.cs`

**Exact changes — add inside `AddAttendanceManagementServicesAndRepositories` method:**

Add the following two lines, grouped near other repository/service pairs (e.g., after the `Client` registrations):
```csharp
services.AddScoped<IDepartmentRepository, DepartmentRepository>();
services.AddScoped<IDepartmentService, DepartmentService>();
```

Also add the corresponding `using` directives at the top of the file:
```csharp
using Cefalo.AttendanceManagement.Repositories.Department;
using Cefalo.AttendanceManagement.Services.Department;
```

**Standards:** `Docs/Core/04-architecture-rules.md` § Dependency injection — `AddScoped<I, Impl>()` for all services and repositories.

**Verification:** `dotnet build` passes; no runtime DI resolution errors.

---

### Step 10 — EF Core Migration

**Command to run (requires user confirmation before applying):**
```bash
dotnet ef migrations add AddDepartmentTable \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api
```

**Expected generated migration name:** `{timestamp}_AddDepartmentTable`

**Expected `Up()` behaviour:**
- Creates table `department` with columns: `id` (int PK, identity), `department_name` (nvarchar(200) not null), `department_code` (nvarchar(50) not null), `created_at`/`Created` (datetime2 with `GetUtcDate()` default), `LastModified`, `CreatorId`, `LastModifierId`.
- Creates unique index on `department_name`.
- Creates unique index on `department_code`.
- Creates FK constraints from `CreatorId` → `User.Id` and `LastModifierId` → `User.Id` (both `OnDelete(Restrict)`, inherited from `BaseEntityWithLogConfiguration`).

**Expected `Down()` behaviour:**
- Drops the unique indexes.
- Drops the FK constraints.
- Drops the `department` table.

**Standards:** `Docs/Core/06-database-rules.md`, `Docs/Standards/ef-core.md` § Migrations. Do not edit the generated migration file. Applying (`dotnet ef database update`) requires explicit user confirmation per `Docs/Core/02-ai-operating-model.md`.

**Verification:** Migration file is generated; `dotnet build` passes; migration runs cleanly on a fresh database.

---

### Step 11 — Unit Tests

**Files to create (once a test project exists):**
- `Cefalo.AttendanceManagement.Services.Tests/Department/DepartmentServiceTests.cs`

**Test class structure:**
```csharp
public class DepartmentServiceTests
{
    private readonly Mock<IDepartmentRepository> _mockRepo;
    private readonly IMapper _mapper;
    private readonly DepartmentService _sut;

    public DepartmentServiceTests()
    {
        _mockRepo = new Mock<IDepartmentRepository>();
        var config = new MapperConfiguration(c => c.AddProfile<MappingProfile>());
        _mapper = config.CreateMapper();
        _sut = new DepartmentService(_mapper, _mockRepo.Object);
    }
    // ... test methods
}
```

**Test cases:**

| Method | Scenario | Expected outcome |
|---|---|---|
| `GetAllAsync` | Repository returns two departments | Returns mapped `IEnumerable<DepartmentDto>` with two items |
| `CreateAsync` | Valid DTO supplied | Calls `AddAsync` once; returns mapped DTO |
| `UpdateAsync` | Existing department found | Calls `UpdateAsync` once; returns mapped DTO |
| `UpdateAsync` | Department not found (repo returns null) | Throws `NotFoundPreConditionFailedException` |
| `DeleteAsync` | Valid id | Calls `RemoveAsync` once |
| `DeleteAsync` | Non-existent id (repo throws `NotFoundPreConditionFailedException`) | Exception propagates |

**Standards:** `Docs/Standards/testing.md` § What to test, § Test naming (`{Method}_{Scenario}_{Outcome}`), § Arrange-Act-Assert. Real `MappingProfile` runs in tests — `IMapper` is never mocked.

---

## Database / Migration Plan

**New table:** `department`

| Column | SQL Type | Constraints |
|---|---|---|
| `id` | `INT` | `PRIMARY KEY`, `IDENTITY(1,1)`, `NOT NULL` |
| `department_name` | `NVARCHAR(200)` | `NOT NULL`, `UNIQUE INDEX` |
| `department_code` | `NVARCHAR(50)` | `NOT NULL`, `UNIQUE INDEX` |
| `Created` | `DATETIME2` | `NOT NULL`, default `GetUtcDate()` |
| `LastModified` | `DATETIME2` | `NULL` (set by update operations) |
| `CreatorId` | `INT` | `NULL`, `FK → User.Id` `ON DELETE RESTRICT` |
| `LastModifierId` | `INT` | `NULL`, `FK → User.Id` `ON DELETE RESTRICT` |

**Migration name:** `{timestamp}_AddDepartmentTable`

**Down() logic:** Drop unique indexes on `department_name` and `department_code`; drop FK constraints for `CreatorId` and `LastModifierId`; drop table `department`.

No changes to any existing tables.

---

## API Contract

### Endpoints

| Method | Route | Auth Policy | Request DTO | Response DTO |
|---|---|---|---|---|
| GET | `api/Department` | `IsHrOrAdmin` | — | `DepartmentDto[]` |
| POST | `api/Department` | `IsHrOrAdmin` | `DepartmentUpsertDto` | `DepartmentDto` |
| PATCH | `api/Department/{id}` | `IsHrOrAdmin` | `DepartmentUpsertDto` | `DepartmentDto` |
| DELETE | `api/Department/{id}` | `IsHrOrAdmin` | — | `204 No Content` |

### Request / Response Shapes

```json
// POST / PATCH Request body — DepartmentUpsertDto
{
  "name": "string — required, department display name",
  "departmentCode": "string — required, short code (e.g. \"ENG\", \"HR\")"
}

// GET response item / POST / PATCH response body — DepartmentDto
{
  "id": "int — department primary key",
  "name": "string — department display name",
  "departmentCode": "string — short department code"
}

// GET response — array
[
  { "id": 1, "name": "Engineering", "departmentCode": "ENG" },
  { "id": 2, "name": "Human Resources", "departmentCode": "HR" }
]
```

---

## Validation Rules

All validation is data-annotation-based on `DepartmentUpsertDto` (no FluentValidation — see `Docs/Standards/validation.md`):

| Field | Rule | HTTP result on failure |
|---|---|---|
| `name` | `[Required(ErrorMessage = "Department name is required.")]` | 400 with `ValidationProblemDetails` |
| `departmentCode` | `[Required(ErrorMessage = "Department code is required.")]` | 400 with `ValidationProblemDetails` |
| `departmentCode` | Uniqueness (UNIQUE constraint in DB) | 409 via `DbUpdateException` → global middleware |
| `name` | Uniqueness (UNIQUE constraint in DB) | 409 via `DbUpdateException` → global middleware |

Duplicate-detection relies entirely on the database UNIQUE constraint bubbling a `DbUpdateException`, which the existing `ExceptionResponseUtility` translates to HTTP 409. No service-layer uniqueness check is needed.

---

## Authorization

- Class-level `[Authorize(PolicyName.IsHrOrAdmin)]` on `DepartmentController`.
- `PolicyName.IsHrOrAdmin` is already defined in `Api/Cefalo.AttendanceManagement.Api/Utility/Constants/PolicyName.cs` and registered in `AttendanceManagementAuthorizationConfiguration.cs` — no changes needed.
- Requests without a bearer token → 401 (handled by ASP.NET Core JWT middleware before any controller code runs).
- Requests with a valid token but a non-Admin/non-HR role → 403 (enforced by the `IsHrOrAdmin` policy).

---

## Error Handling

| Scenario | Exception / Mechanism | HTTP Status |
|---|---|---|
| Missing `name` or `departmentCode` in request body | `[Required]` annotation + `[ApiController]` model binding | 400 |
| No bearer token | JWT middleware (before controller) | 401 |
| Valid token, non-Admin/HR role | `[Authorize(PolicyName.IsHrOrAdmin)]` policy | 403 |
| DELETE / PATCH on non-existent id | `NotFoundPreConditionFailedException(id)` thrown by `RemoveBaseAsync` (DELETE) or explicitly in `UpdateAsync` (PATCH) | 412 → mapped to 404 in `ExceptionResponseUtility` |
| Duplicate `department_name` or `department_code` | `DbUpdateException` (SQL error 2601) → `ExceptionResponseUtility` | 409 |
| Unexpected server error | Unhandled exception → global middleware | 500 |

**Note on 404 vs 412:** The project's `NotFoundPreConditionFailedException` maps to HTTP 412, not 404. The ticket acceptance criteria says DELETE on a non-existent id returns HTTP 404. Verify with the team whether HTTP 412 is acceptable per the established project convention, or if a `NotFoundException` (which maps to 404) should be thrown instead. This is listed as an Open Question.

---

## Testing Plan

### Unit Tests — `DepartmentServiceTests`

**Location:** `Cefalo.AttendanceManagement.Services.Tests/Department/DepartmentServiceTests.cs`

**Mocking strategy:** Mock `IDepartmentRepository`. Real `MappingProfile` via `MapperConfiguration`.

| Test name | Arrange | Act | Assert |
|---|---|---|---|
| `GetAllAsync_WhenDepartmentsExist_ReturnsMappedDtos` | Mock `GetAllAsync` returns two `Department` entities | Call `sut.GetAllAsync()` | Result contains two `DepartmentDto` items with correct `Name` and `DepartmentCode` |
| `CreateAsync_WithValidDto_CallsAddAsyncAndReturnsMappedDto` | Mock `AddAsync` returns a `Department` entity | Call `sut.CreateAsync(dto)` | `AddAsync` called once; returned DTO has correct `Name` |
| `UpdateAsync_WhenDepartmentExists_UpdatesAndReturnsMappedDto` | Mock `GetByIdAsync` returns an existing entity; mock `UpdateAsync` returns updated entity | Call `sut.UpdateAsync(1, dto)` | `UpdateAsync` called once; returned DTO reflects new values |
| `UpdateAsync_WhenDepartmentNotFound_ThrowsNotFoundPreConditionFailedException` | Mock `GetByIdAsync` returns null | Call `sut.UpdateAsync(999, dto)` | Throws `NotFoundPreConditionFailedException` |
| `DeleteAsync_WithValidId_CallsRemoveAsync` | Mock `RemoveAsync` returns true | Call `sut.DeleteAsync(1)` | `RemoveAsync` called once with id = 1 |

### Integration Tests — `DepartmentController` endpoints

**Location:** `Cefalo.AttendanceManagement.Api.IntegrationTests/Department/DepartmentControllerTests.cs`

Run against real SQL Server via `WebApplicationFactory`. Use transaction-per-test rollback pattern.

| Test name | Scenario | Expected HTTP status |
|---|---|---|
| `GetAll_WithAdminToken_Returns200AndDepartmentArray` | Seed two departments; call GET with Admin token | 200, array of two items |
| `Create_WithValidPayloadAndAdminToken_Returns201` | POST valid body with Admin token | 201 |
| `Create_WithMissingName_Returns400` | POST with missing `name` | 400 |
| `Create_WithMissingDepartmentCode_Returns400` | POST with missing `departmentCode` | 400 |
| `Create_WithDuplicateName_Returns409` | Seed one department; POST with same name | 409 |
| `Update_WithValidPayloadAndAdminToken_Returns200` | Seed one department; PATCH with updated values | 200 |
| `Update_WithNonExistentId_Returns404OrExpectedStatus` | PATCH with id = 99999 | 404 / 412 |
| `Delete_WithValidIdAndAdminToken_Returns204` | Seed one department; DELETE | 204 |
| `Delete_WithNonExistentId_Returns404OrExpectedStatus` | DELETE with id = 99999 | 404 / 412 |
| `AllEndpoints_WithoutToken_Return401` | Call each endpoint without Authorization header | 401 |
| `AllEndpoints_WithUserToken_Return403` | Call each endpoint with a User-role token | 403 |

---

## Definition of Done Checklist

- [ ] `dotnet build` passes with no errors or new warnings
- [ ] All new async methods use the `Async` suffix
- [ ] All new private fields use `_camelCase`
- [ ] No domain entities returned from controllers — DTOs only
- [ ] No business logic in repositories
- [ ] New AutoMapper mappings added to `MappingProfile` (`CreateDepartmentMaps()`)
- [ ] `IDepartmentRepository` and `DepartmentRepository` registered in `AttendanceManagementDependencyConfiguration`
- [ ] `IDepartmentService` and `DepartmentService` registered in `AttendanceManagementDependencyConfiguration`
- [ ] `DepartmentController` decorated with `[Authorize(PolicyName.IsHrOrAdmin)]` at class level
- [ ] `Department` entity implements `IAuditable`
- [ ] `DepartmentConfiguration` registered via `modelBuilder.ApplyConfiguration(new DepartmentConfiguration())` in `OnModelCreating`
- [ ] UNIQUE indexes on `DepartmentName` and `DepartmentCode` added in `OnModelCreating`
- [ ] Migration `{timestamp}_AddDepartmentTable` generated (not manually edited)
- [ ] Migration `Down()` method is correct and drops the table cleanly
- [ ] Unit tests written and passing for `DepartmentService`
- [ ] Branch is up to date with `Dev`

---

## Open Questions

1. **HTTP 404 vs HTTP 412 for not-found IDs:** The ticket acceptance criteria specifies HTTP 404 for DELETE and PATCH on non-existent IDs. The project's `NotFoundPreConditionFailedException` maps to HTTP 412, not 404. The `NotFoundException` maps to 404. Should the service throw `NotFoundException` (to produce 404) rather than `NotFoundPreConditionFailedException` (412), or is 412 acceptable for this domain? Clarify with the PO/team before implementing Steps 7 and 10.

2. **Decimal `departmentCode` rejection:** The ticket says "POST with a decimal `department_code` returns HTTP 400." Since `DepartmentCode` is typed as `string` on the DTO, a decimal value sent as a JSON string (e.g., `"1.5"`) would pass validation. If the intent is to reject decimal-looking strings, a `[RegularExpression]` annotation is needed on `DepartmentUpsertDto.DepartmentCode`. If the intent is that the front end will send a numeric type for `department_code` (which would fail JSON binding on a `string` property), no extra annotation is needed. Clarify the exact front-end payload shape.

3. **Column naming convention:** The ticket DB schema uses `department_name`, `department_code`, `created_at`, `updated_at`. The `BaseEntityWithLog` fields (`Created`, `LastModified`) are already named without the `_at` suffix in migrations. The plan maps `DepartmentName` → `department_name` and `DepartmentCode` → `department_code` via `HasColumnName()` in `DepartmentConfiguration`. The `Created`/`LastModified` column names inherited from `BaseEntityWithLog` will follow whatever the base configuration generates (typically the property name). Confirm whether `created_at`/`updated_at` column names are required for the DB schema or if `Created`/`LastModified` are acceptable.

4. **PATCH — partial vs full update:** The ticket says PATCH can accept `{ name }` alone or `{ departmentCode }` alone, or both. The current plan uses `DepartmentUpsertDto` with `[Required]` on both fields, which would reject a partial PATCH. Confirm whether PATCH should accept partial updates. If so, a separate `DepartmentPatchDto` with nullable (no `[Required]`) fields and service-layer null-check logic is needed.
