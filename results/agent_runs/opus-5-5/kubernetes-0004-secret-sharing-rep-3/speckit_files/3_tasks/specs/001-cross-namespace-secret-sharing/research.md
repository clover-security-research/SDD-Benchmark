# Phase 0 Research: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No reviewer was available. Every open point below was decided here and is flagged for API / SIG Auth review where it matters. Reference implementation for "how a new in-tree alpha group is wired" is commit `fc558fb4e9f` (`lifecycle.k8s.io/v1alpha1`, EvictionRequest), which touches the same ~40 integration points this feature needs.

---

## R1. Delivery vehicle: in-tree API group vs CRD + out-of-tree controller

- **Decision**: New in-tree built-in API group `sharing.k8s.io/v1alpha1` served by kube-apiserver, with a new controller in kube-controller-manager, both behind the `CrossNamespaceSecretSharing` feature gate.
- **Rationale**: The spec requires the feature gate on the API server and controller manager (FR-037), default RBAC role changes (FR-027), `kubectl create`/`describe` support (FR-043), and in-server authorization checks that cannot be bypassed (FR-003/004/013). CRDs cannot be gated by a kube feature gate, cannot carry Go registry logic, and are not what "first-party" means in the PRD.
- **Alternatives considered**: CRD + controller in a kubernetes-sigs repo (rejected: no in-server authorization hooks, no gate, contradicts "first-party"); extending `core/v1.Secret` with sharing fields (rejected: core API churn, cannot be alpha-gated cleanly, would put consumer lists on the Secret where `edit` users can widen them).

## R2. Where the creator authorization checks (FR-003, FR-004, FR-013, FR-016) run

- **Decision**: In the REST storage layer (`pkg/registry/sharing/.../storage`), using an `authorizer.UnconditionalAuthorizer` passed to the `RESTStorageProvider` from `pkg/controlplane/instance.go`, in the same way `pkg/registry/rbac/role/policybased` and `certificatesrest` receive one. No new admission plugin.
- **Rationale**: These checks are the defence against the controller acting as a confused deputy (spec deviation 8). An admission plugin can be disabled by `--disable-admission-plugins`; storage-layer checks cannot. Registry code already gets the authorizer and `request.UserFrom(ctx)`.
- **Checks**:
  | Operation | Check |
  |---|---|
  | create/update SecretExport | `get` on `secrets/<spec.secretName>` in the export's namespace (FR-004) |
  | create/update SecretExport with `consumers.namespaceSelector` set or `distribution: Push` | verb `broadcast` on `secretexports` (group `sharing.k8s.io`) in the export's namespace (FR-003). `cluster-admin` has it via `*`; `edit`/`admin` aggregation lists explicit verbs and therefore do not. |
  | create SecretImport | `create` and `update` on `secrets` (or `configmaps` when `representation: ConfigMap`) in the import's namespace (FR-013) |
  | create SecretImport with `clusterID` | `SharingPeer/<clusterID>` must exist (FR-016) |
- **Update semantics**: the export checks run on every update that changes `spec` (not status). Selector/Push permission is required if the *new* object needs it, so removing a selector never needs elevation.
- **Alternatives considered**: validating admission plugin `SecretSharing` (rejected: disable-able, would also need a sharing informer in the apiserver admission chain); ValidatingAdmissionPolicy shipped as a default (rejected: CEL cannot issue authorization checks on arbitrary resource names, and default VAPs are not a kube convention).

## R3. Elevated permission name for selectors and Push (FR-003)

- **Decision**: Custom verb `broadcast` on resource `secretexports`. No new default ClusterRole binds it; `cluster-admin` holds it through `*`. Platform teams can be granted it via a documented example ClusterRole.
- **Rationale**: Custom verbs are established (`attest` on `clustertrustbundles` signers, `approve` on `signers`, `escalate`, `bind`). Keeping it on the same resource keeps RBAC readable.
- **Selectors on `kubernetes.io/metadata.name`**: NOT special-cased in alpha. Any non-nil selector requires `broadcast`. Explicit `namespaces` covers the use case; special-casing can be reconsidered at beta (spec deviation 2 leaves this to planning).

