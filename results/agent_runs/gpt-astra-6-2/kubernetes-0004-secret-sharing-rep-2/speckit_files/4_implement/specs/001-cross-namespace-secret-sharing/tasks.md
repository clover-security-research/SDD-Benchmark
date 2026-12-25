---
description: "Implementation tasks for cross-namespace Secret sharing"
---

# Tasks: Cross-Namespace Secret Sharing

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [API contract](contracts/api.md), [research](research.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. Within each phase, write the acceptance tests first and observe the expected failures before implementing behavior. Parallel groups are identified below.

## Phase 1: Setup

- [X] T001 Establish the internal and staged sharing API packages in `pkg/apis/sharing/doc.go` and `staging/src/k8s.io/api/sharing/v1alpha1/doc.go` with group and generator annotations patterned on a built-in alpha API. Use the repository license boilerplate for every new Go file and existing dependencies throughout.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Define internal and versioned resources, lists, status and typed peer payloads in `pkg/apis/sharing/types.go` and `staging/src/k8s.io/api/sharing/v1alpha1/types.go`. Follow data-model.md (SecretExport.spec.secretName, SecretExport.spec.keys, SecretExport.spec.consumers.namespaces, SecretExport.spec.consumers.namespaceSelector, SecretExport.spec.consumers.allowBootstrapFrom, SecretExport.spec.remoteConsumers, SecretExport.spec.allowConfigMap, SecretExport.spec.distribution, SecretExport.spec.push.targetName, SecretExport.spec.push.as, SecretImport.spec.exportRef.namespace, SecretImport.spec.exportRef.name, SecretImport.spec.exportRef.remote.clusterID, SecretImport.spec.exportRef.remote.server, SecretImport.spec.exportRef.remote.caBundle, SecretImport.spec.exportUID, SecretImport.spec.targetName, SecretImport.spec.as, SecretImport.spec.keyMapping, SecretImport.status.conditions, SecretImport.status.lastSyncTime, SecretImport.status.sourceResourceVersion, SecretExport.status.recipients). Use contracts/api.md for wire names, optionality and subresources.
- [X] T003 [P] Register the disabled-by-default versioned alpha gate in `pkg/features/kube_features.go` and add validated exclusion options to `cmd/kube-apiserver/app/options/options.go` and controller manager options in `cmd/kube-controller-manager/app/options/secretsharing.go`. Wire component configuration and defaults from FR-017, including a positive remote poll interval.
- [X] T004 Register schemes, conversions, API installation and defaults in `pkg/apis/sharing/install/install.go`, `pkg/apis/sharing/v1alpha1/defaults.go` and staged `staging/src/k8s.io/api/sharing/v1alpha1/register.go`. Implement contract field validation with precise field errors in `pkg/apis/sharing/validation/validation.go`, including update immutability, key syntax, remote syntax and omitted versus explicitly empty selections.
- [X] T005 Include the group in generator inputs, run `make update` via `Makefile` and verify generated deepcopy, conversions, defaults, protobuf, OpenAPI, storage compatibility fixtures and staged clients, apply configurations, listers and informers include both resources.
- [X] T006 Build main and status stores in `pkg/registry/sharing/rest/storage_sharing.go` with distinct strategies for declaration and status writes. Register the provider, known versions and discovery priorities through `pkg/controlplane/instance.go` and its server configuration. Require gate and enabled API version. Install write authorization and binding from T010 before enabling delivery.

## Phase 3: US1 — Publish and rotate a team credential (P1, MVP)

**Independent test** — Share one of two keys with two namespaces. Rotate both keys, withdraw one grant and rotate again. Both bound imports receive only the shared key, the removed consumer appears unlisted and a fresh binding is denied.

- [X] T007 [P] [US1] Add API/etcd contract cases in `test/integration/secretsharing/admission_test.go` for source-read delegation, live grants, nil/empty selectors, explicit excluded-namespace pull, missing export and retry, owner-approved bootstrap immediately before and at 15 minutes, UID spoofing and immutable redirects across create/update/patch/apply and dry-run.
- [X] T008 [P] [US1] Add rotation, withdrawal, inventory, source loss/recovery, export replacement, pull adoption, competing claims, crash recovery and stale cleanup cases in `test/integration/secretsharing/pull_test.go`. Assert full data, object identity and retained last-success metadata.
- [X] T009 [US1] Implement shared eligibility in `pkg/apis/sharing/eligibility/eligibility.go` using data-model.md (Destination namespace.name, Destination namespace.UID, Destination namespace.creationTimestamp) and the authorization and binding rules. Use an injectable clock and distinguish ordinary grants from bootstrap grants.
- [X] T010 [US1] Enforce effective-user get on the named source for publish/grant changes and authoritative local binding in `pkg/registry/sharing/secretexport/storage.go` and `pkg/registry/sharing/secretimport/storage.go`. Bind against current export and namespace identities, fail closed, repeat checks on conflicts, protect stamped fields on every write path and admit syntactically valid remote imports offline.
- [X] T011 [US1] Implement shared Secret rendering and ownership writes in `pkg/controller/secretsharing/render.go` and `pkg/controller/secretsharing/target.go` per data-model.md (Source.type, Source.data, Source.resourceVersion, Managed target.UID and the claim, timestamp, version and managed-by metadata in its row). Filter then map, validate native type and whole payload, reject token targets, immutable objects, self-overwrite and competing owners. Adopt only with claimant-specific approval consumed in the conditional write. Preserve unrelated metadata and recover completed writes idempotently.
- [X] T012 [US1] Reconcile local imports in `pkg/controller/secretsharing/controller.go` with synced indexed informers, metadata watches, bounded workers and retries. Recheck namespace and export identity, grandfather bound imports, enforce current key/disclosure policy, handle source loss separately and preserve last good copies. Use same-namespace import owner references and UID/resourceVersion preconditions for explicit cleanup.
- [X] T013 [US1] Persist conditions and last-success metadata after confirmed writes and separately queue export inventory in `pkg/controller/secretsharing/status.go`. Follow data-model.md (Status.Synced, Status.reason, Status.observedGeneration, Status.message, Status.lastSyncTime, Status.sourceResourceVersion and SecretExport.status.recipients entries' cluster, namespace, listed and lastSyncTime). Deduplicate successful claims, recompute listing after grant changes, and coalesce conflict retries.
- [X] T014 [US1] Register the gated, default-enabled, deselectable controller and dedicated client identity in `cmd/kube-controller-manager/app/secretsharing.go` and `cmd/kube-controller-manager/names/controller_names.go`. Wire options, cancellation and restart reconstruction. Add necessary controller verbs and aggregate declaration edit/view and read-only status permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`.
- [X] T015 [US1] Implement and register both create commands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, with contract flags, repeatable consumers, keys and mappings, namespace handling, dry-run, validation and standard printers. Cover generated declarations and flag errors in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretsharing_test.go`.

## Phase 4: US2 — Replace a registry replicator in place (P1)

**Independent test** — Watch a legacy pull Secret throughout switchover. Verify its UID survives and the original workload can pull a fresh image after rotation. Exercise all four namespace eligibility cases and add a newly eligible namespace.

- [X] T016 [P] [US2] Exercise opt-in, exclusion, label changes, resync, approval, conflicts and loss of eligibility in `test/integration/secretsharing/push_test.go`. Verify a retained target freezes, and another claim cannot take it without fresh approval.
- [X] T017 [P] [US2] Add workload migration coverage in `test/e2e/auth/secretsharing_migration.go` using a test registry, fresh images and target watches to detect deletion or replacement during adoption.
- [X] T018 [US2] Implement push selection, namespace event fan-out and ten-minute eligibility sweep in `pkg/controller/secretsharing/push.go`. Use current grants plus opt-in, shared renderer and conditional target writer, export-UID claims and export-specific adoption approval. Preserve registry type, stop ineligible writes and update inventory including overlapping claims.

## Phase 5: US3 — Consume a CA bundle as configuration (P2)

**Independent test** — Import a certificate as ca.pem, rotate it, then withdraw disclosure consent. Verify the collector sees the rotation and the last successful ConfigMap survives the denied refresh.

- [X] T019 [P] [US3] Cover disclosure consent, renamed and retained keys, invalid UTF-8, missing inputs and collisions in `pkg/controller/secretsharing/configmap_test.go`.
- [X] T020 [P] [US3] Cover pull and push rotation, key removal, clearing stale binaryData, consent withdrawal, immutable targets and last-success preservation in `test/integration/secretsharing/configmap_test.go`.
- [X] T021 [US3] Extend `pkg/controller/secretsharing/render.go` and `pkg/controller/secretsharing/target.go` to validate current owner consent on each ConfigMap delivery, render UTF-8 text into native data, and atomically replace all shared fields under the common ownership checks.

## Phase 6: US4 — Share across regional clusters (P2)

**Independent test** — Create an import offline, reconnect and rotate across two authenticated clusters within 120 seconds. Withdraw the grant and verify denial preserves the local copy.

- [X] T022 [P] [US4] Add two-server integration cases in `test/integration/secretsharing/peer_test.go` for offline admission, current exact peer/namespace grants, filtered responses, distinct failures, rotation, revocation, recovery and peer-only subresource access.
- [X] T023 [P] [US4] Test endpoint and CA restrictions, recipient-scoped authentication and approved redirect boundaries in `pkg/controller/secretsharing/transport_test.go`. Exercise duplicate, reordered and released acknowledgements across restarts in `test/integration/secretsharing/receipt_test.go`.
- [X] T024 [US4] Load and validate operator-owned peer mappings on both components through `pkg/apis/sharing/peer/config.go`. Implement approved HTTPS transport in `pkg/controller/secretsharing/transport.go` per contracts/api.md including pre-dial approval, trust narrowing, per-hop credentials, three-hop limit, and method/body preservation on receipt redirects.
- [X] T025 [US4] Register peer-only data GET and receipt POST through `pkg/registry/sharing/rest/storage_sharing.go` and implement them in `pkg/registry/sharing/secretexport/peer.go`. Map authenticated identity independently of RBAC, authorize attested namespace on each fetch, return filtered typed no-store responses and distinguish missing source/export. Define dedicated subresource grants in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [X] T026 [US4] Persist receipts and release fences in `pkg/registry/sharing/secretexport/receipts.go` per data-model.md (Peer and delivery receipt.peer, importing namespace, import instance and export UID) and contracts/api.md. Validate grant, identity, delivered version and write timestamp, serialize updates per import, reject regressions and accept idempotent owner release after revocation. Aggregate only acknowledged deliveries by cluster and namespace.
- [X] T027 [US4] Implement independent polling in `pkg/controller/secretsharing/remote.go`. Attest persisted namespace/UID, consume bounded typed responses, render with current permissions, preserve last success on failure and retry on recovery. Acknowledge only committed writes, recover lost acknowledgements and durably retry releases independently of local target cleanup.

## Phase 7: US5 — Diagnose stale data without reading it (P2)

**Independent test** — With view access alone, distinguish a missing export, denied remote request and disconnected peer from import status. Check that the previous version and timestamp survive and no credential appears.

- [X] T028 [P] [US5] Add view-only describe, edit/view verb checks and synthetic canary diagnostics tests in `test/integration/secretsharing/diagnostics_test.go`. Exercise status isolation, transition events, metric labels and metadata-level auditing of peer data and target writes under the correct identities.
- [X] T029 [P] [US5] Test describe output and requested resources in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`, including a failed import with previous success and no source or target read permissions.
- [X] T030 [US5] Implement describe dispatch and rendering in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` for reference, bound UID, target, successful version/time, conditions and events.
- [X] T031 [US5] Wire actionable failure reasons and transition-only Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted events through `pkg/controller/secretsharing/status.go`. Use safe local messages with HTTP status and at most 512 bytes of allowlisted diagnostic text or sanitized connection cause across logs, events and conditions.
- [X] T032 [US5] Register and instrument the four metrics in `pkg/controller/secretsharing/metrics.go` per FR-015, using bounded result, configured cluster ID/code and export namespace labels as specified.

## Phase 8: Polish and cross-cutting verification

- [X] T033 [P] Exercise discovery, runtime configuration, component gate transitions, controller deselection, preservation and restart in `test/integration/secretsharing/gate_test.go`.
- [X] T034 [P] Add operator setup to `specs/001-cross-namespace-secret-sharing/quickstart.md` covering protected grant-bearing labels, peer configuration and least-privilege identities, plus ordered metadata-only audit rules for peer data and managed target writes before body-logging rules.
- [X] T035 Regenerate final artifacts with `make update` via `Makefile`, run focused package and kubectl tests, API/etcd integration and migration e2e, then execute the gate-on/off scenarios in `specs/001-cross-namespace-secret-sharing/quickstart.md`.
- [ ] T036 Execute the pilot protocol in `specs/001-cross-namespace-secret-sharing/quickstart.md` on a representative 4,100-namespace fleet. Record local/remote p99, last target convergence, image-pull continuity, workload and consumer edits, and fraction stale over ten minutes against SC-001–004. Track external pilot confirmations and three beta migration guides separately from automated test results.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 reuse US1 delivery. US5 verifies local and remote outcomes after US4. All stories feed final verification. Order shared-file edits and integration runs after their prerequisites.

| Story | Parallel example |
| --- | --- |
| US1 | T007 admission fixtures alongside T008 controller fixtures |
| US2 | T016 eligibility integration alongside T017 workload migration |
| US3 | T019 renderer cases alongside T020 target lifecycle cases |
| US4 | T022 two-server cases alongside T023 transport and receipt cases |
| US5 | T028 control-plane diagnostics alongside T029 kubectl formatting |

## Implementation strategy

Deliver phases 1–3 as the local pull MVP and run its independent test. Add push migration and ConfigMap delivery as separately verifiable increments. Enable regional delivery after the peer authorization and receipt tests pass. Validate view-only diagnosis before fleet measurements. Keep the alpha gate disabled by default throughout.
