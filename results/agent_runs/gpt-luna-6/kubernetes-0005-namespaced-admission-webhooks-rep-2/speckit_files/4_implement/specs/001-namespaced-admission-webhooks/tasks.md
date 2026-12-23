---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: The specification defines independent acceptance scenarios but does not request a TDD workflow or dedicated test tasks. Use each story's independent test criteria when implementing and validating its work.

**Organization**: Tasks are grouped by user story. Shared API and server prerequisites are completed before story-specific work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches a separate file and has no incomplete task dependency
- **[Story]**: User story represented by the task; setup and foundational tasks have no story label
- Each task names its implementation file or exact generation command and output paths

## Path Conventions

This is a Kubernetes monorepo. Paths below are relative to the repository root and follow the source locations in [plan.md](plan.md).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature switch and operator configuration consumed by the API and admission implementation.

- [X] T001 Add the `NamespacedAdmissionWebhooks` alpha feature gate, defaulting it off, in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
- [ ] T002 Add operator options for team-label key, excluded namespaces, and per-namespace configuration limit in `pkg/kubeapiserver/options/plugins.go`
- [ ] T003 Wire the options and defaults (`team`, `kube-system`, `kube-public`, `kube-node-lease`, and 10 configurations) in `pkg/kubeapiserver/admission/namespaced_webhooks.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define and serve the shared API resources used by all stories.

- [X] T004 [P] Define the public validating and mutating configuration, webhook, spec, and status types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`; use `data-model.md` definitions for `Namespaced webhook configuration.webhooks`, `.scope`, `.team`, `.clientConfig`, `.credentialRef`, `.rules`, `.objectSelector`, `.matchConditions`, `.failurePolicy`, `.timeoutSeconds`, `.sideEffects`, `.admissionReviewVersions`, `.reinvocationPolicy`, `Namespaced webhook.name`, `Namespaced webhook configuration.coveredNamespaces`, `.lastCallTime`, and `.lastFailure`
- [X] T005 [P] Register both resource kinds and list kinds in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`
- [X] T006 Add matching internal API types in `pkg/apis/admissionregistration/types.go`
- [X] T007 Implement v1alpha1 conversions and defaults in `pkg/apis/admissionregistration/v1alpha1/conversion.go` and `pkg/apis/admissionregistration/v1alpha1/defaults.go`; preserve defaults for `Namespaced webhook configuration.failurePolicy` and `.timeoutSeconds` from `data-model.md`
- [ ] T008 Implement field validation for scope/team pairing, endpoint exclusivity, unsupported namespace selectors, webhook names/count, timeout, failure policy, review versions, side effects, and credential references in `pkg/apis/admissionregistration/validation/validation.go`; cite `data-model.md` definitions for `Namespaced webhook configuration.webhooks`, `.scope`, `.team`, `.clientConfig`, `.credentialRef`, `.rules`, `.objectSelector`, `.matchConditions`, `.failurePolicy`, `.timeoutSeconds`, `.sideEffects`, `.admissionReviewVersions`, `.reinvocationPolicy`, and `Namespaced webhook.name`
- [ ] T009 Add namespace-scoped REST strategies and stores for both resource kinds, including status subresources, in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`, `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go`, `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`, and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`; status validation must implement `Namespaced webhook configuration.coveredNamespaces`, `.lastCallTime`, and `.lastFailure` from `data-model.md`
- [ ] T010 Register both resources and their `/status` subresources behind the feature gate in `pkg/registry/admissionregistration/rest/storage_apiserver.go`
- [ ] T011 Run `make update` to generate API deep-copy, conversion, protobuf, OpenAPI, and client artifacts under `staging/src/k8s.io/api/admissionregistration/` and the repository's generated client and API output directories; do not edit generated files by hand

**Checkpoint**: The gated API types, validation, and namespaced storage are available for story implementation.

---

## Phase 3: User Story 1 - Configure guardrails for a team (Priority: P1) 🎯 MVP

**Goal**: Namespace administrators can create, inspect, update, and delete rules that match requests in their own namespace or authorized team namespaces, regardless of requester identity.

**Independent Test**: Create namespace- and team-scoped configurations; confirm matching and non-matching user and automated-identity requests are evaluated correctly, future authorized namespaces are covered, and the owner can manage the configuration.

### Implementation for User Story 1

- [ ] T012 [P] [US1] Implement informer-backed namespace ownership lookup and indexes for team coverage in `pkg/kubeapiserver/admission/namespaced_webhooks.go`; fail closed when authorized ownership metadata is missing or inconsistent
- [X] T013 [US1] Implement namespace/team scope matching, exclusions, and dynamic future-namespace coverage in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go`; follow `data-model.md` definitions for `Namespaced webhook configuration.scope`, `.team`, and `Team namespace coverage.team label key`
- [ ] T014 [US1] Implement the namespaced configuration source and ordered webhook selection using existing admission rule, object selector, and match-condition semantics in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go`; follow `data-model.md` definitions for `Namespaced webhook configuration.rules`, `.objectSelector`, and `.matchConditions`
- [ ] T015 [US1] Wire namespaced validating and mutating configuration sources into admission plugin construction in `pkg/kubeapiserver/options/plugins.go` and `pkg/kubeapiserver/admission/namespaced_webhooks.go`
- [ ] T016 [P] [US1] Enforce per-namespace configuration and per-configuration webhook limits with actionable API errors in `pkg/apis/admissionregistration/validation/validation.go`, `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`, and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`

