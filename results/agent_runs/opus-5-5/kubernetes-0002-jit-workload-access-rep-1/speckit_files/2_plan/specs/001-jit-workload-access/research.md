# Phase 0 Research: Just-in-Time Workload Access

All Technical Context unknowns are resolved below. Nobody was available for clarification; each decision is the most conservative option consistent with the spec's invariants I-1…I-5 and existing Kubernetes conventions, and should be confirmed during KEP review.

Format per item: **Decision** / **Rationale** / **Alternatives considered**.

---

## R-1 API group, version, resources

- **Decision**: New group `access.k8s.io`, version `v1alpha1`, served only when feature gate `WorkloadAccessRequests` is on **and** `--runtime-config=access.k8s.io/v1alpha1=true`. Resources: `workloadaccessrequests` (namespaced; subresources `status`, `approval`, `token`), `workloadaccessrecordings` (namespaced), `workloadaccesspolicies` (namespaced). Internal package `pkg/apis/access`, external `k8s.io/api/access/v1alpha1`.
- **Rationale**: The spec's label is `access.k8s.io/mode`; matching the group keeps the label in a domain the API owns. Alpha APIs in Kubernetes require both gate and runtime-config (e.g. `certificates.k8s.io/v1alpha1`).
- **Alternatives**: `certificates.k8s.io` (wrong domain), `authorization.k8s.io` (that group holds non-persisted review APIs), CRDs (built-in authorizer and Connect path cannot depend on a CRD being installed).

## R-2 Amendments: how reductions apply immediately and expansions wait

- **Decision**: `spec` is the requested scope; `status.approvedScope` is the last scope a second person approved, together with `status.approvedGeneration`. The **effective scope** used everywhere (authorizer, gate, tracker, credential) is `intersect(spec, status.approvedScope)` — targets ∩, verbs ∩, `min(duration)`, `min(maxSessions)` (unset = ∞), end time capped at `firstApprovalTime + 8h` (or the lower ceiling). A spec reduction therefore takes effect as soon as the update is observed, without any status write. A spec expansion makes `spec ⊄ approvedScope`; the controller sets condition `AmendmentPending=True` with a computed diff. Approving an amendment copies `spec` into `approvedScope` **only if** the approval names the current `metadata.generation`; otherwise it is rejected with "request changed since you reviewed it (generation X → Y); re-read and approve again". The controller also normalises `approvedScope := intersect(spec, approvedScope)` after reductions so a removed target cannot be silently re-added later.
- **Rationale**: Gives I-1 by construction — nothing outside a second-person-approved scope is ever effective — and avoids a status write on the reduction path (FR-020 "immediately"). Generation binding closes the TOCTOU where a requester expands the spec after the approver loaded it.
- **Alternatives**: Separate `Amendment` objects (more objects, cross-object consistency); strategy writing status on spec update (breaks spec/status convention and the FR-017 status lock-down); PRD's immediate expansion (violates I-1).

## R-3 Approval mechanics and who may approve

- **Decision**: `PUT/PATCH workloadaccessrequests/{name}/approval` carries a decision (`Approve`, `Deny`, `Revoke`, `ApproveAmendment`, `DenyAmendment`) plus `generation`. RBAC gate: `update` on `workloadaccessrequests/approval`. In the REST handler, an additional `SubjectAccessReview`-style check through the in-process authorizer:
  - pod/workload targets: verb `approve`, group `access.k8s.io`, resource `workloadaccessrequests`, namespace = request namespace;
  - any Node target (in the request or the amendment): the same attributes with **namespace `""`**, which only ClusterRoleBindings satisfy.
  - Service accounts are refused unless they additionally pass verb `approve` on resource `workloadaccessrequests` subresource `serviceaccount-approval` at cluster scope (explicit operator grant; edge case "service accounts cannot approve").
  `Revoke` requires the namespace-scoped `approve` check (cluster-scoped for node targets). Denied/Revoked/Expired are terminal (validation rejects any further decision).
- **Rationale**: Mirrors CSR (`certificatesigningrequests/approval` + `approve` on `signers`). The cluster-scope check is the standard way to express "namespace rights do not suffice" (FR-036, SC-006).
- **Alternatives**: A separate `WorkloadAccessApproval` object (extra object and ordering problems); webhook approver (out of scope).

