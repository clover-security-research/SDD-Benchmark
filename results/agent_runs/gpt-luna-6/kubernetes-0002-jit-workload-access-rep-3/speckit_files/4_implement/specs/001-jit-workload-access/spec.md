# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: _Not set (repository is on detached HEAD)_

**Created**: 2026-12-22

**Status**: Draft

**Input**: User-provided approved PRD for Just-in-Time Workload Access (`WorkloadAccessRequest`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and use workload access (Priority: P1)

An on-call engineer in a namespace configured for just-in-time access submits a request to use specified production workloads. A different, authorized person reviews and approves it. The requester can then use the approved access with their normal workload access workflow until the grant expires or is revoked.

**Why this priority**: This is the core incident-response path and replaces standing production shell permissions with time-limited, attributable access.

**Independent Test**: In an opted-in namespace, submit a request, approve it as a second user, and verify the requester can access only the approved targets and actions for the approved period.

**Acceptance Scenarios**:

1. **Given** a requester can submit requests in an opted-in namespace, **When** they request approved actions on a workload, **Then** the request records their authenticated identity and the requested scope, duration, and reason.
2. **Given** a pending request, **When** a different authorized user approves it, **Then** the requester gains the approved access and the approval records the approver's identity and time.
3. **Given** a pending request, **When** its requester attempts to approve it, **Then** the approval is rejected and no access is granted.
4. **Given** a request that is pending, denied, expired, revoked, or outside its approved scope, **When** the requester attempts a workload action, **Then** the request grants no access for that action.

---

### User Story 2 - Adjust or end an active request (Priority: P1)

During an incident, the requester updates the targets, actions, or duration as the investigation changes, or marks the request complete when access is no longer needed. Approvers can review the recorded changes and revoke access.

**Why this priority**: Responders need to adapt their access without waiting through a second approval cycle, while teams need a clear record and a way to end access promptly.

**Independent Test**: Update an active request and confirm the change is visible to approvers and affects future sessions; then complete or revoke it and confirm new sessions are denied and open sessions close within the specified limit.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester adds or removes targets, changes allowed actions, or changes its duration within policy limits, **Then** the change takes effect for new sessions, an update event shows the field-level changes, and already-open sessions continue.
2. **Given** an active request, **When** its requester marks it complete or an authorized approver revokes it, **Then** no new session is admitted and existing sessions close within 30 seconds.
3. **Given** an active request, **When** its approved duration elapses, **Then** it expires, no new session is admitted, and existing sessions close within 30 seconds.

---

### User Story 3 - Review incident sessions (Priority: P2)

A teammate or incident commander who can view the request reviews its session history and replays a session to understand the actions taken during the incident.

**Why this priority**: Session history supports incident review, accountability, and the stated compliance needs.

**Independent Test**: Open a recorded request as a user who can view it, inspect its sessions, and replay a selected session with the original timing.

**Acceptance Scenarios**:

1. **Given** a recorded request, **When** an authorized viewer inspects it, **Then** they can identify each session's requester, approver, action, target, and start and end times.
2. **Given** an authorized viewer selects an exec or attach session, **When** they replay it, **Then** its captured input and output are presented with timestamps and original timing.
3. **Given** an authorized viewer selects a port-forward session, **When** they inspect its recording, **Then** they can see connection open and close times, port, and byte counts.
4. **Given** a user who cannot view the request, **When** they attempt to view its request or recordings, **Then** access is denied.

---

### User Story 4 - Request node-level incident access (Priority: P2)

An engineer requests access to a node involved in their team's incident. A namespace approver can approve when that node runs a pod from the namespace; otherwise a cluster operator must approve. After approval, the engineer can open a node diagnostic session under the same request.

**Why this priority**: Teams can investigate node-related incidents without routinely waiting for the platform team, while cluster-wide access remains subject to cluster-operator approval.

**Independent Test**: Request a node with a workload from the namespace present and verify namespace approval enables node diagnostics; repeat with no such workload and verify only a cluster operator can approve.

**Acceptance Scenarios**:

1. **Given** a node running at least one pod from the request's namespace, **When** a namespace approver approves the request, **Then** the requester can use only exec or attach access to that node's diagnostic environment.
2. **Given** a node with no pod from the request's namespace, **When** a namespace approver attempts to approve the request, **Then** approval is rejected unless the approver has cluster-wide approval authority.
3. **Given** a namespace policy that disallows node targets, **When** a requester submits a node-target request, **Then** the request is rejected.

---

### User Story 5 - Use an approved request through a terminal service (Priority: P2)

An engineer uses a web terminal or runbook service that acts on their behalf. The service receives a credential scoped to the engineer's approved request and uses it to open sessions without changing the request's requester identity.

**Why this priority**: Customers who use managed terminals need the same approval and recording guarantees as direct command-line users.

**Independent Test**: Obtain a request-scoped credential for an active request, use it through a terminal service, and verify the resulting session is attributed to the requester and constrained by the request.

**Acceptance Scenarios**:

1. **Given** an active approved request, **When** the requester obtains a credential for a terminal service, **Then** it represents that requester and is limited to the request's targets and actions.
2. **Given** a request-scoped credential, **When** it is used after the request expires or is revoked, **Then** it cannot open a new session.
3. **Given** a terminal-service session opened under a request, **When** the request's session history is reviewed, **Then** the session is attributed to that request, requester, and approver.

---

### Edge Cases

- A request must be rejected if its duration is zero, negative, greater than the configured namespace maximum, or greater than eight hours.
- A request must be rejected if it contains an unsupported action, or if a namespace policy does not allow one of its requested actions or targets.
- A workload target covers its current and future pods; a pod that does not belong to the named workload must not be treated as covered.
- If a request has a maximum session count, concurrent attempts must not result in more sessions than that limit.
- Expiry, revocation, or completion while a session is opening must prevent a session from continuing beyond the revocation limit.
- Updating an active request cannot extend its duration beyond eight hours or the namespace policy's maximum.
- Node approval eligibility is evaluated when approval is attempted. If no pod from the request namespace is on the node then, a namespace approver cannot approve it.
- A request-scoped credential cannot grant more access than the request and cannot permit new sessions after request revocation or expiry.
- Requests in namespaces that have not opted in, and all requests while the feature is disabled, must not change existing access behavior.
- A notification delivery failure must not grant access or change a request's approval state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default. When disabled, or in a namespace that has not opted into just-in-time access, existing access behavior MUST remain unchanged.
- **FR-002**: A user with request permission in an opted-in namespace MUST be able to submit a request for one or more pods, Deployments, StatefulSets, DaemonSets, Jobs, or Nodes.
- **FR-003**: The system MUST record the authenticated requester's username, unique identity, and groups. A requester MUST NOT be able to set or change this identity.
- **FR-004**: A request MUST specify one or more of `exec`, `attach`, and `port-forward`. Its duration MUST default to one hour and MUST NOT exceed eight hours or a stricter namespace policy limit.
- **FR-005**: A request MUST accept a free-text reason and optional incident reference and severity from `sev1` through `sev4`.
- **FR-006**: A request MAY set a maximum number of sessions. When omitted, the number is unlimited for the request's active period. Namespace policy MUST be able to require a maximum.
- **FR-007**: Only a user authorized to approve requests in the request's namespace or at cluster scope MUST be able to approve or deny a request. Approval MUST record the approver's username, unique identity, and approval time.
- **FR-008**: The requester MUST NOT approve their own request. Approval MUST come from a different authenticated user identity.
- **FR-009**: Access MUST begin only after human approval and MUST end at the approved expiry, revocation, or requester completion. A sev1 request MUST NOT be automatically approved.
- **FR-010**: While a request is active, its requester MUST be able to add or remove targets, change allowed actions, and extend or shorten its duration within the eight-hour and namespace policy limits. Updates MUST apply to new sessions immediately and MUST NOT interrupt sessions already open.
- **FR-011**: Each update to an active request MUST emit an event that identifies the changed fields and values, and approvers MUST be able to review those changes.
- **FR-012**: The requester MUST be able to mark an active request complete. Authorized approvers MUST be able to revoke it.
- **FR-013**: The requester MUST be able to perform ordinary exec, attach, and port-forward actions on pods covered by an active request, limited to the request's actions and targets. Workload targets MUST cover their current and future pods.
- **FR-014**: When the request's maximum session count is reached, the system MUST refuse additional sessions under that request.
- **FR-015**: On expiry, revocation, or requester completion, the system MUST admit no new sessions and MUST close existing sessions within 30 seconds.
- **FR-016**: Node targets MUST permit only exec and attach. A namespace approver MUST be able to approve a node target only when a pod from the request namespace is running on that node at approval time. Otherwise, cluster-wide approval authority MUST be required.
- **FR-017**: An approved node target MUST provide the requester a node diagnostic environment associated with the request and limited to the approved node.
- **FR-018**: Every session MUST have a recording. Exec and attach recordings MUST capture input, standard output, and error output with timestamps. Port-forward recordings MUST capture connection open and close, port, and byte counts.
- **FR-019**: An authorized viewer MUST be able to replay a session recording with its original timing and select an individual session when a request has multiple sessions.
- **FR-020**: Anyone authorized to read a request MUST be able to read its session history and recordings. Users without request-read permission MUST NOT be able to read them.
- **FR-021**: Requests and their recordings MUST be retained for 30 days after the request ends by default. Cluster operators MUST be able to configure the retention period, after which the ended request and its recordings are removed.
- **FR-022**: A requester MUST be able to obtain a short-lived credential for an active request for use by a terminal service. The credential MUST represent the requester, be scoped to the request's targets and actions, expire no later than eight hours after approval, and not require renewal solely because the request is updated. It MUST NOT authorize new sessions after request expiry or revocation.
- **FR-023**: Filing, approval, denial, update, revocation, session start, and session end MUST be attributable in the request history and audit record. The request identity and approver identity MUST be associated with each session audit record.
- **FR-024**: Filing, approval, denial, update, and revocation MUST produce request events. An operator-configured notification destination MUST be able to receive these events. A sev1 request with no human decision for ten minutes MUST emit an escalation notification without granting access.
- **FR-025**: Namespace policy MUST be able to require a session maximum, set a maximum duration no greater than eight hours, restrict allowed actions, and disallow node targets. Node targets MUST be allowed by default unless namespace policy disallows them.
- **FR-026**: The feature MUST provide request creation, listing, approval, denial, description, revocation, completion, event watching, and session replay workflows for command-line users. Existing workload commands MUST be usable for approved sessions without extra per-session flags.
- **FR-027**: The feature MUST support terminal services acting for an engineer with the engineer's request-scoped credential, with sessions recorded under the engineer's request and identity.

### Key Entities *(include if feature involves data)*

- **Workload access request**: A namespaced request and, after approval, a time-limited grant. It records requester identity, targets, actions, duration, reason, optional incident details, optional session limit, approval decision, state changes, and session history.
- **Target**: A pod, supported workload, or node to which the request applies. Workload targets include current and future pods belonging to that workload.
- **Session**: One exec, attach, or port-forward connection opened under an active request. It records the requester, target, action, timing, and associated recording.
- **Recording**: A time-ordered record of an individual session's input and output, or the connection metadata for a port-forward session. It follows the request's access controls and retention period.
- **Namespace policy**: Optional per-namespace constraints on session limits, duration, allowed actions, and node targets.
- **Request-scoped credential**: A short-lived credential that allows a terminal service to open sessions for the requester within the active request's scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a namespace with an available approver, an engineer can submit a request, receive human approval, and open a first session in under two minutes.
- **SC-002**: 100% of sessions opened under an approved request have a recording linked to the request, requester, and approver.
- **SC-003**: 100% of attempts to access an unapproved, expired, revoked, completed, or out-of-scope target are denied.
- **SC-004**: After a request is revoked, completed, or expired, all new session attempts are denied immediately and all existing sessions end within 30 seconds.
- **SC-005**: A request configured with a session maximum never results in more sessions than that maximum, including when sessions are opened concurrently.
- **SC-006**: Authorized teammates can locate and replay a request's recorded sessions without asking the requester or approver to provide separate access.
- **SC-007**: Requests and associated recordings remain available for the configured retention period and are removed after it ends.
- **SC-008**: A terminal-service session is attributed to the same requester and request as a session opened directly by that requester, while remaining within the same target and action limits.

## Assumptions

- Namespace opt-in is an explicit operator-controlled choice. Teams remove standing workload shell permissions as part of opting in; the feature does not rewrite unrelated namespace permissions.
- The four-eyes requirement takes precedence over the PRD's conflicting sev1 auto-approval statement. A sev1 request that has no decision after ten minutes generates an escalation notification but remains inaccessible until a human other than the requester approves it.
- An approved requester may update an active request as described in the PRD. Such changes affect future sessions immediately and do not require a second approval; existing sessions continue.
- For Alpha, request management is included as built-in `kubectl access` commands. Existing exec, attach, and port-forward invocations require no new flags.
- A namespace policy can further restrict but cannot expand the global eight-hour maximum or the supported actions and targets.
- Recordings are accessible under the same permissions as their request. The default retention period is 30 days after the request ends and can be changed by a cluster operator.
- A node diagnostic session means the requester can inspect and troubleshoot the approved node, including its host processes, network, and filesystem, through an environment associated with the request.
- The request credential expires no later than eight hours after approval, does not need to be replaced after an allowed request update, and cannot bypass the request's active state.
- Recurring request templates, replay speed controls, recording search, and recording storage outside the cluster are outside the Alpha scope.
