---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (receiver-http, rest-json, cli, callback-payload), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing) and SC-002, SC-003, SC-005 require unit and `JenkinsRule` tests, and the repository requires tests with changes. Write each story's tests first and see them fail before implementing.

**Organization**: Tasks are grouped by user story (US1–US10 from spec.md) so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to
- Paths are relative to the repository root.

## Path Conventions

- Main code: `core/src/main/java/jenkins/webhooks/`, CLI in `core/src/main/java/hudson/cli/`
- Views and messages: `core/src/main/resources/jenkins/webhooks/`
- Unit tests: `core/src/test/java/jenkins/webhooks/`
- Integration tests: `test/src/test/java/jenkins/webhooks/`
- Field constraints are defined in `specs/001-inbound-webhook-triggers/data-model.md` and cited below as `data-model.md Entity.field`; do not duplicate them in code comments.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared resources

- [X] T001 Create package `jenkins.webhooks` with `core/src/main/java/jenkins/webhooks/package-info.java` (`@Restricted(NoExternalUse.class)` per repository conventions) and the empty resource directory `core/src/main/resources/jenkins/webhooks/` with `Messages.properties`
- [X] T002 [P] Create the test packages `core/src/test/java/jenkins/webhooks/` and `test/src/test/java/jenkins/webhooks/` with a shared test helper `test/src/test/java/jenkins/webhooks/WebhookTestSupport.java` (create a job, create a hook, compute HMAC signatures per contracts/receiver-http.md, POST a delivery, wait for the queue to drain)
- [X] T003 [P] Add the kill-switch flag `WebhookFeature.isEnabled()` in `core/src/main/java/jenkins/webhooks/WebhookFeature.java`, reading system property `jenkins.webhooks.WebhookRootAction.enabled` (default `true`) through `SystemProperties.getBoolean` (research D15)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, persistence, security primitives and the receive-and-process pipeline skeleton that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `Preset` enum (`GITHUB, GITLAB, BITBUCKET_CLOUD, GENERIC`) with signature header, event header, delivery-ID header, default ref path and default mappings (`BRANCH`, `GIT_SHA`, `SENDER`) per contracts/receiver-http.md and FR-021/FR-022, in `core/src/main/java/jenkins/webhooks/Preset.java`; `data-model.md Hook.preset` is immutable after creation
- [X] T005 [P] Implement `JsonPathSubset` (recursive-descent parser for `$`, `.name`, `[n]`, `['name']`, evaluated on `net.sf.json`; `validate(String)` throws with a form-displayable message) in `core/src/main/java/jenkins/webhooks/JsonPathSubset.java` (research D12, FR-022)
- [X] T006 [P] Implement `GlobMatcher` (`*`, `**`, `?` to an anchored, quoted regex; no user regex) in `core/src/main/java/jenkins/webhooks/GlobMatcher.java` (research D12); semantics per `data-model.md Hook.refPattern`
- [X] T007 [P] Implement `SignatureVerifier` (HMAC-SHA256 `sha256=<hex>` check, GitLab token check, `MessageDigest.isEqual` constant-time compare, malformed header returns false) in `core/src/main/java/jenkins/webhooks/SignatureVerifier.java` (FR-011, research D8)
- [X] T008 [P] Unit tests for `JsonPathSubset`, `GlobMatcher` and `SignatureVerifier` (valid/invalid paths, ReDoS-safe globs, constant-time compare, malformed headers) in `core/src/test/java/jenkins/webhooks/JsonPathSubsetTest.java`, `GlobMatcherTest.java`, `SignatureVerifierTest.java`
- [X] T009 Implement the `Hook` model (all fields and enforced constraints from `data-model.md Hook.id`, `Hook.name`, `Hook.preset`, `Hook.secret`, `Hook.events`, `Hook.refPattern`, `Hook.mappings`, `Hook.alsoStart`, `Hook.callbackUrl`, `Hook.enabled`, `Hook.createdBy`, `Hook.createdAt`, `Hook.editedBy`, `Hook.editedAt`; secure ID generation; `Mapping` nested class; no `owner` field) in `core/src/main/java/jenkins/webhooks/Hook.java`
- [X] T010 Implement `WebhookJobProperty` (`JobProperty<Job<?,?>>` applicable to all jobs, XStream aliases, ignores any `owner` element in imported XML, 20-hook cap per data-model.md "Constraints", descriptor `newInstance` returns the existing property so the generic form never wipes it, hidden from the generic form) in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java` (depends on T009; research D2, FR-001, FR-052)
- [X] T011 Implement `HookState` and `HookOwnership` (`<jobDir>/webhooks/state.xml` via `XmlFile`; `data-model.md HookState.hookId`, `HookState.owner`, `HookState.activity` capped per that definition, `HookState.pendingCallbacks`; `HookOwnership` is the only writer of the owner) in `core/src/main/java/jenkins/webhooks/HookState.java` and `HookOwnership.java` (research D3)
- [X] T012 Implement the in-memory hook-ID to job index (`ConcurrentHashMap`, rebuilt at `InitMilestone.JOB_CONFIG_ADJUSTED`, kept current by `ItemListener`/`Saveable` events, rename-safe; rejects imported IDs that are malformed or not unique per `data-model.md Hook.id`) in `core/src/main/java/jenkins/webhooks/HookIndex.java` (depends on T010; research D8)
- [X] T013 [P] Implement `Delivery`, `DeliveryOutcome` and nested types (`data-model.md Delivery.id`, `Delivery.seq`, `Delivery.receivedAt`, `Delivery.sourceIp`, `Delivery.event`, `Delivery.headers`, `Delivery.query`, `Delivery.body`, `Delivery.state`, `Delivery.outcome`, `Delivery.reason`, `Delivery.mappedParameters`, `Delivery.builds`, `Delivery.skipped`, `Delivery.redeliveryOf`, `Delivery.requestedBy`, `Delivery.callback`; `RejectedAttempt` fields) in `core/src/main/java/jenkins/webhooks/Delivery.java` and `DeliveryOutcome.java`
- [X] T014 Implement `DeliveryStore` (one XML file per delivery under `<jobDir>/webhooks/<hookId>/deliveries/<seq>.xml`, monotonic `seq`, per-hook serialized trimming, lightweight header-only listing, `rejected/` store capped per `data-model.md RejectedAttempt` with no body and no headers, credential headers dropped at write time per research D7) in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` (depends on T013; research D11, FR-038)
- [X] T015 [P] Implement `DeliveryView` DTO (the single read path for UI, REST and CLI; renders credential headers `X-Hub-Signature*`, `X-Gitlab-Token`, `X-Jenkins-Signature`, `Authorization`, `Cookie` as `[redacted]`; applies a second deny-list pass on read; never carries secrets) in `core/src/main/java/jenkins/webhooks/DeliveryView.java` (research D7)
- [X] T016 [P] Implement `WebhookCause` (`hookName`, `deliveryId`, `sourceIp`, `ownerId`, optional `redeliveredBy`; localized short description "Started by webhook *name* (delivery *id*) from *source IP*"; `description.jelly`) in `core/src/main/java/jenkins/webhooks/WebhookCause.java` and `core/src/main/resources/jenkins/webhooks/WebhookCause/description.jelly` (FR-065, research D6)
- [X] T017 [P] Implement `WebhookSettings extends GlobalConfiguration` holding `data-model.md WebhookSettings.workers`, `WebhookSettings.historySize`, `WebhookSettings.callbackTimeoutSeconds` with defaults, `doCheck*` range validation and `Jenkins.ADMINISTER` in `core/src/main/java/jenkins/webhooks/WebhookSettings.java` (no config page yet; that is US10)
- [X] T018 Implement `DeliveryQueue` (`ThreadPoolExecutor` over `ArrayBlockingQueue(10000)` sized by `WebhookSettings.workers`, wrapped with `ContextResettingExecutorService` and `ErrorLoggingExecutorService`; `offer()` failure signals queue-full; pool recreated when the worker setting changes; startup recovery per the `Delivery.state` transitions in data-model.md) in `core/src/main/java/jenkins/webhooks/DeliveryQueue.java` (depends on T014, T017; research D9, FR-060)
- [X] T019 Implement `DeliveryProcessor` skeleton: load the delivery and hook at processing time, mark `PROCESSING`, record a final outcome with `reason` (required for every non-`TRIGGERED` outcome per `data-model.md Delivery.reason`), mark `DONE`; stub hooks for filter/map/start added by the stories, in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (depends on T018)
- [X] T020 [P] Implement `WebhookCrumbExclusion` for `/webhook/` in `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java` (research D8, FR-016)