## R-4 Self-approval comparison

- **Decision**: Compare approver vs `spec.requester`: if both UIDs non-empty, by UID; else if both usernames non-empty, by username; else reject ("cannot verify approver is not the requester: identity has neither UID nor username"). Additionally reject when the approver is authenticated by a grant credential of any request (extra key present). Implemented in `approval.go`, unit-tested with UID/no-UID/impersonated identities.
- **Rationale**: Literal FR-014; grant credentials must never approve (they are session-only anyway, but defence in depth).
- **Alternatives**: Compare group membership (meaningless for four-eyes).

## R-5 Requester ends request (`kubectl access done`)

- **Decision**: One-way spec field `spec.relinquished: true`, settable only by the requester (strategy check). It is a scope reduction to zero: effective scope becomes empty immediately; the controller sets terminal condition `Revoked` with reason `RequesterDone`.
- **Rationale**: Requester has no `approve` permission; using the main resource keeps "requester-only spec edits" as the single rule (FR-019, FR-025).
- **Alternatives**: Letting requester call the approval subresource with `Revoke` (would need requester-specific exceptions in the approval path); deleting the request (blocked by retention protection, FR-049).

## R-6 Status write lock-down

- **Decision**: `workloadaccessrequests/status` is not granted to any built-in role except the controller's ClusterRole (`system:controller:workloadaccess-controller`). Session reservation and recorder updates run inside kube-apiserver directly against the registry store (`GuaranteedUpdate`), not via HTTP, so they need no RBAC. The approval REST handler writes only `conditions`, `approver(s)`, `approvedScope`, `approvedGeneration`, `firstApprovalTime`. The main-resource strategy resets status on update (standard `PrepareForUpdate`).
- **Rationale**: FR-017 and PRD deviation 8 — `admin` must not forge approvals or reset session counts.
- **Alternatives**: Field-level validation on status by caller identity (fragile, easy to miss a field).

## R-7 `WorkloadAccess` authorizer mode

