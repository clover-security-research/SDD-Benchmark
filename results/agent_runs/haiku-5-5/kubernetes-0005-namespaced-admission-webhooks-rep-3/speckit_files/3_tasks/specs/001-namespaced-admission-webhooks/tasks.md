---

description: "Task list for Namespaced Admission Webhooks"

---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not require TDD, but plan.md (Testing, Project Structure) and research.md D16 name the unit and integration test files and the behaviour they cover, so each story carries its tests. Tests are written before the implementation tasks in the same phase.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented, tested and delivered on its own.

**Field citations**: A task that implements or enforces a constrained field cites `data-model.md` as `Entity.field`. Constraints are not restated here; `data-model.md` is the canonical source.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task serves (US1 to US7). Only user story phases carry it.
- Every task names an exact file path.

## Path Conventions

Kubernetes monorepo layout, as in plan.md "Source Code". New runtime package: `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`. Integration tests: `test/integration/apiserver/admissionwebhook/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the empty package locations that later tasks fill in.

- [ ] T001 Create the package doc with the license header in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/doc.go`. The package doc states why this is a separate dispatcher: the generic webhook `Source` has no request input, so coverage cannot be expressed there.
- [ ] T002 [P] Create package doc files with the license header in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/doc.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/doc.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API kinds, feature gate, generated code, write validation, registry, RBAC, informer wiring and plugin registration that every user story depends on. Plugin bodies stay empty here; behaviour arrives in the story phases.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T003 Add the alpha feature gate `NamespacedAdmissionWebhooks` (version 1.38, default `false`) in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, and reference it in `pkg/features/kube_features.go` (contracts/api.md, Feature gate)
- [ ] T004 [P] Add the external v1alpha1 kinds and types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`: `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` with their list types, the webhook entries `NamespacedValidatingWebhook` and `NamespacedMutatingWebhook` (the mutating entry adds `reinvocationPolicy`), the `scope` enum, `CredentialReference`, and `NamespacedWebhookConfigurationStatus`. Reuse the existing `WebhookClientConfig` type. Field definitions and constraints cite `data-model.md`: `NamespacedValidatingWebhookConfiguration.webhooks`, `NamespacedMutatingWebhookConfiguration.webhooks`, `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.clientConfig`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhook.admissionReviewVersions`, `NamespacedValidatingWebhook.sideEffects`, `NamespacedValidatingWebhook.matchPolicy`, `NamespacedValidatingWebhook.name`, `CredentialReference.namespace`, `CredentialReference.name`, `CredentialReference.key`, `NamespacedWebhookConfigurationStatus.coveredNamespaces`, `NamespacedWebhookConfigurationStatus.lastCallTime`, `NamespacedWebhookConfigurationStatus.lastError`
- [ ] T005 Register the two kinds and their list types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` (depends on T004)
- [ ] T006 [P] Add the internal types mirroring T004 in `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go`
- [ ] T007 Set the defaults `scope: Namespace`, `failurePolicy: Fail` and `timeoutSeconds: 10` in `pkg/apis/admissionregistration/v1alpha1/defaults.go` (cites `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.timeoutSeconds`)
- [ ] T008 Run `make update` to regenerate deepcopy, conversion, defaults, protobuf, OpenAPI and swagger docs, prerelease lifecycle, clientsets, listers and informers for the new kinds. Do not hand-edit any `zz_generated.*` or `generated.pb.go` file (depends on T004, T005, T006, T007)
- [ ] T009 Add write-time validation for the webhook entries in `pkg/apis/admissionregistration/validation/validation.go`, with messages and field paths exactly as contracts/api.md "Write validation" (unsupported scope, exactly one of `url` or `service`, `url` must be HTTPS, `timeoutSeconds` range, 1 to 10 webhooks per configuration, unique `name`, `admissionReviewVersions` `v1` only). Cites `NamespacedValidatingWebhookConfiguration.webhooks`, `NamespacedValidatingWebhook.name`, `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.clientConfig`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhook.admissionReviewVersions`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.sideEffects`, `NamespacedValidatingWebhook.matchPolicy`. Also cite the same entry fields for `NamespacedMutatingWebhook` (depends on T008)
- [ ] T010 Add cases for every T009 rule, with the exact messages from contracts/api.md, to `pkg/apis/admissionregistration/validation/validation_test.go` (depends on T009)
- [ ] T011 Create the validating registry strategy in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` (namespaced, status subresource reset on spec writes, calls T009 validation) and REST storage with the `status` subresource in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` (depends on T008, T009). The per-namespace limit of 10 configurations, read from an operator setting, is checked here and rejected with the limit and current count (data-model.md, Limits; contracts/api.md)
- [ ] T012 [P] Create the mutating registry strategy in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` and REST storage with the `status` subresource in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`, with the same per-namespace limit as T011 (depends on T008, T009)
- [ ] T013 Register both resources in `pkg/registry/admissionregistration/rest/storage_apiserver.go` under `v1alpha1Storage`, served only when the `NamespacedAdmissionWebhooks` gate is on (depends on T003, T011, T012)
- [ ] T014 [P] Grant RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `admin` gets create, update, patch, delete and `status` on both kinds; `view` gets get, list, watch on both kinds and `status`. `edit` stays unchanged. Regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata` with `make update` (contracts/api.md, RBAC; research D15)
- [ ] T015 Create the informer-backed source in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go`: a lister for the two kinds, cluster-wide for Team-scope lookup, and a Namespace lister for coverage. Uses the informers generated in T008 (depends on T001, T008)
- [ ] T016 Pass the namespaced kinds' informers and the Namespace informer to the plugins through `pkg/kubeapiserver/admission/initializer.go` (depends on T015)
- [ ] T017 Create plugin skeletons in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating/plugin.go` (`NamespacedValidatingAdmissionWebhook`) and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/plugin.go` (`NamespacedMutatingAdmissionWebhook`). Both are no-ops for now and inactive when the gate is off (depends on T015)
- [ ] T018 Insert the plugins in `AllOrderedPlugins` in `pkg/kubeapiserver/options/plugins.go`: `NamespacedMutatingAdmissionWebhook` immediately after `MutatingAdmissionWebhook`, `NamespacedValidatingAdmissionWebhook` immediately after `ValidatingAdmissionWebhook` and before `ResourceQuota`, gate-controlled like `MutatingAdmissionPolicy`. Add the ordering and default-off assertions to `pkg/kubeapiserver/options/plugins_test.go` (depends on T017)

**Checkpoint**: Foundation ready. The kinds are served behind the gate, validated, RBAC-granted and registered in the chain. The plugins do nothing yet.

---

## Phase 3: User Story 1 - Team covers all of its namespaces with one guardrail (Priority: P1) 🎯 MVP

**Goal**: A `Team`-scoped validating configuration covers every namespace whose team label matches its own namespace, including namespaces created later. A `Namespace`-scoped one covers only its own namespace. Coverage applies to whoever makes the request.

**Independent Test**: Create a `Team`-scoped `NamespacedValidatingWebhookConfiguration` in `payments-prod` (label `team=payments`). Create `payments-staging` with the same label and a non-compliant Pod. The Pod is rejected by the team webhook with no edit to the configuration. A `Namespace`-scoped configuration never receives requests from `payments-staging`.

### Tests for User Story 1

- [ ] T019 [P] [US1] Unit tests for coverage in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage_test.go`: `Namespace` and `Team` scope; a `Team` configuration in a namespace with no team label covers only its own namespace; excluded namespaces are never covered, by either scope; a Namespace object is covered by its name and the incoming labels on create and update; requests on the two namespaced kinds are never covered (research D3, D4, D5; data-model.md, Coverage)
- [ ] T020 [P] [US1] Integration tests in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go`: a `Team`-scoped configuration covers a namespace created after it, on the first request; a `Namespace`-scoped configuration is not called from a sibling namespace; a request by a user without admin rights is still covered (FR-007); the webhook receives zero requests from uncovered namespaces (SC-007)

### Implementation for User Story 1

- [ ] T021 [US1] Implement the coverage decision in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go`: request namespace from `attr.GetNamespace()`, or the object name for the `namespaces` resource; team label from the Namespace lister, or from the incoming object for create and update of a Namespace; excluded list and team label key read from operator settings; requests on the namespaced kinds exempt (research D3, D4, D5). Cites `NamespacedValidatingWebhook.scope` and data-model.md, Coverage (derived)
- [ ] T022 [US1] Implement the dispatch core in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`: for each covered configuration and entry, apply rules, `objectSelector` and `matchConditions` through the existing `predicates` and `matchconditions` packages; build the AdmissionReview v1 with `request.CreateAdmissionReview`, which carries the full object (FR-011); send through the existing webhook client (depends on T021)
- [ ] T023 [US1] Wire `Validate` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating/plugin.go` to the dispatcher, so it sees the final mutated object (FR-020) (depends on T021, T022)

