# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Let team admins register validating and mutating webhooks for their own namespaces, without weakening platform policy or lending them the API server's authority.

The design has three main parts:

1. **Two namespaced kinds** in `admissionregistration.k8s.io/v1alpha1`. The registry checks the writer's permissions and records which team was authorized.
2. **One new admission plugin**, `NamespacedAdmissionWebhook`, placed after the cluster-level webhooks and before quota. It decides coverage, applies limits and dispatches calls.
3. **A dedicated outbound client** that carries no API server identity, checks the IP it actually dials, and controls where credentials go.

Reasons and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go, at the version pinned in `.go-version`

**Primary Dependencies**: Existing in-tree packages only: `k8s.io/apiserver` admission, `client-go`, `component-base`, `kubectl`. No new modules

**Storage**: etcd through the generic registry, stored as `v1alpha1`

**Testing**: `make test`, `make test-integration`, declarative validation tests, one e2e suite

**Target Platform**: kube-apiserver on Linux; kubectl on all supported platforms

**Project Type**: Kubernetes API, admission plugin and CLI

**Performance Goals**: Under 1 ms added at p99 where no namespaced webhook applies (SC-009). Pauses effective within 5 seconds

**Constraints**: At most 30 seconds in namespaced webhooks per request; credentials cached for at most 5 minutes; behaviour unchanged when the gate is off

**Scale/Scope**: 10 configs per namespace, 10 webhooks per config, teams of 10–40 namespaces. Covers built-in and custom resources served by kube-apiserver, not aggregated APIs

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates come from `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Generated files are never hand-edited; run `make update` | Pass | Pass: only `types.go`, defaults, validation and fuzzers are written by hand |
| No direct `go.mod`/`go.work` edits | Pass | Pass: no new modules |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass: staging gets only API types, the gate, request state, the matcher refactor and kubectl |
| License header on every `.go` file | Pass | Pass |
| Focused, reviewable changes | Pass | Pass: split into the PRs below |
| Meaningful tests, none for coverage alone | Pass | Pass: tests map to requirements |
| Package names lowercase, single word, matching directory | Pass | Pass: `namespacedwebhook` |

No violations to justify. One deviation from a code comment: `plugins.go` discourages new flags for plugin configuration. The new flag also configures the registry ([R16](research.md#r16-operator-settings)).

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md              # Kinds, write errors, permissions
│   ├── operator-config.md  # Settings file
│   ├── webhook-call.md     # Protocol, destinations, shared credentials
│   ├── observability.md    # Errors, audit, events, metrics
│   └── kubectl.md
└── tasks.md                # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/
├── api/admissionregistration/v1alpha1/types.go, register.go   # New kinds
├── apiserver/pkg/
│   ├── features/kube_features.go                 # NamespacedAdmissionWebhooks, alpha 1.39
│   ├── apis/apiserver/                           # Settings type, v1alpha1, load, validation
│   ├── endpoints/request/, endpoints/filters/    # Per-request budget and audit sequence
│   ├── server/config.go                          # Install the filter when the gate is on
│   └── admission/plugin/webhook/generic/         # Extract the shared matching function
└── kubectl/pkg/
    ├── cmd/admission/                            # kubectl admission pause
    ├── cmd/create/                               # create nvwc | nmwc
    └── describe/

pkg/
├── apis/admissionregistration/                   # Internal types, defaults, validation, fuzzer
├── registry/admissionregistration/
│   ├── namespacedwebhook/                        # Shared write-time authorization and limits
│   ├── namespacedvalidatingwebhookconfiguration/
│   ├── namespacedmutatingwebhookconfiguration/
│   └── rest/storage_apiserver.go                 # Register behind the gate
├── kubeapiserver/
│   ├── options/                                  # Plugin order and defaults, settings flag
│   └── default_storage_factory_builder.go        # Store as v1alpha1
├── controlplane/                                 # Pass settings, endpoints, egress and API config
└── printers/internalversion/

plugin/pkg/
├── admission/namespacedwebhook/
│   ├── admission.go                              # Plugin wiring and readiness
│   ├── index.go, coverage.go                     # Who is covered
│   ├── mutate.go, validate.go                    # Dispatch, reinvocation, patch limits
│   ├── client/                                   # HTTP, redirects, destination checks
│   ├── credentials/                              # Secret reads, sharing, redaction
│   ├── limits.go                                 # Per-team concurrency
│   ├── audit.go, metrics.go, status.go           # Reporting
│   └── testing/
└── auth/authorizer/rbac/bootstrappolicy/         # admin and view rules

test/
├── integration/apiserver/namespacedwebhook/
├── integration/etcd/data.go
├── declarative_validation/admissionregistration/
└── e2e/apimachinery/
```

