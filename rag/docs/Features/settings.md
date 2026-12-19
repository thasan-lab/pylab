# Settings API

## Feature Overview

Manages the single global settings record for the application. This record holds cross-cutting configuration values used throughout the system: email routing, leave quotas, working-day definitions, profile visibility rules, fund limits, and public information links. The system operates with at most one settings record; the create-or-update endpoint either inserts the first record or overwrites the existing one.

**Base path:** `/Api/Settings`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR (for full settings and profile settings); Admin | HR | Team | EM (for fund settings); any authenticated user (for leave settings, office week days, and public settings)

---

## Data Model

### SettingsDto

Inherits `id`, `created`, `lastModified`, `creatorId`, `creatorName`, `lastModifierId`, and `lastModifierName` from `BaseDtoWithLog`.

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. Read-only. |
| `adminEmail` | `string (email)` | Yes | The administrator email address used as the sender/contact for system emails. Max 150 characters. |
| `leaveRequestEmailRecipients` | `string` | No | Comma-separated role names to notify when a leave request is submitted. |
| `leaveConfirmationEmailRecipients` | `string` | No | Comma-separated role names to notify when a leave request is approved or rejected. |
| `ewhRequestEmailRecipients` | `string` | No | Comma-separated role names to notify when an extra working hours request is submitted. |
| `ewhConfirmationEmailRecipients` | `string` | No | Comma-separated role names to notify when an extra working hours request is confirmed. |
| `remoteWorkRequestEmailRecipients` | `string` | No | Comma-separated role names to notify when a remote work request is submitted. |
| `remoteWorkConfirmationEmailRecipients` | `string` | No | Comma-separated role names to notify when a remote work request is confirmed. |
| `internalLoginEmail` | `string (email)` | Yes | Email used for internal system login. Max 150 characters. |
| `internalLoginPassword` | `string` | Yes | Password for internal system login. |
| `minimumHoursForDeductingLunchTime` | `decimal` | Yes | Minimum working hours threshold after which lunch time is deducted from the daily total. |
| `minimumHalfDayWorkingHour` | `decimal` | Yes | Minimum hours worked to qualify as a half-day attendance. |
| `casualLeavePerMonth` | `decimal` | Yes | Number of casual leave days accrued per calendar month. |
| `maxForwardedLeave` | `decimal` | Yes | Maximum number of unused leave days that can be carried forward to the next year. |
| `sickLeaveWithoutDocPerYear` | `decimal` | Yes | Maximum sick leave days claimable without a medical document per year. |
| `totalSickLeavePerYear` | `decimal` | Yes | Total sick leave days available per year. |
| `skillDevelopmentFund` | `decimal` | Yes | Annual skill development fund limit per employee (currency amount). |
| `teamEngagementFundLimit` | `decimal` | Yes | Annual team engagement fund limit (currency amount). |
| `minimumTeamEngagementParticipation` | `decimal` | Yes | Minimum number of participants required for a team engagement fund event. |
| `allowedCancellationPeriod` | `integer` | Yes | Number of days before an approved leave starts within which the employee may cancel it. |
| `paternityLeavePerYearInDays` | `integer` | No | Paternity leave entitlement in days per year. |
| `maternityLeavePerYearInMonths` | `integer` | No | Maternity leave entitlement in months per year. |
| `officeWeekDays` | `array of DayOfWeek` | Yes | Days of the week that count as working days (e.g. `["Monday", "Tuesday", ...]`). |
| `additionalWorkFromHomeAnnualLimit` | `integer` | Yes | Maximum number of additional work-from-home days allowed per year beyond the standard entitlement. |
| `exchangeOfficeDayAnnualLimit` | `integer` | No | Maximum number of times an employee may exchange an office day per year. |
| `paternalLeaveNoticePeriod` | `integer` | No | Minimum notice period (days) required before paternity leave starts. |
| `extendedLeaveNoticePeriod` | `integer` | No | Minimum notice period (days) required before extended leave starts. |
| `remoteWorkRequestWithinNext` | `integer` | No | Maximum number of days into the future a remote work request may be submitted for. |
| `knowledgeSharingSessionsDocsUrl` | `string` | No | URL linking to knowledge-sharing session documentation. |
| `hrPolicyDocsUrl` | `string` | No | URL linking to the HR policy document. |
| `itPolicyDocsUrl` | `string` | No | URL linking to the IT policy document. |
| `mobileAppInstallationDocUrl` | `string` | No | URL linking to mobile app installation instructions. |
| `profilePersonalInfoViewers` | `array of Role` | No | Roles permitted to view the personal info section of a user profile. |
| `profileContactInfoViewers` | `array of Role` | No | Roles permitted to view the contact info section of a user profile. |
| `profileEducationInfoViewers` | `array of Role` | No | Roles permitted to view the education info section of a user profile. |
| `profileLeaveStatisticsInfoViewers` | `array of Role` | No | Roles permitted to view the leave statistics section of a user profile. |
| `profileAttendanceInfoViewers` | `array of Role` | No | Roles permitted to view the attendance info section of a user profile. |
| `created` | `string (datetime)` | — | UTC timestamp when the record was created. Read-only. |
| `lastModified` | `string (datetime)` | — | UTC timestamp of the last update. Read-only. |
| `creatorId` | `integer` | — | ID of the user who created the record. Read-only. |
| `creatorName` | `string` | — | Display name of the creator. Read-only. |
| `lastModifierId` | `integer` | — | ID of the user who last modified the record. Read-only. |
| `lastModifierName` | `string` | — | Display name of the last modifier. Read-only. |