**Checkpoint**: Foundation ready, user story implementation can begin.

---

## Phase 3: User Story 1 - Create a hook and get builds from pushes (Priority: P1) 🎯 MVP

**Goal**: A job owner creates a hook (URL plus one-time secret); a correctly signed delivery returns `202` and starts a build; bad secrets, unknown hooks and disabled hooks behave per spec.

**Independent Test**: Create a GitHub hook for `push`, send a correctly signed `push`; a build starts and the sender receives `202` with a delivery ID.

### Tests for User Story 1

- [X] T021 [P] [US1] Receiver test in `test/src/test/java/jenkins/webhooks/WebhookReceiverTest.java`: `202` with `{"delivery":...}` for a valid signature on each preset, `403` for missing/wrong/malformed signature (recorded `rejected`, no build), `404` unknown hook, `405` non-POST, `413` over 5 MB, `503` with `Retry-After` when the queue is full (and the record removed), disabled hook `202` with outcome `disabled`, no crumb needed
- [X] T022 [P] [US1] Hook lifecycle test in `test/src/test/java/jenkins/webhooks/WebhookHookLifecycleTest.java`: create returns the secret once and later views/XML/API never contain it, regenerate invalidates the old secret at once, GitLab accepts a user-supplied secret, a 21st hook is refused, names are unique, `config.xml` round-trip keeps hooks (encrypted secret)

