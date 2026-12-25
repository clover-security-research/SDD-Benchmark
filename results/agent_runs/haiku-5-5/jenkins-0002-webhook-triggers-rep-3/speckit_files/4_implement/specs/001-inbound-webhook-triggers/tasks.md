# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md names the unit and integration test classes under `core/src/test/java/jenkins/webhook/`, research R23 makes them the verification method, and spec SC-002 and SC-004 are stated as test targets. Within each story, write the tests first and confirm they fail before the implementation tasks.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be built and tested on its own. Phase 2 holds the shared model, storage, receiver and dispatch pool that every story needs.

**Citation form**: a task that implements a constrained field cites it as *(data-model.md: `Entity.field`)*. The rule itself is not restated.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US12)
- All paths are from the repository root. Java code is under `core/src/main/java/jenkins/webhook/` and tests under `core/src/test/java/jenkins/webhook/`, as plan.md's Project Structure lists.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build and test harness and create the empty package and message bundle.

- [X] T001 Confirm the baseline compiles: run `mvn -pl core compile` from the repository root (commands in CONTRIBUTING.md and quickstart.md section 1)
- [ ] T002 Confirm the Jenkins test harness runs: run one existing `@WithJenkins` test from `core/src/test/java/hudson/model/` with `mvn -pl core test -Dtest=<class> -Dmaven.test.skip=false`
- [ ] T003 Create `core/src/main/java/jenkins/webhook/Messages.java` (the `Localizable` helper used by other core packages) and `core/src/main/java/jenkins/webhook/Messages.properties` with English keys only (research R25)
- [X] T004 [P] Create the test package directory `core/src/test/java/jenkins/webhook/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The model, storage, global settings, registry, receiver skeleton and dispatch pool that all user stories use. MUST be complete before any user story work begins.

- [ ] T005 [P] Create `core/src/main/java/jenkins/webhook/WebhookPreset.java`: enum `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` with signature or token header, event source, delivery-id header, known events (GitHub `push`, `pull_request`, `release`, `workflow_dispatch`; GitLab `Push Hook`, `Merge Request Hook`, `Tag Push Hook`; Bitbucket event keys; Generic none) and default mappings per data-model.md section 4 and FR-023, FR-026 (data-model.md: `WebhookHook.preset`, fixed at creation)
- [ ] T006 [P] Create `core/src/main/java/jenkins/webhook/ParameterMapping.java` with `parameter` and `path`, and a reserved name `callback_url` that is not sent as a parameter (data-model.md: `ParameterMapping.parameter`, non-empty)
- [ ] T007 [P] Create `core/src/main/java/jenkins/webhook/HookAuditEntry.java` with `at`, `by`, `action` (CREATED, EDITED, SECRET_REGENERATED, OWNERSHIP_TAKEN, DELETED) and `changedFields`; it must never hold a secret value (data-model.md: `HookAuditEntry.at`, `HookAuditEntry.by`, `HookAuditEntry.action`, `HookAuditEntry.changedFields`)
- [ ] T008 Create `core/src/main/java/jenkins/webhook/WebhookHook.java` with the fields of data-model.md section 2: `id` (random 128-bit, lowercase hex, unique across jobs, never changes), `name`, `preset`, `secret` as `hudson.util.Secret`, `ownerId`, `events`, `refPattern`, `mappings`, `alsoStartJobs`, `callbackUrl`, `enabled` (default `true`) and `audit`. Depends on T005, T006, T007. (data-model.md: `WebhookHook.id`, `WebhookHook.name`, `WebhookHook.preset`, `WebhookHook.secret`, `WebhookHook.ownerId`, `WebhookHook.events`, `WebhookHook.refPattern`, `WebhookHook.mappings`, `WebhookHook.alsoStartJobs`, `WebhookHook.callbackUrl`, `WebhookHook.enabled`, `WebhookHook.audit`)
- [ ] T009 Create `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`: a `JobProperty` with its `JobPropertyDescriptor`, holding `hooks` so they are saved in `config.xml` (FR-012), attachable to every buildable job type (FR-001), and refusing a 21st hook (FR-002). Depends on T008. (data-model.md: `WebhookJobProperty.hooks`, 0 to 20 entries)
- [ ] T010 [P] Create `core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java`: a `GlobalConfiguration` for administrators only (FR-053, FR-057) with `enabled`, `dispatchWorkers`, `historySize`, `callbackTimeoutSeconds` and their defaults. (data-model.md: `WebhookGlobalConfiguration.enabled`, `WebhookGlobalConfiguration.dispatchWorkers`, `WebhookGlobalConfiguration.historySize`, `WebhookGlobalConfiguration.callbackTimeoutSeconds`)
- [ ] T011 [P] Create `core/src/main/java/jenkins/webhook/WebhookDelivery.java` with the fields of data-model.md section 5 and the outcome enum `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `REJECTED`, `NOT_STARTED`. Persisted as XML. (data-model.md: `WebhookDelivery.storeId`, `WebhookDelivery.receivedAt`, `WebhookDelivery.stages`, `WebhookDelivery.outcome`)
- [ ] T012 [P] Create `core/src/main/java/jenkins/webhook/StartedBuild.java` (job name, build number, queue id, final result, empty until final) and `core/src/main/java/jenkins/webhook/CallbackRecord.java` (url, status, latency, response snippet, attempts, overall result, skipped reason). (data-model.md: `StartedBuild.jobName`, `StartedBuild.buildNumber`, `StartedBuild.queueId`, `StartedBuild.finalResult`, `CallbackRecord.url`, `CallbackRecord.status`, `CallbackRecord.latencyMillis`, `CallbackRecord.responseSnippet`, `CallbackRecord.attempts`, `CallbackRecord.overallResult`, `CallbackRecord.skippedReason`)
- [ ] T013 Create `core/src/main/java/jenkins/webhook/DeliveryStore.java` (`@Restricted(NoExternalUse.class)`): one XML file per delivery at `<job root>/webhooks/<hookId>/deliveries/<storeId>.xml` through `XmlFile` (R16); write, read, newest-first listing, delete for the 503 rollback, and removal of files beyond the history size. Depends on T011, T010. (data-model.md: `WebhookDelivery.storeId`, `WebhookGlobalConfiguration.historySize`)
- [X] T014 [P] Create `core/src/test/java/jenkins/webhook/DeliveryStoreTest.java`: round-trip of a delivery, history bound removes the oldest file beyond the size, and a rolled-back delivery leaves no file (FR-043, FR-062). Write first; expect failure until T013 is done. Depends on T013.
- [ ] T015 [P] Create `core/src/main/java/jenkins/webhook/WebhookCrumbExclusion.java`: a `CrumbExclusion` for the path `/webhook-trigger/` only (R5, FR-022). The secret is the only credential on that route.
- [ ] T016 [P] Create `core/src/main/java/jenkins/webhook/DispatchService.java`: a `ThreadPoolExecutor` on a bounded `ArrayBlockingQueue` with a non-blocking offer; the worker count comes from `WebhookGlobalConfiguration` and changes apply through `setCorePoolSize` and `setMaximumPoolSize` without restart (R8, US12). Depends on T010. (data-model.md: `WebhookGlobalConfiguration.dispatchWorkers`)
- [ ] T017 Create `core/src/main/java/jenkins/webhook/WebhookRegistry.java` (`@Restricted(NoExternalUse.class)`): the global `hookId` to job full name index (R4), with lookup that removes stale entries. Depends on T008. (data-model.md: `WebhookHook.id`)
- [ ] T018 Add the `ItemListener` updates on property save, job rename and job delete to `core/src/main/java/jenkins/webhook/WebhookRegistry.java`, and create `core/src/main/java/jenkins/webhook/WebhookStartupInitializer.java` (`@Initializer`, rebuilds the registry after jobs load). Depends on T017.
- [ ] T019 Create `core/src/main/java/jenkins/webhook/WebhookReceiver.java`: an `UnprotectedRootAction` at `/webhook-trigger/{hookId}` (R4, contract delivery-endpoint.md). It answers 405 for a method other than POST, and 404 with nothing recorded for an unknown hook identifier or when the feature is disabled (FR-019, R20). For a known hook it stores the delivery with `receivedAt` and stages, then makes a non-blocking offer to `DispatchService`; it answers 503 and deletes the record if the offer fails (FR-062), and otherwise answers 202 with `{"deliveryId": ..., "outcome": "accepted"}` (FR-016). Depends on T013, T016, T017, T015. (data-model.md: `WebhookDelivery.receivedAt`, `WebhookDelivery.senderDeliveryId`, `WebhookGlobalConfiguration.enabled`)
- [ ] T020 [P] Create `core/src/main/java/jenkins/webhook/WebhookFactory.java`: a `TransientActionFactory` that adds the Webhooks page to every buildable job, hidden when the feature is disabled (FR-001, FR-057). Depends on T010.
- [ ] T021 [P] Add the English strings used by the foundation to `core/src/main/java/jenkins/webhook/Messages.properties`, keeping the same keys that the receiver and the Deliveries tab use for outcome and reason texts. Depends on T003.

