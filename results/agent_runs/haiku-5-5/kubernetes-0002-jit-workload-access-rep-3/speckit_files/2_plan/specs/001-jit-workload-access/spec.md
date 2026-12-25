# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access` (no branch created: the before-specify hook is not configured in this checkout)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Just-in-Time Workload Access (`WorkloadAccessRequest`). Built-in request/approve workflow giving engineers time-bound exec, attach and port-forward access to production workloads and, during node-level incidents, to nodes, with every session recorded. Target KEP Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

## Overview

Platform teams want no standing shell access into production namespaces, while on-call engineers still need a shell quickly during incidents. Today Kubernetes offers only standing access: a group either has `pods/exec` in a namespace or it does not. Teams fill the gap with external bastions and hand-made break-glass RoleBindings, which are inconsistent in approval, expiry and session capture, and sit outside the cluster's audit trail.

This feature adds a built-in request/approve workflow. An engineer files a time-bound request for `exec`, `attach` or `port-forward` access to specific workloads or nodes. A different person approves it. While the request is active, the engineer uses ordinary Kubernetes commands. Every session is recorded and linked to the request, the requester and the approver. Access ends when the request expires or is revoked.

Namespaces that do not opt in behave exactly as they do today.

## Clarifications

### Session 2026-12-24

- Q: Does `WorkloadAccessRequest` grant anything beyond `exec`, `attach` and `port-forward` on covered workloads? → A: No. Pods, Secrets, ConfigMaps and the rest of the namespace keep their existing RBAC (PRD §10.2).
- Q: Does an approval cover requester changes made later in the request's life? → A: Only approved scope is granted. Changes that add scope require a new approval (see Assumption A-2). This resolves a conflict between PRD FR-9/FR-10 and goal G2.
- Q: May the automatic escalation approve a sev1 request? → A: No. Escalation notifies people; access still requires a human approver (see Assumption A-3). This resolves a conflict between PRD §11 and goal G2.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Engineer gets approved pod shell access during an incident (Priority: P1)

An on-call engineer in a JIT namespace is paged. They file a request for `exec` into the affected pod for a fixed duration, with a reason and an incident reference. A teammate with approval rights in that namespace approves it. The engineer then opens a shell in the pod with the normal command. The session is recorded and linked to the request.

**Why this priority**: This is the core value. Without it, nothing else in the feature works, and it is the path that removes standing production shell access.

**Independent Test**: In a namespace labelled as JIT, with the engineer holding only `view` and the request role, file a request for one pod, approve it as a different user, and open one exec session. Verify the session succeeds, a recording exists, and both the requester and approver are recorded on the request. Then let the request expire and verify the next exec is refused.

**Acceptance Scenarios**:

1. **Given** an engineer with `view` and the requester role in a JIT namespace and no standing exec permission, **When** they file a request for `exec` on one pod with a 30-minute duration and a reason, **Then** the request exists in a pending state, and the engineer cannot yet open a session.
2. **Given** a pending request, **When** a different user with approval rights in that namespace approves it, **Then** the request becomes active for 30 minutes from the approval time, and the approver's identity and approval time are recorded on the request.
3. **Given** an active request covering pod P with `exec`, **When** the requester runs an ordinary exec into P, **Then** the session opens without extra client flags and its stdin, stdout and stderr are recorded.
4. **Given** an active request, **When** the requester tries to exec into a pod not covered by the request, **Then** the session is refused and the refusal names the missing target or verb.
5. **Given** an approved request whose duration has passed, **When** the requester tries to open a new exec session, **Then** the session is refused.

---

### User Story 2 - Team lead approves, denies and revokes within their own namespace (Priority: P1)

A team lead holds the admin role in their team's namespace. They see pending requests, approve or deny them, and revoke access once the incident is closed. They have no rights in other teams' namespaces, and no platform team member is involved.

**Why this priority**: Without team-owned approval, the workflow still needs cluster-level staff to grant access, which is the bottleneck the feature exists to remove. Revocation is what makes access time-bound in practice.

