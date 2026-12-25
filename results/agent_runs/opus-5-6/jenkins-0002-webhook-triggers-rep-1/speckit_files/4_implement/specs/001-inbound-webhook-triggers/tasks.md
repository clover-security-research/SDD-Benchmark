---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan requires automated tests with each change, and SC-002, SC-003 and SC-005 are defined in terms of testing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story in spec.md that the task serves
- **R*n***: Decision in research.md. **FR-*n***: Requirement in spec.md
- `Entity.field` cited with data-model.md means that field's row or text under the entity's heading there: `Hook`, `Change entry`, `Delivery`, `Target`, `Callback`, `Rejected request`, `Accepted-ID ledger`, `WebhookCause`, `WebhookIdentityAction`, `WebhookGlobalConfiguration`. The rules there are canonical and are not repeated here

## Rules for every task

- The seven "Security rules that implementation must not relax" in plan.md apply throughout.
- New types are `@Restricted(NoExternalUse.class)` with `@since TODO`, except `WebhookCause`, which is public.
- User-visible text goes in `Messages.properties` or `${%...}` with English only. Every Jelly file starts with `<?jelly escape-by-default='true'?>` and has no inline script.
- No new runtime or plugin dependency (FR-055).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty package, bundle and styles that later tasks fill in

- [X] T001 Create the feature package with `core/src/main/java/jenkins/triggers/webhook/package-info.java` and `core/src/main/resources/jenkins/triggers/webhook/Messages.properties`, and confirm `mvn -pl core compile` generates its `Messages` class
- [X] T002 [P] Create the entry file `src/main/js/pages/project/webhooks/index.js` and register it as `pages/project/webhooks` in `webpack.config.js`
- [X] T003 [P] Create `src/main/scss/pages/_webhooks.scss` and add `@use "webhooks";` to `src/main/scss/pages/_index.scss`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, secrets, permissions and configuration protection. Nothing is reachable from outside yet

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

> Write these first. A test that does not compile because its class is missing counts as failing.

- [X] T004 [P] Test the JSON reader (depth limit, verbatim numbers, trailing content, duplicate and hostile input, invalid UTF-8) per R6 in `core/src/test/java/jenkins/triggers/webhook/WebhookJsonTest.java`
- [X] T005 [P] Test the path subset of FR-023 (`$`, `.name`, `[n]`, `['name']`), including invalid and absent paths, in `core/src/test/java/jenkins/triggers/webhook/WebhookPathTest.java`
- [X] T006 [P] Test the secret envelope per R3 in `core/src/test/java/jenkins/triggers/webhook/WebhookSecretTest.java`: round trip, fresh IV, tampering, use under another hook ID, and that `hudson.util.Secret` cannot decrypt it
- [X] T007 [P] Test configuration protection per R2 in `test/src/test/java/jenkins/triggers/webhook/WebhookConfigUploadTest.java`: forged owner and metadata, escaped element names, two webhook properties, duplicate IDs, omitted, copied and invalid secrets, pasted short secret, unchanged upload by a user without Item/Build, administrator-supplied owner, ordinary configuration save with and without a `properties` object, copy and create; assert that the live job and its file are untouched after a refusal
- [X] T008 [P] Test the "Who may change what" table in data-model.md against the service and configuration upload in `test/src/test/java/jenkins/triggers/webhook/WebhookPermissionsTest.java`, written as an operation × permission matrix that later stories extend with UI, REST and CLI

### Implementation of the foundation