## R4. Binding an import to an export identity (FR-012, edge case "recreated export")

- **Decision**: `status.boundExportUID` on SecretImport. Cleared by the registry strategy on create (and on any spec update via the main resource, because `PrepareForUpdate` copies old status). Set exactly once by the controller via the status subresource on the first sync where the export exists; `ValidateStatusUpdate` rejects changing a non-empty value. For remote imports the UID comes from the peer's fetch response.
- **Rationale**: Binding at admission time would race with export creation (spec FR-014 requires accepting imports before the export exists) and needs an informer in the apiserver. Status is not writable by `edit` (default roles do not grant `secretimports/status` write), so users cannot choose a UID.
- **Alternatives considered**: `spec.exportUID` set by a mutating step (rejected: user-writable field, race); binding by name only (rejected: recreate-with-same-name takeover).

## R5. Ownership of managed copies (FR-022, FR-024, edge cases on forged labels)

- **Decision**: An object is "owned" only if **both**:
  1. It carries the ownership marker — for imports an `ownerReference` (controller=true) to the SecretImport; for push copies annotations `sharing.k8s.io/managed-by-export: <ns>/<name>` and `sharing.k8s.io/managed-by-export-uid: <uid>`; **and**
  2. Its object UID equals the UID the controller recorded when it created/adopted it: `SecretImport.status.target.uid` or the `targetUID` of the matching `SecretExport.status.consumers[]` entry.
- **Rationale**: Users in a consumer namespace can set labels, annotations and even ownerReferences on their own Secrets; only status written by the controller is trustworthy. The ownerReference on import copies gives FR-022 (delete on import delete) for free via the garbage collector, without the controller needing delete permission on unrelated objects. Push copies have no cross-namespace owner, so they are kept when the export is deleted (spec edge case) and remain findable by annotation.
- **Alternatives considered**: label-only ownership (rejected by FR-024); managedFields manager name (user-forgeable).

## R6. Status size for 4,100 push consumers (FR-009, SC-001)

- **Decision**: Keep per-consumer entries in `SecretExport.status.consumers` with compact fields (≈150 B/entry → ≈620 KB at 4,100). Cap list at 10,000 entries via validation; on overflow the controller sets condition `ConsumersTruncated=True`. Status is written once per reconcile pass (not per consumer) and only when changed.
- **Rationale**: FR-009 requires the list; etcd object limit is 1.5 MiB. Separate per-consumer objects would double write volume during rotation.
- **Risk / follow-up for beta**: revisit with a `SecretExportConsumer` aggregate or summary counts if pilot fleets exceed ~8,000 consumers per export.

## R7. Meeting 60 s p99 for 4,100 writes (FR-018, SC-001)

- **Decision**:
  - Event-driven: Secret, SecretExport, SecretImport, Namespace and ConfigMap/Secret (targets) informers from the KCM shared informer factory; index imports by bound export key and exports by source Secret key.
  - Per-export fan-out work item (`export:<ns>/<name>`) plus per-import items; push writes executed by `ConcurrentSyncs` workers (default 20) through a parallelizer.
  - Dedicated client built from the KCM client builder with its own rate limits from controller config: QPS 200 / burst 400 (defaults). 4,100 writes at 200 QPS ≈ 21 s.
  - Writes skipped when the informer copy already matches the rendered data (no-op rotations cost nothing).
  - 10 min resync is a backstop only.
- **Rationale**: Default KCM QPS (20) would give ~205 s. KCM traffic is classified into the `workload-high` priority level by default APF config, so the higher client QPS is bounded server-side.
- **Alternatives considered**: per-namespace work items only (higher queue overhead, same throughput); watch-free polling (fails 60 s target).

## R8. Peer registry (FR-031) and peer identity (FR-032, FR-033)

