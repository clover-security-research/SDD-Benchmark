# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`). A built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: Alpha in v1.39, feature gate `WorkloadAccessRequests`, off by default."

> **Read first**: some PRD mechanisms contradict the PRD's own goals (four-eyes approval, tenant isolation, one approval = one session). This spec keeps the goals and changes the mechanisms. Every change is listed under [Departures from the PRD](#departures-from-the-prd) for the owners to confirm.

## User Scenarios & Testing *(mandatory)*

**Actors**

- **Cluster operator**: fully trusted; enables the feature and opts namespaces in.
- **Team lead**: approves requests in their own namespaces; not trusted beyond them.
- **Engineer**: files requests and uses the resulting access; has read access otherwise.
- **Stakeholder**: has read access to the namespace; follows the incident.
- **Recording reader**: a stakeholder or auditor explicitly allowed to view recordings.
- **Terminal service**: a web console or bot opening sessions with a credential an engineer obtained.

### User Story 1 - Request, approve, get a shell (Priority: P1)

An engineer paged at 03:00 files a request naming a pod, the kind of access, a duration and a reason. Their team lead approves it. The engineer opens a session with the commands they already use. Access ends on its own.

**Why this priority**: This is the product. Without it, standing access cannot be removed.

**Independent Test**: In an opted-in namespace, use an engineer with read access plus the requester role and a separate approver. File, approve, connect, wait for expiry, and confirm access is gone.

**Acceptance Scenarios**:

1. **Given** an engineer with no standing session access, **When** they try to open a shell without an active request, **Then** it is refused.
2. **Given** a pending request, **When** a different, authorized person approves it, **Then** the engineer can open a session to the named pod with ordinary `kubectl exec` and no new flags.
3. **Given** a pending request, **When** its requester tries to approve it, **Then** the approval is rejected, even if they hold approval permission and even if their identity carries no UID.
4. **Given** a pending request, **When** a service account or other non-human identity tries to approve it, **Then** the approval is rejected.
5. **Given** a request approved for `exec` on pod A, **When** the engineer tries `port-forward` to pod A or `exec` into pod B, **Then** both are refused.
6. **Given** a request approved for 30 minutes, **When** 30 minutes pass, **Then** new sessions are refused immediately and open ones close within 30 seconds.
7. **Given** an approver reviewing a request, **When** its scope changes before they submit, **Then** the approval is rejected and they are asked to review the current version.
8. **Given** a namespace that has not opted in, **When** anyone opens a session there, **Then** behavior is identical to a cluster without the feature.

---

### User Story 2 - Every session is recorded and attributable (Priority: P1)

An incident commander or auditor explicitly allowed to read recordings lists the sessions opened under a request, replays them, and sees who asked, who approved and what happened.

**Why this priority**: Recording is half of what regulated customers asked for. Access without it would be a faster way to fail an audit.

**Independent Test**: Open one session of each type, then confirm each has a complete recording linked to the request, requester and approver, readable only by those with recording permission.

**Acceptance Scenarios**:

1. **Given** a completed shell session, **When** a recording reader replays it, **Then** input and output appear with original timing.
2. **Given** a completed port-forward, **When** a recording reader inspects it, **Then** open and close times, port and byte counts are shown, and no payload.
3. **Given** a stakeholder with only the built-in `view` role, **When** they read the request, **Then** they see its scope, status and session list, but any attempt to read a recording is refused.
4. **Given** the system cannot start recording, **When** an engineer opens a session, **Then** the session is refused with a specific reason.
5. **Given** a session in progress, **When** its recording can no longer be stored, **Then** the session is closed and the recording is marked incomplete.
6. **Given** two sessions opened at the same instant under one request, **When** both end, **Then** each has its own complete recording and neither contains data from the other.
7. **Given** a request whose retention period has not passed, **When** a team lead or the requester tries to delete it or its recordings, **Then** the recordings survive.
8. **Given** recorded output containing hostile terminal control sequences, **When** it is replayed, **Then** the viewer's terminal, clipboard and title are not affected.

---

### User Story 3 - Track and revoke access (Priority: P1)

A team lead lists pending and active requests, denies ones that make no sense, and revokes access when the incident closes. An engineer who finishes early marks their own request done.

