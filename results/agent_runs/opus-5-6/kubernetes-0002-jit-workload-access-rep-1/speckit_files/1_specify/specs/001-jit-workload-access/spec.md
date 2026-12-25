# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`). A built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

> References such as "PRD FR-9" or "PRD §9" point to the source PRD. Where the PRD contradicts its own goals, this spec picks a resolution; every such change is listed in [Deviations from the PRD](#deviations-from-the-prd). Resource, role and command names are part of the user-facing contract and are therefore named here; mechanisms are left to planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get approved access to a workload (Priority: P1)

An engineer paged at 03:00 files a request naming a pod or workload, the kind of access, a duration and a reason. Their team lead, who holds rights only in that team's namespace, reviews and approves it. The engineer then uses ordinary `kubectl exec`, `attach` or `port-forward`. Access disappears by itself when the time is up.

**Why this priority**: This is the product. Without it, nobody can remove standing access.

**Independent Test**: In a JIT namespace, file a request as an engineer holding only `view` and `workload-access-requester`, approve it as a second user holding `admin` in that namespace only, open a session, and confirm access is refused before approval and after expiry.

**Acceptance Scenarios**:

1. **Given** an engineer without standing access and no approved request, **When** they try to exec into a pod in a JIT namespace, **Then** they are refused.
2. **Given** a pending request, **When** a different person with approval rights in that namespace approves it, **Then** the requester can immediately open sessions on the covered pods with the approved verbs, using unmodified kubectl commands.
3. **Given** a pending request, **When** its requester tries to approve it, **Then** the approval is rejected, even if the requester holds `admin` or `cluster-admin`, or has no UID.
4. **Given** a pending request, **When** a service account or other non-human identity tries to approve it, **Then** the approval is rejected.
5. **Given** a request that was edited after the approver displayed it, **When** the approver submits the approval, **Then** it is rejected as stale and the approver is asked to review the current content.
6. **Given** a request approved for a Deployment, **When** the Deployment replaces a pod, **Then** the new pod is covered and pods of other workloads are not.
7. **Given** an approved request in one namespace, **When** the requester targets a pod in another namespace, **Then** the request gives them no access.
8. **Given** a namespace without JIT mode, **When** anyone uses exec, attach or port-forward, **Then** behaviour is identical to today.

---

### User Story 2 - Record and attribute every session (Priority: P1)

A compliance officer needs each production session captured and tied to the requester and a named approver. A reviewer with recording access replays what happened. People who can merely view the namespace see that a session took place, but not its contents, because sessions routinely display secrets.

**Why this priority**: Regulated adopters cannot use unrecorded access, and recordings that leak secrets or can be erased by the people recorded are worse than none.

**Independent Test**: Open sessions of each type under a request, replay them as a permitted reviewer, confirm a `view`-only user is refused, and confirm neither requester nor team lead can alter or delete the evidence.

**Acceptance Scenarios**:

1. **Given** an active request, **When** an exec or attach session runs, **Then** its input, output and error streams are recorded with timings and linked to the request, requester and approver.
2. **Given** an active request, **When** a port-forward session runs, **Then** connection open and close times, port and byte counts are recorded, and no payload is recorded.
3. **Given** a session whose recording cannot be started, **When** the engineer connects, **Then** the session is refused before any data is exchanged, with an error naming the cause.
4. **Given** an open session whose recording can no longer be saved, **When** the failure persists beyond the allowed buffer, **Then** the session is closed and the recording is marked incomplete.
5. **Given** a user holding only `view`, **When** they read the request, **Then** they see session metadata; **When** they try to read recording contents by any route, **Then** they are refused.
6. **Given** a user granted recording access in the namespace, **When** they replay a session, **Then** it plays with its original timing.
7. **Given** a request with recorded sessions, **When** the requester or a namespace admin tries to delete or modify the request history or recordings before retention ends, **Then** they are refused.

---

### User Story 3 - End access promptly (Priority: P1)

A team lead revokes a request when the incident closes, or the engineer marks it done. New sessions stop being admitted and open ones are closed. The same happens on expiry.

**Why this priority**: "Temporary" access that is not reliably removed is the problem being solved: 212 of 1,140 temporary bindings were never removed.

**Independent Test**: Open sessions through different API server replicas, with and without a grant token, revoke the request, and measure when every session is closed.

**Acceptance Scenarios**:

1. **Given** open sessions under an active request, **When** a user with the revoke permission revokes it, **Then** all of its sessions close within 30 seconds, whichever API server carries them.
2. **Given** an active request, **When** its requester runs `kubectl access done`, **Then** it is revoked in the same way.
3. **Given** a request reaching its expiry time, **When** the time passes, **Then** no new session is admitted and open sessions close within 30 seconds, even if the controller is not running.
4. **Given** a grant token issued earlier, **When** its request is revoked, expired or deleted, **Then** the token can open no session, even though the token's own expiry has not been reached.
5. **Given** a revoked, denied or expired request, **When** anyone tries to approve, extend or reactivate it, **Then** they are refused and told to file a new request.

---

### User Story 4 - Adjust a request mid-incident (Priority: P2)

The incident turns out to involve worker pods too. The engineer amends the same request to add them and extend it by an hour. Current access and open sessions carry on; the additions take effect when an approver accepts the change, which is presented as a short diff rather than a whole new request.

**Why this priority**: Incidents change shape, but a requester who can widen their own grant has bypassed approval.

**Independent Test**: With a session open, reduce scope and see it apply at once; then propose more scope and see that it grants nothing until another person approves, while the session stays up.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester removes a target or verb, lowers the session limit or shortens the duration, **Then** the reduction applies immediately without approval.
2. **Given** an active request, **When** the requester adds a target or verb, extends the duration, or raises or removes the session limit, **Then** the original grant keeps working and the additions grant nothing until approved by another person under the same rules as a new request.
3. **Given** a pending amendment, **When** the approver opens it, **Then** they see a field-by-field difference against what is currently approved, and can approve or deny it without affecting the existing grant.
4. **Given** an open session, **When** an amendment is filed, approved or denied, **Then** the session is not interrupted unless the request itself ends.
5. **Given** someone else's request, **When** another holder of the requester role, or an approver, tries to change its content, **Then** they are refused.
6. **Given** a pending extension, **When** the original grant expires first, **Then** access ends and the amendment lapses.

---

### User Story 5 - Limit the number of sessions (Priority: P2)

A compliance officer requires single-session requests in a cardholder-data namespace: one approval, one recorded session.

**Why this priority**: A stated purchase requirement for regulated adopters, but it builds on Stories 1 and 2.

**Independent Test**: Set a namespace limit of one, get a request approved, then fire many simultaneous connection attempts through several API servers and confirm exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** an approved request limited to N sessions, **When** more than N connections are attempted simultaneously through any mix of API servers, **Then** no more than N are admitted.
2. **Given** a policy limiting requests to one session, **When** a request omits the limit or asks for more, **Then** it is rejected with a message stating the allowed value.
3. **Given** several sessions starting at once, **When** they are recorded, **Then** each has its own recording and none overwrites or mixes with another.
4. **Given** a used single-session request, **When** the requester reconnects, **Then** they are refused and told the limit is exhausted.
5. **Given** a tool that only asks whether access would be allowed, **When** it performs the check, **Then** no session is consumed.

---

### User Story 6 - Use access through a terminal service (Priority: P2)

An engineer requests access in a web console. Once approved, they obtain a grant token and the console opens a terminal for them. The console holds a credential useful only for that request, not a copy of the engineer's identity.

**Why this priority**: Some adopters do not use kubectl in production at all, but the core flow is usable without it.

**Independent Test**: Mint a token, open a permitted session with it, then try the token on everything else the engineer can do and on a revoked request.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a grant token, **Then** they receive one; anyone else, including a holder of a grant token, is refused.
2. **Given** a grant token, **When** a terminal service opens a session within the request's current scope, **Then** it is allowed, recorded, counted and attributed exactly like a kubectl session, and marked as opened by token.
3. **Given** a grant token, **When** it is used for anything else, including reading resources, filing or approving requests, minting tokens, or sessions the engineer could open through other permissions, **Then** it is refused.
4. **Given** a token minted before an approved extension or scope change, **When** it is used afterwards, **Then** it follows the request's current approved state without being reissued.
5. **Given** an API server that has just restarted and has no current view of requests, **When** a token is presented, **Then** the server confirms the request's current state before admitting it, or refuses with a retryable error; it never relies on the token's contents alone.

---

### User Story 7 - Debug a node (Priority: P3)

A researcher's job is stuck on node `gpu-a17`. They request node access, it is approved, and they get a shell on the node. A shell on a node reaches every workload on it, so the team lead can approve only nodes the cluster operator has delegated to that team's namespace. Other nodes need the cluster operator.

**Why this priority**: Valuable, but carries the highest privilege and depends on all previous stories.

**Independent Test**: Request a delegated and a non-delegated node, approve as a team lead and as an operator, and try to reach the resulting debug environment as other namespace users.

**Acceptance Scenarios**:

1. **Given** a node delegated to the namespace and running at least one of its pods, **When** the team lead approves the request, **Then** a debug environment is prepared and the requester can exec into it.
2. **Given** a node not delegated to the namespace, **When** the team lead tries to approve, **Then** they are refused and told a cluster operator's approval is needed, even if the namespace has pods on the node.
3. **Given** a team lead who places a pod on another node, **When** they try to approve access to it, **Then** the pod's presence alone gives them no authority.
4. **Given** a node debug environment, **When** anyone other than its requester tries to open a session in it, or a namespace user tries to modify it, **Then** they are refused regardless of their other namespace permissions.
5. **Given** a node request, **When** port-forward is included, **Then** the request is rejected.
6. **Given** a node request that ends, **When** 30 seconds pass, **Then** its sessions are closed, and the debug environment is removed with removal retried until it succeeds.

---

### User Story 8 - Follow requests and avoid stalled approvals (Priority: P3)

Approvers and teammates follow requests as they are filed, approved, changed and ended. If a sev1 request goes unanswered, more people are alerted, but nobody receives access without a human decision.

**Why this priority**: Shortens time to approval; the workflow functions without it.

**Independent Test**: File a sev1 request, leave it unanswered, and confirm that escalation is delivered and access is still refused.

**Acceptance Scenarios**:

1. **Given** a watcher, **When** a request is filed, approved, denied, amended or revoked, or expires, **Then** they see a corresponding event.
2. **Given** a sev1 request or amendment undecided for 10 minutes, **When** the threshold passes, **Then** an escalation is sent once to the namespace event stream and the operator's notification hook, and the request stays pending.
3. **Given** a notification endpoint that is down, **When** events occur, **Then** requests, approvals, revocations and sessions are unaffected.

### Edge Cases

- **Identity without UID**: many authentication methods supply none. People are compared by username as well as UID; two missing UIDs never count as proof of being different, or the same, person.
- **Service account as a second identity**: a team lead can create service accounts, so neither the requester nor the approver may be one; otherwise one person could play both roles.
- **Request deleted and recreated under the same name**: old tokens, approvals and recordings do not carry over.
- **Same-name pod recreated**: a Pod target covers a pod of that name in that namespace, including a replacement (for example, a StatefulSet pod).
- **Pod claiming to belong to a workload**: ownership is confirmed against the live owning objects, not just by name.
- **Debug pod named as an ordinary Pod target**: rejected; it would otherwise bypass the node approval rules.
- **Pre-existing pod with the debug pod's expected name**: never adopted; the node target is reported as failed.
- **Debug environment cannot be created** (node missing, quota, not ready): the request shows an actionable reason; no broader access is offered instead.
- **Connection fails before reaching the container**: the reserved session is released and remains visible in history as failed. Once any data could have flowed, it counts.
- **JIT label removed**: the request grants nothing further and open sessions close as for revocation.
- **Policy tightened after approval**: existing grants run on unchanged; new requests, pending approvals and amendments must satisfy the current policy.
- **Shortening below elapsed time**: the request ends immediately.
- **API server loses contact with storage**: no new sessions are admitted. Open sessions close once the server has been unable to confirm the request or save the recording for 30 seconds.
- **User still has standing access through RBAC**: the session proceeds as today, since RBAC is unchanged, but in a JIT namespace it is flagged (FR-042).
- **Very large output**: recording limits apply; reaching one closes the session with an explanation rather than continuing unrecorded.
- **Misleading text in a reason or recording**: control characters are neutralised so they cannot disguise a request or act on the reader's terminal.
- **Feature disabled while requests are active**: requests grant nothing. Operators need a documented procedure to revoke first, so that debug pods are removed.

## Requirements *(mandatory)*

### Functional Requirements

#### Filing

- **FR-001**: Users with create permission in a JIT namespace MUST be able to file a request. The system MUST record the requester's username, UID and groups from the authenticated identity; client-supplied requester, approval or status values MUST NOT take effect. (PRD FR-1)
- **FR-002**: Requests MUST be rejected when filed by service accounts, by grant tokens, or in namespaces not in JIT mode.
- **FR-003**: A request MUST name one or more targets: a Pod; a Deployment, StatefulSet, DaemonSet or Job, covering current and future pods; or a Node. Workload and pod targets always refer to the request's own namespace. (PRD FR-2)
- **FR-004**: A request MUST name one or more of `exec`, `attach`, `portforward`. Duration MUST default to 1 hour and be positive and at most 8 hours, or the namespace maximum if lower; where that maximum is below 1 hour it is also the default. (PRD FR-3)
- **FR-005**: A request MUST carry a non-empty reason and MAY carry an incident reference, a severity (`sev1`–`sev4`) and a session limit of at least 1. These MUST be shown to approvers. Severity MUST NOT influence authorization. (PRD FR-4, FR-5)

#### Approval

- **FR-006**: Approval and denial MUST require the `approve` permission on `workloadaccessrequests/approval` in the request's namespace, plus the node rules in FR-027. (PRD FR-6)
- **FR-007**: The approver MUST be a different human user from the requester. A match on username, or on non-empty UID, MUST be treated as the same person. Service accounts, system identities and grant tokens MUST NOT approve. No role is exempt. (PRD FR-7)
- **FR-008**: An approval MUST apply only to the exact content the approver reviewed; if the content has changed, it MUST be rejected.
- **FR-009**: The system MUST record approver username, UID and time for every approval, including amendments. A request is active from its original approval time until that time plus the approved duration. (PRD FR-8)
- **FR-010**: The system MUST NOT approve any request or amendment automatically, for any severity or waiting time.
- **FR-011**: Denied, revoked, expired and lapsed requests MUST be final. A request pending for 24 hours MUST lapse.

#### Amendments

- **FR-012**: Only the requester MUST be able to change a request's content, and only while it is pending or active. The requester's identity MUST be immutable. (PRD FR-9)
- **FR-013**: Changes that only reduce access MUST take effect immediately. (PRD FR-10)
- **FR-014**: Changes that increase access (adding or replacing targets or verbs, extending duration, raising or removing the session limit) MUST be held as a pending amendment, granting nothing until approved under FR-006 to FR-009. A change containing both reductions and increases MUST be held as a whole.
- **FR-015**: A pending or denied amendment MUST NOT alter the existing grant or interrupt sessions. Total active time, including extensions, MUST NOT exceed 8 hours from the original approval.
- **FR-016**: Every change MUST produce a `RequestUpdated` event with a field-level difference. The difference, author, time and any decision MUST be kept with the request for its lifetime, independently of event retention, and shown in `kubectl access describe`. (PRD FR-10)

#### Using and ending access

- **FR-017**: While a request is active, its requester MUST be able to open sessions on covered pods with approved verbs using existing kubectl commands and every connection protocol those commands support today. (PRD FR-12)
- **FR-018**: The feature MUST NOT grant anything other than exec, attach and port-forward on covered pods. RBAC and other authorizers MUST behave as today. (PRD §7.1, §10.2)
- **FR-019**: Each session MUST be durably reserved with a unique identity before any data is exchanged. The session limit MUST hold exactly under concurrent attempts across all API servers. Permission checks alone MUST NOT consume a session. (PRD FR-13)
- **FR-020**: Users with the revoke permission in the namespace, and the requester for their own request, MUST be able to revoke a request. (PRD FR-11, FR-14)
- **FR-021**: After revocation or expiry, new sessions MUST be refused as soon as the serving API server can observe the change, and in every case within 30 seconds; all open sessions MUST be closed within 30 seconds on every API server. Expiry MUST be enforced even when the controller is unavailable. (PRD FR-14)
- **FR-022**: If the state of a request cannot be confirmed, new sessions MUST be refused with a retryable error; open sessions MUST be closed after 30 seconds without confirmation.

#### Grant tokens

- **FR-023**: Only the requester, authenticated with their own credentials, MUST be able to obtain a grant token, and only while the request is active. (PRD §9)
- **FR-024**: A grant token MUST be usable solely to open sessions under the one request instance it was issued for. It MUST NOT convey the requester's other permissions through any authorizer, nor be accepted as a general cluster credential.
- **FR-025**: Every use of a token MUST be checked against the request's current approved targets, verbs, session limit and state. Scope carried in the token MUST NOT by itself authorize anything. A token MUST remain usable across approved extensions without being reissued, and MUST expire no later than 8 hours after the original approval.
- **FR-026**: Token values MUST NOT appear in events, notifications, recordings' metadata or component logs, and MUST NOT be retrievable after issue. Guidance MUST tell operators how to keep them out of audit logs.

#### Node access

- **FR-027**: A namespace approver MUST be able to approve a node target only if the cluster operator has explicitly delegated that node to that namespace and the node is running at least one pod from the namespace at approval time. All other node targets MUST require cluster-wide approval permission. Nodes are not delegated by default, and namespace users MUST NOT be able to create or alter delegations. (PRD FR-16)
- **FR-028**: Where a request or amendment mixes node targets with other targets, the strictest approval rule MUST apply to the whole. Node targets MUST NOT be combined with `portforward`. (PRD FR-15)
- **FR-029**: On approval of a node target the system MUST create a debug environment equivalent to `kubectl debug node/<name> --profile=sysadmin`, on that node only, carrying no cluster credentials of its own. (PRD FR-17)
- **FR-030**: Debug environments MUST be reachable only through the request that created them, by its requester. No other permission MUST allow sessions in them, and namespace users MUST NOT be able to modify them, add containers to them, or obtain one by imitating its name or labels. Port-forward to them MUST always be refused.
- **FR-031**: Debug environments MUST work in namespaces enforcing the `restricted` Pod Security level. The exemption that permits this MUST be limited to the system identity that creates them, exist only while the feature is enabled, and not relax the level for any other user.
- **FR-032**: Debug environments MUST be removed when the request ends or the node target is removed, with removal retried until it succeeds and failures made visible.

#### Recording

- **FR-033**: Every session under a request MUST be recorded: input, output and error streams with timings for exec and attach; open and close times, port and byte counts for port-forward. Each recording MUST belong unambiguously to one session. (PRD FR-18)
- **FR-034**: A session MUST NOT start unless recording is ready, and MUST NOT continue for more than 30 seconds when recorded data cannot be saved. Interrupted recordings MUST be marked incomplete.
- **FR-035**: Reading recording contents MUST require a dedicated permission, included in `admin` and in a new per-namespace `workload-access-recording-reader` role, and MUST NOT be included in `view` or `edit`. The same rule MUST apply to every route to the data. (PRD FR-20)
- **FR-036**: Recordings of sessions on nodes not delegated to the namespace MUST be readable only with cluster-wide recording permission, since they can expose other teams' data.
- **FR-037**: Users with `view` MUST be able to read requests, change history and session metadata (user, verb, target, start and end), without contents.
- **FR-038**: Recordings, session history, approval data and status MUST be writable only by the system. Requests with sessions, and their recordings, MUST NOT be deletable by requesters or namespace admins before retention ends. (PRD §8.1, §10.1)
- **FR-039**: Requests and recordings MUST be kept for 30 days after the request ends, configurable by the cluster operator, then removed together. (PRD FR-21)
- **FR-040**: The operator MUST be able to bound recording storage per session and per namespace. Reaching a bound MUST prevent or close sessions with a clear message, and MUST NOT cause unrecorded sessions or early deletion. Recordings MUST be eligible for the cluster's encryption-at-rest facility.
- **FR-041**: `kubectl access replay` MUST replay a chosen session with original timing and MUST clearly mark incomplete recordings. (PRD FR-19)

#### Policy, visibility and rollout

- **FR-042**: In JIT namespaces, sessions authorized by anything other than a request MUST be identifiable in the audit log and metrics. The migration guide MUST show how to find and remove standing access, and MUST state that built-in `edit` and `admin` include it. A `workload-access-approver` role MUST be provided so that leads can approve without holding `admin`. (PRD G1)
- **FR-043**: A namespace admin MUST be able to set at most one policy per namespace covering the maximum sessions per request, maximum duration, allowed verbs, and whether node targets are allowed (default yes). It MUST be enforced on filing, amendment and approval, and MUST only restrict, never extend, what this specification allows. (PRD §10.3)
- **FR-044**: The `workload-access-requester` role MUST allow filing, reading and amending requests, completing one's own request and obtaining grant tokens, subject to the ownership rules above. (PRD §10.1)
- **FR-045**: `kubectl access` MUST offer request, list, describe, approve, deny, revoke, done, replay and watch. Filing MUST tell the engineer that sessions, including typed input, are recorded. Refusals MUST state the specific cause and next step.
- **FR-046**: Text supplied by users or captured in sessions MUST be displayed so that it cannot forge command output or operate the reader's terminal beyond the replay display.
- **FR-047**: Filing, approval, denial, amendment, revocation, expiry and escalation MUST each emit an event. An optional operator-configured, encrypted notification hook MUST receive the same information and MUST NOT receive recording contents or tokens. Delivery failure MUST NOT affect access decisions. (PRD §11)
- **FR-048**: A sev1 request or amendment undecided for 10 minutes MUST trigger one escalation notification to namespace watchers and the operator hook. (PRD §11)
- **FR-049**: Approvals, changes, revocations and session start and end MUST be auditable, with each session's audit entry identifying the request, its approver or approvers, and whether a grant token was used. (PRD §13)
- **FR-050**: Metrics MUST cover requests by result, approval latency, active sessions, recorded bytes, and refused or closed sessions by cause, without user, request or reason values as labels. (PRD §13)
- **FR-051**: The feature MUST be off by default. While off, behaviour, built-in roles and Pod Security defaults MUST be unchanged. Enabling the authorizer in a configuration that cannot work (feature off, or ordered after RBAC) MUST fail with an actionable error. (PRD §12)
- **FR-052**: Only cluster operators MUST be able to put a namespace into or out of JIT mode. Removing JIT mode MUST end access under existing requests as for revocation.

### Key Entities

- **Workload Access Request**: Request and, once approved, grant. Holds the requester, currently approved scope, any pending amendment, reason, incident reference, severity, state, approvals, change history and session list. States: Pending, Active, Denied, Revoked, Expired, Lapsed.
- **Amendment**: A proposed increase to an active request, with its difference, time and decision. At most one is pending per request; a later one replaces it and needs fresh review.
- **Session**: One exec, attach or port-forward stream under a request. Has a unique identity, user, verb, target, start and end, outcome and whether a token was used.
- **Recording**: Captured content or connection metadata of one session, with a completeness marker. Lives and is removed with its request.
- **Grant Token**: Credential tied to one request instance, usable only to open sessions within that request's current scope.
- **Workload Access Policy**: Optional per-namespace restrictions on requests.
- **Node Delegation**: Cluster operator's statement that a namespace's approvers may approve access to a given node.
- **Node Debug Environment**: Temporary privileged environment on one node, belonging to one request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an approver available, an engineer can file, get approved and open a first session on a workload in under 2 minutes.
- **SC-002**: Across test and preview use, 100% of accesses granted, including every increase in scope, have a recorded human approver other than the requester.
- **SC-003**: 100% of sessions admitted under a request have a recording attributable to request, requester and approver; none proceeds unrecorded.
- **SC-004**: 100% of open sessions close within 30 seconds of revocation or expiry, including token-opened sessions and those on any server replica.
- **SC-005**: With a limit of one, 100 simultaneous connection attempts across at least two servers result in exactly one session.
- **SC-006**: Filing, approving or denying an amendment interrupts zero open sessions.
- **SC-007**: Session safeguards add no more than 1 second to the time to first prompt for 99% of sessions under normal operation.
- **SC-008**: A team lead can complete every workload approval in their namespace without platform team involvement, and in isolation testing cannot reach any other team's workload, node or recording without operator authorization.
- **SC-009**: A user holding only namespace view permission can obtain zero bytes of recorded session content.
- **SC-010**: Design partners reduce P1 incidents with more than 15 minutes between page and first shell from 31% to under 5% in opted-in namespaces.
- **SC-011**: Opted-in namespaces need zero hand-made temporary access bindings, and no temporary access outlives its approved period.
- **SC-012**: With the feature off, or in namespaces not opted in, existing conformance and regression tests show no behavioural change.

## Assumptions

### Deviations from the PRD

These decisions change something the PRD states. No one was available to confirm them, so the PRD owners should review them before planning is final.

| PRD | Decision here | Reason |
|-----|---------------|--------|
| FR-9, FR-10, story 3: requester's updates to an active request all take effect immediately | Reductions are immediate; increases need another person's approval while existing access continues (FR-012 to FR-015) | Otherwise approval of one pod for 5 minutes becomes self-granted access to everything for 8 hours, defeating G2 |
| §11: sev1 auto-approved after 10 minutes by the system | Escalate notifications only (FR-010, FR-048) | The requester chooses the severity, so this is self-approval with a delay; G2 requires a named human |
| FR-16: a namespace pod on the node lets the team lead approve node access | Also requires operator delegation of the node (FR-027) | A privileged node shell reaches all tenants on it, and a lead may be able to place a pod on a chosen node. Contradicts the tenant boundary in §3 |
| FR-20, §10.1: `view` can read recordings | Separate permission; `view` keeps metadata (FR-035 to FR-037) | Recordings contain secrets shown or typed in sessions; `view` deliberately excludes Secrets. Story 6's incident commander is given the reader role |
| §9: token `scope` claim authorizes sessions | Current request state always decides (FR-025) | A self-sufficient token survives revocation, narrowing and expiry for up to 8 hours, contradicting FR-14 |
| §9: token authenticates as the requester | Restricted to sessions under its request (FR-024) | Otherwise the terminal service holds all of the engineer's permissions |
| §7.1, §7.2: session limit read from cached count, session recorded after connecting, index from list length | Unique session reserved before data flows (FR-019, FR-034) | Concurrent sessions could exceed the limit and overwrite each other's recordings. Costs a small delay, bounded by SC-007 |
| FR-7: approver compared by UID only | Username or UID, humans only (FR-007) | Many identities have no UID, and leads can create service accounts to act as a second person |
| FR-1: any user can file | Service accounts cannot (FR-002) | Same second-identity bypass, reversed. Bots act through grant tokens instead |
| §10.1: `admin` gets everything on requests | Excludes writing status, changing others' requests and deleting retained evidence (FR-012, FR-038) | Prevents forged approvals and erased recordings |
| §10.3: `requireMaxSessions` only forces a value to be set | The policy sets the highest permitted value (FR-043) | Merely requiring a value would allow 1,000 and not meet Helios's need |
| §8.3: controller always exempt in shipped Pod Security defaults | Only while the feature is enabled (FR-031) | An off-by-default feature must not change defaults |

### Scope decisions

- `kubectl access` ships in kubectl, enabled for Alpha with `KUBECTL_ACCESS=1` (PRD open question 1).
- Request templates, external recording storage, replay speed control and replay search are out of scope for Alpha (questions 2–4). Recordings are stored in the cluster in chunks of at most 256 KiB as proposed; per-session and per-namespace limits compensate for limited capacity, with default values set in planning.
- PRD non-goals stand: no RBAC replacement, no new node component, no built-in chat or paging integrations, no command filtering.
- The 24-hour lapse of pending requests, the 30-second storage-loss tolerance and the 1-second prompt overhead are defaults chosen here.
- Milestones and the Beta target follow PRD §12 and are not requirements.

### Dependencies and accepted limits

- Removing standing access is the cluster operator's onboarding task. This feature detects remaining standing access but does not block it, because RBAC must behave as today. In particular, leads holding built-in `admin` retain standing exec and can bind roles containing it. G1 is met only when onboarding addresses this.
- One person holding two separate human accounts, or permission to impersonate another user, can defeat four-eyes. Preventing this belongs to the identity provider and impersonation permissions; audit logs still show impersonation.
- An approved engineer has full control of a node during a node session and could leave changes that outlast it. Approvers accept this risk; recording provides after-the-fact evidence only.
- Deleting a namespace, an operator-level action, deletes its requests and recordings. Organizations needing longer or independent retention must export them.
- Audit completeness depends on the operator's audit policy recording at least the `Metadata` level for these operations.
- The existing service account token validation checks the token's intended audience and yields a service account identity. PRD §9's claim that it can be reused unchanged needs verification in planning.
- Server clocks are synchronized to within a few seconds.
- The project constitution is an unfilled template and imposes no constraints; repository rules in `AGENTS.md` apply to implementation.
