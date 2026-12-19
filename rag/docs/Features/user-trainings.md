# User Trainings API

## Feature Overview

Manages the assignment of training records to individual users. Each record links a user to a training, capturing which trainings a user has attended. A user cannot be assigned the same training more than once.

**Base path:** `/api/Users/Trainings`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### UserTrainingDto

Returned by `POST` and `GET` endpoints. Extends `UserTrainingUpsertDto` with training detail fields flattened from the related `Training` record.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the `UserTraining` record. |
| `userId` | `integer` | Yes | ID of the user this training is assigned to. |
| `trainingId` | `integer` | Yes | ID of the training being assigned. |
| `title` | `string` | — | Title of the training, sourced from the related `Training` record. |
| `organizer` | `string` | — | Name of the training organizer, sourced from the related `Training` record. |
| `duration` | `string` | — | Duration description of the training, sourced from the related `Training` record. |
| `description` | `string` | — | Description of the training, sourced from the related `Training` record. |
| `startDate` | `string (datetime)` | — | Start date of the training, sourced from the related `Training` record. |

### UserTrainingUpsertDto

Used as the request body for `POST`.

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | Yes | ID of the user to assign the training to. |
| `trainingId` | `integer` | Yes | ID of the training to assign. |

---

## Business Rules

| Rule | Details |
|---|---|
| Duplicate assignment is rejected | A training cannot be assigned to a user more than once. Before creating, the service fetches all existing `UserTraining` records for the given `userId` and checks whether any already references the same `trainingId`. If a match is found, `400 Bad Request` is returned. |
| Training detail fields are read from the related `Training` | Fields `title`, `organizer`, `duration`, `description`, and `startDate` on the response DTO are not stored on `UserTraining` directly; they are mapped from the eagerly-loaded `Training` navigation property. |
| Cascade delete from User or Training | The `UserTraining` record is deleted automatically if the parent `User` or `Training` is deleted, due to `DeleteBehavior.Cascade` on both foreign keys. |
| Delete does not verify existence in the controller | The controller delegates delete directly to the service and repository. If the record does not exist, `RemoveBaseAsync` throws `NotFoundPreConditionFailedException`, which the global exception middleware converts to `412 Precondition Failed`. |
| `GET` by ID returns `null` when not found | The service returns `null` if no record matches the given ID; the controller then returns `404 Not Found`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/Users/Trainings` | Assign a training to a user. |
| `GET` | `/api/Users/Trainings/{id}` | Retrieve a single user-training assignment by ID. |
| `DELETE` | `/api/Users/Trainings/{id}` | Remove a training assignment from a user. |

---

### POST /api/Users/Trainings

Assigns a training to a user. Rejects the request if the same training has already been assigned to that user.

#### Request

```http
POST /api/Users/Trainings
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 5,      // ID of the user to assign the training to
  "trainingId": 12  // ID of the training to assign
}
```

#### Success Response — 201 Created

Returns the created assignment with training detail fields flattened from the related `Training` record. A `Location` header points to the new resource.

```jsonc
{
  "id": 34,                              // auto-assigned primary key of the UserTraining record
  "userId": 5,                           // ID of the user the training was assigned to
  "trainingId": 12,                      // ID of the assigned training
  "title": "Clean Code Fundamentals",   // title of the training, from the Training record
  "organizer": "Cefalo Academy",        // organizer of the training, from the Training record
  "duration": "2 days",                 // duration of the training, from the Training record
  "description": "Introduction to writing clean, maintainable code.", // description from Training record
  "startDate": "2024-03-15T00:00:00"   // start date of the training, from the Training record
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The training identified by `trainingId` has already been assigned to the user identified by `userId`. |
| `400 Bad Request` | A required field is missing or fails model validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/Trainings/{id}

Retrieves a single user-training assignment by its ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the `UserTraining` record to retrieve. |

#### Request

```http
GET /api/Users/Trainings/34
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 34,                              // primary key of the UserTraining record
  "userId": 5,                           // ID of the user the training is assigned to
  "trainingId": 12,                      // ID of the assigned training
  "title": "Clean Code Fundamentals",   // title of the training, from the Training record
  "organizer": "Cefalo Academy",        // organizer of the training, from the Training record
  "duration": "2 days",                 // duration of the training, from the Training record
  "description": "Introduction to writing clean, maintainable code.", // description from Training record
  "startDate": "2024-03-15T00:00:00"   // start date of the training, from the Training record
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No `UserTraining` record exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/Users/Trainings/{id}

Removes a training assignment from a user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the `UserTraining` record to delete. |

#### Request

```http
DELETE /api/Users/Trainings/34
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No `UserTraining` record exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                              // mirrors the HTTP status code
  "title": "The training has already been added to the user's profile",      // human-readable error message
  "instance": "/api/Users/Trainings",                                        // request path where the error occurred
  "detail": "..."                                                             // stack trace; only present in development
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
| Assign a training the user does not yet have | `POST` with a valid `userId` and a `trainingId` not yet assigned to that user | `201 Created` with the new assignment and training detail fields |
| Assign a training the user already has | `POST` with a valid `userId` and a `trainingId` that is already assigned to that user | `400 Bad Request` — duplicate assignment |
| Assign with missing `userId` | `POST` with `trainingId` provided but `userId` omitted or `0` | `400 Bad Request` — model validation failure |
| Assign with missing `trainingId` | `POST` with `userId` provided but `trainingId` omitted or `0` | `400 Bad Request` — model validation failure |
| Get a record that exists | `GET /api/Users/Trainings/34`, record with ID 34 exists | `200 OK` with the assignment and flattened training details |
| Get a record that does not exist | `GET /api/Users/Trainings/999`, no record with ID 999 | `404 Not Found` |
| Delete a record that exists | `DELETE /api/Users/Trainings/34`, record with ID 34 exists | `204 No Content` |
| Delete a record that does not exist | `DELETE /api/Users/Trainings/999`, no record with that ID | `412 Precondition Failed` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request with a valid token but a non-HR/Admin role | `403 Forbidden` |
