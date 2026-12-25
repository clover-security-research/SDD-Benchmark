# Research: Cross-Namespace Secret Sharing

Decisions made without interactive input; each is revisitable at review.

## R1. API shape and group
- **Decision**: New group `sharing.k8s.io`, `v1alpha1`, namespaced `SecretExport` and `SecretImport`, each with a `/status` subresource. Enabled only when `CrossNamespaceSecretSharing` is on **and** `--runtime-config=sharing.k8s.io/v1alpha1=true` (alpha groups are off by default).
- **Rationale**: Matches spec A1 and existing alpha group conventions. Spec fixes the names (A2).
- **Alternatives**: CRDs (cannot host the admission and permission semantics in-tree, and the gate/RBAC aggregation story is weaker); extending `core/v1` (no).

## R2. Creation-time rules: validating admission plugin
- **Decision**: In-tree validating plugin `SecretSharing` (`plugin/pkg/admission/secretsharing`), enabled by default but a no-op when the gate is off. It uses informers for exports and namespaces and the request authorizer (`WantsAuthorizer`-style, as `subjectrestriction` does). It checks on CREATE of imports: export exists and lists the namespace (explicit or selector), namespace not excluded, ConfigMap form permitted, registered peer for remote imports, and the creator may `create`/`update` the target Secret or ConfigMap (SubjectAccessReview against the request user). It stamps `status`-independent identity into `spec.exportRef.uid` via a **mutating** step in the strategy (`PrepareForCreate` cannot read other objects, so the plugin implements `MutationInterface` only for this field; validation of immutability is in `ValidateUpdate`).
- **Uniform rejection (FR-011)**: one error string for missing export and unlisted namespace, built from the requested `namespace/name` only, and the check runs without leaking timing differences beyond informer-cache lookups.
- **Rationale**: Cross-object and authorization checks cannot live in strategy validation. Admission is the existing mechanism.
- **Alternatives**: ValidatingAdmissionPolicy (CEL cannot express the creator-permission check on the target or the uniform message reliably); doing it in the controller after the fact (violates "rejected at creation").

## R3. Push permission (FR-004)
- **Decision**: Virtual verb `push` on `sharing.k8s.io/secretexports`, checked by the admission plugin on create/update of any export whose `spec.distribution` is `Push` (also when changing to or from it). Not added to `edit`/`admin`; `cluster-admin` holds it through its wildcard rule. Operators can grant it with a ClusterRole.
- **Rationale**: Same pattern as `bind`/`escalate`/`approve`. No new role plumbing.
- **Alternatives**: Separate resource for push exports (duplicates the API); a ClusterRole named check (not an authorizer concept).

## R4. Operator configuration
- **Decision**: Three settings (excluded namespaces, peers, remote sync period) in two places that need them:
  - kube-apiserver: admission plugin configuration (`AdmissionConfiguration`, plugin `SecretSharing`) carries `excludedNamespaces` and `peers` (ID, endpoint, optional CA bundle path).
  - kube-controller-manager: `SecretSharingControllerConfiguration` (component config, `--secret-sharing-*` flags): `excludedNamespaces`, `remoteSyncPeriod` (default 60 s), `peersConfigFile`.
  Peer file format is shared (see [contracts/operator-config.md](contracts/operator-config.md)).
- **Rationale**: Spec A8 says peer registration is operator configuration, form chosen in planning. A file keeps credentials out of the API. A new cluster-scoped `SecretPeer` API would be nicer long term but adds a third resource beyond the spec scope.
- **Risk (accepted)**: the same lists must be set on both components. Mitigation: the controller re-validates excluded/peer membership at every sync, so a skew fails safe (controller refuses, admission may be looser), and the doc string says so.
- **Alternatives**: cluster-scoped API (scope creep); ConfigMap in `kube-system` (writable by cluster admins only, but readable by `view`-less components awkwardly and ties apiserver to ConfigMap reads).

## R5. Binding to export identity (FR-010, A5)
- **Decision**: `spec.exportRef` = {namespace, name, uid}; `uid` is set by admission at creation (client-supplied value is overwritten) and immutable on update. The controller resolves the export by namespace/name then compares UID; mismatch ⇒ `ExportMissing`.
- **Alternatives**: store only name (violates A5); owner references (cross-namespace owner refs are not allowed).