- [X] T009 [P] Implement the strict JSON reader per R6 in `core/src/main/java/jenkins/triggers/webhook/WebhookJson.java`
- [X] T010 Implement path parsing and evaluation, returning mapped values as R6 defines (including truncation), in `core/src/main/java/jenkins/triggers/webhook/JsonPath.java` (depends on T009)
- [X] T011 [P] Implement the envelope, random generation, constant-time use and redaction-safe `toString` per R3 in `core/src/main/java/jenkins/triggers/webhook/WebhookSecret.java`, meeting data-model.md `Hook.secret`; allow a separate key purpose so delivery payloads can use the same format (R7)
- [X] T012 [P] Implement the four presets of data-model.md `Hook.preset` in `core/src/main/java/jenkins/triggers/webhook/WebhookPreset.java`: header names, ref paths and default mappings from contracts/inbound-http.md, the offered events (Generic: free text) and the CLI default event from contracts/management.md
- [X] T013 Implement the hook model in `core/src/main/java/jenkins/triggers/webhook/{Webhook,ParameterMapping,AlsoStartJob}.java` with one shared validation method. Fields and rules per data-model.md `Hook.id`, data-model.md `Hook.name`, data-model.md `Hook.preset`, data-model.md `Hook.secret`, data-model.md `Hook.owner`, data-model.md `Hook.events`, data-model.md `Hook.refPattern`, data-model.md `Hook.mappings`, data-model.md `Hook.alsoStart`, data-model.md `Hook.callbackUrl`, data-model.md `Hook.approvedCallbackDestinations`, data-model.md `Hook.enabled`, data-model.md `Hook.createdBy`, data-model.md `Hook.createdAt`, data-model.md `Hook.editedBy` and data-model.md `Hook.editedAt` (depends on T010, T011, T012)
- [X] T014 [P] Implement the persisted settings in `core/src/main/java/jenkins/triggers/webhook/WebhookGlobalConfiguration.java` with symbol `webhooks`, validating setters for data-model.md `WebhookGlobalConfiguration.workers`, data-model.md `WebhookGlobalConfiguration.historySize`, data-model.md `WebhookGlobalConfiguration.callbackTimeoutSeconds` and data-model.md `WebhookGlobalConfiguration.allowedPrivateHosts`, and a single accessor for the `jenkins.webhooks.enabled` system property (FR-047). The System page UI follows in T083
- [X] T015 Implement `core/src/main/java/jenkins/triggers/webhook/WebhookJobProperty.java` per R1: not databound, no symbol or exported members, both `reconfigure` overloads return `this`, descriptor `newInstance` returns `null`, `setOwner` quarantines hooks the gate has not approved, and the hooks-per-job limit under data-model.md `Hook` applies (depends on T013)
- [X] T016 Implement the ID → job lookup in `core/src/main/java/jenkins/triggers/webhook/WebhookIndex.java` and its maintenance on load, delete, rename and move in `core/src/main/java/jenkins/triggers/webhook/WebhookItemListener.java`; quarantined hooks are never indexed, and a deleted job's history goes with it (depends on T015)
- [X] T017 [P] Implement `<job>/webhooks/<hook-id>/changes.xml` in `core/src/main/java/jenkins/triggers/webhook/ChangeLog.java` with the entry fields, retention limit and types of data-model.md `Change entry.time`, data-model.md `Change entry.user`, data-model.md `Change entry.type` and data-model.md `Change entry.fields`; write atomically
- [X] T018 [P] Implement owner resolution per R9 in `core/src/main/java/jenkins/triggers/webhook/WebhookIdentities.java`: load without creating, impersonate, check all four account flags, then check that the owner can reach the job and holds Item/Build; return a reason instead of falling back
- [X] T019 Implement `core/src/main/java/jenkins/triggers/webhook/WebhookService.java` as the only path for changes: create, edit, enable, disable, delete, regenerate secret, enforcing the "Who may change what" table in data-model.md, setting creator, editor and times, saving the job, updating the index and writing change entries. A missing, detached or hidden **also start** job blocks a gated edit without being named (R17) (depends on T015, T016, T017)
- [X] T020 Implement comparison, normalisation, refusal, new-ID and copy rules per R2 and FR-011/FR-012 in `core/src/main/java/jenkins/triggers/webhook/WebhookConfigGate.java`, reusing the entitlement check of `WebhookService` (depends on T019)
- [X] T021 [P] Call the gate from `updateByXml` in `core/src/main/java/hudson/model/AbstractItem.java`, on a detached object unmarshalled from the transformed XML, before the live object is touched (R2 item 1) (depends on T020)
- [X] T022 [P] Call the gate from `createProjectFromXML` and `copy` in `core/src/main/java/hudson/model/ItemGroupMixIn.java`, before `add(result)`, so a refused creation leaves no directory and a copy is never refused (R2 items 2 and 3) (depends on T020)
- [X] T023 [P] Keep `WebhookJobProperty` in `doConfigSubmit` of `core/src/main/java/hudson/model/Job.java` when the form has no `properties` object (R1) (depends on T015)
- [X] T024 Mask the secret envelope and hidden **also start** names in `core/src/main/java/jenkins/triggers/webhook/WebhookConfigRedaction.java` (an `ExtendedReadRedaction`), and apply the name masking also for Item/Configure users in `writeConfigDotXml` of `core/src/main/java/hudson/model/AbstractItem.java`; make the gate accept a masked entry unchanged by its entry ID (R3) (depends on T021)
- [X] T025 Resolve risk R16: run Jenkins with the plugin that provides the Pipeline `properties` step, run a Jenkinsfile using it in a job with a hook, and record the result under R16 in `specs/001-inbound-webhook-triggers/research.md`. If hooks are removed, exempt `WebhookJobProperty` in `removeProperty` of `core/src/main/java/hudson/model/Job.java` for callers other than `WebhookService`, and cover that in `test/src/test/java/jenkins/triggers/webhook/WebhookConfigUploadTest.java`. If the plugin cannot be obtained, apply the exemption anyway and record that (depends on T019, T023)
- [X] T026 Run T004–T008 and the existing configuration tests for the changed core classes (`AbstractItem*`, `Job*`, `ItemGroupMixIn*`, `CreateJobCommandTest`, `CopyJobCommandTest` in `core/src/test/java/hudson/` and `test/src/test/java/hudson/`), and fix any regression (depends on T024, T025)

**Checkpoint**: Hooks can be stored and protected through job configuration; user story work can begin

---

## Phase 3: User Story 1 - Start a build from a provider webhook (Priority: P1) 🎯 MVP

**Goal**: A job owner creates a hook, copies its URL and once-shown secret, and an authenticated delivery starts a build as the hook owner

**Independent Test**: Create a hook per preset, send correctly and incorrectly authenticated requests, and check that only the former start builds (quickstart scenarios 1, 3 and 5)

### Tests for User Story 1

- [X] T027 [P] [US1] Test header proofs for all presets with known HMAC vectors, malformed values and hooks without a secret in `core/src/test/java/jenkins/triggers/webhook/WebhookProofTest.java`
- [X] T028 [P] [US1] Test URL signature verification per R5 in `core/src/test/java/jenkins/triggers/webhook/WebhookUrlSignatureTest.java`: altered, reordered, missing, repeated and percent-encoded `url_signature`, another hook's ID, `%3D`, empty query, and non-interchangeability with body signatures
- [X] T029 [P] [US1] Test contracts/inbound-http.md in `test/src/test/java/jenkins/triggers/webhook/WebhookEndpointTest.java`: each preset and status code, form-encoded GitHub body, altered body and query, no login or crumb on a controller denying anonymous access, 5 MB limit with and without `Content-Length`, `404` rather than `403` when off or unknown, full backlog, and error bodies without details
- [X] T030 [P] [US1] Test identity per R9 in `test/src/test/java/jenkins/triggers/webhook/WebhookIdentityTest.java`: runs as owner even with another authentication strategy, removed, disabled or unprivileged owner, invisible parent folder, owner lost while queued, and no merging with items of another identity

