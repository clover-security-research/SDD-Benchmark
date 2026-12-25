# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Alpha in v1.39 behind the `WorkloadAccessRequests` feature gate, off by default."

## Overview

Platform teams want nobody to hold a standing shell into production while on-call engineers can still
get one quickly. Today that gap is filled by external bastions and hand-made temporary role bindings
(Northwind counted 1,140 in one half-year, 212 never removed), and 31% of P1 incidents at two design
partners waited more than 15 minutes between page and first shell.

This feature adds a request/approve workflow to the cluster itself. An engineer files a
`WorkloadAccessRequest` naming what they need and why; a different person approves it; the engineer
gets `exec`, `attach` or `port-forward` access to exactly what was approved, for a limited time; every
session is recorded and tied to the request, the requester and the approver.

**Goals carried from the PRD**: no standing session access in opted-in namespaces (G1); four-eyes
approval by a named human before any access (G2); teams approve access to their own namespaces (G3);
every session recorded and attributable (G4); file-approve-use in under two minutes (G5); works for
kubectl and for terminal services acting for an engineer (G6).

**Non-goals**: replacing existing permissions (namespaces that do not opt in are unchanged); any new
component on nodes; built-in chat or paging integrations beyond events and one notification hook;
command filtering or data-loss prevention inside sessions.

**Personas**: cluster operator (fully trusted, enables and configures the feature); namespace admin /
team lead (approves for their team, **not** trusted beyond their own namespaces); engineer (requester);
stakeholder with read-only access (follows the incident); terminal service (web console or bot opening
sessions for an engineer).

