---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because plan.md ("Testing focus") and `AGENTS.md` require them. Unit tests belong to the task that writes the code and go in `*_test.go` beside it. Separate test tasks cover integration and end-to-end behaviour.

**Organization**: Tasks are grouped by user story so each can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, no dependency on an incomplete task
- **[Story]**: The user story the task belongs to (US1–US7)

## Path Conventions

Paths are relative to the repository root. These abbreviations are used only in prose, never for a file to edit:

- *the plugin*: `plugin/pkg/admission/namespacedwebhook/`
- *the write-time package*: `pkg/registry/admissionregistration/namespacedwebhook/`

Rules that apply to every task:

- Data rules live in [data-model.md](data-model.md). A citation such as `Webhook entry.scope` means the field `scope` in the table under the heading "Webhook entry" there. "Config" means the table for the two new kinds, and "Status" the status table.
- Never edit generated files; run `make update`. Add the license header to every new `.go` file. Never import `k8s.io/kubernetes` from `staging/`.
- Until a story lands, whatever it adds must be refused or fail closed, never silently ignored. The tasks say where.

---

## Phase 1: Setup

**Purpose**: Make the gate usable in this checkout

- [ ] T001 Check `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`. If it is below `1.39`, bump it to `1.39` as a separate, clearly marked development-only commit, to be dropped when rebasing onto a 1.39 master (research.md R17)
- [ ] T002 Add the `NamespacedAdmissionWebhooks` gate (alpha, off by default, version 1.39) to `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, operator settings, request state, matching, and the outbound client that every story calls through

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types

- [ ] T003 Add `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration`, their lists, webhook entry, client config, Secret reference and status types to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, and register them in `register.go` there. Follow contracts/api.md and all field tables in data-model.md. Tag them introduced in 1.39, namespaced, with a status subresource. Do not add `namespaceSelector` or `matchPolicy`. Field docs must say that rules matching Secrets send their contents to the endpoint (FR-034)
- [ ] T004 Add matching internal types to `pkg/apis/admissionregistration/types.go` and `pkg/apis/admissionregistration/register.go`, with any manual conversions in `pkg/apis/admissionregistration/v1alpha1/` (depends on T003)
- [ ] T005 [P] Add defaults in `pkg/apis/admissionregistration/v1alpha1/defaults.go`, with cases in `defaults_test.go`, for data-model.md `Webhook entry.scope`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds` and `Webhook entry.reinvocationPolicy`, plus the namespace defaults of data-model.md `Webhook entry.clientConfig.service.namespace` and `Webhook entry.clientConfig.authSecretRef`. The namespace defaults need the object's namespace, so set them in the object-level defaulter; if that is empty at decode time, resolve the default where the field is read (depends on T004)
- [ ] T006 [P] Extend `pkg/apis/admissionregistration/fuzzer/fuzzer.go` so the new kinds round-trip with defaults applied (depends on T004)
- [ ] T007 Run `make update` to regenerate deepcopy, conversion, protobuf, OpenAPI, client-go and discovery output. Then run `hack/update-generated-api-compatibility-data.sh` for the fixtures in `staging/src/k8s.io/api/testdata/HEAD/`. Fix any new violations in `types.go`; do not add to the exception lists in `api/api-rules/` (depends on T005, T006)
- [ ] T008 Add validation for both kinds in `pkg/apis/admissionregistration/validation/validation.go`, with cases in `validation_test.go` (depends on T004). It takes an options struct carrying additional protected resources and approved Namespace label keys. Cover:
  - data-model.md `Config.webhooks`
  - data-model.md `Webhook entry.name`, `Webhook entry.rules`, `Webhook entry.objectSelector` and `Webhook entry.matchConditions`
  - data-model.md `Webhook entry.clientConfig.url`, `Webhook entry.clientConfig.service`, `Webhook entry.clientConfig.service.namespace` (field format only; permission is T026), `Webhook entry.clientConfig.caBundle` and `Webhook entry.clientConfig.authSecretRef`
  - data-model.md `Webhook entry.scope`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions` and `Webhook entry.reinvocationPolicy`
  - every bullet of data-model.md "Rule restrictions", with messages naming the protected resource or, for `namespaces` rules, the `approvedNamespaceLabelKeys` setting
- [ ] T009 [P] Add declarative validation tests for both kinds in `test/declarative_validation/admissionregistration/namespacedvalidatingwebhookconfiguration/declarative_validation_test.go` and `test/declarative_validation/admissionregistration/namespacedmutatingwebhookconfiguration/declarative_validation_test.go`, following `validatingwebhookconfiguration/` beside them (depends on T007, T008)

### Operator settings

- [ ] T010 [P] Add `NamespacedAdmissionWebhookConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and `register.go`, and to `types.go`, `register.go` and `defaults.go` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/`. Use the fields and defaults in contracts/operator-config.md. An explicitly empty `excludedNamespaces` must stay distinct from an unset one. Doc comments carry the operator warnings from that contract (FR-024, FR-026). Run `make update`
- [ ] T011 Add validation to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, with cases in `validation_test.go`, for every rule in contracts/operator-config.md. Include subdomains of `kubernetes.io` and `k8s.io`, the team label key, and bad CIDRs (depends on T010)
- [ ] T012 [P] Add a strict loader for the settings in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/load/namespaced_admission_webhook.go`. No file gives the defaults; unknown fields fail. Test in `namespaced_admission_webhook_test.go` (depends on T010)
- [ ] T013 Add `--namespaced-admission-webhook-config` to `pkg/kubeapiserver/options/admission.go`, with tests in `admission_test.go`. Load and validate once at startup, fail startup on any error, and reject the flag when the gate is off. The help text must say that every API server needs the same file (depends on T002, T011, T012)