## R6. Materialized copy ownership and adoption (FR-018/FR-019)
- **Decision**: Managed objects carry label `sharing.k8s.io/managed-by=<import|export>` pair as two labels plus annotation `sharing.k8s.io/owner-uid=<uid>` (UID of the import, or `<export-uid>` for push). Adopt in place via `Update` when type compatible and no existing owner annotation; otherwise `Conflict`. Delete on import deletion only if the owner annotation still equals that import's UID (re-read, delete with UID+resourceVersion preconditions). First-claim-wins for push conflicts falls out of the same check.
- **Rationale**: Cross-namespace owner references are impossible, so label+annotation is the only option; preconditions prevent deleting a re-owned object.
- **Alternatives**: finalizers on imports (blocks namespace deletion if the controller is down; rejected); GC via ownerReferences (not allowed cross-namespace).

## R7. Event-driven sync and fan-out
- **Decision**: Informers on SecretExport, SecretImport, Namespace, Secret (all namespaces, needed for source and managed copies), ConfigMap (metadata-only for managed copies via label selector). Indexers: imports by export UID; managed objects by owner UID. Source Secret change ⇒ enqueue its exports ⇒ enqueue bound imports and push targets, each as an independent item in a rate-limited workqueue with configurable workers (default 50). Full resync every 10 min (FR-020) via informer resync plus a periodic push-target sweep for newly labelled namespaces (A10). Skip writes when rendered data is unchanged (hash compare) to avoid write amplification.
- **Rationale**: 4,100 independent items parallelize cleanly; p99 60 s needs ≈70 updates/s sustained, achievable with the controller's client QPS raised like `storageversionmigrator` does (`WithRateLimits`).
- **Alternatives**: one item per export fanning out serially (too slow, head-of-line blocking).

## R8. Remote (peer) sync and peer serving
- **Decision**:
  - *Serving*: `GET /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/data?clusterID=...&namespace=...` is a registry subresource on the export. Authentication is the normal apiserver chain (existing structured JWT authentication, A8). Authorization needs the verb `get` on `secretexports/data`, which no standard role grants; the handler then checks that the authenticated identity maps to the cluster ID (operator-defined `peers[].serviceIdentity`) and that the namespace is listed for that cluster, and serves only permitted keys. Details in [contracts/peer-endpoint.md](contracts/peer-endpoint.md).
  - *Client*: dedicated `http.Client` with `CheckRedirect` allowing ≤3 hops and only to registered peer endpoint hosts, and a dialer/transport pinned to the peer's CA. Credential attached per request (not by a RoundTripper default) and stripped on any non-registered redirect by never following it. Error text: `HTTP <status>: <first 512 bytes of body>` or dial/TLS error (FR-025); bodies are only read on non-2xx and are never produced by the data path, so values cannot leak.
- **Alternatives**: aggregated API server for the peer path (heavier, new deployment); mTLS-only peer auth (spec says reuse cluster-issued identity tokens).

## R9. Scale verification
- **Decision**: An integration test creating 4,100 namespaces with imports against the in-process control plane, asserting p99 ≤ 60 s; run as an opt-in/long test (not in default CI). Unit-level tests cover queueing and hash-skip.
- **Risk (accepted)**: SC-001/SC-003/SC-004 need pilot-scale validation outside this repo; the integration test is a regression guard, not proof.

## R10. ConfigMap form (FR-009, A7)
- **Decision**: Exports carry `spec.allowConfigMap` (pull). Imports request `spec.representation: ConfigMap`. Values must be valid UTF-8, else `Synced=False` with reason `NonTextValue` naming the key, last good data kept; ConfigMap `data` (not `binaryData`).

## R11. Status reasons and metrics
- **Decision**: Reasons: `Synced`, `ExportMissing`, `SourceMissing`, `NotAConsumer`, `MissingKeys`, `NonTextValue`, `Conflict`, `RemoteUnavailable`, `ExcludedNamespace`. Events mirror FR-029. Metrics (component-base, alpha stability): `secret_sharing_syncs_total{result}`, `secret_sharing_sync_duration_seconds`, `secret_sharing_remote_fetches_total{cluster,code}`, `secret_sharing_consumers{namespace}`. No value-derived labels.
- **Cardinality note**: `cluster` is operator-registered (bounded); `namespace` is the export namespace.

## R12. kubectl
- **Decision**: `kubectl create secretexport NAME --secret=… [--namespaces=a,b] [--keys=…] [--distribution=Push] [--allow-configmap]` and `kubectl create secretimport NAME --from=ns/name --target=… [--configmap] [--map-key=a=b]`. Describers show conditions, reasons, consumer table. Printers add columns. No `who-uses`, no `migrate` (A1).
