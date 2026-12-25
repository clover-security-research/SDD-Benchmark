# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: No test-writing tasks are generated. spec.md does not request tests or a TDD approach. Verification is expressed as the independent test criteria per story and the quickstart scenarios in the checkpoints. See Notes.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented, verified and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1, US2, ...). Setup, Foundational and Polish tasks have no story label.
- Every task names the exact file path it creates or changes.
- Field citations (`data-model.md: Entity.field`) point to the canonical field definition. Do not copy the constraint text into the code comments unless the code needs it.

## Path Conventions

Jenkins core (single repository). Abbreviations used below:

- `JAVA` = `core/src/main/java/jenkins/triggers/webhook/`
- `RES` = `core/src/main/resources/jenkins/triggers/webhook/`
- `CLI` = `core/src/main/java/hudson/cli/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build baseline and create the package skeleton

- [X] T001 Confirm the Java release and the Stapler/Jelly API level (`StaplerRequest2`) from the parent POM in `pom.xml` and existing core code, and record the result in `specs/001-inbound-webhook-triggers/plan.md` Technical Context (plan open item 2)
- [X] T002 [P] Create `JAVA/package-info.java` with the package Javadoc for `jenkins.triggers.webhook`, stating that the package is new in `@since 2.591` and that it holds the inbound webhook trigger feature
- [X] T003 [P] Create `RES/Messages.properties` as the localizable string bundle for the package. `Messages.java` is generated from it by the localizer plugin (plan Project Structure)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Entities, persistence, presets, dispatcher and configuration that every user story uses. MUST be complete before any user story phase starts.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Confirm the order in which `QueueItemAuthenticatorProvider` implementations are consulted in `core/src/main/java/hudson/model/queue/Tasks.java`, so the hook owner's identity applies even when an administrator has configured another queue authenticator. Record the result in `specs/001-inbound-webhook-triggers/research.md` §3 (plan open item 1). Blocks T026.
- [X] T005 [P] Confirm the current GitLab event-UUID header, the Bitbucket Cloud signature and request-ID headers, and the GitHub header names against the providers' documentation. Record the result in `specs/001-inbound-webhook-triggers/research.md` §7 (plan open item 3). Blocks T020 and T021.
- [X] T006 [P] Implement the `DeliveryOutcome` enum in `JAVA/DeliveryOutcome.java` with values `received`, `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `unauthorized`, `error` (data-model.md: `Delivery.outcome`, `DeliveryOutcome`)
- [X] T007 [P] Implement `ParameterMapping` in `JAVA/ParameterMapping.java` with `parameter` and `path` (data-model.md: `ParameterMapping.parameter`, `ParameterMapping.path`)
- [X] T008 [P] Implement `HookChange` in `JAVA/HookChange.java` with the `kind` enum (`CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`, `ENABLED_CHANGED`), `user`, `time` and `changedFields` (data-model.md: `HookChange.kind`, `HookChange.user`, `HookChange.time`, `HookChange.changedFields`)
- [X] T009 Implement `Hook` in `JAVA/Hook.java` with the fields `name`, `id`, `preset`, `secret`, `owner`, `events`, `refPattern`, `mappings`, `alsoStart`, `callbackUrl`, `enabled` and `history`. Generate `id` from 128 random bits as 32 lowercase hex characters. Store `secret` as `hudson.util.Secret`. (data-model.md: `Hook.name`, `Hook.id`, `Hook.preset`, `Hook.secret`, `Hook.owner`, `Hook.events`, `Hook.refPattern`, `Hook.mappings`, `Hook.alsoStart`, `Hook.callbackUrl`, `Hook.enabled`, `Hook.history`). Depends on T007, T008.
- [X] T010 [P] Implement `DerivedParameter` in `JAVA/DerivedParameter.java` with `name`, `value`, `source` (`MAPPING`, `QUERY`, `DEFAULT`) and `truncated` (data-model.md: `DerivedParameter.name`, `DerivedParameter.value`, `DerivedParameter.source`, `DerivedParameter.truncated`)
- [X] T011 [P] Implement `BuildRef` in `JAVA/BuildRef.java` with `jobFullName`, `buildNumber`, `result`, `url`, `status` (`STARTED`, `FINAL`, `NOT_STARTED`, `SKIPPED`) and `reason` (data-model.md: `BuildRef.jobFullName`, `BuildRef.buildNumber`, `BuildRef.result`, `BuildRef.url`, `BuildRef.status`, `BuildRef.reason`)
- [X] T012 [P] Implement `CallbackResult` in `JAVA/CallbackResult.java` with `url`, `attempts`, `statusCode`, `latencyMillis`, `responseBody` and `finishedAt` (data-model.md: `CallbackResult.url`, `CallbackResult.attempts`, `CallbackResult.statusCode`, `CallbackResult.latencyMillis`, `CallbackResult.responseBody`, `CallbackResult.finishedAt`)
- [X] T013 Implement `Delivery` in `JAVA/Delivery.java` with all fields from data-model.md: `id`, `hookId`, `providerDeliveryId`, `receivedAt`, `sourceAddress`, `headers`, `queryString`, `body` (raw bytes), `event`, `outcome`, `reason`, `parameters`, `notes`, `buildRefs`, `redeliveryOf`, `callback`, `callbackState` (`NONE`, `PENDING`, `SENT`, `FAILED`, `NOT_STARTED`). (data-model.md: `Delivery.id`, `Delivery.hookId`, `Delivery.providerDeliveryId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.headers`, `Delivery.queryString`, `Delivery.body`, `Delivery.event`, `Delivery.outcome`, `Delivery.reason`, `Delivery.parameters`, `Delivery.notes`, `Delivery.buildRefs`, `Delivery.redeliveryOf`, `Delivery.callback`, `Delivery.callbackState`). Depends on T006, T010, T011, T012.
- [X] T014 [P] Implement `JsonPath` in `JAVA/JsonPath.java` (annotated `@Restricted(NoExternalUse.class)`). Accept only `$`, `.name`, `[n]`, `['name']` and `["name"]`. Reject any other syntax with an exception at parse time. Evaluation returns "not mapped" for a missing path and never throws. Use `net.sf.json` (research §8; data-model.md: `ParameterMapping.path`)
- [X] T015 Implement `WebhookJobProperty` in `JAVA/WebhookJobProperty.java`: a `JobProperty` holding the hook list (`hooks`, maximum 20), serialized into `config.xml`. Its descriptor is applicable to every job type, including Freestyle and Pipeline (FR-001, FR-039). Depends on T009. (data-model.md: `Hook` validation rule for the 20-hook limit)
- [X] T016 [P] Implement `WebhookTriggerConfiguration` in `JAVA/WebhookTriggerConfiguration.java` as a `GlobalConfiguration` with: `enabled` (default on, FR-041), dispatcher workers (default 4, FR-040), history size per hook (default 500, FR-040), callback timeout (default 10 seconds, FR-040)
- [X] T017 Implement `DeliveryStore` in `JAVA/DeliveryStore.java`. Persist each delivery as one `XmlFile` at `<job root>/webhooks/<hookId>/deliveries/<deliveryId>.xml`. Keep an in-memory per-hook index of `providerDeliveryId` values. Prune the oldest records beyond the history size but never prune a delivery whose callback is pending. Reload all deliveries on startup (FR-036). Never write the secret. (data-model.md: `Delivery.providerDeliveryId`; data-model.md "Storage locations" and "Pruning and duplicates"). Depends on T013, T016.
- [X] T018 [P] Implement the `WebhookPreset` extension point in `JAVA/preset/WebhookPreset.java`. Its methods cover the signature check (constant time with `MessageDigest.isEqual`), event extraction, delivery-ID header, ref extraction, default events and default parameter mappings (research §7 table; data-model.md: `Hook.preset`)
- [X] T019 [P] Implement `JAVA/preset/GitHubPreset.java`: `X-Hub-Signature-256` HMAC-SHA256 over the raw body, `X-GitHub-Event`, `X-GitHub-Delivery`, ref from `ref`, default mappings `BRANCH←ref` and `GIT_SHA←after` (push) or `pull_request.head.sha`, default event list `push`, `pull_request`, `release`, `workflow_dispatch` and others (FR-017). Depends on T018. (data-model.md: `Hook.preset`, `Hook.events`)
- [X] T020 [P] Implement `JAVA/preset/GitLabPreset.java`: `X-Gitlab-Token` compared to the secret in constant time, `X-Gitlab-Event`, `X-Gitlab-Event-UUID`, ref from `ref` (merge requests: `object_attributes.target_branch`), default mappings `BRANCH←ref` and `GIT_SHA←checkout_sha` or `object_attributes.last_commit.id`, events `Push Hook`, `Merge Request Hook`, `Tag Push Hook` and others (FR-017). Depends on T005, T018. (data-model.md: `Hook.secret`, `Hook.events`)
- [X] T021 [P] Implement `JAVA/preset/BitbucketCloudPreset.java`: `X-Hub-Signature` HMAC-SHA256 over the raw body, `X-Event-Key`, `X-Request-UUID`, ref from `push.changes[0].new.name`, default mappings `BRANCH←…` and `GIT_SHA←push.changes[0].new.target.hash`, standard repository events (FR-017). Depends on T005, T018. (data-model.md: `Hook.events`)
- [X] T022 [P] Implement `JAVA/preset/GenericPreset.java`: `X-Jenkins-Signature` HMAC-SHA256 over the raw body, event from the body `event` field defaulting to `trigger`, `X-Jenkins-Delivery`, ref from `ref`, default mappings `callback_url←callback_url` and `SENDER←sender`, free-text events (FR-017, FR-021). Depends on T018. (data-model.md: `Hook.events`, `Hook.callbackUrl`)
- [X] T023 Implement `JAVA/Dispatcher.java`: a bounded queue and a `ContextResettingExecutorService` fixed pool sized from `WebhookTriggerConfiguration` workers (research §5). Expose `submit`, which returns false when the queue is full so the endpoint can answer `503`. On startup, re-submit every delivery still in outcome `received` (research §5, FR-036). Depends on T016, T017.

