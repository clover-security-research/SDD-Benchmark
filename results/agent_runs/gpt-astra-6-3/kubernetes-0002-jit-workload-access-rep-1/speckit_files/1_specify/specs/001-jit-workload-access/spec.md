# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached checkout (feature directory `001-jit-workload-access`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved WorkloadAccessRequest PRD for Kubernetes v1.39 Alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach a production pod during an incident (Priority: P1)

Dana requests 30 minutes of exec access to a payments pod for INC-4821. Lee reviews the reason and scope, approves locally and later revokes access.

**Why this priority**: Responders need a first shell without waiting for a platform administrator.

**Independent Test**: Use two team identities in an enrolled namespace without standing session permissions.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** Dana tries to connect or self-approve, **Then** both attempts fail.
2. **Given** Lee approves, **When** Dana uses ordinary exec, **Then** only the selected pod and operation qualify and the session is recorded.
3. **Given** Lee revokes or the deadline passes, **When** Dana reconnects, **Then** admission fails immediately and existing sessions close within 30 seconds.
4. **Given** Lee denies instead, **When** Dana checks the request, **Then** the denial is visible and no access exists.

### User Story 2 - Enforce one session and review it (Priority: P1)

A compliance lead limits a request to one session. An incident commander reviews the evidence afterward.

**Why this priority**: A second session or missing evidence defeats the approval policy.

**Independent Test**: Race two connections against one available session and replay as a teammate.

**Acceptance Scenarios**:

1. **Given** one slot, **When** both connections arrive together, **Then** exactly one opens and disconnecting never restores the slot.
2. **Given** a completed session, **When** a namespace viewer selects its index, **Then** the viewer can review timing, activity and both identities until retention ends.

### User Story 3 - Adapt access during response (Priority: P2)

Dana adds the worker deployment, extends the deadline and marks the incident complete.

**Why this priority**: Routine changes should preserve work in progress.

**Independent Test**: Edit an active grant while a terminal remains open.

**Acceptance Scenarios**:

1. **Given** an approved request, **When** Dana changes workload coverage and duration within policy, **Then** new connections immediately use the revised scope, Lee sees the changes and the terminal stays connected.
2. **Given** active sessions, **When** Dana marks the request done, **Then** revocation applies to all of them.

### User Story 4 - Diagnose a node incident (Priority: P2)

A researcher needs driver logs from the node running a training job.

**Why this priority**: A pod shell may lack host diagnostics.

**Independent Test**: Compare approval for an occupied node and an unrelated node.

**Acceptance Scenarios**:

1. **Given** a team pod running on the node at review, **When** the lead approves, **Then** the researcher can enter the temporary host debugging environment and it is removed when access ends.
2. **Given** the job moved before approval, **When** the lead approves the now unoccupied node, **Then** approval requires a cluster operator.

### User Story 5 - Connect through a web terminal (Priority: P2)

An engineer delegates a session to the team's console.

**Why this priority**: Console users need the same limits and evidence as direct users.

**Independent Test**: Open a delegated session, extend the request and then revoke it.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** the console connects with the engineer's grant credential, **Then** the session counts against the same limit and records the engineer's identity.
2. **Given** an extension, **When** the console continues with its original credential, **Then** it works within scope until revocation, after which reconnecting fails.

### Edge Cases

