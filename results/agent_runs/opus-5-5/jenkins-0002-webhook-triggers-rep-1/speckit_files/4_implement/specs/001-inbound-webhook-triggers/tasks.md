---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md's Constitution Check gate "Tests accompany every behavior (JenkinsRule integration + unit)" and the quickstart.md test map (one integration test class per user story) request them. Within each story, tests are written first and must fail before implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Single Jenkins core feature (plan.md "Structure Decision"):

- Production Java: `core/src/main/java/jenkins/webhooks/` (CLI in `core/src/main/java/jenkins/webhooks/cli/`)
- Jelly views, help, `Messages.properties`: `core/src/main/resources/jenkins/webhooks/`
- Pure unit tests: `core/src/test/java/jenkins/webhooks/`
- Integration tests (JenkinsRule, JUnit 5 `@WithJenkins`): `test/src/test/java/jenkins/webhooks/`
- War help: `war/src/main/webapp/help/project-config/`

Field constraints are defined once in `data-model.md` and cited as `data-model.md` `Entity.field`. Request and response behavior is defined in `contracts/*.md`. Design decisions are research.md R1–R23.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package layout and shared resources

- [X] T001 Create the directories `core/src/main/java/jenkins/webhooks/`, `core/src/main/java/jenkins/webhooks/cli/`, `core/src/main/resources/jenkins/webhooks/`, `core/src/test/java/jenkins/webhooks/` and `test/src/test/java/jenkins/webhooks/` per plan.md "Source Code"
- [X] T002 [P] Create `core/src/main/resources/jenkins/webhooks/Messages.properties` with display names (Webhooks, Deliveries), the outcome labels `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `failed`, `interrupted`, and every reason string in contracts/delivery-endpoint.md and contracts/callback.md as parameterized keys (e.g. `Reason.RefNotMatched=ref `{0}` does not match `{1}``)
- [X] T003 [P] Check the update-center plugin list for any root action with `getUrlName() == "webhook"` (plan.md "Risks and Mitigations") and record the result under R4 in `specs/001-inbound-webhook-triggers/research.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, storage, registry and job actions that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `WebhookFeature` in `core/src/main/java/jenkins/webhooks/WebhookFeature.java`. Read `SystemProperties.getBoolean("jenkins.webhooks.enabled", true)` once at startup and expose a static `isEnabled()` (FR-046, research R19)
- [X] T005 [P] Implement `WebhookGlobalConfiguration` (`GlobalConfiguration`, `@Symbol("webhooks")`, Unclassified category) in `core/src/main/java/jenkins/webhooks/WebhookGlobalConfiguration.java`, with defaults, `doCheck*` range validation and persistence per `data-model.md` WebhookGlobalConfiguration.workerCount, WebhookGlobalConfiguration.historySize, WebhookGlobalConfiguration.rejectedHistorySize, WebhookGlobalConfiguration.callbackTimeoutSeconds and WebhookGlobalConfiguration.allowPrivateCallbackDestinations. Hide the section when `WebhookFeature.isEnabled()` is false (FR-045)
- [X] T006 [P] Create `core/src/main/resources/jenkins/webhooks/WebhookGlobalConfiguration/config.jelly` and `help-workerCount.html`, `help-historySize.html`, `help-rejectedHistorySize.html`, `help-callbackTimeoutSeconds.html`, `help-allowPrivateCallbackDestinations.html` in the same directory
- [X] T007 [P] Implement `HookAudit` (`{time, userId}`) and `HookHistoryEntry` in `core/src/main/java/jenkins/webhooks/HookAudit.java` and `core/src/main/java/jenkins/webhooks/HookHistoryEntry.java` per `data-model.md` HookHistoryEntry.kind, HookHistoryEntry.userId, HookHistoryEntry.fields and HookHistoryEntry.previousOwner
- [X] T008 [P] Implement `ParameterMapping` in `core/src/main/java/jenkins/webhooks/ParameterMapping.java`, with name validation per `data-model.md` ParameterMapping.parameter (including the reserved `callback_url` target). Path parsing is added in US2
- [X] T009 [P] Implement the `HookPreset` enum skeleton in `core/src/main/java/jenkins/webhooks/HookPreset.java` with the constants of `data-model.md` Hook.preset and per-preset `eventHeader`, `deliveryIdHeader`, `signatureHeader`, `appliesQueryString` and `redactedHeaders` from the data-model.md HookPreset table. Signature verification is added in US1 and events, ref paths and default mappings in US2
- [X] T010 Implement the `Hook` model in `core/src/main/java/jenkins/webhooks/Hook.java` with all fields of data-model.md §2. Cover ID generation per `data-model.md` Hook.id (20 `SecureRandom` bytes, base64url, research R4), name validation per `data-model.md` Hook.name, secret generation and storage per `data-model.md` Hook.secret (64 hex characters; pasted value accepted only for GITLAB, research R3), the default per `data-model.md` Hook.enabled, the capped append-only history per `data-model.md` Hook.history, `data-model.md` Hook.owner, `data-model.md` Hook.created and `data-model.md` Hook.lastEdited. `secret` and `seal` must never be exposed by getters or export (`data-model.md` Hook.secret, `data-model.md` Hook.seal). Depends on the HookAudit, HookHistoryEntry, ParameterMapping and HookPreset tasks above
- [X] T011 Implement `WebhooksJobProperty` (`JobProperty<Job<?,?>>`, descriptor applicable to all `Job` types) in `core/src/main/java/jenkins/webhooks/WebhooksJobProperty.java`. It stores `hooks` per `data-model.md` WebhooksJobProperty.hooks (refuse a 21st hook with a message stating the limit). `reconfigure(...)` returns `this` and `getJobActions` returns nothing. Add `addHook`, `removeHook` and `getHook(id)` helpers that save the job and remove the property when the last hook is deleted (data-model.md §1). The XML-submission seal rules are added in US6
- [X] T012 Implement `HookRegistry` (`@Extension`, `ItemListener`) in `core/src/main/java/jenkins/webhooks/HookRegistry.java`: a `ConcurrentHashMap<hookId, jobFullName>` built in `onLoaded` and maintained in `onCreated`, `onUpdated`, `onLocationChanged` and `onDeleted`, plus `register`/`unregister` used by the UI and CLI. `lookup(hookId)` resolves the job under `ACL.as2(ACL.SYSTEM2)` and re-checks that the hook still exists (research R5). Detect ID collisions on load (data-model.md §8). Copy handling is added in US9
- [X] T013 [P] Implement `DeliveryOutcome` and `MappedValue` in `core/src/main/java/jenkins/webhooks/DeliveryOutcome.java` and `core/src/main/java/jenkins/webhooks/MappedValue.java`, per `data-model.md` Delivery.outcome (all seven outcomes including `interrupted`, plus transient `received`) and `data-model.md` Delivery.mappedParameters (`status` enum `OK`, `NOT_FOUND`, `TRUNCATED`, `FROM_QUERY`)
- [X] T014 [P] Implement `JobStart` and `CallbackRecord` in `core/src/main/java/jenkins/webhooks/JobStart.java` and `core/src/main/java/jenkins/webhooks/CallbackRecord.java`, per `data-model.md` JobStart.status, JobStart.note, JobStart.result, JobStart.parameters, CallbackRecord.state and CallbackRecord.responseExcerpt (truncate to 4 KB in the setter)
- [X] T015 Implement `Delivery` (with nested `HeaderEntry` and `NameValue`) in `core/src/main/java/jenkins/webhooks/Delivery.java` with all fields of data-model.md §3. Cover ID normalization per `data-model.md` Delivery.id (over 200 characters: truncate and append a hash suffix), `data-model.md` Delivery.method, `data-model.md` Delivery.bodyStored, nullable `data-model.md` Delivery.event and `data-model.md` Delivery.ref, and reason storage as `reasonKey` + `reasonArgs` with a localized `getReason()` per `data-model.md` Delivery.reason. Depends on the DeliveryOutcome, MappedValue, JobStart and CallbackRecord tasks above
- [X] T016 Implement `DeliveryLog` in `core/src/main/java/jenkins/webhooks/DeliveryLog.java`. Store per hook under `<job root>/webhooks/<hookId>/` as `state.xml` (`data-model.md` DeliveryLog.nextSeq), `deliveries/<seq>.xml` + `<seq>.body.gz`, and `rejected/<seq>.xml` without body (`data-model.md` Delivery.bodyStored). Keep a lazily loaded in-memory index (`data-model.md` DeliveryLog.index) and a per-hook lock (`data-model.md` DeliveryLog.lock). Provide synchronous `recordReceived`, `recordRejected`, `update`, `load(seq)`, newest-first listing and a body stream. Prune to `WebhookGlobalConfiguration.historySize` and `rejectedHistorySize` (research R7). Provide a static `DeliveryLog.of(job, hookId)` cache that is invalidated on job rename, move and delete
- [X] T017 Implement `WebhooksActionFactory` (`TransientActionFactory<Job>`) in `core/src/main/java/jenkins/webhooks/WebhooksActionFactory.java` with skeleton `WebhooksAction` (`/job/x/webhooks/`) and `DeliveriesAction` (`/job/x/deliveries/`) in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/java/jenkins/webhooks/DeliveriesAction.java`. `getIconFileName()` and `getUrlName()` return `null` when the feature is off or the user lacks Item/Read (FR-001, research R17)
- [X] T018 Create the shared integration-test helper `test/src/test/java/jenkins/webhooks/WebhookTestSupport.java`. It creates hooks programmatically, computes GitHub, Bitbucket and Generic signatures, sends deliveries with `java.net.http.HttpClient` to `j.getURL()` + `webhook/<id>/`, waits until a delivery reaches a given outcome, and runs an embedded `com.sun.net.httpserver.HttpServer` callback receiver (research R23)

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Connect a provider to a job and have pushes build (Priority: P1) 🎯 MVP

**Goal**: Authenticated deliveries to `/webhook/<id>/` start a build of the hook's job as the hook owner. Unauthenticated deliveries are refused and recorded (G1, G2).

**Independent Test**: Create a GitHub-preset hook on a freestyle job and send a correctly signed `push`. Expect `202` with the delivery ID, a build whose cause names the hook, and a `triggered` record. Send the same body with a wrong signature and expect `403`, no build and a `rejected` record.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T019 [P] [US1] Write `core/src/test/java/jenkins/webhooks/DeliveryAuthenticatorTest.java` covering GitHub/Bitbucket HMAC over the body, Generic HMAC over `query + "\n" + body` (empty query), the GitLab token, upper- and lower-case hex, missing or malformed headers, and form-encoded `payload=` bodies verified over raw bytes (contracts/delivery-endpoint.md "Preset headers")
- [X] T020 [P] [US1] Write `test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java` covering US1 acceptance scenarios 1–7 and the response table rows 1–8 of contracts/delivery-endpoint.md (`404` unknown ID and extra path segments, `405` non-POST, `413` with a `rejected` "body too large" record, `403` for an unauthenticated delivery to a disabled hook, `503` + `Retry-After: 30` with a dispatcher stubbed to a full queue). Also assert the build cause text and that the build runs as the owner, by checking `Jenkins.getAuthentication2()` from a test builder

### Implementation for User Story 1

- [X] T021 [US1] Add per-preset proof extraction, event-header reading and delivery-ID-header reading to `core/src/main/java/jenkins/webhooks/HookPreset.java` (FR-012, FR-015, FR-016). The Generic event comes from the body in the processor
- [X] T022 [P] [US1] Implement `DeliveryAuthenticator` in `core/src/main/java/jenkins/webhooks/DeliveryAuthenticator.java`: `javax.crypto.Mac` `HmacSHA256`, constant-time `MessageDigest.isEqual` comparisons, signed material per preset (research R6). Return valid/invalid so the signature headers can be recorded as a verification result
- [X] T023 [P] [US1] Add header redaction to `core/src/main/java/jenkins/webhooks/Delivery.java`. A static `redactHeaders(headers, preset, signatureValid)` applies `data-model.md` Delivery.headers (secret-bearing headers → `[redacted]`, signature headers → `[signature valid]`/`[signature invalid]`) before anything is written to disk (FR-035, plan "Key Design Points" 5)
- [X] T024 [P] [US1] Implement `WebhookAuthorizationAction` (`InvisibleAction`, `Queue.QueueAction`) in `core/src/main/java/jenkins/webhooks/WebhookAuthorizationAction.java` per `data-model.md` WebhookAuthorizationAction.userId. `shouldSchedule` returns true when user IDs differ
- [X] T025 [P] [US1] Implement `WebhookQueueItemAuthenticatorProvider` (`@Extension` `QueueItemAuthenticatorProvider`) in `core/src/main/java/jenkins/webhooks/WebhookQueueItemAuthenticatorProvider.java`. It returns `User.getById(userId, false).impersonate2()` for queue items that carry `WebhookAuthorizationAction` (FR-005, research R10)
- [X] T026 [P] [US1] Implement `WebhookCause` in `core/src/main/java/jenkins/webhooks/WebhookCause.java` per `data-model.md` WebhookCause.hookId, WebhookCause.hookName, WebhookCause.deliveryId, WebhookCause.sourceAddress, WebhookCause.jobFullName and WebhookCause.deliverySeq. Add `core/src/main/resources/jenkins/webhooks/WebhookCause/description.jelly` linking to `/job/<job>/deliveries/<hookId>/<seq>/` (FR-028, research R21)
- [X] T027 [US1] Implement `DeliveryDispatcher` (`@Extension`) in `core/src/main/java/jenkins/webhooks/DeliveryDispatcher.java`: a `ThreadPoolExecutor` sized from `WebhookGlobalConfiguration.workerCount` (resized on save), a `LinkedBlockingQueue` with capacity 10,000, named daemon threads, and tasks run as `ACL.SYSTEM2`. `offer(...)` returns false when the queue is full (research R9). Add a package-private hook for tests to simulate a full queue
- [X] T028 [US1] Implement the first version of `DeliveryProcessor` in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`, covering steps 1, 2, 6 and 7 of contracts/delivery-endpoint.md "Asynchronous processing" for the hook's own job:
  - Parse JSON or GitHub form `payload=`. On failure record `failed` "body is not valid JSON".
  - Determine the event (forge header; Generic body `event`, default `trigger`; missing forge header → `filtered` "no event type").
  - Resolve the owner (`failed` "hook owner `<u>` no longer exists" / "hook owner is not permitted to build this job").
  - Schedule the job through `ParameterizedJobMixIn` with `CauseAction(WebhookCause)` and `WebhookAuthorizationAction`, recording `JobStart` per `data-model.md` JobStart.status and `data-model.md` Delivery.actingUser.
  - Set the outcome to `triggered`.
