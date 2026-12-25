# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow giving engineers time-bound exec, attach and port-forward access to production workloads (and to nodes during node-level incidents), with every session recorded. Alpha in v1.39 behind feature gate `WorkloadAccessRequests`, off by default."

## Overview

Platform teams want nobody to hold a standing shell into production, while on-call engineers can still get one within minutes during an incident. Today RBAC is standing by construction, so teams build bastions and RoleBinding bots that each reimplement approval, expiry and session capture outside the cluster's audit trail. This feature adds a request/approve workflow inside the cluster: an engineer files a request, a different person approves it, access is time-bound and revocable, and every session is recorded and attributable.

Namespaces opt in. Namespaces that do not opt in behave exactly as they do today.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - File, approve and use time-bound access (Priority: P1)

An engineer paged at 03:00 files a request for `exec` into one pod for 30 minutes with a reason. A team lead, from any device, sees the request and approves it. The engineer then runs ordinary `kubectl exec` and gets a shell. When the time is up, or the lead revokes the request, access ends.

**Why this priority**: This is the core loop. Without it nothing else has value; with only it, a team can already remove standing exec from a namespace.

**Independent Test**: In an opted-in namespace with no standing exec rights, file a request as user A, confirm exec is denied, approve as user B, confirm exec works, revoke, confirm exec is denied and any open session is closed.

**Acceptance Scenarios**:

1. **Given** an opted-in namespace and an engineer without standing exec, **When** the engineer tries to exec before approval, **Then** the attempt is denied.
2. **Given** a pending request, **When** a different user holding approval rights in that namespace approves it, **Then** the requester can exec into the covered pod with the approved verbs until the approved duration ends.
3. **Given** a pending request, **When** the requester tries to approve it, **Then** the approval is rejected (identity compared by user UID, not name).
4. **Given** an active request with an open session, **When** it is revoked or expires, **Then** no new sessions are admitted and the open session is closed within 30 seconds.
5. **Given** a request that specifies no duration, **When** it is filed, **Then** it defaults to 1 hour; a duration above 8 hours is rejected.
6. **Given** a client-supplied requester identity in a new request, **When** it is filed, **Then** the stored requester is the authenticated user, not the supplied value.
7. **Given** a namespace that has not opted in, **When** anyone execs, **Then** behaviour is identical to today.
8. **Given** a filing-to-first-shell flow with a responsive approver, **When** timed end to end, **Then** it completes in under two minutes.

---

### User Story 2 - Every session is recorded and reviewable (Priority: P1)

Every session opened under a request is captured: exec/attach record input and output with timestamps; port-forward records connection open/close, port and byte counts. Each session is tied to the request, the requester and the approver. Authorised reviewers replay a session in a terminal with original timing.

**Why this priority**: Recording and attribution are the compliance reason regulated users adopt the feature (Helios).

**Independent Test**: Open an exec session under an approved request, type commands, end it; replay it and confirm the output and timing match; confirm the audit log carries request and approver annotations for the session.

**Acceptance Scenarios**:

1. **Given** an approved request, **When** a session is opened, **Then** a session entry (index, user, verb, target, start time, recording reference) appears on the request and the session is recorded.
2. **Given** two sessions opened at nearly the same moment under one request, **When** both run, **Then** each has a distinct session identity and recording; neither overwrites the other.
3. **Given** a recorded session, **When** an authorised reviewer runs the replay command, **Then** it plays back with the original timing; `--session N` selects a session.
4. **Given** a session, **When** its audit event is examined, **Then** it names the request and the approving user.
5. **Given** the recording cannot be stored, **When** a session is being recorded, **Then** the session is ended rather than continuing unrecorded, and the user is told why.
6. **Given** a slow store write, **When** a session starts, **Then** the first prompt is not delayed by recording bookkeeping.
7. **Given** a request that ended more than the retention period ago (default 30 days), **When** retention is evaluated, **Then** the request and its recordings are removed.

---

### User Story 3 - Single-session and policy-constrained requests (Priority: P2)

A compliance officer requires that requests in cardholder-data namespaces allow exactly one session: one approval, one recorded session. A namespace admin sets a policy that forces a session limit, caps duration, restricts verbs and can disallow node targets.

**Why this priority**: Delivers the "one approval = one session" ask and gives teams self-service guardrails.

**Independent Test**: Set a policy requiring a session limit of 1; confirm a request without one is rejected; open one session and confirm a second is refused, including when started concurrently.

**Acceptance Scenarios**:

1. **Given** a request with a session limit of N, **When** N sessions have been admitted, **Then** the next is refused.
2. **Given** a session limit of 1, **When** two sessions are started simultaneously, **Then** exactly one is admitted.
3. **Given** a session whose connection to the workload fails to establish, **When** counting sessions, **Then** it does not consume the limit.
4. **Given** a namespace policy, **When** a request violates the required session limit, maximum duration or allowed verbs, **Then** it is rejected with a message naming the violated rule.
5. **Given** a policy, **When** it is edited, **Then** it can only tighten; it can never raise the 8-hour maximum or grant verbs the request type does not allow.

---

### User Story 4 - Keep a request current during an incident (Priority: P2)

An incident widens: the engineer needs the worker pods too and another hour. They update the request instead of filing a new one. Narrowing changes (fewer targets or verbs, shorter duration) apply at once. Widening changes require approval by someone other than the requester before they take effect. Open sessions are not interrupted by updates.

**Why this priority**: Saves incident minutes, but must not become a way to bypass approval.

**Independent Test**: Update an active request to add a target; confirm the new target is not accessible until approved; approve; confirm access; confirm a narrowing update is effective immediately; confirm open sessions survive all updates.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester adds a target, adds a verb, or extends the duration, **Then** the widened portion stays pending and grants nothing until an eligible approver other than the requester approves it; the previously approved scope keeps working meanwhile.
2. **Given** an active request, **When** the requester removes a target or verb, or shortens the duration, **Then** the narrowing applies to new sessions immediately.
3. **Given** any update, **When** it is saved, **Then** open sessions are not interrupted by the update itself, and a `RequestUpdated` event with a field-level diff is emitted; approvers see the diff in `kubectl access describe`.
4. **Given** any update, **When** it would change the requester or the total duration beyond 8 hours from approval, **Then** it is rejected.
5. **Given** an active request, **When** the requester runs `kubectl access done`, **Then** the request is revoked.
6. **Given** a user who is not the requester, **When** they try to update the request's spec, **Then** it is rejected.

---

### User Story 5 - Terminal services act for an engineer (Priority: P2)

An engineer requests access in a web console. After approval the console obtains a grant token for the request and opens terminals on the engineer's behalf. The token authorises opening sessions under that request and nothing else.

**Why this priority**: Required by Kestrel and G6; kubectl-only users are unaffected.

**Independent Test**: Mint a token for an approved request, open a session with it, then revoke the request and confirm the same token is refused; confirm the token cannot read or change other resources.

**Acceptance Scenarios**:

1. **Given** an active approved request, **When** the requester asks for a grant token, **Then** one is returned; anyone else, or a request that is not active, is refused.
2. **Given** a grant token, **When** it is used to open a session on a covered pod and verb, **Then** the session is admitted and attributed to the requester and the request.
3. **Given** a token for a request that was revoked, expired, narrowed or exhausted its session limit, **When** it is used, **Then** it is refused; the token never grants more than the live state of the request.
4. **Given** a token, **When** it is used for anything other than opening sessions under its request, **Then** it is refused.
5. **Given** a request extended after the token was minted, **When** the token is used within the extended window, **Then** it still works without reissue, until the token's own expiry.
6. **Given** an API server that has not yet loaded current request state (for example after a restart), **When** a token holder opens a session, **Then** it is refused until state is current; it is never admitted on the strength of the token alone.

---

### User Story 6 - Node-level debugging (Priority: P3)

A researcher's job is stuck on a node. They request access to that node. After approval a debug environment is created on that node and they get a shell in it, with the same environment `kubectl debug node/<name> --profile=sysadmin` provides. When the request ends, the debug environment is removed.

**Why this priority**: Valuable (Umbra) but highest blast radius; ships after the pod flow.

**Independent Test**: File a node-target request, approve it as an eligible approver, confirm a debug pod appears on that node and exec works; revoke and confirm the pod is deleted.

**Acceptance Scenarios**:

1. **Given** a request with a node target and a verb other than exec or attach, **When** it is filed or updated, **Then** it is rejected.
2. **Given** an approved node-target request, **When** approval completes, **Then** a debug pod named `wad-<request>-<node>`, labelled with the request, is created in the request's namespace on that node, including in namespaces enforcing the restricted pod security level.
3. **Given** a request that ends, **When** it expires or is revoked, **Then** its debug pods are deleted.
4. **Given** a namespace admin without cluster-level approval rights, **When** they try to approve a node target, **Then** it is refused (see Assumptions: node approval).
5. **Given** a namespace policy that disallows node targets, **When** one is requested, **Then** it is rejected.

