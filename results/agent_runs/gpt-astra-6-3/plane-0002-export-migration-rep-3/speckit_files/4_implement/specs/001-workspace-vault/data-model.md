# Vault data model

Use Django UUID keys, UTC timestamps, indexed workspace ownership and explicit lifecycle fields. Keep private material in managed storage. Use opaque references in database rows and Celery payloads.

| Record | Fields and invariants |
|---|---|
| VaultJob | Actor or schedule principal, scope, kind, request key, status, stage, attempt generation, lease deadline, snapshot time, safe error and retry time. Unique request key per actor and scope. Partial unique workspace for manual queued/running only. Clone scope is creator and reservation until commit. |
| Archive | One per successful snapshot job, source workspace, object version, digest, schema, byte count, key handles, completion and expiry, removal state and last attempt. Attribute bytes to source until removed. |
| DownloadGrant | Job, user, membership incarnation, policy epoch, issued and fixed expiry times, protected opaque token and lookup digest. Lock on reuse. Invalidate on removal, policy denial or expiry even after rejoining. |
| Schedule | Workspace, owner, UTC cron, positive retention days, destination, paused flag, next run and revision. Unique job per schedule and due instant. |
| Destination / Delivery | Workspace, provider, bucket, origin, secret reference and revision. One delivery per archive and destination revision with receipt, retries, status and safe error. |
| FetchStart | Operator, target or creator scope, started time, active lease and job. Index both dimensions by time. One active lease per target. |
| RestoreMapping | Job, source type and ID, target ID, logical asset path and private version, identity evidence, role proposal, review actor and approved digest. Unique source tuple per job. Protect staging as workspace data. |
| AuditEvent / Outbox | Immutable event ID, time, actor, workspace or clone reservation, job reference, action, outcome, safe item code and optional recovery request, case and operator. Unique logical effect key for notifications and invitations. Separate dispatch state and receipt per recipient. |

## Transactions and transitions

- Commit queued job and outbox together. Resolve concurrent manual uniqueness failures by returning the scoped active job. Workers claim queued → running using row locks and renewable generation leases. Fence all writes by generation. Reconcile expired leases into failed retryable jobs and reclaim staging. Completed and failed are terminal. Resume interrupted dispatch by effect key.
- Lock due schedules with skip-locked semantics. Insert each missed active occurrence and advance cursor atomically. Resume from next future occurrence after pause. Freeze retention and destination revision per run. Recheck enablement and schedule authority. Delivery pending → sent or failed independently.
- Archive available → expired by clock → removed or overdue. Retry deletion of exact versions, record outcomes and alert at 24 hours. Never delete customer copies.
- Restore progresses through intake, verification, conversion, review and publication within running. Release fetch lease after intake. Persist generated IDs and time across retries. Hash the proposal with archive digest and target authorization revision. Invalidate stale reviews.
- At commit lock target and relevant membership, identity and Grants revisions, recheck authority and uniqueness. Serialize clone name/slug reservation with workspace creation and enforce fresh destination. Create clone and admin first inside the transaction. Migration maps workspace root to existing target and preserves owned IDs. Reject collisions including tombstones. Resolve all edges through mappings, including deferred cyclic references. Insert target metadata for verified private copies, grants, invitation outbox and completion atomically. Suppress premature signals and dispatch only after commit. Garbage collect unreferenced staged objects after rollback or abandoned review.