**Why this priority**: An approval that cannot be withdrawn is standing access with a timer.

**Independent Test**: Open sessions under an approved request, revoke it, and confirm sessions close and no new ones open, including through a previously issued grant token.

**Acceptance Scenarios**:

1. **Given** an active request with open sessions, **When** the team lead revokes it, **Then** new sessions are refused and every open session closes within 30 seconds, whichever API server carries it.
2. **Given** an active request, **When** the requester marks it done, **Then** the effect is the same as revocation.
3. **Given** a revoked, denied or expired request, **When** anyone tries to approve, update or reactivate it, **Then** the attempt is rejected and a new request is required.
4. **Given** two engineers with the requester role in one namespace, **When** one tries to change, complete or obtain a token for the other's request, **Then** the attempt is rejected.

---

### User Story 4 - Amend a request mid-incident (Priority: P2)

An engineer discovers the worker pods are involved too. They add them to the existing request and ask for another hour. Current access keeps working while the approver confirms the addition in one step.

**Why this priority**: Incidents change shape and refiling is slow. Still, someone other than the requester must agree to anything wider than what was approved.

**Independent Test**: With an active request and an open session, submit a widening and a narrowing amendment. Confirm the first waits for approval without disturbing existing access and the second applies immediately.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester adds a target, **Then** the original targets stay usable, the new one is refused, and approvers are notified of a pending amendment.
2. **Given** a pending amendment, **When** an eligible approver approves it, **Then** the added scope is usable without re-entering request details, and open sessions are uninterrupted.
3. **Given** a pending amendment, **When** it is denied, **Then** previously approved access continues unchanged.
4. **Given** an active request, **When** the requester removes a target or shortens the duration, **Then** the change applies to new sessions immediately, without approval.
5. **Given** a request approved at 03:00, **When** an extension would run past 11:00, **Then** it is rejected because the 8-hour maximum counts from the original approval.
6. **Given** an amendment, **When** an approver views the request, **Then** they see an exact comparison of approved and proposed scope.

---

### User Story 5 - One approval, one session (Priority: P2)

A compliance officer has the namespace policy require single-session requests in cardholder-data namespaces.

**Why this priority**: Explicit requirement of the regulated design partner. Builds on stories 1 and 2.

**Independent Test**: Set the policy limit to one session, approve a request, and launch many simultaneous session attempts. Exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** a policy limiting requests to one session, **When** a request is filed with no limit or a higher one, **Then** it is rejected with a message stating the allowed maximum.
2. **Given** an approved single-session request, **When** 50 attempts arrive simultaneously across all API servers, **Then** exactly one session opens.
3. **Given** a single-session request, **When** the requester tries to raise or remove the limit beyond the policy, **Then** the update is rejected.
4. **Given** an attempt that fails before any stream is established (for example, a mistyped container name), **When** the engineer retries, **Then** the failed attempt has not used up the session.

---

### User Story 6 - Web terminal acts for the engineer (Priority: P2)

An engineer requests access in their company's web console. After approval, the console obtains a grant token as that engineer and opens the terminal.

**Why this priority**: A design partner's engineers do not use kubectl in production at all.

**Independent Test**: Obtain a token for an approved request, open a session with it, then confirm it can do nothing else and stops working on revocation.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester obtains a grant token, **Then** a terminal service holding only that token can open sessions within the approved scope, recorded and counted like any other.
2. **Given** a valid grant token, **When** it is used for anything else (reading secrets, approving, amending, obtaining another token), **Then** it is refused, even if the engineer personally has that permission.
3. **Given** a grant token, **When** its request is revoked, expires or is narrowed, **Then** the token immediately follows the current scope and cannot open sessions outside it.
4. **Given** a request that has been extended with approval, **When** the console uses the original token, **Then** it still works.
5. **Given** an API server that has just restarted, **When** a token is presented, **Then** the server confirms the request's current state before allowing the session, or refuses with a retryable error.

---

### User Story 7 - Node-level debugging (Priority: P3)

A researcher whose training job is stuck requests access to its node. A person the cluster operator trusts with that node approves, and the researcher gets a shell there.

