# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md defines the unit and behaviour test classes, and quickstart.md's "Done when" requires them to pass. The specification does not ask for strict test-first development, so each test task is written alongside or before the implementation it covers, but it is not a hard gate.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented, tested and delivered independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US10). Setup, Foundational and Polish tasks have no story label.
- Field citations use the form `data-model.md \`Entity.field\``. Those are the canonical constraints.

## Path Conventions

- Controller code: `core/src/main/java/jenkins/webhook/`
- Views and static resources: `core/src/main/resources/jenkins/webhook/`
- Unit tests: `core/src/test/java/jenkins/webhook/`
- Behaviour tests: `test/src/test/java/jenkins/webhook/`
- Feature documents: `specs/001-inbound-webhook-triggers/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package scaffolding and verification of the open technical questions in research.md.

- [ ] T001 Create `core/src/main/java/jenkins/webhook/package-info.java` with the package Javadoc. Mark new public API with `@since TODO` and internals with `@Restricted(NoExternalUse.class)` (plan.md, Constitution Check)
- [ ] T002 [P] Create `core/src/main/java/jenkins/webhook/Messages.java` and `core/src/main/resources/jenkins/webhook/Messages.properties` with English strings for all new user-facing text (new keys only)
- [ ] T003 [P] Confirm `RestartableJenkinsRule` is on the `test/` module classpath (check `test/pom.xml`). Confirm the single-package Maven commands in `specs/001-inbound-webhook-triggers/quickstart.md` run, and replace the "To verify on first run" note there with the exact working commands
- [ ] T004 [P] Resolve the two "To verify" items in research.md: whether `LeftItem.isCancelled()` in `core/src/main/java/hudson/model/queue/QueueListener.java` covers every queue cancellation path (D-08), and which extension point shows a banner on every job type's page (D-21). Record the answers in research.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain model, persistence, registry, intake endpoint and queue. Every user story needs these. Nothing in a story phase may start before this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 [P] Implement `JsonPath` in `core/src/main/java/jenkins/webhook/JsonPath.java`. Support `$`, `.name`, `['quoted name']` and `[n]`, evaluated against a `net.sf.json` tree. Report syntax errors at parse time so the form can reject them (research D-12, FR-026). Constrained field: `data-model.md \`ParameterMapping.path\``, which must start with `$`
- [ ] T006 [P] Implement the `WebhookPreset` enum in `core/src/main/java/jenkins/webhook/WebhookPreset.java` (GITHUB, GITLAB, BITBUCKET_CLOUD, GENERIC). Include: proof, event and delivery-ID header names (FR-013, FR-014, FR-018); HMAC-SHA256 verification and GitLab token comparison using `MessageDigest.isEqual` (D-14); the event lists per preset (FR-022); reference extraction for ref patterns (FR-024); default mappings `BRANCH`, `GIT_SHA` and `SENDER` (FR-025); the Generic event default `trigger`. Constrained field: `data-model.md \`Webhook.preset\``
- [ ] T007 [P] Implement the `DeliveryOutcome` enum in `core/src/main/java/jenkins/webhook/DeliveryOutcome.java`: TRIGGERED, FILTERED, DUPLICATE, DISABLED, REJECTED, FAILED, DROPPED, plus the transient ACCEPTED state (shown as "queued"). Constrained field: `data-model.md \`Delivery.outcome\``
- [ ] T008 [P] Implement `ParameterMapping` in `core/src/main/java/jenkins/webhook/ParameterMapping.java` with `parameter` (`data-model.md \`ParameterMapping.parameter\``, non-empty) and `path` (`data-model.md \`ParameterMapping.path\``, validated by `JsonPath` from T005)
- [ ] T009 [P] Implement `WebhookChange` in `core/src/main/java/jenkins/webhook/WebhookChange.java` with `at`, `by`, `kind` (CREATED, EDITED, SECRET_REGENERATED, OWNER_CHANGED, ENABLED_CHANGED), `fields`, `fromOwner` and `toOwner`. Constrained fields: `data-model.md \`WebhookChange.at\``, `\`WebhookChange.by\``, `\`WebhookChange.kind\``, `\`WebhookChange.fields\``, `\`WebhookChange.fromOwner\``, `\`WebhookChange.toOwner\``. A secret value is never stored here (FR-011)
- [ ] T010 Implement `Webhook` in `core/src/main/java/jenkins/webhook/Webhook.java` with its fields and generated values. `id` is 32 hex characters from `SecureRandom` (`data-model.md \`Webhook.id\``). `name` is `data-model.md \`Webhook.name\``. `preset` is `data-model.md \`Webhook.preset\``. `secret` is a `hudson.util.Secret` of 32 random bytes, Base64URL (`data-model.md \`Webhook.secret\``). `ownerId` is `data-model.md \`Webhook.ownerId\``. `events`, `refPattern`, `mappings`, `additionalJobs`, `callbackUrl` and `enabled` are `data-model.md \`Webhook.events\``, `\`Webhook.refPattern\``, `\`Webhook.mappings\``, `\`Webhook.additionalJobs\``, `\`Webhook.callbackUrl\``, `\`Webhook.enabled\``. `createdAt` is set once (`data-model.md \`Webhook.createdAt\``). `history` keeps at most 200 `WebhookChange` entries, oldest removed first (`data-model.md \`Webhook.history\``, D-13). Depends on T006, T008, T009
- [ ] T011 Add save-time validation to `Webhook` in `core/src/main/java/jenkins/webhook/Webhook.java` (same file as T010, run after it). Rules: `name` is 1 to 100 characters and unique within the job (`data-model.md \`Webhook.name\``). `refPattern` compiles as a glob (`data-model.md \`Webhook.refPattern\``). Every mapping path parses, mapping names are non-empty and unique, and there are at most 50 mappings (`data-model.md \`Webhook.mappings\``, `\`ParameterMapping.parameter\``, `\`ParameterMapping.path\``). `callbackUrl` is an absolute http or https URL with a host (`data-model.md \`Webhook.callbackUrl\``). `events` for GitHub, GitLab and Bitbucket come from the preset list. Generic events are non-empty free text (`data-model.md \`Webhook.events\``). At most 20 `additionalJobs` full names (`data-model.md \`Webhook.additionalJobs\``). A user-entered secret is allowed only for GitLab and must be at least 16 characters (`data-model.md \`Webhook.secret\``, D-14)
- [ ] T012 Implement `WebhookJobProperty` in `core/src/main/java/jenkins/webhook/WebhookJobProperty.java` (a `JobProperty<Job>`). It holds up to 20 webhooks per job; the 21st is refused with a message (`data-model.md \`Webhook\` Limits`). It is added on the first webhook and saved in `config.xml` with its history (FR-002, FR-043, D-02). Depends on T009, T010, T011
- [ ] T013 Implement `WebhookRegistry` in `core/src/main/java/jenkins/webhook/WebhookRegistry.java`. It maps `webhook id -> (job full name, webhook)`, is built at `InitMilestone.JOB_LOADED`, and keeps ids unique across all jobs (`data-model.md \`Webhook.id\``). A lookup miss returns null (D-04). Depends on T012
- [ ] T014 Implement `ItemLifecycleListener` in `core/src/main/java/jenkins/webhook/ItemLifecycleListener.java` (an `ItemListener`). It keeps the registry current on onLoaded, onCreated, onDeleted and onRenamed. onCopied regenerates every webhook `id` and `secret` and does not copy delivery history (D-16). Depends on T013
- [ ] T015 [P] Implement `Delivery` in `core/src/main/java/jenkins/webhook/Delivery.java`. Constrained fields: `data-model.md \`Delivery.deliveryId\``, `\`Delivery.webhookId\``, `\`Delivery.receivedAt\``, `\`Delivery.sourceAddress\``, `\`Delivery.headers\``, `\`Delivery.queryString\``, `\`Delivery.bodyFile\`` (body up to 5 MB, absent for 413), `\`Delivery.event\``, `\`Delivery.reference\``, `\`Delivery.outcome\``, `\`Delivery.reason\`` (always set for non-triggered outcomes), `\`Delivery.derivedParameters\``, `\`Delivery.queueItems\``, `\`Delivery.builds\``, `\`Delivery.failures\``, `\`Delivery.callback\``, `\`Delivery.originalId\``, `\`Delivery.redelivery\``. Depends on T007
- [ ] T016 [P] Implement `BuildStarted` and `JobFailure` in `core/src/main/java/jenkins/webhook/BuildStarted.java` and `core/src/main/java/jenkins/webhook/JobFailure.java`. `BuildStarted` has `jobName`, `queueItemId`, `buildNumber` (optional), `result` (optional; CANCELLED for queue cancellations) and `url` (`data-model.md \`BuildStarted.*\``). `JobFailure` has `jobName` and `reason` (`data-model.md \`JobFailure.jobName\``, `\`JobFailure.reason\``)
- [ ] T017 [P] Implement `CallbackRecord` in `core/src/main/java/jenkins/webhook/CallbackRecord.java`: `url`, `attempts` (0 to 4, `data-model.md \`CallbackRecord.attempts\``), `lastStatus` (optional), `lastLatencyMs`, `responseSnippet` (first 4 KB, `data-model.md \`CallbackRecord.responseSnippet\``) and `state` (PENDING, SENT, FAILED, `data-model.md \`CallbackRecord.state\``)
- [ ] T018 Implement `DeliveryStore` in `core/src/main/java/jenkins/webhook/DeliveryStore.java`. Layout is `jobs/<job>/webhooks/<webhook-id>/deliveries/<delivery-dir>/` with `delivery.xml` and a raw `body` file (D-03, `data-model.md \`Delivery.bodyFile\``). It prunes to the configured history size (default 500, `data-model.md \`Delivery\`` intro), removing the oldest on each write. It loads on startup so history survives a restart (FR-038). It generates redelivery ids `<original>-r<n>`, numbered from the original (FR-040, `data-model.md \`Delivery.deliveryId\``). Depends on T015, T016, T017, T020
- [ ] T019 [P] Implement `WebhookFeature` in `core/src/main/java/jenkins/webhook/WebhookFeature.java`. It reads `jenkins.webhook.enabled` through `jenkins.util.SystemProperties` (default true). When false, `/webhook/` answers 404 and the Webhooks and Deliveries pages are hidden (D-17, FR-044)
- [ ] T020 [P] Implement `WebhookGlobalConfiguration` in `core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java`, an admin-only `GlobalConfiguration`. Settings: worker count (default 4), history size per webhook (default 500), callback timeout (default 10 s) (FR-044, D-17)
- [ ] T021 [P] Implement `WebhookCause` in `core/src/main/java/jenkins/webhook/WebhookCause.java`, a `hudson.model.Cause` subclass that names the webhook, its owner and the delivery id. It is shown as the build's start reason (D-08, FR-036, R-6)
- [ ] T022 Implement `DeliveryQueue` in `core/src/main/java/jenkins/webhook/DeliveryQueue.java`. It is a `ThreadPoolExecutor` with a bounded `LinkedBlockingQueue` of 10,000 items and 4 default workers, resized when the global configuration is saved (D-05, FR-044). A rejected offer is reported so the endpoint can record DROPPED and answer 503. Depends on T020
- [ ] T023 [P] Implement `WebhookCrumbExclusion` in `core/src/main/java/jenkins/webhook/WebhookCrumbExclusion.java`, a `CrumbExclusion` for the `/webhook/` path prefix only (D-04, plan.md Complexity Tracking)
- [ ] T024 Implement `WebhookReceiver` in `core/src/main/java/jenkins/webhook/WebhookReceiver.java`, an `UnprotectedRootAction` with URL name `webhook`. `getDynamic(id)` returns a `WebhookEndpoint` for a known id. An unknown id, or the feature being disabled, answers 404 and records nothing (FR-020, D-17). Depends on T013, T019
- [ ] T025 Implement the intake path of `WebhookEndpoint` in `core/src/main/java/jenkins/webhook/WebhookEndpoint.java` (`@RequirePOST doIndex`, D-04 steps 1, 2, 8 and 9). Read the raw body up to 5 MB plus one byte before touching any request parameter. A larger body gets 413 and is recorded as REJECTED "body too large" with no signature check (D-11). Parse JSON or the form field `payload=`; any other format gets 415 and is recorded as REJECTED. Take query parameters from the raw query string only. Persist the delivery as ACCEPTED before enqueueing, then answer 202 `{"deliveryId","outcome":"accepted"}`. If the queue is full, record DROPPED and answer 503 with `Retry-After: 30`. Non-POST gets 405. Authentication is added in T038. Depends on T015, T018, T022, T024
- [ ] T026 [P] Unit test `core/src/test/java/jenkins/webhook/JsonPathTest.java` (JUnit 5): `$.ref`, `$.head_commit.id`, `$.push.changes[0].new.name`, quoted names, and syntax errors
- [ ] T027 Implement `ParameterMapper` in `core/src/main/java/jenkins/webhook/ParameterMapper.java`. It maps rows to parameters and truncates values to the first 4 KB, flagging the truncation. A missing path leaves the parameter at its job default and flags it, and the build still starts. Parameters the job does not define are dropped. Query-string values win over mapped values (FR-017, FR-025, FR-027). Cite `data-model.md \`Delivery.derivedParameters\``. Depends on T005, T008, T015
- [ ] T028 [P] Unit test `core/src/test/java/jenkins/webhook/ParameterMapperTest.java`: truncation at 4 KB, missing path, undefined parameter dropped, query-string precedence. Written against the contract of T027
- [ ] T029 [P] Unit test `core/src/test/java/jenkins/webhook/WebhookPresetTest.java`: signature schemes, header names, event extraction and reference extraction for each preset. Written against T006
- [ ] T030 Unit test `core/src/test/java/jenkins/webhook/DeliveryStoreTest.java`: 500-entry pruning, redelivery id numbering (`-r1`, `-r2`, ...), and reload from disk. Depends on T018

