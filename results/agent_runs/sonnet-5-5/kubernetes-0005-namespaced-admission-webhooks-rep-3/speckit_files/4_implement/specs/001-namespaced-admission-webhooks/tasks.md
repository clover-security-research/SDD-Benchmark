---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api-v1alpha1.md, contracts/runtime-behavior.md, quickstart.md

**Tests**: Included. plan.md and research.md (R11) call for unit, integration, kubectl and one alpha e2e test, each tied to an FR/SC item.

**Organization**: Grouped by user story. Foundation (gate, API, registry, RBAC, `namespaced` package skeleton) comes first because every story needs the API and the second hook source.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files, no dependency on an incomplete task
- **[Story]**: US1..US7 from spec.md
- Generated files (`zz_generated.*`, `generated.pb.go`, testdata fixtures, openapi, clients, applyconfigurations) are produced only by `make update`, never hand-edited.
- Every new `.go` file needs the license header from `hack/boilerplate/boilerplate.go.txt`.
- Field constraints live in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Kubernetes monorepo. Paths are repository-relative, as laid out in plan.md "Source Code". `$WH` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`.

---

## Phase 1: Setup

**Purpose**: Gate and the empty package the rest of the work hangs on

- [X] T001 Add the `NamespacedAdmissionWebhooks` feature (alpha, default false) in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and its versioned spec in `pkg/features/kube_features.go`
- [X] T002 [P] Create the package skeleton `$WH/namespaced/` (doc.go with license header) for the files listed in plan.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, validation, registry, RBAC, operator config, and the hook-source seam. No story can run without them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API and registry

- [X] T003 Define the v1alpha1 kinds `NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration` (+ lists), webhook entry types, `NamespacedWebhookClientConfig` (incl. `bearerTokenSecretRef`), scope enum and `NamespacedWebhookConfigurationStatus` in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, and register them in `register.go` there. Follow `data-model.md` for every field; there is no `namespaceSelector` field (FR-001)
- [X] T004 Mirror the types in the internal API in `pkg/apis/admissionregistration/types.go` and `register.go`; extend the fuzzer in `pkg/apis/admissionregistration/fuzzer/`
- [X] T005 [P] Defaults in `pkg/apis/admissionregistration/v1alpha1/defaults.go`: `data-model.md` `Webhook entry.scope`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.reinvocationPolicy`, `Webhook entry.matchPolicy`. Add conversion in `conversion.go` only if codegen needs it
- [X] T006 Validation in `pkg/apis/admissionregistration/validation/validation.go` for both kinds, citing `data-model.md` `Webhook entry.name`, `Webhook entry.rules`, `Webhook entry.matchConditions`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions`, `Webhook entry.timeoutSeconds`, `Webhook entry.scope`, `NamespacedWebhookClientConfig.url`, `NamespacedWebhookClientConfig.service`, `NamespacedWebhookClientConfig.bearerTokenSecretRef`, `NamespacedValidatingWebhookConfiguration.webhooks[]` (1..10), and the status write rules for `NamespacedWebhookConfigurationStatus.coveredNamespaces`, `lastCallTime`, `lastError`, `conditions`. Errors are field errors per `contracts/api-v1alpha1.md` (FR-003, FR-004)
- [X] T007 [P] Validation unit tests in `pkg/apis/admissionregistration/validation/validation_test.go` covering each rule from T006 including http URL, both/neither of url+service, 11 webhooks, bad timeout, unknown scope
- [X] T008 [P] Install both kinds in `pkg/apis/admissionregistration/install/` behind the gate (check existing install wiring for gated v1alpha1 kinds)
- [X] T009 [P] Registry for validating kind: `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `storage/` (shortname `nvwc`, category `api-extensions`, `/status` subresource, status strategy that only accepts status writes)
- [X] T010 [P] Registry for mutating kind: `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` and `storage/` (shortname `nmwc`, `/status`)
- [X] T011 Register both storages behind the gate in `pkg/registry/admissionregistration/rest/storage_apiserver.go`
- [X] T012 Run `make update` to generate deepcopy, defaults, conversion, protobuf, openapi, applyconfigurations, clients, informers, listers, API docs and `staging/src/k8s.io/api/testdata` fixtures; commit the output without hand edits
- [X] T013 [P] Add storage entries for both kinds in `test/integration/etcd/data.go`
- [X] T014 [P] RBAC per `contracts/api-v1alpha1.md` (FR-027): admin write+read, edit/view read-only, `/status` read only, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, then regenerate `testdata/` fixtures in that directory
- [X] T015 [P] Roundtrip/fuzz and strategy unit tests for the new kinds (`pkg/api/testing`, `pkg/registry/admissionregistration/.../strategy_test.go`)

