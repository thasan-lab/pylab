# Teams API

## Feature Overview

Manages teams and their members. Supports creating, updating, and deleting teams, querying active or all teams, retrieving team membership, and generating Excel-based leave reports for selected team members or teams.

**Base path:** `/api/Teams`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Any authenticated user | HR | Admin | Team

> Per-endpoint role differences:
> - `GET /api/Teams/Active` and `GET /api/Teams/All` — any authenticated user (no role restriction beyond a valid JWT).
> - `GET /api/Teams/{id}`, `POST /api/Teams`, `PUT /api/Teams/{id}`, `DELETE /api/Teams/{id}`, `GET /api/Teams/Member`, `POST /api/Teams/GenerateReport`, `POST /api/Teams/GenerateLeaveReport` — **HR or Admin** only.
> - `GET /api/Teams/{teamId}/Member`, `POST /api/Teams/Members`, `GET /api/Teams/MembersForLeaveReport` — **HR, Admin, or Team**.

---

## Data Model

### TeamDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. |
| `name` | `string` | Yes | Unique team name. |
| `teamEmail` | `string` | No | Email address of the team. Max 150 characters. |
| `clientEmail` | `string` | No | Email address(es) used for client communications. Max 1500 characters. |
| `clientId` | `integer\|null` | No | ID of the associated client. `null` if no client linked. |
| `isActive` | `boolean` | Yes | Whether the team is currently active. |
| `isRemoteWorkDisabled` | `boolean` | Yes | Whether remote work is disabled for this team. |
| `client` | `ClientDto\|null` | — | Nested client object. `null` if no client linked. |
| `officeWeekDays` | `array[DayOfWeek]` | No | List of days the team is expected in the office (e.g. `["Monday","Tuesday"]`). |
| `officeDaysHistories` | `array[OfficeDaysHistoryDto]` | — | Historical record of office day changes for the team. |
| `teamHistories` | `array[TeamHistoryDto]` | — | Historical record of team membership changes. |
| `started` | `string (datetime)` | Yes | Date and time when the team was established. |
| `created` | `string (datetime)` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime)\|null` | — | UTC timestamp of the last update. Read-only. |
| `creatorId` | `integer\|null` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string\|null` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer\|null` | — | ID of the user who last modified the record. Read-only. |
| `lastModifierName` | `string\|null` | — | Display name of the last modifier. Read-only. |

### TeamUpsertDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | Yes (on update) | Primary key. Must match the `{id}` path parameter on `PUT`. Ignored on `POST`. |
| `name` | `string` | Yes | Team name. Must be unique (case-insensitive). |
| `teamEmail` | `string` | No | Team email. Max 150 characters. Must be a valid email address if provided. |
| `clientEmail` | `string` | No | Client email(s). Max 1500 characters. |
| `clientId` | `integer\|null` | No | ID of the client to associate. |
| `isActive` | `boolean` | Yes | Whether the team is active. |
| `isRemoteWorkDisabled` | `boolean` | Yes | Whether remote work is disabled. |
| `officeWeekDays` | `array[DayOfWeek]` | No | Days the team is expected in the office. |
| `started` | `string (datetime)` | Yes | Date the team was established. |

### TeamWithMembersDto

Extends `TeamDto` with a `members` array.

| Field | Type | Required | Description |
|---|---|---|---|
| *(all TeamDto fields)* | — | — | See TeamDto above. |
| `members` | `array[TeamMemberDto]` | — | List of current team members. |

### TeamMemberDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | User ID of the member. |
| `name` | `string` | — | Full name of the member. |
| `displayName` | `string` | — | Display name of the member. |
| `email` | `string` | — | Email address of the member. |
| `designation` | `string` | — | Job designation of the member. |
| `role` | `string` | — | System role of the member (e.g. `Employee`, `HR`, `Admin`). |
| `teamNames` | `array[string]` | — | Names of all teams the member belongs to. |
| `isActive` | `boolean` | — | Whether the member is currently active. |

### LeaveReportDto (form body for `POST /api/Teams/GenerateReport`)

| Field | Type | Required | Description |
|---|---|---|---|
| `selectedTeamMemberIds` | `string` | Yes | Comma-separated list of user IDs (e.g. `"1,2,3"`). |
| `temporaryFileName` | `string` | Yes | Name of the uploaded template file to use for the report. |
| `remarks` | `string` | No | Optional remarks to embed in the report. |

### LeaveReportForTeamDto (body for `POST /api/Teams/GenerateLeaveReport`)

| Field | Type | Required | Description |
|---|---|---|---|
| `teamIds` | `array[integer]` | Yes | List of team IDs to include in the report. |
| `teamName` | `string` | Yes (if >1 team) | Custom name for the combined report. Required when more than one team ID is provided. |
| `year` | `integer` | Yes | Year for which the leave report is generated. |
| `month` | `integer` | Yes | Month (1–12) for which the leave report is generated. |

---

## Business Rules

| Rule | Details |
|---|---|
| Team name must be unique | Creating or updating a team to use a name already held by another team (case-insensitive) throws a `400 Bad Request`. |
| Office days history is maintained on create | When a new team is created with `officeWeekDays`, an `OfficeDaysHistory` record is inserted atomically in the same transaction. |
| Office days history is maintained on update | When `officeWeekDays` changes on update: if an existing history entry exists for today it is updated in place; otherwise the current entry's `EndDate` is set to yesterday and a new entry starting today is added. If no prior history exists at all, a synthetic historical entry from the team's creation date to yesterday is also created. |
| Create and office-days insert are transactional | Both the team insert and the initial `OfficeDaysHistory` insert are wrapped in a database transaction. A failure rolls both back and surfaces a `400 Bad Request`. |
| Update and office-days changes are transactional | The team update and any `OfficeDaysHistory` changes are wrapped in a database transaction. A failure rolls all changes back and surfaces a `400 Bad Request`. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT` requests. |
| Active teams can be filtered by Engineering Manager | `GET /api/Teams/Active?includeEM=true` returns only teams whose linked client has an Engineering Manager matching the currently authenticated user. |
| Empty teams can be excluded | `GET /api/Teams/Active?excludeEmptyTeams=true` returns only active teams that have at least one active member. |
| Duplicate team members are deduplicated | `POST /api/Teams/Members` (get members by selected team IDs) deduplicates members by name before returning. |
| Leave report requires a selected template file | `POST /api/Teams/GenerateReport` returns `400 Bad Request` if `temporaryFileName` is blank or if `selectedTeamMemberIds` is blank. |
| Leave report for team requires a team name when multiple teams are selected | `POST /api/Teams/GenerateLeaveReport` returns `400 Bad Request` if more than one team ID is provided and `teamName` is blank. |
| `MembersForLeaveReport` uses the current month by default | `GET /api/Teams/MembersForLeaveReport` returns members who were active on that team during the current calendar month. The team ID must be a positive integer; `0` or negative values throw `400 Bad Request`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/Teams/Active` | List all active teams, with optional EM filter and empty-team exclusion. |
| `GET` | `/api/Teams/All` | List all teams regardless of active status. |
| `GET` | `/api/Teams/{id}` | Retrieve a single team by ID. |
| `POST` | `/api/Teams` | Create a new team. |
| `PUT` | `/api/Teams/{id}` | Update an existing team. |
| `DELETE` | `/api/Teams/{id}` | Delete a team. |
| `GET` | `/api/Teams/Member` | List all teams together with their members. |
| `GET` | `/api/Teams/{teamId}/Member` | Retrieve a specific team together with its members. |
| `POST` | `/api/Teams/Members` | Retrieve active members from a set of teams (comma-separated IDs in body). |
| `GET` | `/api/Teams/MembersForLeaveReport` | Retrieve members who were active in a team during the current month. |
| `POST` | `/api/Teams/GenerateReport` | Generate and download a leave report zip using an uploaded template. |
| `POST` | `/api/Teams/GenerateLeaveReport` | Generate and download a leave report zip for one or more teams. |

---

### GET /api/Teams/Active

Returns all active teams. Optionally filters by the authenticated user's Engineering Manager relationship and optionally excludes teams with no active members.

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `includeEM` | `boolean` | `false` | When `true`, returns only teams whose client's Engineering Manager is the currently authenticated user. |
| `excludeEmptyTeams` | `boolean` | `false` | When `true`, excludes teams that have no active members. |

#### Request

```http
GET /api/Teams/Active?includeEM=false&excludeEmptyTeams=false
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 1,                                   // primary key of the team
    "name": "Phoenix",                         // unique team name
    "teamEmail": "phoenix@example.com",        // team email address
    "clientEmail": "client@acme.com",          // client communication email(s)
    "clientId": 10,                            // ID of the linked client; null if none
    "isActive": true,                          // true = team is currently active
    "isRemoteWorkDisabled": false,             // true = remote work not allowed for this team
    "client": {                                // nested client object; null if no client linked
      "id": 10,                               // client primary key
      "name": "Acme Corp",                    // client name
      "clientType": "Product"                 // client type enum value
    },
    "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],  // days team is in office
    "officeDaysHistories": [                   // historical records of office day changes
      {
        "id": 5,                              // history record primary key
        "teamId": 1,                          // team this history belongs to
        "startDate": "2024-01-01",            // date these office days came into effect
        "endDate": null,                      // null = still in effect
        "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],  // office days at that time
        "teamMemberId": null                  // member-specific override; null = applies to whole team
      }
    ],
    "teamHistories": [],                       // membership change history for the team
    "started": "2023-01-15T00:00:00Z",        // date the team was established
    "created": "2023-01-15T09:00:00Z",        // UTC timestamp of record creation
    "lastModified": null,                      // UTC timestamp of last update; null if never modified
    "creatorId": 42,                           // ID of the user who created the record
    "creatorName": "Jane Doe",                 // display name of the creator
    "lastModifierId": null,                    // ID of the last modifier; null if never modified
    "lastModifierName": null                   // display name of the last modifier; null if never modified
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Teams/All

