# Team Engagement Fund API

## Feature Overview

Manages team engagement fund applications, which allow teams to request financial support for team engagement activities. The lifecycle of an application moves through a structured status workflow: a team lead or EM submits a request, HR or Admin approves or rejects it, the applicant submits a claim with documents, HR or Admin approves or rejects the claim, and finally the fund is disbursed. HR and Admin can also delete applications or cancel them on behalf of a team.

**Base path:** `/api/fund/teamengagement`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR | Team | EM | User (varies per endpoint — see individual endpoint sections)

---

## Data Model

### TeamEngagementFundApplicationDto (response)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the application. |
| `userId` | `integer` | — | ID of the user who submitted the application. |
| `creatorId` | `integer` | — | ID of the user who created the application record. |
| `teamId` | `integer` | — | ID of the team the application belongs to. |
| `teamName` | `string` | — | Display name of the team. Resolved from the team record. |
| `description` | `string` | — | Description of the planned engagement activity. |
| `venue` | `string` | — | Venue where the engagement activity takes place. |
| `engagementDate` | `string (datetime)` | — | Planned date of the engagement activity. |
| `participants` | `array` | — | List of participants included in the application. See `TeamEngagementFundParticipantDto`. |
| `invoiceFilename` | `string` | — | Server-side filename of the uploaded invoice document. `null` until a claim request is submitted. |
| `imageFileName1` | `string` | — | Server-side filename of the first uploaded image. `null` until a claim request is submitted. |
| `imageFileName2` | `string` | — | Server-side filename of the second uploaded image. `null` until a claim request is submitted. |
| `imageFileName3` | `string` | — | Server-side filename of the third uploaded image. `null` until a claim request is submitted. |
| `applicationStatusName` | `string` | — | Human-readable display name of the current application status. |
| `status` | `integer` | — | Numeric value of the `FundApplicationStatusType` enum. |
| `cancelReason` | `string` | — | Reason provided when the application was cancelled. `null` if not cancelled. |
| `rejectReason` | `string` | — | Reason provided when the application was rejected. `null` if not rejected. |
| `q1` | `boolean` | — | `true` if this application covers Q1 (January–March). |
| `q2` | `boolean` | — | `true` if this application covers Q2 (April–June). |
| `q3` | `boolean` | — | `true` if this application covers Q3 (July–September). |
| `q4` | `boolean` | — | `true` if this application covers Q4 (October–December). |
| `quarters` | `string` | — | Computed display string combining active quarters and the application year (e.g. `"Q1, Q2 2024"`). |
| `created` | `string (datetime)` | — | UTC timestamp when the application was created. |

### TeamEngagementFundParticipantDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the participant record. |
| `userId` | `integer` | — | ID of the participating user. |
| `userName` | `string` | — | Username of the participant. Resolved at query time. |
| `displayName` | `string` | — | Display name of the participant. Resolved at query time. |
| `amount` | `decimal` | — | Fund amount allocated to this participant. Calculated as `fundLimit × numberOfSelectedQuarters`. |

### TeamEngagementFundSummaryResponseDto

| Field | Type | Required | Description |
|---|---|---|---|
| `teamId` | `integer` | — | ID of the team. |
| `teamName` | `string` | — | Display name of the team. |
| `q1` | `string` | — | Status of Q1 fund. One of: `"Utilized"`, `"Pending"`, `"Available"`, `"Unavailable"`, `"Not Applicable"`. |
| `q2` | `string` | — | Status of Q2 fund. Same values as `q1`. |
| `q3` | `string` | — | Status of Q3 fund. Same values as `q1`. |
| `q4` | `string` | — | Status of Q4 fund. Same values as `q1`. |

### FundApplicationStatusType enum

| Value | Integer | Description |
|---|---|---|
| `Requested` | 1 | Application submitted, awaiting HR/Admin review. |
| `Canceled` | 2 | Application cancelled while in `Requested` state. |
| `Approved` | 5 | Application approved by HR/Admin. |
| `Rejected` | 9 | Application rejected by HR/Admin. |
| `ClaimRequested` | 11 | Claim submitted with invoice and images. |
| `CanceledRequestedAfterApproved` | 12 | Cancellation requested after the application was approved. |
| `CanceledApprovedAfterInitialApproved` | 13 | Cancellation was itself approved after the initial approval. |
| `ClaimApproved` | 15 | Claim approved by HR/Admin. |
| `ClaimRejected` | 19 | Claim rejected by HR/Admin. |
| `DisbursementRequested` | 21 | Disbursement has been requested. |
| `Disbursed` | 25 | Fund has been fully disbursed. |

