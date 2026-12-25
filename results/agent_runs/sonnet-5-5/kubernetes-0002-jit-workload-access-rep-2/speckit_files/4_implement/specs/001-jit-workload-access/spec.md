# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow giving engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded. Target: Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

## Overview

Platform teams want nobody to hold standing shell access to production, while on-call engineers can still get a shell within minutes during an incident. Today RBAC is standing by construction, and teams bolt on external bastions or hand-made RoleBindings (Northwind: 1,140 in H2, 212 never removed; 31% of P1 incidents waited more than 15 minutes for a first shell).

This feature adds a request/approve workflow to the cluster itself. An engineer files a `WorkloadAccessRequest`; a different person in the owning team approves it; access to the covered workloads then exists for a bounded time, every session is recorded, and everything is attributable to a requester, an approver and a request in the audit trail. Namespaces that do not opt in are unaffected.

Where the source PRD contradicted its own goals (four-eyes approval, no standing access, multi-tenant isolation, recording integrity), this spec resolves the conflict in favour of the goals. Each such resolution is listed under *Assumptions → Resolved design conflicts* so the product owner can review it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get emergency shell access with four-eyes approval (Priority: P1)

An engineer paged at 03:00 files a request for a specific pod, exec only, 30 minutes, with a reason. A team lead in the same namespace, who is a different person, approves it. The engineer then opens a shell with ordinary `kubectl exec`. When the time runs out, or the team lead revokes the request, access ends and any open session is closed.

**Why this priority**: This is the core loop. Without it nothing else has value, and it alone replaces hand-made RoleBindings.

**Independent Test**: In a JIT namespace with no standing exec, file a request, confirm exec is refused; approve it as a second user, confirm exec works; revoke it, confirm the open session closes and new exec is refused.

**Acceptance Scenarios**:

1. **Given** a JIT namespace and an engineer with no standing exec, **When** the engineer runs `kubectl exec` on a pod before any request is approved, **Then** the call is refused.
2. **Given** a pending request, **When** the requester tries to approve their own request, **Then** the approval is rejected, even if the requester holds approval rights.
3. **Given** a pending request, **When** a different user with approval rights in that namespace approves it, **Then** the request becomes active, records the approver's identity and the approval time, and the requester can exec into the covered pod with the approved verbs only.
4. **Given** an active request for `exec`, **When** the requester tries `attach` or `port-forward`, or `exec` into a pod not covered, **Then** the call is refused.
5. **Given** an active request with an open session, **When** the request is revoked or reaches its end time, **Then** no new sessions are admitted and the open session is closed within 30 seconds.
6. **Given** a request with a duration over 8 hours, or one that violates the namespace's policy, **When** it is filed, **Then** it is rejected with a message naming the violated limit.
7. **Given** a request that was denied, **When** the requester tries to use access, **Then** the call is refused.

---

### User Story 2 - Every session is recorded and attributable (Priority: P1)

Every `exec`, `attach` and `port-forward` session opened under a request is captured. Auditors can tie each session to the request, the requester and the named approver. Authorized reviewers can replay a session with its original timing.

**Why this priority**: Recording and attribution are what regulated adopters (Helios) require; without them the feature does not meet its compliance purpose.

**Independent Test**: Open an exec session, type commands, close it, then replay and compare to what was typed and printed.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester opens an exec or attach session, **Then** the session appears in the request's session history with user, verb, target and start time, and stdin, stdout and stderr are captured with timestamps.
2. **Given** a port-forward session, **When** it ends, **Then** its recording contains connection open and close times, ports and byte counts, and no payload.
3. **Given** a finished session, **When** an authorized reviewer runs `kubectl access replay <request> --session N`, **Then** the session is replayed in the terminal with its original timing.
4. **Given** two sessions opened at the same moment under one request, **When** both are recorded, **Then** each has its own distinct recording and neither overwrites or interleaves with the other.
5. **Given** the recording cannot be stored, **When** a session is being opened, **Then** the session is refused with an actionable message; **When** recording fails mid-session, **Then** the session is closed rather than continuing unrecorded.
6. **Given** a session event in the audit log, **When** an auditor reads it, **Then** it carries the request name and the approver's identity.

