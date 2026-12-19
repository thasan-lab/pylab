# Testing Rules

> Full rules (frameworks, mocking, integration patterns, AAA structure, coverage guidance): `../Standards/testing.md`.
>
> How to run tests: `../Setup/test-run-guide.md`.

## Current state
No test projects exist in this repository yet. When introduced, the three projects are:
- `Cefalo.AttendanceManagement.Services.Tests` — unit tests for the service layer
- `Cefalo.AttendanceManagement.Repositories.Tests` — tests for complex repository query logic
- `Cefalo.AttendanceManagement.Api.IntegrationTests` — end-to-end API tests via `WebApplicationFactory`

All testing rules live in `../Standards/testing.md`.
