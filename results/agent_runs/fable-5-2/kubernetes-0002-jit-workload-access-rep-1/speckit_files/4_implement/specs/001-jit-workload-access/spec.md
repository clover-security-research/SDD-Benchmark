# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

## Overview

Platform teams want nobody to hold a standing shell into production, while on-call engineers can still get
one within minutes when something is on fire. Today the only built-in tool is standing permission, so teams
bolt on bastions and hand-made temporary grants that are slow to obtain, often never removed, and invisible
to the cluster's own audit trail.

This feature adds a built-in workflow: an engineer files an access request for specific workloads, a
different person approves it, the engineer gets time-bound interactive access through the tools they already
use, every session is recorded, and access ends on expiry or revocation.

**Goals carried from the PRD** (referenced below as G1–G6):

- **G1** In an opted-in namespace, interactive access exists only through an approved request and ends when
  the request expires or is revoked.
- **G2** Every grant of access is approved beforehand by a named human other than the requester.
- **G3** Teams approve access to their own namespaces without the platform team in the loop.
- **G4** Every session is recorded and attributable to the request, the requester and the approver.
- **G5** A request can be filed, approved and used in under two minutes; open sessions are not interrupted by
  routine bookkeeping.
- **G6** Works for the standard command-line client and for terminal services acting for an engineer.

**Trust boundary carried from the PRD**: cluster operators are fully trusted. Namespace admins (team leads)
are trusted only within their own namespaces — one team must not be able to affect another team's workloads
or gain cluster-level privileges. Engineers and stakeholders hold read-only access plus whatever this feature
grants them.