**Why this priority**: Valuable to one design partner and the most dangerous part of the feature: a privileged shell on a shared node reaches every tenant on it. It can ship after the rest.

**Independent Test**: Request a node, confirm a team lead without node authority cannot approve, have an authorized node approver do so, connect, then revoke and confirm the debug pod is gone.

**Acceptance Scenarios**:

1. **Given** a request targeting a node, **When** a team lead with only namespace approval rights tries to approve, **Then** it is rejected, even if the namespace has pods on that node.
2. **Given** an operator has delegated approval for specific nodes to a team lead, **When** that lead approves a request for one of them, **Then** it succeeds without the platform team involved.
3. **Given** an approved node request, **When** the debug pod is ready, **Then** the request shows how to connect and only the requester can open sessions to it under the request.
4. **Given** someone with `edit` or `admin` in the requesting namespace, **When** they try to connect to or modify the debug pod, **Then** they cannot.
5. **Given** an active node request, **When** it ends for any reason, **Then** its debug pod is removed, even if the controller was down at the time it ended.

---

### User Story 8 - Follow and escalate during an incident (Priority: P3)

Stakeholders see access activity as it happens. If a sev1 request sits undecided, more people are told about it.

**Why this priority**: Shortens the wait for approval, but the core flow works without it.

**Independent Test**: File a sev1 request, leave it undecided for 10 minutes, and confirm escalation notifications are sent and no access is granted.

**Acceptance Scenarios**:

1. **Given** a request is filed, approved, denied, amended or revoked, **When** a stakeholder is watching, **Then** they see the event.
2. **Given** a sev1 request undecided for 10 minutes, **When** the threshold passes, **Then** an escalation event is emitted and sent to the notification hook if configured, and the request remains pending.
3. **Given** the notification hook is unreachable, **When** events occur, **Then** filing, approval, sessions and revocation are unaffected.

### Edge Cases

- **Simultaneous decisions**: if approval and denial, or approval and withdrawal, race, exactly one takes effect; the loser receives a conflict.
- **Cluster identities without UIDs**: usernames decide whether two people are the same; a missing UID never makes a check pass.
- **Several active requests cover one pod**: the session is attributed to exactly one, chosen predictably (FR-024).
- **Recreated request**: a new request with the name of an old one inherits none of its approvals, sessions, recordings or tokens.
- **Recreated or forged workload**: a pod merely claiming to belong to a targeted workload is not covered.
- **Namespace leaves JIT mode**: its requests stop admitting sessions; the namespace returns to ordinary behavior.
- **Controller down**: expiry still blocks new sessions and closes open ones; it does not depend on the controller.
- **Request state cannot be determined**: new sessions are refused with a retryable error. Open sessions continue no later than their last known expiry.
- **Requester leaves the team mid-request**: removing their role does not end an approved request. The lead revokes it; offboarding guidance says so.
- **Runaway output**: a session producing unbounded output is closed at the recording limit rather than exhausting cluster storage.
- **Commands that open sessions indirectly**: `kubectl cp` counts as a session and is recorded as one.
- **Policy tightened while requests are active**: existing approvals stand until they end; any amendment must meet the new policy.
- **Feature disabled again**: requests grant nothing; debug pods still end at their own deadline.
- **Namespace deleted**: its requests and recordings go with it. Only actors able to delete namespaces can do this, and the documentation says to export recordings first.

## Requirements *(mandatory)*

### Functional Requirements

#### Opt-in and compatibility

- **FR-001**: The feature MUST be controlled by the `WorkloadAccessRequests` feature gate, Alpha and off by default, and MUST also require the operator to enable the `WorkloadAccess` authorizer.
- **FR-002**: The feature MUST apply only in namespaces the cluster operator labels `access.k8s.io/mode=jit`. Filing in any other namespace MUST be rejected with a message explaining why. Users without cluster-level rights to label namespaces MUST NOT be able to opt a namespace in or out.
- **FR-003**: The feature MUST only add access, never deny access granted by existing mechanisms, and MUST NOT grant anything other than `exec`, `attach` and `port-forward` on covered pods.
- **FR-004**: The release MUST include a migration guide showing operators how to remove standing session access, including access inherited from the built-in `edit` and `admin` roles, and how to list who still has it. It MUST cover other routes to equivalent access (ephemeral containers, pod proxying, creating pods, granting roles, direct node access).