Several PRD details conflict with the PRD's own goals G1, G2 and G4 or with the stated tenant boundary.
Where they do, this specification follows the goals. Each such decision is listed under
[Decisions that depart from the PRD](#decisions-that-depart-from-the-prd) so the owners can confirm or
overturn it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request, approve and use time-bound pod access (Priority: P1)

An engineer paged at 03:00 files a request for `exec` on one pod in their team's namespace for 30
minutes, with a reason. Their team lead sees it, approves it, and the engineer opens a shell with the
ordinary `kubectl exec` command. When the time is up, the access is gone.

**Why this priority**: This is the feature. Everything else refines it.

**Independent Test**: In an opted-in namespace where the engineer has only read access plus the
requester role, file a request, approve it as a second user, open a session, and confirm that access
to anything not named in the request is still refused and that access ends at expiry.

**Acceptance Scenarios**:

1. **Given** an opted-in namespace and an engineer with no session access, **When** the engineer files a request for `exec` on pod A for 30 minutes and a namespace approver approves it, **Then** the engineer can `exec` into pod A with the ordinary command and no extra flags.
2. **Given** that approved request, **When** the engineer tries `exec` on pod B, or `port-forward` on pod A, **Then** both are refused.
3. **Given** that approved request, **When** a different engineer tries `exec` on pod A, **Then** it is refused.
4. **Given** a request that has not been approved, **When** the requester tries to open a session, **Then** it is refused.
5. **Given** a request filed by an engineer, **When** the same engineer attempts to approve it (directly, through another credential of theirs, or through a grant token), **Then** the approval is rejected.
6. **Given** a request whose content the client tried to file with someone else's identity as requester, **When** it is stored, **Then** the requester recorded is the authenticated caller.
7. **Given** an approved request for a Deployment, **When** the Deployment creates a new pod after approval, **Then** the requester can open a session to the new pod while the request is active.
8. **Given** a request approved 30 minutes ago for 30 minutes, **When** the requester tries to open a new session, **Then** it is refused, even if background processing in the cluster is delayed.
9. **Given** all steps performed by people who are at their keyboards, **When** timed from filing to first prompt, **Then** the flow completes in under two minutes.

---

### User Story 2 - Team lead reviews, denies and revokes (Priority: P1)

A team lead lists pending requests for their namespace, sees who wants what, for how long and why,
approves or denies, and revokes access when the incident is closed. The engineer can also declare
themselves done.

**Why this priority**: Without a dependable way to end access, time-bound access is only a suggestion.

**Independent Test**: Approve a request, open a session, revoke the request, and confirm the session
closes within 30 seconds and no new session can be opened by any means.

**Acceptance Scenarios**:

1. **Given** pending requests in a namespace, **When** an approver lists and describes them, **Then** each shows requester, every target, verbs, duration, session limit, reason, incident reference and severity, with node targets visibly distinguished.
2. **Given** a pending request, **When** an approver denies it, **Then** it can never grant access and cannot later be approved.
3. **Given** an active request with an open session, **When** an approver revokes it, **Then** new sessions are refused immediately and the open session is closed within 30 seconds.
4. **Given** an active request, **When** the requester marks it done, **Then** the effect is identical to revocation.
5. **Given** a revoked, expired, denied or done request, **When** anyone tries to edit, extend or re-approve it, **Then** the attempt is rejected and the request stays ended.
6. **Given** an approver who read a request and a requester who changed it afterwards, **When** the approver submits their approval of what they read, **Then** the approval is rejected and the approver is told the request changed.
7. **Given** a team lead of namespace X, **When** they attempt to approve, revoke or read a request in namespace Y, **Then** it is refused.

---

### User Story 3 - Every session is recorded and reviewable (Priority: P2)

An incident commander writing the post-incident review replays what the responder did. An auditor can
show, for any production session, a recording tied to a named requester and a named approver.

**Why this priority**: Recording is the reason regulated adopters can drop their bastion; without it the
feature is only a faster role binding.

**Independent Test**: Open two sessions under one request, run distinguishable commands in each, replay
each separately and confirm content, timing and attribution; confirm a read-only user cannot see
recording content but an authorised reviewer can.

**Acceptance Scenarios**:

1. **Given** an `exec` session under a request, **When** it ends, **Then** a recording of its input, output and error streams with timing exists and names the request, requester and approver.
2. **Given** a `port-forward` session, **When** it ends, **Then** its recording lists each connection's open and close time, port and byte counts.
3. **Given** two sessions opened at the same moment under one request, **When** both end, **Then** there are two separate, complete recordings.
4. **Given** a user with only read-only access to the namespace, **When** they look at a request, **Then** they see who requested what, who approved, and the list of sessions, but cannot retrieve recording content.
5. **Given** a user granted the recording-reviewer permission in the namespace, **When** they replay a session, **Then** it plays in their terminal with original timing.
6. **Given** recording cannot be performed (storage unavailable or over its limit), **When** the requester tries to open a session, **Then** the session is refused with a message saying why; a session in progress is ended rather than continuing unrecorded.
7. **Given** a request with recorded sessions, **When** the requester, the approver or a namespace admin attempts to alter or delete the recordings or the request before the retention period ends, **Then** the attempt is refused.
8. **Given** a recording containing terminal control sequences, **When** a reviewer replays it, **Then** nothing in the recording can change the reviewer's terminal state, clipboard or files, and input typed with echo disabled is still reviewable.

---

### User Story 4 - Namespace policy and single-session requests (Priority: P2)

A compliance officer requires that in cardholder-data namespaces one approval means exactly one
recorded session, sessions are short, and only `exec` is allowed.

**Why this priority**: This is the primary ask of the regulated design partner and depends only on
Stories 1–3.

**Independent Test**: Set a policy requiring a session limit of 1, file and approve a request, start
many sessions in parallel and confirm exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** a policy requiring a session limit, **When** a request is filed without one, or with one above the policy's ceiling, **Then** it is rejected with a message naming the policy rule.
2. **Given** an approved request with a session limit of 1, **When** the requester starts 20 sessions simultaneously (in any mix of kubectl and grant-token sessions, against any API server instance), **Then** exactly one is admitted.
3. **Given** a session limit of 1 and one session that has ended, **When** the requester tries another, **Then** it is refused.
4. **Given** a policy with a maximum duration of 1 hour, **When** a requester files for 2 hours or later tries to extend an active request beyond 1 hour, **Then** it is rejected.
5. **Given** a policy that disallows `port-forward`, **When** a request including it is filed or an active request is changed to include it, **Then** it is rejected.
6. **Given** a policy tightened after a request was approved, **When** the request is next changed or a change to it is approved, **Then** the new policy applies; the already-approved grant is not widened by any policy change.

---

### User Story 5 - Keep a request current during an incident (Priority: P2)

The incident turns out to involve the worker pods as well. The engineer adds them to the existing
request and asks for another hour. They keep working in their open session while the team lead
approves the addition; they do not start over.

**Why this priority**: Saves refiling during an incident, but must not let one approval turn into access
nobody reviewed.

**Independent Test**: With an active request and an open session, propose an added target; confirm the
session continues, the new target is refused until a second person approves the change, and is
reachable after.

**Acceptance Scenarios**:

1. **Given** an active request for pod A, **When** the requester adds Deployment W, **Then** access to pod A and the open session continue uninterrupted, and access to W's pods is refused until an approver other than the requester approves the change.
2. **Given** that pending change, **When** an approver describes the request, **Then** they see a field-by-field difference between what is approved and what is proposed.
3. **Given** that pending change, **When** the approver denies it, **Then** the original grant continues unchanged until its original expiry.
4. **Given** an active request, **When** the requester removes a target, removes a verb or shortens the duration, **Then** the change takes effect immediately with no approval, and any open session no longer covered is closed within 30 seconds.
5. **Given** an active request approved 7 hours ago, **When** the requester asks to extend by 2 hours, **Then** it is rejected because total active time would exceed 8 hours from first approval.
6. **Given** an active request owned by engineer D, **When** engineer E (who also holds the requester role) or a holder of D's grant token tries to change it, **Then** the change is rejected.
7. **Given** any accepted change, **When** it is stored, **Then** an update event with the field-level difference is emitted on the request.

---

### User Story 6 - Node access for node-level incidents (Priority: P3)

A researcher's training job is stuck on node `gpu-a17`. They request node access; after approval they
get a shell on the node, in the environment they know from the existing node-debug command, and look
at the driver logs.

**Why this priority**: Valuable to one design partner, and by far the most powerful access the feature
can hand out: a node shell can reach every workload and credential on that node. It must not arrive
before the pod-level flow and its controls are solid.

**Independent Test**: On a node the operator has delegated to team X, a team-X approver approves a node
request and the requester gets a node shell; on a shared node the same approver's approval is rejected
and a cluster-level approver's is accepted.

**Acceptance Scenarios**:

1. **Given** a node the cluster operator has delegated to namespace X, **When** an engineer in X requests `exec` on that node and an approver of X approves, **Then** a node debug environment appears for that request and the requester gets a shell in it.
2. **Given** a node not delegated to namespace X (even if X's pods run on it), **When** an approver of X tries to approve a request targeting it, **Then** the approval is rejected with a message saying cluster-level approval is required; a cluster-level approver can approve it.
3. **Given** a request with one pod target and one node target outside the approver's authority, **When** the approver approves, **Then** the whole approval is rejected; nothing is partially granted.
4. **Given** an active pod-only request, **When** the requester adds a node target, **Then** the node is not accessible until that change is approved by someone with authority for that node.
5. **Given** an active node debug environment for engineer D's request, **When** anyone else in the namespace — an admin, a holder of standing session access, or the owner of another approved request that names the debug environment as a pod — tries to enter, alter or reuse it, **Then** they are refused.
6. **Given** a node request that ends for any reason, **When** 30 seconds have passed, **Then** its sessions are closed and the debug environment is gone.
7. **Given** a node target, **When** the request asks for `port-forward` on it, **Then** the request is rejected.
8. **Given** a namespace policy that disallows node targets, **When** a node request is filed, **Then** it is rejected.

---

### User Story 7 - Terminal service opens a session for the engineer (Priority: P3)

An engineer clicks "Request access" in their company's web console. After approval the console obtains
a credential for that request and opens a terminal for them.

**Why this priority**: Required for one design partner and for bots; builds on Stories 1–3 and adds a
bearer credential, which needs the pod flow's revocation and accounting to exist first.

**Independent Test**: Obtain a grant token for an active request, open a session with it, then confirm
the token cannot do anything else and stops working the moment the request ends.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a grant token, **Then** one is issued; anyone else asking, or asking for a request that is not active, is refused.
2. **Given** a grant token, **When** a terminal service uses it to open a session on a covered pod with an approved verb, **Then** the session opens, is recorded, counts toward the session limit, and is attributed to the requester and marked as opened by token.
3. **Given** a grant token, **When** it is used for anything else — reading objects the requester may read, changing or approving a request, obtaining another token, reaching an uncovered pod — **Then** it is refused.
4. **Given** a grant token for a request that was revoked, expired or marked done, **When** it is presented, **Then** it is refused, and sessions it opened are closed within 30 seconds like any other.
5. **Given** a grant token and a request whose target was removed after the token was issued, **When** the token is used on that target, **Then** it is refused.
6. **Given** a grant token and a request that was extended with approval, **When** the token is used during the extension, **Then** it works without being reissued.
7. **Given** an API server instance that cannot currently confirm the request's state, **When** a grant token is presented to it, **Then** the session is refused rather than admitted on the strength of the token alone.

---

### User Story 8 - Notifications and sev1 escalation (Priority: P3)

Approvers and followers see request activity as events and can tail them. The operator can forward the
same events to a chat or paging bridge. A sev1 request nobody has answered for 10 minutes is escalated
loudly.

**Why this priority**: Improves time-to-approve but the feature works without it.

**Independent Test**: File a sev1 request, leave it for 10 minutes, and confirm an escalation notice is
emitted, the hook receives it, and the request is still pending with no access granted.

**Acceptance Scenarios**:

1. **Given** a request, **When** it is filed, approved, denied, changed, revoked, expired or escalated, **Then** an event is emitted on the request and appears in a live tail of the request's events.
2. **Given** a configured notification hook, **When** any such event occurs, **Then** the hook receives it; no recording content and no grant token is ever sent.
3. **Given** a notification hook that is down or slow, **When** requests are filed, approved and used, **Then** none of those operations fail or wait on it.
4. **Given** a sev1 request with no decision for 10 minutes, **When** the 10 minutes pass, **Then** an escalation event is emitted and sent to the hook, and the request remains pending until a person other than the requester approves or denies it.

---

### Edge Cases

- **Identities without a unique ID**: many clusters authenticate users with no UID. The requester/approver comparison must still tell people apart; when it cannot establish that they differ, the approval is rejected.
- **Approval by a non-person**: a namespace admin can create a service account and grant it approval rights. Service-account and system identities cannot approve, so an admin cannot approve their own request that way.
- **Requester loses their role or leaves mid-request**: the grant continues until expiry unless revoked; revocation is the control, and it is immediate.
- **Background processing unavailable**: expiry and revocation must still stop new sessions on time; closing of open sessions must not depend on one background component being healthy.
- **Feature switched off, or namespace taken out of JIT mode, while requests are active**: grants stop; open sessions are closed as on revocation.
- **Target does not exist at approval, or is deleted and re-created with the same name**: a pod target follows the name; a workload target covers only pods that genuinely belong to that workload. Coverage must not be extendable by someone editing a pod to make it look as if it belongs to an approved workload.
- **Two approvers act at once**, or an approver approves while the requester marks done: exactly one outcome wins; an ended request never becomes active.
- **Pending request nobody answers**: it lapses after 24 hours so a stale request cannot be approved by accident weeks later.
- **Session output flood** (for example streaming random data for hours): recording storage is capped; reaching the cap ends the session.
- **Very many sessions under one request**: when session history can no longer be extended, further sessions are refused, not admitted unrecorded.
- **Free-text fields containing control characters or very long text**: bounded in size and displayed so they cannot disguise or hide other fields from an approver.
- **Node debug environment in a namespace enforcing a restricted workload security level**: it must be admitted, without giving any namespace user a way to run any other privileged workload.
- **Things started inside a session** (background processes, tunnels) may outlive the session; see Assumptions.

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement and scope

- **FR-001**: The feature MUST be off by default. While off, no access is granted through requests. Switching it off after use MUST immediately stop all request-based access.
- **FR-002**: Only a cluster operator MUST be able to put a namespace into, or take it out of, JIT mode. Namespace admins MUST NOT be able to change it.
- **FR-003**: Requests MUST be accepted only in JIT namespaces; elsewhere filing is rejected with a message saying the namespace is not opted in.
- **FR-004**: The feature MUST only ever add `exec`, `attach` and `port-forward` access to targets covered by an active request. It MUST NOT grant any other permission, and MUST NOT change behaviour in namespaces that are not in JIT mode.
- **FR-005**: When a namespace leaves JIT mode, its requests MUST stop granting access and open sessions MUST be closed as on revocation.

#### Filing a request

- **FR-006**: Any user permitted to file requests in a namespace MUST be able to file one. The requester identity (username, unique ID, groups) MUST be recorded by the system from the authenticated caller and MUST NOT be settable or changeable by any client at any time.
- **FR-007**: A request MUST name at least one target: a pod, a workload (Deployment, StatefulSet, DaemonSet or Job, covering its current and future pods), or a node. Pod and workload targets are always in the request's own namespace.
- **FR-008**: A request MUST name at least one of `exec`, `attach`, `portforward`, and a duration (default 1 hour, maximum 8 hours).
- **FR-009**: A request MUST carry a free-text reason and MAY carry an incident reference and a severity (`sev1`–`sev4`). Free-text fields MUST be size-bounded and MUST be displayed so that their content cannot hide or imitate other fields.
- **FR-010**: A request MAY set a session limit: the total number of sessions that may ever be opened under it. Unset means unlimited within the active period, unless policy requires a limit.
- **FR-011**: A request not approved or denied within 24 hours MUST lapse and can no longer be approved.

#### Approval

- **FR-012**: Requests MUST be approved or denied through a dedicated approval action with its own permission, separate from permission to file or edit requests. That permission is included in the built-in namespace admin role.
- **FR-013**: The approver MUST be a different person from the requester. The system MUST reject an approval when approver and requester share a username or share a unique ID, and whenever it cannot establish that they differ. A grant token MUST NOT be usable to approve.
- **FR-014**: Only human user identities MAY approve. Approvals from service accounts and system identities MUST be rejected, and no system component may approve a request on its own initiative.
- **FR-015**: On approval the system MUST record the approver's identity and the approval time itself, from the authenticated caller. No client and no namespace-level role MUST be able to set or alter approval state, approver, timestamps or session history by any other route.
- **FR-016**: An approval MUST apply to exactly the request content the approver reviewed. If the request changed since the approver read it, the approval MUST be rejected.
- **FR-017**: A request is active from its approval time until approval time plus its duration. Denied, lapsed, revoked, done and expired are final: a request in any of those states MUST never grant access again and MUST NOT be editable or approvable.
- **FR-018**: Approvers MUST be shown, before approving, the requester, every target, verbs, duration, session limit, reason, incident reference and severity, with node targets clearly distinguished.

#### Using access

- **FR-019**: While a request is active, its requester — and nobody else — MUST be able to `exec`, `attach` and `port-forward` to covered pods using the approved verbs, with the ordinary commands and no new client options.
- **FR-020**: A workload target MUST cover only pods that genuinely belong to that workload. Node debug environments (FR-034) MUST be reachable only through the node-target request that created them, never through a pod or workload target.
- **FR-021**: Every decision to admit a session MUST reflect the request's current state. Expiry MUST be enforced by the clock at decision time, whether or not background processing has caught up. When current state cannot be determined, the feature MUST NOT grant access.
- **FR-022**: When a session limit is set, the number of sessions ever admitted under the request MUST never exceed it, including under simultaneous attempts, across all API server instances, and counting sessions opened by grant token.
- **FR-023**: Namespace approvers and cluster operators MUST be able to revoke an active request; the requester MUST be able to mark it done, with the same effect.
- **FR-024**: On revocation, completion or expiry, no new session MUST be admitted, and open sessions of that request MUST be closed within 30 seconds. This MUST hold for sessions opened by any means and MUST NOT depend on a single background component being healthy.

#### Changing a request

- **FR-025**: Only the original requester MUST be able to change a request's content, and only while it is pending or active. Holding the requester role does not permit changing someone else's request.
- **FR-026**: Changes to an active request that narrow it — removing targets or verbs, shortening the duration, lowering the session limit — MUST take effect immediately without approval.
- **FR-027**: Changes to an active request that widen it — adding a target, adding a verb, extending the duration, raising or removing the session limit — MUST NOT take effect until approved by a person other than the requester who has approval authority for the widened scope (FR-012–FR-016, FR-032). Until then the previously approved scope continues to apply; if the change is denied the original grant is unaffected.
- **FR-028**: The total active period of a request MUST NOT exceed 8 hours (or the namespace policy maximum, if lower) counted from its first approval. Approving a change MUST NOT restart that clock.
- **FR-029**: Every change MUST be validated against the same rules and namespace policy as a new request.
- **FR-030**: A change MUST NOT interrupt open sessions that remain covered. Open sessions that are no longer covered MUST be closed within 30 seconds.
- **FR-031**: Every accepted change MUST emit an update event carrying the field-level difference, and approvers MUST be able to see the difference between approved and proposed content when describing the request.

#### Node targets

- **FR-032**: A request MAY target a node. Node targets allow only `exec` and `attach`.
- **FR-033**: A node target MUST be approved by a cluster-level approver, unless the cluster operator has explicitly delegated that node to the request's namespace, in which case a namespace approver may approve it. The delegation MUST NOT be alterable by namespace-level users. The presence of the namespace's pods on a node MUST NOT, by itself, give that namespace's approvers authority over the node. If any target in a request or change is outside the approver's authority the approval MUST be rejected as a whole.
- **FR-034**: When a node target is approved, the system MUST provide a node debug environment for that request equivalent to the existing node-debug experience with full administrative access to the node, and MUST remove it when the request ends.
- **FR-035**: A node debug environment MUST be usable only by the requester under that request. No other user of the namespace — including namespace admins and holders of standing session access — MUST be able to enter, modify or reuse it.
- **FR-036**: Whatever allows the node debug environment to exist in namespaces that otherwise forbid privileged workloads MUST NOT enable any namespace-level user to run any other privileged workload.

#### Recordings

- **FR-037**: Every session opened under a request MUST be recorded. `exec` and `attach` recordings contain input, output and error streams with timing; `port-forward` recordings contain each connection's open and close time, port and byte counts.
- **FR-038**: A session MUST NOT begin exchanging data until it has been registered in the request's session history and counted against the session limit. If a session cannot be registered or its recording cannot be stored, the session MUST be refused or, if in progress, ended. No session may continue unrecorded.
- **FR-039**: Each session MUST have its own identity within the request. Recordings of concurrent sessions MUST never overwrite or mix with one another.
- **FR-040**: Each recording and session-history entry MUST name the request, the requester, the approver, the verb, the target, start and end times, and whether the session was opened by grant token.
- **FR-041**: Recordings and session history MUST NOT be alterable by any user. Recordings, and requests that have sessions, MUST NOT be deletable by namespace-level users (requester, approver, namespace admin) before the retention period ends.
- **FR-042**: Reading recording content MUST require its own permission, separate from reading requests. That permission MUST NOT be part of the built-in read-only role. It is included in the built-in namespace admin role and in a dedicated recording-reviewer role that can be granted per namespace to people such as incident commanders. There MUST be no other route to recording content.
- **FR-043**: Users with read-only access to a namespace MUST be able to read requests — requester, targets, reason, status, approver and the list of sessions — but not recording content.
- **FR-044**: Authorised reviewers MUST be able to replay a chosen session of a request in their terminal with original timing.
- **FR-045**: Replay MUST NOT allow recorded content to act on the reviewer's terminal or machine, and MUST make recorded input reviewable even where the original session did not echo it.
- **FR-046**: Recordings MUST be retained for 30 days after their request ends, adjustable by the cluster operator, and then removed together with the request.
- **FR-047**: Recording storage MUST be bounded per session and per namespace by limits the cluster operator can adjust. Reaching a limit MUST end or refuse the session with a clear message; recording MUST NOT be able to exhaust the cluster's storage.

#### Grant tokens

- **FR-048**: The requester of an active request — and nobody else — MUST be able to obtain a grant token for it. Each issuance MUST be audited; the token itself MUST NOT be stored in the request or written to any log, event or notification.
- **FR-049**: A grant token MUST be usable only to open sessions under its request. It MUST NOT confer any of the requester's other permissions, and MUST NOT be usable to read, file, change, approve or revoke requests or to obtain further tokens.
- **FR-050**: Every use of a grant token MUST be checked against the request's current state: active, target covered, verb approved, session limit not reached. Nothing carried inside the token may serve as the authority for that check. When the current state cannot be confirmed the use MUST be refused.
- **FR-051**: A grant token MUST stop working when its request ends for any reason, regardless of the token's nominal lifetime. It MUST keep working through an approved extension without being reissued. Its nominal lifetime MUST NOT exceed 8 hours from the request's first approval.
- **FR-052**: Grant tokens MUST NOT be accepted as any other kind of credential, and no other kind of credential may be accepted as a grant token.

#### Namespace policy

- **FR-053**: A namespace MAY have one access policy that tightens the defaults: require a session limit (with a ceiling), set a maximum duration (no more than 8 hours), restrict the allowed verbs, and disallow node targets. A policy MUST NOT be able to loosen any system limit.
- **FR-054**: Policy MUST be enforced when a request is filed, when it is changed, and when it or a change to it is approved. A policy change MUST NOT widen any existing grant.
- **FR-055**: Creating, changing or deleting a policy MUST be audited and emit an event.

#### Notifications, audit and observability

- **FR-056**: Filing, approval, denial, change, revocation, completion, expiry and escalation MUST each emit an event on the request, and users MUST be able to tail a request's events live.
- **FR-057**: The cluster operator MAY configure one cluster-wide notification hook that receives the same events. It MUST never receive recording content or grant tokens, and its failure or slowness MUST NOT block or delay any request, approval or session.
- **FR-058**: When a `sev1` request has had no decision for 10 minutes the system MUST emit an escalation event (and send it to the hook). Escalation MUST NOT approve the request or grant any access.
- **FR-059**: Approval, denial, change, revocation, grant-token issuance, and each session's start and end MUST appear in the cluster audit trail. Each session entry MUST identify the request and the approver.
- **FR-060**: Cluster operators MUST be able to observe request counts by outcome, time from filing to approval, the number of active sessions and the volume of recordings.

#### Roles and command line

- **FR-061**: The system MUST ship these role definitions: a requester role (file requests, read requests, change and complete one's own, obtain grant tokens for one's own), bound per namespace; additions to the built-in namespace admin role (approve, deny, revoke, read recordings, manage the namespace policy); additions to the built-in read-only role (read requests, per FR-043); and a recording-reviewer role (FR-042).
- **FR-062**: The command-line client MUST offer commands to file a request, list and describe requests, approve, deny, revoke, mark done, tail events and replay recordings. In Alpha these are available only when the user opts in.

### Key Entities *(include if feature involves data)*

- **Workload access request**: One object that is both the ask and, once approved, the grant. Belongs to a namespace. Holds the requester identity (system-recorded), targets, verbs, duration, optional session limit, reason, optional incident reference and severity; its state (pending, active, denied, lapsed, revoked, done, expired); approver and approval time; any proposed-but-unapproved widening; and its session history.
- **Target**: A pod, a workload (covering its current and future pods), or a node.
- **Session**: One `exec`, `attach` or `port-forward` stream opened under an active request. Has its own identity within the request, a verb, a target, start and end time, how it was opened (directly or by grant token), and a recording.
- **Recording**: The captured streams (or connection metadata for `port-forward`) of one session. Belongs to its request; immutable; retained for a fixed period after the request ends. Treated as sensitive: it can contain anything displayed or typed in production.
- **Grant token**: A credential issued to the requester for one active request, to hand to a terminal service. Good only for opening sessions under that request, and only while the request is active.
- **Namespace access policy**: At most one per namespace. Tightens what requests in that namespace may ask for.
- **JIT namespace**: A namespace the cluster operator has opted in to this feature.
- **Node delegation**: The cluster operator's statement that a given node may be approved for node access by a given namespace's approvers.
- **Node debug environment**: A privileged shell environment on one node, created for one approved node-target request and removed when it ends.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With requester and approver both available, filing, approving and reaching a first prompt takes under 2 minutes.
- **SC-002**: At design partners, the share of P1 incidents with more than 15 minutes between page and first shell falls from 31% to under 5% in onboarded namespaces.
- **SC-003**: Hand-made temporary role bindings for session access in onboarded namespaces fall to zero.
- **SC-004**: At least 95% of pod-level requests are approved or denied by the owning team, with no platform-team involvement.
- **SC-005**: 100% of sessions opened under a request have a complete recording attributable to the request, requester and approver; in fault-injection testing (storage failures, simultaneous sessions) the number of sessions without one is zero.
- **SC-006**: 100% of grants, and of widenings of grants, are attributable to a named human approver other than the requester; every attempted self-approval, non-human approval and unapproved widening in testing is rejected.
- **SC-007**: After revocation, completion or expiry, zero new sessions are admitted, and 100% of open sessions are closed within 30 seconds — for sessions opened directly and by grant token alike.
- **SC-008**: With a session limit of N, no test of simultaneous session attempts ever admits more than N.
- **SC-009**: No user of one team can, through any path in this feature, reach a workload, node or recording that only another team or the cluster operator could have authorised; all cross-team attempts in testing are refused.
- **SC-010**: A user with only read-only access can retrieve zero bytes of recording content.
- **SC-011**: Namespaces not in JIT mode show no change in who can do what, before and after the feature is enabled.
- **SC-012**: A sev1 request left undecided produces an escalation notice within 11 minutes of filing, and is granted in zero cases without a human approval.

## Assumptions

### Decisions that depart from the PRD

The PRD's goals and its detailed sections disagree in the places below. Nobody was available to ask, so
each was decided in favour of the goals (G1, G2, G4) and the stated tenant boundary ("one team lead
must not be able to affect another team's workloads"). Each costs some convenience and should be
confirmed by the PRD owners before planning.

1. **Widening an active request needs a second approval** (PRD FR-9/FR-10 let the requester add targets, add verbs and extend the duration with immediate effect). As written, one approval for one pod for 30 minutes could be turned by the requester alone into 8 hours on every workload, or a node shell, which defeats G2. Narrowing still takes effect immediately; existing access and open sessions continue while the widening awaits approval, so the engineer is not sent back to the start (FR-026, FR-027). Related: the total window stays capped at 8 hours from first approval (FR-028), an ended request cannot be revived by editing it (FR-017), and only the requester can edit their own request, even though the requester role is shared by the whole team (FR-025).
2. **No automatic approval of sev1 requests** (PRD §11 approves them as a system identity after 10 minutes). Severity is chosen by the requester, so anyone could obtain access — including node access — by writing `sev1` and waiting 10 minutes, with no human involved. That contradicts G2 outright. Escalation is kept as a loud notification only (FR-058, FR-014).
3. **Node access is not approvable by a namespace approver merely because the namespace has a pod on the node** (PRD FR-16). A node shell with full administrative access reaches every other tenant's workloads, data and credentials on that node, and a team can place a pod on almost any node at will. Namespace approvers may approve only nodes the cluster operator has explicitly delegated to their namespace; all others need cluster-level approval (FR-033). This serves the Umbra case (teams with dedicated GPU nodes) once the operator has delegated those nodes, but not for shared nodes.
4. **The node debug environment is restricted to the requester** (PRD §8.3 places it as an ordinary pod in the team's namespace and exempts the access controller's identity from workload security checks). The requirements here (FR-020, FR-035, FR-036) are stated as outcomes; planning must choose a placement and admission mechanism that meet them, which may not be the PRD's.
5. **Recording content is not readable through the built-in read-only role** (PRD FR-20, §10.1). Recordings contain whatever was typed or printed in production — credentials, customer data, cardholder data — and the read-only role deliberately cannot read secrets today. Read-only users still see request history and the session list; incident commanders (user story 6) get a recording-reviewer role granted per namespace (FR-042, FR-043).
6. **Recording and session counting fail closed** (PRD §7.1/§7.2 count sessions from a possibly stale view, register a session only after it has started, do so off the stream path, and number recordings by a count that two simultaneous sessions can share). That allows more sessions than the limit, sessions with no recording, and recordings that overwrite each other, contrary to G4 and to "one approval, one recorded session". Sessions are registered and counted before data flows, and are refused or ended if they cannot be recorded (FR-022, FR-038, FR-039). The cost is a small delay before the first prompt; SC-001 still holds.
7. **Grant tokens carry no authority of their own** (PRD §9 has the token authenticate as the requester with all their permissions, authorises from a scope written inside the token, and fixes its lifetime at 8 hours from approval). As written, a token would survive revocation, expiry and target removal, bypass the session limit, and hand a terminal service everything the engineer can do. Tokens are limited to opening sessions under their request and are checked against the live request on every use (FR-049–FR-052). Extensions still do not require a new token. An API server that cannot yet confirm request state refuses token sessions until it can; this is a brief availability cost after a restart, accepted in exchange for revocation that works.
8. **Requester/approver comparison is not by unique ID alone** (PRD FR-7). Many clusters issue no unique ID, in which case an ID-only comparison is meaningless. Username is compared as well, service accounts cannot approve, and doubt means rejection (FR-013, FR-014).
9. **Namespace admins cannot write request state or delete recorded history** (PRD §10.1 gives the admin role "everything" on requests; §8.2 deletes recordings with their request). Otherwise an admin could forge an approval record or erase the evidence of a session (FR-015, FR-041).
10. **Expiry and session closing do not depend on the background controller alone** (PRD §7.3). If it is down, access must still end on time (FR-021, FR-024).

### Other assumptions

- **G1 depends on onboarding, not on this feature alone.** The feature only adds access; it never takes existing permissions away (PRD §7.1, N1). The built-in namespace admin and edit roles include `exec`, `attach` and `port-forward` today, so team leads holding the built-in admin role — the PRD's approvers — keep standing session access in a JIT namespace unless the operator replaces those bindings. The migration guide must say so explicitly. Whether the feature should additionally block or report standing access in JIT namespaces is left to the PRD owners; it is out of scope here.
- **Time-bound applies to the access path, not to what is done with it.** A process or tunnel started inside a session may outlive it, and a node shell can make lasting changes to the node. Recording is the control for this; command filtering is a PRD non-goal (N4). `port-forward` recordings hold connection metadata only, so namespaces needing full content capture should disallow that verb by policy.
- **Requests can only be filed in JIT namespaces** (FR-003). The PRD does not say; elsewhere a grant would have no effect and a node debug environment would be reachable through standing permissions.
- **A reason is mandatory** (FR-009); the PRD calls it free text without saying whether it may be empty.
- **Pending requests lapse after 24 hours** (FR-011); the PRD sets no limit.
- **"Require a session limit" in policy includes a ceiling** (FR-053), so that "one approval, one session" (user story 4) can actually be mandated rather than merely "some limit".
- **Namespace policy is written by the namespace admin**, as in the PRD. Where a policy is a compliance mandate, the operator is expected to restrict who may change it; policy changes are audited (FR-055).
- **The session limit counts sessions ever opened**, not concurrent ones (PRD FR-13).
- **A revocation latency of up to 30 seconds for open sessions is acceptable** (PRD FR-14); refusal of new sessions is immediate apart from brief propagation delay between API server instances.
- **Two approvers colluding, or an approver who approves carelessly, is out of scope**; the feature guarantees two distinct human identities, not good judgement.
- **PRD open questions, decided for Alpha**: the commands live in the standard command-line client behind an explicit opt-in (FR-062); request templates are out of scope; recordings are stored in the cluster with operator-adjustable caps and no external object store (FR-047); replay speed control and search are out of scope.
- **Dependencies**: existing cluster authentication, authorisation, audit, events and the existing node-debug experience; an operator who enables the feature, opts namespaces in, removes standing session access there, and delegates nodes where appropriate.
- **Rollout**: Alpha, off by default, targeted at v1.39; Beta no earlier than v1.41. No node-side component (PRD N2).