**Independent Test**: With two team namespaces, have a team lead in one approve a request in that namespace and confirm they cannot approve, list or revoke requests in the other. Revoke an open session and confirm it closes within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a pending request in namespace N and a team lead with approval rights in N, **When** the team lead approves it, **Then** no cluster operator action is needed and the request becomes active.
2. **Given** a pending request, **When** the approver denies it with a reason, **Then** no access is granted, and the requester sees the denial and its reason.
3. **Given** a request that is the requester's own, **When** the requester tries to approve it, **Then** the approval is rejected, regardless of their roles.
4. **Given** an active request with an open session, **When** the team lead revokes the request, **Then** no new session is admitted and the open session is closed within 30 seconds.
5. **Given** a team lead with approval rights only in namespace A, **When** they try to approve a request in namespace B, **Then** the approval is refused.

---

### User Story 3 - Engineer widens an active request during an incident (Priority: P2)

Mid-incident, the engineer learns the worker pods are also involved. They want to add those pods to their request and extend it by an hour without filing a new request. Changes that only narrow access (removing targets or verbs, shortening the request) take effect at once. Changes that add access are approved by someone other than the requester first. The engineer's current session continues while the change is pending.

**Why this priority**: This is the refiling cost G5 is trying to remove. It matters during real incidents, but it depends on the core approval flow in User Story 1.

**Independent Test**: With an active request that has an open session, add a target and extend the duration. Verify the open session is unaffected, the change is held until a different user approves it, and the approver sees a field-level diff of the change.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester removes a target or shortens the duration, **Then** the change takes effect immediately and an update event with a field-level diff is recorded on the request.
2. **Given** an active request, **When** the requester adds a target, adds a verb or extends the duration, **Then** the added access is not usable until a different user approves the change; the existing approved scope keeps working.
3. **Given** a pending scope change, **When** the approver views the request, **Then** they see the requested change as a field-level diff with the requester's reason.
4. **Given** an open session, **When** any update is applied, **Then** the open session is not interrupted.
5. **Given** a requested extension, **When** the total duration would exceed 8 hours from the original approval, **Then** the update is refused.

---

### User Story 4 - Compliance officer enforces single-session requests (Priority: P2)

A compliance officer requires that requests in a cardholder-data namespace allow exactly one recorded session. The namespace policy forces every new request to declare a session limit, and the limit is enforced for each request.

**Why this priority**: Required by a regulated design partner, but optional for teams without that constraint. It builds on the request flow in User Story 1.

**Independent Test**: With a policy requiring a session limit, try to file a request without one (refused). File one with a limit of 1, open one session, and verify a second session is refused.

**Acceptance Scenarios**:

1. **Given** a namespace policy that requires a session limit, **When** a request without a limit is filed, **Then** it is refused with a message that says a limit is required.
2. **Given** an active request with a limit of 1 and one session already opened, **When** the requester opens a second session, **Then** the second session is refused.
3. **Given** an active request with a limit, **When** two sessions are opened at the same moment and only one slot remains, **Then** exactly one session is admitted.
4. **Given** a namespace policy that restricts verbs or caps duration, **When** a request violates it, **Then** the request is refused with the violated rule named.

---

### User Story 5 - Engineer gets a shell on a node during a node-level incident (Priority: P2)

A researcher's training job is stuck on node `gpu-a17`. They request node access, and their team lead approves it. The request is approved only if at least one pod from that namespace is running on the node. The researcher gets a shell on the node and can look at driver logs.

**Why this priority**: Requested by a design partner for node-level incidents. It has elevated risk and needs the core request flow, so it follows User Stories 1 and 2.

**Independent Test**: With a team namespace that has a pod on node X, request node access to X, have the team lead approve it, and open an exec session on the node debug environment. Then request node access to node Y, which has no pod from that namespace, and verify the team lead cannot approve it.

**Acceptance Scenarios**:

1. **Given** a node that runs at least one pod from namespace N, **When** a team lead of N approves a node request for it, **Then** the approval succeeds without cluster operator involvement.
2. **Given** a node running no pod from namespace N, **When** a team lead of N tries to approve a node request for it, **Then** the approval is refused and a cluster operator must approve it.
3. **Given** an approved node request, **When** the requester opens an exec session, **Then** the session opens in the node-level environment and is recorded like any other session.
4. **Given** a node request, **When** the requester attempts `port-forward` on the node, **Then** the request is refused, since node targets allow only `exec` and `attach`.
5. **Given** an active node request, **When** the last pod from the namespace leaves the node, **Then** the existing approval remains valid until it expires or is revoked.

