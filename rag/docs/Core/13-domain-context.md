# Domain Context

## Roles and permissions
| Role | What they can do |
|---|---|
| `Admin` | Full access — settings, all user management, all reports |
| `HR` | Manage leave balances, run reports, manage employee records |
| `Manager` | Approve/reject applications for direct reports, view team data |
| `Employee` | Apply for leave/remote/extra hours, view own data |

Roles are stored as integers. Use `PolicyName` constants — never hardcode role values in controllers.

## Application workflows
All application types (Leave, ExtraWork, RemoteWork, NOC, OfficeDayChange) follow the same lifecycle:
**Pending → Approved / Rejected**

Status transitions are handled in the service layer. Approving a leave application triggers a leave balance deduction. Approving extra work hours may trigger a compensatory leave credit depending on settings.

## Leave
- Employees have leave balances per leave type (e.g., casual, sick, annual)
- Leave applications have `FromDate` and `ToDate`
- Approved leave deducts from the relevant balance
- Leave carry-forward runs at year-end via a background job
- Public holidays do not consume leave balance

## Attendance
- Attendance data originates in the **UNIS** legacy system
- `AttendanceSyncService` pulls from the `UNIS` SQL Server database and writes into this system
- Do not write attendance records directly — they are owned by the sync process
- Attendance entries have a status (present, absent, remote, leave, etc.)

## Extra Working Hours (EWA)
- Employees apply for recognition of hours worked beyond normal office time
- Can be configured to grant compensatory leave or monetary compensation
- Approval flow is the same as leave

## User entity
- `User` is soft-deleted (`IsDeleted` flag + global EF query filter)
- All other entities are hard-deleted
- `User` carries role, team membership, and employment metadata

## Settings
- System-wide behavior (leave accrual rules, office days, fund limits) is stored in a `Setting` entity
- Settings are read-only at runtime via a service — do not cache them in static fields

## UNIS integration
- A second SQL Server database (`UNIS`) is accessed via `Cefalo.AttendanceSource.DB`
- `Cefalo.AttendanceSource.*` projects are a read-only integration layer — do not add write operations to them
- Sync is scheduled via Hangfire

## Reports
- Report templates (Excel) live in `Api/Cefalo.AttendanceManagement.Api/Media/report-templates/`
- Export methods are on the base controller: `ExportToExcel`, `ExportToPdf`, `ExportToZip`
- EPPlus handles Excel, iText7 handles PDF, CsvHelper handles CSV
