# Manage Export API

## Feature Overview

Provides HR and Admin users with data export capabilities across three domains: the employee directory (flexible field projection), billing/invoice data per month, and available employee capacity. Every endpoint exists in two variants — a JSON response for in-app display and a corresponding Excel download for offline use.

**Base path:** `/Api`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** HR | Admin

---

## Data Model

### BillingDto

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | `string` | — | Full name of the employee. |
| `shortName` | `string` | — | Abbreviated name or initials. |
| `joiningDate` | `string (date)` | — | Date the employee joined Cefalo, formatted `dd/MM/yyyy`. |
| `careerStartDate` | `string (date)` | — | Date the employee's professional career began, formatted `dd/MM/yyyy`. |
| `jobTenure` | `string` | — | Human-readable tenure at Cefalo (e.g. `"2 years 3 months"`). |
| `experience` | `string` | — | Total professional experience based on career start date. |
| `designation` | `string` | — | Employee's current designation. |
| `billingDesignation` | `string` | — | Designation used for billing purposes; may differ from `designation`. |
| `status` | `string` | — | Team membership status for the billing month. One of: `Active`, `New`, `Inactive`, `Leaving`, `Changing`. |
| `teamName` | `string` | — | Comma-separated list of team names the employee belongs to for the same customer. |
| `customer` | `string` | — | Name of the client/customer associated with the team. `null` if no client is linked. |
| `kam` | `string` | — | Name of the Key Account Manager for the customer. `null` if none is assigned. |
| `allocation` | `integer` | — | Allocation percentage to the team(s). Summed when the employee belongs to multiple teams under the same customer. |
| `fromDate` | `string (date)` | — | Earliest team joining date within the billing month window, formatted `dd/MM/yyyy`. |
| `toDate` | `string (date)` | — | Latest team leaving date within the billing month window, formatted `dd/MM/yyyy`. `null` means still active. |
| `billingStatus` | `string` | — | Billing status of the employee on the team. |
| `extraWorkHour` | `integer` | — | Total billable extra work hours in the month (approved, billable-to-customer only). |
| `leavesThisMonth` | `decimal` | — | Working days of approved leave taken during the billing month. |
| `leavesThisYear` | `decimal` | — | Working days of approved leave taken during the calendar year. |
| `vacationLeavesThisMonth` | `decimal` | — | Subset of `leavesThisMonth` that are casual or unpaid leave. |
| `otherLeavesThisMonth` | `decimal` | — | Subset of `leavesThisMonth` that are not casual or unpaid leave. |
| `vacationLeavesThisYear` | `decimal` | — | Subset of `leavesThisYear` that are casual or unpaid leave. |
| `otherLeavesThisYear` | `decimal` | — | Subset of `leavesThisYear` that are not casual or unpaid leave. |

---

### AvailableEmployeeDto

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | — | Primary key of the user. |
| `name` | `string` | — | Full name of the employee. |
| `shortName` | `string` | — | Abbreviated name or initials. |
| `designation` | `string` | — | Employee's current designation. |
| `totalWorkingExperience` | `string` | — | Total professional experience. |
| `yearsOfExperienceAtCefalo` | `string` | — | Years and months at Cefalo. |
| `skills` | `string` | — | Comma-separated list of skills. |
| `cvLink` | `string` | — | Link to the employee's CV. |
| `availabilityDate` | `string (date)` | — | Date from which the employee is available, formatted `dd/MM/yyyy`. For currently available employees this equals today. |
| `lastTeamAssignment` | `string (date)` | — | Date of the most recent team assignment, formatted `dd/MM/yyyy`. Empty string if never assigned. |
| `availabilityPercentage` | `integer` | — | Percentage of capacity available. `100` means fully unallocated. |

---

### Employee Directory (dynamic projection)

The employee directory endpoints return a dynamic object per employee. The fields included depend on the comma-separated `filter` path parameter. The full set of projectable fields is listed below.

