# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: KEP Alpha in v1.39 behind feature gate `WorkloadAccessRequests` (off by default)." (Full PRD supplied with the `/speckit-specify` invocation; last design-partner review 2026-11-24.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request, approve and use time-bound workload access (Priority: P1)

An engineer paged at 03:00 needs a shell in a production pod in a namespace where nobody has standing shell access. They file a request naming the pod, the verb (`exec`), a duration (30 minutes) and a reason ("INC-4821 latency"). Their team lead, who is a namespace admin, sees the pending request, approves it, and the engineer uses ordinary `kubectl exec` to get in. When the duration elapses, access ends on its own.

**Why this priority**: This is the core loop. Without it there is no feature; with only it, platform teams can already remove standing exec from opted-in namespaces (G1, G2, G3, G5).

**Independent Test**: In a namespace opted into JIT mode, with the engineer holding only `view` and the requester role, confirm `kubectl exec` is refused; file a request; approve it as a different user; confirm `kubectl exec` to the named pod succeeds and to any other pod is refused; wait for expiry and confirm `kubectl exec` is refused again.

**Acceptance Scenarios**:

1. **Given** a JIT namespace and an engineer with no standing exec permission, **When** the engineer runs `kubectl exec` against a pod without an approved request, **Then** the request is refused with a message stating that the namespace requires an approved workload access request and how to file one.
2. **Given** an engineer files a request for pod `payments-api-7f9c`, verb `exec`, 30 minutes, **When** the request is created, **Then** the recorded requester identity is the engineer's authenticated identity regardless of anything the client supplied, and the request is pending.
3. **Given** a pending request, **When** a namespace admin who is a different person approves it, **Then** the request records the approver's identity and approval time, becomes active, and the engineer can `kubectl exec` into `payments-api-7f9c` with no new client flags.
4. **Given** a pending request, **When** the requester attempts to approve their own request, **Then** the approval is rejected with a message stating that self-approval is not permitted.
5. **Given** an active request for `exec` on one pod, **When** the requester tries `attach`, `port-forward`, or `exec` on a different pod, **Then** each is refused.
6. **Given** an active request, **When** a different user in the same namespace (not the requester) tries to `exec` into the covered pod, **Then** it is refused.
7. **Given** an active request whose duration has elapsed, **When** the requester tries to open a new session, **Then** it is refused, and any session still open is closed within 30 seconds of expiry.
8. **Given** a request that was denied, **When** the requester tries to open a session, **Then** it is refused.
9. **Given** a namespace without the JIT label, **When** any user execs into a pod, **Then** behaviour is identical to today (RBAC alone decides).

---

### User Story 2 - Team lead manages and revokes requests (Priority: P1)

A team lead lists pending and active requests in their namespace, inspects one (reason, incident reference, severity, targets, verbs, duration, history of changes), approves or denies it, and revokes it when the incident closes. The requester can also mark their own request done.

**Why this priority**: Revocation is what makes access end on human judgement instead of only on a timer; without it G1 is weaker and incident hygiene depends on short durations.

**Independent Test**: Create several requests in different states, list them, approve one, deny one, revoke the approved one while a session is open, and confirm the session closes within 30 seconds and no new session is admitted.

**Acceptance Scenarios**:

1. **Given** pending, active, denied, expired and revoked requests in a namespace, **When** the team lead lists requests, **Then** each is shown with its state, requester, targets, verbs, remaining time, reason, incident reference and severity.
2. **Given** an active request with an open session, **When** the team lead revokes it, **Then** no new sessions are admitted and the open session is terminated within 30 seconds.
3. **Given** an active request, **When** the requester marks it done, **Then** it is revoked with the same effects as an approver revoke.
4. **Given** a team lead who is admin in namespace A only, **When** they try to approve, deny or revoke a request in namespace B, **Then** the action is refused.
5. **Given** a request that is denied, expired or revoked, **When** anyone tries to approve it, **Then** the approval is refused; terminal states are final.

---

### User Story 3 - Every session is recorded and reviewable (Priority: P1)

Every session opened under a request is recorded and tied to the request, the requester and the approver. A compliance officer or incident reviewer with recording-read permission replays a session with its original timing while writing the post-incident review.

