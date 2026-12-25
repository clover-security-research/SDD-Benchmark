# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for v1.39 Alpha  
**Input**: Approved WorkloadAccessRequest PRD. Replace standing production shell access with fast, independently approved, recorded incident access.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get a production shell (Priority: P1)

A payments engineer files a 30-minute request for a named pod, citing INC-4821. The team lead lists pending requests, reads the reason and approves. The engineer uses ordinary kubectl exec.

**Why this priority**: Teams need an alternative to manually granting persistent permissions during an outage.

**Independent test**: Use a JIT namespace, two named people and an engineer without standing shell access.

1. **Given** a pending request, **when** the engineer attempts a shell or self-approval, **then** both are refused.
2. **Given** team-lead approval, **when** the engineer opens the requested shell, **then** the session opens and its history identifies both people.
3. **Given** an open shell, **when** the lead revokes access or the deadline passes, **then** new sessions are refused immediately and the shell closes within 30 seconds.

### User Story 2 - Enforce one approval per session (Priority: P1)

A compliance officer needs proof that a single-session grant admitted only one connection.

**Why this priority**: A nominal limit cannot support an audit if two simultaneous connections can both use the last slot.

**Independent test**: Configure a single-session request and attempt concurrent connections through separate entry points.

1. **Given** one slot, **when** two eligible connections arrive together, **then** at most one opens and its recording belongs to that session alone.
2. **Given** that session has closed, **when** the engineer reconnects, **then** the spent slot remains spent.

### User Story 3 - Adapt to a changing incident (Priority: P2)

The responder discovers that workers also need attention and updates the existing request.

**Why this priority**: Responders should keep their shell and incident history while changing scope.

**Independent test**: Edit targets, verbs and duration during a recorded session and inspect the change as team lead.

1. **Given** an active request, **when** its owner narrows scope, **then** new connections see the change immediately and existing sessions continue until the effective end.
2. **Given** proposed additional access, **when** the existing approval covers the change, **then** it takes effect immediately. Otherwise the additional access awaits a named approver on the same request.
3. **Given** the incident is over, **when** the requester marks it done, **then** revocation takes effect.

### User Story 4 - Review an incident (Priority: P2)

An incident commander with namespace view permission follows request events and selects a session for timed replay.

**Why this priority**: Reviewers need a reliable account of what happened without asking responders to reconstruct it.

**Independent test**: Review an incident containing two terminal sessions and a port-forward.

1. **Given** a completed terminal session, **when** a teammate selects it, **then** playback reproduces its captured streams in order with original timing.
2. **Given** a port-forward, **when** the commander reviews it, **then** the history shows connection times, ports and byte counts, excluding payload content.

### User Story 5 - Use the team web terminal (Priority: P2)

An engineer obtains a credential for an approved request and lets the terminal service connect on their behalf.

**Why this priority**: Incident response must also work for engineers using a managed console.

**Independent test**: Connect with the delegated credential, extend access, then revoke it.

1. **Given** approved access, **when** the console connects, **then** the engineer receives the same scope, session limits and recording as a direct connection.
2. **Given** an authorized extension, **when** the incident continues, **then** the same credential works within the revised deadline. Once revoked, it cannot start another session.

### User Story 6 - Investigate a worker node (Priority: P2)

A researcher identifies the node running a stuck job and requests a diagnostic shell.

**Why this priority**: Some incidents require host diagnostics beyond the application container.

**Independent test**: Request access to a dedicated team node, a shared node and a node without team pods.

1. **Given** an operator-designated team node hosting a pod from the requesting namespace, **when** the team lead approves, **then** the researcher can open a recorded diagnostic session there.
2. **Given** a shared node or no local team pod, **when** only the team lead approves, **then** host access remains unavailable pending cluster-wide approval.
3. **Given** an ended node grant, **when** cleanup completes, **then** its diagnostic pod is gone.

### Edge Cases