**Checkpoint**: Foundation ready. The intake path, the domain model and the storage exist. User story work can start.

---

## Phase 3: User Story 1 - Start a build from a signed push (Priority: P1) 🎯 MVP

**Goal**: A job owner adds a GitHub-preset webhook on the job's Webhooks page. The generated URL and secret are shown once. A validly signed `push` starts one build of the job, and the delivery is recorded as `triggered` with a link to that build.

**Independent Test**: Create a GitHub-preset webhook on a test job. Send a validly signed `push` delivery with the generated secret. Confirm exactly one build starts and the delivery shows `triggered` with a link to it.

### Tests for User Story 1

- [ ] T031 [P] [US1] Create `test/src/test/java/jenkins/webhook/WebhookEndToEndTest.java` (JenkinsRule). Create a GitHub webhook on a test job, send a signed push, and assert exactly one build starts and the delivery is `triggered` with a build link

### Implementation for User Story 1

- [ ] T032 [P] [US1] Implement the Webhooks page actions in `core/src/main/java/jenkins/webhook/WebhookJobAction.java`, a `TransientActionFactory<Job>` at `/job/<name>/webhooks/` that applies to every job type (FR-001). Hide it when the feature is off (T019). Implement `doCreate` (`@RequirePOST`, `Item.CONFIGURE`). It creates a webhook owned by the current user and refuses a 21st webhook. It generates the id and secret, records CREATED in history, adds `WebhookJobProperty` if needed, and registers the webhook. It accepts every FR-003 field, and a GitLab custom secret of at least 16 characters (FR-006). Depends on T010, T011, T012, T013
- [ ] T033 [P] [US1] Create `core/src/main/resources/jenkins/webhook/WebhookJobAction/index.jelly`. Show the webhook list with the owner at the top (FR-011) and the URL `https://<jenkins>/webhook/<id>/` (FR-004). Show the secret once, with a copy action, right after creation only (FR-005, US1 scenario 3)
- [ ] T034 [P] [US1] Create `core/src/main/resources/jenkins/webhook/WebhookJobAction/edit.jelly`, the create form. It has name, preset (GitHub by default), an events multi-select (the GitHub and GitLab lists, or free text for Generic), refPattern, mapping rows with the defaults `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id`, additional jobs, callback URL and an enabled switch
- [ ] T035 [US1] Implement `DeliveryProcessor` in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`. It runs on a `DeliveryQueue` worker. It impersonates the owner with `User.impersonate2()` and runs under `ACL.as2(auth)`. It schedules the job with `ParameterizedJobMixIn.scheduleBuild2` using a `WebhookCause` (D-07, FR-008). It records queue items in `Delivery.queueItems` and sets TRIGGERED once scheduled. Wire `DeliveryQueue` to call it. Depends on T021, T015, T022
- [ ] T036 [P] [US1] Implement `BuildTracker` in `core/src/main/java/jenkins/webhook/BuildTracker.java`. On `RunListener.onStarted`, record the build number and link as a `BuildStarted` on the delivery (US1 scenario 2). Depends on T016

**Checkpoint**: User Story 1 works. A signed push starts one build and the delivery shows the link. This is the MVP.

---

## Phase 4: User Story 2 - Only senders that know the secret can start builds (Priority: P1)

**Goal**: Deliveries that are unsigned, signed with a wrong secret, or addressed to an unknown webhook start nothing. Regenerating a secret invalidates the old one at once. Disabled webhooks answer 202 and record `disabled`.

**Independent Test**: Send one body with no signature, one with a wrong signature, and one to an unknown id. Confirm no build starts and the responses and records match the rules.

### Tests for User Story 2

- [ ] T037 [US2] Add authentication cases to `test/src/test/java/jenkins/webhook/WebhookEndToEndTest.java` (same file as T031, so run after it). Cover: no signature and wrong secret give 403 with a REJECTED record that has the source address and headers and no build; unknown id gives 404 with nothing recorded; a delivery signed with a regenerated-away secret is REJECTED (SC-002)

### Implementation for User Story 2

- [ ] T038 [US2] Add authentication and the enabled check to `WebhookEndpoint` in `core/src/main/java/jenkins/webhook/WebhookEndpoint.java` (D-04 steps 4 and 5, D-10). A failed signature or token check gives 403 `{"error":"signature"}` and records REJECTED with reason "bad or missing signature", the source address and the received headers. The secret is never stored. A disabled webhook gives 202 and records DISABLED, and nothing starts (FR-019, FR-021). Constrained fields: `data-model.md \`Delivery.outcome\``, `\`Delivery.reason\``, `\`Delivery.sourceAddress\``, `\`Delivery.headers\``, `\`Webhook.enabled\``. Depends on T025
- [ ] T039 [US2] Add `doRegenerateSecret` to `WebhookJobAction` (`@RequirePOST`, `Item.CONFIGURE`). It replaces the secret and invalidates the old one at once. It records SECRET_REGENERATED without the value and shows the new secret once. Add the Regenerate secret action to `index.jelly`, and make sure the secret is never shown again after creation (FR-005, FR-009, `data-model.md \`WebhookChange.kind\``). Depends on T032, T033

