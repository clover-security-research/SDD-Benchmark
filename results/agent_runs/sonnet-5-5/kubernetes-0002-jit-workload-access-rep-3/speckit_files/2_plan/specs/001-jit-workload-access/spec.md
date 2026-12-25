# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow giving engineers time-bound exec, attach and port-forward access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Alpha, off by default."

## Overview

In namespaces that opt in ("JIT namespaces"), nobody holds standing exec, attach or port-forward access to workloads. An engineer files an access request, a *different* person approves it, and the engineer gets time-bound access that ends on expiry or revocation. Every session is recorded and attributable to the request, the requester and the approver. Namespaces that do not opt in behave exactly as today.

The PRD was reviewed against its own goals before this spec was written. Where a PRD requirement would defeat a stated goal (four-eyes approval, team isolation, least-privilege read access, revocation), this spec **tightens it** and records the change in [Deviations from the PRD](#deviations-from-the-prd). Those decisions are deliberate and should be confirmed by the PRD owners at the next design-partner review.

## Actors

- **Cluster operator**: enables the feature, labels namespaces into JIT mode, configures retention and notifications. Fully trusted.
- **Namespace admin / team lead**: approves requests for their own namespace only. Not trusted at the cluster level; must not be able to affect another team's workloads.
- **Engineer (requester)**: files requests, uses approved access, keeps the request current during an incident.
- **Stakeholder / teammate**: namespace read-only user following an incident.
- **Terminal service**: web console or runbook bot opening sessions on an engineer's behalf with a credential the engineer obtained for their request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Four-eyes access to a workload (Priority: P1)

A paged engineer requests exec access to a specific workload in a JIT namespace with a duration and reason. A team lead (a different person) approves it. The engineer then opens a session with ordinary tooling. When the duration ends, or the team lead revokes the request, access ends.

**Why this priority**: This is the core of the feature: standing access replaced by approved, time-bound access. Everything else builds on it.

**Independent Test**: In a JIT namespace with no standing exec rights, file a request, confirm exec is refused; approve it as a second user, confirm exec works; revoke it, confirm open sessions close within 30 seconds and new ones are refused.

**Acceptance Scenarios**:

1. **Given** a JIT namespace and an engineer with no standing exec rights, **When** the engineer tries to exec into a pod, **Then** the attempt is refused.
2. **Given** a pending request, **When** a user other than the requester with approval rights in that namespace approves it, **Then** the request becomes active from the approval time for its duration, and the approver's identity and the time are recorded on it.
3. **Given** a pending request, **When** the requester (matched by user identity, not just name) tries to approve it, **Then** the approval is rejected.
4. **Given** a pending request, **When** an approver denies it, **Then** no access is ever granted and the denial is recorded.
5. **Given** an active request, **When** its duration elapses, **Then** new sessions are refused and open sessions are closed within 30 seconds.
6. **Given** an active request with open sessions, **When** it is revoked (by an approver or by the requester marking it complete), **Then** new sessions are refused and open sessions are closed within 30 seconds.
7. **Given** a request that is not yet approved, denied, expired or revoked, **When** its requester attempts any session, **Then** it is refused.
8. **Given** a namespace that is not a JIT namespace, **When** users exec, attach or port-forward, **Then** behaviour is identical to a cluster without this feature.

---

### User Story 2 - Every session is recorded and reviewable (Priority: P1)

Every session opened under a request is recorded: input and output with timestamps for exec and attach; open/close, port and byte counts for port-forward. Authorised reviewers replay a session with original timing.

**Why this priority**: Auditors (Helios) require a recording tied to a named approver. Without it the feature fails goal G4.

**Independent Test**: Open one exec session under an approved request, then replay it and verify content and timing; confirm the session entry names requester, approver and request.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester opens an exec or attach session, **Then** a session entry (user, verb, target, start time) is added to the request and the session content is recorded.
2. **Given** a port-forward session, **When** it ends, **Then** its recording shows open/close times, port and byte counts.
3. **Given** a completed session, **When** an authorised reviewer replays it, **Then** it plays back in the terminal with original timing; a specific session can be selected.
4. **Given** recording cannot be persisted for a new session, **When** the session would start, **Then** the session is refused with an actionable error rather than proceeding unrecorded.
5. **Given** a request that ended more than the retention period ago (default 30 days, operator-configurable), **When** retention is evaluated, **Then** the request and its recordings are deleted.
6. **Given** a first session is starting, **When** the session record is being written, **Then** the engineer's first prompt is not delayed by that write.

---

### User Story 3 - Keep a request current during an incident, with approval (Priority: P2)

An incident widens. The requester asks to add targets, change verbs or extend the duration without filing a new request. Changes that **increase** access (more targets, more verbs, longer duration) take effect only once a different person approves them. Changes that **reduce** access (remove targets or verbs, shorten) take effect immediately. Open sessions are never interrupted by an update.

**Why this priority**: Saves incident minutes (G5), but must not become a way to bypass four-eyes (G2).

**Independent Test**: With an active request, add a target as the requester and confirm access to it is refused until a different user approves; remove a target and confirm it takes effect at once; confirm an open session survives both.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester proposes adding a target, adding a verb, or extending duration, **Then** the existing approved access continues unchanged and the added access is not usable until approved by a different person.
2. **Given** a pending expansion, **When** an approver approves it, **Then** the expanded access is active immediately; the approver and time are recorded for that change.
3. **Given** an active request, **When** the requester removes a target or verb or shortens the duration, **Then** it takes effect immediately without further approval.
4. **Given** any update, **Then** an event with a field-level diff is emitted and approvers can see the diff when reviewing the request.
5. **Given** any update, **When** sessions are open, **Then** open sessions are not interrupted, except as required by Story 1 scenario 5 or 6 (expiry/revocation) or when the update removes the very target or verb the session uses (see edge cases).
6. **Given** a request, **When** total approved duration from first approval would exceed 8 hours, **Then** the update is rejected.

---

### User Story 4 - Session-limited requests (Priority: P2)

A compliance officer requires that requests in sensitive namespaces specify a session limit, e.g. one approval means one recorded session. Once the limit of sessions has been opened, further sessions are refused, even if several are attempted at the same moment.

**Why this priority**: Helios's primary ask.

**Independent Test**: Approve a request with limit 1; start two sessions concurrently; exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** a request with a session limit N, **When** N sessions have been admitted, **Then** the next attempt is refused, including when attempts are concurrent or when earlier sessions have already ended.
2. **Given** a namespace policy requiring a session limit, **When** a request without one is filed, **Then** it is rejected with a message naming the policy.
3. **Given** no limit, **Then** sessions are unlimited within the duration.
4. **Given** concurrent sessions on one request, **Then** each is recorded separately and no recording overwrites or mixes with another.

---

### User Story 5 - Node-level access for the owning team (Priority: P2)

A researcher's job is stuck on a node. They request access to that node. Because node access reaches beyond one team's namespace, it is approved by the cluster operator, **not** a namespace admin (see Deviations). After approval, they get a shell in a node debug environment that is removed when the request ends.

**Why this priority**: Umbra's ask, but it carries the highest blast radius, so it is gated more strictly than workload access.

**Independent Test**: Request a node target, confirm a namespace admin cannot approve it, confirm a cluster operator can, confirm the debug environment exists only while the request is active and only exec/attach are allowed.

**Acceptance Scenarios**:

1. **Given** a request with a node target, **When** a namespace admin without cluster-wide approval rights tries to approve it, **Then** the approval is rejected with a message saying cluster-level approval is required.
2. **Given** the same request, **When** a cluster operator approves it, **Then** a node debug environment is created in the request's namespace, pinned to that node, labelled with the request.
3. **Given** a node target, **When** verbs include port-forward, **Then** the request is rejected: node targets allow only exec and attach.
4. **Given** a namespace policy disallowing node targets, **When** a node-target request is filed, **Then** it is rejected.
5. **Given** the request ends for any reason, **Then** the node debug environment is removed.
6. **Given** a namespace enforcing the strictest pod security level, **When** the node debug environment is created, **Then** it is admitted only because the access controller's identity is exempted; no other user gains an exemption.

---

### User Story 6 - Incident commander reviews recordings (Priority: P3)

After an incident, an authorised reviewer lists a request's sessions and replays them to write the post-incident review.

**Why this priority**: Closes the audit loop; depends on Story 2.

**Independent Test**: As a user holding the review permission, replay a session from a closed request; as a read-only user without it, confirm replay is refused.

**Acceptance Scenarios**:

1. **Given** a closed request, **When** a user with recording-review permission lists and replays its sessions, **Then** they see the recorded content.
2. **Given** a namespace read-only user without recording-review permission, **When** they try to read recordings, **Then** it is refused, but they can still read the request metadata (who, what, when, approver, reason, session list).

---

### User Story 7 - Terminal service acts for the engineer (Priority: P3)

After approval, the requester obtains a credential scoped to their request. A terminal service uses it to open sessions as that engineer. The credential is only as powerful as the request is *right now*.

**Why this priority**: Kestrel's ask; additive to kubectl use.

**Independent Test**: Mint a credential, open a session with it, then shorten, revoke or expire the request and confirm the credential stops working within the revocation window.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester asks for a credential, **Then** one is issued; **When** anyone else asks, or the request is not active, **Then** it is refused.
2. **Given** the credential, **When** used, **Then** sessions are attributed to the requester and the request, and are recorded and counted like any other session.
3. **Given** the request is revoked, expired, or its targets/verbs are reduced, **When** the credential is used afterwards, **Then** the sessions are refused or limited accordingly — the credential never grants more than the request currently allows.
4. **Given** a credential's own expiry is reached, **Then** it stops working even if the request is still active.
5. **Given** the request is extended, **Then** the existing credential keeps working until the new end time without reissue (credential lifetime tracks the request's maximum possible end).
6. **Given** a terminal service that cannot yet see the current state of the request (for example right after a restart), **When** it presents a credential, **Then** access is refused (fail closed) until the request's current state is known.

---

### User Story 8 - Escalation for an unattended severity-1 request (Priority: P3)

A sev1 request has had no decision for 10 minutes. The system notifies the namespace's approvers and the configured notification hook that it is unattended. It does **not** approve it on its own.

**Why this priority**: Addresses the sleeping-approver problem without breaking four-eyes.

**Independent Test**: File a sev1 request, wait 10 minutes with no decision, confirm an escalation event and notification, and confirm the request is still pending.

**Acceptance Scenarios**:

1. **Given** a pending sev1 request with no decision for 10 minutes, **Then** an escalation event is emitted and sent to the notification hook if configured; the request remains pending.
2. **Given** an escalated request, **When** a qualified human approves it, **Then** the approval is attributed to that human.
3. **Given** the cluster operator has chosen to widen the approver pool for escalations (e.g. a cluster-level on-call group), **Then** those humans can approve; no automated identity can.

---

### User Story 9 - Operator onboards a namespace (Priority: P3)

A cluster operator enables the feature, labels a namespace as JIT, removes standing exec/attach/port-forward from that namespace's roles, and sets an optional namespace policy. Notifications and metrics let them verify it works.

**Why this priority**: Required for adoption but mostly configuration.

**Independent Test**: Enable the feature on a test cluster, label a namespace, verify requests work there and not elsewhere; disable the feature and verify prior behaviour.

**Acceptance Scenarios**:

1. **Given** the feature is disabled (default), **Then** the new resources are not served and no behaviour changes anywhere.
2. **Given** a namespace admin, **When** they try to label a namespace as JIT or remove the label, **Then** it is refused (cluster-scoped permission required).
3. **Given** a namespace policy, **Then** it can restrict maximum duration (never above 8h), allowed verbs, whether node targets are allowed, and whether a session limit is mandatory; a policy can tighten but never loosen the platform maximum.

---

### Edge Cases

- **Updates that remove what an open session uses**: sessions already open continue until they end, except they are closed at expiry/revocation; new sessions on the removed target are refused.
- **Workload targets**: cover current and future pods of the named workload, including pods owned indirectly through a controller chain (e.g. Deployment → ReplicaSet → Pod). A pod whose ownership cannot be resolved is not covered.
- **Target in another namespace / non-existent target**: a pod or workload target that does not exist at filing time is accepted (pods come and go) but grants nothing until it exists; a node that does not exist is rejected.
- **Requester removed or renamed**: the request matches on user identity (UID); a different user with the same name does not inherit access.
- **Concurrent approval and revocation**: the later action observes the earlier; a request revoked at the same moment it is approved ends revoked.
- **Clock and boundary**: access is refused at or after the end time; session admitted at the last second is closed per the 30-second window.
- **Recording store slow or full**: session start never waits on bookkeeping, but a session is not admitted without a working recording path (Story 2 scenario 4); mid-session recording failure ends the session and is reported.
- **Large sessions**: recording is chunked; a session larger than the per-request recording budget is ended with a clear message. [Budget value is an assumption.]
- **Control plane restart or leader change**: no access is granted from stale state; revocations are enforced after restart; sessions open across a restart are closed if their request ended meanwhile.
- **Multiple API server replicas**: revocation and session limits behave the same regardless of which replica serves the session.
- **Sensitive data in recordings**: recordings can contain secrets typed or printed in a session; access to them is restricted (FR-023) and this is documented for operators.
- **Denied or expired request deleted by requester**: deleting a request that has recorded sessions does not delete audit evidence early; only retention-based removal (or an operator) deletes recordings.
- **Feature disabled after use**: existing requests grant nothing; access is not left behind.
- **Namespace removed from JIT mode**: requests stop granting access in that namespace (or standing RBAC applies as normal).

## Requirements *(mandatory)*

### Functional Requirements

**Filing**

- **FR-001**: Any user permitted to create access requests in a namespace MUST be able to file one. The requester identity (name, unique ID, groups) MUST be recorded by the system from the authenticated user and MUST NOT be settable or changeable by the client.
- **FR-002**: A request MUST list one or more targets: a named pod, a workload (Deployment, StatefulSet, DaemonSet or Job) whose current and future pods are covered, or a node.
- **FR-003**: A request MUST list verbs from {exec, attach, port-forward}; duration defaults to 1 hour and MUST NOT exceed 8 hours in total.
- **FR-004**: A request MUST accept a free-text reason, an optional incident reference and an optional severity (sev1–sev4), all shown to approvers.
- **FR-005**: A request MAY specify a maximum number of sessions; unset means unlimited within the duration. A namespace policy MAY require it.
- **FR-006**: Filing a request MUST NOT itself grant any access.

**Approval**

- **FR-007**: Requests MUST be approved or denied via a dedicated approval action, separate from editing the request, requiring a distinct approval permission in the request's namespace.
- **FR-008**: The approver MUST be a different user (by unique ID) from the requester; self-approval MUST be rejected.
- **FR-009**: Approval MUST record approver identity (name, unique ID) and time; access is active from approval time until approval time plus the approved duration.
- **FR-010**: Only a human-authenticated identity MAY approve; the system MUST NOT approve any request automatically (including by escalation), so that every approval is attributable to a named person.
- **FR-011**: Approval MUST bind to the content approved. Any later change that would increase access MUST be approved again (FR-013); the approver cannot be tricked into approving content that changed after they reviewed it (approval is rejected if the request changed since the approver's view).

**Updating a request**

- **FR-012**: The requester MUST be able to update an active request: add/remove targets, change verbs, extend/shorten duration, up to the 8-hour total maximum.
- **FR-013**: Updates that add a target, add a verb, or lengthen duration MUST NOT take effect until approved by a different user under FR-008. Updates that only reduce access MUST take effect immediately.
- **FR-014**: Updates MUST NOT interrupt open sessions (except per FR-017).
- **FR-015**: Every update MUST emit an event with a field-level diff, visible to approvers in the request description.
- **FR-016**: The requester MUST be able to mark the request complete, which revokes it. Approvers MUST be able to revoke.

**Using access**

- **FR-017**: While a request is active, its requester MUST be able to exec, attach and port-forward to covered pods with permitted verbs, using ordinary tooling and no new client options. On expiry or revocation, no new sessions are admitted and open sessions are closed within 30 seconds.
- **FR-018**: When a session limit is set, sessions beyond it MUST be refused. The count MUST be enforced atomically at admission, so concurrent attempts, multiple API server replicas, and delayed bookkeeping cannot exceed the limit.
- **FR-019**: Access MUST NOT be granted from stale or unavailable state: if the current state of a request cannot be determined, the attempt is refused. The feature MUST only ever add permission for exec/attach/port-forward on covered pods; it MUST NOT grant anything else, and MUST NOT remove permissions held through other mechanisms.
- **FR-020**: Refusals MUST state why (not approved, expired, revoked, target not covered, verb not allowed, limit reached, recording unavailable).

**Node targets**

- **FR-021**: Node targets MUST allow only exec and attach, and MUST require approval by an identity holding approval rights at cluster scope, regardless of which workloads run on the node. A namespace policy MAY disallow node targets (default: allowed).
- **FR-022**: On approval of a node target, the system MUST create a node debug environment in the request's namespace, pinned to the node, named and labelled so it ties to the request, with the same capabilities as the standard node debug profile; it MUST be removed when the request ends. Only the access controller's identity receives a strict-pod-security exemption, and only for this purpose.

**Recordings**

- **FR-023**: Every session MUST be recorded: input, output and error streams with timestamps for exec/attach; open/close, port and byte counts for port-forward. A session MUST NOT start if it cannot be recorded. Recordings MUST be readable only by identities holding an explicit recording-review permission (granted to namespace admins by default), distinct from general read access to requests; general read-only users see request metadata and the session list only.
- **FR-024**: A command-line replay MUST play back a chosen session with original timing.
- **FR-025**: Recordings MUST be retained 30 days after the request ends (operator-configurable), then removed together with the request. Recordings and the request's audit evidence MUST NOT be deletable by the requester.
- **FR-026**: Recordings of concurrent and sequential sessions MUST never collide or overwrite one another.
- **FR-027**: Recording bookkeeping MUST NOT delay the first prompt of a session.

**Credentials for terminal services**

- **FR-028**: The requester (and only the requester) MUST be able to obtain a credential for an active request. A terminal service presenting it acts as the requester, attributed to the request.
- **FR-029**: The credential MUST never grant more than the request currently allows: every use is checked against the live state of the request (active, targets, verbs, session limit), not a snapshot embedded in the credential. Revocation, expiry and reductions MUST apply to credential use within the same bounds as FR-017.
- **FR-030**: The credential MUST NOT be reissued when the request is extended; its own lifetime MUST end no later than the request's maximum possible end (first approval + 8h) and MUST be explicitly bounded.
- **FR-031**: A credential MUST be valid only for opening sessions under its request, and MUST NOT be usable for other API operations.

**Policy and permissions**

- **FR-032**: Namespace admins MUST get full control of requests in their namespace including approval (except node-target approval, FR-021) and revocation; engineers MUST get file/read/update/complete and credential rights; read-only users MUST get read of request metadata.
- **FR-033**: A namespace policy MUST allow setting: mandatory session limit, maximum duration (≤ 8h), allowed verbs, and whether node targets are allowed. A namespace policy can only tighten limits. Only cluster-level administrators may define limits that apply to node targets beyond that.
- **FR-034**: Marking a namespace as JIT MUST require cluster-scope permission. Namespace admins MUST NOT be able to change the mode of their own namespace.

**Notifications, escalation, observability**

- **FR-035**: Filing, approval, denial, update, expansion approval, revocation, expiry and escalation MUST each emit an event on the request; a command MUST tail them. An optional operator-configured notification endpoint MUST receive the same events.
- **FR-036**: A pending sev1 request with no decision after 10 minutes MUST trigger an escalation notification (FR-010: not an approval).
- **FR-037**: The system MUST expose counts of requests by result, approval latency, active sessions and recorded bytes.
- **FR-038**: Approval, update, revocation, and session start/end MUST be in the audit log, with each session's audit entry carrying the request identity and approver identity.

**Rollout**

- **FR-039**: The feature MUST be Alpha, off by default, and enabled via a feature switch on the API server and controller manager plus an explicit authorization configuration step. Disabling it MUST leave no residual access.
- **FR-040**: A command-line tool (`kubectl access`) MUST provide: request, list, describe (with update diffs), approve, deny, revoke, done, watch and replay.

### Key Entities

- **Access request**: namespaced record that is both the request and, once approved, the grant. Holds requester, targets, verbs, duration, session limit, reason, incident reference, severity; and status: approval state (including approver, time, and any approved expansions), end state, and the list of sessions.
- **Target**: a pod, a workload (covering current and future pods) or a node.
- **Session**: one exec, attach or port-forward stream under a request; has a unique index within the request, user, verb, target, start time, and a recording.
- **Recording**: ordered, size-bounded pieces of a session's captured content, tied to the request and session index, deleted with the request.
- **Namespace policy**: optional per-namespace tightening rules (session limit mandatory, max duration, allowed verbs, node targets allowed).
- **Node debug environment**: temporary privileged workload pinned to a node, tied to a request, removed when it ends.
- **Credential**: short-lived bearer credential for terminal services, bound to a request and requester.
- **JIT namespace**: namespace labelled by a cluster operator as requiring requests.

## Deviations from the PRD

The PRD is "approved", but several of its requirements contradict its own goals. Each is resolved as follows; the owners should confirm.

| # | PRD text | Problem | Decision in this spec |
|---|----------|---------|-----------------------|
| D1 | FR-9/FR-10: requester freely edits an *active* request (add targets, verbs, extend) effective immediately | Self-service escalation after approval; defeats G2 (four-eyes). Approver approved something narrower. | Increases need fresh approval by a different person; decreases are immediate (FR-011, FR-013, Story 3). |
| D2 | §11: sev1 auto-approved by `system:access-escalation` after 10 min | Approval not by a person; violates G2 and "attributable to a named human". | Escalation notifies only; never approves (FR-010, FR-036, Story 8). |
| D3 | FR-16/§8.3: namespace approver can approve node access if one of their pods is on the node | Node debug is privileged host access: reads every tenant's pods, secrets and credentials on that node. Any team lead can place a pod on a shared node and become root on it, breaching the soft multi-tenant boundary and the "one team lead must not affect another team's workloads" rule. | Node targets always need cluster-level approval (FR-021, Story 5). Node debug pod exemption limited to the controller identity. |
| D4 | FR-20: recordings readable by everyone with `view` | Recordings capture typed and printed secrets; `view` deliberately excludes Secrets. This would leak them to every reader. | Separate recording-review permission; `view` sees metadata only (FR-023, Story 6). |
| D5 | §9: grant token `exp` = approval + 8h and token `scope` claim is trusted by the authorizer without checking live state | A revoked, expired or shortened request would remain usable via the token for up to 8h; "stale informer" is turned into a fail-open. Violates FR-14 and G1. | Credential checked against the live request each use; fail closed when state unknown; credential works for sessions only (FR-019, FR-029–031). |
| D6 | §7.2/FR-13: session index and limit derived from `len(status.sessions)` on cached data, updated off-path after connect | Concurrent sessions read the same count → bypass the limit (breaks Helios "one approval = one session") and produce colliding recording names, overwriting evidence. | Atomic admission count and unique session indices (FR-018, FR-026). |
| D7 | Recorder failure behaviour unspecified; status update "off the stream path" | Unrecorded sessions possible if the bookkeeping fails. | Fail closed: no recording path, no session (FR-023). |
| D8 | Requester has `update`/`patch` and deletion rights implied | Requester could delete or rewrite audit evidence. | Requester cannot delete recordings or evidence; requester-settable fields are limited (FR-025). |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a JIT namespace, 100% of exec, attach and port-forward attempts without an active, approved request covering that target and verb are refused (tested across every verb and target kind).
- **SC-002**: A request can be filed, approved and used for a first session in under 2 minutes by a first-time user following the documented steps.
- **SC-003**: After expiry or revocation, 100% of open sessions are closed within 30 seconds and 100% of new session attempts are refused, including those using a terminal-service credential, on any API server replica.
- **SC-004**: 0 requests are approved by their own requester or by any automated identity, including escalated sev1 requests, across all tested paths (including edits made after approval).
- **SC-005**: With a session limit of N, exactly N sessions are admitted under 50 simultaneous attempts, with N separate recordings and none lost or overwritten.
- **SC-006**: 100% of admitted sessions have a replayable recording tied to the request, requester and approver; 0 sessions run unrecorded.
- **SC-007**: A namespace read-only user without review permission can read 0 bytes of recording content; a user with it can replay any session of that namespace's requests and none of another namespace's.
- **SC-008**: No team lead can obtain access to a node or to workloads outside their own namespace in any tested path (node targets always require cluster-level approval).
- **SC-009**: Opening the first prompt of a session is not measurably slower (within 5% at the median) than a session without this feature when the session record write is slowed down.
- **SC-010**: In namespaces that do not opt in, and with the feature off, existing behaviour is unchanged in 100% of existing authorization and exec/attach/port-forward tests.
- **SC-011**: For design partners, hand-created temporary access bindings in JIT namespaces drop to 0 after onboarding, and median page-to-first-shell time for P1 incidents falls below 15 minutes (measured per partner after the Alpha preview).

## Assumptions

- Alpha scope: `v1alpha1`, feature off by default, targeting v1.39; Beta (v1.41) is out of scope.
- No new node-side component; everything runs in the API server and controller manager (PRD N2).
- No keystroke filtering or DLP (N4); no built-in chat/paging bridges beyond events and the notification hook (N3). RBAC is not replaced (N1).
- Recording retention defaults to 30 days after the request ends, configurable by the operator.
- Per-session recording size budget: default 64 MiB of compressed content per request, operator-configurable. Assumed; the PRD leaves large-session storage to Beta (open question 3).
- `kubectl access` lands in kubectl proper behind an opt-in environment switch for Alpha (PRD open question 1, PRD "leaning"). `WorkloadAccessRequestTemplate` and replay `--speed`/search are deferred to Beta (open questions 2 and 4).
- Escalation approver pool: by default only namespace approvers; operators may grant a cluster-level on-call group. Nothing is auto-approved (D2).
- Approvals of expansions are done through the same approval action and require a different user from the requester; they may be a different approver than the first.
- A request that is denied, expired or revoked is terminal; a new request is needed to regain access.
- Recording review is granted to namespace admins by default; operators decide whether to extend it (e.g. incident commanders) per namespace.
- Operator removes standing exec/attach/port-forward from JIT namespaces as part of onboarding (migration guide, in scope as documentation); the feature does not remove existing permissions itself (FR-019).
- The existing identity-token machinery is reused for terminal-service credentials; no new key management.
- Initial scale: tested to the design-partner scale (about 2,400 nodes, about 90 team namespaces) without degrading unrelated API traffic.
- Metric and audit names follow the PRD (§13).
- Unresolved PRD ambiguity: whether a notification endpoint failure should block the workflow — assumed no, delivery is best-effort and never blocks approval or sessions.
