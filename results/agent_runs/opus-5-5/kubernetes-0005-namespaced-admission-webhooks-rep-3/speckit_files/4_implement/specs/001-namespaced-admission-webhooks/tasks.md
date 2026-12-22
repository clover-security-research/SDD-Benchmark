---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec defines an Independent Test per story and a security test suite (SC-007), quickstart.md names the integration subtests (`TestNamespacedWebhook/<US#>-<scenario#>`, `TestNamespacedWebhookSecurity/SC007-<a..f>`), research R23 fixes the test strategy, and AGENTS.md requires relevant tests. Tests target behaviour and security properties, not coverage padding.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names exact file paths

## Conventions used in this task list

- All paths are relative to the repository root. `APISERVER_WH` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`. `NS_PLUGIN` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced`.
- **Field citations** take the form `data-model.md Entity.field`, where `Entity` is the type named in the data-model.md section heading: §1 `NamespacedValidatingWebhookConfiguration`, §2 `NamespacedMutatingWebhookConfiguration`, §3 `NamespacedValidatingWebhook` (the same rules apply to `NamespacedMutatingWebhook`), §4 `NamespacedWebhookClientConfig` and `WebhookSecretKeyReference`, §5 `NamespacedWebhookConfigurationStatus` and `NamespacedWebhookStatus`, §7 `SharedWebhookCredential` (the three Secret markers), §8 `Pause`, §10 `NamespacedWebhookAdmissionConfiguration`, §11 `FixedLimits`. The constraint text lives in data-model.md; tasks only add task-specific narrowing.
- Error texts are fixed by contracts/api-types.md (“Validation error contract”), contracts/plugin-config.md (“Startup validation errors”) and contracts/runtime-behavior.md §3. Use them verbatim.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`. Never hand-edit `zz_generated.*`, `generated.pb.go`, clientsets, listers, informers, applyconfigurations or openapi output: run `make update`. Never import `k8s.io/kubernetes` from `staging/`. Never run `go mod tidy`.
- Feature gate version: use the minor of `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go` at merge time (research R4), not a hard-coded `1.39`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, package skeletons and fixtures that everything else builds on

- [X] T001 Add the `NamespacedAdmissionWebhooks` feature gate (alpha, default off, versioned spec at the current `DefaultKubeBinaryVersion` minor per research R4) to `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, and add the matching entry to `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (regenerate it with `hack/update-featuregates.sh` if that script exists in this checkout, otherwise edit by hand in sorted order)
- [X] T002 [P] Create the `namespaced` package skeleton with `doc.go` (package comment explaining it hosts the `NamespacedAdmissionWebhook` plugin) in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/doc.go`
- [X] T003 [P] Add the example plugin configuration from contracts/plugin-config.md (with `teamLabelKey: team`) as `hack/testdata/namespaced-webhook-admission.yaml`, wrapped in an `AdmissionConfiguration` as shown in the contract

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Dispatcher refactor, API types, storage, plugin config, plugin skeleton and the destination-guarded HTTP client. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Dispatcher refactor (PR 1 in plan.md, no behaviour change)

- [X] T004 Add `HookMatcher` (replaces direct calls to `ShouldCallHook`) and `DispatchPolicy` interfaces (pre-call check, `ValidatePatchedObject(ctx, hook, attr, before, after)` post-patch guard, error decoration, audit annotation key prefix, per-phase deadline, reinvocation-state key) to `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/interfaces.go`, with a no-op default `DispatchPolicy` that reproduces today's behaviour exactly (research R1, R11)
- [X] T005 Refactor `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go` to take a `generic.HookMatcher` and optional `generic.DispatchPolicy`; route the reinvocation-state key and the `webhookAnnotator` key prefix through the policy; keep the existing cluster-level plugin wired to the no-op policy (depends on T004)
- [X] T006 [P] Refactor `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go` the same way (depends on T004)
- [X] T007 Wire the cluster-level plugins to the new constructors in `APISERVER_WH/mutating/plugin.go`, `APISERVER_WH/validating/plugin.go` and `APISERVER_WH/generic/webhook.go`, then run `make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...` and `make test-integration WHAT=./test/integration/apiserver/admissionwebhook`; all existing tests must pass unchanged (depends on T005, T006)

### API types and generated code (PR 2)

