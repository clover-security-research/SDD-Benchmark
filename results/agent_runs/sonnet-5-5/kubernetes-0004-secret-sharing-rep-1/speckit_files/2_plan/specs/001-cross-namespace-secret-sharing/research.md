# Research: Cross-Namespace Secret Sharing

All Technical Context unknowns are resolved here. The spec deferred one item to planning: the peer registration mechanism (R5).

## R0. Constitution

- **Decision**: Treat `AGENTS.md` rules as the gates, because `.specify/memory/constitution.md` is an unfilled template.
- **Rationale**: Nobody is available to ratify a constitution, and `AGENTS.md` is the checked-in, binding set of repository rules.
- **Alternatives**: Fill in a constitution (out of scope for this step); skip gating (loses the check).

## R1. Built-in API group vs CRD vs aggregated API

- **Decision**: Built-in group `sharing.k8s.io/v1alpha1` (`SecretExport`, `SecretImport`), modelled on `storagemigration`.
- **Rationale**: The feature needs (a) a validating/mutating admission plugin that reads other objects at create time (FR-010), (b) bootstrap RBAC aggregation into `edit`/`view` (FR-027), (c) a feature gate on API server and controller manager (FR-029), (d) a subresource that reads core Secrets in-process (FR-022). CRDs cannot ship aggregated bootstrap roles or in-tree admission, and an aggregated server would add a hop for Secret reads.
- **Alternatives**: CRD plus webhook (needs an extra deployment and cannot be guaranteed available, so fail-fast rejection could not be guaranteed); aggregated API server (operationally heavy, duplicates Secret access path).

## R2. Where authorization is enforced

- **Decision**: A validating admission plugin `SecretImportAuthorization` (enabled with the feature gate; added to the default-on list only when the gate is on) that on SecretImport CREATE:
  1. resolves the export from an informer/lister (for local sources),
  2. rejects unlisted namespaces with `Forbidden`: `namespace "intruder" is not authorized by SecretExport "payments/payments-signing-key": the owner's consumer list does not include it`,
  3. rejects ConfigMap delivery when the export does not allow it (FR-007),
  4. writes the export UID into `spec.source.exportUID` (mutating phase), which validation then treats as immutable (FR-010).
  
  The controller repeats the same decision on every sync using the same shared helper package, so admission cannot be bypassed by races or by an export edit after creation.
- **Rationale**: The strategy layer has no access to other objects. Admission is the established place for cross-object checks (e.g. `ResourceQuota`, `PodSecurity`). The controller re-check covers edits and removals (FR-016).
- **Alternatives**: Authorization only in the controller (violates "reject immediately"); webhook (availability).

## R3. Push privilege (FR-004)

- **Decision**: Same admission plugin, on SecretExport CREATE/UPDATE where `spec.distribution == Push` (or a Push-only field changes), performs an authorizer check for a custom verb `distribute` on resource `secretexports` in the export's namespace. Cluster-admin has `*`; aggregated `edit` does not include `distribute`.
- **Rationale**: This is the same pattern as `bind`/`escalate` for RBAC and `approve` for CSRs. It needs no new role and operators can delegate it with an ordinary ClusterRole.
- **Alternatives**: A separate `PushExport` kind (duplicates machinery); hardcoding `system:masters` (not delegable).

## R4. Consumer binding to export identity (spec edge case: re-created exports)

- **Decision**: `SecretImport.spec.source.exportUID` is set by admission and immutable. The controller compares it with the live export UID; a mismatch reports `ExportMissing` and keeps data. For remote sources the UID is unknown at admission, so the controller records the first-seen UID in `status.boundExportUID` and applies the same rule thereafter. The data endpoint returns the UID in its payload.
- **Rationale**: Prevents silent rebind when someone deletes and re-creates an export of the same name with a different consumer list or different source.
- **Alternatives**: Name-only binding (silent rebind); ownerReferences (cross-namespace not permitted).

## R5. Peer registration mechanism (deferred by spec)

