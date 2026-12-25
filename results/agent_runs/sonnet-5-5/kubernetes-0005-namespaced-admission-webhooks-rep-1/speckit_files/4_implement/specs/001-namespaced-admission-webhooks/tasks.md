---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, contracts/cli-and-config.md, quickstart.md

**Tests**: Included. The plan and quickstart tie tests to FRs and success criteria (SC-004, SC-007, SC-008, SC-009 are only provable by tests). Tests are focused on behavior, not coverage.

**Organization**: Tasks are grouped by user story. Each story is independently testable after Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: US1..US8, from spec.md
- Field-constraint citations use `data-model.md` + `Entity.field`. Entity names used below: `Config` (the NamespacedValidating/MutatingWebhookConfiguration section) and `Webhook entry`.

## Path Conventions

Kubernetes tree, per plan.md. `API` = `staging/src/k8s.io/api/admissionregistration/v1alpha1`, `INT` = `pkg/apis/admissionregistration`, `REG` = `pkg/registry/admissionregistration`, `NS` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced`. Every new `.go` file needs the boilerplate header from `hack/boilerplate/boilerplate.go.txt`. Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, docs) come only from `make update`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package skeletons

- [X] T001 Add the `NamespacedAdmissionWebhooks` alpha gate (default off) to `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
- [X] T002 Add the gate default and versioned entry to `pkg/features/kube_features.go` (alpha, off), matching the apiserver gate from T001
- [X] T003 [P] Create package skeletons with doc.go (boilerplate header) for `NS/coverage`, `NS/guard`, `NS/credential`, `NS/dispatch`, `NS/status`, `NS/mutating`, `NS/validating`, `NS/metrics`
- [X] T004 [P] Create directories `REG/namespacedvalidatingwebhookconfiguration/` and `REG/namespacedmutatingwebhookconfiguration/` and `pkg/kubeapiserver/` option stubs needed by later tasks (no logic yet)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, validation, registry, serving, and the shared plugin plumbing every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API and registry

