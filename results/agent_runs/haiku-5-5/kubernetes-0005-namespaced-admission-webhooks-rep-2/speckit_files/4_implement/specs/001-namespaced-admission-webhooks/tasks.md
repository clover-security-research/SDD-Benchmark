# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/namespaced-webhook-api.md, quickstart.md

**Tests**: Included. plan.md requires unit tests next to each changed file, integration tests under `test/integration`, and e2e checks under `test/e2e`, and AGENTS.md asks for relevant tests. Tests are not TDD-gated; where a phase has both, write the test first and watch it fail.

**Organization**: Tasks are grouped by user story (spec.md priority order) so each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US8)
- Generated files (`zz_generated.*`, `generated.pb.go`, OpenAPI, clients, informers, listers) are produced by `make update`. Never edit them by hand.
- `go.mod` and `go.work` are not changed by `go mod tidy`. Dependencies, if any, go through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

## Path Conventions

Paths are relative to the repository root. Path roots used below:

- API: `staging/src/k8s.io/api/admissionregistration/v1alpha1/`
- Internal API: `pkg/apis/admissionregistration/`
- Registry: `pkg/registry/admissionregistration/`
- Admission plugin: `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`
- Webhook client: `staging/src/k8s.io/apiserver/pkg/util/webhook/`
- Integration tests: `test/integration/apiserver/admissionwebhook/`
- E2E tests: `test/e2e/apimachinery/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and operator settings that every later phase reads.

- [X] T001 Declare the alpha feature gate `NamespacedAdmissionWebhooks`, default off, in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, at the current development release (research R12; confirm the number on the release branch before merge) (FR-047)
- [X] T002 [P] Add `teamLabelKey` (default `team`), `excludedNamespaces` (default `kube-system,kube-public,kube-node-lease`) and `maxNamespacedConfigsPerNamespace` (default 10) to `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/apis/webhookadmission/types.go` and the v1 package beside it, with defaults in the v1 `defaults.go` (FR-014, FR-019, FR-048; research R8)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API kinds, validation, registry wiring, and the plugin skeleton that all user stories build on. No user story work begins until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Add the v1alpha1 types to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`: `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration`, `NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookClientConfig`, `NamespacedSecretKeyRef`, `NamespacedWebhookConfigurationStatus`, with a `status` subresource and no `namespaceSelector` on webhook entries. Cite data-model.md for `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedMutatingWebhook.reinvocationPolicy`, `NamespacedWebhookClientConfig.url`, `NamespacedWebhookClientConfig.service`, `NamespacedWebhookClientConfig.caBundle`, `NamespacedWebhookClientConfig.authSecretRef`, `NamespacedSecretKeyRef.namespace`, `NamespacedSecretKeyRef.name`, `NamespacedSecretKeyRef.key`, and the `NamespacedWebhookConfigurationStatus` fields (FR-001 to FR-003, FR-041)
- [X] T004 [P] Add the internal mirror types for both kinds and their webhook, client config, secret ref and status types in `pkg/apis/admissionregistration/types.go` (FR-001)
- [X] T005 [P] Register both kinds in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`, `pkg/apis/admissionregistration/register.go` and `pkg/apis/admissionregistration/v1alpha1/register.go` (FR-001, FR-050: v1alpha1 only)
- [X] T006 Run `make update` to regenerate deepcopy, conversion, protobuf, OpenAPI, model-name, clientset, informers and listers for the new kinds. Do not hand-edit the output. Depends on T003 to T005. Outputs include `staging/src/k8s.io/api/admissionregistration/v1alpha1/generated.pb.go`, `zz_generated.deepcopy.go`, `pkg/apis/admissionregistration/v1alpha1/zz_generated.conversion.go`, `zz_generated.defaults.go`, `pkg/generated/openapi/`, and `staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers}/admissionregistration/v1alpha1/`
- [X] T007 [P] Add the defaults in `pkg/apis/admissionregistration/v1alpha1/defaults.go`: `scope` = `Namespace`, `failurePolicy` = `Fail`, `timeoutSeconds` = 10, `reinvocationPolicy` = `Never`. Cite data-model.md for `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.timeoutSeconds` and `NamespacedMutatingWebhook.reinvocationPolicy` (FR-007, FR-008, FR-011)
- [X] T008 [P] Write field-validation tests in `pkg/apis/admissionregistration/validation/namespaced_validation_test.go`: exactly one of `url` and `service` (FR-004), `url` must be `https://`, `timeoutSeconds` range 1 to 30 (FR-007), 1 to 10 webhooks per configuration (FR-009), unique webhook names, webhook name with at least three segments, `namespaceSelector` refused (FR-003), and the 63-character limit on `<namespace>.<config>.<webhook>` (research R11). Cite data-model.md for `NamespacedWebhookClientConfig.url`, `NamespacedWebhookClientConfig.service`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhookConfiguration.webhooks`, `NamespacedMutatingWebhookConfiguration.webhooks`
- [X] T009 Implement `ValidateNamespacedValidatingWebhookConfiguration` and `ValidateNamespacedMutatingWebhookConfiguration`, with update rules, in `pkg/apis/admissionregistration/validation/validation.go`, following the cluster-level validators. Make the T008 tests pass. Refusals name the field and the reason (FR-010). Cite the same data-model.md fields as T008 (FR-004, FR-007, FR-009, FR-010)
- [X] T010 Wire both kinds in `v1alpha1Storage` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, behind `ResourceEnabled` and the `NamespacedAdmissionWebhooks` gate, so they are not served when the gate is off (FR-047, FR-049, FR-050; research R12)
- [X] T011 [P] Write strategy tests for the validating kind in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy_test.go`: the per-namespace limit of 10 with the contract's error text naming the limit and current count (FR-009), excluded namespaces refused at write time with an error that names the namespace (FR-019), and namespace-scoped resource behaviour. Cite data-model.md for `NamespacedValidatingWebhookConfiguration.metadata.namespace`
- [X] T012 [P] Write strategy tests for the mutating kind in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy_test.go`, mirroring T011 (FR-009, FR-019). Cite data-model.md for `NamespacedMutatingWebhookConfiguration.metadata.namespace`
- [X] T013 Implement `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`: namespace scope, the per-namespace count, the excluded-namespace check, and status reset on create and update so users cannot write status. Makes T011 pass. Depends on T006, T009 (FR-009, FR-019)
- [X] T014 [P] Implement `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`, mirroring T013. Makes T012 pass (FR-009, FR-019)
- [X] T015 [P] Implement the main REST storage for both kinds in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`. Status REST is added in US8 (FR-043 to FR-045 are enforced by RBAC, not by this code)
- [ ] T016 Confirm the `WebhookAdmission` settings from T002 reach the REST storage provider. If they do not, add a `NamespacedAdmissionWebhookOptions` struct passed through the kube-apiserver options that build the REST storage (research R8 fallback). Record which path was taken in the PR description (FR-014, FR-019, FR-048)
- [X] T017 Add the namespaced-config informers to `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` in `SetExternalKubeInformerFactory`, and pass the factory from `pkg/kubeapiserver/admission/initializer.go`. Depends on T006 (research R2)
- [X] T018 Create the namespaced source skeleton in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go`: implements `generic.Source` (`Webhooks()`, `HasSynced()`), returns nothing when the gate is off, returns immediately when no namespaced configuration is loaded (fast path for SC-003), and drops excluded namespaces when the index is built (FR-019, FR-049; research R3 step 1). Depends on T017
- [X] T019 [P] Add the three namespaced-webhook metrics to `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`: duration histogram (`namespace`, `configuration`, `webhook`, `call_type`, `rejected`), rejections counter (`namespace`, `configuration`, `webhook`, `call_type`, `reason`), and paused-configurations gauge (`namespace`, `configuration`). Names are in the contract's metrics table (FR-051; research R10)
- [X] T020 [P] Add the audit annotation helper to `staging/src/k8s.io/apiserver/pkg/admission/audit.go`: key `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>`, value `allowed=<bool>,mutated=<bool>`, and no patch body (FR-052, FR-053; research R11)

