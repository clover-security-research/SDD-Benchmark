# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` (feature directory name; no git branch exists, the worktree is on a detached HEAD) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two alpha, namespaced API kinds in `admissionregistration.k8s.io/v1alpha1`, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, and two kube-apiserver admission plugins that call them. A configuration covers its own namespace (`Namespace` scope) or every namespace whose team label matches the configuration's namespace (`Team` scope). Coverage is evaluated live per request from the Namespace lister, so newly created namespaces are covered on their first request.

The plugins are inserted into the existing admission chain: the namespaced mutating plugin runs immediately after `MutatingAdmissionWebhook`, and the namespaced validating plugin runs immediately after `ValidatingAdmissionWebhook`. The validating side therefore sees the final, fully mutated object, and platform guardrails keep their existing decisions because nothing in this feature changes their plugins.

Calls reuse the existing webhook machinery where it is request-independent: rule, object-selector and match-condition predicates, the AdmissionReview request builder, and the webhook REST client. The per-request coverage decision and the outbound-call policy (credential injection, redirect limits, HTTPS-only redirects, host pinning) are new code, kept out of the cluster-level path so its behaviour does not change.

Credentials are bearer tokens read from a Secret in the configuration's namespace, or from a Secret its owner has explicitly shared with that namespace. The apiserver reads them with its own client, caches them for 60 seconds, and never returns or logs them.

Pause, status, events, metrics and audit annotations are operational features that let a team recover from its own webhook outage without involving the platform team, and that keep platform decisions visible.

## Technical Context

**Language/Version**: Go 1.27 (`go` directive in the root `go.mod` and in `staging/src/k8s.io/apiserver/go.mod`)

**Primary Dependencies**: Existing in-tree packages only: `k8s.io/apiserver/pkg/admission`, `k8s.io/apiserver/pkg/admission/plugin/webhook/{predicates,request,matchconditions}`, `k8s.io/apiserver/pkg/util/webhook`, `k8s.io/client-go` (informers, listers, `tools/record`), `k8s.io/component-base/metrics`, `k8s.io/apiserver/pkg/audit`. No new third-party modules. `go.mod` and `vendor/` are therefore not expected to change.

**Storage**: etcd, through the existing registry pattern (new resources, no migration; FR-033). Status is stored in the status subresource.

**Testing**: Go unit tests (`make test WHAT=...`) in the new packages and in the registry and validation packages; integration tests in `test/integration/apiserver/admissionwebhook/` (`make test-integration WHAT=./test/integration/apiserver/admissionwebhook`).

**Target Platform**: Linux kube-apiserver (control plane). Webhook endpoints may be in-cluster services or HTTPS hosts.

**Project Type**: Kubernetes control-plane feature (API types, registry, admission plugins, client code generated from the API types). Also a small change in the shared webhook client for the redirect policy.

**Performance Goals**: Added admission latency under 1 ms p99 for requests in namespaces with no namespaced configuration covering them (SC-003). Coverage check is a lookup against informer caches; no API calls on this path. A cache miss for a credential Secret costs one GET to the apiserver, cached for 60 seconds.

**Constraints**:
- Feature gate `NamespacedAdmissionWebhooks`, alpha, default off (FR-032). Gate off means the plugins are inactive and stored objects are ignored.
- Team admins must never read a credential value (FR-013, SC-008). The credential is resolved server-side only and is never placed in a status, event, error or audit record.
- A namespaced webhook must never see requests outside its coverage (FR-010, SC-007).
- Namespaced configurations must always be writable by their admins, so a pause can be set even when the team's own webhook blocks everything (FR-021, deadlock recovery in the spec).
- Limits: 10 configurations per namespace, 10 webhooks per configuration, timeout 1 to 30 seconds (default 10), pause cap 30 minutes, 3 redirects (FR-003, FR-016, FR-021).
- Follow `AGENTS.md`: generated files via `make update` only, no `go mod tidy`, boilerplate header on every `.go` file, no `k8s.io/kubernetes` import from staging.

**Scale/Scope**: Alpha. Dozens of namespaces per team (SC-001: 40 namespaces with one configuration), up to 10 configurations per namespace, and a cluster-wide informer over the two new kinds. Team-scope lookup is linear in the number of Team-scoped configurations cluster-wide; that is acceptable for alpha and is revisited if it shows up in SC-003 measurements.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles, so there is nothing to gate against. The project rules in `AGENTS.md` are applied instead:

| Rule (from AGENTS.md) | How this plan complies |
|---|---|
| Generated files are read-only; run `make update` | API types, deepcopy, conversion, defaults, protobuf, OpenAPI, clientsets, listers and informers are regenerated, never hand-edited. |
| `go.mod`/`go.work` are generated; no `go mod tidy` | No new modules are planned. If one becomes necessary, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is source of truth for `k8s.io/*` | Public types go in `staging/src/k8s.io/api/admissionregistration/v1alpha1`, the apiserver plugin in `staging/src/k8s.io/apiserver/...`. Nothing in staging imports `k8s.io/kubernetes`. |
| License header on every `.go` file | Applies to every new file (see Project Structure). |
| Tests for behaviour, not coverage | Tests target coverage rules, credential handling, redirects, pause, and the ordering guarantees in FR-018 to FR-020 and FR-030. |
| Focused, reviewable changes | Phased (see Phases below). The shared webhook client change is opt-in so cluster-level behaviour is unchanged. |
| Error messages specific and actionable | Error formats are defined in `contracts/runtime.md`. |

**Result**: PASS. No violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── spec.md                 # Feature specification (input)
├── plan.md                 # This file (/speckit-plan output)
├── research.md             # Phase 0 output: decisions and rationale
├── data-model.md           # Phase 1 output: entities, fields, validation, state
├── quickstart.md           # Phase 1 output: runnable validation guide
├── contracts/
│   ├── api.md              # Phase 1 output: API kinds, fields, RBAC, gate
│   └── runtime.md          # Phase 1 output: outbound calls, errors, pause, sharing, audit, metrics
├── checklists/
│   └── requirements.md
└── tasks.md                # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

Concrete locations, all following existing layout. Paths for the new admission package follow the sibling `validating/` and `mutating/` directories.

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                        # ADD: NamespacedValidatingWebhookConfiguration, NamespacedMutatingWebhookConfiguration, webhook entry types, status, scope, credential reference
├── register.go                     # ADD: register the new kinds and lists
└── (generated: deepcopy, protobuf, swagger doc, prerelease lifecycle, model names)

pkg/apis/admissionregistration/
├── types.go                        # ADD: internal types
├── install/ and register.go        # ADD: registration (follow existing ValidatingWebhookConfiguration)
├── validation/validation.go        # ADD: validation for the new kinds (names, limits, timeouts, callback target, scope, pause annotation shape)
└── (generated: conversion, defaults, deepcopy)

pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/
│   ├── doc.go, strategy.go          # ADD: strategy; write-time checks for limits, credential sharing (via the apiserver client), pause bounds
│   └── storage/storage.go           # ADD: REST storage with status subresource
├── namespacedmutatingwebhookconfiguration/   # same layout as above
└── rest/storage_apiserver.go        # MODIFY: add the two resources to v1alpha1Storage, gated by the feature gate

staging/src/k8s.io/apiserver/pkg/features/kube_features.go    # ADD: NamespacedAdmissionWebhooks alpha gate (1.38, default false)
pkg/features/kube_features.go                                  # MODIFY: reference the gate, as with other genericfeatures

staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/   # NEW PACKAGE
├── doc.go
├── coverage.go          # coverage decision for a request (Namespace/Team scope, excluded list, Namespace objects)
├── source.go            # informer-backed view of the two kinds
├── validating/plugin.go # NamespacedValidatingAdmissionWebhook
├── mutating/plugin.go   # NamespacedMutatingAdmissionWebhook (uses the reinvocation context)
├── dispatcher.go        # per-request dispatch: rules, object selector, match conditions, calls, failure policy, audit annotations
├── credential.go        # Secret resolution, sharing check, 60 s cache, bearer injection
├── status.go            # throttled status and event writer (covered count, last call, last error)
├── pause.go             # pause annotation parsing and checks
├── metrics.go           # apiserver_admission_namespaced_webhook_* metrics
└── *_test.go            # unit tests (see Testing below)

staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/reinvocationcontext.go   # MODIFY: export the reinvocation context type or move it to a shared package, so the namespaced mutating plugin can participate in IfNeeded reinvocation (FR-019)

staging/src/k8s.io/apiserver/pkg/util/webhook/client.go       # MODIFY: opt-in HTTP client option (CheckRedirect with max 3 hops, HTTPS-only, host pinning when a credential is attached). Cluster-level webhooks keep the default client.

