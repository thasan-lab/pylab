# Public Holidays API

## Feature Overview

Manages the list of public holidays used by the system to exclude non-working days from attendance and leave calculations. Supports single-record CRUD operations and bulk creation from a CSV file upload.

**Base path:** `/api/PublicHolidays`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Any authenticated user (no role restriction enforced at the controller level).

---

## Data Model

### PublicHolidayDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key. Ignored on create. |
| `name` | `string` | Yes | Display name of the holiday (e.g. `"Eid ul-Fitr"`). |
| `description` | `string` | No | Optional longer description of the holiday. |
| `date` | `string (datetime)` | Yes | ISO 8601 date-time of the holiday (e.g. `"2025-04-02T00:00:00"`). |
| `dayName` | `string` | — | Computed. The day of the week derived from `date` (e.g. `"Wednesday"`). Read-only. |
| `ticks` | `integer (long)` | — | Computed. .NET `DateTime.Ticks` value of `date`. Read-only. |
| `isPast` | `boolean` | — | Computed. `true` if `date` is before today's date at the time of the response. Read-only. |

---

## Business Rules

| Rule | Details |
|---|---|
| `id` is ignored on create | The AutoMapper mapping ignores the `Id` field when mapping `PublicHolidayDto` to the `Holiday` domain entity, so any `id` value in a `POST` body is discarded. |
| Update requires the record to exist | `PUT` throws a `412 Precondition Failed` if no holiday exists with the given `id`. |
| Delete requires the record to exist | `DELETE` throws a `412 Precondition Failed` if no holiday exists with the given `id`. |
| URL and body ID must match on update | The `{id}` path parameter and the `id` field in the request body must be identical on `PUT` requests. |
| `GET` by ID returns `404` if not found | `GET /{id}` returns `404 Not Found` when no record matches; the service returns `null` and the controller converts it to a 404. |
| CSV must have `.csv` extension | Uploading a file with any extension other than `.csv` throws a `400 Bad Request`. |
| CSV must not be empty | An uploaded CSV file that contains only a header row (no data rows) throws a `400 Bad Request`. |
| CSV first row is treated as a header | The service skips the first line of every uploaded file unconditionally. |
| CSV column order is fixed | The CSV parser reads columns positionally: column 0 = `Date`, column 1 = `Name`, column 2 = `Description`. No header names are validated. |
| `dayName`, `ticks`, and `isPast` are computed | These fields are derived from `date` at serialization time and cannot be set by the caller. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/PublicHolidays/{id}` | Retrieve a single public holiday by ID. |
| `GET` | `/api/PublicHolidays` | Retrieve all public holidays for a given year. |
| `POST` | `/api/PublicHolidays` | Create a new public holiday. |
| `PUT` | `/api/PublicHolidays/{id}` | Update an existing public holiday. |
| `DELETE` | `/api/PublicHolidays/{id}` | Delete a public holiday. |
| `POST` | `/api/PublicHolidays/File` | Bulk-create public holidays from a CSV file upload. |

---

### GET /api/PublicHolidays/{id}

Retrieves a single public holiday by its primary key.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | Primary key of the public holiday to retrieve. |

#### Request

```http
GET /api/PublicHolidays/5
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "id": 5,                              // primary key of the record
  "name": "Eid ul-Fitr",               // display name of the holiday
  "description": "First day of Eid",   // optional description
  "date": "2025-04-02T00:00:00",       // ISO 8601 date-time of the holiday
  "dayName": "Wednesday",              // computed day of the week from date
  "ticks": 638794560000000000,         // computed .NET DateTime.Ticks value of date
  "isPast": true                        // computed; true if date is before today
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `404 Not Found` | No public holiday exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### GET /api/PublicHolidays

Retrieves all public holidays within the specified year.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `year` | `integer` | Yes | The calendar year to filter holidays by (e.g. `2025`). Returns all records from Jan 1 to Dec 31 of that year inclusive. |

#### Request

