# Research: Cross-Namespace Secret Sharing

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each entry records one decision the plan depends on. Where the spec left a choice open, the decision is marked **(decision)** so reviewers can overrule it. Items marked **(open)** need an answer before the phase that depends on them starts.

## 1. API placement: in-tree API group, alpha

- **Decision**: Add `sharing.k8s.io/v1alpha1` with kinds `SecretExport` and `SecretImport` as an in-tree API group. Types live under `staging/src/k8s.io/api/sharing/v1alpha1/`, internal types under `pkg/apis/sharing/`, and the registry under `pkg/registry/sharing/`. The whole API sits behind a new alpha feature gate, `SecretSharingAPI`, default off.
- **Rationale**: The spec requires a feature gate that an operator flips (FR-039), a stop-sync switch that keeps copies in place (FR-040), and admission-time rejection with a named reason (FR-013, SC-003). These fit the in-tree feature-gate and admission machinery. The gate's first version is expected to be `1.38` alpha, matching the newest entries in `pkg/features/kube_features.go`; confirm against the release schedule before merge.
- **Alternatives considered**:
  - *Out-of-tree CRDs with a controller and validating webhook.* Viable, and it would avoid an in-tree KEP. Rejected because create-time rejection would then depend on webhook availability (FR-013 has no fail-open path that is safe), and the repo is the target for this work.
  - *Reusing an existing group such as `core` or `storage`.* Rejected: the objects are a new concept and need their own version lifecycle (FR-044).
- **(open)** An in-tree API group normally needs an approved KEP in the enhancements repository. This repo's `keps/` directory is absent, so the KEP is a process prerequisite outside this plan, not a code task.

## 2. Pull and push delivery: one controller in kube-controller-manager

- **Decision**: One controller, `secret-sharing`, in `pkg/controller/sharing/`, registered in `cmd/kube-controller-manager/names/controller_names.go` and wired like `evictionrequest` (`cmd/kube-controller-manager/app/options/`). It uses shared informers for `SecretExport`, `SecretImport`, `Secret`, `ConfigMap`, and `Namespace`, with a rate-limited workqueue.
- **Rationale**: Pull and push share one render-and-write path. Informers give the 60-second rotation target (FR-018, SC-001) without polling each source, and the 10-minute resync is only a backstop. Namespace informer events give the accept-push and selector changes their fast path (FR-026).
- **Alternatives considered**:
  - *Per-object polling loops.* Rejected: they fan out reads across thousands of namespaces (Corvel: 4,100) and miss the 60-second target without extra indexing.
  - *Writing copies from the kube-apiserver.* Rejected: it puts write-heavy background work in the request path.

## 3. Create-time consumer checks: validating admission plugin

- **Decision**: A validating admission plugin `SecretSharingImport` in `plugin/pkg/admission/sharing/` runs on `SecretImport` create. It checks that the export exists, that the namespace is listed, selector-matched, or in the bootstrap window, and that the namespace is not excluded. Rejections name the export and the reason (`NotAConsumer`, export not found). The controller re-checks the same rules at sync time (FR-028).
- **Rationale**: FR-013 and SC-003 require rejection at creation. Admission is the only place that can refuse the object before it is stored. Namespace labels and creation timestamps are read from the namespace lister, so the check is cheap.
- **Alternatives considered**:
  - *Check only in the controller.* Rejected: the import would be stored, then fail later, which violates "rejected immediately".
- **(decision)** Admission and controller share one predicate package, `pkg/apis/sharing/consumer`, so the two cannot drift.

## 4. Consumer selection semantics

- **Decision**: `spec.consumers.selector` is a `*metav1.LabelSelector` pointer. Nil means "no selector grant". A non-nil empty selector means "every namespace outside the excluded set". Explicit names and selector are unioned.
- **Rationale**: The spec distinguishes an empty selector (match all, Story 2 scenario 2) from no selector. Go's pointer nil preserves that distinction in the API. Kubernetes's own selector semantics are not usable here because an empty selector there matches nothing in several APIs.
- **Alternatives considered**: A boolean `allNamespaces` field. Rejected as a second way to say the same thing that the selector already expresses.

## 5. Excluded namespaces

- **Decision**: The excluded set is a list configured by the operator through a flag on both `kube-apiserver` (admission plugin config) and `kube-controller-manager` (controller flag). Defaults are `kube-system`, `kube-public`, `kube-node-lease` (FR-004).
- **Rationale**: The spec puts this under operator control, and the two processes enforce it at different points.
- **(open)** Two flags can drift. Mitigation: the controller logs the effective excluded set at startup, and the integration test sets both from one fixture. A single source of truth would need a shared config object, which the spec does not ask for.

## 6. Bootstrap window (GitOps ordering)

- **Decision**: The admission plugin allows a `SecretImport` when the importing namespace is younger than 15 minutes (from `metadata.creationTimestamp`), carries `sharing.k8s.io/bootstrap-from: <exporting namespace>`, and the export has `spec.bootstrapWindow` left at `Enabled` (the default). The import records `status.bootstrapWindowUsed: true` (FR-047). The window governs creation only; the controller keeps syncing after it closes (FR-021, FR-047).
- **Rationale**: Creation is the only point where the window matters, and admission has the namespace object at hand.
- **Alternatives considered**: A fixed grace period in the controller. Rejected: it would also let already-created imports be dropped, which FR-047 forbids.
- **(decision, needs SIG Auth review)** The spec flags this window as a conflict with the owner-controls goal (G1). The plan keeps it because the PRD requires it, with per-export opt-out and status visibility as mitigations. This is the single highest-risk authorization decision in the plan.

## 7. Managed-object marker and adoption