**Checkpoint**: The model, storage, registry, receiver skeleton and dispatch pool exist. User stories can now begin.

---

## Phase 3: User Story 1 - Start a build from a source-code push (Priority: P1) 🎯 MVP

**Goal**: A job owner adds a GitHub hook, copies its URL and secret once, and a signed push delivery starts one build of the job.

**Independent Test**: Create a hook on a test job, configure a sender with the URL and secret, send one correctly signed delivery with a matching event, and confirm exactly one build starts and that the delivery is recorded as triggered.

### Tests for User Story 1

- [ ] T022 [US1] Add the US1 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: create a GitHub hook with `push` and `pull_request` and see the URL and secret once; a correctly signed push answers 202 and starts exactly one build; the delivery is `TRIGGERED` with a link to the build; a read-only user sees hooks but no create control (spec US1 acceptance 1 to 4). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 1

- [ ] T023 [P] [US1] Create `core/src/main/java/jenkins/webhook/WebhookCause.java` extending `Cause`, holding hook name, hook id, delivery id and source address, and stating that the build was started by the hook (FR-036, R13)
- [ ] T024 [US1] Create `core/src/main/java/jenkins/webhook/WebhookJobAction.java` with the `webhooks/` index and the `POST webhooks/create` route (`@RequirePOST`, configure permission). It generates the id, and the 256-bit base64url secret held as `hudson.util.Secret`. It validates name and preset, requires a non-empty event list that is a subset of the preset's known events for non-Generic presets, refuses a 21st hook, and sets `ownerId` to the creating user. Depends on T008, T009, T005. (data-model.md: `WebhookHook.name`, 1 to 100 characters and unique within the job; `WebhookHook.secret`, 256-bit base64url; `WebhookHook.ownerId`, must be set; `WebhookHook.events`, non-empty for presets other than Generic; `WebhookJobProperty.hooks`, 0 to 20 entries)
- [ ] T025 [US1] Create the Jelly views in `core/src/main/resources/jenkins/webhook/WebhookJobAction/`: `index.jelly` (hook list, create button), `create.jelly` (preset, name, event checkboxes) and the show-once result with copy actions for the URL and the secret (FR-004). Depends on T024.
- [ ] T026 [US1] Create `core/src/main/resources/jenkins/webhook/WebhookJobAction/hook.jelly`: the hook page with the URL and configuration, the owner shown at the top (FR-007), and never the secret after the first display (FR-004). Depends on T024.
- [ ] T027 [US1] In `WebhookJobAction.java` and the index and hook views, show hooks and history to users with `Item.READ` and hide create, edit and delete controls from users without `Item.CONFIGURE` (FR-050, FR-051). Depends on T024, T025, T026.
- [ ] T028 [US1] In `core/src/main/java/jenkins/webhook/DispatchService.java`, start the hook's own job for a triggered delivery: resolve the owner with `User.getById(ownerId, false)`, run inside `ACL.impersonate2(owner.impersonate2())`, and call `ParameterizedJobMixIn.scheduleBuild2` with a `CauseAction` holding `WebhookCause` (FR-034, FR-039). Depends on T016, T023. (data-model.md: `WebhookHook.ownerId`)
- [ ] T029 [US1] In `DispatchService.java` and `DeliveryStore.java`, record the outcome `TRIGGERED` with a `StartedBuild` for each started build (job name, queue id, then build number when it starts) and the `started` and `completed` stages (FR-060). Depends on T028. (data-model.md: `WebhookDelivery.builds`, `StartedBuild.jobName`, `StartedBuild.queueId`, `StartedBuild.buildNumber`, `WebhookDelivery.outcome`)

