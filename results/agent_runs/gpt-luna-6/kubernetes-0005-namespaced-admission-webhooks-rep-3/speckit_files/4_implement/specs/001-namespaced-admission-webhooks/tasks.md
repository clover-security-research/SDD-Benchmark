---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md)

**Tests**: Unit and integration test tasks are included because the plan specifies API validation, registry, scope resolution, dispatcher, admission-chain, and latency verification.

**Organization**: Tasks are grouped by user story to support incremental implementation and verification.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes a different file and has no incomplete dependency.
- **[Story]**: User story served by the task; setup and foundational tasks have no story label.
- Every task names the implementation or test file it changes.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the operator-controlled feature switch and configuration consumed by all stories.

- [x] T001 Register the disabled-by-default `NamespacedAdmissionWebhook` alpha feature gate in `pkg/features/kube_features.go` and wire gate checks through `pkg/kubeapiserver/admission/config.go`.
- [x] T002 Add webhook admission plugin configuration for the team-label key and excluded namespace list, with defaults `team`, `kube-system`, `kube-public`, and `kube-node-lease`, in `pkg/kubeapiserver/admission/config.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define and serve the two API resources and provide shared configuration loading before story-specific behavior is implemented.

- [x] T003 Add the namespaced validating and mutating configuration objects, list types, specs, and status types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`; follow `data-model.md` for `NamespacedValidatingWebhookConfiguration.metadata.namespace`, `.metadata.name`, `.spec.scope`, `.spec.webhooks`, `.spec.webhooks[].credentialSecretRef`, `.spec.pausedUntil`, `.status.coveredNamespaceCount`, `.status.lastCallTime`, `.status.latestError`, and `NamespacedMutatingWebhookConfiguration.metadata.namespace`, `.metadata.name`, `.spec.scope`, `.spec.webhooks`, `.spec.webhooks[].credentialSecretRef`, `.spec.pausedUntil`, `.status.coveredNamespaceCount`, `.status.lastCallTime`, `.status.latestError`.
- [x] T004 Add internal resource types, defaulting, conversion, and version registration for both namespaced kinds in `pkg/apis/admissionregistration/types.go`, `pkg/apis/admissionregistration/v1alpha1/defaults.go`, `pkg/apis/admissionregistration/v1alpha1/conversion.go`, and `pkg/apis/admissionregistration/install/install.go`; follow `data-model.md`'s `Webhook definition.timeout`, `Webhook definition.failure policy`, `Webhook definition.destination`, and mutating reinvocation rules.
- [x] T005 Register namespaced REST resources, status subresources, and discovery short names `nvwc` and `nmwc` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`.
- [x] T006 Add shared informer-backed loading and lifecycle handling for namespaced validating and mutating configurations in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_manager.go`.
- [x] T007 Run `make update` to regenerate API deep-copy, conversion, validation, OpenAPI, protobuf, and related generated artifacts for `staging/src/k8s.io/api/admissionregistration/v1alpha1/` and `pkg/apis/admissionregistration/v1alpha1/`; do not edit generated files by hand.

**Checkpoint**: Both API kinds are installed and available to the admission configuration layer; all stories can build on the shared API and feature configuration.

---

## Phase 3: User Story 1 - Team-Owned Guardrails (Priority: P1) 🎯 MVP

**Goal**: Let namespace administrators manage validating and mutating webhook configurations and enforce them for matching human and automated requests, with hard configuration limits.

**Independent Test**: A namespace-scoped administrator creates a configuration, a human and service-account request each receive an allow or reject decision from a matching webhook, and over-limit writes fail with actionable errors.

### Tests for User Story 1

- [x] T008 [P] [US1] Add API validation coverage for scope, webhook selection, namespace-selector rejection, webhook-count limits, timeout and failure-policy values in `pkg/apis/admissionregistration/validation/validation_test.go`; use `data-model.md`'s `NamespacedValidatingWebhookConfiguration.spec.scope`, `.spec.webhooks`, `Webhook definition.timeout`, and `Webhook definition.failure policy` constraints.
- [x] T009 [P] [US1] Add registry strategy and authorization coverage for namespaced create, update, get, list, delete, and status access in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy_test.go`.
- [x] T010 [P] [US1] Add an integration scenario for namespace-admin configuration management and matching requests from a user and service account in `test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_test.go`.
- [x] T011 [P] [US1] Add concurrent cross-kind configuration-cap coverage, including deletion releasing capacity, in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/limit_test.go`.

### Implementation for User Story 1

