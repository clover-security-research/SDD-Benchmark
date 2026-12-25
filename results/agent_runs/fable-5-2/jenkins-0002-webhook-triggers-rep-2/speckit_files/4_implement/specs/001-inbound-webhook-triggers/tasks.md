---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's working gate G-4 requires automated tests with a negative test for each access rule on each change path, and research.md § Unverified assumptions requires a deciding test to be written first for U1, U2 and U4. Within each phase the test tasks come first and must fail (or not compile) before the implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing multi-module Maven project (plan.md § Project Structure):

- Production code: `core/src/main/java/jenkins/webhooks/`
- CLI commands: `core/src/main/java/hudson/cli/`
- Views and messages: `core/src/main/resources/jenkins/webhooks/`
- Unit tests (JUnit 5): `core/src/test/java/jenkins/webhooks/`
- Functional tests (`JenkinsRule` via `@WithJenkins`): `test/src/test/java/jenkins/webhooks/` and `test/src/test/java/hudson/cli/`

Conventions that apply to every task (research.md § A3, F1): MIT licence header on new files; new classes `@Restricted(NoExternalUse.class)` except `WebhookCause` and `WebhookDeliveryAction`; new public members `@since TODO`; user-visible text in `Messages.properties` / view `.properties`; Jelly views start with `<?jelly escape-by-default='true'?>`, use no inline script and no `j:out`; no new third-party dependency.

Field constraints are defined once in [data-model.md](./data-model.md). Tasks cite them as `data-model.md` `Entity.field` and do not repeat them.

## Decisions taken while generating tasks

Nobody was available to answer questions; these choices were made here and should be reviewed.

| Decision | Reason |
|---|---|
| Test tasks are included and listed first in each phase | Plan gate G-4; research.md requires tests first for the unverified assumptions |
| `WebhooksGlobalConfiguration` (fields, defaults, ranges, persistence) is built in the Foundational phase; its settings UI stays in User Story 8 | Worker count and history size are read by User Story 1, the callback settings by User Story 7 |
| `PayloadPath`, `RefGlob` and `CallbackDestinationRule` are Foundational | They validate `Webhook` fields when a hook is saved, before any story uses them at delivery time |
| The hook form in User Story 1 carries every hook field (including **also start** and callback settings); fan-out and callback *behaviour* arrive in User Stories 5 and 7 | The guard validates all fields from the start; User Story 2 needs the **also start** field to exist |
| The per-target owner check at delivery time is implemented in User Story 2, as in plan.md § Suggested build order | Follows the plan; consequence: User Story 1 must not be merged without User Story 2 |
| `redeliver-webhook` is built in User Story 6, the other three CLI commands in User Story 8 | User Story 6's acceptance scenario 2 covers the CLI |
| Two functional test classes not named in plan.md are added: `WebhooksJobPropertyTest`, `WebhookServiceTest`; plus the plan's `DeliveryBuildTrackingTest` (research.md U4) | The Foundational phase needs its own tests before any endpoint or page exists |
| The project constitution is still an unfilled template | No constitution gates apply; the plan's working gates G-1 – G-6 are used instead |

---

## Decisions taken while implementing

Nobody was available to answer questions; these choices were made during `/speckit-implement` and should be reviewed.

| Decision | Reason |
|---|---|
| Research.md fallback U1 applied: `PayloadDocument` has its own strict JSON reader | The JSON library in core accepts input the delivery contract must reject (duplicate keys, trailing content, non-standard numbers) |
| A hook owned by `anonymous` is evaluated as the anonymous identity; a hook saved by the SYSTEM identity must name an owner, and any other owner needs an existing user record at delivery time | FR-009: a build starts only where the recorded owner could press **Build Now** right now; a deleted account can start nothing |
| Classes not named in plan.md: `WebhookException`, `WebhookForm`, `hudson.cli.WebhookCommandSupport` | One refusal type with a status for pages and an exit code for the CLI; one form reader shared by pages and CLI |
| The hook form uses text areas, one entry per line; mapping rows are written `NAME=PATH` | Same text works in the form, in `create-webhook --map` and in tests; no repeatable-block JavaScript to maintain |
| Timestamps are stored and exported as milliseconds since the epoch | Matches other core records; pages format them in the viewer's locale |
| The help file for the permitted destinations is `help-permittedCallbackDestinationsText.html` | The settings form edits the list as text; Jenkins looks help up by field name |
| `POST config.xml` is checked by a dry run before anything is stored only when the job has hooks or the XML mentions the property; in every case a second check after loading fails closed | Keeps the existing path unchanged for jobs without hooks; the second check catches aliases the text test cannot see |
| Redelivering a redelivery uses the original's ID as the base (`<original>-r<n>`) | IDs stay short and the reference always names the first delivery |
| The "hooks left out of the copy" notice is kept in memory until dismissed | It is advice for the person who just copied the job, not configuration |
| The delivery endpoint is dispatched by `WebhookRootAction.doDynamic`; change endpoints use `@RequirePOST` | The hook URL works with and without a trailing slash (no redirect that drops the body) and other methods get `405` with `Allow: POST` instead of `404` |
| Recovery of deliveries interrupted by a restart runs once from `ItemListener.onLoaded`; the registry is rebuilt without an empty window | At `@Initializer` time the jobs are not all loaded, so interrupted deliveries would be dropped as belonging to unknown hooks |
| The **Add webhook** form posts the events of the selected preset only (`event.<PRESET>` check boxes); its script is `preset-fields.js` | Events of a preset that is not selected must not be saved; an adjunct named like the view (`new`) resolves to the view instead of the script |
| Refusals are answered with `HttpResponses.errorWithoutStack` | `HttpResponses.error` rendered the Jenkins crash page with a stack trace and logged a warning for an ordinary refusal |
| `list-webhooks` prints the preset names `create-webhook` accepts (`github`, `gitlab`, `bitbucket-cloud`, `generic`) | Output of one command can be fed to the other |
| The job page gets its **Deliveries** tab with the job's first webhook; the list stays reachable from the Webhooks page for every job | A tab with nothing to list on every job of an instance is noise, and the existing `JobTest.getJobTabs` expects a job without extensions to have no extra tab |
| Delivery records are written outside the per-hook lock; only claiming the record number and delivery ID happens under it, and writes of one record are serialized on the record | Found in T108: with the files written under the lock, one busy hook queued all request and worker threads behind each other's `fsync` and the backlog filled at 50 deliveries/s |
| Test-only switches: `Webhooks.setEnabledOverride`, `DeliveryProcessor.setBacklogCapacity`, `CallbackSender.retryDelaysMillis` | The switched-off state, the full backlog and callback retries could not otherwise be tested in one JVM in reasonable time |
| MIT header added to the new Jelly views and `.properties` files; none on the new `.js` and help `.html` files | Follows what the neighbouring files in `core/src/main/resources` do |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The new package, its feature switch and its message bundle

- [X] T001 Create `core/src/main/java/jenkins/webhooks/Webhooks.java`: feature switch read once at startup from `SystemProperties.getBoolean("jenkins.webhooks.enabled", true)` (FR-051) and shared limits as constants (20 hooks per job, 5 242 880-byte body, 4096-byte mapped value, 50 rejected attempts, backlog capacity from system property `jenkins.webhooks.DeliveryProcessor.backlog` default 1000, 256 KB in-page body display cap)
- [X] T002 [P] Create `core/src/main/resources/jenkins/webhooks/Messages.properties` with the keys used across the package, including the single target-refusal message "{0}: no such job, or you are not permitted to build it." (research.md § C2), the reader-safe delivery wording "the hook''s owner cannot build this job, or it does not exist" (research.md § C3), the 20-hook limit message, and "Webhooks are disabled on this instance"

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hook model, storage in `config.xml`, registry, hook history, instance settings, and the service + guard that every later change path goes through

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, must fail)

