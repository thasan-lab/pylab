# Attendance API

## Feature Overview

Manages employee attendance records: querying per-user or all-employee attendance over a date range, computing derived attendance statuses (Normal, Late In, Less Hour, Absent, leave types, remote-work types, etc.), manual correction of records, Excel export, today's live entry status, and on-demand data synchronisation from the attendance source system.

**Base path:** `/api`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** StandardUser (all authenticated users) — see per-endpoint notes below for elevated-role requirements.

> Per-endpoint role differences:
> - `GET /api/Users/{id}/Attendances/{FromDate}/{ToDate}` — any authenticated user; own record always accessible, other users' records require HR, Admin, or team-manager permission.
> - `GET /api/Users/{id}/Attendances/{FromDate}/{ToDate}/Download` — same permission model as above.
> - `GET /api/Users/{userId}/Summary/` — same permission model as above; uses `[Authorize]` (any authenticated user with permission check enforced in the service).
> - `GET /api/Attendances/{FromDate}/{ToDate}` — HR or Admin only.
> - `PUT /api/Attendances/{id}` — HR or Admin only.
> - `GET /api/Attendances/{FromDate}/{ToDate}/Download` — HR or Admin only.
> - `GET /api/Attendances/{userId}` — HR or Admin only.
> - `GET /api/Attendances` — HR or Admin only.
> - `GET /api/Attendances/StatusTypes` — any authenticated user.
> - `POST /api/Attendances/DataSync/{FromDate}/{ToDate}` — HR or Admin only.

---

## Data Model

### AttendanceDto

Returned by attendance list and update endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Primary key of the attendance record. `0` if no raw record exists for that day (status computed from absence). |
| `date` | `string (date-time)` | — | The calendar date of the attendance record. |
| `startTime` | `string` | — | Check-in time, formatted as `HH: mm` (with a space before the colon separator). `"00: 00"` when no check-in was recorded. |
| `endTime` | `string` | — | Check-out time, same format as `startTime`. `"00: 00"` when no check-out was recorded. |
| `totalWorkingHour` | `string` | — | Human-readable working duration, e.g. `"7h: 30m"`. Lunch break is deducted when total raw hours meet the minimum deduction threshold. |
| `totalWorkingHourInMinutes` | `string` | — | Total working minutes as a numeric string, e.g. `"450"`. |
| `statusType` | `integer` | — | Numeric value of the computed `AttendanceStatusType` enum. See the Status Types table below. |
| `statusDisplayText` | `string` | — | Human-readable label for the status, e.g. `"Normal"`, `"Late In"`, `"Casual Leave"`. For leave types that include a half-day, appended with `" (half day)"`. |
| `presenceStatus` | `integer` | — | Coarser grouping of status: `1`=Normal, `2`=Absent, `3`=LateInOrEarlyOut, `4`=NonWorkingDay, `5`=NotLoggedOut, `6`=ExtraWorkingDay. |
| `userId` | `integer` | — | ID of the user this record belongs to. |
| `name` | `string` | — | Full name of the user. |
| `isEdited` | `boolean` | — | `true` if the record was manually edited by HR or Admin. |

### AttendanceUpsertDto

Request body for `PUT /api/Attendances/{id}`.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | Must match the `{id}` path parameter. |
| `date` | `string (date-time)` | Yes | The date of the attendance record to create or update. |
| `startTime` | `string` | Yes | Check-in time in `HH: mm` format (max 200 chars). |
| `endTime` | `string` | Yes | Check-out time in `HH: mm` format (max 200 chars). |
| `userId` | `integer` | Yes | ID of the user whose attendance is being updated. |

### EntryStatusDto

Returned by today's-entry endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | User ID. |
| `name` | `string` | — | Full name of the user. |
| `displayName` | `string` | — | Display name of the user. |
| `isPresent` | `boolean` | — | `true` if the user has a non-midnight check-in time today. |
| `isEngineeringManager` | `boolean` | — | `true` if the user is the Engineering Manager of the team (defaults to `false`). |
| `statusType` | `integer` | — | Numeric value of the computed `AttendanceStatusType` for today. |

