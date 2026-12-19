# User Additional Information API

## Feature Overview

Manages supplementary sales and availability metadata attached to a user. Each user may have at most one additional-information record, linked by a one-to-one relationship on `UserId`. The record captures the resource's sales pipeline status, client associations, free-text commentary, and the date from which the person is available for new assignments.

**Base path:** `/api/user-additional-information`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### UserAdditionalInformationDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the record. |
| `salesStatus` | `integer` | Yes | Numeric code representing the resource's sales pipeline stage. Maps to the `ResourceSalesStatus` enum: `0` = None, `1` = Open, `2` = In Progress, `3` = Sold, `4` = Resigned. |
| `potentialClient` | `string` | No | Name of a prospective client being pursued. Max 100 characters. |
| `internalClient` | `string` | No | Name of an internal client or project. Max 100 characters. |
| `reservedClient` | `string` | No | Name of a client for whom the resource is reserved. Max 100 characters. |
| `comment` | `string` | No | Free-text notes about the resource. No length constraint. |
| `availabilityDate` | `string (date)` | No | ISO 8601 date (`YYYY-MM-DD`) from which the resource is available. `null` means availability is unspecified. |
| `userId` | `integer` | Yes | ID of the user this record belongs to. Must reference an existing, active user. |

### UserAdditionalInformationUpsertDto (Create / Update request body)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Record ID. Ignored on create; must match the `{id}` path parameter on update. |
| `salesStatus` | `integer` | Yes | Sales pipeline status code (see `ResourceSalesStatus` enum above). |
| `potentialClient` | `string` | No | Prospective client name. Max 100 characters. |
| `internalClient` | `string` | No | Internal client or project name. Max 100 characters. |
| `reservedClient` | `string` | No | Reserved client name. Max 100 characters. |
| `comment` | `string` | No | Free-text notes. No length constraint. |
| `availabilityDate` | `string (date)` | No | ISO 8601 availability date (`YYYY-MM-DD`). `null` if unspecified. |
| `userId` | `integer` | Yes | ID of the user to associate with this record. Must reference an existing user. |

---

## Business Rules

| Rule | Details |
|---|---|
| User must exist on create | `POST` validates that the `userId` references an existing user before creating the record. If the user is not found, a `400 Bad Request` is returned. |
| Record must exist on GET | `GET /{id}` returns `400 Bad Request` if no record with the given `id` exists. The service wraps the not-found condition as a bad-request error. |
| Record must exist on update | `PUT /{id}` returns `400 Bad Request` if no record with the given `id` exists. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT` requests; a mismatch is rejected with `400 Bad Request` before reaching the service. |
| One-to-one relationship enforced at the database level | The `UserAdditionalInformation` table has a unique foreign key on `UserId`. Attempting to create a second record for the same user will fail with a `400 Bad Request` (unique constraint violation surfaced by the global exception middleware). |
| String fields have a 100-character limit | `potentialClient`, `internalClient`, and `reservedClient` are limited to 100 characters at the database level. The `comment` field has no length constraint. |
| `salesStatus` is required | Both `[Required]` validation and a database `NOT NULL` constraint enforce that `salesStatus` must be supplied. |
| `userId` is required | `[Required]` validation enforces that `userId` must be supplied in every write request. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/user-additional-information/{id}` | Retrieve a single record by its primary key. |
| `POST` | `/api/user-additional-information` | Create a new user additional information record. |
| `PUT` | `/api/user-additional-information/{id}` | Update an existing record. |

---

### GET /api/user-additional-information/{id}

Retrieves a single user additional information record by its primary key.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the record to retrieve. |

#### Request

