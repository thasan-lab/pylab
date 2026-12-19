# Office Day Change Applications API

## Feature Overview

Manages applications that allow users to request a change in their assigned office working days for a given period. HR and Admin can view and act on all applications; Team Managers and Engineering Managers can view applications for their own teams; regular employees can only view and manage their own applications. When an application is approved, an `OfficeDaysHistory` record is created automatically. When an approved application is later cancelled or rejected, the corresponding history record is removed.

**Base path:** `/api`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR | TeamManager | EngineeringManager

---

## Data Model

### OfficeDayChangeApplicationDto

Inherits fields from `BaseApplication` (which itself inherits `BaseDto`).

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `userId` | `integer` | Yes | ID of the user who owns this application. |
| `fromDate` | `string (date)` | Yes | Start date of the requested office-day change (YYYY-MM-DD). |
| `toDate` | `string (date)` | Yes | End date of the requested office-day change (YYYY-MM-DD). |
| `description` | `string` | No | Optional free-text reason provided by the applicant. |
| `supervisorComment` | `string` | No | Comment left by the supervisor when approving, rejecting, or cancelling. Read-only for non-HR/Admin roles. |
| `created` | `string (datetime)` | — | UTC timestamp when the application was created. Read-only. |
| `officeWorkDays` | `string` | Yes | Comma-separated list of requested office days (e.g. `"Monday,Tuesday,Wednesday"`). Max length 100 characters. |
| `teamId` | `integer` | Yes | ID of the team this application belongs to. |
| `teamName` | `string` | — | Display name of the team. Read-only. |
| `teamMemberUserId` | `integer` | No | ID of the specific team member the application targets. `null` means the application applies to the full team. |
| `teamMemberName` | `string` | — | Display name of the targeted team member. Populated from a separate user lookup; read-only. |
| `appliesForFullTeam` | `boolean` | Yes | `true` if the application applies to all team members; `false` if it targets a specific `teamMemberUserId`. |
| `status` | `integer (enum)` | Yes | Current status of the application. See [Status Values](#status-values) below. |
| `applicant` | `object` | — | Nested object with applicant display info. Read-only. |
| `applicant.name` | `string` | — | Full name of the applicant. |
| `applicant.teamNames` | `string[]` | — | List of team names the applicant currently belongs to. |

### OfficeDayChangeApplicationStatusDto

Used exclusively by `PATCH /api/OfficeDayChangeApplication/Status`.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | ID of the application whose status is being changed. |
| `status` | `integer (enum)` | Yes | New status value to apply. See [Status Values](#status-values) below. |
| `supervisorComment` | `string` | No | Optional comment from the supervisor. Persisted only when the caller is HR or Admin. |

### Status Values

| Integer | Name | Description |
|---|---|---|
| `1` | `Requested` | Newly submitted application awaiting review. |
| `2` | `Approved` | Application approved by HR or Admin. Triggers creation of an `OfficeDaysHistory` record. |
| `3` | `Rejected` | Application rejected by HR or Admin. If previously approved, the history record is removed. |
| `4` | `Cancelled` | Application cancelled (by HR/Admin). If previously approved, the history record is removed. |
| `5` | `CancelRequested` | Employee has requested cancellation of an approved application. |
| `6` | `CancelledByUser` | Employee self-cancelled a non-approved application. |
| `7` | `CancelRequestApproved` | Internal transition — resolved to `Cancelled` (4) when persisted. |
| `8` | `CancelRequestRejected` | Internal transition — resolved back to `Approved` (2) when persisted. |

> `CancelRequestApproved` (7) and `CancelRequestRejected` (8) are not returned by the `GET .../AllStatus` endpoint.

### ApplicationFilter (Query Parameters)

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (datetime)` | Yes | Lower bound for the application creation date. |
| `toDate` | `string (datetime)` | Yes | Upper bound for the application creation date. |
| `applicationStatus` | `integer` | No | Filter by status integer value. Omit to return all statuses. |
| `pageNumber` | `integer` | No | 1-based page number for paginated endpoints. |
| `pageSize` | `integer` | No | Number of items per page. Maximum 100. |

---

## Business Rules

| Rule | Details |
|---|---|
| Ownership scoping for non-supervisors | Non-HR/Admin users calling `GET /api/OfficeDayChangeApplication` receive only their own applications. HR and Admin receive all applications. |
| Per-user list permission check | `GET /api/Users/{userId}/OfficeDayChangeApplication` requires the caller to be the target user, have team-manager permission for that user's team, or be HR/Admin. Any other caller receives a `400 Bad Request`. |
| `userId` override on create | On `POST`, if the caller is not HR or Admin, the `userId` in the request body is always overwritten with the caller's own ID, regardless of what was submitted. |
| No overlapping applications (full team) | A new application that targets the full team (`appliesForFullTeam = true` or `teamMemberUserId` is `null`) cannot overlap in date with any existing full-team application for the same `teamId`. |
| No overlapping applications (individual) | A new application targeting a specific team member cannot overlap in date with any existing application for the same `teamId` and `teamMemberUserId`. Full-team and individual applications do not conflict with each other. |
| Overlap check excludes self on update | When updating, the overlap validation excludes the application being updated, so an application may be re-saved with the same date range. |
| Only editable statuses are updatable | `PUT` is only allowed when the current status is `Requested` (1) or `Approved` (2). Any other status causes a `400 Bad Request`. |
| Status transition rules | Employees may only set status to `CancelledByUser` (6) or `CancelRequested` (5). HR/Admin may set any status. |
| Self-ownership check for employee status change | An employee may only change the status of their own application. Attempting to change another user's application as a non-HR/Admin returns `403 Forbidden`. |
| `CancelRequestApproved` resolves to `Cancelled` | When `PATCH` receives status `7`, the persisted value becomes `4` (Cancelled) and the history record is removed. |
| `CancelRequestRejected` resolves to `Approved` | When `PATCH` receives status `8`, the persisted value reverts to `2` (Approved) and no history change occurs. |
| Approved application creates history | Setting status to `Approved` (2) triggers `UpdateOfficeDaysHistoryByTeamAsync`, which creates or updates the corresponding `OfficeDaysHistory` record. |
| Approved application deletion removes history | Deleting an application that is currently `Approved` also removes the linked `OfficeDaysHistory` record. |
| Non-existent application returns 412 | Attempting to update status or delete an application that does not exist throws `NotFoundPreConditionFailedException` (412 Precondition Failed). |
| Update of approved application syncs history | If an `Approved` application's `officeWorkDays`, `fromDate`, `toDate`, or `teamMemberUserId` changes while it remains `Approved`, the existing `OfficeDaysHistory` record is updated to match. |
| Email notification on every state change | An email is sent to the applicant after every create, update, or status change. |
| `supervisorComment` is HR/Admin-only | The `supervisorComment` field in `PATCH /Status` is only persisted when the caller is HR or Admin; the field is silently ignored for other roles. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/Users/{userId}/OfficeDayChangeApplication` | Get all applications for a specific user (paginated). |
| `GET` | `/api/OfficeDayChangeApplication/{id}` | Get a single application by ID. |
| `GET` | `/api/OfficeDayChangeApplication` | Get all applications (HR/Admin) or own applications (others), filtered. |
| `POST` | `/api/OfficeDayChangeApplication` | Submit a new office day change application. |
| `PUT` | `/api/OfficeDayChangeApplication/{id}` | Update an existing application (HR/Admin only). |
| `PATCH` | `/api/OfficeDayChangeApplication/Status` | Update the status of an application (HR/Admin only). |
| `DELETE` | `/api/OfficeDayChangeApplication/{id}` | Delete an application (HR/Admin only). |
| `GET` | `/api/OfficeDayChangeApplication/AllStatus` | Get the list of all valid status enum values. |

---

### GET /api/Users/{userId}/OfficeDayChangeApplication

Returns a paginated list of all office day change applications belonging to the specified user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose applications to retrieve. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (datetime)` | Yes | Lower bound for application creation date. |
| `toDate` | `string (datetime)` | Yes | Upper bound for application creation date. |
| `applicationStatus` | `integer` | No | Filter by status integer. |
| `pageNumber` | `integer` | No | 1-based page number. |
| `pageSize` | `integer` | No | Items per page (max 100). |

#### Request

```http
GET /api/Users/5/OfficeDayChangeApplication?fromDate=2025-01-01&toDate=2025-12-31&pageNumber=1&pageSize=10
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Results are ordered by `Created` descending. Pagination metadata is returned in the `X-Pagination` response header.

```jsonc
[
  {
    "id": 12,                                    // primary key of the application
    "userId": 5,                                 // ID of the applicant
    "fromDate": "2025-03-01",                    // start date of the requested office-day change
    "toDate": "2025-03-31",                      // end date of the requested office-day change
    "description": "Project crunch period",      // optional applicant-provided reason
    "supervisorComment": null,                   // supervisor comment; null if none has been left
    "created": "2025-02-15T10:00:00Z",           // UTC timestamp when this application was created
    "officeWorkDays": "Monday,Tuesday,Wednesday", // comma-separated requested office days
    "teamId": 3,                                 // ID of the team this application belongs to
    "teamName": "Platform Engineering",          // display name of the team
    "teamMemberUserId": null,                    // null = applies to the full team
    "teamMemberName": null,                      // null when teamMemberUserId is null
    "appliesForFullTeam": true,                  // true = application covers all team members
    "status": 1,                                 // 1 = Requested (awaiting review)
    "applicant": {
      "name": "John Smith",                      // applicant's full name
      "teamNames": ["Platform Engineering"]      // list of teams the applicant currently belongs to
    }
  }
]
```

`X-Pagination` header (JSON-serialized):
```jsonc
{
  "TotalCount": 1,      // total number of matching records
  "PageSize": 10,       // requested page size
  "CurrentPage": 1,     // current page number
  "TotalPages": 1,      // total number of pages
  "HasNext": false,     // true if a next page exists
  "HasPrevious": false  // true if a previous page exists
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Caller is not the target user, does not have team-manager permission for that user, and is not HR/Admin. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not meet the `IsHrOrAdminOrTeamOrEm` policy. |

---

### GET /api/OfficeDayChangeApplication/{id}

Retrieves a single office day change application by its ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to retrieve. |

#### Request

```http
GET /api/OfficeDayChangeApplication/12
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 12,                                    // primary key of the application
  "userId": 5,                                 // ID of the applicant
  "fromDate": "2025-03-01",                    // start date of the requested office-day change
  "toDate": "2025-03-31",                      // end date of the requested office-day change
  "description": "Project crunch period",      // optional applicant-provided reason
  "supervisorComment": null,                   // supervisor comment; null if none has been left
  "created": "2025-02-15T10:00:00Z",           // UTC timestamp when this application was created
  "officeWorkDays": "Monday,Tuesday,Wednesday", // comma-separated requested office days
  "teamId": 3,                                 // ID of the team this application belongs to
  "teamName": "Platform Engineering",          // display name of the team
  "teamMemberUserId": null,                    // null = applies to the full team
  "teamMemberName": null,                      // null when teamMemberUserId is null
  "appliesForFullTeam": true,                  // true = application covers all team members
  "status": 1,                                 // 1 = Requested (awaiting review)
  "applicant": {
    "name": "John Smith",                      // applicant's full name
    "teamNames": ["Platform Engineering"]      // list of teams the applicant currently belongs to
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not meet the `IsHrOrAdminOrTeamOrEm` policy. |

---

### GET /api/OfficeDayChangeApplication

Returns applications according to the caller's role. HR and Admin receive all applications ordered by `FromDate` ascending; all other roles receive only their own applications (paginated, ordered by `Created` descending).

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (datetime)` | Yes | Lower bound for application creation date. |
| `toDate` | `string (datetime)` | Yes | Upper bound for application creation date. |
| `applicationStatus` | `integer` | No | Filter by status integer. |
| `pageNumber` | `integer` | No | 1-based page number (relevant for non-HR/Admin callers). |
| `pageSize` | `integer` | No | Items per page (max 100; relevant for non-HR/Admin callers). |

#### Request

```http
GET /api/OfficeDayChangeApplication?fromDate=2025-01-01&toDate=2025-12-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no matching records exist.

```jsonc
[
  {
    "id": 12,                                    // primary key of the application
    "userId": 5,                                 // ID of the applicant
    "fromDate": "2025-03-01",                    // start date of the requested office-day change
    "toDate": "2025-03-31",                      // end date of the requested office-day change
    "description": "Project crunch period",      // optional applicant-provided reason
    "supervisorComment": null,                   // supervisor comment; null if none has been left
    "created": "2025-02-15T10:00:00Z",           // UTC timestamp when this application was created
    "officeWorkDays": "Monday,Tuesday,Wednesday", // comma-separated requested office days
    "teamId": 3,                                 // ID of the team this application belongs to
    "teamName": "Platform Engineering",          // display name of the team
    "teamMemberUserId": null,                    // null = applies to the full team
    "teamMemberName": null,                      // null when teamMemberUserId is null
    "appliesForFullTeam": true,                  // true = application covers all team members
    "status": 2,                                 // 2 = Approved
    "applicant": {
      "name": "John Smith",                      // applicant's full name
      "teamNames": ["Platform Engineering"]      // list of teams the applicant currently belongs to
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not meet the `IsHrOrAdminOrTeamOrEm` policy. |

---

### POST /api/OfficeDayChangeApplication

Submits a new office day change application. If the caller is not HR or Admin, the `userId` in the body is ignored and replaced with the caller's own ID.

#### Request

```http
POST /api/OfficeDayChangeApplication
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 5,                                  // target user; overridden to caller's ID for non-HR/Admin
  "fromDate": "2025-03-01",                     // start date of the requested office-day change (YYYY-MM-DD)
  "toDate": "2025-03-31",                       // end date of the requested office-day change (YYYY-MM-DD)
  "description": "Project crunch period",       // optional applicant-provided reason
  "officeWorkDays": "Monday,Tuesday,Wednesday", // comma-separated requested office days (max 100 chars)
  "teamId": 3,                                  // ID of the team this application is for
  "teamMemberUserId": null,                     // null = full team; set to a user ID for an individual
  "appliesForFullTeam": true,                   // true = all team members; false = specific team member
  "status": 1                                   // initial status; typically 1 (Requested)
}
```

#### Success Response — 201 Created

Returns the created record. A `Location` header points to the new resource.

```jsonc
{
  "id": 13,                                    // auto-assigned primary key
  "userId": 5,                                 // ID of the applicant (may have been overridden by server)
  "fromDate": "2025-03-01",                    // start date of the office-day change
  "toDate": "2025-03-31",                      // end date of the office-day change
  "description": "Project crunch period",      // applicant-provided reason
  "supervisorComment": null,                   // null until a supervisor acts on the application
  "created": "2025-02-20T08:45:00Z",           // UTC timestamp of creation
  "officeWorkDays": "Monday,Tuesday,Wednesday", // requested office days
  "teamId": 3,                                 // team this application belongs to
  "teamName": "Platform Engineering",          // display name of the team
  "teamMemberUserId": null,                    // null = full team application
  "teamMemberName": null,                      // null when teamMemberUserId is null
  "appliesForFullTeam": true,                  // true = covers all team members
  "status": 1,                                 // 1 = Requested
  "applicant": {
    "name": "John Smith",                      // applicant's full name
    "teamNames": ["Platform Engineering"]      // applicant's current teams
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | A required field (`officeWorkDays`, `fromDate`, `toDate`, `userId`) is missing or invalid. |
| `400 Bad Request` | The new application's date range overlaps with an existing full-team application for the same team. |
| `400 Bad Request` | The new application's date range overlaps with an existing individual application for the same team member. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not meet the `IsHrOrAdminOrTeamOrEm` policy. |

---

### PUT /api/OfficeDayChangeApplication/{id}

Updates an existing application. Only allowed when the application's current status is `Requested` (1) or `Approved` (2). Restricted to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/OfficeDayChangeApplication/13
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 13,                                         // must match the {id} path parameter
  "userId": 5,                                      // ID of the applicant
  "fromDate": "2025-03-01",                         // updated start date
  "toDate": "2025-04-30",                           // updated end date
  "description": "Extended crunch period",          // updated reason
  "officeWorkDays": "Monday,Tuesday,Wednesday,Thursday", // updated office days
  "teamId": 3,                                      // team ID (unchanged)
  "teamMemberUserId": null,                         // null = full team
  "appliesForFullTeam": true,                       // true = full team application
  "status": 1                                       // current or intended status
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 13,                                              // primary key of the updated record
  "userId": 5,                                           // ID of the applicant
  "fromDate": "2025-03-01",                              // updated start date
  "toDate": "2025-04-30",                                // updated end date
  "description": "Extended crunch period",               // updated reason
  "supervisorComment": null,                             // supervisor comment; null if not yet set
  "created": "2025-02-20T08:45:00Z",                    // original creation timestamp; unchanged
  "officeWorkDays": "Monday,Tuesday,Wednesday,Thursday", // updated office days
  "teamId": 3,                                           // team ID
  "teamName": "Platform Engineering",                    // team display name
  "teamMemberUserId": null,                              // null = full team
  "teamMemberName": null,                                // null when teamMemberUserId is null
  "appliesForFullTeam": true,                            // full team application
  "status": 1,                                           // 1 = Requested
  "applicant": {
    "name": "John Smith",                                // applicant's full name
    "teamNames": ["Platform Engineering"]                // applicant's current teams
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | Current application status is not `Requested` (1) or `Approved` (2). |
| `400 Bad Request` | Updated date range overlaps with another application for the same team or team member. |
| `400 Bad Request` | A required field is missing or invalid. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |
| `412 Precondition Failed` | No application exists with the given `id`. |

---

### PATCH /api/OfficeDayChangeApplication/Status

Updates only the status (and optionally a supervisor comment) of an application. Restricted to HR and Admin. Employees with the `IsHrOrAdminOrTeamOrEm` policy can also call this endpoint but are limited to setting status `CancelledByUser` (6) or `CancelRequested` (5) on their own applications.

#### Request

```http
PATCH /api/OfficeDayChangeApplication/Status
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 13,                          // ID of the application whose status is being changed
  "status": 2,                       // new status integer (see Status Values table)
  "supervisorComment": "Approved."   // optional HR/Admin comment; ignored for non-HR/Admin callers
}
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `status` field is missing or not a valid enum value. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin (when setting a status other than `CancelRequested` or `CancelledByUser`). |
| `403 Forbidden` | Non-HR/Admin caller tries to change the status of another user's application. |
| `412 Precondition Failed` | No application exists with the given `id`. |

---

### DELETE /api/OfficeDayChangeApplication/{id}

Deletes an application permanently. If the application is currently `Approved`, the linked `OfficeDaysHistory` record is also removed. Restricted to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to delete. |

#### Request

```http
DELETE /api/OfficeDayChangeApplication/13
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |
| `412 Precondition Failed` | No application exists with the given `id`. |

---

### GET /api/OfficeDayChangeApplication/AllStatus

Returns the list of all publicly visible application status values as enum name-value pairs. `CancelRequestApproved` (7) and `CancelRequestRejected` (8) are excluded from this list as they are internal transition states.

#### Request

```http
GET /api/OfficeDayChangeApplication/AllStatus
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Requested" },          // application submitted, awaiting review
  { "value": 2, "name": "Approved" },           // application approved by HR/Admin
  { "value": 3, "name": "Rejected" },           // application rejected by HR/Admin
  { "value": 4, "name": "Cancelled" },          // application cancelled by HR/Admin
  { "value": 5, "name": "Cancel Requested" },   // employee has requested cancellation
  { "value": 6, "name": "Cancelled By User" }   // employee self-cancelled
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not meet the `IsHrOrAdminOrTeamOrEm` policy. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                      // mirrors the HTTP status code
  "title": "Overlapping application exists from 01/03/2025 to 31/03/2025", // human-readable error message
  "instance": "/api/OfficeDayChangeApplication",                     // request path where the error occurred
  "detail": "..."                                                     // stack trace; only present in development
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
| HR creates application for another user | `POST` with `userId` of a different user, caller is HR | `201 Created` — `userId` in response matches the submitted value |
| Employee creates application | `POST` with any `userId` in body, caller is a regular employee | `201 Created` — `userId` in response is the caller's own ID regardless of body value |
| Create full-team application with no overlap | `POST` with `appliesForFullTeam: true`, no existing full-team application for that team in that date range | `201 Created` |
| Create full-team application that overlaps existing full-team application | `POST` with `appliesForFullTeam: true`, existing full-team application overlaps | `400 Bad Request` — overlapping application error |
| Create individual application overlapping existing individual application for same member | `POST` with `teamMemberUserId: 7`, existing application for same member overlaps | `400 Bad Request` — overlapping application error |
| Create individual application overlapping full-team application | `POST` with `teamMemberUserId: 7`, existing full-team application overlaps in same date range | `201 Created` — individual and full-team do not conflict |
| Get all applications as HR | `GET /api/OfficeDayChangeApplication` with HR token | `200 OK` — all applications in the date range, ordered by `FromDate` ascending |
| Get all applications as regular employee | `GET /api/OfficeDayChangeApplication` with employee token | `200 OK` — only the caller's own applications, paginated |
| Get applications for own user | `GET /api/Users/5/OfficeDayChangeApplication` where caller is user 5 | `200 OK` — paginated list of own applications |
| Get applications for another user as HR | `GET /api/Users/5/OfficeDayChangeApplication` where caller is HR | `200 OK` — paginated list for user 5 |
| Get applications for another user as employee | `GET /api/Users/5/OfficeDayChangeApplication` where caller is a different employee without team permission | `400 Bad Request` — permission denied |
| Get application by ID that exists | `GET /api/OfficeDayChangeApplication/12` | `200 OK` with the application |
| Get application by ID that does not exist | `GET /api/OfficeDayChangeApplication/9999` | `200 OK` with `null` body (service returns null which controller maps to `NotFound`) — actually `404 Not Found` |
| Update a Requested application | `PUT /api/OfficeDayChangeApplication/13` with valid body, status is `Requested` | `200 OK` — updated record |
| Update an Approved application | `PUT /api/OfficeDayChangeApplication/13` with changed `officeWorkDays`, status stays `Approved` | `200 OK` — record updated and `OfficeDaysHistory` record synced |
| Update a Rejected application | `PUT /api/OfficeDayChangeApplication/13`, current status is `Rejected` | `400 Bad Request` — not editable |
| URL and body ID mismatch on update | `PUT /api/OfficeDayChangeApplication/1` with `"id": 2` in body | `400 Bad Request` — ID mismatch |
| Update non-existent application | `PUT /api/OfficeDayChangeApplication/9999` | `412 Precondition Failed` |
| HR approves an application | `PATCH /Status` with `status: 2` (Approved) | `204 No Content` — `OfficeDaysHistory` record created |
| HR rejects a previously approved application | `PATCH /Status` with `status: 3` (Rejected) on an Approved application | `204 No Content` — `OfficeDaysHistory` record removed |
| HR cancels a previously approved application | `PATCH /Status` with `status: 4` (Cancelled) on an Approved application | `204 No Content` — `OfficeDaysHistory` record removed |
| HR sends `CancelRequestApproved` | `PATCH /Status` with `status: 7` | `204 No Content` — persisted status becomes `4` (Cancelled), history removed |
| HR sends `CancelRequestRejected` | `PATCH /Status` with `status: 8` | `204 No Content` — persisted status reverts to `2` (Approved) |
| Employee requests cancellation of own application | `PATCH /Status` with `status: 5` (CancelRequested), caller owns the application | `204 No Content` |
| Employee self-cancels own non-approved application | `PATCH /Status` with `status: 6` (CancelledByUser), caller owns the application | `204 No Content` |
| Employee attempts to approve another user's application | `PATCH /Status` with `status: 2`, caller is a non-HR/Admin employee | `403 Forbidden` |
| Employee attempts to change another user's status | `PATCH /Status` with `status: 5` on application owned by a different user | `403 Forbidden` |
| Status change on non-existent application | `PATCH /Status` with `id: 9999` | `412 Precondition Failed` |
| Delete an Approved application | `DELETE /api/OfficeDayChangeApplication/13`, status is `Approved` | `204 No Content` — application and its `OfficeDaysHistory` record removed |
| Delete a non-Approved application | `DELETE /api/OfficeDayChangeApplication/14`, status is `Requested` | `204 No Content` — only the application is removed |
| Delete non-existent application | `DELETE /api/OfficeDayChangeApplication/9999` | `412 Precondition Failed` |
| Get all status values | `GET /api/OfficeDayChangeApplication/AllStatus` | `200 OK` — 6-item array (statuses 1–6); `CancelRequestApproved` and `CancelRequestRejected` excluded |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request requiring `IsHrOrAdmin` policy with a non-HR/Admin token | `403 Forbidden` |