### TeamAttendanceStatusDto

Returned by `GET /api/Attendances`.

| Field | Type | Required | Description |
|---|---|---|---|
| `teamId` | `integer` | — | ID of the team. |
| `teamName` | `string` | — | Name of the team. |
| `membersAttendanceStatus` | `EntryStatusDto[]` | — | Attendance status for each active team member today. |

### StatusTypeDto

Returned by `GET /api/Attendances/StatusTypes`.

| Field | Type | Required | Description |
|---|---|---|---|
| `value` | `integer` | — | Numeric enum value of the status type. |
| `displayName` | `string` | — | Human-readable label for the status type. |

### UserAttendanceSummaryDto

Returned by `GET /api/Users/{userId}/Summary/`.

| Field | Type | Required | Description |
|---|---|---|---|
| `totalWorkingDays` | `number (double)` | — | Total office working days in the requested year (excludes weekends and public holidays). |
| `totalOfficePresenceDays` | `number (double)` | — | Days the user was physically or virtually present (Normal, LateEntry, LessHour, or checked in on a holiday/weekend). |
| `totalAbsenceDays` | `number (double)` | — | Days the user was marked Absent. |
| `totalWorkFromHomeDays` | `integer` | — | Days the user worked from home. |
| `lessHours` | `integer` | — | Days the user worked but did not complete the required office hours. |
| `lateEntries` | `integer` | — | Days the user checked in after the grace period. |

### Attendance Status Types

| Value | Name | Display Text |
|---|---|---|
| `1` | `Normal` | Normal |
| `2` | `LessHour` | Less Hour |
| `3` | `LateEntry` | Late In |
| `4` | `NotLoggedOut` | Not Logged Out |
| `5` | `Absent` | Absent |
| `6` | `CasualLeave` | Casual Leave |
| `7` | `SickLeave` | Sick Leave |
| `8` | `SickLeaveWithoutDoc` | Sick Leave Without Doc |
| `9` | `UnpaidLeave` | Unpaid Leave |
| `10` | `MaternityLeave` | Maternity Leave |
| `11` | `PaternityLeave` | Paternity Leave |
| `12` | `NonWorkingDay` | Non Working Day |
| `13` | `PublicHoliday` | Public Holiday |
| `14` | `ExtraWorking` | Extra Working Day |
| `15` | `ClientVisit` | Client Visit |
| `16` | `OfficeOuting` | Office Outing |
| `17` | `WorkFromHome` | Work From Home |
| `18` | `ExchangeOfficeDay` | Exchange Office Day |

---

## Business Rules

