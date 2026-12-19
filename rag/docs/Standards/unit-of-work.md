# Unit of Work

**There is no `IUnitOfWork` interface in this codebase, and there should not be one.** This document explains why, and how transactional integrity is achieved without it.

For the architecture-level discussion see `../Architecture/unit-of-work.md`. For repository transaction APIs see `repository-pattern.md`.

---

## Why no UoW class

EF Core's `DbContext` already *is* a unit of work:

- It tracks every changed entity.
- `SaveChangesAsync` flushes all pending changes inside a single implicit transaction.
- A scoped `DbContext` lifetime (one per HTTP request) means every repository in the same request shares the same change tracker.

Wrapping that in a hand-rolled `IUnitOfWork` interface adds indirection without buying anything we need. The trade-off was considered and rejected — see `Docs/Architecture/Adr/0001-use-onion-architecture.md`.

---

## How transactions actually work

### Single-entity write — no explicit transaction

Just call the repository method and let EF flush. `SaveChangesAsync` is itself an implicit transaction.

```csharp
public async Task<LeaveApplicationDetailDto> AddAsync(LeaveApplicationDto dto)
{
    var entity = Mapper.Map<LeaveApplication>(dto);
    var created = await _leaveApplicationRepo.AddAsync(entity);
    return await GetByIdAsync(created.Id);
}
```

No `BeginTransactionAsync` is needed for single-entity work. Adding one would be wasted work.

### Multi-entity write — `BeginTransactionAsync` on a repository

Every repository inherits `BeginTransactionAsync` from `BaseRepository<TEntity>`. Because all repositories in a request share the same scoped `DbContext`, the transaction returned by any one of them covers operations on **all** of them.

```csharp
public async Task ApproveLeaveAsync(int applicationId, int approverId)
{
    await using var tx = await _leaveApplicationRepo.BeginTransactionAsync();

    var app = await _leaveApplicationRepo.GetByIdAsync(applicationId);
    app.Status = LeaveStatus.Approved;
    await _leaveApplicationRepo.UpdateAsync(app);

    var balance = await _leaveBalanceRepo.GetForUserAsync(app.UserId, app.LeaveType);
    balance.Used += app.TotalNumberOfWorkingDays;
    await _leaveBalanceRepo.UpdateAsync(balance);

    await tx.CommitAsync();
}
```

The `await using` disposes the transaction even if `CommitAsync` is never reached, so an exception aborts the transaction.

### Bulk import — `TransactionScope` with async flow

For large batch inserts (UNIS sync, leave carry-forward, CSV imports), use `TransactionScope` with `TransactionScopeAsyncFlowOption.Enabled` so the ambient transaction flows across awaits:

```csharp
using var scope = new TransactionScope(
    TransactionScopeOption.Required,
    new TransactionOptions { IsolationLevel = IsolationLevel.ReadCommitted },
    TransactionScopeAsyncFlowOption.Enabled);

await _userRepo.AddRangeAsync(rows);
// ... more batches

scope.Complete();
```

Batch the writes — do not call `SaveChangesAsync` per row. EF's overhead per `SaveChangesAsync` is real, and your transaction stays open longer than it needs to.

---

## Rules

1. **Keep transactions short.** Read what you need, mutate, save, commit. No external I/O while a transaction is open.
2. **Do not publish Kafka events inside a DB transaction.** Persist first, then publish through `IPublisher<TEvent>`. The publish must happen *after* `CommitAsync` returns. The current pattern in services like `LeaveApplicationService` does exactly this.
3. **Do not call HTTP services or file APIs while a transaction is open.** They lock rows for their full duration. Pre-compute / pre-fetch outside the transaction; commit; then perform the side effect.
4. **Two contexts cannot share a transaction.** The main DB and UNIS DB are separate `DbContext`s. UNIS is read-only, so this is rarely a concern, but never assume cross-DB atomicity.
5. **No nested explicit transactions.** EF Core does not support them. If you think you need one, the operation should be split or the calling code restructured.
6. **No `try/catch` to swallow a transaction failure.** Let the exception propagate; the global middleware converts it. The `await using` ensures rollback.

---

## When you would reach for an actual UoW class

You would only need one if you wanted to:

- Coordinate multiple unrelated `DbContext`s atomically (we don't — UNIS is read-only).
- Add a single auditing/dispatch hook on every commit (we already do this via the `SaveChangesAsync` override that emits `AuditLog` rows for `IAuditable` entities).
- Defer event publishing until after commit (we do this manually today — fine at current scale).

None of those apply right now. If they ever do, revisit this decision via a new ADR rather than slipping a `IUnitOfWork` interface in piecemeal.

---

## Common mistakes to avoid

- **Wrapping a single-entity write in `BeginTransactionAsync`.** Pointless overhead — `SaveChangesAsync` is already transactional.
- **Calling `SaveChangesAsync` inside a `foreach` over a list.** Build the change set, then save once. For very large lists use `TransactionScope` + batching.
- **Publishing the Kafka event before `CommitAsync`.** The event will be observed by subscribers even if the DB transaction rolls back.
- **Holding a transaction open across an `await emailService.SendAsync(...)`** — mail SMTP is unbounded latency. Persist, commit, then send.
- **Catching `DbUpdateException` and returning `null`.** Let the exception bubble — middleware will turn it into a 500 with a sanitised body.

---

## Concrete pattern reference

| Scenario | What to do |
|---|---|
| Insert a single `LeaveApplication` | `await _repo.AddAsync(entity);` — no explicit transaction |
| Approve a leave + decrement balance | `BeginTransactionAsync` on either repo, two `UpdateAsync` calls, `CommitAsync` |
| Bulk-insert 5,000 attendance rows | `TransactionScope` (async flow on) + `AddRangeAsync` once + `SaveChangesAsync` once + `scope.Complete()` |
| Insert + send email | Insert + `SaveChangesAsync` outside any transaction; **then** publish the Kafka event |
| Multi-step write that touches UNIS read | Read from UNIS *before* opening the main-DB transaction |

---

## See also

- `../Architecture/unit-of-work.md` — long-form architecture rationale.
- `repository-pattern.md` — `BeginTransactionAsync` lives on the base repository.
- `ef-core.md` — `DbContext` lifetimes, `SaveChangesAsync` audit hook, no lazy loading.