**Checkpoint**: Foundation ready. User story implementation can now begin, in parallel where staffed.

---

## Phase 3: User Story 1 - Create a hook and build on the next push (Priority: P1) 🎯 MVP

**Goal**: A job owner creates a GitHub hook with `push` selected, copies the URL and secret once, and a signed `push` delivery starts one build. A non-selected event is recorded as `filtered`.

**Independent Test**: On a job with no hooks, create a GitHub hook with `push` selected, send a correctly signed `push` delivery, and confirm exactly one build starts and the delivery is listed as `triggered`. Send a correctly signed `pull_request` delivery and confirm no build starts and the delivery is `filtered` with the reason "event `pull_request` is not selected".

### Implementation for User Story 1

- [X] T024 [US1] Implement `JAVA/Authorizer.java`: resolve the owner with `User.get(ownerId, false, …)`, impersonate with `ACL.as2`, and check `job.hasPermission(Item.BUILD)` for each target job (research §4; FR-024). Hook owner per data-model.md: `Hook.owner`
- [X] T025 [US1] Implement `JAVA/WebhookOwnerAction.java`: a queue action holding the owner's user ID. It persists in `queue.xml` (research §3; FR-036). Depends on T009. (data-model.md: `Hook.owner`)
- [X] T026 [US1] Implement `JAVA/WebhookOwnerAuthenticator.java`: a `QueueItemAuthenticatorProvider` whose `authenticate2(Queue.Item)` returns the owner's `Authentication` through `User#impersonate2()` when `WebhookOwnerAction` is present, and `null` otherwise. Apply the order recorded by T004 and document it in the Javadoc (FR-025). Depends on T004, T025.
- [X] T027 [US1] Implement `JAVA/WebhookCause.java` extending `hudson.model.Cause`, with the "Started by webhook …" text (research §11)
- [X] T028 [US1] Implement `JAVA/WebhookBuildAction.java`: a run action holding the hook ID and delivery ID, persisted in `build.xml` (research §11). Depends on T027.
- [X] T029 [US1] Implement `JAVA/WebhookEndpoint.java` as an `UnprotectedRootAction` with URL name `webhook-trigger` and POST-only child `invoke/<hookId>` (contracts/inbound-delivery.md, check order steps 1, 2, 4 and 7). Respond `404` for an unknown hook ID, `405` for a non-POST method, `403` with outcome `rejected` for a failed secret check, and otherwise write a `received` delivery and answer `202` with `{"deliveryId": …, "outcome": "received"}`. Then submit through `Dispatcher`. The secret check uses the hook's preset and `MessageDigest.isEqual` (FR-008, FR-009, FR-014). (data-model.md: `Hook.id`, `Delivery.providerDeliveryId`, `Delivery.receivedAt`, `Delivery.sourceAddress`). Depends on T017, T018, T023.
- [X] T030 [US1] Implement `JAVA/WebhookCrumbExclusion.java`: a `CrumbExclusion` that exempts exactly the path `/webhook-trigger/invoke/` and nothing else (plan Constitution Check, security row)
- [X] T031 [US1] In `JAVA/Dispatcher.java`, implement the event filter: when the event from the preset is not in `Hook.events`, record outcome `filtered` with reason "event `<event>` is not selected" and start no build (FR-010, FR-018; data-model.md: `Hook.events`, `Delivery.reason`). Depends on T029.
- [X] T032 [US1] In `JAVA/Dispatcher.java`, implement the ref filter: when `Hook.refPattern` is set and the preset's ref does not match its glob, record outcome `filtered` with reason "ref `<ref>` does not match `<pattern>`" (FR-018; data-model.md: `Hook.refPattern`). Depends on T031.
- [X] T033 [US1] In `JAVA/Dispatcher.java`, start one build of the hook's job as the owner, with `WebhookOwnerAction`, `WebhookCause` and `WebhookBuildAction` on the queue item. Record a `BuildRef` with status `STARTED` and the build URL, and set the outcome to `triggered` (FR-024, FR-025; data-model.md: `BuildRef.status`, `Delivery.buildRefs`). Depends on T024, T026, T028, T032.
- [X] T034 [US1] Implement `JAVA/WebhookJobAction.java` as a `TransientActionFactory<Job>` at URL `webhooks`. It provides the Webhooks page, the add-hook form (name, preset, events, ref pattern) and the creation action. Generate the secret with a random source and show it once. Creation appends a `CREATED` `HookChange` (FR-001, FR-002, FR-005, FR-006; data-model.md: `Hook.name`, `Hook.preset`, `Hook.events`, `Hook.refPattern`, `Hook.secret`, `HookChange.kind`). Depends on T009, T015.
- [X] T035 [US1] Validate on save in `JAVA/WebhookJobAction.java` and `JAVA/WebhookJobProperty.java`: refuse a 21st hook with a message stating the limit (US1 acceptance 4); require `name`, unique within the job; require at least one event; reject a malformed `refPattern` glob; default `enabled` to true (data-model.md: `Hook.name`, `Hook.events`, `Hook.refPattern`, `Hook.enabled`). Depends on T034.
- [X] T036 [US1] Create `RES/WebhookJobAction/index.jelly` (hook list with the owner shown at the top, FR-004) and `RES/WebhookJobAction/hook.jelly` (creation form, with the URL and the secret shown once plus a copy button, FR-005, FR-007). Depends on T034.