### Operator config and hook-source seam

- [X] T016 Add the `namespacedWebhooks` block (`teamLabelKey`, `excludedNamespaces`, `maxConfigsPerNamespace`, `allowedDestinations`) with defaults to `$WH/config/apis/webhookadmission/` (internal + `v1`), then `make update` for generated files (FR-021)
- [X] T017 Implement the informer-backed `Source` and atomically swapped `coverageIndex` (`byNamespace`, `byTeam`, ordered accessors; rebuilt on config or Namespace events) in `$WH/namespaced/source.go`, and the accessor type in `$WH/namespaced/accessor.go` carrying config ns/name/UID/generation, scope, pausedUntil, secret ref
- [X] T018 Implement `$WH/namespaced/coverage.go`: own-namespace and team selection, exclusion list (FR-009), ordering by config name, namespace, webhook name, skip when gate off, not-synced state surfaced so callers follow `failurePolicy`. Hot path with no configs in the namespace is a single atomic load
- [X] T019 Wire the source into `$WH/generic/webhook.go` `Dispatch` (append namespaced hooks after cluster hooks in one list) and construct it from `$WH/validating/plugin.go` and `$WH/mutating/plugin.go`
- [X] T020 [P] Exempt both new kinds and the cluster-level configuration kinds from namespaced webhooks in `$WH/predicates/rules/rules.go` (FR-011)
- [X] T021 [P] Unit tests for the coverage index and ordering in `$WH/namespaced/coverage_test.go` and `source_test.go` (own namespace, Team scope, exclusions, ordering tie-breaks, atomic swap, unsynced state)

**Checkpoint**: API served behind the gate, RBAC in place, namespaced hooks flow through `Dispatch`.

---

## Phase 3: User Story 1 - Team registers a validating webhook (Priority: P1) 🎯 MVP

**Goal**: A namespace admin registers a validating webhook that is enforced for every requester in that namespace only.

**Independent Test**: With `admin` in one namespace only, create an nvwc rejecting Pods; user, ServiceAccount, controller and `system:masters` are rejected there and admitted in an uncovered namespace.

- [X] T022 [US1] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go`: US1 acceptance 1-4, SC-003 (all requester kinds incl. `system:masters`), rules/objectSelector/matchConditions non-match, config self-exemption (FR-011)
- [X] T023 [US1] Validating-phase integration in `$WH/validating/plugin.go` and `dispatcher.go`: enforce the per-namespace config limit from T016 with the message `namespace <ns> already has <n> namespaced webhook configurations (limit <n>)` (admission check on create, not in strategy)
- [X] T024 [US1] Ensure a namespaced hook sees only requests for namespaces it covers and no namespace selector is evaluated (FR-010) in `$WH/generic/webhook.go` / `$WH/namespaced/accessor.go`
- [X] T025 [P] [US1] Unit tests for the config-count limit and covered-namespace-only dispatch in `$WH/validating/plugin_test.go`
- [X] T026 [P] [US1] Benchmark `NamespacedDispatchNoConfigs` in `$WH/generic/webhook_test.go` for SC-008 (quickstart performance check)

**Checkpoint**: MVP. Single-namespace validating webhooks work end to end.

---

## Phase 4: User Story 2 - Team scope covers all team namespaces (Priority: P1)

**Goal**: `scope: Team` covers every namespace labelled for the team, including new ones, subject to the FR-008 claim check.

**Independent Test**: Create a Team config, create a new labelled namespace, matching request on first call hits the webhook; relabel away and it does not.

- [X] T027 [US2] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_team_test.go`: US2 acceptance 1-5, SC-002, SC-009 (40 namespaces, one config), unlabelled config namespace covers nothing, label change takes effect on next request, deleted config namespace
- [X] T028 [US2] Implement the FR-008 team-claim check (config namespace must carry `<teamLabelKey>=<own name>`) and Namespace-label lookup in `$WH/namespaced/coverage.go`; for Namespace CREATE/UPDATE use the incoming object's label for coverage, otherwise the stored label
- [X] T029 [P] [US2] Unit tests for claim, relabel, new-namespace and default exclusions in `$WH/namespaced/coverage_test.go`

