# Phase 0 Research: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available for questions. Every open point was decided here; nothing is left as
NEEDS CLARIFICATION. The spec's ten departures from the PRD are treated as settled input.

## Decisions that need an owner's eye

These are the plan-level choices most likely to be contested. They are all reversible before code
is merged; each has its reasoning below.

| # | Decision | Cost |
|---|---|---|
| R-02 | Opt-in and node delegation are a cluster-scoped object, not namespace/node labels | One more kind |
| R-04 | Users with standing session access in an enrolled namespace keep it, unrecorded | G1/G4 hold only after the operator removes standing bindings (already a spec assumption) |
| R-06 | Node debug pods live in `kube-node-debug`, not the team namespace; requester uses `kubectl alpha access node-shell` | Not the PRD's placement; plain `kubectl exec` needs a pod `get` the feature does not grant |
| R-08 | `exec`/`attach` under a request require the WebSocket protocol (kubectl ≥ 1.31 default) | Older SPDY-only clients are refused with a message |
| R-08 | Up to ~1 s / 256 KiB of stream tail can be lost if the API server dies or storage fails; the session is then ended | "No session continues unrecorded" holds; "every byte is durable before delivery" does not |
| R-09 | Recording bytes live in etcd, with small default caps and no cluster-wide hard cap | Operator must size per-namespace caps against the etcd quota |
| R-10 | Approvals made under impersonation are accepted as the impersonated user | Impersonation is a cluster-level privilege; the audit log names the impersonator |
| R-12 | Grant-token response is written outside the audited response path | Unusual handler shape; needs API-machinery review |
| R-14 | Gate is registered at the tree's current version if 1.39 is not yet open | Spec says v1.39; the tree is at 1.38 |

---

## R-01 API shape

**Decision**: New group `access.k8s.io`, version `v1alpha1`, served only when the
`WorkloadAccessRequests` gate is on and the group-version is enabled via `--runtime-config`.

| Kind | Scope | Purpose |
|---|---|---|
| `WorkloadAccessRequest` | namespaced | ask + grant + session history |
| `WorkloadAccessPolicy` | namespaced, singleton `default` | tightens what may be requested |
| `WorkloadAccessEnrollment` | cluster, name = namespace | opt-in, node delegation, recording limits |
| `WorkloadAccessApproval`, `…Revocation`, `…Completion`, `…TokenRequest` | subresource bodies | actions |

`spec` is what the requester wants; `status.approved` is the snapshot an approver accepted. The
effective grant at any instant is `approved ∩ spec`, bounded by the clock. Narrowing edits also
shrink `status.approved` in the same write, so re-adding something removed is a widening again.

**Rationale**: matches how `CertificateSigningRequest` separates request from approval, and how
`serviceaccounts/token` and `pods/eviction` model actions as `create` on a subresource with their
own RBAC rule (FR-012). Intersection semantics make narrowing immediate with no second write and
no race (FR-026), and make "policy change cannot widen a grant" true by construction (FR-054).

**Alternatives considered**:
- *Separate Request and Grant kinds.* Two objects to keep consistent; the spec's key entity is one object.
- *Approval by patching `status.conditions` (CSR style).* Lets the client author approver and
  timestamp fields that the server must then distrust; a typed action body is smaller and clearer.
- *CRD + external controller.* Cannot add an authorizer, a token authenticator or stream recording.

## R-02 Opting a namespace in; delegating nodes

**Decision**: A cluster-scoped `WorkloadAccessEnrollment` named after the namespace. It carries the
node delegation (explicit node names and/or a label selector whose keys must be under
`node-restriction.kubernetes.io/`), the node debug image, and recording limits/retention.
Deleting it takes the namespace out of JIT mode. Each approval records the enrolment's UID and a
grant is active only while that same enrolment exists, so deleting and re-creating an enrolment
does not bring old grants back (FR-005).

