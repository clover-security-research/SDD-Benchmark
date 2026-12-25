# Implementation Plan: Namespaced Admission Webhooks

**Branch** `001-namespaced-admission-webhooks` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | [Specification](spec.md)

## Summary

Add two gated native alpha resources and integrate their entries into kube-apiserver admission. Separate team delivery credentials and diagnostics from platform webhooks. Use the same verified scope calculation for dispatch and reported coverage.

## Technical Context

| Area | Design |
|---|---|
| Language and platform | Go 1.27.0, Kubernetes v1.39 alpha control plane and kubectl |
| Dependencies | Existing apimachinery, client-go, CEL, component-base, Cobra, net/http and crypto/tls |
| Storage | Generic registry, etcd v3, generated versioned clients and indexed watches |
| Testing | Go unit, race and benchmark tests, real etcd integration, kubectl command tests and disposable cluster trials |
| Scale and constraints | 40 namespace trial, 10 configurations per home by default, 10 entries each, under 1 ms added unmatched p99, no aggregate team timeout |

## Constitution Check

Before research — pass. The constitution is an unratified placeholder with no active gates. Apply repository instructions and the specification's isolation and platform enforcement requirements.

After design — pass for planning. Staging dependencies point outward from Kubernetes core, generated outputs use make update, no module changes are planned. New Go sources require repository boilerplate. Isolation, concurrent storage correctness and latency remain implementation acceptance gates.

## Project Structure

### Documentation

- [Research](research.md) records design choices and rejected alternatives.
- [Data model](data-model.md) defines state and invariants.
- [Contracts](contracts/interfaces.md) defines API, operator, CLI and delivery behavior.
- [Quickstart](quickstart.md) defines validation and rollout checks.

### Source code and integration sequence

1. **API and storage (FR-001–004, 016).** Define external types and lists in staging/src/k8s.io/api/admissionregistration/v1alpha1 and internal equivalents in pkg/apis/admissionregistration. Register schemes, defaults, conversions and shared validation there. Add versioned gate in pkg/features, flags in cmd/kube-apiserver/app/options and plumbing through pkg/controlplane. Install namespaced stores and status strategies in pkg/registry/admissionregistration. Add optional atomic create guard in staging/src/k8s.io/apiserver/pkg/storage/etcd3 as described in research. Test competing creates across two servers, storage round trips and disabled discovery even with runtime overrides. Reject partial activation or disabled required webhook plugins at startup. Regenerate clients, informers, apply configurations, protobuf, OpenAPI and fixtures with make update.
2. **Selection (FR-005–006).** Wire core-owned policy and read dependencies through pkg/kubeapiserver/admission to interfaces in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook. Index by home UID and verified team, invalidate on namespace lifecycle, grant and config changes. Fence reads as in research. Fail closed on unavailable authoritative state. Benchmark unmatched traffic before expanding dispatch.
3. **Admission (FR-007–010).** In generic/webhook.go adapt selected entries to existing accessors and ShouldCallHook. In mutating/dispatcher.go append team entries after cluster hooks, preserve shared IfNeeded state and compare protected fields after each patch before committing the copy. Recheck eligibility on reinvocation. In validating/dispatcher.go retain concurrent cluster processing and run ordered team validation on the final object. Keep existing policy, Pod Security and platform errors binding. Reuse request conversion and response verification, isolate transport and suppress raw response logging, patch audit and untrusted warnings.
4. **Recovery and visibility (FR-002, 011–015).** Add aggregate rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy. Enforce pause authorization in REST write validation after patch resolution. Extend staging/src/k8s.io/kubectl/pkg/{cmd,describe}. Run coverage reconciliation, expiry timers and observation workers with apiserver lifecycle. Exclude internal observation traffic from team dispatch to prevent recursion. Register component-base metrics and audit outcomes at dispatch completion.
5. **Verification.** Pair package tests with test/integration/apiserver/admissionwebhook fixtures. Exercise all four stories and cross-server changes using the quickstart. Roll out consistent policy and gates across replicas before granting tenant writes. Drain old replicas during transitions. Disable the gate and restart all replicas for rollback, retaining stored objects and platform policy.

## Complexity Tracking

No constitutional exceptions. The storage guard and freshness barrier require focused multi-server tests because local locks and asynchronous watches alone cannot enforce the specified boundaries.
