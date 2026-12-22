# Feature Specification: Just-in-Time Workload Access

**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Approved WorkloadAccessRequest PRD, targeting Kubernetes v1.39 Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open an approved incident session (Priority: P1)

An engineer requests temporary access in production. A team lead reviews the incident context and approves or denies the request. After approval, the engineer uses the ordinary workload access commands.

**Why this priority**: Teams can respond without waiting for a platform operator to grant standing permissions.

**Independent Test**: File and review a request in an opted-in namespace using separate requester and approver identities.

1. **Given** a pending request, **when** the requester attempts to approve it or use it, **then** both actions are refused.
2. **Given** an authorized team lead approves it, **when** the engineer connects to a covered Pod using a granted operation, **then** the session opens and the named human approval appears in audit history.
3. **Given** a denied request or an attempt to connect outside the approved scope, **when** the engineer connects, **then** the request grants no access.
4. **Given** an unused single-session grant, **when** two clients connect simultaneously, **then** at most one opens a session.

### User Story 2 - Manage access during an incident (Priority: P1)

An engineer updates an active request as the incident changes and marks it done afterward. A team lead can revoke access at any time.

**Why this priority**: Responders keep access while investigating, and teams can end it promptly.

**Independent Test**: Open a session, edit the request, then complete or revoke it.

1. **Given** an active session, **when** the requester narrows the scope or changes the duration while the grant remains active, **then** subsequent admissions use the updated grant, the open session continues, and reviewers see the field-level diff.
2. **Given** a proposed expansion to targets, operations, or the approved time window, **when** the requester submits it, **then** the existing grant continues within its current bounds and the expansion requires human approval.
3. **Given** an active session, **when** the grant expires, is revoked, or is marked done, **then** new admissions cease and the session closes within 30 seconds.

### User Story 3 - Review incident activity (Priority: P1)

An incident commander with request read access replays a session and correlates it with the requester, approver, and incident.

**Why this priority**: Reviewers need attributable evidence after the incident.

**Independent Test**: Run recorded sessions for each supported operation and review them under the namespace viewer role.

1. **Given** a completed exec or attach session, **when** a viewer replays it, **then** input and both output streams appear with original timing.
2. **Given** a port-forward session, **when** a viewer reviews it, **then** they see connection times, port and byte counts.
3. **Given** the retention period has elapsed, **when** a viewer looks for the request or its recordings, **then** both have been collected.

### User Story 4 - Connect from a web terminal (Priority: P2)

An engineer obtains a request credential and uses it through a terminal service.

**Why this priority**: Engineers who work from a web console use the same approval and recording workflow.

**Independent Test**: Mint a credential for an active request and use it from a terminal service.

1. **Given** an active grant and its credential, **when** the terminal opens a covered session, **then** the session counts against the request and is attributed to the engineer and approver.
2. **Given** a valid credential and an ended grant or unavailable current authorization state, **when** the terminal tries to connect, **then** session admission is refused.

### User Story 5 - Request node incident access (Priority: P2)

An engineer requests node diagnostics through the same approval and recording workflow.

**Why this priority**: Node-level incidents need an accountable path with a separate authorization boundary.

**Independent Test**: Submit a request for a node hosting a Pod from the team namespace and exercise both namespace and cluster approvers.

1. **Given** a scheduled team Pod, **when** a team lead approves node diagnostics, **then** only namespace-isolated diagnostics are authorized. Host-level access requires a cluster operator's approval.
2. **Given** a node with no team Pod, **when** a team lead attempts approval, **then** cluster-wide approval is required.
3. **Given** an approved node diagnostic session, **when** the grant ends, **then** the session closes within 30 seconds and its temporary diagnostic environment is removed.

### Edge Cases

