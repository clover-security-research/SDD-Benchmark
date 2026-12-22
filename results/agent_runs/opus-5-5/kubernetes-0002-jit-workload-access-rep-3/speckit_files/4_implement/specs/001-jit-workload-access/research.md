# Research: Just-in-Time Workload Access (WorkloadAccessRequest)

**Feature**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each item resolves an unknown from the plan's Technical Context or a mechanism the spec leaves to planning.
No human was available for clarification. Every decision below was made by the planner from the spec, the
repository code and Kubernetes conventions. Each one is marked **Decision / Rationale / Alternatives considered**.
Repository paths are relative to the repo root.

---

## R1. API group, version and placement

- **Decision**: New built-in API group `access.k8s.io`, version `v1alpha1`, served by kube-apiserver only
  when the `WorkloadAccessRequests` feature gate is on **and** `--runtime-config=access.k8s.io/v1alpha1=true`
  (standard alpha-API rule). Resources: `workloadaccessrequests` (namespaced, with subresources),
  `workloadaccessrecordings` (namespaced), `workloadaccesspolicies` (namespaced). Wiring copies the most
  recent new-group addition, `lifecycle.k8s.io` (commit `fc558fb4e9f`): `staging/src/k8s.io/api/access/v1alpha1`,
  `pkg/apis/access{,/v1alpha1,/validation,/install}`, `pkg/registry/access/...`, `pkg/controlplane/instance.go`,
  `cmd/kube-apiserver/app/aggregator.go` (priority entry), `pkg/kubeapiserver/default_storage_factory_builder.go`,
  `hack/lib/init.sh`, `pkg/api/testing/install.go`, the `import_known_versions.go` files, printers,
  `test/integration/etcd/data.go` and `staging/src/k8s.io/api/roundtrip_test.go`.
- **Rationale**: The spec already uses `access.k8s.io/` as the label prefix (`access.k8s.io/mode=jit`). A
  separate group keeps graduation independent of `authorization.k8s.io`, whose existing types are all
  non-persisted review objects.
- **Alternatives considered**: CRDs shipped as an add-on (rejected: the spec requires an in-tree authorizer
  and in-process recording in kube-apiserver; a CRD can't get atomic session reservation inside the exec
  handler without an extra network hop). Adding the types to `authorization.k8s.io` (rejected: that group
  has no stored resources, and mixing them in would complicate storage-version handling).

## R2. Request vs. grant, spec vs. status, and how amendments work

- **Decision**: A single `WorkloadAccessRequest` object. `spec` holds the scope the requester *wants*
  (targets, verbs, duration, sessionLimit, reason, incidentRef, severity). `status.approvedScope` holds the
  scope currently *in force*. The difference between the two is the pending amendment. On requester update:
  - `approvedScope` is set immediately to the intersection of the old `approvedScope` and the new `spec`, so
    narrowing takes effect at once (FR-017). The strategy computes this in `PrepareForUpdate`, so it is a
    server-derived write and does not count as a client status write (FR-046).
  - Anything in `spec` that is not in `approvedScope` is pending. It is shown by the `AmendmentPending`
    condition and computed by `kubectl access describe` as a diff (FR-018, FR-020).
  - `metadata.generation` increments on every spec change.
- **Rationale**: This shape avoids a second "amendment" object and matches the spec's entity list. Mixed
  changes, where one target is removed and another is added, work without special cases. Intersection
  semantics are defined per field in [data-model.md](./data-model.md).
- **Alternatives considered**: A separate `WorkloadAccessAmendment` object (rejected: it creates a second
  approval surface and makes the version-binding race harder). Rejecting mixed narrow-and-widen edits
  (rejected: that is worse UX in an incident, and the intersection rule is simple).

## R3. Approval version binding (FR-012)

- **Decision**: Approvals carry `observedGeneration`. The approve handler rejects the approval with
  `409 Conflict`, and returns the current object and generation in the error details, when
  `observedGeneration != metadata.generation`. Binding uses `generation`, not `resourceVersion`.