**Checkpoint**: User Story 1 works. A `Team` configuration covers new namespaces on the first request; a `Namespace` configuration does not reach sibling namespaces.

---

## Phase 4: User Story 2 - Developer understands why a request was rejected or failed (Priority: P1)

**Goal**: A developer sees the webhook's rejection or call failure with the `<namespace>/<configuration>/<webhook>` prefix, plus HTTP status and body, or dial or TLS text. The team admin sees the same text in the configuration status, and repeated failures become events.

**Independent Test**: Point a namespaced webhook at an endpoint that rejects, then one that returns HTTP 401 with body `token expired`, then one that cannot be reached. Each failure shows the prefix and detail in the apply output. The configuration status shows `lastCallTime` and the same `lastError`.

### Tests for User Story 2

- [ ] T024 [P] [US2] Unit tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher_test.go`: rejection text prefixed with `<ns>/<config>/<webhook>`; HTTP status with the first 1 KiB of body and never more; dial, TLS and timeout texts; malformed response (wrong `apiVersion`, missing fields) with the first 1 KiB of body; `Fail` returns the error and `Ignore` records it and continues (contracts/runtime.md, Call failure and rejection text)
- [ ] T025 [US2] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go`: three endpoints (rejecting, HTTP 401, unreachable) each produce the expected text in `kubectl apply` output; `status.lastCallTime`, `status.lastError` and `status.coveredNamespaces` match the most recent failure and the namespace count (quickstart.md, section 5)