### Request state and matching

- [ ] T014 [P] Add the per-request state from research.md R9 in `staging/src/k8s.io/apiserver/pkg/endpoints/request/namespaced_webhook.go`, with tests in `namespaced_webhook_test.go`. It holds a 30-second budget, counted as wall-clock time with at least one call active, and an audit sequence number. It must be safe for concurrent use
- [ ] T015 Add a filter that installs that state in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/namespaced_webhook.go`, and call it beside `WithLatencyTrackers` in `staging/src/k8s.io/apiserver/pkg/server/config.go` only when the gate is on (depends on T002, T014)
- [ ] T016 [P] Extract the object selector, rule, equivalent-version and match-condition part of `ShouldCallHook` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` into an exported function (research.md R3). Error precedence must not change: errors for non-matching webhooks stay suppressed, and a namespace selector error is still returned before an object selector error. Existing tests in `webhook_test.go` must pass unmodified; add a case that pins the precedence

### Outbound client

- [ ] T017 [P] Add the address policy in `plugin/pkg/admission/namespacedwebhook/client/destination.go`, with table tests in `destination_test.go`, per contracts/webhook-call.md "Addresses" and research.md R7. Unwrap IPv4-mapped, NAT64 and 6to4 forms before checking. `allowedPrivateCIDRs` must never unblock an always-blocked address. Take API server addresses, ServiceCIDRs, node addresses and Pod CIDRs from injected getters. If a getter's data is not available, refuse the connection
- [ ] T018 Add target resolution in `plugin/pkg/admission/namespacedwebhook/client/resolve.go`, with tests in `resolve_test.go`. Resolve URL hosts to IPs. Resolve selector-based Services to a ready endpoint through `EndpointSliceGetter`, never to the ClusterIP. Hold ExternalName and selectorless Services to the `url` rules. Check every candidate address and return only IP literals (depends on T017)
- [ ] T019 Add the transport and dialer in `plugin/pkg/admission/namespacedwebhook/client/transport.go`, with tests in `transport_test.go`, per research.md R6 and R7. Dial the checked IP literal through the `Cluster` egress selector when configured, otherwise directly. The LRU is keyed by CA hash, server name and target kind, and must never reuse a connection for a destination that was not checked. Test that a server requesting a client certificate gets none and that proxy variables are ignored (depends on T018)
- [ ] T020 Add the call and redirect loop in `plugin/pkg/admission/namespacedwebhook/client/client.go`, with tests in `client_test.go`, per contracts/webhook-call.md "Request" and "Response". Re-resolve and re-check on every hop, and bound the response at 3 MiB (research.md R12). Take the credential through an interface that says, per destination, whether to attach it. If `authSecretRef` is set and no provider is configured, fail with `CredentialUnavailable` without connecting. Return the categories in data-model.md "Call outcome" (depends on T019)
- [ ] T021 [P] Add redaction, escaping and truncation, in that order, in `plugin/pkg/admission/namespacedwebhook/credentials/redact.go`, with tests in `redact_test.go`. Cover the raw, base64, URL-encoded and JSON-escaped forms, and values split across the truncation boundary (research.md R8)
- [ ] T022 Add the test fixture in `plugin/pkg/admission/namespacedwebhook/testing/server.go`: a TLS webhook server on loopback, plus a resolver and dialer that map made-up addresses to it so destination checks still run. Expose one test-only seam in `client/transport.go` that no flag or setting can reach, and say so in a comment (depends on T020)

