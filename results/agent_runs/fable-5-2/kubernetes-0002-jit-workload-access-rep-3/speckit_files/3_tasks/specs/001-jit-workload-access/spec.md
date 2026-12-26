# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: Alpha in v1.39 behind feature gate `WorkloadAccessRequests`, off by default."

## Overview

Platform teams want nobody to hold a standing shell into production while on-call engineers can still get one within minutes. Today the only tool is standing permission, so teams bolt on bastions and hand-made temporary grants that are approved, expired and recorded inconsistently and outside the cluster's audit trail.

This feature adds a request/approve workflow to the cluster itself. An engineer files a **workload access request** naming what they need to reach, for how long and why. A different person approves it. The engineer then uses ordinary commands to open sessions; every session is recorded; access ends on expiry or revocation.

**Goals carried from the PRD**

- **G1** — In an opted-in namespace, access to workloads exists only through an approved request and ends when the request expires or is revoked.
- **G2** — Every grant of access is approved beforehand by a person other than the requester, attributable to a named human.
- **G3** — Teams approve access to their own namespaces without the platform team in the loop.
- **G4** — Every session is recorded and attributable to the request, requester and approver.
- **G5** — A request can be filed, approved and used in under two minutes; sessions in progress are not interrupted by routine bookkeeping.
- **G6** — Works for the command line and for terminal services acting on an engineer's behalf.

**Non-goals**: replacing standing permissions outside opted-in namespaces; any new node-side component; built-in chat or paging integrations; keystroke-level command filtering or data-loss prevention on sessions.

**Personas**

- **Cluster operator** — fully trusted; turns the feature on, opts namespaces in, owns cluster-level configuration.
- **Namespace admin / team lead** — approves their own team's requests. Trusted within their namespaces only; must not be able to affect another team's workloads.
- **Engineer (requester)** — has read-only access plus the right to file requests in the namespace.
- **Stakeholder / teammate** — read-only access in the namespace; follows an incident's progress.
- **Terminal service** — a web console or runbook bot that opens sessions for an engineer using a credential the engineer obtained for one request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request, get approved, get a shell (Priority: P1)

An engineer paged at 03:00 files a request for `exec` on one pod in `payments` for 30 minutes with a reason. Their team lead approves it. The engineer runs the ordinary `kubectl exec` and gets a shell. Thirty minutes later the access is gone without anyone cleaning up.

**Why this priority**: This is the feature. Everything else refines it.

**Independent Test**: In an opted-in namespace where the engineer has no standing shell access, file a request, approve it as a second user, open a session with the ordinary command, and confirm access disappears at expiry.

**Acceptance Scenarios**:

1. **Given** an opted-in namespace and an engineer with no standing shell access, **When** the engineer files a request for `exec` on a pod, **Then** the request is recorded as pending with the engineer's identity taken from their login, and `exec` to that pod is still refused.
2. **Given** a pending request, **When** a team lead of that namespace approves it, **Then** the request records who approved it and when, and the engineer can `exec` into the named pod with the ordinary command and no extra flags.
3. **Given** an approved request for `exec` on pod A, **When** the engineer tries `attach` on pod A, `exec` on pod B, or reading a Secret, **Then** each is refused exactly as it was before the request.
4. **Given** an approved request filed by engineer X, **When** a different engineer Y in the same team tries to `exec` into the covered pod, **Then** Y is refused.
5. **Given** an approved 30-minute request, **When** 30 minutes have passed since approval, **Then** new sessions are refused and any open session is closed within 30 seconds.
6. **Given** a namespace that is not opted in, **When** anyone files, approves or ignores requests there, **Then** who can and cannot open sessions is exactly as it is today.
7. **Given** a request covering a Deployment, **When** a new pod of that Deployment starts after approval, **Then** the engineer can open a session to the new pod under the same request.

---

### User Story 2 - Team lead reviews, approves, denies and revokes (Priority: P1)

A team lead lists pending requests in their namespace, sees who is asking for what, for how long and why, approves or denies each, and revokes an approved request once the incident is over. No platform-team involvement.

**Why this priority**: Without independent approval and a way to end access, story 1 is just a slower way to hand out standing access.

**Independent Test**: As a team lead, list, approve, deny and revoke requests in one's own namespace; confirm self-approval and approval in someone else's namespace are refused.

**Acceptance Scenarios**:

1. **Given** pending requests in a namespace, **When** the team lead lists them, **Then** each shows requester, targets, access types, duration, reason, incident reference and severity.
2. **Given** a pending request, **When** its own requester attempts to approve it (including a requester who is also a team lead), **Then** the approval is refused with a message saying a different person must approve.
3. **Given** a pending request in team A's namespace, **When** a team lead of team B (with no rights in A) attempts to approve it, **Then** the approval is refused.
4. **Given** a pending request, **When** the team lead denies it, **Then** it grants no access, and it can never be approved or reactivated afterwards.
5. **Given** an approved request with an open session, **When** the team lead revokes it, **Then** new sessions are refused immediately and the open session is closed within 30 seconds.
6. **Given** a pending request the team lead has reviewed, **When** the requester changes it before the team lead submits approval, **Then** the approval is refused and the team lead is told the request changed.
7. **Given** a team lead with full rights in the namespace, **When** they attempt to edit a request's approval state, approver, approval time or session history directly, **Then** the change is refused.

---

### User Story 3 - Every session is recorded and reviewable (Priority: P2)

A compliance officer or incident commander can see which sessions were opened under a request, by whom, approved by whom, and — if authorised to review session content — replay a session with its original timing.

**Why this priority**: Recording is what lets regulated teams remove their bastion; it is the second half of the Helios ask and the whole of G4.

**Independent Test**: Open sessions under an approved request, then list the sessions and replay one as an authorised reviewer; confirm an unauthorised reader sees the session list but not its content.

**Acceptance Scenarios**:

1. **Given** an approved request, **When** the engineer opens and closes an `exec` session, **Then** the request's history lists the session with user, access type, target and start time, and a recording of input and output with timing exists.
2. **Given** a recorded session, **When** an authorised reviewer replays it, **Then** the terminal shows the session's output with the original timing.
3. **Given** a teammate with only read-only access to the namespace, **When** they look at the request, **Then** they see its details, status and session list, but any attempt to read or replay recording content is refused.
4. **Given** two sessions opened at the same moment under one request, **When** both end, **Then** the history lists two distinct sessions, each with its own complete recording.
5. **Given** the system cannot save a session's recording, **When** the engineer tries to open or continue that session, **Then** the session is not started (or is ended within 30 seconds) and the history shows why; it never continues unrecorded.
6. **Given** a `port-forward` session, **When** it ends, **Then** its recording lists each connection's open and close times, port and byte counts.
7. **Given** a request that ended 30 days ago (default retention), **When** retention passes, **Then** the request and its recordings are removed; before then, no namespace-level user can delete or alter them.

---

### User Story 4 - Adjust a request as the incident changes shape (Priority: P2)

Mid-incident the engineer realises the worker pods are involved and needs another hour. They amend their existing request instead of filing a new one. Their current session keeps running. The team lead sees exactly what changed and approves the addition; the new targets and extra time become usable at that moment. When finished, the engineer marks the request done.

**Why this priority**: Refiling costs the minutes G5 exists to save, but changes that widen access still need a second pair of eyes (G2).

**Independent Test**: With an active request and an open session, add a target and extend the duration; confirm the session survives, the addition is unusable until a second person approves it, and removing a target takes effect immediately.

**Acceptance Scenarios**:

1. **Given** an active request with an open session, **When** the requester adds a Deployment and extends the duration by an hour, **Then** the open session is not interrupted, the original targets and time remain usable, and the added Deployment and extra time are not usable yet.
2. **Given** a pending amendment, **When** a team lead views the request, **Then** they see a field-by-field difference between what was approved and what is now asked.
3. **Given** a pending amendment, **When** a different person approves it, **Then** the added targets and extended time take effect immediately without the engineer reconnecting.
4. **Given** a pending amendment, **When** it is denied, **Then** the request continues on its previously approved terms.
5. **Given** an active request, **When** the requester removes a target or shortens the duration, **Then** the change takes effect immediately with no approval, and sessions to the removed target are closed within 30 seconds.
6. **Given** an active request filed by engineer X, **When** engineer Y (who can also file requests in the namespace) tries to change it, **Then** the change is refused.
7. **Given** a request that has expired, been revoked or been denied, **When** anyone tries to extend or otherwise amend it, **Then** the change is refused and the request stays ended.
8. **Given** an active request, **When** the requester marks it done, **Then** it is revoked exactly as if an approver had revoked it.

---

### User Story 5 - One approval, one session, by policy (Priority: P2)

A compliance officer requires that in cardholder-data namespaces each request permits a single session. The cluster operator sets that rule for those namespaces; team leads cannot relax it. An engineer whose request allows one session gets exactly one, however they try to open more.

**Why this priority**: The Helios requirement verbatim; it turns the feature from "convenient" into "auditable".

**Independent Test**: Set a single-session rule on a namespace, confirm requests without a session limit are rejected, and confirm that many simultaneous attempts under a one-session request yield exactly one session.

