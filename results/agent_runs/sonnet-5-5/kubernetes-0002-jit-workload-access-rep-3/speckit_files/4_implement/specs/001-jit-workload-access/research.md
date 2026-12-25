# Phase 0 Research: Just-in-Time Workload Access

Each entry: Decision, Rationale, Alternatives considered. Repo facts were checked against this checkout (`DefaultKubeBinaryVersion` 1.38; pod subresource handlers in `pkg/registry/core/pod/rest/subresources.go`; `cri-streaming` and `streaming` staging repos; `lifecycle.k8s.io/v1alpha1` as a recent alpha-API template).

## R0. Constitution

- **Decision**: Treat `AGENTS.md` and Kubernetes API/feature-gate conventions as the gate set. `.specify/memory/constitution.md` is the unfilled template.
- **Rationale**: An empty constitution has nothing to check; inventing principles would be noise.
- **Alternatives**: Run `/speckit-constitution` here. Rejected: out of scope for this step.

## R1. API group and kinds

- **Decision**: New group `access.k8s.io`, `v1alpha1`. Kinds: `WorkloadAccessRequest` (namespaced), `WorkloadAccessPolicy` (namespaced, one per namespace, name `default`). `WorkloadAccessRecordingChunk` exists internally only.
- **Rationale**: The PRD names `WorkloadAccessRequest`; a dedicated group keeps RBAC and discovery clean and follows how `lifecycle.k8s.io` was added.
- **Alternatives**: put it in `authorization.k8s.io` (that group holds non-persisted review objects only); a CRD (cannot hook the pod connect path or be an in-tree authorizer input, and CRDs cannot be gated by an in-tree feature gate).

## R2. How access is granted: authorizer vs generated RBAC

- **Decision**: In-tree add-only authorizer, mode `WorkloadAccess`, enabled by naming it in `AuthorizationConfiguration` (the "explicit authorization configuration step", FR-039). Returns Allow or NoOpinion only. Decision logic: feature gate on, namespace carries the JIT label, resource is `pods` with subresource `exec`/`attach`/`portforward`, request is active (approved, not ended, within window), user UID equals requester UID, verb permitted, pod covered.
- **Rationale**: Live state, instant revocation, no residual objects, cannot remove other permissions (FR-019). Placed before RBAC so Allow short-circuits; Deny is never returned so webhook and RBAC outcomes are unchanged.
- **Alternatives**: controller-created RoleBindings (lag, cleanup, residual access); admission-only enforcement (cannot add permission, only remove).

### R2a. Coverage of workload targets

- **Decision**: Resolve pod to owner chain with the pod informer plus owner lookups (Pod → ReplicaSet → Deployment, StatefulSet, DaemonSet, Job). Chain depth capped at 4. An unresolvable owner means not covered (edge case in spec). Indexed in the authorizer cache by pod UID, invalidated on pod/owner events.
- **Alternatives**: label selectors (can be gamed by relabelling a pod).

### R2b. Fail closed on stale state

- **Decision**: Authorizer returns NoOpinion until the request, namespace and pod informers report `HasSynced`. The authoritative check is repeated in the connect path with a live quorum read (R3), so cache lag can never extend access past that read. The 30 s closing guarantee comes from the controller (R5) plus the per-session context cancel in the connect path.
- **Rationale**: Cache staleness is bounded to informer lag; the live read plus CAS removes it for session admission, which is where FR-018/FR-029 matter.

## R3. Session admission, limits and recording on the connect path

- **Decision**: Add a `SessionGate` interface to `ExecREST`, `AttachREST` and `PortForwardREST`. When the gate is enabled and the namespace is JIT, `Connect`:
  1. does a quorum GET of the request (ignores the cache); refuses on any error (FR-019);
  2. re-evaluates active/target/verb/user UID;
  3. if a session limit is set, reserves a slot with an optimistic-concurrency update of `status.sessionsAdmitted` (retry on conflict, refuse when at limit). This is the only on-path write, and only for limited requests. Unlimited requests allocate a session id locally (`<request-uid-prefix>-<random>`), so recordings cannot collide (FR-026);
  4. opens the recording path (first chunk write must succeed, otherwise refuse with "recording unavailable", FR-023);
  5. returns the recording proxy handler (R4) bound to a context that the controller or a revocation watch can cancel.