Returns all teams, including inactive ones.

#### Request

```http
GET /api/Teams/All
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of `TeamDto` objects sorted by name. Empty array `[]` if no teams exist. Shape is identical to the items in `GET /api/Teams/Active`.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Teams/{id}

Retrieves a single team by its primary key.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the team to retrieve. |

#### Request

```http
GET /api/Teams/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                                   // primary key of the team
  "name": "Phoenix",                         // unique team name
  "teamEmail": "phoenix@example.com",        // team email address
  "clientEmail": "client@acme.com",          // client communication email(s)
  "clientId": 10,                            // ID of the linked client; null if none
  "isActive": true,                          // true = team is currently active
  "isRemoteWorkDisabled": false,             // true = remote work not allowed for this team
  "client": {                                // nested client details; null if no client linked
    "id": 10,
    "name": "Acme Corp",
    "clientType": "Product"
  },
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],  // days in office
  "officeDaysHistories": [],                 // office day change history records
  "teamHistories": [],                       // team membership history records
  "started": "2023-01-15T00:00:00Z",        // date the team was established
  "created": "2023-01-15T09:00:00Z",        // UTC timestamp of record creation
  "lastModified": null,                      // UTC timestamp of last update; null if never modified
  "creatorId": 42,                           // ID of the user who created the record
  "creatorName": "Jane Doe",                 // display name of the creator
  "lastModifierId": null,                    // ID of the last modifier; null if never modified
  "lastModifierName": null                   // display name of the last modifier; null if never modified
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No team exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/Teams

