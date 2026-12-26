# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced kinds to `admissionregistration.k8s.io/v1alpha1` that let a namespace admin register validating and mutating webhooks for the team's own namespaces, behind the alpha gate `NamespacedAdmissionWebhooks`.

Technical approach, from [research.md](./research.md):

- **Separate plugins, untouched cluster path.** Two new kube-apiserver admission plugins, `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook`, placed directly after their cluster-level counterparts. Cluster-level webhook, policy and Pod Security code is not modified, so their behaviour cannot change (FR-034).
- **Write-time checks in the registry.** Authorization of the writer (Team coverage, Service namespace, Secret access), publication checks, limits and pause validation run in the REST strategies, where disabling an admission plugin cannot remove them.
- **A dedicated outbound client.** No API server identity, resolve-check-dial against denied address ranges, bounded same-host HTTPS redirects, bearer token only from `authSecretRef`. The existing `ClientManager` is not reused because it attaches operator credentials.
- **Operator settings in one file** (`--namespaced-admission-webhook-config`), shared by registry and plugins.
- **Team-visible diagnostics.** Prefixed, sanitized errors; status written by the API server through a rate-limited reporter; events, audit annotations and alpha metrics.
- **kubectl.** `create nvwc|nmwc`, describers, and `kubectl admission pause`.

## Technical Context

**Language/Version**: Go, version pinned by the repository (`go.mod`: 1.27)

**Primary Dependencies**: In-tree only: `k8s.io/api`, `k8s.io/apimachinery`, `k8s.io/apiserver` (admission framework, webhook request/predicate/matchcondition helpers, CEL, audit, egress selector), `k8s.io/client-go` (informers, rest), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`. No new modules; `go.mod`/`go.work`/vendor are not touched.

**Storage**: etcd through the generic registry; two new resources under `admissionregistration.k8s.io`, stored as `v1alpha1`. No migration.

**Testing**: `go test` through `make test`; `make test-integration` with a real kube-apiserver and etcd (`test/integration/apiserver/admissionwebhook`, `test/integration/etcd`); `make verify` for generated code, OpenAPI, feature-gate and lifecycle bookkeeping.

**Target Platform**: `kube-apiserver` (Linux control plane) and `kubectl` (all supported client platforms).

**Project Type**: Kubernetes API extension: API types, registry, API server admission plugins, default RBAC, CLI.

**Performance Goals**: Less than 1 ms added at p99 for requests in namespaces with no team webhooks (SC-008); in practice one gate check and one map lookup. Status writes bounded by number of configs, not request rate.

**Constraints**:

- Cluster-level admission behaviour must be unchanged in every state of a team config (G2, FR-034).
- A team webhook must never see or affect requests outside its namespaces, never receive a credential it was not given, and never make the API server reach a denied address (G6, FR-021–FR-031).
- Repository rules from `AGENTS.md`: generated files only via `make update`; staging is the source of truth and never imports `k8s.io/kubernetes`; license boilerplate on every `.go` file; focused changes with meaningful tests.
- Alpha: off by default, API version off by default.

**Scale/Scope**: Up to 10 configs per namespace (operator-set) × 10 webhooks; teams of 10–40 namespaces; clusters with thousands of namespaces. Roughly: 2 API kinds, 1 config kind, 2 plugins, 2 registries, 3 kubectl commands, 2 describers.

No item is left as NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no principles and no gates. The repository's `AGENTS.md` is used as the effective rule set.

| Gate (from `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Generated files are read-only; run `make update` | PASS: plan lists generators, no hand edits | PASS |
| `go.mod`/`go.work` are generated; no `go mod tidy` | PASS: no new dependencies | PASS |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | PASS: API types, config types and kubectl in staging; plugins and registry in `k8s.io/kubernetes` importing staging only | PASS |
| License boilerplate on every `.go` file | PASS: required of every new file | PASS |
| Changes focused and reviewable | PASS: delivered as the ordered slices below; cluster-level webhook code untouched | PASS |
| Relevant tests, no trivial coverage tests | PASS: tests map to acceptance scenarios (see [quickstart.md](./quickstart.md)) | PASS |
| Comments explain why; actionable error messages | PASS: error texts fixed in [contracts/](./contracts/) | PASS |
| Package names lowercase, single word, match directory | PASS: `namespacedwebhook`, `mutating`, `validating`, `admission` | PASS |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R25
├── data-model.md        # Phase 1: entities, validation, state
├── quickstart.md        # Phase 1: how to validate
├── contracts/
│   ├── api-types.md           # kinds, fields, rejections, call and coverage contract
│   ├── operator-config.md     # gate, flags, config file
│   ├── secret-publication.md  # credential rules
│   ├── observability.md       # errors, status, events, audit, metrics
│   └── kubectl.md             # CLI
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

