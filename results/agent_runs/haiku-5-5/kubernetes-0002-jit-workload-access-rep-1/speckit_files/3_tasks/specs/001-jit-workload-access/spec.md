# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access` (spec directory only; no git branch was created, the checkout is on detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Just-in-Time Workload Access (`WorkloadAccessRequest`). Target: KEP Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE.
-->

### User Story 1 - Engineer gets time-bound shell access to a production pod (Priority: P1)

An on-call engineer in a namespace that has opted into just-in-time (JIT) mode has no standing `exec`, `attach` or `port-forward` access. They file a request naming the pod, the verb, the duration and a reason. A teammate with approval rights in that namespace approves it. The engineer then opens a shell in the pod with their ordinary client, and every session is recorded and linked to the request, the requester and the approver.

**Why this priority**: This is the core value of the feature. Without request, approval and a usable session it delivers nothing; it also addresses the motivating metric (15+ minutes between page and first shell).

**Independent Test**: In a JIT namespace with one pod and an engineer who has only `view`, file a request for `exec` on that pod, approve it as a different user, then open an exec session. The session succeeds, appears in the request's history with the requester and approver named, and a request-scoped session without approval is refused.

**Acceptance Scenarios**:

1. **Given** a JIT namespace where the engineer has `view` and no `exec` permission, **When** the engineer files a request for `exec` on pod `payments-api-7f9c` for 30 minutes, **Then** the request is recorded as pending and the engineer cannot open a session yet.
2. **Given** a pending request, **When** a different user with approval rights approves it, **Then** the request becomes active for 30 minutes from the approval time, and the approver's identity is recorded on the request.
3. **Given** an active request, **When** the requester opens an `exec` session on the covered pod, **Then** the session starts without any extra client flags and is recorded.
4. **Given** an active request covering only `exec`, **When** the requester attempts `attach` or `port-forward` on the same pod, **Then** the attempt is refused.
5. **Given** a pending request, **When** the requester attempts to approve their own request, **Then** the approval is rejected and the request stays pending.

---

### User Story 2 - Team lead approves, lists and revokes access (Priority: P1)

A team lead who holds admin rights in one team namespace sees pending requests for that namespace, approves or denies them, and revokes active requests when the incident closes. Revocation ends access promptly, including for sessions already open.

**Why this priority**: Approval and revocation are what make the grant "just in time" and four-eyes. Without them, the requester workflow is not safe to enable in production.

**Independent Test**: With two requests (one pending, one active) in a namespace, the team lead lists them, approves the pending one, revokes the active one, and confirms that the open session is closed within 30 seconds and no new session is admitted.

**Acceptance Scenarios**:

1. **Given** pending requests in namespace `payments`, **When** the team lead lists requests in that namespace, **Then** each shows requester, targets, verbs, duration, reason, incident reference and severity.
2. **Given** a team lead with admin rights in `payments` only, **When** they try to approve a request in `checkout`, **Then** the approval is refused.
3. **Given** an active request with an open exec session, **When** the team lead revokes it, **Then** no new session is admitted and the open session is closed within 30 seconds.
4. **Given** a pending request, **When** the team lead denies it with a reason, **Then** the requester sees the denial and no access is ever granted under that request.

---

### User Story 3 - Requester widens or narrows an active request during an incident (Priority: P2)

During an incident the scope changes. An engineer adds a second pod, adds a workload, or extends the duration. Narrowing the scope or shortening the duration takes effect immediately. Widening the scope or extending the duration needs a fresh approval from a different user, which the team lead can give quickly, so the engineer does not need to file and wait for a brand-new request. Open sessions are never interrupted by an update.

**Why this priority**: Incidents change shape and refiling costs the minutes the feature exists to save, but this path is secondary to the first approval flow.

**Independent Test**: With an active request on one pod, the requester adds a workload target and extends the duration by one hour. Before approval, the new target is not usable and the original duration still governs. After a different user approves the change, the new target is usable and the new end time applies. An open session on the original pod keeps running throughout.

**Acceptance Scenarios**:

1. **Given** an active request with an open session, **When** the requester removes a target, **Then** the open session continues and new sessions to the removed target are refused.
2. **Given** an active request, **When** the requester adds a target or extends the duration, **Then** the widened part does not grant access until a different user approves that change, and the original scope and end time stay in force until then.
3. **Given** an active request, **When** the requester asks for a duration longer than 8 hours in total, **Then** the update is refused.
4. **Given** any update to a request, **When** the change is saved, **Then** an event on the request records a field-level diff, and the approver can see that diff when reviewing the request.
5. **Given** an active request, **When** the requester marks it done, **Then** the request is revoked and open sessions close within 30 seconds.

---

### User Story 4 - Compliance requires one approval for one recorded session (Priority: P2)

A platform security owner requires that requests in a regulated namespace allow exactly one session. The namespace policy forces every new request to declare a session limit. Once the limit is reached, further sessions are refused.

**Why this priority**: Required by regulated design partners (PCI/DORA scope), but it is a constraint layered on the core flow.

**Independent Test**: In a namespace whose policy requires a session limit of 1, attempt to file a request without a limit (refused), file one with a limit of 1, open one session, then attempt a second session (refused).

**Acceptance Scenarios**:

1. **Given** a namespace policy that requires a session limit, **When** a requester files a request without one, **Then** the request is refused with a message naming the required field.
2. **Given** a request with a session limit of 1 and one session already opened, **When** the requester opens another session, **Then** it is refused.
3. **Given** a namespace policy with a maximum duration of 2 hours, **When** a requester asks for 4 hours, **Then** the request is refused and the message states the maximum.

---

### User Story 5 - Engineer debugs a node their workloads run on (Priority: P2)

An engineer whose training job is stuck on node `gpu-a17` requests node access. If a pod from the engineer's namespace runs on that node, a namespace approver can approve the request. If no pod from the namespace is on the node, only a cluster operator can approve. On approval, the engineer gets a shell in a node debug environment and everything is recorded.

**Why this priority**: Addresses the Umbra Robotics need, but it involves host-level access and so depends on the core flow and approval rules being right first.

**Independent Test**: Create a node target for a node that runs a pod from the requesting namespace, approve as a namespace approver, and open an exec session into the node debug environment. Repeat with a node that has no pod from the namespace and confirm a namespace approver cannot approve it.

**Acceptance Scenarios**:

1. **Given** a node running at least one pod from namespace `ml-research`, **When** a namespace approver of `ml-research` approves a node request, **Then** the request becomes active and the node debug environment becomes available to the requester.
2. **Given** a node running no pod from `ml-research`, **When** a namespace approver tries to approve, **Then** the approval is refused and only a cluster operator can approve.
3. **Given** a node request with verbs `exec` and `portforward`, **When** the request is filed, **Then** it is refused, because node targets allow only `exec` and `attach`.
4. **Given** an active node request, **When** it expires or is revoked, **Then** the node debug environment is removed.

---

### User Story 6 - Stakeholder replays an incident session for review (Priority: P2)

An incident commander who holds view rights in the namespace reads the request history, including the recorded sessions, and replays a specific session in the terminal with its original timing, to write a post-incident review.

**Why this priority**: Recording is a G4 requirement and needed for audit, but replay is used after the incident, not during it.

**Independent Test**: After a session is recorded, a user with only view rights replays it and sees the same commands and output in the same order and with the original timing. A user without read access to the request cannot.

**Acceptance Scenarios**:

1. **Given** a completed request with two recorded sessions, **When** a view-only user lists the request's sessions, **Then** each shows user, verb, target, start time and duration.
2. **Given** a recorded exec session, **When** a view-only user replays session 1, **Then** the output appears with its original timing.
3. **Given** a user with no read access to the namespace's requests, **When** they try to list or replay recordings, **Then** access is refused.

---

### User Story 7 - Web console opens a terminal for an engineer (Priority: P2)

An engineer clicks "Request access" in an internal web console. After approval, the console obtains a credential tied to the approved request and opens a terminal session on the engineer's behalf. The credential works only for that request's targets and verbs, and stops working when the request ends.

**Why this priority**: Kestrel Health and any terminal service depend on it (G6), but they are an integration on top of the core flow.

