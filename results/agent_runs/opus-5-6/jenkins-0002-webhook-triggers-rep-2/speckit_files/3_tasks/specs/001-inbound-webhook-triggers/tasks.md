---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Test Strategy requires them, and SC-004 to SC-007 are defined in terms of test results. Within each phase, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to
- `R1` to `R20` are sections of [research.md](./research.md)
- `` data-model.md `Entity.field` `` cites the canonical rule for a field in [data-model.md](./data-model.md). The rule is not repeated in the task

## Conventions for every task

- New Java types are `@Restricted(NoExternalUse.class)`, carry the MIT license header, and add no runtime dependency.
- User-visible text goes in `core/src/main/resources/jenkins/webhooks/**/Messages.properties` or per-view `.properties` files.
- Jelly files start with `<?jelly escape-by-default='true'?>` and contain no inline scripts.
- State-changing web methods use `@RequirePOST` or `@POST` and call `WebhookPermissions`. No other class implements a permission rule.
- Core unit tests are in `core/src/test/java/jenkins/webhooks/`. Tests that need a running Jenkins are in `test/src/test/java/jenkins/webhooks/`.

---

## Phase 1: Setup

**Purpose**: Give the feature a place in the existing build

- [ ] T001 [P] Create `core/src/main/resources/jenkins/webhooks/Messages.properties` with the feature's display names, and the icon `war/src/main/resources/images/symbols/webhook.svg` in the style of its neighbours
- [ ] T002 [P] Add the entry `pages/project/webhooks` to `webpack.config.js` with an initial `src/main/js/pages/project/webhooks.js`; add `src/main/scss/pages/_webhooks.scss` and its `@use` line in `src/main/scss/pages/_index.scss`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hook model, permission rules on every route, settings, and durable storage

**⚠️ CRITICAL**: No user story can start before this phase is complete. The submission check (T016) belongs here because without it a hook could be reassigned to an administrator through `config.xml`.

### Tests

- [ ] T003 [P] Unit tests for hook validation, ID and secret generation in `core/src/test/java/jenkins/webhooks/WebhookTest.java`: every limit in the Webhook and ParameterMapping tables of data-model.md, at and just beyond the boundary
- [ ] T004 [P] Unit tests for the JSON reader in `core/src/test/java/jenkins/webhooks/payload/JsonReaderTest.java`: strict RFC 8259 syntax, the 100-level limit, exact number text, strings such as `null` and `[x]`, and source offsets with multi-byte characters
- [ ] T005 [P] Unit tests for storage in `core/src/test/java/jenkins/webhooks/delivery/DeliveryStoreTest.java`: atomic writes, encrypted body and query on disk, removal of directories without `delivery.xml`, pruning that spares unfinished deliveries, header redaction before writing
- [ ] T006 [P] Integration tests for `config.xml` routes in `test/src/test/java/jenkins/webhooks/WebhookSubmissionTest.java`: every row of both rule tables in contracts/job-configuration.md, for update, create, copy and reload from disk; check that a refused submission leaves the job unchanged in memory and on disk, that an unchanged submission round-trips exactly, and that the rules hold with the feature switched off

### Implementation

