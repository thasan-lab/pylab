# Office Timings API

## Feature Overview

Manages office timing configurations used to define working hours, grace periods, and lunch durations. One configuration can be designated as the system-wide default, which the system falls back to when no date-bound timing applies.

**Base path:** `/Api/OfficeTimings`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### OfficeTimingDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `isDefaultOfficeTiming` | `boolean` | Yes | Marks this record as the system-wide default timing. Only one default may exist at a time. |
| `startDate` | `string (date)` | No | ISO 8601 date (`YYYY-MM-DD`). Effective start of this timing window. `null` means no lower bound. |
| `endDate` | `string (date)` | No | ISO 8601 date (`YYYY-MM-DD`). Effective end of this timing window. `null` means no upper bound. |
| `officeStartTime` | `string (time)` | Yes | Time-of-day the office opens (e.g. `"09:00:00"`). Serialized as `hh:mm:ss`. |
| `officeStartGraceHour` | `number (decimal)` | Yes | Number of hours after `officeStartTime` before a check-in is considered late (e.g. `0.5` = 30 minutes). |
| `officeHour` | `number (decimal)` | Yes | Total required working hours per day, excluding lunch (e.g. `8.0`). |
| `lunchHour` | `number (decimal)` | Yes | Duration of the lunch break in hours (e.g. `1.0`). |
| `created` | `string (datetime)` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update. Read-only. |
| `creatorId` | `integer` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the record. Read-only. |
| `lastModifierName` | `string` | — | Display name of the last modifier. Read-only. |

---

## Business Rules

| Rule | Details |
|---|---|
| Only one default may exist | Only one record can have `isDefaultOfficeTiming = true` at any time. Creating or updating a record to be the default fails if another default already exists. |
| Updating the existing default is allowed | A record that is already the default can be updated without triggering the duplicate-default check. |
| The default cannot be deleted | Attempting to delete the default timing returns `400 Bad Request`. |
| Non-existent records cannot be deleted | Attempting to delete a record that does not exist returns `412 Precondition Failed`. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT` requests. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/Api/OfficeTimings` | Create a new office timing configuration. |
| `PUT` | `/Api/OfficeTimings/{id}` | Update an existing office timing configuration. |
| `GET` | `/Api/OfficeTimings/{id}` | Retrieve a single office timing by ID. |
| `GET` | `/Api/OfficeTimings` | Retrieve all office timing configurations. |
| `DELETE` | `/Api/OfficeTimings/{id}` | Delete an office timing configuration. |

---

### POST /Api/OfficeTimings

Creates a new office timing configuration.

#### Request

```http
POST /Api/OfficeTimings
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "isDefaultOfficeTiming": true,  // true = system-wide default; only one allowed at a time
  "startDate": null,              // effective start date (YYYY-MM-DD); null = no lower bound
  "endDate": null,                // effective end date (YYYY-MM-DD); null = no upper bound
  "officeStartTime": "09:00:00", // time the office opens, serialized as hh:mm:ss
  "officeStartGraceHour": 0.5,   // hours of grace after officeStartTime before check-in is late
  "officeHour": 8.0,             // total required working hours per day, excluding lunch
  "lunchHour": 1.0               // lunch break duration in hours
}
```

#### Success Response — 201 Created

Returns the created record. A `Location` header points to the new resource.

