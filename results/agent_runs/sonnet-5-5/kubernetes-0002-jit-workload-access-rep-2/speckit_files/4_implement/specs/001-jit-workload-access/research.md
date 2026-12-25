# Phase 0 Research: Just-in-Time Workload Access

All items below were open design questions for planning; none remain. The repo's constitution is an
unfilled template, so decisions are checked against `AGENTS.md` and existing Kubernetes conventions.

## D1. API shape: new group vs. extending `authorization.k8s.io` / `lifecycle`

- **Decision**: New group `access.k8s.io/v1alpha1` with three namespaced kinds. Public types in
  `staging/src/k8s.io/api/access/v1alpha1`, internal in `pkg/apis/access`, registry in `pkg/registry/access`.
- **Rationale**: Matches the spec's name `WorkloadAccessRequest` and label `access.k8s.io/mode=jit`. The
  `lifecycle` group (EvictionRequest) is the closest precedent for gated alpha groups, controller
  registration and storage provider layout.
- **Alternatives**: CRDs (rejected: need in-tree authorizer/admission/exec path and built-in RBAC);
  adding to `authorization.k8s.io` (rejected: that group is for review APIs).

## D2. Effective access = `status.approved ∩ spec` (reductions immediate, expansions inert)

- **Decision**: Approval copies the approved spec into `status.approved` and records `approvedSpecHash`.
  At decision time, effective targets/verbs = intersection; effective end = `approvedAt + min(approved.duration, spec.duration)`;
  effective session limit = the stricter of the two (unset = unlimited, so removing a limit is an expansion).
  The controller computes `status.pendingExpansion` (diff) for display and events.
- **Rationale**: No read-modify-write race between a requester shrinking and a controller reconciling; nothing
  can be granted by editing `spec` (FR-012, SC-002). FR-043 is satisfied because only the approval path writes `status.approved`.
- **Alternatives**: Two spec copies (`spec` / `requestedSpec`): more API surface, same semantics.
  Auto-applying reductions in the controller: asynchronous, breaks "immediately".

## D3. Approval path

- **Decision**: `POST .../workloadaccessrequests/{name}/approval` with a body carrying decision (`Approved`/`Denied`),
  `observedSpecHash` and optional message. The REST handler, not RBAC alone, enforces:
  approver UID ≠ requester UID; approver is not a service account or `system:` identity (FR-008);
  `observedSpecHash` equals the current hash, otherwise `409 Conflict` "stale" (FR-010);
  for node targets, a SubjectAccessReview-style check with namespace `""` for verb `approve`
  (FR-021); if `status.escalated`, members of the configured escalation group also qualify (FR-038).
  RBAC verb: `approve` on `workloadaccessrequests/approval`, same pattern as CSR approval.
- **Rationale**: Reuses a well-understood pattern; the hash check closes the TOCTOU window.
- **Alternatives**: Validating admission for approval: splits logic across two places. Webhook: not in-tree.

## D4. Authorization: allow-only authorizer + authoritative admission

- **Decision**: New authorizer mode `WorkloadAccess` (`plugin/pkg/auth/authorizer/workloadaccess`) reading a
  shared informer cache of requests. It returns `Allow` only for `create`/`get` on `pods/exec|attach|portforward`
  by the requester on a covered pod in a namespace labelled `access.k8s.io/mode=jit`, using effective access (D2);
  otherwise `NoOpinion` (so RBAC is unaffected, FR-019). If the cache is unsynced or older than 5 s, it returns `NoOpinion`.
  Authoritative enforcement is a `CONNECT` admission plugin (D5) which re-reads the request from etcd (quorum).
- **Rationale**: A stale cache can only cause a refusal (NoOpinion, or admission refuses), never a grant. Covers
  both SPDY (`create`) and WebSocket (`get`) per the existing `ensureAuthorizedForVerb` behaviour in `pkg/registry/core/pod/rest/authorize.go`.