**Checkpoint**: User Story 1 is fully functional. Walk quickstart Scenario A, and the US1 acceptance scenarios 1 to 4, against the MVP scope.

---

## Phase 4: User Story 2 - Pass the pushed commit to the build through parameter mapping (Priority: P1)

**Goal**: Mapped body values set build parameters, so the build uses the exact pushed `BRANCH` and `GIT_SHA`. Values are truncated at 4 KB, and missing paths are recorded as not mapped.

**Independent Test**: Create a hook with mappings `BRANCH ← ref` and `GIT_SHA ← head_commit.id`, send a delivery with known values, and confirm the started build's parameters equal those values.

### Implementation for User Story 2

- [X] T037 [US2] Implement `JAVA/ParameterResolver.java`: evaluate each `ParameterMapping.path` against the parsed body through `JsonPath`, convert the value to text (strings as-is, numbers and booleans in canonical JSON, objects and arrays as compact JSON), truncate to 4 KB of UTF-8 at a character boundary, and record "value truncated to 4 KB" in `Delivery.notes`. A missing path leaves the parameter unset and records "parameter X not mapped" (FR-019; research §9; data-model.md: `DerivedParameter.value`, `DerivedParameter.truncated`, `Delivery.notes`). Depends on T014, T013.
- [X] T038 [US2] In `JAVA/ParameterResolver.java`, filter the derived parameters against the job's `ParametersDefinitionProperty`. Drop undefined names with a note. When the job defines a default and no value is derived, set `DerivedParameter.source` to `DEFAULT` (research §12; FR-003; data-model.md: `DerivedParameter.source`). Depends on T037.
- [X] T039 [US2] In `JAVA/Dispatcher.java`, pass the resolved parameters to the build as a `ParametersAction` and store them in `Delivery.parameters` (FR-032; data-model.md: `Delivery.parameters`). Depends on T033, T038.
- [X] T040 [US2] In `JAVA/WebhookJobAction.java` and `RES/WebhookJobAction/hook.jelly`, add the mapping rows, pre-filled from the preset's defaults (`BRANCH`, `GIT_SHA`, `SENDER`). Validate each `ParameterMapping.path` with `JsonPath` at save and refuse the save on a syntax error (FR-019, FR-020; data-model.md: `Hook.mappings`, `ParameterMapping.parameter`, `ParameterMapping.path`). Depends on T014, T034.

