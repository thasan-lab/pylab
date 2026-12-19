# CFAA-1241 — Create Employee ID

## Metadata
- **Ticket**: CFAA-1241
- **Type**: Story
- **Priority**: (not specified in ticket data)
- **Date Planned**: 2026-05-05
- **Planned By**: onik.sagor@cefalo.com

## Business Context

The HR portal requires a structured, unique Employee ID for every employee. The ID encodes the employee's joining year, joining month, and department, combined with an auto-incrementing sequence number scoped to that unique combination. This allows HR to identify at a glance when and in which department an employee joined.

The Employee ID format is `{yy}{mm}{departmentCode}{incrementalNumber}`, where `yy` is the 2-digit joining year, `mm` is the 2-digit joining month, `departmentCode` is the 2-digit department code string stored on the Department entity, and `incrementalNumber` is a 3-digit zero-padded sequential counter (e.g. `001`, `002`). The counter is scoped per `yy + mm + departmentCode` group, meaning two employees joining in the same month and department share the same prefix and receive sequential counters.

Employee ID generation is triggered at user creation time (POST api/Users) if a valid `joiningDate` is supplied, and is regenerated on user update (PUT api/Users/{id}) if either `joiningDate` or `departmentCode` changes. The `departmentCode` is a required field for both create and update flows.

## Acceptance Criteria

