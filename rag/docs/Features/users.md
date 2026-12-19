# Users API

## Feature Overview

Manages user accounts within the attendance system. Covers creating, reading, updating, and soft-deleting users, as well as querying team memberships, attendance and leave statistics, profiles, trainings, and role lookups.

**Base path:** `/api/Users`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR for most operations. Some endpoints are accessible to Team leads (Team), Engineering Managers (EM), and any authenticated user (StandardUser). Per-endpoint differences are noted below.

---

## Data Model

### UserDto

Returned by most single-user reads and list endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `name` | `string` | Yes | Full name of the user. |
| `displayName` | `string` | No | Preferred display name (may differ from `name`). |
| `attSysUserId` | `integer` | Yes | ID of the user in the external attendance hardware system. Must be valid in the attendance source system. |
| `email` | `string` | Yes | Corporate email address. |
| `role` | `integer (Role enum)` | Yes | Role assigned to the user: `1`=Admin, `2`=HR, `3`=User, `4`=Team, `5`=Guest, `6`=EM. |
| `joiningDate` | `string (datetime)` | No | Date the user joined the company. |
| `lastWorkingDate` | `string (datetime)` | No | Last working date if the user has left; `null` for active employees. |
| `isActive` | `boolean` | — | Whether the user is currently active. |
| `clientEmail` | `string` | No | Email used to communicate with the client. |
| `hideEmail` | `boolean` | — | Whether the user's email is hidden from non-admin views. |
| `isSetLeaveBalanceToZero` | `boolean` | — | Whether the user's leave balance is reset to zero. |
| `isRemoteWorkDisabled` | `boolean` | No | Whether remote work is disabled for this user. `null` means not explicitly set. |
| `departmentId` | `integer` | No | ID of the department this user belongs to. |
| `created` | `string (datetime)` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update. Read-only. |
| `creatorId` | `integer` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the record. Read-only. |
| `lastModifierName` | `string` | — | Display name of the last modifier. Read-only. |

### UserWithTeamDto

Extends `UserDto` with team membership data. Returned by list endpoints and `PUT`.

| Field | Type | Required | Description |
|---|---|---|---|
| *(all `UserDto` fields)* | | | |
| `teams` | `array of TeamDto` | — | Teams the user is currently assigned to. |

### UserUpsertDto (Request Body for POST and PUT)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes (PUT only) | Must match the `{id}` path parameter on `PUT`. |
| `name` | `string` | Yes | Full name of the user. |
| `displayName` | `string` | No | Preferred display name stored on the user's profile. |
| `email` | `string` | Yes | Corporate email address. Must be a valid email format. |
| `role` | `integer (Role enum)` | Yes | Role to assign. See `Role` enum values above. |
| `attSysUserId` | `integer` | Yes | ID in the external attendance hardware system. Validated against the source system. |
| `isActive` | `boolean` | No | Active status of the user. |
| `hideEmail` | `boolean` | No | Whether to hide the user's email in non-admin views. |
| `clientEmail` | `string` | No | Client-facing email address. |
| `joiningDate` | `string (datetime)` | Yes | Date the user joined the company. Used to generate the employee ID. |
| `departmentId` | `integer` | Yes | ID of the department. Must reference an existing department. Used to generate the employee ID. |
| `lastWorkingDate` | `string (datetime)` | No | Last working date; leave `null` for current employees. |
| `isSetLeaveBalanceToZero` | `boolean` | No | Whether to reset the user's leave balance to zero. |
| `isRemoteWorkDisabled` | `boolean` | No | Whether remote work is disabled for the user. |

### TeamMemberDto

Returned by the `/TeamMembers` endpoints.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | User ID. |
| `name` | `string` | — | Full name. |
| `displayName` | `string` | — | Preferred display name. |
| `email` | `string` | — | Email address. |
| `designation` | `string` | — | Job designation from the user's profile. |
| `role` | `string` | — | Role label (e.g. `"User"`, `"Team"`). |
| `teamNames` | `array of string` | — | Names of all teams the member belongs to. |
| `isActive` | `boolean` | — | Whether the member is currently active. |

### UserAttendanceStatDto