**Checkpoint**: User Story 2 works independently. Walk quickstart Scenario B.

---

## Phase 5: User Story 7 - Developers debug a missing build from the Deliveries tab (Priority: P1)

**Goal**: A user with read access sees each delivery's time, source, event, ID, outcome and reason, and can expand it to see headers, query string and body exactly as received, next to the derived parameters.

**Independent Test**: Send a delivery that the ref pattern filters out. As a user with read-only access to the job, open the Deliveries tab and confirm the outcome, reason and full received content are visible.

### Implementation for User Story 7

- [X] T041 [US7] In `JAVA/WebhookEndpoint.java`, store the headers, query string and raw body exactly as received on every accepted delivery. Replace the value of `X-Gitlab-Token` with `[redacted]` in `Delivery.headers`, and keep HMAC signature headers as received (FR-032, FR-033; data-model.md: `Delivery.headers`, `Delivery.queryString`, `Delivery.body`). Depends on T029.
- [X] T042 [US7] Create `RES/WebhookJobAction/deliveries.jelly`: the list of the hook's last 500 deliveries showing time, source address, event, delivery ID, outcome, reason and builds with links (FR-031; data-model.md: `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.event`, `Delivery.providerDeliveryId`, `Delivery.outcome`, `Delivery.reason`, `Delivery.buildRefs`). Gate the tab on `Item.READ` in `JAVA/WebhookJobAction.java`. Depends on T034.
- [X] T043 [US7] Create `RES/WebhookJobAction/delivery.jelly`: the expanded view of one delivery with all headers, the query string and the body exactly as received, beside `Delivery.parameters` (FR-032; data-model.md: `Delivery.headers`, `Delivery.queryString`, `Delivery.body`, `Delivery.parameters`). Depends on T041, T042.
- [X] T044 [US7] Ensure a `rejected` delivery records its headers and body with outcome `rejected` and never stores the secret (FR-033; US7 acceptance 3; data-model.md: `Delivery.outcome`, `Hook.secret`). Depends on T029, T041.

**Checkpoint**: User Story 7 works independently. Walk quickstart Scenario C.

---

## Phase 6: User Story 9 - Provider retries do not start builds twice (Priority: P1)

**Goal**: A repeated provider delivery ID for the same hook starts no build and is recorded as `duplicate`. The same ID on another hook is a new delivery.

**Independent Test**: Send the same signed delivery twice with the same delivery ID. Confirm one build starts and the second delivery is recorded as `duplicate`.

### Implementation for User Story 9

- [X] T045 [US9] In `JAVA/WebhookEndpoint.java`, add the duplicate check (contracts/inbound-delivery.md, check order step 6). If the provider delivery ID is already in the hook's history, record `duplicate` and answer `202` without a build. When the provider sends no delivery ID, generate one and skip the duplicate check (FR-013, FR-022; data-model.md: `Delivery.providerDeliveryId`). Depends on T029, T017.
- [X] T046 [US9] In `JAVA/DeliveryStore.java`, make the check-then-insert for a provider delivery ID run under a per-hook lock, so two simultaneous deliveries with the same ID are accepted once. Scope the index to the hook, so the same ID on another hook is new (research §6; US9 acceptance 2; data-model.md: `Delivery.providerDeliveryId`). Depends on T017, T045.

**Checkpoint**: User Story 9 works independently. Walk quickstart Scenario E.

---

## Phase 7: User Story 10 - Fast acknowledgement for providers with short timeouts (Priority: P1)

**Goal**: A valid delivery is acknowledged with `202` before any build starts. Disabled hooks, oversize bodies, a full queue and non-JSON bodies each get the response and outcome the contract defines.

**Independent Test**: Under a queue with many items, send deliveries and measure the time to acknowledgement. Confirm every response code and outcome against the contract table.

### Implementation for User Story 10

- [X] T047 [US10] In `JAVA/WebhookEndpoint.java`, read at most 5 MB + 1 byte. For a larger body, answer `413` and record `rejected` with no body kept (contracts/inbound-delivery.md, check order step 3; FR-015; data-model.md: `Delivery.body`). Depends on T029.
- [X] T048 [US10] In `JAVA/WebhookEndpoint.java`, after a successful secret check, answer `202` and record `disabled` for a disabled hook, with no build (FR-014; data-model.md: `Hook.enabled`). Ensure the response body is the JSON `{deliveryId, outcome}` shape from the contract. Depends on T029, T045.
- [X] T049 [US10] In `JAVA/WebhookEndpoint.java`, when `Dispatcher.submit` returns false, answer `503` with `Retry-After: 5`, and leave the record in outcome `received` so the dispatcher processes it later (contracts/inbound-delivery.md; research §5). Depends on T023, T029.
- [X] T050 [US10] In `JAVA/Dispatcher.java`, decode GitHub's `payload=` form-encoded body before parsing. Record a body that is neither JSON nor the `payload=` form as `filtered` with reason "body is not JSON" and start no build (contracts/inbound-delivery.md, processing rule 1; spec Edge Cases; data-model.md: `Delivery.reason`). Depends on T031.