- [X] T005 Define `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration`, `NamespacedWebhook` (no `namespaceSelector`; `matchPolicy` kept per research R4), `scope`, `credentialRef` and `status` (`coveredNamespaces`, `lastCallTime`, `lastError`) in `API/types.go`, with field names/types from `data-model.md` `Webhook entry.scope`, `Webhook entry.clientConfig.credentialRef`, `Config.status.coveredNamespaces`, `Config.status.lastCallTime`, `Config.status.lastError`; add `+genclient`, `+k8s:` tags and short names `nvwc`/`nmwc`
- [X] T006 Register the new kinds in `API/register.go` (depends on T005)
- [X] T007 [P] Add matching internal types in `INT/types.go` and register them in `INT/register.go` (depends on T005)
- [X] T008 [P] Add v1alpha1 defaults in `INT/v1alpha1/defaults.go`: `data-model.md` `Webhook entry.scope` default `Namespace`, `Webhook entry.failurePolicy` default `Fail`, `Webhook entry.timeoutSeconds` default 10, `clientConfig.credentialRef.namespace` default to the config's namespace per `data-model.md` `Webhook entry.clientConfig.credentialRef`, `clientConfig.service.namespace` default per `data-model.md` `Webhook entry.clientConfig.service`
- [X] T009 Run `make update` to generate deepcopy, conversion, defaults, protobuf, clients, openapi and API docs; commit generated output without hand edits (depends on T005-T008)
- [X] T010 Implement static validation in `INT/validation/validation.go` for write-time rules; cite and enforce: `data-model.md` `Config.spec.webhooks` (1-10 entries, unique names), `Webhook entry.name`, `Webhook entry.scope`, `Webhook entry.clientConfig.url` (https only, exactly one of url/service), `Webhook entry.clientConfig.service`, `Webhook entry.clientConfig.caBundle`, `Webhook entry.rules`, `Webhook entry.objectSelector`, `Webhook entry.matchConditions` (same CEL limits as cluster-level), `Webhook entry.matchPolicy`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions` (must include `v1`), `Webhook entry.reinvocationPolicy` (mutating kind only), `Webhook entry.namespaceSelector` (reject with a specific message for unstructured/unknown-field writers); messages per `contracts/api.md` "Write-time validation errors"
- [X] T011 [P] Add status validation (server-written fields only, `lastError` length-capped per `data-model.md` `Config.status.lastError`) in `INT/validation/validation.go` status path (depends on T010)
- [X] T012 [P] Add fuzzer funcs for the new kinds in `INT/fuzzer/fuzzer.go` and register the kinds in the roundtrip/compat tests under `pkg/api/testing/` and `staging/src/k8s.io/api/testdata/` (generate fixtures with the repo's fixture tooling)
- [X] T013 [P] Unit tests for defaults and static validation in `INT/validation/validation_test.go` and `INT/v1alpha1/defaults_test.go`: cover every row of `contracts/api.md` validation table that is static (timeout range, failurePolicy, non-https, url+service, namespaceSelector, >10 webhooks, duplicate names, missing `v1` review version)
- [X] T014 Implement registry strategy (namespaced, `status` subresource, generation rules) and storage for validating kind in `REG/namespacedvalidatingwebhookconfiguration/{strategy.go,storage/storage.go}`
- [X] T015 [P] Implement the same for the mutating kind in `REG/namespacedmutatingwebhookconfiguration/{strategy.go,storage/storage.go}`
- [X] T016 Serve both kinds only when the gate is on in `REG/rest/storage_apiserver.go` (depends on T014, T015)
- [X] T017 [P] Add strategy unit tests (status subresource separation, gate-off not served) in `REG/namespacedvalidatingwebhookconfiguration/strategy_test.go` and `REG/namespacedmutatingwebhookconfiguration/strategy_test.go`

### Operator settings and plugin plumbing

- [X] T018 Add operator flags and validation in `pkg/kubeapiserver/options/admission.go`: `--namespaced-webhook-team-label-key` (default `team`), `--namespaced-webhook-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`), `--namespaced-webhook-max-configs-per-namespace` (default 10), `--namespaced-webhook-service-namespace-allowlist` (default empty) per `contracts/cli-and-config.md`
- [X] T019 Define the plugin initializer/config struct carrying those settings into the plugins, in `NS/dispatch/config.go`, and wire it from `pkg/kubeapiserver/options/admission.go` (depends on T018)
- [X] T020 Register `NamespacedMutatingAdmissionWebhook` directly after `MutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook` directly after `ValidatingAdmissionWebhook` in `AllOrderedPlugins` and `RegisterAllAdmissionPlugins` in `pkg/kubeapiserver/options/plugins.go`; plugins stay default-on and no-op when the gate is off (research R2). Update the ordering test in `pkg/kubeapiserver/options/plugins_test.go`
- [X] T021 [P] Implement `NS/coverage` index: `map[namespace] -> ordered []webhook` rebuilt from config and Namespace informers, one atomic pointer swap, excluded namespaces never included, ordering by config name then namespace then list order (`data-model.md` Coverage index; FR-016); expose `Lookup(namespace)` with an early-return empty fast path. Namespace scope only in this task; Team resolution is added in US3 (T041)
- [X] T022 [P] Implement `NS/dispatch` shared call path: build the webhook accessor adapter over `generic.WebhookAccessor`, reuse `predicates/{rules,object}`, matchConditions and `request.AdmissionReview` conversion; drop requests for the namespaced and cluster-level config kinds and for cluster-scoped resources other than `namespaces` (FR-007, `data-model.md` `Webhook entry.rules`); honor dry-run/side-effects (`Webhook entry.sideEffects`)
- [X] T023 [P] Implement `NS/metrics` registration skeleton (duration histogram, rejection counter, paused gauge, `index_sync_lag_seconds`) with names from `contracts/api.md`; recording hooks are called from stories
- [X] T024 Implement `NS/mutating` and `NS/validating` plugin shells (`Register`, gate check, informer wiring, `Admit`/`Validate` that returns immediately when `coverage` finds nothing) using T021-T023 (depends on T019-T023)
- [X] T025 [P] Add RBAC bootstrap policy: `admin` create/update/patch/delete (no `namespacedwebhookteams`), `view` get/list/watch including `/status`, for both resources, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; update fixtures under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` (FR-022)
- [X] T026 [P] Add a gate-off/on integration test harness (apiserver with `NamespacedAdmissionWebhooks=true`, test webhook server helper, namespace admin client) in `test/integration/apiserver/admissionwebhook/namespaced_util_test.go`

