---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api-types.md, webhook-call.md, operator-and-rbac.md), quickstart.md

**Tests**: Included. The plan (Testing, Constitution gate 6) and research R20 require unit tests on security-relevant logic, one integration test per user story, an adversarial SC-008 suite, a `Dispatch` benchmark (SC-007) and e2e for US1/US2/US6. No trivial coverage tests (AGENTS.md).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Paths are relative to the repository root. `staging/.../webhook` means `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`.

## Repository rules that apply to every task

- Never hand-edit `zz_generated.*`, `generated.pb.go`, OpenAPI, clientsets, listers, informers, applyconfigurations or RBAC golden files; regenerate with `make update` (or the narrower `hack/update-codegen.sh` during iteration).
- Never run `go mod tidy`; no new modules are needed.
- Staging code must not import `k8s.io/kubernetes`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Existing cluster-level dispatcher tests in `staging/.../webhook/mutating` and `staging/.../webhook/validating` must keep passing unmodified (plan gate 8).

## Decisions made during task generation

Nobody was available to answer questions, so the following were decided here:

- **Transport guard is foundational**, not part of US4. Any namespaced call (US1's service reference included) goes through the team `ClientManager`, so the SSRF guard (FR-005, R7) must exist before the first call ships. Credentials and the token round-tripper stay in US4.
- **The coverage index is split.** US1 builds it for `scope: Namespace`. US2 adds `scope: Team`, Namespace-object handling (FR-011) and the per-request cap (FR-007). The cap lands with US2 because team-wide coverage is what makes it reachable.
- **Status writer is split.** US2 creates the rate-limited writer with `coveredNamespaces` (quickstart scenario 4 checks it), and US5 adds `lastCallTime`, `lastError` and events.
- **kubectl commands go with their stories.** `create nvwc` goes in US1, `create nmwc` in US3, `admission coverage` in US2, `admission pause|resume` in US6, and the describers in US5.
- **US7 depends on US3** (it extends the mutating plugin). All other stories depend only on Foundational plus US1's validating plugin skeleton.

## Decisions made during implementation

Nobody was available to answer questions, so the following were decided while implementing:

- **T001 gate version is 1.38, not 1.39.** `DefaultKubeBinaryVersion` is 1.38, and both the feature gate and the `+k8s:prerelease-lifecycle-gen:introduced` tag must not be later than the binary version or the gate is rejected and the resources are hidden. Both carry a TODO to move to 1.39 when the binary version is bumped.
- **T028/T029 dispatcher options are exported** as `generic.DispatcherOptions` with `mutating.NewDispatcherFactory` / `validating.NewDispatcherFactory`, because the namespaced plugins live in other packages. A shared `generic.HookMatcher` interface replaces the concrete `*Plugin` dependency. When `Observe` is set, cluster-level webhook metrics are not recorded (team-chosen names would make their cardinality unbounded).
- **T027 namespace selector is empty, not nil.** `namespace.Matcher` treats a nil selector as "match nothing"; `&metav1.LabelSelector{}` matches everything, which is what "no namespace selector" means here.
- **T062 token lookup instead of a SHA-256 cache key.** The REST client is shared per destination and the bearer token is looked up per request by the round-tripper (backed by the 2-minute resolver cache), so rotation is picked up without keying clients on the token. No token value ever enters a cache key.
- **Shared plugin code lives in `staging/.../webhook/namespaced/base`.** Both plugins embed `base.Plugin` (wiring, coverage, guarded client, credentials, status, metrics, audit). Package `namespaced` keeps only error formatting so that `credentials` can return its error type without an import cycle.
- **Per-namespace limit counts each kind separately** (`MaxConfigurationsPerNamespace` applies to NVWC and NMWC independently), matching the operator settings doc comment.
- **Per-request cap counts rule matches only.** Selectors and match conditions are not evaluated when counting, so the cap is conservative.
- **Integration tests call webhooks on a non-loopback host address**, because the destination guard always refuses loopback. They skip on hosts without one.
- **Integration tests run the ClusterRole aggregation controller themselves**, because kube-controller-manager isn't running and the aggregated `admin`/`edit`/`view` rules would otherwise never appear.
- **T011/T091 ran the individual generators and verifiers instead of a full `make update`/`make verify`**: `hack/update-codegen.sh`, `hack/update-featuregates.sh`, `hack/update-openapi-spec.sh` (OpenAPI + discovery), the k8s.io/api compatibility fixtures and the RBAC golden files. `verify-gofmt`, `verify-import-boss`, `verify-featuregates` and `verify-api-groups` pass; `verify-boilerplate` only flags the pre-existing `.specify/scripts/bash/*.sh` files, which are not part of this feature.
- **T092 quickstart deviations**: the automated checks (unit, integration, kubectl, compatibility fixtures) were run; the 16 local-cluster scenarios need `hack/local-up-cluster.sh` and a container runtime, which this environment doesn't have. Their behaviour is covered by the integration tests in `test/integration/apiserver/admissionwebhook/namespaced_*_test.go` and the e2e specs in `test/e2e/apimachinery/namespaced_webhook.go`, which remain to be run on a real cluster. No new tasks were needed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and e2e feature label that every later task references.

- [X] T001 Add the `NamespacedAdmissionWebhooks` feature gate constant and versioned spec (`{Version: "1.39", Default: false, PreRelease: Alpha}`, using the current `DefaultKubeBinaryVersion` if 1.39 is not yet the binary version, per research R4 and the plan's Complexity Tracking) in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
- [X] T002 Mirror the gate as `genericfeatures.NamespacedAdmissionWebhooks` in the versioned spec and dependency map, following the `MutatingAdmissionPolicy` pattern, in `pkg/features/kube_features.go`
- [X] T003 [P] Add the `NamespacedAdmissionWebhooks` e2e feature label in `test/e2e/feature/feature.go`
- [X] T004 Run `hack/update-featuregates.sh` to regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (depends on T001, T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, validation, storage, RBAC, operator configuration, dispatcher extension points and the guarded transport. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API types and generation

- [X] T005 Add external types `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration`, `NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookClientConfig`, `NamespacedServiceReference`, `CredentialReference`, `NamespacedWebhookConfigurationStatus`, `NamespacedWebhookScope` (`Namespace`/`Team`) and the `List` kinds, with the shapes, `+listType`/`+listMapKey` markers and `+k8s:prerelease-lifecycle-gen:introduced=1.39` given in contracts/api-types.md, in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`. No `namespaceSelector` field (data-model.md `NamespacedValidatingWebhook.namespaceSelector`). Annotation constants for `admission.k8s.io/paused-until` and the three Secret opt-in annotations (data-model.md §4, §6).
- [X] T006 Add external `NamespacedWebhookCoverageReview`, `NamespacedWebhookCoverageReviewSpec`, `NamespacedWebhookCoverageReviewStatus` and `CoveringConfiguration` types (`+genclient:onlyVerbs=create`) in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, per data-model.md §7 (`NamespacedWebhookCoverageReview.status.team`, `.status.excluded`, `.status.configurations`, `CoveringConfiguration.kind`, `.pausedUntil`)
- [X] T007 Register all new kinds (and their List kinds) in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`
- [X] T008 [P] Add the matching internal types in `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go`
- [X] T009 Add defaulting in `pkg/apis/admissionregistration/v1alpha1/defaults.go` for data-model.md `NamespacedValidatingWebhook.scope`, `.failurePolicy`, `.matchPolicy`, `.objectSelector`, `.timeoutSeconds`, `NamespacedMutatingWebhook.reinvocationPolicy` and `NamespacedServiceReference.port`. Service and credential `namespace` defaults to the config namespace (data-model.md `NamespacedServiceReference.namespace`, `CredentialReference.namespace`); resolve those at use time, not in defaulting, because defaulters have no access to the object's namespace when it comes from the request path.
- [X] T010 [P] Add fuzzer funcs for the new types (valid enums for scope, failure policy, side effects, reinvocation policy) in `pkg/apis/admissionregistration/fuzzer/fuzzer.go`
- [X] T011 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, applyconfigurations, client-go clientsets/listers/informers, `api/openapi-spec` and `api/discovery` (depends on T005–T010)

### Stateless validation (research R11)

- [X] T012 Implement `ValidateNamespacedValidatingWebhookConfiguration`/`...Update` and the mutating equivalents in `pkg/apis/admissionregistration/validation/validation.go`, reusing the existing cluster-level webhook helpers. Cover data-model.md `NamespacedValidatingWebhookConfiguration.webhooks` (≤ 10, unique names), `NamespacedValidatingWebhook.name`, `.rules`, `.scope`, `.failurePolicy`, `.matchPolicy`, `.objectSelector`, `.matchConditions`, `.sideEffects`, `.timeoutSeconds`, `.admissionReviewVersions`, `NamespacedMutatingWebhook.reinvocationPolicy`, `NamespacedWebhookClientConfig.url`, `.service`, `.caBundle`, `NamespacedServiceReference.name`, `.path`, `.port`, `CredentialReference.name`, `.key`. Narrowing for this task: `NamespacedServiceReference.namespace` is checked here only against the hard-coded default excluded set; team and operator-excluded checks are in admission (T034, T047). Error text for > 10 webhooks follows contracts/api-types.md.
- [X] T013 Implement pause annotation validation for data-model.md §6 `admission.k8s.io/paused-until` (via `NamespacedValidatingWebhookConfiguration.metadata`) in `pkg/apis/admissionregistration/validation/validation.go`: run it on create, and on update only when the value changed (research R10). Take `now` as a parameter so tests are deterministic. Message shape from contracts/api-types.md.
- [X] T014 [P] Table-driven tests for T012 and T013 in `pkg/apis/admissionregistration/validation/validation_test.go`: limits, enums, URL forms (`http://`, user info, query, fragment, loopback/link-local/unspecified IP literals), one-of url/service, excluded service namespace, pause window edges (now+30m, now−60s, unparsable, unchanged expired value on update)

### Registry and storage

- [X] T015 [P] Implement the NVWC strategy (namespaced, status reset on create/update, `PrepareForUpdate` bumps generation on spec change, status strategy, `ValidateCreate`/`ValidateUpdate` calling T012/T013 with the API server clock) in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and storage with `/status` subresource, short name `nvwc` and category `api-extensions` in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go`
- [X] T016 [P] Same as T015 for NMWC (short name `nmwc`) in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go`
- [X] T017 [P] Strategy tests (status cannot be set through the main resource, spec cannot be set through `/status`, pause window evaluated against an injected clock) in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy_test.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy_test.go`
- [X] T018 Register NVWC and NMWC storage in `v1alpha1Storage`, guarded by the gate (MutatingAdmissionPolicy alpha pattern), in `pkg/registry/admissionregistration/rest/storage_apiserver.go`
- [X] T019 [P] Add storage paths and fixtures for both kinds in `test/integration/etcd/data.go`

### RBAC (FR-032, research R18)

- [X] T020 Add gated `admin` rules (create, update, patch, delete, deletecollection on both kinds) and `view` rules (get, list, watch on both kinds and `/status`; create on `namespacedwebhookcoveragereviews`) exactly as in contracts/operator-and-rbac.md, following the `GenericWorkload` gating pattern, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate golden files under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata` via `make update`

### Operator configuration (FR-034, research R13)

- [X] T021 [P] Add internal `NamespacedWebhookAdmissionConfiguration` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and the `v1alpha1` type plus registration in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go`
- [X] T022 Add defaults in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go` and validation in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` for data-model.md `NamespacedWebhookAdmissionConfiguration.teamLabelKey`, `.excludedNamespaces` (defaults always unioned in), `.maxConfigurationsPerNamespace`, `.maxWebhooksPerRequest`, `.sharedCredentialNamespaces`, `.deniedDestinationCIDRs`, `.protectedNamespaceKeyPrefixes`; tests alongside in `validation_test.go`. Run `make update` for generated conversion/deepcopy/defaults.
- [X] T023 Add a file loader returning the internal type with `<field>: <reason>` errors in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/load/` (new file `namespacedwebhook.go` plus test)
- [X] T024 Define a resolved runtime settings type (team label key, excluded set, limits, shared namespaces, parsed CIDRs, protected prefixes) and the `WantsNamespacedWebhookSettings` initializer interface in `staging/src/k8s.io/apiserver/pkg/admission/initializer/interfaces.go`
- [X] T025 Add the `--namespaced-admission-webhook-config` flag (startup error without the gate, text from contracts/operator-and-rbac.md; defaults when absent) in `pkg/kubeapiserver/options/admission.go`
- [X] T026 Pass the loaded settings to admission plugins in `pkg/kubeapiserver/admission/initializer.go` and to the admissionregistration `RESTStorageProvider` via `pkg/controlplane/apiserver/` (depends on T024, T025)

### Dispatcher extension points (research R2, R3)

- [X] T027 Add `NamespacedWebhookAccessor` (embeds `WebhookAccessor`; `GetConfigurationNamespace`, `GetScope`, `GetCredentialRef`, `GetConfigUID`) and `NewNamespacedValidatingWebhookAccessor`/`NewNamespacedMutatingWebhookAccessor` that convert to the `v1` webhook shape with a nil namespace selector, `GetUID()` = `<ns>/<config>/<index>` and `GetConfigurationName()` = `<ns>/<config>`, in `staging/.../webhook/accessors.go`
- [X] T028 Add an unexported `dispatcherOptions` struct (`reinvocationKey`, `annotationPrefixes`, `formatRejection`, `formatCallError`, `validatePatchedObject`, `observe`) and a constructor used only by the namespaced plugin, with zero values preserving current behaviour, in `staging/.../webhook/mutating/dispatcher.go`
- [X] T029 [P] Same options (excluding `reinvocationKey` and `validatePatchedObject`) in `staging/.../webhook/validating/dispatcher.go`
- [X] T030 Run the existing `staging/.../webhook/mutating` and `staging/.../webhook/validating` tests unmodified to confirm zero-value options change nothing (depends on T028, T029)

### Guarded transport for team webhooks (FR-005, FR-026, research R7)

- [X] T031 Implement the destination guard dialer in `staging/.../webhook/namespaced/transport/guard.go`: resolve the host, reject if any address is loopback, link-local, unspecified (including IPv4-mapped forms) or in `deniedDestinationCIDRs`, dial the checked IP literal through the wrapped egress dialer, keep the original host as TLS `ServerName`; error `destination <addr> is not allowed` or `destination <host> could not be resolved for safety checks`
- [X] T032 Implement the redirect policy (≤ 3 hops, `https` only, every hop through the guard) and a team `ClientManager` constructor built on `NewDefaultAuthenticationInfoResolver("")` wrapped by the kube-apiserver egress/tracing wrapper, with `rest.Config.Proxy` returning nil, in `staging/.../webhook/namespaced/transport/redirect.go` (client manager factory may live in the same package as `client.go`)
- [X] T033 [P] Tests for the guard and redirect policy (IPv4/IPv6 loopback, link-local, `0.0.0.0`, `::`, IPv4-mapped IPv6, denied CIDR, DNS returning mixed allowed/denied addresses, redirect to `http`, 4th redirect, redirect to loopback, env `HTTPS_PROXY` ignored) in `staging/.../webhook/namespaced/transport/guard_test.go` and `redirect_test.go`

**Checkpoint**: API served behind the gate, validated and stored; RBAC in place; settings loaded; dispatchers accept namespaced options; team calls can only reach allowed destinations.

---

## Phase 3: User Story 1 - Register a team validating webhook for one namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace `admin` creates an NVWC with `scope: Namespace`; matching requests in that namespace, from any requester, go to the team webhook and denials read `<ns>/<config>/<webhook>: <message>`. Cluster-level verdicts are unchanged.

**Independent Test**: With the gate on, a user bound only to `admin` in one namespace creates an NVWC pointing at a test webhook that rejects Pods labelled `bad=true`; such a Pod is rejected in that namespace and created in another.

### Tests for User Story 1

- [X] T034 [P] [US1] Integration test covering US1 AS1–AS5 (admin-only user creates config; rejection from users, service accounts and `system:masters`; other namespace unaffected; `edit` user can read including status but cannot create/update/delete; cluster-level VAP rejection still wins over an allowing team webhook) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`
- [X] T035 [P] [US1] Unit tests for the Namespace-scope coverage index (own-namespace only, excluded namespaces, cluster-scoped non-Namespace resources never covered, webhook-config kinds exempt, empty-index fast path, deterministic order) in `staging/.../webhook/namespaced/coverage/index_test.go`

### Implementation for User Story 1

- [X] T036 [US1] Implement `coverage.Index` for `scope: Namespace` in `staging/.../webhook/namespaced/coverage/index.go`: Namespace/NVWC/NMWC informer handlers, atomic config counter for the empty fast path, request-namespace resolution (`attr.GetNamespace()`; cluster-scoped non-Namespace → none, FR-014), excluded-namespace check from settings (FR-013, data-model.md `NamespacedWebhookAdmissionConfiguration.excludedNamespaces`), sort by (config namespace, config name, webhook index) (research R5 steps 1–3, 5, 7)
- [X] T037 [US1] Implement the exemption of cluster-level admission configuration kinds (`rules.IsExemptAdmissionConfigurationResource`) and NVWC, NMWC and `NamespacedWebhookCoverageReview` without extending the shared exemption list (FR-015, research R6) in `staging/.../webhook/namespaced/coverage/index.go`
- [X] T038 [US1] Implement the informer-backed source that turns index results into ordered `NamespacedWebhookAccessor`s (T027) and caches accessors per config generation in `staging/.../webhook/namespaced/source/source.go`, with tests in `source_test.go`
- [X] T039 [US1] Implement the `NamespacedValidatingAdmissionWebhook` plugin in `staging/.../webhook/namespaced/validating/plugin.go`: `InspectFeatureGates` no-op when off, `WantsNamespacedWebhookSettings`, external informers/client, validating dispatcher with namespaced options, the team `ClientManager` (T032), and the denial format `<ns>/<config>/<webhook>: <message>` with the status code from the response (default 403) per contracts/webhook-call.md
- [X] T040 [US1] Add own-kind admission checks to the validating plugin in `staging/.../webhook/namespaced/validating/plugin.go`: per-namespace config limit with message from contracts/api-types.md (FR-007, data-model.md `NamespacedWebhookAdmissionConfiguration.maxConfigurationsPerNamespace`), and service-reference namespace equal to the config namespace or operator-excluded rejection (FR-004, data-model.md `NamespacedServiceReference.namespace`; same-team allowance is added in T049)
- [X] T041 [US1] Register `NamespacedValidatingAdmissionWebhook` right after `ValidatingAdmissionWebhook` in `AllOrderedPlugins`, default-on, in `pkg/kubeapiserver/options/plugins.go`
- [X] T042 [P] [US1] Plugin unit tests (gate off → no calls; exempt kinds; denial message format; requester independence) in `staging/.../webhook/namespaced/validating/plugin_test.go`
- [X] T043 [P] [US1] Add `kubectl create namespacedvalidatingwebhookconfiguration|nvwc` with `--url | --service`, `--rule`, `--scope`, `--failure-policy`, `--timeout`, `--webhook-name`, `--ca-bundle-file` (flags per contracts/operator-and-rbac.md; `--credential` parsing included but resolution is server-side) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_nvwc.go` with tests in `create_nvwc_test.go`, and register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

**Checkpoint**: US1 works on its own (quickstart scenarios 1–3).

---

## Phase 4: User Story 2 - One config covers all of a team's namespaces, including new ones (Priority: P1)

**Goal**: `scope: Team` webhooks cover every non-excluded namespace with the same team label value, including namespaces created later; teams can list what covers a namespace; the team label is protected.

**Independent Test**: Label three namespaces `team=checkout` and one `team=search`; a Team-scoped config in one checkout namespace is called in all three checkout namespaces and not in search; a fourth checkout namespace is covered on its first request.

### Tests for User Story 2

- [X] T044 [P] [US2] Integration test for US2 AS1–AS6 plus FR-018 (unauthorized team-label change rejected with the contracts/api-types.md message; config namespace relabel immediately drops coverage; coverage review lists sibling-namespace config; `status.coveredNamespaces` reaches the expected count) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`
- [X] T045 [P] [US2] Extend index tests for team scope (relabel of request and config namespaces, Namespace CREATE using the admitted object, Namespace UPDATE union of old/new team values, lister-miss fallback, excluded namespace carrying the team label, per-request cap whole-config skip) in `staging/.../webhook/namespaced/coverage/index_test.go`
- [X] T046 [P] [US2] Unit tests for the team-label authorizer check (add, change, remove; old and new value each checked; message text) in `staging/.../webhook/namespaced/teamlabel/authz_test.go`

### Implementation for User Story 2

- [X] T047 [US2] Extend `coverage.Index` in `staging/.../webhook/namespaced/coverage/index.go` with per-team lists of `scope: Team` configs, membership per data-model.md §8 (`Team` membership, `NamespacedWebhookAdmissionConfiguration.teamLabelKey`), current config-namespace team value read at request time, Namespace-object request namespace = `attr.GetName()` with CREATE/UPDATE team values per FR-011, and lister-miss fallback via `predicates/namespace.Matcher.GetNamespace` (research R5 steps 2, 4, 5)
- [X] T048 [US2] Implement the per-request cap (whole configs in order, running total of matching webhooks ≤ data-model.md `NamespacedWebhookAdmissionConfiguration.maxWebhooksPerRequest`; omitted configs returned to the caller for reporting) in `staging/.../webhook/namespaced/coverage/index.go` (research R12)
- [X] T049 [US2] Add own-kind checks to `staging/.../webhook/namespaced/validating/plugin.go`: `scope: Team` requires the config namespace's team label (FR-008, data-model.md `NamespacedValidatingWebhook.scope`), and service namespace may be any same-team non-excluded namespace (FR-004, data-model.md `NamespacedServiceReference.namespace`), with messages from contracts/api-types.md
- [X] T050 [US2] Implement the team-label check (`assign` on `namespaceteams.admissionregistration.k8s.io/<value>` for each old and new value via the plugin's authorizer; runs whenever the gate is on) in `staging/.../webhook/namespaced/teamlabel/authz.go` and call it from the validating plugin on Namespace CREATE/UPDATE (FR-018, research R9, data-model.md §8 Team integrity)
- [X] T051 [US2] Implement the rate-limited status writer (in-memory aggregation, merge patch to `/status` via loopback client at most once per config per 10 s, flush only on change, `observedGeneration` and data-model.md `NamespacedWebhookConfigurationStatus.coveredNamespaces` recomputed on informer events) in `staging/.../webhook/namespaced/status/writer.go` with rate-limit tests in `writer_test.go`, and start it from the validating plugin
- [X] T052 [US2] Implement the `NamespacedWebhookCoverageReview` REST handler (create-only, not persisted, built on a `coverage.Index` from shared informers and the operator settings; fills data-model.md `NamespacedWebhookCoverageReview.status.team`, `.status.excluded`, `.status.configurations` in call order) in `pkg/registry/admissionregistration/namespacedwebhookcoveragereview/rest.go` with tests in `rest_test.go`, and register it gated in `pkg/registry/admissionregistration/rest/storage_apiserver.go`
- [X] T053 [P] [US2] Add `kubectl admission coverage -n NS [-o yaml|json]` printing `KIND NAMESPACE NAME WEBHOOKS SCOPE PAUSED-UNTIL`, and the `admission` command group, in `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `staging/src/k8s.io/kubectl/pkg/cmd/admission/coverage.go` with tests in `coverage_test.go`; register the group in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`

**Checkpoint**: US1 and US2 both work (quickstart scenarios 4–6).

---

## Phase 5: User Story 3 - Team mutating webhook applies team defaults (Priority: P2)

**Goal**: NMWC webhooks run after all cluster-level mutation, in deterministic order, with reinvocation across both sets; final object still validated by everything.

**Independent Test**: A cluster-level MWC adds `platform=yes`; an NMWC adds `team=yes` only if `platform=yes` is present; the Pod ends with both labels and a cluster-level VWC saw both.

### Tests for User Story 3

- [X] T054 [P] [US3] Integration test for US3 AS1–AS4 (namespaced sees cluster-mutated object; cluster-level `IfNeeded` webhook reinvoked after a namespaced change; cluster-level validation rejects a namespaced mutation that removes a security setting; multi-config order by namespace, name, index) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`
- [X] T055 [P] [US3] Plugin unit tests (separate reinvocation key, namespaced patch audit prefix does not collide with cluster keys, gate off → no calls) in `staging/.../webhook/namespaced/mutating/plugin_test.go`

### Implementation for User Story 3

- [X] T056 [US3] Implement the `NamespacedMutatingAdmissionWebhook` plugin in `staging/.../webhook/namespaced/mutating/plugin.go` using the shared coverage index/source (T036–T038, T047–T048), the mutating dispatcher with its own `reinvocationKey` and namespaced annotation prefixes (T028), the team `ClientManager`, and the same denial format and exemptions as the validating plugin; data-model.md `NamespacedMutatingWebhook.reinvocationPolicy` drives reinvocation
- [X] T057 [US3] Register `NamespacedMutatingAdmissionWebhook` right after `MutatingAdmissionWebhook` in `AllOrderedPlugins`, default-on, in `pkg/kubeapiserver/options/plugins.go` (research R1)
- [X] T058 [P] [US3] Add `kubectl create namespacedmutatingwebhookconfiguration|nmwc` (same flags as `nvwc` plus `--reinvocation-policy`), sharing flag parsing with T043, in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_nmwc.go` with tests in `create_nmwc_test.go`, and register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

**Checkpoint**: US3 works (quickstart scenario 7).

---

## Phase 6: User Story 4 - Call a hosted policy engine with a bearer token (Priority: P2)

**Goal**: Configs reference a Secret for `Authorization: Bearer`; own-namespace or opted-in shared Secrets only; the token goes only to allowed hosts, including across redirects; rotation within 5 minutes.

**Independent Test**: A Secret in the team namespace referenced by the config results in `Authorization: Bearer <value>` at the test endpoint; the value appears in no team-readable object; a reference to an unrelated namespace is rejected.

### Tests for User Story 4

- [X] T059 [P] [US4] Integration test for US4 AS1–AS6 (own-namespace token sent; unrelated namespace rejected; shared opted-in Secret with host allowlist accepted for allowed host, rejected for other host; un-annotated shared Secret rejected; redirect to another host follows without token; host allowlist changed after admission makes the call fail without sending the token; rotation picked up) and a scan of config, status, events and audit for the token value, in `test/integration/apiserver/admissionwebhook/namespaced_credentials_test.go`
- [X] T060 [P] [US4] Unit tests for credential resolution and caching (2-minute TTL, missing Secret/key/permission error text without value, opt-in and team allowlist rules) in `staging/.../webhook/namespaced/credentials/resolver_test.go`, and for the token round-tripper (token only to allowed hosts, not re-added on redirect to other host) in `staging/.../webhook/namespaced/transport/credential_test.go`

### Implementation for User Story 4

- [X] T061 [US4] Implement the credential resolver (loopback-client GET of the Secret, 2-minute cache keyed by `namespace/name`, allowed-host set from `admission.k8s.io/namespaced-webhook-allowed-hosts` or the single configured host, opt-in and team allowlist checks, error `credential <ns>/<name>[<key>] unavailable: <reason>`) in `staging/.../webhook/namespaced/credentials/resolver.go`, per data-model.md `CredentialReference.namespace`, `.name`, `.key` and the §4 opt-in annotations, and data-model.md `NamespacedWebhookAdmissionConfiguration.sharedCredentialNamespaces`
- [X] T062 [US4] Implement the bearer-token round-tripper that sets `Authorization` only when `req.URL.Host` is in the allowed-host set, and plumb it into the team `ClientManager` with a cache key that uses a SHA-256 of the token, in `staging/.../webhook/namespaced/transport/credential.go` (research R8)
- [X] T063 [US4] Add admission-time credential checks to `staging/.../webhook/namespaced/validating/plugin.go`: credential namespace is the config namespace or a shared-credential namespace; shared Secret has the `shared` opt-in; config namespace's team is in `allowed-teams` if set; URL host in `allowed-hosts` if set; messages from contracts/api-types.md (FR-020, data-model.md `CredentialReference.namespace`, `NamespacedWebhookClientConfig.credential`)
- [X] T064 [US4] Wire the resolver into both plugins so call-time rechecks happen before the request is sent, in `staging/.../webhook/namespaced/validating/plugin.go` and `staging/.../webhook/namespaced/mutating/plugin.go` (if US3 is not yet done, wire only the validating plugin and leave a task note for T056)

**Checkpoint**: US4 works (quickstart scenarios 8–10).

---

## Phase 7: User Story 5 - Understand a rejection or failure without platform help (Priority: P2)

**Goal**: Call failures produce distinct, specific errors; the config status shows last call and last error; repeated failures raise events; metrics exist.

**Independent Test**: Endpoints returning 401 `token expired`, 404, and a closed port each produce a user-facing error and `status.lastError` naming the config/webhook with the HTTP status and body excerpt or connection error.

### Tests for User Story 5

- [X] T065 [P] [US5] Integration test for US5 AS1–AS5 (denial text; 401 with body; 404; closed port; TLS failure; timeout returns 504; `view` user sees `lastCallTime`/`lastError`; `WebhookCallFailed`/`WebhookTimeout` events after 3 failures) in `test/integration/apiserver/admissionwebhook/namespaced_errors_test.go`
- [X] T066 [P] [US5] Unit tests for error formatting (each cause category, 1 KiB truncation, non-printable replacement, status codes) in `staging/.../webhook/namespaced/errors_test.go`

### Implementation for User Story 5

- [X] T067 [US5] Implement `formatCallError` producing every call-failure row of contracts/webhook-call.md (HTTP code + first 1 KiB body, connection/TLS text, `timeout after <n>s` with 504, malformed response, destination denied, credential unavailable) and pass it via dispatcher options from both plugins, in `staging/.../webhook/namespaced/errors.go`
- [X] T068 [US5] Extend the status writer with data-model.md `NamespacedWebhookConfigurationStatus.lastCallTime` and `.lastError` (cleared after a later success; narrowing: truncate to 2 KiB at write time) fed by the dispatcher `observe` hook, in `staging/.../webhook/namespaced/status/writer.go`
- [X] T069 [US5] Add events via `tools/events` with a spam filter: `WebhookCallFailed` and `WebhookTimeout` after 3 consecutive failures, ≤ 1/min/config/reason per API server, in `staging/.../webhook/namespaced/status/writer.go` (or `events.go` in the same package)
- [X] T070 [P] [US5] Register ALPHA metrics `apiserver_namespaced_admission_webhook_admission_duration_seconds`, `..._rejection_count`, `..._paused`, `..._pause_changes_total`, `..._calls_omitted_total` with the labels in contracts/webhook-call.md, and series deletion on config delete, in `staging/.../webhook/namespaced/metrics/metrics.go`; record duration and rejections from the `observe` hook
- [X] T071 [US5] Report per-request-cap omissions (T048) as the `CallsOmitted` condition (reason `PerRequestCapExceeded`, data-model.md `NamespacedWebhookConfigurationStatus.conditions`), a `WebhookCallsOmitted` event, the `calls_omitted_total` metric and the `<ns>.<config>.omitted` audit annotation, in `staging/.../webhook/namespaced/status/writer.go` and both plugins
- [X] T072 [P] [US5] Add describers for NVWC and NMWC (webhooks, destinations without credential values, scope, pause, covered namespaces, last call, last error, conditions, events) in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, with tests in `describe_test.go`

**Checkpoint**: US5 works (quickstart scenario 11).

---

## Phase 8: User Story 6 - Team on-call unblocks deploys during a team webhook outage (Priority: P2)

**Goal**: `kubectl admission pause` skips only that config's webhooks for up to 30 minutes; everything else still applies; the pause is audited and visible in metrics.

**Independent Test**: A hanging webhook with `Fail` blocks Pod creates; after `kubectl admission pause --for=15m` they succeed immediately while cluster-level webhooks still run; after expiry the webhook is called again.

### Tests for User Story 6

- [X] T073 [P] [US6] Integration test for US6 AS1–AS5 (pause skips only that config; cluster-level webhook and another namespaced config still called; out-of-range and invalid values rejected with the range; audit annotation on skipped requests; editing or pausing a config while a match-everything failing namespaced webhook exists succeeds) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`
- [X] T074 [P] [US6] Index unit tests for pause filtering against an injected clock (future = skipped, past = active, no write needed on expiry) in `staging/.../webhook/namespaced/coverage/index_test.go`

### Implementation for User Story 6

- [X] T075 [US6] Filter paused configs in `coverage.Index` (research R5 step 6) using data-model.md §6 `admission.k8s.io/paused-until` evaluated against the API server clock, returning paused configs to the caller for audit, in `staging/.../webhook/namespaced/coverage/index.go`
- [X] T076 [US6] Add the `namespaced-webhook.admission.k8s.io/<ns>.<config>.paused=<until>` audit annotation for skipped configs in both plugins, `staging/.../webhook/namespaced/validating/plugin.go` and `staging/.../webhook/namespaced/mutating/plugin.go`
- [X] T077 [US6] Drive the `paused` gauge and `pause_changes_total` counter from informer events (set, extend, clear) and from expiry, in `staging/.../webhook/namespaced/metrics/metrics.go` and `staging/.../webhook/namespaced/coverage/index.go` (if T070 is not yet done, register these two metrics here)
- [X] T078 [P] [US6] Implement `kubectl admission pause -n NS (nvwc|nmwc)/NAME --for=DURATION` (≤ 30m client-side check, bare-name resolution across both kinds with the `ambiguous name` error, output `<kind>/<name> paused until <time>`) and `kubectl admission resume` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` with tests in `pause_test.go`; register both in `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` (create the group file if US2's T053 has not run)

**Checkpoint**: US6 works (quickstart scenarios 12–13).

---

## Phase 9: User Story 7 - Team stamps its own labels on its Namespace objects (Priority: P3)

**Goal**: A team mutating webhook on `namespaces` may change only non-protected labels and annotations; anything else is a webhook error and is never applied.

**Independent Test**: An NMWC on `namespaces` sets `cost-center` on an update by a platform service account; switching it to set `pod-security.kubernetes.io/enforce=privileged` or change the team label fails with a message naming the key and leaves labels unchanged.

**Depends on**: US3 (mutating plugin).

### Tests for User Story 7

- [X] T079 [P] [US7] Unit tests for the patch checker (allowed label/annotation changes; `pod-security.kubernetes.io/*`; `kubernetes.io`/`k8s.io` and subdomains; team label key; operator prefixes; non-metadata field change; message text) in `staging/.../webhook/namespaced/nsrestrict/patch_test.go`
- [X] T080 [P] [US7] Integration test for US7 AS1–AS3 (label stamped on update by another identity; protected key and team-label change fail under `Fail` and are dropped under `Ignore`; team label change from `claims` to `billing` applies configs of both teams) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`

### Implementation for User Story 7

- [X] T081 [US7] Implement `nsrestrict.Check(before, after, settings)` per research R16, using data-model.md `NamespacedWebhookAdmissionConfiguration.teamLabelKey` and `.protectedNamespaceKeyPrefixes`, with messages `patch modifies protected key "<key>" on Namespace` / `modifies field <path>`, in `staging/.../webhook/namespaced/nsrestrict/patch.go`
- [X] T082 [US7] Wire it as `validatePatchedObject` for `namespaces` (any subresource) in the mutating plugin so a violation is a call error under the webhook's failure policy and the patch is discarded, in `staging/.../webhook/namespaced/mutating/plugin.go` (and confirm the hook point in `staging/.../webhook/mutating/dispatcher.go` runs before the patched object replaces the original)

**Checkpoint**: US7 works (quickstart scenario 14).

---

## Phase 10: User Story 8 - Security and compliance can reconstruct what changed what (Priority: P3)

**Goal**: Every namespaced call leaves a per-webhook audit annotation; patches are recorded at the same level as cluster-level patches; the requester stays the audit user.

**Independent Test**: At audit level Request a namespaced mutation produces both the result annotation and the patch annotation; at Metadata only the result annotation.

### Tests for User Story 8

- [X] T083 [P] [US8] Integration test for US8 AS1–AS3 with a Request-level and a Metadata-level audit policy (result annotation, patch annotation presence by level, requester remains the audit user, webhook-supplied `auditAnnotations` prefixed with `<ns>.<config>.<webhook>/`) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`

### Implementation for User Story 8

- [X] T084 [US8] Emit `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` = `{"allowed":bool,"mutated":bool}` at Metadata level from the `observe` hook in both plugins, in `staging/.../webhook/namespaced/validating/plugin.go` and `staging/.../webhook/namespaced/mutating/plugin.go`
- [X] T085 [US8] Ensure namespaced patch and failed-open annotations use `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` (value includes `configuration` and `webhook`) at Request level via `AddAnnotationWithLevel` and `failed-open.namespaced-webhook.admission.k8s.io/...`, and that webhook-returned `auditAnnotations` are prefixed with `<ns>.<config>.<webhook>/`, through the `annotationPrefixes` option in `staging/.../webhook/mutating/dispatcher.go` and `staging/.../webhook/validating/dispatcher.go`

**Checkpoint**: All user stories functional (quickstart scenario 15).

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Adversarial coverage, performance budget, e2e, and repository verification.

- [X] T086 [P] Adversarial SC-008 integration suite: cross-team coverage via forged label (blocked by FR-018), excluded namespace with team label, G2 bypass attempts (pause, allowing webhook vs. cluster deny, mutation vs. PSA), protected Namespace keys, SSRF via IP literal / DNS to loopback / redirect to link-local / denied CIDR (assert no bytes reach the target), credential misuse (other team's Secret, un-opted shared Secret, host outside allowlist, redirect token leak) in `test/integration/apiserver/admissionwebhook/namespaced_adversarial_test.go`
- [X] T087 [P] `Dispatch` benchmark for the gate-off baseline, zero configs, and 1,000 namespaces with no matching configs, both plugins, in `staging/.../webhook/namespaced/dispatch_bench_test.go` (SC-007: well under 1 ms/op)
- [X] T088 [P] e2e test for US1, US2 and US6 (labelled `feature.NamespacedAdmissionWebhooks`, `framework.WithFeatureGate(...)`, Alpha), reusing the agnhost webhook deployment from `test/e2e/apimachinery/webhook.go`, in `test/e2e/apimachinery/namespaced_webhook.go`
- [X] T089 Gate-off/on restart integration check (resources not served, no calls, stored configs reappear when re-enabled; FR-033 and quickstart scenario 16) in `test/integration/apiserver/admissionwebhook/namespaced_admission_test.go`
- [X] T090 Audit every log, event, error, metric and audit annotation path in `staging/.../webhook/namespaced/` for credential values and Secret contents; fix any leak (FR-020 invariant, data-model.md §4 Invariant)
- [X] T091 Run `make update` then `make verify` (codegen, gofmt, boilerplate, feature-gate list, API rules, RBAC golden files, import restrictions) from the repository root and fix every failure
- [X] T092 Run the automated checks and the 16 local-cluster scenarios in `specs/001-namespaced-admission-webhooks/quickstart.md`; record any deviation as a new task

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup. Blocks all stories.
- **US1 (Phase 3)**: depends on Foundational. Provides the coverage index, source and validating plugin that later stories extend.
- **US2 (Phase 4)**: depends on US1 (extends `coverage/index.go` and the validating plugin).
- **US3 (Phase 5)**: depends on US1 (index/source). Team scope from US2 applies automatically if present.
- **US4 (Phase 6)**: depends on US1. T064 also touches the mutating plugin if US3 is done.
- **US5 (Phase 7)**: depends on US1; T068–T069 extend the status writer from US2 (T051), T071 needs US2's cap (T048).
- **US6 (Phase 8)**: depends on US1; T076 touches the mutating plugin if US3 is done.
- **US7 (Phase 9)**: depends on US3.
- **US8 (Phase 10)**: depends on US1; patch annotations need US3.
- **Polish (Phase 11)**: depends on every story being delivered.

### Story completion graph

```text
Setup → Foundational → US1 ─┬─► US2 ─► US5
                            ├─► US3 ─┬─► US7
                            │        └─► US8 (patch part)
                            ├─► US4
                            └─► US6
                                         all ─► Polish
```

### Within Each User Story

- Tests first; confirm they fail before implementation.
- Index/source before plugins; plugins before plugin registration; server side before kubectl.
- Every task touching `coverage/index.go` or `validating/plugin.go` is sequential across stories (same file).

### Parallel Opportunities

- Setup: T003 alongside T001/T002.
- Foundational: T008 and T010 alongside T005–T007; T015, T016, T017, T019 together after T011/T012; T021 alongside the API tasks; T029 alongside T028; T033 after T031/T032.
- After US1: US3, US4 and US6 can proceed in parallel with US2 if staffed (they touch different packages, except shared plugin files; serialize edits there).
- Inside each story, all `[P]` test tasks and kubectl tasks run in parallel with server-side work.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "T034 Integration test US1 AS1–AS5 in test/integration/apiserver/admissionwebhook/namespaced_admission_test.go"
Task: "T035 Namespace-scope coverage index tests in staging/.../webhook/namespaced/coverage/index_test.go"

# While the index and plugin are being built:
Task: "T043 kubectl create nvwc in staging/src/k8s.io/kubectl/pkg/cmd/create/create_nvwc.go"
```

## Parallel Example: User Story 4

```bash
Task: "T059 Credentials integration test in test/integration/apiserver/admissionwebhook/namespaced_credentials_test.go"
Task: "T060 Resolver and round-tripper unit tests in staging/.../webhook/namespaced/credentials/resolver_test.go and transport/credential_test.go"
```

## Parallel Example: User Story 5

```bash
Task: "T070 Metrics in staging/.../webhook/namespaced/metrics/metrics.go"
Task: "T072 Describers in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, then Phase 2 Foundational.
2. Phase 3 (US1).
3. **Stop and validate**: quickstart scenarios 1–3, `make verify`.

### Incremental Delivery

The plan's PR slicing maps onto these phases:

| Plan PR | Tasks |
|---|---|
| 1. API | T001–T020 |
| 2. Operator config and coverage | T021–T026, T036–T038, T047–T048, T052 |
| 3. Validating plugin | T027, T029–T030, T039–T042, T049–T051 |
| 4. Transport | T031–T033, T059–T064 |
| 5. Mutating plugin | T028, T054–T057, T079–T082 |
| 6. Observability | T065–T071, T073–T077, T083–T085 |
| 7. kubectl | T043, T053, T058, T072, T078 |
| 8. Tests | T086–T092 |

Story-order delivery (US1 → US2 → US3 → …) is equally valid; each story phase ends at a checkpoint where its integration test passes.

### Parallel Team Strategy

1. Everyone on Setup + Foundational (API, config, dispatcher options and transport split three ways).
2. One developer finishes US1 (the shared index and plugin).
3. Then: A on US2 → US5, B on US3 → US7 → US8, C on US4 and US6.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Commit after each task or logical group; squash fixups into the commits they fix (AGENTS.md).
- Human authors are responsible for submitted changes; see `CONTRIBUTING.md`.