**Checkpoint**: User Story 10 works independently. Walk quickstart Scenario D.

---

## Phase 8: User Story 3 - One push starts several jobs with the same parameters (Priority: P2)

**Goal**: One delivery starts the hook's job and each "also start" job, with the mapped parameters that each job defines. A job that is missing or not permitted is named in the delivery and skipped, and the other builds still start.

**Independent Test**: Create a hook on job A with "also start" jobs B and C, send one delivery, and verify that A, B and C each start one build with the same mapped parameters.

### Implementation for User Story 3

- [X] T051 [US3] Add the "also start" list to `RES/WebhookJobAction/hook.jelly` and to `JAVA/WebhookJobAction.java`. Accept job full names. Validation on save refuses the hook's own job (FR-003; data-model.md: `Hook.alsoStart`). Depends on T034.
- [X] T052 [US3] In `JAVA/Dispatcher.java`, for each "also start" job resolved by full name at processing time: start one build with the resolved parameters filtered to the parameters that job defines (FR-003). Record a `BuildRef` with status `NOT_STARTED` and reason "job not found" when the job does not exist (data-model.md: `Hook.alsoStart`, `BuildRef.jobFullName`, `BuildRef.status`, `BuildRef.reason`). Depends on T039, T051.
- [X] T053 [US3] In `JAVA/Dispatcher.java`, check each "also start" job with `Authorizer` (T024). A job the owner cannot build gets a `BuildRef` with status `SKIPPED` and reason "not authorized". The other builds still start, and the delivery lists every build (US3 acceptance 3; data-model.md: `BuildRef.status`, `BuildRef.reason`, `Delivery.buildRefs`). Depends on T024, T052.

**Checkpoint**: User Story 3 works independently. Walk quickstart Scenario J.

---

## Phase 9: User Story 4 - Team hooks keep working when their creator leaves (Priority: P2)

**Goal**: Users with configure permission can edit a hook without changing its owner. "Take ownership" moves ownership to the current user. Owner permission loss is recorded as `unauthorized`, and the owner is warned on the hook page.

**Independent Test**: Create a hook as user X, have user Y (with configure permission) change its event list and mapping, confirm the owner is still X and deliveries still start builds. Then have Y take ownership and confirm the owner is now Y.

### Implementation for User Story 4

- [X] T054 [US4] In `JAVA/WebhookJobAction.java`, implement the edit action for events, ref pattern, mappings, "also start" list and callback URL for users with `Item.CONFIGURE`. Save without changing `owner`, and append an `EDITED` `HookChange` that lists the changed fields (FR-004, FR-006; data-model.md: `Hook.owner`, `HookChange.kind`, `HookChange.changedFields`). Depends on T034, T040.
- [X] T055 [US4] In `JAVA/WebhookJobAction.java`, implement "Take ownership": set `owner` to the current user and append an `OWNERSHIP_TAKEN` `HookChange` (FR-004; US4 acceptance 2; data-model.md: `Hook.owner`, `HookChange.user`, `HookChange.time`). Depends on T054.
- [X] T056 [US4] In `JAVA/WebhookJobAction.java`, implement the enable/disable toggle (appending `ENABLED_CHANGED`) and "Regenerate secret" (replace `Hook.secret` immediately, with no grace period, and append `SECRET_REGENERATED`). The old secret is rejected from the moment of regeneration (FR-005, FR-006; data-model.md: `Hook.secret`, `Hook.enabled`, `HookChange.kind`). Depends on T054.
- [X] T057 [US4] In `JAVA/Dispatcher.java` and `JAVA/Authorizer.java`, when the owner account is missing or disabled, or the owner lacks `Item.BUILD` at delivery time, record outcome `unauthorized` with a reason that names the authorization failure, and start no build (FR-024; US4 acceptance 3; data-model.md: `DeliveryOutcome`, `Delivery.reason`, `Hook.owner`). Depends on T024, T033.
- [X] T058 [US4] In `RES/WebhookJobAction/hook.jelly`, show the owner at the top and a warning to job owners when the owner cannot build the job or the account is disabled. Create `RES/WebhookJobAction/history.jelly` to list the hook's `HookChange` entries, visible to anyone who can read the job (FR-004, FR-006; data-model.md: `HookChange.kind`, `HookChange.user`, `HookChange.time`). Depends on T055, T057.

**Checkpoint**: User Story 4 works independently. Walk quickstart Scenario F.

---

## Phase 10: User Story 5 - A portal sends a request and gets the result posted back (Priority: P2)

**Goal**: When every build a delivery started has reached a final state, Jenkins POSTs one result to the callback URL. Retries follow the back-off, and the callback's status, latency and response excerpt are stored and shown on the delivery.

**Independent Test**: Run a local HTTP listener as the callback URL, send a delivery whose body carries that URL, let the build finish, and verify the listener receives one request with the hook, delivery, build and result details.

### Implementation for User Story 5