---

### User Story 3 - Single-session approvals (Priority: P2)

A compliance officer requires that requests in cardholder-data namespaces allow at most one session: one approval, one recorded session. Requesters may also set a session limit themselves.

**Why this priority**: Directly requested by Helios; builds on the P1 loop.

**Independent Test**: Set a policy requiring a session limit; file a request with limit 1; open one session; confirm a second is refused, including when two are attempted simultaneously.

**Acceptance Scenarios**:

1. **Given** a namespace policy requiring a session limit, **When** a request without one is filed, **Then** it is rejected.
2. **Given** an active request with a limit of 1, **When** the requester has opened one session (still open or ended), **Then** any further session is refused.
3. **Given** a request with a limit of 1, **When** two session attempts arrive at the same time, possibly through different API servers, **Then** exactly one is admitted.

---

### User Story 4 - Adjust a request mid-incident without refiling (Priority: P2)

An engineer realizes the incident also involves worker pods and needs more time. They update the existing request instead of filing a new one. Reductions (fewer targets, fewer verbs, shorter duration) take effect immediately. Expansions (more targets, more verbs, longer duration, a higher session limit) do not grant anything until a different approver approves the change; the already-approved access keeps working in the meantime, and open sessions are never interrupted by the update.

**Why this priority**: Saves incident minutes, but must not become a way around four-eyes approval.

**Independent Test**: With an active request, add a target and extend the duration as the requester; confirm the original access is intact and the additions are inert until approved by another user; then approve and confirm the additions work.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester removes a target or verb, or shortens the duration, **Then** the reduction applies immediately and open sessions are not interrupted.
2. **Given** an active request, **When** the requester adds a target, adds a verb, raises the session limit, or extends the duration, **Then** the change is recorded as pending, nothing new is granted, and approvers are notified.
3. **Given** a pending expansion, **When** a different approver approves it, **Then** it takes effect at once, without interrupting open sessions, and the approver is recorded against it.
4. **Given** any update, **When** it is applied, **Then** a `RequestUpdated` event with a field-level diff is emitted, and `kubectl access describe` shows the diff to approvers.
5. **Given** an update that would exceed 8 hours total, or the namespace policy, **When** submitted, **Then** it is rejected.
6. **Given** a requester who tries to change who the requester is, **When** they update, **Then** the change is rejected.
7. **Given** the requester runs `kubectl access done`, **When** it completes, **Then** the request is revoked as in Story 1.

---

### User Story 5 - Terminal services act for an engineer (Priority: P2)

An engineer using a web console clicks "Request access". After approval they obtain a credential for that request and hand it to the console, which opens sessions for them. The credential can do nothing outside the request, and stops working the moment the request is revoked, expires, or loses the relevant target or verb.

**Why this priority**: Required by Kestrel and by runbook bots; extends P1 to non-kubectl clients.

**Independent Test**: Mint a credential for an active request, use it to open a session, then revoke the request and confirm the same credential is refused immediately, and was never able to do anything else in the cluster.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a credential, **Then** one is issued; **When** anyone else asks, or the request is not active, **Then** it is refused.
2. **Given** a credential, **When** a terminal service uses it for a covered pod and verb, **Then** the session is admitted, recorded and attributed to the requester and the request.
3. **Given** a credential, **When** it is used for any other API operation, including reading pods or secrets, **Then** it is refused.
4. **Given** a credential for a request that was revoked, expired, or had the target or verb removed, **When** the credential is used for that access, **Then** it is refused, even though the credential has not itself expired.
5. **Given** the API server cannot currently determine the state of the request, **When** a credential is used, **Then** the call is refused rather than allowed on the credential's own contents.
6. **Given** a request that is extended with approval, **When** the credential is used afterwards, **Then** it keeps working without being replaced.

