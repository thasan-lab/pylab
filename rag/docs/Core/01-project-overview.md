# Project Overview

## What this system is
The **HR Portal Backend** is the API layer for Cefalo's internal HR management platform. It handles employee attendance, leave management, and related HR workflows for all Cefalo staff.

## Who uses it
- **Employees** — apply for leave, remote work, extra hours; view their own attendance and balances
- **Managers** — approve/reject applications for their team members
- **HR** — manage leave balances, generate reports, manage employee records
- **Admins** — full access including settings, user management, and data imports

## Core capabilities
- Leave application lifecycle (apply → approve/reject → balance deduction)
- Extra working hours applications and approval
- Remote work and NOC (No Objection Certificate) applications
- Office day change applications
- Attendance tracking synchronized from the legacy UNIS system
- Leave balance management and carry-forward
- Employee profiles, skills, certifications, training records
- Team structure and team history
- Skill Development Fund and Team Engagement Fund applications
- Report generation (Excel, PDF, CSV) for leave, attendance, and team data
- Public holiday management

## Key external dependencies
- **UNIS** — legacy HR system at Cefalo; attendance data is synced from it into this system via `AttendanceSyncService`
- **Kafka** — domain events (user created, leave applied, leave approved) trigger email notifications via `EmailService`
- **Google OAuth** — alternative login path for employees
- **SMTP** — email delivery (disabled in dev by default)

## Environments

Both the frontend and backend are served from the same domain via a reverse proxy.

| | Dev | Prod |
|---|---|---|
| App (frontend + backend) | https://test-hrportal.cefalolab.com | https://hrportal.cefalolab.com |
| Swagger UI | https://test-hrportal.cefalolab.com/swagger/index.html | disabled in prod (`EnableSwagger: false`) |

## Technology stack
- ASP.NET Core Web API (.NET)
- Entity Framework Core + SQL Server
- MassTransit over Kafka for messaging
- Hangfire for background jobs
- Serilog → Grafana Loki for logging
- EPPlus / iText7 / CsvHelper for report generation
