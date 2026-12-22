# Research: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All Technical Context unknowns are resolved below. Nobody was available for clarification; each item records the decision taken, why, and what was rejected. Precedents are cited by repository path.

---

## R1. Where the API lives: built-in API group vs. CRD

- **Decision**: New built-in API group `sharing.k8s.io`, version `v1alpha1`, implemented in-tree following the layout of the most recent new group, `lifecycle.k8s.io` (commit `fc558fb4e9f`, "introduce EvictionRequest and Eviction API"): `staging/src/k8s.io/api/sharing/v1alpha1`, `pkg/apis/sharing{,/v1alpha1,/install,/validation}`, `pkg/registry/sharing/...`, wired through `pkg/controlplane/instance.go`, `pkg/controlplane/import_known_versions.go`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `cmd/kube-apiserver/app/aggregator.go`, `hack/lib/init.sh`, `pkg/api/testing/install.go`, client-go scheme registration, and `test/integration/etcd/data.go`.
- **Rationale**: The spec requires a feature gate on the API server and controller manager (FR-031), RBAC changes to built-in `edit`/`view` roles (FR-030), `kubectl describe` support (FR-034), and authorization checks that cannot be disabled by an operator removing a webhook (FR-003, FR-004). All of that is native to in-tree groups.
- **Alternatives considered**: CRD + out-of-tree controller (rejected: cannot gate on a kube feature gate, cannot change bootstrap roles, authorization checks would live in a bypassable webhook, and the KEP targets in-tree alpha). Adding fields to `core/v1.Secret` (rejected: core API changes are far costlier and the data model is a separate declaration).

## R2. Resource set

- **Decision**: Three resources in `sharing.k8s.io/v1alpha1`:
  - `SecretExport` (namespaced) with `status` subresource and a create-only `fetch` subresource for peer clusters.
  - `SecretImport` (namespaced) with `status` subresource.
  - `PeerCluster` (cluster-scoped) — operator-managed peer registration (FR-024).
- **Rationale**: Matches spec Key Entities one-to-one. `fetch` follows the `serviceaccounts/token` (TokenRequest) pattern: a create-verb subresource whose request object carries `spec` and whose response carries `status`, so RBAC can grant it separately from `secretexports` itself.
- **Alternatives considered**: A separate aggregated "sharing API server" for peer fetches (rejected: extra deployment, no gain); a non-resource URL (rejected: cannot be scoped by RBAC to a namespace/name and does not get audit/priority-and-fairness treatment the same way).

## R3. Where the security checks run (FR-003, FR-004, FR-009, FR-024)

- **Decision**: Enforce in the registry layer, not in an admission plugin. `pkg/registry/sharing/secretexport` and `.../secretimport` storage are constructed by `pkg/registry/sharing/rest/storage_sharing.go` with an `authorizer.Authorizer` and getters (Secrets, SecretExports, PeerClusters, Namespaces) backed by the API server's own storage, mirroring how `pkg/registry/rbac/*/policybased` receives the authorizer and how `pkg/registry/core/serviceaccount/storage/token.go` receives pod/secret getters.
  - Create/update of `SecretExport`: `SubjectAccessReview`-equivalent `authorizer.Authorize` call for `get` on `secrets/<spec.secretName>` in the export namespace as the requesting user; when the resulting object has `distribution: Push` (set *or* kept), an additional check for verb `push` on `secretexports` in `sharing.k8s.io`. Rejections are `Forbidden` with the exact missing permission in the message.
  - Create/update of `SecretExport`: reject if the source Secret exists and is of type `kubernetes.io/service-account-token` (FR-009). If the Secret does not exist yet, admit (GitOps ordering); the controller refuses to share that type regardless (defence in depth, `SourceTypeNotShareable` condition on imports).
  - Create of a remote `SecretImport`: reject if `spec.export.cluster` does not name an existing `PeerCluster` (FR-024).
  - Create of a local `SecretImport`: resolve the export; when missing or the namespace is not a current consumer, return the object with a warning via `WarningsOnCreate` (FR-012).
