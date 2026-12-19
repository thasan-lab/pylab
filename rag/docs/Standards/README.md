# Topic Standards

Layer- and topic-specific rules for the `attendance-app-backend` solution. Pull in the relevant file when the task touches that surface — these are the deeper companions to `../Claude/05-coding-standards.md` and the architecture docs in `../Architecture/`.

| File | Use when… |
|---|---|
| [`csharp.md`](csharp.md) | Naming, async, nullability, DI, logging — language-level rules that apply everywhere |
| [`ef-core.md`](ef-core.md) | Writing or reviewing EF queries, `Include`/`AsNoTracking`/`AsSplitQuery`, query filters, configurations, migrations. **Authoritative on lazy-vs-eager loading.** |
| [`automapper.md`](automapper.md) | Adding or changing a mapping in `MappingProfile`, deciding between `Mapper.Map` and `ProjectTo` |
| [`repository-pattern.md`](repository-pattern.md) | Adding a new repository, exposing `IQueryable<T>`, deciding what does/does not belong in the repository |
| [`unit-of-work.md`](unit-of-work.md) | Multi-entity writes, transactions, bulk imports — and why there is no `IUnitOfWork` class |
| [`api-design.md`](api-design.md) | Adding a controller or endpoint, routing, status codes, pagination, file downloads |
| [`validation.md`](validation.md) | DTO data annotations, custom attributes, where input vs. business validation runs |
| [`error-handling.md`](error-handling.md) | Picking the right typed exception; how the global middleware maps them to HTTP |
| [`authorization.md`](authorization.md) | JWT claims, `[Authorize(PolicyName.X)]` policies, the `[ApiKeyAuthFilter]`, reading caller identity |
| [`testing.md`](testing.md) | Writing a service unit test, repository test, or integration test |

All files in this folder follow the same structure: a one-line summary at the top, the rules, then forbidden patterns and a "see also" footer.