### Implementation for User Story 1

- [X] T023 [US1] Implement `WebhookRootAction` (`UnprotectedRootAction` at `webhook`, `POST /webhook/<id>/`; look up the index, read at most 5 MB + 1 bytes, verify the signature for the preset, extract the delivery ID per FR-015 or generate one, handle GitHub form-encoded `payload=`, write the `received` record, enqueue, answer per contracts/receiver-http.md; unknown hook `404`, no job or user disclosure; `404` when the feature is switched off) in `core/src/main/java/jenkins/webhooks/WebhookRootAction.java` (depends on T007, T012, T014, T018, T020)
- [X] T024 [US1] Implement hook creation/regeneration logic in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java` as the `TransientActionFactory<Job>` and action serving `webhooks`: `create`, `<hookName>/configure`, `enable`, `disable`, `delete`, `regenerate-secret` as `@RequirePOST` with `Item.CONFIGURE`; validates `data-model.md Hook.name`, `Hook.events`, `Hook.mappings` (via `JsonPathSubset`), `Hook.callbackUrl`; generated secret returned once in the POST response; owner set by `HookOwnership` for the creator; activity entries per FR-006; Read-level `api/json` for hooks without secrets (depends on T010, T011, T005)
- [X] T025 [P] [US1] Create the Webhooks page Jelly views (list, add/edit form with preset picker, one-time secret panel with copy button, owner at top, activity log, help text including the signed-`curl` example for Generic and the "payloads are visible to Read users" and "query string is not signed" notes) in `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly`, `hook.jelly`, `newHook.jelly`, `secret.jelly`, and `help-*.html`
- [X] T026 [P] [US1] Add i18n strings for the Webhooks page and receiver messages in `core/src/main/resources/jenkins/webhooks/Messages.properties`
- [X] T027 [US1] Implement the start path in `DeliveryProcessor`: for an enabled hook, start the hook's own job with a `CauseAction(new WebhookCause(...))` as the owner (`ACL.as2(user.impersonate2())`), record the started build on the delivery; `disabled` hooks record outcome `disabled` with reason and start nothing, in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (depends on T016, T019, T011; research D4, D5)
- [X] T028 [US1] Add the Webhooks sidebar entry (visible with Read) and wire `WebhookJobAction.getIconFileName/getUrlName/getDisplayName` per existing job pages in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java`

**Checkpoint**: US1 works end to end and is independently testable (MVP).

---

## Phase 4: User Story 2 - Filter events and map the payload to parameters (Priority: P1)

**Goal**: Events and ref pattern filter deliveries with recorded reasons; JSONPath mappings and query parameters fill build parameters.

**Independent Test**: A `push` for `refs/heads/feature/x` to a hook limited to `refs/heads/main` builds nothing and records the reason; one for `main` builds with `BRANCH` and `GIT_SHA`.

### Tests for User Story 2