---

### User Story 6 - Terminal service opens sessions for an engineer (Priority: P2)

A web console, used by an engineer instead of kubectl, has the engineer request access and approves it through the normal flow. Once active, the console obtains a short-lived grant for that request and opens sessions on the engineer's behalf. Sessions are recorded and attributed to the engineer and the approver, the same as kubectl sessions.

**Why this priority**: Required by a managed-Kubernetes design partner whose engineers never use kubectl in production. It reuses the core flow but needs a separate credential path.

**Independent Test**: Obtain a grant for an active request, use it as a bearer credential to open an exec session, and verify the session is attributed to the engineer and recorded. Then revoke the request and verify the same grant is refused.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester asks for a grant for it, **Then** a grant is returned that identifies the requester and the request.
2. **Given** a valid grant, **When** a terminal service uses it to open a session within the request's scope, **Then** the session is recorded and attributed to the requester and approver.
3. **Given** a grant whose request has been revoked or has expired, **When** it is used, **Then** the session is refused, even though the grant's own expiry time has not passed.
4. **Given** a request that is later shortened, **When** the grant is used, **Then** the grant follows the request's current state, not its original lifetime.
5. **Given** a grant for request R, **When** a caller tries to use it to access a different request, **Then** the attempt is refused.

---

### User Story 7 - Stakeholder replays a responder's session after the incident (Priority: P3)

An incident commander with `view` in the namespace, who was not a participant, replays what the responder did during the incident. They read each session's recording with its original timing, for the post-incident review.

**Why this priority**: Important for post-incident review and audit, but not needed to respond to an incident. It can ship after the recording itself works.

**Independent Test**: After a session, have a user with only `view` list the request's sessions and replay one recording with the original timing. Verify the output matches what the responder typed and saw.

**Acceptance Scenarios**:

1. **Given** a completed session with a recording, **When** a user with `view` on the namespace opens the request, **Then** they see each session's requester, approver, target, verb and time range.
2. **Given** a recording, **When** a user replays it, **Then** the output appears with the original timing between chunks.
3. **Given** a user without read access to the namespace, **When** they request the same recording, **Then** it is refused.

---

### Edge Cases

- **Approval reaches a request after it has already expired or been withdrawn**: The approval is refused and the request is not reactivated.
- **Request expires while a session is open**: No new session is admitted; the open session is closed within 30 seconds of expiry.
- **Revocation while a session is opening**: A session that has not been fully established at revocation time is refused. A session that is already established is closed within 30 seconds.
- **Target pod is deleted or replaced during an active request**: A named pod target that no longer exists grants nothing new. A workload target covers current and future pods owned by that workload, so replacement pods are covered without a new request.
- **Workload target is a Job that has finished**: Its finished pods stay covered only for the request's remaining duration; no new pods are created by the Job.
- **Two sessions race against the session limit**: Exactly the allowed number is admitted; the rest are refused.
- **Recording cannot start when a session opens**: The session is refused. Access without a recording is not allowed (G4).
- **Recording storage fails mid-session**: The session is closed and the request records a recording-failure condition visible to approvers and stakeholders. Already-stored chunks remain readable.
- **Namespace label removed while requests are active**: Active requests stay valid until they expire or are revoked. The namespace stops admitting new requests from the time the label is removed.
- **Requester is also the namespace's only team lead**: They cannot approve their own request. The request must be approved by another user, or by a cluster operator for a node target outside the namespace.
- **Approver's rights are removed after approval**: The approved request stays active until it expires or is revoked. The change applies only to future approvals.
- **Sev1 request waits with no decision**: Escalation notifies people as described in FR-024 and does not grant access.
- **Notification hook is unreachable**: Requests, approvals and sessions continue. Events remain available through the cluster's own event stream.
- **Same user files many overlapping requests**: Each request is independent; the session limit and expiry of each apply only to its own sessions.

## Requirements *(mandatory)*

### Functional Requirements

**Filing requests**

