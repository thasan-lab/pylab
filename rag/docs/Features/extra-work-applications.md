# Extra Work Applications API

## Feature Overview

Manages extra working hour (EWH) applications — records of time worked beyond normal office hours. Employees submit applications for a specific date; HR/Admin can review, approve, reject, and update them. Two bulk-import endpoints allow HR/Admin to upload a CSV file and commit the parsed records in a single transaction. Three enumeration endpoints expose the valid values for status, adjustment type, and billable-to fields.

**Base path:** `/Api/ExtraWorkApplications` (most endpoints), `/Api/Users/{userId}/ExtraWorkApplications`, `/Api/ExtraWork/Users/{userId}/Summary`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** StandardUser (all authenticated users)

> Per-endpoint role differences: `PUT /Api/ExtraWorkApplications/{id}`, `PATCH /Api/ExtraWorkApplications/Status`, `DELETE /Api/ExtraWorkApplications/{id}`, `POST /Api/ExtraWorkApplications/DataFilePreview`, and `POST /Api/ExtraWorkApplications/Upload` are restricted to **HR or Admin** only.

---

## Data Model

### ExtraWorkApplicationInsertionDto (request — create)

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | Yes | ID of the applicant. Non-HR/Admin callers have this field overwritten with their own ID. |
| `fromDate` | `string (date)` | Yes | Date of the extra work (`YYYY-MM-DD`). The service always sets `toDate` equal to `fromDate` on creation. |
| `toDate` | `string (date)` | Yes | Sent in the request but overwritten by the service to equal `fromDate`. |
| `description` | `string` | No | Free-text description of the extra work performed. |
| `supervisorComment` | `string` | No | Ignored on creation; overwritten during status update. |
| `totalHours` | `decimal` | Yes | Number of extra hours worked. Must be greater than zero. |
| `adjustmentType` | `integer` | Yes | Compensation type. `1` = Payment, `2` = Casual Leave. |
| `status` | `integer` | Yes | Sent in the request but always overwritten to `Requested (1)` by the service. |
| `notBillableToCustomer` | `boolean` | No | `true` = extra hours are not billed to the customer. Affects email notification recipients. |
| `extraWorkTeamId` | `integer` | No | ID of the team the extra work was performed for. |

### ExtraWorkApplicationUpdateDto (request — update)

Inherits all fields from `ExtraWorkApplicationInsertionDto` and adds:

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | Primary key. Must match the `{id}` path parameter. |
| `paid` | `boolean` | Yes | Whether extra hours have been paid out. Forced to `false` when `adjustmentType` is `WithoutPayment (2)`. |

### ExtraWorkStatusChangeDto (request — status update)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | Primary key of the application to update. |
| `status` | `integer` | Yes | New status. Valid values: `1` = Requested, `2` = Approved, `3` = Rejected, `4` = Cancelled. |
| `supervisorComment` | `string` | No | Optional comment from the approver/rejector. |

### ExtraWorkApplicationDetailDto (response)

Inherits all fields from `ExtraWorkApplicationUpdateDto` and adds:

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | Auto-assigned primary key. |
| `adjustmentTypeDisplayName` | `string` | Human-readable label derived from `adjustmentType` (e.g. `"Payment"`, `"Casual Leave"`). |
| `extraWorkStatusDisplayName` | `string` | Human-readable label derived from `status` (e.g. `"Requested"`, `"Approved"`). |
| `applicant` | `object` | Nested applicant summary — `name` (string) and `teamNames` (array of strings). |
| `extraWorkTeam` | `object` | Nested team details including client and key account manager information. `null` if no team is assigned. |
| `created` | `string (datetime)` | UTC timestamp when the record was created. |
| `lastModified` | `string (datetime)` | UTC timestamp of the last update. `null` if never updated. |

### ExtraWorkDataImportDto (bulk import)

| Field | Type | Required | Description |
|---|---|---|---|
| `email` | `string` | Yes | Email of the applicant — used to match an existing user. |
| `extraWorkingDayType` | `string` | Yes | Display name of the adjustment type (e.g. `"Payment"`, `"Casual Leave"`). |
| `fromDate` | `string` | Yes | Start date of the extra work period (parseable date string). |
| `toDate` | `string` | Yes | End date of the extra work period (parseable date string). |
| `totalHours` | `decimal` | Yes | Number of extra hours worked. Must be greater than zero. |
| `isInvalid` | `boolean` | — | Populated by validation; `true` if the row failed validation. |
| `errorList` | `array of string` | — | Validation error messages for this row. |
| `comments` | `string` | — | Additional comments attached during validation. |

