# Feature Specification: Just-in-Time Workload Access Requests

**Feature Branch**: `not-created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Approved Alpha feature for time-bound, human-approved workload and node access with session recording, request updates, and terminal-service support."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and use workload access (Priority: P1)

An engineer in a JIT-enabled namespace requests temporary access to named pods or to pods belonging to a workload. The request explains the incident, identifies allowed actions, and sets an access duration. A different person with approval authority reviews and approves or denies it. After approval, the requester uses their usual Kubernetes workflow for the approved actions and targets.

**Why this priority**: This is the primary incident-response path and replaces standing access with access tied to a specific, time-limited approval.

**Independent Test**: In an opted-in namespace, submit a request, approve it as another user, then verify that the requester can perform an approved action on a covered pod while an unapproved action, target, or user is refused.

**Acceptance Scenarios**:

1. **Given** a JIT-enabled namespace and a requester with permission to file requests, **When** the requester submits a valid request, **Then** the system records the authenticated requester, targets, allowed actions, duration, reason, and any supplied incident details.
2. **Given** a pending request, **When** its requester attempts to approve it, **Then** approval is rejected; **When** a different authorized person approves it, **Then** the approval is attributed to that person and the request becomes active.
3. **Given** an active request, **When** its requester performs an allowed action on a covered pod, **Then** access is granted; **When** the requester attempts an action or target outside the request, **Then** access is refused.
4. **Given** an approved request, **When** its duration is omitted, exceeds eight hours, or is otherwise invalid, **Then** the request uses the one-hour default or is rejected with an actionable explanation, as applicable.
5. **Given** a namespace that is not JIT-enabled, **When** users perform Kubernetes operations, **Then** their existing access behavior is unchanged.

---

### User Story 2 - Review, update, and end an incident request (Priority: P1)

A namespace approver can review pending requests and their incident context, approve or deny them, and revoke active access. During an incident, the requester can add or remove targets, change allowed actions, adjust the duration within the maximum, or mark the request complete without filing a replacement request.

**Why this priority**: Teams need to respond to changing incidents and end access promptly without creating manual role changes or delaying work for a new approval cycle.

**Independent Test**: Approve a request, update its targets and duration as its requester, confirm that the change takes effect for new sessions and is visible to the approver, then revoke or complete the request and verify that new access is refused.

**Acceptance Scenarios**:

1. **Given** a pending request in a team's namespace, **When** an authorized namespace approver reviews it, **Then** the approver can see the requester, target scope, allowed actions, duration, reason, incident reference, and severity before deciding.
2. **Given** an active request, **When** the requester changes its targets, actions, or duration, **Then** the change takes effect for new sessions, a field-level change record is visible to approvers, and already-open sessions continue.
3. **Given** an active request, **When** the requester completes it or an authorized approver revokes it, **Then** no new sessions are admitted and open sessions are closed within 30 seconds.
4. **Given** a request reaches its approved end time, **When** the request expires, **Then** it has the same access-ending effect as revocation.
5. **Given** a namespace policy requires a session limit or restricts duration, actions, or node requests, **When** a request violates that policy, **Then** it is rejected with the applicable constraint identified.

---

### User Story 3 - Review session history (Priority: P1)

An incident commander, teammate, or compliance reviewer who can read a request can see which sessions were opened under it and review their recordings. Engineers can replay interactive sessions with their original timing; reviewers can inspect the connection details captured for port-forward sessions.

**Why this priority**: Reliable, attributable session history is a core audit requirement and lets incident teams understand what happened without relying on a separate bastion record.

**Independent Test**: Open an interactive session and a port-forward session under a request, then verify that a reader of that request can see the named requester and approver, session times, replay the interactive recording, and inspect port-forward metadata.

**Acceptance Scenarios**:

1. **Given** an approved request and an admitted exec or attach session, **When** the session runs, **Then** its input and output are recorded with timestamps and associated with the request, requester, approver, target, and action.
2. **Given** an admitted port-forward session, **When** the connection starts and ends, **Then** the session history includes connection times, port, and byte counts.
3. **Given** a user who can read a request, **When** they view its history, **Then** they can inspect its approval, updates, access-ending event, and session records; users without read permission cannot access that history.
4. **Given** an interactive session recording, **When** a permitted reviewer replays it, **Then** the replay preserves the recorded event order and timing.
5. **Given** recording is unavailable, **When** a new session would otherwise be admitted, **Then** the session is not opened without a recording.
6. **Given** a request has ended, **When** its configured retention period passes (30 days by default), **Then** its recordings are removed.

---

### User Story 4 - Use an engineer's request through a terminal service (Priority: P2)

An engineer using a web console or runbook service obtains a credential tied to their active request. The service uses it to open only the sessions that the engineer's request permits, without requiring the engineer to switch to a different access workflow.

**Why this priority**: Some production users work through a terminal service rather than directly through a command-line client, and must still receive attributable, request-scoped access.

**Independent Test**: Obtain a credential for an active request, use it through a terminal service for an allowed session, then attempt an out-of-scope session and repeat after expiry or revocation.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a terminal-service credential, **Then** the credential is issued only to that requester and is limited to the request's targets and allowed actions.
2. **Given** a valid credential, **When** a terminal service opens an in-scope session for the requester, **Then** the session is authorized and recorded as belonging to that request and requester.
3. **Given** a credential that is expired, revoked, or used outside its request scope, **When** it is presented for access, **Then** access is refused.
4. **Given** a request is extended after its terminal-service credential is issued, **When** the original credential reaches its expiry, **Then** it is not extended automatically and a new credential is required for further access.

---

### User Story 5 - Debug an eligible node during an incident (Priority: P2)

An engineer requests node-level debugging associated with their team's namespace. A namespace approver may approve when that node is running at least one pod from the namespace. If it is not, a cluster operator must approve. The engineer then receives a recorded, time-limited node debugging session.

**Why this priority**: Node failures can block a team's workloads, and the team needs a controlled path to investigate without routine platform-team intervention.

**Independent Test**: Request access to a node with a pod from the namespace and verify namespace approval and recorded access; repeat with a node that has no pod from that namespace and verify that only a cluster operator can approve.

**Acceptance Scenarios**:

1. **Given** node access is allowed by namespace policy and the node runs a pod from the request's namespace, **When** a different authorized namespace approver approves the request, **Then** the requester can open an approved exec or attach session to the node's debugging environment.
2. **Given** the requested node has no pod from the request's namespace, **When** a namespace approver attempts approval, **Then** approval is refused; **When** an authorized cluster operator approves, **Then** the request can become active.
3. **Given** a node request, **When** it asks for port-forward or namespace policy disallows node targets, **Then** it is rejected.
4. **Given** node access is revoked or expires, **When** access ends, **Then** new sessions are refused, open sessions are closed within 30 seconds, and the debugging environment is removed.

---

### User Story 6 - Follow incident decisions and escalation (Priority: P3)

Stakeholders with read access can follow request events, and teams can receive the same events through an operator-configured notification destination. A sev1 request that has no decision after ten minutes is escalated to the team; it still requires a named human approver.

**Why this priority**: Timely visibility helps teams find an approver during an incident and keeps stakeholders informed without making notification delivery a prerequisite for core access.

**Independent Test**: Observe a request through filing, approval or denial, updates, and revocation; verify the events are visible to permitted viewers and delivered to a configured notification destination. Verify that a pending sev1 request escalates after ten minutes without being auto-approved.

**Acceptance Scenarios**:

1. **Given** a request is filed, decided, updated, or revoked, **When** a stakeholder follows its events, **Then** each event identifies the relevant action and request.
2. **Given** a notification destination is configured, **When** one of those events occurs, **Then** a corresponding structured notification is sent.
3. **Given** a sev1 request remains undecided for ten minutes, **When** the escalation interval elapses, **Then** an escalation event and notification are sent, and access remains unavailable until a different named human approves.
4. **Given** requests and sessions have been processed, **When** an operator reviews feature reporting and audit history, **Then** the aggregate request outcomes, approval delay, active session count, recording volume, request identity, and approver identity are available.

### Edge Cases

- A request cannot be approved by its requester, including when the requester and approver use different usernames but the same user identity.
- A request with multiple targets or actions is limited to the intersection of its active scope, namespace policy, and currently valid target ownership or placement.
- If a workload's pods change during an incident, only current pods belonging to that requested workload are covered; unrelated or replacement workloads are not covered.
- If the requester changes a request while a session is open, the open session continues, while new sessions use the updated scope.
- Concurrent sessions must not exceed a configured session limit.
- At expiry or revocation, no new sessions may start and all existing sessions must close within 30 seconds.
- A node request must be re-evaluated against the node's namespace workload relationship when approved; a request without a qualifying pod needs cluster-operator approval.
- If a recording cannot be started or continued, no unrecorded session may be admitted or continue.
- If notification delivery fails, the request event remains available to permitted users and the access decision is not silently changed.
- Namespace policy changes that make an active request invalid prevent new sessions that violate the updated policy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be optional and disabled by default. Namespaces that have not opted in MUST retain their existing access behavior.
- **FR-002**: In an opted-in namespace, an engineer MUST be able to submit an access request for named pods, pods belonging to a Deployment, StatefulSet, DaemonSet, or Job, or an eligible Node.
- **FR-003**: The system MUST identify the requester from the authenticated identity and MUST prevent clients from claiming another requester identity.
- **FR-004**: A request MUST identify its target scope, allowed actions (`exec`, `attach`, and/or `port-forward`), duration, and reason; incident reference and severity (`sev1` through `sev4`) MAY also be provided.
- **FR-005**: A request MUST default to one hour when no duration is supplied and MUST NOT exceed eight hours.
- **FR-006**: A request MAY specify a maximum number of sessions. An unset limit MUST permit any number of sessions during the request's active period; a configured limit MUST prevent additional sessions once reached.
- **FR-007**: The system MUST require a person other than the requester to approve or deny each request before access is granted. The approver MUST be identified in the request history by a stable user identity and name.
- **FR-008**: Namespace approvers MUST be able to decide requests for their namespace. A node request MUST require a cluster operator's approval if the node has no pod from the request's namespace when approval is evaluated.
- **FR-009**: Only the requester and authorized approvers MUST be able to make changes permitted by their roles. The requester MUST be able to update an active request's targets, actions, and duration, within the eight-hour maximum, or mark it complete.
- **FR-010**: An accepted update to an active request MUST apply to new sessions immediately, MUST NOT interrupt open sessions, and MUST produce a field-level history entry visible to approvers.
- **FR-011**: The system MUST allow an authorized approver to revoke active access. Completion, revocation, and expiry MUST prevent new sessions and close open sessions within 30 seconds.
- **FR-012**: In a JIT-enabled namespace, exec, attach, and port-forward access MUST be granted only when an active approved request covers the user, target, and action. Standing permissions alone MUST NOT bypass this requirement.
- **FR-013**: An active request MUST cover only its named pods or pods currently belonging to its named workload targets. Node requests MUST allow only exec and attach.
- **FR-014**: Namespace administrators MUST be able to set policy requiring session limits, capping duration, restricting allowed actions, and enabling or disabling node targets. Requests MUST comply with the applicable policy.
- **FR-015**: A requester MUST be able to obtain a request-bound credential for use by a terminal service while the request is active. The credential MUST be limited to that requester's targets and actions and MUST NOT remain valid beyond eight hours from approval.
- **FR-016**: The system MUST record every admitted session. Exec and attach records MUST capture input and output with timestamps; port-forward records MUST capture connection start and end, port, and byte counts.
- **FR-017**: Session records MUST identify the request, requester, approver, target, action, and session time. A session MUST NOT proceed without recording, and revocation or expiry MUST end any active recorded sessions within 30 seconds.
- **FR-018**: Users permitted to read a request MUST be able to inspect its decisions, updates, and session history. Authorized users MUST be able to replay interactive session records with their original timing and inspect port-forward session metadata.
- **FR-019**: Session records MUST be retained for 30 days after a request ends by default, with a cluster-operator-configurable retention period, and then be removed.
- **FR-020**: Filing, approval, denial, update, revocation, session start, session end, expiry, and escalation MUST be represented in the request's history. An optional cluster-wide notification destination MUST receive the request lifecycle events when configured.
- **FR-021**: A sev1 request with no decision after ten minutes MUST trigger an escalation event and notification when configured. Escalation MUST NOT grant access or replace approval by a different named human.
- **FR-022**: The feature MUST support both direct command-line use and terminal services acting for an engineer, with sessions attributed to the engineer's request.
- **FR-023**: The feature MUST expose aggregate measures of request outcomes, approval delay, active sessions, and recorded session data volume, and MUST include request and approver attribution in relevant audit events.

### Key Entities *(include if data involved)*

- **Workload access request**: A user's time-limited request for specific actions on named pods, workloads, or a node; it contains requester identity, incident context, duration, session limit, decision, approver identity, and lifecycle history.
- **Approval**: A decision by a different authorized person, or by a cluster operator when required for a node request, with a named identity and decision time.
- **Session**: One admitted exec, attach, or port-forward connection associated with an active request, including its user, action, target, start and end times, and recording reference.
- **Session recording**: Timestamped input and output for exec or attach, or connection metadata for port-forward; it is visible according to request read permissions and retained for a configured period.
- **Namespace access policy**: Optional namespace-level constraints on session limits, maximum duration, allowed actions, and node access.
- **Request-bound credential**: A short-lived credential for a terminal service that represents the requester and carries only the request's access scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In an enabled namespace, an engineer and an available approver can complete request, approval, and first authorized session in under two minutes in at least 90% of routine incident-response trials.
- **SC-002**: 100% of access requests that result in access have a recorded approval from a different named human before the first session.
- **SC-003**: 100% of admitted exec, attach, and port-forward sessions are associated with a request and have the required recording or connection metadata.
- **SC-004**: 100% of attempts outside an active request's target or action scope are refused in JIT-enabled namespaces, including attempts supported only by standing permissions.
- **SC-005**: 100% of completed, revoked, or expired requests stop admitting sessions immediately and close their open sessions within 30 seconds.
- **SC-006**: 100% of session recordings remain accessible to authorized readers for the configured retention period and are removed after it expires.
- **SC-007**: Engineers can use both the standard command-line workflow and a terminal service for an in-scope request without changing the request's user or approval attribution.

## Assumptions

- The product is an Alpha, opt-in capability disabled by default; this specification covers the approved JIT namespace access workflow, not replacement of Kubernetes RBAC for other resource operations.
- The four-eyes requirement is a security invariant. The PRD's sev1 timeout auto-approval conflicts with it and with named-human approval; timeout therefore escalates and notifies but does not grant access.
- JIT mode must prevent existing standing permissions from independently granting exec, attach, or port-forward. This interpretation is necessary to meet the stated goal that access exists only through an approved request.
- Changes to an already-approved request take effect immediately for new sessions as specified in the PRD and do not require another approval. Existing sessions continue under the scope that admitted them.
- A namespace approver may approve a node request only when at least one pod from that namespace is on the node at approval time; otherwise a cluster operator decides it.
- The maximum request duration is eight hours, and the terminal-service credential is not renewed automatically when a request is extended.
- Interactive recordings are replayed with original timing. Port-forward history is inspected as connection metadata; command filtering, DLP, and built-in chat or paging integrations are outside Alpha scope.
- For Alpha, the user-facing workflow is part of Kubernetes' command-line experience and is gated as required by the PRD. Recurring request templates and replay speed controls or search are deferred.
- Recordings default to 30 days of retention after a request ends; the cluster operator may configure this period.
- Existing cluster identity, namespace permissions, Kubernetes Events, and audit facilities are assumed to be available to the feature.