**Independent Test**: With an active request, the requester obtains a request credential, uses it from a separate client to open an exec session on a covered pod (succeeds), attempts an uncovered pod (refused), then revokes the request and retries the covered pod (refused).

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester obtains a request credential, **Then** the credential identifies the requester and the request.
2. **Given** a request credential, **When** a terminal service opens an exec session on a covered pod, **Then** the session starts and is recorded against the request.
3. **Given** a request credential, **When** the request is extended or narrowed, **Then** the credential is not reissued, and access stays limited to what the request currently allows.
4. **Given** a request that has been revoked or has expired, **When** a terminal service uses its credential, **Then** no new session is admitted, even though the credential has not reached its own expiry.
5. **Given** an active request, **When** the requester asks for a credential for a request that is pending or denied, **Then** the credential is refused.

---

### User Story 8 - Namespace opts in without changing other namespaces (Priority: P1)

A cluster operator enables the feature in the cluster, then labels specific namespaces as JIT. Namespaces without the label behave exactly as before, and the feature never grants anything other than `exec`, `attach` and `port-forward` on covered pods.

**Why this priority**: Adoption depends on the feature being safe to switch on in a shared cluster, and it is a precondition for every other story.

**Independent Test**: In a cluster with the feature enabled, compare the access results for an existing user against a non-JIT namespace and a JIT namespace before and after labelling. Non-JIT results must be identical to the feature-disabled cluster.

**Acceptance Scenarios**:

1. **Given** the feature is disabled, **When** any user files a request, **Then** the request type is unavailable.
2. **Given** the feature is enabled and a namespace is not labelled JIT, **When** a user with standing `exec` permission opens a session, **Then** the session behaves exactly as it did before the feature.
3. **Given** a JIT namespace, **When** a request is active, **Then** the requester can access only the covered pods with the approved verbs, and cannot read or modify Secrets, ConfigMaps or other pods through this feature.

---

### Edge Cases

- A covered pod is deleted and recreated by its workload: the workload target continues to cover the replacement pod, and a pod-name target is refused after its pod is gone.
- A workload is scaled or a pod moves to another node: active sessions are not interrupted; new sessions are evaluated against the current pods.
- The requester's group membership changes during an active request: access is decided by the request and the requester's identity, so an active request is not cut off by a group change alone, but new session decisions still use current authentication.
- The namespace's JIT label is removed while a request is active: the feature no longer grants access in that namespace, so requests stop granting access and standing RBAC decides.
- The approver's account is disabled after approval: the approval stays valid until the request ends, and the approver's identity remains on the record.
- The request is filed but no one approves: the request lapses after 24 hours without a decision and never grants access.
- A sev1 request sits undecided for 10 minutes: the request escalates to the cluster operator approvers and the team lead is notified; it is not approved automatically (see Assumptions).
- A session cannot be recorded at start: the session is refused, not started unrecorded.
- Recording fails in the middle of a session: the session is ended and the failure is logged on the request.
- Revocation or expiry arrives while a session is opening: the session is refused or closed within the 30-second window, and it does not stay open past that window.
- Two approvers approve the same request at the same moment: exactly one approval is recorded, and the other receives a conflict response.
- The requester files a request for a workload with no pods running: the request is accepted, and access applies to pods that appear within the duration.
- Session limit reached while another session is still open: the new session is refused; the open session is not counted as ended.

## Requirements *(mandatory)*

### Functional Requirements

**Filing a request**

- **FR-001**: Any user who can create the request object in a namespace MUST be able to file a request there. The requester identity (name, unique ID, groups) MUST be set by the system from the authenticated user and MUST NOT be accepted from the client.
- **FR-002**: A request MUST list one or more targets. A target is a pod by name, a workload (Deployment, StatefulSet, DaemonSet or Job) that covers its current and future pods, or a node.
- **FR-003**: A request MUST list one or more verbs from `exec`, `attach` and `port-forward`. Duration defaults to 1 hour and MUST NOT exceed 8 hours.
- **FR-004**: A request MUST carry a free-text reason. Incident reference and severity (sev1 to sev4) are optional, and approvers MUST see them.
- **FR-005**: A request MAY set a maximum number of sessions. If unset, the number of sessions is unlimited within the duration.
- **FR-006**: A request MUST be approved or denied by a user who holds approval rights in the request's namespace, using the same approval mechanism as certificate signing requests.
- **FR-007**: The approver MUST be a different user from the requester. A self-approval MUST be rejected.
- **FR-008**: On approval, the system MUST record the approver's name and unique ID and the approval time. The request is active from the approval time until approval time plus duration.
- **FR-009**: A denial MUST be recorded with the denier's identity and a reason, and a denied request MUST never grant access. A new request is needed to try again.
- **FR-010**: A pending request that has no decision within 24 hours MUST lapse and never grant access.

