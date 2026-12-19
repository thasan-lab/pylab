# Employee Certifications API

## Feature Overview

Manages certification records attached to employee profiles. Each certification belongs to a specific user and their associated profile and can store a title, description, and a URL link to the certificate. HR and Admin users can create, read, update, and delete certification records for any employee.

**Base path:** `/api/EmployeeCertification`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** HR | Admin

---

## Data Model

### EmployeeCertificationDto (response)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `title` | `string` | No | Name of the certification. Max 200 characters. |
| `description` | `string` | No | Details about the certification. Max 1000 characters. |
| `link` | `string` | No | URL pointing to the certificate. Must be an absolute `http` or `https` URL when provided. |
| `created` | `string (datetime)` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update. `null` if never updated. Read-only. |
| `creatorId` | `integer` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the record. `null` if never updated. Read-only. |
| `lastModifierName` | `string` | — | Display name of the last modifier. `null` if never updated. Read-only. |

### EmployeeCertificationUpsertDto (request)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes (PUT) | Must be provided and must match the `{id}` path parameter on `PUT`. Ignored on `POST`. |
| `title` | `string` | No | Name of the certification. Max 200 characters. |
| `description` | `string` | No | Details about the certification. Max 1000 characters. |
| `link` | `string` | No | URL for the certificate. Must be an absolute `http` or `https` URL when provided. |
| `profileId` | `integer` | Yes | ID of the employee profile this certification is attached to. |
| `userId` | `integer` | Yes | ID of the user who owns this certification. Must match the `userId` of the specified profile. |

---

## Business Rules

| Rule | Details |
|---|---|
| User must exist | The `userId` supplied in the request body must refer to an existing, non-deleted user. If not found, `400 Bad Request` is returned. |
| Profile must exist | The `profileId` supplied in the request body must refer to an existing profile. If not found, `400 Bad Request` is returned. |
| Profile must belong to the user | The profile identified by `profileId` must have a `userId` matching the `userId` in the request. If they differ, `400 Bad Request` is returned. |
| Link must be a valid absolute URL | When `link` is provided and non-empty, it must be a well-formed absolute URI with `http` or `https` scheme. Any other value returns `400 Bad Request`. |
| Certification must exist on update | A `PUT` request for an ID that does not exist returns `400 Bad Request`. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT`. A mismatch returns `400 Bad Request`. |
| Certification must exist on delete | Attempting to delete a non-existent record throws a `412 Precondition Failed`. This is enforced by the base repository. |
| Get by user ID returns `404` when user has no records | When `GET /api/Users/{userId}/EmployeeCertification` finds no certifications for the given user ID, `404 Not Found` is returned. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/EmployeeCertification` | Retrieve all employee certification records. |
| `GET` | `/api/EmployeeCertification/{id}` | Retrieve a single certification by its ID. |
| `GET` | `/api/Users/{userId}/EmployeeCertification` | Retrieve all certifications belonging to a specific user. |
| `POST` | `/api/EmployeeCertification` | Create a new certification record. |
| `PUT` | `/api/EmployeeCertification/{id}` | Update an existing certification record. |
| `DELETE` | `/api/EmployeeCertification/{id}` | Delete a certification record. |

---

### GET /api/EmployeeCertification

Returns all certification records in the system.

#### Request