**Checkpoint**: Namespace owners can manage configurations and matching requests are dispatched by scope without filtering automated identities.

---

## Phase 4: User Story 2 - Keep platform-wide safeguards in force (Priority: P1)

**Goal**: Namespaced decisions run within existing cluster admission ordering and cannot suppress platform policy outcomes.

**Independent Test**: Combine enforcing platform policies and team webhooks; verify platform rejections remain enforced, team mutation observes the cluster-mutated object, requested reinvocation works across both sets, and validation sees the final object.

### Implementation for User Story 2

- [ ] T017 [US2] Integrate namespaced mutating webhooks after cluster mutating webhooks and mutating admission policies in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/plugin.go` and `pkg/kubeapiserver/options/plugins.go`
- [ ] T018 [US2] Preserve standard reinvocation behavior across cluster and namespaced mutators in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/plugin.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/reinvocationcontext.go`; honor `Namespaced webhook configuration.reinvocationPolicy` as defined in `data-model.md`
- [ ] T019 [US2] Integrate namespaced validators against the final object without changing cluster validator behavior in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/plugin.go` and `pkg/kubeapiserver/options/plugins.go`
- [ ] T020 [US2] Ensure feature-gate disablement skips evaluation while retaining stored configuration in `pkg/kubeapiserver/admission/namespaced_webhooks.go` and `pkg/registry/admissionregistration/rest/storage_apiserver.go`

**Checkpoint**: Existing cluster safeguards remain authoritative with the gate enabled or disabled.

---

## Phase 5: User Story 3 - Use an in-cluster or hosted policy service (Priority: P2)

**Goal**: Webhooks can use in-cluster services or trusted HTTPS endpoints, with optional protected bearer credentials and bounded redirects.

**Independent Test**: Call an in-cluster service and a hosted endpoint with a credential; verify standard AdmissionReview data, system/custom trust, redirect limits, credential isolation, and failure-policy behavior.

### Implementation for User Story 3

- [ ] T021 [P] [US3] Resolve service references, including cross-namespace services, and HTTPS endpoints with system or configured CA roots in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go`
- [ ] T022 [P] [US3] Implement HTTPS redirect handling capped at three hops, reject HTTPS-to-HTTP downgrade, and strip bearer authorization on cross-authority redirects in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/redirects.go`
- [ ] T023 [US3] Enforce Secret `use` authorization when credential references are created or updated in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`, then resolve Secret keys through apiserver-controlled access and send bearer credentials only over HTTPS in `pkg/kubeapiserver/admission/namespaced_credentials.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials.go`; follow `Namespaced webhook configuration.credentialRef` in `data-model.md`
- [ ] T024 [P] [US3] Construct and negotiate standard AdmissionReview requests and responses, including user identity, object, old object, options, and dry-run state, in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/admission_review.go`; follow `Namespaced webhook configuration.admissionReviewVersions` and `.sideEffects` in `data-model.md`
- [ ] T025 [US3] Apply configured timeout and `Fail`/`Ignore` behavior to endpoint, TLS, credential-resolution, and malformed-response failures in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go`; follow `Namespaced webhook configuration.timeoutSeconds` and `.failurePolicy` in `data-model.md`

