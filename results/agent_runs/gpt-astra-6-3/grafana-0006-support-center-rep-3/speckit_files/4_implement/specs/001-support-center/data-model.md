# Support Center data model

All durable timestamps use UTC. Preserve Unix seconds in bundle DTOs. Use additive SQL migrations with bounded string IDs, integer versions for conditional updates and portable indexes. Model relationships below as transactional invariants.

| Record | Fields and constraints |
|---|---|
| Bundle | Unique uid, orgId (0 instance, positive organization), creator ID and display snapshot, createdAt, baseExpiry (+72h), collectors, target selection, nullable unique runId, state, sanitized reason, size, encrypted, version, lease owner/deadline/generation. Index orgId and createdAt. |
| Payload | Bundle UID, generation, ordinal form unique chunk key. Store bounded binary chunks of tar.gz or age output. Only the committed generation is readable. |
| Collector | Registry UID, scope, enabled, mandatory and default flags, display metadata and scoped producer. Unknown scope defaults to instance-only. |
| Target | Kind, orgId and source UID or endpoint ordinal, safe display address, outcome, HTTP status, DNS result, IP, elapsed milliseconds, certificate expiry, reason and exchange references. Missing measurements are null. |
| Exchange | Ordered HAR entry with request, response, timings, certificate chain, omission and truncation markers. Targets have zero or more entries. |
| Link | ID, bundle UID, creator, optional label, unique SHA-256 digest, createdAt, expiresAt, revokedAt, pendingClaim, downloadCount and nullable lastDownloadAt. Index bundle and expiry. |
| Publisher | Immutable built-in or configured global record, or SQL local record with orgId, display name, raw 32-byte public key, fingerprint prefix, addedBy and addedAt. Unique local (orgId, keyId). Reject global collisions and ambiguous lookups. |
| Run | ID, actor ID, orgId, publisher type/key/name snapshot, canonical document hash, normalized steps, appliedAt, dueAt, lease generation/deadline, bundle UID, link ID, phase and safe error. Index phase and dueAt. |
| Logger override | Logger name as exclusive active key, run ID, level, start, deadline, stop time and version. Previous level held locally per process. Keep step history on run. |

## Transitions

- Create pending → complete, error or timeout. Stage chunks privately, publish size and generation with a conditional state change. Discard stale generations and failed output. Keep sensitive work inputs encrypted with Grafana secrets facilities until consumed, then clear them.
- Serialize share, delete, cleanup and claim by updating the parent version within a transaction and retrying conflicts. Count unrevoked unexpired links including pending claims under that lock. Reject a fourth. Access requires a live parent and now strictly before expiry. Effective retention ends at max(baseExpiry, latest active expiry). Recompute on revoke. Tombstone immediately on delete or retention end, invalidate children and purge bytes in batches. Increment counters atomically after successful full writes.
- Preview writes nothing. Apply validates the same signed document again, reserves all named loggers atomically and records a run or rolls back everything. Reject duplicate names and active overlap across scopes. Each override ends independently on deadline or stop. Running processes reconcile changes and use local deadline timers. New processes ignore overrides predating boot, restoring configuration. Track logging separately from scheduled work.
- At due time claim waiting → building by conditional lease. Reauthorize original actor against original organization. Allocate one bundle per run transactionally. Renew leases and reclaim abandoned work with generation fencing. Retry may repeat collection but only one archive can publish. Finalize requested share once with bundle success under the same transaction, rechecking access and switches. Report denied sharing separately and keep successful evidence. Run ends after logging and work finish, retaining failures and result references. Stop never cancels scheduling.