```http
GET /api/EmployeeCertification
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no records exist.

```jsonc
[
  {
    "id": 1,                                   // auto-assigned primary key
    "title": "AWS Certified Solutions Architect", // name of the certification
    "description": "Associate level certification from Amazon Web Services", // details about the certification
    "link": "https://www.credly.com/badges/example", // URL to the certificate; null if not provided
    "created": "2023-03-10T08:00:00Z",         // UTC timestamp when the record was created
    "lastModified": null,                       // UTC timestamp of last update; null if never updated
    "creatorId": 5,                             // ID of the user who created this record
    "creatorName": "Jane Doe",                  // display name of the creator
    "lastModifierId": null,                     // ID of the last modifier; null if never updated
    "lastModifierName": null                    // display name of the last modifier; null if never updated
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/EmployeeCertification/{id}

Retrieves a single certification by its ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the certification to retrieve. |

#### Request

```http
GET /api/EmployeeCertification/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                                      // primary key of the record
  "title": "AWS Certified Solutions Architect",  // name of the certification
  "description": "Associate level certification from Amazon Web Services", // details about the certification
  "link": "https://www.credly.com/badges/example", // URL to the certificate; null if not provided
  "created": "2023-03-10T08:00:00Z",            // UTC timestamp when the record was created
  "lastModified": null,                          // UTC timestamp of last update; null if never updated
  "creatorId": 5,                                // ID of the user who created this record
  "creatorName": "Jane Doe",                     // display name of the creator
  "lastModifierId": null,                        // ID of the last modifier; null if never updated
  "lastModifierName": null                       // display name of the last modifier; null if never updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No certification exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{userId}/EmployeeCertification

Returns all certifications associated with a specific user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose certifications to retrieve. |

#### Request

```http
GET /api/Users/12/EmployeeCertification
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of certification records for the user.

```jsonc
[
  {
    "id": 1,                                      // primary key of the record
    "title": "AWS Certified Solutions Architect",  // name of the certification
    "description": "Associate level certification from Amazon Web Services", // details about the certification
    "link": "https://www.credly.com/badges/example", // URL to the certificate; null if not provided
    "created": "2023-03-10T08:00:00Z",            // UTC timestamp when the record was created
    "lastModified": null,                          // UTC timestamp of last update; null if never updated
    "creatorId": 5,                                // ID of the user who created this record
    "creatorName": "Jane Doe",                     // display name of the creator
    "lastModifierId": null,                        // ID of the last modifier; null if never updated
    "lastModifierName": null                       // display name of the last modifier; null if never updated
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No certifications found for the given `userId`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/EmployeeCertification

Creates a new certification record.

#### Request

```http
POST /api/EmployeeCertification
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "title": "AWS Certified Solutions Architect",  // name of the certification (max 200 chars)
  "description": "Associate level certification from Amazon Web Services", // certification details (max 1000 chars)
  "link": "https://www.credly.com/badges/example", // absolute http/https URL; omit or null if not applicable
  "profileId": 7,  // ID of the employee profile this certification belongs to
  "userId": 12     // ID of the user who owns this certification; must match the profile's userId
}
```

#### Success Response — 201 Created

Returns the created record. A `Location` header points to the new resource.

```jsonc
{
  "id": 1,                                      // auto-assigned primary key
  "title": "AWS Certified Solutions Architect",  // name of the certification
  "description": "Associate level certification from Amazon Web Services", // certification details
  "link": "https://www.credly.com/badges/example", // URL to the certificate
  "created": "2023-03-10T08:00:00Z",            // UTC timestamp when the record was created
  "lastModified": null,                          // null because the record has never been updated
  "creatorId": 5,                                // ID of the user who created this record
  "creatorName": "Jane Doe",                     // display name of the creator
  "lastModifierId": null,                        // null because the record has never been updated
  "lastModifierName": null                       // null because the record has never been updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `userId` does not refer to an existing user. |
| `400 Bad Request` | `profileId` does not refer to an existing profile. |
| `400 Bad Request` | The profile identified by `profileId` belongs to a different user than `userId`. |
| `400 Bad Request` | `link` is provided but is not a valid absolute `http` or `https` URL. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/EmployeeCertification/{id}

Updates an existing certification record.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the certification to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/EmployeeCertification/1
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 1,                                       // must match the {id} path parameter exactly
  "title": "AWS Certified Solutions Architect",  // updated name of the certification (max 200 chars)
  "description": "Updated description of the certification", // updated certification details (max 1000 chars)
  "link": "https://www.credly.com/badges/updated", // updated absolute http/https URL; omit or null if not applicable
  "profileId": 7,  // ID of the employee profile this certification belongs to
  "userId": 12     // ID of the user who owns this certification; must match the profile's userId
}
```

#### Success Response — 200 OK

Returns the updated record.

```jsonc
{
  "id": 1,                                       // primary key of the updated record
  "title": "AWS Certified Solutions Architect",  // updated name of the certification
  "description": "Updated description of the certification", // updated certification details
  "link": "https://www.credly.com/badges/updated", // updated URL to the certificate
  "created": "2023-03-10T08:00:00Z",             // original creation timestamp; unchanged
  "lastModified": "2023-06-15T10:30:00Z",        // UTC timestamp of this update
  "creatorId": 5,                                 // ID of the user who originally created this record
  "creatorName": "Jane Doe",                      // display name of the original creator
  "lastModifierId": 5,                            // ID of the user who performed this update
  "lastModifierName": "Jane Doe"                  // display name of the user who performed this update
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | No certification exists with the given `id`. |
| `400 Bad Request` | `link` is provided but is not a valid absolute `http` or `https` URL. |
| `400 Bad Request` | `userId` does not refer to an existing user. |
| `400 Bad Request` | `profileId` does not refer to an existing profile. |
| `400 Bad Request` | The profile identified by `profileId` belongs to a different user than `userId`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/EmployeeCertification/{id}

Deletes a certification record.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the certification to delete. |

#### Request

```http
DELETE /api/EmployeeCertification/1
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No certification exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                  // mirrors the HTTP status code
  "title": "Profile belongs to different user!",  // human-readable error message
  "instance": "/api/EmployeeCertification",       // request path where the error occurred
  "detail": "..."                                 // stack trace; only present in development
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
| Get all certifications when records exist | `GET /api/EmployeeCertification` | `200 OK` with array of all records |
| Get all certifications when no records exist | `GET /api/EmployeeCertification`, empty table | `200 OK` with empty array `[]` |
| Get a single certification that exists | `GET /api/EmployeeCertification/1`, record with ID 1 exists | `200 OK` with the record |
| Get a single certification that does not exist | `GET /api/EmployeeCertification/999`, no record with ID 999 | `404 Not Found` |
| Get certifications by user ID with matching records | `GET /api/Users/12/EmployeeCertification`, user 12 has records | `200 OK` with the user's certifications |
| Get certifications by user ID with no matching records | `GET /api/Users/12/EmployeeCertification`, user 12 has no certifications | `404 Not Found` |
| Create certification with valid data and no link | `POST` with valid `userId`, `profileId`, `title`; no `link` | `201 Created` with the new record |
| Create certification with valid absolute HTTPS link | `POST` with `link: "https://example.com/cert"` | `201 Created` with the new record |
| Create certification with invalid link (relative path) | `POST` with `link: "/relative/path"` | `400 Bad Request` — invalid URL |
| Create certification with invalid link (non-http scheme) | `POST` with `link: "ftp://files.example.com/cert"` | `400 Bad Request` — invalid URL |
| Create certification with non-existent user | `POST` with a `userId` that does not exist | `400 Bad Request` — user does not exist |
| Create certification with non-existent profile | `POST` with a `profileId` that does not exist | `400 Bad Request` — profile does not exist |
| Create certification where profile belongs to different user | `POST` with `userId: 12` and a `profileId` owned by user 99 | `400 Bad Request` — profile belongs to different user |
| Update certification with matching ID and valid data | `PUT /api/EmployeeCertification/1` with `id: 1` in body, valid data | `200 OK` with updated record |
| Update certification with mismatched URL and body ID | `PUT /api/EmployeeCertification/1` with `id: 2` in body | `400 Bad Request` — ID mismatch |
| Update certification that does not exist | `PUT /api/EmployeeCertification/999` with `id: 999` in body | `400 Bad Request` — certification does not exist |
| Update certification with invalid link | `PUT /api/EmployeeCertification/1` with `link: "not-a-url"` | `400 Bad Request` — invalid URL |
| Update certification where profile belongs to different user | `PUT` with `userId: 12` and a `profileId` owned by user 99 | `400 Bad Request` — profile belongs to different user |
| Delete a certification that exists | `DELETE /api/EmployeeCertification/1`, record exists | `204 No Content` |
| Delete a certification that does not exist | `DELETE /api/EmployeeCertification/999`, no record with that ID | `412 Precondition Failed` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request with a valid token for a non-HR/Admin role | `403 Forbidden` |