- **Pod coverage**: pod target by name; workload target by walking `ownerReferences` (ReplicaSet→Deployment, Job,
  StatefulSet, DaemonSet) using informers, requiring controller=true owner chains (Edge Cases, spec).
- **Alternatives**: Authorizer alone (cannot count atomically); admission alone (RBAC would still refuse first,
  so exec would fail before admission).

## D5. Race-free session admission (limit + unique ID + recording start)

- **Decision**: Admission plugin handles `CONNECT` on `pods/exec|attach|portforward` when the user's access
  comes from a request (authorizer annotation in the request context) or a credential. It calls the
  internal `sessions` subresource, which does `GuaranteedUpdate` on the request:
  checks effective state and end time, checks `status.sessionsAdmitted < limit`, assigns
  `id = status.nextSessionID++`, appends a session record, all in one etcd transaction with
  resourceVersion preconditions. Optimistic-concurrency conflicts retry (bounded, jittered).
- **Rationale**: etcd serializes writers, so N attempts across any number of API servers admit ≤ limit (SC-005)
  and IDs are unique (FR-025). A session counts at admission (FR-016).
- **Alternatives**: In-memory counters (break with multiple API servers); count by `len(status.sessions)` computed
  before the write (the PRD bug the spec calls out).
- **Latency**: one quorum read + one write, ~ low tens of ms; the first recording chunk header is created
  concurrently. Subsequent chunk writes are async, preserving SC-009 and FR-026.

## D6. Recording capture: API-server stream broker

- **Decision**: For sessions under a request, `ExecREST/AttachREST/PortForwardREST.Connect` (gated) uses a broker:
  server side via `k8s.io/cri-streaming/pkg/streaming/remotecommand` (negotiates SPDY/WebSocket with the client),
  client side via `client-go/tools/remotecommand` to the kubelet. The broker tees stdin/stdout/stderr with
  timestamps into the recorder. Port-forward counts bytes per port stream and records open/close and ports; never payload.
- **Rationale**: Channels are already demultiplexed by those libraries; recording is exact and protocol-agnostic.
- **Alternatives**: Tee on the upgraded raw connection (must re-implement v4/v5 framing for two transports, brittle);
  kubelet/node-side recording (violates "no new node component").
- **Risk**: Behavioural differences vs. the raw proxy (resize, exit status, v5 close). Mitigation: reuse the same
  libraries kubectl and the kubelet use, and add integration tests comparing against non-JIT exec.

## D7. Recorder and fail-closed storage

- **Decision**: Chunks of ≤ 256 KiB are `WorkloadAccessRecording` objects named
  `<request>-s<sessionID>-c<seq>` with owner reference to the request and labels for request/session/user. Buffer is bounded; a
  background writer flushes at 256 KiB or 1 s. A session is refused if the header chunk cannot be created; if a
  flush fails after bounded retries, or the buffer fills, the session is closed with a message. Limits default to
  64 MiB per session and 256 MiB per request (`--workload-access-max-recording-bytes-per-session` / `-per-request`),
  tracked in `status.sessions[].recordedBytes` and a request total updated at flush time via the sessions subresource.
- **Rationale**: Reuses RBAC, GC, audit; the per-object size cap of etcd (1.5 MiB default) is far above 256 KiB.
- **Alternatives**: One object per session (grows unbounded, hits etcd limit); external object store (out of scope).
- **Note**: Recording limits are conservative defaults because etcd is the store; operators are told in docs to size etcd accordingly.

## D8. Reading recordings and who may

- **Decision**: Replay is served through `workloadaccessrequests/replay` (GET, streams chunks in order). RBAC verb
  `get` on that subresource goes to a new built-in `workload-access-recording-reader` role (aggregated into `admin`, not `view`).
  The authorizer additionally allows the requester for their own request. Direct `workloadaccessrecordings` access is for
  cluster operators and the replay handler (storage read, no end-user path).