- A failed connection before opening consumes no slot. Concurrent successful sessions have distinct, stable recording indices.
- If current entitlement cannot be verified or recording cannot start, refuse admission. If capture fails mid-session, stop the stream and flag incomplete evidence.
- Simultaneous decisions yield one recorded outcome. Late decisions and edits cannot reactivate ended requests.
- Shortening past the current time triggers immediate expiry. Removing a target alone leaves existing streams intact.
- When several requests qualify, use the earliest expiring with capacity, breaking ties by name. Charge and audit only that request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01**: Operators must explicitly enable `WorkloadAccessRequests` on both control-plane services, select `WorkloadAccess` authorization and label namespaces `access.k8s.io/mode=jit`. Alpha defaults off. Unenrolled namespaces retain existing behavior. Provide a migration guide covering removal and verification of standing session permissions, including inherited permissions.
- **FR-02**: Anyone with namespace creation rights for requests may file one. Record authenticated username, UID and groups. Reject client-supplied requester identity, identity changes and user-written session or decision history.
- **FR-03**: Require a nonblank reason, one or more named targets and a nonempty subset of exec, attach and portforward. Show optional incident reference and severity (sev1 through sev4) to reviewers. Duration defaults to one hour and must be positive and at most eight hours. An omitted session cap means unlimited, otherwise require a positive integer.
- **FR-04**: Cover named local pods and current and future pods owned directly or indirectly by a named local Deployment, StatefulSet, DaemonSet or Job. Matching labels alone confer no rights. Grant no unrelated permissions.
- **FR-05**: Namespace admins may maintain one optional WorkloadAccessPolicy requiring a cap, limiting duration to at most eight hours, restricting operations or disabling node targets. Default to all supported operations and node targets enabled. Reject violations on filing, approval and edits with the offending constraint identified.
- **FR-06**: Namespace admins receive request management, approval, denial and revocation rights. Require approval permission in the relevant namespace and a named human with a verified UID different from the requester for approval. Record decision, actor name and UID, and time. Denial ends the request. Approval starts the duration clock.
- **FR-07**: The namespace-bound `workload-access-requester` role permits creation, reading, listing, watching, updating, patching and grant credential requests. Only the requester may change active targets, operations or duration or mark their request done. Preserve the original approval time and cap. Apply permitted edits immediately without fresh approval or stream interruption, subject to node approval and expiry rules.
- **FR-08**: Admit ordinary exec, attach and port-forward without extra flags only for matching active grants under this feature. Enforce the cumulative session cap across all clients and servers, including simultaneous starts. Bookkeeping must neither interrupt streams nor delay the first prompt for routine history updates.
- **FR-09**: At revocation, completion or expiry refuse new sessions immediately and close every associated stream within 30 seconds, even across servers. Show the terminal state and end time.
- **FR-10**: Node requests permit only exec and attach. For each node require a running pod from the request namespace at approval time or cluster-wide approval authority. Reject an uncovered node addition until independently approved. Provide a request-specific debug pod in the namespace pinned to each approved node with host processes, networking and privileged filesystem access at `/host`, including in restricted namespaces. Preserve restrictions for ordinary pods. Remove debug pods on target removal once streams finish or when the grant ends.
- **FR-11**: Capture timestamped input, output and error streams for exec and attach. For port forwarding capture connection open and close times, port and byte counts without payload. Link every session to request, requester, approver, operation, actual target and start and end times.
- **FR-12**: All request readers, including namespace `view` holders, may get, list and watch requests and recordings and replay by request and optional session index at original timing. Default to all sessions in index order. Retain requests and recordings for 720 hours after ending unless the operator configures another interval, then collect both together.
- **FR-13**: Only the active requester may obtain a bearer credential for a terminal service. Bind it to the original request, requester, access audience and issued scope. Reject invalid or expired credentials. Expire eight hours after approval without reissue on extension. Require current grant validity, remaining capacity and intersection with issued scope on every connection, including after restart. Credentials confer no general requester privileges.
- **FR-14**: Provide built-in `kubectl access` commands for request, list, describe, approve, deny, revoke, done, watch and replay. Describe must show field-level changes. Emit request Events for filing, approval, denial, each update with diff, revocation and escalation. Watch follows these Events. Send equivalent JSON to an optional operator-configured cluster hook. Delivery failure must not change access decisions.
- **FR-15**: Escalate a still-undecided sev1 request after ten minutes, identifying `system:access-escalation` in the Event. Keep it pending for human approval.
- **FR-16**: Operators must see request counts by result, approval latency, active session counts and recorded byte totals. Metadata-level audit history must cover decisions, updates, revocations and session starts and ends. Annotate session creation with `access.k8s.io/request` and `access.k8s.io/approved-by`.

### Key Entities

- **WorkloadAccessRequest** combines a namespaced application, its decision, the resulting time-limited grant and session history.
- **WorkloadAccessPolicy** bounds requests in one namespace. A target identifies a pod, owning workload or node.
- **Session** represents one opened stream. Its **WorkloadAccessRecording** belongs to the request and preserves ordered, timed evidence for that session.
- **Grant credential** delegates a subset of one engineer's active access to a terminal service.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: In at least 9 of 10 incident drills with a reviewer available, responders reach a first shell in under two minutes from starting the request without platform intervention or manual permission changes.
- **SC-02**: Across direct and delegated trials, zero out-of-scope or ended grants admit sessions, every single-use race admits at most one, and all ended grants disconnect within 30 seconds.
- **SC-03**: Reviewers can identify both people, target, operation and timing for every opened session and reconstruct all captured activity without gaps in normal drills. Every induced capture failure is visible.
- **SC-04**: In each pilot, a team lead independently decides a local request and an incident commander independently replays it. Neither needs platform assistance or a separate spreadsheet.
- **SC-05**: All routine edit and extension drills preserve live sessions. All unenrolled comparison cases retain their prior access outcomes.

## Assumptions

- The named-human requirement in G2 takes precedence over automatic sev1 approval in §11. Escalation alerts reviewers only. Identity providers must distinguish humans and supply stable UIDs.
- Approval delegates subsequent workload changes within namespace policy as specified in FR-9 of the PRD. New nodes require separate review on a new request. Policy changes govern subsequent decisions and edits. Revoke existing grants for immediate withdrawal.
- Host access can affect other tenants. Operators must disable node targets through policy where host trust is inappropriate. Request readers can see sensitive terminal input. Onboarding must review viewer membership and shared-node exposure.
- Existing authorization remains additive. Removing standing rights is an enrollment prerequisite. Current grant limits take precedence over stale credential claims or cached counts. A service may connect during synchronization only when current eligibility is independently verifiable.
- Alpha ships built-in commands behind `KUBECTL_ACCESS=1` and retains the proposed 256 KiB recording chunk limit. Defer recurring templates, external recording storage, replay speed controls and search beyond Alpha.
- No new node software, replacement for existing role permissions, built-in chat or paging bridges, command filtering or data loss prevention. The drill sample and pass threshold operationalize the two-minute goal.