Creates a new team. Atomically creates an `OfficeDaysHistory` entry if `officeWeekDays` is provided.

#### Request

```http
POST /api/Teams
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "Phoenix",                                               // required; must be unique (case-insensitive)
  "teamEmail": "phoenix@example.com",                             // optional; valid email, max 150 chars
  "clientEmail": "client@acme.com",                               // optional; max 1500 chars
  "clientId": 10,                                                 // optional; ID of the linked client
  "isActive": true,                                               // whether the team starts as active
  "isRemoteWorkDisabled": false,                                  // whether remote work is disabled
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],  // optional; days in office
  "started": "2023-01-15T00:00:00Z"                               // required; when the team was established
}
```

#### Success Response — 201 Created

Returns the created team. A `Location` header points to `GET /api/Teams/{id}`.

```jsonc
{
  "id": 1,                                   // auto-assigned primary key
  "name": "Phoenix",                         // team name as stored
  "teamEmail": "phoenix@example.com",        // team email
  "clientEmail": "client@acme.com",          // client email(s)
  "clientId": 10,                            // linked client ID; null if none provided
  "isActive": true,                          // active status
  "isRemoteWorkDisabled": false,             // remote work policy
  "client": null,                            // client details (populated on subsequent reads)
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],  // office days
  "officeDaysHistories": [],                 // history not inline on creation response
  "teamHistories": [],                       // no membership history yet
  "started": "2023-01-15T00:00:00Z",        // establishment date
  "created": "2026-06-10T08:00:00Z",        // UTC timestamp of creation
  "lastModified": null,                      // not yet modified
  "creatorId": 42,                           // ID of the authenticated user who made this request
  "creatorName": "Jane Doe",                 // display name of the creator
  "lastModifierId": null,                    // not yet modified
  "lastModifierName": null                   // not yet modified
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `name` is missing or blank. |
| `400 Bad Request` | A team with the same name (case-insensitive) already exists. |
| `400 Bad Request` | `teamEmail` is not a valid email address or exceeds 150 characters. |
| `400 Bad Request` | Transaction fails during team or office-days-history creation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### PUT /api/Teams/{id}

Updates an existing team. Maintains the office days history if `officeWeekDays` changes.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the team to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/Teams/1
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 1,                                                         // must match the {id} path parameter
  "name": "Phoenix Revised",                                       // required; must be unique among other teams
  "teamEmail": "phoenix-new@example.com",                         // optional; valid email, max 150 chars
  "clientEmail": "client-new@acme.com",                           // optional; max 1500 chars
  "clientId": 10,                                                  // optional; ID of the linked client
  "isActive": true,                                               // active status
  "isRemoteWorkDisabled": true,                                   // updated remote work policy
  "officeWeekDays": ["Monday", "Wednesday", "Friday"],            // updated office days
  "started": "2023-01-15T00:00:00Z"                               // establishment date
}
```