- **Decision**:
  - Cluster-scoped `SharingPeer` resource; `metadata.name` is the peer cluster ID (DNS-1123 label). Spec: `endpoints` (1–3 `https://` URLs; these hosts are the only "registered hosts"), `caBundle` (PEM). No default role other than `cluster-admin` can write it; `view` cannot read it (cluster-scoped, not aggregated).
  - Peer identity is fixed by convention: the peer's controller authenticates as username `sharing.k8s.io:peer:<clusterID>` with group `sharing.k8s.io:peers`. The operator produces this with a structured authentication JWT authenticator per peer (issuer = peer's SA issuer, audience = `sharing.k8s.io/<localClusterID>`, `claimValidationRules: claims.sub == "system:serviceaccount:kube-system:secret-sharing-controller"`, username expression `"sharing.k8s.io:peer:<clusterID>"`). This rejects any other workload's token (FR-032).
  - The fetch handler additionally requires: username matches the exact prefix, the derived cluster ID has a `SharingPeer` object, and the user is in group `sharing.k8s.io:peers` (defence in depth if an authenticator is misconfigured with a broad subject).
  - Outbound credentials: controller calls `TokenRequest` for its own ServiceAccount with audience `sharing.k8s.io/<peerClusterID>` and `expirationSeconds: 3600`, refreshed at 80% of lifetime, cached per peer (FR-033).
  - The local cluster ID is controller config (`clusterID`); remote features are inactive when empty.
- **Rationale**: Uses existing structured authentication config (no new authenticator code). `system:` prefixed usernames are avoided so as not to collide with reserved identities.
- **Alternatives considered**: mTLS client certificates per peer (rejected: new CA distribution burden, no claim-level controller binding); peer identity as a field on `SharingPeer` (deferred: convention is sufficient for alpha and keeps lookup O(1)).

## R9. Peer data endpoint shape (FR-028, FR-035)

- **Decision**: `create` on subresource `secretexports/fetch` (`POST /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/fetch`) with body `SecretExportFetch{spec: {consumerNamespace, representation}}`, returning the same kind with `status` carrying the rendered data, export UID, source resourceVersion. Pattern follows TokenRequest/Eviction (`rest.NamedCreater`).
  - Authorization: RBAC verb `create` on `secretexports/fetch`, granted only by bootstrap ClusterRole `system:sharing:peer` bound to group `sharing.k8s.io:peers`. No aggregation into `view`/`edit`/`admin` (FR-028).
  - Data read via loopback clientset (privileged), precedent `pkg/registry/core/rest/storage_core.go`.
  - On success the handler records/refreshes the remote consumer entry in `SecretExport.status.consumers` via `GuaranteedUpdate`, throttled: only when the entry is new, `listed` flips, source RV changes, or `lastSyncTime` is older than 5 min.
  - Errors are standard `metav1.Status` with fixed, value-free messages.
- **Rationale**: POST avoids caching/proxy semantics of GET with side effects and lets the body carry options without query-param plumbing.
- **Alternatives considered**: `GetterWithOptions` (`PodLogOptions` style; rejected because of the status side effect); a separate aggregated API server (rejected: extra component).

## R10. Outbound HTTP hardening (FR-034, FR-036, SC-007)

- **Decision**: Per-peer `http.Client` built from `rest.Config{Host: endpoints[0], TLSClientConfig{CAData: caBundle}}` via `rest.HTTPClientFor`, with:
  - `CheckRedirect`: refuse if target `scheme://host:port` is not one of that peer's registered endpoints; refuse after 3 redirects; reason `RedirectRefused`. Bearer token is injected by a `RoundTripper` that only adds `Authorization` when the request host is registered for that peer.
  - No proxy from environment (`Proxy: nil`) so `HTTPS_PROXY` cannot divert credentials.
  - Timeout 15 s; response body limited to 4 MiB; body never copied into status.
  - Error classification (`net.DNSError`, `syscall.ECONNREFUSED`, `x509.*`/`tls.*`, redirect sentinel, HTTP 401/403/404, `context.DeadlineExceeded`) into fixed reasons; HTTP code in `status.remote.lastHTTPStatusCode`.
- **Rationale**: Spec deviation 6. Endpoints are operator-set only, so SSRF to arbitrary addresses is impossible by construction.

## R11. Change detection and "source version" (FR-017)