### Implementation for User Story 1

- [X] T031 [P] [US1] Implement header proof checks per FR-014 and R5 in `core/src/main/java/jenkins/triggers/webhook/ProofVerifier.java`
- [X] T032 [P] [US1] Implement `url_signature` verification and computation per R5 in `core/src/main/java/jenkins/triggers/webhook/UrlSignature.java`
- [X] T033 [P] [US1] Implement the delivery record in `core/src/main/java/jenkins/triggers/webhook/DeliveryRecord.java` with data-model.md `Delivery.seq`, data-model.md `Delivery.deliveryId`, data-model.md `Delivery.receivedAt`, data-model.md `Delivery.sourceIp`, data-model.md `Delivery.event`, data-model.md `Delivery.state`, data-model.md `Delivery.outcome`, data-model.md `Delivery.reason` and data-model.md `Delivery.targets`, whose entries have data-model.md `Target.entryId`, data-model.md `Target.jobFullName`, data-model.md `Target.queueId`, data-model.md `Target.buildNumber`, data-model.md `Target.result`, data-model.md `Target.status` and data-model.md `Target.reason`. Escape control characters and lone surrogates before writing XML
- [X] T034 [US1] Implement durable storage per R7 in `core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java`: per-hook lock, path from the live job, encrypted compressed payload written before metadata, and removal of the listed credential header values and `url_signature` before storage, per data-model.md `Delivery.payload` (depends on T011, T033)
- [X] T035 [P] [US1] Implement the separate rejected list in `core/src/main/java/jenkins/triggers/webhook/RejectedLog.java` with data-model.md `Rejected request.time`, data-model.md `Rejected request.sourceIp`, data-model.md `Rejected request.claimedEvent`, data-model.md `Rejected request.claimedId` and data-model.md `Rejected request.reason`, its retention limit, and the write throttle of R7
- [X] T036 [P] [US1] Implement the public cause in `core/src/main/java/jenkins/triggers/webhook/WebhookCause.java` and `core/src/main/resources/jenkins/triggers/webhook/WebhookCause/description.jelly` per FR-028 and data-model.md `WebhookCause`, exposing hook, delivery and requester for Pipeline Graph View
- [X] T037 [US1] Implement running as the owner per R9 in `core/src/main/java/jenkins/triggers/webhook/{WebhookIdentityAction,WebhookQueueAuthenticatorProvider,WebhookQueueDispatcher}.java`, storing the owner ID described under data-model.md `WebhookIdentityAction`; an unresolvable owner blocks and cancels the item outside the Queue lock (depends on T018)
- [X] T038 [US1] Implement the bounded worker pool and backlog, event filtering, owner check, quiet period and scheduling of the hook's own job in `core/src/main/java/jenkins/triggers/webhook/DeliveryProcessor.java` per R8, following the state transitions in data-model.md and persisting `STARTING` before the first schedule; no I/O under the Queue lock (depends on T014, T034, T036, T037)
- [X] T039 [US1] Implement the endpoint and `CrumbExclusion` in `core/src/main/java/jenkins/triggers/webhook/WebhookRootAction.java` per R4, the check order of R5 and contracts/inbound-http.md, modelled on `jenkins.security.csp.impl.ReportingAction`; buffers grow with data received, and unknown hooks and wrong GitLab tokens are refused before the body is read (depends on T031, T032, T035, T038)
- [X] T040 [US1] Implement the **Webhooks** link and pages of contracts/management.md in `core/src/main/java/jenkins/triggers/webhook/{WebhooksAction,WebhookPage}.java`: factory per R14, index, `new`, `create`, detail, `configSubmit`, `enable`, `disable`, `doDelete`, `regenerateSecret`, all writes `@POST` through `WebhookService`, `no-store` on secret responses, hidden when the feature is off (depends on T019)
- [X] T041 [US1] Create `core/src/main/resources/jenkins/triggers/webhook/WebhooksAction/{index,new}.jelly` and `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/{index,secret}.jelly` with help files: owner at the top, the FR-003 notice to the creator, preset and event selection, pasted secret for GitLab only, one-time secret with copy button, and a `curl` example with placeholder secret for Generic hooks (depends on T040)
- [X] T042 [US1] Implement switching of event choices and secret field by preset in `src/main/js/pages/project/webhooks/index.js`, with styles in `src/main/scss/pages/_webhooks.scss` and tests in `src/test/js/webhooks.test.js` (depends on T041)
- [X] T043 [US1] Extend `test/src/test/java/jenkins/triggers/webhook/WebhookPermissionsTest.java` with every UI operation of T040, including calls by GET and without a crumb, and run all User Story 1 tests (depends on T039, T042)

**Checkpoint**: A provider push starts a build. Do not release before User Stories 2–4, which are also P1: retries are not yet recognised as duplicates

---

## Phase 4: User Story 2 - See why a delivery did or did not build (Priority: P1)

**Goal**: Anyone with Item/Read can see each delivery, its outcome and reason, without seeing credentials

