# Leave Balance API

## Feature Overview

Manages employee leave balances and provides leave statistics across users and teams. The feature covers:

- Viewing a personal or specific user's leave balance summary broken down by leave type and year.
- Viewing aggregated leave statistics across all active employees, filterable by user or team.
- Exporting leave statistics to Excel.
- Triggering automatic carry-forward calculation from one year to the next.
- Previewing and uploading carry-forward data from a CSV file.

**Base paths:** `/Api/Users`, `/Api/LeaveStatistics`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Standard User (balance summary for self) | HR | Admin (all other endpoints)

---

## Data Models

### LeaveBalanceSummaryDto

Returned per leave type when fetching a user's leave balance summary.

| Field | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | — | The calendar year this summary applies to. |
| `leaveType` | `string` | — | Display name of the leave type (e.g. `"Casual Leave"`, `"Sick Leave with Doc"`). |
| `forwardedLeave` | `decimal` | — | Days carried forward from the previous year. Applies to Casual Leave only. |
| `currentYearLeave` | `decimal` | — | Days allocated for this calendar year, prorated by working months. |
| `extraWorkingDays` | `decimal` | — | Approved extra working days (without payment) converted to leave days. Applies to Casual Leave only. |
| `maximumAllowedLeave` | `decimal` | — | Total days available: `currentYearLeave + forwardedLeave + extraWorkingDays`. |
| `approvedLeave` | `decimal` | — | Days already approved or pending cancellation for this leave type. |
| `remainingLeave` | `decimal` | — | Days remaining: `maximumAllowedLeave - approvedLeave`. `0` for uncounted leave types (Maternity, Paternity, Unpaid). |

### LeaveStatisticsDto

Returned per active employee in the leave statistics endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | ID of the employee. |
| `employeeName` | `string` | — | Full name of the employee. |
| `teamNames` | `string` | — | Comma-separated list of the employee's team names. |
| `year` | `integer` | — | The calendar year this statistics record applies to. |
| `totalAvailableLeaves` | `decimal` | — | Maximum casual leaves available for the year. |
| `casualLeaves` | `decimal` | — | Approved casual leave days taken. |
| `remainingLeaves` | `decimal` | — | Remaining casual leave days. |
| `sickLeaves` | `decimal` | — | Approved sick leave with documentation days taken. |
| `sickLeavesWoDoc` | `decimal` | — | Approved sick leave without documentation days taken. |
| `parentalLeaves` | `decimal` | — | Combined approved paternity and maternity leave days. |
| `totalLeavesAvailed` | `decimal` | — | Sum of all approved leave types taken. |

### LeaveStatisticsPerTeamDto

Returned per team-membership segment in the per-team statistics endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | ID of the employee. |
| `employeeName` | `string` | — | Full name of the employee. |
| `teamName` | `string` | — | Name of the team for this history segment. |
| `fromDate` | `string (date)` | — | Start of the team membership in this segment (`M/D/YYYY`). Empty string if no lower bound. |
| `toDate` | `string (date)` | — | End of the team membership in this segment (`M/D/YYYY`). Empty string if no upper bound. |
| `totalAllocatedLeaves` | `decimal` | — | Total leaves allocated for the months the employee was in this team during the year. |
| `totalAvailedLeaves` | `decimal` | — | Total leave days taken within the team membership period. |
| `leaveDifference` | `decimal` | — | `totalAllocatedLeaves - totalAvailedLeaves`. |

### LeaveCarryForwardDataImportDto

Used both as the preview response (from CSV parse) and the upload request body.

| Field | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | The target year for which the carry-forward balance is being set. |
| `email` | `string` | Yes | Employee email used to match the target user. |
| `leaveTypeDisplayName` | `string` | Yes | Display name of the leave type (e.g. `"Casual Leave"`). |
| `totalDays` | `decimal` | Yes | Number of leave days to carry forward. Capped at the configured `MaxForwardedLeave` limit on upload. |
| `isInvalid` | `boolean` | — | `true` if the CSV row has a validation error. Set by the preview step. |
| `errorList` | `string[]` | — | List of validation error messages for this row. Set by the preview step. |
| `comments` | `string` | — | Optional comment stored on the leave balance record. |