- **FR-001**: Any user with permission to create requests in a namespace MUST be able to file a request for that namespace.
- **FR-002**: The system MUST set the requester's identity (username, unique ID and groups) from the authenticated caller. Clients MUST NOT be able to set or change the requester on a request.
- **FR-003**: A request MUST identify one or more targets, each being a pod by name, a workload (Deployment, StatefulSet, DaemonSet or Job) whose current and future pods are covered, or a node.
- **FR-004**: A request MUST declare one or more verbs from `exec`, `attach` and `port-forward`.
- **FR-005**: A request's duration MUST default to 1 hour when omitted and MUST NOT exceed 8 hours.
- **FR-006**: A request MUST carry a free-text reason. An incident reference and a severity (sev1 to sev4) MAY be given, and MUST be shown to approvers.
- **FR-007**: A request MAY declare a maximum number of sessions. When it does not, the number of sessions is unlimited within the duration.

**Approval**

- **FR-008**: A request MUST be approved or denied through a dedicated approval action that only users with approval rights for that namespace can take.
- **FR-009**: The approver MUST be a different user from the requester. A self-approval MUST be rejected, regardless of roles.
- **FR-010**: On approval, the system MUST record the approver's identity and the approval time. The request is active from the approval time for its declared duration.
- **FR-011**: A denial MUST record the denier's identity and a reason, and grant no access.
- **FR-012**: Access MUST NOT be granted by any path before a request is approved by a person other than the requester (four-eyes).

**Scope changes during an incident**

- **FR-013**: While a request is active, the requester MUST be able to remove targets or verbs, and shorten the duration. These changes MUST take effect immediately.
- **FR-014**: While a request is active, a change that adds targets or verbs, or extends the duration, MUST NOT grant new access until a different user approves that change. The already-approved scope MUST remain usable meanwhile.
- **FR-015**: Every change to a request MUST produce a record on the request with a field-level diff, the requester's identity and the time. Approvers MUST be able to see pending changes and their diffs.
- **FR-016**: A change to a request MUST NOT interrupt sessions that are already open.
- **FR-017**: The total duration of a request, including extensions, MUST NOT exceed 8 hours from its original approval.
- **FR-018**: The requester MUST be able to mark a request complete, which revokes it immediately.

**Using access**

- **FR-019**: While a request is active, its requester MUST be able to open `exec`, `attach` and `port-forward` sessions to covered targets with the approved verbs, using the normal command-line workflow and no additional client flags.
- **FR-020**: Access MUST NOT be granted for any verb or target not covered by the approved scope. The refusal MUST name the missing target or verb.
- **FR-021**: When a request has a session limit, a session MUST be refused once the limit has been reached. Sessions opened at the same moment MUST NOT exceed the limit.
- **FR-022**: Revocation or expiry MUST stop new sessions from being admitted and MUST close open sessions of that request within 30 seconds.
- **FR-023**: The feature MUST NOT grant any access other than `exec`, `attach` and `port-forward` on covered targets. Access to Secrets, ConfigMaps, other workloads and the rest of the namespace is unchanged.

**Escalation and notifications**

- **FR-024**: A sev1 request with no approval or denial after 10 minutes MUST trigger an escalation event that notifies the namespace's approvers and the cluster operators. Escalation MUST NOT approve or otherwise grant access.
- **FR-025**: Filing, approval, denial, scope change, revocation, expiry, and escalation MUST each produce an event on the request that can be watched.
- **FR-026**: The cluster operator MAY configure a notification destination that receives the same events in a machine-readable form. Failure to deliver them MUST NOT block requests or sessions.

**Node targets**

- **FR-027**: A request MAY target a node. Node targets MUST allow only `exec` and `attach`.
- **FR-028**: A node request MUST be approvable by a namespace approver only when, at approval time, at least one pod from that namespace runs on the node. Otherwise only a cluster operator may approve it.
- **FR-029**: On approval of a node request, the system MUST provide a node-level environment for the requester, equivalent to the environment `kubectl debug node` gives, and MUST remove it when the request ends.
- **FR-030**: Node-level environments MUST be admitted in namespaces that enforce the restricted Pod Security level, through an exemption limited to the feature's own controller identity.

**Session recording**

- **FR-031**: Every session opened under a request MUST be recorded and linked to the request, the requester, the approver, the verb and the target.
- **FR-032**: Exec and attach recordings MUST capture stdin, stdout and stderr with timestamps. Port-forward recordings MUST capture connection open and close times, the port and byte counts.
- **FR-033**: A session MUST be refused if its recording cannot be started.
- **FR-034**: A recording MUST be readable by anyone who can read the request, and MUST be replayable in the terminal with its original timing.
- **FR-035**: Recordings MUST be kept for 30 days after the request ends, configurable by the cluster operator, and then removed together with the request.
- **FR-036**: Session start and end, approvals, scope changes and revocations MUST appear in the cluster's audit trail with the request identity and the approver's identity on each session's start event.

