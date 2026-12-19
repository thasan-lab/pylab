# Skill Development Fund Applications API

## Feature Overview

Manages employee skill development fund applications. Employees submit applications to request funding for courses or certifications. HR and Admin users review and progress applications through a lifecycle (Requested → Approved/Rejected → Claim Requested → Claim Approved/Rejected → Disbursement Requested → Disbursed). Employees may also cancel applications, and HR/Admin can delete records entirely. A summary endpoint exposes how much fund a given user has allocated and how much is still available.

**Base path:** `/api/fund/skilldevelopment`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Any authenticated user (StandardUser) for most operations; HR | Admin required for status updates, listing all applications, and deletion.

---

## Data Model

### SkillDevFundApplicationRequestDto

| Field | Type | Required | Description |
|---|---|---|---|
| `title` | `string` (max 255) | Yes | Title of the course or certification being applied for. |
| `link` | `string` | Yes | URL of the course or certification resource. |
| `purpose` | `string` | Yes | Reason or justification for the fund request. |
| `amount` | `decimal` | Yes | Monetary amount requested. Must not exceed the user's available fund balance for the current year. |
| `userId` | `integer` | Yes | ID of the employee the application is being submitted for. Must be the logged-in user unless the requester is HR or Admin. |

### SkillDevFundApplicationResponseDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the application. |
| `userId` | `integer` | — | ID of the employee who owns the application. |
| `creatorId` | `integer` | — | ID of the user who submitted the application. |
| `title` | `string` | — | Course or certification title. |
| `link` | `string` | — | URL of the course or certification. |
| `purpose` | `string` | — | Justification for the fund request. |
| `amount` | `decimal` | — | Amount requested. |
| `applicationStatus` | `integer` | — | Numeric value of the current status (see status lifecycle below). |
| `applicationStatusName` | `string` | — | Human-readable status label. |
| `invoiceFileName` | `string` | — | Stored file name of the uploaded invoice document. `null` until a claim is submitted. |
| `certificationFileName` | `string` | — | Stored file name of the uploaded certification document. `null` until a claim is submitted. |
| `reason` | `string` | — | Comment or reason associated with the last status change (e.g. rejection reason). |
| `createdAt` | `string (datetime)` | — | UTC timestamp when the application was created. |

### SkillDevFundClaimRequestDto

| Field | Type | Required | Description |
|---|---|---|---|
| `invoiceFileName` | `string` (max 128) | Yes | Temporary file name of the invoice document (previously uploaded via the file upload endpoint). |
| `certificationFileName` | `string` (max 128) | Yes | Temporary file name of the certification document. |
| `userId` | `integer` | Yes | ID of the employee who owns the application being claimed. |

### SkillDevFundApplicationCancelResponseDto

| Field | Type | Required | Description |
|---|---|---|---|
| `reason` | `string` (min 2) | Yes | Reason for cancelling the application. |

### UpdateSkillDevFundStatusFilter (query parameters)

| Field | Type | Required | Description |
|---|---|---|---|
| `applicationStatus` | `integer (FundApplicationStatusType)` | Yes | The new status to apply to the application. |
| `reason` | `string` | No | Comment; mandatory when `applicationStatus` is `Rejected` (9) or `ClaimRejected` (19). |

### SkillDevFundApplicationFilter (query parameters)

| Field | Type | Required | Description |
|---|---|---|---|
| `startDate` | `string (datetime)` | No | Lower bound for `createdAt` filtering. Defaults to `YYYY-01-01` of the current UTC year. |
| `endDate` | `string (datetime)` | No | Upper bound for `createdAt` filtering. Defaults to the current UTC datetime. |
| `pageSize` | `integer` | No | Number of records per page. Defaults to `0`. |
| `currentPage` | `integer` | No | Page number (0-based). Defaults to `0`. |
| `applicationStatus` | `integer` | No | Filter by status value. `0` means all statuses. |