### Implementation for User Story 2

- [ ] T026 [US2] Implement the error contract in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`: the `<namespace>/<configuration>/<webhook>: <detail>` format; classify dial, TLS, timeout, HTTP status and malformed errors; enforce `failurePolicy` against `timeoutSeconds`. Cites `NamespacedValidatingWebhook.failurePolicy` and `NamespacedValidatingWebhook.timeoutSeconds` (depends on T022, T024)
- [ ] T027 [US2] Implement the call metrics in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go`: `apiserver_admission_namespaced_webhook_call_duration_seconds` and `apiserver_admission_namespaced_webhook_rejections_total`, with the labels and reasons in contracts/runtime.md. Record them from `dispatcher.go` (depends on T026)
- [ ] T028 [P] [US2] Implement the throttled status worker in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/status.go`: writes `coveredNamespaces` as a count, `lastCallTime`, and `lastError` (at most 1 KiB, cleared on success) through the status subresource, at most once per 10 seconds per configuration and only on change. Never on the request path. Cites `NamespacedWebhookConfigurationStatus.coveredNamespaces`, `NamespacedWebhookConfigurationStatus.lastCallTime`, `NamespacedWebhookConfigurationStatus.lastError`
- [ ] T029 [US2] Emit events in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/status.go` through `client-go/tools/record` for repeated call failures and timeouts, reason `NamespacedWebhookCallFailed`, message equal to the developer error (FR-035). Confirm the recorder's dedup window meets FR-035 (research open item, D11) (depends on T028)

**Checkpoint**: User Stories 1 and 2 both work. Developers see actionable errors and the team admin sees the same text in status.

---

## Phase 5: User Story 3 - Platform guardrails keep working exactly as before (Priority: P1)

**Goal**: Cluster-level webhooks, validating and mutating admission policies and Pod Security keep their decisions whatever a team configures. A namespaced webhook cannot disable them or make them see a different object. `system:masters` is not exempted.

**Independent Test**: Add a cluster-level validating webhook that rejects Pods without a `cost-center` label, and a team webhook that allows everything. The Pod is still rejected. Set Pod Security `restricted` on the namespace and add a team mutating webhook that adds a privileged setting. Pod Security still rejects.

### Tests for User Story 3

