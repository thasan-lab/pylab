# Available Resources API

## Feature Overview

Returns the list of employees who are currently available or will be available for project allocation, together with aggregated summary statistics. The endpoint applies a set of business rules to exclude admins, management, resigned employees, and those already fully committed to external client teams. Filtering and sorting are applied in-memory after the initial query.

**Base path:** `/api/available-resource-plan`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** HR | Admin

---

## Data Model

### AvailableResourceDto (top-level response)

| Field | Type | Required | Description |
|---|---|---|---|
| `availableResources` | `AvailableResourceDetailsInfoDto[]` | — | Filtered and sorted list of available employees. |
| `availableResourceSummery` | `AvailableResourceSummeryDto` | — | Aggregated availability and sales statistics computed over the full (pre-filter) result set. |

### AvailableResourceDetailsInfoDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | ID of the employee's `UserAdditionalInformation` record; `0` if none exists. |
| `userId` | `integer` | — | Primary key of the `User` entity. |
| `name` | `string` | — | Employee's login / system name. |
| `displayName` | `string` | — | Human-readable display name from the employee's profile. |
| `designation` | `string` | — | Job title from the employee's profile. |
| `cvLink` | `string` | — | URL or path to the employee's CV. |
| `joiningDate` | `string (datetime)` | — | Date the employee joined the company. Drives `yearsOfExperienceAtCefalo`. |
| `yearsOfExperienceAtCefalo` | `string` | — | Computed: human-readable duration since `joiningDate`. Empty string if `joiningDate` is null or in the future. |
| `careerStartDate` | `string (datetime)` | — | Date the employee started their career. Drives `totalWorkingExperience`. |
| `totalWorkingExperience` | `string` | — | Computed: human-readable total career duration since `careerStartDate`. Empty string if `careerStartDate` is null or in the future. |
| `billingDesignation` | `integer \| null` | — | Numeric value of the most recent `BillingDesignation` enum from team history. `null` if no team history exists. |
| `billingDesignationName` | `string \| null` | — | Display name of the most recent billing designation. `null` if no billing designation exists. |
| `primarySkills` | `string[]` | — | List of primary skill names from the employee's profile. Empty array if none. |
| `resourceType` | `integer` | — | Numeric value of the `ResourceType` enum from the employee's profile. |
| `resourceTypeDescription` | `string` | — | Display name of the `ResourceType` enum value. |
| `salesStatus` | `integer` | — | Numeric value of the `ResourceSalesStatus` enum. Derived from `UserAdditionalInformation.SalesStatus`; defaults to `Open` (1) when `None` (0) is stored; set to `Resigned` (4) when the employee has a `LastWorkingDate`. |
| `salesStatusDescription` | `string` | — | Display name of the `SalesStatus` enum value from `UserAdditionalInformation`. |
| `potentialClient` | `string \| null` | — | Name of the potential client being pursued, from `UserAdditionalInformation`. |
| `internalClient` | `string \| null` | — | Name of the internal client the employee is assigned to, from `UserAdditionalInformation`. |
| `reservedClient` | `string \| null` | — | Name of a client for whom this employee is being reserved, from `UserAdditionalInformation`. |
| `comment` | `string \| null` | — | Free-text note from `UserAdditionalInformation`. |
| `availabilityDate` | `string (datetime) \| null` | — | Date from which the employee is available (see Availability Date Resolution rule below). |
| `clientName` | `string \| null` | — | Name of the most recent external client the employee was assigned to (based on the latest `ToDate` in team history). |

### AvailableResourceSummeryDto

| Field | Type | Required | Description |
|---|---|---|---|
| `availabilityStatistics` | `AvailabilityStatisticsDto` | — | Counts broken down by when employees become available. |
| `salesStatistics` | `SalesStatisticsDto` | — | Counts broken down by the sales pipeline status. |

### AvailabilityStatisticsDto

