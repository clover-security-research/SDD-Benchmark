# Research: Just-in-Time Workload Access

Phase 0 output for [plan.md](./plan.md). Paths are repository-relative. "Observed" marks facts read from this checkout.

## R1. API placement

- **Decision**: New in-tree group `access.k8s.io/v1alpha1`, behind feature gate `WorkloadAccessRequest` (Alpha, off, version `1.39`). Follow the `lifecycle.k8s.io` / `EvictionRequestAPI` layout end to end.
- **Rationale**: Observed: `lifecycle.k8s.io` is the most recent group added this way (types, internal types, registry, controller, KCM options, RBAC, discovery). The exec path must be enforced inside kube-apiserver, so a CRD plus webhooks cannot meet FR-022, FR-023 or FR-031.
- **Alternatives**: CRD and external controller (cannot record streams or grant without RBAC writes); adding kinds to `authorization.k8s.io` (that group holds only non-persisted reviews).
- **Note**: Observed: `DefaultKubeBinaryVersion` is `1.38`. A gate whose first spec is `1.39` resolves to PreAlpha/off until master moves to 1.39. This feature does not bump the version. Tests that enable the gate need that bump to have landed first.

## R2. Where sessions are enforced

- **Decision**: A `SessionGate` called from `ExecREST`, `AttachREST` and `PortForwardREST.Connect` in `pkg/registry/core/pod/rest/subresources.go`. It is nil when the gate is off.
- **Rationale**: Every exec, attach and port-forward, by GET or POST, SPDY or WebSocket, goes through these three methods, after authentication, authorization and CONNECT admission. The gate makes the only binding decision. Being allowed by RBAC is not enough to pass it.
- **Alternatives**: A Deny authorizer only (cannot count or record, and a SubjectAccessReview would have side effects); CONNECT admission plugin only (runs before the stream exists, can be disabled by flag).

## R3. Granting access without RBAC writes

- **Decision**: Two in-tree authorizers added in `pkg/kubeapiserver/authorizer/reload.go` when the gate is on:
  1. `workload-access-fence`, **first** in the chain. For a grant-token identity it denies everything except `get`/`create` on `pods/{exec,attach,portforward}` in the token's permitted namespaces. No opinion for anyone else.
  2. `workload-access-grant`, **last** in the chain. Allows those three subresources when an active request covers the user and pod. Otherwise no opinion, with a reason telling the user how to request access.
- **Rationale**: Last place keeps an earlier webhook Deny effective. First place stops any RBAC binding to `system:authenticated` from widening a token. The chain is rebuilt on config reload, so both must be added in `newForConfig`, not once at startup.
- **Alternatives**: Generated RoleBindings (cannot express pod sets, expiry or limits, and leave residue).
- **Retryable errors**: Observed: `WithAuthorization` turns any authorizer error into a plain 500. Both authorization filters will render an `APIStatus` found in the (possibly aggregated) error, so unavailable state gives 503 with `Retry-After`. Aggregates have no `As`, so the lookup walks `Errors()`.

## R4. Fresh state (FR-020)

- **Decision**: No session decision uses an informer. The gate reads the Namespace, request and pod live through the loopback client. Lookup by user is a consistent LIST (no `resourceVersion`) in the namespace with field selectors `status.phase=Active,status.requester.username=<user>`. `now >= expiresAt` is evaluated in the gate, whatever the stored phase says.
- **Rationale**: A default LIST/GET is linearizable. The final compare-and-swap (R6) re-evaluates everything, so a revocation between lookup and count is caught.
- **Failure**: Any read error gives 503 and no session. A stale JIT label would silently restore standing access, so the Namespace read is live too. Exec already performs a live pod GET, so this adds no new class of dependency.

## R5. JIT mode and who is exempt

- **Decision**: Namespace label `access.k8s.io/jit-mode=enabled`, plus a server-owned annotation `access.k8s.io/jit-epoch` (new UUID at each opt-in). A default-on admission plugin, `WorkloadAccess`, active only with the gate, refuses changes to either unless the caller may `update namespaces` **cluster-wide**. Requests record the epoch and are valid only while it matches.
- **Rationale**: Follows the Pod Security label convention. Observed: a Role in a namespace can grant `update` on that Namespace object, and `namespaceStatusStrategy.PrepareForUpdate` copies only `spec`, so labels can also be changed through `/status`. The plugin therefore covers the main resource and every update subresource. The epoch stops old requests reviving when a namespace is opted out and back in.
- **Cluster-wide check**: Call the authorizer with the same attributes and `Namespace: ""`. RBAC then considers only ClusterRoleBindings. One helper, `RequireClusterWide`, is used for exemption, delegation, server-owned writes and node recordings.
- **Exempt sessions**: Identities passing that check for `create pods/<subresource>` may connect without a request and get the audit annotation `outside-request=true`. A matching request is preferred if there is one. The node debugging namespace has no exemption (R11).
- **Guard**: kube-apiserver refuses to start with the gate on and the plugin disabled.

