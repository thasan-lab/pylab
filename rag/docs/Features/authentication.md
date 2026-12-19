# Authentication API

## Feature Overview

Handles user authentication for the system. Two login methods are supported: an internal (email + password) login intended for system accounts, and a Google OAuth login for regular users. A successful login returns a signed JWT bearer token that must be included in all subsequent API requests.

**Base path:** `/api/Authentication`  
**Access control:** Both endpoints are public — no JWT token is required to call them. All other endpoints in the system require the token returned by these endpoints.

---

## Data Model

### InternalLoginDto

| Field | Type | Required | Description |
|---|---|---|---|
| `email` | `string` | Yes | Email address of the internal login account, matched case-insensitively against the configured `InternalLoginEmail` in global settings. |
| `password` | `string` | Yes | Password of the internal login account, matched case-insensitively against the configured `InternalLoginPassword` in global settings. |

### GoogleLoginDto

| Field | Type | Required | Description |
|---|---|---|---|
| `googleTokenID` | `string` | Yes | The Google ID token obtained from the Google Sign-In flow. The server validates this token directly with Google. |

### AuthenticationUserResponseDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Auto-assigned primary key of the authenticated user. |
| `name` | `string` | — | Full name of the authenticated user. |
| `email` | `string` | — | Email address of the authenticated user. |
| `role` | `integer` | — | Numeric role assigned to the user. See Role values below. |
| `token` | `string` | — | Signed JWT bearer token. Valid for 30 days. Include as `Authorization: Bearer <token>` on all subsequent requests. |
| `hasAdminPermission` | `boolean` | — | Derived. `true` if the user's role is `Admin` (1). |
| `hasHrPermission` | `boolean` | — | Derived. `true` if the user's role is `HR` (2). |
| `hasTeamManagerPermission` | `boolean` | — | Derived. `true` if the user's role is `Team` (4). |

#### Role Values

| Value | Name |
|---|---|
| `1` | Admin |
| `2` | HR |
| `3` | User |
| `4` | Team |
| `5` | Guest |
| `6` | EM |

---

## Business Rules