**Terminal services and grants**

- **FR-037**: The requester MUST be able to obtain a grant for an active request. A grant MUST identify the requester and the request, and MUST NOT grant more than the request's current scope.
- **FR-038**: A grant MUST be usable as a bearer credential for opening sessions, and sessions opened with it MUST be recorded and attributed exactly as kubectl sessions are.
- **FR-039**: A grant MUST stop working when its request is revoked, expires or is completed, regardless of the grant's own expiry time.
- **FR-040**: A grant MUST NOT be usable against any request other than the one it was issued for.
- **FR-041**: Grants MUST NOT be reissued or refreshed automatically when a request changes. A grant's own lifetime MUST be no longer than 8 hours from the original approval.

**Policy and access control**

- **FR-042**: A namespace MAY have a single access policy, set by a namespace admin, that can require a session limit on new requests, cap request duration below 8 hours, restrict the allowed verbs, and disallow node targets.
- **FR-043**: The feature MUST be off by default. A namespace takes part only when a cluster operator labels it for just-in-time mode.
- **FR-044**: In just-in-time namespaces, the cluster operator MUST be able to remove standing exec, attach and port-forward permission from team roles. Namespaces without the label MUST behave as they do today.
- **FR-045**: The request role for engineers MUST cover creating, reading, updating and patching requests, and creating grants. It MUST NOT include approval rights.
- **FR-046**: Read access to requests and their recordings MUST be included in the standard read-only namespace role. Approval and revocation rights MUST be included in the standard namespace admin role, and approval rights MUST be restricted to the namespace of the request.

**Request lifecycle**

- **FR-047**: A request MUST move through pending, active, and ended states: denied, revoked, completed or expired. An ended request MUST NOT be reactivated.
- **FR-048**: Expiry MUST be determined automatically from the approval time and the request's duration, without any user action.

### Key Entities

- **Workload Access Request**: A namespaced request that is both the ask and, once approved, the grant. Holds the requester, targets, verbs, duration, optional session limit, reason, incident reference and severity, approver, approval time, lifecycle state, pending scope changes and its session list.
- **Target**: A pod by name, a workload whose current and future pods are covered, or a node. Each request has one or more.
- **Session**: One exec, attach or port-forward stream opened under a request. Records who opened it, when, the verb, the target and a link to its recording.
- **Recording**: The captured content or connection metadata of one session, stored in ordered pieces and linked to the request, so it is removed when the request is.
- **Grant**: A short-lived bearer credential issued to a requester for an active request, used by terminal services. Ties to one request and its scope at issue time, and is only honored while the request remains active.
- **Access Policy**: An optional per-namespace rule set that constrains requests filed in that namespace.
- **Just-in-Time Namespace**: A namespace labelled by the cluster operator to take part in the workflow.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a usability test with on-call engineers, at least 90% complete request, approval and first shell in under 2 minutes, with the approver responding within 60 seconds.
- **SC-002**: After onboarding, no user in a just-in-time namespace can open an exec, attach or port-forward session without an active approved request. Verified by an access audit across all onboarded namespaces, with zero exceptions.
- **SC-003**: 100% of sessions opened under a request have a recording linked to the request, the requester and the approver.
- **SC-004**: In every revocation and expiry test, open sessions close within 30 seconds, and no new session starts after the request has ended.
- **SC-005**: 100% of self-approval attempts are rejected, and no request is ever active without a different user's approval.
- **SC-006**: Users see no perceptible delay in the time to the first shell prompt caused by recording; the added delay is under 500 milliseconds at the 95th percentile over the baseline without recording.
- **SC-007**: In node-level incidents, 100% of node requests for nodes where the namespace has a pod are approved by the team without cluster operator action.
- **SC-008**: Across the design-partner pilot, the number of standing temporary RoleBindings created for production shell access drops to zero in onboarded namespaces.
- **SC-009**: A terminal service using a grant can open a session in under 2 seconds once the request is active, and the same grant is refused within 30 seconds of revocation.

