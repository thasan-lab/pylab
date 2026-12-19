# Decision Rules

Follow these when choosing between approaches. They reflect patterns already established in the codebase.

## Extending vs. introducing
- Extend an existing pattern before introducing a new one
- If a similar service/repository/DTO already exists, model new code on it
- Do not introduce a new abstraction (base class, interface, helper) unless at least three consumers exist or will exist

## New dependencies
- Ask before adding a new NuGet package — check if an already-referenced package covers the need first
- Ask before introducing a new infrastructure component (cache layer, new queue topic, second message broker)

## DTO design
- Prefer `UpsertDto` (single DTO for insert + update) for new domains
- Use separate `InsertionDto` / `UpdateDto` only when the payloads differ significantly (e.g., different required fields)
- Never reuse a DTO across unrelated domains to avoid coupling

## Service vs. repository responsibility
- If logic involves a business rule or domain validation → service layer
- If logic is purely data retrieval or persistence → repository layer
- If unsure: ask "would this break if the storage engine changed?" — if yes, it belongs in the service

## Error handling
- Throw typed domain exceptions (`BadRequestException`, `ForbiddenException`, `NotFoundPreConditionFailedException`) — never return null or boolean flags for error conditions
- Do not add `try/catch` in controllers or services for expected domain errors — use the exception types above
- `try/catch` is acceptable only in infrastructure code (Kafka consumer, file I/O) where you need to log and recover

## Configuration
- Bind to a POCO class registered as `AddSingleton` — do not use `IOptions<T>`
- Do not read `IConfiguration` directly in services or repositories

## When to ask the user
- The task requires deleting data or files
- The task touches security (auth, authorization, secrets)
- Two valid approaches have meaningfully different long-term trade-offs
- The scope of the task is unclear after reading the ticket and the code
