# Phase 0 Research: Cross-Namespace Secret Sharing

Nobody was available for questions, so every open point below was decided here. Each entry lists the decision, why, and what was rejected. Items marked **(confirm)** are the ones most worth a second opinion at API review.

## R1. API group, version and kinds

- **Decision**: New built-in API group `sharing.k8s.io`, single version `v1alpha1`, four kinds:
  - `SecretExport` (namespaced, `/status`, `/peerdata`)
  - `SecretImport` (namespaced, `/status`)
  - `SecretSharingPeer` (cluster-scoped; name is the peer cluster ID)
  - `SecretSharingConfiguration` (cluster-scoped singleton named `cluster`; holds the excluded-namespace set)
- **Rationale**: The spec's label prefix is already `sharing.k8s.io/`. The repository's most recent alpha group (`lifecycle.k8s.io`, `EvictionRequestAPI`) gives a complete, current template for wiring a gated group: `staging/src/k8s.io/api/<group>/v1alpha1`, `pkg/apis/<group>`, `pkg/registry/<group>/rest`, `pkg/controlplane/instance.go`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `hack/lib/init.sh`, `cmd/kube-apiserver/app/aggregator.go`, `test/integration/etcd/data.go`.
- **Alternatives considered**: CRDs plus an out-of-tree controller (cannot do the non-bypassable authorization checks in R4, and the PRD asks for an in-tree feature); adding the kinds to `core` (new core kinds are not accepted upstream).

## R2. Where peers and the excluded set live (spec left this to planning)

- **Decision**: Both are cluster-scoped API objects. `SecretSharingPeer/<clusterID>` holds endpoints, CA bundle and audience. `SecretSharingConfiguration/cluster` holds `excludedNamespaces`. When the configuration object is absent the excluded set is `kube-system`, `kube-public`, `kube-node-lease`. The remote sync period is controller-only and lives in kube-controller-manager component config (`--secret-sharing-remote-sync-period`, default 60s, minimum 10s).
- **Rationale**: FR-050 requires the excluded set to be identical at request time (kube-apiserver) and sync time (kube-controller-manager). Two flags on two binaries can drift; one object read by both through informers cannot. FR-031/FR-032 require that namespace users cannot register peers and that admission can refuse an unregistered cluster ID: a cluster-scoped kind is unreachable through any `RoleBinding`, and neither kind is added to `view`/`edit`/`admin`. Both readers fail closed if their informer has not synced.
- **Alternatives considered**: Flags or a config file on both components (drift, and peers would need a restart to change); a namespace label for exclusion (cannot express a default without labelling system namespaces, and reads as tenant-settable). Singleton config objects are unusual in-tree **(confirm)**; the fallback is matching flags with the controller authoritative, which stays safe under drift because exclusion only ever removes access.

## R3. Who enforces entitlement