**Keeping a request current**

- **FR-011**: While a request is active, the requester MAY narrow it at once: remove targets, remove verbs, or shorten the duration. Narrowing takes effect immediately.
- **FR-012**: Adding a target, adding a verb, or extending the duration MUST NOT grant the new access until a different user with approval rights approves that change. Until then, the previously approved scope and end time stay in force.
- **FR-013**: The total duration of a request, counted from its approval, MUST NOT exceed 8 hours, including after extension.
- **FR-014**: An update MUST NOT interrupt sessions that are already open.
- **FR-015**: Every update MUST emit an event on the request containing a field-level diff of what changed, and the approver MUST see that diff when reviewing the change.
- **FR-016**: The requester MUST be able to mark a request done. Doing so revokes it.

**Using access**

- **FR-017**: While a request is active, its requester MUST be able to open `exec`, `attach` and `port-forward` sessions to the covered pods with the approved verbs, using standard client commands without extra flags.
- **FR-018**: Access under a request MUST NOT grant any permission other than `exec`, `attach` and `port-forward` on covered pods. Secrets, ConfigMaps and other resources MUST keep their existing permissions.
- **FR-019**: When a session limit is set, a new session MUST be refused once that many sessions have been opened under the request. A session counts from the moment it starts.
- **FR-020**: Revocation, done, or expiry MUST refuse all new sessions under the request and MUST close open sessions of that request within 30 seconds.
- **FR-021**: The access decision for a session MUST use the request's current state. A session credential MUST NOT permit anything the request no longer allows, even if the credential itself has not expired.
- **FR-022**: Expiry MUST happen at approval time plus duration, without needing any user action.

**Node targets**

- **FR-023**: A request MAY target a node. A node target MUST allow only `exec` and `attach`.
- **FR-024**: A node target MUST be approvable by a namespace approver only when, at approval time, the node runs at least one pod from the request's namespace. Otherwise only a cluster operator can approve it.
- **FR-025**: On approval of a node target, the system MUST make a node debug environment available to the requester, and the requester MUST be able to open `exec` or `attach` sessions into it under the request.
- **FR-026**: The node debug environment MUST be removed when the request ends for any reason.

**Recording and replay**

- **FR-027**: Every session opened under a request MUST be recorded and linked to the request, the requester and the approver.
- **FR-028**: For `exec` and `attach`, recording MUST capture input and output with timestamps. For `port-forward`, recording MUST capture connection open and close, the port, and byte counts.
- **FR-029**: A session MUST NOT start if its recording cannot be established. If recording fails during a session, the session MUST be ended and the failure logged on the request.
- **FR-030**: Users who can read the request can list its sessions and replay any recording with its original timing.
- **FR-031**: Recordings MUST be retained for 30 days after the request ends by default. The cluster operator MAY change this, and recordings are removed with the request after retention.

**Terminal services**

- **FR-032**: A requester MUST be able to obtain a request credential while the request is active. A credential MUST NOT be issued for a pending, denied, revoked or expired request.
- **FR-033**: A request credential MUST authenticate as the requester and identify the request. Sessions opened with it are subject to FR-017 to FR-021 and FR-027 to FR-028.
- **FR-034**: A request credential MUST expire no later than 8 hours after approval. It is not reissued when the request is updated.

**Policy and roles**