- [ ] T030 [US3] Integration tests in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go`: cluster-level rejection survives a team allow-all webhook; Pod Security `restricted` still rejects after a team mutating webhook adds a privileged setting; a request from `system:masters` matching a team webhook is sent to it (FR-031); the team webhook does not change the outcome of a cluster-level allow (SC-010) (depends on T025)

### Implementation for User Story 3

- [ ] T031 [US3] In `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating/plugin.go` and `dispatcher.go`, an allowed namespaced decision returns `nil` so later validators still run, and no code path exempts `system:masters` (FR-030, FR-031) (depends on T023, T026)

**Checkpoint**: Platform guardrails are unchanged in the presence of team configurations.

---

## Phase 6: User Story 4 - Team defaults are applied after platform defaults (Priority: P2)

**Goal**: A namespaced mutating webhook runs after cluster-level mutators, so its defaults win. `reinvocationPolicy: IfNeeded` re-calls it after a later mutation.

**Independent Test**: A platform mutating policy sets `cost-center=platform`. A team mutating webhook sets `cost-center=payments`. The stored Pod has `payments`. With `reinvocationPolicy: IfNeeded`, a later platform mutation causes a second team call.

### Tests for User Story 4

- [ ] T032 [P] [US4] Integration tests in `test/integration/apiserver/admissionwebhook/namespaced_mutating_test.go`: the team mutation is applied after the platform mutation (FR-018); an `IfNeeded` team webhook is called again after a later platform mutation changes the object (FR-019); the stored Pod has the team's value (quickstart.md, section 7)

### Implementation for User Story 4

- [ ] T033 [US4] Export the reinvocation context type in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/reinvocationcontext.go`. Decision: export in place, with no new shared package, so the namespaced plugin shares the same per-request state (research D14)
- [ ] T034 [US4] Implement the mutating dispatch in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`: apply the patch returned by a namespaced webhook, record the invocation, and request reinvocation of previously invoked plugins when the object changed, for `reinvocationPolicy: IfNeeded`. Cites `NamespacedMutatingWebhook.reinvocationPolicy` (depends on T033, T031)
- [ ] T035 [US4] Wire `Admit` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/plugin.go` to the mutating dispatch (depends on T034)

**Checkpoint**: Mutation order and reinvocation work for namespaced mutating webhooks.

---

## Phase 7: User Story 5 - Team uses a hosted policy service with a shared credential (Priority: P2)

**Goal**: A webhook can refer to a bearer-token Secret that the owner has published to the team's namespace. The value is never visible to team users. Redirects are followed within the policy, and the token only goes to the configured host.

**Independent Test**: Publish a Secret in `platform-policy` with key `token` and annotation `admissionregistration.k8s.io/shared-with-namespaces=payments-prod`. A team webhook in `payments-prod` refers to it and to `https://policy.vendor.example/v1/admit`. Calls carry `Authorization: Bearer <value>`. The value appears in no object the team can read.

### Tests for User Story 5

- [ ] T036 [P] [US5] Unit tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credential_test.go`: same-namespace reference allowed; a reference to a Secret whose sharing annotation lists the namespace allowed; missing Secret and not-shared Secret give the identical generic message (D7); a missing key names the key and not the value; the 60-second cache is keyed by (namespace, name, key) and a rotated value is used after expiry (research D6, D7, D8)
- [ ] T037 [P] [US5] Unit tests for the redirect policy in `staging/src/k8s.io/apiserver/pkg/util/webhook/client_test.go`: up to 3 redirects followed; a 4th or a loop fails with `redirect limit of 3 exceeded`; a non-HTTPS target fails; a cross-host redirect with a credential fails with the regional-endpoint message; a cross-host redirect without a credential is followed over HTTPS; the default client is unchanged (research D9)
- [ ] T038 [P] [US5] Integration tests in `test/integration/apiserver/admissionwebhook/namespaced_credential_test.go`: the webhook receives `Authorization: Bearer <value>`; the team admin cannot read the value through the configuration, its status, events or errors (SC-008); a reference to an unshared Secret is rejected with the generic message at write time; a reference to a missing key names the key (quickstart.md, section 8)

### Implementation for User Story 5

- [ ] T039 [US5] Add an opt-in redirect policy in `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go`: a client with `CheckRedirect` limiting to 3 hops, requiring HTTPS, and failing on cross-host redirects when a credential is attached. The default client is unchanged, so cluster-level webhooks are unaffected (FR-016, FR-030; research D9)
- [ ] T040 [US5] Implement credential resolution in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credential.go`: read the Secret through the apiserver's own client; check the sharing annotation `admissionregistration.k8s.io/shared-with-namespaces`; return the same generic message for missing and not-shared; name the missing key; cache per (namespace, name, key) for 60 seconds; add the bearer header per outgoing request only. Cites `CredentialReference.namespace`, `CredentialReference.name`, `CredentialReference.key` and the data-model.md Secret sharing section (depends on T036)
- [ ] T041 [US5] Wire the opt-in client and credential into `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`: namespaced calls use the redirect-policy client only; redact any token, `Authorization` header and secret value from every error, status, event and audit path (SC-008) (depends on T039, T040, T034)
- [ ] T042 [US5] Add the write-time sharing check to both strategy files, `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`, through the apiserver client. The reference is rejected with the generic message when the Secret is missing or unshared. Pass the Secret getter in from `pkg/registry/admissionregistration/rest/storage_apiserver.go` (depends on T011, T012, T040)

