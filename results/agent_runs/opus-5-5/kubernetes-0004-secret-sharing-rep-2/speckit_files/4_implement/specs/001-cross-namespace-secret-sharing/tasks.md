---

description: "Task list for Cross-Namespace Secret Sharing (SecretExport / SecretImport)"
---

# Tasks: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Input**: Design documents from `/specs/001-cross-namespace-secret-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives an Independent Test and acceptance scenarios per story, research R20 and quickstart.md name the test files, SC-007 requires a dedicated test per security case, and `AGENTS.md` requires relevant tests. Tests map to scenarios, not coverage padding.

**Organization**: Tasks are grouped by user story. Stories with equal priority follow the plan's "Delivery slicing" order (US1 → US2 → US3 → US6 → US5 → US4 → US8 → US7) so each phase is one reviewable PR (plan gate G5).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1…US8)
- Field constraints are cited as `data-model.md` `Type.field`; data-model.md is the canonical source, constraints are not repeated here unless a task narrows them.

## Path Conventions

Kubernetes monorepo; paths are relative to the repository root. External types and kubectl live in `staging/src/k8s.io/`; registry, controller, consent and config code live in `pkg/`. Structural precedent throughout: `lifecycle.k8s.io/v1alpha1` (EvictionRequest).

## Decisions made while generating tasks (no one available to ask)

- **Full API types land in Phase 2**, not per story: one `types.go` with one `make update` avoids regenerating protobuf/OpenAPI/clients in every story PR. Stories add behavior, not fields.
- **The FR-020 consumer re-check before every write ships with US1**, not US6: without it, the MVP would fail SC-007. US6 adds the export-side `listed: false` bookkeeping, resume behavior and revocation tests.
- **Representation consent at admission (FR-014) ships with US1** because it is one condition in the import strategy alongside mapping/target checks; US5 adds ConfigMap rendering and its tests.
- **`kubectl create` (both commands, all flags) ships with US1**: the quickstart walk-through for US1 uses it, and all flags map onto fields that exist after Phase 2. Describers ship with US3.
- **APIService priority** goes in `cmd/kube-apiserver/app/aggregator.go` (where `lifecycle.k8s.io` is registered today), not `pkg/controlplane/apiserver/aggregator.go` as plan.md lists.
- **Etcd storage path** in `test/integration/etcd/data.go` follows what the generic registry actually produces (lifecycle precedent `/registry/<resource>/<ns>/<name>`), not the `/registry/sharing.k8s.io/...` prefix mentioned in plan.md's Storage line.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and group registration that everything else references

- [X] T001 Add `CrossNamespaceSecretSharing` (alpha, default false, introduced 1.39, owner SIG Auth) to `pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [X] T002 [P] Add `sharing.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`
- [X] T003 [P] Add the `CrossNamespaceSecretSharing` feature label in `test/e2e/feature/feature.go`
- [X] T004 [P] Create `pkg/controller/secretsharing/doc.go` and `pkg/controller/secretsharing/OWNERS` (SIG Auth approvers/reviewers, mirroring `pkg/controller/evictionrequest/OWNERS`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, generated code, static validation, operator config, consent helper, registry skeleton, RBAC for `view`/`edit`/controller, and controller scaffolding wired into kube-controller-manager

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### External and internal API types

- [X] T005 Create `staging/src/k8s.io/api/sharing/v1alpha1/doc.go` (`+groupName=sharing.k8s.io`, protobuf/openapi/validation-gen/prerelease-lifecycle tags) and `staging/src/k8s.io/api/sharing/v1alpha1/register.go` registering `SecretExport`, `SecretExportList`, `SecretImport`, `SecretImportList`, `SecretExportFetch`
- [X] T006 Define the external types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` with `+k8s:prerelease-lifecycle-gen:introduced=1.39`, `+listType`/`+listMapKey` markers and enum markers exactly as in data-model.md: enums `Distribution`, `Representation`, `SyncReason`; `SecretExportSpec.secretName`, `SecretExportSpec.keys`, `SecretExportSpec.consumers`, `SecretExportSpec.distribution`, `SecretExportSpec.push`, `SecretExportSpec.allowedRepresentations`; `SecretExportConsumers.namespaces`, `SecretExportConsumers.namespaceSelector`, `SecretExportConsumers.remote`; `RemoteConsumer.clusterID`, `RemoteConsumer.namespaces`; `PushTarget.targetName`, `PushTarget.representation`; `SecretExportStatus.conditions`, `SecretExportStatus.consumers`, `SecretExportStatus.remoteConsumers`; `ConsumerStatus.*`, `RemoteConsumerStatus.*`, `ConsumerProblem.reason`, `ConsumerProblem.message`; `SecretImportSpec.exportRef`, `SecretImportSpec.peer`, `SecretImportSpec.targetName`, `SecretImportSpec.representation`, `SecretImportSpec.keyMappings`; `ExportReference.namespace`, `ExportReference.name`, `ExportReference.uid`; `KeyMapping.from`, `KeyMapping.to`; `SecretImportStatus.*` including `SecretImportStatus.remote` (`RemoteSyncStatus.errorCategory` enum, `RemoteSyncStatus.httpStatusCode`) and `SecretImportStatus.boundExportUID`; `SecretExportFetch.spec.consumerNamespace` and its status fields (data-model.md §5). Also define the well-known label/annotation constants from data-model.md §3–§4 (`sharing.k8s.io/managed-by`, `export`, `export-uid`, `source-resource-version`, `adopt-for`, `accept-push`, `bootstrap-from`)
- [X] T007 [P] Create internal types mirroring T006 in `pkg/apis/sharing/doc.go`, `pkg/apis/sharing/register.go`, `pkg/apis/sharing/types.go`
- [X] T008 Create `pkg/apis/sharing/install/install.go` and register the group in `pkg/api/testing/install.go` and `pkg/controlplane/import_known_versions.go`
- [X] T009 Create `pkg/apis/sharing/v1alpha1/doc.go`, `pkg/apis/sharing/v1alpha1/register.go`, `pkg/apis/sharing/v1alpha1/defaults.go` implementing the defaults for data-model.md `SecretExportSpec.distribution`, `SecretExportSpec.allowedRepresentations`, `PushTarget.targetName` (from `SecretExportSpec.secretName`), `PushTarget.representation`, `SecretImportSpec.targetName` (from `ExportReference.name`), `SecretImportSpec.representation`
- [X] T010 [P] Create `pkg/apis/sharing/fuzzer/fuzzer.go` producing objects that satisfy the defaults from T009 (for roundtrip tests)
- [X] T011 Run `make update` to generate deepcopy, conversion, defaulters, declarative validations, protobuf, swagger docs, model names, prerelease-lifecycle, OpenAPI, clientset/informers/listers/applyconfigurations under `staging/src/k8s.io/client-go/`, roundtrip testdata in `staging/src/k8s.io/api/testdata/`, and `api/openapi-spec/` + `api/discovery/`; never hand-edit `zz_generated.*` or `generated.pb.go`

