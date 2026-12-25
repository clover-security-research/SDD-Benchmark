# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Let namespace admins register their own validating and mutating webhooks without weakening platform guardrails.

Two namespaced kinds are added to `admissionregistration.k8s.io/v1alpha1`, enforced by two new kube-apiserver admission plugins. The mutating plugin runs ahead of the other in-tree mutators, so platform admission treats team output as user input. The validating plugin runs after platform validators and before quota. Matching reuses the existing webhook code. Outbound calls use a new, isolated client, because the existing one attaches API server identity, follows redirects freely and shares capacity with platform webhooks. Authority to cover a team, reach a Service or use a Secret is checked in the registry strategies.

## Technical Context

**Language/Version**: Go 1.27 (as pinned by the repository)

**Primary Dependencies**: Existing only: `k8s.io/{api,apimachinery,apiserver,client-go,component-base,kubectl}`, `evanphx/json-patch`, `golang.org/x/sync/singleflight` (already vendored). No new modules.

**Storage**: etcd through the generic registry; protobuf

**Testing**: `go test` through `make test`; integration tests with `kubeapiservertesting`; e2e in `test/e2e/apimachinery`

**Target Platform**: kube-apiserver on Linux; kubectl on all platforms

**Project Type**: Kubernetes API, admission plugin and CLI change

**Performance Goals**: Under 1 ms added at p99 where no namespaced webhook applies (SC-008)

**Constraints**: At most 30 s added per request; credential changes effective within 5 minutes; no change to cluster-level webhook behaviour; alpha, off by default

**Scale/Scope**: 10 configs per namespace and 10 webhooks per config; thousands of namespaces; teams of 10-40 namespaces

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules are those in `AGENTS.md`.

| Gate | Before design | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass: types and tags are hand-written, the rest generated |
| No manual `go.mod`/`go.work` edits | Pass | Pass: no new modules |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass: plugin is in `plugin/pkg`; staging gets only API types, config types, the matcher extraction and request state |
| License header on every `.go` file | Pass | Pass |
| Focused, reviewable changes | At risk: large feature | Pass with the slices below |
| Meaningful tests, no filler | Pass | Pass: see Test strategy |
| Actionable errors | Pass | Pass: every refusal names the missing permission or setting |

No violations need justifying.

## Design

Detail and alternatives are in [research.md](./research.md).

### Request flow

```text
filter: attach per-request state (30 s budget, audit sequence)
  -> NamespaceLifecycle, NamespaceExists
  -> NamespacedMutatingAdmissionWebhook     serial, own extra round, never on chain reinvoke
  -> other in-tree mutators, MutatingAdmissionPolicy, MutatingAdmissionWebhook   (unchanged)
  -> registry strategy                      for the new kinds: reference and team checks
  -> validators, ValidatingAdmissionWebhook (unchanged)
  -> NamespacedValidatingAdmissionWebhook   parallel
  -> ResourceQuota
```

### Components

| Component | Responsibility | Requirements |
|---|---|---|
| API types, validation | schema, limits, pause format, `namespaceSelector` refusal | FR-001, 002, 028 |
| Registry strategies | permission checks, `authorizedTeam`, config limit, status isolation | FR-002, 003, 007, 008, 012, 023, 024 |
| `source` | snapshot of hooks by home namespace and team; accessor cache | FR-005, 006, 010 |
| `dispatcher` | matching, pause, protected objects, rounds, enforcement, warnings | FR-004, 009, 016-022, 028 |
| `client` | destinations, TLS, redirects, limits, error categories | FR-011, 013-015, 025, 027, 029 |
| `credentials` | Secret cache, declaration, redaction | FR-023-026 |
| `reporter` | audit, metrics, status, events | FR-030-033 |
| Request state in apiserver | budget across phases, rounds and retries | FR-027, 032 |
| Operator config | one file shared by registry and plugins | FR-035 |
| RBAC bootstrap | gated `admin` and `view` rules | FR-003 |
| kubectl | `admission pause`, describe | FR-034 |

### Security invariants

Each needs a test that fails if the invariant is broken.

1. No outbound request carries API server identity. Only `Dial` is taken from the shared resolver.
2. The address checked is the address dialled, on every redirect.
3. No bytes are sent before TLS and API-server-peer checks pass.
4. A credential goes only to a destination approved for it; if approval fails there is no call.
5. `authorizedTeam` changes only when the requester holds `cover` for the new value.
6. Metadata-only updates, including pauses by cluster-admins, never extend coverage.
7. Namespaced mutation never runs after platform mutation.
8. Missing coverage data refuses the request; it never skips a webhook.
9. Remote text reaches only the requester, redacted before truncation.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── access.md
│   ├── outbound-call.md
│   ├── observability.md
│   ├── operator-config.md
│   └── kubectl.md
├── checklists/requirements.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
└── types.go, register.go                         # new kinds
pkg/apis/admissionregistration/
├── types.go, register.go
├── v1alpha1/defaults.go
├── fuzzer/fuzzer.go
└── validation/validation.go                      # shared with cluster-level webhook validation
pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/     # strategy.go, storage/
├── namespacedmutatingwebhookconfiguration/       # strategy.go, storage/
├── namespacedwebhook/                            # shared authz, team recording, config limit
└── rest/storage_apiserver.go                     # gated registration
plugin/pkg/admission/namespacedwebhook/
├── mutating.go, validating.go                    # the two plugins
├── dispatcher.go, source.go, protection.go
├── client/                                       # destination policy, transport, redirects
├── credentials/                                  # declaration parsing also used by the registry
└── reporter/                                     # audit, metrics, status, events

