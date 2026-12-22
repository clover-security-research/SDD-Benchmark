# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached HEAD

**Created**: 2026-12-08

**Status**: Draft

**Input**: PRD for WorkloadAccessRequest, targeting Kubernetes v1.39 Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and approve incident access (Priority: P1)

An engineer requests time-bound access to a production workload. A team lead reviews the reason and approves or denies it within their namespace.

**Why this priority**: Teams can respond to incidents without permanent shell access or a platform ticket.

**Independent Test**: File and approve a request with two distinct identities, then open a session with the engineer's ordinary command.

**Acceptance Scenarios**:

1. **Given** an opted-in namespace, **when** an engineer files a valid request, **then** the team lead can see its scope and incident context, and access remains blocked pending approval.
2. **Given** a pending request, **when** a different authorized human approves it, **then** the engineer can open covered sessions and the approval records the human's identity and decision time.
3. **Given** a pending request, **when** the requester attempts self-approval, a lead from another namespace attempts approval, or the authorized lead denies it, **then** no access is granted.

### User Story 2 - Adjust and end incident access (Priority: P1)

The engineer updates access as the incident evolves. The engineer or team lead ends access when the work is complete.

**Why this priority**: Responders can continue work while approvers retain visibility and control.

**Independent Test**: Change an active request with an open session, inspect its history, and revoke it.

**Acceptance Scenarios**:

1. **Given** an active request, **when** the engineer changes its targets, verbs, or duration within policy, **then** new sessions immediately use the revised scope, the approver can review a field-level diff, and open sessions continue unless the request ends.
2. **Given** an active request with open sessions, **when** the requester marks it complete, the lead revokes it, or time expires, **then** new sessions are refused and open sessions close within 30 seconds.

### User Story 3 - Enforce one session and replay it (Priority: P1)

A regulated team requires one approval per session. Incident reviewers with request read access can replay a recorded session.

**Why this priority**: Reviewers can reconstruct incident activity and identify who authorized it.

**Independent Test**: Require a positive session limit, approve a request for one session, race two connection attempts, and replay the successful session with a view identity.

**Acceptance Scenarios**:

1. **Given** a namespace requiring a session limit, **when** an engineer omits it, **then** filing fails with the policy reason.
2. **Given** an approved one-session request, **when** two otherwise valid sessions try to open concurrently, **then** exactly one opens, and closing it does not restore the allowance.
3. **Given** a recorded session, **when** an authorized reviewer selects it within retention, **then** the reviewer sees the captured activity with original timing and can identify the requester and approver.

### User Story 4 - Use access from a terminal service (Priority: P2)

An engineer delegates use of an approved request to a web terminal or runbook service.

**Why this priority**: Teams can use their existing incident interfaces.

**Independent Test**: Issue a credential to the requester, open a session through a terminal service, then revoke the request and retry.

**Acceptance Scenarios**:

1. **Given** an active request, **when** its requester obtains a credential and the service uses it for a covered operation, **then** the session is attributed to that requester and approval.
2. **Given** an issued credential, **when** the request narrows, runs out of sessions, expires, or is revoked, **then** the credential cannot open a session disallowed by the current request.

### User Story 5 - Request node incident diagnostics (Priority: P2)

A responder investigating a node-level incident requests time-bound access to namespace-scoped diagnostics for the affected node.

**Why this priority**: Teams can investigate node symptoms affecting their own workloads.

**Independent Test**: Request diagnostics for a node hosting a team pod, approve locally, and verify isolation from host administration and other tenants.

**Acceptance Scenarios**:

1. **Given** a node running a pod from the request namespace, **when** an authorized team lead approves the node request, **then** the requester can open a recorded diagnostic session scoped to that namespace.
2. **Given** a node with no pod from the request namespace at approval time, **when** a namespace approver attempts approval, **then** it is refused and requires a cluster-wide approver.

### Edge Cases