- [X] T008 Add versioned types `NamespacedValidatingWebhookConfiguration[List]`, `NamespacedMutatingWebhookConfiguration[List]`, `NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookScope`, `NamespacedWebhookClientConfig`, `NamespacedServiceReference`, `WebhookSecretKeyReference`, `NamespacedWebhookConfigurationStatus`, `WebhookAuthor`, `NamespacedWebhookStatus`, `WebhookSkipNotice`, `WebhookSkipReason` exactly as in contracts/api-types.md to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, with `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced`, list-type/map-key/patch tags, `+optional`/`+required` markers and no `namespaceSelector` field (data-model.md `NamespacedValidatingWebhook.namespaceSelector`, research R21); list-map semantics per data-model.md `NamespacedValidatingWebhookConfiguration.webhooks`, `NamespacedWebhookConfigurationStatus.webhooks`, `NamespacedWebhookConfigurationStatus.conditions`
- [X] T009 [P] Add `well_known_annotations.go` with `PausedUntilAnnotation`, `SharedWebhookCredentialLabel`, `WebhookCredentialConsumersAnnotation`, `WebhookCredentialHostsAnnotation` (values from contracts/api-types.md “Well-known keys”) in `staging/src/k8s.io/api/admissionregistration/v1alpha1/well_known_annotations.go`
- [X] T010 Register the four new kinds in `addKnownTypes` in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` (depends on T008)
- [X] T011 [P] Add internal mirror types to `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go` (depends on T008)
- [X] T012 Add defaulting funcs to `pkg/apis/admissionregistration/v1alpha1/defaults.go` for data-model.md `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhook.matchPolicy`, `NamespacedValidatingWebhook.objectSelector`, `NamespacedMutatingWebhook.reinvocationPolicy`, and `NamespacedServiceReference.port` (data-model.md `NamespacedWebhookClientConfig.service`); namespace defaults for `NamespacedWebhookClientConfig.service` and `WebhookSecretKeyReference.namespace` are applied by the registry strategy (T018) because defaulters have no request namespace (depends on T011)
- [X] T013 [P] Add fuzz funcs for the new types (respecting the defaults from T012, valid enum values, map-list unique names) in `pkg/apis/admissionregistration/fuzzer/fuzzer.go` (depends on T011)
- [X] T014 Run `make update` to generate deepcopy, conversion, defaults registration, protobuf, openapi, applyconfigurations, typed clientsets, listers, informers and `staging/src/k8s.io/api/testdata/HEAD/admissionregistration.k8s.io.v1alpha1.Namespaced*` round-trip fixtures; commit generated output unmodified (depends on T010–T013)

### Static validation (state-free rules)

- [X] T015 Add `ValidateNamespacedValidatingWebhookConfiguration[Update]` and `ValidateNamespacedMutatingWebhookConfiguration[Update]` to `pkg/apis/admissionregistration/validation/validation.go`, reusing the cluster-level helpers for rules, match conditions and selectors. Cover data-model.md `NamespacedValidatingWebhookConfiguration.metadata`, `NamespacedValidatingWebhookConfiguration.webhooks` (≤ 10 from data-model.md `FixedLimits` “Webhooks per config”), `NamespacedValidatingWebhook.name`, `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.rules`, `NamespacedValidatingWebhook.matchPolicy`, `NamespacedValidatingWebhook.objectSelector`, `NamespacedValidatingWebhook.matchConditions`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhook.sideEffects`, `NamespacedValidatingWebhook.admissionReviewVersions`, `NamespacedMutatingWebhook.reinvocationPolicy`, `NamespacedWebhookClientConfig.url` (including write-time rejection of IP literals in the built-in deny set from contracts/plugin-config.md), `NamespacedWebhookClientConfig.service`, `NamespacedWebhookClientConfig.caBundle`, `WebhookSecretKeyReference.name`, `WebhookSecretKeyReference.key`; plus “exactly one of url or service”. Error strings per contracts/api-types.md (depends on T014)
- [X] T016 Add unit tests for T015 in `pkg/apis/admissionregistration/validation/validation_test.go`, one table row per error in the contracts/api-types.md validation error contract that is state-free (11 webhooks, timeout 31, `http://` URL, both url and service, URL with userinfo/fragment/query, `169.254.169.254` literal, `sideEffects: Some`, missing `v1` review version) plus valid min/max cases (depends on T015)

### Registry, storage and serving (FR-004, FR-005, FR-006)