### SkillAvailableFundSummaryResponseDto

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | ID of the employee the summary is for. |
| `year` | `integer` | — | Calendar year of the summary. |
| `quarterFundAllocated` | `decimal` | — | Configured fund amount per quarter (from system settings). |
| `fundAllocated` | `decimal` | — | Fund allocated up to and including the current quarter (`quarterFundAllocated × quartersElapsed`). |
| `totalFundAllocated` | `decimal` | — | Maximum annual fund (`quarterFundAllocated × 4`). |
| `fundAvailed` | `decimal` | — | Total amount from applications in `Disbursed` status. |
| `fundAvailable` | `decimal` | — | Remaining fund the employee may still request (accounts for designation, probation, and pending applications). |

### Fund Application Status Lifecycle

| Value | Name | Display Name |
|---|---|---|
| `1` | `Requested` | Requested |
| `2` | `Canceled` | Canceled |
| `5` | `Approved` | Approved |
| `9` | `Rejected` | Rejected |
| `11` | `ClaimRequested` | Claim Requested |
| `12` | `CanceledRequestedAfterApproved` | Cancel Requested |
| `13` | `CanceledApprovedAfterInitialApproved` | Canceled Approved After Initial Approved |
| `15` | `ClaimApproved` | Claim Approved |
| `19` | `ClaimRejected` | Claim Rejected |
| `21` | `DisbursementRequested` | Disbursement Requested |
| `25` | `Disbursed` | Disbursed |

---

## Business Rules