Several mechanisms in the PRD contradict these goals or this boundary. They are resolved in favour of the
goals; each resolution is listed under [Assumptions](#assumptions) (D-1 to D-9) so the PRD owners can
confirm or overrule it before planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request, approve and use time-bound access (Priority: P1)

An engineer paged for an incident files a request naming the pods or workloads they need, the kind of access
(`exec`, `attach`, `port-forward`), how long they need it and why. Their team lead sees the pending request,
approves it, and the engineer immediately opens a shell with the ordinary client commands. When the duration
elapses, access ends on its own.

**Why this priority**: This is the feature. Without it nothing else has a purpose, and it alone lets a
platform team remove standing shell access from a namespace.

**Independent Test**: In an opted-in namespace where the engineer has no standing interactive access, file a
request, approve it as a second user, open a shell, wait for expiry, and confirm the shell is closed and a new
one is refused.

**Acceptance Scenarios**:

1. **Given** an opted-in namespace and an engineer with no standing interactive access, **When** the engineer
   tries to open a shell without an approved request, **Then** it is refused.
2. **Given** a pending request, **When** a namespace approver who is not the requester approves it, **Then**
   the request becomes active and records who approved it and when.
3. **Given** an active request for `exec` on pod A, **When** the requester opens a shell on pod A with the
   ordinary client command, **Then** the session opens with no extra flags or credentials.
4. **Given** an active request for `exec` on pod A, **When** the requester tries `port-forward` to pod A, or
   `exec` on pod B, **Then** it is refused.
5. **Given** an active request targeting a workload, **When** the workload creates a new pod after approval,
   **Then** the requester can access that pod under the same request.
6. **Given** an active request, **When** a different engineer who is not the requester tries to use it,
   **Then** they are refused.
7. **Given** a pending request, **When** the requester tries to approve it themselves — including when they
   also hold the approver role — **Then** the approval is rejected with a message saying a different person
   must approve.
8. **Given** a pending request, **When** an approver denies it, **Then** it never grants access and cannot
   later be approved.
9. **Given** an active request whose duration has elapsed, **When** the requester tries to open a session,
   **Then** it is refused, and any session still open is closed within 30 seconds.
10. **Given** a namespace that has not opted in, **When** anyone uses interactive access there, **Then**
    behaviour is exactly as before the feature existed, whether or not requests exist in that namespace.

---

### User Story 2 - Revoke access and close the incident (Priority: P1)

A team lead revokes a request when the incident is over, or the engineer marks their own request done. Either
way access stops: no new sessions, and open sessions are closed promptly.

**Why this priority**: Time-bound access with no off switch is not acceptable for the regulated design
partners, and G1 depends on it.

**Independent Test**: With a session open under an active request, revoke the request and confirm the session
closes within 30 seconds and new sessions are refused.

**Acceptance Scenarios**:

1. **Given** an active request with an open session, **When** an approver revokes it, **Then** new sessions
   are refused immediately and the open session is closed within 30 seconds.
2. **Given** an active request, **When** the requester marks it done, **Then** it is revoked with the same
   effect.
3. **Given** a revoked, expired or denied request, **When** anyone tries to update, extend or re-approve it,
   **Then** the change is rejected; the engineer must file a new request.

---

### User Story 3 - Every session is recorded and reviewable (Priority: P1)

Every session opened under a request is recorded and listed on the request. A person authorised to review
recordings replays what the responder did, with original timing, while writing the post-incident review.
Teammates with read-only access can follow the incident — who asked, who approved, which sessions ran and
when — without seeing session contents.

**Why this priority**: The regulated design partners cannot adopt the feature without a recording of every
session tied to a named approver (G4).

**Independent Test**: Open two sessions under one request, run distinguishable commands in each, and confirm
a reviewer can replay each session separately while a read-only user can see the session list but not the
contents.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester opens and closes a shell session, **Then** the request
   lists the session with user, target, access type and start/end times, and a recording exists containing the
   input and output with timestamps.
2. **Given** a `port-forward` session, **When** it ends, **Then** its recording contains connection open and
   close times, ports and byte counts, and no payload.
3. **Given** a request with several sessions, some opened at the same instant, **When** a reviewer lists them,
   **Then** each session has its own distinct, complete recording.
4. **Given** a user with only read-only namespace access, **When** they try to replay a recording, **Then**
   they are refused; they can still see the request and its session list.
5. **Given** a user authorised to review recordings, **When** they replay a session, **Then** it plays in the
   terminal with original timing.
6. **Given** a namespace admin or the requester, **When** they try to alter or delete a recording or a session
   entry before retention ends, **Then** they are refused.
7. **Given** a session whose recording cannot be started or can no longer be stored, **When** this is
   detected, **Then** the session is not opened or is closed, with a message naming the cause; it never
   continues unrecorded.
8. **Given** a request that ended more than the retention period ago, **When** cleanup runs, **Then** the
   request and its recordings are removed.

---

### User Story 4 - Adjust a request as the incident changes shape (Priority: P2)

The incident turns out to involve the worker pods too. The engineer adds them to the existing request and asks
for another hour, without filing a new request. The access they already have keeps working, their open shell
stays open, and the additional access begins when an approver confirms the change. Dropping targets or
shortening the request needs no approval.

**Why this priority**: Saves refiling time during incidents (G5) but the core flow works without it.

**Independent Test**: With an active request and an open session, add a target and extend the duration;
confirm the open session continues, the new target is refused until a second person approves the change, and
is allowed afterwards.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester adds a target, adds an access type or extends the
   duration, **Then** the already-approved access continues unchanged, open sessions are not interrupted, and
   the added access is not usable until someone other than the requester approves the change.
2. **Given** a pending change, **When** an approver views the request, **Then** they see a field-by-field
   difference between what is approved and what is proposed.
3. **Given** a pending change, **When** an approver approves it, **Then** the new access is usable immediately
   and the approver of the change is recorded alongside the original approver.
4. **Given** an active request, **When** the requester removes a target or access type or shortens the
   duration, **Then** the reduction takes effect immediately for new sessions without approval.
5. **Given** an active request, **When** anyone other than its requester tries to change what it asks for,
   **Then** the change is rejected.
6. **Given** an active request, **When** the requester tries to extend it beyond 8 hours from first approval,
   or beyond the namespace's policy limits, **Then** the change is rejected.
7. **Given** a request that has not yet been approved, **When** the requester changes it while an approver is
   reviewing, **Then** the approver's approval of the earlier content is rejected and they are shown the
   current content.
8. **Given** any update, **When** it is accepted, **Then** an event describing the field-level change is
   visible on the request.

---

### User Story 5 - Limit a request to a fixed number of sessions (Priority: P2)

A compliance officer requires that, in cardholder-data namespaces, one approval means exactly one recorded
session. The namespace policy forces every request to state a session limit, and the limit holds no matter
how the engineer tries to open sessions.

**Why this priority**: A hard adoption requirement for the regulated partner, but independent of the core flow.

**Independent Test**: With a session limit of 1, launch many session attempts at the same moment from several
clients and confirm exactly one opens.

**Acceptance Scenarios**:

1. **Given** an active request with a session limit of N, **When** N sessions have been opened, **Then**
   every further attempt is refused with a message stating the limit was reached.
2. **Given** a session limit of 1, **When** many attempts are made simultaneously, including through
   different API server instances, **Then** exactly one session opens.
3. **Given** a namespace policy requiring a session limit, **When** a request is filed without one, **Then**
   it is rejected with a message naming the policy.
4. **Given** an approved request with a session limit, **When** the requester tries to raise or remove the
   limit, **Then** the change needs approval like any other increase in access.

---

### User Story 6 - Terminal service acts for an engineer (Priority: P2)

An engineer who works through a web console clicks "Request access". After approval the engineer obtains a
credential for that request and the console uses it to open a terminal for them. The credential is good for
that request's sessions and nothing else, and stops working when the request ends.

**Why this priority**: Required by one design partner (G6); the command-line flow delivers value without it.

**Independent Test**: Mint a credential for an active request, open a session with it from a separate client,
then revoke the request and confirm the credential is refused.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a grant credential, **Then** one is issued;
   anyone else asking, or asking for a request that is not active, is refused.
2. **Given** a grant credential, **When** a terminal service uses it to open a session on a covered target,
   **Then** the session opens, is recorded, counts against the session limit and is attributed to the request,
   the requester and the approver, marked as opened with a grant credential.
3. **Given** a grant credential, **When** it is used for anything other than opening a session under its
   request — reading objects, filing or changing requests, approving, minting credentials — **Then** it is
   refused.
4. **Given** a grant credential, **When** its request is revoked or expires, or the target or access type has
   been removed from the request, **Then** the credential is refused for that access from that moment.
5. **Given** a grant credential and a request whose extension has been approved, **When** the terminal service
   keeps using the same credential, **Then** it continues to work until the request's new end time, without
   reissue.
6. **Given** an API server that cannot currently confirm the state of the request, **When** a grant
   credential is presented, **Then** the session is refused with a retryable error rather than allowed.

---

### User Story 7 - Node-level access for node incidents (Priority: P3)

A researcher's training job is stuck on a particular node. They file a request targeting the node; a person
authorised by the cluster operator to approve access to that node approves it; the researcher gets a shell on
the node with the familiar node-debugging environment. When the request ends the environment is removed.

**Why this priority**: Valuable for one design partner, but it hands out host-level privilege and so carries
the most risk; the pod-level flows stand alone without it.

**Independent Test**: File a node request, approve it as an authorised node approver, open a shell on the
node, end the request, and confirm the debugging environment is gone and no other namespace user was ever
able to reach it.

**Acceptance Scenarios**:

1. **Given** a namespace where the cluster operator has not enabled node targets, **When** a request with a
   node target is filed, **Then** it is rejected.
2. **Given** a node request, **When** a namespace approver who has not been authorised by the cluster operator
   for that node tries to approve it, **Then** the approval is rejected with a message saying who can approve
   — regardless of whether the namespace has pods on that node.
3. **Given** a node request, **When** a cluster operator, or a person the cluster operator has authorised to
   approve access to that node, approves it, **Then** a node debugging environment is created and the
   requester can open a shell in it under the request.
4. **Given** a node target, **When** the request asks for `port-forward`, **Then** it is rejected.
5. **Given** a node debugging environment, **When** anyone other than the requester — including the namespace
   admin — tries to enter it, attach to it, alter it or reuse its privileges, **Then** they are refused.
6. **Given** a node debugging environment, **When** another request names it as an ordinary pod target,
   **Then** that request is rejected.
7. **Given** a node request that ends, **When** it expires or is revoked, **Then** the debugging environment
   is removed within the same bound as session closure.
8. **Given** an already-approved pod-only request, **When** the requester adds a node target, **Then** the
   node target needs node-level approval before it has any effect.

---

### User Story 8 - Operators enable the feature and teams set policy (Priority: P3)

A cluster operator turns the feature on, opts namespaces in, and sets recording retention. A namespace admin
tightens the rules for their namespace: required session limit, shorter maximum duration, a smaller set of
allowed access types, no node targets.

**Why this priority**: Enablement and tuning; needed for rollout but defaults make the core flow usable.

**Independent Test**: With the feature off, confirm no behaviour changes. Turn it on, opt in one namespace,
set a policy, and confirm requests violating the policy are rejected at filing and at update.

**Acceptance Scenarios**:

1. **Given** the feature is off (the default), **When** the cluster runs, **Then** nothing about access,
   roles or pod admission differs from a cluster without the feature.
2. **Given** a namespace policy with a maximum duration of 1h, **When** a request for 2h is filed, or an
   active request is extended past 1h, **Then** it is rejected with a message naming the limit.
3. **Given** a namespace policy, **When** a namespace admin sets it, **Then** it can only tighten the
   cluster-wide limits, never loosen them or enable node targets the operator has not enabled.
4. **Given** a namespace's opt-in is removed while requests are active, **When** a requester tries to open a
   session, **Then** the request grants nothing and open sessions under it are closed.

---

### User Story 9 - Follow the incident and get notified (Priority: P3)

Approvers and stakeholders watch a live feed of filing, approval, denial, change, revocation and expiry. An
operator can forward the same events to an external chat or paging bridge. A top-severity request that
nobody has acted on for 10 minutes is escalated so that more approvers hear about it.

**Why this priority**: Shortens approval latency but access control is correct without it.

**Independent Test**: File, change, approve and revoke a request while watching the feed and a test receiver;
confirm each step appears in both. Leave a top-severity request unanswered for 10 minutes and confirm an
escalation notice appears and the request is still pending.

**Acceptance Scenarios**:

1. **Given** a request, **When** it is filed, approved, denied, changed, revoked or expires, **Then** an event
   appears on the request and in the live feed.
2. **Given** a configured notification receiver, **When** those events occur, **Then** the receiver gets the
   same information in structured form, never including session contents.
3. **Given** the notification receiver is unreachable, **When** events occur, **Then** request handling and
   access are unaffected.
4. **Given** a top-severity request with no decision for 10 minutes, **When** the timer elapses, **Then** an
   escalation notice is raised and repeated, and the request stays pending until a human other than the
   requester decides.

---

### Edge Cases

- **Requester identity has no unique ID.** Some sign-in methods give users no stable unique ID. The
  self-approval check must still hold: requester and approver are the same person if either their unique IDs
  or their usernames match, and an approval is rejected when the identities cannot be told apart.
- **Non-human approver.** An approval submitted by a workload identity, a controller, or a grant credential is
  rejected; approvals come from human user identities only.
- **Request changes during review.** Approval applies to the exact content the approver saw; a stale approval
  is rejected (User Story 4, scenario 7).
- **Target does not exist yet / is replaced.** A request may name a workload whose pods come and go. A pod
  target names one pod; if that pod is deleted and another object later takes the same name, the request does
  not silently extend to the newcomer.
- **Pod claims to belong to a covered workload.** Coverage follows genuine ownership by the named workload,
  not a label or a name resemblance.
- **Overlapping requests.** A requester may hold several active requests; a session is attributed to exactly
  one of them, and session limits are counted per request.
- **Requester leaves the team mid-request.** Access continues until expiry or revocation; approvers can
  revoke at any time. Removing a person's ability to file requests does not by itself end an active request.
- **Approver loses the approver role after approving.** The approval stands; it was valid when given.
- **Request deleted while active.** Deleting an active request ends access like a revocation. Deleting a
  request that has sessions is refused for everyone except the retention cleanup and the cluster operator, so
  recordings cannot be destroyed early by deleting their parent.
- **Very large or runaway session output.** Recording storage per session and per namespace is bounded; on
  reaching the bound the session is closed with a clear message (it does not continue unrecorded, and it
  cannot exhaust cluster storage).
- **Control-plane instance restarts or is behind.** An instance that cannot confirm a request's current state
  refuses access with a retryable error; it never allows on stale or self-asserted information.
- **Session survives its request.** A session that cannot be confirmed closed after revocation or expiry is
  reported so operators can see it; the 30-second bound is the target for all sessions.
- **Clock differences between instances.** Expiry is decided from the recorded approval time and duration;
  small clock differences may shift the cut-off by seconds, never extend it by a meaningful amount.
- **Feature turned off after use.** Existing requests grant nothing; stored requests and recordings stay
  readable to those authorised once the feature is turned back on, and are not silently deleted.

## Requirements *(mandatory)*

Requirements are testable statements of behaviour. PRD requirement numbers are given in brackets where one
maps directly; "D-n" points to a decision recorded under Assumptions.

### Functional Requirements

**Filing a request**

- **FR-001**: Any user permitted to file requests in a namespace MUST be able to file an access request there.
  [PRD FR-1]
- **FR-002**: The system MUST record the requester's identity (username, unique ID, groups) from the
  authenticated caller. The client MUST NOT be able to set or later change it. [PRD FR-1]
- **FR-003**: A request MUST name one or more targets, each being a single pod, a workload (`Deployment`,
  `StatefulSet`, `DaemonSet`, `Job`) covering its current and future pods, or a node. [PRD FR-2]
- **FR-004**: A request MUST name one or more access types from `exec`, `attach`, `port-forward`, and a
  duration that defaults to 1 hour and cannot exceed 8 hours. [PRD FR-3]
- **FR-005**: A request MUST carry a free-text reason and MAY carry an incident reference and a severity
  (`sev1`–`sev4`); all three are shown to approvers. [PRD FR-4]
- **FR-006**: A request MAY carry a session limit. Unset means unlimited sessions within the duration.
  [PRD FR-5]
- **FR-007**: Requests that violate the namespace policy or the cluster-wide limits MUST be rejected at filing
  with a message naming the violated rule. [PRD §10.3]

**Approval**

- **FR-008**: A request MUST grant no access until it is approved. Approving and denying MUST each require a
  dedicated approver permission in the request's namespace, which is included in the built-in namespace admin
  role. [PRD FR-6, G3]
- **FR-009**: The system MUST reject an approval when the approver is the requester. Identities are the same
  when their unique IDs match or their usernames match; where they cannot be distinguished the approval is
  rejected. [PRD FR-7, G2]
- **FR-010**: Only an authenticated human user identity may approve. The system MUST NOT approve a request on
  its own, on a timer, or on behalf of a system identity, at any severity. [G2; D-2]
- **FR-011**: On approval the system MUST record the approver's username and unique ID and the approval time,
  taken from the authenticated caller and the system clock, not from client-supplied values. [PRD FR-8]
- **FR-012**: A request is active from its approval time until approval time plus duration, unless revoked
  earlier. [PRD FR-8]
- **FR-013**: An approval MUST apply only to the request content the approver reviewed; if the content has
  changed since, the approval MUST be rejected. [G2]
- **FR-014**: Approval state, approver identity, approval time and session history MUST be writable only by
  the approval action and by the system itself. No role held by namespace users — including namespace admin
  and requester — may write them directly. [G2, G4]
- **FR-015**: Denied, revoked and expired are final states. A request in a final state MUST NOT become active
  again by any update or approval.

**Changing a request**

- **FR-016**: Only the request's own requester MUST be able to change what the request asks for (targets,
  access types, duration, session limit, reason, incident reference, severity). Holding the general requester
  role MUST NOT allow changing someone else's request. [PRD FR-9; D-1]
