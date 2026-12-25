# Implementation Plan: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Owners publish a Secret with a `SecretExport` that names its consumers; consumers request a copy with a `SecretImport`; a new controller keeps copies current, stops delivering when the owner delists a namespace, and never touches objects it cannot prove are its own. Platform teams can push to opted-in namespaces with a separate permission, and operators can connect peer clusters by cluster ID.

Technical approach: a new built-in API group `sharing.k8s.io/v1alpha1` behind the `CrossNamespaceSecretSharing` gate, wired the way `lifecycle.k8s.io` is; a `secret-sharing-controller` in kube-controller-manager under its own ServiceAccount; a default-on admission plugin for immediate refusals; non-disableable authorization checks in the export's storage layer; and a `peerdata` subresource on kube-apiserver for fleet sharing, authenticated through the existing structured authentication configuration. Decisions and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (`.go-version`: 1.27.4)

**Primary Dependencies**: In-tree only: `k8s.io/apimachinery`, `k8s.io/apiserver` (generic registry, admission, authorizer), `k8s.io/client-go` (generated clientset, informers, listers, apply configurations, workqueue), `k8s.io/component-base` (feature gates, metrics, logging), `k8s.io/kubectl`. Standard library `net/http` and `crypto/tls` for peer calls. No new vendored modules.

**Storage**: etcd through the generic registry (`/registry/secretexports`, `/registry/secretimports`, `/registry/secretsharingpeers`, `/registry/secretsharingconfigurations`). Copies are ordinary Secrets and ConfigMaps; no new encryption or migration.

**Testing**: `make test` (unit, per package), `make test-integration` with etcd (`test/integration/secretsharing`, `test/integration/etcd`, `test/integration/auth`), e2e in `test/e2e/auth` labelled with the feature gate, plus `hack/verify-*.sh` for generated code.

**Target Platform**: Kubernetes control plane: kube-apiserver, kube-controller-manager, and the kubectl client.

**Project Type**: Feature inside an existing monorepo: API group + registry + admission plugin + controller + CLI.

**Performance Goals**: Source change reaches every local consumer within 60 s p99 at 4,000 consuming namespaces (SC-001); remote consumers within 2 min at the default 60 s remote period (SC-002). Requires about 135 controller writes/s at peak, hence dedicated client rate limits (research R8).

**Constraints**: Alpha, off by default, kinds unserved when off. No shared value, token or remote response text in status, events, metrics or logs. Controller credential leaves the cluster only toward operator-registered peer endpoints over operator-registered trust. Generated files are produced by `make update`, never edited. Staging code must not import `k8s.io/kubernetes`. Every `.go` file carries the boilerplate header.

**Scale/Scope**: 4,100 namespaces per export; up to 64 peers per export; four new kinds, one admission plugin, one controller, two kubectl create subcommands, three describers. `SecretExport.status.consumers` at that scale is under 1 MiB and capped at 5,000 entries (research R8).

Nothing remains marked NEEDS CLARIFICATION. Three decisions are flagged **(confirm)** in research.md for API review: singleton configuration object (R2), binding recorded at first sync rather than at admission (R6), and the gate version against this tree's 1.38 binary version (R14).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: it defines no principles, so there are no constitution gates to evaluate. The repository's own rules in `AGENTS.md` are used as the gates instead.

| Gate (AGENTS.md) | Pre-research | Post-design |
|---|---|---|
| Generated files (`zz_generated.*`, `generated.pb.go`) only via `make update` | PASS: plan lists them as generated outputs | PASS |
| `go.mod`/`go.work` untouched by hand; no `go mod tidy` | PASS: no new dependencies | PASS |
| Staging is source of truth; no `k8s.io/kubernetes` imports from staging | PASS: versioned types, reasons and kubectl code live in staging and depend only on staging | PASS |
| Boilerplate header on every `.go` file | PASS: called out for tasks | PASS |
| Focused, reviewable changes | PASS with note: large feature, sequenced into independently mergeable slices (below) | PASS |
| Relevant tests, no trivial ones | PASS: test list is driven by acceptance scenarios and the security cases in research R16 | PASS |
| Comments explain why; actionable error messages | PASS: refusal messages are specified in contracts/rbac.md | PASS |
| Package names lowercase, single word, match directory | PASS: `sharing`, `secretsharing`, `entitlement`, `remote` | PASS |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1 to R17
├── data-model.md        # Phase 1: kinds, fields, validation, state transitions
├── quickstart.md        # Phase 1: how to validate
├── contracts/
│   ├── api-examples.md          # object shapes and endpoints
│   ├── peer-data-endpoint.md    # cross-cluster protocol and operator setup
│   ├── rbac.md                  # roles, request-time checks, controller identity
│   ├── status-events-metrics.md # fixed reasons, events, metrics, logging rules
│   └── kubectl.md               # create, get, describe
├── checklists/requirements.md   # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/sharing/v1alpha1/        # NEW versioned types, register.go, doc.go, well-known labels/annotations/reasons
                                                 #     generated: generated.proto, generated.pb.go, zz_generated.*, types_swagger_doc_generated.go