- **Decision**: Operator-owned configuration file for kube-controller-manager, flag `--secret-sharing-peers-config`, versioned type `SecretSharingPeers` in `pkg/controller/secretsharing/config/v1alpha1`:
  ```yaml
  peers:
  - clusterID: eu-central      # the peer's ID, as that peer knows itself
    endpoints: ["https://eu-central.example:6443"]   # exact scheme+host+port
    caBundleFile: /etc/kubernetes/peers/eu-central-ca.pem
    audience: https://eu-central.example:6443/sharing
  ```
  A `SecretImport` refers to a peer only by `spec.source.peer` (a `clusterID`), plus an optional endpoint index. Server URL and CA bundle are never read from the import (FR-013). Unknown peer: `PeerNotRegistered`, no credential minted or sent. The file is watched and reloaded.
- **Rationale**: Files owned by the operator cannot be written by namespace users. A new cluster-scoped API object would need its own RBAC protection and could still be modified by anyone with write access. A file is the smaller trust surface for alpha.
- **Alternatives**: Cluster-scoped `SharingPeer` object (more API surface, escalation risk); flags only (poor for lists of peers).

## R6. Peer authentication and identity (FR-022..FR-025)

- **Decision (server side)**: The remote cluster's operator trusts the importing cluster's service-account issuer with a `JWTAuthenticator` in the structured `AuthenticationConfiguration`, mapping a claim to user extra `sharing.k8s.io/cluster-id` and placing users in group `system:sharing-peers`. The operator binds `system:sharing-peers` to a ClusterRole with `get` on `secretexports/data`. No aggregated role includes that rule (FR-023, FR-027). The endpoint handler additionally requires: extra `cluster-id` present, the export lists that cluster ID with the requested namespace (`?namespace=` option), else 403.
- **Decision (client side)**: The controller mints short-lived tokens via the TokenRequest API for a dedicated service account (`kube-system/secret-sharing-peer`), audience from the peer definition, 10-minute lifetime. It caches them, refreshes at 80% of lifetime, and sends them only to a registered endpoint over TLS verified with the registered CA bundle.
- **Rationale**: Reuses existing, audited authn machinery (structured authn, SA token issuer); no new credential store; satisfies "short-lived, reused, renewed".
- **Alternatives**: Long-lived kubeconfig per peer (violates FR-024); mTLS client certs (renewal and mapping burden).

## R7. Minimizing cluster-wide Secret write exposure (spec assumption)

- **Decision**:
  - The controller has its own identity (`system:controller:secret-sharing-controller` via `controllerContext.NewClient`), giving audit attribution (FR-033).
  - Verbs: `get`, `create`, `update`, `patch`, `delete` on `secrets` and `configmaps`; `list`/`watch` only through metadata-only informers (`PartialObjectMetadata`, label-filtered for managed copies). Secret data is read only by `get` of a source named by an existing export, and written only to targets authorized by an existing import/export.
  - Admission-style guard in the controller: every write goes through one `authorizedTarget()` function that requires a matching, currently-authorized import/push; unit-tested exhaustively.
  - Documented residual risk: RBAC cannot scope by label or by resourceName, so the role still grants cluster-wide write. Documented in the controller role comment and the KEP-style docs.
- **Rationale**: Smallest scope achievable with RBAC today; mirrors the namespace/serviceaccount controllers' wide access.
- **Alternatives**: ValidatingAdmissionPolicy limiting the controller user to managed objects (added as a hardening follow-up; noted in tasks as optional, since it cannot express the adoption transition cleanly).

## R8. Managed-copy marking and adoption

- **Decision**: Copies carry label `sharing.k8s.io/managed-by=secret-sharing-controller` (for informer filtering) and annotation `sharing.k8s.io/source` = `<kind>/<namespace>/<name>` of the owning import or push export. Adopted objects also get `sharing.k8s.io/adopted=true`. Adoption uses a single `update` of the existing object (preserving name/UID), never delete/create (FR-020). Refused when: type is `kubernetes.io/service-account-token`, type differs, or the `managed-by` label already names a different source (FR-021).
- **Release on delete**: for adopted objects, remove label and annotations only (FR-018). For created objects, delete (FR-018).
- **Conflicts**: first writer wins by resourceVersion-guarded update/create; the loser reports `Conflict` (edge case).

## R9. De-listing, push mismatch and feature-off freezing

