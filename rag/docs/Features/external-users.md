# External Users API

## Feature Overview

Exposes read-only user, leave, and extra-work data to external integrations (e.g. payroll systems). All endpoints are protected by a static API key rather than a user JWT, making them suitable for server-to-server calls where no human login session is available.

**Base path:** `/api/External/Users`
**Access control:** All endpoints require an `X-Api-Key` header whose value matches the `X-Api-Key` environment variable on the server. No JWT token is required or accepted. Missing or invalid keys return `401 Unauthorized`.

---

## Data Models

### ExternalUserDto

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | Primary key of the user. |
| `name` | `string` | — | Full name of the user. |
| `email` | `string` | — | Work email address. |
| `gender` | `string` | — | Gender as a string value. |
| `joiningDate` | `string (datetime)` | — | Date the user joined the company. `null` if not set. |
| `lastWorkingDate` | `string (datetime)` | — | Date the user's employment ends. `null` if still active. |
| `isActive` | `boolean` | — | `true` if the user is currently employed. |
| `displayName` | `string` | — | Preferred display name for the user. |
| `designation` | `string` | — | Job title or designation. |
| `role` | `string` | — | System role (e.g. `"Employee"`, `"HR"`, `"Admin"`, `"EM"`). |
| `address` | `string` | — | Residential address from the user's profile contact info. |
| `tinNumber` | `string` | — | Tax Identification Number from the user's profile personal info. |
| `careerStartDate` | `string (datetime)` | — | Date the user started their career (may predate joining). `null` if not set. |
| `teams` | `array of ExternalTeamDto` | — | Current active team memberships. EM and Admin roles additionally include teams via their managed clients. |

### ExternalTeamDto

Extends `BaseDtoWithLog` (adds `id`, `created`, `lastModified`, `creatorId`, `creatorName`, `lastModifierId`, `lastModifierName`).

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Primary key of the team. |
| `name` | `string` | — | Name of the team. |
| `teamEmail` | `string` | — | Team distribution email address. |
| `clientEmail` | `string` | — | Client's contact email address. |
| `clientId` | `integer` | — | Foreign key of the associated client. `null` if no client. |
| `isActive` | `boolean` | — | `true` if the team is currently active. |
| `isDirectlyConnectedToTeam` | `boolean` | — | `true` if the user is a direct team member; `false` if the user is an EM/Admin who manages the team via a client relationship. |
| `client` | `ExternalClientDto` | — | Nested client object. `null` if no client is associated. |
| `officeWeekDays` | `string` | — | Comma-separated working days for the team (e.g. `"Sunday,Monday,Tuesday,Wednesday,Thursday"`). |
| `officeDaysHistories` | `array of OfficeDaysHistoryDto` | — | Historical log of office-days configurations for the team. |
| `created` | `string (datetime)` | — | UTC timestamp when the team record was created. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update to the team record. |
| `creatorId` | `integer` | — | ID of the user who created the team record. |
| `creatorName` | `string` | — | Display name of the team record creator. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the team record. |
| `lastModifierName` | `string` | — | Display name of the last modifier. |

### ExternalClientDto

Extends `BaseDtoWithLog` (adds `id`, `created`, `lastModified`, `creatorId`, `creatorName`, `lastModifierId`, `lastModifierName`).

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Primary key of the client. |
| `name` | `string` | — | Name of the client organisation. |
| `keyAccountManagerId` | `integer` | — | ID of the assigned Key Account Manager user. `null` if unassigned. |
| `keyAccountManager` | `UserDto` | — | Nested user object for the Key Account Manager. `null` if unassigned. |
| `created` | `string (datetime)` | — | UTC timestamp when the client record was created. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update to the client record. |
| `creatorId` | `integer` | — | ID of the user who created the client record. |
| `creatorName` | `string` | — | Display name of the client record creator. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the client record. |
| `lastModifierName` | `string` | — | Display name of the last modifier of the client record. |

### ExternalUnpaidLeaveDto

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | ID of the user who took the unpaid leave. |
| `totalUnpaidLeaves` | `number (decimal)` | — | Sum of all approved unpaid leave working days for the user in the given month. |
| `month` | `integer` | — | Calendar month the aggregation covers (1–12). |
| `year` | `integer` | — | Calendar year the aggregation covers. |

### ExternalMaternityLeaveDto