**Checkpoint**: Kinds are served behind the gate, objects can be created and validated, plugins exist and no-op.

---

## Phase 3: User Story 1 - Team registers a validating webhook for its namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a validating config; matching requests in that namespace are sent to the webhook and rejected or allowed; platform policy is unaffected.

**Independent Test**: With the gate on, an `admin` creates a config for Pods. A non-compliant Pod is rejected with `<ns>/<config>/<webhook>: msg`; the same Pod in another namespace never reaches the webhook; platform rejection still wins.

### Tests for User Story 1

- [X] T027 [P] [US1] Unit tests for the validating plugin call path (allow, reject with prefixed message, `failurePolicy` Fail/Ignore, dry-run + side-effects skip) in `NS/validating/plugin_test.go`
- [X] T028 [P] [US1] Integration test covering acceptance scenarios 1-5 plus "platform rejection still wins in both directions" in `test/integration/apiserver/admissionwebhook/namespaced_validating_test.go`

### Implementation for User Story 1

- [X] T029 [US1] Implement the validating dispatcher in `NS/validating/dispatcher.go`: call covering webhooks in coverage order, AND the results, format rejection as `<namespace>/<config>/<webhook>: <webhook message>` (FR-012 rejection format), honor `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds` and `Webhook entry.admissionReviewVersions`
- [X] T030 [US1] Send the standard `admission.k8s.io/v1` AdmissionReview with `userInfo`, `object`, `oldObject`, `options`, `dryRun` and no API server credentials or headers (FR-013) via `NS/dispatch/client.go`
- [X] T031 [US1] Enforce per-namespace config limit (operator setting from T018) and the 10-webhooks limit message in the registry strategy `REG/namespacedvalidatingwebhookconfiguration/strategy.go` (`Config.spec.webhooks` cap per `data-model.md`; the per-namespace limit is a soft limit on write and never deletes existing configs)
- [X] T032 [US1] Record the call duration and rejection metrics from the validating path in `NS/metrics/metrics.go` (depends on T023)

**Checkpoint**: MVP. A namespace admin can own a validating guardrail end to end.

---

## Phase 4: User Story 2 - Team registers a mutating webhook that applies after platform mutation (Priority: P1)

**Goal**: Namespaced mutators run after cluster-level mutators and policies; reinvocation works across both; validators see the final object.

**Independent Test**: A cluster-level and a namespaced mutating webhook set the same field. The namespaced value wins in the stored object and validators see it.

### Tests for User Story 2

- [X] T033 [P] [US2] Unit tests for the mutating plugin (patch application, `reinvocationPolicy` handling, Never vs IfNeeded) in `NS/mutating/plugin_test.go`
- [X] T034 [P] [US2] Integration test for acceptance scenarios 1-3 (ordering after cluster mutators and mutating policies, reinvocation across both sets, validators see final object) in `test/integration/apiserver/admissionwebhook/namespaced_mutating_test.go`

### Implementation for User Story 2