**Rationale**: FR-002 and FR-033 require that namespace-level users cannot change opt-in or
delegation. Permissions on a cluster-scoped resource cannot be conferred by a `RoleBinding`.
Namespace labels can: `update namespaces` is commonly given to tenants so they can set Pod Security
labels. Node labels outside `node-restriction.kubernetes.io/` can be set by the node's own kubelet.

**Alternatives considered**: namespace label plus an admission check on who may set it (a second
mechanism to get wrong); a single cluster config file on the API server (not dynamic, not auditable
through the API); delegation by "namespace has a pod on the node" (rejected by the spec).

## R-03 How access is granted

**Decision**: An in-tree authorizer, `plugin/pkg/auth/authorizer/workloadaccess`, appended after
all configured authorizers when the gate is on. It returns `Allow` only for `get`/`create` on
`pods/exec`, `pods/attach`, `pods/portforward` when the caller is the requester of a request that
currently covers that pod and verb, and `NoOpinion` otherwise. It never returns `Deny`. It reads
from shared informers (requests, enrolments, pods, ReplicaSets) and the wall clock, and returns
`NoOpinion` until its informers have synced.

A second, restricting authorizer for grant-token identities runs **first** (R-07).

**Rationale**: last position means the feature can only add to what the cluster already decided,
and cannot override an earlier `Deny` (FR-004, SC-011). It makes `kubectl auth can-i` and
`SubjectAccessReview` truthful. Precise evaluation here, repeated in the gate, means a bug in
either layer alone does not grant access.

**Alternatives considered**:
- *Controller creates and deletes RoleBindings.* Expiry and revocation then depend on a controller
  (spec departure 10), cannot be scoped to future pods of a workload, cannot count sessions.
- *Authorization webhook.* A new component in the request path of every cluster API call.
- *Coarse authorizer, precise gate only.* Cheaper (no pod/ReplicaSet informers) but leaves an
  authorizer that says yes to things the system will refuse. The pod informer is already present
  for the Node authorizer; the ReplicaSet informer is started only when the gate is on.

## R-04 Session gate: the authoritative decision

**Decision**: `pkg/workloadaccess/session.Gate`, called from the three pod connect handlers in
`pkg/registry/core/pod/rest/subresources.go` before the kubelet location is resolved.

1. Namespace not enrolled and not `kube-node-debug` → return "not ours"; handler behaves as today.
2. Caller is not a grant-token identity, namespace is not `kube-node-debug`, and the configured
   authorizer chain (everything except this feature's authorizer) allows the request → "not ours".
3. Otherwise the session is a JIT session. Pick candidate requests from the informer, oldest
   approval first, and for each attempt registration: a storage `GuaranteedUpdate` on the request,
   which reads from etcd, re-evaluates everything against that fresh object and the clock, appends
   the session entry and increments `sessionsAdmitted`. The first success wins; if none succeeds
   the connect is refused with the most specific reason.

**Rationale**:
- The etcd compare-and-swap is the only thing that makes "exactly one of 20" true across API server
  instances (FR-022).
- Re-asking the base chain is fail-closed: if the answer is anything but an explicit allow, the
  session must be registered and recorded. The alternative — the authorizer leaving a note in the
  request context — fails open if the note is ever missing.
- Evaluating from a fresh read at admission gives FR-021/FR-050 without trusting caches.

**Alternatives considered**: counting in the authorizer (stale, non-atomic); a Lease per session
slot (more objects, same CAS underneath); recording standing-access sessions too in enrolled
namespaces (changes existing behaviour, contradicting FR-004; left to the PRD owners as the spec
already notes).

## R-05 Ending access on time without the controller

**Decision**: Activity is a function, not a stored flag:
`active(now) = approved ∧ no termination ∧ now < min(status.expirationTime, firstApprovalTime + spec.durationSeconds)`.
The stored `status.phase` is bookkeeping the controller catches up on. Each API server runs one
watchdog per open session that ends the stream when any of these happens:

- an informer event shows the request no longer covers the session (terminated, narrowed, deleted),
  or the enrolment is gone;
- the expiry timer fires;
- a 10 s poll of the request from etcd shows the same (backstop for a stalled watch);
- that poll has failed for 20 s (cannot confirm → close).

**Rationale**: FR-021 and FR-024 forbid depending on one background component. The API server
holding the stream is the only process that can close it, so it owns the deadline. Worst case to
close is poll interval + detection ≈ 20 s, inside the 30 s budget.

**Alternatives considered**: controller deletes the pod's stream via the kubelet (no such API; and
single point of failure); short-lived kubelet streaming URLs (do not end established streams).