### ExtraWorkSummaryResponseDto (response)

| Field | Type | Description |
|---|---|---|
| `totalHoursInRequestedState` | `decimal` | Sum of `totalHours` across all `Requested` applications for the user in the given year. |
| `totalHoursInApprovedState` | `decimal` | Sum of `totalHours` across all `Approved` applications for the user in the given year. |

### ExtraWorkingHourFilter (query parameters)

Inherits `ApplicationFilter` (which inherits `PaginationParameter`) and adds:

| Field | Type | Description |
|---|---|---|
| `fromDate` | `string (date)` | Required. Lower bound of the date range to query. |
| `toDate` | `string (date)` | Required. Upper bound of the date range to query. |
| `applicationStatus` | `integer` | Optional. Filter by status value (1–4). |
| `applicationType` | `integer` | Optional. Filter by adjustment type (1 = Payment, 2 = Casual Leave). |
| `notBillableToCustomer` | `boolean` | Optional. Filter by billability flag. |
| `extraWorkTeamId` | `integer` | Optional. Filter by team ID. |
| `pageNumber` | `integer` | Optional. 1-based page number for pagination. |
| `pageSize` | `integer` | Optional. Records per page; capped at 100. |
| `searchValue` | `string` | Optional. Free-text search value. |

---

## Business Rules

