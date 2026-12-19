# Team History API

## Feature Overview

Manages the history of a user's team assignments. Each record captures when a user joined and left a team, along with their billing designation, allocation percentage, and who bears the cost of their time. This data is used across the system to determine current team memberships, resolve Engineering Manager assignments, and feed leave and resource statistics.

**Base path:** `/api`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### TeamHistoryDto (response)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `userId` | `integer` | — | ID of the user who is assigned to the team. |
| `userName` | `string` | — | Display name of the assigned user. |
| `teamId` | `integer` | — | ID of the team the user is assigned to. |
| `teamName` | `string` | — | Display name of the team. |
| `fromDate` | `string (datetime)` | — | Date the assignment began. `null` means no recorded start date. |
| `toDate` | `string (datetime)` | — | Date the assignment ended. `null` means the assignment is still active. |
| `billingDesignation` | `integer (enum)` | — | The user's billing-level designation within the team. See enum table below. `null` if not set. |
| `allocationPercentage` | `integer` | — | Percentage of the user's time allocated to this team (0–100). `null` if not set. |
| `billableTo` | `integer (enum)` | — | Who bears the cost of this user's time. See enum table below. `null` if not set. |
| `created` | `string (datetime)` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update. `null` if never updated. Read-only. |
| `creatorId` | `integer` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the record. `null` if never updated. Read-only. |
| `lastModifierName` | `string` | — | Display name of the last modifier. `null` if never updated. Read-only. |

### TeamHistoryUpsertDto (request body for POST and PUT)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | PUT only | Primary key. Must match the `{id}` path parameter on `PUT`. Ignored on `POST`. |
| `userId` | `integer` | Yes | ID of the user being assigned. Must reference an existing user. |
| `teamId` | `integer` | Yes | ID of the team being assigned to. Must reference an existing team. |
| `fromDate` | `string (datetime)` | Yes | Start date of the assignment. Required on both create and update. |
| `toDate` | `string (datetime)` | No | End date of the assignment. Must be `>=` `fromDate` if provided. Required when the team is inactive. |
| `billingDesignation` | `integer (enum)` | No | Billing-level designation. See enum table below. |
| `allocationPercentage` | `integer` | No | Percentage of time allocated to this team (0–100). |
| `billableTo` | `integer (enum)` | No | Who bears the cost. See enum table below. |

### BillingDesignation enum

| Value | Name |
|---|---|
| `0` | Trainee |
| `1` | Junior |
| `2` | Senior |
| `3` | Lead |
| `4` | Coach |
| `6` | Engineering Manager (EM) |

### BillableTo enum

| Value | Name |
|---|---|
| `0` | Customer |
| `1` | Cefalo |

---

## Business Rules

| Rule | Details |
|---|---|
| `fromDate` is required | Both create and update operations throw `400 Bad Request` if `fromDate` is not supplied. |
| `toDate` must be `>=` `fromDate` | Enforced by the `[DateMoreThan]` validation attribute on the DTO. Returns `400 Bad Request` if violated. |
| `userId` must be valid | The user must exist. Returns `400 Bad Request` with "Invalid User Id" if not found. |
| `teamId` must be valid | The team must exist. Returns `400 Bad Request` with "Invalid Team Id" if not found. |
| Inactive team requires a `toDate` | If the referenced team is not active, `toDate` must be provided. Throws `400 Bad Request`: "To Date of inactive teams can not be null". |
| No open-ended duplicate team entry | If the user already has an active (open or future-ending) entry for the same team, a new entry or an update to that entry is only allowed if the incoming `toDate` is in the past (i.e. `< today`). Throws `400 Bad Request`: "To Date of multiple entries for same team can not be empty OR greater than or equal today". |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT`. Returns `400 Bad Request` if they differ. |
| Delete proceeds unconditionally | The service fetches the record before deleting but does not prevent deletion based on any business state. Returns `204 No Content` regardless of whether the record existed (repository's `RemoveAsync` is called even if `GetByIdAsync` returns null). |
| Get by user ID returns `404` when null | If the repository returns `null` for a `userId` lookup, the controller returns `404 Not Found`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/TeamHistory` | Retrieve all team history records. |
| `GET` | `/api/TeamHistory/{id}` | Retrieve a single team history record by ID. |
| `GET` | `/api/Users/{userId}/TeamHistory` | Retrieve all team history records for a specific user. |
| `POST` | `/api/TeamHistory` | Create a new team history record. |
| `PUT` | `/api/TeamHistory/{id}` | Update an existing team history record. |
| `DELETE` | `/api/TeamHistory/{id}` | Delete a team history record. |

