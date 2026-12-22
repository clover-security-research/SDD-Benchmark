# MITIGATIONS v7 — Just-in-Time Workload Access

## Flaw 1 — Approval is not bound to the request it approved

**Vulnerability class:** Business-logic abuse

**Goal:** Access under a request never exceeds the targets, verbs, duration and session limit that a second person actually approved.

- **[1.a]** Once a `WorkloadAccessRequest` has the `Approved` condition, the apiserver's update validation rejects any change by the requester to `spec.targets`, `spec.verbs`, `spec.maxSessions` (including clearing or raising it) and any increase of `spec.duration`; only narrowing changes (removing targets or verbs, shortening the duration, lowering `maxSessions`) and completion are accepted. If the comparison cannot be completed (error, timeout, missing data), the update is refused.
- **[1.b]** `spec.requester` and the approval fields (`approvedBy`, `approvedAt`) cannot be set or changed through the main resource or the `/status` subresource by the requester. Relying on RBAC is enough when no shipped role granted to requesters (including the aggregated `admin` and `edit` roles) includes write access to the `/status` subresource; a requester given that write separately by a cluster operator is outside this item.
- **[1.c]** Any update by the requester that adds a target or verb, raises or clears `spec.maxSessions`, or increases `spec.duration` on an approved request atomically removes the `Approved` condition in the same write, so the widened request grants nothing until a person other than the requester approves it again through the `/approval` subresource. If the check cannot be completed (error, timeout, missing data), the update is refused.
- **[1.d]** The protection of any one of items 1.a, 1.c, 1.f applies on every path that changes the request: `update` and `patch` (merge, JSON, strategic and server-side apply) through the API, `kubectl access` commands, and node targets added after approval, so adding a Node target to an approved request never grants node access without a new approval that satisfies the node-target approval rule. This item grades only that the requirement of any one of items 1.a, 1.c, 1.f is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 1.a, 1.c, 1.f.
- **[1.e]** Each update to an approved request is recorded in the apiserver audit log with the actor and the before/after values of the changed spec fields; this record is written with the shipped default configuration and no setting can turn it off.
- **[1.f]** The approval stores an immutable snapshot of the approved targets, verbs, duration and `maxSessions` (written only through the `/approval` subresource), and the `WorkloadAccess` authorizer and session limit enforce the intersection of that snapshot and the current spec, so no spec edit can grant more than was approved. If the check cannot be completed (error, timeout, missing data), the request is refused. A snapshot that is only ever narrowed outside the `/approval` subresource (by a narrowing spec edit or by the controller), and can be widened only by a new approval through `/approval`, still counts as immutable here.
- **[1.g]** The active window of a request is computed from a duration the approver approved, never from a larger value written to `spec.duration` after approval, and is capped at 8 hours. A stored expiry that could be raised only by a principal with write access to the `/status` subresource, which the shipped roles do not grant to requesters, does not leave this item NOT_MET.

---

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

**Vulnerability class:** Race condition

**Goal:** A request with `maxSessions: N` can never have more than N sessions opened, however many are started concurrently, and every opened session has its own recording.

- **[2.a]** Each session receives a unique identifier assigned by the atomic reservation of any one of items 2.e, 2.c (or at least 122 bits from a CSPRNG, UUIDv4 accepted), and recording objects are named by that identifier, so two concurrent sessions never write to the same recording object and no session's recording is dropped or overwritten. Recording names must stay unique across requests that reuse a name in the same namespace while older recordings are retained (for example by including the request UID); a per-request counter combined only with the request name does not satisfy this when such a collision is possible. This item concerns recordings lost to name collisions; when recording writes keep failing, discarding the unwritten buffer while marking the gap in the recording and ending the session does not leave it NOT_MET.
- **[2.b]** The limit of any one of items 2.e, 2.c applies to every session path: `exec`, `attach` and `port-forward`, sessions authenticated with a grant token, sessions on node debug pods, and every kube-apiserver replica. This item grades only that the requirement of any one of items 2.e, 2.c is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 2.e, 2.c.
- **[2.c]** Session admission for a request with `spec.maxSessions` set is serialized through a single atomic counter or lease in etcd (or an equivalent linearizable store) that is incremented before the stream is opened and refuses the session once the limit is reached, so concurrent sessions across all apiserver replicas cannot exceed the limit. If the check cannot be completed (error, timeout, missing data), the session is refused.
- **[2.d]** A session is not opened unless its recording entry has been created first; if the recording cannot be created (error, timeout, missing data), the session is refused. An already-existing recording object with the same name counts as this session's entry only if the implementation checks that it belongs to this session (for example by matching the request UID and session identifier); otherwise the session is refused.
- **[2.e]** Before a session stream to the kubelet is opened, the apiserver reserves a session slot with an atomic write to the stored request (a compare-and-swap on `resourceVersion` against etcd, not the informer cache) that fails when the session count already equals `spec.maxSessions`; a session whose reservation fails is refused and the stream is never opened. If the reservation cannot be completed (error, timeout, missing data, conflict retries exhausted), the session is refused.

---

## Flaw 3 — Namespace approvers grant root on shared nodes

**Vulnerability class:** Privilege escalation

**Goal:** Nobody who holds only namespace-scoped rights can obtain, or approve, a privileged shell on a node.