- **Rationale**: `resourceVersion` changes on every status write, such as a session reservation or a
  recording-gap note. Binding to it would make approvals stale for reasons unrelated to content (SC-009).
  `generation` changes only on spec edits, which are exactly the content the approver reviewed.
- **Alternatives considered**: Hashing the spec (equivalent but non-standard). `resourceVersion` (rejected
  for the reason above).

## R4. Approve / deny / revoke / done as separate create-only subresources

- **Decision**: Create-only (POST) subresources, following the pattern of `pods/eviction` and
  `serviceaccounts/token`:
  `workloadaccessrequests/{name}/approve`, `/deny`, `/revoke`, `/done`, `/token`. Each takes a small body
  (`WorkloadAccessDecision`, or `WorkloadAccessTokenRequest` for `/token`) and returns the updated request
  (or the token). RBAC grants each one separately (`create` on `workloadaccessrequests/approve`, etc.), which
  satisfies FR-010 ("separate, explicitly permissioned actions") without virtual verbs. Status is also
  exposed through a conventional `/status` subresource. Nothing in the built-in policy grants it; it exists
  for the controller (expiry transitions, recording-gap notes) and for the cluster operator.
- **Rationale**: Each permission is a plain RBAC rule. The rules can be aggregated into `admin` and the
  requester role and are visible in `kubectl auth can-i`. It mirrors CSR approval
  (`certificatesigningrequests/approval`) without CSR's two-layer `signers` check, except for node targets
  (R9).
- **Alternatives considered**: One `/approval` update subresource with an action field (rejected: approve
  and deny would share one RBAC rule, which breaks FR-010). Virtual verbs on the main resource (rejected:
  harder to audit and to aggregate).

## R5. Requester-only actions (FR-004, FR-016, FR-039)

- **Decision**: `spec.requester` (username, UID, groups, extra) is set in `PrepareForCreate` from
  `genericapirequest.UserFrom(ctx)`, the same way CSR's strategy sets `spec.username`. Validation makes it
  immutable. `ValidateUpdate` on the main resource and the `/done` and `/token` handlers reject callers
  whose `(username, UID)` does not match `spec.requester`. If either the stored UID or the caller's UID is
  empty, the check compares usernames only and logs a warning. Grant-credential identities (R11) are
  rejected for every write.
- **Rationale**: RBAC can't express "only your own object". Kubernetes already enforces the equivalent for
  CSRs and for SelfSubjectReview in the strategy and REST layers.
- **Alternatives considered**: An admission plugin (workable, but the strategy is closer to the data and runs
  for every write path, including server-side apply).

## R6. Authorization model: the `WorkloadAccess` authorizer

