# Feature Specification: Just-in-Time Workload Access

**Feature Branch** — Detached checkout  
**Created** — 2026-12-24  
**Status** — Draft specification for v1.39 Alpha  
**Input** — Approved WorkloadAccessRequest PRD, design-partner review of 2026-11-24.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get a production shell during a page (Priority: P1)

An engineer files an incident request. The payments team lead reviews it and the engineer uses ordinary kubectl commands to reach the affected workload.

**Why this priority** — This removes the platform on-call from routine approvals while preserving independent review.  
**Independent test** — Use two human identities in an onboarded namespace, with no standing streaming permissions.

1. **Given** a pending 30-minute payments request, **when** the engineer tries to open a shell or approve their own request, **then** both attempts fail.
2. **Given** a team lead can see the target, reason and duration, **when** they approve, **then** the engineer can open the requested shell and the session identifies both people.
3. **Given** the lead denies the request, **when** the engineer retries, **then** access remains closed and the denial appears in the request history.

### User Story 2 - Limit, record and review a session (Priority: P1)

A compliance lead requires one session per approval. An incident commander later replays that session.

**Why this priority** — A count alone cannot tell the reviewer what happened.  
**Independent test** — Use an approved one-session request, two simultaneous clients and a namespace viewer.

1. **Given** one available session, **when** both clients connect, **then** exactly one can interact and the viewer finds one recording under that approval.
2. **Given** a completed session, **when** the viewer selects its session number, **then** terminal activity plays in order with original timing, or the viewer sees connection metadata for a forwarded port.

### User Story 3 - Adjust and end incident access (Priority: P1)

An engineer discovers an affected worker and updates the existing request. The team lead can see exactly what changed.

**Why this priority** — Responders can keep working while the scope of the incident changes.  
**Independent test** — Start with an active shell and amend its request, then revoke it.

1. **Given** the worker and extra hour fall within the approved scope and time ceiling, **when** the requester adds them, **then** the worker becomes accessible immediately and the original shell stays connected.
2. **Given** a proposed addition outside those bounds, **when** the requester submits it, **then** the lead can approve the change on the same request and the addition grants no access until that decision.
3. **Given** open sessions, **when** the engineer marks the work done, the lead revokes access, or the deadline passes, **then** new connections are refused immediately and existing connections close within 30 seconds.

### User Story 4 - Inspect the node running a job (Priority: P2)

A researcher and team lead use the job's placement to identify the node requiring diagnostics.

**Why this priority** — Node incidents require a different trust decision from a shell in a team's pod.  
**Independent test** — Request nodes with and without a team pod, using a team lead and a cluster operator.

1. **Given** a team pod on a node explicitly delegated to the team for host debugging, **when** the lead approves, **then** the requester can open a recorded node debug shell until the grant ends.
2. **Given** a shared node without such delegation or a node without a team pod, **when** the lead approves alone, **then** no debug environment is created. A cluster-authorized approver can decide the request.

### User Story 5 - Use a web terminal (Priority: P2)

An engineer delegates their approved session to a terminal service without giving it their ordinary cluster credential.

**Why this priority** — Console users need the same approval, limits and evidence as command-line users.  
**Independent test** — Mint a credential for an active request and use only that credential from a separate client.

1. **Given** an active grant, **when** the service opens an authorized terminal, **then** its session counts against the engineer's request and is recorded under their identity.
2. **Given** the service still holds the credential, **when** a target is removed or the grant ends, **then** a new connection to the removed target or ended grant fails, including after a control-plane restart.

### Edge Cases

