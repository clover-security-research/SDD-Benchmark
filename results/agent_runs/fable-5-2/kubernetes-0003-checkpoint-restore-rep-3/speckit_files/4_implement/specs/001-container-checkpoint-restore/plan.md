# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn the kubelet's node-local `/checkpoint` endpoint into a namespaced API: `ContainerCheckpoint`, `CheckpointStore` and `ClusterCheckpointStore` in a new group `checkpoint.k8s.io/v1alpha1`, a `restoreFrom` field on containers, and an archive download subresource, all behind the alpha gate `ContainerCheckpointAPI`.

Approach (details and alternatives in [research.md](research.md)):

- **kube-apiserver** serves the new group, validates, and hosts a new admission plugin that does the purpose, Migration, hold and import-confinement checks. It streams archive downloads from the store.
- **kube-controller-manager** gets two controllers. `containercheckpoint-controller` accepts or fails requests, assigns them to the Pod's node, handles imports, TTL, forensic retention, archive deletion and the Pod deletion that ends a Migration. `checkpointstore-controller` probes stores and reports diagnostics.
- **kubelet** watches checkpoints assigned to it, captures through the existing CRI `CheckpointContainer`, pushes the archive as an OCI artifact and reports status. For `restoreFrom` it checks entitlement, fetches and verifies the archive, compares the archive's recorded security settings and mounts with the admitted Pod, and creates the container through a new CRI field.
- **Node authorizer and NodeRestriction** let a node see a checkpoint, its store and the store's Secret only while it has a capture assigned or an entitled restoring Pod bound.
- **One in-tree registry client** (`pkg/checkpoint/registry`) is shared by all three binaries. In the control plane it refuses connections to blocked destinations at dial time on every hop.
- **Job controller** gains an opt-in preemption hook built on the existing eviction-responder API.
- **kubectl** gains `checkpoint create` and `checkpoint download`.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27.0`; `.go-version`: 1.27.4). Protobuf for the CRI.

**Primary Dependencies**: Existing in-tree libraries only: `k8s.io/apiserver` (generic registry, admission, authorizer), `k8s.io/client-go` informers and workqueues, `k8s.io/component-base` (feature gates, metrics), `k8s.io/cri-api`, `pkg/credentialprovider`. Already vendored and now used: `github.com/opencontainers/image-spec`, `github.com/opencontainers/go-digest`, `github.com/opencontainers/runtime-spec`, `github.com/distribution/reference`. No new vendored module (research R4).

**Storage**: etcd through the generic registry for the three new kinds. Archives live in OCI registries. On nodes: a transient capture directory and a bounded digest-keyed cache under the kubelet root directory.

**Testing**: `go test` through `make test`; integration tests with a real API server through `make test-integration` (`test/integration/containercheckpoint`, in-process TLS registry); node e2e (`test/e2e_node`) and cluster e2e (`test/e2e`) labelled with the feature; `make verify`.

**Target Platform**: Linux control plane and Linux nodes with CRIU and a CRI runtime that supports checkpoint and the new restore field. On other platforms and runtimes captures fail with `CaptureFailed` and restores with `RestoreFailed`.

**Project Type**: Change to an existing multi-binary system (kube-apiserver, kube-controller-manager, kubelet, kubectl) plus published staging modules (`k8s.io/api`, `k8s.io/client-go`, `k8s.io/cri-api`, `k8s.io/kubectl`).

**Performance Goals**: Store status reflects a probe within 60 s of create/update, 10 s per probe (FR-023). Archive of a deleted checkpoint gone within 1 h when the store is reachable (SC-010). Archive transfer is streamed with constant memory in kubelet and API server; archives up to 64 GiB.

**Constraints**: Off by default with no effect when off (FR-001). Existing `/checkpoint` endpoint unchanged (FR-002). No node access for users. Credentials never in status, events, logs or metrics. Control-plane connections to stores are destination-checked at every hop. A restore never yields settings other than those of the admitted Pod and never falls back to a cold start. Generated files, `go.mod` and vendor are changed only by the repository's scripts.

**Scale/Scope**: Three new kinds, one new core field, one Job field, one CRI field and feature flag, one admission plugin, two controllers, one kubelet manager, node-authorizer and bootstrap-RBAC changes, one kubectl command group. Expected order of magnitude: hundreds of checkpoints per namespace (bounded by object-count quota), one capture at a time per node by default, tens of stores per cluster.

**Open items**: no `NEEDS CLARIFICATION` remains. Decisions taken without an owner are marked **[confirm]** in [research.md](research.md) (R2, R9, R10, R12, R14, R15).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so there are no ratified principles to gate on. The gates below are taken from `AGENTS.md`, the project's binding guidance (research R21).

| Gate (from `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|
| Generated files are read-only | PASS | PASS | Types, proto and tags are hand-written; `zz_generated.*`, `generated.pb.go`, `api.pb.go`, OpenAPI, clients, listers, informers, apply configurations and API docs come from `make update`. |
| `go.mod`/`go.work`/vendor are generated | PASS | PASS | No new module. Already-vendored modules newly imported from another staging repo are wired with `hack/update-vendor.sh`, never `go mod tidy`. |
| Staging is the source of truth; staging never imports `k8s.io/kubernetes` | PASS | PASS | API types in `staging/src/k8s.io/api/checkpoint`, CRI in `staging/src/k8s.io/cri-api`, kubectl in `staging/src/k8s.io/kubectl`. The registry client stays in `pkg/checkpoint/registry`; kubectl download uses only the REST subresource. |
| Boilerplate header on every `.go` file | PASS | PASS | Applies to all new files; checked by `make verify`. |
| Focused, reviewable changes | PASS (with plan) | PASS | Large feature, split into the independently mergeable slices in "Delivery slices" below, each with its own tests. |
| Relevant tests, no trivial ones | PASS | PASS | Tests target validation, authorization, the security checks and controller state machines; see "Testing strategy". |
| Comments explain why; actionable error messages | PASS | PASS | Every failure has a named reason and a message saying what to change; reasons are listed in [data-model.md](data-model.md). |
| Package names lowercase, single word, match directory | PASS | PASS | `checkpoint`, `registry`, `containercheckpoint`, `checkpointstore`. |
| PR hygiene (AI disclosure, no `@mentions`/`fixes #`, no `Co-authored-by`, squash fixups) | n/a here | n/a here | Applies when commits and PRs are made; recorded so the implement step follows it. |