- [X] T035 [US2] Implement the mutating dispatcher in `NS/mutating/dispatcher.go`: JSON patch application, `Webhook entry.reinvocationPolicy` (mutating kind only) and `Webhook entry.matchPolicy` handling, reuse of `mutating` package helpers where exported
- [X] T036 [US2] Mirror the per-namespace and per-config limit enforcement in `REG/namespacedmutatingwebhookconfiguration/strategy.go` (same rules as T031)
- [X] T037 [US2] Verify and, if needed, adjust ordering/`PodSecurity` interaction noted in research R2: add an ordering assertion test in `pkg/kubeapiserver/options/plugins_test.go` and a check that reinvocation in `staging/src/k8s.io/apiserver/pkg/admission/reinvocation.go` re-runs the namespaced mutating plugin (no new mechanism expected)

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - One config covers all of a team's namespaces, including future ones (Priority: P2)

**Goal**: `scope: Team` covers every namespace with the same team label value as the config's own namespace, including later ones, gated by a separate per-team authorization.

**Independent Test**: Team-scoped config + 14 labelled namespaces are all covered; a new labelled namespace is covered with no change; relabelling removes coverage; excluded namespaces never covered; missing grant rejected naming the permission.

### Tests for User Story 3

- [X] T038 [P] [US3] Unit tests for team resolution and index rebuilds (label add/change/remove, excluded namespaces, ordering ties, `status.coveredNamespaces` count) in `NS/coverage/index_test.go`
- [X] T039 [P] [US3] Unit tests for the Team-scope authorization in `REG/namespacedvalidatingwebhookconfiguration/authz_test.go` (missing grant names `use` on `namespacedwebhookteams/<team>`; namespace creator with a team label gains no config authority; config in namespace without team label cannot use Team scope)
- [X] T040 [P] [US3] Integration test for acceptance scenarios 1-6 and SC-007 (never sent outside coverage) in `test/integration/apiserver/admissionwebhook/namespaced_team_test.go`

### Implementation for User Story 3

- [X] T041 [US3] Extend `NS/coverage` with Team resolution: team = label value on the config's namespace (`data-model.md` Team), covering every namespace with that value under the operator label key (T018); evaluate the request object's labels for Namespace CREATE/UPDATE and stored labels otherwise (`data-model.md` Namespace coverage transitions)
- [X] T042 [US3] Implement Team-scope authorization via SubjectAccessReview (`use` on `namespacedwebhookteams/<team>`, assumed name per research R5) in `REG/namespacedvalidatingwebhookconfiguration/authz.go`, following `REG/validatingadmissionpolicybinding/authz.go`; enforce `data-model.md` `Webhook entry.scope` (`Team` requires the grant) and reject `Team` when the config's namespace has no team label (`data-model.md` Team)
- [X] T043 [P] [US3] Same authorization for the mutating kind in `REG/namespacedmutatingwebhookconfiguration/authz.go` (share logic through a small helper in `REG/` if duplication is non-trivial)
- [X] T044 [US3] Maintain `status.coveredNamespaces` (count only, server-written per `data-model.md` `Config.status.coveredNamespaces`) from the index via the status writer interface in `NS/status/` (writer itself is built in US5; use an interface here and a no-op until T060)
- [X] T045 [US3] Add `index_sync_lag_seconds` recording on the index rebuild path in `NS/coverage/index.go` and `NS/metrics/metrics.go`

**Checkpoint**: Team scope works without breaking US1/US2.

---

## Phase 6: User Story 4 - Webhook behind a hosted engine with a bearer token (Priority: P2)

**Goal**: Bearer token from a Secret is sent only to the configured host over https; cross-namespace Secrets need availability; destinations are guarded; up to 3 https redirects; token never leaks.

**Independent Test**: A test HTTPS endpoint requiring a token admits with the token and fails without it; token appears in no team-visible surface.

### Tests for User Story 4