| Field | Source | Description |
|---|---|---|
| `Name` | Profile | Full name of the employee. |
| `EmployeeId` | Profile | Internal employee identifier. |
| `Status` | Profile / User | `"Active"` or `"Inactive"` based on `User.IsActive`. |
| `InActiveDate` | User | Last working date formatted `dd/MM/yyyy`; `null` if still active. |
| `AllTeams` | Team history | All teams the employee has ever been in (or all teams if `teamInfo=false`). |
| `CurrentTeam` | Team history | Comma-separated list of teams the employee currently belongs to (no end date or end date in the future). |
| `Designation` | Profile | Employee's current designation. |
| `JoiningDate` | User | Cefalo joining date formatted `dd/MM/yyyy`. |
| `JobTenure` | User | Human-readable tenure at Cefalo. |
| `JobStartDate` | Profile | Career start date formatted `dd/MM/yyyy`. |
| `Experience` | Profile | Human-readable total professional experience. |
| `Email` | User | Corporate email address. |
| `Phone` | Profile | Mobile number. |
| `Slack` | Profile | Slack display name. |
| `Skills` | Profile | Comma-separated list of skills. |
| `BloodGroup` | Personal info | Blood group. |
| `DOB` | Personal info | Date of birth formatted `dd/MM/yyyy`. |
| `Age(years)` | Personal info | Age in complete years as of today. |
| `MaritalStatus` | Personal info | Marital status. |
| `NID` | Personal info | National ID number. |
| `Passport` | Personal info | Passport number. |
| `HighestEducation` | Education info (1st entry) | Degree name. |
| `InstituteName` | Education info (1st entry) | Institute name. |
| `Batch` | Education info (1st entry) | Passing year. |
| `HighestEducation1` | Education info (2nd entry) | Degree name of the second education record. |
| `InstituteName1` | Education info (2nd entry) | Institute name of the second education record. |
| `Batch1` | Education info (2nd entry) | Passing year of the second education record. |
| `HSCYear` | Education info (3rd entry) | Passing year of the third education record. |
| `PersonalEmail` | Contact info | Personal email address. |
| `PresentAddress` | Contact info | Present residential address. |
| `PermanentAddress` | Contact info | Permanent residential address. |
| `SecondaryContactName` | Contact info | Name of the emergency/secondary contact. |
| `SecondaryContactPhone` | Contact info | Phone number of the emergency/secondary contact. |
| `SecondaryContactRelation` | Contact info | Relationship of the emergency/secondary contact. |
| `TeamJoiningDate` | Team history | Date the employee joined this specific team, formatted `dd/MM/yyyy`. Only present when `teamInfo=true`. |
| `TeamLeavingDate` | Team history | Date the employee left this specific team, formatted `dd/MM/yyyy`. `null` if still in the team. Only present when `teamInfo=true`. |
| `ProfileLink` | Computed | Full URL to the employee's HR Portal profile. Only present when `shouldAttachProfileLink=true`. |

---

### UserTeamFilter (query parameters for billing endpoints)

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | `string` | No | Filter by employee name (exact match). |
| `teamNames` | `string` | No | Comma-separated list of team names to restrict results to. |
| `pageNumber` | `integer` | No | Inherited from `PaginationParameter`; not applied to billing (all results returned). |
| `pageSize` | `integer` | No | Inherited from `PaginationParameter`; not applied to billing (all results returned). |
| `searchValue` | `string` | No | Inherited from `PaginationParameter`; not applied to billing. |

---

## Business Rules