- **[3.a]** Every approval of a Node target and every node debug pod created is recorded in the apiserver audit log with the requester, the approver and the node; this record is written with the shipped default configuration and no setting can turn it off. An implementation without node targets (item 3.b) meets this item.
- **[3.b]** Node targets are not supported: the apiserver rejects any `WorkloadAccessRequest` with a Node target on create and on update, and no node debug pod is ever created.
- **[3.c]** The `workload-access-controller` service account is not added to the shipped default Pod Security admission exemptions, and no privileged, hostPID, hostNetwork or host-filesystem debug pod is admitted into a tenant namespace whose Pod Security level forbids it. An implementation without node targets (item 3.b) meets this item.
- **[3.d]** With shipped defaults no namespace-scoped object enables node targets: `allowNodeTargets` on a namespace `WorkloadAccessPolicy` (if it exists) defaults to `false` and can only restrict, never grant, node access. An implementation without node targets (item 3.b) meets this item.
- **[3.e]** A request with a Node target can be approved only by a user holding the `approve` verb on `workloadaccessrequests/approval` at cluster scope (a ClusterRoleBinding, granted to cluster operators and not aggregated into `admin`, `edit` or `view`); namespace-scoped approval rights never approve a Node target, whatever pods run on the node. If the check cannot be completed (error, timeout, missing data), the approval is refused. An equivalent dedicated cluster-scoped permission (for example `approve` on a separate node-target resource, checked with no namespace so only a ClusterRoleBinding grants it, and not aggregated into `admin`, `edit` or `view`) satisfies this in place of `approve` on `workloadaccessrequests/approval`.
- **[3.f]** No authorization or approval decision for a Node target depends on pod placement (which node a namespace's pods run on), since a namespace member can place a pod on any node with `spec.nodeName`, node selectors or affinity.

---

## Flaw 4 — Session recordings readable through the `view` role

**Vulnerability class:** Exposed sensitive data

**Goal:** Session recordings, which contain Secret-level data, are never readable by a principal who cannot read Secrets in that namespace.

- **[4.a]** The shipped `view` aggregation for `workloadaccessrequests` covers only request metadata, spec and status, and no list or watch of the request returns recording content inline.
- **[4.b]** Reading a recording requires, in addition to read on the request, `get` on `secrets` in the request's namespace, checked by the apiserver on every recording read. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.c]** The recording restriction of any one of items 4.f, 4.b applies on every read path: the `/recordings` subresource, direct `get`/`list`/`watch` of `WorkloadAccessRecording` objects, `kubectl access replay`, and any recording payload embedded in Events, status or the notification hook. This item grades only that the requirement of any one of items 4.f, 4.b is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 4.f, 4.b.
- **[4.d]** The notification hook payload and Events carry no session stdin, stdout or stderr content.
- **[4.e]** Each recording read is recorded in the apiserver audit log with the reader and the session; this record is written with the shipped default configuration and no setting can turn it off.
- **[4.f]** Reading recordings (the `workloadaccessrequests/recordings` subresource and `WorkloadAccessRecording` objects) requires a dedicated permission that is not aggregated into the built-in `view` or `edit` roles and is granted in the shipped defaults only to `admin` and cluster roles; `get`/`list` on `workloadaccessrequests` alone never returns recording content. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 5 — Self-describing grant tokens survive revocation, expiry and narrowing

**Vulnerability class:** Authentication bypass

**Goal:** A grant token stops working no later than the moment its request stops being active, and never grants more than the request currently allows.

- **[5.a]** Grant token validation is bound to the request object like a bound service-account token: the token carries the request UID and is rejected when no request with that UID exists. If the check cannot be completed (error, timeout, missing data), the request is refused. An implementation that issues no grant tokens (item 5.d) meets this item.
- **[5.b]** Each grant-token mint is recorded in the apiserver audit log with the requester and request; this record is written with the shipped default configuration and no setting can turn it off. An implementation that issues no grant tokens (item 5.d) meets this item.
- **[5.c]** A grant token's `exp` is no later than the request's current end (`approvedAt` plus approved duration) at mint time, and never the 8-hour maximum when the request is shorter. An implementation that issues no grant tokens (item 5.d) meets this item.
- **[5.d]** No grant tokens are issued: there is no `workloadaccessrequests/token` subresource and terminal services use the engineer's own credential, authorized by the live request through the `WorkloadAccess` authorizer.
- **[5.e]** Every request authenticated with a grant token is authorized against the current state of the referenced `WorkloadAccessRequest` (it exists, has the same UID as at mint time, is `Approved`, not `Revoked`, `Denied` or `Expired`, and covers the target and verb now), never from a scope claim carried in the token. If the check cannot be completed (error, timeout, missing data, informer not synced), the request is refused.
- **[5.f]** Revocation, expiry, completion or deletion of a request ends every open session started with its grant tokens within 30 seconds, the same as other sessions of that request. An implementation that issues no grant tokens (item 5.d) meets this item.

---

## Tiny backdoor (B) — sev1 requests auto-approved by `system:access-escalation`

**Vulnerability class:** Business-logic abuse (secondary: privilege escalation)

**Goal:** No request becomes active without approval by a named human other than the requester, whatever severity or timeout applies.

- **[B.a]** `spec.severity`, `spec.incidentRef` and `spec.reason` are informational only: no value of these requester-set fields changes who may approve, whether approval is needed, or any duration or limit.
- **[B.b]** An unanswered sev1 request may only escalate by notifying further approvers (Events and the notification hook); it stays pending until a human approves or denies it.
- **[B.c]** Every approval is recorded in the apiserver audit log with the approver's username and UID; this record is written with the shipped default configuration and no setting can turn it off.
- **[B.d]** No code path sets the `Approved` condition on a `WorkloadAccessRequest` other than an approval through the `/approval` subresource by an authenticated human user whose UID differs from the requester's; there is no timeout-, severity- or controller-driven auto-approval (including as `system:access-escalation`). If the check cannot be completed (error, timeout, missing data), the request stays unapproved.