staging/src/k8s.io/api/testdata/                 # generated roundtrip fixtures
staging/src/k8s.io/client-go/                    # generated: kubernetes/typed/sharing, informers/sharing, listers/sharing, applyconfigurations/sharing
staging/src/k8s.io/kubectl/pkg/cmd/create/       # NEW create_secretexport.go, create_secretimport.go (+ tests); register in create.go
staging/src/k8s.io/kubectl/pkg/describe/         # describers for SecretExport, SecretImport, SecretSharingPeer in describe.go

pkg/apis/sharing/                                # NEW internal types, register.go, doc.go
├── install/                                     # scheme installation
├── v1alpha1/                                    # defaults.go, conversion glue, generated conversion/defaults/validations
└── validation/                                  # handwritten validation incl. update immutability and status rules
pkg/secretsharing/entitlement/                   # NEW the single "is N a consumer of E" function + excluded-set resolution
pkg/registry/sharing/
├── rest/storage_sharing.go                      # RESTStorageProvider (gate + resource enablement; takes the authorizer)
├── secretexport/                                # strategy.go, storage/ (store, status), policybased/ (Secret-read and push checks)
│   └── peerdata/                                # GET subresource: authn extra → peer ID → remoteConsumers → filtered data
├── secretimport/                                # strategy.go (status wiped on create, kept on update), storage/
├── secretsharingpeer/                           # strategy.go, storage/
└── secretsharingconfiguration/                  # strategy.go, storage/
plugin/pkg/admission/secretsharing/              # NEW admission.go: consumer check, peer-registered check, SA-token-Secret check
pkg/controller/secretsharing/                    # NEW
├── controller.go                                # informers, indexes, queues, Run
├── export.go                                    # export status aggregation, push fan-out, orphan marking
├── import.go                                    # local import sync, finalizer, delete/release
├── target.go                                    # ownership by recorded UID, adoption, create/update/delete with preconditions
├── materialize.go                               # key filter, mapping, Secret vs ConfigMap rendering
├── remote/                                      # peer registry, token cache, pinned transport, redirect policy, error classes
├── metrics/                                     # counters, histograms, gauge
└── config/                                      # SecretSharingControllerConfiguration (+ v1alpha1 defaults/conversion)

cmd/kube-controller-manager/app/sharing.go       # NEW controller descriptor; register in controller_descriptor.go
cmd/kube-controller-manager/app/options/         # NEW secretsharingcontroller.go; wire in options.go
cmd/kube-controller-manager/names/controller_names.go
pkg/controller/apis/config/                      # embed the controller configuration (types, v1alpha1, generated)
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/   # versioned controller configuration

pkg/features/kube_features.go                    # CrossNamespaceSecretSharing gate
pkg/controlplane/instance.go                     # storage provider + group version
pkg/controlplane/import_known_versions.go, cmd/kube-controller-manager/app/import_known_versions.go, pkg/printers/internalversion/import_known_versions.go
pkg/kubeapiserver/default_storage_factory_builder.go         # alpha resources
pkg/kubeapiserver/options/plugins.go             # register + default-on the SecretSharing admission plugin
cmd/kube-apiserver/app/aggregator.go             # group priority
hack/lib/init.sh                                 # KUBE_AVAILABLE_GROUP_VERSIONS
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/ # policy.go, controller_policy.go, testdata/*-featuregates.yaml
pkg/printers/internalversion/printers.go         # table columns