- **Rationale**: Admission plugins can be removed with `--disable-admission-plugins`; RBAC escalation prevention lives in storage for the same reason. Strategy `WarningsOnCreate` is the standard path for non-fatal warnings.
- **Alternatives considered**: A `SecretSharing` admission plugin like `plugin/pkg/admission/certificates/ctbattest` (rejected: bypassable, and FR-003/FR-004 are security boundaries); ValidatingAdmissionPolicy shipped as a default object (rejected: cannot perform an authorization check against a different resource).

## R4. Push permission shape (FR-004)

- **Decision**: Custom RBAC verb `push` on resource `secretexports` in group `sharing.k8s.io`. Not aggregated to `edit` or `admin`; granted by `cluster-admin` (wildcard) only. Ship a bootstrap ClusterRole `system:sharing:pusher` that grants it, for operators to bind to platform teams.
- **Rationale**: Custom verbs are the established pattern for "may do X with this resource" (`attest` on `clustertrustbundles`, `approve`/`sign` on `signers`, `escalate`/`bind` on roles).
- **Alternatives considered**: A separate `SecretPushExport` kind (rejected: duplicates almost the full schema); a namespace annotation allow-list (rejected: anyone with namespace edit might set it).

## R5. Binding identity and immutability (FR-012, edge case "export recreated")

- **Decision**: `SecretImport.status.boundExport` (`{uid, namespace, name, cluster}`) set by the controller the first time it syncs while the namespace is a consumer. Status strategy validation makes `boundExport` immutable once set. A consumer re-binds by deleting and recreating the import (documented). No user-writable "reset" field in alpha.
- **Rationale**: Binding cannot be set at create time by the strategy (status is cleared in `PrepareForCreate`) and the import may be legitimately created before the export exists (GitOps). Only the controller holds `secretimports/status` write, so users cannot forge a binding.
- **Alternatives considered**: `spec.exportUID` set by the user (rejected: users would have to look up UIDs, and it would allow pre-binding to arbitrary UIDs); an annotation-based reset (deferred to beta; recreate is sufficient and the spec allows "recreated").

## R6. Ownership record for materialized copies (FR-020, FR-021, FR-022)

- **Decision**:
  - Every materialized Secret/ConfigMap carries annotation `sharing.k8s.io/owner` whose value identifies the owning object kind, namespace, name and **UID** (e.g. `SecretImport/checkout/payments-signing-key/7c1e…`), plus label `sharing.k8s.io/managed: "true"` for listing/metrics only. Ownership decisions compare the annotation, never the label alone.
  - Copies owned by a `SecretImport` additionally carry a controller `ownerReference` to the import (same namespace). Import deletion is handled by the garbage collector, which deletes the copy only while that ownerReference is still present (FR-020) — no finalizer needed.
  - Pushed copies (cross-namespace) cannot use ownerReferences; they carry only the annotation. Deleting a push export leaves pushed copies in place (no outage; consistent with FR-019 behaviour for imports). They keep the stale owner annotation; because it names a UID that no longer exists, a recreated export with the same name cannot take them over without an adoption marker, and they are otherwise ordinary objects.
  - Adoption: imports set `spec.adoptExisting: true`; push adoption requires annotation `sharing.k8s.io/adopt-from: "<namespace>/<export-name>"` on the existing object. Adoption is a single `Update` with the existing `resourceVersion` (never delete/recreate) and emits an `Adopted` event.
- **Rationale**: UID-bound ownership satisfies "tied to the specific import or export identity". ownerReferences reuse the GC instead of reinventing deletion.
- **Alternatives considered**: Finalizer on `SecretImport` (rejected: GC already provides the exact semantics and finalizers block namespace deletion if the controller is down); label-only ownership (forbidden by FR-021).
- **Note (FR-035)**: With the gate off, the `SecretImport` kind is unknown to the GC's REST mapper. The GC treats owners it cannot resolve as unresolvable and does not delete dependents; an integration test in `test/integration/secretsharing` must cover "disable gate → copies remain".

## R7. Controller placement and watch strategy (FR-016, SC-001)