```http
GET /api/user-additional-information/7
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 7,                              // primary key of the record
  "salesStatus": 1,                     // 0=None, 1=Open, 2=InProgress, 3=Sold, 4=Resigned
  "potentialClient": "Acme Corp",       // prospective client being pursued; null if not set
  "internalClient": "Platform Team",   // internal client or project name; null if not set
  "reservedClient": null,              // reserved client name; null if not set
  "comment": "Strong React background", // free-text notes; null if not set
  "availabilityDate": "2025-08-01",    // date from which resource is available; null if unspecified
  "userId": 42                          // ID of the user this record belongs to
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No record exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/user-additional-information

Creates a new user additional information record. The specified `userId` must reference an existing user.

#### Request

```http
POST /api/user-additional-information
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "salesStatus": 1,                     // required; 0=None, 1=Open, 2=InProgress, 3=Sold, 4=Resigned
  "potentialClient": "Acme Corp",       // optional; prospective client name; max 100 chars
  "internalClient": "Platform Team",   // optional; internal client or project name; max 100 chars
  "reservedClient": null,              // optional; reserved client name; max 100 chars
  "comment": "Strong React background", // optional; free-text notes; no length limit
  "availabilityDate": "2025-08-01",    // optional; ISO 8601 date (YYYY-MM-DD); null if unspecified
  "userId": 42                          // required; must reference an existing user
}
```

#### Success Response — 200 OK

Returns the newly created record.

```jsonc
{
  "id": 7,                              // auto-assigned primary key of the new record
  "salesStatus": 1,                     // 0=None, 1=Open, 2=InProgress, 3=Sold, 4=Resigned
  "potentialClient": "Acme Corp",       // prospective client name; null if not provided
  "internalClient": "Platform Team",   // internal client name; null if not provided
  "reservedClient": null,              // reserved client name; null if not provided
  "comment": "Strong React background", // free-text notes; null if not provided
  "availabilityDate": "2025-08-01",    // availability date; null if not provided
  "userId": 42                          // ID of the user this record belongs to
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `userId` does not reference an existing user. |
| `400 Bad Request` | A record for the given `userId` already exists (unique constraint violation). |
| `400 Bad Request` | A required field (`salesStatus`, `userId`) is missing or fails validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/user-additional-information/{id}

Updates an existing user additional information record. The `{id}` path parameter must match the `id` field in the request body.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the record to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/user-additional-information/7
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 7,                              // must match the {id} path parameter
  "salesStatus": 3,                     // required; updated sales status: 0=None, 1=Open, 2=InProgress, 3=Sold, 4=Resigned
  "potentialClient": null,             // optional; set to null to clear
  "internalClient": "Platform Team",   // optional; internal client or project name; max 100 chars
  "reservedClient": "Delta Solutions", // optional; reserved client name; max 100 chars
  "comment": "Contract signed",        // optional; free-text notes; no length limit
  "availabilityDate": null,            // optional; null to leave unspecified
  "userId": 42                          // required; user this record belongs to
}
```

#### Success Response — 200 OK

Returns the updated record.

```jsonc
{
  "id": 7,                              // primary key of the updated record
  "salesStatus": 3,                     // updated sales status value
  "potentialClient": null,             // null after being cleared
  "internalClient": "Platform Team",   // updated internal client name
  "reservedClient": "Delta Solutions", // updated reserved client name
  "comment": "Contract signed",        // updated free-text notes
  "availabilityDate": null,            // null — unspecified
  "userId": 42                          // ID of the user this record belongs to
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | No record exists with the given `id`. |
| `400 Bad Request` | A required field (`salesStatus`, `userId`) is missing or fails validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                          // mirrors the HTTP status code
  "title": "Record with id '999' was not found in the system",           // human-readable error message
  "instance": "/api/user-additional-information/999",                    // request path where the error occurred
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
| Get a record that exists | `GET /api/user-additional-information/7`, record with ID 7 exists | `200 OK` with the record |
| Get a record that does not exist | `GET /api/user-additional-information/999`, no record with ID 999 | `400 Bad Request` — record not found |
| Create a record for an existing user | `POST` with a valid `userId` that has no existing record | `200 OK` with the new record |
| Create a record for a non-existent user | `POST` with a `userId` that does not reference any user | `400 Bad Request` — user not found |
| Create a duplicate record for the same user | `POST` with a `userId` that already has a record | `400 Bad Request` — unique constraint violation |
| Create with missing `salesStatus` | `POST` without the `salesStatus` field | `400 Bad Request` — validation failure |
| Create with missing `userId` | `POST` without the `userId` field | `400 Bad Request` — validation failure |
| Create with `potentialClient` exceeding 100 characters | `POST` with a 101-character `potentialClient` value | `400 Bad Request` — database constraint violation |
| Update an existing record | `PUT /api/user-additional-information/7` with matching `"id": 7` in body | `200 OK` with the updated record |
| Update a record that does not exist | `PUT /api/user-additional-information/999` with `"id": 999` in body | `400 Bad Request` — record not found |
| URL ID and body ID mismatch | `PUT /api/user-additional-information/7` with `"id": 8` in body | `400 Bad Request` — ID mismatch |
| Update with missing `salesStatus` | `PUT` without the `salesStatus` field | `400 Bad Request` — validation failure |
| Update clears optional fields | `PUT` with `potentialClient: null`, `availabilityDate: null` | `200 OK` — optional fields set to null |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request with a valid token but a non-HR/Admin role | `403 Forbidden` |
