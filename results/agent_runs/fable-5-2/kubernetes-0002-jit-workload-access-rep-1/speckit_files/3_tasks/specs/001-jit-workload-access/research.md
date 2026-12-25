# Phase 0 Research: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions, so every open point was decided here. Each entry gives the
decision, why, and what was rejected. "R-n" numbers are referenced from the plan, data model and contracts.

Repository facts the decisions rest on (verified in this checkout):

- Tree version is 1.38 (`staging/src/k8s.io/component-base/version/base.go`); Go 1.27.
- Newest in-tree API group precedent: `lifecycle.k8s.io/v1alpha1` (`staging/src/k8s.io/api/lifecycle`,
  `pkg/apis/lifecycle`, `pkg/registry/lifecycle`, `pkg/controller/evictionrequest`, gated RBAC rules in
  `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`).
- Authorizer chain is built in `pkg/kubeapiserver/authorizer/config.go` (+ `reload.go`), modes listed in
  `pkg/kubeapiserver/authorizer/modes/modes.go`; authenticators in `pkg/kubeapiserver/authenticator/config.go`.
- `exec`/`attach`/`portforward` are `Connect` handlers in `pkg/registry/core/pod/rest/subresources.go` that
  proxy the upgraded connection to the kubelet; WebSocket clients already go through
  `k8s.io/apiserver/pkg/util/proxy` (`StreamTranslatorHandler`, `TunnelingHandler`), where the API server
  terminates the client protocol and re-originates SPDY to the kubelet.
- The generic handler chain (`DefaultBuildHandlerChain`) orders authentication → audit → impersonation →
  authorization; kube-apiserver already wraps `BuildHandlerChainFunc` in `pkg/controlplane/apiserver/aggregator.go`.
- No project constitution has been ratified (`.specify/memory/constitution.md` is the unfilled template).

---

## R-1 API surface: new group `access.k8s.io/v1alpha1`

**Decision**: Add a built-in API group `access.k8s.io`, version `v1alpha1`, with three served kinds:
`WorkloadAccessRequest` (namespaced), `WorkloadAccessPolicy` (namespaced, singleton named `default`),
`NodeAccessDelegation` (cluster-scoped); plus request/response kinds for subresources and one storage-only
kind for recording chunks (R-9). Follow the `lifecycle.k8s.io` layout end to end.

**Rationale**: The PRD names the object `WorkloadAccessRequest` and wants it built in. The group does not
exist yet (`access.k8s.io` appears nowhere in the tree). Alpha groups are off unless
`--runtime-config=access.k8s.io/v1alpha1=true`, which helps FR-063.

**Alternatives considered**: a CRD plus external controller (not "built in"; cannot enforce at session
open); adding to `authorization.k8s.io` (that group holds stateless review kinds only).

## R-2 Where access is granted: a `WorkloadAccess` authorization mode, last in the chain

**Decision**: Add authorization mode `WorkloadAccess` (`plugin/pkg/auth/authorizer/workloadaccess`). It
returns `Allow` only for `create`/`get` on core `pods/exec`, `pods/attach`, `pods/portforward`, when its
informer cache shows an active request of the caller covering that pod and access type in an opted-in
namespace; otherwise `NoOpinion`. It never returns `Deny` for ordinary users. Startup validation requires
`WorkloadAccess` to be the **last** configured authorizer.

Additional rules:

- It only answers for the in-flight request: attributes must equal the context's `RequestInfo` and user.
  A `SubjectAccessReview` evaluating someone's `pods/exec` therefore gets `NoOpinion`.
- It answers `Allow` only if the request context carries the decision holder of R-3; without it, `NoOpinion`.

**Rationale**: Adding an authorizer is the conventional "explicit operator action for the access-granting
step" (FR-064), it cannot remove access granted elsewhere (FR-024), and with the mode absent nothing changes
(FR-063). Being last makes "allowed by this mode" equivalent to "no standing access", which is what decides
whether a session is recorded and counted. Not answering SARs stops third parties that proxy `exec` under
their own credentials from treating a grant as standing permission and opening unrecorded sessions.

**Alternatives considered**:

- *Controller writes temporary Roles/RoleBindings.* Revocation and expiry depend on controller latency; a
  RoleBinding is not tied to recording, session limits or pinned target identity; a namespace admin can edit
  it. Rejected.