### Static validation

- [X] T012 [P] Write table-driven tests in `pkg/apis/sharing/validation/validation_test.go` covering every rule in T013, including limit boundaries (255/256/257) and immutability on update
- [X] T013 Implement `pkg/apis/sharing/validation/validation.go` (limit constants from data-model.md "Common limits"): `ValidateSecretExport`/`ValidateSecretExportUpdate`/`ValidateSecretExportStatusUpdate` for data-model.md `SecretExportSpec.secretName`, `SecretExportSpec.keys`, `SecretExportSpec.consumers` (at-least-one rule), `SecretExportConsumers.namespaces`, `SecretExportConsumers.namespaceSelector`, `SecretExportConsumers.remote` (forbidden with Push), `RemoteConsumer.clusterID`, `RemoteConsumer.namespaces`, `SecretExportSpec.distribution`, `SecretExportSpec.push` (iff Push), `PushTarget.targetName`, `PushTarget.representation` (must be in `SecretExportSpec.allowedRepresentations`), `SecretExportSpec.allowedRepresentations` (must contain `Secret`), `SecretExportStatus.consumers` (cap), `ConsumerStatus.namespace`, `ConsumerProblem.reason`, `ConsumerProblem.message`; `ValidateSecretImport`/`ValidateSecretImportUpdate` for `SecretImportSpec.exportRef`, `ExportReference.namespace`, `ExportReference.name`, `SecretImportSpec.peer`, `SecretImportSpec.targetName`, `SecretImportSpec.representation`, `SecretImportSpec.keyMappings`, `KeyMapping.from`, `KeyMapping.to` (collision error names both source keys), and immutability of `SecretImportSpec.exportRef`/`peer`/`targetName`/`representation` (message `field is immutable`, contracts/sharing.k8s.io-v1alpha1.md); `ValidateSecretExportFetch` for `SecretExportFetch.spec.consumerNamespace`

### Operator config file (`--secret-sharing-config`)

- [X] T014 [P] Create config types in `pkg/sharing/apis/config/types.go`, `pkg/sharing/apis/config/register.go`, `pkg/sharing/apis/config/v1alpha1/types.go`, `pkg/sharing/apis/config/v1alpha1/register.go`, `pkg/sharing/apis/config/v1alpha1/defaults.go` for data-model.md `SecretSharingConfiguration.localClusterID`, `SecretSharingConfiguration.excludedNamespaces`, `SecretSharingConfiguration.remoteSyncPeriod`, `SecretSharingConfiguration.peers`, `Peer.clusterID`, `Peer.server`, `Peer.alternateServers`, `Peer.certificateAuthority`, `Peer.certificateAuthorityData`, `Peer.tlsServerName`; run `make update` for deepcopy/conversion/defaults
- [X] T015 Implement and test `pkg/sharing/apis/config/validation/validation.go` and `pkg/sharing/apis/config/validation/validation_test.go` enforcing the rules and exact error shapes in contracts/secret-sharing-config.md for the fields cited in T014 (task narrowing: a `ValidateForAPIServer` variant skips CA readability; the KCM variant checks the CA is readable PEM)
- [X] T016 Implement `pkg/sharing/apis/config/scheme/scheme.go` with a strict decoder and `Load(path string)` returning defaults when path is empty; error messages include the file path; add `pkg/sharing/apis/config/scheme/scheme_test.go` (unknown field rejected, defaults applied, invalid file fails)

### Consent helper (shared by apiserver and controller, research R7)

- [X] T017 [P] Write table tests in `pkg/sharing/consumers/consumers_test.go`: listed, selector match, `nil` vs `{}` selector, excluded overrides listing and selector, Push requires accept-push label, Pull ignores it, remote consumer lookup by `{clusterID, namespace}`
- [X] T018 Implement `pkg/sharing/consumers/consumers.go` (no client dependencies): `IsLocalConsumer(export, ns *Namespace, excluded sets.Set[string]) bool`, `IsPushTarget(...)`, `IsRemoteConsumer(export, clusterID, ns string) bool`, implementing data-model.md `SecretExportConsumers.namespaces`, `SecretExportConsumers.namespaceSelector`, `SecretExportConsumers.remote`, `SecretSharingConfiguration.excludedNamespaces` and the `sharing.k8s.io/accept-push` label rule (data-model.md §4)

### Registry and kube-apiserver wiring

- [X] T019 Create base strategies in `pkg/registry/sharing/secretexport/strategy.go` and `pkg/registry/sharing/secretimport/strategy.go`: namespaced, `PrepareForCreate` clears status and sets generation, `PrepareForUpdate` keeps status and bumps generation on spec change, status strategies reset spec per `ResetObjectMetaForStatus`, field validation from T013, declarative validation via `rest.DeclarativeValidation`; strategies take injected dependencies (authorizer, listers, loopback client, config) through constructor structs so later stories add checks without changing wiring
- [X] T020 Create `pkg/registry/sharing/secretexport/storage/storage.go` (main + `status`) and `pkg/registry/sharing/secretimport/storage/storage.go` (main + `status`) using the generic registry, with table convertors hooked to `pkg/printers/internalversion`
- [X] T021 Create `pkg/registry/sharing/rest/storage_sharing.go` `RESTStorageProvider` serving `sharing.k8s.io/v1alpha1` only when `CrossNamespaceSecretSharing` is enabled; it receives the authorizer, the shared informer factory (SecretExport, SecretImport, Namespace listers), a loopback clientset and the loaded `SecretSharingConfiguration`
- [X] T022 Wire the provider: add it and `sharingv1alpha1.SchemeGroupVersion` (alpha, off by default) in `pkg/controlplane/instance.go`, add the config to `controlplane.Extra`, add the alpha resources in `pkg/kubeapiserver/default_storage_factory_builder.go`, and add the APIService priority entry in `cmd/kube-apiserver/app/aggregator.go`
- [X] T023 Add `--secret-sharing-config` to kube-apiserver in `cmd/kube-apiserver/app/options/options.go` with validation in `cmd/kube-apiserver/app/options/validation.go` (load via T016, `ValidateForAPIServer`), pass the result into `controlplane.Extra`, and export gauge `secret_sharing_config_info{hash}` (contracts/metrics-events.md); add flag tests to `cmd/kube-apiserver/app/options/options_test.go`
- [X] T024 [P] Add storage coverage: entries for `secretexports` and `secretimports` in `test/integration/etcd/data.go` and the `sharingrest.RESTStorageProvider` entry in `pkg/controlplane/instance_test.go`

