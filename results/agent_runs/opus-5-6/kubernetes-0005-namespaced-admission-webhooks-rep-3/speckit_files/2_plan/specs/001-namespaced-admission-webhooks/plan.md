# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Teams register their own validating and mutating webhooks in their own namespaces. Nothing they configure may weaken a platform decision or use an identity they do not hold.

The approach:

- **Three new kinds** in `admissionregistration.k8s.io/v1alpha1`: the two namespaced configurations, plus a cluster-scoped `AdmissionWebhookTeam` that records which namespaces may host team-wide configs.
- **One new in-tree admission plugin**, `NamespacedAdmissionWebhook`, placed directly after `ValidatingAdmissionWebhook`. That one position is after every platform mutator in the mutating phase and after every platform validator in the validating phase.
- **The plugin also guards writes** to the new kinds, so matching, entitlement and refusal rules have one implementation, used both on write and on every call.
- **A dedicated HTTP client**, because the existing one attaches API server credentials and follows redirects.
- **The existing reinvocation pass** gives platform mutators the last word. Namespaced webhooks never run in that pass.

Rationale for each choice is in [research.md](research.md) (referenced as R1–R20).

## Technical Context

**Language/Version**: Go, version pinned by the repository (`go.work`, `.go-version`)

**Primary Dependencies**: Existing in-tree modules only: `k8s.io/apiserver` (admission, matching, CEL match conditions, audit, warnings, egress selector), `client-go`, `component-base` (gates, metrics), `pod-security-admission`, `gopkg.in/evanphx/json-patch.v4`. No `go.mod` change.

**Storage**: etcd through the generic registry, stored as `v1alpha1`

**Testing**: Go unit tests (`make test`), integration tests with a real API server and etcd (`make test-integration`), `test/declarative_validation`, `test/cmd` for `kubectl`, one feature-gated e2e suite

**Target Platform**: `kube-apiserver` (built-in resources and CRDs) and `kubectl`. Aggregated API servers do not run the plugin.

**Project Type**: API server feature: API types, registry, admission plugin and CLI

**Performance Goals**: under 1 ms p99 added for requests in uncovered namespaces (SC-006). That path does map and lister lookups only: no I/O, no object conversion.

**Constraints**: at most 30 s of namespaced calls per admission phase, inside the existing 34 s request bound; at most 50 in-flight calls per config namespace per API server; credentials cached for 60 s (limit: 5 minutes); no new control-plane component

**Scale/Scope**: 10 configs per namespace, 10 webhooks per config, 40-namespace teams, thousands of namespaces

**Unknowns**: none remain; all are resolved in [research.md](research.md)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no principles. The binding rules in the repository's `AGENTS.md` are used as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass: protobuf, deepcopy, conversion, defaults, clients, OpenAPI and `api/` are all regenerated |
| No manual `go.mod`/`go.work` edits | Pass | Pass: no new dependency |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass: API types, `kubectl` and shared helpers go in staging; the plugin is in `plugin/pkg` |
| License header on every `.go` file | Pass | Pass: `make verify` checks it |
| Focused, reviewable change | At risk because of size | Pass with staging into eight reviewable steps (below) |
| Relevant tests, no trivial ones | Pass | Pass: tests are tied to requirements (below) |
| Package names lowercase, one word, matching the directory | Pass | Pass: `namespacedwebhook` |
| Actionable, specific errors | Pass | Pass: refusal messages are fixed in the [API contract](contracts/admissionregistration-api.md) |