- [x] T012 [US1] Validate namespace/team scope, forbidden namespace selectors, webhook definitions, timeout and failure-policy values, and the per-object webhook count in `pkg/apis/admissionregistration/validation/validation.go`; resolve field constraints from `data-model.md`'s `NamespacedValidatingWebhookConfiguration.spec.scope`, `.spec.webhooks`, `Webhook definition.timeout`, and `Webhook definition.failure policy`.
- [x] T013 [US1] Implement namespaced validating and mutating registry strategies and etcd stores, including normal namespace RBAC and status write separation, in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`, `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go`, `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`, and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`; honor `data-model.md`'s metadata ownership and status fields.
- [x] T014 [US1] Enforce the shared 10-configuration-per-namespace cap across both resource kinds with cross-replica-safe reservation and deletion release in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/limit.go`; satisfy `data-model.md`'s `Limits and transitions` configuration-count rule.
- [x] T015 [US1] Implement feature-gated matching dispatch for namespace-scoped configurations using the existing AdmissionReview, resource rules, selectors, match conditions, timeout, failure-policy, and reinvocation paths in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/configuration_source.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`; preserve the standard request context in `data-model.md`'s `Admission request, decision and audit`.

**Checkpoint**: Namespace administrators can create configurations and matching requests are evaluated without giving the team control over cluster-scoped resources.

---

## Phase 4: User Story 2 - One Configuration Across a Team (Priority: P1)

**Goal**: Resolve namespace and team coverage from current namespace labels, including first requests to newly created namespaces, while honoring operator exclusions.

**Independent Test**: One team-scoped configuration matches existing and newly created namespaces with the same non-empty team label, does not match a different or unlabeled team, and never matches an excluded namespace; namespace scope remains limited to the owner namespace.

### Tests for User Story 2

- [x] T016 [P] [US2] Add indexed scope-resolution unit tests for namespace scope, team scope, missing or changed labels, excluded namespaces, and deterministic configuration ordering in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_manager_test.go`; use `data-model.md`'s `Namespace coverage` rules.
- [x] T017 [P] [US2] Add integration coverage for team scope across existing namespaces, a new namespace's first request, Namespace create/update matching, and excluded namespaces in `test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_scope_test.go`.

### Implementation for User Story 2

- [x] T018 [US2] Add informer indexes for configuration owner namespace and team-label value and resolve candidates in deterministic name/namespace order in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_manager.go`; follow `data-model.md`'s `Namespace coverage` exact non-empty team-label rule.
- [x] T019 [US2] Resolve ordinary requests from the request namespace and Namespace create/update requests from the request object's name and labels, with an authoritative cache-miss path and label-change refresh, in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope_resolver.go`; follow `data-model.md`'s `Namespace coverage` request-target rules.
- [x] T020 [US2] Apply the configured excluded namespace set to namespace- and team-scoped candidates in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope_resolver.go`; use `data-model.md`'s `Namespace coverage` excluded-namespace rule and the operator defaults from `pkg/kubeapiserver/admission/config.go`.
- [x] T021 [US2] Reconcile `NamespacedValidatingWebhookConfiguration.status.coveredNamespaceCount` and `NamespacedMutatingWebhookConfiguration.status.coveredNamespaceCount` from eligible namespace metadata without storing namespace names in status in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/status_controller.go`; follow both fields in `data-model.md`.

**Checkpoint**: Team coverage follows current labels and includes a newly created namespace on its first eligible request.

---

## Phase 5: User Story 3 - Platform and Team Policies Work Together (Priority: P1)

**Goal**: Run team mutation after platform mutation and team validation after platform validation and pod security, preserving every platform decision.

**Independent Test**: A team mutator observes and extends the platform-mutated object, validators inspect the final object, and a platform rejection remains effective for every requester identity.

### Tests for User Story 3

- [x] T022 [P] [US3] Add admission plugin order assertions for namespaced mutating and validating stages in `pkg/kubeapiserver/options/plugins_test.go`.
- [x] T023 [P] [US3] Add integration cases proving platform-before-team mutation, final-object validation, reinvocation, and unchanged platform rejection behavior in `test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_order_test.go`.

### Implementation for User Story 3