### LeaveSettingsDto

| Field | Type | Required | Description |
|---|---|---|---|
| `allowedCancellationPeriod` | `integer` | — | Days before leave start within which an approved leave may be cancelled. |
| `casualLeavePerMonth` | `decimal` | — | Casual leave days accrued per calendar month. |
| `maxForwardedLeave` | `decimal` | — | Maximum leave days that can be forwarded to the next year. |
| `sickLeaveWithoutDocPerYear` | `decimal` | — | Sick leave days claimable without documentation per year. |
| `totalSickLeavePerYear` | `decimal` | — | Total sick leave days available per year. |
| `paternityLeavePerYearInDays` | `integer` | — | Paternity leave entitlement in days per year. |
| `maternityLeavePerYearInMonths` | `integer` | — | Maternity leave entitlement in months per year. |
| `paternalLeaveNoticePeriod` | `integer` | — | Minimum notice period (days) required before paternity leave. |
| `extendedLeaveNoticePeriod` | `integer` | — | Minimum notice period (days) required before extended leave. |

### PublicSettingsDto

| Field | Type | Required | Description |
|---|---|---|---|
| `adminEmail` | `string` | — | The administrator contact email address. |
| `knowledgeSharingSessionsDocsUrl` | `string` | — | URL to knowledge-sharing session documentation. |
| `hrPolicyDocsUrl` | `string` | — | URL to the HR policy document. |
| `itPolicyDocsUrl` | `string` | — | URL to the IT policy document. |
| `mobileAppInstallationDocUrl` | `string` | — | URL to mobile app installation instructions. |

### ProfileSettingsDto

| Field | Type | Required | Description |
|---|---|---|---|
| `personalInfoViewers` | `array of Role` | — | Roles that may view the personal info section of any user profile. |
| `contactInfoViewers` | `array of Role` | — | Roles that may view the contact info section of any user profile. |
| `educationInfoViewers` | `array of Role` | — | Roles that may view the education info section of any user profile. |
| `leaveStatisticsInfoViewers` | `array of Role` | — | Roles that may view the leave statistics section of any user profile. |
| `attendanceInfoViewers` | `array of Role` | — | Roles that may view the attendance info section of any user profile. |

### OfficeWeekDaysDto

| Field | Type | Required | Description |
|---|---|---|---|
| `officeWeekDays` | `array of DayOfWeek` | — | Days of the week designated as working days (e.g. `["Monday","Tuesday","Wednesday","Thursday","Friday"]`). |

### FundSettingsDto