No violation needs a waiver. Additions that a reviewer may question are justified under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── admissionregistration-api.md   # kinds, validation, write checks, RBAC, annotations
│   ├── operator-configuration.md      # gate, plugin configuration, team registration
│   ├── webhook-call.md                # ordering, destinations, credentials, redirects, limits
│   ├── observability.md               # errors, status, events, metrics, audit
│   └── kubectl.md                     # pause, describe, get
└── tasks.md                           # created by /speckit-tasks
```

### Source Code (repository root)

New (N) and changed (C) files. Generated files are omitted.

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go, register.go                          C  three kinds
pkg/apis/admissionregistration/
├── types.go, register.go, fuzzer/                 C  internal types
├── v1alpha1/defaults.go                           C
└── validation/validation.go                       C  static rules, pause bounds
pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/      N  strategy, storage, /status
├── namespacedmutatingwebhookconfiguration/        N  strategy, storage, /status
├── admissionwebhookteam/                          N  strategy, storage
└── rest/storage_apiserver.go                      C  serve kinds only when the plugin can guard them
pkg/features/kube_features.go                      C  NamespacedAdmissionWebhooks

plugin/pkg/admission/namespacedwebhook/            N
├── admission.go            registration, initialization, Admit, Validate
├── apis/namespacedwebhook/ operator configuration (internal, v1alpha1, install, validation)
├── config.go               load, default and validate that configuration
├── index.go                compiled configs by namespace, effectiveness
├── coverage.go             home and label resolution, protected resources, exclusions
├── guard.go                write-time checks on the two config kinds
├── entitlement.go          Service and Secret rules shared by guard and dispatch
├── mutating.go, validating.go   dispatch, budget, failure policy
├── namespaceobject.go      permitted metadata filter, never-block rule
├── client.go, destination.go, credential.go   HTTP client, dial checks, token cache
├── limiter.go              in-flight bound per config namespace
├── failure.go              failure categories, requester-facing errors
├── audit.go                call records, changed paths
├── status.go, events.go    rate-limited reporting
└── metrics/

plugin/pkg/admission/security/podsecurity/admission.go                  C  check on reinvocation (R9)
staging/src/k8s.io/pod-security-admission/admission/                    C  compare before and after
staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/      C  export the hook matcher
staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/     C  export JSON patch application
staging/src/k8s.io/apiserver/pkg/server/options/admission.go            C  report whether a plugin is enabled
pkg/kubeapiserver/options/plugins.go                                    C  plugin order and default-on
pkg/kubeapiserver/admission/{config,initializer}.go                     C  pass network facts to the plugin
pkg/controlplane/apiserver/{config,apis}.go, pkg/controlplane/instance.go   C  wiring
cmd/kube-apiserver/app/server.go                                        C  wiring
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (+ testdata)  C  default roles
pkg/printers/internalversion/printers.go                                C  table columns

staging/src/k8s.io/kubectl/pkg/cmd/admission/                           N  admission pause
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go                               C
staging/src/k8s.io/kubectl/pkg/describe/describe.go                     C

test/integration/apiserver/namespacedwebhook/                           N
test/integration/etcd/data.go, test/declarative_validation/admissionregistration/   C
test/cmd/admission.sh                                                   N
test/e2e/apimachinery/namespaced_webhook.go                             N
test/compatibility_lifecycle/reference/versioned_feature_list.yaml      C  regenerated
```

**Structure Decision**: Follow existing placement. API types live in staging, storage in `pkg/registry`, and the plugin in `plugin/pkg/admission` next to other `kube-apiserver`-only plugins. It is not placed beside the cluster-level webhook plugins in `k8s.io/apiserver`, because that would register it in every aggregated API server (R2).

## Design Overview

### Request flow

```text
Mutating phase, first pass
  in-tree mutators → MutatingAdmissionPolicy → MutatingAdmissionWebhook
    → NamespacedAdmissionWebhook.Admit
         covered? → ordered calls → record before/after → request reinvocation if changed
Mutating phase, second pass (only if something changed)
  in-tree mutators, including PodSecurity.Admit (FR-014 check on the recorded before/after)
    → MutatingAdmissionPolicy → MutatingAdmissionWebhook (IfNeeded)
    → NamespacedAdmissionWebhook.Admit returns immediately
Validating phase, final object
  PodSecurity → ValidatingAdmissionPolicy → AuthorizationConditionsEnforcer
    → ValidatingAdmissionWebhook
    → NamespacedAdmissionWebhook.Validate
         new kinds: write guard          other resources: parallel validating calls
    → ResourceQuota
```

### Matching one request

Cheapest checks run first, and only the last two can do I/O:

1. Gate off, plugin inactive, or the protected-resource or excluded-namespace rule applies: return.
2. Collect candidates: configs in the request's namespace with `scope: Namespace`, plus `scope: Team` webhooks of the homes registered for the namespace's team label.
3. Drop paused, non-effective and non-matching webhooks (rules, `objectSelector`).
4. Evaluate `matchConditions`.
5. Call.

If the namespace is not in the informer cache, its labels come from a live read, and only when some `Team` webhook's rules match. If that read fails, the request fails (FR-007, SC-004). An UPDATE of a Namespace object uses both the old and the new label (FR-009).

### Trust boundaries

| Boundary | Enforced by | Requirements |
|---|---|---|
| Who may cover other namespaces | `AdmissionWebhookTeam`, checked on write and on every request | FR-007 |
| What a team may see and change | Author access checks in the write guard, protected resources in dispatch | FR-005, FR-011 |
| What rides on the requester's identity | Namespace metadata filter; Pod Security comparison on reinvocation | FR-012, FR-014 |
| Where the API server may connect | Check on the resolved address immediately before dialing | FR-017, FR-018 |
| Which credential leaves the cluster, and where to | Entitlement evaluated per call and per redirect | FR-016, FR-019 to FR-022 |
| What text comes back | Fixed failure categories; bodies never retained | FR-021, FR-027 to FR-032 |

### Fail-safe activation

The configuration kinds are served only when the gate is on, `v1alpha1` is enabled **and** the plugin is enabled. Otherwise a config could be stored without its write checks and take effect later. If any condition is missing, the plugin starts no informers, calls nothing and logs why (R4).