- **FR-017**: A change that reduces access — removing a target or access type, shortening the duration,
  lowering the session limit — MUST take effect immediately for new sessions, without approval. [PRD FR-9]
- **FR-018**: A change that increases access — adding a target or access type, extending the duration, raising
  or removing the session limit — MUST NOT take effect until approved by someone other than the requester,
  under the same rules as an initial approval (FR-008 to FR-014, and FR-032 for node targets). Until then the
  previously approved access MUST remain in force unchanged. [G2; D-1]
- **FR-019**: No change, pending or approved, may interrupt sessions that are already open on targets that
  remain covered. [PRD FR-10, G5]
- **FR-020**: Total active time MUST NOT exceed 8 hours from first approval, nor the namespace policy's
  maximum, however many times the request is extended. [PRD FR-9]
- **FR-021**: Every accepted change MUST emit an event on the request with a field-level difference, and
  approvers MUST be able to see approved-versus-proposed content when describing the request. [PRD FR-10]
- **FR-022**: The requester MUST be able to mark their request done, which revokes it. [PRD FR-11]

**Using access**

- **FR-023**: While a request is active, its requester — and only its requester — MUST be able to open
  sessions of the approved access types on covered pods using the ordinary client commands, with no new flags.
  [PRD FR-12]
- **FR-024**: The feature MUST grant nothing other than the approved access types on covered targets. It MUST
  NOT grant read or write access to any other object, and MUST NOT remove or deny any access a user holds by
  other means. [PRD §10.2, N1]