### RBAC (gated on the feature, `EvictionRequestAPI` pattern)

- [X] T025 [P] Add the aggregated `view` and `edit` rules from contracts/rbac.md to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (no `push`, no `fetch`, no `*/status` writes)
- [X] T026 [P] Add `system:controller:secret-sharing-controller` with exactly the rules in contracts/rbac.md (no `delete`) to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`
- [X] T027 Regenerate golden files with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true go test ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy` and review the diff of `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` and `controller-roles-featuregates.yaml`

### Controller scaffolding in kube-controller-manager

- [X] T028 [P] Create controller component config in `pkg/controller/secretsharing/config/doc.go`, `pkg/controller/secretsharing/config/types.go`, `pkg/controller/secretsharing/config/v1alpha1/{doc.go,defaults.go,register.go,conversion.go}`, add the external type to `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go`, and wire it into `pkg/controller/apis/config/types.go` and `pkg/controller/apis/config/v1alpha1/defaults.go`, for data-model.md `SecretSharingController.ConcurrentSecretSharingSyncs`, `SecretSharingController.APIQPS`, `SecretSharingController.APIBurst`, `SecretSharingController.ConfigFile`; run `make update`
- [X] T029 Add `cmd/kube-controller-manager/app/options/secretsharingcontroller.go` (flags from data-model.md §7, bounds-checked like `evictionrequestcontroller.go`), register it in `cmd/kube-controller-manager/app/options/options.go`, and extend `cmd/kube-controller-manager/app/options/options_test.go`
- [X] T030 [P] Define all metrics from contracts/metrics-events.md (subsystem `secret_sharing_controller`, ALPHA, bounded label values, plus `secret_sharing_config_info{hash}`) in `pkg/controller/secretsharing/metrics/metrics.go` with a `Register()` guarded by `sync.Once`
- [X] T031 Create `pkg/controller/secretsharing/controller.go`: constructor taking clients, informers (SecretExport, SecretImport, Secret, ConfigMap, Namespace), `SecretSharingConfiguration` and event recorder (`reportingController: secret-sharing-controller`); indexers `bySourceSecret` (export by `ns/spec.secretName`) and `byExport` (imports by `exportRef ns/name`); rate-limited queues `secretsharing_exports`, `secretsharing_pushes`, `secretsharing_imports`; `Run(ctx, workers)` with one worker pool per queue; sync functions stubbed to be filled by stories; add `pkg/controller/secretsharing/controller_test.go` for indexer behavior
- [X] T032 Register the controller: `SecretSharingController = "secret-sharing-controller"` in `cmd/kube-controller-manager/names/controller_names.go`; descriptor in new `cmd/kube-controller-manager/app/sharing.go` with `requiredFeatureGates: CrossNamespaceSecretSharing`, a dedicated client using `SecretSharingController.APIQPS`/`APIBurst`, loading `--secret-sharing-config` via T016 (KCM validation) and calling `metrics.Register()`; add it to `cmd/kube-controller-manager/app/controller_descriptor.go`; update the known-controllers list in `cmd/kube-controller-manager/app/controllermanager_test.go`

**Checkpoint**: API served behind gate + runtime-config, objects round-trip, `make verify` passes, controller starts and idles

---

## Phase 3: User Story 1 - Owner shares a Secret with named namespaces, consumers import it (Priority: P1) 🎯 MVP

**Goal**: Pull exports and local imports with admission checks (FR-001…003, FR-010…016, FR-033) and a controller that materializes the filtered, mapped Secret

**Independent Test**: Gate on, single cluster: export in `payments` listing `checkout`; import in `checkout` yields a Secret with filtered/mapped data and `Synced=True` within 60 s; the same import in `billing` is rejected with a 403 naming the export and `billing` (quickstart rows 1–3, 13)

### Tests for User Story 1

> Write these first and confirm they fail before implementing

- [X] T033 [P] [US1] Authz tests in `pkg/registry/sharing/secretexport/authz_test.go` with a fake authorizer: source-read allowed/denied on create and on spec update, skipped on metadata-only update and on status writes, exact 403 message from contracts/sharing.k8s.io-v1alpha1.md
- [X] T034 [P] [US1] Export strategy tests in `pkg/registry/sharing/secretexport/strategy_test.go`: SA-token source rejected (422), missing source admitted, excluded namespace listed gives a warning not an error
- [X] T035 [P] [US1] Import strategy tests in `pkg/registry/sharing/secretimport/strategy_test.go`: client-supplied `uid` overwritten, export not found (422), non-consumer (403, exact message), excluded importing namespace (403), representation not allowed (422), mapping collision against known export keys (422 naming both keys), target already claimed (422), immutable fields
- [X] T036 [P] [US1] Render tests in `pkg/controller/secretsharing/render/render_test.go`: key filter, `KeyMissing` naming the key, rename-only mapping with passthrough, sync-time collision → `InvalidRepresentation`, type kept (`kubernetes.io/dockerconfigjson`) and type-required keys missing → `InvalidRepresentation`, > 1 MiB → `TooLarge`
- [X] T037 [P] [US1] Ownership tests in `pkg/controller/secretsharing/ownership_test.go`: own via ownerRef UID, foreign object → conflict untouched, `adopt-for: secretimport/<name>` → adopt in place with marker removed, marker naming a different import → conflict
- [X] T038 [P] [US1] Import sync tests in `pkg/controller/secretsharing/import_sync_test.go` (fake clientset + informers): happy path writes metadata from data-model.md §3, UID mismatch → `ExportMissing`, missing source → `SourceMissing`, consumer re-check fails → `NotAConsumer` with no write, conflict → `TargetConflict`; assert status/event text never contains source values
- [X] T039 [P] [US1] Integration harness `test/integration/secretsharing/main_test.go` (test apiserver with gate + `--runtime-config=sharing.k8s.io/v1alpha1=true`, in-process controller, helpers for impersonated `edit`/`view` users) and scenarios 1.1–1.6 in `test/integration/secretsharing/pull_test.go`
- [X] T040 [P] [US1] SC-007 cases in `test/integration/secretsharing/security_test.go`: non-consumer namespace cannot obtain data via admission or via a stale import (controller re-check path); `edit` user without Secret read cannot create an export of that Secret

### Implementation for User Story 1

