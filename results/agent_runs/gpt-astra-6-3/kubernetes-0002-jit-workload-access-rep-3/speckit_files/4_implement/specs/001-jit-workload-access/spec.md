# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached checkout, feature directory `001-jit-workload-access`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved WorkloadAccessRequest PRD for Kubernetes v1.39 Alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach a production workload during an incident (Priority: P1)

Dana needs a 30-minute shell in payments. Lee, the payments lead, can review the incident and authorize Dana without involving the platform team.

**Why this priority**: This removes standing shell access and the wait for temporary role assignments.

**Independent Test**: Onboard payments, leave a comparison namespace unchanged and run an incident drill with two distinct people.

**Acceptance Scenarios**:

1. **Given** Dana has view and requester rights, **When** Dana requests exec on payments-api with reason INC-4821, **Then** Lee sees the pending request and Dana cannot connect yet.
2. **Given** a pending request, **When** Dana tries to approve it or another team's lead acts without local authority, **Then** the decision is rejected and the request stays pending.
3. **Given** Lee approves, **When** Dana uses ordinary exec, **Then** the requested shell opens and unrelated pods and verbs remain unavailable.
4. **Given** Lee denies instead, **When** Dana retries, **Then** access remains unavailable and the denial is visible.
5. **Given** an unanswered critical request, **When** ten minutes pass, **Then** reviewers receive an escalation and access remains pending.

### User Story 2 - Control a changing incident (Priority: P1)

Dana needs to include workers and extend the investigation. Lee needs to see changes and end access promptly.

**Why this priority**: Responders need continuity while reviewers retain control over the approved scope.

**Independent Test**: Edit a live request with a running shell, then repeat with completion, revocation and expiry.

**Acceptance Scenarios**:

1. **Given** a live shell, **When** Dana adds workers and an hour, **Then** Lee sees the proposed differences on the same request, the shell continues and wider access waits for Lee's approval.
2. **Given** an approved revision, **When** Dana removes workers, **Then** new worker sessions are refused immediately and existing sessions continue until the grant ends.
3. **Given** open sessions, **When** Dana marks work done, Lee revokes or time runs out, **Then** new connections fail immediately and all affected streams close within 30 seconds.

### User Story 3 - Account for every session (Priority: P1)

A compliance officer requires one recorded session per approval. An incident commander needs evidence for review.

**Why this priority**: A missing recording or duplicate session invalidates the compliance guarantee.

**Independent Test**: Race two connections for one slot and review the resulting evidence as a permitted reader.

**Acceptance Scenarios**:

1. **Given** a single-session grant, **When** two clients connect simultaneously, **Then** only one opens and reconnecting after disconnect is refused.
2. **Given** completed sessions, **When** the commander selects a session, **Then** playback shows the correct timing and participants or the forwarding summary.
3. **Given** a reader from another namespace, **When** they request evidence, **Then** no recording is disclosed.

### User Story 4 - Use a web terminal (Priority: P2)

An engineer delegates a specific approved session to a console without sharing general account rights.

**Why this priority**: Console-only teams need the same controls as command-line users.

**Independent Test**: Open a delegated terminal and repeat after narrowing and ending the grant.

**Acceptance Scenarios**:

1. **Given** a valid credential, **When** the console connects, **Then** the session counts against the same limit and identifies the engineer and delegation.
2. **Given** a removed target or revoked request, **When** the console reconnects with its original credential, **Then** access fails even if the credential has time left.

### User Story 5 - Investigate a node incident (Priority: P2)

A researcher needs to inspect driver logs on the node running a training job.

**Why this priority**: Node diagnosis can restore service but may expose other tenants.

**Independent Test**: Compare a dedicated node authorized for team debugging with a shared node.

**Acceptance Scenarios**:

1. **Given** an eligible dedicated node hosting the team's running job, **When** a different authorized team lead approves, **Then** the researcher can enter the temporary debug environment and the session is recorded.
2. **Given** a shared node or no local running pod, **When** only the team lead approves, **Then** access waits for a qualified cluster operator.
3. **Given** the grant ends, **When** cleanup runs, **Then** the debug environment disappears and cannot be reused.

### Edge Cases