Result: no violations. Nothing to justify in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R21
├── data-model.md        # Phase 1: kinds, fields, rules, transitions, configuration
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── rest-api.md           # resources, subresources, outcomes, events
│   ├── authorization.md      # default roles, admission checks, node access
│   ├── cri.md                # ContainerConfig.restore, RuntimeFeatures.container_restore
│   ├── registry-artifact.md  # artifact format, protocol subset, transport rules
│   └── kubectl.md            # kubectl checkpoint create / download
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

New directories are marked `+`; everything else is an existing file or package that changes.

```text
staging/src/k8s.io/api/
├── checkpoint/v1alpha1/                 + types.go, register.go, doc.go (generated: deepcopy, proto, …)
├── core/v1/types.go                       Container.RestoreFrom, annotation key, waiting reasons
└── batch/v1/types.go                      JobSpec.CheckpointPolicy

staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto     ContainerRestore, RuntimeFeatures.container_restore
staging/src/k8s.io/client-go/                                generated clientset, informers, listers, applyconfigurations
staging/src/k8s.io/kubectl/pkg/
├── cmd/checkpoint/                      + create.go, download.go
├── cmd/cmd.go                             register the command group
├── cmd/patch, cmd/get                     accept the `retention` subresource
└── describe/                              describers for the three kinds

pkg/apis/
├── checkpoint/                          + types.go, register.go, install/, v1alpha1/ (defaults, conversion), validation/
├── core/types.go, core/validation/        restoreFrom rules; policy annotation values and immutability
└── batch/types.go, batch/validation/      checkpointPolicy rules

pkg/api/pod/util.go                        drop restoreFrom when the gate is off
pkg/api/job/                               drop checkpointPolicy when the gate is off
pkg/features/kube_features.go              ContainerCheckpointAPI

pkg/registry/checkpoint/                 +
├── containercheckpoint/                   strategy.go (spec/status/retention), storage/ (incl. archive REST)
├── checkpointstore/
├── clustercheckpointstore/
└── rest/                                  storage provider
pkg/controlplane/instance.go               install the storage provider
pkg/controlplane/apiserver/options/        download concurrency and store CIDR flags
pkg/printers/internalversion/              table columns
pkg/kubeapiserver/options/plugins.go       register the admission plugin

pkg/checkpoint/                          + shared, imported by apiserver, controller-manager and kubelet
├── registry/                              OCI client, token flow, guarded transport, error classification, URL sanitizing
├── artifact/                              manifest build/parse, annotations, reference and confinement helpers
└── policy/                                opt-out evaluation, entitlement, hold computation (one implementation for all callers)

pkg/controller/
├── containercheckpoint/                 + controller, config/, metrics/
├── checkpointstore/                     + controller, config/, metrics/
└── job/                                   preemption hook, restoreFrom on replacement Pods
cmd/kube-controller-manager/
├── app/checkpoint.go                    + controller descriptors
├── app/options/                           options for both controllers
└── names/controller_names.go

plugin/pkg/admission/
├── containercheckpoint/                 + admission.go
└── noderestriction/admission.go           node status-update limits
plugin/pkg/auth/authorizer/node/           graph.go, graph_populator.go, node_authorizer.go
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   policy.go, controller_policy.go, testdata

pkg/kubelet/
├── containercheckpoint/                 + manager.go (capture), restore.go, cache.go, settings.go (archive vs Pod comparison), metrics
├── kubelet.go                             start the manager, create directories, cleanup on start
├── kuberuntime/                           startContainer restore path, restart suppression after Migration, config generation with `restore`
├── apis/config/                           KubeletConfiguration.containerCheckpoint (+ versioned types, defaults, validation)
├── events/, container/                    event and waiting reasons
└── kubelet_node_declared_features.go      declare the feature
staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/   + containercheckpointapi

test/
├── integration/containercheckpoint/     + API, admission, authz, controllers, download, audit, against a fake registry
├── integration/auth/, integration/node/   node authorizer cases
├── e2e_node/                              capture and restore against a real runtime
├── e2e/node/ or e2e/apps/                 cluster flows incl. Job hook
└── e2e/feature/, compatibility_lifecycle/ feature label, versioned feature list

api/                                       generated OpenAPI and discovery fixtures
```