- [X] T029 [US1] Implement `WebhookRootAction` (`@Extension` `UnprotectedRootAction`, URL name `webhook`, `null` when the feature is off) in `core/src/main/java/jenkins/webhooks/WebhookRootAction.java`, following the evaluation order of contracts/delivery-endpoint.md "Responses":
  - Registry lookup.
  - Bounded raw read with `BoundedInputStream` (5 MB + 1), without calling `getParameter` before verification.
  - `DeliveryAuthenticator`.
  - Enabled check.
  - Generated UUID when no delivery-ID header (`data-model.md` Delivery.id).
  - Synchronous `received` record via `DeliveryLog`.
  - `DeliveryDispatcher.offer`.
  - JSON responses `202`/`403`/`404`/`405`/`413`/`503`. Error bodies must not reveal the hook name or job. Leave a clearly marked call site for the US4 duplicate check
- [X] T030 [P] [US1] Implement `WebhookCrumbExclusion` (`@Extension` `CrumbExclusion`) in `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`, exempting only paths that start with `/webhook/` (research R4, R22)
- [X] T031 [US1] Implement hook creation in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`:
  - `doNew` and `@RequirePOST doCreate` require Item/Configure and Item/Build on the job.
  - Enforce the limit of `data-model.md` WebhooksJobProperty.hooks: respond `409` and state the limit.
  - Make the creator the owner and add a `CREATED` history entry.
  - For the GitLab pasted secret, apply `data-model.md` Hook.secret.
  - Register the hook in `HookRegistry`.
  - Respond with the one-time secret page, or JSON `{id, url, secret}` for `Accept: application/json` (contracts/rest-api.md, FR-009).
- [X] T032 [P] [US1] Create `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` (hook list: name, preset, URL, events, enabled, owner, warning), `new.jelly` (name, preset chooser, events, GitLab "use my own secret" field) and `secret.jelly` (URL and secret shown once with `l:copyButton`, plus the Generic `curl` signing example from contracts/delivery-endpoint.md). Use no inline script
- [X] T033 [US1] Implement `HookPage` in `core/src/main/java/jenkins/webhooks/HookPage.java`, reached via `WebhooksAction.getHook(id)` (`/job/x/webhooks/hook/<id>/`, Item/Read):
  - `@RequirePOST doEnable` and `doDisable` (Item/Configure, `ENABLED`/`DISABLED` history, no owner change).
  - `@RequirePOST doDoDelete` (Item/Configure; unregisters the hook and deletes `webhooks/<hookId>/`).
  - Add `core/src/main/resources/jenkins/webhooks/HookPage/index.jelly` with the owner at the top (FR-006) and a configuration summary.

**Checkpoint**: User Story 1 is fully functional. Signed deliveries build and forged ones are refused and recorded.

---

## Phase 4: User Story 2 - Filter events and map payload fields to build parameters (Priority: P1)

**Goal**: Event and ref filtering, payload-path → parameter mapping with truncation, and per-job parameter filtering, editable from the hook page.

**Independent Test**: Configure a hook with a ref pattern and two mappings on a parameterized job. Send one matching and one non-matching delivery. Expect the first to build with the mapped values and the second to be recorded as `filtered` with a readable reason.

### Tests for User Story 2 ⚠️

- [X] T034 [P] [US2] Write `core/src/test/java/jenkins/webhooks/PayloadPathTest.java`: `$`, `.name`, `[n]`, `['name']` with `\'` escape, invalid syntax, missing → not found, scalar/object/array/`null` rendering, 4096-byte truncation on a code-point boundary (research R14)
- [X] T035 [P] [US2] Write `core/src/test/java/jenkins/webhooks/RefGlobTest.java`: `**`, `*`, `?`, literal regex metacharacters, empty pattern matches all (research R13)
- [X] T036 [P] [US2] Write `core/src/test/java/jenkins/webhooks/HookPresetTest.java`: known events, default mappings and ref extraction per preset, including the GitLab `target_branch` → `$.ref` fallback (FR-019, FR-020, FR-021)
- [X] T037 [P] [US2] Write `test/src/test/java/jenkins/webhooks/FilterAndMappingTest.java` covering US2 acceptance scenarios 1–7 plus "no ref in payload" with a non-empty pattern, and an edit of the ref pattern by a user without Item/Build being refused