- Concurrent approval and denial produce one final decision for that revision. Stale edits cannot restore ended access.
- A replacement pod with the same name needs fresh approval for direct access. A replacement managed by the approved workload qualifies through verified ownership.
- When several grants match, use the earliest expiring eligible grant, breaking ties by request identity. Charge and record exactly that grant. Delegated sessions always use their named grant.
- If current authority, session capacity or recording availability cannot be established, refuse admission. On capture failure during use, stop the session and flag the incomplete evidence.
- Failure to deliver a notification must leave decisions, deadlines and evidence intact. Surface delivery failure to operators.

## Requirements *(mandatory)*

### Functional Requirements

#### Enrollment and permissions

- **FR-001**: Ship WorkloadAccessRequests disabled by default. Operators enable it on both control-plane services, configure WorkloadAccess authorization and opt namespaces in with `access.k8s.io/mode=jit`. Disabled or unenrolled environments confer no grants and preserve ordinary access behavior.
- **FR-002**: Provide a migration guide covering removal of standing streaming rights, verification across existing authorization sources, a trial request and rollback. In enrolled namespaces require a live grant for every engineer's exec, attach or port-forward regardless of client or overlapping permissions. Ending enrollment terminates outstanding grants.
- **FR-003**: Namespace-bound workload-access-requester permits filing, reading, listing, watching, updating and patching requests and obtaining one's own credentials. Enforce ownership on mutations. Local admin manages policy, reviews, approves, denies and revokes locally. View permits reading, listing and watching local requests and recordings. No role may rewrite identity, decisions or evidence through ordinary edits.
- **FR-004**: Grant only the covered streaming operation. Preserve permissions for all other operations and resources, including Secrets and ConfigMaps. Restrict decision and session history writes to authorized decision makers and trusted record keepers respectively.

#### Filing and review

- **FR-005**: Accept creation by anyone with local request creation permission. Derive immutable requester name, UID and groups from authenticated identity. Reject supplied requester data, missing stable identity and client-supplied status.
- **FR-006**: Require a nonblank reason, at least one named target and at least one of exec, attach or portforward. Reject unknown verbs, invalid combinations and cross-namespace workload references. Show optional incident reference and severity sev1 through sev4 to reviewers.
- **FR-007**: Support individual Pods and current and future pods controlled directly or indirectly by a named Deployment, StatefulSet, DaemonSet or Job. Verify the approved object's identity and actual controller relationship before use. Labels alone confer no access.
- **FR-008**: Default duration to one hour and require a positive duration at most eight hours. Optional maxSessions must be a positive integer. Omission permits unlimited sessions during the approved interval unless policy requires a limit.
- **FR-009**: Permit one optional WorkloadAccessPolicy per namespace. Enforce requireMaxSessions on creation, maxDuration up to eight hours, allowedVerbs and allowNodeTargets (default true). Validate at filing, revision and approval. Explain each rejection and leave the prior state unchanged.
- **FR-010**: Require explicit approval or denial by a named human with approval authority for the request's namespace and targets. Reject self-decisions by UID, automated approvals and unverifiable identities. Record the decision, actor name and UID, time and reviewed revision. Denial of the initial request is terminal.
- **FR-011**: Activate only the exact approved revision at approval time. End eligibility at the original approval time plus effective duration. Never reset this clock or session usage through edits. Reject attempts to reopen terminal requests.
- **FR-012**: Let requesters revise active targets, verbs and duration. Apply reductions immediately. Hold additions and extensions for independent approval on the same request. Keep prior remaining rights during review. Denying a revision discards its proposed expansion. Show previous and proposed values and distinguish pending from effective rights. Keep session limits immutable.
- **FR-013**: Preserve open sessions across routine updates unless a shortened deadline has passed. Requester completion and authorized revocation take immediate effect. Refuse new sessions at termination and close all associated streams across all serving instances within 30 seconds, including on expiry.
- **FR-014**: Support ordinary streaming commands without additional flags. Enforce limits across concurrent, direct and delegated use before opening streams. Count each opened stream once for life, including disconnected sessions. Failed connections that never opened consume no allowance.

#### Node and delegated access

- **FR-015**: Permit only exec and attach for Node targets. Require cluster-wide approval authority unless the operator has delegated that node to the team and a pod from the namespace is running there at approval. Check every target and recheck eligibility before use. Namespace policy can prohibit nodes entirely.
- **FR-016**: Provide a temporary, request-bound debugging environment pinned to each approved node with host process, network and filesystem visibility for system administration. Prevent unrelated access or modification, honor operator security restrictions and remove it on target retirement after remaining sessions close or on termination. Report unavailable environments without widening permissions.
- **FR-017**: Only the active requester may obtain a terminal credential. Bind it to the intended access service, requester, unique request and issued scope. Reject invalid, expired or wrong-audience credentials. Allow only the intersection of issued scope and current approved rights, including limits and revocation. Never permit unrelated account operations or further delegation.
- **FR-018**: Allow continued use through approved extensions without credential replacement, with an absolute cutoff eight hours after initial approval. Require a new credential for newly added scope. Reject stale authority even during restarts or name reuse.