**Checkpoint**: Authentication is enforced. Unauthenticated senders start nothing (SC-002).

---

## Phase 5: User Story 3 - Filter events and map payload fields to parameters (Priority: P2)

**Goal**: A webhook accepts only the listed events and the ref pattern. Mapped parameters carry the pushed branch and commit into the build.

**Independent Test**: Configure a ref pattern and two mapping rows. Send one matching and one non-matching delivery. Confirm the matching build gets the mapped values and the other is recorded as `filtered` with its reason.

### Tests for User Story 3

- [ ] T040 [US3] Add filter and mapping cases to `WebhookEndToEndTest.java` (run after T037). Cover: `refs/heads/feature/x` against `refs/heads/main` gives FILTERED naming both; BRANCH and GIT_SHA equal the payload values; a 5 KB value is cut to 4 KB and recorded as truncated; a missing path leaves the default and the build starts; an undefined parameter is dropped

### Implementation for User Story 3

- [ ] T041 [US3] Add filtering to `DeliveryProcessor` in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`. An event not in the webhook's list gives FILTERED naming the event (FR-023). A reference that does not match the glob gives FILTERED naming both the reference and the pattern (FR-024). An empty event list filters every delivery. Constrained fields: `data-model.md \`Webhook.events\``, `\`Webhook.refPattern\``, `\`Delivery.reference\``. Depends on T035
- [ ] T042 [US3] Add mapping to `DeliveryProcessor` in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`. Use `ParameterMapper` (T027) to fill `Delivery.derivedParameters` with the value, the truncation flag and the missing-path flag. Each started job receives only the parameters it defines (FR-025, FR-027, `data-model.md \`Delivery.derivedParameters\``). Depends on T027, T041

