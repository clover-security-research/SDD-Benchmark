# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-workload-access-jit` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Just-in-Time Workload Access (`WorkloadAccessRequest`). Target KEP Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request, approve, use and recording of time-bound workload access (Priority: P1)

An engineer in a namespace that has opted into just-in-time (JIT) access has no standing `exec`, `attach` or `port-forward` access to its workloads. When paged, the engineer files a request naming the target pod (or workload), the verbs needed, a duration and a reason. A different person with approval rights for that namespace (a team lead) approves it. Once approved, the engineer can open sessions to the covered targets with their ordinary tooling. Every session is recorded and tied to the request, the requester and the approver. The access ends automatically when the duration passes.

**Why this priority**: This is the core value of the feature: removing standing shell access from production while keeping incident response fast. Without it, none of the other stories deliver anything.

**Independent Test**: In a JIT-labelled namespace where the test engineer has `view` and the workload-access requester role but no `pods/exec`, file a request for one pod with `exec` for 30 minutes, approve it as a different user, open an exec session, run a command, end the session, and confirm that the session appears in the request history with a recording and the correct requester and approver. Then confirm that an exec attempt without an approved request is refused.

**Acceptance Scenarios**:

1. **Given** a JIT namespace with no standing exec rights for the engineer, **When** the engineer tries to open an exec session to a pod in that namespace without an approved request, **Then** the attempt is refused with a message that states an approved request is required and how to file one.
2. **Given** the engineer has filed a pending request, **When** the engineer tries to open a session, **Then** the attempt is refused until the request is approved.
3. **Given** a pending request filed by the engineer, **When** the engineer tries to approve it themselves, **Then** the approval is rejected and the request stays pending.
4. **Given** a pending request filed by the engineer, **When** a different user with approval rights for the namespace approves it, **Then** the request becomes active for the stated duration, the approver is recorded, and the engineer can open sessions to the covered targets with the approved verbs.
5. **Given** an active request, **When** the engineer opens an exec session to a covered pod, **Then** the session is recorded (input, output and error streams with timestamps) and is attributable to the request, the requester and the approver.
6. **Given** an active request, **When** the engineer tries to use a verb not in the request, or reach a pod not covered by it, **Then** the attempt is refused.
7. **Given** an active request whose duration has passed, **When** the engineer tries to open a new session, **Then** the attempt is refused.
8. **Given** a user without any request, **When** they perform any operation on pods, secrets or other resources in the namespace, **Then** the outcome is exactly as it was before this feature existed (RBAC is unchanged).

---

### User Story 2 - Revoke access and close open sessions (Priority: P1)

A team lead or the requester ends access early when the incident closes, or when a request is no longer needed. Ending access stops new sessions immediately and closes open sessions of that request promptly. Expiry behaves the same way.

**Why this priority**: Standing access is what the feature removes. Access that cannot be ended promptly undoes the security goal and is a compliance finding.

**Independent Test**: With an active request and an open exec session, revoke the request. Confirm that a new session attempt is refused and that the open session is closed within 30 seconds.

**Acceptance Scenarios**:

1. **Given** an active request with an open session, **When** an approver revokes it, **Then** no new sessions are admitted and the open session is closed within 30 seconds.
2. **Given** an active request with an open session, **When** the requester marks it complete, **Then** the behaviour is the same as revocation.
3. **Given** an active request with an open session, **When** its duration passes, **Then** the request is treated as expired, no new sessions are admitted, and the open session is closed within 30 seconds.
4. **Given** a revoked or expired request, **When** anyone tries to reuse a credential issued for it, **Then** the attempt is refused.

---

### User Story 3 - Team lead approves and monitors their own team's requests (Priority: P1)

A team lead who holds approval rights in their team's namespace sees pending requests, approves or denies them, and sees the field-level history of changes. The lead cannot approve or affect requests in other teams' namespaces.