```http
GET /api/PublicHolidays?year=2025
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array. Empty array `[]` if no holidays exist for the given year.

```jsonc
[
  {
    "id": 5,                              // primary key of the record
    "name": "Eid ul-Fitr",               // display name of the holiday
    "description": "First day of Eid",   // optional description
    "date": "2025-04-02T00:00:00",       // ISO 8601 date-time of the holiday
    "dayName": "Wednesday",              // computed day of the week from date
    "ticks": 638794560000000000,         // computed .NET DateTime.Ticks value of date
    "isPast": true                        // computed; true if date is before today
  },
  {
    "id": 6,                                // primary key of the record
    "name": "Eid ul-Adha",                 // display name of the holiday
    "description": "Feast of Sacrifice",   // optional description
    "date": "2025-06-07T00:00:00",         // ISO 8601 date-time of the holiday
    "dayName": "Saturday",                 // computed day of the week from date
    "ticks": 638838144000000000,           // computed .NET DateTime.Ticks value of date
    "isPast": false                         // computed; false if date is today or in the future
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /api/PublicHolidays

Creates a new public holiday record.

#### Request

```http
POST /api/PublicHolidays
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "name": "Eid ul-Fitr",             // required; display name of the holiday
  "description": "First day of Eid", // optional; longer description
  "date": "2025-04-02T00:00:00"      // required; date-time of the holiday
}
```

#### Success Response — 201 Created

A `Location` header points to the newly created resource at `/api/PublicHolidays/{id}`.

```jsonc
{
  "id": 5,                              // auto-assigned primary key
  "name": "Eid ul-Fitr",               // display name of the holiday
  "description": "First day of Eid",   // optional description
  "date": "2025-04-02T00:00:00",       // date-time of the holiday
  "dayName": "Wednesday",              // computed day of the week from date
  "ticks": 638794560000000000,         // computed .NET DateTime.Ticks value of date
  "isPast": true                        // computed; true if date is before today
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | A required field is missing or fails model validation. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### PUT /api/PublicHolidays/{id}

Updates an existing public holiday.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the public holiday to update. Must match `id` in the request body. |

#### Request

```http
PUT /api/PublicHolidays/5
Authorization: Bearer <token>
Content-Type: application/json
```

```jsonc
{
  "id": 5,                                // must match the {id} path parameter
  "name": "Eid ul-Fitr (Day 1)",          // updated display name
  "description": "National public holiday", // updated description
  "date": "2025-04-02T00:00:00"           // updated date-time
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 5,                                  // primary key of the updated record
  "name": "Eid ul-Fitr (Day 1)",            // updated display name
  "description": "National public holiday", // updated description
  "date": "2025-04-02T00:00:00",            // updated date-time
  "dayName": "Wednesday",                   // computed day of the week from date
  "ticks": 638794560000000000,              // computed .NET DateTime.Ticks value of date
  "isPast": true                             // computed; true if date is before today
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `id` in the URL does not match `id` in the request body. |
| `400 Bad Request` | A required field is missing or fails model validation. |
| `412 Precondition Failed` | No public holiday exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### DELETE /api/PublicHolidays/{id}

Deletes a public holiday record permanently.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `id` | `integer` | ID of the public holiday to delete. |

#### Request

```http
DELETE /api/PublicHolidays/5
Authorization: Bearer <token>
```

#### Success Response — 204 No Content

Empty body on success.

#### Error Responses

| Status | Condition |
|---|---|
| `412 Precondition Failed` | No public holiday exists with the given `id`. |
| `401 Unauthorized` | No valid JWT token provided. |

---

### POST /api/PublicHolidays/File

Bulk-creates public holidays by parsing an uploaded CSV file. The first row of the file is always skipped as a header. Subsequent rows must have exactly three comma-separated columns: `Date`, `Name`, `Description` (in that positional order).

#### Request

```http
POST /api/PublicHolidays/File
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

The request body is `multipart/form-data`. The file must be sent under the field name `formFile`.

| Form Field | Type | Required | Description |
|---|---|---|---|
| `formFile` | `file` | Yes | The CSV file to upload. Must have a `.csv` extension. |
| `fileType` | `string` | No | Optional metadata field; not used by the service. |

**Expected CSV format:**

```
Date,Name,Description
2025-04-02,Eid ul-Fitr,First day of Eid
2025-06-07,Eid ul-Adha,Feast of Sacrifice
```

#### Success Response — 200 OK

Returns an array of all holidays created from the file.

```jsonc
[
  {
    "id": 5,                              // auto-assigned primary key for this record
    "name": "Eid ul-Fitr",               // name parsed from column 1 of the CSV row
    "description": "First day of Eid",   // description parsed from column 2 of the CSV row
    "date": "2025-04-02T00:00:00",       // date parsed from column 0 of the CSV row
    "dayName": "Wednesday",              // computed day of the week from date
    "ticks": 638794560000000000,         // computed .NET DateTime.Ticks value of date
    "isPast": true                        // computed; true if date is before today
  },
  {
    "id": 6,                                // auto-assigned primary key for this record
    "name": "Eid ul-Adha",                 // name parsed from column 1 of the CSV row
    "description": "Feast of Sacrifice",   // description parsed from column 2 of the CSV row
    "date": "2025-06-07T00:00:00",         // date parsed from column 0 of the CSV row
    "dayName": "Saturday",                 // computed day of the week from date
    "ticks": 638838144000000000,           // computed .NET DateTime.Ticks value of date
    "isPast": false                         // computed; false if date is today or in the future
  }
]
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | The uploaded file does not have a `.csv` extension. |
| `400 Bad Request` | The CSV file contains only a header row and no data rows. |
| `400 Bad Request` | The `formFile` field is missing (model validation). |
| `401 Unauthorized` | No valid JWT token provided. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                   // mirrors the HTTP status code
  "title": "Failed in uploading file.Only file with .csv extension is Allowed", // human-readable error message
  "instance": "/api/PublicHolidays/File",                          // request path where the error occurred
  "detail": "..."                                                  // stack trace; only present in development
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
| Get an existing holiday by ID | `GET /api/PublicHolidays/5`, record with ID 5 exists | `200 OK` with the record; `isPast` reflects today's date at response time |
| Get a holiday that does not exist | `GET /api/PublicHolidays/999`, no record with ID 999 | `404 Not Found` |
| Get holidays for a year with records | `GET /api/PublicHolidays?year=2025`, holidays exist in 2025 | `200 OK` with array of matching records |
| Get holidays for a year with no records | `GET /api/PublicHolidays?year=2099`, no holidays exist for 2099 | `200 OK` with empty array `[]` |
| Create a valid holiday | `POST` with `name`, `description`, and a valid `date` | `201 Created` with the new record; `Location` header set |
| Create a holiday without a name | `POST` with `name` omitted | `400 Bad Request` — model validation failure |
| Create a holiday without a date | `POST` with `date` omitted | `400 Bad Request` — model validation failure |
| Update an existing holiday | `PUT /api/PublicHolidays/5` with matching `"id": 5` in body | `200 OK` with the updated record |
| Update with mismatched IDs | `PUT /api/PublicHolidays/5` with `"id": 9` in body | `400 Bad Request` — ID mismatch |
| Update a holiday that does not exist | `PUT /api/PublicHolidays/999` with `"id": 999` in body, no such record | `412 Precondition Failed` |
| Delete an existing holiday | `DELETE /api/PublicHolidays/5`, record with ID 5 exists | `204 No Content` |
| Delete a holiday that does not exist | `DELETE /api/PublicHolidays/999`, no record with ID 999 | `412 Precondition Failed` |
| Upload a valid CSV with data rows | `POST /api/PublicHolidays/File` with a `.csv` file containing one header row and two data rows | `200 OK` with array of two created records |
| Upload a CSV with only a header row | `POST /api/PublicHolidays/File` with a `.csv` file containing only the header line | `400 Bad Request` — file is empty |
| Upload a file with wrong extension | `POST /api/PublicHolidays/File` with a `.xlsx` or `.txt` file | `400 Bad Request` — only `.csv` extension is allowed |
| Upload without providing a file | `POST /api/PublicHolidays/File` with `formFile` field absent | `400 Bad Request` — file is required |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