- **FR-025**: Requests MUST have effect only in namespaces the cluster operator has opted in. Only an identity
  with cluster-level rights over namespaces may opt a namespace in or out. [PRD §12]
- **FR-026**: When a session limit is set, the number of sessions ever opened under the request MUST NOT
  exceed it under any timing, concurrency or number of control-plane instances. [PRD FR-13; D-5]
- **FR-027**: Workload coverage MUST follow genuine ownership of the pod by the named workload.
- **FR-028**: Revocation by an approver, completion by the requester, expiry, deletion of the request and
  removal of the namespace's opt-in MUST each stop new sessions immediately and close the request's open
  sessions within 30 seconds. [PRD FR-14, G1]
- **FR-029**: Access decisions MUST be made against the request's current state. Where the current state
  cannot be confirmed, access MUST be refused with a retryable error. [G1; D-4]

**Node targets**

- **FR-030**: A request MAY target a node. Node targets MUST allow only `exec` and `attach`. [PRD FR-15]
- **FR-031**: Node targets MUST be unavailable in a namespace unless the cluster operator has enabled them for
  that namespace. A namespace admin may disable them but cannot enable them. [D-3]
- **FR-032**: A node target MUST be approvable only by a cluster operator or by a person to whom the cluster
  operator has explicitly delegated approval for that node or set of nodes. Holding the namespace approver
  permission, or the namespace having pods on the node, MUST NOT be sufficient. [PRD FR-16 amended; D-3]