**Why this priority**: Approval inside the owning team is what lets Northwind-style organisations remove the platform team from the loop (G3). It is also the four-eyes control that auditors check.

**Independent Test**: As a team lead for namespace A, list, approve and deny requests in A. Attempt the same actions against namespace B and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** pending requests in the lead's namespace, **When** the lead lists them, **Then** each shows requester, targets, verbs, duration, reason, incident reference and severity.
2. **Given** a pending request in the lead's namespace, **When** the lead denies it, **Then** the request is closed as denied, the requester is shown the denial reason, and no access is granted.
3. **Given** a pending request in another team's namespace, **When** the lead tries to approve it, **Then** the attempt is refused.
4. **Given** an active request in the lead's namespace that the requester has updated, **When** the lead views its history, **Then** each update is shown with a field-level diff.

---

### User Story 4 - Keep an active request current during an incident (Priority: P2)

During an incident, the requester adds or removes targets, changes verbs, and extends or shortens the duration up to 8 hours, without filing a new request and waiting for approval again. Changes take effect immediately, and open sessions continue.

**Why this priority**: Refiling would reintroduce the approval delay the feature exists to remove (the 15-minute gap in the motivating metric). It is high value but the first story works without it.

**Independent Test**: With an active 30-minute request for one pod, add a second pod and extend the duration to 90 minutes. Confirm that a session to the second pod opens without a new approval, that an open session is not interrupted, and that an update event with a field-level diff is recorded.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester adds a target, **Then** sessions to that target are allowed without a new approval.
2. **Given** an active request, **When** the requester extends the duration to more than 8 hours in total, **Then** the change is refused.
3. **Given** an active request with an open session, **When** the requester changes the request, **Then** the open session is not interrupted.
4. **Given** an active request, **When** the requester changes targets, verbs or duration, **Then** an update record with a field-level diff is written and visible to approvers.
5. **Given** a request that has already expired or been revoked, **When** the requester tries to update it, **Then** the update is refused and the requester is told to file a new request.

---

### User Story 5 - Single-session requests for regulated namespaces (Priority: P2)

A compliance officer requires that every request in a regulated namespace allows exactly one session, so that one approval means one recorded session. The namespace admin sets a namespace policy that requires a session limit and caps request duration.

**Why this priority**: Required by Helios Bank's PCI and DORA scope, but only affects regulated namespaces, so it can follow the core flow.

**Independent Test**: Set a policy requiring a session limit of 1 in a namespace. File a request without a limit and confirm it is refused. File one with a limit of 1, approve it, open one session, and confirm a second session attempt is refused.

**Acceptance Scenarios**:

1. **Given** a namespace policy that requires a session limit, **When** a requester files a request without one, **Then** the request is refused with a message that names the required field.
2. **Given** an active request with a session limit of N, **When** the N-th session has been opened, **Then** the next session attempt is refused and the refusal names the limit.
3. **Given** a namespace policy with a maximum duration of M, **When** a requester asks for a longer duration, **Then** the request is refused.
4. **Given** a namespace policy that disallows a verb, **When** a requester asks for that verb, **Then** the request is refused.
5. **Given** a namespace policy that disallows node targets, **When** a requester asks for a node target, **Then** the request is refused.

---

### User Story 6 - Debug a node the team's workloads run on (Priority: P2)

For a node-level incident (for example, a wedged GPU driver or a full disk on one node), an engineer requests `exec` or `attach` on a node. If at least one pod from the request's namespace runs on that node, the namespace's team lead can approve. If not, only a cluster operator can approve. After approval, the engineer gets a shell in a node debug environment that is recorded like any other session.

**Why this priority**: Umbra Robotics' ask. It reuses the core flow, with extra approval rules and a node debug environment.

**Independent Test**: Schedule a pod from namespace A on node X. File a node request for X from namespace A and confirm that a namespace-A approver can approve it. File a second node request for node Y, which has no namespace-A pods, and confirm that a namespace-A approver cannot approve it, while a cluster operator can. After approval, open a node session and confirm it is recorded.