**Independent Test**: Produce one delivery per outcome and check, as a user with only Item/Read, that each reason is understandable and no credential is visible (quickstart scenario 7)

### Tests for User Story 2

- [X] T044 [P] [US2] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookRedactionTest.java` that pages, API, logs and files contain no secret, proof, credential header or password-parameter value, including a password mapping added after receipt and a payload containing the secret
- [X] T045 [P] [US2] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookDeliveriesTest.java` the page and API for each outcome, the rejected list and its limit, hostile markup shown as text, a job hidden from the viewer, a viewer without Item/Read, retention, and history after a restart

### Implementation for User Story 2

- [X] T046 [P] [US2] Implement display-time masking and hiding of unseen jobs in `core/src/main/java/jenkins/triggers/webhook/DeliveryRedactor.java`, per the paragraph after the data-model.md `Delivery` table and data-model.md `Target`
- [X] T047 [P] [US2] Implement completion tracking and the startup and hourly reconciler per R12 in `core/src/main/java/jenkins/triggers/webhook/BuildTracker.java`, updating data-model.md `Target.status`, data-model.md `Target.buildNumber` and data-model.md `Target.result`; listeners only post events
- [X] T048 [US2] Add retention to `core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java` per R7, using data-model.md `WebhookGlobalConfiguration.historySize` and never pruning unfinished records
- [X] T049 [US2] Implement the delivery list, details and `deliveries/api/json` with `depth` in `core/src/main/java/jenkins/triggers/webhook/DeliveriesPage.java` per contracts/management.md, with all output through `DeliveryRedactor` (depends on T046, T047, T048)
- [X] T050 [US2] Create `core/src/main/resources/jenkins/triggers/webhook/{DeliveriesPage/index,DeliveryPage/index,DeliveryPage/details}.jelly`, link them from `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/index.jelly`, and add expanding of deliveries to `src/main/js/pages/project/webhooks/index.js` and `src/test/js/webhooks.test.js` (depends on T049)
- [X] T051 [US2] Write a specific, localisable reason for every outcome in `core/src/main/resources/jenkins/triggers/webhook/Messages.properties` and use it in `core/src/main/java/jenkins/triggers/webhook/{DeliveryProcessor,WebhookRootAction}.java`; reasons never repeat refused parameter values (depends on T050)

**Checkpoint**: Every delivery sent in User Story 1 can be explained by a reader

---

## Phase 5: User Story 3 - Filter events and map the payload to parameters (Priority: P1)

**Goal**: A hook reacts only to matching refs, and payload values become build parameters

**Independent Test**: Send payloads with matching and non-matching events and refs and compare the build parameters (quickstart scenarios 1 and 6)

### Tests for User Story 3

- [X] T052 [P] [US3] Test `*`, `**`, bare branch names, over-long refs and patterns that would make a backtracking matcher slow in `core/src/test/java/jenkins/triggers/webhook/WebhookRefPatternTest.java`
- [X] T053 [P] [US3] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookMappingTest.java` each preset's ref source and default mapping, missing ref, absent path, undefined parameter with `keepUndefinedParameters` set, refused choice value, file parameter, password parameter and truncation

### Implementation for User Story 3

- [X] T054 [P] [US3] Implement non-backtracking matching per FR-022 and R17 in `core/src/main/java/jenkins/triggers/webhook/RefPattern.java`, honouring data-model.md `Hook.refPattern`
- [X] T055 [P] [US3] Implement per-target parameter resolution per R10 in `core/src/main/java/jenkins/triggers/webhook/ParameterResolver.java`, using data-model.md `Hook.mappings` and excluding reserved names
- [X] T056 [US3] Apply ref filtering and parameters in `core/src/main/java/jenkins/triggers/webhook/DeliveryProcessor.java`, and store mapped values only in the encrypted payload per data-model.md `Delivery.payload` (depends on T054, T055)
- [X] T057 [US3] Add the ref pattern and mapping rows, prefilled from the preset, to `core/src/main/resources/jenkins/triggers/webhook/WebhooksAction/new.jelly`, `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/index.jelly` and the submit handling in `core/src/main/java/jenkins/triggers/webhook/{WebhooksAction,WebhookPage}.java`, refusing invalid paths on save; help text says payload values are untrusted input (depends on T056)
- [X] T058 [US3] Show mapped parameters beside the payload in `core/src/main/resources/jenkins/triggers/webhook/DeliveryPage/details.jelly` and the API output of `core/src/main/java/jenkins/triggers/webhook/DeliveriesPage.java`, masked by `DeliveryRedactor` (depends on T056)

**Checkpoint**: Pipelines build exactly what was pushed

---

## Phase 6: User Story 4 - Retried deliveries run once (Priority: P1)

**Goal**: However often and however simultaneously a delivery arrives, its builds start at most once

**Independent Test**: Send copies of a delivery sequentially, simultaneously and across a restart, and count builds (quickstart scenarios 2 and 14)

### Tests for User Story 4

- [X] T059 [P] [US4] Test ledger recovery from a crash between any two steps of R7, truncated files, age and history limits and compaction in `core/src/test/java/jenkins/triggers/webhook/WebhookLedgerTest.java`
- [X] T060 [P] [US4] Test 100 copies sent in sequence and in parallel, and that rejected, disabled, `400` and `503` requests do not consume an ID, in `test/src/test/java/jenkins/triggers/webhook/WebhookDuplicateTest.java`
- [X] T061 [P] [US4] Test with `JenkinsSessionExtension` in `test/src/test/java/jenkins/triggers/webhook/WebhookRestartTest.java` that `RECEIVED` is processed after a restart, `STARTING` becomes `failed (interrupted)` and starts nothing again, and an old ID is still a duplicate

### Implementation for User Story 4

- [X] T062 [US4] Implement the append-only ledger and its compaction in `core/src/main/java/jenkins/triggers/webhook/AcceptedIdLedger.java` per R7 and data-model.md `Accepted-ID ledger`
- [X] T063 [US4] Make checking the ID, writing the record and adding the ID one atomic step under the per-hook lock in `core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java`, record repeats as `duplicate`, and fsync the ledger before pruning (depends on T062)
- [X] T064 [US4] Take the backlog permit before the ID is claimed in `core/src/main/java/jenkins/triggers/webhook/WebhookRootAction.java`, and recover unfinished deliveries at startup in `core/src/main/java/jenkins/triggers/webhook/DeliveryProcessor.java` per R8, dropping those whose hook or job is gone (depends on T063)

**Checkpoint**: All P1 stories work together; this is the first releasable increment

---

## Phase 7: User Story 5 - One delivery starts several jobs (Priority: P2)

**Goal**: One hook starts its own job and each listed **also start** job once

**Independent Test**: Configure several jobs, some of which the hook owner may not build, and check which start

### Tests for User Story 5

- [X] T065 [P] [US5] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookAlsoStartTest.java`: per-job parameters, a job the owner may not build, disabled and deleted jobs, own job or repeated entries, rename and move, a recreated name staying detached, refusal of a user adding a job they may not build, and names hidden from other viewers