## R6. Exact session limit (FR-023)

- **Decision**: `status.countedSessions` on the request is a **set of session names**, changed by compare-and-swap. Order: evaluate, create the Session (`Pending`), CAS its name into the set while re-checking phase, expiry, scope and limit, dial kubelet, mark `Active`.
- **Rationale**: etcd serialises the CAS across API servers. A set is idempotent when a write times out ambiguously; a counter is not. A crash between steps leaves either an uncounted `Pending` session that never connected, or a counted one that never ran. Both fail closed.
- **Un-counting**: Allowed only if the kubelet dial failed or it answered without `101`. Once the upgrade request is written and no answer is seen, the session stays counted.
- **Alternatives**: Counter (double decrement risk); Lease lock per request (slower, needs recovery); count from Session objects (not atomic).
- **Contention**: CAS conflicts retry with jitter, at most 10 times, then 503. As soon as the limit is seen, the answer is a final 403.

## R7. Decoding every stream protocol

- **Decision**: For sessions under a request, kube-apiserver terminates the client stream, passes decoded data through a recorder, and opens its own stream to kubelet. The existing pass-through handlers remain for all other sessions.

| Client protocol | Server side |
|---|---|
| SPDY exec/attach, WebSocket v1-v4 | `k8s.io/cri-streaming/pkg/streaming/remotecommand` `ServeExec`/`ServeAttach` with a recording executor |
| WebSocket v5 exec/attach | New exported entry point beside `StreamTranslatorHandler` in `apiserver/pkg/util/proxy`, reusing `webSocketServerStreams` |
| SPDY and legacy WebSocket port-forward | `cri-streaming` `ServePortForward` with a counting forwarder |
| WebSocket-tunnelled port-forward | New tunnelling adapter in `apiserver/pkg/util/proxy`, in front of the same SPDY server |

- **Rationale**: Observed: `ExtendWebSocketsToKubelet` is GA and locked on, so v5 traffic normally passes through undecoded; a recorder in the v5 translator alone would miss it. `cri-streaming` serves protocols up to v4 only. `tunnelingResponseWriter` rejects `WriteHeader(101)`, so the existing tunnelling handler cannot front a local SPDY server.
- **Alternatives**: Parsing raw SPDY/WebSocket bytes in transit (fragile, two parsers); recording in kubelet (out of scope, and nodes are less trusted).
- **Pod pinning**: Use the kubelet routes that include the pod UID (`/exec/{ns}/{pod}/{uid}/{container}` and equivalents), so a pod replaced after the check is not entered.

## R8. Verified workload ownership (FR-004)

- **Decision**: Walk controller references by UID: Pod to StatefulSet/DaemonSet/Job, or Pod to ReplicaSet to Deployment. Every hop is read live, must match UID and must match the owner's selector. In JIT namespaces the `WorkloadAccess` plugin also refuses creating or changing a controller reference to those kinds on Pods and ReplicaSets, unless the caller is the matching kube-controller-manager controller.
- **Rationale**: UIDs are readable by anyone with `view`, so a UID match alone can be forged at pod creation. Observed: `OwnerReferencesPermissionEnforcement` is off by default and checks only `blockOwnerDeletion`.
- **Details**: Both per-controller service accounts and `system:kube-controller-manager` are accepted. Removing or keeping a reference is allowed. A pod adopted by the real controller counts as owned.
- **Limit**: Pods forged *before* opt-in are not detected. The migration guide includes a check to run before onboarding.

## R9. Recording storage

- **Decision**: Immutable gzip chunks in a **cluster-scoped** resource, `workloadaccessrecordingchunks`, named `<session-uid>-<6-digit sequence>`, up to 256 KiB each. Flush when a chunk is full or 5 seconds after the first unsaved byte. Users replay through `GET workloadaccesssessions/<name>/recording`.
- **Rationale**: Cluster scope means no namespace RoleBinding, not even one to `cluster-admin`, can reach chunks. Deterministic names make retries idempotent and replay a series of GETs instead of a full LIST. API storage gives encryption at rest through the normal `EncryptionConfiguration`.
- **Buffering**: At most 4 MiB per session and 256 MiB per API server. From 50% full, the stream is slowed. The session closes if the buffer fills or the oldest unsaved byte is 30 seconds old. Input is recorded before it is forwarded, and output before it is shown.
- **Limits**: Per session is exact. Namespace and cluster usage are summed from session status, so they can overshoot by about 1 MiB per open session plus watch delay. Each chunk counts as at least 1 KiB to cover object overhead.
- **Side effects handled**: disable the watch cache for chunks (`DefaultWatchCacheSizes`); add them to the garbage collector's ignored resources, or it would list up to 2 GiB; exclude them from admission webhooks and policies so content is not sent to third parties. Observed: the shared exclusion list applies to webhooks only while `ExcludeAdmissionWebhookVirtualResources` is on, so `WorkloadAccessRequest` declares it as a gate dependency.
- **Alternatives**: ConfigMaps/Secrets (`edit` can change them); rewriting a tail chunk (mutable evidence, high etcd churn); object storage (out of scope for Alpha).