- [ ] T007 [P] Create `core/src/main/java/jenkins/webhooks/WebhookPreset.java` with the four presets and, for each, the authentication header, event header, delivery-ID headers in order, offered events and default event, from contracts/delivery-endpoint.md and contracts/web-api-and-cli.md
- [ ] T008 [P] Create `core/src/main/java/jenkins/webhooks/ParameterMapping.java`, validating data-model.md `ParameterMapping.parameter` and data-model.md `ParameterMapping.path`
- [ ] T009 Create the immutable `core/src/main/java/jenkins/webhooks/Webhook.java` with validation and the ID and secret generators of R4 (depends on T007, T008). Fields: data-model.md `Webhook.id`, data-model.md `Webhook.name`, data-model.md `Webhook.preset`, data-model.md `Webhook.secret`, data-model.md `Webhook.events`, data-model.md `Webhook.refPattern`, data-model.md `Webhook.mappings`, data-model.md `Webhook.alsoStart`, data-model.md `Webhook.callbackUrl`, data-model.md `Webhook.allowedCallbackHosts`, data-model.md `Webhook.enabled`, data-model.md `Webhook.ownerId`, data-model.md `Webhook.createdBy`, data-model.md `Webhook.createdAt`, data-model.md `Webhook.editedBy`, data-model.md `Webhook.editedAt`. Covers FR-002, FR-009
- [ ] T010 [P] Create `core/src/main/java/jenkins/webhooks/WebhookSettings.java` with `core/src/main/resources/jenkins/webhooks/WebhookSettings/config.jelly` and help files (FR-050, R19). Setters refuse values outside data-model.md `Webhook settings.Processing workers`, data-model.md `Webhook settings.History size per hook`, data-model.md `Webhook settings.Callback timeout (seconds)` and data-model.md `Webhook settings.Approved private callback hosts`. Also expose the system properties `jenkins.webhooks.enabled` and `jenkins.webhooks.backlog`
- [ ] T011 [P] Create `core/src/main/java/jenkins/webhooks/delivery/ChangeLog.java`, an append-only `changes.log` per hook with the fields and actions in data-model.md "Hook change entry"; field names only, never values
- [ ] T012 [P] Create `core/src/main/java/jenkins/webhooks/payload/JsonReader.java` per R8
- [ ] T013 Create `core/src/main/java/jenkins/webhooks/WebhookPermissions.java`, the only implementation of the "Permission rules" table in data-model.md (FR-003, FR-004, FR-005, FR-006): create, edit, enable, disable, delete, take ownership, secret, parameter URL, redeliver. Refusals use the neutral wording for jobs the user cannot see. Handle `SYSTEM`, anonymous users and disabled security per R3 and R11 (depends on T009)
- [ ] T014 Create `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java` (R2) with eligibility rules, the 20-hook limit, `reconfigure` returning the existing instance and no data binding (depends on T009). Covers FR-001, FR-049
- [ ] T015 Create `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`: constant-time lookup from hook ID to job and current hook, loading at startup, resolution of duplicate IDs per R4, listeners for rename, move and delete, and removal of `<job root>/webhooks/<hook-id>/` when a hook is deleted (FR-046) (depends on T014)
- [ ] T016 Create `core/src/main/java/jenkins/webhooks/WebhookSubmissionCheck.java` and call it in `core/src/main/java/hudson/model/AbstractItem.java` `updateByXml`, between the transform and the unmarshal over `this`. It parses into a detached object and throws `AccessDeniedException` or a validation error before the live job changes (R3, first layer) (depends on T013, T015). Covers FR-007
- [ ] T017 Implement `setOwner` in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java` as the second layer of R3: correct ID, owner and audit fields, disable changed hooks that violate the rules, give copied hooks a new ID, secret and owner and disable them (FR-011), save the result, and write the change-log entries (depends on T011, T016)
- [ ] T018 [P] Create `core/src/main/java/jenkins/webhooks/delivery/TargetRecord.java` with the state machine in data-model.md "TargetRecord": data-model.md `TargetRecord.job`, data-model.md `TargetRecord.state`, data-model.md `TargetRecord.queueItemId`, data-model.md `TargetRecord.buildNumber`, data-model.md `TargetRecord.result`, data-model.md `TargetRecord.url`, data-model.md `TargetRecord.reason`
- [ ] T019 [P] Create `core/src/main/java/jenkins/webhooks/delivery/CallbackOutcome.java`: data-model.md `CallbackOutcome.state`, data-model.md `CallbackOutcome.destination`, data-model.md `CallbackOutcome.suppliedByDelivery`, data-model.md `CallbackOutcome.attempts`, data-model.md `CallbackOutcome.nextAttemptAt`, data-model.md `CallbackOutcome.status`, data-model.md `CallbackOutcome.latencyMs`, data-model.md `CallbackOutcome.responseStart`, data-model.md `CallbackOutcome.reason`
- [ ] T020 Create `core/src/main/java/jenkins/webhooks/delivery/Delivery.java` with the outcome states in data-model.md "Outcome states" (depends on T018, T019). Fields: data-model.md `Delivery.key`, data-model.md `Delivery.deliveryId`, data-model.md `Delivery.idGenerated`, data-model.md `Delivery.receivedAt`, data-model.md `Delivery.sourceIp`, data-model.md `Delivery.headers`, data-model.md `Delivery.query`, data-model.md `Delivery.body`, data-model.md `Delivery.event`, data-model.md `Delivery.ref`, data-model.md `Delivery.outcome`, data-model.md `Delivery.reason`, data-model.md `Delivery.parameters`, data-model.md `Delivery.sensitiveSources`, data-model.md `Delivery.targets`, data-model.md `Delivery.callback`, data-model.md `Delivery.originalKey`, data-model.md `Delivery.requestedBy`, data-model.md `Delivery.requesterTargets`
- [ ] T021 [P] Create `core/src/main/java/jenkins/webhooks/delivery/Redaction.java` with redaction before storage: the headers in FR-041 for every preset, `jenkins_signature`, and any header or query value equal to the hook's secret (R17). Covers FR-010, FR-041
- [ ] T022 Create `core/src/main/java/jenkins/webhooks/delivery/DeliveryStore.java` per R14 and data-model.md "Files": sortable keys that never contain sender input, body written first, fsync and atomic move, encryption with a `CryptoConfidentialKey`, listing, state updates, pruning to the configured history size (depends on T010, T020, T021)

**Checkpoint**: Hooks can be stored, copied, submitted and protected. Nothing is received yet.

---

## Phase 3: User Story 1 - Start a build from a provider event (Priority: P1) 🎯 MVP

**Goal**: A job owner creates a hook, and an authenticated provider event starts a build as the hook owner.

**Independent Test**: Create one hook per preset and send a correctly signed sample event to each; a build starts. Send the same event with a wrong secret; the answer is `403` and nothing starts.

### Tests for User Story 1

- [ ] T023 [P] [US1] Unit tests in `core/src/test/java/jenkins/webhooks/receive/SignatureVerifierTest.java`: published GitHub and Bitbucket vectors, GitLab token, one altered byte, SHA-1 header, another preset's header, repeated header, empty secret
- [ ] T024 [P] [US1] Create the shared helper `test/src/test/java/jenkins/webhooks/WebhookTestSupport.java` (create a hook, sign, send, wait for an outcome) and recorded sample payloads for every offered event in `test/src/test/resources/jenkins/webhooks/payloads/`. Where no recorded payload is available, build it from provider documentation and say so in a `README.txt` beside it
- [ ] T025 [US1] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookFilterTest.java`: every row of the response table in contracts/delivery-endpoint.md, both URL forms, form-encoded GitHub body, an invalid `Authorization` header and session cookie being ignored, no crumb needed here but still needed elsewhere, other paths unaffected (depends on T024)
- [ ] T026 [US1] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookBuildTest.java`: acceptance scenarios 1 to 6, cause text, builds running as the owner despite another configured authenticator, no merging with items of another identity, owner missing, disabled or without Item/Build, and hooks without an owner (depends on T024)

### Implementation for User Story 1

- [ ] T027 [P] [US1] Create `core/src/main/java/jenkins/webhooks/receive/SignatureVerifier.java` per R5 (FR-013, FR-014)
- [ ] T028 [P] [US1] Create `core/src/main/java/jenkins/webhooks/receive/DeliveryIds.java`: choose the ID by the header order in contracts/delivery-endpoint.md (for GitLab this follows R7, not the literal FR-019), validate it against data-model.md `Delivery.deliveryId`, generate a UUID if absent and set data-model.md `Delivery.idGenerated`
- [ ] T029 [P] [US1] Create `core/src/main/java/jenkins/webhooks/delivery/RejectedLog.java` with the content and limit in data-model.md "Rejected call" and the 5-second flush of R14 (FR-039)
- [ ] T030 [P] [US1] Create `core/src/main/java/jenkins/webhooks/payload/EventInfo.java` that determines the event type (FR-018), recognises `ping`, and unwraps GitHub's `payload=` form body
- [ ] T031 [P] [US1] Create `core/src/main/java/jenkins/webhooks/process/WebhookCause.java` with `core/src/main/resources/jenkins/webhooks/process/WebhookCause/description.jelly`: the FR-027 text with escaped values, including the requester of a redelivery
- [ ] T032 [P] [US1] Create `core/src/main/java/jenkins/webhooks/process/WebhookBuildAction.java` recording hook, delivery and owner, with the merging rules of R12
- [ ] T033 [US1] Create `core/src/main/java/jenkins/webhooks/process/WebhookQueueItemAuthenticator.java` per R12: provider ordinal above 100, sub-tasks covered, `ANONYMOUS` when the owner cannot be impersonated (depends on T032). Covers FR-026
- [ ] T034 [US1] Create `core/src/main/java/jenkins/webhooks/process/BuildStarter.java` for the hook's own job: owner and permission check, job state, quiet period (R11), save `STARTING` with fsync, call `Queue.schedule2`, save the queue item ID; no I/O under the `Queue` lock (depends on T031, T032)
- [ ] T035 [US1] Create `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`: bounded backlog with reservation, resizable worker pool, orderly shutdown, hook reload before processing, event filter, a recorded reason for every outcome that starts nothing (depends on T030, T034)
- [ ] T036 [US1] Create `core/src/main/java/jenkins/webhooks/receive/WebhookFilter.java` with steps 1 to 8 and 10 of "Receiving a delivery" in plan.md, and register it in `core/src/main/resources/META-INF/web-fragment.xml` between `uncaught-exception-filter` and `authentication-filter`. Until T081, answer `403` to any non-empty query on a hook that is not GitLab (depends on T027, T028, T029, T035). Covers FR-012, FR-017
- [ ] T037 [US1] Create `core/src/main/java/jenkins/webhooks/ui/WebhooksAction.java` as a `Tab` added by a `TransientActionFactory<Job>` (R20), with `create` as in contracts/web-api-and-cli.md, and `core/src/main/resources/jenkins/webhooks/ui/WebhooksAction/index.jelly` with the hook list, the **Add webhook** dialog (name, preset, events, GitLab-supplied secret) and the FR-008 warning. Hidden when the feature is off
- [ ] T038 [US1] Create `core/src/main/java/jenkins/webhooks/ui/WebhookPage.java` and `core/src/main/resources/jenkins/webhooks/ui/WebhookPage/index.jelly`: owner first, URL, settings, the `curl` example for Generic (FR-053), the advice listed in contracts/web-api-and-cli.md, and the actions `enable`, `disable`, `delete` and `regenerateSecret` (depends on T037)
- [ ] T039 [US1] Implement the create dialog and the one-time secret with copy button in `src/main/js/pages/project/webhooks.js`, styled in `src/main/scss/pages/_webhooks.scss`; cover both in `src/test/js/webhooks.test.js`, including that the secret leaves the DOM when the dialog closes (depends on T037, T038)

**Checkpoint**: A provider event starts a build. Retries can still start a second build until User Story 4 is done, so do not release this alone.

---

## Phase 4: User Story 2 - Build exactly what was pushed (Priority: P1)

**Goal**: Hooks filter on refs and pass payload values as build parameters.

**Independent Test**: Configure mappings and a ref pattern, send matching and non-matching events, and check the build's parameters and the recorded reasons.

### Tests for User Story 2

- [ ] T040 [P] [US2] Unit tests in `core/src/test/java/jenkins/webhooks/payload/JsonPathTest.java`: supported syntax, escapes, refused syntax, missing and `null` values, objects returned as original text
- [ ] T041 [P] [US2] Unit tests in `core/src/test/java/jenkins/webhooks/payload/EventInfoTest.java` and `core/src/test/java/jenkins/webhooks/payload/RefMatcherTest.java`: every row of the preset table, deletions, Bitbucket pushes with several changes, and `*`, `**`, `?` against full and short names
- [ ] T042 [P] [US2] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookParametersTest.java`: acceptance scenarios 1 to 3, invalid choice value, file parameter, truncation at 4 KB without splitting a character, undefined parameters dropped, sensitive value encrypted on disk, GitLab query value overriding the body, `callback_url` never passed to a build