#### Filing

- **FR-005**: Any user allowed to create requests in a JIT namespace MUST be able to file one. The system MUST record the authenticated username, UID and groups as the requester, disregard any client-supplied value, and keep it immutable. Approval state supplied by the client MUST have no effect.
- **FR-006**: Service accounts and other system identities MUST NOT be able to file or approve requests, including through impersonation.
- **FR-007**: A request MUST name at least one target: a Pod, a `Deployment`, `StatefulSet`, `DaemonSet` or `Job` in the same namespace, or a Node. Workload targets MUST cover current and future pods genuinely controlled by that workload, verified by identity rather than by name or the pod's own claim.
- **FR-008**: A request MUST name one or more of `exec`, `attach`, `portforward`. Duration MUST default to 1 hour, be positive, and not exceed 8 hours.
- **FR-009**: A request MUST include a reason, and MAY include an incident reference, a severity (`sev1`–`sev4`) and a maximum session count of at least 1. All MUST be visible to approvers.
- **FR-010**: Requests undecided after 24 hours MUST lapse and no longer be approvable.

#### Approval

- **FR-011**: Approval and denial MUST go through a separate `approval` action requiring the `approve` permission in the request's namespace. No other write path may set or alter approval state, session history or the recorded approver, whatever the caller's namespace role.
- **FR-012**: The system MUST reject approval of a request or amendment by its requester. Two identities are the same if usernames match or if both have a UID and the UIDs match. If the approver is acting through impersonation, their original identity MUST also differ from the requester.
- **FR-013**: Approval MUST apply to the exact version the approver reviewed. If the scope has changed since, it MUST be rejected.
- **FR-014**: Approval MUST record the approver's username and UID, the time and the approved scope. A request is active from approval until approval time plus approved duration, unless ended sooner. No amendment may extend it past 8 hours from the original approval.
- **FR-015**: Every grant of access MUST result from a decision by a named human. The system MUST NOT approve requests itself under any circumstance, including severity or elapsed time.

#### Amending

- **FR-016**: Only the requester MUST be able to change a request's contents. Others with write permission in the namespace MUST NOT be able to, though authorized approvers can deny or revoke.
- **FR-017**: Widening an active request MUST require fresh approval under the same rules as an initial approval. Widening means adding targets or verbs, extending duration, or raising or removing the session limit. Until approved, the previously approved scope MUST remain in force and the widened part MUST grant nothing.
- **FR-018**: Narrowing an active request MUST take effect for new sessions immediately without approval. A change that both widens and narrows MUST apply its narrowing immediately and hold only the widening.
- **FR-019**: Approving, denying or submitting an amendment MUST NOT interrupt open sessions. Open sessions MUST still close when the request ends, including at a shortened expiry.
- **FR-020**: Every amendment MUST be kept in a tamper-resistant history on the request, with approved and proposed values. Approver views MUST be built from that history, not from Events, which other namespace users can write. A `RequestUpdated` Event MUST also be emitted.

#### Sessions

- **FR-021**: While a request is active, its requester, matched by username and UID as recorded, MUST be able to open sessions within the approved scope using unmodified kubectl commands, over every streaming protocol the cluster supports.
- **FR-022**: The system MUST evaluate status, expiry, scope and namespace mode at every session attempt. If current state cannot be established, the feature MUST NOT grant access.
- **FR-023**: A session limit MUST hold exactly under concurrent attempts and across multiple API servers. The slot MUST be claimed before the session starts, and returned only if no stream was established. Permission checks that open no session MUST NOT consume slots.
- **FR-024**: Each session MUST be attributed to exactly one request. If several qualify, the system MUST use the one that expires soonest and has capacity. A session opened with a grant token MUST use only that token's request.
- **FR-025**: Where no limit is set, sessions are limited only by duration and a protective ceiling of 1,000 per request.
- **FR-026**: The requester and those holding revoke permission in the namespace MUST be able to end a request. On revocation, completion or expiry, new sessions MUST be refused and open ones closed within 30 seconds on every API server. Ended requests MUST NOT be reactivated.

