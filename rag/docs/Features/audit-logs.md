# Audit Logs API

## Feature Overview

Provides read-only access to the system audit trail. Every mutation on tracked entities (leave applications, profiles, team history, etc.) is recorded as an audit log entry capturing the before and after state, the entity affected, and the identity of the user who performed the action.

**Base path:** `/api/AuditLogs`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** HR | Admin

---

## Data Model

### AuditLogDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `tableName` | `string` | — | Name of the entity type that was mutated (e.g. `"LeaveApplication"`). Corresponds to an `AuditableEntityType` display name. |
| `actionType` | `string` | — | The operation that was performed (e.g. `"Added"`, `"Modified"`, `"Deleted"`). |
| `timeStamp` | `string (datetime)` | — | UTC timestamp of when the action occurred, serialized as a string. |
| `entityId` | `integer` | — | Primary key of the entity record that was mutated. |
| `employeeId` | `integer \| null` | — | ID of the employee the entity belongs to. `null` for entity types that are not employee-scoped. |
| `employeeName` | `string \| null` | — | Display name of the employee the entity belongs to. `null` when `employeeId` is `null`. |
| `performerId` | `integer` | — | ID of the user who performed the action. |
| `performerName` | `string` | — | Display name of the user who performed the action. |
| `oldValues` | `object \| null` | — | Key-value map of the fields and their values before the action. `null` for create operations. |
| `newValues` | `object \| null` | — | Key-value map of the fields and their values after the action. `null` for delete operations. |

### EnumDto (used by GET /EntityName)

| Field | Type | Required | Description |
|---|---|---|---|
| `value` | `integer` | — | Numeric enum value of the auditable entity type. |
| `name` | `string` | — | Display name of the auditable entity type (e.g. `"LeaveApplication"`). |

---

## Business Rules

| Rule | Details |
|---|---|
| Read-only resource | The audit log API exposes no create, update, or delete endpoints. Entries are written internally by the database context whenever a tracked entity is mutated. |
| `entityType = 0` returns all logs | When `GET /api/AuditLogs/{entityType}` is called with `entityType = 0`, the service treats this as "no filter" and returns the full audit log, identical to `GET /api/AuditLogs`. |
| Entity filter uses display name | Filtering by entity type converts the integer `entityType` path parameter to the corresponding `AuditableEntityType` enum display name and matches it against `TableName`. If the integer does not correspond to a defined enum value, `Enum.GetName` returns `null` and the query returns no results. |
| Global query filter ignored | Both repository queries use `IgnoreQueryFilters()`, so audit entries referencing soft-deleted users or entities are still returned. |
| Results ordered by timestamp descending | All queries order results by `TimeStamp` descending so the most recent activity appears first. |
| Old/new values stored as JSON | `OldValues` and `NewValues` are persisted as serialized JSON in the database and deserialized back to `Dictionary<string, object>` on read. |
| `EmployeeName` may be null | For entity types that are not employee-scoped (e.g. `Role`/`User`), `Employee` is `null` and `EmployeeName` maps to `null`. |

---

## Auditable Entity Types

The following entity types are tracked. Pass the `Value` as the `{entityType}` path parameter on `GET /api/AuditLogs/{entityType}`.

| Value | Name |
|---|---|
| `1` | `LeaveApplication` |
| `2` | `ExtraWorkApplication` |
| `3` | `RemoteWorkApplication` |
| `4` | `NocApplication` |
| `5` | `Profile` |
| `6` | `ProfilePersonalInfo` |
| `7` | `ProfileEducationInfo` |
| `8` | `ProfileSkillInfo` |
| `9` | `ProfileContactInfo` |
| `10` | `TeamHistory` |
| `11` | `User` (display name: `Role`) |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/AuditLogs` | Retrieve all audit log entries across all entity types. |
| `GET` | `/api/AuditLogs/{entityType}` | Retrieve audit log entries filtered to a specific entity type. |
| `GET` | `/api/AuditLogs/EntityName` | Retrieve the list of auditable entity type names and their integer values. |

---

### GET /api/AuditLogs

Returns every audit log entry in the system, ordered by timestamp descending.

#### Request

```http
GET /api/AuditLogs
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no audit entries exist.

```jsonc
[
  {
    "id": 101,                              // auto-assigned primary key of this audit entry
    "tableName": "LeaveApplication",        // entity type that was mutated
    "actionType": "Modified",               // operation performed: Added, Modified, or Deleted
    "timeStamp": "06/09/2026 10:30:00",    // UTC timestamp of the action, serialized as string
    "entityId": 55,                         // primary key of the entity record that was mutated
    "employeeId": 12,                       // ID of the employee the entity belongs to; null if not applicable
    "employeeName": "John Smith",           // display name of the employee; null if not applicable
    "performerId": 7,                       // ID of the user who performed the action
    "performerName": "Jane Doe",            // display name of the user who performed the action
    "oldValues": {                          // field values before the action; null for create operations
      "Status": "Pending",
      "FromDate": "2026-06-15"
    },
    "newValues": {                          // field values after the action; null for delete operations
      "Status": "Approved",
      "FromDate": "2026-06-15"
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/AuditLogs/{entityType}

Returns audit log entries for a specific entity type, identified by its integer enum value. Passing `0` returns all entries (same behavior as `GET /api/AuditLogs`).

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `entityType` | `integer` | Numeric value of the `AuditableEntityType` enum. Pass `0` to return all entries. |

#### Request

```http
GET /api/AuditLogs/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of entries whose `tableName` matches the display name of the given `entityType`. Empty array `[]` if no matching entries exist or the integer does not map to a defined enum value.

