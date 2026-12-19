# Leave Applications API

## Feature Overview

Manages employee leave applications including creation, retrieval, status transitions, and bulk import from CSV. Supports multi-month leave splitting, leave balance validation, and email notifications on status changes.

**Base path:** `/Api/LeaveApplications`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Any authenticated user (StandardUser policy)

> Per-endpoint role differences exist: `PUT /Api/LeaveApplications/{id}`, `DELETE /Api/LeaveApplications/{id}`, `POST /Api/LeaveApplications/DataFilePreview`, and `POST /Api/LeaveApplications/Upload` are restricted to **HR | Admin** only. `PATCH /Api/LeaveApplications/Status` has role-sensitive behaviour: non-HR/Admin users may only request cancellation or cancel their own applications.

---

## Data Model

### LeaveApplicationDto (request body for create/update)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Primary key. `0` (or omit) when creating a new application. |
| `userId` | `integer` | Yes | ID of the user the leave is for. Non-HR/Admin callers have this field overridden with their own ID. |
| `fromDate` | `string (date)` | Yes | Leave start date in `YYYY-MM-DD` format. |
| `toDate` | `string (date)` | Yes | Leave end date in `YYYY-MM-DD` format. |
| `leaveType` | `integer` | Yes | Leave type integer value (see leave type reference below). |
| `totalNumberOfWorkingDays` | `decimal` | Yes | Number of working days covered by the leave. Must match the system-calculated value. |
| `status` | `integer` | Yes | Leave status integer value. Ignored on create — always set to `Requested` by the service. |
| `includeSingleHalfDay` | `boolean` | No | `true` if the application covers only a half day. |
| `description` | `string` | No | Applicant's notes or reason for the leave. |
| `supervisorComment` | `string` | No | Supervisor notes. Typically populated by HR/Admin on status change. |
| `leaveSupportingDocumentName` | `string` | Conditional | Required when `leaveType` is `SickLeave` (2) and a new application is being created. |

### LeaveApplicationDetailDto (response)

Inherits all fields from `LeaveApplicationDto` and adds:

| Field | Type | Description |
|---|---|---|
| `leaveTypeDisplayName` | `string` | Human-readable leave type label (e.g. `"Casual Leave"`). |
| `leaveStatusDisplayName` | `string` | Human-readable status label (e.g. `"Requested"`). |
| `created` | `string (datetime)` | UTC timestamp when the record was created. |
| `applicant` | `object` | Nested applicant details — see `ApplicantDto` below. |

### ApplicantDto

| Field | Type | Description |
|---|---|---|
| `name` | `string` | Full name of the applicant. |
| `teamNames` | `string[]` | Names of all teams the applicant belongs to. |

### LeaveStatusChangeDto (request body for status update)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | ID of the leave application to transition. |
| `status` | `integer` | Yes | Target status integer value. |
| `message` | `string` | No | Optional supervisor comment. Only persisted when caller is HR or Admin. |

### LeaveDataImportDto (bulk import preview/upload)

| Field | Type | Description |
|---|---|---|
| `email` | `string` | Email address used to match the user in the system. |
| `leaveTypeDisplayName` | `string` | Display name of the leave type (e.g. `"Casual Leave"`). |
| `leaveType` | `integer` | Leave type integer value. |
| `fromDate` | `string` | Leave start date. |
| `toDate` | `string` | Leave end date. |
| `totalDays` | `decimal` | Number of working days. |
| `includeHalfDay` | `boolean` | Whether the entry is a half-day leave. |
| `isInvalid` | `boolean` | Set by the import preview service when validation fails. |
| `errorList` | `string[]` | List of validation error messages for this row. |
| `comments` | `string` | Additional import notes. |

### Leave Type Reference

| Value | Display Name |
|---|---|
| `1` | Casual Leave |
| `2` | Sick Leave with Doc |
| `3` | Sick Leave w/o Doc |
| `4` | Unpaid Leave |
| `5` | Maternity Leave |
| `6` | Paternity Leave |