1. POST `api/Users` accepts a required `departmentCode` string field in the request body.
2. When POST `api/Users` is called with a non-null `joiningDate`, the system generates and persists a unique `EmployeeID` on the user's `Profile` row using the format `{yy}{mm}{departmentCode}{incrementalNumber}`.
3. When POST `api/Users` is called with a null or missing `joiningDate`, `EmployeeID` is stored as NULL — this is not an error.
4. GET `api/Users/{id}/Profile` response includes an `employeeId` field (nullable string).
5. GET `api/Users/Active/Profiles` response includes an `employeeId` field (nullable string) on each profile entry.
6. POST `api/Profiles` accepts an optional `employeeId` field (nullable string). The value is saved as-is to the Profile row; no auto-generation is performed.
7. PUT `api/Users/{id}` accepts a required `departmentCode` string field.
8. PUT `api/Users/{id}`: if `joiningDate` or `departmentCode` changed compared to the existing record, the `EmployeeID` is regenerated.
9. PUT `api/Users/{id}`: if neither `joiningDate` nor `departmentCode` changed, the existing `EmployeeID` value is preserved unchanged (including NULL).
10. PUT `api/Users/{id}`: if `joiningDate` is changed to null, `EmployeeID` is set to NULL.
11. A duplicate `EmployeeID` value (caused by a race condition) is caught by the database UNIQUE constraint and results in an HTTP 400 Bad Request response (per the project's global exception middleware mapping for SQL error 2601).
12. Missing `departmentCode` in POST or PUT `api/Users` results in an HTTP 400 Bad Request response.
13. The `incrementalNumber` counter is always 3-digit zero-padded (e.g. `001`, not `1`).
14. Backdated `joiningDate` correctly determines the prefix group and appends to the highest existing counter in that group.
15. The `EmployeeID` column is UNIQUE and NULLABLE in the `Profile` table.

## Scope & Boundaries

### In Scope
- Adding `EmployeeID` column (VARCHAR, UNIQUE, NULLABLE) to the `Profile` table via a new EF Core migration.
- Adding `EmployeeID` property to the `Profile` domain entity.
- Adding `EmployeeID` property to the `ProfileConfiguration` (uniqueness constraint).
- New `IEmployeeIdService` / `EmployeeIdService` in `Services/EmployeeId/` responsible for ID generation logic.
- Adding `departmentCode` (required string) to `UserUpsertDto` (used by both POST and PUT `api/Users`).
- Modifying `UserService.CreateUserAsync` to pass `departmentCode` and `joiningDate` to the new service and store the result on `Profile`.
- Modifying `UserService.UpdateUserAsync` to detect changes in `joiningDate` or `departmentCode` and regenerate or nullify `EmployeeID` accordingly.
- Adding `employeeId` (nullable string) to `ProfileDto` and `ProfileViewOnlyDto`.
- Adding `employeeId` (nullable string, optional/saved as-is) to `ProfileUpsertDto`.
- Updating `ProfileService.CreateOrUpdateProfileAsync` to persist the `employeeId` value from the DTO without auto-generation.
- Updating the AutoMapper `MappingProfile` to map the new fields.

### Out of Scope
- Backfill script for existing users without an `EmployeeID`.
- Department management API (already exists; this ticket only reads the `Code` from that existing data).
- Frontend changes.
- Changing the Department entity or its APIs.

### Assumptions
- The `departmentCode` in `UserUpsertDto` is the string value from `Department.Code` (e.g. `"ENG"`). The service looks up the Department by this code to validate it exists before generating the ID.
- Department lookup by `Code` is needed in `EmployeeIdService`; the `IDepartmentRepository` already exists and can be injected.
- The `Profile` table uses EF's `UpdateWithLogAsync` path which requires the tracked entity; the UNIQUE constraint on `EmployeeID` will bubble up as a `DbUpdateException` with SQL error 2601 → HTTP 400 via global middleware (not 409 as stated in the ticket — this is a project convention difference that must be raised as an open question).
- The `ProfileUpsertDto.employeeId` field is optional and saved directly — callers may leave it null.
- `departmentCode` on `UserUpsertDto` is a string, not an int FK reference, matching the pattern used in `DepartmentUpsertDto.DepartmentCode`.

## Architecture & Design Decisions

**New `EmployeeIdService`:** Generation logic (computing the prefix, querying `Profile` for the current max counter in that prefix group, incrementing, zero-padding) lives entirely in a new `IEmployeeIdService` / `EmployeeIdService` class in `Cefalo.AttendanceManagement.Services/EmployeeId/`. This keeps `UserService` focused on orchestration and satisfies the rule that no business logic goes in repositories.

**Counter query is a repository concern:** `EmployeeIdService` needs to find the highest existing `EmployeeID` that starts with a given prefix. It calls `IProfileRepository` directly (repositories are injectable into services). A new `GetMaxEmployeeIdWithPrefixAsync(string prefix)` method is added to `IProfileRepository` / `ProfileRepository`.

**Department validation:** When `departmentCode` is provided, `EmployeeIdService` validates the code exists in the `Department` table by calling `IDepartmentRepository.FirstOrDefaultAsync(d => d.Code == departmentCode)`. If the department does not exist, it throws `BadRequestException("Invalid departmentCode")`.

**Transaction scope:** Both `CreateUserAsync` and `UpdateUserAsync` already use `await using var transaction`. The `EmployeeID` is computed before `SaveChangesAsync` and stored on the `Profile` entity within the existing transaction, so no additional transaction nesting is required.

**UNIQUE constraint:** The uniqueness of `EmployeeID` is enforced at the database level via a unique index. The global `DbUpdateException` handler maps SQL error 2601 to HTTP 400. No extra service-level duplicate check is needed (doing so would introduce a TOCTOU race anyway).

**EmployeeID NULL behaviour:** `null` joining date → `null` EmployeeID. No error, no department lookup. `departmentCode` is still required in the DTO (validated by `[Required]`) but the service only uses it when `joiningDate` is non-null.

**Wait — clarification on `departmentCode` validation when `joiningDate` is null:** Because `departmentCode` is `[Required]` on the DTO, a missing value always returns 400. However, when `joiningDate` is null, the `departmentCode` value is accepted but not used for ID generation. This is consistent with the ticket's "missing departmentCode → 400" rule while allowing creation of users with a department code but no joining date.

## Impacted Areas

| Layer | Project | File(s) / Component(s) | Change Type |
|---|---|---|---|
| Domain | Cefalo.AttendanceManagement.DomainModel | `Profile.cs` | Modify — add `EmployeeID` property |
| DB Config | Cefalo.AttendanceManagement.DB | `Configurations/ProfileConfiguration.cs` | Modify — add unique index for `EmployeeID` |
| DB Context | Cefalo.AttendanceManagement.DB | `AttendanceManagementContext.cs` | Modify — add unique index in `OnModelCreating` |
| DB Migration | Cefalo.AttendanceManagement.DB | `Migrations/{timestamp}_AddEmployeeIdToProfile.cs` | New |
| DTO | Cefalo.AttendanceManagement.DataTransferObjects | `User/UserUpsertDto.cs` | Modify — add `DepartmentCode` |
| DTO | Cefalo.AttendanceManagement.DataTransferObjects | `Profile/ProfileDto.cs` | Modify — add `EmployeeId` |
| DTO | Cefalo.AttendanceManagement.DataTransferObjects | `Profile/ProfileViewOnlyDto.cs` | Modify — add `EmployeeId` |
| DTO | Cefalo.AttendanceManagement.DataTransferObjects | `Profile/ProfileUpsertDto.cs` | Modify — add `EmployeeId` |
| Repository Interface | Cefalo.AttendanceManagement.Repositories | `Profile/IProfileRepository.cs` | Modify — add `GetMaxEmployeeIdWithPrefixAsync` |
| Repository Impl | Cefalo.AttendanceManagement.Repositories | `Profile/ProfileRepository.cs` | Modify — implement `GetMaxEmployeeIdWithPrefixAsync` |
| Service Interface | Cefalo.AttendanceManagement.Services | `EmployeeId/IEmployeeIdService.cs` | New |
| Service Impl | Cefalo.AttendanceManagement.Services | `EmployeeId/EmployeeIdService.cs` | New |
| Service Impl | Cefalo.AttendanceManagement.Services | `User/UserService.cs` | Modify — `CreateUserAsync`, `UpdateUserAsync` |
| Service Impl | Cefalo.AttendanceManagement.Services | `Profile/ProfileService.cs` | Modify — `CreateOrUpdateProfileAsync` to persist `employeeId` from DTO |
| AutoMapper | Cefalo.AttendanceManagement.Services | `Mapping/MappingProfile.cs` | Modify — map `EmployeeID` in profile maps |
| DI Registration | Cefalo.AttendanceManagement.Api | `Configuration/AttendanceManagementDependencyConfiguration.cs` | Modify — register `IEmployeeIdService` |

## Implementation Steps

### Step 1 — Add `EmployeeID` property to the `Profile` domain entity

**Files to modify:**
- `Cefalo.AttendanceManagement.DomainModel/Profile.cs`

**Changes:**
Add the following property to the `Profile` class (after `LinkedInLink`):

```csharp
[MaxLength(20)]
public string EmployeeID { get; set; }
```

The length 20 comfortably covers the format `{2}{2}{2+}{3}` = at minimum 9 characters and allows for department codes up to 11 characters.

**Standards:** Entity properties use PascalCase. `[MaxLength]` annotations on the entity are informational; the binding constraint lives in `ProfileConfiguration`.

**Acceptance test:** The project builds with no errors after this change.

---

### Step 2 — Update `ProfileConfiguration` to declare the column type and unique index

**Files to modify:**
- `Cefalo.AttendanceManagement.DB/Configurations/ProfileConfiguration.cs`
- `Cefalo.AttendanceManagement.DB/AttendanceManagementContext.cs`

**Changes to `ProfileConfiguration.cs`:**
Inside `Configure(EntityTypeBuilder<Profile> builder)`, before `base.Configure(builder)`, add:

```csharp
builder.Property(p => p.EmployeeID)
    .HasColumnType("varchar(20)")
    .IsRequired(false);
```

**Changes to `AttendanceManagementContext.cs` — inside `OnModelCreating`:**
Add a unique index (matching the existing pattern for other entities):

```csharp
modelBuilder.Entity<Profile>()
    .HasIndex(p => p.EmployeeID)
    .IsUnique()
    .HasFilter("[EmployeeID] IS NOT NULL");
```

The `HasFilter` clause is critical: SQL Server's filtered unique index allows multiple NULL values, which is required since most existing profiles will have `EmployeeID = NULL` after the migration.

**Standards:** All EF mapping lives in `IEntityTypeConfiguration<T>` classes or `OnModelCreating` for indexes, per `Docs/Core/04-architecture-rules.md`.

**Acceptance test:** `dotnet ef migrations add Test` produces a migration that includes an `AddColumn` for `EmployeeID` and a `CreateIndex` with a filter condition. Drop the test migration file before proceeding to Step 3.

---

### Step 3 — Create the EF Core migration

**Action:** Run the following from the solution root (requires a connected local DB):

```
dotnet ef migrations add AddEmployeeIdToProfile --project Cefalo.AttendanceManagement.DB --startup-project Api/Cefalo.AttendanceManagement.Api
```

**Expected migration name:** `{timestamp}_AddEmployeeIdToProfile`

**Expected `Up()` content:**
```csharp
migrationBuilder.AddColumn<string>(
    name: "EmployeeID",
    table: "Profile",
    type: "varchar(20)",
    maxLength: 20,
    nullable: true);

migrationBuilder.CreateIndex(
    name: "IX_Profile_EmployeeID",
    table: "Profile",
    column: "EmployeeID",
    unique: true,
    filter: "[EmployeeID] IS NOT NULL");
```

**Expected `Down()` content:**
```csharp
migrationBuilder.DropIndex(
    name: "IX_Profile_EmployeeID",
    table: "Profile");

migrationBuilder.DropColumn(
    name: "EmployeeID",
    table: "Profile");
```

All existing rows default to NULL — no data migration needed. Never manually edit the generated migration file.

**Acceptance test:** Migration file exists with correct `Up()` and `Down()` methods. `dotnet build` passes.

---

### Step 4 — Add `GetMaxEmployeeIdWithPrefixAsync` to `IProfileRepository` and `ProfileRepository`

**Files to modify:**
- `Cefalo.AttendanceManagement.Repositories/Profile/IProfileRepository.cs`
- `Cefalo.AttendanceManagement.Repositories/Profile/ProfileRepository.cs`

**Changes to `IProfileRepository.cs`:**
Add method signature:

```csharp
Task<string> GetMaxEmployeeIdWithPrefixAsync(string prefix);
```

**Changes to `ProfileRepository.cs`:**
Add the implementation. The method finds the lexicographically largest `EmployeeID` that starts with the given prefix:

```csharp
public async Task<string> GetMaxEmployeeIdWithPrefixAsync(string prefix)
{
    return await Context.Profile
        .AsNoTracking()
        .Where(p => p.EmployeeID != null && p.EmployeeID.StartsWith(prefix))
        .Select(p => p.EmployeeID)
        .OrderByDescending(id => id)
        .FirstOrDefaultAsync();
}
```

**Standards:** Repositories perform data access only. No business logic (increment calculation) lives here — only the raw query. `AsNoTracking()` on all reads. Async method ends in `Async` suffix.

**Acceptance test:** Method compiles and returns `null` when no matching rows exist (the `FirstOrDefaultAsync` default for `string`).

---

### Step 5 — Create `IEmployeeIdService` and `EmployeeIdService`

**Files to create:**
- `Cefalo.AttendanceManagement.Services/EmployeeId/IEmployeeIdService.cs`
- `Cefalo.AttendanceManagement.Services/EmployeeId/EmployeeIdService.cs`

**`IEmployeeIdService.cs`:**

```csharp
using System;
using System.Threading.Tasks;

namespace Cefalo.AttendanceManagement.Services.EmployeeId
{
    public interface IEmployeeIdService
    {
        /// <summary>
        /// Generates an Employee ID for the given joining date and department code.
        /// Returns null if joiningDate is null.
        /// Throws BadRequestException if departmentCode does not match any Department.
        /// </summary>
        Task<string> GenerateEmployeeIdAsync(DateTime? joiningDate, string departmentCode);
    }
}
```

**`EmployeeIdService.cs`:**

```csharp
using System;
using System.Threading.Tasks;
using Cefalo.AttendanceManagement.Common.Exceptions;
using Cefalo.AttendanceManagement.Repositories.Department;
using Cefalo.AttendanceManagement.Repositories.Profile;

namespace Cefalo.AttendanceManagement.Services.EmployeeId
{
    public class EmployeeIdService : IEmployeeIdService
    {
        private readonly IProfileRepository _profileRepository;
        private readonly IDepartmentRepository _departmentRepository;

        public EmployeeIdService(
            IProfileRepository profileRepository,
            IDepartmentRepository departmentRepository)
        {
            _profileRepository = profileRepository;
            _departmentRepository = departmentRepository;
        }

        public async Task<string> GenerateEmployeeIdAsync(DateTime? joiningDate, string departmentCode)
        {
            if (!joiningDate.HasValue)
                return null;

            var department = await _departmentRepository.FirstOrDefaultAsync(
                d => d.Code == departmentCode);

            if (department == null)
                throw new BadRequestException($"Department with code '{departmentCode}' does not exist.");

            var yy = joiningDate.Value.ToString("yy");   // e.g. "23"
            var mm = joiningDate.Value.ToString("MM");   // e.g. "01"
            var prefix = $"{yy}{mm}{department.Code}";

            var maxExistingId = await _profileRepository.GetMaxEmployeeIdWithPrefixAsync(prefix);

            int nextCounter = 1;
            if (maxExistingId != null)
            {
                var counterPart = maxExistingId.Substring(prefix.Length);
                if (int.TryParse(counterPart, out var existingCounter))
                    nextCounter = existingCounter + 1;
            }

            return $"{prefix}{nextCounter:D3}";
        }
    }
}
```

**Key rules:**
- Returns `null` when `joiningDate` is null — caller stores `null` in the `Profile`.
- Validates department existence; throws `BadRequestException` if not found (→ HTTP 400).
- The `prefix` uses `department.Code` from the DB entity (the canonical source of truth), not the raw `departmentCode` string from the DTO, to ensure consistent casing.
- Counter is formatted `D3` (zero-padded 3 digits).
- No transaction management here — caller (`UserService`) manages the transaction.

**Standards:** Business logic belongs in services. All async methods end with `Async`. Private fields use `_camelCase`. No `try/catch` for domain exceptions.

**Acceptance test:** Unit tests (see Testing Plan) verify: null joiningDate returns null, valid inputs produce correct format, counter increments from existing max.

---

### Step 6 — Register `EmployeeIdService` in DI

**Files to modify:**
- `Api/Cefalo.AttendanceManagement.Api/Configuration/AttendanceManagementDependencyConfiguration.cs`

**Change:**
Add the following registration alongside other service registrations:

```csharp
services.AddScoped<IEmployeeIdService, EmployeeIdService>();
```

Also add the required `using` statement:
```csharp
using Cefalo.AttendanceManagement.Services.EmployeeId;
```

**Standards:** All services registered as `AddScoped<I, Impl>()` per `Docs/Core/04-architecture-rules.md`.

**Acceptance test:** `dotnet build` passes. Application starts without DI resolution errors.

---

### Step 7 — Update `UserUpsertDto` to include `DepartmentCode`

**Files to modify:**
- `Cefalo.AttendanceManagement.DataTransferObjects/User/UserUpsertDto.cs`

**Change:**
Add the required property:

```csharp
[Required]
public string DepartmentCode { get; set; }
```

Place it after `JoiningDate` for readability.

**Standards:** Validation attributes (`[Required]`) belong on DTOs, not entities. Per `Docs/Source/attendance-management.md`.

**Acceptance test:** POST `api/Users` without `departmentCode` in the body returns HTTP 400 Bad Request (model validation). `dotnet build` passes.

---

### Step 8 — Update `UserService.CreateUserAsync` to generate and store `EmployeeID`

**Files to modify:**
- `Cefalo.AttendanceManagement.Services/User/UserService.cs`

**Changes:**

1. Inject `IEmployeeIdService` into the constructor:
   - Add `private readonly IEmployeeIdService _employeeIdService;` field.
   - Add `IEmployeeIdService employeeIdService` parameter to the constructor.
   - Assign `_employeeIdService = employeeIdService;`.

2. Modify `CreateUserAsync` inside the transaction block, after the user is created and before the profile is saved:

```csharp
var employeeId = await _employeeIdService.GenerateEmployeeIdAsync(
    userDto.JoiningDate, userDto.DepartmentCode);

var profileToSave = new DomainModel.Profile
{
    UserId = createdUser.Id,
    DisplayName = userDto.DisplayName,
    EmployeeID = employeeId
};
```

**Important:** The `EmployeeIdService.GenerateEmployeeIdAsync` call must happen **inside** the existing transaction block (within the `try`) so that any `BadRequestException` (invalid department) rolls back the user creation. However, be careful: per `Docs/Core/04-architecture-rules.md`, do not perform external I/O while a DB transaction is open. The department lookup is a DB read on the same context — this is acceptable.

**Standards:** Business logic orchestration belongs in the service. No try/catch for domain exceptions in controllers.

**Acceptance test:** POST `api/Users` with valid `joiningDate` and valid `departmentCode` creates a user with a non-null `EmployeeID` matching the expected format. POST with `joiningDate: null` creates a user with `EmployeeID = NULL`.

---

### Step 9 — Update `UserService.UpdateUserAsync` to regenerate or preserve `EmployeeID`

**Files to modify:**
- `Cefalo.AttendanceManagement.Services/User/UserService.cs`

**Logic for the `else` branch of `UpdateUserAsync` (where `existingProfile != null`):**

Before updating the profile, compare the current values to the incoming values:

```csharp
bool joiningDateChanged = existingUser.JoiningDate != userDto.JoiningDate;
bool departmentCodeChanged = existingProfile.EmployeeID == null
    ? true  // if there was no EmployeeID, always try to (re)generate
    : !DoesExistingEmployeeIdMatchDepartment(existingProfile.EmployeeID, userDto.DepartmentCode, userDto.JoiningDate);

// Simplified correct logic:
bool joiningDateChanged = existingUser.JoiningDate != userDto.JoiningDate;

// Extract the department code portion from the existing EmployeeID to detect change
// Safe approach: just recalculate if joiningDate or departmentCode appears to have changed
string newEmployeeId;
if (joiningDateChanged || HasDepartmentCodeChanged(existingProfile.EmployeeID, userDto.DepartmentCode, existingUser.JoiningDate))
{
    newEmployeeId = await _employeeIdService.GenerateEmployeeIdAsync(
        userDto.JoiningDate, userDto.DepartmentCode);
}
else
{
    newEmployeeId = existingProfile.EmployeeID; // preserve as-is, including NULL
}

var profileToUpdate = Mapper.Map<DomainModel.Profile>(existingProfile);
profileToUpdate.DisplayName = userDto.DisplayName;
profileToUpdate.EmployeeID = newEmployeeId;
```

**`HasDepartmentCodeChanged` helper (private method on `UserService`):**

To detect if the department code changed, decode it from the existing `EmployeeID` if non-null. The EmployeeID format is `{yy}{mm}{code}{counter}` where `yy` = 2 chars, `mm` = 2 chars, `counter` = 3 chars (last 3). The code sits in the middle. Given the joining date from the existing user, extract the prefix and compare:

```csharp
private bool HasDepartmentCodeChanged(string existingEmployeeId, string newDepartmentCode, DateTime? existingJoiningDate)
{
    if (existingEmployeeId == null) return true; // no existing ID, treat as changed to trigger generation
    if (!existingJoiningDate.HasValue) return true;

    var yy = existingJoiningDate.Value.ToString("yy");
    var mm = existingJoiningDate.Value.ToString("MM");
    var datePrefix = $"{yy}{mm}";

    if (!existingEmployeeId.StartsWith(datePrefix)) return true;

    // The code is everything between the date prefix and the last 3 digits
    var withoutDate = existingEmployeeId.Substring(datePrefix.Length);
    if (withoutDate.Length <= 3) return true;
    var existingCode = withoutDate.Substring(0, withoutDate.Length - 3);

    return !string.Equals(existingCode, newDepartmentCode, StringComparison.OrdinalIgnoreCase);
}
```

**Edge case — `joiningDate` changed to null:** `GenerateEmployeeIdAsync` returns `null` when `joiningDate` is null, so `newEmployeeId = null` is stored. This is correct.

**When `existingProfile == null`:** The new profile creation path already handles this — it calls `GenerateEmployeeIdAsync` in the same way as `CreateUserAsync`:

```csharp
var employeeId = await _employeeIdService.GenerateEmployeeIdAsync(
    userDto.JoiningDate, userDto.DepartmentCode);

var profileToAdd = new DomainModel.Profile
{
    UserId = userDto.Id,
    DisplayName = userDto.DisplayName,
    EmployeeID = employeeId
};
```

**Acceptance test:** PUT `api/Users/{id}` changing `joiningDate` triggers regeneration. PUT with same `joiningDate` and `departmentCode` preserves existing `EmployeeID`. PUT with `joiningDate: null` sets `EmployeeID = null`.

---

### Step 10 — Update `ProfileUpsertDto` and `ProfileService.CreateOrUpdateProfileAsync`

**Files to modify:**
- `Cefalo.AttendanceManagement.DataTransferObjects/Profile/ProfileUpsertDto.cs`
- `Cefalo.AttendanceManagement.Services/Profile/ProfileService.cs`

**Changes to `ProfileUpsertDto.cs`:**
Add optional nullable property:

```csharp
public string EmployeeId { get; set; }
```

No `[Required]` attribute — this is optional and saved as-is.

**Changes to `ProfileService.cs` — `CreateOrUpdateProfileAsync`:**
After locating the existing profile entity (or creating a new one), set `EmployeeID` from the DTO when the field is provided. Add this assignment wherever the profile entity properties are being set:

```csharp
// Only update EmployeeID if the caller explicitly provided a value.
// Null means the caller did not provide it OR intentionally set it to null.
// Per business rule: POST /api/Profiles saves as-is.
if (profileUpsertDto.EmployeeId != null)
{
    profile.EmployeeID = profileUpsertDto.EmployeeId;
}
```

**Important:** Read `ProfileService.CreateOrUpdateProfileAsync` in full before modifying to understand the exact location to add this. The method is complex (handles photo upload, skill updates, education info, etc.). The `EmployeeID` assignment should be placed alongside other profile scalar property assignments.

**Standards:** No business logic in this path — just save the caller-provided value. Per ticket: "saved as-is, no auto-generation".

**Acceptance test:** POST `api/Profiles` with `employeeId: "2301ENG001"` stores that exact value in the `Profile.EmployeeID` column. POST without `employeeId` leaves the column unchanged.

---

### Step 11 — Update AutoMapper `MappingProfile` to include `EmployeeID` mappings

**Files to modify:**
- `Cefalo.AttendanceManagement.Services/Mapping/MappingProfile.cs`

**Changes:**
Locate the `CreateProfileMaps()` private method and update the relevant map definitions:

1. `Profile` → `ProfileDto`: Add `.ForMember(d => d.EmployeeId, o => o.MapFrom(s => s.EmployeeID))` (or rely on AutoMapper convention if names match after adding the property — they will not match due to `ID` vs `Id` casing difference, so an explicit mapping is needed).

2. `Profile` → `ProfileViewOnlyDto`: Same mapping for `EmployeeId`.

3. `ProfileUpsertDto` → `Profile` (if this map exists): Add `.ForMember(d => d.EmployeeID, o => o.MapFrom(s => s.EmployeeId))`.

**Note:** First read the `CreateProfileMaps()` method fully to confirm which maps exist and whether implicit name matching already handles the mapping. If the DTO property is named `EmployeeId` and the entity property is `EmployeeID`, AutoMapper's default matching is case-insensitive and will resolve them automatically. Verify by running the app and checking for AutoMapper configuration validation errors.

**Standards:** All entity↔DTO mappings live in `MappingProfile.cs`. Per `Docs/Source/attendance-management.md`.

**Acceptance test:** AutoMapper configuration validation (run via `dotnet test` or app startup) does not throw. `GET api/Users/{id}/Profile` response includes `employeeId` field.

---

### Step 12 — Update `ProfileDto` and `ProfileViewOnlyDto` to include `EmployeeId`

**Files to modify:**
- `Cefalo.AttendanceManagement.DataTransferObjects/Profile/ProfileDto.cs`
- `Cefalo.AttendanceManagement.DataTransferObjects/Profile/ProfileViewOnlyDto.cs`

**Changes to `ProfileDto.cs`:**
Add property (nullable string):

```csharp
public string EmployeeId { get; set; }
```

**Changes to `ProfileViewOnlyDto.cs`:**
Add property (nullable string):

```csharp
public string EmployeeId { get; set; }
```

**Standards:** DTOs cross the API boundary. Domain entities never leave a controller.

**Acceptance test:** GET `api/Users/{id}/Profile` and GET `api/Users/Active/Profiles` responses include the `employeeId` field in the JSON.

---

## Database / Migration Plan

**Schema change:** Add `EmployeeID` column to the `Profile` table.

| Property | Value |
|---|---|
| Column name | `EmployeeID` |
| Table | `Profile` |
| Type | `varchar(20)` |
| Nullable | Yes (NULL) |
| Unique | Yes (filtered: `WHERE EmployeeID IS NOT NULL`) |
| Default for existing rows | NULL |

**Migration name:** `{timestamp}_AddEmployeeIdToProfile`

**`Up()` operations:**
1. `AddColumn<string>` for `EmployeeID` on `Profile` table, nullable, varchar(20).
2. `CreateIndex` for `IX_Profile_EmployeeID`, unique, with filter `[EmployeeID] IS NOT NULL`.

**`Down()` operations:**
1. `DropIndex` `IX_Profile_EmployeeID` from `Profile`.
2. `DropColumn` `EmployeeID` from `Profile`.

The filtered unique index is required because SQL Server does not allow a standard unique index when multiple NULL values exist (which will be the case for all pre-existing profiles).

## API Contract

### Endpoints

| Method | Route | Auth Policy | Request DTO | Response DTO |
|---|---|---|---|---|
| POST | `/api/Users` | `IsHrOrAdmin` | `UserUpsertDto` (+ `departmentCode`) | `UserDto` |
| PUT | `/api/Users/{id}` | `IsHrOrAdmin` | `UserUpsertDto` (+ `departmentCode`) | `UserWithTeamDto` |
| GET | `/api/Users/{id}/Profile` | Authenticated | — | `ProfileDto` (+ `employeeId`) |
| GET | `/api/Users/Active/Profiles` | Authenticated | — | `ProfileViewOnlyDto[]` (+ `employeeId`) |
| POST | `/api/Profiles` | `IsHrOrAdmin` | `ProfileUpsertDto` (+ `employeeId`) | 200 OK |

### Request / Response Shapes

```json
// POST /api/Users — Request (new fields only)
{
  "departmentCode": "string — required, must match an existing Department.Code"
}

// POST /api/Profiles — Request (new field only)
{
  "employeeId": "string? — optional, nullable, saved as-is"
}

// GET /api/Users/{id}/Profile — Response (new field only)
{
  "employeeId": "string? — nullable"
}

// GET /api/Users/Active/Profiles — each profile entry (new field only)
{
  "employeeId": "string? — nullable"
}
```

## Validation Rules

All validation is handled via data annotation attributes on DTOs.

| DTO | Field | Rule |
|---|---|---|
| `UserUpsertDto` | `DepartmentCode` | `[Required]` — HTTP 400 if missing or empty |
| `ProfileUpsertDto` | `EmployeeId` | No annotation — field is optional/nullable |
| `ProfileDto` | `EmployeeId` | No annotation — response field |
| `ProfileViewOnlyDto` | `EmployeeId` | No annotation — response field |

Additional service-level validation in `EmployeeIdService.GenerateEmployeeIdAsync`:
- If `departmentCode` does not match any `Department.Code` in the DB → throws `BadRequestException` → HTTP 400.

## Authorization

No changes to existing authorization policies. All modified endpoints retain their existing `[Authorize]` attributes:

- `POST api/Users`: `[Authorize(PolicyName.IsHrOrAdmin)]` — unchanged.
- `PUT api/Users/{id}`: `[Authorize(PolicyName.IsHrOrAdmin)]` — unchanged.
- `GET api/Users/{id}/Profile`: `[Authorize]` (base) — unchanged.
- `GET api/Users/Active/Profiles`: `[Authorize]` (base) — unchanged.
- `POST api/Profiles`: `[Authorize(Policy = PolicyName.IsHrOrAdmin)]` — unchanged.

## Error Handling

| Scenario | Exception / Mechanism | HTTP Status |
|---|---|---|
| Missing `departmentCode` in POST/PUT `api/Users` | ASP.NET model validation (`[Required]`) | 400 Bad Request |
| `departmentCode` not found in Department table | `BadRequestException` in `EmployeeIdService` | 400 Bad Request |
| Duplicate `EmployeeID` (race condition) | `DbUpdateException` (SQL 2601) → `ExceptionResponseUtility` | 400 Bad Request |
| `joiningDate` is null | No error — `EmployeeID` stored as NULL | 200 / 201 |

**Note for reviewer:** The ticket specifies HTTP 409 Conflict for duplicate `EmployeeID`. However, the project's global exception middleware (`ExceptionResponseUtility.SetDbUpdateExceptionData`) maps SQL error 2601 (unique key violation) to HTTP **400 Bad Request** — not 409. Changing this mapping would affect all other unique constraints in the system. This discrepancy is listed as an Open Question.

All exceptions bubble up through the global exception middleware (`AttendanceManagementExceptionConfiguration`). No `try/catch` blocks in controllers.

## Testing Plan

Create or extend test files in the corresponding test project. Follow `Docs/Standards/testing.md` and `Docs/Core/07-testing-rules.md`.

### `EmployeeIdServiceTests`

**Location:** `Tests/Cefalo.AttendanceManagement.Services.Tests/EmployeeId/EmployeeIdServiceTests.cs`

| Test Case | Arrange | Act | Assert |
|---|---|---|---|
| `GenerateEmployeeIdAsync_NullJoiningDate_ReturnsNull` | Any department code | `GenerateEmployeeIdAsync(null, "ENG")` | Returns `null` |
| `GenerateEmployeeIdAsync_InvalidDepartmentCode_ThrowsBadRequestException` | `IDepartmentRepository.FirstOrDefaultAsync` returns null | `GenerateEmployeeIdAsync(someDate, "INVALID")` | Throws `BadRequestException` |
| `GenerateEmployeeIdAsync_NoExistingIds_ReturnsCounterOf001` | Dept exists, `GetMaxEmployeeIdWithPrefixAsync` returns null | `GenerateEmployeeIdAsync(new DateTime(2023,1,15), "ENG")` | Returns `"2301ENG001"` |
| `GenerateEmployeeIdAsync_ExistingMaxIs002_ReturnsCounter003` | Dept exists, max returns `"2301ENG002"` | `GenerateEmployeeIdAsync(new DateTime(2023,1,15), "ENG")` | Returns `"2301ENG003"` |
| `GenerateEmployeeIdAsync_BackdatedJoiningDate_UsesCorrectPrefix` | Dept with code `"FIN"`, max returns null | `GenerateEmployeeIdAsync(new DateTime(2021,6,1), "FIN")` | Returns `"2106FIN001"` |

**Mocking strategy:** Mock `IProfileRepository` (for `GetMaxEmployeeIdWithPrefixAsync`) and `IDepartmentRepository` (for `FirstOrDefaultAsync`) using Moq.

### `UserServiceTests` (extend existing)

| Test Case | Arrange | Act | Assert |
|---|---|---|---|
| `CreateUserAsync_ValidJoiningDateAndDeptCode_SetsEmployeeIdOnProfile` | Valid ATT sys ID, `IEmployeeIdService` returns `"2301ENG001"` | `CreateUserAsync(dto)` | Profile added to repo has `EmployeeID = "2301ENG001"` |
| `CreateUserAsync_NullJoiningDate_SetsEmployeeIdToNull` | Valid ATT sys ID, `IEmployeeIdService` returns null | `CreateUserAsync(dto with null JoiningDate)` | Profile added to repo has `EmployeeID = null` |
| `UpdateUserAsync_JoiningDateChanged_RegeneratesEmployeeId` | Existing user with joiningDate=2023-01, dto has joiningDate=2023-02 | `UpdateUserAsync(dto)` | `IEmployeeIdService.GenerateEmployeeIdAsync` called; profile updated with new ID |
| `UpdateUserAsync_NeitherDateNorDeptChanged_PreservesExistingEmployeeId` | Existing profile has `EmployeeID="2301ENG001"`, dto same joiningDate and deptCode | `UpdateUserAsync(dto)` | Profile updated with `EmployeeID="2301ENG001"` (unchanged) |
| `UpdateUserAsync_JoiningDateChangedToNull_SetsEmployeeIdToNull` | Existing user has joiningDate set, dto has JoiningDate=null | `UpdateUserAsync(dto)` | Profile updated with `EmployeeID=null` |

## Definition of Done Checklist

- [ ] `dotnet build` passes with no errors or new warnings
- [ ] All new async methods use the `Async` suffix
- [ ] All new private fields use `_camelCase`
- [ ] No domain entities returned from controllers — DTOs only
- [ ] No business logic in repositories (`GetMaxEmployeeIdWithPrefixAsync` is a query only)
- [ ] New AutoMapper mappings added for `EmployeeID` / `EmployeeId` fields
- [ ] `EmployeeIdService` registered as `AddScoped<IEmployeeIdService, EmployeeIdService>()` in `AttendanceManagementDependencyConfiguration`
- [ ] All modified endpoints retain their existing `[Authorize]` attributes
- [ ] Migration is reversible with a correct `Down()` method
- [ ] Filtered unique index (`WHERE EmployeeID IS NOT NULL`) used to allow multiple NULLs
- [ ] No existing migration files were modified
- [ ] Tests written and passing for `EmployeeIdService` and `UserService`
- [ ] Branch up to date with `Dev`

## Open Questions

1. **HTTP 409 vs 400 for duplicate `EmployeeID`:** The ticket specifies HTTP 409 Conflict for a duplicate Employee ID collision. The project's existing `ExceptionResponseUtility` maps SQL error 2601 (unique key violation) to HTTP 400 Bad Request. Changing this globally would affect all unique constraints. Should 409 be handled specifically for `EmployeeID` via a service-level pre-check, or is HTTP 400 acceptable per project convention?

2. **`departmentCode` required when `joiningDate` is null:** The implementation treats `departmentCode` as required via `[Required]` on `UserUpsertDto` regardless of whether `joiningDate` is provided. This means a caller must always supply a `departmentCode` even when they know it will not be used. Is this intentional, or should `departmentCode` be optional when `joiningDate` is null?

3. **Department code validation on PUT when preserving existing EmployeeID:** When `joiningDate` and `departmentCode` have not changed and the existing `EmployeeID` is preserved, the `departmentCode` in the DTO is still validated by `[Required]`. However, `EmployeeIdService.GenerateEmployeeIdAsync` is not called, so the department existence is not re-validated. Is a DB lookup to confirm the department still exists required in the "no-change" path?

4. **`UserService` constructor already has a `try/catch (Exception ex)` wrapping `CreateUserAsync` and `UpdateUserAsync`:** This pattern wraps all exceptions (including `BadRequestException` from `EmployeeIdService`) in another `BadRequestException`. This means an invalid `departmentCode` would still surface as HTTP 400 but with the `EmployeeIdService`'s message wrapped. Confirm this is acceptable, or refactor to only catch `DbUpdateException` / specific transient failures.
