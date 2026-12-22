# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced kinds, `NamespacedValidatingWebhookConfiguration` and
`NamespacedMutatingWebhookConfiguration` (`admissionregistration.k8s.io/v1alpha1`, short names
`nvwc`/`nmwc`), and two new kube-apiserver admission plugins, `NamespacedMutatingAdmissionWebhook` and
`NamespacedValidatingAdmissionWebhook`, placed immediately after their cluster-level counterparts
in the admission chain, behind the alpha `NamespacedAdmissionWebhooks` gate.

Approach (details in [research.md](./research.md)):
- **Separate plugins, shared building blocks** (R1): reuse webhook accessors, rule/object matchers,
  CEL match conditions, AdmissionReview construction and the patch path; ordering gives "platform
  mutation first, all validation on the final object" and cross-set `IfNeeded` reinvocation without
  touching the cluster plugins.
- **Coverage index** (R7): copy-on-write snapshot keyed by namespace and by recorded team; old ∪ new
  labels for Namespace UPDATE; live-GET fallback for brand-new namespaces; empty-snapshot fast path.
- **Write-time guardrails in the registry strategy** (R3–R5, R9, R12): team-scope grant
  (`register` on virtual `webhookteams/<team>`), Secret `get` check, same-team Service targets,
  literal-destination denylist, pause window ≤30 min, per-namespace/per-team limits, server-owned
  `status.recordedTeam`.
- **Isolated HTTP client** (R6): own `ClientManager` without kubeconfig credentials, same egress
  wrapper and service resolver as cluster webhooks, no redirects, dial-time destination guard, bearer
  token from a 60 s Secret cache injected per request.
- **Observability** (R10, R16): `<ns>/<config>/<webhook>:` error prefix with class/status/1 KiB body,
  coalesced status writer, rate-limited events, ALPHA metrics, audit annotations with a namespaced
  prefix that never collides with cluster webhook keys.