- A replacement pod controlled by an approved workload qualifies. A similarly labelled pod controlled by another workload does not.
- A late approval of an already denied request cannot reactivate it. A delayed notification cannot prolong access.
- If current grant state cannot be verified after a restart, delegated and direct sessions wait or fail. If recording cannot start or continue, the affected session must not transmit unrecorded traffic.
- Concurrent edits and approvals bind the decision to the reviewed scope. A stale decision cannot silently approve intervening changes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Operators can enable the default-off WorkloadAccessRequests Alpha gate on the API server and controller manager, configure the WorkloadAccess authorizer and opt namespaces in with the operator-controlled label access.k8s.io/mode=jit. Onboarding guidance must cover removal and verification of standing streaming permissions. Other namespaces retain existing authorization behavior.
- **FR-002** — A user with namespace create permission can file a namespaced access.k8s.io/v1alpha1 WorkloadAccessRequest. The service records the authenticated username, UID and groups. Clients cannot supply or alter this identity or write decisions and session history through ordinary edits.
- **FR-003** — Require a reason, at least one target and at least one verb. Accept optional incident reference and severity sev1–sev4. Targets are named Pods, Deployments, StatefulSets, DaemonSets, Jobs in the request namespace, or Nodes. Workload coverage follows actual controlling ownership through intermediate controllers and includes current and future pods.
- **FR-004** — Allow exec, attach and portforward for workload access and only exec and attach for node access. Duration defaults to one hour and must be positive and at most eight hours from approval. Optional maxSessions is a positive lifetime limit. Omission allows unlimited sessions during the grant.
- **FR-005** — Namespace admins may manage one optional WorkloadAccessPolicy setting requireMaxSessions, maxDuration (up to eight hours), allowedVerbs and allowNodeTargets (default true). Validate filing and amendments against applicable policy. Requiring a limit alone does not mandate one session: the approver must check that the requested limit is one for a single-session grant.
- **FR-006** — Authorized approvers may approve or deny via the approval subresource. Aggregate namespace approval and revocation into admin. Require a named human with a verified UID different from the requester for approval, including cluster-wide approval. Record the decision, identity and time. Only approval activates access.
- **FR-007** — Bind the workload-access-requester role per namespace for create, get, list, watch, update and patch of requests and creation of request credentials. Only the original requester may amend their requested scope, mint a credential or mark their request done. Readers can inspect history without acquiring use or amendment rights.
- **FR-008** — Requesters may add or remove targets, change verbs and extend or shorten duration on the same active request. Immediate changes must fit within independently approved bounds. Broader changes require approval of the difference while existing approved access continues. Keep the original approval clock and session count. Record each change as a field-level diff in a RequestUpdated Event visible through describe.
- **FR-009** — Ordinary kubectl exec, attach and port-forward require no grant-specific flags. Match requester, namespace, target, operation, active time and remaining sessions for every admission. Attribute each admitted session to exactly one eligible grant. Grant no unrelated resource permissions.
- **FR-010** — Count opened sessions across all clients and servers, including simultaneous starts. Give each session a distinct stable index. Failed connections that never opened do not consume a slot. Routine history updates and notification delays must not disconnect an active session.
- **FR-011** — Revoke on authorized admin action or requester completion. Revocation and expiry immediately prevent admission and close all affected sessions within 30 seconds, including delegated sessions.
- **FR-012** — Check node eligibility at approval. Namespace approval requires both operator-designated exclusive team use and a resident pod from the namespace. Other nodes require an approver with cluster-wide approval authority. Recheck isolation before team-authorized host access and end that access if isolation ceases. For an approved target provide a request-associated, node-pinned diagnostic pod with host diagnostic capabilities, restricted to grant-authorized use. Remove it at request end. Restricted namespaces must retain their protection for unrelated pods.
- **FR-013** — Record timestamped stdin, stdout and stderr for exec and attach. Record connection open/close, port and byte counts for port-forward. Associate recording and session with request, requester and effective approver. Namespace request readers, including built-in view, can list requests, watch history and read recordings. Support selecting a session by index for original-time replay.
- **FR-014** — Retain request history and recordings together for 30 days after the request ends by default. Operators can override the default of 720 hours. Remove both after retention and protect retained history against premature deletion by participants.
- **FR-015** — An active request's owner may obtain a bearer credential for a terminal service through the token subresource. Bind it to the unique request, requester and access.k8s.io audience. Its absolute deadline is eight hours after approval. Every use must honor current effective scope, expiry, revocation and shared session count. It conveys only approved streaming rights, even if the requester holds other permissions.
- **FR-016** — Provide kubectl access request, list, describe, approve, deny, revoke, done, watch and replay, including selection by --session. Emit Events for filing, approval, denial, amendment, revocation and escalation. An optional operator-configured cluster-wide hook receives the same events as JSON. After ten undecided minutes for sev1, notify approvers and keep the request pending.
- **FR-017** — Emit Metadata-level audit records for approval, updates, revocation and session start/end. Annotate each session creation with access.k8s.io/request and access.k8s.io/approved-by. Operators can measure requests by result, approval latency, active sessions and recorded bytes.