### Implementation for User Story 2

- [X] T038 [P] [US2] Implement `PayloadPath` (parser + evaluator, `FormValidation`-friendly parse errors) in `core/src/main/java/jenkins/webhooks/PayloadPath.java` per `data-model.md` ParameterMapping.path and research R14
- [X] T039 [P] [US2] Implement `RefGlob` in `core/src/main/java/jenkins/webhooks/RefGlob.java` per `data-model.md` Hook.refPattern and research R13
- [X] T040 [US2] Add `knownEvents`, `refPaths` and `defaultMappings` to `core/src/main/java/jenkins/webhooks/HookPreset.java` from the research R13 event lists and the data-model.md "Preset defaults" table (the Generic default includes `callback_url ← $.callback_url`)
- [X] T041 [US2] Add validation to `core/src/main/java/jenkins/webhooks/Hook.java` for `data-model.md` Hook.events (forge presets: a non-empty subset of known events; Generic: free text split on commas and newlines, empty = all), `data-model.md` Hook.refPattern, and `data-model.md` Hook.mappings with `data-model.md` ParameterMapping.parameter and `data-model.md` ParameterMapping.path (paths parsed with `PayloadPath`). Pre-fill preset defaults on new hooks
- [X] T042 [US2] Implement `Hook.applyEdit(HookEdit, actingUser)` in `core/src/main/java/jenkins/webhooks/Hook.java`. It computes changed fields and classifies them as ownership-relevant or neutral per the "Field classes" of data-model.md §2. Any ownership-relevant change requires Item/Build for the acting user on the hook's job (refused with a message naming the job), sets owner := actor and appends an `EDITED` entry with the field names. This enforces G3 from the first edit form. US5 extends the check to also-start jobs and US6 completes the ownership features
- [X] T043 [US2] Add filtering and mapping to `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`:
  - Event-not-selected and ref filtering, recording `data-model.md` Delivery.event and `data-model.md` Delivery.ref with the reasons in contracts/delivery-endpoint.md steps 3–4.
  - Mapping evaluation into `data-model.md` Delivery.mappedParameters with statuses `OK`/`NOT_FOUND`/`TRUNCATED`.
  - Per-job parameter building that keeps only parameters the job defines, uses `ParameterDefinition.createValue(String)`, fills defaults and records the parameters passed in `data-model.md` JobStart.parameters (FR-023, research R15).