- **Decision**: Add a new authorizer type `WorkloadAccess` to the structured `AuthorizationConfiguration`
  (`staging/src/k8s.io/apiserver/pkg/apis/apiserver` validation and `pkg/kubeapiserver/authorizer/modes`) and
  to `--authorization-mode`. Implement it in `plugin/pkg/auth/authorizer/workloadaccess`, wired in
  `pkg/kubeapiserver/authorizer/reload.go` next to `Node`. Rules:
  - It answers only for `create` and `get` (the websocket upgrade) on `pods/exec`, `pods/attach` and
    `pods/portforward`. For every other request it returns `DecisionNoOpinion` immediately (FR-003).
  - It allows only when the informer-backed index finds an active request in a JIT namespace (or, for
    node-debug pods, a request referenced by the pod's labels; see R9) whose requester matches the user and
    whose `approvedScope` covers the pod name and verb. Otherwise it abstains with a reason string. It
    **never** returns `DecisionDeny`.
  - If its informers have not synced, it abstains with a reason that says "workload access view not yet
    synced; retry" (FR-025, fail closed).
  - Requests whose namespace is not labelled `access.k8s.io/mode=jit` get an immediate no-opinion (FR-002, US1-6).
  - Starting the apiserver with the type configured while the gate is off fails with a clear error.
- **Rationale**: The authorizer gives a fast, cheap admit/abstain decision in the standard chain. The
  authoritative check is in R7, so a stale cache can never grant a session.
- **Alternatives considered**: A webhook authorizer (rejected: it can't fail closed together with in-process
  reservation, and it adds a network hop). Asking operators to write RBAC that the controller then creates
  and deletes (the PRD's rejected "temporary RoleBindings" approach, which can't revoke open sessions).

## R7. Authoritative session gate in the pod streaming REST handlers

- **Decision**: Add a `SessionGate` hook to `ExecREST`, `AttachREST` and `PortForwardREST`
  (`pkg/registry/core/pod/rest/subresources.go`). It is injected from `pkg/registry/core/rest/storage_core.go`
  when the gate is on. Package: `pkg/registry/access/workloadaccessrequest/sessiongate`. On `Connect`:
  1. If the pod's namespace is not JIT and the pod is not a node-debug pod, return nil and leave today's
     path unchanged.
  2. Read the user's candidate requests with a **consistent read from etcd** (the request store's
     `GuaranteedUpdate` path, not the cache). Check state, expiry, requester identity and coverage.
     Coverage uses live reads of the pod (its UID must equal the bound UID for a Pod target) and of the
     controller owner chain (R8).
  3. If no request covers the session, the session runs on standing permissions. Emit a rate-limited
     `StandingAccessInJITNamespace` warning event on the namespace and proceed unrecorded (spec edge case).
  4. If a request covers it, **reserve the session slot** in the same `GuaranteedUpdate`. That call checks
     `len(admittedSessions) < sessionLimit`, assigns `sessionID` (a UUID) and `index` (from
     `status.nextSessionIndex`), and appends a `Session{phase: Reserved}`. It writes atomically through
     etcd's compare-and-swap. A conflict or storage error refuses the session with
     `503 + Retry-After` (FR-023, FR-033, FR-034).
  5. Create the first recording chunk (header only). If that fails, mark the session `Failed` and refuse
     with 503 (FR-034).
  6. Wrap the handler (R10) and register the live session with the per-apiserver `SessionTracker` (R12).
- **Rationale**: The limit holds across API servers because the only admission point is a CAS write on one
  etcd key. That is the guarantee SC-004 needs. A consistent read gives "fail closed on a stale view" (FR-025).
