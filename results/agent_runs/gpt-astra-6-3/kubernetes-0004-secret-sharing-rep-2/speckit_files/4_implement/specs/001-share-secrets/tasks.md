# Tasks: Cross-Namespace Secret Sharing

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [API](contracts/api.md), [peer protocol](contracts/peer.md) and [quickstart](quickstart.md). Paths start at repository root. [P] marks independent work within the indicated batch. Story numbers follow the specification.

## Phase 1: Setup

- [X] T001 Check Go 1.27.0, integration etcd and generator availability against go.work and hack/install-etcd.sh. Use hack/boilerplate/boilerplate.go.txt for every new Go source and existing dependencies only.
- [ ] T002 Prepare disposable API server, etcd, fake clock and synthetic namespace fixtures in test/integration/secretsharing/fixtures_test.go with operator-only namespace grant metadata and Metadata-level Secret and fetch auditing.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Write contracts/api.md integration cases in test/integration/secretsharing/api_test.go for gated discovery, explicit runtime disablement, round trips, namespaced CRUD, cluster list/watch, apply, status isolation and role boundaries.
- [X] T004 [P] Define wire and internal resources, lists and statuses in staging/src/k8s.io/api/sharing/v1alpha1/types.go and pkg/apis/sharing/types.go following contracts/api.md and data-model.md (SecretExport.metadata, SecretExport.spec.sourceSecretName, SecretExport.spec.keys, SecretExport.spec.consumers.namespaces, SecretExport.spec.consumers.namespaceSelector, SecretExport.spec.consumers.peers, SecretExport.spec.consumers.peers[].clusterID, SecretExport.spec.consumers.peers[].namespaces, SecretExport.spec.mode, SecretExport.spec.push.targetName, SecretExport.spec.push.kind, SecretImport.metadata, SecretImport.spec.exportRef.namespace, SecretImport.spec.exportRef.name, SecretImport.spec.target.name, SecretImport.spec.target.kind, SecretImport.spec.keyMappings, SecretImport.spec.remote.server, SecretImport.spec.remote.clusterID, SecretImport.spec.remote.caBundle).
- [X] T005 [P] Register CrossNamespaceSecretSharing as default-off v1.39 alpha in pkg/features/kube_features.go.
- [ ] T006 Register schemes, generation markers, conversions and contract defaults in staging/src/k8s.io/api/sharing/v1alpha1/register.go, staging/src/k8s.io/api/sharing/v1alpha1/doc.go, pkg/apis/sharing/register.go, pkg/apis/sharing/v1alpha1/doc.go, pkg/apis/sharing/v1alpha1/defaults.go and pkg/apis/sharing/install/install.go.
- [X] T007 Implement field validation and update immutability for T004 per data-model.md (SecretImport.spec, SecretExport.spec.sourceSecretName, SecretExport.spec.mode) and contracts/api.md including cross-field restrictions and offline remote validation in pkg/apis/sharing/validation/validation.go.
- [ ] T008 Run make update and verify schema, protobuf, deepcopy, conversion, fixture and client generation for staging/src/k8s.io/api/sharing/v1alpha1/types.go and staging/src/k8s.io/client-go/kubernetes/clientset.go. Never patch generated output.
- [ ] T009 Implement main and status strategies, generation tracking, field resets and protected controller metadata in pkg/registry/sharing/secretexport/strategy.go and pkg/registry/sharing/secretimport/strategy.go per data-model.md (SecretImport.metadata.annotations, SecretImport.metadata.finalizers, SecretImport.status, SecretExport.status).
- [ ] T010 Provide generic stores and gated registration in pkg/registry/sharing/rest/storage_sharing.go, pkg/controlplane/import_known_versions.go, pkg/controlplane/instance.go, pkg/controlplane/apiserver/apis.go and pkg/controlplane/apiserver/aggregator.go. Honor runtime overrides and keep unresolved admission checks fail-closed.
- [ ] T011 Wire matching exclusions and peer configuration flags plus controller refresh validation per contracts/api.md in cmd/kube-apiserver/app/options/options.go, cmd/kube-controller-manager/app/options/options.go and pkg/controller/apis/config/types.go. Propagate through component config defaults and conversions.
- [ ] T012 Configure view, edit, admin and least-privilege controller service account permissions in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go. Isolate fetch and verify audit identity with T003.
- [ ] T013 Register the gated, independently selectable controller in cmd/kube-controller-manager/names/controller_names.go and cmd/kube-controller-manager/app/secretsharing.go. Implement discovery checks, cancellation on withdrawal, bounded workers and retry reset in pkg/controller/secretsharing/controller.go.

