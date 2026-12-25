# Phase 0 Research: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every item below is a decision made from the spec and from
how this repository already solves the same kind of problem. No `NEEDS CLARIFICATION` remains.

The plan implements the spec as written, including its eight "Departures from the PRD". Those still
need sign-off from the PRD owners; none is reopened here.

## R1. Built-in API group vs CRD + out-of-tree controller

- **Decision**: Built-in API group `sharing.k8s.io`, version `v1alpha1`, with three kinds:
  `SecretExport` and `SecretImport` (namespaced) and `ClusterPeer` (cluster-scoped).
- **Rationale**: The spec requires things only the API server can do reliably: refuse an import
  synchronously on entitlement (FR-011), authorize against the requester's identity (FR-007, FR-022,
  FR-026), ship default `edit`/`view` rules (FR-027), and serve peer fetches under API server
  authentication and audit (FR-033, FR-036). The group name follows the accept-push label the spec
  fixes (`sharing.k8s.io/accept-push`).
- **Alternatives considered**: CRDs plus an admission webhook (webhook can be absent or fail open,
  which turns FR-011/FR-026 into best effort); adding kinds to the core group (no new kinds go there).

## R2. Where creation-time checks live: registry, not an admission plugin

- **Decision**: Enforce entitlement, binding and the three authorization checks in a policy-based
  storage wrapper around the generic store, the pattern used by
  `pkg/registry/rbac/role/policybased`. The `RESTStorageProvider` receives the API server
  `Authorizer` and a loopback client, as `pkg/registry/resource/rest` does
  (`pkg/controlplane/instance.go`).
- **Rationale**: Admission plugins can be switched off with `--disable-admission-plugins` and read
  from informers, which lag. The wrapper cannot be disabled and reads the export and the namespace
  live, so "owner lists the namespace, GitOps retries, import is accepted" has no stale-cache
  window and no path that skips the check.
- **Alternatives considered**: In-tree admission plugin (disableable, informer lag);
  ValidatingAdmissionPolicy (cannot do the cross-object lookup or set the binding).

## R3. Entitlement model and where it is evaluated

- **Decision**: One pure function, `entitlement.IsConsumer(export, namespace object, excluded set)`,
  in `pkg/apis/sharing/entitlement` (no client dependencies). It is called from the registry wrapper
  at import creation, from the controller on every sync (FR-014), and, in its peer variant
  (`IsPeerConsumer(export, clusterID, namespace)`), from the peer-fetch handler. A namespace is a
  consumer if it is named in `spec.consumers.namespaces`, or if `spec.consumers.namespaceSelector`
  is non-nil, matches its labels, and the namespace is not in the excluded set. Nothing on the
  consuming side is an input other than the namespace's name and labels (FR-012). There is no
  bootstrap window.
- **Rationale**: One implementation for three call sites removes the chance that admission, sync and
  peer serving disagree. A nil selector means "no selector"; an empty selector means "all
  non-excluded namespaces", matching `metav1.LabelSelector` conventions.
- **Alternatives considered**: Evaluate only at creation (fails FR-014, FR-018).

## R4. Binding an import to an export instance (FR-013)

- **Decision**: `SecretImport.spec.exportRef.uid` is overwritten by the registry wrapper at creation
  with the UID of the export the import was admitted against; any client-supplied value is
  discarded. `exportRef` (namespace, name, uid, clusterID), `targetName` and `representation` are
  immutable. For remote imports the UID is unknown at creation, so the controller records the UID
  returned by the first successful fetch in `status.remoteExportUID` (status is writable only by the
  controller) and treats a later mismatch as `ExportMissing`.
- **Rationale**: Mutating admission runs before the strategy's `PrepareForCreate` clears status, so
  the binding has to be a spec field to survive creation. A forged UID buys nothing: entitlement is
  still checked on every sync against the live export.
- **Alternatives considered**: Binding in status only (cannot be set atomically with creation);
  binding by name (fails the delete-and-recreate edge case).

## R5. Authorization checks beyond plain RBAC

- **Decision**: Three `authorizer.Authorize` calls in the registry wrappers, modeled on
  `pkg/registry/rbac/escalation_check.go`:
  1. Export create/update: requester must be allowed `get` on `secrets/<spec.secretName>` in the
     export's namespace (FR-007).
  2. Export create with `distribution: Push`, or update that sets it or changes `spec.push` or
     `spec.consumers` while Push: requester must be allowed the custom verb `push` on
     `secretexports.sharing.k8s.io` in that namespace (FR-026). The refusal names the verb.
  3. Import create/update with `adoptExisting: true`: requester must be allowed `update` on the
     target `secrets` or `configmaps` object by name (FR-022).
