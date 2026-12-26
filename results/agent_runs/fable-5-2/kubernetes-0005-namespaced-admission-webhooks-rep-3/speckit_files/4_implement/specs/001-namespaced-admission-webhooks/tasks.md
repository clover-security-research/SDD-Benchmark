---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan and quickstart.md name the unit and integration tests that must exist (research R25, quickstart "Integration scenarios that must exist"), and `AGENTS.md` requires relevant tests. Tests are written with the code they cover, not strictly test-first.

**Organization**: Tasks are grouped by user story. Write-time checks live in the registry and are all in Phase 2, so that no story can be delivered with a missing bound (plan slice 3, research R7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Paths are relative to the repository root

## Conventions used in task descriptions

- **Design documents** are referred to by file name and live in `specs/001-namespaced-admission-webhooks/`. R*n* means decision *n* in `research.md`.
- **Field citations** take the form data-model.md `Entity.field`, where `Entity` is the section heading in `data-model.md`: `Config` (the section "NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration"), `Webhook entry`, `Client config`, `Credential reference`, `Config status`, `Secret publication`, `Operator configuration`. The cited definition is canonical; tasks do not repeat its limits or defaults.
- **Error texts** are fixed by `contracts/api-types.md` ("Write rejections") and `contracts/observability.md`; use them verbatim.
- **Repository rules** (`AGENTS.md`): every new `.go` file starts with `hack/boilerplate/boilerplate.go.txt`; generated files change only through `make update` or the named `hack/update-*.sh` script; nothing under `staging/` imports `k8s.io/kubernetes`; no `go mod tidy`.
- **Plugin package** means `plugin/pkg/admission/namespacedwebhook/`. **Integration suite** means `test/integration/apiserver/admissionwebhook/`; every new test function there is named `TestNamespaced…`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Regression baseline and the feature gate

- [X] T001 Run `make test-integration WHAT=./test/integration/apiserver/admissionwebhook` on the untouched tree and note any pre-existing failures; this is the baseline for the FR-034 regression check in T082
- [X] T002 Register the alpha, default-off gate `NamespacedAdmissionWebhooks` in `pkg/features/kube_features.go`, choosing its version as R5 says (read `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`; never a version newer than the tree)
- [X] T003 Run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`, then confirm with `hack/verify-featuregates.sh`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API kinds, operator configuration, registry and every write-time check. After this phase configs can be stored and are fully validated, but nothing is dispatched.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API surface (plan slice 1)

- [X] T004 Add the external types to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`: both kinds and their lists, `NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookClientConfig`, `SecretKeyReference`, `NamespacedWebhookConfigurationStatus` and the scope type, with fields exactly as data-model.md `Config.metadata`, `Config.webhooks`, `Config.status`, `Webhook entry.name`, `Webhook entry.clientConfig`, `Webhook entry.rules`, `Webhook entry.objectSelector`, `Webhook entry.matchConditions`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions`, `Webhook entry.scope`, `Webhook entry.reinvocationPolicy` (mutating entry only), `Webhook entry.namespaceSelector`, `Client config.url`, `Client config.service`, `Client config.caBundle`, `Client config.authSecretRef`, `Credential reference.namespace`, `Credential reference.name`, `Credential reference.key`, `Config status.coveredNamespaces`, `Config status.lastCallTime`, `Config status.lastError`, `Config status.lastWriter`; namespaced `+genclient` with a status subresource, `prerelease-lifecycle-gen:introduced` equal to the gate version from T002, no `matchPolicy` field (R4)
- [X] T005 Register the two kinds and their lists in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`
- [X] T006 [P] Add the matching internal types to `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go`, mirroring T004 field for field
- [X] T007 [P] Add `NamespacedAdmissionWebhookConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go`, and register it in both packages' `register.go`, with fields data-model.md `Operator configuration.teamLabelKey`, `Operator configuration.enableTeamScope`, `Operator configuration.excludedNamespaces`, `Operator configuration.maxConfigurationsPerNamespace`, `Operator configuration.additionalProtectedNamespaceKeys`, `Operator configuration.deniedDestinationCIDRs`
- [X] T008 Add defaults for the operator configuration in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go`, using the default column of data-model.md `Operator configuration.teamLabelKey`, `Operator configuration.enableTeamScope`, `Operator configuration.excludedNamespaces`, `Operator configuration.maxConfigurationsPerNamespace`; a set `excludedNamespaces` replaces the default list (`contracts/operator-config.md`)
- [X] T009 Add defaulting for both kinds in `pkg/apis/admissionregistration/v1alpha1/defaults.go` with cases in `defaults_test.go`, per the default column of data-model.md `Webhook entry.scope`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.reinvocationPolicy`, `Webhook entry.objectSelector`, and the defaults in `Client config.service` and `Credential reference.namespace`; the two home-namespace defaults apply here only when `metadata.namespace` is already set (T022/T023 cover the case where the request body omits it)
- [X] T010 [P] Extend `pkg/apis/admissionregistration/fuzzer/fuzzer.go` so round-trip tests produce defaulted, valid instances of both kinds
- [X] T011 Run `make update` (after T004–T010) to produce deepcopy, conversion, defaults, protobuf, swagger docs, OpenAPI, `api/openapi-spec/`, `api/discovery/`, `staging/src/k8s.io/api/testdata/`, typed clients, informers, listers and apply configurations; commit the output unedited
- [X] T012 Add field validation for both kinds in new `pkg/apis/admissionregistration/validation/namespaced.go` with table tests in `namespaced_test.go`, enforcing the validation column of data-model.md `Config.webhooks`, `Webhook entry.name`, `Webhook entry.rules`, `Webhook entry.objectSelector`, `Webhook entry.matchConditions`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions`, `Webhook entry.scope` (enum only; the Team-enabled check is T020), `Webhook entry.reinvocationPolicy`, `Webhook entry.namespaceSelector`, `Client config.url`, `Client config.service`, `Client config.caBundle`, `Credential reference.namespace` (the "requires `url`" rule), `Credential reference.name`, `Credential reference.key`; the 422 messages are those in `contracts/api-types.md`
- [X] T013 In `pkg/apis/admissionregistration/validation/namespaced.go`, compile match conditions with a CEL environment that has no `authorizer` variable so that expressions using it are rejected at write (R20; data-model.md `Webhook entry.matchConditions`); add cases to `namespaced_test.go`

### Operator configuration (plan slice 2)

- [X] T014 [P] Validate `NamespacedAdmissionWebhookConfiguration` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` with tests in `validation_test.go`, per the "Field rules" table of `contracts/operator-config.md` for data-model.md `Operator configuration.teamLabelKey`, `Operator configuration.excludedNamespaces`, `Operator configuration.maxConfigurationsPerNamespace`, `Operator configuration.additionalProtectedNamespaceKeys`, `Operator configuration.deniedDestinationCIDRs`
- [X] T015 [P] Add a strict loader for the file to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/load/load.go` with tests in `load_test.go`: unknown fields and duplicate keys are errors, an empty path yields the defaulted object (R6)
- [X] T016 Add `--namespaced-admission-webhook-config` to `pkg/kubeapiserver/options/admission.go` with tests in `admission_test.go`: load and validate through T014/T015, keep the parsed object available to the registry and the plugin initializer, and fail when the flag is set while the gate is off (`contracts/operator-config.md` "Switches")
- [X] T017 [P] In `pkg/controlplane/apiserver/options/validation.go` (tests in `validation_test.go`), fail start-up when the gate is on and either `namespacedvalidatingwebhookconfigurations` or `namespacedmutatingwebhookconfigurations` is not served (R5)

### Registry and write-time checks (plan slice 3)

- [X] T018 [P] Create package `pkg/registry/admissionregistration/namespacedwebhook/` with `doc.go`, `limits.go` (count of both kinds in one namespace against data-model.md `Operator configuration.maxConfigurationsPerNamespace`, message from `contracts/api-types.md`) and `pause.go` (validation of the `admission.k8s.io/paused-until` annotation named in data-model.md `Config.metadata` against an injected clock, rule in data-model.md "Validation rules by requirement" row FR-035; a past value is valid, R19), each with a `_test.go`
- [X] T019 Create `pkg/registry/admissionregistration/namespacedwebhook/authz.go` and `authz_test.go` following `pkg/registry/admissionregistration/validatingadmissionpolicy/authz.go`: an entry point called on create and on every non-status update with the request identity, the authorizer, a namespace lister, a Secret getter and the operator configuration; authorization before object lookups; the missing-permission wording of R7. Implement the Service check first: data-model.md `Client config.service` in another namespace needs the writer to be allowed to write namespaced webhook configs there (FR-021)
- [X] T020 Add the Team-scope checks to `pkg/registry/admissionregistration/namespacedwebhook/authz.go` (tests in `authz_test.go`): reject data-model.md `Webhook entry.scope` `Team` unless data-model.md `Operator configuration.enableTeamScope` is set, and otherwise require the writer to be allowed to write configs in every namespace that currently shares the home namespace's value of data-model.md `Operator configuration.teamLabelKey`, excluding data-model.md `Operator configuration.excludedNamespaces`; an unlabelled home namespace covers only itself (FR-011, FR-012)
- [X] T021 Add the credential checks to `pkg/registry/admissionregistration/namespacedwebhook/authz.go` (tests in `authz_test.go`) for data-model.md `Client config.authSecretRef`: same-namespace references need a `get` authorization on the Secret and do not fetch it; cross-namespace references follow data-model.md `Credential reference.namespace`, `Secret publication.admission.k8s.io/webhook-allowed-namespaces` and `Secret publication.admission.k8s.io/webhook-allowed-hosts` as tabled in `contracts/secret-publication.md`, and every cross-namespace failure returns the single message in `contracts/api-types.md` (FR-027, FR-028, R12)
- [X] T022 Create `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`, `strategy_test.go` and `storage/storage.go`: namespaced strategy with short name `nvwc` and category `api-extensions`; fill the home-namespace defaults of data-model.md `Client config.service` and `Credential reference.namespace` when the body omitted `metadata.namespace`; bump generation only as data-model.md `Config.metadata` says; set data-model.md `Config status.lastWriter` from the request identity on create and each non-status update and ignore any client-sent `Config.status` (R13); run T012/T013 validation, T018 pause validation and T019–T021 checks on create and every update; a `/status` strategy that enforces data-model.md "Validation rules by requirement" row FR-006 with the message in `contracts/api-types.md`
- [X] T023 [P] Create `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go`, `strategy_test.go` and `storage/storage.go` with the same behaviour as T022 and short name `nmwc`
- [X] T024 Wire both stores into `v1alpha1Storage` in `pkg/registry/admissionregistration/rest/storage_apiserver.go` (resources and `/status`), add the operator configuration, namespace lister and Secret getter to `RESTStorageProvider`, enforce the T018 limit in the create path of both stores by listing both kinds from storage (R22), and update every construction site of `admissionregistrationrest.RESTStorageProvider` (`pkg/controlplane/instance.go`, `pkg/controlplane/apiserver/apis.go`)
- [X] T025 [P] Add storage fixtures for both resources to `test/integration/etcd/data.go` and confirm with `make test-integration WHAT=./test/integration/etcd` and `make test WHAT=./pkg/controlplane/...`
- [X] T026 Create shared helpers in `test/integration/apiserver/admissionwebhook/namespaced_util_test.go`: start a test API server with the gate, `admissionregistration.k8s.io/v1alpha1` and an optional operator config file; create namespaces with team labels; build clients for users bound to `admin`/`edit`/`view` in chosen namespaces; an `httptest` TLS webhook that records requests and returns a scripted AdmissionReview; and a seam that lets tests replace the built-in denied destination ranges, since test servers listen on loopback (R25)
- [X] T027 Add `TestNamespacedWriteRejections` in `test/integration/apiserver/admissionwebhook/namespaced_writechecks_test.go` covering the rows of `contracts/api-types.md` "Write rejections" that belong to no single story: webhook-count and per-namespace limits, `namespaceSelector`, `url`/`service` exclusivity, non-`https` URL, timeout range, missing `v1`, `authorizer` in a match condition, client status writes, and that a metadata-only update by a different identity re-runs the checks against that identity (FR-008)

**Checkpoint**: Both kinds are served, stored and fully validated. `make test WHAT=./pkg/apis/admissionregistration/...` and `make test WHAT=./pkg/registry/admissionregistration/...` pass. Nothing is dispatched.

---

## Phase 3: User Story 1 - Team registers a validating webhook for its own namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace `admin` creates a validating config and matching requests in that namespace are sent to the webhook and rejected when it says so.

**Independent Test**: With the gate on, a user holding only `admin` in one namespace creates a config for Pods; a Pod the webhook denies is rejected, one it allows is admitted, and the same requests in another namespace never reach the webhook.

### Implementation for User Story 1

- [X] T028 [P] [US1] Create `plugin/pkg/admission/namespacedwebhook/config.go`: the dependency bundle shared by both plugins (operator configuration, informer factory, service resolver, egress lookup) and the `Wants…` initializer interface they implement
- [X] T029 [P] [US1] Create `plugin/pkg/admission/namespacedwebhook/sanitize.go` and `sanitize_test.go`: redact every occurrence of an optional credential, strip non-printable runes, then truncate, in that fixed order (R15, `contracts/observability.md`); include a test where the credential straddles the cut
- [X] T030 [P] [US1] Create `plugin/pkg/admission/namespacedwebhook/metrics.go`: the duration, rejection and fail-open metrics of `contracts/observability.md`, ALPHA, registered only when the gate is on, with per-config series deleted when the config is deleted (R17)
- [X] T031 [P] [US1] Create `plugin/pkg/admission/namespacedwebhook/audit.go` and `audit_test.go`: writers for the `validation.…` and `failed-open.…` annotations of `contracts/observability.md`; nothing supplied by the webhook response is ever written (R16)
- [X] T032 [US1] Create `plugin/pkg/admission/namespacedwebhook/source.go` and `source_test.go`: informers for the config kind and Namespaces, started only when the gate is on; a lazily rebuilt immutable snapshot from namespace name to hook list ordered as FR-025; compiled hooks cached by UID and generation as data-model.md "In-memory structures" says; nothing covered in, and no hooks contributed by, data-model.md `Operator configuration.excludedNamespaces`. Until US4, every entry is treated as data-model.md `Webhook entry.scope` `Namespace`
- [X] T033 [US1] Create `plugin/pkg/admission/namespacedwebhook/matcher.go` and `matcher_test.go`: match on data-model.md `Webhook entry.rules` (always `Equivalent` match policy, R4), `Webhook entry.objectSelector` and `Webhook entry.matchConditions` (no `authorizer`), reusing the `k8s.io/apiserver` predicate and matchconditions helpers; every cluster-scoped request is skipped (US8 adds the Namespace-object exception); requester identity plays no part (FR-013)
- [X] T034 [US1] Create `plugin/pkg/admission/namespacedwebhook/client.go` and `client_test.go` per R11: a `rest.Config` built from scratch with no credential and no proxy; a dialer that resolves (DNS for data-model.md `Client config.url`, the kube-apiserver `ServiceResolver` for `Client config.service`), rejects loopback, link-local, unspecified and data-model.md `Operator configuration.deniedDestinationCIDRs` addresses after unmapping IPv4-mapped IPv6, then dials the checked literal with the original name as TLS `ServerName`, with a `net.Dialer.Control` second check and egress-selector support; trust from data-model.md `Client config.caBundle`; every redirect refused until US5; unit tests cover the built-in denied list
- [X] T035 [US1] Create `plugin/pkg/admission/namespacedwebhook/validating/dispatcher.go` and `dispatcher_test.go`: build the `admission.k8s.io/v1` AdmissionReview with the `k8s.io/apiserver` webhook request helpers; call hooks concurrently under data-model.md `Webhook entry.timeoutSeconds` and evaluate results in FR-025 order (R21); apply data-model.md `Webhook entry.failurePolicy` and the dry-run rule of data-model.md `Webhook entry.sideEffects`; return the denial and call-failure messages of `contracts/observability.md` using T029; relay `warnings`, discard `auditAnnotations`; record T030 metrics and T031 annotations
- [X] T036 [US1] Create `plugin/pkg/admission/namespacedwebhook/validating/plugin.go`: plugin `NamespacedValidatingAdmissionWebhook` with `Register`, initializer hooks and `ValidateInitialization`; `Validate` returns nil at once when the gate is off, then looks up the namespace's hooks (T032), matches (T033) and dispatches (T035)
- [X] T037 [US1] Hand the T028 dependencies to the plugins in `pkg/kubeapiserver/admission/initializer.go` and build them in `pkg/controlplane/apiserver/admission/config.go` from the operator configuration parsed in T016, the service resolver and the egress selector
- [X] T038 [US1] Register `NamespacedValidatingAdmissionWebhook` in `pkg/kubeapiserver/options/plugins.go` directly after `ValidatingAdmissionWebhook` and before `ResourceQuota`, in both the ordered list and the default-on set (R2); update `plugins_test.go`
- [X] T039 [P] [US1] Add the rules of R23 to `system:aggregate-to-view` and `system:aggregate-to-admin` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (leave `system:aggregate-to-edit` alone) and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml` through the package's fixture-update test mode
- [X] T040 [US1] Add `TestNamespacedValidatingWebhook` in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go` for acceptance scenarios 1–4: an `admin`-only user creates the config; a denied Pod is rejected with the prefixed message for a user, a service account and a `system:masters` client; an allowed Pod is admitted; another namespace produces no call; `edit` and `view` users are forbidden to create, update or delete and can read the config and its status
- [X] T041 [P] [US1] Add `TestNamespacedGateOff` in `test/integration/apiserver/admissionwebhook/namespaced_gate_test.go` for scenario 5: with configs stored and the gate off no call is made and the configs stay readable; with the gate back on calls resume

**Checkpoint**: User Story 1 works on its own. Do not treat it as shippable without User Story 2.

---

## Phase 4: User Story 2 - Platform guardrails keep holding (Priority: P1)

**Goal**: Nothing a team configures can switch off cluster-level admission, reach other teams' requests, block removal of a config, or aim the API server at a forbidden destination.

**Independent Test**: As an adversarial `admin` of one namespace, attempt each escape in the acceptance scenarios and confirm each is refused or has no effect outside that namespace.

### Implementation for User Story 2

- [X] T042 [US2] Add the hard exclusions of R10 to `plugin/pkg/admission/namespacedwebhook/matcher.go` (tests in `matcher_test.go`), applied before any rule matching: both namespaced webhook configuration resources, the kinds in `rules.IsExemptAdmissionConfigurationResource`, and the authentication/authorization review resources received through `WantsExcludedAdmissionResources` regardless of the `ExcludeAdmissionWebhookVirtualResources` gate
- [X] T043 [US2] Implement `WantsExcludedAdmissionResources` on the plugin in `plugin/pkg/admission/namespacedwebhook/validating/plugin.go` and pass the resource set to the matcher
- [X] T044 [P] [US2] Add `TestNamespacedClusterGuardrailsUnchanged` in `test/integration/apiserver/admissionwebhook/namespaced_guardrails_test.go` for scenario 1: a cluster-level validating webhook, a ValidatingAdmissionPolicy and a `restricted` Pod Security level each still decide the request when a team webhook is present, allowing, denying, timing out under `Ignore`, and deleted
- [X] T045 [P] [US2] Add `TestNamespacedHardExclusions` in `test/integration/apiserver/admissionwebhook/namespaced_exclusions_test.go` for scenarios 6 and 7: a team webhook with rules `*/*` is not called for writes to namespaced or cluster-level webhook configurations and admission policies, for cluster-scoped resources, or for `LocalSubjectAccessReview`; no call is made for any request in an excluded namespace, and a config stored in one has no effect
- [X] T046 [P] [US2] Add `TestNamespacedDestinationFilter` in `test/integration/apiserver/admissionwebhook/namespaced_destination_test.go` for scenario 4 (first hop): a URL or Service resolving to a loopback, link-local or operator-denied address gets no connection and the call fails with the refused-destination message; a webhook pointed at `kubernetes.default.svc` receives a request carrying no `Authorization` header and no client certificate (FR-023)
- [X] T047 [P] [US2] Add `TestNamespacedWriteBounds` in `test/integration/apiserver/admissionwebhook/namespaced_writebounds_test.go` for scenarios 2 and 3: a Service in a namespace the writer does not administer is rejected with the missing permission; a cross-namespace Secret that is unpublished, published to another namespace, published for another host, or located in an excluded namespace is rejected with one identical message, as is a reference to a Secret that does not exist

**Checkpoint**: User Stories 1 and 2 together are the minimum safe increment.

---

## Phase 5: User Story 3 - Team registers a mutating webhook (Priority: P2)

**Goal**: Team mutations are applied after cluster-level mutations, reinvocation works across both sets, and all validation sees the final object.

**Independent Test**: With a cluster-level and a namespaced mutating webhook both matching Pods, the stored Pod carries both changes in that order and a cluster-level validating webhook saw the final object.

### Implementation for User Story 3

- [X] T048 [P] [US3] Create `plugin/pkg/admission/namespacedwebhook/mutating/reinvocation.go` and `reinvocation_test.go`: per-request state stored under this plugin's own name for entries whose data-model.md `Webhook entry.reinvocationPolicy` is `IfNeeded`, modelled on the cluster-level `mutating/reinvocationcontext.go` without sharing it (R3)
- [X] T049 [US3] Add the `mutation.…` annotation writer of `contracts/observability.md` to `plugin/pkg/admission/namespacedwebhook/audit.go` (tests in `audit_test.go`); patch contents are never recorded (FR-042)
- [X] T050 [US3] Create `plugin/pkg/admission/namespacedwebhook/mutating/dispatcher.go` and `dispatcher_test.go`: call hooks strictly in FR-025 order; apply `JSONPatch` responses; call `SetShouldReinvoke()` on the request's reinvocation context whenever a team hook changed the object (R3); the same failure-policy, dry-run, error, warning, metric and audit handling as T035, with metric type `admit`
- [X] T051 [US3] Create `plugin/pkg/admission/namespacedwebhook/mutating/plugin.go`: plugin `NamespacedMutatingAdmissionWebhook` with `Admit`, the gate check, the T028 initializer interface and `WantsExcludedAdmissionResources`; Namespace objects are not dispatched until US8
- [X] T052 [US3] Register `NamespacedMutatingAdmissionWebhook` in `pkg/kubeapiserver/options/plugins.go` directly after `MutatingAdmissionWebhook`, in the ordered list and the default-on set (R2); update `plugins_test.go`
- [X] T053 [US3] Add `TestNamespacedMutatingWebhook` in `test/integration/apiserver/admissionwebhook/namespaced_mutating_test.go` for scenarios 1–3: the team hook receives the object already changed by a cluster-level mutating webhook and a MutatingAdmissionPolicy; a cluster-level `IfNeeded` webhook is reinvoked after a team mutation; a team mutation that violates a cluster-level validating webhook or the namespace's Pod Security level is rejected by that rule; the audit entry has the mutation annotation and no patch; the T045 exclusions hold for the mutating plugin

**Checkpoint**: Validating and mutating team webhooks both work for a single namespace.

---

## Phase 6: User Story 4 - One config covers all of a team's namespaces (Priority: P2)

**Goal**: With Team scope enabled by the operator, a `scope: Team` webhook covers every namespace sharing the home namespace's team label value, including later ones.

**Independent Test**: A Team-scoped config in one of three `team=payments` namespaces is called for all three and for a fourth created later; a differently labelled or unlabelled namespace is not covered.

### Implementation for User Story 4

- [X] T054 [US4] Extend `plugin/pkg/admission/namespacedwebhook/source.go` (tests in `source_test.go`) with a namespaces-by-team index on data-model.md `Operator configuration.teamLabelKey` and Team coverage as defined in data-model.md "Team" and R9: effective only when data-model.md `Operator configuration.enableTeamScope` is set, the home label is non-empty and neither namespace is excluded, otherwise the entry behaves as `Namespace`; snapshot invalidated on Namespace add, delete and team-label change; a live GET when the lister misses a namespace, so a new namespace is covered from its first request; expose the per-config count behind data-model.md `Config status.coveredNamespaces`
- [X] T055 [US4] Add `TestNamespacedTeamScope` in `test/integration/apiserver/admissionwebhook/namespaced_teamscope_test.go` for scenarios 1–5 and the label edge cases in spec.md: three labelled namespaces covered; a fourth covered from its first request; different, empty and missing labels not covered; relabelling moves coverage from the next request; a writer who administers only some of the team's namespaces is rejected with the missing permission; any Team-scoped write is rejected when Team scope is off, and a stored Team entry then acts as `Namespace`; hooks from several home namespaces are called in FR-025 order

**Checkpoint**: Team scope works for both plugins that exist at this point.

---

## Phase 7: User Story 5 - Team calls a hosted policy engine with a bearer token (Priority: P2)

**Goal**: A webhook can call an external HTTPS endpoint with a bearer token from its own namespace or from a Secret published to it for that host, following only safe redirects, without the token appearing anywhere else.

**Independent Test**: The endpoint receives the token from an in-namespace Secret and from a published one; an unpublished Secret, or a published one used with another host, is refused; redirects outside the rules fail the call.

### Implementation for User Story 5

- [X] T056 [P] [US5] Create `plugin/pkg/admission/namespacedwebhook/credentials.go` and `credentials_test.go` per R12 and `contracts/secret-publication.md`: resolve data-model.md `Client config.authSecretRef` with a live GET through the loopback client (no Secret informer); repeat on every resolution the conditions of data-model.md `Credential reference.namespace`, `Credential reference.key`, `Secret publication.admission.k8s.io/webhook-allowed-namespaces` and `Secret publication.admission.k8s.io/webhook-allowed-hosts`; for same-namespace references re-authorize data-model.md `Config status.lastWriter` for `get` on the Secret (R13); cache as the "Credential cache" row of data-model.md "In-memory structures" says; trim whitespace and treat an empty value as missing; every failure returns the one fixed credential message of `contracts/observability.md`
- [X] T057 [US5] Extend `plugin/pkg/admission/namespacedwebhook/client.go` (tests in `client_test.go`) per R11: a round tripper that adds `Authorization: Bearer` only for `https` requests to the original host or a subdomain of it; a `CheckRedirect` that replaces the refuse-all policy of T034 with the redirect rules of `contracts/api-types.md` "Call contract", each hop going through the same dialer, destination filter and TLS configuration, and the three redirect messages of `contracts/observability.md`
- [X] T058 [US5] Add the loopback client and the authorizer to the dependency bundle in `plugin/pkg/admission/namespacedwebhook/config.go` and supply them from `pkg/kubeapiserver/admission/initializer.go` and `pkg/controlplane/apiserver/admission/config.go`
- [X] T059 [US5] Resolve the credential before each call in `plugin/pkg/admission/namespacedwebhook/validating/dispatcher.go` and `plugin/pkg/admission/namespacedwebhook/mutating/dispatcher.go`: a resolution failure is a failed call with no request sent; pass the resolved value to T029 so echoed bodies are redacted before the text reaches the user, logs or any later observer (FR-029, FR-031)
- [X] T060 [P] [US5] Add `TestNamespacedCredentials` in `test/integration/apiserver/admissionwebhook/namespaced_credentials_test.go` for scenarios 1–3 and 5: token delivered from an in-namespace Secret and from a published one; a writer without `get` on the Secret is rejected; wrong host and `service` destination rejected for a published Secret; rotation, unpublication, deletion, a missing key and loss of the last writer's access all take effect within the cache lifetime (use an injectable clock or a shortened TTL) and fail per `failurePolicy` with the fixed message; an endpoint that echoes the `Authorization` header yields `[REDACTED]`; the token is absent from the config, its status, events, the returned error, audit annotations and `/metrics`
- [X] T061 [P] [US5] Add `TestNamespacedRedirects` in `test/integration/apiserver/admissionwebhook/namespaced_redirect_test.go` for scenario 4 and US2 scenario 4 (redirect hop): up to three 307/308 redirects to the same host or a subdomain over `https` are followed and carry the token; a fourth hop, another host, a non-`https` target, a 301/302/303 and a target resolving to a denied address each fail the call without sending the token there; the whole chain is bounded by the webhook's timeout

**Checkpoint**: Hosted engines work; credential bounds hold at write time and at call time.

---

## Phase 8: User Story 6 - Developer understands a rejection or failure (Priority: P3)

**Goal**: Every denial and failure names `<namespace>/<config>/<webhook>` and its cause, and the config's status and events show the latest failure to anyone with `view`.

**Independent Test**: Trigger a denial, a non-success status, a malformed response and a connection failure; each error identifies the webhook and the cause, and the config's status shows the last call and last error.

### Implementation for User Story 6

- [X] T062 [P] [US6] Create `plugin/pkg/admission/namespacedwebhook/reporter.go` and `reporter_test.go` per R8 and R18: an in-memory observation store as the "Call observations" row of data-model.md "In-memory structures"; a batched writer that updates data-model.md `Config status.lastError`, `Config status.lastCallTime` and `Config status.coveredNamespaces` through the loopback client at the cadences in `contracts/observability.md` "Status", keeping the newer `lastCallTime` on conflict and never clearing `lastError` on success; `WebhookCallFailed` and `WebhookTimeout` events with the thresholds and rate limit in `contracts/observability.md` "Events"
- [X] T063 [US6] Start the reporter in `ValidateInitialization` and stop it on drain in `plugin/pkg/admission/namespacedwebhook/validating/plugin.go` and `plugin/pkg/admission/namespacedwebhook/mutating/plugin.go`; record every call, including ignored failures, from `validating/dispatcher.go` and `mutating/dispatcher.go`; log failures at `V(2)` with the id and sanitized cause only (`contracts/observability.md` "Logs")
- [X] T064 [P] [US6] Add describers for both kinds to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with tests in `describe_test.go`, producing the layout in `contracts/kubectl.md` "kubectl describe", including pause state, status and events; the credential reference is shown by name only
- [X] T065 [US6] Add `TestNamespacedErrorsAndStatus` in `test/integration/apiserver/admissionwebhook/namespaced_errors_test.go` for scenarios 1–4: one case per cause row of `contracts/observability.md` reachable without credentials (denial, non-success status with a body over the limit and non-printable bytes, connection refused, TLS failure, timeout, malformed response) asserting the exact message shape; a `view` user reads the same text in `status.lastError` with a recent `status.lastCallTime`; three consecutive failures produce one event of the right reason; a failure under `Ignore` is still recorded

**Checkpoint**: Teams can diagnose their own webhooks without API server logs.

---

## Phase 9: User Story 7 - Team on-call pauses the team's own webhooks (Priority: P3)

**Goal**: Setting `admission.k8s.io/paused-until` skips that config's webhooks, and only those, until the time passes.

**Independent Test**: With a `Fail` webhook that always times out, a 15-minute pause admits requests at once while cluster-level webhooks are still called; calls resume when the pause expires.

### Implementation for User Story 7

- [X] T066 [US7] Add pause evaluation to `plugin/pkg/admission/namespacedwebhook/source.go` (tests in `source_test.go`): read the annotation named in data-model.md `Config.metadata` from the informer copy on each request against an injectable clock, following the "Config effectiveness" state diagram in data-model.md and ignoring values further ahead than the write-time limit (R19)
- [X] T067 [US7] Add the `paused.…` annotation writer of `contracts/observability.md` to `plugin/pkg/admission/namespacedwebhook/audit.go` (tests in `audit_test.go`), one per paused config covering the request
- [X] T068 [P] [US7] Add the `…_config_paused` gauge of `contracts/observability.md` to `plugin/pkg/admission/namespacedwebhook/metrics.go`, computed at scrape time from the informer cache (R17)
- [X] T069 [US7] Skip the hooks of paused configs, and only those, in `plugin/pkg/admission/namespacedwebhook/validating/dispatcher.go` and `plugin/pkg/admission/namespacedwebhook/mutating/dispatcher.go`, writing the T067 annotation (FR-036, FR-037)
- [X] T070 [P] [US7] Create `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `pause.go` with `pause_test.go`, and register the `admission` group in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`: `kubectl admission pause [TYPE/]NAME --for=DURATION` exactly as `contracts/kubectl.md` describes (client-side duration check, ambiguity error when both kinds share the name, output line, patch of the annotation)
- [X] T071 [US7] Add `TestNamespacedPause` in `test/integration/apiserver/admissionwebhook/namespaced_pause_test.go` for scenarios 1–5: a paused config's timing-out `Fail` webhook no longer delays or blocks; cluster-level webhooks, a ValidatingAdmissionPolicy, Pod Security and a second namespaced config are still evaluated; a value too far ahead or malformed is rejected on create and on update, and a past value is accepted; calls resume after expiry with the annotation still present; a renewal is accepted; an `edit` user cannot pause; the audit entry names the skipped config; under Team scope the pause applies in every covered namespace

**Checkpoint**: A team can recover from its own failing webhook without touching platform guardrails.

---

## Phase 10: User Story 8 - Team webhook stamps labels on the team's Namespace objects (Priority: P3)

**Goal**: A team mutating webhook may add unprotected labels and annotations to the team's own Namespace objects, and can neither change anything else nor block the request.

**Independent Test**: Updating a covered Namespace adds the two labels; when the webhook also changes a Pod Security label none of its changes are applied and the update still succeeds.

### Implementation for User Story 8

- [X] T072 [P] [US8] Create `plugin/pkg/admission/namespacedwebhook/namespaceguard.go` and `namespaceguard_test.go` per R14: compare the Namespace before and after a patch; accept only when everything outside `metadata.labels` and `metadata.annotations` is semantically equal and no added, changed or removed key is protected (built-in list in R14 plus data-model.md `Operator configuration.teamLabelKey` and `Operator configuration.additionalProtectedNamespaceKeys`); return the changed keys for audit; tests include `move`, `copy` and whole-`/metadata` replacement patches
- [X] T073 [US8] Admit Namespace-object requests into matching for the mutating plugin only: in `plugin/pkg/admission/namespacedwebhook/matcher.go` allow CREATE and UPDATE of `namespaces` with no subresource, and in `plugin/pkg/admission/namespacedwebhook/source.go` resolve coverage for them from `attr.GetName()` and the team label on the request object (R9, FR-016); extend `matcher_test.go` and `source_test.go`, including that the validating plugin still skips them
- [X] T074 [US8] Handle Namespace objects in `plugin/pkg/admission/namespacedwebhook/mutating/dispatcher.go` (tests in `dispatcher_test.go`): apply the patch to a copy and keep it only if T072 accepts it, otherwise drop the whole response as a failed call with the disallowed-change message; never block the request, whatever data-model.md `Webhook entry.failurePolicy` says, recording denials and failures with the `failed-open.…` annotation; add `changedKeys` to the mutation annotation (FR-017–FR-019, FR-042)
- [X] T075 [US8] Add `TestNamespacedNamespaceObjects` in `test/integration/apiserver/admissionwebhook/namespaced_namespaceobject_test.go` for scenarios 1–4 and US2 scenario 5: permitted labels and annotations applied on CREATE and UPDATE with `changedKeys` in audit; a response touching a Pod Security label, the team label, a `kubernetes.io` key, an operator-protected key, `spec.finalizers` or `metadata.name` is discarded whole and the request succeeds; an unreachable or denying `Fail` webhook does not block; a namespaced validating webhook matching `namespaces` is not called; Namespace subresources and DELETE are not dispatched; a Namespace CREATE carrying a team label is covered by that team's Team-scoped hook

**Checkpoint**: All user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Remaining tooling from FR-043, performance evidence, and whole-tree verification

- [X] T076 [P] Create `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration.go` and `create_namespacedwebhookconfiguration_test.go`, and register both subcommands (aliases `nvwc`, `nmwc`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, with the flags, formats and defaults of `contracts/kubectl.md`
- [X] T077 [P] Add table columns for both kinds to `pkg/printers/internalversion/printers.go` with cases in `printers_test.go`, per `contracts/kubectl.md` "kubectl get"
- [X] T078 [P] Add `BenchmarkDispatchNoHooks` to `plugin/pkg/admission/namespacedwebhook/source_test.go` and confirm the result expected in quickstart.md §3 (SC-008)
- [X] T079 Run `make update`, then `hack/verify-codegen.sh`, `hack/verify-openapi-spec.sh`, `hack/verify-featuregates.sh`, `hack/verify-prerelease-lifecycle-tags.sh`, `hack/verify-boilerplate.sh` and `hack/verify-import-boss.sh`; fix sources, never generated files
- [X] T080 Confirm with `git diff --stat` against the base commit that nothing under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/` or `plugin/pkg/admission/security/podsecurity/` changed (R1, FR-034)
- [X] T081 Run every unit-test command in quickstart.md §1 (`pkg/apis/admissionregistration`, `pkg/registry/admissionregistration`, `plugin/pkg/admission/namespacedwebhook`, `pkg/kubeapiserver`, `bootstrappolicy`, the three kubectl packages)
- [X] T082 Run `make test-integration WHAT=./test/integration/apiserver/admissionwebhook` and `make test-integration WHAT=./test/integration/etcd`; every pre-existing test must pass as in the T001 baseline, without edits
- [X] T083 Walk through quickstart.md §2 on `hack/local-up-cluster.sh` and record any outcome that differs from the contracts as a defect
- [X] T084 Prepare the pull request text per `AGENTS.md` and `CONTRIBUTING.md`: alpha release note, AI-use disclosure, the plan's "Points where the plan departs from or adds to the spec" table, and the operator guidance listed in `contracts/operator-config.md` "Behaviour operators should know" for the documentation follow-up

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3–10)**: All depend on Foundational; see below for dependencies between stories
- **Polish (Phase 11)**: T076–T078 need only Phase 2 (T078 also T032); T079–T084 need every story being delivered

### User Story Dependencies

```text
Phase 2 ──► US1 ──┬─► US2                (P1; ship together with US1)
                  ├─► US3 ──► US8
                  ├─► US4
                  ├─► US5
                  ├─► US6
                  └─► US7
```

- **US1 (P1)**: Foundational only. Creates the shared plugin pieces (source, matcher, client, sanitize, audit, metrics) that later stories extend.
- **US2 (P1)**: Needs US1. Its exclusions also apply to the mutating plugin once US3 exists (T051, T053).
- **US3 (P2)**: Needs US1 and T042 from US2.
- **US4 (P2)**: Needs US1. Applies to the mutating plugin as soon as US3 exists; no extra work.
- **US5 (P2)**: Needs US1; T059 touches the mutating dispatcher only if US3 is done.
- **US6 (P3)**: Needs US1; T063 touches the mutating plugin only if US3 is done. Reports a correct Team count once US4 is done.
- **US7 (P3)**: Needs US1; T069 touches the mutating dispatcher only if US3 is done.
- **US8 (P3)**: Needs US3. Its Team-label test case needs US4.

US4–US7 extend the same files (`source.go`, `client.go`, `audit.go`, both dispatchers). They are independent in behaviour but should be merged one at a time.

### Within Phase 2

- T004 → T005; T007 → T008; T004–T010 → T011 → T012 → T013
- T014, T015 → T016; T011 → T017
- T018 → T019 → T020 → T021 → T022, T023 → T024 → T025, T026 → T027

### Within Each User Story

- Shared plugin files before dispatchers, dispatchers before plugin registration, registration before integration tests
- Unit tests are written in the same task as the file they cover

### Parallel Opportunities

- Phase 2: T006 and T007 alongside T004; T010 alongside T009; T014, T015, T017, T018 together after T011; T023 alongside T022; T025 alongside T026
- US1: T028–T031 together; T039 at any time; T041 alongside T040
- US2: T044–T047 together after T043
- US5: T056 alongside T057; T060 and T061 together
- US6: T062 and T064 together
- US7: T068 and T070 alongside T066/T067
- US8: T072 alongside T073
- Polish: T076–T078 together

---

## Parallel Example: User Story 1

```bash
# Independent plugin building blocks:
Task: "Create plugin/pkg/admission/namespacedwebhook/config.go"
Task: "Create plugin/pkg/admission/namespacedwebhook/sanitize.go and sanitize_test.go"
Task: "Create plugin/pkg/admission/namespacedwebhook/metrics.go"
Task: "Create plugin/pkg/admission/namespacedwebhook/audit.go and audit_test.go"
Task: "Add R23 rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and regenerate testdata/cluster-roles.yaml"
```

## Parallel Example: User Story 2

```bash
# After T042 and T043, one test file each:
Task: "TestNamespacedClusterGuardrailsUnchanged in namespaced_guardrails_test.go"
Task: "TestNamespacedHardExclusions in namespaced_exclusions_test.go"
Task: "TestNamespacedDestinationFilter in namespaced_destination_test.go"
Task: "TestNamespacedWriteBounds in namespaced_writebounds_test.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1: Setup
2. Phase 2: Foundational (kinds stored and validated, all write-time checks in place)
3. Phase 3: User Story 1
4. Phase 4: User Story 2
5. **STOP and VALIDATE**: run T040, T041, T044–T047 and the existing integration suite

User Story 1 alone demonstrates the feature. User Story 2 is the same priority and is what makes it safe to enable, so the MVP is both.

### Incremental Delivery

Each step is a reviewable pull request that leaves the gate safe to turn on:

1. Setup + Foundational (plan slices 1–3)
2. US1 + US2 (slices 4–5) → MVP
3. US3 (slice 6)
4. US4 (slice 7)
5. US5 (slice 8)
6. US6 (slice 9)
7. US7 (slice 10)
8. US8 (slice 11)
9. Polish, including `kubectl create` and table printers (slice 12)

### Parallel Team Strategy

After US1 and US2: one developer on US3 then US8, one on US5, one on US4 then US7, one on US6 and the kubectl tasks (T064, T070, T076, T077). Agree the merge order for the shared plugin files first.

---

## Notes

- Decisions made here because nobody was available to ask:
  - **Tests are included**, since plan.md, research R25 and quickstart.md require specific unit and integration tests.
  - **All write-time checks are in Phase 2**, not in the stories they serve, following plan slice 3 and R7. A story delivered early therefore never accepts a config whose bounds are not yet checked. Each story's integration test still exercises its own write-time rules.
  - **Fail-closed interim behaviour** is specified where a story lands before its extension: Team entries act as `Namespace` until US4 (T032), all redirects are refused until US5 (T034), Namespace objects are never dispatched until US8 (T033, T051).
  - **MVP is US1 + US2**, both P1.
  - **kubectl work is split by the story it serves** (describe in US6, pause in US7); `create` and table printers have no single story and sit in Polish.
  - **Second construction site**: `admissionregistrationrest.RESTStorageProvider` is also built in `pkg/controlplane/apiserver/apis.go`, which plan.md does not list; T024 covers it.
  - **Home-namespace defaults** cannot be applied in versioned defaulting when the request body omits `metadata.namespace`, so T022/T023 apply them in the strategy as well.
  - `.specify/memory/constitution.md` is the unfilled template; `AGENTS.md` is the rule set. No `.specify/extensions.yml` exists, so no hooks ran.
- Decisions and outcomes recorded during implementation (`/speckit-implement`), again with nobody available to ask:
  - **Webhook client (R11)**: built as a plain `http.Transport` instead of a `rest.Config` made from scratch. Same properties (no API server credential, no proxy, resolve-check-dial-literal, redirect rules), fewer ways for a credential to arrive by default.
  - **`status.lastWriter` type**: a local `UserInfo`/`ExtraValue` in `admissionregistration/v1alpha1` rather than `authentication/v1.UserInfo`, which made the generators emit an unwanted apply-configuration package.
  - **Default-role rules are not feature-gated** (T027): with the gate off the kinds are still served when the group version is enabled, and the fixtures stay single.
  - **Generic control plane sample** (`pkg/controlplane/apiserver/samples/generic/server/admission.go`): both plugins are on by default there as well, like the cluster-level webhook plugins; its `TestDefaultOffAdmissionPlugins` requires a decision either way.
  - **Internal service reference**: the internal `NamespacedWebhookClientConfig.Service` is a `NamespacedWebhookServiceReference` with the layout of the versioned type (`Port *int32`), not the shared internal `ServiceReference`. `pkg/api/testing` requires memory-identical conversion for new kinds; the alternative was adding both kinds to that test's exemption list.
  - **Declarative validation**: both strategies embed `rest.DeclarativeValidation` like the sibling kinds, so the rules validation-gen emits for the new kinds run; both types carry `+k8s:supportsSubresource="/status"` (without it the API server's own status writes fail with "no validation found"); and each kind has a `declarative_validation_test.go` under `test/declarative_validation/admissionregistration/` (the generated coverage check fails without one).
  - **Other pre-existing test tables that needed an entry for the new kinds**: `pkg/api/testing/defaulting_test.go` (kinds with defaults; gofmt realigned the block), `test/integration/apiserver/apply/status_test.go` (skips client status apply for the two kinds, next to the existing skip for CSRs, because of R8), `StatusStub` in the two `test/integration/etcd/data.go` fixtures (the default stub has `status.conditions`, which these kinds do not have), and the expected resource list of `TestGenericControlplaneStartUp` in `test/integration/controlplane/generic_test.go` (the generic control plane serves the kinds through the shared storage provider).
  - **etcd fixtures match nothing**: their rules name `fixtures.example.com/v1 widgets`. Tests that turn on every alpha gate create all fixtures in one namespace, where a fixture webhook matching Pods would be called and fail them (seen in `TestDefaultStorageEncoding`).
  - **T082, "without edits"**: the pre-existing table test `TestWebhookAdmission*` writes `/status` of every served resource as `system:masters` and expects admission webhooks to see it. R8 forbids that write for the new kinds, so two entries each were added to its `customTestFuncs` and `admissionExemptResources` tables in `admission_test.go` (asserting the 403), which is that test's extension point for new resources. No existing case was changed.
  - **Integration tests bind `system:aggregate-to-{admin,edit,view}`**, not `admin`/`edit`/`view`: the test API server runs without the controller that aggregates cluster roles.
  - **kubectl**: `kubectl get` shows PAUSED-UNTIL only while the pause is in force as the API server would judge it; `describe` shows the annotation as stored with the remaining time. LAST-CALL is `<none>` before the first call. `translations/…/template.pot` was not regenerated.
  - **T079**: `make update` stopped once at `update-generated-docs` on a transient build error; the remaining steps were then run one by one (`update-generated-docs`, `update-openapi-spec`, `update-gofmt`), `update-openapi-spec` with `SERVICE_ACCOUNT_KEY` pointing at a key generated with Go because the machine has no `openssl`. `hack/verify-codegen.sh` and `hack/verify-openapi-spec.sh` refuse to run on an uncommitted tree and nothing is committed in this step; instead `hack/update-codegen.sh` was rerun and the tree compared before and after. `hack/verify-boilerplate.sh` reports only Spec Kit's own scripts under `.specify/`.
  - **T082**: run with `go test` directly rather than `make test-integration`, which needs `ss`/`netstat` that this machine lacks. Final results on the finished tree: `./test/integration/apiserver/admissionwebhook` ok (all pre-existing tests and the 14 `TestNamespaced…` tests), `./test/integration/etcd` ok, `./test/integration/apiserver/apply` ok. Running a subset of the admissionwebhook package needs a generous `-timeout`: the framework's goroutine-leak check waits several minutes for client-go transports to be collected, on the untouched tree as well (412 s for `-run TestBrokenWebhook` at the base commit).
  - **T083**: `hack/local-up-cluster.sh` cannot run here (no container runtime, no root). Steps 1–8 of quickstart.md §2 were walked through against a standalone `kube-apiserver` + etcd with the `kubectl` built from this tree. Differences from the script: alice was bound to the aggregate roles (see above), and with no webhook server in the cluster step 4 shows `payments-prod/team-rules/rules.payments.example.com: failed calling webhook: service "policy" not found` instead of a denial. Everything else matched the contracts: both kinds listed with `nvwc`/`nmwc`; `can-i` yes/no; create by flags; `default` unaffected; `describe` with `Covered Namespaces: 1`, Last Call and Last Error; `--for=45m` refused, `--for=15m` lets the write through; the unpublished `kube-system` Secret refused; with the gate off the write succeeds and the config is still listed. A denial through an in-cluster Service is covered only by the integration tests.
  - **T078**: `BenchmarkDispatchNoHooks` measured 68.5 ns/op, 0 B/op, 0 allocs/op.
  - **T084, pull request text**:
    - Release note (alpha): "Added the alpha `NamespacedAdmissionWebhooks` feature gate and the `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` kinds in `admissionregistration.k8s.io/v1alpha1`, which let namespace administrators register admission webhooks for their own namespaces, called without API server credentials and after the cluster-level admission chain's mutations. Operators can bound the feature with `--namespaced-admission-webhook-config`. Adds `kubectl create nvwc|nmwc` and `kubectl admission pause`."
    - AI use: the change was written with an AI coding assistant (Claude Code) from the Spec Kit documents in this directory; the human author is responsible for all of it and should review it as their own work before submitting, per `CONTRIBUTING.md`.
    - Departures from the spec: the table "Points where the plan departs from or adds to the spec" in plan.md, plus the first five items of this list.
    - Operator guidance for the documentation follow-up: `contracts/operator-config.md`, "Behaviour operators should know".
- Commit per task or logical group; no `Co-authored-by`, `@mentions` or `fixes #` in commit messages (`AGENTS.md`)
- Stop at any checkpoint to validate the story independently