**Checkpoint**: Credentials resolve server-side, the value never leaks, and redirects are policed.

---

## Phase 8: User Story 6 - Team unblocks its own deploys during a webhook outage (Priority: P2)

**Goal**: A team admin pauses a configuration's webhooks for the namespaces it covers, for at most 30 minutes per write. Only that configuration's webhooks are skipped. Cluster-level policy still runs. The pause is visible on the configuration and in metrics.

**Independent Test**: A team webhook times out and blocks a Pod. The team admin sets `admissionregistration.k8s.io/paused-until` 15 minutes ahead. The Pod is admitted, the gauge reads 1, cluster-level webhooks still run, and after expiry the webhook is called again.

### Tests for User Story 6

- [ ] T043 [P] [US6] Unit tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/pause_test.go`: active, expired and cleared states; an unparseable value; a past value; a value more than 30 minutes ahead with the maximum in the message (data-model.md, Pause; contracts/runtime.md, Pause)
- [ ] T044 [P] [US6] Write-time validation cases for the pause annotation in `pkg/apis/admissionregistration/validation/validation_test.go`, with the messages from contracts/api.md
- [ ] T045 [P] [US6] Integration tests in `test/integration/apiserver/admissionwebhook/namespaced_pause_test.go`: a paused configuration admits a matching Pod; cluster-level webhooks run during the pause; a 31-minute pause is rejected; clearing the annotation restores calls at once; expiry restores calls with no action; a second pause after expiry is accepted; a team webhook that blocks everything does not block writes to the configuration itself (D5); the paused gauge is 1 during the pause and 0 after (quickstart.md, section 10)

### Implementation for User Story 6

- [ ] T046 [US6] Implement pause state in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/pause.go`: parse `admissionregistration.k8s.io/paused-until`; active while now is before the time; skip only this configuration's webhooks for requests it covers (data-model.md, Pause)
- [ ] T047 [US6] Implement write-time pause validation in `pkg/apis/admissionregistration/validation/validation.go`: parse as RFC 3339, reject past times, reject times more than 30 minutes after the write, using the clock passed in. Messages match contracts/api.md. Wire the clock into both strategy files (depends on T009, T042)
- [ ] T048 [US6] Skip paused configurations in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go` using `pause.go`, without affecting cluster-level webhooks (FR-022) (depends on T046, T041)
- [ ] T049 [P] [US6] Add the `apiserver_admission_namespaced_webhook_paused` gauge (labels `namespace`, `configuration`) in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go`, set to 1 while paused and 0 otherwise (contracts/runtime.md, Metrics)

**Checkpoint**: Teams can unblock themselves for at most 30 minutes per write, visibly and without touching platform policy.

---

## Phase 9: User Story 7 - Security and compliance can see what changed and what was called (Priority: P3)

**Goal**: Each namespaced call that reaches a webhook produces one audit annotation with the outcome and no patch content. Configuration writes appear in the normal API audit log with the requester.

**Independent Test**: Create, change and delete a configuration, and make a few calls. The audit log shows each write with its requester. Each call that reached a webhook has one annotation `namespacedwebhook.admission.k8s.io/<namespace>.<configuration>.<webhook>` with `allowed` and `mutated`, and no patch or body.

### Tests for User Story 7

- [ ] T050 [US7] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go`: the configuration write is recorded with the team admin as requester; each call has one annotation with `allowed` set; no annotation contains a response body or the credential value (FR-037, SC-008)
- [ ] T051 [P] [US7] Integration test in `test/integration/apiserver/admissionwebhook/namespaced_mutating_test.go`: a mutating call's annotation has `mutated=true`, and the patch content is absent from the audit event (User Story 4, scenario 3; FR-037)

### Implementation for User Story 7

- [ ] T052 [US7] Add one audit annotation per call that reaches a webhook in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatcher.go`, using `staging/src/k8s.io/apiserver/pkg/audit/context.go`: key `namespacedwebhook.admission.k8s.io/<namespace>.<configuration>.<webhook>`, value `allowed=<bool>,mutated=<bool>`. Paused or ignored calls record nothing (D12). Confirm the key length and character set against the audit backend, and shorten the key if the backend rejects it (research open item) (depends on T048, T034)

