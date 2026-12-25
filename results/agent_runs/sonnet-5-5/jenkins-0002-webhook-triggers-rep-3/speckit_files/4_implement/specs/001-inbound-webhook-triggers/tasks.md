---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R15), data-model.md, contracts/ (http-receiver, rest-api, cli, callback), quickstart.md

**Tests**: Included. plan.md (Constitution Check) and research.md R15 require test-first work on security-critical paths, so test tasks precede implementation within each story. Write each test first and confirm it fails.

**Organization**: Tasks are grouped by user story (US1–US9 from spec.md) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story (US1…US9). Setup, Foundational and Polish tasks carry no story label
- Every task names exact file paths

## Path Conventions

- Production code: `core/src/main/java/jenkins/webhook/` (abbreviated `W/` below, with CLI in `W/cli/`)
- Views and messages: `core/src/main/resources/jenkins/webhook/` (abbreviated `R/`)
- Unit tests: `core/src/test/java/jenkins/webhook/` (abbreviated `CT/`)
- Integration tests (`JenkinsRule`): `test/src/test/java/jenkins/webhook/` (abbreviated `IT/`)
- `data-model.md` citations use the form `data-model.md` `Entity.field`, for example `data-model.md` `Hook.secret`. Constraints are defined there and not repeated in this file.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared test support