### Implementation for User Story 2

- [ ] T043 [P] [US2] Create `core/src/main/java/jenkins/webhooks/payload/JsonPath.java` for data-model.md `ParameterMapping.path`, using the syntax in contracts/delivery-endpoint.md "Mapping paths"; validate paths on save in `core/src/main/java/jenkins/webhooks/ParameterMapping.java`
- [ ] T044 [P] [US2] Create `core/src/main/java/jenkins/webhooks/payload/RefMatcher.java` per R9 for data-model.md `Webhook.refPattern`. Covers FR-021
- [ ] T045 [US2] Extend `core/src/main/java/jenkins/webhooks/payload/EventInfo.java` with refs, default mappings, deletions and Bitbucket change selection from contracts/delivery-endpoint.md. Check the fields it marks as unconfirmed against the samples from T024 (depends on T043, T044)
- [ ] T046 [US2] Extend `core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java`: ref filter with a reason naming ref and pattern, mapping, overlay of query values (first value wins), 4 KB limit with truncation flag, reserved `callback_url` (FR-015, FR-020 to FR-022, FR-024) (depends on T045)
- [ ] T047 [US2] Extend `core/src/main/java/jenkins/webhooks/process/BuildStarter.java` with parameter conversion and validation per R10 (FR-023), storing values as data-model.md `Delivery.parameters` and data-model.md `Delivery.sensitiveSources` require (depends on T046)
- [ ] T048 [US2] Add `update` to `core/src/main/java/jenkins/webhooks/ui/WebhookPage.java` with the form `core/src/main/resources/jenkins/webhooks/ui/WebhookPage/configure.jelly` and help files for events, ref pattern and mapping rows. The preset cannot be changed. Add row handling to `src/main/js/pages/project/webhooks.js`