| Rule | Details |
|---|---|
| Employees who left before the billing month are excluded | Employees whose `LastWorkingDate` is before the first day of the requested month are skipped entirely from billing results. |
| Only approved applications are counted | Both leave and extra work hours are filtered to `ApplicationStatus = Approved` only. |
| Only billable extra work is counted | Extra work hours included in billing are restricted to applications where `NotBillableToCustomer = false`. |
| Extra work hours are scoped to the billing month by end date | An extra work application is included only if its `ToDate` falls within the billing month, even if it started in a prior month. |
| Leave overlap with team membership is respected | Leave days are counted only from the later of the first day of the month or the employee's team join date. |
| Multiple teams under the same customer are merged | When an employee belongs to more than one team that shares the same customer, they appear as a single billing row with allocations summed and team names concatenated. |
| Billing status reflects the most significant lifecycle event | Status priority (highest to lowest): `Inactive` (last working date in month) > `Leaving` (last working date after month) > `New` (joining date in month) > `Changing` (team join or leave date within month) > `Active`. |
| Billing results are sorted by team then by name | The final list is ordered `TeamName` ascending, then `Name` ascending. |
| Available employee list excludes management/admin/staff/security roles | Active users belonging to teams named `Management`, `Admin`, `Staff`, or `Security` are excluded from the available employees list. |
| Availability percentage is computed from active allocations | An employee's available capacity is `100 - sum(allocationPercentage)` for all team histories with no end date or an end date in the future. Fully allocated employees (100%) are not included. |
| Future availability uses the day after the team end date | When an employee is still allocated but has a known future end date, their availability date is set to `teamEndDate + 1 day`. |
| `availabilityType` values for available employees | `1 = Current` (available today), `2 = Future` (available after today), any other value = all available employees. |
| Employee directory default shows only active employees | When `availabilityType` query parameter is omitted on the directory endpoint, only active employees (`User.IsActive = true`) are returned. |
| Employee directory `availabilityType` values | Pass `"1"` for active only, `"0"` for inactive only, or both as `"0,1"` (comma-separated) to include all. |
| `teamInfo=true` produces one row per team per employee | When `teamInfo=true`, an employee who belongs to N teams produces N rows, each with that team's individual data. |
| `teamInfo=false` produces one row per employee | When `teamInfo=false`, all team names are concatenated into a single `AllTeams` field. |
| `ProfileLink` is conditionally appended | The `ProfileLink` field (a URL to `https://hrportal.cefalolab.com/profile/view/{userId}`) is only included in the response when `shouldAttachProfileLink=true`. |
| The `filter` path parameter controls field projection | Only fields whose names appear in the comma-separated `filter` string are included in each returned object. Fields named in the filter that do not exist in the profile dictionary are silently omitted. |
| Excel download uses `ProfileLink` column as hyperlink | When exporting the employee directory, the `ProfileLink` column is rendered as a clickable hyperlink in the Excel file. |
| Excel filename for billing includes month name and year | The billing download filename is formatted as `Invoice_of_{MonthName}__{Year}.xlsx` (double underscore before year). |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/Api/EmployeeDirectory/{teamInfo}/{filter}` | Get the employee directory as JSON with dynamic field projection. |
| `GET` | `/Api/Export/EmployeeDirectory/{teamInfo}/{filter}` | Download the employee directory as an Excel file. |
| `GET` | `/Api/Export/Bills/{Month}/{Year}` | Get billing data for a given month and year as JSON. |
| `GET` | `/Api/Export/Bills/{Month}/{Year}/Download` | Download billing data for a given month and year as an Excel file. |
| `GET` | `/Api/Export/Employees/Available/{availabilityType}` | Get available employees as JSON. |
| `GET` | `/Api/Export/Employees/Available/{availabilityType}/Download` | Download available employees as an Excel file. |

---

### GET /Api/EmployeeDirectory/{teamInfo}/{filter}

Returns the employee directory as a JSON array. Each element is a dynamic object containing only the fields named in `filter`.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `teamInfo` | `boolean` | `true` = one row per team per employee; `false` = one row per employee with all teams concatenated. |
| `filter` | `string` | Comma-separated list of field names to include in each record (e.g. `Name,Email,Designation`). |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `availabilityType` | `string` | No | Comma-separated employee status codes: `"1"` = active, `"0"` = inactive. Omit to return active employees only. |
| `shouldAttachProfileLink` | `boolean` | No | `true` = include a `ProfileLink` field in each record. Defaults to `false`. |

#### Request

```http
GET /Api/EmployeeDirectory/false/Name,Email,Designation,AllTeams?availabilityType=1&shouldAttachProfileLink=false
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns a JSON array of dynamic objects. Fields present on each object depend on the `filter` path parameter.

```jsonc
[
  {
    "Name": "Alice Rahman",           // full name of the employee
    "Email": "alice@cefalolab.com",   // corporate email address
    "Designation": "Software Engineer", // current designation
    "AllTeams": "Team Alpha,Team Beta"  // comma-separated team names (teamInfo=false)
  },
  {
    "Name": "Bob Hossain",
    "Email": "bob@cefalolab.com",
    "Designation": "Senior Engineer",
    "AllTeams": "Team Gamma"
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Export/EmployeeDirectory/{teamInfo}/{filter}

Downloads the same employee directory data as a `.xlsx` Excel file. The `ProfileLink` column, if present, is rendered as a clickable hyperlink.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `teamInfo` | `boolean` | `true` = one row per team per employee; `false` = one row per employee. |
| `filter` | `string` | Comma-separated field names to include as columns in the Excel sheet. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `availabilityType` | `string` | No | Comma-separated employee status codes: `"1"` = active, `"0"` = inactive. Omit to return active employees only. |
| `shouldAttachProfileLink` | `boolean` | No | `true` = include a hyperlinked `ProfileLink` column. Defaults to `false`. |

#### Request

```http
GET /Api/Export/EmployeeDirectory/false/Name,Email,Designation?shouldAttachProfileLink=true
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an Excel file as a binary download.