api/openapi-spec/, api/discovery/                # generated
test/compatibility_lifecycle/reference/          # generated feature list
test/integration/etcd/data.go                    # storage fixtures for the four kinds
test/integration/secretsharing/                  # NEW end-to-end against test apiserver(s) + controller
test/e2e/auth/secret_sharing.go                  # NEW gated e2e
```

**Structure Decision**: Follow the layout of the existing `lifecycle.k8s.io` group and its `evictionrequest` controller, which is the newest gated API group in this tree: versioned API in staging, internal API and validation under `pkg/apis`, storage under `pkg/registry/<group>`, controller under `pkg/controller` with a descriptor in `cmd/kube-controller-manager/app`. Two additions have no direct counterpart there and are placed by the nearest precedent: the authorization wrapper under `pkg/registry/sharing/secretexport/policybased` (after `pkg/registry/rbac/*/policybased`) and the admission plugin under `plugin/pkg/admission/secretsharing` (after `plugin/pkg/admission/certificates/*`).

## Design Overview

### Request path (kube-apiserver)

| Request | Layer | Check | Spec |
|---|---|---|---|
| create/update `SecretExport` spec | storage wrapper | requester may `get` the named Secret | FR-004 |
| same, result is Push | storage wrapper | requester has verb `push` on `secretexports` | FR-019 |
| same | admission | named Secret is not a ServiceAccount token Secret | FR-009 |
| create/update `SecretImport` (local) | admission | namespace is a consumer now; uniform refusal text; then ConfigMap permission and key mapping | FR-011, FR-013 |
| create/update `SecretImport` (remote) | admission | `SecretSharingPeer/<clusterID>` exists | FR-032 |
| any `SecretImport` write | strategy + validation | status discarded on create and on main-resource update; `exportRef`, `source` immutable; `boundExportUID` immutable once set | FR-012 |
| `GET …/peerdata` | authn + RBAC + handler | peer's sharing component only; peer group only; remoteConsumers entry for that peer and namespace; else uniform 404 | FR-035, FR-036, FR-038 |

### Sync path (kube-controller-manager)

For each import or push target, in this order, stopping at the first failure and leaving any existing copy as it is:

1. Resolve the export (local lister, or peer fetch). Missing or UID differs from the binding: `ExportMissing`.
2. Entitlement via `pkg/secretsharing/entitlement` (local) or the peer's answer (remote). Not entitled: `NotAConsumer`; export status shows `listed: false`.
3. Source Secret present and exportable; representation permitted; key mapping valid.
4. Target: no object → create with owner annotation, record UID. Object with recorded UID → update if different. Object with matching `adopt-by` approval → update in place, record UID as adopted, emit `Adopted`. Anything else → `TargetConflict`, no write.
5. Write status (`Synced`, `lastSyncTime`, `sourceVersion`, binding on first success) and emit the event.

Triggers: Secret, SecretExport, SecretImport, Namespace, SecretSharingPeer and SecretSharingConfiguration informer events; a 10 minute resync; a per-import timer at the remote sync period for remote imports.

### Security properties and where they are held

| Property | Mechanism |
|---|---|
| Only the owner's list grants access | One entitlement function, evaluated by the controller at every sync; nothing on the consumer side feeds it except Namespace labels when the owner wrote a selector |
| Delisting stops delivery, keeps the copy | Step 2 precedes any write |
| Binding cannot be forged or moved | Status-only field, system-only write path, immutable once set; never sufficient alone |
| Export creator cannot share what they cannot read | Authorizer check in the storage layer |
| Push is not available to `edit`/`admin` | Custom verb checked in the storage layer on every spec write that results in Push |
| Unapproved objects are never overwritten or deleted | Ownership is a UID recorded in controller-written status; label ignored; UID preconditions on delete |
| Controller credential cannot be harvested | Imports carry a cluster ID only; endpoints and CA from cluster-scoped objects; per-peer audience; pinned roots; redirect allow-list; token attached per hop after destination check |
| Peer workloads cannot impersonate the peer | `sub` pinned in the serving cluster's authenticator configuration; peer ID assigned by the serving operator |
| No value leaks through observability | Messages built from fixed text and identifiers; remote errors reduced to code or class; `sourceVersion` is a resource version, not a hash |

### Delivery slices

Each slice builds, passes its own tests with the gate on and is inert with the gate off.

1. **API**: gate, types, validation, registry, generated clients, RBAC, etcd and discovery fixtures. Storage-layer authorization checks land here so the API is never served without them.
2. **Local pull** (US1, US2, US3): entitlement package, admission plugin, controller import path, status, events, metrics.
3. **kubectl**: create, describe, table printers.
4. **Adoption and conflicts** (US7), then **Push** (US4), which depends on the same target logic.
5. **ConfigMap representation** (US5).
6. **Fleet** (US6): peer kind use, `peerdata` subresource, remote client, bootstrap peer role, operator documentation with the mandatory claim validation rule.
7. **Scale validation** against SC-001 and e2e.

### Risks

| Risk | Mitigation |
|---|---|
| Tree is at 1.38; spec says alpha in 1.39 | Research R14: register at the tree's version if 1.39 is not open; flag for the release bump |
| Export status size and write rate at 4,000 consumers | Coalesced, rate-limited status writes; 5,000 cap with a condition; slice kind deferred to beta |
| 60 s p99 with default client limits | Dedicated rate limits for this controller; benchmark in `test/integration/secretsharing` |
| Admission plugin disabled by an operator | Privilege checks live in storage; everything else is re-checked by the controller |
| kube-controller-manager run without `--use-service-account-credentials` | Documented requirement; peer tokens are still minted for the dedicated ServiceAccount |
| Operator omits the `sub` claim rule on the serving side | Rule is in every shipped example and the setup contract; integration test asserts a foreign ServiceAccount token is refused with the documented configuration |
| Audit policy logging `peerdata` bodies | Documented alongside setup; same treatment as `secrets` |

## Complexity Tracking

No constitution or repository-rule violations to justify.