```jsonc
{
  "id": 1,                             // auto-assigned primary key
  "isDefaultOfficeTiming": true,       // true = this is the active system-wide default
  "startDate": null,                   // effective start date; null = no lower bound
  "endDate": null,                     // effective end date; null = no upper bound
  "officeStartTime": "09:00:00",      // time the office opens (hh:mm:ss)
  "officeStartGraceHour": 0.5,        // grace period in hours before a check-in is late
  "officeHour": 8.0,                  // required working hours per day, excluding lunch
  "lunchHour": 1.0,                   // lunch break duration in hours
  "created": "2024-06-01T07:30:00Z",  // UTC timestamp of when this record was created
  "lastModified": null,               // UTC timestamp of last update; null if never updated
  "creatorId": 42,                    // ID of the user who created this record
  "creatorName": "Jane Doe",          // display name of the creator
  "lastModifierId": null,             // ID of the last modifier; null if never updated
  "lastModifierName": null            // display name of the last modifier; null if never updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `isDefaultOfficeTiming` is `true` and a default timing already exists. |
| `400 Bad Request` | A required field is missing or fails validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /Api/OfficeTimings/{id}

Updates an existing office timing configuration.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the office timing to update. Must match `id` in the request body. |

#### Request

```http
PUT /Api/OfficeTimings/1
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 1,                        // must match the {id} path parameter
  "isDefaultOfficeTiming": true,  // true = system-wide default; only one allowed at a time
  "startDate": null,              // effective start date (YYYY-MM-DD); null = no lower bound
  "endDate": null,                // effective end date (YYYY-MM-DD); null = no upper bound
  "officeStartTime": "09:30:00", // updated office open time (hh:mm:ss)
  "officeStartGraceHour": 0.5,   // hours of grace after officeStartTime before check-in is late
  "officeHour": 8.0,             // total required working hours per day, excluding lunch
  "lunchHour": 1.0               // lunch break duration in hours
}
```

#### Success Response — 200 OK

Returns the updated record.

```jsonc
{
  "id": 1,                                    // primary key of the updated record
  "isDefaultOfficeTiming": true,              // true = this is the active system-wide default
  "startDate": null,                          // effective start date; null = no lower bound
  "endDate": null,                            // effective end date; null = no upper bound
  "officeStartTime": "09:30:00",             // updated office open time (hh:mm:ss)
  "officeStartGraceHour": 0.5,               // grace period in hours before a check-in is late
  "officeHour": 8.0,                         // required working hours per day, excluding lunch
  "lunchHour": 1.0,                          // lunch break duration in hours
  "created": "2024-06-01T07:30:00Z",         // UTC timestamp of original creation; unchanged
  "lastModified": "2024-06-08T10:00:00Z",    // UTC timestamp of this update
  "creatorId": 42,                           // ID of the user who originally created this record
  "creatorName": "Jane Doe",                 // display name of the original creator
  "lastModifierId": 42,                      // ID of the user who performed this update
  "lastModifierName": "Jane Doe"             // display name of the user who performed this update
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `isDefaultOfficeTiming` is `true`, the record is not the current default, and a default already exists. |
| `400 Bad Request` | A required field is missing or fails validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/OfficeTimings/{id}

Retrieves a single office timing by ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the office timing to retrieve. |

#### Request

```http
GET /Api/OfficeTimings/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                             // primary key of the record
  "isDefaultOfficeTiming": true,       // true = this is the active system-wide default
  "startDate": null,                   // effective start date; null = no lower bound
  "endDate": null,                     // effective end date; null = no upper bound
  "officeStartTime": "09:00:00",      // time the office opens (hh:mm:ss)
  "officeStartGraceHour": 0.5,        // grace period in hours before a check-in is late
  "officeHour": 8.0,                  // required working hours per day, excluding lunch
  "lunchHour": 1.0,                   // lunch break duration in hours
  "created": "2024-06-01T07:30:00Z",  // UTC timestamp of when this record was created
  "lastModified": null,               // UTC timestamp of last update; null if never updated
  "creatorId": 42,                    // ID of the user who created this record
  "creatorName": "Jane Doe",          // display name of the creator
  "lastModifierId": null,             // ID of the last modifier; null if never updated
  "lastModifierName": null            // display name of the last modifier; null if never updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No office timing exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/OfficeTimings

Returns all office timing configurations.

#### Request

```http
GET /Api/OfficeTimings
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no records exist.

```jsonc
[
  {
    "id": 1,                             // primary key of the record
    "isDefaultOfficeTiming": true,       // true = this is the active system-wide default
    "startDate": null,                   // effective start date; null = no lower bound
    "endDate": null,                     // effective end date; null = no upper bound
    "officeStartTime": "09:00:00",      // time the office opens (hh:mm:ss)
    "officeStartGraceHour": 0.5,        // grace period in hours before a check-in is late
    "officeHour": 8.0,                  // required working hours per day, excluding lunch
    "lunchHour": 1.0,                   // lunch break duration in hours
    "created": "2024-06-01T07:30:00Z",  // UTC timestamp of when this record was created
    "lastModified": null,               // UTC timestamp of last update; null if never updated
    "creatorId": 42,                    // ID of the user who created this record
    "creatorName": "Jane Doe",          // display name of the creator
    "lastModifierId": null,             // ID of the last modifier; null if never updated
    "lastModifierName": null            // display name of the last modifier; null if never updated
  },
  {
    "id": 2,                              // primary key of the record
    "isDefaultOfficeTiming": false,       // false = not the system-wide default
    "startDate": "2024-12-01",            // effective start date; applies from this date onward
    "endDate": "2024-12-31",              // effective end date; applies until this date
    "officeStartTime": "10:00:00",       // time the office opens (hh:mm:ss)
    "officeStartGraceHour": 0.5,         // grace period in hours before a check-in is late
    "officeHour": 8.0,                   // required working hours per day, excluding lunch
    "lunchHour": 1.0,                    // lunch break duration in hours
    "created": "2024-11-15T08:00:00Z",   // UTC timestamp of when this record was created
    "lastModified": null,                // UTC timestamp of last update; null if never updated
    "creatorId": 42,                     // ID of the user who created this record
    "creatorName": "Jane Doe",           // display name of the creator
    "lastModifierId": null,              // ID of the last modifier; null if never updated
    "lastModifierName": null             // display name of the last modifier; null if never updated
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /Api/OfficeTimings/{id}

Deletes an office timing configuration.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the office timing to delete. |

#### Request

```http
DELETE /Api/OfficeTimings/2
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The target record is the default office timing and cannot be deleted. |
| `412 Precondition Failed` | No office timing exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                               // mirrors the HTTP status code
  "title": "There is already an existing default office timing", // human-readable error message
  "instance": "/Api/OfficeTimings",                            // request path where the error occurred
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
| Create the first default timing | `POST` with `isDefaultOfficeTiming: true`, no existing records | `201 Created` with the new record |
| Create a second default timing | `POST` with `isDefaultOfficeTiming: true`, a default already exists | `400 Bad Request` — duplicate default |
| Create a non-default timing | `POST` with `isDefaultOfficeTiming: false` | `201 Created` regardless of whether a default exists |
| Update a non-default to default when none exists | `PUT` with `isDefaultOfficeTiming: true`, no current default | `200 OK` — record becomes the new default |
| Update a non-default to default when one exists | `PUT` with `isDefaultOfficeTiming: true`, a different record is the current default | `400 Bad Request` — duplicate default |
| Update the existing default | `PUT` with `isDefaultOfficeTiming: true` on the record that is already the default | `200 OK` — no conflict |
| URL ID and body ID mismatch | `PUT /Api/OfficeTimings/1` with `"id": 2` in body | `400 Bad Request` — ID mismatch |
| Get a record that exists | `GET /Api/OfficeTimings/1`, record with ID 1 exists | `200 OK` with the record |
| Get a record that does not exist | `GET /Api/OfficeTimings/999`, no record with ID 999 | `404 Not Found` |
| Get all when records exist | `GET /Api/OfficeTimings` | `200 OK` with array of all records |
| Get all when no records exist | `GET /Api/OfficeTimings`, empty table | `200 OK` with empty array `[]` |
| Delete a non-default timing | `DELETE /Api/OfficeTimings/2`, record is not the default | `204 No Content` |
| Delete the default timing | `DELETE /Api/OfficeTimings/1`, record is the default | `400 Bad Request` — default cannot be deleted |
| Delete a record that does not exist | `DELETE /Api/OfficeTimings/999`, no record with that ID | `412 Precondition Failed` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request with a valid token but non-HR/Admin role | `403 Forbidden` |
