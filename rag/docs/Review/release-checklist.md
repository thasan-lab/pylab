# Release Checklist

Run this when promoting `Dev` → `master` (production) or cutting a hotfix from `master`. The goal is no surprises in prod: schema changes, secrets, config flags, and background jobs are all verified before the merge.

For the everyday PR review see `code-review-checklist.md`. For DB / migration mechanics see `../Setup/migration-guide.md`.

---

## Branch model

- `Dev` is the integration branch — every feature/fix/hotfix PR lands here first.
- `master` is the production branch. **It is updated only via release/hotfix merges from `Dev`** (`../Claude/03-development-workflow.md`, `../Claude/08-pr-rules.md`).
- Direct pushes to `master` and `Dev` are forbidden (`../Claude/09-forbidden-actions.md` § Git).
- Force-push to any shared branch is forbidden.

---

## 1. Pre-release sanity (on `Dev`)

- [ ] All open PRs intended for this release are merged.
- [ ] Latest `Dev` builds clean: `dotnet build` — no errors, no new warnings.
- [ ] CI is green on the latest `Dev` commit.
- [ ] No commented-out code, debug `Console.WriteLine`, or stray `TODO` left in the diff since the last release tag.
- [ ] `master` is up to date relative to the deploy target (no in-flight hotfix branches that haven't been merged back).

---

## 2. Schema and migrations

- [ ] Diff `Dev`...`master` for `Cefalo.AttendanceManagement.DB/Migrations/`. List the new migrations.
- [ ] Each new migration has a `{PascalCaseDescription}` name (no `Migration1`, no `Fix`).
- [ ] Each new migration has a correct, reviewed `Down()`.
- [ ] No existing migration file was modified (forbidden — `../Claude/09-forbidden-actions.md`).
- [ ] No raw `Sql("...")` for schema changes; migration builder APIs only.
- [ ] Long-running migrations (data backfill, indexing a large table) are flagged to ops with an estimated duration and a fallback plan.
- [ ] Any new non-null column has a sensible default for existing rows.
- [ ] Foreign-key delete behaviour is `Restrict` unless documented (`../Standards/ef-core.md` § Cascade defaults).
- [ ] Production sets `MigrateDatabaseOnStartup: false` — confirm the deploy pipeline applies migrations as a discrete step (not at API startup).

If a migration is destructive (drops a column or table), have a backup or restore plan ready.

### Generate a migration script for the DBA / ops record

```bash
dotnet ef migrations script <LastProdMigration> <LatestDevMigration> \
  --project Cefalo.AttendanceManagement.DB \
  --startup-project Api/Cefalo.AttendanceManagement.Api \
  --idempotent \
  --output ./release-migration.sql
```

Attach to the release ticket. See `../Setup/migration-guide.md` § Generating a SQL script.

---

## 3. Configuration & secrets

- [ ] `appsettings.prod.json` reviewed — no real secrets committed (forbidden — `../Claude/09-forbidden-actions.md` § Security).
- [ ] All sensitive values (DB connection string, JWT secret, Kafka credentials, API key) are set as **environment variables** on the production host, not in committed files.
- [ ] `KnownProxy` (in `appsettings.json`) is set correctly for the prod reverse proxy. Watch the commented placeholders — they cause silent CORS or IP-allowlist bugs.
- [ ] `ClientConfiguration:Hosts` includes the prod frontend origin and excludes dev/test origins.
- [ ] `EnableSwagger` is `false` in prod.
- [ ] `AttendanceManagement:EmailConfiguration:SendEmail` is `true` in prod (and `false` is fine in dev/test).
- [ ] `AttendanceManagement:MigrateDatabaseOnStartup` is `false` in prod.
- [ ] CORS allowed origins in `ClientConfiguration:Hosts` reviewed.

---

## 4. Auth & security

- [ ] No new endpoints lost their `[Authorize(...)]` since the last release (audit `git log` for any `[AllowAnonymous]` additions).
- [ ] `[ApiKeyAuthFilter]`-protected endpoints still behave correctly with the prod `X-Api-Key` env var.
- [ ] JWT secret rotation, if any, is coordinated with all clients in the same window.
- [ ] No new `IgnoreQueryFilters()` against the `User` global filter without a documented reason.
- [ ] Audit logging path (`AuditLog` rows for `IAuditable` entities) still works — `SaveChangesAsync` override and the static `CurrentLoggedInUser.UserId` middleware are intact.

Source: `../Standards/authorization.md`, `../Claude/09-forbidden-actions.md`.

---

## 5. Background jobs (Hangfire)

- [ ] New scheduled / recurring Hangfire jobs are registered in `AttendanceSyncService` (or the API host as appropriate) and have a sensible CRON / interval.
- [ ] `/hangfire` dashboard is available in non-prod, gated correctly in prod.
- [ ] Long-running migrations are not registered as a startup-blocking job — they are part of the deploy pipeline.
- [ ] If retry intervals or queues changed, ops know.

---

## 6. Performance / capacity

- [ ] No new endpoint returns an unbounded `List<T>`.
- [ ] No new `SaveChangesAsync` inside a loop.
- [ ] No new `Include` chain that cartesian-explodes (`../Standards/ef-core.md` § AsSplitQuery).
- [ ] Long-running exports (year-end leave, full-org reports) enqueue a Hangfire job rather than block the HTTP request (`../Claude/10-performance-guidelines.md`).
- [ ] No new external I/O (Kafka publish, HTTP, file write) inside an open DB transaction (`../Standards/unit-of-work.md`).

---

## 7. Logging & observability

- [ ] Serilog file sink path (`/var/www/cefalo-all-apps/logs/...`) is writable on the prod host.
- [ ] Log retention is intentional (`retainedFileCountLimit: 7` by default; bump if needed).
- [ ] Loki sink is reachable from prod (overridden via env / config).
- [ ] No new `Console.WriteLine` in request-path code.
- [ ] No PII or full DTOs logged at `Information`.

---

## 8. Cut the release

1. Open a PR `Dev` → `master`. Title: `release: <date or version>`.
2. Description must include:
   - Summary of merged tickets (CFAA-XXXX list).
   - List of new migrations.
   - Any config / env-var changes ops must apply before deploy.
   - Rollback plan (which previous tag, which DB state).
3. Get sign-off per the team's release-approver list. Do not self-approve.
4. Merge with a regular merge commit (no squash). The merge commit becomes the release marker.
5. Tag the merge commit:
   ```bash
   git tag -a vYYYY.MM.DD -m "Release YYYY-MM-DD"
   git push origin vYYYY.MM.DD
   ```
6. Trigger the deploy pipeline.

---

## 9. Deploy verification (post-cutover)

- [ ] API process started cleanly (no startup exception in logs).
- [ ] Migration step in the deploy pipeline reported success.
- [ ] `/swagger` is **not** reachable in prod (intentional).
- [ ] `/hangfire` dashboard is **not** reachable in prod (intentional unless explicitly enabled for this environment).
- [ ] Auth flow works: a known dev/test user can log in, get a JWT, and call a `[Authorize(PolicyName.StandardUser)]` endpoint.
- [ ] One representative endpoint per major area returns 200 (leave, attendance, profile, reports).
- [ ] Hangfire dashboard (in non-prod) shows the recurring jobs registered, none in `Failed` state.
- [ ] Email is delivered (if `SendEmail: true`) — send a test event and confirm receipt.
- [ ] Loki / log storage is receiving fresh log lines from the prod host.

---

## 10. Rollback (if needed)

- Revert the deploy to the previous tag.
- If migrations were applied:
  - Schema rollbacks via `dotnet ef database update <PreviousMigration>` are **not** safe on a running prod DB. Prefer rolling forward with a compensating migration unless data loss is acceptable and explicit.
  - If the rollback is unavoidable and the new migration is purely additive, you can drop the added objects manually with a documented script. Have ops in the loop.
- Communicate the rollback in the release ticket and on the team channel.

---

## Hotfix flow (deviation from the normal release)

For a critical prod-only fix:

1. Branch `hotfix/CFAA-XXXX-...` from `master` (not `Dev`).
2. Make the smallest possible change. Add a migration only if absolutely required.
3. Open PR `hotfix/...` → `master`. Get expedited approval per team policy.
4. After merge, tag and deploy.
5. **Merge `master` back into `Dev`** so the hotfix is reflected in the integration branch.

---

## See also

- `code-review-checklist.md` — base review (also applies to release PRs)
- `ai-generated-pr-checklist.md` — for AI-assisted release content
- `../Claude/08-pr-rules.md` — PR shape rules
- `../Setup/migration-guide.md` — schema-change mechanics
- `../Claude/09-forbidden-actions.md` — hard stops applicable at release time