**Why this priority**: Recording is half of the regulated design partner's ask (G4) and is the audit evidence that justifies removing the external bastion.

**Independent Test**: Open an exec session under an approved request, type commands, close it; then, as a reviewer with recording-read permission, replay the session and verify input and output appear with original timing and are attributed to the requester and approver. Repeat with a port-forward session and verify connection metadata is captured.

**Acceptance Scenarios**:

1. **Given** an approved request, **When** the requester opens an exec or attach session, **Then** stdin, stdout and stderr are captured with timestamps and linked to the request, the session number, the requester and the approver.
2. **Given** an approved request, **When** the requester port-forwards, **Then** connection open/close times, port and byte counts are captured (payload is not).
3. **Given** a completed recording, **When** a user with recording-read permission replays it, **Then** it plays back in the terminal with the original timing, and a specific session can be selected by number.
4. **Given** a user with only the built-in `view` role, **When** they read the request, **Then** they see the request, its state, approval and session list (who, when, verb, target, duration) but cannot read recording contents.
5. **Given** two sessions opened at the same moment under the same request, **When** both are recorded, **Then** each gets a distinct session number and neither recording overwrites or interleaves with the other.
6. **Given** a recording, **When** any user — including the requester, the approver or a namespace admin — attempts to modify or delete it before the retention period has passed, **Then** the attempt is refused; only retention-based cleanup or the cluster operator removes it.
7. **Given** a request is deleted before its recordings' retention has passed, **When** deletion is processed, **Then** the recordings are kept until retention expires.

---

### User Story 4 - Single-session requests and namespace policy (Priority: P2)

A compliance officer requires that in cardholder-data namespaces every request is limited to exactly one session: one approval, one recorded session. Namespace admins set a per-namespace policy that also caps duration, restricts verbs and can disallow node targets.

**Why this priority**: Required by the regulated design partner but layered on top of the P1 loop.

**Independent Test**: Set a namespace policy requiring a session limit and a lower maximum duration; verify requests without a session limit or exceeding the duration are rejected at filing; approve a single-session request; open one session and verify a second — including one attempted concurrently — is refused.

**Acceptance Scenarios**:

1. **Given** a namespace policy requiring a session limit, **When** a request is filed without one, **Then** it is rejected with a message naming the policy requirement.
2. **Given** an active request limited to 1 session, **When** the requester opens a session and then attempts a second, **Then** the second is refused with a message that the session limit is reached.
3. **Given** an active request limited to 1 session, **When** the requester (or a terminal service on their behalf) attempts two sessions simultaneously, **Then** exactly one is admitted.
4. **Given** a namespace policy with a maximum duration of 2h and allowed verbs `exec` only, **When** a request asks for 4h or for `port-forward`, **Then** it is rejected.
5. **Given** a policy that a namespace admin attempts to set with a maximum duration above 8h, **When** it is saved, **Then** it is rejected; namespace policy can only tighten the cluster limits.

---

### User Story 5 - Adjust a request mid-incident (Priority: P2)

An engineer's incident turns out to involve the worker pods too. They add the worker Deployment to their existing request and ask for another hour, without filing a new request. The approver sees exactly what changed and re-approves in one action; the engineer's already-open session to the original pod continues uninterrupted while the change waits.

**Why this priority**: Saves the minutes of refiling (G5) while preserving four-eyes approval (G2) for any expansion of access.