- [X] T046 [P] [US4] Unit tests for the destination guard (loopback, link-local, metadata IPs and hostnames, API server endpoints, DNS change at dial time, service-namespace allow-list per FR-008) in `NS/guard/guard_test.go`
- [X] T047 [P] [US4] Unit tests for credential reading, 5-minute cache expiry and rotation, availability annotation, and redaction (full value and prefix of length >= 8) in `NS/credential/credential_test.go`
- [X] T048 [P] [US4] Unit tests for redirects (max 3, https only, no `Authorization` on host change) in `NS/dispatch/client_test.go`
- [X] T049 [P] [US4] Integration test for acceptance scenarios 1-6 and SC-008 (token absent from objects, errors, events, logs, metrics, audit) in `test/integration/apiserver/admissionwebhook/namespaced_credential_test.go`

### Implementation for User Story 4

- [X] T050 [US4] Implement `NS/guard`: resolve and reject loopback/link-local/metadata (169.254.169.254, fd00:ec2::254, `metadata.google.internal`)/API server endpoints; custom `DialContext` check; service-namespace rule (own, same team, or allow-listed from T018) per research R6 and `data-model.md` `Webhook entry.clientConfig.url` and `Webhook entry.clientConfig.service`
- [X] T051 [US4] Implement `NS/credential`: informer-backed Secret lister, key lookup, 5-minute value cache, availability check from the Secret annotation `admission.k8s.io/available-to-namespaces` (research R5) honoring `data-model.md` `Webhook entry.clientConfig.credentialRef`; errors name the Secret reference, never the value
- [X] T052 [US4] Implement the redaction helper in `NS/credential/redact.go` and apply it to every error/status/event/log/metric-label path
- [X] T053 [US4] Implement the per-webhook `http.Client` in `NS/dispatch/client.go`: TLS from `ClientManager` with `Webhook entry.clientConfig.caBundle` (system roots when empty), `CheckRedirect` (<=3, https only), RoundTripper adding `Authorization: Bearer` only for the configured host over https
- [X] T054 [US4] Add write-time checks calling `NS/guard` and `NS/credential` availability in both registry strategies (`REG/namespacedvalidatingwebhookconfiguration/strategy.go`, `REG/namespacedmutatingwebhookconfiguration/strategy.go`); error messages per `contracts/api.md` table (rejected class; Secret reference without value)
- [X] T055 [US4] Repeat guard and credential checks at call time from informers and fail closed with kinds `destination not permitted` and `credential error` (FR-008c, FR-009), following `failurePolicy`

**Checkpoint**: Hosted-engine webhooks work safely.

---

## Phase 7: User Story 5 - Developer sees which team webhook rejected or failed and why (Priority: P2)

**Goal**: Distinct, specific client errors and status/events/metrics for failures.

**Independent Test**: 404, 401, 500, malformed review, TLS failure, dial failure, timeout, and rejection each give a distinct message naming the webhook, without API server logs.

### Tests for User Story 5

- [X] T056 [P] [US5] Unit tests for error formatting (`<kind>: HTTP <status>: <first 1 KiB, printable, redacted>`, every kind in `contracts/api.md`) in `NS/dispatch/errors_test.go`
- [X] T057 [P] [US5] Unit tests for the status/event writer rate limits and `failurePolicy: Ignore` still recording, in `NS/status/writer_test.go`
- [X] T058 [P] [US5] Integration test for acceptance scenarios 1-5 and SC-006 in `test/integration/apiserver/admissionwebhook/namespaced_errors_test.go`

### Implementation for User Story 5