- [X] T017 [P] Create `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/{doc.go,strategy.go}`: namespaced strategy; `PrepareForCreate`/`PrepareForUpdate` clear incoming status, bump `generation` on spec change, set data-model.md `NamespacedWebhookConfigurationStatus.lastSpecAuthor` from `genericapirequest.UserFrom(ctx)` on create and on spec change only (research R7, data-model.md §9 lifecycle); `Validate`/`ValidateUpdate` call T015; status strategy copies spec, metadata and `lastSpecAuthor` from the old object (depends on T015)
- [X] T018 Default data-model.md `NamespacedWebhookClientConfig.service` namespace and `WebhookSecretKeyReference.namespace` to the config namespace in `PrepareForCreate`/`PrepareForUpdate` of `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` (depends on T017)
- [X] T019 [P] Create `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/{doc.go,strategy.go}` mirroring T017–T018 for the mutating kind (depends on T015)
- [X] T020 [P] Create `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` (REST + StatusREST, short name `nvwc`, table convertor from `pkg/printers`) (depends on T017)
- [X] T021 [P] Create `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go` (short name `nmwc`) (depends on T019)
- [X] T022 Install both storages in `v1alpha1Storage` in `pkg/registry/admissionregistration/rest/storage_apiserver.go` only when the resource is enabled and `NamespacedAdmissionWebhooks` is on (research R3); check whether `pkg/kubeapiserver/default_storage_factory_builder.go` needs the new alpha resources listed and add them only if required (depends on T020, T021)
- [X] T023 [P] Add strategy tests in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy_test.go` and `.../namespacedmutatingwebhookconfiguration/strategy_test.go`: user-supplied status and `lastSpecAuthor` are discarded; `lastSpecAuthor` changes on spec update but not on metadata-only update; status update cannot change spec or `lastSpecAuthor` (depends on T017, T019)
- [X] T024 [P] Add storage tests in `pkg/registry/admissionregistration/namespaced{validating,mutating}webhookconfiguration/storage/storage_test.go` (create/get/list/update/delete, status subresource, short names) (depends on T020, T021)
- [X] T025 [P] Add storage round-trip entries for both resources to `test/integration/etcd/data.go` (depends on T022)
- [X] T026 Add server-side table printing (columns NAME, WEBHOOKS, SCOPE, PAUSED-UNTIL, AGE; SCOPE = `Team`/`Mixed`/`Namespace` per contracts/kubectl.md; PAUSED-UNTIL from data-model.md `Pause.paused-until`) and printer tests in `pkg/printers/internalversion/printers.go` and `pkg/printers/internalversion/printers_test.go` (depends on T014)

### Plugin configuration API (FR-033)

- [X] T027 [P] Create internal config types in `NS_PLUGIN/config/apis/namespacedwebhookadmission/{doc.go,types.go,register.go}` and versioned types with defaults in `NS_PLUGIN/config/apis/namespacedwebhookadmission/v1alpha1/{doc.go,types.go,defaults.go,register.go}` (`apiserver.config.k8s.io/v1alpha1`, kind `NamespacedWebhookAdmissionConfiguration`), with fields and defaults per data-model.md `NamespacedWebhookAdmissionConfiguration.teamLabelKey`, `.excludedNamespaces` (setting it replaces, never merges, the default list), `.maxConfigurationsPerNamespace`, `.reservedNamespaceKeys`, `.deniedDestinationCIDRs`, `.allowedDestinationCIDRs`, `.podCIDRs`; modelled on `APISERVER_WH/config/apis/webhookadmission`
- [X] T028 Run `make update` to generate deepcopy/conversion/defaults for the config API (depends on T027)
- [X] T029 Implement `LoadConfig(io.Reader)` and `ValidateConfig` in `NS_PLUGIN/config/config.go` with the startup errors from contracts/plugin-config.md (invalid `teamLabelKey`, unparsable CIDR, allowed CIDR not inside any denied CIDR, `maxConfigurationsPerNamespace` outside 1..100), and table tests in `NS_PLUGIN/config/config_test.go` (depends on T028)

### Plugin skeleton and kube-apiserver wiring

- [X] T030 Create `NS_PLUGIN/plugin.go`: `PluginName = "NamespacedAdmissionWebhook"`, `Register(plugins)`, `Plugin` implementing `admission.MutationInterface` and `admission.ValidationInterface` plus the initializer interfaces it needs (`WantsExternalKubeInformerFactory`, `WantsExternalKubeClientSet`, authorizer, feature gates, `WantsServiceResolver`, `WantsAuthenticationInfoResolverWrapper`); `Admit`/`Validate` return immediately when the gate is off (FR-004); `ValidateInitialization` fails if required dependencies are missing (depends on T029, T007)
- [X] T031 Register the plugin in `pkg/kubeapiserver/options/plugins.go`: add to `AllOrderedPlugins` directly after `validatingwebhook.PluginName` and before `resourcequota.PluginName`, add to `RegisterAllAdmissionPlugins` and to the default-on set (research R2) (depends on T030)
- [X] T032 Fail kube-apiserver startup with `admission plugin "NamespacedAdmissionWebhook" must be enabled when feature gate NamespacedAdmissionWebhooks is enabled` in `pkg/kubeapiserver/options/admission.go` options validation, with a test in `pkg/kubeapiserver/options/admission_test.go` (depends on T031)
- [X] T033 Update the expected plugin order/default lists in `pkg/kubeapiserver/options/plugins_test.go` (depends on T031)

### Destination guard and HTTP client (FR-021 transport side, FR-022, FR-023; applies to every call)

- [X] T034 [P] Implement `NS_PLUGIN/destination.go`: deny-set builder (built-in ranges from contracts/plugin-config.md; service CIDRs from flag and `ServiceCIDR` objects; pod CIDRs from data-model.md `NamespacedWebhookAdmissionConfiguration.podCIDRs` or `Node.spec.podCIDRs`; advertise address and `default/kubernetes` EndpointSlice addresses; data-model.md `NamespacedWebhookAdmissionConfiguration.deniedDestinationCIDRs`), `allowedDestinationCIDRs` that may only override operator-denied ranges (data-model.md `NamespacedWebhookAdmissionConfiguration.allowedDestinationCIDRs`), IPv4-mapped IPv6 normalization, and a test-only hook to relax built-in loopback denial for integration tests (research R13, R23) (depends on T029)
- [X] T035 [P] Add kube-apiserver-specific inputs (service CIDRs, advertise address) to the plugin initializer in `pkg/kubeapiserver/admission/initializer.go` and `pkg/kubeapiserver/admission/config.go` through a new `WantsNamespacedWebhookNetworkInfo` interface declared in `NS_PLUGIN/plugin.go` (depends on T030)
- [X] T036 Implement `NS_PLUGIN/client.go`: per-hook `http.Client` factory with `Proxy: nil`, a `DialContext` that resolves the host, rejects any denied IP and dials the checked IP literal through the egress dialer (SNI/Host keep the hostname), service-form resolution through `ServiceResolver` with the resolved IP pinned for the first hop, `CheckRedirect` limited per data-model.md `FixedLimits` “Redirect hops” with HTTPS-only hops each going through the same dial guard; errors map to the `DestinationNotAllowed` category without naming which internal range matched (contracts/runtime-behavior.md §3) (depends on T034)
- [X] T037 Add unit tests in `NS_PLUGIN/destination_test.go` and `NS_PLUGIN/client_test.go`: each built-in range, IPv4-mapped IPv6, DNS name resolving to `127.0.0.1`, rebinding between two resolutions, 4th redirect refused, `http://` redirect refused, redirect to a denied IP refused, `HTTPS_PROXY` env ignored, operator allow carving a hole only in operator-denied ranges (depends on T036)

### Shared error, metrics and audit plumbing

- [X] T038 [P] Implement `NS_PLUGIN/errors.go`: hook identity `<ns>/<config>/<webhook>`, deny formatting (FR-028) and failure formatting `<identity>: <Category>: [HTTP <code>: ]<detail>` with the nine categories (contracts/runtime-behavior.md §3), body excerpt per data-model.md `FixedLimits` “Response body excerpt”, and a redactor that replaces the raw token and `Bearer <token>` with `[REDACTED]` before truncation (research R15); the result must fit data-model.md `NamespacedWebhookStatus.lastError`
- [X] T039 [P] Add the five ALPHA metrics from contracts/runtime-behavior.md §6 (labels exactly as listed, no namespace/config/webhook/host labels) with observe helpers in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`, and tests in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics_test.go`
- [X] T040 Add unit tests for formatting, excerpt and redaction (token split across the 1 KiB boundary, token echoed in TLS/connection error text) in `NS_PLUGIN/errors_test.go` (depends on T038)

### Integration test harness