- Concurrent decisions on the same request produce one effective decision. A decision on an obsolete revision cannot approve newly added scope.
- Concurrent starts through different servers and credentials share one session budget. Each admitted stream has a distinct, stable recording identity even if another starts or ends while it is being recorded.
- A failed connection that never opens consumes no session. A disconnect after opening consumes one. Recording failure prevents interactive access or stops an affected stream and leaves a visible incomplete-recording outcome.
- If more than one grant covers an ordinary connection, use the eligible grant expiring first, breaking ties by request UID. Charge and audit exactly that grant. Delegated connections use only their named grant.
- Stale grant state cannot admit a connection after expiry, revocation or narrowing. Recreating a request with the same name cannot revive an old credential or attach old recordings to the new request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Alpha is off by default. An operator enables WorkloadAccessRequests on the API server and controller manager, configures the WorkloadAccess authorizer and labels each participating namespace `access.k8s.io/mode=jit`. Provide a migration guide for identifying and removing standing streaming grants, including grants through other authorization paths. Other namespaces retain existing behavior.
- **FR-002** — A user authorized to create a namespaced `access.k8s.io/v1alpha1` WorkloadAccessRequest supplies a reason and at least one target and verb. Record authenticated requester username, UID and groups. Reject client-supplied identity and subsequent identity changes. Show optional incident reference and severity (sev1 through sev4) to reviewers.
- **FR-003** — Accept named Pods, Deployments, StatefulSets, DaemonSets and Jobs in the request namespace, plus Nodes subject to FR-010. A workload covers its current and future pods through verifiable controller ownership. Matching labels alone confer no access. Allow exec, attach and portforward. Duration defaults to one hour and must be positive and at most eight hours from approval.
- **FR-004** — Pending requests confer no access. A named human with approve permission on the namespace approval subresource may approve or deny. Verify distinct requester and approver UIDs. Reject approval when either identity cannot be established. Record decision, approver username and UID, and decision time. Approval starts the duration clock.
- **FR-005** — The requester may update or patch their active request to change targets, verbs or duration. Show a field-level diff in a RequestUpdated Event and in describe. Apply changes within recorded approval bounds immediately. Broader changes require a fresh decision on the same request. Routine changes preserve open streams. Shortening the deadline into the past expires the grant immediately.
- **FR-006** — Admit ordinary exec, attach and port-forward commands without special flags only for matching active access in an onboarded namespace. Grant no other resource permissions. An optional positive maxSessions caps total sessions opened over the entire request, including delegated sessions. Unset means unlimited within the grant lifetime.
- **FR-007** — The requester can mark their own request done. Authorized namespace administrators can revoke it. Revocation and expiry reject new sessions immediately and disconnect all associated streams within 30 seconds, including streams through other servers. Ended and denied grants cannot be reactivated by editing them.
- **FR-008** — Aggregate approval and revocation into namespace admin. The namespace-bound workload-access-requester role permits create, get, list, watch, update and patch of requests and creation of credentials for the holder's own active requests. Enforce ownership separately from role membership. Protect decision and session history from ordinary edits. View permits get, list and watch of requests and recordings in the reader's namespace.
- **FR-009** — A namespace admin can set one optional WorkloadAccessPolicy with requireMaxSessions, maxDuration (at most eight hours), allowedVerbs and allowNodeTargets (default true). Validate new requests and amendments against policy. Requiring a session limit requires an explicit value. A one-session request cannot gain a second slot through an edit.
- **FR-010** — Node requests permit exec and attach only. Check pod placement at approval time and require cluster-level authority for host access as described in Story 4. On approval, provide a request-specific debug pod pinned to the approved node, with the host visibility required for diagnosis. Confine its use to approved sessions, including in restricted namespaces, and remove it when the grant ends. Keep ordinary pod admission protections effective.
- **FR-011** — Capture timestamped stdin, stdout and stderr for exec and attach. For port forwarding capture open and close times, port and byte counts in each direction. Each recording belongs to one request and session and identifies requester and named approver. Replay supports selection by session and original timing.
- **FR-012** — Keep request history and recordings available to authorized viewers for 30 days after the request ends by default. Operators can configure retention. Garbage-collect both together after retention. Ordinary request edits or removal attempts must preserve retained evidence.
- **FR-013** — Only the requester can mint a bearer credential for their active request. Bind it to the workload-access audience, requester identity and unique grant. Its outer lifetime ends eight hours after original approval. Every use must satisfy the live grant, current scope, session budget and recording requirements. An approved extension within that lifetime requires no credential replacement. The credential grants no general requester privileges.
- **FR-014** — Expose request, list, describe, approve, deny, revoke, done, watch and replay workflows. Emit request Events for filing, approval, denial, update and revocation. An optional operator-configured cluster-wide notification URL receives the same events as JSON. At ten minutes pending, escalate a sev1 request to a human reviewer and emit an escalation Event. Notification delivery cannot itself change a decision.
- **FR-015** — Operators can observe request totals by result, approval latency, active sessions and recording bytes. Approval, updates, revocation and session start/end are auditable at Metadata level. Annotate each session creation with `access.k8s.io/request` and `access.k8s.io/approved-by` so reviewers can correlate it with the recording.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest** — One namespaced record follows the incident from filing to grant termination and retention. Its history distinguishes requested terms, approved bounds and effective terms.
- **WorkloadAccessPolicy** — Namespace rules for acceptable requests. The cluster operator separately controls namespace onboarding and host-debug delegation.
- **Session and WorkloadAccessRecording** — One admitted stream and its ordered recording segments. Session number, actor, target, verb and timestamps connect evidence to the grant.
- **Grant credential** — A request-bound credential a terminal service can present on behalf of the requester.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a timed incident drill with an available team lead, an engineer can file, receive approval and reach the first prompt in under two minutes, with zero temporary role assignments or platform-team interventions.
- **SC-002** — Across direct and delegated access drills, every admitted session has exactly one recording history attributable to the request, engineer and independent human approver. A teammate with viewing rights can identify who approved access and replay the chosen session unaided.
- **SC-003** — In simultaneous attempts against a one-session grant, exactly one session opens. In revocation and expiry drills, zero subsequent sessions open and all existing streams end within 30 seconds.
- **SC-004** — A team lead and engineer complete the incident amendment workflow on the original request without losing an existing authorized shell. Across cross-team and shared-node trials, zero sessions exceed the team's delegated authority.
- **SC-005** — A console user completes the same request-to-terminal drill with one delegated credential, including an approved extension. After the request ends, the same credential admits zero sessions.

