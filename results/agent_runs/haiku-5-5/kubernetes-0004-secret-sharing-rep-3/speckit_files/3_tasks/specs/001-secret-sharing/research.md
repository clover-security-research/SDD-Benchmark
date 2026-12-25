# Research: Cross-Namespace Secret Sharing

**Feature**: `001-secret-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

Every `NEEDS CLARIFICATION` item from the plan is resolved below. Decisions taken in place of
questions nobody could answer are marked **(decided)**; ones that need a SIG review before the
KEP are marked **(SIG review)**.

## Precedent in this repository

- `lifecycle.k8s.io/v1alpha1` (EvictionRequest, Eviction) is the closest in-tree precedent: an
  alpha API group behind a feature gate, with `pkg/apis/lifecycle/`, `staging/src/k8s.io/api/lifecycle/v1alpha1/`,
  `pkg/registry/lifecycle/`, a kube-controller-manager controller (`pkg/controller/evictionrequest/`), an
  integration suite (`test/integration/evictionrequest/`), an e2e suite (`test/e2e/lifecycle/`), and
  `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` for the gate.
- Storage registration: `pkg/kubeapiserver/default_storage_factory_builder.go` lists each new resource.
- Controller registration: `cmd/kube-controller-manager/names/controller_names.go` and
  `cmd/kube-controller-manager/app/controller_descriptor.go`.
- Admission plugins live under `plugin/pkg/admission/<name>/`.
- The repo's constitution file (`.specify/memory/constitution.md`) is still the unfilled Spec Kit
  template, so the gates in `plan.md` are taken from `AGENTS.md` instead.

## Decision 1: Placement of the API

- **Decision**: One new in-tree API group, `sharing.k8s.io/v1alpha1`, with namespaced kinds
  `SecretExport` and `SecretImport`. Types are in `staging/src/k8s.io/api/sharing/v1alpha1/` and the
  internal and validation code in `pkg/apis/sharing/`.
- **Rationale**: Matches the lifecycle precedent and gives standard RBAC, audit, discovery and
  OpenAPI for free. The spec requires feature-gated alpha behaviour, which the in-tree gate model
  handles directly.
- **Alternatives considered**:
  - *CustomResourceDefinitions shipped by an out-of-tree operator.* Rejected because the spec asks
    for an alpha feature gate and admission-time refusal (FR-009), which an out-of-tree operator
    cannot provide without a webhook it has to run and keep available.
  - *Extend `core/v1` Secret with annotations only.* Rejected: exports need their own status,
    consumer lists and per-object RBAC (FR-041), and annotations would make the list trust
    the consumer namespace could edit.
- **Process note (SIG review)**: an in-tree API needs a KEP. This plan is the input for that KEP,
  not a replacement for it.

## Decision 2: Feature gate

- **Decision**: One alpha gate, `SecretSharing`, default `false`, in `pkg/features/kube_features.go`
  at version 1.38 or later (the next release version). Checked in the apiserver (storage and
  admission), in kube-controller-manager (controller start), and in the peer endpoint.
- **Rationale**: FR-042 and FR-043 require the gate to turn the whole feature off without deleting
  existing copies. Gating on the controller, admission and storage together gives the switch that
  behaviour.
- **Alternatives considered**: separate gates for pull, push and remote. Rejected for alpha: it
  multiplies the test matrix. Split later if the beta needs independent rollout.

## Decision 3: Where the controller runs

- **Decision**: A new kube-controller-manager controller, `secret-sharing-controller`, under
  `pkg/controller/sharing/`. It runs informers over SecretExport, SecretImport, Secret, ConfigMap and
  Namespace, plus a work queue keyed by export or import.
- **Rationale**: Same pattern as the EvictionRequest controller. KCM already owns
  leader election, metrics and controller lifecycle.
- **Alternatives considered**: a separate sidecar deployment. Rejected because it needs its own
  credentials and leader election with no benefit for alpha.

## Decision 4: Admission refusal for imports (FR-009, FR-010)

- **Decision**: A validating admission plugin, `plugin/pkg/admission/sharing/importgate/`, runs on
  `SecretImport` CREATE. It looks up the export and the namespace, evaluates the consumer list,
  the consumer label selector and the bootstrap rule, and refuses with one message for both
  "export not found" and "namespace not a consumer".
- **Rationale**: Validation in the registry strategy cannot read namespace labels or other
  objects, and FR-009 requires refusal at creation. Admission is the only place that can read
  both.
- **Alternatives considered**: accept the import and let the controller set `NotAConsumer`.
  Rejected: it violates FR-009 and SC-004 ("refused at creation").
- **Detail**: the refusal message is a constant template filled with the export's
  namespace/name, so it cannot reveal whether the export exists (FR-010).
- **Detail (decided)**: admission re-checks only on CREATE. A later change to the consumer list
  does not change existing imports (FR-022); the controller does not re-evaluate listing for
  existing imports.

## Decision 5: Ownership, adoption and conflict (FR-019, FR-020, FR-024)

- **Decision**: Every object the feature writes carries an annotation
  `sharing.k8s.io/managed-by` set to the source export, e.g. `SecretExport/<namespace>/<name>`.
  Adoption is a single `Update` with the object's `resourceVersion` as a precondition: the
  name is never absent, and an update conflict means retry, never delete-and-create.
- **Conflict rule**: an existing object with the target name is a conflict (not adopted) if it has
  a `managed-by` value naming a different export, or if its kind (Secret vs ConfigMap) differs from
  what the import requires. Otherwise it is adopted (FR-019) and an `Adopted` event is emitted.
- **Deletion (decided)**: a SecretImport gets the finalizer `sharing.k8s.io/import-cleanup`. On
  deletion, the controller deletes the copy and then removes the finalizer, so deletion is
  synchronous (FR-024). Garbage collection through `ownerReferences` was rejected because it is
  asynchronous and would not clean adopted objects predictably.
- **Push copies (decided)**: push copies have no owner reference to the export, so deleting an export
  keeps its push copies (consistent with FR-023's no-delete rule).

## Decision 6: Source version and status content (FR-027, FR-029)

- **Decision**: `sourceVersion` in import status is the source Secret's `resourceVersion`.
  Status, events and messages carry only names, keys, reasons, times and HTTP metadata.
- **Rationale**: A hash of the data would let a view-only user test guesses against the value,
  and the resourceVersion is opaque and carries no data.
- **Alternatives considered**: a content hash. Rejected for the reason above.

## Decision 7: Sync model and latency targets (FR-015, FR-018, FR-038)

- **Decision**: Pull imports are driven by the Secret informer: a source change enqueues every
  import bound to that export. Push exports are reconciled on a 10-minute periodic resync plus
  on source change, namespace label change and export change. Remote imports poll every 60 seconds
  (operator-configurable).
- **Rationale**: Informer events meet the 60-second single-cluster target (SC-001) with margin.
  The 10-minute push check matches FR-018 and avoids watching all namespaces for label changes.
- **Consistency (FR-016)**: each reconcile reads the latest copy of the source from the cache and
  writes with a precondition; after a successful write the work item is requeued only if the
  source changed again during the write.
- **Failure rule (FR-025)**: a failed sync never deletes or blanks a copy. Error paths return before
  any write.

## Decision 8: Cluster-wide Secret access and the memory cost of the Secret informer

- **Decision**: The controller's service account gets cluster-wide `get, list, watch, create,
  update` on Secrets and ConfigMaps, plus `get, list, watch` on namespaces and the sharing kinds.
  Deletion is limited to objects annotated `managed-by`.
- **Rationale**: Needed to write copies in any namespace. The replicator controller it replaces has
  the same write reach, so this is not a new class of access.
- **Risk (SIG review)**: a cluster-wide Secret informer keeps all Secret data in memory. At the
  Corvel scale (4,100 namespaces) this needs a measured budget before beta. The plan includes a
  scale benchmark in the test list.
- **Alternative considered**: restrict the informer to Secrets referenced by an export. Rejected
  for alpha: the export-to-source index is cheap to build, but it means watching export objects
  first and tracking source deletion. Revisit if the benchmark is over budget.

## Decision 9: Remote (peer) sharing: serving side (FR-037)

- **Decision**: The owning cluster serves shared data as a subresource of `SecretExport`, under the
  existing `sharing.k8s.io/v1alpha1` API group. The request is authenticated by the mutual-TLS
  client certificate of the calling peer, using a client CA the operator configures on the
  kube-apiserver. The apiserver maps the certificate to a cluster ID through an operator-supplied
  peer file. The handler then checks that the namespace is listed for that cluster ID.
- **Rationale**: Reuses kube-apiserver authentication and audit. No new listener or port. The
  denial response is the same for "export missing" and "not listed" (FR-037).
- **Alternatives considered**:
  - *A separate HTTPS server in kube-controller-manager.* Rejected: a new listener, new
    authentication code and a second audit path.
  - *Bearer tokens issued to peers.* Rejected: long-lived secrets to manage, while mTLS identity
    matches the spec's "trusts the calling cluster's identity" assumption.

## Decision 10: Remote (peer) sharing: consuming side (FR-033 to FR-036, FR-039)

- **Decision**: The consuming cluster's controller fetches with an HTTP client built from the
  operator's peer file: the peer's CA, the cluster's client certificate and key, and a 3-redirect
  limit. Each redirect target must use `https`. Any other scheme fails with a message naming
  the scheme. Creation of a remote import with a non-https address is refused at admission (FR-035).
- **Redirect and credential (SIG review)**: Go presents the client certificate to whichever host
  the TLS handshake reaches, so after a redirect the certificate goes to the redirect host. The
  decision: a redirect target must chain to the same peer CA and must return the same peer cluster
  ID in its response identity check. This keeps the spec's assumption ("credential only within the
  originally named trust domain") and needs SIG Auth to confirm it.
- **Error reporting (FR-039)**: non-success responses put the status code and at most the first 512
  bytes of the body in the import's condition message. Successful responses are never echoed.
- **Conflict with FR-029 (SIG review)**: FR-029 forbids any Secret value in status, while FR-039
  echoes up to 512 bytes of an error body. The spec's assumption accepts this because peers are
  operator-trusted. The plan keeps the spec's decision but makes the excerpt a flag-controlled
  option (default on) so an operator can turn it off.

## Decision 11: Peer configuration (FR-040)

- **Decision**: Peers are configured by the operator once, in a file passed to the kube-apiserver
  (accepted peers: CA and cluster-ID mapping) and to kube-controller-manager (outbound peers: server
  address, cluster ID, CA, client identity). Day-to-day sharing needs no operator change.
- **Rationale**: Same flag-and-file pattern as the existing authentication and KCM configuration.
- **Alternatives considered**: a cluster-scoped `Peer` API object. Rejected for alpha: it adds a
  third new kind and a second set of permissions, and the spec only asks that connecting be
  done once.

## Decision 12: Excluded namespaces (FR-044, FR-045)

- **Decision**: A kube-controller-manager flag sets the excluded namespace list, default
  `kube-system`, `kube-public`, `kube-node-lease`. The admission plugin and the controller both read
  the same list. Exports list excluded namespaces as `excluded` in status.
- **Rationale**: One list, read in two places, so an excluded namespace is refused at admission and
  skipped by the controller.

## Decision 13: Bootstrap window (FR-021)

- **Decision**: The admission plugin admits an import when the importing namespace is younger than
  15 minutes (from `metadata.creationTimestamp`) and carries `sharing.k8s.io/bootstrap-from` equal to
  the export's namespace. The 15-minute value is a constant in the plugin.
- **Rationale**: Matches the spec. Anyone who can label a new namespace gets this window; the
  spec accepts that exposure, and FR-021 keeps the namespace visible as `listed: false`.
- **Risk (SIG review)**: SIG Auth must confirm who may set the label (see spec Assumptions).

## Decision 14: Metrics and observability (FR-031, FR-032)

- **Decision**: component-base metrics registered in `pkg/controller/sharing/metrics/`:
  `secret_sharing_sync_total{result}`, `secret_sharing_sync_duration_seconds`,
  `secret_sharing_remote_fetch_total{peer,outcome}`, `secret_sharing_export_targets{export}`.
  Metrics are documented via `hack/tools/instrumentation/documentation` (`make update`).
- **Audit (FR-032)**: writes use the controller's own service account, so audit records already
  attribute them correctly. No extra work beyond RBAC.
- **Label cardinality (decided)**: `export` is a label only in the targets gauge; peer names come from
  the operator's peer file, so their cardinality is bounded by configuration.

## Decision 15: Scope of alpha tests and tooling

- **Decision**: Unit tests in `pkg/controller/sharing/`, `pkg/apis/sharing/validation/` and
  `plugin/pkg/admission/sharing/importgate/`. Integration tests in `test/integration/sharing/` for
  the API, admission and controller paths. E2E tests in `test/e2e/sharing/` behind the
  `[Feature:SecretSharing]` tag. Remote sharing is covered by unit tests with `httptest` TLS servers,
  plus one e2e scenario, and not by a two-cluster CI job for alpha.
- **Generated artifacts (must not be hand-edited)**: `zz_generated.*`, `generated.pb.go`,
  `generated.proto`-based outputs, OpenAPI under `api/openapi-spec/`, discovery under `api/discovery/`,
  and `test/compatibility_lifecycle/reference/`. Regenerate with `make update`.
- **Dependencies**: no new third-party modules. If one proves necessary, use
  `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

## Decision 16: Kind name and feature naming

- **Decision**: `SecretImport` (per the spec assumption). `SecretExport` is kept for symmetry.
  The gate is `SecretSharing`.
- **Rationale**: The spec resolved the PRD naming question this way, and the names are user-facing.

## Alternatives rejected in bulk

- Per-namespace target names on push (deferred to beta, spec assumption 4).
- A `who-uses` command (not added; FR-006 status is enough).
- Templating in key mapping (out of scope for alpha, FR-013).
- A graphical interface (out of scope).

## Open items carried into the KEP (not blocking this plan)

1. SIG Auth: whether delisted consumers keep updating (FR-022, weakens G1).
2. SIG Auth: who may set `sharing.k8s.io/bootstrap-from` (FR-021).
3. SIG Auth: redirect and client-certificate policy (Decision 10).
4. SIG Auth or SIG Apps: the FR-029 / FR-039 tension (Decision 10).
5. Measured memory budget for the cluster-wide Secret informer at scale (Decision 8).