- *Admission plugin on `CONNECT`.* Admission can only reject; it cannot grant.
- *Allow SARs to see the grant.* Friendlier `kubectl auth can-i`, but creates a way around recording.
  `kubectl alpha access get` shows effective access instead.

## R-3 How the session handler learns that a session is a just-in-time session

**Decision**: kube-apiserver wraps `BuildHandlerChainFunc` to place an empty, mutable *decision holder* in
the request context for pod connect requests. When the `WorkloadAccess` authorizer allows, it writes the
candidate request references into the holder. `ExecREST`/`AttachREST`/`PortForwardREST.Connect` read it:

- holder empty → standing access, existing proxy path, byte-for-byte unchanged;
- holder set → the session broker path (R-4); there is no fallback to the unrecorded path;
- caller is a grant-credential identity and holder empty → refuse.

**Rationale**: The union authorizer short-circuits, so the handler cannot otherwise tell who allowed the
request. Getting this wrong in one direction gives an unrecorded session (FR-039), in the other it denies
standing access (FR-024). A holder written only on `Allow` by the last authorizer is exact in both.

**Alternatives considered**: re-running the chain "without WorkloadAccess" inside the handler (doubles
webhook authorizer calls, needs a second reloadable chain); reading back audit annotations (not an API);
treating every covered session as just-in-time (session limits would then deny users their standing access).

## R-4 Authoritative check and exact session accounting: one compare-and-swap per session

**Decision**: Before any stream is established, the session broker (`pkg/kubeapiserver/workloadaccess`)
performs a `GuaranteedUpdate` on the request object against etcd (quorum read, not the watch cache). Inside
the update function it re-checks everything against current state and, in the same write, registers the
session:

1. request exists, UID matches the candidate, phase `Active`, `now < grant.expirationTime`;
2. caller is the requester (username and recorded UID), or presents a listed credential whose hash matches (R-8);
3. access type and target are in the current grant; target identity is verified by live reads (R-6);
4. namespace is opted in (live read of the Namespace);
5. `sessionCounter < effective session limit` and `< 256` (hard cap per request);
6. recording capacity is available (R-9);
7. write: `sessionCounter++`, append session entry `{id = counter, user, target, type, authMethod,
   credentialID, apiServerID, startTime}`.

Any failure to read or write returns `503 ServiceUnavailable` with `Retry-After`; a failed check returns
`403` with the specific reason (FR-067). Only after the write succeeds does the broker dial the kubelet.
With several covering requests, candidates are tried in a fixed order (no session limit first, then earliest
activation, then name) and the session belongs to the first that registers.

**Rationale**: One etcd transaction gives all of FR-026 (limit exact under any concurrency and any number
of API servers — the loser of the CAS re-reads and sees the incremented counter), FR-029 (decision on
current state, refuse when it cannot be confirmed), FR-040 (durable registration before data) and FR-041
(the counter is the session ID, unique by construction, and names the recording). The authorizer's cache is
only a pre-filter; a stale `Allow` is caught here, a stale `NoOpinion` is a `403` the client retries.

**Alternatives considered**: counting from the informer cache after the session starts (the PRD mechanism;
D-5 rules it out); a separate `Session` object per session with a create-time quota check (needs a
cross-object transaction to be exact); a Lease per session slot (N objects per request, same result with
more parts).

## R-5 Request model: desired `spec`, approved `status.grant`, effective access = the grant

**Decision**:

- `spec` is what the requester asks for. Only the requester may update it (identity compared in the update
  strategy, FR-016). `spec.requester` is set by the server at create and is immutable (FR-002).
- `status.podGrant` / `status.nodeGrant` hold what has been approved: targets with pinned UIDs, access
  types, session limit, expiration. Access decisions read only the grants.
- A `spec` update that *reduces* access shrinks the grants in the same write (the main-resource update
  strategy computes `grant := grant ∩ newSpec` server-side). A removed target that is added again is an
  increase and needs approval.
- A `spec` update that *increases* access changes nothing in the grants; the difference `spec − grant` is
  the pending change, shown by `describe` (FR-021) and applied only by an approval of that generation.
