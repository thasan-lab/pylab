# Fund Status API

## Feature Overview

Provides a read-only reference list of all fund application status types recognised by the system. Clients use this list to populate status dropdowns and to map integer status codes to human-readable labels when displaying skill-development or team-engagement fund applications.

**Base path:** `/api/fundstatus`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** HR | Admin

---

## Data Model

### FundApplicationStatusTypeDto

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | `integer` | — | Numeric value of the `FundApplicationStatusType` enum member (e.g. `1` for Requested). |
| `name` | `string` | — | Human-readable display label taken from the `[Display(Name = "...")]` attribute on the enum member. |

---

## Business Rules

| Rule | Details |
|---|---|
| Derived from enum, not from the database | The status list is built at runtime by reflecting over the `FundApplicationStatusType` enum. No database query is issued. |
| Display name takes precedence | The `name` field is the value of the `[Display(Name)]` attribute. If no attribute is present, the enum member name is used verbatim. |
| Fixed set of statuses | The available statuses are defined in code. Adding or removing a status requires a code change and redeployment. |
| Order follows enum declaration | Items are returned in the order the enum members are declared, which matches their ascending integer values. |
| No `null` result possible | `GetFundApplicationStatusTypes()` always returns a list. The controller treats a `null` return as a `400 Bad Request`, but the service never returns `null`. |
| HR or Admin access only | Although the controller-level policy is `StandardUser`, the `GET /api/fundstatus/types` endpoint applies the stricter `IsHrOrAdmin` policy and is not accessible to regular users. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/fundstatus/types` | Retrieve all fund application status types as a flat reference list. |

---

### GET /api/fundstatus/types

Returns the complete list of fund application status types derived from the `FundApplicationStatusType` enum.

#### Request

```http
GET /api/fundstatus/types
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns an array of status type objects. The array always contains at least one item.

```jsonc
[
  {
    "id": 1,           // numeric enum value for "Requested"
    "name": "Requested" // display label from [Display(Name)] attribute
  },
  {
    "id": 2,           // numeric enum value for "Canceled"
    "name": "Canceled" // display label
  },
  {
    "id": 5,           // numeric enum value for "Approved"
    "name": "Approved" // display label
  },
  {
    "id": 9,           // numeric enum value for "Rejected"
    "name": "Rejected" // display label
  },
  {
    "id": 11,                  // numeric enum value for "ClaimRequested"
    "name": "Claim Requested"  // display label (note the space — from [Display] attribute)
  },
  {
    "id": 12,                           // numeric enum value for "CanceledRequestedAfterApproved"
    "name": "Cancel Requested"          // display label
  },
  {
    "id": 13,                                            // numeric enum value for "CanceledApprovedAfterInitialApproved"
    "name": "Canceled Approved After Initial Approved"  // display label
  },
  {
    "id": 15,                  // numeric enum value for "ClaimApproved"
    "name": "Claim Approved"   // display label
  },
  {
    "id": 19,                  // numeric enum value for "ClaimRejected"
    "name": "Claim Rejected"   // display label
  },
  {
    "id": 21,                         // numeric enum value for "DisbursementRequested"
    "name": "Disbursement Requested"  // display label
  },
  {
    "id": 25,            // numeric enum value for "Disbursed"
    "name": "Disbursed"  // display label
  }
]
```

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
  "status": 403,                          // mirrors the HTTP status code
  "title": "Access denied",              // human-readable error message
  "instance": "/api/fundstatus/types",   // request path where the error occurred
  "detail": "..."                         // stack trace; only present in development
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
| Authenticated HR user requests status types | `GET /api/fundstatus/types` with valid HR JWT | `200 OK` — array of 11 status type objects |
| Authenticated Admin user requests status types | `GET /api/fundstatus/types` with valid Admin JWT | `200 OK` — array of 11 status type objects |
| Standard (non-HR/Admin) user requests status types | `GET /api/fundstatus/types` with valid JWT for a regular employee | `403 Forbidden` |
| Request without JWT token | `GET /api/fundstatus/types` with no `Authorization` header | `401 Unauthorized` |
| Request with expired JWT token | `GET /api/fundstatus/types` with an expired bearer token | `401 Unauthorized` |
| Verify enum order in response | Inspect returned array | Items appear in ascending `id` order: 1, 2, 5, 9, 11, 12, 13, 15, 19, 21, 25 |
| Verify display names match enum attributes | Inspect `name` fields in response | `"Claim Requested"` not `"ClaimRequested"`, `"Cancel Requested"` not `"CanceledRequestedAfterApproved"`, etc. |
| Response is never empty | Call endpoint with valid HR/Admin token at any time | Array always contains all 11 status entries — the list is code-defined, not data-driven |