- [X] T003 [P] Unit test `core/src/test/java/jenkins/webhooks/PayloadPathTest.java`: accepts only `$`, `.name`, `['name']`, `[n]`; rejects anything else, more than 256 characters or more than 32 steps (research.md § D3)
- [X] T004 [P] Unit test `core/src/test/java/jenkins/webhooks/RefGlobTest.java`: `*`, `**`, `?` semantics, whole-ref and case-sensitive matching, length limit, and a pathological pattern/input pair that must complete in linear-ish time (research.md § D3)
- [X] T005 [P] Unit test `core/src/test/java/jenkins/webhooks/CallbackDestinationRuleTest.java`: component matching per `data-model.md` § CallbackDestinationRule, including the bypass attempts `https://ok.example.com.evil.test/`, `https://ok.example.com@evil.test/`, `..` segments, encoded slashes/dots, default-port equivalence, segment-boundary prefixes, and `http` only when the rule itself is `http://` (research.md § E1)
- [X] T006 [P] Unit test `core/src/test/java/jenkins/webhooks/PresetTest.java`: per preset the credential header, event source, delivery-ID header, ref paths, selectable events, default mappings and credential-header set match the table in `contracts/delivery-endpoint.md`
- [X] T007 [P] Functional test `test/src/test/java/jenkins/webhooks/WebhooksJobPropertyTest.java`: hooks round-trip through `config.xml` with the secret only as an encrypted `Secret`; saving the ordinary job configuration form (freestyle, and a form with no `properties` object) keeps the same property instance; the property cannot be created by data binding; registry follows create, rename/move, delete and reload; a second job on disk claiming an existing hook ID is marked inactive (research.md § B1, B2, B4)
- [X] T008 [P] Functional test `test/src/test/java/jenkins/webhooks/WebhookServiceTest.java` with `MockAuthorizationStrategy`: every row of `data-model.md` § "Who may change what" through `WebhookService` (allowed and refused), the 21st hook, field validation failures, owner unchanged by edits, hook history entries for `created`/`edited (fields)`/`secret regenerated` naming the acting user and never a secret value, history file untouched by a `config.xml` round trip, and the identical refusal message for a missing job and a job the user may not build (FR-005, FR-006, FR-007, FR-010, FR-011)

### Implementation of the foundation