**Acceptance Scenarios**:

1. **Given** a request targeting node X and at least one pod from the request's namespace running on X at approval time, **When** a namespace approver approves it, **Then** the approval is accepted.
2. **Given** a request targeting node Y with no pods from the request's namespace on Y, **When** a namespace approver tries to approve it, **Then** the approval is refused and the message says that a cluster operator must approve.
3. **Given** a node request with verbs other than `exec` or `attach` (for example `port-forward`), **When** it is filed, **Then** it is refused.
4. **Given** an approved node request, **When** the requester opens a session, **Then** the session opens in a node debug environment for that node and is recorded.
5. **Given** a node request that ends (expiry, revocation or completion), **When** the request is no longer active, **Then** its node debug environment is removed.

---

### User Story 7 - Replay and review a recorded incident (Priority: P2)

An incident commander or teammate with `view` in the namespace replays a responder's sessions during the incident (with original timing) when writing the post-incident review. Recordings stay available for the retention period and are then removed with the request.

**Why this priority**: Required for post-incident review and audit, but it reads already-recorded data, so it can follow the recording capture itself.

**Independent Test**: Record an exec session under a request. As a user with `view` only, list the request's sessions and replay one with its original timing. Confirm that a user without `view` cannot read the recording.

**Acceptance Scenarios**:

1. **Given** a recorded session, **When** a user with `view` in the namespace replays it, **Then** the output appears with the original relative timing.
2. **Given** a recorded session, **When** a user without read access to the namespace requests it, **Then** the request is refused.
3. **Given** a request that ended more than the retention period ago, **When** anyone asks for its recordings, **Then** they are no longer available.

---

### User Story 8 - Terminal services open sessions for an engineer (Priority: P2)

A web console or runbook bot acts for an engineer. After the request is approved, the engineer obtains a grant token for it. The terminal service uses that token to open sessions as the engineer. The token works only for that request's targets and verbs, and it stops working when the request ends.

**Why this priority**: Kestrel Health's requirement and part of G6. Kubectl users are served without it.

**Independent Test**: With an active request, the engineer obtains a grant token. A test client uses it to open an exec session to a covered pod, which succeeds and is recorded as the engineer's. The same token is refused for an uncovered pod, and is refused once the request is revoked.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester asks for a grant token, **Then** a token is issued that is bound to that request.
2. **Given** a grant token, **When** a terminal service opens a session to a covered target with an allowed verb, **Then** the session is allowed, recorded and attributed to the requester and the request.
3. **Given** a grant token, **When** it is used for an uncovered target or an unapproved verb, **Then** the attempt is refused.
4. **Given** a grant token whose request is revoked or expired, **When** it is used, **Then** the attempt is refused even though the token's own lifetime has not ended.
5. **Given** a request that is not active, **When** the requester asks for a grant token, **Then** no token is issued.
6. **Given** a request that is extended after a token was issued, **When** the token is used for a target added by the extension, **Then** the attempt is allowed while the request remains active, and the token keeps working until the request ends.

---

### User Story 9 - Escalation and notification for sev1 requests (Priority: P3)

A sev1 request must not wait on a sleeping approver. If a sev1 request has had no approval or denial for 10 minutes, the system approves it on behalf of a reserved escalation identity and records an escalation event, so the team lead sees it on waking. Every lifecycle change also produces an event that can be watched and forwarded to an operator-configured notification URL.

**Why this priority**: Improves incident response for the most severe cases, but it deliberately relaxes the four-eyes rule (see Assumptions), so it is a P3 that can ship disabled.

**Independent Test**: With escalation enabled, file a sev1 request and wait 10 minutes with no decision. Confirm that the request becomes active with the escalation identity as approver and that an escalation event is recorded. Separately, configure a notification URL and confirm that filing, approval, update and revocation each produce a notification.