- **FR-035**: A namespace admin MUST be able to set a namespace policy with: whether a session limit is required, a maximum duration not exceeding 8 hours, allowed verbs, and whether node targets are allowed (default: allowed).
- **FR-036**: A request that breaks the namespace policy MUST be refused with a message naming the rule it breaks.
- **FR-037**: Team members with view rights in a namespace MUST be able to read requests, their updates and their recordings. Users with view rights MUST NOT be able to approve, update or revoke.
- **FR-038**: Approving, revoking and denying MUST require approval rights in the request's namespace. A namespace admin MUST NOT be able to approve or revoke requests in another namespace.

**Enablement**

- **FR-039**: The feature MUST be off by default in Alpha and MUST be enabled by a cluster operator.
- **FR-040**: A namespace is in JIT mode only when a cluster operator labels it. In namespaces without the label, the feature MUST NOT change any access decision.
- **FR-041**: The feature MUST NOT revoke or change standing permissions. Removing standing `exec`, `attach` and `port-forward` access from JIT namespaces is the cluster operator's onboarding task, which this feature supports through a migration guide.

**Notifications and audit**

- **FR-042**: Filing, approval, denial, update, revocation, escalation and session start and end MUST each be recorded as an event on the request, and visible through a watch.
- **FR-043**: Approval, update, revocation and session start and end MUST appear in the cluster audit log, and each session's start MUST be linked to the request and its approver.
- **FR-044**: The cluster operator MUST be able to configure a notification endpoint that receives the same events in a structured form for chat and paging bridges.
- **FR-045**: A request with severity sev1 that has no decision after 10 minutes MUST escalate: the team lead and cluster operator approvers are notified, and an escalation event is recorded. Escalation MUST NOT grant access by itself.

**Operator metrics**

- **FR-046**: The system MUST expose counts of requests by result, approval latency, active sessions, and recording bytes.

### Key Entities

- **Workload Access Request**: A namespaced record that is both the request and, once approved, the grant. Holds requester, targets, verbs, duration, reason, optional incident reference and severity, optional session limit, approval state, approver, approval time, and the list of sessions opened under it.
- **Target**: A pod, a workload whose pods are covered, or a node. Workload targets cover pods that the workload owns now or later.
- **Session**: One `exec`, `attach` or `port-forward` opened under a request. Records the user, verb, target, start time, and its recording.
- **Recording**: The captured content of one session, belonging to its request and removed with it after retention.
- **Request Credential**: A short-lived credential for a terminal service, minted for an approved request. It identifies the requester and the request, and is limited by the request's current state.
- **Namespace Policy**: Optional per-namespace rules set by the namespace admin: session limit required, maximum duration, allowed verbs, node targets allowed.
- **JIT Namespace**: A namespace labelled by the cluster operator to opt into this feature.
- **Node Debug Environment**: A short-lived environment on a node created for an approved node request, removed when the request ends.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test environment, an engineer can file, get approved and open a working shell in 2 minutes or less in at least 95% of attempts.
- **SC-002**: In JIT namespaces, 100% of sessions opened in the test suite without an active covering request are refused.
- **SC-003**: 100% of sessions opened under a request in the test suite appear in the request history with requester, approver and a recording.
- **SC-004**: Once a request is revoked, done, or expires, no new session is admitted and all open sessions are closed within 30 seconds in 100% of test runs.
- **SC-005**: Self-approval attempts are rejected in 100% of test runs.
- **SC-006**: A session can be replayed with its original timing by any user with view rights in the namespace, and by no user without it.
- **SC-007**: Namespaces without the JIT label show no change in access results compared with the feature-disabled cluster across the existing access test suite.
- **SC-008**: Terminal-service sessions opened with a request credential are refused in 100% of test runs after the request is revoked or expires, even though the credential has not reached its own expiry.
- **SC-009**: Requests that break namespace policy are refused in 100% of test runs, with a message naming the broken rule.
- **SC-010**: Pilot teams report a reduction in hand-made temporary access grants in production namespaces to zero by the end of the Alpha pilot.

## Assumptions

Decisions made without stakeholder input (no one was available to answer). Each is a best-judgement default to be confirmed by the PRD owners before the KEP is merged. Items marked **Conflict** deviate from or sharpen the PRD and need explicit sign-off.