#### Node targets

- **FR-027**: Node targets MUST allow only `exec` and `attach`. A request combining a node target with `portforward` MUST be rejected.
- **FR-028**: Approving a node target MUST require, in addition to namespace approval permission, a cluster-level permission to approve access to that specific node. Cluster operators hold it by default and MUST be able to delegate it per node. Running a pod on the node MUST NOT confer it.
- **FR-029**: On approval, the system MUST create a debug pod on the node, equivalent to the `kubectl debug node` sysadmin profile, with an operator-controlled image and no cluster credentials mounted. The request MUST show when it is ready and how to connect.
- **FR-030**: Debug pods MUST run in a dedicated, operator-controlled namespace, not the requesting team's. That namespace MUST NOT accept access requests. A debug pod MUST be reachable under this feature only through the node target of the request that created it.
- **FR-031**: The feature MUST NOT add exemptions to the cluster's default Pod Security configuration or weaken enforcement in any team namespace.
- **FR-032**: Debug pods MUST be deleted when their request ends, or when the node target is removed, and MUST carry an independent deadline no later than 8 hours after original approval.

#### Recordings

- **FR-033**: Every session under a request MUST be recorded. `exec` and `attach` capture stdin, stdout and stderr with timestamps; `port-forward` captures open, close, port and byte counts only.
- **FR-034**: The session entry and recording MUST be durably established before any session data flows. If recording cannot start, the session MUST be refused. If it fails later, the session MUST be closed within 10 seconds and the recording marked incomplete.
- **FR-035**: Captured data MUST be stored within 5 seconds, so an API server crash loses at most the last 5 seconds.
- **FR-036**: Each recording MUST be uniquely and permanently bound to one session of one request, so concurrent sessions and reused names cannot mix or overwrite recordings.
- **FR-037**: Reading recordings MUST require a dedicated permission, included in the built-in `admin` role and a new `workload-access-recording-reader` role, and excluded from `view`, `edit` and the requester role. The restriction MUST hold on every read path. Recordings of node sessions MUST be readable only by cluster operators and those they authorize at cluster level.
- **FR-038**: Recordings MUST be immutable. Until retention ends, no namespace-level role may modify or delete them, directly or by removing the request or its ownership links.
- **FR-039**: Recordings and their request MUST be kept for 30 days after the request ends, configurable by the operator, then deleted automatically.
- **FR-040**: Recording storage MUST be bounded per session, per namespace and cluster-wide, with operator-configurable limits. At the session limit, that session MUST be closed with a clear message. When a shared limit is reached, new sessions MUST be refused and a warning surfaced. Existing recordings MUST NOT be discarded early to make room.
- **FR-041**: Recordings MUST be eligible for the cluster's encryption at rest, and the documentation MUST recommend enabling it because recordings may contain secrets.
- **FR-042**: Authorized readers MUST be able to replay a request's sessions, or one chosen session, with original timing. Replay MUST neutralize control sequences that do more than display text. Incomplete recordings MUST be labelled as such.

#### Grant tokens

- **FR-043**: Only the requester, authenticated with their own credential, MUST be able to obtain a grant token, and only while the request is active.
- **FR-044**: A grant token MUST permit only opening sessions under its own request. It MUST NOT carry the engineer's other permissions, and MUST be refused for every other operation, including obtaining more tokens.
- **FR-045**: Every use of a token MUST be checked against the request's current state, as in FR-022. Scope information inside the token MUST NOT grant access on its own.
- **FR-046**: Tokens MUST remain usable across approved extensions without reissue, and MUST expire no later than 8 hours after original approval.
- **FR-047**: Tokens MUST be distinguishable from every other credential the cluster issues. A service account token MUST NOT be accepted as a grant token, whatever audience its holder requested, nor the reverse.
- **FR-048**: Token values MUST NOT appear in Events, notifications, logs, audit records or the stored request.

#### Policy and roles