**Structure Decision**: No new top-level layout. Each piece goes where its counterpart for existing APIs lives (`pkg/apis/<group>`, `pkg/registry/<group>`, `pkg/controller/<name>`, `plugin/pkg/admission/<name>`, `staging/src/k8s.io/...`), using `lifecycle.k8s.io` and `PodCertificateRequest` as the closest precedents. The only new shared location is `pkg/checkpoint`, for code that the API server, controller-manager and kubelet must run identically (registry transport, artifact format, policy evaluation).

## Component responsibilities

| Concern | Where | Notes |
|---|---|---|
| Schema, defaults, validation, immutability | `pkg/apis/checkpoint`, `pkg/registry/checkpoint/*/strategy.go` | Per-subresource strategies: main, `status`, `retention`. |
| Purpose, Migration, hold, import confinement, single default store, Pod UID stamping | admission plugin `ContainerCheckpoint` | Secondary authorization via the API server's authorizer. |
| Accept/fail, assign, serialize, time out | `containercheckpoint-controller` | Writes `status.nodeName`, `status.podUID`. |
| Capture, hash, push, clean up, stop for Migration | kubelet `containercheckpoint` manager | Re-checks UID and opt-out against its own Pod copy. |
| Probe and diagnostics | `checkpointstore-controller` | Guarded transport. |
| Import | admission (confinement) + controller (manifest read) | No capture, no node. |
| Restore | kubelet `kuberuntime` + `containercheckpoint` | Entitlement → fetch → digest → settings/mounts → CRI. |
| Node scoping | node authorizer graph + `NodeRestriction` | Read scope and status-write scope. |
| TTL, retention date, archive deletion | `containercheckpoint-controller` | Finalizer for cleanup; hold is not a finalizer. |
| Download | `containercheckpoints/archive` REST in kube-apiserver | Concurrency-limited, streamed. |
| Job preemption | `pkg/controller/job` | Eviction responder; restoreFrom on the replacement. |
| Roles | bootstrap policy | Gate-conditional. |
| CLI | `kubectl checkpoint` | Digest-verifying download. |