**Checkpoint** Verify API discovery and authorization with workers idle before enabling delivery paths.

## Phase 3: US1 — Share and rotate a team credential (P1, MVP)

**Independent test** Publish two of three keys, rename one, mount both teams' copies and deny a third team. Rotate after delisting, then verify retention and selective cleanup.

### Tests

- [ ] T014 [P] [US1] Cover immediate grants, selector and exclusion precedence, trusted bootstrap boundaries, namespace recreation, dry-run, mutation, apply and binding tampering in test/integration/secretsharing/binding_test.go.
- [ ] T015 [P] [US1] Exercise the independent test plus missing and replaced exports, last-import removal, claim races, adopted and replaced targets and restart during cleanup in test/integration/secretsharing/pull_test.go.
- [ ] T016 [P] [US1] Test missing and withdrawn keys, collisions, Secret type compatibility, immutable copies and recovery in pkg/controller/secretsharing/projection_test.go.

### Implementation

- [ ] T017 [US1] Implement shared eligibility and expiry calculations in pkg/apis/sharing/eligibility.go per data-model.md (Namespace.metadata.name, Namespace.metadata.labels, Namespace.metadata.annotations, Namespace.metadata.creationTimestamp, SecretExport.spec.consumers.namespaceSelector, SecretExport.spec.consumers.namespaces). Verify operator policy prevents self-issued grants in T014.
- [ ] T018 [US1] Authorize source get on publication writes and target create and named adoption update on import creation in pkg/registry/sharing/secretexport/storage.go and pkg/registry/sharing/secretimport/storage.go. After mutation resolve fresh references, return field errors or actionable Forbidden and persist server bindings per data-model.md (SecretImport.metadata.annotations, SecretExport.metadata.uid, Namespace.metadata.uid). Wire stores in pkg/registry/sharing/rest/storage_sharing.go.
- [ ] T019 [US1] Protect claim changes by controller identity behind the gate in pkg/registry/core/secret/strategy.go and pkg/registry/core/configmap/strategy.go per data-model.md (Secret.metadata.annotations, Secret.metadata.labels, ConfigMap.metadata.annotations, ConfigMap.metadata.labels).
- [ ] T020 [US1] Implement selection before mapping and atomic Secret validation in pkg/controller/secretsharing/projection.go per data-model.md (SecretExport.spec.keys, SecretImport.spec.keyMappings, Secret.type, Secret.data, Secret.immutable).
- [ ] T021 [US1] Serialize destination writes, arbitrate active and stale claims, reread conflicts and preserve unrelated metadata during creation or approved adoption in pkg/controller/secretsharing/claims.go per data-model.md (Secret.metadata.uid, Secret.metadata.resourceVersion, Secret.metadata.ownerReferences, Secret.metadata.annotations, Secret.metadata.labels, SecretImport.status.targetUID, SecretImport.status.origin).
- [ ] T022 [US1] Implement pre-write finalization, interrupted claim recovery, preconditioned cleanup and retry in pkg/controller/secretsharing/finalizer.go per data-model.md (SecretImport.metadata.finalizers, SecretImport.status.targetUID, SecretImport.status.origin).
- [ ] T023 [US1] Record pending, verified success, actionable failures and separate adoption transitions in pkg/controller/secretsharing/status.go per data-model.md (SecretImport.status.conditions, SecretImport.status.conditions[].type, SecretImport.status.conditions[].status, SecretImport.status.conditions[].reason, SecretImport.status.conditions[].message, SecretImport.status.conditions[].observedGeneration, SecretImport.status.conditions[].lastTransitionTime, SecretImport.status.lastSyncTime, SecretImport.status.sourceResourceVersion).
- [ ] T024 [US1] Batch and merge local usage with conflict retries in pkg/controller/secretsharing/consumers.go per data-model.md (SecretExport.status.consumers, SecretExport.status.consumers[].clusterID, SecretExport.status.consumers[].namespace, SecretExport.status.consumers[].namespaceUID, SecretExport.status.consumers[].listed, SecretExport.status.consumers[].lastSyncTime).
- [ ] T025 [US1] Connect metadata watches, source/export UID/destination indexes, namespace changes, delayed expiry and five-minute rescans in pkg/controller/secretsharing/controller.go and pkg/controller/secretsharing/pull.go. Ignore status-only triggers, check live parents and bound identities before writes, continue delisted pulls and retain copies on missing exports.
- [ ] T026 [US1] Verify mounted files and rotation with unchanged Pod specs in test/e2e/common/storage/secretsharing.go using manifests.