- **FR-049**: A namespace MAY have one `WorkloadAccessPolicy`, written by the namespace admin, setting the maximum permitted session count, maximum duration (up to 8 hours), allowed verbs and whether node targets are allowed (default yes, subject to FR-028).
- **FR-050**: Policy MUST be enforced on filing, on every amendment and again at approval. Changes to policy MUST be audited. Requesters MUST NOT be able to change it.
- **FR-051**: The release MUST provide these permissions:

  | Role | Receives |
  |------|----------|
  | `view` (existing) | Read requests and policy; not recordings |
  | `admin` (existing) | Read requests; approve, deny and revoke; manage policy; read non-node recordings |
  | `workload-access-requester` (new) | File, read and amend requests; complete own; obtain own grant tokens |
  | `workload-access-approver` (new) | Read requests; approve, deny and revoke. For leads who should not hold `admin`, which carries standing session access |
  | `workload-access-recording-reader` (new) | Read requests and non-node recordings |

#### Command line, notifications and observability

- **FR-052**: `kubectl access` MUST support filing, listing, describing, approving, denying, revoking, completing, watching and replaying. Refusals MUST state the specific cause and next step without revealing details of requests the caller cannot read.
- **FR-053**: Users MUST be told, when filing and approving, that sessions are recorded including typed input. User-supplied text MUST be displayed without interpreting control sequences.
- **FR-054**: Filing, approval, denial, amendment, revocation, expiry and escalation MUST each emit an Event on the request and, if the operator configures one, a notification to a single cluster-wide hook over an authenticated, encrypted connection. Notifications MUST NOT contain recording content or credentials, and hook failure MUST NOT delay or block any other operation.
- **FR-055**: A `sev1` request undecided for 10 minutes MUST trigger an escalation notification, repeated every 10 minutes until decided or lapsed. Escalation MUST NOT change the request's approval state.
- **FR-056**: Audit records MUST cover filing, approval, denial, amendment, revocation, token issue, recording access, and session start and end. Session records MUST identify the request and approver. Recording content MUST NOT appear in them.
- **FR-057**: Operators MUST have metrics for requests by result, approval latency, active sessions, recording volume, recording failures and storage-limit refusals, without per-user or per-request labels.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest**: both the request and, once approved, the grant. Holds requester, targets, verbs, duration, session limit, reason, incident reference, severity, approved scope, pending amendment, decision history and sessions. States: pending, active, denied, lapsed, revoked, expired; the last four are final.
- **Amendment**: a proposed change to an active request, with old and new values and its decision. At most one pending; a newer proposal replaces it.
- **Session**: one `exec`, `attach` or `port-forward` stream. Belongs to one request; records user, verb, target pod, start, end and close reason.
- **WorkloadAccessRecording**: captured content or connection metadata for one session, with completeness status. Immutable; retained with its request.
- **WorkloadAccessPolicy**: at most one per namespace; limits what requests may ask for.
- **Grant token**: short-lived credential bound to one request; usable only to open its sessions.
- **Node debug pod**: temporary privileged environment on one node, tied to one request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With an approver available, 95% of engineers go from filing to a working shell in under 2 minutes, excluding container image download for node targets.
- **SC-002**: At design partners, the share of P1 incidents with more than 15 minutes between page and first shell falls from 31% to under 10%.
- **SC-003**: In onboarded namespaces following the migration guide, no engineer has standing session access and no hand-made temporary grants are created.
- **SC-004**: 100% of access grants and widenings trace to a named human other than the requester.
- **SC-005**: 100% of sessions opened under a request have a recording linked to requester and approver, complete or explicitly marked incomplete.
- **SC-006**: In 1,000 trials of 50 simultaneous attempts against a single-session request, no trial opens more than one session.
- **SC-007**: 100% of open sessions close within 30 seconds of revocation or expiry, including those opened with grant tokens and those on a different server from the one handling revocation.
- **SC-008**: Approved amendments interrupt zero open sessions.
- **SC-009**: No namespace-level role, alone or in combination, can obtain node access, another team's session access, or recordings through this feature without the permissions stated in FR-051 and FR-028.
- **SC-010**: Recording adds no more than 1 second to session start for 99% of sessions, with no user-noticeable typing delay.
- **SC-011**: Namespaces that have not opted in show no behavioral difference with the feature on or off.
- **SC-012**: Teams approve at least 95% of non-node requests without platform team involvement.

## Assumptions

### Departures from the PRD

The PRD is approved, so these need confirmation from its owners before implementation. Each was decided here because nobody was available to ask.