pkg/kubeapiserver/options/plugins.go                          # MODIFY: add NamespacedMutatingAdmissionWebhook after MutatingAdmissionWebhook and NamespacedValidatingAdmissionWebhook after ValidatingAdmissionWebhook in AllOrderedPlugins; gate-controlled activation, same as MutatingAdmissionPolicy
pkg/kubeapiserver/options/plugins_test.go                     # MODIFY: ordering and default-off assertions

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/              # MODIFY: grant the new resources to the admin role (create/update/patch/delete) and the view role (get/list/watch), following the existing admissionregistration rules; edit role unchanged (spec assumption)

test/integration/apiserver/admissionwebhook/
├── namespaced_validating_test.go   # NEW: coverage, Team scope, excluded namespaces, Namespace objects, isolation (SC-007)
├── namespaced_mutating_test.go     # NEW: ordering after cluster-level mutators, reinvocation, patch not in audit
├── namespaced_credential_test.go   # NEW: bearer token sent, value never returned, sharing checks, redirects
└── namespaced_pause_test.go        # NEW: pause, cap, clear, expiry, platform guardrails still run
```

**Structure Decision**: Put the new code in a new package under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`, next to `validating/` and `mutating/`. The shared webhook packages get small, opt-in changes only: the reinvocation type becomes importable and the client gets an optional redirect policy. Registry, API types and validation go where the cluster-level equivalents already live. Cluster-level webhook code paths remain behaviourally identical, which is the basis of FR-030 and SC-002.

## Design Summary

Detailed decisions are in [research.md](./research.md). In brief:

1. **Coverage** is a per-request decision (`coverage.go`). For a request in namespace N (taken from `attr.GetNamespace()`, or from the object's name for `namespaces` requests, see FR-008), a configuration covers N when its scope is `Namespace` and its own namespace is N, or its scope is `Team`, its own namespace has a non-empty team label, and N's team label equals it. Excluded namespaces are never covered. Namespace labels come from the Namespace lister, with the incoming object's labels used for create and update of the Namespace object itself.
2. **Dispatch order**: the namespaced mutating plugin runs right after the cluster-level mutating webhook; the namespaced validating plugin runs right after the cluster-level validating webhook. Validation sees the final object.
3. **Exempt from coverage**: requests on the two namespaced kinds themselves (any verb, including status). This keeps pause writable when a team webhook blocks everything (deadlock recovery).
4. **Credentials** are resolved by the apiserver from a Secret in the configuration's namespace, or from a Secret that the owner has published by annotation (`admissionregistration.k8s.io/shared-with-namespaces`, comma-separated namespace list, no wildcards). Existence and sharing are checked at write time and at call time; the same generic message is used for "missing" and "not shared" so a team admin cannot probe other namespaces' Secrets.
5. **Calls**: the namespaced client is built with a custom `http.Client.CheckRedirect` (see `contracts/runtime.md`). The bearer token is injected per request and is never sent to a host other than the one configured.
6. **Pause** is an annotation (`admissionregistration.k8s.io/paused-until`, RFC 3339). It is validated against the apiserver clock at write time: it must be in the future and no more than 30 minutes ahead. While active, only that configuration's webhooks are skipped, for requests it covers.
7. **Status** and **events** are written by a throttled background worker, never on the request path. Status contains the covered-namespace count, the last call time and the last error text.
8. **Audit** records one annotation per call that reaches a webhook, with `allowed` and `mutated`. Patch content is never recorded. The requester is the user from the request.
9. **Metrics** and **gate**: metrics names are fixed in `contracts/runtime.md`. The gate is `NamespacedAdmissionWebhooks`, alpha in 1.38, default off.

## Phases

Phases are sequenced for reviewability. The tasks step will break them down further.

- **Phase A, API and gate**: gate, v1alpha1 and internal types, validation, registry and strategy (limits, shape checks, pause bounds), RBAC bootstrap policy, generated code via `make update`. No runtime behaviour. Ships with the gate off.
- **Phase B, coverage and calls**: namespaced package, coverage, dispatcher, outbound client option (redirect policy), credential resolution and sharing checks, failure policy, error formats. Plugins registered and ordered, active only when the gate is on.
- **Phase C, ordering and mutation**: mutating plugin with reinvocation participation (FR-018, FR-019), validating after mutation (FR-020), audit annotations (FR-037).
- **Phase D, operations**: pause handling, status and event worker, metrics (FR-034 to FR-036), pause audit and metrics (FR-022, FR-023).
- **Phase E, verification**: integration suites for isolation (SC-007), guardrails regression (FR-030, SC-002, SC-010), credential non-disclosure (SC-008), and latency measurement (SC-003).

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No violations. The constitution is unfilled, and the project rules above are met.