- The ledger entry (`status.sessions[]`: index, user, verb, target, start/end) is appended asynchronously by a per-apiserver writer with retry. It never blocks the stream (FR-027). The audit log entry is written at admission with request and approver annotations (FR-038).
- **Rationale**: A counter updated by CAS is correct across replicas; deriving counts from `len(status.sessions)` on cached data is exactly the PRD flaw D6. Keeping index allocation local for unlimited requests keeps the common path free of etcd writes.
- **Alternatives**: separate `Lease`-style counter object (an extra object per request for no gain over CAS on status); counting from audit events (not atomic).

## R4. Recording mechanism

- **Decision**: The API server terminates the client connection using `k8s.io/cri-streaming` `remotecommand.ServeExec/ServeAttach` and `portforward.ServePortForward` (they already speak SPDY and WebSocket variants) and implements their `Executor/Attacher/PortForwarder` by dialing the kubelet with client-go `remotecommand` executors and `portforward`. Reader/writer wrappers tee stdin, stdout and stderr with monotonic timestamps into a recorder. Port-forward records open/close, ports, byte counts only.
- **Format**: asciicast-like JSON lines `[offset_ms, stream, base64 data]`, gzip-compressed, cut into chunks of at most 256 KiB compressed, key `<request>/<session>/<seq>`. Per-request budget default 64 MiB compressed (assumption in spec; flag `--workload-access-recording-budget`). Over budget: end the session with a clear message.
- **Scope of the new path**: used only for JIT namespaces and only when the gate is on. Other namespaces keep the existing proxy handler (SC-010).
- **Rationale**: Reusing the existing streaming server code avoids hand-written protocol parsing. Recording requires seeing plaintext streams, which the opaque upgrade proxy never does.
- **Risk (largest in the plan)**: client protocol parity (v5 websocket, resize, exit status propagation). Mitigation: reuse the compat test patterns in `pkg/client/tests` against both paths; integration test comparing behaviour with and without the feature.
- **Alternatives**: patch the upgrade-aware proxy to decode frames (duplicates protocol code); sidecar in kubelet (violates N2); audit-level request/response logging (no stdin, no replay).

## R5. Controller

- **Decision**: `workload-access-controller` in kube-controller-manager, name in `cmd/kube-controller-manager/names`, descriptor-registered like `evictionrequest-controller`, gated by the feature gate. Responsibilities: mark `Expired` at end time; set `Revoked` on completion or revocation; cancel sessions (see R6); create and delete node debug pods; sev1 escalation after 10 minutes (events plus webhook, never approve); notification delivery (best-effort, async, retried with backoff, never blocks); retention deletion; metrics.
- **Leader change/restart**: no access is derived from controller state. The authorizer and gate recompute from the request spec/status every time, so a stale or absent controller can delay status labels and node debug cleanup but not grant access. Expiry is enforced by timestamp comparison in the gate; the controller only reconciles the visible state.

## R6. Closing open sessions within 30 s

- **Decision**: Each API server holds a registry of its live sessions keyed by request UID. A watch on requests (the same informer the authorizer uses) cancels sessions when the request leaves Active or its window ends. A timer per session cancels at end time, and a periodic reconcile (10 s) re-reads state as a backstop for missed watch events. Sessions on a replica that has lost its watch for more than 10 s are closed (fail closed). After an API server restart no sessions survive, so none outlive revocation.
- **Rationale**: Works on any replica with no cross-replica RPC.
- **Alternatives**: controller tells each apiserver (needs peer discovery); rely on token expiry (not enough, see D5).

## R7. Approval, update and expansion model