**Checkpoint**: Everything compiles, the kinds exist but are not served, and nothing calls a webhook

---

## Phase 3: User Story 1 - Enforce a team rule in one namespace (Priority: P1) 🎯 MVP

**Goal**: A user with `admin` in one namespace registers a validating webhook that applies there and nowhere else

**Independent Test**: With only `admin` in one namespace, create a validating config pointing to a Service there. Violating requests are rejected in that namespace and unaffected elsewhere (quickstart scenarios 1–3)

**Not yet available**: a write with `scope: Team` is refused until US2, and the mutating kind is not served until US3

### Tests for User Story 1

- [ ] T023 [P] [US1] Create `test/integration/apiserver/namespacedwebhook/main_test.go` and `util_test.go`: start an API server with the gate, API version and settings file, create users with real RBAC, and use the fixture from T022
- [ ] T024 [US1] Write `test/integration/apiserver/namespacedwebhook/validating_test.go` for US1 scenarios 1–6. Add a custom resource, a second namespace that must see zero calls, and a `system:masters` requester who is still covered (FR-011). Check that a cluster-level webhook can reject the config itself (FR-021) and that excluded namespaces and protected resources never cause a call (depends on T023)

### Writing a config

- [ ] T025 [P] [US1] Add the strategy for the validating kind in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`, with tests in `strategy_test.go`. Pass operator settings to validation as options. Bump data-model.md `Config.metadata.generation` as defined there. Clear data-model.md `Config.status` on create and preserve it on ordinary updates; the status strategy must always keep data-model.md `Status.authorizedTeam`
- [ ] T026 [US1] Add `BeginCreate` and `BeginUpdate` in `pkg/registry/admissionregistration/namespacedwebhook/hooks.go` and authorization in `authorize.go` there, with tests in `hooks_test.go` and `authorize_test.go`. Follow research.md R4, contracts/api.md "Write errors" and data-model.md "Write-time authorization":
  - Refuse excluded namespaces and read the namespace live
  - Check each resource in data-model.md `Webhook entry.rules`, with wildcards checked as wildcards
  - Check `services/proxy` for data-model.md `Webhook entry.clientConfig.service.namespace` when it is another namespace
  - Check `get` on the Secret in data-model.md `Webhook entry.clientConfig.authSecretRef` when it is in the config's namespace. For another namespace, do not look the Secret up
  - Run on create and when `webhooks` changed semantically, not on other updates. Tolerate malformed objects, because these hooks run before validation
  - Refuse `scope: Team` with 403 for now; T037 replaces this
- [ ] T027 [US1] Add the per-namespace config limit, counting both kinds, in `pkg/registry/admissionregistration/namespacedwebhook/limits.go`, with tests in `limits_test.go`. Use consistent lists plus in-process reservations that are released on failure (research.md R12). Count a kind that is not served as zero (depends on T026)
- [ ] T028 [US1] Add storage with a status subresource and short name `nvwc` in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go`, with tests in `storage_test.go`. The status store must set both `Begin*` hooks to nil (depends on T025, T026, T027)
- [ ] T029 [US1] Serve the validating kind when the gate and API version are on in `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Pass settings and a loopback client from both callers, `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`. Store both kinds as `v1alpha1` in `pkg/kubeapiserver/default_storage_factory_builder.go`. Add the kind to `test/integration/etcd/data.go` (depends on T013, T028)
- [ ] T030 [P] [US1] Add gated rules for both kinds to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per contracts/api.md "Permissions". `edit` must get reads only, and no role gets `*/status` or `webhookteams`. Cover this in `policy_test.go` and update `testdata/cluster-roles-featuregates.yaml`; `testdata/cluster-roles.yaml` must not change
- [ ] T031 [P] [US1] Add table printers for both kinds in `pkg/printers/internalversion/printers.go`, with cases in `printers_test.go`

### Handling a request

- [ ] T032 [P] [US1] Add the index in `plugin/pkg/admission/namespacedwebhook/index.go`, with tests in `index_test.go`: immutable, keyed by namespace and by team value, with compiled matchers cached by UID and generation (research.md R10). Convert each entry to its `admissionregistration/v1` form with `matchPolicy: Equivalent`. Add no Team-scoped entries yet; T038 does
- [ ] T033 [US1] Add coverage in `plugin/pkg/admission/namespacedwebhook/coverage.go`, with tests in `coverage_test.go`, per data-model.md "Team coverage" conditions 1–3 and research.md R10 and R11. Cover excluded namespaces, protected resources including operator additions, cluster-scoped requests, both terminating-namespace cases, and the live namespace GET when the informer misses. If coverage is unknown, return a retriable 503, except for requests that skip the check (depends on T032)
- [ ] T034 [P] [US1] Add the per-team concurrency limiter in `plugin/pkg/admission/namespacedwebhook/limits.go`, with tests in `limits_test.go`. The key is the authorized team for Team-scoped webhooks, otherwise the config's namespace. Never use the bare label (research.md R12)
- [ ] T035 [US1] Add validating dispatch in `plugin/pkg/admission/namespacedwebhook/validate.go`, audit in `audit.go` and requester errors in `errors.go` there, with tests in `validate_test.go`, `audit_test.go` and `errors_test.go` (depends on T014, T016, T020, T021, T033, T034):
  - Call matching webhooks in parallel, within the 30-second budget and the concurrency limit. Give each the final object
  - Apply `failurePolicy` to every category except `Rejected`. A validating response with a patch is `InvalidResponse`
  - Dry-run requests follow the cluster-level `sideEffects` rules
  - Prefix every error with `<namespace>/<config>/<webhook>: `. T063 completes the per-case wording
  - Write one audit entry per call per contracts/observability.md "Audit annotations", including failed-open calls and size-bounded webhook annotations. Never write a webhook's annotations as top-level keys
- [ ] T036 [US1] Add the plugin in `plugin/pkg/admission/namespacedwebhook/admission.go` and wire it in, with tests in `admission_test.go` and `pkg/kubeapiserver/options/plugins_test.go` (depends on T013, T015, T029, T035):
  - Register it in `pkg/kubeapiserver/options/plugins.go`, on by default, directly after `ValidatingAdmissionWebhook` and before `ResourceQuota`
  - Add initializer interfaces in `pkg/kubeapiserver/admission/config.go` and `initializer.go`. Use them in `cmd/kube-apiserver/app/server.go` to pass settings, enabled API versions, egress lookup, `EndpointSliceGetter`, ServiceCIDRs and API server addresses
  - Start no informers when the gate is off. With the gate on but the API version off, stay inert and log a startup warning
  - Do not add the new kinds to `IsExemptAdmissionConfigurationResource`

**Checkpoint**: US1 works end to end. This is the MVP

---

## Phase 4: User Story 2 - Cover all of a team's namespaces with one config (Priority: P1)

**Goal**: One config with `scope: Team` covers every namespace with the authorized team value, including new ones

**Independent Test**: Grant a user the right to act for `payments`, create one Team-scoped config, then create a new `payments` namespace and confirm its first request is covered. A user without the grant is refused (quickstart scenarios 4–6)

- [ ] T037 [US2] In `pkg/registry/admissionregistration/namespacedwebhook/authorize.go` and `hooks.go`, replace the `scope: Team` refusal from T026 with the `cover` check on `webhookteams`, cluster-scoped, against the live label. Record the result in data-model.md `Status.authorizedTeam`, always overwriting the user's value. On a metadata-only update with a stale record, follow research.md R5 "After a relabel", including the warning. Extend `authorize_test.go` and `hooks_test.go`; a RoleBinding must not satisfy the check
- [ ] T038 [US2] Index Team-scoped entries in `plugin/pkg/admission/namespacedwebhook/index.go`, and apply data-model.md "Team coverage" condition 2 and its ACTIVE/INACTIVE rule in `coverage.go`, using data-model.md `Status.authorizedTeam`. Namespaces without a team value never match. Extend `index_test.go` and `coverage_test.go`
- [ ] T039 [US2] Add the per-team config limit across namespaces in `pkg/registry/admissionregistration/namespacedwebhook/limits.go`, including updates that switch a config to Team scope. Extend `limits_test.go` (depends on T037)
- [ ] T040 [US2] Write `test/integration/apiserver/namespacedwebhook/team_scope_test.go` for US2 scenarios 1 and 3–5 and the in-namespace half of scenario 2 (Namespace objects are US7). Add the SC-004 attacks: a self-labelled namespace, a relabelled config namespace, forged `status` through both endpoints, and a RoleBinding to the grant. Confirm that the attacker's server receives zero requests (depends on T037, T038, T039)

**Checkpoint**: Both P1 stories work, and isolation between teams is tested

---

## Phase 5: User Story 3 - Default and inject with a team mutating webhook (Priority: P2)

**Goal**: A team webhook changes objects after cluster-level mutation, and platform validation judges the result

**Independent Test**: Register a mutating config and create a Pod. The stored Pod has the team's changes, and cluster-level validation judged the changed Pod (quickstart scenarios 7–8)

- [ ] T041 [P] [US3] Add the mutating strategy and storage (short name `nmwc`) in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` and `storage/storage.go`, with tests beside them. Follow T025 and T028, reusing the shared hooks. Check that write-time authorization also requires `create` and `update` for the resources in data-model.md `Webhook entry.rules`
- [ ] T042 [US3] Serve the mutating kind in `pkg/registry/admissionregistration/rest/storage_apiserver.go` and add it to `test/integration/etcd/data.go`. Check that the limits in `pkg/registry/admissionregistration/namespacedwebhook/limits.go` now count both kinds (depends on T041)
- [ ] T043 [P] [US3] Add patch application and the mutation limits for most objects and for status subresources in `plugin/pkg/admission/namespacedwebhook/patch.go`, with tests in `patch_test.go`, per contracts/webhook-call.md "Mutation limits". Discard a violating patch whole as `PatchNotAllowed`. Work out changed fields by comparing the object before and after, as JSON pointers without values, bounded per research.md R12 and R15
- [ ] T044 [US3] Index mutating configs in `plugin/pkg/admission/namespacedwebhook/index.go`, and add mutating dispatch in `mutate.go` there, with tests in `mutate_test.go` (depends on T042, T043):
  - Run in order by config namespace, config name, then list position
  - Skip mutation-exempt users and groups (data-model.md "Team coverage" condition 4), who are still validated
  - Never match `namespaces` rules yet; US7 adds them
  - Keep reinvocation state under the plugin's own key and call `SetShouldReinvoke()` when a patch changes the object (research.md R2). Honour data-model.md `Webhook entry.reinvocationPolicy`