**Structure Decision**: Follow the existing split. API types and generic server pieces go in staging, storage in `pkg/registry`, and the kube-apiserver-only plugin in `plugin/pkg/admission`. The HTTP client and credential code are separate packages, so the most security-sensitive parts can be reviewed and tested alone.

## Design

### Writing a config

1. Cluster-level admission runs first, as for any object (FR-021). The new kinds must **not** be added to `IsExemptAdmissionConfigurationResource`.
2. `BeginCreate` or `BeginUpdate` reads the namespace live, checks permissions and limits, and sets `status.authorizedTeam`.
3. The strategy validates fields and the pause time.

Checks are listed in [data-model.md](data-model.md#write-time-authorization).

### Handling a request

1. **Quick exit** if the gate or API is off, or the request is protected, excluded or cluster-scoped.
2. **Find candidates** in the index by namespace and team value. None means return.
3. **Match** object selector, rules and match conditions. Paused configs are audited and skipped.
4. **Reserve** the team's concurrency slot and take the remaining time budget.
5. **Call** the webhook. Load the credential, resolve and check the address, dial it, then follow redirects under the same checks.
6. **Apply the result**. Mutating webhooks run in order by config namespace, config name, then position in the list. Validating webhooks run in parallel. Patches are checked against the mutation limits before use.
7. **Report** to audit, metrics and the status buffer. Then reject, fail open or continue.

On Namespace objects, step 7 never rejects.

### Failure behaviour

| Condition | Result |
|---|---|
| Webhook call fails for any reason | `failurePolicy` applies |
| Coverage cannot be determined | 503, retriable, whatever the `failurePolicy` |
| Any problem on a Namespace object after coverage is known | Request continues with a warning |
| Status or event write fails | Logged only; admission is unaffected |

## Delivery

Each step is a reviewable PR that leaves the tree working. Nothing calls a webhook until step 5.

| # | Content | Stories |
|---|---|---|
| 1 | Gate, API types, defaults, validation, generated files | – |
| 2 | Settings type, flag and plumbing | – |
| 3 | Registry, write-time authorization, limits, RBAC, printers | US1, US2 |
| 4 | Outbound client and credentials, unused, with their own tests | US4 |
| 5 | Matcher refactor, plugin, coverage, validating dispatch, pause, errors, audit | US1, US2, US5, US6 |
| 6 | Mutating dispatch, reinvocation, patch limits, Namespace labels | US3, US7 |
| 7 | Status, events, metrics | US6 |
| 8 | kubectl commands and describe | US5 |
| 9 | e2e, scale checks, documentation | All |

**Before step 1**: master must be at 1.39, or carry a temporary version bump ([R17](research.md#r17-version-and-dependencies)). The PRD deviations also need owner confirmation before the KEP.

## Requirement coverage

| Requirements | Where |
|---|---|
| FR-001–004, 007 | API types and validation |
| FR-005, 006, 008, 009, 014, 029, 039 | `pkg/registry/admissionregistration/namespacedwebhook` |
| FR-010–013, 015–017 | Plugin index and coverage; FR-012 and FR-015 also at write |
| FR-018–021 | Plugin order; no change to cluster-level dispatch |
| FR-022–027 | Mutating dispatch and patch limits |
| FR-028, 030–035 | `client` |
| FR-036, 037 | Request state and `limits.go` |
| FR-038, 040–044 | `credentials` |
| FR-045–048 | Validation, dispatch, kubectl |
| FR-049–055 | Errors, audit, status, metrics |
| FR-056–058 | RBAC policy, gate, settings |

## Testing focus

Security properties get negative tests, since a mistake there fails silently:

- **Isolation (SC-004)**: self-labelled namespaces, relabelling, forged `status`, a RoleBinding to the team permission, shared Secret misuse.
- **Destinations**: DNS rebinding, encoded and mapped IP addresses, redirects, EndpointSlices pointing at the API server, proxy environment variables ignored.
- **No API server identity**: a server requesting client certificates receives none, including for `default/kubernetes` aliases.
- **Platform policy (SC-005)**: combinations of pause, failure and patch against cluster-level webhooks, admission policies and Pod Security.
- **Redaction**: tokens split across the truncation boundary, and encoded forms.
- **Gate off**: existing webhook integration tests pass unmodified.

Local test servers listen on loopback, which is always blocked. Tests need an injectable dialer that production flags and settings cannot reach.

## Complexity Tracking

No constitution violations to justify.