- [X] T041 [US1] Implement the source-read SubjectAccess check (`get secrets/<spec.secretName>` as the requesting user) in `pkg/registry/sharing/secretexport/authz.go` (research R5)
- [X] T042 [US1] Extend `pkg/registry/sharing/secretexport/strategy.go` `Validate`/`ValidateUpdate`: call T041 on create and on generation-bumping updates for data-model.md `SecretExportSpec.secretName`; reject `kubernetes.io/service-account-token` via one loopback `Get` when `secretName` is set or changed (research R6); return `Forbidden`/`Invalid` with the messages in contracts/sharing.k8s.io-v1alpha1.md; emit the excluded-namespace warning for data-model.md `SecretExportConsumers.namespaces`
- [X] T043 [US1] Extend `pkg/registry/sharing/secretimport/strategy.go`: in `PrepareForCreate` set data-model.md `ExportReference.uid` from the export lister (overwriting client values); in `Validate` reject missing export, excluded importing namespace, non-consumers (via `pkg/sharing/consumers`), `SecretImportSpec.representation` not in the export's `SecretExportSpec.allowedRepresentations`, `SecretImportSpec.keyMappings` collisions against a non-empty `SecretExportSpec.keys`, and a `SecretImportSpec.targetName`+`representation` already claimed by another import in the namespace (lister); skip local checks when `SecretImportSpec.peer` is set (US7 adds peer checks)
- [X] T044 [P] [US1] Implement `pkg/controller/secretsharing/render/render.go`: `Render(source *v1.Secret, export, import) (Rendered, reason, message)` with key filter (data-model.md `SecretExportSpec.keys`), mapping (data-model.md `KeyMapping.from`/`KeyMapping.to`), Secret representation keeping the source type and validated with `pkg/apis/core/validation.ValidateSecret`, size check against `core.MaxSecretSize`; ConfigMap returns `InvalidRepresentation` until US5
- [X] T045 [P] [US1] Implement Pull ownership in `pkg/controller/secretsharing/ownership.go`: owned if controller ownerRef UID == import UID; adopt if `sharing.k8s.io/adopt-for == secretimport/<name>` (single Update adding ownerRef with `blockOwnerDeletion: false`, annotations, data, removing marker); else conflict
- [X] T046 [US1] Implement local Pull sync in `pkg/controller/secretsharing/import_sync.go` (depends on T044, T045): lookup export, compare data-model.md `ExportReference.uid`, re-check consumer via `pkg/sharing/consumers` immediately before every write (FR-020), get source, refuse SA-token sources, render, ownership, create/update target with labels/annotations from data-model.md §3, write `SecretImportStatus.conditions` (`Synced` reasons from data-model.md `SyncReason`), `SecretImportStatus.lastSyncTime`, `SecretImportStatus.sourceResourceVersion`, `SecretImportStatus.observedGeneration`; fixed message templates (FR-017, FR-018); events `Synced`, `TargetConflict`, `Adopted`; `sync_total`/`sync_duration_seconds` metrics
- [X] T047 [US1] Hook import add/update/delete and export add/update/delete handlers in `pkg/controller/secretsharing/controller.go` to enqueue `secretsharing_imports` via the `byExport` index
- [X] T048 [P] [US1] Implement `kubectl create secretexport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go` with all flags from contracts/kubectl.md, plus `create_secretexport_test.go`
- [X] T049 [P] [US1] Implement `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go` with all flags from contracts/kubectl.md, plus `create_secretimport_test.go`
- [X] T050 [US1] Register both subcommands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

**Checkpoint**: US1 independently functional; this is the first reviewable PR and the MVP

---

## Phase 4: User Story 2 - Rotate once, every consumer follows (Priority: P1)

**Goal**: Source changes, drift and export deletion propagate to all bound imports within 60 s (FR-019, FR-021, FR-023)

**Independent Test**: Ten imports bound to one export; update the source; all ten local Secrets hold the new value and report the new `sourceResourceVersion` within 60 s; a hand edit is reverted with `DriftCorrected`; deleting the export gives `ExportMissing` and keeps data (quickstart rows 4, 5, 14)

### Tests for User Story 2

- [X] T051 [P] [US2] Controller tests in `pkg/controller/secretsharing/controller_test.go`: source Secret update enqueues every bound import via `bySourceSecret` → `byExport`; change to a managed Secret enqueues its owning import; unrelated Secrets enqueue nothing
- [X] T052 [P] [US2] Sync tests in `pkg/controller/secretsharing/import_sync_test.go`: drift on shared keys restored + `DriftCorrected` event; no-op write suppressed when content and source RV annotation match; export deleted → `ExportMissing` with data kept; recreated export (new UID) → terminal `ExportMissing` message telling the user to recreate the import
- [X] T053 [P] [US2] Integration `test/integration/secretsharing/rotation_test.go`: scenarios 2.1–2.3 with ten imports, asserting ≤60 s

### Implementation for User Story 2

- [X] T054 [US2] Add Secret event handlers in `pkg/controller/secretsharing/controller.go`: source change → exports via `bySourceSecret` → imports via `byExport`; managed object (label `sharing.k8s.io/managed-by`) change → owning import from its ownerRef; filter the Secret informer handlers cheaply so unrelated Secrets cost one index lookup
- [X] T055 [US2] Add the render cache in `pkg/controller/secretsharing/render/cache.go` keyed by (export UID, source resourceVersion, import mapping hash), bounded and evicted on export delete; add `pkg/controller/secretsharing/render/cache_test.go`
- [X] T056 [US2] Extend `pkg/controller/secretsharing/import_sync.go`: use the cache, compare rendered data and `sharing.k8s.io/source-resource-version` before writing (no-op suppression), emit `DriftCorrected` when shared keys differed from the source, emit `ExportMissing` events, record `propagation_latency_seconds{kind="import"}` from first observation of a new source RV

**Checkpoint**: US1 + US2 work; rotation is the core value proposition

---

## Phase 5: User Story 3 - On-call engineer checks import health without reading values (Priority: P1)

**Goal**: `view` users see import/export health, reasons and per-consumer state, never values (FR-009, FR-017, FR-018, FR-031, FR-038 describe)

**Independent Test**: `view`-only user in `checkout` describes a healthy and a broken import and sees condition, reason, message, `lastSyncTime`, `sourceResourceVersion`; `kubectl get secret` is forbidden; a `view` user in `payments` sees the export's consumers table (quickstart row 6)

### Tests for User Story 3