| Field | Type | Required | Description |
|---|---|---|---|
| `leaveId` | `integer` | — | Primary key of the maternity leave application. |
| `userId` | `integer` | — | ID of the user who applied for maternity leave. |
| `email` | `string` | — | Email address of the user. |
| `startDate` | `string (datetime)` | — | First day of the maternity leave period. |
| `endDate` | `string (datetime)` | — | Last day of the maternity leave period. |
| `leaveType` | `string` | — | Display name of the leave type — always `"Maternity Leave"` for this endpoint. |
| `leaveStatus` | `string` | — | Display name of the current status — always `"Approved"` for this endpoint. |

### ExternalExtraWorkHourDto

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | ID of the user who logged extra work hours. |
| `totalExtraWorkHours` | `number (decimal)` | — | Sum of all approved extra-work-with-payment hours for the user in the given month. |
| `month` | `integer` | — | Calendar month the aggregation covers (1–12). |
| `year` | `integer` | — | Calendar year the aggregation covers. |

---

## Business Rules

| Rule | Details |
|---|---|
| API key authentication only | All endpoints use `[ApiKeyAuthFilter]`. The request must supply `X-Api-Key` as a header. The value is compared against the `X-Api-Key` environment variable on the server — not against `appsettings.json`. |
| EM/Admin users receive extra teams | For users whose role is `EM` or `Admin`, teams reachable via the user's managed clients are appended to the `teams` array with `isDirectlyConnectedToTeam = false`. Direct team memberships retain `isDirectlyConnectedToTeam = true`. |
| Single user lookup throws on missing user | `GET /api/External/Users/{id}` throws a `BadRequestException` ("Invalid user") when no user exists with the given ID, producing a `400 Bad Request`. |
| List endpoint returns empty array on no match | `GET /api/External/Users` returns `[]` when no users exist or when the `modifiedSince` filter matches no records — it never returns `null`. |
| `modifiedSince` spans multiple related tables | The filter matches a user if any of these timestamps are `>= modifiedSince`: the user's own `LastModified`, or the `LastModified` of their linked `Profile`, `ProfileContactInfo`, `ProfilePersonalInfo`, or any of their `TeamHistories`. |
| Team memberships are current-only | Both the list and single-user endpoints include only team history records where `ToDate` is `null` or `>= today`. Past team memberships are excluded. |
| Unpaid leaves are aggregated per user | `GET /api/External/Users/unpaid-leaves` returns one record per user, summing all approved `UnpaidLeave`-type applications within the month. Users with no approved unpaid leaves in the period are omitted. |
| Unpaid leave defaults to current month/year | If `month` or `year` is `0` (or omitted), the controller substitutes the current calendar month and year respectively. |
| Maternity leaves are per-application | `GET /api/External/Users/maternity-leaves` returns one record per individual approved maternity leave application, not aggregated by user. |
| Extra work hours are aggregated per user with payment | `GET /api/External/Users/extra-work-hours` filters to `EwdAdjustmentType.WithPayment` (type = 1) and `ApplicationStatus.Approved` only, then sums `TotalHours` per user. |
| Extra work hours defaults to current month/year | If `month` or `year` is `0` (or omitted), the controller substitutes the current calendar month and year. |
| Avatar is served as JPEG binary | `GET /api/External/Users/{id}/avatar` reads a file from the server's `Media/avatars/{id}.jpg` path. Returns `image/jpeg` content if the file exists, or `404 Not Found` if it does not. No validation is performed on the user ID beyond the file lookup. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/External/Users/{id}` | Retrieve full user details by ID. |
| `GET` | `/api/External/Users` | Retrieve all users, optionally filtered by last-modified timestamp. |
| `GET` | `/api/External/Users/{id}/avatar` | Download the user's avatar image as a JPEG binary. |
| `GET` | `/api/External/Users/unpaid-leaves` | Retrieve aggregated approved unpaid leave totals per user for a given month. |
| `GET` | `/api/External/Users/maternity-leaves` | Retrieve all approved maternity leave applications within a date range. |
| `GET` | `/api/External/Users/extra-work-hours` | Retrieve aggregated approved extra-work-with-payment hours per user for a given month. |

---

### GET /api/External/Users/{id}

Retrieves the full external-facing profile of a single user, including current team memberships and, for EM/Admin users, client-managed teams.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the user to retrieve. |

#### Request

```http
GET /api/External/Users/42
X-Api-Key: <api-key>
```

#### Success Response — 200 OK