## Phase 4: US2 — Replace a fleet replicator (P1)

**Independent test** Adopt an existing registry Secret without a UID change, deliver to a new consenting namespace within ten minutes, skip excluded and unconsenting namespaces and retain copies after withdrawal.

- [ ] T027 [P] [US2] Test the independent scenario, conflicting owners, grant loss mid-batch and stale claim recovery in test/integration/secretsharing/push_test.go.
- [ ] T028 [P] [US2] Add uninterrupted registry pull and adoption Event checks in test/e2e/common/storage/secretsharing_push.go.
- [ ] T029 [US2] Implement push matching and target resolution in pkg/controller/secretsharing/push.go per data-model.md (Namespace.metadata.labels, SecretExport.spec.mode, SecretExport.spec.push.targetName, SecretExport.spec.push.kind). Recheck consent before each write and deactivate withdrawn claims without destination mutation.
- [ ] T030 [US2] Connect namespace fan-out, single source read per batch, cancellation on changes and active usage reporting in pkg/controller/secretsharing/controller.go and pkg/controller/secretsharing/consumers.go. Report push failures through Events and data-model.md (SecretExport.status.conditions).

## Phase 5: US5 — Diagnose a stale copy (P1)

**Independent test** Use viewer credentials and seeded healthy, missing, denied and unreachable states. Check pending output, preserved success history and remediation while Secret and fetch access remain denied.

- [ ] T031 [P] [US5] Test both create commands against contracts/api.md including repeated maps, invalid combinations, namespace, dry-run and output in staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing_test.go.
- [ ] T032 [P] [US5] Test viewer output and consumer rows with fixture states in staging/src/k8s.io/kubectl/pkg/describe/sharing_test.go.
- [ ] T033 [P] [US5] Test metric labels, stale series removal, audit attribution, Event transitions and synthetic sentinel redaction in test/integration/secretsharing/diagnostics_test.go.
- [ ] T034 [US5] Implement and register both contract commands with typed clients in staging/src/k8s.io/kubectl/pkg/cmd/create/create_sharing.go and staging/src/k8s.io/kubectl/pkg/cmd/create/create.go.
- [ ] T035 [US5] Register both describers in staging/src/k8s.io/kubectl/pkg/describe/describe.go and render references, destinations, conditions, pending or success details and usage in staging/src/k8s.io/kubectl/pkg/describe/sharing.go.
- [ ] T036 [US5] Centralize safe reason and remediation mapping for status, Events and logs in pkg/controller/secretsharing/status.go. Register and instrument all four contracts/api.md metrics in pkg/controller/secretsharing/metrics.go including the remote attempt recorder for US4.

## Phase 6: US3 — Supply a trust bundle (P2)

**Independent test** Renew a certificate-only export in pull and push modes. Verify text-only output, private key omission and retention on invalid UTF-8.

- [ ] T037 [P] [US3] Exercise renewal, invalid text recovery, immutable targets, binaryData clearing and existing ConfigMap conflicts in test/integration/secretsharing/configmap_test.go.
- [ ] T038 [P] [US3] Verify workload consumption and local reader permissions in test/e2e/common/storage/secretsharing_configmap.go.
- [ ] T039 [US3] Add text projection and atomic replacement in pkg/controller/secretsharing/projection.go per data-model.md (ConfigMap.data, ConfigMap.binaryData, ConfigMap.immutable).
- [ ] T040 [US3] Route ConfigMap reads, watches, claims and cleanup through pkg/controller/secretsharing/controller.go, pkg/controller/secretsharing/claims.go and pkg/controller/secretsharing/finalizer.go per data-model.md (ConfigMap.metadata.uid, ConfigMap.metadata.resourceVersion, ConfigMap.metadata.ownerReferences, ConfigMap.metadata.annotations, ConfigMap.metadata.labels). Verify kind-specific authorization in T037.

## Phase 7: US4 — Import from a peer cluster (P2)

**Independent test** Create offline, connect two TLS clusters, rotate within 120 seconds, withdraw each grant independently and restore connectivity without resubmission. Confirm denial releases no data.