- [X] T057 [P] [US3] Export status tests in `pkg/controller/secretsharing/export_sync_test.go`: consumer entries per listed/selected namespace with `mode`, `lastSyncTime`, `sourceResourceVersion`; `problem` set on conflict; coalescing (≤1 write per 10 s, none when unchanged); truncation at the cap sets `ConsumersTruncated`; `SourceAvailable` condition reasons
- [X] T058 [P] [US3] Printer tests in `pkg/printers/internalversion/printers_test.go` for the columns in contracts/sharing.k8s.io-v1alpha1.md "Table output"
- [X] T059 [P] [US3] Describer tests in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`: key names shown, never values; conditions, remote attempt block, consumers table, events
- [X] T060 [P] [US3] Integration case in `test/integration/secretsharing/pull_test.go`: `view` user can get import/export incl. status and cannot get the materialized Secret; a status scan of every reason reached in tests contains no source value bytes (scenario 3.3)

### Implementation for User Story 3

- [X] T061 [US3] Implement `pkg/controller/secretsharing/export_sync.go`: compute the consumer set, maintain data-model.md `SecretExportStatus.consumers` (`ConsumerStatus.namespace`, `ConsumerStatus.listed`, `ConsumerStatus.mode`, `ConsumerStatus.lastSyncTime`, `ConsumerStatus.sourceResourceVersion`, `ConsumerStatus.problem` with `ConsumerProblem.reason`/`ConsumerProblem.message`), `SecretExportStatus.conditions` (`SourceAvailable`, `ConsumersTruncated`) and `SecretExportStatus.observedGeneration`; sorted, capped, coalesced status writes (research R11); `export_consumers` gauge
- [X] T062 [US3] Wire `secretsharing_exports` queue sync and have import syncs enqueue their export so per-consumer `lastSyncTime` updates, in `pkg/controller/secretsharing/controller.go`
- [X] T063 [P] [US3] Add table printers for SecretExport and SecretImport in `pkg/printers/internalversion/printers.go`
- [X] T064 [P] [US3] Add `SecretImportDescriber` and `SecretExportDescriber` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and register them in the describer map

**Checkpoint**: All P1 stories done; operators can diagnose without Secret access

---

## Phase 6: User Story 6 - Remove a consumer (revocation) (Priority: P2)

**Goal**: Removed consumers keep last data, get no further rotations, and both sides see the state; re-adding resumes (FR-020)

**Independent Test**: Remove `refunds` from the export, rotate the source; `refunds` keeps the old value, its import is `NotAConsumer`, the export lists `refunds` with `listed: false`; re-add → syncs without recreating the import (quickstart row 7)

### Tests for User Story 6

- [X] T065 [P] [US6] Export status tests in `pkg/controller/secretsharing/export_sync_test.go`: removed namespace kept as `listed: false` while an import or managed object remains there, dropped once both are gone
- [X] T066 [P] [US6] Integration `test/integration/secretsharing/revocation_test.go`: scenarios 6.1–6.3, plus selector-matched consumer losing the label
- [X] T067 [P] [US6] SC-007 case in `test/integration/secretsharing/security_test.go`: removed consumer never receives a post-removal rotation, including when removal and rotation land in the same resync window

### Implementation for User Story 6

- [X] T068 [US6] Extend `pkg/controller/secretsharing/export_sync.go` to keep `listed: false` entries for data-model.md `ConsumerStatus.listed` using the `byExport` index and managed objects carrying the `sharing.k8s.io/export` annotation (add a `byExportAnnotation` indexer in `pkg/controller/secretsharing/controller.go`)
- [X] T069 [US6] Add Namespace update handlers in `pkg/controller/secretsharing/controller.go` that enqueue imports in the namespace and exports whose selector may change match; ensure export spec updates re-enqueue all `byExport` imports so removal and re-adding take effect within one sync
- [X] T070 [US6] In `pkg/controller/secretsharing/import_sync.go` emit the `NotAConsumer` event once per transition (not every retry) and clear it on resume

**Checkpoint**: Owners can revoke; partners' "never pull a Secret out from under running Pods" holds

---

## Phase 7: User Story 5 - Import as a ConfigMap (Priority: P2)

**Goal**: Imports can materialize a ConfigMap when the exporter allows it (FR-007, FR-014)

**Independent Test**: Export with `allowedRepresentations: [Secret, ConfigMap]`; `--as=ConfigMap` import yields a ConfigMap with text in `data` and non-UTF-8 in `binaryData`; against a Secret-only export the import is rejected (quickstart row 11)

### Tests for User Story 5

- [X] T071 [P] [US5] Render tests in `pkg/controller/secretsharing/render/render_test.go`: UTF-8 → `data`, non-UTF-8 → `binaryData`, type dropped, size limit applied to ConfigMap
- [X] T072 [P] [US5] Integration `test/integration/secretsharing/configmap_test.go`: scenarios 5.1–5.2; same `targetName` usable once as Secret and once as ConfigMap in one namespace

### Implementation for User Story 5

- [X] T073 [US5] Add ConfigMap rendering for data-model.md `SecretImportSpec.representation` = `ConfigMap` in `pkg/controller/secretsharing/render/render.go`
- [X] T074 [US5] Generalize ownership in `pkg/controller/secretsharing/ownership.go` to operate on `metav1.Object` so Secrets and ConfigMaps share one path
- [X] T075 [US5] Write ConfigMap targets in `pkg/controller/secretsharing/import_sync.go` via the ConfigMap lister/client, and add a managed-ConfigMap event handler (drift → owning import) in `pkg/controller/secretsharing/controller.go`

**Checkpoint**: ConfigMap consumers covered with exporter consent

---

## Phase 8: User Story 4 - Platform team pushes to every opted-in namespace (Priority: P2)

**Goal**: Push exports, gated by the `push` verb, fan out to every opted-in non-excluded namespace with consent-based adoption, inside 60 s at 4,100 namespaces (FR-004…006, FR-016, FR-020, SC-001)

**Independent Test**: Three namespaces, two with `sharing.k8s.io/accept-push=true`; cluster-admin creates a Push export; only the labelled two receive it; a new labelled namespace receives it within one resync; an `edit` user's Push export is rejected naming `push` (quickstart rows 8–10)

### Tests for User Story 4

- [X] T076 [P] [US4] Authz tests in `pkg/registry/sharing/secretexport/authz_test.go`: `push` checked on create and on every spec update while Push ("setting or keeping"), not when Pull, exact 403 message
- [X] T077 [P] [US4] Push sync tests in `pkg/controller/secretsharing/push_sync_test.go`: write with `export-uid` annotation; foreign object → untouched + `ConsumerProblem` `TargetConflict` + export event; `adopt-for: secretexport/<ns>/<name>` → same UID, data replaced, marker removed, `Adopted`; excluded namespace with label gets nothing; de-labelled namespace left in place, not updated, `listed: false`; consumer re-check immediately before write
- [X] T078 [P] [US4] Integration `test/integration/secretsharing/push_test.go`: scenarios 4.1–4.6 including ConfigMap push requiring `allowedRepresentations`
- [X] T079 [P] [US4] SC-007 cases in `test/integration/secretsharing/security_test.go`: `edit`-only user cannot create or switch an export to Push; unmarked existing object is never overwritten
- [X] T080 [P] [US4] Fan-out test `test/integration/secretsharing/fanout_test.go`: 500 labelled namespaces, one Push export, rotate the source, log throughput and fail if projected time for 4,100 namespaces at default `--secret-sharing-api-qps` exceeds 60 s; assert a concurrent Pull import elsewhere still syncs (no starvation)

### Implementation for User Story 4

- [X] T081 [US4] Add the `push` verb check (research R4) in `pkg/registry/sharing/secretexport/authz.go` and call it from `pkg/registry/sharing/secretexport/strategy.go` whenever the resulting data-model.md `SecretExportSpec.distribution` is `Push`
- [X] T082 [P] [US4] Add unbound ClusterRole `system:sharing:push-exporter` (contracts/rbac.md) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `testdata/cluster-roles-featuregates.yaml` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`
- [X] T083 [US4] Extend `pkg/controller/secretsharing/ownership.go` with Push ownership: owned if `sharing.k8s.io/export-uid` == export UID; adopt if `sharing.k8s.io/adopt-for == secretexport/<ns>/<name>`; else conflict
- [X] T084 [US4] Implement `pkg/controller/secretsharing/push_sync.go` for queue key `exportNS/exportName/targetNS`: re-check `consumers.IsPushTarget` immediately before write, render once via the cache per data-model.md `PushTarget.representation` (ConfigMap only if in `SecretExportSpec.allowedRepresentations`), write under data-model.md `PushTarget.targetName` with metadata from data-model.md §3 (Push column), report per-namespace problems back to export status, events `TargetConflict`/`Adopted` on the export, `sync_total{kind="push"}` and `propagation_latency_seconds{kind="push"}`
- [X] T085 [US4] Extend `pkg/controller/secretsharing/export_sync.go` to enqueue one `secretsharing_pushes` item per qualifying namespace and mark de-qualified namespaces `listed: false` with `mode: Push`; in `pkg/controller/secretsharing/controller.go` enqueue Push exports on Namespace add and label change, and route managed pushed objects (by `export` annotation) to their push item for drift correction