```jsonc
{
  "userId": 42,                                 // primary key of the user
  "name": "Jane Doe",                           // full name
  "email": "jane.doe@example.com",              // work email address
  "gender": "Female",                           // gender as a string
  "joiningDate": "2020-03-01T00:00:00",         // date joined; null if not set
  "lastWorkingDate": null,                      // last day of employment; null if still active
  "isActive": true,                             // true = currently employed
  "displayName": "Jane",                        // preferred display name
  "designation": "Software Engineer",           // job title
  "role": "Employee",                           // system role
  "address": "123 Main Street, Dhaka",          // residential address from profile
  "tinNumber": "123456789",                     // tax identification number; null if not set
  "careerStartDate": "2018-06-01T00:00:00",     // career start date; null if not set
  "teams": [
    {
      "id": 7,                                  // primary key of the team
      "name": "Alpha Team",                     // team name
      "teamEmail": "alpha@example.com",         // team distribution email
      "clientEmail": "client@acme.com",         // client contact email
      "clientId": 3,                            // ID of the associated client; null if none
      "isActive": true,                         // true = team is currently active
      "isDirectlyConnectedToTeam": true,        // true = user is a direct member; false = via EM/Admin client relationship
      "client": {
        "id": 3,                                // primary key of the client
        "name": "Acme Corp",                    // client organisation name
        "keyAccountManagerId": 5,              // ID of the Key Account Manager user; null if unassigned
        "keyAccountManager": {
          "id": 5,                              // KAM user's primary key
          "name": "Bob Smith",                  // KAM's full name
          "email": "bob.smith@example.com",     // KAM's email address
          "isActive": true,                     // true = KAM is currently employed
          "role": 0,                            // numeric role enum value
          "created": "2019-01-10T00:00:00Z",   // when the KAM user record was created
          "lastModified": null,                 // when the KAM record was last updated
          "creatorId": 1,                       // ID of the creator of the KAM record
          "creatorName": "Admin",               // name of the creator
          "lastModifierId": null,               // ID of the last modifier; null if never updated
          "lastModifierName": null              // name of the last modifier; null if never updated
        },
        "created": "2021-05-01T00:00:00Z",     // when the client record was created
        "lastModified": null,                   // when the client record was last updated
        "creatorId": 1,                         // ID of the user who created the client record
        "creatorName": "Admin",                 // name of the creator
        "lastModifierId": null,                 // ID of the last modifier; null if never updated
        "lastModifierName": null                // name of the last modifier; null if never updated
      },
      "officeWeekDays": "Sunday,Monday,Tuesday,Wednesday,Thursday", // comma-separated working days
      "officeDaysHistories": [
        {
          "id": 1,                              // primary key of the history entry
          "teamId": 7,                          // ID of the team this history belongs to
          "startDate": "2022-01-01T00:00:00",   // date from which these office days apply
          "endDate": null,                      // date until which these office days apply; null = still in effect
          "officeWeekDays": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"], // days as enum array
          "teamMemberId": null                  // individual team member override; null = applies to whole team
        }
      ],
      "created": "2021-05-01T00:00:00Z",       // when the team record was created
      "lastModified": null,                     // when the team record was last updated
      "creatorId": 1,                           // ID of the user who created the team record
      "creatorName": "Admin",                   // name of the creator
      "lastModifierId": null,                   // ID of the last modifier; null if never updated
      "lastModifierName": null                  // name of the last modifier; null if never updated
    }
  ]
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No user exists with the given `id`. |
| `401 Unauthorized` | `X-Api-Key` header is missing or the value does not match the server's configured key. |

---

### GET /api/External/Users

Returns all users. When `modifiedSince` is supplied, only users whose own record or any related profile/team data changed on or after that timestamp are returned.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `modifiedSince` | `string (datetime)` | No | ISO 8601 datetime. When provided, filters to users modified at or after this timestamp across the user record, profile, profile contact info, profile personal info, and team history records. When omitted, all users are returned. |

#### Request

```http
GET /api/External/Users?modifiedSince=2024-06-01T00:00:00
X-Api-Key: <api-key>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no users match.