- Simultaneous connections share one session budget. Failed connection attempts consume no session, and completed sessions continue to count.
- A recreated target with the same name requires approval as a new target. New Pods belonging to the same approved workload are covered.
- Admission is refused if current approval state or recording availability cannot be established. Loss of recording during a session ends the session and leaves attributable evidence of the failure.
- A duration reduction that reaches the expiry boundary ends the grant under the same rules as ordinary expiry.
- Approver and requester must have stable, distinct identities. A missing UID blocks approval.
- A pending emergency request can trigger escalation without changing authorization.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators MUST be able to enable the default-off Alpha feature and opt namespaces into JIT access. The rollout guide MUST cover removal of standing session permissions. With the feature disabled or the namespace outside JIT mode, existing access behavior MUST continue.
- **FR-002**: Authorized requesters MUST be able to file a namespaced WorkloadAccessRequest. The system MUST capture immutable requester username, UID and groups from the authenticated identity. Requests include a reason, one or more targets and operations, optional incident reference, and optional severity from sev1 through sev4.
- **FR-003**: Requests MUST support Pods, Deployments, StatefulSets, DaemonSets, Jobs and Nodes. Workload targets cover current and future Pods belonging to the approved workload in the request namespace. Supported operations are exec, attach and port-forward. Nodes allow exec and attach only.
- **FR-004**: Requests MUST default to one hour, accept positive durations up to eight hours, and support an optional positive session cap. An omitted cap allows any number of sessions during the approved window.
- **FR-005**: Eligible namespace approvers MUST be able to approve or deny requests in their namespace. Approval MUST record a distinct named human's username, UID and approval time. The approved window starts at approval and ends at approval time plus the approved duration.
- **FR-006**: Requesters MUST be able to update their own active requests. Narrowing changes and contextual edits take effect immediately. Scope or time expansions MUST undergo approval before taking effect. Edits MUST publish a field-level diff for reviewers and preserve open sessions while the grant remains active.
- **FR-007**: A JIT session MUST require a current matching grant for the requester, target and operation and MUST respect the session cap across simultaneous admissions. Ordinary workload access commands MUST work without additional client flags.
- **FR-008**: Authorized approvers MUST be able to revoke access and requesters MUST be able to mark their own grants done. Revocation and expiry MUST immediately prevent new admissions and close open sessions within 30 seconds.
- **FR-009**: Namespace-level node approval MUST require a team Pod on the node at approval time and MUST remain within the team's security boundary. A node without a team Pod or any host-level access MUST require cluster-wide human approval. Approved node access MUST use a temporary diagnostic environment removed when the grant ends.
- **FR-010**: Every admitted session MUST have a distinct recording attributable to request, requester, approver, operation, target and start time. Exec and attach capture timestamped input and output streams. Port-forward captures connection open and close, port and byte counts.
- **FR-011**: Request readers MUST be able to list and review associated recordings and replay a selected session with original timing. The system MUST retain recordings and request history for an operator-configurable period, defaulting to 30 days after the request ends, and collect both afterward.
- **FR-012**: An active requester MUST be able to obtain a credential for a terminal service. It MUST grant only session access through the specific request and MUST be checked against current authorization, including revocation, expiry, target scope and session budget. The same credential can be used through approved extensions up to the original eight-hour ceiling.
- **FR-013**: Namespace administration MUST include request review, approval, revocation and policy management. The requester role MUST include creating, reading, watching and editing requests subject to ownership rules and obtaining credentials for owned active grants. The viewer role MUST include reading and watching request history and recordings.
- **FR-014**: A namespace admin MUST be able to define one policy requiring a session cap on new requests, limiting duration and allowed operations, and disabling node targets. Node targets are enabled by default subject to approval constraints.
- **FR-015**: Filing, approval, denial, edit and revocation MUST produce watchable events and be available to an optional operator-configured notification destination. Pending sev1 requests MUST generate an escalation event after ten minutes for human review.
- **FR-016**: Operators MUST have audit records for approval, edits, revocation and session start and end, with session records identifying the request and approver. Operators MUST be able to monitor request outcomes, approval latency, active sessions and recorded bytes.
- **FR-017**: The Alpha command-line workflow MUST support request, list, describe, approve, deny, revoke, done, watch and replay, including selecting a session for replay.

### Key Entities *(include if data involves data)*

- **Workload access request** holds requester identity, targets, operations, duration, incident context, decision, session limit and session history. An approved request represents the grant.
- **Session and recording** link one connection and its captured activity to its request and approval.
- **Grant credential** lets a terminal service act for the requester through a single request.
- **Namespace policy** sets constraints for grants in one namespace.
- **Node diagnostic environment** is a temporary target bound to an approved node request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In at least 95% of incident drills with an available approver, an engineer files a request, gets human approval and opens the first session in under two minutes without a temporary standing permission.
- **SC-002**: In exercises covering CLI and terminal service access, zero sessions open without a current matching grant and distinct human approval. A single-session grant admits at most one connection across simultaneous attempts.
- **SC-003**: In every revocation and expiry drill, no further sessions are admitted and all open sessions close within 30 seconds.
- **SC-004**: Reviewers can retrieve attributable recordings for every successful session in a drill covering all three operations and verify collection after the configured retention period.
- **SC-005**: At least 9 of 10 pilot pairs complete the workload request and approval workflow on their first attempt without platform-team intervention.

## Assumptions

- Alpha targets v1.39 with the WorkloadAccessRequests feature disabled by default. The access workflow ships in kubectl with an explicit Alpha opt-in. Request templates, external recording storage, variable-speed replay and replay search are deferred. Recording chunk sizing is a planning decision.
- Human approval takes precedence over the PRD's automatic sev1 approval and immediate expansion rules. Edits within the approved bounds can take effect immediately. Approved extensions keep the credential usable within its original ceiling.
- Current grant checks and a concurrency-safe session limit take precedence over the PRD's cached-count and token-only authorization proposals.
- The namespace trust boundary takes precedence over the PRD's team-approved privileged host access proposal. Team-approved diagnostics require isolation from the host and other tenants. Host access requires a cluster operator. Alpha adds no node-side component or broad admission exemption.
- JIT session authorization requires a matching grant even if standing session permissions were left in place. Other permissions remain governed by existing authorization. Opt-in rollout depends on operator configuration, stable user identities and human approver coverage.
- Policy changes constrain new requests and proposed expansions. Existing grants can be explicitly revoked. Viewer access includes unredacted recordings, so onboarding covers the sensitivity of captured terminal data.
- Native chat and paging integrations, command filtering and data loss prevention are outside Alpha scope.