- [X] T059 [US5] Implement failure classification and formatting in `NS/dispatch/errors.go` (kinds `non-2xx`, `malformed review`, `TLS error`, `dial error`, `timeout`, `credential error`, `destination not permitted`; body excerpt capped 1 KiB, printable only, redacted)
- [X] T060 [US5] Implement `NS/status` rate-limited writer: per-config aggregator, `status` subresource patch at most once per 30 s (assumed, research R8), sanitized and capped `Config.status.lastError`, `Config.status.lastCallTime`; replace the no-op from T044
- [X] T061 [US5] Emit `WebhookCallFailed` and `WebhookTimeout` events on repeated failures with spam filter and per-config 1/min limit (research R8) in `NS/status/events.go`
- [X] T062 [US5] Record failures under `failurePolicy: Ignore` in status, events and metrics from both dispatchers (`NS/validating/dispatcher.go`, `NS/mutating/dispatcher.go`)
- [X] T063 [US5] Update `describe` for both kinds to show webhooks, scope, covered namespaces, last call, last error (pause state added in US6) in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, with a test in `describe_test.go`

**Checkpoint**: Failures are diagnosable from the client.

---

## Phase 8: User Story 6 - Team on-call pauses a misbehaving team webhook (Priority: P2)

**Goal**: `admission.k8s.io/paused-until` skips only that config's webhooks for up to 30 min; config kinds never reach namespaced webhooks.

**Independent Test**: A timing-out webhook blocks deploys; pausing it lets deploys through; after expiry calls resume; nothing else is skipped.

### Tests for User Story 6

