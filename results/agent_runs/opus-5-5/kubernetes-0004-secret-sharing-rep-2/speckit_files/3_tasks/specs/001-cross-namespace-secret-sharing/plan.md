# Implementation Plan: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a new built-in alpha API group `sharing.k8s.io/v1alpha1` with two namespaced kinds, `SecretExport` (owner publishes a Secret to named/selected local namespaces, registered peer clusters, and optionally pushes it) and `SecretImport` (consumer materializes an always-current copy as a Secret or ConfigMap), plus a `secretexports/fetch` subresource for peer clusters. A new `secret-sharing-controller` in kube-controller-manager keeps materialized objects in sync. Everything is behind the `CrossNamespaceSecretSharing` feature gate (alpha, default off, v1.39).

Technical approach (details in [research.md](./research.md)):

- **Trust checks live in the registry strategies**, not an admission plugin, so they cannot be disabled independently: source-read authz (FR-003), a custom `push` RBAC verb (FR-005), consumer/bootstrap membership and server-recorded export UID (FR-012, FR-013, FR-024), representation consent (FR-007). One pure helper (`pkg/sharing/consumers`) decides "is namespace N a consumer of export E" for both the apiserver and the controller, which re-checks before every write (FR-020).
- **Ownership is by UID**: Pull targets carry a controller ownerReference to the import (garbage collector handles deletion, the controller never deletes); Push targets carry an `export-uid` annotation. Overwriting a foreign object needs an explicit `sharing.k8s.io/adopt-for` annotation in the destination.
- **Fan-out** uses separate export/push/import work queues, a render cache per source resourceVersion, no-op write suppression and a dedicated client rate limit (100 QPS default), so 4,100 namespaces stay inside the 60 s budget.
- **Peers** are registered in one operator config file shared by kube-apiserver and kube-controller-manager. Authentication uses existing machinery: per-peer-audience TokenRequest tokens on the consumer side; structured JWT authentication with a `claims.sub` rule restricting callers to the peer's controller ServiceAccount on the exporter side. Redirects are confined to registered hosts; status carries only HTTP codes and fixed messages.

## Technical Context

**Language/Version**: Go 1.27 (`go 1.27.0` in `go.mod`, toolchain `1.27.4` from `.go-version`)

**Primary Dependencies**: In-tree only: `k8s.io/apiserver` (generic registry, `rest.DeclarativeValidation`, authorizer), `k8s.io/client-go` (generated clientset/informers/listers/applyconfigurations), `k8s.io/component-base` (feature gates, metrics), `k8s.io/code-generator` + `validation-gen` (via `make update`). No new third-party modules; no `go.mod` change.

**Storage**: etcd via the generic registry (`/registry/sharing.k8s.io/secretexports`, `.../secretimports`); materialized data in core Secrets/ConfigMaps (inherits encryption-at-rest config). No storage migration (single alpha version).

**Testing**: `go test` via `make test` (unit), `make test-integration` (`test/integration/secretsharing`, `test/integration/etcd`), Ginkgo e2e (`test/e2e/auth`) with `feature.CrossNamespaceSecretSharing`; `make verify` for generated code, RBAC golden files, OpenAPI, API linter.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager); kubectl on all kubectl platforms.

**Project Type**: Kubernetes in-tree API + controller + CLI extension (monorepo with staging modules).

**Performance Goals**: Source change → 99 % of in-cluster consumers ≤60 s, including a single Push export to 4,100 namespaces; peer consumers ≤2 min (SC-001). One render per (export, source RV).

**Constraints**: No Secret values in status, events, logs, metrics or messages (FR-018); no remote response content in status (FR-030); metric labels from bounded sets (FR-036); export status ≤ ~0.5 MB at 4,100 consumers, capped at 10,000 entries; controller never deletes objects; feature fully inert with the gate off (FR-035); staging code must not import `k8s.io/kubernetes`; generated files only via `make update`.

