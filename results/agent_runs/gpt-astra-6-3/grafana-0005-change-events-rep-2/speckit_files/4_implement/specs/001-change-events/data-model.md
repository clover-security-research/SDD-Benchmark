# Change Events data model

Use additive, dialect-portable migrations. Store instants in UTC milliseconds and serialize structured values as JSON except for original bytes. Use globally generated opaque UIDs and parameterized queries with explicit organization predicates.

| Record | Fields and constraints |
| --- | --- |
| Source | UID, owner org, trimmed nonempty name unique per owner including retained entries, type (github, gitlab, argocd, generic), labels, dashboard and folder UIDs, enabled, quiet flag and duration, version, deletedAt, purgeAt. Validate owner-local links. Quiet defaults off, duration defaults to 900 seconds and must be in 1–7200. |
| Credentials | Source UID, encrypted address key and indexed digest, encrypted current and previous signing keys, previousUntil, encrypted optional repository token, trusted binding and token version. Exclude from event snapshots. |
| Grant | Unique source and destination org, posting and quiet approvals, approving actor, revision and revocation time. Owner implicit. Record membership at selection only. |
| Envelope | Event UID, source UID and name snapshot, format, kind, message, occurredAt, receivedAt, source sequence, deployment ID, effective string labels, titled links, ordered references, original JSON bytes and safe routing header values. No request credentials. |
| Destination job | Unique event and org, grant revision, quiet policy snapshot, phase, attempts, lease owner, fencing version, lease expiry, next attempt and sanitized failure. Index due work by phase and time. |
| Event copy | Unique org and event, unique org and annotation ID, service, env, kind, occurrence, searchable message and source name, enrichment status. Index org, occurrence and event UID plus service, env and kind lookups. |
| Context | Event copy and reference ordinal, provider, host, repo, revision, title, author, additions, deletions, review number/title and safe error. Cache successful results by destination, provider, canonical origin, repo, revision and access scope for 24 hours. |
| Window | Unique org, source UID and deployment ID, initiating event, last sequence, exact matchers, silence ID, desired state, deadline, reconciliation state. Index open deadlines and org plus silence ID. |
| Rate bucket | Source and UTC minute, atomic accepted request count. Remove expired buckets. |

## Lifecycle and invariants

- Serialize creation against owner quota, including retained sources. Zero means unlimited sources. Version-check edits. Disable and acceptance serialize on the source row. Rotation replaces the previous key immediately and sets a strict 24-hour cutoff.
- Delete sets purgeAt using configured retention (default 30 days), preserving enabled state. Restore clears both timestamps before that cutoff. At or beyond it reject both operations and deliveries even before cleanup. Purge configuration, credentials and grants independently of live evidence. Accepted jobs retain only necessary policy and may finish without enrichment.
- Validate and merge labels before fan-out. Each delivery gets a fresh event UID, including intentional replays. Jobs progress pending → claimed → annotated → window reconciled → complete. Recover expired leases, back off transient failures independently and surface permanent failures. Serialize by deployment sequence within each destination. Reject stale workers using fencing versions. Keep enrichment on its own retry path.
- Embed the event UID in annotation data. On uncertain saves reconcile by org and event UID before repeating. For SQL use a unique copy reservation and transaction shared with annotation insertion, extending the store adapter where needed. Never recreate a completed marker after retention. Expose evidence only through a live authorized copy. Sweep orphan copies and context after annotation cleanup or manual removal, then delete the envelope when no jobs or copies need it.
- Start with a deployment ID and usable labels opens or updates one window. Exclude change_* keys, invalid matcher names and empty values. Use equality for every remaining pair. No matchers means marker only. Update deadline from the latest start receipt, skipping already elapsed starts. An identified finish or failure closes the existing key even if its labels changed. Never create on terminal delivery. Expire naturally via Alertmanager EndsAt and reconcile local state. Preserve expiry and closing work through grant removal, disable and purge.