- **Decision**: One controller, `secret-sharing-controller`, in `kube-controller-manager` (`pkg/controller/secretsharing`, registered via `cmd/kube-controller-manager/app/secretsharing.go` and `names.SecretSharingController`, `requiredFeatureGates: CrossNamespaceSecretSharing`). It uses the shared informer factory (Secrets, ConfigMaps, Namespaces already exist in KCM) plus informers for the three new types. Two workqueues:
  - `imports` keyed by `namespace/name` of `SecretImport`.
  - `exports` keyed by `namespace/name` of `SecretExport` — drives push fan-out and export status.
  - Indexers: exports by source `namespace/secretName`; imports by export reference `namespace/name`; materialized copies by owner annotation.
  - Event mapping: source Secret change → exports indexed by it → (push) export key + bound imports; export change → its imports + itself; namespace label change/create → push exports whose consumers might match; materialized copy changed/deleted → its owner (restores edits); `PeerCluster` change → remote imports referencing it.
  - Resync 10 minutes (spec Environment). Remote imports are re-enqueued with `AddAfter(remoteSyncPeriod)`.
- **Rationale**: Event-driven fan-out meets 60 s p99 for in-cluster consumers. Secret/ConfigMap informers are already shared in KCM (tokens controller, root-ca-cert-publisher), so marginal memory is small.
- **No-spurious-write rule** (US2-AS2): render the desired object and compare `data`/`binaryData`/`type`/labels/annotations with the live object; skip the write when equal.
- **Alternatives considered**: Separate pull and push controllers (rejected: shared indexers and rendering; one disable switch satisfies FR-031); a dedicated per-namespace watch (rejected: thousands of watches).

## R8. Export status size at fleet scale

- **Decision**: `status.consumers` is a `listType=map` keyed by `namespace` (plus `cluster` for remote) with `lastSyncTime`, `listed`, and optional `conflict`. At 4,100 consumers × ~120 bytes ≈ 0.5 MB — under the 1.5 MiB etcd limit. The controller caps the list at 5,000 entries and sets `status.consumersTruncated: true` beyond that, with a condition explaining why.
- **Rationale**: FR-008 requires per-namespace status; the cap keeps the object writable even in outsized clusters.
- **Alternatives considered**: A separate `SecretExportConsumer` object per consumer (rejected for alpha: doubles object count; revisit for beta if pilots exceed the cap).
- **Write rate**: export status is updated through the `exports` queue with a 5 s minimum interval per export (rate-limited enqueue), so a rotation reaching 4,000 imports produces a bounded number of export status writes.

## R9. Excluded namespaces & remote sync period configuration (FR-032)

- **Decision**:
  - kube-controller-manager: new component-config section `SecretSharingController` (`ConcurrentSecretSharingSyncs` default 10, `ExcludedNamespaces` default `[kube-system, kube-public, kube-node-lease]`, `RemoteSyncPeriod` default 60s) in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, `pkg/controller/secretsharing/config{,/v1alpha1}`, exposed as flags `--concurrent-secret-sharing-syncs`, `--secret-sharing-excluded-namespaces`, `--secret-sharing-remote-sync-period` via `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` (pattern: `evictionrequestcontroller.go`).
  - kube-apiserver: flag `--secret-sharing-excluded-namespaces` (same default, same parsing helper) in `pkg/controlplane/apiserver/options`, passed to the sharing REST storage provider. It is used only to make the create-time consumer warning (FR-012) match controller semantics (selectors never match excluded namespaces).
  - Both components share one parsing/defaulting helper in `pkg/apis/sharing` (`DefaultExcludedNamespaces`) so the default cannot drift.
- **Rationale**: Component config is how every KCM controller is configured; the API server has no component config, so a flag is the standard path.
- **Alternatives considered**: Store excluded set in a cluster object (rejected: chicken-and-egg with RBAC, and the spec says operator-configured).

## R10. Peer cluster authentication (FR-024 – FR-029)

