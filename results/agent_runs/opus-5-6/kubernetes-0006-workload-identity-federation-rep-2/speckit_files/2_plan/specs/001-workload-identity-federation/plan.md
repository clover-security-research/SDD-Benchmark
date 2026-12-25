# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Let a namespace admin trust an external OIDC issuer to act as a ServiceAccount, through a new alpha resource `WorkloadIdentityFederation`.

A new token authenticator in kube-apiserver runs after all existing ones. It picks the federation a token is for, verifies the token fully with the repository's existing OIDC code, checks consent and that the ServiceAccount exists, and returns that ServiceAccount's identity. A new issuer fetcher obtains the signing keys and is the only component that contacts tenant-chosen URLs; it enforces the destination rules on every connection.

Three security checks live in API storage, where they cannot be switched off as an admission plugin can: permission to assert groups and extras, permission to grant consent, and the per-namespace limit.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: Already vendored: `coreos/go-oidc/v3`, `go-jose/v4`, `cel-go`, `golang.org/x/time/rate`, client-go. No new dependencies

**Storage**: etcd through the generic registry store. One new resource, and one new field on core/v1 `ServiceAccount`

**Testing**: `make test`, `make test-integration`, declarative validation tests, Go benchmarks

**Target Platform**: kube-apiserver on Linux; kubectl on all its platforms

**Project Type**: Feature inside an existing API server and CLI

**Performance Goals**: At 1,000 federated requests per second per API server, at most 2 ms added at p99, with every distinct token verified (SC-004)

**Constraints**: Revocation within 60 s on every API server. No verification shortcut. No connection to unpermitted addresses. No tenant values in metric labels. Off by default with no change in behaviour

**Scale/Scope**: 50 federations per namespace by default; 100+ product teams from one namespace with the limit raised; the authenticator must not slow down as total federations grow

No open clarifications. Choices made are in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates come from `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass. API, clients, OpenAPI, protobuf, RBAC test data and feature lists are all regenerated |
| `go.mod` and `go.work` untouched by hand | Pass | Pass. No new dependencies |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass. Staging gets API types, `oidc` options and kubectl. ServiceAccount-aware code stays in the main repository |
| License header on every `.go` file | Pass | Pass. Checked by `make verify` |
| Focused, reviewable changes | Pass | Pass, delivered as the ordered commits below |
| Relevant tests, no trivial ones | Pass | Pass. Tests follow the spec's scenarios and the security rules |
| Specific, actionable errors | Pass | Pass, except token refusals, which FR-023 requires to be uninformative. The federation's status carries the detail |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── authentication.md
│   ├── kubectl.md
│   └── server-config.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

New code is marked `+`. Generated files are omitted.

```text
staging/src/k8s.io/
├── api/
│   ├── authentication/v1alpha1/{types,register}.go    # WorkloadIdentityFederation
│   └── core/v1/types.go                               # ServiceAccount.acceptedFederations
├── apiserver/
│   ├── pkg/apis/apiserver/validation/validation.go    # export variant taking a field path
│   ├── pkg/authentication/serviceaccount/util.go      # extra attribute keys
│   └── plugin/pkg/authenticator/token/oidc/oidc.go    # DisableDistributedClaims, DisableMetrics
└── kubectl/pkg/
    ├── cmd/create/create_workloadidentityfederation.go   +
    └── describe/describe.go

pkg/
├── features/kube_features.go                          # gate, alpha in 1.39
├── apis/authentication/                               # internal types, conversion, defaults, fuzzer
│   └── validation/validation.go                       # includes shared-issuer subject rules
├── apis/core/{types.go,validation/validation.go}      # acceptedFederations
├── registry/
│   ├── authentication/
│   │   ├── workloadidentityfederation/strategy.go            +
│   │   ├── workloadidentityfederation/storage/storage.go     + permission checks and limit
│   │   └── rest/storage_authentication.go
│   └── core/serviceaccount/
│       ├── strategy.go                                # clear or preserve field when gate is off
│       └── storage/storage.go                         # consent permission check
├── kubeapiserver/
│   ├── options/authentication.go                      # flags and their validation
│   └── authenticator/config.go                        # append authenticator, expose operator issuers
├── controlplane/{instance.go,apiserver/{apis,config}.go}     # wiring
└── printers/internalversion/printers.go

