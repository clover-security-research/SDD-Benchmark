# Phase 1 data model

## WorkloadAccessRequest

Namespaced ObjectMeta.name and UID are immutable. Server stamps requester {username, uid, groups} from authenticated user info. Require stable nonempty name and UID. Reject supplied identity, decision, status or history changes, including patch and apply. Use resourceVersion for writes and a separate scope revision for review so evidence writes cannot silently change a proposal.

| Field | Rule |
|---|---|
| spec.reason, incident, severity | Trimmed nonempty reason, optional incident string and optional sev1 through sev4 |
| spec.targets | Nonempty unique {kind,name} list. Pod, Deployment, StatefulSet, DaemonSet, Job in this namespace or cluster Node |
| spec.operations | Nonempty unique subset of exec, attach, portforward. Reject portforward whenever a Node is included |
| spec.duration | Positive metav1.Duration, default 1h, maximum 8h |
| spec.sessionLimit | Optional positive int64, immutable, absent means unlimited |
| status | Phase, requester, initialApprovedAt, expiresAt, endedAt, approved snapshot, effective scope, pending revision and diff, opened count, active references, conditions and history cursor |

Resolve target UIDs at proposal and verify again at review and start. Follow controller=true ownerReferences by live kind, namespace, name and UID through intermediates such as ReplicaSet. Reject missing links, cycles and label-only matches. A replacement named target requires a new reviewed UID. Future descendants of the original controller qualify.

## WorkloadAccessPolicy

One per namespace named default. Optional requireSessionLimit (false), maxDuration (positive through 8h), allowedOperations (defaults to all) and allowNodes (true). Absence uses defaults. Validate the full candidate at filing, edit and decision against current policy. Do not silently clamp values. Existing access survives prospective policy changes until revoked or ended.

## Transitions and history

- Create Pending. Deny → Denied. Approve → Active with immutable initialApprovedAt and exclusive expiry at that instant plus effective duration. Persist actor name, UID, timestamp, decision, exact resolved proposal and revision. Each approval requires an independently authorized named human distinct by UID from requester.
- Owner edits only Active targets, operations and duration. Compare against the last approved snapshot. Apply removals and bounded restorations immediately. For mixed edits intersect each dimension with approved bounds, holding excess in a single replacement proposal. Empty effective intersections allow no starts. Preserve unaffected rights. Approval replaces the snapshot and effective scope. Denial discards only excess and restores spec to effective values. Neither resets counters or time.
- Owner done → Completed, reviewer revoke → Revoked, clock at or beyond expiry → Expired, including shortening below elapsed time. Compare time and revision inside every transition. Expiry wins over stale writes. Terminal states clear proposals and forbid all further transitions. Use expiry itself as endedAt for delayed reconciliation.
- Serialize decisions, edits and reservations on request UID with retry-safe updates. Stage immutable revision records under unique IDs and publish their linked head in the same compare-and-swap as the transition. Expose only committed records. Reconcile abandoned writes. History includes field differences and applicable reviewer per revision.

## Session and WorkloadAccessRecording

1. Pick eligible direct grants by earliest expiry then name, skipping exhausted grants. Delegation fixes one UID. Reserve by random attempt ID with a short deadline and scope revision only when opened plus live reservations is below cap. Retry contention after release. A reservation has no public index.
2. Prepare both protocol legs and durable recording header. Immediately before opening repeat live namespace, identity, target, node and time checks. Atomically verify reservation, current revision, terminal state and deadline, increment opened and assign that index with an active reference to the header. Resolve ambiguous commits by attempt ID before retry. Cancel failed preparations and fence timed-out attempts. Count one upgraded session across all channels and forwarded connections. Closing never refunds capacity.
3. Bind header to request UID, index via committed reference, requester, reviewer snapshot, actual target UID, operation, owner replica and start time. Append immutable sequenced units of at most 256 KiB encoded, splitting before serialization limits. Timestamp stdin, stdout and stderr separately before forwarding. TTY output follows negotiated merged channels. For each forwarded connection store only port, open/close times and directional byte totals. Persist a final sequence manifest and end time before releasing the active reference. Missing units, failed writes or missing footer mean incomplete. Close on capture failure and persist the failure when storage recovers.
4. Watch by UID and poll live at least every five seconds with bounded timeouts. Enforce local expiry and a monotonic 15-second freshness deadline even if watches stall. Cancel both sockets on terminal state, lost verification or delegated isolation loss. Ordinary revision and bookkeeping changes do not cancel streams. Renew owner leases independently of evidence. After lease loss fence late writers and reconcile orphaned headers as incomplete. Keep ended indexes in separate immutable records, searchable by UID and index.
5. Protect against user deletion and early collection. After endedAt plus configured retention delete UID-scoped evidence, history and credential records before final request removal. Retry partial cleanup by UID. Coordinate namespace teardown with a namespace finalizer while retained data exists. Document the resulting deletion delay to operators.

## Delegation and debug environment

Private credential record stores only token digest, audience workload-access, request and requester UIDs, issued target UIDs and operations, and hard expiry initialApprovedAt + 8h. Intersect with live effective rights on each start. Live expiry may extend within that ceiling.

Each Node target stores UID and review basis. Local review requires operator-only Node label access.k8s.io/dedicated-to equal to namespace UID and a Running namespace Pod bound there. Protect label writes from tenants and kubelets. Recheck both before entry. Permanently invalidate local node scope on isolation loss and close its streams. Cluster approval can cover shared or empty hosts. Reconcile one protected debug Pod per request UID and Node UID with nodeName, hostPID, hostNetwork, privileged container, host root mount and no mounted service account token. Track Pod UID and admission condition. Reject lookalike Pods, unauthorized mutation, ephemeral containers, proxy and unrelated stream entry. Delete on removal once existing sessions drain, immediately on termination or isolation loss.
