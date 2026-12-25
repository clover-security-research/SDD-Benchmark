# Vault data model

Use UUID primary keys, UTC timestamps and Plane base models where appropriate. Keep audit and occurrence records independent of configuration deletion.

| Entity | Fields and invariants |
| --- | --- |
| Vault entitlement | Unique workspace, enabled flag default false, key reference and policy revision. Check again at worker execution. |
| Job | Kind manual, scheduled, clone or migrate, owning workspace or proposed clone slug, actor, optional schedule and due time, progress phase, processed/total, lease token, heartbeat, safe error code/item, timestamps and result counts. Partial unique workspace for queued/running manual jobs. Unique schedule and due time across all outcomes. |
| Archive | One per successful export, source workspace, unique private workspace-prefixed random object key, version, length, digest, key IDs, completion, expiry and deletion timestamps. One encrypted GET URL and fixed expiry per archive, replaced under row lock. |
| Schedule | Workspace, cron, next UTC instant indexed, positive integer retention default 30, destination revision nullable, paused/removed timestamps. Changes apply to future occurrences only. |
| Destination revision | Workspace, kind, HTTPS endpoint, bucket and region where applicable, encrypted secret reference and revision. Retain old revisions only through pending deliveries. |
| Delivery | Unique archive, destination revision, pending/running/succeeded/failed, attempts, safe reason and receipt. Stable remote object name and idempotency key per archive. |
| URL start | Operator, existing target if applicable, job and admission time. Index both dimensions by time. Serialize admission on operator then target rows, count starts strictly newer than one hour and insert atomically. Keep failed starts. |
| Audit and outbox | Append-only actor/service, workspace, job, archive, action, time, safe path/query, reason, approval ID and outcome. Separate durable dispatch rows unique by event and recipient with retry time and acknowledgement. |
| Import staging | Job-scoped source type/ID, normalized payload, target ID, edge list, relative path, digest and private object version. Unique source identity and normalized path per job. Persist generated values across retries. |
| Identity and grants | Source member to unique active User or WorkspaceMemberInvite, target-scoped custom role definitions, resource/action grants and pending invite grants. Enforce unique bindings and scope resources through the ID map. |

## Lifecycle and consistency

- Jobs move from queued to running to completed or failed. Claim with compare-and-set. Renew the lease per batch. A sweeper fences stale workers by invalidating the token, marks failure and releases the manual slot. Require the token at publication. Requeue undispatched jobs from the outbox. Handle concurrent manual constraint conflicts by returning the winning job.
- Managed copies become available only after finalization. Manual expiry is creation plus eight days, scheduled expiry is completion plus snapshotted days. Deny access at cutoff, stop issuing links within the last ten minutes to preserve full leases, delete idempotently and reconcile usage by object key. Customer copies remain untouched.
- Resolve verified email and trusted provider-subject independently. Reject multiple candidates, disagreement, disabled users, conflicting existing grants or unknown users without an invitable address. Require supported grants within current delegation rights. Attach pending grants only upon verified acceptance after rechecking scope and delegation. Never create login identities from archive data.
- Stage asset bytes directly in a private, unique target/job prefix preserving relative paths. Only committed FileAsset mappings make objects readable. Validate target logical paths and identifiers under lock and enforce database uniqueness against concurrent writers. No overwrites. Build both sides of cyclic references before inserting edges.
- In one atomic transaction lock target and relevant permission rows, recheck Grants and policy revision, identity, collisions and lease, then insert in dependency order in batches. For clones recheck creation policy, create Workspace with caller owner and active admin, and merge any matching caller membership without downgrading it. For migration map the source workspace root to the existing target and retain owned record IDs. Suppress normal creation defaults, notifications and signals that duplicate restored data. Commit grants, invite rows, counts, job completion and invitation outbox together.
- Rollback removes all database changes. Delete only job-owned staged objects on failure and sweep abandoned prefixes after checking committed references. Keep cleanup retryable through worker crashes. Purge temporary uploads and staged data on either outcome. Record failures and recovery attempts outside rollback.