### TeamEngagementFundQuarterStatus enum (used in fund summary)

| Value | Description |
|---|---|
| `"Utilized"` | The fund for this quarter has been disbursed. |
| `"Pending"` | An application for this quarter is in progress but not yet disbursed. |
| `"Available"` | No application exists for this quarter and it is within the current period. |
| `"Unavailable"` | Quarter has not yet been reached in the current year. |
| `"Not Applicable"` | The team did not exist during this quarter. |

---

## Business Rules

| Rule | Details |
|---|---|
| At least one quarter must be selected | An application must select at least one of `Q1`, `Q2`, `Q3`, `Q4`. Submitting with all four set to `false` or `null` is rejected with `400`. |
| Only one active application per team per year | A new application cannot be created for a team if a non-disbursed application already exists for the current year. |
| Each quarter can be claimed once per year | A quarter already covered by a current-year application cannot be included in a new application for the same team. |
| Minimum participant threshold | The number of participants must be at least the configured minimum participation percentage of the total distinct users who have ever been members of the team. The threshold is read from the system settings. |
| Participant amount is auto-calculated | Each participant's fund amount is set to `fundLimit × numberOfSelectedQuarters`. The fund limit is read from system settings. |
| Applications can only be updated while in `Requested` status | `POST /update` throws `400` if the application's current status is anything other than `Requested`. |
| Cancel is only valid from `Requested` or `Approved` states | Attempting to cancel an application in any other state is rejected with `400`. |
| Cancel transitions to different statuses depending on current state | `Requested` → `Canceled`; `Approved` → `CanceledRequestedAfterApproved`. |
| Reason is mandatory when rejecting or rejecting a claim | `POST /{id}/status` with status `Rejected` or `ClaimRejected` requires a non-empty `reason` query parameter. |
| Reason is mandatory when cancelling | `POST /{id}/cancel` requires a non-empty, non-whitespace `reason` in the body. |
| Claim requires all four document files | `POST /{id}/claimrequest` requires `invoiceFileName`, `imageFileName1`, `imageFileName2`, and `imageFileName3` to all be non-empty and refer to files that exist on the server. |
| Document download is restricted to the owner or privileged roles | `GET /users/{id}/document` checks that the requesting user is either the owner of the documents (`userId` matches) or holds Admin, HR, Team, or EM role. |
| Quarterly fund summary uses a quarter offset | The "current quarter" used to determine availability is computed from `DateTime.Now` plus the configured `AddMonths` offset (set per environment). This allows testing in months where no quarter would otherwise be open. |
| Quarter status respects team start date | Quarters that fell before the team's start date are shown as `"Not Applicable"` rather than `"Available"`. |
| Delete removes participants first | Deleting an application first removes all participant records within the same transaction before removing the application itself. |
| Standard users can only view their own applications | `GET /users/{userId}` and `GET /{id}` enforce that a `User`-role caller can only access applications belonging to their own user ID. Admin, HR, Team, and EM roles may access any application. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/fund/teamengagement` | Create a new fund application. |
| `POST` | `/api/fund/teamengagement/update` | Update an existing application (only in `Requested` status). |
| `POST` | `/api/fund/teamengagement/{id}/status` | Update the status of an application (approve, reject, etc.). |
| `POST` | `/api/fund/teamengagement/{id}/claimrequest` | Submit a claim request with invoice and image documents. |
| `POST` | `/api/fund/teamengagement/{id}/cancel` | Cancel an application. |
| `GET` | `/api/fund/teamengagement/{id}` | Retrieve a single application by ID. |
| `GET` | `/api/fund/teamengagement/users/{userId}` | Retrieve all applications for a specific user, paginated and filtered. |
| `GET` | `/api/fund/teamengagement` | Retrieve all applications, paginated and filtered (HR/Admin only). |
| `GET` | `/api/fund/teamengagement/teams/{teamId}/team-fund-summary` | Get the quarterly fund status summary for a specific team. |
| `GET` | `/api/fund/teamengagement/users/{userId}/team-fund-summaries` | Get quarterly fund status summaries for all teams a user belongs to. |
| `GET` | `/api/fund/teamengagement/users/{id}/document` | Download a document (invoice or image) attached to an application. |
| `DELETE` | `/api/fund/teamengagement/{id}` | Delete an application and all its participants (HR/Admin only). |

---

### POST /api/fund/teamengagement

Creates a new team engagement fund application. A transaction is used: application and participant records are committed together or rolled back.

**Required role:** Admin | HR | Team | EM

#### Request

```http
POST /api/fund/teamengagement
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "teamId": 12,                  // ID of the team submitting the application
  "date": "2024-08-15T00:00:00", // planned engagement date
  "description": "Q3 team lunch", // description of the engagement activity (max 255 chars)
  "venue": "Dhaka Club",          // venue of the activity (max 255 chars)
  "participants": [101, 102, 103], // array of user IDs participating in the activity
  "q1": false,                    // true if this application covers Q1
  "q2": false,                    // true if this application covers Q2
  "q3": true,                     // true if this application covers Q3
  "q4": false                     // true if this application covers Q4
}
```

#### Success Response — 201 Created

```jsonc
{
  "id": 55,                           // auto-assigned primary key
  "userId": 7,                        // ID of the user who submitted the application
  "creatorId": 7,                     // ID of the user who created the record
  "teamId": 12,                       // ID of the team
  "teamName": "Platform Team",        // display name of the team
  "description": "Q3 team lunch",     // engagement activity description
  "venue": "Dhaka Club",              // venue
  "engagementDate": "2024-08-15T00:00:00", // planned engagement date
  "participants": [
    {
      "id": 201,                      // participant record ID
      "userId": 101,                  // user ID of the participant
      "userName": "alice",            // username of the participant
      "displayName": "Alice Rahman",  // display name of the participant
      "amount": 5000.00               // allocated fund amount (fundLimit × quarters selected)
    }
  ],
  "invoiceFilename": null,            // null until claim is submitted
  "imageFileName1": null,             // null until claim is submitted
  "imageFileName2": null,             // null until claim is submitted
  "imageFileName3": null,             // null until claim is submitted
  "applicationStatusName": "Requested", // human-readable status
  "status": 1,                        // FundApplicationStatusType enum value
  "cancelReason": null,               // null until cancelled
  "rejectReason": null,               // null until rejected
  "q1": false,                        // Q1 flag
  "q2": false,                        // Q2 flag
  "q3": true,                         // Q3 flag
  "q4": false,                        // Q4 flag
  "quarters": "Q3 2024",             // computed display string
  "created": "2024-07-10T09:00:00"   // creation timestamp
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Request body is null. |
| `400 Bad Request` | All quarter flags are `false` or `null`. |
| `400 Bad Request` | A non-disbursed application already exists for this team in the current year. |
| `400 Bad Request` | One or more requested quarters have already been claimed by an existing application for the same team and year. |
| `400 Bad Request` | Participant count is below the configured minimum participation percentage of the team. |
| `400 Bad Request` | No available quarter exists in the current period. |
| `400 Bad Request` | Caller role is not Admin, HR, Team, or EM. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdminOrTeamOrEm` policy. |

---

### POST /api/fund/teamengagement/update

Updates an existing application. Only permitted when the application is in `Requested` status. Participant additions, removals, and amount adjustments are applied within a single transaction.

**Required role:** Admin | HR | Team | EM

#### Request

```http
POST /api/fund/teamengagement/update
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 55,                        // ID of the application to update
  "teamId": 12,                    // ID of the team (required, same as original)
  "date": "2024-08-20T00:00:00",   // updated engagement date
  "description": "Q3 team dinner", // updated description (max 255 chars)
  "venue": "Radisson Blu",         // updated venue (max 255 chars)
  "participants": [101, 102, 104], // updated list of participant user IDs
  "q1": false,                     // updated Q1 flag
  "q2": false,                     // updated Q2 flag
  "q3": true,                      // updated Q3 flag
  "q4": false                      // updated Q4 flag
}
```

#### Success Response — 200 OK

Returns the updated application. Same shape as the `POST` create response.

```jsonc
{
  "id": 55,                              // application ID
  "userId": 7,                           // submitting user ID
  "creatorId": 7,                        // creator user ID
  "teamId": 12,                          // team ID
  "teamName": "Platform Team",           // team display name
  "description": "Q3 team dinner",       // updated description
  "venue": "Radisson Blu",               // updated venue
  "engagementDate": "2024-08-20T00:00:00", // updated engagement date
  "participants": [
    {
      "id": 201,                         // participant record ID
      "userId": 101,                     // user ID
      "userName": "alice",               // username
      "displayName": "Alice Rahman",     // display name
      "amount": 5000.00                  // recalculated amount if quarters changed
    },
    {
      "id": 205,                         // participant record ID (newly added)
      "userId": 104,                     // user ID of newly added participant
      "userName": "dave",                // username
      "displayName": "Dave Islam",       // display name
      "amount": 5000.00                  // allocated amount
    }
  ],
  "invoiceFilename": null,               // null (no claim yet)
  "imageFileName1": null,
  "imageFileName2": null,
  "imageFileName3": null,
  "applicationStatusName": "Requested",  // unchanged — still in requested state
  "status": 1,
  "cancelReason": null,
  "rejectReason": null,
  "q1": false,
  "q2": false,
  "q3": true,
  "q4": false,
  "quarters": "Q3 2024",
  "created": "2024-07-10T09:00:00"
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Application not found. |
| `400 Bad Request` | Application is not in `Requested` status. |
| `400 Bad Request` | All quarter flags are `false` or `null`. |
| `400 Bad Request` | One or more updated quarters conflict with an existing application for the same team and year. |
| `400 Bad Request` | Updated participant count is below the minimum participation percentage. |
| `400 Bad Request` | Caller role is not Admin, HR, Team, or EM. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdminOrTeamOrEm` policy. |

---

### POST /api/fund/teamengagement/{id}/status

Updates the status of an application. Used by HR/Admin to approve, reject, or progress an application through the workflow. A reason is mandatory when the status is `Rejected` or `ClaimRejected`.

**Required role:** Admin | HR

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application whose status is being updated. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `applicationStatus` | `integer` | Yes | The new `FundApplicationStatusType` enum value to set. |
| `reason` | `string` | Conditional | Mandatory when `applicationStatus` is `Rejected` (9) or `ClaimRejected` (19). |

#### Request

```http
POST /api/fund/teamengagement/55/status?applicationStatus=5
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns the updated application. Same shape as the create response, with the updated `status` and `applicationStatusName` fields.

```jsonc
{
  "id": 55,                              // application ID
  "userId": 7,                           // submitting user ID
  "creatorId": 7,                        // creator user ID
  "teamId": 12,                          // team ID
  "teamName": "Platform Team",           // team name
  "description": "Q3 team lunch",        // description
  "venue": "Dhaka Club",                 // venue
  "engagementDate": "2024-08-15T00:00:00",
  "participants": [
    {
      "id": 201,
      "userId": 101,
      "userName": "alice",
      "displayName": "Alice Rahman",
      "amount": 5000.00
    }
  ],
  "invoiceFilename": null,
  "imageFileName1": null,
  "imageFileName2": null,
  "imageFileName3": null,
  "applicationStatusName": "Approved",   // updated status name
  "status": 5,                           // FundApplicationStatusType.Approved
  "cancelReason": null,
  "rejectReason": null,                  // populated when status is Rejected/ClaimRejected
  "q1": false,
  "q2": false,
  "q3": true,
  "q4": false,
  "quarters": "Q3 2024",
  "created": "2024-07-10T09:00:00"
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is less than 1. |
| `400 Bad Request` | Application not found. |
| `400 Bad Request` | Status is `Rejected` or `ClaimRejected` but no reason was provided. |
| `400 Bad Request` | The provided status value is unknown / not a valid `FundApplicationStatusType`. |
| `400 Bad Request` | Internal server error (null response from service). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdmin` policy. |

---

### POST /api/fund/teamengagement/{id}/claimrequest

Submits a claim request for an approved application by attaching an invoice and three image files. The files must already exist on the server in the temporary upload location before calling this endpoint. The service moves them to the permanent storage folder and updates the application status to `ClaimRequested`.

**Required role:** Admin | HR | Team | EM

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to submit the claim for. |

#### Request

```http
POST /api/fund/teamengagement/55/claimrequest
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "invoiceFileName": "tmpfile_abc123.pdf",   // temporary filename of the uploaded invoice (max 255 chars)
  "imageFileName1": "tmpfile_img1_xyz.jpg",  // temporary filename of image 1 (max 255 chars)
  "imageFileName2": "tmpfile_img2_xyz.jpg",  // temporary filename of image 2 (max 255 chars)
  "imageFileName3": "tmpfile_img3_xyz.jpg"   // temporary filename of image 3 (max 255 chars)
}
```

#### Success Response — 200 OK

Returns the updated application with permanent filenames set and status changed to `ClaimRequested`.

```jsonc
{
  "id": 55,
  "userId": 7,
  "creatorId": 7,
  "teamId": 12,
  "teamName": "Platform Team",
  "description": "Q3 team lunch",
  "venue": "Dhaka Club",
  "engagementDate": "2024-08-15T00:00:00",
  "participants": [
    {
      "id": 201,
      "userId": 101,
      "userName": "alice",
      "displayName": "Alice Rahman",
      "amount": 5000.00
    }
  ],
  "invoiceFilename": "2024_55_TeamEngagementFundInvoice_638500000000.pdf", // permanent invoice filename
  "imageFileName1": "2024_55_TeamEngagementImage_638500000001.jpg",        // permanent image 1 filename
  "imageFileName2": "2024_55_TeamEngagementImage_638500000002.jpg",        // permanent image 2 filename
  "imageFileName3": "2024_55_TeamEngagementImage_638500000003.jpg",        // permanent image 3 filename
  "applicationStatusName": "Claim Requested", // status updated to ClaimRequested
  "status": 11,                               // FundApplicationStatusType.ClaimRequested
  "cancelReason": null,
  "rejectReason": null,
  "q1": false,
  "q2": false,
  "q3": true,
  "q4": false,
  "quarters": "Q3 2024",
  "created": "2024-07-10T09:00:00"
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Request body is null. |
| `400 Bad Request` | Any of the four filename fields is null or empty. |
| `400 Bad Request` | Any of the four referenced files does not exist on the server. |
| `400 Bad Request` | Application not found with the given `id`. |
| `400 Bad Request` | `ClaimRequested` status is not configured in the database. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdminOrTeamOrEm` policy. |

---

### POST /api/fund/teamengagement/{id}/cancel

Cancels an application. Only valid when the application is in `Requested` or `Approved` status. A non-empty reason is required.

**Required role:** Admin | HR | Team | EM

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to cancel. |

#### Request

```http
POST /api/fund/teamengagement/55/cancel
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "reason": "Activity postponed to next quarter" // mandatory cancellation reason (min 2 chars)
}
```

#### Success Response — 200 OK

Returns the updated application with the cancellation reason and updated status.

```jsonc
{
  "id": 55,
  "userId": 7,
  "creatorId": 7,
  "teamId": 12,
  "teamName": "Platform Team",
  "description": "Q3 team lunch",
  "venue": "Dhaka Club",
  "engagementDate": "2024-08-15T00:00:00",
  "participants": [
    {
      "id": 201,
      "userId": 101,
      "userName": "alice",
      "displayName": "Alice Rahman",
      "amount": 5000.00
    }
  ],
  "invoiceFilename": null,
  "imageFileName1": null,
  "imageFileName2": null,
  "imageFileName3": null,
  "applicationStatusName": "Canceled",              // or "Cancel Requested" if cancelled after approval
  "status": 2,                                      // 2=Canceled (from Requested), 12=CanceledRequestedAfterApproved (from Approved)
  "cancelReason": "Activity postponed to next quarter", // reason provided by the caller
  "rejectReason": null,
  "q1": false,
  "q2": false,
  "q3": true,
  "q4": false,
  "quarters": "Q3 2024",
  "created": "2024-07-10T09:00:00"
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is less than 1. |
| `400 Bad Request` | Request body is null. |
| `400 Bad Request` | `reason` is null, empty, or whitespace. |
| `400 Bad Request` | Application not found with the given `id`. |
| `400 Bad Request` | Application is not in `Requested` or `Approved` status — cancellation is not permitted in the current state. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdminOrTeamOrEm` policy. |

---

### GET /api/fund/teamengagement/{id}

Retrieves a single application by its ID. A standard user may only retrieve their own application. Admin, HR, Team, and EM roles may retrieve any application.

**Required role:** Admin | HR | Team | EM | User

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to retrieve. |

#### Request

```http
GET /api/fund/teamengagement/55
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 55,                              // application ID
  "userId": 7,                           // submitting user ID
  "creatorId": 7,                        // creator user ID
  "teamId": 12,                          // team ID
  "teamName": "Platform Team",           // team name
  "description": "Q3 team lunch",        // activity description
  "venue": "Dhaka Club",                 // activity venue
  "engagementDate": "2024-08-15T00:00:00", // planned engagement date
  "participants": [
    {
      "id": 201,
      "userId": 101,
      "userName": "alice",
      "displayName": "Alice Rahman",
      "amount": 5000.00
    }
  ],
  "invoiceFilename": null,               // null until claim submitted
  "imageFileName1": null,
  "imageFileName2": null,
  "imageFileName3": null,
  "applicationStatusName": "Requested",  // current status name
  "status": 1,                           // current status integer
  "cancelReason": null,
  "rejectReason": null,
  "q1": false,
  "q2": false,
  "q3": true,
  "q4": false,
  "quarters": "Q3 2024",
  "created": "2024-07-10T09:00:00"
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is less than 0. |
| `400 Bad Request` | Application not found. |
| `400 Bad Request` | Logged-in user is not found or inactive. |
| `400 Bad Request` | Caller is a standard user and the application does not belong to them. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `StandardUser` policy. |

---

### GET /api/fund/teamengagement/users/{userId}

Retrieves a paginated list of applications belonging to a specific user. A standard user may only query their own `userId`. Admin, HR, Team, and EM roles may query any user.

**Required role:** Admin | HR | Team | EM | User

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose applications to retrieve. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `startDate` | `string (datetime)` | No | Filter applications created on or after this date. Defaults to January 1 of the current year. |
| `endDate` | `string (datetime)` | No | Filter applications created on or before this date. Defaults to today. |
| `pageSize` | `integer` | No | Number of results per page. Defaults to `0` (all). |
| `currentPage` | `integer` | No | 1-based page number. Defaults to `0`. |
| `applicationStatus` | `integer` | No | Filter by `FundApplicationStatusType` enum value. Omit to return all statuses. |

#### Request

```http
GET /api/fund/teamengagement/users/7?currentPage=1&pageSize=10&applicationStatus=1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns a paginated list object.

```jsonc
{
  "currentPage": 1,           // current page number
  "pageSize": 10,             // number of items per page
  "totalCount": 3,            // total number of matching applications
  "totalPages": 1,            // total number of pages
  "values": [
    {
      "id": 55,
      "userId": 7,
      "creatorId": 7,
      "teamId": 12,
      "teamName": "Platform Team",
      "description": "Q3 team lunch",
      "venue": "Dhaka Club",
      "engagementDate": "2024-08-15T00:00:00",
      "participants": [
        {
          "id": 201,
          "userId": 101,
          "userName": "alice",
          "displayName": "Alice Rahman",
          "amount": 5000.00
        }
      ],
      "invoiceFilename": null,
      "imageFileName1": null,
      "imageFileName2": null,
      "imageFileName3": null,
      "applicationStatusName": "Requested",
      "status": 1,
      "cancelReason": null,
      "rejectReason": null,
      "q1": false,
      "q2": false,
      "q3": true,
      "q4": false,
      "quarters": "Q3 2024",
      "created": "2024-07-10T09:00:00"
    }
  ]
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `userId` is less than 0. |
| `400 Bad Request` | User not found or inactive. |
| `400 Bad Request` | Caller is a standard user and `userId` does not match the caller's own ID. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `StandardUser` policy. |

---

### GET /api/fund/teamengagement

Retrieves a paginated list of all applications across all teams. Available to HR and Admin only.

**Required role:** Admin | HR

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `startDate` | `string (datetime)` | No | Filter applications created on or after this date. Defaults to January 1 of the current year. |
| `endDate` | `string (datetime)` | No | Filter applications created on or before this date. Defaults to today. |
| `pageSize` | `integer` | No | Number of results per page. Defaults to `0` (all). |
| `currentPage` | `integer` | No | 1-based page number. Defaults to `0`. |
| `applicationStatus` | `integer` | No | Filter by `FundApplicationStatusType` enum value. Omit to return all statuses. |

#### Request

```http
GET /api/fund/teamengagement?currentPage=1&pageSize=20
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Same paginated response shape as `GET /users/{userId}` above, with applications from all teams.

```jsonc
{
  "currentPage": 1,       // current page number
  "pageSize": 20,         // page size
  "totalCount": 42,       // total applications matching the filter
  "totalPages": 3,        // total pages
  "values": [
    {
      "id": 55,
      "userId": 7,
      "creatorId": 7,
      "teamId": 12,
      "teamName": "Platform Team",
      "description": "Q3 team lunch",
      "venue": "Dhaka Club",
      "engagementDate": "2024-08-15T00:00:00",
      "participants": [
        {
          "id": 201,
          "userId": 101,
          "userName": "alice",
          "displayName": "Alice Rahman",
          "amount": 5000.00
        }
      ],
      "invoiceFilename": null,
      "imageFileName1": null,
      "imageFileName2": null,
      "imageFileName3": null,
      "applicationStatusName": "Requested",
      "status": 1,
      "cancelReason": null,
      "rejectReason": null,
      "q1": false,
      "q2": false,
      "q3": true,
      "q4": false,
      "quarters": "Q3 2024",
      "created": "2024-07-10T09:00:00"
    }
  ]
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `applicationFilter` is null. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdmin` policy. |

---

### GET /api/fund/teamengagement/teams/{teamId}/team-fund-summary

Returns the quarterly fund status summary for a specific team in a given year.

**Required role:** Admin | HR | Team | EM

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `teamId` | `integer` | ID of the team to get the fund summary for. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | The calendar year to retrieve the summary for (e.g. `2024`). |

#### Request

```http
GET /api/fund/teamengagement/teams/12/team-fund-summary?year=2024
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array with one summary object per team ID requested (in this case, always a single-element array).

```jsonc
[
  {
    "teamId": 12,                // ID of the team
    "teamName": "Platform Team", // display name of the team
    "q1": "Available",           // Q1 status: Utilized | Pending | Available | Unavailable | Not Applicable
    "q2": "Available",           // Q2 status
    "q3": "Pending",             // Q3 status — an application is in progress for this quarter
    "q4": "Unavailable"          // Q4 status — not yet reached in current year
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `teamId` is less than 0. |
| `400 Bad Request` | `year` is less than 0. |
| `404 Not Found` | No fund summaries found for the specified team and year. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdminOrTeamOrEm` policy. |

---

### GET /api/fund/teamengagement/users/{userId}/team-fund-summaries

Returns quarterly fund status summaries for all teams the specified user is associated with, resolved by the user's role.

**Required role:** Admin | HR | Team | EM | User

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose team fund summaries to retrieve. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | The calendar year to retrieve summaries for. |

#### Request

```http
GET /api/fund/teamengagement/users/7/team-fund-summaries?year=2024
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of summary objects, one per team the user belongs to.

```jsonc
[
  {
    "teamId": 12,                  // team ID
    "teamName": "Platform Team",   // team name
    "q1": "Utilized",              // Q1 status
    "q2": "Available",             // Q2 status
    "q3": "Pending",               // Q3 status
    "q4": "Unavailable"            // Q4 status
  },
  {
    "teamId": 15,                  // another team the user belongs to
    "teamName": "Mobile Team",     // team name
    "q1": "Available",
    "q2": "Available",
    "q3": "Available",
    "q4": "Unavailable"
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `userId` is less than 0. |
| `400 Bad Request` | `year` is less than 0. |
| `404 Not Found` | No fund summaries found for the specified user and year. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `StandardUser` policy. |

---

### GET /api/fund/teamengagement/users/{id}/document

Downloads a document (invoice or image) associated with an application. The caller must be the owner of the documents or hold a privileged role.

**Required role:** Admin | HR | Team | EM | User

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user who owns the documents. Used for access control. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fileName` | `string` | Yes | The server-side permanent filename of the document to download (as returned in the application response). |

#### Request

```http
GET /api/fund/teamengagement/users/7/document?fileName=2024_55_TeamEngagementFundInvoice_638500000000.pdf
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns the file as a binary download with the appropriate `Content-Type` and `Content-Disposition` headers.

```http
HTTP/1.1 200 OK
Content-Type: application/pdf
Content-Disposition: attachment; filename="2024_55_TeamEngagementFundInvoice_638500000000.pdf"

<binary file content>
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | User not found or inactive. |
| `400 Bad Request` | Caller is a standard user and `id` does not match the caller's own user ID. |
| `400 Bad Request` | The `DocumentPath` configuration value is missing or empty. |
| `400 Bad Request` | File not found at the resolved path. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `StandardUser` policy. |

---

### DELETE /api/fund/teamengagement/{id}

Permanently deletes an application and all its participant records. The deletion happens in a single transaction.

**Required role:** Admin | HR

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the application to delete. |

#### Request

```http
DELETE /api/fund/teamengagement/55
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns `true` on successful deletion.

```jsonc
true // boolean confirmation of deletion
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` is less than 0. |
| `400 Bad Request` | Caller is not Admin or HR. |
| `400 Bad Request` | An error occurs during deletion (transaction rolled back). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not satisfy the `IsHrOrAdmin` policy. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                          // mirrors the HTTP status code
  "title": "A request already is in progress",            // human-readable error message
  "instance": "/api/fund/teamengagement",                 // request path where the error occurred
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
| Create application with valid data | `POST` with all required fields, no existing application for team in current year, Q3 selected, participants above threshold | `201 Created` with new application in `Requested` status |
| Create application with no quarters selected | `POST` with `q1: false, q2: false, q3: false, q4: false` | `400 Bad Request` — at least one quarter required |
| Create application with all quarter flags null | `POST` with all quarter fields omitted | `400 Bad Request` — at least one quarter required |
| Create when a pending application already exists | `POST` for a team that has a current-year application not in `Disbursed` status | `400 Bad Request` — request already in progress |
| Create when quarter already claimed | `POST` selecting Q3, but Q3 was already used in an existing application for the same team and year | `400 Bad Request` — Q3 has already been utilized |
| Create with insufficient participants | `POST` with participants below the configured minimum percentage of total team members | `400 Bad Request` — minimum participation threshold error |
| Create after all prior applications are disbursed | `POST` for a team whose current-year application is in `Disbursed` status | `201 Created` — new application allowed |
| Approve application | `POST /{id}/status?applicationStatus=5` by HR/Admin | `200 OK` — application status becomes `Approved` |
| Reject application with reason | `POST /{id}/status?applicationStatus=9&reason=Insufficient+detail` by HR/Admin | `200 OK` — status becomes `Rejected`, reason stored |
| Reject application without reason | `POST /{id}/status?applicationStatus=9` (no reason) | `400 Bad Request` — reason is mandatory |
| Submit claim with all documents | `POST /{id}/claimrequest` with valid invoice and three images | `200 OK` — status becomes `ClaimRequested`, permanent filenames set |
| Submit claim with missing invoice | `POST /{id}/claimrequest` with `invoiceFileName` empty | `400 Bad Request` — invoice file name required |
| Submit claim with non-existent image file | `POST /{id}/claimrequest` with `imageFileName2` referring to a file that does not exist | `400 Bad Request` — Image2 file doesn't exist |
| Cancel application from Requested state | `POST /{id}/cancel` with a valid reason, application in `Requested` status | `200 OK` — status becomes `Canceled` |
| Cancel application from Approved state | `POST /{id}/cancel` with a valid reason, application in `Approved` status | `200 OK` — status becomes `CanceledRequestedAfterApproved` |
| Cancel application from ClaimRequested state | `POST /{id}/cancel`, application in `ClaimRequested` status | `400 Bad Request` — cancellation not permitted in this state |
| Cancel without reason | `POST /{id}/cancel` with empty `reason` | `400 Bad Request` — reason is mandatory |
| Update application in Requested state | `POST /update` with valid body, application in `Requested` status | `200 OK` — application updated, participant list and amounts recalculated |
| Update application in Approved state | `POST /update` with valid body, application in `Approved` status | `400 Bad Request` — update only allowed in Requested state |
| Get application as owner | `GET /{id}` by the user who submitted the application | `200 OK` with the application |
| Get application as another standard user | `GET /{id}` by a different user with `User` role | `400 Bad Request` — permission denied |
| Get application as Admin | `GET /{id}` by Admin for any application | `200 OK` regardless of who owns the application |
| Get all applications as HR | `GET /api/fund/teamengagement` by HR user | `200 OK` with paginated list of all applications |
| Get all applications as Team role | `GET /api/fund/teamengagement` by Team role user | `403 Forbidden` — IsHrOrAdmin policy required |
| Get team fund summary for valid team and year | `GET /teams/12/team-fund-summary?year=2024` with existing data | `200 OK` with one summary object |
| Get team fund summary with no data | `GET /teams/99/team-fund-summary?year=2020` for a team with no applications that year | `404 Not Found` |
| Get user fund summaries | `GET /users/7/team-fund-summaries?year=2024` for a user on two teams | `200 OK` with two summary objects |
| Download document as owner | `GET /users/7/document?fileName=...` by user 7 | `200 OK` with file download |
| Download document as another standard user | `GET /users/7/document?fileName=...` by user 8 with `User` role | `400 Bad Request` — permission denied |
| Delete application as Admin | `DELETE /{id}` by Admin | `200 OK` returning `true`; application and participants removed |
| Delete application as Team role | `DELETE /{id}` by Team role user | `400 Bad Request` — Admin/HR only |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role for HR/Admin endpoint | `GET /api/fund/teamengagement` with a valid token but `Team` role | `403 Forbidden` |
