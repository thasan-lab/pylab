# CFAA-1293 — [BE]: Fix exit time inconsistency for attendance records

## Metadata
- **Ticket**: [CFAA-1293](https://cefalo.atlassian.net/browse/CFAA-1293)
- **Type**: Task
- **Date Planned**: 2026-06-01
- **Planned By**: nandan.bhowmick@cefalo.com

---

## Business Context

The attendance sync pipeline reads raw biometric punch records from the UNIS source system and writes them into the `Attendance` table. A business rule normalises very early arrivals: if an employee enters before the default office start time (typically 07:30), `StartTime` is stored as the default office start time rather than the actual punch-in time.

However, the same normalisation was never applied to `EndTime`. If an employee enters **and exits** before the default office start time (e.g. punches in at 06:50 and out at 07:10), the stored record ends up with `StartTime = "07:30"` and `EndTime = "07:10"` — logically inverted. `CalculateTotalWorkingHour` sees a negative span and falls back to `TimeSpan.Zero`, causing the employee to appear as Absent or NotLoggedOut even though they physically visited the office.

The same gap exists in the **manual admin edit path**: `UpdateAttendanceAsync` accepts raw time strings from HR, passes them through a format-only regex check, and writes them directly to the database — with no clamping. A partial edit (e.g. HR corrects only `StartTime` but leaves the raw `EndTime`) produces the same inverted state through the manual path.

---

## Acceptance Criteria

1. When a user's raw `StartTime` is before the default office start time **and** their raw `EndTime` is also before the default office start time (and `EndTime` is not midnight), both `StartTime` and `EndTime` are stored as the default office start time — in **both the sync path and the manual edit path**.
2. When raw `StartTime` is before the default office start time but `EndTime` is at or after it, only `StartTime` is clamped; `EndTime` is stored as-is (existing behaviour preserved).
3. When raw `StartTime` is at or after the default office start time, neither time is modified.
4. When `EndTime` is `"00:00"` (midnight — employee has not exited yet), it is **never clamped**; it remains `"00:00"` so the `NotLoggedOut` status is correctly computed downstream.
5. No new API endpoints, DTOs, or database migrations are introduced.
6. `dotnet build` passes with no new warnings or errors.

---

## Scope & Boundaries

### In Scope

| Method | File | Reason |
|---|---|---|
| `SaveAttendanceDataByDateAsync` | `Cefalo.AttendanceManagement.Services/Attendance/AttendanceService.cs` | Sync path — original scope |
| `UpdateAttendanceAsync` | Same file | Manual admin edit path — discovered during testing; same root cause |

### Out of Scope
- `SyncAttendanceDataByDateAsync`, `SyncAttendanceDataByDateRangeAsync` — orchestrators, no logic changes needed.
- `CalculateTotalWorkingHour`, `GetAttendanceStatus` — display/calculation logic is correct once stored values are fixed.
- Database migrations — no schema changes.
- Historical record backfill — records persisted before this fix with inverted times are a separate decision.
- After-midnight exit handling (e.g. `EndTime = "01:00"` with `StartTime = "08:00"`) — separate concern, separate ticket.

---

## Architecture & Design Decisions

Both fixes live entirely in the Service layer (`AttendanceService.cs`). No other layer is involved.

`IOfficeTimingService` is already injected in `AttendanceService`'s constructor (line ~68). `UpdateAttendanceAsync` can call `officeTimingService.GetAllAsync()` and filter by `IsDefaultOfficeTiming == true` — the same pattern used in `SaveAttendanceDataByDateAsync` (lines 850–851). No new dependency registration is needed.

The clamping in `UpdateAttendanceAsync` is applied to the domain entity **after** `Mapper.Map`, so AutoMapper's other field mappings are preserved. Only `StartTime` and `EndTime` are overwritten if they meet the clamp condition.

The per-field check (`TryParse` + midnight guard + `< defaultOfficeTime`) is identical for `StartTime` and `EndTime` and appears in both methods. Extract it as a private predicate helper to avoid duplication:

```csharp
private bool IsTimeLessThanDefaultOfficeTime(string time, TimeSpan defaultOfficeTime)
{
    if (DateTime.TryParse(time, out var parsedDateTime))
    {
        var parsedTime = parsedDateTime.TimeOfDay;
        return !DateTimeUtility.CheckIfTimeIsMidnight(parsedTime) && parsedTime < defaultOfficeTime;
    }
    return false;
}
```

`DateTime.TryParse` is used instead of `TimeSpan.TryParse` because the regex validator in `UpdateAttendanceAsync` permits a space after the colon (e.g. `"07: 30"`), which `TimeSpan.TryParse` silently fails on — meaning clamping would never fire in the manual edit path. `DateTime.TryParse` tolerates the variation and `.TimeOfDay` extracts the correct `TimeSpan` for comparison.

The helper accepts `defaultOfficeTime` as a parameter — it never calls `officeTimingService` itself. This preserves the single `GetAllAsync()` call in `SaveAttendanceDataByDateAsync` (which sits outside the `foreach` loop and is reused for every record in the batch). If the helper fetched it internally it would produce N extra DB calls.

---

## Impacted Areas

| Layer | Project | File | Change Type |
|---|---|---|---|
| Services | `Cefalo.AttendanceManagement.Services` | `Attendance/AttendanceService.cs` | Modify (2 methods) |

---

## Implementation Steps

### Step 1 — Add `IsTimeLessThanDefaultOfficeTime` private helper

Add this private method anywhere in `AttendanceService.cs` alongside the other private helpers (e.g. near `CalculateTotalWorkingHour`):

```csharp
private bool IsTimeLessThanDefaultOfficeTime(string time, TimeSpan defaultOfficeTime)
{
    if (DateTime.TryParse(time, out var parsedDateTime))
    {
        var parsedTime = parsedDateTime.TimeOfDay;
        return !DateTimeUtility.CheckIfTimeIsMidnight(parsedTime) && parsedTime < defaultOfficeTime;
    }
    return false;
}
```

---

### Step 2 — `SaveAttendanceDataByDateAsync` (sync path)

**Location:** Inside the `foreach (var record in syncAttendanceRecords)` loop, in the `if (user != null)` block. Replace the existing `isUserStartTimeLessThanDefaultStartTime` block and the `attendanceRecordToCreateOrUpdate` object initialiser (~lines 858–870).

**Current code:**
```csharp
var isUserStartTimeLessThanDefaultStartTime = false;
if (TimeSpan.TryParse(record.StartTime, out var userStartTime))
{
    isUserStartTimeLessThanDefaultStartTime = !DateTimeUtility.CheckIfTimeIsMidnight(userStartTime) && userStartTime < defaultOfficeTime;
}

var attendanceRecordToCreateOrUpdate = new DomainModel.Attendance
{
    UserId = user.Id,
    Date = date,
    StartTime = isUserStartTimeLessThanDefaultStartTime ? defaultOfficeTime.ToString(@"hh\:mm") : record.StartTime,
    EndTime = record.EndTime
};
```

**After fix:**
```csharp
var attendanceRecordToCreateOrUpdate = new DomainModel.Attendance
{
    UserId = user.Id,
    Date = date,
    StartTime = IsTimeLessThanDefaultOfficeTime(record.StartTime, defaultOfficeTime) ? defaultOfficeTime.ToString(@"hh\:mm") : record.StartTime,
    EndTime   = IsTimeLessThanDefaultOfficeTime(record.EndTime,   defaultOfficeTime) ? defaultOfficeTime.ToString(@"hh\:mm") : record.EndTime
};
```

Note: `defaultOfficeTime` is already computed at line 851, outside the `foreach` loop — no extra fetch needed.

---

### Step 3 — `UpdateAttendanceAsync` (manual admin edit path)

**Location:** Immediately after the `Mapper.Map` call (~line 784) and before `userService.GetUserByIdAsync`.

**Current code (relevant excerpt):**
```csharp
var attendanceToUpdate = Mapper.Map<DomainModel.Attendance>(attendance);
var user = await userService.GetUserByIdAsync(attendance.UserId);
```

**After fix:**
```csharp
var attendanceToUpdate = Mapper.Map<DomainModel.Attendance>(attendance);

var allOfficeTimes = await officeTimingService.GetAllAsync();
var defaultOfficeTime = allOfficeTimes.FirstOrDefault(ot => ot.IsDefaultOfficeTiming)?.OfficeStartTime ?? TimeSpan.Zero;

if (IsTimeLessThanDefaultOfficeTime(attendanceToUpdate.StartTime, defaultOfficeTime))
    attendanceToUpdate.StartTime = defaultOfficeTime.ToString(@"hh\:mm");

if (IsTimeLessThanDefaultOfficeTime(attendanceToUpdate.EndTime, defaultOfficeTime))
    attendanceToUpdate.EndTime = defaultOfficeTime.ToString(@"hh\:mm");

var user = await userService.GetUserByIdAsync(attendance.UserId);
```

---

## Verification

**Manual test cases:**

| StartTime (raw) | EndTime (raw) | defaultOfficeTime | Expected StartTime stored | Expected EndTime stored |
|---|---|---|---|---|
| `"06:50"` | `"07:10"` | `07:30` | `"07:30"` | `"07:30"` |
| `"06:50"` | `"08:00"` | `07:30` | `"07:30"` | `"08:00"` |
| `"06:50"` | `"00:00"` | `07:30` | `"07:30"` | `"00:00"` (not clamped) |
| `"08:00"` | `"17:00"` | `07:30` | `"08:00"` | `"17:00"` (untouched) |

Run `dotnet build` after applying both changes — expect zero new errors or warnings.

---

## Definition of Done

- [ ] `dotnet build` passes with no errors or new warnings
- [ ] `IsTimeLessThanDefaultOfficeTime` private helper added
- [ ] `SaveAttendanceDataByDateAsync` — uses helper for both `StartTime` and `EndTime`; existing `isUserStartTimeLessThanDefaultStartTime` block removed
- [ ] `UpdateAttendanceAsync` — fetches `defaultOfficeTime` once, uses helper for both times
- [ ] Helper never calls `officeTimingService` internally
- [ ] No new files, DTOs, migrations, or DI registrations
- [ ] Branch up to date with `Dev`
- [ ] PR description explains why the change was made