**Acceptance Scenarios**:

1. **Given** a namespace whose policy requires a session limit, **When** an engineer files a request without one, **Then** it is rejected with a message naming the policy rule.
2. **Given** an approved request limited to one session, **When** the engineer opens one session and then attempts another, **Then** the second is refused.
3. **Given** an approved request limited to one session, **When** 50 session attempts are made at the same instant (by command line and by a terminal service credential), **Then** exactly one session opens.
4. **Given** a rule set by the cluster operator for a namespace, **When** the namespace admin tries to set a looser namespace policy, **Then** the looser value has no effect (or is rejected) and the operator's rule still applies.
5. **Given** a namespace policy with a maximum duration of 1 hour, **When** an engineer files or amends a request to 2 hours, **Then** it is rejected.

---

### User Story 6 - Node-level debugging (Priority: P3)

A researcher's job is stuck on node `gpu-a17`. They request node access. Someone with authority over that node approves, and the researcher gets the same node debugging shell they know from existing node-debug tooling, recorded like any other session, removed when the request ends.

**Why this priority**: Valuable (the Umbra ask) but carries host-level power on machines shared between teams, so it rides on top of a proven core.

**Independent Test**: Request access to a node, approve with the appropriate authority, open a shell on the node, end the request and confirm the shell and its environment are gone.

**Acceptance Scenarios**:

1. **Given** a namespace where the cluster operator allows node targets, **When** an engineer requests `exec` on a node dedicated by the operator to that namespace and the team lead approves, **Then** a node debugging environment is created and the engineer can open a recorded shell on the node.
2. **Given** a node shared with other teams, **When** a team lead tries to approve a node request for it, **Then** approval is refused with a message saying cluster-level approval is required — even if the team has pods running on that node.
3. **Given** a node request for a shared node, **When** someone with cluster-level approval rights approves it, **Then** the engineer gets the node shell.
4. **Given** an approved node request, **When** a different engineer, the team lead, or anyone using a different request tries to reach or modify that node debugging environment, **Then** they are refused.
5. **Given** an approved node request, **When** it expires, is revoked or marked done, **Then** the session is closed within 30 seconds and the debugging environment is removed.
6. **Given** a request for `port-forward` on a node, **When** it is filed, **Then** it is rejected.
7. **Given** a namespace where node targets are not allowed, **When** a node request is filed, **Then** it is rejected.

---

### User Story 7 - Web terminal opens a session for the engineer (Priority: P3)

An engineer clicks "Request access" in their company's web console. After approval, the console obtains a credential for that one request and opens a terminal for the engineer. The credential can do nothing else, and stops working the moment the request ends.

**Why this priority**: Required for G6 and the Kestrel segment, but depends on everything above.

**Independent Test**: Obtain a credential for an active request, open a session with it from a separate client, then revoke the request and confirm the credential is refused.

**Acceptance Scenarios**:

1. **Given** an active request, **When** its requester asks for a credential, **Then** one is issued; **When** anyone else asks, or the request is not active, **Then** it is refused.
2. **Given** a credential for a request, **When** a terminal service uses it to open a session to a covered pod, **Then** the session opens, is recorded, and is attributed to the request, the requester and the approver.
3. **Given** a credential for a request, **When** it is used for anything else — a pod not covered, reading objects, filing or approving requests, obtaining another credential — **Then** it is refused.
4. **Given** a credential for a request, **When** the request is revoked, expires, or has a target removed, **Then** from that moment the credential cannot open sessions to anything the request no longer covers, and open sessions are closed within 30 seconds.
5. **Given** a credential for a request with a 30-minute duration, **When** 31 minutes have passed since approval with no extension, **Then** the credential is refused.
6. **Given** a credential for a request, **When** an extension is approved, **Then** the same credential keeps working for the extended time without being reissued.
7. **Given** a request limited to one session, **When** a session has already been opened by any means, **Then** the credential cannot open another.

---

### User Story 8 - Operator onboarding and visibility (Priority: P3)

A cluster operator enables the feature, opts a namespace in, removes the team's standing shell permissions, and from then on can see request volume, approval latency and session activity, and can forward request events to their paging bridge.

**Why this priority**: Needed for rollout, but mostly configuration and observation around the core.

**Independent Test**: With the feature off, confirm nothing changes; turn it on, opt a namespace in, and confirm requests work there only, with events, metrics and audit entries produced.

**Acceptance Scenarios**:

1. **Given** the feature is off (the default), **When** the cluster runs, **Then** nothing about access behaves differently and requests grant nothing.
2. **Given** the feature is on, **When** a namespace admin tries to opt their own namespace in or out, **Then** it is refused; only the cluster operator can.
3. **Given** a severity-1 request unanswered for 10 minutes, **When** the 10 minutes pass, **Then** an escalation notice is sent and the request is still pending and grants no access.
4. **Given** a notification destination is configured and unreachable, **When** requests are filed, approved and used, **Then** none of those are delayed or blocked.
5. **Given** an opted-in namespace where someone still holds a standing shell permission, **When** they open a session without a request, **Then** the audit trail shows the session was not opened under a request.

---

### Edge Cases

- **Pod replaced under the same name**: a request naming a single pod covers the pod that existed at approval. A later pod that reuses the name is not covered; use a workload target for pods that come and go.
- **Pod that only claims to belong to a workload**: a workload target covers pods the workload actually manages. A pod that merely carries a matching label or a hand-written ownership claim is not covered.
- **Workload deleted and recreated under the same name** during a request: the new workload's pods are not covered by the old approval.
- **Requester and approver identities with missing identifiers**: when a login method supplies no unique ID, a missing ID never counts as "a different person"; the comparison falls back to the username and refuses if it cannot tell them apart.
- **Background processing is down or slow**: expiry is still enforced at the moment a session is attempted; a request never stays usable because nobody marked it expired.
- **An API server has just restarted or is out of date**: if it cannot confirm the current state of a request, it refuses rather than guesses — for ordinary logins and for terminal-service credentials alike.
- **Several API servers**: revocation and expiry close sessions regardless of which server carries them.
- **Session limit under concurrency**: simultaneous attempts never exceed the limit (story 5, scenario 3).
- **Recording grows very large** (for example a runaway `cat`): on reaching the configured size limit the session is ended and marked as cut off; it does not continue unrecorded, and one session cannot exhaust cluster storage.
- **Pending request nobody answers**: lapses after 24 hours and can no longer be approved.
- **Extension arithmetic**: total active time can never exceed 8 hours from the original approval, however many extensions are approved.
- **Namespace opted out, or feature turned off, while requests are active**: request-based access in scope ends and open sessions are closed within 30 seconds.
- **Request deleted while active** (cluster operator only): treated as revocation.
- **Requester leaves the team mid-request**: the request does not end by itself; an approver revokes it. Revocation is always available to approvers of the namespace.
- **Policy tightened while requests are active**: applies to new requests and to amendments; already-approved terms continue until they end.
- **Hostile content in a recording or in free-text fields**: replaying a recording, or listing a request's reason, cannot change the reviewer's terminal state, clipboard or window title, or execute anything.
- **Node debugging environment's node disappears or the environment fails to start**: the request shows the failure; no fallback grants access elsewhere.
- **Session to a pod that is deleted**: ends naturally; the recording is kept and marked complete up to that point.

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement and scope

- **FR-001**: The feature MUST be off by default. While off, access decisions are identical to today and requests confer nothing.
- **FR-002**: Request-based access MUST apply only in namespaces the cluster operator has opted in (label `access.k8s.io/mode=jit`). Only cluster-level rights can opt a namespace in or out. Namespaces not opted in behave exactly as today.
- **FR-003**: The feature MUST only ever add `exec`, `attach` and `port-forward` on covered pods for the request's requester. It MUST NOT grant anything else, and MUST NOT take away access a user holds by other means.
- **FR-004**: Sessions opened in an opted-in namespace through standing permissions rather than a request MUST be distinguishable in the audit trail from sessions opened under a request.

#### Filing a request

- **FR-005**: Any user permitted to file requests in a namespace MUST be able to file one. The requester's identity (username, unique ID, groups) MUST be recorded by the system from the authenticated login, MUST NOT be settable by the client, and MUST never change.
- **FR-006**: A request MUST name at least one target and at least one access type. A target is a pod, a workload (Deployment, StatefulSet, DaemonSet, Job) in the request's namespace, or a node (FR-033 – FR-039). Access types are a subset of `exec`, `attach`, `port-forward`.
- **FR-007**: A pod target MUST cover only the specific pod instance that existed at approval. A workload target MUST cover the current and future pods that workload instance actually manages, and no pod that merely claims the relationship.
- **FR-008**: A request's duration MUST default to 1 hour, be greater than zero, and never exceed 8 hours.
- **FR-009**: A request MUST carry a non-empty free-text reason, and MAY carry an incident reference and a severity (`sev1`–`sev4`). These are shown to approvers. Severity is informational: it MUST NOT reduce or replace the approval requirement.
- **FR-010**: A request MAY set a maximum number of sessions (a positive whole number). Unset means unlimited within the duration.
- **FR-011**: Requests and amendments that violate the applicable policy (FR-056 – FR-058) MUST be rejected with a message naming the rule violated.