**Acceptance Scenarios**:

1. **Given** escalation is enabled and a sev1 request is pending with no decision for 10 minutes, **When** the window closes, **Then** the request is approved as the escalation identity and an escalation event is recorded.
2. **Given** a sev2 or lower request is pending for 10 minutes, **When** the window closes, **Then** nothing changes.
3. **Given** a sev1 request that has been approved or denied, **When** the window closes, **Then** no escalation occurs.
4. **Given** escalation is disabled (the default), **When** a sev1 request sits without a decision, **Then** it stays pending.
5. **Given** a notification URL is configured, **When** a request is filed, approved, denied, updated, revoked or escalated, **Then** a notification with the event details is delivered to that URL.
6. **Given** a notification URL is not configured, **When** events occur, **Then** they are still recorded as events on the request.

---

### Edge Cases

- A pod covered by a workload target is replaced (rolling update, rescheduled). Its replacement is covered by the same request, because the target is the workload, not the pod name.
- A pod covered by a request is deleted while a session to it is open. The session ends with the pod; the request stays active.
- A target that no longer exists when a request is filed is refused. A target that is deleted after approval stays in the request but grants nothing until a matching pod exists again.
- A namespace is removed from JIT mode while a request is active. Active requests stay valid until they end, and no new requests can be filed.
- A namespace is labelled JIT before the requester's standing exec rights are removed. Sessions are allowed by either path until standing rights are removed; the operator is responsible for the order of onboarding (see Assumptions).
- Two sessions are started at the same moment under a request with a session limit of 1. Exactly one is admitted.
- A recording cannot be fully written because the session ends unexpectedly. Everything recorded up to that point is kept and the session is marked as incomplete.
- A requester files a request that adds targets across two namespaces in one request. Refused: a request covers exactly one namespace.
- A requester asks for a duration of zero or negative, or of more than 8 hours. Refused with a message stating the allowed range.
- The approver and requester are the same person using two different accounts. Out of scope for Alpha; the four-eyes check is by account identity (see Assumptions).
- The recording store is full or unavailable. Sessions to the covered target are refused rather than started unrecorded (see Assumptions).
- The sessions that were allowed while the authorization service was catching up after a restart are still recorded and attributed correctly.

## Requirements *(mandatory)*

### Functional Requirements

**Filing requests**

- **FR-001**: Users with permission to create requests in a namespace MUST be able to file a request covering one namespace. (PRD FR-1)
- **FR-002**: The requester identity MUST be set by the system from the authenticated user and MUST NOT be settable by the client. (PRD FR-1)
- **FR-003**: A request MUST name one or more targets, each being a pod, a workload (Deployment, StatefulSet, DaemonSet or Job, covering its current and future pods), or a node. (PRD FR-2)
- **FR-004**: A request MUST name one or more verbs from `exec`, `attach` and `port-forward`. Node requests MUST accept only `exec` and `attach`. (PRD FR-3, FR-15)
- **FR-005**: Duration MUST default to 1 hour when unset and MUST be greater than zero and no more than 8 hours. (PRD FR-3)
- **FR-006**: A request MUST include a free-text reason. Incident reference and severity (`sev1` to `sev4`) MUST be optional, and approvers MUST see them. (PRD FR-4)
- **FR-007**: A request MAY set a maximum number of sessions. When set, the system MUST refuse a new session once that many sessions have been opened under the request. When unset, the limit is the duration. (PRD FR-5, FR-13)

**Approval**

- **FR-008**: A request MUST be approved or denied only by a user with approval permission for that namespace, through a dedicated approval action. (PRD FR-6)
- **FR-009**: The approver MUST be a different account from the requester. Self-approval MUST be refused. (PRD FR-7)
- **FR-010**: On approval, the system MUST record the approver's identity and the approval time, and the request MUST be active from approval until approval time plus its duration. (PRD FR-8)
- **FR-011**: Approval and denial MUST be attributable to a named account in the audit log. (G2, PRD §13)
- **FR-012**: A denied request MUST grant nothing and MUST show the denial to the requester. (User Story 3)
- **FR-013**: Approval rights MUST be scoped to a single namespace. An approver of one namespace MUST NOT be able to approve, deny or alter requests in another namespace. (PRD §3)

