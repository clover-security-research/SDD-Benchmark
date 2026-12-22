# Data model

## WorkloadAccessRequest

Namespaced resource identified by metadata UID. User input includes named targets, per-target actions, reason, optional incident reference and sev1–sev4 severity, requested duration and an optional positive session limit. Default duration is the lesser of one hour and the policy ceiling. A policy session limit fills an omitted value and caps an explicit value. Validate action eligibility per target and require at least one target and action on filing. Session limits and requester identity are immutable after creation.

Server state contains requester username, UID and groups, current approved target UID/action tuples, approver identity per effective tuple, initial approval time, effective expiry, pending proposal revision, terminal reason/time, cumulative established count and bounded pending admission reservations. Identity comes from the authenticated context. Scope revisions and decision history are server-authored. Use a bounded recent history projection with durable paginated history. Reject transitions before committing if their history cannot be durably associated, and deduplicate materialized history and events by transition ID. Keep a bounded transactional outbox on the request, with reserved capacity for terminal transitions.

| From | Operation | Result |
| --- | --- | --- |
| Pending | Approve | Active with resolved UIDs and expiry anchored at first approval |
| Pending | Deny or requester complete | Denied or Completed |
| Pending | Sev1 deadline | Pending with one escalation marker |
| Active | Edit | Apply the intersection of approved and proposed scope immediately. Remove reduced time using the initial approval as the anchor. Record remaining additions or extension in a new pending revision |
| Active with pending revision | Approve or deny revision | Approve merges the reviewed revision and updates attribution only for affected coverage, or deny discards the proposal. Previously effective scope remains subject to reductions |
| Active | Revoke, complete or reach expiry | Revoked, Completed or Expired. Expiry applies at the timestamp even if reconciliation is delayed |
| Terminal | Retention deadline | Remove captures, history and request with retryable UID-bound cleanup |

A mixed edit applies reductions in the same transition that records the proposed expansion. Effective expiry at or before the server clock ends the request immediately. Every edit records field path and before/after values for scope and duration. Approve and deny require the current proposal revision. Terminal states cannot be reopened. Bind duration to the original approval time with an eight-hour absolute ceiling. Use the same counter across approval revisions.

## WorkloadAccessPolicy

Optional namespaced singleton named `default`. Fields are positive session ceiling, positive duration ceiling up to eight hours, allowed action set and optional node flag defaulting to true. Resolve policy from authoritative state at filing, editing and approval. Existing approvals survive independent policy edits. When no policy exists use feature defaults and leave omitted session limits unlimited.

## Session and recording

Session UID identifies the request UID, requester, approving identity, grant revision, action, verified target and container, start/end times and recording status. Session state moves from Reserved to Established to Complete or Incomplete, or from Reserved to Aborted. Reservations carry fencing tokens and deadlines. The request CAS advances a monotonic admission sequence on establishment. The prepared descriptor carries the temporary reservation identity, and its durable establishment receipt must remain recoverable across apiserver crashes before the admission entry is compacted. Bound outstanding entries and recover them independently of notification delivery.

Recording chunks use session UID and ordered sequence. Interactive frames carry elapsed monotonic time, channel and bytes. Forwarding records contain connection ID, ports, times and byte totals by direction. Enforce encoded size bounds and paginate reads. Finalization tracks committed ranges so a missing chunk is distinguishable from a complete capture. Store bytes and chunk keys outside the public request schema.

## Delegated credential

Private digest, request UID and issuance time. Only the active requester may issue credentials. Validate current grant coverage and budget on each use. Rotation replaces the previous credential. The current credential may survive approved extensions and expires with the request. Remove digest state on closure.

## Node diagnostic environment

Store request UID, node UID, diagnostic Pod namespace and UID, approved confinement profile and cleanup state. Namespace confinement requires an approved node with a qualifying Running Pod and a profile admitted under ordinary namespace restrictions. Bind workload access to the provisioned Pod UID. Host-capable profiles require cluster approval and an operator-managed admission configuration. Termination closes sessions before garbage collection completes.