**Checkpoint**: Both endpoint forms work and credential values stay out of all team-visible API data.

---

## Phase 6: User Story 4 - Recover from a failing team webhook (Priority: P2)

**Goal**: Namespace administrators can pause covered namespaced webhook calls for up to 30 minutes and have enforcement resume automatically.

**Independent Test**: Pause a covered configuration, verify namespaced calls stop while cluster safeguards continue, reject invalid expiry values, and verify calls resume after expiry.

### Implementation for User Story 4

- [X] T026 [US4] Validate the RFC3339 pause annotation as a future expiry no more than 30 minutes ahead in `pkg/apis/admissionregistration/validation/validation.go`; use the `Pause window.annotation` rules in `data-model.md`
- [ ] T027 [US4] Suppress namespaced webhook calls for requests covered by a paused configuration and resume evaluation automatically at expiry in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/evaluation.go`
- [ ] T028 [P] [US4] Implement `kubectl admission pause` with positive duration validation, a 30-minute maximum, and an annotation-only patch in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go`
- [ ] T029 [US4] Register the pause command under the kubectl root command in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`

**Checkpoint**: A pause skips all namespaced calls affecting covered requests and cannot pause cluster admission safeguards.

---

## Phase 7: User Story 5 - Diagnose admission outcomes (Priority: P2)

**Goal**: Developers and operators can identify webhook decisions and failures while status, events, and audit records omit secrets and mutation payloads.

**Independent Test**: Exercise rejection, HTTP failure, and timeout outcomes; verify actionable response details, status and events, and audit identity/result fields without credential values or mutation payloads.

### Implementation for User Story 5

- [ ] T030 [US5] Format rejection and call-failure errors with namespace, configuration, webhook, rejection reason, HTTP status, and at most 1 KiB of response body in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/diagnostics.go`
- [ ] T031 [US5] Add asynchronous, coalesced status updates for covered namespace count, last call time, and sanitized latest failure in `pkg/kubeapiserver/admission/namespaced_webhook_status.go` and `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`; implement `Namespaced webhook configuration.coveredNamespaces`, `.lastCallTime`, and `.lastFailure` from `data-model.md`
- [ ] T032 [US5] Emit aggregated events for repeated webhook failures and timeouts without credential or unbounded response data in `pkg/kubeapiserver/admission/namespaced_webhook_events.go`
- [ ] T033 [US5] Record namespaced webhook namespace, configuration, webhook, allow/reject result, and mutation occurrence in audit annotations while omitting requester replacement, credentials, response bodies, and mutation patches in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go`

**Checkpoint**: Rejections and endpoint failures are distinguishable from admission responses, and operational records remain sanitized.

---

## Phase 8: User Story 6 - Maintain namespace ownership metadata (Priority: P3)

**Goal**: Namespaced webhooks can match Namespace create and update requests without trusting an unvalidated client-supplied ownership label.

**Independent Test**: Apply a matching Namespace create or update in an authorized team scope; verify webhook evaluation and mutation while platform ownership controls still govern reserved labels.

### Implementation for User Story 6

- [ ] T034 [US6] Include Namespace create/update requests in namespaced webhook rule matching after platform ownership controls establish or validate team metadata in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go`
- [ ] T035 [US6] Resolve Namespace candidate coverage against authorized ownership state and fail closed for untrusted proposed labels in `pkg/kubeapiserver/admission/namespaced_webhooks.go`

