# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`): a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: Alpha in v1.39, off by default."

> Some PRD mechanisms conflict with the PRD's own goals (G1, G2, G4) or its tenant boundary (§3). Where they do, this spec keeps the goal and changes the mechanism. Every such change is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) and needs product-owner review.

## User Scenarios & Testing *(mandatory)*

**Actors**: cluster operator (fully trusted), team lead (approver, trusted only within their own namespaces), engineer (requester), stakeholder (read-only `view`), recording reviewer (may read session content), terminal service (opens sessions for an engineer).

**Terms**: a *JIT namespace* is one the cluster operator has opted in. A *session* is one exec, attach or port-forward stream. A request's *approved scope* is the targets, verbs, duration and session limit a human approver agreed to.

### User Story 1 - Get approved access to a workload during an incident (Priority: P1)

An engineer paged at 03:00 has no standing shell access to production. They file a request naming the workload, the kind of access, a duration and a reason. Their team lead reviews and approves it. The engineer then uses the ordinary commands they already know. The platform team is not involved.

**Why this priority**: This is the product. Without it, standing access cannot be removed.

**Independent Test**: In a JIT namespace, file a request as an engineer, approve it as a team lead, and open a session. Repeat without approval and with self-approval and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an engineer without an approved request in a JIT namespace, **When** they try to open a session, **Then** it is refused with a message saying how to request access.
2. **Given** a pending request for one pod with `exec` for 30 minutes, **When** a different person who may approve in that namespace approves it, **Then** the engineer can exec into that pod with the ordinary command until 30 minutes after approval.
3. **Given** an active request for `exec` on one pod, **When** the engineer tries another pod or another verb, **Then** it is refused.
4. **Given** a requester who also holds approval rights, **When** they approve their own request, directly or through a service account, **Then** it is refused.
5. **Given** an approver is looking at a pending request, **When** the requester changes it before the approval is submitted, **Then** the approval is refused and the approver is asked to review the current version.
6. **Given** an approved request for a Deployment, **When** the Deployment replaces its pods, **Then** the replacement pods are covered and unrelated pods are not.
7. **Given** a team lead with approval rights in namespace A only, **When** they try to approve a request in namespace B, **Then** it is refused.
8. **Given** a team lead whose built-in namespace role includes exec, **When** they open a session in a JIT namespace without a request, **Then** it is refused.

---

### User Story 2 - End access on time or on demand (Priority: P1)

Access ends when the approved time runs out, when an approver revokes it, or when the engineer says they are done. Sessions already open are closed too.

**Why this priority**: Access that does not reliably end is standing access with extra paperwork.

**Independent Test**: Open sessions under a request, then let it expire, revoke it, or complete it. Confirm that new sessions are refused and open sessions close within 30 seconds.

**Acceptance Scenarios**:

1. **Given** an open session, **When** an approver revokes the request, **Then** new sessions are refused and the open one closes within 30 seconds.
2. **Given** an active request, **When** its approved duration passes, **Then** access ends the same way, even if background processing is unavailable.
3. **Given** an active request, **When** the requester marks it done, **Then** it is revoked.
4. **Given** a request that is denied, revoked or expired, **When** anyone tries to approve or extend it, **Then** it is refused; a new request is needed.
5. **Given** an unexpired terminal-service credential, **When** its request has been revoked, has expired or has been deleted, **Then** the credential opens nothing.

---

### User Story 3 - Every session is recorded and attributable (Priority: P1)

A compliance officer can show, for any production session, who opened it, under which request, who approved it, and what happened in it.

**Why this priority**: Regulated customers cannot adopt the feature without it, and an unrecorded session cannot be reconstructed later.

**Independent Test**: Open several simultaneous sessions under one request. Confirm each has its own complete recording with requester and approver, and that a session does not start when recording is unavailable.

**Acceptance Scenarios**:

1. **Given** an active request, **When** an exec or attach session runs, **Then** input, output and error streams are recorded with timing.
2. **Given** an active request, **When** a port-forward session runs, **Then** open and close times, port and byte counts are recorded, but not the traffic.
3. **Given** the session record cannot be created, **When** a session is attempted, **Then** it is refused with a specific, retryable error.
4. **Given** two sessions start at the same moment under one request, **When** both finish, **Then** each has a separate, complete recording.
5. **Given** a team lead or requester, **When** they try to alter or delete a recording, a session entry or an approval record, **Then** it is refused.

---

### User Story 4 - Adjust a request as the incident changes (Priority: P2)

An engineer finds that the worker pods are involved too. They add the workers and another hour to the existing request. Existing access and open sessions carry on. The approver sees exactly what changed and approves only the addition. The engineer does not refile.

**Why this priority**: Incidents change shape. Refiling costs minutes, but unapproved widening would defeat approval altogether.

**Independent Test**: Widen an active request. Confirm the old scope keeps working, the addition does not work until approved, and it works immediately afterwards.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester adds a target or verb, extends the duration, or raises or removes the session limit, **Then** the change is held as a pending amendment, the approved scope stays usable, and open sessions continue.
2. **Given** a pending amendment, **When** someone other than the requester approves it, **Then** it takes effect immediately without a new request or a new credential.
3. **Given** a pending amendment, **When** it is denied, **Then** the previously approved scope is unchanged.
4. **Given** an active request, **When** the requester only narrows it, **Then** it takes effect immediately without approval, and open sessions are not interrupted unless the shortened duration has passed.
5. **Given** a request approved six hours ago, **When** the requester asks for a total duration over 8 hours from the original approval, **Then** it is refused.

---

### User Story 5 - One approval, one session (Priority: P2)

A compliance officer has the namespace admin set a policy limiting requests in cardholder-data namespaces to a single session.

**Why this priority**: This is Helios Bank's primary ask and a condition of their adoption.

**Independent Test**: Set the policy to one session. File requests with no limit and with a higher limit, then race many simultaneous sessions against an approved single-session request.

**Acceptance Scenarios**:

1. **Given** a policy with a maximum of one session, **When** a request or amendment has no limit or a higher one, **Then** it is refused with the policy named as the reason.
2. **Given** an approved single-session request, **When** many sessions are attempted simultaneously through different control-plane instances, **Then** exactly one opens.
3. **Given** a session under a single-session request has ended, **When** another is attempted, **Then** it is refused.

---

### User Story 6 - Use access through a terminal service (Priority: P2)

An engineer clicks "Request access" in a web console. After approval, the console opens a terminal with a credential the engineer obtained for that request.

**Why this priority**: Some customers do not use the command line in production at all.

**Independent Test**: Obtain a credential for an active request, open a session with it, then confirm it cannot do anything else as the engineer.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a credential, **Then** they receive one; anyone else is refused.
2. **Given** a valid credential, **When** the terminal service opens a session in the approved scope, **Then** it succeeds, is recorded, and is attributed to the engineer and the request.
3. **Given** a valid credential, **When** it is used to read other resources, file or approve requests, obtain another credential, or open a session under a different request, **Then** it is refused, whatever the engineer's own permissions.
4. **Given** an approved extension, **When** the terminal service continues, **Then** the same credential works until the new end time.
5. **Given** a request that has been narrowed, **When** the credential is used for a removed target or verb, **Then** it is refused.

---

### User Story 7 - Follow and review an incident (Priority: P2)

Stakeholders with `view` follow requests, approvals and session activity. An incident commander who has been given recording access replays the sessions for the post-incident review.

**Why this priority**: Review is what gives recordings their value, but session content can contain secrets that `view` is designed to withhold.

**Independent Test**: As a `view` holder, read request history but fail to read a recording. Grant recording access and replay with original timing.

**Acceptance Scenarios**:

1. **Given** a user with only `view`, **When** they look at a request, **Then** they see its targets, reason, state, changes, approver and session list, but not session content.
2. **Given** a user with recording access in the namespace, **When** they replay a session, **Then** it plays with its original timing and the read is audited.
3. **Given** a recording containing hostile terminal control sequences, **When** it is replayed, **Then** the reviewer's clipboard, terminal settings and input are unaffected.

---

### User Story 8 - Escalate an unanswered sev1 (Priority: P2)