- [ ] T045 [US3] Implement `Admit` in `plugin/pkg/admission/namespacedwebhook/admission.go`, and add `mutated`, `changedFields` and `changedFieldsTruncated` to entries in `audit.go`. No patch value may appear at any audit level. Extend `admission_test.go` and `audit_test.go` (depends on T044)
- [ ] T046 [US3] Write `test/integration/apiserver/namespacedwebhook/mutating_test.go` for US3 scenarios 1–5. Add reinvocation in both directions, changes to name, namespace, kind and UID, and a retried patch request that shares one 30-second budget (depends on T045)

**Checkpoint**: Team mutation works and cannot get past platform validation

---

## Phase 6: User Story 4 - Call a hosted policy engine with a credential (Priority: P2)

**Goal**: Webhooks authenticate with a bearer token from a Secret, including one shared by another namespace, and the token only goes where its owner allows

**Independent Test**: Call an authenticated endpoint with a Secret from the config's namespace, then with a shared one. The shared credential cannot be sent to a destination its owner did not approve (quickstart scenarios 9–12)

- [ ] T047 [P] [US4] Parse the sharing annotations in `plugin/pkg/admission/namespacedwebhook/credentials/declaration.go`, with tests in `declaration_test.go`, per contracts/webhook-call.md "Shared credentials". Destinations match exactly on host and port. Anything malformed shares nothing
- [ ] T048 [US4] Add the Secret reader in `plugin/pkg/admission/namespacedwebhook/credentials/provider.go`, with tests in `provider_test.go`, per research.md R8 (depends on T047):
  - Live GET through the loopback client, cached for 1 minute. Never use an expired entry after a failed refresh, and use no Secret informer
  - Refuse values with control characters after trimming one trailing newline
  - Return a typed error for "missing or not shared" and another for "destination not approved". Give the second only when the namespace is approved
