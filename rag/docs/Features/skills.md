# Skills API

## Feature Overview

Manages the catalogue of skills that can be assigned to employee profiles. Skills support a two-level hierarchy: a skill can optionally reference a parent skill, but a skill that has children cannot be deleted until all its children are removed first.

**Base path:** `/Api/Skills`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR

---

## Data Model

### SkillDto (response)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `name` | `string` | Yes | Display name of the skill. Maximum 100 characters. |
| `parentSkillId` | `integer \| null` | No | Primary key of the parent skill, or `null` if this is a root skill. |
| `parentSkillName` | `string \| null` | — | Display name of the parent skill. `null` if there is no parent. Read-only; derived from the parent record. |

### SkillUpsertDto (request — create and update)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Ignored on create. Must match the `{id}` path parameter on update. |
| `name` | `string` | Yes | Display name of the skill. Maximum 100 characters. |
| `parentSkillId` | `integer \| null` | No | ID of an existing skill to use as the parent. `null` or `0` means no parent (root skill). |

---

## Business Rules

| Rule | Details |
|---|---|
| Parent must exist | If `parentSkillId` is provided and is non-zero, a skill with that ID must already exist in the database. Creating or updating a skill with a non-existent parent ID returns `400 Bad Request`. |
| `parentSkillId` of `0` treated as null | A `parentSkillId` value of `0` is mapped to `null` during persistence, making the skill a root skill. |
| Skills are returned ordered alphabetically | `GET /Api/Skills` returns all skills sorted ascending by `name`. |
| Skills with children cannot be deleted | If the target skill has one or more child skills, deletion returns `400 Bad Request`. All children must be removed first. |
| Non-existent skills cannot be deleted | Attempting to delete a skill that does not exist returns `400 Bad Request`. |
| Non-existent skills cannot be updated | Attempting to update a skill that does not exist returns `400 Bad Request`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/Api/Skills` | Create a new skill. |
| `PUT` | `/Api/Skills/{id}` | Update an existing skill. |
| `GET` | `/Api/Skills/{id}` | Retrieve a single skill by ID. |
| `GET` | `/Api/Skills` | Retrieve all skills ordered by name. |
| `DELETE` | `/Api/Skills/{id}` | Delete a skill. |

---

### POST /Api/Skills

Creates a new skill, optionally nested under a parent skill.

#### Request

```http
POST /Api/Skills
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "TypeScript",      // display name of the skill; required, max 100 characters
  "parentSkillId": 3         // ID of the parent skill; null or 0 means root (top-level) skill
}
```

#### Success Response — 201 Created

Returns the created skill. A `Location` header points to the new resource (`/Api/Skills/{id}`).

```jsonc
{
  "id": 10,                  // auto-assigned primary key of the new skill
  "name": "TypeScript",      // display name of the skill
  "parentSkillId": 3,        // primary key of the parent skill; null if root
  "parentSkillName": "JavaScript" // display name of the parent skill; null if root
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `parentSkillId` is provided, non-zero, and no skill with that ID exists. |
| `400 Bad Request` | `name` is missing or exceeds 100 characters. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /Api/Skills/{id}

Updates an existing skill's name and/or parent.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the skill to update. Overrides any `id` value in the request body. |

#### Request

```http
PUT /Api/Skills/10
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "TypeScript 5",    // updated display name; required, max 100 characters
  "parentSkillId": null      // null or 0 = promote to root skill; non-zero = reassign parent
}
```

#### Success Response — 200 OK

Returns the updated skill.

```jsonc
{
  "id": 10,                  // primary key of the updated skill
  "name": "TypeScript 5",    // updated display name
  "parentSkillId": null,     // null — skill is now a root skill
  "parentSkillName": null    // null because there is no parent
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No skill exists with the given `{id}`. |
| `400 Bad Request` | `parentSkillId` is provided, non-zero, and no skill with that ID exists. |
| `400 Bad Request` | `name` is missing or exceeds 100 characters. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Skills/{id}

Retrieves a single skill by its primary key.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the skill to retrieve. |

#### Request

```http
GET /Api/Skills/10
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 10,                      // primary key of the skill
  "name": "TypeScript",          // display name of the skill
  "parentSkillId": 3,            // ID of the parent skill; null if root
  "parentSkillName": "JavaScript" // display name of the parent skill; null if root
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No skill exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Skills

Returns all skills, sorted alphabetically by name.

#### Request

```http
GET /Api/Skills
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no skills exist.

```jsonc
[
  {
    "id": 3,                   // primary key of the skill
    "name": "JavaScript",      // display name of the skill
    "parentSkillId": null,     // null — this is a root skill
    "parentSkillName": null    // null because there is no parent
  },
  {
    "id": 10,                      // primary key of the skill
    "name": "TypeScript",          // display name of the skill
    "parentSkillId": 3,            // ID of the parent skill
    "parentSkillName": "JavaScript" // display name of the parent skill
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /Api/Skills/{id}

Deletes a skill. The skill must have no child skills and must exist.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the skill to delete. |

#### Request

```http
DELETE /Api/Skills/10
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No skill exists with the given `id`. |
| `400 Bad Request` | The skill has one or more child skills and cannot be deleted. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                         // mirrors the HTTP status code
  "title": "No parent Skill found by provided ID",       // human-readable error message
  "instance": "/Api/Skills",                             // request path where the error occurred
  "detail": "..."                                        // stack trace; only present in development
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
| Create a root skill | `POST` with `name: "Go"`, `parentSkillId: null` | `201 Created` with the new skill; `parentSkillName` is `null` |
| Create a child skill with valid parent | `POST` with `name: "TypeScript"`, `parentSkillId: 3` (exists) | `201 Created` with the new skill; `parentSkillName` populated |
| Create a skill with non-existent parent | `POST` with `parentSkillId: 999` (does not exist) | `400 Bad Request` — no parent skill found |
| Create a skill with `parentSkillId: 0` | `POST` with `parentSkillId: 0` | `201 Created`; treated as root skill (`parentSkillId` stored as `null`) |
| Create a skill with missing name | `POST` with no `name` field | `400 Bad Request` — validation failure |
| Create a skill with name exceeding 100 chars | `POST` with `name` of 101 characters | `400 Bad Request` — validation failure |
| Update an existing skill's name | `PUT /Api/Skills/10` with a new `name` | `200 OK` with updated skill |
| Update a skill to be a root (remove parent) | `PUT /Api/Skills/10` with `parentSkillId: null` | `200 OK`; `parentSkillId` and `parentSkillName` become `null` |
| Update a skill with a non-existent parent | `PUT /Api/Skills/10` with `parentSkillId: 999` (does not exist) | `400 Bad Request` — no parent skill found |
| Update a skill that does not exist | `PUT /Api/Skills/999` | `400 Bad Request` — no skill found by provided ID |
| Get a skill that exists | `GET /Api/Skills/10`, skill with ID 10 exists | `200 OK` with the skill record |
| Get a skill that does not exist | `GET /Api/Skills/999`, no skill with ID 999 | `404 Not Found` |
| Get all skills when records exist | `GET /Api/Skills` | `200 OK` with array sorted alphabetically by name |
| Get all skills when table is empty | `GET /Api/Skills`, no skills in the database | `200 OK` with empty array `[]` |
| Delete a leaf skill (no children) | `DELETE /Api/Skills/10`, skill has no child skills | `204 No Content` |
| Delete a skill that has children | `DELETE /Api/Skills/3`, skill has child skills | `400 Bad Request` — cannot be removed due to data dependency |
| Delete a skill that does not exist | `DELETE /Api/Skills/999`, no such skill | `400 Bad Request` — no skill found by provided ID |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role (standard user) | Any request with a valid token but non-HR/Admin role | `403 Forbidden` |