A sev1 request has had no answer for 10 minutes. The system alerts a wider audience, including the cluster operators, any of whom can decide it.

**Why this priority**: A sleeping approver should not block an incident, and self-declared severity should not be a way around approval.

**Independent Test**: File a sev1 request, leave it for 10 minutes, and confirm that an escalation is sent and no access is granted.

**Acceptance Scenarios**:

1. **Given** a sev1 request undecided for 10 minutes, **When** the threshold passes, **Then** an escalation is published to the request's history and the notification hook, and the request stays pending.
2. **Given** an escalated request, **When** a cluster operator other than the requester approves it, **Then** access starts normally.

---

### User Story 9 - Debug a node (Priority: P3)

A researcher's job is stuck on a GPU node. They request node access. If the cluster operator has delegated that node to the team, the team lead approves; otherwise a cluster operator does. The researcher gets a shell in the familiar node-debugging environment.

**Why this priority**: Half of Umbra's incidents need this, but node access exposes everything on the node, so it depends on every control above.

**Independent Test**: Request access to a delegated and a non-delegated node, and check who can approve each. Confirm nobody but the requester can enter the debugging environment, and that it is removed when the request ends.

**Acceptance Scenarios**:

1. **Given** a node delegated to the team's namespace by the cluster operator, **When** the team lead approves, **Then** the debugging environment is created and the requester can enter it.
2. **Given** a node not delegated to that namespace, **When** the team lead tries to approve, **Then** it is refused with a message that a cluster operator must approve, even if the team has pods on the node.
3. **Given** a running debugging environment, **When** another member of the team, including the team lead, tries to enter or modify it, or names it as a pod target in another request, **Then** it is refused.
4. **Given** the request ends for any reason, **When** cleanup runs, **Then** the environment is removed.
5. **Given** a node target, **When** `portforward` is requested for it, **Then** the request is refused.

---

### User Story 10 - Roll out safely (Priority: P3)

A cluster operator enables the feature, onboards namespaces one at a time, and can back out.

**Why this priority**: It matters for adoption, but the default-off state means it adds no value on its own.

**Independent Test**: Compare behaviour with the feature off, with it on in a non-JIT namespace, and in a JIT namespace before and after backing out.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** the cluster is upgraded, **Then** access decisions and security defaults are unchanged.
2. **Given** the feature is on, **When** a session is opened in a namespace that has not opted in, **Then** it behaves as today.
3. **Given** a namespace is removed from JIT mode or the feature is turned off, **When** requests were active, **Then** they no longer grant access.
4. **Given** a team lead without cluster-level rights, **When** they try to change the namespace's JIT mode, **Then** it is refused.

### Edge Cases

- **Identities without a unique ID**: some authentication methods supply only a username. Two people with blank IDs are not treated as the same person, and a blank ID never lets a requester self-approve (FR-009).
- **Recording storage fails mid-session**: output is held briefly. If storage does not recover within the grace period, the session is closed with an explanation (FR-032).
- **Recording limit reached**: the user is warned near the limit and the session closes at the limit. It never continues unrecorded (FR-033).
- **Session never connects**: a session that fails before reaching the container does not use up the session limit (FR-023).
- **Request state unavailable or stale, e.g. after a control-plane restart**: sessions are refused with a retryable error, not allowed on old information (FR-020).
- **Request deleted while active**: access ends as with revocation. Requests with sessions cannot be deleted by namespace users before retention ends (FR-038).
- **Same name reused**: a new request with an old request's name inherits no approval, credential, session or recording from it (FR-021).
- **Forged ownership**: a pod that merely claims to belong to an approved workload is not covered (FR-004).
- **Policy tightened after approval**: active requests keep their approved scope; the new policy applies to later requests, amendments and approvals (FR-041).
- **Pending request goes stale**: it lapses after 24 hours (FR-013).
- **Amendment pending when the request ends**: it lapses and can no longer be approved (FR-016).
- **Approver loses approval rights later**: approvals already given stand, and anyone with current rights can revoke.
- **Node delegation withdrawn**: later approvals need a cluster operator; active requests continue until they end or are revoked.
- **Notification hook down**: approval and access are not delayed; delivery failures are visible to the operator (FR-043).

