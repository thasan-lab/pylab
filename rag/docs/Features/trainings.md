# Trainings API

## Feature Overview

Manages training records and user-training assignments. The Trainings feature has two independent surfaces:

- **Training catalogue** (`/api/Trainings`) — create, read, update, and delete training entries that describe a course or programme.
- **User–Training assignments** (`/api/Users/Trainings`) — link a training from the catalogue to a specific user, retrieve an assignment, and remove one.

**Base path (catalogue):** `/api/Trainings`  
**Base path (assignments):** `/api/Users/Trainings`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### TrainingDto

Used for both request and response bodies on the catalogue endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. Ignored on `POST`; must match URL `{id}` on `PUT`. |
| `title` | `string` | No | Name of the training programme. Maximum 200 characters. |
| `organizer` | `string` | No | Person or organisation running the training. |
| `duration` | `string` | No | Free-text duration of the training (e.g. `"3 days"`, `"8 hours"`). |
| `description` | `string` | No | Detailed description of the training content. |
| `startDate` | `string (datetime)` | Yes | Date (and optional time) on which the training begins (ISO 8601). |

### UserTrainingUpsertDto

Request body used when assigning a training to a user.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the assignment record. Ignored on `POST`. |
| `userId` | `integer` | Yes | ID of the user being assigned to the training. |
| `trainingId` | `integer` | Yes | ID of the training (from the catalogue) to assign. |

### UserTrainingDto

Response body returned by assignment endpoints. Extends `UserTrainingUpsertDto` with the training details.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the assignment record. |
| `userId` | `integer` | — | ID of the assigned user. |
| `trainingId` | `integer` | — | ID of the training in the catalogue. |
| `title` | `string` | — | Title of the assigned training. |
| `organizer` | `string` | — | Organizer of the assigned training. |
| `duration` | `string` | — | Duration of the assigned training. |
| `description` | `string` | — | Description of the assigned training. |
| `startDate` | `string (datetime)` | — | Start date of the assigned training. |

---

## Business Rules

| Rule | Details |
|---|---|
| Duplicate assignment prevented | A training cannot be assigned to the same user more than once. The controller checks all existing assignments for the user before creating a new one; if the same `trainingId` is already present it returns `400 Bad Request`. |
| Update requires existing record | `PUT /api/Trainings/{id}` looks up the training before updating. If no record exists with the given `id`, a `412 Precondition Failed` is returned. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the `PUT` request body must be identical. A mismatch returns `400 Bad Request` before any service call is made. |
| Delete propagates to assignments | When a training catalogue entry is deleted, all associated `UserTraining` assignment rows are also deleted (cascade delete configured on the foreign key). |
| Delete of non-existent record | Calling `DELETE /api/Trainings/{id}` or `DELETE /api/Users/Trainings/{id}` for an ID that does not exist throws `NotFoundPreConditionFailedException`, which the global exception middleware maps to `412 Precondition Failed`. |
| `GET` returns `null`-mapped DTO on miss | `GET /api/Trainings/{id}` and `GET /api/Users/Trainings/{id}` return `404 Not Found` when the service returns `null` (the repository returns `null` for a missing record rather than throwing). |

---

## Endpoints

### Catalogue endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/Trainings` | Retrieve all training catalogue entries. |
| `GET` | `/api/Trainings/{id}` | Retrieve a single training entry by ID. |
| `POST` | `/api/Trainings` | Create a new training entry. |
| `PUT` | `/api/Trainings/{id}` | Update an existing training entry. |
| `DELETE` | `/api/Trainings/{id}` | Delete a training entry (and all its user assignments via cascade). |

### Assignment endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/Users/Trainings` | Assign a training to a user. |
| `GET` | `/api/Users/Trainings/{id}` | Retrieve a single user–training assignment by ID. |
| `DELETE` | `/api/Users/Trainings/{id}` | Remove a user–training assignment. |

---

### GET /api/Trainings

Returns all training catalogue entries as an array.

#### Request