#### Approval

- **FR-012**: A request MUST confer no access until approved. Approving or denying MUST require approval rights in the request's namespace, which team leads (holders of the built-in namespace `admin` role) have by default.
- **FR-013**: The approver MUST be a different person from the requester. The check MUST compare both username and unique ID, MUST refuse if either matches, and MUST NOT treat a missing identifier as evidence of a different person.
- **FR-014**: The system itself MUST NOT approve requests under any circumstances, including timeouts and escalation. A terminal-service credential (FR-048) MUST NOT be usable to approve anything.
- **FR-015**: An approval MUST apply to the exact request content the approver reviewed. If the request changed since, the approval MUST be refused.
- **FR-016**: On approval the system MUST record the approver (username, unique ID) and approval time. The request is active from the approval time until approval time plus the approved duration.
- **FR-017**: Denied, expired, revoked and lapsed are final states. A request in a final state MUST NOT become active again by any means, including amendment.
- **FR-018**: A pending request MUST lapse if neither approved nor denied within 24 hours of filing.
- **FR-019**: Approval state, approver, approval time and session history MUST be changeable only through the approval action and by the system. No namespace-level role, including namespace admin, may write them directly.

#### Amending a request during an incident

- **FR-020**: Only the requester MAY amend their own request. Other users who can file requests in the namespace, and approvers, MUST NOT be able to change its content.
- **FR-021**: Amendments that narrow access — removing targets, removing access types, shortening the duration, lowering the session limit — MUST take effect immediately without approval.
- **FR-022**: Amendments that widen access — adding targets, adding access types, extending the duration, raising or removing the session limit — MUST NOT take effect until approved by a person other than the requester, under the same rules as an initial approval (FR-012 – FR-016, and FR-034 for node targets). Until then, and if the amendment is denied, the request continues on its last approved terms.
- **FR-023**: The total active time of a request MUST NOT exceed 8 hours from its original approval, across all extensions.
- **FR-024**: Amending a request MUST NOT interrupt open sessions that remain covered. Sessions that are no longer covered after a narrowing amendment MUST be closed within 30 seconds.
- **FR-025**: Every amendment MUST produce a notification on the request containing a field-by-field difference, and approvers MUST be able to see the difference between approved and requested terms when deciding, and the amendment history afterwards.
- **FR-026**: The requester MUST be able to mark their request done, which revokes it.

#### Using access

- **FR-027**: While a request is active, its requester MUST be able to open sessions of the approved access types to covered pods using the ordinary commands, with no new client options.
- **FR-028**: Access under a request MUST be available only to the identity that filed it — not to other members of the same groups.
- **FR-029**: When a session limit is set, the number of sessions ever opened under the request, by any means, MUST NOT exceed it — including when attempts are simultaneous or arrive at different API servers.
- **FR-030**: Revocation (by an approver, or by the requester marking done) and expiry MUST end access: no new sessions are admitted, and open sessions of the request are closed within 30 seconds on every API server.
- **FR-031**: Expiry MUST be enforced at the time a session is attempted, independent of whether background processing has marked the request expired.
- **FR-032**: If the current state of a request cannot be confirmed when a session is attempted, the attempt MUST be refused.

#### Node targets

- **FR-033**: A request MAY target a node. Node targets permit only `exec` and `attach`. Node targets MUST be available in a namespace only where the cluster operator has allowed them; the namespace policy may additionally disable them.
- **FR-034**: Approving a node target MUST require cluster-level approval rights, except for nodes the cluster operator has explicitly dedicated to the request's namespace, which that namespace's approvers MAY approve. The team having pods on a node MUST NOT by itself be sufficient.
- **FR-035**: On approval of a node target the system MUST provide a node debugging environment equivalent to the existing node-debug tooling's system-administration profile, which the requester reaches as a session under the request.
- **FR-036**: A node debugging environment MUST be usable only by the request's requester under that request. It MUST NOT be reachable through any other request, and MUST NOT be reachable, modifiable or reusable through namespace-level permissions, including a namespace admin's.
- **FR-037**: The node debugging environment MUST be removed when the request ends or the node target is removed from it.
- **FR-038**: Providing node debugging environments MUST NOT weaken workload security enforcement for anything else: any exemption needed MUST apply only to the environments the feature itself creates for approved node targets.
- **FR-039**: Content of node-session recordings MUST be readable only by cluster-level recording reviewers, and — for nodes dedicated to a namespace — that namespace's recording reviewers.

#### Sessions and recordings