#### Success Response — 200 OK

Returns the updated team re-fetched from the database, including updated `officeDaysHistories`.

```jsonc
{
  "id": 1,                                   // primary key
  "name": "Phoenix Revised",                 // updated team name
  "teamEmail": "phoenix-new@example.com",    // updated team email
  "clientEmail": "client-new@acme.com",      // updated client email
  "clientId": 10,                            // linked client ID
  "isActive": true,                          // active status
  "isRemoteWorkDisabled": true,              // updated remote work policy
  "client": {                                // client details from the database
    "id": 10,
    "name": "Acme Corp",
    "clientType": "Product"
  },
  "officeWeekDays": ["Monday", "Wednesday", "Friday"],  // updated office days
  "officeDaysHistories": [                   // reflects the new history entry
    {
      "id": 5,
      "teamId": 1,
      "startDate": "2024-01-01",            // previous period start
      "endDate": "2026-06-09",              // closed off as of yesterday
      "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
      "teamMemberId": null
    },
    {
      "id": 6,
      "teamId": 1,
      "startDate": "2026-06-10",            // new entry starting today
      "endDate": null,                      // open-ended
      "officeWeekDays": ["Monday", "Wednesday", "Friday"],
      "teamMemberId": null
    }
  ],
  "teamHistories": [],
  "started": "2023-01-15T00:00:00Z",
  "created": "2023-01-15T09:00:00Z",
  "lastModified": "2026-06-10T08:30:00Z",   // updated timestamp
  "creatorId": 42,
  "creatorName": "Jane Doe",
  "lastModifierId": 42,                      // ID of the user who performed this update
  "lastModifierName": "Jane Doe"             // display name of the updater
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | `name` is missing or blank. |
| `400 Bad Request` | Another team already has the same name (case-insensitive). |
| `400 Bad Request` | Transaction fails during team or office-days-history update. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### DELETE /api/Teams/{id}

Deletes a team by ID.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the team to delete. |

#### Request

```http
DELETE /api/Teams/1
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

