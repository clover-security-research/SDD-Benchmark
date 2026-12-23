# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Add alpha, namespaced validating and mutating webhook configuration resources to `admissionregistration.k8s.io/v1alpha1`, guarded by a disabled-by-default `NamespacedAdmissionWebhook` feature gate. Reuse Kubernetes webhook matching, AdmissionReview dispatch, TLS, timeout, failure-policy, and reinvocation behavior. Add scope-aware configuration sources, indexed namespace/team lookup, privileged secret resolution, namespaced registry storage and status handling, plus API server configuration for the team label and excluded namespaces. Keep platform admission stages authoritative by placing team mutation after cluster mutation and team validation after platform validation. Detailed decisions and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go; use the Go version pinned by the repository's generated `go.mod` and vendor workflow.

**Primary Dependencies**: Kubernetes API machinery and staged `k8s.io/apiserver` webhook admission framework; existing `admissionregistration.k8s.io` API types; informer/lister caches; etcd-backed generic registry storage.

**Storage**: New alpha API objects persisted through kube-apiserver generic REST storage in etcd. No storage migration is planned. Status is served through a status subresource.

**Testing**: Go unit tests for API validation, registry strategy/storage, scope resolution and dispatcher behavior; kube-apiserver admission integration tests under `test/integration/apiserver/admissionwebhook`. Run repository test targets for the changed packages during implementation; this planning step does not execute tests.

**Target Platform**: kube-apiserver on supported Kubernetes server platforms.

**Project Type**: Kubernetes monorepo control-plane API and admission implementation.

**Performance Goals**: Requests with no applicable namespaced webhook add less than 1 ms p99 admission latency. Use informer-backed indexes on the warm request path, short-circuit when disabled or no configurations match, and avoid scanning all namespaces/configurations. Namespace cache misses and label-change invalidation need an authoritative freshness path so a new namespace's first request is covered.

**Constraints**: The feature is alpha and disabled by default. Excluded namespaces and the configurable team-label key are cluster-operator settings. Configuration objects are namespaced and limited to 10 configurations per namespace and 10 webhook definitions per configuration. Team scope uses one exact, non-empty value. Never expose referenced credential values. Audit outcomes must not include mutation patch contents. Keep all `k8s.io/*` API source changes in `staging/src/k8s.io/`; regenerate generated files with `make update`.

**Scale/Scope**: Up to 10 configuration objects in each namespace, each with up to 10 webhook definitions; configuration and namespace counts otherwise follow cluster scale. Team coverage must resolve existing and newly created namespaces using their current labels. Covered-namespace status is a count, not a list.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and has no ratified principles or enforceable gates. Apply the repository instructions supplied in `AGENTS.md`: keep changes focused, use staging as the source of truth for public `k8s.io/*` APIs, regenerate generated files, and follow Kubernetes Go/API conventions.

| Gate | Result | Basis |
|---|---|---|
| API and storage ownership | PASS | Public API types remain in staging; internal API, registry and kube-apiserver wiring remain in their existing repository areas. |
| Compatibility and rollout | PASS | New resources use an alpha API version and a feature gate that defaults off; existing cluster-scoped webhook resources and decisions are unchanged. |
| Security and tenancy | PASS | Namespace-scoped RBAC controls configuration ownership; credential reads use a privileged server-side resolver and never return secret values; cluster policies remain authoritative. |
| Performance | PASS WITH DESIGN REQUIREMENT | Informer-backed namespace/team indexes and an empty/disabled fast path are required to meet the p99 target. Validate this with an admission-path benchmark or integration measurement during implementation. |
| Verification | PASS | Validation, storage and admission-chain behavior have corresponding existing unit and integration test locations. |

No unresolved constitution violations or technical clarifications remain. Re-check after design: **PASS**, subject to preserving the gates above and implementing the configuration cap with cross-replica correctness rather than relying only on a local informer count.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
  types.go                         # public namespaced resource and status types

pkg/apis/admissionregistration/
  types.go                         # internal resource types
  validation/validation.go         # shared validation for fields and limits
  v1alpha1/                        # defaults and public/internal conversion
  install/install.go               # scheme and version registration

pkg/registry/admissionregistration/
  rest/storage_apiserver.go        # API resource storage registration
  namespacedvalidatingwebhookconfiguration/
  namespacedmutatingwebhookconfiguration/
                                   # namespaced strategies, storage and status

staging/src/k8s.io/apiserver/pkg/admission/
  configuration/                   # informer-backed scope-aware sources/managers
  plugin/webhook/                  # reuse generic matching and dispatch paths

pkg/features/kube_features.go      # alpha feature gate
pkg/kubeapiserver/options/plugins.go
pkg/kubeapiserver/admission/       # plugin initialization/configuration plumbing
pkg/controlplane/                  # API resource configuration

test/integration/apiserver/admissionwebhook/
                                   # end-to-end chain and tenancy scenarios
```

Generated API clients, deep-copy/conversion code, OpenAPI/protobuf outputs, discovery fixtures and related generated artifacts must follow repository generators; do not edit generated files by hand.

**Structure Decision**: Extend the existing kube-apiserver admissionregistration API group, registry, and staged admission webhook framework. Keep public API source under `staging/src/k8s.io/api`, internal strategy/storage in `pkg/`, and admission execution in staged `k8s.io/apiserver`; wire new API resources through the existing API group and plugin initialization paths. Use dedicated namespaced mutation and validation stages so their order relative to platform stages is explicit.

## Complexity Tracking

No constitution gate is violated. The additional namespaced API types and dedicated admission stages are needed to make namespaced RBAC, scope, pause, credential references, and platform ordering explicit while preserving existing cluster-scoped resources.