| Field | Type | Required | Description |
|---|---|---|---|
| `availableNow` | `integer` | — | Count of non-resigned employees whose `availabilityDate` is on or before the current UTC time. |
| `availableInFuture` | `integer` | — | Count of non-resigned employees whose `availabilityDate` is after the current UTC time. |
| `resigned` | `integer` | — | Count of employees whose `salesStatus` equals `Resigned` (4). |
| `totalAvailability` | `integer` | — | Total count of all records returned before in-memory search/sort filtering. |

### SalesStatisticsDto

| Field | Type | Required | Description |
|---|---|---|---|
| `open` | `integer` | — | Count of employees with `salesStatus` equal to `Open` (1). |
| `inProgress` | `integer` | — | Count of employees with `salesStatus` equal to `InProgress` (2). |
| `sold` | `integer` | — | Count of employees with `salesStatus` equal to `Sold` (3). |
| `resigned` | `integer` | — | Count of employees with `salesStatus` equal to `Resigned` (4). |
| `total` | `integer` | — | Total count of all records returned before in-memory search/sort filtering. |

### ResourceType Enum

| Value | Name |
|---|---|
| `0` | None |
| `1` | Developer |
| `2` | Mobile Dev |
| `3` | Quality Assurance |
| `4` | DevOps |
| `5` | Designer |

### ResourceSalesStatus Enum

| Value | Name |
|---|---|
| `0` | None |
| `1` | Open |
| `2` | In Progress |
| `3` | Sold |
| `4` | Resigned |

### BillingDesignation Enum

| Value | Name |
|---|---|
| `0` | Trainee |
| `1` | Junior |
| `2` | Senior |
| `3` | Lead |
| `4` | Coach |
| `6` | Engineering Manager |

---

## Business Rules

