# Vault data model

Use UUID primary keys, UTC timestamps, workspace foreign keys and explicit lifecycle states. Keep audit and cleanup records independent of content cascades.

| Record | Fields and invariants |
|---|---|
| VaultConfig | Unique workspace, enabled cohort, quota account, current workspace key version and two separately wrapped copies of the workspace data key. Preserve historical versions. |
| Job | Workspace or clone reservation, actor, kind, idempotency key, schedule and due time, progress, safe error code, lease deadline and attempt token. Partial unique workspace for queued/running manual jobs, unique schedule plus due instant, unique actor plus operation and request key with payload fingerprint. |
| Archive | One per successful source job, workspace, random unique object key under workspace UUID, object version, byte size, manifest digest, custody version, completion and expiry, deletion state. Charge actual retained bytes once. |
| Capability | One current row per archive, encrypted random token plus lookup hash, issued and expires times. Serialize replacement under archive lock. |
| Schedule | Workspace, creator, five-field UTC cron, positive integer days default 30, optional destination, paused flag, next due, last outcome via jobs. Lock and claim due slot with job creation, advance cursor atomically. Resume from next future occurrence. |
| Destination and delivery | Versioned workspace endpoint, type, bucket/prefix, encrypted credential reference. Unique archive and destination version, attempt count, receipt, safe failure and retry time. Pending → sending → delivered or failed → pending. Retry against retained bytes using stable object key and idempotency token. |
| Import session | Job, mode, source digest, encrypted locator or private upload handle, target or unique normalized slug reservation, trust receipt, fixed evaluation time and result counts. Map (session, entity type, source ID) uniquely to target ID, staged row, pending grants or immutable file handle. |
| Fetch attempt | Operator, target if applicable, start time and active lease. Lock operator then target counters, prune outside rolling hour, reserve before enqueue, release concurrent slot on termination or lease expiry with worker cancellation. |
| Recovery request | Workspace, archive digest, customer evidence reference, reason, operator, distinct approver, expiry and outcome. Requested → approved or denied → consumed or expired. Bind single use to authorized recipient and audit each decision. |
| Audit and outbox | Immutable event ID, workspace, actor, job, timestamp, action, sanitized path and query, result and reason code. Transactional pending deliveries with unique event plus receiver and retry state. |

## State and consistency

- Jobs move queued → running → completed or failed. Dispatch after commit with a sweep for missed sends. Heartbeat leases and fence all progress and publication by token. Requeue abandoned attempts under lock with bounded retries, then fail and release capacity. Terminal success replays stored results.
- Reserve quota before writing and extend before consuming more. Verify staged object and all parts, then atomically publish archive metadata, quota conversion, job success and completion event. Reap orphan multipart uploads, staging and reservations on failure or timeout.
- Compute expiry from completion plus captured days (manual 30). Deny access by clock regardless of cleanup lag. Schedule deletion at deadline with periodic reconciliation even for paused schedules. Invalidate capabilities, delete exact managed version, release storage charge on confirmation and audit failures for retry. Leave customer objects alone.
- Validate all mappings first. Lock target and recheck rights, unique constraints including soft-deleted rows, grants and identity evidence inside final transaction. For clones reserve address before staging, create workspace and caller admin first inside transaction. Insert in dependency order, resolve deferred edges, publish private asset references and invitation outbox with success. Suppress ordinary save side effects until commit. On rollback discard staging and record failure separately. Reconcile worker crashes by committed job state.
