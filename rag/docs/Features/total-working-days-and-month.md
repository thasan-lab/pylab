# Total Working Days and Month API

## Feature Overview

Provides utility calculations related to working days. Callers can count the working days in a date range (excluding weekends and public holidays), count valid work-from-home days within a range for a specific user's office schedule, and compute the calendar date that falls after a given number of working days from a starting date.

**Base path:** `/api/TotalWorkingDaysAndMonth`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR | Team | User | EM

---

## Data Model

There are no persisted domain entities exposed by this feature. All inputs are derived from route parameters or query parameters. The service relies on the `PublicHoliday` repository internally to filter holiday dates.

### Route parameter: DateRange

| Field | Type | Required | Description |
|---|---|---|---|
| `FromDate` | `string (date)` | Yes | Inclusive start date of the range. Provided as a path segment (e.g. `2024-06-01`). |
| `ToDate` | `string (date)` | Yes | Inclusive end date of the range. Provided as a path segment (e.g. `2024-06-30`). |

---

## Business Rules

| Rule | Details |
|---|---|
| `FromDate` must not exceed `ToDate` | If `FromDate` is later than `ToDate`, the service throws a `400 Bad Request` with the message `"Provided dates are not a valid range"`. Applies to both `DaysCount` and `WorkFromHomeApplicationDaysCount`. |
| Weekends are never working days | Saturday and Sunday are always excluded from all working-day counts. |
| Public holidays are excluded | The service loads public holidays for the relevant year from the database and excludes any date that appears in that set. |
| `DaysCount` uses the year of `DateTime.Now` | Public holidays are looked up using the current server year, regardless of the `FromDate`/`ToDate` year. |
| `includeHalfDay` deducts 0.5 from the result | When `includeHalfDay=true` and the count is greater than zero, the result is reduced by `0.5` before being returned. |
| Both `FromDate` and `ToDate` are inclusive | The count always includes the first day of the range in addition to all subsequent days. |
| Work-from-home count respects user office days | `WorkFromHomeApplicationDaysCount` only counts days that are both general working days and present in the user's team office-day schedule (`OfficeWeekDays`). |
| `GetDateAfterSpecificWorkingDays` counts `fromDate` if it is a working day | If the start date itself is a working day it counts as day 1; the algorithm then advances forward until the target count is reached. |
| `GetDateAfterSpecificWorkingDays` uses the year of `DateTime.Now` | Public holidays are loaded for the current server year. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/TotalWorkingDaysAndMonth/{FromDate}/{ToDate}` | Count working days in a date range, optionally deducting a half-day. |
| `GET` | `/api/TotalWorkingDaysAndMonth/WorkFromHome/{FromDate}/{ToDate}/{userId}` | Count valid work-from-home days for a user in a date range. |
| `GET` | `/api/TotalWorkingDaysAndMonth/{FromDate}` | Return the date that falls after a given number of working days from a start date. |

---

### GET /api/TotalWorkingDaysAndMonth/{FromDate}/{ToDate}

Returns the number of working days between two dates (inclusive). Weekends and public holidays are excluded. Passing `includeHalfDay=true` subtracts `0.5` from the result to account for a half-day leave application.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `FromDate` | `string (date)` | Inclusive start date (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end date (`YYYY-MM-DD`). |

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `includeHalfDay` | `boolean` | No | `false` | When `true`, deducts `0.5` from the final count (used for half-day leave calculations). Only applied when the count is greater than zero. |

#### Request

```http
GET /api/TotalWorkingDaysAndMonth/2024-06-01/2024-06-30?includeHalfDay=false
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
20.5  // number of working days in the range; decimal when includeHalfDay=true
```

Returns a `double`. When `includeHalfDay=false` the value is always a whole number expressed as a `double` (e.g. `21`). When `includeHalfDay=true` and at least one working day exists, the value ends in `.5` (e.g. `20.5`).

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `FromDate` is later than `ToDate`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not hold a recognised role. |

---

### GET /api/TotalWorkingDaysAndMonth/WorkFromHome/{FromDate}/{ToDate}/{userId}

Returns the number of days in the range that qualify as valid work-from-home days for the given user. A day qualifies only when it is a general working day (not a weekend or public holiday) **and** it falls on one of the days the user's team is required to be in the office (`OfficeWeekDays`).

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `FromDate` | `string (date)` | Inclusive start date (`YYYY-MM-DD`). |
| `ToDate` | `string (date)` | Inclusive end date (`YYYY-MM-DD`). |
| `userId` | `integer` | ID of the user whose office-day schedule should be used. |

#### Request

```http
GET /api/TotalWorkingDaysAndMonth/WorkFromHome/2024-06-01/2024-06-30/7
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
15  // count of days that are both working days and valid office days for this user
```

Returns an `integer`.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `FromDate` is later than `ToDate`. |
| `404 Not Found` | No user exists with the given `userId`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not hold a recognised role. |

---

### GET /api/TotalWorkingDaysAndMonth/{FromDate}

Returns the calendar date that is reached after advancing exactly `totalWorkingDays` working days forward from `fromDate`. If `fromDate` is itself a working day it is counted as day 1.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `FromDate` | `string (date)` | The starting date (`YYYY-MM-DD`). |

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `totalWorkingDays` | `integer` | Yes | — | The target number of working days to advance. |

#### Request

```http
GET /api/TotalWorkingDaysAndMonth/2024-06-01?totalWorkingDays=5
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
"2024-06-07T00:00:00"  // the date reached after advancing the requested number of working days
```

Returns a `DateTime` serialized as an ISO 8601 string.

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not hold a recognised role. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                    // mirrors the HTTP status code
  "title": "Provided dates are not a valid range",  // human-readable error message
  "instance": "/api/TotalWorkingDaysAndMonth/2024-06-30/2024-06-01", // request path where the error occurred
  "detail": "..."                                   // stack trace; only present in development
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
| Count working days in a standard month | `GET /{2024-06-03}/{2024-06-28}`, no weekends, two holidays in range | `200 OK` — integer reflecting days minus weekends and holidays |
| Full weekend range | `GET /{2024-06-08}/{2024-06-09}` (Sat–Sun) | `200 OK` — returns `0` |
| Single working day | `GET /{2024-06-03}/{2024-06-03}` (a Monday, not a holiday) | `200 OK` — returns `1` |
| Single holiday | `GET /{2024-06-21}/{2024-06-21}` where 2024-06-21 is a public holiday | `200 OK` — returns `0` |
| `includeHalfDay=true` with working days | `GET /{2024-06-03}/{2024-06-07}?includeHalfDay=true` (5 working days) | `200 OK` — returns `4.5` |
| `includeHalfDay=true` with zero working days | `GET /{2024-06-08}/{2024-06-09}?includeHalfDay=true` (weekend only) | `200 OK` — returns `0` (deduction not applied when count is 0) |
| `FromDate` after `ToDate` for day count | `GET /{2024-06-30}/{2024-06-01}` | `400 Bad Request` — invalid date range |
| `FromDate` after `ToDate` for WFH count | `GET /WorkFromHome/{2024-06-30}/{2024-06-01}/{7}` | `400 Bad Request` — invalid date range |
| WFH count for valid user with office days | `GET /WorkFromHome/{2024-06-03}/{2024-06-07}/{7}`, user has Mon–Fri as office days, no holidays | `200 OK` — returns `5` |
| WFH count for user with partial office days | `GET /WorkFromHome/{2024-06-03}/{2024-06-07}/{7}`, user's team only requires Mon/Wed/Fri | `200 OK` — returns `3` (only Mon, Wed, Fri count) |
| WFH count for a non-existent user | `GET /WorkFromHome/{2024-06-03}/{2024-06-07}/{9999}` | `404 Not Found` — user does not exist |
| Date after 5 working days, start is a working day | `GET /{2024-06-03}?totalWorkingDays=5` (Mon) | `200 OK` — returns `2024-06-07T00:00:00` (Mon counts as day 1, result is Fri) |
| Date after 5 working days, start is a weekend | `GET /{2024-06-08}?totalWorkingDays=5` (Sat) | `200 OK` — start is not counted; returns the date 5 working days forward from Sat |
| Date after 1 working day from a holiday | `GET /{2024-06-21}?totalWorkingDays=1` where that date is a holiday | `200 OK` — returns the next working day after the holiday |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Any request with a valid token but an unrecognised role | `403 Forbidden` |
