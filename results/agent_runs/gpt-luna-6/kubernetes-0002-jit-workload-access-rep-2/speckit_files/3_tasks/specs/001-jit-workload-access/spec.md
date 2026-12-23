# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `HEAD (no branch)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a built-in, time-bound request and approval workflow for engineers to access production workloads and nodes during incidents, with recorded sessions, namespace-level policy, and support for kubectl and terminal services."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and use temporary workload access (Priority: P1)

An engineer in an opted-in namespace requests access to one or more pods or workloads, selects `exec`, `attach`, or `port-forward`, gives a reason, and asks for a defined duration. A different authorized person approves or denies the request. Once approved, the engineer uses their ordinary workload access commands until the request ends.

**Why this priority**: This is the central journey that removes standing shell access while preserving incident response.

**Independent Test**: In an opted-in namespace, submit a request, approve it as another person, and verify that the requester can use only the approved actions on covered workloads while the request is active. Verify that access is unavailable before approval and after the request ends.

**Acceptance Scenarios**:

1. **Given** an opted-in namespace and an eligible requester, **When** they submit a request with a target, allowed action, reason, and duration, **Then** the request identifies the authenticated requester and is visible to namespace approvers.
2. **Given** a pending request, **When** a different authorized person approves it, **Then** the named approver and approval time are recorded and access becomes available for the approved target and actions.
3. **Given** a pending request, **When** the requester attempts to approve it or an unauthorized person attempts to approve it, **Then** approval is rejected.
4. **Given** an active request, **When** the requester tries an unapproved action or target, **Then** access is denied.
5. **Given** a request whose duration is omitted, exceeds the allowed maximum, or violates namespace policy, **When** it is submitted, **Then** the request uses the documented default or is rejected with an actionable reason.

---

### User Story 2 - Review, revoke, and end a request (Priority: P1)

A namespace approver reviews pending requests, including the requester, requested targets and actions, duration, reason, incident reference, and severity. The approver can approve, deny, or revoke a request. The requester can mark their own request complete.

**Why this priority**: A request must have accountable approval and a clear end to prevent temporary access from becoming standing access.

**Independent Test**: Create a pending request, review its details as an authorized approver, deny or approve it, and verify that revoking or completing an approved request prevents new sessions and closes existing sessions within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** an approver views it, **Then** all information needed to make an informed decision is displayed, including requested targets, actions, session limit, incident reference, and severity when provided.
2. **Given** a pending request, **When** an authorized approver denies it, **Then** no access is granted and the denial is recorded and visible to relevant namespace readers.
3. **Given** an active request, **When** an authorized approver revokes it or its requester marks it complete, **Then** no new sessions are admitted and open sessions close within 30 seconds.
4. **Given** a request that reaches its approved end time, **When** it expires, **Then** it has the same access-ending effect as revocation.
5. **Given** a pending sev1 request with no decision for 10 minutes, **When** the escalation rule runs, **Then** the automated approval is attributed to the escalation identity and an escalation event is visible to the team.
6. **Given** a request event and an operator-configured notification destination, **When** the request is filed, approved, denied, updated, or revoked, **Then** the corresponding event is sent to that destination.

---

### User Story 3 - Adapt access as an incident changes (Priority: P2)

While a request is active, its requester can add or remove targets, change requested actions, and extend or shorten the duration within the maximum limit. Changes take effect for future sessions immediately, while sessions already in progress continue unless the request is revoked or expires.

**Why this priority**: Incidents evolve, and updating a request avoids waiting for a new approval workflow while keeping access scoped.

**Independent Test**: Update an active request, verify the changed scope applies to new sessions immediately, verify existing sessions continue, and verify namespace readers can inspect the change history.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester changes targets, actions, or duration within allowed limits, **Then** the new terms apply to subsequent sessions immediately without another approval.
2. **Given** a request update, **When** an approver or teammate reviews its history, **Then** they can identify which fields changed and the resulting values.
3. **Given** an active session under a request, **When** the requester makes a routine scope update, **Then** the session remains open.
4. **Given** a request update that exceeds the maximum duration or violates namespace policy, **When** the requester submits it, **Then** the update is rejected and the current request remains in effect.