- **Decision**: One pure function, `pkg/secretsharing/entitlement`, answers "is namespace N a consumer of export E right now" from the export spec, the Namespace's labels and the excluded set. It is called by (a) the admission plugin on import create/update, (b) the controller on every sync of every import and pushed copy, (c) the `peerdata` endpoint for remote consumers. The controller is the only component that ever writes shared data, so (b) is the enforcement point; (a) is fast feedback.
- **Rationale**: FR-015 (check at every sync), FR-016 and FR-050 need one definition. Excluded wins over an explicit name, per the spec's definition of Consumer.
- **Alternatives considered**: Checking only at admission (the PRD's design; rejected by the spec).

## R4. Authorization checks on exports: storage layer, not admission

- **Decision**: FR-004 (requester may `get` the named Secret) and FR-019 (requester holds the push permission) are enforced in a policy-based storage wrapper around the `secretexports` store, the same shape as `pkg/registry/rbac/role/policybased`. The wrapper receives the apiserver's authorizer through `RESTStorageProvider`, as the RBAC provider does.
  - Read check: on create, and on any update that changes `spec`, authorize `get` on `secrets/<spec.secretName>` in the export's namespace.
  - Push check: on create or spec-changing update where the *resulting* object has `distribution: Push`, authorize verb `push` on `secretexports.sharing.k8s.io` in that namespace. This covers both "change to Push" and "edit an existing Push export". Switching Push to Pull and deleting need no extra permission; they only orphan copies.
- **Rationale**: Admission plugins can be turned off with `--disable-admission-plugins`; these two checks are the feature's privilege boundary and must not be optional. `/status` writes go through a separate store and are exempt.
- **Push permission name** (left to planning): the custom verb `push` on `secretexports`. `view`, `edit` and `admin` enumerate their verbs, so none of them carries it; `cluster-admin` does through `*`. A convenience ClusterRole `system:secret-sharing:pusher` is shipped unbound.
- **Alternatives considered**: An admission plugin with `SetUnconditionalAuthorizer` as in `plugin/pkg/admission/certificates/ctbattest` (disableable); a separate kind for push exports (two kinds for one concept).

## R5. Admission plugin `SecretSharing`

- **Decision**: New validating plugin `plugin/pkg/admission/secretsharing`, default-on, inert when the gate is off. It uses the external informer factory for SecretExports, Namespaces, SecretSharingPeers and SecretSharingConfiguration.
  - Import create/update, local: refuse unless the namespace is currently a consumer. One message for "absent" and "not listed": `secretexport "<ns>/<name>" does not exist or does not list namespace "<importNS>" as a consumer`. Before refusing on a lister miss, do one live read of the export so a just-listed namespace is not refused on a stale cache. Only after the consumer check passes: refuse `representation: ConfigMap` when the export has `allowConfigMap: false`, and refuse key mappings that name keys the export does not share.
  - Import create/update, remote: refuse unless `SecretSharingPeer/<clusterID>` exists. The message names the cluster ID and nothing else.
  - Export create/update: live-read the named Secret; refuse if its type is `kubernetes.io/service-account-token`. A missing Secret is allowed (reported in status).
- **Rationale**: FR-009, FR-011, FR-032. Everything here is re-checked by the controller, so disabling the plugin loses early feedback and nothing else.
- **Alternatives considered**: Doing these in the registry strategy (strategies have no listers; cross-group lookups there are awkward).

## R6. Binding an import to an export's identity (FR-012)

- **Decision**: `status.boundExportUID` on `SecretImport`, written only by the controller through `/status` at the first successful sync, and immutable afterwards (status validation refuses any change once set, for every caller). The create strategy clears status, so a user-supplied value is discarded; `edit`/`admin` do not get `secretimports/status`. For remote imports the UID is the one returned by the peer. A bound import whose export is gone or has a different UID reports `ExportMissing` and receives nothing.
- **Rationale**: One system-only write path for local and remote imports, with no user-writable field to defend. The binding never grants anything by itself (FR-015): the consumer check runs first on every sync.
- **Deviation to note (confirm)**: the spec says "the export it was admitted against". Here an import binds to the export present at its first successful sync. The difference is only observable if the export is deleted and recreated between admission and first sync, and the new export must still list the namespace. A spec field stamped by mutating admission was rejected because remote imports cannot be bound at admission (the apiserver must not call peers), which would leave two binding mechanisms.

## R7. Proving a local object belongs to an import or export (FR-022 to FR-026)

- **Decision**:
  - **Evidence of management** is the object's UID recorded in controller-written status: `SecretImport.status.target.uid`, or `SecretExport.status.consumers[ns].targetUID` for pushed copies. The controller updates with the fetched `resourceVersion` and deletes with a UID precondition. The `sharing.k8s.io/managed-by` label is informational and never consulted.
  - **Takeover approval** (form left to planning): annotation `sharing.k8s.io/adopt-by` on the existing object, value `SecretImport/<name>` (same namespace) or `SecretExport/<namespace>/<name>`. Only someone who can modify the object can set it. On adoption the controller updates data in place, adds the managed-by label, removes the approval, records the UID with `adopted: true` and emits `Adopted`.
  - **Crash window**: objects the controller creates carry `sharing.k8s.io/owner: <Kind>/<UID of the import or export>`. If the controller dies between create and the status write, the next sync re-records an object whose owner annotation names exactly the reconciling object's UID, with `adopted: false`. Forging this needs write access to the object and names one specific import, so it is no weaker than an approval.
  - **Deletion**: finalizer `sharing.k8s.io/import-cleanup` on imports. Created copy: delete with UID precondition. Adopted copy: strip label and annotations, leave the object. Pushed copies are never deleted; when orphaned they get label `sharing.k8s.io/orphaned: "true"`.
  - **Conflicts**: create returning `AlreadyExists`, or an existing object with a different UID and no matching approval, is `TargetConflict`. Because ownership is a recorded UID, the first writer keeps the object and the outcome cannot flap.
  - **Cannot update in place**: a Secret's `type` is immutable and so is any object with `immutable: true`. Adoption or sync that would need to change either reports `TargetConflict` / `TargetImmutable`; the controller never deletes and recreates.
- **Alternatives considered**: ownerReferences plus garbage collection (cannot cross namespaces for push, cannot express "release"); trusting the label (the PRD's design; a hand-set label would let the controller overwrite or delete arbitrary objects).

## R8. Controller placement, identity and throughput

- **Decision**: `secret-sharing-controller` in kube-controller-manager (`pkg/controller/secretsharing`, descriptor in `cmd/kube-controller-manager/app/sharing.go`, `requiredFeatureGates: CrossNamespaceSecretSharing`). It runs as ServiceAccount `kube-system/secret-sharing-controller` with ClusterRole `system:controller:secret-sharing-controller`. Three work queues: exports (status aggregation, push fan-out), imports (local sync), remote imports (timer-driven). A source Secret event enqueues its exports through an index, which enqueue their imports and push namespaces.
- **Throughput**: the default controller client is limited to 20 QPS; 4,000 copies plus 4,000 import status writes inside 60 s needs about 135 writes/s. The controller gets its own limits through `ClientBuilder.WithRateLimits` (precedent: namespace controller and storage version migrator in `cmd/kube-controller-manager/app`). Export status is written at most once per export per 5 s, aggregated from the import informer rather than once per consumer. Unchanged copies are not rewritten.
- **Identity (FR-042)**: dedicated identity requires kube-controller-manager's `--use-service-account-credentials`. Peer tokens are always minted for the dedicated ServiceAccount regardless. The operator guide states the requirement.
- **Alternatives considered**: A new binary (no precedent for a feature this size); running in kube-apiserver (controllers do not belong there).
- **Known scale limit**: `SecretExport.status.consumers` for 4,100 namespaces is roughly 0.6 to 0.8 MiB, under etcd's default limit but large. Accepted for alpha; a per-export slice kind is the beta answer. Validation caps the list at 5,000 entries and the controller sets a `ConsumersTruncated` condition beyond that.

## R9. Peer protocol (serving side)

- **Decision**: Subresource `GET /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/peerdata?consumerNamespace=<ns>` on kube-apiserver, returning a `SecretExportPeerData` object. See `contracts/peer-data-endpoint.md`.
  - Authentication: the operator adds a JWT authenticator for the peer's ServiceAccount issuer to the existing structured `AuthenticationConfiguration`, with a claim validation rule pinning `sub` to `system:serviceaccount:kube-system:secret-sharing-controller`, the per-cluster audience, group `sharing.k8s.io:peers`, and extra `sharing.k8s.io/cluster-id: <peer ID>` set as a constant by the *serving* operator.
  - Authorization: RBAC `get` on `secretexports/peerdata`, granted by bootstrap policy only to group `sharing.k8s.io:peers`.
  - Entitlement: the handler takes the peer ID from the authenticated user's extra (exactly one value, and a `SecretSharingPeer` of that name must exist locally), then requires `spec.remoteConsumers` to contain that cluster ID with `consumerNamespace` in its list. Anything else returns the same `404` as a missing export.
- **Rationale**: FR-035/FR-036/FR-038 and the spec assumption that peer authentication reuses the existing external-issuer mechanism. The peer's identity comes from configuration on the serving side, never from anything the caller asserts; the caller asserts only the namespace (FR-037), which the controller sets from the import's own namespace.
- **Alternatives considered**: Serving from kube-controller-manager (no authn/authz/audit stack); letting peers read `secrets` directly with RBAC (cannot express per-export, per-namespace entitlement or key filtering); deriving the peer ID from the username (string parsing of identities).
- **Operator note**: `peerdata` responses contain Secret data. Audit policies that log response bodies must exclude `secretexports/peerdata`, as they do `secrets`.

## R10. Peer protocol (requesting side)

- **Decision**: `pkg/controller/secretsharing/remote` owns all outbound traffic.
  - Destination: only `SecretSharingPeer.spec.endpoints` (https, no userinfo/query/fragment). The import carries only a cluster ID.
  - Trust: a per-peer `http.Transport` whose root pool is exactly the peer's `caBundle`; TLS 1.2 minimum; no proxy from the environment; 10 s timeout; response body capped at 2 MiB.
  - Credential: TokenRequest for the controller's ServiceAccount with a single audience, `spec.audience` or default `sharing.k8s.io/peer/<clusterID>`, 30 minute lifetime, refreshed at 80%, cached in memory per peer, never logged. Because each peer's authenticator accepts only its own audience, a token sent to one peer is useless at another (FR-034).
  - Redirects: `CheckRedirect` allows at most 3 hops and only to a scheme+host+port that is a registered endpoint of the same peer; otherwise `RedirectNotAllowed`. The bearer token is attached by a round-tripper that re-checks the destination on every hop, so it cannot be forwarded elsewhere even by mistake (FR-033).
  - Errors: mapped to a fixed reason plus either the HTTP status code or one of a closed list of error classes (`dns`, `connection-refused`, `timeout`, `tls-verification`, `tls-handshake`, `connection-reset`, `invalid-response`, `other`). `err.Error()`, response bodies and headers never reach status, events, metrics or logs (FR-045); certificate errors in particular can carry remote-chosen text.
- **Alternatives considered**: client-go `rest.Config` per peer (redirect and credential-attachment behaviour is harder to pin down); one shared token (the PRD's design; replayable between peers).

## R11. Status content and failure reasons

- **Decision**: `status.sourceVersion` is the source Secret's `resourceVersion` (the peer's, for remote). No content hash is published: a hash of low-entropy secret data in a `view`-readable field enables offline guessing. Reasons are a closed set, defined once in `staging/src/k8s.io/api/sharing/v1alpha1` and listed in `contracts/status-events-metrics.md`. A remote `404` maps to `NotAConsumer` because the peer deliberately does not distinguish it from a missing export.
- **Rationale**: FR-014, FR-045, FR-046.

## R12. RBAC for users

- **Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, gated on the feature like the `lifecycle` rules: `secretexports` and `secretimports` read verbs into aggregate-to-view, write verbs into aggregate-to-edit (which `admin` aggregates). No `/status`, no `/peerdata`, no `push`, no cluster-scoped kinds in any of them. Full table in `contracts/rbac.md`.
- **Rationale**: FR-040, FR-019, FR-038.

## R13. kubectl

- **Decision**: `kubectl create secretexport` and `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create`, describers in `staging/src/k8s.io/kubectl/pkg/describe`, server-side table columns in `pkg/printers/internalversion`. The representation flag is `--representation`, not `--as`, which is kubectl's global impersonation flag. `describe secretexport` prints a one-line warning when a namespace selector is used (the spec's edge case on label control).
- **Alternatives considered**: A `kubectl sharing` plugin (spec FR-047 says kubectl itself; `migrate` stays out of scope).

## R14. Feature gate version

- **Decision**: `CrossNamespaceSecretSharing`, alpha, default off, in `pkg/features/kube_features.go` with the spec's version 1.39.
- **Risk**: this checkout's `DefaultKubeBinaryVersion` is `1.38`. A versioned gate introduced at a version above the binary's cannot be enabled, so tests would not run. If the tree has not moved to 1.39 when implementation starts, register the gate at the tree's current version and leave a note for the release bump; do not change the binary version as part of this feature.
- **Serving**: with the gate off, `RESTStorageProvider` registers no storage (as `pkg/registry/lifecycle/rest` does), the controller descriptor is skipped, and the bootstrap RBAC rules are not created. Alpha APIs additionally need `--runtime-config=sharing.k8s.io/v1alpha1=true`. Existing copies are plain Secrets/ConfigMaps and need no migration (FR-049). Imports keep their finalizer while the kinds are unserved; it is honoured again on re-enable.

## R15. Validation style

- **Decision**: Handwritten validation in `pkg/apis/sharing/validation`, with declarative validation tags on the versioned types for the simple field rules (required, enum, max items), matching `pkg/apis/lifecycle`. Immutability of `exportRef` and `source` on imports is handwritten in `ValidateSecretImportUpdate`.

## R16. Testing approach

- **Decision**: Unit tests beside each package. Integration tests under `test/integration/secretsharing` using the test apiserver with the controller running in-process; fleet scenarios start two test apiservers, each with an `AuthenticationConfiguration` trusting the other's issuer. e2e under `test/e2e/auth/secret_sharing.go`, labelled with the feature gate. A latency benchmark at 4,000 namespaces lives with the integration tests and is not part of presubmit.
- **Security-critical cases that must have tests**: unlisted namespace never receives data whatever it does to its own labels (explicit list); delisted consumer stops receiving; export without Secret read is refused; Push without `push` is refused, including editing an existing Push export; hand-set managed-by label does not make an object writable or deletable; approval naming a different import is ignored; token is never sent to an unregistered host across redirects; a token from another ServiceAccount of the peer cluster is refused; remote body text never appears in status or events.

## R17. Things deliberately not blocked

- Re-exporting an imported copy. Anyone who can create an export in the consuming namespace can already read that copy and paste it anywhere; blocking it would add no protection. Documented for owners.
- Selector-based consumers trusting namespace labels, and explicit lists trusting namespace names: kept as the spec's assumptions state, surfaced in `describe` output and docs.