- **Rationale**: RBAC cannot express "my own session", and recordings must be excluded from `view` (FR-029).
- **Alternatives**: Authorizer inspecting label selectors on `workloadaccessrecordings` list (fragile).

## D9. Credentials for terminal services

- **Decision**: `POST .../workloadaccessrequests/{name}/credential` returns a signed token (reusing the API server's
  service-account signing keys but with a distinct issuer `kubernetes.io/workload-access` and no service account claims, so the
  SA authenticator rejects it). A dedicated token authenticator authenticates it as the requester (name, UID, groups) and adds
  user extra `authentication.k8s.io/workload-access-request=<ns>/<name>`. Expiry = `approvedAt + 8h`, set once, so
  extensions need no re-issue (FR-035). The handler allows only the requester of an active request.
- **Confinement**: The `WorkloadAccess` authorizer is mandatory first in the chain when the gate is on; for users carrying the extra key it returns `Deny`
  for everything except the session verbs on covered pods, and `Allow` only per D4. Startup validation fails if the mode is
  enabled but not first, or if the gate is on and credentials would be issued without it. Impersonation by such users is denied by the same rule.
- **Rationale**: The token contains no authority (FR-034); revocation takes effect via live state; "can't determine state ⇒ refuse" (FR-018).
- **Alternatives**: SA tokens bound to an object (lifetime tied to object but authority from RBAC; would need Roles); per-request
  RoleBinding (standing-access style the feature replaces).

## D10. Live closing of sessions within 30 s

- **Decision**: A per-API-server `SessionRegistry` holds a cancel function per admitted session. It is driven by (a) the
  request informer (revoke, delete, target/verb removal, shortened duration), (b) a local timer at effective end, and
  (c) a watchdog: if the informer has not seen a sync/bookmark for 20 s, close all sessions (fail closed). Sessions are
  also closed when the pod is deleted (broker observes the pod watch via the same informer factory).
- **Rationale**: Only the API server holds the stream, so only it can close it; works even if the controller is down
  (spec edge case), and closure is within 30 s even with watch delays.
- **Alternatives**: Controller-driven kill via API (no endpoint to hold, and controller down breaks it).

## D11. Policy

- **Decision**: `WorkloadAccessPolicy` named `default`, one per namespace (validated), with `requireSessionLimit`, `maxDuration` (≤ 8h),
  `allowedVerbs`, `allowNodeTargets`. Enforced in create/update validation of requests (strategy, reading policy through the
  storage getter) and by the approval handler (re-check). Policy changes do not alter already-approved access (only new requests/updates).
  Tighten-only is structural: policy fields can only be more restrictive than the API defaults, and validated against the hard max.
- **Alternatives**: Admission webhook/VAP: not usable for a built-in feature with hard guarantees.

## D12. Node targets and debug pods

- **Decision**: On approval of a node target the controller creates a pod `wa-<request>-<node>` in the request's namespace using the
  `sysadmin` profile from `staging/src/k8s.io/kubectl/pkg/cmd/debug` (copy of the profile logic exposed as a library function, not a CLI
  dependency), labelled `access.k8s.io/request=<name>` and owned by the request. The controller deletes it at end.
  The pod is a covered target for the requester (exec/attach only, FR-020).