---

### User Story 6 - Team leads approve their own team's access (Priority: P2)

A team lead lists pending requests in their namespace, sees reason, incident reference, severity and any pending diffs, and approves or denies. They cannot see, approve or affect requests or workloads in other teams' namespaces.

**Why this priority**: Goal G3: removes the platform team from the loop.

**Independent Test**: With two namespaces and two team leads, confirm each can approve only in their own namespace.

**Acceptance Scenarios**:

1. **Given** a namespace admin, **When** they run `kubectl access list -n <ns>`, **Then** they see pending and active requests in that namespace.
2. **Given** a team lead in namespace A, **When** they try to approve, revoke or read recordings in namespace B, **Then** the call is refused.
3. **Given** a request that nobody has acted on, **When** it is sev1 and 10 minutes pass, **Then** an escalation notification goes out and the request becomes approvable by the designated escalation approvers; it is never approved automatically.

---

### User Story 7 - Node access during node-level incidents (Priority: P3)

A researcher whose job is stuck on node `gpu-a17` requests node access. A cluster-level approver approves it, and the researcher gets a shell in a debug environment on that node. The environment is removed when the request ends.

**Why this priority**: Valuable (Umbra) but riskiest: node access can reach other tenants' data, so it ships after the core loop.

**Independent Test**: File a node request, confirm it cannot be approved by a namespace-level approver, approve it as a cluster-level approver, exec in, end the request, and confirm the debug environment is gone.

**Acceptance Scenarios**:

1. **Given** a request targeting a Node, **When** a namespace-level approver tries to approve it, **Then** the approval is refused with a message that cluster-level approval is required.
2. **Given** a node request approved by a cluster-level approver, **When** approved, **Then** a debug environment is created for the request on that node, with the environment `kubectl debug node/<name> --profile=sysadmin` gives, and the requester can exec and attach to it.
3. **Given** a node target, **When** the request lists `portforward`, **Then** it is rejected: only `exec` and `attach` are allowed.
4. **Given** a node request that has ended, **When** cleanup runs, **Then** the debug environment is removed.
5. **Given** a namespace policy with node targets disallowed, **When** a node request is filed there, **Then** it is rejected.
6. **Given** any user other than the feature's own controller, **When** they try to create a privileged workload in a namespace enforcing the `restricted` level, **Then** it is still refused; the feature does not widen what anyone else can run.

---

### User Story 8 - Reviewing an incident afterwards (Priority: P3)

An incident commander follows an incident and later reviews what the responder did, using the request's history and recordings.

**Why this priority**: Post-incident review is valuable, but recordings contain sensitive data, so access is deliberately narrower than ordinary read access.

**Independent Test**: As a user with only `view`, read a request's metadata and session list; confirm recordings are refused; grant the dedicated recording-reader role and confirm replay works.

**Acceptance Scenarios**:

1. **Given** a user holding only `view`, **When** they read requests, their status, and events, **Then** it works; **When** they read or replay recordings, **Then** it is refused.
2. **Given** a user holding the recording-reader role (included in `admin`), **When** they replay a session, **Then** it works.
3. **Given** a requester, **When** they replay their own sessions, **Then** it works.
4. **Given** a request that ended less than 30 days ago (or the configured retention), **When** a namespace admin tries to delete it, **Then** the deletion is refused, so recordings cannot be removed early by the people who used or approved access.
5. **Given** a request whose retention has passed, **When** cleanup runs, **Then** the request and its recordings are removed.

---

### Edge Cases