- **A1 (Conflict with PRD §11 — sev1 escalation).** The PRD says a sev1 request with no decision for 10 minutes is approved automatically as `system:access-escalation`. That breaks the four-eyes rule in G2, because no human approved it. This spec keeps escalation as notification and an escalation event (FR-045), and leaves approval to a human cluster operator. Auto-approval is left out of Alpha; if the design partners want it, it should be a cluster-operator opt-in that is off by default.
- **A2 (Conflict with PRD FR-9 — widening updates).** The PRD lets the requester add targets, add verbs, and extend duration with no further approval. That lets one person grant themselves wider access, which conflicts with G2. This spec narrows immediately but requires a fresh approval by a different user for widening (FR-011, FR-012). The cost is a one-click approval, not a new request, so story 3 still works. Revisit if the design partners measure this as a real delay.
- **A3 (Conflict with PRD §9 — token scope).** The PRD says token sessions use the token's `scope` claim even when the apiserver's cache is behind. That would let a revoked request keep working until the token expires, which breaks G1 and FR-014. This spec requires the current request state to limit every session, including token sessions (FR-021, SC-008). A token's scope is only a ceiling, never a grant on its own. A short cache-catch-up window after restart is acceptable only if it fails closed.
- **A4 (Recording failure).** The PRD makes the status update asynchronous so the first prompt is not delayed. This spec keeps that for normal operation, but if the recording cannot be started the session is refused (FR-029), because G4 says every session is recorded. Mid-session recording failures end the session.
- **A5 (Recordings can hold secrets).** Recordings capture everything typed and printed in a session, which may include credentials. Anyone with view rights can read them (PRD FR-20). This spec keeps that decision, but recommends the cluster operator restrict view rights in regulated namespaces. The PRD owners need to confirm.
- **A6 (Node targets are host-level access).** Node debug environments give host-level access, so letting a namespace approver approve them (FR-024) is a sensitive grant. This spec keeps the PRD rule because it serves G3 and the Umbra need, with the condition that the node runs a pod from the requesting namespace at approval time. Security review of the node path is required before Beta.
- **A7 (Pending lapse).** A pending request that gets no decision for 24 hours lapses. The PRD does not give a value; this is a default.
- **A8 (Denial).** A denied request cannot be reopened. A new request is required.
- **A9 (Standing access).** The feature does not remove standing RBAC from JIT namespaces. The migration guide and the cluster operator do that (FR-041). SC-010 measures the outcome.
- **A10 (JIT label removal).** Removing the JIT label stops the feature from granting access in that namespace. Standing RBAC then decides.
- **A11 (Open question 1 — where the client lives).** The request commands are available in the standard client during Alpha, behind an opt-in environment setting, as the PRD leans. Krew-only distribution is rejected for Alpha because terminal services and the Alpha pilot need one client path.
- **A12 (Open question 2 — templates).** Request templates for recurring runbook access are out of scope for Alpha and are a Beta candidate.
- **A13 (Open question 3 — recording storage).** Spilling large recordings to an external object store is out of scope for Alpha. Chunk size and storage layout are planning decisions, not requirements of this spec. The requirement is that recordings stay complete and retrievable within the retention period.
- **A14 (Open question 4 — replay controls).** Replay in Alpha uses original timing only. Playback speed controls and search are out of scope for Alpha.
- **A15 (Namespace admin scope).** A namespace admin can approve only in the namespaces where they hold admin rights; cluster-wide approval for node targets (FR-024) is reserved for cluster operators.
- **A16 (Keystroke-level control).** Command filtering and data-loss prevention on sessions are out of scope (PRD N4). Recording is the only content control.
- **A17 (Pod Security).** Node debug environments must be admitted in namespaces that enforce the restricted Pod Security level. How this is done is a planning decision, but the outcome is required, and the approach must not weaken Pod Security for ordinary workloads.
- **A18 (Dependencies).** The feature depends on the existing request/approval pattern, standard client exec/attach/port-forward flows, the cluster's authentication and audit systems, and the cluster's existing pod-to-owner relationships for workload targets.
- **A19 (Scope).** Alpha covers exec, attach and port-forward, the node target path, recordings with replay, policy, notifications, and metrics, as the PRD defines. Beta items (object-store spillover, templates, replay controls) are out of scope.