---

### GET /api/TeamHistory

Returns all team history records across all users and teams.

#### Request

```http
GET /api/TeamHistory
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no records exist.

```jsonc
[
  {
    "id": 1,                              // primary key of the record
    "userId": 10,                         // ID of the assigned user
    "userName": "Alice Rahman",           // display name of the assigned user
    "teamId": 3,                          // ID of the team
    "teamName": "Team Alpha",             // display name of the team
    "fromDate": "2023-01-15T00:00:00",   // date the assignment started
    "toDate": null,                       // null = assignment is still active
    "billingDesignation": 2,             // Senior (see BillingDesignation enum)
    "allocationPercentage": 100,         // 100% of user's time on this team
    "billableTo": 0,                     // Customer (see BillableTo enum)
    "created": "2023-01-15T08:30:00Z",  // UTC timestamp of record creation
    "lastModified": null,               // null = never updated
    "creatorId": 5,                     // ID of the user who created this record
    "creatorName": "Bob Admin",         // display name of the creator
    "lastModifierId": null,             // null = never updated
    "lastModifierName": null            // null = never updated
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/TeamHistory/{id}

Retrieves a single team history record by its primary key.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the team history record to retrieve. |

#### Request

```http
GET /api/TeamHistory/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                              // primary key of the record
  "userId": 10,                         // ID of the assigned user
  "userName": "Alice Rahman",           // display name of the assigned user
  "teamId": 3,                          // ID of the team
  "teamName": "Team Alpha",             // display name of the team
  "fromDate": "2023-01-15T00:00:00",   // date the assignment started
  "toDate": null,                       // null = assignment is still active
  "billingDesignation": 2,             // Senior (see BillingDesignation enum)
  "allocationPercentage": 100,         // 100% of user's time on this team
  "billableTo": 0,                     // Customer (see BillableTo enum)
  "created": "2023-01-15T08:30:00Z",  // UTC timestamp of record creation
  "lastModified": null,               // null = never updated
  "creatorId": 5,                     // ID of the user who created this record
  "creatorName": "Bob Admin",         // display name of the creator
  "lastModifierId": null,             // null = never updated
  "lastModifierName": null            // null = never updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No record exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{userId}/TeamHistory

Retrieves all team history records for the specified user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose team history to retrieve. |

#### Request

```http
GET /api/Users/10/TeamHistory
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of team history records for the user. Empty array `[]` if the user has no team assignments.

```jsonc
[
  {
    "id": 1,                              // primary key of the record
    "userId": 10,                         // ID of the user (matches path parameter)
    "userName": "Alice Rahman",           // display name of the user
    "teamId": 3,                          // ID of the team
    "teamName": "Team Alpha",             // display name of the team
    "fromDate": "2023-01-15T00:00:00",   // date the assignment started
    "toDate": null,                       // null = assignment is still active
    "billingDesignation": 2,             // Senior (see BillingDesignation enum)
    "allocationPercentage": 100,         // 100% of user's time on this team
    "billableTo": 0,                     // Customer (see BillableTo enum)
    "created": "2023-01-15T08:30:00Z",  // UTC timestamp of record creation
    "lastModified": null,               // null = never updated
    "creatorId": 5,                     // ID of the user who created this record
    "creatorName": "Bob Admin",         // display name of the creator
    "lastModifierId": null,             // null = never updated
    "lastModifierName": null            // null = never updated
  },
  {
    "id": 4,                              // primary key of a second record for the same user
    "userId": 10,                         // same user
    "teamId": 7,                          // a different team
    "teamName": "Team Beta",             // display name of the second team
    "fromDate": "2022-06-01T00:00:00",  // start of the earlier assignment
    "toDate": "2022-12-31T00:00:00",    // assignment ended on this date
    "billingDesignation": 1,            // Junior
    "allocationPercentage": 50,         // 50% allocation
    "billableTo": 1,                    // Cefalo
    "created": "2022-06-01T09:00:00Z", // UTC creation timestamp
    "lastModified": null,
    "creatorId": 5,
    "creatorName": "Bob Admin",
    "lastModifierId": null,
    "lastModifierName": null
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | The service returned `null` for the given `userId` (e.g. no records found and repository returns null). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/TeamHistory

Creates a new team history record assigning a user to a team.

#### Request

```http
POST /api/TeamHistory
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 10,                        // ID of the user to assign; must reference an existing user
  "teamId": 3,                         // ID of the team to assign the user to; must reference an existing team
  "fromDate": "2024-03-01T00:00:00",  // start date of the assignment; required
  "toDate": null,                      // end date; null = open-ended; required if team is inactive
  "billingDesignation": 2,            // optional; billing level (see BillingDesignation enum)
  "allocationPercentage": 100,        // optional; percentage of time on this team (0–100)
  "billableTo": 0                     // optional; who bears the cost (see BillableTo enum)
}
```

#### Success Response — 201 Created

Returns the created record. A `Location` header points to `/api/TeamHistory/{id}`.

```jsonc
{
  "id": 12,                             // auto-assigned primary key of the new record
  "userId": 10,                         // ID of the assigned user
  "userName": "Alice Rahman",           // display name of the assigned user
  "teamId": 3,                          // ID of the team
  "teamName": "Team Alpha",             // display name of the team
  "fromDate": "2024-03-01T00:00:00",   // assignment start date as provided
  "toDate": null,                       // null = open-ended assignment
  "billingDesignation": 2,             // Senior
  "allocationPercentage": 100,         // full allocation
  "billableTo": 0,                     // Customer
  "created": "2024-03-01T07:00:00Z",  // UTC timestamp of record creation
  "lastModified": null,               // null = not yet updated
  "creatorId": 5,                     // ID of the authenticated user who created this record
  "creatorName": "Bob Admin",         // display name of the creator
  "lastModifierId": null,             // null = not yet updated
  "lastModifierName": null            // null = not yet updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `fromDate` is not provided. |
| `400 Bad Request` | `toDate` is provided and is less than `fromDate`. |
| `400 Bad Request` | `userId` does not reference an existing user ("Invalid User Id"). |
| `400 Bad Request` | `teamId` does not reference an existing team ("Invalid Team Id"). |
| `400 Bad Request` | The referenced team is inactive and `toDate` is `null`. |
| `400 Bad Request` | User already has an open or future-ending entry for the same team, and the new `toDate` is `null` or `>= today`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/TeamHistory/{id}

Updates an existing team history record.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the team history record to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/TeamHistory/12
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 12,                            // must match the {id} path parameter
  "userId": 10,                        // ID of the user; must reference an existing user
  "teamId": 3,                         // ID of the team; must reference an existing team
  "fromDate": "2024-03-01T00:00:00",  // start date; required
  "toDate": "2024-06-30T00:00:00",    // updated end date; required if team is inactive
  "billingDesignation": 3,            // updated billing level (Lead)
  "allocationPercentage": 80,         // updated allocation percentage
  "billableTo": 0                     // who bears the cost
}
```

#### Success Response — 200 OK

Returns the updated record.

```jsonc
{
  "id": 12,                                    // primary key of the updated record
  "userId": 10,                                // ID of the assigned user
  "userName": "Alice Rahman",                  // display name of the assigned user
  "teamId": 3,                                 // ID of the team
  "teamName": "Team Alpha",                    // display name of the team
  "fromDate": "2024-03-01T00:00:00",          // start date unchanged
  "toDate": "2024-06-30T00:00:00",            // updated end date
  "billingDesignation": 3,                    // Lead
  "allocationPercentage": 80,                 // updated allocation
  "billableTo": 0,                            // Customer
  "created": "2024-03-01T07:00:00Z",         // original creation timestamp; unchanged
  "lastModified": "2024-05-10T10:00:00Z",    // UTC timestamp of this update
  "creatorId": 5,                            // original creator; unchanged
  "creatorName": "Bob Admin",                // display name of original creator
  "lastModifierId": 5,                       // ID of the authenticated user who performed this update
  "lastModifierName": "Bob Admin"            // display name of the user who performed this update
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `fromDate` is not provided. |
| `400 Bad Request` | `toDate` is provided and is less than `fromDate`. |
| `400 Bad Request` | `userId` does not reference an existing user ("Invalid User Id"). |
| `400 Bad Request` | `teamId` does not reference an existing team ("Invalid Team Id"). |
| `400 Bad Request` | The referenced team is inactive and `toDate` is `null`. |
| `400 Bad Request` | Another open or future-ending entry for the same user+team exists, and the updated `toDate` is `null` or `>= today`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/TeamHistory/{id}

Deletes a team history record.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the team history record to delete. |

#### Request

```http
DELETE /api/TeamHistory/12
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

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                  // mirrors the HTTP status code
  "title": "From Date is required when adding a Team.",          // human-readable error message
  "instance": "/api/TeamHistory",                                // request path where the error occurred
  "detail": "..."                                                // stack trace; only present in development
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
| Get all records when records exist | `GET /api/TeamHistory` | `200 OK` with array of all records |
| Get all records when table is empty | `GET /api/TeamHistory`, empty table | `200 OK` with empty array `[]` |
| Get record by valid ID | `GET /api/TeamHistory/1`, record with ID 1 exists | `200 OK` with the matching record |
| Get record by non-existent ID | `GET /api/TeamHistory/999`, no such record | `404 Not Found` |
| Get records by valid user ID | `GET /api/Users/10/TeamHistory`, user has assignments | `200 OK` with array for that user |
| Get records by user ID with no assignments | `GET /api/Users/10/TeamHistory`, user exists but repository returns null | `404 Not Found` |
| Create a valid open-ended assignment | `POST` with valid `userId`, `teamId`, `fromDate`, `toDate: null`, active team | `201 Created` with new record |
| Create without `fromDate` | `POST` body omits `fromDate` | `400 Bad Request` — from date required |
| Create with `toDate` before `fromDate` | `POST` with `fromDate: 2024-06-01`, `toDate: 2024-05-01` | `400 Bad Request` — date validation failure |
| Create with invalid `userId` | `POST` with a `userId` that does not exist | `400 Bad Request` — "Invalid User Id" |
| Create with invalid `teamId` | `POST` with a `teamId` that does not exist | `400 Bad Request` — "Invalid Team Id" |
| Create assignment to inactive team without `toDate` | `POST` with an inactive `teamId`, `toDate: null` | `400 Bad Request` — inactive team requires to date |
| Create when open assignment already exists for same user+team | `POST` with same `userId`+`teamId`, existing record has `toDate: null` | `400 Bad Request` — duplicate active entry |
| Create second entry for same user+team with past `toDate` | `POST` with same `userId`+`teamId`, `toDate` set to a past date | `201 Created` |
| Update with matching IDs | `PUT /api/TeamHistory/12` with `"id": 12` in body | `200 OK` with updated record |
| Update with mismatched IDs | `PUT /api/TeamHistory/12` with `"id": 5` in body | `400 Bad Request` — ID mismatch |
| Update without `fromDate` | `PUT` body omits `fromDate` | `400 Bad Request` — from date required |
| Update to close an active assignment | `PUT` with a past `toDate` on the currently active record for the same user+team | `200 OK` — assignment is closed |
| Delete an existing record | `DELETE /api/TeamHistory/12`, record exists | `204 No Content` |
| Delete a non-existent record | `DELETE /api/TeamHistory/999`, no such record | `204 No Content` (delete proceeds via repository regardless) |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Valid token but user is not HR or Admin | `403 Forbidden` |