- [ ] T049 [US4] Implement the credential interface from T020 in `plugin/pkg/admission/namespacedwebhook/credentials/provider.go` and connect it in `admission.go`. Apply the table in data-model.md "Shared credential" on every call and redirect. Compare against the config's namespace. For a shared Secret use the owner's CA if declared, never the team's (depends on T048)
- [ ] T050 [US4] Apply `credentials/redact.go` to every place text from an endpoint can surface: `errors.go`, `audit.go` and webhook warnings in `validate.go` and `mutate.go` under `plugin/pkg/admission/namespacedwebhook/`. If US3 has not landed, `mutate.go` does this when it is written. Test that the token never reaches errors, audit or logs, including klog at high verbosity (depends on T049)
- [ ] T051 [P] [US4] Write `test/integration/apiserver/namespacedwebhook/credentials_test.go` for US4 scenarios 1–5. Add rotation and withdrawal of approval, identical wording for missing and unshared Secrets, and a redirect that drops an own-namespace credential (depends on T050)
- [ ] T052 [P] [US4] Write `test/integration/apiserver/namespacedwebhook/destinations_test.go` for US4 scenario 6. Add DNS answers that change between calls, encoded and mapped IPs, an ExternalName Service, an EndpointSlice pointing at the API server, and a Service that aliases `default/kubernetes`. Check that no connection is opened (depends on T036)