- [X] T041 Create `test/integration/apiserver/admissionwebhook/namespaced_helpers_test.go`: start a test apiserver with the gate on, `admissionregistration.k8s.io/v1alpha1` enabled and a plugin config allowing `127.0.0.1` through the test-only hook; local TLS webhook server using `APISERVER_WH/testcerts` with a recorder of calls/headers and programmable responses; helpers to create namespaces with team labels, bind `admin`/`edit`/`view`, and build clients impersonating users; top-level `TestNamespacedWebhook` and `TestNamespacedWebhookSecurity` stubs in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go` and `test/integration/apiserver/admissionwebhook/namespaced_webhook_security_test.go` (depends on T022, T031)

**Checkpoint**: API served behind the gate, plugin registered (no-op), dispatchers refactored with no regressions, guarded client ready. User stories can begin.

---

## Phase 3: User Story 1 - Team registers a validating webhook for its namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace `admin` creates an `nvwc` in their namespace; every matching create/update there is checked by the team's service, whoever sends it; cluster-level admission is unaffected.

**Independent Test**: As a user with only `admin` in `payments-prod`, create an `nvwc` rejecting Pods without a `team` label. Such a Pod is rejected in `payments-prod` with a message starting `payments-prod/<config>/<webhook>:`, admitted in `other-ns` (no webhook call), and a Pod rejected by a cluster VAP is still rejected. `edit`/`view` users cannot write configs; `view` can read them.

### Tests for User Story 1

> Write these first; they must fail before implementation.

- [X] T042 [P] [US1] Unit tests for Namespace-scope coverage, excluded namespaces, deterministic ordering and the 20-hook cap in `NS_PLUGIN/index_test.go`
- [X] T043 [P] [US1] Unit tests for FR-013(a) (all eight admission configuration kinds never reach namespaced hooks) in `NS_PLUGIN/exemptions_test.go`
- [X] T044 [P] [US1] Unit tests for the per-phase budget (call timeout = min(timeoutSeconds, remaining); calls that cannot start in budget become `Timeout` under their own failurePolicy) in `NS_PLUGIN/budget_test.go`
- [X] T045 [P] [US1] Update RBAC expectations: regenerate/verify `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml` assertions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go` so `view` gets read on both resources and `/status`, `admin` gets write, `edit` gets no write, nobody gets status write
- [X] T046 [US1] Integration subtests `US1-1`…`US1-5` (quickstart rows 1–5: create as `admin` without cluster permissions and `status.lastSpecAuthor.username == alice`; deny from developer, service account and controller identity with prefix `payments-prod/<cfg>/<wh>:`; no call for `other-ns`; cluster VAP + namespaced hook both consulted and namespaced result cannot override cluster denial; `edit`/`view` forbidden to write, `view` can read status) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`

### Implementation for User Story 1

- [X] T047 [P] [US1] Add RBAC rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (`system:aggregate-to-view`: get/list/watch on both resources and `/status`; `system:aggregate-to-admin`: create/update/patch/delete/deletecollection on both resources; research R19) and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml` via `make update`
- [X] T048 [P] [US1] Implement `NS_PLUGIN/accessor.go`: `generic.WebhookAccessor` adapters for `NamespacedValidatingWebhook`/`NamespacedMutatingWebhook` with UID/identity `<ns>/<config>/<webhook>`, `GetNamespaceSelector()` returning everything (data-model.md `NamespacedValidatingWebhook.namespaceSelector`, research R21), and REST client construction through `client.go` (T036)
- [X] T049 [US1] Implement `NS_PLUGIN/index.go`: shared informers on both kinds (loopback informer factory), immutable snapshot keyed by config namespace with entries pre-sorted by (config namespace, config name, webhook index); coverage for request namespace `N` = hooks of configs in `N` for Namespace scope (Team scope added in US3); excluded namespaces from data-model.md `NamespacedWebhookAdmissionConfiguration.excludedNamespaces` short-circuit to none; fast path is two map lookups (SC-006); cap per data-model.md `FixedLimits` “Namespaced hooks evaluated per type per request”, returning skipped hooks to the caller (depends on T048)
- [X] T050 [P] [US1] Implement `NS_PLUGIN/exemptions.go` with FR-013(a): `rules.IsExemptAdmissionConfigurationResource(attr)` plus the two namespaced kinds checked only here (do not extend the cluster exemption; research R10); add the `IsNamespacedWebhookConfigurationResource` helper in `APISERVER_WH/predicates/rules/rules.go`
- [X] T051 [P] [US1] Implement `NS_PLUGIN/budget.go`: per-phase deadline per data-model.md `FixedLimits` “Total namespaced time per phase per request”, exposed through the `DispatchPolicy` deadline hook (FR-017)
- [X] T052 [US1] Implement the validating path in `NS_PLUGIN/plugin.go` `Validate`: exemptions → coverage → cap → `validating` dispatcher with a namespaced `HookMatcher` (rules, object selector, match conditions, dry-run/side-effects rules unchanged) and a `DispatchPolicy` that applies the budget and the identity-prefixed deny/failure formatting from `errors.go`; record duration/rejection/fail-open metrics (T039) (depends on T049, T050, T051)
- [X] T053 [US1] Implement the write-time configuration guard entry point in `NS_PLUGIN/guard.go`, called from `Validate` on CREATE/UPDATE of `nvwc`/`nmwc`: per-namespace config count per data-model.md `NamespacedWebhookAdmissionConfiguration.maxConfigurationsPerNamespace` using a live LIST, and same-namespace-only `service` (data-model.md `NamespacedWebhookClientConfig.service`; the same-team extension comes in US3) with the contracts/api-types.md error texts; add tests in `NS_PLUGIN/guard_test.go` (depends on T052)
- [X] T054 [US1] Add `kubectl create namespacedvalidatingwebhookconfiguration` (alias `nvwc`) with flags from contracts/kubectl.md (`--url | --service`, repeatable `--rule`, `--webhook-name` default `NAME.webhook.local`, `--scope`, `--failure-policy`, `--timeout`, `--side-effects`, `--ca-bundle-file`, `--dry-run`, `-o`; `--auth-secret` is added in US6) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go`, register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, and add flag parsing tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration_test.go`

**Checkpoint**: Quickstart rows 1–5 pass. MVP is shippable.

---

## Phase 4: User Story 2 - Developer understands why a request failed (Priority: P1)

**Goal**: Denials and call failures name `<ns>/<config>/<webhook>`, the failure category, HTTP status and a redacted body excerpt; the config's status and `describe` show last call/error.

**Independent Test**: Point a webhook at an endpoint returning 401 `token expired`. A matching request fails with `<ns>/<cfg>/<wh>: HTTPStatus: HTTP 401: token expired`; `kubectl describe nvwc` shows the same Last Error and a Last Call time within ~10 s.

### Tests for User Story 2

- [X] T055 [P] [US2] Unit tests for the status recorder (aggregation, ≥ 10 s flush per config, conflict retry, newest-timestamp merge across apiservers, pruning of removed webhooks, `observedGeneration`) and event rate limiting (1 per (config, reason) per minute) in `NS_PLUGIN/status_test.go`
- [X] T056 [P] [US2] Describer tests (never prints Secret values; shows Last Spec Author, Covered Namespaces, Paused Until, Conditions, per-webhook Last Call/Last Error/Skipped) in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`
- [X] T057 [US2] Integration subtests `US2-1`…`US2-3` (quickstart row 6 plus: deny message prefix; non-2xx, malformed JSON, TLS failure, connection refused each produce the right category; `view` user reads `lastCallTime`/`lastError`) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`