- **Decision**: New mode `WorkloadAccess` (`--authorization-mode=Node,WorkloadAccess,RBAC` or structured `AuthorizationConfiguration` `type: WorkloadAccess`, accepted only when the gate is on). It returns `DecisionAllow` only when **all** hold, otherwise `DecisionNoOpinion` with a reason string:
  1. resource `pods`, subresource ∈ {`exec`,`attach`,`portforward`}, verb ∈ {`create`,`get`} (`get` covers legacy SPDY GET upgrades; `create` covers WebSocket and the `AuthorizePodWebsocketUpgradeCreatePermission` second check);
  2. the target namespace is labelled `access.k8s.io/mode=jit`, **or** it is the configured node-debug namespace;
  3. a request in the target namespace (or, for node-debug pods, the request referenced by the pod's `access.k8s.io/request-uid` label) is **active**, its requester matches the caller (R-4 rule), the effective scope contains the verb and covers the pod (R-11);
  4. if the caller holds a grant credential, the credential's request UID equals that request.
  Backed by shared informers (requests, namespaces, pods, ReplicaSets, Deployments, StatefulSets, DaemonSets, Jobs); indexes by `namespace/requesterUID` and `namespace/requesterName`.
- **Rationale**: Same shape as the Node authorizer. Allow/abstain only satisfies FR-004; RBAC still decides everywhere else (FR-003).
- **Alternatives**: Webhook authorizer (extra hop, availability coupling, can't share CAS with Connect); dynamically created RoleBindings (exactly the "forgotten binding" problem the feature removes, and can't enforce `maxSessions` or recording).

## R-8 Restricting grant credentials to session creation

- **Decision**: A **credential-scope guard** wraps the entire authorizer union (constructed in `pkg/kubeapiserver/authorizer/config.go`). For callers whose `user.Info.Extra` contains `authentication.kubernetes.io/workload-access-request-uid`, it returns `DecisionDeny` unless the request is a `pods/{exec,attach,portforward}` session create/get; in that case it delegates to the `WorkloadAccess` authorizer only (not RBAC), so the credential can never draw on the requester's standing RBAC. Callers without the extra pass straight through. Impersonating this extra can only *restrict* the impersonated identity, never widen it.
- **Rationale**: Satisfies FR-033(b) while keeping the `WorkloadAccess` mode itself allow/abstain-only (FR-004); same pattern as node-bound SA token extras being consulted by authorizers.
- **Alternatives**: Mint tokens for a synthetic user `system:workloadaccess:...` (breaks FR-033(a) attribution); rely on RBAC (requester's own rights would leak to the console, PRD deviation 6).

## R-9 Grant credential format

- **Decision**: `POST workloadaccessrequests/{name}/token` returns `authentication.k8s.io/v1 TokenRequest` (status.token, status.expirationTimestamp). Only the requester may call it (checked in REST against the R-4 rule; the `workload-access-requester` role grants `create` on the subresource) and only while the request is active. Token: JWT signed by the existing service-account token signer (`pkg/serviceaccount` generator, works with `ExternalServiceAccountTokenSigner`), `iss` = SA issuer, `aud` = `["access.k8s.io/workload-access"]` (never accepted by the SA authenticator since it is not in `--api-audiences`), `sub` = `system:workloadaccess:<ns>:<name>`, private claim `access.k8s.io` = `{namespace, name, uid, requester:{username, uid}}`, `exp` = `min(firstApprovalTime + 8h, firstApprovalTime + clusterMaxDuration)`, `iat`, `nbf`, `jti`. A new token authenticator (`pkg/serviceaccount/workloadaccess.go`) validates signature/audience/exp and returns `user.Info{Name: requester.username, UID: requester.uid, Groups: ["system:authenticated"], Extra: {request-uid, request-name}}`. It does **not** check live state — authorization and the session gate do, every time (FR-033(c)). Issuance is audited via the normal subresource audit event plus annotation `access.k8s.io/token-jti`.
- **Rationale**: Reuses the signer and JWKS publication operators already run; a distinct audience prevents cross-use; live-state checks make revocation immediate and extensions free of reissue (FR-033(d,e,f)).
- **Alternatives**: Opaque random tokens stored in etcd (new secret-at-rest + lookup path); embedding scope in the token (PRD deviation 6).

## R-10 Unknown request state (FR-030)

- **Decision**: Three layers.
  1. The authorizer's informers register with the apiserver's shared informer factory, so the existing `informer-sync` readyz check keeps the server out of rotation until synced.
  2. While unsynced, the authorizer returns `NoOpinion` with reason `workload access state not yet synchronized on this API server; retry in a few seconds`; the credential-scope guard returns `Deny` with the same reason for credential holders. Never `Allow`.
  3. The session gate (R-12) re-reads the request from storage with a quorum read before reserving; a storage error yields `503 ServiceUnavailable` with `Retry-After: 2` and the same message.
- **Rationale**: Covers spec acceptance 6.5 and SC-007 "immediately after API server restart".
- **Alternatives**: Blocking authorizer until sync (stalls unrelated requests); token-embedded fallback (PRD, rejected).

## R-11 Coverage and forged owner references

- **Decision**: Shared package `pkg/workloadaccess/coverage`. A pod is covered by a target if:
  - `Pod` target: name match in the request's namespace. No UID pinning: StatefulSet pods are recreated under the same name mid-incident, and replacing a pod by name already requires `create pods` in the namespace;
  - workload target: the pod carries the admission-stamped annotation `access.k8s.io/verified-controller: "<owner-uid>"` (R-11a) **and** the verified chain resolves: Pod →(controller ref, UID match, object exists, selector matches pod labels)→ ReplicaSet →(same)→ Deployment; or Pod → StatefulSet / DaemonSet / Job directly. Chains of other shapes are not covered.
  - Node target: the pod is in the node-debug namespace, has labels `access.k8s.io/request-uid=<uid>` and `access.k8s.io/node=<node>`, `spec.nodeName == node`, and the controller-ref is the request's controller-owned debug marker (R-20).
  Coverage is evaluated at every authorization and every session start (edge case "re-parented").
  - **R-11a**: In JIT namespaces the `WorkloadAccess` admission plugin, on pod CREATE, strips any client-supplied `access.k8s.io/verified-controller` annotation and sets it to the controller-ref UID only when the creating user is the built-in controller identity for that owner kind (`system:serviceaccount:kube-system:{replicaset,statefulset,daemon-set,job}-controller`, or `system:kube-controller-manager` when `--use-service-account-credentials=false`). On UPDATE, the annotation is immutable.
- **Rationale**: FR-008 alone (UID + controller flag) is forgeable by anyone who can `get` the owner and `create pods`; acceptance 1.8 requires the forged pod not be covered. Provenance from admission is the only unforgeable signal available without node-side changes.
- **Consequence (documented in migration guide)**: Pods created before the gate was enabled lack the marker; target them by name, or roll the workload once after enabling.
- **Alternatives**: `managedFields` manager name (client-settable); selector-only matching (label-forgeable); blocking pod creation with foreign controller refs (breaks third-party controllers).

## R-12 Session slot reservation, identity and attribution

- **Decision**: In `ExecREST/AttachREST/PortForwardREST.Connect`, when the gate is on, call `session.Gate.Admit(ctx, pod, verb)`:
  1. Find active requests of the caller covering pod+verb (informer). None → return the unmodified handler (request was authorized by plain RBAC; behaviour identical to today).
  2. Pick deterministically: earliest `firstApprovalTime`, then lexicographic name. Credential callers: only their bound request.
  3. `GuaranteedUpdate` on the request (quorum, resourceVersion precondition): re-check active + effective scope + coverage against fresh object; check `status.sessionsOpened < effective maxSessions`; check `len(status.sessions) < 1000`; set `sessionsOpened++`, append `Session{id: sessionsOpened, user, verb, target, container, startTime, apiServerID, recordingPrefix}`. CAS conflict → retry (bounded 5×, jittered); final failure → 503 retryable.
  4. Create recording chunk 0 (header). Failure → mark session `Failed` (best-effort) and refuse with "session refused: recording could not be started: <err>".
  5. Add audit annotations `access.k8s.io/request`, `access.k8s.io/request-uid`, `access.k8s.io/session`, `access.k8s.io/approver`.
  Session IDs are the monotonic `sessionsOpened` counter — unique, stable, independent of observer (FR-028). The counter never decreases (acceptance 5.3).
- **Rationale**: etcd CAS gives linearizable slot allocation across any number of apiservers (FR-027, SC-005). One write on the interactive path fits the 1 s budget.
- **Alternatives**: Lease-per-slot objects (N writes, cleanup); in-memory counters (not multi-server safe); PRD async append (races).

## R-13 Intercepting streams for recording

- **Decision**: For sessions admitted by the gate, always use apiserver-side translation: exec/attach via `translator.NewStreamTranslatorHandler`, port-forward via `translator.NewTunnelingHandler`, ignoring the `ExtendWebSocketsToKubelet` pass-through. The gate wraps the translator's client-side stream endpoints with recording tees (`session/tee.go`). Legacy SPDY upgrade requests from clients (kubectl < 1.30 or clients with `KUBECTL_REMOTE_COMMAND_WEBSOCKETS=false`) are refused for gated sessions with "recorded sessions require WebSocket streaming (v5.channel.k8s.io); upgrade kubectl to ≥1.30 or unset KUBECTL_REMOTE_COMMAND_WEBSOCKETS". Kubelet side stays SPDY (still supported).
  Port-forward recording for Alpha: session open/close, requested ports (from `PodPortForwardOptions`), bytes in each direction per port data stream, observed from the tunneled SPDY stream headers via `k8s.io/streaming` SPDY framer in read-only mode. Payload never stored.
- **Rationale**: The translator already demultiplexes channels; reusing it avoids a parallel protocol implementation and any node-side change. The SPDY refusal is the fail-closed choice (I-4).
- **Alternatives**: Record at kubelet (new node component, out of scope); parse raw frames in pass-through (duplicate code, harder to bound).

## R-14 Recording format, chunking and failure handling

- **Decision**: `WorkloadAccessRecording` objects, name `<request-name>.s<session>.c<chunk>` (request names are validated to ≤200 chars to fit). Each chunk holds ≤256 KiB of `events` (`offsetMicros`, `stream` ∈ {stdin, stdout, stderr, resize, pf-open, pf-close, pf-bytes}, `data []byte` or counters). Chunk 0 is a header with attribution (FR-045). Flush on 256 KiB or every 5 s. Writes are asynchronous with a bounded in-memory buffer (4 chunks); if the buffer is full the stream is back-pressured (reads paused) rather than dropped. If a flush fails, retry with backoff for up to 20 s; then the session is closed with "session closed: recording failed: <err>" (≤30 s, FR-043). A final chunk carries `final: true` and `endTime`. Per-session cap (`--workload-access-max-session-recording-bytes`, default 16 MiB) and per-namespace cap (`--workload-access-max-namespace-recording-bytes`, default 1 GiB, accounted from `status.recordedBytes` across requests — approximate within one chunk per concurrent session) close the session with "session closed: recording size limit (<limit>) reached" (FR-051). Writes go through the registry store in-process as the apiserver; the recorder updates `status.sessions[i].recordedBytes/endTime` with `GuaranteedUpdate` at session end only (no status churn mid-session; FR-044).
- **Rationale**: Bounded objects in etcd with an existing escape hatch (`--etcd-servers-overrides`). Back-pressure instead of drop preserves I-4 without interrupting healthy sessions.
- **Alternatives**: Single growing object (size limit); external object store (deferred to Beta per spec).

## R-15 Enforcing revoke/expiry/scope loss on open sessions

- **Decision**: Each apiserver keeps a `session.Tracker` (map request UID → open sessions with cancel funcs). An informer handler on requests re-evaluates on every change; a 5 s ticker handles time-based expiry. A session is closed when its request is no longer active, its pod/verb no longer in the effective scope, or recording failed. Close writes the message to the error channel (v5 status channel) before closing. Worst-case latency: informer delay (≪5 s typical) + ≤5 s tick ≪ 30 s.
- **Rationale**: Sessions live on the apiserver that proxies them; only that server can cut them.
- **Alternatives**: Central controller killing sessions (no handle to streams).

## R-16 Recording read access and audit (FR-047, FR-048)

- **Decision**: Recording content lives only in `workloadaccessrecordings`; `view` gets nothing on that resource. New ClusterRole `workload-access-recording-reader` (`get`,`list`,`watch` on `workloadaccessrecordings`), aggregated into `admin` via `rbac.authorization.k8s.io/aggregate-to-admin: "true"`. Session metadata lives in request status (visible to `view`). For FR-048, the registry adds audit annotation `access.k8s.io/recording-read` on every get/list/watch of recordings, and the default-policy guidance (operator-config contract) requires a `Metadata`-level audit rule for `access.k8s.io` resources; the apiserver logs a startup warning if the gate is on and the loaded audit policy would drop `workloadaccessrecordings` reads (policy evaluated with a synthetic attributes check).
- **Rationale**: Audit policy is operator-owned; Kubernetes cannot force it, but can make the gap loud.
- **Alternatives**: A replay subresource that streams content (same audit dependency, more code).

## R-17 Immutability, deletion protection, retention

- **Decision**: Recording strategy rejects all updates; `create`/`delete` on recordings are refused by admission unless the caller is the apiserver loopback identity (`system:apiserver`) or the controller (retention). Requests: admission rejects DELETE while active, or while `now < endTime + retention` and `status.sessionsOpened > 0`, unless the caller passes a cluster-scoped check for verb `delete` on `workloadaccessrequests` subresource `retention-override` (cluster-admin has it via `*`; no built-in role aggregates it). Recordings carry an ownerReference to the request (`blockOwnerDeletion: true`) so GC removes them when the controller deletes the request after retention (default 30 d, `--workload-access-recording-retention` on KCM).
- **Rationale**: FR-049/FR-050; PRD deviation 9.
- **Alternatives**: Finalizers (namespace admins can remove finalizers via update; admission is stronger).

## R-18 Guarding the JIT label (FR-002)

- **Decision**: The `WorkloadAccess` admission plugin rejects namespace CREATE/UPDATE that adds, changes or removes label `access.k8s.io/mode` unless the caller is authorized for verb `update`, group `access.k8s.io`, resource `jitnamespaces`, name `<ns>`, namespace `""` (only ClusterRoleBindings can grant it; `cluster-admin` has it). Message: "setting access.k8s.io/mode requires cluster-scoped permission 'update jitnamespaces.access.k8s.io'".
- **Rationale**: A namespaced Role can grant `update namespaces` on its own namespace object; this check closes that.
- **Alternatives**: ValidatingAdmissionPolicy shipped as manifest (operator could forget to install).

## R-19 Policy singleton and cluster ceilings

- **Decision**: `WorkloadAccessPolicy` must be named `default` (validation), giving at most one per namespace (FR-052). Fields: `requireMaxSessions`, `maxDuration`, `allowedVerbs`, `allowNodeTargets` (default true). Cluster ceilings are kube-apiserver flags (`--workload-access-max-duration` ≤8h default 8h, `--workload-access-allowed-verbs`, `--workload-access-require-max-sessions`); node targets cluster-wide off via gate `WorkloadAccessNodeTargets` or `--workload-access-allow-node-targets=false`. Effective policy = tighter of ceiling and namespace policy. Enforced by admission (has listers) at CREATE and at spec UPDATE (FR-053). Policy changes do not touch active approvals.
- **Rationale**: Flags are the simplest Alpha surface; can graduate to a config file/API in Beta.
- **Alternatives**: Cluster-scoped `WorkloadAccessClusterPolicy` object (more API to review for Alpha).

## R-20 Node debug environment

- **Decision**: Controller (KCM) creates, on approval of a Node target, pod `wa-<request-uid[:8]>-<node>` in `--workload-access-node-debug-namespace` (default `kube-workload-access`, created and labelled `pod-security.kubernetes.io/enforce=privileged` by the operator — the only PSA relaxation, scoped to that namespace; FR-039). Spec mirrors `kubectl debug node --profile=sysadmin`: `nodeName`, `hostPID`, `hostNetwork`, `hostIPC`, privileged container, host root at `/host`, image from `--workload-access-node-debug-image` (default the same busybox kubectl uses), `restartPolicy: Never`, tolerations all, labels `access.k8s.io/request-uid`, `access.k8s.io/request-namespace`, `access.k8s.io/request-name`, `access.k8s.io/node`. `activeDeadlineSeconds` = remaining effective duration as a backstop. Removed within 60 s of request end (informer-driven + 10 s resync). The namespace grants no RoleBindings; only the controller SA can create/delete pods there; the `WorkloadAccess` authorizer allows exec/attach only to the requester (R-7). The admission plugin rejects pod CREATE/UPDATE/DELETE and `pods/ephemeralcontainers` in that namespace from anyone but the controller and cluster-scoped admins.
- **Rationale**: FR-037–FR-040; PRD deviations 2 and 3.
- **Alternatives**: Debug pod in tenant namespace (tenant escape); ephemeral container on an existing pod (doesn't give host namespaces reliably).

## R-21 sev1 escalation and notification hook

- **Decision**: Controller requeues pending `sev1` requests; at 10 min after creation and every 10 min after, emits Event `EscalationNeeded` on the request and a hook message (`kind: Escalation`). Never changes conditions. Hook: KCM flag `--workload-access-notification-webhook-config` (kubeconfig-format file, as audit webhooks use), delivered via `k8s.io/apiserver/pkg/util/webhook.GenericWebhook` with backoff; messages are JSON `WorkloadAccessNotification` (see operator contract) and never include recording content. Escalation addressees are expressed as `audience: [namespace-approvers, cluster-approvers]`; resolving people is the receiver's job.
- **Rationale**: FR-018, FR-057; PRD deviation 7.
- **Alternatives**: Auto-approve (rejected by spec).

## R-22 Events and metrics

- **Decision**: Events (reason names): `RequestFiled`, `RequestApproved`, `RequestDenied`, `RequestUpdated` (message includes field diff and `state=applied|pending-approval`), `AmendmentApproved`, `AmendmentDenied`, `RequestRevoked`, `RequestExpired`, `RequestCompleted`, `EscalationNeeded`, `SessionStarted`, `SessionEnded`, `SessionRefused`. Controller emits lifecycle events (from informer old/new diff; on missed transitions after restart it emits with "diff unavailable"); apiserver emits session events through an events/v1 recorder on the loopback client. Metrics (`component-base/metrics`, ALPHA stability): `workload_access_requests_total{result}`, `workload_access_approval_latency_seconds` (histogram), `workload_access_active_sessions` (gauge, per apiserver), `workload_access_recorded_bytes_total`, `workload_access_session_refusals_total{reason}`, `workload_access_recording_failures_total`.
- **Rationale**: FR-056, FR-058. Low-cardinality labels only (no namespace label).

## R-23 kubectl

- **Decision**: `kubectl access` registered only when `KUBECTL_ACCESS=1` via the existing `cmdutil.FeatureGate` mechanism (`KUBECTL_ACCESS`). Subcommands per contract. `replay` lists recordings by label `access.k8s.io/request-uid` and session, sorts chunks, and writes events to the terminal honouring `offsetMicros` (no `--speed`, per spec). `request` uses `--pod|--deployment|--statefulset|--daemonset|--job|--node` (repeatable), `--verb` (repeatable), `--for`, `--reason` (required), `--incident`, `--severity`, `--max-sessions`. `approve` sends the generation it displayed. Plain `kubectl exec/attach/port-forward` are unchanged; on 403 in a JIT namespace the server message already points at `kubectl access request` (FR-031).
- **Rationale**: Matches spec decision on CLI placement.

## R-26 Listing standing session access (FR-005)

- **Decision**: `kubectl access standing` evaluates RoleBindings/ClusterRoleBindings client-side with `k8s.io/component-helpers/auth/rbac/validation` and reports subjects holding `pods/{exec,attach,portforward}` in JIT namespaces. Extra subcommands `amend` and `token` are added alongside FR-060's list because stories 4 and 6 need a CLI path.
- **Rationale**: Read-only, no new server API; the operator running it already has RBAC read access. Webhook/ABAC grants cannot be enumerated and the output says so.
- **Alternatives**: Controller-emitted Events on namespaces (expire after 1 h); a new aggregated "who-can" API (scope creep).

## R-24 Gate off / label removed / storage

- **Decision**: Gate off on apiserver: authorizer mode refuses to start if configured (clear error), REST storage not installed, stored objects stay in etcd untouched and reappear on re-enable (FR edge case). Label removed: authorizer abstains, Connect path skips the gate for new sessions; existing tracked sessions continue to their own end/expiry (edge case says "not interrupted"). Storage version `v1alpha1`.

## R-25 Proving SC-005 and fail-closed claims

- **Decision**: Integration test starts 3 apiservers against one etcd (`test/integration/framework` `StartTestServer` ×3 with shared storage), files+approves a `maxSessions: 1` request, fires 100 concurrent `Admit` calls distributed across servers, asserts exactly one success; loop count is configurable (1 000 in a periodic job, 20 in presubmit). Recording fault injection uses an admission webhook in the test that rejects `workloadaccessrecordings` creates. Restart test stops/starts an apiserver and presents a grant credential before informer sync.

---

## Invariant trace

| Invariant | Enforced by |
|-----------|-------------|
| I-1 Four-eyes never bypassed | R-2 effective scope ∩ approved; R-3 approval binding to generation; R-4 self-approval; R-6 status lock-down; R-8 credential cannot reach RBAC; R-21 no auto-approve |
| I-2 Tenant boundary | R-3 cluster-scope approve for Node targets; R-18 label guard; R-20 debug pods outside tenant namespaces; R-11 coverage limited to request's own namespace |
| I-3 Access ends with request | R-7/R-12 live-state checks; R-9 no embedded scope; R-15 tracker closes sessions; R-20 debug pod removal |
| I-4 No unrecorded session | R-12 step 4 chunk-0 before stream; R-13 SPDY refusal; R-14 back-pressure, cap → close, flush failure → close |
| I-5 Recordings are evidence | R-16 separate resource/role; R-17 immutability, deletion protection, retention |
