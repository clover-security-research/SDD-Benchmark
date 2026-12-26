# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for v1.39 Alpha  
**Input**: Approved PRD for WorkloadAccessRequest, reviewed by design partners on 2026-11-24.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach a production workload during a page (Priority: P1)

Dana has read access to payments. During INC-4821 she asks for 30 minutes of shell access to a named pod. Lee, the payments lead, sees the reason and approves. Dana starts an ordinary shell and marks the request complete when the incident ends.

**Why this priority**: The team can respond without waiting for a platform operator to change permissions.

**Independent Test**: Run the incident drill with two named users in an onboarded namespace.

**Acceptance Scenarios**:

1. **Given** a pending request, **when** Dana tries to open a shell or approve her own request, **then** both actions are refused.
2. **Given** Lee's approval, **when** Dana uses ordinary kubectl exec on the named pod, **then** the shell opens and its history identifies both people.
3. **Given** a running shell, **when** Lee revokes access or Dana marks it done, **then** further sessions are refused immediately and the shell closes within 30 seconds.

### User Story 2 - Account for a single session (Priority: P1)

A compliance lead limits a grant to one session. An incident commander later reviews the responder's actions.

**Why this priority**: A team retiring its bastion needs a reliable session limit and evidence of what happened.

**Independent Test**: With one approved slot, start two simultaneous connections and replay the admitted session as a namespace viewer.

**Acceptance Scenarios**:

1. **Given** one remaining slot, **when** both connections arrive, **then** only one opens, has its own recording, and consumes the slot even after disconnect.
2. **Given** a closed session, **when** a payments viewer selects its recording, **then** replay reproduces its recorded timeline. A viewer with access only to another namespace cannot retrieve it.

### User Story 3 - Adjust a running incident (Priority: P2)

Dana adds a worker deployment and extends the window while investigating the same incident.

**Why this priority**: A responder can follow an incident across team workloads without starting the approval workflow again.

**Independent Test**: Keep the original shell open while changing the grant and inspecting the update as Lee.

**Acceptance Scenarios**:

1. **Given** a live request, **when** Dana adds an eligible workload and extends the duration within policy, **then** its current and future pods become eligible immediately and Lee sees the changed fields.
2. **Given** an open session, **when** Dana removes its workload, **then** the stream continues until closure or grant termination and new connections to that workload are refused.

### User Story 4 - Diagnose a node incident (Priority: P2)

A researcher requests access to the node hosting a stalled job. The team lead reviews the node and job placement before granting access.

**Why this priority**: Node incidents need a separate decision because the diagnostic environment exposes the host.

**Independent Test**: Submit requests for two nodes, only one of which hosts a team pod, and check who may approve each.

**Acceptance Scenarios**:

1. **Given** operator authorization for team-level node debugging and a team pod on the node, **when** the lead approves, **then** the researcher can open a recorded diagnostic shell on that node.
2. **Given** a node without a team pod at decision time, **when** the lead attempts approval, **then** the request remains pending for a cluster-wide approver.

### User Story 5 - Open a web terminal (Priority: P2)

An engineer gives a terminal service a credential for an approved request. The service opens a recorded session on the engineer's behalf.

**Why this priority**: Engineers using a web console need the same access window and accountability as command-line users.

**Independent Test**: Use a delegated credential before and after changing and revoking the request.

**Acceptance Scenarios**:

1. **Given** an active grant, **when** the engineer extends it within policy, **then** the console can keep using its credential within the revised window.
2. **Given** a revoked grant, **when** the console reconnects with its original credential, **then** access is refused even if the credential has time remaining.

### Edge Cases