```jsonc
[
  {
    "userId": 42,                               // primary key of the user
    "name": "Jane Doe",                         // full name
    "email": "jane.doe@example.com",            // work email address
    "gender": "Female",                         // gender as a string
    "joiningDate": "2020-03-01T00:00:00",       // date joined; null if not set
    "lastWorkingDate": null,                    // last day of employment; null if still active
    "isActive": true,                           // true = currently employed
    "displayName": "Jane",                      // preferred display name
    "designation": "Software Engineer",         // job title
    "role": "Employee",                         // system role
    "address": "123 Main Street, Dhaka",        // residential address from profile
    "tinNumber": "123456789",                   // tax identification number; null if not set
    "careerStartDate": "2018-06-01T00:00:00",   // career start date; null if not set
    "teams": [
      {
        "id": 7,                                // primary key of the team
        "name": "Alpha Team",                   // team name
        "teamEmail": "alpha@example.com",       // team distribution email
        "clientEmail": "client@acme.com",       // client contact email
        "clientId": 3,                          // ID of the associated client; null if none
        "isActive": true,                       // true = team is currently active
        "isDirectlyConnectedToTeam": true,      // true = direct member; false = via EM/Admin client relationship
        "client": { "id": 3, "name": "Acme Corp" }, // abbreviated — same shape as single-user response
        "officeWeekDays": "Sunday,Monday,Tuesday,Wednesday,Thursday", // comma-separated working days
        "officeDaysHistories": [],              // historical office-days configuration entries
        "created": "2021-05-01T00:00:00Z",     // when the team record was created
        "lastModified": null,                   // when the team record was last updated
        "creatorId": 1,                         // ID of the creator
        "creatorName": "Admin",                 // name of the creator
        "lastModifierId": null,                 // ID of the last modifier; null if never updated
        "lastModifierName": null                // name of the last modifier; null if never updated
      }
    ]
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | `X-Api-Key` header is missing or the value does not match the server's configured key. |

---

### GET /api/External/Users/{id}/avatar

Downloads the avatar image for a user as a JPEG binary. The file is looked up at `Media/avatars/{id}.jpg` relative to the application root on the server.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose avatar to retrieve. |

#### Request

```http
GET /api/External/Users/42/avatar
X-Api-Key: <api-key>
```

#### Success Response — 200 OK

Returns the raw JPEG binary with `Content-Type: image/jpeg`. No JSON body.

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No avatar file exists at `Media/avatars/{id}.jpg` on the server. |
| `401 Unauthorized` | `X-Api-Key` header is missing or the value does not match the server's configured key. |

---

### GET /api/External/Users/unpaid-leaves

Returns one aggregated record per user summarising all approved unpaid leave working days within the specified month. If `month` or `year` is `0` or omitted, the current calendar month and year are used.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `month` | `integer` | No | Calendar month to aggregate (1–12). Defaults to the current month if `0` or omitted. |
| `year` | `integer` | No | Calendar year to aggregate (e.g. `2024`). Defaults to the current year if `0` or omitted. |

#### Request

```http
GET /api/External/Users/unpaid-leaves?month=6&year=2024
X-Api-Key: <api-key>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no approved unpaid leaves exist for the period.

```jsonc
[
  {
    "userId": 42,              // ID of the user who took unpaid leave
    "totalUnpaidLeaves": 2.5,  // sum of approved unpaid leave working days for this user in the period
    "month": 6,                // calendar month this aggregation covers
    "year": 2024               // calendar year this aggregation covers
  },
  {
    "userId": 55,              // another user with approved unpaid leave in the same period
    "totalUnpaidLeaves": 1.0,  // their total unpaid leave working days
    "month": 6,                // same month
    "year": 2024               // same year
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | `X-Api-Key` header is missing or the value does not match the server's configured key. |

---

### GET /api/External/Users/maternity-leaves

Returns one record per approved maternity leave application within the given date range. Unlike the unpaid-leaves endpoint, this is not aggregated — each leave application is a separate entry.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fromDate` | `string (datetime)` | Yes | Start of the date range to search (inclusive). ISO 8601 datetime. |
| `toDate` | `string (datetime)` | Yes | End of the date range to search (inclusive). ISO 8601 datetime. |

#### Request