**Checkpoint**: Types, validation, registry, gate, informers, source skeleton, metrics and audit helper are in place. User story work can start.

---

## Phase 3: User Story 1 - Team registers a validating webhook for its own namespace (Priority: P1) 🎯 MVP

**Goal**: A team admin with `admin` in a namespace registers a `Namespace`-scoped validating webhook, which then decides requests in that namespace only.

**Independent Test**: In a cluster with the gate on, a team admin creates a validating configuration in `payments-prod` pointing at a test endpoint that rejects Pods with a label. The developer's request is rejected with the endpoint's message prefixed `payments-prod/<config>/<webhook>`. The same request in an uncovered namespace is accepted. A user with only `edit` cannot create the configuration.

### Tests for User Story 1 ⚠️

- [X] T021 [P] [US1] Write the namespace-scope coverage table test in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source_test.go`: a `Namespace`-scoped webhook covers only its own namespace (FR-012), excluded namespaces are never covered (FR-019), and no webhook covers a sibling namespace. Cite data-model.md for `NamespacedValidatingWebhook.scope`
- [X] T022 [P] [US1] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go` for US1 scenarios 1 to 4: the configuration is stored, a matching request is called and rejected with the prefixed message, an unmatched request is not called, and a user with only `edit` is refused (FR-043, FR-045)