| Field | Type | Required | Description |
|---|---|---|---|
| `minimumTeamEngagementParticipation` | `decimal` | — | Minimum number of participants required for a team engagement fund event. |

### Role Enum

| Value | Integer | Description |
|---|---|---|
| `Admin` | 1 | Administrator role. |
| `HR` | 2 | Human resources role. |
| `User` | 3 | Standard employee role. |
| `Team` | 4 | Team lead role. |
| `Guest` | 5 | Guest / external role. |
| `EM` | 6 | Engagement manager role. |

---

## Business Rules

| Rule | Details |
|---|---|
| Single settings record | The system supports exactly one global settings record. `POST /Api/Settings` is a create-or-update operation: if no record exists it inserts; if a record already exists it overwrites it. |
| `adminEmail` is required and must be a valid email | The field carries `[Required]` and `[EmailAddress]` annotations. The request is rejected with `400 Bad Request` if it is missing or malformed. |
| `internalLoginEmail` is required and must be a valid email | Same validation as `adminEmail`. Max 150 characters enforced at the database layer. |
| `internalLoginPassword` is required | The field carries `[Required]`. An empty or missing value fails model validation. |
| Profile visibility is stored as comma-separated strings | The service converts the `Role[]` arrays in the request into comma-separated strings (`ProfileSettingsForTeam`, `ProfileSettingsForGeneralUser`) before persisting. On read, the strings are split and mapped back to `Role[]` arrays. Only `Role.Team` and `Role.User` roles are persisted; Admin and HR visibility is handled by authorization. |
| `GET /Api/Settings` returns `404` when no record exists | The service returns `null` when no settings record has been created yet, and the controller translates this to `404 Not Found`. |
| `GET /Api/Settings/Leave` is accessible to all authenticated users | The `StandardUser` policy covers all roles including Admin and HR. |
| `GET /Api/Settings/OfficeWeekDays` is accessible to all authenticated users | Same `StandardUser` policy. |
| `GET /Api/Settings/Public` is accessible to any authenticated request | The endpoint carries only the top-level `[Authorize]` attribute — no role restriction beyond holding a valid JWT. |
| `GET /Api/Settings/Funds` requires Admin, HR, Team, or EM role | Protected by the `IsHrOrAdminOrTeamOrEm` policy. |
| `GET /Api/Settings/Profile` is restricted to Admin and HR | Protected by the `IsHrOrAdmin` policy. |
| Fund settings throw `400` when no settings record exists | `GetFundSettingsAsync` in the repository throws `SettingsNotFoundException` (maps to `404`) if no row is found. `GetMinimumTeamEngagementParticipationAsync` additionally throws `BadRequestException` (`400`) if the returned value is `0`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/Api/Settings` | Create or update the global settings record. |
| `GET` | `/Api/Settings` | Retrieve the full settings record (HR/Admin only). |
| `GET` | `/Api/Settings/Leave` | Retrieve leave-related settings (all authenticated users). |
| `GET` | `/Api/Settings/Public` | Retrieve public information settings (all authenticated users). |
| `GET` | `/Api/Settings/Profile` | Retrieve profile visibility settings (HR/Admin only). |
| `GET` | `/Api/Settings/OfficeWeekDays` | Retrieve office working-day configuration (all authenticated users). |
| `GET` | `/Api/Settings/Funds` | Retrieve fund-related settings (Admin, HR, Team, EM). |

---

### POST /Api/Settings

Creates the settings record if none exists, or replaces it entirely if one already exists. The `id` in the response reflects the persisted record's primary key.

#### Request

```http
POST /Api/Settings
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "adminEmail": "admin@example.com",              // required; administrator contact email (max 150 chars)
  "leaveRequestEmailRecipients": "Admin,HR",       // roles notified on leave request submission
  "leaveConfirmationEmailRecipients": "Admin,Applicant", // roles notified on leave approval/rejection
  "ewhRequestEmailRecipients": "Admin,Applicant",  // roles notified on extra working hours request
  "ewhConfirmationEmailRecipients": "Admin,Applicant", // roles notified on EWH confirmation
  "remoteWorkRequestEmailRecipients": "Admin,Applicant", // roles notified on remote work request
  "remoteWorkConfirmationEmailRecipients": "Admin,Applicant", // roles notified on remote work confirmation
  "internalLoginEmail": "system@example.com",      // required; internal login email (max 150 chars)
  "internalLoginPassword": "secret",               // required; internal login password
  "minimumHoursForDeductingLunchTime": 5.0,        // required; hours threshold for lunch deduction
  "minimumHalfDayWorkingHour": 4.0,               // required; minimum hours for a half-day
  "casualLeavePerMonth": 1.0,                      // required; casual leave days accrued per month
  "maxForwardedLeave": 30.0,                       // required; max leave days carryover to next year
  "sickLeaveWithoutDocPerYear": 3.0,               // required; undocumented sick leave days per year
  "totalSickLeavePerYear": 14.0,                   // required; total sick leave days per year
  "skillDevelopmentFund": 20000.00,                // required; annual skill development fund per employee
  "teamEngagementFundLimit": 50000.00,             // required; annual team engagement fund limit
  "minimumTeamEngagementParticipation": 5,         // required; minimum participants for a fund event
  "allowedCancellationPeriod": 3,                  // required; days before start within which leave can be cancelled
  "paternityLeavePerYearInDays": 3,                // paternity leave entitlement in days
  "maternityLeavePerYearInMonths": 6,              // maternity leave entitlement in months
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], // required; working days of the week
  "additionalWorkFromHomeAnnualLimit": 12,         // required; extra WFH days allowed per year
  "exchangeOfficeDayAnnualLimit": 4,               // max office-day exchanges per year
  "paternalLeaveNoticePeriod": 7,                  // notice days required before paternity leave
  "extendedLeaveNoticePeriod": 14,                 // notice days required before extended leave
  "remoteWorkRequestWithinNext": 30,               // max days ahead a remote work request can be for
  "knowledgeSharingSessionsDocsUrl": "https://docs.example.com/kss", // URL to KSS docs
  "hrPolicyDocsUrl": "https://docs.example.com/hr", // URL to HR policy document
  "itPolicyDocsUrl": "https://docs.example.com/it", // URL to IT policy document
  "mobileAppInstallationDocUrl": "https://docs.example.com/app", // URL to mobile app install guide
  "profilePersonalInfoViewers": ["User", "Team"],  // roles that can view personal info on profiles
  "profileContactInfoViewers": ["Team"],           // roles that can view contact info on profiles
  "profileEducationInfoViewers": ["User", "Team"], // roles that can view education info on profiles
  "profileLeaveStatisticsInfoViewers": ["Team"],   // roles that can view leave statistics on profiles
  "profileAttendanceInfoViewers": ["Team"]         // roles that can view attendance info on profiles
}
```

#### Success Response — 201 Created

Returns the saved settings record. A `Location` header points to `GET /Api/Settings`.

```jsonc
{
  "id": 1,                                          // primary key of the persisted record
  "adminEmail": "admin@example.com",                // administrator contact email
  "leaveRequestEmailRecipients": "Admin,HR",         // roles notified on leave request submission
  "leaveConfirmationEmailRecipients": "Admin,Applicant", // roles notified on leave approval/rejection
  "ewhRequestEmailRecipients": "Admin,Applicant",    // roles notified on EWH request
  "ewhConfirmationEmailRecipients": "Admin,Applicant", // roles notified on EWH confirmation
  "remoteWorkRequestEmailRecipients": "Admin,Applicant", // roles notified on remote work request
  "remoteWorkConfirmationEmailRecipients": "Admin,Applicant", // roles notified on remote work confirmation
  "internalLoginEmail": "system@example.com",        // internal login email
  "internalLoginPassword": "secret",                 // internal login password
  "minimumHoursForDeductingLunchTime": 5.0,          // hours threshold for lunch deduction
  "minimumHalfDayWorkingHour": 4.0,                 // minimum hours for a half-day
  "casualLeavePerMonth": 1.0,                        // casual leave days per month
  "maxForwardedLeave": 30.0,                         // max leave days carried forward per year
  "sickLeaveWithoutDocPerYear": 3.0,                 // undocumented sick leave days per year
  "totalSickLeavePerYear": 14.0,                     // total sick leave days per year
  "skillDevelopmentFund": 20000.00,                  // annual skill development fund per employee
  "teamEngagementFundLimit": 50000.00,               // annual team engagement fund limit
  "minimumTeamEngagementParticipation": 5,           // minimum participants for a fund event
  "allowedCancellationPeriod": 3,                    // cancellation window in days before leave start
  "paternityLeavePerYearInDays": 3,                  // paternity leave days per year
  "maternityLeavePerYearInMonths": 6,                // maternity leave months per year
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], // working days
  "additionalWorkFromHomeAnnualLimit": 12,           // extra WFH days per year
  "exchangeOfficeDayAnnualLimit": 4,                 // max office-day exchanges per year
  "paternalLeaveNoticePeriod": 7,                    // notice days before paternity leave
  "extendedLeaveNoticePeriod": 14,                   // notice days before extended leave
  "remoteWorkRequestWithinNext": 30,                 // max days ahead for remote work requests
  "knowledgeSharingSessionsDocsUrl": "https://docs.example.com/kss", // KSS docs URL
  "hrPolicyDocsUrl": "https://docs.example.com/hr",  // HR policy docs URL
  "itPolicyDocsUrl": "https://docs.example.com/it",  // IT policy docs URL
  "mobileAppInstallationDocUrl": "https://docs.example.com/app", // mobile app install guide URL
  "profilePersonalInfoViewers": ["User", "Team"],    // roles that can view personal info on profiles
  "profileContactInfoViewers": ["Team"],             // roles that can view contact info on profiles
  "profileEducationInfoViewers": ["User", "Team"],   // roles that can view education info on profiles
  "profileLeaveStatisticsInfoViewers": ["Team"],     // roles that can view leave statistics on profiles
  "profileAttendanceInfoViewers": ["Team"],          // roles that can view attendance info on profiles
  "created": "2024-06-01T07:30:00Z",                 // UTC timestamp of record creation
  "lastModified": null,                              // UTC timestamp of last update; null if never updated
  "creatorId": 42,                                   // ID of the user who created the record
  "creatorName": "Jane Doe",                         // display name of the creator
  "lastModifierId": null,                            // ID of last modifier; null if never updated
  "lastModifierName": null                           // display name of last modifier; null if never updated
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `adminEmail` is missing or not a valid email address. |
| `400 Bad Request` | `internalLoginEmail` is missing or not a valid email address. |
| `400 Bad Request` | `internalLoginPassword` is missing. |
| `400 Bad Request` | Any other `[Required]` field is missing or fails validation. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Settings

