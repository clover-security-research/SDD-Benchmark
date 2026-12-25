# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached checkout at `d576041686e`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved WorkloadAccessRequest PRD for Kubernetes v1.39 Alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Obtain temporary production access (Priority: P1)

An on-call engineer files a reasoned request. A team lead reviews it and the engineer uses ordinary workload commands without waiting for a platform administrator.

**Why this priority**: This replaces standing production access and manual permission changes.

**Independent Test**: Onboard payments and leave a second namespace unchanged. Use separate engineer and lead accounts to request 30 minutes of exec on payments-api.

**Acceptance Scenarios**:

1. **Given** an onboarded team, **When** the engineer tries before approval or approves their own request, **Then** both attempts fail.
2. **Given** a pending request, **When** the lead approves, **Then** exec succeeds only for the requester on the selected pod and attach remains unavailable.
3. **Given** a denial, **When** the engineer retries, **Then** access remains unavailable and the decision is visible. Permissions in the second namespace remain unchanged.

### User Story 2 - Manage a changing incident (Priority: P1)

A responder adds workers, adjusts time and marks work complete. A lead can independently cut access short.

**Why this priority**: Responders need continuity and predictable termination.

**Independent Test**: Edit a live grant while streaming, then repeat with revocation and natural expiry.

**Acceptance Scenarios**:

1. **Given** an approved scope, **When** the owner removes a target, **Then** new connections to it fail immediately and existing sessions continue until the grant ends.
2. **Given** a proposed expansion beyond approval, **When** the lead reviews the displayed changes and approves, **Then** the added workers become accessible under the same request and original time limit of eight hours.
3. **Given** live sessions, **When** the engineer finishes, the lead revokes or time runs out, **Then** new sessions fail immediately and all live sessions close within 30 seconds.

### User Story 3 - Verify one approval covers one recorded session (Priority: P1)

An auditor enforces a single session and an incident commander reviews its history.

**Why this priority**: A session without attributable evidence defeats the compliance goal.

**Independent Test**: Race two connections against a one-session grant and replay the result as a namespace viewer.

**Acceptance Scenarios**:

1. **Given** one available session, **When** both connections arrive together, **Then** exactly one opens and closing it does not restore capacity.
2. **Given** a completed session, **When** a viewer selects it, **Then** the recording matches the session and identifies both people. An unrelated namespace viewer cannot retrieve it.

### User Story 4 - Use a delegated terminal (Priority: P2)

An engineer authorizes a console to work on their behalf.

**Why this priority**: Console users need the same controls and evidence as direct users.

**Independent Test**: Open a console session, narrow the grant, then revoke it.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** the console connects, **Then** it shares the engineer's session limit and recording history.
2. **Given** an existing credential, **When** scope shrinks or access ends, **Then** the console cannot open a session outside current rights or use unrelated engineer permissions.

### User Story 5 - Diagnose a node incident (Priority: P2)

A researcher requests a debugging shell on the worker running their job.

**Why this priority**: Some failures require host diagnostics beyond workload access.

**Independent Test**: Compare a team-dedicated worker with a shared worker and verify cleanup.

**Acceptance Scenarios**:

1. **Given** an operator-authorized dedicated worker running a team pod, **When** the lead approves, **Then** the researcher can enter the recorded debug environment and cannot forward ports to it.
2. **Given** a shared worker or no team pod, **When** only the lead approves, **Then** no host access opens. Operator approval enables debugging and termination removes the environment.

### Edge Cases