- [X] T044 [US2] Implement editing in `core/src/main/java/jenkins/webhooks/HookPage.java`: `doConfigure`, `@RequirePOST doConfigSubmit` via `Hook.applyEdit` (`400` with the message on refusal), and `doCheckPath` (Item/Configure) using `PayloadPath`
- [X] T045 [P] [US2] Create `core/src/main/resources/jenkins/webhooks/HookPage/configure.jelly` (events multi-select or Generic free text, ref pattern, repeatable mapping rows with `checkPath`), and add the same fields to `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`, pre-filling preset defaults by reloading `new?preset=…` (no inline script). Add `help-refPattern.html` and `help-mappings.html` in `core/src/main/resources/jenkins/webhooks/HookPage/`

**Checkpoint**: User Stories 1 and 2 work. Real pipelines receive the mapped `BRANCH`/`GIT_SHA`.

---

## Phase 5: User Story 3 - See why a delivery did or did not build (Priority: P1)

**Goal**: A Deliveries tab and detail page, visible with Item/Read, that explain every outcome with redacted, inert content and survive restarts (G4).

**Independent Test**: As a user with only Item/Read, open the Deliveries tab after sending deliveries with each outcome. Every outcome, reason, build link and expanded detail is visible, and no secret material is shown.

### Tests for User Story 3 ⚠️

- [X] T046 [P] [US3] Write `test/src/test/java/jenkins/webhooks/DeliveriesTabTest.java` covering US3 acceptance scenarios 1–5: all outcomes listed with reasons and build links, expanded detail, GitLab token `[redacted]`, signature verification result, `<script>` bodies rendered inert, body route headers (`text/plain`, attachment, `nosniff`), and denial without Item/Read for the tab, its API and the hook page
- [X] T047 [P] [US3] Write the history-survives-restart and `interrupted`-at-startup cases (US3-6, FR-039, SC-009) in `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java` using `JenkinsSessionExtension`

### Implementation for User Story 3

- [X] T048 [US3] Implement build tracking in `core/src/main/java/jenkins/webhooks/CallbackTracker.java` (`@Extension`; nested `RunListener` and `QueueListener`). `onStarted` fills `data-model.md` JobStart.buildNumber from the `WebhookCause`. `onFinalized` fills `data-model.md` JobStart.result. `QueueListener.onLeft` for cancelled items sets `ABORTED` per `data-model.md` JobStart.result. Each change is persisted through `DeliveryLog.update`. Callback sending is added in US7
- [X] T049 [US3] Add the startup step that marks deliveries still in `received` as `interrupted` per `data-model.md` Delivery.outcome. Use an `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` in `core/src/main/java/jenkins/webhooks/DeliveryDispatcher.java`, scanning each hook's `DeliveryLog` (FR-039, research R9)
- [X] T050 [US3] Complete `core/src/main/java/jenkins/webhooks/DeliveriesAction.java`: newest-first listing across hooks, filter by hook and outcome, 50 per page, `@ExportedBean` export at depth 0 (summary rows), `getDynamic(hookId)` → `seq` → `DeliveryPage`, and Item/Read checks (FR-034, contracts/rest-api.md)
- [X] T051 [US3] Implement `DeliveryPage` in `core/src/main/java/jenkins/webhooks/DeliveryPage.java`: delivery detail export (depth 1, including `body` only when it is 256 KB or smaller) and `doBody` serving the gzip body as `text/plain`, `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff` (FR-035, FR-036). Add `@Exported` annotations to `Delivery`, `JobStart`, `MappedValue` and `CallbackRecord` matching the "Delivery" shape in contracts/rest-api.md
- [X] T052 [P] [US3] Create `core/src/main/resources/jenkins/webhooks/DeliveriesAction/index.jelly` (rows: time, source address, event, delivery ID, localized outcome and reason, build links, callback outcome) and `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly` (`<details>`/`<pre>` with default Jelly escaping for headers, query string and body; mapped parameters with "not found"/"truncated" markers; parameters per job). Render no delivery content unescaped or in unescaped attributes

**Checkpoint**: All P1 visibility is in place. A read-only developer can diagnose every outcome.

---

## Phase 6: User Story 4 - Retries never double-deploy (Priority: P1)

**Goal**: An atomic per-hook duplicate check on delivery ID and signed-content fingerprint, covering in-flight deliveries and never blocked by rejected ones (G6).

**Independent Test**: Send the same authenticated delivery twice, before and after the first has finished processing. Expect exactly one build and a second record marked `duplicate`. A copy with a fresh delivery-ID header is also `duplicate`.

### Tests for User Story 4 ⚠️

- [X] T053 [P] [US4] Write `test/src/test/java/jenkins/webhooks/DuplicateDeliveryTest.java` covering US4 acceptance scenarios 1–4: sequential; in-flight (block the build with a latch); concurrent identical deliveries from two threads; rejected-then-valid with the same ID; fresh-ID replay with the reason "same signed content as delivery `X`"; and a generated-ID delivery detected by fingerprint

### Implementation for User Story 4

- [X] T054 [P] [US4] Add fingerprint computation to `core/src/main/java/jenkins/webhooks/DeliveryAuthenticator.java` per `data-model.md` Delivery.fingerprint: SHA-256 hex of `presetId + "\n" + signedMaterial`, where the signed material is the body for forge presets and `query + "\n" + body` for Generic (research R8)
- [X] T055 [US4] Add the `data-model.md` DeliveryLog.byId and `data-model.md` DeliveryLog.byFingerprint indexes (non-rejected only) to `core/src/main/java/jenkins/webhooks/DeliveryLog.java`, rebuilt on lazy load and updated on prune. Add an atomic `recordAcceptedOrDuplicate(...)` that holds `data-model.md` DeliveryLog.lock while checking and writing (FR-024, FR-025)
- [X] T056 [US4] Wire the duplicate check into `core/src/main/java/jenkins/webhooks/WebhookRootAction.java` after the enabled check: record `duplicate` with the reason naming the earlier delivery, answer `202`, and do not enqueue

**Checkpoint**: All P1 stories are complete. This is the MVP release candidate.

---

## Phase 7: User Story 5 - One delivery starts several jobs (Priority: P2)

**Goal**: An **also start** list that schedules extra jobs once each, skipping missing or forbidden jobs with a uniform note.

**Independent Test**: Configure a hook with three **also start** jobs and send one delivery. Expect four builds linked from the one record, each receiving only its own parameters.

### Tests for User Story 5 ⚠️

- [X] T057 [P] [US5] Write `test/src/test/java/jenkins/webhooks/AlsoStartTest.java` covering US5 acceptance scenarios 1–4: four builds linked from one delivery; a missing job and a forbidden job produce identical notes; a save is refused naming a job the editor cannot build; the own job and a duplicate entry are scheduled once