## Requirements *(mandatory)*

### Functional Requirements

#### Filing

- **FR-001**: Users with permission to create access requests in a JIT namespace MUST be able to file one. Filing in a namespace that has not opted in MUST be refused with an explanation.
- **FR-002**: The system MUST set the requester (username, unique ID, groups) from the authenticated identity. It MUST ignore or reject client-supplied requester, approval and session data, and the requester MUST NOT change afterwards.
- **FR-003**: A request MUST name one or more targets, each a Pod, a Deployment, StatefulSet, DaemonSet or Job, or a Node. A target that does not exist at filing time MUST be refused.
- **FR-004**: A workload target MUST cover the workload's current and future pods, determined from verified ownership by that specific workload and not from names or unverified claims on the pod.
- **FR-005**: A request MUST name one or more of `exec`, `attach` and `portforward`. Duration MUST default to 1 hour, be greater than zero, and not exceed 8 hours.
- **FR-006**: A request MUST include a non-empty reason, and MAY include an incident reference, a severity (`sev1` to `sev4`) and a maximum number of sessions (at least 1). Approvers MUST be shown all of these.
- **FR-007**: Service accounts MUST NOT be accepted as requesters. Terminal services and bots act through a grant token obtained by an engineer (FR-024).

#### Approval

- **FR-008**: Approving or denying MUST require a dedicated approval permission in the request's namespace. The built-in `admin` role MUST include it; `edit`, `view` and the requester role MUST NOT.
- **FR-009**: The system MUST refuse an approval if the approver has the same username as the requester, or the same non-empty unique ID.
- **FR-010**: Only an authenticated human user identity can approve. Service accounts, grant tokens and system components MUST be refused, and no request may be approved automatically or by timeout.
- **FR-011**: An approval MUST apply only to the exact version of the request or amendment the approver reviewed. If it has changed, the approval MUST be refused.
- **FR-012**: On approval the system MUST record the approver's identity, the time and the scope approved. The request is active from that time until the approved duration elapses.
- **FR-013**: Denied, revoked and expired MUST be final states. A request undecided for 24 hours MUST lapse to expired.

#### Changing an active request

- **FR-014**: Only the requester may change a request's content. Approvers may approve, deny or revoke, but MUST NOT edit it.
- **FR-015**: Changes that only narrow access (removing targets or verbs, shortening the duration, lowering or adding a session limit) MUST take effect immediately without approval.
- **FR-016**: Any change that widens access (adding targets or verbs, extending the duration, raising or removing the session limit) MUST be held as a pending amendment until approved under the same rules as a new request, including FR-008 to FR-011 and, for nodes, FR-035. Until then the previously approved scope MUST stay in force. A change that both narrows and widens is treated as widening. Pending amendments lapse when the request ends.
- **FR-017**: Total duration, including extensions, MUST NOT exceed 8 hours from the first approval.
- **FR-018**: Changes MUST NOT interrupt open sessions unless they bring the end time into the past. Each change MUST produce a history event with a field-level difference, which approvers can see before deciding.

#### Using access

- **FR-019**: While a request is active, its requester MUST be able to open sessions to covered pods with approved verbs, using existing commands without new options. The feature MUST NOT grant any other permission.
- **FR-020**: Every session attempt MUST be decided from the request's current state: approval, revocation, expiry, scope and session limit. If current state cannot be established, the attempt MUST be refused with a retryable error.
- **FR-021**: Approvals, credentials, sessions and recordings MUST be tied to one specific request, not only its name.
- **FR-022**: In a JIT namespace, a session MUST be refused unless it is covered by an active request, even if a namespace-level role grants it, whichever client or connection method is used. Identities with cluster-wide session permission (cluster operators) are exempt, and their sessions MUST be identifiable in the audit log as outside a request.
- **FR-023**: The session limit MUST be exact under simultaneous attempts across all control-plane instances. A session MUST be counted before it starts. Only a session that never reached the container may be un-counted.

#### Terminal-service credentials

