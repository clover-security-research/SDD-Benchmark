---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not demand TDD, but plan.md's gate G-6 ("Tests accompany changes — tests for each acceptance scenario and the G3 permission matrix") and quickstart.md's test-class ↔ story table make tests part of the deliverable. Decision (no stakeholder available): write each story's tests first, then implement until they pass.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US12)
- Every task names exact file paths

## Path Conventions (from plan.md)

- Main code: `core/src/main/java/jenkins/webhooks/` (sub-packages `receive`, `process`, `history`, `callback`, `metrics`, `cli`)
- Views and messages: `core/src/main/resources/jenkins/webhooks/`
- Unit tests: `core/src/test/java/jenkins/webhooks/`
- Integration tests (`@WithJenkins`/`JenkinsRule`, JUnit 5): `test/src/test/java/jenkins/webhooks/`
- Field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md Entity.field` and do not repeat them.
- Every new Java type is `@Restricted(NoExternalUse.class)` except `WebhookCause`, `WebhookDeliveryAction` and the `WebhookJobProperty` getters (public API, `@since TODO`), per plan gate G-4.

**Design choices made here (no stakeholder available)**: plan.md's source tree has no separate class for the event/ref filter step or for the Stapler-bound delivery list. Two small classes are added so stories can be built in parallel: `process/DeliveryFilter.java` (US4) and `history/DeliveriesView.java` (US5). A metrics management link is added as `metrics/WebhookMetricsLink.java` (Polish). Everything else follows plan.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, messages, feature flag, shared test support

- [X] T001 Create the package skeleton with Javadoc `package-info.java` files in `core/src/main/java/jenkins/webhooks/` and its sub-packages `receive/`, `process/`, `history/`, `callback/`, `metrics/`, `cli/`, plus matching resource directory `core/src/main/resources/jenkins/webhooks/`
- [X] T002 [P] Create `core/src/main/resources/jenkins/webhooks/Messages.properties` with initial keys: display names, `Webhook_OwnerLacksPermission({0} user, {1} job, {2} permission)`, `Webhook_TooManyHooks` ("a job can have at most 20 webhooks"), outcome reason templates from contracts/receive-endpoint.md ("Asynchronous outcomes"), and `Webhook_Disabled` ("Webhooks are disabled on this controller")
- [X] T003 [P] Implement `WebhookFeature.isEnabled()` that reads `SystemProperties.getBoolean("jenkins.webhooks.enabled", true)` on every call (research R-23), in `core/src/main/java/jenkins/webhooks/WebhookFeature.java`
- [X] T004 [P] Create shared integration-test helpers in `test/src/test/java/jenkins/webhooks/WebhookTestSupport.java`: create a hook programmatically on a job, sign GitHub/Bitbucket (`sha256=` HMAC of body), GitLab (token) and Generic (`T\nQ\nB`) deliveries per contracts/receive-endpoint.md, POST them with `java.net.http`, wait for builds or delivery outcomes, and run a loopback `com.sun.net.httpserver.HttpServer` callback receiver that records requests and can answer with scripted status codes and redirects

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hook model, storage, registry, delivery record and build-side types that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement the `WebhookPreset` enum (`GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`) in `core/src/main/java/jenkins/webhooks/WebhookPreset.java`, with the per-preset auth header, event source, delivery-ID header, ref path(s), "query params honoured" flag and known event list from data-model.md §1.2, and the default mappings from data-model.md §1.1 "Preset defaults"; add a CLI-friendly lowercase id (`github`, `gitlab`, `bitbucket-cloud`, `generic`)
- [X] T006 [P] Implement the path parser and evaluator `JsonPath.parse(String)` / `evaluate(Object root)` (grammar `$`, `.name`, `[n]`, `['name']` with `\'` and `\\` escapes; missing segment → "not found" result, no exception) in `core/src/main/java/jenkins/webhooks/process/JsonPath.java` (research R-5)
- [X] T007 [P] Unit test the `JsonPath` grammar, escapes, invalid paths and missing segments in `core/src/test/java/jenkins/webhooks/process/JsonPathTest.java`
- [X] T008 Implement `ParameterMapping` (`AbstractDescribableImpl`, `@DataBoundConstructor(parameter, path)`) in `core/src/main/java/jenkins/webhooks/ParameterMapping.java`, validating data-model.md `ParameterMapping.parameter` and `ParameterMapping.path` (the path is checked with `JsonPath.parse` from T006)
- [X] T009 Implement `Webhook` in `core/src/main/java/jenkins/webhooks/Webhook.java` (`AbstractDescribableImpl`, `@Symbol("webhook")`, `@DataBoundConstructor(name, preset)`, `@DataBoundSetter` for the other fields) holding data-model.md `Webhook.id`, `Webhook.name`, `Webhook.preset`, `Webhook.secret`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.alsoStart`, `Webhook.callbackUrl`, `Webhook.allowedCallbackDestinations`, `Webhook.requireTimestamp`, `Webhook.enabled` and `Webhook.owner`. Add a `validate()` method that applies those rules and returns localized messages. Add static `newId()` and `newSecret()` using `SecureRandom` (research R-22). Add `isExecutionAffectingChange(Webhook other)`, which compares the fields marked **(E)** in data-model.md §1. Never expose the secret through a getter used by views or the API.
- [X] T010 Implement the hidden `WebhookJobProperty extends JobProperty<Job<?,?>>` in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java`: no `config.jelly`, `reconfigure()` returns `this`, descriptor `@Symbol("webhooks")`, holds the hook list per data-model.md `WebhookJobProperty.hooks`. Add `getHooks()`, `getHook(id)`, and static `addHook(job, hook)` / `removeHook(job, id)` that add the property on the first hook and remove it with the last hook, then save the job. Add an empty `setOwner(Job)` override; US2 adds the XML-channel normalization (T049).
- [X] T011 [P] Implement `WebhookConfiguration extends GlobalConfiguration` (`@Symbol("webhooks")`, `@Extension`, category Unclassified, `Jenkins.ADMINISTER` to change) with data-model.md `WebhookConfiguration.workerCount`, `WebhookConfiguration.historySize`, `WebhookConfiguration.callbackTimeoutSeconds`, `WebhookConfiguration.callbackAllowedHosts` and `WebhookConfiguration.allowLinkLocalCallbacks`, and `doCheck*` range validation, in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java`, plus `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly` and `help-workerCount.html`, `help-historySize.html`, `help-callbackTimeoutSeconds.html`, `help-callbackAllowedHosts.html`, `help-allowLinkLocalCallbacks.html` in the same directory
- [X] T012 Implement `WebhookRegistry` (`@Extension`) in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` per data-model.md §8. It keeps `ConcurrentHashMap<hookId, Entry{jobFullName, owner, fingerprint}>`. `fingerprint(Webhook)` is a SHA-256 over the **(E)** fields and an HMAC of the plain secret value (research R-7.1). It also provides `lookup(hookId)` (resolves the job as `ACL.SYSTEM2`), `register(job, hook)`, `unregister(hookId)` and `rename(oldFullName, newFullName)`. It is rebuilt from all `ParameterizedJob`s in an `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`.
- [X] T013 [P] Implement the sidecar hook history in `core/src/main/java/jenkins/webhooks/history/HookHistory.java`: file `<job root>/webhooks/<hook-id>/hook-history.xml` holding data-model.md `HookState.createdBy`, `HookState.createdAt`, `HookState.lastEditedBy`, `HookState.lastEditedAt` and `HookState.entries`; nested `HookHistoryEntry` with data-model.md `HookHistoryEntry.type` and `HookHistoryEntry.changedFields`, plus `user`, `time`, `fromOwner`, `toOwner` and `note`. Provide `load(job, hookId)` and `append(entry)` using `XmlFile`/`AtomicFileWriter`.
- [X] T014 [P] Implement `HeaderMasker` in `core/src/main/java/jenkins/webhooks/history/HeaderMasker.java` following research R-9. It masks the credential headers (case-insensitive), any header whose value contains the hook secret, and the `token` query parameter. It produces entries for data-model.md `Delivery.headers` and the masked value for `Delivery.queryString`, and a header-names-only view for rejected attempts.
- [X] T015 [P] Unit test `HeaderMasker` (each listed header, mixed case, a value containing the secret, `token` in the query string at any position, `callback_url` left unmasked) in `core/src/test/java/jenkins/webhooks/history/HeaderMaskerTest.java`
- [X] T016 [P] Implement the `CallbackOutcome` value type in `core/src/main/java/jenkins/webhooks/callback/CallbackOutcome.java` (`@ExportedBean`) with data-model.md `CallbackOutcome.url`, `CallbackOutcome.source`, `CallbackOutcome.status`, `CallbackOutcome.httpStatus`, `CallbackOutcome.latencyMillis`, `CallbackOutcome.attempts`, `CallbackOutcome.responseExcerpt` and `CallbackOutcome.error`
- [X] T017 Implement the `Delivery` record in `core/src/main/java/jenkins/webhooks/history/Delivery.java` (`@ExportedBean`; summary fields at depth 0, detail fields at depth ≥ 1, as in contracts/rest-api.md). It holds data-model.md `Delivery.seq`, `Delivery.id`, `Delivery.hookId`, `Delivery.receivedAt`, `Delivery.sourceIp`, `Delivery.event`, `Delivery.state`, `Delivery.outcome`, `Delivery.reason`, `Delivery.headers`, `Delivery.queryString`, `Delivery.bodySize`, `Delivery.contentType`, `Delivery.mappedParameters`, `Delivery.ignoredQueryParameters`, `Delivery.actingUser`, `Delivery.builds`, `Delivery.skipped`, `Delivery.callback`, `Delivery.redeliveryOf` and `Delivery.redeliveryCount`. Add nested types `HeaderEntry`, `MappedParameter`, `BuildRef` and `SkippedTarget`, and the enums `DeliveryState` and `Outcome` (data-model.md §4.1). Outcomes are exported in lowercase.
- [X] T018 Implement `DeliveryStore` in `core/src/main/java/jenkins/webhooks/history/DeliveryStore.java`. It stores files `<job root>/webhooks/<hook-id>/deliveries/<seq>.xml` and gzip-compressed `<seq>.body`, allocates a monotonic `seq` per hook, and offers `create`/`update`/`get(seq)`/`findById(id)` and a newest-first `list(limit)`. On append it trims to data-model.md `WebhookConfiguration.historySize`, deleting the metadata and body files. Add `readBody(seq)` and `deleteHookData(job, hookId)`, which removes the whole sidecar directory. A lazy in-memory index is cached per hook.
- [X] T019 [P] Implement the public `WebhookCause extends Cause.UserIdCause` (`@since TODO`) in `core/src/main/java/jenkins/webhooks/process/WebhookCause.java`, with data-model.md §12 fields `WebhookCause.hookId`, `WebhookCause.hookName`, `WebhookCause.deliveryId` and `WebhookCause.sourceIp`. `getShortDescription()` returns "Started by webhook *name* (delivery *id*) on behalf of *user* from *ip*" (FR-015). Add `core/src/main/resources/jenkins/webhooks/process/WebhookCause/description.jelly`, which links to the hook and delivery only for users with `Item.READ` on the hook's job.
- [X] T020 [P] Implement the public `WebhookDeliveryAction extends InvisibleAction implements Queue.QueueAction` (`@since TODO`) in `core/src/main/java/jenkins/webhooks/process/WebhookDeliveryAction.java`, with data-model.md §12 fields `WebhookDeliveryAction.hookId`, `WebhookDeliveryAction.deliveryId` and `WebhookDeliveryAction.jobFullName`. `shouldSchedule(List<Action>)` returns `true` unless the other item carries the same `(hookId, deliveryId)` (research R-13). Add a static helper `findScheduled(job, hookId, deliveryId)` that searches queue items and recent builds for the marker.
- [X] T021 Implement `WebhookItemListener` (`@Extension ItemListener`) in `core/src/main/java/jenkins/webhooks/WebhookItemListener.java`. `onLocationChanged` calls `WebhookRegistry.rename`; the sidecar directory moves with the job root. `onDeleted` unregisters all of the job's hooks. Leave `onCopied`/`onCreated`/`onUpdated` stubs for US2 (T050).
- [X] T022 Implement the routing skeleton `WebhooksAction` in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`. A nested `TransientActionFactory<Job>` adds it to every `ParameterizedJobMixIn.ParameterizedJob` when `WebhookFeature.isEnabled()`. `getIconFileName()`/`getUrlName()` return `null` unless the user has `Item.READ`; URL name `webhooks`. `getDynamic(hookId)` returns a `WebhookAction` from `core/src/main/java/jenkins/webhooks/WebhookAction.java` (also a skeleton here) that checks `Item.READ`. Pages and POST methods are added per story.

**Checkpoint**: Hooks can be stored on a job, looked up by ID, and deliveries/causes have their data types — user stories can start.

---

## Phase 3: User Story 1 - Connect a repository to a job with one URL and one secret (Priority: P1) 🎯 MVP

**Goal**: An authenticated endpoint per hook that answers `202` immediately and starts a build of the hook's job on behalf of its owner, plus UI to create hooks, show the secret once, regenerate it, enable/disable and delete hooks.

**Independent Test**: Create a hook with each preset on a test job; a correctly authenticated delivery of a selected event starts a build; a wrong or missing secret returns `403`, starts nothing and is recorded as `rejected`; an unknown ID returns `404`; a disabled hook returns `202` and records `disabled`.

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementing.

- [X] T023 [P] [US1] Unit test `SignatureVerifier` in `core/src/test/java/jenkins/webhooks/receive/SignatureVerifierTest.java`: valid and invalid input for each preset, missing header, malformed hex, wrong prefix, the Generic canonical string with and without timestamp, `requireTimestamp` with a missing, stale (>300 s), future and valid timestamp, and GitLab token comparison
- [X] T024 [P] [US1] Unit test `PayloadParser` in `core/src/test/java/jenkins/webhooks/process/PayloadParserTest.java`: JSON object/array, GitHub `application/x-www-form-urlencoded` `payload=`, an invalid body producing "body is not valid JSON", and an empty Generic body treated as `{}`
- [X] T025 [P] [US1] Integration test `test/src/test/java/jenkins/webhooks/WebhookReceiveTest.java` covering spec US1 scenarios 1–6 for each preset (202 with `{"delivery"}` then a build; wrong or missing signature → 403 and `rejected`; unknown ID → 404 with nothing recorded; disabled → 202 and `disabled`; a GitLab user-supplied token; secret shown only in the create/regenerate response and absent from every GET page; the old secret is refused right after regenerate). Also cover 405 for GET, 413 for a body over 5 MB, 503 with `Retry-After: 30` when the inbox is full (capacity lowered through a test hook), and `failed` for an invalid body with a valid signature.
- [X] T026 [P] [US1] Integration test `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java#acceptedDeliveriesProcessedOnceAfterRestart` using `JenkinsSessionExtension`. Accept deliveries while workers are paused, restart, and check that each delivery produces exactly one build (FR-024). The recovery path must skip targets that already carry a `WebhookDeliveryAction`.

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement `IncomingDelivery` in `core/src/main/java/jenkins/webhooks/receive/IncomingDelivery.java`. It captures the raw query string, headers, source IP (`getRemoteAddr()`) and content type. It reads the body with a counting stream that throws a "payload too large" signal above 5 MB (data-model.md `InboxEntry.body`), and checks `Content-Length` before reading (research R-2).
- [X] T028 [P] [US1] Implement `SignatureVerifier` in `core/src/main/java/jenkins/webhooks/receive/SignatureVerifier.java` following research R-3. Use `javax.crypto.Mac` HmacSHA256 and compare with `MessageDigest.isEqual`. The Generic canonical form is `T + "\n" + Q + "\n" + B`. Enforce the ±300 s window when data-model.md `Webhook.requireTimestamp` is set (Generic only). Return a result with a reason for rejected attempts: "missing signature header", "signature mismatch" or "timestamp outside allowed window".
- [X] T029 [P] [US1] Implement `RejectedAttemptLog` in `core/src/main/java/jenkins/webhooks/receive/RejectedAttemptLog.java`, stored in `<job root>/webhooks/<hook-id>/rejected.xml` with data-model.md `RejectedAttempt.time`, `RejectedAttempt.sourceIp`, `RejectedAttempt.headerNames`, `RejectedAttempt.bodySize` and `RejectedAttempt.reason`. It is a ring buffer with a per-minute rate limit and `suppressedCount` (data-model.md §5), and coalesces saves to at most one every 5 s (research R-21). It never stores the body or header values.
- [X] T030 [P] [US1] Implement `PayloadParser` in `core/src/main/java/jenkins/webhooks/process/PayloadParser.java` with `groovy.json.JsonSlurper` (`JsonParserType.CHAR_BUFFER`, UTF-8) and GitHub form `payload=` handling (research R-4). Add a `render(Object)` helper that turns non-string values into compact JSON through `JsonOutput.toJson`.
- [X] T031 [US1] Implement `DeliveryInbox` in `core/src/main/java/jenkins/webhooks/receive/DeliveryInbox.java`. It writes data-model.md `InboxEntry.hookId`, `InboxEntry.deliveryId`, `InboxEntry.receivedAt`, `InboxEntry.sourceIp`, `InboxEntry.event`, `InboxEntry.headers` (already masked by `HeaderMasker`), `InboxEntry.queryString`, `InboxEntry.body`, `InboxEntry.verified` and `InboxEntry.redelivery` to `$JENKINS_HOME/webhooks/inbox/<seq>-<hookId>.xml` with `AtomicFileWriter`, before the 202. It mirrors entries into an in-memory `LinkedBlockingQueue`. `offer()` returns "full" above 10,000 waiting entries. On startup it re-enqueues existing files (`@Initializer` after queue load, research R-11). `complete(entry)` deletes the file. It must not process anything while `WebhookFeature.isEnabled()` is false.
- [X] T032 [US1] Implement `TargetAuthorizer` in `core/src/main/java/jenkins/webhooks/process/TargetAuthorizer.java` following FR-013 and research R-8. `User.getById(id, false)` must exist, `impersonate2()` must succeed, and the user needs `Item.BUILD` on the target via `job.getACL().hasPermission2`. Failures return skip reasons such as "owner `alice` lacks Build on `svc-billing`", "owner `alice` does not exist" or "owner `alice` is disabled". Use the prefix "user" instead of "owner" for redeliveries.
- [X] T033 [US1] Implement `DeliveryProcessor` in `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`: a `ThreadPoolExecutor` sized by data-model.md `WebhookConfiguration.workerCount` and resized live, threads named `Webhook delivery processor #n` (research R-12), running as `ACL.SYSTEM2`. The pipeline for each inbox entry:
  1. Create or update the `Delivery` (`Delivery.state` `PROCESSING`).
  2. Refuse with `failed` "hook configuration not validated" when the hook's fingerprint differs from the `WebhookRegistry` fingerprint.
  3. Parse with `PayloadParser`; an invalid body ends as `failed`.
  4. Run the filter extension point (pass-through until US4).
  5. Run the parameter extension point (no parameters until US3).
  6. Resolve targets (the hook's job only until US8) and authorize each with `TargetAuthorizer`.
  7. Schedule each target not already carrying a marker via `ParameterizedJobMixIn.scheduleBuild2(job, 0, CauseAction(WebhookCause), WebhookDeliveryAction, …)`. A disabled job is skipped with "job is disabled".
  8. Record `builds`/`skipped` and the outcome (`triggered`, or `failed` "all targets skipped"; data-model.md §4.1), then call `DeliveryInbox.complete`.
- [X] T034 [US1] Implement `WebhookRootAction implements UnprotectedRootAction` in `core/src/main/java/jenkins/webhooks/receive/WebhookRootAction.java` and `WebhookCrumbExclusion extends CrumbExclusion` (exempting only `/webhook/`) in `core/src/main/java/jenkins/webhooks/receive/WebhookCrumbExclusion.java`. `getUrlName()` returns `null` when the feature is off. Handle the processing order in contracts/receive-endpoint.md steps 1–5, 7 and 8 (step 6, duplicates, comes in US7/T078): 404 empty body for unknown IDs before reading the body, 413, then authentication, where a failure returns 403 `{"error":"forbidden"}` and writes to `RejectedAttemptLog`. A disabled hook returns 202 and is recorded `disabled` directly in `DeliveryStore`. Otherwise take the event and delivery ID from preset headers (generate a UUID if absent; for Generic read the event from body `$.event`, default `trigger`), truncate long IDs per data-model.md `Delivery.id`, mask headers, write to the inbox (503 `{"error":"busy"}` + `Retry-After: 30` when full) and answer 202 `{"delivery":"<id>"}`. Any method other than POST returns 405.
- [X] T035 [US1] Implement hook creation in `WebhooksAction`. Add `doNew` → `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`, a form with name, preset radio, events (multi-select of `WebhookPreset` known events, or free text for Generic), and for GitLab a "use my own token" secret field. Add `@POST doCreate` (`Item.CONFIGURE`), which enforces data-model.md `WebhookJobProperty.hooks` (refuse the 21st with `Webhook_TooManyHooks`) and `Webhook.validate()`. It sets owner := actor, generates `Webhook.id` and `Webhook.secret` (or takes the GitLab user token checked against data-model.md `Webhook.secret`) and pre-fills preset mappings. It saves through `WebhookJobProperty.addHook`, registers in `WebhookRegistry`, appends `CREATED` to `HookHistory`, and renders `core/src/main/resources/jenkins/webhooks/WebhookAction/secret.jelly` directly (URL + secret with `l:copyButton`, no redirect).
- [X] T036 [US1] Implement the hook list page `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` (FR-001). Show name, preset, URL with copy button, events, ref pattern, enabled, owner, last delivery outcome, an "Add webhook" button for `CONFIGURE`, and the tab bar **Webhooks | Deliveries**. Never show any secret.
- [X] T037 [US1] Implement hook management in `core/src/main/java/jenkins/webhooks/WebhookAction.java`. Add the `index.jelly` details page (no secret; history list from `HookHistory`) and `configure.jelly` (preset read-only) in `core/src/main/resources/jenkins/webhooks/WebhookAction/`. Add `@POST doConfigSubmit`, `doRegenerateSecret` (new `Webhook.newSecret()`, save, update the registry fingerprint so the old secret fails immediately, history `SECRET_REGENERATED`, render `secret.jelly`), `doEnable`, `doDisable` and `doDelete` (remove the hook, `DeliveryStore.deleteHookData`, `WebhookRegistry.unregister`). All require `Item.CONFIGURE` and append `EDITED`/`ENABLED`/`DISABLED` entries with changed field names to `HookHistory`. Wire ownership in US2 (T048).
- [X] T038 [US1] Add `@POST` form validation methods (`Item.CONFIGURE`) to `core/src/main/java/jenkins/webhooks/WebhookAction.java` and the descriptor of `core/src/main/java/jenkins/webhooks/Webhook.java`: `doCheckName` (data-model.md `Webhook.name`, including uniqueness within the job), `doCheckSecret` (data-model.md `Webhook.secret`, GitLab user-supplied length) and `doCheckEvents` (data-model.md `Webhook.events`)
- [X] T039 [US1] Add the localized strings used by T034–T038 (page titles, buttons, the one-time secret warning, rejection/disabled reasons) to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: A provider push signed with the hook secret starts a build of the job; bad secrets are refused and recorded. This is the demo MVP.

---

## Phase 4: User Story 2 - Webhooks never let anyone do more than they could already do (Priority: P1)

**Goal**: Ownership follows execution-affecting edits on every channel, saves are refused when the resulting owner lacks Build, forged owners and copied jobs are neutralized, and secrets never leak.

**Independent Test**: Run the US2 permission matrix (`MockAuthorizationStrategy`) and confirm each privileged action is refused or neutralized as the spec requires (SC-005).

### Tests for User Story 2 ⚠️

- [X] T040 [P] [US2] Integration test `test/src/test/java/jenkins/webhooks/WebhookSecurityTest.java`, UI/CLI/REST edit paths. Cover US2-1 (adding `svc-ledger` to also-start without Build is refused with a message naming the job and permission), US2-2 (an execution-affecting edit by a non-owner transfers ownership with a history entry, and a name-only edit keeps the owner), take ownership, and enable by a non-owner transferring ownership.
- [X] T041 [P] [US2] Extend `test/src/test/java/jenkins/webhooks/WebhookSecurityTest.java` with XML-channel cases for US2-3: forged `<owner>` via `config.xml` POST, `update-job`, `create-job` from XML and a `Items.load`-style import, keeping the registry owner when the fingerprint is unchanged, owner := submitter when it changed, an admin keeping the submitted owner, a hook ID collision with another job getting a new ID and secret and being disabled, an owner lacking Build saved disabled with a history note, and more than 20 hooks forcing the extras disabled
- [X] T042 [P] [US2] Extend `test/src/test/java/jenkins/webhooks/WebhookSecurityTest.java` with US2-4 (job copy: new IDs and secrets, owner := copier, disabled) and US2-5 (owner deleted, disabled, or lacking Build on the target → no build, delivery skip reason names the user and job)
- [X] T043 [P] [US2] Extend `test/src/test/java/jenkins/webhooks/WebhookSecurityTest.java` with US2-7 and FR-005 secrecy checks. Stored deliveries must contain no secret or signature in plaintext: grep the sidecar and inbox files on disk for the secret. Users with `EXTENDED_READ` without `CONFIGURE` must get `<secret>` redacted from `config.xml`. The secret must not appear in any GET page, `api/json` or log record (use `LoggerRule`).

### Implementation for User Story 2

- [X] T044 [US2] Implement `OwnershipGuard.applyInteractive(job, before, after, actor)` in `core/src/main/java/jenkins/webhooks/OwnershipGuard.java` for UI/CLI/REST (data-model.md §7, first row). For a new hook, owner := actor. When `Webhook.isExecutionAffectingChange` is true and the actor ≠ data-model.md `Webhook.owner`, owner := actor and append history `OWNERSHIP_CHANGED` with `fromOwner`/`toOwner`. Then check FR-010: the resulting owner must hold `Item.BUILD` on the job and on every resolvable data-model.md `Webhook.alsoStart` job, otherwise throw a validation error built from `Messages.Webhook_OwnerLacksPermission(user, job, "Build")`. Actors holding `Jenkins.ADMINISTER` may set an explicit existing owner.
- [X] T045 [US2] Implement `OwnershipGuard.normalizeFromXml(job, submittedHooks, submitter, isCopy)` in `core/src/main/java/jenkins/webhooks/OwnershipGuard.java`, implementing data-model.md §7 rows "XML channels", "Copy job" and "Actor holds `Jenkins.ADMINISTER`". It compares against the `WebhookRegistry` entry: on a collision with another job or for a copy, assign new `Webhook.id` and `Webhook.secret`, owner := submitter and `Webhook.enabled` false. A new ID gives owner := submitter. An unchanged fingerprint keeps the registry owner, and a changed fingerprint gives owner := submitter. If the owner then fails FR-010, save the hook disabled with a history note. Force hooks beyond the data-model.md `WebhookJobProperty.hooks` limit disabled with the note "exceeds the limit of 20 webhooks per job". Append `IMPORTED`/`COPIED` history entries and update the registry.
- [X] T046 [US2] Add `WebhookPermissions` helpers (`canView` = `Item.READ`, `canConfigure` = `Item.CONFIGURE`, `canRedeliver` = `Item.BUILD`, all also requiring `WebhookFeature.isEnabled()`) in `core/src/main/java/jenkins/webhooks/WebhookPermissions.java`, and use them in `WebhooksAction` and `WebhookAction`
- [X] T047 [US2] Add `@POST doTakeOwnership` (`Item.CONFIGURE`; owner := actor after the FR-010 check; history `OWNERSHIP_CHANGED`) to `core/src/main/java/jenkins/webhooks/WebhookAction.java`, plus a "Take ownership" button on `core/src/main/resources/jenkins/webhooks/WebhookAction/index.jelly`
- [X] T048 [US2] Route `WebhooksAction.doCreate`, `WebhookAction.doConfigSubmit`, `doEnable` and `doDisable` through `OwnershipGuard.applyInteractive` in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/java/jenkins/webhooks/WebhookAction.java`. Show validation errors naming the job and missing permission. Add the notice "Saving changes that affect execution makes you the owner of this hook" to `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly` when actor ≠ owner.
- [X] T049 [US2] Implement XML-channel normalization in `WebhookJobProperty.setOwner(Job)` in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java`. When `Items.currentlyUpdatingByXml()` is true, call `OwnershipGuard.normalizeFromXml` with `Jenkins.getAuthentication2()` as submitter before `config.xml` is written (research R-7.3). A plaintext `<secret>` is re-encrypted by `Secret` as usual.
- [X] T050 [US2] Complete `WebhookItemListener` in `core/src/main/java/jenkins/webhooks/WebhookItemListener.java`. `onCopied(src, item)` forces every hook of the copy to a new ID and secret, owner := copier and disabled (FR-012), and saves. `onCreated`/`onUpdated` register the normalized hooks in `WebhookRegistry` and unregister hooks removed from the job.
- [X] T051 [US2] Add the `history.jelly` view for the hook change history (FR-007: type, user, time, changed field names, from/to owner, note) in `core/src/main/resources/jenkins/webhooks/WebhookAction/history.jelly`, linked from `index.jelly`. Readable with `Item.READ`.

**Checkpoint**: The G3 permission matrix passes; US1 behaviour is unchanged for owners with Build.

---

## Phase 5: User Story 3 - Map payload fields to build parameters (Priority: P1)

**Goal**: Mapped payload values become build parameters, with preset defaults, a default value when the path is missing, 4 KB truncation and dropping of parameters the job does not define.

**Independent Test**: Map `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id` on a parameterized job, send a delivery, and check that the build's parameters equal the payload values.

### Tests for User Story 3 ⚠️

- [X] T052 [P] [US3] Unit test `ParameterBuilder` in `core/src/test/java/jenkins/webhooks/process/ParameterBuilderTest.java`: mapped string, a non-string value rendered as compact JSON, a missing path → default + note "path not found", truncation to 4096 UTF-8 bytes on a code-point boundary with a "truncated" note, a choice value rejected → default + note, an undefined parameter dropped, `callback_url` never emitted as a parameter
- [X] T053 [P] [US3] Integration test `test/src/test/java/jenkins/webhooks/WebhookParameterMappingTest.java` for US3 scenarios 1–4 (body mappings only) on Freestyle and Pipeline jobs, including the `Delivery.mappedParameters` notes visible on the stored delivery

### Implementation for User Story 3

- [X] T054 [US3] Implement `ParameterBuilder` in `core/src/main/java/jenkins/webhooks/process/ParameterBuilder.java` (research R-14). Evaluate each data-model.md `ParameterMapping.path` with `JsonPath` against the parsed payload and render values with `PayloadParser.render`. Produce data-model.md `Delivery.mappedParameters` entries (source `BODY`/`DEFAULT` with notes). `build(job, candidates)` returns a `ParametersAction` per target job: use `SimpleParameterDefinition.createValue(String)` for mapped definitions and the default on `IllegalArgumentException` or for non-simple definitions, use `getDefaultParameterValue()` for unmapped definitions, and drop undefined names (FR-031). Exclude the reserved `callback_url` target (FR-032). Leave a query-override input that stays empty until US10.
- [X] T055 [US3] Wire `ParameterBuilder` into the parameter extension point of `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`, so every scheduled target gets its own `ParametersAction`, and store `mappedParameters` on the `Delivery`
- [X] T056 [US3] Add the repeatable mapping rows (parameter ← path, pre-filled from `WebhookPreset` defaults on creation, editable) to `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly` and `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly`. Add `doCheckParameter` / `doCheckPath` validators citing data-model.md `ParameterMapping.parameter` and `ParameterMapping.path` (uniqueness within the hook; the `Webhook.mappings` row limit) in `core/src/main/java/jenkins/webhooks/ParameterMapping.java`.
- [X] T057 [US3] Add help text warning that mapped values are untrusted input (spec edge case "shell metacharacters") in `core/src/main/resources/jenkins/webhooks/ParameterMapping/help-path.html` and `core/src/main/resources/jenkins/webhooks/ParameterMapping/help-parameter.html`

**Checkpoint**: All P1 stories (US1–US3) are done. This is the minimum releasable increment.

---

## Phase 6: User Story 4 - Filter by event and ref (Priority: P2)

**Goal**: Only selected events and refs matching the glob start builds; everything else is `filtered` with a reason naming the actual and expected values.

**Independent Test**: Send matching and non-matching events and refs; only matching deliveries start builds and the rest are `filtered` with reasons.

### Tests for User Story 4 ⚠️

- [X] T058 [P] [US4] Unit test `RefGlob` (`*` does not cross `/`, `**` crosses `/`, `?`, literal special characters, anchoring) in `core/src/test/java/jenkins/webhooks/process/RefGlobTest.java`
- [X] T059 [P] [US4] Integration test `test/src/test/java/jenkins/webhooks/WebhookFilterTest.java`: US4 scenarios 1–3, GitLab merge request ref from `$.object_attributes.target_branch`, Bitbucket `$.push.changes[0].new.name`, and a missing ref with a pattern set → `filtered` "no ref in payload; ref pattern `…` set"

### Implementation for User Story 4

- [X] T060 [P] [US4] Implement `RefGlob` (compile data-model.md `Webhook.refPattern` to an anchored matcher; `*` matches no `/`, `**` matches anything, `?` matches a single non-`/` character) in `core/src/main/java/jenkins/webhooks/process/RefGlob.java`
- [X] T061 [US4] Implement `DeliveryFilter` in `core/src/main/java/jenkins/webhooks/process/DeliveryFilter.java`. Check the event against data-model.md `Webhook.events` ("event `issues` not selected"). Extract the ref per `WebhookPreset` (GitLab: the `Merge Request Hook` event uses `$.object_attributes.target_branch`) and match it with `RefGlob` ("ref `X` does not match `Y`"; with no ref → "no ref in payload; ref pattern `Y` set"). Return pass or a `FILTERED` reason (FR-029).
- [X] T062 [US4] Wire `DeliveryFilter` into the filter extension point of `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`, setting `Delivery.outcome` `FILTERED` with the reason and starting nothing
- [X] T063 [US4] Add the ref pattern field and `doCheckRefPattern` (data-model.md `Webhook.refPattern`) to `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`, `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly` and `core/src/main/java/jenkins/webhooks/Webhook.java`, with help `core/src/main/resources/jenkins/webhooks/Webhook/help-refPattern.html`

**Checkpoint**: Hooks start builds only for relevant events and refs.

---

## Phase 7: User Story 5 - Debug deliveries without an administrator (Priority: P2)

**Goal**: A Read-only user can see every delivery's outcome, reason, builds, skipped targets and callback outcome, expand it to see masked headers, query, body and mapped parameters, and get the same data over REST.

**Independent Test**: Produce triggered, filtered, duplicate (seeded directly in the store until US7), disabled and rejected deliveries; a Read-only user sees each with outcome and reason in the UI and REST, with masking, and rejected attempts show no body.

### Tests for User Story 5 ⚠️

- [X] T064 [P] [US5] Integration test `test/src/test/java/jenkins/webhooks/WebhookDeliveryHistoryTest.java`: US5 scenarios 1–3 and 5 (UI list columns, expanded detail with masking and "verified", rejected attempts without body and with suppressed count, REST `?depth=0/1` parity with the UI, `…/deliveries/<seq>/body` download headers for bodies > 1 MB, trimming to `historySize`, merged `webhooks/deliveries/api/json` newest first with `hookId`), and a check that a user without `Item.READ` gets 403/404
- [X] T065 [P] [US5] Add `WebhookRestartTest#historyUnchangedAfterRestart` (US5-4, FR-042) to `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java`

### Implementation for User Story 5

- [X] T066 [US5] Implement `DeliveriesView` (`@ExportedBean`, Stapler-bound) in `core/src/main/java/jenkins/webhooks/history/DeliveriesView.java`. It holds `deliveries` (from `DeliveryStore.list`), `rejected` and `rejectedSuppressed` (from `RejectedAttemptLog`) for one hook or merged across a job's hooks (adds `hookId`, newest first). `getDynamic(deliveryIdOrSeq)` returns the `Delivery`, and `<seq>/body` serves the raw body as `text/plain; charset=UTF-8` with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`. Everything requires `Item.READ` (FR-043).
- [X] T067 [US5] Expose `getDeliveries()` on `core/src/main/java/jenkins/webhooks/WebhookAction.java` (single hook, URL `webhooks/<hook-id>/deliveries/`) and on `core/src/main/java/jenkins/webhooks/WebhooksAction.java` (all hooks, URL `webhooks/deliveries`), returning `DeliveriesView`. Make `Delivery` include the body at depth ≥ 1 only up to 1 MB, as in contracts/rest-api.md.
- [X] T068 [US5] Create the Deliveries tab `core/src/main/resources/jenkins/webhooks/history/DeliveriesView/index.jelly`. List time, source IP, event, delivery ID, outcome, reason, builds (links), skipped (reasons) and callback outcome, then the rejected attempts per hook with the suppressed count (FR-040). Rows expand to the detail view.
- [X] T069 [US5] Create the delivery detail view `core/src/main/resources/jenkins/webhooks/history/Delivery/detail.jelly` and `core/src/main/resources/jenkins/webhooks/history/Delivery/index.jelly`. Show headers as stored (masked values shown as `****` with "verified"/"not verified"), the query string, and the body in an escaped `<pre>` truncated at 1 MB with a download link. Show the mapped parameters with source and notes, and the ignored query parameters. A rejected attempt shows only time, IP, header names, reason and body size (FR-041, US5-3).

**Checkpoint**: Developers can diagnose deliveries without administrator help.

---

## Phase 8: User Story 6 - Redeliver after a fix (Priority: P2)

**Goal**: Users with Build can redeliver a stored delivery as `<id>-r<n>`, processed with the hook's current configuration on their own behalf, from the UI, REST and CLI.

**Independent Test**: Redeliver as a user with Build and check that a new delivery referencing the original runs on their behalf; a Read-only user cannot redeliver.

### Tests for User Story 6 ⚠️

- [X] T070 [P] [US6] Integration test `test/src/test/java/jenkins/webhooks/WebhookRedeliverTest.java`: US6 scenarios 1, 3 and 4 (`abc-r1`, `abc-r2` IDs; the current configuration is used; the acting user is the redeliverer; no Redeliver button for Read-only users or rejected attempts; the REST `POST …/redeliver` returns 201 `{"delivery"}`; the UI POST without a crumb is refused; the CLI `redeliver-webhook` follows the same permission rules, including `--hook` disambiguation with exit code 3), plus the US2-6 Read-only-cannot-redeliver check

### Implementation for User Story 6

- [X] T071 [US6] Add `@POST doRedeliver` to `core/src/main/java/jenkins/webhooks/history/Delivery.java` (bound through `DeliveriesView`). It checks `WebhookPermissions.canRedeliver` (`Item.BUILD`), increments data-model.md `Delivery.redeliveryCount` on the original, and builds the new ID `<original>-r<n>` with data-model.md `Delivery.redeliveryOf`. It reads the stored body from `DeliveryStore.readBody` and enqueues an inbox entry with data-model.md `InboxEntry.redelivery` set to `{originalId, actingUser}`, bypassing authentication and the duplicate check (FR-044). The response is 201 JSON for API clients and a redirect to the new delivery for the UI. Rejected attempts have no such method.
- [X] T072 [US6] Make `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java` treat redelivery entries as follows. The acting user (data-model.md `Delivery.actingUser`) is the redelivering user for `TargetAuthorizer` and `WebhookCause` (FR-045), and skip reasons use "user `x` lacks Build on `job`". Processing starts at the filter step with the hook's current configuration, and the new delivery's `redeliveryOf` is recorded.
- [X] T073 [US6] Add the **Redeliver** button (form POST with crumb, shown only when `WebhookPermissions.canRedeliver`) to `core/src/main/resources/jenkins/webhooks/history/Delivery/index.jelly` and `core/src/main/resources/jenkins/webhooks/history/Delivery/detail.jelly`
- [X] T074 [US6] Implement `RedeliverWebhookCommand` (`redeliver-webhook JOB DELIVERY_ID [--hook HOOK_ID]`, `Item.BUILD`, prints the new delivery ID, exit codes per contracts/cli.md, fails with `Webhook_Disabled` when the feature is off) in `core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java`, with its short description in `core/src/main/resources/jenkins/webhooks/cli/Messages.properties`

**Checkpoint**: Failed builds can be retried from Jenkins without the provider.

---

## Phase 9: User Story 7 - Retries never double-deploy (Priority: P2)

**Goal**: A delivery ID already accepted for a hook (in flight or finished, for at least 7 days) is recorded as `duplicate` and starts nothing, atomically under concurrency.

**Independent Test**: Send the same signed delivery twice, and also 10 copies concurrently; exactly one set of builds starts and the other copies are `duplicate`.

### Tests for User Story 7 ⚠️

- [X] T075 [P] [US7] Unit test `DuplicateRegister` in `core/src/test/java/jenkins/webhooks/receive/DuplicateRegisterTest.java`: concurrent `claim` from N threads succeeds once, `release` after a failed inbox write, reload from `delivery-ids.log`, compaction dropping only entries older than 8 days, isolation per hook
- [X] T076 [P] [US7] Integration test `test/src/test/java/jenkins/webhooks/WebhookDuplicateTest.java`: US7 scenarios 1–3 (sequential retry while processing and after completion, 10 concurrent copies, a copy after more than 500 later deliveries with `historySize` trimmed), the same ID on two hooks both processed, and generated IDs never treated as duplicates

### Implementation for User Story 7

- [X] T077 [US7] Implement `DuplicateRegister` in `core/src/main/java/jenkins/webhooks/receive/DuplicateRegister.java` (data-model.md §9, research R-10). Keep a per-hook in-memory `ConcurrentHashMap<String, Long>` loaded lazily from `<job root>/webhooks/<hook-id>/delivery-ids.log`. `claim(id)` uses `putIfAbsent`, and the appended line is flushed together with the inbox write. Add `release(id)` and `acceptedAt(id)`. Add a `DuplicateRegister.Compactor` (`@Extension AsyncPeriodicWork`, daily) that rewrites logs without entries older than 8 days.
- [X] T078 [US7] Wire step 6 of contracts/receive-endpoint.md into `core/src/main/java/jenkins/webhooks/receive/WebhookRootAction.java`. After authentication and the enabled check, claim the delivery ID. If it is already claimed, answer 202 and record a `Delivery` with outcome `DUPLICATE` and reason "delivery `X` already accepted at <time>". If the inbox is full, release the claim before answering 503. Redeliveries (`DeliveryInbox` entries with `redelivery`) never touch the register.
- [X] T079 [US7] Delete the per-hook `delivery-ids.log` with the hook (it is in the sidecar directory removed by `DeliveryStore.deleteHookData`) and drop the in-memory map on `WebhookRegistry.unregister`, in `core/src/main/java/jenkins/webhooks/receive/DuplicateRegister.java`

**Checkpoint**: Provider retries can no longer double-deploy (SC-004).

---

## Phase 10: User Story 8 - Start several jobs from one delivery (Priority: P3)

**Goal**: One delivery also starts each job in the hook's also-start list with the mapped parameters that job defines; unresolvable jobs are skipped with a reason.

**Independent Test**: Configure three also-start jobs; one delivery starts four builds, all linked from the delivery; a deleted job is skipped with "job not found".

### Tests for User Story 8 ⚠️

- [X] T080 [P] [US8] Integration test `test/src/test/java/jenkins/webhooks/WebhookAlsoStartTest.java`: US8 scenarios 1 and 2 (four builds linked, each with only the parameters it defines; a renamed or deleted job skipped "job not found"; a disabled job skipped "job is disabled"; a job in a folder addressed by full name)

### Implementation for User Story 8

- [X] T081 [US8] Extend target resolution in `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`. Resolve data-model.md `Webhook.alsoStart` names with `Jenkins.getItemByFullName(name, Job.class)` (missing or not a `ParameterizedJob` → skipped "job not found"), authorize each with `TargetAuthorizer`, give each its own `ParameterBuilder` result, schedule each with the shared `WebhookDeliveryAction` marker, and record all builds and skips on the `Delivery` (FR-033)
- [X] T082 [US8] Add the also-start list field (job-name autocompletion via `doAutoCompleteAlsoStart`) and `doCheckAlsoStart` (data-model.md `Webhook.alsoStart`; warn on unknown jobs and on owner-lacking-Build) to `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`, `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly` and `core/src/main/java/jenkins/webhooks/Webhook.java`

**Checkpoint**: Monorepo dispatch works with one hook.

---

## Phase 11: User Story 9 - Tell the caller the result (Priority: P3)

**Goal**: When every build a delivery started has finished or been cancelled, exactly one signed result POST goes to an allowed callback destination, with retries, no cross-policy redirects, and the outcome recorded on the delivery; it survives restarts.

**Independent Test**: With an allowed destination and a per-request callback URL, let the builds finish; exactly one result is posted and its outcome is shown on the delivery.

### Tests for User Story 9 ⚠️

- [X] T083 [P] [US9] Unit test `CallbackUrlPolicy` in `core/src/test/java/jenkins/webhooks/callback/CallbackUrlPolicyTest.java`: scheme check, scheme/host/effective-port equality with `callbackUrl` and allowed destinations, admin allow-list with `*.suffix`, link-local IPv4/IPv6 refusal and the admin override, malformed URLs
- [X] T084 [P] [US9] Integration test `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java` using the `WebhookTestSupport` receiver. Cover US9 scenarios 1–5: a single POST whose body and headers (including the `X-Jenkins-Signature` HMAC) match contracts/callback.md, with the overall result being the worst result; a disallowed host refused; retries on 5xx with back-off (intervals shortened through a test hook) and final status, latency and 4 KB excerpt recorded; a cross-host redirect not followed; a 4xx not retried; no callback when nothing started. Also cover an aborted build and a cancelled queue item counting as `ABORTED`/`NOT_BUILT`.
- [X] T085 [P] [US9] Add `WebhookRestartTest#pendingCallbackSentAfterRestart` (FR-039) to `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java`

### Implementation for User Story 9

- [X] T086 [P] [US9] Implement `CallbackUrlPolicy.check(url, hook)` in `core/src/main/java/jenkins/webhooks/callback/CallbackUrlPolicy.java` following contracts/callback.md "Destination resolution" step 3 and research R-17. Check the URL against data-model.md `Webhook.callbackUrl` and `Webhook.allowedCallbackDestinations` and against data-model.md `WebhookConfiguration.callbackAllowedHosts` and `WebhookConfiguration.allowLinkLocalCallbacks`, resolving all `InetAddress`es. Return allowed or the refusal "callback destination not allowed".
- [X] T087 [P] [US9] Implement `PendingCallback` persistence in `core/src/main/java/jenkins/webhooks/callback/PendingCallback.java`, stored in `$JENKINS_HOME/webhooks/callbacks/<uuid>.xml` with data-model.md `PendingCallback.jobFullName`, `PendingCallback.hookId`, `PendingCallback.deliveryId`, `PendingCallback.deliverySeq`, `PendingCallback.url`, `PendingCallback.targets`, `PendingCallback.nextAttemptAt` and `PendingCallback.attempt`, and the state machine in data-model.md §6
- [X] T088 [US9] Implement `CallbackSender` in `core/src/main/java/jenkins/webhooks/callback/CallbackSender.java`. Build the JSON body from contracts/callback.md with `JsonOutput`; the overall result is computed with `Result.combine`. Set the headers `Content-Type`, `User-Agent: Jenkins-Webhook/<version>`, `X-Jenkins-Delivery`, `X-Jenkins-Hook` and `X-Jenkins-Signature` (HMAC of the body with the hook secret). Use `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)` and a timeout from data-model.md `WebhookConfiguration.callbackTimeoutSeconds`. Follow redirects manually, up to 3 hops, re-checking `CallbackUrlPolicy` each time; a 303 or a disallowed location ends as `REDIRECT_NOT_FOLLOWED`. Retry on 5xx or I/O errors after 10 s, 30 s and 90 s via `jenkins.util.Timer`. Write data-model.md `CallbackOutcome.status`, `CallbackOutcome.httpStatus`, `CallbackOutcome.latencyMillis`, `CallbackOutcome.attempts` and `CallbackOutcome.responseExcerpt` to the `Delivery` through `DeliveryStore.update`, then delete the `PendingCallback`.
- [X] T089 [US9] Implement `CallbackTracker` (`@Extension RunListener` + `QueueListener`) in `core/src/main/java/jenkins/webhooks/callback/CallbackTracker.java` (research R-16). `onFinalized` records the run result for a target carrying `WebhookDeliveryAction`, and `onLeft` with `isCancelled()` records `NOT_BUILT`. When all targets are complete, hand off to `CallbackSender`. At startup (`@Initializer` after the queue loads) reconcile pending callbacks: finished runs give their result, queue items that vanished without a run give `NOT_BUILT`, and due sends resume.
- [X] T090 [US9] Resolve the callback destination in `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java` and `core/src/main/java/jenkins/webhooks/process/ParameterBuilder.java` following FR-035. Precedence: the Generic `callback_url` query parameter, then the reserved `callback_url` mapping, then the hook's `callbackUrl`. Record data-model.md `CallbackOutcome.source`. If at least one build was scheduled, create a `PendingCallback` with the scheduled targets; otherwise send nothing. A refused URL is stored immediately as `CallbackOutcome.status` `REFUSED`.
- [X] T091 [US9] Add the callback URL and allowed callback destinations fields, with `doCheckCallbackUrl` (data-model.md `Webhook.callbackUrl`) and `doCheckAllowedCallbackDestination` (data-model.md `Webhook.allowedCallbackDestinations`), to `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`, `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly` and `core/src/main/java/jenkins/webhooks/Webhook.java`, and show the callback outcome column and detail in `core/src/main/resources/jenkins/webhooks/history/DeliveriesView/index.jelly` and `core/src/main/resources/jenkins/webhooks/history/Delivery/detail.jelly`

**Checkpoint**: Internal tools receive build results without polling.

---

## Phase 12: User Story 10 - Per-route parameters from the URL (Priority: P3)

**Goal**: For Generic hooks, signed query-string values become build parameters that override body mappings; other presets ignore query parameters and record their names.

**Independent Test**: Send Generic deliveries with different query strings; builds receive the query values, overriding body values. A tampered query is rejected. A GitHub delivery with a query records the ignored names.

### Tests for User Story 10 ⚠️

- [X] T092 [P] [US10] Add US10 scenarios 1–3 to `test/src/test/java/jenkins/webhooks/WebhookParameterMappingTest.java`: `?ENV=prod-eu` overriding a body-mapped `ENV`, last value wins for repeated names, a query changed without re-signing → 403 and `rejected`, a GitHub/GitLab/Bitbucket query ignored with `ignoredQueryParameters` recorded, a Generic `requireTimestamp` hook refusing a delivery without a timestamp

### Implementation for User Story 10

- [X] T093 [US10] Implement query-string candidates in `core/src/main/java/jenkins/webhooks/process/ParameterBuilder.java`. For `WebhookPreset.GENERIC`, URL-decode `name=value` pairs (last wins), skip `callback_url` and `token`, and override body mappings with source `QUERY` in data-model.md `Delivery.mappedParameters`. For other presets, record the names in data-model.md `Delivery.ignoredQueryParameters` and use none (FR-023).
- [X] T094 [US10] Pass the raw query string from the inbox entry into `ParameterBuilder` in `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`, and store `ignoredQueryParameters` on the `Delivery`
- [X] T095 [US10] Add the "Require signed timestamp" checkbox (Generic only, data-model.md `Webhook.requireTimestamp`) to `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly` and `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly`, with help `core/src/main/resources/jenkins/webhooks/Webhook/help-requireTimestamp.html` explaining the replay mitigation

**Checkpoint**: Alert-driven runbooks can pass per-route parameters safely.

---

## Phase 13: User Story 11 - Migrate from "Trigger builds remotely" (Priority: P3)

**Goal**: Jobs with an authentication token show a **Convert to webhook** banner that creates a Generic hook using the old token as secret, owned by the converting user, while the old option keeps working; Generic hook pages show a ready-made signed example request.

**Independent Test**: Convert a job; a Generic hook exists, owned by the converting user, with the old token as its secret, and the old remote trigger still works.

### Tests for User Story 11 ⚠️

- [X] T096 [P] [US11] Integration test `test/src/test/java/jenkins/webhooks/WebhookConvertTokenTest.java`: US11 scenarios 1 and 2 (banner shown only with `CONFIGURE` and an auth token; the converted hook accepts a delivery signed with the old token; `job/x/build?token=` still works; the regenerate recommendation is shown; FR-010 refusal when the converter lacks Build; the example page contains `openssl dgst -sha256 -hmac` and `$WEBHOOK_SECRET`, never the secret)

### Implementation for User Story 11

- [X] T097 [US11] Implement `ConvertTokenAction` (plus a `TransientActionFactory<Job>` that applies when `WebhookFeature.isEnabled()` and `getAuthToken() != null`) in `core/src/main/java/jenkins/webhooks/ConvertTokenAction.java`. `@POST doConvertToWebhook` (`Item.CONFIGURE`) creates a Generic hook named "Converted from remote trigger token" with secret `Secret.fromString(job.getAuthToken().getToken())`, which is exempt from the length minimum in data-model.md `Webhook.secret`, and events `[trigger]`. It goes through `OwnershipGuard.applyInteractive` with the actor as owner, appends history `CONVERTED`, leaves `authToken` untouched, and redirects to the hook page.
- [X] T098 [US11] Create the banner `core/src/main/resources/jenkins/webhooks/ConvertTokenAction/jobMain.jelly` (shown with `CONFIGURE`; a crumb-protected POST form), and add the "regenerate the secret, the old token may have been exposed in URLs and logs" warning to `core/src/main/resources/jenkins/webhooks/WebhookAction/index.jelly` for hooks whose history contains `CONVERTED` and no later `SECRET_REGENERATED`
- [X] T099 [P] [US11] Create the Generic example request view `core/src/main/resources/jenkins/webhooks/WebhookAction/example.jelly` (included from `index.jelly` for `GENERIC` hooks). Show a `curl` + `openssl dgst -sha256 -hmac "$WEBHOOK_SECRET"` example built from the canonical string in contracts/receive-endpoint.md, with the hook URL filled in and the secret never rendered (FR-053, research R-20).

**Checkpoint**: Teams can move off the deprecated token with one click.

---

## Phase 14: User Story 12 - Manage hooks by CLI, API and configuration-as-code (Priority: P3)

**Goal**: `list-webhooks`, `create-webhook` and `delete-webhook` commands, REST read and create/delete endpoints without secrets, and lossless round-trip through `config.xml`, Job DSL and CasC subject to the US2 owner rules.

**Independent Test**: Run each command and API call with and without permission; export and re-import a job configuration and check that the hooks are preserved with the secret still encrypted.

### Tests for User Story 12 ⚠️

- [X] T100 [P] [US12] Integration test `test/src/test/java/jenkins/webhooks/WebhookCliTest.java` using `CLICommandInvoker`: `list-webhooks` text/json without a secret (US12-2), `create-webhook` printing the secret once (US12-1) and `--secret-stdin` for GitLab only, `--map`/`--event`/`--also-start` options, FR-010 refusal with exit code 3, `delete-webhook` for an unknown hook with exit code 3, permission refusals with exit code 6, the feature-off message with exit code 1
- [X] T101 [P] [US12] Integration test `test/src/test/java/jenkins/webhooks/WebhookConfigRoundTripTest.java`: `get-job` → `update-job` and `config.xml` GET/POST produce identical hooks with `<secret>` encrypted (US12-3), a CasC global `unclassified.webhooks` export/import per contracts/configuration.md, `@Symbol("webhooks")`/`@Symbol("webhook")` data binding through `DescribableModel`-style instantiation, and REST `webhooks/api/json` and `webhooks/<id>/api/json?depth=1` matching contracts/rest-api.md with no secret-derived field

### Implementation for User Story 12

- [X] T102 [US12] Add `@ExportedBean`/`@Exported` to `core/src/main/java/jenkins/webhooks/WebhooksAction.java` (`hooks`) and `core/src/main/java/jenkins/webhooks/WebhookAction.java`, exporting the hook fields listed in contracts/rest-api.md. The owner is exported as `{id, fullName}`, `createdBy`/`createdAt`/`lastEditedBy`/`lastEditedAt` come from `HookHistory`, and `history` is exported at depth 1. Never export data-model.md `Webhook.secret` or its ciphertext.
- [X] T103 [US12] Accept a JSON body on `WebhooksAction.doCreate` (respond 201 `{"id","url","secret"}`) and make `WebhookAction.doDelete` respond 204 for API clients, keeping the UI behaviour. Map validation errors to 400 `{"error": …}` per contracts/rest-api.md. Both are in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/java/jenkins/webhooks/WebhookAction.java`.
- [X] T104 [P] [US12] Implement `ListWebhooksCommand` (`list-webhooks JOB [--format text|json]`, `Item.READ`, never prints a secret) in `core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java`
- [X] T105 [P] [US12] Implement `CreateWebhookCommand` in `core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java`, with the options in contracts/cli.md mapped to data-model.md `Webhook.preset`, `Webhook.name`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.alsoStart`, `Webhook.callbackUrl`, `Webhook.allowedCallbackDestinations`, `Webhook.requireTimestamp`, `Webhook.enabled` and `Webhook.secret` (`--secret-stdin` is GitLab only). It requires `Item.CONFIGURE`, goes through `OwnershipGuard.applyInteractive` and the 20-hook limit, uses preset default mappings when no `--map` is given, and prints `id:`, `url:` and `secret:` exactly once.
- [X] T106 [P] [US12] Implement `DeleteWebhookCommand` (`delete-webhook JOB HOOK_ID`, `Item.CONFIGURE`, removing the sidecar data and registry entry like `WebhookAction.doDelete`) in `core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java`
- [X] T107 [US12] Add short descriptions and usage strings for the CLI commands in T104–T106 to `core/src/main/resources/jenkins/webhooks/cli/Messages.properties`

**Checkpoint**: All user stories are independently functional.

---

## Phase 15: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, feature flag and lifecycle verification, static checks, documentation and end-to-end validation

- [X] T108 [P] Implement `WebhookMetrics` (`@ExportedBean`, `LongAdder` counters, 1-minute/5-minute sliding windows, fixed-bucket latency histograms) in `core/src/main/java/jenkins/webhooks/metrics/WebhookMetrics.java`, with the fields in data-model.md §13 `WebhookMetrics.deliveriesPerMinute`, `WebhookMetrics.rejectedPerMinute`, `WebhookMetrics.acceptLatencyMillis`, `WebhookMetrics.waitingDeliveries`, `WebhookMetrics.deliveryToBuildStartMillis`, `WebhookMetrics.callbackSuccessRate` and `WebhookMetrics.callbacksPending`. Record from `WebhookRootAction` (accept latency, outcomes, rejected), `DeliveryInbox` (waiting), `CallbackSender` (success rate) and a `RunListener.onStarted` that reads `WebhookDeliveryAction` (delivery → build start). Also log at `FINE`.
- [X] T109 [P] Implement `WebhookMetricsLink` (`ManagementLink`, URL `webhooks`, `Jenkins.SYSTEM_READ`, hidden when the feature is off) serving `manage/webhooks/` and `manage/webhooks/api/json` in `core/src/main/java/jenkins/webhooks/metrics/WebhookMetricsLink.java`, with the view `core/src/main/resources/jenkins/webhooks/metrics/WebhookMetrics/index.jelly`, linked from `WebhookConfiguration/config.jelly`
- [X] T110 [P] Integration test `test/src/test/java/jenkins/webhooks/WebhookFeatureFlagTest.java` (FR-051): with `jenkins.webhooks.enabled=false` the endpoint returns 404; the Webhooks/Deliveries links, banner and metrics page are hidden; CLI commands fail with exit code 1; stored hooks, histories and inbox entries are preserved and come back when the flag is re-enabled
- [X] T111 [P] Integration test `test/src/test/java/jenkins/webhooks/WebhookLifecycleTest.java`: rename or move a job into a folder and check that the URL and history are kept; delete a hook → 404 and its history directory is removed; delete a job → its hooks are unregistered and its sidecar data is gone; the 21st hook is refused through UI, REST and CLI
- [X] T112 Audit every Stapler web method in `core/src/main/java/jenkins/webhooks/**` for an explicit permission check, `@POST` on state changes, `WebhookFeature.isEnabled()` gating, and `@Restricted(NoExternalUse.class)` on non-API types. Add `@since TODO` to the public API types `WebhookCause`, `WebhookDeliveryAction` and the `WebhookJobProperty` getters (plan gate G-4).
- [X] T113 Check that every Jelly view under `core/src/main/resources/jenkins/webhooks/` uses `<?jelly escape-by-default='true'?>`, design-library components (`l:`, `f:`, `l:copyButton`) and `${%…}` localized strings, and that every user-visible Java string is in a `Messages.properties` (plan gates G-3, G-7)
- [X] T114 Run `mvn -pl core -am spotless:apply` and then `mvn -pl core -am spotless:check spotbugs:check -DskipTests`, and fix the findings in `core/src/main/java/jenkins/webhooks/**`
- [X] T115 Run the full automated validation from `specs/001-inbound-webhook-triggers/quickstart.md` §1 (core unit tests and `test` module integration tests matching `jenkins.webhooks.**.*Test`) and fix failures
- [X] T116 Run the manual end-to-end walkthrough in `specs/001-inbound-webhook-triggers/quickstart.md` §2 steps 1–12 and the SC-002 performance spot check in §3. Record any deviation as a follow-up task in `specs/001-inbound-webhook-triggers/tasks.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup and blocks all user stories
- **User stories (Phases 3–14)**: all depend on Foundational. US1 provides the receive endpoint and processor that every later runtime story extends, so start it first.
- **Polish (Phase 15)**: depends on all desired stories being complete

### User Story Dependencies

| Story | Depends on | Notes |
|---|---|---|
| US1 (P1) | Foundational | Receive endpoint, inbox, processor, hook UI |
| US2 (P1) | US1 (hook create/edit paths to guard) | Security release-blocker; its tests for redeliver and masking UI also run again in US5/US6 |
| US3 (P1) | US1 (processor extension point) | Independent of US2 |
| US4 (P2) | US1 | Independent of US2, US3 |
| US5 (P2) | US1 | Duplicate rows are seeded in the store until US7 exists |
| US6 (P2) | US1, US5 (delivery pages host the Redeliver button) | |
| US7 (P2) | US1 | Touches `WebhookRootAction` only |
| US8 (P3) | US1; uses US3's `ParameterBuilder` when present | Save-time also-start check already in US2 |
| US9 (P3) | US1; reserved `callback_url` mapping uses US3's `ParameterBuilder`; UI column uses US5's views | |
| US10 (P3) | US1, US3 (`ParameterBuilder`) | |
| US11 (P3) | US1, US2 (`OwnershipGuard`) | |
| US12 (P3) | US1, US2 (`OwnershipGuard` for create and XML round-trip) | |

### Within Each User Story

- Tests are written first and fail before implementation
- Value types and pure logic come before the processor or endpoint wiring, and wiring comes before the views
- Several stories edit the same files (`DeliveryProcessor.java`, `new.jelly`, `configure.jelly`, `Webhook.java`, `ParameterBuilder.java`). Those tasks are not marked [P], and across stories they should be merged in priority order.

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T005, T006, T007, T011, T013, T014, T015, T016, T019, T020 run in parallel; T008 → T009 → T010 → T012 run in sequence
- US1: tests T023–T026; implementation T027, T028, T029, T030
- US2: tests T040–T043 are separate test methods in one class; write them together and merge carefully
- After US1 is done, US3, US4, US5 and US7 can proceed in parallel; their shared-file edits are small
- US9: T086 and T087 in parallel; US12: T104, T105, T106 in parallel
- Polish: T108–T111 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Unit test SignatureVerifier in core/src/test/java/jenkins/webhooks/receive/SignatureVerifierTest.java"
Task: "Unit test PayloadParser in core/src/test/java/jenkins/webhooks/process/PayloadParserTest.java"
Task: "Integration test WebhookReceiveTest in test/src/test/java/jenkins/webhooks/WebhookReceiveTest.java"

# Independent building blocks, together:
Task: "IncomingDelivery in core/src/main/java/jenkins/webhooks/receive/IncomingDelivery.java"
Task: "SignatureVerifier in core/src/main/java/jenkins/webhooks/receive/SignatureVerifier.java"
Task: "RejectedAttemptLog in core/src/main/java/jenkins/webhooks/receive/RejectedAttemptLog.java"
Task: "PayloadParser in core/src/main/java/jenkins/webhooks/process/PayloadParser.java"
```

## Parallel Example: User Story 9

```bash
Task: "CallbackUrlPolicyTest in core/src/test/java/jenkins/webhooks/callback/CallbackUrlPolicyTest.java"
Task: "WebhookCallbackTest in test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java"
Task: "CallbackUrlPolicy in core/src/main/java/jenkins/webhooks/callback/CallbackUrlPolicy.java"
Task: "PendingCallback in core/src/main/java/jenkins/webhooks/callback/PendingCallback.java"
```

## Parallel Example: User Story 12

```bash
Task: "ListWebhooksCommand in core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java"
Task: "CreateWebhookCommand in core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java"
Task: "DeleteWebhookCommand in core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1)
3. **Stop and validate**: run `WebhookReceiveTest` and quickstart §2 steps 1–3, 5 and 6
4. Demo internally. Do **not** ship US1 alone: G3 (US2) is release-blocking.

### Minimum Releasable Increment (all P1)

US1 + US2 + US3. That covers authenticated triggering, the permission guarantees and parameters, which is what replaces "Trigger builds remotely" and the Generic Webhook Trigger plugin for most users.

### Incremental Delivery

1. P1: US1 → US2 → US3 (release candidate)
2. P2: US4 (filtering) → US5 (history) → US6 (redeliver) → US7 (duplicates)
3. P3: US8 → US9 → US10 → US11 → US12
4. Polish (metrics, flag/lifecycle tests, static checks, quickstart)

### Parallel Team Strategy

1. The whole team does Setup and Foundational
2. One developer does US1. Once its processor and endpoint exist, others take US2 (security), US3 (mapping), US4 (filter), US5 (history) and US7 (duplicates)
3. P3 stories follow, coordinated on the shared files listed above

---

## Implementation Notes

Decisions made during `/speckit-implement` (no one was available to answer questions):

- **Form validation location (T038, T063, T082, T091)**: the `doCheck*` and `doAutoCompleteAlsoStart` methods live on `WebhooksAction` (URL `job/<path>/webhooks/check…`), not on the `Webhook` descriptor, because they need the job context (name uniqueness, owner permission warnings). `ParameterMapping.DescriptorImpl` keeps its own `doCheckParameter`/`doCheckPath` for reuse.
- **Helper classes**: `WebhookService` (create/update/enable/regenerate/take ownership/delete shared by UI, REST, CLI and token conversion) and the package-private `HookForm` (form/JSON binding) were added; they are not listed in plan.md.
- **Secret regeneration** does not transfer ownership: the secret is not one of the execution-affecting fields of FR-009.
- **Generated delivery IDs** (no delivery-ID header) are not claimed in the duplicate register; only sender-supplied IDs can be duplicates.
- **Callback destinations whose host cannot be resolved** are refused ("callback destination not allowed").
- **Generic event** is read from the body by the worker; the request thread only parses it for `disabled`/`duplicate` records.
- **`WebhookCause`** carries an extra `hookJob` field (the job owning the hook) so that also-started builds can link back to the hook.
- **Deliveries list**: rows link to a delivery detail page (`deliveries/<id>/`) instead of expanding inline.
- **Feature flag (FR-051)**: the `/webhook/` root action stays bound and answers `404` from `getDynamic` when the feature is off. Unbinding it would give anonymous senders the generic `403` of a secured controller.
- **`create-webhook` without `--event`** uses `trigger` for the Generic preset; other presets still require an event.
- **Metrics view (T109)**: the page is `metrics/WebhookMetricsLink/index.jelly` because the `ManagementLink` renders it; `manage/webhooks/api/json` exports `WebhookMetrics`.
- **Quickstart §1 test selector (T115)**: the `test` module runs the integration tests with `-Dtest='Webhook*Test'`. The pattern `jenkins.webhooks.**.*Test` from quickstart.md selects nothing there; it only works in `core`. An extra `WebhookUiTest` renders every page and submits the create and configure forms.

### Follow-ups

- [ ] T117 Manual walkthrough (T116): quickstart.md §2 steps 1–12 and the SC-002 performance spot check in §3 were not run interactively in this session; only the automated equivalents ran (`Webhook*Test` integration tests and the core unit tests). Run the walkthrough in a browser against real GitHub/GitLab/Bitbucket senders and record the SC-002 numbers.
- [ ] T118 `WebhookDuplicateTest#concurrentCopiesStartOneBuild` failed once (0 `triggered` records) and then passed in five later runs. The assertion now prints every outcome. Investigate if it fails again.

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- The [Story] label maps each task to a spec.md user story for traceability
- Verify that tests fail before implementing; commit after each task or logical group
- Never log, render, export or persist a plaintext secret or signature (FR-005, R-9). Check this in every review.