- **Decision**:
  - **Consumer side (fetcher)**: the controller mints a token with `TokenRequest` for service account `kube-system/secret-sharing-controller` (regardless of `--use-service-account-credentials`), audience `sharing.k8s.io/peer/<PeerCluster.metadata.name>`, `expirationSeconds: 600`, cached until 80% of lifetime. RBAC: `create` on `serviceaccounts/token` restricted by `resourceNames: [secret-sharing-controller]` in `kube-system` (namespaced Role in `namespace_policy.go`).
  - HTTP client per `PeerCluster`: `rest.Config{Host: spec.server, TLSClientConfig.CAData: spec.caBundle}`, `rest.HTTPClientFor`, then `CheckRedirect` returns an error for any redirect (same-host redirects are not needed by the apiserver and refusing all is simpler and safer than host comparison); the error message names the target host. Typed client built with `NewForConfigAndClient`, calling the generated `SecretExports(ns).Fetch(...)` method. Bearer token supplied via `rest.Config.BearerTokenFile`-free `WrapTransport` that injects the cached token, so the token is never written to disk or logs.
  - **Serving side**: operator configures a JWT authenticator in `AuthenticationConfiguration` (structured authentication, already GA) per peer: `issuer.url` = peer's service account issuer, `audiences: ["sharing.k8s.io/peer/<this-cluster-id-as-known-to-peer>"]`, `claimValidationRules: [{expression: 'claims.sub == "system:serviceaccount:kube-system:secret-sharing-controller"'}]`, `claimMappings.username.expression: '"sharing.k8s.io:peer:<peer-cluster-id>"'`, `groups.expression: '["sharing.k8s.io:peers"]'`. This pins the identity to the peer's sharing controller (FR-026) and fixes the cluster ID in the username.
  - The `fetch` REST handler derives the calling cluster ID only from a username with prefix `sharing.k8s.io:peer:`; any other caller gets `403` with structured reason `NotAPeer`. It returns rendered keys only if the export's `remoteConsumers` lists that cluster ID and the asserted `consumerNamespace`.
  - Bootstrap ClusterRole `system:sharing:peer` grants `create` on `secretexports/fetch`; **no** bootstrap binding — operators bind it to group `sharing.k8s.io:peers` (documented in quickstart). Not aggregated into any user-facing role (FR-026).
- **Rationale**: Uses existing, GA primitives (TokenRequest, structured JWT authenticators with CEL) instead of a bespoke trust mechanism; audience-per-peer prevents replay to another peer (FR-025).
- **Alternatives considered**: mTLS client certificates per cluster (rejected: long-lived, rotation burden); a shared static token (rejected: not short-lived, replayable); allowing user-supplied server URLs on imports (forbidden by spec).

## R11. Remote error surfacing (FR-028)

- **Decision**: On failure, the condition message is `"<peer> <HTTP status|dial error|TLS error>: <metav1.Status.reason>: <metav1.Status.message>"`, truncated to 512 bytes. Only decoded `metav1.Status` is used; if the body is not a `Status`, the message says "non-Status response body omitted". Mapping to condition reasons: `404 NotFound` on the export → `ExportMissing`; `403` with `details.causes[].type == NotAConsumer` → `NotAConsumer`; `401` → `RemoteUnauthorized`; redirect / dial / TLS / 5xx → `RemoteUnavailable`.
- **Rationale**: client-go already decodes `Status`; restricting to it keeps arbitrary bodies out of status.

## R12. Validation style

- **Decision**: Hand-written validation in `pkg/apis/sharing/validation` plus declarative validation tags (`+k8s:` markers) on `staging/src/k8s.io/api/sharing/v1alpha1/types.go` where the existing validation-gen supports them (required, enum, maxItems, format), with tests under `test/declarative_validation/sharing/...` like `lifecycle`.
- Key validations: `secretName`, `targetName` are DNS-1123 subdomains; key names valid Secret keys (`IsConfigMapKey`); `keyMapping` targets unique, valid, not colliding with unmapped keys (rejected with names of conflicting keys); `consumers` must set at least one of `namespaces`/`namespaceSelector`/`remoteConsumers`; `push` requires `pushTarget`; `push` with `ConfigMap` representation requires `allowConfigMapRepresentation: true`; `spec.export` immutable on imports; `PeerCluster.spec.server` must be `https://`, `caBundle` must parse as PEM.