- Approval carries the `metadata.generation` the approver reviewed; a mismatch is `409 Conflict` with the
  current content (FR-013).
- `expirationTime = activationTime + approved durationSeconds`, where `activationTime` is the first
  approval. Extending means raising `spec.durationSeconds` (≤ 28800 and ≤ policy), so the 8-hour cap from
  first approval holds by arithmetic (FR-020).
- Phases: `Pending → Active → Revoked | Expired`, `Pending → Denied | Expired`. Final phases are enforced in
  every strategy and subresource (FR-015). Expiry is evaluated from `expirationTime` at each use; the
  controller only records the phase. Pending requests expire after 24h.
- Denying a pending change on an `Active` request records the denial for that generation and leaves the
  grants untouched.

**Rationale**: Keeps one object (the PRD's shape) while making D-1 hold structurally: nothing the requester
can write reaches the fields that authorise.

**Alternatives considered**: a separate `WorkloadAccessGrant` object (cleaner separation, but two objects
to keep consistent and a second thing to explain; the single CAS of R-4 would span objects); effective
access computed as `grant ∩ spec` without shrinking the grant (remove-then-re-add would bypass FR-018).

## R-6 Target identity and workload coverage

**Decision**: Targets must exist when approved. The approval handler resolves each target and stores its
UID in the grant. At session open, a pod is covered when:

- pod target: pod name and UID equal the pinned ones;
- workload target: the pod's controller owner reference leads, by UID at every hop, to the pinned workload
  UID (`Pod → ReplicaSet → Deployment`, `Pod → StatefulSet | DaemonSet | Job`), **and** the pod's labels
  match the selector of each owner on the path;
- node target: the pod is the debugging pod recorded in `status.nodeEnvironments` (R-7).

The authorizer evaluates this from informers; the broker repeats it with live reads.

**Rationale**: UID pinning stops a later object of the same name from inheriting access (edge case "target
is replaced"). Owner reference plus selector is what the workload controllers themselves treat as
ownership; an owner reference alone is self-asserted by whoever wrote the pod (FR-027).

**Alternatives considered**: label selector only (labels are writable by anyone who can patch pods);
resolving the pod list at approval (would not cover pods created later, acceptance scenario 1.5).

## R-7 Node targets: delegation object, separate approval subresource, isolated debugging namespace

**Decision**:

- `NodeAccessDelegation` (cluster-scoped, written only by cluster-level identities; in no shipped
  namespaced role) states: these namespaces may request node targets for nodes matching this selector, and
  these users/groups may approve them. A node target is rejected at filing unless a delegation covers
  (namespace, node) (FR-031). `WorkloadAccessPolicy.allowNodeTargets: false` can switch it off, never on.
- Node targets are approved through a separate subresource `workloadaccessrequests/nodeapproval`. The
  handler accepts the caller only if (a) the caller is named, directly or by group, in a delegation covering
  (namespace, node), or (b) the caller is authorised for `create` on `workloadaccessrequests/nodeapproval`
  **cluster-wide** (authorizer check with empty namespace — a RoleBinding cannot satisfy it). The usual
  human and not-the-requester rules apply. `nodeapproval` is in no aggregated role; the shipped
  `workload-access-node-approver` ClusterRole can be bound only by someone who already holds it (RBAC
  escalation check), i.e. the operator.
- The debugging pod is created by the controller in a dedicated system namespace `kube-workload-access`,
  labelled `pod-security.kubernetes.io/enforce: privileged`. No shipped role grants anything there; requests
  cannot be filed there and it cannot be opted in. The pod spec is fixed by the controller (equivalent to
  `kubectl debug node` profile `general`, or `sysadmin` by operator flag): operator-configured image,
  `nodeName` pinned, host namespaces, host root at `/host`, no service-account token,
  `activeDeadlineSeconds` = remaining grant time. The requester reaches it with ordinary `kubectl exec -n
  kube-workload-access <pod>`; `kubectl alpha access shell` prints/does that.
- The controller deletes the pod when the request ends (FR-038); `activeDeadlineSeconds` stops it even if
  the controller is down.
- New sessions on a node target also require that a delegation still covers (namespace, node).

**Rationale**: D-3. Putting the pod in the team's namespace would let the namespace admin `exec` into it,
copy its spec, or delete it, and would need a pod-security exemption in that namespace. A system namespace
makes FR-036 structural (other requests cannot name the pod because pod targets are always in the request's
own namespace) and limits the privileged pod-security level to one namespace nobody else can write to
(FR-037), with no exemption for any identity.

**Alternatives considered**: PRD mechanism (namespace admin approves, controller identity exempt from pod
security) — rejected by D-3; RBAC `resourceNames` on nodes for delegation (cannot express a node pool that
changes); a namespace label to enable node targets (cannot say which nodes or who approves).

## R-8 Grant credential: opaque token, own identity, verified against the live request

**Decision**:

- `POST workloadaccessrequests/{name}/grantcredential`, requester only, request must be `Active`. Returns
  the token once. Format: `k8s-wag-v1.<base64url(namespace/name/requestUID/credentialID)>.<base64url(32
  random bytes)>`. The request stores `{id, issuedAt, sha256(secret)}`; at most 8 per request.
- A dedicated token authenticator (installed only when the feature gate is on and the `WorkloadAccess` mode
  is configured) handles only this prefix. It authenticates the token as
  `system:workload-access-grant:<namespace>:<request>` with group `system:workload-access-grants` and extra
  keys for request UID and credential ID — **not** as the requester.
- A companion authorizer, prepended to the chain, returns `Deny` for any action by that group other than
  `create`/`get` on `pods/exec|attach|portforward` (this includes `impersonate`, discovery and self-reviews
  that `system:authenticated` would otherwise allow). For the session routes it returns `NoOpinion`, and the
  `WorkloadAccess` authorizer allows only the credential's own request.
- The CAS of R-4 re-verifies the credential (still listed, hash matches, request active, target covered).
  The token has no expiry of its own; it follows the request, including approved extensions (FR-052).
- Sessions are marked `authMethod: GrantCredential` with the credential ID.

**Rationale**: D-4. Not being a JWT and having a unique prefix makes it unusable as any other credential
and vice versa (FR-053). Storing only a hash of a 256-bit random secret means readers of the request learn
nothing usable. A separate identity gives FR-050 without depending on what the requester's own roles allow.

**Alternatives considered**: JWT signed with the service-account key carrying its own scope (PRD mechanism;
outlives revocation, key shared with service-account tokens, external signers); authenticate as the
requester with a restricting extra (anything that forgets to check the extra is a bypass); token in a Secret
(readable by namespace admins).

**Known limitation**: the authenticator can only fail with `401`. Readiness is held until the feature's
informers have synced, and on a cache miss it performs one rate-limited live read, so "cannot confirm state"
normally surfaces as the `503` of R-4; the residual window returns `401`.

## R-9 Recording: API server terminates the stream, chunks in etcd, hard bounds

**Decision**:

- For just-in-time sessions the API server terminates the client stream and re-originates SPDY to the
  kubelet, as `StreamTranslatorHandler` already does, with a recorder between. No node component (FR-066).
  Alpha supports WebSocket clients (`v5.channel.k8s.io` for exec/attach, the tunnelled port-forward
  protocol); kubectl has defaulted to these since 1.31. A SPDY-only client gets a `400` saying so.
- Port-forward: the API server terminates the tunnelled SPDY connection on both sides and copies streams
  through counters; only open/close, port and byte counts are recorded.
- Format: asciicast v2 (JSON lines: header, then `[t, "o"|"i"|"e"|"r", data]`) for exec/attach; a JSON-lines
  metadata stream for port-forward. See [contracts/recording-format.md](./contracts/recording-format.md).
- Storage: chunk objects of a storage-only kind `SessionRecordingChunk` under
  `/registry/workloadaccessrecordingchunks/<ns>/<requestUID>/<sessionID>/<seq>`, written directly through
  `storage.Interface` by the recorder. No REST endpoint creates, updates or deletes chunks, so FR-047's
  "not modifiable" is structural. Being a storage resource, it can be encrypted at rest and moved to another
  etcd with `--etcd-servers-overrides`; both are recommended in the docs.
- Flush: every 256 KiB or 2 s. Data is forwarded to the user while it sits in a 1 MiB buffer; when the
  buffer is full the stream is back-pressured for at most 5 s, then the session is closed with
  `recording storage unavailable` and the session entry is marked `RecordingTruncated` (FR-042).
- Bounds (FR-043, D-8), kube-apiserver flags: per session 4 MiB, per namespace 64 MiB, cluster 512 MiB.
  The per-session bound is exact. Namespace and cluster usage are computed from session entries (closed
  sessions: actual bytes; open sessions: the full per-session bound reserved) at registration; across API
  servers this can overshoot by at most one per-session bound per concurrent registration.
- If an API server dies, its sessions die with it (it is the proxy). The controller sees the lost API
  server identity Lease and closes those session entries as `Interrupted`, recording incomplete.
- Reading: `GET workloadaccessrequests/{name}/recording?session=<id>`, gated by RBAC `get` on that
  subresource (FR-044). Chunks are deleted by the request's delete path.
- Deleting a request that has sessions before `endTime + retention` requires, in addition to `delete` on
  the request, cluster-wide `delete` on `workloadaccessrequests/recording` (checked in the handler with an
  empty namespace). The retention controller and the namespace controller get that rule; no shipped
  user-facing role does (FR-047, D-7).

**Rationale**: D-5, D-8. Recording at the API server is the only place that sees every session without
touching nodes. etcd is the only in-cluster store every API server shares; the bounds keep it safe.

**Alternatives considered**: API server local disk (not visible to other instances); a PVC or object store
(Beta candidate per spec); recording synchronously before forwarding each byte (violates G5); dropping
recording data under pressure (violates G4); SPDY client support in Alpha (a second server-side protocol
implementation in kube-apiserver; deferred).

**Risk**: `test/integration/etcd` expects every stored resource to be reachable through the API; the
storage-only kind needs an entry in that test's exemptions or seeding through a real session.

## R-10 Ending sessions within 30 seconds

**Decision**: Each API server's broker keeps a cancel function per open session and

- watches requests and namespaces through its informers and cancels on revoked / deleted / final phase /
  opt-in removed;
- arms a local timer for `expirationTime`, re-armed when an extension is approved;
- every 10 s confirms the request with a quorum read; if no confirmation has succeeded for 25 s it closes
  the session with `cannot confirm request state`.

Session end is written back to the session entry with retries. Changing targets, approving changes and the
periodic confirmation never touch a session that is still covered by an active request (FR-019).

**Rationale**: FR-028/SC-006 with a watch as the fast path and a bounded fallback when the watch is broken
or the instance is partitioned. Expiry needs no etcd round-trip.

**Alternatives considered**: watch only (a stalled watch would leave sessions open indefinitely); closing
from the controller (it is not in the data path).

## R-11 Who may approve: human, different person

**Decision**: `approval` and `nodeapproval` reject the caller when any holds: username empty or starting
with `system:`; member of `system:serviceaccounts`, `system:nodes` or `system:workload-access-grants`; not in
`system:authenticated`; username equals the requester's; UIDs are both non-empty and equal. Approver
username, UID and time come from the request context and the server clock (FR-011). Nothing in the system
approves on a timer; escalation only notifies (D-2).

**Rationale**: FR-009, FR-010, D-9. Usernames are always present, so the comparison never degrades to two
blanks. One person with two accounts is out of scope per the spec.

## R-12 Policy and limits are enforced in the registry, not in an admission plugin

**Decision**: Create/update strategies of `workloadaccessrequests` read the namespace opt-in label, the
namespace's `WorkloadAccessPolicy` and `NodeAccessDelegation`s through listers handed to the REST storage,
and reject violations with the rule named (FR-007, FR-057). Requests cannot be created in a namespace that
is not opted in. Cluster-wide limits are constants (8h, access-type set) in validation.

**Rationale**: An admission plugin can be left out of `--enable-admission-plugins`; registry checks cannot.
Policy is evaluated at write time, so slightly stale listers only affect which rule set a write is checked
against, never an access decision.

## R-13 Opt-in

**Decision**: Namespace label `access.k8s.io/workload-access: enabled`. Any other value or no label means
not opted in. No extra protection of the label: only identities that can update Namespaces can set it, and
the shipped `admin` role cannot.

**Alternatives considered**: a field on Namespace (core API change for an alpha feature); a cluster-scoped
list object (one more kind; labels are the pattern pod security already uses).

## R-14 Events, history, notifications, escalation

**Decision**: The API server appends an entry to a bounded `status.history` (64 entries, sequence-numbered)
in the same write as each transition (filed, changed with field-level diff, approved, denied, revoked,
completed). The controller (`pkg/controller/workloadaccess`) appends `Expired` and `Escalated`, emits an
Event for every history entry above `status.announcedSequence`, sends the same payload to the optional
notification receiver, and advances the marker. Receiver: KCM flag
`--workload-access-notification-kubeconfig` (kubeconfig format, like the audit webhook), bounded queue,
5 s timeout, failures only counted. `sev1` pending for 10 min → `Escalated` entry, repeated every 10 min.

**Rationale**: History written atomically with the change survives controller restarts and gives the diff
exactly; Events alone would be lost or coalesced. Delivery is at-least-once and off the request path
(FR-059).

## R-15 Audit and metrics

**Decision**: Lifecycle actions are ordinary API calls and are audited as such. The broker adds audit
annotations to the session's `pods/*` request (`access.k8s.io/request`, `request-uid`, `session-id`,
`approvers`, `auth-method`); the long-running request's `ResponseComplete` event is the session end
(FR-061). Docs recommend `Metadata` level for `grantcredential` and `recording`. Metrics (ALPHA): API
server `apiserver_workload_access_sessions_open`, `..._session_requests_total{access_type,auth_method,result}`,
`..._recording_bytes_total`; controller `workload_access_requests_total{outcome}`,
`workload_access_approval_duration_seconds`.

## R-16 Roles

**Decision**: Rules are added to `bootstrappolicy` only when the gate is on, so the fixtures are unchanged
with it off (FR-063). See [contracts/rbac-and-configuration.md](./contracts/rbac-and-configuration.md).
The requester and reviewer rules are also aggregated into `admin` (not `edit`): RBAC escalation prevention
otherwise stops a namespace admin from binding those roles to their team (G3). An admin who files a request
still cannot approve it.

`/status` is writable only by the controller role, and its strategy accepts only controller-owned fields
(phase to `Expired`, node environments, announced marker, interrupted sessions). Approvals, grants,
sessions and credentials are written only in-process by their subresources, so even a wildcard role cannot
forge them (FR-014).

## R-17 kubectl

**Decision**: `kubectl alpha access <request|get|describe|approve|deny|update|done|revoke|watch|replay|
credential|shell>`, registered only when `KUBECTL_WORKLOAD_ACCESS=true` (a `cmdutil.FeatureGate`).
`exec`/`attach`/`port-forward` are untouched (FR-023). Table and describe output for the new kinds are added
to `pkg/printers` and `kubectl/pkg/describe` so plain `kubectl get/describe` work too.

## R-18 Feature gate and version

**Decision**: Gate `WorkloadAccessRequests`, alpha, default off, introduced at 1.39 as the spec states. The
checkout is at 1.38; the change must land after the 1.39 development cycle opens, or the versioned gate
entry will fail `hack/verify-featuregates.sh`. With the gate off: the group's storage is not installed, the
authorization mode is rejected at startup, the authenticator and filter are absent, no roles, no controller,
no system namespace.

## R-19 Testing approach

**Decision**:

- Unit tests next to each package (validation, strategies, authorizer, authenticator, coverage resolver,
  recorder, controller sync).
- Integration tests in `test/integration/workloadaccess` with a real API server and etcd and a fake kubelet
  streaming endpoint: full lifecycle, every refusal path, self/non-human approval, stale approval, increase
  vs. reduction, credential restrictions, recording bounds, retention delete rule, and two API servers on
  one etcd for the session-limit race (SC-005) and revocation timing (SC-006).
- e2e in `test/e2e/auth/workload_access.go` tagged with the feature gate, for real kubelets, node debugging
  pods and replay.
- `make verify`, `make update` for all generated files.

## Open items carried forward (not blocking)

- The spec asks the PRD owners to confirm D-1 to D-9 before planning. Nobody was available; the plan
  implements the spec as written. Reversing D-1 to D-4 would change R-5, R-11/R-14, R-7 and R-8.
- Default recording bounds (4 MiB / 64 MiB / 512 MiB) are first guesses sized against etcd's default 2 GiB
  quota; they should be reviewed with sig-api-machinery.
