---
description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/namespaced-admission-webhooks.md

**Tests**: Test tasks are included because the feature specification defines independent test criteria and acceptance scenarios for every user story.

**Organization**: Tasks are grouped by user story. Shared API and storage prerequisites are in Setup and Foundational phases.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches different files and has no incomplete-task dependency.
- **[Story]**: User story represented by the task; shared Setup and Foundational tasks have no story label.
- Every task description names its implementation or test file path.

## Phase 1: Setup (Shared API Infrastructure)

**Purpose**: Define and register the shared API resources used by all stories.

- [ ] T001 Define external validating and mutating configuration, webhook, destination, credential reference, and status types in `staging/src/k8s.io/api/admissionregistration/v1/types.go`; follow `data-model.md` definitions for `NamespacedValidatingWebhookConfiguration.spec.scope`, `.spec.webhooks`, `.spec.pauseUntil`, `.status.latestCallTime`, `.status.latestError`, `.status.coveredNamespaceCount`, and corresponding `NamespacedMutatingWebhookConfiguration` fields including `.spec.webhooks[].reinvocationPolicy`.
- [ ] T002 Register both resource and list kinds in `staging/src/k8s.io/api/admissionregistration/v1/register.go`.
- [ ] T003 Add internal hub representations and scheme registration in `pkg/apis/admissionregistration/types.go` and `pkg/apis/admissionregistration/register.go`.
- [ ] T004 [P] Add `NamespacedAdmissionWebhooks` alpha, disabled-by-default feature gate in `pkg/features/kube_features.go`.
- [ ] T005 Add handwritten conversion and defaulting inputs for both resource kinds in `pkg/apis/admissionregistration/v1/conversion.go` and `pkg/apis/admissionregistration/v1/defaults.go`.
- [ ] T006 Generate API serialization, deepcopy, conversion, defaulting, OpenAPI, lifecycle, and client artifacts by running `make update`; review generated outputs under `staging/src/k8s.io/api/admissionregistration/v1/`, `pkg/apis/admissionregistration/`, and the generated client directories without hand-editing generated files.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add operator configuration, validation, storage, and API discovery required before user-story behavior can be exercised.

- [ ] T007 [P] Add validated kube-apiserver options for team label key, excluded namespaces, and combined per-namespace configuration limit in `pkg/kubeapiserver/options/admission.go`; default the label to `team`, exclusions to `kube-system`, `kube-public`, and `kube-node-lease`, and limit to 10.
- [ ] T008 Implement common field and cross-resource validation for scope, supported resource scope, destination exclusivity, webhook count, timeout, failure policy, and pause bounds in `pkg/apis/admissionregistration/validation/validation.go`; cite `data-model.md` definitions for both kinds' `.spec.scope`, `.spec.webhooks`, `.spec.webhooks[].timeoutSeconds`, `.spec.webhooks[].failurePolicy`, and `.spec.pauseUntil`.
- [ ] T009 Implement namespaced create/update/delete strategies and atomic combined validating-plus-mutating namespace limit enforcement in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`; use `data-model.md` definitions for each kind's `.spec.webhooks` and namespace identity.
- [ ] T010 Implement main-resource REST storage and namespaced generic registry stores in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`.
- [ ] T011 Implement read-only `/status` REST storage and status strategies in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`; prevent status writes from changing spec or metadata and user writes from overwriting status, following `data-model.md` status fields for both kinds.
- [ ] T012 Register both resources, their status subresources, and short names `nvwc` and `nmwc` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`.
- [ ] T013 [P] Add API validation and storage strategy tests in `pkg/apis/admissionregistration/validation/validation_test.go` and `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy_test.go`.

**Checkpoint**: The API types are generated, discoverable, namespaced, and enforce shared validation and storage invariants.

---

## Phase 3: User Story 1 - Configure team admission rules (Priority: P1) 🎯 MVP

**Goal**: Let namespace administrators configure namespace-scoped or dynamically team-scoped validation and mutation, including Namespace create/update matching.

**Independent Test**: Create a team-scoped configuration and submit matching requests in its namespace, an existing peer namespace, and a newly created peer namespace; verify unrelated and excluded namespaces do not call it, including Namespace requests using submitted labels.