staging/src/k8s.io/apiserver/pkg/
├── features/kube_features.go                     # NamespacedAdmissionWebhooks
├── admission/plugin/webhook/generic/             # extract HookMatcher
├── endpoints/request/, endpoints/filters/        # per-request state
├── server/config.go                              # install the filter when gated on
└── apis/apiserver/{.,v1alpha1,load,validation}/  # operator config
pkg/kubeapiserver/options/{plugins,admission}.go  # order, registration, flag
pkg/controlplane/apiserver/                       # options/validation.go, config.go, apis.go wiring
pkg/controlplane/instance.go                      # clients and config for the REST provider
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
pkg/printers/internalversion/printers.go

staging/src/k8s.io/kubectl/pkg/
├── cmd/admission/                                # admission.go, pause.go
├── cmd/cmd.go, describe/describe.go, scheme/install.go

test/integration/apiserver/namespacedwebhook/
test/integration/etcd/data.go
test/e2e/apimachinery/namespaced_webhook.go
```

Plus output of `make update` (deepcopy, conversion, defaults, validation, protobuf, OpenAPI, clients, informers, listers, apply configurations, API testdata, feature list, metrics docs).

**Structure Decision**: Follow the existing split: external types in staging, internal types and storage in `pkg`, kube-only plugins in `plugin/pkg/admission`. The declaration parser and destination rules sit in subpackages free of admission dependencies, so registry and plugin share one implementation.

## Delivery slices

Each is a reviewable pull request that leaves the tree working. Nothing is reachable while the gate is off.

| # | Slice | Stories |
|---|---|---|
| 1 | Extract `generic.HookMatcher`; no behaviour change | - |
| 2 | Gate, API types, validation, storage code (not yet registered), operator config and startup checks | 1 |
| 3 | Outbound client: destinations, TLS, redirects, errors | 1, 2 |
| 4 | Serve the validating kind, with RBAC; request state and validating plugin for `scope: Namespace`; audit; Service and local Secret checks; never-dispatched and never-blocked objects | 1, 2 |
| 5 | Status, metrics, events, `describe` | 2 |
| 6 | Pause and `kubectl admission pause` | 6 |
| 7 | Team permission, `authorizedTeam`, `scope: Team` | 3 |
| 8 | Serve the mutating kind, with RBAC; mutating plugin, protected types, exempt requesters, internal reinvocation | 4 |
| 9 | Local tokens, then shared credentials | 5 |
| 10 | Mutable Namespace labels | 7 |
| 11 | e2e, benchmark, documentation | all |

Until its slice lands, `scope: Team`, `authSecretRef` and the mutating kind are refused or not served; they are never accepted and ignored. Pause comes before team scope and mutation because it is the recovery route for both.

## Test strategy

- **Unit**: destination table (all address classes, embedded IPv4, mixed DNS answers); URL prefix matching; redirect and credential combinations; redaction across a truncation boundary; `authorizedTeam` transition table; pause limits with a fake clock; budget with parallel calls; Namespace label diffs; validation and round-trip fuzzing.
- **Integration**: one test per acceptance scenario, plus chain order against in-tree plugins, MAP and cluster webhooks; conflict-retry audit records; CR coverage; webhooks matching `*` not intercepting their own config, access reviews or excluded namespaces; platform webhooks and VAP *still* intercepting the new kinds; gate off and on again; startup failure without `v1alpha1`.
- **Guardrail equivalence (SC-004)**: run the same rejected objects with and without hostile team configs and compare results.
- **Regression**: existing `admissionwebhook` and `cel` integration suites pass unmodified.
- **Benchmark**: dispatch with no applicable hooks and 5,000 configs elsewhere.
- SC-006 is a user study; SC-009 and SC-010 are measured by partners after release.

## Prerequisites and open risks

| Item | Handling |
|---|---|
| **Version**: the tree is at 1.38; a 1.39 gate cannot be enabled | Wait for the release team's bump before slices needing integration tests merge |
| **Spec deviations from the PRD** need PM and API-review sign-off | Get it before slice 2 merges; API names here (`webhookteams`, `cover`, `authorizedTeam`, the annotation, the flag) need the same review |
| Aggregated API servers are not covered | Alpha limitation, documented (R3) |
| Access-review requests are never sent, narrowing FR-009 | Deliberate (R15); confirm in review |
| TLS-terminating API server load balancers cannot be detected | Operators list them in `deniedHosts` or `deniedCIDRs` (R8) |
| Config limit can overshoot under simultaneous creates on several API servers | Bounded; not a security boundary (R19) |
| GitOps controllers running as cluster-admin pass every permission check for whatever they sync | Document: use impersonation or scoped accounts |
| Clusters that reach the internet only through `HTTPS_PROXY` cannot use URL destinations | Document the egress selector route (R7) |
| Up to two status writes a minute per active config | Load-test; raise the interval to 1 minute if needed, still within FR-030 |

## Complexity Tracking

No gate violations. Additions that may look avoidable:

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate outbound client | FR-013 to 015, 025, 027 | Existing client attaches API server identity, follows 10 redirects and shares its cache |
| Per-request state in a filter | Budget and audit must span phases and retries | Admission attributes are rebuilt for each |
| Operator config file and flag | Registry and plugins need the same settings | Per-plugin admission config cannot reach the registry |