**Checkpoint**: Builds receive the pushed revision, and unwanted events are filtered.

---

## Phase 5: User Story 3 - See why a push did or did not build (Priority: P1)

**Goal**: Anyone with Item/Read can explain every delivery, and no credential is visible.

**Independent Test**: Produce each outcome, sign in as a user with only Item/Read, and confirm each delivery is explained and no secret or sensitive value appears.

### Tests for User Story 3

- [ ] T049 [P] [US3] Unit tests for display masking in `core/src/test/java/jenkins/webhooks/delivery/RedactionTest.java`: masking by path and by equal value, raw, JSON-escaped and URL-encoded forms, the 4-character rule, and withholding of an unparsable body
- [ ] T050 [P] [US3] Integration tests in `test/src/test/java/jenkins/webhooks/DeliveryHistoryTest.java`: acceptance scenarios 1 to 5 in pages and JSON API, every outcome with a specific reason (SC-008), a parameter that becomes sensitive later, invisible jobs only counted and removed from reasons, separate rejected list, history limits

### Implementation for User Story 3

- [ ] T051 [P] [US3] Create `core/src/main/java/jenkins/webhooks/process/BuildTracker.java` per R15: follow queue items and builds, copy results into every linked delivery, record cancelled items as `NOT_BUILT`, detect when all targets are done
- [ ] T052 [P] [US3] Add masking on display to `core/src/main/java/jenkins/webhooks/delivery/Redaction.java` per R17 (FR-042)
- [ ] T053 [US3] Create `core/src/main/java/jenkins/webhooks/ui/DeliveriesPage.java` and `core/src/main/resources/jenkins/webhooks/ui/DeliveriesPage/index.jelly`, for one hook and for the whole job: the FR-038 columns, filters by hook and outcome, rejected calls listed separately (depends on T051)
- [ ] T054 [US3] Create `core/src/main/java/jenkins/webhooks/ui/DeliveryPage.java` and `core/src/main/resources/jenkins/webhooks/ui/DeliveryPage/index.jelly` with headers, query and body as escaped text next to parameters, targets and callback (FR-040, FR-043) (depends on T052, T053)
- [ ] T055 [US3] Export the deliveries JSON API from `core/src/main/java/jenkins/webhooks/ui/DeliveriesPage.java` and `core/src/main/java/jenkins/webhooks/ui/DeliveryPage.java` exactly as in contracts/web-api-and-cli.md, with details only at `depth=1` and bodies read one at a time (depends on T054)