Returns the full settings record including all email routing, leave quotas, fund limits, working-day configuration, and profile visibility settings. Profile visibility `Role[]` arrays are reconstructed from the stored comma-separated strings on every read.

#### Request

```http
GET /Api/Settings
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                                          // primary key of the settings record
  "adminEmail": "admin@example.com",                // administrator contact email
  "leaveRequestEmailRecipients": "Admin,HR",         // roles notified on leave request submission
  "leaveConfirmationEmailRecipients": "Admin,Applicant", // roles notified on leave approval/rejection
  "ewhRequestEmailRecipients": "Admin,Applicant",    // roles notified on EWH request
  "ewhConfirmationEmailRecipients": "Admin,Applicant", // roles notified on EWH confirmation
  "remoteWorkRequestEmailRecipients": "Admin,Applicant", // roles notified on remote work request
  "remoteWorkConfirmationEmailRecipients": "Admin,Applicant", // roles notified on remote work confirmation
  "internalLoginEmail": "system@example.com",        // internal login email
  "internalLoginPassword": "secret",                 // internal login password
  "minimumHoursForDeductingLunchTime": 5.0,          // hours threshold for lunch deduction
  "minimumHalfDayWorkingHour": 4.0,                 // minimum hours for a half-day
  "casualLeavePerMonth": 1.0,                        // casual leave days accrued per month
  "maxForwardedLeave": 30.0,                         // max leave days carried forward per year
  "sickLeaveWithoutDocPerYear": 3.0,                 // undocumented sick leave days per year
  "totalSickLeavePerYear": 14.0,                     // total sick leave days per year
  "skillDevelopmentFund": 20000.00,                  // annual skill development fund per employee
  "teamEngagementFundLimit": 50000.00,               // annual team engagement fund limit
  "minimumTeamEngagementParticipation": 5,           // minimum participants for a fund event
  "allowedCancellationPeriod": 3,                    // cancellation window in days before leave start
  "paternityLeavePerYearInDays": 3,                  // paternity leave days per year
  "maternityLeavePerYearInMonths": 6,                // maternity leave months per year
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], // working days
  "additionalWorkFromHomeAnnualLimit": 12,           // extra WFH days per year
  "exchangeOfficeDayAnnualLimit": 4,                 // max office-day exchanges per year
  "paternalLeaveNoticePeriod": 7,                    // notice days before paternity leave
  "extendedLeaveNoticePeriod": 14,                   // notice days before extended leave
  "remoteWorkRequestWithinNext": 30,                 // max days ahead for remote work requests
  "knowledgeSharingSessionsDocsUrl": "https://docs.example.com/kss", // KSS docs URL
  "hrPolicyDocsUrl": "https://docs.example.com/hr",  // HR policy docs URL
  "itPolicyDocsUrl": "https://docs.example.com/it",  // IT policy docs URL
  "mobileAppInstallationDocUrl": "https://docs.example.com/app", // mobile app install guide URL
  "profilePersonalInfoViewers": ["User", "Team"],    // roles that can view personal info on profiles
  "profileContactInfoViewers": ["Team"],             // roles that can view contact info on profiles
  "profileEducationInfoViewers": ["User", "Team"],   // roles that can view education info on profiles
  "profileLeaveStatisticsInfoViewers": ["Team"],     // roles that can view leave statistics on profiles
  "profileAttendanceInfoViewers": ["Team"],          // roles that can view attendance info on profiles
  "created": "2024-06-01T07:30:00Z",                 // UTC timestamp of record creation
  "lastModified": "2024-06-08T10:00:00Z",            // UTC timestamp of the most recent update
  "creatorId": 42,                                   // ID of the user who originally created the record
  "creatorName": "Jane Doe",                         // display name of the original creator
  "lastModifierId": 42,                              // ID of the user who last updated the record
  "lastModifierName": "Jane Doe"                     // display name of the last modifier
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No settings record has been created yet. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Settings/Leave

Returns leave quota and policy settings. Accessible to all authenticated users.

#### Request

```http
GET /Api/Settings/Leave
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "allowedCancellationPeriod": 3,           // days before leave start within which it can be cancelled
  "casualLeavePerMonth": 1.0,               // casual leave days accrued per calendar month
  "maxForwardedLeave": 30.0,                // maximum leave days that can be carried forward to next year
  "sickLeaveWithoutDocPerYear": 3.0,        // sick leave days claimable without documentation per year
  "totalSickLeavePerYear": 14.0,            // total sick leave days available per year
  "paternityLeavePerYearInDays": 3,         // paternity leave entitlement in days per year
  "maternityLeavePerYearInMonths": 6,       // maternity leave entitlement in months per year
  "paternalLeaveNoticePeriod": 7,           // minimum notice days before paternity leave
  "extendedLeaveNoticePeriod": 14           // minimum notice days before extended leave
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Token is valid but the user does not satisfy the `StandardUser` policy. |