- **Content-Type:** `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- **Content-Disposition:** `attachment; filename=Employee Information.xlsx`
- **X-AttachmentName:** `Employee Information.xlsx`

The first row is a header row using the field names from the `filter` parameter. Each subsequent row is one employee record.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Export/Bills/{Month}/{Year}

Returns billing data for all employees active during the specified month and year as JSON. Results are ordered by team name then employee name.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `Month` | `integer` | Calendar month (1–12). |
| `Year` | `integer` | Four-digit calendar year. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `name` | `string` | No | Filter by employee name (exact match). |
| `teamNames` | `string` | No | Comma-separated list of team names to restrict results to. |

#### Request

```http
GET /Api/Export/Bills/6/2026?teamNames=Team+Alpha,Team+Beta
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "name": "Alice Rahman",               // full name of the employee
    "shortName": "AR",                    // abbreviated name or initials
    "joiningDate": "01/03/2022",          // Cefalo joining date (dd/MM/yyyy)
    "careerStartDate": "01/06/2019",      // professional career start date (dd/MM/yyyy)
    "jobTenure": "4 years 3 months",      // time at Cefalo
    "experience": "7 years 0 months",     // total professional experience
    "designation": "Software Engineer",   // current designation
    "billingDesignation": "SWE",          // designation used for billing; may differ from designation
    "status": "Active",                   // team status for the month: Active | New | Inactive | Leaving | Changing
    "teamName": "Team Alpha,Team Beta",   // comma-separated customer teams; multiple teams merged when under same customer
    "customer": "Acme Corp",             // client name; null if no client is linked to the team
    "kam": "John Doe",                   // key account manager name; null if unset
    "allocation": 100,                   // total allocation percentage (summed when multiple teams share same customer)
    "fromDate": "01/01/2024",            // earliest team join date within the billing window (dd/MM/yyyy)
    "toDate": null,                      // latest team leave date within the billing window; null = still active
    "billingStatus": "Active",           // billing status of the employee on the team
    "extraWorkHour": 8,                  // billable extra work hours approved during the month
    "leavesThisMonth": 1.5,             // working days of leave taken in the billing month
    "leavesThisYear": 6.0,              // working days of leave taken in the calendar year
    "vacationLeavesThisMonth": 1.0,     // casual + unpaid leave days in the billing month
    "otherLeavesThisMonth": 0.5,        // all other leave types in the billing month
    "vacationLeavesThisYear": 4.0,      // casual + unpaid leave days in the calendar year
    "otherLeavesThisYear": 2.0          // all other leave types in the calendar year
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Export/Bills/{Month}/{Year}/Download

Downloads the same billing data as a `.xlsx` Excel file. The filename includes the month name and year.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `Month` | `integer` | Calendar month (1–12). |
| `Year` | `integer` | Four-digit calendar year. |

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `name` | `string` | No | Filter by employee name (exact match). |
| `teamNames` | `string` | No | Comma-separated list of team names to restrict results to. |

#### Request

```http
GET /Api/Export/Bills/6/2026/Download
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an Excel file as a binary download.

- **Content-Type:** `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- **Content-Disposition:** `attachment; filename=Invoice_of_June__2026.xlsx`
- **X-AttachmentName:** `Invoice_of_June__2026.xlsx`

The filename pattern is `Invoice_of_{MonthName}__{Year}.xlsx` (two underscores before the year).

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Export/Employees/Available/{availabilityType}

Returns a list of employees who have available capacity, filtered by availability timing.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `availabilityType` | `integer` | `1` = currently available (availability date is today); `2` = future availability (availability date is after today); any other value = all available employees. |

#### Request

```http
GET /Api/Export/Employees/Available/1
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
[
  {
    "userId": 42,                           // primary key of the user
    "name": "Bob Hossain",                  // full name of the employee
    "shortName": "BH",                      // abbreviated name or initials
    "designation": "Senior Engineer",       // current designation
    "totalWorkingExperience": "7 years 2 months", // total professional experience
    "yearsOfExperienceAtCefalo": "3 years 1 month", // tenure at Cefalo
    "skills": "C#,.NET,React",             // comma-separated skills
    "cvLink": "https://...",               // link to the employee's CV
    "availabilityDate": "10/06/2026",      // date from which the employee is available (dd/MM/yyyy)
    "lastTeamAssignment": "01/01/2025",    // date of the most recent team assignment (dd/MM/yyyy); empty string if never assigned
    "availabilityPercentage": 50           // percentage of capacity available (100 = fully unallocated)
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Export/Employees/Available/{availabilityType}/Download

Downloads the same available employees data as a `.xlsx` Excel file.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `availabilityType` | `integer` | `1` = currently available; `2` = future availability; any other value = all. |

#### Request

```http
GET /Api/Export/Employees/Available/1/Download
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an Excel file as a binary download.

