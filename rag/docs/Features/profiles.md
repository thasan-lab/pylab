# Profiles API

## Feature Overview

Manages employee profile data, which is a multi-part record composed of core profile fields plus nested sub-sections for contact information, personal information, education history, and skills. Profiles are created or updated atomically in a single database transaction. The read endpoints enforce visibility rules driven by profile settings: which sections (contact, personal, education, attendance statistics, leave statistics) are visible depends on the viewer's role, team membership, and whether the viewer is the profile owner.

**Base path:** `/api`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** All authenticated users may read profiles (visibility of sensitive sections is controlled per-section). Create/update requires Admin | HR.

---

## Data Model

### ProfileUpsertDto (request body for POST /api/Profiles)

| Field | Type | Required | Description |
|---|---|---|---|
| `userId` | `integer` | Yes | ID of the user whose profile is being created or updated. |
| `displayName` | `string` | No | Short name or nickname shown in UI and Slack. |
| `designation` | `string` | No | Job title (e.g. "Software Engineer"). |
| `role` | `string` | No | System role label stored on the profile (not the auth role). |
| `teamRole` | `string` | No | The user's role within their team (e.g. "Team Lead"). |
| `mobileNumber` | `string` | No | Mobile phone number (max 20 chars). |
| `gender` | `integer` | No | `10` = Male, `20` = Female. |
| `slackDisplayName` | `string` | No | Display name in Slack (max 255 chars). |
| `slackMemberId` | `string` | No | Slack member ID (max 50 chars). |
| `photoFileName` | `string` | No | Filename of the uploaded avatar; the service renames it to `{userId}.{ext}` and moves it to `Media/avatars/`. |
| `joiningDate` | `string (datetime)` | No | ISO 8601 date-time when the user joined the company. |
| `careerStartDate` | `string (datetime)` | No | ISO 8601 date-time when the user's professional career began (used to compute total working experience). |
| `cvLink` | `string` | No | URL link to the user's CV/resume (max 255 chars). |
| `facebookLink` | `string` | No | URL link to the user's Facebook profile (max 255 chars). |
| `linkedInLink` | `string` | No | URL link to the user's LinkedIn profile (max 255 chars). |
| `employeeId` | `string` | No | Exactly 9 numeric digits, or empty/null to clear. Must match pattern `^\d{9}$`. |
| `resourceType` | `integer` | No | `0` = None, `1` = Developer, `2` = Mobile Dev, `3` = Quality Assurance, `4` = DevOps, `5` = Designer. |
| `educationInfos` | `array<ProfileEducationInfoDto>` | No | List of education records (Masters, Bachelors, HSC). |
| `personalInfo` | `ProfilePersonalInfoDto` | No | Personal information sub-object. Skipped entirely if all fields are null/empty. |
| `contactInfo` | `ProfileContactInfoDto` | No | Contact information sub-object. Skipped entirely if all fields are null/empty. |
| `skills` | `array<ProfileSkillInfoDto>` | No | List of skill references by skill ID. Replaces the existing skill list. |

### ProfileEducationInfoDto (nested in upsert and read)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Record ID (auto-assigned on create). |
| `educationType` | `integer` | No | `1` = Masters, `2` = Bachelors, `3` = HSC. |
| `institute` | `string` | Conditional | Name of the institution. Required together with `degree` and `passingYear` if any of the three is provided. |
| `degree` | `string` | Conditional | Degree or qualification name. Required together with `institute` and `passingYear` if any of the three is provided. |
| `passingYear` | `string` | Conditional | Year of passing (stored as a string). Required together with `institute` and `degree` if any of the three is provided. |

### ProfilePersonalInfoDto (nested in upsert and read)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Record ID (auto-assigned on create). |
| `bloodGroup` | `string` | No | Blood group label (e.g. `"A (+)"`). Sanitized on set. |
| `dateOfBirth` | `string (datetime)` | No | Date of birth. Sanitized on set. |
| `age` | `string` | — | Computed read-only field, e.g. `"30 years"`. Not accepted on write. |
| `maritalStatus` | `string` | No | Marital status. Sanitized on set. |
| `nIdNumber` | `string` | No | National ID number. Sanitized on set. |
| `passportNumber` | `string` | No | Passport number. Sanitized on set. |
| `tinNumber` | `string` | No | Tax Identification Number. |