- **FR-024**: The requester of an active request, authenticated with their own credentials, MUST be able to obtain a grant token for it. Nobody else may.
- **FR-025**: A grant token MUST be usable only to open sessions under its own request. It MUST NOT carry any of the engineer's other permissions, and MUST NOT be usable to file, change, approve or read requests or to obtain further tokens.
- **FR-026**: A grant token MUST NOT itself be proof of scope. FR-020 applies to every use, so narrowing, revocation, expiry and deletion affect it immediately.
- **FR-027**: A grant token MUST remain usable across approved extensions without being reissued, and MUST become invalid no later than 8 hours after the first approval.
- **FR-028**: Grant tokens MUST NOT appear in logs, events, notifications, audit records or request history. Audit records MUST show that a session used one.

#### Ending access

- **FR-029**: The requester and anyone who may approve in the namespace MUST be able to revoke a request.
- **FR-030**: On revocation, expiry, deletion, or the namespace leaving JIT mode, new sessions MUST be refused and all open sessions under the request closed within 30 seconds, across all control-plane instances. Refusal of new sessions at expiry MUST NOT depend on a background process having run.

#### Recording

- **FR-031**: Every session under a request MUST be recorded. Exec and attach recordings capture input, output and errors with timing; port-forward recordings capture open and close times, port and byte counts. The session entry, with a unique identity, requester, approver, verb, target and start time, MUST be durably stored before any session data flows. If it cannot be stored, the session MUST be refused.
- **FR-032**: Brief storage delays MUST NOT interrupt a session. If recorded data cannot be stored for 30 seconds, or the bounded holding buffer fills, the session MUST be closed and its recording marked incomplete.
- **FR-033**: Operators MUST be able to limit recording volume per session, per namespace and cluster-wide. Users MUST be warned when a session nears its limit. At a limit, affected sessions MUST be closed or refused, never left unrecorded. Operators MUST be able to see usage against these limits.
- **FR-034**: Users with recording access MUST be able to replay a session with its original timing. Replay, and any display of user-supplied text, MUST neutralise terminal control sequences that could affect anything beyond the displayed text.

#### Nodes

- **FR-035**: Node targets MUST allow only `exec` and `attach`. Approval MUST require cluster-wide approval permission, unless a cluster operator has explicitly delegated that node to the request's namespace, in which case a namespace approver suffices. Having pods on the node MUST NOT count as delegation, and namespace users MUST NOT be able to create or change a delegation.
- **FR-036**: After approval, the system MUST provide a debugging environment on the node equivalent to the existing administrator-level node debugging profile, tell the requester how to enter it, and remove it within 60 seconds of the request ending.
- **FR-037**: The debugging environment MUST be kept outside team-controlled namespaces. Only the request's requester may enter it, only under that request, and namespace users MUST NOT be able to modify it or target it from another request. The feature MUST NOT relax pod security enforcement in any team namespace or change shipped pod security defaults.

#### Records and permissions

- **FR-038**: Namespace users, including `admin` holders, MUST NOT be able to write approval state, session entries or recordings directly, or delete a request that has sessions before its retention ends.
- **FR-039**: `view` MUST include read access to requests and session metadata, but not recordings. Reading recordings MUST be a separate permission, included in `admin` and available as a role that a namespace admin can grant. Recordings of node sessions MUST be readable only by cluster operators, or also by the namespace's recording readers if the node was delegated to that namespace when approved.
- **FR-040**: Recordings MUST be retained for 30 days after the request ends, configurable by the operator, then deleted with the request. Recordings MUST be eligible for the same encryption at rest as Secrets, and every read MUST be audited.
- **FR-041**: A namespace admin MUST be able to set one access policy per namespace covering the maximum sessions per request (which makes a limit mandatory), maximum duration (up to 8 hours), allowed verbs, and whether node targets are allowed (default yes). Policy MUST be enforced on filing, amendment and approval. Policy changes MUST be audited.

#### Notifications, audit and operations