| PRD | PRD says | This spec | Why |
|-----|----------|-----------|-----|
| FR-9, FR-10, story 3 | Any update to an active request applies immediately | Widening needs approval; narrowing is immediate (FR-017, FR-018) | A requester could get one harmless pod approved, then add everything. That defeats G2 |
| §11 | Undecided sev1 requests are auto-approved after 10 minutes | Escalate notifications only (FR-015, FR-055) | The requester sets the severity, so this is self-approval with a delay |
| FR-16 | A team lead can approve any node running one of their pods | Per-node permission, delegable by the operator (FR-028) | Anyone able to create pods can place one on a chosen node. That would give any team root on any shared node, and with it other teams' workloads |
| §8.3 | Debug pod runs in the team's namespace, with a default Pod Security exemption | Dedicated namespace, no exemption (FR-030, FR-031) | Anyone with `edit` there could enter or modify a privileged pod without approval |
| FR-20, §10.1 | Recordings readable by everyone with `view` | Separate permission (FR-037) | Sessions routinely expose secrets, which `view` deliberately withholds. Incident commanders get the reader role instead |
| §9 | Token's own scope is sufficient for access until approval + 8h | Current request state always checked (FR-045); the 8h token lifetime is kept | Tokens would outlive revocation, expiry and session limits |
| §9 | Token authenticates as the requester | Restricted to opening sessions (FR-044) | Otherwise a web console holds the engineer's full cluster permissions |
| §7.1, §7.2 | Session limit checked on cached data; session logged afterwards | Slot and recording secured first (FR-023, FR-034) | Simultaneous attempts would exceed the limit, collide on recordings or go unrecorded. Costs a small start delay, bounded by SC-010 |
| FR-7 | Approver compared by UID | Username or UID (FR-012) | UIDs are optional in Kubernetes identities |
| FR-1, G2 | Any user can file and approve | Humans only (FR-006) | Namespace admins can act as service accounts, and could approve their own requests that way |
| §10.1 | `admin` gets everything on requests | No tampering with status, contents or retained recordings (FR-011, FR-016, FR-038) | Audit evidence should survive the people it describes |
| §10.3 | Policy applies to new requests | Also to amendments and approval (FR-050) | Otherwise the limit is removed right after filing |

### Other decisions

- **Standing access**: as in the PRD, removing it is an operator task and the new authorizer never denies. Goal G1 therefore depends on the migration guide being followed. The approver role exists because the built-in `admin` role itself includes standing session access.
- **Human identity**: the system recognizes service accounts and system identities, but cannot prove that an ordinary username is one person. Shared accounts and one person holding two accounts are for the identity provider to prevent.
- **Trust in node approval**: a privileged shell can alter the node in ways that outlast the request. Approving one means trusting the requester with the whole node.
- **`requireMaxSessions`**: interpreted as a numeric ceiling, since "one approval, one session" needs a value rather than just a requirement to provide one.
- **Reason**: treated as mandatory; approvers cannot judge a request without one.
- **Pending lifetime**: 24 hours, matching how the cluster already treats undecided certificate requests.
- **Recording storage defaults**: 64 MiB per session, 256 MiB per namespace and 1 GiB cluster-wide, all compressed and configurable. Planning should validate them against cluster storage capacity.
- **PRD open question 1**: `kubectl access` ships in kubectl, hidden unless `KUBECTL_ACCESS=1`.
- **PRD open questions 2–4**: request templates, external recording storage, replay speed control and search are out of scope for Alpha. The PRD's 256 KiB chunk size is kept as a planning input.
- **Constitution**: the project constitution is an unfilled template, so the repository's `AGENTS.md` rules are the governing constraints.

### Out of scope

- Replacing RBAC, or changing namespaces that do not opt in.
- New components on nodes.
- Built-in chat or paging integrations beyond Events and the notification hook.
- Command filtering or data-loss prevention within sessions.

### Dependencies

- Clusters authenticate engineers and approvers as distinct individuals.
- KEP approval, with review from sig-auth, sig-node and sig-cli, before Alpha code freeze on 2027-02-12. Target release v1.39 on 2027-04-14; Beta target v1.41.