---

### User Story 7 - Notifications and escalation (Priority: P3)

Filing, approval, denial, update and revocation each raise an event on the request, tailed by `kubectl access watch`, and optionally posted as JSON to an operator-configured URL. A sev1 request left unanswered for 10 minutes triggers an escalation event and notification so a human is pulled in.

**Why this priority**: Makes approvers reachable; chat and paging bridges are out of scope.

**Independent Test**: File a sev1 request, leave it 10 minutes, confirm an escalation event and hook delivery occur and that the request is still unapproved.

**Acceptance Scenarios**:

1. **Given** each lifecycle transition, **When** it occurs, **Then** an event is emitted and delivered to the hook if configured.
2. **Given** a sev1 request with no approval or denial for 10 minutes, **When** the timer passes, **Then** an escalation event and hook notification are emitted once; no access is granted.

---

### Edge Cases

- A workload target (Deployment, StatefulSet, DaemonSet, Job) must cover current and future pods, resolved through verified ownership. A pod that merely carries an owner reference to the workload, without the reference matching the live workload's identity, is not covered.
- A pod directly named in the request is deleted and recreated with the same name: covered only if the target name matches; a new request is needed for a differently named pod.
- A user holds two active requests covering the same pod: the most permissive applies, and each session is attributed to exactly one request.
- Session limit reached while a session is open: the open session continues; only new sessions are refused.
- Request expires while the approver is mid-approval: the approval is rejected as the request is no longer pending.
- Approval of an already denied, revoked or expired request is rejected.
- Requester loses their `view` or requester role after approval: access under the approved request stays bound to the request; revocation remains available to approvers.
- Node deleted or drained while a node request is active: the request is marked unusable and the debug pod cleaned up.
- Namespace label removed (leaving JIT mode) while requests are active: new sessions follow RBAC only; recordings and requests stay readable until retention.
- Feature gate disabled after use: no new sessions admitted under requests; existing objects are preserved.
- Deleting a request before retention has elapsed would destroy recordings; deletion by namespace admins and requesters is not permitted until then.
- A recording captures whatever the user typed or displayed, including secrets; access to recordings is therefore restricted (see FR-023).
- Controller unavailable at expiry time: the authorisation decision itself must still deny access after the expiry instant, independent of when expiry bookkeeping runs.

## Requirements *(mandatory)*

### Functional Requirements

**Filing**

- **FR-001**: Any user with permission to create requests in a namespace MUST be able to file one. The requester identity (name, UID, groups) MUST be set by the system from the authenticated caller and MUST be immutable.
- **FR-002**: A request MUST list one or more targets: a named pod, a workload (Deployment, StatefulSet, DaemonSet, Job) whose current and future pods are covered, or a node.
- **FR-003**: A request MUST declare verbs from {exec, attach, portforward}; duration MUST default to 1 hour and MUST NOT exceed 8 hours.
- **FR-004**: A request MUST accept a free-text reason and optional incident reference and severity (sev1–sev4), all shown to approvers.
- **FR-005**: A request MAY declare a maximum number of sessions; unset means unlimited within the duration.

**Approval**

- **FR-006**: Approval and denial MUST go through a dedicated approval path with its own permission, aggregated into the built-in `admin` role for the request's namespace.
- **FR-007**: The approver MUST be a different user (by UID) from the requester. Self-approval MUST be rejected.
- **FR-008**: Every grant of access MUST be backed by approval from a named human other than the requester; no system identity may approve. Approval MUST record approver name, UID and time; access is active from approval time until approval time plus duration.
- **FR-009**: Approved, denied and revoked states MUST be terminal for approval purposes.

**Updates**

- **FR-010**: While active, the requester MUST be able to update their own request. Only the requester may change the spec; approvers may revoke.
- **FR-011**: Updates that narrow access MUST take effect immediately. Updates that widen access (new targets, new verbs, longer duration, a higher or removed session limit) MUST NOT take effect until approved under FR-006–FR-008; the approved scope continues to work meanwhile.
- **FR-012**: Updates MUST NOT by themselves interrupt open sessions, MUST emit a `RequestUpdated` event with a field-level diff, and the diff MUST be visible to approvers.
- **FR-013**: The requester MUST be able to mark the request done, which revokes it.

**Using access**