- **Rationale**: Custom verbs are the established way to gate a privileged variant of a resource
  (`escalate`, `bind`, `approve`, `sign`). `push` is in no bootstrap role, and RBAC escalation
  prevention stops a namespace `admin` from granting it to themselves. Re-checking `push` on
  consumer changes stops an `edit` user from widening a platform team's push export.
- **Alternatives considered**: A separate `PushSecretExport` kind (duplicates the type); a
  cluster-scoped allow-list flag (operators already manage RBAC).

## R6. Controller placement and caches

- **Decision**: One controller, `secret-sharing-controller`, in `pkg/controller/secretsharing`,
  started by kube-controller-manager with `requiredFeatureGates: CrossNamespaceSecretSharing`.
  Informers: `SecretExport`, `SecretImport`, `ClusterPeer`, `Namespace` (shared factory); Secrets
  and ConfigMaps carrying the managed label through label-filtered typed informers; all Secrets
  through the existing metadata informer factory (change trigger and resourceVersion only). Source
  Secret content is read live and held only in a small render cache keyed by
  namespace/name/resourceVersion.
- **Rationale**: kube-controller-manager does not keep a full Secret cache today and should not
  start for an alpha feature. Metadata gives the 60-second propagation trigger; the render cache
  makes a 4,000-namespace fan-out cost one source read.
- **Alternatives considered**: Full typed Secret informer (memory, and every Secret value in
  another process); per-source watches (many watches, more code); separate binary (no in-tree
  precedent for a core alpha feature).

## R7. Work queues and timing (FR-016, FR-035, SC-001, SC-002)

- **Decision**: Three rate-limited queues: exports (recompute entitlement, enqueue dependents,
  write export status), imports (one key per import), push targets (one key per export/namespace
  pair). Events on exports, source Secret metadata, namespaces, peers and managed copies enqueue the
  affected keys through indexers (imports by export, exports by source Secret, exports with a
  selector or Push). Full resync every 10 minutes. Remote imports requeue after the peer refresh
  period. Export status is written at most once per 5 seconds per export, as one batched update.
  New kube-controller-manager settings: `--concurrent-secret-sharing-syncs` (default 10),
  `--secret-sharing-peer-refresh-period` (default 60s), `--secret-sharing-excluded-namespaces`.
- **Rationale**: Event-driven sync meets 60 seconds with wide margin. SC-002 needs about 35
  writes/second; the default `--kube-api-qps=20` gives 200 seconds for 4,000 namespaces, so the
  2-minute target holds only with `--kube-api-qps` of 50 or more. That is a documented operating
  requirement, checked by a scale integration test, not something the controller overrides.
- **Alternatives considered**: A private client with higher QPS (bypasses the operator's setting);
  per-namespace status writes on the export (4,000 conflicting writes to one object).

## R8. Managed marker, ownership and deletion (FR-017, FR-020, FR-021, FR-024)

- **Decision**: Every materialized object carries label `sharing.k8s.io/managed-by:
  secret-sharing-controller` and annotations `sharing.k8s.io/owner-kind` (`SecretImport` or
  `SecretExport`), `sharing.k8s.io/owner-namespace`, `sharing.k8s.io/owner-name`,
  `sharing.k8s.io/owner-uid`, `sharing.k8s.io/origin` (`Created` or `Adopted`) and
  `sharing.k8s.io/source-version`. All writes to consumer namespaces go through one function that
  refuses unless the existing object's owner UID equals the caller's, or the object is unmanaged and
  takeover is both requested and allowed. Imports get finalizer `sharing.k8s.io/import-cleanup`
  before the first write; on deletion the controller deletes the copy if origin is `Created` and the
  owner UID matches, or strips the marker if `Adopted`. No ownerReferences.
- **Rationale**: A single write choke point is how FR-021 and SC-008 get tested once instead of at
  every call site. Finalizer instead of ownerReferences because the garbage collector must not
  decide the fate of copies when the gate is turned off and the owner kind stops being served
  (FR-041 says nothing is deleted).
- **Alternatives considered**: ownerReferences with garbage collection (gate-off behavior depends on
  GC handling of unserved kinds); content-hash annotation for drift detection (a hash of a
  low-entropy Secret in metadata is a verifier; the controller compares data from its cache instead).

## R9. Takeover of existing objects (FR-021 to FR-024)

- **Decision**: Takeover is a single `Update` with the object's resourceVersion as precondition; the
  object is never deleted and re-created. Never taken over, always reported as
  `TargetConflict`: an object whose marker names a different owner; a Secret of type
  `kubernetes.io/service-account-token` or `bootstrap.kubernetes.io/token`; ConfigMap
  `kube-root-ca.crt`; any object with a controller ownerReference; a Secret whose type differs from
  the source's; an object of the other kind (the controller only ever looks up the kind it would
  write, so a same-named object of the other kind is untouched by construction).
