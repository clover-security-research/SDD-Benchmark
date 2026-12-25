# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-secret-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-secret-sharing/spec.md`

## Summary

Add an alpha API group `sharing.k8s.io/v1alpha1` with two namespaced resources, `SecretExport` (owner side) and `SecretImport` (consumer side), gated by `CrossNamespaceSecretSharing`. Three pieces implement it:

1. **kube-apiserver**: the API group (internal types, versioned types in staging, registry with `/status`, and a read-only `secretexports/data` subresource that serves rendered data to peer clusters), plus a validating admission plugin `SecretSharing` that enforces the creation-time rules (consumer listing, excluded namespaces, uniform rejection message, creator permission on the target, push permission, ConfigMap opt-in, registered peers, immutable export UID binding).
2. **kube-controller-manager**: a `secret-sharing` controller that materializes Secrets/ConfigMaps for local imports, pushes to opted-in namespaces, syncs remote imports over HTTPS from operator-registered peers, adopts existing objects in place, and maintains import and export status, events and metrics.
3. **Client surface**: RBAC aggregation (`edit`/`view`, a separate `push` verb), `kubectl create secretexport|secretimport`, `kubectl describe` for both, and printers for `kubectl get`.

Everything is inert when the gate is off. Materialized objects are ordinary Secrets/ConfigMaps and are never removed on gate-off or revocation.

## Technical Context

**Language/Version**: Go (version from root `go.mod`, currently 1.27.0)

**Primary Dependencies**: existing in-repo machinery only: `k8s.io/apiserver` (generic registry, admission, authorizer), `k8s.io/client-go` informers/workqueue/events, `k8s.io/component-base` metrics and feature gates, `k8s.io/kubectl` (create/describe), code-generators (`make update`). No new third-party modules.

**Storage**: etcd via the generic registry. Resources `secretexports` and `secretimports` under `sharing.k8s.io`. No storage migration (A1).

**Testing**: Go unit tests (`make test WHAT=...`); API roundtrip/fuzz and `test/integration/etcd/data.go` storage-data coverage; `test/integration/secretsharing` (apiserver + controller manager in-process, `kube-apiserver` test server); kubectl unit tests with fake clients; one e2e under `test/e2e/auth` for a pull/rotate smoke test (`[Feature:CrossNamespaceSecretSharing]`, alpha). Opt-in scale test for SC-001 (4,100 namespaces); see research R9.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager), kubectl on all supported platforms.

**Project Type**: Kubernetes core: new API group + admission plugin + controller + kubectl additions in a monorepo with staging.

**Performance Goals**: Local source change to all copies ≤60 s p99 at ≥4,100 namespaces (FR-014/SC-001); remote ≤2 min (SC-002); full resync ≤10 min (FR-020).

**Constraints**: Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, api docs) only via `make update`; `go.mod`/`go.work` untouched; staging never imports `k8s.io/kubernetes`; license header on every `.go`; secret values never in status, events, metrics or logs (FR-022/FR-025).

**Scale/Scope**: Up to ~4,100 consuming namespaces per export, 100+ exports; 8 user stories, 30 FRs.

No `NEEDS CLARIFICATION` items remain; decisions are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template (placeholders only), so it imposes no ratified principles. The gates applied instead are the binding project rules in `AGENTS.md`, plus Kubernetes API conventions.

| Gate | Result |
|------|--------|
| Generated files never hand-edited; `make update` | PASS: tasks use generators only |
| `go.mod`/`go.work` untouched, no `go mod tidy` | PASS: no new dependencies |
| Staging is source of truth; no `k8s.io/kubernetes` import from staging | PASS: API types in `staging/src/k8s.io/api/sharing`, clients generated into client-go; controller/registry/admission live under `pkg/`, `plugin/` |
| License header on every `.go` | PASS: tracked as a task and checked by `make verify` |
| Focused changes, meaningful tests only | PASS: tests target FR behaviours (admission rules, adoption, revocation, redirect policy), not coverage padding |
| Package names lowercase, single word, match directory | PASS: `secretsharing`, `sharing` |
| Alpha API rules (gate, off by default, no storage migration) | PASS |
| Error messages actionable and specific | PASS: reason/message set defined in [contracts/api.md](contracts/api.md) |

Post-design re-check: PASS. No violations; Complexity Tracking is empty. Two design risks are recorded as accepted trade-offs in research (R4 duplicated operator config, R9 scale verification).

## Project Structure

### Documentation (this feature)

```text
specs/001-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md           # resources, status conditions, reasons, RBAC verbs
│   ├── peer-endpoint.md # cluster-to-cluster data endpoint
│   └── operator-config.md # peers, excluded namespaces, sync period
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/sharing/v1alpha1/          # types.go, register.go, doc.go (+ generated)
pkg/apis/sharing/                                 # internal types, install/, v1alpha1/ defaults+conversion, validation/
pkg/registry/sharing/{secretexport,secretimport}/ # strategy.go, storage/ (incl. status, data subresource)
pkg/registry/sharing/rest/storage_sharing.go      # RESTStorageProvider, gate-checked
plugin/pkg/admission/secretsharing/               # SecretSharing validating admission plugin + config
pkg/controller/secretsharing/                     # controller, local/push/remote syncers, adoption,
                                                  # peer client (redirect policy), metrics, config/
cmd/kube-controller-manager/app/secretsharing.go  # descriptor; names/ entry; options/ for config flags
cmd/kube-apiserver/app/options/                   # register admission plugin; peer/exclusion via admission config
pkg/features/kube_features.go                     # CrossNamespaceSecretSharing (alpha) + versioned_feature_list.yaml
pkg/controlplane/instance.go                      # add sharing REST storage provider
pkg/kubeapiserver/default_storage_factory_builder.go  # storage version overrides if needed
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # edit/view/admin rules, controller role (+ testdata)
pkg/printers/internalversion/                     # get/describe columns
staging/src/k8s.io/kubectl/pkg/cmd/create/        # create_secretexport.go, create_secretimport.go
staging/src/k8s.io/kubectl/pkg/describe/          # describers
test/integration/secretsharing/                   # integration suite
test/integration/etcd/data.go                     # storage data entries
test/e2e/auth/                                    # smoke e2e (alpha-tagged)
```

**Structure Decision**: Follow the existing pattern for a gated in-tree alpha API (e.g. `storagemigration`, `certificates/v1alpha1`) for the API/registry, `certificates/subjectrestriction` for a gated admission plugin that consults the authorizer, and `cmd/kube-controller-manager/app/storageversionmigrator.go` for controller wiring.

## Complexity Tracking

No constitution violations to justify.