```jsonc
[
  {
    "id": 101,                              // auto-assigned primary key of this audit entry
    "tableName": "LeaveApplication",        // entity type that was mutated; matches the filter
    "actionType": "Added",                  // operation performed: Added, Modified, or Deleted
    "timeStamp": "06/09/2026 09:00:00",    // UTC timestamp of the action, serialized as string
    "entityId": 55,                         // primary key of the entity record that was mutated
    "employeeId": 12,                       // ID of the employee the entity belongs to
    "employeeName": "John Smith",           // display name of the employee
    "performerId": 12,                      // ID of the user who performed the action (same as employee for self-submissions)
    "performerName": "John Smith",          // display name of the user who performed the action
    "oldValues": null,                      // null for create (Added) operations — no prior state
    "newValues": {                          // field values of the newly created entity
      "Status": "Pending",
      "FromDate": "2026-06-20",
      "ToDate": "2026-06-22"
    }
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/AuditLogs/EntityName

Returns the list of all auditable entity type names and their corresponding integer values. Use the returned `value` fields as the `{entityType}` parameter on `GET /api/AuditLogs/{entityType}`.

#### Request

```http
GET /api/AuditLogs/EntityName
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of all defined `AuditableEntityType` enum entries.

```jsonc
[
  {
    "value": 1,                        // integer enum value — pass this as {entityType} to filter logs
    "name": "LeaveApplication"         // display name of the entity type
  },
  {
    "value": 2,
    "name": "ExtraWorkApplication"
  },
  {
    "value": 3,
    "name": "RemoteWorkApplication"
  },
  {
    "value": 4,
    "name": "NocApplication"
  },
  {
    "value": 5,
    "name": "Profile"
  },
  {
    "value": 6,
    "name": "ProfilePersonalInfo"
  },
  {
    "value": 7,
    "name": "ProfileEducationInfo"
  },
  {
    "value": 8,
    "name": "ProfileSkillInfo"
  },
  {
    "value": 9,
    "name": "ProfileContactInfo"
  },
  {
    "value": 10,
    "name": "TeamHistory"
  },
  {
    "value": 11,
    "name": "Role"                     // enum field name is "User" but display name is "Role"
  }
]
```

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
  "status": 403,                              // mirrors the HTTP status code
  "title": "You are not allowed to do this", // human-readable error message
  "instance": "/api/AuditLogs",              // request path where the error occurred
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
| Get all logs when entries exist | `GET /api/AuditLogs`, audit entries are present | `200 OK` with array of all entries ordered newest first |
| Get all logs when no entries exist | `GET /api/AuditLogs`, empty audit table | `200 OK` with empty array `[]` |
| Filter by valid entity type | `GET /api/AuditLogs/1` (`LeaveApplication`) | `200 OK` with only `LeaveApplication` entries, ordered newest first |
| Filter by entity type with no entries | `GET /api/AuditLogs/4` (`NocApplication`), no NOC entries exist | `200 OK` with empty array `[]` |
| Filter with entityType = 0 | `GET /api/AuditLogs/0` | `200 OK` with all entries (same as `GET /api/AuditLogs`) |
| Filter by undefined entity type integer | `GET /api/AuditLogs/999`, 999 is not a valid `AuditableEntityType` value | `200 OK` with empty array `[]` (no match for null table name) |
| Get entity names | `GET /api/AuditLogs/EntityName` | `200 OK` with array of 11 `EnumDto` objects |
| Logs include entries for soft-deleted users | `GET /api/AuditLogs`, performer or employee is soft-deleted | `200 OK` — soft-deleted users are included because `IgnoreQueryFilters()` is applied |
| Create action has null oldValues | `GET /api/AuditLogs`, entry with `actionType = "Added"` | `200 OK` — `oldValues` is `null`, `newValues` contains the created fields |
| Delete action has null newValues | `GET /api/AuditLogs`, entry with `actionType = "Deleted"` | `200 OK` — `newValues` is `null`, `oldValues` contains the deleted fields |
| Non-employee-scoped entity has null employeeName | `GET /api/AuditLogs/11` (`Role`/`User` type entries) | `200 OK` — `employeeId` and `employeeName` are `null` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role — standard user | Any request with a valid token belonging to a User or Team role | `403 Forbidden` |
| Insufficient role — EM role | Any request with a valid token belonging to an EM role | `403 Forbidden` |