- **Decision**: Spec holds requester-owned fields. Approval state lives in `status`. Subresource `workloadaccessrequests/approval` is the only writer of approval fields, requiring verb `approve` on the resource, checked in the REST layer in addition to RBAC. It sets approver from the authenticated user, rejects equal UID and non-human identities (service account or system-prefixed users, and any user that has no `Authentication`-provided human attribute: the rule is "username does not start with `system:`" and the user is not a service account), and carries `observedGeneration` plus a `specHash`. Approval is rejected if `specHash` differs from the current spec (FR-011, optimistic concurrency).
- Spec updates are classified in strategy `PrepareForUpdate`: a diff that adds targets, verbs or duration goes into `status.pendingExpansion` (the approved fields are retained); reductions are applied immediately. Requester-writable fields are limited to targets, verbs, duration, session limit (decrease only after approval), reason, incident, severity. The requester cannot write `status` or `metadata.finalizers`, and cannot delete (RBAC plus a delete guard in the strategy, FR-025).
- Total duration cap: 8 h from first approval, enforced in validation (FR-003, Story 3 scenario 6).
- Node targets: the `approval` subresource additionally performs a SubjectAccessReview-style check for `approve` on `workloadaccessrequests/node-targets` at cluster scope (FR-021).
- **Alternatives**: a separate `WorkloadAccessApproval` object (extra object and ordering problems); one-shot `spec.approved` boolean (self-approval).

## R8. Expiry and the 8 h cap

- **Decision**: `status.activeFrom`, `status.activeUntil` derived at approval and at expansion approval. Gate and authorizer refuse at or after `activeUntil` (inclusive boundary per the spec edge case). The hard cap `firstApprovedAt + 8h` is stored in `status.maxEnd`.

## R9. Node targets and debug pods

- **Decision**: On cluster-level approval the controller creates a pod `wa-<request>-<hash>` in the request namespace, `spec.nodeName` set, labels `access.k8s.io/request=<name>`, owner reference to the request, built from the same code as the `kubectl debug node` profile (`staging/src/k8s.io/kubectl/pkg/cmd/debug` profile; move the profile builder to a shared location if it is not importable from the controller). Removed when the request ends; finalizer-free, with the controller's periodic sweep for orphans.
- **PSA**: configure the exemption by username of the controller (`system:controller:workload-access-controller` when service account credentials are used) via PodSecurity exemptions in `AdmissionConfiguration`, documented as a required operator step. The plan adds no exemption for anyone else. The namespace guard admission plugin refuses node debug pods (label `access.k8s.io/request`) from any identity other than the controller, so the exemption cannot be reused.
- **Alternatives**: exempting a namespace (any user in it could then create privileged pods).

## R10. JIT namespace mode and policy

- **Decision**: Label `access.k8s.io/mode=jit` on the Namespace. Admission plugin `WorkloadAccessNamespaceGuard` rejects adding, changing or removing the label unless the user is authorized for `update` on the virtual resource `namespaces/workload-access-mode` at cluster scope (FR-034). Policy fields: `maxDuration` (≤ 8 h), `allowedVerbs`, `allowNodeTargets`, `requireSessionLimit`, plus `maxSessions`. Policy writes need explicit permission, granted to cluster operators only; the `admin` aggregation role grants `get/list/watch` on policies. Validation enforces tighten-only against the platform maximum.
- Node-target limits beyond allow/deny (for example a shorter maximum duration) are API server flags set by cluster administrators.
- **Rationale**: A namespace admin who can edit the policy can remove the compliance constraint they are meant to be bound by.

## R11. Credential for terminal services

- **Decision**: `POST .../workloadaccessrequests/<name>/credential` returns a JWT signed by the existing service-account signing keys (no new key management). Claims: issuer, audience `access.k8s.io/session`, subject the requester username, `kubernetes.io/workloadaccess` containing request name, namespace, request UID and requester UID. `exp` = `firstApprovedAt + 8h` capped at the credential endpoint's `expirationSeconds` (default and max: the maximum possible end; explicitly bounded, FR-030). It carries no scope claim. A dedicated authenticator accepts it only for `pods/exec|attach|portforward` paths; elsewhere it yields an authentication failure (FR-031). The gate then evaluates the live request exactly as for a user (FR-029). If the request informer is unsynced the authenticator refuses (FR-029/Story 7 scenario 6).
- Resulting user: requester's username and UID, extra `authentication.kubernetes.io/workloadaccess-request` so audit and the gate can attribute it. The authorizer's UID match uses the requester UID.
- **Alternatives**: bound service account tokens (identity is a SA, not the engineer, and cannot be tied to the request); long-lived scope-bearing token (PRD D5).

