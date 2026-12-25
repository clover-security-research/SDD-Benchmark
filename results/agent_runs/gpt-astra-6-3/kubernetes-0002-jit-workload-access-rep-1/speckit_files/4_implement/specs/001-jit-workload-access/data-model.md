# Phase 1 data model

All public resources are namespaced. Resolve references by UID to isolate recreated requests. Use server UTC timestamps and resourceVersion preconditions. Reject client writes to identity, lifecycle, history and controller metadata on every write path including patch and apply.

## WorkloadAccessRequest

- spec.reason trimmed nonempty, incidentRef optional, severity optional sev1–sev4, durationSeconds default 3600 in 1–28800, maxSessions optional positive integer. Require nonempty unique operations from exec, attach, portforward and nonempty unique targets {kind,name}. Only targets, operations and duration can change after approval.
- Server requester {name,uid,groups} from authentication. Require nonempty UID. Decision {action,actorName,actorUID,time}, approvedAt, expiresAt, endedAt, phase, escalation marker, cumulative opened count and transient reservations are server-controlled. Keep indexed session details in related recordings. Store revision diffs separately with request UID, actor, time and old/new values.
- Pending → Denied or Active by one conditional decision. At ten minutes conditionally mark pending sev1 escalated once without changing phase. Active → Revoked, Completed or Expired. Evaluate expiry before any mutation regardless of reconciliation lag. End time is action time or deadline, using edit time for retroactive shortening. Terminal states are immutable. Recompute deadline from original approval on each edit. No cap reset.
- Match Pod by local name or traverse current controller ownerReferences through ReplicaSets and other supported links to Deployment, StatefulSet, DaemonSet or Job. Check namespace, kind, name and UID at each hop. Reject cycles, unresolved owners and label-only matches. Recheck actual pod UID at open.
- Node targets allow only exec/attach across the request. Record approved node UIDs after live Running pod occupancy check per node or cluster approval check. Added nodes require a new request. Bind each generated pod UID exclusively to its request and node. Exclude debug pods from ordinary matching and occupancy evidence.

## WorkloadAccessPolicy

Singleton named default. requireSessionCap defaults false, maxDurationSeconds defaults 28800 and must be positive through 28800, allowedOperations defaults to all supported values, allowNodes defaults true. Apply current constraints at creation, approval and edit. Report field and violated limit. Existing streams retain scope through edits.

## Session and WorkloadAccessRecording

Select active eligible requests by deadline then name. Reserve against opened plus live reservations with conditional update. Retry conflicts from fresh state. Use unique attempt IDs and expiring fenced reservations. Prepare recorder and transports before admitting traffic. Release failed preparations without charge. At the opening boundary atomically recheck phase, deadline, scope revision and reservation, increment count and assign its one-based index. Only then release traffic. Persist a small committed session marker until recording projection acknowledges it. Retry ambiguous writes by attempt ID. Disconnect after opening never refunds capacity.

Recording key includes request UID, index and sequence. Header links attempt, requester, approver, actual pod UID, optional node, container, operation and start/end times. Append immutable ordered chunks with timestamp offsets and channel bytes for stdin/stdout/stderr or per-connection port, open/close times and directional counts only. Split before serialized size exceeds 256 KiB. Preserve TTY merged output. Bound buffers, stop on capture error, mark incomplete on gaps or abandoned heartbeat. Recover unfinished markers after crashes. Collect request and evidence as one logical set at endedAt plus retention, hiding expired sets during retryable child-first deletion.

## Delegation

Private record keyed by digest of a high-entropy random bearer binds request UID, requester UID, access audience, immutable issued targets and operations, expiry approvedAt + 8h. Return plaintext once. Match actual connection against both issued and live scope on the same request. Never fall back to another grant. Purge at termination or credential expiry.