- [X] T059 [US5] Implement `JAVA/CallbackNotifier.java`: track pending state per delivery (`Delivery.callbackState` = `PENDING`) with each build. Mark a build final through a `RunListener` extension (`onFinalized`, covering aborted builds) and a `QueueListener` extension (`onLeft` for a cancelled item) (research §10; FR-027). Declare the listeners as nested `@Extension` classes. Depends on T013, T017, T033.
- [X] T060 [US5] In `JAVA/CallbackNotifier.java`, resolve the callback URL in this order: the delivery's mapped `callback_url`, then a `callback_url` query parameter, then the hook's `callbackUrl`. Accept only `http` and `https` (FR-021, FR-028; data-model.md: `Hook.callbackUrl`, `CallbackResult.url`). Depends on T059.
- [X] T061 [US5] In `JAVA/CallbackNotifier.java`, send one `POST` with the JSON body from `contracts/callback-payload.md`, including the overall-result rule and `NOT_STARTED` entries. The body never contains the secret, headers or raw body (FR-027, FR-033). Depends on T060.
- [X] T062 [US5] In `JAVA/CallbackNotifier.java`, send with `java.net.http.HttpClient` through the instance proxy from `ProxyConfiguration`, following redirects, with the timeout from `WebhookTriggerConfiguration` (default 10 seconds) (FR-029, FR-040). Depends on T016, T061.
- [X] T063 [US5] In `JAVA/CallbackNotifier.java`, retry on a 5xx response or a connection error, after 5 s, 30 s and 120 s, scheduled on `jenkins.util.Timer.get()`. Do not retry a 4xx response (research §10; contracts/callback-payload.md; data-model.md: `CallbackResult.attempts`). Depends on T062.
- [X] T064 [US5] In `JAVA/CallbackNotifier.java`, store the final status code, the latency of the last attempt, the first 4 KB of the response body and `finishedAt` on `Delivery.callback`, and set `callbackState` to `SENT` or `FAILED` (FR-030; data-model.md: `CallbackResult.statusCode`, `CallbackResult.latencyMillis`, `CallbackResult.responseBody`, `CallbackResult.finishedAt`, `Delivery.callbackState`). Depends on T063.
- [X] T065 [US5] In `JAVA/CallbackNotifier.java`, add a periodic sweep that finalizes a queued build still in the queue after the fixed 7-day limit as `NOT_STARTED`, so a callback is always eventually sent (research §10; spec Assumptions). Depends on T059.
- [X] T066 [US5] In `RES/WebhookJobAction/deliveries.jelly`, show the callback URL, status, latency and the response excerpt, including a 4xx explanation (US5 acceptance 4; data-model.md: `Delivery.callback`, `Delivery.callbackState`). Depends on T042, T064.
- [X] T067 [US5] In `JAVA/CallbackNotifier.java`, reload the pending callbacks on startup from the deliveries that `DeliveryStore` loaded, so a pending callback is still sent after a restart (FR-036; quickstart Scenario K). Depends on T017, T059.

**Checkpoint**: User Story 5 works independently. Walk quickstart Scenario G.

---

## Phase 11: User Story 6 - One sender serves several environments through the URL (Priority: P2)

**Goal**: Query-string values set build parameters and take precedence over mapped body values. A query parameter the job does not define is ignored.

**Independent Test**: Send the same signed body twice, once with `?ENV=prod-eu` and once with `?ENV=prod-us`, and verify the two builds get the two different `ENV` values.

### Implementation for User Story 6

- [X] T068 [US6] In `JAVA/ParameterResolver.java`, apply query-string parameters after the mapped values. A `QUERY` value replaces a `MAPPING` value for the same name, and an undefined name is dropped with a note (FR-012; data-model.md: `DerivedParameter.source`, `Delivery.queryString`). Depends on T037, T038.
- [X] T069 [US6] In `RES/WebhookJobAction/delivery.jelly`, show each derived parameter with its `source` (`MAPPING`, `QUERY`, `DEFAULT`) so the override is visible (FR-032; data-model.md: `DerivedParameter.source`). Depends on T043, T068.

**Checkpoint**: User Story 6 works independently. Walk quickstart Scenario I.

---

## Phase 12: User Story 8 - Redeliver after fixing the Jenkinsfile (Priority: P2)

**Goal**: A user with build permission redelivers a stored delivery. It is processed again as a new delivery that references the original. It is not a duplicate and needs no secret. A `rejected` delivery cannot be redelivered.

**Independent Test**: Make a delivery that starts a build which fails because of a parameter error, fix the job, click **Redeliver**, and verify a new delivery is recorded that references the original and starts a new build with the same parameters.

### Implementation for User Story 8

- [X] T070 [US8] In `JAVA/WebhookJobAction.java`, add the POST-only (`@RequirePOST`) redeliver action at `deliveries/{deliveryId}/redeliver`. Require `Item.READ` and `Item.BUILD` (FR-034, FR-035; data-model.md: `Delivery.redeliveryOf`). Depends on T042.
- [X] T071 [US8] In `JAVA/Dispatcher.java`, process a redelivery as a new `Delivery` with `redeliveryOf` set to the original `id`, using the stored body and headers. Skip the secret check and the duplicate check (FR-023, FR-034; US8 acceptance 2). Builds still run as the hook's owner (FR-024). Depends on T070, T033.
- [X] T072 [US8] In `RES/WebhookJobAction/deliveries.jelly`, show **Redeliver** for each delivery except `rejected` ones, and never set `redeliveryOf` on a `rejected` delivery (FR-034; US8 acceptance 3; data-model.md: `Delivery.outcome`, `Delivery.redeliveryOf`). Depends on T042, T070.

**Checkpoint**: User Story 8 works independently. Walk quickstart Scenario H.

---

## Phase 13: User Story 11 - Administrators migrate from "Trigger builds remotely" (Priority: P3)

**Goal**: A job that uses the remote-trigger token shows a banner offering **Convert to webhook**. Converting creates a Generic hook that uses the old token as its secret, owned by the converting user. The old remote-trigger URL keeps working.

**Independent Test**: On a job using the old token, click **Convert to webhook**, then send a signed delivery to the new hook and verify a build starts. Confirm the old token URL still starts a build.

### Implementation for User Story 11