**Checkpoint**: Filtering and mapping work independently of the other stories.

---

## Phase 6: User Story 4 - Start several jobs from one delivery (Priority: P2)

**Goal**: One webhook starts its own job and every job in its also-start list, each with the same mapped parameters. A failure for one job does not stop the others.

**Independent Test**: Add three full job names to the also-start list. Send one valid delivery. Confirm that the hook's job and all three listed jobs each start one build with the same values.

### Tests for User Story 4

- [ ] T043 [US4] Add also-start cases to `WebhookEndToEndTest.java` (run after T040). Cover: two listed jobs each start one build with the same parameters; a missing job is recorded in `failures` with its reason, and the others still start (FR-028)

### Implementation for User Story 4

- [ ] T044 [US4] Add the additional jobs to `DeliveryProcessor` in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`. Start one build of the hook's own job and of each job in `Webhook.additionalJobs`, with the same mapped parameters (FR-027). Resolve full names with `Jenkins.getItemByFullName`. A missing or inaccessible job becomes a `JobFailure` with its reason, and processing continues (FR-028, `data-model.md \`JobFailure.jobName\``, `\`JobFailure.reason\``). Depends on T042

**Checkpoint**: Multi-job dispatch works.

---

## Phase 7: User Story 5 - Team ownership and shared editing (Priority: P2)