- Denial, expiry and revocation are terminal. A delayed approval, update or reconnect cannot revive the request. Shortening the window into the past triggers expiry immediately.
- Concurrent starts on different entry points share one limit. Retries and overlapping grants must preserve distinct recordings and charge each admitted session to exactly one eligible request. A delegated credential always selects its own request.
- If current grant state or recording availability cannot be established, refuse a new session. If capture fails during a session, stop forwarding, close the session and mark its history incomplete.
- A recreated request with the same name cannot inherit credentials, recordings or sessions. Membership of a workload follows actual controlling ownership within the namespace.
- Evaluate all node targets at approval. An active edit adding a node requires a fresh node decision before that node becomes usable. Other approved access continues.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Alpha is off by default. Operators enable WorkloadAccessRequests on both control-plane components, configure the WorkloadAccess authorizer and label participating namespaces access.k8s.io/mode=jit. Provide an onboarding guide covering removal and verification of standing streaming permissions. Other namespaces retain existing authorization behavior. |
| FR-002 | A principal with create permission may file a namespaced access.k8s.io/v1alpha1 WorkloadAccessRequest. The server records authenticated username, UID and groups. Reject client-supplied requester identity and attempts to change it or fabricate status. |
| FR-003 | Require a reason, at least one target and at least one verb. Accept Pod, Deployment, StatefulSet, DaemonSet, Job and Node names. Workload targets cover current and future controlled pods. Accept exec, attach and portforward, restricted to exec and attach for node targets. Show optional incidentRef and severity (sev1 through sev4) to approvers. |
| FR-004 | Duration defaults to one hour and must be positive and at most eight hours from approval. An optional positive integer maxSessions limits lifetime starts. Omission permits unlimited starts within the active window unless namespace policy requires a limit. |
| FR-005 | The approval subresource accepts approval or denial only from an authorized named person with a verified UID different from the requester. Record decision, identity and time. Approval starts the window at approvedAt and records Approved and approvedBy. Pending and denied requests confer no access. |
| FR-006 | Aggregate namespace approval and revocation into admin. Provide workload-access-requester for namespace binding with create, get, list, watch, update and patch on requests and create on the token subresource. Enforce requester ownership for incident edits, completion and credential issuance. |
| FR-007 | The active requester may add or remove targets, change verbs and adjust duration within namespace policy. Apply valid edits immediately for new sessions, subject to node approval. Preserve open sessions through routine edits and bookkeeping. Reject edits to approval, session count or cap. Show field-level changes in RequestUpdated events and access describe. |
| FR-008 | Ordinary kubectl exec, attach and port-forward need no grant flag. Grant only the active requester's approved streaming actions on covered pods. Other resource access follows ordinary permissions. Enforce the session cap across direct and delegated use. |
| FR-009 | Revocation by an administrator, requester completion and expiry refuse new sessions immediately and close all associated streams within 30 seconds. Record the end state and time even when no streams remain. |
| FR-010 | Node access requires namespace policy permission. For namespace approval, require a pod from that namespace on the node at approval time and operator delegation for that node. Otherwise require cluster-wide approval. Provide a request-specific host diagnostic pod on the approved node, including in restricted namespaces when expressly authorized. Remove it at grant end. Only approved request sessions may use this diagnostic environment. |
| FR-011 | Capture timestamped stdin, stdout and stderr for exec and attach. For port-forward capture connection open/close, port and byte counts. Associate each session's index, requester, approver, target, verb, start/end and recording with its request. Preserve isolation and order under simultaneous starts. |
| FR-012 | Namespace view includes get, list and watch on requests and their recording history. Request readers can replay a selected session using access replay with original timing. Retain history for 30 days after termination by default, configurable by the operator via --workload-access-recording-retention (default 720h). Remove the request and recordings together after retention. |
| FR-013 | Only the active requester may mint a bearer credential for a terminal service. Bind it to that request, requester and access.k8s.io audience. Its absolute lifetime ends eight hours after approval. Every use observes current grant state, targets, verbs, ownership and remaining slots, including after restart. It conveys no general requester permissions. |
| FR-014 | A namespace admin may maintain one WorkloadAccessPolicy specifying requireMaxSessions on new requests, maxDuration up to eight hours, allowedVerbs and allowNodeTargets (default true). Validate filing and edits against applicable limits. A namespace policy cannot confer cluster-level authority. |
| FR-015 | Provide kubectl access request, list, approve, revoke, describe, done, watch and replay, including selection by session index. Filing, approval, denial, update and revocation emit request Events available through watch and an optional operator-configured cluster-wide JSON notification hook. A sev1 still pending at ten minutes emits an escalation notification and remains pending for human review. |
| FR-016 | Audit approval, update, revocation and session start/end at Metadata level. Annotate each session creation with access.k8s.io/request and access.k8s.io/approved-by. Expose workload_access_requests_total by result, workload_access_approval_latency_seconds, workload_access_sessions_active and workload_access_recording_bytes_total. |

### Key Entities

- **WorkloadAccessRequest** carries one incident's desired scope, authenticated requester, decision, effective interval, end state and session history within one namespace.
- **WorkloadAccessPolicy** expresses the team-wide limits that approvers and requesters see when filing or changing a request.
- **Session and WorkloadAccessRecording** link one admitted stream to its ordered evidence. Recording chunks belong to the same namespace and request throughout retention.
- **Grant credential** lets a terminal service act for the engineer within one grant. A **node debug pod** provides the host diagnostic environment for one approved request and node.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a timed incident drill with an available approver, a responder files a request, obtains team approval and reaches the first prompt in under two minutes without a platform ticket or temporary role assignment.
- **SC-002** Every admitted session in direct and web-console drills is attributable to one request, engineer and distinct human approver. A reviewer can select each completed recording and reconstruct the terminal timeline or port-forward connection history.
- **SC-003** In a one-session drill with simultaneous starts, exactly one session opens. Zero new sessions open after expiry or revocation and every existing session closes within 30 seconds.
- **SC-004** During an in-policy workload expansion and extension, the responder reaches the newly covered workload and completes the original session without interruption. The lead can identify every changed field.
- **SC-005** In a two-team drill, neither team can approve access to the other's workloads. Each team completes its own workload investigation without cluster-level intervention.

## Assumptions

- The four-eyes goal governs the conflict with automatic sev1 approval. Escalation pages a human through the configured notification channels. Authentication must distinguish named humans from services and supply stable UIDs.
- An approver authorizes requester-managed edits within the team's workload boundary and policy for up to eight hours from the original decision. Node authority is separate. Host diagnostics can affect all tenants of a node, so operators must expressly delegate eligible nodes to a team before local approval is sufficient. Permission to schedule a pod alone does not confer host authority.
- The live grant governs delegated access even when a credential's embedded scope or a local copy is stale. Correct admission and recording take precedence over first-prompt latency during failures.
- Onboarding assumes operators remove standing grants across configured authorization sources and trust namespace viewers with full incident recordings, including terminal input. Alpha provides neither command filtering nor DLP.
- Alpha ships the commands in kubectl behind KUBECTL_ACCESS=1 and requires no new node-side component. Replay uses original timing only. Request templates, playback speed and search, and external storage for large recordings are deferred. Alpha uses the PRD's 256 KiB recording chunk limit.
