---

description: "Task list for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input**: Design documents from `/specs/001-namespaced-admission-webhooks/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec defines an Independent Test per story, quickstart.md maps every story to unit/integration scenarios, and the repository's `AGENTS.md` requires relevant tests with each change. Tests are written before the implementation they cover and must fail first. No trivial coverage-only tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Repository rules that apply to every task** (from `AGENTS.md`):

- Never hand-edit generated files (`zz_generated.*`, `generated.pb.go`, OpenAPI, clientsets, listers, informers, apply configurations, `testdata/HEAD`). Regenerate with `make update`.
- Never run `go mod tidy`; no new external modules are needed.
- No `k8s.io/kubernetes` imports from `staging/`.
- Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`.
- Error messages must match the texts fixed in `contracts/api-types.md`, `contracts/runtime-observables.md` and `contracts/kubectl.md`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Kubernetes monorepo, staging-first (see plan.md "Project Structure"):

- API types: `staging/src/k8s.io/api/admissionregistration/v1alpha1/`, internal mirror `pkg/apis/admissionregistration/`
- Runtime (plugins, transport, errors, metrics): `staging/src/k8s.io/apiserver/pkg/`; new subtree `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/` (abbreviated below as `NS/`)
- Registry, flags, printers: `pkg/`; RBAC: `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`
- CLI: `staging/src/k8s.io/kubectl/pkg/`
- Integration tests: `test/integration/apiserver/admissionwebhook/namespaced/` (abbreviated below as `IT/`); e2e: `test/e2e/apimachinery/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and operator settings shared by the registry and both plugins

