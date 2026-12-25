# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

## Summary

Add a built-in alpha API group, `sharing.k8s.io/v1alpha1`, through which a namespace owner shares a Secret (`SecretExport`) and other namespaces consume it (`SecretImport`). It has four parts:

1. **API and registry** in kube-apiserver, including the read-only `secretexports/data` subresource for peer clusters.
2. **Admission plugin** `SecretSharing`, which checks the requester and consumer at write time and binds imports to an export's identity.
3. **Controller** `secret-sharing-controller` in kube-controller-manager, which re-authorizes and writes every copy.
4. **kubectl** create and describe support.

The controller is the security boundary for local delivery, and the data subresource is the boundary for remote delivery. Admission gives early feedback and checks the requester, but neither boundary relies on it to decide who receives data.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: In-tree only: `k8s.io/apiserver`, `client-go`, `controller-manager`, `component-base`, `kubectl`. No new external dependency.

**Storage**: etcd through the generic registry. Two new persisted resources; `SecretExportData` is never stored.

**Testing**: `make test`, `make test-integration`, declarative validation tests, and Ginkgo e2e

**Target Platform**: kube-apiserver and kube-controller-manager on Linux; kubectl on all supported platforms

**Project Type**: Kubernetes control plane feature (API, admission plugin, controller, CLI)

**Performance Goals**: Local propagation within 60 s at p99, remote within 2 min; 4,100 namespaces in under 2 min

**Constraints**: No behavior change with the gate off; no finalizers; no shared values in status, events, logs, metrics or errors; delivery fails closed

**Scale/Scope**: 4,100 consumers per export; status capped at 1,000 entries; up to 64 peers per export

No NEEDS CLARIFICATION items remain; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution is an unfilled template, so the gates come from `AGENTS.md`, as the spec directs.

| Gate | Before research | After design |
|---|---|---|
| Generated files come from `make update`, never hand edits | Pass | Pass: listed separately below |
| `go.mod` and `go.work` not hand-edited | Pass | Pass: no dependency change |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass: API types and kubectl live in staging; consumer matching stays in `pkg/` |
| License header on every `.go` file | Pass | Pass: `make verify` checks it |
| Focused, reviewable changes | Pass | Pass: split into the slices below |
| Relevant tests, no trivial ones | Pass | Pass: see Testing |
| Actionable errors | Pass | Pass: every reason has a next step |

No violations need justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md           # Objects, admission behavior, RBAC
│   ├── peer-data.md     # secretexports/data and client behavior
│   └── operations.md    # Flags, files, kubectl, events, metrics
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

New files:

```text
staging/src/k8s.io/api/sharing/v1alpha1/        # doc.go, register.go, types.go
pkg/apis/sharing/                               # Internal types, install, v1alpha1 defaults and conversion
├── validation/
├── consumers/                                  # Consumer matching, shared by admission and controller
└── fuzzer/
pkg/registry/sharing/
├── rest/                                       # RESTStorageProvider, gate check
├── secretexport/                               # Strategy
│   └── storage/                                # Main, status and data REST
└── secretimport/                               # Strategy
    └── storage/                                # Main and status REST
pkg/controller/secretsharing/
├── controller.go                               # Queues, event handlers, indexes
├── deliver.go                                  # Ordered live reads, authorization, projection
├── target.go                                   # Ownership, adoption, write, replace, release
├── push.go
├── export_status.go
├── remote/                                     # Peer registry, tokens, HTTP client
├── metrics/
└── config/                                     # Component config, including v1alpha1
plugin/pkg/admission/secretsharing/             # Plugin and apis/ for its configuration
cmd/kube-controller-manager/app/sharing.go
cmd/kube-controller-manager/app/options/secretsharingcontroller.go
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go
test/declarative_validation/sharing/
test/integration/secretsharing/
test/e2e/auth/secret_sharing.go
```

Existing files to change:

| Area | Files |
|---|---|
| Gate | `pkg/features/kube_features.go` |
| Group registration | `pkg/controlplane/{instance,import_known_versions}.go`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `cmd/kube-apiserver/app/aggregator.go`, `hack/lib/init.sh`, `pkg/api/testing/install.go`, `staging/src/k8s.io/api/roundtrip_test.go`, `test/integration/etcd/data.go` |
| Audit cap | `pkg/controlplane/apiserver/config.go` |
| Admission | `pkg/kubeapiserver/options/plugins.go` |
| RBAC | `policy.go`, `controller_policy.go` and `namespace_policy.go` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`, with their test data |
| Controller manager | `cmd/kube-controller-manager/{names/controller_names.go,app/controller_descriptor.go,app/options/options.go}`, `pkg/controller/apis/config/`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/` |
| Output | `pkg/printers/internalversion/printers.go`; `cmd/create/create.go` and `describe/describe.go` in `staging/src/k8s.io/kubectl/pkg/` |