**Checkpoint**: Reviewers can see every configuration change and every call outcome, without patch content.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Benchmarks, regeneration and verification across all stories.

- [ ] T053 [P] Add a benchmark in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage_bench_test.go` for added admission time in a namespace with no covering configuration. Benchmark only, not an assertion (research D16; SC-003)
- [ ] T054 Run `make update`, confirm no diff beyond the intended files, then run `make verify` (quickstart.md, section 2)
- [ ] T055 [P] Confirm every new `.go` file has the header from `hack/boilerplate/boilerplate.go.txt`, no `staging/` file imports `k8s.io/kubernetes`, and `go.mod`, `go.sum` and `vendor/` are unchanged (AGENTS.md; plan.md, Primary Dependencies)
- [ ] T056 [P] Review every error, status, event, audit and log string written in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/` for credential values, `Authorization` headers and response bodies beyond 1 KiB (SC-008, FR-013)
- [ ] T057 Run the quickstart validation: unit test commands in quickstart.md section 1, `make test-integration WHAT=./test/integration/apiserver/admissionwebhook`, the gate-off check in section 3, and the latency benchmark in section 12. Record pass or fail with output
- [ ] T058 [P] Run the admission integration suite with the gate on and no namespaced configurations, then with the gate off, and compare decisions (SC-002, SC-010, quickstart.md section 6)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 9)**: All depend on Foundational. P1 stories (US1, US2, US3) come first, then P2 (US4, US5, US6), then P3 (US7)
- **Polish (Phase 10)**: Depends on the stories it verifies

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent
- **US2 (P1)**: Builds on the dispatcher from US1 (T022). Its failure handling and status are otherwise independent
- **US3 (P1)**: Builds on US1 and US2 (validating plugin and failure handling). Adds tests and a small behaviour check
- **US4 (P2)**: Starts after Foundational and the dispatcher core from US1 (T022). Independent of US2 and US3 except for the shared dispatcher file
- **US5 (P2)**: Builds on the dispatcher and the outbound client. Independent of US4 except for the shared dispatcher file
- **US6 (P2)**: Builds on the dispatcher. Independent of US4 and US5 except for the shared dispatcher file
- **US7 (P3)**: Builds on the dispatcher calls from US4 and US6 (T034, T048)

### Within Each User Story

- Tests are written first and must fail before their implementation
- Dispatcher changes are sequential, because `dispatcher.go` is shared by every story. Tasks that touch it are not marked [P]
- Integration test files are shared within a story, so tasks on the same file are not marked [P]

### Parallel Opportunities

- Setup: T002 in parallel with T001
- Foundational: T004, T006, T012 (after the shared dependencies), T014 in parallel with the types and registry work
- US1: T019 and T020 in parallel (different files)
- US2: T024 in parallel with the test tasks; T028 in parallel with T026
- US5: T036, T037 and T038 in parallel (three different files)
- US6: T043, T044, T045 in parallel; T049 in parallel with T048
- Polish: T053, T055, T056 and T058 in parallel

---

## Parallel Example: User Story 5

```bash
# Launch all tests for User Story 5 together:
Task: "Unit tests for credential resolution in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credential_test.go"
Task: "Unit tests for the redirect policy in staging/src/k8s.io/apiserver/pkg/util/webhook/client_test.go"
Task: "Integration tests in test/integration/apiserver/admissionwebhook/namespaced_credential_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Team coverage works, and a sibling namespace is not reached (quickstart.md, section 4)
5. Deliver the MVP increment

### Incremental Delivery

1. Setup and Foundational: kinds served behind the gate, nothing called
2. US1: coverage (MVP)
3. US2: developer-facing errors and status (P1)
4. US3: guardrail regression tests (P1)
5. US4, US5, US6: mutation order, credentials and redirects, pause (P2)
6. US7: audit (P3)
7. Polish: regeneration, verification, benchmark

### Parallel Team Strategy

After Foundational and the US1 dispatcher core (T022):

- Developer A: US2 (errors and status)
- Developer B: US4 (mutation) and then US7 (audit)
- Developer C: US5 (credentials and redirects)
- Developer D: US6 (pause)

Each developer edits `dispatcher.go` in turn, so merge in the order above or coordinate changes to that file.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Generated files are changed only through `make update`
- Commit after each task or logical group. Commit messages follow AGENTS.md (no `@mentions`, no `fixes #`, no `Co-authored-by:`)
- Stop at each checkpoint and validate the story on its own
- Avoid vague tasks, shared-file conflicts that are not sequenced, and cross-story coupling that breaks independence