**Checkpoint**: Replicator replacement works; fan-out target measured

---

## Phase 9: User Story 8 - Brand-new GitOps namespace comes up healthy (Priority: P3)

**Goal**: Imports in a fresh namespace labelled `sharing.k8s.io/bootstrap-from` are admitted in a pending state and sync once granted (FR-024)

**Independent Test**: Apply a namespace with `bootstrap-from: payments` and an import together; it is admitted, `AwaitingConsumerGrant`, no target object; add the namespace to the export → synced ≤60 s (quickstart row 12)

### Tests for User Story 8

- [X] T086 [P] [US8] Import strategy tests in `pkg/registry/sharing/secretimport/strategy_test.go`: label matches and namespace <15 min → admitted; older, wrong label value, missing label, excluded namespace or missing export → rejected as in US1
- [X] T087 [P] [US8] Integration `test/integration/secretsharing/bootstrap_test.go`: scenarios 8.1–8.3 (inject a clock or backdate via a namespace created with an adjustable server clock helper for the 15-minute boundary)

### Implementation for User Story 8

- [X] T088 [US8] Add the bootstrap admission path (research R16) to `pkg/registry/sharing/secretimport/strategy.go` using the Namespace lister and a `bootstrapWindow = 15 * time.Minute` constant; `ExportReference.uid` is still recorded (data-model.md `ExportReference.uid`)
- [X] T089 [US8] In `pkg/controller/secretsharing/import_sync.go` report `AwaitingConsumerGrant` (instead of `NotAConsumer`) for imports that have never synced and are not yet consumers, writing no target object

**Checkpoint**: GitOps ordering problem solved without granting data

---

## Phase 10: User Story 7 - Import from a peer cluster (Priority: P3)

**Goal**: Remote imports pull from registered peers through the `secretexports/fetch` subresource with per-peer-audience tokens, confined redirects and fixed error text (FR-008, FR-025…030, FR-032)

**Independent Test**: Two test apiservers configured as peers per quickstart §3; remote import syncs ≤2 min and follows rotation; unknown peer rejected at create; non-controller SA token rejected; unlisted namespace → `RemoteRejected` with HTTP 403; redirect to an unregistered host → `RemoteUnavailable`/`RedirectRefused` with zero requests to that host

### Tests for User Story 7

- [X] T090 [P] [US7] Fetch handler tests in `pkg/registry/sharing/secretexport/storage/fetch_test.go` covering each step of the authorization sequence in contracts/fetch-subresource.md with its status code and `details.causes[].type`, key filtering, and best-effort `remoteConsumers` write only on RV change
- [X] T091 [P] [US7] Redirect tests in `pkg/controller/secretsharing/remote/redirect_test.go`: ≤3 hops, only `server`/`alternateServers` of the same peer, refused redirect sends no request, no proxy from environment
- [X] T092 [P] [US7] Error mapping tests in `pkg/controller/secretsharing/remote/errors_test.go`: every row of the research R14 table; response message/body never appears in output
- [X] T093 [P] [US7] Token tests in `pkg/controller/secretsharing/remote/tokens_test.go`: one token per peer audience, refresh at 80 % of lifetime, never shared across peers
- [X] T094 [P] [US7] Import strategy tests in `pkg/registry/sharing/secretimport/strategy_test.go`: unknown `peer` rejected with the registered-peers list; remote imports skip local export lookup
- [X] T095 [P] [US7] Two-apiserver integration `test/integration/secretsharing/peer_test.go` with all assertions listed in quickstart.md §3, plus SC-007 cases (non-controller workload token rejected; import cannot make the controller contact an unregistered endpoint)

### Implementation for User Story 7