### Implementation for User Story 1

- [ ] T023 [US1] Build the namespace-scope index in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go` (`byNamespace`: config namespace to configs), rebuilt on informer events (research R3; data-model.md Coverage index). Makes T021 pass. Cite data-model.md for `NamespacedValidatingWebhook.scope`
- [X] T024 [US1] Update `ShouldCallHook` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` so a namespaced webhook is called only when its configuration covers the request and the request matches its `rules`, `objectSelector` and `matchConditions`. Reuse the existing predicates and matchconditions packages (FR-016)
- [X] T025 [US1] Wire the namespaced validating source into `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/plugin.go`, so namespaced validating webhooks run in the validating phase alongside cluster-level webhooks and see the final object (FR-031)
- [X] T026 [US1] Prefix a namespaced rejection with `<namespace>/<config>/<webhook>: ` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors/`, and count it in the rejections metric (FR-038; contract error text). Add the assertion to a unit test in that package
- [ ] T027 [US1] Confirm the AdmissionReview sent to a namespaced webhook uses `admission.k8s.io/v1` and includes user info, new object, old object, options and dry-run flag, by reusing the request builder in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/`. Add a unit test for the namespaced path (FR-028)

**Checkpoint**: US1 works on its own. A team admin can cover one namespace and a developer sees the prefixed rejection.

---

## Phase 4: User Story 2 - One configuration covers all of a team's namespaces, including new ones (Priority: P1)

**Goal**: A `Team`-scoped configuration covers every namespace whose team label value matches its own namespace's value, including namespaces created later.

**Independent Test**: Create three namespaces labelled `team=checkout` and one labelled `team=search`. Create a `Team`-scoped configuration in one checkout namespace. Requests in all three checkout namespaces reach the webhook, the search namespace does not, and a fourth checkout namespace created afterwards is covered with no change to the configuration.

### Tests for User Story 2 ⚠️