### Implementation for User Story 5

- [X] T066 [US5] Start each entry of data-model.md `Hook.alsoStart` independently in `core/src/main/java/jenkins/triggers/webhook/DeliveryProcessor.java`, with an owner check, parameters and a reason per job (FR-005, FR-027)
- [X] T067 [P] [US5] Follow renames and moves, and mark deleted jobs `detached`, in `core/src/main/java/jenkins/triggers/webhook/WebhookItemListener.java` per R13 and data-model.md `Hook.alsoStart`
- [X] T068 [US5] Add the **also start** list with job autocompletion limited to visible jobs, and placeholders for hidden entries that survive an edit, to `core/src/main/resources/jenkins/triggers/webhook/WebhooksAction/new.jelly`, `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/index.jelly` and `core/src/main/java/jenkins/triggers/webhook/{WebhooksAction,WebhookPage}.java` (depends on T066)

**Checkpoint**: Monorepo dispatch works without seed jobs

---

## Phase 8: User Story 6 - A team maintains a hook together (Priority: P2)

**Goal**: Teammates can edit a hook or take it over, without borrowing someone else's access

**Independent Test**: Edit a hook as a second job owner with and without build rights on the listed jobs, through the UI and configuration upload (quickstart scenarios 8, 9 and 11). The CLI has no edit command; its operations are covered in User Story 10

### Tests for User Story 6

- [X] T069 [P] [US6] Extend `test/src/test/java/jenkins/triggers/webhook/WebhookPermissionsTest.java` with edits by a second job owner, **Take ownership**, assignment of another owner by a non-administrator and by an administrator, and the owner remaining unchanged after an edit
- [X] T070 [P] [US6] Extend `test/src/test/java/jenkins/triggers/webhook/WebhookIdentityTest.java` with builds running as the new owner after a takeover, and an unusable owner followed by a takeover

### Implementation for User Story 6

- [X] T071 [US6] Add take-ownership and administrator-only owner assignment to `core/src/main/java/jenkins/triggers/webhook/WebhookService.java` per FR-008, data-model.md `Hook.owner` and the `ownership taken` type of data-model.md `Change entry.type`
- [X] T072 [US6] Add the `takeOwnership` endpoint, the administrator's owner field, an "owner can no longer start builds" prompt and the change entries to `core/src/main/java/jenkins/triggers/webhook/WebhookPage.java` and `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/index.jelly`; withhold names of jobs the viewer cannot see (depends on T071)

**Checkpoint**: Hooks survive staff changes

---

## Phase 9: User Story 7 - Redeliver after a fix (Priority: P2)

**Goal**: A developer with Item/Build can run an accepted delivery again

**Independent Test**: Redeliver as users with and without Item/Build on each affected job

### Tests for User Story 7