- A request targets a workload (Deployment, StatefulSet, DaemonSet, Job): pods created later are covered, and a pod is covered only if it is owned, directly or through its controller chain, by that workload.
- A pod is deleted and replaced mid-session: the open session ends with the pod; the replacement is covered only through a workload target.
- A request targets a pod or workload that does not exist yet: it is accepted but covers nothing until a matching pod exists.
- Exec attempt by a user other than the requester with a matching request: refused. A request grants access only to its requester.
- Two requests cover the same pod: any one active request that covers pod, verb and user is sufficient; session counting applies to the request used.
- A request expires or is revoked while a session limit is partly used: the request ends; unused sessions do not carry over.
- Approver identity is a service account or an automated system: approval is refused.
- API server restarts or its cached view of requests is stale: access decisions fail closed (refuse), never allow based on stale or missing data.
- Controller is down at expiry time: new sessions are still refused after the end time, even if bookkeeping has not run; open sessions are closed once it recovers, and no later than 30 seconds after the controller is back.
- A session produces very large output: recording has a bounded size per session and per request; when the bound is reached the session is closed with a message explaining why.
- Request is deleted by a cluster operator or the namespace is removed: sessions end and access ends immediately.
- Namespace is not labelled `access.k8s.io/mode=jit`, or the feature gate is off: behaviour is exactly as before this feature, with no new behaviour visible to users.
- Operator left standing exec in a JIT namespace via RBAC (including through built-in roles): this feature does not remove it; see Assumptions.
- A secret is typed or printed in a session: it is captured in the recording; recordings are therefore access-controlled as sensitive.

## Requirements *(mandatory)*

### Functional Requirements

**Filing**

- **FR-001**: Any user permitted to create requests in a namespace MUST be able to file one. The requester's identity (username, UID, groups) MUST be set by the system from the authenticated user and MUST NOT be settable or alterable by the client.
- **FR-002**: A request MUST list one or more targets, each a pod, a workload (Deployment, StatefulSet, DaemonSet, Job) covering its current and future pods, or a node.
- **FR-003**: A request MUST list the verbs it needs, a subset of `exec`, `attach`, `portforward`. Duration MUST default to 1 hour and MUST NOT exceed 8 hours.
- **FR-004**: A request MUST carry a free-text reason, and MAY carry an incident reference and a severity (`sev1` to `sev4`); all MUST be shown to approvers.
- **FR-005**: A request MAY set a maximum number of sessions; unset means unlimited within the duration.
- **FR-006**: A namespace MAY have one policy written by its admin that tightens (never loosens) limits: require a session limit, set a lower maximum duration (at most 8 hours), restrict allowed verbs, and disallow node targets. Policy MUST apply to new requests and to updates.

**Approval**

- **FR-007**: Requests MUST be approved or denied through a dedicated approval action. Approving MUST require an explicit approval permission in the request's namespace, which the built-in `admin` role includes.
- **FR-008**: The approver MUST be a different user (by UID) from the requester. Self-approval MUST be rejected. Service accounts and automated system identities MUST NOT be able to approve.
- **FR-009**: On approval the system MUST record the approver (username, UID) and approval time. A request is active from approval until approval time plus its duration. No access MAY exist before approval.
- **FR-010**: What an approval grants MUST be exactly the spec the approver was shown. If the request changes between the approver reading it and approving it, the approval MUST be rejected as stale.

**Keeping a request current**

- **FR-011**: The requester MUST be able to update an active request. Reductions (remove targets, remove verbs, shorten duration, lower session limit) MUST take effect immediately.
- **FR-012**: Expansions (add targets, add verbs, extend duration, raise or remove the session limit) MUST NOT take effect until approved by a user other than the requester, under the same rules as FR-007 to FR-009. The currently approved access MUST continue unchanged while an expansion is pending. Adding a node target MUST require the cluster-level approval of FR-021.
- **FR-013**: Updates MUST NOT interrupt open sessions, MUST be subject to the same limits and namespace policy as new requests, and MUST emit a `RequestUpdated` event with a field-level diff, shown by `kubectl access describe`.
- **FR-014**: The requester MUST be able to mark the request complete (`kubectl access done`), which revokes it.