## R13. Rendering (FR-011, edge cases)

- **Decision**: Pure functions in `pkg/controller/secretsharing/render.go`: select keys (export subset ∩ source), apply import key mapping, produce `corev1.Secret` (type `Opaque` unless all of the source type's required keys are present, in which case keep the source type, e.g. `kubernetes.io/tls`) or `corev1.ConfigMap` (`data` for valid UTF-8 via `utf8.Valid`, else `binaryData`). Reject render when the encoded size exceeds `core` validation's `MaxSecretSize` (1 MiB) → reason `ObjectTooLarge`. Missing selected keys → `Synced=True`, reason `KeysMissing`, message listing key names.
- **Rationale**: Keeping type when valid lets TLS consumers continue to use `kubernetes.io/tls`; otherwise `Opaque` avoids validation failures from partial key sets.

## R14. Metrics and events (FR-033, FR-015)

- **Decision**: `component-base/metrics` registered in `pkg/controller/secretsharing/metrics`, subsystem `secret_sharing_controller`:
  - `sync_total{kind="import|push", result="<reason>"}` counter
  - `sync_duration_seconds{kind}` histogram (source change observed → copy written; uses source resourceVersion change timestamp from informer event)
  - `remote_fetch_total{peer_cluster, code}` counter
  - `consumers{exporting_namespace}` gauge (Alpha stability; bounded by namespaces)
  - Events via `record.EventRecorder` on imports (`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `TargetConflict`, `Adopted`) and on exports for push conflicts. Messages are built only from names, key names, reasons and resource versions — a unit test asserts no rendered value bytes appear in any recorded event/condition (FR-015).

## R15. kubectl (FR-034)

- **Decision**:
  - Server-side printing columns in `pkg/printers/internalversion/printers.go` (`SecretExport`: Secret, Distribution, Consumers, Age; `SecretImport`: Export, Target, Synced, Reason, Last Sync, Age; `PeerCluster`: Server, Age).
  - Describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` for `SecretExport` (consumers table with `listed`, `lastSyncTime`, conflict) and `SecretImport` (conditions, `lastSyncTime`, `sourceResourceVersion`, bound export) — using only the typed objects, never fetching Secrets.
  - Generators `kubectl create secretexport` and `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/` (pattern: `create_pdb.go`), with flags mirroring the spec fields.
- **Rationale**: Consistent with how other built-in types are surfaced.

## R16. Feature gate

- **Decision**: `CrossNamespaceSecretSharing` in `pkg/features/kube_features.go`, `{Version: 1.39, Default: false, PreRelease: Alpha}`, registered in `defaultVersionedKubernetesFeatureGates`; API group enabled only when the gate is on **and** `sharing.k8s.io/v1alpha1` is enabled via `--runtime-config` (alpha APIs are off by default). Controller uses `requiredFeatureGates`. Bootstrap RBAC rules guarded by the gate (pattern: `lifecycle` rules in `policy.go` and `testdata/cluster-roles-featuregates.yaml`).

## R17. Testing strategy

- **Decision**:
  - Unit: validation, strategies (incl. authz rejections with a fake authorizer), rendering, ownership/conflict decisions, consumer membership evaluation, redirect refusal, error-message truncation, no-secret-values-in-output.
  - Integration (`test/integration/secretsharing`): real apiserver+etcd with gate on, controller run in-process: US1–US6 flows, rotation latency for 50 imports, de-listing, export recreation, adoption, GC deletion, gate-off persistence. Peer flow with two in-process API servers configured with a JWT authenticator (pattern: `test/integration/apiserver/oidc`).
  - E2E (`test/e2e/auth/secret_sharing.go`) tagged `feature.CrossNamespaceSecretSharing`, alpha-only jobs.
  - `test/integration/etcd/data.go` storage entries; `hack/verify-*` via `make verify`.