## Assumptions

The product document leaves the points below open or contains conflicts. Each is a decision taken for this specification, so the owners can review it before planning starts.

- **A-1 — Scope of this specification.** This spec covers the Alpha scope in the PRD (target KEP Alpha v1.39, feature gate `WorkloadAccessRequests`, off by default). Beta items are out of scope: request templates, object-store recording spill, and any Slack or PagerDuty bridge. Non-goals N1 to N4 in the PRD carry over.
- **A-2 — Scope changes need approval (PRD conflict resolved).** PRD FR-9 and FR-10 let the requester add targets, add verbs and extend duration with immediate effect. That conflicts with G2, which requires approval by someone other than the requester before access is granted. Decision: narrowing changes apply immediately; widening changes are held until a different user approves them, while the already-approved scope keeps working. The approval path is the same one used for the original request. Owners should confirm this, since it is the main departure from the PRD text.
- **A-3 — Escalation does not grant access (PRD conflict resolved).** PRD §11 auto-approves a sev1 request as `system:access-escalation` after 10 minutes. That is not a person and conflicts with G2. Decision: escalation notifies the namespace's approvers and the cluster operators, and the request stays pending until a human decides. Owners should confirm; if an automatic path is still wanted, it needs its own four-eyes-style control and a security review.
- **A-4 — Node debug blast radius (security review needed).** A node-level environment with host access can reach workloads from every namespace on that node, not only the requesting team's pods. PRD FR-16 and G3 allow a namespace approver to approve such a request. This specification keeps the PRD design and records the risk here. Before Alpha, the owners should decide whether node targets are on by default, whether they are limited to a cluster-operator-approved allow list, and how the environment is restricted to the namespace's own pods.
- **A-5 — Recording readability.** PRD FR-20 makes recordings readable by anyone with read access to the request. Session content can contain secrets typed or printed during the session. This is accepted for Alpha because the PRD requires it for incident review, but operators should be told about it in the migration guide.
- **A-6 — Recording unit and storage.** Recordings are kept in fixed-size pieces of up to 256 KiB, as the PRD specifies. Storage is the cluster's own store in Alpha. The question of spilling large recordings to an object store is deferred to Beta (PRD open question 3).
- **A-7 — Replay options.** Alpha replay supports original timing and selecting a session. Playback speed control and search are deferred (PRD open question 4).
- **A-8 — CLI placement.** The `kubectl access` commands are the user-facing interface for Alpha, behind an opt-in environment setting, as the PRD leans (open question 1). Whether they live in kubectl proper or in a plugin does not change this specification.
- **A-9 — Recording failure policy.** If a recording cannot start, the session is refused. If storage fails mid-session, the session is closed and the request is marked. This keeps G4 intact at the cost of availability, which is the trade the regulated design partners asked for.
- **A-10 — Session limits and concurrency.** A session limit counts sessions admitted, not sessions still open. Limits apply per request, not per user across requests.
- **A-11 — Grant lifetime and revocation (security trade-off).** The PRD sets grant lifetime to 8 hours from approval, regardless of the request's shorter duration, and lets grants be honored from their own claims when the cluster's view of the request is behind. This specification requires grants to follow the request's current state, so a shortened, revoked or completed request stops its grants even when the grant itself is still valid. If the cluster cannot confirm the request's state, it refuses the session rather than trusting the grant's claims.
- **A-12 — Access for requesters across namespaces.** The engineer's request role is bound per namespace. A requester holds no rights in namespaces where they have not been bound.
- **A-13 — Namespace admin scope.** Approval rights are granted through the namespace admin role per namespace, consistent with the PRD's soft multi-tenant model. Cluster operators can approve any namespace.
- **A-14 — Identity.** Users are identified by the identity provider's username and unique ID. Group membership is recorded on the request but is not used for approval decisions in Alpha.
- **A-15 — Operator tooling.** Cluster operators label namespaces, remove standing exec permissions, and enable the feature gate and authorization configuration. The migration guide that the PRD promises is a deliverable for Alpha, not part of this specification.
- **A-16 — Dependencies.** The feature depends on the cluster's existing authentication, authorization and audit trail, its existing exec, attach and port-forward paths, and its existing namespace and Pod Security mechanisms.