| Rule | Details |
|---|---|
| Date range is normalised | If `FromDate` is later than `ToDate` the service silently swaps them before querying. |
| Joining date clamps the from-date | For per-user queries, if a user has a `JoiningDate` that is later than the requested `FromDate`, the effective start is moved to `JoiningDate`. |
| Status is computed, not stored | No attendance status is persisted; it is derived on every request from the raw punch times, office timing settings, leave applications, extra-work applications, remote-work applications, and public holidays. |
| Lunch deduction | Lunch hours are deducted from the raw working time only when the raw total meets or exceeds the global `MinimumHoursForDeductingLunchTime` threshold. |
| Office timing selection by date | For each calendar day, the service looks for a custom office-timing record whose `StartDate`–`EndDate` window covers that day. If none matches, the system-wide default office timing is used. |
| Holiday and weekend filtering | In the per-user view, `?includeHolidays=false` and `?includeWeekends=false` (the defaults) suppress rows for public holidays and weekends unless the user has a valid check-in. The all-users view always suppresses weekend+holiday rows without a valid check-in. |
| Status priority — leave first | An approved leave application covering the date takes precedence over all other statuses (except public holidays and weekends). |
| Half-day leave logic | When a leave application has `IncludeSingleHalfDay=true`: if the user's working time within the leave period is zero, the label gets "(half day)" appended; if working time is above zero but below `MinimumHalfDayWorkingHour`, the status downgrades to Absent. |
| Extra-working day | A day is marked ExtraWorking only when it falls on a public holiday or weekend, the user has working time > 0, and an approved extra-work application covers that date. |
| Remote-work fallback | If working time is below the required office hours and no leave application applies, an approved remote-work application determines the status: `ClientVisit`, `OfficeOuting`, `ExchangeOfficeDay`, or `WorkFromHome`. |
| Not-logged-out detection | If the user has a check-in time (start > midnight) but no check-out (end = midnight), the status is NotLoggedOut rather than LessHour. |
| Absent vs WorkFromHome on non-office days | When both start and end times are midnight on a day that is not a recognised office weekday (per the team's or global office-days settings), the status is WorkFromHome instead of Absent. |
| Guest team members are excluded | Users whose team name is "Guest" (case-insensitive) are skipped in both the all-users and today's-entries queries. |
| Start/end time floor | During update and sync, if a check-in or check-out time is earlier than the default office start time (but not midnight), it is automatically raised to the default office start time. |
| StartTime/EndTime format validation | `PUT /api/Attendances/{id}` requires both `StartTime` and `EndTime` to match the regex `^(0[0-9]|1[0-9]|2[0-3]): [0-5][0-9]$`. Any other format returns `400 Bad Request`. |
| Upsert behaviour on update | If no existing attendance record exists for the given user+date, a new record is created with `IsEdited = true`. If a record exists but its ID differs from the request body, the request is rejected. |
| URL and body ID must match | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT` requests. |
| Summary year must not be in the future | `GET /api/Users/{userId}/Summary/` rejects a `year` value greater than the current year with `400 Bad Request`. |
| Permission check for per-user endpoints | A user may access their own attendance data. HR and Admin may access any user. A team manager may access members of their team. Any other combination returns `403 Forbidden`. |
| Inactive users and users without teams are excluded | The all-users attendance and today's-entries queries skip users where `IsActive = false`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/Users/{id}/Attendances/{FromDate}/{ToDate}` | Get attendance records for a single user over a date range. |
| `GET` | `/api/Attendances/{FromDate}/{ToDate}` | Get attendance records for all active non-Guest employees over a date range. HR/Admin only. |
| `PUT` | `/api/Attendances/{id}` | Create or update a single attendance record for a specific user and date. HR/Admin only. |
| `GET` | `/api/Users/{id}/Attendances/{FromDate}/{ToDate}/Download` | Export a user's attendance to an Excel file. |
| `GET` | `/api/Attendances/{FromDate}/{ToDate}/Download` | Export all employees' attendance to an Excel file. HR/Admin only. |
| `GET` | `/api/Attendances/{userId}` | Get today's entry status for a specific user. HR/Admin only. |
| `GET` | `/api/Attendances` | Get today's entry status grouped by team for all teams. HR/Admin only. |
| `GET` | `/api/Attendances/StatusTypes` | Get the full list of attendance status type labels. |
| `POST` | `/api/Attendances/DataSync/{FromDate}/{ToDate}` | Trigger a manual sync of attendance data from the source system for a date range. HR/Admin only. |
| `GET` | `/api/Users/{userId}/Summary/` | Get a yearly attendance summary for a single user. |

---

### GET /api/Users/{id}/Attendances/{FromDate}/{ToDate}

Returns a computed attendance record for every day in the requested range for the given user. Rows for weekends and public holidays with no check-in are omitted by default.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose attendance is requested. |
| `FromDate` | `string (date)` | Inclusive start of the date range (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end of the date range (`YYYY-MM-DD`). |

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `includeWeekends` | `boolean` | `false` | When `true`, weekend rows without a valid check-in are included in the response. |
| `includeHolidays` | `boolean` | `false` | When `true`, public-holiday rows without a valid check-in are included. |
| `statusType` | `integer` | — | When provided, only rows with this `AttendanceStatusType` value are returned. |

#### Request

```http
GET /api/Users/5/Attendances/2024-06-01/2024-06-30
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array ordered by date descending. Empty array `[]` if no qualifying days exist.

```jsonc
[
  {
    "id": 101,                          // primary key of the raw attendance record; 0 if none stored
    "date": "2024-06-03T00:00:00",      // calendar date of the record
    "startTime": "09: 05",              // check-in time (HH: mm); "00: 00" if no check-in
    "endTime": "18: 10",                // check-out time (HH: mm); "00: 00" if no check-out
    "totalWorkingHour": "8h: 5m",       // human-readable working duration after lunch deduction
    "totalWorkingHourInMinutes": "485", // working minutes as a numeric string
    "statusType": 1,                    // numeric AttendanceStatusType (1 = Normal)
    "statusDisplayText": "Normal",      // human-readable status label
    "presenceStatus": 1,                // coarse status group (1 = Normal)
    "userId": 5,                        // ID of the user
    "name": "John Doe",                 // full name of the user
    "isEdited": false                   // true if the record was manually corrected by HR/Admin
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have permission to view this user's attendance. |
| `412 Precondition Failed` | No user exists with the given `id`. |

---

### GET /api/Attendances/{FromDate}/{ToDate}

Returns computed attendance for every active, non-Guest employee for each day in the range. Rows for weekends and public holidays without a valid check-in are excluded. HR or Admin role required.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `FromDate` | `string (date)` | Inclusive start of the date range (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end of the date range (`YYYY-MM-DD`). |

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `statusType` | `integer` | — | When provided, only rows matching this `AttendanceStatusType` value are returned. |
| `teamId` | `integer` | — | When provided, only records for users belonging to this team are returned. |

#### Request

```http
GET /api/Attendances/2024-06-01/2024-06-07?teamId=3
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array ordered by date ascending.

```jsonc
[
  {
    "id": 202,                          // primary key of the raw attendance record; 0 if none stored
    "date": "2024-06-03T00:00:00",      // calendar date of the record
    "startTime": "09: 30",              // check-in time (HH: mm)
    "endTime": "18: 30",                // check-out time (HH: mm)
    "totalWorkingHour": "8h: 0m",       // human-readable working duration
    "totalWorkingHourInMinutes": "480", // working minutes as a numeric string
    "statusType": 3,                    // numeric AttendanceStatusType (3 = LateEntry)
    "statusDisplayText": "Late In",     // human-readable status label
    "presenceStatus": 3,                // coarse group (3 = LateInOrEarlyOut)
    "userId": 7,                        // ID of the user
    "name": "Jane Smith",               // full name of the user
    "isEdited": false                   // true if the record was manually corrected
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/Attendances/{id}

Creates or updates a single attendance record for a specific user and date. If no existing record is found for the user+date, a new one is created with `IsEdited = true`. HR or Admin role required.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the attendance record to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/Attendances/101
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 101,              // must match the {id} path parameter
  "date": "2024-06-03",   // date of the attendance record being updated
  "startTime": "09: 05",  // check-in time in HH: mm format; must match regex ^(0[0-9]|1[0-9]|2[0-3]): [0-5][0-9]$
  "endTime": "18: 10",    // check-out time in HH: mm format; same regex constraint
  "userId": 5             // ID of the user this record belongs to
}
```

#### Success Response — 200 OK

Returns the updated (or newly created) attendance record.

```jsonc
{
  "id": 101,                          // primary key of the record
  "date": "2024-06-03T00:00:00",      // date of the updated record
  "startTime": "09: 05",              // updated check-in time
  "endTime": "18: 10",                // updated check-out time
  "totalWorkingHour": "8h: 5m",       // recomputed working duration after update
  "totalWorkingHourInMinutes": "485", // recomputed working minutes
  "statusType": 1,                    // recomputed status type
  "statusDisplayText": "Normal",      // recomputed status label
  "presenceStatus": 1,                // recomputed presence group
  "userId": 5,                        // ID of the user
  "name": "John Doe",                 // full name of the user
  "isEdited": true                    // always true after a manual edit
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `startTime` or `endTime` does not match the required `HH: mm` regex format. |
| `400 Bad Request` | No user exists with the given `userId`. |
| `400 Bad Request` | An existing attendance record is found for that user+date but its ID differs from the request `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{id}/Attendances/{FromDate}/{ToDate}/Download

Exports a user's attendance records for the date range to an Excel file. Uses the same permission and filtering logic as the JSON list endpoint.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose attendance is exported. |
| `FromDate` | `string (date)` | Inclusive start of the date range (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end of the date range (`YYYY-MM-DD`). |

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `includeWeekends` | `boolean` | `false` | Include weekend rows without a check-in. |
| `includeHolidays` | `boolean` | `false` | Include public-holiday rows without a check-in. |
| `statusType` | `integer` | — | Filter rows to this status type only. |

#### Request

```http
GET /api/Users/5/Attendances/2024-06-01/2024-06-30/Download
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an Excel (`.xlsx`) file stream with `Content-Disposition: attachment; filename="Attendance_{Name}_{dd_MMM_yyyy}_{dd_MMM_yyyy}.xlsx"`.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have permission to view this user's attendance. |
| `412 Precondition Failed` | No user exists with the given `id`. |

---

### GET /api/Attendances/{FromDate}/{ToDate}/Download

Exports attendance for all active, non-Guest employees over the date range to an Excel file. HR or Admin role required.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `FromDate` | `string (date)` | Inclusive start of the date range (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end of the date range (`YYYY-MM-DD`). |

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `statusType` | `integer` | — | Filter rows to this status type only. |
| `teamId` | `integer` | — | Restrict export to this team only. |

#### Request

```http
GET /api/Attendances/2024-06-01/2024-06-30/Download
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an Excel (`.xlsx`) file stream with `Content-Disposition: attachment; filename="AllEmployeeAttendanceRecord_{dd_MMM_yyyy}_{dd_MMM_yyyy}.xlsx"`.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Attendances/{userId}

Returns today's attendance status and presence flag for a specific user. HR or Admin role required.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user to query. |

#### Request

```http
GET /api/Attendances/5
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 5,                  // user ID
  "name": null,             // full name (null in this endpoint — not populated)
  "displayName": null,      // display name (null in this endpoint — not populated)
  "isPresent": true,        // true if the user has a non-midnight check-in today
  "isEngineeringManager": false, // always false for this single-user endpoint
  "statusType": 1           // numeric AttendanceStatusType for today (e.g. 1 = Normal)
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Attendances

Returns today's attendance status for every active, non-Guest team, grouped by team. HR or Admin role required.

#### Request

```http
GET /api/Attendances
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of teams ordered by team name alphabetically.

```jsonc
[
  {
    "teamId": 3,           // ID of the team
    "teamName": "Backend", // name of the team
    "membersAttendanceStatus": [
      {
        "id": 5,                       // user ID of the team member
        "name": "John Doe",            // full name of the team member
        "displayName": "John D.",      // display name of the team member
        "isPresent": true,             // true if the member has a non-midnight check-in today
        "isEngineeringManager": false, // true if this member is the team's Engineering Manager
        "statusType": 1                // numeric AttendanceStatusType for today
      },
      {
        "id": 8,
        "name": "Jane Smith",
        "displayName": "Jane S.",
        "isPresent": false,
        "isEngineeringManager": true,  // Engineering Manager is included at end of member list
        "statusType": 5                // 5 = Absent
      }
    ]
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Attendances/StatusTypes

Returns the complete enumeration of attendance status types with their numeric values and display labels. Available to any authenticated user.

#### Request

```http
GET /api/Attendances/StatusTypes
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "value": 1,           // numeric enum value of the status type
    "displayName": "Normal" // human-readable label
  },
  {
    "value": 2,
    "displayName": "Less Hour"
  },
  {
    "value": 3,
    "displayName": "Late In"
  }
  // ... one entry per AttendanceStatusType value
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /api/Attendances/DataSync/{FromDate}/{ToDate}

Triggers a manual pull of attendance data from the external attendance source system for every day in the given range. Each day's records are fetched, matched to internal users by `AttSysUserId`, and upserted in a single database transaction. HR or Admin role required.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `FromDate` | `string (date)` | Inclusive start of the sync range (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end of the sync range (`YYYY-MM-DD`). |

#### Request

```http
POST /api/Attendances/DataSync/2024-06-01/2024-06-07
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
"Attendance Data Synced Successfully"  // plain string confirmation message
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{userId}/Summary/

Returns a yearly attendance summary for a single user. Accessible by the user themselves, HR, Admin, or a team manager with permission over the user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user to summarise. |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | The calendar year to summarise (must not be in the future). |

#### Request

```http
GET /api/Users/5/Summary/?year=2024
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "totalWorkingDays": 250.0,         // total office working days in the year (weekends and public holidays excluded)
  "totalOfficePresenceDays": 230.0,  // days the user was present in office (Normal, LateEntry, LessHour, or checked-in on holiday/weekend)
  "totalAbsenceDays": 5.0,           // days the user was marked Absent
  "totalWorkFromHomeDays": 15,       // days the user worked from home
  "lessHours": 8,                    // days the user worked but did not complete required hours
  "lateEntries": 12                  // days the user checked in after the grace period
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `year` is greater than the current year. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have permission to view this user's summary. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                          // mirrors the HTTP status code
  "title": "StartTime and EndTime should be in valid string format", // human-readable error message
  "instance": "/api/Attendances/101",                     // request path where the error occurred
  "detail": "..."                                         // stack trace; only present in development
}
```

| Field | Type | Description |
|---|---|---|
| `status` | `integer` | HTTP status code. |
| `title` | `string` | Human-readable error message. |
| `instance` | `string` | The request path where the error occurred. |
| `detail` | `string` | Stack trace — only present in development environments. |

---

## Test Scenarios

| Scenario | Input | Expected Outcome |
|---|---|---|
| Get own attendance as standard user | `GET /api/Users/5/Attendances/2024-06-01/2024-06-30` with token for user 5 | `200 OK` with attendance array |
| Get another user's attendance as standard user (no permission) | `GET /api/Users/7/Attendances/2024-06-01/2024-06-30` with token for user 5 (not HR/Admin/team manager) | `403 Forbidden` |
| Get attendance for non-existent user | `GET /api/Users/9999/Attendances/2024-06-01/2024-06-30` | `412 Precondition Failed` |
| FromDate after ToDate is normalised | `GET /api/Users/5/Attendances/2024-06-30/2024-06-01` | `200 OK`; service swaps dates and returns results for June |
| Joining date clamps FromDate | User with joining date 2024-06-10; request `FromDate=2024-06-01` | `200 OK`; results start from 2024-06-10 |
| Weekend excluded by default | `GET /api/Users/5/Attendances/2024-06-01/2024-06-02` (Saturday–Sunday), no check-in | `200 OK` with empty array |
| Weekend included via filter | Same range with `?includeWeekends=true` | `200 OK` with weekend rows showing NonWorkingDay status |
| Status filter returns only matching rows | `GET /api/Users/5/Attendances/...?statusType=3` | `200 OK` with only LateEntry rows |
| Update attendance with valid times | `PUT /api/Attendances/101` with matching IDs and valid `HH: mm` times | `200 OK` with updated record |
| Update attendance with mismatched URL and body ID | `PUT /api/Attendances/101` with body `"id": 999` | `400 Bad Request` |
| Update attendance with invalid time format | `PUT /api/Attendances/101` with `"startTime": "9:5"` | `400 Bad Request` — time format validation fails |
| Update when no existing record creates a new one | `PUT /api/Attendances/0` for a user+date with no stored record | `200 OK`; new record created with `isEdited: true` |
| Update when existing record ID differs from request | Existing record for user+date has ID 50; request body has `"id": 99` | `400 Bad Request` |
| Update for non-existent user | `PUT /api/Attendances/101` with `"userId": 9999` | `400 Bad Request` — no user found |
| Get all attendances as HR | `GET /api/Attendances/2024-06-01/2024-06-07` with HR token | `200 OK` with attendance across all active users |
| Get all attendances as standard user | `GET /api/Attendances/2024-06-01/2024-06-07` with non-HR/Admin token | `403 Forbidden` |
| Filter all attendances by team | `GET /api/Attendances/2024-06-01/2024-06-07?teamId=3` | `200 OK` with only team-3 members' records |
| Filter all attendances by status type | `GET /api/Attendances/2024-06-01/2024-06-07?statusType=5` | `200 OK` with only Absent rows |
| Get today's entries as HR | `GET /api/Attendances` with HR token | `200 OK` with teams ordered by name |
| Get today's entries as standard user | `GET /api/Attendances` with standard token | `403 Forbidden` |
| Guest team is excluded from today's entries | A team named "guest" exists | Team not present in `GET /api/Attendances` response |
| Get user today's entry — present | User has a non-midnight start time today | `200 OK` with `isPresent: true` |
| Get user today's entry — absent | User has no attendance record today and today is an office day | `200 OK` with `isPresent: false`, `statusType: 5` (Absent) |
| Get status types | `GET /api/Attendances/StatusTypes` | `200 OK` with array of 18 status type entries |
| Unauthenticated request to status types | `GET /api/Attendances/StatusTypes` without token | `401 Unauthorized` |
| Trigger data sync as HR | `POST /api/Attendances/DataSync/2024-06-01/2024-06-07` with HR token | `200 OK` with confirmation string |
| Trigger data sync as standard user | `POST /api/Attendances/DataSync/2024-06-01/2024-06-07` with standard token | `403 Forbidden` |
| Get attendance summary for valid past year | `GET /api/Users/5/Summary/?year=2023` as user 5 | `200 OK` with summary DTO |
| Get attendance summary for future year | `GET /api/Users/5/Summary/?year=2030` | `400 Bad Request` — year in the future |
| Get attendance summary for another user without permission | `GET /api/Users/7/Summary/?year=2024` as user 5 (not HR/Admin/team manager) | `403 Forbidden` |
| Download user attendance as owner | `GET /api/Users/5/Attendances/2024-06-01/2024-06-30/Download` with token for user 5 | `200 OK` with `.xlsx` file attachment |
| Download all attendances as standard user | `GET /api/Attendances/2024-06-01/2024-06-30/Download` with non-HR token | `403 Forbidden` |
| Approved leave takes precedence over absence | User has an approved casual-leave application; date falls within leave range; today is a weekday | `statusType: 6` (CasualLeave) returned |
| Public holiday status shown correctly | Date is a configured public holiday; user has no check-in | `statusType: 13` (PublicHoliday) with holiday description as `statusDisplayText` |
| Extra working day on weekend | User has an approved extra-work application; date is Saturday; user checked in | `statusType: 14` (ExtraWorking) |
| Work-from-home via remote-work application | User has an approved WFH remote-work application; no check-in data | `statusType: 17` (WorkFromHome) |
| Not-logged-out detection | User has check-in time but `endTime` is midnight | `statusType: 4` (NotLoggedOut) |