**Goal**: Teammates with configure rights can edit a webhook without changing its owner. Builds keep running as the owner. A teammate can take ownership. Builds whose owner lacks build rights fail with a visible reason.

**Independent Test**: Create a webhook as user A. Edit it as user B, who has configure rights. Confirm the owner is still A and builds still start. Have B take ownership and confirm the owner becomes B.

### Tests for User Story 5

- [ ] T045 [P] [US5] Create `test/src/test/java/jenkins/webhook/WebhookOwnershipTest.java`. Cover: B edits and the owner stays A; builds still start; B takes ownership; a delivery whose owner lacks BUILD is recorded FAILED with "owner cannot build this job", and the page says Take ownership resolves it (SC-010)

### Implementation for User Story 5

- [ ] T046 [US5] Add `doEdit` to `WebhookJobAction` (`@RequirePOST`, `Item.CONFIGURE`). It changes events, refPattern, mappings, additionalJobs, callbackUrl and enabled, and never changes the owner. It records EDITED listing only the changed field names, and ENABLED_CHANGED when enabled changes (FR-009, FR-011, `data-model.md \`WebhookChange.fields\``). Depends on T039
- [ ] T047 [US5] Add `doDelete` and `doTakeOwnership` to `WebhookJobAction` (`@RequirePOST`, `Item.CONFIGURE`). Deleting removes the webhook, its deliveries and its registry entry (FR-009). Taking ownership sets the owner to the current user and records OWNER_CHANGED with `fromOwner` and `toOwner` (FR-010, `data-model.md \`WebhookChange.fromOwner\``, `\`WebhookChange.toOwner\``). Depends on T046
- [ ] T048 [US5] Add the owner check to `DeliveryProcessor` in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`. Under `ACL.as2`, if the owner user is missing, disabled or lacks `Item.BUILD` on the target job, record a `JobFailure` with "owner cannot build this job" and start nothing for that job. The delivery is FAILED when nothing started (FR-029, D-07). Constrained field: `data-model.md \`Webhook.ownerId\``. Depends on T044
- [ ] T049 [US5] Update `WebhookJobAction/index.jelly` to show the owner at the top, a history table (who, when, which fields changed, never a secret value), the Take ownership action for users with `Item.CONFIGURE`, and the hint "Take ownership resolves it" on failed deliveries (FR-011, US5 scenario 4). Depends on T039

**Checkpoint**: Ownership rules hold (SC-010).

---

## Phase 8: User Story 6 - Debug a delivery in the Deliveries tab (Priority: P2)

**Goal**: Anyone with read access to the job sees the Deliveries tab. It lists the last 500 deliveries per webhook. Each row expands to show everything received, and the outcome reason is stated in plain language. New rows appear without a reload.

**Independent Test**: Send one delivery that will be filtered and one that will trigger. As a read-only user, confirm both rows, that the filtered one shows its reason, and that expanding a row shows the headers, query string, body and derived parameters exactly as received.

### Tests for User Story 6

- [ ] T050 [P] [US6] Create `test/src/test/java/jenkins/webhook/WebhookUiTest.java`. Cover: a read-only user sees the Deliveries tab with outcomes and reasons; an expanded row shows all headers, the query string, the body and derived parameters (US6 scenarios 1 to 3)

### Implementation for User Story 6

- [ ] T051 [P] [US6] Implement `DeliveriesJobAction` in `core/src/main/java/jenkins/webhook/DeliveriesJobAction.java`, a `TransientActionFactory<Job>` at `/job/<name>/deliveries/`, requiring only `Item.READ` and hidden when the feature is off. It lists the last 500 deliveries per webhook with time, source address, event, delivery id, outcome, builds (with links) and callback outcome (FR-035, FR-037). Depends on T018
- [ ] T052 [US6] Add `getApi()` to `DeliveriesJobAction` for `GET /job/<JOB>/deliveries/api/json?webhook=&limit=` (limit default and maximum 500). It returns the full detail, including the body as text or base64 (contracts/job-api.md, FR-036, FR-042). Depends on T051
- [ ] T053 [P] [US6] Create `core/src/main/resources/jenkins/webhook/DeliveriesJobAction/index.jelly`. It shows the table, the plain-language reason for each outcome (FR-036, US6 scenario 3), and an expandable row using native `<details>`. The expanded row shows all headers, the query string, the body (up to 5 MB, nothing redacted) and the derived parameters side by side. No inline script (D-19). Depends on T051
- [ ] T054 [P] [US6] Create `core/src/main/resources/jenkins/webhook/DeliveriesJobAction/deliveries.js`, which reloads rows from the JSON API every 5 seconds so new deliveries appear without a reload (D-19, US6 scenario 4). Depends on T052