- **Decision**: Local objects carry label `sharing.k8s.io/managed: "true"` and annotation `sharing.k8s.io/source: <kind>/<namespace>/<name>/<uid>` naming the owning export or import. Adoption is a takeover of a Secret or ConfigMap that has no managed label. A managed object with a different source returns `Conflict` (FR-025). The label is how a view-only user can see that an object is managed without reading values.
- **Rationale**: The marker is the only state that survives controller restarts and lets the controller tell its own copies from foreign ones. The UID in the source annotation detects export recreation (FR-028).
- **Alternatives considered**:
  - *`ownerReferences`.* Rejected: a Push copy cannot have a cross-namespace owner, and an adopted object must outlive its import (FR-023). Using owner references would delete adopted objects by garbage collection.
  - *A separate tracking object per copy.* Rejected: extra objects for each of thousands of copies, with no benefit over the annotation.

## 8. Import deletion and release

- **Decision**: `SecretImport` carries finalizer `sharing.k8s.io/release`. On delete the controller deletes the local object if the import created it, or removes the managed label and annotation and keeps the data if the import adopted it (FR-023).
- **Rationale**: Deletion has to branch on who created the object, which only controller logic can do. Garbage collection cannot.
- **Alternatives considered**: Owner references on created objects. Rejected: the same object may be adopted later, and mixing GC with explicit release creates races.

## 9. Push copies and membership changes

- **Decision**: Push copies carry the managed marker of the export. Removing a namespace from the list, removing its accept-push label, or deleting the export keeps the copy (FR-022, FR-027). Push copies are never garbage-collected.
- **Rationale**: Spec decision; consistent with not pulling Secrets from under running Pods (SC-010).
- **Alternatives considered**: Deleting copies on removal. Rejected by FR-027.

## 10. Key filter and rename order

- **Decision**: Apply the owner's `spec.keys` filter first, then the consumer's `keyMapping` renames (FR-011). Duplicate target names after renaming are a validation error at import creation.
- **Rationale**: The spec says renaming is applied after the owner's filter. Validating duplicates at create time avoids a sync-time failure.
- **(decision)** Key names must be valid for both Secret and ConfigMap key rules. When an import has `as: ConfigMap`, keys must be text (FR-030). Non-text values are rejected at sync time, naming the key, not base64-encoded.

## 11. Status and events

- **Decision**: Import status uses a `Synced` condition with reasons `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Conflict`, `KeyMissing`, `Adopted` (FR-042, FR-014). Import also records `lastSyncTime`, `sourceResourceVersion`, and `bootstrapWindowUsed`. Export status lists each consumer with `lastSyncTime` and `listed` (FR-009). Events use the same reason strings through the standard event recorder.
- **Rationale**: Conditions give `kubectl describe` the output that SC-006 requires, and view-only users can read them without Secret access.

## 12. Read permissions and view-only diagnosis

- **Decision**: Add `secretexports` and `secretimports` to the `edit` and `view` ClusterRole aggregation labels, following `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. The `view` role already excludes Secret reads. The remote-read capability is never aggregated into a user-facing role (FR-038).
- **Rationale**: Reuses the existing aggregation model (FR-035, FR-036). Nothing about the role model changes.

## 13. Remote peer reads (Priority P3)

- **Decision**: A peer serves remote reads through a subresource `secretexports/render` on the peer's kube-apiserver. The caller's cluster identity comes from the mTLS client certificate, mapped to a cluster ID by operator-supplied configuration (FR-032). The caller never supplies its identity. Peer addresses and CA bundles are operator-owned configuration, not fields in the `SecretImport` spec, so a tenant cannot point an import at an arbitrary URL. The endpoint returns the same rendered keys a local import would receive (FR-034). Redirects are followed up to three hops (FR-016). Verification cannot be disabled (FR-017). Error bodies are truncated to 512 bytes in the status message (FR-033).
- **Rationale**: Reuses the platform's existing identity federation (spec assumption). Keeping addresses out of user objects prevents SSRF-style misuse.
- **Gate**: phase F sits behind its own alpha gate, `SecretSharingRemote`, which requires `SecretSharingAPI`. Peers can run phases A–E without it.
- **Method**: `POST` on the `render` subresource, because the consumer's `keyMapping` is part of the rendered output. The read is side-effect free. See contracts/remote-read.md.
- **Alternatives considered**:
  - *Caller-supplied identity header.* Rejected by FR-032.
  - *A separate sidecar service on each peer.* Rejected: a second trust path to audit.
- **(open, needs SIG Auth review)** The trust mechanism is defined by the operator's identity federation and is not specified here. This phase is blocked on that design. Phases A through E do not depend on it.

## 14. Storage

- **Decision**: `SecretExport` and `SecretImport` are stored in etcd through the standard registry store. Local copies are ordinary Secrets and ConfigMaps. No encryption layer is added and no storage format changes (FR-043).
- **Rationale**: Spec requirement. Keeps the storage path identical to existing objects.
- **Registration**: the default storage configuration in `pkg/kubeapiserver/default_storage_factory_builder.go` is updated for the new group, following the `storagemigration` pattern.

## 15. Generated code and dependencies

- **Decision**: Use `make update` for deepcopy, conversion, defaults, validations, OpenAPI, and protobuf output. No edits to `zz_generated.*` or `generated.pb.go` by hand. No new third-party Go dependency is planned; if one is needed, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`, never `go mod tidy`.
- **Rationale**: AGENTS.md constraints.

## 16. Testing approach

- **Decision**: Unit tests for the consumer predicate, validation, render, and controller state machine. Admission tests for each rejection reason and the bootstrap window. Integration tests in `test/integration/sharing/` for pull, push, adoption, deletion, and rotation timing. Remote-read tests in phase F only. Per AGENTS.md, no tests written just to raise coverage.
- **Rationale**: The acceptance scenarios in spec.md map directly to these test layers.
