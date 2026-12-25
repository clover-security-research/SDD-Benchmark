---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's test strategy asks for one integration test per acceptance scenario and a failing-if-broken test per security invariant. Integration tests are separate tasks; unit tests are part of the task that adds the code.

**Organization**: Tasks are grouped by user story. Phases follow spec priority; among the P2 stories, US6 (pause) comes first because it is the recovery route for team scope and mutation (plan, Delivery slices).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files) once any dependencies it lists are complete
- **[Story]**: The user story the task belongs to
- `R1`-`R21` are sections of research.md; "invariant N" is the plan's Security invariants list; "scenario N" is the story's acceptance scenario in spec.md
- `data-model.md` citations use `Entity.field`. `NamespacedValidatingWebhookConfiguration.x` and `NamespacedMutatingWebhookConfiguration.x` share one definition there

## Rules for every task

- Generated files come only from `make update`; new `.go` files need the license header; staging never imports `k8s.io/kubernetes`; no new modules.
- **Nothing is accepted and ignored.** Until its story lands, the registry refuses `scope: Team` (US3), `authSecretRef` (US5) and the pause annotation (US6), and the mutating kind is not served (US4).
- **Version prerequisite (R18).** With `DefaultKubeBinaryVersion` at 1.38 the gate cannot be set, so tasks marked *(needs 1.39)* can be written and compiled but not run. Do not bump the version or register the gate at 1.38. Leave such a task unchecked, and say why, until it has actually passed.
  - Checked *(needs 1.39)* tasks passed in binaries built with `go build -overlay`, which replaced `component-base/version/base.go` by a copy that says 1.39. The tree itself still says 1.38, where these tests cannot run.

---

## Phase 1: Setup

**Purpose**: Baseline and package skeleton

- [X] T001 Record a baseline: read `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go` and run the existing suites `./test/integration/apiserver/admissionwebhook` and `./test/integration/apiserver/cel` with `make test-integration`, noting any pre-existing failures for comparison in T080
  - Baseline: `DefaultKubeBinaryVersion` is 1.38; `cel` passed; `admissionwebhook` failed only in `TestWebhookAdmissionWithWatchCache` (it passed in the T080 run, so it looks flaky). Both suites also leak a certificate rotation goroutine for the `misty-crt` files, which makes the leak check at their end take 10 minutes.