### Tests for User Story 1

- [ ] T014 [P] [US1] Add matcher unit tests for namespace scope, team label equality, empty/missing team labels, exclusions, label changes, and submitted Namespace labels in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_matcher_test.go`.
- [ ] T015 [P] [US1] Add integration coverage tests for team membership, newly created namespaces, automation identities, and Namespace create/update requests in `test/integration/apiserver/admissionwebhook/namespaced_scope_test.go`.

### Implementation for User Story 1

- [ ] T016 [P] [US1] Implement informer-backed configuration indexes by owner namespace and configured team-label value in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_manager.go`.
- [ ] T017 [US1] Implement namespace/team scope matching, current namespace label lookup, exclusion handling, and submitted Namespace object handling in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_matcher.go`; follow `data-model.md` for `NamespacedValidatingWebhookConfiguration.spec.scope`, `NamespacedMutatingWebhookConfiguration.spec.scope`, and `Team namespace membership.labelKey` / `.labelValue`.
- [ ] T018 [US1] Integrate matched validating configurations with the existing validating dispatcher and preserve rule, selector, condition, and request identity matching in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go`.
- [ ] T019 [US1] Integrate matched mutating configurations with the existing mutating dispatcher and ensure no-match requests return before transport or status work in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go`.

**Checkpoint**: Namespace and team coverage works independently for validating and mutating admission, including dynamically created namespaces.

---

## Phase 4: User Story 2 - Use in-cluster and hosted policy services (Priority: P1)

**Goal**: Deliver standard AdmissionReview requests to Services or HTTPS endpoints while safely resolving optional bearer credentials.

**Independent Test**: Exercise an in-cluster Service and a hosted HTTPS endpoint with a referenced credential; verify AdmissionReview contents, CA behavior, redirect limits, grants, and that credentials never appear in configuration, status, or diagnostics.

### Tests for User Story 2

- [ ] T020 [P] [US2] Add transport and credential-grant unit tests for HTTPS trust, Service destinations, redirect limits, exact host/namespace grants, and secret redaction in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_client_test.go`.
- [ ] T021 [P] [US2] Add integration tests for AdmissionReview request contents, in-cluster and hosted destinations, and granted cross-namespace credentials in `test/integration/apiserver/admissionwebhook/namespaced_destination_test.go`.

### Implementation for User Story 2

- [ ] T022 [P] [US2] Implement Service and HTTPS destination resolution, optional CA roots, and a maximum of three redirects in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_client.go`; follow `data-model.md` `Webhook destination.destination`, `.caBundle`, and `.redirects` definitions.
- [ ] T023 [P] [US2] Implement privileged Secret-key resolution, default credential namespace behavior, owner grant parsing, exact destination-host checks, and redirect-host authorization in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_credentials.go`; follow `data-model.md` `Webhook destination.credentialReference.namespace`, `.name`, `.key`, and its cross-namespace grant rules.
- [ ] T024 [US2] Convert admission attributes into AdmissionReview requests with user info, current and old objects, options, and dry-run state, and attach bearer credentials only after authorization checks in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_dispatch.go`.

**Checkpoint**: Both destination types receive the expected AdmissionReview, and unauthorized or invalid credential references fail without exposing secret bytes.

---

## Phase 5: User Story 5 - Preserve platform policy and auditability (Priority: P1)

**Goal**: Keep cluster policy authoritative while integrating namespaced mutation, final validation, and auditable decisions.

**Independent Test**: Combine cluster and namespaced mutation and validation, exercise reinvocation, and verify final-object checks, preserved cluster controls, and requester-attributed allow/reject/mutation audit records without patch bytes.

### Tests for User Story 5

- [ ] T025 [P] [US5] Add integration tests for cluster-before-namespaced mutation, shared reinvocation, final validation ordering, paused-independent cluster controls, and `system:masters` evaluation in `test/integration/apiserver/admissionwebhook/namespaced_order_audit_test.go`.

### Implementation for User Story 5

- [ ] T026 [P] [US5] Wire namespaced mutation after cluster mutating webhooks in the existing reinvocation cycle in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go`.
- [ ] T027 [P] [US5] Wire namespaced validation against the final mutated object while retaining cluster validating webhooks, admission policies, and Pod Security Admission ordering in `pkg/kubeapiserver/options/plugins.go`.
- [ ] T028 [P] [US5] Record original requester, configuration and webhook identity, decision, mutation boolean, and timestamp in audit annotations while omitting namespaced patch bytes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_audit.go`; follow `data-model.md` `Admission decision` fields.

**Checkpoint**: Existing cluster admission remains effective, and namespaced decisions are attributable without exposing mutation patches.

---

## Phase 6: User Story 3 - Understand admission decisions and failures (Priority: P2)

**Goal**: Give requesters actionable rejection and call-failure details and let authorized users inspect sanitized status and failure Events.

**Independent Test**: Cause a rejection and HTTP, malformed-response, TLS, connection, and timeout failures; verify requester output, bounded sanitized details, latest status, rate-limited Events, and configuration/status read access without Secret access.

### Tests for User Story 3

- [ ] T029 [P] [US3] Add unit tests for rejection identity, HTTP/body truncation, malformed responses, error sanitization, and status update coalescing in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_diagnostics_test.go` and `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_status_reporter_test.go`.
- [ ] T030 [P] [US3] Add integration tests for status reads, failure Events, error output, and Secret-value confidentiality in `test/integration/apiserver/admissionwebhook/namespaced_diagnostics_test.go`.

