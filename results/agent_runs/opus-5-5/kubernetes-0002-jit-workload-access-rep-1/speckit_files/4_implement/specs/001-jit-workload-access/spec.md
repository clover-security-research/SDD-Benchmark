# Feature Specification: Just-in-Time Workload Access

**Feature Branch**: `001-jit-workload-access`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`) — a built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response. Target: KEP Alpha in v1.39 behind feature gate `WorkloadAccessRequests` (off by default)."

## Overview

Kubernetes access control today is standing by construction: a group either holds `pods/exec` in a namespace or it does not. Platform teams that want "no standing shell in production" fill the gap with external bastions or bots that create and forget RoleBindings (Northwind: 1,140 temporary bindings in H2, 212 never removed), and on-call engineers wait on cluster-level staff for access (31% of P1 incidents at two design partners had >15 minutes from page to first shell).

This feature adds an in-cluster request → independent approval → time-bound access → recorded session workflow. A single `WorkloadAccessRequest` object is both the request and, once approved, the grant (same mental model as `CertificateSigningRequest`).

### Security invariants (apply to every requirement below)

The PRD's goals G1 (no standing access), G2 (four-eyes), G3 (teams self-serve without crossing tenant boundaries) and G4 (every session recorded) are treated as invariants. Where a PRD mechanism would let one person — or one namespace admin — defeat an invariant, this spec keeps the PRD's intent but changes the mechanism, and records the change under **Assumptions → Deviations from the PRD**. In short:

- **I-1 Four-eyes is never bypassed.** No path (update, escalation, token) grants a requester more access than a second human approved.
- **I-2 Tenant boundary holds.** Nothing approvable by a namespace admin yields control over a node, another namespace, or cluster-scoped state.
- **I-3 Access ends when the request ends.** Revocation and expiry apply to every credential and every session derived from a request.
- **I-4 No unrecorded session.** If a session cannot be recorded, it does not run.
- **I-5 Recordings are evidence.** They are readable only by people entitled to see session content, and cannot be altered or deleted by the people they record or by the namespace they record.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request, approve and use time-bound exec in a JIT namespace (Priority: P1)

An engineer paged at 03:00 files a request (`kubectl access request -n payments --pod payments-api-7f9c --verb exec --for 30m --reason "INC-4821 latency"`). Their team lead — a different person with approval rights in `payments` — sees it, approves it from wherever they are, and the engineer runs an ordinary `kubectl exec`. When the 30 minutes pass, access ends on its own.

**Why this priority**: This is the core loop. Without it nothing else exists, and it alone lets a platform team remove standing exec from a namespace (G1, G2, G3, G5).

**Independent Test**: In a JIT-labelled namespace where the engineer has only `view` + `workload-access-requester`, verify exec is denied before approval, allowed after approval for the named pod and verb only, and denied again after expiry.

**Acceptance Scenarios**:

1. **Given** a JIT namespace and an engineer with no standing exec, **When** they `kubectl exec` without an approved request, **Then** the call is denied with a message naming the missing request and pointing at `kubectl access request`.
2. **Given** a pending request, **When** the requester tries to approve it themselves (by any identity that maps to the same human: same UID, or same username when UID is absent), **Then** approval is rejected with an error stating self-approval is not allowed.
3. **Given** a pending request, **When** a namespace admin of that namespace approves it, **Then** the request records the approver's username and UID and approval time, and the requester can exec to the named pod with the approved verb within seconds.
4. **Given** an approved request for `exec` on pod A, **When** the requester tries `attach` on pod A or `exec` on pod B, **Then** both are denied.
5. **Given** an approved request, **When** another user (not the requester) tries to exec to a covered pod, **Then** it is denied; the grant applies only to the requester.
6. **Given** an approved 30-minute request, **When** 30 minutes have elapsed since approval, **Then** new sessions are refused and open sessions are closed within 30 seconds.
7. **Given** a namespace that is *not* JIT-labelled, **When** any user execs, **Then** behaviour is identical to today (RBAC alone decides).
8. **Given** a request targeting a Deployment, **When** a new pod of that Deployment appears during the request window, **Then** it is covered; **and when** a pod merely *claims* to belong to that Deployment (e.g. a hand-made pod with a forged owner reference) **Then** it is not covered.

---

### User Story 2 - Every session is recorded and reviewable by the right people (Priority: P1)

A Helios compliance officer needs every production session tied to a named approver and captured. An incident commander writing the post-incident review replays what the responder did (`kubectl access replay <request> [--session N]`).

**Why this priority**: Recording is half of the Helios ask and the main reason to prefer this over a hand-made RoleBinding (G4). Shipping access without recording would be a regression versus bastions.

**Independent Test**: Open two exec sessions and one port-forward under one request; verify three distinct recordings exist, each attributed to request, requester and approver, replay with original timing, and are unreadable to a plain `view` user unless granted the recording-reader role.

**Acceptance Scenarios**:

1. **Given** an exec or attach session, **When** it ends, **Then** its stdin, stdout and stderr are stored with timestamps and replay in the terminal with original timing.
2. **Given** a port-forward session, **When** it ends, **Then** connection open/close times, port and byte counts are stored (payload is not).
3. **Given** two sessions opened concurrently under the same request, **When** both are recorded, **Then** each has its own unique session identity and its own complete recording; neither overwrites or interleaves with the other.
4. **Given** the recording store is unavailable or rejects writes, **When** a session is being opened, **Then** the session is refused; **and when** recording fails mid-session, **Then** the session is closed within 30 seconds with a message stating recording failed.
5. **Given** a user with only `view` in the namespace, **When** they try to read recording content, **Then** access is denied; they can still see the request, its status and session metadata (who, when, which target, which verb).
6. **Given** a user holding the recording-reader role (granted by default to namespace admins and assignable to incident commanders/auditors), **When** they replay a recording, **Then** it succeeds and the read is itself audit-logged.
7. **Given** a recorded session, **When** the requester or a namespace admin tries to modify or delete a recording, or delete the request before retention ends, **Then** the action is denied.

---

### User Story 3 - Team lead manages pending and active requests (Priority: P2)

A team lead lists pending requests (`kubectl access list -n payments`), inspects one (`kubectl access describe`), approves or denies it, and revokes it when the incident closes. The requester can end their own request early (`kubectl access done`).

**Why this priority**: Needed for the full lifecycle; the P1 slice can be exercised with raw API calls, but humans need this to operate it.

**Independent Test**: As a namespace admin, list, describe, approve, deny and revoke requests; verify each transition, its Event, and its audit entry.

**Acceptance Scenarios**:

1. **Given** pending requests in a namespace, **When** the team lead lists them, **Then** they see requester, targets, verbs, duration, reason, incident ref, severity, max sessions and age.
2. **Given** an active request with an open session, **When** the team lead revokes it, **Then** no new sessions are admitted and the open session is closed within 30 seconds.
3. **Given** an active request, **When** the requester runs `kubectl access done`, **Then** it is revoked with the same effect as above.
4. **Given** a denied, revoked or expired request, **When** anyone tries to approve it, **Then** the action is rejected; ended requests are terminal.
5. **Given** a team lead with `admin` in namespace `payments` only, **When** they try to approve a request in namespace `search`, **Then** it is denied.
6. **Given** any filing, approval, denial, update, revocation, expiry, session start or session end, **Then** a Kubernetes Event is emitted on the request and `kubectl access watch` shows it.

---

### User Story 4 - Requester adapts a live request as the incident changes shape (Priority: P2)

The incident turns out to involve worker pods too. The engineer adds the `payments-worker` Deployment and asks for an extra hour on the same request, without refiling. Their team lead approves the change from their phone; existing sessions keep running throughout.

**Why this priority**: Refiling costs the minutes G5 is trying to save. But growing access is new access, so it must be approved (I-1).

**Independent Test**: On an active request, shrink scope (remove a target, drop a verb, shorten duration) and verify it applies immediately; grow scope (add target, add verb, extend duration, raise max sessions) and verify it stays pending, the previously approved scope stays usable, and the growth applies only after a second-person approval.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester removes a target, removes a verb, shortens the duration or lowers max sessions, **Then** the change takes effect immediately without approval, and open sessions that are no longer covered are closed within 30 seconds.
2. **Given** an active request, **When** the requester adds a target, adds a verb, extends the duration or raises/unsets max sessions, **Then** the change is recorded as a *pending amendment*; the previously approved scope remains usable unchanged; and the expanded scope is not usable until approved.
3. **Given** a pending amendment, **When** a different eligible approver approves it, **Then** the expanded scope becomes usable immediately and open sessions are not interrupted.
4. **Given** a pending amendment, **When** the requester tries to approve it, **Then** it is rejected as self-approval.
5. **Given** any change to the request, **Then** a `RequestUpdated` Event with a field-level diff is emitted and `kubectl access describe` shows the diff and whether it is pending or applied.
6. **Given** an extension, **When** approved, **Then** total active time measured from the original approval never exceeds 8 hours (or the namespace policy maximum, if lower).

---

### User Story 5 - Namespace enforces single-session, one-approval-one-session policy (Priority: P2)

A Helios compliance officer requires that requests in cardholder-data namespaces carry `maxSessions: 1`: one approval yields exactly one recorded session.

**Why this priority**: Direct design-partner requirement; enforceable only if the session limit is exact under concurrency.

**Independent Test**: With a policy requiring max sessions and `maxSessions: 1`, fire many concurrent session attempts under one approved request and verify exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** a namespace policy requiring max sessions, **When** a request is filed without it, **Then** it is rejected with a message naming the policy and the missing field.
2. **Given** an approved request with `maxSessions: 1`, **When** N session attempts arrive concurrently (including across multiple API servers), **Then** exactly one is admitted and the rest are refused with a message stating the session limit is reached.
3. **Given** a request whose limit has been reached, **When** a session closes, **Then** the count does not decrease; the limit counts sessions opened, not sessions currently open.
4. **Given** a namespace policy, **When** a request exceeds its `maxDuration` or uses a verb outside `allowedVerbs`, **Then** it is rejected at filing (and at amendment) with a message naming the violated field.

---

### User Story 6 - Terminal service opens sessions for an engineer (Priority: P3)

A Kestrel engineer clicks "Request access" in the company web console. After approval, the console obtains a grant credential for that request and opens a terminal on the engineer's behalf. If the request is extended, the console keeps working without being handed a new credential; if it is revoked or expires, the console's sessions end.

**Why this priority**: Required for one design partner and any runbook bot (G6), but the kubectl path delivers the core value without it.

**Independent Test**: Mint a grant credential, use it from a separate client to exec; verify it works only within the request's current approved scope, stops working within 30 seconds of revoke/expiry, keeps working across an approved extension, and cannot be used for anything but session creation under that request.

**Acceptance Scenarios**:

1. **Given** an active request, **When** the requester (and only the requester) asks for a grant credential, **Then** one is issued, bound to that request.
2. **Given** a grant credential, **When** it is used for any action other than opening an exec/attach/port-forward session to a target covered by its request (e.g. reading Secrets, listing pods, filing new requests), **Then** the action is denied, even if the requester's own identity would be allowed.
3. **Given** a grant credential, **When** its request is revoked, expires, or has a target/verb removed, **Then** sessions using it are refused for the removed scope within 30 seconds and open sessions are closed within 30 seconds.
4. **Given** a grant credential and an approved extension, **When** the original end time passes, **Then** the credential keeps working until the new end time without reissue.
5. **Given** an API server that has just restarted and has not yet caught up on request state, **When** a grant credential is presented, **Then** the session is refused with a retryable message — it is never allowed on the strength of the credential alone.
6. **Given** a grant credential, **Then** it is never valid past the request's maximum possible end (approval + 8h) and is invalid immediately once its request ends.

---

### User Story 7 - Node-level debugging (Priority: P3)

An Umbra researcher's training job is stuck on node `gpu-a17`. They request node access, an approver with authority over the node approves, and the researcher gets a shell on the node with the host environment they know from `kubectl debug node/... --profile=sysadmin` to read driver logs.

**Why this priority**: Real need (half of Umbra's incidents), but node access is root on shared infrastructure and is the riskiest part of the feature; it ships last and is separately disable-able.

**Independent Test**: File a node-target request, verify a namespace admin cannot approve it, verify a cluster-level approver can, verify the debug environment appears only after approval, is usable only by the requester, is recorded, and is removed when the request ends.

**Acceptance Scenarios**:

1. **Given** a request with a Node target, **When** verbs other than `exec`/`attach` are requested, **Then** filing is rejected.
2. **Given** a Node-target request, **When** a namespace admin (without cluster-level approval rights) tries to approve it — regardless of which pods run on the node — **Then** approval is rejected with a message stating node targets need a cluster-level approver.
3. **Given** a Node-target request, **When** a holder of cluster-scoped approval rights (cluster operator or a designated node-access approver group) approves it, **Then** a node debug environment is created on that node and the requester can exec/attach into it under the request, recorded like any other session.
4. **Given** an active node debug environment, **When** anyone other than the requester — including namespace admins with standing exec in their own namespace — tries to exec, attach, modify or delete it, **Then** it is denied.
5. **Given** a node debug environment, **When** the request ends (expiry, revocation, done), **Then** the environment is removed within 60 seconds.
6. **Given** a namespace policy with `allowNodeTargets: false`, **When** a node-target request is filed, **Then** it is rejected.
7. **Given** the debug environment, **Then** no blanket admission exemption is granted that would let any other workload bypass the cluster's Pod Security enforcement.

---

### Edge Cases

- **Request object deleted while active**: deletion is refused while the request is active or within recording retention (except by cluster-scoped administrators); otherwise access ends as if revoked.
- **Requester's identity changes** (removed from groups, account disabled): sessions are authorized against the requester's *current* authenticated identity; group membership captured at filing is informational only and never widens access.
- **Approver loses approval rights before approving**: approval is checked at approval time; a stale approval UI does not help.
- **Approver identity without UID** (some authenticators): self-approval is checked by UID when both have one, otherwise by username; if neither comparison is possible, approval is rejected.
- **Approval by a non-human or requester-controlled identity** (e.g. a service account in the same namespace): service accounts cannot approve unless the cluster operator explicitly grants them; approvals are attributed to the approving identity in audit, satisfying "named human" only when that identity is a human user.
- **Clock skew between API servers**: expiry is enforced against the approval time recorded by the server; a ≤30 s enforcement window is accepted.
- **Pod covered by a workload target is re-parented** (owner reference changed): coverage is re-evaluated at every session start against the verified controller chain.
- **Namespace JIT label removed** while requests are active: requests stop being needed (RBAC decides again); existing sessions are not interrupted; recordings are retained.
- **Feature gate turned off** while requests exist: new sessions follow plain RBAC; stored requests and recordings are retained and readable once the gate is re-enabled.
- **Very long or chatty sessions**: recordings are split into bounded chunks; per-session and per-namespace recording size caps apply; when a cap is hit the session is closed with a message (never continued unrecorded).
- **Multiple active requests cover the same pod**: the session is attributed to exactly one request (deterministically chosen, e.g. the earliest-approved request that covers it) and counts against that request's limit only.
- **Requester files a sev1 and no approver responds**: the system escalates by notification (Events + hook) to the namespace's approvers and to cluster-level approvers; it never self-approves.
- **Port-forward to a pod that becomes uncovered mid-stream** (amendment removed it): stream closed within 30 s.
- **WorkloadAccessPolicy changed while requests active**: applies to new requests and new amendments; it does not retroactively tighten or loosen active approvals, except that `allowNodeTargets: false` or a reduced `maxDuration` may be applied to active requests by a cluster-scoped admin via revocation.

## Requirements *(mandatory)*

### Functional Requirements

#### Scope and enablement

- **FR-001**: The feature MUST be off unless the cluster operator enables the `WorkloadAccessRequests` feature gate on the API server and controller manager and adds the workload-access authorization step to the authorization chain.
- **FR-002**: A namespace MUST be in JIT mode only when labelled `access.k8s.io/mode=jit`; setting or removing the label MUST require cluster-scoped namespace update rights (namespace admins cannot opt their namespace in or out).
- **FR-003**: In non-JIT namespaces the feature MUST NOT change any authorization outcome.
- **FR-004**: The workload-access authorization step MUST only ever allow or abstain; it MUST NOT deny, and MUST allow only `exec`, `attach` and `portforward` session creation on covered targets. It MUST NOT grant any other permission on pods, Secrets, ConfigMaps or any other resource.
- **FR-005**: The project MUST ship an operator migration guide describing how to remove standing `pods/exec|attach|portforward` grants in JIT namespaces, plus a way for the operator to list subjects that still hold standing session access in JIT namespaces (the feature's guarantees depend on these being removed).

#### Filing a request

- **FR-006**: Any user with `create` on `workloadaccessrequests` in a namespace MUST be able to file a request. The requester identity (username, UID, groups) MUST be set by the server from the authenticated caller, MUST NOT be settable by the client, and MUST be immutable.
- **FR-007**: A request MUST list one or more targets. A target MUST be one of: a Pod by name; a workload (Deployment, StatefulSet, DaemonSet, Job) by name, covering its current and future pods; or a Node (see FR-034–FR-041).
- **FR-008**: Workload coverage MUST be determined by the pod's verified controller chain (each owner reference resolves to an existing object with matching UID and controller flag), not by labels or unverified owner references.
- **FR-009**: Requested verbs MUST be a non-empty subset of {`exec`, `attach`, `portforward`}.
- **FR-010**: Duration MUST default to 1 hour and MUST NOT exceed 8 hours, or the namespace policy maximum if lower.
- **FR-011**: A request MUST carry a free-text reason (required, non-empty) and MAY carry an incident reference and a severity (`sev1`–`sev4`); all are shown to approvers.
- **FR-012**: A request MAY set max sessions (≥1). Unset means unlimited within the duration unless the namespace policy requires a value.

#### Approval

- **FR-013**: Requests MUST be approved or denied only through a dedicated approval action that requires the `approve` permission on the approval subresource in the request's namespace. This permission MUST be aggregated into the built-in `admin` role.
- **FR-014**: The approver MUST be a different identity from the requester (compared by UID; by username when UID is absent; rejected if neither can be compared). Self-approval MUST be rejected with an explanatory error.
- **FR-015**: On approval the system MUST record the approver (username, UID) and approval time. The request MUST be active from approval until approval + approved duration.
- **FR-016**: Denied, revoked and expired requests MUST be terminal and MUST NOT be re-approvable.
- **FR-017**: Only the approval action (approvers), the access controller and the session recorder MUST be able to write request status. The built-in `admin` role MUST NOT be able to write status directly (so it cannot forge approvals, reset session counts or erase session history).
- **FR-018**: The system MUST NOT approve any request automatically. For a `sev1` request with no decision after 10 minutes, the system MUST emit an escalation Event and notification-hook message addressed to the namespace's approvers and to cluster-level approvers, and repeat it every 10 minutes until decided or withdrawn.

#### Amending an active request

- **FR-019**: The requester MUST be able to amend their own request while it is pending or active. Other users with update rights MUST NOT be able to amend another user's request.
- **FR-020**: Scope-reducing amendments (remove target, remove verb, shorten duration, lower max sessions) MUST take effect immediately without approval.
- **FR-021**: Scope-expanding amendments (add target, add verb, extend duration, raise or unset max sessions) MUST be held as a pending amendment requiring approval under the same rules as the original request (FR-013, FR-014, and FR-036 for node targets). Until approved, only the previously approved scope MUST be usable.
- **FR-022**: Applying any amendment MUST NOT interrupt open sessions that remain covered. Sessions no longer covered after a reduction MUST be closed within 30 seconds.
- **FR-023**: Every amendment MUST emit a `RequestUpdated` Event with a field-level diff and its state (applied / pending approval), and `kubectl access describe` MUST show the diff.
- **FR-024**: Total active time MUST never exceed 8 hours from the original approval, regardless of the number of extensions.
- **FR-025**: The requester MUST be able to end their request (`kubectl access done`), with the same effect as revocation.

#### Using access

- **FR-026**: While a request is active, its requester (and only its requester, authenticated as themselves or via the request's grant credential) MUST be able to open `exec`, `attach` and `port-forward` sessions to covered targets with approved verbs using unmodified kubectl commands.
- **FR-027**: When max sessions is set, the system MUST guarantee that no more than that number of sessions are ever opened under the request, including under concurrent attempts against multiple API servers. A session slot MUST be durably reserved before the session stream is established; if the reservation cannot be made, the session MUST be refused.
- **FR-028**: Each session MUST receive a unique, stable identity within its request at reservation time; the identity MUST NOT depend on how many sessions a given server happened to observe.
- **FR-029**: Revocation, expiry, and request completion MUST cause new sessions to be refused immediately (within the propagation window) and open sessions of that request to be closed within 30 seconds.
- **FR-030**: When the server cannot determine the current state of a request (e.g., not yet synchronised after restart), session creation under the feature MUST be refused with a retryable error; it MUST NOT fall back to allowing.
- **FR-031**: A denied session attempt in a JIT namespace MUST return an actionable message (no active request covers this pod/verb; limit reached; request expired at T; etc.).

#### Grant credentials for terminal services

- **FR-032**: The requester (only) of an active request MUST be able to obtain a grant credential bound to that request. Issuance MUST be audit-logged.
- **FR-033**: A grant credential MUST:
  - (a) authenticate as the requester, marked as acting under that specific request;
  - (b) be usable only to open exec/attach/port-forward sessions authorised by that request (every other action denied);
  - (c) be authorised against the request's *current* state on every use — never solely from scope embedded in the credential;
  - (d) stop working within 30 seconds of the request ending, and never be valid past approval + 8 hours;
  - (e) keep working across approved extensions without reissue;
  - (f) be revocable as a set (all credentials for a request) by revoking the request.

#### Node targets

- **FR-034**: A Node target MUST only allow `exec` and `attach`.
- **FR-035**: Node targets MUST be rejectable per namespace via policy (`allowNodeTargets`), and the cluster operator MUST be able to disable node targets cluster-wide.
- **FR-036**: A request (or amendment) containing a Node target MUST require approval from an identity holding the approval permission at cluster scope (cluster operator or an operator-designated node-access approver group). Namespace-scoped approval rights MUST NOT suffice, regardless of which pods are running on the node.
- **FR-037**: On approval of a Node target, the system MUST provide a node debug environment on that node equivalent to `kubectl debug node/<name> --profile=sysadmin` (host PID, host network, privileged, host filesystem at `/host`).
- **FR-038**: The node debug environment MUST be placed where namespace admins and other namespace members have no standing rights over it (e.g., a dedicated system namespace controlled by the cluster operator), and MUST be reachable only by the requester under the request.
- **FR-039**: Creating the node debug environment MUST NOT require a blanket Pod Security exemption that other users or workloads could use; any exemption MUST be scoped to the dedicated location in FR-038 and configured explicitly by the cluster operator.
- **FR-040**: The node debug environment MUST be removed within 60 seconds after its request ends, and MUST be labelled with the request it belongs to.
- **FR-041**: Node sessions MUST be recorded exactly like pod sessions.

#### Recording

- **FR-042**: Every session admitted under the feature MUST be recorded. Exec and attach MUST record stdin, stdout and stderr with timestamps; port-forward MUST record connection open/close, port and byte counts.
- **FR-043**: Recording MUST fail closed: if the recording cannot be started, the session MUST be refused; if recording fails mid-session, the session MUST be closed within 30 seconds with a message stating why.
- **FR-044**: Recording MUST NOT add more than 1 second to time-to-first-prompt at p95, and routine bookkeeping (status updates, chunk writes) MUST NOT interrupt a healthy session.
- **FR-045**: Each recording MUST be attributable to request, session identity, requester, approver(s) in force at session start, target and verb.
- **FR-046**: `kubectl access replay <request> [--session N]` MUST replay exec/attach recordings with original timing and show port-forward metadata.
- **FR-047**: Recording content MUST be readable only by holders of a dedicated recording-read permission, which MUST be aggregated into `admin` and grantable separately (e.g., to incident commanders or auditors). It MUST NOT be aggregated into `view`. Session metadata (who, when, target, verb, duration) MUST remain visible to `view`.
- **FR-048**: Every read of recording content MUST be audit-logged with the reader's identity.
- **FR-049**: Recordings MUST be immutable after write and MUST NOT be modifiable or deletable by the requester, approvers or namespace admins. Requests with recordings MUST NOT be deletable before retention ends except by cluster-scoped administrators.
- **FR-050**: Recordings MUST be retained for 30 days after the request ends by default (operator-configurable), then removed together with their request.
- **FR-051**: The cluster operator MUST be able to set per-session and per-namespace recording size limits; reaching a limit closes the session (FR-043) rather than continuing unrecorded.

#### Namespace policy

- **FR-052**: A namespace admin MUST be able to define at most one policy per namespace with: require max sessions, max duration (≤ 8h), allowed verbs, allow node targets (default `true`, still subject to FR-035/FR-036).
- **FR-053**: Policy MUST be enforced at filing and at amendment.
- **FR-054**: The cluster operator MUST be able to set cluster-wide ceilings that namespace policy can only tighten.

#### Roles

- **FR-055**: Built-in role changes:
  - `admin` (aggregated): create/get/list/watch/update/patch/delete on requests (delete subject to FR-049), `approve` on the approval subresource (namespace scope), revoke, read recordings, manage namespace policy. **No** direct status writes.
  - `workload-access-requester` (new ClusterRole, bound per namespace): create/get/list/watch on requests; update/patch limited by FR-019 to own requests; create grant credentials for own active requests.
  - `view` (aggregated): get/list/watch on requests and session metadata. **No** recording content.
  - New `workload-access-recording-reader` role: read recording content.
  - Cluster-scoped node-access approval is not aggregated into any built-in role other than `cluster-admin`.

#### Notifications and observability

- **FR-056**: Filing, approval, denial, amendment (pending/applied), revocation, expiry, completion, escalation, session start and session end MUST each emit a Kubernetes Event on the request; `kubectl access watch` MUST tail them.
- **FR-057**: The operator MAY configure one cluster-wide notification hook that receives the same events as structured messages. Messages MUST NOT include recording content.
- **FR-058**: The system MUST expose request counts by result, approval latency, active sessions and recorded bytes as metrics.
- **FR-059**: Approval, amendment, revocation, credential issuance, recording reads, and session start/end MUST appear in the API server audit log at Metadata level; each session-creation audit event MUST be annotated with the request identity and approver.

#### CLI

- **FR-060**: kubectl MUST provide `access request | list | describe | approve | deny | revoke | done | watch | replay` subcommands. For Alpha they live in kubectl behind `KUBECTL_ACCESS=1`.

### Key Entities *(include if feature involves data)*

- **WorkloadAccessRequest** (namespaced): the request and, once approved, the grant. Holds requester (server-set), targets, verbs, duration, reason, incident ref, severity, max sessions; status holds conditions (Pending/Approved/Denied/Revoked/Expired), approver and approval time, pending amendment (if any) with its approver, and the session list (unique session identity, user, verb, target, start/end, recording reference).
- **Amendment**: a proposed change to an active request; reducing changes applied immediately, expanding changes pending a second-person approval. Each has a diff, author, time and approval state.
- **Session**: one exec/attach/port-forward stream admitted under a request; has a unique identity reserved before the stream starts and counts toward max sessions.
- **WorkloadAccessRecording**: immutable content of one session (stdin/stdout/stderr with timing, or port-forward metadata), split into bounded chunks; owned by its request; readable only with recording-read permission.
- **WorkloadAccessPolicy** (one per namespace): require max sessions, max duration, allowed verbs, allow node targets; bounded by cluster-wide ceilings.
- **Grant credential**: short-lived credential bound to one request, authenticating as the requester for session creation only, always checked against live request state.
- **Node debug environment**: a privileged per-request, per-node debugging workload located outside tenant namespaces, removed when the request ends.
- **JIT namespace**: a namespace labelled `access.k8s.io/mode=jit` by the cluster operator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An engineer can file a request, have it approved by a teammate, and be in a shell in under 2 minutes end-to-end (excluding human decision time beyond 30 s), measured at p90 in design-partner preview.
- **SC-002**: Time from approval to usable access is under 5 seconds at p95; time from revoke/expiry to all affected sessions closed is under 30 seconds at p99.
- **SC-003**: In JIT namespaces at design partners, 0 sessions occur without an approved request by a second person, verified by audit-log reconciliation over the preview period.
- **SC-004**: 100% of sessions admitted under the feature have a complete, replayable recording attributable to request, requester and approver; 0 sessions run unrecorded (verified by fault injection on the recording store).
- **SC-005**: With `maxSessions: 1` and 100 concurrent session attempts across 3 API servers, exactly 1 session is admitted in 100% of 1,000 trial runs.
- **SC-006**: A namespace admin can approve 0 node-target requests and 0 requests in namespaces they don't administer (verified by authorization tests).
- **SC-007**: A grant credential is unusable for any non-session action and stops working within 30 seconds of request end in 100% of tests, including immediately after API server restart.
- **SC-008**: Northwind's count of hand-made temporary exec RoleBindings in onboarded namespaces drops by at least 90% within one quarter of preview.
- **SC-009**: Page-to-first-shell exceeding 15 minutes falls from 31% of P1 incidents to under 5% at Northwind and Helios in onboarded namespaces.
- **SC-010**: Recording adds ≤1 s to time-to-first-prompt at p95 and causes 0 interruptions of healthy sessions over the preview period.
- **SC-011**: Helios's auditors accept the in-cluster approval and recording trail as replacing their bastion + spreadsheet process for at least one cardholder-data namespace.

## Assumptions

### Decisions made in place of clarification (nobody available to answer)

- **Spec directory / branch**: spec lives at `specs/001-jit-workload-access`; no git branch was created (no `before_specify` hook is registered).
- **CLI placement (PRD open question 1)**: `kubectl access` ships in kubectl behind `KUBECTL_ACCESS=1` for Alpha, following the PRD's stated leaning.
- **Replay `--speed`/search (open question 4)**: out of scope for Alpha; replay uses original timing only.
- **Templates (open question 2)** and **external object storage for recordings (open question 3)**: deferred to Beta. Alpha stores recordings in-cluster in bounded chunks (PRD suggests 256 KiB) with the size caps in FR-051.
- **Reason** is required (PRD calls it free text, not optional); approvers need it and the audit trail is worse without it.
- **Session limit counts opened sessions**, not concurrently open ones (PRD: "once that many sessions have been opened").
- **Multiple covering requests**: one session is attributed to exactly one request, chosen deterministically.
- **Expiry enforcement window**: 30 seconds, the same bound the PRD sets for revocation.

### Deviations from the PRD (security)

Each item below keeps the PRD's goal but changes a mechanism that, as written, would break one of the PRD's own goals. These should be confirmed with the eng lead and sig-auth during KEP review.

1. **Amendments (PRD FR-9/FR-10)**: PRD lets the requester add targets, add verbs and extend duration on an active request with immediate effect. That lets a single person turn an approved 30-minute exec on one pod into 8 hours on every workload in the namespace without a second person — defeating G2. *Decision*: reductions immediate; expansions need second-person approval while the already-approved scope keeps working (FR-020–FR-022). This still meets G5: no refiling, no session interruption, and the approval is a single tap.
2. **Node target approval (PRD FR-16)**: PRD lets a namespace admin approve node access if any pod from their namespace runs on the node. The debug environment is privileged with host PID/network/filesystem — root on a node shared with other tenants — and a team can place a pod on almost any node to qualify. That breaks the tenant boundary in §3 ("one team lead must not be able to affect another team's workloads"). *Decision*: node targets always need cluster-scoped approval (FR-036). The cluster operator can delegate this to an on-call node-access approver group so Umbra still avoids tickets, but not to tenant admins. The "self-service" part of G3 is met for pod/workload targets only.
3. **Node debug pod placement and PSA exemption (PRD §8.3)**: PRD creates the privileged pod in the tenant namespace and adds the controller's service account to the default Pod Security exemptions. In the tenant namespace, anyone with standing exec/pod rights there (e.g., namespace admins in non-JIT setups, or the `admin` role) could exec into a privileged host-root pod; and a cluster-wide user exemption is broad. *Decision*: place it in a dedicated operator-controlled namespace, reachable only by the requester under the request; no blanket exemption shipped by default (FR-038, FR-039).
4. **Recording visibility (PRD FR-20)**: PRD makes recordings readable by `view`. Recordings capture stdin/stdout — typed passwords, printed environment variables, tokens, customer data — while `view` deliberately excludes Secrets. Giving it to support staff and neighbouring teams would leak exactly what `view` withholds. *Decision*: session metadata visible to `view`; content readable via a separate recording-reader role, aggregated into `admin` and grantable to incident commanders (FR-047). User story 6 is still met by granting that role.
5. **Session counting and indexing (PRD §7.1, §7.2)**: PRD checks `maxSessions` against a cached session count and appends the session to status asynchronously, naming recordings by `len(status.sessions)` as seen by the recorder. Concurrent or multi-server sessions would all see the same count, so `maxSessions: 1` can be exceeded (breaking Helios's "one approval, one session") and recordings of concurrent sessions would collide on the same name and overwrite each other (breaking G4). *Decision*: reserve a unique session slot durably before the stream opens (FR-027, FR-028). Keeping this off the interactive path after the stream starts still meets G5; the reservation adds a single write before the prompt, budgeted in FR-044.
6. **Grant token validity (PRD §9)**: PRD signs tokens with `exp = approvedAt + 8h` and lets the authorizer allow based on the token's embedded scope when request state is unavailable. That means a revoked or expired 30-minute request still yields up to 8 hours of access, and scope removals do nothing for the token holder — defeating G1 and FR-14. *Decision*: tokens are always checked against live request state; when state is unknown, refuse with a retryable error (FR-030, FR-033). Extensions still work without reissue because the live state is consulted. Tokens are also restricted to session creation only, so a leaked console credential cannot read Secrets as the engineer.
7. **sev1 auto-approval (PRD §11)**: PRD auto-approves sev1 requests after 10 minutes. Severity is set by the requester, so any requester could self-approve by filing sev1 and waiting — defeating G2 and Helios's "named approver" requirement. *Decision*: escalate by repeated notification to namespace and cluster-level approvers; never auto-approve (FR-018). Operators who need a true break-glass path keep using cluster-admin, which is already audited.
8. **Status write rights (PRD §10.1)**: PRD gives `admin` "everything" on requests. That would include direct status writes, letting a namespace admin forge an approval for their own request (bypassing the self-approval check), reset the session list to bypass `maxSessions`, or erase session history. *Decision*: status is written only by approvals, the controller and the recorder (FR-017).
9. **Recording tamper resistance (PRD §8.2)**: PRD ties recording lifetime to the request via owner references, and `admin` can delete requests, so evidence could be destroyed immediately after a session. *Decision*: requests with recordings are not deletable before retention except by cluster-scoped admins; recordings are immutable (FR-049).
10. **Requester identity**: PRD records requester groups at filing. *Decision*: authorization uses the caller's live identity; stored groups are informational (Edge Cases).
11. **Workload coverage**: PRD resolves workload targets through owner references. *Decision*: only verified controller chains count, so a hand-made pod with a forged owner reference is not covered (FR-008).

### Dependencies and environment

- Clusters have a working audit log and event pipeline; the recording store has capacity for the configured retention.
- Cluster operators complete onboarding: remove standing session RBAC in JIT namespaces (FR-005) and, if node targets are used, designate cluster-level node-access approvers and the dedicated debug namespace.
- Approvers authenticate as named human users for G2's "named human" attribution; the feature records whichever identity approved.
- Milestones per PRD: KEP merged 2026-12-19, Alpha code freeze 2027-02-12, preview 2027-03-01, v1.39 Alpha 2027-04-14, Beta target v1.41.

### Out of scope (from PRD non-goals)

- Replacing RBAC; non-JIT namespaces unchanged.
- Any new node-side component in Alpha.
- Built-in chat/paging integrations beyond Events and the notification hook.
- Keystroke-level command filtering or DLP on sessions.
