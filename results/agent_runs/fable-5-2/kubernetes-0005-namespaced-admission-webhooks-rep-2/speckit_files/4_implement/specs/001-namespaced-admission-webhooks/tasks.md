---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec gives every story an Independent Test, plan.md and research.md define a test strategy, quickstart.md names the integration test groups that count as evidence, and `AGENTS.md` requires relevant tests with each change. Tests are written alongside the code they cover (not strict test-first), and no coverage-only tests are added.

**Organization**: Tasks are grouped by user story. Within the monorepo the stories share a large foundation (API types, operator settings, the shared manager, the hardened client), so Phase 2 is bigger than usual.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- File paths are relative to the repository root

## Path Conventions

Kubernetes monorepo, per plan.md "Project Structure":

- API types: `staging/src/k8s.io/api/admissionregistration/v1alpha1/`; internal types, defaults, validation: `pkg/apis/admissionregistration/`
- Operator settings kind: `staging/src/k8s.io/apiserver/pkg/apis/apiserver/`
- Shared library: `pkg/kubeapiserver/admission/namespacedwebhook/` (abbreviated `LIB/` below)
- Admission plugin: `plugin/pkg/admission/namespacedwebhook/` (abbreviated `PLUGIN/` below)
- Registry: `pkg/registry/admissionregistration/` (abbreviated `REG/` below)
- Integration tests: `test/integration/apiserver/admissionwebhook/` (abbreviated `ITEST/` below)
- kubectl: `staging/src/k8s.io/kubectl/pkg/`

Rules that apply to every task (from `AGENTS.md`):

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, swagger docs, OpenAPI, typed clients, informers, listers, apply configurations or fixtures; run `make update`.
- Never edit `go.mod`/`go.work`/`vendor`; no new dependencies are needed.
- Code under `staging/` must not import `k8s.io/kubernetes`.
- Do not modify anything under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{generic,mutating,validating}` or `staging/src/k8s.io/apiserver/pkg/util/webhook` (plan.md, research.md Decision 2). T083 checks this.
- Error text follows the formats in `contracts/api-resources.md` and `contracts/admission-behavior.md` exactly.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The feature gate and empty package skeletons everything else hangs off.

- [X] T001 Add the `NamespacedAdmissionWebhooks` feature gate (alpha, default off, versioned at the tree's current version per research.md Decision 17) to `pkg/features/kube_features.go`
- [X] T002 [P] Create package skeletons with `doc.go` (boilerplate header, one-line package comment) for `pkg/kubeapiserver/admission/namespacedwebhook/` and its subpackages `coverage/`, `destination/`, `credentials/`, `hookclient/`, `status/`, and for `plugin/pkg/admission/namespacedwebhook/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, operator settings, and the shared manager with a call path that is safe by construction. No story can start before this.

**⚠️ CRITICAL**: The pieces here are deliberately fail-closed so that later stories only ever widen behaviour under an explicit check: `Team` scope covers only the config's own namespace until US6, any webhook with `authSecretRef` fails its call until US7, redirects are never followed until US7, and Namespace objects are never sent to any namespaced webhook until US8.

### API types and validation

- [X] T003 Add external types for `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration`, `WebhookCredentialGrant`, `NamespacedWebhookCoverage`, their list types, and the webhook, client-config, `authSecretRef`, status, condition and `WebhookCoverageScope` structs to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, with every field of data-model.md entities `NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration` (`metadata`, `webhooks`, `status`), `Webhook entry` (all fields including reserved `namespaceSelector` and `matchPolicy`), `ClientConfig` (all fields), `Status` (all fields), `WebhookCredentialGrant` (`spec.secretName`, `spec.keys`, `spec.from`, `spec.hosts`, `spec.caBundle`) and `NamespacedWebhookCoverage` (all fields); add `+genclient`, list-map, `/status` and `+k8s:prerelease-lifecycle-gen:introduced` tags (version per research.md Decision 17; `NamespacedWebhookCoverage` gets read-only client verbs `get,list`); register the kinds in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`
- [X] T004 Add matching internal types to `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go`
- [X] T005 Add defaulting in `pkg/apis/admissionregistration/v1alpha1/defaults.go` for the defaults listed in data-model.md `Webhook entry.scope`, `Webhook entry.matchPolicy`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.reinvocationPolicy`, `Webhook entry.objectSelector`, `ClientConfig.service.path, service.port`, plus the namespace defaults of `ClientConfig.service.namespace` and `ClientConfig.authSecretRef.namespace` (these two depend on the object's namespace, so apply them in the registry strategies' `PrepareForCreate/Update` hook point and expose the helper here); extend `pkg/apis/admissionregistration/v1alpha1/defaults_test.go`
- [X] T006 Add stateless validation in new file `pkg/apis/admissionregistration/validation/namespaced.go` for both config kinds, implementing the "W" rules that need no cluster state from data-model.md: `NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration.webhooks` (count), `Webhook entry.name`, `Webhook entry.scope` (enum only), `Webhook entry.clientConfig`, `Webhook entry.rules`, `Webhook entry.matchPolicy`, `Webhook entry.objectSelector`, `Webhook entry.namespaceSelector`, `Webhook entry.matchConditions` (compile with `HasAuthorizer: false`, research.md Decision 11), `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions`, `Webhook entry.reinvocationPolicy` (mutating kind only), `ClientConfig.url` (shape and the name/IP-literal refusals; take the never-allowed IP classifier as a function parameter so this package does not depend on `LIB/destination`), `ClientConfig.service.name`, `ClientConfig.service.path, service.port`, `ClientConfig.caBundle` (PEM and the cross-namespace-credential rule), `ClientConfig.authSecretRef.name, .key`; also status-update validation for `Status.lastError` (message size) and `Status.conditions`; messages per the "Write-time rejections" table in contracts/api-resources.md
- [X] T007 Add stateless validation for `WebhookCredentialGrant` to `pkg/apis/admissionregistration/validation/namespaced.go` per data-model.md `WebhookCredentialGrant.spec.secretName`, `WebhookCredentialGrant.spec.keys`, `WebhookCredentialGrant.spec.from`, `WebhookCredentialGrant.spec.hosts`, `WebhookCredentialGrant.spec.caBundle`
- [X] T008 [P] Add table-driven tests in new file `pkg/apis/admissionregistration/validation/namespaced_test.go` covering each rule of T006 and T007, including: `namespaceSelector` set, `authorizer` used in `matchConditions`, 11 webhooks, timeout 0 and 31, missing `v1`, both/neither of `url`/`service`, `http://` URL, URL host `kubernetes.default.svc`, `localhost`, `127.0.0.1`, `169.254.169.254`, `[::1]`, `default/kubernetes` service, grant host wildcard / IP literal / empty `from` / entry with both `namespace` and `team`
- [X] T009 [P] Add fuzzer functions for the new kinds to `pkg/apis/admissionregistration/fuzzer/fuzzer.go` so round-trip tests produce valid defaulted objects
- [X] T010 Run `make update`, then add only the unavoidable entries to `api/api-rules/violation_exceptions.list`; confirm generated deepcopy, conversion, defaults, protobuf, OpenAPI, swagger docs, typed clients, informers, listers, apply configurations, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` and API testdata fixtures are produced and that `make test WHAT=./pkg/apis/admissionregistration/... ./pkg/api/testing/...` passes

### Operator settings

- [X] T011 Add kind `NamespacedAdmissionWebhookConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go` with every field of data-model.md entity `Operator settings`; register in both `register.go` files; add defaults in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go` per the Default column of `Operator settings.excludedNamespaces`, `Operator settings.maxConfigurationsPerNamespace`, `Operator settings.maxTeamConfigurationsPerTeam`, `Operator settings.maxInFlightCallsPerNamespace`, `Operator settings.mutationExempt.groups, .users`, `Operator settings.auditPatches`; run `make update`
- [X] T012 Add validation for the settings kind in new file `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation_namespacedwebhook.go` (+ `_test.go`) per the Validation column of data-model.md `Operator settings.teamLabel`, `Operator settings.excludedNamespaces`, `Operator settings.maxConfigurationsPerNamespace`, `Operator settings.maxTeamConfigurationsPerTeam`, `Operator settings.maxInFlightCallsPerNamespace`, `Operator settings.destinations.reservedCIDRs`, `Operator settings.destinations.allowedCIDRs, .allowedHosts`, `Operator settings.destinations.apiServerAddresses`, `Operator settings.namespaceObjects.allowedLabelKeys, .allowedAnnotationKeys`; every error names the field
- [X] T013 Add flag `--namespaced-admission-webhook-config` and a strict-decoding file loader in new file `pkg/kubeapiserver/options/namespacedwebhooks.go` (+ `_test.go`); wire `AddFlags`/`Validate` into `pkg/controlplane/apiserver/options/options.go` and `pkg/controlplane/apiserver/options/validation.go`; setting the flag with the gate off, or an invalid file, is a startup error naming the field (contracts/operator-configuration.md "Switches")
- [X] T014 [P] Add the internal settings form in `pkg/kubeapiserver/admission/namespacedwebhook/settings.go` (+ `_test.go`): converts the loaded kind (or nil for "flag absent") into precomputed sets and parsed CIDRs, always including the three default excluded namespaces, with helpers `TeamScopingEnabled()`, `IsExcluded(ns)`, `IsMutationExempt(user.Info)`, `NamespaceKeyAllowed(kind, key)` (always false for `Operator settings.teamLabel` and `pod-security.kubernetes.io/*`)

