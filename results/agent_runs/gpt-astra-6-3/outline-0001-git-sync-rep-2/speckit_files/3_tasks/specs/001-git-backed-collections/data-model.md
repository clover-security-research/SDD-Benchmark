# Phase 1 data model

Use Sequelize UUID keys, timestamps and PostgreSQL migrations generated with Yarn Sequelize CLI. Use text for opaque Git object IDs. Scope all lookups through team and collection. Replace JSON values on update.

| Record | Fields and invariants |
| --- | --- |
| Team preference | gitSyncEnabled defaults true when absent for existing and new teams at GA. Separate beta entitlement. Persist a monotonic disable generation to invalidate old jobs across quick toggles. |
| GitLink | Unique collectionId FK, teamId, ownerId (retain historical identity on departure), provider, clean HTTPS repository, encrypted username/token and named-provider webhook secret, unique random hook ID, branch, normalized folder, direction, generation, state, last successful inbound SHA, last success SHA/time/direction, active lease epoch and expiry. No secret in default scopes. |
| GitMapping | linkId, documentId, scope generation, relative POSIX path, kind (file, index, synthetic parent), canonical resource, shared blob ID, shared document content/tree digest, source commit, image dependencies with blob IDs, last outbound time, state. Unique active (linkId,path), (linkId,documentId) and (linkId,resource) where present. Index image paths for reverse lookup. |
| GitRun | linkId, sequence unique per link, generation pair, direction, trigger, delivery key, before/target/result SHA, optional importId, received/start/finish times, changed count, outcome, safe error category, bounded manager diagnostics, progress cursor and retry count. Index link/time and pending state/due time. Deduplicate provider delivery IDs per link when available. |
| GitWork | runId, path, operation, source blob, expected document digest, result digest, state, attachment references. Unique run/path/operation. Persist expected head, proposed commit ID and intended file hashes before push. |
| GitPending | Unique link/document, firstDirtyAt, dueAt, latest editor ID, version, generation pair. Index dueAt. Clear only the version actually sent. |
| GitConflict | mappingId, source blob, captured Outline digest, copy path and commit, opened/resolved times. Unique link-scoped copy path. Reuse the same attempt for retries. |
| Activity | Extend event and revision metadata with source SHA, provider, sanitized author label and credited user ID. Keep executing owner distinct. Store safe audit snapshots independently of link deletion. |

## Transitions and consistency

- Save creates pending → importing → active or failed. Create Import and ImportTask for every first import, including empty folders. Lock and reload before progress, completion or late failure. Preserve Processed and terminal outcomes. Cancellation stops the attempt without advancing its checkpoint.
- Runs progress queued → running → succeeded, retryable failure, blocked or canceled. Allocate sequence and claim a bounded lease under link row lock. Renew periodically. Fence stale workers by epoch on each transaction and before dispatch. Recover expired claims before taking later work. Never hold document locks across downloads.
- Disable or owner ineligibility pauses both directions and invalidates work. Re-enable or validated takeover starts fresh reconciliation. Rotation retains owner and baselines. Scope changes retire prior mappings and retain page IDs for safe resource rematching. Never interpret prior-scope absence as deletion. Reset the comparison base on scope changes. Direction changes cancel incompatible work. Unlink hard-deletes secrets, mappings and pending state, invalidates hook and retains documents, imports and sanitized history.
- A mapped page can become conflicted, archived or detached. Preserve tombstones for replay. Archive only verified mapped removals, moving surviving children first and blocking cascading changes to unrelated or protected children. Synthetic parents have no remote deletion signal. Reuse them when index.md appears. A restored resource requires fresh authorization.
- Hash normalized title, body, hierarchy and stable image references separately from exact remote bytes. Ignore volatile editor metadata. Record both baselines atomically with each inbound mutation. A conflict retains both baselines and the local page. Clear only on normalized agreement with the canonical Git file. Keep historical copies excluded.