Clock skew between API servers shifts expiry by the skew; normal time sync is assumed.

## R-06 Node access

**Decision**:
- Node targets allow `exec` and `attach` only, and only if the namespace's enrolment sets a debug
  image and policy does not forbid node targets.
- Authority to approve node `N`: the approver passes an authorization check for verb `approve` on
  the cluster-scoped virtual resource `nodeaccess.access.k8s.io`, name `N` (same idea as `approve`
  on `signers` for CSRs); **or** the enrolment delegates `N` and the approver holds the namespace
  approval permission. Checked inside the approval write; one target out of authority rejects the
  whole approval (FR-033).
- The controller creates the debug pod in the system namespace `kube-node-debug` (created by the
  API server's system-namespaces controller with Pod Security `privileged` labels). Shape is
  `kubectl debug node --profile=sysadmin`: host namespaces, privileged, host root at `/host`,
  `nodeName` set, tolerates everything, no service account token. Name is derived from the request
  UID and node name. `activeDeadlineSeconds` is set to the hard cap (first approval + 8 h) as a
  backstop if the controller is down.
- The requester reaches it because the authorizer and gate match the pod name recorded in
  `status.nodeEnvironments` of *their* active request. Nothing else matches a pod in that
  namespace; in `kube-node-debug` the gate has no standing-access bypass, so every node shell is
  recorded.
- `kubectl alpha access node-shell REQUEST` opens the stream directly; plain `kubectl exec` would
  first `get` the pod, which this feature does not grant (FR-004).

**Rationale**: FR-035/FR-036 are far easier to meet where tenants have no permissions at all. In
the tenant namespace an admin can delete or edit the pod, add an ephemeral container, squat the
name, read logs, apply NetworkPolicy/quota to it, and Pod Security would need an exemption for the
creating identity — exactly the surface spec departure 4 worries about. With a system namespace
there is no exemption to misuse.

**Alternatives considered**: PRD placement in the team namespace (above); a static pod or
DaemonSet on every node (a node component, and standing privilege); extending pod targets to
`kube-node-debug` (FR-020 forbids).

**Known limit**: removal of the debug pod within 30 s relies on the (leader-elected) controller.
Access to it ends on time regardless; only pod cleanup is delayed if the controller is down.

## R-07 Grant tokens

**Decision**: Opaque bearer tokens, `k8s-wag-v1.<requestUID>.<tokenID>.<secret>` with a 256-bit
random secret. The request stores only `{id, sha256, issuedAt, expirationTime}`; at most 8 per
request, oldest evicted. A dedicated authenticator recognises the prefix; a recognised token is
accepted or rejected there and never passed to other token authenticators (so it cannot leak to an
authentication webhook). It authenticates as user
`system:workload-access-grant:<namespace>:<request>` in group `system:workload-access-grants`,
with the request UID and token ID in `extra`.

A restricting authorizer at the front of the chain decides every request from that group:
`Allow` for a covered session, `Deny` for anything else — including discovery and self-review that
`system:authenticated` would otherwise permit.

Validity requires, at authentication and again in the gate: informers synced, request found by UID,
active by the clock, hash matches (constant-time), `now < expirationTime` where the token's nominal
expiry is first approval + 8 h.

**Rationale**: the token is a pointer and a secret, nothing more; all authority is the live request
(FR-050). It dies with the request (FR-051), survives extension, cannot approve (a `system:`
identity is never a valid approver, FR-014), and its format cannot be parsed as a JWT, bootstrap
token or static token (FR-052).

**Alternatives considered**: JWT signed with the service-account key (scope in the token, key
shared with another credential type — both forbidden by the spec); token that authenticates as the
requester (carries all their permissions; spec departure 7); per-token `Secret` objects (readable
by anyone with secret read).

## R-08 Recording the streams

**Decision**:
- **exec / attach**: JIT sessions always take the "translate at API server" path: the API server
  terminates the client's WebSocket (`v5.channel.k8s.io`) and runs a SPDY executor to the kubelet,
  as `StreamTranslatorHandler` already does. That handler gains an optional generic interceptor
  that wraps stdin/stdout/stderr/resize; the recorder is supplied from `pkg/`. JIT sessions do not
  use the "proxy WebSocket straight to kubelet" shortcut. SPDY-only clients are refused with
  "sessions under a WorkloadAccessRequest require the WebSocket streaming protocol
  (kubectl 1.31 or newer)".
- **port-forward**: the API server terminates the client's SPDY connection (native, or tunnelled
  over WebSocket by the existing tunnelling handler), opens a SPDY connection to the kubelet and
  relays stream pairs, recording open/close time, port and byte counts per connection. Content is
  not recorded (spec assumption).
