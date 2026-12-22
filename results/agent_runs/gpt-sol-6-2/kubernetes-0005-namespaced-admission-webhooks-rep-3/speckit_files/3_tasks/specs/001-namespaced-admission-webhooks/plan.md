# Implementation plan for Namespaced Admission Webhooks

**Feature branch identifier** `001-namespaced-admission-webhooks` | **Checkout** detached at `d576041686e` | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Add gated alpha API registrations for team-managed validating and mutating webhooks. Reuse Kubernetes admission matching and AdmissionReview handling, with separate tenant dispatch, destination authorization, credential handling, and safe reporting. Keep platform admission active during ownership transitions, team pauses, and feature disablement.

## Technical context

| Area | Design |
|---|---|
| Language | Go 1.27 per root go.mod |
| Dependencies | Existing apiserver admission, registry, client-go informers, CEL, component-base metrics, kubectl Cobra commands, and standard Go TLS and HTTP |
| Storage | Existing etcd API storage for configurations, status, and operator policy |
| Testing | Package tests, kube-apiserver integration with etcd and TLS fixtures, kubectl command tests, matched admission latency benchmark |
| Target | kube-apiserver and kubectl, Kubernetes v1.39 alpha |
| Constraints | Gate off by default, 10 entries per object, default combined quota of 10, default timeout 10s, timeout range 1–30s, pause capped at 30 minutes |
| Performance | Less than 1 ms added p99 for requests with no applicable webhooks, with separate measurement of configured but unrelated namespaces |

## Constitution check

Pre-research and post-design checks pass. The constitution contains template placeholders only. Repository requirements govern the design. Staging owns public Kubernetes modules and imports stay directed from Kubernetes to staging. Use the generators through `make update` for derived code, preserve Go license headers, and use existing registry, admission, and command conventions. Add focused tests for cross-tenant isolation, concurrency, API wiring, policy order, and recovery. No dependency or module changes are planned.

## Project structure

| Repository path | Planned work |
|---|---|
| `staging/src/k8s.io/api/admissionregistration/v1alpha1`, `pkg/apis/admissionregistration` | API types, conversion, defaults, validation, scheme and generation |
| `pkg/registry/admissionregistration` | Namespaced configuration and status stores, internal policy storage and transactional coordination |
| `pkg/kubeapiserver/options`, `pkg/features`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy` | Gate and registration, bootstrap roles, default admission ordering, operator options |
| `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook` | Shared matcher and AdmissionReview primitives with isolated team dispatch and reporting |
| `staging/src/k8s.io/client-go`, `staging/src/k8s.io/kubectl/pkg/cmd`, `staging/src/k8s.io/kubectl/pkg/describe` | Generated client surface, pause command, resource describers |
| `test/integration/apiserver/admissionwebhook` | Multi-apiserver acceptance and latency validation |

## Implementation sequence

1. Define the two API types and operator grants. Register REST resources, status, discovery, alpha API lifecycle, defaults, and RBAC. Implement atomic quota admission across both configuration kinds before exposing concurrent creates.
2. Add indexed candidate selection and a platform-controlled Namespace ownership path. Coordinate authorization, membership, and active delivery across apiservers before serving tenant calls. Cover Namespace CREATE against the authorized proposed assignment and reserve ownership changes for platform admission.
3. Add mutating and validating dispatch after the corresponding cluster webhook plugins in their respective admission phases. Enforce rule, selector, CEL, side-effect and dry-run behavior. Apply Namespace patches to a copy, check the final diff and reject protected changes before publishing it. Preserve native reinvocation behavior and enforce platform policy on the final result.
4. Add endpoint authorization, tenant-specific TLS transport, per-hop authorization, and destination-bound Secret delivery. Treat unsafe or unavailable delivery as a classified call failure. Use the normal Kubernetes webhook transport only for existing cluster webhooks.
5. Add status, bounded event reporting, metrics, audit summaries, and kubectl pause and describe support. Validate with the feature enabled and disabled, including re-enablement against existing etcd contents.

## Design artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [API, CLI, and delivery contract](contracts/admission.md)
- [Validation guide](quickstart.md)