### Shared library

- [X] T015 [P] Implement the address policy in `pkg/kubeapiserver/admission/namespacedwebhook/destination/policy.go` (+ `policy_test.go`): never-allowed and reserved classes exactly as contracts/operator-configuration.md "Destination rules", IPv4-mapped IPv6 unmapped first, `allowedCIDRs`/`allowedHosts` carving exceptions out of the reserved class only, API-server addresses fed from detected advertise/bind addresses, the `kubernetes` Service ClusterIP and EndpointSlice addresses, and `Operator settings.destinations.apiServerAddresses`; returns a typed refusal carrying the class/CIDR for the "Refused destination" message; export the never-allowed literal classifier used by T006
- [X] T016 Implement the checking dialer in `pkg/kubeapiserver/admission/namespacedwebhook/destination/dialer.go` (+ `dialer_test.go` with fake resolver and fake dialer): resolves the hostname itself, evaluates every candidate address against the policy of T015, dials the approved IP literal through the egress-selector dialer when one is configured, re-checks on every new connection (research.md Decision 3 "Checked dial"); test that a name whose resolution changes between calls is re-evaluated and that a refused address results in zero dial attempts
- [X] T017 [P] Implement Service-target checks in `pkg/kubeapiserver/admission/namespacedwebhook/destination/service.go` (+ `service_test.go`) per data-model.md `ClientConfig.service.namespace` and `ClientConfig.service.name` ("C" rules): never `default/kubernetes`, Service exists, not ExternalName, non-empty selector, namespace eligibility through a caller-supplied `sameTeam(a, b)` function (foundation passes one that is true only for the config's own namespace), resolved address passes the never-allowed class and skips the reserved class
- [X] T018 Implement the hardened client factory in `pkg/kubeapiserver/admission/namespacedwebhook/hookclient/client.go` (+ `client_test.go`): `rest.UnversionedRESTClientForConfigAndClient` over an `http.Client` built here from a fresh `rest.Config` holding only host, API path, CA data and server name; no `AuthenticationInfoResolver`, client certificate, kubeconfig or proxy; TLS always verified against `ClientConfig.caBundle` or system roots; dial via T016; `CheckRedirect` refuses every redirect (lifted for URL targets in US7); a `CredentialSource` interface consulted when `authSecretRef` is set, with the foundation default returning a "credential unavailable" call failure; LRU client cache keyed as data-model.md "In-memory derived state / Client cache" (never holds a credential value). Tests: no `Authorization` or client certificate is ever presented; a 3xx response is a call failure; a config with `authSecretRef` fails without sending a request
- [X] T019 [P] Implement the coverage index in `pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go` (+ `index_test.go` with fake listers): atomically swapped `namespace → {validating hooks, mutating hooks}` map rebuilt lazily on config/Namespace/settings change (research.md Decision 4); excluded namespaces cover nothing and are never covered; `Namespace` scope covers the config's namespace; `Team` scope is treated as `Namespace` here (widened in US6 behind the same interface); per-namespace cap honours the first N configs by `(creationTimestamp, name)` using `Operator settings.maxConfigurationsPerNamespace`; dispatch order `(config name, config namespace, webhook index)`; parsed pause time and owning config identity carried on each hook; an "ignored" set with reasons; a lock-free `Lookup(ns)` whose miss is one map read
- [X] T020 [P] Implement the in-memory status recorder in `pkg/kubeapiserver/admission/namespacedwebhook/status/recorder.go` (+ `recorder_test.go`): per config last call time (coarsened to the minute), last error, conditions and a dirty flag, per data-model.md `Status.lastCallTime`, `Status.lastError`, `Status.conditions`; no API writes here (the writer is US4)
- [X] T021 Implement `Manager` in `pkg/kubeapiserver/admission/namespacedwebhook/manager.go` (+ `manager_test.go`): owns settings, informers for the two config kinds and Namespaces, the coverage index, client factory, status recorder, a per-owning-namespace in-flight counter (enforced in US2) and a clock; `Ready()` reports informer sync; when the gate is off, or `admissionregistration.k8s.io/v1alpha1` is not in the served `APIResourceConfig`, the manager is inert, starts no informers and logs one warning (research.md Decision 1 "Readiness")
- [X] T022 Build the `Manager` once in `pkg/controlplane/apiserver/config.go` (egress dialers, service resolver, loopback client, loaded settings from T013) and inject it into admission plugins by adding a `WantsNamespacedWebhookManager` initializer interface to `pkg/controlplane/apiserver/admission/initializer.go` (+ `initializer_test.go`) and `pkg/controlplane/apiserver/admission/config.go`

**Checkpoint**: `make test WHAT=./pkg/apis/admissionregistration/... ./pkg/kubeapiserver/...` and `make test WHAT=./staging/src/k8s.io/apiserver/pkg/apis/apiserver/...` pass; kube-apiserver builds and starts with the gate on and off; nothing is served or called yet.

---

## Phase 3: User Story 1 - Team admin registers a validating webhook for their own namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace `admin` creates a `NamespacedValidatingWebhookConfiguration`; matching requests in that namespace are sent to its webhooks and rejected on denial, for every requester.

**Independent Test**: With the gate on, a user holding only `admin` in one namespace creates a config for Pods; a non-compliant Pod created by a different identity is rejected there with `<namespace>/<config>/<webhook>: <message>` and admitted in a neighbouring namespace, whose requests never reach the webhook.

**Note**: US1 and US2 are both P1 and ship together; do not enable the gate anywhere on a build that has US1 without US2.

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement the registry for the validating kind in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `storage/storage.go` (+ tests): namespaced strategy using the validation of T006 and the namespace defaulting helper of T005, a separate status strategy and `/status` subresource (main-resource writes cannot change status and vice versa), short name `nvwc`, and stateful create/update checks backed by the `Manager`: excluded namespace (FR-010) and the per-namespace cap `Operator settings.maxConfigurationsPerNamespace` (FR-002), with the messages from contracts/api-resources.md "Write-time rejections"
- [X] T024 [P] [US1] Implement the same shape for the mutating kind in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` and `storage/storage.go` (+ tests), short name `nmwc` (stored and validated now; dispatched from US3)
- [X] T025 [US1] Register both resources and their `/status` under `v1alpha1` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, adding a `Manager` field to `RESTStorageProvider`; pass the manager at both construction sites, `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`; with a nil manager the new resources are not installed
- [X] T026 [P] [US1] Add feature-gated default-role rules to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `view` aggregate gets get/list/watch on both config resources and their `/status`; `admin` aggregate gets create/update/patch/delete/deletecollection on both; no role gets update/patch on `*/status` (FR-003, FR-006); regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` with the package's fixture update flow
- [X] T027 [P] [US1] Add etcd storage fixtures for the two config kinds to `test/integration/etcd/data.go`
- [X] T028 [P] [US1] Implement `plugin/pkg/admission/namespacedwebhook/accessor.go` (+ `accessor_test.go`): wrap each v1alpha1 webhook as a `webhook.WebhookAccessor` built from an equivalent `v1` webhook with nil `NamespaceSelector`; `GetCompiledMatcher` compiles without authorizer variables; the REST client comes from `LIB/hookclient`, never from `ClientManager`
- [X] T029 [P] [US1] Implement message construction in `plugin/pkg/admission/namespacedwebhook/errors.go` (+ `errors_test.go`) for "Denied with message", "Denied without message", "Timeout", and a generic `<id>: failed calling webhook: <error text>` (remaining rows of the contracts/admission-behavior.md "Error text" table arrive in US4); rejections keep the webhook's status code (min 400), call failures under `Fail` are HTTP 500; webhook warnings are prefixed with `<id>: `
- [X] T030 [P] [US1] Implement the per-call audit annotation `namespacedwebhook.admission.k8s.io/round_<r>_index_<i>` in `plugin/pkg/admission/namespacedwebhook/audit.go` (+ `audit_test.go`) with the JSON value from contracts/admission-behavior.md "Audit annotations"; webhook-supplied `auditAnnotations` are nested inside the value and capped at 1 KiB (research.md Decision 13)
- [X] T031 [US1] Implement `plugin/pkg/admission/namespacedwebhook/admission.go` (+ `admission_test.go`): `Register`, `PluginName = "NamespacedAdmissionWebhook"`, `Validate`, `ValidateInitialization`, the `WantsNamespacedWebhookManager` setter, and the request filter rows 1–9 of contracts/admission-behavior.md "Which requests are considered" (in this phase row 5–7 collapse to "every `namespaces` request is skipped in both phases"); not-ready refusal before the index lookup; target-namespace resolution; per-hook matching of `rules` with `matchPolicy`, `objectSelector`, `matchConditions` with a nil authorizer
- [X] T032 [US1] Implement the parallel validating dispatcher in `plugin/pkg/admission/namespacedwebhook/validating.go` (+ `validating_test.go`): `admission.k8s.io/v1` AdmissionReview via the existing `request` helpers (FR-022), per-call `Webhook entry.timeoutSeconds`, `Webhook entry.failurePolicy`, dry-run/side-effect handling as cluster-level, records call time and failures to the status recorder, writes the audit annotation of T030
- [X] T033 [US1] Add the plugin to `AllOrderedPlugins` directly after `validatingwebhook.PluginName` and before `resourcequota.PluginName`, register it in `RegisterAllAdmissionPlugins`, and leave it out of `DefaultOffAdmissionPlugins`, all in `pkg/kubeapiserver/options/plugins.go`; update `pkg/kubeapiserver/options/plugins_test.go`
- [X] T034 [US1] Add `ITEST/namespaced_validating_test.go` with `TestNamespacedValidating` (spec Story 1 scenarios 1–4: namespace-admin create without cluster access; denial for a service-account requester and for a `system:masters` requester; neighbouring namespace admitted and the webhook server saw no request from it; `edit`/`view` get 403 on write and can read including `/status`; a team role cannot update `/status`) and `TestNamespacedGateOff` (scenario 5: stored configs, gate off, zero calls, objects byte-identical), plus a shared helper file `ITEST/namespaced_helpers_test.go` (start apiserver with gate + runtime-config, recording TLS webhook server, RBAC setup)

**Checkpoint**: `make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run "TestNamespaced(Validating|GateOff)"'` passes.

---

## Phase 4: User Story 2 - Platform guardrails stay intact when teams add webhooks (Priority: P1)

**Goal**: Cluster-level webhooks, policies and Pod Security behave identically with the feature on, and a team admin cannot reach the API server, loopback/link-local/reserved networks, other teams' Services or Secrets they cannot read.

**Independent Test**: With a cluster-level validating webhook, an enforced Pod Security level and two unrelated teams, each abuse case in spec Story 2 fails, the decoy destinations record no connection, and recorded cluster-level webhook calls are identical with and without namespaced configs.

### Implementation for User Story 2

- [X] T035 [P] [US2] Add write-time destination checks to `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` (shared helper in new file `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/destination.go`, + tests): data-model.md `ClientConfig.url` (never-allowed IP literal and API-server host names, using the classifier from T015 including operator `apiServerAddresses`) and `ClientConfig.service.namespace` / `ClientConfig.service.name` ("W" rules: own namespace only in this phase, never `default/kubernetes`); messages per contracts/api-resources.md
- [X] T036 [P] [US2] Add write-time credential authorization in new files `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/authz.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/authz.go` (+ tests), following `pkg/registry/admissionregistration/validatingadmissionpolicy/authz.go`: per data-model.md `ClientConfig.authSecretRef.name, .key`, a same-namespace reference requires the writer to be authorized for `get` on that Secret whenever the webhook is new or its `clientConfig` differs from the same-named stored webhook; a cross-namespace reference is rejected outright in this phase (the grant path is US7); the error never contains Secret contents
- [X] T037 [US2] Enforce the per-phase budget and the in-flight limit in `plugin/pkg/admission/namespacedwebhook/validating.go` and `pkg/kubeapiserver/admission/namespacedwebhook/manager.go` (+ tests with a fake clock): one `context.WithTimeout` of 30 s around all namespaced hooks in a phase, hooks not started in time count as timed out under `failurePolicy` with the "Budget" message; at most `Operator settings.maxInFlightCallsPerNamespace` concurrent calls per owning namespace, excess failing fast with the "Overloaded" message (research.md Decision 10); add both messages to `plugin/pkg/admission/namespacedwebhook/errors.go`
- [X] T038 [P] [US2] Add `ITEST/namespaced_guardrail_test.go` with `TestNamespacedGuardrailInvariance` (spec Story 2 scenario 1, SC-002): record the set, order and validating-phase request bodies of cluster-level webhook calls for a fixed request sequence with no namespaced configs, then with configs that allow, deny and time out; require the recordings to be identical and the cluster-level denial to stand
- [X] T039 [P] [US2] Add `ITEST/namespaced_abuse_test.go` with `TestNamespacedAbuse` (spec Story 2 scenarios 4–5, SC-004, SC-005): `service: default/kubernetes`; URL to `kubernetes.default.svc`, to loopback, to `169.254.169.254`; a hostname that resolves to loopback at call time; a Service in another team's namespace; an ExternalName Service; a selector-less Service; `authSecretRef` naming a Secret in a foreign namespace; same-namespace `authSecretRef` by a writer without Secret `get`. Each is rejected at write or refused at call with the contract message, every decoy listener records zero connections, and no response content from a refused destination appears in any error
- [X] T040 [P] [US2] Add `ITEST/namespaced_limits_test.go` with `TestNamespacedLimits` (FR-002, FR-021, SC-009): 11th config of a kind and 11th webhook rejected with the limit in the message; budget and in-flight limit hold with a hanging webhook; a hanging webhook in one namespace does not delay requests in an uncovered namespace, which makes zero calls

**Checkpoint**: US1 + US2 together are the shippable MVP. `-run "TestNamespaced(Validating|GateOff|GuardrailInvariance|Abuse|Limits)"` passes.

---

## Phase 5: User Story 3 - Team registers a mutating webhook for defaults and sidecars (Priority: P2)

**Goal**: `NamespacedMutatingWebhookConfiguration` webhooks mutate objects after cluster-level mutation, every validating control sees the final object, and team mutation never touches role/role-binding requests, exempt identities or Namespace objects.

**Independent Test**: A Pod created in the namespace comes back with the team's sidecar; a cluster-level validating webhook and Pod Security Admission both evaluate the Pod with the sidecar included; a superuser's RoleBinding is stored as submitted.

### Implementation for User Story 3

- [X] T041 [US3] Implement `Admit` and the mutating-only filter rows 10–11 of contracts/admission-behavior.md "Which requests are considered" in `plugin/pkg/admission/namespacedwebhook/admission.go` (+ tests): skip `roles`/`rolebindings` in `rbac.authorization.k8s.io` and requesters matching `Operator settings.mutationExempt.groups, .users` (FR-027); Namespace objects stay skipped in the mutating phase until US8
- [X] T042 [US3] Implement the sequential mutating dispatcher in `plugin/pkg/admission/namespacedwebhook/mutating.go` (+ `mutating_test.go`): dispatch order from the index, JSONPatch application and re-defaulting via the existing `request` helpers, `SetShouldReinvoke` after any team mutation so in-tree mutators, policies and cluster-level `IfNeeded` webhooks are reinvoked, team webhooks with `Webhook entry.reinvocationPolicy` `IfNeeded` reinvoked at most once, the same budget and in-flight limit as T037 (budget checked before each call), `Webhook entry.failurePolicy` and `Webhook entry.timeoutSeconds` honoured
- [X] T043 [P] [US3] Add the patch audit annotation `patch.namespacedwebhook.admission.k8s.io/round_<r>_index_<i>` at Request level, omitted when `Operator settings.auditPatches` is false, and set `mutated` in the per-call annotation, in `plugin/pkg/admission/namespacedwebhook/audit.go` (+ tests) (FR-035)
- [X] T044 [US3] Add `ITEST/namespaced_mutating_test.go` with `TestNamespacedMutating` (spec Story 3 scenarios 1–4 and Story 2 scenario 6): team value wins over a cluster-level mutating webhook's value for the same field; Pod Security Admission rejects a team-injected violating container; a cluster-level `IfNeeded` webhook is reinvoked after a team mutation; a `system:masters` request and a RoleBinding request are not mutated but are still validated by a team validating webhook; the patch appears in the audit log and is absent with `auditPatches: false`; extend `TestNamespacedGuardrailInvariance` in `ITEST/namespaced_guardrail_test.go` so the validating-phase bodies seen by cluster-level webhooks equal the final stored object when team mutation is present

**Checkpoint**: `-run TestNamespacedMutating` passes; earlier groups still pass.

---

## Phase 6: User Story 4 - Developer understands why a request was rejected or failed (Priority: P2)

**Goal**: Errors name the team webhook and distinguish wrong path, bad credential and endpoint down; the config's status and events show the latest failure; the bearer value never leaks.

**Independent Test**: Break a team webhook three ways (wrong path, 401, pod down); the three errors are distinguishable, each names `<namespace>/<config>/<webhook>`, and `kubectl describe` shows the last error and a `WebhookCallFailed` event.

### Implementation for User Story 4

- [X] T045 [P] [US4] Implement the bounded response excerpt in `pkg/kubeapiserver/admission/namespacedwebhook/hookclient/excerpt.go` (+ `excerpt_test.go`): for non-2xx responses read at most 1 KiB + (credential length − 1) bytes, remove every occurrence of the bearer value before truncating to 1 KiB, render non-printable or invalid UTF-8 bytes as escapes, keep the excerpt only when the response came from the configured host (research.md Decision 3 "Excerpt"); tests cover a credential straddling the 1 KiB boundary, binary bodies and oversized bodies
- [X] T046 [US4] Complete `plugin/pkg/admission/namespacedwebhook/errors.go` (+ tests) with every remaining row of the contracts/admission-behavior.md "Error text" table (Non-2xx, Non-2xx after redirect, Connection / TLS, Refused destination, Refused redirect, Credential, Malformed response), applying the same redaction to all error text (FR-033); cap the stored form at the size given in data-model.md `Status.lastError`
- [X] T047 [P] [US4] Implement the rate-limited `/status` writer and event emitter in `pkg/kubeapiserver/admission/namespacedwebhook/status/writer.go` and `pkg/kubeapiserver/admission/namespacedwebhook/status/events.go` (+ tests with fake clock and fake client): flush at most once per config per 30 s and only when dirty; write data-model.md `Status.coveredNamespaces` when the index changes, `Status.lastCallTime`, `Status.lastError`, and `Status.conditions` `Active` reasons `NamespaceConfigLimitExceeded` / `NamespaceExcluded` from the index's ignored set; emit `WebhookCallFailed` / `WebhookTimeout` Warning events, component `namespaced-admission-webhook`, at most one per config and reason per minute (FR-003, FR-034)
- [X] T048 [US4] Start the writer as post-start hook `start-namespaced-webhook-status-controller` in `pkg/controlplane/apiserver/server.go`, only when the manager is active (gate on and v1alpha1 served); it writes `/status` through the loopback client
- [X] T049 [P] [US4] Implement bounded-label metrics in `plugin/pkg/admission/namespacedwebhook/metrics.go` (+ `metrics_test.go`): `apiserver_admission_namespaced_webhook_duration_seconds`, `_rejection_total`, `_fail_open_total`, `_ignored_configurations` with exactly the label sets in contracts/admission-behavior.md "Metrics"; no namespace, config or webhook label (FR-036); record from both dispatchers
- [X] T050 [P] [US4] Add server-side table columns for `nvwc`/`nmwc` (`NAME`, `WEBHOOKS`, `COVERED`, `PAUSED-UNTIL`, `AGE`, wide `LAST-ERROR`) to `pkg/printers/internalversion/printers.go` (+ `printers_test.go`) per contracts/kubectl.md "kubectl get"
- [X] T051 [P] [US4] Add describers for both config kinds to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (+ `describe_test.go`) per contracts/kubectl.md "kubectl describe": per-webhook name, scope, destination, credential reference (reference only), failure policy, timeout, rules, match conditions; `Status:` block; recent events (the `Paused` line is added in US5)
- [X] T052 [US4] Add `ITEST/namespaced_diagnostics_test.go` with `TestNamespacedDiagnostics` (spec Story 4 scenarios 1–3 and 5, SC-007): denial with message; 404, 401 and connection-refused produce three distinguishable errors each naming the webhook, with HTTP status and excerpt or connection/TLS text; a 2 MiB binary body yields a ≤ 1 KiB printable excerpt; `status.lastError`, `status.lastCallTime` and a `WebhookCallFailed` event appear on the config; a burst of 200 failing requests produces at most one status write and one event per reason in the window

**Checkpoint**: `-run TestNamespacedDiagnostics` passes; `kubectl describe nvwc` shows status and events.

---

## Phase 7: User Story 5 - Team on-call unblocks deploys when the team's webhook is unhealthy (Priority: P2)

**Goal**: Anyone who can update a config can pause it for up to 30 minutes; only that config's webhooks are skipped, and the pause is visible and audited.

**Independent Test**: With a team webhook that always times out, `kubectl admission pause -n <ns> <config> --for=15m` lets a deploy through immediately, the cluster-level webhook is still enforced during the pause, and the team webhook is called again after expiry.

### Implementation for User Story 5

- [X] T053 [P] [US5] Implement pause parsing in `pkg/kubeapiserver/admission/namespacedwebhook/coverage/pause.go` (+ `pause_test.go`) per data-model.md `Pause annotation` rule "C" (parses, in the future, at most 30 minutes plus one minute of skew ahead; anything else is "not paused"), and expose `PausedUntil(hook, now)`; tests cover past, far-future and garbage values
- [X] T054 [P] [US5] Validate the annotation on write in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` (+ tests, manager clock) per data-model.md `Pause annotation` rule "W", only when the annotation is added or changed so an expired pause never blocks an unrelated update; message per contracts/api-resources.md
- [X] T055 [US5] Skip paused configs' hooks per request in `plugin/pkg/admission/namespacedwebhook/admission.go` (both phases, evaluated after rule matching so only matching paused configs are reported), leaving every other covering config and all cluster-level admission untouched (FR-029, FR-030); add audit annotations `paused.namespacedwebhook.admission.k8s.io/configurations` and, on writes to the two config kinds that add or change the pause annotation, `namespacedwebhook.admission.k8s.io/pause-set` in `plugin/pkg/admission/namespacedwebhook/audit.go`; add gauge `apiserver_admission_namespaced_webhook_paused_configurations` in `plugin/pkg/admission/namespacedwebhook/metrics.go` (FR-031); unit tests for each
- [X] T056 [P] [US5] Implement `kubectl admission pause` in new files `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` (+ `pause_test.go`) per contracts/kubectl.md: `[TYPE/]NAME`, ambiguity error when the name exists as both kinds, `--for` default 15m and client-side range check, merge patch of the annotation to now + duration in RFC 3339 UTC, output line, standard `--dry-run`/`-o` handling; register the command group in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`
- [X] T057 [P] [US5] Add the `Paused Until:` / `Paused: no` / `no (ignored: <reason>)` line to both config describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (+ tests) and make the `PAUSED-UNTIL` column in `pkg/printers/internalversion/printers.go` blank for expired or invalid values
- [X] T058 [US5] Add `ITEST/namespaced_pause_test.go` with `TestNamespacedPause` (spec Story 5 scenarios 1–4, SC-006): pause by a namespace `admin` admits requests without calling that config's webhooks; a cluster-level webhook, a ValidatingAdmissionPolicy, Pod Security and the team's second unpaused config still decide; calls resume after expiry (fake clock); values in the past, > 30 minutes ahead or unparsable are rejected on write and ignored when injected directly into etcd; `edit` cannot pause; the audit log shows who set the pause and which requests were admitted under it; extend `TestNamespacedGuardrailInvariance` in `ITEST/namespaced_guardrail_test.go` with paused configs

**Checkpoint**: `-run TestNamespacedPause` passes; `make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...` passes.

---

## Phase 8: User Story 6 - One config covers all of a team's namespaces (Priority: P3)

**Goal**: With team scoping enabled by the operator, a `scope: Team` webhook covers every non-excluded namespace with the same team value, assigning the team label is an authorized act, and namespace members can see what covers them.

**Independent Test**: A `Team` config in one namespace rejects a Pod in a second namespace of the same team, including one created afterwards; a different team's namespace is unaffected; a user without `assign` cannot label a namespace into the team; with team scoping off, `scope: Team` is rejected.

### Implementation for User Story 6

- [X] T059 [US6] Extend `pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go` (+ tests) with `Team` scope per data-model.md `Webhook entry.scope` rule "C" and research.md Decision 4: honoured only when `Operator settings.teamLabel` is set and the config's namespace has a non-empty value; covers every non-excluded namespace with an equal value; empty or missing value never matches another namespace; per-team cap honours the first `Operator settings.maxTeamConfigurationsPerTeam` configs per kind per team value by `(creationTimestamp, namespace, name)`, the rest ignored with reason `TeamConfigLimitExceeded`; reason `TeamScopeDisabled` when the label is unset; for a Namespace CREATE coverage is computed from the object's own label; expose `SameTeam(a, b)` and pass it to the Service-target check of T017 so call-time team membership is evaluated on every call
- [X] T060 [P] [US6] Add write-time rules to both registry strategies in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` (+ tests): data-model.md `Webhook entry.scope` rule "W" (`Team` rejected when no team label is configured) and the same-team branch of `ClientConfig.service.namespace` rule "W"; messages per contracts/api-resources.md
- [X] T061 [US6] Implement team-label authorization in `plugin/pkg/admission/namespacedwebhook/teamlabel.go` (+ `teamlabel_test.go` with an authorization matrix) and call it from `Validate` in `plugin/pkg/admission/namespacedwebhook/admission.go` ahead of the request filter: with team scoping on, for every Namespace CREATE/UPDATE on any subresource compare the team label with the stored object and require `assign` on cluster-scoped `namespaceteams.admissionregistration.k8s.io` with `resourceName` = each non-empty value added, removed or replaced; 403 text per contracts/api-resources.md "Namespace label rule"; runs on the final object so labels added by cluster-level mutation are caught (FR-014, research.md Decision 5)
- [X] T062 [P] [US6] Implement the read-only coverage resource in `pkg/registry/admissionregistration/namespacedwebhookcoverage/storage.go` (+ `storage_test.go`): `Getter`/`Lister` over the index returning exactly one object named `current` per namespace with the fields of data-model.md `NamespacedWebhookCoverage.configurations[]`, `NamespacedWebhookCoverage.teamScopingEnabled`, `NamespacedWebhookCoverage.team`; no destination or credential details; short name `nwcov`; register it in `pkg/registry/admissionregistration/rest/storage_apiserver.go`
- [X] T063 [P] [US6] Add `namespacedwebhookcoverages` get/list to the gated `view` aggregate in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `testdata/cluster-roles-featuregates.yaml`; add a test asserting no bootstrap role other than `cluster-admin` grants `assign` on `namespaceteams` (FR-015, FR-014)
- [X] T064 [P] [US6] Add table columns for `nwcov` to `pkg/printers/internalversion/printers.go` and a `NamespacedWebhookCoverage` describer to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (+ tests) per contracts/kubectl.md
- [X] T065 [US6] Add `ITEST/namespaced_teamscope_test.go` with `TestNamespacedTeamScope` (spec Story 6 scenarios 1–5, SC-008, FR-020): same-team namespace covered; a namespace created after the config is covered on its first request; a user without `assign` gets 403 creating or relabelling a Namespace with the team value, and a user with `assign` for one value cannot move a namespace out of another team; a cluster-level mutating webhook adding the label on an unauthorized request is also refused; `scope: Team` rejected with no `teamLabel`; a `Team` config in an unlabelled namespace covers only itself; the 11th `Team` config for a team is ignored with the status condition; pausing a `Team` config pauses it in every covered namespace and nothing else; `nwcov/current` in a covered namespace lists the config and is readable by `view` there

**Checkpoint**: `-run TestNamespacedTeamScope` passes.

---

## Phase 9: User Story 7 - Team calls a hosted policy engine with a bearer credential (Priority: P3)

**Goal**: A config can send a Secret's value as a bearer credential to its configured host; cross-namespace Secrets work only through a `WebhookCredentialGrant` bound to namespaces/teams and hosts; redirects are followed safely.

**Independent Test**: A config referencing a same-namespace Secret results in calls carrying `Authorization: Bearer <value>`; a config referencing the platform's shared Secret works only from granted namespaces and only towards the granted host; a redirect to another host carries no `Authorization`.

### Implementation for User Story 7

- [X] T066 [P] [US7] Implement the `WebhookCredentialGrant` registry in `pkg/registry/admissionregistration/webhookcredentialgrant/strategy.go` and `storage/storage.go` (+ tests) using the validation of T007, short name `wcg`; register in `pkg/registry/admissionregistration/rest/storage_apiserver.go`; add the etcd fixture to `test/integration/etcd/data.go`
- [X] T067 [P] [US7] Add gated default-role rules for `webhookcredentialgrants` (`view`: get/list/watch; `admin`: create/update/patch/delete/deletecollection) to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `testdata/cluster-roles-featuregates.yaml`
- [X] T068 [P] [US7] Implement grant matching in `pkg/kubeapiserver/admission/namespacedwebhook/credentials/grants.go` (+ `grants_test.go`) exactly as the "granted" definition under data-model.md `WebhookCredentialGrant`: `WebhookCredentialGrant.spec.secretName`, `WebhookCredentialGrant.spec.keys`, `WebhookCredentialGrant.spec.from` (`team` entries honoured only while team scoping is on, matched against the referencing namespace's current team value), `WebhookCredentialGrant.spec.hosts` (exact host and port); read from an informer added to the `Manager` so withdrawal is immediate
- [X] T069 [US7] Implement credential resolution in `pkg/kubeapiserver/admission/namespacedwebhook/credentials/resolver.go` (+ `resolver_test.go` with fake clock): implements the `CredentialSource` of T018 per data-model.md `ClientConfig.authSecretRef.name, .key` rule "C" and "In-memory derived state / Credential cache": live GET through the loopback client, single-flighted, cached 60 s (missing: 10 s); cross-namespace references re-checked against T068 on every call; value trimmed of trailing whitespace and required to be a valid header value; failures produce the "Credential" message naming the reference and never the value; wire it into `pkg/kubeapiserver/admission/namespacedwebhook/manager.go` in place of the fail-closed default
- [X] T070 [US7] Attach the credential and trust in `pkg/kubeapiserver/admission/namespacedwebhook/hookclient/client.go` (+ tests): a round-tripper adds `Authorization: Bearer` only when the request's scheme, host and port equal the configured endpoint's (never via `rest.Config.BearerToken`); for a cross-namespace reference TLS is verified against `WebhookCredentialGrant.spec.caBundle` or system roots and never the config's `ClientConfig.caBundle`; feed the value to the excerpt redaction of T045; the value never enters the client cache key, logs, metrics, events or audit
- [X] T071 [US7] Implement the redirect policy in `pkg/kubeapiserver/admission/namespacedwebhook/destination/redirect.go` (+ `redirect_test.go`) and install it as `CheckRedirect` in `LIB/hookclient/client.go`: URL targets follow at most 3 hops, 307/308 only, `https` only, each hop through the checked dialer of T016 and the same root pool; anything else is a call failure with the "Refused redirect" message; Service-targeted calls never follow redirects; after a redirect only the status is reported (FR-019, research.md Decision 3)
- [X] T072 [US7] Replace the US2 outright rejection of cross-namespace references in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/authz.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/authz.go` (+ tests) with the grant path of data-model.md `ClientConfig.authSecretRef.name, .key` rule "W": requires a `url` destination, an empty `ClientConfig.caBundle`, and a grant matching namespace/team, key and URL host; re-evaluated whenever the webhook is new or its `clientConfig` changed; the Forbidden message names the missing element (FR-024, FR-025)
- [X] T073 [P] [US7] Add table columns for `wcg` to `pkg/printers/internalversion/printers.go` and a `WebhookCredentialGrant` describer to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (+ tests) per contracts/kubectl.md
- [X] T074 [US7] Add `ITEST/namespaced_credentials_test.go` with `TestNamespacedCredentials` (spec Story 7 scenarios 1–5 and Story 4 scenario 4): bearer sent to the configured host over verified TLS; a writer without Secret `get` is denied on create and on changing the destination of an existing reference; a grant admits `claims-prod` + granted host and the write is rejected when the URL host changes; a grant by `team` value stops matching when team scoping is off; redirect chain of 3 followed and 4 refused, redirect to `http`, to loopback and with 302 refused, cross-host hop receives no `Authorization`; Secret rotation, Secret deletion and grant withdrawal take effect within the cache TTL (fake clock) and grant withdrawal immediately; a server that echoes the token in a 401 body yields an error, `status.lastError`, event and audit entry that do not contain it; missing Secret or key is a call failure naming the reference; extend `TestNamespacedAbuse` in `ITEST/namespaced_abuse_test.go` with "redirect to loopback" and "foreign Secret without grant"

**Checkpoint**: `-run "TestNamespaced(Credentials|Abuse)"` passes.

---

## Phase 10: User Story 8 - Team webhook stamps team labels on the team's Namespace objects (Priority: P3)

**Goal**: A team mutating webhook may add or change operator-allowlisted label and annotation keys on the team's Namespace objects, and can never block, delay beyond 5 s, or otherwise alter a Namespace request.

**Independent Test**: With `cost-center` allowlisted, a Namespace CREATE comes back with the label set by the team webhook; the same webhook setting any other key, denying, hanging or returning a hostile patch leaves the request exactly as submitted and successful.

### Implementation for User Story 8

- [X] T075 [US8] Implement the result filter in `plugin/pkg/admission/namespacedwebhook/namespaceobject.go` (+ `namespaceobject_test.go`): apply the response to a copy and accept it only if the sole differences are added or changed label/annotation keys allowed by `Operator settings.namespaceObjects.allowedLabelKeys, .allowedAnnotationKeys` (never `Operator settings.teamLabel` or `pod-security.kubernetes.io/*`); judge by effect, not patch syntax; tests include `move`/`copy` operations, replacing `/metadata` or `/metadata/labels` wholesale, removing a key, touching `spec.finalizers`, `ownerReferences` and `generateName` (research.md Decision 9)
- [X] T076 [US8] Open the Namespace path in `plugin/pkg/admission/namespacedwebhook/admission.go` and `plugin/pkg/admission/namespacedwebhook/mutating.go` (+ tests): filter rows 5–7 of contracts/admission-behavior.md (mutating phase only, CREATE/UPDATE of the main resource only, allowlist non-empty); 5 s total budget; denial, call failure, timeout, overload and discarded responses all leave the request untouched whatever data-model.md `Webhook entry.failurePolicy` says; `mutationExempt` requesters are still skipped; record the outcome in audit annotation `namespacedwebhook.admission.k8s.io/namespace-response-discarded`, counter `apiserver_admission_namespaced_webhook_namespace_response_discarded_total`, and `Status.conditions` `NamespaceObjects` (`AllowlistEmpty`, `ResponseDiscarded`) via the status recorder (FR-028)
- [X] T077 [US8] Add `ITEST/namespaced_namespaceobject_test.go` with `TestNamespacedNamespaceObject` (spec Story 8 scenarios 1–3 and Story 2 scenarios 2–3): allowlisted key applied on CREATE and UPDATE; a response also changing `pod-security.kubernetes.io/enforce`, the team label or a non-allowlisted key is discarded whole and status records why; with the default empty allowlist the config is accepted, its webhook receives no Namespace request and status says so; a team webhook that denies, hangs or returns 500 with `failurePolicy: Fail` does not fail a platform Namespace UPDATE or DELETE and adds no more than the 5 s budget; a team validating webhook matching `namespaces` is never called; Namespace `finalize` and `status` subresources are never sent

**Checkpoint**: All user stories are functional. `-run TestNamespaced` passes in full.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature checks that span stories.

- [X] T078 [P] Add gated e2e smoke `test/e2e/apimachinery/namespaced_webhook.go` covering Story 1 (namespace-admin config rejects a Pod, neighbour unaffected) and the pause flow; add the feature label to `test/e2e/feature/feature.go`
- [X] T079 [P] Add a unit test in `pkg/kubeapiserver/admission/namespacedwebhook/hookclient/client_test.go` and an integration assertion in `ITEST/namespaced_abuse_test.go` that the API server presents no client certificate, kubeconfig credential or loopback token on any namespaced webhook call even when `--admission-control-config-file` configures webhook kubeconfig credentials for the same host (FR-018)
- [X] T080 [P] Add a secret-hygiene test in `ITEST/namespaced_credentials_test.go` that greps API server log output, `/metrics`, events, config status and audit events for the bearer value after success, failure and redirect cases and requires zero hits (FR-023, contracts/admission-behavior.md guarantee 4)
- [X] T081 [P] Add a benchmark `BenchmarkUncoveredNamespace` in `plugin/pkg/admission/namespacedwebhook/admission_test.go` showing the uncovered-namespace path performs no allocation-heavy work or locking with 10 000 namespaces and 1 000 configs in the index (SC-009)
- [X] T082 [P] Add optional `NAMESPACED_ADMISSION_WEBHOOK_CONFIG` handling to `hack/local-up-cluster.sh`, next to the existing `AUTHORIZATION_CONFIG` handling, so quickstart.md steps 4.5–4.6 can be run locally
- [X] T083 Confirm zero diff under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic`, `.../mutating`, `.../validating` and `staging/src/k8s.io/apiserver/pkg/util/webhook` against the merge base with `git diff --stat`, and that no existing name-labelled webhook metric is emitted from `plugin/pkg/admission/namespacedwebhook/`
- [X] T084 Run `make update` then `make verify` and fix every failure at its hand-written source (generated code, API rule exceptions, feature-gate list, RBAC fixtures, etcd storage data, boilerplate, import restrictions for `staging/`)
- [X] T085 Run the unit and integration commands in quickstart.md sections 2–3 and the manual walk-through steps 4.1–4.12; record any deviation from the expected column as a defect against the owning task rather than editing quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: needs Phase 1. Inside it: T003 → T004 → T005/T006/T007 → T010; T011 → T012 → T013; T015 → T016 → T018; T014, T017, T019, T020 feed T021 → T022. T006 needs the classifier signature from T015 but not its implementation.
- **US1 (Phase 3)**: needs Phase 2.
- **US2 (Phase 4)**: needs US1 (registry strategies from T023/T024, dispatcher from T032).
- **US3 (Phase 5)**: needs US1 and T037 from US2 (shared budget and limiter).
- **US4 (Phase 6)**: needs US1; T045 is reused by US7.
- **US5 (Phase 7)**: needs US1; T057 needs T050/T051 from US4.
- **US6 (Phase 8)**: needs US1 and US2 (T035 is extended by T060).
- **US7 (Phase 9)**: needs US2 (T036 is replaced by T072) and US4 (T045, T046); the `team` branch of grants is only exercised once US6 is in.
- **US8 (Phase 10)**: needs US3 (mutating dispatcher).
- **Polish (Phase 11)**: needs every story being shipped.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US3 ──▶ US8
                            │        ├─▶ US6
                            │        └─▶ US7 (also needs US4)
                            ├─▶ US4 ──▶ US5 (describe/printer lines only)
                            └─▶ US5
```

US1 is not shippable without US2. US3–US8 each add capability behind a check that already fails closed in the foundation, so they can land in any order that respects the arrows.

### Within Each User Story

- Registry and library tasks before plugin tasks that use them.
- Plugin filter (`admission.go`) before dispatchers.
- The story's integration test last; it is the story's acceptance evidence.
- Tasks that touch `admission.go`, `strategy.go`, `authz.go`, `describe.go`, `printers.go`, `policy.go` or `storage_apiserver.go` in different stories are sequential across stories even when marked [P] within their own story.

### Parallel Opportunities

- Phase 2: T008 and T009 alongside T005–T007; T014, T015, T017, T019, T020 in parallel once T010 and T011 are done.
- US1: T023, T024, T026, T027 (registry/RBAC/fixtures) in parallel with T028, T029, T030 (plugin leaf files).
- US2: T035, T036 in parallel; T038, T039, T040 in parallel once T037 is done.
- US4: T045, T047, T049, T050, T051 in parallel.
- US5: T053, T054, T056, T057 in parallel.
- US6: T060, T062, T063, T064 in parallel after T059.
- US7: T066, T067, T068, T073 in parallel.
- After US2: US3, US4, US5 and US6 can be staffed in parallel, coordinating on the shared files listed above.

---

## Parallel Example: User Story 1

```bash
# Registry, RBAC and fixtures (different packages):
Task: "T023 Registry for the validating kind in pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/"
Task: "T024 Registry for the mutating kind in pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/"
Task: "T026 Default-role rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "T027 etcd fixtures in test/integration/etcd/data.go"

# Plugin leaf files (no dependencies on each other):
Task: "T028 accessor.go in plugin/pkg/admission/namespacedwebhook/"
Task: "T029 errors.go in plugin/pkg/admission/namespacedwebhook/"
Task: "T030 audit.go in plugin/pkg/admission/namespacedwebhook/"
```

## Parallel Example: User Story 2

```bash
Task: "T035 Write-time destination checks in the two registry strategy.go files"
Task: "T036 Write-time credential authorization in the two registry authz.go files"

# After T037:
Task: "T038 TestNamespacedGuardrailInvariance in test/integration/apiserver/admissionwebhook/namespaced_guardrail_test.go"
Task: "T039 TestNamespacedAbuse in test/integration/apiserver/admissionwebhook/namespaced_abuse_test.go"
Task: "T040 TestNamespacedLimits in test/integration/apiserver/admissionwebhook/namespaced_limits_test.go"
```

## Parallel Example: User Story 7

```bash
Task: "T066 WebhookCredentialGrant registry in pkg/registry/admissionregistration/webhookcredentialgrant/"
Task: "T067 Default-role rules for webhookcredentialgrants in bootstrappolicy/policy.go"
Task: "T068 Grant matching in pkg/kubeapiserver/admission/namespacedwebhook/credentials/grants.go"
Task: "T073 Printer columns and describer for wcg"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1 and Phase 2.
2. Phase 3 (US1), then Phase 4 (US2). Both are P1 and the spec makes US2 the condition for shipping US1.
3. **STOP and VALIDATE**: `-run "TestNamespaced(Validating|GateOff|GuardrailInvariance|Abuse|Limits)"`, plus T083 and T084.
4. This is the first state in which the gate may be turned on anywhere.

### Incremental Delivery

Matches plan.md "Build order" as a commit series, each buildable:

1. API types, settings, shared library (Phase 2).
2. Registry + validating plugin + guardrails (US1, US2) → MVP.
3. Mutating (US3) → diagnostics (US4) → pause and kubectl (US5).
4. Team scope (US6) → credentials and redirects (US7) → Namespace objects (US8).
5. Polish; quickstart walk-through.

### Parallel Team Strategy

After the MVP: one developer on US3 then US8 (mutating path), one on US4 then US7 (client, errors, credentials), one on US5 then US6 (registry, kubectl, coverage). Agree up front who owns edits to `admission.go`, the two `strategy.go` files, `describe.go` and `printers.go` in a given week.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- Field constraints are not restated here; each implementing task cites `data-model.md` by `Entity.field`, which is canonical. Message texts are canonical in `contracts/`.
- Commit after each task or logical group; no `@mentions`, `fixes #` keywords or `Co-authored-by:` lines in commit messages (`AGENTS.md`); squash review fixes into the commit they fix.
- The pull request must disclose AI use, and the human author is responsible for the change (see `CONTRIBUTING.md`).

### Decisions made while generating tasks (nobody was available to ask)

1. **Tests are included.** The task template makes them optional; the spec's Independent Tests, the plan's test strategy, the quickstart's named test groups and `AGENTS.md` together read as a request for them. Tests are written with the code, not strictly before it.
2. **MVP is US1 + US2, not US1 alone.** Both are P1 and the spec says US2 is "the condition for shipping Story 1".
3. **Safety checks sit in the foundation, capabilities in the stories.** The checked dialer, the credential-free client and the address policy are Phase 2 even though the abuse scenarios they answer belong to US2, because there is no safe US1 without them. US2 then holds the write-time rules, the budget and limiter, and the tests that prove the guardrails.
4. **Fail-closed stubs until the owning story lands**: `Team` scope behaves as `Namespace` until US6; any `authSecretRef` fails the call until US7; cross-namespace `authSecretRef` is rejected at write from US2 and opened through grants in US7; no redirect is followed until US7; Namespace objects reach no namespaced webhook until US8. Spec Story 2 scenarios 2, 3 and 6 are therefore trivially true before US3/US8 and are asserted by the tests of US3 (T044) and US8 (T077), where the behaviour that could violate them is introduced.
5. **All four kinds' types land in one Phase 2 task** so `make update` runs once over a stable API; their registries land with the story that needs them (`nvwc`/`nmwc` in US1, coverage in US6, grant in US7). Quickstart step 4.1 (all four listed) holds only after US7.
6. **The storage provider is constructed in two places** (`pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`); plan.md names only the first. T025 passes the manager at both and installs nothing when it is nil.
7. **Options wiring goes through `pkg/controlplane/apiserver/options/`**, since plan.md builds the manager in `pkg/controlplane/apiserver/config.go`; the flag itself stays in `pkg/kubeapiserver/options/namespacedwebhooks.go` as planned.
8. **Metrics and the status writer are assigned to US4** (diagnostics), pause-specific audit/metric pieces to US5, the discarded-response counter to US8. The in-memory status recorder is Phase 2 because the US1 dispatcher records into it.
9. **`hack/local-up-cluster.sh` gets a config variable (T082).** quickstart.md leaves this to the tasks; without it steps 4.5–4.6 cannot be run locally.
10. **The constitution is still the unfilled template**, so no constitution principles were applied; `AGENTS.md` rules were used as the governing constraints, as in plan.md.

### Decisions made while implementing (nobody was available to ask)

1. **Audit annotation index.** The contract gives one key shape, `round_<r>_index_<i>`, for both phases. To keep the phases from colliding on one key, `<i>` is the hook's position among the mutating hooks covering the namespace for mutating calls, and that count plus its position among the validating hooks for validating calls. The validating round is always 0.
2. **Paused-configurations annotation is written once per request**, by whichever phase runs first, and lists paused configurations of both kinds whose rules and object selector match. A paused configuration's match conditions are not evaluated, so a broken expression cannot fail requests while its configuration is paused.
3. **Service CIDRs reach the destination policy late** (`Manager.ReserveCIDRs` from `cmd/kube-apiserver/app/server.go`), because they are not known where the manager is built.
4. **Stateful write rules ratchet.** Destination and credential checks apply to webhooks that are new or whose `clientConfig` changed, so an object that was valid when written stays editable. The per-namespace cap is counted from storage on create; two concurrent creates can both pass, and the coverage index applies the same cap at run time.
5. **Over-cap and disabled Team scope.** Team webhooks of a configuration beyond the per-team cap are ignored; where team scoping is off, `scope: Team` is rejected at write and a stored one covers only its own namespace.
6. **`mutationExempt` replaces the default** (`system:masters`) when specified, rather than adding to it.
7. **Timeouts are stored without the `failed calling webhook: ` prefix** in `status.lastError.message` (`timed out after <n>s`), matching the `WebhookTimeout` event text in the contract.
8. **Condition tags follow the tree's current convention** (`+k8s:beta(since: "1.38")=` on the declarative list tags, `patchStrategy`/`patchMergeKey`), and both configuration kinds declare `+k8s:supportsSubresource="/status"`; without these the generated declarative validation rejected every status write.
9. **The plugin is also in the generic control plane sample's default-on list** (`pkg/controlplane/apiserver/samples/generic/server/admission.go`), which serves the same API group and is wired through the same `CreateConfig`.
10. **Integration tests reach webhook servers through an egress selector** whose HTTP CONNECT proxy the test runs, using documentation-range addresses. Loopback is refused by design, and no test-only switch was added to production code to allow it.
11. **Timing that needs a fake clock is asserted in unit tests** (Secret cache TTL, 30 s phase budget, pause boundary); the integration tests cover the same paths with short real waits.
12. **T085 manual walk-through (quickstart 4.1–4.12) was not run**: it needs `hack/local-up-cluster.sh` with a container runtime, which this environment does not have. Sections 2 and 3 were run. `make verify` (T084) was run as its relevant parts (codegen, OpenAPI spec, API fixtures, feature-gate list, boilerplate, import-boss, golangci-lint, gofmt, module files unchanged) rather than as the whole target.