**Independent Test**: With an active request and an open session, add a target and extend the duration; verify the open session continues, the new target is not accessible until re-approved, the approver sees a field-level diff, and after approval the new target is accessible and the new end time applies. Separately, remove a target or shorten the duration and verify it takes effect immediately without approval.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester adds a target, adds a verb, or extends the duration, **Then** the change is recorded as pending, the previously approved scope remains usable and unchanged, a change event with a field-level diff is emitted, and the expanded scope becomes usable only after a different person approves it.
2. **Given** an active request, **When** the requester removes a target, removes a verb or shortens the duration, **Then** the narrower scope applies immediately without re-approval, and any open session no longer covered by the narrower scope is closed within 30 seconds.
3. **Given** a pending expansion, **When** an approver views the request, **Then** they see the field-level diff between the approved scope and the proposed scope.
4. **Given** an active request filed by engineer A, **When** engineer B (who also holds the requester role in the namespace) attempts to modify it, **Then** the change is refused; only the original requester (or a namespace admin acting as approver/revoker) can change a request.
5. **Given** any request, **When** anyone attempts to change the recorded requester identity, approver identity, approval time or session list through a normal update, **Then** the attempt is refused.
6. **Given** an active request, **When** the requester extends it, **Then** the total active time measured from the original approval can never exceed 8 hours (or the namespace policy's lower maximum).

---

### User Story 6 - Terminal services act for an engineer (Priority: P2)

An engineer uses their organisation's web console instead of kubectl. They click "Request access"; after approval the console obtains a credential minted for that request and opens a terminal on the engineer's behalf.

**Why this priority**: Required by the managed-Kubernetes design partner (G6); builds on the P1 loop.

**Independent Test**: Approve a request, have the requester obtain a request credential, and use it from a separate client to open a covered session (succeeds), an uncovered session (refused), and an unrelated API call such as reading a Secret or listing pods in another namespace (refused). Revoke the request and verify the credential stops working within 30 seconds.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a request credential, **Then** one is issued; **When** anyone else asks, or the request is not active, **Then** issuance is refused.
2. **Given** a request credential, **When** a terminal service uses it to open a session on a covered target with an approved verb, **Then** the session is admitted, recorded and attributed to the requester, the request and the approver, and the audit trail shows a terminal service credential was used.
3. **Given** a request credential, **When** it is used for anything other than opening sessions covered by that request (any other API call, other namespaces, uncovered pods or verbs), **Then** it is refused — the credential never carries the requester's other permissions.
4. **Given** a request credential, **When** the request is revoked, expires, or narrowed, **Then** the credential's effective scope follows the live request state within 30 seconds; it never grants more than the request currently allows.
5. **Given** a request credential, **When** the request is extended and the extension is approved, **Then** the same credential keeps working for the extended period without being reissued, up to the request's new end time.

---

### User Story 7 - Node-level debugging (Priority: P3)

A researcher's training job is stuck on node `gpu-a17` with a wedged driver. They request node access; it is approved by someone with authority over that node; a node debug environment with host access is created for them and they exec into it to read driver logs.

**Why this priority**: Requested by one design partner and the highest-risk capability in the feature: host-level access to a shared node crosses tenant boundaries. It ships last and with the strictest approval rules.

**Independent Test**: File a node-target request; verify a namespace admin alone cannot approve it; approve it as a cluster-level approver; verify a node debug environment appears pinned to the node, that the requester can exec into it, that other users (including namespace admins of the requester's namespace) cannot, and that the environment is removed when the request ends.

**Acceptance Scenarios**:

1. **Given** a request targeting a node, **When** it requests `port-forward`, **Then** it is rejected; node targets allow only `exec` and `attach`.
2. **Given** a request targeting a node, **When** a namespace admin who lacks cluster-level approval authority tries to approve it, **Then** the approval is refused with a message that node access requires cluster-level approval — regardless of which pods run on the node.
3. **Given** a node-target request approved by a cluster-level approver, **When** it becomes active, **Then** a node debug environment equivalent to the existing `kubectl debug node/<name> --profile=sysadmin` environment is created on that node, and the requester can exec/attach into it under the request with full recording.
4. **Given** an active node debug environment, **When** any user other than the requester — including namespace admins and holders of standing exec in the requester's namespace — tries to exec, attach, modify or delete it, **Then** it is refused.
5. **Given** an active node-target request, **When** it expires or is revoked, **Then** open sessions are closed within 30 seconds and the node debug environment is removed.
6. **Given** a namespace policy disallowing node targets, **When** a node-target request is filed, **Then** it is rejected.

---

### User Story 8 - Follow requests as they happen (Priority: P3)

Stakeholders and incident commanders follow request activity (filed, approved, denied, updated, revoked, escalated) in real time from the command line, and operators can forward the same events to chat or paging bridges.

**Why this priority**: Improves incident coordination but not required for access control to work.

**Independent Test**: Tail request events in a namespace while filing, updating, approving and revoking a request; verify each produces exactly one event in order. Configure the cluster-wide notification destination and verify it receives the same events.

**Acceptance Scenarios**:

1. **Given** a user tailing events for a namespace, **When** a request is filed, approved, denied, updated, revoked or escalated, **Then** each produces an event naming the actor and the request.
2. **Given** an operator-configured notification destination, **When** the same lifecycle events occur, **Then** they are delivered there in a machine-readable form; delivery failure never blocks or delays the request lifecycle.
3. **Given** a `sev1` request that has had no decision for 10 minutes, **When** the escalation threshold passes, **Then** an escalation event is emitted (and forwarded) so a wider set of approvers is alerted; the request is **not** approved automatically and remains pending until a human approves or denies it.

---

### Edge Cases

- **Concurrent session starts**: two sessions started at the same instant under a request with a session limit must not both be admitted; two sessions under any request must get distinct session numbers and distinct recordings.
- **Revocation propagation**: if the component deciding admission has a slightly stale view, the window during which a revoked or expired request can still admit a new session must not exceed 30 seconds; open sessions are closed within the same bound.
- **Admission component restarting or catching up**: while its view of requests is incomplete, the system must refuse sessions it cannot verify (fail closed) rather than allow them from self-asserted data such as a credential's embedded scope.
- **Recording storage unavailable**: if a session cannot be recorded, it must not proceed unrecorded; the session is refused (or closed) with a message that recording is unavailable.
- **Workload targets**: a Deployment, StatefulSet, DaemonSet or Job target covers only pods genuinely managed by that workload; a pod claiming that workload as its owner but not actually controlled by it (for example, owner metadata set by hand by someone able to create pods) is not covered.
- **Pod recreated with the same name**: a Pod-name target covers whichever pod currently holds that name in the namespace for the life of the request; this is accepted behaviour and recorded as an assumption.
- **Requester's identity changes**: if the requester's account is deleted or their group membership changes, the request does not grant access to any other identity; access is tied to the requester's username and unique ID.
- **Identities without a unique ID**: when the authentication method provides no unique user ID, self-approval checks compare usernames as well, so an empty ID can never make the requester look like a different person.
- **Approver later loses permission**: an already-approved request remains active; revocation is the remedy. Re-approvals of expansions require current approval permission.
- **Request deleted while active**: deletion ends access exactly like revocation (sessions closed within 30 seconds, node debug environment removed) but recordings are retained for the full retention period.
- **Namespace leaves JIT mode** while requests are active: the requests stop mattering for access (RBAC alone decides) but remain readable along with their recordings until retention expires.
- **Duration boundaries**: durations of 0, negative, or greater than 8h (or the namespace policy maximum) are rejected at filing and on update.
- **Empty or invalid targets/verbs**: requests with no targets, no verbs, unknown verbs, unknown target kinds, or node targets with `port-forward` are rejected with a message naming the invalid field.
- **Self-approval via group or alternate path**: approval by the requester is rejected regardless of which path or credential (including a request credential) is used.
- **Escalation abuse**: a requester marking every request `sev1` gains only louder notifications, never automatic access.
- **Notification destination slow or down**: lifecycle operations and sessions proceed; failed deliveries are logged and counted.

## Requirements *(mandatory)*

### Functional Requirements

**Opt-in and scope**

- **FR-001**: The feature MUST be inactive unless the cluster operator enables it; when inactive, cluster behaviour MUST be identical to today.
- **FR-002**: The cluster operator MUST be able to place an individual namespace into JIT mode; only users with cluster-level permission to modify namespaces can do so. Namespaces not in JIT mode MUST behave exactly as today.
- **FR-003**: In a JIT namespace, an approved request MUST be the only thing this feature adds to who may `exec`, `attach` or `port-forward`; the feature MUST NOT grant any other permission (reading pods, secrets, config, logs or any other resource) and MUST NOT ever deny something existing authorization allows.

**Filing**

- **FR-004**: Any user permitted to create requests in a namespace MUST be able to file one. The requester identity (username, unique ID, groups) MUST be set by the system from the authenticated caller and MUST NOT be settable or changeable by any client.
- **FR-005**: A request MUST name one or more targets, each being a Pod by name, a workload (Deployment, StatefulSet, DaemonSet, Job) whose current and future pods are covered, or a Node.
- **FR-006**: A request MUST name one or more verbs from {`exec`, `attach`, `port-forward`}. Node targets MUST only allow `exec` and `attach`.
- **FR-007**: A request MUST carry a duration, defaulting to 1 hour, with a maximum of 8 hours (or the namespace policy maximum if lower).
- **FR-008**: A request MUST carry a free-text reason and MAY carry an incident reference and a severity (`sev1`–`sev4`); these MUST be shown to approvers.
- **FR-009**: A request MAY carry a session limit; unset means unlimited within the duration unless namespace policy requires one.

**Approval**

- **FR-010**: Requests MUST be approved or denied through a dedicated approval action separate from ordinary editing. Approving a request for pod and workload targets MUST require the approval permission in the request's namespace; that permission MUST be included in the built-in namespace `admin` role.
- **FR-011**: The approver MUST be a different person from the requester. The system MUST reject approval when the approver's unique ID matches the requester's, or when the usernames match, or when either identity lacks a unique ID and the usernames match.
- **FR-012**: On approval the system MUST record the approver's username and unique ID and the approval time, all set by the system, not the client. A request is active from approval until approval time plus its approved duration.
- **FR-013**: The approval action MUST only be able to approve, deny, or approve a pending change; it MUST NOT be able to alter targets, verbs, duration, requester, session history or any other field.
- **FR-014**: Denied, expired and revoked are terminal states; a request in a terminal state MUST NOT be approvable or usable again.
- **FR-015**: Approval of any request containing a Node target MUST require cluster-level approval permission. Namespace-level approval permission MUST NOT be sufficient, regardless of which pods run on the node.

**Changing a request**

- **FR-016**: Only the original requester MUST be able to change a request's targets, verbs or duration; other users holding the requester role in the namespace MUST be refused. Namespace admins MAY revoke but MUST NOT rewrite another user's request.
- **FR-017**: A change that narrows access (removing targets or verbs, shortening duration) MUST take effect immediately without re-approval; open sessions no longer covered MUST be closed within 30 seconds.
- **FR-018**: A change that expands access (adding targets or verbs, extending duration, raising or removing a session limit) MUST NOT take effect until approved by a person other than the requester under the same rules as the original approval (FR-010, FR-011, FR-015). Until then, the previously approved scope MUST remain usable and open sessions MUST NOT be interrupted.
- **FR-019**: Every change MUST emit an event containing a field-level diff, and approvers MUST be able to see the diff between approved and proposed scope.
- **FR-020**: Total active time, measured from the original approval, MUST never exceed 8 hours (or the namespace policy maximum), including through extensions.
- **FR-021**: The requester MUST be able to mark their request done, which revokes it.

**Using access**

- **FR-022**: While a request is active, its requester (and only its requester) MUST be able to `exec`, `attach` and `port-forward` to pods covered by its approved targets with its approved verbs, using ordinary kubectl commands with no new client flags.
- **FR-023**: Workload targets MUST cover only pods actually controlled by the named workload; owner metadata alone, which pod creators can set by hand, MUST NOT be sufficient.
- **FR-024**: When a session limit is set, the number of sessions admitted under the request MUST never exceed it, including under concurrent session starts; each admitted session MUST be counted at admission, before the session stream is established.
- **FR-025**: Revocation, expiry, deletion of the request, or a narrowing change MUST stop new sessions and close affected open sessions within 30 seconds.
- **FR-026**: Session admission MUST be decided from authoritative current request state. If the system cannot confirm the current state of a request (for example, while starting up), it MUST refuse the session with a message saying access cannot be verified yet, rather than allow it.
- **FR-027**: Refusals MUST state the reason (no active request, verb not approved, target not covered, session limit reached, request expired/revoked, recording unavailable, state not yet verifiable).

**Node targets**

- **FR-028**: On approval of a node target, the system MUST create a node debug environment on that node equivalent to the existing `kubectl debug node/<name> --profile=sysadmin` environment (host process namespace, host network, privileged, host filesystem mounted), and the requester MUST access it via `exec`/`attach` under the request with full recording.
- **FR-029**: The node debug environment MUST be placed where only the system and the requester (via the request) can reach it: no user other than the requester — including namespace admins and holders of standing exec or pod-edit permissions in the requester's namespace — may exec, attach, port-forward, modify or delete it, and it MUST NOT cause tenants' namespaces to accept privileged workloads they would otherwise reject.
- **FR-030**: The node debug environment MUST be removed when the request ends (expiry, revocation, done, deletion).

**Recordings**

- **FR-031**: Every session admitted under a request MUST be recorded. Exec and attach MUST capture stdin, stdout and stderr with timestamps; port-forward MUST capture connection open/close times, port and byte counts (not payload).
- **FR-032**: A session MUST NOT proceed unrecorded; if recording cannot start or cannot continue, the session MUST be refused or closed.
- **FR-033**: Each session MUST receive a unique, monotonically assigned session number within its request, assigned at admission, and its recording MUST be stored distinctly so concurrent sessions never collide.
- **FR-034**: Recordings MUST be attributable to the request, the session number, the requester, the approver and, where used, the request credential.
- **FR-035**: Users with recording-read permission MUST be able to replay a recording in the terminal with original timing and select a session by number.
- **FR-036**: Reading recording contents MUST require a dedicated permission that is included in the built-in namespace `admin` role and is NOT included in the built-in `view` role. The `view` role MUST be able to read requests, their state, approval details and session metadata (who, when, verb, target, duration).
- **FR-037**: Recordings MUST be immutable once written. No user other than the system's retention cleanup and the cluster operator may modify or delete them, and deleting a request MUST NOT remove its recordings before retention expires.
- **FR-038**: Recordings MUST be retained for 30 days after the request ends by default; the cluster operator MUST be able to configure the retention period. After retention they MUST be removed automatically.

**Request credentials (terminal services)**

- **FR-039**: The requester of an active request (and only they) MUST be able to obtain a request credential for that request.
- **FR-040**: A request credential MUST only be usable to open sessions covered by its request's current approved scope. It MUST NOT confer any other permission the requester has.
- **FR-041**: Admission of sessions using a request credential MUST be decided from the live request state (FR-026), never from scope embedded in the credential. Revocation, expiry, deletion and narrowing MUST take effect for credentials within 30 seconds.
- **FR-042**: A request credential MUST NOT outlive its request: it MUST stop working when the request ends, and MUST have a hard maximum lifetime no later than 8 hours after the original approval. Approved extensions MUST NOT require a new credential.
- **FR-043**: A request credential MUST NOT be accepted as any other kind of credential (for example, as a service account credential or for other audiences).

**Policy**

- **FR-044**: Namespace admins MUST be able to set one policy per namespace specifying: whether a session limit is required, a maximum duration (≤ 8h), allowed verbs, and whether node targets may be requested (default allowed). Policy MUST only tighten, never loosen, cluster-wide limits and MUST apply to new requests and to changes of existing ones.

**Roles and permissions**

- **FR-045**: The system MUST ship a built-in requester role granting: create, read, list, watch and change (subject to FR-016) of requests, and obtaining request credentials. It MUST NOT include approval, revocation of others' requests, status writes or recording reads.
- **FR-046**: The built-in namespace `admin` role MUST gain: everything the requester role has, approval/denial in the namespace, revocation, and recording reads. It MUST NOT gain the ability to write system-managed request status (requester, approver, approval time, session history) or to modify/delete recordings.
- **FR-047**: The built-in `view` role MUST gain read access to requests (FR-036), not to recording contents.
- **FR-048**: The feature MUST NOT remove or alter any existing RBAC; removing standing `exec`/`attach`/`port-forward` grants from JIT namespaces is an operator onboarding step supported by a migration guide.

**Notifications and escalation**

- **FR-049**: Filing, approval, denial, change, revocation, done and escalation MUST each emit an event on the request, and users MUST be able to tail these from the command line.
- **FR-050**: The cluster operator MAY configure one cluster-wide notification destination that receives the same events in a machine-readable form; delivery MUST be best-effort and MUST NOT block or delay any request or session.
- **FR-051**: If a `sev1` request has had no approval or denial for 10 minutes, the system MUST emit an escalation event (forwarded to the notification destination). The system MUST NOT approve any request automatically.

**Audit and observability**

- **FR-052**: Filing, approval, denial, change, revocation, done, credential issuance, and session start and end MUST appear in the cluster audit log; each session's start record MUST identify the request and the approver, and whether a request credential was used.
- **FR-053**: The system MUST expose metrics for: requests by outcome, time from filing to approval, active sessions, recorded bytes, sessions refused by reason, and notification delivery failures.

### Key Entities *(include if feature involves data)*

- **Workload Access Request**: A namespaced record that is both the request and, once approved, the grant. Holds the system-set requester identity; targets; verbs; duration; optional session limit; reason, incident reference and severity; state (pending, active, denied, expired, revoked); system-set approver identity and approval time; any pending change awaiting approval with its diff; and the list of sessions (number, user, start/end time, verb, target, whether a request credential was used).
- **Session**: One `exec`, `attach` or `port-forward` stream admitted under an active request. Numbered uniquely within its request at admission time.
- **Recording**: The immutable capture of one session — terminal I/O with timestamps for exec/attach, connection metadata for port-forward — tied to its request and session number, retained independently of request deletion until retention expires.
- **Workload Access Policy**: Optional, one per namespace, written by the namespace admin; tightens session-limit requirement, maximum duration, allowed verbs and node-target permission.
- **Request Credential**: A credential minted for one active request so a terminal service can open that request's sessions on the requester's behalf; carries no other permission and never outlives the request.
- **Node Debug Environment**: A privileged, host-access debugging environment pinned to one node for one approved node-target request; reachable only by that request's requester; removed when the request ends.
- **JIT Namespace**: A namespace the cluster operator has placed into JIT mode, in which approved requests are the feature's only route to `exec`/`attach`/`port-forward`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an approver available, an engineer can go from filing a request to an open session in under 2 minutes in at least 95% of attempts; system processing (excluding human decision time) adds no more than 5 seconds.
- **SC-002**: Session start under an approved request adds no more than 1 second of user-perceived delay compared to the same session without the feature.
- **SC-003**: In a JIT namespace with standing exec removed, 100% of `exec`, `attach` and `port-forward` sessions admitted are tied to an approved request approved by someone other than the requester.
- **SC-004**: 100% of admitted sessions have a recording attributable to request, requester and approver; zero sessions run unrecorded.
- **SC-005**: After revocation, expiry, deletion or narrowing, no new session is admitted and all affected open sessions are closed within 30 seconds, including those opened with a request credential.
- **SC-006**: Under a session limit of N, concurrent session attempts never result in more than N admitted sessions (verified with at least 50 simultaneous attempts).
- **SC-007**: Design partners report that teams approve their own namespace access with no platform-team involvement for pod and workload targets, eliminating hand-made temporary access bindings in onboarded namespaces (baseline: 1,140 per half-year at one partner, 212 never removed).
- **SC-008**: Share of P1 incidents with more than 15 minutes between page and first shell drops from 31% to under 5% at participating design partners.
- **SC-009**: Zero privilege paths introduced: a namespace admin cannot use the feature to gain access to another namespace's workloads, to nodes without cluster-level approval, to recording contents outside their namespace, or to alter audit evidence — verified by a dedicated negative test suite.
- **SC-010**: Namespaces not in JIT mode, and clusters with the feature disabled, show no behaviour change in existing conformance and authorization tests.

## Assumptions

- The feature ships as Alpha in v1.39, disabled by default, enabled per cluster by the operator; the feature, the admission component and the controller run inside the existing control plane with no new node-side component (PRD N2).
- The user-facing command set is `kubectl access request | list | describe | approve | deny | revoke | done | replay | watch`, shipped in kubectl itself behind an opt-in environment switch for Alpha (resolving PRD open question 1 in favour of the PRD's stated leaning). Replay speed control and search are out of scope for Alpha (open question 4).
- Request templates for recurring runbook access are out of scope for Alpha (open question 2). Recording storage stays in-cluster for Alpha; spilling large sessions to external storage is a Beta consideration (open question 3).
- Keystroke-level command filtering and DLP are out of scope (PRD N4); chat/paging integrations beyond events and the notification destination are ecosystem work (PRD N3).
- A Pod-name target covers whichever pod holds that name for the life of the request (consistent with how StatefulSet pods are addressed during incidents).
- Admins' existing standing `exec` permission in the built-in `admin` role is not changed by the feature; JIT namespaces achieve "no standing exec" for engineers by the operator's onboarding, and the migration guide calls out that team leads holding `admin` retain standing exec unless the operator restricts it.
- The 30-second bound for revocation and expiry is acceptable as the maximum exposure window for Alpha.
- Approval from a phone (user story 1) is achieved through any client able to perform the approval action; no mobile app is in scope.

### Decisions that depart from the PRD

No one was available to resolve these, so each was decided here in favour of the PRD's own goals (G1 no standing access, G2 four-eyes, G4 every session recorded, and the persona statement that one team lead must not affect another team's workloads). They are flagged for review in `/speckit-clarify` or the KEP.

1. **Mid-incident expansions require re-approval (PRD FR-9/FR-10).** The PRD lets the requester add targets, add verbs and extend duration with immediate effect, which lets an engineer turn a 30-minute approval for one pod into 8 hours across the namespace with no second person involved — defeating G2. Decision: narrowing takes effect immediately; expansions are pending until re-approved, while the approved scope and open sessions keep working (FR-017, FR-018). Only the original requester may change a request (FR-016), because the requester role's `update` permission otherwise lets any teammate rewrite anyone's request.
2. **No automatic sev1 approval (PRD §11).** The requester sets severity, so auto-approval after 10 minutes as a system identity would let anyone self-approve by labelling a request `sev1` and waiting — defeating G2. Decision: escalation notifies, never approves (FR-051).
3. **Node targets need cluster-level approval (PRD FR-16).** A node debug environment is privileged with host PID, network and filesystem, giving access to every tenant's pods, secrets and credentials on that node. Allowing a namespace admin to approve it because one of their pods runs there lets one team lead reach other teams' workloads (and any namespace admin can schedule a pod onto a chosen node to meet the condition). Decision: node targets always require cluster-level approval (FR-015). The Umbra ask is partly met: no ticket queue, but a cluster-level approver must act.
4. **Node debug environment not in the tenant namespace, no blanket Pod Security exemption (PRD §8.3).** Creating a privileged pod in the team namespace makes it reachable by anyone with standing exec or pod-edit rights there (including namespace admins), and exempting the controller's identity from Pod Security cluster-wide weakens enforcement for every namespace. Decision: the environment must be isolated so only the system and the requester can reach it (FR-029); placement is a planning decision.
5. **Recording contents are not readable by `view` (PRD FR-20).** Recordings capture stdin and terminal output, which routinely include pasted passwords, tokens and secret values; the built-in `view` role deliberately excludes Secrets. Decision: `view` sees request and session metadata; recording contents need a dedicated permission aggregated into `admin` (FR-036). An incident commander can be granted that permission explicitly.
6. **Request credentials are scoped and checked against live state (PRD §9).** The PRD's credential authenticates as the requester (carrying all their permissions), is authorized from a scope frozen inside the token, and lives 8 hours regardless of revocation — so revocation (FR-14) and narrowing would not apply to terminal-service sessions, and a leaked token would be a full user credential. Decision: the credential only opens that request's sessions, is always checked against live request state, stops when the request ends, and fails closed if state is not yet known (FR-026, FR-040–FR-043). The "keep working while the informer catches up" goal is dropped in favour of failing closed.
7. **Session limits enforced at admission, atomically (PRD §7.1/§7.2).** Counting sessions from a cached list updated asynchronously after the stream opens lets concurrent attempts exceed the limit, breaking Helios's "one approval, one session"; numbering sessions by list length lets concurrent recordings collide. Decision: each session is counted and numbered at admission before the stream is established (FR-024, FR-033); SC-002 bounds the added latency to keep G5.
8. **Recordings are tamper-resistant evidence (PRD §8.2, §10.1).** "Everything on workloadaccessrequests" for `admin`, plus recordings being garbage-collected with their request, would let a namespace admin delete a request to erase its recordings, or write status to forge approval or session history. Decision: recordings are immutable and survive request deletion until retention (FR-037); system-managed status is not writable through `admin` (FR-046), and the approval action cannot change anything but the decision (FR-013).
9. **Sessions never run unrecorded (G4).** The PRD does not say what happens if recording fails. Decision: fail closed (FR-032).
10. **Self-approval check handles missing unique IDs (PRD FR-7).** Some authentication methods provide no unique user ID; comparing IDs alone would treat two empty IDs as different people or allow trivial bypass. Decision: compare both ID and username (FR-011).