- [X] T029 [P] [US2] Unit test `ParameterMapper` in `core/src/test/java/jenkins/webhooks/ParameterMapperTest.java`: 4 KB truncation by characters, query precedence, unresolved paths left unset and flagged, only job-defined parameter names applied, reserved `callback_url`
- [X] T030 [P] [US2] Integration test in `test/src/test/java/jenkins/webhooks/WebhookFilterMappingTest.java`: event filtered, ref filtered with the exact reason text from spec US2 scenario 2, invalid JSON filtered with reason "body is not valid JSON" and `202`, GitHub form-encoded body signed over the raw body, Generic default event `trigger`, per-preset ref extraction (GitHub, GitLab merge request, Bitbucket, Generic), query beats mapping, undefined parameters dropped

### Implementation for User Story 2

- [X] T031 [US2] Implement `ParameterMapper` (apply `data-model.md Hook.mappings` and preset defaults; query values override; truncate values to 4 KB; build `ParametersAction` only from the target job's `ParametersDefinitionProperty` names; record `Delivery.mappedParameters` with `source` and `resolved`) in `core/src/main/java/jenkins/webhooks/ParameterMapper.java` (research D5)
- [X] T032 [US2] Add filtering to `DeliveryProcessor`: event check against `data-model.md Hook.events`, ref check with `GlobMatcher` against the preset's ref path and `data-model.md Hook.refPattern`, invalid JSON handling, each `FILTERED` outcome with a specific reason (FR-024); integrate `ParameterMapper` into the start path, in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (depends on T027, T031)
- [X] T033 [P] [US2] Add events, ref pattern and mapping rows (with save-time JSONPath validation message) to the hook form in `core/src/main/resources/jenkins/webhooks/WebhookJobAction/hook.jelly` and `newHook.jelly`, plus `doCheckPath`/`doCheckRefPattern` in `WebhookJobAction.java`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Developers debug and redeliver (Priority: P1)

**Goal**: Read users see per-hook deliveries with reasons and the redacted raw request beside mapped parameters; Build users can redeliver; history is bounded and durable.

**Independent Test**: A read-only user sees a filtered delivery's reason and raw request; a Build user redelivers it as `<id>-r1`.

### Tests for User Story 3

- [X] T034 [P] [US3] Unit tests for `DeliveryStore` ring buffer and `DeliveryView` redaction in `core/src/test/java/jenkins/webhooks/DeliveryStoreTest.java` and `DeliveryViewTest.java` (trim at history size, rejected cap and no eviction of real deliveries, credential headers never on disk and `[redacted]` in views)
- [X] T035 [P] [US3] Integration test in `test/src/test/java/jenkins/webhooks/WebhookDeliveriesTest.java`: Read user sees all outcomes and reasons, headers redacted in UI/JSON, Read-only user cannot redeliver (UI, API) while a Build user can, redelivery ID `<original>-r<n>` with `redeliveryOf` and `requestedBy`, redelivering a `rejected` delivery refused, history survives restart (`JenkinsSessionExtension`)

### Implementation for User Story 3

- [X] T036 [US3] Add the `deliveries` endpoints to `WebhookJobAction.java` (or a nested `DeliveriesAction`): `GET <hookName>/deliveries/api/json?limit=&before=` (Read, via `DeliveryView`) and `POST <hookName>/deliveries/<id>/redeliver` (`Item.BUILD`, `@RequirePOST`) per contracts/rest-json.md
- [X] T037 [US3] Implement redelivery in `DeliveryProcessor`/`DeliveryStore`: create a new delivery `<original>-r<n>` from the stored one, skip the signature check, run the standard filter/map/start path with the owner checks, record `redeliveryOf`, `requestedBy` and `WebhookCause.redeliveredBy`, in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (FR-037)
- [X] T038 [P] [US3] Create the Deliveries tab Jelly views (per hook list with time, source IP, event, ID, outcome, linked builds, callback outcome; expandable detail with headers, query, body beside mapped parameters; Redeliver button only for users with Build and not for `rejected`) in `core/src/main/resources/jenkins/webhooks/WebhookJobAction/deliveries.jelly` and `delivery.jelly`, with strings in `Messages.properties`
- [X] T039 [US3] Enforce history trimming against `data-model.md WebhookSettings.historySize` and restart recovery in `DeliveryStore`/`DeliveryQueue` (re-enqueue `RECEIVED`, mark `PROCESSING` as `INTERRUPTED` unless builds were already recorded) in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` and `DeliveryQueue.java`

**Checkpoint**: US1–US3 (all P1 stories) complete.

---

## Phase 6: User Story 4 - One delivery starts several jobs (Priority: P2)

**Goal**: A delivery starts the hook's job plus each also-start job.

**Independent Test**: A hook with three also-start jobs and one delivery yields four builds with the same `BRANCH` and `GIT_SHA`.

### Tests for User Story 4

- [X] T040 [P] [US4] Integration test in `test/src/test/java/jenkins/webhooks/WebhookAlsoStartTest.java`: four builds start; a missing, invisible or non-buildable job is skipped with the generic "not found or not permitted" reason while others start; an editor without Build on an added job is refused (`400`/`403`); each job only gets parameters it defines

### Implementation for User Story 4

- [X] T041 [US4] Extend the start path in `DeliveryProcessor` to resolve each `data-model.md Hook.alsoStart` job through `Jenkins.get().getItemByFullName(name, Job.class)` inside the owner's `ACL.as2` context, check `Item.BUILD`, start with job-specific parameters, and record `Delivery.builds` and `Delivery.skipped` (generic reason), in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (FR-005, FR-041, FR-063)
- [X] T042 [US4] Validate on save that the editing user has `Item.BUILD` on each added `data-model.md Hook.alsoStart` job (FR-043) in `WebhookJobAction.java`, and add the also-start field to `hook.jelly`/`newHook.jelly`

**Checkpoint**: US4 works independently of US5–US10.

---

## Phase 7: User Story 5 - Team-owned hooks run as a stable owner (Priority: P2)

**Goal**: Builds run as the hook owner with delivery-time permission checks; ownership cannot be assigned to someone else by any path.

**Independent Test**: A creates a hook, B edits its filter, a delivery still builds as A; B takes ownership and later builds run as B.

### Tests for User Story 5

- [X] T043 [P] [US5] Integration test in `test/src/test/java/jenkins/webhooks/WebhookOwnershipTest.java`: owner unchanged on edit by another Configure user and logged in the activity log; builds carry the `WebhookCause` and run as the owner; owner without Build, deleted or disabled owner, or owner failing the `SecurityRealm` lookup skips the job with a recorded reason and no fallback identity; Take ownership refused without Build; owner element in imported `config.xml`, CLI, REST, Job DSL-style `updateByXml` ignored/rejected; hook imported without a state entry is adopted or ownerless and runs nothing until Take ownership; non-owner changes to also-start, callback URL or mapping appear in the activity log with field names only
- [X] T044 [P] [US5] Permission-matrix test (SC-003) in `test/src/test/java/jenkins/webhooks/WebhookPermissionMatrixTest.java`: Read-only, Build, Configure-without-Build, Administer, removed/disabled owner against every endpoint in the permission matrix in data-model.md; no actor causes a build they could not start with Build Now

### Implementation for User Story 5

- [X] T045 [US5] Implement owner re-resolution in `DeliveryProcessor`: `User.getById(owner, false)`, confirm existence with the `SecurityRealm` (`loadUserByUsername2`), absent `data-model.md HookState.owner` means the hook runs nothing with a recorded reason; no fallback identity, in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (research D4)
- [X] T046 [US5] Implement the `ItemListener.onCreated/onUpdated` adoption logic and "ignore imported owner" handling in `core/src/main/java/jenkins/webhooks/HookOwnership.java`: an unknown hook ID adopts the acting real user only if they have Build on the job, else stays ownerless (research D3, FR-042)
- [X] T047 [US5] Add `POST <hookName>/take-ownership` (`Item.CONFIGURE` plus `Item.BUILD`) in `WebhookJobAction.java`, and record `ownership-taken`; add the button and owner display to `hook.jelly`
- [X] T048 [US5] Record activity entries (`edited` with changed field names only, never values) for every save path in `WebhookJobProperty`/`WebhookJobAction`, and reject any owner supplied in input with `400` (`data-model.md HookState.activity`; FR-006, SC-009)

**Checkpoint**: US5 works; the G3 security boundary is covered by tests.

---

## Phase 8: User Story 6 - Result callback to the sender (Priority: P2)

**Goal**: Exactly one result callback after all started builds finish, to a same-origin URL, with retries and stored outcome.

**Independent Test**: A Generic delivery with a same-origin `callback_url` yields exactly one result `POST` to a test receiver, and its response is shown on the delivery.

### Tests for User Story 6

- [X] T049 [P] [US6] Unit tests for the origin rule, redirect hops and result aggregation in `core/src/test/java/jenkins/webhooks/CallbackServiceTest.java` (non-http(s), differing scheme/host/port, no configured URL, worst-result ordering from contracts/callback-payload.md)
- [X] T050 [P] [US6] Integration test with a local HTTP server in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java`: one callback for two builds, retries on 5xx/connection error (3 attempts) but not on 4xx, foreign-origin URL ignored with a recorded `note`, redirect to a foreign origin refused, no callback when nothing started or no URL, aborted build reported as `ABORTED`, pending callback survives restart, status/latency/4 KB excerpt stored

### Implementation for User Story 6

- [X] T051 [US6] Implement `CallbackService` (URL selection and origin rule from `data-model.md Hook.callbackUrl`, `ProxyConfiguration.open` with `setInstanceFollowRedirects(false)` and manual redirects up to 5 applying the origin rule per hop, timeout from `data-model.md WebhookSettings.callbackTimeoutSeconds`, 3 attempts with 1 s/4 s/16 s back-off on 5xx/IOException, response excerpt ≤ 4 KB per `data-model.md Delivery.callback`, runs on `jenkins.util.Timer`) in `core/src/main/java/jenkins/webhooks/CallbackService.java` (research D13)
- [X] T052 [US6] Implement `CallbackRunListener` (`onCompleted`, `onDeleted`) updating `HookState.pendingCallbacks` (`data-model.md HookState.pendingCallbacks`, `PendingCallback.waitingFor`) and sending once when `waitingFor` is empty; re-evaluate pending callbacks after restart in `core/src/main/java/jenkins/webhooks/CallbackRunListener.java`
- [X] T053 [US6] Register a `PendingCallback` in `DeliveryProcessor` after builds start (callback URL chosen and validated then; mapped `callback_url` default `$.callback_url` for Generic; none if no builds started) in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`
- [X] T054 [P] [US6] Show the callback outcome on the Deliveries tab and add the callback URL field to the hook form in `core/src/main/resources/jenkins/webhooks/WebhookJobAction/delivery.jelly` and `hook.jelly`

**Checkpoint**: US6 works independently.

---

## Phase 9: User Story 7 - Retries never double-deploy (Priority: P2)

**Goal**: A repeated accepted delivery ID is recorded as `duplicate` atomically and starts nothing.

**Independent Test**: The same signed delivery with the same ID sent twice, including concurrently, runs builds once.

### Tests for User Story 7

- [X] T055 [P] [US7] Integration test in `test/src/test/java/jenkins/webhooks/WebhookDuplicateTest.java`: sequential and concurrent duplicates start once (SC-005, many threads), a `rejected` attempt with ID X does not make genuine X a duplicate, generated IDs never collide, an ID evicted from history is no longer a duplicate, `202` always returned

### Implementation for User Story 7

- [X] T056 [US7] Implement the atomic claim in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` and `DeliveryStore.java`: per-hook `ConcurrentHashMap<String,Boolean>` bounded to the history size, `putIfAbsent` after the signature check and before any scheduling, rebuilt at load from accepted deliveries only, loser recorded as `DUPLICATE` with a reason per `data-model.md Delivery.outcome` (research D10, FR-025)

**Checkpoint**: US7 works independently.

---

## Phase 10: User Story 8 - Migrate from "Trigger builds remotely" (Priority: P3)

**Goal**: A banner converts the old token into a Generic hook without touching the old trigger.

**Independent Test**: Convert a job with a token; the new hook accepts deliveries signed with the token and the old URL still works.

### Tests for User Story 8

- [X] T057 [P] [US8] Integration test in `test/src/test/java/jenkins/webhooks/ConvertRemoteTokenTest.java`: banner only for Configure users on jobs with `getAuthToken() != null`, conversion requires Build, hook is Generic with the token as secret and the user as owner, old trigger still works, warning and Regenerate secret offered

### Implementation for User Story 8

- [X] T058 [US8] Implement `ConvertRemoteTokenAction` (`TransientActionFactory`, `@RequirePOST` `convert-remote-token`, `Item.CONFIGURE` plus `Item.BUILD`, creates a Generic hook per `data-model.md Hook.secret` and `Hook.preset`, owner via `HookOwnership`) with its banner and response panel Jelly in `core/src/main/java/jenkins/webhooks/ConvertRemoteTokenAction.java` and `core/src/main/resources/jenkins/webhooks/ConvertRemoteTokenAction/`
- [X] T059 [P] [US8] Update the old trigger's help to point at Webhooks in `core/src/main/resources/hudson/model/AbstractProject/help-authToken.html` (FR-062)

**Checkpoint**: US8 works independently.

---

## Phase 11: User Story 9 - Automate via CLI, REST API, and configuration as code (Priority: P3)

**Goal**: CLI commands and JSON endpoints that honour the permission matrix and never expose secrets.

**Independent Test**: Create a hook by CLI, see the secret once, list it, fetch deliveries as JSON, delete it.

### Tests for User Story 9

- [X] T060 [P] [US9] CLI tests with `CLICommandInvoker` in `test/src/test/java/hudson/cli/WebhookCommandsTest.java`: create prints URL and secret once, list never shows a secret (text and json), delete needs Configure, redeliver needs Build and prints the new delivery ID, `--secret` only for gitlab, `--also-start` needs Build on each job, exit codes per contracts/cli.md
- [X] T061 [P] [US9] REST/config round-trip test in `test/src/test/java/jenkins/webhooks/WebhookRestAndConfigTest.java`: Read-only user can list hooks and fetch deliveries (redacted), create/delete refused without Configure, `config.xml` export/re-import keeps hooks and the encrypted secret with the owner rule intact, `400` for bad JSONPath, 21st hook and supplied owner

### Implementation for User Story 9

- [X] T062 [P] [US9] Implement `ListWebhooksCommand` and `CreateWebhookCommand` in `core/src/main/java/hudson/cli/ListWebhooksCommand.java` and `CreateWebhookCommand.java` (`@Extension`, hidden when the feature is off, per contracts/cli.md; reuse the creation logic from `WebhookJobAction`, extracted to a shared service if needed)
- [X] T063 [P] [US9] Implement `DeleteWebhookCommand` and `RedeliverWebhookCommand` in `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` and `RedeliverWebhookCommand.java`
- [X] T064 [US9] Add `@ExportedBean` DTOs for hooks (no secret field) and complete the JSON endpoints in `WebhookJobAction.java` per contracts/rest-json.md (`GET api/json`, `GET <hookName>/api/json` with owner and activity)

**Checkpoint**: US9 works independently.

---

## Phase 12: User Story 10 - Administrators tune and can disable the feature (Priority: P3)

**Goal**: Admin settings, startup kill switch and metrics.

**Independent Test**: Starting with the switch off removes the UI, CLI, API and receiver (`404`) while hooks are retained.

### Tests for User Story 10

- [X] T065 [P] [US10] Integration test in `test/src/test/java/jenkins/webhooks/WebhookAdminTest.java`: kill switch off gives no Webhooks links, CLI commands hidden, receiver and API `404`, stored hooks retained when re-enabled; non-administrators cannot read or change settings; out-of-range values for `data-model.md WebhookSettings.workers`, `WebhookSettings.historySize`, `WebhookSettings.callbackTimeoutSeconds` are rejected with a message; metrics endpoint is Administer-only

### Implementation for User Story 10

- [X] T066 [US10] Add the settings form (`config.jelly`, help files, `doCheck*` messages) for `WebhookSettings` under Manage Jenkins → System → Webhooks, and the listener that recreates the pool on worker change, in `core/src/main/resources/jenkins/webhooks/WebhookSettings/config.jelly` and `core/src/main/java/jenkins/webhooks/WebhookSettings.java`
- [X] T067 [P] [US10] Implement `WebhookMetrics` (counters per outcome per minute bucket, receiver latency histogram, queue depth, delivery-to-build-start time, callback success rate) and the Administer-only `GET /manage/webhooks/metrics` JSON in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` (research D15, FR-064)
- [X] T068 [US10] Instrument `WebhookRootAction`, `DeliveryQueue`, `DeliveryProcessor` and `CallbackService` with `WebhookMetrics` (including unknown-hook and queue-full counts) in the respective files under `core/src/main/java/jenkins/webhooks/`
- [X] T069 [US10] Make every entry point honour `WebhookFeature.isEnabled()` (job action factories return nothing, CLI commands hidden, root action `404`, convert banner hidden, listeners no-op) across `core/src/main/java/jenkins/webhooks/` and `core/src/main/java/hudson/cli/*Webhook*Command.java`

**Checkpoint**: All user stories complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story quality

- [X] T070 [P] Performance test of the receiver at 50 deliveries/s checking p99 ≤ 200 ms (FR-017, SC-006) in `test/src/test/java/jenkins/webhooks/WebhookReceiverLoadTest.java`
- [X] T071 [P] Secret-leak sweep (SC-009): test that no secret or signature appears in logs, pages, JSON, CLI output or exported XML after create/regenerate/deliver in `test/src/test/java/jenkins/webhooks/WebhookSecretLeakTest.java`
- [X] T072 [P] Verify the webhook cause renders in build and pipeline "started by" views in `test/src/test/java/jenkins/webhooks/WebhookCauseTest.java` (FR-065)
- [X] T073 Add `@since TODO` tags, `@Restricted` annotations and license headers across `core/src/main/java/jenkins/webhooks/` and `core/src/main/java/hudson/cli/*Webhook*Command.java`; run `mvn -pl core,test spotless:check` and fix formatting
- [X] T074 Review for FR-063: confirm no long queue lock is held while scheduling and that workers use only ordinary `Queue.schedule2` in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`
- [X] T075 Run the quickstart validation in `specs/001-inbound-webhook-triggers/quickstart.md` (automated checks and the manual `curl` flows) and fix any gap found

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phase 3–12)**: depend on Foundational
  - US1 is the base: US2–US10 extend `DeliveryProcessor`/`WebhookJobAction`, so start them after US1's T027 and T024
  - Priority order: US1 → US2 → US3 (P1), then US4–US7 (P2), then US8–US10 (P3)
- **Polish (Phase 13)**: after the desired stories are done

### User Story Dependencies

- **US1 (P1)**: after Foundational. No other story needed.
- **US2 (P1)**: after US1 (extends the start path).
- **US3 (P1)**: after US1; redelivery (T037) reuses US2's filter/map path.
- **US4 (P2)**: after US1; independent of US2/US3.
- **US5 (P2)**: after US1; independent of the others.
- **US6 (P2)**: after US1 (needs started builds); URL mapping uses US2's mapper for `callback_url` but a query-supplied URL works without it.
- **US7 (P2)**: after US1.
- **US8 (P3)**: after US1 (creates a hook).
- **US9 (P3)**: after US1 (reuses hook creation) and US3 (redeliver).
- **US10 (P3)**: after Foundational; T068 needs the instrumented classes (US1, US6).

### Within Each Story

- Tests first (they must fail), then models, processor logic, endpoints, views.
- Tasks that edit `DeliveryProcessor.java` or `WebhookJobAction.java` are not marked [P] against each other; do them in task order.

### Parallel Opportunities

- Phase 2: T004–T008, T013, T015–T017, T020 are independent files.
- Within a story, the test tasks and the Jelly/i18n tasks are [P].
- After US1, US4, US5, US6, US7 and US8 can run in parallel by different developers if the shared-file edits are merged in order.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Receiver test in test/src/test/java/jenkins/webhooks/WebhookReceiverTest.java"
Task: "Hook lifecycle test in test/src/test/java/jenkins/webhooks/WebhookHookLifecycleTest.java"

# Views and messages together:
Task: "Webhooks page Jelly views in core/src/main/resources/jenkins/webhooks/WebhookJobAction/"
Task: "i18n strings in core/src/main/resources/jenkins/webhooks/Messages.properties"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: US1
4. **Stop and validate**: signed delivery gives `202` and a build; bad secret gives `403` and no build
5. Demo

### Incremental Delivery

1. Setup + Foundational
2. US1 → MVP
3. US2 and US3 complete the P1 set (usable and debuggable)
4. US4–US7 (P2): multi-job, owner security boundary, callbacks, duplicates. Ship US5 and US7 before any wide rollout since they carry the security guarantees (G3, SC-005).
5. US8–US10 (P3): migration, automation, admin
6. Polish

### Parallel Team Strategy

After Foundational and US1: Developer A takes US2 then US3; B takes US5 then US7; C takes US6; D takes US4 then US8. Merge edits to `DeliveryProcessor.java` in task order.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- The `[Story]` label maps each task to its user story for traceability
- Constrained fields are cited to `data-model.md` by `Entity.field`; the canonical definitions there win
- Commit after each task or logical group
