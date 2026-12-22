# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-api` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-api/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn the kubelet's node-local `/checkpoint` endpoint into a namespaced, RBAC-governed API so workload owners can capture a container, store the archive in an OCI registry, download it, and restore it into new Pods — without node access — while treating archive *read* as Secret-read and archive *restore* as running the workload.

Technical approach (details in [research.md](./research.md)):

- New alpha API group **`checkpoint.k8s.io/v1alpha1`** with `ContainerCheckpoint` (+`/status`, +`/archive`), `CheckpointStore` (+`/status`), `ClusterCheckpointStore` (+`/status`) and `CheckpointRestoreGrant`, wired the same way the recent `lifecycle.k8s.io` group was added (types in `staging/src/k8s.io/api`, internal types/validation in `pkg/apis`, storage in `pkg/registry`).
- New optional field **`Container.restoreFrom`** in `core/v1` (regular containers only), dropped when the gate is off.
- New feature gate **`ContainerCheckpointAPI`** (alpha 1.39, default off) declared dependent on `ContainerCheckpoint`.
- **kube-controller-manager**: a `containercheckpoint` controller (node assignment, fast policy check, import, TTL/retention, archive deletion, Migration follow-up) and a `checkpointstore-prober` controller; Job controller gains an opt-in migration hook built on the existing `EvictionRequest` responder mechanism.
- **kubelet**: a checkpoint worker that captures via the existing CRI `CheckpointContainer`, uploads the archive as an OCI artifact, and a restore path in `kuberuntime` that fetches, digest-verifies, inspects (security settings, image) and hands the verified local archive to the runtime through `CreateContainer`.
- **Shared node/control-plane library** `pkg/checkpoint/...`: minimal OCI distribution client, SSRF-safe dialer/redirect policy, archive inspector and security comparison, response-body sanitizer.
- **Authorization**: RBAC aggregation for `view`/`edit`/`admin`, new `checkpoint-responder` ClusterRole with custom verb `forensic`; new admission plugin `ContainerCheckpoint` (forensic checks, holds, defaults, cross-namespace restore grant at Pod create); node authorizer graph + `NodeRestriction` extended for checkpoints/stores.
- **kubectl**: new `kubectl checkpoint` command (capture, `--forensic`, `--retain`, `--migrate`, `download` with digest verification).

## Technical Context

**Language/Version**: Go 1.27 (repo `go.mod`: `go 1.27.0`); Protobuf for API/CRI serialization (generated, never hand-edited)

**Primary Dependencies**: In-tree only — `k8s.io/apiserver` generic registry, `client-go` informers/workqueues, `component-base` feature gates/metrics, `cri-api` (existing `CheckpointContainer`, `CreateContainer`), vendored `github.com/opencontainers/{go-digest,image-spec,runtime-spec}` and `github.com/distribution/reference`. No new third-party modules (see research R-3).

**Storage**: etcd via generic registry for new objects; OCI registries (namespace or cluster default store) for archives; node-local archive cache under `/var/lib/kubelet/checkpoints/` keyed by digest

**Testing**: `go test` unit tests (`make test WHAT=...`), integration tests (`make test-integration WHAT=./test/integration/containercheckpoint`), node e2e (`test/e2e_node/checkpoint_container.go` extended), e2e (`test/e2e/node`), `make verify` (codegen, API rules, RBAC fixtures, featuregate lists)

**Target Platform**: Linux nodes with a CRI runtime supporting checkpoint (containerd ≥ 2.0, CRI-O ≥ 1.25) and CRIU; control plane on any supported platform. Windows nodes: feature not supported (kubelet reports `RestoreFailed`/capture `Failed` with `UnsupportedPlatform`).

**Project Type**: Distributed system component changes (API server, controller manager, kubelet, kubectl, admission, authorizer) inside the Kubernetes monorepo

**Performance Goals**: 3 GiB capture→downloadable in < 5 min on healthy registry (SC-001); restore-to-ready < 30 s for partner workload (SC-003); store `Ready` reported ≤ 60 s (SC-005); one registry fetch per node per digest (US4-AC8)

**Constraints**: Streaming everywhere (no full buffering of archives in apiserver or kubelet memory); max archive 64 GiB default; probe timeout 10 s; HTTPS only; destination restrictions on every dial/redirect; zero behaviour change when gate off (SC-010); metric labels never carry tenant free text

**Scale/Scope**: Alpha; ~4 new API kinds, 1 core API field, 2 new controllers + Job hook, 1 admission plugin, authorizer/NodeRestriction changes, kubelet capture/restore, 1 kubectl command. Expected tens of checkpoints per namespace, low write QPS.

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R-1 … R-20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates are taken from the repository's `AGENTS.md` and standard Kubernetes API/KEP conventions:

| Gate | Source | Pre-research | Post-design |
|---|---|---|---|
| Generated files (`zz_generated.*`, `generated.pb.go`, clients, applyconfigs, openapi) produced only by `make update` | AGENTS.md | PASS — plan lists them as generated outputs only | PASS — data-model/contracts specify source types + markers; tasks must run `make update` |
| No `go mod tidy`; deps via `hack/pin-dependency.sh` | AGENTS.md | PASS — no new modules | PASS — registry client written in-tree (R-3) |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | AGENTS.md | PASS | PASS — public types in `staging/src/k8s.io/api/checkpoint`; kubectl uses only client-go/api; shared node/control-plane helpers live in `pkg/checkpoint` (not imported by staging) |
| Boilerplate header on every new `.go` file | AGENTS.md | PASS | PASS — noted in Project Structure |
| Focused, reviewable changes; meaningful tests | AGENTS.md | PASS — work split into independently landable slices by user story | PASS — see slice order below |
| Comments explain why; actionable error messages | AGENTS.md | PASS | PASS — contracts define every failure reason + message content |
| Feature gated, off by default, no change with gate off | K8s API/KEP policy, FR-001, SC-010 | PASS | PASS — drop-disabled-fields for `restoreFrom`, group not served, kubelet paths guarded |
| New API group follows API conventions (alpha `v1alpha1`, status subresource, conditions, declarative validation where available) | K8s API review | PASS | PASS |

No violations; Complexity Tracking lists only deliberate scope choices.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-api/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R-1 … R-20
├── data-model.md        # Phase 1 entities, fields, validation, state machines
├── quickstart.md        # Phase 1 validation scenarios
├── contracts/
│   ├── checkpoint-api.md         # checkpoint.k8s.io/v1alpha1 resources, subresources, conditions, reasons
│   ├── pod-restorefrom.md        # core/v1 Container.restoreFrom + admission/kubelet behaviour
│   ├── authorization.md          # RBAC aggregation, forensic verb, node authorizer, NodeRestriction
│   ├── oci-artifact.md           # archive artifact layout, media types, registry interactions
│   ├── kubectl-checkpoint.md     # CLI contract
│   ├── configuration.md          # feature gate, KCM/kubelet/admission config
│   └── observability.md          # events, metrics, audit
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
# Feature gate
pkg/features/kube_features.go                       # ContainerCheckpointAPI (alpha 1.39) + dependency on ContainerCheckpoint
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # regenerated

# Public API (staging = source of truth)
staging/src/k8s.io/api/checkpoint/v1alpha1/{doc,register,types}.go  # new group checkpoint.k8s.io
staging/src/k8s.io/api/core/v1/types.go                               # Container.RestoreFrom, ContainerRestoreSource, CheckpointReference
staging/src/k8s.io/api/roundtrip_test.go, staging/src/k8s.io/client-go/kubernetes/{scheme,fake}/register.go
# (clients, listers, informers, applyconfigurations, openapi, protobuf: generated by `make update`)

# Internal API, defaults, validation
pkg/apis/checkpoint/{doc,register,types}.go, install/, v1alpha1/{doc,register,defaults}.go
pkg/apis/checkpoint/validation/validation.go (+_test)
pkg/apis/core/types.go, pkg/apis/core/validation/validation.go        # restoreFrom validation
pkg/api/pod/util.go                                                    # dropDisabledPodFields for restoreFrom
hack/lib/init.sh, pkg/api/testing/install.go, pkg/controlplane/import_known_versions.go,
cmd/kube-apiserver/app/aggregator.go, pkg/kubeapiserver/default_storage_factory_builder.go,
pkg/kubectl/cmd/convert/import_known_versions.go, test/integration/etcd/data.go

# REST storage
pkg/registry/checkpoint/rest/storage_checkpoint.go
pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go,storage/archive.go}   # archive = Connecter streaming subresource
pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/checkpointrestoregrant/{strategy.go,storage/storage.go}
pkg/controlplane/instance.go                                         # register storage provider
pkg/printers/internalversion/printers.go                             # kubectl get columns

# Shared library (control plane + kubelet; never imported from staging)
pkg/checkpoint/destination/      # IP-class + CIDR policy, guarded net.Dialer, redirect policy, per-host credential binding
pkg/checkpoint/registryclient/   # minimal OCI distribution client: token flow, push (chunked), pull (stream), HEAD, DELETE, probe
pkg/checkpoint/registryclient/testing/   # in-process fake registry (httptest) used by unit/integration tests
pkg/checkpoint/archive/          # tar inspection: spec.dump/config.dump, process count, security settings extraction
pkg/checkpoint/security/         # compare archive settings vs effective container settings → exceeds/differs lists
pkg/checkpoint/sanitize/         # 1 KiB body excerpt, non-printable stripping, credential/token redaction