### GET /api/Teams/Member

Returns all teams together with their current members. Restricted to HR and Admin.

#### Request

```http
GET /api/Teams/Member
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 1,                                   // team primary key
    "name": "Phoenix",                         // team name
    "isActive": true,                          // active status
    "isRemoteWorkDisabled": false,             // remote work policy
    "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
    "members": [                               // current team members
      {
        "id": 101,                            // user ID of the member
        "name": "John Smith",                 // full name
        "displayName": "jsmith",              // display name / username
        "email": "jsmith@example.com",        // email address
        "designation": "Software Engineer",   // job designation
        "role": "Employee",                   // system role
        "teamNames": ["Phoenix"],             // all teams this member belongs to
        "isActive": true                      // whether this member is active
      }
    ],
    "officeDaysHistories": [],
    "teamHistories": [],
    "started": "2023-01-15T00:00:00Z",
    "created": "2023-01-15T09:00:00Z",
    "lastModified": null,
    "creatorId": 42,
    "creatorName": "Jane Doe",
    "lastModifierId": null,
    "lastModifierName": null
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Teams/{teamId}/Member

Retrieves a specific team together with its current members.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `teamId` | `integer` | ID of the team whose members to retrieve. |

#### Request

```http
GET /api/Teams/1/Member
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                                   // team primary key
  "name": "Phoenix",                         // team name
  "isActive": true,                          // active status
  "isRemoteWorkDisabled": false,             // remote work policy
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
  "members": [                               // current team members
    {
      "id": 101,                            // user ID of the member
      "name": "John Smith",                 // full name
      "displayName": "jsmith",              // display name / username
      "email": "jsmith@example.com",        // email address
      "designation": "Software Engineer",   // job designation
      "role": "Employee",                   // system role
      "teamNames": ["Phoenix"],             // all teams this member belongs to
      "isActive": true                      // whether this member is active
    }
  ],
  "officeDaysHistories": [],                 // office day change history
  "teamHistories": [],                       // membership change history
  "started": "2023-01-15T00:00:00Z",        // establishment date
  "created": "2023-01-15T09:00:00Z",
  "lastModified": null,
  "creatorId": 42,
  "creatorName": "Jane Doe",
  "lastModifierId": null,
  "lastModifierName": null
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have HR, Admin, or Team role. |

---

### POST /api/Teams/Members

Retrieves the distinct active members across a given set of teams. Members appearing in more than one of the selected teams are deduplicated by name.

#### Request