---

## Business Rules

| Rule | Details |
|---|---|
| Permission check on user-specific balance | `GET /Api/Users/{userId}/LeaveBalance` returns `403 Forbidden` if the requesting user is neither the target user, nor HR/Admin, nor a team manager of that user. |
| Leave applications filtered by year and joining date | Only applications whose `FromDate` falls within the requested year and on or after the user's `JoiningDate` (if set) are counted, and only with status `Approved` or `CancelRequested`. |
| Casual leave is prorated by working months | The number of working months is derived from the user's `JoiningDate` and `LastWorkingDate`. A user who joins mid-year receives `(12 - joiningMonth + 1) * casualLeavePerMonth` days. |
| Casual leave rounding | Raw leave values are rounded up to the nearest 0.5 increment (e.g. `1.25` → `1.5`, `1.75` → `2.0`). |
| Forwarded leave is capped | On carry-forward adjustment or upload, carried-forward days are capped at the system-configured `MaxForwardedLeave` value. |
| Extra working days boost casual leave | Approved extra-work applications (type: without payment) contribute additional leave days to `maximumAllowedLeave` for casual leave. |
| Sick leave is prorated by working months | Total sick leave per year is divided by 12 and multiplied by working months, then rounded up to the nearest 0.5. |
| Sick leave without documentation is limited | `SickLeaveWoDoc` maximum is the minimum of the configured `SickLeaveWithoutDocPerYear` value and the remaining sick-leave-with-doc allowance (total sick leave minus already approved sick-with-doc days). |
| Maternity, Paternity, and Unpaid leave are uncounted | `remainingLeave` is always `0` for these types; no maximum enforcement is applied. |
| Leave balance set to zero flag | If a user has `IsSetLeaveBalanceToZero = true`, their `remainingLeave` for Casual Leave is forced to `0` in the summary response. |
| Carry-forward adjust defaults to next year | If no `year` is supplied to `AdjustLeaveCarryForward`, the system calculates carry-forward for `DateTime.Now.Year + 1`. |
| Carry-forward adjusts only active users | The automatic carry-forward considers only currently active employees (guests excluded). |
| File import accepts CSV only | `DataFilePreview` rejects any file whose extension is not `.csv`, returning `400 Bad Request`. |
| Statistics filter by user or team | `GetLeaveStatistics` and `GetLeaveStatisticsPerTeam` accept optional `UserIds` and `TeamIds` query parameters to narrow results. |
| Statistics exclude guests and inactive users | `GetLeaveStatistics` always passes `isActive = true` and `excludeGuests = true`. Per-team statistics include users who were active OR had a `LastWorkingDate` in the requested year. |
| Year defaults to current year | When `year` is omitted or invalid (below SQL `DateTime.MinValue`), all endpoints use `DateTime.Now.Year`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/Api/Users/{userId}/LeaveBalance/{year?}` | Get leave balance summary for a specific user. |
| `GET` | `/Api/Users/LeaveBalance/{year?}` | Get leave balance summary for the currently authenticated user. |
| `GET` | `/Api/Users/LeaveBalance/LeaveStatistics/{year?}` | Get leave statistics for all active employees (HR/Admin only). |
| `GET` | `/Api/Users/LeaveBalance/LeaveStatistics/{year?}/Download` | Export leave statistics to Excel (HR/Admin only). |
| `GET` | `/Api/LeaveStatistics/Team` | Get per-team leave statistics (HR/Admin only). |
| `GET` | `/Api/LeaveStatistics/Team/Download` | Export per-team leave statistics to Excel (HR/Admin only). |
| `GET` | `/Api/Users/LeaveBalance/Adjust/{year?}` | Trigger automatic carry-forward calculation (HR/Admin only). |
| `POST` | `/Api/Users/LeaveBalance/DataFilePreview` | Parse and validate a CSV carry-forward file, returning a preview (HR/Admin only). |
| `POST` | `/Api/Users/LeaveBalance/Upload` | Save carry-forward data from a validated preview (HR/Admin only). |

---

### GET /Api/Users/{userId}/LeaveBalance/{year?}

Returns the leave balance summary for a specific user, broken down by each leave type.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose balance is being requested. |
| `year` | `integer` | Optional. Calendar year. Defaults to the current year if omitted. |

#### Request

```http
GET /Api/Users/42/LeaveBalance/2025
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Casual Leave",      // display name of the leave type
    "forwardedLeave": 2.5,            // days carried forward from the previous year
    "currentYearLeave": 12.0,         // days allocated for this year based on working months
    "extraWorkingDays": 1.0,          // extra working days (w/o payment) converted to leave days
    "maximumAllowedLeave": 15.5,      // total available: currentYearLeave + forwardedLeave + extraWorkingDays
    "approvedLeave": 4.0,             // days already approved or pending cancellation
    "remainingLeave": 11.5            // maximumAllowedLeave - approvedLeave
  },
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Sick Leave with Doc", // display name of the leave type
    "forwardedLeave": 0.0,            // sick leave has no carry-forward
    "currentYearLeave": 14.0,         // total sick leave allocated for the year
    "extraWorkingDays": 0.0,          // extra working days do not apply to sick leave
    "maximumAllowedLeave": 12.0,      // reduced by already-approved sick-w/o-doc days
    "approvedLeave": 2.0,             // sick-with-doc days already approved
    "remainingLeave": 10.0            // maximumAllowedLeave - approvedLeave
  },
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Sick Leave w/o Doc", // display name of the leave type
    "forwardedLeave": 0.0,            // no carry-forward for this type
    "currentYearLeave": 5.0,          // configured SickLeaveWithoutDocPerYear
    "extraWorkingDays": 0.0,          // not applicable
    "maximumAllowedLeave": 5.0,       // min(SickLeaveWithoutDocPerYear, remaining sick-with-doc allowance)
    "approvedLeave": 1.0,             // sick-w/o-doc days already approved
    "remainingLeave": 4.0             // maximumAllowedLeave - approvedLeave
  },
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Unpaid Leave",      // display name of the leave type
    "forwardedLeave": 0.0,            // no carry-forward
    "currentYearLeave": 0.0,          // no fixed allocation; uncounted leave type
    "extraWorkingDays": 0.0,          // not applicable
    "maximumAllowedLeave": 0.0,       // uncounted — no maximum enforced
    "approvedLeave": 3.0,             // unpaid leave days approved
    "remainingLeave": 0.0             // always 0 for uncounted leave types
  },
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Maternity Leave",   // display name of the leave type
    "forwardedLeave": 0.0,            // no carry-forward
    "currentYearLeave": 0.0,          // uncounted leave type
    "extraWorkingDays": 0.0,          // not applicable
    "maximumAllowedLeave": 0.0,       // uncounted — no maximum enforced
    "approvedLeave": 0.0,             // maternity leave days approved
    "remainingLeave": 0.0             // always 0 for uncounted leave types
  },
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Paternity Leave",   // display name of the leave type
    "forwardedLeave": 0.0,            // no carry-forward
    "currentYearLeave": 0.0,          // uncounted leave type
    "extraWorkingDays": 0.0,          // not applicable
    "maximumAllowedLeave": 0.0,       // uncounted — no maximum enforced
    "approvedLeave": 0.0,             // paternity leave days approved
    "remainingLeave": 0.0             // always 0 for uncounted leave types
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Requesting user is not the target user, not HR/Admin, and not a team manager of that user. |