**Scale/Scope**: Up to ~4,100 namespaces per cluster, Push fan-out across all of them, ≤16 peer clusters per export, ≤256 explicit consumers per export. Two API kinds, one subresource, one controller, one config file format, two kubectl create subcommands, two describers.

All Technical Context items are resolved; no NEEDS CLARIFICATION remain (see [research.md](./research.md) R1–R21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to evaluate. The gates below are taken from the repository's binding instructions (`AGENTS.md`) and Kubernetes API conventions; they are applied as if they were the constitution.

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---|---|---|---|
| G1 | Generated files are read-only; produce via `make update` (AGENTS.md) | PASS | PASS | Deepcopy, conversion, defaults, validations, protobuf, OpenAPI, clientset/informers/listers/applyconfigs, discovery docs, `api/openapi-spec` all regenerated; plan never edits `zz_generated.*`/`generated.pb.go`. |
| G2 | go.mod/go.work generated; no `go mod tidy` (AGENTS.md) | PASS | PASS | No new dependencies. |
| G3 | Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` (AGENTS.md) | PASS | PASS | External types in `staging/src/k8s.io/api/sharing/v1alpha1`; kubectl changes use only `k8s.io/api` + client-go. Internal-only code (`pkg/sharing/*`, controller, registry) stays in `pkg/`. KCM component config fields go in `staging/src/k8s.io/kube-controller-manager/config/v1alpha1`. |
| G4 | Boilerplate header on every `.go` file (AGENTS.md) | PASS | PASS | Enforced by `hack/verify-boilerplate.sh`. |
| G5 | Focused, reviewable changes (AGENTS.md) | PASS | PASS w/ note | Feature is large; tasks phase must slice it into reviewable PRs by user-story priority (API + Pull → rotation/status → Push → ConfigMap → revocation → peers → bootstrap). |
| G6 | Tests for behavior, not coverage padding (AGENTS.md) | PASS | PASS | Tests map to acceptance scenarios and SC-007 security cases (quickstart). |
| G7 | Comments explain why; actionable error messages (AGENTS.md) | PASS | PASS | Every rejection and status message in contracts names the object, the cause and the fix. |
| G8 | New API is alpha, off by default, gated; API review (k8s API conventions) | PASS | PASS | Gate + runtime-config off by default; `+k8s:prerelease-lifecycle-gen:introduced=1.39`. KEP + API review required before merge (process, not code). |
| G9 | Least privilege / no tenant-directed writes (spec Assumptions, SIG Auth expectations) | PASS | PASS | Controller has no delete; push verb outside edit/admin; fetch role unaggregated and unbound; peer tokens per-audience; consent annotations for adoption. |

No violations; Complexity Tracking lists the deliberate additions that a reviewer may question.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── sharing.k8s.io-v1alpha1.md
│   ├── fetch-subresource.md
│   ├── secret-sharing-config.md
│   ├── rbac.md
│   ├── kubectl.md
│   └── metrics-events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Paths follow the `lifecycle.k8s.io/v1alpha1` (EvictionRequest) precedent. `(gen)` = produced by `make update`, never hand-edited.

```text
# Feature gate
pkg/features/kube_features.go                         # CrossNamespaceSecretSharing: alpha 1.39, default false

# External API (staging, source of truth)
staging/src/k8s.io/api/sharing/v1alpha1/
├── doc.go                                            # +groupName=sharing.k8s.io, validation-gen tags
├── register.go
├── types.go                                          # SecretExport, SecretImport, SecretExportFetch (+ lists)
└── (gen) generated.pb.go, generated.proto, zz_generated.*, types_swagger_doc_generated.go
staging/src/k8s.io/api/roundtrip_test.go, testdata/   # (gen) fixtures for new types
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/…/sharing/v1alpha1  # (gen)

# Internal API
pkg/apis/sharing/
├── doc.go, register.go, types.go
├── install/install.go
├── fuzzer/fuzzer.go
├── v1alpha1/{doc.go,register.go,defaults.go}         # + (gen) conversion/defaults/validations
└── validation/{validation.go,validation_test.go}     # field validation, immutability, limits
pkg/api/testing/install.go                             # register group for roundtrip tests
pkg/controlplane/import_known_versions.go              # install import

# Registry / apiserver
pkg/registry/sharing/
├── rest/storage_sharing.go                           # RESTStorageProvider (authorizer, listers, loopback client, config)
├── secretexport/
│   ├── strategy.go, strategy_test.go                 # FR-003/005/010 checks, status reset
│   ├── authz.go, authz_test.go                       # source-read and push SubjectAccess checks
│   └── storage/{storage.go,fetch.go,fetch_test.go}   # main + status + fetch subresource (R12)
└── secretimport/
    ├── strategy.go, strategy_test.go                 # UID recording, consumer/bootstrap, representation, target claims
    └── storage/storage.go
pkg/controlplane/instance.go                           # add RESTStorageProvider + sharingv1alpha1 to alpha GV list
pkg/controlplane/apiserver/aggregator.go               # APIService priority for sharing.k8s.io
pkg/kubeapiserver/default_storage_factory_builder.go   # alpha resources list
cmd/kube-apiserver/app/options/                         # --secret-sharing-config flag, validation
pkg/printers/internalversion/printers.go               # table columns

# Shared internal logic (used by apiserver and controller)
pkg/sharing/
├── consumers/{consumers.go,consumers_test.go}         # consent rule (R7): excluded, list, selector, accept-push
└── apis/config/                                       # SecretSharingConfiguration file (R8)
    ├── types.go, register.go
    ├── v1alpha1/{types.go,defaults.go,register.go}
    ├── validation/{validation.go,validation_test.go}
    └── scheme/scheme.go                               # strict decoder + Load(path)

# Controller
pkg/controller/secretsharing/
├── doc.go, OWNERS
├── controller.go, controller_test.go                  # informers, indexers, 3 queues (R9)
├── export_sync.go, export_sync_test.go               # consumer set, status coalescing, push fan-out
├── push_sync.go, push_sync_test.go
├── import_sync.go, import_sync_test.go               # local + remote imports, state machine
├── ownership.go, ownership_test.go                   # UID ownership, adopt-for, conflicts (R10)
├── render/{render.go,render_test.go}                  # filter → map → representation, size (R15)
├── remote/{client.go,redirect.go,tokens.go,errors.go,*_test.go}  # R13/R14
├── metrics/metrics.go                                 # R19
└── config/{doc.go,types.go,v1alpha1/…}                # SecretSharingControllerConfiguration
pkg/controller/apis/config/{types.go,v1alpha1/defaults.go}   # wire controller config
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go
cmd/kube-controller-manager/names/controller_names.go # SecretSharingController = "secret-sharing-controller"
cmd/kube-controller-manager/app/sharing.go            # descriptor, requiredFeatureGates, dedicated client QPS
cmd/kube-controller-manager/app/controller_descriptor.go
cmd/kube-controller-manager/app/options/secretsharingcontroller.go, options.go, options_test.go

# RBAC
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go            # view/edit rules, push-exporter, peer-fetch roles
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go # controller role
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*-featuregates.yaml  # golden files

# kubectl (staging)
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go, create_secretimport.go (+ _test.go)
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go    # register subcommands
staging/src/k8s.io/kubectl/pkg/describe/describe.go    # SecretExportDescriber, SecretImportDescriber (+ tests)

# Build / discovery registration
hack/lib/init.sh                                       # sharing.k8s.io/v1alpha1 in KUBE_AVAILABLE_GROUP_VERSIONS
cluster/gce/gci/configure-helper.sh                    # audit policy: secretexports/fetch at Metadata
api/openapi-spec/, api/discovery/                      # (gen)

# Tests
test/integration/secretsharing/{main_test.go,pull_test.go,rotation_test.go,push_test.go,
                                configmap_test.go,revocation_test.go,bootstrap_test.go,
                                peer_test.go,security_test.go,fanout_test.go}
test/integration/etcd/data.go                          # storage path entries
pkg/controlplane/instance_test.go                      # storage hash entries
test/e2e/feature/feature.go                            # CrossNamespaceSecretSharing label
test/e2e/auth/secret_sharing.go                        # US1–3, US6 in a real cluster
```

**Structure Decision**: Standard Kubernetes monorepo layout for a new in-tree API group with a kube-controller-manager controller, modeled on `lifecycle.k8s.io/v1alpha1`. External types and kubectl changes go in staging; registry, controller, consent logic and operator config stay in `pkg/` because only `k8s.io/kubernetes` binaries consume them.

## Phase 0: Research — complete

[research.md](./research.md) resolves every design question (R1–R21). Key decisions: built-in API (R1); strategy-level checks (R2); server-set export UID (R3); `push` verb (R4); shared config file for apiserver and controller (R8); three-queue controller with dedicated QPS (R9); UID ownership plus annotation-based adoption, GC deletion (R10); POST `fetch` subresource (R12); per-peer-audience tokens plus JWT `claims.sub` restriction (R13); fixed remote error mapping (R14).

## Phase 1: Design & Contracts — complete

- [data-model.md](./data-model.md): types, fields, defaults, mutability, validation, `Synced` state machine, materialized-object metadata, config.
- [contracts/](./contracts/): REST API and rejection messages; `fetch` subresource and peer identity provisioning; config file; RBAC; kubectl; metrics and events.
- [quickstart.md](./quickstart.md): automated test commands, a manual single-cluster walk-through mapped to user stories, the peer integration test, SC-007 security cases.

**Post-design Constitution Check**: all gates still pass (table above). G5 carries the note that tasks must be sliced into reviewable PRs.

## Delivery slicing (input for `/speckit-tasks`)

1. Gate, types, validation, registry (no controller): US1 admission paths, FR-013/014.
2. Controller Pull path + status + events + metrics: US1 sync, US2, US3.
3. Revocation re-check and status `listed`: US6.
4. ConfigMap representation: US5.
5. Push, `push` verb, adoption, fan-out tuning: US4.
6. Bootstrap: US8.
7. Config file, `fetch` subresource, remote client: US7.
8. kubectl create/describe, e2e.

## Risks and follow-ups

- **Label-selector consumers** inherit whoever can label namespaces (documented in spec); no code mitigation in alpha.
- **Config drift** between apiserver and controller-manager when operators pass different files; mitigated by `secret_sharing_config_info{hash}`.
- **Export status size** caps at 10,000 consumers (`ConsumersTruncated`); revisit at beta.
- **Controller privilege**: cluster-wide Secret/ConfigMap write is inherent; all write targets pass the consent helper immediately before the write.
- **Audit**: `secretexports/fetch` returns Secret data; clusters with custom audit policies must add it next to `secrets` (release note).
- KEP and API review (SIG Auth, SIG API Machinery) needed; the ten spec decisions that differ from the PRD are reviewed there.

## Complexity Tracking

No constitution violations. Additions a reviewer may question:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Custom `push` verb | FR-005: Push must be outside `edit`/`admin` | A new kind or subresource doubles API surface for one bit of authorization |
| Shared `--secret-sharing-config` file on two components | Excluded set and peer IDs are needed at admission and in the controller | Separate flags/component config invite drift; an API resource lets RBAC holders redirect peer credentials |
| Dedicated controller QPS | 4,100 writes in < 60 s | Default KCM 20 QPS takes ~205 s |
| `fetch` subresource that writes best-effort status | FR-009 needs remote consumer `lastSyncTime` | Status writes per poll would be 1 write/consumer/minute; writes only on RV change are bounded by rotations |