**Checkpoint**: US1 and US2 independently working.

---

## Phase 5: User Story 3 - Mutating webhooks after platform output (Priority: P2)

**Goal**: Namespaced mutating webhooks run after cluster-level mutation, with re-invocation across both sets; validation sees one final object.

**Independent Test**: Cluster and team mutating webhooks set the same field, team value wins; an `IfNeeded` webhook is re-invoked after a later mutation.

- [X] T030 [US3] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_mutating_test.go`: US3 acceptance 1-3, SC-004 (decisions of cluster webhooks, VAP and PSA identical with and without feature)
- [X] T031 [US3] Confirm cluster-then-namespaced order and re-invocation over the combined list in `$WH/mutating/dispatcher.go` and `$WH/generic/webhook.go`; mutating plugin wiring for `NamespacedMutatingWebhookConfiguration` source in `$WH/mutating/plugin.go`
- [X] T032 [P] [US3] Unit tests in `$WH/mutating/dispatcher_test.go` for ordering and `reinvocationPolicy: IfNeeded` across both sets

---

## Phase 6: User Story 4 - Hosted policy engine with credential (Priority: P2)

**Goal**: Bearer credential from a Secret, with owner-written sharing grant, same-host HTTPS redirects only, and a dial-time address guard.

**Independent Test**: Service receives `Authorization: Bearer <value>`; no API object shows it; an unshared Secret reference is refused naming who grants it; cross-host/http redirects are not followed.

- [X] T033 [US4] Credential resolution in `$WH/namespaced/credentials.go`: Secret read, 60 s TTL cache, grant parsing and matching per `data-model.md` "Sharing grant" (annotation `namespaced-webhook.admission.k8s.io/share`; `namespaces` or `teams`, AND `destinations`; empty grants nothing, malformed JSON grants nothing and is reported), same-namespace references need no grant, and the redactor (FR-013, FR-014)
- [X] T034 [US4] Write-time grant check for `data-model.md` `NamespacedWebhookClientConfig.bearerTokenSecretRef` in the strategy/validation path (use an admission plugin or strategy hook, whichever reads Secrets without importing `k8s.io/kubernetes` from staging); refusal text per `contracts/api-v1alpha1.md`
- [X] T035 [US4] Transport in `$WH/namespaced/transport.go`: bearer header injection only when a ref is set, CheckRedirect (≤3, `https` and same host only), dial-time guard refusing loopback, link-local and metadata addresses plus `allowedDestinations` (FR-015, FR-017)
- [X] T036 [US4] Add opt-in `CheckRedirect` / dialer `Control` hooks to `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go` without changing default behaviour for cluster-level clients (FR-012)
- [X] T037 [US4] Use the namespaced transport and credentials for namespaced accessors only in `$WH/namespaced/accessor.go` and the client manager used by `$WH/generic/webhook.go`; missing Secret/key and call-time grant refusal produce the `contracts/runtime-behavior.md` texts and follow `failurePolicy`
- [X] T038 [P] [US4] Unit tests: grant matching (namespace, team, host, `*.suffix`, `svc:`), redirect policy, dial guard, rotation within TTL, redaction sweep (value echoed in body) in `$WH/namespaced/credentials_test.go` and `transport_test.go`
- [X] T039 [US4] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_credentials_test.go`: US4 acceptance 1-5, SC-007 (value absent from objects, events, metrics, audit, errors, logs)

---