plugin/pkg/auth/
├── authenticator/token/federation/                    +
│   ├── authenticator.go                               # selection, checks, identity
│   ├── store.go                                       # compiled federations and indexes
│   ├── status.go                                      # conditions and recent subjects
│   ├── metrics.go
│   └── issuer/
│       ├── destination.go                             # hop classes and address rules
│       ├── fetcher.go                                 # discovery, JWKS, failure reasons
│       └── manager.go                                 # shared entries, schedule, key set
└── authorizer/rbac/bootstrappolicy/policy.go

test/
├── integration/apiserver/federation/                  +
├── integration/etcd/data.go
└── declarative_validation/authentication/workloadidentityfederation/   +
```

**Structure Decision**: The authenticator sits beside the bootstrap-token authenticator in `plugin/pkg/auth/authenticator/token`, because it depends on ServiceAccount code that staging must not import. The `issuer` package is separate so that everything touching tenant-chosen URLs can be reviewed and tested alone.

## Key Design Decisions

| Area | Decision | Detail |
|---|---|---|
| Verification | Reuse `oidc.New` with our own key set. Disable distributed claims and per-issuer metrics. Check `nbf` and `iat` again at 60 s | R1 |
| Keys | One fetch loop per (issuer, discovery URL, CA). Last good keys are kept. Tokens wait at most 5 s | R2 |
| Destinations | Every hop classified; the checked IP is the one dialled; Services resolved through the lister | R3 |
| Selection | Default audience names one federation. For custom audiences the oldest wins, and an undecided older one means refusal | R4 |
| Caching | Only the existing exact-token cache | R5 |
| Consent | Gated field on ServiceAccount, checked on write and at every authentication | R6 |
| Write permissions and limit | Enforced in storage, not in an admission plugin | R7 |
| Status | Each API server writes only its own changes | R9 |
| Deletion | An object being deleted counts as deleted | R12 |

## Delivery Order

Each step builds and passes tests on its own. The feature does nothing until step 6.

1. **Version**: bump `DefaultKubeBinaryVersion` to 1.39, unless upstream already has (R10).
2. **API**: gate, types, validation, strategy, storage without extra checks, etcd test data, generated code.
3. **Write protection**: group, extra and consent checks; per-namespace limit; default role rules.
4. **Issuer package**: destination rules, fetcher, manager.
5. **`oidc` options**: the two new switches and the field-path validation variant.
6. **Authenticator**: store, selection, identity, flags, wiring, metrics. Stories 1, 2, 4, 5, 6, 7 and 8 become testable.
7. **Status writer**: conditions and recent subjects. Story 3.
8. **kubectl**: create, describe and printer columns.
9. **Benchmarks**, then any tuning needed for SC-004.

Step 3 must merge before step 6, so there is never a build in which federations authenticate without the write checks.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-005 | API types, storage, RBAC policy |
| FR-006, FR-009 to FR-013 | `pkg/apis/authentication/validation`; repeated at authentication where flags matter |
| FR-007, FR-008 | Options, `store.go` |
| FR-014 to FR-023 | `authenticator.go`, `config.go` |
| FR-024, FR-025 | ServiceAccount storage, `authenticator.go` |
| FR-026 to FR-029 | Validation, federation storage, `authenticator.go` |
| FR-030 to FR-035 | `issuer/` |
| FR-036 to FR-038 | `status.go`, `issuer/fetcher.go` |
| FR-039, FR-040 | kubectl |
| FR-041 to FR-043 | `config.go`, `metrics.go`, feature gate |

## Risks

| Risk | Handling |
|---|---|
| The spec's departures from the PRD are not signed off | Get sign-off before step 2. Consent and audience format shape the API |
| A new field on a stable core type needs API review | Gated and dropped when off. Raise it with reviewers early |
| A gap in the destination rules exposes internal services | Isolated package, table tests over address ranges, rebinding and redirect tests, security review before step 6 |
| Changing shared `oidc` code affects operator JWT authentication | New options default to current behaviour; existing tests must pass unmodified |
| SC-004 is not met | Keep full verification and revisit the target, as the spec says |
| A tenant repeatedly edits issuer URLs to generate outbound traffic | Bounded by the namespace limit, one fetch loop per issuer, and API Priority and Fairness. Reassess for beta |
| A federated caller whose ServiceAccount may create tokens can mint one that outlives the federation | Same as any ServiceAccount today. User documentation must warn about it |

## Complexity Tracking

No violations to justify.