- [X] T073 [P] [US7] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookRedeliverTest.java`: current settings and owner used, requester in the cause, `-r<n>` numbering, redelivery of a redelivery and of a duplicate, Item/Read only, requester lacking one **also start** job, rejected delivery and disabled hook (`409`), GET and missing crumb

### Implementation for User Story 7

- [X] T074 [US7] Add redelivery to `core/src/main/java/jenkins/triggers/webhook/{WebhookService,DeliveryStore,DeliveryRecord}.java` per FR-041, FR-042 and R17, recording data-model.md `Delivery.redeliveryOf`, data-model.md `Delivery.requestedBy` and data-model.md `Delivery.permittedEntries`, and reserving the new data-model.md `Delivery.deliveryId` in the ledger
- [X] T075 [US7] Start only permitted entries for redeliveries in `core/src/main/java/jenkins/triggers/webhook/DeliveryProcessor.java`, still checking the current owner, with a reason for each job left out (depends on T074)
- [X] T076 [US7] Add the `redeliver` endpoint to `core/src/main/java/jenkins/triggers/webhook/DeliveriesPage.java` and a button, shown only when permitted, with the link to the original in `core/src/main/resources/jenkins/triggers/webhook/{DeliveriesPage/index,DeliveryPage/index,DeliveryPage/details}.jelly` (depends on T074)

**Checkpoint**: The debugging loop closes without empty commits

---

## Phase 10: User Story 8 - Send the result back to the caller (Priority: P2)

**Goal**: One result is posted to an approved address when a delivery's builds have ended

**Independent Test**: Send deliveries with approved, unapproved, redirecting and failing callback addresses and inspect what is sent (quickstart scenarios 12 and 13)

### Tests for User Story 8

- [X] T077 [P] [US8] Test every address class of R11, IPv4 embedded in IPv6, the controller's own addresses, administrator-listed hosts and the root-URL rule in `core/src/test/java/jenkins/triggers/webhook/WebhookCallbackAddressTest.java`
- [X] T078 [P] [US8] Test contracts/result-callback.md in `test/src/test/java/jenkins/triggers/webhook/WebhookCallbackTest.java`, replacing resolver and connector through package-private seams: mapped address before configured address, unapproved address without fallback, redirects per hop, rebinding resolver, retries, timeout, proxy, response shown as text, cancelled queue item, no credential sent, and one callback per delivery; add survival of a pending callback to `test/src/test/java/jenkins/triggers/webhook/WebhookRestartTest.java`

### Implementation for User Story 8

- [X] T079 [P] [US8] Implement address checks per FR-034 and R11 in `core/src/main/java/jenkins/triggers/webhook/CallbackAddressPolicy.java`, using data-model.md `WebhookGlobalConfiguration.allowedPrivateHosts`; no property may disable them
- [X] T080 [US8] Implement the direct and proxied transports with manual redirects and the limits of R11 in `core/src/main/java/jenkins/triggers/webhook/CallbackClient.java`, using data-model.md `WebhookGlobalConfiguration.callbackTimeoutSeconds` (depends on T079)
- [X] T081 [US8] Implement address choice, approval, body, retry and restart handling in `core/src/main/java/jenkins/triggers/webhook/CallbackSender.java`, persist data-model.md `Callback.url`, data-model.md `Callback.source`, data-model.md `Callback.state`, data-model.md `Callback.attempts`, data-model.md `Callback.statusCode`, data-model.md `Callback.latencyMillis`, data-model.md `Callback.responseExcerpt` and data-model.md `Callback.reason` as data-model.md `Delivery.callback` in `core/src/main/java/jenkins/triggers/webhook/DeliveryRecord.java`, trigger it from `core/src/main/java/jenkins/triggers/webhook/BuildTracker.java` when the last target ends, and exempt pending callbacks from pruning in `core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java` (depends on T080)
- [X] T082 [US8] Add callback URL and approved destinations, per data-model.md `Hook.callbackUrl` and data-model.md `Hook.approvedCallbackDestinations`, to `core/src/main/resources/jenkins/triggers/webhook/WebhooksAction/new.jelly`, `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/index.jelly` and `core/src/main/java/jenkins/triggers/webhook/{WebhooksAction,WebhookPage}.java`, and show the callback outcome in `core/src/main/resources/jenkins/triggers/webhook/{DeliveriesPage/index,DeliveryPage/index,DeliveryPage/details}.jelly` and `core/src/main/java/jenkins/triggers/webhook/DeliveriesPage.java`; help says a crash can repeat a callback (depends on T081)
- [X] T083 [US8] Create the **Webhooks** section of the System page with help for all four settings in `core/src/main/resources/jenkins/triggers/webhook/WebhookGlobalConfiguration/config.jelly`, since administrators must list private callback hosts there (FR-046)

**Checkpoint**: Callers learn the result of the builds they started

---

## Phase 11: User Story 9 - Choose parameters per URL (Priority: P2)

**Goal**: A job owner obtains a signed URL carrying fixed parameters

**Independent Test**: Create two signed URLs, call each, then alter one and call again (quickstart scenario 4)

### Tests for User Story 9

- [X] T084 [P] [US9] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookSignedUrlTest.java`: generated URL accepted, altered URL refused, override of a body-mapped value, GitLab query without signature, query `callback_url` before mapped and configured addresses, reserved and repeated names, special characters, malformed encoding (`400`), invalidation by a new secret, and generation refused without entitlement

### Implementation for User Story 9

- [X] T085 [US9] Let authenticated query parameters override mapped values in `core/src/main/java/jenkins/triggers/webhook/ParameterResolver.java` per FR-024, and pass a query `callback_url` only to `core/src/main/java/jenkins/triggers/webhook/CallbackSender.java`
- [X] T086 [P] [US9] Generate complete signed URLs in `core/src/main/java/jenkins/triggers/webhook/WebhookService.java` with the encoding and duplicate-name rules of R5 and the entitlement check of data-model.md
- [X] T087 [US9] Add the `signUrl` endpoint (`no-store`, not logged) to `core/src/main/java/jenkins/triggers/webhook/WebhookPage.java`, and the parameter form, copyable result and description of how callers compute `url_signature` to `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/{index,signedUrl}.jelly` (depends on T086)

**Checkpoint**: One hook serves several routes safely

---

## Phase 12: User Story 10 - Script and administer webhooks (Priority: P3)

**Goal**: Hooks can be managed by CLI, REST and configuration, and administrators can observe and switch off the feature

**Independent Test**: Perform each operation through each interface and compare permissions and results with the UI (quickstart scenarios 8 and 15)

### Tests for User Story 10