## Phase 7: User Story 5 - Understand a rejection or failure (Priority: P2)

**Goal**: Actionable errors, status, events, metrics and audit annotations.

**Independent Test**: Trigger rejection, 404, 401, malformed response, dial/TLS error; check message and config status.

- [X] T040 [US5] Error formatting in `$WH/errors/` and `$WH/namespaced/` for the table in `contracts/runtime-behavior.md` "Error text": `<ns>/<config>/<webhook>` prefix, `HTTP <code>: <first 1 KiB>` body excerpt, redaction of all text (FR-022)
- [X] T041 [US5] Use the new error forms in `$WH/validating/dispatcher.go` and `$WH/mutating/dispatcher.go` for namespaced accessors only; cluster-level text unchanged
- [X] T042 [US5] Async status writer in `$WH/namespaced/status.go`: coalesce to one write per config per 30 s through `/status`, fill `NamespacedWebhookConfigurationStatus` `coveredNamespaces`, `lastCallTime`, `lastError`, `conditions` (`TeamClaimEstablished`, `Paused`) per `data-model.md`; never block admission on API writes. Events `WebhookCallFailed` and `WebhookTimeout` (after 3 consecutive failures, rate-limited)
- [X] T043 [P] [US5] Metrics in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`: the three ALPHA metrics from `contracts/runtime-behavior.md`, labels exactly as listed (FR-025)
- [X] T044 [US5] Audit annotation `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` with value `allowed=<bool>;mutated=<bool>`, name part over 63 chars truncated plus 8-char hash, no patches, audit user unchanged (FR-026), in the dispatchers
- [X] T045 [P] [US5] Unit tests for error text per case, 1 KiB truncation, audit key truncation, status coalescing and event rate limit in `$WH/errors/`, `$WH/namespaced/status_test.go`, dispatcher tests
- [X] T046 [US5] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_errors_test.go`: US5 acceptance 1-4 and status contents

---

## Phase 8: User Story 6 - Pause during an outage (Priority: P2)

**Goal**: Pause a config's namespaced webhooks for up to 30 minutes by annotation or `kubectl admission pause`, without touching platform admission.

**Independent Test**: Time-out webhook blocks deploys; pausing lets them through at once and they resume on expiry; `--for=31m` is refused.

- [X] T047 [US6] Pause parsing in `$WH/namespaced/accessor.go` and skip in `coverage.go` (expired pause needs no write; removed annotation ends pause); set the `paused` metric and `Paused` condition input
- [X] T048 [US6] Validate `data-model.md` `NamespacedValidatingWebhookConfiguration.metadata.annotations["admission.k8s.io/paused-until"]` in `pkg/apis/admissionregistration/validation/validation.go`: revalidate only when the value changes, error text per `contracts/api-v1alpha1.md`
- [X] T049 [US6] Ensure edits to the configs are never blocked by namespaced webhooks while paused or not (covered by T020); add a test case for the pause edit path
- [X] T050 [P] [US6] `kubectl admission pause` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` (+ `cmd.go` registration, `--for`, `--resume`, `--kind`, kind inference nvwc then nmwc, >30m refused) and register under the root command in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`
- [X] T051 [P] [US6] kubectl unit tests in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`
- [X] T052 [US6] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_pause_test.go`: US6 acceptance 1-5, SC-004 with an active pause

---

## Phase 9: User Story 7 - Labels on team Namespace objects (Priority: P3)

**Goal**: Team webhooks see covered Namespace CREATE/UPDATE and can add team-owned labels, but not Pod Security labels or the team label.

**Independent Test**: Webhook adds `cost-center`; a patch to `pod-security.kubernetes.io/enforce` or the team label is rejected naming label and webhook; PSA-label-only updates bypass namespaced webhooks.