- Deleted and recreated targets with the same name require an explicit scope update. Workload replacements remain covered when they belong to the same requested workload.
- If several requests cover an operation, choose the earliest-expiring eligible grant, breaking ties by request identifier. A delegated credential selects only its bound request.
- A duration reduction that brings the expiry time to or before the current time ends access immediately.
- When current eligibility or a recording cannot be established, refuse to start the session. If recording fails during a session, terminate it and make the failure visible in its history.
- Concurrent decisions, edits, and session opens must preserve the session cap, current eligibility, and unique recording attribution across servers.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Operators MUST be able to enable the default-off Alpha feature and enroll namespaces individually. Enrolled namespaces MUST require approved access for exec, attach, and port-forward, including when a standing workload permission exists. Other namespaces and unrelated permissions MUST retain existing behavior. Migration guidance MUST explain removing standing permissions.
- **FR-002** — Users with request creation permission MUST be able to file a namespaced WorkloadAccessRequest. Kubernetes MUST populate the immutable requester username, UID, and groups from the authenticated identity.
- **FR-003** — Each request MUST accept one or more targets, a nonempty subset of exec, attach and port-forward, a free-text reason, optional incident reference and severity sev1–sev4, and an optional positive lifetime session limit. Duration MUST be positive, default to one hour subject to policy, and never exceed eight hours. Targets MAY be same-namespace Pods, Deployments, StatefulSets, DaemonSets, Jobs, or nodes subject to FR-009. Workload targets MUST cover current and future controlled pods.
- **FR-004** — Authorized namespace admins MUST be able to approve, deny, and revoke requests within their namespace. Approval MUST require a named human with a UID different from the requester's and record username, UID, and time. Access MUST begin at approval and end at approval time plus the current duration, unless ended earlier.
- **FR-005** — Requesters MUST be able to edit their own active requests, including adding and removing eligible targets, changing verbs, and adjusting duration. Valid changes MUST govern new sessions immediately and preserve open sessions until they end or the request ends. Each edit MUST publish a field-level diff visible in request history.
- **FR-006** — Requesters MUST be able to use covered workload operations via ordinary commands without new flags. Every successful open MUST count once toward the request's lifetime session limit across all clients. With no limit, sessions MUST remain available within the approved time and scope.
- **FR-007** — Requesters MUST be able to mark their request complete. Completion, revocation, and expiry MUST block new sessions immediately and close existing sessions within 30 seconds.
- **FR-008** — Namespace admins MUST be able to configure one optional namespace policy that requires a session limit at filing, caps duration, restricts verbs, and controls whether node targets are eligible. Node targets MUST be eligible by default where supported. Scope edits MUST obey current namespace policy.
- **FR-009** — Node diagnostic requests MUST support exec and attach only. Namespace approval MUST require a pod from that namespace on the node at approval time. Otherwise a cluster-wide approver MUST decide. Diagnostic access MUST preserve host and tenant isolation, follow the same session and recording rules, and be cleaned up when the request ends or the node target is removed and its final session closes.
- **FR-010** — Kubernetes MUST capture timestamped stdin, stdout, and stderr for each exec or attach session. Port-forward history MUST capture connection open and close times, ports, and byte counts. Each session MUST be linked to its request, requester, approver, operation, target, and start and end times.
- **FR-011** — Users who can read a request MUST be able to review its session history and replay one selected session or all sessions in order with original timing. Namespace viewers MUST receive this read access. Kubernetes MUST retain the request and recordings for 30 days after it ends by default, allow operators to configure retention, and remove both when retention ends.
- **FR-012** — Only the requester of an active grant MUST be able to mint its delegated terminal credential. Delegated sessions MUST carry the requester's identity and be restricted to that grant's current scope, state and remaining allowance. The credential MUST expire no later than eight hours after approval and MUST remain usable through eligible duration edits without reissue.
- **FR-013** — The command-line workflow MUST support filing, listing, describing, approving, denying, revoking, completing and watching requests, and replaying recordings. Namespace-bound requesters MUST be able to create, read, monitor and edit their own requests and obtain a delegate credential for eligible grants.
- **FR-014** — Filing, approval, denial, update and revocation MUST publish Kubernetes Events, also delivered as structured notifications when an operator configures a hook. An undecided sev1 MUST emit an escalation notification after ten minutes and remain pending for a human decision.
- **FR-015** — Approval, updates, revocation and session start and end MUST appear in the metadata-level audit trail, with session entries linked to the request and approver. Operators MUST be able to measure request outcomes, approval latency, active sessions and recording bytes.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest** — Namespaced request and resulting grant, with requester, targets, verbs, incident context, duration, session ceiling, decisions and history.
- **WorkloadAccessPolicy** — Namespace rules for duration, verbs, node targets and session ceilings.
- **Session and recording** — One admitted connection and its attributed, timed capture or connection metadata.
- **Grant credential** — Time-bound delegation tied to one grant and the engineer who obtained it.
- **Lifecycle event** — Request action, scope change or escalation linked to the request for review and notification.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a scripted incident exercise with an available approver, at least 95% of 20 valid requests progress from filing to first usable session in under two minutes.
- **SC-002** — In acceptance trials, every admitted session links to a distinct human approver and a recording. No new sessions open after an effective expiry or revocation, and every open session closes within 30 seconds.
- **SC-003** — In 20 concurrent connection trials against independent one-session grants, each grant permits exactly one successful session and produces exactly one recording.
- **SC-004** — At least 90% of representative responders, approvers and reviewers complete their assigned request, decision or replay task on their first attempt without platform intervention during the Alpha pilot.
- **SC-005** — Onboarded pilot namespaces complete all covered workload-access exercises with zero temporary standing permission grants. Viewers can replay each retained sample recording before its retention deadline and lose access to it afterward.

## Assumptions

- Alpha targets v1.39 and uses the WorkloadAccessRequests gate plus explicit operator authorization configuration and namespace enrollment. The existing control plane is the deployment boundary. Chat and paging bridges, command filtering and DLP are outside Alpha.
- Four-eyes approval governs sev1 escalation. Scope edits within policy apply under the original approval. An added node target requires a fresh human decision before it becomes eligible, using the placement check at that decision. To preserve tenant isolation, node diagnostics exclude privileged host shells and host filesystem access.
- Current request state governs delegated access. Credential verification alone cannot authorize a session during recovery. Credential possession conveys only the bound session access.
- Session limits count established sessions. Failed opens release their allowance, and each established session has a unique recording even when opens race.
- Approval and denial are terminal decisions for the approval workflow. Pending requests may be withdrawn. Retention starts when access ends or when a denial or withdrawal ends a request that never became active.
- A namespace limit below one hour lowers the default duration. Policy changes apply to future filings and edits. Existing active grants can be revoked explicitly.
- Alpha ships the commands in kubectl under the opt-in KUBECTL_ACCESS=1 setting. Replay uses original timing. Variable speed, search, request templates and external recording storage are deferred. The PRD's recording chunk size is a planning input.
- Pilot sample sizes and first-attempt completion targets are validation assumptions. Timing assumes a reachable cluster, an available approver and a ready target.