### ProfileContactInfoDto (nested in upsert and read)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Record ID (auto-assigned on create). |
| `personalEmail` | `string` | No | Personal (non-work) email address. |
| `presentAddress` | `string` | No | Current residential address. |
| `permanentAddress` | `string` | No | Permanent home address. |
| `secondaryContactName` | `string` | No | Name of emergency/secondary contact. |
| `secondaryContactPhoneNo` | `string` | No | Phone number of emergency/secondary contact. |
| `secondaryContactRelation` | `string` | No | Relationship to the secondary contact. |

### ProfileSkillInfoDto (nested in upsert and read)

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Skill record ID used to match against existing skill entries. |
| `name` | `string` | — | Skill name (read-only on response; not used on write — skills are identified by ID). |

### ProfileDto (response for GET endpoints)

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | Profile record primary key. |
| `userId` | `integer` | ID of the user this profile belongs to. |
| `name` | `string` | Full name of the user (sourced from the User entity). |
| `teamNames` | `array<string>` | List of team names the user belongs to. |
| `displayName` | `string` | Short display name or nickname. |
| `designation` | `string` | Job title. |
| `slackDisplayName` | `string` | Slack display name. |
| `slackMemberId` | `string` | Slack member ID. |
| `email` | `string` | Work email (sourced from the User entity). |
| `mobileNumber` | `string` | Mobile phone number. |
| `gender` | `integer` | `10` = Male, `20` = Female. |
| `photoFileName` | `string` | Avatar filename, relative to `Media/avatars/`. |
| `joiningDate` | `string (datetime)` | Date the user joined the company. |
| `yearsOfExperienceAtCefalo` | `string` | Computed duration string from `joiningDate` to now (e.g. `"3 years 2 months"`). |
| `careerStartDate` | `string (datetime)` | Date the user's career began. |
| `totalWorkingExperience` | `string` | Computed duration string from `careerStartDate` to now. |
| `cvLink` | `string` | CV/resume link. Visible only to Admin/HR or the profile owner. |
| `facebookLink` | `string` | Facebook profile URL. |
| `linkedInLink` | `string` | LinkedIn profile URL. |
| `employeeId` | `string` | 9-digit employee identifier. |
| `departmentId` | `integer` | FK to the department the user belongs to. |
| `departmentCode` | `string` | Short department code. |
| `resourceType` | `integer` | Resource type integer value (see `ProfileUpsertDto.resourceType`). |
| `role` | `string` | System role label. Visible only to Admin/HR. |
| `teamRole` | `string` | Team role label. Visible only to Admin/HR. |
| `department` | `string` | Department name. Visible only to Admin/HR. |
| `userDto` | `UserDto` | Full user record. Visible only to Admin/HR. |
| `educationInfos` | `array<ProfileEducationInfoDto>` | Education records. Visibility controlled by profile settings. |
| `personalInfo` | `ProfilePersonalInfoDto` | Personal information. Visibility controlled by profile settings. |
| `contactInfo` | `ProfileContactInfoDto` | Contact information. Visibility controlled by profile settings. |
| `skills` | `array<ProfileSkillInfoDto>` | Skills list. Always visible. |
| `employeeCertification` | `array<EmployeeCertificationDto>` | Certifications. |
| `userAttendanceStatDto` | `UserAttendanceStatDto` | Attendance statistics. Visibility controlled by profile settings. `null` if the viewer lacks permission. |
| `userLeaveStatDto` | `UserLeaveStatDto` | Leave statistics. Visibility controlled by profile settings. `null` if the viewer lacks permission. |
| `created` | `string (datetime)` | UTC timestamp when the profile record was created. |
| `lastModified` | `string (datetime)` | UTC timestamp of the last update. |
| `creatorId` | `integer` | ID of the user who created the record. |
| `creatorName` | `string` | Display name of the creator. |
| `lastModifierId` | `integer` | ID of the last modifier. |
| `lastModifierName` | `string` | Display name of the last modifier. |