### Implementation for User Story 5

- [X] T058 [US5] Add validation for `data-model.md` Hook.alsoStart to `core/src/main/java/jenkins/webhooks/Hook.java` (limit, duplicates removed on save). Extend the Item/Build check in `Hook.applyEdit` and in `WebhooksAction.doCreate` to every job in the resulting list, refusing with a message that names the blocking job (a missing or unreadable job counts as blocking) (FR-007, US5-3)
- [X] T059 [US5] Extend scheduling in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` to the hook's job plus the deduplicated **also start** list, each scheduled once, with the owner's Item/Build checked per job. Skipped jobs get the uniform note of `data-model.md` JobStart.note, which must not reveal whether the job is missing or forbidden (FR-026)
- [X] T060 [P] [US5] Add the **also start** repeatable field (job full names with autocompletion) to `core/src/main/resources/jenkins/webhooks/HookPage/configure.jelly` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`, and show per-job notes in `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly`

**Checkpoint**: Monorepo dispatch works without seed-job glue.

---

## Phase 8: User Story 6 - Team members maintain hooks without breaking them (Priority: P2)

**Goal**: Ownership follows security-relevant edits, Take ownership, secret regeneration, an audit history, owner warnings, and sealed XML submissions that cannot name another owner (G3).

**Independent Test**: User A creates a hook. User B (Configure + Build) edits the ref pattern, and builds continue, now owned by B. User C (no Build on an also-start job) cannot add it. A `config.xml` submission by a non-administrator cannot set the owner to another user.

### Tests for User Story 6 ⚠️

- [X] T061 [P] [US6] Write `core/src/test/java/jenkins/webhooks/HookSealTest.java`: the seal is stable under job rename, changes with every ownership-relevant field, the secret and the owner, and a tampered or missing seal is detected (research R11)
- [X] T062 [P] [US6] Write `test/src/test/java/jenkins/webhooks/HookOwnershipTest.java` covering US6 acceptance scenarios 1–6 and the SC-005 matrix: UI edit, neutral edit, Take ownership refused naming the job, deleted or downgraded owner → `failed` + warning, POST `config.xml` / `update-job` / `create-job` by non-admin vs. admin vs. SYSTEM, a non-admin lacking Build on the own job → saved disabled, also-start forbidden → whole submission fails, and the history list on the hook page

### Implementation for User Story 6