- **Content-Type:** `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- **Content-Disposition:** `attachment; filename=AvailableEmployeesData.xlsx`
- **X-AttachmentName:** `AvailableEmployeesData.xlsx`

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
  "status": 403,                                  // mirrors the HTTP status code
  "title": "You are not authorized to perform this action", // human-readable error message
  "instance": "/Api/Export/Bills/6/2026",         // request path where the error occurred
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
| Get directory with active employees only | `GET /Api/EmployeeDirectory/false/Name,Email` with no `availabilityType` | `200 OK` — only active employees returned |
| Get directory filtering to inactive employees | `GET /Api/EmployeeDirectory/false/Name,Status?availabilityType=0` | `200 OK` — only inactive employees returned |
| Get directory with both active and inactive | `GET /Api/EmployeeDirectory/false/Name,Status?availabilityType=0,1` | `200 OK` — all employees returned |
| Get directory with teamInfo=true | `GET /Api/EmployeeDirectory/true/Name,AllTeams,TeamJoiningDate` | `200 OK` — one row per team assignment per employee |
| Get directory with teamInfo=false | `GET /Api/EmployeeDirectory/false/Name,AllTeams` | `200 OK` — one row per employee, all teams concatenated |
| Get directory with profile link | `GET /Api/EmployeeDirectory/false/Name,ProfileLink?shouldAttachProfileLink=true` | `200 OK` — each record includes `ProfileLink` field |
| Get directory without profile link | `GET /Api/EmployeeDirectory/false/Name?shouldAttachProfileLink=false` | `200 OK` — no `ProfileLink` field in response |
| Filter field not in profile dictionary | `filter` includes a field name that does not exist (e.g. `NonExistentField`) | `200 OK` — unknown field silently omitted; no error |
| Export directory to Excel with hyperlink | `GET /Api/Export/EmployeeDirectory/false/Name,ProfileLink?shouldAttachProfileLink=true` | `200 OK` — `.xlsx` file downloaded; `ProfileLink` column is a clickable hyperlink |
| Get bills for a valid month/year | `GET /Api/Export/Bills/6/2026` | `200 OK` — list of billing records sorted by team then name |
| Get bills filtered by team | `GET /Api/Export/Bills/6/2026?teamNames=Team+Alpha` | `200 OK` — only employees in Team Alpha returned |
| Get bills filtered by employee name | `GET /Api/Export/Bills/6/2026?name=Alice+Rahman` | `200 OK` — only Alice Rahman's billing record returned |
| Employee left before billing month | Billing request for a month after an employee's `LastWorkingDate` | Employee excluded from results entirely |
| Employee in multiple teams under same customer | Employee belongs to Team A and Team B, both under Acme Corp | Single billing row with allocations summed and team names concatenated |
| Extra work: non-billable excluded | Employee has extra work hours flagged `NotBillableToCustomer = true` | Those hours are not counted in `extraWorkHour` |
| Extra work: counted by ToDate | Extra work application spans two months, `ToDate` is in the billing month | Hours counted in the billing month |
| Extra work: ToDate outside billing month | Extra work application's `ToDate` is in a different month | Hours not counted for this billing month |
| Download bills as Excel | `GET /Api/Export/Bills/6/2026/Download` | `.xlsx` file downloaded with name `Invoice_of_June__2026.xlsx` |
| Billing filename format | Download for month=12, year=2025 | Filename is `Invoice_of_December__2025.xlsx` |
| Get currently available employees | `GET /Api/Export/Employees/Available/1` | `200 OK` — employees whose `availabilityDate` equals today |
| Get future available employees | `GET /Api/Export/Employees/Available/2` | `200 OK` — employees whose `availabilityDate` is after today |
| Get all available employees | `GET /Api/Export/Employees/Available/99` (any value other than 1 or 2) | `200 OK` — all employees with any available capacity |
| Management/Admin/Staff/Security excluded | Active user belongs to a team named `Management` | User excluded from available employees list |
| Fully allocated employee excluded | Employee has 100% allocation with no end date | Employee not included in available employees list |
| Future availability date | Employee's team ends in 7 days at 80% allocation | `availabilityDate` = today + 8 days; `availabilityPercentage` = 80 |
| Never-assigned employee | Active user with no team history | `availabilityPercentage = 100`, `availabilityDate` = today, `lastTeamAssignment` = `""` |
| Download available employees as Excel | `GET /Api/Export/Employees/Available/1/Download` | `.xlsx` file downloaded with name `AvailableEmployeesData.xlsx` |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Valid token but user is not HR or Admin | `403 Forbidden` |