- [X] T009 [P] Implement `core/src/main/java/jenkins/webhooks/PayloadPath.java`: hand-written parser and evaluator for the path notation of FR-026 with the limits in research.md § D3 (parsing and validation only; evaluation against a document is added with `PayloadDocument` in T033)
- [X] T010 [P] Implement `core/src/main/java/jenkins/webhooks/RefGlob.java`: non-regex glob matcher per research.md § D3
- [X] T011 [P] Implement `core/src/main/java/jenkins/webhooks/CallbackDestinationRule.java`: parse and match per `data-model.md` § CallbackDestinationRule and research.md § E1
- [X] T012 [P] Implement `core/src/main/java/jenkins/webhooks/Preset.java` (`GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`) supplying everything listed under **Preset** in `data-model.md` § Webhook and the per-preset table in `contracts/delivery-endpoint.md` (FR-016, FR-018, FR-019, FR-024, FR-025, FR-026 defaults, FR-029 default)
- [X] T013 Implement `core/src/main/java/jenkins/webhooks/ParameterMapping.java` with validation per `data-model.md` `ParameterMapping.name` and `data-model.md` `ParameterMapping.path` (uses T009)
- [X] T014 Implement `core/src/main/java/jenkins/webhooks/Webhook.java` as an immutable value object holding the attributes of FR-002, with field validation per `data-model.md` `Webhook.id`, `Webhook.name`, `Webhook.preset`, `Webhook.secret`, `Webhook.owner`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.urlParameters`, `Webhook.alsoStart`, `Webhook.callbackUrl`, `Webhook.allowedCallbackPrefixes`, `Webhook.enabled`, `Webhook.createdBy`, `Webhook.createdAt`, `Webhook.lastEditedBy`, `Webhook.lastEditedAt`; ID and secret generation per research.md § B5; `toString()` omits the secret; a field-by-field comparison helper that treats an absent/redacted/undecryptable secret as "secret unchanged" (uses T010 – T013)
- [X] T015 [P] Implement `core/src/main/java/jenkins/webhooks/HookHistoryEntry.java` and `core/src/main/java/jenkins/webhooks/HookHistory.java` per `data-model.md` `HookHistoryEntry.kind`, `HookHistoryEntry.user`, `HookHistoryEntry.time`, `HookHistoryEntry.fields`, `HookHistoryEntry.detail` and the storage location and cap stated in `data-model.md` § HookHistoryEntry (append-only `history.xml` via `XmlFile`, outside `config.xml`, FR-007)
- [X] T016 [P] Implement `core/src/main/java/jenkins/webhooks/WebhooksGlobalConfiguration.java` (`GlobalConfiguration`, `@Symbol("webhooks")`) with persisted fields, defaults and range checks per `data-model.md` `WebhooksGlobalConfiguration.workers`, `WebhooksGlobalConfiguration.historySize`, `WebhooksGlobalConfiguration.callbackTimeoutSeconds`, `WebhooksGlobalConfiguration.permittedCallbackDestinations`; getters and setters only — the settings form is T089
- [X] T017 Implement `core/src/main/java/jenkins/webhooks/WebhooksJobProperty.java`: `JobProperty<Job<?, ?>>` holding the hook list with the per-job limit in `data-model.md` § Webhook **Limits**; descriptor applicable to every `Job`; no `@DataBoundConstructor`, no `@Symbol`, no `config.jelly`; `reconfigure(...)` returns `this` (research.md § B1, B2)
- [X] T018 Edit `core/src/main/java/hudson/model/Job.java` `doConfigSubmit`: capture the existing `WebhooksJobProperty` before the property list is rebuilt and re-add the same instance if it is missing afterwards (research.md § B2)
- [X] T019 Implement `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`: in-memory hook ID → job full name with an `ItemListener` (`onLoaded`, `onCreated`, `onUpdated`, `onLocationChanged`, `onDeleted`), instance-wide ID uniqueness, and the *inactive (ID conflict)* marker (research.md § B4)
- [X] T020 [P] Implement `core/src/main/java/jenkins/webhooks/TargetAccess.java`: resolve a target as SYSTEM and return one opaque negative result when it is missing, not a `Job`, or the given `Authentication` lacks `Item.BUILD`; a second check for a stored owner ID that also fails for a non-existent user (research.md § C2, C3; FR-009, FR-011)
- [X] T021 Implement `core/src/main/java/jenkins/webhooks/WebhookConfigGuard.java` (operation rules): Item/Configure plus the Build rule exactly as in `data-model.md` § "Who may change what", evaluated on the *resulting* `Webhook.alsoStart`; per-job hook limit; refusal messages only from `Messages.properties` (FR-005, FR-010, FR-011). Reconciliation of submitted XML is added in T051
- [X] T022 Implement `core/src/main/java/jenkins/webhooks/WebhookService.java`: create, edit, enable, disable, delete, regenerate/replace secret — each through the guard (T021), saving the job, updating the registry, maintaining `Webhook.lastEditedBy`/`Webhook.lastEditedAt`, appending hook history, returning the plaintext secret only from create and regenerate, and deleting `<job root>/webhooks/<hookId>/` on delete (FR-003, FR-006, FR-007, FR-043)
- [X] T023 Create the functional-test helper `test/src/test/java/jenkins/webhooks/WebhookTestSupport.java`: create hooks through `WebhookService` as a given user, sign a body for each preset, post a delivery anonymously with HtmlUnit `WebClient` (headers, query string, delivery ID), and await a delivery's final outcome with Awaitility

**Checkpoint**: Hooks can be created, changed and stored under the access rules; nothing receives deliveries yet

---

## Phase 3: User Story 1 - Create a hook and have the next push build (Priority: P1) 🎯 MVP

**Goal**: A job owner creates a hook on the Webhooks page, sees URL and secret once, and a correctly signed matching delivery starts one build with the mapped parameters

**Independent Test**: Create a GitHub-preset hook on a parameterized job, send a signed `push` delivery and confirm exactly one build with `BRANCH` and `GIT_SHA` from the payload; send the same body with a wrong signature and confirm `403` and no build (quickstart.md scenarios 1 and 2)

### Tests for User Story 1 (write first, must fail)

- [X] T024 [P] [US1] Unit test `core/src/test/java/jenkins/webhooks/SecretVerifierTest.java`: valid/invalid HMAC per preset header, upper- and lower-case hex, malformed and missing headers take the same comparison path, GitLab token comparison independent of presented length (research.md § D2)
- [X] T025 [P] [US1] Unit test `core/src/test/java/jenkins/webhooks/DeliveryIdTest.java`: sender-supplied ID validation per `data-model.md` `Delivery.deliveryId` and generation when absent
- [X] T026 [P] [US1] Unit test `core/src/test/java/jenkins/webhooks/PayloadDocumentTest.java`: JSON and GitHub form-encoded `payload=`; nesting deeper than 100 rejected; scalar/object/array/missing/`null` results; 4 KB truncation on a character boundary; and the research.md U1 deciding cases — string values `"[skip ci]"`, `"{x}"`, `"null"` stay strings (if this fails, apply the U1 fallback in T033)
- [X] T027 [P] [US1] Functional test `test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java`: every row of the response table in `contracts/delivery-endpoint.md` for all four presets — `202` with `{"delivery":…}`, `403` identical for missing/malformed/mismatching credential, `404`, `405`, `413` by `Content-Length` and while reading, `400` for an invalid delivery ID, `503` with `Retry-After` when the backlog is full; reachable anonymously and without a crumb; with and without trailing slash and no redirect (research.md U2); disabled hook checks the secret and records `disabled`; secret regenerated rejects the old one; rejected attempt recorded without body
- [X] T028 [P] [US1] Functional test `test/src/test/java/jenkins/webhooks/WebhookTriggerTest.java`: acceptance scenarios 1 – 5 of User Story 1 — event filter, ref filter with reason text, body-not-parseable → `filtered`, mapping (unmatched path, object as JSON text, truncation), URL parameters listed vs ignored and precedence over the body, only parameters the job defines, parameter validation failure → target not started, `callback_url` never a build parameter, cause text and owner (FR-014), quiet period 0, no `UserIdCause` on the build (FR-013)
- [X] T029 [P] [US1] Functional test `test/src/test/java/jenkins/webhooks/DeliveryBuildTrackingTest.java`: `WebhookDeliveryAction` reaches the `Run` of a freestyle job (research.md U4); target moves `SCHEDULED → RUNNING → COMPLETED`; queue cancellation and build deletion end as `NOT_BUILT`; two deliveries folded into one queue item both reference the build; an accepted delivery is processed after a simulated restart and its pending marker is removed (SC-009)
- [X] T030 [P] [US1] Functional test `test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java` (first part): the create and regenerate responses show the secret once with `Cache-Control: no-store`; afterwards the plaintext is absent from every Webhooks page, `webhooks/api/json`, hook history, the Jenkins log captured during create/regenerate/deliver, and `config.xml` (encrypted only; redacted for Extended Read without Configure); a GitLab hook accepts a user-supplied secret only of the length required by `data-model.md` `Webhook.secret` (FR-003, FR-004, User Story 1 scenario 6)

### Implementation for User Story 1

- [X] T031 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/SecretVerifier.java`: constant-time HMAC-SHA256 and token checks per research.md § D2, incremental HMAC so the body can be streamed (FR-016, FR-017)
- [X] T032 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/DeliveryId.java`: validation of sender-supplied IDs per `data-model.md` `Delivery.deliveryId` and UUID generation (FR-019); redelivery IDs are added in T072
- [X] T033 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/PayloadDocument.java` and add document evaluation to `core/src/main/java/jenkins/webhooks/PayloadPath.java`: depth pre-scan, `net.sf.json` parsing behind the wrapper, GitHub `payload=` form bodies, value extraction and truncation per research.md § D3 (apply the U1 fallback — a small strict JSON reader inside `PayloadDocument` — if T026 shows string coercion)
- [X] T034 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/Delivery.java` and `core/src/main/java/jenkins/webhooks/DeliveryTarget.java` per `data-model.md` `Delivery.recordNumber`, `Delivery.deliveryId`, `Delivery.hookId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.event`, `Delivery.headers`, `Delivery.credentialCheck`, `Delivery.queryString`, `Delivery.queryParameters`, `Delivery.bodySize`, `Delivery.contentType`, `Delivery.state`, `Delivery.outcome`, `Delivery.reason`, `Delivery.mappedParameters`, `Delivery.targets`, `Delivery.processedAt`, `Delivery.firstBuildStartedAt` and `data-model.md` `DeliveryTarget.job`, `DeliveryTarget.state`, `DeliveryTarget.queueId`, `DeliveryTarget.buildNumber`, `DeliveryTarget.result`, `DeliveryTarget.notStartedReason`; enforce the forward-only rules of `data-model.md` § Delivery state machine; the header list is built through a factory that drops the value of every header named in `data-model.md` § Delivery **Credential headers** before the object exists (FR-041)
- [X] T035 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/RejectedAttempt.java` per `data-model.md` `RejectedAttempt.time`, `RejectedAttempt.sourceAddress`, `RejectedAttempt.event`, `RejectedAttempt.deliveryId`, `RejectedAttempt.reason` (FR-023)
- [X] T036 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookCause.java` (`extends Cause`, not `UserIdCause`) with the content and short description given in `data-model.md` § Build-side objects (FR-013, FR-014), plus its description strings in `core/src/main/resources/jenkins/webhooks/Messages.properties`
- [X] T037 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookDeliveryAction.java` (`InvisibleAction`, `FoldableAction`) per `data-model.md` § Build-side objects and research.md § D8
- [X] T038 [US1] Implement `core/src/main/java/jenkins/webhooks/DeliveryStore.java`: the file layout of research.md § D6 — `delivery.xml` via `XmlFile`, `body` moved from the spool, `rejected.xml`, pending markers under `$JENKINS_HOME/webhooks/pending/`, spool under `$JENKINS_HOME/webhooks/spool/`; paths built only from the hook ID and `Delivery.recordNumber`, never from `Delivery.deliveryId`; removal of a hook's directory (called from `WebhookService` delete and on job deletion)
- [X] T039 [US1] Implement `core/src/main/java/jenkins/webhooks/HookDeliveryLog.java`: per-hook lock, next record number, append, record summaries, lazy load from disk and idle eviction per `data-model.md` § In-memory structures; rejected ring of the size in `data-model.md` § RejectedAttempt flushed at most every 5 s and on shutdown; trimming to `WebhooksGlobalConfiguration.historySize` after each append, skipping records not in `FINAL` (research.md § D6)
- [X] T040 [US1] Implement `core/src/main/java/jenkins/webhooks/ParameterResolver.java`: mapping rows and listed URL parameters → per-target `ParameterValue`s per research.md § D7 — URL value wins for names in `Webhook.urlParameters`, unlisted query names recorded `IGNORED` in `Delivery.queryParameters`, only parameters the job defines, `createValue`/`isValid` validation, defaults for the rest, `callback_url` never passed to builds, per-row status in `Delivery.mappedParameters` (FR-026 – FR-029)
- [X] T041 [US1] Implement `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`: bounded backlog with slot reservation, `WebhooksGlobalConfiguration.workers` daemon workers running as SYSTEM with per-delivery `Throwable` isolation, the processing steps of research.md § D4 for the hook's own job (hook/job gone, disabled, body unreadable, event filter, ref filter, parameters, `ParameterizedJobMixIn.scheduleBuild2` with quiet period 0 and `CauseAction` + `WebhookDeliveryAction`, outcome `TRIGGERED`/`NOT_STARTED`/`FILTERED`/`DISABLED` with localized reasons), no `QueueItemAuthenticator`, and restart recovery from pending markers in an `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` (FR-020, FR-022, FR-024, FR-025, FR-040, FR-055; research.md § C4, C5)
- [X] T042 [US1] Implement `core/src/main/java/jenkins/webhooks/DeliveryBuildListener.java`: `QueueListener.onLeft` (cancelled items) and `RunListener.onStarted`/`onCompleted`/`onDeleted` that find `WebhookDeliveryAction`, update `DeliveryTarget.state`, `DeliveryTarget.buildNumber`, `DeliveryTarget.result` and `Delivery.firstBuildStartedAt`, and finalize the delivery and remove its pending marker when every target is final (research.md § D8; apply the U4 fallback if T029 shows the action is not copied to the `Run`)
- [X] T043 [US1] Implement `core/src/main/java/jenkins/webhooks/DeliveryReceiver.java`: the per-hook `@POST` handler following the order of checks in research.md § D1 and the table in `data-model.md` § "Validation at receive time" — `Content-Length` check, GitLab token before reading, body streamed to the spool while feeding the HMAC with abort at the limit, `403` with an identical body plus a `RejectedAttempt`, `400` for an invalid ID, backlog slot reserved before recording (`503` + `Retry-After: 30`), then under the hook's lock append the record, move the body, write the pending marker and answer `202 {"delivery": …}` (FR-015 – FR-023; apply the U2 fallback if T027 shows a redirect or wrong method handling)
- [X] T044 [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookRootAction.java`: `@Extension` `InvisibleAction implements UnprotectedRootAction`, URL name `webhook`, `getDynamic(hookId)` returning a `DeliveryReceiver` or `null` when the feature is off or the ID is not active in the registry, and a nested `CrumbExclusion` for exactly `/webhook/` paths (research.md § D1; FR-015, FR-021, FR-051)
- [X] T045 [US1] Implement `core/src/main/java/jenkins/webhooks/WebhooksAction.java`: contributed to every `Job` by a `TransientActionFactory<Job>` (nothing when the feature is off), URL `webhooks`, `@ExportedBean` listing hooks exactly as `contracts/rest-api.md` § `webhooks/api/json` (no secret property at any depth), `getDynamic(hookId)` → `HookPage`, and `@POST doCreate` (Item/Configure, through `WebhookService`) that renders the secret in its own response with `Cache-Control: no-store` (FR-001, FR-003, FR-048; research.md § B6, F1)
- [X] T046 [US1] Implement `core/src/main/java/jenkins/webhooks/HookPage.java`: read access for Item/Read; `@POST` `doConfigSubmit`, `doEnable`, `doDisable`, `doDoDelete`, `doRegenerateSecret` with the permissions and error statuses of `contracts/rest-api.md` § Change and § Errors, each through `WebhookService`; exported single-hook API with history (FR-005 – FR-008)
- [X] T047 [P] [US1] Create the views `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` (hook list with limit, **Add webhook**), `new.jelly` (preset, name, events per preset, ref pattern, mapping rows with preset defaults, URL-parameter list, **also start** list, callback URL and allowed prefixes, enabled; own secret for GitLab), `created.jelly` (URL and one-time secret with `l:copyButton`), their `.properties` files and the adjunct script `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.js` for preset-dependent fields (research.md § F1)
- [X] T048 [P] [US1] Create the views `core/src/main/resources/jenkins/webhooks/HookPage/index.jelly` (owner at the top, URL, Generic example request with a placeholder for the secret as in `contracts/delivery-endpoint.md`, settings, hook history, enable/disable/delete/regenerate actions shown by permission), `configure.jelly`, `secret.jelly` (one-time display after regenerate) and their `.properties` files (FR-006, FR-007, FR-008)

**Checkpoint**: A hook can be created in the UI and a signed delivery starts a build of the hook's job. Do not merge before Phase 4 is complete (plan.md § Suggested build order)

---

## Phase 4: User Story 2 - A team shares hooks without widening anyone's access (Priority: P1)

**Goal**: Teammates keep editing shared hooks, and no path — pages, REST, CLI, submitted `config.xml`, creation from XML, copy, or a delivery — starts a build the editor or the hook's owner could not start themselves

**Independent Test**: With users of different permissions: a teammate edits another person's hook and builds continue; adding a job the editor may not build is refused with the non-revealing message; a delivery starts nothing on a job the owner may no longer build (quickstart.md scenario 4)

### Tests for User Story 2 (write first, must fail)

- [X] T049 [P] [US2] Functional test `test/src/test/java/jenkins/webhooks/WebhookConfigGuardTest.java`, parameterized over the paths `POST config.xml`, CLI `update-job`, `createItem` with XML, CLI `create-job`, copy (`createItem?mode=copy`, CLI `copy-job`) and the ordinary job configuration form save: every row of `data-model.md` § "Reconciliation of submitted job configuration" — more than 20 hooks, unchanged hook kept without permission check (including a redacted secret), disable-only change, other change with and without the Build rule (whole submission refused and live job unchanged), submitted owner ignored / equal to submitter = ownership taken, new hook owned by the submitter with ID replaced on collision with another job, short supplied secret replaced, removed hook deleted with its history, copy rules (new ID, new secret, owner = copier, hooks failing the Build rule left out, no delivery history), SYSTEM submitter; hook history not alterable by import (FR-007, FR-012, FR-049; User Story 2 scenario 6)
- [X] T050 [P] [US2] Functional test `test/src/test/java/jenkins/webhooks/WebhookPermissionsTest.java`: acceptance scenarios 1 – 5 of User Story 2 through the pages and REST `POST` endpoints — edit by a teammate keeps the owner and records the editor; adding an unbuildable or non-existent **also start** job gives the same refusal text; with an unbuildable target present, edit/enable/replace secret/take ownership are refused while disable and delete succeed; take ownership; at delivery time an owner who lost Build, or whose account no longer exists, starts nothing on that target while other targets start and the delivery lists the target as not started with the reader-safe wording; users without Item/Read are denied as for the job (FR-005, FR-009, FR-010, FR-011)

### Implementation for User Story 2

- [X] T051 [US2] Add reconciliation to `core/src/main/java/jenkins/webhooks/WebhookConfigGuard.java`: `reconcile(job, previousHooks, submittedHooks, submitter, dryRun)` and a copy variant implementing every case of `data-model.md` § "Reconciliation of submitted job configuration" (rules 1 – 6 and the copy rules of research.md § B3), producing hook history entries and registry/store updates only when not a dry run
- [X] T052 [US2] Edit `core/src/main/java/hudson/model/AbstractItem.java` `updateByXml`: unmarshal the submitted XML into a detached object and run the guard as a dry run; only if it passes update the live object, reconcile for real, then write the configuration; a refusal leaves the live job and its file unchanged (research.md § B3)
- [X] T053 [US2] Edit `core/src/main/java/hudson/model/ItemGroupMixIn.java` `createProjectFromXML`: reconcile through the guard after `Items.load` and before `add(result)`, letting a refusal propagate to the existing cleanup (research.md § B3)
- [X] T054 [US2] Edit `core/src/main/java/hudson/model/Job.java` `onCopiedFrom`: apply the guard's copy rules and record the names of hooks left out for a one-time warning (research.md § B3 **Copy rules**)
- [X] T055 [US2] Add **Take ownership**: `takeOwnership` in `core/src/main/java/jenkins/webhooks/WebhookService.java` (guard, `Webhook.owner` = acting user, history `OWNERSHIP_TAKEN` with the previous owner in `HookHistoryEntry.detail`), `@POST doTakeOwnership` in `core/src/main/java/jenkins/webhooks/HookPage.java`, and the action button in `core/src/main/resources/jenkins/webhooks/HookPage/index.jelly` (FR-006)
- [X] T056 [US2] Add the delivery-time owner check to `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`: before scheduling each target apply research.md § C3 through `TargetAccess` — owner exists, can be impersonated, holds Item/Build, target is a buildable `ParameterizedJob`; on failure set `DeliveryTarget.state` `NOT_STARTED` with the reader-safe `DeliveryTarget.notStartedReason` and continue with the other targets (FR-009, FR-011)
- [X] T057 [US2] Show the one-time "hooks left out of the copy" warning (naming only the hooks) on `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`, backed by a dismissible state in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`, and log the same warning

**Checkpoint**: User Stories 1 and 2 together are the first mergeable increment (G3 is a release blocker)

---

## Phase 5: User Story 3 - A developer sees why a push did or did not build (Priority: P2)

**Goal**: The job's Deliveries tab and API show every delivery with outcome, reason, started builds and the request as received — with credentials never shown and all external content inert

**Independent Test**: Send one delivery of each outcome and confirm a user with only Item/Read sees each with its reason, can expand it, and never sees the secret or a replayable signature (quickstart.md scenario 2)

### Tests for User Story 3 (write first, must fail)

- [X] T058 [P] [US3] Functional test `test/src/test/java/jenkins/webhooks/DeliveryHistoryTest.java`: acceptance scenarios 1 – 6 of User Story 3 — rows with time, source, event, ID, outcome and reason text; expanded view shows headers, query string, body and mapped parameters; markup in body, headers, event name and delivery ID rendered as literal text; raw body download headers per `contracts/rest-api.md`; in-page body capped with a download link; `deliveries/api/json` and per-delivery `api/json` match `contracts/rest-api.md`; rejected attempts listed separately without body and capped; history survives restart, follows rename/move, is removed with hook or job; a flood of rejected requests does not displace deliveries; access denied without Item/Read (FR-039 – FR-043, FR-048)
- [X] T059 [US3] Extend `test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java`: for every preset the credential/signature header value and the secret are absent from `delivery.xml` on disk, the Deliveries pages, the deliveries API at any `depth`, and the body download of rejected attempts (none exists); headers appear as present-but-redacted; a value mapped to a sensitive parameter is masked (FR-041, SC-007, User Story 3 scenario 3)

### Implementation for User Story 3

- [X] T060 [P] [US3] Implement `core/src/main/java/jenkins/webhooks/HookDeliveries.java`: Stapler object at `webhooks/<hook-id>/deliveries/`, `@ExportedBean` with `hookId`, `historySize`, `deliveries` (newest first) and `rejected` exactly as `contracts/rest-api.md`, `getDynamic(record)` → `DeliveryPage` (FR-039, FR-048)
- [X] T061 [P] [US3] Implement `core/src/main/java/jenkins/webhooks/DeliveryPage.java`: one delivery with exported detail (`redeliverable`, `bodySize`, `bodyUrl`, headers with `redacted`, query parameters, mapped parameters, targets with build links) and `doBody` serving the stored bytes as `text/plain; charset=utf-8` with `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment` (FR-041, FR-042; research.md § F1, F3)
- [X] T062 [US3] Add `@Exported` annotations to `core/src/main/java/jenkins/webhooks/Delivery.java`, `core/src/main/java/jenkins/webhooks/DeliveryTarget.java` and `core/src/main/java/jenkins/webhooks/RejectedAttempt.java` matching the property names in `contracts/rest-api.md`, and route `deliveries` (job-wide view, grouped per hook) and `<hook-id>/deliveries` from `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/java/jenkins/webhooks/HookPage.java`
- [X] T063 [P] [US3] Implement `core/src/main/java/jenkins/webhooks/DeliveriesTab.java` (`jenkins.model.Tab`, contributed alongside `WebhooksAction`, absent when the feature is off) and its view `core/src/main/resources/jenkins/webhooks/DeliveriesTab/index.jelly` (research.md § F1)
- [X] T064 [US3] Create the views `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`, `core/src/main/resources/jenkins/webhooks/HookDeliveries/index.jelly` and `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly` with their `.properties`: `jenkins-table` of deliveries per hook (time, source address, event, delivery ID, outcome + reason, builds started with links, targets not started), separate rejected list, expanded delivery with request-as-received beside mapped parameters, credential headers as "present (redacted)" with the `Delivery.credentialCheck` result; external content only in text nodes or `value` attributes (FR-039 – FR-042)
- [X] T065 [US3] Mask sensitive mapped values in `core/src/main/java/jenkins/webhooks/ParameterResolver.java`: store the masked form in `Delivery.mappedParameters` when any target defines the parameter with a sensitive value type (research.md § D7), and complete the localized reason templates for every outcome of FR-040 in `core/src/main/resources/jenkins/webhooks/Messages.properties` with external values inserted as plain text (`data-model.md` `Delivery.reason`)

**Checkpoint**: Deliveries are inspectable by readers of the job through the UI and API

---

## Phase 6: User Story 4 - Provider retries never start the same builds twice (Priority: P2)

**Goal**: A repeated delivery ID within a hook's retained history starts builds at most once, including simultaneous copies

**Independent Test**: Send the same authenticated delivery ID twice sequentially and twice simultaneously; exactly one set of builds starts and the other copy is recorded as `duplicate` (quickstart.md scenario 3)

### Tests for User Story 4 (write first, must fail)

- [X] T066 [P] [US4] Functional test `test/src/test/java/jenkins/webhooks/DeliveryDedupeTest.java`: sequential duplicate → `202` and `duplicate`; many concurrent copies released together → exactly one starts builds; an earlier `filtered` or `disabled` delivery also makes a later one a duplicate; a rejected attempt with the same ID does not; an ID trimmed out of history is new again; a `503` does not claim the ID; the same ID on two different hooks is independent (FR-030, FR-031, SC-005)

### Implementation for User Story 4

- [X] T067 [US4] Add ID claiming to `core/src/main/java/jenkins/webhooks/HookDeliveryLog.java`: in-memory `Delivery.deliveryId` → `Delivery.recordNumber` map covering exactly the retained authenticated history, rebuilt on lazy load, entries removed when a record is trimmed, and a single critical section that either claims the ID and appends the record or appends a `FINAL` record with outcome `DUPLICATE` (research.md § D5)
- [X] T068 [US4] Use the claim in `core/src/main/java/jenkins/webhooks/DeliveryReceiver.java`: after the backlog slot is reserved, claim under the hook's lock on the receiving thread; the loser is recorded as `duplicate`, releases its slot, gets no pending marker and is still answered `202`; rejected attempts never touch the map (FR-023, FR-030, FR-031)

**Checkpoint**: Retries and simultaneous copies are harmless

---

## Phase 7: User Story 5 - One delivery starts several pipelines (Priority: P2)

**Goal**: One delivery starts the hook's job and every **also start** job the owner may build, each with the mapped parameters it defines

**Independent Test**: Hook with two **also start** jobs the owner may build; one delivery starts three builds with the same `BRANCH` and `GIT_SHA`, all linked from the delivery (quickstart.md scenario 5, step 1)

### Tests for User Story 5 (write first, must fail)

- [X] T069 [US5] Add fan-out cases to `test/src/test/java/jenkins/webhooks/WebhookTriggerTest.java`: acceptance scenarios 1 – 3 of User Story 5 — one build per target, all listed with links on the delivery and in the API; a target that does not define `GIT_SHA` receives only what it defines; deleted, renamed, disabled and folder-nested targets (the first three reported as not started while the others start); a parameter value refused by one target stops only that target; outcome `not started` when no target could start

### Implementation for User Story 5

- [X] T070 [US5] Extend `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` to iterate the hook's own job plus `Webhook.alsoStart`: per target the owner check (T056), parameter building (T040), scheduling with its own `WebhookDeliveryAction`, an independent `DeliveryTarget` entry, the summary reason ("started 2 of 3 jobs") in `Delivery.reason`, and one target's failure never preventing the others (FR-009, FR-028)

**Checkpoint**: Monorepo fan-out works within the access rules of User Story 2

---

## Phase 8: User Story 6 - Redeliver after a fix (Priority: P3)

**Goal**: A user who may build every job the hook starts re-runs a stored delivery through the hook's current configuration as a new delivery that references the original

**Independent Test**: Redeliver as a user with Build permission → a new delivery `<original>-r1` starts builds; as a user with only Read → refused (quickstart.md scenario 5, steps 2 – 3)

### Tests for User Story 6 (write first, must fail)

- [X] T071 [P] [US6] Functional test `test/src/test/java/jenkins/webhooks/RedeliverTest.java`: acceptance scenarios 1 – 5 of User Story 6 through the page action and the REST `POST` — new ID `<original>-r<n>` with increasing `n`, current filters and mapping applied, not a duplicate of the original, no secret check repeated (`NOT_REPEATED`), record names the requesting user and the cause names owner and redeliverer; refused with nothing started for Read-only users and when any current **also start** job is not buildable by the requester (non-revealing message); owner check still applied; no action and no endpoint for rejected attempts; hook history gains `redelivered`
- [X] T072 [P] [US6] Functional test `test/src/test/java/hudson/cli/RedeliverWebhookCommandTest.java` with `CLICommandInvoker`: success output `delivery: <original>-r<n>`, `--hook` required when the delivery ID exists under more than one hook, exit codes of `contracts/cli.md` for missing permission, unknown job/delivery and rejected attempts

### Implementation for User Story 6

- [X] T073 [US6] Add redelivery IDs to `core/src/main/java/jenkins/webhooks/DeliveryId.java` (`<original>-r<n>`, smallest free `n ≥ 1`, exempt from the sender-ID length limit; research.md § D5) with cases added to `core/src/test/java/jenkins/webhooks/DeliveryIdTest.java`
- [X] T074 [US6] Implement `redeliver` in `core/src/main/java/jenkins/webhooks/WebhookService.java`: require Item/Build on the hook's job and every current `Webhook.alsoStart` job through the guard/`TargetAccess`, refuse otherwise without starting anything; create a new `Delivery` at `RECEIVED` with `data-model.md` `Delivery.redeliveryOf` and `Delivery.redeliveredBy` set, `Delivery.credentialCheck` `NOT_REPEATED`, a copy of the stored headers, query string and body, its ID claimed in `core/src/main/java/jenkins/webhooks/HookDeliveryLog.java`; enqueue it; append hook history `REDELIVERED` with the new ID in `HookHistoryEntry.detail`; pass the redelivering user to `WebhookCause` in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (FR-044 – FR-046, FR-014)
- [X] T075 [US6] Add `@POST doRedeliver` to `core/src/main/java/jenkins/webhooks/DeliveryPage.java` and the **Redeliver** action plus "redelivery of … by …" display to `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly` and `core/src/main/resources/jenkins/webhooks/HookDeliveries/index.jelly`; the action is rendered only for authenticated deliveries and users with Item/Build on the job
- [X] T076 [US6] Implement `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java` per `contracts/cli.md` § `redeliver-webhook` (calls `WebhookService.redeliver`; fails with the disabled-feature message when the feature is off) and add its description to `core/src/main/resources/hudson/cli/Messages.properties`

**Checkpoint**: Stored deliveries can be re-run without widening anyone's access

---

## Phase 9: User Story 7 - The caller is told the result (Priority: P3)

**Goal**: When every build started by a delivery has finished, Jenkins posts one signed result to a callback destination permitted by both the hook and the administrator, and shows what the destination answered

**Independent Test**: With a permitted destination, a Generic delivery carrying an allowed `callback_url` produces exactly one result post whose outcome appears on the delivery; a destination that is not permitted receives nothing (quickstart.md scenario 6)

### Tests for User Story 7 (write first, must fail)

- [X] T077 [P] [US7] Unit test `core/src/test/java/jenkins/webhooks/CallbackSignatureTest.java`: the derived key and `v1=` signature of `contracts/callback.md` § "Verifying that Jenkins sent it" against fixed vectors, and that the signature differs from `HMAC(secret, body)` (research.md § E3)
- [X] T078 [P] [US7] Functional test `test/src/test/java/jenkins/webhooks/CallbackTest.java` using a JDK `com.sun.net.httpserver.HttpServer` receiver: acceptance scenarios 1 – 6 of User Story 7 — exactly one post after the last of three builds with the body of `contracts/callback.md` and worst-result aggregation; selection order URL parameter (only if listed) → mapping → hook URL; delivery-supplied URL outside the hook's prefixes → nothing sent, no fall-back, "callback destination not permitted"; empty or non-matching administrator list → nothing sent; `https` required unless the administrator's rule is `http://`; `307`/`308` followed only to permitted targets and at most 5 times, `301`/`302`/`303` and non-permitted targets fail with no request to the target; retries on `5xx`/connection failure/timeout with the recorded attempts, no retry on `4xx`; response excerpt limit; cancelled-in-queue and deleted builds reported `NOT_BUILT` and the callback still sent once; signature verifies and replaying the callback body and signature to the hook URL as `X-Jenkins-Signature` gets `403`; an interrupted attempt resumes after restart (FR-032 – FR-038, SC-008)

### Implementation for User Story 7

- [X] T079 [US7] Implement `core/src/main/java/jenkins/webhooks/CallbackOutcome.java` per `data-model.md` `CallbackOutcome.state`, `CallbackOutcome.source`, `CallbackOutcome.destination`, `CallbackOutcome.notSentReason`, `CallbackOutcome.attempts`, `CallbackOutcome.status`, `CallbackOutcome.latencyMillis`, `CallbackOutcome.responseExcerpt`, `CallbackOutcome.failure`, and add the `data-model.md` `Delivery.callback` field (exported) to `core/src/main/java/jenkins/webhooks/Delivery.java`
- [X] T080 [US7] Implement `core/src/main/java/jenkins/webhooks/CallbackSender.java`: JSON body and headers of `contracts/callback.md`; signature with the derived key (research.md § E3); client from `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER` and `WebhooksGlobalConfiguration.callbackTimeoutSeconds`; destination checked against `WebhooksGlobalConfiguration.permittedCallbackDestinations` at send time and for every redirect target; manual `307`/`308` handling; retry schedule through `jenkins.util.Timer`; response read limited per `CallbackOutcome.responseExcerpt`; outcome persisted before each attempt (research.md § E1, E2; FR-035 – FR-038)
- [X] T081 [US7] Resolve the callback destination during processing in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (with `callback_url` extraction in `core/src/main/java/jenkins/webhooks/ParameterResolver.java`): selection order and the no-fall-back rule of `data-model.md` § CallbackOutcome **Selection**, check of delivery-supplied URLs against `Webhook.allowedCallbackPrefixes` and of every destination against the instance list, early `NOT_SENT` with `CallbackOutcome.notSentReason` (FR-033, FR-034, FR-035)
- [X] T082 [US7] Dispatch callbacks from `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` and `core/src/main/java/jenkins/webhooks/DeliveryBuildListener.java`: when the last target becomes final move the delivery to `CALLBACK_PENDING`, run `CallbackSender` on a separate small pool, finalize and remove the pending marker afterwards; on restart reconcile `AWAITING_BUILDS`/`CALLBACK_PENDING` deliveries against the queue and builds (missing → `NOT_BUILT`) and continue the remaining retry budget (research.md § D4, E2; FR-032)
- [X] T083 [US7] Show the callback outcome (destination, status, latency, attempts, response excerpt as plain text, or the reason nothing was sent) in `core/src/main/resources/jenkins/webhooks/HookDeliveries/index.jelly` and `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly`, with wording in `core/src/main/resources/jenkins/webhooks/Messages.properties` (FR-038, FR-042)

**Checkpoint**: Internal tools receive one verifiable result per delivery, only at permitted destinations

---

## Phase 10: User Story 8 - Administer, automate and migrate (Priority: P3)

**Goal**: Administrators tune or switch off the feature and see its measurements; job owners manage hooks from the CLI; a job using "Trigger builds remotely" is converted to a Generic hook from a banner

**Independent Test**: Lower the history size and see older deliveries trimmed; create, list and delete a hook from the CLI; convert a job with a remote-trigger token and confirm a Generic hook owned by the converting user while the old trigger still works (quickstart.md scenario 7)

### Tests for User Story 8 (write first, must fail)

- [X] T084 [P] [US8] Functional test `test/src/test/java/jenkins/webhooks/WebhooksGlobalConfigurationTest.java`: defaults and ranges of `data-model.md` § WebhooksGlobalConfiguration, form round trip, invalid destination rules refused, Overall/Administer required, lowering the history size trims, changing the worker count resizes the pool, settings persist across restart (FR-050)
- [X] T085 [P] [US8] Unit test `core/src/test/java/jenkins/webhooks/WebhookStatisticsTest.java`: counters per outcome per minute, histogram buckets and percentiles, callback success rate, thread safety
- [X] T086 [P] [US8] Functional test `test/src/test/java/jenkins/webhooks/WebhookStatisticsTest.java`: the statistics page and its `api/json` require Overall/SystemRead and reflect deliveries by outcome, time to answer, backlog depth and capacity, delivery-to-build-start time and callback success rate after a known sequence of deliveries (FR-054)
- [X] T087 [P] [US8] Functional test `test/src/test/java/jenkins/webhooks/ConvertRemoteTriggerTest.java`: banner shown only to Item/Configure users on jobs with an auth token, on the job page and on the Webhooks page; converting creates a Generic hook owned by the converting user with a newly generated secret shown once (not the old token), subject to the Build rule; the old remote trigger URL still starts builds (FR-052)
- [X] T088 [P] [US8] Functional tests `test/src/test/java/hudson/cli/ListWebhooksCommandTest.java`, `test/src/test/java/hudson/cli/CreateWebhookCommandTest.java` and `test/src/test/java/hudson/cli/DeleteWebhookCommandTest.java` with `CLICommandInvoker`: output formats, options, `--secret-stdin` for GitLab, secret printed once by create and never by list, permissions and exit codes exactly as `contracts/cli.md`, the Build rule and the non-revealing message for `--also-start`, deletion removing history and deliveries (FR-047)
- [X] T089 [US8] Add feature-switch and export/import cases: in `test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java` with `jenkins.webhooks.enabled=false` the endpoint answers `404`, no Webhooks link, Deliveries tab or `webhooks/` path exists and the CLI commands fail with the disabled message (FR-051, User Story 8 scenario 2); in `test/src/test/java/jenkins/webhooks/WebhookConfigGuardTest.java` exporting a job's `config.xml` and re-importing it onto the same job preserves hooks, owners and working secrets (User Story 8 scenario 5)

### Implementation for User Story 8

- [X] T090 [US8] Create the settings form `core/src/main/resources/jenkins/webhooks/WebhooksGlobalConfiguration/config.jelly` with `help-workers.html`, `help-historySize.html`, `help-callbackTimeoutSeconds.html`, `help-permittedCallbackDestinations.html`, and add `configure` and `doCheck*` validation to `core/src/main/java/jenkins/webhooks/WebhooksGlobalConfiguration.java` enforcing the ranges of `data-model.md` `WebhooksGlobalConfiguration.workers`, `WebhooksGlobalConfiguration.historySize`, `WebhooksGlobalConfiguration.callbackTimeoutSeconds` and the rule form of `WebhooksGlobalConfiguration.permittedCallbackDestinations` (FR-050)
- [X] T091 [US8] Apply setting changes at runtime: resize the worker pool in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` when `workers` changes, and add a periodic trimming sweep in `core/src/main/java/jenkins/webhooks/HookDeliveryLog.java` so a lowered `historySize` takes effect without a new delivery (research.md § D4, D6)
- [X] T092 [P] [US8] Implement `core/src/main/java/jenkins/webhooks/WebhookStatistics.java`: in-memory counters and fixed-bucket histograms for the five measurements of FR-054 (research.md § F5)
- [X] T093 [US8] Record measurements from `core/src/main/java/jenkins/webhooks/DeliveryReceiver.java` (outcome counts including rejected and `400`/`413`/`503`, time to answer), `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (backlog depth, outcomes), `core/src/main/java/jenkins/webhooks/DeliveryBuildListener.java` (delivery-to-build-start) and `core/src/main/java/jenkins/webhooks/CallbackSender.java` (success rate)
- [X] T094 [P] [US8] Implement `core/src/main/java/jenkins/webhooks/WebhookStatisticsLink.java` (`ManagementLink`, URL `webhook-statistics`, `Jenkins.SYSTEM_READ`, `@ExportedBean`, hidden when the feature is off) and its view `core/src/main/resources/jenkins/webhooks/WebhookStatisticsLink/index.jelly` (FR-054)
- [X] T095 [P] [US8] Implement `core/src/main/java/hudson/cli/ListWebhooksCommand.java` per `contracts/cli.md` § `list-webhooks`
- [X] T096 [P] [US8] Implement `core/src/main/java/hudson/cli/CreateWebhookCommand.java` per `contracts/cli.md` § `create-webhook` (all options; secret printed once; `--secret-stdin` only, subject to `data-model.md` `Webhook.secret`)
- [X] T097 [P] [US8] Implement `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` per `contracts/cli.md` § `delete-webhook`
- [X] T098 [US8] Add the descriptions of `list-webhooks`, `create-webhook` and `delete-webhook` to `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T099 [US8] Implement **Convert to webhook**: `convert` in `core/src/main/java/jenkins/webhooks/WebhookService.java` (Generic hook, owner = acting user, new generated secret, guard as for create, remote trigger untouched), `@POST doConvertRemoteTrigger` in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` rendering the one-time secret, the banner view `core/src/main/resources/jenkins/webhooks/WebhooksAction/jobMain.jelly` and the same notice at the top of `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` (FR-052; research.md § F2)
- [X] T100 [P] [US8] Edit `war/src/main/webapp/help/project-config/triggerRemotely.html` to point to Webhooks (English only; FR-053)
- [X] T101 [US8] Make the switched-off state uniform (FR-051): confirm and, where missing, add the `Webhooks` switch check in `core/src/main/java/jenkins/webhooks/WebhookRootAction.java`, the `WebhooksAction` and `DeliveriesTab` factories, `core/src/main/java/jenkins/webhooks/WebhookStatisticsLink.java`, `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` (no workers started) and the four commands in `core/src/main/java/hudson/cli/`

**Checkpoint**: All user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release gates that span stories

- [X] T102 Complete `test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java` as one sweep for SC-007: after its one-time display the secret (and any credential header value) is absent from every page, every `api/json`/`api/xml` at `depth=3`, all four CLI outputs, callback requests, `delivery.xml`, `rejected.xml`, `history.xml`, the statistics export and the captured log, for all four presets
- [X] T103 [P] Audit every new file under `core/src/main/java/jenkins/webhooks/` and `core/src/main/java/hudson/cli/*Webhook*Command.java` for the MIT header, `@Restricted(NoExternalUse.class)` (except `WebhookCause` and `WebhookDeliveryAction` getters) and `@since TODO` (research.md § A3)
- [X] T104 [P] Add the documentation notes the specification promises, as help text in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` / `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.properties`: delivery bodies are visible to anyone with Item/Read on the job; Bitbucket Data Center is usable through the Generic preset; scripts migrating from "Trigger builds remotely" must list their URL parameters on the hook; callbacks need an administrator-permitted destination
- [X] T105 Run formatting and static checks from the repository root and fix findings: `mvn spotless:apply`, `mvn -pl core,test verify -DskipTests`, `yarn lint` (plan gate G-5)
- [X] T106 Run the feature's suites and fix failures: `mvn -pl core test -Dtest='jenkins.webhooks.**'` and `mvn -pl test test -Dtest='jenkins.webhooks.**,hudson.cli.*WebhookCommandTest'`, plus the existing `hudson.model.JobTest`, `hudson.model.AbstractItemTest` and `hudson.model.ItemGroupMixInTest` to cover the three edited core classes
- [X] T107 Walk through the manual scenarios 1 – 7 of `specs/001-inbound-webhook-triggers/quickstart.md` on `mvn -pl war jetty:run`, including the manual checks for research.md U3 (Pipeline job page shows the convert banner) and U5 (Pipeline `properties` step leaves hooks in place) when the Pipeline plugins are installed, and record any deviation as a follow-up task in this file
- [ ] T108 Run the performance spot check of `specs/001-inbound-webhook-triggers/quickstart.md` scenario 8 (50 deliveries/s for 60 s) and confirm on **Manage Jenkins → Webhook statistics** that the 99th-percentile time to answer is under 200 ms and the backlog returns to 0 (SC-002, FR-055)
- [ ] T109 Follow-up to T107: on an instance with the Pipeline plugins installed, check research.md U3 (a Pipeline job page shows the convert banner) and U5 (the Pipeline `properties` step leaves hooks in place), and look at the pages once in a browser; none of this could be done in the environment T107 ran in

**Results recorded for T107 and T108** (2026-12-25)

- T107 was walked through on a real controller started from the war with this change (`java -jar jenkins.war`, not `jetty:run`), driven with `curl` and `jenkins-cli.jar` instead of a browser; pages were read as HTML. Scenarios 1 – 7 behaved as written in quickstart.md, including the restart (six deliveries accepted immediately before `kill -9` all reached a final outcome after the restart, no pending marker left) and `-Djenkins.webhooks.enabled=false` (endpoint and pages `404`, no links, hooks still in `config.xml` after a `POST config.xml` round trip). Deviations: no Pipeline plugins were available, so U3 and U5 are open (T109); with a parameterized job the old trigger URL is `buildWithParameters?token=…` (`build?token=…` answers `405`, as before this feature).
- T108 was run three times with the final code on a shared host that was heavily loaded by other work (load average 400 – 500 on 192 CPUs; one create + write + `fsync` + rename on its disk alone: median 4 ms, 99th percentile 45 ms). Every run: 3000 of 3000 deliveries answered `202`, none `503`, backlog back at 0 when the run ended. Time to answer: median in the ≤ 20 ms bucket, mean 26 – 85 ms, 90.2 % – 98.6 % within 200 ms, 99th percentile in the ≤ 500 ms bucket in two runs and the ≤ 2000 ms bucket in one. **The 99th percentile under 200 ms is therefore not confirmed**; T108 stays open until it is measured on a host that is not shared. The first measurement found a real defect (records written under the per-hook lock: backlog full, 613 of 3000 answered `503`), fixed as recorded under "Decisions taken while implementing".

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational
- **User Story 2 (Phase 4)**: Depends on Foundational; T056 and T057 touch files created in User Story 1. Ships together with User Story 1
- **User Stories 3 – 8 (Phases 5 – 10)**: Each depends on User Story 1 (deliveries must exist); see below for the rest
- **Polish (Phase 11)**: Depends on every story that is to be released

### User Story Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2  (same release as US1; G3 is a release blocker)
                              ├─► US3 ─► US6 (Redeliver acts on the Deliveries views)
                              ├─► US4
                              ├─► US5  (needs US2's owner check, T056)
                              ├─► US7  (callback display in T083 needs US3's views)
                              └─► US8  (statistics instrument US7's CallbackSender if present)
```

- **US1 (P1)**: No dependency on other stories. Not mergeable alone
- **US2 (P1)**: Guard reconciliation (T051 – T054) depends only on the foundation; T055 – T057 extend US1 files
- **US3 (P2)**: Reads what US1 records
- **US4 (P2)**: Extends US1's `HookDeliveryLog` and `DeliveryReceiver`; independent of US3 and US5
- **US5 (P2)**: Extends US1's `DeliveryProcessor`; requires T056 from US2
- **US6 (P3)**: Requires US3 (`DeliveryPage`, views). Works without US4 (then the redelivery ID is checked against retained records only)
- **US7 (P3)**: Requires US1; T083 requires US3. Independent of US6
- **US8 (P3)**: Requires US1; `WebhookStatistics` instrumentation of callbacks (part of T093) applies only once US7 exists

### Within Each User Story

- Tests are written first and fail before implementation
- Value objects before stores, stores before processor and receiver, Java before views
- Several tasks edit the same file in sequence and must not run in parallel: `DeliveryProcessor.java` (T041 → T056 → T070 → T074 → T081 → T082 → T091 → T093), `HookDeliveryLog.java` (T039 → T067 → T074 → T091), `DeliveryReceiver.java` (T043 → T068 → T093), `WebhookService.java` (T022 → T055 → T074 → T099), `WebhookConfigGuard.java` (T021 → T051), `Job.java` (T018 → T054), `Messages.properties` in `jenkins/webhooks` (T002 → T036 → T065 → T083) and in `hudson/cli` (T076 → T098), `WebhookTriggerTest.java` (T028 → T069), `WebhookSecretExposureTest.java` (T030 → T059 → T102)

### Parallel Opportunities

- Phase 1: T002 alongside T001
- Phase 2: T003 – T008 together; T009 – T012 together; T015, T016 and T020 alongside the model tasks
- Phase 3: T024 – T030 together; T031 – T037 together; T047 and T048 together once T045 and T046 define the page objects
- Phase 4: T049 and T050 together; T052 and T053 are different files but both wait for T051
- Phase 5: T060, T061 and T063 together
- Phases 6, 7, 9 and 10 can be staffed in parallel after Phase 4, subject to the same-file sequences listed above
- Phase 10: T084 – T088 together; T092, T094 – T097 and T100 together

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit test core/src/test/java/jenkins/webhooks/SecretVerifierTest.java"
Task: "Unit test core/src/test/java/jenkins/webhooks/DeliveryIdTest.java"
Task: "Unit test core/src/test/java/jenkins/webhooks/PayloadDocumentTest.java"
Task: "Functional test test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java"
Task: "Functional test test/src/test/java/jenkins/webhooks/WebhookTriggerTest.java"
Task: "Functional test test/src/test/java/jenkins/webhooks/DeliveryBuildTrackingTest.java"
Task: "Functional test test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java"

# Launch the independent building blocks together:
Task: "Implement core/src/main/java/jenkins/webhooks/SecretVerifier.java"
Task: "Implement core/src/main/java/jenkins/webhooks/DeliveryId.java"
Task: "Implement core/src/main/java/jenkins/webhooks/PayloadDocument.java"
Task: "Implement core/src/main/java/jenkins/webhooks/Delivery.java and DeliveryTarget.java"
Task: "Implement core/src/main/java/jenkins/webhooks/RejectedAttempt.java"
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookCause.java"
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookDeliveryAction.java"
```

## Parallel Example: User Story 2

```bash
Task: "Functional test test/src/test/java/jenkins/webhooks/WebhookConfigGuardTest.java"
Task: "Functional test test/src/test/java/jenkins/webhooks/WebhookPermissionsTest.java"
```

## Parallel Example: User Story 8

```bash
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookStatistics.java"
Task: "Implement core/src/main/java/hudson/cli/ListWebhooksCommand.java"
Task: "Implement core/src/main/java/hudson/cli/CreateWebhookCommand.java"
Task: "Implement core/src/main/java/hudson/cli/DeleteWebhookCommand.java"
Task: "Edit war/src/main/webapp/help/project-config/triggerRemotely.html"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2 together)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 — validate with quickstart.md scenarios 1 and 2, but do not merge
4. Complete Phase 4: User Story 2 — validate with quickstart.md scenario 4
5. **STOP and VALIDATE**: `WebhookConfigGuardTest`, `WebhookPermissionsTest`, `WebhookEndpointTest`, `WebhookTriggerTest` and `WebhookSecretExposureTest` pass; this pair is the smallest increment that satisfies the release-blocking goals G2 and G3

### Incremental Delivery

1. Setup + Foundational → hooks exist under the access rules
2. US1 + US2 → first mergeable increment (MVP)
3. US3 (Deliveries) → US4 (duplicates) → US5 (fan-out): each testable on its own after the MVP
4. US6 (redeliver) → US7 (callback) → US8 (administration, CLI, conversion)
5. Polish before the release that contains the feature

### Parallel Team Strategy

After Phase 4:

- Developer A: US3, then US6
- Developer B: US4, then US5, then US7 (all centred on `DeliveryProcessor`/`HookDeliveryLog`, so kept with one person to avoid same-file conflicts)
- Developer C: US8 (settings form, statistics, CLI, conversion), coordinating the small `DeliveryProcessor`/`DeliveryReceiver` edits of T091 and T093 with Developer B

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Field constraints are cited from data-model.md, not restated; if a task and data-model.md ever disagree, data-model.md wins
- Research.md fallbacks U1, U2 and U4 are decided by T026, T027 and T029 and applied in T033, T043 and T042; U3 and U5 are manual checks in T107
- Nothing was compiled or run while generating this list (as for the plan); signatures of existing core methods named here should be confirmed when each task starts
- SC-010 and SC-011 are post-release outcomes and have no task
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