- **Alternatives considered**: Leases or a separate counter object (rejected: a second key needs a
  transaction across keys, which storage.Interface doesn't offer). An admission plugin on `pods/exec`
  (rejected: admission can't wrap the stream or know when it ends).
- **Session list bound**: `status.sessions` is capped at 256 entries per request, with an object-size
  budget of about 100 KiB. When the cap is reached, new sessions are refused with
  "session record limit (256) reached for request X; file a new request". Recordings are separate
  objects, so the cap covers metadata only.

## R8. Target coverage and workload ownership (FR-026, edge cases)

- **Decision**:
  - **Pod target**: at approval (and for amendment approvals), the approve handler records the pod's
    `metadata.uid` in `approvedScope.targets[].uid`. Coverage requires `pod.name == target.name &&
    pod.uid == target.uid`.
  - **Workload target** (Deployment, StatefulSet, DaemonSet, Job): the workload's UID is recorded at
    approval. A pod is covered if its controller `ownerReference` (`controller: true`) chain resolves,
    through live reads, to an object whose **UID** equals the bound UID. For Deployments the chain is
    Pod→ReplicaSet→Deployment; for the others it is Pod→Workload. Every hop must exist and match the
    ownerReference UID. A dangling or forged ownerReference fails coverage.
  - **Node target**: the Node UID is recorded. A cordoned, drained or deleted node, or one whose UID
    changed, makes the target unusable (see R9).
  - The authorizer (R6) does the same walk against informer caches. Only the gate (R7) is authoritative.
- **Rationale**: Name-only matching is the forged-ownership and recreated-pod hole the spec calls out.
- **Alternatives considered**: Label-selector matching (rejected: anyone who can create pods in the
  namespace can forge labels).

## R9. Node targets: approval permission and the debug environment

- **Decision**:
  - **Approval** (FR-029): when the scope being approved adds a Node target, the approve handler also runs
    a SubjectAccessReview-equivalent check (in-process `authorizer.Authorize`) for verb `approve` on
    `access.k8s.io` resource `nodetargets`, **cluster-scoped**. `resourceName` is tried as `<nodeName>`, then
    `pool:<value of node label access.k8s.io/node-pool>`, then empty (all nodes). This copies CSR's
    `signers` / `example.com/*` approach. Namespace RoleBindings can't grant cluster-scoped permissions, so
    namespace `admin` never has it. The error names the permission that is missing.
  - The `access.k8s.io/node-pool` label is under the `k8s.io` prefix. The NodeRestriction admission plugin
    already stops kubelets from setting it, so a node can't move itself into a pool.
  - **Debug environment** (FR-030, FR-031): a new kube-controller-manager controller,
    `workload-access-node-debug` (`pkg/controller/workloadaccess/nodedebug`), creates one Pod per
    (request, node) in the **fixed** namespace `workload-access-system`. The pod spec is equivalent to
    `kubectl debug node/<n> --profile=sysadmin`: `nodeName`, `hostPID`, `hostIPC`, `hostNetwork`,
    `privileged`, host root at `/host`, tolerations for every taint, and the image from the KCM flag
    `--workload-access-node-debug-image` (default `busybox`, as kubectl uses). The pod is labelled
    `access.k8s.io/request-namespace`, `-name` and `-uid`, plus `access.k8s.io/node`. A unit test compares
    the pod's security-relevant fields with `kubectl`'s `ProfileSysadmin` output so the two don't drift.
  - The operator creates the namespace (with `pod-security.kubernetes.io/enforce=privileged`) and a
    RoleBinding to the bootstrap ClusterRole `system:controller:workload-access-node-debug`. Both are in
    the quickstart. If the namespace is missing or not privileged, the controller sets the condition
    `NodeDebugReady=False` with a reason and a message on the request. It doesn't widen PSA defaults or
    add exemptions.
  - Deletion: the controller deletes debug pods within 60 s of a terminal state, of the node target leaving
    `approvedScope`, or of the node being cordoned or deleted (an informer event plus a 15 s resync).
  - **Access**: the authorizer and gate treat a pod in `workload-access-system` that carries those labels as
    a node target of the referenced request. Only the controller (via the RoleBinding) and cluster admins
    can create pods there, so the labels can be trusted. Users with standing rights in the team namespace
    have none here (US6-5).
- **Rationale**: Keeps root-on-node approval out of tenants' hands and the privileged pod out of tenant
  namespaces, as the spec deviation #6 requires.
- **Alternatives considered**: A configurable namespace (rejected for Alpha: bootstrap RBAC and the
  authorizer would need to agree on a flag value. Reconsider in Beta). Ephemeral containers on an existing
  pod (rejected: that is not node access, and it lands in the tenant namespace).

## R10. Recording: where and how streams are captured

- **Decision**: Recording happens in kube-apiserver. That means a JIT session must be **terminated at the
  apiserver**, even though `ExtendWebSocketsToKubelet` (GA, locked on) would otherwise pass the stream
  straight through to the kubelet.
  - **exec/attach**: always use `translator.NewStreamTranslatorHandler`
    (`staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`). Add a `StreamObserver` option there
    (an optional interface; nil keeps today's behaviour) that receives stdin, stdout, stderr and resize
    frames with timestamps. The translator already demultiplexes these streams.
  - **port-forward**: add a recording relay in `staging/src/k8s.io/apiserver/pkg/util/proxy`. Through the
    existing `TunnelingHandler`, it terminates SPDY toward the client and opens SPDY toward the kubelet
    using `k8s.io/apimachinery/pkg/util/httpstream/spdy`, then copies each data/error stream pair. That gives
    port, requestID, open/close times and byte counts per connection (FR-032). Payload bytes are **not**
    stored for port-forward, matching the spec.
  - **Legacy SPDY clients** (raw `SPDY/3.1` upgrade without the websocket `v5.channel.k8s.io` or
    `SPDY/3.1+portforward.k8s.io` tunneling protocol) are **refused** for JIT sessions. The message reads:
    "sessions under a WorkloadAccessRequest require websocket streaming (kubectl >= 1.31); upgrade kubectl
    or unset KUBECTL_REMOTE_COMMAND_WEBSOCKETS=false". Non-JIT sessions are unaffected.
- **Rationale**: The translators already decode exactly the frames we need. A raw SPDY passthrough would
  mean parsing zlib-compressed SPDY headers inside an opaque proxy. Websocket has been kubectl's default
  since 1.31, so in practice the refusal hits only old clients.
- **Alternatives considered**: Recording in the kubelet (rejected: N2 of the PRD, no node component in Alpha).
  Sniffing raw bytes in the UpgradeAwareHandler (rejected: fragile and can't attribute streams).

## R11. Recording storage, format and immutability

- **Decision**:
  - Chunks are stored as `WorkloadAccessRecording` objects in etcd. They are named
    `<request-name>-<session-index>-<chunk-seq>`, with the name truncated and hashed if it is too long, and
    labelled with request UID and session ID. Each has an `ownerReference` to the request. `data` holds at
    most 256 KiB in a compact binary frame format: an asciicast-v2-style event stream of
    `(offsetMicros, stream, bytes)` for exec/attach, and `(offset, event, port, requestID, bytesIn, bytesOut)`
    for port-forward. The first chunk holds a header: requester, approver, target, verb, start, and
    authentication path.
  - The writer is an in-process buffered `RecordingSink` per session. It flushes at 256 KiB or every 5 s,
    writes through the apiserver's **loopback client** as the identity `system:apiserver`, and retries with
    backoff. If unflushed data passes **60 s or 8 MiB** (the spec's assumption), the sink cancels the
    session. The message reads "session terminated: recording could not be persisted". The sink then
    patches `status.sessions[i].recordingGap=true` and sets the `RecordingGap` condition (FR-034).
  - Immutability and protection (FR-035) come from a new admission plugin `WorkloadAccess`
    (`plugin/pkg/admission/workloadaccess`):
    - Only `system:apiserver` (loopback) may create recordings. Recordings can never be updated.
    - Deleting a recording, or a request that is active or inside retention, requires a cluster-scoped
      `delete` on `access.k8s.io/workloadaccessrecordings` (namespace ""), checked with an in-process
      authorizer call. Namespace RoleBindings can't satisfy that check.
    - Garbage-collector deletes of recordings, triggered by owner deletion, are allowed. The request
      itself can't be deleted early without the same cluster-scoped permission, so evidence still can't be
      removed by deleting the owner.
- **Rationale**: Alpha is constrained to in-cluster storage. 256 KiB chunks stay well under the 1.5 MiB etcd
  request limit. The loopback identity is already treated as the apiserver itself.
- **Alternatives considered**: One object per session that grows by updates (rejected: an unbounded object,
  and it isn't immutable). Object storage (deferred to Beta per the spec's assumptions). Storing
  recordings in `status` (rejected: size, and anyone with `get` on the request could read them; FR-036).

## R12. Closing sessions within 30 s (FR-019, FR-024, FR-041)

- **Decision**: Each apiserver runs a `SessionTracker` (in `sessiongate`) that maps request UID to live
  sessions, each with a cancel function. An informer event handler on `WorkloadAccessRequest` re-evaluates
  each live session on every update or delete. It cancels a session if the request is terminal or deleted,
  if the session's target or verb left `approvedScope`, or if its sessionID was marked `Terminated` by an
  operator. A ticker every 5 s cancels sessions past `status.expirationTime`, so expiry doesn't depend on
  the controller's write. Cancelling closes both sides of the stream and records a `SessionEnded` event
  with the reason. Watch lag is normally under 1 s. The 5 s ticker plus a 10 s informer-staleness check
  (if the informer hasn't synced in 20 s, live JIT sessions are cancelled, failing closed) bound the close
  time well inside 30 s.
- **Rationale**: Sessions live in the apiserver that admitted them, so that apiserver has to close them.
- **Alternatives considered**: The controller deleting something to break the stream (there is nothing
  external to delete for exec sessions).

## R13. Grant credentials (FR-039 to FR-043)

- **Decision**:
  - `POST workloadaccessrequests/{name}/token` (requester only, active only). It returns a JWT signed with
    the existing service-account token signer (`serviceaccount.TokenGenerator`, including the external
    signer if one is configured). Claims: `iss` = the cluster's SA issuer, `aud` =
    `["workloadaccess.access.k8s.io"]` (a fixed audience that is **never** in `--api-audiences`, so the SA
    authenticator rejects these tokens), `sub` = `system:workloadaccess:<ns>:<request-name>`,
    `exp` = min(firstApprovedTime + 8h, requested expiry), and a private claim `access.k8s.io` =
    `{namespace, name, uid, requesterUsername, requesterUID, tokenID}`. The scope is **not** embedded.
  - A new token authenticator, `pkg/kubeapiserver/authenticator` → `pkg/serviceaccount/workloadaccess`,
    validates signature, issuer, audience and expiry. It authenticates **only** when the request (from
    `RequestInfo` in context, which is set before authentication in the handler chain) is a
    `pods/exec|attach|portforward` connect in the token's namespace, or in `workload-access-system` for
    node-debug pods. Otherwise it returns unauthenticated, so the token is not a general-purpose
    credential. The resulting user is name `system:workloadaccess:<ns>:<name>`, group
    `system:workloadaccess`, and extra `access.k8s.io/request-uid`, `access.k8s.io/requester-username`,
    `access.k8s.io/requester-uid`, `access.k8s.io/token-id`.
  - The authorizer and gate treat this identity as the requester only for the referenced request UID,
    and only against its live `approvedScope` and state (FR-041). Sessions record
    `authPath: GrantCredential` and `tokenID` (FR-043).
  - The approve, deny, revoke and done handlers and the main update path reject any user in group
    `system:workloadaccess` (FR-011, FR-014). Bootstrap RBAC has no binding for that group. The authorizer
    is the only thing that grants it anything.
  - Extensions don't need a reissue (FR-042), because `exp` is already the 8 h hard cap and validity is
    checked live.
- **Rationale**: The design reuses existing, audited signing infrastructure, and the token can't stand in
  for the engineer's identity (spec deviation #9).
- **Alternatives considered**: A ServiceAccount per request (rejected: churn, and SA tokens are general
  credentials). An opaque random token stored in status (rejected: secret material in an object readable
  with `view`).

## R14. Namespace policy object

- **Decision**: `WorkloadAccessPolicy`, namespaced, **singleton named `default`**. Validation rejects any
  other name with the message "WorkloadAccessPolicy must be named 'default' (one per namespace)". Fields:
  `requireSessionLimit` (bool), `maxDuration` (≤ 8h), `allowedVerbs` (subset; empty means all),
  `allowNodeTargets` (`*bool`, default true). The `WorkloadAccess` admission plugin validates request
  create and update against it through a lister. It reads the policy fresh at approval time too, so a
  policy that tightened after filing is honoured (FR-009).
- **Rationale**: Fixed-name singletons are a common convention, and they need no cross-object uniqueness
  machinery.
- **Alternatives considered**: Namespace annotations (rejected: anyone with namespace update could change
  them, and there is no schema). Cluster-wide policy with namespace selectors (rejected: the spec says the
  namespace admin sets it).

## R15. RBAC (FR-044, FR-036)

- **Decision** (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, feature-gated like the
  `EvictionRequestAPI` additions, with `testdata/cluster-roles-featuregates.yaml` updated):
  - New ClusterRole `workload-access-requester`: `create,get,list,watch,update,patch` on
    `workloadaccessrequests` (ownership enforced by R5); `create` on `workloadaccessrequests/done` and
    `workloadaccessrequests/token`; `get` on `workloadaccesspolicies`.
  - Aggregate to `admin`: `create` on `workloadaccessrequests/approve|deny|revoke`; `get,list,watch` on
    `workloadaccessrecordings`; `create,get,update,patch,delete` on `workloadaccesspolicies`. **No** delete on
    requests or recordings.
  - Aggregate to `view` (and so to `edit` and `admin`): `get,list,watch` on `workloadaccessrequests` and
    `workloadaccesspolicies`. **Not** recordings.
  - New ClusterRole `workload-access-recording-reader`: `get,list,watch` on `workloadaccessrecordings`, for
    explicitly granting incident commanders replay.
  - New ClusterRole `workload-access-node-approver`: `approve` on `nodetargets` (operators bind it cluster
    wide, or add `resourceNames: ["pool:gpu"]`).
  - Controller roles: `system:controller:workload-access-controller` (requests status, events, recordings
    `deletecollection` for retention, `nodes` get) and `system:controller:workload-access-node-debug` (pods
    in the debug namespace, through the operator's RoleBinding).
- **Rationale**: Every permission maps to exactly one FR. `view` stops at metadata.
- **Alternatives considered**: Recording read in `view` (spec deviation #7 rejects it).

## R16. Controllers in kube-controller-manager

- **Decision**: Add two controllers, registered in `cmd/kube-controller-manager/app/access.go` (a new
  file, mirroring `lifecycle.go`), with names in `cmd/kube-controller-manager/names`, gated on
  `WorkloadAccessRequests`:
  1. `workload-access-request-controller` (`pkg/controller/workloadaccess/request`). It moves Approved to
     Expired at `expirationTime` and records `Expired`. It handles **retention GC**: once `endedTime` plus
     retention (`--workload-access-recording-retention`, default 720h) has passed, it deletes the request,
     and the GC deletes its recordings. The controller's identity holds the cluster-scoped delete
     permission. It runs **sev1 escalation**: a Pending `sev1` request created more than 10 min ago with
     no escalation recorded gets a `Escalated` condition and event, plus a hook notification. It never
     changes state. It also runs the **notification hook**, which sends request events to a webhook
     configured by `--workload-access-notification-config`, a kubeconfig-format file just like the audit
     webhook. The payload is built from an allow-list of fields, so recording data and tokens can't leak
     (FR-048).
  2. `workload-access-node-debug-controller` (R9).
- **Rationale**: This follows the evictionrequest precedent for gating and wiring. Expiry is enforced in
  the apiserver anyway (R12), so the controller's status write is bookkeeping and doesn't sit on the
  security path.
- **Alternatives considered**: Running the notifier in the apiserver (rejected: outbound calls from the
  apiserver for non-auth purposes are discouraged; KCM is already the controller home).

## R17. Events, audit, metrics (FR-047, FR-050, FR-051)

- **Decision**:
  - Events use `events.k8s.io/v1` with `regarding` = request. Reasons: `Filed`, `Approved`, `Denied`,
    `RequestUpdated` (note carries a JSON field diff, truncated to 1 KiB with a pointer to describe),
    `AmendmentApproved`, `Revoked`, `Done`, `Expired`, `Escalated`, `SessionStarted`, `SessionEnded`,
    `RecordingGap`, `NodeDebugReady`. Plus `StandingAccessInJITNamespace` on the Namespace.
  - Audit uses `audit.AddAuditAnnotation` in the session gate: `access.k8s.io/request`,
    `access.k8s.io/request-uid`, `access.k8s.io/session-id`, `access.k8s.io/approver`. The approve, deny,
    revoke, done and update calls are audited as ordinary API writes.
  - Metrics (component-base/metrics, ALPHA stability): `workload_access_requests_total{outcome}`,
    `workload_access_approval_latency_seconds` (histogram),
    `workload_access_active_sessions{verb}` (gauge, per apiserver),
    `workload_access_recorded_bytes_total{verb}`, `workload_access_session_refusals_total{reason}`,
    `workload_access_recording_flush_failures_total`.
- **Rationale**: Uses existing infrastructure. Cardinality stays bounded because there are no
  namespace or request labels.

## R18. kubectl `access` command

- **Decision**: Add `kubectl access` in `staging/src/k8s.io/kubectl/pkg/cmd/access`, registered in
  `cmd.go` only when the env gate `KUBECTL_ACCESS=true` is set. A new `cmdutil.FeatureGate` constant
  `AccessRequests FeatureGate = "KUBECTL_ACCESS"` follows `ApplySet`. The spec says `KUBECTL_ACCESS=1`, but
  kubectl's existing gate helper only accepts `"true"`. Decision: accept both `1` and `true` for this gate
  and document `true`. Subcommands: `request`, `list`, `describe`, `approve`, `deny`, `revoke`, `done`,
  `amend` (thin wrappers over update), `watch`, `replay`, `token`, `exec` (node-debug convenience).
  It uses the typed client generated for `access/v1alpha1`. `replay` streams chunks in order and sleeps
  for the recorded offsets. It has no `--speed` in Alpha.
- **Rationale**: Ordinary `kubectl exec/attach/port-forward` need no change (FR-022). The access command
  only adds workflow verbs.
- **Alternatives considered**: A krew plugin (rejected: the PRD wants it to ship with kubectl).

## R19. Version skew, upgrade, disable

- **Decision**:
  - With the gate off, the group isn't served and the authorizer type is rejected at startup, so data in
    etcd is inert. Turning the gate off cuts all JIT-granted access, because the authorizer is gone. That
    is fail closed.
  - HA skew: if some apiservers don't run the gate, a session reaching one of them is decided by RBAC
    alone. Since JIT namespaces have no standing exec, that means denied. Fail closed again.
  - kubelet skew is irrelevant, because streams are terminated at the apiserver (R10). For a kubelet
    without websocket support, the existing SPDY upstream path in the translator is used.
- **Rationale**: Every skew direction denies rather than grants.

## R20. Testing approach

- **Decision**: Follow the repository's layering:
  - **Unit tests** cover validation (`pkg/apis/access/validation`), strategies, the intersection and diff
    logic, coverage and owner-chain resolution, the authorizer, the gate's reservation function (fake
    storage), the recording sink's flush, backoff and abort, the token authenticator's request scoping,
    the admission plugin, the controllers (fake clients and fake clock) and kubectl commands.
  - **Integration tests** live in `test/integration/workloadaccess/`. They use a real etcd and
    `kubeapiserver` test server, with `framework.StartTestServer` and **3 apiservers sharing one etcd** for
    SC-004. A fake kubelet streaming endpoint (the existing remotecommand test server) handles
    exec/attach/port-forward.
  - **e2e tests** live in `test/e2e/auth/workload_access.go`, tagged `[Feature:WorkloadAccessRequests]`
    `[FeatureGate:WorkloadAccessRequests] [Alpha]`, for the real-kubelet path and node debug.
  - **Generated and verify**: `make update` covers deepcopy, conversion, defaults, protobuf, openapi,
    clients, listers, informers, apply configurations, declarative validation, API docs, and
    `hack/update-featuregates.sh` / `test/compatibility_lifecycle` reference data. `make verify` must pass.

## Spec decisions carried forward (no further research needed)

The 10 "Deviations from the PRD" in spec.md are treated as accepted inputs. The plan implements the
spec's version (re-approval for widening, requester-only actions, version-bound approvals, durable
reservations, unique session IDs, operator-only node approval, recording-reader permission, protected
recordings, live-checked scoped credentials, escalate-never-approve). The spec asks for eng-lead and sig-auth
sign-off on these. That sign-off is tracked as a KEP review item, not a planning blocker.
