# Performance Guidelines

Performance rules are defined in the authoritative source files below. This is a quick navigation index — read the linked file when you need the full rule and rationale.

| Concern | Rule summary | Authoritative source |
|---|---|---|
| Read queries | `AsNoTracking()` on all reads; no lazy loading | `../Standards/ef-core.md` |
| Query composition | Expose `IQueryable<T>` from repos; project before materialise | `../Standards/ef-core.md`, `../Standards/repository-pattern.md` |
| Pagination | Always use `PagedList<T>` — never return unbounded lists | `../Standards/api-design.md` |
| Async I/O | All I/O is `async Task`; no `.Result` / `.Wait()` | `../Standards/csharp.md` |
| Transactions | Keep short; no external I/O inside an open transaction | `../Standards/unit-of-work.md` |
| Background work | Long-running / fan-out work via Hangfire or Kafka — not inline on the request | `../Claude/13-domain-context.md` |
| Logging | Async Serilog sinks; structured templates; no full DTOs at `Information` | `../Standards/csharp.md` |
| Reports / exports | Large exports → enqueue a Hangfire job; reuse templates under `Media/report-templates/` | `../Standards/api-design.md` |
| UNIS integration | Query the local mirror — do not query UNIS directly from request-path code | `../Claude/13-domain-context.md` |