- [X] T001 Add the `NamespacedAdmissionWebhooks` feature gate (alpha in 1.39, default false) to the versioned gate specs in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` (research.md R14)
- [X] T002 Re-list `genericfeatures.NamespacedAdmissionWebhooks` in `pkg/features/kube_features.go` and regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh` (depends on T001)
- [X] T003 [P] Create the shared `Settings` type with defaults and an `IsExcluded(namespace)` helper in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config/settings.go`, implementing `data-model.md` §8 Operator settings `teamLabel`, `excludedNamespaces`, `maxConfigsPerNamespace`, `deniedCIDRs`; add table tests in `.../namespaced/config/settings_test.go`
- [X] T004 Add the four `--namespaced-admission-webhook-*` flags (names/defaults per `contracts/runtime-observables.md` "kube-apiserver flags") with `AddFlags`, `Validate` (label key syntax, `maxConfigsPerNamespace` ≥1, CIDR parsing) and conversion to `Settings` in new `pkg/kubeapiserver/options/namespacedwebhooks.go` plus `pkg/kubeapiserver/options/namespacedwebhooks_test.go`; wire into the control-plane options `AddFlags`/`Validate`/`Complete` in `pkg/controlplane/apiserver/options/options.go` (depends on T003)
- [X] T005 [P] Add the `WantsNamespacedWebhookSettings` initializer interface in `staging/src/k8s.io/apiserver/pkg/admission/initializer/interfaces.go` and inject `Settings` from the plugin initializer in `pkg/kubeapiserver/admission/initializer.go` (depends on T003)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, shared plugin base and transport guards that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and generated code

- [X] T006 Add `WebhookScope`, `NamespacedValidatingWebhookConfiguration(+List)`, `NamespacedMutatingWebhookConfiguration(+List)`, `NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookClientConfig`, `SecretKeyReference`, `NamespacedWebhookConfigurationStatus`, `WebhookCallError`, `WebhookErrorClass` and the `SideEffectClass`/`ServiceReference` aliases exactly as in `contracts/api-types.md` (tags, proto numbers, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, `+genclient` with status subresource, no `namespaceSelector`/`matchPolicy` per `data-model.md` §2) in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`
- [X] T007 Register the four new kinds in `addKnownTypes` in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` (depends on T006)
- [X] T008 [P] Add the internal mirror types (same set as T006, internal `ReinvocationPolicyType`/`FailurePolicyType`/`SideEffectClass`) in `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go`
- [X] T009 Add `SetDefaults_NamespacedValidatingWebhook`/`SetDefaults_NamespacedMutatingWebhook`/`SetDefaults_ServiceReference` usage in `pkg/apis/admissionregistration/v1alpha1/defaults.go` for `data-model.md` §2 `NamespacedWebhook.failurePolicy`, `NamespacedWebhook.timeoutSeconds`, `NamespacedWebhook.scope`, `NamespacedWebhook.reinvocationPolicy`, `NamespacedWebhook.objectSelector` and `NamespacedWebhookClientConfig.service` (port); cover in `pkg/apis/admissionregistration/v1alpha1/defaults_test.go` (depends on T006, T008)
- [X] T010 Run `make update` to regenerate deepcopy, conversion, defaults, protobuf, clientset/listers/informers, apply configurations, OpenAPI, discovery fixtures and `staging/src/k8s.io/api/testdata/HEAD`; fix any hand-written conversion gaps in `pkg/apis/admissionregistration/v1alpha1/` only if codegen cannot convert (depends on T007, T008, T009)
- [X] T011 [P] Add fuzzer funcs for the new internal types (valid `scope`, `failurePolicy`, `timeoutSeconds`, `reinvocationPolicy` values) in `pkg/apis/admissionregistration/fuzzer/fuzzer.go`; confirm round-trip with `make test WHAT=./pkg/api/testing` (depends on T010)

### Validation and destination evaluation

- [X] T012 [P] Implement denied-address evaluation (loopback, link-local unicast/multicast, unspecified, API server self addresses supplied by caller, operator `deniedCIDRs`, `localhost` host name) in new `staging/src/k8s.io/apiserver/pkg/util/webhook/destination.go` with `destination_test.go`; inputs follow `data-model.md` §8 Operator settings `deniedCIDRs` (FR-005)
- [X] T013 Implement `ValidateNamespacedValidatingWebhookConfiguration[Update]` and `ValidateNamespacedMutatingWebhookConfiguration[Update]` in `pkg/apis/admissionregistration/validation/validation.go` covering `data-model.md` §1 `NamespacedValidatingWebhookConfiguration.metadata` (name) and `NamespacedValidatingWebhookConfiguration.webhooks` (count and name uniqueness), applied identically to the mutating kind, §2 `NamespacedWebhook.name`, `NamespacedWebhook.rules`, `NamespacedWebhook.objectSelector`, `NamespacedWebhook.matchConditions`, `NamespacedWebhook.failurePolicy`, `NamespacedWebhook.timeoutSeconds`, `NamespacedWebhook.sideEffects`, `NamespacedWebhook.admissionReviewVersions`, `NamespacedWebhook.scope`, `NamespacedWebhook.reinvocationPolicy`, §2a `NamespacedWebhookClientConfig.url` (literal-destination check via T012, message per `contracts/api-types.md` "Denied literal destination"), `NamespacedWebhookClientConfig.service`, `NamespacedWebhookClientConfig.caBundle`, `NamespacedWebhookClientConfig.authSecretRef` (name/key syntax only), and status validation for §3 `NamespacedWebhookConfigurationStatus.conditions`/`WebhookCallError.class`; add cases to `pkg/apis/admissionregistration/validation/validation_test.go` (depends on T010, T012)

### Registry and storage

- [X] T014 Create `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` (namespace-scoped, generation bump on spec change, main strategy preserves status except `recordedTeam` which it owns, status strategy copies `data-model.md` §3 `NamespacedWebhookConfigurationStatus.recordedTeam` from the old object, `GetResetFields`, warnings) and enforce `data-model.md` §8 Operator settings `maxConfigsPerNamespace` across both kinds on create via a loopback-client list with the 403 message from `contracts/api-types.md` "Too many configs"; tests in `strategy_test.go` (depends on T013, T003)
- [X] T015 [P] Create the same strategy for the mutating kind in `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/strategy.go` with `strategy_test.go` (depends on T013, T003)
- [X] T016 [P] Create REST storage (main + `status`, short names `nvwc`/`nmwc`, category `api-extensions`, table convertor) in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/storage/storage.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/storage/storage.go` with `storage_test.go` in each (depends on T014, T015)
- [X] T017 Wire both storages into `v1alpha1Storage` independent of the feature gate (research.md R14) and pass `Settings`, the authorizer and a loopback client through `RESTStorageProvider` in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, `pkg/controlplane/apiserver/apis.go` and `pkg/controlplane/instance.go` (depends on T016, T004)
- [X] T018 [P] Add storage-path entries for both resources (`/registry/namespacedvalidatingwebhookconfigurations/<ns>/<name>`, `/registry/namespacedmutatingwebhookconfigurations/<ns>/<name>`) in `test/integration/etcd/data.go` (depends on T010)
- [X] T019 [P] Add table printers (`NAME WEBHOOKS SCOPE PAUSED-UNTIL COVERED AGE`, `SCOPE` as `Namespace`/`Team(<t>)`/`Mixed(<t>)` per `contracts/kubectl.md` "kubectl get columns") in `pkg/printers/internalversion/printers.go` with cases in `printers_test.go` (depends on T010)

### Shared runtime base