- [X] T053 [US7] In `$WH/namespaced/coverage.go` and `$WH/generic/webhook.go`: treat Namespace CREATE/UPDATE as a request in the covered namespace; skip namespaced webhooks when only `pod-security.kubernetes.io/*` labels change (FR-016)
- [X] T054 [US7] Protected-label check after each namespaced mutating response in `$WH/mutating/dispatcher.go`, error `admission webhook "<ns>/<config>/<webhook>" may not change label "<key>" on a Namespace`, using the configured team label key (FR-020)
- [X] T055 [P] [US7] Unit tests for the label guard and PSA-only bypass in `$WH/mutating/dispatcher_test.go`
- [X] T056 [US7] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_namespace_test.go`: US7 acceptance 1-3

---

## Phase 10: kubectl create and describe (FR-024)

**Purpose**: Remaining CLI surface; not tied to a single story, supports US1 and SC-001.

- [X] T057 [P] `kubectl create nvwc|nmwc` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook.go` with flags from `contracts/runtime-behavior.md`; register in `create.go`
- [X] T058 [P] Describer for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` showing webhooks, scope, coverage count, paused-until, last call and error
- [X] T059 [P] Unit tests for T057 and T058 in `.../create/create_namespacedwebhook_test.go` and `.../describe/describe_test.go`

---

## Phase 11: Polish & Cross-Cutting

- [X] T060 [P] Alpha e2e `[Feature:NamespacedAdmissionWebhooks]` in `test/e2e/apimachinery/namespaced_webhook.go` for SC-001/SC-002
- [X] T061 Integration test for the gate: off means no calls and objects retained, on again restores (edge case) in `test/integration/apiserver/admissionwebhook/namespaced_gate_test.go`
- [X] T062 Integration test for unsynced namespace state following `failurePolicy` and missing Secret/key following `failurePolicy` in the same directory
- [X] T063 Run `make update`, then `make verify` (codegen, boilerplate, API docs, vendor, feature gate list); fix findings in hand-written sources only
- [X] T064 Run the quickstart.md automated checks and manual scenarios 1-10; record any deviation in a note on the PR

---

## Dependencies & Execution Order

- **Phase 1 → Phase 2 → stories**. T003 → T004 → T006 → T012 (codegen) → anything using generated clients/listers (T017 onward).
- T016 (config) precedes T017/T018. T017 → T018 → T019.
- **US1 (P1)** after Phase 2. **US2** after Phase 2, builds on `coverage.go` from T018; run after US1 to avoid file conflicts.
- **US3** after Phase 2; independent of US1/US2 except shared test harness.
- **US4** after Phase 2; T036 → T035 → T037; T033 → T034, T037.
- **US5** after Phase 2; touches the same dispatchers as US3/US7, so sequence T041/T044 after T031.
- **US6** after Phase 2; T048 and T047 independent; kubectl tasks need only the generated clients (T012).
- **US7** after US2 (shares coverage.go) and US3 (dispatcher).
- Phase 10 needs T012 only. Phase 11 needs all desired stories.

### Parallel Opportunities

- Phase 2: T005, T007, T008, T009, T010, T013, T014, T015 after T004/T006; T020, T021 alongside T017-T019 work.
- US4 unit tests (T038) alongside US5 metrics (T043).
- kubectl work (T050, T051, T057-T059) in parallel with any apiserver story once T012 is done.

```text
# After T012: launch together
T009 registry (validating)     T010 registry (mutating)
T013 etcd data entries         T014 RBAC rules
T050 kubectl admission pause   T057 kubectl create nvwc|nmwc
```

## Implementation Strategy

### MVP First (US1)

1. Phases 1-2 (gate, API, registry, RBAC, hook-source seam).
2. Phase 3 (US1). Stop and validate with quickstart scenario 1 and SC-003.
3. Note: without US4/US5 only same-namespace, in-cluster webhooks are usable and errors are the stock text.

### Incremental Delivery

1. Add US2 (team scope), then US3 (mutating), validating after each.
2. Add US4 (credentials) and US5 (errors, status, metrics, audit), then US6 (pause).
3. US7 (Namespace guards) and kubectl create/describe, then polish and `make verify`.

## Notes

- The reserved-name check for team names is deferred (research R10); no task covers it.
- Never hand-edit generated files; regenerate with `make update`.
- Squash fixups into the commit they fix; no `Co-authored-by` or `@mentions` in commit messages (AGENTS.md).