**Checkpoint**: Every delivery can be explained by a reader without administrator help.

---

## Phase 6: User Story 4 - Retries never double-deploy (Priority: P1)

**Goal**: One delivery ID starts each target job at most once, including across simultaneous copies and restarts.

**Independent Test**: Send the same delivery sequentially, simultaneously and across a restart, and count the builds.

### Tests for User Story 4

- [ ] T056 [P] [US4] Unit tests in `core/src/test/java/jenkins/webhooks/delivery/SeenIdsTest.java`: concurrent claims, takeover after a failed store, 7-day retention with a controlled clock, rebuilding from day files and stored deliveries, a truncated last record
- [ ] T057 [P] [US4] Integration tests in `test/src/test/java/jenkins/webhooks/DuplicateDeliveryTest.java`: acceptance scenarios 1 to 3, an ID older than the visible history, and `503` not marking the ID as seen
- [ ] T058 [P] [US4] Restart tests with `RealJenkinsExtension` in `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java`: kill before processing, during `STARTING` before and after scheduling, and while a build is queued; every row of the "Restart" table in plan.md except callbacks (SC-004, SC-009)

### Implementation for User Story 4

- [ ] T059 [US4] Create `core/src/main/java/jenkins/webhooks/delivery/SeenIds.java` per R13 and data-model.md "Seen delivery ID" (FR-028, FR-029, FR-030)
- [ ] T060 [US4] Add step 9 of "Receiving a delivery" to `core/src/main/java/jenkins/webhooks/receive/WebhookFilter.java`: claim, wait for or take over from the first copy, record `duplicate`, release on failure. In `core/src/main/java/jenkins/webhooks/delivery/DeliveryStore.java`, prune a delivery only after its day file has been synced (depends on T059)
- [ ] T061 [US4] Create `core/src/main/java/jenkins/webhooks/process/DeliveryRecovery.java`, running after jobs and queue have loaded, per the "Restart" table in plan.md (FR-031). The endpoint answers `503` until it has finished (depends on T060)

**Checkpoint**: All P1 stories are complete. This is the first releasable state.

---

## Phase 7: User Story 5 - Start several jobs from one push (Priority: P2)

**Goal**: One delivery also starts the jobs in the **Also start** list.

**Independent Test**: Configure three extra jobs, send one delivery, and verify that each builds with the parameters it defines. Repeat with permissions missing for the editor and for the hook owner.

### Tests for User Story 5

- [ ] T062 [P] [US5] Integration tests in `test/src/test/java/jenkins/webhooks/AlsoStartTest.java`: acceptance scenarios 1 to 3, duplicates and the hook's own job, target deleted, disabled, invisible or renamed, a sensitive parameter on only one target, and an editor removing an entry they may not build

### Implementation for User Story 5

- [ ] T063 [US5] Extend `core/src/main/java/jenkins/webhooks/process/BuildStarter.java` to all distinct target jobs, each looked up and checked as the owner, with its own parameters and skip reason (FR-023, FR-025)
- [ ] T064 [P] [US5] Update data-model.md `Webhook.alsoStart` entries on other jobs when a target is renamed or moved, in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`, as a system change that keeps owner and enabled state
- [ ] T065 [US5] Add the **Also start** list with job-name completion to `core/src/main/resources/jenkins/webhooks/ui/WebhookPage/configure.jelly` and `core/src/main/java/jenkins/webhooks/ui/WebhookPage.java`. Invisible entries are shown only as a count, and saving keeps them

**Checkpoint**: Monorepo jobs start from one hook.

---

## Phase 8: User Story 6 - A team maintains hooks together (Priority: P2)

**Goal**: Teammates edit hooks without changing whose identity they use, and can take over when the owner is gone.

**Independent Test**: Create a hook as A, edit it as B, confirm builds still run as A, then have B take ownership.

### Tests for User Story 6

- [ ] T066 [P] [US6] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookOwnershipTest.java`: acceptance scenarios 1 to 4, take-ownership refused without Build on every target, two concurrent edits, and change entries that contain no values

### Implementation for User Story 6

- [ ] T067 [US6] Add `takeOwnership` to `core/src/main/java/jenkins/webhooks/ui/WebhookPage.java`, preceded by the FR-008 warning, setting data-model.md `Webhook.ownerId` and logging `ownership taken`
- [ ] T068 [US6] Show the change log (FR-054) and, when the owner is missing, disabled or absent, the prompt to take ownership in `core/src/main/resources/jenkins/webhooks/ui/WebhookPage/index.jelly`. Add the R11 limitation on security realms to the page help (depends on T067)

**Checkpoint**: Hooks survive a change of team members.

---

## Phase 9: User Story 7 - Redeliver after a fix (Priority: P2)