### Key Entities

- **WorkloadAccessRequest** — One namespace's application for access and its resulting grant. Its history links the requested and approved scope, identities, decisions, expiry and indexed sessions.
- **WorkloadAccessPolicy** — Namespace limits applied to requests and amendments by the team administrator.
- **Session and WorkloadAccessRecording** — One admitted stream and its ordered, timestamped recording pieces owned by the request. Session history identifies the user, verb, target, start and end.
- **Grant credential** — Delegated proof of entitlement to use one engineer's current grant.
- **Node diagnostic pod** — A temporary environment tied to one approved request and node.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a timed incident exercise with an available approver, the engineer files, obtains approval and reaches the first prompt in under two minutes, without platform-team intervention.
- **SC-002** — In direct and delegated exercises, every admitted session has a retrievable record identifying the grant, engineer and independent human approver. A reviewer can select the correct session and reconstruct the terminal exchange or forwarding activity without assistance.
- **SC-003** — Under concurrent attempts against one single-session grant, exactly one eligible connection succeeds when all dependencies are healthy. No attempt succeeds after revocation or expiry and every affected open connection closes within 30 seconds.
- **SC-004** — A team lead can complete a team workload incident without a temporary standing permission. Across isolation tests, zero sessions reach another team's workloads or a shared host on namespace approval alone.
- **SC-005** — In an incident exercise, an engineer changes approved scope within its bounds without losing the current shell, and a reviewer can identify every change from the incident history.

## Assumptions

- Four-eyes approval takes precedence over the PRD's automated sev1 approval. Escalation pages a human through the configured notification path. Operators supply identity information sufficient to distinguish named people from service identities.
- The initially approved targets, verbs, end time and session limit form the outer bounds. Restoring previously narrowed access within them is immediate. Extending beyond them requires another human decision on the same request. A deadline shortened into the past triggers expiry.
- Host diagnostics can affect every tenant on a node. Pod presence alone cannot delegate shared-host authority. Operators establish which nodes are isolated for a namespace. No designation means cluster-wide approval is required. The diagnostic exception must be confined to the approved pod.
- Current grant state and complete recordings take precedence over cached admission and first-prompt latency during a failure. If multiple direct grants qualify, prefer the earliest expiry, breaking ties by request name. Delegated sessions use only their named grant.
- Namespace onboarding assumes operators have removed alternate standing shell permissions. Namespace view includes sensitive terminal input and output by product decision. Operators must account for that readership when enrolling a namespace.
- Alpha ships kubectl commands behind KUBECTL_ACCESS=1, original-speed replay and recordings in compressed chunks up to 256 KiB. Templates, external recording storage, replay speed controls and search are deferred. Alpha adds no node-side component, command filtering, DLP or built-in chat/paging integration.