- [X] T028 [P] [US2] Write `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/predicates/team/matcher_test.go`: the label key is configurable with default `team` (FR-014), a `Team` configuration in a namespace with no team label covers nothing (FR-015), a `Team` configuration covers only namespaces with the same value (FR-013), and for a Namespace request the value in the request object is used (FR-018)
- [X] T029 [P] [US2] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_team_test.go` for US2 scenarios 1 to 5 and the edge case where a namespace's label changes from `checkout` to `search` (FR-020, SC-002, SC-009)

### Implementation for User Story 2

- [X] T030 [US2] Implement the team-label coverage matcher in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/predicates/team/matcher.go`, with the label key taken from the operator setting. Makes T028 pass. Cite data-model.md for `NamespacedValidatingWebhook.scope` (FR-013 to FR-015, FR-018)
- [ ] T031 [US2] Build the team-scope index in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go` (`byTeam`: team label value of the configuration's own namespace to configs). Add a namespace informer handler so a relabel moves coverage within the informer delay (FR-020; research R3). Depends on T023
- [X] T032 [US2] Map a CREATE or UPDATE of a Namespace object to coverage by its own name and the team label in the object, so `namespaces` rules and team coverage both apply (FR-018). Put this in `namespaced_source.go` and the matcher, not in the dispatcher
- [X] T033 [US2] Enforce that excluded namespaces are never covered, including by `Team`-scoped configurations elsewhere, when the team index is built (FR-019; spec edge case)
- [X] T034 [US2] Expose, from the source, for the status writer in US8: the number of covered namespaces per configuration, and whether a `Team`-scoped configuration lacks a team label (`TeamLabelMissing`). Cite data-model.md for `NamespacedWebhookConfigurationStatus.coveredNamespaces` and `NamespacedWebhookConfigurationStatus.conditions` (FR-015, FR-041)

**Checkpoint**: US1 and US2 both work. A team's configuration covers its namespaces, present and future.

---

## Phase 5: User Story 7 - Platform guardrails keep working exactly as before (Priority: P1)

**Goal**: Namespaced webhooks never change the order or outcome of cluster-level webhooks, admission policies or Pod Security Admission.

**Independent Test**: Run a fixed set of requests against a cluster with a cluster-level validating webhook, a Pod Security `restricted` label and a validating admission policy. Record the decisions. Repeat with team configurations that approve everything, and with those configurations paused. The decisions must be identical.

### Tests for User Story 7 ⚠️

- [X] T035 [P] [US7] Write ordering tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/composite_webhook_source_test.go`: namespaced webhooks come after cluster-level webhooks under `StaticFirst`, `StaticLast` and `ByName` (FR-029), and the output is identical to today when no namespaced configuration exists (SC-004; research R2)
- [X] T036 [P] [US7] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_guardrails_test.go`: a fixed request set gives identical decisions with and without team configurations, including approve-all and paused ones (SC-004, FR-037). Cover US7 scenarios 1 to 4: Pod Security `restricted` still rejects a privileged Pod (FR-032), a cluster-level rejection is not overridden by a team approval, a `system:masters` request is covered by a namespaced webhook, and `namespace-sync` label changes are still decided by platform policy

### Implementation for User Story 7

- [X] T037 [US7] Place namespaced webhooks last in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/composite_webhook_source.go`, after `mergeAccessors` and regardless of `staticOrder`, so `ByName` sorting cannot interleave them (FR-029, FR-032; research R2). Makes T035 pass
- [X] T038 [US7] Wire the ordering in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/plugin.go`, so cluster-level mutating webhooks and mutating admission policies run before namespaced mutating webhooks (FR-029)

**Checkpoint**: US7 holds. Guardrail decisions are identical with namespaced configurations present.

---

## Phase 6: User Story 3 - Team calls a hosted policy service with a shared bearer credential (Priority: P2)

**Goal**: A namespaced webhook reaches an `https://` or in-cluster endpoint and sends a shared Secret value as a bearer token. Rotation takes effect within 5 minutes, and the value is never readable.

**Independent Test**: Create a Secret in `platform-policy` holding a test token and a configuration that references it. Calls succeed. Change the Secret, wait 5 minutes, and calls with the new value succeed and calls with the old one fail. The value does not appear in any object a team can read.

### Tests for User Story 3 ⚠️