| Rule | Details |
|---|---|
| Applicant or HR/Admin only | A user may only submit or modify applications for themselves. HR and Admin may act on behalf of any employee. |
| User must be active | The target employee must exist, have an active profile, and have a non-null joining date. Applications for inactive users are rejected with `400 Bad Request`. |
| Trainee employees are ineligible | Employees whose designation contains the word `"Trainee"` receive `0` available fund. |
| Six-month probation period | An employee becomes eligible for skill development fund only after 6 months from their joining date. Before that, available fund is `0`. |
| Quarterly fund allocation | The available fund is computed as `quarterFundAllocated × eligibleQuarters`. If the employee's permanent date falls in the current year, eligible quarters start from the quarter they became permanent. |
| Amount must not exceed available fund | The requested amount must be ≤ the employee's computed available fund (total allocated minus pending non-excluded applications). Excluded statuses (not counted against the limit): `Rejected`, `ClaimRejected`, `Canceled`, `CanceledRequestedAfterApproved`, `CanceledApprovedAfterInitialApproved`. |
| Claim requires pre-uploaded files | Both `invoiceFileName` and `certificationFileName` must reference files that already exist in the temporary file store. If either file does not exist, the request fails with `400 Bad Request`. |
| Cancel only allowed from `Requested` or `Approved` | Cancelling from any other status throws `400 Bad Request` ("Cannot change the status"). Cancelling from `Requested` moves to `Canceled`; cancelling from `Approved` moves to `CanceledRequestedAfterApproved`. |
| Reason mandatory for rejection | When `UpdateStatus` is called with `Rejected` or `ClaimRejected`, a non-empty `reason` query parameter is mandatory. |
| HR/Admin required for status updates | `POST /{id}/status` is restricted to HR or Admin regardless of the controller-level `StandardUser` policy. |
| HR/Admin required for listing all applications | `GET /api/fund/skilldevelopment` (without a user scope) is restricted to HR or Admin. |
| HR/Admin required for deletion | `DELETE /{id}` is restricted to HR or Admin. |
| Email notification on every state change | An email is sent after every successful create, claim, cancel, or status update. The email includes invoice and certification attachments when present. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/fund/skilldevelopment` | Submit a new skill development fund application. |
| `POST` | `/api/fund/skilldevelopment/{id}/status` | Update the status of an application (HR/Admin only). |
| `POST` | `/api/fund/skilldevelopment/{id}/claimrequest` | Submit a claim request with invoice and certification files. |
| `POST` | `/api/fund/skilldevelopment/{id}/cancel` | Cancel an application (applicant, HR, or Admin). |
| `GET` | `/api/fund/skilldevelopment/{id}/` | Retrieve a single application by ID. |
| `GET` | `/api/fund/skilldevelopment/users/{id}` | Retrieve all applications for a specific user (paginated). |
| `GET` | `/api/fund/skilldevelopment` | Retrieve all applications across all users (HR/Admin only, paginated). |
| `DELETE` | `/api/fund/skilldevelopment/{id}` | Delete an application record (HR/Admin only). |
| `GET` | `/api/fund/skilldevelopment/users/{id}/summary` | Get fund allocation summary for a user. |
| `GET` | `/api/fund/skilldevelopment/users/{id}/document` | Download an invoice or certification document. |

---

### POST /api/fund/skilldevelopment

Submits a new skill development fund application. The caller may submit on behalf of another user only if they are HR or Admin.

#### Request

```http
POST /api/fund/skilldevelopment
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "title": "Advanced C# Patterns",       // course or certification title (max 255 chars)
  "link": "https://example.com/course",  // URL of the course or certification
  "purpose": "Improve backend skills",   // justification for the fund request
  "amount": 5000.00,                     // amount requested in BDT; must not exceed available fund
  "userId": 42                           // employee ID the application is for; must be self unless HR/Admin
}
```

#### Success Response — 201 Created

```jsonc
{
  "id": 101,                              // auto-assigned primary key of the new application
  "userId": 42,                           // employee who owns the application
  "creatorId": 42,                        // user who submitted the application
  "title": "Advanced C# Patterns",        // course or certification title
  "link": "https://example.com/course",   // URL of the course or certification
  "purpose": "Improve backend skills",    // justification for the fund request
  "amount": 5000.00,                      // amount requested
  "applicationStatus": 1,                 // numeric status value; 1 = Requested
  "applicationStatusName": "Requested",   // human-readable status label
  "invoiceFileName": null,                // null until a claim is submitted
  "certificationFileName": null,          // null until a claim is submitted
  "reason": null,                         // null at creation; populated on rejection or cancellation
  "createdAt": "2026-06-10T08:00:00Z"     // UTC timestamp of when the application was created
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Request body is null or missing. |
| `400 Bad Request` | `userId` does not belong to an active employee or the employee has no joining date. |
| `400 Bad Request` | Caller is not the applicant and is not HR or Admin. |
| `400 Bad Request` | `amount` exceeds the employee's available fund for the current year. |
| `400 Bad Request` | Employee is a trainee or still in the 6-month probation period. |
| `400 Bad Request` | No `Requested` status entry found in the database (configuration error). |
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /api/fund/skilldevelopment/{id}/status

Updates the status of an existing application. Restricted to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to update. Must be ≥ 1. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `applicationStatus` | `integer` | Yes | New status value (see status lifecycle table). |
| `reason` | `string` | Conditional | Required when `applicationStatus` is `9` (Rejected) or `19` (ClaimRejected). |

#### Request

```http
POST /api/fund/skilldevelopment/101/status?applicationStatus=5
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                              // primary key of the application
  "userId": 42,                           // employee who owns the application
  "creatorId": 42,                        // user who originally submitted the application
  "title": "Advanced C# Patterns",        // course or certification title
  "link": "https://example.com/course",   // URL of the course or certification
  "purpose": "Improve backend skills",    // justification for the fund request
  "amount": 5000.00,                      // amount requested
  "applicationStatus": 5,                 // updated numeric status value; 5 = Approved
  "applicationStatusName": "Approved",    // human-readable updated status label
  "invoiceFileName": null,                // null until a claim is submitted
  "certificationFileName": null,          // null until a claim is submitted
  "reason": null,                         // populated when status is Rejected or ClaimRejected
  "createdAt": "2026-06-10T08:00:00Z"     // UTC timestamp of original creation
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is less than 1. |
| `400 Bad Request` | Caller is not HR or Admin. |
| `400 Bad Request` | `applicationStatus` is `Rejected` or `ClaimRejected` and `reason` is absent or empty. |
| `400 Bad Request` | No application found with the given `id`. |
| `400 Bad Request` | The provided `applicationStatus` value does not match a known status. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin (policy enforcement). |

---

### POST /api/fund/skilldevelopment/{id}/claimrequest

Submits a claim request for an approved application by attaching pre-uploaded invoice and certification documents. The application status transitions to `ClaimRequested` (11).

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to claim. |

#### Request

```http
POST /api/fund/skilldevelopment/101/claimrequest
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "invoiceFileName": "tmp_abc123.pdf",          // temporary file name from the file upload endpoint (max 128 chars)
  "certificationFileName": "tmp_xyz456.pdf",    // temporary file name from the file upload endpoint (max 128 chars)
  "userId": 42                                   // employee ID who owns the application
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                                         // primary key of the application
  "userId": 42,                                      // employee who owns the application
  "creatorId": 42,                                   // user who originally submitted the application
  "title": "Advanced C# Patterns",                   // course or certification title
  "link": "https://example.com/course",              // URL of the course or certification
  "purpose": "Improve backend skills",               // justification for the fund request
  "amount": 5000.00,                                 // amount requested
  "applicationStatus": 11,                           // 11 = ClaimRequested
  "applicationStatusName": "Claim Requested",        // human-readable updated status label
  "invoiceFileName": "2026_42_SkillInvoiceFile_<ticks>.pdf",         // permanent stored file name of the invoice
  "certificationFileName": "2026_42_SkillCertificationFile_<ticks>.pdf", // permanent stored file name of the certificate
  "reason": null,                                    // no reason at this stage
  "createdAt": "2026-06-10T08:00:00Z"                // UTC timestamp of original creation
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Request body is null. |
| `400 Bad Request` | `invoiceFileName` is null or empty. |
| `400 Bad Request` | `certificationFileName` is null or empty. |
| `400 Bad Request` | The invoice file does not exist in the temporary file store. |
| `400 Bad Request` | The certification file does not exist in the temporary file store. |
| `400 Bad Request` | No application found matching the given `id` and `userId`. |
| `400 Bad Request` | Caller is not the applicant and is not HR or Admin. |
| `400 Bad Request` | No `ClaimRequested` status entry found in the database (configuration error). |
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /api/fund/skilldevelopment/{id}/cancel

Cancels an existing application. Only the applicant, HR, or Admin may cancel. Cancellation is only permitted when the current status is `Requested` (1) or `Approved` (5).

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to cancel. Must be ≥ 1. |

#### Request

```http
POST /api/fund/skilldevelopment/101/cancel
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "reason": "No longer needed"  // mandatory cancellation reason (min 2 chars)
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                               // primary key of the application
  "userId": 42,                            // employee who owns the application
  "creatorId": 42,                         // user who originally submitted the application
  "title": "Advanced C# Patterns",         // course or certification title
  "link": "https://example.com/course",    // URL of the course or certification
  "purpose": "Improve backend skills",     // justification for the fund request
  "amount": 5000.00,                       // amount requested
  "applicationStatus": 2,                  // 2 = Canceled (if was Requested); 12 = CanceledRequestedAfterApproved (if was Approved)
  "applicationStatusName": "Canceled",     // human-readable updated status label
  "invoiceFileName": null,                 // null if no claim was submitted
  "certificationFileName": null,           // null if no claim was submitted
  "reason": "No longer needed",            // the reason provided by the caller
  "createdAt": "2026-06-10T08:00:00Z"      // UTC timestamp of original creation
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is less than 1. |
| `400 Bad Request` | `reason` is null, empty, or whitespace. |
| `400 Bad Request` | No application found with the given `id`. |
| `400 Bad Request` | Caller is not the applicant and is not HR or Admin. |
| `400 Bad Request` | Current application status is not `Requested` or `Approved` (cannot be cancelled). |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/fund/skilldevelopment/{id}/

Retrieves a single application by its ID. The caller must be the application owner or HR/Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to retrieve. Must be ≥ 0. |

#### Request

```http
GET /api/fund/skilldevelopment/101/
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 101,                              // primary key of the application
  "userId": 42,                           // employee who owns the application
  "creatorId": 42,                        // user who originally submitted the application
  "title": "Advanced C# Patterns",        // course or certification title
  "link": "https://example.com/course",   // URL of the course or certification
  "purpose": "Improve backend skills",    // justification for the fund request
  "amount": 5000.00,                      // amount requested
  "applicationStatus": 5,                 // current numeric status value; 5 = Approved
  "applicationStatusName": "Approved",    // human-readable current status label
  "invoiceFileName": null,                // null until a claim is submitted
  "certificationFileName": null,          // null until a claim is submitted
  "reason": null,                         // populated for rejected or cancelled applications
  "createdAt": "2026-06-10T08:00:00Z"     // UTC timestamp of when the application was created
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Caller does not have permission to view this application. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/fund/skilldevelopment/users/{id}

Returns a paginated list of applications for a specific user. The caller must be the target user or HR/Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose applications to retrieve. Must be ≥ 0. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `startDate` | `string (datetime)` | No | Filter applications created on or after this date. Defaults to `YYYY-01-01` of the current year. |
| `endDate` | `string (datetime)` | No | Filter applications created on or before this date. Defaults to current UTC datetime. |
| `pageSize` | `integer` | No | Records per page. Defaults to `0`. |
| `currentPage` | `integer` | No | Page number. Defaults to `0`. |
| `applicationStatus` | `integer` | No | Filter by status; `0` = all statuses. |

#### Request

```http
GET /api/fund/skilldevelopment/users/42?currentPage=1&pageSize=10&applicationStatus=0
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "values": [                              // array of application records
    {
      "id": 101,                              // primary key of the application
      "userId": 42,                           // employee who owns the application
      "creatorId": 42,                        // user who originally submitted the application
      "title": "Advanced C# Patterns",        // course or certification title
      "link": "https://example.com/course",   // URL of the course or certification
      "purpose": "Improve backend skills",    // justification for the fund request
      "amount": 5000.00,                      // amount requested
      "applicationStatus": 5,                 // current numeric status value
      "applicationStatusName": "Approved",    // human-readable current status label
      "invoiceFileName": null,                // null until a claim is submitted
      "certificationFileName": null,          // null until a claim is submitted
      "reason": null,                         // populated for rejected or cancelled applications
      "createdAt": "2026-06-10T08:00:00Z"     // UTC timestamp of when the application was created
    }
  ],
  "currentPage": 1,                        // current page number
  "pageSize": 10,                          // number of records per page
  "totalCount": 1,                         // total number of matching records
  "totalPages": 1                          // total number of pages
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is negative. |
| `400 Bad Request` | Caller does not have permission to view applications for the given user. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/fund/skilldevelopment

Returns a paginated list of all applications across all users. Restricted to HR and Admin.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `startDate` | `string (datetime)` | No | Filter applications created on or after this date. Defaults to `YYYY-01-01` of the current year. |
| `endDate` | `string (datetime)` | No | Filter applications created strictly before this date. Defaults to current UTC datetime. |
| `pageSize` | `integer` | No | Records per page. Defaults to `0`. |
| `currentPage` | `integer` | No | Page number. Defaults to `0`. |
| `applicationStatus` | `integer` | No | Filter by status; `0` = all statuses. |

#### Request

```http
GET /api/fund/skilldevelopment?currentPage=1&pageSize=20&applicationStatus=1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "values": [                              // array of matching application records
    {
      "id": 101,                              // primary key of the application
      "userId": 42,                           // employee who owns the application
      "creatorId": 42,                        // user who originally submitted the application
      "title": "Advanced C# Patterns",        // course or certification title
      "link": "https://example.com/course",   // URL of the course or certification
      "purpose": "Improve backend skills",    // justification for the fund request
      "amount": 5000.00,                      // amount requested
      "applicationStatus": 1,                 // current numeric status value
      "applicationStatusName": "Requested",   // human-readable current status label
      "invoiceFileName": null,                // null until a claim is submitted
      "certificationFileName": null,          // null until a claim is submitted
      "reason": null,                         // populated for rejected or cancelled applications
      "createdAt": "2026-06-10T08:00:00Z"     // UTC timestamp of when the application was created
    }
  ],
  "currentPage": 1,                        // current page number
  "pageSize": 20,                          // number of records per page
  "totalCount": 1,                         // total number of matching records
  "totalPages": 1                          // total number of pages
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Filter object is null. |
| `400 Bad Request` | Caller is not HR or Admin (service-level check). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin (policy enforcement). |

---

### DELETE /api/fund/skilldevelopment/{id}

Permanently deletes an application record. Restricted to HR and Admin.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to delete. Must be ≥ 0. |

#### Request

```http
DELETE /api/fund/skilldevelopment/101
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns `true` on successful deletion.

```jsonc
true  // boolean; true indicates the record was deleted
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is negative. |
| `400 Bad Request` | Caller is not HR or Admin. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin (policy enforcement). |

---

### GET /api/fund/skilldevelopment/users/{id}/summary

Returns fund allocation and usage summary for a user for a given calendar year.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user. Must be ≥ 0. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | Calendar year to compute the summary for. |

#### Request

```http
GET /api/fund/skilldevelopment/users/42/summary?year=2026
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "userId": 42,                     // ID of the employee the summary is for
  "year": 2026,                     // calendar year of the summary
  "quarterFundAllocated": 5000.00,  // fund amount per quarter (from system settings)
  "fundAllocated": 10000.00,        // allocated fund up to the current quarter (quarterFundAllocated × quartersElapsed)
  "totalFundAllocated": 20000.00,   // maximum annual fund (quarterFundAllocated × 4)
  "fundAvailed": 5000.00,           // total amount from applications in Disbursed status
  "fundAvailable": 5000.00          // remaining fund the employee can still request
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is negative. |
| `400 Bad Request` | `year` is negative. |
| `400 Bad Request` | `userId` resolves to `0` (treated as invalid). |
| `400 Bad Request` | No active user found with the given `id`. |
| `400 Bad Request` | Caller does not have permission to view this user's summary. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/fund/skilldevelopment/users/{id}/document

Downloads an invoice or certification document associated with a user's application.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user who owns the document. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fileName` | `string` | Yes | The stored file name (as returned in `invoiceFileName` or `certificationFileName` of the response DTO). |

#### Request

```http
GET /api/fund/skilldevelopment/users/42/document?fileName=2026_42_SkillInvoiceFile_123456789.pdf
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns the file as a binary download. The `Content-Disposition` header contains the file name; the `Content-Type` is the MIME type of the file.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The user is not found or is inactive. |
| `400 Bad Request` | The `DocumentPath` configuration value is missing or empty. |
| `400 Bad Request` | Caller does not have permission to access this user's documents. |
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                              // mirrors the HTTP status code
  "title": "Requested amount is higher than the limit",       // human-readable error message
  "instance": "/api/fund/skilldevelopment",                   // request path where the error occurred
  "detail": "..."                                             // stack trace; only present in development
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
| Submit application as self | `POST` with `userId` equal to the logged-in user's ID, valid amount within available fund | `201 Created` with status `Requested` |
| HR submits on behalf of employee | `POST` with `userId` of a different employee, caller is HR | `201 Created` with status `Requested` |
| Standard user submits for another employee | `POST` with `userId` of a different employee, caller is not HR or Admin | `400 Bad Request` — permission denied |
| Submit for inactive employee | `POST` with `userId` of an employee whose `IsActive` is `false` | `400 Bad Request` — no user found |
| Submit for trainee | `POST` for an employee whose designation contains `"Trainee"` | `400 Bad Request` — requested amount exceeds available fund (0) |
| Submit during probation period | `POST` for an employee whose joining date is less than 6 months ago | `400 Bad Request` — requested amount exceeds available fund (0) |
| Submit amount exceeding available fund | `POST` with `amount` greater than the computed available fund | `400 Bad Request` — requested amount is higher than the limit |
| Approve an application | `POST /{id}/status?applicationStatus=5`, caller is HR | `200 OK` with `applicationStatus: 5` (Approved) |
| Reject an application without reason | `POST /{id}/status?applicationStatus=9` (no `reason`), caller is HR | `400 Bad Request` — reason is mandatory |
| Reject an application with reason | `POST /{id}/status?applicationStatus=9&reason=Not+eligible`, caller is HR | `200 OK` with `applicationStatus: 9` and `reason` populated |
| Standard user attempts status update | `POST /{id}/status?applicationStatus=5`, caller is standard user | `403 Forbidden` |
| Submit claim with valid files | `POST /{id}/claimrequest` with existing temp file names | `200 OK` with `applicationStatus: 11` (ClaimRequested) |
| Submit claim with missing invoice file | `POST /{id}/claimrequest` with non-existent `invoiceFileName` | `400 Bad Request` — invalid invoice file |
| Submit claim with missing certification file | `POST /{id}/claimrequest` with non-existent `certificationFileName` | `400 Bad Request` — certification file doesn't exist |
| Cancel a `Requested` application | `POST /{id}/cancel` with a reason, application is in `Requested` status | `200 OK` with `applicationStatus: 2` (Canceled) |
| Cancel an `Approved` application | `POST /{id}/cancel` with a reason, application is in `Approved` status | `200 OK` with `applicationStatus: 12` (CanceledRequestedAfterApproved) |
| Cancel application in non-cancellable status | `POST /{id}/cancel`, application is in `ClaimRequested` or `Rejected` status | `400 Bad Request` — cannot change the status |
| Cancel without a reason | `POST /{id}/cancel` with empty or whitespace `reason` | `400 Bad Request` — reason is mandatory |
| Get own application | `GET /{id}/` where the application belongs to the caller | `200 OK` with the application |
| Get another user's application as standard user | `GET /{id}/` where the application belongs to a different user | `400 Bad Request` — permission denied |
| Get another user's application as HR | `GET /{id}/` where the caller is HR | `200 OK` with the application |
| List user applications with date filter | `GET /users/{id}?startDate=2026-01-01&endDate=2026-06-30` | `200 OK` with paginated results within that range |
| List user applications filtered by status | `GET /users/{id}?applicationStatus=5` | `200 OK` with only `Approved` applications |
| List all applications as HR | `GET /api/fund/skilldevelopment` with HR token | `200 OK` with paginated list of all applications |
| List all applications as standard user | `GET /api/fund/skilldevelopment` with a standard user token | `403 Forbidden` |
| Delete an application as HR | `DELETE /{id}` with HR token | `200 OK` with `true` |
| Delete an application as standard user | `DELETE /{id}` with a standard user token | `403 Forbidden` |
| Get summary for self | `GET /users/{id}/summary?year=2026`, caller is the target user | `200 OK` with fund summary |
| Get summary for another user as standard user | `GET /users/{id}/summary?year=2026`, caller is a different standard user | `400 Bad Request` — permission denied |
| Get summary for inactive user | `GET /users/{id}/summary?year=2026`, target user is inactive | `400 Bad Request` — invalid user information |
| Download existing document | `GET /users/{id}/document?fileName=2026_42_SkillInvoiceFile_123.pdf` | `200 OK` with file binary |
| Download document for another user as standard user | `GET /users/{id}/document?fileName=...`, caller is a different standard user | `400 Bad Request` — permission denied |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