| Rule | Details |
|---|---|
| `toDate` is always equal to `fromDate` on creation | The service ignores the `toDate` value submitted in the request body and overwrites it with `fromDate` before persisting. Each application covers exactly one day. |
| Status is always `Requested` on creation | The `status` field in the request is ignored; the service always sets the initial status to `Requested (1)`. |
| Non-HR/Admin users can only create for themselves | If `userId` is `0` or the caller is not HR/Admin, the service replaces `userId` with the caller's own ID extracted from the JWT token. |
| Non-HR/Admin date restriction | Standard users may only apply for dates within the current calendar month and no later than today. HR/Admin users can submit applications for any date. |
| `totalHours` must be greater than zero | A `BadRequestException (400)` is thrown if `totalHours` is `0` or negative on both create and update. |
| No duplicate applications | A user may not have two applications that overlap the same date range. Attempting to create a duplicate raises a `BadRequestException (400)` with a message identifying the conflicting applicant and dates. |
| Only `Requested` or `Approved` applications can be updated | `PUT` raises a `BadRequestException (400)` if the application's current status is `Rejected` or `Cancelled`. |
| `WithoutPayment` type forces `paid = false` | When `adjustmentType` is `2` (Casual Leave / WithoutPayment), the `paid` flag is always set to `false` regardless of the request value. |
| Status can only transition from `Requested` | `PATCH /Status` only accepts applications whose current status is `Requested`. Any other current status raises a `BadRequestException (400)`. |
| URL ID and body ID must match on `PUT` | If the `{id}` path parameter does not equal the `id` field in the request body, a `400 Bad Request` is returned immediately. |
| CSV upload only | The `DataFilePreview` endpoint only accepts files with a `.csv` extension. Any other file type returns `400 Bad Request`. |
| Bulk upload sets status to `Approved` | Applications created via the `Upload` endpoint bypass the normal workflow and are persisted with `Status = Approved` and `SupervisorComment = "Approved automatically"`. |
| Bulk upload matches users by email | The upload resolves each CSV row to an existing user by exact email match. A row whose email does not match any user will throw an exception. |
| Summary permission check | `GET /ExtraWork/Users/{userId}/Summary` verifies the caller has permission to see the target user's data: the user's own data is always accessible; HR/Admin can access anyone; Team Managers can access their own team members. |
| Email notification on create and status change | An email is dispatched after successful creation and after a status transition. If `notBillableToCustomer` is `true`, the `Client` recipient is removed from the notification list. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/Api/ExtraWorkApplications` | Submit a new extra work application. |
| `PUT` | `/Api/ExtraWorkApplications/{id}` | Update an existing extra work application (HR/Admin only). |
| `PATCH` | `/Api/ExtraWorkApplications/Status` | Update the status of an application (HR/Admin only). |
| `GET` | `/Api/Users/{userId}/ExtraWorkApplications` | Get all applications for a specific user. |
| `GET` | `/Api/ExtraWorkApplications` | Get all applications (HR/Admin sees all; Standard User sees own). |
| `GET` | `/Api/ExtraWorkApplications/{id}` | Get a single application by ID. |
| `DELETE` | `/Api/ExtraWorkApplications/{id}` | Delete an application (HR/Admin only). |
| `POST` | `/Api/ExtraWorkApplications/DataFilePreview` | Parse and validate a CSV file without persisting (HR/Admin only). |
| `POST` | `/Api/ExtraWorkApplications/Upload` | Bulk-import pre-validated records (HR/Admin only). |
| `GET` | `/Api/ExtraWorkApplications/AllStatus` | Return all valid application status enum values. |
| `GET` | `/Api/ExtraWorkApplications/AllTypes` | Return all valid adjustment type enum values. |
| `GET` | `/Api/ExtraWorkApplications/BillableTo` | Return all valid billable-to enum values. |
| `GET` | `/Api/ExtraWork/Users/{userId}/Summary` | Return total hours in Requested and Approved states for a user in a given year. |

---

### POST /Api/ExtraWorkApplications

Submits a new extra work application. If the caller is not HR/Admin, `userId` is always overwritten with the caller's own ID. `toDate` is always overwritten to equal `fromDate`. The initial status is always set to `Requested`.

#### Request

```http
POST /Api/ExtraWorkApplications
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 15,              // applicant's user ID; overwritten with caller's ID for Standard Users
  "fromDate": "2026-06-05",  // date the extra work was performed (YYYY-MM-DD)
  "toDate": "2026-06-05",    // accepted but always overwritten to equal fromDate
  "description": "Sprint delivery support", // free-text reason for the extra hours
  "totalHours": 3.5,         // number of extra hours worked; must be greater than zero
  "adjustmentType": 1,       // compensation type: 1 = Payment, 2 = Casual Leave
  "status": 1,               // accepted but always overwritten to Requested (1) by the service
  "notBillableToCustomer": false, // false = billed to customer; true = not billed to customer
  "extraWorkTeamId": 4       // ID of the team the work was done for; null if not team-specific
}
```

#### Success Response — 201 Created

A `Location` header points to the new resource (`/Api/ExtraWorkApplications/{id}`).

```jsonc
{
  "id": 101,                              // auto-assigned primary key
  "userId": 15,                           // ID of the applicant
  "fromDate": "2026-06-05T00:00:00",     // date the extra work was performed
  "toDate": "2026-06-05T00:00:00",       // always equal to fromDate
  "description": "Sprint delivery support", // applicant-provided description
  "supervisorComment": null,              // null on creation; set during status update
  "totalHours": 3.5,                      // extra hours worked
  "adjustmentType": 1,                    // 1 = Payment, 2 = Casual Leave
  "adjustmentTypeDisplayName": "Payment", // human-readable label for adjustmentType
  "status": 1,                            // always 1 (Requested) on creation
  "extraWorkStatusDisplayName": "Requested", // human-readable label for status
  "paid": false,                          // whether hours have been paid out
  "notBillableToCustomer": false,         // false = billed to customer
  "extraWorkTeamId": 4,                   // ID of the associated team
  "created": "2026-06-10T08:00:00Z",     // UTC timestamp of record creation
  "lastModified": null,                   // null because the record has not been updated
  "applicant": {
    "name": "John Doe",                   // display name of the applicant
    "teamNames": ["Team Alpha"]           // current active team memberships of the applicant
  },
  "extraWorkTeam": {
    "id": 4,                              // team ID
    "name": "Team Alpha"                  // team name; full structure includes client details
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `totalHours` is zero or negative. |
| `400 Bad Request` | A non-HR/Admin user submits a date outside the current calendar month or in the future. |
| `400 Bad Request` | An application for the same user and date range already exists. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### PUT /Api/ExtraWorkApplications/{id}

Updates an existing extra work application. Restricted to HR/Admin. The application must currently be in `Requested` or `Approved` status; `Rejected` or `Cancelled` applications cannot be updated. If `adjustmentType` is `WithoutPayment (2)`, the `paid` flag is forced to `false`.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to update. Must match `id` in the request body. |

#### Request

```http
PUT /Api/ExtraWorkApplications/101
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 101,                 // must match the {id} path parameter
  "userId": 15,              // applicant's user ID
  "fromDate": "2026-06-05",  // date of the extra work (YYYY-MM-DD)
  "toDate": "2026-06-05",    // must equal fromDate
  "description": "Sprint delivery support — updated", // updated description
  "totalHours": 4.0,         // updated hours; must be greater than zero
  "adjustmentType": 1,       // 1 = Payment, 2 = Casual Leave
  "status": 1,               // preserved from the existing record; value sent is ignored
  "paid": true,              // forced to false when adjustmentType is 2 (Casual Leave)
  "notBillableToCustomer": false, // billability flag
  "extraWorkTeamId": 4       // team the work was done for
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                              // primary key of the updated record
  "userId": 15,                           // applicant's user ID
  "fromDate": "2026-06-05T00:00:00",     // date of the extra work
  "toDate": "2026-06-05T00:00:00",       // always equal to fromDate
  "description": "Sprint delivery support — updated", // updated description
  "supervisorComment": null,              // unchanged supervisor comment
  "totalHours": 4.0,                      // updated total hours
  "adjustmentType": 1,                    // compensation type
  "adjustmentTypeDisplayName": "Payment", // human-readable label
  "status": 1,                            // status preserved from before the update
  "extraWorkStatusDisplayName": "Requested", // human-readable status label
  "paid": true,                           // false if adjustmentType is 2
  "notBillableToCustomer": false,         // billability flag
  "extraWorkTeamId": 4,                   // team ID
  "created": "2026-06-10T08:00:00Z",     // original creation timestamp; unchanged
  "lastModified": "2026-06-10T09:00:00Z", // UTC timestamp of this update
  "applicant": {
    "name": "John Doe",                   // applicant display name
    "teamNames": ["Team Alpha"]           // current active team memberships
  },
  "extraWorkTeam": {
    "id": 4,                              // team ID
    "name": "Team Alpha"                  // team name
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `totalHours` is zero or negative. |
| `400 Bad Request` | The application is in `Rejected` or `Cancelled` status and cannot be updated. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |
| `412 Precondition Failed` | No application exists with the given `id`. |

---

### PATCH /Api/ExtraWorkApplications/Status

Updates the status of an existing application. Restricted to HR/Admin. Only applications currently in `Requested` status can be transitioned; all other current statuses cause a `400` error. Sends an email notification after a successful transition.

#### Request

```http
PATCH /Api/ExtraWorkApplications/Status
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 101,                          // primary key of the application to update
  "status": 2,                        // new status: 1=Requested, 2=Approved, 3=Rejected, 4=Cancelled
  "supervisorComment": "Approved."    // optional comment from the approver; stored on the record
}
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The application's current status is not `Requested`; status transition is not allowed. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |
| `412 Precondition Failed` | No application exists with the given `id`. |

---

### GET /Api/Users/{userId}/ExtraWorkApplications

Returns all extra work applications for a specific user filtered by date range and optional criteria. If `userId` is `0` or the caller does not have permission to view the target user's data, the endpoint silently falls back to returning the caller's own applications.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose applications to retrieve. `0` defaults to the caller's own ID. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Lower bound of the date range. |
| `toDate` | `string (date)` | Yes | Upper bound of the date range. |
| `applicationStatus` | `integer` | No | Filter by status (1–4). |
| `applicationType` | `integer` | No | Filter by adjustment type (1 or 2). |
| `notBillableToCustomer` | `boolean` | No | Filter by billability flag. |
| `extraWorkTeamId` | `integer` | No | Filter by team ID. |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Records per page; capped at 100. |
| `searchValue` | `string` | No | Free-text search value. |

#### Request

```http
GET /Api/Users/15/ExtraWorkApplications?fromDate=2026-06-01&toDate=2026-06-30
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array ordered by `fromDate` ascending. Empty array `[]` if no records match.

```jsonc
[
  {
    "id": 101,                              // primary key
    "userId": 15,                           // applicant's user ID
    "fromDate": "2026-06-05T00:00:00",     // date of the extra work
    "toDate": "2026-06-05T00:00:00",       // always equal to fromDate
    "description": "Sprint delivery support", // applicant description
    "supervisorComment": null,              // supervisor comment; null if not yet reviewed
    "totalHours": 3.5,                      // extra hours worked
    "adjustmentType": 1,                    // 1 = Payment, 2 = Casual Leave
    "adjustmentTypeDisplayName": "Payment", // human-readable label for adjustmentType
    "status": 1,                            // current status value
    "extraWorkStatusDisplayName": "Requested", // human-readable status label
    "paid": false,                          // whether hours have been paid out
    "notBillableToCustomer": false,         // false = billed to customer
    "extraWorkTeamId": 4,                   // team the work was done for
    "created": "2026-06-10T08:00:00Z",     // UTC creation timestamp
    "lastModified": null,                   // null if never updated
    "applicant": {
      "name": "John Doe",                   // applicant display name
      "teamNames": ["Team Alpha"]           // current active team memberships
    },
    "extraWorkTeam": {
      "id": 4,                              // team ID
      "name": "Team Alpha"                  // team name
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/ExtraWorkApplications

Returns extra work applications filtered by date range. HR/Admin receive all users' applications; Standard Users receive only their own.

#### Query Parameters

Same as `GET /Api/Users/{userId}/ExtraWorkApplications` (without the path parameter).

#### Request

```http
GET /Api/ExtraWorkApplications?fromDate=2026-06-01&toDate=2026-06-30
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Same array structure as `GET /Api/Users/{userId}/ExtraWorkApplications`.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/ExtraWorkApplications/{id}

Retrieves a single extra work application by ID, including team and client details.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the application to retrieve. |

#### Request

```http
GET /Api/ExtraWorkApplications/101
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                              // primary key
  "userId": 15,                           // applicant's user ID
  "fromDate": "2026-06-05T00:00:00",     // date of the extra work
  "toDate": "2026-06-05T00:00:00",       // always equal to fromDate
  "description": "Sprint delivery support", // applicant description
  "supervisorComment": null,              // null if not yet reviewed
  "totalHours": 3.5,                      // extra hours worked
  "adjustmentType": 1,                    // 1 = Payment, 2 = Casual Leave
  "adjustmentTypeDisplayName": "Payment", // human-readable label for adjustmentType
  "status": 1,                            // current status value
  "extraWorkStatusDisplayName": "Requested", // human-readable status label
  "paid": false,                          // whether hours have been paid out
  "notBillableToCustomer": false,         // billability flag
  "extraWorkTeamId": 4,                   // ID of the associated team
  "created": "2026-06-10T08:00:00Z",     // UTC creation timestamp
  "lastModified": null,                   // null if never updated
  "applicant": {
    "name": "John Doe",                   // applicant display name
    "teamNames": ["Team Alpha"]           // current active team memberships
  },
  "extraWorkTeam": {
    "id": 4,                              // team ID
    "name": "Team Alpha",                 // team name
    "clientId": 7,                        // optional client ID the team is assigned to
    "client": {
      "id": 7,                            // client primary key
      "name": "Acme Corp",               // client name
      "keyAccountManagerId": 3,          // optional ID of the key account manager
      "keyAccountManager": {             // resolved user object for the key account manager
        "id": 3,
        "name": "Jane Smith"
      },
      "engineeringManagerId": 5,         // optional ID of the engineering manager
      "engineeringManager": {            // resolved user object for the engineering manager
        "id": 5,
        "name": "Bob Jones"
      }
    }
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### DELETE /Api/ExtraWorkApplications/{id}

Deletes an extra work application. Restricted to HR/Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the application to delete. |

#### Request

```http
DELETE /Api/ExtraWorkApplications/101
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

### POST /Api/ExtraWorkApplications/DataFilePreview

Parses and validates a CSV file, returning the parsed rows without persisting anything. Used to preview import data before committing. Restricted to HR/Admin. The file must have a `.csv` extension; the columns must be ordered: `email`, `extraWorkingDayType`, `fromDate`, `toDate`, `totalHours`.

#### Request

```http
POST /Api/ExtraWorkApplications/DataFilePreview
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

The request body is `multipart/form-data` with a single file field named `dataFile`.

#### Success Response — 200 OK

```jsonc
[
  {
    "email": "john.doe@example.com",       // applicant's email address from the CSV row
    "extraWorkingDayType": "Payment",       // adjustment type display name from the CSV row
    "fromDate": "2026-06-05",              // start date string from the CSV row
    "toDate": "2026-06-05",               // end date string from the CSV row
    "totalHours": 3.5,                     // extra hours from the CSV row
    "isInvalid": false,                    // true if this row failed validation
    "errorList": [],                       // list of validation error messages for this row
    "comments": null                       // additional comments attached during validation
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The uploaded file does not have a `.csv` extension. |
| `400 Bad Request` | The CSV could not be parsed or contains rows with `totalHours = 0`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /Api/ExtraWorkApplications/Upload

Bulk-imports a list of pre-validated extra work records. Each record is resolved to a user by email and persisted with `Status = Approved` and `SupervisorComment = "Approved automatically"`. All records are inserted in a single transaction. Restricted to HR/Admin.

#### Request

```http
POST /Api/ExtraWorkApplications/Upload
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
[
  {
    "email": "john.doe@example.com",       // applicant's email — must match an existing user exactly
    "extraWorkingDayType": "Payment",       // display name of the adjustment type
    "fromDate": "2026-06-05",              // start date of the extra work period
    "toDate": "2026-06-05",               // end date of the extra work period
    "totalHours": 3.5,                     // extra hours worked; must be greater than zero
    "isInvalid": false,                    // should be false for records being uploaded
    "errorList": [],                       // should be empty for valid records
    "comments": null                       // optional comments
  }
]
```

#### Success Response — 200 OK

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Any row's email does not match an existing user. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/ExtraWorkApplications/AllStatus

Returns all valid application status values for use in dropdowns.

#### Request

```http
GET /Api/ExtraWorkApplications/AllStatus
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Requested" },  // application has been submitted and awaits review
  { "value": 2, "name": "Approved" },   // application has been approved
  { "value": 3, "name": "Rejected" },   // application has been rejected
  { "value": 4, "name": "Cancelled" }   // application has been cancelled
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/ExtraWorkApplications/AllTypes

Returns all valid adjustment type values for use in dropdowns.

#### Request

```http
GET /Api/ExtraWorkApplications/AllTypes
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Payment" },       // extra hours compensated with payment
  { "value": 2, "name": "Casual Leave" }   // extra hours compensated with casual leave days
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/ExtraWorkApplications/BillableTo

Returns all valid billable-to values for use in dropdowns.

#### Request

```http
GET /Api/ExtraWorkApplications/BillableTo
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 0, "name": "Customer" }, // extra work hours are billed to the customer
  { "value": 1, "name": "Cefalo" }    // extra work hours are borne by Cefalo
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/ExtraWork/Users/{userId}/Summary

Returns the total hours in `Requested` and `Approved` states for a specific user within a given year. The caller must have permission to view the target user's data (own ID, HR/Admin, or Team Manager over the user). Passing `userId = 0` raises a `400 Bad Request`.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose summary to retrieve. Must be greater than zero. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | The calendar year to summarize (e.g. `2026`). Must be between 1 and the current year inclusive. |

#### Request

```http
GET /Api/ExtraWork/Users/15/Summary?year=2026
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "totalHoursInRequestedState": 7.5,  // sum of totalHours across all Requested applications for the user in the year
  "totalHoursInApprovedState": 24.0   // sum of totalHours across all Approved applications for the user in the year
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `userId` is less than zero (controller guard). |
| `400 Bad Request` | `year` is negative or greater than the current year (controller guard). |
| `400 Bad Request` | `userId` is `0` (service guard). |
| `403 Forbidden` | The caller does not have permission to view the target user's summary. |
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                          // mirrors the HTTP status code
  "title": "Total extra work hour should be greater than zero.",          // human-readable error message
  "instance": "/Api/ExtraWorkApplications",                              // request path where the error occurred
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
| Standard user creates for their own ID | `POST` with `userId` matching JWT, valid date within current month, `totalHours > 0` | `201 Created` with `status = 1 (Requested)` |
| Standard user attempts to set another user's ID | `POST` with `userId` of a different user, non-HR/Admin token | `201 Created` but `userId` is silently overwritten to the caller's own ID |
| HR creates application for another user | `POST` with `userId` of another user, HR token, any valid date | `201 Created` with the specified `userId` |
| Standard user submits for a date in a prior month | `POST` with `fromDate` in the previous calendar month | `400 Bad Request` — date outside current month |
| Standard user submits for a future date | `POST` with `fromDate` tomorrow | `400 Bad Request` — date is in the future |
| HR submits for a date in a prior month | `POST` with `fromDate` in a prior month, HR token | `201 Created` — HR is exempt from the date restriction |
| `totalHours` is zero | `POST` or `PUT` with `totalHours = 0` | `400 Bad Request` — hours must be greater than zero |
| `totalHours` is negative | `POST` or `PUT` with `totalHours = -1.5` | `400 Bad Request` — hours must be greater than zero |
| Duplicate application for same user and date | `POST` where the same user already has an application covering `fromDate` | `400 Bad Request` — duplicate application message with conflicting date and applicant name |
| Update a Requested application | `PUT` on an application with `status = Requested`, HR token | `200 OK` with updated record |
| Update an Approved application | `PUT` on an application with `status = Approved`, HR token | `200 OK` with updated record |
| Update a Rejected application | `PUT` on an application with `status = Rejected`, HR token | `400 Bad Request` — application cannot be updated |
| Update a Cancelled application | `PUT` on an application with `status = Cancelled`, HR token | `400 Bad Request` — application cannot be updated |
| URL ID and body ID mismatch | `PUT /Api/ExtraWorkApplications/101` with `"id": 99` in body | `400 Bad Request` — ID mismatch |
| `WithoutPayment` type with `paid = true` | `PUT` with `adjustmentType = 2` and `paid = true` | `200 OK` but `paid` is forced to `false` in the persisted record |
| Approve a Requested application | `PATCH /Status` with `status = 2`, application is `Requested` | `204 No Content` — status updated; email sent |
| Reject a Requested application | `PATCH /Status` with `status = 3`, application is `Requested` | `204 No Content` — status updated |
| Attempt status change on Approved application | `PATCH /Status` with `status = 3`, application is `Approved` | `400 Bad Request` — can only transition from Requested |
| Get by user ID with permission | `GET /Api/Users/15/ExtraWorkApplications`, caller is user 15 or HR/Admin | `200 OK` with the user's applications |
| Get by user ID without permission | `GET /Api/Users/15/ExtraWorkApplications`, caller is a different Standard User | `200 OK` but returns the caller's own applications (silent fallback) |
| Get by user ID = 0 | `GET /Api/Users/0/ExtraWorkApplications` | `200 OK` with the caller's own applications |
| Get all as HR | `GET /Api/ExtraWorkApplications` with HR token | `200 OK` with all users' applications |
| Get all as Standard User | `GET /Api/ExtraWorkApplications` with Standard User token | `200 OK` with only the caller's own applications |
| Get single by existing ID | `GET /Api/ExtraWorkApplications/101`, record exists | `200 OK` with the application detail including resolved team/client/manager info |
| Get single by non-existent ID | `GET /Api/ExtraWorkApplications/99999`, no such record | `404 Not Found` |
| Delete existing application as HR | `DELETE /Api/ExtraWorkApplications/101`, HR token | `204 No Content` |
| Delete as Standard User | `DELETE /Api/ExtraWorkApplications/101`, Standard User token | `403 Forbidden` |
| CSV preview — valid file | `POST /DataFilePreview` with valid `.csv` file, HR token | `200 OK` with parsed rows |
| CSV preview — non-CSV file | `POST /DataFilePreview` with a `.xlsx` file, HR token | `400 Bad Request` — only CSV allowed |
| CSV preview — file with zero-hour row | `POST /DataFilePreview` with CSV containing a row where `totalHours = 0` | `400 Bad Request` — invalid extra work data |
| Bulk upload — all emails match | `POST /Upload` with records whose emails all match existing users | `200 OK` — all records saved as `Approved` |
| Bulk upload — unknown email | `POST /Upload` with a record whose email has no matching user | `500` — unhandled exception (no user found) |
| Summary — own data | `GET /ExtraWork/Users/15/Summary?year=2026`, caller is user 15 | `200 OK` with hour totals for that user in 2026 |
| Summary — HR accesses another user | `GET /ExtraWork/Users/15/Summary?year=2026`, HR token | `200 OK` with the target user's totals |
| Summary — Standard User accesses another user | `GET /ExtraWork/Users/15/Summary?year=2026`, caller is user 20 | `403 Forbidden` |
| Summary — userId = 0 | `GET /ExtraWork/Users/0/Summary?year=2026` | `400 Bad Request` — invalid user information |
| Summary — negative userId | `GET /ExtraWork/Users/-1/Summary?year=2026` | `400 Bad Request` — controller guard rejects negative ID |
| Summary — future year | `GET /ExtraWork/Users/15/Summary?year=2099` | `400 Bad Request` — year exceeds current year |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Standard User accesses HR-only endpoint | `DELETE`, `PUT`, `PATCH /Status`, `DataFilePreview`, or `Upload` with Standard User token | `403 Forbidden` |