## R10. Grant tokens

- **Decision**: Opaque token `k8s-wat-v1.<base64url(namespace/name/uid)>.<256-bit random>`. Only its SHA-256 hash is stored, in request status. It authenticates as `system:workload-access:<request-uid>` with the request reference in `Extra`, **not** as the engineer. The engineer is taken from the request for session records and audit annotations.
- **Rationale**: No component can accidentally apply the engineer's permissions. Deleting or ending the request is immediate revocation. A plain hash is safe for a 256-bit random secret.
- **Routing**: A dedicated authenticator claims the prefix exclusively and never falls through, so tokens are not sent to webhook or OIDC authenticators. Results are not cached. Lookups use the informer and fall back to a live GET limited to 10 per second, which bounds load from invalid tokens.
- **Alternatives**: JWT signed with the service account key (accepted by outside systems trusting the cluster issuer, and needs live state anyway); TokenRequest (service accounts only).
- **Audit bodies**: Observed: a policy at `RequestResponse` would log the token response. `AuditPolicyRuleEvaluator` is wrapped to cap `workloadaccessrequests/token` and recording chunks at `Metadata`.

## R11. Node debugging environment

- **Decision**: The controller creates one pod per approved node in the system namespace `kube-workload-access`, which it creates with `pod-security.kubernetes.io/enforce: privileged`. The pod matches kubectl's node `sysadmin` profile (host namespaces, `/host`, privileged), pinned by `nodeName`, with no service account token and `activeDeadlineSeconds` capped at 8 hours as a backstop.
- **Entry**: Sessions there always need a matching request, even for cluster operators. The gate checks the pod UID against `status.nodeEnvironments`, not labels. Filing requests in this namespace is refused.
- **Image**: `--workload-access-node-debug-image` on kube-controller-manager has no default. If unset, the request gets a clear `NodeEnvironmentFailed` history entry. An in-tree default would make a registry and shell choice for every operator.
- **kubectl**: Observed: `kubectl exec` first GETs the pod, which the requester may not do here. FR-019 forbids granting that read, so `kubectl exec` will continue with server-side validation when that GET is Forbidden and a pod was named. Older kubectl versions cannot enter node environments. `kubectl attach` still needs the read.
- **Alternatives**: Pod in the team namespace (breaks FR-037); reusing `kube-system` (operators often bind roles there).

## R12. Human identity and self-approval

- **Decision**: Requesters and approvers must not have a `system:`-prefixed username or belong to `system:serviceaccounts` or `system:nodes`. Approval is refused if approver and requester share a username or non-empty UID. With impersonation, the **original** identity must pass the same tests, both for filing and approval.
- **Rationale**: `system:` is reserved for Kubernetes components. Observed: `edit` can impersonate service accounts, and the impersonation filters replace the user in context, leaving the original only in the audit event. Both filters will also store the original in request context.
- **Consequence**: `system:admin`, used by some local clusters, cannot approve. Operators need a named identity.

## R13. Ending open sessions within 30 seconds

- **Decision**: Each API server keeps a map of its own open sessions. Every 5 seconds it GETs each request that has local sessions, and its Namespace. It closes sessions if the request ended, was deleted or its JIT epoch changed, or if no check has succeeded for 20 seconds. A local timer handles expiry. Narrowed scope does not close sessions.
- **Rationale**: Works without the controller and without a healthy watch. Load is one small GET per active request, not per session.
- **Crash**: Session status gets a heartbeat every 60 seconds. The controller marks sessions silent for 3 minutes as `Interrupted` with an incomplete recording.
- **Limit**: Closing the stream does not kill a process left running in the container. This is existing exec behaviour and is documented.

## R14. History, events, notifications

- **Decision**: `status.history` is the authoritative, server-written log. The controller publishes each entry as an Event and to the notification hook, tracking progress in `status.publishedSequence`.
- **Rationale**: Observed: `edit` can write Events and they expire, so they are not evidence. The cursor gives at-least-once delivery across restarts; a sequence number lets receivers discard duplicates.
- **Hook**: kubeconfig-format file, as for other webhooks. HTTPS and a client credential are required at startup. A separate queue retries for up to 1 hour, then counts a failure and moves on.

## R15. Amendments and approvals

- **Decision**: `spec` is what the requester wants; `status.approved` is what is in force. On each spec update the strategy compares them in the same write. A subset takes effect at once; anything else becomes a pending amendment. Approvals name the request UID and `metadata.generation`.
- **Rationale**: Atomic with no controller in the path, and `generation` changes exactly when reviewed content changes. A denied amendment stays recorded against its generation and cannot later be approved.
- **Alternatives**: A separate Amendment kind (cross-object consistency); `resourceVersion` as the version (changes with every session).

## R16. Migration guide location

- **Decision**: Draft in `docs/workload-access-migration.md` here, then publish through the `kubernetes/website` pull request that every feature needs.
- **Rationale**: Keeps the guide reviewable with the code.