### Implementation for User Story 2

- [X] T058 [US2] Implement `NS_PLUGIN/status.go`: async status recorder (one per apiserver) writing via `UpdateStatus` on the loopback client, filling data-model.md `NamespacedWebhookConfigurationStatus.observedGeneration`, `NamespacedWebhookConfigurationStatus.webhooks`, `NamespacedWebhookStatus.name`, `NamespacedWebhookStatus.lastCallTime`, `NamespacedWebhookStatus.lastErrorTime`, `NamespacedWebhookStatus.lastError`, `NamespacedWebhookStatus.skipped` (reasons `Limit` and `Budget` here; `AuthorCannotRead` in US4) and `NamespacedWebhookConfigurationStatus.conditions` (`WebhooksSkipped`), flushed per data-model.md `FixedLimits` “Status flush interval per config”; events through `k8s.io/client-go/tools/events` with reasons `WebhookCallFailed`, `WebhookTimeout`, `TooManyWebhooks` (contracts/runtime-behavior.md §5)
- [X] T059 [US2] Feed every call result, failure category and cap/budget skip from the `DispatchPolicy` into the recorder in `NS_PLUGIN/plugin.go`; make sure the client-facing error, status `lastError`, event message and audit value all use the single redacted text from `errors.go` (depends on T058)
- [X] T060 [P] [US2] Add describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with the layout in contracts/kubectl.md (prints only the `authSecretRef` namespace/name/key triple)

**Checkpoint**: US1 + US2 pass independently; developers can diagnose failures without apiserver logs.

---

## Phase 5: User Story 3 - One config covers all of a team's namespaces (Priority: P2)

**Goal**: `scope: Team` covers every non-excluded namespace with the same team label value, including ones created later, from their first request; creating such a config needs permission in every team namespace.

**Independent Test**: A Team-scoped config in `checkout-dev` (`team=checkout`) checks the first Pod in a just-created `checkout-feature-x` (`team=checkout`), not in a `team=billing` namespace; a user who administers only a self-made `team=checkout` namespace cannot create one.

### Tests for User Story 3