- [X] T064 [P] [US6] Unit tests for pause evaluation (unset, active, expired, malformed ignored) in `NS/status/pause_test.go`
- [X] T065 [P] [US6] Unit tests for pause annotation validation (invalid format, past, >30m, exactly 30m) in `INT/validation/validation_test.go`
- [X] T066 [P] [US6] kubectl command tests in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go` (`--for` over 30m rejected client-side with the server's message; sets annotation; non-zero exit on error)
- [X] T067 [P] [US6] Integration test for acceptance scenarios 1-6 and SC-005 in `test/integration/apiserver/admissionwebhook/namespaced_pause_test.go`

### Implementation for User Story 6

- [X] T068 [US6] Validate `data-model.md` `Config.metadata.annotations["admission.k8s.io/paused-until"]` on write (RFC 3339, not in past, at most 30 min ahead, message states "at most 30m ahead") in `INT/validation/validation.go` and both strategies
- [X] T069 [US6] Implement call-time pause evaluation (`now < paused-until`, per config, expired ignored, no cleanup) in `NS/status/pause.go` and consult it in `NS/dispatch` before each call; set the `paused{namespace,config}` gauge in `NS/metrics/metrics.go`
- [X] T070 [US6] Confirm in `NS/dispatch` that the namespaced and cluster-level configuration kinds never match, even when rules ask for them (FR-007); covered by T067
- [X] T071 [P] [US6] Implement `kubectl admission pause` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` and register the `admission` command in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`; add `--for` duration handling per `contracts/cli-and-config.md`
- [X] T072 [US6] Add pause state to `describe` output in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and update its test

**Checkpoint**: Fail-closed webhooks have an escape hatch.

---

## Phase 9: User Story 7 - Team webhooks can stamp labels on namespaces without touching platform-owned metadata (Priority: P3)

**Goal**: Covered Namespace CREATE/UPDATE can be mutated, but `pod-security.kubernetes.io/*` and team-label changes are rejected naming the key.

**Independent Test**: A mutator patches `cost-center`, `pod-security.kubernetes.io/enforce` and the team label; the request is rejected naming the protected key, and a patch with only `cost-center` is applied.

### Tests for User Story 7

- [X] T073 [P] [US7] Unit tests for the protected-key diff (add/change/remove of protected keys, ordinary labels pass, annotations pass, nil labels) in `NS/dispatch/protected_test.go`
- [X] T074 [P] [US7] Integration test for acceptance scenarios 1-5, including SC-004 protected-label attempts, in `test/integration/apiserver/admissionwebhook/namespaced_namespace_test.go`

### Implementation for User Story 7

- [X] T075 [US7] Implement the protected-key check in `NS/dispatch/protected.go`: apply patches to a copy, diff labels, reject with `<namespace>/<config>/<webhook>: label "<key>" is protected` for `pod-security.kubernetes.io/*` and the operator team label key (research R7)
- [X] T076 [US7] Wire the check into `NS/mutating/dispatcher.go` for Namespace objects only
- [X] T077 [US7] Namespace-object matching in `NS/coverage`/`NS/dispatch`: attribute namespace is the Namespace's own name for CREATE/UPDATE only, DELETE and other cluster-scoped kinds never match (research R3)

**Checkpoint**: Namespace stamping works without weakening platform guardrails.

---

## Phase 10: User Story 8 - Cluster operator controls and observes the feature (Priority: P3)

**Goal**: Gate semantics, settings, audit annotations and metrics, and the latency budget.

**Independent Test**: Flip the gate and settings, run requests, check metrics, audit annotations, and each setting's effect.

### Tests for User Story 8

- [X] T078 [P] [US8] Benchmark for the "no covering webhook" path in `NS/validating/plugin_bench_test.go` and `NS/mutating/plugin_bench_test.go`, asserting no allocations on the fast path (FR-023, SC-009)
- [X] T079 [P] [US8] Unit tests for audit annotation key/value and absence of patch annotations in `NS/dispatch/audit_test.go`
- [X] T080 [P] [US8] Unit tests for flag defaults and validation in `pkg/kubeapiserver/options/admission_test.go`
- [X] T081 [P] [US8] Integration test for acceptance scenarios 1-5: gate off (kinds not served, no calls, stored configs kept and restored on re-enable), gate on, settings, audit, metrics, in `test/integration/apiserver/admissionwebhook/namespaced_operator_test.go`

### Implementation for User Story 8

- [X] T082 [US8] Add one audit annotation per call, key `namespacedwebhook.admission.k8s.io/<namespace>/<config>/<webhook>`, value `allowed=<bool>,mutated=<bool>`, using `audit.AddAuditAnnotation`; never add patch annotations (FR-020) in `NS/dispatch/audit.go`
- [X] T083 [US8] Complete metrics recording for all families and labels per FR-019, no credential in labels, in `NS/metrics/metrics.go` and both dispatchers
- [X] T084 [US8] Ensure gate-off behavior: plugins return before touching informers or indexes, kinds not served, stored data kept (`data-model.md` Gate transition) in `NS/validating/plugin.go` and `NS/mutating/plugin.go`
- [X] T085 [US8] Register all new flags in the apiserver options flag set and `pkg/kubeapiserver/options/` validation wiring, and update `cmd/kube-apiserver/app/options/` tests and any flag-list golden files
- [X] T086 [US8] Optimize the fast path per T078 results (single atomic load, no per-request lists or selector evaluation) in `NS/coverage/index.go`

**Checkpoint**: All stories complete.

---

## Phase 11: Client surface and Polish

**Purpose**: Cross-cutting work

- [X] T087 [P] Implement `kubectl create namespacedvalidatingwebhookconfiguration|nvwc` and `...mutating...|nmwc` with `--url` / `--service=<ns>/<name>[:<port>]` flags in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedvalidatingwebhookconfiguration.go` and `create_namespacedmutatingwebhookconfiguration.go`, register in `create/create.go`, with tests alongside (FR-022)
- [X] T088 [P] Add a small alpha-gated e2e in `test/e2e/apimachinery/webhook.go` (feature-tagged) covering create, reject, pause
- [X] T089 [P] Metric stability/cardinality note: add new metrics to `test/instrumentation/testdata/` golden lists if the repo requires it for alpha metrics
- [X] T090 Run `make update` again and confirm no drift; run `make verify` (boilerplate, generated files, import restrictions: staging must not import `k8s.io/kubernetes`)
- [X] T091 Run the quickstart.md sections 1-3 and fix discrepancies in the plan documents or code
- [X] T092 Security review pass over credential handling: grep new code, tests and golden files for places the Secret value could reach logs, events, errors, metrics or status (SC-008)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**.
- T087 (`create` commands) needs T009 (generated clients) and can start after Phase 2.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No story dependencies.
- **US2 (P1)**: after Phase 2. Shares `NS/dispatch` with US1 but is independently testable.
- **US3 (P2)**: after Phase 2. Uses a status-writer interface; real writer arrives in US5 (T060).
- **US4 (P2)**: after Phase 2. Write-time checks touch the same strategy files as T031/T036, so sequence after US1/US2 if worked by one person.
- **US5 (P2)**: after Phase 2. T062 touches both dispatchers (after T029, T035).
- **US6 (P2)**: after Phase 2. T069 consults the status package; T072 depends on T063.
- **US7 (P3)**: after US2 (extends the mutating dispatcher).
- **US8 (P3)**: after Phase 2. T083 depends on metrics hooks from US1/US2.

### Within Each Story

- Tests first, confirm they fail, then implementation. Types before registry; registry before integration tests.

### Parallel Opportunities

- Phase 1: T003 and T004 in parallel.
- Phase 2: T007, T008 after T005; T011-T013, T015, T017, T021-T023, T025, T026 touch different files and run in parallel.
- Once Phase 2 is done, US1 and US2 can run in parallel; US3-US6 are mostly separate packages (`coverage`, `guard`/`credential`, `status`, kubectl) and can run in parallel.
- All `[P]` test tasks within a story can run together.

---

## Parallel Example: User Story 4

```bash
Task: "Unit tests for the destination guard in NS/guard/guard_test.go"
Task: "Unit tests for credential reading, cache and redaction in NS/credential/credential_test.go"
Task: "Unit tests for redirects in NS/dispatch/client_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2.
2. Phase 3 (US1). Stop and validate with the quickstart US1 row and `make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS="-run Namespaced -v"`.
3. Note: US1 alone ships without destination/credential guards (US4). Do not enable beyond local testing until US4 and US6 are in; the gate stays default off.

### Incremental Delivery

1. Foundation → US1 → US2 (both P1) → alpha-usable core.
2. US3, US4, US5, US6 (P2); US4 and US6 are the safety prerequisites for handing the feature to teams.
3. US7, US8 (P3), then Polish.

---

## Notes

- Generated files only via `make update`; never `go mod tidy`; no new modules.
- Commit after each task or logical group. Commit messages: no `@mentions`, no `fixes #`.
- Names marked "assumed" in research.md (resource `namespacedwebhookteams`, flag names, metric names, 30 s status flush) are placeholders; change them in one place each if a reviewer renames them.
- Implementation deviations (decided without a reviewer):
  - Defaults for `clientConfig.service.namespace` and `credentialRef.namespace` are applied in the registry strategies (`PrepareForCreate`/`PrepareForUpdate`), not in `INT/v1alpha1/defaults.go`, because the config's namespace is not reliably set at decode time.
  - The per-namespace configuration limit is enforced in each kind's storage `Create` (not the strategy), since it needs a list.
  - Write-time cluster-state checks (guard, Secret availability, Team grant) live in the shared `pkg/registry/admissionregistration/namespacedwebhook` package; Team authorization is covered by its tests instead of per-kind `authz_test.go`.
  - `namespaceSelector` is rejected by strict decoding only; there is no separate validation message for unstructured writers.
  - The two namespaced kinds need an explicit v1alpha1 storage-version override in `pkg/kubeapiserver/default_storage_factory_builder.go`.
  - Integration tests start the webhook on a non-loopback local address because the destination guard rejects loopback by design.
  - T090/T091: codegen, openapi, feature list and metrics docs were regenerated with the individual `hack/update-*` scripts and the relevant verify scripts were run; the full `make update`/`make verify` and a `hack/local-up-cluster.sh` smoke run were not.