- [X] T073 [US11] In `JAVA/WebhookJobAction.java`, add the POST-only **Convert to webhook** action. It creates a Generic hook whose `secret` is the existing remote-trigger token from `BuildAuthorizationToken.getEncryptedToken()`, whose `owner` is the converting user, and appends a `CREATED` `HookChange` (FR-042; data-model.md: `Hook.secret`, `Hook.owner`, `Hook.preset`, `HookChange.kind`). Depends on T034.
- [X] T074 [US11] In `core/src/main/resources/hudson/model/AbstractProject/config.jelly`, add the banner that offers **Convert to webhook** when the job uses the remote-trigger token (FR-042; US11 acceptance 1)
- [X] T075 [US11] Read `core/src/main/java/hudson/model/BuildAuthorizationToken.java` and confirm the remote-trigger `/build?token=` path is unchanged by this feature. Make no code change unless the feature requires one (FR-042; spec Assumptions "removing Trigger builds remotely" is out of scope). Depends on T073.

**Checkpoint**: User Story 11 works independently. Walk quickstart Scenario L.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Command line, machine-readable API, administration, help, translations and the checks that apply across all stories

- [X] T076 [P] Implement `CLI/ListWebhooksCommand.java` (`list-webhooks JOB`, Item/Read). Output hook ID, name, preset, enabled, events and owner. No secret (FR-037; contracts/cli-and-api.md)
- [X] T077 [P] Implement `CLI/CreateWebhookCommand.java` (`create-webhook JOB NAME PRESET` with `--events`, `--ref-pattern`, `--callback-url`, `--map PARAM=PATH`, `--also-start JOB`; Item/Configure). Print the hook ID, URL and secret once to stdout and never log the secret (FR-037; contracts/cli-and-api.md)
- [X] T078 [P] Implement `CLI/DeleteWebhookCommand.java` (`delete-webhook JOB HOOK_ID`, Item/Configure). Removing the hook also removes its delivery history (FR-037; contracts/cli-and-api.md)
- [X] T079 [P] Implement `CLI/RedeliverWebhookCommand.java` (`redeliver-webhook JOB HOOK_ID DELIVERY_ID`, Item/Read and Item/Build). Print the new delivery ID and the builds it started (FR-035, FR-037; contracts/cli-and-api.md)
- [X] T080 [P] Add `@Exported` to the hook and delivery beans and the `api/json` views in `JAVA/WebhookJobAction.java`: hooks without the secret at `{job}/webhooks/api/json`, deliveries at `{job}/webhooks/hook/{hookId}/deliveries/api/json`, and one delivery at `.../deliveries/{deliveryId}/api/json`. Support `full=true` for raw content (FR-038; contracts/cli-and-api.md; data-model.md: `Hook.secret`)
- [X] T081 [P] Implement `JAVA/WebhookStatistics.java` with in-memory counters per outcome and per minute, delivery-to-build-start time, dispatcher queue depth and callback success rate (FR-044; research §13)
- [X] T082 [P] Create `RES/WebhookTriggerConfiguration/config.jelly` (workers, history size, callback timeout, feature switch, FR-040, FR-041) and `RES/WebhookTriggerConfiguration/stats.jelly` (FR-044)
- [X] T083 Enforce the instance-wide switch (FR-041): hide the Webhooks link and return `404` for hook URLs while the feature is off. Edit `JAVA/WebhookJobAction.java` and `JAVA/WebhookEndpoint.java` (spec Edge Cases: feature off; quickstart Scenario M)
- [X] T084 [P] Create the help pages `RES/WebhookJobAction/help-*.html`, covering the path syntax (FR-020), the event and ref fields, and a ready-to-run signed `curl` example on each Generic hook page, which is documentation only (spec Assumptions, open question 1)
- [X] T085 [P] Update `core/src/main/resources/hudson/model/AbstractProject/help-authToken.html` to point to Webhooks (FR-043)
- [ ] T086 [P] Add the translated message bundles under `RES/` following the existing locale files in the repository (FR-044 and the UI strings in every view)
- [X] T087 Verify that `WebhookJobProperty` keeps the secret as an encrypted `hudson.util.Secret` in `config.xml`, and that configuration export and Job DSL / Configuration-as-Code do not write the secret in plain text (FR-039, FR-033; data-model.md: `Hook.secret`). Verified by code reading only (research §24): `Hook.secret` is a `Secret` field, and `Secret.ConverterImpl` writes `getEncryptedValue()`. `Hook` has no `toString()`, and `secret` has no `@Exported` getter. Job DSL and Configuration-as-Code are plugins outside core and were not run
- [ ] T088 Audit for secret leaks (FR-033): grep the controller log, `$JENKINS_HOME` and the API output for the secret value after running quickstart Scenarios A and D, and fix any match (quickstart §5 checklist). Static audit done (research §24): no leak found, no code change. The runtime grep after Scenarios A and D is still to run, because no interactive Jenkins was available. Leave unchecked until it is run
- [X] T089 Record the "started by" integration point in `specs/001-inbound-webhook-triggers/plan.md` Open items (plan open item 5): `WebhookCause` is the consumed type. The Pipeline Graph View change belongs to the Pipeline UX team and is not implemented here. Depends on T027.
- [X] T090 Amend `specs/001-inbound-webhook-triggers/spec.md` FR-031 and the Assumptions so that the outcome set includes `unauthorized` and `error`, as plan open item 4 and data-model.md require
- [X] T091 Run the repository checks named in plan.md Constitution Check: `mvn spotless:apply`, the spotbugs and checkstyle passes, the enforcer, and `update-since-todo.py` for `@since 2.591` on all new public API. Requires a JDK and Maven, which this environment lacks (quickstart §1). Done: `mvn -pl core -am verify` passes (spotless check, checkstyle 0 violations, spotbugs 0 bugs, enforcer). Spotbugs first reported 12 findings, fixed in CallbackNotifier, DeliveryStore and WebhookJobAction. `update-since-todo.py` finds no `@since TODO` in the webhook package. Every new public type carries `@since 2.591`, except the two `@Restricted(NoExternalUse)` internals (`CallbackNotifier`, `DeliveryStore`), which need none
- [X] T092 Run the automated checks in quickstart §3 for any test classes added, once a JDK and Maven are available. This task list adds no test classes (see Notes). Done: unit tests `JsonPathTest`, `ParameterResolverTest`, `GitHubPresetTest`, `GitLabPresetTest`, `BitbucketCloudPresetTest`, `GenericPresetTest` (96 tests, pass); JenkinsRule tests `WebhookEndToEndTest` and `WebhookDuplicateTest` in the `test` module (5 tests, pass)
- [ ] T093 Walk the quickstart manual scenarios A to N in order, including the restart scenario K (FR-036) and the administration scenario M. Scenario O (load, SC-007) is a manual benchmark and is not part of the default run. Record any failure against the matching user story. Not marked done. Automated: A (API level), B (mapping, truncation, not-mapped), D (403 and REJECTED only), E, I (resolver level) and the Webhooks page and JSON view. Code reading only, not run: C, D (404, disabled, 413), F, G, H, J, K, L, M, N (CLI). The UI steps of A, B and F are not run
- [ ] T094 Documentation follow-up (quickstart §6): link the Jenkins handbook page on remote triggers to Webhooks (FR-043). This is outside the code and is listed as a release item. Note: left unchecked. The handbook is not in this repository, so there is no link text to change here. The in-repo help `war/src/main/webapp/help/project-config/triggerRemotely.html` already points to Webhooks (T085). The handbook link is an external release item and must not be invented

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Stories (Phases 3 to 13)**: Each depends on Foundational. Priority order is P1 (US1, US2, US7, US9, US10), then P2 (US3, US4, US5, US6, US8), then P3 (US11). Stories can run in parallel once Foundational is done.
- **Polish (Phase 14)**: Depends on the stories it documents. T076 to T082 can start once their story's services exist.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories. This is the MVP.
- **US2 (P1)**: After Foundational. Extends the US1 dispatch path (T039 uses T033).
- **US7 (P1)**: After Foundational. Uses the US1 endpoint (T029) and the US2 parameters (T043 shows `Delivery.parameters`).
- **US9 (P1)**: After US1 (extends the endpoint T029).
- **US10 (P1)**: After US1 (extends the endpoint T029 and the dispatcher T031).
- **US3 (P2)**: After US2 (uses the resolved parameters, T039).
- **US4 (P2)**: After US1 (builds on the hook page T034 and the dispatcher T033).
- **US5 (P2)**: After US1 (needs the build-start path T033 and the run listeners).
- **US6 (P2)**: After US2 (extends the parameter resolver T037 and T038).
- **US8 (P2)**: After US7 (the Deliveries tab T042) and US1 (dispatch T033).
- **US11 (P3)**: After US1 (uses the hook page T034).