- [X] T061 [P] [US3] Unit tests in `NS_PLUGIN/index_test.go` for Team coverage: union of own-namespace hooks and other namespaces' Team hooks with the current team value; namespace not yet in the lister (live GET fallback); Namespace-object requests use the incoming object's labels (FR-010); excluded namespace with a matching label; config namespace that lost its label covers only itself
- [X] T062 [P] [US3] Unit tests in `NS_PLUGIN/guard_test.go` for FR-009 (missing permission in one team namespace, missing/empty label on the config namespace), metadata-only update skipping the FR-009 re-check (research R6), same-team `service` namespace, and the write-time limit rule from research R9 (including the label-hijack DoS case)
- [X] T063 [US3] Integration subtests `US3-1`…`US3-5` (quickstart rows 7–10 plus `status.coveredNamespaces` reported) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`

### Implementation for User Story 3

- [X] T064 [US3] Extend `NS_PLUGIN/index.go`: namespace informer indexer `byTeamLabel` on data-model.md `NamespacedWebhookAdmissionConfiguration.teamLabelKey`; per-request team value via `APISERVER_WH/predicates/namespace` matcher path (lister + live GET fallback, research R8); Team-scope coverage per data-model.md `NamespacedValidatingWebhook.scope`; Namespace-object requests use `attr.GetName()` and the incoming object's labels on CREATE/UPDATE (FR-010); degraded fallback when the config namespace has no team value
- [X] T065 [US3] Extend `NS_PLUGIN/guard.go`: FR-009 authorization of the requester (unconditional authorizer, `create` on the config's resource) in every namespace from a live LIST with the team label selector, run on CREATE and on UPDATE only when `generation` changes; reject when the config namespace has no team label value; allow `service` in a same-team namespace (data-model.md `NamespacedWebhookClientConfig.service`); enforce the R9 write-time limit; error texts per contracts/api-types.md (depends on T064)
- [X] T066 [US3] Report data-model.md `NamespacedWebhookConfigurationStatus.coveredNamespaces` and the `TeamScopeDegraded` condition (data-model.md `NamespacedWebhookConfigurationStatus.conditions`) from the index through the recorder in `NS_PLUGIN/status.go` (depends on T064, T058)

**Checkpoint**: Team coverage works; hijacked labels cannot be used to register Team configs.

---

## Phase 6: User Story 4 - Team mutating webhook applies team defaults (Priority: P2)

**Goal**: Namespaced mutating hooks run after all cluster-level mutation, cluster `IfNeeded` hooks are reinvoked, cluster validation sees the final object, and patches are limited to what the config's last author could do directly, with identity fields fixed.

**Independent Test**: An `nmwc` adds a sidecar and the Pod has it; adding a privileged container in a `restricted` namespace is still rejected by Pod Security; patching a platform-created ResourceQuota or `metadata.name` fails with `MutationRefused`.

### Tests for User Story 4

- [X] T067 [P] [US4] Unit tests in `NS_PLUGIN/mutationguard_test.go`: name/namespace/kind/apiVersion/generateName changes refused (FR-019); author lacking the verb on the resource refused (FR-018); RBAC objects refused when no `EscalationChecker` is injected and checked when it is; `Ignore` discards the patch
- [X] T068 [P] [US4] Unit tests in `NS_PLUGIN/authorcheck_test.go`: decision cache key (author UID + groups hash, verb, GVR, subresource, namespace), 10 s expiry, read-side `get` check with CONNECT mapped to `create` on the subresource (research R12)
- [X] T069 [US4] Integration subtests `US4-1`…`US4-4` (quickstart rows 11–13 plus the Pod Security case from the Independent Test) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`
- [X] T070 [P] [US4] Security subtests `SC007-e` (namespaced result cannot alter or bypass a cluster-level decision) and `SC007-f` (no write access beyond the author's RBAC, including RoleBinding escalation) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_security_test.go`

### Implementation for User Story 4

- [X] T071 [P] [US4] Implement `NS_PLUGIN/authorcheck.go`: authorize as data-model.md `NamespacedWebhookConfigurationStatus.lastSpecAuthor` with a decision cache; read-side check that skips the hook with reason `AuthorCannotRead` (data-model.md `NamespacedWebhookStatus.skipped`) and emits the `AuthorCannotRead` event
- [X] T072 [US4] Implement `NS_PLUGIN/mutationguard.go`: `ValidatePatchedObject` for FR-019 and FR-018 (Namespace objects are handled in US5), `EscalationChecker` interface plus `WantsEscalationChecker` initializer interface; refusal becomes category `MutationRefused` under the hook's failurePolicy (depends on T071)
- [X] T073 [US4] Inject an `EscalationChecker` that reuses `pkg/registry/rbac/validation.ConfirmNoEscalation` and the RBAC bind check in `pkg/kubeapiserver/admission/initializer.go` (depends on T072)
- [X] T074 [US4] Implement the mutating path in `NS_PLUGIN/plugin.go` `Admit`: exemptions → coverage → cap → `mutating` dispatcher with the namespaced `HookMatcher` and a `DispatchPolicy` that applies budget, author read check, mutation guard and error formatting; reinvocation state stored under key `NamespacedAdmissionWebhook` so `SetShouldReinvoke()` reinvokes cluster `IfNeeded` hooks (research R2); defaults per data-model.md `NamespacedMutatingWebhook.reinvocationPolicy` (depends on T072)
- [X] T075 [US4] Apply the author read check (T071) to the validating path as well in `NS_PLUGIN/plugin.go` `Validate` (depends on T071)
- [X] T076 [P] [US4] Add `kubectl create namespacedmutatingwebhookconfiguration` (alias `nmwc`, plus `--reinvocation-policy=Never|IfNeeded`) to `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go`, register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration_test.go`

**Checkpoint**: Team mutations work without gaining privileges beyond the author's own.

---

## Phase 7: User Story 5 - Team labels its own Namespace objects (Priority: P3)

**Goal**: Team hooks may change non-reserved labels/annotations on covered Namespace objects; reserved keys are untouchable, and reserved-key updates, Namespace DELETE and `status`/`finalize` writes never reach namespaced hooks.

**Independent Test**: An `nmwc` adding `cost-center=4711` to Namespace objects works; setting `pod-security.kubernetes.io/enforce=privileged` fails with `MutationRefused` and labels are unchanged; a PSA label change by the platform account calls no namespaced hook.

**Depends on**: US4 (mutating path and mutation guard).

### Tests for User Story 5

- [X] T077 [P] [US5] Unit tests in `NS_PLUGIN/exemptions_test.go` for FR-013(b) and (c): Namespace DELETE, `status`, `finalize`, UPDATE changing a reserved label or annotation (built-in, team key, `kubernetes.io`/`k8s.io` subdomains, configured `prefix/*`), CREATE not exempt (research R10)
- [X] T078 [P] [US5] Unit tests in `NS_PLUGIN/mutationguard_test.go` for FR-020: allowed non-reserved label/annotation add/change/remove; any reserved key change refused; any other Namespace field change refused; FR-018 not applied to this case
- [X] T079 [US5] Integration subtests `US5-1`…`US5-4` (quickstart rows 14–15) and security subtest `SC007-d` (Pod Security and team labels cannot be changed) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go` and `test/integration/apiserver/admissionwebhook/namespaced_webhook_security_test.go`

### Implementation for User Story 5

- [X] T080 [US5] Implement the reserved-key matcher (built-ins from contracts/plugin-config.md “Built-in reserved Namespace keys”, plus data-model.md `NamespacedWebhookAdmissionConfiguration.reservedNamespaceKeys` with trailing `/*` prefix semantics) in `NS_PLUGIN/reservedkeys.go`
- [X] T081 [US5] Extend `NS_PLUGIN/exemptions.go` with FR-013(b) and FR-013(c) (UPDATE only) using the matcher (depends on T080)
- [X] T082 [US5] Extend `NS_PLUGIN/mutationguard.go` with the FR-020 Namespace branch: deep-compare everything except `metadata.labels`/`metadata.annotations`, then refuse any changed reserved key (depends on T080)

**Checkpoint**: Platform-controlled Namespace keys stay out of team reach.

---

## Phase 8: User Story 6 - Calling a hosted policy service with a bearer token (Priority: P2)

**Goal**: `authSecretRef` sends `Authorization: Bearer <value>` over HTTPS to allowed hosts only; cross-namespace Secrets require the owner's sharing markers; values never appear in any output.

**Independent Test**: A same-namespace Secret token is received by the test server; a reference to `platform-policy/vendor-token` works only when the Secret is marked shared, lists the consumer and lists `policy.vendor.example`; pointing `url` at `attacker.example` is rejected.

### Tests for User Story 6

- [X] T083 [P] [US6] Unit tests in `NS_PLUGIN/credentials_test.go`: TTL cache (5 min positive, 30 s negative), consumers parsing (`namespace:` and `team:` entries), host exact-match, revocation picked up after TTL, `CredentialNotFound` text names `ns/name/key` only
- [X] T084 [P] [US6] Unit tests in `NS_PLUGIN/client_test.go` for the bearer `RoundTripper`: header only over HTTPS, stripped on redirect to a non-allowed host, same-namespace credential's allowed set equals the original URL host
- [X] T085 [P] [US6] Unit tests in `NS_PLUGIN/guard_test.go` for cross-namespace `authSecretRef` write-time checks (not shared, consumer not listed, host not listed, `service` + cross-namespace Secret) with contracts/api-types.md messages
- [X] T086 [US6] Integration subtests `US6-1`…`US6-5` (quickstart rows 16–19) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`
- [X] T087 [P] [US6] Security subtests `SC007-a` (no Secret value readable through the feature, including echo in a 500 body, status, events and audit) and `SC007-b` (quickstart row 20: literal deny-listed URL rejected at write, DNS name resolving to `127.0.0.1` fails with `DestinationNotAllowed`) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_security_test.go`

### Implementation for User Story 6

- [X] T088 [P] [US6] Implement `NS_PLUGIN/credentials.go`: live GET via loopback client with TTL cache per data-model.md `FixedLimits` “Credential cache TTL” keyed by data-model.md `WebhookSecretKeyReference.namespace`/`.name`/`.key`; evaluation of data-model.md `SharedWebhookCredential.admission.k8s.io/shared-webhook-credential`, `SharedWebhookCredential.admission.k8s.io/webhook-credential-consumers`, `SharedWebhookCredential.admission.k8s.io/webhook-credential-hosts`; categories `CredentialNotFound`/`CredentialNotAllowed`
- [X] T089 [US6] Add the per-hook bearer `RoundTripper` and the credential-aware redirect stripping to `NS_PLUGIN/client.go`, and register the token with the redactor from `errors.go` for each call (depends on T088)
- [X] T090 [US6] Extend `NS_PLUGIN/guard.go` with the write-time rules in data-model.md §4 for `NamespacedWebhookClientConfig.authSecretRef` (live GET of the Secret; markers checked; reject `service` with a cross-namespace Secret) (depends on T088)
- [X] T091 [P] [US6] Add `--auth-secret=[NS/]SECRET:KEY` to both create commands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go` with tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration_test.go`

**Checkpoint**: Hosted policy engines work without leaking credentials or enabling SSRF.

---

## Phase 9: User Story 7 - Team on-call unblocks deploys during a webhook outage (Priority: P2)

**Goal**: `kubectl admission pause` sets `admission.k8s.io/paused-until` (≤ 30 min) and suspends all namespaced hooks for the namespaces that config covers; cluster admission is unaffected; pause/delete always succeed.

**Independent Test**: With an always-timing-out webhook, `kubectl admission pause -n payments-prod nvwc/team-label --for=15m` lets the next Pod through, the cluster VAP still applies, the paused gauge reads 1, and hooks resume after expiry.

### Tests for User Story 7

- [X] T092 [P] [US7] Unit tests in `NS_PLUGIN/pause_test.go`: write-time window (past, > 30 m + skew, non-RFC3339 rejected with the allowed range; removal always allowed), request-time honouring only while `now < t ≤ now + 30m + skew`, pause on config C covering exactly C's namespaces
- [X] T093 [P] [US7] Unit tests in `pkg/apis/admissionregistration/validation/validation_test.go` for the pause annotation rule
- [X] T094 [P] [US7] Unit tests in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`: merge patch body, `--for=0` sends `null`, `--for=31m` client error, bare-name ambiguity error, output line with and without covered count
- [X] T095 [US7] Integration subtests `US7-1`…`US7-5` (quickstart rows 21–23; audit shows who paused until when) and security subtest `SC007-c` (a pause or Team config cannot affect namespaces outside the team, including the label-hijack scenario) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go` and `test/integration/apiserver/admissionwebhook/namespaced_webhook_security_test.go`

### Implementation for User Story 7

- [X] T096 [US7] Validate data-model.md `Pause.paused-until` (also data-model.md `NamespacedValidatingWebhookConfiguration.metadata.annotations["admission.k8s.io/paused-until"]`) in `pkg/apis/admissionregistration/validation/validation.go`, called from both strategies' create/update validation, with the contracts/api-types.md error text (removal always allowed)
- [X] T097 [US7] Implement `NS_PLUGIN/pause.go` (parse, effective-pause check with skew bound) and extend `NS_PLUGIN/index.go` to precompute the set of paused namespaces per snapshot; add FR-013(d) to `NS_PLUGIN/exemptions.go` so both phases skip all namespaced hooks in paused namespaces (depends on T096)
- [X] T098 [US7] Record `skipped_total{reason="paused"}` and maintain the `paused_configurations{type}` gauge from snapshot rebuilds; mirror the effective pause into data-model.md `NamespacedWebhookConfigurationStatus.pausedUntil` via `NS_PLUGIN/status.go` (depends on T097)
- [X] T099 [P] [US7] Create the `kubectl admission` command group and `pause` subcommand per contracts/kubectl.md in `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go`, and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`

**Checkpoint**: On-call can unblock deploys in under 2 minutes without touching platform guardrails.

---

## Phase 10: User Story 8 - Security and compliance review team webhook activity (Priority: P3)

**Goal**: Audit events record each namespaced hook's decision and mutation, and patches at the same audit levels as cluster-level patches, under the original requester.

**Independent Test**: At `Request` audit level, a Pod mutated by an `nmwc` yields `namespaced-webhook.admission.k8s.io/payments-prod.<cfg>.<wh>` and `patch.namespaced-webhook.admission.k8s.io/round_0_index_0` with `"namespaced":true`, and `user.username` is the requester.

### Tests for User Story 8

- [X] T100 [P] [US8] Unit tests in `NS_PLUGIN/audit_test.go`: key/value formats from contracts/runtime-behavior.md §4, hashed key fallback when the key exceeds the qualified-name limit, webhook-returned annotation key prefixing, failed-open key
- [X] T101 [US8] Integration subtest `US8` (quickstart row 24) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`

### Implementation for User Story 8

- [X] T102 [US8] Implement `NS_PLUGIN/audit.go` (per-call annotation, patch and failed-open keys, hash fallback, `<ns>.<config>.<webhook>/` prefix for webhook-returned annotations) and supply it as the annotator key prefix through the `DispatchPolicy` for both phases in `NS_PLUGIN/plugin.go`

**Checkpoint**: Audit trail for namespaced hooks is at least as complete as for cluster-level hooks.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Gate-off behaviour, limits end to end, performance, e2e and repo-wide verification

- [X] T103 Integration subtests for FR-014 (quickstart row 25: 21 hooks, 20 called, `skipped.reason=Limit`, `TooManyWebhooks` event) and FR-004 (quickstart row 26: gate off → resources 404 and no calls; gate on → objects return and are called) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go`
- [X] T104 [P] Add `BenchmarkDispatchNoHooks` (2,300 namespaces, 500 configs, request in an uncovered namespace) in `NS_PLUGIN/plugin_bench_test.go` and the `TestNamespacedWebhookNoopLatency` integration test (p99 added latency < 1 ms, SC-006) in `test/integration/apiserver/admissionwebhook/namespaced_webhook_latency_test.go`
- [X] T105 [P] Add an alpha e2e test covering create → deny → pause → resume with `framework.WithFeatureGate(features.NamespacedAdmissionWebhooks)` in `test/e2e/apimachinery/namespaced_webhook.go`
- [X] T106 [P] Review every new file for the boilerplate header, “why” comments only, lowercase single-word package names, and no `k8s.io/kubernetes` imports under `staging/` across `NS_PLUGIN/`, `pkg/registry/admissionregistration/namespaced*/` and `staging/src/k8s.io/kubectl/pkg/cmd/admission/`
- [X] T107 Run `make update`, then `make verify` (codegen, openapi, feature list, boilerplate, API rules); add entries to `api/api-rules/violation_exceptions.list` only if API rules require it and none can be fixed in the types
- [X] T108 Run every command in quickstart.md §1 and §4, then walk §2–§3 rows 1–26 against `hack/local-up-cluster.sh` with `hack/testdata/namespaced-webhook-admission.yaml`; record any deviation in `specs/001-namespaced-admission-webhooks/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Internal order: dispatcher refactor (T004–T007) ∥ API types (T008–T014) → validation (T015–T016) → registry (T017–T026); config API (T027–T029) → plugin skeleton (T030–T033) → destination/client (T034–T037); T038–T040 any time; T041 last.
- **US1 (Phase 3)**: After Foundational. No story dependencies. MVP.
- **US2 (Phase 4)**: After Foundational. Uses US1's validating path (T052) to produce failures; implement after or alongside US1.
- **US3 (Phase 5)**: After US1 (extends `index.go` and `guard.go`). T066 also needs US2's recorder (T058).
- **US4 (Phase 6)**: After US1 (shares `index.go`, `exemptions.go`, `plugin.go`). Independent of US2/US3 except that `AuthorCannotRead` status uses the US2 recorder if present.
- **US5 (Phase 7)**: After US4 (needs the mutating path and mutation guard).
- **US6 (Phase 8)**: After US1 (extends `client.go`, `guard.go`). Independent of US3–US5.
- **US7 (Phase 9)**: After US1. T098 status mirroring needs US2's recorder.
- **US8 (Phase 10)**: After US1; patch annotations need US4.
- **Polish (Phase 11)**: After all desired stories.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3
                            │        └─► US7
                            ├─► US4 ─┬─► US5
                            │        └─► US8 (patch audit)
                            └─► US6
                                         all ─► Polish
```

### Within Each User Story

- Tests first; they must fail before implementation.
- Shared plugin files (`index.go`, `guard.go`, `exemptions.go`, `mutationguard.go`, `plugin.go`, `client.go`, `status.go`) are edited by several stories; do not run tasks touching the same file in parallel.
- Run `make update` after any API type or RBAC policy change.

### Parallel Opportunities

- Phase 1: T002, T003.
- Phase 2: dispatcher refactor (T004–T007) runs in parallel with API types (T008–T014) and the config API (T027–T029); T017/T019, T020/T021, T023/T024/T025, T034/T035, T038/T039 are pairwise parallel.
- After US1: US4 and US6 can proceed in parallel with US2 (different files except `plugin.go`/`client.go`, which must be sequenced).
- kubectl tasks (T054, T060, T076, T091, T099) touch only `staging/src/k8s.io/kubectl` and run in parallel with plugin work.

---

## Parallel Example: Foundational

```bash
Task: "Refactor mutating dispatcher in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go"
Task: "Add versioned types in staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go"
Task: "Create plugin config API in NS_PLUGIN/config/apis/namespacedwebhookadmission/"
```

## Parallel Example: User Story 1

```bash
# Tests
Task: "Coverage/cap unit tests in NS_PLUGIN/index_test.go"
Task: "FR-013(a) unit tests in NS_PLUGIN/exemptions_test.go"
Task: "Budget unit tests in NS_PLUGIN/budget_test.go"
Task: "RBAC expectations in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go"

# Implementation
Task: "RBAC rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "Accessor adapters in NS_PLUGIN/accessor.go"
Task: "Exemptions in NS_PLUGIN/exemptions.go"
Task: "Budget in NS_PLUGIN/budget.go"
Task: "kubectl create nvwc in staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go"
```

## Parallel Example: User Story 6

```bash
Task: "Credential cache tests in NS_PLUGIN/credentials_test.go"
Task: "Write-time credential tests in NS_PLUGIN/guard_test.go"
Task: "Implement NS_PLUGIN/credentials.go"
Task: "kubectl --auth-secret flag in staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup.
2. Phase 2 Foundational (the dispatcher refactor lands first as its own no-behaviour-change PR).
3. Phase 3 US1.
4. **Stop and validate**: quickstart rows 1–5 and `TestNamespacedWebhook/US1-*`.

The MVP already includes the destination guard (Phase 2), because no namespaced call may ship without it.

### Incremental Delivery (maps to the plan's PR series)

1. Setup + Foundational → PRs 1–2 (refactor; API, storage, RBAC scaffolding) and the start of PR 3.
2. US1 + US2 → rest of PR 3 and PR 5 (validating path, errors, status, events) → MVP with diagnostics.
3. US3 → Team scope.
4. US4 + US5 + US6 → PR 4 (security layers: mutation guard, escalation checker, author check, credentials).
5. US7 + US8 → pause and audit.
6. kubectl tasks from each story → PR 6; integration/security/e2e → PR 7.

### Parallel Team Strategy

After Foundational: developer A takes US1 → US3, developer B takes kubectl tasks across stories, developer C takes US6 (client/credentials) once US1's `plugin.go` is merged, then US4 → US5.

---

## Notes

- [P] = different files, no dependencies on incomplete tasks.
- Story labels map tasks to spec.md user stories.
- Decisions made without stakeholder input while generating this list: tests are included (see header); the destination guard is foundational rather than part of US6, because every story makes outbound calls; FR-014 cap and FR-017 budget are in US1 because 10 Namespace-scoped configs × 10 webhooks already exceed 20; `kubectl create nmwc` lives in US4 and `--auth-secret` in US6 so each story's CLI surface ships with its server side.
- Squash review fixes into the commits they fix; no `@mentions`, `fixes #` or `Co-authored-by:` in commit messages (AGENTS.md).