| Rule | Details |
|---|---|
| Internal login credentials come from global settings | The valid email and password are read from the system's `GlobalSettings` record at login time, not from the user table. If global settings are missing, authentication fails. |
| Credential comparison is case-insensitive | Both the email and password in `InternalLoginDto` are compared case-insensitively against the stored global settings values. |
| The user must exist in the system and be active | After credentials are validated (internal or Google), the service looks up a user by email where `IsActive = true`. If no matching active user is found, `401 Unauthorized` is returned even if the credentials themselves were valid. |
| Google token is validated with Google | The `googleTokenID` is passed directly to `GoogleJsonWebSignature.ValidateAsync`. If Google rejects the token (expired, invalid, tampered), authentication fails. |
| The Google account's email must be verified | Even if the Google token is valid, authentication fails if `EmailVerified` is `false` on the Google payload. |
| JWT token is valid for 30 days | The issued token includes a 30-day expiry (`DateTime.UtcNow.AddDays(30)`). After expiry the user must log in again. |
| JWT token encodes identity and role claims | The token payload contains: `nameidentifier` (user ID), `role` (numeric), `email`, `name`, `displayName`, `hasAdminPermission`, `hasHrPermission`, `hasTeamManagerPermission`. |
| Null response means 401 | Both service methods return `null` on any failure (bad credentials, inactive user, invalid Google token). The controller converts `null` to `401 Unauthorized`. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/Authentication/Internal` | Authenticate using an internal email and password. |
| `POST` | `/api/Authentication/Google` | Authenticate using a Google ID token. |

---

### POST /api/Authentication/Internal

Authenticates using the system's configured internal login credentials. Returns a JWT token on success.

#### Request

```http
POST /api/Authentication/Internal
Content-Type: application/json
```

```jsonc
{
  "email": "admin@example.com",    // email of the internal login account (case-insensitive match)
  "password": "s3cr3tPassword"     // password of the internal login account (case-insensitive match)
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 1,                                // primary key of the authenticated user
  "name": "System Admin",                 // full name of the user
  "email": "admin@example.com",           // email address of the user
  "role": 1,                              // numeric role value (1 = Admin, 2 = HR, 3 = User, 4 = Team, 5 = Guest, 6 = EM)
  "token": "eyJhbGciOiJIUzI1NiIs...",    // signed JWT bearer token; valid for 30 days
  "hasAdminPermission": true,             // true if role is Admin (1)
  "hasHrPermission": false,               // true if role is HR (2)
  "hasTeamManagerPermission": false       // true if role is Team (4)
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `email` or `password` field is missing from the request body. |
| `401 Unauthorized` | Credentials do not match global settings, global settings are missing, or the matched email has no active user in the system. |

---

### POST /api/Authentication/Google

Authenticates using a Google ID token obtained from the Google Sign-In flow. The server validates the token with Google and issues a JWT on success.

#### Request

```http
POST /api/Authentication/Google
Content-Type: application/json
```

```jsonc
{
  "googleTokenID": "eyJhbGciOiJSUzI1NiIs..."  // Google ID token from the client-side Google Sign-In flow
}
```

#### Success Response — 200 OK

```jsonc
{
  "id": 42,                               // primary key of the authenticated user
  "name": "Jane Doe",                     // full name of the user
  "email": "jane.doe@example.com",        // email address extracted from the Google token
  "role": 3,                              // numeric role value (1 = Admin, 2 = HR, 3 = User, 4 = Team, 5 = Guest, 6 = EM)
  "token": "eyJhbGciOiJIUzI1NiIs...",    // signed JWT bearer token; valid for 30 days
  "hasAdminPermission": false,            // true if role is Admin (1)
  "hasHrPermission": false,               // true if role is HR (2)
  "hasTeamManagerPermission": false       // true if role is Team (4)
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `googleTokenID` field is missing from the request body. |
| `401 Unauthorized` | Google token is invalid or expired, the Google account's email is not verified, or the email has no active user in the system. |

---

## Error Response Shape

All error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 401,                        // mirrors the HTTP status code
  "title": "An error occurred",         // human-readable error message
  "instance": "/api/Authentication/Internal",  // request path where the error occurred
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
| Internal login with correct credentials and active user | `POST /Internal` with email and password matching global settings; user exists and is active | `200 OK` with JWT token and user details |
| Internal login with wrong password | `POST /Internal` with correct email but wrong password | `401 Unauthorized` |
| Internal login with wrong email | `POST /Internal` with email that does not match global settings | `401 Unauthorized` |
| Internal login with missing email field | `POST /Internal` body with no `email` key | `400 Bad Request` |
| Internal login with missing password field | `POST /Internal` body with no `password` key | `400 Bad Request` |
| Internal login with valid credentials but inactive user | `POST /Internal` with correct credentials; matched user has `IsActive = false` | `401 Unauthorized` |
| Internal login with valid credentials but user not in system | `POST /Internal` with correct credentials; no user record exists for that email | `401 Unauthorized` |
| Internal login when global settings are absent | `POST /Internal`; no global settings record exists in the database | `401 Unauthorized` |
| Internal login credentials are case-insensitive | `POST /Internal` with email and password in different casing than stored | `200 OK` — comparison is case-insensitive |
| Google login with valid token and active user | `POST /Google` with a valid Google ID token; email is verified; active user exists | `200 OK` with JWT token and user details |
| Google login with expired token | `POST /Google` with a token that has expired | `401 Unauthorized` |
| Google login with tampered token | `POST /Google` with an invalid or malformed token string | `401 Unauthorized` |
| Google login with unverified email | `POST /Google` with valid token but `emailVerified = false` on the Google payload | `401 Unauthorized` |
| Google login with valid token but user not in system | `POST /Google` with valid token; email not registered in the system | `401 Unauthorized` |
| Google login with valid token but inactive user | `POST /Google` with valid token; user record exists but `IsActive = false` | `401 Unauthorized` |
| Google login with missing googleTokenID field | `POST /Google` body with no `googleTokenID` key | `400 Bad Request` |
| Successful login returns 30-day token | Any successful login | `token` in response is a JWT with expiry 30 days from request time |
| Response includes derived permission flags | Successful login for an Admin user | `hasAdminPermission: true`, `hasHrPermission: false`, `hasTeamManagerPermission: false` |