**Using access**

- **FR-015**: While a request is active, its requester MUST be able to use `exec`, `attach` and `port-forward` with ordinary kubectl commands and no new client flags, on pods covered by the approved targets and verbs. Only the requester gets access under a request.
- **FR-016**: When a session limit is set, a new session MUST be refused once that many sessions have been admitted under the request. The limit MUST hold under simultaneous attempts and across multiple API servers. A session counts once admitted, whether or not it later ends or fails.
- **FR-017**: Revocation (`kubectl access revoke`, or FR-014), expiry, and removal of a target or verb MUST stop new sessions at once and close affected open sessions within 30 seconds. After the end time, new sessions MUST be refused even if cleanup has not yet run.
- **FR-018**: Access decisions MUST depend on the current state of the request. When that state cannot be determined, the decision MUST be to refuse.
- **FR-019**: In namespaces without the JIT label, or when the feature is disabled, the system MUST behave exactly as before. The feature MUST only ever add access, never remove access that RBAC already grants, and MUST NOT grant anything beyond `exec`, `attach` and `port-forward` on covered pods.

**Node targets**

- **FR-020**: Node targets MUST allow only `exec` and `attach`.
- **FR-021**: A node target MUST be approvable only by a cluster-level approver (approval permission across all namespaces), whether or not the namespace runs pods on that node.
- **FR-022**: On approval of a node target, the system MUST create a debug environment on that node for the request, equivalent to `kubectl debug node/<name> --profile=sysadmin`, and remove it when the request ends. It MUST be clearly labelled with the request it belongs to.
- **FR-023**: Creating that debug environment MUST work in namespaces enforcing the `restricted` pod security level, without letting any other user or workload bypass that level.

**Recordings**

- **FR-024**: Every session MUST be recorded. Exec and attach MUST capture stdin, stdout and stderr with timestamps; port-forward MUST capture open/close times, ports and byte counts only.
- **FR-025**: Each session MUST have a unique identity within its request, assigned so that simultaneous sessions never share one. Each recording MUST be linked to its request, session, user and the request's approver.
- **FR-026**: A session MUST NOT be admitted if its recording cannot be started, and MUST be closed if recording can no longer be stored. Starting a session MUST NOT be delayed by bookkeeping; the first prompt MUST appear without waiting for slow storage writes.
- **FR-027**: Recording size MUST be bounded per session and per request, with operator-configurable limits and defaults; reaching a limit closes the session with an explanatory message.
- **FR-028**: `kubectl access replay <request> [--session N]` MUST replay a recording with original timing.
- **FR-029**: Recordings MUST be readable only by the requester, users granted a dedicated recording-reader permission (included in `admin`), and cluster operators. The ordinary `view` role MUST NOT include recordings. `view` MUST include read access to requests, their status, session lists and events.
- **FR-030**: Recordings MUST be protected at least as strongly as Secrets in the same cluster (including encryption at rest where the operator has configured it for Secrets).
- **FR-031**: Recordings MUST be kept for 30 days after the request ends (operator-configurable, default 720h), then removed with the request. Before then, deletion of the request or its recordings by namespace-level users MUST be refused.

**Grant credentials for terminal services**

- **FR-032**: The requester of an active request MUST be able to obtain a credential for it; nobody else, and not for an inactive request.
- **FR-033**: The credential MUST authenticate as the requester, identify the request, and be usable only to open sessions under that request. It MUST be refused for every other operation.
- **FR-034**: Authorization for credential-authenticated sessions MUST use the request's current state, exactly as for kubectl sessions (FR-017, FR-018). Information inside the credential MUST NOT by itself grant access.
- **FR-035**: The credential MUST expire no later than the maximum possible end of the request (approval time plus 8 hours), and MUST NOT need replacing when the request is extended with approval.
- **FR-036**: Issuing a credential and every session opened with it MUST be audited and attributed to the requester and the request.

**Notifications, escalation, observability**

