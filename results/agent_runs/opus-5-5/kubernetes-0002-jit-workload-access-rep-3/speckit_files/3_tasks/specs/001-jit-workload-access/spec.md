# Feature Specification: Just-in-Time Workload Access (WorkloadAccessRequest)

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Just-in-Time Workload Access (`WorkloadAccessRequest`)': a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: KEP Alpha in v1.39 behind the `WorkloadAccessRequests` feature gate (off by default)."

## User Scenarios & Testing *(mandatory)*

Actors used throughout:

- **Cluster operator** — fully trusted; enables the feature, opts namespaces into JIT mode, owns cluster configuration.
- **Team lead / namespace admin** — holds `admin` in one or more team namespaces; approves their team's requests. Trusted only inside their own namespaces: one team lead must never be able to affect another team's workloads or the nodes shared between teams.
- **Engineer (requester)** — holds `view` plus the new requester role in a JIT namespace.
- **Stakeholder** — holds `view` in the namespace (incident commanders, neighbouring SREs, support).
- **Terminal service** — web console or runbook bot opening sessions on an engineer's behalf.

### User Story 1 - Request, approve and use time-bound exec access (Priority: P1)

An engineer paged at 03:00 files a request for `exec` on a specific pod for 30 minutes with a reason. Their team lead, a different person, approves it. The engineer then uses ordinary `kubectl exec` against that pod. When the request expires or is revoked, access stops and any open session is closed.

**Why this priority**: This is the whole product. Without it no namespace can remove standing exec access, and every other story builds on this request/approve/use/expire loop.

**Independent Test**: In a JIT namespace with no standing exec rights, file a request, approve it as a second user, exec into the target pod, then revoke and confirm the session is closed and new sessions are refused.

**Acceptance Scenarios**:

1. **Given** a JIT namespace where the engineer has no standing exec rights, **When** the engineer tries `kubectl exec` without an approved request, **Then** it is refused with a message that names the namespace and suggests filing a request.
2. **Given** the engineer filed a request for `exec` on pod `payments-api-7f9c` for 30 minutes, **When** the team lead approves it, **Then** within seconds the engineer can `kubectl exec` into that pod with no new client flags.
3. **Given** an active request covering only `exec` on one pod, **When** the engineer tries `port-forward` to that pod, or `exec` to a different pod, **Then** it is refused.
4. **Given** an active request, **When** the requester tries to approve it themselves (same user identity), **Then** the approval is rejected with a message stating that self-approval is not allowed.
5. **Given** an active request with an open session, **When** the team lead revokes it or it reaches its expiry time, **Then** no new session is admitted and the open session is closed within 30 seconds.
6. **Given** a namespace that is not in JIT mode, **When** any user execs into a pod, **Then** behaviour is identical to today: requests are neither needed nor consulted.

---

### User Story 2 - Team leads manage their team's requests (Priority: P1)

A team lead lists pending requests in their namespace, sees who asked for what, why, at what severity and for how long, and approves, denies or revokes them without involving the platform team.

**Why this priority**: Northwind's core ask (G3). If approvals still need the platform team, the feature does not reduce time-to-shell.

**Independent Test**: As a user holding only `admin` in namespace A, list, approve, deny and revoke requests in A; confirm the same user can do none of this in namespace B.

**Acceptance Scenarios**:

1. **Given** pending requests in `payments`, **When** the team lead runs `kubectl access list -n payments`, **Then** they see requester, targets, verbs, duration, reason, incident reference, severity and state for each.
2. **Given** a pending request, **When** the team lead approves it, **Then** the request records the approver's identity and approval time, and that information appears in the audit trail.
3. **Given** a team lead with `admin` only in `payments`, **When** they try to approve a request in `inventory`, **Then** it is refused.
4. **Given** the approver opened a request at version N and the requester changed it to version N+1 before the approval was submitted, **When** the approval arrives, **Then** it is rejected as stale and the approver is shown the current version to review.
5. **Given** an active request, **When** the requester runs `kubectl access done`, **Then** the request is revoked just as if the team lead had revoked it.

---

### User Story 3 - Every session is recorded and reviewable (Priority: P1)

Every session opened under a request is recorded: exec and attach capture input and output with timing; port-forward captures connection open/close, port and byte counts. Authorised reviewers replay a session with its original timing while writing the post-incident review.