```http
GET /api/Trainings
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no entries exist.

```jsonc
[
  {
    "id": 1,                             // auto-assigned primary key
    "title": "Clean Code Workshop",      // name of the training programme
    "organizer": "Tech Academy",         // person or organisation running the training
    "duration": "2 days",               // free-text duration
    "description": "Best practices in software design and clean code principles.",
                                        // detailed description of the training
    "startDate": "2024-09-15T09:00:00"  // ISO 8601 start date/time of the training
  },
  {
    "id": 2,
    "title": "AWS Fundamentals",
    "organizer": "Amazon Web Services",
    "duration": "5 days",
    "description": "Introduction to core AWS services and cloud architecture.",
    "startDate": "2024-10-01T09:00:00"
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Trainings/{id}

Retrieves a single training catalogue entry by ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the training entry to retrieve. |

#### Request

```http
GET /api/Trainings/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                             // auto-assigned primary key
  "title": "Clean Code Workshop",      // name of the training programme
  "organizer": "Tech Academy",         // person or organisation running the training
  "duration": "2 days",               // free-text duration
  "description": "Best practices in software design and clean code principles.",
                                      // detailed description of the training
  "startDate": "2024-09-15T09:00:00"  // ISO 8601 start date/time of the training
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No training entry exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/Trainings

Creates a new training catalogue entry.

#### Request

```http
POST /api/Trainings
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "title": "Clean Code Workshop",     // name of the training programme (max 200 chars)
  "organizer": "Tech Academy",        // person or organisation running the training
  "duration": "2 days",              // free-text duration description
  "description": "Best practices in software design and clean code principles.",
                                     // detailed description of the training content
  "startDate": "2024-09-15T09:00:00" // ISO 8601 date/time the training begins
}
```

#### Success Response — 201 Created

Returns the created record. A `Location` header points to the new resource.

```jsonc
{
  "id": 1,                             // auto-assigned primary key
  "title": "Clean Code Workshop",      // name of the training programme
  "organizer": "Tech Academy",         // person or organisation running the training
  "duration": "2 days",               // free-text duration
  "description": "Best practices in software design and clean code principles.",
                                      // detailed description of the training
  "startDate": "2024-09-15T09:00:00"  // ISO 8601 start date/time of the training
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | A required field fails model validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/Trainings/{id}

Updates an existing training catalogue entry. The `id` in the URL and in the request body must be the same.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the training entry to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/Trainings/1
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 1,                             // must match the {id} path parameter
  "title": "Clean Code Workshop",      // updated name of the training programme (max 200 chars)
  "organizer": "Tech Academy",         // updated organizer
  "duration": "3 days",               // updated duration
  "description": "Revised curriculum covering SOLID principles and refactoring.",
                                      // updated description
  "startDate": "2024-09-20T09:00:00"  // updated start date/time
}
```

#### Success Response — 200 OK

Returns the updated record.

```jsonc
{
  "id": 1,                             // primary key of the updated record
  "title": "Clean Code Workshop",      // name of the training programme
  "organizer": "Tech Academy",         // organizer of the training
  "duration": "3 days",               // updated duration
  "description": "Revised curriculum covering SOLID principles and refactoring.",
                                      // updated description
  "startDate": "2024-09-20T09:00:00"  // updated start date/time
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | A required field fails model validation. |
| `412 Precondition Failed` | No training entry exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/Trainings/{id}

Deletes a training catalogue entry. All user–training assignments for this training are also deleted via cascade.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the training entry to delete. |

#### Request

```http
DELETE /api/Trainings/1
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No training entry exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/Users/Trainings

Assigns a training from the catalogue to a user. The same training cannot be assigned to the same user more than once.

#### Request

```http
POST /api/Users/Trainings
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 42,    // ID of the user to assign the training to
  "trainingId": 1  // ID of the training catalogue entry to assign
}
```

#### Success Response — 201 Created

Returns the created assignment record, including the training details. A `Location` header points to the new resource.

```jsonc
{
  "id": 10,                            // auto-assigned primary key of the assignment record
  "userId": 42,                        // ID of the user the training is assigned to
  "trainingId": 1,                     // ID of the training catalogue entry
  "title": "Clean Code Workshop",      // title of the assigned training
  "organizer": "Tech Academy",         // organizer of the assigned training
  "duration": "2 days",               // duration of the assigned training
  "description": "Best practices in software design and clean code principles.",
                                      // description of the assigned training
  "startDate": "2024-09-15T09:00:00"  // start date/time of the assigned training
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The training has already been assigned to this user. |
| `400 Bad Request` | A required field fails model validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/Trainings/{id}

Retrieves a single user–training assignment record by its own assignment ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user–training assignment record. |

#### Request

```http
GET /api/Users/Trainings/10
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 10,                            // auto-assigned primary key of the assignment record
  "userId": 42,                        // ID of the user the training is assigned to
  "trainingId": 1,                     // ID of the training catalogue entry
  "title": "Clean Code Workshop",      // title of the assigned training
  "organizer": "Tech Academy",         // organizer of the assigned training
  "duration": "2 days",               // duration of the assigned training
  "description": "Best practices in software design and clean code principles.",
                                      // description of the assigned training
  "startDate": "2024-09-15T09:00:00"  // start date/time of the assigned training
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No assignment record exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/Users/Trainings/{id}

Removes a user–training assignment by its assignment ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user–training assignment record to remove. |

#### Request

```http
DELETE /api/Users/Trainings/10
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No assignment record exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                            // mirrors the HTTP status code
  "title": "The training has already been added to the user's profile",    // human-readable error message
  "instance": "/api/Users/Trainings",                                      // request path where the error occurred
  "detail": "..."                                                           // stack trace; only present in development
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
| Create a new training entry | `POST /api/Trainings` with valid `title`, `organizer`, `duration`, `description`, `startDate` | `201 Created` with the new record and `Location` header |
| Get all trainings when records exist | `GET /api/Trainings` | `200 OK` with array of all entries |
| Get all trainings when table is empty | `GET /api/Trainings`, no training records | `200 OK` with empty array `[]` |
| Get training by existing ID | `GET /api/Trainings/1`, record with ID 1 exists | `200 OK` with the training record |
| Get training by non-existent ID | `GET /api/Trainings/999`, no record with ID 999 | `404 Not Found` |
| Update training with matching IDs | `PUT /api/Trainings/1` with `"id": 1` in body, record exists | `200 OK` with the updated record |
| Update training with mismatched IDs | `PUT /api/Trainings/1` with `"id": 2` in body | `400 Bad Request` — ID mismatch |
| Update training that does not exist | `PUT /api/Trainings/999` with `"id": 999` in body, no record | `412 Precondition Failed` |
| Delete an existing training | `DELETE /api/Trainings/1`, record exists | `204 No Content`; all user assignments for that training are also removed |
| Delete a training that does not exist | `DELETE /api/Trainings/999`, no record with that ID | `412 Precondition Failed` |
| Assign a training to a user | `POST /api/Users/Trainings` with valid `userId` and `trainingId`, no existing assignment | `201 Created` with the assignment record including training details |
| Assign the same training twice to the same user | `POST /api/Users/Trainings` with `userId` and `trainingId` already assigned | `400 Bad Request` — duplicate assignment |
| Get user–training assignment by existing ID | `GET /api/Users/Trainings/10`, assignment with ID 10 exists | `200 OK` with the assignment record |
| Get user–training assignment by non-existent ID | `GET /api/Users/Trainings/999`, no assignment with ID 999 | `404 Not Found` |
| Delete an existing assignment | `DELETE /api/Users/Trainings/10`, assignment exists | `204 No Content` |
| Delete an assignment that does not exist | `DELETE /api/Users/Trainings/999`, no assignment with that ID | `412 Precondition Failed` |
| Unauthenticated request to any endpoint | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role on any endpoint | Valid token but user is not HR or Admin | `403 Forbidden` |