**Goal**: A user who may build the job can run a stored delivery again with the hook's current configuration.

**Independent Test**: Redeliver as a user with Item/Build, as one with only Item/Read, and for a rejected delivery.

### Tests for User Story 7

- [ ] T069 [P] [US7] Integration tests in `test/src/test/java/jenkins/webhooks/RedeliveryTest.java`: acceptance scenarios 1 to 4, current filters and mappings applied, redelivery of a redelivery, concurrent requests getting distinct IDs, `409` for a disabled hook, `503` for a full backlog, and original sensitive values reaching the build

### Implementation for User Story 7

- [ ] T070 [US7] Create `core/src/main/java/jenkins/webhooks/process/Redeliverer.java`, shared by UI, API and CLI (FR-044, FR-045): ID per data-model.md "Redelivery ID" claimed through `SeenIds`, and data-model.md `Delivery.originalKey`, data-model.md `Delivery.requestedBy` and data-model.md `Delivery.requesterTargets` recorded
- [ ] T071 [US7] Skip targets outside data-model.md `Delivery.requesterTargets` with a reason in `core/src/main/java/jenkins/webhooks/process/BuildStarter.java` (depends on T070)
- [ ] T072 [US7] Add `redeliver` to `core/src/main/java/jenkins/webhooks/ui/DeliveryPage.java` and the button, the requester and a link to the original to `core/src/main/resources/jenkins/webhooks/ui/DeliveryPage/index.jelly`. The button appears only when the action is allowed (depends on T070)

**Checkpoint**: The debugging loop closes without an empty commit.

---

## Phase 10: User Story 8 - Report the result to the caller (Priority: P2)

**Goal**: When all builds of a delivery have finished, the caller receives one result at an approved destination.

**Independent Test**: Approve a test receiver, send a delivery naming a URL on it, and check that one callback arrives after all builds finish. Repeat with unapproved destinations and redirects.

### Tests for User Story 8

- [ ] T073 [P] [US8] Unit tests in `core/src/test/java/jenkins/webhooks/callback/DestinationPolicyTest.java`: every address range in R16, IPv4 embedded in IPv6, names with one forbidden address among several, approved private hosts, and always-refused addresses that stay refused when approved
- [ ] T074 [P] [US8] Unit tests in `core/src/test/java/jenkins/webhooks/callback/CallbackHttpClientTest.java` with an injected resolver and local servers: a name that changes address after the check, redirects by status, HTTPS to HTTP, TLS hostname mismatch, credentials kept to their origin, proxy `CONNECT`, response limit, overall timeout
- [ ] T075 [P] [US8] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java`: acceptance scenarios 1 to 4, payload of contracts/result-callback.md, destination precedence without fallback, a merged build giving two callbacks, a cancelled item, no callback when nothing started, a deleted hook, and a restart while waiting

### Implementation for User Story 8

- [ ] T076 [P] [US8] Create `core/src/main/java/jenkins/webhooks/callback/DestinationPolicy.java` per R16 and "Destination rules" in contracts/result-callback.md (FR-034, FR-035), using data-model.md `Webhook.allowedCallbackHosts` and data-model.md `Webhook settings.Approved private callback hosts`
- [ ] T077 [US8] Create `core/src/main/java/jenkins/webhooks/callback/CallbackHttpClient.java` per R16, connecting only to an address that `DestinationPolicy` has checked, on every hop (FR-036) (depends on T076)
- [ ] T078 [US8] Create `core/src/main/java/jenkins/webhooks/callback/CallbackSender.java`: choose the destination (FR-033), build the payload, retry per contracts/result-callback.md, save each attempt in `CallbackOutcome`. Call it from `core/src/main/java/jenkins/webhooks/process/BuildTracker.java` when all targets are done, and resume waiting callbacks in `core/src/main/java/jenkins/webhooks/process/DeliveryRecovery.java` (depends on T077). Covers FR-032
- [ ] T079 [US8] Add the callback URL and allowed hosts to `core/src/main/resources/jenkins/webhooks/ui/WebhookPage/configure.jelly` and `core/src/main/java/jenkins/webhooks/ui/WebhookPage.java`, and the callback outcome to `core/src/main/resources/jenkins/webhooks/ui/DeliveryPage/index.jelly`. Without Item/Configure, URLs omit credentials and query (FR-037) (depends on T078)

**Checkpoint**: Portals receive results, and the controller cannot be used to reach internal addresses.

---

## Phase 11: User Story 9 - Serve several environments by URL (Priority: P2)

**Goal**: Job owners generate signed URLs that fix build parameters.

**Independent Test**: Generate two parameter URLs, call both with the same signed body, then alter a parameter and confirm it is refused.

### Tests for User Story 9

- [ ] T080 [P] [US9] Unit tests in `core/src/test/java/jenkins/webhooks/receive/QuerySignatureTest.java` and integration tests in `test/src/test/java/jenkins/webhooks/ParameterUrlTest.java`: acceptance scenarios 1 to 3, the `openssl` example of contracts/delivery-endpoint.md as a fixed vector, signature missing, repeated or not last, body and query signatures not interchangeable, form fields not treated as query, URLs invalid after secret regeneration

### Implementation for User Story 9

- [ ] T081 [US9] Create `core/src/main/java/jenkins/webhooks/receive/QuerySignature.java` per R6, and use it in `core/src/main/java/jenkins/webhooks/receive/WebhookFilter.java` in place of the temporary refusal from T036. Include the refusal of bodies that start with the signing prefix (FR-016)
- [ ] T082 [US9] Add `parameterUrl` to `core/src/main/java/jenkins/webhooks/ui/WebhookPage.java`, and the URL generator, format description and regeneration warning to `core/src/main/resources/jenkins/webhooks/ui/WebhookPage/index.jelly` and `src/main/js/pages/project/webhooks.js`, with cases in `src/test/js/webhooks.test.js` (depends on T081)

**Checkpoint**: All P2 stories are complete.

---

## Phase 12: User Story 10 - Convert a remote-trigger job (Priority: P3)

**Goal**: Owners of jobs with "Trigger builds remotely" move to a hook in one step, without breaking current callers.

**Independent Test**: Convert a job, call the new hook, and confirm that the old trigger works until it is explicitly removed.

### Tests for User Story 10

- [ ] T083 [P] [US10] Integration tests in `test/src/test/java/jenkins/webhooks/RemoteTriggerConversionTest.java`: acceptance scenarios 1 and 2, banner visible only to users who may create a hook, removal changing nothing but the token, and the old token never reused as secret

### Implementation for User Story 10

- [ ] T084 [US10] Create `core/src/main/java/jenkins/webhooks/ui/RemoteTriggerConversion.java` per R18 and expose `convertRemoteTrigger` and `removeRemoteTrigger` from `core/src/main/java/jenkins/webhooks/ui/WebhooksAction.java` (FR-052)
- [ ] T085 [US10] Add the banner `core/src/main/resources/jenkins/webhooks/ui/WebhooksAction/jobMain.jelly`, the same notice with signing instructions in `core/src/main/resources/jenkins/webhooks/ui/WebhooksAction/index.jelly`, and the dialog in `src/main/js/pages/project/webhooks.js` (depends on T084)
- [ ] T086 [P] [US10] Point to Webhooks in `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and `war/src/main/webapp/help/project-config/triggerRemotely.html` (FR-053)

