# Access data model

All public resources are namespaced. Use ObjectMeta UID for identity, resourceVersion for compare-and-swap and server UTC timestamps. Reject supplied protected fields before defaulting, including on patch and apply. Validate the entire candidate before publishing any change.

## WorkloadAccessPolicy

Singleton name `default`. Optional spec fields are requireMaxSessions (false), maxDuration (positive, at most 8h), allowedVerbs (nonempty subset of exec, attach, portforward) and allowNodeTargets (true). Absence permits all supported choices. Check current policy at filing, edits and positive review. Return field errors without partial application. Always permit denial, completion and revocation. Existing effective rights survive policy changes until explicitly revoked.

## WorkloadAccessRequest

- Immutable server fields include requester {name, uid, groups}, namespace UID and enrollment epoch. Require authenticated name and UID. Snapshot groups for attribution only.
- Spec contains nonblank reason, optional incidentRef and severity (sev1–sev4), distinct nonempty targets {kind, name}, distinct nonempty verbs and duration (default 1h, positive through 8h). Optional maxSessions is a positive integer required when policy demands it. Only targets, verbs and duration may change during active use.
- Resolve named Pod, Deployment, StatefulSet, DaemonSet or Job in the request namespace, or cluster Node. Reject namespace overrides, missing objects and any Node combined with portforward. Bind each to UID at proposal and verify again at approval. Follow live controller=true owner references by kind, name and UID, including Deployment through ReplicaSet. Reject missing links, cycles, deletion and label-only matches. Replacements of pinned objects require explicit new review.
- Status includes phase, proposed and effective snapshots, monotonically increasing revision, approvedAt, expiresAt, endedAt, reason for termination, used count, nextIndex, reservations, conditions and references to immutable history. Each decision records action, actor name and UID, time, reviewed revision and scope. Preserve authorization provenance for retained rights. Archive completed history in paged records keyed by request UID to bound object size.

| From | Action and guard | Result |
|---|---|---|
| New | Valid filing | Pending revision 1, no rights |
| Pending | Independent human approves current revision | Active, set approvedAt once and expiresAt = approvedAt + duration |
| Pending | Denial | Denied, set endedAt |
| Active | Owner edits | Increment revision. Intersect effective targets by UID and verbs, take shorter duration. Empty intersection admits nobody. Keep proposed additions separately |
| Active with proposal | Independent approval before current expiry | Replace effective snapshot, recompute deadline from original approvedAt |
| Active with proposal | Denial | Clear proposal and restore displayed spec to remaining effective rights |
| Active | Owner done, reviewer revokes, enrollment ends or deadline reached | Completed, Revoked or Expired. Clear proposal and invalidate reservations |
| Any terminal | Mutation or late decision | Reject except trusted evidence finalization and collection |

Superseding edits compare against remaining rights. Never reset usage or revive expired grants. A past shortened deadline ends immediately. Check deadlines on reads for admission independently of controller progress. Require expected revision and resourceVersion on decisions. Only one concurrent transition wins. Persist one escalation marker per undecided sev1 revision after ten minutes from submission. Persist transition IDs and field differences for idempotent Event creation and retryable delivery.

## Session and WorkloadAccessRecording

Select eligible grants by expiresAt then lexical request UID, or exclusively the delegated UID. Strongly read current identity, epoch, target chain, node eligibility and recorder readiness. On contention refresh and reselect. Reserve a unique increasing index and fenced nonce on the request if used + reserved is below the limit. Never reuse an index. Expiring reservations cannot commit after reclamation.

Prepare durable recording header and negotiate both legs without releasing application data. On failure release the reservation and discard unopened evidence. Revalidate authority and commit Reserved → Open with one conditional request write consuming the nonce and incrementing used. This is the session start. Resolve uncertain writes by nonce before retry. Gate traffic on commit. A disconnect after commit counts even with zero bytes. One upgraded session covers its multiplexed channels.

Recording key is request UID plus index. Header includes requester, approving actor, effective revision, delegation identifier if any, resolved Pod/node UID, operation and start. Append ordered chunks (up to 64 KiB before encoding) with sequence, elapsed offset and channel. Persist before delivery. For portforward store only per-connection ID, port, open/close times and directional byte totals. Finalize end, outcome and completeness once. On write failure close both legs, retry incomplete marking and reconcile abandoned Open records from expired relay heartbeats. Missing final marker always means incomplete.

Each serving instance indexes both sockets by request UID. Watch termination and set local deadline timers. Refresh authority every five seconds with a hard 15-second lease measured from read start. Close on lost freshness, including stalled watches. Routine scope edits affect future opens only. Refresh shortened or extended timers. Reconcile terminal records and chunks every minute after endedAt + retention (default 720h), deleting evidence before request with UID preconditions. Restrict deletion and finalizer changes to the collector. Protect enrolled namespace deletion until retained data is collected.

## Credential and debug environment

Private digest record binds audience, delegation ID, requester UID/name, request UID, epoch, issued target UIDs and verbs, issuance and absolute approvedAt + 8h cutoff. Recheck active interval and intersect every use. Purge on termination.

Track one debug Pod per request UID and Node UID with Pod UID and Ready, Unavailable or Retiring state. Pin nodeName, hostPID, hostNetwork and host root mount using an operator-approved image and security profile. Disable service account token mounting. Require operator-managed node delegation to the namespace UID and a live Running local Pod for local review and use, otherwise require recorded cluster review. Reject lost eligibility. Protect creation, update, deletion, ephemeral containers and connections by trusted controller identity and grant binding. Reconcile orphans after restart. Drain removed targets until last close, delete immediately on termination and retry failed cleanup.