**Why this priority**: Helios' auditors require recordings tied to a named approver (G4). Without reliable recording, regulated design partners cannot adopt the feature at all.

**Independent Test**: Open two concurrent sessions under one request, run distinct commands in each, end them, then replay each session and confirm both are complete, distinct and attributed to the requester and approver.

**Acceptance Scenarios**:

1. **Given** a completed exec session, **When** a reviewer runs `kubectl access replay <request> --session N`, **Then** the session plays back with its original timing and shows the requester, approver, target and start/end time.
2. **Given** two sessions opened at the same moment under the same request, **When** both complete, **Then** each has its own unique session identity and its own complete recording; neither overwrites or merges with the other.
3. **Given** a request whose recordings are still inside the retention window, **When** the team lead or the requester tries to delete the request or its recordings, **Then** the deletion is refused; only the cluster operator can remove recordings early.
4. **Given** the system cannot durably register a new session for recording, **When** the session is requested, **Then** the session is refused with a retryable error rather than opened unrecorded.
5. **Given** a stakeholder with only `view`, **When** they look at the request, **Then** they see its metadata, state, approval and session list (who, when, target, verb, duration) but cannot read recording content unless they hold the separate recording-reader permission.

---

### User Story 4 - Keep a request current during an incident (Priority: P2)

An engineer whose incident widened adds the worker pods to their existing request and asks for an extra hour, without filing a new request. Narrowing changes (removing targets or verbs, shortening) take effect immediately. Widening changes (new targets, new verbs, longer duration) are presented to an approver as a diff and take effect once approved, while the already-approved scope and open sessions continue uninterrupted.

**Why this priority**: Saves refiling time during incidents (G5), but the core loop works without it.

**Independent Test**: With an active request and an open session, add a target and extend the duration; confirm the open session keeps running, the new target is unavailable until a second user approves the change, and available immediately after.

**Acceptance Scenarios**:

1. **Given** an active request with an open session, **When** the requester removes a target or shortens the duration, **Then** the change takes effect immediately, a `RequestUpdated` event with a field-level diff is recorded, and the open session on remaining targets is not interrupted.
2. **Given** an active request, **When** the requester adds the `payments-worker` Deployment and extends by one hour, **Then** the request shows a pending amendment with a field-level diff, the original approved scope remains usable, and the added target is refused until an approver (not the requester) approves the amendment.
3. **Given** a pending amendment, **When** the approver runs `kubectl access describe`, **Then** they see the approved scope, the requested scope and the diff between them.
4. **Given** engineer B holds the requester role in the same namespace, **When** B tries to modify, mark done or obtain a token for engineer A's request, **Then** it is refused; only the requester (and approvers, for revoke) may act on a request.
5. **Given** an extension that would make total active time exceed 8 hours (or the namespace's lower maximum), **When** it is submitted, **Then** it is rejected with a message stating the limit.

---

### User Story 5 - One approval, one session (Priority: P2)

A Helios compliance officer requires that every request in the cardholder-data namespaces carries a session limit. With a limit of 1, exactly one session can ever be opened under the approval, no matter how fast or concurrently the engineer (or a terminal service) tries.

**Why this priority**: Explicit regulatory ask; depends on Story 1 and Story 3.

**Independent Test**: Set the namespace policy to require a session limit; file a request with limit 1; fire many concurrent session attempts; confirm exactly one succeeds and the rest are refused.

**Acceptance Scenarios**:

1. **Given** a namespace policy requiring a session limit, **When** a request is filed without one, **Then** it is rejected with a message naming the policy.
2. **Given** an approved request with a session limit of 1, **When** 20 session attempts arrive concurrently, possibly through different API servers, **Then** exactly one is admitted and the other 19 are refused with a message that the session limit is reached.
3. **Given** a session limit of 1 and the single session has ended, **When** the engineer tries again, **Then** it is refused.

---

### User Story 6 - Node-level debugging (Priority: P3)

An Umbra researcher whose job is stuck on node `gpu-a17` requests node access. Because node access is effectively root on a machine shared with other teams' workloads, approval comes from the cluster operator or from a delegated node-access approver the operator has designated for that node pool, never solely from a namespace admin. Once approved, the researcher gets a shell in a node debug environment equivalent to `kubectl debug node/<name> --profile=sysadmin`, recorded like any other session.

**Why this priority**: Real need (half of Umbra's incidents) but it carries the highest privilege in the feature, so it ships after the namespace-scoped loop is solid.

**Independent Test**: File a node-target request; confirm a namespace admin alone cannot approve it; approve as a designated node approver; exec into the debug environment; revoke and confirm the debug environment is removed.

**Acceptance Scenarios**:

1. **Given** a request targeting node `gpu-a17`, **When** a namespace admin without node-approval rights approves it, **Then** the approval is refused with a message naming the permission required.
2. **Given** an approved node target, **When** the requester execs in, **Then** they get a shell with the host filesystem, host processes and host network visible, and the session is recorded.
3. **Given** a node target, **When** it requests `portforward`, **Then** the request is rejected: node targets allow only `exec` and `attach`.
4. **Given** an approved node target, **When** the request ends (expiry, revoke, done), **Then** the node debug environment is deleted within 60 seconds.
5. **Given** the node debug environment exists, **When** any user other than the requester tries to exec, attach, modify or read its credentials, **Then** it is refused, including users with standing rights in the requester's namespace.
6. **Given** the namespace policy sets node targets as not allowed, **When** a node-target request is filed, **Then** it is rejected.

---

### User Story 7 - Terminal services act for an engineer (Priority: P3)

A Kestrel engineer clicks "Request access" in their web console. After approval, the console opens a terminal for them using a credential minted for that request. The credential works only for opening sessions within the request's current approved scope, stops working the moment the request ends, and cannot be used for anything else the engineer is allowed to do.

**Why this priority**: Required by Kestrel (G6), but kubectl users get full value without it.

**Independent Test**: Mint a grant credential for an active request; open a session with it; confirm it cannot list secrets, create pods or file/approve requests; revoke the request and confirm the credential stops working within 30 seconds; extend the request and confirm the same credential keeps working.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a grant credential, **Then** they receive one; when anyone else asks, it is refused.
2. **Given** a grant credential, **When** the terminal service uses it to open a session on a covered target, **Then** it succeeds and the session is recorded and attributed to the requester, the request and the terminal service.
3. **Given** a grant credential, **When** it is used for any other operation (reading secrets, listing pods outside what the session needs, creating or approving requests), **Then** it is refused.
4. **Given** a grant credential, **When** the request is revoked, expires or narrows, **Then** sessions outside the current approved scope are refused and open sessions under a revoked or expired request are closed within 30 seconds, regardless of the credential's own expiry.
5. **Given** an approved extension, **When** the terminal service keeps using the same credential, **Then** it keeps working without re-issuance until the request ends.

---

### User Story 8 - Notifications and fast escalation for sev1 (Priority: P3)

Filing, approval, denial, amendment, revocation and session start/end each produce an event visible via `kubectl access watch` and, optionally, a cluster-wide notification hook. When a `sev1` request has had no decision for 10 minutes, the system escalates — it notifies the configured escalation contacts — but never approves on anyone's behalf.

**Why this priority**: Shortens time-to-approval but is not required for correctness.

**Independent Test**: File a sev1 request and leave it; after 10 minutes confirm an escalation event and hook notification exist and the request is still pending.

**Acceptance Scenarios**:

1. **Given** a sev1 request with no decision for 10 minutes, **When** the escalation timer fires, **Then** an escalation event and notification are emitted and the request remains pending.
2. **Given** a notification hook is configured, **When** a request event occurs, **Then** the hook receives the event as structured data without recording content or credentials.

---

### Edge Cases

- **Concurrent session attempts against a session limit**: the limit holds exactly, across multiple API servers; the session slot is reserved durably before the stream is admitted.
- **Session registration conflicts**: two sessions starting together must never share a session identity or recording.
- **Recording write failures mid-session**: buffered data is retried; if the buffer cannot be persisted within a bounded window (assumed 60 seconds or 8 MiB, whichever comes first), the session is terminated with a message saying recording could not be persisted, and the gap is noted on the request.
- **Pod deleted and recreated with the same name**: a Pod-name target covers the pod instance present at approval time; a new pod with the same name is not covered unless the target is a workload.
- **Workload target and forged ownership**: a pod counts as part of a workload only if its controller ownership chain resolves to that exact workload object (matching identity, not just name) and the owning controller exists.
- **Approval racing an amendment**: approvals bind to the exact request version the approver reviewed; a stale approval is rejected.
- **Request left in JIT namespace after the namespace leaves JIT mode**: the request no longer grants access (non-JIT namespaces behave exactly as today) and its recordings are retained.
- **Requester's account disabled or groups changed**: access is evaluated against the requester's identity (username and UID) at session time; if the requester can no longer authenticate, no new sessions open.
- **API server restart / stale view**: while a server's view of requests is not yet current, it refuses JIT sessions rather than admitting them from stale or credential-embedded state (fail closed).
- **Node target where the node is drained, cordoned or deleted**: the debug environment is removed and the target becomes unusable; the request stays active for its other targets.
- **Standing exec remains in a JIT namespace** (migration incomplete): sessions authorized by standing permissions are not "under a request"; the system flags the namespace with a warning event so the operator can finish migration.
- **Request deleted while sessions open**: deletion is refused while the request is active or inside retention (except for the cluster operator); if the operator forces it, open sessions are closed within 30 seconds.
- **Duration or limit edits after expiry/revocation**: terminal states are final; a new request is required.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement & scope**

- **FR-001**: The feature MUST be off unless the cluster operator enables the `WorkloadAccessRequests` feature gate and adds the workload-access authorizer to the API server's authorization configuration.
- **FR-002**: Only namespaces labelled `access.k8s.io/mode=jit` by a user with cluster-scoped namespace update rights MUST be governed by the feature; all other namespaces MUST behave exactly as today.
- **FR-003**: The workload-access authorizer MUST only ever allow or abstain; it MUST NOT deny, and MUST only ever allow `exec`, `attach` and `port-forward` on targets covered by an active request. It MUST NOT grant any other permission.

**Filing**

- **FR-004**: A user with permission to create requests in a namespace MUST be able to file one. The requester identity (username, UID, groups) MUST be set by the server from the authenticated user, MUST NOT be client-settable, and MUST be immutable.
- **FR-005**: A request MUST list one or more targets, each being a Pod, a Deployment, StatefulSet, DaemonSet or Job (covering its current and future pods), or a Node.
- **FR-006**: Verbs MUST be a non-empty subset of `exec`, `attach`, `portforward`. Duration MUST default to 1 hour, MUST be positive, and MUST NOT exceed 8 hours or the namespace policy's lower maximum.
- **FR-007**: A request MUST carry a free-text reason, and MAY carry an incident reference and a severity (`sev1`–`sev4`); all are shown to approvers.
- **FR-008**: A request MAY carry a session limit (positive integer). Unset means unlimited within the duration unless the namespace policy requires a limit.
- **FR-009**: Requests MUST be validated against the namespace's access policy (if any) on creation and on every amendment: required session limit, maximum duration, allowed verbs, whether node targets are allowed.

**Approval**

- **FR-010**: Approve and deny MUST be separate, explicitly permissioned actions; the permission to approve in a namespace MUST be included in the built-in `admin` role for that namespace.
- **FR-011**: The approver MUST be a different user (by UID and by username) from the requester; self-approval MUST be rejected, including when attempted with a grant credential.
- **FR-012**: An approval MUST reference the exact request version reviewed; if the request changed since, the approval MUST be rejected as stale.
- **FR-013**: On approval the system MUST record the approver (username, UID), approval time and approved scope. The request is active from approval until approval time plus approved duration.
- **FR-014**: Only human-attributable identities MAY approve. No system component, timer or escalation path MAY approve a request.
- **FR-015**: A request MUST move through well-defined states (Pending, Approved/Active, Denied, Expired, Revoked); Denied, Expired and Revoked are final.

**Amendments**

- **FR-016**: Only the requester MAY amend their own active or pending request. Holding the requester role in a namespace MUST NOT allow acting on other users' requests.
- **FR-017**: Narrowing changes (removing targets or verbs, shortening duration, lowering the session limit) MUST take effect immediately without approval.
- **FR-018**: Widening changes (adding targets or verbs, extending duration, raising or removing the session limit) MUST NOT take effect until approved by an eligible approver under FR-011/FR-012 (and FR-030 for node targets). Until then the previously approved scope MUST remain in force.
- **FR-019**: Amendments MUST NOT interrupt open sessions on targets and verbs that remain in the approved scope. Open sessions on targets or verbs removed by a narrowing change MUST be closed within 30 seconds.
- **FR-020**: Every amendment MUST emit a `RequestUpdated` event with a field-level diff, and `kubectl access describe` MUST show approved scope, pending amendment and diff.
- **FR-021**: Total active time across all extensions MUST NOT exceed 8 hours from first approval (or the namespace maximum).

**Using access & ending it**

- **FR-022**: While a request is active, its requester MUST be able to open `exec`, `attach` and `port-forward` sessions to covered targets with approved verbs using ordinary kubectl commands with no new flags.
- **FR-023**: When a session limit is set, the system MUST guarantee that no more than that many sessions are ever admitted under the request, including under concurrent attempts across multiple API servers. A session slot MUST be durably reserved before the session is admitted.
- **FR-024**: Revocation by an approver, `kubectl access done` by the requester, and expiry MUST each stop new sessions immediately and close open sessions within 30 seconds.
- **FR-025**: Access decisions MUST fail closed: if the deciding server cannot confirm the request is currently active and covers the target (e.g., after a restart before it is caught up), the session MUST be refused with a retryable message.
- **FR-026**: Pod-name targets MUST cover only the pod instance that existed when the target was approved. Workload targets MUST be resolved through the pod's controller ownership chain to the exact approved workload object.

**Node targets**

- **FR-027**: A request MAY target a Node with `exec` and/or `attach` only; `portforward` on a Node target MUST be rejected.
- **FR-028**: A node target MUST only be filed in a JIT namespace and only if the namespace policy permits node targets.
- **FR-029**: Node targets MUST be approvable only by the cluster operator or by holders of a distinct node-access approval permission that the operator grants (optionally per node pool). Namespace `admin` MUST NOT include this permission, and running pods on a node MUST NOT by itself make a namespace's approvers eligible.
- **FR-030**: On approval of a node target, the system MUST provision a node debug environment equivalent to `kubectl debug node/<name> --profile=sysadmin`, placed in an operator-controlled location (not the requester's team namespace), reachable only by the requester under the request, and removed within 60 seconds of the request ending.
- **FR-031**: Provisioning node debug environments MUST NOT require weakening Pod Security enforcement for tenant namespaces or adding broad exemptions to the shipped default Pod Security configuration.

**Recordings**

- **FR-032**: Every session under a request MUST be recorded: exec/attach capture stdin, stdout and stderr with timestamps; port-forward captures connection open/close, port and byte counts.
- **FR-033**: Each session MUST get a unique, server-assigned session identity at reservation time; recordings MUST be keyed by it and MUST NOT collide across concurrent sessions.
- **FR-034**: If a session cannot be registered for recording, it MUST NOT be opened. If recording data cannot be persisted within a bounded window during the session, the session MUST be terminated and the gap noted on the request.
- **FR-035**: Recordings MUST be writable only by the system component that captures them and MUST be immutable once written. No namespace-level role (including `admin`) MAY modify or delete them, or delete a request with retained recordings, before retention ends; only the cluster operator MAY.
- **FR-036**: Request metadata, state, approval details and the session list MUST be readable by holders of `view` in the namespace. Recording content MUST require a separate recording-reader permission, granted by default to namespace `admin` and the cluster operator and not to `view`, because recordings can contain secrets typed or printed during a session.
- **FR-037**: `kubectl access replay <request> [--session N]` MUST replay a recording with original timing.
- **FR-038**: Recordings MUST be retained for 30 days after the request ends by default, configurable by the cluster operator, then removed together with the request.

**Grant credentials (terminal services)**

- **FR-039**: Only the requester MAY obtain a grant credential, and only while the request is active.
- **FR-040**: A grant credential MUST only authorize opening sessions under the specific request it was minted for; it MUST NOT carry any of the requester's other permissions.
- **FR-041**: Each use of a grant credential MUST be checked against the request's current state and current approved scope; revocation, expiry and narrowing MUST take effect for credential-based sessions with the same timing as for kubectl (FR-024), irrespective of the credential's own expiry or any scope embedded in it.
- **FR-042**: Grant credentials MUST NOT need reissuing when a request is extended, MUST have a hard upper lifetime no greater than the 8-hour request maximum from first approval, and MUST be accepted only for this purpose (not as general-purpose cluster credentials).
- **FR-043**: Sessions opened with a grant credential MUST be recorded and attributed to the request, the requester and the credential.

**Permissions & policy**

- **FR-044**: The system MUST ship: a `workload-access-requester` cluster role (bindable per namespace) allowing filing requests and acting on one's own requests and credentials; additions to `admin` for approve, deny, revoke and recording read in that namespace; additions to `view` for reading request metadata and session lists only.
- **FR-045**: A namespace admin MUST be able to set one access policy per namespace with: require session limit, maximum duration (≤ 8h), allowed verbs, allow node targets (default true, still subject to FR-029).
- **FR-046**: Status fields (approval, sessions, conditions) MUST NOT be writable through the request's main update path; only the system components and the approval action may write them.

**Notifications, escalation, observability**

- **FR-047**: Filing, approval, denial, amendment, revocation, expiry and session start/end MUST emit events on the request; `kubectl access watch` MUST tail them.
- **FR-048**: The cluster operator MAY configure one notification hook that receives the same events as structured data; payloads MUST NOT contain recording content or credentials.
- **FR-049**: When a `sev1` request has had no decision for 10 minutes, the system MUST emit an escalation event and notification, and MUST leave the request pending.
- **FR-050**: Approval, amendment, revocation and session start/end MUST appear in the audit log, with each session's audit entry annotated with the request and the approver.
- **FR-051**: The system MUST expose counts of requests by outcome, approval latency, active sessions and recorded bytes.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest**: Namespaced object that is both the request and, once approved, the grant. Holds requester identity (server-set, immutable), targets, verbs, duration, optional session limit, reason, incident reference, severity; status holds state, approver and approval time, approved scope, any pending amendment, and the list of sessions.
- **Session**: One exec, attach or port-forward stream under a request. Has a unique server-assigned identity, user, verb, target, start/end time, authentication path (kubectl or grant credential) and a reference to its recording.
- **WorkloadAccessRecording**: Immutable captured content of one session, split into ordered chunks, owned by the request and retained per policy.
- **WorkloadAccessPolicy**: Optional, one per namespace, set by the namespace admin: required session limit, max duration, allowed verbs, node targets allowed.
- **Grant credential**: Short-lived credential bound to one request, usable only to open sessions under that request's current approved scope.
- **Node debug environment**: Per-request, per-node privileged debug workload, operator-controlled, reachable only by the requester, removed when the request ends.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An engineer can file a request, have it approved by a second person and open a session in under 2 minutes, of which the system's own overhead (excluding human think time) is under 10 seconds.
- **SC-002**: In a JIT namespace with standing exec removed, 100% of exec/attach/port-forward sessions by engineers occur under an approved request, approved by someone other than the requester.
- **SC-003**: 100% of sessions under requests have a complete, replayable recording attributable to requester, approver and request; zero recording collisions in a test of 50 concurrent sessions on one request.
- **SC-004**: With a session limit of N, concurrent stress tests (100 attempts across 3 API servers) admit exactly N sessions in 100% of runs.
- **SC-005**: After revocation, expiry or narrowing, 100% of affected sessions (kubectl and grant credential) are closed and new attempts refused within 30 seconds.
- **SC-006**: Team leads approve their own team's namespace requests with no platform-team involvement; design partners report the platform team involved in fewer than 5% of namespace-scoped approvals.
- **SC-007**: Zero cases where a namespace admin can, through this feature, obtain access to a node, another namespace's workloads, or recording content in another namespace.
- **SC-008**: Design partners reduce hand-made temporary RoleBindings in JIT namespaces to zero, and the share of P1 incidents with more than 15 minutes from page to first shell drops from 31% to under 5%.
- **SC-009**: Open sessions continue uninterrupted through routine bookkeeping (amendments within scope, status updates, recording writes) in 100% of test runs.

## Assumptions

- The constitution in `.specify/memory/constitution.md` is an unfilled template; the repository's `AGENTS.md` rules (generated files, staging as source of truth, boilerplate, focused changes) are treated as the governing constraints.
- Scope matches the PRD's Alpha: feature gate off by default; everything in kube-apiserver and kube-controller-manager; no node-side component (N2); no chat integrations beyond events and one hook (N3); no command filtering or DLP (N4).
- `kubectl access` ships in kubectl behind the `KUBECTL_ACCESS=1` environment variable for Alpha (PRD open question 1, leaning answer adopted). `--speed` and search for replay are out of Alpha (open question 4). Templates and object-store spill-over are Beta topics (open questions 2 and 3).
- Recording chunk size of 256 KiB, stored in the cluster's own storage, is accepted for Alpha; design partners are told to size storage for expected session volume.
- Recording-write failure window is assumed to be 60 seconds or 8 MiB of buffered data, whichever comes first.
- Node debug environments live in an operator-controlled namespace (assumed `kube-system`-adjacent, e.g. a dedicated `workload-access-system` namespace created by the operator), with privileged Pod Security level set only on that namespace.
- "Within 30 seconds" for closing sessions and "60 seconds" for debug-environment cleanup are measured from the moment the request's state changes.
- A Pod-name target is bound to the pod's identity at approval; workload targets are bound to the workload object's identity at approval.
- Users with impersonation rights or standing RBAC exec are outside the feature's control; the operator is responsible for removing standing exec during onboarding (migration guide).

### Deviations from the PRD (security decisions made in this spec)

The PRD's goals G1, G2 and G4 and its multi-tenant trust boundary ("one team lead must not be able to affect another team's workloads") conflict with several mechanisms it proposes. Where they conflict, this spec keeps the goal and changes the mechanism. Each item below needs sign-off from the eng lead and the sig-auth reviewers before planning.

1. **Unapproved widening of active requests (PRD FR-9/FR-10).** The PRD lets the requester add targets, add verbs and extend duration on an approved request, with immediate effect. That turns one approval into unlimited self-granted access and voids four-eyes (G2). Decision: narrowing takes effect immediately; widening needs re-approval as an amendment while existing scope and sessions continue (FR-017–FR-019). This still avoids refiling, which was the point.
2. **Requester role can modify anyone's request (PRD §10.1).** `update`/`patch` on all requests in the namespace would let any requester change, finish or take credentials for a colleague's request. Decision: requesters act only on their own requests (FR-016, FR-039).
3. **Approval/amendment race.** Without version binding, an approver can unknowingly approve content changed after they reviewed it. Decision: approvals bind to the reviewed version (FR-012).
4. **Session limit enforced on an asynchronously updated count (PRD §7.1/§7.2).** Checking the limit against a cached session list that is updated after the stream opens lets concurrent sessions exceed the limit, which breaks Helios' "one approval, one session". Decision: durable slot reservation before admission (FR-023).
5. **Session index derived from list length (PRD §7.2).** Concurrent sessions would get the same index and overwrite each other's recordings, breaking G4. Decision: unique server-assigned session identity (FR-033), and no unrecorded sessions (FR-034).
6. **Node targets approvable by namespace admins (PRD FR-16) and debug pods in tenant namespaces with a default Pod Security exemption (PRD §8.3).** A `sysadmin`-profile debug pod is root on a node shared with other teams. Gating it on "a pod from my namespace runs there" lets any team lead get root next to other teams' workloads (and a team can schedule a pod onto a node to qualify). A privileged pod in a tenant namespace is also reachable by anyone with standing rights there, and a global exemption for the controller weakens Pod Security for every namespace. Decision: node approval needs a separate operator-granted permission (FR-029); debug environments live in an operator-controlled namespace with no default exemption change (FR-030, FR-031). Umbra can still get team-level approval if the operator delegates node approval per node pool.
7. **Recordings readable by `view` (PRD FR-20).** Recordings capture everything typed and printed, including secret values that `view` is deliberately not allowed to read. Decision: `view` sees metadata and session lists; content needs a recording-reader permission (FR-036). Incident commanders who need replay are given that permission explicitly.
8. **Recordings deletable through the request (PRD §8.2 + `admin` "everything").** A team lead could delete the request and garbage-collect the evidence of a session they approved. Decision: recordings are immutable and protected until retention ends, except by the cluster operator (FR-035).
9. **Grant tokens (PRD §9).** As proposed, the token authenticates as the requester with all of the requester's permissions, is accepted for 8 hours, and is authorized from a scope embedded in it without checking current request state. A leaked token, or a terminal service, would hold the engineer's full identity, and revocation would not stop it (breaking FR-14/G1). Decision: credentials are usable only for sessions under their request, are checked against live request state on every use, and the authorizer fails closed when its view is stale (FR-025, FR-040–FR-042). Non-reissue on extension, which Kestrel asked for, is kept.
10. **Automatic sev1 approval (PRD §11).** Severity is set by the requester, so auto-approving sev1 after 10 minutes lets any requester self-grant access by filing sev1 and waiting. That breaks G2's "approval attributable to a named human". Decision: escalate by notification, never approve (FR-014, FR-049).