**Checkpoint**: Hosted engines work, and no tested path leaks a credential

---

## Phase 7: User Story 5 - Recover from a team webhook outage (Priority: P2)

**Goal**: A team admin pauses one of their own configs for up to 30 minutes, and nothing else is skipped

**Independent Test**: Make a fail-closed webhook unreachable and pause its config. The next deploy succeeds, while a cluster-level webhook covering the same request is still called (quickstart scenario 13)

- [ ] T053 [P] [US5] Validate data-model.md `Config.metadata.annotations["admission.k8s.io/paused-until"]` only when it changes, on create and update, in `pkg/apis/admissionregistration/validation/validation.go`, with an injectable clock and cases in `validation_test.go`. The error gives the format and range. Check that adding or removing the annotation triggers no write-time authorization
- [ ] T054 [US5] Skip paused configs in `plugin/pkg/admission/namespacedwebhook/coverage.go`, `validate.go` and, if US3 has landed, `mutate.go`. A pause counts only within the call-time window in research.md R13. Match first, then write the `paused…/config_<n>` audit entry in `audit.go`. Test expiry, removal, and an over-limit value read from storage
- [ ] T055 [P] [US5] Add `kubectl admission pause` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `pause.go`, with tests in `pause_test.go`, and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Follow contracts/kubectl.md, including the `--type` error when both kinds share a name
- [ ] T056 [P] [US5] Add `kubectl create nvwc` and `kubectl create nmwc` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook.go`, with tests in `create_namespacedwebhook_test.go`, and register them in `create.go`. Follow contracts/kubectl.md
- [ ] T057 [P] [US5] Add describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, with tests in `describe_test.go`, per contracts/kubectl.md. Show the credential reference by name and key only
- [ ] T058 [US5] Write `test/integration/apiserver/namespacedwebhook/pause_test.go` for US5 scenarios 1–5. Include the 5-second limit, the audit entry, and a webhook matching everything that still cannot block editing, pausing or deleting a config (depends on T053, T054)

**Checkpoint**: A team can recover from its own outage without platform help

---

## Phase 8: User Story 6 - Understand a rejection or failure (Priority: P2)

**Goal**: The client error alone says which webhook was responsible and why. Status, events and metrics show the same without leaking content

**Independent Test**: Trigger a rejection, wrong path, expired token, malformed response, TLS failure and refused connection. Each is distinguishable from the client error alone (quickstart scenario 14)

- [ ] T059 [P] [US6] Add metrics in `plugin/pkg/admission/namespacedwebhook/metrics.go`, with tests in `metrics_test.go`, per contracts/observability.md "Metrics". Compute the paused gauge at scrape time and delete series with the config
- [ ] T060 [P] [US6] Add the status writer in `plugin/pkg/admission/namespacedwebhook/status.go`, with tests in `status_test.go`, for data-model.md `Status.coveredNamespaces`, `Status.lastCallTime` and `Status.lastError`. Use the rates and conflict rule in research.md R14. Never write data-model.md `Status.authorizedTeam`. A failed write is logged and never affects admission
- [ ] T061 [US6] Add rate-limited `WebhookCallFailed` and `WebhookTimeout` events in `plugin/pkg/admission/namespacedwebhook/status.go`, per contracts/observability.md "Events". Test that a failing webhook matching `events` does not trigger itself repeatedly (depends on T060)
- [ ] T062 [US6] Report each call outcome to metrics, status and events from `validate.go` and, if US3 has landed, `mutate.go` in `plugin/pkg/admission/namespacedwebhook/`, and start the writers in `admission.go` (depends on T059, T061)
- [ ] T063 [US6] Complete `plugin/pkg/admission/namespacedwebhook/errors.go` so every row of contracts/observability.md "Requester errors" has its status and text. Refusals name the configured host, never the resolved address. Add one case per row to `errors_test.go`
- [ ] T064 [US6] Write `test/integration/apiserver/namespacedwebhook/errors_test.go` for US6 scenarios 1–3 and 5, plus scenario 4 if US4 has landed. Add an SC-007 table comparing the five failure types, a check that status and events contain no response body or webhook message, and config, webhook and namespace names at maximum length in audit (FR-054) (depends on T062, T063)

**Checkpoint**: Failures can be diagnosed without API server logs

---

## Phase 9: User Story 7 - Stamp ownership labels on the team's namespaces (Priority: P3)

**Goal**: A team webhook sets operator-approved labels on its Namespace objects and can do nothing else to them

**Independent Test**: Approve two label keys, register a mutating config matching `namespaces`, and update a covered namespace. Those labels are set, and a response with any other change is discarded (quickstart scenario 15)

**Depends on**: US2 and US3

- [ ] T065 [P] [US7] Add the Namespace rule to `plugin/pkg/admission/namespacedwebhook/patch.go`: only labels in `approvedNamespaceLabelKeys` may change, whether added, edited or removed; otherwise discard the whole patch. Extend `patch_test.go` with the team label, a `pod-security.kubernetes.io/` label, a finalizer and an annotation
- [ ] T066 [US7] Cover Namespace objects in `plugin/pkg/admission/namespacedwebhook/coverage.go`: CREATE uses the new labels, and UPDATE is covered if the old or new labels match. Never send subresources, deletions or validating calls. Match only rules that name `namespaces`, never wildcards. Extend `coverage_test.go`
- [ ] T067 [US7] In `plugin/pkg/admission/namespacedwebhook/mutate.go`, make denials, failures and discards on Namespace objects a warning plus an audit entry with `discarded: true`, whatever the `failurePolicy`. Unknown coverage still returns 503. Extend `mutate_test.go` (depends on T065, T066)
- [ ] T068 [US7] Write `test/integration/apiserver/namespacedwebhook/namespace_test.go` for US7 scenarios 1–4 and the namespace-creation half of US2 scenario 2. Add a relabel away from a covered team, and an exempt label-sync account (depends on T067)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that need several stories in place

- [ ] T069 [P] Write `test/integration/apiserver/namespacedwebhook/platform_policy_test.go` for SC-005: combine pause, each failure category and a patch with cluster-level webhooks, both admission policy types and Pod Security. An object the platform would reject is always rejected
- [ ] T070 [P] Write `test/integration/apiserver/namespacedwebhook/gate_test.go` for quickstart scenarios 16 and 17: configs survive turning the gate off and on, no webhook is called while it is off, and the server starts and accepts writes with the gate on and the API version off
- [ ] T071 [P] Add a benchmark with 1,000 configs in other namespaces to `plugin/pkg/admission/namespacedwebhook/admission_benchmark_test.go`. Report p99 added latency with no candidates; it must be under 1 ms (SC-009)
- [ ] T072 [P] Write `test/integration/apiserver/namespacedwebhook/overload_test.go` for SC-010: one team's webhook always times out under steady load while another team's error rate and API Priority and Fairness queueing are compared with a baseline. If they differ, lower the default for `maxConcurrentCallsPerTeam` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go` and update contracts/operator-config.md
- [ ] T073 [P] Add an e2e suite behind the feature gate in `test/e2e/apimachinery/namespaced_webhook.go`, using the `agnhost` webhook on the Pod network. Cover rejection in one namespace, Team scope, mutation and pause. Register the gate for e2e the way neighbouring alpha tests do
- [ ] T074 [P] Check that the operator notes in contracts/operator-config.md and the known limitations in spec.md appear where users will read them: doc comments in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go`, and flag help in `pkg/kubeapiserver/options/admission.go`. Include that aggregated API servers are not covered. Run `make update` if anything changed
- [ ] T075 Run every command in `specs/001-namespaced-admission-webhooks/quickstart.md` under "Automated checks", including `make verify`. The existing suite in `test/integration/apiserver/admissionwebhook/` must pass unmodified. If a table there must list the new kinds, that is the only acceptable edit; explain it in the PR
- [ ] T076 Run the manual scenarios in `specs/001-namespaced-admission-webhooks/quickstart.md` on a local cluster and fix or report any that fail (depends on T075)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┬─► US7
                              ├─► US3 ─┘
                              ├─► US4
                              ├─► US5
                              └─► US6
                      all wanted stories ─► Polish
```