## R12. Eventing, notifications, metrics, audit

- **Decision**: Events recorded by the registry/controller using the standard `events.k8s.io` recorder, reasons: `Filed`, `Approved`, `Denied`, `Updated` (with diff in message and annotation), `ExpansionApproved`, `Revoked`, `Expired`, `Escalated`. Notification hook: URL in controller flags (`--workload-access-notification-url`), POST of JSON event, best-effort. Metrics (component-base legacyregistry): `workload_access_requests_total{result}`, `workload_access_approval_latency_seconds`, `workload_access_active_sessions`, `workload_access_recorded_bytes_total`. Audit: annotations `access.k8s.io/request`, `access.k8s.io/approver` on session start/end audit events.

## R13. Retention

- **Decision**: Controller deletes ended requests after `--workload-access-retention` (default 720 h) from `status.endedAt`; chunks have owner references and are deleted by the garbage collector. Requesters have no delete verb; the strategy also rejects delete by the requester UID.

## R14. kubectl

- **Decision**: Implement as `kubectl access` in `staging/src/k8s.io/kubectl/pkg/cmd/access`, registered only when `KUBECTL_ACCESS=true` (opt-in env switch, spec assumption; same pattern as other alpha-gated kubectl features). Subcommands: `request`, `list`, `describe`, `approve`, `deny`, `revoke`, `done`, `watch`, `replay`. `replay` reads chunks via the `recording` subresource and replays with original timing; `--session` selects one.
- **Deferred**: `WorkloadAccessRequestTemplate`, replay `--speed` and search (Beta).

## R15. Testing strategy

- **Decision**: unit tests for each package. Integration tests (`test/integration/workloadaccess`) for: 50-way concurrent admission against limit N (SC-005); revocation and expiry closing within 30 s on two apiserver instances; unsynced-cache fail-closed; self-approval and non-human approval; node approval by namespace admin vs cluster operator; credential use after revoke/shorten. Behaviour parity tests (existing exec/attach/portforward tests with the gate off, SC-010). Latency test for SC-009 using an injected slow ledger writer. e2e: end-to-end happy path with `kubectl`.
- **Rationale**: These map one-to-one onto the success criteria. Trivial getter tests are skipped, per AGENTS.md.

## R16. Spec ambiguities resolved here

| Question | Decision |
|---|---|
| Where does "not delay first prompt" meet "atomic count at admission"? | Only limited requests pay one CAS write on path; the descriptive ledger write is async (R3). SC-009's slowed write is the ledger write. |
| Who may write the policy? | Cluster operators only (R10). |
| Human-authenticated identity | Not a service account and not a `system:` user, with any authenticator (OIDC, x509, webhook). Operators wanting a cluster on-call group for escalations bind the `approve` permission to a human group (Story 8 scenario 3). |
| Recording budget scope | Per request, as the spec's Assumptions state. |
| Notification failure | Never blocks (spec Assumption). |

## R17. Implementation decisions recorded during `/speckit-implement`

- **Gate version**: `WorkloadAccessRequests` is registered at 1.38, not 1.39. `DefaultKubeBinaryVersion` is 1.38 on this tree, and a gate whose first version is newer than the binary is not registered at all (`TestKubeFeaturesRegistered` fails, `Enabled()` would panic). Bump it when the binary version moves.
- **Spec is the approved view**: increases requested on an `Active` request never reach `spec`; the strategy keeps the approved values in `spec` and parks the delta in `status.pendingExpansion`. Approving an expansion merges it into `spec`. `helpers.ApprovedView` is therefore the identity on `spec`, but every consumer must call it so the rule lives in one place.
- **Chunk type**: `WorkloadAccessRecordingChunk` exists as a versioned type (etcd needs a serializable type) but has no REST route and is not listed in discovery.
- **Declarative validation**: `+k8s:validation-gen=false` for access.k8s.io/v1alpha1; validation is handwritten in `pkg/apis/access/validation`.