- **kubectl** (R13): `create nvwc|nmwc`, `admission pause`, describers and printers.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`/`.go-version`); Kubernetes v1.39 development cycle

**Primary Dependencies**: in-repo only — `k8s.io/apiserver` admission framework
(`pkg/admission/plugin/webhook/*`, `pkg/util/webhook`), `k8s.io/api`, `k8s.io/apimachinery`,
`k8s.io/client-go` (informers, loopback clients, events), `k8s.io/component-base` (feature gates,
metrics), `k8s.io/kubectl`. No new third-party modules.

**Storage**: etcd via generic registry (`/registry/namespacedvalidatingwebhookconfigurations/<ns>/<name>`,
`/registry/namespacedmutatingwebhookconfigurations/<ns>/<name>`); in-memory coverage snapshot and
Secret token cache per API server.

**Testing**: Go `testing` unit tests (`make test`), integration (`make test-integration`, in-process
apiserver + `webhook/testing` HTTPS servers), API round-trip/fuzz and `testdata/HEAD` compatibility
fixtures, etcd storage-path test, Ginkgo e2e tagged `[Feature:NamespacedAdmissionWebhooks]`, Go benchmark for SC-007.

**Target Platform**: kube-apiserver (Linux) and `kubectl` (all supported platforms).

**Project Type**: Distributed system control plane — API types + registry + admission plugins + CLI in the Kubernetes monorepo (staging-first).

**Performance Goals**: <1 ms p99 added admission latency for namespaces with no namespaced webhooks
(SC-007; target: single atomic load + map lookup, 0 allocations); pause effective ≤10 s (SC-004).

**Constraints**: credential values never leave the dispatcher (SC-006); no cluster-level decision
may change (FR-021); no fail-open on namespace cache lag; per-request cap of 20 namespaced webhooks;
timeouts 1–30 s.

**Scale/Scope**: 10–40 namespaces per team; ≤10 configs per namespace, ≤10 webhooks per config,
≤10 team-scoped configs per team; clusters with thousands of namespaces (index memory O(configs)).

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles only), so it
yields no enforceable gates. The repository's `AGENTS.md` rules are applied as the effective
constitution:

| Gate (AGENTS.md) | Pre-design | Post-design | How the plan complies |
|---|---|---|---|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`, OpenAPI, clients, apply configs, `testdata/HEAD`) | PASS | PASS | Only `types.go`, hand-written conversion/defaults/validation, registry, plugins edited; everything else via `make update` |
| `go.mod`/`go.work` generated; never `go mod tidy` | PASS | PASS | No new external dependencies; new staging imports are intra-repo |
| Staging is source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | Plugins, settings type, error helpers, metrics, transport guards in `staging/src/k8s.io/apiserver`; kubectl in `staging/src/k8s.io/kubectl`; registry, flags, RBAC, printers in `pkg/`/`plugin/` (allowed to import staging) |
| Boilerplate header on every new `.go` file | PASS | PASS | Enforced by `hack/verify-boilerplate.sh` in quickstart prerequisites |
| Focused, reviewable changes | PASS (with note) | PASS (with note) | Feature is large; tasks should land as a PR series: (1) API types+codegen, (2) registry/strategy+RBAC, (3) transport guards+errors, (4) plugins, (5) status/events/metrics, (6) kubectl, (7) e2e — see Complexity Tracking |
| Relevant tests, no trivial coverage tests | PASS | PASS | Test list in [quickstart.md](./quickstart.md) maps to spec scenarios/edge cases |
| Comments explain why; actionable error messages | PASS | PASS | Error messages fixed in [contracts](./contracts/) name the object, permission, limit or failure class |

Result: no violations. Feature-process obligations outside AGENTS.md (KEP + API review for the eight
**[PRD change]** items, PRR for the alpha gate) are noted for the authors; they do not block this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-types.md
│   ├── kubectl.md
│   └── runtime-observables.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Hand-edited files and new packages (generated outputs omitted; produced by `make update`):

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                       # new kinds, webhook/clientConfig/status types, aliases
└── register.go                    # addKnownTypes

staging/src/k8s.io/apiserver/pkg/
├── features/kube_features.go      # NamespacedAdmissionWebhooks (alpha 1.39, default off)
├── admission/
│   ├── initializer/interfaces.go  # WantsNamespacedWebhookSettings
│   ├── metrics/metrics.go         # 3 ALPHA namespaced webhook metrics
│   └── plugin/webhook/
│       ├── errors/                # namespaced rejection/failure formatting, 1 KiB excerpt
│       ├── predicates/rules/rules.go   # exempt list += two new kinds
│       ├── mutating/dispatcher.go      # factor patch apply + annotator prefix for reuse
│       └── namespaced/            # NEW
│           ├── config/            # Settings {TeamLabel, ExcludedNamespaces, MaxConfigsPerNamespace, DeniedCIDRs}
│           ├── accessors.go       # WebhookAccessor for namespaced items (identity <ns>/<config>/<webhook>)
│           ├── index/             # CoverageIndex snapshot + informer handlers + cap ordering
│           ├── generic/           # shared plugin base: gate check, exemptions, coverage, pause, cap, client
│           ├── mutating/          # NamespacedMutatingAdmissionWebhook plugin + dispatcher + Namespace patch guard
│           ├── validating/        # NamespacedValidatingAdmissionWebhook plugin + dispatcher
│           ├── credentials/       # SecretTokenCache (60 s TTL, singleflight)
│           └── status/            # coalescing status writer + event rate limiter
└── util/webhook/
    ├── client.go                  # opt-in hooks: no-redirect RoundTripper, guarded dialer
    └── destination.go             # NEW: denied-address evaluation (loopback, link-local, self, CIDRs)

pkg/
├── apis/admissionregistration/
│   ├── types.go                   # internal types
│   ├── v1alpha1/defaults.go       # failurePolicy=Fail, timeout=10, scope=Namespace, reinvocation=Never, objectSelector={}
│   ├── validation/validation.go   # ValidateNamespaced{Validating,Mutating}WebhookConfiguration[Update], pause annotation
│   └── fuzzer/fuzzer.go
├── registry/admissionregistration/
│   ├── namespacedvalidatingwebhookconfiguration/{strategy.go,authz.go,storage/storage.go}   # NEW
│   ├── namespacedmutatingwebhookconfiguration/{strategy.go,authz.go,storage/storage.go}     # NEW
│   └── rest/storage_apiserver.go  # v1alpha1Storage wiring; settings + loopback client
├── controlplane/apiserver/apis.go, pkg/controlplane/instance.go   # pass settings/client to RESTStorageProvider
├── kubeapiserver/
│   ├── options/plugins.go         # register + order + default-on
│   ├── options/namespacedwebhooks.go   # NEW flags + validation
│   └── admission/initializer.go   # inject Settings into plugins
├── features/kube_features.go      # genericfeatures entry
└── printers/internalversion/printers.go   # table columns

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # admin/view aggregation (gated) + testdata fixtures

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/create_namespacedwebhook.go   # NEW: create nvwc|nmwc
├── cmd/admission/{admission.go,pause.go}    # NEW: kubectl admission pause
├── cmd/cmd.go                               # register "admission"
└── describe/describe.go                     # describers

test/
├── integration/apiserver/admissionwebhook/namespaced/   # NEW integration suite
├── integration/etcd/data.go                             # storage paths
├── e2e/apimachinery/namespaced_webhook.go               # NEW alpha e2e
└── compatibility_lifecycle/reference/versioned_feature_list.yaml
```

**Structure Decision**: Follow the existing Kubernetes layout: API types in `staging/src/k8s.io/api`,
runtime in `staging/src/k8s.io/apiserver` beside the existing webhook plugins (new `namespaced/`
subtree), registry/flags/RBAC/printers in `pkg/` and `plugin/`, CLI in `staging/src/k8s.io/kubectl`,
tests in `test/`. The cluster-level `generic.Webhook` and dispatchers are reused by extraction
(small refactors in `mutating/dispatcher.go`) rather than modified in behaviour.

## Phase 0: Research — complete

[research.md](./research.md): R1 plugin topology · R2 API shape · R3 recorded team · R4 team grant ·
R5 Secret auth + cache · R6 HTTP client isolation, redirects, destination guard · R7 coverage index ·
R8 caps/limits · R9 pause · R10 status/events/metrics/audit · R11 exemptions · R12 operator flags ·
R13 kubectl · R14 gate vs storage · R15 Namespace patch guard · R16 error formats · R17 tests.

## Phase 1: Design — complete

- [data-model.md](./data-model.md) — entities, validation, pause state machine, coverage snapshot.
- [contracts/api-types.md](./contracts/api-types.md) — Go/JSON/proto shape, endpoints, write-time errors.
- [contracts/runtime-observables.md](./contracts/runtime-observables.md) — chain order, review request, error texts, audit, metrics, events, flags, RBAC.
- [contracts/kubectl.md](./contracts/kubectl.md) — `create nvwc|nmwc`, `admission pause`, get/describe output.
- [quickstart.md](./quickstart.md) — unit/integration/bench/e2e validation scenarios mapped to spec stories.

Agent context: no `update-agent-context` script is shipped in `.specify/scripts/bash`; nothing to update.

**Post-design Constitution Check**: re-evaluated above — all gates PASS.

## Requirement traceability (summary)

| FR | Design element |
|---|---|
| 001–003, 006 | API types + defaults + validation (R2) |
| 004–005 | strategy Service/URL checks; guarded dialer (R6) |
| 007–013 | CoverageIndex + exemptions (R7, R11) |
| 009 | team grant + `status.recordedTeam` (R3, R4) |
| 014–016 | Secret authz + token cache + per-request header (R5) |
| 017–019 | isolated ClientManager, no-redirect transport, shared egress/service resolver (R6) |
| 020–021 | plugin ordering + separate reinvocation key (R1) |
| 022 | Namespace patch guard (R15) |
| 023 | pause annotation validation + snapshot (R9) |
| 024 | error helpers (R16) |
| 025–028 | status writer, events, metrics, audit (R10) |
| 029 | kubectl (R13) |
| 030 | bootstrap policy (runtime-observables RBAC) |
| 031 | gate + storage independence (R14) |
| 032 | kube-apiserver flags + shared Settings (R12) |
| 033 | deterministic cap (R8) |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Large cross-cutting change (API, registry, apiserver runtime, kubectl, RBAC, tests) vs. "keep changes focused" | The spec's P1 stories need API + registry authz + runtime together to be usable or safe | A single mega-PR is unreviewable; plan splits into 7 sequential PRs, each compiling and tested on its own, gated off by default |
| Separate `ClientManager` and transport wrappers for namespaced webhooks | Prevents kubeconfig credential leakage, redirects and SSRF to control-plane addresses (FR-005, FR-017) | Reusing the cluster `ClientManager` hands platform credentials to team-chosen hosts |
| In-apiserver status writer | Call outcomes only exist inside the API server (FR-025) | A controller-manager controller cannot observe calls |