- [X] T020 [P] Add both new kinds to the exempt admission-configuration resource list in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/predicates/rules/rules.go` and extend `rules_test.go`; cluster-level webhooks keep intercepting the new kinds (research.md R11)
- [X] T021 [P] Implement the namespaced `WebhookAccessor` (identity `<ns>/<config>/<webhook>`, `matchPolicy` fixed to `Equivalent`, no `namespaceSelector`, client config mapping incl. `NamespacedWebhookClientConfig.service`) in new `NS/accessors.go` with `accessors_test.go` (depends on T010)
- [X] T022 Implement the `CoverageIndex` skeleton in new `NS/index/index.go`: informers on both kinds, copy-on-write snapshot swapped atomically, `byNamespace` entries for `Namespace`-scope webhooks (`data-model.md` §7), excluded-namespace short-circuit via `Settings.IsExcluded`, empty-snapshot fast path; table tests in `NS/index/index_test.go` (depends on T021, T003)
- [X] T023 Add opt-in transport hooks to `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go`: a no-redirect `RoundTripper` returning typed `ErrRedirectNotFollowed{StatusCode, Location}` and a guarded dialer that resolves, rejects any denied IP via T012 (incl. Service endpoint IPs) and dials the checked IP literal through the delegate (egress selector preserved, TLS `ServerName` unchanged); cluster webhook clients must be unaffected; tests in `client_test.go` (depends on T012)
- [X] T024 Implement the shared plugin base in new `NS/generic/webhook.go`: feature-gate no-op, `WantsNamespacedWebhookSettings`, informer/lister wiring, exemptions from research.md R11 (webhook config/policy kinds, Namespace DELETE, cluster-scoped non-`namespaces`, `namespaces` subresources, excluded namespaces, `WantsExcludedAdmissionResources`), isolated `ClientManager` with empty `AuthenticationInfoResolver` but the shared `AuthenticationInfoResolverWrapper` and `ServiceResolver`, and the T023 transport hooks; tests in `NS/generic/webhook_test.go` (depends on T005, T022, T023)

**Checkpoint**: API serves both kinds, configs can be stored and validated, plugin base compiles — user story implementation can now begin

---

## Phase 3: User Story 1 - Team registers a validating webhook for its own namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace `admin` creates an `nvwc` in their namespace; matching requests there (from anyone, incl. `system:masters`) are validated by the team endpoint; nothing outside the namespace reaches it; cluster-level rejections still win.

**Independent Test**: quickstart.md §2 scenarios 1, 2, 3, 13, 14, 16 — `admin`-only user creates the config; labelled Pod rejected in `payments-prod` with prefix `payments-prod/<config>/<webhook>:`; same Pod in `identity-prod` admitted with 0 requests at the test server.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T025 [P] [US1] Integration test harness (in-process apiserver with gate on, `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`, `webhook/testing` HTTPS server recording requests per namespace) in new `IT/main_test.go` and `IT/harness_test.go`
- [X] T026 [P] [US1] Integration tests for quickstart scenarios 1 (admin-only create, rejection prefix, cross-namespace isolation), 2 (`system:masters`), 3 (cluster VWC rejects, namespaced allows) in `IT/validating_test.go` (depends on T025)
- [X] T027 [P] [US1] Integration tests for scenarios 13 (writes to nvwc/nmwc/VWC/MWC not intercepted), 14 (Namespace DELETE proceeds with dead `Fail` webhook) and 16 (`https://127.0.0.1/` write rejected; host resolving to `169.254.169.254` fails with `DestinationDenied`) in `IT/exemptions_test.go` (depends on T025)

### Implementation for User Story 1

