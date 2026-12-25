# Shared build link data model

One controller owns the store. Use atomic XmlFile replacement per record, publish in-memory changes after save, and serialize changes per link. Rebuild secondary indexes by token digest, item, run, creator, expiry and due time. Never serve unverified records during recovery.

| Record | Fields and invariants |
|---|---|
| Policy | Global enabled flag, maximum days (1–180, initially 30), five section flags initially on, read implication initially on. Item UUID maps to local disablement. Effective enablement requires controller and every ancestor through the job. |
| Origin | Item UUID, run UUID, current full name and number as lookup hints. Verify both IDs. ItemListener updates paths including descendants. RunListener and item deletion invalidate first, then purge links, transfers and work. Reconcile missed events on startup. |
| Link | Independent audit UUID, digest of random 256-bit URL-safe token, encrypted token, origin, immutable creator ID and display snapshot, trimmed nonempty label, creation instant, requested sections, lifetime choice, effective deadline, kept flag, optional revokedAt and revokedBy, view count, firstOpenedAt, completed count, nullable limit in {1,3,5,10}. Summary implicit. Share again creates fresh state. |
| Transfer | Link, random handle, canonical archive path, immutable file version, length, merged inclusive intervals, reservation and settlement state. Reject changed files. Completed handles cannot start another transfer. |
| Relationship | Resolve Cause.UpstreamCause edges against current runs. Index reverse edges by origin, refresh on run changes and reconcile historical causes. Bind resolved identities across moves, discard stale edges. |
| Retry | Link, submission nonce, queue ID, assigned run UUID and number, state queued → running → final or cancelled. Store cause label and creator snapshot on the queued build. No bearer in history. |
| Delivery | Link owns one row per distinct destination with encrypted address, type, timing, attempt, due instant, state and sanitized error. UserProperty holds five distinct encrypted recent webhook URLs, most recent first. |
| Weekly totals | Creation cohort, counts by section and delivery type, opened count incremented once per link. Retain aggregates through deletion. No names, IDs, labels, URLs or recipients in telemetry. |

## Lifetime transitions

Use an injectable clock. Default to min(7, maximum) elapsed days. Resolve custom end of day as exclusive next local midnight within the cap. Reject now ≥ deadline. Extension requires a later deadline within today's cap and a live dated link owned by the still-authorized caller. Persist a maximum reduction with its effective instant and apply min(old deadline, change instant + new maximum) before serving, including after restart. Raising it never lengthens existing deadlines.

Observe Run.keepLog(boolean) changes after persistence, recording the transition instant even during suspension. Freeze only unexpired, unrevoked records when kept. Unkeeping gives those records the then-current maximum from removal. Serialize retention and policy events with link updates and replay unfinished changes before reads. Revocation is terminal. Suspension overlays lifetime without stopping time. Creator deletion has no effect. Section switches intersect stored selections on every access.

## Concurrent work

Reserve one available slot before streaming, without holding the link lock over I/O. Serialize requests per handle. Persist successfully flushed intervals, release incomplete reservations on disconnect or partial response, and reacquire on resume. Atomically settle full coverage once and release the slot. A busy last slot yields a retryable response. Clear abandoned reservations on restart, retaining committed coverage. Handle empty files explicitly.

Delivery moves from waiting for finalization or ready to sending, then succeeded, retry due, failed or suppressed. Recheck validity before each attempt. Persist success independently. Recover overdue work and finalized runs on startup. Never retry a recorded success. Keep secrets out of error summaries.