# Admission
plugin/pkg/admission/containercheckpoint/          # forensic authz, holds, finalizer protection, defaults, restore grant at Pod create
pkg/kubeapiserver/options/plugins.go               # register plugin (default-on, no-op when gate off)
plugin/pkg/admission/noderestriction/admission.go  # kubelet may only update status of checkpoints on its node

# Authorization
plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}   # checkpoint & store vertices, grant check
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (+ testdata/*.yaml)       # aggregation + checkpoint-responder + controller roles
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go

# Controllers (kube-controller-manager)
pkg/controller/containercheckpoint/                 # lifecycle, import, TTL/retention, archive GC, Migration follow-up
pkg/controller/containercheckpoint/storeprobe/      # CheckpointStore/ClusterCheckpointStore prober
pkg/controller/containercheckpoint/config/ (+v1alpha1)   # component config (intervals, TTLs, sizes, destinations)
pkg/controller/job/checkpoint_migration.go          # EvictionRequest responder hook for opted-in Jobs
cmd/kube-controller-manager/app/checkpoint.go, cmd/kube-controller-manager/names/controller_names.go,
cmd/kube-controller-manager/app/options/            # wiring + flags

# kubelet
pkg/kubelet/checkpoint/                    # capture worker (watch assigned checkpoints), per-container serialization, upload, cleanup
pkg/kubelet/checkpoint/restore/            # fetch/cache by digest, per-Pod re-authorization, inspection, comparison
pkg/kubelet/kuberuntime/kuberuntime_container.go   # restore branch in startContainer; RestoreFailed / CheckpointNotReady
pkg/kubelet/server/server.go               # legacy /checkpoint honours checkpoint.k8s.io/policy when gate on
pkg/kubelet/kubelet.go                     # wire worker, credential provider keyring for default store
pkg/kubelet/metrics/metrics.go
staging/src/k8s.io/kubelet/config/v1beta1/types.go, pkg/kubelet/apis/config/{types,validation}   # checkpointRestore config

# kubectl (staging)
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/{checkpoint.go,download.go} (+_test)
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go     # register command

# Tests
test/integration/containercheckpoint/      # API, admission, RBAC matrix, forensic holds, node authorizer, grants, prober SSRF
test/e2e_node/checkpoint_container.go      # capture/upload/restore/opt-out/security comparison on real runtime
test/e2e/node/container_checkpoint.go      # multi-node restore, cross-namespace grant, Job migration (feature-tagged)
```

**Structure Decision**: Follow the in-tree layout used by the most recent new API group (`lifecycle.k8s.io`, commit `fc558fb4e9f`): public types in staging, internal types/validation under `pkg/apis`, REST storage under `pkg/registry`, controllers under `pkg/controller`, kubelet logic in a new `pkg/kubelet/checkpoint` package plus a narrow hook in `kuberuntime`. Logic that must be identical in apiserver, controller manager and kubelet (registry client, destination policy, sanitization, archive inspection) goes into `pkg/checkpoint/*` so the SSRF and digest rules are implemented once.

### Delivery slices (independently reviewable, in order)

1. Feature gate + API group types/validation/storage + printers + RBAC aggregation (US1 objects exist; no behaviour).
2. `pkg/checkpoint/{destination,registryclient,sanitize}` + store prober controller (US3).
3. Controller lifecycle + kubelet capture/upload + node authorizer/NodeRestriction + policy (US1, US2).
4. `archive` subresource + `kubectl checkpoint [download]` (US1 download).
5. Admission plugin: forensic verb, holds, defaults; `checkpoint-responder` role (US5).
6. `restoreFrom` + grants + kubelet restore + security comparison (US4).
7. Import (US7).
8. Job migration hook (US6).

## Complexity Tracking

No constitution violations. Deliberate scope choices recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| In-tree minimal OCI registry client instead of vendoring `go-containerregistry`/`oras` | Every dial and redirect must pass the destination policy and credential host-binding (FR-018); only HEAD/GET/PUT/PATCH/POST/DELETE of manifests+blobs and token flow are needed | A large new dependency tree for a small surface; harder to guarantee all HTTP paths use the guarded transport |
| New admission plugin rather than strategy-only checks | Forensic verb and finalizer protection need the requesting user + authorizer; Pod-create grant check needs a lister in another group | Registry strategies have no authorizer; a webhook would be out-of-tree and optional |
| Custom RBAC verb `forensic` on `containercheckpoints` | FR-034/FR-036/FR-044 need a permission that `edit`/`admin` do not have but that composes with RBAC | A separate resource would duplicate objects; a label/purpose-based RBAC is impossible |
| Restore via `CreateContainer` with a verified local archive (no new CRI RPC in alpha) | Works with current containerd/CRI-O restore support; kubelet keeps control of digest check and security comparison | A new `RestoreContainer` CRI RPC requires runtime releases before any alpha testing; revisit for beta (R-8) |
