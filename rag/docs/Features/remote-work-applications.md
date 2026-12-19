# Remote Work Applications API

## Feature Overview

Manages remote work applications that allow employees to request working arrangements outside the office. Supported types are Client Visit, Work From Home, Office Outing, and Exchange Office Day. Applications go through a multi-step status lifecycle from submission to approval, rejection, or cancellation. HR and Admin users can manage all applications; standard users can only access and manage their own.

**Base path:** `/Api`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** StandardUser (all authenticated users) for most endpoints. HR | Admin required for endpoints marked below.

> Note per-endpoint role differences:
> - `GET /Api/RemoteWorkApplications` — HR | Admin only
> - `DELETE /Api/RemoteWorkApplications/{id}` — HR | Admin only
> - `PUT /Api/RemoteWorkApplications/{id}` — HR | Admin only
> - `POST /Api/RemoteWorkApplications/DataFilePreview` — HR | Admin only
> - `POST /Api/RemoteWorkApplications/Upload` — HR | Admin only
> - All other endpoints — any authenticated user (with ownership checks where applicable)

---

## Data Model

### RemoteWorkApplicationDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. `0` on creation. |
| `userId` | `integer` | Yes | ID of the employee the application belongs to. |
| `fromDate` | `string (date)` | Yes | ISO 8601 start date of the remote work period (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | ISO 8601 end date of the remote work period (`YYYY-MM-DD`). |
| `type` | `integer` | Yes | Remote work type: `1` = Client Visit, `2` = Work From Home, `3` = Office Outing, `4` = Exchange Office Day. |
| `remoteWorkTypeDisplayName` | `string` | — | Human-readable label for `type`. Read-only (computed). |
| `totalNumberOfWorkingDays` | `integer` | Yes | Number of working days spanned by the application. Must match the server-calculated value. |
| `alternativeOfficeDate` | `string (date)` | No | Required for Exchange Office Day (`type = 4`). The office day that compensates for the remote day. Must be a weekday, not a public holiday, not a team office day, and different from `fromDate`. |
| `status` | `integer (enum)` | — | Application status (see status table below). Set by the server; ignored on create. |
| `remoteWorkStatusDisplayName` | `string` | — | Human-readable label for `status`. Read-only (computed). |
| `description` | `string` | No | Optional applicant note or HR/Admin comment. |
| `supervisorComment` | `string` | No | Optional supervisor comment. |
| `created` | `string (date)` | — | Date the record was created. Read-only. |
| `applicant` | `object` | — | Embedded applicant info. Read-only. |
| `applicant.name` | `string` | — | Full name of the applicant. |
| `applicant.teamNames` | `string[]` | — | Names of the teams the applicant belongs to. |

### RemoteWorkChangeStatusDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | ID of the application whose status is being changed. |
| `status` | `integer (enum)` | Yes | Target status value (see status table below). |
| `message` | `string` | No | Optional message from HR/Admin written to `description` on the application. Only applied when the caller is HR or Admin. |

### RemoteWorkStatusTypeDto

| Field | Type | Description |
|---|---|---|
| `value` | `integer` | Numeric enum value of the remote work type. |
| `displayName` | `string` | Human-readable label (e.g. `"Work From Home"`). |

### RemoteWorkDataImportDto

| Field | Type | Description |
|---|---|---|
| `email` | `string` | Email address used to resolve the target user. |
| `remoteWorkTypeDisplayName` | `string` | Display name of the remote work type (e.g. `"Work From Home"`). |
| `fromDate` | `string` | Start date of the application as a parseable date string. |
| `toDate` | `string` | End date of the application as a parseable date string. |
| `totalDays` | `decimal` | Total working days for the application. |

### RemoteWorkSummaryResponseDto

| Field | Type | Description |
|---|---|---|
| `exchangeDayTotal` | `integer` | Annual limit of Exchange Office Days configured globally. |
| `exchangeDayRequested` | `integer` | Exchange Office Days with `Requested` status in the year. |
| `exchangeDayApproved` | `integer` | Exchange Office Days with `Approved` status in the year. |
| `exchangeDayRemaining` | `integer` | Remaining Exchange Office Days (`total - requested - approved`). |
| `clientVisitRequested` | `integer` | Client Visit working days with `Requested` status in the year. |
| `clientVisitApproved` | `integer` | Client Visit working days with `Approved` status in the year. |
| `outingRequested` | `integer` | Office Outing working days with `Requested` status in the year. |
| `outingApproved` | `integer` | Office Outing working days with `Approved` status in the year. |

### Application Status Values

| Value | Name | Description |
|---|---|---|
| `1` | `Requested` | Initial status set automatically on creation. |
| `2` | `Approved` | Approved by HR or Admin. |
| `3` | `Rejected` | Rejected by HR or Admin. |
| `4` | `Cancelled` | Cancelled (by HR/Admin or as a result of a cancel request being approved). |
| `5` | `CancelRequested` | Employee requested cancellation of an approved application. |
| `6` | `CancelledByUser` | Cancelled directly by the employee (only possible before approval). |
| `7` | `CancelRequestApproved` | Internal transition value; treated as `Cancelled` when submitted. |
| `8` | `CancelRequestRejected` | Internal transition value; treated as `Approved` when submitted. |

> `CancelRequestApproved` and `CancelRequestRejected` are not returned by the `GET /Api/RemoteWorkApplications/AllApplicationStatus` endpoint.

---

## Business Rules

| Rule | Details |
|---|---|
| Ownership check | A standard user may only read or create applications for themselves. HR/Admin and users with team permission may access any user's applications. |
| No backdated applications for standard users | Standard users cannot submit an application with a `fromDate` in the past. HR/Admin users are exempt from this check. |
| Remote work must be enabled | If the user has a personal remote work setting and it is disabled, the submission is rejected. If no personal setting exists, the user's current team setting is evaluated; if the team does not have remote work enabled, the submission is rejected. HR/Admin users bypass this check. |
| Annual limit enforcement (WorkFromHome, ExchangeOfficeDay) | Standard users cannot exceed their prorated annual limit. The limit is calculated as `ceil((annualLimit / 12) * workingMonths)`, capped at `annualLimit`. HR/Admin users are not subject to this limit. |
| Duplicate application check | A new application cannot overlap an existing `Requested` or `Approved` application for the same user over the same date range. |
| Duplicate alternative office date (ExchangeOfficeDay) | A user cannot submit two Exchange Office Day applications that share the same `alternativeOfficeDate` within the same year if the existing one is `Requested` or `Approved`. |
| Alternative date validation (ExchangeOfficeDay) | The `alternativeOfficeDate` must not be a Saturday or Sunday, must not be a public holiday, must not already be one of the team's regular office days, and must differ from `fromDate`. |
| User must belong to a team | Submission requires the user to have at least one team assignment. |
| Working days must be accurate | On creation, `totalNumberOfWorkingDays` is validated against the server-calculated value. A mismatch returns `400 Bad Request`. |
| Status preservation on update | When updating an existing application via `PUT`, the status field from the stored record is retained; the caller cannot override it through this endpoint. |
| New application status | All new applications are created with status `Requested` regardless of the value passed in the request. |
| Status transitions for standard users | Standard users may only set status to `CancelledByUser` (from `Requested`, `fromDate >= today`) or `CancelRequested` (from `Approved`, `fromDate >= today`). |
| Status transitions for HR/Admin | HR/Admin may apply any status transition. They also intercept `CancelRequestApproved` → `Cancelled` and `CancelRequestRejected` → `Approved`. |
| HR/Admin description override | When HR/Admin sets a non-empty `message` in `RemoteWorkChangeStatusDto`, the `description` field of the application is overwritten. |
| URL and body ID must match on PUT | The `{id}` path parameter and the `id` field in the request body must be identical. |
| Bulk upload sets status to Approved | Applications created via the CSV upload flow are always set to `Approved` with description `"Uploaded By System"`. |
| Remote work type visibility | `GET /Api/RemoteWorkApplications/Type` hides `WorkFromHome` if the global `AdditionalWorkFromHomeAnnualLimit` is `0` or less, and hides `ExchangeOfficeDay` if `ExchangeOfficeDayAnnualLimit` is `0` or less — but only for standard users. HR/Admin always see all types. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/Api/RemoteWorkApplications` | Retrieve all remote work applications (HR/Admin only). |
| `GET` | `/Api/Users/{userId}/RemoteWorkApplications/{id}` | Retrieve a single application by ID for a specific user. |
| `GET` | `/Api/Users/{userId}/RemoteWorkApplications` | Retrieve all applications for a specific user. |
| `GET` | `/Api/RemoteWorkApplications/AllApplicationStatus` | Retrieve the list of valid application status values. |
| `GET` | `/Api/RemoteWorkApplications/Type` | Retrieve the list of remote work types visible to the caller. |
| `POST` | `/Api/RemoteWorkApplications` | Submit a new remote work application. |
| `DELETE` | `/Api/RemoteWorkApplications/{id}` | Delete a remote work application (HR/Admin only). |
| `PATCH` | `/Api/RemoteWorkApplications/UpdateStatus` | Update the status of an existing application. |
| `PUT` | `/Api/RemoteWorkApplications/{id}` | Full update of an application (HR/Admin only). |
| `POST` | `/Api/RemoteWorkApplications/DataFilePreview` | Preview and validate a CSV file before import (HR/Admin only). |
| `POST` | `/Api/RemoteWorkApplications/Upload` | Bulk-import remote work applications from validated CSV data (HR/Admin only). |
| `GET` | `/Api/remotework/users/{id}/summary` | Retrieve a remote work day summary for a user for a given year. |

---

### GET /Api/RemoteWorkApplications

Returns all remote work applications that match the provided filter. HR/Admin only.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Filter start date (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | Filter end date (`YYYY-MM-DD`). |
| `applicationType` | `integer` | No | Filter by remote work type (1–4). |
| `applicationStatus` | `integer` | No | Filter by application status (1–8). |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Page size (max 100). |
| `searchValue` | `string` | No | Free-text search value. |

#### Request

```http
GET /Api/RemoteWorkApplications?fromDate=2025-01-01&toDate=2025-01-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of applications ordered by `fromDate` ascending. Empty array `[]` if no records match.

```jsonc
[
  {
    "id": 10,                                  // auto-assigned primary key
    "userId": 5,                               // ID of the employee this application belongs to
    "fromDate": "2025-01-06",                  // start date of the remote work period
    "toDate": "2025-01-06",                    // end date of the remote work period
    "type": 2,                                 // remote work type: 2 = Work From Home
    "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
    "totalNumberOfWorkingDays": 1,             // number of working days in the period
    "alternativeOfficeDate": null,             // only set for Exchange Office Day (type = 4)
    "status": 2,                               // application status: 2 = Approved
    "remoteWorkStatusDisplayName": "Approved", // human-readable label for status
    "description": null,                       // applicant note or HR/Admin comment
    "supervisorComment": null,                 // optional supervisor comment
    "created": "2025-01-02",                   // date the record was created
    "applicant": {
      "name": "John Smith",                    // full name of the employee
      "teamNames": ["Backend Team"]            // names of the teams the employee belongs to
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Users/{userId}/RemoteWorkApplications/{id}

Retrieves a single remote work application by its ID for the given user. Standard users may only access their own records.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user who owns the application. |
| `id` | `integer` | ID of the remote work application to retrieve. |

#### Request

```http
GET /Api/Users/5/RemoteWorkApplications/10
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 10,                                  // auto-assigned primary key
  "userId": 5,                               // ID of the employee this application belongs to
  "fromDate": "2025-01-06",                  // start date of the remote work period
  "toDate": "2025-01-06",                    // end date of the remote work period
  "type": 2,                                 // remote work type: 2 = Work From Home
  "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
  "totalNumberOfWorkingDays": 1,             // number of working days in the period
  "alternativeOfficeDate": null,             // only set for Exchange Office Day (type = 4)
  "status": 2,                               // application status: 2 = Approved
  "remoteWorkStatusDisplayName": "Approved", // human-readable label for status
  "description": null,                       // applicant note or HR/Admin comment
  "supervisorComment": null,                 // optional supervisor comment
  "created": "2025-01-02",                   // date the record was created
  "applicant": {
    "name": "John Smith",                    // full name of the employee
    "teamNames": ["Backend Team"]            // names of the teams the employee belongs to
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `403 Forbidden` | Authenticated user does not have permission to view this user's applications. |
| `404 Not Found` | No application with the given `id` exists. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/Users/{userId}/RemoteWorkApplications

Returns all remote work applications for a specific user, filtered by the provided query parameters. Standard users may only access their own records.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose applications are being retrieved. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Filter start date (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | Filter end date (`YYYY-MM-DD`). |
| `applicationType` | `integer` | No | Filter by remote work type (1–4). |
| `applicationStatus` | `integer` | No | Filter by application status (1–8). |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Page size (max 100). |

#### Request

```http
GET /Api/Users/5/RemoteWorkApplications?fromDate=2025-01-01&toDate=2025-12-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no records match.

```jsonc
[
  {
    "id": 10,                                  // auto-assigned primary key
    "userId": 5,                               // ID of the employee this application belongs to
    "fromDate": "2025-01-06",                  // start date of the remote work period
    "toDate": "2025-01-06",                    // end date of the remote work period
    "type": 2,                                 // remote work type: 2 = Work From Home
    "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
    "totalNumberOfWorkingDays": 1,             // number of working days in the period
    "alternativeOfficeDate": null,             // only set for Exchange Office Day (type = 4)
    "status": 1,                               // application status: 1 = Requested
    "remoteWorkStatusDisplayName": "Requested", // human-readable label for status
    "description": null,                       // applicant note or HR/Admin comment
    "supervisorComment": null,                 // optional supervisor comment
    "created": "2025-01-02",                   // date the record was created
    "applicant": {
      "name": "John Smith",                    // full name of the employee
      "teamNames": ["Backend Team"]            // names of the teams the employee belongs to
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `403 Forbidden` | Authenticated user does not have permission to view this user's applications. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/RemoteWorkApplications/AllApplicationStatus

Returns all valid application status values as a name/value list. `CancelRequestApproved` and `CancelRequestRejected` are excluded because they are internal transition states not shown to users.

#### Request

```http
GET /Api/RemoteWorkApplications/AllApplicationStatus
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Requested" },        // initial status after submission
  { "value": 2, "name": "Approved" },         // approved by HR/Admin
  { "value": 3, "name": "Rejected" },         // rejected by HR/Admin
  { "value": 4, "name": "Cancelled" },        // cancelled after approval via cancel request
  { "value": 5, "name": "CancelRequested" },  // employee requested cancellation of approved application
  { "value": 6, "name": "CancelledByUser" }   // employee directly cancelled a requested application
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/RemoteWorkApplications/Type

Returns the remote work types available to the caller. For standard users, types may be hidden when their corresponding global annual limit is set to `0` or less. HR/Admin always receive all types.

#### Request

```http
GET /Api/RemoteWorkApplications/Type
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "displayName": "Client Visit" },       // off-site work at a client location
  { "value": 2, "displayName": "Work From Home" },     // working remotely from home; annual limit applies
  { "value": 3, "displayName": "Office Outing" },      // team outing event
  { "value": 4, "displayName": "Exchange Office Day" } // swapping a remote day with an office day; annual limit applies
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /Api/RemoteWorkApplications

Submits a new remote work application. The application is created with status `Requested` regardless of any status value in the request body. An email notification is sent after successful creation.

#### Request

```http
POST /Api/RemoteWorkApplications
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 5,                          // ID of the employee making the application
  "fromDate": "2025-02-03",             // start date of the remote work period (YYYY-MM-DD)
  "toDate": "2025-02-03",               // end date of the remote work period (YYYY-MM-DD)
  "type": 2,                            // remote work type: 2 = Work From Home
  "totalNumberOfWorkingDays": 1,        // must match server-calculated working days for the range
  "alternativeOfficeDate": null,        // required for type = 4 (Exchange Office Day); null otherwise
  "description": "Feeling under the weather" // optional note from the applicant
}
```

#### Success Response — 201 Created

Returns the created application. A `Location` header points to the new resource.

```jsonc
{
  "id": 11,                                  // auto-assigned primary key
  "userId": 5,                               // ID of the employee this application belongs to
  "fromDate": "2025-02-03",                  // start date of the remote work period
  "toDate": "2025-02-03",                    // end date of the remote work period
  "type": 2,                                 // remote work type: 2 = Work From Home
  "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
  "totalNumberOfWorkingDays": 1,             // number of working days in the period
  "alternativeOfficeDate": null,             // only set for Exchange Office Day
  "status": 1,                               // always Requested (1) on creation
  "remoteWorkStatusDisplayName": "Requested", // human-readable label for status
  "description": "Feeling under the weather", // applicant note
  "supervisorComment": null,                 // optional supervisor comment
  "created": "2025-01-20",                   // date the record was created
  "applicant": {
    "name": "John Smith",                    // full name of the applicant
    "teamNames": ["Backend Team"]            // names of the teams the applicant belongs to
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `fromDate` is in the past and the caller is not HR or Admin. |
| `400 Bad Request` | `totalNumberOfWorkingDays` does not match the server-calculated value. |
| `400 Bad Request` | An overlapping `Requested` or `Approved` application already exists for this user in the date range. |
| `400 Bad Request` | `type = 4` and another application with the same `alternativeOfficeDate` is already `Requested` or `Approved` in the same year. |
| `400 Bad Request` | `type = 4` and `alternativeOfficeDate` equals `fromDate`. |
| `400 Bad Request` | `type = 4` and `alternativeOfficeDate` falls on a Saturday or Sunday. |
| `400 Bad Request` | `type = 4` and `alternativeOfficeDate` is a public holiday. |
| `400 Bad Request` | `type = 4` and `alternativeOfficeDate` is already a regular office day for the user's team. |
| `400 Bad Request` | `type = 2` or `type = 4` and the user's prorated annual limit would be exceeded. |
| `400 Bad Request` | User is not assigned to any team. |
| `400 Bad Request` | Team does not have remote work enabled and the user has no personal remote work setting. |
| `403 Forbidden` | Caller is submitting for another user and does not have HR/Admin or team permission. |
| `403 Forbidden` | User's personal remote work setting is disabled. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### DELETE /Api/RemoteWorkApplications/{id}

Hard-deletes a remote work application record. HR/Admin only.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to delete. |

#### Request

```http
DELETE /Api/RemoteWorkApplications/10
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

### PATCH /Api/RemoteWorkApplications/UpdateStatus

Updates the status of an existing remote work application. Standard users may only transition to `CancelledByUser` or `CancelRequested`; HR/Admin may apply any transition. An email notification is sent after each successful status change.

#### Request

```http
PATCH /Api/RemoteWorkApplications/UpdateStatus
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 10,       // ID of the application whose status is being changed
  "status": 5,    // target status value (see status table); standard users limited to 5 or 6
  "message": null // optional message stored to application description; only applied for HR/Admin
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 10,                                    // primary key of the updated application
  "userId": 5,                                 // ID of the employee this application belongs to
  "fromDate": "2025-02-03",                    // start date of the remote work period
  "toDate": "2025-02-03",                      // end date of the remote work period
  "type": 2,                                   // remote work type: 2 = Work From Home
  "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
  "totalNumberOfWorkingDays": 1,               // number of working days in the period
  "alternativeOfficeDate": null,               // only set for Exchange Office Day
  "status": 5,                                 // updated status: 5 = CancelRequested
  "remoteWorkStatusDisplayName": "Cancel Requested", // human-readable label for the updated status
  "description": null,                         // applicant note; overwritten if HR/Admin provides a message
  "supervisorComment": null,                   // optional supervisor comment
  "created": "2025-01-20",                     // date the record was originally created
  "applicant": {
    "name": "John Smith",                      // full name of the applicant
    "teamNames": ["Backend Team"]              // names of the teams the applicant belongs to
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The requested status transition is not valid for the current status. |
| `403 Forbidden` | Standard user attempted a status change other than `CancelledByUser` or `CancelRequested`. |
| `403 Forbidden` | Standard user attempted to change a status on an application they do not own. |
| `412 Precondition Failed` | No application with the given `id` exists. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### PUT /Api/RemoteWorkApplications/{id}

Full update of an existing remote work application. HR/Admin only. The status is preserved from the stored record. An email notification is sent after a successful update.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to update. Must match `id` in the request body. |

#### Request

```http
PUT /Api/RemoteWorkApplications/10
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 10,                          // must match the {id} path parameter
  "userId": 5,                       // ID of the employee this application belongs to
  "fromDate": "2025-02-03",          // updated start date of the remote work period
  "toDate": "2025-02-03",            // updated end date of the remote work period
  "type": 2,                         // updated remote work type
  "totalNumberOfWorkingDays": 1,     // updated total working days
  "alternativeOfficeDate": null,     // only for Exchange Office Day (type = 4)
  "description": "Updated reason"   // updated applicant note or HR/Admin comment
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 10,                                  // primary key of the updated application
  "userId": 5,                               // ID of the employee this application belongs to
  "fromDate": "2025-02-03",                  // start date of the remote work period
  "toDate": "2025-02-03",                    // end date of the remote work period
  "type": 2,                                 // remote work type: 2 = Work From Home
  "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
  "totalNumberOfWorkingDays": 1,             // number of working days in the period
  "alternativeOfficeDate": null,             // only set for Exchange Office Day
  "status": 2,                               // preserved from the stored record; not overridable here
  "remoteWorkStatusDisplayName": "Approved", // human-readable label for status
  "description": "Updated reason",           // updated note
  "supervisorComment": null,                 // optional supervisor comment
  "created": "2025-01-20",                   // date the record was originally created
  "applicant": {
    "name": "John Smith",                    // full name of the applicant
    "teamNames": ["Backend Team"]            // names of the teams the applicant belongs to
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /Api/RemoteWorkApplications/DataFilePreview

Accepts a CSV file upload, validates and parses the rows, and returns the parsed applications as a preview. No data is persisted. HR/Admin only.

#### Request

```http
POST /Api/RemoteWorkApplications/DataFilePreview
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

Form field: `dataFile` — the CSV file to preview. Only `.csv` files are accepted.

#### Success Response — 200 OK

Returns an array of parsed `RemoteWorkApplicationDto` objects for review before committing.

```jsonc
[
  {
    "id": 0,                                   // not yet persisted; ID is 0
    "userId": 5,                               // resolved user ID from the email column in the CSV
    "fromDate": "2025-03-01",                  // parsed start date from the CSV row
    "toDate": "2025-03-01",                    // parsed end date from the CSV row
    "type": 2,                                 // remote work type resolved from the display name column
    "remoteWorkTypeDisplayName": "Work From Home", // human-readable label for type
    "totalNumberOfWorkingDays": 1,             // total days from the CSV row
    "alternativeOfficeDate": null,             // alternate date if applicable
    "status": 0,                               // not set at preview stage
    "remoteWorkStatusDisplayName": null,       // not set at preview stage
    "description": null,                       // not set at preview stage
    "supervisorComment": null,                 // not set at preview stage
    "created": null,                           // not yet created
    "applicant": null                          // not yet resolved at preview stage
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

### POST /Api/RemoteWorkApplications/Upload

Persists a collection of validated remote work records that were previously previewed. All records are saved within a single transaction with status `Approved` and description `"Uploaded By System"`. HR/Admin only.

#### Request

```http
POST /Api/RemoteWorkApplications/Upload
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
[
  {
    "email": "john.smith@company.com",        // email used to resolve the target user
    "remoteWorkTypeDisplayName": "Work From Home", // display name of the remote work type
    "fromDate": "2025-03-01",                 // start date string for the application
    "toDate": "2025-03-01",                   // end date string for the application
    "totalDays": 1.0                          // total working days for this record
  }
]
```

#### Success Response — 200 OK

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No users are found in the system. |
| `400 Bad Request` | Upload transaction fails internally. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/remotework/users/{id}/summary

Returns a summary of remote work day counts for a user for a given year, broken down by type and status.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose summary is being requested. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | Calendar year to summarize. Must be between 2006 and the current year (inclusive). |

#### Request

```http
GET /Api/remotework/users/5/summary?year=2025
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "exchangeDayTotal": 12,       // annual limit for Exchange Office Days configured globally
  "exchangeDayRequested": 2,    // Exchange Office Days in Requested status this year
  "exchangeDayApproved": 4,     // Exchange Office Days in Approved status this year
  "exchangeDayRemaining": 6,    // remaining Exchange Office Days (total - requested - approved)
  "clientVisitRequested": 3,    // Client Visit working days in Requested status this year
  "clientVisitApproved": 5,     // Client Visit working days in Approved status this year
  "outingRequested": 0,         // Office Outing working days in Requested status this year
  "outingApproved": 1           // Office Outing working days in Approved status this year
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is negative. |
| `400 Bad Request` | `year` is less than 2006 or greater than the current year. |
| `400 Bad Request` | Caller does not have permission to view the target user's data. |
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                          // mirrors the HTTP status code
  "title": "Already an application has been placed between this date",    // human-readable error message
  "instance": "/Api/RemoteWorkApplications",                              // request path where the error occurred
  "detail": "..."                                                         // stack trace; only present in development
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
| Standard user creates a WFH application for themselves | `POST` with valid `userId` matching the caller, `type = 2`, correct `totalNumberOfWorkingDays`, future `fromDate` | `201 Created` with `status = 1 (Requested)` |
| Standard user creates application for another user | `POST` with `userId` different from the caller and caller has no team permission | `403 Forbidden` |
| HR creates application for any user | `POST` with any `userId`, HR caller | `201 Created` |
| Standard user submits backdated application | `POST` with `fromDate` in the past, standard user caller | `400 Bad Request` — previous days not allowed |
| HR submits backdated application | `POST` with `fromDate` in the past, HR caller | `201 Created` — HR is exempt from date restriction |
| Working days mismatch | `POST` with `totalNumberOfWorkingDays` not matching server calculation | `400 Bad Request` — invalid total working days |
| Overlapping application already exists | `POST` for a date range that has an existing `Requested` or `Approved` application for the same user | `400 Bad Request` — duplicate application |
| Annual WFH limit would be exceeded | `POST` with `type = 2`, remaining allowance less than `totalNumberOfWorkingDays` for a standard user | `400 Bad Request` — annual limit exceeds |
| HR bypasses annual limit | `POST` with `type = 2`, limit already exhausted, HR caller | `201 Created` — HR is exempt |
| Exchange Office Day with valid alternativeOfficeDate | `POST` with `type = 4`, `alternativeOfficeDate` set to a valid remote weekday | `201 Created` |
| Exchange Office Day with weekend alternativeOfficeDate | `POST` with `type = 4`, `alternativeOfficeDate` is a Saturday or Sunday | `400 Bad Request` — alternate day cannot be a weekend |
| Exchange Office Day with public holiday as alternativeOfficeDate | `POST` with `type = 4`, `alternativeOfficeDate` is a public holiday | `400 Bad Request` — alternate day cannot be a public holiday |
| Exchange Office Day where alternativeOfficeDate equals fromDate | `POST` with `type = 4`, `alternativeOfficeDate == fromDate` | `400 Bad Request` — same date not allowed |
| Exchange Office Day with alternativeOfficeDate already used this year | `POST` with `type = 4`, same `alternativeOfficeDate` used in another `Requested` or `Approved` application this year | `400 Bad Request` — alternate date already used |
| Exchange Office Day annual limit exceeded | `POST` with `type = 4`, remaining `ExchangeOfficeDayAnnualLimit` insufficient for a standard user | `400 Bad Request` — annual limit exceeds |
| User with remote work disabled (personal setting) | `POST` by a user whose personal setting has remote work disabled | `403 Forbidden` — remote work facility is disabled |
| User with team remote work disabled | `POST` by a user with no personal setting whose team has remote work disabled | `400 Bad Request` — team does not have remote work facility |
| User not assigned to any team | `POST` by a user with no team assignment | `400 Bad Request` — user is not assigned to any team |
| Get own application | `GET /Api/Users/5/RemoteWorkApplications/10`, caller is user 5 | `200 OK` with the application |
| Get another user's application as standard user | `GET /Api/Users/5/RemoteWorkApplications/10`, caller is not user 5 and has no team permission | `403 Forbidden` |
| Get application that does not exist | `GET /Api/Users/5/RemoteWorkApplications/999`, no record with ID 999 | `404 Not Found` |
| HR gets all applications | `GET /Api/RemoteWorkApplications` with valid date range, HR caller | `200 OK` with array of all matching applications |
| Standard user accesses all applications endpoint | `GET /Api/RemoteWorkApplications`, standard user caller | `403 Forbidden` |
| Employee cancels a Requested application | `PATCH UpdateStatus` with `status = 6 (CancelledByUser)`, application is `Requested`, `fromDate >= today` | `200 OK` with `status = 6` |
| Employee cancels an Approved application | `PATCH UpdateStatus` with `status = 5 (CancelRequested)`, application is `Approved`, `fromDate >= today` | `200 OK` with `status = 5` |
| Employee attempts to approve their own application | `PATCH UpdateStatus` with `status = 2 (Approved)`, standard user caller | `403 Forbidden` |
| HR approves a Requested application | `PATCH UpdateStatus` with `status = 2 (Approved)`, HR caller | `200 OK` with `status = 2` |
| HR submits CancelRequestApproved | `PATCH UpdateStatus` with `status = 7 (CancelRequestApproved)`, HR caller | `200 OK` with actual status `4 (Cancelled)` |
| HR submits CancelRequestRejected | `PATCH UpdateStatus` with `status = 8 (CancelRequestRejected)`, HR caller | `200 OK` with actual status `2 (Approved)` |
| HR provides message on status update | `PATCH UpdateStatus` with `status = 3`, `message = "Rejected due to staffing"`, HR caller | `200 OK` — application `description` updated with the message |
| Standard user updates someone else's status | `PATCH UpdateStatus` for application owned by a different user, standard user caller | `403 Forbidden` |
| Status update on non-existent application | `PATCH UpdateStatus` with an `id` that does not exist | `412 Precondition Failed` |
| Invalid status transition | `PATCH UpdateStatus` attempting `Approved -> Rejected` by a standard user | `403 Forbidden` |
| HR updates application via PUT | `PUT /Api/RemoteWorkApplications/10` with valid body, HR caller | `200 OK` with updated record; status preserved |
| URL and body ID mismatch on PUT | `PUT /Api/RemoteWorkApplications/10` with `"id": 11` in body | `400 Bad Request` — ID mismatch |
| Standard user calls PUT | `PUT /Api/RemoteWorkApplications/10`, standard user caller | `403 Forbidden` |
| DataFilePreview with valid CSV | `POST DataFilePreview` with a valid `.csv` file, HR caller | `200 OK` with array of parsed application previews |
| DataFilePreview with non-CSV file | `POST DataFilePreview` with a `.xlsx` file, HR caller | `400 Bad Request` — only CSV is allowed |
| Bulk upload succeeds | `POST Upload` with valid array of import records, HR caller | `200 OK`; all records saved as `Approved` |
| Bulk upload when no users exist | `POST Upload`, no users in the system | `400 Bad Request` — internal server error |
| Summary for valid user and year | `GET /Api/remotework/users/5/summary?year=2025` | `200 OK` with counts per type and status |
| Summary with invalid year | `GET /Api/remotework/users/5/summary?year=1999` | `400 Bad Request` — invalid year |
| Summary with negative user ID | `GET /Api/remotework/users/-1/summary?year=2025` | `400 Bad Request` — invalid user id |
| Summary without permission | `GET /Api/remotework/users/5/summary?year=2025`, caller does not have permission | `400 Bad Request` — permission denied |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| WFH type hidden for standard user when limit is 0 | `GET /Api/RemoteWorkApplications/Type`, global `AdditionalWorkFromHomeAnnualLimit = 0`, standard user | Response omits `Work From Home` |
| All types visible for HR regardless of limits | `GET /Api/RemoteWorkApplications/Type`, any global limit, HR caller | All four types returned |