- **FR-037**: Filing, approval, denial, update, expansion approval, revocation, expiry and escalation MUST each emit an event on the request; `kubectl access watch` MUST tail them. An optional operator-configured hook MUST receive the same events as JSON.
- **FR-038**: A sev1 request with no approval or denial after 10 minutes MUST trigger an escalation event and notification, and become approvable by an operator-designated escalation group. The system MUST NOT approve any request automatically.
- **FR-039**: The system MUST expose metrics for request outcomes, approval latency, active sessions, and recording volume.
- **FR-040**: Approval, update, revocation and session start/end MUST appear in the audit log, and each session's event MUST carry the request name and approver identity.

**Rollout and permissions**

- **FR-041**: The feature MUST be off by default behind the `WorkloadAccessRequests` feature gate (Alpha, API server and controller manager), with the authorizer enabled by operator configuration and JIT mode set per namespace by the label `access.k8s.io/mode=jit`.
- **FR-042**: The built-in roles MUST be: `workload-access-requester` (create, read, update, patch requests; obtain credentials), `view` (read requests, not recordings), and `admin` (everything on requests, including approve, revoke and read recordings). No built-in role other than cluster-level ones may approve node targets.
- **FR-043**: Status and approval fields MUST NOT be writable through ordinary updates of a request; only the approval path, the controller and the session recorder may write them.

### Key Entities

- **WorkloadAccessRequest**: One object that is both the request and, once approved, the grant. Holds requester identity (system-set, immutable), targets, verbs, duration, optional session limit, reason, incident reference and severity; status holds conditions (approved, denied, expired, revoked), approver, approval time, pending expansions and the list of sessions.
- **Session**: One exec, attach or port-forward stream under a request: unique identity within the request, user, verb, target, start time, link to its recording.
- **WorkloadAccessRecording**: A stored, access-controlled chunk of a session's captured data, owned by its request and ordered within its session.
- **WorkloadAccessPolicy**: Optional per-namespace tightening limits set by the namespace admin.
- **Grant credential**: Short-lived credential bound to one request and one requester, usable only for opening sessions under that request.
- **Node debug environment**: A privileged pod on a node, created for an approved node request, labelled with that request and removed when it ends.
- **JIT namespace**: A namespace labelled `access.k8s.io/mode=jit` by the cluster operator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a JIT namespace, an engineer can have a request filed, approved by a second person and be in a working shell in under 2 minutes, in at least 90% of rehearsed attempts.
- **SC-002**: Zero sessions are admitted without an approval by a user other than the requester, across all test scenarios, including requests that were updated, tokens used after revocation, and sev1 requests left unanswered.
- **SC-003**: After revocation or expiry, 100% of open sessions are closed within 30 seconds and 100% of new session attempts are refused immediately, for both kubectl and credential-based clients.
- **SC-004**: 100% of admitted sessions have a recording attributable to the request, the requester and the approver; no session runs unrecorded for longer than a defined start-up allowance.
- **SC-005**: With a session limit of N, never more than N sessions are admitted, even when 50 attempts arrive simultaneously across multiple API servers.
- **SC-006**: In any namespace not labelled JIT, or with the gate off, existing behaviour and results of the existing authorization test suites are unchanged.
- **SC-007**: A team lead can approve requests only in their own namespaces: in cross-namespace tests, 100% of attempts to approve, revoke, or read recordings in another team's namespace are refused.
- **SC-008**: A user with only `view` can follow an incident (see requests, sessions, events) but cannot read any recording content.
- **SC-009**: Opening a session adds no more than a barely perceptible delay (under 250 ms at the 95th percentile) compared to the same session without the feature.
- **SC-010**: Design partners can remove standing exec from at least one production namespace each and report no hand-made temporary RoleBindings needed for incident access during the preview.

## Assumptions

### Resolved design conflicts

These are places where the source PRD asked for something that contradicts its own goals. Each was decided in favour of the goal, and should be reviewed by the product owner.

