# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached checkout at `d576041686e`

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Just-in-Time Workload Access PRD for Kubernetes v1.39 Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and use incident access (Priority: P1)

An on-call engineer requests temporary access to production workloads. A team lead reviews the reason, approves the request, and can revoke it from the access history. The engineer uses the usual interactive commands.

**Why this priority**: Teams can remove standing production access and respond without waiting for a platform administrator.

**Independent Test**: In an enrolled namespace, give an engineer request permissions and a separate lead approval permissions. Exercise the request from filing to revocation.

**Acceptance Scenarios**

1. **Given** a pending request, **when** the requester tries to approve or use it, **then** access is refused. When a different authorized human approves it, the requested actions become available on covered workloads.
2. **Given** an approved request with a one-session limit, **when** two session opens contend for the last slot, **then** at most one opens and its history identifies the requester and approver.
3. **Given** an active session, **when** the request expires, is revoked by an approver, or is completed by the requester, **then** new sessions are refused and the open session closes within 30 seconds.
4. **Given** a pending request, **when** an approver denies it, **then** it never becomes usable. A critical request awaiting a decision for ten minutes escalates to humans and remains pending.

### User Story 2 - Keep an incident request current (Priority: P1)

An engineer updates the request when the affected workloads change. The approver can inspect each change.

**Why this priority**: Incident scope changes while engineers are working.

**Independent Test**: Open a session, update the request, and compare subsequent access with the review history.

**Acceptance Scenarios**

1. **Given** active access, **when** the requester removes a target or action, or shortens the duration while the request stays active, **then** the change applies to subsequent opens and existing sessions continue.
2. **Given** active access, **when** the requester adds a target or action or extends the duration, **then** the additional access requires human approval. The current approval remains usable within its effective scope and expiry, and the review history shows the field-level difference.

### User Story 3 - Review recorded sessions (Priority: P1)

An incident commander with namespace read access reviews a finished session and traces it to the approval.

**Why this priority**: Auditors and incident reviewers need attributable, replayable evidence.

**Independent Test**: Open interactive and forwarding sessions using an approved request, then review their history as an authorized viewer.

**Acceptance Scenarios**

1. **Given** recorded interactive sessions, **when** the viewer selects a session for replay, **then** it plays at the original timing and the history identifies the target, requester and approver.
2. **Given** a forwarding session, **when** the viewer inspects it, **then** connection times, ports and byte counts are visible.
3. **Given** an ended request, **when** the configured retention period elapses, **then** its records and request are removed.

### User Story 4 - Use a terminal service (Priority: P2)

An engineer delegates their approved terminal session to an internal console.

**Why this priority**: Teams that use consoles can follow the same approval and recording workflow.

**Independent Test**: Open a session through a console using a request credential and compare the outcome with direct access.

**Acceptance Scenarios**

1. **Given** an active request and a credential obtained by its requester, **when** the console opens a covered session, **then** the session is attributed to the engineer and recorded under that approval.
2. **Given** the same credential, **when** the request ends, its effective scope changes, or current authorization cannot be verified, **then** a new open requires verified coverage by the current grant. The credential confers no unrelated access.

### User Story 5 - Investigate a node incident (Priority: P2)

An engineer requests node diagnostics for a workload incident. The approval reflects the node's shared trust boundary.

**Why this priority**: Responders need node diagnostics for driver and storage incidents.

**Independent Test**: Request diagnostics on a node with team workloads and on a node without them. Exercise namespace and cluster approval.

**Acceptance Scenarios**

1. **Given** an enrolled namespace with a workload on the node at approval time, **when** a namespace approver reviews a node request, **then** they can approve diagnostics confined to their namespace's trust boundary. Host-level access requires a cluster operator on either node.
2. **Given** active approved node access, **when** the engineer opens an interactive session and later completes the request, **then** the session is recorded and the temporary diagnostic environment is removed.

### Edge Cases