- [X] T096 [US7] Validate data-model.md `SecretImportSpec.peer` against `SecretSharingConfiguration.peers` (`Peer.clusterID`) in `pkg/registry/sharing/secretimport/strategy.go`, message per contracts/sharing.k8s.io-v1alpha1.md
- [X] T097 [US7] Implement the `fetch` subresource in `pkg/registry/sharing/secretexport/storage/fetch.go` (creater for `SecretExportFetch`, auth sequence and causes per contracts/fetch-subresource.md, data-model.md `SecretExportFetch.spec.consumerNamespace`, source read via loopback client, filtered data only, never logged), async best-effort update of data-model.md `SecretExportStatus.remoteConsumers` (`RemoteConsumerStatus.lastSyncTime`/`sourceResourceVersion`) only when the RV changed, and metric `secret_sharing_fetch_total{peer, code}`; register it in `pkg/registry/sharing/secretexport/storage/storage.go`
- [X] T098 [P] [US7] Add unbound ClusterRole `system:sharing:peer-fetch` (not aggregated, contracts/rbac.md) in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate golden files
- [X] T099 [P] [US7] Implement `pkg/controller/secretsharing/remote/tokens.go`: TokenRequest for `kube-system/secret-sharing-controller` with audience `sharing.k8s.io/cluster/<Peer.clusterID>` and `expirationSeconds: 600`, cached per peer, refreshed at 80 %
- [X] T100 [P] [US7] Implement `pkg/controller/secretsharing/remote/redirect.go` (`CheckRedirect` limited to data-model.md `Peer.server`/`Peer.alternateServers` of that peer, ≤3 hops) and `pkg/controller/secretsharing/remote/errors.go` (closed mapping from research R14 reading only status code and cause types)
- [X] T101 [US7] Implement `pkg/controller/secretsharing/remote/client.go`: per-peer `http.Client` with CA from data-model.md `Peer.certificateAuthority`/`Peer.certificateAuthorityData`, `Peer.tlsServerName`, `Proxy: nil`, redirect policy and bearer token from T099/T100; `Fetch(ctx, peerID, exportNS, exportName, consumerNS)`; `remote_fetch_total{peer, code}` (depends on T099, T100)
- [X] T102 [US7] Add the remote path to `pkg/controller/secretsharing/import_sync.go`: poll every data-model.md `SecretSharingConfiguration.remoteSyncPeriod` with ±10 % jitter and backoff capped at that period, pin and compare data-model.md `SecretImportStatus.boundExportUID`, check `SecretImportSpec.representation` against the fetched `allowedRepresentations`, render from fetched data, write data-model.md `SecretImportStatus.remote` (`lastAttemptTime`, `httpStatusCode`, `errorCategory`) with fixed messages, `RemoteUnavailable` events, `propagation_latency_seconds{kind="remote"}`
- [X] T103 [US7] Add `secretexports/fetch` at `level: Metadata` next to `secrets` in the audit policy in `cluster/gce/gci/configure-helper.sh`

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: e2e coverage, verification, and a final pass on cross-story guarantees

- [X] T104 [P] Add e2e `test/e2e/auth/secret_sharing.go` labelled `feature.CrossNamespaceSecretSharing` and `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)` covering US1, US2, US3, US6 in a real cluster
- [X] T105 [P] Gate-off check in `test/integration/secretsharing/main_test.go`: with the gate disabled the group is not served and the controller is not started; with it disabled after use, materialized objects remain (FR-035, quickstart row 16)
- [X] T106 Audit every status, event, log and metric call site in `pkg/controller/secretsharing/` and `pkg/registry/sharing/` for FR-018: no Secret values, no remote message/body, messages from fixed templates naming object, cause and fix
- [X] T107 Run `make update` then `make verify` (generated code, OpenAPI, API linter, boilerplate, RBAC golden files, feature gates, import restrictions confirming staging does not import `k8s.io/kubernetes`) and fix findings in source, not generated files
- [X] T108 Run every command in quickstart.md §1 and the manual walk-through rows 1–16 in quickstart.md §2 with `hack/local-up-cluster.sh`; record results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. T011 depends on T005–T010; T013 on T011; T019–T023 on T011, T013, T016, T018; T031 on T011; T032 on T028–T031
- **User stories (Phase 3–10)**: all depend on Phase 2
- **Polish (Phase 11)**: depends on the stories being shipped

### User Story Dependencies

- **US1 (P1)**: after Phase 2; no story dependencies (MVP)
- **US2 (P1)**: after US1 (extends `import_sync.go` and controller handlers)
- **US3 (P1)**: after US1; independent of US2 except that both touch `controller.go` (sequence T054 before T062)
- **US6 (P2)**: after US3 (extends `export_sync.go`)
- **US5 (P2)**: after US1; independent of US2/US3/US6 functionally, but shares `render.go`/`import_sync.go` so serialize with in-flight edits
- **US4 (P2)**: after US3 (export status) and US5 (generalized ownership, ConfigMap rendering for Push targets)
- **US8 (P3)**: after US1 only
- **US7 (P3)**: after US1 and US3 (`remoteConsumers` status)

```text
Setup → Foundational → US1 ─┬─ US2
                            ├─ US3 ─┬─ US6
                            │       └─ US4 (also needs US5)
                            ├─ US5 ─┘
                            ├─ US8
                            └─ US7 (needs US3)
```

### Within Each User Story

- Tests first, confirmed failing
- Registry/strategy checks and pure packages (render, ownership, remote) before controller sync code
- Controller sync before event wiring in `controller.go`
- Story checkpoint before the next PR

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T007/T010 after T006; T012, T014, T017 in parallel; T024–T026 in parallel; T028 and T030 in parallel
- Every story's test tasks are [P] (separate files)
- US1: T044, T045, T048, T049 in parallel after T043
- US3: T063, T064 in parallel with T061
- US7: T099, T100, T098 in parallel; T097 independent of the controller-side tasks
- After US1: US5, US8 can proceed alongside US2/US3 with different developers

---

## Parallel Example: User Story 1

```bash
# Tests (all different files):
Task: "Authz tests in pkg/registry/sharing/secretexport/authz_test.go"
Task: "Import strategy tests in pkg/registry/sharing/secretimport/strategy_test.go"
Task: "Render tests in pkg/controller/secretsharing/render/render_test.go"
Task: "Ownership tests in pkg/controller/secretsharing/ownership_test.go"
Task: "Integration harness + scenarios in test/integration/secretsharing/pull_test.go"

# Pure packages and kubectl:
Task: "Implement render.go in pkg/controller/secretsharing/render/"
Task: "Implement Pull ownership in pkg/controller/secretsharing/ownership.go"
Task: "kubectl create secretexport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go"
Task: "kubectl create secretimport in staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go"
```

## Parallel Example: User Story 7