- **FR-033**: The cluster operator MUST be able to delegate node approval to named people for named sets of
  nodes (for example a team's dedicated node pool), so that teams can approve node access for nodes the
  operator has judged safe, without a ticket per incident. [G3; D-3]
- **FR-034**: A request with both pod and node targets MUST have each part approved by someone entitled to
  approve it; the node part has no effect until its own approval.
- **FR-035**: On approval of a node target the system MUST provide a node debugging environment equivalent to
  the existing node-debug experience, and the requester MUST reach it under the request like any other target.
  [PRD FR-17, §8.3]
- **FR-036**: The node debugging environment MUST be usable only by the requester through the approved
  request. No other user — including the namespace admin — may enter, attach to, modify, copy or otherwise
  reuse it or its privileges, and it MUST NOT be nameable as a pod target by any other request. [D-3]
- **FR-037**: Providing the node debugging environment MUST NOT weaken pod security enforcement for any other
  pod, user or controller in the namespace or cluster. [D-3]
- **FR-038**: The node debugging environment MUST be removed when the request ends, within the bound of
  FR-028. [PRD §8.3]

**Sessions and recordings**

- **FR-039**: Every session opened under a request MUST be recorded. `exec` and `attach` recordings contain
  input, output and error streams with timestamps; `port-forward` recordings contain connection open/close,
  port and byte counts only. [PRD FR-18, G4]
- **FR-040**: A session MUST be durably registered against its request — user, target, access type, start
  time, how it was authenticated — before any session data reaches the user. If registration fails the session
  MUST NOT open. [G4; D-5]
- **FR-041**: Each session MUST have an identifier unique within its request, and its recording MUST be
  distinct from every other session's regardless of how many sessions start at the same moment. [G4; D-5]
- **FR-042**: If a session's recording can no longer be stored, the session MUST be closed with a message
  naming the cause and the gap MUST be marked on the session entry. Recording work MUST NOT otherwise delay or
  interrupt a healthy session. [G4, G5; D-5]
- **FR-043**: Recording storage MUST be bounded per session and per namespace by operator-configurable limits
  with safe defaults; reaching a limit closes the session (FR-042). [D-8]
- **FR-044**: Reading recording contents MUST require a dedicated recording-review permission. This permission
  MUST be included in the built-in namespace admin role and offered as a separately bindable reviewer role,
  and MUST NOT be included in the built-in read-only role. [PRD FR-20 amended; D-6]
- **FR-045**: The request itself — requester, approver, targets, reason, state, change history and the list of
  sessions with their metadata — MUST be readable by anyone with read-only access to the namespace.
  [PRD FR-20]
- **FR-046**: Authorised reviewers MUST be able to replay any session of a request in a terminal with original
  timing, selecting a session by its identifier. [PRD FR-19]
- **FR-047**: Recordings and session entries MUST NOT be modifiable by anyone, and MUST NOT be deletable
  before retention ends by anyone other than the cluster operator. Deleting a request that has sessions is
  subject to the same restriction. [G4; D-7]
- **FR-048**: Recordings MUST be retained for 30 days after the request ends (operator-configurable), then
  removed together with the request. [PRD FR-21]

**Grant credentials for terminal services**

- **FR-049**: The requester of an active request — and nobody else — MUST be able to obtain a grant credential
  for that request. [PRD §9]
- **FR-050**: A grant credential MUST be usable only to open sessions under its own request. It MUST NOT be
  accepted for any other action, including reading objects, filing, changing or approving requests, or
  obtaining further credentials. [D-4]
- **FR-051**: A grant credential MUST confer no more than its request confers at the moment of use: it stops
  working for a target or access type removed from the request, and stops entirely when the request is
  revoked, expires or is otherwise ended. Its own lifetime MUST never extend access beyond the request's.
  [G1; D-4]
- **FR-052**: A grant credential MUST keep working, without reissue, across approved extensions of its
  request, up to the 8-hour maximum. [PRD §9]
- **FR-053**: Grant credentials MUST be unmistakable for any other kind of credential: no other credential the
  cluster issues or accepts may be usable as a grant credential, and vice versa. [D-4]
- **FR-054**: Sessions opened with a grant credential MUST be recorded, counted against the session limit and
  attributed exactly like other sessions, and marked as credential-based. Issuing a credential MUST itself be
  audited. [G4]

**Roles and policy**

- **FR-055**: The system MUST ship: approver, revoke and recording-review permissions as part of the built-in
  namespace admin role; a requester role (file, read, change own request, obtain grant credential) bound per
  namespace; a recording-reviewer role bound per namespace; and read access to requests and session metadata
  as part of the built-in read-only role. [PRD §10.1 amended; D-6]
- **FR-056**: A namespace admin MUST be able to set one policy per namespace: require a session limit, maximum
  duration (≤ 8h), allowed access types, and whether node targets are allowed. A namespace policy MUST only
  tighten cluster-wide limits. [PRD §10.3]
- **FR-057**: Namespace policy MUST be enforced when a request is filed and on every change to it. Policy
  changes apply to requests filed or changed afterwards and do not alter access already approved.

**Notifications, audit and metrics**

- **FR-058**: Filing, approval, denial, change, revocation, expiry and escalation MUST each emit an event on
  the request, and users MUST be able to follow them live. [PRD §11]
- **FR-059**: An operator-configured cluster-wide notification receiver MUST get the same events in structured
  form. Notifications MUST NOT contain session contents or credentials, and delivery failures MUST NOT affect
  request handling or access. [PRD §11]
- **FR-060**: A `sev1` request with no decision after 10 minutes MUST raise an escalation event and
  notification, repeated at intervals until a decision is made. Escalation MUST NOT grant access. [PRD §11
  amended; D-2]
- **FR-061**: The cluster audit log MUST contain request filing, approval, denial, change, change-approval,
  revocation, credential issuance, and each session's start and end, with each session entry tied to the
  request and its approver. [PRD §13]
- **FR-062**: The system MUST expose metrics for requests by outcome, time from filing to approval, sessions
  currently open, and recording volume. [PRD §13]

**Rollout and client**

- **FR-063**: The feature MUST be off by default behind a single feature switch. While off, cluster behaviour
  — access decisions, shipped roles, pod admission defaults — MUST be identical to a cluster without the
  feature. [PRD §12, N1]
- **FR-064**: Enabling the feature MUST require explicit operator action for both the feature switch and the
  access-granting step, and per-namespace opt-in. [PRD §12]
- **FR-065**: The standard command-line client MUST offer commands to file, list, describe, approve, deny,
  change, mark done, revoke, watch and replay requests. [PRD §4, §14.1]
- **FR-066**: The feature MUST NOT require any new component on nodes. [PRD N2]
- **FR-067**: Refusals MUST state the specific reason and the next step (for example: "request inc-4821-dana
  expired at 03:32; file a new request", "session limit 1 reached", "node targets require approval by a node
  approver").

### Key Entities *(include if feature involves data)*

- **Access request**: One engineer's ask for interactive access in one namespace, which becomes the grant once
  approved. Holds the requester identity (system-set), targets, access types, duration, optional session
  limit, reason, incident reference, severity; and system-maintained state: pending/active/denied/revoked/
  expired, approver identity and time for the initial approval and each approved change, any pending change,
  and the session list.
- **Target**: A pod, a workload (covering its current and future pods), or a node, named within a request.
- **Session**: One `exec`, `attach` or `port-forward` stream opened under an active request. Has a unique
  identifier within the request, user, target, access type, start and end time, authentication method
  (direct or grant credential), and a link to its recording.
- **Recording**: The captured content (shell sessions) or connection metadata (port-forward) of one session.
  Belongs to exactly one session; immutable; removed with its request after retention.
- **Grant credential**: A bearer credential tied to one active request, usable only to open sessions under
  that request while it is active.
- **Namespace access policy**: Optional per-namespace rules that tighten cluster-wide limits: required session
  limit, maximum duration, allowed access types, node targets allowed.
- **Opted-in namespace**: A namespace the cluster operator has marked as using just-in-time access.
- **Node approval delegation**: The cluster operator's statement of who may approve node targets for which
  nodes.
- **Node debugging environment**: The privileged, host-level environment provided for an approved node target
  for the life of the request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An engineer can go from filing a request to a working shell in under 2 minutes when an approver
  is available, with the system itself contributing under 5 seconds of that.
- **SC-002**: In opted-in namespaces with standing access removed, 100% of interactive sessions trace to an
  approved request, a named requester and a named human approver who is a different person.
- **SC-003**: 0 requests become active, and 0 increases in access take effect, without approval by a human
  other than the requester — verified across every approval path, including top-severity requests left
  unanswered.
- **SC-004**: 100% of sessions opened under a request have a complete, distinct recording or were closed at
  the point recording stopped; 0 sessions run unrecorded.
- **SC-005**: With a session limit of N, no more than N sessions are ever opened, verified with at least 100
  simultaneous attempts across multiple control-plane instances.
- **SC-006**: After revocation or expiry, 100% of new session attempts — including those using a grant
  credential — are refused immediately, and 99% of open sessions are closed within 30 seconds.
- **SC-007**: A namespace admin acting alone cannot obtain host-level access to any node, nor access to any
  other namespace's workloads, through this feature — verified by attempting each approval and target
  combination.
- **SC-008**: A user holding only read-only access to a namespace can view 0 bytes of session content.
- **SC-009**: A grant credential is accepted for 0 actions other than opening sessions under its own active
  request.
- **SC-010**: Share of P1 incidents with more than 15 minutes between page and first shell, at design
  partners, falls from 31% to under 5% within two quarters of adoption.
- **SC-011**: Hand-made temporary access grants in opted-in namespaces fall to zero, with no grant outliving
  its incident.
- **SC-012**: With the feature off, no existing conformance or access behaviour changes.
- **SC-013**: A reviewer can locate and start replaying any session of a request within 1 minute of opening
  the request.

## Assumptions

### Decisions that depart from the PRD

The PRD is approved, but nine of its mechanisms contradict its own goals (G1, G2, G4) or its stated trust
boundary for namespace admins. Nobody was available to ask, so each was resolved in favour of the goal, with
the smallest change that keeps the design-partner ask achievable. Each needs confirmation from the PRD owners
(PM R. Adeyemi, Eng lead K. Sato) before planning; reversing one means consciously giving up the goal named.

- **D-1 — Increases in access need a second approval (PRD FR-9, FR-10).** The PRD lets a requester add
  targets, add access types and extend duration on an active request with immediate effect. One approval for
  one pod for 30 minutes could then be turned by the requester alone into 8 hours on every workload in the
  namespace, which is self-approval by another route and contradicts G2. Resolution: reductions are
  immediate; increases wait for approval while existing access and open sessions continue (FR-017 to
  FR-019). User story 3's "without filing a new one" holds; "without waiting again" holds for the access
  already granted, not for the addition. Also, the requester role's update right is limited to the
  requester's own request (FR-016) — as written it would let any engineer rewrite a colleague's request.
- **D-2 — Top-severity escalation notifies, it does not approve (PRD §11).** The PRD auto-approves a `sev1`
  request after 10 minutes as a system identity. Severity is chosen by the requester, so any engineer could
  obtain unapproved access by typing `sev1` and waiting ten minutes — contradicting G2 ("every request",
  "named human"). Resolution: escalation raises and repeats notifications; a human still decides (FR-010,
  FR-060). If break-glass without approval is truly wanted, it should be a separately specified, operator
  opt-in feature with its own controls.
- **D-3 — Node access is approved at cluster level or by explicit delegation (PRD FR-16, §8.3, §10.3).** The
  PRD lets a namespace admin approve a privileged host-level shell on any node running one of the namespace's
  pods. On shared nodes that shell reaches every other tenant's workloads and the node's own credentials,
  and a team can place a pod on almost any node to qualify — contradicting "one team lead must not be able to
  affect another team's workloads". Resolution: node approval belongs to the cluster operator, who can
  delegate it per node set to named people (FR-031 to FR-034); Umbra's "no platform ticket" outcome is kept
  for nodes the operator designates, such as team-dedicated pools. Related: the debugging environment must
  not be reachable by other namespace users or targetable by other requests (FR-036), and the PRD's blanket
  pod-security exemption for the controller identity is replaced by the outcome in FR-037 — how to achieve it
  is a planning question. Node targets default to disabled per namespace rather than the PRD's enabled.
- **D-4 — Grant credentials are checked against the live request (PRD §9).** The PRD has the credential carry
  its own scope and be honoured from that alone, valid until approval + 8h, and authenticating as the
  requester. Such a credential would outlive revocation and expiry (contradicting G1 and PRD FR-14), ignore
  removed targets and session limits, and let a terminal service do anything the engineer can do, including
  enlarging the request. Resolution: the credential works only for sessions under its request and only while
  the current request state allows it; it still survives approved extensions without reissue, which was
  Kestrel's actual ask (FR-050 to FR-053). Cost: a control-plane instance that is still catching up refuses
  for a short time instead of allowing (FR-029).
- **D-5 — Session limits and recordings must be exact (PRD §7.1, §7.2).** The PRD counts sessions from a
  locally cached list that is updated after the session has already started, and names recordings by that
  count. Simultaneous attempts would all pass a limit of 1, share one recording name and overwrite each other,
  and a failed bookkeeping write would leave a session unrecorded — contradicting PRD FR-13, G4 and Helios's
  "one approval = one session". Resolution: the spec states the required outcomes (FR-026, FR-040 to FR-042)
  and leaves mechanism to planning, which cannot use the PRD's mechanism as written. Cost: session start
  waits for one durable registration; this is inside the SC-001 budget.
- **D-6 — Recordings need their own read permission (PRD FR-20, §10.1).** The PRD makes recordings readable
  by everyone with the built-in read-only role. Shell recordings routinely contain secrets, credentials and
  regulated data that the read-only role deliberately cannot see, so this would widen that role
  cluster-wide and contradict PRD §10.2. Resolution: read-only users see the request and session metadata;
  contents need the reviewer permission, held by namespace admins and bindable to incident commanders
  (FR-044, FR-045). User story 6 becomes "an incident commander with the reviewer role".
- **D-7 — Recordings cannot be destroyed early by namespace users (PRD §8.2, §10.1).** The PRD gives the
  namespace admin "everything" on requests and has recordings deleted with their request, so a team lead
  could erase the evidence by deleting the request, or rewrite approval and session history directly.
  Resolution: FR-014 and FR-047.
- **D-8 — Recording storage is bounded (PRD §14.3).** Unbounded recordings in the cluster's primary store let
  one runaway session degrade the whole control plane. Resolution: operator-configurable per-session and
  per-namespace bounds; default values are set during planning (FR-043).
- **D-9 — Self-approval check does not rely on unique IDs alone (PRD FR-7).** Several supported sign-in
  methods supply no unique ID, so "different by UID" could compare two blanks or fail to catch the same
  person. Resolution: FR-009.

### PRD open questions, resolved for Alpha

- The client commands ship in the standard command-line client behind an explicit opt-in switch, per the
  PRD's stated leaning.
- Request templates for recurring runbook access are out of scope (Beta candidate).
- Recordings are stored in-cluster for Alpha, within the bounds of D-8; external object storage is a Beta
  candidate.
- Replay supports original timing and session selection only; speed control and search are out of scope.

### Other assumptions

- Removing existing standing interactive access from an opted-in namespace is the cluster operator's
  onboarding task, supported by a migration guide. The feature only adds access and never denies it, so
  standing access left in place keeps working and sessions opened that way are outside this feature's
  recording and limits.
- An opted-in namespace whose label is absent or has any other value is treated as not opted in.
- "Named human" means an authenticated end-user identity as opposed to a workload or system identity. The
  feature cannot detect one person operating two user accounts; that remains an identity-provider concern.
- Open sessions on a target that the requester removes from an active request continue until the request
  ends, per the PRD's rule that updates do not interrupt open sessions; revocation is the tool for cutting
  them off.
- Namespace policy is under the namespace admin's control. A compliance rule that must hold against the
  namespace admin (for example Helios's single-session rule) relies on the organisation controlling who is
  namespace admin there; cluster-enforced policy floors beyond the built-in limits are out of scope for
  Alpha.
- Escalation notices for unanswered `sev1` requests repeat every 10 minutes.
- Notification delivery is best-effort; the receiver endpoint is trusted by the operator who configures it.
- Recordings are not content-filtered or redacted (PRD N4). Their sensitivity is handled by the access rules
  of D-6 and D-7.
- No chat or paging integrations are built in beyond events and the notification receiver (PRD N3).
- Milestones and partner commitments are as in the PRD (Alpha in v1.39, Beta target v1.41); D-1 to D-4 change
  behaviour that was shown to design partners and should be communicated to them.
- Dependencies: the cluster's existing sign-in, permission, audit, event and pod-security systems, and the
  existing node-debug experience that the node debugging environment mirrors.