- [X] T001 Create the `jenkins.webhook` package skeleton with `package-info.java` (`@since TODO`, `@Restricted(NoExternalUse.class)` conventions) in `core/src/main/java/jenkins/webhook/package-info.java`, and empty `Messages.properties` in `core/src/main/resources/jenkins/webhook/Messages.properties`
- [X] T002 [P] Create shared test support (helper to create a job with a hook, compute HMAC signatures per preset, post deliveries over HTTP, wait for builds) in `test/src/test/java/jenkins/webhook/WebhookTestSupport.java`
- [X] T003 [P] Create shared unit-test fixtures (sample GitHub/GitLab/Bitbucket/Generic payloads and headers) in `core/src/test/java/jenkins/webhook/Payloads.java`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, storage, feature switch, settings and the hook index that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `WebhookFeature` startup switch reading `jenkins.webhook.enabled` (default true) per R13/FR-038 in `W/WebhookFeature.java`
- [X] T005 [P] Implement `WebhookConfiguration` (`GlobalConfiguration`, administer-only) with fields and ranges from `data-model.md` `WebhookConfiguration.workers`, `WebhookConfiguration.historySize`, `WebhookConfiguration.callbackTimeoutSeconds` and `WebhookConfiguration.allowedCallbackDestinations` in `W/WebhookConfiguration.java`
- [X] T006 [P] Implement `HookHistoryEntry` (types `CREATED`, `EDITED(fields)`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`; who, when) per `data-model.md` `Hook.history` in `W/HookHistoryEntry.java`
- [X] T007 [P] Implement `PayloadPath` parser/evaluator for the restricted grammar (`$`, `.name`, `[n]`, `["name"]`, 4 KB value truncation helper) per R8/FR-015 and `data-model.md` `Hook.mapping`, with unit test `CT/PayloadPathTest.java`, in `W/PayloadPath.java`
- [X] T008 [P] Implement the `Preset` enum as a data table (secret header form, event header, delivery-ID header, ref extractors, default mappings, event lists) per R9 and `data-model.md` `Hook.preset`, with unit test `CT/PresetTest.java` (including cross-preset signature rejection inputs), in `W/Preset.java`
- [X] T009 [P] Implement glob matcher (`*`, `**`, `?`) for ref patterns per R9 and `data-model.md` `Hook.refPattern`, with unit test `CT/RefGlobTest.java`, in `W/RefGlob.java`
- [X] T010 Implement `Hook` model honouring `data-model.md` `Hook.id`, `Hook.name`, `Hook.preset`, `Hook.secret`, `Hook.events`, `Hook.refPattern`, `Hook.mapping`, `Hook.alsoStart`, `Hook.callbackUrl`, `Hook.enabled`, `Hook.owner`, `Hook.creator` and `Hook.history`; secret never exported (`@Exported` omits it), plus ID generation and secret generation (depends on T006–T009) in `W/Hook.java`
- [X] T011 Implement `Delivery` record with the `Outcome` enum and all fields of `data-model.md` `Delivery.id`, `Delivery.hookId`, `Delivery.event`, `Delivery.headers`, `Delivery.query`, `Delivery.body`, `Delivery.outcome`, `Delivery.reason`, `Delivery.mappedParameters`, `Delivery.targets`, `Delivery.callback` and `Delivery.redeliveryOf`, as `@ExportedBean` with redaction-aware getters, in `W/Delivery.java`
- [X] T012 [P] Write failing `DeliveryStoreTest` (file layout, trim to history size, separate rejected ring with metadata only, header redaction before first write per FR-024, seen-id 7-day pruning, atomic `putIfAbsent` under many threads, pending markers) in `CT/DeliveryStoreTest.java`
- [X] T013 Implement `DeliveryStore` (one XML file per delivery via `XmlFile`, `rejected/` ring, trimming, `seen-ids` per `data-model.md` `SeenIds`, `pending/` marker per `data-model.md` "Pending marker", Base64 for non-UTF-8 bodies) per R5–R7 (depends on T011, T012) in `W/DeliveryStore.java`
- [X] T014 Implement `WebhookProperty` (`JobProperty` holding up to 20 hooks, `Secret` serialization, validation of `data-model.md` `Hook.name` uniqueness within the job) and its `R/WebhookProperty/config.jelly` (depends on T010) in `W/WebhookProperty.java`
- [X] T015 Implement the in-memory hook index `hookId → job full name` rebuilt by `ItemListener` events and at load, including refusal of a `data-model.md` `Hook.id` already registered to another job (D10/R14), in `W/HookIndex.java`
- [X] T016 [P] Implement `WebhookCause` (`hookName`, `deliveryId`, `sourceIp`, `getShortDescription()`) with `R/WebhookCause/description.jelly`/`summary.jelly` per FR-021 and `data-model.md` "WebhookCause" in `W/WebhookCause.java`
- [X] T017 [P] Implement `WebhookMetrics` (`LongAdder` counters, latency summaries for FR-040) in `W/WebhookMetrics.java`
- [X] T018 Add i18n keys used by the foundational classes in `R/Messages.properties` and the admin settings view with help in `R/WebhookConfiguration/config.jelly` and `R/WebhookConfiguration/help-workers.html`, `help-historySize.html`, `help-callbackTimeoutSeconds.html`, `help-allowedCallbackDestinations.html`

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Connect a forge to a job with one URL and one secret (Priority: P1) 🎯 MVP

**Goal**: Create a hook on a job, authenticate signed deliveries per preset, answer `202`, and start a build for the hook's job.

**Independent Test**: Create a GitHub hook, send a correctly signed `push`, verify a build starts and `202` with a delivery ID is returned. A wrong secret gives `403` and a `rejected` record.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [X] T019 [P] [US1] Receiver authentication tests: valid and invalid signature for each preset, cross-preset form rejected, missing secret, signature computed over raw body (including GitHub `payload=` form body), disabled hook valid secret → `202`/`disabled`, disabled hook bad secret → `403`/`rejected`, unknown hook `404`, non-POST `405`, body over 5 MB `413`, in `IT/WebhookReceiverTest.java`
- [X] T020 [P] [US1] Secret-exposure test: secret shown once at creation and absent from every page, REST output, config submit response and the log afterwards (SC-002) in `IT/WebhookSecretExposureTest.java`
- [X] T021 [P] [US1] Crumb-exemption test: `/webhook/` accepts POST without crumb while other state-changing URLs (for example `/job/x/webhooks/create`) still require one in `IT/WebhookCrumbTest.java`
- [X] T022 [P] [US1] Hook management tests: create/edit/enable/disable/delete, 21st hook refused, name uniqueness, own secret for GitLab with minimum length per `data-model.md` `Hook.secret`, regenerate secret invalidates the old one at once, in `IT/WebhookManagementTest.java`
- [X] T023 [P] [US1] Unit test for constant-time comparison helper and HMAC verification (hash both sides first) in `CT/SignatureVerifierTest.java`

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement `SignatureVerifier` (HMAC-SHA256 over raw bytes, `sha256=` prefix, GitLab token compare, `MessageDigest.isEqual` over digests) per R4/FR-007 in `W/SignatureVerifier.java`
- [X] T025 [US1] Implement `WebhookRootAction` (`UnprotectedRootAction`, URL name `webhook`, `getDynamic(hookId)` POST-only handler): bounded raw body read with 5 MB cap, preset authentication, `403`/`404`/`405`/`413` per FR-012, rejected-metadata recording per FR-027 and D5, `202 {"delivery":id}` after the delivery file is written; the delivery ID taken from the preset header or generated per FR-011 (depends on T013, T015, T024) in `W/WebhookRootAction.java`
- [X] T026 [P] [US1] Implement `WebhookCrumbExclusion` limited to the `/webhook/` prefix (R2) in `W/WebhookCrumbExclusion.java`
- [X] T027 [US1] Implement a minimal `DeliveryProcessor` that, for an accepted enabled delivery, resolves the hook job and starts one build via `ParameterizedJobMixIn.scheduleBuild2` with `CauseAction(WebhookCause)` (identity, filtering and mapping are added in later stories) (depends on T016) in `W/DeliveryProcessor.java`
- [X] T028 [US1] Implement a minimal `DeliveryQueue` (shared executor sized by `WebhookConfiguration.workers`, per-hook serial lane per D7, backlog cap 10,000 with `503` + `Retry-After` checked before dedupe reservation per R5/D6) (depends on T005, T027) in `W/DeliveryQueue.java`
- [X] T029 [US1] Implement `WebhookJobActionFactory` (`TransientActionFactory<Job>`) and `WebhookJobAction` with the Webhooks page (list, add, show URL, preset secret form and Generic example command per FR-006, one-time secret display in the POST response per R12), `create`, `configSubmit`, `regenerateSecret`, `toggle`, `delete` actions (`@POST`, `Item.CONFIGURE`, history entries) in `W/WebhookJobActionFactory.java` and `W/WebhookJobAction.java`
- [X] T030 [P] [US1] Create views `index.jelly`, `hook.jelly`, `help-preset.html`, `help-events.html` in `R/WebhookJobAction/` and add messages to `R/Messages.properties`
- [X] T031 [US1] Wire the hook index to `WebhookProperty` lifecycle and `onCopied`, `onRenamed`, `onLocationChanged`, `onDeleted` so URLs resolve after changes (the full copy/import rules are in US8) in `W/HookIndex.java`
- [X] T032 [US1] Add logging that never includes secrets or signatures and verify against T020 in `W/WebhookRootAction.java`

**Checkpoint**: User Story 1 is functional and testable alone (MVP).

---

## Phase 4: User Story 2 - Developers see why a delivery did or did not build, and redeliver (Priority: P1)

**Goal**: Deliveries tab with outcomes, reasons, expanded request/mapped parameters, history persistence, and permission-gated redelivery.

**Independent Test**: As a read-only user, open the Deliveries tab and see a `filtered` delivery with its reason and expanded request; Redeliver is absent and refused.

### Tests for User Story 2 ⚠️

- [X] T033 [P] [US2] Deliveries tab tests: read-only user sees list and expanded view, redacted headers (`X-Hub-Signature-256`, `X-Gitlab-Token`, `Authorization`, `Cookie`, `Proxy-Authorization`) show a "redacted" marker, rejected entries have no body, history trimmed to the configured size and survives restart, in `IT/WebhookDeliveriesTabTest.java`
- [X] T034 [P] [US2] Redelivery tests: read-only user refused in UI/API; user lacking build on an also-start job refused; accepted delivery redelivers with ID `<orig>-r<n>` referencing the original, using current config; original unchanged; rejected delivery → `400`; redelivery not treated as duplicate, in `IT/WebhookRedeliveryTest.java`
- [X] T035 [P] [US2] REST tests for `…/webhooks/<hook-id>/deliveries/api/json` (summary, `depth=1`, single delivery) and hook list `…/webhooks/api/json` without secrets, per contracts/rest-api.md, in `IT/WebhookRestApiTest.java`

### Implementation for User Story 2

- [X] T036 [US2] Extend `DeliveryProcessor` to record outcome `TRIGGERED`/`FILTERED`/`DISABLED`/`ERROR` with reasons and per-job `Delivery.targets` entries, clearing the `pending/` marker only after results are written in `W/DeliveryProcessor.java`
- [X] T037 [US2] Implement event subscription filter (FR-013) and ref-pattern filter (FR-014) with reasons that name the actual ref and the pattern, using `Preset` and `RefGlob`, in `W/DeliveryProcessor.java`
- [X] T038 [US2] Record `error` outcomes for invalid body JSON and missing event header on forge presets (answered `202`, per contracts/http-receiver.md) in `W/DeliveryProcessor.java`
- [X] T039 [US2] Add `deliveries`, `delivery` views, hook deliveries REST (`@Exported`, `api/json`), and `redeliver` action (`@POST`, `Item.BUILD` on the job and every also-start job, `400` for rejected, `302` to the new delivery) per FR-028/contracts/rest-api.md in `W/WebhookJobAction.java`
- [X] T040 [P] [US2] Create `deliveries.jelly`, `delivery.jelly` (request beside mapped parameters, build links, callback outcome) in `R/WebhookJobAction/`
- [X] T041 [US2] Implement redelivery in `DeliveryProcessor`/`DeliveryQueue`: new ID `<orig>-r<n>`, `Delivery.redeliveryOf`, bypass of seen-ids, current hook configuration, in `W/DeliveryQueue.java`
- [X] T042 [US2] Implement restart recovery: on startup re-enqueue every delivery with a `pending/` marker, skipping targets already recorded as started (SC-010/R5), in `W/DeliveryQueue.java`
- [X] T043 [P] [US2] Restart test (accepted-but-unprocessed deliveries processed once after restart, no double build) using `RestartableJenkinsRule` in `IT/WebhookRestartTest.java`

**Checkpoint**: Stories 1 and 2 work independently.

---

## Phase 5: User Story 3 - Map payload fields to parameters (Priority: P1)

**Goal**: Preset-default and custom payload-to-parameter mapping with query-string override.

**Independent Test**: Map `BRANCH` to the ref; send a delivery; verify the value. Repeat with `?BRANCH=x` and verify the query value wins.

### Tests for User Story 3 ⚠️

- [X] T044 [P] [US3] Mapping integration tests: mapped value reaches the build, query string overrides body, value truncated to 4 KB, path matching nothing reported as "not found" without failing, parameter not defined by the job dropped, non-parameterized job still starts, in `IT/WebhookMappingTest.java`
- [X] T045 [P] [US3] Extend `CT/PayloadPathTest.java` with array indexes, bracketed quoted names, invalid syntax rejection, and extreme values

### Implementation for User Story 3

- [X] T046 [US3] Implement mapping evaluation in `DeliveryProcessor` (body decode including GitHub `payload=` form after HMAC on raw bytes, preset default mappings, `Delivery.mappedParameters` with "not found" marker, 4 KB truncation, query override per FR-010) in `W/DeliveryProcessor.java`
- [X] T047 [US3] Build the per-job `ParametersAction` filtered to the target's `ParameterDefinition` names; `callback_url` is extracted but not passed unless the job defines it (R8, FR-016) in `W/DeliveryProcessor.java`
- [X] T048 [US3] Add the mapping editor (name ← path rows, preset defaults preloaded) with form validation of `data-model.md` `Hook.mapping` names and paths in `R/WebhookJobAction/hook.jelly` and `W/WebhookJobAction.java`

**Checkpoint**: Stories 1–3 (all P1) work independently.

---

## Phase 6: User Story 4 - One delivery starts several jobs (Priority: P2)

**Goal**: Also-start list that starts additional jobs with the same mapped parameters.

**Independent Test**: Hook with three also-start jobs; one delivery starts four builds with the same `BRANCH` and `GIT_SHA`.

### Tests for User Story 4 ⚠️

- [X] T049 [P] [US4] Also-start tests: four builds start; missing, invisible or non-buildable job skipped with per-job reason while others start; self and duplicate entries collapse; the 25-entry limit; a saving user lacking build on an added job is refused; disabled target skipped with reason, in `IT/WebhookAlsoStartTest.java`

### Implementation for User Story 4

- [X] T050 [US4] Validate `data-model.md` `Hook.alsoStart` on save (limit, collapse, `Item.BUILD` for the saving user per FR-020) in `W/WebhookJobAction.java` and `W/Hook.java`
- [X] T051 [US4] Start each also-start job in `DeliveryProcessor`, recording each start in the delivery file before the next (restart safety), per-job reasons in `Delivery.targets`, in `W/DeliveryProcessor.java`
- [X] T052 [P] [US4] Add the also-start editor and per-job results display in `R/WebhookJobAction/hook.jelly` and `R/WebhookJobAction/delivery.jelly`

**Checkpoint**: Multi-job delivery works.

---

## Phase 7: User Story 5 - Builds run as a responsible person and teams can keep hooks alive (Priority: P2)

**Goal**: Owner identity, permission re-check failing closed, shared editing, take ownership, attributed history.

**Independent Test**: A creates; B (configure only) edits; owner stays A, history names B, builds run as A.

### Tests for User Story 5 ⚠️

- [X] T053 [P] [US5] Identity tests: builds run as owner (`User.current()` in the build), never anonymous or SYSTEM; owner deleted, disabled, or lacking `Item.BUILD` → `error` with reason and no build; permission removed between deliveries is honoured on the next one; invisible target job looks absent, in `IT/WebhookIdentityTest.java`
- [X] T054 [P] [US5] Ownership and history tests: non-owner edit keeps owner and records fields (never secret values), Take ownership switches identity and records it, "last edited by" shown, cause text "Started by webhook *name* (delivery *id*) from *ip*", in `IT/WebhookOwnershipTest.java`

### Implementation for User Story 5

- [X] T055 [US5] Run processing under `ACL.as2(owner.impersonate2())` in try/finally with a fresh `Item.BUILD` check per job; owner resolution failure → `error` (R3, FR-018/019); never `ACL.SYSTEM2`, in `W/DeliveryProcessor.java`
- [X] T056 [US5] Implement `takeOwnership` action and history recording for create/edit (changed field names only)/secret regenerated/ownership taken per FR-036 and `data-model.md` `Hook.owner`, `Hook.creator` and `Hook.history`, in `W/WebhookJobAction.java` and `W/Hook.java`
- [X] T057 [P] [US5] Show owner at the top of the hook page, "last edited by" for owner-sensitive fields (also-start, mapping, callback URL), and the change history list in `R/WebhookJobAction/hook.jelly`

**Checkpoint**: Identity rules enforced.

---

## Phase 8: User Story 6 - Tell the caller the result (Priority: P2)

**Goal**: One signed callback per delivery after all its builds finish, with SSRF protection and retries.

**Independent Test**: Delivery with a per-request callback URL on an allowed host; exactly one signed callback arrives and the delivery shows its outcome.

### Tests for User Story 6 ⚠️

- [X] T058 [P] [US6] `CallbackPolicyTest`: scheme restriction, same-origin or allow-list rule, loopback/link-local/site-local refused unless allowed, IPv6 and IPv4-mapped forms, DNS resolved-IP pinning, redirect re-validation, in `CT/CallbackPolicyTest.java`
- [X] T059 [P] [US6] Callback integration tests: exactly one callback with the contract body and valid `X-Jenkins-Signature`; overall result ordering; cancelled-in-queue build reported with `number: null` and `ABORTED`; 5xx/connect failure retried 3 times then recorded; status/latency/first 4 KB stored; refused URL still builds and records the reason; no callback for filtered/duplicate/disabled; callback resumed after restart; slow host does not delay other deliveries, in `IT/WebhookCallbackTest.java`
- [X] T060 [US6] Implement `CallbackPolicy` (URL, IP and redirect validation using `WebhookConfiguration.allowedCallbackDestinations`, also applied at save time to `data-model.md` `Hook.callbackUrl`) (depends on T058) in `W/CallbackPolicy.java`
- [X] T061 [US6] Implement `CallbackDispatcher`: `RunListener` and queue-cancellation tracking per started build, single signed `POST` with the contract payload, proxy via `ProxyConfiguration`, manual redirects (max 5), timeout from `WebhookConfiguration.callbackTimeoutSeconds`, retries (1 s, 5 s, 25 s) on `Timer`, outcome stored on `Delivery.callback`, resume on restart per R10, in `W/CallbackDispatcher.java`
- [X] T062 [US6] Select the callback destination (delivery-supplied via `callback_url` mapping/query when allowed, otherwise the hook URL) and register targets with the dispatcher from `DeliveryProcessor` in `W/DeliveryProcessor.java`
- [X] T063 [P] [US6] Add the callback URL field with validation to the hook form and the callback outcome to the delivery view in `R/WebhookJobAction/hook.jelly` and `R/WebhookJobAction/delivery.jelly`

**Checkpoint**: Callbacks complete (G5).

---

## Phase 9: User Story 7 - Retries never double-deploy (Priority: P2)

**Goal**: Atomic duplicate detection with a 7-day memory.

**Independent Test**: Send the same delivery ID twice, including concurrently and across a restart; one set of builds, the other recorded as `duplicate`.

### Tests for User Story 7 ⚠️

- [X] T064 [P] [US7] Duplicate tests: sequential duplicate, 50 concurrent identical IDs (latch) → exactly one processed, duplicate of a `filtered`/`error` delivery still `duplicate`, rejected IDs never remembered, duplicate while first is still processing, IDs remembered after history trim and after restart, redelivery exempt, in `IT/WebhookDuplicateTest.java`

### Implementation for User Story 7

- [X] T065 [US7] Reserve the delivery ID atomically via `DeliveryStore` seen-ids `putIfAbsent` during acceptance (after backlog check, before the file write), record `DUPLICATE` as terminal with no callback, in `W/WebhookRootAction.java` and `W/DeliveryStore.java`
- [X] T066 [US7] Persist seen-ids (append on acceptance, load at startup, prune entries older than 7 days on a `Timer` task) per R6 and `data-model.md` `SeenIds` in `W/DeliveryStore.java`

**Checkpoint**: G6 satisfied.

---

## Phase 10: User Story 8 - Script and automate hooks; migrate off the legacy token (Priority: P3)

**Goal**: CLI commands, config export/import and copy safety, and Convert to webhook.

**Independent Test**: Create a hook from the CLI (secret once), list via REST without secrets, export/import config unchanged, and convert a legacy token.

### Tests for User Story 8 ⚠️

- [X] T067 [P] [US8] CLI tests: `create-webhook` prints secret once, `list-webhooks` never prints it, `delete-webhook`, `redeliver-webhook`, permission failure exit 3, unknown job/hook exit 4, 21st hook error, commands absent when the feature is off, in `IT/WebhookCliTest.java`
- [X] T068 [P] [US8] Copy/import tests: copied job gets new `data-model.md` `Hook.id` and `Hook.secret` and starts disabled; `config.xml` round-trip keeps the hook; POST of a `config.xml` with a hook ID owned by another job is refused; rename/move keeps history; delete removes it, in `IT/WebhookCopyImportTest.java`
- [X] T069 [P] [US8] Legacy conversion tests: action only with configure permission and with `authToken` set; Generic hook created with the old token as secret and converter as owner; legacy trigger still works; screen recommends regeneration, in `IT/WebhookConvertTest.java`

### Implementation for User Story 8

- [X] T070 [P] [US8] Implement `ListWebhooksCommand` in `W/cli/ListWebhooksCommand.java`
- [X] T071 [P] [US8] Implement `CreateWebhookCommand` (options per contracts/cli.md) in `W/cli/CreateWebhookCommand.java`
- [X] T072 [P] [US8] Implement `DeleteWebhookCommand` in `W/cli/DeleteWebhookCommand.java`
- [X] T073 [P] [US8] Implement `RedeliverWebhookCommand` in `W/cli/RedeliverWebhookCommand.java`
- [X] T074 [US8] Extract a shared service (create, delete, redeliver with permission checks) used by both `WebhookJobAction` and the CLI commands so checks are identical (R12) in `W/WebhookService.java`
- [X] T075 [US8] Implement `ItemListener` copy handling (regenerate `data-model.md` `Hook.id` and `Hook.secret`, set `Hook.enabled` false, notice on job page), rename/move of the webhook directory, delete cleanup, and config-load/POST import refusal for a conflicting hook ID (R14, D10) in `W/WebhookItemListener.java`
- [X] T076 [US8] Implement `LegacyTriggerConverter` (action on jobs with `authToken`, `convert` `@POST` with `Item.CONFIGURE`) and its view in `W/LegacyTriggerConverter.java` and `R/LegacyTriggerConverter/index.jelly`
- [X] T077 [P] [US8] Update the remote-trigger help text to point to Webhooks (FR-039) in the existing `BuildAuthorizationToken` help files under `core/src/main/resources/hudson/model/` (locate the `help-authToken`/`BuildAuthorizationToken` html)

**Checkpoint**: Automation and migration complete.

---

## Phase 11: User Story 9 - Administrators control the feature (Priority: P3)

**Goal**: Admin settings page, metrics, and the startup switch.

**Independent Test**: Change history size and see new limits applied; start with the switch off and see no UI/endpoint/commands, with config intact.

### Tests for User Story 9 ⚠️

- [X] T078 [P] [US9] Admin tests: only administer can change settings; history size change applies without loss; worker count change applies; `-Djenkins.webhook.enabled=false` hides links, pages, endpoint (`404`) and CLI commands while config is preserved; metrics endpoint is administer-only and counts outcomes, in `IT/WebhookAdminTest.java`

### Implementation for User Story 9

- [X] T079 [US9] Apply `WebhookConfiguration` changes: resize the worker pool after draining, re-trim histories to the new size, in `W/DeliveryQueue.java` and `W/DeliveryStore.java`
- [X] T080 [US9] Gate `WebhookRootAction`, `WebhookJobActionFactory`, CLI commands, `LegacyTriggerConverter` and the configuration page on `WebhookFeature` in the files under `W/` and `W/cli/`
- [X] T081 [US9] Expose `GET /manage/webhook/metrics` (administer) and instrument acceptance latency, outcomes per minute, backlog depth, delivery-to-build-start and callback success in `W/WebhookMetrics.java`, `W/WebhookRootAction.java`, `W/DeliveryProcessor.java`, `W/CallbackDispatcher.java`

**Checkpoint**: All stories complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T082 [P] Performance test at 50 deliveries/s asserting 99% acceptance under 200 ms (SC-004) and push-to-start median (SC-007) in `IT/WebhookPerformanceTest.java`
- [X] T083 [P] Add `@Restricted(NoExternalUse.class)`, `@since TODO` and Javadoc to all non-API classes in `W/`
- [X] T084 [P] Fill Jelly help files and i18n keys for every page; run the repository i18n/Jelly checks and fix findings in `R/`
- [X] T085 Run Spotless and Checkstyle as configured by the repository and fix findings (`mvn -pl core,test spotless:apply` then verify)
- [X] T086 Security pass: confirm no secret or signature in logs, pages, REST or history (SC-002); verify `ACL.SYSTEM2` is absent from `DeliveryProcessor`; verify only `/webhook/` is crumb-exempt
- [X] T087 Run the full suite `mvn -pl core,test test -Dtest='jenkins.webhook.*'` and execute the manual scenarios in `specs/001-inbound-webhook-triggers/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks all stories) → **Stories (3–11)** → **Polish (12)**