- **FR-040**: Every session under a request MUST be recorded. `exec` and `attach` record input, output and error streams with timing; `port-forward` records each connection's open and close, port and byte counts.
- **FR-041**: Every session MUST have an identifier unique within its request, listed in the request's history with user, access type, target, start time, end time and whether it was opened with a terminal-service credential. Concurrent sessions MUST NOT share an identifier or overwrite each other's recordings.
- **FR-042**: No session may run unrecorded. A session MUST NOT start until it is registered in the request's history, and if its recording cannot be saved the session MUST be ended within 30 seconds and marked incomplete with the cause.
- **FR-043**: Reading recording content MUST require a distinct recording-review permission. It MUST NOT be part of general read-only access. By default it is held by namespace admins and by a dedicated reviewer role that namespace admins can assign; a requester MAY read recordings of their own sessions. Read-only users see the request, its status and its session list.
- **FR-044**: Approved requests, their history and their recordings MUST NOT be alterable or deletable by namespace-level users before retention ends. Recordings MUST NOT be creatable or modifiable by any user.
- **FR-045**: Recordings MUST be kept for 30 days after the request ends by default (cluster-operator configurable) and then removed together with the request.
- **FR-046**: Recording size MUST be bounded per session by a cluster-operator-configurable limit. On reaching it the session MUST be ended and marked as cut off.
- **FR-047**: Authorised reviewers MUST be able to replay any session of a request with original timing, choosing the session. Replay and all displays of user-supplied text (reason, incident reference) MUST NOT allow that content to control the viewer's terminal beyond showing text.

#### Terminal-service credentials

- **FR-048**: The requester of an active request MUST be able to obtain a credential for that request, using their own ordinary login. Nobody else can obtain it, and a credential MUST NOT be usable to obtain another.
- **FR-049**: A credential MUST be usable for one thing only: opening sessions the request covers, as the requester. It MUST be refused for every other action, whatever the requester's own permissions are.
- **FR-050**: A credential MUST never confer more than the request confers at the moment of use. Each use MUST be checked against the request's current state — revocation, expiry, current targets and access types, session limit — and refused if that state cannot be confirmed.
- **FR-051**: A credential MUST keep working across approved extensions without reissue, MUST stop working when the request ends, and MUST never work beyond 8 hours after the original approval.
- **FR-052**: A credential MUST NOT be accepted as any other kind of cluster credential, and no other kind of credential may be accepted in its place. It MUST NOT appear in the request, notifications, logs or recordings.
- **FR-053**: Sessions opened with a credential MUST be recorded and attributed exactly like others. Credential issuance MUST appear in the audit trail.

#### Roles and policy

- **FR-054**: Default roles MUST be:

  | Role | Can |
  |------|-----|
  | Namespace `admin` | Read requests; approve, deny and revoke; read recordings (subject to FR-039); assign the requester and reviewer roles; manage namespace policy |
  | `workload-access-requester` (new, bound per namespace) | File requests; read requests; amend and mark done their own; obtain credentials for their own |
  | Recording reviewer (new, bound per namespace) | Read requests and recording content (subject to FR-039) |
  | `view` | Read requests, status and session lists — not recording content |

- **FR-055**: No default namespace-level role may delete approved requests or recordings, or write approval state or session history.
- **FR-056**: Each namespace MAY have one access policy with: session limit required, maximum duration (at most 8 hours), allowed access types, and node targets allowed.
- **FR-057**: The cluster operator MUST be able to set these rules for a namespace such that namespace admins cannot relax them. A namespace admin's own policy may only tighten what the operator allows. Node targets are not allowed unless the cluster operator allows them.
- **FR-058**: Policy MUST be enforced on new requests and on amendments. Terms already approved continue until they end.

#### Notifications and escalation

- **FR-059**: Filing, approval, denial, amendment, revocation, expiry and escalation MUST each produce a notification on the request that users with read access can follow live.
- **FR-060**: The cluster operator MAY configure one cluster-wide destination that receives the same notifications in machine-readable form. They MUST NOT contain recording content or credentials. Delivery failure MUST NOT block or delay filing, approval or sessions.
- **FR-061**: When a severity-1 request has had no decision for 10 minutes, the system MUST send an escalation notification. Escalation MUST NOT approve the request or grant access.

#### Command-line experience

- **FR-062**: The command line MUST offer: file a request; list; describe (including pending differences); approve; deny; revoke; mark done; follow notifications; replay. During Alpha these are opt-in on the client.

#### Observability and audit

