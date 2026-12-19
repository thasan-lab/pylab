# CFAA-1277 — AI-Web [BE]: Attendance on weekends/holidays should also appear in the Normal Attendance view without filtering

## Metadata
- **Ticket**: [CFAA-1277](https://cefalo.atlassian.net/browse/CFAA-1277)
- **Type**: Story
- **Priority**: Not specified
- **Date Planned**: 2026-05-21
- **Planned By**: nandan.bhowmick@cefalo.com

---

## Business Context

Employee attendance is categorised into three views: Normal, Weekend, and Holiday. Currently, if an employee attends the office on a weekend or a public holiday, their attendance entry only appears in the Weekend or Holiday category. The Normal Attendance view — used by HR/Admin to review overall office presence — hard-removes every weekend and every public holiday row, making it impossible to see who actually came in on those days.

The same gap exists in the per-user attendance view: when an HR/Admin searches for a specific employee and browses the Normal tab, any check-in on a weekend or public holiday is silently excluded. This means the per-employee record shown to HR is also incomplete.

A first implementation addressed this by adding a `HasValidCheckIn(AttendanceDto)` helper that checked `!DateTimeUtility.CheckIfTimeIsMidnight(attendance.StartTime)` — the same sentinel used elsewhere in the codebase. However, this approach has a subtle failure mode: the sync system can store `StartTime = "00:00"` for an employee who nonetheless worked positive hours (for example, when the system records an entry whose raw punch-in time was recorded as midnight). In that case, `CheckIfTimeIsMidnight` returns `true` and the helper incorrectly classifies the employee as absent, suppressing their row from the Normal view even though they were physically present.

The correct signal for "employee actually attended that day" is **total working hours greater than zero minutes**, not `StartTime`. This plan describes the single-line fix required to switch the helper to that signal.

---

## Acceptance Criteria

1. Employees with a valid check-in on a Saturday or Sunday appear in the Normal Attendance category for that date in both the all-users view and the per-user view — including employees whose `StartTime` is stored as `"00:00"` but whose total working hours are greater than zero.
2. Employees with a valid check-in on a public holiday appear in the Normal Attendance category for that date in both views, under the same conditions.
3. Weekend entries continue to appear in the Weekend/Holiday category views unchanged — this change must not regress those views.
4. Holiday entries continue to appear in the Holiday category views unchanged.
5. Employees who have zero total working hours on a weekend or public holiday (i.e. genuinely absent) do **not** appear in the Normal Attendance view for those days.
6. Sorting, `statusType` filtering, and `teamId` filtering in the Normal Attendance view continue to work correctly with the newly included entries.
7. The attendance summary (`GetUserAttendanceSummaryAsync`) is **not** affected — weekend/holiday check-in rows carry `StatusType` of `NonWorkingDay`, `PublicHoliday`, or `ExtraWorking`, none of which match `Absent` or `WorkFromHome`, so summary counters remain correct.
8. The export endpoints (`GetUserAttendancesForExportAsync`, `GetAttendancesForExportAsync`) reflect the same updated behaviour since they delegate to the two modified methods.

---

## Scope & Boundaries

### In Scope
- Modify the body of the private static helper `HasValidCheckIn(AttendanceDto)` in `AttendanceService` to check `TotalWorkingHourInMinutes > 0` instead of inspecting `StartTime`.

### Out of Scope
- The call sites of `HasValidCheckIn` in `GetAttendancesAsync` and `GetUserAttendancesAsync` — these are already correct and require no changes.
- `GetUserAttendanceSummaryAsync` — no changes needed; analysis confirms summary counters are not impacted (see Architecture section).
- `GetAttendanceStatus` logic — already correctly assigns status types for non-working days.
- Database migrations — no schema changes.
- New controller endpoints or DTOs.
- Test projects — explicitly excluded per ticket instructions.

### Assumptions
- `TotalWorkingHourInMinutes` is populated before the post-processing filter runs. Confirmed: both `GetAttendancesAsync` (line 189) and `GetUserAttendancesAsync` (line 729) set `TotalWorkingHourInMinutes = $"{totalWorkingHour.TotalMinutes}"` inside the loop, before the `Where` clauses execute.
- The field is a `string` representation of a `double` (e.g. `"480"`, `"0"`, `"479.5"`). `double.TryParse` handles all these forms.
- An employee whose sync record has `StartTime = "00:00"` but non-zero working hours is considered to have attended. This is the business interpretation requested by the ticket.

---

## Architecture & Design Decisions

This is a pure **service-layer** change — one method body, no new files, no new dependencies.

**Why `TotalWorkingHourInMinutes > 0` instead of `StartTime != "00:00"`?**

`StartTime` is the raw string synced from the attendance hardware. The sync service can legitimately store `"00:00"` even when an employee worked, for example when the hardware reports a midnight punch-in or when the start-time capping logic in `SaveAttendanceDataByDateAsync` replaces an early punch-in with the default office start time and that default is `00:00`. Using `StartTime` as the attendance signal therefore produces false negatives.

`TotalWorkingHourInMinutes`, by contrast, is computed from `startTime.TimeOfDay` and `endTime.TimeOfDay` after both strings have been parsed. It reflects actual elapsed time as computed by `CalculateTotalWorkingHour`. If this value is `> 0`, the employee clocked in and out with a positive duration, which is the true definition of attendance.

**Why `double.TryParse`?**

`TotalWorkingHourInMinutes` is a `string` field on `AttendanceDto` (confirmed: `public string TotalWorkingHourInMinutes { get; set; }`). It is assigned as `$"{totalWorkingHour.TotalMinutes}"` where `TotalMinutes` is a `double`. `double.TryParse` handles integer-formatted strings (`"480"`), decimal strings (`"479.5"`), and the zero case (`"0"`) without throwing. If parsing fails for any unexpected reason, `TryParse` returns `false`, which correctly treats the record as having no attendance — a safe default.

**Impact on `GetUserAttendanceSummaryAsync`:**

This method calls `GetUserAttendancesAsync` with `IncludeWeekends = false` and `IncludeHolidays = false` (via `GetAllFilter()`). After the fix, weekend/holiday rows where `TotalWorkingHourInMinutes > 0` will pass through the filter and be included in the `attendances` list. The summary then counts:
- `absentCount`: rows where `StatusType == Absent`
- `workFromHomeCount`: rows where `StatusType == WorkFromHome`

Weekend/holiday check-in rows carry `StatusType` of `NonWorkingDay`, `PublicHoliday`, or `ExtraWorking` — none of which match `Absent` or `WorkFromHome`. The counters are therefore unaffected.

Reference: `Docs/Core/04-architecture-rules.md` § Layer responsibilities.

---

## Impacted Areas

| Layer | Project | File(s) / Component(s) | Change Type |
|---|---|---|---|
| Service | `Cefalo.AttendanceManagement.Services` | `Attendance/AttendanceService.cs` | Modify (one method body) |

---

## Implementation Steps

### Step 1 — Replace the body of `HasValidCheckIn` in `AttendanceService`

**File to modify:**
`Cefalo.AttendanceManagement.Services/Attendance/AttendanceService.cs`

**Current code (lines 259-260):**
```csharp
private static bool HasValidCheckIn(AttendanceDto attendance)
    => !DateTimeUtility.CheckIfTimeIsMidnight(attendance.StartTime);
```

**Replace with:**
```csharp
private static bool HasValidCheckIn(AttendanceDto attendance)
{
    return double.TryParse(attendance.TotalWorkingHourInMinutes, out var minutes) && minutes > 0;
}
```

**Why this is the only change needed:**

Both call sites already use `HasValidCheckIn` correctly:

- `GetAttendancesAsync` (lines 200-202):
  ```csharp
  var holidayDates = holidays.Select(h => h.Date.Date).ToHashSet();
  attendanceDtos = attendanceDtos.Where(a => !holidayDates.Contains(a.Date.Date) || HasValidCheckIn(a)).ToList();
  attendanceDtos = attendanceDtos.Where(a => !weekends.Contains(a.Date.DayOfWeek) || HasValidCheckIn(a)).ToList();
  ```

- `GetUserAttendancesAsync` (lines 737-745):
  ```csharp
  var holidayDates = holidays.Select(h => h.Date.Date).ToHashSet();
  if (!filter.IncludeHolidays)
  {
      attendanceDtos = attendanceDtos.Where(a => !holidayDates.Contains(a.Date.Date) || HasValidCheckIn(a)).ToList();
  }
  if (!filter.IncludeWeekends)
  {
      attendanceDtos = attendanceDtos.Where(a => !weekends.Contains(a.Date.DayOfWeek) || HasValidCheckIn(a)).ToList();
  }
  ```

No import changes are needed. `DateTimeUtility` was required by the old implementation; the new implementation uses only `double.TryParse` which is in the `System` namespace already imported.

**Coding standards:** `Docs/Core/05-coding-standards.md` — private static helpers, no side effects, pure computation.

**Acceptance test for this step:**

1. `dotnet build` passes with no errors and no new warnings.
2. Manually identify a user who has a DB row where `StartTime = "00:00"` and `EndTime` is non-zero (producing positive `TotalWorkingHour`). Call `GET /api/Attendances/{fromDate}/{toDate}` or `GET /api/Users/{id}/Attendances/{from}/{to}` covering that date. Confirm the row now appears in the response.
3. Identify a user with zero hours on a weekend/holiday. Confirm that row does NOT appear.

---

## Database / Migration Plan

NONE — no schema changes required.

---

## API Contract (if applicable)

No new or changed endpoints. Existing endpoints' response shape (`AttendanceDto`) is unchanged. After this fix the result sets may contain additional entries (weekend/holiday rows for employees with positive working hours), but each entry has the same fields as before.

| Method | Route | Auth Policy | Request | Response |
|---|---|---|---|---|
| GET | `/api/Attendances/{FromDate}/{ToDate}` | `IsHrOrAdmin` | `DateRange` (route) + `int? statusType`, `int? teamId` (query) | `IEnumerable<AttendanceDto>` — unchanged shape, may include more rows |
| GET | `/api/Users/{id}/Attendances/{FromDate}/{ToDate}` | `StandardUser` | `DateRange` (route) + `AttendanceFilter` (query) | `IEnumerable<AttendanceDto>` — unchanged shape, may include more rows |

---

## Validation Rules

No new DTOs introduced. No new validation rules required.

---

## Authorization

No change. Existing `[Authorize(PolicyName.IsHrOrAdmin)]` and `[Authorize(PolicyName.StandardUser)]` attributes are unmodified.

---

## Error Handling

No new error paths introduced. `double.TryParse` never throws — it returns `false` on failure, which correctly excludes the row (safe default). The global exception middleware handles all upstream failures unchanged.

---

## Testing Plan

Explicitly excluded per ticket instructions. No test projects are to be created or modified.

---

## Definition of Done Checklist

- [ ] `dotnet build` passes with no errors and no new warnings
- [ ] `HasValidCheckIn` uses `double.TryParse` on `TotalWorkingHourInMinutes` — `StartTime` is no longer referenced in this helper
- [ ] No new async methods added — `HasValidCheckIn` remains synchronous, correct for pure computation
- [ ] No new private fields added
- [ ] No domain entities returned from controllers — DTOs only (unchanged)
- [ ] No business logic added to repositories (unchanged)
- [ ] No new AutoMapper mappings needed (no new DTOs)
- [ ] No new DI registrations needed (no new services or repositories)
- [ ] All endpoints retain their existing `[Authorize]` attributes (unchanged)
- [ ] No database migration (no schema changes)
- [ ] Branch is up to date with `Dev`
- [ ] PR description explains *why* `StartTime` was insufficient and why `TotalWorkingHourInMinutes > 0` is the correct signal

---

## Open Questions

NONE — all questions resolved during planning.