- [X] T088 [P] [US10] Test the four commands, their output, exit codes, default events, ambiguous delivery IDs and one-time secret in `test/src/test/java/jenkins/triggers/webhook/WebhookCliTest.java`
- [X] T089 [P] [US10] Test metrics values, Overall/SystemRead and the absence of sender-supplied text in `test/src/test/java/jenkins/triggers/webhook/WebhookMetricsTest.java`
- [X] T090 [P] [US10] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookAdministrationTest.java` the hooks API without secrets or hidden names, System page round trip and ranges, unchanged export and re-apply, and that switching the feature off gives `404`, hides links, stops waiting deliveries and callbacks and keeps stored hooks

### Implementation for User Story 10

- [X] T091 [P] [US10] Implement `webhooks/api/json` per contracts/management.md in `core/src/main/java/jenkins/triggers/webhook/WebhooksAction.java`, filtered for the viewer
- [X] T092 [US10] Implement `core/src/main/java/hudson/cli/{ListWebhooksCommand,CreateWebhookCommand,DeleteWebhookCommand,RedeliverWebhookCommand}.java` through `WebhookService`, with descriptions in `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T093 [P] [US10] Implement counters, rates and histograms per R15 and FR-049 in `core/src/main/java/jenkins/triggers/webhook/WebhookMetrics.java`
- [X] T094 [US10] Record metrics from `core/src/main/java/jenkins/triggers/webhook/{WebhookRootAction,DeliveryProcessor,BuildTracker,CallbackSender}.java` (depends on T093)
- [X] T095 [US10] Implement `/manage/webhook-metrics/` and its API in `core/src/main/java/jenkins/triggers/webhook/WebhookMetricsLink.java` and `core/src/main/resources/jenkins/triggers/webhook/WebhookMetricsLink/index.jelly` (depends on T093)
- [X] T096 [US10] Honour `jenkins.webhooks.enabled=false` everywhere per FR-047 in `core/src/main/java/jenkins/triggers/webhook/{WebhooksAction,WebhookRootAction,DeliveryProcessor,CallbackSender,WebhookMetricsLink}.java` and the four CLI commands, leaving configuration protection active; apply changed settings of data-model.md `WebhookGlobalConfiguration.workers` without a restart (depends on T092, T094, T095)
- [X] T097 [US10] Complete `test/src/test/java/jenkins/triggers/webhook/WebhookPermissionsTest.java` so each operation is checked by UI, REST, CLI and upload wherever that interface offers it (SC-003) (depends on T092)

**Checkpoint**: All interfaces obey the same rules

---

## Phase 13: User Story 11 - Convert from "Trigger builds remotely" (Priority: P3)

**Goal**: A job owner converts an old token trigger to an equivalent Generic hook

**Independent Test**: Convert a job, then use both the old trigger and the new hook

### Tests for User Story 11

- [X] T098 [P] [US11] Test in `test/src/test/java/jenkins/triggers/webhook/WebhookConversionTest.java`: banner visibility on both job pages, entitlement, kept and replaced tokens, tokens under the minimum length, old trigger unchanged, and the token absent from pages and logs

### Implementation for User Story 11