**Using access**

- **FR-014**: While a request is active, its requester MUST be able to open `exec`, `attach` and `port-forward` sessions to covered targets with the approved verbs, using standard tooling, with no additional client flags. (PRD FR-12)
- **FR-015**: In a JIT namespace, the system MUST refuse `exec`, `attach` and `port-forward` to pods unless an active request for the requester covers the pod and verb. Namespaces that have not opted in MUST behave exactly as before this feature. (G1, N1)
- **FR-016**: The feature MUST NOT grant any permission other than `exec`, `attach` and `port-forward` on covered pods. Access to other resources in the namespace MUST be unchanged. (PRD §10.2)
- **FR-017**: A covered pod MUST be identified through its owning workload when the target is a workload, so that replacement pods are covered without an update to the request. (PRD §7.1)

**Keeping requests current**

- **FR-018**: While a request is active, its requester MUST be able to add and remove targets, change verbs, and change duration up to the 8-hour maximum. (PRD FR-9)
- **FR-019**: Changes to an active request MUST take effect immediately and MUST NOT interrupt open sessions. (PRD FR-10)
- **FR-020**: Every change to a request MUST produce an update record with a field-level diff that approvers can see. (PRD FR-10)
- **FR-021**: The requester MUST be able to mark an active request complete, which ends it the same way revocation does. (PRD FR-11)
- **FR-022**: Changes to a request that has expired or been revoked MUST be refused. (PRD FR-9)

**Ending access**

- **FR-023**: Revocation by an approver, completion by the requester, and expiry MUST each stop new sessions under the request immediately. (PRD FR-14)
- **FR-024**: Open sessions under a request MUST be closed within 30 seconds of revocation, completion or expiry. (PRD FR-14)
- **FR-025**: Any credential issued for a request (including grant tokens) MUST stop admitting new sessions when the request ends, even if the credential's own lifetime has not passed. (PRD §9, see Assumptions)

**Recording and history**

- **FR-026**: Every session opened under a request MUST be recorded. Exec and attach MUST record input, output and error streams with timestamps. Port-forward MUST record connection open and close, port and byte counts. (G4, PRD FR-18)
- **FR-027**: Each session MUST be attributable to the request, the requester and the approver. (G4)
- **FR-028**: A session MUST NOT be started unrecorded. If recording cannot be set up, the session MUST be refused. (see Assumptions)
- **FR-029**: Recordings and the request's history MUST be readable by anyone who can read the request in that namespace. (PRD FR-20)
- **FR-030**: `replay` MUST play back a recorded session with its original relative timing, selecting a session by its number within the request. (PRD FR-19)
- **FR-031**: Recordings MUST be retained for 30 days after the request ends by default, and the cluster operator MUST be able to change this. After retention, they MUST be removed with the request. (PRD FR-21)

**Policy**

- **FR-032**: A namespace admin MUST be able to set a per-namespace policy that can: require a session limit, cap duration (no more than 8 hours), restrict the allowed verbs, and disallow node targets. (PRD §10.3)
- **FR-033**: A request that violates the namespace policy MUST be refused with a message naming the violated rule. (PRD §10.3)

**Node targets**

- **FR-034**: A node request MUST be approvable by an approver of the request's namespace only when at least one pod from that namespace runs on the node at approval time. Otherwise, approval MUST require a cluster operator. (PRD FR-16)
- **FR-035**: On approval of a node request, the system MUST provide a node debug environment for that node, scoped to the request, and removed when the request ends. (PRD FR-17, §8.3)

**Terminal services**

