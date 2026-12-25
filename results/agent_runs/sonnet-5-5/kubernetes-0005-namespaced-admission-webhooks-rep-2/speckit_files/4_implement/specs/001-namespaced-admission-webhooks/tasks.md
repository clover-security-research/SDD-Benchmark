---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec's success criteria (SC-003 to SC-009) are defined as test outcomes, and plan.md lists the test layers. Tests are non-trivial behavior tests only; no coverage-padding tests.

**Organization**: Tasks are grouped by user story. Delivery follows the PR-sized layers in research.md R-14.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)

## Path Conventions and Rules

- `WH` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook` (all `namespaced/*` packages live under it).
- `API` = `staging/src/k8s.io/api/admissionregistration/v1alpha1`; `INT` = `pkg/apis/admissionregistration`; `REG` = `pkg/registry/admissionregistration`; `ITEST` = `test/integration/apiserver/admissionwebhook`.
- Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*` or `generated.pb.go`; run `make update`. No `go mod tidy`; no new modules. Staging never imports `k8s.io/kubernetes`.
- Field citations such as "data-model.md `Entity.field`" point at the canonical constraint; do not restate it in the code comments or here.

---

## Phase 1: Setup

**Purpose**: Gate and package skeletons.

- [X] T001 Register the `NamespacedAdmissionWebhooks` gate (alpha, `Version: 1.39`, default false) in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and reference it from the gate map in `pkg/features/kube_features.go` (research R-2)
- [X] T002 [P] Create package skeletons with `doc.go` and boilerplate under `WH/namespaced/{coverage,source,client,credentials,protect,status,metrics,config}/` (package names match directories)
- [X] T003 [P] Create `plugin/pkg/admission/namespaceteamrecognition/` skeleton (`doc.go`, empty `admission.go`)

---

## Phase 2: Foundational (blocks all user stories)

**Purpose**: API types, validation, registry, RBAC, plugin config, and the empty-coverage fast path. Everything here is needed before any webhook can be called.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

### API types and generated code

- [X] T004 Add v1alpha1 types in `API/types.go`: `NamespacedValidatingWebhookConfiguration(+List)`, `NamespacedMutatingWebhookConfiguration(+List)`, `NamespacedValidatingWebhook`, `NamespacedMutatingWebhook` (no `namespaceSelector`), `NamespacedWebhookClientConfig`, `NamespacedWebhookConfigurationStatus`, with `scope` enum (`Namespace`|`Team`) and `credentialRef`. Fields per data-model.md `NamespacedWebhookClientConfig.url`, `NamespacedWebhookClientConfig.service`, `NamespacedWebhookClientConfig.caBundle`, `NamespacedWebhookClientConfig.credentialRef`, `NamespacedWebhookConfigurationStatus.lastError`; include `+k8s:` tags and the `status` subresource and short names `nvwc`/`nmwc`
- [X] T005 Register the kinds in `API/register.go` and mirror internal types in `INT/types.go` and `INT/register.go`
- [X] T006 [P] Add defaulting in `INT/v1alpha1/defaults.go` for data-model.md `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhook.failurePolicy`, the `service.port` default of `NamespacedWebhookClientConfig.service`, and `credentialRef.namespace` of `NamespacedWebhookClientConfig.credentialRef` (same for the mutating webhook type)
- [X] T007 [P] Update `INT/install` and the fuzzer in `INT/fuzzer/fuzzer.go` for the new kinds
- [ ] T008 Run `make update` to generate deepcopy, conversion, defaulter, protobuf, openapi (`api/openapi-spec/`), discovery (`api/discovery/`) and API testdata; confirm no hand edits (depends on T004–T007)
- [X] T009 [P] Add API roundtrip/serialization testdata for both kinds under `API/testdata/` via the repo's roundtrip test flow and verify `make test WHAT=./staging/src/k8s.io/api/...`

### Validation

- [X] T010 [P] Implement validation in `INT/validation/validation.go` for both kinds: data-model.md `NamespacedValidatingWebhook.namespaceSelector` (forbidden with the exact error in contracts/rest-api.md), `NamespacedWebhookClientConfig.url`, `NamespacedWebhookClientConfig.service`, exactly-one-of url/service, `NamespacedValidatingWebhook.timeoutSeconds`, `NamespacedValidatingWebhook.failurePolicy`, `NamespacedValidatingWebhook.scope`, `NamespacedValidatingWebhookConfiguration.webhooks[]` count and name rules. Error texts match contracts/rest-api.md
- [X] T011 Table-driven validation tests in `INT/validation/validation_test.go` covering every row of the contracts/rest-api.md validation table that is static (depends on T010)

### Registry

- [X] T012 [P] Create the generic registry strategy and storage for NVWC in `REG/namespacedvalidatingwebhookconfiguration/{strategy.go,storage/storage.go}` with `status` subresource; strategy resets user-supplied status on create/update (R-11) and exposes gate-awareness
- [X] T013 [P] Same for NMWC in `REG/namespacedmutatingwebhookconfiguration/{strategy.go,storage/storage.go}`
- [X] T014 Register both storages in `REG/rest/storage_apiserver.go` only when the gate is on, so discovery omits them when off (FR-001, FR-032); enable `admissionregistration.k8s.io/v1alpha1` resources accordingly
- [X] T015 [P] Strategy tests in `REG/namespacedvalidatingwebhookconfiguration/strategy_test.go` and `REG/namespacedmutatingwebhookconfiguration/strategy_test.go`: status reset on user write, gate-off not served
- [X] T016 Enforce per-namespace config limit and excluded-namespace rejection (FR-004, FR-005) in both strategies, with limits supplied by plugin config (T020); error text per contracts/rest-api.md. Cite data-model.md `NamespacedValidatingWebhookConfiguration.metadata`

### RBAC

- [X] T017 [P] Add `admin` (create/update/patch/delete/get/list/watch, no `status`) and `view` (get/list/watch plus `status` read) rules for both resources in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; `edit` gets nothing; `recognize-team` goes to no role but `cluster-admin`
- [X] T018 Regenerate and review RBAC testdata `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*.yaml` using the package's update flag and run `make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy` (depends on T017)

### Operator plugin configuration (FR-031)

- [X] T019 [P] Define `NamespacedWebhookConfiguration` (`apiserver.config.k8s.io/v1alpha1`) types, defaults and decoder in `WH/namespaced/config/{types.go,defaults.go,register.go}`. Fields and defaults per data-model.md "Plugin configuration" and contracts/plugin-config.md; run `make update` for generated parts
- [X] T020 Validation in `WH/namespaced/config/validation.go` (bounds in contracts/plugin-config.md: `teamLabelKey`, `excludedNamespaces`, `maxConfigsPerNamespace`, `aggregateTimeout`, `maxCallsPerRequest`, `destinationPolicy`, additive-only `protectedKeys`; unknown fields fail start-up naming the field) plus `validation_test.go`
- [X] T021 Load the config block in the `MutatingAdmissionWebhook` and `ValidatingAdmissionWebhook` plugin factories (`WH/mutating/plugin.go`, `WH/validating/plugin.go`), ignored when the gate is off

### Coverage index skeleton and wiring

- [X] T022 Implement `WH/namespaced/coverage/snapshot.go`: immutable `CoverageSnapshot` (`map[namespace][]*CoveredConfig`) swapped via `atomic.Pointer`, sorted by `(config name, namespace, webhook index)` (FR-025). Entities per data-model.md Derived table
- [X] T023 Implement the index builder in `WH/namespaced/coverage/index.go`: one goroutine fed by both config informers and the Namespace informer, applies excluded namespaces and per-namespace limits, recomputes incrementally per event; readiness gate (informers + first snapshot synced) bounded by request context (R-4)
- [X] T024 Implement `WH/namespaced/source/source.go`: a `generic.Source` returning namespaced accessors from the snapshot; nil/empty snapshot returns before any allocation (FR-033)
- [X] T025 Add the namespaced accessor variant in `WH/accessors.go` (carries `<ns>/<config>/<webhook>` identity, kind, scope, `failurePolicy`)
- [X] T026 Compose the gated second source in `WH/generic/webhook.go` using `generic/composite_webhook_source.go`, applying FR-012/FR-013 exclusions (skip the two kinds, excluded namespaces, Namespace DELETE, other cluster-scoped resources; Namespace CREATE/UPDATE use the Namespace name) and the request-level fast path (R-7)
- [X] T027 Wire informers, loopback client and the post-start hook in `pkg/controlplane/apiserver/` and register `NamespaceTeamRecognition` in `plugin/pkg/admission/` plugin lists (`pkg/kubeapiserver/options/plugins.go`, ordered after the existing webhooks)
- [ ] T028 [P] Fast-path benchmark `WH/namespaced/coverage/index_bench_test.go` for the no-config path with an allocation check (SC-009, FR-033)
- [ ] T029 [P] Ordering test pinning MAP → cluster-level mutating webhooks → namespaced mutating webhooks; resolve the "open detail" in research R-6 by checking the order in `plugin/pkg/admission` and the plugin list, recording the finding in a comment only if non-obvious

**Checkpoint**: Types, storage, RBAC, config and an empty-but-wired coverage source exist; gate off changes nothing.

---

## Phase 3: User Story 1 - Team registers its own webhooks for its namespace (P1) 🎯 MVP

**Goal**: `scope: Namespace` configs are enforced for every requester in their own namespace, with cluster-level decisions unaffected.

**Independent Test**: Create an NVWC and NMWC in namespace `a` as an `admin` of `a` only; requests in `a` (including `system:masters`) reach the webhook, namespace `b` does not; platform validating webhook, VAP and PSA still deny when the team webhook allows.

### Tests for User Story 1

- [ ] T030 [P] [US1] Unit tests for namespaced source and snapshot resolution (own namespace only, excluded namespace, config-limit overflow) in `WH/namespaced/source/source_test.go`
- [ ] T031 [P] [US1] Decision-parity matrix in `WH/validating/namespaced_parity_test.go` and `WH/mutating/namespaced_parity_test.go`: cluster-level decisions identical with and without namespaced configs (SC-003, FR-017); a namespaced allow never flips a cluster deny
- [ ] T032 [P] [US1] Integration test `ITEST/namespaced_scope_test.go`: real webhook servers, requester variety (user, service account, `system:masters`), namespace `b` untouched, mutation visible to cluster-level validation and PSA (SC-002)
- [ ] T033 [P] [US1] Integration test `ITEST/namespaced_gate_test.go`: gate off serves no kinds and makes no calls; gate on again resumes (FR-032)

### Implementation for User Story 1

- [X] T034 [US1] Append namespaced validating accessors to the existing parallel fan-out in `WH/validating/dispatcher.go`; any denial denies, none can short-circuit cluster-level validation (R-6)
- [X] T035 [US1] Append namespaced mutating accessors after cluster-level accessors in `WH/mutating/dispatcher.go`, with `IfNeeded` reinvocation spanning both sets (FR-025)
- [X] T036 [US1] Build `AdmissionReview` for namespaced calls identically to cluster-level (FR-024) and reuse the cluster-level `ClientManager` path for `service` references for now; the dedicated client replaces the `url` path in US3
- [X] T037 [US1] Enforce FR-014 in the source: a webhook only appears in results for namespaces it covers; Namespace CREATE/UPDATE use the incoming object's name
- [X] T038 [US1] Admission-time check in the NVWC/NMWC strategies that `admin` in namespace is sufficient and no cluster-level permission is consulted (verify via authorizer test in `REG/.../strategy_test.go`)

**Checkpoint**: US1 is the MVP; `Namespace` scope works end to end.

---

## Phase 4: User Story 2 - One config covers every namespace the team owns (P1)

**Goal**: `scope: Team` covers every recognized namespace of the team, including new ones, and never one that merely claims the label.

**Independent Test**: Three recognized namespaces plus a later one are covered; an unrecognized namespace claiming the label is not; a label change without recognition grants nothing; recognition needs `recognize-team`.

### Tests for User Story 2

- [X] T039 [P] [US2] Unit tests for `TeamAssociation` and snapshot state transitions (inactive → active → inactive) in `WH/namespaced/coverage/team_test.go`
- [X] T040 [P] [US2] Plugin tests in `plugin/pkg/admission/namespaceteamrecognition/admission_test.go`: add/change/remove of the annotation needs `recognize-team`; 403 text per contracts/annotations-and-rbac.md; unrelated Namespace writes untouched
- [ ] T041 [P] [US2] Integration test `ITEST/namespaced_team_test.go` covering every self-service flow that sets a label (SC-004), including label change without recognition and first-request-after-recognition coverage (FR-009)

### Implementation for User Story 2

- [X] T042 [US2] Implement `NamespaceTeamRecognition` in `plugin/pkg/admission/namespaceteamrecognition/admission.go` using the authorizer for verb `recognize-team` on `namespaces/<name>` (R-3); fails closed
- [X] T043 [US2] Implement `TeamAssociation` and `effectiveTeam` in `WH/namespaced/coverage/team.go` (data-model.md `TeamAssociation.effectiveTeam`); team label key from plugin config
- [X] T044 [US2] Extend index building in `WH/namespaced/coverage/index.go` for `Team` scope: cover recognized namespaces of the same effective team, requiring the config's own namespace to be recognized; otherwise fall back to the own namespace only (data-model.md "State transitions")
- [X] T045 [US2] For Namespace CREATE/UPDATE, take the governing team from the incoming object's label and recognition annotation (R-4) in `WH/namespaced/source/source.go`
- [X] T046 [US2] Expose `TeamScopeActive` condition reasons (unrecognized, no team label) for the status writer in `WH/namespaced/coverage/conditions.go`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Hosted and out-of-cluster policy engines with a credential (P2)

**Goal**: URL webhooks with bearer credentials, safely: credential entitlement, host binding, same-host redirects, destination policy.

**Independent Test**: Own-namespace, published, unpublished, host-mismatch, redirect-away and loopback/metadata cases behave per spec; no Secret the team cannot read is ever sent.

### Tests for User Story 3

- [X] T047 [P] [US3] Dialer/destination policy tests in `WH/namespaced/client/dialer_test.go`: loopback, link-local, metadata, control-plane, DNS rebinding, redirect target, allow-list (SC-006)
- [ ] T048 [P] [US3] Redirect and bearer tests in `WH/namespaced/client/transport_test.go`: ≤3 redirects, same host, https only, token never forwarded (SC-005)
- [ ] T049 [P] [US3] Credential resolver tests in `WH/namespaced/credentials/resolver_test.go`: own-namespace, published, revoked publication, host binding, TTL, value never in errors
- [ ] T050 [P] [US3] Registry authorization tests for `credentialRef` in `REG/namespacedvalidatingwebhookconfiguration/authz_test.go` (create-time read check and publication check with contracts/rest-api.md messages)
- [ ] T051 [P] [US3] Integration test `ITEST/namespaced_credentials_test.go` end to end including error-text leakage (SC-005, SC-006)

### Implementation for User Story 3

- [X] T052 [P] [US3] Destination-policy dialer in `WH/namespaced/client/dialer.go` using `net.Dialer.Control` on resolved IPs, with built-in deny ranges plus operator `destinationPolicy.denyCIDRs`/`allowedURLPrefixes` (R-10, FR-022); `service` references skip it
- [X] T053 [P] [US3] Redirect policy in `WH/namespaced/client/redirect.go`: error names the target host, never reads the body (FR-020)
- [X] T054 [P] [US3] Bearer-injection RoundTripper in `WH/namespaced/client/bearer.go`, attaching only when the request host equals the bound host (FR-018)
- [X] T055 [US3] Client manager in `WH/namespaced/client/manager.go` wrapping the cluster-level network path (egress selector, proxy transport, same TLS rules, FR-023) with T052–T054; leaves `ClientManager` unchanged (G2)
- [X] T056 [US3] Credential resolver in `WH/namespaced/credentials/resolver.go`: loopback-client Secret read, publication and host-binding re-check on every cache fill, 5 min TTL, drop on mismatch; annotations per contracts/annotations-and-rbac.md
- [X] T057 [US3] Create/update-time credential checks in `REG/namespacedvalidatingwebhookconfiguration/authz.go` and `REG/namespacedmutatingwebhookconfiguration/authz.go` following the VAP `authz.go` pattern (FR-019); cite data-model.md `NamespacedWebhookClientConfig.credentialRef`
- [X] T058 [US3] Route namespaced `url` webhooks through the new client and resolver in `WH/generic/` and the dispatchers; failures follow `failurePolicy` and name the reference only (replaces the interim path from T036)

**Checkpoint**: Credentialed URL webhooks work and the SC-005/SC-006 matrices pass.

---

## Phase 6: User Story 4 - Developers can tell which webhook failed and why (P2)

**Goal**: Distinguishable, bounded, safe error text; status and events without per-request writes; aggregate budget.

**Independent Test**: 404, 401, crash, TLS failure and timeout each produce distinct text prefixed with `<ns>/<config>/<webhook>`; status updates at most once per 60 s per config.

### Tests for User Story 4

- [X] T059 [P] [US4] Error-format tests in `WH/namespaced/client/errors_test.go` for every row of contracts/admission-review-and-errors.md, including 1 KiB cap, non-printable stripping, token redaction, no body for refused/redirected destinations (SC-008)
- [ ] T060 [P] [US4] Status writer tests in `WH/namespaced/status/writer_test.go`: rate limit, status-subresource only, dirty-only flush, events spam-filtered
- [ ] T061 [P] [US4] Budget tests in `WH/mutating/budget_test.go` and `WH/validating/budget_test.go`: 30 s / 50 calls defaults, per-call `min(timeoutSeconds, remaining)`, applied after the deterministic sort, failure per `failurePolicy` (SC-009)
- [ ] T062 [P] [US4] Integration test `ITEST/namespaced_errors_test.go` for the five failure types plus status and event visibility

### Implementation for User Story 4

- [X] T063 [P] [US4] Error sanitizer and formatter in `WH/namespaced/client/errors.go` implementing contracts/admission-review-and-errors.md; `lastError` shares the same text (cite data-model.md `NamespacedWebhookConfigurationStatus.lastError`)
- [X] T064 [P] [US4] `CallBudget` in `WH/namespaced/coverage/budget.go` (data-model.md `CallBudget`), shared by both dispatchers through a child context
- [X] T065 [US4] Apply the budget and sanitizer in `WH/validating/dispatcher.go` and `WH/mutating/dispatcher.go`; denial format `admission webhook "<ns>/<config>/<webhook>" denied the request: ...`
- [X] T066 [US4] Status and event writer in `WH/namespaced/status/writer.go`: in-memory `(lastCallTime, lastError)`, one goroutine started by the post-start hook (T027), at most one write per config per 60 s, `coveredNamespaceCount` and conditions from T046; events `WebhookCallFailed`/`WebhookTimeout` through a spam-filtered recorder (FR-029)
- [X] T067 [US4] Surface webhook warnings to the requester for namespaced calls in both dispatchers

**Checkpoint**: Failure diagnosis and bounded cost work.

---

## Phase 7: User Story 5 - On-call unblocks itself during a webhook outage (P2)

**Goal**: Time-limited, self-service pause of a team's own config that never affects platform controls.

**Independent Test**: `kubectl admission pause --for=15m` as `admin` skips only that config, expires without a write, rejects >30m, is denied for `edit`; platform webhooks still run.

### Tests for User Story 5

- [X] T068 [P] [US5] Registry validation tests for `admission.k8s.io/paused-until` (RFC 3339, past, over 30m, clear allowed) in both strategy test files
- [ ] T069 [P] [US5] Dispatch-time pause tests in `WH/namespaced/source/pause_test.go`: expiry without a write, only that config skipped, others and cluster-level unaffected (FR-017, SC-003)
- [X] T070 [P] [US5] kubectl tests in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go` and create/describe tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/` and `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`
- [ ] T071 [P] [US5] Integration test `ITEST/namespaced_pause_test.go`: set, expire, 45m rejected, `edit` denied (SC-007)

### Implementation for User Story 5

- [X] T072 [US5] Pause validation in both strategies (`REG/.../strategy.go`) citing data-model.md `NamespacedValidatingWebhookConfiguration.metadata` for the annotation rule; error text per contracts/rest-api.md
- [X] T073 [US5] Dispatch-time pause check in `WH/namespaced/source/source.go` comparing `pausedUntil` to the current clock and recording `skipped: paused`
- [X] T074 [P] [US5] `kubectl admission pause` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` per contracts/cli.md (`--for`, `--resume`, `--kind`, client-side 30m check, patch, output line) and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`
- [X] T075 [P] [US5] `kubectl create nvwc|nmwc` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedvalidatingwebhookconfiguration.go` and `create_namespacedmutatingwebhookconfiguration.go`, registered in `create.go`
- [X] T076 [P] [US5] Describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (scope, covered count, pause time left, last call, last error)
- [X] T077 [US5] Emit the `Paused` event on pause writes and set the `apiserver_admission_namespaced_webhook_paused` gauge hook point used in US7

**Checkpoint**: Pause is usable and bounded.

---

## Phase 8: User Story 6 - Webhook stamps labels on its own Namespace without touching platform-owned keys (P3)

**Goal**: Namespaced results on Namespace objects are post-filtered for protected state.

**Independent Test**: Protected-key patches are discarded with a warning and audit entry; ordinary labels are stamped; a deny on a protected-key update is ignored; ordinary-key denials are honored.

### Tests for User Story 6

- [X] T078 [P] [US6] Tests in `WH/namespaced/protect/protect_test.go` for label/annotation globs (`*.kubernetes.io/*`, `k8s.io/*`, team key, recognition annotation), `spec`, finalizers, status, and additive operator keys
- [ ] T079 [P] [US6] Integration test `ITEST/namespaced_namespace_object_test.go` for mutation discard, ordinary label stamping, and non-vetoable protected updates (FR-015, FR-016)

### Implementation for User Story 6

- [X] T080 [US6] Protected-key diff/revert in `WH/namespaced/protect/protect.go`; built-ins per contracts/annotations-and-rbac.md, operator list additive-only (data-model.md "Plugin configuration" `protectedKeys`)
- [X] T081 [US6] Apply revert after each namespaced mutating patch on Namespace objects in `WH/mutating/dispatcher.go`, with an admission warning and audit annotation listing discarded keys
- [X] T082 [US6] In `WH/validating/dispatcher.go`, treat namespaced results as informational when old/new Namespace differ on a protected key; ordinary-key denials still deny

**Checkpoint**: Namespace-object handling is safe.

---

## Phase 9: User Story 7 - Operators control and observe the feature (P3)

**Goal**: Metrics, audit annotations and operator settings with bounded cost.

**Independent Test**: Metrics and audit annotations appear per call with bounded cardinality; operator settings take effect after restart; invalid settings fail start-up with the field named.

### Tests for User Story 7

- [ ] T083 [P] [US7] Metrics tests in `WH/namespaced/metrics/metrics_test.go`: 500-tuple limiter maps the rest to `other`, fixed rejection reasons
- [ ] T084 [P] [US7] Audit annotation tests in `WH/namespaced/metrics/audit_test.go`: key suffix, paths with op and path only (never values), `discarded`, `skipped` (FR-030, SC-010)
- [ ] T085 [P] [US7] Integration test `ITEST/namespaced_operator_test.go`: operator config (label key, excluded namespaces, config limit, destination policy, extra protected keys) applied after restart; invalid config blocks start-up

### Implementation for User Story 7

- [X] T086 [P] [US7] Metrics in `WH/namespaced/metrics/metrics.go` (`apiserver_admission_namespaced_webhook_duration_seconds`, `..._rejection_count`, `..._paused`) via `component-base/metrics`, registered once, with the cardinality limiter
- [X] T087 [P] [US7] Audit annotation writer in `WH/namespaced/metrics/audit.go`; does not use the existing `webhookAnnotator` patch annotation (R-12)
- [X] T088 [US7] Instrument both dispatchers and the pause path with T086/T087, mapping failure kinds to the fixed `reason` set
- [X] T089 [US7] Wire the remaining operator settings into the coverage, client, protect and budget packages (`teamLabelKey`, `excludedNamespaces`, `maxConfigsPerNamespace`, `destinationPolicy`, `protectedKeys`, `aggregateTimeout`, `maxCallsPerRequest`; data-model.md `Plugin configuration`) and confirm no setting shrinks built-ins

**Checkpoint**: All stories complete.

---

## Phase 10: Polish & Cross-Cutting

- [ ] T090 Run `make update` a second time and confirm a clean diff (quickstart §1); run `make verify WHAT="codegen openapi api-reference-docs boilerplate"`
- [X] T091 [P] Confirm no staging package imports `k8s.io/kubernetes` and that no `go.mod`/`go.work`/vendor changes exist
- [ ] T092 [P] Run every unit-test command in quickstart.md §2, then `make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run Namespaced'`
- [ ] T093 [P] Optional alpha e2e in `test/e2e/apimachinery/namespaced_admission_webhook.go` for the quickstart §4 smoke flow
- [ ] T094 Walk quickstart.md §4 and §5 against a `hack/local-up-cluster.sh` cluster with the gate on; record outcomes in the PR description
- [X] T095 Security pass over FR-017/G2 and G6: confirm no code path lets namespaced config alter cluster-level webhook, VAP or PSA outcomes, and that no error, status, audit or metric text can carry a credential value

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) → User Stories (3–9) → Polish (10).
- Within Phase 2: T004–T005 → T006–T007 → T008; T010 → T011; T012/T013 → T014; T019 → T020 → T021; T022 → T023 → T024 → T026 → T027; T016 needs T020.

### User Story Dependencies

- **US1 (P1)**: after Phase 2; no story dependencies (MVP).
- **US2 (P1)**: after Phase 2; extends `index.go` from T023 but is testable on its own.
- **US3 (P2)**: after Phase 2; T058 replaces the interim URL path from T036 (US1).
- **US4 (P2)**: after Phase 2; T065 edits the same dispatchers as T034/T035 (sequence after US1); T066 uses T046 (US2) for conditions, otherwise independent.
- **US5 (P2)**: after Phase 2; T077 feeds US7 metrics.
- **US6 (P3)**: after Phase 2; shares dispatcher files with US1/US4, so sequence edits.
- **US7 (P3)**: T088 touches dispatchers after US1/US4/US6; metrics can land earlier.

### Within Each Story

Tests first (they should fail), then types/helpers, then dispatcher and wiring changes, then integration.

### Parallel Opportunities

- Phase 1: T002, T003.
- Phase 2: T006/T007, T009/T010, T012/T013, T017, T019, T028/T029 in parallel once their predecessors finish.
- After Phase 2, US1, US2, US3 and US5 can proceed in parallel; the shared dispatcher files (`dispatcher.go`) are the conflict point, so coordinate those edits.

## Parallel Example: User Story 3

```text
Task: "Destination-policy dialer in WH/namespaced/client/dialer.go"
Task: "Redirect policy in WH/namespaced/client/redirect.go"
Task: "Bearer-injection RoundTripper in WH/namespaced/client/bearer.go"
Task: "Dialer tests in WH/namespaced/client/dialer_test.go"
Task: "Credential resolver tests in WH/namespaced/credentials/resolver_test.go"
```

## Implementation Strategy

### MVP First (US1)

1. Phase 1 and Phase 2 (gate, API, registry, RBAC, config, coverage skeleton).
2. Phase 3 (US1). Stop and validate with the parity matrix (T031) and ITEST scope test (T032).
3. Ship as the first alpha slice.

### Incremental Delivery (matches research R-14)

1. Foundation (layers 1–2) → US1 (layer 3) → US2 (layer 4) → US3 (layer 5) → US4 (layer 6) → US5 (layer 7) → US6 (layer 8) → US7 (layer 9).
2. After each story, re-run the SC-003 parity matrix to prove cluster-level decisions are unchanged.

### Notes

- Do not merge US3-dependent `credentialRef` acceptance (T057) without T056; an unchecked reference must never be accepted.
- Commit per logical group; squash fixes into the commits they fix. Disclose AI use in the PR, and the human author remains responsible for all submitted changes (see `CONTRIBUTING.md`).

## Implementation notes (deviations and open items)

- Gate registered at `Version: 1.38`, not 1.39: the binary version is 1.38, so a 1.39 gate would be unusable.
- `namespaceSelector` stays in the v1alpha1/internal webhook types so validation can reject it with the FR-002 message.
- The coverage snapshot is rebuilt in full (coalesced) rather than patched per event.
- Operator config is published through `namespaced/config.Publish/Current` because the registry is built separately from the plugins.
- The call budget is per plugin dispatch (mutating and validating each get one), not shared across both.
- Gate on without `admissionregistration.k8s.io/v1alpha1` enabled leaves the informers unsynced; enable both.
- Not done: T008/T090 (`api/openapi-spec` and `api/discovery` regeneration failed here: `hack/update-openapi-spec.sh` needs `ss`/`netstat`), T028–T033, T041, T048–T051, T060–T062, T069, T071, T079, T083–T085, T092–T094 (tests beyond those present, e2e and live-cluster walk-through).
- Added beyond the task list: `test/integration/apiserver/admissionwebhook/namespaced_test.go` (scope, destination policy, `namespaceSelector` and pause rejection against a real server) and etcd storage entries in `test/integration/etcd/data.go`.