### Within Each Story

- Entities before services; services before endpoints; endpoints before UI.
- Jelly views come after the Java action they render.
- Each story ends with a checkpoint that walks its quickstart scenario.

### Parallel Opportunities

- Setup: T002 and T003 together.
- Foundational: T006, T007, T008, T010, T011, T012, T014, T016, T018, T005 and T004 can run together where their files differ. T019 to T022 run together after T018.
- Story phases can run in parallel by different developers once Foundational is done. Within a story, only tasks marked [P] or in different files run together.
- Polish: T076 to T082, T084 to T086 are independent and can run together.

---

## Parallel Example: User Story 1

```bash
# Entities and queue plumbing in different files, once T009 is done:
Task: "T025 Implement WebhookOwnerAction in JAVA/WebhookOwnerAction.java"
Task: "T027 Implement WebhookCause in JAVA/WebhookCause.java"

# UI and the endpoint in different files, once T034 is done:
Task: "T036 Create RES/WebhookJobAction/index.jelly and hook.jelly"
Task: "T030 Implement WebhookCrumbExclusion in JAVA/WebhookCrumbExclusion.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: walk quickstart Scenario A and the US1 acceptance scenarios
5. Demo the GitHub `push` to build path

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 (MVP): hooks, receiving, filtering, owner-run builds
3. US2 and US7 (P1): parameter mapping and the Deliveries tab, so developers can debug
4. US9 and US10 (P1): duplicate protection and fast acknowledgement, the main safety guarantees for deployment triggers
5. P2 stories in order (US3, US4, US5, US6, US8), each adding one capability on top of the P1 base
6. US11 (P3) migration, then Polish

### Parallel Team Strategy

After Foundational:

- Developer A: US1, then US9 and US10 (the endpoint)
- Developer B: US2, then US6 and US3 (parameters and also-start)
- Developer C: US7 and US8 (Deliveries tab and redelivery), then US5 (callbacks)

---

## Notes

- **[P]** means different files and no dependency on an incomplete task. Same-file tasks are sequential even when they are not marked.
- **[Story]** maps each task to its user story for traceability.
- **Tests**: spec.md does not request tests or a TDD approach, so this list generates no test-writing tasks. The plan's test class layout and the quickstart test commands (T092) are kept as the follow-up. If the team wants the test classes from plan.md Project Structure, add them as a separate task list.
- **Build environment**: this environment has no JDK or Maven, so none of the Java tasks can be compiled or run here (plan Technical Context; research §15). Tasks that depend on the build (T091, T092) need a machine that has them.
- **Field citations**: each constrained field from data-model.md is cited by `Entity.field` in at least one implementing task (Hook, ParameterMapping, HookChange, Delivery, DeliveryOutcome, DerivedParameter, BuildRef, CallbackResult).
- **Commit after each task or logical group**, as the project's conventions require.