Returned by `GET /AttendanceStatistics/{userId}`.

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | User ID. |
| `totalWorkingDays` | `number (double)` | Total working days counted for the user. |
| `officePresence` | `number (float)` | Number of days the user was present in the office. |
| `lateEntries` | `integer` | Number of days the user checked in after the grace period. |
| `lessHours` | `integer` | Number of days the user worked fewer hours than required. |

### UserLeaveStatDto

Returned by `GET /LeaveStatistics/{userId}`.

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | User ID. |
| `forwardedLeave` | `number (float)` | Leave days carried forward from the previous year. |
| `currentYearLeave` | `number (float)` | Leave days accrued in the current year. |
| `totalAvailableLeaves` | `number (float)` | Total leave days available (forwarded + current year). |
| `casualLeaves` | `number (float)` | Casual leave days taken. |
| `remainingLeaves` | `number (float)` | Remaining leave balance. |
| `sickLeaves` | `number (float)` | Sick leave days taken. |
| `parentalLeaves` | `number (float)` | Parental leave days taken. |
| `unpaidLeaves` | `number (float)` | Unpaid leave days taken. |
| `leavesAvailed` | `number (float)` | Total leave days availed across all types. |
| `extraWorkingDays` | `number (float)` | Extra working days credited to the user. |

### UserTrainingDto

Returned by `GET /{userId}/Trainings`.

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | Record ID. |
| `userId` | `integer` | ID of the user this training record belongs to. |
| `trainingId` | `integer` | ID of the training programme. |
| `title` | `string` | Title of the training. |
| `organizer` | `string` | Organization that conducted the training. |
| `duration` | `string` | Duration of the training (human-readable string). |
| `description` | `string` | Description of the training content. |
| `startDate` | `string (datetime)` | Date the training started. |

### EnumDto

Returned by `GET /Roles`.

| Field | Type | Description |
|---|---|---|
| `value` | `integer` | Numeric value of the role enum member. |
| `name` | `string` | Display name of the role (e.g. `"Admin"`, `"HR"`). |

---

## Business Rules