---

### GET /Api/Settings/Public

Returns publicly surfaced information settings. Accessible to any authenticated user regardless of role.

#### Request

```http
GET /Api/Settings/Public
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "adminEmail": "admin@example.com",                        // administrator contact email address
  "knowledgeSharingSessionsDocsUrl": "https://docs.example.com/kss", // URL to KSS documentation
  "hrPolicyDocsUrl": "https://docs.example.com/hr",          // URL to HR policy document
  "itPolicyDocsUrl": "https://docs.example.com/it",          // URL to IT policy document
  "mobileAppInstallationDocUrl": "https://docs.example.com/app" // URL to mobile app install guide
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /Api/Settings/Profile

Returns the profile section visibility configuration, indicating which roles may view each section of a user's profile. Restricted to HR and Admin.

#### Request

```http
GET /Api/Settings/Profile
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "personalInfoViewers": ["User", "Team"],          // roles permitted to view personal info section
  "contactInfoViewers": ["Team"],                   // roles permitted to view contact info section
  "educationInfoViewers": ["User", "Team"],         // roles permitted to view education info section
  "leaveStatisticsInfoViewers": ["Team"],           // roles permitted to view leave statistics section
  "attendanceInfoViewers": ["Team"]                 // roles permitted to view attendance info section
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /Api/Settings/OfficeWeekDays