New paths are marked `+`; existing files that change are marked `~`. Generated outputs are listed separately below.

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── ~ types.go                    # 2 kinds, 2 lists, entry types, client config, status
└── ~ register.go

staging/src/k8s.io/apiserver/pkg/apis/apiserver/
├── ~ types.go, v1alpha1/types.go # NamespacedAdmissionWebhookConfiguration
├── ~ v1alpha1/defaults.go
├── ~ validation/                 # config file validation
└── ~ load/                       # strict file loader

pkg/apis/admissionregistration/
├── ~ types.go                    # internal types
├── ~ v1alpha1/defaults.go        # scope, failurePolicy, timeout, namespaces
└── ~ validation/                 # + namespaced.go, namespaced_test.go

pkg/registry/admissionregistration/
├── + namespacedwebhook/          # shared: authz.go (write-time checks), limits, pause validation
├── + namespacedvalidatingwebhookconfiguration/{strategy.go, storage/}
├── + namespacedmutatingwebhookconfiguration/{strategy.go, storage/}
└── ~ rest/storage_apiserver.go   # v1alpha1 storage; takes config, namespace lister, secret getter

plugin/pkg/admission/namespacedwebhook/
├── + config.go                   # shared deps and initializer interface
├── + source.go                   # informer-backed coverage index and compiled-hook cache
├── + matcher.go                  # exclusions, rules, objectSelector, matchConditions (no authorizer)
├── + client.go                   # credential-free client, destination filter, redirect policy
├── + credentials.go              # Secret resolution, publication check, 5-minute cache
├── + namespaceguard.go           # protected-key diff for Namespace objects
├── + sanitize.go                 # redact, strip, truncate
├── + reporter.go                 # status writer, events
├── + metrics.go, audit.go
├── + mutating/{plugin.go, dispatcher.go, reinvocation.go}
└── + validating/{plugin.go, dispatcher.go}

pkg/features/
└── ~ kube_features.go            # NamespacedAdmissionWebhooks (alpha)

pkg/kubeapiserver/
├── ~ options/plugins.go          # order, registration, default-on
├── ~ options/admission.go        # --namespaced-admission-webhook-config
└── ~ admission/initializer.go    # hands config, service resolver, egress lookup to the plugins

pkg/controlplane/
├── ~ apiserver/admission/config.go   # build the initializer inputs
├── ~ apiserver/options/validation.go # gate requires the kinds to be served
└── ~ instance.go                     # pass listers/getter/config to the REST storage provider

pkg/printers/internalversion/
└── ~ printers.go                 # table columns

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/
├── ~ policy.go                   # aggregate-to-view / aggregate-to-admin rules
└── ~ testdata/cluster-roles.yaml

staging/src/k8s.io/kubectl/pkg/
├── ~ cmd/create/create.go
├── + cmd/create/create_namespacedwebhookconfiguration.go
├── + cmd/admission/{admission.go, pause.go}
├── ~ cmd/cmd.go                  # register `admission`
└── ~ describe/describe.go        # two describers

test/integration/
├── + apiserver/admissionwebhook/namespaced_*_test.go
└── ~ etcd/data.go                # storage fixtures for both kinds
```

Generated or fixture outputs refreshed by `make update` and the listed scripts, never by hand: `zz_generated.*`, `generated.proto`/`generated.pb.go`, `types_swagger_doc_generated.go`, conversion/defaults, `pkg/generated/openapi`, `api/openapi-spec/`, `api/discovery/`, `staging/src/k8s.io/api/testdata/`, client-go typed clients, informers, listers and apply configurations, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`.