---

### User Story 4 - Record and review incident sessions (Priority: P1)

Every session opened under an approved request is recorded and tied to the request, requester, approver, target, action, and time. Namespace readers who can view the request can review its recordings, and an incident commander can replay a session with its original timing.

**Why this priority**: Session history supports incident review, accountability, and compliance without requiring a separate bastion record.

**Independent Test**: Open each supported action under a request, review the corresponding session history as a namespace reader, replay recorded interactive sessions, and verify that recordings remain available for the configured retention period after the request ends.

**Acceptance Scenarios**:

1. **Given** an interactive session using `exec` or `attach`, **When** it is opened under an active request, **Then** its input, output, and timestamps are recorded and attributed to the request and named users.
2. **Given** a `port-forward` session, **When** it opens and closes, **Then** its connection times, ports, and byte counts are recorded and attributed to the request.
3. **Given** a namespace reader with permission to read the request, **When** they review its history, **Then** they can inspect session details and replay available recordings.
4. **Given** a recording reaches the configured retention limit after its request ends, **When** retention cleanup occurs, **Then** the recording and ended request history are removed.

---

### User Story 5 - Request node access during a node incident (Priority: P2)

An engineer can request `exec` or `attach` access to a node relevant to their team's incident. A namespace approver may approve when the node is running at least one pod from that namespace at approval time. Otherwise, a cluster operator must approve. Once approved, the engineer can inspect the node through the request's temporary node access environment.

**Why this priority**: Node-level problems affect workloads directly, and teams need a path to investigate without waiting for platform staff when their workloads are on the node.

**Independent Test**: Submit a node request for a node running a pod from the requester's namespace and verify namespace approval is sufficient. Repeat for a node with no pod from that namespace and verify cluster-operator approval is required. Verify node access ends with the request.

**Acceptance Scenarios**:

1. **Given** a node target and a pod from the request namespace is running on that node, **When** a namespace approver approves the request, **Then** the requester receives only the approved `exec` or `attach` access for the request duration.
2. **Given** a node target with no pod from the request namespace at approval time, **When** a namespace approver attempts to approve it, **Then** the approval is insufficient and a cluster operator is required.
3. **Given** a node target, **When** the requester asks for `port-forward`, **Then** the request is rejected.
4. **Given** an active node request that ends, **When** it is revoked, completed, or expires, **Then** node access is removed and its temporary environment is cleaned up.

---

### User Story 6 - Use a terminal service on an engineer's behalf (Priority: P2)

An engineer can use a web terminal or runbook service to open a session under their approved request. The service presents a short-lived credential that preserves the engineer's identity and request scope, so the service does not need standing workload access of its own.

**Why this priority**: Some production users access workloads through managed tools rather than directly through a command-line client.

**Independent Test**: Obtain a credential for an active request, use it through a terminal service to open an allowed session, and verify that a credential for an expired or otherwise inactive request cannot open a session.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester obtains a credential for a terminal service, **Then** it represents the requester and is scoped to that request's targets and actions for no more than eight hours after approval.
2. **Given** a terminal-service credential, **When** it is used for an action outside its scope or after its validity ends, **Then** access is denied.
3. **Given** an active session opened through a terminal service, **When** it is recorded, **Then** the recording and audit history identify the requester and associated request.

---

### User Story 7 - Set namespace guardrails and monitor access (Priority: P3)

A cluster operator enables the feature and opts namespaces into just-in-time access. Namespace admins can set guardrails for duration, session limits, allowed actions, and node requests. Operators can monitor request outcomes, approval time, active sessions, and recording volume.

**Why this priority**: Namespace guardrails let teams adopt the workflow within their risk limits, while operators need visibility to manage the feature across the cluster.

**Independent Test**: Enable and opt in a namespace, apply each available policy limit, and verify that nonconforming requests or updates are rejected. Confirm that operators can review the required activity measures and that a namespace not opted in retains its existing behavior.

**Acceptance Scenarios**:

1. **Given** the feature is enabled by an operator, **When** that operator opts a namespace in, **Then** just-in-time rules apply in that namespace; namespaces not opted in retain their existing access behavior.
2. **Given** a namespace policy that requires a session limit, restricts actions, caps duration, or disallows node requests, **When** a request or update conflicts with any limit, **Then** it is rejected with the applicable reason.
3. **Given** an operator monitoring the feature, **When** they review activity measures, **Then** they can see request outcomes, approval latency, active sessions, and recording volume.

### Edge Cases

- A namespace without just-in-time mode enabled continues to use its existing access rules.
- A request cannot grant access to workloads or actions beyond those it explicitly covers; supported workload targets are Deployments, StatefulSets, DaemonSets, and Jobs, and include their current and future pods while the request remains active.
- A request with a session limit refuses additional sessions after the limit is reached; when no limit is set, sessions are limited by the request's active period.
- If namespace policy requires a session limit, maximum duration, allowed actions, or node-target setting, requests that do not meet that policy are rejected.
- Node placement is checked when a node request is approved. If the node has no pod from the request namespace at that time, cluster-operator approval is required.
- A session already in progress is not interrupted by a routine request update, but it is closed by revocation or expiry within 30 seconds.
- If a sev1 request receives no human decision within 10 minutes, the configured escalation rule automatically approves it and emits an escalation event. This is the explicitly scoped exception to the human-approval rule.
- A terminal-service credential cannot broaden the request scope, preserve access after request revocation, or be used to act as a different requester.
- Recordings of interactive sessions contain input and output; port-forward recordings contain connection metadata and byte counts rather than forwarded content.
- Recording access follows request read access, and recordings are removed after the configured retention period.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An operator MUST be able to enable just-in-time workload access for the cluster and opt individual namespaces into the feature. Namespaces not opted in MUST retain their existing access behavior.
- **FR-002**: A user with request permission in an opted-in namespace MUST be able to request access to named pods, Deployments, StatefulSets, DaemonSets, and Jobs, and, when allowed by policy, nodes.
- **FR-003**: A workload target MUST cover its current and future pods for the duration of the request.
- **FR-004**: A requester MUST be able to select one or more of `exec`, `attach`, and `port-forward` for workload targets. Node targets MUST allow only `exec` and `attach`.
- **FR-005**: A request MUST identify its authenticated requester, requested targets and actions, duration, and reason. It MAY include an incident reference, severity, and session limit.
- **FR-006**: The request duration MUST default to one hour and MUST NOT exceed eight hours. Namespace policy MAY set a lower maximum duration.
- **FR-007**: A request MUST be approved or denied by a person authorized for the request's namespace before access is granted. A requester MUST NOT approve their own request.
- **FR-008**: An approval MUST record the approver's identity and the approval time. A denial MUST be recorded and visible to relevant namespace readers.
- **FR-009**: The requester MUST be able to update targets, actions, and duration while a request is active, subject to the maximum duration and namespace policy.
- **FR-010**: An accepted request update MUST take effect immediately for new sessions, MUST NOT interrupt existing sessions, and MUST produce a reviewable field-level change history.
- **FR-011**: The requester MUST be able to mark their request complete, and an authorized approver MUST be able to revoke it.
- **FR-012**: While a request is active, the requester MUST be able to use ordinary workload access commands for only the covered targets and approved actions.
- **FR-013**: If a session limit is set, the system MUST deny new sessions after the limit is reached. Namespace policy MAY require a session limit for new requests.
- **FR-014**: Revocation, completion, or expiry MUST prevent new sessions and close existing sessions within 30 seconds.
- **FR-015**: A namespace approver MAY approve a node request only when at least one pod from that namespace is running on the target node at approval time. If not, a cluster operator's approval MUST be required.
- **FR-016**: Each session MUST be recorded and linked to its request, requester, approver, action, target, and start and end times. Interactive session input and output MUST be recorded with timestamps; port-forward sessions MUST record connection times, ports, and byte counts.
- **FR-017**: A user who can read a request MUST be able to read its session history and recordings, subject to the request's configured retention period.
- **FR-018**: Users MUST be able to replay an interactive recording with its original timing.
- **FR-019**: Recordings MUST be retained for 30 days after a request ends by default. An operator MUST be able to configure the retention period, after which recordings and ended request history are removed.
- **FR-020**: Only the requester MUST be able to obtain a credential for an active request for use by a terminal service. The credential MUST preserve requester identity, MUST be limited to the request's targets and actions, and MUST expire no later than eight hours after approval.
- **FR-021**: Filing, approval, denial, update, revocation, session start, and session end MUST be available in the request's event history. Operators MUST be able to configure an external notification destination for those events.
- **FR-022**: If a sev1 request has received no human approval or denial within 10 minutes, the escalation rule MUST automatically approve it and create an escalation event identifying the automated decision.
- **FR-023**: Namespace policy MUST be able to require a session limit, set a maximum duration up to eight hours, restrict allowed actions, and allow or disallow node targets.
- **FR-024**: The system MUST provide operators with counts of requests by result, approval latency, active session counts, and recording volume, and MUST include request and approver attribution in audit records for sessions.