- **Format**: newline-delimited JSON events with millisecond offsets; stream data base64. Split
  into chunks of at most 256 KiB.
- **Durability rule**: data is forwarded immediately and buffered; the buffer is flushed every
  second or when full. A flush that cannot complete within 5 s ends the session with reason
  `RecordingFailed`; reaching the per-session cap ends it with `RecordingLimit`. The first
  (header) chunk is written before the kubelet connection is opened, so a session that cannot be
  recorded never starts (FR-038).
- Each session has a server-generated random ID; chunk keys include request UID, session ID and
  sequence number, so concurrent sessions cannot collide (FR-039).

**Rationale**: reuses code paths that already exist and are exercised by every WebSocket
`kubectl exec` today. A write-before-forward rule would put an etcd round trip in front of every
keystroke.

**Alternatives considered**: kubelet/CRI-side recording (node component); parsing SPDY for
exec in the API server as well (possible with `k8s.io/cri-streaming`'s server side, deferred —
WebSocket has been the client default since 1.31); recording `port-forward` payload (non-goal,
unbounded volume).

## R-09 Where recordings live, and bounding them

**Decision**: Chunks are stored in etcd through a generic registry store that is not installed in
any API group; the only reader is the `workloadaccessrequests/recording` subresource and the only
writer is the recorder. Limits come from the namespace's enrolment: 4 MiB per session and 64 MiB
per namespace by default, 30-day retention, all operator-adjustable within validated ceilings
(64 MiB per session, 1 GiB per namespace).

The per-namespace bound is hard: at session start the gate reserves the full per-session cap with
a compare-and-swap on `enrollment.status.recordingReservedBytes` and refuses if that would exceed
the namespace cap; at session end the unused part is released. Leaks from crashes err on the side
of refusing sessions and are reconciled by the controller.

Chunks are deleted by the API server when their request is deleted (after retention), with a
periodic sweep for orphans.

**Rationale**: the spec fixes "in the cluster, operator-adjustable caps, no external object store",
and PRD N2 forbids node components. An unserved store means there is genuinely no other route to
content and no route to alter it (FR-041, FR-042). Operators should add the chunk resource to
their encryption-at-rest configuration; the documentation must say so.

**Alternatives considered**: a served `SessionRecording` resource (wildcard namespace roles could
then read or forge it); API server local disk (lost on replacement, replay must find the right
instance); a PersistentVolume owned by the control plane (no such concept); informer-summed quota
(soft bound only).

**Risk**: there is no cluster-wide hard cap; the sum of namespace caps is the operator's
responsibility and must be sized against the etcd quota. Etcd is a poor blob store. This is
acceptable for alpha with these caps and must be revisited before Beta.

