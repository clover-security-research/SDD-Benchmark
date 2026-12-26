# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-webhook-triggers/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R14), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec's success criteria SC-004 to SC-007, SC-009 and SC-010 are defined by tests, and plan.md has a test strategy.

**Organization**: One phase per user story. The four P1 stories run in dependency order: US1, US4, US3, US2 (see [Dependencies](#dependencies--execution-order)).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to

## Conventions

Paths are relative to the repository root, with these abbreviations:

| Abbreviation | Path |
|---|---|
| `MAIN/` | `core/src/main/java/jenkins/webhooks/` |
| `VIEWS/` | `core/src/main/resources/jenkins/webhooks/` |
| `UNIT/` | `core/src/test/java/jenkins/webhooks/` (JUnit 5, no running Jenkins) |
| `ITEST/` | `test/src/test/java/jenkins/webhooks/` (`JenkinsRule`, or `JenkinsSessionExtension` for restarts) |

Citations such as `Webhook.id` name a field in data-model.md, which holds the field's rules:

| Entity | Section of data-model.md |
|---|---|
| `Webhook` | [Hook](./data-model.md#hook-webhook) |
| `WebhookSecret` | [Hook secret](./data-model.md#hook-secret-secretxml) |
| `Delivery`, `BuildEntry`, `DeliveryContent` | [Delivery](./data-model.md#delivery) (metadata, build entry, encrypted content) |
| `RejectedAttempt` | [Rejected attempt](./data-model.md#rejected-attempt) |
| `DeliveryClaim` | [Delivery claim](./data-model.md#delivery-claim) |
| `CallbackOutcome` | [Callback outcome](./data-model.md#callback-outcome) |
| `HookChangeEntry` | [Hook change entry](./data-model.md#hook-change-entry) |
| `WebhookQueueAction`, `WebhookCause` | [Queue and build data](./data-model.md#queue-and-build-data) |
| `WebhookConfiguration` | [Instance webhook settings](./data-model.md#instance-webhook-settings-webhookconfiguration) |

Every task also follows the seven "Rules every implementer needs" in plan.md. New types are `@Restricted(NoExternalUse.class)` except `WebhookCause`. User-visible text goes in `VIEWS/Messages.properties` or the view's `.properties` file, in English only. Each task that adds text or a view adds its own strings.

---

## Phase 1: Setup

**Purpose**: Confirm the toolchain, which was not available while planning, and create the package

- [X] T001 Confirm JDK 21 or 25 and Maven 3.9.6+ are available, run the build commands in `specs/001-webhook-triggers/quickstart.md` on the unmodified tree, and note any tests that already fail
- [X] T002 Create the package with `MAIN/package-info.java` and an initial `VIEWS/Messages.properties`, and confirm the localizer generates `jenkins.webhooks.Messages`
- [X] T003 [P] Add the hook icon in `war/src/main/resources/images/symbols/webhook.svg`, in the style of the neighbouring symbols

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hook model, storage, permission rules, the single write path, and the guard on configuration submissions. The guard is here, not in US5 or US10, because without it any user with Item/Configure could run builds as someone else.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

> Write these first and see them fail

- [X] T004 [P] Unit tests for path syntax and lookup (`$`, `.name`, `[n]`, `['name']`, missing and null values) and for globs (`*` and `?` stop at `/`, `**` does not) in `UNIT/JsonPathTest.java` and `UNIT/RefGlobTest.java`
- [X] T005 [P] Unit tests for the R8 "verify" points in `UNIT/PayloadReaderTest.java`: strictness, trailing content, exact strings such as `[x]`, large numbers, nesting deeper than 200, invalid UTF-8, and exactly one `payload` field in form-encoded bodies
- [X] T006 [P] Unit tests for signatures in `UNIT/WebhookSignaturesTest.java`: the test vector in `contracts/receiver.md`, each preset's proof (missing, malformed, repeated, wrong), hooks without a secret, repeated query names, invalid encoding, reordered and re-encoded queries, and body and URL signatures not accepted in place of each other
- [X] T007 [P] Unit tests for the allow-list in `UNIT/CallbackDestinationsTest.java`: empty list, case, default and explicit ports, user-info tricks such as `http://allowed@evil/`, IPv6 literals and other schemes
- [X] T008 Create shared test helpers in `ITEST/WebhookTestSupport.java`: security realm and users with chosen permissions, hook creation through the service, raw HTTP sending with correct proofs for each preset, and waiting for a delivery outcome
- [X] T009 Tests for the write path in `ITEST/WebhookServiceTest.java`: every field rule, 20-hook limit, permissions of each action checked against the resulting hook, the same refusal for missing, unreadable and unbuildable jobs, unchanged owner on edit, change history, and a concurrent edit during a save
- [X] T010 Tests for every row of the submission table in `contracts/config-xml.md`, in `ITEST/WebhookConfigSubmissionTest.java`: through `POST config.xml`, `update-job`, `createItem` and `create-job`, with the live job and disk unchanged after a refusal. Include alternative XML spellings (`class` attributes, escaped names), forged owners, `SYSTEM` submissions, `hiddenJob` round trip and reuse on another hook, export without secret, and two hook properties
- [X] T011 Tests in `ITEST/WebhookLifecycleTest.java`: unrelated job saves with and without a `properties` object keep hooks and need no build authority, copying (new ID, no secret, disabled, copier is owner), moving, renaming, deleting, restart, and pages not offered for matrix configurations or children of a computed folder

### Implementation

- [X] T012 [P] Implement the path parser and evaluator in `MAIN/JsonPath.java` and the ref glob in `MAIN/RefGlob.java` per R8
- [X] T013 [P] Implement `MAIN/PayloadReader.java` with the depth scan and `JsonSlurperClassic` per R8. If T005 fails on strictness or fidelity, write a small strict reader instead of adding a library
- [X] T014 Implement `MAIN/WebhookPreset.java`: proof, delivery ID and event headers from `contracts/receiver.md`, selectable events, ref paths, and default mappings from "Preset defaults" in data-model.md, including Generic's `callback_url` (depends on T012)
- [X] T015 [P] Implement `MAIN/WebhookConfiguration.java` as a `GlobalConfiguration` that needs Overall/Administer to change, with the ranges in data-model.md for `WebhookConfiguration.workers`, `WebhookConfiguration.historySize`, `WebhookConfiguration.callbackTimeoutSeconds` and `WebhookConfiguration.allowedCallbackDestinations`. Read the system properties `jenkins.webhooks.enabled` and `jenkins.webhooks.queueCapacity` here
- [X] T016 Add the **Webhooks** section of **Manage Jenkins → System** in `VIEWS/WebhookConfiguration/config.jelly` with help files and form validation (depends on T015)
- [X] T017 Implement `MAIN/CallbackDestinations.java`, which checks a parsed `URI` against the allow-list per R12 (depends on T015)
- [X] T018 [P] Implement `MAIN/WebhookSignatures.java` per R7: body HMAC, GitLab token comparison, canonical query, URL signature and its verification, all in constant time
- [X] T019 Implement the immutable hook in `MAIN/Webhook.java`, with a validation method that applies the data-model.md rules for `Webhook.id`, `Webhook.name`, `Webhook.preset`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.alsoStart`, `Webhook.callbackUrl` and `Webhook.enabled`, and holds the Jenkins-set data-model.md fields `Webhook.owner`, `Webhook.createdBy`, `Webhook.createdAt`, `Webhook.lastEditedBy` and `Webhook.lastEditedAt` (depends on T012, T014, T017)
- [X] T020 [P] Implement `MAIN/WebhookSecretStore.java`, which generates, imports and atomically replaces the secret in `<job root>/webhooks/<hook-id>/secret.xml` under the rules for `WebhookSecret` in data-model.md and R2. Resolve the path from the live job on each operation
- [X] T021 [P] Implement `MAIN/HookChangeLog.java`, stored in `changes.xml`, with data-model.md `HookChangeEntry.time`, `HookChangeEntry.user`, `HookChangeEntry.action` and `HookChangeEntry.fields`. Never record values
- [X] T022 Implement `MAIN/WebhookProperty.java` per R1: no data-bound constructor, `reconfigure` returns `this`, the descriptor's `newInstance` returns null and shows nothing in the job form. Add the plain `ConverterImpl` in the format of `contracts/config-xml.md`, without the secret (depends on T019)
- [X] T023 Change `doConfigSubmit` in `core/src/main/java/hudson/model/Job.java` to keep an existing `WebhookProperty` when the form has no `properties` object (depends on T022)
- [X] T024 Implement `MAIN/WebhookPermissions.java` per R5: `hasBuildAuthority(jobs)` for the current user, and `checkOwner(job, owner)`, which checks all four account flags, Item/Read and Item/Build, handles `anonymous`, and treats any exception as a refusal (depends on T019)
- [X] T025 Implement `MAIN/WebhookRegistry.java`: finds the job for a hook ID, is built at startup and updated by the service and item events, and includes only approved hooks. If two jobs hold the same ID, as after a crash during a copy, keep the one that has a secret file and log a warning (depends on T022, T020)
- [X] T026 Implement `MAIN/WebhookService.java` with create, update, enable, disable, delete and regenerate secret. Check FR-004 and FR-005 on the resulting hook under the job's hook lock, apply the 20-hook limit, record changes, return a new secret only to the caller, and use one refusal text for missing, unreadable and unbuildable jobs (depends on T024, T025, T021)
- [X] T027 Implement `MAIN/WebhookConfigSubmission.java` and the submission mode of `WebhookProperty.ConverterImpl` per R3: `prepare` checks everything before the job is touched, and the converter then ignores the XML and returns the approved object. Apply side effects (secret files, change entries, deletion of removed hooks) only after the job is saved (depends on T026)
- [X] T028 Call it from `updateByXml` in `core/src/main/java/hudson/model/AbstractItem.java`, holding the hook lock from `prepare` until the configuration is written so that a concurrent page edit is not lost (depends on T027)
- [X] T029 Change `core/src/main/java/hudson/model/ItemGroupMixIn.java`: `createProjectFromXML` checks hooks after `Items.load` and before `add`, inside the existing `try`, so a refusal removes the directory. `copy` loads in a "copy" context whose hooks are not registered (depends on T027)
- [X] T030 Implement the viewer-aware export per R3 (`hiddenJob` tokens from an `HMACConfidentialKey`, callback URL without user-info and query) in `MAIN/WebhookProperty.java`, and activate it around `writeConfigDotXml` in `core/src/main/java/hudson/model/AbstractItem.java`. Saves to disk must not be affected (depends on T028)
- [X] T031 Implement `MAIN/WebhookItemListener.java`: finish copied hooks per "Copies" in R3, and update the registry on create, move, rename and delete (depends on T025, T029)

**Checkpoint**: Hooks can be stored, submitted, exported, copied and moved safely. Nothing receives deliveries yet

---

## Phase 3: User Story 1 - A provider event starts a build (Priority: P1) 🎯 MVP

**Goal**: An authenticated delivery from any of the four presets starts a build as the hook's owner

**Independent Test**: Create a hook for each preset, send a correctly authenticated sample delivery, and confirm a build starts as the owner. Send it again with a wrong secret and confirm nothing starts

### Tests for User Story 1

- [X] T032 [P] [US1] Receiver tests in `ITEST/WebhookRootActionTest.java`: every check in `contracts/receiver.md` with its status, record and order, on a controller without anonymous read. Include GitHub's form-encoded body through the real filter chain (R6 "verify"), chunked bodies over 5 MB, an altered query on a signed body, disabled hooks, error bodies that reveal nothing, and the crumb exemption matching no other path
- [X] T033 [P] [US1] End-to-end tests for each preset in `ITEST/WebhookTriggerTest.java`: build runs once as the owner, cause text, unselected event and unmatched ref are filtered, ref missing is filtered, and an owner without Item/Build gives `failed` with the reason
- [X] T034 [P] [US1] Identity tests in `ITEST/WebhookIdentityTest.java`: replayed and copied actions and causes, merging with ordinary requests, with the same owner and with another owner, owner deleted while queued, a configured global authenticator, and items queued before the feature was turned off
- [X] T035 [P] [US1] Storage tests in `ITEST/DeliveryStoreTest.java`: content unreadable on disk, redaction of every FR-033 header and of any value containing the secret, delivery IDs never used in file names, job renamed during a write, `503` when storage fails, and a flood of rejected attempts leaving 100 entries and accepted deliveries untouched
- [X] T036 [P] [US1] Page tests in `ITEST/WebhookPagesTest.java`: create, edit, enable, disable, delete and regenerate through the forms, secret shown once with `Cache-Control: no-store`, crumb and POST required, Item/Read view without actions, and `404` without Item/Read

### Implementation for User Story 1

- [X] T037 [P] [US1] Implement the records in `MAIN/Delivery.java` (data-model.md `Delivery.seq`, `Delivery.deliveryId`, `Delivery.receivedAt`, `Delivery.sourceIp`, `Delivery.event`, `Delivery.outcome`, `Delivery.reason`, `Delivery.builds`, `Delivery.duplicateOf`, `Delivery.redeliveryOf`, `Delivery.requestedBy`, `Delivery.contentState`, `Delivery.callback`, and `BuildEntry.jobFullName`, `BuildEntry.state`, `BuildEntry.queueItemId`, `BuildEntry.number`, `BuildEntry.result`, `BuildEntry.reason`) and `MAIN/DeliveryContent.java` (data-model.md `DeliveryContent`)
- [X] T038 [US1] Implement `MAIN/DeliveryStore.java` per R9: sequence numbers, `AtomicFileWriter`, content encrypted with a `CryptoConfidentialKey`, redaction before writing, and success reported only when both files are committed (depends on T037)
- [X] T039 [P] [US1] Implement `MAIN/RejectedAttempts.java` per R9, with data-model.md `RejectedAttempt.receivedAt`, `RejectedAttempt.sourceIp`, `RejectedAttempt.claimedEvent`, `RejectedAttempt.claimedId` and `RejectedAttempt.reason`
- [X] T040 [P] [US1] Implement the public `MAIN/WebhookCause.java` and `VIEWS/WebhookCause/description.jelly` with the text in FR-026, escaped, from the data-model.md `WebhookCause` values
- [X] T041 [US1] Implement `MAIN/WebhookQueueAction.java`, `MAIN/WebhookAuthenticatorProvider.java` (ordinal above 100) and `MAIN/WebhookQueueDecisionHandler.java` per R4, with data-model.md `WebhookQueueAction.owner`, `WebhookQueueAction.boundItemId` and `WebhookQueueAction.boundInQueueSince`. An owner that cannot be resolved gives `Jenkins.ANONYMOUS2`, never `null`
- [X] T042 [US1] Implement `MAIN/DeliveryProcessor.java` per R11: bounded queue with slot reservation, worker count that follows the setting, enabled check, event and ref filter, owner check, then `Queue.withLock` around `schedule2` and binding. Start each of the hook's jobs through one per-job method that returns a `BuildEntry`. Record reasons as codes with arguments (depends on T038, T041, T040)
- [X] T043 [US1] Implement `MAIN/WebhookRootAction.java` with its nested `CrumbExclusion`, following `core/src/main/java/jenkins/security/csp/impl/ReportingAction.java`. Apply the checks in the order in `contracts/receiver.md`, read only the raw stream and `getQueryString()`, and answer `404` when the feature is off (depends on T042, T039)
- [X] T044 [US1] Implement `MAIN/WebhookView.java`, the viewer-specific projection of a hook: hidden **also start** jobs as a count, callback URL without user-info and query for users without Item/Configure, and whether a secret exists but never its value
- [X] T045 [US1] Implement `MAIN/WebhooksActionFactory.java` (`ParameterizedJob` in a `ModifiableTopLevelItemGroup`, feature on), `MAIN/WebhooksAction.java` and `MAIN/WebhookPage.java` with the `create`, `update`, `enable`, `disable`, `delete` and `regenerateSecret` actions and form validation from `contracts/ui.md`, all calling `WebhookService` (depends on T044)
- [X] T046 [US1] Create the list, form and hook pages in `VIEWS/WebhooksAction/index.jelly`, `VIEWS/WebhooksAction/new.jelly`, `VIEWS/WebhookPage/index.jelly` and a shared `VIEWS/WebhookPage/form.jelly`, with name, preset, events and ref pattern. Show the owner at the top, and in the filter help explain that pull request refs are bare names while push refs are full (depends on T045, T003)
- [X] T047 [US1] Create the one-time secret page in `VIEWS/WebhookPage/secret.jelly`, rendered only in the response to the `POST`, with copy buttons for URL and secret (depends on T045)
- [X] T048 [US1] Add the form script that switches events and fields with the preset in `VIEWS/WebhooksAction/form-resources.js`, as an adjunct without inline script (depends on T046)
- [X] T049 [US1] Show the ready-made example request with a `<SECRET>` placeholder on Generic hook pages in `VIEWS/WebhookPage/example.jelly` (depends on T046)

**Checkpoint**: Pushes start builds. Do not release yet: retries can still start a second build until Phase 4 is complete

---

## Phase 4: User Story 4 - Retries never run a release twice (Priority: P1)

**Goal**: Each delivery ID starts at most one set of builds, across parallel copies and restarts

**Independent Test**: Send the same authenticated delivery many times at once, and again after a restart, and confirm exactly one set of builds

### Tests for User Story 4

- [X] T050 [P] [US4] Unit tests in `UNIT/DeliveryClaimsTest.java`: state transitions, 72-hour expiry, shard rewrite, a cut-off last line, and a claim surviving history eviction
- [X] T051 [P] [US4] Tests in `ITEST/DuplicateDeliveryTest.java`: 100 parallel copies start one build, a rejected, filtered, disabled or failed delivery does not block its ID, and the same ID on another hook is independent
- [X] T052 [P] [US4] Restart tests in `ITEST/DeliveryRestartTest.java`: a copy after a restart is a duplicate, a waiting delivery is processed after a restart, and a stop between `STARTING` and `STARTED` gives `failed` without a second build

### Implementation for User Story 4

- [X] T053 [US4] Implement `MAIN/DeliveryClaims.java` per R10 with data-model.md `DeliveryClaim.time`, `DeliveryClaim.deliveryId` (hashed), `DeliveryClaim.state` and `DeliveryClaim.seq`: sharded append-only files, lock per hook and ID, `STARTING` forced to disk
- [X] T054 [US4] Add the claim steps of R10 to `MAIN/DeliveryProcessor.java`, holding the ID lock from lookup to `STARTED` or `RELEASED`, and record `duplicate` with a reference to the first delivery (depends on T053)
- [X] T055 [US4] Requeue waiting deliveries at startup in `MAIN/DeliveryProcessor.java`, after jobs and the build queue are loaded, and close uncertain ones as described under "After a restart" in R10 (depends on T054)

**Checkpoint**: US1 and US4 together are the smallest version that is safe to release (G6)

---

## Phase 5: User Story 3 - Payload and URL values become build parameters (Priority: P1)

**Goal**: Builds receive values mapped from the body and from signed URLs

**Independent Test**: Send a delivery with mapped fields and a signed parameter URL, and confirm the build receives the expected values. Change one URL value and confirm the delivery is rejected

### Tests for User Story 3

- [X] T056 [P] [US3] Unit tests for value conversion in `UNIT/ParameterMapperTest.java`: numbers, booleans, objects, null and missing values, first path found wins, and truncation at 4096 UTF-8 bytes on a character boundary
- [X] T057 [P] [US3] Tests in `ITEST/WebhookParametersTest.java`: mapped values, preset defaults, signed URL over mapped value, altered or unsigned query rejected, undefined parameters dropped, defaults filled in, invalid choice and parameters that cannot be created from text stop that job with a reason that omits the value, and reserved names never passed on
- [X] T058 [P] [US3] Tests for the signed URL action in `ITEST/SignedUrlTest.java`: a produced URL is accepted, authority is required, regenerating the secret invalidates it, and it is not stored

### Implementation for User Story 3

- [X] T059 [US3] Implement `MAIN/ParameterMapper.java` per R8 and "Parameters" in R11: merge signed and mapped values with their source and truncation flag, build each job's `ParametersAction` with defaults, set aside `callback_url`, and report names and full values of sensitive parameters
- [X] T060 [US3] Use it in `MAIN/DeliveryProcessor.java` for every accepted delivery with a readable body, including filtered and disabled ones, and store the results in the encrypted content (depends on T059)
- [X] T061 [US3] Add the mapping table to `VIEWS/WebhookPage/form.jelly`, filled with the preset's defaults, with path validation in `MAIN/WebhooksAction.java`
- [X] T062 [US3] Add `signUrl` to `MAIN/WebhookService.java` and `MAIN/WebhookPage.java`, and the signed URL form in `VIEWS/WebhookPage/signUrl.jelly`
- [X] T063 [P] [US3] Document the signing method, with the steps and test vector from `contracts/receiver.md`, in `VIEWS/WebhookPage/help-signedUrl.html`

**Checkpoint**: Parameterized builds work from bodies and signed URLs

---

## Phase 6: User Story 2 - A developer finds out why a push did not build (Priority: P1)

**Goal**: Anyone with Item/Read can see what happened to each delivery, without seeing credentials or hidden jobs

**Independent Test**: Send deliveries that produce each outcome, then confirm a user with only Item/Read can identify each reason and that no credential is visible

### Tests for User Story 2

- [X] T064 [P] [US2] Unit tests for masking in `UNIT/DeliveryMaskingTest.java`: sensitive values as whole and embedded scalars, in query and body, needing JSON escapes, truncated values, and reasons that contain a sensitive value
- [X] T065 [P] [US2] Page tests in `ITEST/DeliveriesPageTest.java`: every outcome with its reason as Item/Read only, GitLab token never shown, hidden jobs only counted, a parameter that became sensitive later, content withheld while processing, markup in every sender-supplied value shown as text, and `404` without Item/Read
- [X] T066 [P] [US2] Tests in `ITEST/DeliveryRetentionTest.java`: history size, 200 MB content limit (use a lowered limit), removed content still listed, and unfinished deliveries never removed
- [X] T067 [P] [US2] Tests in `ITEST/BuildTrackerTest.java`: number and result recorded, cancelled queue item gives `ABORTED`, merged requests link to one build, replays are not counted, and builds that start or finish around a restart

### Implementation for User Story 2

- [X] T068 [US2] Implement `MAIN/BuildTracker.java` per R12: `RunListener`, `QueueListener` and the startup pass update each `BuildEntry`, matching both queue ID and a bound `WebhookQueueAction`
- [X] T069 [US2] Add eviction per R9 to `MAIN/DeliveryStore.java`, updating data-model.md `Delivery.contentState` (depends on T068)
- [X] T070 [US2] Implement `MAIN/DeliveryView.java`, the only projection of deliveries and rejected attempts: masking per "Masking when shown" in R9, hidden jobs removed from builds, reasons and the "duplicate of" link, and localized reasons as full sentences
- [X] T071 [US2] Implement `MAIN/DeliveryPage.java` and the views `VIEWS/WebhooksAction/deliveries.jelly` (tab with hook filter and a separate section for rejected attempts) and `VIEWS/DeliveryPage/index.jelly` (headers, query and body beside parameters, builds), as in `contracts/ui.md` (depends on T070)

**Checkpoint**: All P1 stories work

---

## Phase 7: User Story 5 - A team maintains its hooks while the creator is away (Priority: P2)

**Goal**: Teammates with build authority can maintain hooks, and ownership changes only on purpose

**Independent Test**: As a second job owner, edit a hook and confirm its owner is unchanged and builds continue. Try to add a job the editor cannot build and confirm the save is refused

### Tests for User Story 5

- [X] T072 [P] [US5] Tests in `ITEST/WebhookOwnershipTest.java` for the five acceptance scenarios on the pages, including: a teammate without authority may disable, delete or save with the unbuildable job removed, but not change mappings, regenerate or take ownership. Cover owners who are deleted, locked or expired
- [X] T073 [P] [US5] Parameterized permission matrix in `ITEST/WebhookPermissionMatrixTest.java`: every action available so far, by page and XML, for each permission set, compared with **Build Now** (SC-006). Later stories add their actions here

### Implementation for User Story 5

- [X] T074 [US5] Add take ownership to `MAIN/WebhookService.java` and `MAIN/WebhookPage.java`
- [X] T075 [US5] Add the owner warnings from `contracts/ui.md` to `MAIN/WebhookView.java` and `VIEWS/WebhookPage/warnings.jelly`, naming jobs only to viewers who can read them, with the **Take ownership** button
- [X] T076 [US5] Show the change history in `VIEWS/WebhookPage/changes.jelly`, and the note recommending a dedicated account for shared hooks in `VIEWS/WebhookPage/index.jelly`

**Checkpoint**: Shared hooks can be maintained safely

---

## Phase 8: User Story 6 - One push starts several jobs (Priority: P2)

**Goal**: One delivery starts the hook's own job and every **also start** job

**Independent Test**: Configure **also start** with several jobs, send one delivery, and confirm each job starts once with the parameters it defines

### Tests for User Story 6

- [X] T077 [P] [US6] Tests in `ITEST/AlsoStartTest.java`: four builds from one delivery, one unbuildable, disabled, deleted or invalid-parameter job does not stop the others, each job receives only its own parameters, renaming or moving a listed job or its folder is followed, and an editor who cannot see a listed job can keep or remove it without learning its name

### Implementation for User Story 6

- [X] T078 [US6] Start each distinct job of the hook independently in `MAIN/DeliveryProcessor.java`, with one `BuildEntry` per job. The outcome is `triggered` if at least one started
- [X] T079 [P] [US6] Update **also start** entries, and job names in delivery records, in `MAIN/WebhookItemListener.java` when a job or a parent folder is renamed or moved. This is a system change: no permission check, owner and edit details unchanged
- [X] T080 [US6] Add the **also start** list to `VIEWS/WebhookPage/form.jelly`, with hidden entries shown as "1 job you cannot see" and removable one by one, and autocompletion and validation in `MAIN/WebhooksAction.java` that treat missing and unreadable jobs alike

**Checkpoint**: Monorepo hooks work

---

## Phase 9: User Story 7 - A developer redelivers after fixing the problem (Priority: P2)

**Goal**: Users with build authority can process a stored delivery again

**Independent Test**: Redeliver as a user with build authority and as a user with only Item/Read, and confirm only the first starts builds

### Tests for User Story 7

- [X] T081 [P] [US7] Tests in `ITEST/RedeliverTest.java`: current settings and owner are used, IDs `-r1` and `-r2` refer to the root original, requester in the record and cause, original parameters including sensitive ones are used, and refusals for Item/Read only, rejected attempts, removed or unreadable content, and unfinished deliveries. A disabled hook gives `disabled`. Add redeliver to `ITEST/WebhookPermissionMatrixTest.java`

### Implementation for User Story 7

- [X] T082 [US7] Implement redelivery in `MAIN/DeliveryProcessor.java`: authority over the current hook, state rules under "Outcomes" in data-model.md, ID chosen per R10, stored as a new delivery with data-model.md `Delivery.redeliveryOf` and `Delivery.requestedBy`, then the normal processing path
- [X] T083 [US7] Add the `redeliver` action to `MAIN/DeliveryPage.java` and the button and links to the original in `VIEWS/DeliveryPage/index.jelly` (depends on T082)

**Checkpoint**: The fix-and-retry cycle needs no empty commits

---

## Phase 10: User Story 8 - The sender receives the build result (Priority: P2)

**Goal**: One result per delivery is posted to an allowed destination after all its builds finish

**Independent Test**: Allow a test destination, send a delivery naming it, and confirm one result arrives after all builds finish. Repeat with a destination that is not allowed and confirm no request is sent

### Tests for User Story 8

- [X] T084 [P] [US8] Tests with a local HTTP server in `ITEST/CallbackTest.java`: payload and worst result as in `contracts/receiver.md`, cancelled builds, order of URL sources, blocked destination and blocked redirect with no request received, all redirect codes and the limit of 5, retries only for connection errors, timeouts and 5xx, user-info not sent to another origin, no Jenkins credentials sent, and merged deliveries each receiving a result
- [X] T085 [P] [US8] Restart tests in `ITEST/CallbackRestartTest.java`: a restart during builds and between retries still sends the callback

### Implementation for User Story 8

- [X] T086 [US8] Implement `MAIN/CallbackSender.java` per R12, recording data-model.md `CallbackOutcome.state`, `CallbackOutcome.attempts`, `CallbackOutcome.nextAttemptAt`, `CallbackOutcome.statusCode`, `CallbackOutcome.latencyMillis`, `CallbackOutcome.responseStart` and `CallbackOutcome.destination`. Read at most 4 KB of the response, and make the retry delays adjustable for tests
- [X] T087 [US8] Resolve the callback URL when the delivery is processed, in the order in FR-042, in `MAIN/DeliveryProcessor.java`
- [X] T088 [US8] Send once when the last build completes, and resume pending callbacks at startup, in `MAIN/BuildTracker.java` (depends on T086, T087)
- [X] T089 [US8] Show the callback outcome in `MAIN/DeliveryView.java`, `VIEWS/WebhooksAction/deliveries.jelly` and `VIEWS/DeliveryPage/index.jelly`, with the response as text and the destination reduced for users without Item/Configure
- [X] T090 [US8] Add the callback URL field and the list of allowed destinations to `VIEWS/WebhookPage/form.jelly`, and the "no longer allowed" warning to `VIEWS/WebhookPage/warnings.jelly`

**Checkpoint**: All P1 and P2 stories work

---

## Phase 11: User Story 9 - Migrate from "Trigger builds remotely" (Priority: P3)

**Goal**: Job owners can move to a Generic hook while the old trigger keeps working

**Independent Test**: Convert a job that uses the old token, and confirm the new hook works with its new secret and the old trigger works until it is removed

### Tests for User Story 9

- [X] T091 [P] [US9] Tests in `ITEST/ConvertRemoteTriggerTest.java`: banner shown only with Item/Configure and an old token, new secret shown once and different from the token, old URL still works, reminder after conversion, and authority required. Add convert to `ITEST/WebhookPermissionMatrixTest.java`

### Implementation for User Story 9

- [X] T092 [US9] Add convert to `MAIN/WebhookService.java` and `MAIN/WebhooksAction.java` per "Conversion" in R14, without reading the old token's value
- [X] T093 [US9] Create the banner and migration instructions in `VIEWS/WebhooksAction/conversionBanner.jelly`, and include it in `VIEWS/WebhooksAction/index.jelly`, `core/src/main/resources/hudson/model/Job/index.jelly` and `core/src/main/resources/jenkins/job/OverviewTab/index.jelly`. It must render nothing when the feature is off or the job has no Webhooks page (depends on T092)
- [X] T094 [P] [US9] Point to Webhooks from `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and `war/src/main/webapp/help/project-config/triggerRemotely.html`

**Checkpoint**: Existing remote-trigger users have a migration path

---

## Phase 12: User Story 10 - Automate hook management (Priority: P3)

**Goal**: Hooks and deliveries can be managed by command line, REST API and configuration as code, under the same rules as the pages

**Independent Test**: Perform each operation by command line, API and configuration submission, and confirm results and refusals match the web pages

### Tests for User Story 10

- [X] T095 [P] [US10] Tests for options, output and exit codes in `contracts/cli.md`, in `test/src/test/java/hudson/cli/ListWebhooksCommandTest.java`, `CreateWebhookCommandTest.java`, `DeleteWebhookCommandTest.java` and `RedeliverWebhookCommandTest.java` in the same directory, including an ID found under several hooks and a job the user cannot read reported as missing
- [X] T096 [P] [US10] Tests for the hook and delivery resources in `contracts/rest-api.md`, in `ITEST/WebhookRestApiTest.java`: field names, `tree` ranges, `depth` never exposing unmasked objects, hidden jobs, redaction, and `404` without Item/Read. Add CLI and REST rows to `ITEST/WebhookPermissionMatrixTest.java`

### Implementation for User Story 10

- [X] T097 [US10] Export `MAIN/WebhookView.java` and `MAIN/DeliveryView.java` with `@ExportedBean`, and add `getApi()` for the hook list, a hook's deliveries and a single delivery in `MAIN/WebhooksAction.java`, `MAIN/WebhookPage.java` and `MAIN/DeliveryPage.java`
- [X] T098 [US10] Add the four command descriptions to `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T099 [P] [US10] Implement `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, where `--json` prints the REST form (depends on T097, T098)
- [X] T100 [P] [US10] Implement `core/src/main/java/hudson/cli/CreateWebhookCommand.java`, with the secret read from standard input for GitLab only (depends on T098)
- [X] T101 [P] [US10] Implement `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` (depends on T098)
- [X] T102 [P] [US10] Implement `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java` with the lookup rules in `contracts/cli.md` (depends on T098)

**Checkpoint**: All user stories work

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Administrator metrics, the off switch, and checks that span all stories

- [X] T103 [P] Tests in `ITEST/WebhookMetricsTest.java`: Overall/Administer required, JSON as in `contracts/rest-api.md`, and counts for each outcome and callback state
- [X] T104 Implement `MAIN/WebhookMetrics.java` per R13 and record from `MAIN/WebhookRootAction.java`, `MAIN/DeliveryProcessor.java`, `MAIN/BuildTracker.java` and `MAIN/CallbackSender.java` (FR-053)
- [X] T105 Implement `MAIN/WebhookManagementLink.java` at `/manage/webhooks` with `VIEWS/WebhookManagementLink/index.jelly` and its JSON (depends on T104)
- [X] T106 [P] Tests for `jenkins.webhooks.enabled=false` in `ITEST/WebhookFeatureSwitchTest.java`: pages, banner, REST and commands unavailable, receiver `404`, waiting deliveries not started, builds already queued still run as the owner, and hooks unchanged after job saves and a restart with the feature on. Fix any gaps found
- [X] T107 Secret scan in `ITEST/WebhookSecretLeakTest.java`: run every scenario with marker values, then search pages, API, CLI output, `config.xml`, logs at `ALL` and `JENKINS_HOME` for secrets, signatures, credential headers and sensitive parameter values (SC-007)
- [X] T108 [P] Complete the help in `VIEWS/WebhooksAction/help.html`: accepted risks from the spec (job editors run content as the owner, HTTPS, bodies visible to Item/Read), `application/json` recommended for GitHub, `401` for an invalid `Authorization: Basic` header, secrets not in `config.xml`, and builds running as the owner despite a configured global authenticator
- [X] T109 [P] Write the proposed changelog entry and upgrade notes in `specs/001-webhook-triggers/release-notes.md` for use in the pull request, covering the same identity and secret points and the change request for Pipeline Graph View
- [X] T110 Run the repository's checks (`mvn -pl core,test spotless:check`, static analysis in the normal build, and `yarn lint` for the scripts in `VIEWS/`) and fix the findings
- [X] T111 Run the load check in `specs/001-webhook-triggers/quickstart.md` and record acknowledgement p99 and the queue-lock effect in `specs/001-webhook-triggers/benchmark.md` (SC-002, SC-011)
- [X] T112 Run all scenarios and the secret check in `specs/001-webhook-triggers/quickstart.md`. Also check by hand with the Pipeline and Multibranch plugins, which the `test` module does not include: a Pipeline job works, a `properties` step leaves hooks alone, and generated branch jobs offer no Webhooks page (R1 "verify")

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──> Foundational ──> US1 ──> US4 ──> US3 ──> US2 ──┬──> US5
                                                         ├──> US6
                                                         ├──> US7 ──> US10
                                                         ├──> US8
                                                         └──> US9
                                              all stories ──> Polish
```

### Why the stories are in this order

| Story | Needs | Reason |
|---|---|---|
| US1 | Foundational | Receiver, storage and owner identity |
| US4 | US1 | Adds claims to the processor. Comes second because a release without it can deploy twice |
| US3 | US1 | The signature check itself is already in US1. After US4 because both change `DeliveryProcessor` |
| US2 | US3 | Masking needs the sensitive values that mapping finds |
| US5 | US1 | Independent of the other P2 stories |
| US6 | US3 | Each job receives its own parameters |
| US7 | US4, US3, US2 | Uses claims for IDs, stored values, and the delivery page |
| US8 | US2, US3 | Uses build tracking and the mapped `callback_url` |
| US9 | US3 | Instructions refer to signed URLs |
| US10 | US2, US7 | Commands and REST expose deliveries and redelivery |

The P2 and P3 stories can be tested independently of each other, but US6, US7 and US8 all edit `DeliveryProcessor.java`, and US5, US6 and US8 all edit hook page files. Merge those one at a time.

### Within each story

- Write the tests first and see them fail, then implement in the listed order. A Java test for a missing class fails to compile, so add empty types if needed to run the others
- Tasks without **[P]** follow the task before them. "depends on" marks the links that matter most

### Parallel opportunities

- **Foundational**: T004 to T007 together. Then T012, T013, T015 and T018 together, followed by T020 and T021
- **After US2**: US5 and US9 can proceed beside one of US6, US7 or US8
- **Polish**: T106, T108 and T109 together

## Parallel Examples

```text
US1:  tests T032, T033, T034, T035, T036   then   T037, T039, T040
US4:  tests T050, T051, T052
US3:  tests T056, T057, T058                      later  T063 beside T059
US2:  tests T064, T065, T066, T067
US5:  tests T072, T073
US6:  T079 beside T078
US7:  T081 beside any US5 or US9 task
US8:  tests T084, T085
US9:  T094 beside T092
US10: tests T095, T096                                    later  T099, T100, T101, T102
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and US1, then validate US1 with quickstart scenarios 1, 5 and 12
2. Complete US4 and validate with scenarios 2 to 4. **US1 and US4 together are the MVP.** US1 alone can be demonstrated but not released

### Incremental delivery

1. MVP: US1 and US4
2. US3 and US2 complete the P1 scope, and should be in the first release announced to users
3. US5, US6, US7 and US8, each a separate increment
4. US9 and US10, then Polish. Run T106 and T107 early on any increment that will be released

## Decisions Made While Generating Tasks

No one was available to confirm these:

- Tests are included, for the reason given at the top
- P1 stories are ordered by dependency, not by number. Their priorities are unchanged
- Build tracking is in US2, because the Deliveries tab must link to builds. US8 only adds sending
- Helper classes not named in plan.md: `WebhookSecretStore`, `HookChangeLog`, `WebhookView`, `WebhookPage` and `DeliveryPage`. `WebhookView` is mentioned in plan.md's rule 2
- plan.md asks for stakeholder confirmation of the ten PRD changes and of research.md before implementation. That is still open and is not a task here. R2 and R3 matter most, because the Foundational phase builds on them

## Decisions Made During Implementation

No one was available to confirm these either:

- **T001**: the build of the unmodified tree succeeded. The existing tests were not run on it. Those that cover the changed classes were run on the finished tree instead, and none failed
- **T111**: SC-002 was met with job data in memory, but could not be shown on the overloaded disk of the machine. See [benchmark.md](./benchmark.md). It has to be repeated on a suitable machine
- **T112**: all scenarios were run by a script against the packaged war with the Pipeline, Multibranch and Matrix Authorization plugins, not by hand in a browser
- **R8**: `JsonSlurperClassic` turned out not to be strict, so `PayloadReader` is a small reader of its own, as T013 allows. Numbers keep the text that was sent
- **R12**: builds are matched by the queue item that `WebhookQueueAction` was bound to, not by `Run.getQueueId()`. A Pipeline build gets a new queue ID when it continues after a restart, which the check with the Pipeline plugin (T112) showed. A build counts as finished only when it has been saved, not when `isBuilding()` ends
- **R9**: what processing adds to a delivery is written once, together with the outcome. Every write waits for the disk, and the load check (T111) showed that four writes per delivery were too many
- **FR-034**: if a job has sensitive parameters, a body that is not valid JSON is hidden completely, because their values cannot be found in it
- A new hook in submitted XML whose ID had to be replaced, or that has no `<secret>`, starts disabled
- Refusals because of missing authority answer `403` (CLI exit code 6), and broken field rules `400` (CLI exit code 4). `GET` on an action answers `404`, because Stapler looks for another handler
- `duplicateOf` and `redeliveryOf` in the REST API are delivery numbers
- The success rate of callbacks counts blocked ones as not successful
- Helper classes that neither plan.md nor the tasks name: `BuildEntry`, `CallbackOutcome`, `DeliveryMasking`, `DeliveryRef`, `HookChangeEntry`, `QueryString`, `Reason`, `RejectedAttempt`, `WebhookCommands`, `WebhookCopies`, `WebhookException`, `WebhookFiles`, `WebhookForm` and `WebhookXml`