### ProfileShortDto (response for GET /api/Users/{id}/Profile/Short)

| Field | Type | Description |
|---|---|---|
| `id` | `integer` | Profile record primary key. |
| `userId` | `integer` | ID of the user this profile belongs to. |
| `name` | `string` | Full name of the user. |
| `teamNames` | `array<string>` | List of team names the user belongs to. |
| `created` | `string (datetime)` | UTC creation timestamp. |
| `lastModified` | `string (datetime)` | UTC last-modified timestamp. |
| `creatorId` | `integer` | ID of the creator. |
| `creatorName` | `string` | Name of the creator. |
| `lastModifierId` | `integer` | ID of the last modifier. |
| `lastModifierName` | `string` | Name of the last modifier. |

---

## Business Rules

| Rule | Details |
|---|---|
| Upsert is atomic | All sub-sections (contact info, personal info, education info, skill info) are created or updated inside a single database transaction. If any step fails, the whole operation is rolled back. |
| Photo is renamed on save | If `photoFileName` is provided and its name does not already equal `{userId}.{ext}`, the file is moved from its temporary location to `Media/avatars/{userId}.{ext}`. |
| `employeeId` must be exactly 9 digits or empty | The `EmployeeId` field is validated by regex `^\d{9}$`. An empty/null value clears the existing employee ID. |
| Education entries must be complete or absent | For each education entry in `educationInfos`, if any of `institute`, `degree`, or `passingYear` is non-blank, all three must be non-blank. Partial entries return `400 Bad Request`. |
| Education entries are replaced in bulk | If the profile has no existing education records, all entries in `educationInfos` are inserted. If records already exist, they are updated in bulk (not item-by-item). |
| Skill entries are diffed on update | On update, skill entries present in the database but absent from the request are deleted; entries in the request but absent from the database are inserted. Skills are matched by `id`. |
| Contact and personal sub-sections are skipped if entirely empty | If all fields of `contactInfo` or `personalInfo` are null/whitespace, that sub-section is not written to the database. |
| A user event is published after every upsert | After a successful profile save, an `Update` user event is published to the message broker so downstream consumers can sync the updated user data. |
| Full `ProfileDto` visibility is permission-gated | `GET /api/Users/{id}/Profile` applies profile settings to decide which sections to include. Admin/HR always see everything. A team member or the profile owner may see sections based on the configured `*Viewers` arrays in profile settings. Non-admin, non-owner viewers never see `userDto`, `role`, `cvLink`, `department`, `teamRole`, or `careerStartDate`. The profile owner additionally has `role` and `userDto` stripped. |
| User must exist to retrieve a full profile | `GET /api/Users/{id}/Profile` first checks that the user with the given `id` exists. If not, it throws a `412 Precondition Failed` before querying the profile. |
| Short profile returns `null` as `200 OK` | `GET /api/Users/{id}/Profile/Short` returns `404 Not Found` only when the profile entity is `null`; no user existence check is performed. |
| `GetBloodGroups` returns a lookup dictionary | Returns all blood group enum values keyed by display name (e.g. `"A (+)"`) with the description as value. Used to populate dropdowns. |
| `GetSkills` returns a lookup dictionary | Returns all skill records from the database keyed by `id` with the skill name as value. Used to populate skills dropdowns. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/Profiles` | Create or update a user's full profile (upsert). |
| `GET` | `/api/Users/{id}/Profile` | Retrieve the full profile for a user, with permission-gated sections. |
| `GET` | `/api/Users/{id}/Profile/Short` | Retrieve a minimal profile (name and team names only). |
| `GET` | `/api/BloodGroups` | Retrieve all blood group options as a key-value lookup. |
| `GET` | `/api/Profile/Skills` | Retrieve all available skills as a key-value lookup. |

---

### POST /api/Profiles

Creates a new profile or updates an existing profile for the specified user. All sub-sections are persisted atomically. Requires HR or Admin role.

#### Request

```http
POST /api/Profiles
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "userId": 7,                          // required — ID of the user whose profile is being saved
  "displayName": "John D.",             // short display name or nickname
  "designation": "Software Engineer",  // job title
  "role": "User",                       // system role label stored on the profile
  "teamRole": "Team Lead",              // role within the team
  "mobileNumber": "+8801700000000",     // mobile phone number
  "gender": 10,                         // 10 = Male, 20 = Female
  "slackDisplayName": "johnd",          // Slack display name
  "slackMemberId": "U01ABC123",         // Slack member ID
  "photoFileName": "tmp_avatar.png",   // temporary filename; service renames it to {userId}.png
  "joiningDate": "2020-01-15T00:00:00Z", // date the user joined the company
  "careerStartDate": "2018-06-01T00:00:00Z", // date the user's career began
  "cvLink": "https://example.com/cv/johnd.pdf", // link to CV/resume
  "facebookLink": "https://facebook.com/johnd",  // Facebook profile URL
  "linkedInLink": "https://linkedin.com/in/johnd", // LinkedIn profile URL
  "employeeId": "123456789",            // exactly 9 numeric digits, or null/empty to clear
  "resourceType": 1,                   // 0=None, 1=Developer, 2=Mobile Dev, 3=QA, 4=DevOps, 5=Designer
  "educationInfos": [
    {
      "educationType": 2,              // 1=Masters, 2=Bachelors, 3=HSC
      "institute": "BUET",             // institution name — all three fields required together
      "degree": "B.Sc in CSE",         // degree name — all three fields required together
      "passingYear": "2017"            // year of passing — all three fields required together
    }
  ],
  "personalInfo": {
    "bloodGroup": "A (+)",             // blood group display name
    "dateOfBirth": "1995-03-20T00:00:00Z", // date of birth
    "maritalStatus": "Single",         // marital status
    "nIdNumber": "1234567890123",      // national ID number
    "passportNumber": "AB1234567",     // passport number
    "tinNumber": "12345678"            // tax identification number
  },
  "contactInfo": {
    "personalEmail": "john@personal.com",       // personal (non-work) email
    "presentAddress": "123 Main St, Dhaka",     // current residential address
    "permanentAddress": "456 Home Rd, Chittagong", // permanent address
    "secondaryContactName": "Jane Doe",         // emergency contact name
    "secondaryContactPhoneNo": "+8801800000001", // emergency contact phone number
    "secondaryContactRelation": "Spouse"        // relationship to emergency contact
  },
  "skills": [
    { "id": 3 },   // skill reference by ID; name is not used on write
    { "id": 7 }
  ]
}
```

#### Success Response — 200 OK

Empty body on success. The response contains no content.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `userId` is missing or zero. |
| `400 Bad Request` | `employeeId` is provided but does not match `^\d{9}$`. |
| `400 Bad Request` | An education entry has some but not all of `institute`, `degree`, `passingYear` filled in. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user is not HR or Admin. |

---

### GET /api/Users/{id}/Profile

Retrieves the full profile for the specified user. The sections included in the response depend on the caller's role, team membership, and whether the caller is the profile owner, as configured in the system-wide profile settings.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose profile is requested. |

#### Request

```http
GET /api/Users/7/Profile
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 12,                                    // profile record primary key
  "userId": 7,                                 // ID of the user this profile belongs to
  "name": "John Doe",                          // full user name (from User entity)
  "teamNames": ["Phoenix", "Alpha"],           // teams the user belongs to
  "displayName": "John D.",                    // short display name
  "designation": "Software Engineer",          // job title
  "slackDisplayName": "johnd",                 // Slack display name
  "slackMemberId": "U01ABC123",                // Slack member ID
  "email": "john.doe@company.com",             // work email (from User entity)
  "mobileNumber": "+8801700000000",            // mobile phone number
  "gender": 10,                                // 10 = Male, 20 = Female
  "photoFileName": "7.png",                   // avatar filename under Media/avatars/
  "joiningDate": "2020-01-15T00:00:00Z",      // date joined the company
  "yearsOfExperienceAtCefalo": "5 years 2 months", // computed from joiningDate to now
  "careerStartDate": "2018-06-01T00:00:00Z",  // career start date (Admin/HR or owner only)
  "totalWorkingExperience": "7 years 6 months", // computed from careerStartDate to now
  "cvLink": "https://example.com/cv/johnd.pdf", // CV link (Admin/HR or owner only)
  "facebookLink": "https://facebook.com/johnd", // Facebook profile URL
  "linkedInLink": "https://linkedin.com/in/johnd", // LinkedIn profile URL
  "employeeId": "123456789",                  // 9-digit employee ID
  "departmentId": 2,                           // FK to department
  "departmentCode": "ENG",                    // department code
  "resourceType": 1,                           // resource type integer
  "role": "User",                              // system role (Admin/HR only)
  "teamRole": "Team Lead",                     // team role (Admin/HR only)
  "department": "Engineering",                 // department name (Admin/HR only)
  "userDto": {                                 // full user record (Admin/HR only)
    "id": 7,
    "name": "John Doe",
    "displayName": "John D.",
    "attSysUserId": 1001,
    "email": "john.doe@company.com",
    "role": 3,                                 // Role enum: 1=Admin,2=HR,3=User,4=Team,5=Guest,6=EM
    "joiningDate": "2020-01-15T00:00:00Z",
    "lastWorkingDate": null,
    "isActive": true,
    "clientEmail": null,
    "hideEmail": false,
    "isSetLeaveBalanceToZero": false,
    "isRemoteWorkDisabled": null,
    "departmentId": 2,
    "created": "2020-01-10T08:00:00Z",
    "lastModified": null,
    "creatorId": 1,
    "creatorName": "Admin User",
    "lastModifierId": null,
    "lastModifierName": null
  },
  "educationInfos": [                          // null if viewer lacks EducationInfo permission
    {
      "id": 5,
      "educationType": 2,                      // 1=Masters, 2=Bachelors, 3=HSC
      "institute": "BUET",
      "degree": "B.Sc in CSE",
      "passingYear": "2017",
      "created": "2021-05-10T10:00:00Z",
      "lastModified": null,
      "creatorId": 1,
      "creatorName": "Admin User",
      "lastModifierId": null,
      "lastModifierName": null
    }
  ],
  "personalInfo": {                            // null if viewer lacks PersonalInfo permission
    "id": 8,
    "bloodGroup": "A (+)",
    "dateOfBirth": "1995-03-20T00:00:00Z",
    "age": "30 years",                         // computed read-only field
    "maritalStatus": "Single",
    "nIdNumber": "1234567890123",
    "passportNumber": "AB1234567",
    "tinNumber": "12345678",
    "created": "2021-05-10T10:00:00Z",
    "lastModified": null,
    "creatorId": 1,
    "creatorName": "Admin User",
    "lastModifierId": null,
    "lastModifierName": null
  },
  "contactInfo": {                             // null if viewer lacks ContactInfo permission
    "id": 9,
    "personalEmail": "john@personal.com",
    "presentAddress": "123 Main St, Dhaka",
    "permanentAddress": "456 Home Rd, Chittagong",
    "secondaryContactName": "Jane Doe",
    "secondaryContactPhoneNo": "+8801800000001",
    "secondaryContactRelation": "Spouse",
    "created": "2021-05-10T10:00:00Z",
    "lastModified": null,
    "creatorId": 1,
    "creatorName": "Admin User",
    "lastModifierId": null,
    "lastModifierName": null
  },
  "skills": [                                  // always included
    { "id": 3, "name": "C#" },
    { "id": 7, "name": "React" }
  ],
  "employeeCertification": [                   // certifications list
    {
      "id": 1,
      "title": "AWS Certified Developer",
      "description": "Associate level certification",
      "link": "https://aws.amazon.com/certification/",
      "created": "2023-01-15T00:00:00Z",
      "lastModified": null,
      "creatorId": 7,
      "creatorName": "John Doe",
      "lastModifierId": null,
      "lastModifierName": null
    }
  ],
  "userAttendanceStatDto": {                   // null if viewer lacks AttendanceInfo permission
    "id": 0,
    "totalWorkingDays": 22.0,                  // total working days in the current period
    "officePresence": 18.5,                    // days present in the office
    "lateEntries": 3,                          // number of late check-ins
    "lessHours": 2,                            // number of days with insufficient hours worked
    "created": null,
    "lastModified": null,
    "creatorId": null,
    "creatorName": null,
    "lastModifierId": null,
    "lastModifierName": null
  },
  "userLeaveStatDto": {                        // null if viewer lacks LeaveStatistics permission
    "id": 0,
    "forwardedLeave": 2.0,                     // leave days carried forward from the previous year
    "currentYearLeave": 18.0,                  // leave entitlement for the current year
    "totalAvailableLeaves": 20.0,              // total leaves available (forwarded + current year)
    "casualLeaves": 14.0,                      // casual leaves taken
    "remainingLeaves": 6.0,                    // remaining leave balance
    "sickLeaves": 1.0,                         // sick leaves taken
    "parentalLeaves": 0.0,                     // parental leaves taken
    "unpaidLeaves": 0.0,                       // unpaid leaves taken
    "leavesAvailed": 15.0,                     // total leaves availed
    "extraWorkingDays": 1.0,                   // extra working days credited
    "created": null,
    "lastModified": null,
    "creatorId": null,
    "creatorName": null,
    "lastModifierId": null,
    "lastModifierName": null
  },
  "created": "2021-05-10T10:00:00Z",           // UTC timestamp the profile was created
  "lastModified": "2024-03-01T09:00:00Z",      // UTC timestamp of the last update
  "creatorId": 1,                              // ID of the user who created the record
  "creatorName": "Admin User",                 // name of the creator
  "lastModifierId": 1,                         // ID of the last modifier
  "lastModifierName": "Admin User"             // name of the last modifier
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | The profile entity does not exist for a user who exists. |
| `412 Precondition Failed` | No user exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Users/{id}/Profile/Short