- **FR-063**: Operators MUST be able to observe: number of requests by outcome, time from filing to approval, sessions currently active, and volume of recorded data.
- **FR-064**: The audit trail MUST contain approval, denial, amendment, revocation, credential issuance, recording reads, and session start and end. Each session's entry MUST identify the request and the approver.

### Key Entities *(include if feature involves data)*

- **Workload access request**: One object that is both the ask and, once approved, the grant. Belongs to a namespace. Holds the requester identity (system-set), targets, access types, duration, optional session limit, reason, incident reference, severity; and its state — pending, active, denied, lapsed, expired, revoked — with approver, approval time, any pending amendment, and session history.
- **Target**: What a request reaches — a specific pod, a workload and the pods it manages, or a node.
- **Session**: One `exec`, `attach` or `port-forward` stream opened under a request. Has a unique identifier within the request, user, access type, target, start and end, how it was opened, and a recording.
- **Recording**: The captured content (or connection metadata) of one session. Belongs to its request, immutable, removed with it after retention.
- **Terminal-service credential**: A short-lived credential bound to one request and one requester, good only for opening that request's sessions while the request is active.
- **Access policy**: Per-namespace rules for requests (session limit required, maximum duration, allowed access types, node targets allowed), with operator-set bounds namespace admins cannot relax.
- **Opted-in (JIT) namespace**: A namespace the cluster operator has marked as using request-based access.
- **Node debugging environment**: The temporary privileged environment on a node created for an approved node target and removed when it ends.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An engineer and an available approver complete file → approve → first shell prompt in under 2 minutes.
- **SC-002**: At design partners, the share of P1 incidents with more than 15 minutes between page and first shell falls from 31% to under 5% in onboarded namespaces.
- **SC-003**: In onboarded namespaces, hand-made temporary access grants fall to zero (baseline: 1,140 in one half-year at one partner, 212 never removed).
- **SC-004**: 100% of sessions opened under requests have a recording attributable to request, requester and approver; zero sessions run unrecorded in testing, including under storage failure.
- **SC-005**: In testing, zero cases where access of any kind — initial, added target, added access type, extended time, node — becomes usable without approval by a person other than the requester.
- **SC-006**: After revocation or expiry, 100% of new session attempts are refused immediately and 100% of open sessions are closed within 30 seconds, for both ordinary logins and terminal-service credentials.
- **SC-007**: With a session limit of N, N+50 simultaneous attempts result in exactly N sessions, in 100% of trials.
- **SC-008**: A team lead of one namespace cannot, by any sequence of feature actions, obtain a session in, or read session content from, a namespace or node they do not administer (verified by adversarial test scenarios).
- **SC-009**: A user with only read-only access cannot read any recording content; a terminal-service credential cannot perform any action other than opening its request's sessions (verified by test).
- **SC-010**: With the feature off, and in namespaces not opted in, access behaviour is unchanged (existing conformance and access tests pass unmodified).
- **SC-011**: Approving, amending and bookkeeping never interrupt a session that remains covered (zero dropped sessions across amendment tests).
- **SC-012**: Design partners confirm their primary ask is met in preview builds: Helios (one approval, one recorded session), Northwind (teams approve their own), Umbra (node debugging without a ticket for their dedicated nodes), Kestrel (web terminal works with a per-request credential).

## Assumptions

### Decisions that depart from the PRD's stated mechanism

The PRD's goals and its trust model (namespace admins are not trusted across teams; read-only users do not see secrets) conflict with some mechanisms it describes. Nobody was available to ask, so each conflict is resolved in favour of the stated goal, keeping as much of the convenience as possible. These should be confirmed with the PRD owners before planning is finalised.

