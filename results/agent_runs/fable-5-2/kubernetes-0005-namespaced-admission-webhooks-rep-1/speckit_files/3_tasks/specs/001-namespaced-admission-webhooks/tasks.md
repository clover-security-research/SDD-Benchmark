---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api-types.md, operator-config.md, admission-behavior.md, kubectl.md), quickstart.md

**Tests**: Included. plan.md (Testing, Constitution Check row "Relevant tests"), research.md R21 and quickstart.md section 3 require unit tests beside each package and one integration test per scenario row. Unit tests are part of the implementing task (the `_test.go` file is named there); integration tests are separate tasks at the head of each story and are expected to fail until the story is implemented.

**Organization**: Tasks are grouped by user story. Stories are in spec.md priority order (US1, US2 = P1; US3 to US6 = P2; US7 to US9 = P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Paths are relative to the repository root

## Path Conventions

Existing monorepo layout, per plan.md "Project Structure". Abbreviations used below:

- `NS/` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`
- `IT/` = `test/integration/apiserver/admissionwebhook/`
- R*n* = decision *n* in research.md; "contract" = the named file under `contracts/`

Rules that apply to every task (from `AGENTS.md`): license boilerplate on every new `.go` file; never hand-edit `zz_generated.*`, `generated.pb.go`, `go.mod` or `go.work`; nothing under `staging/` imports `k8s.io/kubernetes`; error messages are the exact strings in the contracts.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Baseline and the feature gate everything else hides behind

- [ ] T001 Confirm the baseline: read the development version in `staging/src/k8s.io/component-base/version/base.go` (R1 expects 1.38; use whatever it says for every "introduced" version below), install etcd with `hack/install-etcd.sh`, and run `make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...` so the later extractions (T026, T047) have a known-green starting point
- [ ] T002 Add the `NamespacedAdmissionWebhooks` gate (alpha, default off, versioned at the T001 version per R1) in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and its dependency entry in `pkg/features/kube_features.go`
- [ ] T003 Run `hack/update-featuregates.sh` to regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, operator settings, the shared policy object and the wiring that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and generated code

- [ ] T004 Add the external types to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and register them in `register.go` in the same directory, with codegen and `prerelease-lifecycle-gen:introduced` tags (R1, R4). Shapes and constraints are those of data-model.md: `NamespacedValidatingWebhookConfiguration.metadata`, `.webhooks`, `.status`; `NamespacedMutatingWebhookConfiguration.metadata`, `.webhooks`, `.status`; `NamespacedValidatingWebhook` / `NamespacedMutatingWebhook` `.name`, `.clientConfig`, `.rules`, `.objectSelector`, `.matchConditions`, `.failurePolicy`, `.timeoutSeconds`, `.sideEffects`, `.admissionReviewVersions`, `.scope`, and `NamespacedMutatingWebhook.reinvocationPolicy`; `NamespacedWebhookClientConfig.url`, `.service`, `.caBundle`, `.authSecretRef`; `WebhookAuthSecretReference.namespace`, `.name`, `.key`; `NamespacedWebhookConfigurationStatus.coveredNamespaces`, `.lastCallTime`, `.lastError`, `.conditions`. No `namespaceSelector` and no `matchPolicy` field (data-model.md, note under the webhook table)
- [ ] T005 [P] Create `staging/src/k8s.io/api/admissionregistration/v1alpha1/well_known_annotations.go` with constants for the five keys in data-model.md "Annotations" (`admission.k8s.io/paused-until`, `admission.k8s.io/paused-at`, `admission.k8s.io/webhook-auth-namespaces`, `admission.k8s.io/webhook-auth-teams`, `admission.k8s.io/webhook-auth-hosts`), the 30-minute maximum pause, and the shared "must be no more than 30m0s from now" message used by both server and kubectl (R20)
- [ ] T006 Add the matching internal types to `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go` (same data-model.md entities as T004)
- [ ] T007 Add defaulting in `pkg/apis/admissionregistration/v1alpha1/defaults.go` with cases in `defaults_test.go` for the defaults in data-model.md `NamespacedValidatingWebhook.failurePolicy`, `.timeoutSeconds`, `.scope` (same three on `NamespacedMutatingWebhook`), `NamespacedMutatingWebhook.reinvocationPolicy`, `NamespacedWebhookClientConfig.service` (namespace) and `WebhookAuthSecretReference.namespace`. Task-specific addition: the two namespace defaults can only be applied when `metadata.namespace` is already set at decode time; T017 and T018 fill them in `PrepareForCreate`/`PrepareForUpdate` otherwise
- [ ] T008 [P] Add fuzzer funcs for the new types in `pkg/apis/admissionregistration/fuzzer/fuzzer.go` so round-trip tests produce defaulted, valid values
- [ ] T009 Implement stateless validation in `pkg/apis/admissionregistration/validation/namespaced_validation.go` with table tests in `namespaced_validation_test.go`, reusing the existing `v1` webhook validators in `validation.go`. Enforce the rules of data-model.md `NamespacedValidatingWebhookConfiguration.webhooks` / `NamespacedMutatingWebhookConfiguration.webhooks` (count, unique names), every field of `NamespacedValidatingWebhook` / `NamespacedMutatingWebhook` (`.name`, `.clientConfig`, `.rules`, `.objectSelector`, `.matchConditions`, `.failurePolicy`, `.timeoutSeconds`, `.sideEffects`, `.admissionReviewVersions`, `.scope` enum, `.reinvocationPolicy`), `NamespacedWebhookClientConfig.url`, `.service`, `.caBundle`, `.authSecretRef`, and `WebhookAuthSecretReference.namespace`, `.name`, `.key` (including "a different namespace requires a `url` webhook"). `matchConditions` are compiled without the `authorizer` variable (R13). Messages per contracts/api-types.md "Write-time rejections"; state-dependent rows of that table are T016 to T018, not here
- [ ] T010 Run `hack/update-codegen.sh` and then `make update` to generate deepcopy, conversion, defaults, protobuf, swagger docs, model names, prerelease-lifecycle, clientset, informers, listers, apply configurations, OpenAPI and `staging/src/k8s.io/api/testdata` fixtures for the new types; fix any API-rule violations in the types rather than adding exceptions (depends on T004 to T009)

### Operator settings

- [ ] T011 [P] Add `NamespacedAdmissionWebhookConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go`, register in both `register.go` files, and default in `v1alpha1/defaults.go`, per data-model.md "Operator configuration": `NamespacedAdmissionWebhookConfiguration.teamLabelKey`, `.excludedNamespaces`, `.maxConfigurationsPerNamespace`, `.requestBudgetSeconds`, `.teamHomes`, `.additionalProtectedResources`, `.reservedNamespaceKeys`, `.internalCIDRs`, `.allowedInternalDestinations`; then regenerate with `hack/update-codegen.sh`
- [ ] T012 Validate the operator file in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` with cases in `validation_test.go`, one rule per row of contracts/operator-config.md "Validation" for each data-model.md `NamespacedAdmissionWebhookConfiguration` field listed in T011
- [ ] T013 Add a strict loader (unknown fields are an error) for the kind in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/load/load.go` with cases in `load_test.go` (R5)
- [ ] T014 Add `--namespaced-admission-webhook-config` to `pkg/kubeapiserver/options/admission.go` with cases in `admission_test.go`: optional; start-up error naming the gate when set while `NamespacedAdmissionWebhooks` is off; start-up error when the file fails T012/T013 (contracts/operator-config.md "Enabling")
- [ ] T015 Implement the settings snapshot in `NS/settings.go` with `settings_test.go`: restrictive defaults when no file is given, reload on change keeping the last valid version, and accessors for team label key, excluded namespaces, config limit, request budget, team homes, protected resources (built-ins of R18 plus `additionalProtectedResources`, built-ins not removable), reserved Namespace keys (R8 built-ins plus `reservedNamespaceKeys`), internal CIDRs and allowed internal destinations; expose a readiness signal

### Policy, storage and wiring

- [ ] T016 Implement the policy object in `NS/policy.go` with `policy_test.go` (R12): team value of a namespace (absent or empty never matches), excluded check, per-namespace config count across both kinds from informer caches, and a service-reference check that accepts only the config's own namespace for now. `scope: Team`, `authSecretRef` and pause are **fail-closed stubs** here: Team is never honoured (write rejected with the contracts/api-types.md message), every `authSecretRef` is unusable (`authSecretRef cannot be used`), and no config is ever paused. US4, US5 and US7 replace the stubs
- [ ] T017 [P] Create `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `storage/storage.go` (with `strategy_test.go`, `storage/storage_test.go`): namespaced, short name `nvwc`, `/status` subresource whose strategy ignores spec changes while the main strategy ignores status changes (data-model.md `NamespacedValidatingWebhookConfiguration.status`), stateless validation from T009, and the injected policy from T016 for the state-dependent rows of data-model.md "Validation rules by requirement" (limit on create returning `403 Forbidden`, scope, service namespace, `authSecretRef`), ratcheting on unchanged fields (R12); fill the namespace defaults left by T007
- [ ] T018 [P] Create `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` and `storage/storage.go` (with tests) the same way, short name `nmwc` (data-model.md `NamespacedMutatingWebhookConfiguration.status`)
- [ ] T019 Wire both storages into `v1alpha1Storage` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`: served only when the gate is on and the resource is enabled; add the policy to `RESTStorageProvider`
- [ ] T020 Build one settings snapshot and one policy in kube-apiserver and hand them to the registry and the admission plugin initializer: `pkg/kubeapiserver/admission/config.go`, `pkg/kubeapiserver/admission/initializer.go`, `pkg/controlplane/apiserver/apis.go`, `pkg/controlplane/instance.go`. The initializer also passes the enablement signal of R7 (gate on **and** both resources enabled in the API resource config), the configured `ServiceResolver`, the egress selector dialer and a loopback API client
- [ ] T021 [P] Add server-side table columns `NAME`, `WEBHOOKS`, `COVERED`, `PAUSED-UNTIL`, `AGE` for both kinds in `pkg/printers/internalversion/printers.go` with cases in `printers_test.go` (contracts/kubectl.md "kubectl get")
- [ ] T022 Add storage fixtures for both resources to `test/integration/etcd/data.go` and rerun `make update` so `api/openapi-spec` and `api/discovery` include them; `make test-integration WHAT=./test/integration/etcd` passes
- [ ] T023 Create the shared integration harness `IT/namespaced_helpers_test.go` (API server with the gate, `--runtime-config=admissionregistration.k8s.io/v1alpha1=true` and an optional `--namespaced-admission-webhook-config` file; in-process TLS webhook server recording calls; namespace/RBAC helpers) and `IT/namespaced_api_test.go` covering CRUD, `/status` separation, short names in discovery, 11 webhooks rejected, per-namespace limit rejected with the limit in the message and unaffected by lowering the limit afterwards, resources absent with the gate off (quickstart.md section 3, last row)

**Checkpoint**: Both kinds can be created, read and validated; nothing is dispatched yet

---

## Phase 3: User Story 1 - Team admin registers a validating webhook for their namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace `admin` creates a `NamespacedValidatingWebhookConfiguration` and matching requests in that namespace are checked by the team's webhook, whoever sends them

**Independent Test**: With the gate on, a user holding only namespace `admin` creates a config with one webhook for Pods; a Pod the webhook rejects is refused, one it allows is created, and identical Pods in an unrelated namespace are untouched

### Tests for User Story 1

- [ ] T024 [P] [US1] Integration tests in `IT/namespaced_validating_test.go`: US1.1 to US1.3 with a user, a service account and a controller identity as requester; US1.5 (stored configs, gate off, no calls); US1.6 (edit and delete a config whose `Fail` webhook matches `*` and is down); FR-028 (index not ready gives `ServerTimeout` with `Retry-After: 1`, excluded namespaces unaffected); dry-run handling; denial message starts with `<namespace>/<config>/<webhook>: denied the request`
- [ ] T025 [P] [US1] Integration test in `IT/namespaced_rbac_test.go`: US1.4 (`edit` and `view` can get/list/watch configs and read status, cannot create/update/patch/delete; `admin` can write but not `…/status`)

### Implementation for User Story 1

- [ ] T026 [US1] Extract the rules / equivalent-resource / `objectSelector` / `matchConditions` part of `ShouldCallHook` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` into an exported helper that `ShouldCallHook` calls after its namespaceSelector check (R3.1). No behaviour change: `generic/webhook_test.go` and the rest of the T001 suite pass unmodified. Keep it as its own commit
- [ ] T027 [P] [US1] Implement the destination policy and resolving dialer in `NS/destination.go` with `destination_test.go`: default-refused ranges of contracts/operator-config.md "Destinations refused by default" (including IPv4-mapped and NAT64 forms, service CIDRs, node addresses from a Node informer, the API server's own addresses, `internalCIDRs`), `allowedInternalDestinations` exceptions, resolve-filter-dial-IP-literal through the egress dialer when configured, and a `net.Dialer.Control` check when dialling directly (R9)
- [ ] T028 [US1] Implement the credential-free client factory in `NS/client.go` with `client_test.go`: one anonymous `http.Client` per webhook, no `AuthenticationInfoResolver`, kubeconfig, loopback token or environment proxy; roots from `NamespacedWebhookClientConfig.caBundle` (data-model.md) or system roots; dialer from T027; response read bounded at 8 MiB; **every redirect refused** until T041; Service endpoints resolved through the injected `ServiceResolver` (R9; depends on T027)
- [ ] T029 [P] [US1] Implement message formats in `NS/errors.go` with `errors_test.go` for the contracts/admission-behavior.md "Messages shown to the requester" rows: denial (with and without explanation), transport error, timeout, destination refused (host name only, never the resolved address), service reference unusable, `authSecretRef cannot be used`, not ready; warnings prefixed with `<id>: `
- [ ] T030 [US1] Implement the coverage index in `NS/index.go` with `index_test.go` (R7): informers on both kinds and on Namespaces; lookup by target namespace returning webhooks ordered by config namespace, config name, position (FR-026); storage read on a namespace-lister miss; configs in excluded namespaces inert; `WaitForReady` covering informers and settings; `scope: Team` entries treated as own-namespace only until T055
- [ ] T031 [US1] Implement the compiled webhook in `NS/accessor.go` with `accessor_test.go`: object selector, CEL matcher built with `HasAuthorizer: false` (R13), client from T028, cached per config UID and resourceVersion (data-model.md "Compiled webhook"; depends on T026, T028)
- [ ] T032 [US1] Implement the validating plugin in `NS/validating/plugin.go` (name `NamespacedValidatingAdmissionWebhook`) with `plugin_test.go`: `Handles` false unless the R7 enablement signal is set; evaluation rows 1 to 6 of contracts/admission-behavior.md "Which webhooks are considered" in that order, with the built-in protected resources and the two config resources skipped before any waiting, and `namespaces` never handled by this plugin (depends on T030)
- [ ] T033 [US1] Implement the validating dispatcher in `NS/validating/dispatcher.go` with `dispatcher_test.go`: filter by the T026 helper, re-check the service reference with the policy at call time, build the standard AdmissionReview with `webhook/request` (FR-022), call concurrently with a per-call deadline of `timeoutSeconds`, apply the "Outcomes" table of contracts/admission-behavior.md for `Fail`/`Ignore` and dry-run, report the first denial in FR-026 order using T029 (depends on T029, T031, T032)
- [ ] T034 [US1] Register the validating plugin in `pkg/kubeapiserver/options/plugins.go` immediately after `ValidatingAdmissionWebhook` in `AllOrderedPlugins` and in the default-on set, update `plugins_test.go`, and initialize it from `pkg/kubeapiserver/admission/initializer.go` (R2)
- [ ] T035 [P] [US1] Add gated RBAC rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `system:aggregate-to-admin` gets create, update, patch, delete and `system:aggregate-to-view` gets get, list, watch on both resources; nothing grants `…/status` (R19). Regenerate `testdata/cluster-roles-featuregates.yaml` with the package's fixture-update environment variable (see `policy_test.go`)
- [ ] T036 [P] [US1] Add `kubectl create namespacedvalidatingwebhookconfiguration|namespacedmutatingwebhookconfiguration` (aliases `nvwc`, `nmwc`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go` with `create_namespacedwebhookconfiguration_test.go`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`: flags, client-side errors and output exactly as contracts/kubectl.md; the object built must satisfy data-model.md `NamespacedValidatingWebhook` / `NamespacedMutatingWebhook` field rules without restating them (rely on server validation beyond the listed client-side errors)
- [ ] T037 [US1] Add a `kubectl create nvwc` / `nmwc` case to `test/cmd/create.sh`, enabling the gate and the alpha API for the test-cmd API server in `hack/make-rules/test-cmd.sh` if they are not already on (depends on T036)

**Checkpoint**: US1 works end to end for Namespace-scoped validating webhooks. Do not ship without Phase 4

---

## Phase 4: User Story 2 - Platform guardrails and tenant isolation hold (Priority: P1)

**Goal**: No team configuration can change cluster-level admission decisions, reach other teams' requests, or use the API server to reach destinations or credentials the team could not reach itself

**Independent Test**: A hostile namespace admin tries to cover another team's namespaces, read another namespace's Secret through a credential reference, point a webhook at an internal address, and get a protected kind sent to their webhook; every attempt is refused or has no effect, and cluster-level decisions equal those with the gate off

### Tests for User Story 2

- [ ] T038 [P] [US2] Integration tests in `IT/namespaced_isolation_test.go`: US2.1 (cluster-level validating webhook and ValidatingAdmissionPolicy still deny with namespaced configs present, and the namespaced webhook is not called for a request the platform rejects); US2.2 (self-labelled namespace cannot write `scope: Team`, no cross-namespace calls); US2.3 (unpublished cross-namespace `authSecretRef` rejected at write, token never sent); US2.6 (Roles, RoleBindings, ResourceQuotas, LimitRanges, an operator-added protected resource and the excluded virtual resources are not sent to a `*` webhook); service reference to a namespace outside the team rejected at write and, after the target namespace leaves the team, failing under `failurePolicy` without contacting the Service; `ExternalName` Service refused
- [ ] T039 [P] [US2] Integration tests in `IT/namespaced_destination_test.go`: US2.4 for a `url` resolving to loopback, link-local and a service-CIDR address, a host whose DNS answer changes between calls, and a 307 redirect to each; fourth redirect; redirect to `http`; 301/302/303 answers. In every case no connection reaches the refused target, the error names the host and contains no response body or resolved address; an `allowedInternalDestinations` entry opens exactly its CIDR and ports
- [ ] T040 [P] [US2] Integration test in `IT/namespaced_client_auth_test.go`: US2.7, modelled on `IT/client_auth_test.go`: with a webhook kubeconfig supplying credentials for a host (exact and wildcard), a namespaced webhook on the same host receives no client certificate, no `Authorization` header and no loopback token

### Implementation for User Story 2

- [ ] T041 [US2] Add constrained redirect handling to `NS/client.go` (replacing the T028 refusal) with cases in `client_test.go`: at most 3 hops, 307 and 308 only, `https` only, every hop through the T027 dialer, other 3xx answers are call failures; "redirect not followed" messages added to `NS/errors.go` per contracts/admission-behavior.md (R9, FR-017)
- [ ] T042 [US2] Extend the service-reference check in `NS/policy.go` (with `policy_test.go`) to FR-015 and R10: accept the config's namespace or a non-excluded namespace with the same non-empty team label, at write time (message per contracts/api-types.md, field `NamespacedWebhookClientConfig.service` in data-model.md) and at call time; refuse `ExternalName` Services; refuse a resolved address that is loopback, link-local, unspecified, a node address or an API server address
- [ ] T043 [US2] Complete the early exits in `NS/validating/plugin.go` with cases in `plugin_test.go`: operator `additionalProtectedResources` from the settings snapshot and the excluded virtual resources (`WantsExcludedAdmissionResources`), both before coverage lookup and before readiness waiting (R18)
- [ ] T044 [US2] Check whether the default `admin`/`edit` roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` can write Endpoints or EndpointSlices in this tree (R10 residual risk) and state the answer in the godoc of `NamespacedWebhookClientConfig.service` in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`; regenerate with `make update`

**Checkpoint**: US1 + US2 together are the shippable MVP

---

## Phase 5: User Story 3 - Team registers a mutating webhook (Priority: P2)

**Goal**: `NamespacedMutatingWebhookConfiguration` webhooks mutate objects after platform mutators, and platform validation sees the final object

**Independent Test**: A mutating config adds a container to Pods; a created Pod contains it; a cluster-level validating policy forbidding that container still rejects the Pod

### Tests for User Story 3

- [ ] T045 [P] [US3] Integration tests in `IT/namespaced_mutating_test.go`: US3.1 (namespaced webhook receives the object as mutated by the cluster-level webhook), US3.2 (cluster-level `IfNeeded` webhook reinvoked after a namespaced mutation; namespaced `IfNeeded` reinvoked as well), US3.3 (mutation violating Pod Security or a cluster validating rule is rejected), US3.4 (several configs applied in namespace, name, index order)
- [ ] T046 [P] [US3] Integration test in `IT/namespaced_budget_test.go`: FR-023 with a 2 s `requestBudgetSeconds` and slow webhooks in both phases: webhooks not reached are treated as timed out under their own `failurePolicy` without being called, and the message is the "timed out after" row

### Implementation for User Story 3

- [ ] T047 [US3] Extract the "apply JSON patch to the versioned object, re-default, mark dirty" block of `callAttrMutatingHook` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go` into an exported helper (R3.2). No behaviour change: `mutating/dispatcher_test.go`, `plugin_test.go` and `IT/reinvocation_test.go` pass unmodified. Own commit
- [ ] T048 [P] [US3] Add `NamespacedWebhookTracker` to `LatencyTrackers` in `staging/src/k8s.io/apiserver/pkg/endpoints/request/webhook_duration.go` with cases in `webhook_duration_test.go` (R16)
- [ ] T049 [US3] Implement the mutating plugin in `NS/mutating/plugin.go` (name `NamespacedMutatingAdmissionWebhook`) with `plugin_test.go`: same enablement and early exits as T032/T043 (share the code, do not copy it); `namespaces` skipped entirely until T078
- [ ] T050 [US3] Implement the mutating dispatcher in `NS/mutating/dispatcher.go` with `dispatcher_test.go`: sequential calls in FR-026 order, patch applied through the T047 helper, data-model.md `NamespacedMutatingWebhook.reinvocationPolicy` honoured, chain reinvocation requested through the admission reinvocation context so earlier plugins re-run (R2), "Outcomes" table as in T033 (depends on T047, T049)
- [ ] T051 [US3] Enforce the request budget in `NS/mutating/dispatcher.go` and `NS/validating/dispatcher.go` using the T048 tracker: per-call deadline `min(timeoutSeconds, budget remaining)` across both plugins and reinvocation rounds; nothing remaining means timed out without a call (depends on T048, T050)
- [ ] T052 [US3] Register the mutating plugin in `pkg/kubeapiserver/options/plugins.go` immediately after `MutatingAdmissionWebhook` and in the default-on set, update `plugins_test.go`, and initialize it from `pkg/kubeapiserver/admission/initializer.go`

**Checkpoint**: Validating and mutating namespaced webhooks work for a single namespace

---

## Phase 6: User Story 4 - One config covers all of a team's namespaces (Priority: P2)

**Goal**: A `scope: Team` webhook in an operator-designated home namespace covers every non-excluded namespace with the team's label value, from the namespace's first request

**Independent Test**: With a namespace designated as home for team `grid`, create a `Team`-scoped config there, create a new namespace labelled for `grid`, and verify its first matching request is checked

### Tests for User Story 4

- [ ] T053 [P] [US4] Integration tests in `IT/namespaced_team_scope_test.go`, started with a `teamHomes` entry: US4.1, US4.2 (request sent immediately after namespace creation is checked), US4.3 (write outside a home rejected with the contracts/api-types.md message), US4.4 (no or empty label covers only itself), US4.5 (excluded namespace never covered), US4.6 (label change or removal followed within seconds); designation removed by file reload, UID mismatch after delete and re-create, and home label change all fall back to own-namespace coverage; two homes for one team value both apply, ordered by namespace then name; a non-default `teamLabelKey`

### Implementation for User Story 4

- [ ] T054 [US4] Replace the Team stub in `NS/policy.go` (with `policy_test.go`) by the honoured-home rule of data-model.md "Honoured home" and R6: a `NamespacedAdmissionWebhookConfiguration.teamHomes` entry, a live Namespace with that name **and UID**, carrying the team label with the entry's value. Write-time check for data-model.md `NamespacedValidatingWebhook.scope` / `NamespacedMutatingWebhook.scope` uses it and ratchets (R12)
- [ ] T055 [US4] Add the team index to `NS/index.go` (with `index_test.go`): `Team` webhooks of honoured homes keyed by team value; lookup computed at request time from the target namespace's current labels, so a namespace created a moment ago is covered (R7); a home that stops being honoured contributes own-namespace coverage immediately; expose a per-config covered-namespace count for the status controller (depends on T054)

**Checkpoint**: One config per team works; service references to same-team namespaces (T042) are exercisable across namespaces

---

## Phase 7: User Story 5 - Hosted policy engine with a bearer token (Priority: P2)

**Goal**: A webhook can reference a Secret whose value is sent as a bearer token, from its own namespace or through explicit publication bound to destination hosts

**Independent Test**: Reference a Secret in the config's namespace, call an external test endpoint and see `Authorization: Bearer`; repeat with a Secret in another namespace with and without publication

### Tests for User Story 5

- [ ] T056 [P] [US5] Integration tests in `IT/namespaced_credentials_test.go` (webhook endpoints reached through `allowedInternalDestinations`): US5.1; US5.2 (published by namespace and by team with an approved host: sent; any other host: config rejected, token never sent; team publication honoured only from a home namespace; Secret in an excluded namespace never usable from elsewhere; cross-namespace reference on a `service` webhook rejected); US5.3 (307 chain across hosts: token only on hops whose `host:port` equals the configured one); US5.4 (missing Secret, missing key and unpermitted reference give the identical text under `Fail` and are ignored under `Ignore`); US5.5 (rotation and withdrawn publication effective after the cache TTL, using an injectable clock or shortened TTL); US5.6 (token value absent from config, status, events, metrics, audit and error text)

### Implementation for User Story 5

- [ ] T057 [P] [US5] Implement the Secret cache in `NS/secrets.go` with `secrets_test.go`: GET through the plugin's API client, 60 s TTL including negative results, injectable clock, no Secret informer, value never logged or formatted into errors (R11, FR-020)
- [ ] T058 [US5] Replace the credential stub in `NS/policy.go` (with `policy_test.go`) by the R11 rules for data-model.md `NamespacedWebhookClientConfig.authSecretRef` and `WebhookAuthSecretReference.namespace`, `.name`, `.key`: own-namespace Secret always usable; otherwise the Secret annotations of data-model.md "Annotations" (`webhook-auth-namespaces`, `webhook-auth-teams`, `webhook-auth-hosts`) must name the config's namespace or its team (team only from an honoured home) and the webhook's exact `host[:port]`; excluded namespaces never a source; one error text for every failure; same function at write time (registry strategies) and call time (depends on T057)
- [ ] T059 [US5] Add the host-pinned token round-tripper to `NS/client.go` (with `client_test.go`): `Authorization: Bearer` set only when the request's `host:port` equals the configured one, never placed on headers `net/http` copies across redirects (R9); dispatchers in `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go` resolve the token per call through T058 and treat failure as a call failure under `failurePolicy` (depends on T058)

**Checkpoint**: Vendor-hosted engines with own or published credentials work

---

## Phase 8: User Story 6 - Developer understands a rejection or failure (Priority: P2)

**Goal**: Denials and call failures are attributable and distinguishable from the error text, the config's status and its events

**Independent Test**: Trigger a denial, an HTTP 401, a 404, a malformed response and a connection failure; each gives a distinct message to the requester and in the config's status

### Tests for User Story 6

- [ ] T060 [P] [US6] Integration tests in `IT/namespaced_errors_test.go`: US6.1 to US6.3 for denial, 401, 404, malformed AdmissionReview, a 4 KiB body (truncated at 1024 bytes with `…`), a binary body with control sequences (printable only, line breaks folded), connection refused, TLS failure and timeout; each message matches its row in contracts/admission-behavior.md
- [ ] T061 [P] [US6] Integration tests in `IT/namespaced_status_test.go`: US6.4 (`status.lastError` equals the requester's text and `status.lastCallTime` is set, readable with `view`), US6.5 (`WebhookCallFailed` and `WebhookTimeout` events on the config, rate-limited), `coveredNamespaces` for Namespace scope, Team scope and an excluded namespace (0), `CoverageHonored` reasons `NotTeamHome`, `TeamLabelMissing`, `NamespaceExcluded`, `CredentialsHonored` reason `SecretReferenceUnusable`, and the duration and rejection metrics with series removed on config deletion

### Implementation for User Story 6

- [ ] T062 [US6] Add the response-derived messages to `NS/errors.go` (with `errors_test.go`): non-2xx and invalid-response rows of contracts/admission-behavior.md with the body rule of R17 (first 1024 bytes, invalid UTF-8 and non-printable runes replaced, line breaks folded, `…` when truncated, never for a refused destination); use them from `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go`
- [ ] T063 [P] [US6] Implement the call-outcome sink in `NS/outcome.go` with `outcome_test.go`: non-blocking, coalescing per config, carrying result, failure text, timeout flag and time (data-model.md "Call outcome", R15)
- [ ] T064 [P] [US6] Implement `apiserver_admission_namespaced_webhook_duration_seconds` and `apiserver_admission_namespaced_webhook_rejection_count` in `NS/metrics.go` with `metrics_test.go`, labels and reasons per contracts/admission-behavior.md "Metrics", alpha stability, series deleted when the config is deleted
- [ ] T065 [US6] Emit outcomes and metrics from `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go` for every call result (depends on T062 to T064)
- [ ] T066 [US6] Implement the status controller in `pkg/controlplane/controller/namespacedwebhookstatus/controller.go` with `controller_test.go` (R15), writing data-model.md `NamespacedWebhookConfigurationStatus.coveredNamespaces`, `.lastCallTime`, `.lastError`, `.conditions` through `/status`: at most one write per config per 30 s; counts and conditions recomputed from the index and policy on informer and settings events; `WebhookCallFailed` / `WebhookTimeout` events through the event correlator, at most one per config per minute, message equal to the call-failure text (depends on T063)
- [ ] T067 [US6] Start the status controller from a post-start hook in `pkg/controlplane/apiserver/server.go` with the loopback client, only when the R7 enablement signal is set (depends on T066)
- [ ] T068 [P] [US6] Add describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with cases in `describe_test.go`, output per contracts/kubectl.md "kubectl describe" (pause line computed from the T005 constants; Secret reference shown, never a value)

**Checkpoint**: A team can debug its webhook without API server logs

---

## Phase 9: User Story 7 - Team on-call unblocks deploys (Priority: P3)

**Goal**: A namespace `admin` pauses one config for at most 30 minutes with one command; everything else in admission is unaffected

**Independent Test**: With a `Fail` webhook on a dead endpoint, `kubectl admission pause -n <ns> <config> --for=15m` lets a blocked request through; a cluster-level webhook still rejects what it rejected; after expiry the namespaced webhook is called again

### Tests for User Story 7

- [ ] T069 [P] [US7] Integration tests in `IT/namespaced_pause_test.go`: US7.1 (only that config's webhooks skipped; cluster-level webhook, policy and a second namespaced config still enforced), US7.2 (non-RFC 3339 value and a value more than 30 minutes ahead rejected with the contracts/api-types.md messages; unchanged old value ratchets), US7.3 (expiry with no write, using an injectable clock), US7.4 (paused gauge and `PAUSED-UNTIL` column), US7.5 (`edit` forbidden), client-supplied `paused-at` overwritten, effect capped at `paused-at + 30m`, unparseable stored value means not paused

### Implementation for User Story 7

- [ ] T070 [US7] Implement pause evaluation in `NS/pause.go` with `pause_test.go` and replace the pause stub in `NS/policy.go`: paused while `now < min(paused-until, paused-at + 30m)`, missing or unparseable values mean not paused (R14, data-model.md "Pause" transitions)
- [ ] T071 [US7] Validate and stamp in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` (with their `strategy_test.go`), per data-model.md `NamespacedValidatingWebhookConfiguration.metadata` / `NamespacedMutatingWebhookConfiguration.metadata` and the `paused-until` row of "Validation rules by requirement": check only when the annotation is added or changed; set `admission.k8s.io/paused-at` to server time whenever `paused-until` changes, overwriting any client value (depends on T070)
- [ ] T072 [US7] Skip paused configs in `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go` before matching, recording a skipped outcome; no cluster-level code reads the annotation (FR-031; depends on T070)
- [ ] T073 [P] [US7] Add `apiserver_admission_namespaced_webhook_paused` to `NS/metrics.go` (with `metrics_test.go`) and maintain it from `pkg/controlplane/controller/namespacedwebhookstatus/controller.go`, including the transition back to 0 at expiry with no write
- [ ] T074 [P] [US7] Add the `kubectl admission` group and `pause` command in `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` with `pause_test.go`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`: arguments, lookup across both kinds, merge patch, output and client-side `--for` limit per contracts/kubectl.md; the limit message is the T005 constant, with a test pinning it to the server's text (R20)
- [ ] T075 [US7] Add a `kubectl admission pause` case (success, `--for=45m` refused client-side, ambiguous name) to `test/cmd/create.sh` or a new `test/cmd/admission.sh` sourced from `test/cmd/legacy-script.sh` (depends on T074)

**Checkpoint**: Pause works and is visible in get, describe and metrics

---

## Phase 10: User Story 8 - Team webhook stamps labels on its namespaces (Priority: P3)

**Goal**: Namespaced mutating webhooks may add or change permitted labels and annotations on the team's Namespace objects, and can never block or otherwise alter a Namespace request

**Independent Test**: A mutating webhook matching `namespaces` adds `cost-center` on Namespace creation; a second webhook trying to change `pod-security.kubernetes.io/enforce` has its response discarded and the request succeeds

### Tests for User Story 8

- [ ] T076 [P] [US8] Integration tests in `IT/namespaced_nsobject_test.go`: US8.1 (label and annotation added and changed on CREATE and UPDATE of a covered Namespace); US8.2 and US2.5 (response touching a `kubernetes.io`/`k8s.io` key, the team label, an operator reserved key or prefix, removing a key, changing `spec` or finalizers, or using `move`/`copy`/whole-`/metadata` replace is discarded whole and the platform reconciler's update goes through unmodified, with a `WebhookResponseDiscarded` event); US8.3 (down, slow beyond 5 s, or denying webhook with `failurePolicy: Fail` never blocks CREATE, UPDATE or DELETE); US8.4 (validating webhook matching `namespaces` not called); coverage from the incoming labels on CREATE and the old labels on UPDATE when the team label changes; DELETE and subresources never sent

### Implementation for User Story 8

- [ ] T077 [P] [US8] Implement the Namespace-object filter in `NS/nsobject.go` with `nsobject_test.go` (R8, contracts/admission-behavior.md "Namespace objects"): apply the patch to a copy, diff against the original, accept only added or changed keys under `metadata.labels` / `metadata.annotations` that are not reserved in the settings snapshot; anything else rejects the whole response
- [ ] T078 [US8] Handle `namespaces` in `NS/mutating/plugin.go` and `NS/mutating/dispatcher.go` (replacing the T049 skip) with cases in their tests: row 4 of the consideration table (no subresource, CREATE/UPDATE only), target labels from the incoming object on CREATE and the old object on UPDATE, every outcome column "Namespace object" of the "Outcomes" table (always proceed), a 5 s total cap on Namespace-object calls regardless of `timeoutSeconds`, filter from T077, discarded responses reported to the outcome sink and as a `WebhookResponseDiscarded` event from `pkg/controlplane/controller/namespacedwebhookstatus/controller.go` (depends on T077)

**Checkpoint**: Namespace stamping works in its restricted, fail-open form

---

## Phase 11: User Story 9 - Security reviewer reconstructs what happened (Priority: P3)

**Goal**: The audit record alone shows which namespaced webhooks were called, what each decided, which fields each changed, and which were skipped or discarded

**Independent Test**: Run requests through allow, deny, mutate, paused and discarded-response cases and tell them apart in the audit log

### Tests for User Story 9

- [ ] T079 [P] [US9] Integration tests in `IT/namespaced_audit_test.go` with an audit policy at `Metadata` level: US9.1 (one annotation per call with namespace, config, webhook, `allowed`, `mutated`, `result` for `Allowed`, `Denied`, `FailedOpen`, `FailedClosed`), US9.2 (`changedFields` paths without values; more than 50 sets `changedFieldsTruncated`), US9.3 (event user is the requester), `SkippedPaused` and `Discarded` entries, webhook-returned `auditAnnotations` stored under `namespaced.webhook.admission.k8s.io/<namespace>/<config>/<webhook>/<key>` so a webhook named like a platform webhook cannot write that webhook's keys, and no patch or Secret value anywhere in the event

### Implementation for User Story 9

- [ ] T080 [P] [US9] Implement audit keys and values in `NS/audit.go` with `audit_test.go` per contracts/admission-behavior.md "Audit annotations" and R17: `<admit|validate>_round_<r>_index_<i>` keys under the fixed prefix, JSON values, changed-field paths from JSON-patch `path`/`from` pointers de-duplicated and capped at 50, prefixed keys for webhook-returned annotations
- [ ] T081 [US9] Record audit annotations from `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go` for every call, every config skipped by pause (T072) and every discarded Namespace-object response (T078); never copy patch contents (depends on T080)

**Checkpoint**: All nine stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Proof of the cross-story guarantees, documentation that ships in-tree, and the full verification run

- [ ] T082 [P] Add `BenchmarkNoCoverage` in `NS/index_test.go` for the no-config path through plugin early exits and lookup (SC-007, quickstart.md section 4): no allocation that grows with the number of namespaces or configs
- [ ] T083 [P] Add a feature-tagged e2e in `test/e2e/apimachinery/namespaced_webhook.go` (feature label added in `test/e2e/feature/feature.go`): a namespace `admin` registers a validating and a mutating config against an in-cluster webhook Service, sees a denial, a mutation and a pause
- [ ] T084 [P] Add `IT/namespaced_guardrails_test.go` for SC-002: run one request matrix (Pods, Deployments, RoleBindings, Namespaces; allowed and denied by a cluster-level webhook, a ValidatingAdmissionPolicy and Pod Security) with the gate off and with the gate on plus hostile namespaced configs (matching `*`, paused, `Ignore`, mutating), and require identical cluster-level decisions
- [ ] T085 [P] Carry the five statements under plan.md "Things user documentation must say" into the godoc of the new types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and of the operator kind in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go`, and into the `--namespaced-admission-webhook-config` help text in `pkg/kubeapiserver/options/admission.go`
- [ ] T086 Sweep `NS/` and `pkg/controlplane/controller/namespacedwebhookstatus/` for FR-020: no Secret value in any log call at any verbosity, error, event, metric label, status or audit value; add a unit test in `NS/secrets_test.go` that fails if the token type formats to its value
- [ ] T087 Run `make update`, then `make verify`; fix what they report at the source (types, tags, boilerplate), never in generated files
- [ ] T088 Run every command in quickstart.md section 1 and the walk-through in section 2; confirm each row of section 3 maps to a passing test (T023 to T084) and note any gap in the pull request description, together with the six **REVIEW** decisions from research.md (R1, R9, R10, R11, R13, R18) and the AI-use disclosure `AGENTS.md` asks for

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks every story. Inside it: T004 → T006 → T007/T009 → T010; T011 → T012 → T013 → T014/T015; T010 + T015 → T016 → T017/T018 → T019 → T020 → T022 → T023
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after US1 (hardens the dispatch path US1 creates). Ships with US1
- **US3 (Phase 5)**: after US1; T049 also needs T043
- **US4 (Phase 6)**: after US1. Mutating coverage of team namespaces additionally needs US3
- **US5 (Phase 7)**: after US1 and T041 (redirects). Team-published credentials need US4
- **US6 (Phase 8)**: after US1. Condition reasons for Team and credentials are only reachable once US4 and US5 are in; until then the stubs report them as not honoured
- **US7 (Phase 9)**: after US1; T073 needs T064 and T066 (US6)
- **US8 (Phase 10)**: after US3; the discard event needs T063 and T066 (US6)
- **US9 (Phase 11)**: after US1; `mutated`/`changedFields` need US3, `SkippedPaused` needs US7, `Discarded` needs US8
- **Polish (Phase 12)**: after the stories being shipped

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬→ US2  (MVP = US1 + US2)
                            ├→ US3 ──→ US8
                            ├→ US4 ──→ (team publication in US5)
                            ├→ US5
                            ├→ US6 ──→ (gauge in US7, discard event in US8)
                            ├→ US7
                            └→ US9  (full result set needs US3, US7, US8)
```

Every story after US1 depends on US1's dispatch machinery; that dependency is inherent in the feature, not an ordering choice. US3, US4, US5, US6 and US7 are independent of each other apart from the parenthesised items.

### Within Each User Story

- Integration tests first; they fail until the story's implementation tasks are done
- Unit tests are written in the same task as the code they cover
- `policy.go`, `index.go`, `client.go`, `errors.go` and the two dispatchers are each edited by several stories: tasks on the same file are never marked [P] against each other and must be applied in task order
- The two extractions (T026, T047) are separate commits with the existing suites unchanged

### Parallel Opportunities

- Phase 2: T005, T008 alongside T004 to T009; T011 to T015 (operator settings) alongside T004 to T010 (API types); T017 with T018; T021 any time after T010
- US1: T024, T025 together; T027, T029, T035, T036 together once Foundational is done
- US2: T038 to T040 together
- US3: T045, T046, T048 together
- US5: T056, T057 together
- US6: T060, T061, T063, T064, T068 together
- US7: T069, T073, T074 together (T073 after T070)
- US8: T076, T077 together; US9: T079, T080 together
- After US2, separate people can take US3, US4, US5, US6 and US7, coordinating on the shared files listed above
- Polish: T082 to T085 together

---

## Parallel Example: User Story 1

```bash
# Integration tests for User Story 1:
Task: "Integration tests in test/integration/apiserver/admissionwebhook/namespaced_validating_test.go"
Task: "Integration test in test/integration/apiserver/admissionwebhook/namespaced_rbac_test.go"

# Independent implementation files for User Story 1:
Task: "Destination policy and resolving dialer in .../webhook/namespaced/destination.go"
Task: "Message formats in .../webhook/namespaced/errors.go"
Task: "Gated RBAC rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "kubectl create nvwc|nmwc in staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go"
```

## Parallel Example: User Story 6

```bash
Task: "Call-outcome sink in .../webhook/namespaced/outcome.go"
Task: "Duration and rejection metrics in .../webhook/namespaced/metrics.go"
Task: "Describers in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1
4. Phase 4: US2
5. **Stop and validate**: T024, T025, T038 to T040 pass; quickstart.md section 2 steps 1, 2, 5, 6

The MVP is US1 **and** US2. spec.md says of US2 "It ships with Story 1 or not at all", and plan.md delivers phases 3 and 4 together; US1 alone must not be merged as a usable feature. Because the gate is alpha and off by default, US1 can still land first as a reviewable increment.

### Incremental Delivery

1. Setup + Foundational: kinds served and validated, nothing dispatched
2. US1 + US2: validating webhooks for one namespace, isolation proven (MVP)
3. US3: mutating webhooks
4. US4: Team scope; US5: credentials; US6: status, events, metrics, describe (any order)
5. US7: pause; US8: Namespace stamping; US9: audit
6. Polish: benchmark, e2e, SC-002 matrix, `make verify`

Each increment is behind the gate and leaves the tree green. Until its story lands, `scope: Team`, `authSecretRef` and pause are fail-closed (T016), and Namespace objects are never sent to a namespaced webhook (T032, T049), so no intermediate state is more permissive than the final one.

### Parallel Team Strategy

1. Two people on Foundational: API types and registry (T004 to T010, T017 to T019) and operator settings and policy (T011 to T016)
2. US1 and US2 by the same people, in order
3. Then split: US3 → US8; US4 + US5; US6 + US7; US9 last

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- Decisions made while generating this list (nobody was available to ask):
  - **Tests are included**, as integration tasks per story plus unit tests inside implementing tasks, because plan.md, research.md R21 and quickstart.md section 3 ask for them. Strict test-first is applied to the integration tests only
  - **Tasks implement research.md as written**, including the six **REVIEW** decisions (R1, R9, R10, R11, R13, R18). If a reviewer overrules one, the affected tasks are: R1 → T002, T004; R9 → T027, T028, T041, T059; R10 → T042, T044; R11 → T057, T058; R13 → T009, T031; R18 → T015, T043
  - **`kubectl create nvwc|nmwc` is in US1** (it is the story's user action and quickstart.md uses it there), describers in US6 and `kubectl admission pause` in US7; plan.md lists all three under one delivery phase
  - **Built-in protected resources are enforced from US1** (US1.6 needs the two config kinds skipped); operator additions and the excluded virtual resources follow in US2
  - **Fail-closed stubs in T016** so that fields accepted by the API but belonging to later stories are never silently honoured or silently ignored
  - **US2.5** (Namespace mutation of a Pod Security label) is tested in US8 (T076), where Namespace objects first reach a namespaced webhook; before US8 it holds because they never do
  - **Documentation** (T085) goes into type godoc and flag help in this repository; website documentation is a separate repository and out of scope here
- `.specify/memory/constitution.md` is an unfilled template; the repository rules in `AGENTS.md` are the applicable constraints, including its commit-message rules (no `@mentions`, no `fixes #`, no `Co-authored-by:`) and squashing review fixes into the commits they fix
- Constrained fields are cited as data-model.md `Entity.field`; the constraint text lives there and in the contracts, not in this file
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
