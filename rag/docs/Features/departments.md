# Department API

## Feature Overview

Manages the list of departments in the organization. Departments are referenced by employee profiles to record which department each employee belongs to. Each department has a human-readable name and a short identifying code, both of which must be unique across all departments.

**Base path:** `/api/Department`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### DepartmentDto (response)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. Read-only. |
| `name` | `string` | — | Full display name of the department (max 200 characters). |
| `departmentCode` | `string` | — | Short identifying code for the department (max 50 characters). |

### DepartmentUpsertDto (request)

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | `string` | Yes | Full display name of the department (max 200 characters). Must be unique. |
| `departmentCode` | `string` | Yes | Short identifying code for the department (max 50 characters). Must be unique. |

---

## Business Rules

| Rule | Details |
|---|---|
| Department name must be unique | The `Name` column has a unique index (`IX_Department_Name`). Creating or updating a department with a name that already exists returns `400 Bad Request`. |
| Department code must be unique | The `Code` column has a unique index (`IX_Department_Code`). Creating or updating a department with a code that already exists returns `400 Bad Request`. |
| Both fields are required on create and update | `name` and `departmentCode` are annotated `[Required]`. Missing either field returns `400 Bad Request`. |
| Update requires the record to exist | The service fetches the existing record before applying changes. If no record with the given `id` is found, `412 Precondition Failed` is returned. |
| Delete requires the record to exist | The base repository throws `NotFoundPreConditionFailedException` when the `id` does not match any row, returning `412 Precondition Failed`. |
| Delete may fail due to referential integrity | If the department is referenced by a profile (via `DepartmentId` FK), the database constraint (SQL error 547) prevents deletion and returns `400 Bad Request` with the message `"Unable to perform operation due to data dependency"`. |
| `created` is set automatically by the database | The column default is `GetUtcDate()` — the application does not set this value. |
| `lastModified` is set on update | The repository sets `LastModified = DateTime.UtcNow` before persisting the updated entity. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/Department` | Retrieve all departments. |
| `POST` | `/api/Department` | Create a new department. |
| `PATCH` | `/api/Department/{id}` | Update an existing department. |
| `DELETE` | `/api/Department/{id}` | Delete a department. |

---

### GET /api/Department

Returns all department records. Returns an empty array if no departments exist.

#### Request

```http
GET /api/Department
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 1,                     // auto-assigned primary key
    "name": "Engineering",       // full display name of the department
    "departmentCode": "ENG"      // short identifying code for the department
  },
  {
    "id": 2,                     // auto-assigned primary key
    "name": "Human Resources",   // full display name of the department
    "departmentCode": "HR"       // short identifying code for the department
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/Department

Creates a new department. Both `name` and `departmentCode` must be unique across all existing departments.

#### Request

```http
POST /api/Department
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "Engineering",    // full display name of the department; max 200 characters; must be unique
  "departmentCode": "ENG"   // short identifying code; max 50 characters; must be unique
}
```

#### Success Response — 201 Created

```jsonc
{
  "id": 1,                  // auto-assigned primary key of the newly created record
  "name": "Engineering",    // full display name as provided
  "departmentCode": "ENG"   // short identifying code as provided
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `name` is missing or empty. |
| `400 Bad Request` | `departmentCode` is missing or empty. |
| `400 Bad Request` | A department with the same `name` already exists (unique index violation). |
| `400 Bad Request` | A department with the same `departmentCode` already exists (unique index violation). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PATCH /api/Department/{id}

Updates the `name` and `departmentCode` of an existing department. Both fields are replaced in full — there is no partial field update.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the department to update. |

#### Request

```http
PATCH /api/Department/1
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "Software Engineering",   // new display name; max 200 characters; must be unique
  "departmentCode": "SWE"           // new identifying code; max 50 characters; must be unique
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                          // primary key of the updated record
  "name": "Software Engineering",   // updated display name
  "departmentCode": "SWE"           // updated identifying code
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `name` is missing or empty. |
| `400 Bad Request` | `departmentCode` is missing or empty. |
| `400 Bad Request` | A different department already uses the same `name` (unique index violation). |
| `400 Bad Request` | A different department already uses the same `departmentCode` (unique index violation). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |
| `412 Precondition Failed` | No department exists with the given `id`. |

---

### DELETE /api/Department/{id}

Deletes a department. Fails if the department is referenced by one or more employee profiles.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the department to delete. |

#### Request

```http
DELETE /api/Department/1
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The department is referenced by one or more employee profiles (foreign key constraint). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |
| `412 Precondition Failed` | No department exists with the given `id`. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 412,                                              // mirrors the HTTP status code
  "title": "Record with id '99' was not found in the system", // human-readable error message
  "instance": "/api/Department/99",                           // request path where the error occurred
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
| Get all when departments exist | `GET /api/Department`, records present in DB | `200 OK` with array of all departments |
| Get all when no departments exist | `GET /api/Department`, empty table | `200 OK` with empty array `[]` |
| Create a department successfully | `POST` with unique `name` and `departmentCode` | `201 Created` with the new department record |
| Create with missing `name` | `POST` with `name` absent or empty string | `400 Bad Request` — name is required |
| Create with missing `departmentCode` | `POST` with `departmentCode` absent or empty string | `400 Bad Request` — department code is required |
| Create with duplicate `name` | `POST` where `name` matches an existing department | `400 Bad Request` — unique index violation on name |
| Create with duplicate `departmentCode` | `POST` where `departmentCode` matches an existing department | `400 Bad Request` — unique index violation on code |
| Update a department successfully | `PATCH /api/Department/1` with valid, unique `name` and `departmentCode` | `200 OK` with updated department record |
| Update to the same values | `PATCH /api/Department/1` with the same `name` and `departmentCode` as the existing record | `200 OK` — no conflict, record returned unchanged |
| Update non-existent department | `PATCH /api/Department/999`, no record with ID 999 | `412 Precondition Failed` |
| Update with duplicate `name` | `PATCH /api/Department/1` where `name` already used by another department | `400 Bad Request` — unique index violation on name |
| Update with duplicate `departmentCode` | `PATCH /api/Department/1` where `departmentCode` already used by another department | `400 Bad Request` — unique index violation on code |
| Update with missing `name` | `PATCH /api/Department/1` with `name` absent or empty | `400 Bad Request` — name is required |
| Delete a department with no profile references | `DELETE /api/Department/2`, no employee profiles linked | `204 No Content` |
| Delete a department referenced by profiles | `DELETE /api/Department/1`, one or more profiles have `DepartmentId = 1` | `400 Bad Request` — data dependency constraint |
| Delete non-existent department | `DELETE /api/Department/999`, no record with that ID | `412 Precondition Failed` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request with a valid token but a non-HR/Admin role (e.g. standard User) | `403 Forbidden` |