**Checkpoint**: Support can diagnose deliveries without an administrator.

---

## Phase 9: User Story 7 - Redeliver after fixing the cause (Priority: P2)

**Goal**: A user who can build the job redelivers a stored delivery. It is processed again as a new delivery `<original>-r<n>` that links to the original. The secret is not checked again. Rejected deliveries cannot be redelivered.

**Independent Test**: Make a delivery start a build that fails on a configuration error. Fix the configuration and redeliver. Confirm a new build starts with the same parameters and the new delivery references the original.

### Tests for User Story 7

- [ ] T055 [P] [US7] Create `test/src/test/java/jenkins/webhook/WebhookRedeliverTest.java`. Cover: redelivery creates `<orig>-r1` linked to the original; the parameters match; a second redelivery gives `-r2`; a REJECTED delivery gets 409 `not-redeliverable`; a read-only user gets 403; the secret is not checked again (FR-039, FR-040, SC-004)

### Implementation for User Story 7

- [ ] T056 [US7] Add `doRedeliver` to `DeliveriesJobAction` (`@RequirePOST`, crumb, `Item.BUILD`). It refuses REJECTED deliveries with 409. It runs the stored body, headers and query string through `DeliveryProcessor` again, without the signature check. The new delivery id comes from `DeliveryStore`, and `Delivery.originalId` and `Delivery.redelivery` link it to the original (FR-039, FR-040, D-20, `data-model.md \`Delivery.originalId\``). Depends on T035, T052
- [ ] T057 [US7] Add the Redeliver action to `DeliveriesJobAction/index.jelly`. It is shown only to users with `Item.BUILD` and only for deliveries that are not REJECTED (US7 scenarios 2 and 3). Depends on T053, T056
- [ ] T058 [US7] Add an assertion to `WebhookUiTest.java` that Redeliver is hidden from read-only users. Depends on T050

**Checkpoint**: Redelivery works and respects its permission rules.

---

## Phase 10: User Story 8 - Retries never start builds twice (Priority: P2)

**Goal**: A provider retry with the same delivery id after an accepted delivery starts nothing and is recorded as `duplicate`. A retry after a rejected, disabled or dropped delivery is processed normally.

**Independent Test**: Send one delivery with a fixed id, then the same delivery again. Confirm one set of builds starts and the second is recorded as `duplicate` with a link to the first.

### Tests for User Story 8

- [ ] T059 [US8] Add duplicate cases to `WebhookEndToEndTest.java` (run after T043). Cover: a repeat of an accepted id gives 202 `duplicate`, no build and a link to the first; a repeat after a REJECTED delivery is processed normally; a repeat after a DROPPED delivery is processed normally; a delivery with no provider id is never a duplicate (SC-005)

### Implementation for User Story 8

- [ ] T060 [US8] Add the duplicate check to `WebhookEndpoint` in `core/src/main/java/jenkins/webhook/WebhookEndpoint.java`. Under a per-webhook lock, search `DeliveryStore` history for an earlier delivery with the same provider id whose outcome is not REJECTED, DISABLED or DROPPED. If one is found, record DUPLICATE with `originalId` and answer 202 `{"outcome":"duplicate"}` with no build (FR-030, D-06, `data-model.md \`Delivery.originalId\``). Generated ids never match. Depends on T038

**Checkpoint**: Provider retries are safe.

---

## Phase 11: User Story 9 - Send the result back to the caller (Priority: P3)

**Goal**: When every build started by a delivery has finished, Jenkins POSTs one result message to the caller's address. The address comes from the delivery first, then from the webhook. Failed callbacks are retried and recorded, and never change the builds.

**Independent Test**: Send a delivery with a callback address that starts two builds. Confirm one message lists both builds. Then make the caller fail and confirm the retries and the recorded outcome.

### Tests for User Story 9

- [ ] T061 [P] [US9] Create `test/src/test/java/jenkins/webhook/WebhookCallbackTest.java`. Cover: one message with the webhook name, delivery id, each build's job, number, result and link, and the overall result; the delivery's `callback_url` beats the webhook's address; 5xx gets retries at 5 s, 20 s and 60 s; a redirect is followed; a failed callback leaves the builds unchanged (FR-031 to FR-034)

### Implementation for User Story 9