- [X] T039 [P] [US3] Write `staging/src/k8s.io/apiserver/pkg/util/webhook/secretref_test.go`: the cache is keyed by `(namespace, name, key)` (data-model.md Secret value cache), an entry expires after 5 minutes (FR-025), a rotated value is in use within 5 minutes (SC-008), an in-flight call keeps the value it started with, and a missing key returns an error naming the Secret and key, never the value. Use an injected clock. Cite data-model.md for `NamespacedSecretKeyRef.namespace`, `NamespacedSecretKeyRef.name`, `NamespacedSecretKeyRef.key`
- [X] T040 [P] [US3] Write `staging/src/k8s.io/apiserver/pkg/util/webhook/client_test.go` cases, using an `httptest` TLS server: `Authorization: Bearer <value>` is set on every call (FR-022), a redirect is followed up to 3 times (FR-027), a fourth redirect fails with an error naming the limit, the bearer is kept on a cross-host redirect (research R6), and `caBundle` omitted uses the trusted roots (FR-006). Cite data-model.md for `NamespacedWebhookClientConfig.authSecretRef`, `NamespacedWebhookClientConfig.caBundle`
- [X] T041 [P] [US3] Write the write-time authorization test in `pkg/registry/admissionregistration/secretref/authz_test.go`: a submitter without `get` on the referenced Secret is refused with an error naming the Secret and saying the submitter lacks read access; a submitter with `get` is allowed; a missing `namespace` defaults to the configuration's namespace (FR-023, FR-024). Cite data-model.md for `NamespacedSecretKeyRef.namespace`
- [ ] T042 [P] [US3] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_secretref_test.go` for US3 scenarios 1 to 5: the bearer reaches a test HTTPS endpoint that accepts only that token, a configuration referencing an unreadable Secret is refused at write time, a redirect to a regional endpoint is followed, and a missing bearer on an endpoint that needs one fails with the status and body. Rotation uses a test seam that overrides the 5-minute TTL (SC-008)

### Implementation for User Story 3

- [X] T043 [US3] Implement the Secret value cache in `staging/src/k8s.io/apiserver/pkg/util/webhook/secretref.go`: reads the referenced Secret with the apiserver's own client, lazily, keyed by `(namespace, name, key)`, 5-minute expiry, never placed in a `ClientConfig`, a `HookClient` cache key, an event, an audit annotation, status or an error (research R5). Makes T039 pass. (FR-025, FR-026)
- [X] T044 [US3] Implement the bearer round-tripper and the webhook HTTP client in `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go`: `rest.HTTPClientFor` plus a wrapper that reads the cached value on each request, a `CheckRedirect` capped at 3 with an error naming the limit, and `rest.RESTClientForConfigAndClient` for both `url` and `service` endpoints. Makes T040 pass. Cite data-model.md for `NamespacedWebhookClientConfig.url`, `NamespacedWebhookClientConfig.service`, `NamespacedWebhookClientConfig.caBundle` (FR-005, FR-006, FR-021, FR-022, FR-027; research R6)
- [X] T045 [US3] Build the namespaced webhook's client in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go` from the configuration's `clientConfig`, with `service` allowed in any namespace (FR-005). Depends on T044
- [X] T046 [US3] Implement the write-time check in `pkg/registry/admissionregistration/secretref/authz.go` (new package), using the request's user and the apiserver authorizer to require `get` on the referenced Secret on create, and on update when the reference changes. Refusal uses the contract's text: `Secret <namespace>/<name> is not readable by the submitter (no read access)`. Makes T041 pass. Depends on T041 (FR-024; research R4)
- [X] T047 [US3] Call the T046 check from both `storage.go` files, `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`, on create and update (FR-024). Depends on T046
- [ ] T048 [US3] Make the TTL in `secretref.go` overridable by tests (unexported variable or option) so T042 can assert rotation without a 5-minute wait. Depends on T043

**Checkpoint**: US3 works. Calls carry the bearer, rotation takes effect within the TTL, and the value never appears in readable objects.

---

## Phase 7: User Story 4 - Team mutates requests to inject defaults and labels (Priority: P2)

**Goal**: A namespaced mutating webhook runs after cluster-level mutators, is reinvoked under `IfNeeded`, can mutate Namespace objects, and leaves no patch body in audit.

**Independent Test**: A cluster-level mutating webhook sets `resources.requests.cpu` to `100m`. A team mutating configuration sets it to `250m`. A Pod with no resources is stored with `250m`. A team mutating configuration matching `namespaces` stamps `cost-center` on a covered Namespace, and the label is present afterwards.

### Tests for User Story 4 ⚠️

