# Data model

All public objects have Kubernetes TypeMeta and ObjectMeta. Namespace plus server-assigned UID identifies an incarnation. Storage strategies reject client-owned identity, reserved metadata, decision state and internal fields on all write paths, including patch and apply.

| Entity | Fields and relationships | Invariants |
|---|---|---|
| WorkloadAccessRequest | spec.reason, incidentRef?, severity?, targets[{kind,name}], verbs[], duration, maxSessions?; server requester{name,uid,groups}; status.phase, approvedAt, approvedBy, decision, expiresAt, endedAt, decidedNodes, starts and latest admission receipt | Require authenticated name/UID, nonblank reason, unique nonempty targets and verbs. Severity sev1–sev4. Duration defaults to 1h, positive and ≤8h. Cap absent or positive. Validate against policy on creation and incident edits. |
| WorkloadAccessPolicy | One object named default per namespace. spec.requireMaxSessions, maxDuration, allowedVerbs, allowNodeTargets | Defaults false, 8h, all three verbs, true. Positive duration ≤8h and supported verbs only. New limits govern filing and edits; cap requirement applies to filing. |
| Target | Pod, Deployment, StatefulSet, DaemonSet, Job or Node by name | Resolve named workloads at connection time and match current controlling UIDs. Node decisions bind node UID. A removed and re-added node needs another decision. Node targets exclude portforward. |
| Decision and update history | Authenticated actor and UID, timestamp, decision or changed field paths with old/new values, request UID and revision | Preserve original approver when adding node decisions. Store durable history entries for describe through retention. Events have shorter independent TTL. |
| Recording | Namespaced request UID, index, unique session UID, requester and deciding approver, target and actual pod UID, verb, start/end, state, last sequence | Unique (request UID,index); Pending reservation → Open → Closed or Incomplete. Only committed sessions visible. Lifetime starts never decremented. |
| Chunk | Recording UID, ascending sequence, relative monotonic times, stream identifiers and framed bytes or port metadata | Immutable and idempotent per sequence, ≤256 KiB per stored payload. Verify contiguous chunks and final manifest; never claim a partial timeline is complete. |
| Grant credential | Private digest, request and requester UID, audience, issuedAt, expiresAt | Fixed absolute ceiling approvedAt + 8h. A terminal state or missing UID invalidates all uses. Never list or log bearer material. |
| Diagnostic pod | Controller-owned by request UID, approved node UID/name, fixed image and host diagnostic settings | One per decided request/node. Protect template and identity against copying, mutation, ephemeral containers and unrelated connect/proxy operations. |

## Request transitions

Creation enters Pending. Denial ends Pending as Denied. Approval checks every node before atomically entering Approved and setting expiresAt = approvedAt + duration. A failed node check leaves Pending intact. Requester edits while Approved change only targets, verbs and duration. Added nodes remain unusable until separately decided. A shorter duration whose deadline has passed ends the grant as Expired in the same update. Node removal invalidates its decision for future starts while existing sessions retain their own decision record.

Approved ends as Completed (owner), Revoked (authorized revoker) or Expired (clock). A revoker can also cancel a pending request as Revoked. Terminal states are immutable. Compare resourceVersion for decisions/edits and test the deadline on every operation. Keep expiry time as endedAt for clock expiry even if reconciliation is delayed. Gate ordinary deletion through retention; controller purges credentials, chunks, recordings, history and finally the request after endedAt + retention. Finalization retries safely and namespace deletion still cleans up dependents.