- [ ] T041 [P] [US4] Test contracts/peer.md POST authentication, grant checks before source reads, selected bytes, acknowledgments and observation expiry in pkg/registry/sharing/secretexport/fetch_test.go.
- [ ] T042 [P] [US4] Test contracts/peer.md trust roots, approved fingerprints, redirect boundaries, time and size limits, response mapping and safe diagnostics in pkg/controller/secretsharing/peer_test.go.
- [ ] T043 [P] [US4] Exercise the independent test with two API servers, duplicate namespace names, viewer diagnostics and remote metrics in test/integration/secretsharing/peer_test.go.
- [ ] T044 [US4] Parse and validate operator-only pair configuration in pkg/apis/sharing/peerconfig/config.go and connect T011 options to both binaries. Document dedicated certificate identity and fetch-only RBAC in specs/001-share-secrets/quickstart.md.
- [ ] T045 [US4] Implement nonpersistent fetch storage in pkg/registry/sharing/secretexport/fetch.go and register in pkg/registry/sharing/rest/storage_sharing.go. Derive caller from authentication, check live grants per data-model.md (SecretExport.spec.consumers.peers[].clusterID, SecretExport.spec.consumers.peers[].namespaces) and return only selected data or safe protocol failures.
- [ ] T046 [US4] Merge receipt-time activity and delayed success acknowledgments with local usage in pkg/registry/sharing/secretexport/fetch.go and pkg/controller/secretsharing/consumers.go per data-model.md (SecretExport.status.consumers[].namespaceUID, SecretExport.status.consumers[].clusterID, SecretExport.status.consumers[].listed, SecretExport.status.consumers[].lastSyncTime). Persist expiry bookkeeping without payloads and expire idle observations per contracts/peer.md.
- [ ] T047 [US4] Implement bounded TLS POST and manual redirect validation before attaching credentials on every hop in pkg/controller/secretsharing/peer.go per data-model.md (SecretImport.spec.remote.server, SecretImport.spec.remote.clusterID, SecretImport.spec.remote.caBundle). Apply protocol sanitization and record each attempt.
- [ ] T048 [US4] Bind remote imports offline in pkg/registry/sharing/secretimport/storage.go per data-model.md (SecretImport.metadata.annotations, Namespace.metadata.uid). Schedule staggered refresh and bounded retries in pkg/controller/secretsharing/remote.go and pkg/controller/secretsharing/controller.go using live identity, previous success and shared projection, cleanup and diagnostics.

## Phase 8: Polish and cross-cutting concerns

- [ ] T049 [P] Exercise controller opt-out, API withdrawal, finalizer drain, gate shutdown, retention and restart in test/integration/secretsharing/rollout_test.go.
- [ ] T050 [P] Benchmark 4,100 destinations for both registry and CA rotations in test/integration/secretsharing/scale_test.go. Measure object size, queue delay, throttling, API load and destination latency separately from status convergence.
- [ ] T051 Tune bounded concurrency, QPS, burst and status batching from T050 in pkg/controller/secretsharing/controller.go and pkg/controller/secretsharing/consumers.go. Repeat SC-001 and SC-002 measurements.
- [ ] T052 Run make update, review generated diffs, run make verify and the package and integration commands in specs/001-share-secrets/quickstart.md plus affected core, kubectl, RBAC and workload suites. Exercise all quickstart scenarios with built binaries.
- [ ] T053 Record rollout order, rollback, trusted namespace policy, ConfigMap readership and pilot evidence in specs/001-share-secrets/quickstart.md. Track SC-001–006 separately including four-team signing, unchanged workloads, 30-day per-UID failure durations including outages, four viewer diagnoses, v1.40 retirement readiness and three project guides by v1.41. Mark pending external outcomes explicitly.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US5}. US3 needs US1 and US2 for both modes. US4 needs US1 and US5 and should rerun US3 coverage for remote text. All stories → polish. Complete P1 before P2. Run each story's tests before implementation and again at its checkpoint. Use manifests until US5. Serialize shared controller and status edits.

## Parallel examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T014, T015 and T016 cover admission, lifecycle and projection separately |
| US2 | T027 and T028 split registry integration and workload checks |
| US5 | T031–T033 split CLI, describe and telemetry fixtures |
| US3 | T037 and T038 split API and workload checks |
| US4 | T041–T043 split serving, client transport and two-cluster tests |

## Implementation strategy

Validate the manifest-based US1 MVP through T026 on a disposable cluster. Add fleet migration and viewer tooling incrementally, then text and peer delivery. Keep the alpha disabled outside controlled tests until all delivery paths and rollback pass. Treat pilot observations separately from automated results.