## Requirement Coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-004 | [API contract](contracts/admissionregistration-api.md), [data model](data-model.md), R6 (limit) |
| FR-005 | R6, write guard |
| FR-006 to FR-010 | R5, coverage rules in the [data model](data-model.md#derived-rules); FR-008 holds because dispatch never looks at the requester |
| FR-011 | [Protected resources](contracts/operator-configuration.md#built-in-protected-resources) |
| FR-012, FR-013 | R10 |
| FR-014 | R9 |
| FR-015 | R1, R3 |
| FR-016 to FR-018, FR-022, FR-023 | R7, R18, [call contract](contracts/webhook-call.md) |
| FR-019 to FR-021 | R8 |
| FR-024 | R11 |
| FR-025, FR-026 | R17, R19, [kubectl contract](contracts/kubectl.md) |
| FR-027 to FR-032 | R12 to R16, [observability contract](contracts/observability.md) |
| FR-033, FR-034 | R4, R20, [operator contract](contracts/operator-configuration.md) |

## Delivery Steps

Each step compiles, passes `make verify` for its area and can be reviewed alone. The gate stays off by default throughout.

| Step | Content | Stories |
|---|---|---|
| 1 | Gate, API types, defaults, validation, storage, RBAC, generated code | Foundation |
| 2 | Export hook matcher and patch application from `k8s.io/apiserver`; no behaviour change | Foundation |
| 3 | Plugin skeleton, operator configuration, index, coverage for `scope: Namespace`, write guard | 1 |
| 4 | Client, destination checks, `service` and `url` calls without credentials, validating dispatch, errors, limits, audit record | 1, 2, 7 |
| 5 | Mutating dispatch, reinvocation, Namespace filter, Pod Security comparison, changed paths | 2, 5 |
| 6 | `AdmissionWebhookTeam` and `scope: Team` | 3 |
| 7 | Credentials, publication, redirects | 4 |
| 8 | Pause, `kubectl`, status, events, metrics, e2e | 6, 7 |

Steps 4 and 5 must both land before the feature is described as usable: guardrail guarantees (Story 2) are P1.

## Test Strategy

| Area | Level | What must be shown |
|---|---|---|
| Static validation, defaults, pause bounds | Unit | each rule in the API contract, including `namespaceSelector` refusal |
| Write guard | Unit and integration | default `admin` succeeds; `edit` is refused; wildcards need wildcard access; metadata-only changes skip checks |
| Coverage | Unit | exclusions, home registration, old and new label, cache miss, recreated namespace |
| Destination checks | Unit | each refused range, IPv4-mapped and NAT64 forms, mixed DNS answers, rebinding between calls, redirects, endpoints behind a Service |
| Credentials | Unit and integration | owner publication, host binding, withdrawal within the limit, no existence disclosure, no reuse across configs |
| Ordering and reinvocation | Integration | platform mutators run before and after; no namespaced call in the second pass; validators see the final object |
| Guardrail bypass attempts (Story 2) | Integration | every acceptance scenario, run as a user with only namespace `admin` |
| Leakage | Integration | an endpoint that echoes the token and object; search errors, status, events, audit, metrics and logs for both |
| Limits | Unit and integration | 30 s phase budget with `Fail` and `Ignore`; one saturated namespace does not affect another |
| No-config latency | Benchmark | SC-006 on the uncovered path, with 5,000 namespaces and 1,000 configs elsewhere |
| Gate off, API or plugin disabled | Integration | nothing called, kinds not served, stored objects retained |
| `kubectl` | Unit and `test/cmd` | pause, ambiguous names, describe output |

Test webhooks normally listen on loopback, which the plugin refuses. A package-level `...ForTests` override, like the existing `SetServiceResolverForTests`, admits specific test addresses. No flag or configuration field can do so.

## Risks

| Risk | Handling |
|---|---|
| The tree is still at 1.38, so a gate introduced at 1.39 cannot be enabled by default binaries | Integration tests set `BinaryVersion: "1.39"` on the test server; a manual run needs the release team's version bump (R20) |
| The spec departs from the PRD in ways that change what partners were promised | Listed in the spec; PRD owners must confirm before the KEP |
| Refusing the API server's own addresses also refuses backends using the host network on control-plane nodes | Documented; run such backends on the pod network |
| Clusters that reach the internet only through an HTTP proxy cannot use `url` | Known alpha limitation (R7) |
| Lowering `maxConfigurationsPerNamespace` stops the newest excess configs | Reported in status; documented for operators (R6) |

## Complexity Tracking

No gate is violated. These additions go beyond the PRD's outline and are recorded for reviewers.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Cluster-scoped `AdmissionWebhookTeam` kind | FR-007 needs a cluster-administrator-only record that is not a Namespace label | A file on each API server needs a rollout per team and can differ between replicas |
| Separate HTTP client | FR-016, FR-017 and FR-022 | `ClientManager` attaches API server and operator credentials, cannot check resolved addresses, and inherits Go's redirect rules |
| `PodSecurity` gains a mutating-phase check | FR-014 needs the plugin's exemption settings and the object before the team's change | The validating phase receives new attributes, so the earlier object is lost |
| Plugin configuration API group | FR-034 | Flags for new admission plugins are explicitly disallowed in `plugins.go` |