### Leave Status Reference

| Value | Display Name |
|---|---|
| `1` | Requested |
| `2` | Approved |
| `3` | Rejected |
| `4` | Cancelled |
| `5` | Cancel Requested |
| `6` | Cancelled By User |
| `7` | Cancel Request Approved |
| `8` | Cancel Request Rejected |

> `CancelRequestApproved` (7) and `CancelRequestRejected` (8) are internal transition statuses. They are not returned by `GET /Api/LeaveApplications/AllStatus` — they are resolved by the service to `Cancelled` and `Approved` respectively before persisting.

---

## Business Rules

| Rule | Details |
|---|---|
| Non-HR/Admin cannot apply for another user | On `POST`, if the caller is not HR or Admin, `userId` in the body is always overridden with the authenticated user's own ID. |
| Past-date leave is restricted by type | Non-HR/Admin users may not apply for leave with a `fromDate` in the past, except for `SickLeave` (2) and `SickLeaveWoDoc` (3). |
| Overlapping applications are rejected | A new application is rejected if another `Requested` or `Approved` application already exists for the same user with an overlapping date range. |
| `totalNumberOfWorkingDays` must be accurate | The submitted value must exactly equal the system-calculated working day count for the given date range. A mismatch returns `400 Bad Request`. |
| SickLeave requires a supporting document | A new `SickLeave` (2) application in `Requested` status must include `leaveSupportingDocumentName`. |
| Multi-month leave is split automatically | If `fromDate` and `toDate` span different calendar months (and the leave type is not Maternity Leave), the service splits the application into multiple per-month records. |
| Maternity Leave is never split | Maternity Leave spanning multiple months is stored as a single application. |
| Leave balance is checked before saving | For all leave types except Maternity, Paternity, and Unpaid, the user must have sufficient remaining leave balance. |
| Only certain statuses allow editing | An application may only be created or updated when its current status is `Requested`, `Approved`, or `CancelRequested`. |
| Status transitions are strictly controlled | Valid transitions: `Requested` → `Approved`, `Rejected`, `CancelledByUser`, or `Cancelled`. `Approved` → `CancelRequested`. `CancelRequested` → `CancelRequestApproved` (stored as `Cancelled`) or `CancelRequestRejected` (stored as `Approved`). |
| Cancellation requires a valid period | Cancellation is allowed only when `toDate` is today or in the future, or within the configured `AllowedCancellationPeriod` days in the past. |
| Non-HR/Admin status transitions are limited | Regular users may only set status to `CancelledByUser` or `CancelRequested`. Setting any other status returns `403 Forbidden`. |
| Users cannot cancel another user's application | Non-HR/Admin users may only change the status of their own applications. |
| Supervisor comments are HR/Admin-only | The `message` field in `LeaveStatusChangeDto` is only saved when the caller is HR or Admin. |
| Last-working-date users can only apply Unpaid Leave | If a user has a last working date set and `IsSetLeaveBalanceToZero` is `true`, only `UnpaidLeave` (4) may be applied. |
| Bulk import sets status to Approved | All records uploaded via `POST /Api/LeaveApplications/Upload` are stored with `Approved` status regardless of the source data. |
| Bulk import is transactional | All rows in an upload succeed or the entire batch is rolled back. |
| `GET /Api/LeaveApplications` is role-sensitive | HR/Admin callers receive all applications; regular users receive only their own. |
| `GET /Api/Users/{userId}/LeaveApplications` access check | If the caller has permission for the requested `userId` (HR, Admin, or own record), that user's applications are returned; otherwise the caller's own applications are returned. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/Api/LeaveApplications` | Create a new leave application. |
| `PUT` | `/Api/LeaveApplications/{id}` | Update an existing leave application (HR/Admin only). |
| `GET` | `/Api/Users/{userId}/LeaveApplications` | Get all leave applications for a specific user. |
| `GET` | `/Api/LeaveApplications` | Get all leave applications (HR/Admin gets all; others get own). |
| `GET` | `/Api/LeaveApplications/{id}` | Get a single leave application by ID. |
| `DELETE` | `/Api/LeaveApplications/{id}` | Delete a leave application (HR/Admin only). |
| `PATCH` | `/Api/LeaveApplications/Status` | Change the status of a leave application. |
| `POST` | `/Api/LeaveApplications/DataFilePreview` | Preview and validate a CSV file before import (HR/Admin only). |
| `POST` | `/Api/LeaveApplications/Upload` | Bulk-import pre-validated leave records (HR/Admin only). |
| `GET` | `/Api/LeaveApplications/AllStatus` | Get all available leave status options. |
| `GET` | `/Api/LeaveApplications/AllTypes` | Get all available leave type options. |
| `GET` | `/Api/LeaveApplications/LeaveTypes/{userId}` | Get leave types available to a specific user. |

---

### POST /Api/LeaveApplications

Creates one or more leave application records for the authenticated user. If the leave spans multiple calendar months (and is not Maternity Leave), the service automatically splits it into per-month records and returns all of them.

#### Request

```http
POST /Api/LeaveApplications
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 15,                        // ID of the user; overridden with caller's ID if caller is not HR/Admin
  "fromDate": "2025-07-01",            // leave start date (YYYY-MM-DD)
  "toDate": "2025-07-05",              // leave end date (YYYY-MM-DD)
  "leaveType": 1,                      // leave type value: 1=Casual, 2=SickLeave, 3=SickLeaveWoDoc, 4=Unpaid, 5=Maternity, 6=Paternity
  "totalNumberOfWorkingDays": 5.0,     // must match the system-calculated working day count for the date range
  "status": 1,                         // status is ignored on create; always set to Requested (1) by the service
  "includeSingleHalfDay": false,       // true if only a half day is being taken
  "description": "Family function",   // optional reason or notes from the applicant
  "leaveSupportingDocumentName": null  // required for SickLeave (type 2) new applications; null otherwise
}
```

#### Success Response — 201 Created

Returns an array of created records. Contains one item for same-month leaves, two or more items when the application was split across months.

```jsonc
[
  {
    "id": 101,                            // auto-assigned primary key of the leave record
    "userId": 15,                         // ID of the employee the leave belongs to
    "fromDate": "2025-07-01",             // effective start date of this record
    "toDate": "2025-07-05",               // effective end date of this record
    "leaveType": 1,                       // leave type integer value
    "leaveTypeDisplayName": "Casual Leave", // human-readable leave type label
    "totalNumberOfWorkingDays": 5.0,      // working days counted for this record
    "status": 1,                          // current status integer value (1 = Requested)
    "leaveStatusDisplayName": "Requested", // human-readable status label
    "includeSingleHalfDay": false,        // whether this covers a half day
    "description": "Family function",     // applicant's notes
    "supervisorComment": null,            // supervisor notes; null until HR/Admin comments
    "leaveSupportingDocumentName": null,  // supporting document name for SickLeave
    "created": "2025-07-01T06:00:00Z",   // UTC timestamp of record creation
    "applicant": {
      "name": "John Doe",                 // full name of the applicant
      "teamNames": ["Backend", "Mobile"] // teams the applicant belongs to
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `fromDate` is in the past and leave type does not allow back-dated applications. |
| `400 Bad Request` | An overlapping `Requested` or `Approved` application already exists for the same user and date range. |
| `400 Bad Request` | `totalNumberOfWorkingDays` does not match the system-calculated value or is zero. |
| `400 Bad Request` | `leaveType` is `SickLeave` (2) and `leaveSupportingDocumentName` is empty. |
| `400 Bad Request` | Insufficient leave balance for the requested leave type. |
| `400 Bad Request` | User has a last working date set with leave balance zeroed out and the type is not `UnpaidLeave`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### PUT /Api/LeaveApplications/{id}

Updates an existing leave application. Restricted to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the leave application to update. Must match `id` in the request body. |

#### Request

```http
PUT /Api/LeaveApplications/101
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 101,                           // must match the {id} path parameter
  "userId": 15,                        // ID of the user the leave belongs to
  "fromDate": "2025-07-01",            // updated leave start date (YYYY-MM-DD)
  "toDate": "2025-07-03",              // updated leave end date (YYYY-MM-DD)
  "leaveType": 1,                      // leave type integer value
  "totalNumberOfWorkingDays": 3.0,     // updated working day count; must match system calculation
  "status": 1,                         // current or desired status integer value
  "includeSingleHalfDay": false,       // whether this covers a half day
  "description": "Updated reason",    // updated notes from the applicant
  "leaveSupportingDocumentName": null  // supporting document name if applicable
}
```

#### Success Response — 200 OK

Returns an array containing the updated record(s).

```jsonc
[
  {
    "id": 101,                            // primary key of the updated record
    "userId": 15,                         // ID of the employee
    "fromDate": "2025-07-01",             // updated start date
    "toDate": "2025-07-03",               // updated end date
    "leaveType": 1,                       // leave type integer value
    "leaveTypeDisplayName": "Casual Leave", // human-readable leave type
    "totalNumberOfWorkingDays": 3.0,      // updated working days
    "status": 1,                          // current status integer value
    "leaveStatusDisplayName": "Requested", // human-readable status
    "includeSingleHalfDay": false,        // whether this covers a half day
    "description": "Updated reason",      // updated applicant notes
    "supervisorComment": null,            // supervisor comment
    "leaveSupportingDocumentName": null,  // supporting document name
    "created": "2025-07-01T06:00:00Z",   // original creation timestamp (unchanged)
    "applicant": {
      "name": "John Doe",                 // full name of the applicant
      "teamNames": ["Backend"]           // teams the applicant belongs to
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | Current application status is not `Requested`, `Approved`, or `CancelRequested`. |
| `400 Bad Request` | `totalNumberOfWorkingDays` does not match the system-calculated value or is zero. |
| `400 Bad Request` | Insufficient leave balance for the updated leave. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Users/{userId}/LeaveApplications

Returns all leave applications for the specified user, filtered by the provided query parameters. If the caller does not have permission for the requested `userId` (i.e. is not HR, Admin, or the user themselves), the endpoint silently returns the caller's own applications instead.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose applications to retrieve. `0` causes the endpoint to fall back to the caller's own ID. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Filter start date (`YYYY-MM-DD`). Only applications with dates on or after this value are returned. |
| `toDate` | `string (date)` | Yes | Filter end date (`YYYY-MM-DD`). Only applications with dates on or before this value are returned. |
| `applicationType` | `integer` | No | Filter by leave type integer value. Omit to return all types. |
| `applicationStatus` | `integer` | No | Filter by leave status integer value. Omit to return all statuses. |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Page size (max 100). |
| `searchValue` | `string` | No | Optional text search filter. |

#### Request

```http
GET /Api/Users/15/LeaveApplications?fromDate=2025-01-01&toDate=2025-12-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of leave application detail records matching the filter. Empty array `[]` if none match.

```jsonc
[
  {
    "id": 101,                             // primary key of the leave record
    "userId": 15,                          // ID of the employee
    "fromDate": "2025-07-01",              // leave start date
    "toDate": "2025-07-05",               // leave end date
    "leaveType": 1,                        // leave type integer value
    "leaveTypeDisplayName": "Casual Leave", // human-readable leave type
    "totalNumberOfWorkingDays": 5.0,       // working days for this record
    "status": 2,                           // current status integer value (2 = Approved)
    "leaveStatusDisplayName": "Approved",  // human-readable status
    "includeSingleHalfDay": false,         // whether this is a half-day leave
    "description": "Family function",      // applicant notes
    "supervisorComment": "Approved",       // supervisor comment
    "leaveSupportingDocumentName": null,   // supporting document name
    "created": "2025-06-25T08:00:00Z",    // UTC creation timestamp
    "applicant": {
      "name": "John Doe",                  // applicant full name
      "teamNames": ["Backend"]            // applicant team names
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/LeaveApplications

Returns leave applications filtered by the provided query parameters. HR and Admin callers receive all applications in the system; regular users receive only their own.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Filter start date (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | Filter end date (`YYYY-MM-DD`). |
| `applicationType` | `integer` | No | Filter by leave type integer value. |
| `applicationStatus` | `integer` | No | Filter by leave status integer value. |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Page size (max 100). |
| `searchValue` | `string` | No | Optional text search filter. |

#### Request

```http
GET /Api/LeaveApplications?fromDate=2025-01-01&toDate=2025-12-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of leave application detail records. Empty array `[]` if none match.

```jsonc
[
  {
    "id": 101,                             // primary key of the leave record
    "userId": 15,                          // ID of the employee
    "fromDate": "2025-07-01",              // leave start date
    "toDate": "2025-07-05",               // leave end date
    "leaveType": 1,                        // leave type integer value
    "leaveTypeDisplayName": "Casual Leave", // human-readable leave type
    "totalNumberOfWorkingDays": 5.0,       // working days for this record
    "status": 2,                           // current status integer value
    "leaveStatusDisplayName": "Approved",  // human-readable status label
    "includeSingleHalfDay": false,         // whether this is a half-day leave
    "description": "Family function",      // applicant notes
    "supervisorComment": "Approved",       // supervisor comment
    "leaveSupportingDocumentName": null,   // supporting document name
    "created": "2025-06-25T08:00:00Z",    // UTC creation timestamp
    "applicant": {
      "name": "John Doe",                  // applicant full name
      "teamNames": ["Backend"]            // applicant team names
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/LeaveApplications/{id}

Retrieves a single leave application by its ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the leave application to retrieve. |

#### Request

```http
GET /Api/LeaveApplications/101
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                             // primary key of the leave record
  "userId": 15,                          // ID of the employee
  "fromDate": "2025-07-01",              // leave start date
  "toDate": "2025-07-05",               // leave end date
  "leaveType": 1,                        // leave type integer value
  "leaveTypeDisplayName": "Casual Leave", // human-readable leave type
  "totalNumberOfWorkingDays": 5.0,       // working days for this record
  "status": 1,                           // current status integer value (1 = Requested)
  "leaveStatusDisplayName": "Requested", // human-readable status
  "includeSingleHalfDay": false,         // whether this is a half-day leave
  "description": "Family function",      // applicant notes
  "supervisorComment": null,             // supervisor comment; null if not yet set
  "leaveSupportingDocumentName": null,   // supporting document name
  "created": "2025-06-25T08:00:00Z",    // UTC creation timestamp
  "applicant": {
    "name": "John Doe",                  // applicant full name
    "teamNames": ["Backend"]            // applicant team names
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No leave application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### DELETE /Api/LeaveApplications/{id}

Deletes a leave application. Restricted to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the leave application to delete. |

#### Request

```http
DELETE /Api/LeaveApplications/101
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PATCH /Api/LeaveApplications/Status

Changes the status of a leave application. The set of allowed target statuses depends on the caller's role and the current application status.

#### Request

```http
PATCH /Api/LeaveApplications/Status
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 101,           // ID of the leave application to transition
  "status": 2,         // target status integer value (see status reference table)
  "message": "Looks good, approved." // optional supervisor comment; only saved when caller is HR/Admin
}
```

#### Success Response — 200 OK

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The requested status transition is not valid from the current status. |
| `400 Bad Request` | The cancellation period has expired (application's `toDate` is past the allowed cancellation window). |
| `403 Forbidden` | Non-HR/Admin caller attempts to set a status other than `CancelledByUser` or `CancelRequested`. |
| `403 Forbidden` | Non-HR/Admin caller attempts to change the status of another user's application. |
| `404 Not Found` | No leave application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /Api/LeaveApplications/DataFilePreview

Validates a CSV file and returns the parsed leave rows with any validation errors highlighted. Restricted to HR and Admin. The file is not saved — this is a dry-run preview before upload.

#### Request

```http
POST /Api/LeaveApplications/DataFilePreview
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

| Form Field | Type | Description |
|---|---|---|
| `dataFile` | `file` | CSV file to validate. Only `.csv` files are accepted. |

#### Success Response — 200 OK

Returns an array of parsed rows. Each row includes validation flags — `isInvalid: true` rows should not be submitted to the upload endpoint.

```jsonc
[
  {
    "email": "john.doe@example.com",   // email used to match the user in the system
    "leaveTypeDisplayName": "Casual Leave", // display name of the leave type from the CSV
    "leaveType": 1,                    // leave type integer value resolved from the display name
    "fromDate": "2025-07-01",          // leave start date from the CSV
    "toDate": "2025-07-05",           // leave end date from the CSV
    "totalDays": 5.0,                  // total working days from the CSV
    "includeHalfDay": false,           // whether this row is a half-day entry
    "isInvalid": false,                // true if any validation error was found for this row
    "errorList": [],                   // list of validation error messages for this row
    "comments": null                   // additional import notes
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The uploaded file is not a CSV file. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /Api/LeaveApplications/Upload

Bulk-imports a list of pre-validated leave records. All records are saved with `Approved` status. The entire batch is transactional — if any row fails (e.g. email not found), the whole import is rolled back. Restricted to HR and Admin.

#### Request

```http
POST /Api/LeaveApplications/Upload
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
[
  {
    "email": "john.doe@example.com",   // email used to find the user in the system
    "leaveTypeDisplayName": "Casual Leave", // display name of the leave type
    "leaveType": 1,                    // leave type integer value
    "fromDate": "2025-07-01",          // leave start date
    "toDate": "2025-07-05",           // leave end date
    "totalDays": 5.0,                  // total working days to record
    "includeHalfDay": false,           // whether this is a half-day entry
    "isInvalid": false,                // must be false; invalid rows should be excluded before upload
    "errorList": [],                   // validation error list from preview; should be empty
    "comments": null                   // additional import notes
  }
]
```

#### Success Response — 200 OK

Returns `true` when all records were imported successfully.

```jsonc
true // boolean true indicates all records were inserted within the transaction
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | A row references an email address that does not match any user in the system. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/LeaveApplications/AllStatus

Returns all leave statuses available for display and filtering. `CancelRequestApproved` and `CancelRequestRejected` are excluded as they are internal transition states.

#### Request

```http
GET /Api/LeaveApplications/AllStatus
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Requested" },       // leave is submitted and awaiting review
  { "value": 2, "name": "Approved" },        // leave has been approved by HR/Admin
  { "value": 3, "name": "Rejected" },        // leave was rejected
  { "value": 4, "name": "Cancelled" },       // leave was cancelled (via cancel request approval)
  { "value": 5, "name": "Cancel Requested" }, // user has requested cancellation of an approved leave
  { "value": 6, "name": "Cancelled By User" } // user cancelled their own requested leave
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/LeaveApplications/AllTypes

Returns all available leave types.

#### Request

```http
GET /Api/LeaveApplications/AllTypes
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Casual Leave" },        // standard casual leave
  { "value": 2, "name": "Sick Leave with Doc" }, // sick leave with a supporting medical document
  { "value": 3, "name": "Sick Leave w/o Doc" },  // sick leave without a medical document
  { "value": 4, "name": "Unpaid Leave" },        // leave taken without pay; not deducted from balance
  { "value": 5, "name": "Maternity Leave" },     // maternity leave; not split across months
  { "value": 6, "name": "Paternity Leave" }      // paternity leave
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/LeaveApplications/LeaveTypes/{userId}

Returns leave types available to a specific user. If the user has their leave balance set to zero (last working date set with `IsSetLeaveBalanceToZero = true`), only `UnpaidLeave` is returned.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user to retrieve available leave types for. |

#### Request

```http
GET /Api/LeaveApplications/LeaveTypes/15
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Casual Leave" },        // returned when user has a normal leave balance
  { "value": 2, "name": "Sick Leave with Doc" }, // returned when user has a normal leave balance
  { "value": 3, "name": "Sick Leave w/o Doc" },  // returned when user has a normal leave balance
  { "value": 4, "name": "Unpaid Leave" },        // always returned; also the only type when balance is zeroed
  { "value": 5, "name": "Maternity Leave" },     // returned when user has a normal leave balance
  { "value": 6, "name": "Paternity Leave" }      // returned when user has a normal leave balance
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                           // mirrors the HTTP status code
  "title": "Leave application already exists for the selected date range", // human-readable error message
  "instance": "/Api/LeaveApplications",                                    // request path where the error occurred
  "detail": "..."                                                          // stack trace; only present in development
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
| Regular user creates a leave for themselves | `POST` with valid dates, `leaveType: 1`, correct `totalNumberOfWorkingDays`, no overlapping applications | `201 Created` with one-element array |
| Regular user sets another user's ID in the body | `POST` with `userId` of a different user | `201 Created` — `userId` silently overridden with caller's own ID |
| HR creates a leave on behalf of another user | `POST` with valid `userId` for another user, caller is HR | `201 Created` with the specified `userId` preserved |
| Leave spans two calendar months | `POST` with `fromDate` in January and `toDate` in February, `leaveType: 1` | `201 Created` with two-element array, one per month |
| Maternity leave spans multiple months | `POST` with `leaveType: 5`, dates spanning two months | `201 Created` with single record — no split applied |
| Overlapping leave exists | `POST` where dates overlap an existing `Requested` or `Approved` application for the same user | `400 Bad Request` — overlapping date range |
| Back-dated Casual Leave by regular user | `POST` with `fromDate` in the past, `leaveType: 1`, caller is not HR/Admin | `400 Bad Request` — past dates not allowed for this type |
| Back-dated Sick Leave by regular user | `POST` with `fromDate` in the past, `leaveType: 3` | `201 Created` — Sick Leave types allow past dates |
| Back-dated leave by HR | `POST` with `fromDate` in the past, `leaveType: 1`, caller is HR | `201 Created` — HR/Admin bypass past-date restriction |
| Incorrect `totalNumberOfWorkingDays` | `POST` with `totalNumberOfWorkingDays: 3` when the actual working days for the range are 5 | `400 Bad Request` — invalid total working days |
| SickLeave without document | `POST` with `leaveType: 2`, `leaveSupportingDocumentName: null`, new application | `400 Bad Request` — document required |
| Insufficient leave balance | `POST` with `leaveType: 1` but user has 0 remaining casual leave days | `400 Bad Request` — insufficient leave balance |
| User with zeroed balance applies Casual Leave | `POST` with `leaveType: 1`, user has `IsSetLeaveBalanceToZero = true` | `400 Bad Request` — only unpaid leave is allowed |
| User with zeroed balance applies Unpaid Leave | `POST` with `leaveType: 4`, user has `IsSetLeaveBalanceToZero = true` | `201 Created` — unpaid leave is always allowed |
| HR updates an existing application | `PUT /Api/LeaveApplications/101` with matching `id` in body, valid data | `200 OK` with updated record |
| URL and body ID mismatch on update | `PUT /Api/LeaveApplications/101` with `"id": 202` in body | `400 Bad Request` — ID mismatch |
| Regular user calls PUT | `PUT /Api/LeaveApplications/101`, caller is not HR/Admin | `403 Forbidden` |
| HR approves a requested leave | `PATCH /Api/LeaveApplications/Status` with `status: 2`, current status is `Requested` | `200 OK` — status transitions to Approved |
| HR rejects a requested leave | `PATCH /Api/LeaveApplications/Status` with `status: 3`, current status is `Requested` | `200 OK` — status transitions to Rejected |
| User requests cancellation of approved leave | `PATCH` with `status: 5` (CancelRequested), current status is `Approved`, toDate is future | `200 OK` — status transitions to CancelRequested |
| HR approves a cancellation request | `PATCH` with `status: 7` (CancelRequestApproved), current status is CancelRequested | `200 OK` — status stored as `Cancelled` |
| HR rejects a cancellation request | `PATCH` with `status: 8` (CancelRequestRejected), current status is CancelRequested | `200 OK` — status reverted to `Approved` |
| User cancels a past leave outside allowed period | `PATCH` with `status: 5`, `toDate` is beyond the configured cancellation window | `400 Bad Request` — cancellation period expired |
| Regular user approves their own leave | `PATCH` with `status: 2`, caller is not HR/Admin | `403 Forbidden` — only HR/Admin may approve |
| Regular user cancels another user's leave | `PATCH` with `status: 6` for an application owned by a different user, caller is not HR/Admin | `403 Forbidden` |
| Status transition on non-existent application | `PATCH` with `id` that does not exist | `412 Precondition Failed` |
| HR gets all leave applications | `GET /Api/LeaveApplications?fromDate=2025-01-01&toDate=2025-12-31`, caller is HR | `200 OK` with all applications in the system for that period |
| Regular user gets all leave applications | `GET /Api/LeaveApplications?fromDate=2025-01-01&toDate=2025-12-31`, caller is a standard user | `200 OK` with only the caller's own applications |
| Get applications for a specific user with permission | `GET /Api/Users/15/LeaveApplications`, caller is HR or user 15 | `200 OK` with user 15's applications |
| Get applications for another user without permission | `GET /Api/Users/15/LeaveApplications`, caller is a standard user with a different ID | `200 OK` with the caller's own applications (silently redirected) |
| Get single application that exists | `GET /Api/LeaveApplications/101` | `200 OK` with the record |
| Get single application that does not exist | `GET /Api/LeaveApplications/9999` | `404 Not Found` |
| HR deletes a leave application | `DELETE /Api/LeaveApplications/101`, caller is HR | `204 No Content` |
| Regular user calls DELETE | `DELETE /Api/LeaveApplications/101`, caller is not HR/Admin | `403 Forbidden` |
| Preview valid CSV file | `POST /Api/LeaveApplications/DataFilePreview` with a valid CSV | `200 OK` with parsed rows, all `isInvalid: false` |
| Preview CSV with unknown user email | `POST /Api/LeaveApplications/DataFilePreview` with a row containing an unrecognised email | `200 OK` with that row marked `isInvalid: true` |
| Preview non-CSV file | `POST /Api/LeaveApplications/DataFilePreview` with an `.xlsx` file | `400 Bad Request` — only CSV is accepted |
| Bulk upload valid data | `POST /Api/LeaveApplications/Upload` with all valid rows | `200 OK` returning `true` |
| Bulk upload with unknown email | `POST /Api/LeaveApplications/Upload` with one row containing an email not in the system | `400 Bad Request` — entire transaction rolled back |
| Get all statuses | `GET /Api/LeaveApplications/AllStatus` | `200 OK` with 6 statuses (CancelRequestApproved and CancelRequestRejected excluded) |
| Get all types | `GET /Api/LeaveApplications/AllTypes` | `200 OK` with all 6 leave types |
| Get leave types for user with normal balance | `GET /Api/LeaveApplications/LeaveTypes/15`, user has normal balance | `200 OK` with all 6 leave types |
| Get leave types for user with zeroed balance | `GET /Api/LeaveApplications/LeaveTypes/15`, user has `IsSetLeaveBalanceToZero = true` | `200 OK` with only `UnpaidLeave` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