- [X] T049 [P] [US4] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_mutating_test.go` for US4 scenarios 1 to 4: the team value wins over the cluster-level value (FR-029), `reinvocationPolicy: IfNeeded` reinvokes the team webhook after a later mutator (FR-030), a `namespaces` rule mutates the Namespace object's labels (FR-018), and the audit record has the annotation and no patch body (FR-053)

### Implementation for User Story 4

- [X] T050 [US4] Wire the namespaced mutating source into `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/plugin.go`, so the reinvocation loop covers cluster-level and namespaced mutators alike (FR-030). Cite data-model.md for `NamespacedMutatingWebhook.reinvocationPolicy`
- [X] T051 [US4] Record the namespaced mutating call in the audit helper from T020, and ensure a returned patch is not copied into the audit event. The audit user stays the requester (FR-053). Makes T049's audit assertion pass

**Checkpoint**: US4 works. Team mutators run last, reinvocation applies, and audit has no patch.

---

## Phase 8: User Story 5 - Developer understands a rejection or a failed call (Priority: P2)

**Goal**: Every non-rejection failure names the configuration and webhook, carries the status code or connection error and the first 1 KiB of body, redacts the bearer, and emits events.

**Independent Test**: Point a webhook at a path that returns 404, then at one that returns a malformed AdmissionReview, then at one that refuses TLS. Each developer error names the config and webhook, and carries the status and body, or the TLS error. The same text appears in status, and `WebhookCallFailed` or `WebhookTimeout` events are emitted.

### Tests for User Story 5 ⚠️

- [X] T052 [P] [US5] Write `staging/src/k8s.io/apiserver/pkg/util/webhook/error_test.go`: non-success HTTP status with the first 1 KiB of body (FR-039), malformed AdmissionReview text, connection and TLS error text, timeout text `call timed out after <n>s`, redirect-limit text, and redaction of the exact bearer value as `[REDACTED]` (FR-040)
- [X] T053 [P] [US5] Write a unit test in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source_test.go` (or a new `namespaced_events_test.go` beside it) checking that a failed call emits `WebhookCallFailed` and a timeout emits `WebhookTimeout` on the configuration, using a fake recorder (FR-042)
- [ ] T054 [P] [US5] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_errors_test.go`: 404, malformed-body and TLS-refusal endpoints each produce the contract's error, the same text is in status, and an echoed bearer value is redacted in the error and status (SC-005, FR-040)

### Implementation for User Story 5

- [ ] T055 [US5] Implement the error formatting in `staging/src/k8s.io/apiserver/pkg/util/webhook/error.go` for every non-rejection case in the contract, with 1 KiB truncation and bearer redaction. Makes T052 pass. Depends on T043 (FR-039, FR-040)
- [ ] T056 [US5] Route all non-rejection call failures through `error.go` in `client.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go`, and map timeouts to the `WebhookTimeout` reason. Depends on T055
- [X] T057 [US5] Emit `WebhookCallFailed` and `WebhookTimeout` events on the configuration through a `client-go` `tools/record` event recorder built on the apiserver's external clientset. Put the recorder in `namespaced_source.go` and wire it from `SetExternalKubeInformerFactory` in `generic/webhook.go` (FR-042; research R9). Makes T053 pass
- [X] T058 [US5] Hand the last error text (redacted, same text as the developer error) to the status writer built in T065 as `lastError` (FR-041). Depends on T065

**Checkpoint**: US5 works. Failures are specific, redacted, and visible in status and events.

---

## Phase 9: User Story 6 - Team on-call unblocks deploys during a webhook outage (Priority: P2)

**Goal**: A team admin pauses one namespaced configuration for at most 30 minutes. While paused, that configuration's own webhooks are skipped. Cluster-level decisions still apply, and the pause expires on its own.

**Independent Test**: A configuration whose webhook times out blocks a covered request. Set the pause for 15 minutes. The request now succeeds, the pause shows in status and metrics. After expiry the webhook is called again. A cluster-level rejection still applies during the pause.

### Tests for User Story 6 ⚠️

- [X] T059 [P] [US6] Add pause-validation cases to `pkg/apis/admissionregistration/validation/namespaced_validation_test.go`: a malformed RFC 3339 value is refused (edge case), a value more than 30 minutes after the write is refused with the 30-minute maximum, a past value is accepted, and validation runs only when the value changes (FR-033; research R7). Cite data-model.md for `NamespacedValidatingWebhookConfiguration.metadata.annotations["admission.k8s.io/paused-until"]`
- [X] T060 [P] [US6] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_pause_test.go` for US6 scenarios 1 to 4 and the expiry case: a paused configuration's webhooks are not called, a cluster-level rejection still applies (FR-037), an expired pause calls the webhook again without any write (FR-035)

### Implementation for User Story 6