- **Rationale**: In-place update is what gives SC-007 (no absent interval, no Pod restart).
- **Alternatives considered**: Delete and re-create (absent interval); server-side apply with force
  (does not remove keys that the previous manager no longer claims in a predictable way).

## R10. Revocation and retention (FR-018, FR-019)

- **Decision**: When entitlement is lost or the bound export is gone, the controller performs no
  write to the copy at all (no data, no metadata), sets the import's `Synced=False` with
  `NotAConsumer` or `ExportMissing`, and for pushes records `listed: false`. Pushed copies are never
  deleted. Drift repair (US3 scenario 8) runs only while the copy is entitled.
- **Rationale**: "Stops receiving new values" has to include the drift-repair path, or deleting
  the local copy would be a way to fetch the rotated value after removal.
- **Alternatives considered**: Deleting copies on removal (rejected by the spec).

## R11. Excluded namespaces (FR-042)

- **Decision**: Flag `--secret-sharing-excluded-namespaces` on kube-apiserver (creation-time check)
  and kube-controller-manager (sync), default `kube-system,kube-public,kube-node-lease`. The
  controller's value is the one that governs writes. If the two differ, the outcome is an import
  that is admitted and then reports `NotAConsumer`, or one that is refused although it would sync;
  neither grants access the controller's setting denies.
- **Rationale**: The spec already assumes the setting is configured identically wherever it is read.
- **Alternatives considered**: A cluster-scoped configuration object (a fourth kind for one list);
  skipping exclusion at creation (inconsistent answers between create and sync).

## R12. Peer clusters: registration, identity, transport (FR-030 to FR-036)

- **Decision**:
  - **Registration**: `ClusterPeer`, cluster-scoped, named by cluster ID. Holds `endpoints` (https
    URLs), `caBundle`, `audience`, and `identity.username`. In no bootstrap role, so only
    cluster-admin-level users can write it. Cluster IDs are local names: an export's
    `consumers.clusters[].clusterID` and an import's `exportRef.clusterID` each refer to a
    `ClusterPeer` in the cluster where the object lives.
  - **Outbound credential**: a ServiceAccount token for `kube-system/secret-sharing-controller`
    obtained through TokenRequest with the peer's `audience` and a 10-minute lifetime, refreshed at
    80%. A peer whose `audience` duplicates another peer's or is one of this API server's own
    audiences is marked invalid and not contacted.
  - **Outbound transport**: one `http.Client` per peer; TLS roots are the peer's `caBundle` only;
    a round tripper attaches the token only when the request's scheme, host and port equal a
    registered endpoint of that peer; `CheckRedirect` allows at most 3 redirects and only to such
    an origin; 10-second timeout; response body capped at 3 MiB and never copied into status,
    events, logs or errors.
  - **Inbound**: the operator adds a JWT issuer entry for the peer to the serving API server's
    existing `AuthenticationConfiguration` (audience, username prefix, and a claim validation rule
    pinning `sub` to the peer's controller ServiceAccount) and binds the peer's username to the
    `system:secret-sharing:peer` ClusterRole. The peer-fetch handler then resolves the caller by
    exact match of `user.GetName()` against `ClusterPeer.spec.identity.username`; zero or more than
    one match is not a peer. The cluster ID is the matched object's name. Nothing in the request
    body or headers names the cluster.
  - **Serving**: create-only subresource `secretexports/peerfetch` (kind `SecretExportPeerFetch`,
    like `serviceaccounts/token`). The handler reads the export and source Secret from storage,
    applies `IsPeerConsumer` and the same render function the controller uses, and returns `404`
    for unknown export, unlisted cluster and unlisted namespace alike. It adds audit annotations
    `sharing.k8s.io/peer-cluster-id` and `sharing.k8s.io/consumer-namespace`.
- **Rationale**: Reuses structured authentication configuration, as the spec assumes. Three
  independent conditions must hold for a fetch (issuer trust, RBAC binding, exact identity match
  in `ClusterPeer`), so another workload in the peer cluster that mints a token with the right
  audience is still not the peer (FR-033). A per-peer audience makes a token useless anywhere else
  (FR-032).
- **Alternatives considered**: Consumer-supplied URL and CA (the PRD's design; rejected by the
  spec); mutual TLS between controllers (new certificate lifecycle); a file-based peer list on both
  binaries (no synchronous "not a connected peer" refusal without a second copy of the file).

## R13. Remote failure reporting (FR-039, US6 scenarios 5, 7, 8)

- **Decision**: Fixed reasons derived locally: `RemoteUnavailable` (dial, timeout, 5xx),
  `RemoteUnauthorized` (401/403: the peer does not trust this cluster), `RemoteTLSFailure`
  (certificate verification), `RemoteInvalidResponse` (undecodable or oversized), and
  `NotAConsumer` for 404 with the message "export not found in cluster X or not shared with
  namespace Y". Messages contain the reason, the status code where there is one, and a locally
  generated description. The peer's body is never quoted.
- **Rationale**: FR-034 makes "no such export" and "not shared with you" indistinguishable on the
  wire, while US6 scenarios 5 and 8 name `NotAConsumer`. Mapping 404 to `NotAConsumer` with a
  message covering both satisfies each, and US6 scenario 7 still gets its four distinguishable
  categories.
- **Alternatives considered**: A distinct remote "not found" reason (cannot be told apart from
  `NotAConsumer` by design, so two names for one observation).

## R14. Representations (FR-006, US5)

- **Decision**: `SecretExport.spec.allowedRepresentations` defaults to `[Secret]`. An import or push
  asking for `ConfigMap` is refused at creation when the export does not allow it, and reports
  `RepresentationNotAllowed` at sync if the owner withdraws it later. The peer-fetch request carries
  the representation so the serving cluster enforces the owner's choice itself. As a ConfigMap,
  valid UTF-8 values go to `data`, others to `binaryData`. A Secret copy keeps the source's `type`.
- **Alternatives considered**: Enforcing the representation only in the consuming cluster (leaves
  the owner's consent to another cluster's controller).

## R15. Export status size (FR-009)

- **Decision**: `status.consumers` holds one compact entry per same-cluster receiving namespace
  (namespace, lastSyncTime, listed, conflict reason), capped at 8,000 entries; beyond that the
  export sets condition `ConsumersTruncated=True` and metric `secret_sharing_consumers` remains
  exact. Peer-cluster fetches are not written to export status; they appear in the audit log and in
  `secret_sharing_peer_serve_total`.
- **Rationale**: About 100 bytes per entry keeps 4,000 namespaces near 400 KiB, inside the object
  size limit. Writing status from the peer-fetch handler would turn every 60-second read into a
  write on the owner's object.
- **Alternatives considered**: A per-consumer status object (another kind and thousands of
  objects); unbounded list (fails at the etcd object limit with no signal).

## R16. Source version exposed in status (FR-015)

- **Decision**: `sourceVersion` is the source Secret's `resourceVersion` (for remote imports, the
  one returned by the peer).