- **Mid-incident updates need approval to expand (PRD FR-9/FR-10).** The PRD let the requester unilaterally add targets, verbs and time on an active request, which would let anyone turn a 30-minute, one-pod approval into 8 hours on everything, breaking G2 (four-eyes). Reductions are immediate; expansions are pending until a different approver approves. This keeps the "no refiling" benefit (one object, one diff, one click) but not the "no waiting" part. Fast approval of the delta is the mitigation.
- **Node targets always need cluster-level approval (PRD FR-16).** A node debug pod is privileged with host PID and filesystem, so it can reach every tenant's data on that node and the kubelet's credentials. Letting a team lead approve it breaks the soft multi-tenant boundary (G3 does not outweigh it), and the "node runs a pod from this namespace" test can be satisfied by the team lead scheduling a pod there. Teams still file their own node requests with no ticket, and cluster operators can delegate the cluster-level approval permission to an on-call group.
- **Recordings are not in `view` (PRD FR-20, §10.1).** Recordings contain everything typed and printed, including secrets, which `view` deliberately cannot read. Incident commanders get a dedicated recording-reader permission; they keep `view` for requests, sessions and events.
- **Credentials carry no authority of their own (PRD §9).** The PRD let a credential's embedded scope authorize access for up to 8 hours regardless of revocation, expiry or reduction, defeating G1 and FR-14. Credentials only identify; the request's live state decides. Refusing when state is unknown means a restarting API server may briefly refuse terminal services, which is accepted as the safer failure.
- **No automatic sev1 approval (PRD §11).** Auto-approval removes the approver, and severity is self-declared by the requester, so it would be a 10-minute bypass of G2. Escalation notifies and widens who may approve; a human still approves.
- **Session counting and identity must be race-free (PRD §7.1, §7.2).** The PRD derived the limit and the recording name from a session count that is only updated after the session starts, so simultaneous sessions could exceed the limit or share one recording name. Requirements FR-016 and FR-025 state the intended behaviour; how is for planning.
- **Recording fails closed (PRD FR-18 with G5).** An unrecorded session defeats G4; the cost is that a storage outage blocks new sessions. The PRD's "never delay the first prompt" is preserved by not waiting on slow writes, only on being able to record.
- **Recordings cannot be deleted early by namespace users (PRD FR-21).** Because namespace admins can both approve and use access, letting them delete the request would let them erase their own sessions.

### Other decisions

- **Standing access via RBAC is outside this feature.** The feature only adds access. Built-in `admin` and `edit` roles already include exec, attach and port-forward, so users holding them in a JIT namespace keep standing access until the operator removes it. The migration guide MUST call this out and provide replacement roles; achieving G1 depends on that onboarding step.
- **`kubectl access` ships in kubectl proper, behind `KUBECTL_ACCESS=1`**, following the PRD's stated leaning (open question 1).
- **Out of scope for Alpha**: request templates (open question 2), spilling recordings to external object storage (open question 3), and `--speed` and search for replay (open question 4). The 256 KiB chunk size is kept as a starting point and may be revisited.
- **Approvers are people.** Approval by service accounts is refused in Alpha; operators who need automated approval must wait for a later stage.
- **Escalation group** is configured by the cluster operator; if none is configured, escalation only notifies.
- **Recording limits** (FR-027) have operator-configurable defaults chosen during planning.
- **No keystroke filtering or DLP**, no new node-side component, and no built-in chat or paging integrations (original non-goals). Port-forward recordings never contain payload.
- **Sessions are per user**: access under a request is for its requester only; teammates needing a shell file their own request.
- **Notification hook** payloads contain only event data, never recording content.
- **Milestones** are as in the PRD: Alpha in v1.39, Beta targeted for v1.41.
- **Dependencies**: existing API server streaming for exec/attach/port-forward, the authorization chain, pod security admission, audit logging, and controller-manager.