- [X] T002 [P] Create packages with `doc.go` in `plugin/pkg/admission/namespacedwebhook/`, `plugin/pkg/admission/namespacedwebhook/client/`, `plugin/pkg/admission/namespacedwebhook/credentials/`, `plugin/pkg/admission/namespacedwebhook/reporter/` and `pkg/registry/admissionregistration/namespacedwebhook/`, plus `plugin/pkg/admission/namespacedwebhook/OWNERS` modelled on `pkg/registry/admissionregistration/OWNERS`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Matcher extraction, gate, API types, operator config, request state, outbound client (delivery slices 1-3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared matching (slice 1, its own pull request)

- [X] T003 Extract `ShouldCallHook` and the matchers, filter compiler and authorizer it uses from `Webhook` into an exported `HookMatcher` that `Webhook` embeds, in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` and new `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/matcher.go`. No behaviour change; adjust only struct construction in `webhook_test.go` (R3)

### Gate, API types and operator config (slice 2)

- [X] T004 [P] Add the `NamespacedAdmissionWebhooks` gate, alpha at 1.39 and default off, in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` (FR-035, R18)
- [X] T005 [P] Add both kinds, their lists, webhook entry, `scope`, `authSecretRef`, `authorizedTeam`, status and category types per `contracts/api.md` in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and `register.go`: namespaced, `/status`, prerelease-lifecycle introduced 1.39, declarative validation tags. Keep `namespaceSelector` in the schema so it can be refused (R20). Doc comments state: aggregated API servers are not covered, access reviews are never sent, and coverage is re-authorized by `kubectl replace` or server-side apply, not client-side apply (R3, R5, R15)
- [X] T006 Add matching internal types in `pkg/apis/admissionregistration/types.go` and `register.go`, defaults in `pkg/apis/admissionregistration/v1alpha1/defaults.go` with cases in `defaults_test.go`, and fuzzer functions in `pkg/apis/admissionregistration/fuzzer/fuzzer.go`. Defaults: `data-model.md` `Webhook entry.scope`, `Webhook entry.clientConfig.authSecretRef` (`namespace` stays empty in the stored object and is resolved to home on use), and the `v1` webhook defaults (depends on T005)
- [X] T007 [P] Add the `NamespacedAdmissionWebhookConfiguration` type per `contracts/operator-config.md` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/{types.go,register.go}` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/{types.go,register.go,defaults.go}`
- [X] T008 Run `make update` and commit its output (deepcopy, conversion, defaults, validation, protobuf, OpenAPI, clients, informers, listers, apply configurations, `staging/src/k8s.io/api/testdata/HEAD`, `test/compatibility_lifecycle/reference/`); add both kinds to the lists in `pkg/api/testing/defaulting_test.go` and, if conversion tests require it, `pkg/api/testing/conversion_test.go` (depends on T004, T006, T007)
- [X] T009 Implement create, update and status validation in `pkg/apis/admissionregistration/validation/validation.go` with tables in `validation_test.go`, sharing the cluster-level webhook validation without changing it. Constraints: `data-model.md` `NamespacedValidatingWebhookConfiguration.metadata`, `data-model.md` `NamespacedValidatingWebhookConfiguration.webhooks`, `data-model.md` `Webhook entry.scope`, `data-model.md` `Webhook entry.namespaceSelector`, `data-model.md` `Webhook entry.clientConfig.authSecretRef` (including its cross-field rule), `data-model.md` `Webhook entry.clientConfig.service`, `data-model.md` `Webhook entry.admissionReviewVersions`, and category values from `data-model.md` `Status.lastError`. Messages follow the Refusals table in `contracts/api.md`. The forbidden-address and API-server-name part of `clientConfig.url` belongs to T025: `pkg/apis` must not import the plugin's destination rules (FR-001, FR-002) (depends on T008)
  - The code and tables are in the new files `validation_namespaced_webhook.go` and `validation_namespaced_webhook_test.go` next to the listed ones, which are already very long. Same for T011.
- [X] T010 [P] Add declarative validation tests in `test/declarative_validation/admissionregistration/namespacedvalidatingwebhookconfiguration/declarative_validation_test.go` and `test/declarative_validation/admissionregistration/namespacedmutatingwebhookconfiguration/declarative_validation_test.go`, following the sibling directories (depends on T009)
- [X] T011 [P] Implement strict loading and validation of the operator config in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/load/load.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, with tests in both packages covering every row of the validation table in `contracts/operator-config.md`; errors name the field (depends on T008)
- [X] T012 Add `--namespaced-admission-webhook-config` in `pkg/kubeapiserver/options/admission.go` (contents load once at startup; defaults apply if unset) and startup checks in `pkg/controlplane/apiserver/options/validation.go` with tests in `validation_test.go`: flag refused with the gate off, and gate on without `admissionregistration.k8s.io/v1alpha1` served fails with the exact `--runtime-config` value (R17, R18) (depends on T011)

### Request state

- [X] T013 [P] Implement `NamespacedWebhookState` in `staging/src/k8s.io/apiserver/pkg/endpoints/request/namespaced_webhook_state.go` with a fake-clock test alongside: 30 s budget measured as the wall-clock union of active calls, atomic audit sequence, attempt counter. Add filter `staging/src/k8s.io/apiserver/pkg/endpoints/filters/namespaced_webhook_state.go` and install it next to `WithLatencyTrackers` in `staging/src/k8s.io/apiserver/pkg/server/config.go` when the gate is on (R11, FR-027) (depends on T004)

### Outbound client (slice 3)

- [X] T014 [P] Implement destination rules free of admission dependencies in `plugin/pkg/admission/namespacedwebhook/client/destination.go`: always-forbidden, private-unless-allowed and denied addresses, embedded IPv4 unwrapping, `deniedHosts`, API server names. Table test in `destination_test.go` covers every class in R8 and mixed DNS answers, where any forbidden address refuses the call (FR-013, FR-014)
- [X] T015 [P] Define the call error type in `plugin/pkg/admission/namespacedwebhook/client/errors.go`: category (`data-model.md` `Status.lastError` values), HTTP status, and remote text held in a separate field that `Error()` never prints. Test in `errors_test.go` maps connection, TLS, timeout, budget, HTTP and decode failures to distinct categories (FR-029, invariant 9)
- [X] T016 Implement the transport in `plugin/pkg/admission/namespacedwebhook/client/transport.go` per `contracts/outbound-call.md` and R7-R8: copy only `Dial` from the shared `AuthenticationInfoResolverWrapper`; resolve, check, then dial the checked IP with the original TLS server name; re-read the Service per connection and refuse `ExternalName`; refuse `default/kubernetes` Service and EndpointSlice addresses; refuse an API server peer certificate before sending bytes. Tests in `transport_test.go` prove invariants 1-3, including DNS rebinding, a kubeconfig that would add identity, an environment proxy being ignored, and no opt-out from TLS verification (depends on T014, T015)
- [X] T017 Implement the call loop in `plugin/pkg/admission/namespacedwebhook/client/client.go`: v1 AdmissionReview only, `?timeout=`, manual redirects re-running all checks, 8 MiB cap, 50 in-flight calls per home namespace with waiting charged to the budget, own connection pool. Tests in `client_test.go` cover each redirect row that does not involve credentials, oversized and malformed responses, and isolation between home namespaces (FR-011, FR-015, FR-016, FR-027, R12) (depends on T013, T016)

### Wiring and test harness

- [X] T018 Pass the loaded operator config, the loopback client and this server's serving certificate to plugins through a new `Wants...` initializer in `pkg/kubeapiserver/admission/initializer.go`, set from `pkg/controlplane/apiserver/config.go`, and give the same config object to the registry by adding fields to `RESTStorageProvider` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, filled at **both** construction sites: `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go` (depends on T012)
- [X] T019 [P] Add the integration harness in `test/integration/apiserver/namespacedwebhook/main_test.go` and `util_test.go`: start a server with gate, runtime config and operator config; create users bound to `admin`, `edit` and `view`; run a scriptable TLS webhook server that records requests; read audit events. FR-014 always refuses loopback, so bind the webhook server to a non-loopback host IP listed in `allowedPrivateCIDRs`, set `--advertise-address` to a different address (otherwise the API server address rule refuses it), and enable aggregator routing so Services resolve to endpoint IPs without kube-proxy. Do not add a production bypass for tests *(needs 1.39)* (depends on T012)

**Checkpoint**: Types compile and round-trip; the client is tested in isolation; nothing is served

---

## Phase 3: User Story 1 - Enforce a team rule in the team's own namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace admin registers a validating webhook that is enforced for everyone in that namespace

**Independent Test**: As a user with only `admin` in one namespace, create a validating config pointing at a Service there; a violating Pod is rejected there and accepted elsewhere

### Tests for User Story 1

> Write first; they must fail before implementation. All need 1.39 to run.

- [X] T020 [P] [US1] Acceptance scenarios 1-5 in `test/integration/apiserver/namespacedwebhook/validating_test.go`, including enforcement for `system:masters` (FR-009), custom resources, and a cluster webhook or VAP rejection surviving a team "allow" *(needs 1.39)*
- [X] T021 [P] [US1] Limits in `test/integration/apiserver/namespacedwebhook/protection_test.go`: a webhook matching `*` never sees writes of either new kind, access reviews, excluded namespaces, other cluster-scoped resources, or Namespace DELETE; cluster webhooks and VAP **do** see the new kinds; Namespace, ResourceQuota and LimitRange writes succeed with a warning on denial and on timeout *(needs 1.39)*
- [X] T022 [P] [US1] Access and write checks in `test/integration/apiserver/namespacedwebhook/access_test.go`: `edit` and `view` refused, `/status` not writable by `admin`, cross-namespace Service with and without `create services/proxy`, API server destinations, the 11th config returning 403, unsupported fields refused rather than ignored *(needs 1.39)*
- [X] T023 [P] [US1] Audit in `test/integration/apiserver/namespacedwebhook/audit_test.go`: records match `contracts/observability.md`, the longest valid names are still recorded, webhook-supplied annotations are absent, the event user is the requester, and conflict retries produce rising `attempt` values *(needs 1.39)*
- [X] T024 [P] [US1] Gate lifecycle in `test/integration/apiserver/namespacedwebhook/gate_test.go`: off, on, off, on retains configs with no effect while off; startup fails with a useful message when `v1alpha1` is not served (FR-035) *(needs 1.39)*

### Implementation for User Story 1

- [X] T025 [P] [US1] Implement write-time destination checks in `pkg/registry/admissionregistration/namespacedwebhook/authz.go` with `authz_test.go`: all webhooks are rechecked on create and whenever `webhooks` changes; home-namespace Services need nothing, others need `create` on `services/proxy`; URLs are checked with the T014 rules and operator config per `data-model.md` `Webhook entry.clientConfig.url` (FR-012 to FR-014, R6). Authorizer errors refuse
- [X] T026 [P] [US1] Implement the per-namespace limit in `pkg/registry/admissionregistration/namespacedwebhook/limit.go` with `limit_test.go`: per-namespace in-process lock, counting through a list of storage listers so US4 can add the second kind; the bound is `maxConfigurationsPerNamespace` as defined in `data-model.md` `NamespacedValidatingWebhookConfiguration` (R19)
- [X] T027 [US1] Implement main and status strategies and storage in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/{doc.go,strategy.go}` and `storage/storage.go`, with `strategy_test.go` and `storage/storage_test.go`. Follow `data-model.md` `NamespacedValidatingWebhookConfiguration.status`, `data-model.md` `NamespacedValidatingWebhookConfiguration.authorizedTeam` (for now always cleared) and the `generation` rule beside them; both system fields are in `GetResetFields`. Refuse not-yet-supported fields per "Rules for every task" (depends on T009, T025, T026)
- [X] T028 [US1] Register the validating resource and `/status` in `v1alpha1Storage`, only when the gate is on, in `pkg/registry/admissionregistration/rest/storage_apiserver.go`; add the entry to `test/integration/etcd/data.go` (depends on T018, T027)
- [X] T029 [P] [US1] Add gated `admin` and `view` rules from `contracts/access.md` for the validating kind in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `testdata/cluster-roles-featuregates.yaml` there (FR-003)
  - `testdata/cluster-roles-featuregates.yaml` is written for the current version, so the new rules appear in it only after the bump to 1.39. A unit test at emulated version 1.39 covers them until then.
- [X] T030 [P] [US1] Implement the snapshot source in `plugin/pkg/admission/namespacedwebhook/source.go` with `source_test.go`: `byHome` lookup, accessors cached by `(UID, generation)`, constant accessor name `namespaced`, `admissionReviewVersions: ["v1"]`, readiness. Start **only** the validating informer: an informer on the unserved mutating kind never syncs and would refuse every write (FR-005, R3, R4)
- [X] T031 [P] [US1] Implement object classification in `plugin/pkg/admission/namespacedwebhook/protection.go` with `protection_test.go`: never dispatched (both kinds with subresources, `exclusion.Excluded()` unconditionally, excluded namespaces, cluster-scoped other than Namespace CREATE/UPDATE) and never blocked (Namespace, ResourceQuota, LimitRange). Pin that `IsExemptAdmissionConfigurationResource` does not match the new kinds (FR-004, FR-010, FR-020, R15)
- [X] T032 [P] [US1] Implement audit annotations in `plugin/pkg/admission/namespacedwebhook/reporter/audit.go` with `audit_test.go`, per the Audit section of `contracts/observability.md` (FR-032, FR-033, R13)
- [X] T033 [US1] Implement the dispatcher in `plugin/pkg/admission/namespacedwebhook/dispatcher.go` with `dispatcher_test.go`: match with `generic.HookMatcher`; apply the "Outcome of a matching webhook" table in `data-model.md`; retryable `ServerTimeout` when not synced or lookup fails, decided after excluded and cluster-scoped requests pass (invariant 8); dry-run and `sideEffects` as cluster-level; match-condition errors become `MatchConditionFailed` under `failurePolicy`; never-blocked objects cap the budget at a third of the time to the request deadline. Requester errors carry the `<namespace>/<config>/<webhook>` prefix and category but no remote text until T041 (depends on T003, T017, T030, T031, T032)
- [X] T034 [US1] Implement the validating plugin in `plugin/pkg/admission/namespacedwebhook/validating.go` with `validating_test.go`: parallel calls sharing the request budget, no-op with the gate off (FR-022) (depends on T018, T033)
- [X] T035 [US1] Register `NamespacedValidatingAdmissionWebhook`, on by default, after `ValidatingAdmissionWebhook` and before `ResourceQuota` in `pkg/kubeapiserver/options/plugins.go`, updating `plugins_test.go`; run `make update` (R2) (depends on T028, T029, T034)

**Checkpoint**: Quickstart rows 1-3 pass. Deployable as an MVP behind the gate

---

## Phase 4: User Story 2 - Understand a rejection or failure (Priority: P1)

**Goal**: The error alone shows which webhook was involved and whether it refused or could not be reached

**Independent Test**: Endpoints that reject, return 404, return 401, return garbage, present an untrusted certificate and time out give six distinguishable errors

### Tests for User Story 2

- [X] T036 [P] [US2] Scenarios 1-3 in `test/integration/apiserver/namespacedwebhook/errors_test.go`: the six failure types plus unreachable host, checked against the formats in `contracts/outbound-call.md` (scenario 4 is T069) *(needs 1.39)*
- [X] T037 [P] [US2] Scenario 5, events and metrics in `test/integration/apiserver/namespacedwebhook/status_test.go`: status and events never contain remote text, status updates while the failing webhook matches `*`, and series disappear when a config is deleted or a webhook removed *(needs 1.39)*

### Implementation for User Story 2

- [X] T038 [P] [US2] Implement remote-text handling in `plugin/pkg/admission/namespacedwebhook/client/sanitize.go` with `sanitize_test.go`: bounded read, redact, strip control characters, truncate, in that order; redaction takes a credential argument covering raw, base64, URL- and JSON-escaped forms, including one straddling the truncation boundary; limits as in R14 (FR-029)
- [X] T039 [P] [US2] Implement metrics in `plugin/pkg/admission/namespacedwebhook/reporter/metrics.go` with `metrics_test.go`: duration and rejections from `contracts/observability.md`, with series removal; the paused gauge is T050 (FR-031)
- [X] T040 [P] [US2] Implement batched status writes and events in `plugin/pkg/admission/namespacedwebhook/reporter/{status.go,events.go}` with tests alongside: at most one write per 30 s with jitter, merge on conflict, newest wins, events after 3 failures in 5 minutes. Fields: `data-model.md` `Status.observedGeneration`, `data-model.md` `Status.coveredNamespaces`, `data-model.md` `Status.lastCallTime`, `data-model.md` `Status.lastError` (FR-030, FR-031, R16)
- [X] T041 [US2] Build requester-facing errors and warnings in `plugin/pkg/admission/namespacedwebhook/dispatcher.go`, extending `dispatcher_test.go`: own `Status` instead of `ToStatusErr`, 4xx code or 400 for denials, 500 for failed-closed, warnings capped at 1 KiB per request; send every outcome to the reporters (R14) (depends on T038, T039, T040)
- [X] T042 [US2] Start and stop the reporters with the plugins and share one reporter between them in `plugin/pkg/admission/namespacedwebhook/validating.go`, tied to the drained notification (depends on T041)
- [X] T043 [P] [US2] Add table columns name, webhooks, covered and age for both kinds in `pkg/printers/internalversion/printers.go` with cases in `printers_test.go`
- [X] T044 [P] [US2] Register `admissionregistration/v1alpha1` in `staging/src/k8s.io/kubectl/pkg/scheme/install.go` and add describers for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with cases in `describe_test.go`, showing the fields in `contracts/kubectl.md` except pause (T051) and the inactive-team warning (T058) (FR-034)

**Checkpoint**: Quickstart row 4 passes

---

## Phase 5: User Story 6 - Unblock deploys when a team webhook is down (Priority: P2)

**Goal**: On-call pauses one config for minutes; platform guardrails stay in force

**Independent Test**: A timing-out webhook blocks a deploy; after a pause the deploy succeeds while a cluster webhook and Pod Security still reject violations

### Tests for User Story 6

- [X] T045 [P] [US6] Scenarios 1-5 in `test/integration/apiserver/namespacedwebhook/pause_test.go`, including resumption without intervention, another team config still rejecting, unrelated edits with an expired pause, and pausing a config whose webhook matches `*` *(needs 1.39)*
- [X] T046 [P] [US6] CLI cases in `test/cmd/admission.sh`, called from `test/cmd/legacy-script.sh`: success, `--for` missing or over 30m, ambiguous name, dry-run, server refusal shown unchanged *(needs 1.39)*
  - Passed with `make test-cmd WHAT=admission_pause` at 1.39. At 1.38 `hack/make-rules/test-cmd.sh` detects that the gate is unknown and the case is skipped.

### Implementation for User Story 6

- [X] T047 [P] [US6] Validate the pause annotation per `data-model.md` `NamespacedValidatingWebhookConfiguration.metadata.annotations["admission.k8s.io/paused-until"]` with an injected clock in `pkg/apis/admissionregistration/validation/validation.go` and `validation_test.go`
- [X] T048 [US6] Skip paused configs in `plugin/pkg/admission/namespacedwebhook/dispatcher.go`, with fake-clock cases in `dispatcher_test.go`: evaluated per request, values over 31 minutes ahead ignored, and `Paused` audited only for webhooks that match
- [X] T049 [US6] Remove the temporary pause refusal in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go`, with a test in `strategy_test.go` that a pause needs only `update` and runs no reference check (FR-028) (depends on T047, T048)
- [X] T050 [P] [US6] Add the paused gauge, computed at scrape time, in `plugin/pkg/admission/namespacedwebhook/reporter/metrics.go` and `metrics_test.go`
- [X] T051 [P] [US6] Show the pause in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (marked expired if past) and add the "paused until" column in `pkg/printers/internalversion/printers.go`, with tests in both packages
- [X] T052 [P] [US6] Implement `kubectl admission pause` per `contracts/kubectl.md` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/{admission.go,pause.go}` with `pause_test.go`, and add it to a command group in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` (FR-034, R21)

**Checkpoint**: Quickstart row 12 passes

---

## Phase 6: User Story 3 - One config for all of a team's namespaces (Priority: P2)

**Goal**: One `scope: Team` config covers every namespace of the team, now and later, under a one-time platform grant

**Independent Test**: With the grant, a new `team=payments` namespace is covered from its first request; without it, the config is refused

### Tests for User Story 3

- [X] T053 [P] [US3] Scenarios 1-5 in `test/integration/apiserver/namespacedwebhook/team_test.go`, plus: a namespace admin with `*` in their namespace and a RoleBinding to the grant are both refused; a cluster-admin pausing a relabelled config does not extend coverage; re-saving through replace and server-side apply does; an empty label is refused *(needs 1.39)*

### Implementation for User Story 3

- [X] T054 [US3] Implement team recording in `pkg/registry/admissionregistration/namespacedwebhook/team.go` with `team_test.go` covering every row of the `authorizedTeam` transition table for `data-model.md` `NamespacedValidatingWebhookConfiguration.authorizedTeam`. The check is verb `cover` on `webhookteams/<value>` with an **empty namespace**. A "nothing changed" write is one where webhooks and user metadata are equal, ignoring `managedFields` and `resourceVersion`; otherwise server-side re-saves look like metadata edits. Authorizer or namespace lookup errors never grant (FR-007, FR-008, R5, invariants 5-6)
- [X] T055 [US3] Extend `plugin/pkg/admission/namespacedwebhook/source.go` and `source_test.go` with `byTeam` and the Coverage rules in `data-model.md`: lister with live-GET fallback, label read from the submitted object for Namespace CREATE and UPDATE, home label compared on every request, label lookup skipped when `byTeam` is empty (FR-006, FR-010, R4)
- [X] T056 [US3] Use team recording and accept `scope: Team` in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `strategy_test.go`. Refusals name the missing permission or label key per `contracts/api.md` (depends on T054, T055)
- [X] T057 [US3] Compute `data-model.md` `Status.coveredNamespaces` for team scope in `plugin/pkg/admission/namespacedwebhook/reporter/status.go` and `status_test.go`, updating on namespace label changes and writing only when the count changes (depends on T055)
- [X] T058 [P] [US3] Warn in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and `describe_test.go` when the home label and `authorizedTeam` differ, staying silent if the user cannot read the namespace
  - kubectl does not know the operator's `teamLabelKey`. It warns if no label of the home namespace has the value `authorizedTeam`, which misses the case where only another label has that value.

**Checkpoint**: Quickstart rows 5-7 pass

---

## Phase 7: User Story 4 - Default and inject into the team's workloads (Priority: P2)

**Goal**: Team mutation that platform admission treats exactly like user input

**Independent Test**: A team webhook adds a sidecar and strips a platform-set field; the sidecar is stored and the platform value prevails

### Tests for User Story 4

- [X] T059 [P] [US4] Scenarios 1-5 in `test/integration/apiserver/namespacedwebhook/mutating_test.go`, plus exempt requesters, a patch on DELETE, and an injected sidecar receiving LimitRange defaults *(needs 1.39)*
- [X] T060 [P] [US4] Ordering in `test/integration/apiserver/namespacedwebhook/order_test.go`: against in-tree mutators, NodeRestriction, MAP and cluster webhooks; not called on chain reinvocation; `IfNeeded` reruns only for other namespaced changes; cluster reinvocation counts equal those without team configs (FR-017, invariant 7) *(needs 1.39)*

### Implementation for User Story 4

- [X] T061 [P] [US4] Implement main and status strategies and storage in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/{doc.go,strategy.go}` and `storage/storage.go`, with tests alongside, reusing the shared checks. Same rules as T027, T049 and T056: `data-model.md` `NamespacedMutatingWebhookConfiguration.webhooks`, `data-model.md` `NamespacedMutatingWebhookConfiguration.authorizedTeam`, `data-model.md` `NamespacedMutatingWebhookConfiguration.status`
- [X] T062 [P] [US4] Extend `plugin/pkg/admission/namespacedwebhook/protection.go` and `protection_test.go` with withheld mutation: built-in and operator-listed types with subresources and equivalent resources, and exempt users and groups (FR-018, FR-021)
- [X] T063 [P] [US4] Implement the structural diff in `plugin/pkg/admission/namespacedwebhook/reporter/diff.go` with `diff_test.go`: changed JSON pointers without values, visible truncation at 4 KiB (FR-032)
- [X] T064 [US4] Implement serial mutation in `plugin/pkg/admission/namespacedwebhook/mutating.go` and `dispatcher.go`, with `mutating_test.go`: apply patches and convert between versions, one internal extra round, return at once when `IsReinvoke()`, never call `SetShouldReinvoke()`, bad patches are `InvalidMutation`, `MutationWithheld` makes no call. Until US7, any change to a Namespace object discards the whole response as `NotEnforced` (R1, R15) (depends on T062, T063)
- [X] T065 [US4] Add the mutating informer to `plugin/pkg/admission/namespacedwebhook/source.go`, count both kinds in the config limit, and register the mutating resource and `/status` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`; extend `source_test.go` and `test/integration/etcd/data.go`. One commit: informer and serving must land together (depends on T061, T064)
- [X] T066 [US4] Register `NamespacedMutatingAdmissionWebhook`, on by default, directly after `NamespaceExists` in `pkg/kubeapiserver/options/plugins.go` and `plugins_test.go`; extend the gated rules to the mutating kind in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and its `testdata/`; run `make update` (depends on T065)

**Checkpoint**: Quickstart row 8 passes; T022 and T045 extended to the mutating kind also pass

---

## Phase 8: User Story 5 - Hosted policy engine, own or shared credentials (Priority: P2)

**Goal**: Calls carry a bearer token that can only reach approved destinations

**Independent Test**: A local token works; a shared token works with its approved destination and is never sent to any other

### Tests for User Story 5

- [X] T067 [P] [US5] Scenarios 1-4 in `test/integration/apiserver/namespacedwebhook/credentials_test.go`, including byte-identical refusals for absent and unapproved Secrets, and approval by team value withdrawn when the home namespace is relabelled *(needs 1.39)*
- [X] T068 [P] [US5] Scenario 5 and the credential redirect rows of `contracts/outbound-call.md` as a unit test with recording servers in `plugin/pkg/admission/namespacedwebhook/client/credential_redirect_test.go`: the token never reaches an unapproved host, port or path
- [X] T069 [P] [US5] Leak test in `test/integration/apiserver/namespacedwebhook/leak_test.go`: a server that echoes the token in body, message, warnings and annotations; then scan requester errors, status, events, metrics, audit and API server logs for it in every encoding (FR-026, US2 scenario 4) *(needs 1.39)*

### Implementation for User Story 5

- [X] T070 [P] [US5] Implement the strict declaration parser, consumer check and URL prefix matching from `contracts/access.md` in `plugin/pkg/admission/namespacedwebhook/credentials/policy.go`, free of admission dependencies, with `policy_test.go` covering every listed non-match, unknown keys and invalid JSON (FR-024, R9)
- [X] T071 [P] [US5] Implement the Secret cache in `plugin/pkg/admission/namespacedwebhook/credentials/cache.go` with fake-clock `cache_test.go`: singleflight live GET, 1 min fresh, 10 s negative, hard stop 4 min after the last successful read, one trailing newline trimmed, header-invalid values refused (FR-026, R10)
- [X] T072 [US5] Attach credentials in `plugin/pkg/admission/namespacedwebhook/client/client.go`, extending `client_test.go`: approval re-evaluated for each exact URL before every attempt and redirect, trust roots per the table in `contracts/outbound-call.md`, token passed to the sanitizer, `CredentialUnavailable` without any call when resolution or approval fails (FR-023, FR-025, invariant 4) (depends on T070, T071)
- [X] T073 [US5] Add Secret checks to `pkg/registry/admissionregistration/namespacedwebhook/authz.go` and `authz_test.go`, then remove the temporary refusal of `data-model.md` `Webhook entry.clientConfig.authSecretRef` from `strategy.go` in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/`. Local Secrets need `get`; shared ones need an approving declaration, with one fixed message for every shared refusal (R6). Approval by `teams` uses the `authorizedTeam` this write will store (depends on T072)

**Checkpoint**: Quickstart rows 9-11 pass

---

## Phase 9: User Story 7 - Stamp approved labels on the team's namespaces (Priority: P3)

**Goal**: Team webhooks set operator-approved label keys on Namespaces and nothing else

**Independent Test**: With `cost-center` allowed, a team webhook sets it; when it also lowers the Pod Security level, neither change applies

### Tests for User Story 7

- [X] T074 [P] [US7] Scenarios 1-3 in `test/integration/apiserver/namespacedwebhook/namespace_labels_test.go`: Namespace CREATE and UPDATE, `platform-gitops:namespace-sync` as requester, and warnings plus audit for discarded changes, denials and timeouts *(needs 1.39)*

### Implementation for User Story 7

- [X] T075 [US7] Replace the blanket discard from T064 with the allowed-key check in `plugin/pkg/admission/namespacedwebhook/protection.go` and `mutating.go`: apply to a copy, restore allowed keys, require deep equality, otherwise discard the whole response as `NotEnforced`. `protection_test.go` covers removal of allowed keys, mixed changes, annotations, finalizers and the team label (FR-019, FR-020, R15)

**Checkpoint**: Quickstart row 13 passes

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T076 [P] Guardrail equivalence in `test/integration/apiserver/namespacedwebhook/equivalence_test.go`: submit the same rejected objects with and without hostile team configs, responses and pauses that leave the object unchanged, and compare every guardrail's decision (SC-004) *(needs 1.39)*
- [X] T077 [P] Budget and isolation in `test/integration/apiserver/namespacedwebhook/budget_test.go`: many slow webhooks across both phases, a reinvocation and a conflict retry add at most 30 s; saturated team webhooks do not delay a cluster webhook (FR-027) *(needs 1.39)*
- [X] T078 [P] Add `BenchmarkNoHooks` in `plugin/pkg/admission/namespacedwebhook/benchmark_test.go` with 5,000 configs in other namespaces, for namespace-only and team-scoped configs; confirm it is far below 1 ms (SC-008)
- [ ] T079 [P] Add an e2e test, gated by feature, in `test/e2e/apimachinery/namespaced_webhook.go` using agnhost: enforce, pause, team coverage and sidecar injection *(needs 1.39)*
  - Open: written, vetted and listed by the 1.39 e2e binary, but not run, there is no cluster here. At 1.38 it does not register because the framework rejects an unknown gate.
- [X] T080 Run the unmodified `./test/integration/apiserver/admissionwebhook` and `./test/integration/apiserver/cel` suites and compare with T001
  - Both suites pass (24 and 35 tests).
- [X] T081 Run `make update` and `make verify`; confirm the feature list, `hack/tools/instrumentation/documentation/documentation-list.yaml` and `api/openapi-spec/` are current
  - The generators and verify scripts were run one by one, those which need a clean tree in a committed copy. They pass, with these limits: `golangci-lint` and `shellcheck` ran on the changed packages and scripts only; `verify-boilerplate.sh` complains only about `.specify/scripts/`; `verify-openapi-docs-urls.sh` complains only about dead links which this feature did not add. At 1.38 the gate is unknown, so `api/openapi-spec/` does not contain the new kinds; run `hack/update-openapi-spec.sh` with the bump to 1.39.
- [ ] T082 Run every row of `specs/001-namespaced-admission-webhooks/quickstart.md`, including row 14, and correct the document where it is wrong *(needs 1.39)*
  - Open: rows 1-14 are covered by integration tests which passed at 1.39, except the `ExternalName` Service in row 11, which has only a unit test, and the benchmark takes about 0.5 µs. The manual cluster was not started. `hack/local-up-cluster.sh` needs openssl, which is not installed here.
- [X] T083 Check that the flag help in `pkg/kubeapiserver/options/admission.go` and doc comments in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` cover the plan's "document" risks: `deniedHosts` for TLS-terminating load balancers, URL destinations not using `HTTPS_PROXY`, cluster-admin GitOps accounts passing every check, aggregated API servers. Put the rest in the pull request text, which must disclose AI use and refer the author to `CONTRIBUTING.md`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup -> Foundational -> US1 (MVP) -+-> US2
                                    +-> US6
                                    +-> US3 -> US5 (needs authorizedTeam for team-value approval)
                                    +-> US4 -> US7
US2 -> US5 (redaction)      US3, US6 -> US4 (mutating strategy reuses both)
All stories -> Polish
```

- Every later story extends US1's dispatcher and registry, so none is independent of it. Each is independently testable once its prerequisites are in.
- **US2** can ship with US1; both are P1.
- **US6** needs only US1, apart from T050 and T051, which extend files from US2 (T039, T043, T044).
- **US3** needs US1, apart from T057 and T058, which extend US2 files.
- **US4** needs US3 and US6. Doing it earlier means refusing `scope: Team` and pauses in the mutating strategy as well.
- **US5** needs US2, US3 and US4 as ordered here; without US4, drop the mutating strategy from T073.
- **US7** needs US4, and US3 for coverage of newly created Namespaces.

### External blockers

- The 1.39 version bump (release team) blocks running every *(needs 1.39)* task, and merging the slices that depend on them.
- PM and API-review sign-off on the spec's deviations is needed before slice 2 (T004) merges. It does not block writing code.

### Within a story

Tests, then registry and source, then dispatcher, then plugin registration. Serving a kind and starting its informer land together.

### Pull requests

| Plan slice | Tasks |
|---|---|
| 1 | T003 |
| 2 | T002, T004-T012 |
| 3 | T013-T017 |
| 4 | T018-T035 |
| 5 | T036-T044 |
| 6 | T045-T052 |
| 7 | T053-T058 |
| 8 | T059-T066 |
| 9 | T067-T073 |
| 10 | T074-T075 |
| 11 | T076-T083 |

---

## Parallel Examples

```text
Foundational:  T004, T005, T007, T014, T015            then T010, T011 after their inputs
US1:           T020-T024 together; then T025, T026, T029, T030, T031, T032
US2:           T036, T037; then T038, T039, T040, T043, T044
US6:           T045, T046; then T047, T048, T050, T051, T052, and last T049
US3:           T053; then T054 and T055 (different packages), T058
US4:           T059, T060; then T061, T062, T063
US5:           T067, T068, T069; then T070, T071
US7:           T074 beside T075
Polish:        T076, T077, T078, T079
```

`dispatcher.go`, `source.go`, `validation.go`, `describe.go` and the strategies are edited by several stories. Teams working on different stories at once should expect to rebase there.

---

## Implementation Strategy

### MVP first

1. Phases 1 and 2.
2. Phase 3 (US1): namespace admins can enforce a rule through a Service or allowed URL, with audit. **Stop and validate** with quickstart rows 1-3.
3. Add Phase 4 (US2) before giving it to a design partner. US1 errors name the webhook and category but deliberately withhold remote text, which is safe but not yet helpful.

### Incremental delivery

US6 gives on-call a way out before the blast radius grows, US3 widens coverage, US4 adds mutation, US5 credentials, US7 Namespace labels. Each phase leaves the tree working, with unsupported fields refused.

### Decisions made while generating tasks

- Tests are included because the plan requires them, though the spec does not ask for test-first development.
- US6 is placed ahead of US3-US5; all are P2, and the plan orders it that way.
- The pause annotation is refused until US6, extending the plan's "never accepted and ignored" rule to it.
- Remote text is withheld until US2 rather than shown unsanitized in US1.
- SC-006 (user study), SC-009 and SC-010 (partner measurements) have no tasks, as the plan puts them after release.

---

## Notes

- Commit after each task or logical group; squash review fixes into the commits they fix. No `Co-authored-by:`, `@mentions` or `fixes #` in commit messages.
- Do not mark a task complete on the strength of code that compiles but has not run.