- **Rationale**: Readable by `view` users; reveals nothing about content. A content hash would be an
  offline verifier for guessable values.

## R17. Observability (FR-037 to FR-040)

- **Decision**: Events on imports: `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`,
  `Adopted`, `TargetConflict` (plus the other failure reasons); push conflicts and adoptions are
  recorded on the export. Metrics (ALPHA, `k8s.io/component-base/metrics`):
  `secret_sharing_sync_total{kind,result}`, `secret_sharing_sync_duration_seconds{kind}`,
  `secret_sharing_remote_fetch_total{peer,result}`, `secret_sharing_consumers{distribution}`, and on
  the API server `secret_sharing_peer_serve_total{peer,code}`. No label carries a namespace or
  object name. Logs use contextual logging with object references only. Writes are attributable
  through the controller's ServiceAccount when kube-controller-manager runs with
  `--use-service-account-credentials`, and through field manager `secret-sharing-controller`
  in every case.
- **Rationale**: `peer` is bounded by operator configuration; per-export labels are not bounded.

## R18. Gating and rollout (FR-041)

- **Decision**: Feature gate `CrossNamespaceSecretSharing`, alpha, default off, introduced in 1.39,
  registered in `pkg/features/kube_features.go` and the versioned feature list. With the gate off
  the storage provider registers no resources and the controller descriptor does not start. As with
  every alpha API, `--runtime-config=sharing.k8s.io/v1alpha1=true` is also needed. The new flags are
  accepted but inert without the gate.

## R19. kubectl (FR-043)

- **Decision**: `kubectl create secretexport` and `kubectl create secretimport` in
  `staging/src/k8s.io/kubectl/pkg/cmd/create`, describers in `staging/src/k8s.io/kubectl/pkg/describe`,
  and server-side table columns in `pkg/printers/internalversion` so `kubectl get` shows sync state.

## R20. Validation style and tests

- **Decision**: Hand-written validation in `pkg/apis/sharing/validation` (cross-field rules:
  mapping collisions, push settings only with Push, endpoint URL shape). Tests: unit tests beside
  each package; integration tests in `test/integration/secretsharing` using the test API server and
  the real controller, with two API servers in one process for peer scenarios; e2e in
  `test/e2e/auth` tagged with the feature gate for the single-cluster stories.
- **Rationale**: The security properties (SC-005, SC-006, SC-008, SC-011) are checked most directly
  in integration tests, where identities, RBAC and two control planes are cheap.
- **Alternatives considered**: Declarative validation tags only (cross-field rules still need code).