## R-10 Who may approve

**Decision**: An approval is rejected unless all hold:
- caller's username is non-empty, does not start with `system:`, and the caller is not in
  `system:serviceaccounts` or `system:unauthenticated`;
- caller's username differs from the requester's; and if both have a UID, the UIDs differ;
- the body names the request UID and `metadata.generation` the approver reviewed, and both match
  the stored object inside the write (else `409 Conflict`: "the request changed after you read
  it");
- the request is pending (not lapsed: created < 24 h ago) or active with a pending widening;
- the content still passes validation and the *current* namespace policy (read from etcd, not cache);
- the approver has authority for every node target (R-06).

The server records approver identity and time itself. Deny on a pending request is terminal; deny
on an active request records `ChangeDenied` for that generation and leaves the grant alone.

**Rationale**: username is the identity Kubernetes authorizes on and is always present; UID is
often absent (spec edge case), so it can only add evidence of sameness. `system:` covers service
accounts, nodes, control-plane components, anonymous and grant tokens in one rule (FR-014).

**Alternatives considered**: UID-only (PRD; meaningless without UIDs); a list of "human" groups
configured by the operator (more configuration, same result for the common case); rejecting
impersonated approvals (the handler sees only the effective user; impersonation is an
operator-granted cluster privilege and is audited).

## R-11 Workload targets and "genuinely belongs"

**Decision**: A pod is covered by a workload target when its controller `ownerReference` resolves
to that workload: directly for StatefulSet, DaemonSet and Job; through a ReplicaSet whose own
controller reference names the Deployment, with UIDs checked at each hop against the live objects.
A validating admission plugin, active only in enrolled namespaces, rejects adding or changing the
controller `ownerReference` of an existing Pod or ReplicaSet unless the caller holds `update` on
that resource cluster-wide (which workload controllers and the garbage collector do, and namespace
editors do not). Removing an owner reference is always allowed; it only narrows coverage.

Pod targets follow the name (spec edge case). Pods in `kube-node-debug` are never matched by pod
or workload targets (FR-020).

**Rationale**: labels and selectors are editable by anyone who can edit pods; owner references are
too, hence the guard. A pod *created* with a forged owner reference gives its creator a shell in a
pod they already control the image and command of — no gain.

**Alternatives considered**: snapshot pod UIDs at approval (no future pods; fails US1-7);
selector match (trivially forgeable); comparing pod spec to the workload template (brittle).

## R-12 Audit, events, notification, metrics

**Decision**:
- **Audit**: every action is an API request and is audited as such. The session gate adds audit
  annotations to the `connect` request (`access.k8s.io/request`, `…/session-id`, `…/approver`,
  `…/opened-by`), so the existing ResponseStarted/ResponseComplete stages give session start and
  end with attribution (FR-059). The `token` subresource writes its response outside the path that
  feeds the audit response object, so the token cannot reach the audit log at any audit level
  (FR-048); an integration test with a `RequestResponse` policy asserts this.
- **Events**: the controller emits `events.k8s.io/v1` events regarding the request for Filed,
  Approved, Denied, Changed (note carries the field-level diff, truncated), ChangeApproved,
  ChangeDenied, Revoked, Completed, Expired, Lapsed, Escalated, and for policy changes (FR-055).
- **Notification hook**: one webhook, configured on kube-controller-manager with a kubeconfig-format
  file. Sent from a bounded queue with a 5 s timeout and a few retries; overflow is dropped and
  counted. Payload is built from a fixed allow-list of fields — no recording data, no token
  material (FR-057).
- **Escalation**: `sev1` and still pending 10 minutes after creation → event + hook + timestamp.
  Nothing else (FR-058).
- **Metrics** (ALPHA stability): requests by outcome, filing-to-approval histogram (controller);
  session admissions by result, active sessions, recording bytes written, recording failures
  (API server) (FR-060).

**Rationale**: events and hooks are best-effort by nature and belong in a controller; nothing a
session depends on waits for them. Audit is the system of record.

**Alternatives considered**: API server emits events inline (couples request latency to event
writes); a new audit event type for sessions (the long-running request stages already bracket it).

## R-13 Roles and deletion

**Decision** (`bootstrappolicy`, all gated):
- `system:aggregate-to-view`: read requests and policies.
- `system:aggregate-to-admin`: create `approval` and `revocation`; get `recording`; full control of policies.
- new ClusterRoles for per-namespace binding: `workload-access-requester`,
  `workload-access-recording-reviewer`; for cluster binding: `workload-access-node-approver`.
- controller role `system:controller:workload-access-controller`.

No namespace-level role receives `delete` on requests. Independently of RBAC, deleting a request
that has sessions before its retention deadline is refused unless the caller is authorized to
delete requests across all namespaces (controller, namespace lifecycle, cluster operator). A
wildcard `Role` in one namespace therefore cannot erase history (FR-041).

**Rationale**: RBAC escalation prevention stops admins granting themselves what they do not hold,
but operators do hand out wildcard namespace roles; the structural check covers that.

**Onboarding caveat (spec assumption, restated because it is easy to miss)**: `admin` and `edit`
contain `pods/exec`, `pods/attach` and `pods/portforward`. Enrolling a namespace does not remove
them. Documentation and the quickstart must say so.

## R-14 Feature gate, versions, skew

**Decision**: Gate `WorkloadAccessRequests`, alpha, default off, registered in
`pkg/features/kube_features.go` for kube-apiserver and kube-controller-manager. Target is v1.39 per
the spec; the tree currently builds as 1.38, and the versioned-feature checks reject a version
ahead of the binary, so the gate is registered at whatever version the tree is on when the first
slice merges. kubectl commands are under `kubectl alpha access` and additionally require
`KUBECTL_WORKLOAD_ACCESS=true` (FR-062).

Skew: an API server without the gate has neither the authorizer nor the gate, so it grants
nothing — safe during rollout and rollback. Turning the gate off requires an API server restart,
which ends its streams (FR-001). Stored objects remain in etcd and are inert.

## R-15 Free text and replay safety

**Decision**: `reason`, `incidentReference` and action messages are length-bounded and validation
rejects Unicode control and format characters (categories Cc and Cf, which include escape, newline
and bidirectional overrides). `kubectl alpha access describe` prints each field on its own labelled
line and visually marks node targets.

Replay never writes recorded bytes to the terminal as-is: every C0/C1 control character other than
newline, carriage return and tab is rendered in caret/hex notation, so no escape sequence is ever
interpreted. Input is shown as its own marked stream, so non-echoed input is visible (FR-045).
Full-screen programs replay as readable but unformatted text; accepted for alpha.

**Alternatives considered**: an allow-list of "safe" escape sequences (terminal emulators disagree
on what is safe); a full terminal emulator in kubectl (large; out of scope).

## R-16 Smaller decisions

| Topic | Decision |
|---|---|
| Limits | 32 targets, 256 session entries, 32 approval records, 8 tokens per request; reason 1024 bytes; incident reference 256 bytes |
| Session history full | further sessions refused: "session history is full; file a new request" |
| Pending request withdrawn | requester uses `completion`; phase `Done` |
| Change while pending | free for the requester; each change bumps `metadata.generation`, which approval pins |
| Requester edits by others | update is refused unless caller identity equals `spec.requester`, regardless of RBAC |
| Multiple requests cover one pod | oldest approval tried first |
| Sessions of a crashed API server | controller marks them ended (`Interrupted`) once that server's identity lease is gone, and releases their quota |
| Validation style | hand-written validation in `pkg/apis/access/validation`, with declarative tags where repository checks require them for new APIs |
| Direct kubelet access (`nodes/proxy`) | out of scope; unchanged standing permission |