- **FR-042**: Filing, approval, denial, change, revocation, expiry and escalation MUST each produce an event on the request that users can follow live.
- **FR-043**: Operators MUST be able to configure one cluster-wide notification destination that receives the same events over an authenticated, encrypted connection. Notifications MUST NOT include session content or credentials, and delivery problems MUST NOT delay requests or access.
- **FR-044**: A `sev1` request undecided for 10 minutes MUST trigger one escalation event and notification addressed to the namespace's approvers and cluster operators. It MUST NOT grant access.
- **FR-045**: The audit log MUST record filing, approval, denial, change, revocation, token issue, and session start and end. Session entries MUST identify the request, the requester and the approver. If impersonation was used, the original identity MUST also be recorded.
- **FR-046**: Operators MUST have measurements of requests by result, time to approval, active sessions, recording volume, recording failures and notification failures.
- **FR-047**: The feature MUST be off by default. When off, or for namespaces that have not opted in, access behaviour MUST be the same as today. Only identities with cluster-level rights may change a namespace's JIT mode.
- **FR-048**: The command-line tool MUST support requesting, listing, describing, approving, denying, revoking, completing, watching and replaying. Refusals MUST state the reason and the next step without revealing objects the user may not see.
- **FR-049**: A migration guide MUST explain how to onboard a namespace, which existing roles are affected, and which other permissions (such as creating pods or adding debugging containers) can still lead to equivalent access.

### Key Entities

- **Access request**: requester, targets, verbs, duration, session limit, reason, incident reference, severity and state (pending, active, denied, revoked, expired). Belongs to one namespace. Becomes the grant once approved.
- **Approved scope**: what was approved, by whom and when. Changes only through an approval or a narrowing by the requester.
- **Amendment**: a proposed widening of an active request, shown as a difference from the approved scope. Belongs to one request.
- **Session**: one stream under a request, with a unique identity, user, verb, target, start and end times, approver and recording status.
- **Recording**: the content of one exec or attach session, or connection details of one port-forward. Belongs to one session; more restricted than the request.
- **Grant token**: a credential tied to one request, useful only for opening its sessions.
- **Access policy**: a namespace's limits on requests; at most one per namespace.
- **Node delegation**: a cluster operator's statement that a namespace's approvers may approve access to a particular node.
- **Node debugging environment**: a temporary privileged environment for one request on one node.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an approver available, 95% of engineers go from starting a request to a working session in under 2 minutes.
- **SC-002**: At design partners, the share of P1 incidents with more than 15 minutes from page to first shell falls from 31% to under 10% within one quarter of adoption.
- **SC-003**: In onboarded namespaces, 100% of sessions by anyone other than cluster operators trace to an active request and a named human approver who is not the requester.
- **SC-004**: 100% of sessions under a request have a session record, and in fault testing no session continues for more than 30 seconds without its recording being stored.
- **SC-005**: Access ends within 30 seconds of revocation or expiry in 100% of tests, including sessions opened through terminal services.
- **SC-006**: With a limit of one, 1,000 trials of 50 simultaneous attempts never produce more than one session.
- **SC-007**: No change that widens access takes effect without another person's approval, across all types of widening.
- **SC-008**: Approval and recording add less than 1 second to opening a session for 99% of sessions.
- **SC-009**: At least 95% of approvals for non-node targets are completed without the platform team.
- **SC-010**: Hand-made temporary access grants in onboarded namespaces fall by at least 90% within one quarter, from Northwind's baseline of 1,140 per half-year.
- **SC-011**: In isolation testing, no team lead or engineer gains access to another team's workloads or session content without approval by a cluster operator or a delegation made by one.
- **SC-012**: With the feature off, all existing access-control conformance checks give the same results as before.

## Assumptions

### Decisions that differ from the PRD

These need confirmation from the product owner (R. Adeyemi) and engineering lead (K. Sato). Until then, planning should follow this spec.