- [ ] T062 [P] [US9] Implement `CallbackSender` in `core/src/main/java/jenkins/webhook/CallbackSender.java`. It POSTs JSON (see contracts/callback.md) through `HttpURLConnection` and `ProxyConfiguration`, with 10 s connect and read timeouts and redirects followed (FR-033, C-4). Retries on 5xx or connection failure wait 5 s, 20 s and 60 s on `jenkins.util.Timer`. A 4xx is not retried. The overall result is the worst of the builds, ordered SUCCESS, UNSTABLE, FAILURE, ABORTED/CANCELLED. It stores the `CallbackRecord` fields `attempts`, `lastStatus`, `lastLatencyMs`, `responseSnippet` (first 4 KB) and `state` (FR-034, `data-model.md \`CallbackRecord.responseSnippet\``, `\`CallbackRecord.attempts\``, `\`CallbackRecord.state\``). Depends on T017
- [ ] T063 [US9] Add callback address resolution to `DeliveryProcessor` in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`. Use the `callback_url` mapping or query parameter first, then `Webhook.callbackUrl`, else send nothing and create no `CallbackRecord` (FR-032, `data-model.md \`Webhook.callbackUrl\``). Depends on T048
- [ ] T064 [US9] Complete `BuildTracker` in `core/src/main/java/jenkins/webhook/BuildTracker.java`. Record `BuildStarted.result` on `RunListener.onCompleted`. Use `QueueListener.onLeft` with `LeftItem.isCancelled()` to record CANCELLED for queue cancellations (D-08, edge case). When every `BuildStarted` has a result, send the callback once through `CallbackSender`. After a restart, reattach pending deliveries (D-08). Constrained field: `data-model.md \`BuildStarted.result\``. Depends on T036, T062

**Checkpoint**: Callbacks work independently of the other stories.

---

## Phase 12: User Story 10 - Move from "Trigger builds remotely" (Priority: P3)

**Goal**: A job with the deprecated remote-trigger token shows a banner with **Convert to webhook**. Converting creates a Generic webhook that uses the same secret, owned by the converting user. The old token keeps working.

**Independent Test**: Convert a job's remote-trigger token. Call the new webhook path with the old token as the signature secret and confirm a build starts with the same query parameters. Confirm the old path still works.

### Tests for User Story 10

- [ ] T065 [P] [US10] Create `test/src/test/java/jenkins/webhook/WebhookRemoteTriggerMigrationTest.java`. Cover: the banner appears on a job with a remote-trigger token; Convert creates a Generic webhook with the old token as its secret and the converting user as owner; a signed request to the new path with `ENV=staging` starts a build; the old `buildWithParameters?token=` path still works (US10 scenarios 1 to 3)

### Implementation for User Story 10

- [ ] T066 [P] [US10] Implement `RemoteTriggerMigration` in `core/src/main/java/jenkins/webhook/RemoteTriggerMigration.java`. It detects a `BuildAuthorizationToken` on a job. `doConvert` (`@RequirePOST`, `Item.CONFIGURE`) creates a Generic webhook that uses the old token as its `Secret`, owned by the converting user, with a CREATED history entry. The old token and its option are left unchanged (FR-045, D-21). Constrained fields: `data-model.md \`Webhook.secret\``, `\`Webhook.preset\``, `\`Webhook.ownerId\``
- [ ] T067 [P] [US10] Create `core/src/main/resources/jenkins/webhook/RemoteTriggerMigration/banner.jelly` with the **Convert to webhook** banner, shown to users with `Item.CONFIGURE`. Use the banner placement found in T004

**Checkpoint**: Migration path works.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Administration, metrics, the command-line and read-only API, restart durability, help, and final validation.