- [X] T061 [US6] Add the pause-annotation rules to `ValidateNamespacedValidatingWebhookConfiguration` and `ValidateNamespacedMutatingWebhookConfiguration` in `pkg/apis/admissionregistration/validation/validation.go`, checked on create and on change only, with the 30-minute maximum in the error. Makes T059 pass. Depends on T009 (FR-033)
- [X] T062 [US6] In `ShouldCallHook` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` and in `namespaced_source.go`, skip only the paused configuration's own webhooks while the annotation time is in the future, read on each request, with no write needed when the pause expires (FR-034, FR-035, FR-037; research R7). Cite data-model.md for the annotation field above
- [X] T063 [US6] Set the paused-configurations gauge from `namespaced_source.go` on pause start and end (FR-036, FR-051). Depends on T019

**Checkpoint**: US6 works. Pause scope is limited to the paused configuration, and cluster-level guardrails still decide.

---

## Phase 10: User Story 8 - Team on-call can see what covers their namespaces (Priority: P3)

**Goal**: Users with `view` can list and read namespaced configurations and their status, including covered namespace count, last call time, last error, pause state and the `TeamLabelMissing` condition.

**Independent Test**: With a `view` user in a covered namespace, list the configurations and read one. Status shows the covered count, last call time and last error. A user without `view` in that namespace is refused.

### Tests for User Story 8 ⚠️

- [ ] T064 [P] [US8] Write the integration test `test/integration/apiserver/admissionwebhook/namespaced_status_test.go` for US8 scenarios 1 to 3: a `view` user lists and reads the configuration and its status (FR-044), a `Team`-scoped configuration covering 14 namespaces reports a count of 14 (FR-041), and a successful call sets `lastCallTime` and leaves `lastError` empty. Also refuse a user without `view`

### Implementation for User Story 8

- [X] T065 [US8] Implement the coalescing status writer in a new file `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_status.go`. Writes on a change to `lastError`, on pause start or end, and at most every 30 seconds per configuration. Writes `coveredNamespaces`, `lastCallTime`, `lastError`, `paused` and `conditions` (`TeamLabelMissing`). Cite data-model.md for `NamespacedWebhookConfigurationStatus.coveredNamespaces`, `NamespacedWebhookConfigurationStatus.lastCallTime`, `NamespacedWebhookConfigurationStatus.lastError`, `NamespacedWebhookConfigurationStatus.paused`, `NamespacedWebhookConfigurationStatus.conditions` (FR-036, FR-041, FR-015; research R9)
- [X] T066 [US8] Add the status REST to `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go`, so the status subresource is readable with `view` and writable only by the apiserver (FR-044; contract RBAC table). Depends on T015
- [X] T067 [P] [US8] Add the status REST to `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`, mirroring T066
- [X] T068 [US8] Connect the status writer from T065 to the call path in `namespaced_source.go` and `webhook.go`, so the coverage count, last call time and last error are updated after each call. Depends on T065, T034

**Checkpoint**: US8 works. Read-only users see what covers their namespaces.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Launch-blocking checks and repository verification.

- [X] T069 [P] Write the gate-off integration test `test/integration/apiserver/admissionwebhook/namespaced_gate_test.go`: with the gate off the kinds are not served, stored configurations are not called, and they are not deleted. After a restart with the gate on they are called again (FR-047, FR-049, FR-050)
- [X] T070 [P] Write the secret-leak test `test/integration/apiserver/admissionwebhook/namespaced_secret_leak_test.go`: the bearer value is absent from every readable configuration and status, every event, every audit record and every error message (FR-026, SC-007)
- [ ] T071 [P] Write the observability test `test/integration/apiserver/admissionwebhook/namespaced_observability_test.go`: the duration and rejection metrics carry the required labels, the paused gauge is set, and each call adds one audit annotation with the contract's key and value (FR-051, FR-052)
- [X] T072 [P] Write the e2e test `test/e2e/apimachinery/namespaced_webhook.go` covering user stories 1 to 6 against a real cluster with the gate on (plan.md Testing)
- [X] T073 [P] Write the latency benchmark `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source_bench_test.go` for requests in namespaces with no namespaced configuration. Target is under 1 ms at p99 (SC-003; research R3)
- [X] T074 Run `make update` a final time and confirm no generated file differs from what is committed (AGENTS.md). Do not hand-edit generated files
- [ ] T075 Run `make verify`. Confirm the license header on every new `.go` file from `hack/boilerplate/boilerplate.go.txt`, that `go.mod` and `go.work` are unchanged, and that no `staging/` package imports `k8s.io/kubernetes`
- [X] T076 Run `make test WHAT=<package> GOFLAGS=-v` for each changed unit package, and `make test-integration WHAT=./test/integration/apiserver/admissionwebhook` for the integration tests
- [ ] T077 Walk through `quickstart.md` scenarios S1 to S7 and the gate-off check on a local cluster with the gate on, and record the result in the PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **User Stories (Phases 3 to 10)**: Each depends on Foundational. Phase order follows spec priority: P1 (US1, US2, US7), then P2 (US3, US4, US5, US6), then P3 (US8)
- **Polish (Phase 11)**: Depends on the user stories it verifies

### Cross-Story Dependencies

- **US1** is the MVP. It needs only Foundational.
- **US2** builds on the US1 index (T023), so it follows US1.
- **US7** changes ordering in the composite source. It is independent of US1 and US2 in code, but its integration test needs covered configurations, so it runs after US2.
- **US3** needs the Foundational client and the call path from US1. The Secret cache (T043) is independent of coverage.
- **US4** needs US7's ordering (T037, T038) to assert that team mutators run last.
- **US5** needs the call-failure path from US1 and the Secret redaction from US3 (T043).
- **US6** needs the call path from US1 and the status fields from US8 for `paused`. Its metric (T063) only needs T019.
- **US8** needs the coverage count from US2 (T034) and the call path (T068).

### Within Each Story

- Tests are written first and should fail before the implementation tasks in that phase.
- Field validation before registry strategy. Registry strategy before storage.
- Index and source before call path. Call path before status and events.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T021 namespace-scope coverage table test in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source_test.go"
Task: "T022 integration test in test/integration/apiserver/admissionwebhook/namespaced_validating_test.go"
```