## Assumptions

- Where the PRD's proposed mechanisms conflict with its goals, independent human approval, tenant isolation and accurate session evidence govern. In particular, the ten-minute sev1 escalation summons a reviewer. Machine approval would break G2.
- To reconcile immediate edits with independent approval, the reviewer may explicitly authorize a bounded set of targets, verbs and an end time for anticipated changes. By default those bounds equal the filed terms. An amendment outside them requires review of the diff. Existing access continues under its last approval during review.
- A host shell can affect every tenant on the node. Pod co-location alone is insufficient evidence of authority. Operators can predelegate host debugging on dedicated nodes to preserve team self-service. Shared-node host debugging requires cluster-authorized human approval. This qualifies PRD FR-16.
- A credential's embedded scope and delayed session bookkeeping cannot override the current grant or its session cap. If the current decision cannot be verified, delay or refuse admission. Routine bookkeeping after admission preserves the stream.
- Operators onboard namespaces only after removing other standing streaming access. Namespace viewers are trusted to see sensitive terminal contents, including input. Operators must account for that exposure when assigning view.
- Alpha includes kubectl access in kubectl proper behind KUBECTL_ACCESS=1. Use original-speed replay with session selection. Defer templates for recurring access, external recording storage, replay speed controls and search to later consideration. Retain the PRD's 256 KiB compressed chunk limit as an Alpha planning constraint.
- Alpha uses the existing control plane and requires no new node component. Chat and paging bridges, command filtering and data-loss prevention are outside scope.