- [ ] T068 [P] Create `core/src/main/resources/jenkins/webhook/WebhookJobProperty/config.jelly` for the job configuration section. Config round-trip keeps owner and mappings, and secrets stay encrypted (FR-043)
- [ ] T069 [P] Create `core/src/main/resources/jenkins/webhook/WebhookGlobalConfiguration/config.jelly` for the admin page: worker count, history size, callback timeout (FR-044)
- [ ] T070 [P] Implement `WebhookMetrics` in `core/src/main/java/jenkins/webhook/WebhookMetrics.java`: counts by outcome, acknowledgement latency, queue depth, time from delivery to build start, callback success rate. Expose them on the admin-only global configuration JSON (FR-047, D-18)
- [ ] T071 Add the read-only JSON endpoints to `WebhookJobAction`: `GET /job/<JOB>/webhooks/api/json` and `GET /job/<JOB>/webhooks/<WEBHOOK_ID>/api/json`. Never return a secret (FR-042, contracts/job-api.md). Depends on T049
- [ ] T072 [P] Implement the CLI command `core/src/main/java/jenkins/webhook/cli/ListWebhooksCommand.java` (`CLICommand`, `@Extension`, `Item.READ`). It prints id, name, preset, owner, enabled and events, and never the secret (D-15, FR-041)
- [ ] T073 [P] Implement the CLI command `core/src/main/java/jenkins/webhook/cli/CreateWebhookCommand.java`. It takes the options in contracts/job-api.md, including `--gitlab-secret-stdin`. It prints the URL and the secret once (FR-041, D-15)
- [ ] T074 [P] Implement the CLI command `core/src/main/java/jenkins/webhook/cli/DeleteWebhookCommand.java` (`Item.CONFIGURE`) (FR-041)
- [ ] T075 [P] Implement the CLI command `core/src/main/java/jenkins/webhook/cli/RedeliverDeliveryCommand.java` (`Item.BUILD`). It prints the new delivery id and refuses REJECTED deliveries (FR-041, D-20)
- [ ] T076 [P] Create `test/src/test/java/jenkins/webhook/WebhookRestartTest.java` (`RestartableJenkinsRule`). Deliveries and accepted-but-unprocessed deliveries survive a restart (FR-038, SC-008)
- [ ] T077 Add restart recovery to `DeliveryQueue` in `core/src/main/java/jenkins/webhook/DeliveryQueue.java`. On startup, re-enqueue ACCEPTED deliveries that have no queue items (edge case). Depends on T022, T035
- [ ] T078 [P] Add help files for the webhook fields in `core/src/main/resources/jenkins/webhook/`. Update the remote-trigger help under `core/src/main/resources/` so it points to Webhooks (FR-046)
- [ ] T079 Add a ready-to-copy curl example for signed Generic deliveries to `WebhookJobAction/index.jelly` (FR-007). Depends on T049, T071
- [ ] T080 Add a config round-trip case to `WebhookEndToEndTest.java`: export and re-import the job, and check owner, mappings and encrypted secrets (FR-043). Depends on T059
- [ ] T081 Run `mvn spotless:apply`. Confirm `@since TODO` on all new public API, and that only JUnit 5 imports are used (plan.md Constitution Check)
- [ ] T082 Run the quickstart scenarios 1 to 10 in `specs/001-inbound-webhook-triggers/quickstart.md` and record the results against the expected outcomes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **User stories (Phases 3 to 12)**: Each depends on Foundational. Shared files (`WebhookEndpoint.java`, `DeliveryProcessor.java`, `WebhookJobAction.java`, `DeliveriesJobAction.java`, `WebhookEndToEndTest.java`, the `index.jelly` pages) are edited by several stories in order, so those tasks run in sequence even when their stories are staffed in parallel
- **Polish (Phase N)**: Depends on the user stories it touches

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories. This is the MVP
- **US2 (P1)**: Builds on the US1 endpoint and webhook page
- **US3 (P2)**: Builds on US1's `DeliveryProcessor`
- **US4 (P2)**: Builds on US3's mapping step
- **US5 (P2)**: Builds on US4's job loop and US2's edit page
- **US6 (P2)**: Needs only Foundational (`DeliveryStore`). Can run in parallel with US2 to US5
- **US7 (P2)**: Builds on US6's Deliveries page and US1's processor
- **US8 (P2)**: Builds on US2's endpoint
- **US9 (P3)**: Builds on US1's `BuildTracker`
- **US10 (P3)**: Builds on US1's webhook model and US2's secret check

### Within Each User Story

- Tests are written alongside or before the implementation they cover
- Models before services, services before endpoints, endpoints before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003, T004 run in parallel
- Foundational: T005, T006, T007, T008, T009 run in parallel. T015, T016, T017, T019, T020, T021, T023, T026 run in parallel with them and with each other, where their dependencies are met
- User stories: after Foundational, US1 and US6 (model and page) can start together. After US1, US9 and US10 can run in parallel with US2 and US3
- Polish: T068, T069, T070, T072, T073, T074, T075, T076, T078 run in parallel

---

## Parallel Example: User Story 1

```bash
# Tests and independent files for US1 can start together:
Task: "Create WebhookEndToEndTest in test/src/test/java/jenkins/webhook/WebhookEndToEndTest.java (T031)"
Task: "Implement WebhookJobAction in core/src/main/java/jenkins/webhook/WebhookJobAction.java (T032)"
Task: "Create WebhookJobAction/index.jelly in core/src/main/resources/jenkins/webhook/ (T033)"
Task: "Create WebhookJobAction/edit.jelly in core/src/main/resources/jenkins/webhook/ (T034)"
Task: "Implement BuildTracker in core/src/main/java/jenkins/webhook/BuildTracker.java (T036)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create a GitHub webhook and send one signed push (quickstart Scenario 1)
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational give the foundation
2. US1 gives the MVP
3. US2 adds security. Recommended before any external exposure
4. US3 to US5 add filtering, multi-job starts and ownership
5. US6 and US7 add the Deliveries tab and redelivery
6. US8 adds duplicate protection. Recommended before production use, because duplicate pipeline runs are a serious failure
7. US9 and US10 add callbacks and migration
8. Polish adds administration, the CLI, the API and metrics

---

## Notes

- `[P]` tasks touch different files and have no dependency on incomplete tasks
- `[Story]` labels map each task to its user story for traceability
- Each user story is independently completable and testable
- Run the tests and confirm they fail before the implementation they cover
- Commit after each task or logical group
- Stop at any checkpoint to validate that story on its own

### Decisions recorded while generating these tasks

- **Test tasks included**: plan.md defines the test classes and quickstart.md's "Done when" requires them to pass. The specification does not ask for strict TDD, so the test-first order is advisory.
- **Intake path in Foundational**: the endpoint and its queue are shared by every story. Authentication (US2), duplicate detection (US8) and the owner check (US5) are added to them in their own story phases.
- **Duplicate detection excludes DROPPED** (T060, research.md D-06, conflict C-1). A retry after a 503 must be processed, so FR-030 should list `dropped` explicitly. The spec has not been edited.
- **Redeliver requires build rights** (T056, spec Assumptions). This departs from the PRD's wording and needs product manager confirmation.
- **Pipeline Graph View** (spec Dependencies) is owned by another team. This feature only provides `WebhookCause` (T021), so no task covers that view.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no constitution gates apply. Repository conventions are used instead (T081).