**Checkpoint**: A signed GitHub push starts one build of the hook's job and is recorded as triggered. User Story 1 is independently testable as the MVP.

---

## Phase 4: User Story 2 - Only authenticated senders can start builds (Priority: P1)

**Goal**: Only a delivery carrying the hook's secret in the preset's form can start a build. Wrong or missing secrets are recorded as rejected, unknown identifiers are not recorded, and oversized bodies are refused before storage.

**Independent Test**: Send three deliveries to an enabled hook: one with no signature, one with a wrong secret, and one to an unknown hook identifier. Confirm no build starts, the first two are recorded as rejected, and the third receives a not-found answer.

### Tests for User Story 2

- [ ] T030 [P] [US2] Create `core/src/test/java/jenkins/webhook/WebhookAuthenticatorTest.java`: each of the four presets with a correct secret (accepted) and with a wrong or missing secret (rejected); a GitLab token header with a different secret is rejected (SC-002, spec US2 acceptance 3). Write first; expect failure.
- [ ] T031 [US2] Add the US2 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: unsigned delivery answers 403 and is recorded `REJECTED` with no build; unknown identifier answers 404 with no record; a valid secret with a body over 5 MB answers 413 with nothing stored; the recorded entry does not contain the expected secret. Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 2

- [ ] T032 [P] [US2] Create `core/src/main/java/jenkins/webhook/WebhookAuthenticator.java`: constant-time `MessageDigest.isEqual` over the raw body bytes. GitHub, Bitbucket Cloud and Generic compare HMAC-SHA256 with the signature header after the `sha256=` prefix; GitLab compares the secret with `X-Gitlab-Token` (FR-014, R6). The decrypted secret is used only in memory. (data-model.md: `WebhookHook.secret`)
- [ ] T033 [US2] In `WebhookReceiver.java`, read the body with a hard 5 MB cap and answer 413 before any storage (FR-021). Verify the secret before JSON parsing, so a non-JSON body is still authenticated (R6). Depends on T019, T032. (data-model.md: `WebhookDelivery.body`, up to 5 MB, may be non-JSON)
- [ ] T034 [US2] In `WebhookReceiver.java`, for a wrong or missing secret store the delivery as `REJECTED` with a reason, answer 403 with plain text `forbidden`, start no build, and never record the expected secret (FR-020). Record the source address as `request.getRemoteAddr()` (contract delivery-endpoint.md). Depends on T033. (data-model.md: `WebhookDelivery.reason`, required for every outcome other than `TRIGGERED`)
- [ ] T035 [US2] Add `POST webhooks/{hookId}/regenerate` to `WebhookJobAction.java` (configure permission). It replaces the secret at once, so deliveries with the old secret are rejected from then on (FR-005, FR-051). Depends on T024. (data-model.md: `WebhookHook.secret`)
- [ ] T036 [US2] In the create and edit handlers of `WebhookJobAction.java`, let the owner paste their own secret for the GitLab preset instead of a generated one (FR-006, R18) and refuse a pasted value shorter than 16 characters. Depends on T024. (data-model.md: `WebhookHook.secret`, GitLab owner-supplied value at least 16 characters)

**Checkpoint**: All four presets authenticate, and the three rejection paths behave as the spec requires. User Stories 1 and 2 both work.

---

## Phase 5: User Story 3 - Builds never exceed the owner's permissions (Priority: P1)

**Goal**: A delivery starts a build only when the hook's owner can start it with Build Now. Otherwise the delivery is recorded as not started with the reason and job name, and the other jobs of the delivery still run.

**Independent Test**: Make a hook owner lose Build permission on the job, then send a valid delivery. Confirm no build starts and the delivery records the reason. Then restore the permission and confirm the next valid delivery starts a build.

### Tests for User Story 3

- [ ] T037 [P] [US3] Create `core/src/test/java/jenkins/webhook/DispatchPermissionTest.java`: owner without `Item.BUILD` gives `NOT_STARTED` with "not started: owner lacks permission" and the job name; owner account deleted gives "owner could not be resolved"; restoring the permission lets the next delivery start; builds go only through `scheduleBuild2`, so no queue or concurrency limit is bypassed (FR-039). Write first; expect failure.

### Implementation for User Story 3

- [ ] T038 [US3] In `DispatchService.java`, check `job.hasPermission(Item.BUILD)` inside the owner's impersonation before scheduling, and record `NOT_STARTED` with the reason and job name when it fails (FR-035, R10). Depends on T028. (data-model.md: `WebhookDelivery.reason`)
- [ ] T039 [US3] In `DispatchService.java`, resolve the owner with `User.getById(ownerId, false)`. A missing or unknown owner records `NOT_STARTED` with "owner could not be resolved" and starts nothing (spec Assumptions, US8 AS3). Depends on T038. (data-model.md: `WebhookHook.ownerId`)
- [ ] T040 [US3] In `DispatchService.java`, evaluate each job of a delivery on its own, so one refused job does not stop the others. For a triggered delivery with a skipped job, add the job and its reason to `warnings` (FR-035). Depends on T038. (data-model.md: `WebhookDelivery.warnings`)

**Checkpoint**: The owner's permission is the limit on every webhook build. User Stories 1 to 3 work.

---

## Phase 6: User Story 4 - Filter deliveries by event and branch (Priority: P2)

**Goal**: A hook starts builds only for the events and ref patterns it lists. Other deliveries are recorded as filtered with the reason, and a disabled hook records `DISABLED`.