- **FR-036**: A requester MUST be able to obtain a grant token for an active request. No token MUST be issued for a request that is not active. (PRD §9)
- **FR-037**: A grant token MUST authenticate as the requester and MUST be bound to the request's targets and verbs, so that it cannot be used for anything else. (PRD §9)
- **FR-038**: A grant token MUST be usable for targets added by a later extension of the same request, as long as the request remains active. (PRD §9, User Story 8)
- **FR-039**: A grant token MUST have a lifetime of at most 8 hours from approval, and extending a request MUST NOT require a new token. (PRD §9)

**Escalation and notifications**

- **FR-040**: Every lifecycle change (filed, approved, denied, updated, revoked, completed, expired, escalated) MUST produce an event on the request. (PRD §11)
- **FR-041**: Events MUST be watchable by users who can read the request. (PRD §11)
- **FR-042**: The cluster operator MAY configure a notification URL, which MUST receive the same events as structured data. (PRD §11)
- **FR-043**: When escalation is enabled, a sev1 request with no approval or denial for 10 minutes MUST be approved on behalf of a reserved escalation identity and an escalation event MUST be recorded. Escalation MUST be disabled by default. (PRD §11, see Assumptions)

**Rollout and observability**

- **FR-044**: The feature MUST be behind an Alpha feature gate that is off by default, and MUST be enabled by the cluster operator. (PRD §12)
- **FR-045**: JIT mode MUST be enabled per namespace by a cluster-operator-controlled label. (PRD §12)
- **FR-046**: Creation, approval, denial, update, revocation, completion, and session start and end MUST appear in the audit log at metadata level, and each session's audit entry MUST carry the request and approver. (PRD §13)
- **FR-047**: The system MUST expose counts of requests by outcome, approval latency, active sessions and recording volume. (PRD §13)

**Error messages**

- **FR-048**: Every refusal (missing request, self-approval, cross-namespace approval, exceeded session limit, expired request, policy violation, node approval scope) MUST state the specific cause and the next step the user can take. (AGENTS.md error-message rule)

### Key Entities

- **Workload access request**: The request and, once approved, the grant. Holds requester, targets, verbs, duration, reason, incident reference, severity, optional session limit, approval (approver and time), status, and the list of sessions. Lives in one namespace.
- **Target**: A pod, workload or node named by a request. Workload targets cover current and future pods of that workload.
- **Session**: One exec, attach or port-forward stream opened under a request. Has a sequence number within the request, the user, verb, target, start and end times.
- **Recording**: The captured content of one session, stored in ordered chunks. Belongs to the request, is removed with it, and is kept for the retention period after the request ends.
- **Update record**: A field-level diff of a change to an active request, attributed to the requester.
- **Grant token**: A short-lived credential issued to a requester for one active request, which terminal services use to open sessions for the requester.
- **Namespace policy**: Optional per-namespace rules on session limits, duration, verbs and node targets.
- **Node debug environment**: A privileged, node-scoped environment that exists only while a node request is active.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a JIT namespace, 100% of exec, attach and port-forward attempts by a user without an active covering request are refused, as verified by a test matrix covering each verb, target type and expiry state.
- **SC-002**: In a test environment with an available approver, at least 95% of engineers go from filing a request to an open session in under 2 minutes.
- **SC-003**: 100% of sessions opened under a request appear in the request history with a recording and with the requester and approver identified.
- **SC-004**: After revocation, completion or expiry, 100% of new session attempts are refused, and 100% of open sessions are closed within 30 seconds.
- **SC-005**: A team lead cannot approve, deny or alter a request in another namespace in 100% of tested attempts.
- **SC-006**: Updates to an active request (adding a target, extending duration) take effect without a new approval in under 1 minute, and no open session is interrupted by an update in any tested case.
- **SC-007**: In namespaces that have not opted in, the behaviour of pod exec, attach and port-forward and of all other operations is unchanged, as shown by the existing access-control test suite passing without modification.
- **SC-008**: An incident reviewer with read access can replay a recorded session with its original timing, without access to any other user's data beyond that request.
- **SC-009**: A terminal service using a grant token can open a covered session in every tested case, and is refused in 100% of cases once its request has ended.
- **SC-010**: 100% of refusals in the test matrix state the specific reason and the next step.

