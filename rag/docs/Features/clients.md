# Clients API

## Feature Overview

Manages client records — the external or internal organisations that teams are engaged with. Each client can be associated with a Key Account Manager (KAM) drawn from the Management team and an Engineering Manager (EM). Clients can be linked to one or more teams, and the API exposes both a flat list and a team-enriched view.

**Base path:** `/api/Clients`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR (all write and most read endpoints) — Team | EM also allowed for `GET /api/Clients/KAM`

---

## Data Model

### ClientDto (response)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `name` | `string` | — | Client's display name. |
| `keyAccountManagerId` | `integer \| null` | — | ID of the user designated as KAM. |
| `keyAccountManager` | `UserDto \| null` | — | Resolved KAM user object (populated from the Management team). `null` if no KAM is assigned or the assigned user is not in the Management team. |
| `engineeringManager` | `UserDto \| null` | — | Resolved Engineering Manager user object. `null` if none assigned. |
| `clientType` | `integer (enum)` | — | Type of client: `1` = External, `2` = Internal. |
| `created` | `string (datetime) \| null` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime) \| null` | — | UTC timestamp of the last update. Read-only. |
| `creatorId` | `integer \| null` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string \| null` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer \| null` | — | ID of the user who last modified the record. Read-only. |
| `lastModifierName` | `string \| null` | — | Display name of the last modifier. Read-only. |

### ClientUpsertDto (request body for POST and PUT)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | No (POST) / Yes (PUT) | Must match the `{id}` path parameter on `PUT` requests. Ignored on `POST`. |
| `name` | `string` | Yes | Client's display name. Maximum 100 characters. |
| `keyAccountManagerId` | `integer \| null` | No | ID of the KAM to associate; `null` to leave unassigned. |
| `engineeringManagerId` | `integer \| null` | No | ID of the Engineering Manager to associate; `null` to leave unassigned. |
| `clientType` | `integer (enum)` | Yes | `1` = External, `2` = Internal. |

### UserDto (nested in ClientDto)

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | User's primary key. |
| `name` | `string` | User's full name. |
| `displayName` | `string` | User's display name. |
| `attSysUserId` | `integer` | Attendance system user ID. |
| `email` | `string` | User's email address. |
| `role` | `integer (enum)` | User's role. |
| `joiningDate` | `string (datetime) \| null` | Date the user joined. |
| `lastWorkingDate` | `string (datetime) \| null` | Last working date, if applicable. |
| `isActive` | `boolean` | Whether the user is currently active. |
| `clientEmail` | `string` | Client-facing email address. |
| `hideEmail` | `boolean` | Whether the email is hidden from non-admin views. |
| `isSetLeaveBalanceToZero` | `boolean` | Whether leave balance is zeroed out for this user. |
| `isRemoteWorkDisabled` | `boolean \| null` | Whether remote work is disabled for this user. |
| `departmentId` | `integer \| null` | ID of the user's department. |

### EnumDto (response for `GET /api/Clients/Types`)

| Field | Type | Description |
|---|---|---|
| `value` | `integer` | Numeric enum value (`1` = External, `2` = Internal). |
| `name` | `string` | Display name (e.g. `"External"`, `"Internal"`). |

---

## Business Rules

| Rule | Details |
|---|---|
| KAM must be a Management team member | `GET /api/Clients/KAM` returns only users who are current members of the team named exactly `"Management"`. If no such team exists, an empty list is returned. |
| KAM resolution on client responses | After loading clients, the service resolves `KeyAccountManager` by matching `KeyAccountManagerId` against the Management team member list. If the assigned user is not in that list (e.g. they left the Management team), `keyAccountManager` will be `null` in the response even though `keyAccountManagerId` is non-null. |
| Clients are returned alphabetically on GET all | `GET /api/Clients` sorts clients by `Name` ascending before returning. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT` requests. |
| Delete is a hard delete | Calling `DELETE /api/Clients/{id}` removes the record permanently from the database; clients do not use soft-delete. |
| Client name is required and capped at 100 characters | The domain model enforces `[Required]` and `[MaxLength(100)]` on `Name`. |
| ClientType is required | Both the domain model and the upsert DTO enforce `[Required]` on `ClientType`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/Clients/KAM` | Retrieve all users who are members of the Management team (KAM candidates). |
| `GET` | `/api/Clients` | Retrieve all clients, sorted by name. |
| `GET` | `/api/Clients/Types` | Retrieve all client type enum values. |
| `GET` | `/api/Clients/Teams` | Retrieve all clients with their associated teams. |
| `GET` | `/api/Clients/{id}` | Retrieve a single client by ID. |
| `POST` | `/api/Clients` | Create a new client. |
| `PUT` | `/api/Clients/{id}` | Update an existing client. |
| `DELETE` | `/api/Clients/{id}` | Delete a client. |

---

### GET /api/Clients/KAM

Returns all users who are currently active members of the team named `"Management"`. These are the users eligible to be assigned as Key Account Managers on a client record.

#### Request

```http
GET /api/Clients/KAM
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of user objects. Empty array `[]` if no Management team exists or it has no members.

