# NOC Applications API

## Feature Overview

Manages No-Objection Certificate (NOC) applications on behalf of employees. An employee submits an application providing their name, passport number, and destination country for a specified date range. HR and Admin users can review, approve, reject, and download PDF reports of applications. Standard users can only submit and manage their own applications.

**Base path:** `/Api/NocApplications`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR | StandardUser (role-dependent behaviour described per endpoint)

---

## Data Model

### NocApplicationDto (response)

Inherits all fields from `NocApplicationUpsertDto` and adds the nested `applicant`, `user`, and the computed `nocStatusDisplayName`.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `userId` | `integer` | Yes | ID of the user the application belongs to. |
| `fromDate` | `string (date)` | Yes | Start date of the NOC period (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | End date of the NOC period (`YYYY-MM-DD`). |
| `description` | `string` | No | Optional free-text description or reason. |
| `supervisorComment` | `string` | No | Comment left by the supervisor/HR during review. |
| `name` | `string` | Yes | Full name of the applicant as it appears on travel documents (max 200 chars). |
| `passportNumber` | `string` | Yes | Applicant's passport number (max 50 chars). |
| `country` | `string` | Yes | Destination country (max 200 chars). |
| `status` | `integer` | Yes | Current status of the application. Integer value of `NocStatus` enum (see status table below). |
| `nocStatusDisplayName` | `string` | — | Human-readable label for `status` (e.g. `"Approved"`). Computed; read-only. |
| `created` | `string (date)` | — | Date when the application was created. Read-only. |
| `applicant` | `object` | — | Summary of the applicant — `name` (string) and `teamNames` (array of strings). Read-only. |
| `user` | `object` | — | Full user detail object including profile and team membership. Read-only. |

### NocApplicationUpsertDto (request body for POST and PUT)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Required on `PUT` only; must match the `{id}` path parameter. |
| `userId` | `integer` | Yes | ID of the user the application is for. Overridden with the caller's own ID unless the caller is HR or Admin. |
| `fromDate` | `string (date)` | Yes | Start date of the NOC period (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | End date of the NOC period (`YYYY-MM-DD`). |
| `description` | `string` | No | Optional description or reason. |
| `supervisorComment` | `string` | No | Supervisor comment (usually set via the status-change endpoint). |
| `name` | `string` | Yes | Full name as on travel documents (max 200 chars). |
| `passportNumber` | `string` | Yes | Passport number (max 50 chars). |
| `country` | `string` | Yes | Destination country (max 200 chars). |
| `status` | `integer` | Yes | Integer value of `NocStatus` enum. |

### NocStatusChangeDto (request body for PATCH /Status)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes | ID of the NOC application to update. |
| `status` | `integer` | Yes | Target status (integer value of `NocStatus` enum). |
| `supervisorComment` | `string` | No | Comment written by HR/Admin during the status transition. Ignored for standard users. |

### NocStatus Enum

| Integer Value | Name | Display Name |
|---|---|---|
| `1` | `Drafted` | Drafted |
| `2` | `Requested` | Requested |
| `3` | `Approved` | Approved |
| `4` | `Rejected` | Rejected |
| `5` | `Cancelled` | Cancelled |
| `6` | `CancelRequested` | Cancel Requested |
| `7` | `CancelledByUser` | Cancelled By User |
| `8` | `CancelRequestApproved` | Cancel Request Approved |
| `9` | `CancelRequestRejected` | Cancel Request Rejected |

> `GET /Api/NocApplications/AllStatus` returns all values except `CancelRequestApproved` and `CancelRequestRejected` (those are internal transition aliases).

---

## Business Rules

| Rule | Details |
|---|---|
| Non-HR/Admin users cannot set `userId` | If the caller is not HR or Admin, `userId` in the request body is always overwritten with the caller's own ID, regardless of the submitted value. |
| URL and body ID must match on update | `PUT` returns `400 Bad Request` if the `{id}` path parameter differs from the `id` field in the request body. |
| Only editable statuses allow updates | `PUT` only succeeds when the application's current status is `Drafted`, `Requested`, or `Approved`. Any other status causes `400 Bad Request`. |
| Status transition to `Requested` triggers an email | When a `PUT` changes status from `Drafted` to `Requested`, an email notification is sent to relevant parties. |
| Application creation always triggers an email | After a `POST` creates a new application, an email notification is sent. |
| Non-HR/Admin users may only self-cancel | On `PATCH /Status`, a standard user may only set the status to `CancelledByUser` or `CancelRequested`. Any other status attempt by a non-HR/Admin user throws `403 Forbidden`. |
| A standard user can only change the status of their own application | On `PATCH /Status`, if the caller is not HR or Admin and the application does not belong to them, `403 Forbidden` is returned. |
| `CancelRequestApproved` resolves to `Cancelled` | When HR/Admin sets status to `CancelRequestApproved`, the stored status is actually written as `Cancelled`. |
| `CancelRequestRejected` resolves to `Approved` | When HR/Admin sets status to `CancelRequestRejected`, the stored status is actually written back to `Approved`. |
| `supervisorComment` is only persisted by HR/Admin | On `PATCH /Status`, `supervisorComment` is ignored unless the caller is HR or Admin. |
| `GET /Api/Users/{userId}/NocApplications` enforces ownership | If the caller is not HR or Admin and does not have permission over the requested `userId`, the results are scoped to the caller's own applications. |
| HR/Admin list excludes `Drafted` applications | When HR or Admin calls `GET /Api/NocApplications`, applications in `Drafted` status are excluded from the results. |
| Missing application on status change returns 412 | `PATCH /Status` throws `NotFoundPreConditionFailedException` (412) when the application ID does not exist. |
| Missing application on `PUT` returns 412 | `PUT` throws `NotFoundPreConditionFailedException` (412) when the application ID does not exist. |
| Date filter is mandatory for list endpoints | `ApplicationFilter` requires `FromDate` and `ToDate`; results are bounded by `Created` date falling within this range. |
| Status filter is optional on list endpoints | `ApplicationStatus` in the filter is optional; when omitted, all statuses matching other criteria are returned. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/Api/NocApplications` | Create a new NOC application. |
| `GET` | `/Api/NocApplications/{id}` | Retrieve a single NOC application by ID. |
| `PUT` | `/Api/NocApplications/{id}` | Update an existing NOC application. |
| `PATCH` | `/Api/NocApplications/Status` | Update only the status (and optional supervisor comment) of a NOC application. |
| `GET` | `/Api/Users/{userId}/NocApplications` | Get all NOC applications for a specific user. |
| `GET` | `/Api/NocApplications` | Get all NOC applications (HR/Admin only). |
| `DELETE` | `/Api/NocApplications/{id}` | Delete a NOC application (HR/Admin only). |
| `GET` | `/Api/NocApplications/AllStatus` | Get all valid NOC status values. |
| `POST` | `/Api/NocApplications/Download/{id}` | Download a NOC application as a PDF report. |

---

### POST /Api/NocApplications

Creates a new NOC application. If the caller is not HR or Admin, the `userId` field is overridden with the caller's own ID. An email notification is sent on successful creation.

#### Request

```http
POST /Api/NocApplications
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 15,              // ID of the user the application is for; ignored for non-HR/Admin (replaced with caller's ID)
  "fromDate": "2026-07-01", // start date of the NOC period (YYYY-MM-DD)
  "toDate": "2026-07-15",   // end date of the NOC period (YYYY-MM-DD)
  "description": "Visiting family abroad", // optional reason or description
  "name": "John Doe",       // applicant's full name as on passport (max 200 chars)
  "passportNumber": "AB1234567", // applicant's passport number (max 50 chars)
  "country": "United Kingdom",  // destination country (max 200 chars)
  "status": 1               // initial status; 1 = Drafted, 2 = Requested
}
```

#### Success Response — 201 Created

Returns the created application. A `Location` header points to the new resource.

```jsonc
{
  "id": 42,                          // auto-assigned primary key
  "userId": 15,                      // ID of the user the application belongs to
  "fromDate": "2026-07-01",         // start date of the NOC period
  "toDate": "2026-07-15",           // end date of the NOC period
  "description": "Visiting family abroad", // optional description
  "supervisorComment": null,         // supervisor comment; null until HR/Admin adds one
  "name": "John Doe",               // applicant full name as on passport
  "passportNumber": "AB1234567",    // applicant passport number
  "country": "United Kingdom",      // destination country
  "status": 1,                      // current status integer (1 = Drafted)
  "nocStatusDisplayName": "Drafted", // human-readable status label
  "created": "2026-06-10",          // date the application was created
  "applicant": {
    "name": "John Doe",             // applicant display name
    "teamNames": ["Backend Team"]   // teams the applicant currently belongs to
  },
  "user": {
    "id": 15,                       // user's primary key
    "name": "John Doe",             // user's full name
    "displayName": "johndoe",       // user's display/login name
    "email": "john.doe@example.com", // user's email address
    "role": 3,                      // user's role as integer (e.g. 3 = StandardUser)
    "isActive": true,               // whether the user account is active
    "teams": [
      {
        "id": 5,                    // team primary key
        "name": "Backend Team"      // team name
      }
    ],
    "profile": null                 // profile details if available, otherwise null
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | A required field is missing or fails validation. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/NocApplications/{id}

Retrieves a single NOC application by its ID. Returns `404` if not found.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the NOC application to retrieve. |

#### Request

```http
GET /Api/NocApplications/42
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 42,                          // primary key of the application
  "userId": 15,                      // ID of the owning user
  "fromDate": "2026-07-01",         // start date of the NOC period
  "toDate": "2026-07-15",           // end date of the NOC period
  "description": "Visiting family abroad", // optional description
  "supervisorComment": null,         // supervisor comment if set, otherwise null
  "name": "John Doe",               // applicant full name
  "passportNumber": "AB1234567",    // applicant passport number
  "country": "United Kingdom",      // destination country
  "status": 2,                      // current status integer (2 = Requested)
  "nocStatusDisplayName": "Requested", // human-readable status label
  "created": "2026-06-10",          // date the application was created
  "applicant": {
    "name": "John Doe",             // applicant display name
    "teamNames": ["Backend Team"]   // teams the applicant currently belongs to
  },
  "user": {
    "id": 15,                       // user's primary key
    "name": "John Doe",             // user's full name
    "displayName": "johndoe",       // user's display/login name
    "email": "john.doe@example.com", // user's email address
    "role": 3,                      // user's role as integer
    "isActive": true,               // whether the user account is active
    "teams": [
      {
        "id": 5,                    // team primary key
        "name": "Backend Team"      // team name
      }
    ],
    "profile": null                 // profile details if available
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No NOC application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### PUT /Api/NocApplications/{id}

Updates an existing NOC application. The application must currently be in `Drafted`, `Requested`, or `Approved` status. If status is changed from `Drafted` to `Requested`, an email notification is triggered.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the NOC application to update. Must match `id` in the request body. |

#### Request

```http
PUT /Api/NocApplications/42
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 42,                    // must match the {id} path parameter
  "userId": 15,                // ID of the owning user
  "fromDate": "2026-07-01",   // start date of the NOC period (YYYY-MM-DD)
  "toDate": "2026-07-20",     // updated end date of the NOC period (YYYY-MM-DD)
  "description": "Extended trip", // updated description
  "name": "John Doe",         // applicant full name (max 200 chars)
  "passportNumber": "AB1234567", // applicant passport number (max 50 chars)
  "country": "United Kingdom", // destination country (max 200 chars)
  "status": 2                 // updated status; 2 = Requested
}
```

#### Success Response — 200 OK

Returns the updated application in the same shape as `GET /Api/NocApplications/{id}`.

```jsonc
{
  "id": 42,                          // primary key of the application
  "userId": 15,                      // ID of the owning user
  "fromDate": "2026-07-01",         // start date of the NOC period
  "toDate": "2026-07-20",           // updated end date
  "description": "Extended trip",   // updated description
  "supervisorComment": null,         // supervisor comment if set
  "name": "John Doe",               // applicant full name
  "passportNumber": "AB1234567",    // applicant passport number
  "country": "United Kingdom",      // destination country
  "status": 2,                      // updated status integer (2 = Requested)
  "nocStatusDisplayName": "Requested", // human-readable status label
  "created": "2026-06-10",          // original creation date; unchanged
  "applicant": {
    "name": "John Doe",             // applicant display name
    "teamNames": ["Backend Team"]   // current team memberships
  },
  "user": {
    "id": 15,                       // user's primary key
    "name": "John Doe",             // user's full name
    "displayName": "johndoe",       // user's display/login name
    "email": "john.doe@example.com", // user's email address
    "role": 3,                      // user's role as integer
    "isActive": true,               // whether the user account is active
    "teams": [
      {
        "id": 5,                    // team primary key
        "name": "Backend Team"      // team name
      }
    ],
    "profile": null                 // profile details if available
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | The application's current status is not `Drafted`, `Requested`, or `Approved`. |
| `400 Bad Request` | A required field is missing or fails validation. |
| `412 Precondition Failed` | No NOC application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### PATCH /Api/NocApplications/Status

Updates only the status (and optional supervisor comment) of a NOC application. Standard users may only set status to `CancelledByUser` or `CancelRequested`, and only for their own applications. HR/Admin may transition to any status. `CancelRequestApproved` is stored as `Cancelled`; `CancelRequestRejected` is stored as `Approved`. An email notification is sent after every successful status change.

#### Request

```http
PATCH /Api/NocApplications/Status
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 42,                          // ID of the NOC application to update
  "status": 3,                       // target status integer (e.g. 3 = Approved)
  "supervisorComment": "Approved for travel" // optional comment; only persisted when caller is HR or Admin
}
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `403 Forbidden` | Standard user attempts to set a status other than `CancelledByUser` or `CancelRequested`. |
| `403 Forbidden` | Standard user attempts to change the status of an application that does not belong to them. |
| `412 Precondition Failed` | No NOC application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/Users/{userId}/NocApplications

Returns all NOC applications for a specific user, filtered by the provided date range and optional status. If the caller is not HR or Admin and does not have permission over the requested `userId`, results fall back to the caller's own applications.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose applications to retrieve. Use `0` to default to the caller's own ID. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Lower bound on `Created` date (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | Upper bound on `Created` date (`YYYY-MM-DD`). |
| `applicationStatus` | `integer` | No | Filter by `NocStatus` integer value. Omit to return all statuses. |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Page size (max 100). |
| `searchValue` | `string` | No | Search term (passed to the filter but not applied in the current implementation). |

#### Request

```http
GET /Api/Users/15/NocApplications?fromDate=2026-01-01&toDate=2026-12-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array ordered by `Created` ascending. Empty array `[]` if no matching records exist.

```jsonc
[
  {
    "id": 42,                          // primary key of the application
    "userId": 15,                      // ID of the owning user
    "fromDate": "2026-07-01",         // start date of the NOC period
    "toDate": "2026-07-15",           // end date of the NOC period
    "description": "Visiting family abroad", // optional description
    "supervisorComment": null,         // supervisor comment if set
    "name": "John Doe",               // applicant full name
    "passportNumber": "AB1234567",    // applicant passport number
    "country": "United Kingdom",      // destination country
    "status": 2,                      // current status integer (2 = Requested)
    "nocStatusDisplayName": "Requested", // human-readable status label
    "created": "2026-06-10",          // date the application was created
    "applicant": {
      "name": "John Doe",             // applicant display name
      "teamNames": ["Backend Team"]   // current team memberships
    },
    "user": {
      "id": 15,                       // user's primary key
      "name": "John Doe",             // user's full name
      "email": "john.doe@example.com", // user's email address
      "role": 3,                      // user's role as integer
      "isActive": true,               // whether the user account is active
      "teams": [],                    // current team memberships
      "profile": null                 // profile details if available
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/NocApplications

Returns all NOC applications across all users, filtered by the provided date range and optional status. Only accessible to HR and Admin. `Drafted` applications are excluded from the results.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (date)` | Yes | Lower bound on `Created` date (`YYYY-MM-DD`). |
| `toDate` | `string (date)` | Yes | Upper bound on `Created` date (`YYYY-MM-DD`). |
| `applicationStatus` | `integer` | No | Filter by `NocStatus` integer value. Omit to return all statuses. |
| `pageNumber` | `integer` | No | Page number for pagination. |
| `pageSize` | `integer` | No | Page size (max 100). |
| `searchValue` | `string` | No | Search term passed through to the filter. |

#### Request

```http
GET /Api/NocApplications?fromDate=2026-01-01&toDate=2026-12-31
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array ordered by `FromDate` ascending. Empty array `[]` if no matching records exist. Shape of each item is identical to the response in `GET /Api/Users/{userId}/NocApplications`.

```jsonc
[
  {
    "id": 42,                          // primary key of the application
    "userId": 15,                      // ID of the owning user
    "fromDate": "2026-07-01",         // start date of the NOC period
    "toDate": "2026-07-15",           // end date of the NOC period
    "description": "Visiting family abroad", // optional description
    "supervisorComment": "Approved for travel", // supervisor comment if set
    "name": "John Doe",               // applicant full name
    "passportNumber": "AB1234567",    // applicant passport number
    "country": "United Kingdom",      // destination country
    "status": 3,                      // current status integer (3 = Approved)
    "nocStatusDisplayName": "Approved", // human-readable status label
    "created": "2026-06-10",          // date the application was created
    "applicant": {
      "name": "John Doe",             // applicant display name
      "teamNames": ["Backend Team"]   // current team memberships
    },
    "user": {
      "id": 15,                       // user's primary key
      "name": "John Doe",             // user's full name
      "email": "john.doe@example.com", // user's email address
      "role": 3,                      // user's role as integer
      "isActive": true,               // whether the user account is active
      "teams": [],                    // current team memberships
      "profile": null                 // profile details if available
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

### DELETE /Api/NocApplications/{id}

Permanently deletes a NOC application. Only accessible to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the NOC application to delete. |

#### Request

```http
DELETE /Api/NocApplications/42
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

### GET /Api/NocApplications/AllStatus

Returns all valid NOC status values available for use in forms and filters. `CancelRequestApproved` and `CancelRequestRejected` are excluded (they are internal transition aliases resolved by the service).

#### Request

```http
GET /Api/NocApplications/AllStatus
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Drafted" },            // application is saved but not yet submitted
  { "value": 2, "name": "Requested" },           // application submitted and awaiting review
  { "value": 3, "name": "Approved" },            // application approved by HR/Admin
  { "value": 4, "name": "Rejected" },            // application rejected by HR/Admin
  { "value": 5, "name": "Cancelled" },           // application cancelled (by HR/Admin or after cancel-request approval)
  { "value": 6, "name": "Cancel Requested" },    // user requested cancellation of an approved application
  { "value": 7, "name": "Cancelled By User" }    // user self-cancelled a drafted/requested application
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /Api/NocApplications/Download/{id}

Generates and downloads a PDF report for the specified NOC application.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the NOC application to export. |

#### Request

```http
POST /Api/NocApplications/Download/42
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns the PDF binary as a file download.

```
Content-Type: application/pdf
Content-Disposition: attachment; filename=NocReport.pdf
X-AttachmentName: NocReport.pdf
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No NOC application exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                               // mirrors the HTTP status code
  "title": "Application can not be updated as application is Approved", // human-readable error message
  "instance": "/Api/NocApplications/42",                      // request path where the error occurred
  "detail": "..."                                              // stack trace; only present in development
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
| Standard user creates application for themselves | `POST` with any `userId`, caller is not HR/Admin | `201 Created`; `userId` in response is the caller's own ID |
| HR creates application for another user | `POST` with `userId` of another user, caller is HR | `201 Created`; `userId` in response matches the submitted value |
| Create application with missing required field | `POST` without `name` or `passportNumber` or `country` | `400 Bad Request` |
| Get application that exists | `GET /Api/NocApplications/42`, application exists | `200 OK` with full application detail |
| Get application that does not exist | `GET /Api/NocApplications/999`, no record with ID 999 | `404 Not Found` |
| Update a Drafted application | `PUT` with matching IDs, current status is `Drafted` | `200 OK` with updated application |
| Update a Drafted application and set status to Requested | `PUT` changing `status` from `1` to `2` | `200 OK`; email notification sent |
| Update an application in Rejected status | `PUT` on an application with `status = 4` (Rejected) | `400 Bad Request` — status not editable |
| URL ID and body ID mismatch on update | `PUT /Api/NocApplications/42` with `"id": 99` in body | `400 Bad Request` — ID mismatch |
| Update a non-existent application | `PUT /Api/NocApplications/999` | `412 Precondition Failed` |
| HR approves an application | `PATCH /Status` with `status: 3`, caller is HR | `204 No Content`; email sent |
| HR sets CancelRequestApproved | `PATCH /Status` with `status: 8` (CancelRequestApproved), caller is HR | `204 No Content`; application stored with status `Cancelled` (5) |
| HR sets CancelRequestRejected | `PATCH /Status` with `status: 9` (CancelRequestRejected), caller is HR | `204 No Content`; application stored with status `Approved` (3) |
| HR adds supervisor comment on status change | `PATCH /Status` with `supervisorComment` set, caller is HR | `204 No Content`; comment persisted |
| Standard user self-cancels their own application | `PATCH /Status` with `status: 7` (CancelledByUser), caller owns the application | `204 No Content` |
| Standard user requests cancellation | `PATCH /Status` with `status: 6` (CancelRequested), caller owns the application | `204 No Content` |
| Standard user attempts to approve | `PATCH /Status` with `status: 3` (Approved), caller is not HR/Admin | `403 Forbidden` |
| Standard user attempts to change another user's application | `PATCH /Status`, caller does not own the application and is not HR/Admin | `403 Forbidden` |
| Status change on non-existent application | `PATCH /Status` with `id: 999` | `412 Precondition Failed` |
| Get applications for own user | `GET /Api/Users/15/NocApplications`, caller ID is 15 | `200 OK` with caller's applications |
| Get applications for another user without permission | `GET /Api/Users/20/NocApplications`, caller is not HR/Admin and has no permission over user 20 | `200 OK` with caller's own applications (fallback) |
| HR gets all applications | `GET /Api/NocApplications?fromDate=2026-01-01&toDate=2026-12-31`, caller is HR | `200 OK`; `Drafted` applications excluded |
| Non-HR/Admin calls GET /Api/NocApplications | `GET /Api/NocApplications`, caller is standard user | `403 Forbidden` |
| Delete an application as HR | `DELETE /Api/NocApplications/42`, caller is HR | `204 No Content` |
| Delete an application as standard user | `DELETE /Api/NocApplications/42`, caller is standard user | `403 Forbidden` |
| Get all statuses | `GET /Api/NocApplications/AllStatus` | `200 OK`; 7 items; `CancelRequestApproved` and `CancelRequestRejected` absent |
| Download PDF report | `POST /Api/NocApplications/Download/42`, application exists | `200 OK` with `application/pdf` binary |
| Download PDF for non-existent application | `POST /Api/NocApplications/Download/999` | `404 Not Found` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