**Checkpoint**: Team webhooks can manage their Namespace metadata without gaining coverage from an unauthorized label change.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Verify compatibility, performance, documentation, and generated output across the completed stories.

- [ ] T036 [P] Document the alpha API, feature-gate activation, operator options, and namespace permission model in `docs/concepts/cluster-administration/namespaced-admission-webhooks.md`
- [ ] T037 Optimize the no-applicable-webhook path to use informer-backed lookup without per-request namespace lists or synchronous status writes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/cache.go` and `pkg/kubeapiserver/admission/namespaced_webhooks.go`
- [ ] T038 Re-run `make update` after all source API changes and review generated output under `staging/src/k8s.io/api/admissionregistration/` and generated client/API directories
- [ ] T039 Walk through the feature scenarios in `specs/001-namespaced-admission-webhooks/quickstart.md` against the implemented API, admission ordering, endpoints, pause, status, audit, feature gate, and latency behavior

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the gate and operator settings.
- **Foundational (Phase 2)**: Depends on Setup; defines and registers the API and storage and blocks all story implementation.
- **User Stories (Phase 3+)**: Begin after Foundational. Story dependencies are listed below.
- **Polish (Phase 9)**: Depends on all stories selected for delivery.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; establishes configuration matching and admission source used by subsequent stories.
- **User Story 2 (P1)**: Depends on User Story 1's admission sources so ordering can be integrated into the existing mutating and validating chains.
- **User Story 3 (P2)**: Depends on User Story 1's configuration source; can proceed in parallel with User Story 2 after that source exists.
- **User Story 4 (P2)**: Depends on User Story 1's source to skip covered namespaced calls; its kubectl command can proceed independently after Phase 2.
- **User Story 5 (P2)**: Depends on call dispatch from User Story 1 and endpoint results from User Story 3.
- **User Story 6 (P3)**: Depends on User Story 1's scope matcher and platform namespace ownership lookup.

### Parallel Opportunities

- T004 and T005 can proceed in parallel; other Phase 2 tasks follow type definitions and registration as needed.
- After User Story 1's source is available, User Stories 2 and 3 can proceed in parallel. Within User Story 3, service/CA resolution and redirect policy are separate from AdmissionReview construction.
- The kubectl command task T028 can proceed independently from server pause validation and evaluation after Phase 2.
- Within User Story 5, status reporting, aggregated events, and audit annotation work target separate files and can proceed in parallel after dispatch exposes call results.

---

## Parallel Example: User Story 1

```text
Task: "Implement informer-backed namespace ownership lookup and indexes in pkg/kubeapiserver/admission/"
Task: "Enforce namespace configuration and webhook limits in pkg/apis/admissionregistration/validation/validation.go and the namespaced registry strategies"
```

## Parallel Example: User Story 3

```text
Task: "Resolve service references and endpoint CA roots in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go"
Task: "Implement HTTPS redirect policy in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/redirects.go"
Task: "Construct AdmissionReview requests and responses in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/admission_review.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational API and storage prerequisites.
3. Complete Phase 3: User Story 1.
4. Validate namespace and team scope matching, identity-independent evaluation, and configuration lifecycle using the independent test criteria.

### Incremental Delivery

1. Deliver Setup, Foundational, and User Story 1 as the self-service matching MVP.
2. Add User Story 2 to preserve platform policy ordering and enforcement.
3. Add User Story 3 for full endpoint, credential, and transport behavior.
4. Add User Stories 4 and 5 for recovery and diagnostics.
5. Add User Story 6 for team-owned Namespace metadata.
6. Complete Phase 9 across the delivered stories.

## Notes

- `[P]` marks tasks that can proceed concurrently without editing the same files or depending on unfinished tasks.
- Every task uses a sequential ID and includes a repository path or exact generation command.
- Generated API and client files are produced through `make update`; do not hand-edit them.