- Concurrent approval and denial must produce one decision. Stale edits cannot undo revocation or revive expiry.
- Reusing a request name must never restore an old credential or merge histories. A same-name replacement workload requires renewed approval.
- During restart or loss of current grant information, refuse unverifiable access. Routine history writes must neither interrupt healthy streams nor duplicate sessions.
- If capture fails, refuse the start or close the affected stream and mark incomplete evidence visibly. Never present partial history as complete.
- A failed notification must leave the decision intact. A delayed escalation must skip already decided requests.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators must explicitly enable the default-off Alpha feature on both control-plane services, enable WorkloadAccess authorization and select namespaces with `access.k8s.io/mode=jit`. Provide migration guidance to remove and verify removal of standing streaming permissions, including inherited permissions. Disabled and unselected environments retain existing behavior.
- **FR-002**: A namespace-bound workload-access-requester may create, read, list and watch requests, update or patch their own active requests and obtain their own delegation credentials. Record authenticated username, stable UID and groups automatically. Reject supplied or altered requester identity, name changes and client-written decision or session history.
- **FR-003**: Require a nonblank reason, one or more named targets and a nonempty selection of exec, attach and portforward. Display optional incident reference and severity (sev1 through sev4). Default duration to one hour, require positive duration up to eight hours and accept only positive integer session limits. Omission permits unlimited sessions during the grant.
- **FR-004**: Support named Pods and current and future pods controlled directly or indirectly by a named Deployment, StatefulSet, DaemonSet or Job in the same namespace. Verify ownership and target identity at use. Matching labels alone confer nothing. Node rules follow FR-011.
- **FR-005**: Namespace admins may maintain one optional WorkloadAccessPolicy requiring a session limit, capping duration at or below eight hours, restricting operations and allowing or disabling node requests (allowed by default). Enforce it at filing, approval and amendment. Explain rejected fields and applicable limits.
- **FR-006**: Namespace admins receive approval, denial and revocation rights. Require explicit approval authority and a named human with a stable UID distinct from the requester for each approval. Reject unverifiable identities. Record decision, actor name, UID, time and exact reviewed scope. Denial ends a pending request.
- **FR-007**: Start access at approval and end it exclusively at initial approval time plus effective duration. Allow ordinary exec, attach and port-forward commands without extra flags only for covered operations and targets. Grant no other resource rights.
- **FR-008**: Owners may add or remove targets, change operations and shorten or extend duration on the same request. Apply changes within approved bounds immediately. Hold additional rights for independent review, preserving existing access during review. Rejection discards only the proposed expansion. Never reset elapsed time or session counts. Keep the session cap immutable. Show field-level changes and effective versus pending rights.
- **FR-009**: Count each opened stream once across simultaneous clients, consoles and servers. Give it a unique stable index. Refuse excess starts, including reconnects after exhaustion. Failed connections that never open consume no slot.
- **FR-010**: Owner completion, authorized revocation and expiry must prevent new starts immediately and close every associated stream within 30 seconds, including after shortening past elapsed time. Other edits leave open sessions intact. Terminal decisions cannot be reversed.
- **FR-011**: Node requests permit only exec and attach. Allow local approval only with operator delegation for an isolated node and a running namespace pod there at approval. Otherwise require cluster-wide approval. Recheck delegated eligibility before use and end delegated node access on loss of isolation. Provide a request-specific privileged debug pod on the selected host with host process, network and filesystem visibility. Restrict entry to granted sessions, respect admission controls and remove it when access ends. Report admission failures without widening permissions.
- **FR-012**: Record timestamped input, output and error streams for exec and attach. For port forwarding record connection opening, closing, port and byte totals without payloads. Tie each recording to its request, session, requester, applicable approver, operation, target and start/end times.
- **FR-013**: Request readers, including namespace view holders, may follow history and list, retrieve and replay recordings with original timing, optionally selecting a session by index. Retain requests and recordings together for 720 hours after termination by default, then automatically remove both. Operators may configure retention. Prevent premature removal through ordinary request edits or deletion.
- **FR-014**: Only an active requester may obtain a credential for a terminal service. Restrict it to the issuing request identity, intended workload-access audience and intersection of issued and currently approved scope. Enforce live expiry, revocation and remaining sessions on every start. Support approved time extensions without replacement up to eight hours from initial approval. Disallow further delegation, request management and unrelated access.
- **FR-015**: Emit Kubernetes Events for filing, approval, denial, update (RequestUpdated with field-level differences), revocation and escalation. Offer the same events as JSON to an optional operator-configured cluster notification destination. Escalate an undecided sev1 after ten minutes to human reviewers and keep it pending.
- **FR-016**: Provide kubectl access request, list, describe, approve, revoke, done, watch and replay workflows. Show pending decisions, incident context, changes, remaining time, session usage and decision history. Watch must follow request events.
- **FR-017**: Audit approvals, edits, revocations and session starts and ends at Metadata level. Include request and approver annotations on each session creation. Expose request totals by outcome, approval latency, active session count and cumulative recording bytes to operators.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest** combines a namespaced proposal and its grant. It retains the requester, reviewed revisions, decisions, time window and session history through termination.
- **WorkloadAccessPolicy** defines namespace-wide limits for requests.
- **Session** represents one opened stream charged to exactly one grant. **WorkloadAccessRecording** holds its ordered evidence and shares the request's retention period.
- **Grant credential** delegates limited use of one grant. A **node debug pod** provides temporary host access tied to that grant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In at least 19 of 20 timed drills with a reviewer available, engineers reach a first prompt in under two minutes from starting the request, without platform intervention.
- **SC-002**: Across 100 simultaneous attempts against one single-use approval, exactly one session opens. Every opened session in direct and delegated drills has attributable evidence.
- **SC-003**: In every termination drill, zero new sessions start after termination and all affected streams close within 30 seconds. Routine bookkeeping interrupts zero healthy sessions.
- **SC-004**: In ten incident reviews, reviewers correctly identify both people, the target, operation and timeline from retained evidence without outside records in all ten.
- **SC-005**: All self-approval, unapproved expansion and unauthorized cross-team attempts fail in acceptance drills. All control cases outside participating namespaces retain their prior permissions.

## Assumptions

- **Conflicting approval rules**. The named-human requirement takes precedence over automatic sev1 approval. Escalation only alerts. Immediate edits apply within the last approved scope and duration. Broader access needs another human decision on the same object, a departure from unrestricted extensions in the PRD.
- **Node trust**. Hosting a team pod alone cannot establish that a privileged shell is isolated from other tenants. Local approval assumes explicit operator delegation and dedicated hosts. Shared hosts require operator review. Alpha assumes no blanket admission exemption. Operators must arrange admission for eligible debugging environments.
- **Delegation and evidence**. Current grant state takes precedence over stale credential claims and cached counts. Reliable capture is a condition of access. The PRD's broad viewer access includes sensitive terminal input. Operators must review viewer membership before onboarding. Alpha provides no filtering or data-loss prevention.
- **Operational dependencies**. Operators control enrollment and standing permissions. Identity providers supply stable human identities. Policy changes apply prospectively to new decisions and edits. Operators revoke existing grants for immediate withdrawal. With overlapping direct grants, use the earliest-expiring eligible grant, breaking ties by request name. Replay defaults to all sessions in index order.
- **Alpha scope**. Use built-in kubectl access behind `KUBECTL_ACCESS=1`. Retain the proposed 256 KiB recording unit limit. Defer templates, external recording storage, replay speed controls and search to later consideration. Exclude new node agents, replacement of existing role management and built-in paging or chat clients. Drill sample sizes are proposed acceptance thresholds.