| Rule | Details |
|---|---|
| AttSysUserId must be valid on create | When creating a user, `attSysUserId` is verified against the external attendance source system. If it does not exist there, the request fails with `400 Bad Request`. |
| AttSysUserId must be valid on update | On update, if `attSysUserId` has changed from the stored value it is re-validated against the attendance source system. If unchanged, validation is skipped. |
| Department must exist on create and update | `departmentId` must reference an existing department record. If not found, the request fails with `400 Bad Request`. |
| Employee ID is auto-generated on create | A new user's profile receives an employee ID of the format `{YY}{MM}{DeptCode}{NNN}` derived from `joiningDate` and the department code. If `joiningDate` is null, no employee ID is assigned. |
| Create is transactional | User creation and profile creation happen inside a single database transaction. If either step fails, the entire operation is rolled back. |
| Delete is soft-delete | Deleting a user marks the record with `IsDeleted = true` (via the repository's `RemoveAsync`). Hard deletes are forbidden. |
| Update user not found | If the user ID in `UserUpsertDto` does not match any existing user, `412 Precondition Failed` is returned. |
| URL and body ID must match on update | On `PUT /{id}`, the `{id}` path parameter and the `id` field in the request body must be identical. If they differ, `400 Bad Request` is returned before any service call is made. |
| Team member access is role-gated | `GET /{userId}/TeamMembers` and `GET /{userId}/TeamMembers/Details` require at minimum the `IsHrOrAdminOrTeamOrEm` policy. An EM caller also sees members of all teams belonging to clients they manage. |
| Statistics require permission | `GET /AttendanceStatistics/{userId}` and `GET /LeaveStatistics/{userId}` perform an internal permission check: the caller must be HR, Admin, the target user themselves, a team lead in the same team, or an EM managing a client that the user belongs to. Failure returns `403 Forbidden`. |
| User not found on statistics | If the target user ID does not exist, `412 Precondition Failed` is returned. |
| Active profiles exclude Guest and non-active teams | `GET /Active/Profiles` and `GET /Active/Profiles/Short` only include users who are active and have at least one active team history entry that is not the "Guest" team. |
| Active short profiles exclude non-engineers | `GET /Active/Profiles/Short` additionally excludes profiles whose primary team is Management, Admin, Staff, or Security. |
| Trainings return 404 if none found | `GET /{userId}/Trainings` returns `404 Not Found` if no training records are found for the user. |
| User events are published on CUD operations | Creating, updating, and deleting a user each publish a message to the event topic so that downstream systems (e.g. leave service) stay in sync. |

---

## Endpoints

| Method | Path | Description | Required Role |
|---|---|---|---|
| `GET` | `/api/Users` | Get all users with team data. | HR, Admin |
| `GET` | `/api/Users/Current` | Get all active, non-guest users with team data. | HR, Admin |
| `GET` | `/api/Users/{id}` | Get a single user by ID. | HR, Admin |
| `GET` | `/api/Users/{id}/Details` | Get detailed user info including profile and teams. | HR, Admin |
| `GET` | `/api/Users/{id}/Teams` | Get teams for a user. | Any authenticated user |
| `POST` | `/api/Users` | Create a new user. | HR, Admin |
| `PUT` | `/api/Users/{id}` | Update an existing user. | HR, Admin |
| `DELETE` | `/api/Users/{id}` | Soft-delete a user. | HR, Admin |
| `GET` | `/api/Users/{userId}/TeamMembers` | Get active team members of a user. | HR, Admin, Team, EM |
| `GET` | `/api/Users/{userId}/TeamMembers/Details` | Get detailed team member info for a user. | HR, Admin, Team, EM |
| `GET` | `/api/Users/Active/Profiles` | Get full profiles for all active non-guest users. | Any authenticated user |
| `GET` | `/api/Users/Active/Profiles/Short` | Get short profiles for active engineer users. | Any authenticated user |
| `GET` | `/api/Users/Roles` | Get all available user roles as enum list. | Any authenticated user |
| `GET` | `/api/Users/AttendanceStatistics/{userId}` | Get attendance statistics for a user. | HR, Admin |
| `GET` | `/api/Users/LeaveStatistics/{userId}` | Get leave statistics for a user. | HR, Admin |
| `GET` | `/api/Users/{userId}/Trainings` | Get training records for a user. | Any authenticated user |
| `GET` | `/api/Users/Roles/{role}` | Get all users with a specific role. | Any authenticated user |

---

### GET /api/Users

Returns all users (active and inactive) with their team assignments, ordered by active status descending then by name.

#### Request

```http
GET /api/Users
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 1,                             // auto-assigned primary key
    "name": "Alice Smith",               // full name
    "displayName": "Alice",              // preferred display name
    "attSysUserId": 1001,               // ID in the external attendance hardware system
    "email": "alice@company.com",        // corporate email address
    "role": 2,                           // role enum: 1=Admin, 2=HR, 3=User, 4=Team, 5=Guest, 6=EM
    "joiningDate": "2021-03-15T00:00:00Z", // date the user joined
    "lastWorkingDate": null,             // last working date; null = still active
    "isActive": true,                    // true = currently active
    "clientEmail": null,                 // client-facing email; null if not applicable
    "hideEmail": false,                  // whether email is hidden from non-admin views
    "isSetLeaveBalanceToZero": false,    // whether leave balance is reset to zero
    "isRemoteWorkDisabled": null,        // null = not explicitly set
    "departmentId": 3,                   // ID of the user's department
    "created": "2021-03-15T09:00:00Z",  // UTC timestamp of record creation
    "lastModified": null,                // UTC timestamp of last update; null if never updated
    "creatorId": 1,                      // ID of the user who created this record
    "creatorName": "Admin User",         // display name of the creator
    "lastModifierId": null,              // ID of the last modifier; null if never updated
    "lastModifierName": null,            // display name of the last modifier; null if never updated
    "teams": [
      {
        "id": 5,                         // team primary key
        "name": "Backend",               // team name
        "teamEmail": "backend@company.com", // team email address
        "isActive": true                 // whether the team is active
      }
    ]
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/Current

Returns only active users who have at least one non-guest team assignment, with their team data.

#### Request

```http
GET /api/Users/Current
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of `UserWithTeamDto` objects (same shape as `GET /api/Users`) filtered to active, non-guest users only.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{id}

Retrieves a single user by their ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user to retrieve. |

#### Request

```http
GET /api/Users/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                              // auto-assigned primary key
  "name": "Alice Smith",                // full name
  "displayName": "Alice",              // preferred display name
  "attSysUserId": 1001,                // ID in the external attendance hardware system
  "email": "alice@company.com",         // corporate email address
  "role": 2,                            // role enum value
  "joiningDate": "2021-03-15T00:00:00Z", // date the user joined
  "lastWorkingDate": null,              // last working date; null = still active
  "isActive": true,                     // true = currently active
  "clientEmail": null,                  // client-facing email
  "hideEmail": false,                   // whether email is hidden from non-admin views
  "isSetLeaveBalanceToZero": false,     // whether leave balance is reset to zero
  "isRemoteWorkDisabled": null,         // null = not explicitly set
  "departmentId": 3,                    // ID of the user's department
  "created": "2021-03-15T09:00:00Z",   // UTC timestamp of record creation
  "lastModified": null,                 // UTC timestamp of last update; null if never updated
  "creatorId": 1,                       // ID of the creator
  "creatorName": "Admin User",          // display name of the creator
  "lastModifierId": null,               // ID of the last modifier
  "lastModifierName": null              // display name of the last modifier
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No user exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{id}/Details

Retrieves detailed user information including their profile and team list.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user to retrieve. |

#### Request

```http
GET /api/Users/1/Details
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                              // auto-assigned primary key
  "name": "Alice Smith",                // full name
  "displayName": "Alice",              // preferred display name
  "attSysUserId": 1001,                // ID in the external attendance hardware system
  "email": "alice@company.com",         // corporate email address
  "role": 2,                            // role enum value
  "joiningDate": "2021-03-15T00:00:00Z", // date the user joined
  "lastWorkingDate": null,              // last working date; null = still active
  "isActive": true,                     // true = currently active
  "clientEmail": null,                  // client-facing email
  "hideEmail": false,                   // whether email is hidden from non-admin views
  "isSetLeaveBalanceToZero": false,     // whether leave balance is reset to zero
  "isRemoteWorkDisabled": null,         // null = not explicitly set
  "departmentId": 3,                    // ID of the user's department
  "created": "2021-03-15T09:00:00Z",   // UTC timestamp of record creation
  "lastModified": null,                 // UTC timestamp of last update; null if never updated
  "creatorId": 1,                       // ID of the creator
  "creatorName": "Admin User",          // display name of the creator
  "lastModifierId": null,               // ID of the last modifier
  "lastModifierName": null,             // display name of the last modifier
  "teams": [                            // list of teams the user currently belongs to
    {
      "id": 5,                          // team primary key
      "name": "Backend",                // team name
      "isActive": true                  // whether the team is active
    }
  ],
  "profile": {                          // full profile data; null if no profile exists
    "id": 10,                           // profile primary key
    "userId": 1,                        // owning user's ID
    "name": "Alice Smith",              // name as stored on the profile
    "displayName": "Alice",             // display name stored on the profile
    "designation": "Senior Engineer",   // job designation
    "email": "alice@company.com",       // email on the profile
    "employeeId": "2103ENG001"          // auto-generated employee ID
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No user exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{id}/Teams

Returns the list of teams the user belongs to based on their team history.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user. |

#### Request

```http
GET /api/Users/1/Teams
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 5,                            // team primary key
    "name": "Backend",                  // team name
    "teamEmail": "backend@company.com", // team email address
    "clientEmail": "client@example.com", // client email associated with the team
    "clientId": 2,                      // ID of the client this team belongs to; null if none
    "isActive": true,                   // whether the team is currently active
    "isRemoteWorkDisabled": false,      // whether remote work is disabled for this team
    "started": "2022-01-01T00:00:00Z"  // date the team was started
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No user exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /api/Users

Creates a new user record together with a profile. The operation is transactional — if profile creation fails the user is not persisted.

#### Request

```http
POST /api/Users
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "Bob Jones",                  // required; full name of the new user
  "displayName": "Bob",                 // optional; preferred display name for the profile
  "email": "bob@company.com",           // required; must be a valid email address
  "role": 3,                            // required; role enum: 1=Admin, 2=HR, 3=User, 4=Team, 5=Guest, 6=EM
  "attSysUserId": 1042,                 // required; must exist in the attendance source system
  "isActive": true,                     // optional; defaults to false if omitted
  "hideEmail": false,                   // optional; whether to hide email from non-admin views
  "clientEmail": null,                  // optional; client-facing email address
  "joiningDate": "2024-01-08T00:00:00Z", // required; used to generate the employee ID
  "departmentId": 3,                    // required; must reference an existing department
  "lastWorkingDate": null,              // optional; null for current employees
  "isSetLeaveBalanceToZero": false,     // optional; whether to reset leave balance to zero
  "isRemoteWorkDisabled": null          // optional; null = not explicitly set
}
```

#### Success Response — 201 Created

Returns the created user. A `Location` header points to `GET /api/Users/{id}`.

```jsonc
{
  "id": 42,                             // auto-assigned primary key of the new user
  "name": "Bob Jones",                  // full name
  "displayName": "Bob",                 // preferred display name
  "attSysUserId": 1042,                 // ID in the external attendance hardware system
  "email": "bob@company.com",           // corporate email address
  "role": 3,                            // role enum value
  "joiningDate": "2024-01-08T00:00:00Z", // joining date
  "lastWorkingDate": null,              // last working date; null = still active
  "isActive": true,                     // active status
  "clientEmail": null,                  // client-facing email
  "hideEmail": false,                   // email visibility flag
  "isSetLeaveBalanceToZero": false,     // leave balance zero flag
  "isRemoteWorkDisabled": null,         // remote work disabled flag
  "departmentId": 3,                    // department ID
  "created": "2024-01-08T10:00:00Z",   // UTC timestamp of record creation
  "lastModified": null,                 // null on first creation
  "creatorId": 1,                       // ID of the user who performed this action
  "creatorName": "Admin User",          // display name of the creator
  "lastModifierId": null,               // null on first creation
  "lastModifierName": null              // null on first creation
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `attSysUserId` does not exist in the attendance source system. |
| `400 Bad Request` | `departmentId` does not reference an existing department. |
| `400 Bad Request` | A required field is missing or fails validation (name, email, role, attSysUserId, joiningDate, departmentId). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/Users/{id}

Updates an existing user and their profile. If the user has no profile yet, a minimal one is created automatically.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/Users/42
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 42,                             // must match the {id} path parameter
  "name": "Bob Jones",                  // required; full name
  "displayName": "Bobby",               // optional; updated display name
  "email": "bob@company.com",           // required; valid email address
  "role": 3,                            // required; role enum value
  "attSysUserId": 1042,                 // required; validated against attendance source if changed
  "isActive": true,                     // active status
  "hideEmail": false,                   // email visibility flag
  "clientEmail": null,                  // client-facing email
  "joiningDate": "2024-01-08T00:00:00Z", // required; joining date
  "departmentId": 3,                    // required; must reference an existing department
  "lastWorkingDate": null,              // last working date; null for current employees
  "isSetLeaveBalanceToZero": false,     // leave balance zero flag
  "isRemoteWorkDisabled": null          // remote work disabled flag
}
```

#### Success Response — 200 OK

Returns the updated user with team data.

```jsonc
{
  "id": 42,                              // primary key
  "name": "Bob Jones",                   // updated full name
  "displayName": "Bobby",                // updated display name
  "attSysUserId": 1042,                  // attendance system ID
  "email": "bob@company.com",            // corporate email
  "role": 3,                             // role enum value
  "joiningDate": "2024-01-08T00:00:00Z", // joining date
  "lastWorkingDate": null,               // last working date
  "isActive": true,                      // active status
  "clientEmail": null,                   // client-facing email
  "hideEmail": false,                    // email visibility flag
  "isSetLeaveBalanceToZero": false,      // leave balance zero flag
  "isRemoteWorkDisabled": null,          // remote work disabled flag
  "departmentId": 3,                     // department ID
  "created": "2024-01-08T10:00:00Z",    // UTC timestamp of original creation
  "lastModified": "2024-06-10T08:30:00Z", // UTC timestamp of this update
  "creatorId": 1,                        // ID of the original creator
  "creatorName": "Admin User",           // display name of the creator
  "lastModifierId": 1,                   // ID of the user who performed this update
  "lastModifierName": "Admin User",      // display name of the last modifier
  "teams": []                            // current team memberships after the update
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `attSysUserId` has changed and does not exist in the attendance source system. |
| `400 Bad Request` | `departmentId` does not reference an existing department. |
| `400 Bad Request` | A required field is missing or fails validation. |
| `412 Precondition Failed` | No user exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/Users/{id}

Soft-deletes a user by setting their `IsDeleted` flag to `true`. No data is permanently removed.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user to delete. |

#### Request

```http
DELETE /api/Users/42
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

### GET /api/Users/{userId}/TeamMembers

Returns the unique active team members across all teams the specified user belongs to. For EM callers, additionally includes members of all teams belonging to clients they manage.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose team members to retrieve. |

#### Request

```http
GET /api/Users/1/TeamMembers
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 7,                             // user ID of the team member
    "name": "Carol White",               // full name
    "displayName": "Carol",              // preferred display name
    "email": "carol@company.com",        // email address
    "designation": "Engineer",           // job designation from the profile
    "role": "User",                      // role label
    "teamNames": ["Backend", "Platform"], // names of teams the member belongs to
    "isActive": true                     // whether the member is currently active
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have at least the HR, Admin, Team, or EM role. |

---

### GET /api/Users/{userId}/TeamMembers/Details

Returns full `UserWithTeamDto` details for team members of the specified user. Applies the same EM-expansion logic as `GET /{userId}/TeamMembers`.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose team members to retrieve. |

#### Request

```http
GET /api/Users/1/TeamMembers/Details
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of `UserWithTeamDto` objects (same shape as `GET /api/Users`) filtered to the team members of the specified user.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have at least the HR, Admin, Team, or EM role. |

---

### GET /api/Users/Active/Profiles

Returns full profile view-only data for all active users with at least one active non-guest team. Results are sorted: Management first, then Admin, then engineers (by team name), then Staff, then Security.

#### Request

```http
GET /api/Users/Active/Profiles
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 10,                                    // profile primary key
    "userId": 1,                                 // owning user's ID
    "name": "Alice Smith",                       // full name
    "displayName": "Alice",                      // preferred display name
    "designation": "Senior Engineer",             // job designation
    "department": "Engineering",                  // department name
    "slackDisplayName": "alice.smith",           // Slack display name
    "slackMemberId": "U0123ABCD",                // Slack member ID
    "teamNames": ["Backend"],                    // list of team names the user belongs to
    "email": "alice@company.com",                // email address
    "mobileNumber": "+8801712345678",            // mobile number from the profile
    "gender": 1,                                 // gender enum value
    "photoFileName": "alice_photo.jpg",          // filename of the profile photo
    "bloodGroup": "B+",                          // blood group
    "role": "HR",                                // role label string
    "skills": [],                                // list of skills on the profile
    "educationalInstitutionNames": [],           // educational institution names
    "yearsOfExperienceAtCefalo": "3 years 2 months", // computed tenure at company
    "employeeId": "2103ENG001",                  // auto-generated employee ID
    "departmentId": 3,                           // department ID
    "departmentCode": "ENG"                      // department code
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/Active/Profiles/Short

Returns minimal profile data (ID, name, team names) for active engineer users. Excludes users in Management, Admin, Staff, and Security teams.

#### Request

```http
GET /api/Users/Active/Profiles/Short
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 10,                  // profile primary key
    "userId": 1,               // owning user's ID
    "name": "Alice Smith",     // full name
    "teamNames": ["Backend"],  // names of teams the user belongs to
    "created": "2021-03-15T09:00:00Z",  // UTC timestamp of record creation
    "lastModified": null                // UTC timestamp of last update
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/Roles

Returns the complete list of role enum values and their display names.

#### Request

```http
GET /api/Users/Roles
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  { "value": 1, "name": "Admin" },  // Admin role
  { "value": 2, "name": "HR" },     // HR role
  { "value": 3, "name": "User" },   // Standard user role
  { "value": 4, "name": "Team" },   // Team lead role
  { "value": 5, "name": "Guest" },  // Guest role
  { "value": 6, "name": "EM" }      // Engineering Manager role
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/AttendanceStatistics/{userId}

Returns attendance statistics for the specified user. Performs a permission check: the caller must be HR, Admin, the target user, a team lead in the same team, or an EM who manages a client the user belongs to.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose attendance statistics to retrieve. |

#### Request

```http
GET /api/Users/AttendanceStatistics/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                    // user ID the statistics belong to
  "totalWorkingDays": 22.0,   // total working days counted for the period
  "officePresence": 18.0,     // number of days present in the office
  "lateEntries": 3,           // number of late check-ins (after grace period)
  "lessHours": 2              // number of days with fewer hours than required
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No user exists with the given `userId`. |
| `403 Forbidden` | Authenticated user does not have permission to view this user's statistics. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/LeaveStatistics/{userId}

Returns leave balance and usage statistics for the specified user. Applies the same permission check as `GET /AttendanceStatistics/{userId}`.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user whose leave statistics to retrieve. |

#### Request

```http
GET /api/Users/LeaveStatistics/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                       // user ID the statistics belong to
  "forwardedLeave": 5.0,         // leave days carried forward from the previous year
  "currentYearLeave": 18.0,      // leave days accrued in the current year
  "totalAvailableLeaves": 23.0,  // total available leave days (forwarded + current year)
  "casualLeaves": 3.0,           // casual leave days taken
  "remainingLeaves": 15.0,       // remaining leave balance
  "sickLeaves": 2.0,             // sick leave days taken
  "parentalLeaves": 0.0,         // parental leave days taken
  "unpaidLeaves": 0.0,           // unpaid leave days taken
  "leavesAvailed": 5.0,          // total leave days availed across all types
  "extraWorkingDays": 1.0        // extra working days credited to the user
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No user exists with the given `userId`. |
| `403 Forbidden` | Authenticated user does not have permission to view this user's statistics. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/{userId}/Trainings

Returns the list of training records associated with a user.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `userId` | `integer` | ID of the user. |

#### Request

```http
GET /api/Users/1/Trainings
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 3,                              // training record primary key
    "userId": 1,                          // ID of the user this record belongs to
    "trainingId": 7,                      // ID of the training programme
    "title": "Advanced C# Development",   // title of the training
    "organizer": "Pluralsight",           // organization that conducted the training
    "duration": "10 hours",              // duration (human-readable string)
    "description": "Deep dive into async patterns and EF Core.", // training description
    "startDate": "2023-11-01T00:00:00Z"  // date the training started
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No training records exist for the given `userId`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/Roles/{role}

Returns all users assigned the specified role.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `role` | `integer` | Numeric value of the role enum (e.g. `2` for HR). |

#### Request

```http
GET /api/Users/Roles/2
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of `UserDto` objects. Empty array `[]` if no users have the specified role.

```jsonc
[
  {
    "id": 1,                              // user primary key
    "name": "Alice Smith",                // full name
    "email": "alice@company.com",         // email address
    "role": 2,                            // role enum value (matches the requested role)
    "isActive": true,                     // active status
    "attSysUserId": 1001,                 // attendance system ID
    "joiningDate": "2021-03-15T00:00:00Z", // joining date
    "lastWorkingDate": null,              // last working date
    "hideEmail": false,                   // email visibility flag
    "isSetLeaveBalanceToZero": false,     // leave balance zero flag
    "isRemoteWorkDisabled": null,         // remote work disabled flag
    "departmentId": 3,                    // department ID
    "created": "2021-03-15T09:00:00Z",   // UTC timestamp of record creation
    "lastModified": null,                 // UTC timestamp of last update
    "creatorId": 1,                       // ID of the creator
    "creatorName": "Admin User",          // display name of the creator
    "lastModifierId": null,               // ID of the last modifier
    "lastModifierName": null              // display name of the last modifier
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                            // mirrors the HTTP status code
  "title": "Attendance System Id doesn't exist in system",  // human-readable error message
  "instance": "/api/Users",                                 // request path where the error occurred
  "detail": "..."                                           // stack trace; only present in development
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
| Get all users as HR | `GET /api/Users` with HR token | `200 OK` with array of all users including inactive ones |
| Get all users as standard user | `GET /api/Users` with User role token | `403 Forbidden` |
| Get current users only | `GET /api/Users/Current` with HR token | `200 OK` with only active, non-guest users |
| Get user by valid ID | `GET /api/Users/1`, user with ID 1 exists | `200 OK` with the user |
| Get user by non-existent ID | `GET /api/Users/9999`, no user with ID 9999 | `404 Not Found` |
| Get user details | `GET /api/Users/1/Details`, user with ID 1 exists | `200 OK` with user, teams, and profile |
| Get teams for a user | `GET /api/Users/1/Teams` with any valid token | `200 OK` with the user's team list |
| Create user with valid attSysUserId | `POST /api/Users` with all required fields, attSysUserId valid in source system | `201 Created` with new user and `Location` header |
| Create user with invalid attSysUserId | `POST /api/Users`, `attSysUserId` not found in source system | `400 Bad Request` |
| Create user with non-existent departmentId | `POST /api/Users`, `departmentId` does not exist in DB | `400 Bad Request` |
| Create user missing required field | `POST /api/Users` without `name` | `400 Bad Request` |
| Create user with invalid email format | `POST /api/Users`, `email: "notanemail"` | `400 Bad Request` |
| Update user with matching IDs | `PUT /api/Users/42` with `"id": 42` in body, user exists | `200 OK` with updated user |
| Update user with mismatched IDs | `PUT /api/Users/42` with `"id": 99` in body | `400 Bad Request` — ID mismatch |
| Update user that does not exist | `PUT /api/Users/9999`, no user with that ID | `412 Precondition Failed` |
| Update user, change attSysUserId to valid value | `PUT /api/Users/42`, `attSysUserId` changed to one that exists in source | `200 OK` |
| Update user, change attSysUserId to invalid value | `PUT /api/Users/42`, changed `attSysUserId` not in source system | `400 Bad Request` |
| Delete existing user | `DELETE /api/Users/42`, user exists | `204 No Content`; user soft-deleted |
| Delete non-existent user | `DELETE /api/Users/9999`, no user with that ID | `204 No Content` (no error thrown by repository if not found) |
| Get team members as HR | `GET /api/Users/1/TeamMembers` with HR token | `200 OK` with unique active team members |
| Get team members as Team lead | `GET /api/Users/1/TeamMembers` with Team role token | `200 OK` if the caller is in the same team |
| Get team members as standard User | `GET /api/Users/1/TeamMembers` with User role token | `403 Forbidden` |
| Get team members as EM | `GET /api/Users/1/TeamMembers` with EM role token | `200 OK` with members from own teams plus client-managed teams |
| Get team member details | `GET /api/Users/1/TeamMembers/Details` with HR token | `200 OK` with full `UserWithTeamDto` list |
| Get attendance statistics as HR for existing user | `GET /api/Users/AttendanceStatistics/1` with HR token | `200 OK` with statistics |
| Get attendance statistics for non-existent user | `GET /api/Users/AttendanceStatistics/9999` with HR token | `412 Precondition Failed` |
| Get attendance statistics without permission | `GET /api/Users/AttendanceStatistics/5` with User token (not self, not same team) | `403 Forbidden` |
| Get leave statistics as HR | `GET /api/Users/LeaveStatistics/1` with HR token | `200 OK` with leave balance breakdown |
| Get leave statistics as target user (self) | `GET /api/Users/LeaveStatistics/3` with the User token of user ID 3 | `200 OK` |
| Get active profiles | `GET /api/Users/Active/Profiles` with any valid token | `200 OK` with profiles sorted by team group |
| Get active short profiles | `GET /api/Users/Active/Profiles/Short` with any valid token | `200 OK` with short profiles excluding Management/Admin/Staff/Security teams |
| Get all roles | `GET /api/Users/Roles` with any valid token | `200 OK` with all six role entries |
| Get users by valid role integer | `GET /api/Users/Roles/2` (HR) | `200 OK` with HR users; empty array if none |
| Get trainings for user with records | `GET /api/Users/1/Trainings`, records exist | `200 OK` with training list |
| Get trainings for user with no records | `GET /api/Users/1/Trainings`, no records for user | `404 Not Found` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