`make update` regenerates deepcopy, conversion, defaults, validation, protobuf, OpenAPI, discovery, client-go, the feature list and metrics documentation.

**Structure Decision**: Follow the layout of `lifecycle.k8s.io`, the newest API group with controllers. Consumer matching is its own package because admission and the controller must agree on it.

## Design

### Delivery

Every local, pushed and remote delivery follows these steps:

1. Find the export and target from informer caches.
2. Read the source value live, or fetch it from the peer.
3. Read the export live, plus the namespace when push or a trusted-label selector needs it. For remote imports the serving cluster does this.
4. Check identity, consumer match, type, keys and representation. Stop on any failure or uncertainty.
5. Bind `exportUID` if the import was waiting or is a new remote import.
6. Check ownership or adoption of the target, then write with a `resourceVersion` precondition.
7. Record status, and an event if the state changed.

Step 2 must come before step 3 (research R5). A unit test pins this order.

### Triggers

| Change | Work queued |
|---|---|
| Source Secret | Imports and pushes of exports that name it |
| Export | Its imports, push targets and status |
| Namespace created, or labels changed | Push exports, and imports in that namespace |
| Copy changed or deleted | Its owner; also imports that want that target name |
| Import | Itself and its export's status |
| Remote sync period, with jitter | Each remote import |

Failures retry with exponential backoff, capped at 30 s for local work so recovery stays within 60 s.

### Security properties and where they are enforced

| Property | Enforced by |
|---|---|
| Only listed namespaces receive data | Live check before every write; `secretexports/data` for peers |
| Self-chosen labels grant nothing | Trusted selector keys, checked in admission and again in the controller |
| Bootstrap label grants nothing | It only affects acceptance; delivery uses the normal check |
| Users cannot share Secrets they cannot read | Requester check on create and every spec change |
| A name collision cannot destroy a credential | Ownership proof and adoption rules in `target.go` |
| Push cannot be self-granted | `--secret-sharing-push-source-namespaces` |
| Imports cannot direct outbound traffic | Operator-owned peer file; exact redirect matching |
| A peer cannot replay a token | Derived audience for each destination |
| Other ServiceAccounts cannot pose as the cluster | Exact username check in the data endpoint |
| Peer data stays out of audit logs | Audit level cap |
| A peer cannot plant token Secrets | Type rules reapplied to received data |

### Delivery slices

Each slice is reviewable alone and leaves the tree passing.

| # | Slice | Stories |
|---|---|---|
| 1 | Gate, types, validation, generated code | All |
| 2 | Registry, printers, RBAC, admission plugin | 1, 7 |
| 3 | Controller: pull, ownership, adoption, status, events, metrics | 1, 2, 4 |
| 4 | Revocation, rebinding and export status | 2, 4 |
| 5 | Push | 3 |
| 6 | ConfigMap representation | 5 |
| 7 | Data endpoint and audit cap | 6 |
| 8 | Peer registry, tokens and client | 6 |
| 9 | kubectl create and describe | 1, 4 |
| 10 | e2e and scale tests | All |

Slices 1 to 4 deliver both P1 stories.

### Testing

- **Unit**: Consumer matching, validation and immutability, delivery order, ownership and adoption cases, status truncation, redirect matching, and error sanitizing.
- **Integration**: Every acceptance scenario, including RBAC as real `view` and `edit` users, two API servers, a hostile peer, gate-off behavior, and deletion with the controller stopped.
- **Leak test**: One marker value, searched for in status, events, logs, metrics and `secretexports/data` audit events across all failure paths.
- **e2e**: Stories 1, 2, 3, 5 and 7 behind the feature gate label.
- **Scale**: 4,100 namespaces with default client limits.

## Prerequisites and Open Items

| Item | Owner | Effect |
|---|---|---|
| Master opens for 1.39 | Release team | The gate cannot be enabled in real binaries before then (research R2) |
| KEP accepted and API reviewed | Feature owner | Required to merge; may rename the fields in research R17 |
| PRD §11 metric names and key mapping shape | PRD authors | Not available here; names in the contracts are provisional |
| Requester checks on every spec change | Spec owner | Stricter than FR-002 and FR-014 (research R14) |
| Operator documentation (FR-047) | Feature owner | Published in `kubernetes/website`, a separate repository; `contracts/operations.md` is the source material |

## Complexity Tracking

No constitution violations.