## Parallel Example: Foundational

```bash
Task: "T004 internal mirror types in pkg/apis/admissionregistration/types.go"
Task: "T005 register both kinds in the three register.go files"
Task: "T008 field-validation tests in pkg/apis/admissionregistration/validation/namespaced_validation_test.go"
Task: "T019 metrics in staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go"
Task: "T020 audit helper in staging/src/k8s.io/apiserver/pkg/admission/audit.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup)
2. Complete Phase 2 (Foundational). This is the largest block, and it is required by every story
3. Complete Phase 3 (US1)
4. **Stop and validate**: a namespace-scoped webhook is called, rejects with the prefixed message, and leaves uncovered namespaces alone

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: namespace-scoped validation (MVP)
3. US2: team-scoped coverage
4. US7: guardrail ordering and decision equivalence. Required before any mutation ships
5. US3, US4, US5, US6: credential, mutation, error text, pause
6. US8: status and visibility
7. Polish: launch-blocking checks (gate off, secret leak, guardrails), then `make verify`

---

## Notes

- Constraint pass: every constrained field in data-model.md is cited by at least one implementing task (T003, T007, T008, T009, T043 to T047, T059, T061, T065)
- Tests are included per plan.md. They are not a separate TDD gate
- kubectl (`create nvwc|nmwc`, `admission pause`) is out of scope for this feature per research R14
- Commit after each task or logical group. Do not put `@mentions` or `fixes #` in commit messages

---

## Generation Notes

Decisions taken during task generation, without a clarification round:

1. **Tests included.** plan.md names tests for every functional group and AGENTS.md asks for relevant tests, so test tasks are in each phase. They are not marked optional.
2. **Story order.** P1 stories (US1, US2, US7) come first, then P2 (US3 to US6), then P3 (US8), per the priority labels in spec.md. US7 is ordered after US2 because its integration test needs covered configurations.
3. **Shared pieces in Foundational.** The plugin source skeleton, informers, metrics and audit helper are in Phase 2 because every story uses them. The per-story behaviour is in each story's phase.
4. **New files not named in plan.md.** `pkg/registry/admissionregistration/secretref/authz.go` (shared write-time Secret check, used by both storage packages), `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_status.go` (status writer), and integration and e2e file names. Each is a single-word package or a file beside its existing peers.
5. **Open review items kept as planned.** The 63-character audit-key refusal (research R11) and bearer forwarding on cross-host redirects (research R6) are implemented as the plan states. Both remain for SIG Auth review, as plan.md's Risks section says.
6. **Gate release number** (T001) is left to confirm on the release branch (research R12).