- [X] T028 [P] [US1] Add the rejection formatter `<ns>/<config>/<webhook>: <message>` (code clamped ≥400) in new `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors/namespaced.go` with `namespaced_test.go` (research.md R16)
- [X] T029 [US1] Implement the `NamespacedValidatingAdmissionWebhook` plugin and parallel dispatcher in new `NS/validating/plugin.go` and `NS/validating/dispatcher.go`: resolve applicable entries from the index, match `rules`/`objectSelector`/`matchConditions`, build `admission.k8s.io/v1` AdmissionReview via the existing `request` package (FR-018), enforce `sideEffects` dry-run rule, apply `failurePolicy`, use T028 for rejections, and add the audit annotation `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` = `{"allowed":…,"mutated":false}`; unit tests in `NS/validating/dispatcher_test.go` (depends on T024, T028)
- [X] T030 [US1] Enforce the own-namespace case of `data-model.md` §2a `NamespacedWebhookClientConfig.service` (Service in the config's namespace accepted; non-matching namespace rejected with the `contracts/api-types.md` "Service in other team" message; excluded namespaces always rejected) in both strategies `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/strategy.go` and `.../namespacedmutatingwebhookconfiguration/strategy.go`, extending their `strategy_test.go` (same-team targets come in US2)
- [X] T031 [US1] Register `NamespacedValidatingAdmissionWebhook` immediately after `ValidatingAdmissionWebhook` and before `ResourceQuota`, default-on, in `pkg/kubeapiserver/options/plugins.go`; update `plugins_test.go` ordering expectations (depends on T029)
- [X] T032 [P] [US1] Grant `create, update, patch, delete, deletecollection` on both resources to `system:aggregate-to-admin` and `get, list, watch` on both resources and `/status` to `system:aggregate-to-view`, only when the gate is enabled, nothing to `edit`, nothing on `webhookteams`, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; regenerate fixtures with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy` (FR-030)
- [X] T033 [P] [US1] Implement `kubectl create namespacedvalidatingwebhookconfiguration|nvwc` and `namespacedmutatingwebhookconfiguration|nmwc` with the flags and client-side checks in `contracts/kubectl.md` in new `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook.go` with `create_namespacedwebhook_test.go`; register in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

**Checkpoint**: User Story 1 is functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - One config covers all of a team's namespaces (Priority: P1)

**Goal**: A writer holding the one-time `register` grant on `webhookteams/<team>` creates a `Team`-scoped config that covers every non-excluded namespace with that team label, including new ones, and follows relabels.

**Independent Test**: quickstart.md §2 scenarios 4, 5, 6 — no grant → 403 naming `webhookteams`; with grant, a namespace created after the config is covered on its first request (20/20); relabel `checkout`→`billing` UPDATE reaches both teams' webhooks, afterwards only `billing`.

### Tests for User Story 2 ⚠️

- [X] T034 [P] [US2] Strategy authz unit tests (grant missing/present, superuser short-circuit, re-check on `recordedTeam` mismatch, no team label → 422, excluded config namespace + `Team` → rejected, per-team limit, same-team Service target) in new `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/authz_test.go`
- [X] T035 [P] [US2] Index unit tests for `byTeam`, demotion on label mismatch (`TeamLabelMismatch`), old∪new labels on Namespace UPDATE, Namespace CREATE using the new object's labels, live-GET fallback on lister NotFound in `NS/index/team_test.go`
- [X] T036 [P] [US2] Integration tests for scenarios 4, 5 (loop 20×, 100% hit on the first request incl. the Namespace CREATE itself) and 6 in `IT/team_test.go` (depends on T025)

### Implementation for User Story 2

- [X] T037 [US2] Implement the team-scope grant check (`register` on `admissionregistration.k8s.io/webhookteams`, resourceName `<team>`, cluster scope; `rbacregistry.EscalationAllowed` short-circuit; message per `contracts/api-types.md` "Team scope without grant") in new `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/authz.go` and `pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/authz.go`, triggered per `data-model.md` §4 (research.md R4)
- [X] T038 [US2] In both strategies, set/clear `data-model.md` §3 `NamespacedWebhookConfigurationStatus.recordedTeam` from the config namespace's `data-model.md` §8 Operator settings `teamLabel` at write time; reject `NamespacedWebhook.scope` = `Team` when the namespace has no team label or is excluded (§1 validation); enforce the per-team limit of 10 `Team` configs (§4) with the `contracts/api-types.md` messages in `.../namespacedvalidatingwebhookconfiguration/strategy.go` and `.../namespacedmutatingwebhookconfiguration/strategy.go` (depends on T037)
- [X] T039 [US2] Extend `data-model.md` §2a `NamespacedWebhookClientConfig.service` acceptance to non-excluded namespaces carrying the same team label value (namespace GET at write time) in both strategies `.../strategy.go` (depends on T038)
- [X] T040 [US2] Extend the index in `NS/index/index.go` with `byTeam` keyed by `recordedTeam`, demotion to `byNamespace` plus a `TeamLabelMismatch`/`ConfigNamespaceExcluded` reason when the config namespace's label no longer matches or is excluded, Namespace informer handlers, and a per-config covered-namespace count for later status reporting (depends on T035)
- [X] T041 [US2] Implement request-time team label resolution in `NS/generic/coverage.go`: Namespace CREATE → new labels; Namespace UPDATE → old ∪ new team values (FR-011); otherwise namespace lister with the existing `namespace.Matcher` live-GET fallback (no fail-open); union `byNamespace[ns]` with `byTeam[v]` (depends on T040)

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - On-call unblocks the team's deploys (Priority: P1)

**Goal**: `kubectl admission pause -n <ns> <config> --for=15m` stops calls to that config's webhooks only, within 10 s, and the pause expires by itself; writes > 30 min or in the past are rejected.

**Independent Test**: quickstart.md §2 scenario 7 — hanging endpoint fails the apply; after pause the apply succeeds ≤10 s; cluster VWC still rejects; 31m and past times rejected; calls resume after expiry.

### Tests for User Story 3 ⚠️

- [X] T042 [P] [US3] Validation unit tests for the pause annotation (unparseable, ≤ now, > now+30m with 5 s skew allowance, unchanged stale value accepted, removal accepted) using an injectable clock in `pkg/apis/admissionregistration/validation/validation_test.go`
- [X] T043 [P] [US3] Unit tests for `kubectl admission pause` (`--for` bounds and error text, both-kinds ambiguity, not-found, merge patch body, output line) in new `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`
- [X] T044 [P] [US3] Integration test for scenario 7 (fake clock for expiry; also asserts the pause update itself is not intercepted by a namespaced webhook) in `IT/pause_test.go` (depends on T025)

### Implementation for User Story 3

- [X] T045 [US3] Validate the `data-model.md` §6 Pause annotation `admission.k8s.io/paused-until` on add/change only in `ValidateNamespaced*WebhookConfigurationUpdate`/create paths of `pkg/apis/admissionregistration/validation/validation.go`, with the `contracts/api-types.md` "Pause out of range" message (research.md R9)
- [X] T046 [US3] Store the parsed `pausedUntil` per entry in `NS/index/index.go` and skip paused entries (`now < pausedUntil`) at resolution in `NS/generic/coverage.go` using an injectable clock; other configs and cluster-level controls are unaffected (depends on T045)
- [X] T047 [P] [US3] Add the ALPHA gauge `apiserver_admission_namespaced_webhook_paused{namespace,config}` (deleted with the config) in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go` and set it from the index in `NS/index/index.go` (depends on T046)
- [X] T048 [US3] Implement the `admission` command group and `pause` subcommand per `contracts/kubectl.md` (JSON merge patch, UTC RFC 3339 second precision, `--type`, help text documenting `kubectl annotate … admission.k8s.io/paused-until-`) in new `staging/src/k8s.io/kubectl/pkg/cmd/admission/admission.go` and `pause.go`; register under "Advanced Commands" in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`

**Checkpoint**: All P1 stories (US1–US3) are functional — this is the minimum safe release

---

## Phase 6: User Story 4 - Developer and team can see why a webhook rejected or failed (Priority: P2)

**Goal**: Errors name `<ns>/<config>/<webhook>` and the failure class/status/≤1 KiB body; the config status shows the last failure without body text; repeated failures raise events; metrics are published.

**Independent Test**: quickstart.md §2 scenario 8 — reject message, HTTP 401 `token expired`, closed port, untrusted cert, 302 each produce the contract text; `status.lastError` has class + status and no body; events after 3 failures.

### Tests for User Story 4 ⚠️

- [X] T049 [P] [US4] Unit tests for every failure class text in `contracts/runtime-observables.md` "Error messages", 1024-byte UTF-8-safe truncation and control-character escaping in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors/namespaced_test.go`
- [X] T050 [P] [US4] Unit tests for the coalescing status writer (≤1 flush/10 s/config, body never stored, `recordedTeam` untouched) and the event limiter (≥3 failures in 60 s, then ≤1/60 s per webhook) in new `NS/status/writer_test.go` and `NS/status/events_test.go`
- [X] T051 [P] [US4] Integration test for scenario 8 including `failurePolicy: Ignore` warning header and `failed-open.namespaced-webhook.admission.k8s.io/...` audit annotation, `view` user reading status in `IT/diagnostics_test.go` (depends on T025)

### Implementation for User Story 4

- [X] T052 [US4] Add failure formatters and a classifier producing `data-model.md` §3 `WebhookCallError.class` values from raw responses (`rest.Result.Raw()`/`StatusCode()`), `ErrRedirectNotFollowed`, timeouts, TLS and dial errors in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors/namespaced.go` (research.md R16)
- [X] T053 [US4] Use T052 in `NS/validating/dispatcher.go` for every failed call, emit the `failurePolicy: Ignore` warning and `failed-open` audit annotation, and report outcomes to the status writer and metrics (depends on T052, T054, T056)
- [X] T054 [P] [US4] Implement the coalescing status writer (status-subresource merge patch via loopback client) maintaining `data-model.md` §3 `NamespacedWebhookConfigurationStatus.lastCallTime`, `NamespacedWebhookConfigurationStatus.lastError` (`WebhookCallError.webhook`, `WebhookCallError.class`, `WebhookCallError.httpStatus`, `WebhookCallError.time`; no body text), `NamespacedWebhookConfigurationStatus.coveredNamespaces` (from the index count), `NamespacedWebhookConfigurationStatus.observedGeneration` and `NamespacedWebhookConfigurationStatus.conditions` (`Ready` with reasons from §3, including `TeamLabelMismatch`/`ConfigNamespaceExcluded` from T040 and `Paused` from T046) in new `NS/status/writer.go`
- [X] T055 [P] [US4] Implement rate-limited `WebhookTimeout`/`WebhookCallFailed` Warning events on the config (`reportingController=kube-apiserver`, identity/class/status only) in new `NS/status/events.go`
- [X] T056 [P] [US4] Add ALPHA metrics `apiserver_admission_namespaced_webhook_admission_duration_seconds` and `apiserver_admission_namespaced_webhook_rejection_count` with the labels in `contracts/runtime-observables.md`, deleting series on config deletion, in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go` with `metrics_test.go`
- [X] T057 [US4] Start the status writer and event recorder from the plugin base in `NS/generic/webhook.go` (depends on T054, T055)
- [X] T058 [P] [US4] Implement describers for both kinds (paused-until with "expired" marker, recorded team, covered namespaces, `Ready` condition, last call/error, per-webhook details with auth Secret as `<ns>/<name>:<key>` only, events) per `contracts/kubectl.md` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with `describe_test.go`

**Checkpoint**: Failures are self-diagnosable from the error, status, events and metrics

---

## Phase 7: User Story 5 - Team mutating webhook sets team defaults (Priority: P2)

**Goal**: `nmwc` webhooks run after all cluster-level mutation, `IfNeeded` reinvocation works across both sets, and all validation sees the final object.

**Independent Test**: quickstart.md §2 scenario 9 — stored Pod has both `a=platform` and the injected container; cluster VWC saw the container; `IfNeeded` cluster MWC reinvoked once.

### Tests for User Story 5 ⚠️

- [X] T059 [P] [US5] Unit tests for the namespaced mutating dispatcher (patch apply, `reinvocationPolicy`, audit key prefixes not colliding with cluster keys) in new `NS/mutating/dispatcher_test.go`
- [X] T060 [P] [US5] Integration test for scenario 9 plus a namespaced mutation rejected by cluster VWC/PSA (US5-3) in `IT/mutating_test.go` (depends on T025)

### Implementation for User Story 5

- [X] T061 [US5] Factor patch application and the patch/mutation audit annotator (parameterised key prefix) out of `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go` without behaviour change for cluster webhooks; existing `dispatcher_test.go` must pass unchanged
- [X] T062 [US5] Implement the `NamespacedMutatingAdmissionWebhook` plugin and sequential dispatcher in new `NS/mutating/plugin.go` and `NS/mutating/dispatcher.go`: own reinvocation-context key, `IsOutputChangedSinceLastWebhookInvocation` handling, audit keys `mutation.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` (Metadata) and `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` (Request), per-call annotation, rejection/failure formatting, status/metrics/events reporting as in T053 (depends on T061, T024)
- [X] T063 [US5] Register `NamespacedMutatingAdmissionWebhook` immediately after `MutatingAdmissionWebhook`, default-on, in `pkg/kubeapiserver/options/plugins.go` and update `plugins_test.go` (depends on T062)

**Checkpoint**: Team mutation works on top of platform mutation

---

## Phase 8: User Story 7 - Team calls a hosted policy service with a bearer token (Priority: P2)

**Goal**: `authSecretRef` sends `Authorization: Bearer <value>`; the writer must be able to `get` the Secret; the value never leaks.

**Independent Test**: quickstart.md §2 scenario 11 — own-namespace Secret header present; granted other-namespace Secret write OK; ungranted `kube-system` → 403 naming Secret; token absent from status, events, error text, `/metrics`, audit log.

### Tests for User Story 7 ⚠️

- [X] T064 [P] [US7] Strategy authz tests for Secret `get` (new ref, changed ref, unchanged ref skips check, defaulted namespace) in `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/authz_test.go` and `.../namespacedmutatingwebhookconfiguration/authz_test.go`
- [X] T065 [P] [US7] Token cache tests (60 s TTL, singleflight, one trailing newline trimmed, missing Secret/key → `CredentialUnavailable` naming `<ns>/<name>` and key only) in new `NS/credentials/cache_test.go`
- [X] T066 [P] [US7] Integration test for scenario 11 including a grep-style leak check over status, events, error text, `/metrics` and the audit log, and Secret rotation picked up (fake clock) in `IT/credentials_test.go` (depends on T025)

### Implementation for User Story 7

- [X] T067 [US7] Default `data-model.md` §2a `NamespacedWebhookClientConfig.authSecretRef` namespace to the config namespace and add the Secret `get` check (message per `contracts/api-types.md` "Secret not readable") when a ref is new or changed in `.../namespacedvalidatingwebhookconfiguration/authz.go`, `.../namespacedmutatingwebhookconfiguration/authz.go` and both `strategy.go` (research.md R5)
- [X] T068 [P] [US7] Implement `SecretTokenCache` (loopback client GET, per-key 60 s TTL, singleflight, no Secret informer) in new `NS/credentials/cache.go`
- [X] T069 [US7] Inject the bearer token per outgoing request (never in `rest.Config` or client-cache keys) in `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go`, mapping cache errors to class `CredentialUnavailable` (depends on T068)

**Checkpoint**: Hosted policy services are usable without credential exposure

---

## Phase 9: User Story 6 - Team stamps metadata on its own Namespace objects (Priority: P3)

**Goal**: Namespaced mutating webhooks may only change non-reserved labels/annotations on Namespace objects.

**Independent Test**: quickstart.md §2 scenario 10 — `cost-center` stored; `pod-security.kubernetes.io/enforce` and `team` patches refused as `PatchForbidden` under `failurePolicy`.

### Tests for User Story 6 ⚠️

- [X] T070 [P] [US6] Unit tests for the Namespace patch guard (allowed key, `kubernetes.io`/`k8s.io` and subdomains, configured team label, removal, non-metadata field change such as `spec.finalizers`) in new `NS/mutating/namespaceguard_test.go`
- [X] T071 [P] [US6] Integration test for scenario 10 with the GitOps service account as requester in `IT/namespace_mutation_test.go` (depends on T025)

### Implementation for User Story 6

- [X] T072 [US6] Implement the pre/post Namespace comparison guard (research.md R15) using `data-model.md` §8 Operator settings `teamLabel` in new `NS/mutating/namespaceguard.go`
- [X] T073 [US6] Apply the guard after each patch on `namespaces` CREATE/UPDATE in `NS/mutating/dispatcher.go`; on violation discard the patch and fail with class `PatchForbidden` naming the key or field, then apply `failurePolicy` (depends on T072, T062)

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Per-request cap, gate-off behaviour, performance, e2e and verification

- [X] T074 Implement the deterministic per-request cap (mutating configs then validating configs, each sorted by `<ns>/<name>`, count rule-matching webhooks, skip whole configs over 20, later smaller configs may fit, reinvocations not recounted) in new `NS/index/cap.go` with `cap_test.go`, and apply it in `NS/validating/dispatcher.go` and `NS/mutating/dispatcher.go` with one warning per skipped config (text per `contracts/runtime-observables.md`) and the `SkippedByRequestLimit` condition via the status writer (FR-033, research.md R8)
- [X] T075 [P] Integration test for scenario 12 (3 configs × 10 webhooks) in `IT/cap_test.go`
- [X] T076 [P] Integration test for scenario 15 (gate off: configs readable/editable, no calls, `Ready=False/FeatureDisabled`) in `IT/featuregate_test.go`; set the `FeatureDisabled` condition once from `NS/generic/webhook.go`
- [X] T077 [P] Add `BenchmarkNoConfigs` asserting the no-config path is a single snapshot load with 0 allocations in new `NS/generic/webhook_bench_test.go` (SC-007)
- [X] T078 [P] Add alpha e2e `[Feature:NamespacedAdmissionWebhooks]` covering quickstart scenarios 1, 5, 7 and 11 in new `test/e2e/apimachinery/namespaced_webhook.go`
- [X] T079 Run `make update` then `hack/verify-codegen.sh`, `hack/verify-openapi-spec.sh`, `hack/verify-api-groups.sh`, `hack/verify-featuregates.sh`, `hack/verify-boilerplate.sh` and `hack/verify-golangci-lint.sh`; fix findings in hand-written files only
- [X] T080 Run every command in `specs/001-namespaced-admission-webhooks/quickstart.md` §1–§3 and record any deviation from expected results in that file
- [X] T081 Split the work into the seven-PR series from plan.md "Constitution Check" (API+codegen; registry+RBAC; transport+errors; plugins; status/events/metrics; kubectl; e2e), each compiling and tested on its own, and list the eight **[PRD change]** items from spec.md for KEP/API review in the first PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3–9)**: All depend on Foundational
- **Polish (Phase 10)**: T074 needs US1 and US5 dispatchers; T076 needs T054; the rest need the stories they exercise

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. Provides the integration harness (T025) used by every later IT task.
- **US2 (P1)**: After Foundational; runtime coverage is exercised through the US1 validating plugin (T029). Strategy work (T037–T039) is independent of US1.
- **US3 (P1)**: After Foundational; runtime skip is observable through the US1 plugin. kubectl work (T048) is independent.
- **US4 (P2)**: After US1 (extends `NS/validating/dispatcher.go`). Status reasons from US2/US3 are surfaced when those stories are present; absent reasons are simply never set.
- **US5 (P2)**: After Foundational; independent of US1 code apart from shared base and error formatter (T028).
- **US7 (P2)**: Strategy/cache after Foundational; T069 touches both dispatchers so needs US1 and US5 (or only US1 if mutating is not yet built — then repeat for mutating when US5 lands).
- **US6 (P3)**: Requires US5 (mutating dispatcher).