---

### GET /Api/Users/LeaveBalance/{year?}

Returns the leave balance summary for the currently authenticated user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | Optional. Calendar year. Defaults to the current year if omitted. |

#### Request

```http
GET /Api/Users/LeaveBalance/2025
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Same structure as `GET /Api/Users/{userId}/LeaveBalance/{year?}` — an array of `LeaveBalanceSummaryDto` objects, one per leave type.

```jsonc
[
  {
    "year": 2025,                     // calendar year this summary applies to
    "leaveType": "Casual Leave",      // display name of the leave type
    "forwardedLeave": 2.5,            // days carried forward from the previous year
    "currentYearLeave": 12.0,         // days allocated for this year based on working months
    "extraWorkingDays": 0.5,          // extra working days converted to leave days
    "maximumAllowedLeave": 15.0,      // total available: currentYearLeave + forwardedLeave + extraWorkingDays
    "approvedLeave": 5.0,             // days already approved or pending cancellation
    "remainingLeave": 10.0            // maximumAllowedLeave - approvedLeave
  }
  // ... one entry per leave type (Sick Leave with Doc, Sick Leave w/o Doc, Unpaid, Maternity, Paternity)
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/Users/LeaveBalance/LeaveStatistics/{year?}

Returns leave statistics for all active employees, optionally filtered by user or team name. Requires HR or Admin role.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | Optional. Calendar year. Defaults to the current year if omitted. |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `name` | `string` | Optional. Filter by employee name (partial match). |
| `teamNames` | `string` | Optional. Filter by team name (partial match). |

#### Request

```http
GET /Api/Users/LeaveBalance/LeaveStatistics/2025?teamNames=Backend
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "userId": 42,                      // ID of the employee
    "employeeName": "Alice Smith",     // full name of the employee
    "teamNames": "Backend,Platform",   // comma-separated list of team names
    "year": 2025,                      // the calendar year this record applies to
    "totalAvailableLeaves": 15.5,      // maximum casual leave days available
    "casualLeaves": 4.0,               // casual leave days approved
    "remainingLeaves": 11.5,           // remaining casual leave days
    "sickLeaves": 2.0,                 // sick-with-doc leave days approved
    "sickLeavesWoDoc": 1.0,            // sick-w/o-doc leave days approved
    "parentalLeaves": 0.0,             // combined paternity + maternity days approved
    "totalLeavesAvailed": 7.0          // sum of all approved leave types
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Users/LeaveBalance/LeaveStatistics/{year?}/Download

Exports the same leave statistics dataset as the list endpoint to an Excel file. Requires HR or Admin role.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | Optional. Calendar year. Defaults to the current year if omitted. |

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `name` | `string` | Optional. Filter by employee name. |
| `teamNames` | `string` | Optional. Filter by team name. |

#### Request

```http
GET /Api/Users/LeaveBalance/LeaveStatistics/2025/Download
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns a binary `.xlsx` file download. The `Content-Disposition` header contains `attachment; filename=EmployeeLeaveStatistics_2025.xlsx`.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/LeaveStatistics/Team

Returns per-team leave statistics for a given year, with one record per team-membership segment per user. Requires HR or Admin role.

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | Required. Calendar year to calculate statistics for. |
| `userIds` | `integer[]` | Optional. Filter to specific user IDs. |
| `teamIds` | `integer[]` | Optional. Filter to specific team IDs. |

#### Request

```http
GET /Api/LeaveStatistics/Team?year=2025&teamIds=3&teamIds=7
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "userId": 42,                      // ID of the employee
    "employeeName": "Alice Smith",     // full name of the employee
    "teamName": "Backend",             // name of the team for this history segment
    "fromDate": "3/1/2025",           // start of this team membership segment (M/D/YYYY); empty string if no lower bound
    "toDate": "12/31/2025",           // end of this team membership segment (M/D/YYYY); empty string if no upper bound
    "totalAllocatedLeaves": 14.0,      // allocated leaves for the months active in this team
    "totalAvailedLeaves": 6.0,         // leave days taken within the team membership period
    "leaveDifference": 8.0             // totalAllocatedLeaves - totalAvailedLeaves
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/LeaveStatistics/Team/Download

Exports the per-team leave statistics to an Excel file. Requires HR or Admin role.

#### Query Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | Required. Calendar year to calculate statistics for. |
| `userIds` | `integer[]` | Optional. Filter to specific user IDs. |
| `teamIds` | `integer[]` | Optional. Filter to specific team IDs. |

#### Request

```http
GET /Api/LeaveStatistics/Team/Download?year=2025
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns a binary `.xlsx` file download. The `Content-Disposition` header contains `attachment; filename=EmployeeLeaveStatisticsPerTeam_2025.xlsx`.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Users/LeaveBalance/Adjust/{year?}

Triggers the automatic carry-forward calculation, creating or updating `LeaveBalance` records for the target year. Requires HR or Admin role.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `year` | `integer` | Optional. Target year for which carry-forward is generated. Defaults to `DateTime.Now.Year + 1` if omitted. |

#### Request

```http
GET /Api/Users/LeaveBalance/Adjust/2026
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /Api/Users/LeaveBalance/DataFilePreview

Accepts a CSV file upload, parses it, and returns a preview of the carry-forward rows with validation results. No data is persisted. Requires HR or Admin role.

#### Request

```http
POST /Api/Users/LeaveBalance/DataFilePreview
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

The request body must be `multipart/form-data` with a single file field named `dataFile` containing a `.csv` file.

#### Success Response — 200 OK

```jsonc
[
  {
    "year": 2026,                          // target carry-forward year parsed from the CSV row
    "email": "alice@example.com",          // employee email used to match the target user
    "leaveTypeDisplayName": "Casual Leave", // leave type display name parsed from the CSV
    "totalDays": 3.5,                      // carry-forward days parsed from the CSV
    "isInvalid": false,                    // true if this row has a validation error
    "errorList": [],                       // list of validation error messages for this row
    "comments": "Migrated from HR system" // optional comment column from the CSV
  },
  {
    "year": 2026,                          // target carry-forward year
    "email": "unknown@example.com",        // email that could not be matched to a user
    "leaveTypeDisplayName": "Casual Leave", // leave type display name
    "totalDays": 2.0,                      // carry-forward days
    "isInvalid": true,                     // true — this row has a validation error
    "errorList": ["User not found"],       // validation error describing why the row is invalid
    "comments": null                       // no comment in this row
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The uploaded file is not a `.csv` file. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /Api/Users/LeaveBalance/Upload

Persists the carry-forward data from a validated preview. Each row is matched to a user by email, and the carry-forward amount is capped at the system-configured `MaxForwardedLeave`. Requires HR or Admin role.

#### Request

```http
POST /Api/Users/LeaveBalance/Upload
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
[
  {
    "year": 2026,                          // target year for the carry-forward balance
    "email": "alice@example.com",          // employee email used to look up the user
    "leaveTypeDisplayName": "Casual Leave", // leave type to assign the balance to
    "totalDays": 3.5,                      // raw carry-forward days; capped at MaxForwardedLeave on save
    "isInvalid": false,                    // should be false for valid rows before submitting
    "errorList": [],                       // should be empty for valid rows
    "comments": "Migrated from HR system" // stored as a comment on the leave balance record
  }
]
```

#### Success Response — 200 OK

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | A required field is missing or a referenced email does not match any user. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 403,                                       // mirrors the HTTP status code
  "title": "You don't have permission to access this resource", // human-readable error message
  "instance": "/Api/Users/99/LeaveBalance/2025",       // request path where the error occurred
  "detail": "..."                                      // stack trace; only present in development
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
| Get own balance for current year | `GET /Api/Users/LeaveBalance` with a valid JWT | `200 OK` — array of 6 `LeaveBalanceSummaryDto` entries, one per leave type |
| Get own balance for a specific year | `GET /Api/Users/LeaveBalance/2024` | `200 OK` — summary calculated for 2024 |
| Get own balance with no year (defaults) | `GET /Api/Users/LeaveBalance` | `200 OK` — uses `DateTime.Now.Year` |
| HR gets another user's balance | `GET /Api/Users/42/LeaveBalance/2025` with HR token | `200 OK` — returns balance for user 42 |
| Standard user gets own balance via userId endpoint | `GET /Api/Users/{ownId}/LeaveBalance/2025` | `200 OK` — permission check passes for self |
| Standard user gets another user's balance | `GET /Api/Users/99/LeaveBalance/2025` with a standard user token | `403 Forbidden` — permission check fails |
| User joined mid-year | User joined in July; `GET /Api/Users/LeaveBalance/2025` | `currentYearLeave` reflects 6 months of allocation, not 12 |
| User has extra working days | User has approved extra-work (without payment); `GET /Api/Users/LeaveBalance/2025` | `extraWorkingDays` > 0 and `maximumAllowedLeave` includes it in Casual Leave row |
| User has `IsSetLeaveBalanceToZero = true` | `GET /Api/Users/LeaveBalance/2025` | Casual Leave `remainingLeave` is `0` regardless of actual balance |
| Sick leave w/o doc is capped by remaining sick-with-doc | User has used nearly all sick-with-doc allowance | `SickLeaveWoDoc.maximumAllowedLeave` equals the smaller of `SickLeaveWithoutDocPerYear` and remaining sick-with-doc |
| Maternity/Paternity/Unpaid leave remaining is always 0 | `GET /Api/Users/LeaveBalance/2025` | `remainingLeave` is `0.0` for Maternity, Paternity, and Unpaid leave entries |
| Get leave statistics as Admin | `GET /Api/Users/LeaveBalance/LeaveStatistics/2025` with Admin token | `200 OK` — array of statistics for all active non-guest employees |
| Get leave statistics with team filter | `GET /Api/Users/LeaveBalance/LeaveStatistics/2025?teamNames=Backend` | `200 OK` — only employees in teams matching "Backend" |
| Get leave statistics as standard user | `GET /Api/Users/LeaveBalance/LeaveStatistics/2025` with standard user token | `403 Forbidden` |
| Download leave statistics | `GET /Api/Users/LeaveBalance/LeaveStatistics/2025/Download` with HR token | `200 OK` — `.xlsx` file attachment `EmployeeLeaveStatistics_2025.xlsx` |
| Get per-team statistics | `GET /Api/LeaveStatistics/Team?year=2025` with Admin token | `200 OK` — array of `LeaveStatisticsPerTeamDto`, one row per team-membership segment |
| Get per-team statistics — user with multiple team stints | User changed teams mid-year; `GET /Api/LeaveStatistics/Team?year=2025` | Two rows for that user, one per team-membership segment with prorated `totalAllocatedLeaves` |
| Download per-team statistics | `GET /Api/LeaveStatistics/Team/Download?year=2025` with HR token | `200 OK` — `.xlsx` file attachment `EmployeeLeaveStatisticsPerTeam_2025.xlsx` |
| Trigger carry-forward for next year | `GET /Api/Users/LeaveBalance/Adjust` with Admin token | `200 OK` — carry-forward records created/updated for `DateTime.Now.Year + 1` |
| Trigger carry-forward for explicit year | `GET /Api/Users/LeaveBalance/Adjust/2027` with HR token | `200 OK` — carry-forward records created/updated for 2027 |
| Trigger carry-forward as standard user | `GET /Api/Users/LeaveBalance/Adjust/2026` with standard user token | `403 Forbidden` |
| Preview valid CSV file | `POST /Api/Users/LeaveBalance/DataFilePreview` with valid `.csv` | `200 OK` — array of `LeaveCarryForwardDataImportDto` with `isInvalid: false` for valid rows |
| Preview CSV with invalid rows | CSV contains an email that does not match any user | `200 OK` — affected rows have `isInvalid: true` and `errorList` populated |
| Preview non-CSV file | `POST /Api/Users/LeaveBalance/DataFilePreview` with a `.xlsx` file | `400 Bad Request` — "Invalid file, only CSV file is allowed." |
| Upload validated carry-forward data | `POST /Api/Users/LeaveBalance/Upload` with valid payload | `200 OK` — leave balance records created or updated; `forwardedLeave` capped at `MaxForwardedLeave` |
| Upload carry-forward data as standard user | `POST /Api/Users/LeaveBalance/Upload` with standard user token | `403 Forbidden` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