### User Story Dependencies

- **US1 (P1)**: after Phase 2. Creates the receiver, minimal processor/queue and Webhooks page that later stories extend
- **US2 (P1)**: after US1 (extends the processor, job action and queue)
- **US3 (P1)**: after US1 (extends the processor); independent of US2 except the shared file `DeliveryProcessor.java`
- **US4 (P2)**: after US3 (uses mapped parameters)
- **US5 (P2)**: after US1; the identity change in `DeliveryProcessor` should land before US4 and US6 are finalized
- **US6 (P2)**: after US1 and US2 (delivery record). Uses the processor from US4/US5 for the multi-job completion rule
- **US7 (P2)**: after US1 (acceptance path)
- **US8 (P3)**: after US1 and US2 (redelivery); copy/import after US1
- **US9 (P3)**: after US1; the metrics instrumentation touches US6 files

### Within Each Story

Tests first (must fail) → models → services → endpoints/views → integration. Tasks touching the same file (`DeliveryProcessor.java`, `WebhookJobAction.java`) are not marked [P] and run in the order of the task IDs.

### Parallel Opportunities

- Phase 2: T004–T009, T012, T016, T017 in parallel
- Each story's test tasks are all [P]
- US8 CLI commands T070–T073 in parallel
- After US1, US7 and US9 test/implementation work can proceed in parallel with US2/US3 (different files, except the shared acceptance file)

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Receiver authentication tests in test/src/test/java/jenkins/webhook/WebhookReceiverTest.java"
Task: "Secret-exposure test in test/src/test/java/jenkins/webhook/WebhookSecretExposureTest.java"
Task: "Crumb-exemption test in test/src/test/java/jenkins/webhook/WebhookCrumbTest.java"
Task: "Hook management tests in test/src/test/java/jenkins/webhook/WebhookManagementTest.java"
Task: "SignatureVerifier unit test in core/src/test/java/jenkins/webhook/SignatureVerifierTest.java"

# Independent implementation files together:
Task: "SignatureVerifier in core/src/main/java/jenkins/webhook/SignatureVerifier.java"
Task: "WebhookCrumbExclusion in core/src/main/java/jenkins/webhook/WebhookCrumbExclusion.java"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 (US1), then **stop and validate**: signed delivery → `202` → build; bad secret → `403`
3. Note: until US5 lands, US1's minimal processor does not yet apply the owner-identity rule. Do not release US1 alone. Land T055 before any release.

### Incremental Delivery

1. Setup + Foundational
2. US1 → US2 → US3 (all P1; the usable core)
3. US5 (identity), US4, US6, US7 (P2)
4. US8, US9 (P3), then Polish

### Parallel Team Strategy

After Phase 2: developer A takes US1→US2; B takes US7 and US9 tests and `DeliveryStore` work; C takes `CallbackPolicy` (T058/T060) and CLI classes once the shared service (T074) exists.

---

## Notes

- [P] tasks touch different files and have no unmet dependencies
- Write each test first and watch it fail
- Constraints live in `data-model.md`; tasks cite fields and add no conflicting rules
- Task-specific narrowing: none. No task changes a canonical constraint
- Commit after each task or logical group