```http
POST /api/Teams/Members
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
"1,2,3"  // comma-separated string of team IDs whose members to retrieve
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 101,                            // user ID of the member
    "name": "John Smith",                 // full name (used for deduplication)
    "displayName": "jsmith",              // display name / username
    "email": "jsmith@example.com",        // email address
    "designation": "Software Engineer",   // job designation
    "role": "Employee",                   // system role
    "teamNames": ["Phoenix", "Atlas"],    // all teams this member belongs to
    "isActive": true                      // whether this member is active
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have HR, Admin, or Team role. |

---

### GET /api/Teams/MembersForLeaveReport

Retrieves members who were active in the specified team during the current calendar month. Intended for populating the member selection UI on the leave report screen.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `teamId` | `integer` | Yes | ID of the team. Must be greater than `0`. |

#### Request

```http
GET /api/Teams/MembersForLeaveReport?teamId=1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "id": 101,                            // user ID of the member
    "name": "John Smith",                 // full name
    "displayName": "jsmith",              // display name / username
    "email": "jsmith@example.com",        // email address
    "designation": "Software Engineer",   // job designation
    "role": "Employee",                   // system role
    "teamNames": ["Phoenix"],             // all teams this member belongs to
    "isActive": true                      // whether this member is currently active
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `teamId` is `0` or negative. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have HR, Admin, or Team role. |

---

### POST /api/Teams/GenerateReport

Generates an Excel-based monthly leave report for the specified team members using an already-uploaded template file, and returns the result as a zip file download. Uses multipart form data.

#### Request