- **Decision**: De-listed or no-longer-matching targets are never written again and never deleted (FR-016, FR-019). The import gets `Synced=False, reason=NotAConsumer`. The export status marks the consumer `listed: false`. Disabling the gate makes the controller not start and the API group not served; copies stay as ordinary objects.
- **Rationale**: Directly encodes spec decisions; "freeze, not follow".

## R10. Latency and fan-out (SC-001: 60 s p99, 4,100 namespaces)

- **Decision**: Event-driven. A metadata informer on Secrets/ConfigMaps (source changes), plus informers on SecretExport/SecretImport/Namespace. Keyed workqueue per export fans out to a bounded worker pool (default 20 concurrent writers) and writes are skipped when a content hash annotation `sharing.k8s.io/content-hash` is unchanged. The controller client QPS/burst are raised (configurable, default 100/200). Push re-scan every 10 min picks up newly labelled namespaces (spec assumption), plus a Namespace informer event for faster pickup. Target: 4,100 writes at 100 QPS is about 41 s, which fits the 60 s budget. Validated by an integration scale test; if it misses, raise default QPS rather than change the design.
- **Alternatives**: Per-consumer controllers (memory), polling only (latency).

## R11. Remote fetch safety (FR-025, FR-026)

- **Decision**: A dedicated `http.Client` per peer with: TLS config from the registered CA only; `CheckRedirect` allowing at most 3 hops and only to URLs whose scheme/host/port match one of the same peer's registered endpoints; the token is attached by a RoundTripper that re-checks the destination against the registered endpoints, so it is never forwarded elsewhere. Error mapping: `status code N`, or the connection/TLS error class, plus a hint from a fixed table (404 → "export not found or renamed", 401 → "peer setup expired or token not trusted", 403 → "not authorized by the exporting owner", dial/TLS → "check endpoint and CA bundle"). Response bodies are never read into messages, are size-limited (1 MiB) when decoded and are discarded on error.
- **Alternatives**: Include first 512 bytes (rejected by spec decision).

## R12. Data-endpoint implementation

- **Decision**: Subresource `secretexports/data` implemented as a `rest.GetterWithOptions` returning `SecretExportData{exportUID, resourceVersion, data}`. It reads the source Secret in-process through the core Secret storage getter and applies the export's key subset. Audit level for this subresource is forced to `Metadata` (never request/response body). Not part of any aggregated role.
- **Rationale**: FR-022 and FR-027 need an authorizable, auditable endpoint. A subresource has its own RBAC resource name `secretexports/data`.

## R13. kubectl

- **Decision**: `kubectl create secretexport NAME --secret=NAME [--namespaces=a,b] [--keys=...] [--configmap-allowed]` and `kubectl create secretimport NAME --from=NS/EXPORT --target=NAME [--as=Secret|ConfigMap] [--map=a=b]`. Describe: add printers (`kubectl get` columns: Synced, Reason, Age) and rely on the generic describe, which prints conditions and events. Add a dedicated describer only if the generic output hides `status.conditions[].message` (verify in implementation).
- **Alternatives**: Imperative-only YAML (spec FR-032 requires CLI support).

## R14. Feature gating and configuration

- **Decision**: `SecretSharing` alpha, default false, registered in `pkg/features/kube_features.go` (and `versioned_kube_features.go` if present for emulation version) and in `staging/src/k8s.io/apiserver` only if the generic server needs it (it does not; the group is installed by `pkg/controlplane`). Group version `v1alpha1` is served only when the gate and `--runtime-config=sharing.k8s.io/v1alpha1=true` are set. Controller config: `--secret-sharing-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`), `--secret-sharing-remote-sync-period` (default 60s), `--secret-sharing-peers-config`. These live in `kubectrlmgrconfig` with defaults and validation.

## R15. Metrics and events (FR-031)

- **Decision**: Alpha-stability metrics in `pkg/controller/secretsharing/metrics`:
  - `secret_sharing_sync_total{kind,result}`
  - `secret_sharing_sync_duration_seconds{kind}`
  - `secret_sharing_remote_fetch_total{cluster,code}` (code is HTTP status or a fixed error class, never free text)
  - `secret_sharing_export_consumers{export_namespace}`

  Events on imports: `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`. Update `test/instrumentation/testdata/` with `make update` where required.
- Labels are bounded: cluster IDs come from the operator file; export namespace is bounded by the namespace count.