- **FR-014**: While active, the requester MUST be able to exec, attach and port-forward to covered pods with approved verbs using ordinary kubectl commands, with no new client flags.
- **FR-015**: Access MUST exist only in opted-in namespaces through approved requests. The feature MUST only ever add permission, never remove or override it; the existing authorisers and permissions are unaffected.
- **FR-016**: The feature MUST NOT grant anything other than exec, attach and port-forward on covered pods.
- **FR-017**: A new session MUST be refused once the session limit is reached. Admission MUST be safe under concurrency: simultaneous starts MUST NOT exceed the limit. A slot MUST be released if the connection to the workload never establishes.
- **FR-018**: Revocation and expiry MUST deny new sessions immediately and close open sessions within 30 seconds. Expiry MUST be enforced at decision time, not only by background bookkeeping.

**Node targets**

- **FR-019**: Node targets MUST allow only exec and attach.
- **FR-020**: Approving a node target MUST require cluster-level approval rights, because a node session exposes every tenant's workloads on that node. A namespace approver cannot approve a request containing a node target.
- **FR-021**: On approval, a debug pod MUST be created on the node in the request's namespace using the same environment as `kubectl debug node/<name> --profile=sysadmin`, named `wad-<request>-<node>`, labelled with the request, admitted even where the restricted pod security level is enforced, and deleted when the request ends. Only the access controller's identity is exempted for this purpose, and only for pods created by the controller for approved node requests.

**Recordings**

- **FR-022**: Every session MUST be recorded: exec/attach input, output and errors with timestamps; port-forward open/close, port and byte counts. A session that cannot be recorded MUST be terminated. Each session MUST have a unique identity within its request, even when sessions start concurrently.
- **FR-023**: Recordings MUST be readable only by principals holding an explicit recordings-read permission, aggregated into `admin`. Reading the request itself (status, sessions, events) remains part of `view`. Recording read permission is NOT part of `view`, because recordings can contain secrets typed or displayed in a session. Namespace admins may grant it to incident commanders.
- **FR-024**: A replay command MUST play a recording with original timing and select a session with `--session N`.
- **FR-025**: Recordings MUST be retained for 30 days after the request ends (operator-configurable), then removed together with the request. Requests and recordings MUST NOT be deletable by requesters or namespace admins before retention elapses.
- **FR-026**: Session start and end, approval, update and revocation MUST appear in the audit log; each session's audit event MUST carry request and approver annotations.

**Grant tokens**

- **FR-027**: The requester MUST be able to obtain a grant token for an active request; no one else may. The token MUST authenticate as the requester and be accepted only for opening sessions under its request.
- **FR-028**: A token MUST NOT grant more than the request's live state: revocation, expiry, narrowing and session limits apply to token holders. A token's embedded scope MAY only narrow access. If current request state is unavailable, token sessions MUST be refused.
- **FR-029**: A token MUST remain valid across extensions of the request and expire no later than 8 hours after approval.

**Policy, notification, rollout**

- **FR-030**: A namespace admin MAY define one policy per namespace: required session limit, maximum duration (≤ 8h), allowed verbs, whether node targets are allowed (default allowed, subject to FR-020). A policy MUST be tighten-only relative to platform limits.
- **FR-031**: Filing, approval, denial, update and revocation MUST each emit an event on the request; an optional operator-configured URL MUST receive the same events as JSON. A sev1 request with no approval or denial for 10 minutes MUST produce an escalation event and notification, and MUST NOT be auto-approved.
- **FR-032**: Namespaces opt in with a label set by a cluster operator; the feature is off unless the `WorkloadAccessRequests` feature gate (Alpha, default off) and the authoriser are enabled.
- **FR-033**: Metrics MUST expose request counts by result, approval latency, active sessions and recorded bytes.
- **FR-034**: Built-in roles: `admin` gets full management of requests including approval, revocation and recordings; a new `workload-access-requester` role gets create, read, update and token on requests; `view` gets read on requests but not recordings.
- **FR-035**: A kubectl `access` command group MUST offer request, list, describe, approve, deny, revoke, done, watch and replay, enabled in Alpha only when `KUBECTL_ACCESS=1`.
- **FR-036**: Error messages MUST say what failed and what to do (for example, which rule a policy violation broke).

### Key Entities