Retrieves a minimal profile containing only the user's name and team names. No permission-based section filtering is applied.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the user whose short profile is requested. |

#### Request

```http
GET /api/Users/7/Profile/Short
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 12,                           // profile record primary key
  "userId": 7,                        // ID of the user this profile belongs to
  "name": "John Doe",                 // full user name
  "teamNames": ["Phoenix", "Alpha"],  // list of team names the user belongs to
  "created": "2021-05-10T10:00:00Z",  // UTC creation timestamp
  "lastModified": "2024-03-01T09:00:00Z", // UTC last-modified timestamp
  "creatorId": 1,                     // ID of the user who created the record
  "creatorName": "Admin User",        // name of the creator
  "lastModifierId": 1,                // ID of the last modifier
  "lastModifierName": "Admin User"    // name of the last modifier
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No profile record exists for the given user `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/BloodGroups

Returns all supported blood group values as a dictionary keyed by display name. Intended for populating dropdowns.

#### Request

```http
GET /api/BloodGroups
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "A (+)": "APositive",   // display name → enum field name
  "A (-)": "ANegative",
  "B (+)": "BPositive",
  "B (-)": "BNegative",
  "O (+)": "OPositive",
  "O (-)": "ONegative",
  "AB (+)": "AbPositive",
  "AB (-)": "AbNegative"
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/Profile/Skills

Returns all skills defined in the system as a dictionary keyed by skill ID. Intended for populating skills dropdowns.

#### Request

```http
GET /api/Profile/Skills
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "1": "JavaScript",  // skill ID → skill name
  "2": "TypeScript",
  "3": "C#",
  "7": "React"
}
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
  "status": 400,                                                     // mirrors the HTTP status code
  "title": "Institute, degree and passing year all are required for Bachelors", // human-readable error message
  "instance": "/api/Profiles",                                       // request path where the error occurred
  "detail": "..."                                                    // stack trace; only present in development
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
| Create a new profile (no existing record) | `POST /api/Profiles` with a valid `userId` that has no profile yet | `200 OK`; profile and all provided sub-sections are created; avatar renamed if `photoFileName` is provided |
| Update an existing profile | `POST /api/Profiles` with a valid `userId` that already has a profile | `200 OK`; profile and all provided sub-sections are updated atomically |
| Clear employee ID | `POST /api/Profiles` with `"employeeId": ""` or `null` | `200 OK`; `EmployeeId` is set to `null` in the database |
| Invalid employee ID format | `POST /api/Profiles` with `"employeeId": "12345"` (not 9 digits) | `400 Bad Request` — regex validation failure |
| Partial education entry (missing passingYear) | `POST /api/Profiles` with an education entry having `institute` and `degree` but no `passingYear` | `400 Bad Request` — all three fields required together |
| Empty education entry (all blank) | `POST /api/Profiles` with an education entry where all three fields are blank | `200 OK` — entry with all-blank fields is not treated as partial; the list is skipped |
| Education entries list is empty | `POST /api/Profiles` with `"educationInfos": []` | `200 OK` — education sub-section is not touched |
| Contact info all empty | `POST /api/Profiles` where all `contactInfo` fields are null/whitespace | `200 OK` — contact info sub-section is skipped entirely |
| Personal info all empty | `POST /api/Profiles` where all `personalInfo` fields are null/whitespace | `200 OK` — personal info sub-section is skipped entirely |
| Skill sync — remove old skills | `POST /api/Profiles` where existing skill IDs 3,7 are in DB; request sends only ID 3 | Skill ID 7 is deleted; skill ID 3 is retained |
| Skill sync — add new skill | `POST /api/Profiles` where existing skill ID 3 is in DB; request sends IDs 3 and 9 | Skill ID 9 is inserted; ID 3 is retained |
| Admin retrieves full profile | `GET /api/Users/7/Profile` with Admin token | `200 OK` with all sections including `userDto`, `role`, `cvLink`, `department`, `teamRole`, `careerStartDate` |
| User retrieves own profile | `GET /api/Users/7/Profile` where caller is user ID 7 | `200 OK`; `role` and `userDto` are stripped; other sections subject to profile settings |
| Team member views a teammate's profile | `GET /api/Users/7/Profile` where caller is in the same team but not owner | `200 OK`; `userDto`, `role`, `cvLink`, `department`, `teamRole`, `careerStartDate` are stripped; section visibility follows profile settings `Team` viewer lists |
| Non-team user views another user's profile | `GET /api/Users/7/Profile` where caller has no team relationship to the target | `200 OK`; same field stripping as team member; section visibility follows profile settings `User` viewer lists |
| Profile exists but user does not | `GET /api/Users/999/Profile`, user ID 999 does not exist | `412 Precondition Failed` |
| User exists but has no profile | `GET /api/Users/7/Profile`, user exists but profile record is null | `404 Not Found` |
| Short profile exists | `GET /api/Users/7/Profile/Short`, profile record exists | `200 OK` with `ProfileShortDto` |
| Short profile does not exist | `GET /api/Users/999/Profile/Short`, no profile for user 999 | `404 Not Found` |
| Unauthenticated request | Any endpoint without a JWT token | `401 Unauthorized` |
| Non-HR/Admin calls POST | `POST /api/Profiles` with a standard User token | `403 Forbidden` |
| Get blood groups | `GET /api/BloodGroups` with any valid token | `200 OK` with all 8 blood group key-value pairs |
| Get skills | `GET /api/Profile/Skills` with any valid token | `200 OK` with all skill ID → name pairs from the database |