## Requirement coverage

| Requirements | Design element |
|---|---|
| FR-001, FR-002 | Gate plus alpha group enablement; field dropping; gate-conditional roles, controllers, plugin and kubelet manager; the node endpoint is not modified (R1, R2) |
| FR-003–FR-006 | Controller acceptance and kubelet capture via `CheckpointContainer`, which leaves the container running (R3, R7) |
| FR-007 | Oldest-first assignment per (Pod UID, container) plus a kubelet per-container lock (R7) |
| FR-008 | Single-layer artifact holding the unmodified archive (R5) |
| FR-009 | Root-only 0700 capture directory, removed on success, failure and kubelet start (data model) |
| FR-010 | Size check before upload in the kubelet; manifest size check for imports (R7, R16) |
| FR-011 | Object-count `ResourceQuota`; kubelet `maxConcurrentCaptures` (R7) |
| FR-012–FR-014 | Annotation evaluated fail-closed by controller and kubelet for every purpose; Pod update validation (R19) |
| FR-015 | Kubelet stops the container only after a confirmed push; nothing on failure (R15) |
| FR-016 | Admission checks `delete` on the Pod (R9) |
| FR-017 | `JobSpec.checkpointPolicy.onPreemption`, eviction responder (R15) |
| FR-018, FR-019 | RBAC table; `storeName` is same-namespace only, empty means the default; single-default check (R9, data model) |
| FR-020 | HTTPS-only client, `caBundle` or system roots, no insecure option (registry contract) |
| FR-021 | Namespace Secret for namespace stores; node keyring and a system-namespace Secret for the default store; per-namespace path (R5, R6) |
| FR-022 | Node authorizer edges and `NodeRestriction` (R8) |
| FR-023–FR-025, FR-027 | Probe sequence, conditions, error classification, sanitizing (R11) |
| FR-026 | Dial-time destination check on every hop; operator CIDR flags (R10) |
| FR-028–FR-031 | Import path, confinement at admission and in the controller, `status.imported`, bounded summary (R16) |
| FR-032–FR-034 | `restoreFrom` field; waiting reasons; no extra permission in the same namespace (R14) |
| FR-035, FR-036 | `spec.sharedWith`, evaluated in the node authorizer and the kubelet; forbidden on Forensic (R8, R14) |
| FR-037 | Digest check before use; bounded cache consulted only after the entitlement check (R14) |
| FR-038–FR-040, FR-042 | Kubelet comparison of archive vs generated config, plus the CRI contract; no admission change (R12, R13) |
| FR-041 | Runtime feature detection; restore errors never fall through to a normal start (R12, R14) |
| FR-043, FR-044 | `containercheckpoints/forensic` permission; `checkpoint-responder` rules (R9) |
| FR-045–FR-048 | `retentionSeconds`, `status.retainUntil`, `retention` subresource, DELETE refused under hold (R17) |
| FR-049 | TTL handling in the controller (R17) |
| FR-050, FR-051 | Cleanup finalizer on captured checkpoints only (R17) |
| FR-052 | Update validation (R17) |
| FR-053–FR-056 | `archive` subresource, its own permission, kubectl verification, concurrency flag (R18) |
| FR-057 | Bootstrap policy (authorization contract) |
| FR-058–FR-061 | kubectl commands, metrics, events, audit test (R20) |

Edge cases in the spec map to: UID matching (R7), timeouts (R7), store reasons (R7, R11), size limit (R7), waiting reasons (R14), authorizer edges that disappear when sharing is withdrawn (R8), digest check (R14, R18), hold at admission (R9), cleanup retries (R17), gate-off behaviour (R14).

## Delivery slices

Ordered by the spec's priorities. Each is a reviewable change set that builds and passes its own tests; `/speckit-tasks` breaks them down.