| Rule | Details |
|---|---|
| Active employees only | Only users with `IsActive = true` are considered. |
| Resource type filter | Employees with `ResourceType = None` (0) are excluded — this removes admins, management, coordinators, and support staff. |
| Resigned employees excluded | Employees whose `LastWorkingDate` is non-null and is today or in the past are excluded from the result set entirely. |
| Admin/management team members excluded | Employees who are currently on a team that has no `ClientId` (i.e. admin/management teams) and whose team membership is ongoing (`FromDate` is set, `ToDate` is null) are excluded. |
| Coach and EM team roles excluded | Employees who are serving as Coach or EM in any team history entry are excluded. |
| Availability eligibility | An employee is included only if: (a) they have no team history at all, OR (b) all of their team histories have ended (`ToDate` is set), OR (c) they have at least one ongoing internal client team and all external client team histories have ended. |
| Availability date required | Employees for whom the availability date cannot be resolved (i.e. `availabilityDate` is null after the resolution logic) are excluded from the final list. |
| Availability Date Resolution | Priority order: (1) `UserAdditionalInformation.AvailabilityDate` if set; (2) the day after the latest `ToDate` of any ended external-client team; (3) `JoiningDate` if all teams are internal; (4) the `FromDate` of the earliest ongoing internal-client team; (5) `JoiningDate` as a final fallback. |
| SalesStatus default | If `UserAdditionalInformation.SalesStatus` is `None` (0), the employee's effective sales status is shown as `Open` (1). |
| SalesStatus for employees with LastWorkingDate | If an employee has a `LastWorkingDate` set (future date), their `salesStatus` is overridden to `Resigned` (4) regardless of the stored value. |
| Summary counts use pre-filter data | `availabilityStatistics` and `salesStatistics` are computed over the full result set fetched from the database, before any in-memory `searchTerm` or `sortColumn` filtering is applied. |
| Search is cross-field | When `searchTerm` is provided, any employee whose record contains the search term in any searchable field is included. Comparison is case-insensitive. Numeric fields match only when the search term parses as an integer; date fields match only when the search term parses as a date in one of the supported formats. |
| Sort falls back to default order | When `sortColumn` is provided but does not match any known column name (case-insensitive), results are ordered by `salesStatus` ascending, then by `availabilityDate` ascending. |
| Search disables sort | When `searchTerm` is non-empty, the `sortColumn` parameter is ignored; results are returned in database fetch order. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/available-resource-plan` | Retrieve all available resources with optional search and sort. |

---

### GET /api/available-resource-plan

Returns all employees who are available for project allocation, along with aggregated statistics. Accepts optional query parameters for searching and sorting.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `searchTerm` | `string` | No | Case-insensitive free-text search applied across all searchable fields (name, designation, skills, client names, comment, dates, numeric IDs, etc.). When provided, `sortColumn` is ignored. |
| `sortColumn` | `string` | No | Column name to sort by. Supported values (case-insensitive): `name`, `displayname`, `designation`, `clientname`, `availabilitydate`, `yearsofexperienceatcefalo`, `totalworkingexperience`, `type`, `salesstatus`, `potentialclient`, `internalclient`, `reservedclient`, `billingdesignation`, `id`, `userid`, `comment`, `joiningdate`, `careerstartdate`. Unknown values fall back to `salesStatus ASC, availabilityDate ASC`. |
| `isAscending` | `boolean` | No | Sort direction. `true` = ascending (default), `false` = descending. Has no effect when `searchTerm` is provided. |

#### Request

```http
GET /api/available-resource-plan?sortColumn=availabilitydate&isAscending=true
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "availableResources": [                          // filtered and sorted list of available employees
    {
      "id": 7,                                     // ID of the UserAdditionalInformation record; 0 if none exists
      "userId": 42,                                // primary key of the User entity
      "name": "john.doe",                          // employee's login / system name
      "displayName": "John Doe",                   // human-readable display name from profile
      "designation": "Senior Software Engineer",   // job title from profile
      "cvLink": "https://drive.example.com/cv/42", // URL or path to the employee's CV
      "joiningDate": "2021-03-15T00:00:00",        // date the employee joined the company
      "yearsOfExperienceAtCefalo": "4 years 2 months", // computed duration since joiningDate
      "careerStartDate": "2017-06-01T00:00:00",    // date the employee started their career
      "totalWorkingExperience": "7 years 11 months", // computed total career duration
      "billingDesignation": 2,                     // numeric BillingDesignation enum value from most recent team history
      "billingDesignationName": "Senior",          // display name of the most recent billing designation
      "primarySkills": [                           // list of primary skill names from profile
        "C#",
        "ASP.NET Core"
      ],
      "resourceType": 1,                           // numeric ResourceType enum value (1 = Developer)
      "resourceTypeDescription": "Developer",      // display name of the ResourceType enum value
      "salesStatus": 1,                            // numeric ResourceSalesStatus enum value (1 = Open)
      "salesStatusDescription": "Open",            // display name of the stored SalesStatus enum value
      "potentialClient": "Acme Corp",              // potential client being pursued; null if not set
      "internalClient": "R&D",                     // internal client the employee is assigned to; null if not set
      "reservedClient": null,                      // client for whom the employee is reserved; null if not set
      "comment": "Available after current sprint", // free-text note; null if not set
      "availabilityDate": "2026-06-15T00:00:00",   // date from which the employee is available
      "clientName": "TechStart AS"                 // most recent external client name from team history; null if none
    }
  ],
  "availableResourceSummery": {                    // aggregated statistics over the full pre-filter result set
    "availabilityStatistics": {
      "availableNow": 5,                           // non-resigned employees with availabilityDate <= now (UTC)
      "availableInFuture": 3,                      // non-resigned employees with availabilityDate > now (UTC)
      "resigned": 1,                               // employees with salesStatus == Resigned (4)
      "totalAvailability": 9                       // total count before in-memory search/sort filtering
    },
    "salesStatistics": {
      "open": 6,                                   // employees with salesStatus == Open (1)
      "inProgress": 1,                             // employees with salesStatus == InProgress (2)
      "sold": 1,                                   // employees with salesStatus == Sold (3)
      "resigned": 1,                               // employees with salesStatus == Resigned (4)
      "total": 9                                   // total count before in-memory search/sort filtering
    }
  }
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have the HR or Admin role. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 403,                                     // mirrors the HTTP status code
  "title": "You are not allowed to perform this action", // human-readable error message
  "instance": "/api/available-resource-plan",        // request path where the error occurred
  "detail": "..."                                    // stack trace; only present in development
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
| No filter parameters | `GET /api/available-resource-plan` with valid HR/Admin token | `200 OK`; returns all eligible employees sorted by `salesStatus ASC`, then `availabilityDate ASC`; summary counts match the full list |
| Sort ascending by name | `sortColumn=name&isAscending=true` | `200 OK`; `availableResources` sorted A→Z by `name`; summary counts unchanged |
| Sort descending by availabilityDate | `sortColumn=availabilitydate&isAscending=false` | `200 OK`; `availableResources` sorted latest date first; summary counts unchanged |
| Unknown sortColumn | `sortColumn=unknown` | `200 OK`; falls back to `salesStatus ASC, availabilityDate ASC` |
| Search by employee name | `searchTerm=john` | `200 OK`; only records where any searchable field contains "john" (case-insensitive) are returned; `sortColumn` is ignored |
| Search by skill | `searchTerm=C%23` | `200 OK`; returns only employees whose `primarySkills` list contains a skill matching "C#" |
| Search by exact date | `searchTerm=2026-06-15` | `200 OK`; returns employees whose `availabilityDate`, `joiningDate`, or `careerStartDate` matches the given date |
| Search by numeric userId | `searchTerm=42` | `200 OK`; returns records where `userId`, `billingDesignation`, `resourceType`, or `salesStatus` equals 42 |
| Search term matches no records | `searchTerm=xyznonexistent` | `200 OK` with `availableResources: []`; summary counts still reflect the full pre-filter result |
| No available resources in DB | All eligible employees filtered out by business rules | `200 OK` with `availableResources: []` and all summary counts at `0` |
| Employee with ResourceType=None excluded | User has `Profile.ResourceType = 0` | User does not appear in the response |
| Resigned employee excluded | User has `LastWorkingDate` set to today or earlier | User does not appear in the response |
| Employee on admin/management team excluded | User has ongoing team history where `Team.ClientId = null` | User does not appear in the response |
| Employee serving as Coach excluded | User has team history with `BillingDesignation = Coach` | User does not appear in the response |
| Employee serving as EM excluded | User has team history with `BillingDesignation = EM` | User does not appear in the response |
| Employee with no team history included | User has no team history at all | User appears; `availabilityDate` resolves to `JoiningDate`; `clientName` is null |
| Employee with all ended external teams | All `TeamHistory` records for external client teams have `ToDate` set | User appears; `availabilityDate` is the day after the latest `ToDate` |
| Employee with ongoing internal team | User has one ongoing internal client team and no ongoing external teams | User appears; `availabilityDate` is the `FromDate` of the internal team |
| Availability date unresolvable | `availabilityDate` resolves to null after all fallback steps | User does not appear in the response |
| SalesStatus=None treated as Open | `UserAdditionalInformation.SalesStatus = 0` | `salesStatus` is returned as `1` (Open) in the response; counted under `open` in statistics |
| Employee with future LastWorkingDate | `LastWorkingDate` is set but in the future | User appears in the list; `salesStatus` is overridden to `Resigned` (4) |
| Unauthenticated request | Request with no JWT token | `401 Unauthorized` |
| Insufficient role | Valid JWT token but user is not HR or Admin (e.g. standard employee) | `403 Forbidden` |
| isAscending defaults to true | `sortColumn=name` with no `isAscending` parameter | `200 OK`; results sorted ascending by name |