- [x] T024 [US3] Register dedicated namespaced mutating and validating stages after their platform counterparts in `pkg/kubeapiserver/options/plugins.go` and initialize them with the shared configuration manager in `pkg/kubeapiserver/admission/initializer.go`.
- [x] T025 [US3] Preserve the existing mutating reinvocation and final-object validation semantics when dispatching namespaced webhooks in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`; follow `data-model.md`'s `Admission request, decision and audit` platform-authority rule.

**Checkpoint**: Platform and team policies both run in the specified order, and team configuration cannot bypass platform enforcement.

---

## Phase 6: User Story 4 - Use Hosted Policy Services Safely (Priority: P2)

**Goal**: Support service and HTTPS destinations with trusted TLS, bounded redirects, and privileged bearer-secret resolution that does not expose credentials.

**Independent Test**: Service and HTTPS endpoints receive standard AdmissionReview context; a referenced secret is sent as bearer auth without appearing in team-visible output; valid TLS, redirect limits, and configured failure behavior are honored.

### Tests for User Story 4

- [x] T026 [P] [US4] Add credential resolver tests for default and cross-namespace references, missing keys, mismatched or empty team labels, and redaction in `pkg/kubeapiserver/admission/namespacedwebhook/credential_resolver_test.go`; use `data-model.md`'s `Webhook definition.credential reference` constraints.
- [x] T027 [US4] Add dispatcher tests for service and HTTPS destinations, system roots and custom CA bundles, three-redirect limit, cross-origin credential stripping, and AdmissionReview request context in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher_test.go`.
- [x] T028 [P] [US4] Add an integration scenario proving the webhook receives the credential while configuration, status, events, audit annotations, and errors contain no secret value in `test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_credentials_test.go`.

### Implementation for User Story 4

- [x] T029 [US4] Implement privileged Secret/key resolution with configuration-namespace defaulting and same-team authorization for cross-namespace references in `pkg/kubeapiserver/admission/namespacedwebhook/credential_resolver.go`; follow `data-model.md`'s `NamespacedValidatingWebhookConfiguration.spec.webhooks[].credentialSecretRef` and `NamespacedMutatingWebhookConfiguration.spec.webhooks[].credentialSecretRef` security boundaries.
- [x] T030 [US4] Inject the resolved value only as a bearer header during dispatch, remove it across HTTPS origin redirects, and enforce at most three external redirects in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`; follow `data-model.md`'s `Webhook definition.destination` and credential rules.
- [x] T031 [US4] Validate HTTPS-only URLs and configure system roots or the supplied CA bundle for webhook clients in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go`; follow `data-model.md`'s `Webhook definition.destination` constraints.

**Checkpoint**: Hosted policy services receive the standard review and any authorized credential while secret values remain server-side.

---

## Phase 7: User Story 5 - Diagnose and Recover from Webhook Failures (Priority: P2)

**Goal**: Return actionable sanitized rejection and failure details, expose operational status and events, record safe audit outcomes, and support a pause of at most 30 minutes.

**Independent Test**: Rejections and call failures identify the configuration and webhook, failures follow `Fail` or `Ignore`, status and warning events show failures and recovery, audit records contain outcomes without patches, and a valid pause expires automatically while invalid pauses are rejected.

### Tests for User Story 5