- **PSA**: The PodSecurity plugin gets a narrow, gated exemption: only the controller's identity `system:serviceaccount:kube-system:workload-access-controller`,
  only for pods with the request label and an owner reference to a `WorkloadAccessRequest`, and only when the object matches the generated
  sysadmin shape. The `WorkloadAccess` admission plugin separately rejects creation or update of pods carrying `access.k8s.io/request`
  by anyone else, so nobody else can use the exemption or forge coverage (FR-023, US7 #6).
- **Alternatives**: Dedicated system namespace for debug pods (contradicts FR-023 and complicates quota/ownership); per-user PSA
  exemptions in operator config (global and not tied to the request).

## D13. Delete protection and retention

- **Decision**: Request `BeforeDelete` refuses deletion by non-cluster-level users until `endedAt + retention` (default 720h, flag
  `--workload-access-retention`). "Cluster-level" = authorized for `delete` on `workloadaccessrequests` with namespace `""`.
  The controller and namespace controller satisfy it. Controller GC deletes expired requests (recordings follow via owner references).
  Recordings themselves have the same delete rule (checked against the owning request).
- **Alternatives**: Finalizer on requests (a namespace admin can remove finalizers).

## D14. Encryption at rest

- **Decision**: Recordings are a separate resource, so encryption applies only if the operator lists them. At API server startup with the gate on,
  if the encryption config covers `secrets` but not `workloadaccessrecordings.access.k8s.io`, startup fails with a message naming the missing
  resource. If no encryption is configured, a warning is logged.
- **Rationale**: Delivers FR-030's "at least as strongly as Secrets" without silent gaps.
- **Alternatives**: Storing chunks inside Secrets (quota and RBAC confusion; breaks `view`-denial semantics checks).

## D15. Escalation, notifications and hook

- **Decision**: The controller uses a delaying queue: for `sev1` requests pending 10 min it sets `status.escalated`, emits `Escalated`, and calls the hook.
  Escalation group via `--workload-access-escalation-group` (empty = notify only). Hook via controller config `notificationURL` (+ optional CA bundle);
  JSON payload is the event only, with bounded retries and a drop-and-metric on persistent failure (events remain authoritative). No auto-approval anywhere.
- **Alternatives**: Requiring an external controller for hooks (spec says optional hook is operator-configured).

## D16. Metrics

- **Decision**: `workload_access_requests_total{outcome}`, `workload_access_approval_duration_seconds`,
  `workload_access_active_sessions`, `workload_access_recording_bytes_total`, `workload_access_session_admission_duration_seconds`,
  `workload_access_session_admission_conflicts_total`; stability level ALPHA, registered with `component-base/metrics`.

## D17. Audit attribution

- **Decision**: The admission plugin sets audit annotations (`access.k8s.io/request`, `access.k8s.io/approver`, `access.k8s.io/session`) on the CONNECT
  event; approval, update and revoke are audited as normal API calls (annotations added for approver on approval).

## D18. kubectl

- **Decision**: `kubectl access` implemented in `staging/src/k8s.io/kubectl/pkg/cmd/access`, registered in `cmd.go` only when `KUBECTL_ACCESS=1`
  (precedent: kuberc / other env-gated features). Subcommands: `request`, `list`, `describe`, `approve`, `deny`, `revoke`, `done`, `watch`, `replay`, `credential`.
  `approve` reads the request, shows the spec hash, then sends it back (FR-010). `replay` honours recorded timing.

## D19. Testing strategy

- Unit: validation, strategy (reduction vs expansion matrix), authorizer coverage and fail-closed cases, credential guard, recorder bounds, controller sync.
- Integration (`test/integration/workloadaccess`): two API servers on one etcd for limit-N under 50 parallel attempts; approval rules; revocation closing a live session
  ≤ 30 s; controller-down expiry; credential lifecycle; retention delete; node debug pod with PSA `restricted`.
- Regression: existing authorizer, RBAC bootstrap policy (`testdata`), pod REST, and PSA tests unchanged with gate off (SC-006).
- E2E: one `[Feature:WorkloadAccessRequests]` alpha-gated scenario (request→approve→exec→revoke).

## D20. Defaults and open items resolved

- Recording chunk: 256 KiB. Cache staleness bound for authorizer: 5 s; watchdog: 20 s. Admission conflict retries: up to 10 with jitter.
- Credential audience/issuer constants live in `pkg/workloadaccess` and are not operator-configurable in Alpha.
- Namespace deletion by a cluster actor ends access immediately (informer sees deletion; registry cancels).