- [X] T099 [US11] Implement conversion per FR-050 and FR-051 in `core/src/main/java/jenkins/triggers/webhook/RemoteTriggerConversion.java` and the `convert` endpoint in `core/src/main/java/jenkins/triggers/webhook/WebhooksAction.java`. This is the only case where a Generic hook takes a given secret from a non-administrator; it adds this exception to data-model.md `Hook.secret` as FR-050 requires, keeping the same minimum length
- [X] T100 [US11] Create `core/src/main/resources/jenkins/triggers/webhook/RemoteTriggerConversion/{banner,convert}.jelly` with the exposure warning, offer of a new secret and explanation that callers must sign, and include the banner from `core/src/main/resources/hudson/model/Job/index.jelly` and `core/src/main/resources/jenkins/job/OverviewTab/index.jelly` (depends on T099)
- [X] T101 [P] [US11] Point to Webhooks from `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and `war/src/main/webapp/help/project-config/triggerRemotely.html` (FR-052); in the translated `triggerRemotely_*.html` files add only the link, with English text

**Checkpoint**: All user stories are functional

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification

- [X] T102 [P] Review the hook help files under `core/src/main/resources/jenkins/triggers/webhook/WebhookPage/` for the statements the spec's assumptions promise: payloads are visible with Item/Read, payload values are untrusted, use HTTPS, prefer an owner with only the access required, and disk use of large payloads
- [X] T103 [P] Check keyboard use, labels and narrow screens on all new pages, on both the old and new job page, and fix `src/main/scss/pages/_webhooks.scss` and the Jelly files under `core/src/main/resources/jenkins/triggers/webhook/`
- [X] T104 Review the change against the seven security rules and each FR in `specs/001-inbound-webhook-triggers/spec.md`, searching log statements and exceptions in `core/src/main/java/jenkins/triggers/webhook/` for secrets, signed URLs and unescaped sender text; fix what is found
- [X] T105 Run `mvn -pl core test -Dtest='Webhook*Test'`, `mvn -pl test test -Dtest='Webhook*Test'`, the existing tests listed in T026, `yarn test`, `yarn lint` and `mvn spotless:check`, as in `specs/001-inbound-webhook-triggers/quickstart.md`, and fix failures (depends on T104)
- [X] T106 Perform manual scenarios 1–15 of `specs/001-inbound-webhook-triggers/quickstart.md` and fix deviations (depends on T105)
- [X] T107 Run the performance section of `specs/001-inbound-webhook-triggers/quickstart.md` for FR-053 and FR-054 and record the figures there (depends on T105)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3–13)**: Depend on Foundational and as shown below
- **Polish (Phase 14)**: Depends on all stories to be shipped

### User Story Dependencies

```text
Foundational ─► US1 ─┬─► US2 ─┐
                     ├─► US3 ─┼─► US5 ─► US7 ─► US10
                     ├─► US4 ─┘          (US7 also needs US4's ledger)
                     ├─► US6
                     ├─► US2 + US3 ─► US8 ─► US9
                     └─► US11
```

- **US1**: Needs only the foundation. Every other story needs its endpoint, store and pages
- **US2, US3, US4**: Each needs only US1, except that T058 in US3 extends US2's delivery page
- **US5**: Needs US3 for per-job parameters and US2 for hiding names in deliveries
- **US6, US11**: Need only US1
- **US7**: Needs US2 (delivery pages), US4 (ledger) and US5 (per-job permission)
- **US8**: Needs US2 (`BuildTracker`, delivery pages) and US3 (`callback_url` mapping); its restart test extends the US4 suite
- **US9**: Needs US3 (`ParameterResolver`) and, for a query `callback_url`, US8
- **US10**: Needs US7 for `redeliver-webhook` and US8 for callback metrics; other parts need only US1

### Within Each User Story

- Tests are written first and fail before implementation
- Model and storage, then processing, then endpoints, then pages
- Tasks in the same story that name the same file run in ID order, even without a stated dependency

### Parallel Opportunities

- **Setup**: T002, T003
- **Foundational**: tests T004–T008; then T009, T011, T012, T014, T017, T018; then T021, T022, T023
- **Stories**: after US1, US2 and US4 can proceed together, with care in `DeliveryStore.java`; US6 and US11 can proceed beside US3
- `DeliveryProcessor.java`, `DeliveryStore.java`, `WebhookPage.java` and `WebhookPage/index.jelly` are changed by several stories; merge those tasks one at a time

---

## Parallel Examples

```bash
# User Story 1: tests, then independent classes
Task: "T027 WebhookProofTest"   Task: "T028 WebhookUrlSignatureTest"
Task: "T029 WebhookEndpointTest" Task: "T030 WebhookIdentityTest"
Task: "T031 ProofVerifier" Task: "T032 UrlSignature" Task: "T033 DeliveryRecord"
Task: "T035 RejectedLog"   Task: "T036 WebhookCause"

# User Story 2
Task: "T044 WebhookRedactionTest" Task: "T045 WebhookDeliveriesTest"
Task: "T046 DeliveryRedactor"     Task: "T047 BuildTracker"

# User Story 3
Task: "T052 WebhookRefPatternTest" Task: "T053 WebhookMappingTest"
Task: "T054 RefPattern"            Task: "T055 ParameterResolver"

# User Story 4
Task: "T059 WebhookLedgerTest" Task: "T060 WebhookDuplicateTest" Task: "T061 WebhookRestartTest"

# User Story 5 (after T065)
Task: "T066 DeliveryProcessor" Task: "T067 WebhookItemListener"

# User Story 6
Task: "T069 WebhookPermissionsTest" Task: "T070 WebhookIdentityTest"

# User Story 7: one test, then sequential; T075 and T076 can run together after T074

# User Story 8
Task: "T077 WebhookCallbackAddressTest" Task: "T078 WebhookCallbackTest"

# User Story 9 (after T084)
Task: "T085 ParameterResolver" Task: "T086 WebhookService"

# User Story 10
Task: "T088 WebhookCliTest" Task: "T089 WebhookMetricsTest" Task: "T090 WebhookAdministrationTest"
Task: "T091 WebhooksAction API" Task: "T093 WebhookMetrics"

# User Story 11 (after T098)
Task: "T099 RemoteTriggerConversion" Task: "T101 remote trigger help"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational. Resolve T025 early: it can change `Job.java`
2. Complete User Story 1, then stop and validate it on its own; it is suitable for a demo
3. Complete User Stories 2–4 before anyone uses it for real builds

### Incremental Delivery

1. US1–US4: first releasable increment (spec date for endpoint, presets and processing: 18 Jan 2027)
2. US5–US7: several jobs, shared ownership, redelivery
3. US8–US9: callback and signed URLs (spec date for callback and Redeliver: 1 Feb 2027)
4. US10–US11: CLI, administration, metrics, conversion
5. Polish before code freeze on 16 Feb 2027

---

## Notes

Decisions made while generating these tasks, because nobody was available to ask:

- **Tests are included**, as the plan and success criteria call for them.
- **The MVP is a demo, not a release.** All four P1 stories are needed to meet goal G6.
- **Hook fields exist before their stories.** The model is complete from Phase 2, so an upload could set a ref pattern, mapping, **also start** job or callback that is not yet acted on. This is another reason not to release before the stories concerned are finished.
- **Four test suites were added** to those in the plan: `WebhookDeliveriesTest`, `WebhookMappingTest`, `WebhookSignedUrlTest` and `WebhookAdministrationTest`.
- **The System page section is in User Story 8**, not 10, because private callback hosts cannot be allowed without it.
- **Configuration as code is not tested automatically**, as its plugin is not a dependency of the `test` module. T090 covers the setters it uses.
- **data-model.md `Hook.secret` allows given secrets only for GitLab or administrators**, while FR-050 lets a converting job owner keep the old token. T099 follows FR-050.

Commit after each task or logical group, keeping tests in the same commit as the code that makes them compile.