Completion order: Setup → Foundational → US1 → (US2 ∥ US3) → US4 → US5 → US7 → US6 → Polish

### Within Each User Story

- Tests are written first and must fail
- Validation/strategy before runtime
- Runtime before plugin registration
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T003 alongside T001/T002; T005 once T003 lands
- Foundational: T008 ∥ T006/T007; T011, T018, T019, T021 ∥ after T010; T012 and T020 any time; T015 ∥ T014
- US1: T025–T027 tests ∥; T028, T032, T033 ∥ with each other
- US2: T034–T036 ∥; strategy track (T037–T039) ∥ index track (T040–T041)
- US3: T042–T044 ∥; T048 ∥ with T045–T047
- US4: T049–T051 ∥; T054, T055, T056, T058 ∥
- US7: T064–T066 ∥; T068 ∥ T067
- Polish: T075–T078 ∥

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Integration tests for scenarios 1, 2, 3 in test/integration/apiserver/admissionwebhook/namespaced/validating_test.go"
Task: "Integration tests for scenarios 13, 14, 16 in test/integration/apiserver/admissionwebhook/namespaced/exemptions_test.go"

# Independent implementation pieces, together:
Task: "Rejection formatter in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors/namespaced.go"
Task: "admin/view aggregation in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "kubectl create nvwc|nmwc in staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook.go"
```

## Parallel Example: User Story 2

```bash
Task: "Team grant + recordedTeam + limits in pkg/registry/admissionregistration/namespaced*webhookconfiguration/{authz.go,strategy.go}"
Task: "byTeam index + demotion in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index/index.go"
```

## Parallel Example: User Story 4

```bash
Task: "Status writer in .../webhook/namespaced/status/writer.go"
Task: "Event limiter in .../webhook/namespaced/status/events.go"
Task: "Metrics in staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go"
Task: "Describers in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1, 2, 3, 13, 14, 16
5. Gate stays off by default, so the MVP can merge without user impact

