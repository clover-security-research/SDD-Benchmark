# Research: Just-in-Time Workload Access

**Feature**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry resolves an unknown from the Technical Context or a design choice the spec explicitly left to planning. Format: Decision / Rationale / Alternatives considered. Nobody was available for questions; every decision here was taken autonomously and should be confirmed during KEP review.

---

## R1. API shape: new group or extend an existing one

- **Decision**: New built-in API group `workloadaccess.k8s.io`, version `v1alpha1`, disabled by default (needs `--runtime-config=workloadaccess.k8s.io/v1alpha1=true` **and** feature gate `WorkloadAccessRequests`). Three resources, all namespaced:
  - `workloadaccessrequests` (`WorkloadAccessRequest`) with subresources `status`, `approval`, `revocation`, `credential`.
  - `workloadaccesspolicies` (`WorkloadAccessPolicy`), singleton per namespace (name must be `default`).
  - `workloadaccessrecordings` (`WorkloadAccessRecording`), one object per recording chunk, write-once.
- **Rationale**: The PRD targets a KEP Alpha in-tree, and the spec requires approval/revocation to be separate actions with distinct permissions (FR-010, FR-013, FR-046). Kubernetes models such actions as subresources (`certificatesigningrequests/approval`, `pods/eviction`, `serviceaccounts/token`), which RBAC can grant independently of `update`. A separate group keeps the alpha surface removable.
- **Alternatives considered**: CRDs + external controller/webhook authorizer (rejected: PRD N2 wants no extra components, and recording needs the in-apiserver stream path); adding the types to `authorization.k8s.io` or `certificates.k8s.io` (rejected: unrelated lifecycle and conversion burden on GA groups); a single `update` with field-level authorization (rejected: RBAC can't express "may approve but not edit").

## R2. Where the "is this access allowed" decision lives

- **Decision**: Two layers.
  1. A new authorizer, `WorkloadAccess` (`plugin/pkg/auth/authorizer/workloadaccess`), appended **after** every configured authorizer whenever the feature gate is on. It returns only `Allow` or `NoOpinion`, never `Deny`, so it cannot take away anything RBAC/Node/webhook allowed (FR-003). It answers from informer caches (namespaces, requests) plus a live GET of the pod/owner chain for workload targets. Unsynced caches give `NoOpinion` with reason `workload access state cannot be verified yet` (FR-026, FR-027).
  2. An authoritative **session gate** inside the pod `exec`/`attach`/`portforward` `Connect` handlers (`pkg/registry/core/pod/rest/subresources.go`). It does a quorum read of the request, re-checks identity, phase, expiry, effective scope, credential and session limit, and claims the session number with a compare-and-swap status update before any stream is set up (FR-024, FR-026, FR-033).
- **Rationale**: Authorizers are read-only and run against caches, so they can't count sessions atomically or guarantee freshness. The `Connect` handler already holds an authorizer (`ensureAuthorizedForVerb`, issue 133515) and runs before the upgrade, so refusals become normal HTTP errors. Putting the gate there keeps session admission in one place for kubectl, terminal services and every apiserver replica.
- **Alternatives considered**: An admission plugin on `CONNECT` (rejected: admission can't hand session state such as session number or recorder to the handler, and mutating `PodExecOptions` would leak internal fields into the API); doing everything in the authorizer (rejected: cache staleness breaks FR-024/FR-026); a webhook authorizer (rejected: N2, and it would be configured by the operator outside the gate).

## R3. Telling standing RBAC access from JIT access in the Connect handler

- **Decision**: The session gate asks the full authorizer chain again with a context marker (`workloadaccess.WithoutJIT(ctx)`). The `WorkloadAccess` authorizer returns `NoOpinion` when it sees the marker. If the chain still allows, the caller has standing access, the request passes through unchanged and nothing is recorded or counted (FR-003, FR-048, US1 scenario 9). Otherwise the session must be admitted under a request.
- **Rationale**: `authorizer.Authorize` already takes a `context.Context`. The marker needs no new plumbing, and the result is exact under any authorizer chain (RBAC, Node, webhooks, structured authz config).
- **Alternatives considered**: Building a second "standing" authorizer chain and threading it into pod storage (rejected: duplicates authorizer reload logic in `pkg/kubeapiserver/authorizer/reload.go`); reading the reason string from the first authorization (rejected: reasons aren't propagated into the context and aren't a stable contract).

## R4. Atomic session counting and numbering

- **Decision**: On admission the gate runs `GET` (quorum) then `PUT .../status` with `resourceVersion` set. It increments `status.sessionCount`, appends a `SessionRecord`, re-checks `maxSessions` and retries on `409 Conflict` (at most 10 attempts with jitter, then a 503 `session admission contention`). The status strategy enforces that `sessionCount` only grows by the number of appended records and that session records are append-only, except that `endTime` may be set once.
- **Rationale**: etcd compare-and-swap gives linearizable counting across apiserver replicas with no lock service. Requests see few sessions, so contention stays low. 50 simultaneous attempts (SC-006) serialize in well under SC-002's 1 s at typical etcd latencies, and the integration test measures it.
- **Alternatives considered**: A dedicated `sessions` subresource doing `GuaranteedUpdate` server-side (viable, and kept as a fallback if contention measurements fail SC-002, but it adds API surface); Leases as semaphores (rejected: one more object per session, harder to reason about); counting from an informer after stream start, as in the PRD (rejected by spec decision 7).

## R5. Stream interception for recording and termination

- **Decision**:
  - **exec/attach**: JIT sessions always use the apiserver-side WebSocket v5 → SPDY `StreamTranslatorHandler`, even when the node advertises `ExtendWebSocketsToKubelet`. `translator.Options` gets two optional hooks in staging (`k8s.io/apiserver/pkg/util/proxy`): a `StreamObserver` (`OnStdin/OnStdout/OnStderr/OnResize/OnClose`) wrapped around the io streams, and a `Context` whose cancellation tears down both legs.
  - **port-forward**: JIT sessions always use the apiserver `TunnelingHandler`. A passive SPDY frame observer (`github.com/moby/spdystream/spdy` framer, already vendored) reads a copy of both directions, parses `SYN_STREAM` headers (`port`, `requestID`, `streamType`), and counts DATA bytes per stream and FIN/RST as close. Payload is never stored (FR-031).
  - **Legacy SPDY clients** (no WebSocket upgrade) are refused for JIT sessions with `403: workload access sessions require a WebSocket-capable client (kubectl v1.31 or newer)`. Standing-access sessions are unaffected.
- **Rationale**: Recording must happen where the bytes are visible in clear, and the spec forbids node-side components (Assumptions, PRD N2). kubectl has defaulted to WebSockets for exec/attach since v1.30 and for port-forward since v1.31, and `PortForwardWebsockets` is GA, so "no new client flags" (FR-022) holds for supported clients.
- **Alternatives considered**: Recording in the kubelet (rejected: node-side change, and recordings would have to flow back to the control plane); fully parsing proxied SPDY for exec (rejected: the translator already gives clean streams); letting SPDY sessions through unrecorded (rejected: FR-032).

## R6. Recording storage and format

- **Decision**: Recordings are stored in-cluster as `WorkloadAccessRecording` objects (etcd), one per chunk:
  - exec/attach payload: [asciicast v2](https://docs.asciinema.org/manual/asciicast/v2/) NDJSON events (`"i"`/`"o"`/`"e"` (stderr)/`"r"` (resize)), gzip-compressed (stdlib `compress/gzip`; zstd is not vendored).
  - port-forward payload: NDJSON connection events (`open`, `close` with `port`, `requestID`, `bytesIn`, `bytesOut`), gzip.
  - Chunk 0 is written synchronously **before** the stream is established and carries the session header (request, session number, requester, approver, credential ID, verb, target). If the write fails the session is refused with `503: session recording unavailable` (FR-032).
  - Further chunks flush every 2 s or 256 KiB of raw data, whichever is first. The flusher has a bounded in-memory buffer (1 MiB). If a flush fails for 10 s or the buffer overflows, the session is closed with a final in-band message.
  - Per-session cap of 64 MiB compressed. Reaching it closes the session with `recording size limit reached`.
  - Deterministic names `<requestUID>-s<NNNNN>-c<NNNNNN>`. Create-only, so two sessions or two writers can never overwrite each other: a duplicate gets `AlreadyExists` (FR-033).
- **Rationale**: The spec keeps storage in-cluster for Alpha (Assumptions, open question 3). etcd is the only shared durable store the control plane has. Chunking keeps every object far below the 1.5 MiB request limit. asciicast v2 is a documented, tool-friendly format that holds timing, so replay doesn't need a custom codec.
- **Alternatives considered**: apiserver local disk (rejected: lost on replica failover, unreadable by other replicas); Secrets/ConfigMaps (rejected: wrong RBAC semantics, `view`/`edit` exposure); object storage (deferred to Beta per spec); one object per session (rejected: size limit).

## R7. Recording immutability, retention and deletion semantics

- **Decision**:
  - The `WorkloadAccessRecording` strategy rejects every update, including metadata. On create it rejects `ownerReferences` and `finalizers`, so garbage collection never ties recordings to requests (FR-037, US3 scenario 7).
  - Create is allowed only for the kube-apiserver loopback identity (`system:apiserver`); the strategy checks this in addition to RBAC.
  - RBAC: `admin` gets `get/list/watch` (the recording-read permission). Nobody but cluster-admin and the retention controller gets `delete`/`deletecollection`. `view` and `edit` get nothing (FR-036).
  - Every chunk stores `requestEndBound` = original approval time + effective maximum duration, which is always ≥ the actual request end. The retention loop in the `workloadaccess` controller deletes chunks once `now > requestEndBound + retention`. Retention comes from the controller flag `--workload-access-recording-retention` (default `720h`), so operator changes apply retroactively and still work after the request is deleted (FR-038).
- **Rationale**: Stateless retention survives request deletion without tombstones. Over-retaining by at most 8 h is harmless and errs on the side of evidence.
- **Alternatives considered**: Stamping `retainUntil` at write time (rejected: operator changes wouldn't be retroactive); keeping requests around as tombstones (rejected: complicates delete semantics and FR-025).

## R8. Live revocation, expiry and narrowing (30-second bound)

- **Decision**: Each apiserver runs an in-memory `SessionTracker`. Every admitted JIT session registers its request key and UID, session number, verb, target, credential ID and cancel func.
  - A timer fires at `expiresAt` for each session.
  - A watch-driven fast path: a request informer event re-evaluates that request's sessions immediately.
  - An authoritative slow path: every 10 s, a quorum `GET` of each request that has open sessions. If the request is gone, has a different UID, isn't `Active`, is expired, no longer covers the session (narrowing, or namespace no longer in JIT mode), or the session's credential was removed, the session's context is cancelled.
  - Two consecutive failed GETs (≥ 20 s unverifiable) also close the session (fail closed).
- **Rationale**: Worst case is 20 s of unverifiable state, or a 10 s period plus GET latency, so it stays within the 30 s bound (FR-025, SC-005) without depending on watch health.
- **Alternatives considered**: Informer-only (rejected: a stalled watch fails open); per-session polling every second (rejected: needless load).

## R9. Workload-target coverage that resists forged owner references (FR-023)

- **Decision**: The `WorkloadAccess` admission plugin stamps a system-managed annotation `workloadaccess.k8s.io/controller-uid`:
  - On **ReplicaSet create**: set to the controlling Deployment's UID only if the requesting user is the deployment controller identity (`system:serviceaccount:kube-system:deployment-controller`, or `system:kube-controller-manager` when the controller manager does not use per-controller credentials). Otherwise any client-supplied value is removed.
  - On **Pod create**: set to the controlling owner's UID only if the requester is the matching built-in controller (`replicaset-controller`, `statefulset-controller`, `daemon-set-controller`, `job-controller`). Otherwise it is removed.
  - On update the annotation is immutable. `Validate` re-checks the value after mutating webhooks run.
  - Stamping is active in every namespace while the gate is on, so namespaces entering JIT mode later are already covered.

  Coverage: Deployment target → pod's controller ReplicaSet has `controller-uid == deployment.UID` **and** pod's `controller-uid == rs.UID`. StatefulSet/DaemonSet/Job → pod's `controller-uid == workload.UID`. Pods created before the gate was enabled aren't covered by workload targets until they are re-created, and the migration guide says so.
- **Rationale**: Owner references and labels are client-writable (spec edge case). The request's creator identity is the only signal pod creators can't forge, and only admission sees it.
- **Alternatives considered**: Owner refs plus selector match (rejected: forgeable); requiring `OwnerReferencesPermissionEnforcement` (rejected: not enabled by default and only guards `blockOwnerDeletion`); a pod informer in the apiserver (rejected: memory cost; live GETs on a rare path are cheaper).

## R10. Request credential (terminal services)

- **Decision**: Opaque bearer token, **not** a JWT: `k8swac.<base64url(requestUID)>.<base64url(32 random bytes)>`. Issued by `POST workloadaccessrequests/<name>/credential`. The registry checks the caller is the requester (UID and username) and the request is `Active`, appends `{id, sha256(secret), issuedAt, expiresAt}` to `status.credentials` (max 16 entries) and returns the token once.
  - New token authenticator `plugin/pkg/auth/authenticator/token/workloadaccess`, wired into `pkg/kubeapiserver/authenticator/config.go` when the gate is on. It finds the request by UID through an informer index and compares the hash in constant time. It authenticates as user `system:workloadaccess:<namespace>:<request-name>`, group `system:workloadaccess-credentials`, with extra keys `workloadaccess.k8s.io/request-uid`, `workloadaccess.k8s.io/credential-id`, `workloadaccess.k8s.io/on-behalf-of-username`, `workloadaccess.k8s.io/on-behalf-of-uid`.
  - A tiny **credential guard** authorizer placed **first** in the chain returns `Deny` for credential identities on everything except `get`/`create` of `pods/exec|attach|portforward` (and node-debug pods), and `NoOpinion` otherwise. The trailing `WorkloadAccess` authorizer and the session gate then decide coverage from live state (FR-040, FR-041).
  - `expiresAt` = original approval + effective max duration (≤ 8 h). The credential also stops as soon as the request isn't `Active` (FR-042). Extensions need no reissue because scope is never embedded (FR-041, US6 scenario 5).
- **Rationale**: An opaque token with a non-JWT prefix can't be parsed by the service-account JWT authenticator or accepted for other audiences (FR-043). It needs no new signing keys. Revocation is immediate because the token carries no scope. Denying credential identities first in the chain means a RoleBinding that accidentally matches them can't give them other permissions. That group has no standing permissions, so FR-003 isn't affected.
- **Alternatives considered**: SA-key-signed JWT with scope claims (PRD §9; rejected by spec decision 6); bound service-account tokens (rejected: FR-043); authenticating as the requester (rejected: carries all their permissions).

## R11. Approval semantics, expansions and diffs

- **Decision**:
  - `spec` holds the **proposed** scope (targets, verbs, duration, maxSessions). `status.approvedScope` holds the **approved** scope. The **effective** scope is the intersection: targets ∩, verbs ∩, `min(duration)`, `min(maxSessions)` with nil meaning unlimited.
  - A requester narrowing `spec` takes effect at once through the intersection. The main-resource strategy also narrows `status.approvedScope` in the same write, so re-adding a removed item counts as an expansion (FR-017, FR-018).
  - `POST .../approval` with `{decision: Approve|Deny, generation}` approves exactly the `metadata.generation` the approver saw (409 if stale). It sets `approvedScope := spec`, caps duration at the policy/cluster maximum measured from the **original** approval time (FR-020), and records `approver`, `approvedAt` (first time only) and `lastApprovedAt`.
  - Self-approval check (FR-011): reject if `approver.uid != "" && approver.uid == requester.uid`, **or** `approver.username == requester.username`. Usernames are compared first, so an empty UID never helps.
  - Node targets need an additional `SubjectAccessReview`-style check: verb `approve`, group `workloadaccess.k8s.io`, resource `nodetargets`, **namespace `""`**, name = node name, for each node target. Only a ClusterRoleBinding can satisfy that check (FR-015), following the CSR `signers`/`approve` precedent.
  - Each spec change and each decision appends a `status.history` entry (`generation, time, actor, type, diff`). The diff is a compact field-level list (`+target Deployment/worker`, `duration 30m→1h30m`). History keeps the 32 most recent entries. `kubectl access describe` shows approved-vs-proposed diff (FR-019).
- **Rationale**: The intersection model makes narrowing immediate and safe by construction. Expansion can't grant anything until a second person acts, and the generation pin prevents approve-what-I-didn't-see races.
- **Alternatives considered**: A separate pending-change object (rejected: more objects and more races); letting approvers edit spec (rejected: FR-013).

## R12. Requester-only edits

- **Decision**: The `WorkloadAccessRequest` update strategy reads the user from the request context. Changes to `spec.targets/verbs/duration/maxSessions/reason/incidentRef/severity` are rejected unless the caller's username and UID match `spec.requester`. Metadata-only changes (labels, annotations) are allowed for anyone with `update`. `spec.requester` is overwritten on create and immutable on update. Status changes through the main resource are ignored, except for the narrowing propagation from R11.
- **Rationale**: RBAC `update` can't express ownership (spec decision 1, FR-016).
- **Alternatives considered**: An admission plugin for ownership (rejected: the strategy already has the user and it's the canonical place, like CSR's `spec.username`).

## R13. Node debug environment placement (FR-028 to FR-030)

- **Decision**: Pods are created by the `workloadaccess` controller in a dedicated system namespace `kube-workload-access`:
  - The namespace is created by the apiserver's system-namespaces bootstrap when the gate is on. The controller ensures `pod-security.kubernetes.io/enforce=privileged` on it using a resource-name-scoped RBAC rule. There is no cluster-wide Pod Security exemption.
  - The pod spec mirrors `kubectl debug node/<n> --profile=sysadmin`: `hostPID`, `hostNetwork`, `hostIPC`, privileged container, host root mounted at `/host`, `nodeName` set directly, tolerate-all, `stdin`/`tty`, `automountServiceAccountToken: false`, `restartPolicy: Never`, `activeDeadlineSeconds` = remaining request time. The builder is duplicated in `pkg/controller/workloadaccess/nodedebug.go` (pkg/ can't import kubectl), and a unit test keeps it in sync with `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go`.
  - The image comes from the controller flag `--workload-access-node-debug-image`. If it isn't set, node-target requests get condition `NodeEnvironmentReady=False, reason=NodeDebugImageNotConfigured`.
  - The controller writes `{nodeName, podName, podUID}` into `status.nodeEnvironments`. The authorizer and session gate trust only that system-written status, not pod labels, to link a debug pod to a request.
  - Removal: on request end or deletion (informer delete handler), plus a 1-minute orphan sweep by label `workloadaccess.k8s.io/request-uid`. `activeDeadlineSeconds` backstops the controller.
- **Rationale**: No tenant has RoleBindings in `kube-workload-access`, so namespace admins and holders of standing exec can't reach the pod (FR-029). Only that namespace is privileged.
- **Alternatives considered**: The tenant namespace plus a PSA exemption for the controller (PRD §8.3; rejected by spec decision 4); `kube-system` (rejected: too much else lives there and too many identities have rights in it); ephemeral containers (rejected: no host namespaces).

## R14. JIT namespace marker

- **Decision**: Namespace label `workloadaccess.k8s.io/mode: jit`. Namespaces are cluster-scoped, so only cluster-level `update namespaces` can set it, and namespace admins can't (FR-002). Removing the label returns the namespace to RBAC-only. The tracker then closes open JIT sessions there because they're no longer covered. The requests and recordings stay readable.
- **Rationale**: Uses the same mechanism as Pod Security Admission labels, which operators already know.
- **Alternatives considered**: A cluster-scoped config object listing namespaces (rejected: one more API with no benefit for Alpha).

## R15. Namespace policy enforcement

- **Decision**: The `WorkloadAccess` admission plugin (validating) reads `WorkloadAccessPolicy` `default` in the request's namespace from an informer and enforces it on request create, spec update and `approval` (approve decision). Rules: `requireSessionLimit`, `maxDuration` (≤ 8 h, validated on the policy itself: US4 scenario 5), `allowedVerbs`, `allowNodeTargets` (default true). The policy's own validation rejects any value that loosens the cluster limits.
- **Rationale**: Checking again at approval closes the gap where the informer was stale at filing time. Admission is the normal place for cross-object checks.
- **Alternatives considered**: Enforcing in the registry strategy (rejected: strategies don't fetch other objects).

## R16. Lifecycle controller, events, escalation and notifications

- **Decision**: One new controller, `workloadaccess` (`pkg/controller/workloadaccess`), registered in `cmd/kube-controller-manager/app` and gated by `WorkloadAccessRequests`. Loops:
  1. **Lifecycle**: moves `Active → Expired` at `expiresAt`, `Pending → Expired` after 24 h without a decision, sets `status.endTime`.
  2. **Events**: emits one `events.k8s.io` Event per new `status.history` entry. Reasons: `Filed`, `Approved`, `Denied`, `ScopeChangeRequested`, `ScopeNarrowed`, `ExpansionApproved`, `Revoked`, `Done`, `Escalated`, `Expired`. The message names the actor and the diff. Dedup uses `status.observedHistoryIndex`.
  3. **Escalation**: a `sev1` request still `Pending` 10 minutes after creation gets condition `Escalated=True` and one `Escalated` event. It never approves (FR-051).
  4. **Notifications**: optional `--workload-access-notification-kubeconfig` (same format as the audit webhook). JSON POST of the event payload ([contracts/notification-webhook.md](./contracts/notification-webhook.md)). A bounded queue (1000) with 3 retries and a 5 s timeout; on overflow or failure it drops, logs and increments a metric (FR-050).
  5. **Node debug environments**: see R13.
  6. **Recording retention**: see R7, hourly sweep.

  Its identity is `system:serviceaccount:kube-system:workloadaccess-controller`, with bootstrap RBAC in `controller_policy.go`.
- **Rationale**: Uses the same controller-manager patterns as the rest of the code base. Time-based state is also checked at the point of use (authorizer and gate compare `expiresAt` to `now`), so controller latency never extends access.
- **Alternatives considered**: Emitting events from the registry (rejected: no event recorder in registries, and it would write on the request path).

## R17. kubectl surface

- **Decision**: New command group `kubectl access {request,list,describe,approve,deny,revoke,done,credential,replay,watch}` in `staging/src/k8s.io/kubectl/pkg/cmd/access`. It is registered only when env `KUBECTL_WORKLOAD_ACCESS=true` (a new `cmdutil.FeatureGate`, following `KUBECTL_APPLYSET`). It uses the generated typed client. `kubectl get workloadaccessrequests` works through server-side table printers in `pkg/printers/internalversion`.
- **Rationale**: Matches the spec's resolution of open question 1 and kubectl's existing env-gated alpha pattern.
- **Alternatives considered**: A krew plugin (rejected by the spec's assumption); `kubectl alpha access` (rejected: the spec names `kubectl access`).

## R18. Metrics

- **Decision**:
  - kube-apiserver (component-base `metrics`, Alpha stability): `workload_access_sessions_active{verb}` gauge, `workload_access_sessions_refused_total{reason}`, `workload_access_session_admission_duration_seconds`, `workload_access_recorded_bytes_total{verb}`, `workload_access_recording_failures_total`.
  - kube-controller-manager: `workload_access_requests_total{outcome}`, `workload_access_request_approval_latency_seconds`, `workload_access_notification_delivery_failures_total`.
- **Rationale**: Covers FR-053 one-to-one. Labels are bounded enums.

## R19. Testing strategy

- **Decision**:
  - Unit tests next to each package.
  - Integration suite `test/integration/workloadaccess/` running kube-apiserver and etcd through the existing framework, with a fake kubelet streaming endpoint (a Node whose address points at an in-process `remotecommand`/port-forward server from `k8s.io/kubelet/pkg/cri/streaming`). It covers the full session path, including recording, the 50-way concurrency (SC-006), the 30 s revocation bound (SC-005) and the negative privilege suite (SC-009).
  - e2e `test/e2e/auth/workload_access.go`, labelled `framework.WithFeatureGate(features.WorkloadAccessRequests)`, for real kubectl against real kubelets and the node-target flow.
  - Existing conformance and authz suites run unchanged with the gate off and on (SC-010).
- **Rationale**: Session admission and recording are only meaningful end-to-end, and integration tests are deterministic and run in presubmit.

## R20. Constitution source

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template. The Constitution Check uses the repository's binding rules from `AGENTS.md`, Kubernetes API conventions and KEP/feature-gate policy instead.
- **Rationale**: Only those rules actually bind contributors to this repository.