- Replacement resources with the same name require new coverage. A workload grant covers newly created pods belonging to that approved workload.
- Mixed requests may include forwarding only for eligible workload targets. Namespace policy may disallow node targets entirely.
- Invalid or unavailable identity, approval, session-budget or recording state prevents a new grant-backed session. If capture fails mid-session, close the session and mark the recording incomplete.
- Concurrent edits, approvals and revocations preserve terminal decisions and the latest valid approval. A duration reduction that brings expiry to the present ends the request.
- A failed open that never established a session does not consume the session allowance. Ending an established session does not restore it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The operator MUST be able to enable the v1.39 Alpha feature, disabled by default, and enroll individual namespaces. Unenrolled namespaces retain existing authorization behavior. Onboarding guidance MUST explain removal of standing grants and how to verify that enrolled engineers can use the covered operations only through an approved request.
- **FR-002** Authorized users MUST be able to file a namespaced `WorkloadAccessRequest` with at least one target and one valid action. The system MUST assign immutable requester identity from authentication, with username, UID and groups. Requests MUST accept a reason, optional incident reference and optional severity from sev1 through sev4.
- **FR-003** Targets MUST support a named Pod, Deployment, StatefulSet, DaemonSet, Job or Node. Workload coverage MUST follow current and future pods belonging to the approved workload in the same namespace. Workload actions are exec, attach and port-forward. Node actions are exec and attach.
- **FR-004** Duration MUST be positive, default to one hour subject to a lower namespace maximum, and never exceed eight hours. An optional positive session limit applies across the whole request. Omitting it permits unlimited sessions during active access where policy permits.
- **FR-005** Namespace admins MUST be able to approve, deny and revoke requests in their namespace, subject to node restrictions. Approval MUST be attributed to a named human with a UID different from the requester. Access begins at approval and ends at the approved expiry or earlier terminal action.
- **FR-006** The requester MUST be able to edit active targets, actions and duration within policy. Reductions take effect immediately. Expansions require separate approval before use, with all duration changes bounded by eight hours from initial approval. The system MUST preserve open sessions through routine edits while the request remains active, and show every edit as a field-level diff in the request history and update event.
- **FR-007** The requester MUST be able to open sessions with ordinary workload commands and finish the request explicitly. The system MUST enforce one allowance per established session across concurrent opens and access methods. Expiry, revocation and completion MUST refuse new sessions and close existing sessions within 30 seconds.
- **FR-008** Node diagnostics MUST use a request-bound temporary environment and require no new node-side component. A namespace approver may authorize namespace-confined diagnostics only when a pod from that namespace is running on the node at approval. Access outside that trust boundary and node access without a qualifying pod require cluster-scoped human approval. Request closure MUST remove the temporary environment.
- **FR-009** Each established session MUST have a distinct record linked to the request, requester and approving human. Interactive recordings MUST capture timestamped standard input, output and error. Forwarding records MUST capture connection open and close, ports and byte counts.
- **FR-010** Authorized request readers, including namespace viewers, MUST be able to select and replay a recording with original timing. The operator MUST be able to configure retention, defaulting to 30 days after request end. Requests and recordings MUST be removed when retention elapses.
- **FR-011** Only the requester of an active request MUST be eligible to obtain a delegated credential for a terminal service. The credential MUST be restricted to that request and evaluated against current effective access and session limits at each open. Existing credentials MAY remain usable through an approved extension within the original eight-hour ceiling. A credential MUST cease granting access when the request ends.
- **FR-012** The namespace admin MUST be able to set one optional `WorkloadAccessPolicy` for the namespace with a required session limit, a duration ceiling of at most eight hours, allowed actions and whether node requests are permitted. Node targets default to permitted subject to FR-008. Policy MUST be checked when accepting a request, an edit or an approval.
- **FR-013** Built-in namespace admin permissions MUST include request management, approval, revocation and policy management. The requester role MUST support create, read, list, watch and edits to the requester's own active requests, completion and credential issuance. Built-in view MUST include reading and following request history and reading recordings. Reading, editing and approving MUST respect namespace authorization.
- **FR-014** Users MUST be able to file, list, describe, approve, deny, revoke, complete, watch and replay through `kubectl access`, with authorization appropriate to each operation.
- **FR-015** The system MUST publish filing, approval, denial, update, revocation and escalation events on the request and support operator-configured delivery of those events to a notification hook. A sev1 request pending for ten minutes MUST emit an escalation event for human review.
- **FR-016** The audit trail MUST expose approval, update, revocation and session start and end at metadata level. Session events MUST identify the request and its approver. Operators MUST be able to observe request counts by outcome, approval latency, active session counts and recorded byte totals.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest** — Namespaced incident request with authenticated requester, requested and effective scope, decision history, duration, session allowance and terminal state.
- **WorkloadAccessPolicy** — Namespace constraints on duration, actions, session limits and node targeting.
- **Session and recording** — A uniquely attributable interaction and its timestamped capture or forwarding metadata, retained with the request.
- **Delegated credential** — Request-bound evidence used by a terminal service acting for the engineer.
- **Node diagnostic environment** — Temporary session target tied to the request and approved node.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** With an approver available, at least 95% of timed incident drills reach the first usable session within two minutes of filing, with zero temporary standing permission changes.
- **SC-002** In direct and delegated access trials, 100% of established sessions have attributable recording entries and 100% of completed captures can be reviewed by an authorized viewer.
- **SC-003** In expiry, completion and revocation trials, zero new sessions open after termination and all open sessions close within 30 seconds.
- **SC-004** With a one-session limit, simultaneous attempts through multiple access paths establish at most one session for the request.
- **SC-005** At least 90% of engineers, approvers and incident reviewers in pilot drills complete their respective filing, decision and review tasks on the first attempt without platform operator intervention for namespace-scoped cases.
- **SC-006** During routine active-request edits and delayed history updates, zero established sessions are interrupted while their requests remain active and capture remains available.

## Assumptions

- Four-eyes approval takes precedence over automatic sev1 approval and immediate scope expansion. Escalation calls for human review. Edits that increase access need a fresh decision, anchored to the original duration ceiling.
- Current authorization takes precedence over delegated access availability during startup or outages. Approval and target identity remain bound to the original objects. A single session allowance is enforced across all access paths.
- Namespace delegation stops at the namespace trust boundary. Shared host access requires cluster approval and node diagnostics do not imply a blanket admission exemption. A namespace-confined diagnostic environment must satisfy the namespace isolation requirement to qualify for delegated approval.
- The operator controls enrollment and standing permission migration. Namespace policy changes apply to subsequent requests, edits and approvals. Active grants can be revoked immediately by an authorized approver.
- Alpha ships the built-in CLI under `KUBECTL_ACCESS=1` and original-timing replay. Request templates, external recording storage, replay speed and search are deferred. Recording chunk size is a design decision. Built-in chat and paging integrations, command filtering and DLP are outside Alpha scope.
- The two-minute percentile and first-attempt completion threshold are pilot acceptance targets. Existing authentication, workload ownership and audit facilities are dependencies.