| # | Slice | Stories | Depends on |
|---|---|---|---|
| 1 | Gate, API group types, validation, registry storage, generated code, printers | all | — |
| 2 | `pkg/checkpoint/registry` (client, guarded transport, classification) and `pkg/checkpoint/artifact` | 1, 4, 6 | — |
| 3 | Admission plugin, bootstrap roles, opt-out validation on Pods | 1, 2, 5 | 1 |
| 4 | Node authorizer graph and `NodeRestriction` | 1, 3 | 1 |
| 5 | `checkpointstore-controller` (probe, diagnostics) | 4 | 1, 2 |
| 6 | `containercheckpoint-controller`: accept, assign, time out, TTL, cleanup | 1, 2 | 1, 2, 3 |
| 7 | Kubelet capture manager and kubelet configuration | 1, 2 | 2, 4, 6 |
| 8 | Download subresource and `kubectl checkpoint create/download` | 1 | 1, 2, 3 |
| 9 | CRI additions, `restoreFrom` field, kubelet restore path, cache, node-declared feature | 3 | 2, 4 |
| 10 | Forensic: purpose permission, retention subresource, hold | 5 | 3, 6 |
| 11 | Import | 6 | 3, 6, 9 |
| 12 | Migration stop, Job hook | 7 | 6, 7, 9 |
| 13 | Metrics, events audit, e2e, feature documentation fixtures | all | all |

Slices 1–8 deliver P1 (capture, download, opt-out) and are usable on their own. Slice 2 has no dependency and can start in parallel with slice 1.

## Testing strategy

- **Unit**: API validation and update rules (table-driven, including every immutable field and the Forensic exclusions); admission plugin with a fake authorizer; node authorizer graph (edges appear and disappear with assignment, binding, sharing, terminal phase); `NodeRestriction` field limits; registry client against `httptest` TLS servers, including redirect and token-realm hops to blocked addresses, DNS answers that change between lookups, non-registry bodies, and credential leakage checks on every error string; artifact parsing with hostile manifests; kubelet settings and mount comparison with archives recording root, privileged, extra capabilities, host namespaces and undeclared host-path mounts; cache bounds; controller state machines with fake clients and fake clocks; kubectl download with matching and mismatching digests.
- **Integration** (`test/integration/containercheckpoint`): real API server and controllers, in-process registry, simulated kubelet using node credentials. Covers RBAC for the four roles, purpose permissions, hold versus namespace admin and namespace deletion, import confinement, quota, download permission and concurrency limit, audit entries, gate-off behaviour, node credential scope (a node cannot read an unshared checkpoint or its store Secret).
- **Node e2e**: capture and restore with a real runtime, opt-out, mismatch refusal, no cold start on failure, capture directory cleanup.
- **Cluster e2e**: cross-namespace restore through a Deployment, Job preemption hook.
- **Not automated**: SC-002, SC-003, SC-011 (partner measurements).
- **Verification**: `make verify` for generated code, boilerplate, feature-gate lists, API rules and import restrictions.

## Risks

| Risk | Mitigation |
|---|---|
| No released runtime implements `ContainerConfig.restore` yet | Kubelet refuses to restore without the runtime feature flag, so behaviour is safe; restore e2e uses a patched runtime; raise with sig-node early (R12) |
| Gate version differs from the spec's 1.39 | One literal to change at the version bump (R2) |
| Archive formats differ between runtimes, so the recorded-settings reader may not find a spec | Missing or unreadable recorded settings fail the restore; the CRI contract is the second layer (R13) |
| Control-plane flags for allowed CIDRs drift between the two binaries | Documented; integration test starts both from one option set (R10) |
| The Job hook depends on another alpha feature | The hook is inert without `EvictionRequestAPI`; documented limit (R15) |
| Controllers gain cluster-wide `get` on Secrets | Limited to the two checkpoint controllers; they read only Secrets named by stores; noted for sig-auth review |
| A node holds one credential for the whole default store | Accepted for Alpha in the spec; namespace stores are the answer for stricter tenants |

## Complexity Tracking

No Constitution Check violations, so nothing to justify.