**Checkpoint**: Existing users have a migration path.

---

## Phase 13: User Story 11 - Manage hooks by CLI, API and configuration (Priority: P3)

**Goal**: Everything in the UI can be scripted with the same permissions and redaction.

**Independent Test**: Perform every operation by CLI and API, compare permissions and redaction with the UI, and round-trip a job's configuration unchanged.

### Tests for User Story 11

- [ ] T087 [P] [US11] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookCommandsTest.java`: each command's output, exit codes, default events, secret printed once, and the `--hook` ambiguity
- [ ] T088 [P] [US11] Integration tests in `test/src/test/java/jenkins/webhooks/WebhookApiTest.java`: the hooks JSON for readers and configurers, no secrets, invisible jobs only counted, no hook data in `job/<name>/api/json`, crumb required for changes; and acceptance scenarios 3 and 4 through the CLI `get-job`, `update-job` and `copy-job`

### Implementation for User Story 11

- [ ] T089 [P] [US11] Export `webhooks/api/json` from `core/src/main/java/jenkins/webhooks/ui/WebhooksAction.java` as in contracts/web-api-and-cli.md (FR-048)
- [ ] T090 [P] [US11] Create `core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java`
- [ ] T091 [P] [US11] Create `core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java`, which also prints the FR-008 warning to standard error
- [ ] T092 [P] [US11] Create `core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java`
- [ ] T093 [P] [US11] Create `core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java` using `Redeliverer` from T070
- [ ] T094 [US11] Add descriptions and messages of all four commands to `core/src/main/resources/jenkins/webhooks/cli/Messages.properties` (depends on T090, T091, T092, T093). Covers FR-047

**Checkpoint**: All user stories are complete.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Observability and checks that need every route to exist

- [ ] T095 [P] Integration tests for metrics, settings and the feature switch in `test/src/test/java/jenkins/webhooks/WebhookAdministrationTest.java`: access with Overall/SystemRead, out-of-range settings refused in the UI and by setters, and with `jenkins.webhooks.enabled=false` the endpoint answering `404`, pages hidden, processing stopped and hooks preserved (FR-050, FR-051)
- [ ] T096 Create `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` (FR-055, R19) and record from `WebhookFilter`, `DeliveryProcessor`, `BuildTracker` and `CallbackSender`
- [ ] T097 Create `core/src/main/java/jenkins/webhooks/WebhooksManagementLink.java` and `core/src/main/resources/jenkins/webhooks/WebhooksManagementLink/index.jelly` with the JSON API at `manage/webhooks/api/json` (depends on T096)
- [ ] T098 [P] Permission matrix in `test/src/test/java/jenkins/webhooks/WebhookPermissionMatrixTest.java`: every action in the "Permission rules" table of data-model.md through UI, CLI, API and `config.xml` (SC-005)
- [ ] T099 [P] Secret-leak sweep in `test/src/test/java/jenkins/webhooks/WebhookSecretLeakTest.java`: known secret, credential-header and password values searched for in all pages, APIs, CLI output, logs, change entries and files under `JENKINS_HOME` (SC-007)
- [ ] T100 [P] Tampering test in `test/src/test/java/jenkins/webhooks/WebhookTamperingTest.java`: alter each part of the body and query of signed deliveries for every preset with a signature (SC-006)
- [ ] T101 Run the automated commands in `specs/001-inbound-webhook-triggers/quickstart.md`, plus `yarn lint` and the Checkstyle and SpotBugs checks of the `core` and `test` modules, and fix what they report
- [ ] T102 Run scenarios 1 to 16 and the load check in `specs/001-inbound-webhook-triggers/quickstart.md`, and report the measured SC-002 and SC-010 values (depends on T101)
- [ ] T103 Run the provider check in `specs/001-inbound-webhook-triggers/quickstart.md` against one real repository per provider. This needs provider accounts and a reachable controller; if they are not available, leave the task open and report it (depends on T102)

---

## Dependencies & Execution Order

### Phase order

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─▶ US4 ─▶ first release
                                                 │
                         ┌───────┬───────┬───────┼───────┐
                         ▼       ▼       ▼       ▼       ▼
                        US5     US6     US7     US8     US9
                                         │
                       US10 (after US1)  └─▶ US11 ─▶ Polish (after all)
```