- [X] T063 [US6] Complete history recording in `core/src/main/java/jenkins/webhooks/Hook.java`. Ownership moves record the `data-model.md` HookHistoryEntry.kind `OWNERSHIP_MOVED` with `data-model.md` HookHistoryEntry.previousOwner and render as "edited by B: refPattern; ownership moved from A to B". Renames record `RENAMED`. Enable, disable and rename never change `data-model.md` Hook.owner. Update `data-model.md` Hook.lastEdited on every change
- [X] T064 [US6] Add to `core/src/main/java/jenkins/webhooks/HookPage.java`: `@RequirePOST doTakeOwnership` (`OWNERSHIP_TAKEN`, FR-008) and `@RequirePOST doRegenerateSecret` (new secret per `data-model.md` Hook.secret, `SECRET_REGENERATED`, owner := actor, one-time `secret.jelly` page) (FR-009). Both are subject to the same Item/Build checks as `Hook.applyEdit`
- [X] T065 [US6] Compute `data-model.md` Hook.ownerWarning in `core/src/main/java/jenkins/webhooks/Hook.java` (owner missing or lacking Item/Build on the hook's job). Show the warning with a **Take ownership** button and the history list (time, user, kind, fields) in `core/src/main/resources/jenkins/webhooks/HookPage/index.jelly`
- [X] T066 [P] [US6] Implement `HookSeal` in `core/src/main/java/jenkins/webhooks/HookSeal.java` per `data-model.md` Hook.seal: `HMACConfidentialKey` `jenkins.webhooks.HookSeal` over a canonical encoding of the ID, every ownership-relevant field, the SHA-256 of the plaintext secret and the owner, excluding the job name (research R11). Reseal on every Jenkins-made change in `Hook.java`
- [X] T067 [US6] Implement the XML submission rules in `core/src/main/java/jenkins/webhooks/WebhooksJobProperty.java` and `Hook.readResolve` per contracts/job-config-xml.md "Submission rules" while `Items.currentlyUpdatingByXml()`:
  - A valid seal is kept as is.
  - For `ACL.SYSTEM2` or Overall/Administer submitters, keep the submitted `data-model.md` Hook.owner and reseal.
  - Otherwise the owner becomes the submitter, with a history entry whose `data-model.md` HookHistoryEntry.userId is the submitter. For startup configuration the userId is `SYSTEM`.
  - If the submitter lacks Item/Build on an also-start job, throw in `readResolve` so the whole submission fails naming the job.
  - If the submitter lacks Item/Build on the hook's own job, save the hook disabled with `DISABLED_BY_SUBMISSION`.
  - Enforce the limits of `data-model.md` WebhooksJobProperty.hooks and `data-model.md` Hook.alsoStart, unique `data-model.md` Hook.name, and instance-wide unique `data-model.md` Hook.id (on collision or a missing ID: new ID, new secret, owner := submitter, disabled).
  - Update `HookRegistry`.

**Checkpoint**: Shared team ownership is safe. No edit path lets a user build what they could not build themselves.

---

## Phase 9: User Story 7 - Pass parameters by URL and receive a result callback (Priority: P2)

**Goal**: Signed Generic query parameters and one result callback per delivery to an allow-listed, SSRF-safe URL (G5).

**Independent Test**: For a Generic hook with an allowed prefix, a delivery with an allowed `callback_url` gets one POST after the builds finish, with the outcome shown. An outside URL produces no request. Two deliveries that differ only in `?ENV=` produce builds with their own values.

### Tests for User Story 7 ⚠️

- [X] T068 [P] [US7] Write `core/src/test/java/jenkins/webhooks/CallbackDestinationPolicyTest.java`: prefix normalization (case, default port, dot segments, `https://a.com` vs `https://a.com.evil.net`), the effective default prefix, non-http(s) schemes, loopback, link-local, `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `metadata.google.internal`, and the admin override (contracts/callback.md)
- [X] T069 [P] [US7] Write `test/src/test/java/jenkins/webhooks/GenericQueryAndCallbackTest.java` covering US7 acceptance scenarios 1–9 with the `WebhookTestSupport` receiver (`allowPrivateCallbackDestinations=true`): query override, tampered query → `403`, forge query ignored, callback payload and worst result, cancelled-in-queue `ABORTED`, delivery URL vs. hook URL, disallowed URL note, 5xx retries (shortened delays via a test hook), allowed vs. disallowed redirect, refused scheme or address, and no callback when nothing started
- [X] T070 [P] [US7] Add a pending-callback-across-restart case (build finishes while the controller is down → callback sent after startup) to `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java`

### Implementation for User Story 7

- [X] T071 [US7] Extend `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`:
  - Generic hooks apply UTF-8-decoded query parameters over mapped values with `FROM_QUERY` status.
  - Forge presets with a query string set `data-model.md` Delivery.queryIgnored.
  - The reserved `callback_url` target (`data-model.md` ParameterMapping.parameter) and the Generic `callback_url` query parameter (query wins) supply the delivery callback URL instead of a build parameter.
  - Resolve the URL with `CallbackDestinationPolicy`, recording `data-model.md` Delivery.callbackNote "callback URL not allowed by hook configuration" when disallowed (FR-017, FR-022, FR-030).
- [X] T072 [P] [US7] Implement `CallbackDestinationPolicy` in `core/src/main/java/jenkins/webhooks/CallbackDestinationPolicy.java`. Cover normalized prefix matching against `data-model.md` Hook.allowedCallbackPrefixes, with the effective default derived from `data-model.md` Hook.callbackUrl. Cover the scheme and resolved-address checks honoring `WebhookGlobalConfiguration.allowPrivateCallbackDestinations` (FR-030, FR-032, research R16)
- [X] T073 [US7] Add validation for `data-model.md` Hook.callbackUrl and `data-model.md` Hook.allowedCallbackPrefixes (absolute http/https) to `core/src/main/java/jenkins/webhooks/Hook.java`, and add both fields to `core/src/main/resources/jenkins/webhooks/HookPage/configure.jelly` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly` with `help-callback.html` in `core/src/main/resources/jenkins/webhooks/HookPage/`. The help documents the residual DNS-rebinding risk
- [X] T074 [P] [US7] Implement `CallbackSender` in `core/src/main/java/jenkins/webhooks/CallbackSender.java` per contracts/callback.md "Request" and "Transport":
  - Use `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)` and a per-attempt timeout from `WebhookGlobalConfiguration.callbackTimeoutSeconds`.
  - Handle at most 5 redirect hops manually, checking each with `CallbackDestinationPolicy`.
  - Retry after 2 s, 8 s and 30 s on `jenkins.util.Timer` for 5xx responses and connection errors.
  - Record `data-model.md` CallbackRecord.state, CallbackRecord.statusCode, CallbackRecord.latencyMs, CallbackRecord.attempts, CallbackRecord.responseExcerpt, CallbackRecord.error and CallbackRecord.sentAt.
- [X] T075 [US7] Extend `core/src/main/java/jenkins/webhooks/CallbackTracker.java` to send callbacks:
  - Persist pending state in `webhooks/<hookId>/callbacks/<seq>.xml`.
  - When every `JobStart` is final, compute the worst `Result` and submit `CallbackSender` exactly once.
  - Reconcile pending callbacks at startup and send for builds that finished while the controller was down.
  - Follow queue folding via `Queue.Item.getFuture()` (research R10 note).
  - Make `DeliveryLog` pruning skip deliveries with pending callbacks in `core/src/main/java/jenkins/webhooks/DeliveryLog.java`.
- [X] T076 [P] [US7] Show the callback URL, state, status, latency, attempts, error and response excerpt, the `callbackNote`, and "query parameters are ignored for this preset" in `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly`, and the callback outcome column in `core/src/main/resources/jenkins/webhooks/DeliveriesAction/index.jelly`

**Checkpoint**: Deploy portals receive results, and alert routes pass signed per-route parameters.

---

## Phase 10: User Story 8 - Redeliver after fixing the job (Priority: P2)

**Goal**: **Redeliver** for users with Item/Build, run as that user, CSRF-protected, never for `rejected` deliveries.

**Independent Test**: As a user with Item/Read + Item/Build, redeliver a stored delivery. A new delivery `<original>-r1` references the original and runs as that user. A user with only Item/Read is not offered the action and is refused through the API and CLI.

### Tests for User Story 8 ⚠️

- [X] T077 [P] [US8] Write `test/src/test/java/jenkins/webhooks/RedeliverTest.java` covering US8 acceptance scenarios 1–5: `-r1`/`-r2` IDs and the original reference, the current hook configuration applied, the build running as the redeliverer, jobs the redeliverer cannot build skipped with the standard note, the button hidden and POST refused without Item/Build, no action for `rejected`, and POST without a crumb refused

### Implementation for User Story 8

- [X] T078 [US8] Add `redeliver(original, user)` to `core/src/main/java/jenkins/webhooks/DeliveryLog.java`. It creates a delivery with ID `<original>-r<n>` per `data-model.md` Delivery.id and `data-model.md` Delivery.redeliveryCount, sets `data-model.md` Delivery.originalSeq, Delivery.originalId and Delivery.redeliveredBy, copies the stored headers, query and body, and bypasses authentication and duplicate checks (FR-037)
- [X] T079 [US8] Make the acting user a parameter in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`. Redeliveries run filtering, mapping and starting with the hook's current configuration as the redelivering user (`data-model.md` Delivery.actingUser) and skip jobs that user may not build. Add the redelivery description variant from data-model.md §5 to `core/src/main/java/jenkins/webhooks/WebhookCause.java`
- [X] T080 [US8] Implement `@RequirePOST doRedeliver` in `core/src/main/java/jenkins/webhooks/DeliveryPage.java`: Item/Build on the hook's job, refused for `rejected`, `303` to the new delivery for the UI or `201` JSON `{delivery}` (FR-037, FR-038, contracts/rest-api.md)
- [X] T081 [P] [US8] Add the **Redeliver** button (POST form with crumb, shown only with Item/Build and when `outcome != rejected`) and the original/redelivery links to `core/src/main/resources/jenkins/webhooks/DeliveryPage/index.jelly` and `core/src/main/resources/jenkins/webhooks/DeliveriesAction/index.jelly`

**Checkpoint**: All P2 stories are complete.

---

## Phase 11: User Story 9 - Manage hooks from the CLI, REST API and configuration-as-code (Priority: P3)

**Goal**: CLI commands, REST export without secrets, config round-trip, and copy semantics.

**Independent Test**: Create, list, redeliver and delete a hook through the CLI. Read hooks and deliveries over REST. Export and re-import the job configuration and confirm identical hooks with no plaintext secret.

### Tests for User Story 9 ⚠️

- [X] T082 [P] [US9] Write `test/src/test/java/jenkins/webhooks/WebhookCliTest.java` using `CLICommandInvoker` for all four commands, covering permissions, exit codes `0`/`3`/`6`, the secret printed only by `create-webhook`, `--secret-stdin` for GitLab, and `--map` replacing defaults (contracts/cli-commands.md)
- [X] T083 [P] [US9] Write `test/src/test/java/jenkins/webhooks/WebhookRestApiTest.java`: `webhooks/api/json`, `webhooks/hook/<id>/api/json` and `deliveries/api/json?depth=0|1` match contracts/rest-api.md, never contain `secret` or `seal`, apply the same redactions as the UI, and are denied without Item/Read
- [X] T084 [P] [US9] Write `test/src/test/java/jenkins/webhooks/WebhookConfigRoundTripTest.java`: an admin export/re-import yields identical hooks (IDs, owners, encrypted secrets, seals still valid), Item/ExtendedRead sees `********` for secrets (US9-4, US9-5), and a jobs-without-hooks `config.xml` is unchanged
- [X] T085 [P] [US9] Write `test/src/test/java/jenkins/webhooks/WebhookJobLifecycleTest.java`: rename and move keep hook URLs working and history moves with the job; copy gives new IDs and secrets, the copier as owner, and disabled hooks; delete → `404` and history removed (spec "Edge Cases")

### Implementation for User Story 9

- [X] T086 [US9] Add `@ExportedBean`/`@Exported` to `core/src/main/java/jenkins/webhooks/Hook.java` (the "Hook" shape in contracts/rest-api.md, including the computed `url`, with `data-model.md` Hook.secret and `data-model.md` Hook.seal never exported). Export the hook list from `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and the hook detail with history from `core/src/main/java/jenkins/webhooks/HookPage.java` (FR-042)
- [X] T087 [US9] Implement copy handling in `HookRegistry.onCopied` in `core/src/main/java/jenkins/webhooks/HookRegistry.java`. Each copied hook gets a new `data-model.md` Hook.id, a new `data-model.md` Hook.secret, `data-model.md` Hook.owner = copying user, `data-model.md` Hook.enabled = false, and a reset `data-model.md` Hook.history of `created (copied from <source job>)`. Then reseal, register and save (FR-044, research R12)
- [X] T088 [P] [US9] Implement `ListWebhooksCommand` (`list-webhooks JOB [--format text|json]`, Item/Read) in `core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java` per contracts/cli-commands.md
- [X] T089 [P] [US9] Implement `CreateWebhookCommand` in `core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java` per contracts/cli-commands.md. It reuses the creation and validation logic from `WebhooksAction.doCreate` and `Hook` (move the shared code into a package-private `Hook.create(...)` factory if needed) and prints `id`/`url`/`secret` once
- [X] T090 [P] [US9] Implement `DeleteWebhookCommand` (`delete-webhook JOB HOOK_ID`, Item/Configure, unknown hook → exit `3`) in `core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java`
- [X] T091 [P] [US9] Implement `RedeliverWebhookCommand` (`redeliver-webhook JOB DELIVERY_ID`, Item/Build, most recent match across the job's hooks, `rejected` → exit `3`, prints the new ID) in `core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java` using `DeliveryLog.redeliver`

**Checkpoint**: Large controllers can script hooks and read history.

---

## Phase 12: User Story 10 - Convert "Trigger builds remotely" to a webhook (Priority: P3)

**Goal**: A **Convert to webhook** banner that creates a Generic hook with a new secret and leaves the old token active.

**Independent Test**: On a job with an authentication token, click **Convert to webhook**. Expect a Generic hook with a newly generated secret (shown once) and the converting user as owner, while the old token still works.

### Tests for User Story 10 ⚠️

- [X] T092 [P] [US10] Write `test/src/test/java/jenkins/webhooks/ConvertRemoteTriggerTest.java`: the banner is shown only with a token and Configure + Build, conversion creates a Generic hook with a new secret (not the old token), the owner is the converter, the reminder is shown, the old `/build?token=` still works, and the 20-hook limit is respected

### Implementation for User Story 10

- [X] T093 [P] [US10] Implement `RemoteTriggerConversion` in `core/src/main/java/jenkins/webhooks/RemoteTriggerConversion.java` (`isApplicable(job, user)`: `ParameterizedJob` with non-null `getAuthToken()` and Item/Configure + Item/Build). Add `@RequirePOST doConvert` in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`, which creates the Generic hook with defaults and renders `secret.jelly` with the "old token remains active" reminder (FR-047, research R18)
- [X] T094 [P] [US10] Create `core/src/main/resources/jenkins/webhooks/WebhooksAction/conversionBanner.jelly` and include it optionally next to `jobpropertysummaries.jelly` in `core/src/main/resources/hudson/model/Job/index.jelly`
- [X] T095 [P] [US10] Update `war/src/main/webapp/help/project-config/triggerRemotely.html` and the help text in `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` to point to Webhooks, and add a link sentence to the localized `triggerRemotely_*.html` files only where trivially translatable (FR-048)

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, feature switch, performance, documentation and CI checks across all stories

- [X] T096 [P] Implement `WebhookMetrics` (`@Extension`, `@ExportedBean`) in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` (deliveries per minute by outcome, ack latency p50/p99 over the last 1,024 samples, queue depth, delivery-to-build-start p50/p99, callback success rate; research R20). Record from `WebhookRootAction`, `CallbackTracker` (`onStarted`) and `CallbackSender`
- [X] T097 [P] Implement `WebhookAdminLink` (`ManagementLink`, Overall/Administer, `/manage/webhooks/api/json`) in `core/src/main/java/jenkins/webhooks/WebhookAdminLink.java` with `core/src/main/resources/jenkins/webhooks/WebhookAdminLink/index.jelly` (FR-049, contracts/rest-api.md "Administration")
- [X] T098 [P] Write `test/src/test/java/jenkins/webhooks/WebhookMetricsTest.java` asserting that the metrics endpoint is admin-only and that counters move after deliveries of each outcome
- [X] T099 Hide the webhook CLI commands when `WebhookFeature.isEnabled()` is false through an `ExtensionFilter` in `core/src/main/java/jenkins/webhooks/WebhookFeature.java`, and audit every action, route and the global configuration section for the switch (FR-046, research R19)
- [X] T100 [P] Write `test/src/test/java/jenkins/webhooks/WebhookFeatureSwitchTest.java` (`JenkinsSessionExtension` with `-Djenkins.webhooks.enabled=false`: `404` endpoint, no links, CLI "No such command", data kept after re-enabling) (quickstart.md Scenario F)
- [X] T101 [P] Write `test/src/test/java/jenkins/webhooks/WebhookLoadSmokeTest.java`, `@Disabled` unless `-Djenkins.webhooks.loadSmoke=true`. It sends 50 signed deliveries/s for 60 s to a filtered hook and asserts p99 acknowledgement < 200 ms (SC-002, quickstart.md §3)
- [X] T102 [P] Review `core/src/main/resources/jenkins/webhooks/Messages.properties` and all Jelly views for unused or missing keys, and add `help-*.html` for every hook form field in `core/src/main/resources/jenkins/webhooks/HookPage/`
- [X] T103 Run `mvn spotless:apply` and `mvn -pl core,test -am -DskipTests verify` (SpotBugs, access modifiers), then fix findings in `core/src/main/java/jenkins/webhooks/`
- [X] T104 Run the automated suites and the manual Scenarios A–F of `specs/001-inbound-webhook-triggers/quickstart.md`, and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3–12)**: Depend on Foundational. US1 is the base on which every other story's behavior is observed (the endpoint and processor).
- **Polish (Phase 13)**: Depends on the stories it touches (metrics need US1, US3 and US7; the feature switch needs US9's CLI commands).

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies.
- **US2 (P1)**: Needs US1 (`DeliveryProcessor`, `HookPage`). Introduces `Hook.applyEdit`.
- **US3 (P1)**: Needs US1 (records to display). Independent of US2 and US4. Can run in parallel with US2.
- **US4 (P1)**: Needs US1 (`WebhookRootAction`). Can run in parallel with US2 and US3.
- **US5 (P2)**: Needs US2 (`Hook.applyEdit`, per-job parameter building).
- **US6 (P2)**: Needs US2 (`Hook.applyEdit`). Uses US5's also-start checks when present, but can be implemented and tested without them (the also-start submission rule is a no-op without also-start).
- **US7 (P2)**: Needs US2 (mappings) and US3 (`CallbackTracker` build tracking, Deliveries views).
- **US8 (P2)**: Needs US3 (`DeliveryPage`) and US1.
- **US9 (P3)**: Needs US1 and US3. `redeliver-webhook` needs US8. Copy semantics need US6's `HookSeal`.
- **US10 (P3)**: Needs US1 (hook creation).

```text
Setup → Foundational → US1 ─┬─ US2 ─┬─ US5
                            │       ├─ US6 ──┐
                            │       └────────┼─ US7 (also needs US3)
                            ├─ US3 ─┬─ US8 ──┼─ US9 (also needs US6)
                            │       └────────┘
                            ├─ US4
                            └─ US10
                                         all → Polish
```

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Models/value classes before services (`DeliveryLog`, `DeliveryProcessor`)
- Services before routes (`WebhookRootAction`, `WebhooksAction`, `HookPage`, `DeliveryPage`)
- Routes before views
- Story complete before moving to the next priority when working sequentially

### Parallel Opportunities

- Setup: Messages.properties and the URL-collision check run in parallel.
- Foundational: `WebhookFeature`, `WebhookGlobalConfiguration` (+ views), `HookAudit`/`HookHistoryEntry`, `ParameterMapping`, `HookPreset`, `DeliveryOutcome`/`MappedValue` and `JobStart`/`CallbackRecord` are all [P]. `Hook`, `WebhooksJobProperty`, `HookRegistry`, `Delivery` and `DeliveryLog` follow in order.
- After US1: US2, US3, US4 and US10 can proceed in parallel. They touch different files, except that US2, US5, US7 and US8 all edit `DeliveryProcessor.java`, so serialize those edits.
- All test-writing tasks marked [P] within a story can run together.
- US9 CLI commands are four independent files.

### Files edited by several stories (serialize edits)

`Hook.java` (Foundational, US2, US5, US6, US7, US9), `DeliveryProcessor.java` (US1, US2, US5, US7, US8), `HookPage.java` (US1, US2, US6, US9), `WebhooksAction.java` (Foundational, US1, US5, US9, US10), `DeliveryLog.java` (Foundational, US4, US7, US8), `CallbackTracker.java` (US3, US7), `DeliveryPage/index.jelly` (US3, US5, US7, US8).

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "Write core/src/test/java/jenkins/webhooks/DeliveryAuthenticatorTest.java"
Task: "Write test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java"

# Then the independent US1 building blocks together:
Task: "Implement DeliveryAuthenticator in core/src/main/java/jenkins/webhooks/DeliveryAuthenticator.java"
Task: "Implement WebhookAuthorizationAction in core/src/main/java/jenkins/webhooks/WebhookAuthorizationAction.java"
Task: "Implement WebhookQueueItemAuthenticatorProvider in core/src/main/java/jenkins/webhooks/WebhookQueueItemAuthenticatorProvider.java"
Task: "Implement WebhookCause + description.jelly"
Task: "Implement WebhookCrumbExclusion in core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java"
```

## Parallel Example: User Story 2

```bash
Task: "Write core/src/test/java/jenkins/webhooks/PayloadPathTest.java"
Task: "Write core/src/test/java/jenkins/webhooks/RefGlobTest.java"
Task: "Write core/src/test/java/jenkins/webhooks/HookPresetTest.java"
Task: "Write test/src/test/java/jenkins/webhooks/FilterAndMappingTest.java"
# then
Task: "Implement PayloadPath in core/src/main/java/jenkins/webhooks/PayloadPath.java"
Task: "Implement RefGlob in core/src/main/java/jenkins/webhooks/RefGlob.java"
```

## Parallel Example: User Story 7

```bash
Task: "Write core/src/test/java/jenkins/webhooks/CallbackDestinationPolicyTest.java"
Task: "Write test/src/test/java/jenkins/webhooks/GenericQueryAndCallbackTest.java"
# then
Task: "Implement CallbackDestinationPolicy in core/src/main/java/jenkins/webhooks/CallbackDestinationPolicy.java"
Task: "Implement CallbackSender in core/src/main/java/jenkins/webhooks/CallbackSender.java"
```

## Parallel Example: User Story 9

```bash
Task: "Implement ListWebhooksCommand in core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java"
Task: "Implement CreateWebhookCommand in core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java"
Task: "Implement DeleteWebhookCommand in core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java"
Task: "Implement RedeliverWebhookCommand in core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run `WebhookEndpointTest` and quickstart.md Scenario A steps 1–3 and 5
5. Demo: a signed GitHub push builds and a forged one is refused

US1 alone is the technical MVP. The releasable P1 increment is US1–US4, because filtering (US2), visibility (US3) and duplicate safety (US4) are all P1 and G4/G6 are release goals.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → authenticated builds (MVP demo)
3. US2 + US3 + US4 (in parallel where staffed) → releasable P1 feature
4. US5, US6, US7, US8 → P2 increments, each independently testable
5. US9, US10 → automation and migration
6. Polish → metrics, feature-switch audit, load smoke, quickstart validation

### Parallel Team Strategy

1. The team completes Setup + Foundational + US1 together
2. Then: Developer A takes US2 → US5 → US6; Developer B takes US3 → US8 → US7; Developer C takes US4 → US10 → US9
3. Coordinate edits on the shared files listed under "Files edited by several stories"

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Decision recorded (no one available to confirm): `Hook.applyEdit`'s FR-007 ownership rule is introduced in US2, the first story that adds an edit form, rather than in US6. This keeps G3 intact at every increment. US6 completes take-ownership, secret regeneration, history rendering, owner warnings and the XML seal rules.
- Decision recorded: build-number and result tracking (`CallbackTracker` listeners) is placed in US3, because the Deliveries tab needs build links. Callback sending stays in US7.
- Decision recorded: `WebhookMetricsTest` is added beyond the plan.md test list so that FR-049 has test coverage, consistent with the "tests accompany every behavior" gate.
- Decision recorded during implementation (T067): XStream swallows exceptions thrown from `readResolve`, so the XML submission rules run in `WebhooksJobProperty.setOwner` while `Items.currentlyUpdatingByXml()` and fail the submission with `hudson.model.Failure`. See research.md "Implementation decisions" for this and the other choices made during implementation.
- Decision recorded during implementation (T003): no offline access to the update center; no known plugin registers the `webhook` root URL (details under R4 in research.md).
- Decision recorded during implementation (T104): the manual quickstart scenarios were covered by the automated integration tests that exercise the same steps (A–F); two job-configuration-form round-trip tests skip themselves on hosts without fonts, which HtmlUnit needs for the form's layout script.
- Verify tests fail before implementing. Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
