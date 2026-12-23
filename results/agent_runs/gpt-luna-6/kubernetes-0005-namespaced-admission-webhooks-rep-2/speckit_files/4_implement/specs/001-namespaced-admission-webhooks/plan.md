# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Add namespace-owned validating and mutating webhook configuration resources to `admissionregistration.k8s.io/v1alpha1`, plus apiserver admission sources that reuse Kubernetes webhook matching, AdmissionReview construction, client, and dispatch machinery. Add a NamespacedAdmissionWebhooks feature gate, guarded REST storage and evaluation, bounded team-label coverage, configuration status and audit signals, and `kubectl admission pause`. Keep cluster-level mutation and validation behavior in its existing order. The API and command remain alpha and disabled by default.

## Technical Context

**Language/Version**: Go 1.27.0 (repository toolchain in `go.mod`)

**Primary Dependencies**: Kubernetes API machinery, apiserver admission/webhook packages, client-go informers and listers, Cobra-based kubectl; use existing Kubernetes dependencies and patterns.

**Storage**: Existing API server generic registry and etcd storage; add namespace-scoped REST stores and status subresources.

**Testing**: Go unit and integration tests using repository conventions; relevant packages are listed in [quickstart.md](quickstart.md).

**Target Platform**: Kubernetes kube-apiserver and kubectl; feature target is Kubernetes v1.39 alpha.

**Project Type**: Kubernetes monorepo, Go control-plane and CLI changes.

**Performance Goals**: For requests with no applicable namespaced webhook, p99 added latency below 1 ms. Avoid per-request namespace lists and status writes; use informer-backed indexes/caches and asynchronous coalesced status reporting.

**Constraints**: Feature gate defaults off; configuration survives disablement but is not evaluated. Excluded namespaces never match. No more than 10 configurations per namespace by default and 10 webhooks per configuration. Team-label ownership remains protected by existing platform controls. Preserve cluster-level policy behavior, bound reported HTTP bodies to 1 KiB, and never place mutation payloads or credentials in status, events, errors, or audit annotations.

**Scale/Scope**: Two namespaced resources with up to 10 webhook entries each and a configurable per-namespace configuration limit defaulting to 10. Team coverage is dynamic and may include namespaces created after a configuration; evaluation must not list namespaces per admission request.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders and establishes no project-specific principles or gates. No constitution gate can be derived from it. The plan follows repository instructions: keep changes focused, use existing Go and Kubernetes API patterns, generate generated sources through `make update`, preserve staging as the source of truth for `k8s.io/*`, and add focused tests with the implementation.

**Gate result before research**: Pass; no applicable constitution rules are defined. Repository constraints are addressed in this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── admissionregistration-v1alpha1.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                                      # public namespaced config and status types
└── register.go                                   # scheme registration

pkg/apis/admissionregistration/
├── types.go                                      # internal API types
├── v1alpha1/                                     # conversions, defaults, validation registration
└── validation/                                   # scope, reference, timeout and count validation

pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/     # strategy and policy
├── namespacedmutatingwebhookconfiguration/       # strategy and policy
├── .../storage/                                  # generic REST storage and status subresources
└── rest/storage_apiserver.go                     # v1alpha1 resource storage registration

staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/
├── namespaced/                                   # config source, scope matcher, accessor, dispatch support
├── mutating/                                     # namespaced mutator registration/integration
└── validating/                                   # namespaced validator registration/integration

staging/src/k8s.io/apiserver/pkg/features/
└── kube_features.go                              # NamespacedAdmissionWebhooks gate

pkg/kubeapiserver/options/plugins.go              # admission plugin ordering and registration
pkg/kubeapiserver/admission/                      # informer, resolver, authorizer and status wiring

staging/src/k8s.io/kubectl/pkg/cmd/admission/     # admission pause command
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go         # root command registration
```

Tests should sit beside API validation, registry strategies/storage, webhook matchers/dispatchers, kube-apiserver plugin wiring, and the kubectl command. Generated API, conversion, deep-copy, protobuf, OpenAPI, and client artifacts must be generated with the repository's prescribed update workflow rather than edited by hand.

**Structure Decision**: Extend Kubernetes' existing admissionregistration API group, registry, webhook plugin, and kubectl command trees. Keep namespaced source and scope matching separate from cluster-scoped configuration accessors, while reusing their common webhook machinery. This maintains API ownership and compatibility boundaries already used by the repository.

## Constitution Check (post-design)

No project-specific constitution gates exist to re-evaluate. The design preserves the repository's source-of-truth and generated-file rules. Security-sensitive behavior is bounded in [research.md](research.md) and [contracts/admissionregistration-v1alpha1.md](contracts/admissionregistration-v1alpha1.md).

**Gate result after design**: Pass subject to normal Kubernetes API review, security review of credential references and redirect handling, and generated-code verification during implementation.

## Complexity Tracking

No constitution violations require justification.