### Story dependencies

| Story | Needs | Because |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Extends the processor and build starter |
| US3 (P1) | US1; US2 for masking | Shows stored deliveries and mapped values |
| US4 (P1) | US1; T051 of US3 | Recovery links builds through `BuildTracker` |
| US5 (P2) | US2 | Uses parameters and the configure form |
| US6 (P2) | US2 | Uses the configure form |
| US7 (P2) | US3, US4 | Uses the delivery page and claims IDs |
| US8 (P2) | US2, US3, US4 | Uses `callback_url`, `BuildTracker` and recovery |
| US9 (P2) | US2 | Uses the query overlay |
| US10 (P3) | US1 | Creates a Generic hook |
| US11 (P3) | US1; US7 for T093 | Shares creation and redelivery |

Within a story: tests, then model and helper classes, then services, then pages.

### Shared files

Different stories change these files, so do not edit them at the same time:

- `BuildStarter.java`: US1, US2, US5, US7
- `WebhookFilter.java`: US1, US4, US9
- `WebhookPage.java` and its Jelly views: US1, US2, US5, US6, US8, US9
- `DeliveryPage` views: US3, US7, US8
- `WebhooksAction` and its views: US1, US10, US11
- `src/main/js/pages/project/webhooks.js`: US1, US2, US9, US10

---

## Parallel Examples

| Phase | Can run together |
|---|---|
| Setup | T001, T002 |
| Foundational | T003 to T006; then T007, T008, T010, T011, T012, T018, T019, T021 |
| US1 | T023, T024; then T027 to T032 |
| US2 | T040, T041, T042; then T043, T044 |
| US3 | T049, T050; then T051, T052 |
| US4 | T056, T057, T058 |
| US5 | T063, T064 |
| US8 | T073, T074, T075, T076 |
| US10 | T084, T086 |
| US11 | T087, T088; then T089 to T093 |
| Polish | T095, T098, T099, T100 |

US6, US7 and US9 are mostly sequential. After US4, US5 to US9 can be developed in parallel if edits to the shared files are coordinated.

Example for User Story 1:

```text
Task: "Create SignatureVerifier.java per R5"
Task: "Create DeliveryIds.java"
Task: "Create RejectedLog.java"
Task: "Create EventInfo.java"
Task: "Create WebhookCause.java"
Task: "Create WebhookBuildAction.java"
```

---

## Implementation Strategy

### MVP

1. Complete Setup, Foundational and User Story 1.
2. Stop and validate with the independent test of User Story 1.

This is enough for a demonstration. The first **release** needs all P1 stories (US1 to US4), because before US4 a provider retry can deploy twice and an acknowledged delivery can be lost in a restart.

### Incremental delivery

1. **P1** (US1 to US4): safe provider-driven builds with history.
2. **P2** (US5 to US9): in any order. Each can ship separately.
3. **P3** (US10, US11), then Polish. Run T098 and T099 for the routes that exist before *every* release, not only at the end.

---

## Decisions Made While Generating Tasks

- **Tests are included**, for the reason given at the top.
- **Query strings are refused before US9.** T036 answers `403` to a query on hooks other than GitLab, so an unsigned query is never accepted in an intermediate state.
- **`Redeliverer` is an additional class** not named in plan.md. It lets UI, API and CLI share one implementation.
- **The deliveries JSON API is in US3**, not US11, because US3 scenario 3 covers the API.
- **The GitLab delivery-ID order follows plan.md and R7**, which deliberately differ from FR-019. This is still a point for a person to confirm.
- **SC-001, SC-003, SC-011 and SC-012 have no task.** They are measured with users or after release.