Returns the list of days designated as office working days. Accessible to all authenticated users.

#### Request

```http
GET /Api/Settings/OfficeWeekDays
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "officeWeekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"] // configured working days
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Token is valid but the user does not satisfy the `StandardUser` policy. |

---

### GET /Api/Settings/Funds

Returns fund-related settings. Accessible to Admin, HR, Team leads, and Engagement Managers.

#### Request

```http
GET /Api/Settings/Funds
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "minimumTeamEngagementParticipation": 5 // minimum participants required for a team engagement fund event
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No settings record exists (`SettingsNotFoundException` thrown by repository). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not Admin, HR, Team lead, or EM. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                              // mirrors the HTTP status code
  "title": "AdminEmail field is required",    // human-readable error message
  "instance": "/Api/Settings",               // request path where the error occurred
  "detail": "..."                             // stack trace; only present in development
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
| Create settings for the first time | `POST` with all required fields, no record in DB | `201 Created` with the persisted record |
| Update existing settings | `POST` when a settings record already exists | `201 Created`; the existing record is overwritten with new values |
| Missing `adminEmail` | `POST` without `adminEmail` | `400 Bad Request` — required field validation failure |
| Invalid `adminEmail` format | `POST` with `adminEmail: "not-an-email"` | `400 Bad Request` — email format validation failure |
| Missing `internalLoginPassword` | `POST` without `internalLoginPassword` | `400 Bad Request` — required field validation failure |
| Profile viewers persist correctly | `POST` with `profilePersonalInfoViewers: ["User","Team"]` then `GET` | `GET` response contains `profilePersonalInfoViewers: ["User","Team"]` |
| Profile viewers with empty arrays | `POST` with `profilePersonalInfoViewers: []` | Stored as empty string; `GET` returns empty array `[]` for that section |
| Get settings when record exists | `GET /Api/Settings`, record exists | `200 OK` with full settings including reconstructed `Role[]` arrays |
| Get settings when no record exists | `GET /Api/Settings`, empty database | `404 Not Found` |
| Get leave settings as standard user | `GET /Api/Settings/Leave` with standard user JWT | `200 OK` with leave quota fields |
| Get public settings | `GET /Api/Settings/Public` with any valid JWT | `200 OK` with admin email and doc URLs |
| Get public settings without auth | `GET /Api/Settings/Public` without JWT | `401 Unauthorized` |
| Get profile settings as HR | `GET /Api/Settings/Profile` with HR role JWT | `200 OK` with visibility arrays per profile section |
| Get profile settings as standard user | `GET /Api/Settings/Profile` with User role JWT | `403 Forbidden` |
| Get office week days as standard user | `GET /Api/Settings/OfficeWeekDays` with any authenticated user | `200 OK` with `officeWeekDays` array |
| Get fund settings as Team lead | `GET /Api/Settings/Funds` with Team role JWT | `200 OK` with `minimumTeamEngagementParticipation` |
| Get fund settings as standard user | `GET /Api/Settings/Funds` with User role JWT | `403 Forbidden` |
| Get fund settings when no record exists | `GET /Api/Settings/Funds` with Admin JWT, empty database | `404 Not Found` |
| Unauthenticated request to any endpoint | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role on restricted endpoint | `POST /Api/Settings` with standard User JWT | `403 Forbidden` |