- [x] T032 [US5] Add pause validation and expiry tests, including past timestamps and timestamps more than 30 minutes ahead, in `pkg/apis/admissionregistration/validation/validation_test.go`; follow `data-model.md`'s `NamespacedValidatingWebhookConfiguration.spec.pausedUntil` and `Limits and transitions`.
- [x] T033 [US5] Add sanitized error, status transition, warning-event rate-limit, recovery, and audit annotation tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher_test.go`; follow `data-model.md`'s `status.latestError` and `Admission request, decision and audit`.
- [x] T034 [P] [US5] Add integration coverage for pause/resume, failure policy, rejection identity, bounded response details, status, events, and patch-free audit records in `test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_failure_test.go`.

### Implementation for User Story 5

- [x] T035 [US5] Validate `spec.pausedUntil` as a future timestamp no more than 30 minutes ahead and reject invalid values with an actionable error in `pkg/apis/admissionregistration/validation/validation.go`; follow `data-model.md`'s `NamespacedValidatingWebhookConfiguration.spec.pausedUntil` and `Limits and transitions`.
- [x] T036 [US5] Skip calls that begin while a configuration is paused and resume dispatch automatically at expiry in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`; follow `data-model.md`'s `Limits and transitions` pause behavior.
- [x] T037 [US5] Format rejection and failed-call errors with namespace, configuration, webhook, HTTP status, at most 1 KiB of response body, or sanitized connection/TLS detail in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/errors.go`; follow `data-model.md`'s `status.latestError` redaction limit.
- [x] T038 [US5] Update `NamespacedValidatingWebhookConfiguration.status.lastCallTime` and `.status.latestError` and `NamespacedMutatingWebhookConfiguration.status.lastCallTime` and `.status.latestError` asynchronously, emit transition and rate-limited warning Events, and clear failure status after recovery in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/status_controller.go`; follow these fields in `data-model.md`.
- [x] T039 [US5] Add per-webhook allow/reject and mutated/not-mutated audit annotations while retaining requester identity and excluding patch contents in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go`; follow `data-model.md`'s `Admission request, decision and audit`.

**Checkpoint**: Teams can identify failures, pause only namespaced webhook admission for a bounded interval, and inspect sanitized status and audit outcomes.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify generated artifacts, documentation scenarios, latency, and feature-gate behavior across stories.

- [x] T040 [P] Add admission-path benchmark coverage for disabled, empty, and unrelated-configuration no-match cases in `test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_benchmark_test.go`; measure the less-than-1-ms p99 target in `plan.md`.
- [x] T041 Verify the feature-gate disable/re-enable behavior, generated discovery data, and the complete scenario sequence in `specs/001-namespaced-admission-webhooks/quickstart.md`.
- [x] T042 Run `make update` and the package and integration validation commands from `specs/001-namespaced-admission-webhooks/quickstart.md`; inspect generated changes under `staging/src/k8s.io/api/admissionregistration/v1alpha1/` and `pkg/apis/admissionregistration/v1alpha1/` without hand-editing generated files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 establish the gate and operator settings; no user-story dependencies.
- **Foundational (Phase 2)**: T003–T007 depend on setup and block all stories because they provide the API types, conversion, REST registration, common manager, and generated artifacts.
- **User Stories (Phases 3–7)**: Each depends on the foundation. US2 depends on US1's base dispatcher and resources; US3 depends on the namespaced stages from US1; US4 depends on the dispatcher; US5 depends on dispatch and status storage. US1 is the MVP.
- **Polish (Phase 8)**: Depends on all desired stories; the benchmark and quickstart validation require a working implementation.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; creates and dispatches namespace-owned configurations.
- **US2 (P1)**: Builds on US1's configuration manager and dispatch path to add team-wide coverage.
- **US3 (P1)**: Builds on US1's stages and dispatch path to enforce platform/team ordering.
- **US4 (P2)**: Builds on US1's dispatcher to add endpoint and credential handling.
- **US5 (P2)**: Builds on US1's dispatch and storage; its status controller also consumes US2 coverage counts.
- US2 and US3 can proceed independently after US1. US4 can proceed after US1 and alongside US2/US3. US5 can begin after US1, with its coverage-count integration following US2.

### Parallel Opportunities

- T008–T011 are separate US1 test files and can be authored in parallel.
- T016–T017 are separate US2 test files; T018–T020 should be sequenced with shared manager and resolver implementation.
- T022–T023 are separate US3 test files.
- T026–T028 are separate US4 test files; T029 and T031 can proceed in parallel, followed by dispatcher integration T030.
- T032–T034 are separate US5 test files; error formatting and audit implementation can proceed in parallel after dispatcher foundations.
- After US1, US2, US3, and US4 work can be assigned independently; US5 status coverage needs US2's covered-namespace calculation.

## Parallel Example: User Story 1

```bash
# Add independent tests before implementation:
Task: "API validation coverage in pkg/apis/admissionregistration/validation/validation_test.go"
Task: "Namespaced registry strategy and authorization coverage in pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy_test.go"
Task: "Human and service-account admission scenario in test/integration/apiserver/admissionwebhook/namespaced_admission_webhook_test.go"
Task: "Concurrent cross-kind cap coverage in pkg/registry/admissionregistration/namespacedwebhookconfiguration/limit_test.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 API validation, namespaced storage, cross-kind limits, and request dispatch.
3. Verify the US1 independent test: namespace administrators manage the configuration and matching user and service-account requests receive webhook decisions.
4. Deliver US1 as the first usable increment; keep the feature gate disabled by default until an operator enables it.

### Incremental Delivery

1. Add US2 team coverage and current-label resolution.
2. Add US3 platform/team ordering.
3. Add US4 hosted endpoints and protected credentials.
4. Add US5 failure diagnostics, pause, status, events, and audit.
5. Complete latency measurement, quickstart validation, and generated-file updates.

### Parallel Team Strategy

1. Complete Setup and Foundational phases together.
2. After US1, assign US2, US3, and US4 independently.
3. Start US5 dispatch behavior after US1; integrate its covered-namespace status count after US2.

## Notes

- `[P]` marks tasks that can proceed concurrently without editing the same file or depending on unfinished work.
- `[US#]` labels map implementation and verification work to the corresponding story in `spec.md`.
- Data-model citations identify the canonical field constraints; task descriptions do not duplicate unchanged limits or validation prose.
- Public `k8s.io/*` API source belongs under `staging/src/k8s.io/`; run generators through `make update` and do not hand-edit generated files.