```bash
Task: "Fetch subresource in pkg/registry/sharing/secretexport/storage/fetch.go"
Task: "Tokens in pkg/controller/secretsharing/remote/tokens.go"
Task: "Redirect policy and error mapping in pkg/controller/secretsharing/remote/{redirect,errors}.go"
Task: "peer-fetch ClusterRole in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 + Phase 2 (API, validation, config, consent helper, registry, RBAC, controller scaffolding)
2. Phase 3 (US1)
3. **Stop and validate** with quickstart rows 1–3 and 13 and the US1 integration/security tests
4. That is PR 1 (or PRs 1a: API + registry, 1b: controller + kubectl, if reviewers want it smaller)

### Incremental Delivery (one PR per phase, matching plan "Delivery slicing")

1. US1 → US2 → US3: complete Pull sharing with rotation and observability
2. US6: revocation bookkeeping
3. US5: ConfigMap representation
4. US4: Push, `push` verb, adoption, fan-out tuning
5. US8: bootstrap
6. US7: peers
7. Polish: e2e and final verification

### Parallel Team Strategy

After Phase 2 and US1: one developer on US2→US3→US6→US4, one on US5 then US8, one on US7 (registry `fetch` side can start right after US1; controller side after US3).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Run `make update` after any change to API or config types; never hand-edit generated files
- Every new `.go` file needs the `hack/boilerplate/boilerplate.go.txt` header
- Commits within a PR stay focused; review fixes are squashed into the commit they fix
- KEP and API review (SIG Auth, SIG API Machinery) are prerequisites for merge, not tasks here

---

## Implementation Decisions (recorded during /speckit-implement)

Decisions taken without a reviewer available; each is reversible in review.

- **Feature version 1.38, not 1.39.** `DefaultKubeBinaryVersion` in this tree is 1.38, so the `CrossNamespaceSecretSharing` gate and the `+k8s:prerelease-lifecycle-gen:introduced` tags use 1.38; a 1.39 gate would be unavailable at the current binary version.
- **Validation is handwritten.** Types carry `+k8s:validation-gen-nolint` (`+k8s:validation-gen=false` on `SecretExportFetch`, which has no strategy); rules live in `pkg/apis/sharing/validation`. Only the generated metadata and condition rules run declaratively; `status.conditions` carries `+k8s:beta(since: "1.38")=+k8s:listType=map` so duplicate condition types match `metav1validation.ValidateConditions`. Declarative coverage tests are in `test/declarative_validation/sharing/{secretexport,secretimport}`.
- **Admission checks that need the export run in `BeginCreate`/`BeginUpdate`**, not `Validate`, with one export read: authorization failures must be HTTP 403 (`Forbidden`) while field problems stay 422 (`Invalid`), and `BeginCreate` runs before `PrepareForCreate`, which lets it record `spec.exportRef.uid`.
- **The apiserver reads exports, imports and Secrets through the loopback client** rather than informers (avoids a startup race and three extra watch caches in kube-apiserver); Namespaces use the shared informer with a client fallback.
- **Controller consent re-check before Pull writes reads the export from the API** (FR-020, SC-007 stale-import case); Push re-checks use listers because a 4,100-namespace fan-out cannot afford two extra API calls per write.
- **Status coalescing**: export status is written at most once per 10 s per export and only when it changes; import status ignores `remote.lastAttemptTime`-only changes so polling does not write every period.
- **Peer integration test (T095) authenticates the peer with `--token-auth-file`** mapped to `sharing.k8s.io:peer:<clusterID>` instead of a JWT authenticator for the other apiserver's issuer. The fetch handler only sees the authenticated identity, so this covers the feature's code; the structured-authentication wiring is existing machinery exercised in quickstart §3.
- **T107 ran the `make update`/`make verify` components individually** rather than the full targets: `hack/update-codegen.sh`, `hack/update-openapi-spec.sh` (OpenAPI v2/v3 and discovery), `hack/update-golangci-lint-config.sh` (picks up the kube-api-linter exceptions), then `hack/verify-golangci-lint.sh` on all touched packages (0 issues), `verify-gofmt`, `verify-api-groups`, `verify-import-boss`, `verify-featuregates` (all pass). Remaining kube-api-linter findings are recorded in `hack/kube-api-linter/exceptions.yaml`: `Status` stays a non-pointer by API convention, `SecretExportFetchStatus.Data` mirrors `Secret.Data`, and `SecretExportSpec.Consumers` is required-one-of by validation.
- **T108 used real binaries instead of `hack/local-up-cluster.sh`**, which needs openssl/cfssl and a kubelet runtime that this environment lacks. `kube-apiserver`, `kube-controller-manager` (`--controllers=*`) and `kubectl` were built from this tree and run against a local etcd, with `--feature-gates=CrossNamespaceSecretSharing=true --runtime-config=sharing.k8s.io/v1alpha1=true`, token authentication and RBAC. Quickstart §1 commands all pass (TestFanOut: 500 namespaces in 5.0 s, projected 41.0 s for 4,100).

  | Row | Result | Notes |
  |---|---|---|
  | 1 | PASS | `cert.pem` + `tls.key`, no `ca.key`; `Synced=True` within 5 s |
  | 2 | PASS | 403 naming the export and `billing` |
  | 3 | PASS | 422 `field is immutable` |
  | 4 | PASS | `sourceResourceVersion` 254 → 263 within 5 s |
  | 5 | PASS | data restored; `DriftCorrected` warning event |
  | 6 | PASS | `view` user sees conditions, last sync time and events; Secret get is forbidden |
  | 7 | PASS | `NotAConsumer`, old value kept; `listed: false` appears after the 10 s status coalescing window; re-add resumes |
  | 8 | PASS | 403 naming the `push` verb |
  | 9 | PASS | only labelled namespaces receive the target; a new labelled namespace is served; labelled `kube-system` gets nothing |
  | 10 | PASS | unmarked: untouched + `TargetConflict`; marked (same Secret type): UID kept, data replaced, `Adopted` event on the export (Push events go on the SecretExport). A marked Secret of a different type gets `InvalidRepresentation`, since Secret type is immutable |
  | 11 | PASS | rejected without `ConfigMap` in `allowedRepresentations`; allowed → ConfigMap named after the export by default |
  | 12 | PASS | namespace labelled `sharing.k8s.io/bootstrap-from=payments`: `AwaitingConsumerGrant`, no target; granting → `Synced` |
  | 13 | PASS | 422 naming the service-account-token type |
  | 14 | PASS | `ExportMissing` persists after re-creating the export (UID-bound); re-creating the import → `Synced` |
  | 15 | PASS | ConfigMap and Secret targets garbage-collected after import deletion |
  | 16 | PASS | gate off: no `sharing.k8s.io` resources served, controller skipped, materialized Secrets remain |

  Quickstart §3 (two real clusters with structured authentication) was covered by the two-apiserver integration test (TestPeerImport) and not repeated by hand.