### Implementation for User Story 3

- [ ] T031 [P] [US3] Format rejection and call-failure errors with namespace/configuration/webhook identity, HTTP status, at most 1 KiB of sanitized response body, or actionable connection/TLS details in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_diagnostics.go`.
- [ ] T032 [P] [US3] Implement a rate-limited asynchronous status reporter and failure Event emission in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_status_reporter.go`; update only `data-model.md` status fields `NamespacedValidatingWebhookConfiguration.status.latestCallTime`, `.status.latestError`, `.status.coveredNamespaceCount` and the corresponding mutating configuration fields.
- [ ] T033 [P] [US3] Expose per-call duration, rejection, and pause metrics with the required namespace/configuration/webhook/request/rejection labels in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_metrics.go`.

**Checkpoint**: A team can distinguish policy rejection from dispatch failure and inspect sanitized latest status without Secret access.

---

## Phase 7: User Story 4 - Recover from a team webhook outage (Priority: P2)

**Goal**: Provide a bounded pause for an individual namespaced configuration and resume calls automatically at expiry.

**Independent Test**: Pause one covered configuration for a short duration; verify its calls are skipped while other namespaced configurations and all cluster admission continue, then verify automatic resumption and rejection of invalid or overlong pauses.

### Tests for User Story 4

- [ ] T034 [P] [US4] Add command tests for duration parsing, 30-minute bounds, resource kinds, namespace selection, and pause timestamp updates in `staging/src/k8s.io/kubectl/pkg/cmd/pause/pause_test.go`.
- [ ] T035 [P] [US4] Add integration tests for active pause, expiry, only-the-target-configuration bypass, and continued cluster policy evaluation in `test/integration/apiserver/admissionwebhook/namespaced_pause_test.go`.

### Implementation for User Story 4

- [ ] T036 [P] [US4] Skip only matching configuration calls while `spec.pauseUntil` is active and resume automatically after expiry in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_dispatch.go`; use `data-model.md` `NamespacedValidatingWebhookConfiguration.spec.pauseUntil` and corresponding mutating field.
- [ ] T037 [P] [US4] Implement `kubectl pause nvwc|nmwc NAME --for DURATION -n NAMESPACE` with bounded duration validation and a `spec.pauseUntil` update in `staging/src/k8s.io/kubectl/pkg/cmd/pause/pause.go`.
- [ ] T038 [US4] Register the pause subcommand in the kubectl command tree in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`.

**Checkpoint**: The pause workflow is usable from kubectl, configuration-local, bounded to 30 minutes, and expires without cleanup.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate end-to-end documentation and the no-match performance requirement.

- [ ] T039 [P] Add a benchmark for admission requests with no matching namespaced configurations in `test/integration/apiserver/admissionwebhook/namespaced_webhook_benchmark_test.go` to measure the less-than-1-ms p99 added-latency target.
- [ ] T040 Update `specs/001-namespaced-admission-webhooks/quickstart.md` with the final resource examples, `kubectl pause` syntax, status behavior, and commands supported by the implementation.
- [ ] T041 Validate all workflows documented in `specs/001-namespaced-admission-webhooks/quickstart.md` against the integrated feature and record any required corrections in that file.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: API type and registration work precedes generation; independent feature-gate work can proceed alongside type work.
- **Foundational (Phase 2)**: Depends on API definitions and generated artifacts; REST storage and validation block every user story.
- **User Stories (Phases 3–7)**: Depend on the foundational API, storage, operator options, and validation tasks. US5 uses the dispatchers established by US1 and US2. US3 consumes dispatch outcomes from US1/US2. US4 uses the matcher and dispatch path from US1.
- **Polish (Phase 8)**: Depends on the integrated matcher, dispatch, and CLI behavior.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; delivers namespace/team matching and dispatch. Suggested MVP boundary.
- **US2 (P1)**: Starts after Phase 2; extends dispatch with destinations and credentials. Its transport work can proceed alongside US1 after the API/storage foundation.
- **US5 (P1)**: Depends on US1 and US2 dispatch integration to guarantee ordering and record actual outcomes.
- **US3 (P2)**: Depends on dispatch outcomes from US1/US2; status and diagnostics can then be independently verified.
- **US4 (P2)**: Depends on US1 matcher/dispatch; CLI implementation can proceed in parallel with runtime pause enforcement.

### Parallel Opportunities

- T004 and T007 can proceed alongside API type work because they touch separate option/gate files.
- T013 can proceed independently from the storage/API validation test work after the API source types are defined.
- Within US1, T014, T015, and T016 touch separate test/manager files; T018 and T019 are separate validating and mutating dispatch files after T017.
- Within US2, T020 and T021 are independent tests; destination transport and credential resolution (T022 and T023) touch separate files and can proceed in parallel after API definitions.
- US1 and US2 can be developed in parallel after Phase 2; US5, US3, and US4 have the dependencies described above.
- US4 CLI tests and integration tests can proceed independently; command implementation and runtime pause enforcement use separate files.

## Parallel Example: User Story 1

```text
Task T014: matcher unit tests in staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_matcher_test.go
Task T015: scope integration tests in test/integration/apiserver/admissionwebhook/namespaced_scope_test.go
Task T016: configuration indexes in staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_webhook_manager.go
```

## Parallel Example: User Story 2

```text
Task T020: transport and credential unit tests in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_client_test.go
Task T021: destination integration tests in test/integration/apiserver/admissionwebhook/namespaced_destination_test.go
```

## Parallel Example: User Story 5

```text
# After T025 establishes the ordering and audit cases:
Task T026: mutation order in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go
Task T027: validation order in pkg/kubeapiserver/options/plugins.go
Task T028: audit recording in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_audit.go
```

## Parallel Example: User Story 3

```text
Task T029: diagnostic and status reporter unit tests in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_diagnostics_test.go
Task T030: diagnostic integration tests in test/integration/apiserver/admissionwebhook/namespaced_diagnostics_test.go
```

## Parallel Example: User Story 4

```text
Task T034: pause command tests in staging/src/k8s.io/kubectl/pkg/cmd/pause/pause_test.go
Task T035: pause admission integration tests in test/integration/apiserver/admissionwebhook/namespaced_pause_test.go
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases so both API resources are stored and discoverable.
2. Complete US1 to deliver namespace/team matching, then validate its independent test criteria.
3. Add US2 for usable webhook destinations and credentials before deploying the MVP beyond a matcher-focused environment.

### Incremental Delivery

1. Add US1 namespace/team scope and dispatch.
2. Add US2 in-cluster/HTTPS transport and guarded credentials.
3. Add US5 ordering and audit guarantees before platform rollout.
4. Add US3 diagnostics/status and US4 pause recovery.
5. Complete performance and quickstart checks.

## Notes

- `[P]` marks tasks that can run concurrently without editing the same file or depending on unfinished work.
- Tests are explicit tasks because the specification provides per-story independent test criteria and acceptance scenarios.
- Generated code must be produced through `make update`; do not edit generated outputs by hand.
- Each implementation task cites `data-model.md` wherever it implements constrained fields.