### Key Entities *(include if feature involves data)*

- **Workload access request**: The request and its resulting time-bound access grant, including requester, targets, actions, duration, reason, incident context, session limit, decision, status, updates, and session history.
- **Approval decision**: An approval or denial associated with a request, including the decision maker and time. An automated sev1 escalation decision is explicitly distinguishable from a human decision.
- **Session**: One authorized `exec`, `attach`, or `port-forward` connection opened under a request, including requester, approver, target, action, times, and recording reference.
- **Recording**: A retained record of interactive session input and output or port-forward connection metadata, associated with one session and request.
- **Namespace access policy**: Optional namespace-level limits on session count, duration, actions, and node targets.
- **Terminal-service credential**: A short-lived credential tied to a requester and active request, with scope limited to that request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In incident-response exercises, a requester and designated approver can complete filing, approval, and opening the first allowed session within two minutes in at least 90% of trials.
- **SC-002**: 100% of attempts to use workload access in an opted-in namespace without an active matching request are denied.
- **SC-003**: 100% of sessions opened under a request have a reviewable record linked to the request, requester, approver or escalation decision, target, action, and timestamps.
- **SC-004**: Revocation, completion, and expiry prevent new sessions immediately and close open sessions within 30 seconds.
- **SC-005**: Namespace approvers can make an approval decision without cluster-operator involvement for requests within their namespace and policy, including node requests when the namespace has a pod on the node.
- **SC-006**: Authorized terminal services can open sessions using the engineer's request scope, and cannot open sessions outside that scope or after the request is no longer active.
- **SC-007**: Request recordings remain reviewable to authorized namespace readers for the configured retention period and are removed when that period ends.

## Assumptions

- Alpha is off by default cluster-wide, and operators explicitly enable the feature and opt namespaces into just-in-time access.
- The command-line experience is provided as a built-in `kubectl access` command in Alpha, following the PRD's stated leaning.
- Ordinary RBAC remains in force outside the just-in-time workload actions covered by this feature; the feature does not grant access to other workload data or namespace resources.
- Namespace request readers include teammates and incident commanders with the namespace's view access. This also permits them to read session recordings.
- `exec` and `attach` recordings include input and output; `port-forward` recordings preserve connection metadata and byte counts, not forwarded application payloads.
- A user-provided sev1 severity triggers an automated approval after 10 minutes without a decision. This explicit PRD escalation rule is treated as an exception to the otherwise mandatory human approval requirement and is attributed to the escalation identity.
- Changes to an active request's targets or actions are not sent for a second approval; they take effect immediately for new sessions as specified in the PRD.
- The requester's access after a routine update applies to future sessions immediately; existing sessions continue unless the request ends.
- Recording and ended-request history retention defaults to 30 days and is configurable by the cluster operator.
- A terminal service acts on behalf of an engineer and does not receive independent or reusable standing access through this feature.
- The PRD sets a two-minute access goal but not a pass-rate threshold, so 90% of incident-response exercise trials is used as the measurable success threshold.

