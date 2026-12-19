# Unit of Work

**There is no Unit of Work class in this codebase, and there should not be one.** This document explains why, and how transactional integrity is achieved without it.

## Why no UoW class

EF Core's `DbContext` already *is* a unit of work:

- It tracks every changed entity.
- `SaveChangesAsync` flushes all pending changes inside a single implicit transaction.
- A scoped `DbContext` lifetime (one per HTTP request) means every repository in the same request shares the same change tracker.

Wrapping that in a hand-rolled `IUnitOfWork` interface adds indirection without buying anything. We considered the trade-off and decided against it — see `adr/0001-use-onion-architecture.md`.

## How transactions actually work

### Single-entity write
Just call the repository method and let EF flush:

```csharp
await _leaveApplicationRepo.AddAsync(application);
await _leaveApplicationRepo.SaveChangesAsync();
```

`SaveChangesAsync` is an implicit transaction. No explicit `BeginTransaction` is needed.

### Multi-entity write
Start a transaction via the repository's `BeginTransactionAsync` helper. Any of the repositories injected into the service exposes it; they share the same `DbContext`, so the transaction covers all of them.

```csharp
public async Task ApproveLeaveAsync(int applicationId, int approverId)
{
    await using var tx = await _leaveApplicationRepo.BeginTransactionAsync();

    var app = await _leaveApplicationRepo.GetByIdAsync(applicationId);
    app.Approve(approverId);

    var balance = await _leaveBalanceRepo.GetForUserAsync(app.UserId, app.LeaveType);
    balance.Deduct(app.DayCount);

    await _leaveApplicationRepo.SaveChangesAsync();
    await _leaveBalanceRepo.SaveChangesAsync();

    await tx.CommitAsync();
}
```

### Bulk import
For thousands of rows, use `TransactionScope` with `TransactionScopeAsyncFlowOption.Enabled` so the ambient transaction flows across awaits:

```csharp
using var scope = new TransactionScope(
    TransactionScopeOption.Required,
    new TransactionOptions { IsolationLevel = IsolationLevel.ReadCommitted },
    TransactionScopeAsyncFlowOption.Enabled);

await _userRepo.BulkInsertAsync(rows);

scope.Complete();
```

Batch the writes — do not call `SaveChangesAsync` per row.

## Rules

1. **Keep transactions short.** Read what you need, mutate, save, commit. No external I/O while a transaction is open.
2. **Do not publish Kafka events inside a DB transaction.** Persist first, then publish. If a publish must happen "on commit", emit it after `CommitAsync` returns.
3. **Do not call HTTP services or file APIs while a transaction is open.** They lock rows for their entire duration.
4. **Two contexts cannot share a transaction.** The main DB and UNIS DB are separate `DbContext`s. UNIS is read-only, so this is rarely a concern, but never assume cross-DB atomicity.
5. **No nested explicit transactions.** EF Core does not support them. If you need finer scopes, refactor.

## When you'd reach for an actual UoW class

Useful only if you wanted to:

- Coordinate multiple unrelated `DbContext`s atomically (we don't — UNIS is read-only).
- Add a single auditing/dispatch hook on every commit (we already do this via `SaveChangesAsync` overrides for the audit log).
- Defer event publishing until commit (we do this manually — fine at current scale).

None of those apply today. If they ever do, revisit this decision via a new ADR rather than slipping a UoW interface in piecemeal.