```http
POST /api/Teams/GenerateReport
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

| Form Field | Type | Required | Description |
|---|---|---|---|
| `temporaryFileName` | `string` | Yes | File name of the uploaded template to use. Must not be blank. |
| `selectedTeamMemberIds` | `string` | Yes | Comma-separated user IDs of the selected team members. Must not be blank. |
| `remarks` | `string` | No | Optional remarks to embed in the generated report. |

#### Success Response — 200 OK

Returns a zip file (`application/zip`) containing the generated Excel report. The `Content-Disposition` header carries the filename.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `temporaryFileName` is blank or missing. |
| `400 Bad Request` | `selectedTeamMemberIds` is blank or missing. |
| `400 Bad Request` | The last worksheet in the template file does not match the expected format. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### POST /api/Teams/GenerateLeaveReport

Generates a monthly leave report for one or more teams and returns the result as a zip file download.

#### Request

```http
POST /api/Teams/GenerateLeaveReport
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "teamIds": [1, 2],                   // required; list of team IDs to include in the report
  "teamName": "Combined Phoenix-Atlas", // required when more than one team ID is provided
  "year": 2026,                        // required; year of the leave report
  "month": 6                           // required; month (1–12) of the leave report
}
```

#### Success Response — 200 OK

Returns a zip file (`application/zip`) containing the generated Excel leave report. The `Content-Disposition` header carries the filename.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | More than one team ID provided and `teamName` is blank. |
| `400 Bad Request` | `teamIds` is null or missing. |
| `400 Bad Request` | `month` is outside the range 1–12. |
| `400 Bad Request` | Report generation fails for any other reason. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                           // mirrors the HTTP status code
  "title": "The team name should not be duplicate",        // human-readable error message
  "instance": "/api/Teams",                                // request path where the error occurred
  "detail": "..."                                          // stack trace; only present in development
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
| List active teams without filters | `GET /api/Teams/Active` with no query params | `200 OK` with all active teams sorted by name |
| List active teams excluding empty ones | `GET /api/Teams/Active?excludeEmptyTeams=true` | `200 OK` with only teams that have at least one active member |
| List active teams filtered by EM | `GET /api/Teams/Active?includeEM=true` (authenticated as a user who is an EM) | `200 OK` with only teams whose client's Engineering Manager is the current user |
| List active teams filtered by EM (not an EM) | `GET /api/Teams/Active?includeEM=true` (authenticated user is not an EM of any client) | `200 OK` with empty array `[]` |
| List all teams | `GET /api/Teams/All` | `200 OK` with all teams (active and inactive) sorted by name |
| Get team by existing ID | `GET /api/Teams/1`, team 1 exists | `200 OK` with the team record |
| Get team by non-existent ID | `GET /api/Teams/999`, no team with ID 999 | `404 Not Found` |
| Get team by ID without Admin/HR role | `GET /api/Teams/1` with Employee token | `403 Forbidden` |
| Create team with unique name | `POST /api/Teams` with `name: "Phoenix"`, no existing team named Phoenix | `201 Created` with the new team and `Location` header |
| Create team with duplicate name | `POST /api/Teams` with `name: "Phoenix"` (case-insensitive match exists) | `400 Bad Request` — duplicate team name |
| Create team without required name | `POST /api/Teams` with `name` omitted | `400 Bad Request` — validation error |
| Create team with invalid email | `POST /api/Teams` with `teamEmail: "not-an-email"` | `400 Bad Request` — invalid email format |
| Create team with office days | `POST /api/Teams` with `officeWeekDays: ["Monday","Friday"]` | `201 Created`; an `OfficeDaysHistory` entry is created for today |
| Update team with matching IDs | `PUT /api/Teams/1` with `id: 1` in body | `200 OK` with the updated record |
| Update team with mismatched IDs | `PUT /api/Teams/1` with `id: 2` in body | `400 Bad Request` — ID mismatch |
| Update team to duplicate name | `PUT /api/Teams/1` with `name` matching another team | `400 Bad Request` — duplicate team name |
| Update team to same name as itself | `PUT /api/Teams/1` with `name` unchanged | `200 OK` — self-match is not a duplicate |
| Update team office days | `PUT /api/Teams/1` with changed `officeWeekDays` | `200 OK`; previous history entry closed; new history entry created starting today |
| Update team office days when entry already exists for today | `PUT /api/Teams/1` with changed `officeWeekDays`, existing history entry has `startDate = today` | `200 OK`; existing today entry updated in place instead of creating a new one |
| Delete existing team | `DELETE /api/Teams/1` | `204 No Content` |
| Delete non-existent team | `DELETE /api/Teams/999` | `204 No Content` (repository returns false but no error is thrown to the controller) |
| Get all teams with members | `GET /api/Teams/Member` with HR token | `200 OK` with all teams and their members |
| Get all teams with members without Admin/HR role | `GET /api/Teams/Member` with Employee token | `403 Forbidden` |
| Get single team with members | `GET /api/Teams/1/Member` with HR token | `200 OK` with team 1 and its members |
| Get members for selected teams | `POST /api/Teams/Members` with body `"1,2"` | `200 OK` with deduplicated active members from teams 1 and 2 |
| Get members for selected teams — blank input | `POST /api/Teams/Members` with body `""` | `200 OK` with `null` (empty input returns null) |
| Get members for leave report — valid team | `GET /api/Teams/MembersForLeaveReport?teamId=1` | `200 OK` with members active in team 1 during the current month |
| Get members for leave report — invalid team ID | `GET /api/Teams/MembersForLeaveReport?teamId=0` | `400 Bad Request` — invalid input |
| Generate report — valid request | `POST /api/Teams/GenerateReport` with valid `temporaryFileName` and `selectedTeamMemberIds` | `200 OK` with zip file download |
| Generate report — blank template name | `POST /api/Teams/GenerateReport` with blank `temporaryFileName` | `400 Bad Request` — template name not provided |
| Generate report — blank member IDs | `POST /api/Teams/GenerateReport` with blank `selectedTeamMemberIds` | `400 Bad Request` — no team member selected |
| Generate leave report — single team | `POST /api/Teams/GenerateLeaveReport` with one team ID, valid year and month | `200 OK` with zip file download |
| Generate leave report — multiple teams with name | `POST /api/Teams/GenerateLeaveReport` with `teamIds: [1,2]` and `teamName: "Combined"` | `200 OK` with zip file download |
| Generate leave report — multiple teams without name | `POST /api/Teams/GenerateLeaveReport` with `teamIds: [1,2]` and blank `teamName` | `400 Bad Request` — team name required for multiple teams |
| Generate leave report — invalid month | `POST /api/Teams/GenerateLeaveReport` with `month: 13` | `400 Bad Request` — month out of range |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role on restricted endpoint | `GET /api/Teams/1` with a valid Employee token | `403 Forbidden` |