**Structure Decision**: Follow the existing layout for an `admissionregistration` kind (staging API types → internal types and validation → registry → REST storage provider) and for an in-tree kube-apiserver admission plugin (`plugin/pkg/admission/<name>`, registered in `pkg/kubeapiserver/options/plugins.go`). The dispatch code is deliberately not placed in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`: that tree serves every generic API server and holds the cluster-level path this feature must not disturb (R1).

## Design

### Request flow

```text
mutating phase:   … in-tree plugins → MutatingAdmissionPolicy → MutatingAdmissionWebhook
                  → NamespacedMutatingAdmissionWebhook        (new; SetShouldReinvoke on change)
                  → [reinvocation pass over the same plugins if requested]
validating phase: … PodSecurity … → ValidatingAdmissionPolicy → AuthorizationConditionsEnforcer
                  → ValidatingAdmissionWebhook
                  → NamespacedValidatingAdmissionWebhook      (new)
                  → ResourceQuota
```

Per request each new plugin: returns if the gate is off; returns for excluded resources and scopes (R10); looks up the ordered hook list for the namespace (R9); skips paused configs with an audit annotation (R19); matches; calls through the dedicated client (R11, R12); applies results with the Namespace-object rules (R14); records audit, metrics and observations (R15–R18).

### Security properties and where each is enforced

| Property | Mechanism | Research |
|---|---|---|
| Cluster guardrails unchanged | Separate plugins; no edits to cluster-level code; validation phase always after all mutation | R1, R2 |
| Reach limited to own namespaces | Coverage index; Team scope needs operator opt-in plus writer authorization in every covered namespace | R7, R9 |
| Cannot block config removal or sit in the auth path | Hard exclusions before matching | R10 |
| No API server identity leaves | Client built without the auth resolver chain | R11 |
| No SSRF into the control-plane network | Resolve, check, dial literal; redirect policy; no proxy | R11 |
| No Secret exfiltration | Writer must be able to read same-namespace Secrets, re-checked at call time; cross-namespace only when published for namespace and host | R12, R13 |
| No credential in output | Redact before truncate; no patch or team-supplied audit annotations | R15, R16 |
| Namespace objects safe | Diff-based guard; never blocking | R14 |
| No permission oracle | `authorizer` unavailable in match conditions | R20 |
| Checks cannot be disabled | Registry, not admission | R7 |

### Delivery slices

Ordered so each is reviewable and testable alone; `/speckit-tasks` breaks them down.

1. **API surface**: gate, external and internal types, defaults, validation, generated code, fixtures. Nothing is dispatched.
2. **Operator config**: config kind, loader, flag, start-up validation.
3. **Registry**: strategies, status subresource, write-time checks, limits, pause validation, table printers, RBAC roles.
4. **Validating plugin, Namespace scope** (Story 1): source, matcher, client with destination filter and no credentials, dispatcher, errors, audit, metrics.
5. **Guardrail proofs** (Story 2): exclusions, adversarial integration tests.
6. **Mutating plugin** (Story 3): dispatcher, patch application, reinvocation.
7. **Team scope** (Story 4).
8. **Credentials and redirects** (Story 5).
9. **Status reporter and events** (Story 6).
10. **Pause** (Story 7).
11. **Namespace objects** (Story 8).
12. **kubectl**: create, describe, `admission pause`.

### Points where the plan departs from or adds to the spec

Each is argued in research; listed here so reviewers see them in one place.

| Item | What | Why | Research |
|---|---|---|---|
| Gate version | Registered at the tree's current version (1.38 today) unless the tree has moved to 1.39 | A gate newer than the binary cannot be enabled | R5 |
| `status.lastWriter` | One status field beyond FR-006 | Needed to enforce FR-029 at call time | R13 |
| `authorizer` in match conditions | Not available to team webhooks | Would expose other identities' permissions | R20 |
| Validating call order | Concurrent calls, results evaluated in FR-025 order | Order is unobservable between validators; latency | R21 |
| Redirect status codes | Only 307/308 followed | Others drop the request body | R11 |
| Response `auditAnnotations` | Discarded | Prevents forging platform-looking audit entries | R16 |
| Authn/authz review resources | Never dispatched | Keeps team webhooks out of the authorization path | R10 |
| Environment HTTP proxy | Not used for team webhooks | Connected address would be unverifiable | R11 |
| Config limit under concurrent creates | Best effort | Bounded overshoot, no security effect | R22 |
| Aggregated API resources | Not covered | They do not pass through kube-apiserver admission | R10 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