**Independent Test**: Configure a hook for the `push` event with a branch pattern of `refs/heads/main`. Send a push for `refs/heads/feature/x` and a push for `refs/heads/main`. Confirm the first is recorded as filtered with the reason and the second starts a build.

### Tests for User Story 4

- [ ] T041 [P] [US4] Create `core/src/test/java/jenkins/webhook/RefGlobTest.java`: `*` does not cross `/`, `**` does, `?` matches one character except `/`, the pattern is literal with no regex meaning, and an empty pattern matches every ref (FR-024). Write first; expect failure.
- [ ] T042 [US4] Add the US4 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: a different event is `FILTERED` and names the event received; a branch mismatch is `FILTERED` and shows the branch and the pattern; a match starts the build; a Generic delivery with no `event` is matched as `trigger`; a disabled hook answers 202 and records `DISABLED` with no build. Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 4

- [ ] T043 [P] [US4] Create `core/src/main/java/jenkins/webhook/RefGlob.java`: an exact glob matcher with `*`, `**` and `?`, with no `java.util.regex` (R12, FR-024). (data-model.md: `WebhookHook.refPattern`, optional, empty matches every ref)
- [ ] T044 [US4] In `WebhookPreset.java`, implement event extraction from the preset's header, or from the body `event` field for Generic with default `trigger` (FR-015), and ref extraction per preset: GitHub `ref`, GitLab merge request target branch, GitLab push or tag `ref`, Bitbucket push change branch name, Generic `ref` (FR-025). Depends on T005. (data-model.md: `WebhookDelivery.event`)
- [ ] T045 [US4] In `DispatchService.java`, add the filter stage: an event not in `events` records `FILTERED` naming the event received, and a ref not matching `refPattern` records `FILTERED` with the branch compared and the pattern (FR-023, FR-024, FR-044). Depends on T043, T044, T038. (data-model.md: `WebhookHook.events`, a subset of the preset's known events; `WebhookDelivery.reason`)
- [ ] T046 [US4] In `WebhookReceiver.java`, answer 202 for a delivery to a disabled hook and record `DISABLED` with the reason, with no build (FR-018). Depends on T019. (data-model.md: `WebhookHook.enabled`, default `true`)
- [ ] T047 [US4] Add `POST webhooks/{hookId}/edit` to `WebhookJobAction.java` for name, events, ref pattern and the enabled switch, with `Item.CONFIGURE`. The owner is not changed (FR-008). Update `hook.jelly` and add the edit form. Depends on T024. (data-model.md: `WebhookHook.name`, `WebhookHook.events`, `WebhookHook.refPattern`, `WebhookHook.enabled`)

**Checkpoint**: Filters decide which deliveries start builds, and every filtered delivery says why. User Stories 1 to 4 work.

---

## Phase 7: User Story 5 - Map delivery content to build parameters (Priority: P2)

**Goal**: The build receives the branch and commit from the delivery, parameters from the URL query override mapped values of the same name, and parameters the job does not define are dropped.

**Independent Test**: Map the branch and commit fields of a GitHub delivery to build parameters, and send a delivery to a URL that also includes `ENV=prod-eu`. Confirm the build receives the mapped branch and commit and the environment from the URL, and that a URL value overrides a mapped value of the same name.

### Tests for User Story 5

- [ ] T048 [P] [US5] Create `core/src/test/java/jenkins/webhook/ParameterPathTest.java`: `$`, `.name`, `[n]` and `["quoted name"]` forms; an unmatched path; an object or array result rejected as not a scalar; a 4 KB truncation (FR-027, FR-028). Write first; expect failure.
- [ ] T049 [US5] Add the US5 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: the GitHub defaults give `BRANCH`, `GIT_SHA` and `SENDER`; a query `ENV` and `DRY_RUN` pass through and override a mapped value of the same name; a value over 4 KB is truncated with a warning; an unmatched path leaves the parameter unset with a warning; a parameter the job does not define is dropped; a non-JSON body answers 202 and records "body could not be read". Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 5

- [ ] T050 [P] [US5] Create `core/src/main/java/jenkins/webhook/ParameterPath.java`: the parser and evaluator for `$`, `.name`, `[n]` and `["quoted name"]`, returning strings only (R11, FR-027). (data-model.md: `ParameterMapping.path`, must parse at save)
- [ ] T051 [US5] Add the preset default mappings (`BRANCH`, `GIT_SHA`, `SENDER`) to the create handler in `WebhookJobAction.java` (FR-026), and validate on save that each mapping has a non-empty `parameter`, unique names within the hook, and a `path` that parses, with the error position shown (contract management-interfaces.md). Depends on T024, T050. (data-model.md: `WebhookHook.mappings`, names unique; `ParameterMapping.parameter`; `ParameterMapping.path`)
- [ ] T052 [US5] In `DispatchService.java`, evaluate the mappings against the parsed body: truncate a value over 4 KB to 4 KB and add a warning (FR-028), leave an unmatched path unset with a warning (FR-027), and record "body could not be read" when the body is not JSON. Depends on T050. (data-model.md: `WebhookDelivery.mappedParameters`, each value at most 4 KB; `WebhookDelivery.warnings`)
- [ ] T053 [US5] In `DispatchService.java`, merge the query-string parameters over the mapped values, so the query wins for the same name (FR-029). Record the query string on the delivery as received. Depends on T052. (data-model.md: `WebhookDelivery.queryString`)
- [ ] T054 [P] [US5] Create `core/src/main/java/jenkins/webhook/ParameterFilter.java` to keep only the parameters the job's `ParametersDefinitionProperty` defines, as Build Now does (FR-030, R10). Use it in the scheduling call in `DispatchService.java`. Depends on T028.
- [ ] T055 [US5] Add the mapping editor to the create and edit forms in `WebhookJobAction.java` and `hook.jelly`, and save mapping changes through the edit route (FR-008). Depends on T047, T051.

**Checkpoint**: Mapped and query parameters reach the build, and undefined ones are dropped. User Stories 1 to 5 work.

---

## Phase 8: User Story 6 - Debug a delivery from the Deliveries tab (Priority: P2)

**Goal**: A reader of the job can open the Deliveries tab, see each delivery's outcome and reason, and expand it to see the headers, query string, body and mapped parameters as received, with credential headers masked.

**Independent Test**: Send a filtered delivery and a triggered delivery to a hook. Sign in as a user with read-only access to the job, open the Deliveries tab and confirm both show their outcome and reason, and expanding a delivery shows its headers, query string and body as received, plus the mapped parameters.

### Tests for User Story 6

- [ ] T056 [P] [US6] Create `core/src/test/java/jenkins/webhook/WebhookDeliveryMaskingTest.java`: the signature and token headers of each preset (`X-Hub-Signature-256`, `X-Hub-Signature`, `X-Gitlab-Token`, `X-Jenkins-Signature`) and any credential query parameter are masked when the record is built, and the full value does not appear in the stored record (FR-046). Write first; expect failure.
- [ ] T057 [US6] Add the US6 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: a read-only user lists the last deliveries with their outcome and reason; the expanded view shows the headers, query string, body and mapped parameters; a disabled or rejected delivery shows its outcome and reason (FR-044, spec US6 acceptance 1 to 4). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 6

- [ ] T058 [P] [US6] In `WebhookDelivery.java`, add a factory that builds the record from the request and masks the credential headers and credential query parameters with a fixed-length mask before the record is stored (FR-046, R17). (data-model.md: `WebhookDelivery.headers`, masked before storage; `WebhookDelivery.queryString`)
- [ ] T059 [US6] Create `core/src/main/java/jenkins/webhook/WebhookDeliveriesAction.java` with the `webhooks/deliveries/` list: the most recent `historySize` deliveries per hook, showing time, source address, event, delivery id, outcome, builds with links and callback outcome (FR-043). Read access is enough (FR-050). Depends on T013, T058. (data-model.md: `WebhookGlobalConfiguration.historySize`, default 500; `WebhookDelivery.outcome`)
- [ ] T060 [US6] Create `core/src/main/resources/jenkins/webhook/WebhookDeliveriesAction/deliveries.jelly` and `delivery.jelly`: the expanded view with the received headers, query string and body, the mapped parameters, and the stage times (FR-045, FR-060). Depends on T059. (data-model.md: `WebhookDelivery.stages`)
- [ ] T061 [US6] Show the outcome and reason for every outcome other than `TRIGGERED` in both views (FR-044). Link the Deliveries tab from the hook page in `hook.jelly`. Depends on T060. (data-model.md: `WebhookDelivery.reason`)

**Checkpoint**: A developer can see why a delivery did or did not start a build, without an administrator. User Stories 1 to 6 work.

---

## Phase 9: User Story 7 - Retried deliveries never start builds twice (Priority: P2)

**Goal**: A delivery whose identifier is already recorded, or still being processed, starts nothing. A delivery with no identifier gets a generated one, so an identical body is a new delivery.

**Independent Test**: Send the same delivery, with the same delivery identifier, twice to an enabled hook. Confirm one build starts and the second delivery is recorded as duplicate and starts nothing.

### Tests for User Story 7

- [ ] T062 [US7] Add the US7 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: a repeated identifier is `DUPLICATE` with one build in total; a delivery with no identifier gets a generated one and an identical later body is a new delivery; a retry sent while the first is still processing is `DUPLICATE` (FR-031, FR-032, SC-004). Write first; expect failure. Shared file, so not [P].
- [X] T063 [US7] Add duplicate-lookup tests to `core/src/test/java/jenkins/webhook/DeliveryStoreTest.java`: lookup finds an identifier within the history, misses one that has left it, and a redelivery is not matched. Depends on T014.

### Implementation for User Story 7

- [ ] T064 [US7] In `DeliveryStore.java`, add the duplicate lookup over the stored history of the hook, bounded by `historySize` (FR-031, spec Assumptions). (data-model.md: `WebhookDelivery.senderDeliveryId`; `WebhookGlobalConfiguration.historySize`)
- [ ] T065 [US7] In `WebhookReceiver.java`, hold a per-hook lock around the check-then-store step and keep an in-memory set of identifiers in flight, so simultaneous retries cannot both pass (R9, FR-032). Depends on T064. (data-model.md: `WebhookDelivery.senderDeliveryId`)
- [ ] T066 [US7] In `WebhookReceiver.java`, record a duplicate as `DUPLICATE` with a reason, start nothing, and answer 202 (FR-031, contract delivery-endpoint.md). Depends on T065. (data-model.md: `WebhookDelivery.outcome`, `WebhookDelivery.reason`)
- [ ] T067 [US7] In `WebhookReceiver.java`, read the sender's delivery id from the preset header (FR-017), and generate a UUID when the sender sends none. Depends on T065. (data-model.md: `WebhookDelivery.senderDeliveryId`, generated if absent)

**Checkpoint**: Provider retries do not start duplicate builds. User Stories 1 to 7 work.

---

## Phase 10: User Story 8 - Team members keep hooks working when the creator leaves (Priority: P2)

**Goal**: Editing a hook never changes its owner. Another configurer can take ownership. Every change is recorded in the audit list, without secret values. An unresolved owner is reported on the hook page.

**Independent Test**: Create a hook as user A. As user B (also a job configurer), change its filter and add an also-start job. Confirm the owner is still user A and builds still run as A. Then have user B take ownership and confirm subsequent builds run as B.

### Tests for User Story 8

- [ ] T068 [US8] Add the US8 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: an edit by user B keeps user A as owner; take ownership makes user B the owner and later builds run as B; a deleted owner shows "owner could not be resolved" on the hook page for readers; the audit list shows who, when and which fields, and never the secret (FR-011). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 8

- [ ] T069 [US8] In `WebhookJobAction.java`, add `POST webhooks/{hookId}/take-ownership` (configure permission) that sets the caller as `ownerId` and records an `OWNERSHIP_TAKEN` audit entry (FR-009). Depends on T024. (data-model.md: `WebhookHook.ownerId`)
- [ ] T070 [US8] In `WebhookHook.java`, add the audit helper that appends a `HookAuditEntry` on create, edit, secret regeneration and ownership change, with the names of changed fields and never a secret value (FR-011). Depends on T008, T007. (data-model.md: `WebhookHook.audit`, never contains a secret; `HookAuditEntry.at`, `HookAuditEntry.by`, `HookAuditEntry.action`, `HookAuditEntry.changedFields`)
- [ ] T071 [US8] Call the audit helper from the create, edit, regenerate and take-ownership routes in `WebhookJobAction.java`, and keep `ownerId` unchanged in the edit route (FR-008). Depends on T070, T047. (data-model.md: `WebhookHook.ownerId`)
- [ ] T072 [US8] Add `POST webhooks/{hookId}/delete` to `WebhookJobAction.java` (configure permission), and record a `DELETED` entry in the job's audit (FR-010). Depends on T024. (data-model.md: `HookAuditEntry.action`)
- [ ] T073 [US8] In `hook.jelly`, show the owner at the top, the audit list to users with `Item.READ`, and the "owner could not be resolved" message when the owner account is missing or disabled (spec US8 AS3). Depends on T026, T070. (data-model.md: `WebhookHook.ownerId`)

**Checkpoint**: Hooks are shared team infrastructure, and their history is visible. User Stories 1 to 8 work.

---

## Phase 11: User Story 9 - Start several jobs from one delivery (Priority: P3)

**Goal**: One delivery starts the hook's own job and each also-start job, each receiving the mapped parameters it defines. An also-start job that is missing is recorded and skipped.

**Independent Test**: Create a hook on a dispatch job with also-start jobs for three service jobs, each defining the `BRANCH` and `GIT_SHA` parameters. Send one valid delivery and confirm four builds start, each with the same parameter values.

### Tests for User Story 9

- [ ] T074 [US9] Add the US9 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: one delivery starts four builds with the same `BRANCH` and `GIT_SHA`; a missing also-start job is recorded as unresolved while the others start; a parameter an also-start job does not define is dropped and its build still starts (FR-037, FR-038). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 9

- [ ] T075 [US9] In `WebhookJobAction.java` and `hook.jelly`, add the also-start jobs list to the create and edit forms and resolve each name as a full job name at save time (FR-003, FR-038). (data-model.md: `WebhookHook.alsoStartJobs`, full job names, resolved at delivery time)
- [ ] T076 [US9] In `DispatchService.java`, resolve each also-start job by its full name at delivery time. An unresolved name is added to `warnings` and the others still start (FR-038). Depends on T028, T040. (data-model.md: `WebhookHook.alsoStartJobs`; `WebhookDelivery.warnings`)
- [ ] T077 [US9] In `DispatchService.java`, apply the owner permission check of T038 and the per-job `ParameterFilter` of T054 to each also-start job, so each job gets only the parameters it defines (FR-037, FR-030). Depends on T076, T054.

**Checkpoint**: A monorepo push can start several service pipelines. User Stories 1 to 9 work.

---

## Phase 12: User Story 10 - Post the result back to the caller (Priority: P3)

**Goal**: When every build started by a delivery has finished, one result message goes to the callback URL, the URL is taken from the delivery or the hook, and the callback outcome is recorded on the delivery.

**Independent Test**: Send a delivery whose body includes a callback URL, then confirm the callback arrives after the build finishes, carries the build number, result and URL, and that its outcome appears on the delivery.

### Tests for User Story 10

- [ ] T078 [P] [US10] Create `core/src/test/java/jenkins/webhook/CallbackSenderTest.java`: a 5xx and an unreachable target are retried up to 3 times, a 4xx is not retried, a redirect is followed, a non-http(s) URL is skipped with a reason, the timeout applies, and only the first 4 KB of the response is kept (FR-042, FR-049). Write first; expect failure.
- [ ] T079 [US10] Add the US10 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: one message is sent after all builds are final, with the contract's fields; the URL order is mapping, then query, then hook setting; an invalid scheme is skipped and the reason is recorded; a cancelled build still triggers the callback (spec edge case). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 10

- [ ] T080 [P] [US10] Create `core/src/main/java/jenkins/webhook/CallbackSender.java`: POST of the JSON body in contract callback-message.md with the `User-Agent` from the contract, `ProxyConfiguration`, redirects followed, timeout from the callback setting, and up to 3 retries with growing waits on 5xx or an unreachable target (FR-042, R15). (data-model.md: `CallbackRecord.attempts`, 1 to 4; `CallbackRecord.status`; `CallbackRecord.latencyMillis`; `CallbackRecord.responseSnippet`, first 4 KB; `WebhookGlobalConfiguration.callbackTimeoutSeconds`)
- [ ] T081 [US10] In `CallbackSender.java`, set `CallbackRecord.skippedReason` and send nothing when no URL is present or the scheme is not http or https (FR-041, FR-042, spec edge case). (data-model.md: `CallbackRecord.url`, `CallbackRecord.skippedReason`)
- [ ] T082 [US10] Resolve the callback URL in the order of FR-041 (the `callback_url` mapping, then the `callback_url` query parameter, then the hook setting), and exclude the reserved `callback_url` name from the parameters. Put the resolution in `DispatchService.java`. Depends on T052, T053. (data-model.md: `ParameterMapping.parameter`, reserved name `callback_url`)
- [ ] T083 [US10] In the edit route of `WebhookJobAction.java`, add the hook's callback URL, refused on save unless it is http or https (contract management-interfaces.md). Depends on T047. (data-model.md: `WebhookHook.callbackUrl`, http or https only on save)
- [ ] T084 [US10] Create `core/src/main/java/jenkins/webhook/BuildCompletionListener.java`, a `RunListener` and `QueueListener` that track each `StartedBuild` to its final state, including `CANCELLED_BEFORE_START`. When all builds of a delivery are final, it sends one message and computes `overallResult` as the worst result, with `NOT_BUILT` and cancelled counting as `ABORTED` (FR-040, R14). (data-model.md: `StartedBuild.finalResult`, `StartedBuild.buildNumber`, `StartedBuild.queueId`, `CallbackRecord.overallResult`)
- [ ] T085 [US10] In `BuildCompletionListener.java` and `WebhookStartupInitializer.java`, persist the pending-callback state and resume it at startup, so a restart mid-delivery still sends the callback (FR-048, R14). Depends on T084.
- [ ] T086 [US10] Store the callback outcome on the delivery (status, latency, first 4 KB of response, attempts) and show it in the Deliveries tab (FR-049). Depends on T080, T059. (data-model.md: `WebhookDelivery.callback`)

**Checkpoint**: The sender's portal receives the result of its request. User Stories 1 to 10 work.

---

## Phase 13: User Story 11 - Redeliver a failed delivery (Priority: P3)

**Goal**: A user with build permission redelivers a stored delivery. It is filtered, mapped and started again as a new delivery that refers to the original. The secret is not checked again and redelivery is never treated as a duplicate.

**Independent Test**: Make a delivery fail because a mapped parameter was wrong, correct the hook's mapping, and click Redeliver as a user with build permission. Confirm a new delivery references the original, starts builds with the corrected parameters, and that the original is unchanged.

### Tests for User Story 11

- [ ] T087 [US11] Add the US11 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: a redelivery with a corrected mapping starts builds with the new values and references the original, which is unchanged; the secret is not checked again; a redelivery is not `DUPLICATE`; a read-only user does not see the Redeliver action (FR-033, FR-047, FR-052). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 11

- [ ] T088 [US11] Add `POST webhooks/deliveries/{storeId}/redeliver` to `WebhookDeliveriesAction.java`, with a check for `Item.BUILD` (FR-052). It creates a new `WebhookDelivery` with `redeliveryOf` set to the original and `redelivery` true, and it skips the secret check and the duplicate check (FR-033, FR-047). Depends on T059. (data-model.md: `WebhookDelivery.redeliveryOf`, `WebhookDelivery.redelivery`)
- [ ] T089 [US11] Route the redelivery through the filter, mapping and start stages of `DispatchService.java` without modifying the stored original (FR-047). Depends on T088, T045, T052, T038.
- [ ] T090 [US11] In `deliveries.jelly`, offer the Redeliver action only to users with `Item.BUILD`. Depends on T060, T088.

**Checkpoint**: Developers can retry a delivery after fixing the pipeline. User Stories 1 to 11 work.

---

## Phase 14: User Story 12 - Administer webhook behaviour and migrate from remote-trigger tokens (Priority: P3)

**Goal**: Administrators set the workers, history size and callback timeout, and can switch the feature off. Jobs with a legacy remote-trigger token can convert it to a Generic hook that keeps the same secret.

**Independent Test**: Disable the feature with the instance setting and confirm the Webhooks link is hidden and deliveries are not accepted. Re-enable it, then convert a job that uses a remote-trigger token and confirm the existing token-based URL's secret now works as a hook secret.

### Tests for User Story 12

- [ ] T091 [US12] Add the US12 scenarios to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`: changed workers, history size and callback timeout apply without restart; the feature switched off hides the Webhooks link and answers 404 to deliveries; a job with a remote-trigger token converts to a Generic hook that keeps the token as its secret, with the converting user as owner, and the legacy option still works (FR-058). Write first; expect failure. Shared file, so not [P].

### Implementation for User Story 12

- [ ] T092 [US12] Create `core/src/main/resources/jenkins/webhook/WebhookGlobalConfiguration/config.jelly` with the four settings and their minimum of 1, applied live through `DispatchService.java` and the store (FR-056, US12 AS1). Depends on T010, T016. (data-model.md: `WebhookGlobalConfiguration.dispatchWorkers`, `WebhookGlobalConfiguration.historySize`, `WebhookGlobalConfiguration.callbackTimeoutSeconds`, each at least 1)
- [ ] T093 [US12] Add the feature switch to `WebhookGlobalConfiguration.java` and make `WebhookFactory.java` hide the Webhooks link and `WebhookReceiver.java` answer 404 while it is off (FR-057). Depends on T019, T020, T092. (data-model.md: `WebhookGlobalConfiguration.enabled`)
- [ ] T094 [US12] Add the metrics of FR-061 to `DispatchService.java` and `CallbackSender.java` (counts by outcome, queue depth, delivery-to-start time, callback success rate), and show them on the administrator page in `WebhookGlobalConfiguration/config.jelly`. The plan has no dedicated class for this, so the counters live with their producers. Depends on T080, T092.
- [ ] T095 [US12] Create `core/src/main/java/jenkins/webhook/LegacyTokenMigration.java`: detect the `authToken` on the job (`AbstractProject.getAuthToken()`), and implement `POST webhooks/convert-legacy` that creates a Generic hook with the legacy token as its secret and the converting user as owner (FR-058, R21). Depends on T024. (data-model.md: `WebhookHook.secret`, reused from the token; `WebhookHook.preset`, `GENERIC`; `WebhookHook.ownerId`)
- [ ] T096 [US12] Add the banner with "Convert to webhook" to `core/src/main/resources/jenkins/webhook/WebhookJobAction/index.jelly` for jobs that have a remote-trigger token (FR-058). Depends on T095, T025.
- [ ] T097 [US12] Update `core/src/main/resources/hudson/model/AbstractProject/help-authToken.html` to point to Webhooks (FR-059).

**Checkpoint**: Administration and migration work. User Stories 1 to 12 all work.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Programmatic interfaces, restart survival, and the repository's own checks.

- [ ] T098 [P] Create `core/src/test/java/jenkins/webhook/WebhookRestartTest.java`: the deliveries and their history survive a restart, and a pending callback is resent after restart (FR-048, R14). Write first; expect failure.
- [ ] T099 [P] Create `core/src/test/java/hudson/cli/WebhookCliTest.java` for the four commands in contract management-interfaces.md. Write first; expect failure.
- [ ] T100 [P] Create `core/src/main/java/jenkins/webhook/WebhookApi.java` with `@Exported` models for hooks (no secret) and for deliveries with the expanded fields, served on `webhooks/api/json` and `webhooks/deliveries/api/json?hook=` (FR-054, FR-055, R22). Depends on T059.
- [ ] T101 [P] Create the CLI commands in `core/src/main/java/hudson/cli/`: `ListWebhooksCommand.java` (`Item.READ`), `CreateWebhookCommand.java` (`Item.CONFIGURE`, secret shown once), `DeleteWebhookCommand.java` (`Item.CONFIGURE`) and `RedeliverWebhookCommand.java` (`Item.BUILD`, not checked against the secret) (FR-047, FR-054, contract management-interfaces.md). Depends on T088.
- [ ] T102 Add the `POST webhooks/{hookId}/api/delete` and `POST webhooks/deliveries/{storeId}/api/redeliver` REST operations to `WebhookApi.java` and the create operation `POST webhooks/api/create`, which returns the secret once (FR-054). Depends on T100, T088.
- [ ] T103 Add a test to `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java` that copying, exporting and importing a job carries its hooks (FR-012). (data-model.md: `WebhookJobProperty.hooks`)
- [X] T104 Add `@since TODO` to every new public type and public method, as R24 requires, across `core/src/main/java/jenkins/webhook/` and `core/src/main/java/hudson/cli/`.
- [ ] T105 Mark the internal state `@Restricted(NoExternalUse.class)`: `WebhookRegistry`, `DeliveryStore`, `DispatchService`, `CallbackSender`, `BuildCompletionListener` and `WebhookAuthenticator` (plan.md Constitution Check).
- [X] T106 Run the formatter check on the module: `mvn -pl core spotless:check`, then `mvn -pl core spotless:apply` if it fails, and commit no unformatted Java (plan.md Constitution Check).
- [ ] T107 Run the automated suites from quickstart.md section 2: `mvn -pl core test -Dtest='jenkins.webhook.*Test' -Dmaven.test.skip=false` and `mvn -pl core test -Dtest='jenkins.webhook.*IT' -Dmaven.test.skip=false`, then fix any failure.
- [ ] T108 Walk through quickstart.md sections 3 to 11 on a local controller and record the result of each expected outcome.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start now.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 14)**: All depend on Foundational. Stories share `WebhookIntegrationTest.java` and `WebhookJobAction.java`, so they are best run in priority order. Within the same priority, they can be split between people if the shared files are merged in order.
- **Polish (Final Phase)**: Depends on the stories it covers, which is all of them for T108.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories. This is the MVP.
- **US2 (P1)**: Starts after Foundational. Extends the receiver built in Foundational. Its tests run on US1's create route, so US1 is best done first.
- **US3 (P1)**: Extends the dispatch step of US1 (T028).
- **US4 (P2)**: Adds a filter stage ahead of the dispatch of US1 and US3. Its edit route is reused by US5, US8, US10.
- **US5 (P2)**: Adds the mapping stage. Its editor is reused by US10.
- **US6 (P2)**: Reads records that US1 to US5 write. Its tests use deliveries from those stories.
- **US7 (P2)**: Extends the receiver of Foundational.
- **US8 (P2)**: Extends the edit and create routes of US4 and US1.
- **US9 (P3)**: Extends the dispatch stage (T028, T038, T054).
- **US10 (P3)**: Extends the dispatch stage and the Deliveries view.
- **US11 (P3)**: Reuses the dispatch stages and the Deliveries view.
- **US12 (P3)**: Adds administration and migration on top of Foundational.

### Within Each User Story

- Tests are written first and are expected to fail.
- Models before services.
- Services before routes and views.
- The story is complete before its checkpoint is reported.

### Parallel Opportunities

- Foundational models T005, T006 and T007 are different files, so they run in parallel.
- T010, T011, T012, T015, T016 and T020 are independent of each other once their dependencies are met.
- Within each story, the tests marked [P] are different files and can run in parallel.
- Stories US4, US5, US6 and US7 touch different classes (`RefGlob`, `ParameterPath`, `WebhookDeliveryMasking`, `DeliveryStore`), so they can run in parallel after US1 and US3.

---

## Parallel Example: User Story 4

```bash
# Launch the test and the pure matcher together, since they are different files:
Task: "Create core/src/test/java/jenkins/webhook/RefGlobTest.java (T041)"
Task: "Create core/src/main/java/jenkins/webhook/RefGlob.java (T043)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: create a GitHub hook, send one signed push, and confirm one build starts.

### Incremental Delivery

1. Setup and Foundational give the foundation.
2. US1 gives the MVP. US2 and US3 make it safe to share (authentication and the owner's permission), so they should follow before any release.
3. US4 to US7 make it useful and safe on busy repositories.
4. US8 to US12 add team, multi-job, callback, redelivery, administration and migration.
5. Polish adds the programmatic interfaces and the repository checks.

---

## Notes

- Each task names the file it creates or edits, so it can be done from these documents without asking for context.
- Tests were included because plan.md names them and R23 makes them the verification method. The spec does not explicitly ask for TDD, so the test-first order is the plan's convention and not a separate requirement.
- The Pipeline Graph View "started by" line is owned by another team (spec Assumptions) and has no task here.
- Multibranch and Organization Folder discovery, forge commit status, build notifications and removal of the legacy option are out of scope (spec Assumptions). No task covers them.
- Translated resource files are not edited (R25).
- The security review of replay and unsigned query parameters (spec Assumptions) is not a task here. It is a pre-release step.

### Decisions Recorded Without a Reviewer

The skill ran without anyone to answer questions. These choices were made from the spec and plan and can be revisited.

1. **Tests included** (see Tests note above): plan.md names the test classes and R23 makes them the verification method.
2. **Stories share two files**: `WebhookIntegrationTest.java` and `WebhookJobAction.java` span several stories. Their tasks are not marked [P], so they are not run in parallel.
3. **Metrics location** (T094): plan.md has no dedicated class for FR-061, so the counters live with their producers and show on the administrator page.
4. **Persist-then-offer ordering** (T019): taken from research R7, so the 503 path removes the record and leaves nothing behind.
5. **Interfaces in Polish** (T100 to T102): the REST and CLI interfaces serve several stories (FR-054, FR-055), so they are grouped in the final phase.