```http
GET /api/External/Users/maternity-leaves?fromDate=2024-01-01&toDate=2024-12-31
X-Api-Key: <api-key>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no approved maternity leaves exist in the range.

```jsonc
[
  {
    "leaveId": 101,                             // primary key of the maternity leave application
    "userId": 42,                               // ID of the user who applied
    "email": "jane.doe@example.com",            // email address of the user
    "startDate": "2024-03-01T00:00:00",         // first day of the maternity leave period
    "endDate": "2024-05-31T00:00:00",           // last day of the maternity leave period
    "leaveType": "Maternity Leave",             // display name of the leave type — always "Maternity Leave"
    "leaveStatus": "Approved"                   // display name of the status — always "Approved" for this endpoint
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | `X-Api-Key` header is missing or the value does not match the server's configured key. |

---

### GET /api/External/Users/extra-work-hours

Returns one aggregated record per user summing all approved extra work hours that are designated for payment (adjustment type = "Payment") within the specified month. If `month` or `year` is `0` or omitted, the current calendar month and year are used.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `month` | `integer` | No | Calendar month to aggregate (1–12). Defaults to the current month if `0` or omitted. |
| `year` | `integer` | No | Calendar year to aggregate (e.g. `2024`). Defaults to the current year if `0` or omitted. |

#### Request

```http
GET /api/External/Users/extra-work-hours?month=6&year=2024
X-Api-Key: <api-key>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no qualifying extra work hours exist for the period.

```jsonc
[
  {
    "userId": 42,                  // ID of the user who logged extra work hours
    "totalExtraWorkHours": 12.5,   // sum of approved extra-work-with-payment hours for this user in the period
    "month": 6,                    // calendar month this aggregation covers
    "year": 2024                   // calendar year this aggregation covers
  },
  {
    "userId": 55,                  // another user with qualifying extra work hours
    "totalExtraWorkHours": 8.0,    // their total hours
    "month": 6,                    // same month
    "year": 2024                   // same year
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | `X-Api-Key` header is missing or the value does not match the server's configured key. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                        // mirrors the HTTP status code
  "title": "Invalid user",              // human-readable error message
  "instance": "/api/External/Users/99", // request path where the error occurred
  "detail": "..."                       // stack trace; only present in development environments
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
| Get a user that exists | `GET /api/External/Users/42`, user 42 exists | `200 OK` with full `ExternalUserDto` |
| Get a user that does not exist | `GET /api/External/Users/999`, no such user | `400 Bad Request` — "Invalid user" |
| Get an EM/Admin user | `GET /api/External/Users/{id}` where user role is `EM` or `Admin` | `200 OK`; `teams` includes both direct team memberships (`isDirectlyConnectedToTeam: true`) and client-managed teams (`isDirectlyConnectedToTeam: false`) |
| Get a regular employee | `GET /api/External/Users/{id}` where role is `Employee` | `200 OK`; `teams` contains only direct team memberships |
| Get all users without filter | `GET /api/External/Users` | `200 OK` with all users |
| Get all users with modifiedSince filter | `GET /api/External/Users?modifiedSince=2024-06-01T00:00:00` | `200 OK` with only users whose user, profile, contact info, personal info, or team history changed on or after that date |
| Get all users when modifiedSince matches nothing | `GET /api/External/Users?modifiedSince=2099-01-01` | `200 OK` with empty array `[]` |
| Get avatar for user with avatar file | `GET /api/External/Users/42/avatar`, file `Media/avatars/42.jpg` exists | `200 OK` with JPEG binary, `Content-Type: image/jpeg` |
| Get avatar for user without avatar file | `GET /api/External/Users/99/avatar`, no such file | `404 Not Found` |
| Get unpaid leaves with explicit month and year | `GET /api/External/Users/unpaid-leaves?month=6&year=2024` | `200 OK` with one entry per user who has approved unpaid leave in June 2024 |
| Get unpaid leaves with default month/year | `GET /api/External/Users/unpaid-leaves` (month=0, year=0) | `200 OK`; controller substitutes current month and year |
| Get unpaid leaves when none exist for period | `GET /api/External/Users/unpaid-leaves?month=1&year=2000` | `200 OK` with empty array `[]` |
| Get maternity leaves with valid date range | `GET /api/External/Users/maternity-leaves?fromDate=2024-01-01&toDate=2024-12-31` | `200 OK` with per-application records for all approved maternity leaves in range |
| Get maternity leaves with range yielding no results | `GET /api/External/Users/maternity-leaves?fromDate=2000-01-01&toDate=2000-01-31` | `200 OK` with empty array `[]` |
| Get extra work hours with explicit month and year | `GET /api/External/Users/extra-work-hours?month=6&year=2024` | `200 OK` with one aggregated entry per user who has approved extra work hours with payment in June 2024 |
| Get extra work hours with default month/year | `GET /api/External/Users/extra-work-hours` (month=0, year=0) | `200 OK`; controller substitutes current month and year |
| Get extra work hours excludes non-payment type | Extra work records exist but all have adjustment type `WithoutPayment` (casual leave) | `200 OK` with empty array `[]` — only `WithPayment` type is included |
| Missing API key | Any request without `X-Api-Key` header | `401 Unauthorized` — "Api key is missing" |
| Invalid API key | Any request with wrong `X-Api-Key` value | `401 Unauthorized` — "Invalid api key" |