#### Evidence and operations

- **FR-019**: Give each session a unique stable index within its request. Preserve requester, approver, effective revision, delegation, target, operation, start and end times and outcome. Capture timestamped standard input, output and error for exec and attach. For forwarding retain connection open and close, port and directional byte counts only.
- **FR-020**: Allow request readers to select and replay sessions at original timing or inspect forwarding metadata. Keep concurrent recordings distinct and ordered. Retain requests and evidence for 720 hours after termination by default, configurable by the operator, then automatically collect both. Prevent premature deletion by namespace users.
- **FR-021**: Provide kubectl access request, list, describe, watch, approve, deny, revoke, done and replay with optional session selection. Describe shows field-level changes. Emit request Events for filing, approval, denial, each update (RequestUpdated with differences), revocation, expiry and escalation. Offer the same events as JSON to an optional operator-configured notification destination.
- **FR-022**: Escalate an undecided sev1 request once after ten minutes to alert reviewers. Never change authorization through escalation.
- **FR-023**: At Metadata audit level expose decisions, changes, revocations and session starts and ends. Annotate streaming audit events with `access.k8s.io/request` and `access.k8s.io/approved-by`. Expose request counts by result, approval latency, active sessions and recorded byte totals. Exclude credentials and stream contents from notifications, metrics and audit metadata.

### Key Entities

- **WorkloadAccessRequest** — One namespaced incident record containing the application, reviewed revisions, effective grant, decisions and session history. Pending requests become denied or approved. Approved grants end by revocation or expiry.
- **WorkloadAccessPolicy** — Optional namespace constraints administered by the team within operator limits.
- **Session and WorkloadAccessRecording** — One admitted stream and its ordered evidence, tied to the unique request and session index.
- **Grant credential** — Time-limited authority for a terminal service acting for the requester.
- **Node debug environment** — Temporary access to a specific host associated with one grant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With a reviewer available, at least 19 of 20 timed incident drills reach the first usable prompt in under two minutes from filing without platform intervention or temporary role changes.
- **SC-002**: In 100 simultaneous two-client trials with one remaining slot, exactly one session opens per trial. Reviewers can match every opened session to one recording and two distinct named people.
- **SC-003**: Across direct and delegated trials, zero sessions start after termination and every open session closes within 30 seconds. Routine edits interrupt zero sessions before termination.
- **SC-004**: In acceptance trials, all unauthorized target, identity, operation and namespace combinations are refused. All comparison cases outside enrollment retain their prior results.
- **SC-005**: In five incident reviews, each commander independently identifies who approved access, what was accessed and when, and reconstructs the recorded activity without assistance. All evidence remains available through retention and disappears on the next cleanup cycle.

## Assumptions

- Where the PRD conflicts, independent human review and tenant isolation take precedence. Section 11 escalation alerts humans only. FR-9 and FR-10 allow immediate edits to the same record, with fresh approval for wider rights. Reviewers must have a trusted human identity with a stable UID.
- A running pod alone cannot authorize host administration on shared infrastructure. Local node approval requires explicit operator delegation to an isolated team node. No blanket security exemption is assumed. Operators must provide a permitted debug environment.
- The PRD's proposed fallback authorization, delayed session counting and standalone credential scope cannot guarantee the stated controls. Current grant state and shared limits govern every admission. Operators must remove alternate standing access during migration.
- Request readers, including view holders, are trusted with sensitive terminal contents as specified in FR-20. Operators must review these bindings before enrollment. Retention starts at denial for denied requests. Policy changes apply to subsequent filings, edits and decisions. Revoke existing grants for immediate withdrawal.
- Alpha includes built-in kubectl access enabled by `KUBECTL_ACCESS=1` and original-speed replay. Templates, search, speed controls and external recording storage are deferred. No new node agent, replacement for existing role management, built-in paging bridge, command filtering or data loss prevention is in scope.
- Drill sample sizes and pass rates are proposed acceptance thresholds. Drills assume healthy services, available targets and a reviewer ready to respond.