```jsonc
[
  {
    "id": 5,                             // user's primary key
    "name": "Alice Johnson",             // user's full name
    "displayName": "Alice J.",           // user's display name
    "attSysUserId": 101,                 // attendance system user ID
    "email": "alice@example.com",        // user's email address
    "role": 1,                           // numeric role value (e.g. 1 = Admin)
    "joiningDate": "2019-03-01T00:00:00Z", // date the user joined the organisation
    "lastWorkingDate": null,             // last working date; null if still active
    "isActive": true,                    // true = user is currently active
    "clientEmail": "",                   // client-facing email, empty if not set
    "hideEmail": false,                  // false = email is visible to other roles
    "isSetLeaveBalanceToZero": false,    // false = leave balance is not zeroed
    "isRemoteWorkDisabled": null,        // null = remote work policy not overridden
    "departmentId": 2,                   // ID of the user's department
    "created": "2019-03-01T09:00:00Z",  // UTC timestamp of user record creation
    "lastModified": null,               // UTC timestamp of last update; null if never modified
    "creatorId": 1,                     // ID of the user who created this user record
    "creatorName": "Admin",             // display name of the creator
    "lastModifierId": null,             // ID of the last modifier; null if never modified
    "lastModifierName": null            // display name of the last modifier; null if never modified
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not hold Admin, HR, Team, or EM role. |

---

### GET /api/Clients

Returns all clients sorted alphabetically by name, with KAM resolved from the Management team.

#### Request

```http
GET /api/Clients
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no clients exist.