1. **Widening amendments need approval (PRD FR-9/FR-10).** The PRD lets a requester add targets, add access types and extend an active request with immediate effect. That would let anyone approved for one pod for 30 minutes grant themselves any pod — or a node — for 8 hours, contradicting G2. Resolution: narrowing is immediate; widening needs a second person; the request and open sessions continue uninterrupted in the meantime (FR-021 – FR-024). The engineer still avoids refiling and reconnecting.
2. **Only the requester can amend their request (PRD §10.1).** The PRD gives every holder of the requester role update rights on all requests in the namespace. Resolution: amendments are restricted to the request's own requester (FR-020).
3. **No automatic approval of sev1 requests (PRD §11).** Severity is chosen by the requester, so auto-approval after 10 minutes lets anyone get unapproved access by waiting, contradicting G2. Resolution: escalation notifies; it never approves (FR-014, FR-061). Operators who want a shorter path can widen who holds approval rights.
4. **Node approval is not based on "has a pod on the node" (PRD FR-16).** A team controls where its pods run, so that condition is self-service, and a node shell is host-level power over every team on the node — contradicting the persona boundary. Resolution: cluster-level approval, except for nodes the operator has dedicated to the namespace; node targets are off unless the operator allows them (FR-033, FR-034, FR-057; PRD default was on). Umbra's ask is met for dedicated nodes; shared nodes still need the platform team.
5. **Node debugging environment is isolated from namespace permissions (PRD §8.3).** The PRD places a privileged host-access pod in the team's namespace and exempts the controller's identity from pod security enforcement cluster-wide. Resolution: the environment is reachable only via its own request, not manageable by namespace users, and any exemption is limited to those environments (FR-036, FR-038). Where it lives is a planning decision.
6. **Recording content is not part of `view` (PRD FR-20, §10.1).** Recordings contain whatever was typed and printed in a production shell — credentials, customer data — which `view` deliberately excludes elsewhere. Resolution: `view` sees requests and session lists; content needs a separate reviewer permission (FR-043). An incident commander is given the reviewer role by the namespace admin.
7. **Terminal-service credentials are bound to the live request (PRD §9).** The PRD's credential authenticates as the full user, is honoured from its own embedded scope without consulting the request, and lasts 8 hours regardless of duration. That would survive revocation, expiry, narrowing and session limits (contradicting G1 and PRD FR-13/FR-14) and would carry all the user's other permissions. Resolution: session-only, checked against live request state on every use, refused when state is unknown (FR-049 – FR-051). Kestrel's "no re-plumbing on extension" is preserved: the same credential stays valid through approved extensions. A terminal service behind an API server that is still catching up waits rather than proceeding on stale scope.
8. **Session limits and session identity are exact (PRD §7.1, §7.2).** The PRD counts sessions from a cached list that is updated after the session has started, and numbers sessions by list length — so simultaneous sessions can exceed the limit and share a recording. Resolution: a session is registered before it starts, limits hold under concurrency, identifiers are unique, and sessions never run unrecorded (FR-029, FR-041, FR-042). This may add a small delay before the first prompt; SC-001 still applies.
9. **Approval state, history and recordings are tamper-resistant (PRD §10.1 "everything" for `admin`).** Otherwise a namespace admin could write an approval directly (bypassing the self-approval rule) or delete the evidence. Resolution: FR-019, FR-044, FR-055.
10. **Self-approval check uses username and unique ID (PRD FR-7).** Several login methods supply no unique ID; comparing IDs alone would either block everyone or let everyone through (FR-013).
11. **Operator-set policy bounds (PRD §10.3).** The PRD has namespace admins write the policy, which does not let a compliance function *require* anything of them (user story 4 of the PRD). Resolution: operator bounds that namespace policy can only tighten (FR-057).

### Other assumptions and defaults

- **Open question 1**: The request commands ship in the standard command-line client, opt-in during Alpha (`KUBECTL_ACCESS=1`), per the PRD's leaning.
- **Open questions 2–4**: Request templates, an external store for large recordings, and replay speed/search are out of scope for Alpha.
- **Removing standing access is the operator's job.** The feature adds a path to access; it does not remove permissions granted elsewhere (PRD N1). G1 holds in a namespace once the operator has removed standing shell permissions there, following the migration guide. FR-004 makes leftovers visible.
- **"Named human" approval** relies on the operator granting approval rights to people. The feature guarantees the approver is not the requester and is not the system; it cannot tell a person from an automation account the operator chose to trust.
- **Requester losing team membership** does not end an active request automatically; approvers revoke. Automatic re-evaluation is deferred.
- **Reason is mandatory** (the PRD says free text without stating whether required); approvers and auditors need it.
- **Pending requests lapse after 24 hours**; the PRD does not say.
- **Narrowing closes affected sessions** within 30 seconds, consistent with revocation; PRD FR-10's "does not interrupt open sessions" is read as applying to sessions still covered.
- **Policy changes** do not disturb already-approved terms.
- **Default per-session recording limit** is 64 MiB of stored data, operator-configurable; the right value is to be validated during planning.
- **No new node-side component** (PRD N2): everything is delivered by the control plane.
- **Notifications are best-effort**; the audit trail is the authoritative record.
- **Audit detail level** is governed by the operator's existing audit policy; the feature supplies the entries and identifying annotations.
- **Dependencies**: existing namespace roles and role aggregation, existing node-debug profile, existing audit and event facilities, and the operator's authorisation configuration (the feature is additionally enabled there, positioned before standing-permission evaluation).
- **Milestones** (PRD §12): Alpha code freeze 2027-02-12, partner preview 2027-03-01, v1.39 Alpha 2027-04-14, Beta target v1.41.