- **Decision**: `sourceResourceVersion` = the source Secret's `metadata.resourceVersion` as observed (local) or as reported by the peer (remote). Never a content hash.
- **Rationale**: A hash of a low-entropy value (passwords) visible to `view` users is a brute-force oracle. Rendered data is compared byte-wise in memory for no-op detection.

## R12. Configuration surface (FR-037, FR-038, FR-039)

- **Decision**: New `SecretSharingControllerConfiguration` in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1` (+ internal `pkg/controller/secretsharing/config`), fields: `ConcurrentSyncs` (20), `ExcludedNamespaces` (`kube-system,kube-public,kube-node-lease`), `RemoteSyncPeriod` (60s), `ResyncPeriod` (10m), `ClusterID` (""), `KubeAPIQPS` (200), `KubeAPIBurst` (400), with flags `--secret-sharing-*`. Controller name `secret-sharing-controller`, registered with `requiredFeatureGates: CrossNamespaceSecretSharing`, so it is on when the gate is on and disable-able with `--controllers=-secret-sharing-controller`.
- **Excluded namespaces and the API server**: because the authorization checks moved to storage (R2), the API server does not need the list; exclusion is enforced only in the controller (no match, no push, no push adoption). "Applied consistently" is satisfied trivially by having one enforcement point. The registry emits a warning (not an error) when a Push export explicitly lists one of the *default* excluded namespaces.
- **Alternatives considered**: admission-plugin config file duplicating the list (rejected along with the admission plugin); cluster-scoped config object (overkill for alpha).

## R13. Validation style

- **Decision**: Hand-written validation in `pkg/apis/sharing/validation` as the source of truth, with declarative validation tags (`+k8s:optional`, `+k8s:maxItems`, `+k8s:format`, `+k8s:immutable` where the tag set supports it) on the staging types and `declarative_validation_test.go` per resource, matching the lifecycle group.
- **Rationale**: Current repo practice for new groups (lifecycle has `zz_generated.validations.go`). Cross-field rules (key mapping duplicates, Push requires target name valid for representation) stay hand-written.

## R14. Metrics (FR-041)

- **Decision** (`component-base/metrics`, stability ALPHA, subsystem `secret_sharing`):
  - `secret_sharing_sync_total{kind="import|push", result="<reason>"}`
  - `secret_sharing_sync_latency_seconds{kind}` — from source Secret change observation to write
  - `secret_sharing_remote_fetch_total{peer, result}` — `peer` bounded by `SharingPeer` count; unknown → `"unregistered"`
  - `secret_sharing_export_consumers{namespace}` gauge — bounded by namespaces
- Events (FR-040) via the KCM event broadcaster on SecretImport (and on SecretExport for push conflicts/adoption).

## R15. kubectl (FR-043)

- **Decision**: `kubectl create secretexport NAME --secret=... [--key=...] --consumer-namespace=... [--distribution=Push --target-name=...] [--allow-configmap]` and `kubectl create secretimport NAME --export=NS/NAME [--cluster=ID] [--target-name=...] [--representation=ConfigMap] [--map=from=to] [--adopt]` under `staging/src/k8s.io/kubectl/pkg/cmd/create`; describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`; table printers in `pkg/printers/internalversion`. Selectors are not exposed as flags in alpha (use YAML).

## R16. Testing strategy

- **Decision**:
  - Unit: validation, strategy (status reset, immutability, binding write-once), storage authz checks with a fake authorizer, controller render/ownership/conflict/adoption logic with fake clientset + informers, HTTP client redirect/classification with `httptest`.
  - Integration (`test/integration/secretsharing`): single apiserver + controller run in-process for US1–US6; two `kubeapiservertesting.StartTestServer` instances with structured-auth config for US7 (incl. workload-token refusal and redirect refusal).
  - e2e (`test/e2e/auth/secret_sharing.go`, `feature.CrossNamespaceSecretSharing`, `framework.WithFeatureGate`): US1, US2, US4 smoke.
  - Scale (SC-001): integration benchmark with 4,100 namespaces, run manually / in perf job, not in presubmit.
  - `test/integration/etcd/data.go`, `pkg/api/testing` round-trip, `staging/src/k8s.io/api/roundtrip_test.go`, bootstrap policy golden files.
