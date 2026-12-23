# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Add two alpha, namespaced admissionregistration resources that let namespace administrators manage validating and mutating webhooks scoped to their namespace or to namespaces with the same operator-selected team label. Implement dedicated API types, storage strategies, admission matching and dispatch integrated into Kubernetes' existing webhook stages, and a kubectl pause workflow. Keep the feature disabled by default; preserve existing cluster admission controls and webhook reinvocation. The main security boundary is privileged Secret resolution: shared cross-namespace credentials require an owner grant bound to both a configuration namespace and destination host.

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`); Kubernetes Go modules and staging repositories

**Primary Dependencies**: `k8s.io/apimachinery`, `k8s.io/apiserver`, `k8s.io/api`, `k8s.io/client-go`, Kubernetes internal API and generic registry packages; existing webhook transport and admission dispatch infrastructure

**Storage**: etcd through generic registry `Store`, with namespaced keys and a read-only `/status` subresource. Status reports are asynchronously coalesced to avoid request-path write amplification.

**Testing**: Go unit tests for API validation/defaulting, storage strategies, matcher and dispatch; apiserver admission webhook integration tests for API behavior, ordering, pause, secrets, and failure paths; kubectl command tests. Repository workflows are `make test WHAT=...` and `make test-integration WHAT=...`.

**Target Platform**: kube-apiserver control plane and kubectl clients in Kubernetes clusters

**Project Type**: Kubernetes built-in API, control-plane admission feature, and kubectl command

**Performance Goals**: p99 added latency below 1 ms for namespaces with no matching namespaced configuration; no matching configurations should short-circuit before webhook transport or status work. Webhook calls use a 1–30 second timeout (10 seconds by default).

**Constraints**: Alpha and disabled by default; objects remain stored when disabled. Support only namespaced resources and the team's own Namespace object. Preserve cluster policies, Pod Security Admission, audit identity, and mutating reinvocation. Default exclusions are `kube-system`, `kube-public`, and `kube-node-lease`; limits default to 10 configurations per namespace and 10 webhooks per configuration. Do not hand-edit generated files; run repository generators. `staging/src/k8s.io/*` is the source of truth for staged APIs.

**Scale/Scope**: Two API kinds and their lists/status subresources; namespace-scoped and team-label indexed webhook configuration lookup; shared per-namespace count across validating and mutating resources; operator settings must be identical across HA apiservers. No cluster namespace count or request-rate target is specified.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders: it defines no ratified principles or gates. No constitutional violations can be identified. The plan follows repository instructions in `AGENTS.md`: focused changes, generated files produced with `make update`, Go boilerplate, staging source-of-truth rules, and relevant tests added during implementation.

**Gate**: Pass. Re-check after Phase 1: Pass; the proposed API, storage, webhook runtime, and CLI fit the repository's existing component boundaries. The dedicated matcher, status reporter, and shared-credential grant are required by the feature's dynamic scope, status, and credential requirements; their rationale and alternatives are in [research.md](research.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── namespaced-admission-webhooks.md
└── tasks.md                       # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1/
├── types.go                       # external API types and validation markers
├── register.go                    # scheme registration
└── generated files                # produced by make update

pkg/apis/admissionregistration/
├── types.go                       # internal API types
├── register.go                    # internal scheme registration
├── validation/                    # field and cross-resource validation
└── v1/                             # conversion/defaulting generation inputs

pkg/registry/admissionregistration/
├── rest/storage_apiserver.go      # API resource storage map
├── namespacedvalidatingwebhookconfiguration/
│   ├── strategy.go
│   └── storage/storage.go         # main and status REST storage
└── namespacedmutatingwebhookconfiguration/
    ├── strategy.go
    └── storage/storage.go

pkg/features/kube_features.go      # feature gate
pkg/kubeapiserver/options/         # team-label, exclusion, and count options
pkg/kubeapiserver/options/plugins.go # admission chain registration/order
staging/src/k8s.io/apiserver/pkg/admission/
├── configuration/                 # namespaced informer-backed managers
└── plugin/webhook/{generic,mutating,validating}/ # matcher and dispatch integration
staging/src/k8s.io/kubectl/pkg/cmd/
├── create/                        # command registration if required
└── pause/                         # bounded pause command and tests

test/integration/apiserver/admissionwebhook/ # end-to-end admission behavior
```

**Structure Decision**: Extend the existing admissionregistration API group, generic registry storage, apiserver webhook subsystem, feature-gate/options plumbing, and staged kubectl command tree. Do not create a separate service or controller plane. API objects use internal and external types; generation supplies their clients and wire formats. A namespaced matcher feeds both current webhook stages so the mutating dispatcher can share its reinvocation context.

## Complexity Tracking

No constitution gate violations. The cross-namespace credential grant, dedicated scope matcher, and asynchronous status path add complexity required to satisfy credential confidentiality, exact team coverage, and per-configuration status without adding work to every admission request. Detailed alternatives are recorded in `research.md`.