US1 alone is a demonstrable MVP, but spec.md marks US3 as required to ship together with US1 (teams with `Fail` webhooks need self-service recovery). Treat **US1 + US3** as the minimum *releasable* alpha, and **US1 + US2 + US3** as the full P1 scope.

### Incremental Delivery

1. Setup + Foundational → API and storage ready
2. US1 → validate → MVP demo
3. US2 + US3 → validate → P1 complete (alpha release candidate)
4. US4 → diagnosability
5. US5 → mutation; US7 → hosted engines; US6 → Namespace stamping
6. Polish → cap, gate-off, benchmark, e2e, verify

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Dev A US1 → US4; Dev B US2 (strategy + index); Dev C US3 (validation + kubectl) → US5 → US6; Dev D US7 strategy/cache
3. Merge in the PR order from T081

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- `NS/` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`; `IT/` = `test/integration/apiserver/admissionwebhook/namespaced/`
- Decision recorded here (no stakeholder available): test tasks are included because the spec's Independent Tests, quickstart.md and `AGENTS.md` all call for them
- Decision recorded here: FR-033 (per-request cap) is not tied to one story and lives in Polish (T074); runtime remains bounded by `timeoutSeconds` until it lands
- Decision recorded during implementation: the gate and `+k8s:prerelease-lifecycle-gen:introduced` use **1.38**, not 1.39, because `DefaultKubeBinaryVersion` in this tree is 1.38; a 1.39 alpha gate could not be enabled and a 1.39 API would not be served at the current emulation version
- Decision recorded during implementation: `v1alpha1.ServiceReference` is a distinct struct with the same JSON/proto shape as `v1.ServiceReference` instead of a type alias; with the alias, conversion-gen either could not convert it or created an import cycle between the v1 and v1alpha1 internal conversion packages
- Decision recorded during implementation: write-time authorization (team grant, Secret `get`) and the per-namespace/per-team limits run in the registry `BeginCreate`/`BeginUpdate` hooks so they answer with HTTP 403 as `contracts/api-types.md` requires; field-level problems (missing team label, Service in another team, excluded namespace) answer with 422
- Decision recorded during implementation: updates that leave every webhook unchanged (for example setting the pause annotation) skip team re-authorization and keep `status.recordedTeam`, so on-call can always pause a configuration
- Decision recorded during implementation: the team-grant and Secret checks shared by both kinds live in one package, `pkg/registry/admissionregistration/namespacedwebhook/checks.go`, instead of two `authz.go` copies; both strategies and their `authz_test.go` files call it
- Decision recorded during implementation: the destination policy has a test-only allowlist (`config.AllowedDestinationsForTesting`, not exposed as a flag) so integration tests can call a webhook server on loopback; production code never sets it
- Decision recorded during implementation: the call-time DNS half of quickstart scenario 16 (hostname resolving to 169.254.169.254) is covered by `TestRestrictedTransport` with a fake resolver, because an in-process integration test cannot control DNS; pause expiry (scenario 7) is covered by index unit tests with a fake clock for the same reason
- Decision recorded during implementation: each plugin writes status, events and the paused gauge only for configurations of its own kind, so the two plugins never patch the same object; both compute the per-request cap from the same snapshot and therefore agree on skips
- PR series (T081; nothing is committed in this working tree, the split is by file so each step compiles and tests on its own):
  1. **API + codegen**: `staging/src/k8s.io/api/admissionregistration/v1alpha1/{types,register}.go`, `pkg/apis/admissionregistration/{types,register}.go`, `v1alpha1/defaults*.go`, fuzzer, `pkg/api/testing/*`, feature gate files, all `zz_generated.*`/`generated.*`/client-go/applyconfiguration output, `api/` OpenAPI and discovery, `staging/src/k8s.io/api/testdata/HEAD/*Namespaced*`, `test/compatibility_lifecycle/reference/*`. Description lists the eight **[PRD change]** items from spec.md "Assumptions & Decisions": team grant (FR-009), pause scope (FR-023), Secret `get` (FR-015), no redirects (FR-017), destination limits and same-team Service targets (FR-004/005), Namespace mutation limits (FR-022), audited namespaced patches (FR-028), body excerpts not stored (FR-024/025)
  2. **Registry + validation + RBAC**: `pkg/apis/admissionregistration/validation/*`, `pkg/registry/admissionregistration/{namespacedwebhook,namespaced*webhookconfiguration}/**`, `rest/storage_apiserver.go`, `pkg/controlplane/**`, `pkg/kubeapiserver/options/namespacedwebhooks*.go`, options wiring/tests, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/**`, printers, `test/integration/etcd/data.go`
  3. **Transport guards + errors**: `staging/src/k8s.io/apiserver/pkg/util/webhook/{destination,client}*.go`, `.../plugin/webhook/errors/namespaced*.go`, `.../predicates/rules/*`, `.../namespaced/config/*`
  4. **Plugins**: `.../namespaced/{accessors,doc}.go`, `index/`, `generic/`, `validating/`, `mutating/`, the T061 refactor of `.../webhook/mutating/{dispatcher,reinvocationcontext}.go`, admission initializer changes, `pkg/kubeapiserver/options/plugins*.go`, `pkg/kubeapiserver/admission/*`, `cmd/kube-apiserver/app/server.go`, `test/integration/apiserver/admissionwebhook/namespaced/`
  5. **Status, events, metrics, credentials**: `.../namespaced/{status,credentials}/`, `.../admission/metrics/metrics.go` (if split from PR 4, PR 4 carries no-op stubs; simpler to merge 4 and 5 if reviewers agree)
  6. **kubectl**: `staging/src/k8s.io/kubectl/pkg/cmd/{create/create_namespacedwebhook*,admission/,cmd.go,create/create.go}`, `pkg/describe/*`
  7. **e2e**: `test/e2e/apimachinery/namespaced_webhook.go`, `test/e2e/feature/feature.go`
- Decision recorded during implementation (T079): `hack/verify-codegen.sh` refuses to run on an uncommitted working tree, and this step must not commit. It was replaced by rerunning `hack/update-codegen.sh` and confirming the tree was byte-identical afterwards. `hack/update-openapi-spec.sh`, `verify-api-groups`, `verify-featuregates` and `verify-boilerplate` were run directly; the boilerplate script flags only the untracked Spec Kit `.specify/` scripts. `verify-golangci-lint` was run on the changed packages: 0 issues
- SC-002, SC-003 and SC-008 are adoption/usability outcomes and have no in-repo tasks (research.md R17)
- Commit after each task or logical group; squash fixes into the commits they fix