### User Story Dependencies

- **US1 (P1)**: Needs only Foundational. It builds the plugin and registry the others extend, so all of them wait for it
- **US2 (P1), US3, US4, US5, US6 (P2)**: Each needs US1 and none of the others. Tasks that touch `mutate.go` say what to do if US3 has not landed; in that case US3 picks up the skipped part
- **US7 (P3)**: Needs US2 and US3

### Within Each User Story

- Write the integration test before finishing the story, and confirm it fails first. It is listed last where it needs the story's API to compile or run
- Registry before plugin, and shared helpers before dispatch

### Parallel Opportunities

- **Foundational**: API types (T003–T009), settings (T010–T013), request state (T014–T015), the matcher (T016), the client (T017–T020) and redaction (T021) are separate tracks
- **US1**: T023, T025, T030, T031, T032 and T034 can start together
- **After US1**: US2 to US6 can run at once, but several edit `validate.go`, `audit.go`, `admission.go` and `coverage.go`. Merge those tasks one at a time
- **Polish**: T069 to T074

---

## Parallel Examples

```bash
# User Story 1
Task: "T025 Strategy in pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go"
Task: "T030 RBAC rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "T032 Index in plugin/pkg/admission/namespacedwebhook/index.go"
Task: "T034 Concurrency limiter in plugin/pkg/admission/namespacedwebhook/limits.go"

# User Story 2
Task: "T037 Team authorization in pkg/registry/admissionregistration/namespacedwebhook/"
Task: "T038 Team coverage in plugin/pkg/admission/namespacedwebhook/"

# User Story 3
Task: "T041 Mutating strategy and storage in pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/"
Task: "T043 Patch limits in plugin/pkg/admission/namespacedwebhook/patch.go"

# User Story 4
Task: "T047 Sharing annotations in plugin/pkg/admission/namespacedwebhook/credentials/declaration.go"
Task: "T052 Destination tests in test/integration/apiserver/namespacedwebhook/destinations_test.go"

# User Story 5
Task: "T053 Pause validation in pkg/apis/admissionregistration/validation/validation.go"
Task: "T055 kubectl admission pause in staging/src/k8s.io/kubectl/pkg/cmd/admission/"
Task: "T056 kubectl create in staging/src/k8s.io/kubectl/pkg/cmd/create/"
Task: "T057 kubectl describe in staging/src/k8s.io/kubectl/pkg/describe/describe.go"

# User Story 6
Task: "T059 Metrics in plugin/pkg/admission/namespacedwebhook/metrics.go"
Task: "T060 Status writer in plugin/pkg/admission/namespacedwebhook/status.go"

# User Story 7: only T065 can run beside T066
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Finish Setup, Foundational and US1
2. **Stop and validate** with quickstart scenarios 1–3
3. Do not ship the alpha at this point: without US5, the only way out of a webhook outage is to edit or delete the config

### Incremental Delivery

1. US1 and US2 remove the policy queue for validation
2. US5 and US6 make it safe to operate, so they are the best next step
3. US3 and US4 widen adoption, and US7 follows US2 and US3
4. Polish before the alpha release

Pull requests follow the "Delivery" table in plan.md. Its steps cut across stories, so a PR may contain tasks from more than one phase. Each PR must leave the tree working.

---

## Notes

**Decisions made while generating tasks** (nobody was available to ask):

- The outbound client and its destination checks are Foundational, although US4 specifies them. US1 already makes calls, and shipping it without them would open the hole they close
- The basic audit entry and error prefix are in US1, as in plan.md step 5. US6 adds the detail
- The mutating kind is not served until US3, so no one can create a config that does nothing
- All kubectl work is in US5, as in plan.md step 8
- User-facing documentation in this repository is limited to API doc comments and flag help. The website and KEP live in other repositories

**Needs people, not code**: PRD owners must confirm deviations D1–D10 in spec.md before the KEP. API review must settle the names in research.md R5, R8 and R16.

**Commits and PRs**: follow `AGENTS.md`. Squash fixes into the commits they fix, use no `Co-authored-by:` or `fixes #`, disclose AI use, and point the human author to `CONTRIBUTING.md`.