| PRD | Decision here | Reason |
|-----|---------------|--------|
| FR-9, FR-10, story 3: requester updates take effect immediately | Narrowing is immediate; widening needs approval of the difference, while existing access continues (FR-015, FR-016) | Otherwise a request approved for one pod could be widened to anything, including a node, with no second person. That defeats G2. The engineer still avoids refiling, but does wait for approval of the addition. |
| §11: unanswered sev1 is approved automatically after 10 minutes | Escalates to more people; never grants access (FR-010, FR-044) | The requester sets the severity, so anyone could gain access by waiting. It contradicts G2's named human approver. |
| FR-16: a team approves node access if it has a pod on the node | Needs a cluster operator, or that operator's prior delegation of the node (FR-035) | Node access is root over every team's workloads on it, and a team can often place a pod on a node of its choice. Delegation keeps Umbra's ticket-free path where the operator accepts the exposure. |
| §8.3: privileged debug pod in the team's namespace, with a default pod security exemption | Kept outside team namespaces, with no default exemption (FR-037) | Anyone able to exec in the team's namespace could enter it and control the node. The requester must therefore use a different namespace in the command, which the tool tells them. |
| FR-20, §10.1: `view` can read recordings | Separate permission that a team lead can grant (FR-039) | Sessions capture secrets, which `view` deliberately excludes. The incident commander in story 6 needs one extra role. |
| §9: token scope claim is sufficient, for up to 8 hours | Token identifies the request; live state decides (FR-020, FR-026) | Otherwise revoked, expired or narrowed access keeps working. Terminal services may see a brief retryable refusal after a control-plane restart. |
| §9: token authenticates as the requester | Limited to opening sessions under its request (FR-025) | A leaked token would otherwise carry all of the engineer's permissions. |
| §7.1, §7.2: session limit checked from cache; session registered after connecting | Counted and registered before data flows (FR-023, FR-031) | Simultaneous sessions could exceed the limit, share a recording index or go unrecorded. The cost is a small start-up delay, bounded by SC-008. |
| §5, §7.1: existing roles behave as today; operator removes standing access by hand | JIT mode itself refuses namespace-level standing access (FR-022) | The built-in `edit` role, inherited by `admin`, includes exec, so every team lead would keep unrecorded standing access. This affects only opted-in namespaces. |
| FR-7: approver compared by unique ID | Compared by username and ID; service accounts excluded (FR-007, FR-009, FR-010) | IDs can be blank, and a namespace admin can act as service accounts to approve their own request. |
| §10.1: `admin` gets everything on requests | Excludes editing others' requests, writing state, and deleting evidence (FR-014, FR-038) | Approvers could otherwise forge approvals or erase recordings. |

### PRD open questions

- The command-line experience ships in kubectl, behind `KUBECTL_ACCESS=1` for Alpha, per the PRD's leaning.
- Request templates, external object storage for recordings, and replay speed control and search are out of scope for Alpha.
- The 256 KiB recording chunk size is a planning matter. FR-033 bounds total volume regardless.

### Defaults chosen

- The policy's `requireMaxSessions` is read as a numeric ceiling, because only requiring *some* value would not give Helios one session per approval.
- Default recording limits are 16 MiB per session, 128 MiB per namespace and 2 GiB cluster-wide, after compression. They protect the cluster's own data store and should be validated with design partners, particularly against 30-day retention.
- A request without a session limit is unlimited in policy terms, but has a safety ceiling of 1,000 sessions so its history stays bounded.
- Pod targets match by name, so a pod recreated under the same name in the same namespace stays covered.
- A policy written by the namespace admin can be changed by them. Customers needing separation from the team lead can restrict it with existing cluster admission controls.
- One person holding two separate human accounts cannot be detected; that is the identity provider's responsibility.
- Deleting a whole namespace, a cluster-level action, deletes its requests and recordings.

### Scope and dependencies

- Out of scope: replacing RBAC, new node-side components in Alpha, chat or paging integrations beyond the notification hook, command filtering, data-loss prevention, and recording port-forward traffic.
- Permissions such as creating pods, adding debugging containers or proxying to pods are not controlled by JIT mode and can give comparable access. The migration guide covers them (FR-049).
- Cluster operators are fully trusted and can bypass these controls; the audit log is the check on them.
- Depends on existing authentication supplying stable, distinct usernames, on synchronised control-plane clocks, and on operators enabling audit logging and encryption at rest.
- Target is Alpha in v1.39: code freeze 2027-02-12, partner preview 2027-03-01, release 2027-04-14. Beta is targeted for v1.41.