- **WorkloadAccessRequest**: A namespaced object that is both request and grant. Holds requester, targets, verbs, duration, session limit, reason, incident reference, severity; and status: conditions, approver, approval time, pending widening, sessions.
- **Session**: One exec/attach/port-forward stream under an approved request, with index, user, verb, target, start time and recording reference.
- **WorkloadAccessRecording**: Ordered chunks of one session's capture, owned by the request, retained per FR-025.
- **WorkloadAccessPolicy**: Optional per-namespace constraints on new requests.
- **Grant token**: A short-lived credential bound to one request for terminal services.
- **Node debug pod**: A privileged pod created for an approved node target.
- **JIT namespace**: A namespace labelled by a cluster operator as requiring this workflow.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With a responsive approver, an engineer goes from filing a request to an open shell in under two minutes in at least 95% of trials.
- **SC-002**: In an opted-in namespace with standing exec removed, 100% of exec/attach/port-forward attempts without an active approved request are denied.
- **SC-003**: 100% of approved requests carry a named human approver different from the requester; zero are approved by a system identity.
- **SC-004**: 100% of admitted sessions have a recording and an audit event naming the request and approver.
- **SC-005**: After revocation or expiry, 100% of open sessions are closed within 30 seconds and no new session is admitted, including via grant tokens.
- **SC-006**: Under concurrent starts, a request with a session limit of N never admits more than N sessions in 1,000 repeated trials.
- **SC-007**: Time to first prompt for a session under a request is not noticeably longer than without the feature (within 250 ms at the median in a like-for-like comparison).
- **SC-008**: Namespaces that have not opted in show no behaviour change in the existing access test suites.
- **SC-009**: No principal without the explicit recordings permission, including ordinary `view` holders, can read a recording; no namespace admin can alter another namespace's requests or access any workload there.
- **SC-010**: Design partners can retire hand-made temporary RoleBindings for shell access in pilot namespaces: zero are needed during pilot incidents.

## Assumptions

- **Scope**: Alpha only. Kubernetes `v1.39`, feature gate default off, no new node-side component. Chat/paging bridges, keystroke filtering/DLP, request templates, object-store recording spillover, and replay `--speed`/search are out of scope.
- **Opt-in and RBAC**: Cluster operators remove standing exec/attach/port-forward from RBAC in JIT namespaces. The feature does not detect or remove them; SC-002 assumes this was done.
- **kubectl location** (PRD open question 1): `kubectl access` lives in kubectl, gated by `KUBECTL_ACCESS=1`.
- **Recording format and chunk size** (open question 3): the 256 KiB compressed chunk size from the PRD is kept for Alpha; spillover is deferred to Beta.
- **Decision — widening updates need approval** (departs from PRD FR-9/FR-10 "takes effect immediately"): letting a requester unilaterally add targets, verbs, node targets or time after approval would defeat the four-eyes goal (G2). Narrowing is immediate; widening is re-approved. Extending duration for an incident therefore costs one approval, much cheaper than a new request. Open sessions are never interrupted by an update.
- **Decision — node approval is cluster-level** (departs from PRD FR-16): "approvable by namespace approver if a pod from the namespace is on the node" lets a team lead gain privileged host access to a shared node, by scheduling one pod on it, and so reach other teams' workloads and secrets. This breaks the stated tenant boundary. Node requests therefore need cluster-level approval. Operators can delegate by binding that permission to a dedicated on-call group. This partly narrows the Umbra goal of avoiding platform tickets; teams still self-serve pod access.
- **Decision — no auto-approval for sev1** (departs from PRD §11): approving as a system identity breaks G2 and the compliance goal of a named human approver. Sev1 requests instead escalate by notification at 10 minutes.
- **Decision — recordings are not part of `view`** (departs from PRD FR-20/§10.1): recordings can contain secrets that `view` does not otherwise expose, which would make `view` an escalation path to Secret contents. Incident commanders get recordings by an explicit grant from a namespace admin. Story-6-style review remains supported.
- **Decision — grant tokens are bounded by live state** (departs from PRD §9 "allows from the token's scope claim" when state is stale): a self-describing token that outlives revocation or authorises while state is unknown would defeat revocation and session limits. Tokens only narrow; stale state means refusal. Token lifetime of approval + 8 hours stays.
- **Decision — retention integrity**: admins and requesters cannot delete a request or its recordings before retention elapses, since deleting the request would otherwise erase the audit evidence.
- **Decision — session counting**: a session counts against the limit once admitted, and the slot is released if the connection fails to establish, so a failed attempt does not burn a single-session approval.
- **Decision — recording failure is fail-closed**: a session that cannot be recorded is ended, consistent with G4; start-up bookkeeping stays off the prompt path (G5).
- **Overlapping requests**: if several active requests cover a pod, any one that permits the action is sufficient.
- **Dependencies**: existing authorisation chain, pod streaming, service-account token signing, audit logging, event recording, and pod security admission defaults. The PRD milestone dates are taken as given.