## Assumptions

These are decisions taken without asking, because the PRD left them open or because two of its requirements conflict. Each one can be revisited.

- **Four-eyes versus sev1 escalation (conflict in the PRD)**: G2 requires that every access be approved by a person other than the requester, but §11 has the system approve sev1 requests as a reserved identity after 10 minutes. This spec keeps the escalation behaviour because the PRD says it was approved, but it is disabled by default (FR-043), recorded as a distinct escalation identity in the audit trail, and must be turned on per cluster by the operator. Regulated customers should keep it off. PRD owners should confirm this exception to G2.
- **Revocation of grant tokens (gap in the PRD)**: §9 gives tokens a lifetime of 8 hours from approval, but the PRD also requires revocation to end access. This spec requires that a token stops working as soon as its request ends (FR-025), even though the token itself is not expired.
- **Recording before access**: The PRD does not say what happens when recording cannot be set up. This spec refuses the session (FR-028), because G4 requires every session to be recorded.
- **Recording visibility (risk accepted)**: Anyone with `view` can read recordings (FR-029, per the PRD). Recordings can contain secrets printed to the terminal. This is accepted for Alpha; the migration guide should say so, and namespaces with stricter needs should not rely on this feature for secret-bearing workloads.
- **Standing access removal is the operator's job**: Namespaces are labelled JIT only after the operator has removed standing `exec`, `attach` and `port-forward` rights from team RBAC. The system does not check this. Sessions are allowed by either path until standing rights are removed.
- **Node debug environment**: The node debug environment carries host-level privileges, as the PRD specifies. Its admission in restricted namespaces is handled by the platform, not by this spec. The privilege level is a deliberate, security-reviewed decision that the PRD owners must confirm.
- **Namespace scope**: A request covers exactly one namespace. Cross-namespace requests are out of scope.
- **Approver identity**: The four-eyes check compares account identity. One person holding two accounts is out of scope for Alpha.
- **Open question 1 (`kubectl access` placement)**: The command set is delivered behind an environment toggle (`KUBECTL_ACCESS=1`) as part of the standard client, following the PRD's leaning. Krew packaging is not part of Alpha.
- **Open question 2 (request templates)**: Recurring-runbook templates are out of scope for Alpha and deferred to Beta.
- **Open question 3 (recording size)**: Recordings are stored in fixed-size compressed chunks within the cluster. Spilling large sessions to an external object store is out of scope for Alpha and deferred to Beta.
- **Open question 4 (replay options)**: Replay uses original timing only. Playback speed controls and search are out of scope for Alpha.
- **Escalation identity**: The escalation approver is a reserved, non-human identity that cannot be assumed by any user.
- **Retention**: 30 days after request end by default, configurable by the cluster operator. This follows the PRD's default.
- **Cluster-operator approval**: Cluster operators are the only users who can approve node requests outside a namespace's own workloads. They hold approval rights across all namespaces.
- **Notifications**: The notification URL is a single operator-configured endpoint. Delivery is best-effort and does not block request handling.
- **Audit**: The audit log is the cluster's existing audit trail; no separate store is introduced.
- **Dependencies**: The existing exec, attach and port-forward operations, the existing access-control model and the cluster's audit trail are reused. Requires the Alpha feature gate and the authorization configuration change described in the PRD.
- **Out of scope**: Keystroke-level command filtering, data-loss prevention on session content, chat or paging integrations beyond events and the notification URL, and any new component on worker nodes.
- **Timeline**: The Alpha target is v1.39; the design-partner preview is 2027-03-01. These dates are planning inputs, not requirements of this spec.