```jsonc
[
  {
    "id": 1,                            // client's primary key
    "name": "Acme Corp",                // client's display name (sorted A–Z)
    "keyAccountManagerId": 5,           // ID of the assigned KAM; null if none
    "keyAccountManager": {              // resolved KAM user; null if not in Management team
      "id": 5,
      "name": "Alice Johnson",
      "displayName": "Alice J.",
      "attSysUserId": 101,
      "email": "alice@example.com",
      "role": 1,
      "joiningDate": "2019-03-01T00:00:00Z",
      "lastWorkingDate": null,
      "isActive": true,
      "clientEmail": "",
      "hideEmail": false,
      "isSetLeaveBalanceToZero": false,
      "isRemoteWorkDisabled": null,
      "departmentId": 2,
      "created": "2019-03-01T09:00:00Z",
      "lastModified": null,
      "creatorId": 1,
      "creatorName": "Admin",
      "lastModifierId": null,
      "lastModifierName": null
    },
    "engineeringManager": null,         // resolved EM user object; null if none assigned
    "clientType": 1,                    // 1 = External, 2 = Internal
    "created": "2023-01-20T10:00:00Z",  // UTC timestamp of record creation
    "lastModified": null,               // UTC timestamp of last update; null if never updated
    "creatorId": 1,                     // ID of the user who created this record
    "creatorName": "Admin",             // display name of the creator
    "lastModifierId": null,             // ID of the last modifier; null if never updated
    "lastModifierName": null            // display name of the last modifier; null if never updated
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Clients/Types

Returns all possible client type enum values for use in dropdowns and form population. This is a synchronous operation; no database query is made.

#### Request

```http
GET /api/Clients/Types
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "value": 1,         // numeric enum value for External
    "name": "External"  // display name of the client type
  },
  {
    "value": 2,         // numeric enum value for Internal
    "name": "Internal"  // display name of the client type
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Clients/Teams

Returns all clients with their associated teams included. KAM is resolved from the Management team. Results are not sorted.

#### Request

```http
GET /api/Clients/Teams
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of client objects. The response shape is identical to `GET /api/Clients` but each client's team associations are loaded on the domain side before mapping.

```jsonc
[
  {
    "id": 1,                            // client's primary key
    "name": "Acme Corp",                // client's display name
    "keyAccountManagerId": 5,           // ID of the assigned KAM; null if none
    "keyAccountManager": {              // resolved KAM user; null if not in Management team
      "id": 5,
      "name": "Alice Johnson",
      "displayName": "Alice J.",
      "attSysUserId": 101,
      "email": "alice@example.com",
      "role": 1,
      "joiningDate": "2019-03-01T00:00:00Z",
      "lastWorkingDate": null,
      "isActive": true,
      "clientEmail": "",
      "hideEmail": false,
      "isSetLeaveBalanceToZero": false,
      "isRemoteWorkDisabled": null,
      "departmentId": 2,
      "created": "2019-03-01T09:00:00Z",
      "lastModified": null,
      "creatorId": 1,
      "creatorName": "Admin",
      "lastModifierId": null,
      "lastModifierName": null
    },
    "engineeringManager": null,         // resolved EM user object; null if none assigned
    "clientType": 1,                    // 1 = External, 2 = Internal
    "created": "2023-01-20T10:00:00Z",  // UTC timestamp of record creation
    "lastModified": null,               // UTC timestamp of last update; null if never updated
    "creatorId": 1,                     // ID of the user who created this record
    "creatorName": "Admin",             // display name of the creator
    "lastModifierId": null,             // ID of the last modifier; null if never updated
    "lastModifierName": null            // display name of the last modifier; null if never updated
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Clients/{id}

Retrieves a single client by its primary key. The KAM is resolved from the Management team.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the client to retrieve. |

#### Request

```http
GET /api/Clients/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                            // client's primary key
  "name": "Acme Corp",                // client's display name
  "keyAccountManagerId": 5,           // ID of the assigned KAM; null if none
  "keyAccountManager": {              // resolved KAM user; null if not in Management team
    "id": 5,
    "name": "Alice Johnson",
    "displayName": "Alice J.",
    "attSysUserId": 101,
    "email": "alice@example.com",
    "role": 1,
    "joiningDate": "2019-03-01T00:00:00Z",
    "lastWorkingDate": null,
    "isActive": true,
    "clientEmail": "",
    "hideEmail": false,
    "isSetLeaveBalanceToZero": false,
    "isRemoteWorkDisabled": null,
    "departmentId": 2,
    "created": "2019-03-01T09:00:00Z",
    "lastModified": null,
    "creatorId": 1,
    "creatorName": "Admin",
    "lastModifierId": null,
    "lastModifierName": null
  },
  "engineeringManager": null,         // resolved EM user object; null if none assigned
  "clientType": 1,                    // 1 = External, 2 = Internal
  "created": "2023-01-20T10:00:00Z",  // UTC timestamp of record creation
  "lastModified": null,               // UTC timestamp of last update; null if never updated
  "creatorId": 1,                     // ID of the user who created this record
  "creatorName": "Admin",             // display name of the creator
  "lastModifierId": null,             // ID of the last modifier; null if never updated
  "lastModifierName": null            // display name of the last modifier; null if never updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No client exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/Clients

Creates a new client record.

#### Request

```http
POST /api/Clients
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "Acme Corp",         // required; client's display name, max 100 characters
  "keyAccountManagerId": 5,    // optional; ID of the KAM; null or omit to leave unassigned
  "engineeringManagerId": 12,  // optional; ID of the Engineering Manager; null or omit to leave unassigned
  "clientType": 1              // required; 1 = External, 2 = Internal
}
```

#### Success Response — 201 Created

Returns the created client. A `Location` header points to the new resource at `/api/Clients/{id}`.

```jsonc
{
  "id": 3,                            // auto-assigned primary key of the new record
  "name": "Acme Corp",                // client's display name as stored
  "keyAccountManagerId": 5,           // ID of the assigned KAM; null if not provided
  "keyAccountManager": {              // resolved KAM user; null if KAM not in Management team
    "id": 5,
    "name": "Alice Johnson",
    "displayName": "Alice J.",
    "attSysUserId": 101,
    "email": "alice@example.com",
    "role": 1,
    "joiningDate": "2019-03-01T00:00:00Z",
    "lastWorkingDate": null,
    "isActive": true,
    "clientEmail": "",
    "hideEmail": false,
    "isSetLeaveBalanceToZero": false,
    "isRemoteWorkDisabled": null,
    "departmentId": 2,
    "created": "2019-03-01T09:00:00Z",
    "lastModified": null,
    "creatorId": 1,
    "creatorName": "Admin",
    "lastModifierId": null,
    "lastModifierName": null
  },
  "engineeringManager": null,         // resolved EM; null if engineeringManagerId not provided
  "clientType": 1,                    // 1 = External, 2 = Internal
  "created": "2026-06-10T08:00:00Z",  // UTC timestamp of creation
  "lastModified": null,               // null on initial creation
  "creatorId": 1,                     // ID of the authenticated user who made this request
  "creatorName": "Admin",             // display name of the creator
  "lastModifierId": null,             // null on initial creation
  "lastModifierName": null            // null on initial creation
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `name` is missing or null. |
| `400 Bad Request` | `clientType` is missing or not a valid enum value. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/Clients/{id}

Updates an existing client record.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the client to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/Clients/3
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 3,                     // must match the {id} path parameter
  "name": "Acme Corporation",  // required; updated client name, max 100 characters
  "keyAccountManagerId": 5,    // optional; updated KAM ID; null to remove assignment
  "engineeringManagerId": 12,  // optional; updated EM ID; null to remove assignment
  "clientType": 2              // required; 1 = External, 2 = Internal
}
```

#### Success Response — 200 OK

Returns the updated client, including the freshly resolved KAM.

```jsonc
{
  "id": 3,                                   // primary key of the updated record
  "name": "Acme Corporation",                // updated client name
  "keyAccountManagerId": 5,                  // ID of the assigned KAM; null if removed
  "keyAccountManager": {                     // resolved KAM; null if not in Management team
    "id": 5,
    "name": "Alice Johnson",
    "displayName": "Alice J.",
    "attSysUserId": 101,
    "email": "alice@example.com",
    "role": 1,
    "joiningDate": "2019-03-01T00:00:00Z",
    "lastWorkingDate": null,
    "isActive": true,
    "clientEmail": "",
    "hideEmail": false,
    "isSetLeaveBalanceToZero": false,
    "isRemoteWorkDisabled": null,
    "departmentId": 2,
    "created": "2019-03-01T09:00:00Z",
    "lastModified": null,
    "creatorId": 1,
    "creatorName": "Admin",
    "lastModifierId": null,
    "lastModifierName": null
  },
  "engineeringManager": null,                // resolved EM; null if engineeringManagerId removed
  "clientType": 2,                           // updated client type
  "created": "2026-06-10T08:00:00Z",         // UTC timestamp of original creation; unchanged
  "lastModified": "2026-06-10T09:30:00Z",    // UTC timestamp of this update
  "creatorId": 1,                            // ID of the original creator; unchanged
  "creatorName": "Admin",                    // display name of the original creator; unchanged
  "lastModifierId": 1,                       // ID of the user who performed this update
  "lastModifierName": "Admin"                // display name of the user who performed this update
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `name` is missing or null. |
| `400 Bad Request` | `clientType` is missing or not a valid enum value. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/Clients/{id}

Permanently deletes a client record.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the client to delete. |

#### Request

```http
DELETE /api/Clients/3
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
  "status": 400,                             // mirrors the HTTP status code
  "title": "The value in request and body does not match", // human-readable error message
  "instance": "/api/Clients/3",              // request path where the error occurred
  "detail": "..."                            // stack trace; only present in development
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
| Get KAMs when Management team has members | `GET /api/Clients/KAM`, Management team exists with active members | `200 OK` with array of user objects |
| Get KAMs when no Management team exists | `GET /api/Clients/KAM`, no team named "Management" in the system | `200 OK` with empty array `[]` |
| Get KAMs as Team or EM role | `GET /api/Clients/KAM` with Team or EM role JWT | `200 OK` — this endpoint is accessible to those roles |
| Get KAMs as standard User role | `GET /api/Clients/KAM` with User role JWT | `403 Forbidden` |
| Get all clients when records exist | `GET /api/Clients`, multiple clients in DB | `200 OK` with array sorted alphabetically by name |
| Get all clients when none exist | `GET /api/Clients`, empty clients table | `200 OK` with empty array `[]` |
| KAM not in Management team | `GET /api/Clients`, client has `keyAccountManagerId` set but user left the Management team | `200 OK` — `keyAccountManager` is `null`, `keyAccountManagerId` still has the value |
| Get client types | `GET /api/Clients/Types` | `200 OK` with `[{value:1, name:"External"}, {value:2, name:"Internal"}]` |
| Get clients with teams | `GET /api/Clients/Teams`, clients have associated teams | `200 OK` with clients including team data loaded |
| Get client by existing ID | `GET /api/Clients/1`, record with ID 1 exists | `200 OK` with the client record |
| Get client by non-existent ID | `GET /api/Clients/999`, no record with ID 999 | `404 Not Found` |
| Create client with valid data | `POST` with `name`, valid `clientType`, optional KAM/EM IDs | `201 Created` with `Location` header and the new record |
| Create client without name | `POST` with `name` omitted or null | `400 Bad Request` — name is required |
| Create client without clientType | `POST` with `clientType` omitted | `400 Bad Request` — clientType is required |
| Create client with KAM not in Management team | `POST` with a valid `keyAccountManagerId` whose user is not in the Management team | `201 Created` — `keyAccountManager` resolves to `null` in the response but record is saved |
| Update client with matching IDs | `PUT /api/Clients/1` with `"id": 1` in body | `200 OK` with updated record |
| Update client with mismatched IDs | `PUT /api/Clients/1` with `"id": 2` in body | `400 Bad Request` — ID mismatch |
| Delete an existing client | `DELETE /api/Clients/1`, record exists | `204 No Content` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role on write endpoint | `POST`/`PUT`/`DELETE` with a valid JWT but Team or EM role | `403 Forbidden` |
| Insufficient role on read endpoint (non-KAM) | `GET /api/Clients` with a User role JWT | `403 Forbidden` |
