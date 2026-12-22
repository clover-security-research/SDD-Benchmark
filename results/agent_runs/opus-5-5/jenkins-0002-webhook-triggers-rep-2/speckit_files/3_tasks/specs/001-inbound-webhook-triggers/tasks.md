---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec gives every user story an "Independent Test". The plan's gate requires that "tests accompany behaviour" (CONTRIBUTING: PRs need tests). quickstart.md §1 lists one JenkinsRule suite per user story plus the core unit tests. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1 … US10)
- Every task names exact file paths

## Path Conventions

This is a single existing project (the Jenkins core multi-module build). See plan.md → Project Structure.

- Production code: `core/src/main/java/jenkins/webhooks/` (package `jenkins.webhooks` and its sub-packages `endpoint`, `delivery`, `build`, `callback`, `ui`, `cli`)
- Views and localized strings: `core/src/main/resources/jenkins/webhooks/` (same package path as the class)
- Unit tests: `core/src/test/java/jenkins/webhooks/`
- JenkinsRule tests: `test/src/test/java/jenkins/webhooks/`
- Existing core files edited: `core/src/main/java/hudson/model/Job.java`, `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`, `war/src/main/webapp/help/project-config/triggerRemotely.html`

**Field constraints**: data-model.md is the canonical source. Tasks cite fields as `data-model.md Entity.field` and do not restate the constraints.

**Decisions taken while generating tasks** (nobody was available to confirm them):

1. plan.md puts the tab icon at `core/src/main/resources/images/symbols/webhook.svg`. In this checkout, symbols live in `war/src/main/resources/images/symbols/` (for example `link.svg`), so the icon task targets that directory.
2. Parameter assembly (research R11) gets its own helper, `core/src/main/java/jenkins/webhooks/delivery/ParameterBuilder.java`. This keeps the work of US2, US6 and US7 out of a single file. The helper is not in the plan's class list.
3. HTTP-level tests for query-string parameters (US7) go in a new suite, `WebhookUrlParametersTest`, instead of `WebhookMappingTest`. This keeps the US2 suite independent of US7. UI tests for creating a hook and showing its secret once (US1) go in a new suite, `WebhookHookPageTest`.
4. The full delivery-time permission re-check (FR-013) is built with the first `DeliveryProcessor` in US1, because a webhook build must never start without it. US5 and US6 add the tests and extend it to more jobs.
5. `DeliveryRedactor` and the `WebhookQueueItemAuthenticator` are foundational. From the first stored delivery and the first webhook build, no credential reaches disk (FR-036) and no build runs as SYSTEM (G3).
6. The deliveries REST API (`…/deliveries/api/json`) is built with US3, which owns the delivery views. The hook list API (`webhooks/api/json`) is built with US10.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, feature flag, localization bundle, icon

- [ ] T001 Create the package directories `core/src/main/java/jenkins/webhooks/{endpoint,delivery,build,callback,ui,cli}/`, the matching `core/src/main/resources/jenkins/webhooks/` tree, and `core/src/test/java/jenkins/webhooks/` and `test/src/test/java/jenkins/webhooks/`. Add a `package-info.java` with a short package Javadoc to each production package.
- [ ] T002 Create `core/src/main/java/jenkins/webhooks/WebhooksFeature.java` with `public static final boolean ENABLED = SystemProperties.getBoolean("jenkins.webhooks.enabled", true)` (FR-046, research R15), annotated `@Restricted(NoExternalUse.class)`.
- [ ] T003 [P] Create `core/src/main/resources/jenkins/webhooks/Messages.properties` (and `Messages.properties` in each sub-package resource directory that needs strings) with the initial keys for the tab name, the outcome names (`received`, `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `error`, `interrupted`) and the validation messages quoted in data-model.md and contracts/rest-api.md (for example "A job can have at most 20 webhooks").
- [ ] T004 [P] Add the tab icon `war/src/main/resources/images/symbols/webhook.svg`, following the style of the existing `link.svg` (decision 1 above). If adding a symbol is rejected in review, fall back to `symbol-link`.
- [ ] T005 [P] Create `core/src/main/java/jenkins/webhooks/WebhooksExtensionFilter.java` (`ExtensionFilter`). When `WebhooksFeature.ENABLED` is false, it drops every extension whose class is in `jenkins.webhooks.*`, except `WebhooksJobProperty.DescriptorImpl` (research R15).
- [ ] T006 [P] Check that no plugin in the update center binds the root URL `/webhook/` (plan.md → Key risks). Record the result, with the date checked, as a note under R6 in `specs/001-inbound-webhook-triggers/research.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The entities, persistence, parsing, security primitives and build plumbing that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Unit tests for foundational components (write first, must fail)

- [ ] T007 [P] Write `core/src/test/java/jenkins/webhooks/WebhookPresetTest.java`. Cover the signature header, event source, delivery-ID header and ref path of each preset (data-model.md §2c), the GitLab merge-request ref rule, the known events and default mappings of research R17, and Generic's default event `trigger`.
- [ ] T008 [P] Write `core/src/test/java/jenkins/webhooks/DeliveryIdTest.java`. A provider ID matching `data-model.md DeliveryRecord.deliveryId` is kept. Longer or ill-formed values cause a generated UUID, and the original is kept in `data-model.md DeliveryRecord.providerDeliveryId` (research R9).
- [ ] T009 [P] Write `core/src/test/java/jenkins/webhooks/JsonPathTest.java`. Cover the grammar in `data-model.md ParameterMapping.path` (`$`, `.name`, `[n]`, `['name']` with `\'` escapes), rejection of invalid paths, how strings, numbers, booleans, objects and arrays are rendered, absent and null values ("no value"), and UTF-8-safe truncation at 4096 bytes with the `truncated` flag (research R10, FR-023).
- [ ] T010 [P] Write `core/src/test/java/jenkins/webhooks/DeliveryRedactorTest.java`. Every header and query parameter listed in FR-036 is replaced by `[redacted]` (header names compared case-insensitively). Any value equal to the secret is redacted. Non-credential values are unchanged. Covers `data-model.md DeliveryRecord.headers` and `DeliveryRecord.queryString` (`redacted` flag, `REDACTED` disposition).
- [ ] T011 [P] Write `core/src/test/java/jenkins/webhooks/SignatureVerifierTest.java`. HMAC-SHA256 hex is accepted for GitHub, Bitbucket Cloud and Generic (hex compared case-insensitively). The GitLab token is compared verbatim. Missing, malformed, wrong and wrong-length values are rejected. The comparison goes through `MessageDigest.isEqual` (research R6).
- [ ] T012 [P] Write `core/src/test/java/jenkins/webhooks/DeliveryLogTest.java` for append and lazy index load, per-hook increasing `data-model.md DeliveryRecord.seq`, `prune(historySize)` keeping only terminal records beyond the size, and `received` records rewritten to `interrupted` on load (FR-038). Use a temp directory and no JenkinsRule.

### Hook configuration model

- [ ] T013 [P] Implement `core/src/main/java/jenkins/webhooks/WebhookPreset.java`: the enum `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` with `signatureHeader()`, `eventOf(headers, parsedBody)`, `deliveryIdHeader()`, `refOf(event, parsedBody)`, `knownEvents()`, `defaultMappings()` and `acceptsFreeTextEvents()`, as in data-model.md §2c and research R17.
- [ ] T014 [P] Implement `core/src/main/java/jenkins/webhooks/ParameterMapping.java` (XStream-serializable, `@DataBoundConstructor`), validating `data-model.md ParameterMapping.parameter` and `ParameterMapping.path`. Path validation calls `JsonPath.parse` (next task).
- [ ] T015 [P] Implement `core/src/main/java/jenkins/webhooks/delivery/JsonPath.java`: a parser and evaluator over `net.sf.json` values, with byte-bounded truncation (research R10). Must satisfy `JsonPathTest`.
- [ ] T016 [P] Implement `core/src/main/java/jenkins/webhooks/HookHistoryEntry.java` with `data-model.md HookHistoryEntry.type`, `HookHistoryEntry.user`, `HookHistoryEntry.timestamp`, `HookHistoryEntry.changedFields`, `HookHistoryEntry.previousOwner` and `HookHistoryEntry.newOwner`, plus a `getDisplayMessage()` that renders "ownership changed from A to B on edit (fields)" and "… by take ownership" from `Messages`.
- [ ] T017 Implement `core/src/main/java/jenkins/webhooks/Webhook.java` (the hook entity, no web methods yet) with fields and validation for `data-model.md Webhook.id`, `Webhook.name`, `Webhook.preset`, `Webhook.secret`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.allowedUrlParameters`, `Webhook.additionalJobs`, `Webhook.callbackUrl`, `Webhook.allowedCallbackPrefixes`, `Webhook.enabled`, `Webhook.owner`, `Webhook.createdBy`/`Webhook.createdAt`, `Webhook.lastEditedBy`/`Webhook.lastEditedAt` and `Webhook.history`. Also implement the static factories `newHook(preset, name, owner)`, which generates the ID and secret with `SecureRandom`, `getUrl()`, `getJob()`, `guardedFingerprint()` (SHA-256 over the guarded fields listed in data-model.md §2) and `diffGuardedFields(Webhook other)`, which returns changed field names. Depends on the four preceding tasks.
- [ ] T018 [P] Create `core/src/main/java/jenkins/webhooks/WebhookConfigurationException.java` (extends `IOException`), carrying a user-facing message that names the offending entry (FR-011).
- [ ] T019 Implement `core/src/main/java/jenkins/webhooks/WebhooksJobProperty.java` (`JobProperty<Job<?, ?>>`, `DescriptorImpl` with no `config.jelly`). It holds `data-model.md WebhooksJobProperty.hooks`. `reconfigure(req, form)` returns `this`. Provide `getHook(id)`, `addHook` (refuses a 21st hook with the data-model message), `removeHook` and `save()` via the owning job. Remove the property from the job when the list becomes empty (research R3). Leave `setOwner(Job)` as a plain super call here; US5 adds reconciliation.
- [ ] T020 [P] Implement `core/src/main/java/jenkins/webhooks/WebhooksDescriptorVisibilityFilter.java` (`DescriptorVisibilityFilter`), which hides `WebhooksJobProperty.DescriptorImpl` from the job configure page (research R3).
- [ ] T021 Edit `core/src/main/java/hudson/model/Job.java` `doConfigSubmit`. In the `jsonProperties == null` branch, replace `t.clear()` with `t.rebuild(req, new JSONObject(), JobPropertyDescriptor.getPropertyDescriptors(Job.this.getClass()))`, so that hidden reconfigurable properties survive (research R3). Add a regression test, `test/src/test/java/hudson/model/JobHiddenPropertyRetentionTest.java`, showing that a reconfigurable hidden property survives a Configure-form save with and without a `properties` section.
- [ ] T022 Implement `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` (an `@Extension` singleton). It holds `hookId → TrustedHookState{jobFullName, owner, guardedFingerprint}` (`data-model.md WebhookRegistry`) and provides `resolve(hookId)` for O(1) routing, `register`/`unregister`, an `@Initializer(after = InitMilestone.JOBS_LOADED)` rebuild, and an inner `ItemListener` for `onCreated`, `onUpdated`, `onDeleted` and `onLocationChanged` (research R4). The `onCopied` safety net is added in US5.
- [ ] T023 [P] Implement `core/src/main/java/jenkins/webhooks/WebhookGlobalConfiguration.java` (`GlobalConfiguration`, `@Symbol("webhooks")`) with `data-model.md WebhookGlobalConfiguration.workers`, `WebhookGlobalConfiguration.historySize` and `WebhookGlobalConfiguration.callbackTimeoutSeconds`, including their `doCheck*` validators. Add the view `core/src/main/resources/jenkins/webhooks/WebhookGlobalConfiguration/config.jelly` and the help files `help-workers.html`, `help-historySize.html` and `help-callbackTimeoutSeconds.html` (FR-045).

### Delivery model and persistence

- [ ] T024 [P] Implement `core/src/main/java/jenkins/webhooks/delivery/DeliveryOutcome.java` (the outcome enum of data-model.md §3c) and `core/src/main/java/jenkins/webhooks/delivery/DeliveryRecord.java`, with nested `HeaderEntry`, `QueryEntry`, `ParameterResolution`, `TargetJobResult`, `CallbackState` and `CallbackAttempt`. Make them XStream-serializable and annotate them with `@ExportedBean`/`@Exported` (detail fields only at depth ≥ 1). The fields are `data-model.md DeliveryRecord.seq`, `DeliveryRecord.deliveryId`, `DeliveryRecord.providerDeliveryId`, `DeliveryRecord.hookId`, `DeliveryRecord.receivedAt`, `DeliveryRecord.acknowledgedAt`, `DeliveryRecord.sourceAddress`, `DeliveryRecord.method`, `DeliveryRecord.contentType`, `DeliveryRecord.headers`, `DeliveryRecord.queryString`, `DeliveryRecord.signatureVerified`, `DeliveryRecord.event`, `DeliveryRecord.ref`, `DeliveryRecord.outcome`, `DeliveryRecord.reason`, `DeliveryRecord.parameters`, `DeliveryRecord.targets`, `DeliveryRecord.callback`, `DeliveryRecord.originalDeliveryId`/`DeliveryRecord.originalSeq`, `DeliveryRecord.redeliveredBy` and `DeliveryRecord.runAs`; `data-model.md TargetJobResult.jobFullName`, `TargetJobResult.primary`, `TargetJobResult.status`, `TargetJobResult.skipReason`, `TargetJobResult.queueId`, `TargetJobResult.buildNumber`, `TargetJobResult.result` and `TargetJobResult.droppedParameters`; and `data-model.md CallbackState.destination`, `CallbackState.destinationSource`, `CallbackState.rejectedDeliveryUrl`, `CallbackState.state`, `CallbackState.attempts` and `CallbackState.payloadResult`.
- [ ] T025 [P] Implement `core/src/main/java/jenkins/webhooks/delivery/RejectedRequestRecord.java` with `data-model.md RejectedRequestRecord.at`, `RejectedRequestRecord.sourceAddress`, `RejectedRequestRecord.hookId`, `RejectedRequestRecord.presentedDeliveryId` and `RejectedRequestRecord.reason`. It has no headers and no body (FR-037).
- [ ] T026 Implement `core/src/main/java/jenkins/webhooks/delivery/DeliveryStore.java`. It handles `<job rootDir>/webhooks/<hookId>/deliveries/<seq>.xml` via `XmlFile`/`AtomicFileWriter`, `<seq>.body` written once (the implicit `data-model.md DeliveryRecord.bodyFile`), and `rejected.xml` as a ring buffer of 100 entries with saves debounced to at most once per second. It also provides `deleteHook(job, hookId)` and `listRecordHeaders(job, hookId)` (research R8). Depends on the previous two tasks.
- [ ] T027 Implement `core/src/main/java/jenkins/webhooks/delivery/DeliveryLog.java`: a lazily loaded per-hook index of `deliveryId → seq` plus outcome and `receivedAt`, `append(record)`, `nextSeq()`, `prune(historySize)` for terminal records only, an in-JVM in-flight set, and `received → interrupted` rewriting on load (data-model.md §3d, research R8). Leave `claim`/`release` for US4. Must satisfy `DeliveryLogTest`.
- [ ] T028 [P] Implement `core/src/main/java/jenkins/webhooks/delivery/PayloadParser.java`. It parses JSON with `net.sf.json`, using a linear depth pre-scan that rejects nesting deeper than 256. It decodes `application/x-www-form-urlencoded` bodies by their `payload` field. Any other content type gives the error "unsupported content type". Each failure returns a parse-error reason for outcome `error` (research R10, contracts/webhook-endpoint.md).

### Security primitives

- [ ] T029 [P] Implement `core/src/main/java/jenkins/webhooks/endpoint/SignatureVerifier.java`. It uses `javax.crypto.Mac` HmacSHA256 over the raw bytes and `MessageDigest.isEqual` on hex-decoded values. For GitLab, it compares the SHA-256 digests of both tokens (research R6, FR-016). Must satisfy `SignatureVerifierTest`.
- [ ] T030 [P] Implement `core/src/main/java/jenkins/webhooks/endpoint/BoundedBody.java`. It refuses a `Content-Length` over 5,242,880 bytes up front and aborts a stream that reaches 5 MB + 1 byte, signalling `413` in both cases (research R6).
- [ ] T031 [P] Implement `core/src/main/java/jenkins/webhooks/endpoint/DeliveryRedactor.java`, which redacts headers and query parameters before storage as `[redacted]` (FR-036, research R13). It fills `data-model.md DeliveryRecord.headers` and `DeliveryRecord.queryString` with their `redacted` flags. Must satisfy `DeliveryRedactorTest`.

### Build plumbing

- [ ] T032 [P] Implement `core/src/main/java/jenkins/webhooks/build/WebhookCause.java` (extends `Cause`) with `data-model.md WebhookCause.hookId`, `WebhookCause.hookName`, `WebhookCause.deliveryId`, `WebhookCause.sourceAddress`, `WebhookCause.runAs` and `WebhookCause.redeliveredBy`. Implement `getShortDescription()` (FR-014) and `equals`/`hashCode` over hook and delivery. Add the view `core/src/main/resources/jenkins/webhooks/build/WebhookCause/description.jelly`.
- [ ] T033 [P] Implement `core/src/main/java/jenkins/webhooks/build/WebhookTriggerAction.java` (`InvisibleAction`, `FoldableAction`) with `data-model.md WebhookTriggerAction.runAs` and `WebhookTriggerAction.deliveries` (`DeliveryRef{jobFullName, hookId, seq}`). `foldIntoExisting` appends the delivery ref and keeps the existing `runAs` (data-model.md §6).
- [ ] T034 Implement `core/src/main/java/jenkins/webhooks/build/WebhookQueueItemAuthenticator.java` and `core/src/main/java/jenkins/webhooks/build/WebhookQueueItemAuthenticatorProvider.java` (`@Extension(ordinal = 100)`). They answer only for items that carry `WebhookTriggerAction`, return `User.getById(runAs, false).impersonate2()`, and fall back to `Jenkins.ANONYMOUS2` (never SYSTEM) when the user cannot be resolved (research R5). Depends on `WebhookTriggerAction`.
- [ ] T035 Implement `core/src/main/java/jenkins/webhooks/delivery/WebhookDispatcher.java` (an `@Extension`). It is a `ThreadPoolExecutor` sized from `data-model.md WebhookGlobalConfiguration.workers`, with an `ArrayBlockingQueue(10_000)` and `NamingThreadFactory`/`DaemonThreadFactory`, wrapped for error logging. It provides `offer(Runnable)`, which returns false when the backlog is full, `backlogDepth()`, and a resize when the setting changes (research R7, R15).

**Checkpoint**: The model, persistence, parsing, signature, redaction and run-as plumbing compile, and the unit tests above pass. User stories can now start.

---

## Phase 3: User Story 1 - Connect a forge repository to a job (Priority: P1) 🎯 MVP

**Goal**: A job owner creates a GitHub, GitLab, Bitbucket Cloud or Generic hook from the job's Webhooks tab and copies its URL and one-time secret. A correctly signed delivery for a selected event starts a build, whose cause names the hook, the delivery and the source address.

**Independent Test**: Create a GitHub hook on a test job. Send a correctly signed `push` → `202 {"delivery": …}` and a build starts. The same body with a wrong signature → `403` and no build. An `issues` event → `202` and recorded `filtered`. An unknown hook ID → `404`.

### Tests for User Story 1 ⚠️

- [ ] T036 [P] [US1] Write `test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java` (JenkinsRule). Cover:
  - `202` with the delivery ID and a started build whose `WebhookCause` names the hook, delivery and address;
  - `403` plus a rejected record for missing and wrong signatures under each of the four presets (FR-016);
  - `403` for a `token` query parameter without a signature;
  - `404` for an unknown ID, with nothing recorded;
  - `405` for GET;
  - `413` for a body over 5 MB (by header and by stream);
  - `202` plus `disabled` for a signed delivery to a disabled hook, and `403` for an unsigned one;
  - `202` plus `filtered` with "event `issues` is not selected";
  - an invalid JSON body with a valid signature → outcome `error`;
  - an unusable provider delivery ID → a generated ID, with the provider value kept.
- [ ] T037 [P] [US1] Write `test/src/test/java/jenkins/webhooks/WebhookHookPageTest.java` (HtmlUnit). Cover:
  - an Item/Configure user creates a GitHub hook with `push` and `pull_request`, and the URL and secret are shown once with copy buttons;
  - reloading or revisiting `…/secret` no longer shows the secret, and the response has `Cache-Control: no-store`;
  - a GitLab hook accepts a custom secret;
  - Regenerate shows a new secret once;
  - creating a 21st hook is refused;
  - an Item/Read user sees the Webhooks tab but not the create, regenerate or delete actions;
  - the Generic hook page shows the signed `curl` example (FR-006).

### Implementation for User Story 1

- [ ] T038 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookOwnership.java` with `validateOwner(User owner, Job<?, ?> hookJob, List<String> additionalJobs)`. Under `ACL.as2(owner.impersonate2())`, each job must resolve, be visible and grant Item/Build. Otherwise throw `WebhookConfigurationException` with "a job you cannot access" or "`<user>` cannot build `<job>`" (FR-011, research R4 step 4). Also implement `assignCreator(Webhook, User)` for `data-model.md Webhook.owner`, `Webhook.createdBy` and `Webhook.createdAt`. Edit-transfer rules come in US5.
- [ ] T039 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/endpoint/WebhookCrumbExclusion.java` (`CrumbExclusion`), which exempts paths starting with `/webhook/`, following `ApiCrumbExclusion` (research R6).
- [ ] T040 [US1] Implement `core/src/main/java/jenkins/webhooks/delivery/DeliveryProcessor.java`. On a dispatcher worker it:
  - loads the stored body;
  - parses it with `PayloadParser` (a parse failure gives outcome `error` with the reason);
  - extracts the event via `WebhookPreset` and filters on `data-model.md Webhook.events`, giving `filtered` with "event `<e>` is not selected";
  - resolves the run-as identity from `data-model.md DeliveryRecord.runAs` (the owner at processing time);
  - re-checks FR-013 for the hook's own job (the user exists, is not disabled, can see the job, has Item/Build, and the job is a buildable `ParameterizedJob`), and otherwise skips the job with a `data-model.md TargetJobResult.skipReason`;
  - schedules with `Queue.schedule2(job, quietPeriod, CauseAction(WebhookCause), WebhookTriggerAction)`, recording `TargetJobResult.status` `SCHEDULED` or `MERGED` and `TargetJobResult.queueId`;
  - sets the outcome to `triggered`, or `error` if no build started (research R7, R11).

  Workers use `ACL.SYSTEM2` only for lookups. Parameters come in US2.
- [ ] T041 [US1] Implement `core/src/main/java/jenkins/webhooks/endpoint/HookReceiver.java`. Follow the processing order in contracts/webhook-endpoint.md:
  1. answer 405 with `Allow: POST` to anything but POST;
  2. read the body through `BoundedBody` (413);
  3. verify with `SignatureVerifier`; on failure, append a `RejectedRequestRecord` with the matching `data-model.md RejectedRequestRecord.reason` (including "token query parameter is not accepted; sign the request") and answer 403 `{"error":"invalid signature"}`;
  4. for a disabled hook, store a `disabled` record and answer 202 with `status`;
  5. derive the delivery ID (research R9);
  6. redact with `DeliveryRedactor`, set `data-model.md DeliveryRecord.signatureVerified`, and persist a `received` record and its body via `DeliveryStore`/`DeliveryLog`;
  7. `WebhookDispatcher.offer(DeliveryProcessor)`; if that fails, delete the record and answer 503 with `Retry-After: 30`;
  8. set `data-model.md DeliveryRecord.acknowledgedAt` and answer 202 `{"delivery": id}`.

  Duplicate claiming is added in US4.
- [ ] T042 [US1] Implement `core/src/main/java/jenkins/webhooks/endpoint/WebhookEndpoint.java` (`UnprotectedRootAction`, url `webhook`). `getDynamic(hookId)` resolves through `WebhookRegistry` and returns a `HookReceiver`. Return 404 for an unknown ID, a malformed ID (anything other than 32 lowercase hex characters) or a disabled feature, before reading the body.
- [ ] T043 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/ui/WebhooksTabFactory.java` (`TransientActionFactory<Job>`, following `jenkins.job.OverviewTabFactory`). It contributes the tab only for `ParameterizedJob`s, when `WebhooksFeature.ENABLED` is set and the user has Item/Read (research R14, R17).
- [ ] T044 [US1] Implement `core/src/main/java/jenkins/webhooks/ui/WebhooksTab.java` (`jenkins.model.Tab`, url `webhooks`, icon `symbol-webhook`). Provide:
  - `getHooks()`;
  - `getDynamic(hookId)`, which returns the `Webhook`;
  - `@POST doCreate` (Item/Configure; reads `name`, `preset`, `events` and the optional GitLab `customSecret`; validates `data-model.md Webhook.name`, `Webhook.events` and `Webhook.secret`; pre-fills `Webhook.mappings` from the preset; calls `WebhookOwnership.validateOwner`; adds a `CREATED` history entry; saves the job; registers the hook in `WebhookRegistry`; puts the plain secret in a single-use session key and redirects to `<hookId>/secret`);
  - `doCheckName`.
- [ ] T045 [US1] Add the Webhook-page web methods to `core/src/main/java/jenkins/webhooks/Webhook.java`:
  - `doSecret`: reads and removes the single-use session key, sets `Cache-Control: no-store`, and otherwise redirects to the hook page;
  - `@POST @RequirePOST doRegenerateSecret` (Item/Configure, `SECRET_REGENERATED` history entry, redirect to `secret`);
  - `doEnable` / `doDisable` (Item/Configure, `ENABLED`/`DISABLED` history entries);
  - `doDoDelete` (Item/Configure; removes the hook from `WebhooksJobProperty`, unregisters it, calls `DeliveryStore.deleteHook` (FR-039));
  - a basic `doConfigSubmit` for `name` and `events`.

  Ownership transfer on edit is added in US5.
- [ ] T046 [P] [US1] Create the Webhooks tab views `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/index.jelly` (hooks list: name, preset, enabled, owner, URL with copy button, Add webhook button for Item/Configure) and `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/newHook.jelly` (name, preset select, event multi-select from `knownEvents()` or free text for Generic, a GitLab "use my own secret" option). Add the matching `.properties` files.
- [ ] T047 [P] [US1] Create the hook views:
  - `core/src/main/resources/jenkins/webhooks/Webhook/index.jelly`: owner at the top, URL, preset, events, change history from `HookHistoryEntry.getDisplayMessage()`, action buttons for Item/Configure, and for Generic hooks a `curl` + `openssl dgst -sha256 -hmac` example matching contracts/webhook-endpoint.md (FR-006);
  - `core/src/main/resources/jenkins/webhooks/Webhook/configure.jelly`;
  - `core/src/main/resources/jenkins/webhooks/Webhook/secret.jelly`: secret shown once with `<l:copyButton>`, plus the URL.

  Add the matching `.properties` files.
- [ ] T048 [US1] On job delete, have the `ItemListener` in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` unregister all of the job's hooks. Delivery files go with the job's root directory (FR-039).

**Checkpoint**: US1 is fully functional. `WebhookEndpointTest` and `WebhookHookPageTest` pass, and quickstart Scenario A steps 1, 2, 5 and 6 work by hand.

---

## Phase 4: User Story 2 - Map payload fields to build parameters (Priority: P1)

**Goal**: Mapping rows `parameter ← $.path` (pre-filled per preset) and an optional ref glob decide what is built.

**Independent Test**: Use the mappings `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id` with the ref pattern `refs/heads/main`. A push to `main` builds with the mapped values. A push to `refs/heads/feature/x` is `filtered` with the ref and pattern in the reason.

### Tests for User Story 2 ⚠️

- [ ] T049 [P] [US2] Write `test/src/test/java/jenkins/webhooks/WebhookMappingTest.java` (JenkinsRule). Cover:
  - mapped values reach the build (`BRANCH=refs/heads/main`, `GIT_SHA=abc123`);
  - glob semantics (`*` within a segment, `**` across segments);
  - a ref that does not match is `filtered` with "ref `…` does not match `…`";
  - a ref pattern with no ref in the delivery (`ping`) gives "no ref in delivery";
  - a missing path falls back to the job default and is marked `missing`;
  - a value over 4 KB is truncated and flagged;
  - a parameter the job does not define is dropped and recorded;
  - a choice value not in the list falls back to the default with a reason;
  - the GitLab merge-request ref uses `target_branch`.

### Implementation for User Story 2

- [ ] T050 [P] [US2] Implement `core/src/main/java/jenkins/webhooks/delivery/ParameterBuilder.java` (decision 2). It evaluates `data-model.md Webhook.mappings` with `JsonPath` into `data-model.md DeliveryRecord.parameters` (`source = BODY`, `truncated`, `missing`). Per target job, it builds a `ParametersAction` from the job's `ParametersDefinitionProperty`: an override goes through `SimpleParameterDefinition.createValue(String)`, and anything else (or an `IllegalArgumentException`) uses `getDefaultParameterValue()` with the reason recorded. Undefined names go into `data-model.md TargetJobResult.droppedParameters`. The reserved name `callback_url` is never passed (FR-025, research R11). It exposes a hook for query-string overrides, which US7 fills in.
- [ ] T051 [US2] Extend `core/src/main/java/jenkins/webhooks/delivery/DeliveryProcessor.java`. Extract the ref via `WebhookPreset.refOf` into `data-model.md DeliveryRecord.ref`. When `data-model.md Webhook.refPattern` is set, match it with `SelectorUtils.matchPath(pattern, ref, true)`, and record `filtered` with "ref `<ref>` does not match `<pattern>`" or "no ref in delivery". Add the `ParametersAction` from `ParameterBuilder` to the scheduled actions (FR-022, research R10).
- [ ] T052 [US2] Extend `doCreate` in `core/src/main/java/jenkins/webhooks/ui/WebhooksTab.java` and `doConfigSubmit` in `core/src/main/java/jenkins/webhooks/Webhook.java` to accept `refPattern` and the `mappings` rows, validating `data-model.md Webhook.refPattern`, `Webhook.mappings`, `ParameterMapping.parameter` and `ParameterMapping.path`. Add `doCheckRefPattern` and `doCheckPath`, which reports `JsonPath` parse errors.
- [ ] T053 [P] [US2] Add the ref-pattern field and an `<f:repeatable>` mapping editor (rows pre-filled from `WebhookPreset.defaultMappings()`) to `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/newHook.jelly` and `core/src/main/resources/jenkins/webhooks/Webhook/configure.jelly`. Show the ref pattern and mappings on `core/src/main/resources/jenkins/webhooks/Webhook/index.jelly`.

**Checkpoint**: US1 and US2 work together, and each passes its own suite.

---

## Phase 5: User Story 3 - See why a delivery did or did not build (Priority: P1)

**Goal**: An Item/Read user opens the Deliveries tab, sees each delivery's outcome and reason, and expands a delivery to see the redacted request next to the mapped parameters.

**Independent Test**: Send triggered, filtered, duplicate, disabled and rejected deliveries. As an Item/Read-only user, every row shows time, address, event, ID, outcome and reason. Expanding a delivery shows the headers (credentials `[redacted]`), the query, the body and the mapped parameters. A user without Item/Read is refused.

### Tests for User Story 3 ⚠️

- [ ] T054 [P] [US3] Write `test/src/test/java/jenkins/webhooks/WebhookDeliveriesViewTest.java` (JenkinsRule + HtmlUnit). Cover:
  - the per-hook list as an Item/Read user, showing time, source address, event, ID, outcome, reason, linked builds and callback outcome;
  - the expanded delivery shows the headers, query string, body, mapped, dropped and ignored parameters, and "signature check passed";
  - `X-Gitlab-Token`, `X-Hub-Signature-256`, `Authorization`, `Cookie` and `token` values are `[redacted]` in the UI and in `deliveries/api/json?depth=1`, and no stored file contains the secret;
  - a build in a job the viewer cannot read is shown as hidden, with no name or link (FR-028);
  - rejected requests appear in their own list without headers or body, and 150 rejected requests do not push out authenticated deliveries;
  - a user without Item/Read gets the same response as for any hidden job;
  - `depth=0` omits the detail fields.

### Implementation for User Story 3

- [ ] T055 [P] [US3] Implement `core/src/main/java/jenkins/webhooks/ui/DeliveriesView.java`, the per-hook view reached as `Webhook.getDeliveries()`. Provide:
  - a paged list (newest first, 50 per page) from `DeliveryLog`;
  - `getDynamic(deliveryId)`, which returns the `DeliveryRecord`;
  - `getRejected()`, which returns the `RejectedRequestRecord` list;
  - `@Exported` API `deliveries`, honoring depth per contracts/rest-api.md;
  - Item/Read checks on every entry point.
- [ ] T056 [US3] Add `getDeliveries()` to `core/src/main/java/jenkins/webhooks/Webhook.java`. It returns a `DeliveriesView` and refuses access without Item/Read on the job.
- [ ] T057 [P] [US3] Add viewer-aware rendering helpers to `core/src/main/java/jenkins/webhooks/delivery/DeliveryRecord.java`. `getVisibleTargets()` hides the job name and URL of any `data-model.md TargetJobResult.jobFullName` the current user cannot see, renders it as "a job you cannot access", and exports `{"hidden": true, status}` (FR-028, research R17). `getBodyText()` reads `<seq>.body` lazily as UTF-8.
- [ ] T058 [P] [US3] Create `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/deliveries.jelly`, the Deliveries sub-tab grouped per hook (FR-034). Add the matching `.properties` file and a "Deliveries" sub-tab link in `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/index.jelly`.
- [ ] T059 [P] [US3] Create `core/src/main/resources/jenkins/webhooks/ui/DeliveriesView/index.jelly`, the per-hook delivery table with the rejected-requests section and its time window. Also create `core/src/main/resources/jenkins/webhooks/delivery/DeliveryRecord/index.jelly`, the expanded delivery (FR-035): headers with redaction markers, query entries with `data-model.md DeliveryRecord.queryString` disposition, the body in a `<pre>`, parameters, targets with skip reasons, a link to the original for duplicates and redeliveries, and the callback block. Add the matching `.properties` files.

**Checkpoint**: US1–US3 work independently. A reader can diagnose quickstart Scenario B.

---

## Phase 6: User Story 4 - Retries never double-deploy (Priority: P1)

**Goal**: A repeated delivery ID, even one that arrives while the first copy is still in flight, is recorded as `duplicate` and starts nothing.

**Independent Test**: Send the same signed delivery twice, both one after the other and concurrently. Exactly one build starts, and there is one `duplicate` record.

### Tests for User Story 4 ⚠️

- [ ] T060 [P] [US4] Write `test/src/test/java/jenkins/webhooks/WebhookDuplicateTest.java` (JenkinsRule). Cover:
  - a sequential duplicate gives `202` with `status: duplicate` and a reference to the original;
  - concurrent copies, with the first held in `DeliveryProcessor` by a `CountDownLatch`, start exactly one build (SC-004);
  - a `rejected` request with ID X does not prevent a later valid X;
  - a backlog-full `503` rolls back the claim, so the provider's retry is accepted (use a test hook to make `WebhookDispatcher.offer` return false);
  - after the history size is reduced, pruned IDs are accepted again.
- [ ] T061 [P] [US4] Add claim and release cases to `core/src/test/java/jenkins/webhooks/DeliveryLogTest.java`: atomic `claim` under 32 threads, `release` on rollback, and in-flight IDs counted.

### Implementation for User Story 4

- [ ] T062 [US4] Add `claim(deliveryId)` to `core/src/main/java/jenkins/webhooks/delivery/DeliveryLog.java`. Under the log lock, it inserts the ID or returns the original seq. Also add `release(deliveryId)` (data-model.md §3d, FR-026). Rejected requests never call `claim`.
- [ ] T063 [US4] Wire duplicate handling into `core/src/main/java/jenkins/webhooks/endpoint/HookReceiver.java`. After verification and the disabled check, `claim` the ID. On a duplicate, store a `duplicate` record with `data-model.md DeliveryRecord.originalDeliveryId` and `DeliveryRecord.originalSeq` and answer 202 with `status: duplicate`. On a failed `offer`, call `release` before deleting the record and answering 503.

**Checkpoint**: Retries are idempotent, and the US1–US3 suites still pass.

---

## Phase 7: User Story 5 - Builds run with an accountable identity, and teams keep hooks working (Priority: P1)

**Goal**: Builds run as the hook owner. A non-owner who edits guarded fields becomes the owner. Take ownership works. FR-011 is enforced on every save path. The owner in submitted XML is not trusted, and copied jobs get regenerated, disabled hooks.

**Independent Test**: User A creates a hook on J. User B, who cannot build K, cannot add K. B can change the ref pattern, after which B is the owner and builds run as B. Spoofing `<owner>` through `config.xml` does not work.

### Tests for User Story 5 ⚠️

- [ ] T064 [P] [US5] Write `test/src/test/java/jenkins/webhooks/WebhookOwnershipTest.java` (JenkinsRule with `MockAuthorizationStrategy`). Cover:
  - the build runs as the owner (`Jenkins.getAuthentication2()` inside the build, and the cause shows "running as");
  - a non-owner edit of each guarded field transfers ownership with an "ownership changed from A to B on edit" entry naming the fields;
  - a `name`-only edit and a secret regeneration do not transfer ownership;
  - FR-011 refusal names the job, or says "a job you cannot access";
  - Take ownership;
  - an owner who is deleted, disabled or lost Build gets the job skipped with a reason and outcome `error`;
  - XML `POST config.xml` and `update-job` with a spoofed `<owner>` make the submitter the owner, while an admin submitter is honored;
  - a failed XML reconciliation returns 400 and leaves the in-memory and on-disk configuration unchanged;
  - a hook ID pasted into another job is regenerated;
  - a copied job gets new IDs, new secrets, the copier as owner and disabled hooks;
  - the Authorize Project-style global authenticator does not affect non-webhook builds.

### Implementation for User Story 5

- [ ] T065 [US5] Extend `core/src/main/java/jenkins/webhooks/WebhookOwnership.java` with:
  - `applyEdit(Webhook before, Webhook after, User editor)`: uses `Webhook.diffGuardedFields`; if the editor is not the owner and guarded fields changed, sets `data-model.md Webhook.owner` to the editor and adds an `OWNERSHIP_CHANGED` `HookHistoryEntry` with `data-model.md HookHistoryEntry.changedFields`, `HookHistoryEntry.previousOwner` and `HookHistoryEntry.newOwner`; always adds an `EDITED` entry and sets `Webhook.lastEditedBy` and `Webhook.lastEditedAt`;
  - `takeOwnership(Webhook, User)`;
  - `reconcileXml(Job, List<Webhook> submitted, Authentication submitter)`, implementing research R4 steps 1–4 against `WebhookRegistry` trusted state and producing a `REGENERATED_ON_COPY` entry for colliding IDs.

  Each path ends with `validateOwner` (FR-010, FR-011, FR-012).
- [ ] T066 [US5] Route `doConfigSubmit`, `doEnable` and `doDisable` in `core/src/main/java/jenkins/webhooks/Webhook.java` through `WebhookOwnership.applyEdit` and `validateOwner`, returning a `FormException`/400 on refusal. Add `@POST @RequirePOST doTakeOwnership` (Item/Configure). Update the `WebhookRegistry` trusted state after each successful save.
- [ ] T067 [US5] Override `setOwner(Job)` in `core/src/main/java/jenkins/webhooks/WebhooksJobProperty.java`. When `Items.currentlyUpdatingByXml()` is true, call `WebhookOwnership.reconcileXml` with `Jenkins.getAuthentication2()` and let `WebhookConfigurationException` propagate (research R4).
- [ ] T068 [US5] Harden `updateByXml` in `core/src/main/java/hudson/model/AbstractItem.java`. When the `onLoad` step throws `IOException`, re-unmarshal the on-disk `config.xml` into `this`, re-run `onLoad`, then rethrow (research R4). Add `test/src/test/java/hudson/model/AbstractItemUpdateByXmlRollbackTest.java`, which uses a test `JobProperty` that throws from `setOwner` to show the in-memory state is restored. Also verify there that `createProjectFromXML` deletes the half-created item on failure.
- [ ] T069 [US5] Add `onCopied` handling to the `ItemListener` in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`. Every hook on the copy must end up with a fresh `data-model.md Webhook.id`, a fresh `Webhook.secret`, the copier as `Webhook.owner` and `Webhook.enabled = false`, with a `REGENERATED_ON_COPY` history entry, even when the copy's load ran before the registry knew the source (FR-012).
- [ ] T070 [P] [US5] Show "Builds run as `<owner>`" at the top of `core/src/main/resources/jenkins/webhooks/Webhook/index.jelly`, along with a Take ownership button for Item/Configure users who are not the owner. Add a note on `configure.jelly` that saving changes to guarded fields makes the editor the owner. Add the strings to the `.properties` files.

**Checkpoint**: The G3 guarantees hold on the UI and XML save paths. All P1 stories are complete.

---

## Phase 8: User Story 6 - One delivery starts several jobs (Priority: P2)

**Goal**: A hook also starts up to 50 additional jobs, given by full name. Each job receives only the parameters it defines and is checked separately against the run-as identity.

**Independent Test**: Configure a hook with three additional jobs and send one delivery. Four builds start, and all four are listed on the delivery. A deleted or disabled additional job is skipped with a reason, and the others still start.

### Tests for User Story 6 ⚠️

- [ ] T071 [P] [US6] Write `test/src/test/java/jenkins/webhooks/WebhookFanOutTest.java` (JenkinsRule). Cover:
  - four builds start from one delivery, with full names inside folders (`halden/services/svc-billing`);
  - per-job parameter filtering (`BRANCH` only for the job that lacks `GIT_SHA`);
  - deleted, renamed and disabled additional jobs are skipped with reasons while the others start;
  - an owner who lacks Build on one additional job gets only that job skipped ("owner `alice` lacks Build on `svc-ledger`");
  - saving with more than 50 entries, or with the hook's own job, is refused;
  - an Item/Read viewer without access to an additional job sees "a job you cannot access" on the hook page and in the delivery.

### Implementation for User Story 6

- [ ] T072 [US6] Extend `core/src/main/java/jenkins/webhooks/delivery/DeliveryProcessor.java` to iterate the hook's own job plus `data-model.md Webhook.additionalJobs`. Run the FR-013 checks per job, giving "job not found", "job is disabled", "owner `<u>` lacks Build on `<job>`" or "owner does not exist or is disabled". Use `ParameterBuilder` per job and record one `TargetJobResult` per entry, with `data-model.md TargetJobResult.primary` set only for the hook's own job (FR-027).
- [ ] T073 [US6] Accept `additionalJobs` in `doCreate` in `core/src/main/java/jenkins/webhooks/ui/WebhooksTab.java` and in `doConfigSubmit` in `core/src/main/java/jenkins/webhooks/Webhook.java`, validating `data-model.md Webhook.additionalJobs` through `WebhookOwnership.validateOwner`. Add `doCheckAdditionalJobs` and an `AutoCompletionCandidates` job-name completion limited to jobs the user can see.
- [ ] T074 [P] [US6] Add the additional-jobs editor to `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/newHook.jelly` and `core/src/main/resources/jenkins/webhooks/Webhook/configure.jelly`. Render the list on `core/src/main/resources/jenkins/webhooks/Webhook/index.jelly`, masking entries the viewer cannot see via a new `Webhook.getVisibleAdditionalJobs()` helper in `core/src/main/java/jenkins/webhooks/Webhook.java` (FR-028).

**Checkpoint**: Fan-out works. US1–US5 suites still pass.

---

## Phase 9: User Story 7 - Internal tools: query-string parameters and result callback (Priority: P2)

**Goal**: Allowed URL parameters override body mappings. After every build of a delivery completes, exactly one result POST goes to an allowed destination. The callback is proxy-aware, retried, redirect-checked on every hop and restart-safe.

**Independent Test**: Set up a Generic hook with allowed URL parameter `ENV` and callback prefix `http://localhost:<port>/cb/`. Send `?ENV=prod-eu&DRY_RUN=false` with a per-request `callback_url`. The build gets `ENV=prod-eu`, `DRY_RUN` is "not allowed for this hook", and exactly one result is posted to the per-request URL. Its outcome is shown on the delivery.

### Tests for User Story 7 ⚠️

- [ ] T075 [P] [US7] Write `core/src/test/java/jenkins/webhooks/CallbackDestinationsTest.java`. Cover:
  - a delivery-supplied URL matching an allowed prefix is chosen, after normalization (lowercase scheme and host, default port removed);
  - URLs with userinfo, non-http(s) schemes and non-matching URLs are rejected, falling back to `data-model.md Webhook.callbackUrl`;
  - with nothing configured, the result is "no callback destination";
  - redirect-hop allow checks.
- [ ] T076 [P] [US7] Write `test/src/test/java/jenkins/webhooks/WebhookUrlParametersTest.java` (JenkinsRule). Cover:
  - an allowed `ENV` overrides the body mapping (`source = QUERY`);
  - a name that is not allowed is ignored with `NOT_ALLOWED`;
  - `callback_url` in the query string is honored only when it is listed and never passed to a build;
  - `token` is stored redacted.
- [ ] T077 [P] [US7] Write `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java` (JenkinsRule with an embedded `com.sun.net.httpserver.HttpServer` receiver). Cover:
  - exactly one POST after all builds finish, with the body shape of contracts/result-callback.md, `result` the worst of the builds, and the `X-Jenkins-Hook`/`X-Jenkins-Delivery` headers;
  - a per-request URL with an allowed prefix is used;
  - a disallowed URL falls back to the configured URL, records "callback URL not allowed" and sends no request to the disallowed host;
  - a 5xx gives 4 attempts with the final status recorded (back-off shortened through a test-only system property);
  - a 4xx is not retried;
  - a redirect to a host that is not allowed is not followed;
  - a response body excerpt is capped at 4 KB;
  - outcome `error` with zero builds sends `builds: []` and `NOT_BUILT`;
  - filtered, duplicate and disabled deliveries send nothing;
  - a build cancelled in the queue counts as `NOT_BUILT`;
  - a queue-merged build is linked and reported once;
  - Jenkins' proxy configuration is used.

### Implementation for User Story 7

- [ ] T078 [US7] Add query-string handling to `core/src/main/java/jenkins/webhooks/delivery/ParameterBuilder.java`. Names in `data-model.md Webhook.allowedUrlParameters` override body values (`source = QUERY`). Other names are marked in `data-model.md DeliveryRecord.queryString` with disposition `NOT_ALLOWED`. `callback_url` gets `RESERVED_CALLBACK` (FR-024, contracts/webhook-endpoint.md → Query string).
- [ ] T079 [US7] Accept `allowedUrlParameters`, `callbackUrl` and `allowedCallbackPrefixes` in `doCreate` in `core/src/main/java/jenkins/webhooks/ui/WebhooksTab.java` and in `doConfigSubmit` in `core/src/main/java/jenkins/webhooks/Webhook.java`, validating `data-model.md Webhook.allowedUrlParameters`, `Webhook.callbackUrl` and `Webhook.allowedCallbackPrefixes`. Add the matching `doCheck*` methods. For Generic hooks, pre-fill the `callback_url ← $.callback_url` mapping.
- [ ] T080 [P] [US7] Add the fields for allowed URL parameters, callback URL and allowed callback prefixes to `core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/newHook.jelly` and `core/src/main/resources/jenkins/webhooks/Webhook/configure.jelly`, and display them on `core/src/main/resources/jenkins/webhooks/Webhook/index.jelly`. Add help text explaining why URL parameters need an allow-list (spec Decision 4).
- [ ] T081 [P] [US7] Implement `core/src/main/java/jenkins/webhooks/callback/CallbackDestinations.java` (FR-030, contracts/result-callback.md → Destination resolution). It resolves `data-model.md CallbackState.destination` and `CallbackState.destinationSource`, and sets `CallbackState.rejectedDeliveryUrl` (flag plus host only) for a rejected delivery-supplied URL. Provide `isAllowedHop(URI)` for redirects. Must satisfy `CallbackDestinationsTest`.
- [ ] T082 [P] [US7] Implement `core/src/main/java/jenkins/webhooks/callback/PendingDeliveries.java`, the `$JENKINS_HOME/webhooks/pending.xml` journal with `data-model.md PendingDeliveries.entries`. Provide `add`, `remove`, `rewriteJob(oldFullName, newFullName)` and `removeHook`/`removeJob` (FR-033, research R8).
- [ ] T083 [US7] Implement `core/src/main/java/jenkins/webhooks/callback/CallbackSender.java`:
  - the client is `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER` and a timeout from `data-model.md WebhookGlobalConfiguration.callbackTimeoutSeconds`;
  - it sends the JSON body of contracts/result-callback.md, with `result` computed by `Result.combine`;
  - it follows redirects manually, up to 5 hops, checking every hop with `CallbackDestinations.isAllowedHop`;
  - it retries after 1 s, 5 s and 25 s on `jenkins.util.Timer` for 5xx, timeouts and `IOException`;
  - it reads the response through a 4 KB-bounded body subscriber;
  - it records `data-model.md CallbackState.attempts` and moves `CallbackState.state` through `PENDING → IN_PROGRESS → SUCCEEDED | FAILED`, persisting via `DeliveryStore` and removing the journal entry at the end (FR-029, FR-031, FR-032).
- [ ] T084 [US7] Implement `core/src/main/java/jenkins/webhooks/build/WebhookRunListener.java` (`RunListener<Run<?, ?>>`). On `onStarted`, it sets `data-model.md TargetJobResult.buildNumber` and status `STARTED` for every `DeliveryRef` in the run's `WebhookTriggerAction`. On `onFinalized`, it sets `TargetJobResult.result` and status `COMPLETED`, and when every target of the delivery is terminal, hands the delivery to `CallbackSender`.
- [ ] T085 [US7] Implement `core/src/main/java/jenkins/webhooks/build/WebhookQueueListener.java` (`QueueListener`). On `onLeft` with `isCancelled()`, it marks the target `CANCELLED` with result `NOT_BUILT` and triggers the same completion check as the run listener (spec edge case: build removed from the queue).
- [ ] T086 [US7] Update `core/src/main/java/jenkins/webhooks/delivery/DeliveryProcessor.java`. Resolve the destination with `CallbackDestinations` (a delivery-supplied URL from the `callback_url` mapping or the query parameter). For `triggered` and `error` deliveries with a destination, initialise `data-model.md CallbackState.state` to `WAITING_FOR_BUILDS` (or `PENDING` for `error`) and add the delivery to `PendingDeliveries`. Otherwise use `NOT_APPLICABLE`. For `error` with zero builds, send immediately.
- [ ] T087 [US7] Implement `core/src/main/java/jenkins/webhooks/callback/PendingDeliveryRecovery.java` (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`). It reloads `pending.xml`. For each entry, it records the results of builds that finished while Jenkins was down, marks `NOT_BUILT` for queue items that are gone with no run, resumes callbacks that were `PENDING` or `IN_PROGRESS`, and drops entries whose job or hook no longer exists (FR-033, research R8).
- [ ] T088 [P] [US7] Extend `core/src/main/resources/jenkins/webhooks/delivery/DeliveryRecord/index.jelly` with the callback block (destination, source, state, attempts with status or error, latency, 4 KB excerpt, redirect hops, "callback URL not allowed" with host only), and add a callback-outcome column to `core/src/main/resources/jenkins/webhooks/ui/DeliveriesView/index.jelly` (FR-032).

**Checkpoint**: Internal-tool flows work end to end (quickstart Scenario D).

---

## Phase 10: User Story 8 - Redeliver after fixing the job (Priority: P2)

**Goal**: An Item/Build user replays a stored delivery through the hook's current settings as `<original>-r<n>`, running as that user.

**Independent Test**: An Item/Build user redelivers and gets `<id>-r1`, referencing the original, with builds running as that user. An Item/Read-only user sees no button, and a direct request gets 403.

### Tests for User Story 8 ⚠️

- [ ] T089 [P] [US8] Write `test/src/test/java/jenkins/webhooks/WebhookRedeliverTest.java` (JenkinsRule + HtmlUnit). Cover:
  - redelivery creates `<id>-r1`, then `-r2`, with `data-model.md DeliveryRecord.redeliveredBy` and `DeliveryRecord.originalDeliveryId` set;
  - the current filters and mappings are applied, not the ones in effect when the delivery arrived;
  - builds run as the requester and the cause says "redelivered by";
  - additional jobs the requester cannot build are skipped;
  - an Item/Read-only user sees no button and gets 403 from UI, REST and CLI paths;
  - a POST without a crumb is refused;
  - a JSON client gets `201 {"delivery": …}`;
  - `interrupted`, `filtered` and `duplicate` deliveries can be redelivered;
  - an ID that exists only as a rejected request cannot be redelivered.

### Implementation for User Story 8

- [ ] T090 [US8] Implement `core/src/main/java/jenkins/webhooks/delivery/Redeliverer.java`. It copies the stored body, headers and query of the original into a new `DeliveryRecord` with ID `<original>-r<n>` (research R9), setting `data-model.md DeliveryRecord.originalDeliveryId`, `DeliveryRecord.originalSeq`, `DeliveryRecord.redeliveredBy` and `DeliveryRecord.runAs` to the requester and `DeliveryRecord.sourceAddress` to the requester's address. It skips signature and duplicate checks, appends to `DeliveryLog`, and dispatches a `DeliveryProcessor` (FR-040).
- [ ] T091 [US8] Make `core/src/main/java/jenkins/webhooks/delivery/DeliveryProcessor.java` and `core/src/main/java/jenkins/webhooks/build/WebhookCause.java` honour `redeliveredBy`. The run-as identity is the requester, and the cause renders "redelivered by `<user>`" (FR-009, FR-014).
- [ ] T092 [US8] Add `@POST @RequirePOST doRedeliver` to `core/src/main/java/jenkins/webhooks/delivery/DeliveryRecord.java`, checking Item/Build on the hook's job (FR-041). It redirects to the new delivery, or answers `201 {"delivery": …}` when the client accepts JSON. Add a `canRedeliver()` helper for the view.
- [ ] T093 [P] [US8] Add a Redeliver button (a POST form) to `core/src/main/resources/jenkins/webhooks/delivery/DeliveryRecord/index.jelly` and a row action to `core/src/main/resources/jenkins/webhooks/ui/DeliveriesView/index.jelly`, shown only when `canRedeliver()`.

**Checkpoint**: Redeliver works and is permission-safe.

---

## Phase 11: User Story 9 - Migrate from "Trigger builds remotely" (Priority: P3)

**Goal**: Jobs with a remote-trigger token show Item/Configure users a **Convert to webhook** banner. It creates a Generic hook with a new secret and leaves the old token working.

**Independent Test**: Convert a job that has a token. A Generic hook is created with the converter as owner, and its secret and signed example are shown once. The old `build?token=` URL still works. A webhook request that carries `?token=` but no signature is rejected with 403.

### Tests for User Story 9 ⚠️

- [ ] T094 [P] [US9] Write `test/src/test/java/jenkins/webhooks/WebhookConvertRemoteTriggerTest.java` (JenkinsRule + HtmlUnit). Cover:
  - the banner is shown only to Item/Configure users on jobs with `getAuthToken() != null`;
  - Convert creates a Generic hook with the converter as owner and a new secret (not the old token), shown once with the URL and signed example;
  - the old token on `build?token=` still triggers a build;
  - `POST /webhook/<id>/?token=<old token>` without a signature gets 403 with a rejected reason;
  - the converter is checked against FR-011.

### Implementation for User Story 9

- [ ] T095 [P] [US9] Implement `core/src/main/java/jenkins/webhooks/ui/RemoteTriggerConversionAction.java`, together with its `TransientActionFactory<Job>` as a nested class. It is visible when `ParameterizedJob.getAuthToken() != null` and the user has Item/Configure. Add the banner view `core/src/main/resources/jenkins/webhooks/ui/RemoteTriggerConversionAction/jobMain.jelly` and its `.properties` file (research R14).
- [ ] T096 [US9] Add `@POST @RequirePOST doConvertRemoteTrigger` to `core/src/main/java/jenkins/webhooks/ui/WebhooksTab.java` (Item/Configure, the job must have a token). It creates a Generic hook via the same path as `doCreate`, with a fresh `data-model.md Webhook.secret`, the converter as `Webhook.owner` and `Webhook.events` = [`trigger`]. It leaves the `BuildAuthorizationToken` untouched and redirects to `secret` with the signed example (FR-047).
- [ ] T097 [P] [US9] Point the remote-trigger help and form at Webhooks (FR-048). Add a sentence and link to `war/src/main/webapp/help/project-config/triggerRemotely.html`, and a "Consider using Webhooks instead" note to `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`. Add the new key to `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.properties`, creating the file if absent.
- [ ] T098 [P] [US9] Make the signed-example fragment reusable. Extract the Generic `curl` example from `core/src/main/resources/jenkins/webhooks/Webhook/index.jelly` into `core/src/main/resources/jenkins/webhooks/Webhook/example.jelly`, and include it from both `index.jelly` and `secret.jelly`.

**Checkpoint**: Migration works. The old option is unchanged.

---

## Phase 12: User Story 10 - Manage hooks from the CLI, REST API and configuration as code (Priority: P3)

**Goal**: Fleet automation can list, create, delete and redeliver hooks, and hooks round-trip through `config.xml` and JCasC.

**Independent Test**: `create-webhook` prints the secret once. `list-webhooks` shows no secrets. `redeliver-webhook` prints `<id>-r1`. `delete-webhook` makes the URL 404. `get-job` | `update-job` keeps hook IDs and secrets.

### Tests for User Story 10 ⚠️

- [ ] T099 [P] [US10] Write `test/src/test/java/jenkins/webhooks/WebhookCliTest.java` (`CLICommandInvoker`). Cover:
  - each of the four commands with its permission (exit 6 without it) and argument errors (exit 3);
  - `create-webhook` with every option in contracts/cli.md, including `--secret-stdin` for GitLab only and `--map` replacing the defaults;
  - `list-webhooks` output never contains the secret;
  - `redeliver-webhook` with an ambiguous ID needs `--hook`;
  - `delete-webhook` leads to 404 and the history directory is gone.
- [ ] T100 [P] [US10] Write `test/src/test/java/jenkins/webhooks/WebhookConfigXmlRoundTripTest.java`. Cover:
  - a `get-job`/`update-job` and `POST config.xml` round-trip preserves ID, settings and secret;
  - saving the regular Configure form keeps hooks (the `Job.doConfigSubmit` fix);
  - `webhooks/api/json` never contains `secret` and hides inaccessible additional jobs as `{"hidden": true}`;
  - a user with Extended Read but no Configure sees `********` for the secret in `config.xml`;
  - `WebhookGlobalConfiguration` round-trips via `@Symbol("webhooks")` (JCasC-style `configure` call).

### Implementation for User Story 10

- [ ] T101 [P] [US10] Implement `core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java` (Item/Read). It prints the tab-separated table from contracts/cli.md.
- [ ] T102 [P] [US10] Implement `core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java` (Item/Configure) with the options from contracts/cli.md. It validates `data-model.md Webhook.name`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.allowedUrlParameters`, `Webhook.additionalJobs`, `Webhook.callbackUrl` and `Webhook.allowedCallbackPrefixes` through the same code as `WebhooksTab.doCreate` (extract a shared `WebhooksTab.createHook(...)` helper if not already present). It prints `id`, `url` and `secret` once.
- [ ] T103 [P] [US10] Implement `core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java` (Item/Configure). It reuses the deletion logic of `Webhook.doDoDelete`.
- [ ] T104 [P] [US10] Implement `core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java` (Item/Build). It takes `--hook`, reports an ambiguous or unknown ID with exit 3, calls `Redeliverer`, and prints the new ID.
- [ ] T105 [P] [US10] Add CLI help strings for the four commands to `core/src/main/resources/jenkins/webhooks/cli/Messages.properties`.
- [ ] T106 [US10] Add the hook list REST export (FR-043, contracts/rest-api.md → `webhooks/api/json`). Annotate `core/src/main/java/jenkins/webhooks/ui/WebhooksTab.java` with `@ExportedBean` and `@Exported getHooks()`. Annotate `core/src/main/java/jenkins/webhooks/Webhook.java` with `@ExportedBean`, exporting every field in the contract except `secret`, with additional jobs exported via `getVisibleAdditionalJobs()`. Add `getApi()` to both.

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, restart safety, feature flag, leak checks, and CI quality gates

- [ ] T107 [P] Implement `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` (an `@ExportedBean` singleton). It keeps per-outcome one-minute buckets for 60 minutes, reservoirs of 1,024 samples each for acknowledgement latency and delivery-to-build-start time (p50/p95/p99), backlog depth from `WebhookDispatcher.backlogDepth()`, and callback success and failure counters (FR-049, research R15).
- [ ] T108 Record metrics from `core/src/main/java/jenkins/webhooks/endpoint/HookReceiver.java` (outcome, acknowledgement latency), `core/src/main/java/jenkins/webhooks/build/WebhookRunListener.java` (delivery → build start) and `core/src/main/java/jenkins/webhooks/callback/CallbackSender.java` (success or failure).
- [ ] T109 [P] Implement `core/src/main/java/jenkins/webhooks/ui/WebhooksManagementLink.java` (`ManagementLink`, url `webhooks`, Overall/SystemRead, exposing `WebhookMetrics` at `/manage/webhooks/api/json`) and its view `core/src/main/resources/jenkins/webhooks/ui/WebhooksManagementLink/index.jelly`.
- [ ] T110 [P] Write `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java` (`JenkinsSessionExtension` / `RealJenkinsExtension`). Cover:
  - the delivery history is intact after a restart;
  - a record left `received` becomes `interrupted` and is not re-run;
  - a build still running at restart produces exactly one callback after it completes;
  - a callback that was `PENDING` resumes;
  - `pending.xml` entries follow job renames (FR-033, FR-038, SC-010).
- [ ] T111 [P] Write `test/src/test/java/jenkins/webhooks/WebhooksDisabledTest.java`, which runs with `jenkins.webhooks.enabled=false`. Cover:
  - no Webhooks tab, no management link and no banner;
  - the CLI commands are absent ("No such command");
  - `POST /webhook/<id>/` gets 404;
  - the API routes get 404;
  - jobs with hooks still load and keep them in `config.xml`, and the hooks work again once the flag is re-enabled (FR-046).
- [ ] T112 [P] Write `test/src/test/java/jenkins/webhooks/WebhookSecretLeakTest.java` (SC-007). Run every preset through create, deliver, view, API (depth 0, 1 and 2), CLI list and the `config.xml` view as an Extended Read user, then assert that the plain secret and the signature header values never appear in any response body or in any file under the job's `webhooks/` directory.
- [ ] T113 [P] Write `test/src/test/java/jenkins/webhooks/WebhookGlobalConfigurationTest.java`. Cover the range validation of `data-model.md WebhookGlobalConfiguration.workers`, `WebhookGlobalConfiguration.historySize` and `WebhookGlobalConfiguration.callbackTimeoutSeconds`, a worker-count change resizing the dispatcher, a smaller history size pruning on the next access, and a refused save for users without Overall/Administer.
- [ ] T114 Make sure every user-visible string in `core/src/main/java/jenkins/webhooks/**` and `core/src/main/resources/jenkins/webhooks/**` goes through `Messages` or Jelly `%` keys. Run `test/src/test/java/jenkins/I18nTest.java`.
- [ ] T115 Review the `@Restricted(NoExternalUse.class)` annotations on all new public types in `core/src/main/java/jenkins/webhooks/**`. Only extension points stay unrestricted (plan.md → Constitution Check).
- [ ] T116 Run `mvn -pl core,test spotless:apply`, then `mvn -pl core,test spotless:check spotbugs:check` and `yarn lint`. Fix findings in the touched files.
- [ ] T117 Run the full validation in `specs/001-inbound-webhook-triggers/quickstart.md`: §1 automated suites, §2 scenarios A–F by hand, and the §3 performance spot-check (acknowledgement p99 < 200 ms at 50 req/s, SC-002). Record any deviations in the PR description.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. It blocks all user stories.
- **US1 (Phase 3)**: depends on Foundational. Every other story builds on its endpoint, processor, tab and hook pages.
- **US2, US3, US4, US5 (Phases 4–7, all P1)**: each depends only on US1.
  - They touch some of the same files (`DeliveryProcessor.java`, `Webhook.java`, `WebhooksTab.java`, `HookReceiver.java`, Jelly views), so run them one after another in the order given, or coordinate edits to those files.
  - Each is testable on its own.
- **US6 (Phase 8)**: depends on US1 and uses `ParameterBuilder` from US2. The FR-011 validation it relies on exists from US1 (`WebhookOwnership.validateOwner`).
- **US7 (Phase 9)**: depends on US1 and US2 (`ParameterBuilder`). Its callback views extend US3's delivery views.
- **US8 (Phase 10)**: depends on US1 and US3 (delivery views and `DeliveryRecord` web routing).
- **US9 (Phase 11)**: depends on US1 (`WebhooksTab.doCreate`, secret page).
- **US10 (Phase 12)**: depends on US1. `RedeliverWebhookCommand` depends on US8, and `WebhookConfigXmlRoundTripTest` checks the ownership reconciliation from US5.
- **Polish (Phase 13)**: depends on all the stories being delivered.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US6
                            │        └─► US7 ◄── US3
                            ├─► US3 ───► US8 ───► US10 (redeliver-webhook)
                            ├─► US4
                            ├─► US5 ──────────────► US10 (XML round-trip test)
                            └─► US9
                                         all ───► Polish
```

### Within Each User Story

- Write the tests first and make sure they fail.
- Model and helpers, then processor and receiver logic, then web methods, then Jelly views.
- A story is complete when its suite passes and its checkpoint holds.

### Parallel Opportunities

- Setup: the `Messages.properties`, icon, extension filter and `/webhook/` check tasks run in parallel.
- Foundational:
  - all six unit-test tasks run in parallel;
  - in parallel: `WebhookPreset`, `ParameterMapping`, `JsonPath` and `HookHistoryEntry`, then `Webhook`;
  - in parallel: `DeliveryOutcome`/`DeliveryRecord`, `RejectedRequestRecord`, `PayloadParser`, `SignatureVerifier`, `BoundedBody`, `DeliveryRedactor`, `WebhookCause`, `WebhookTriggerAction` and `WebhookGlobalConfiguration`.
- Within a story: the test-suite tasks marked [P], and views in separate Jelly files marked [P].
- Across stories: once US1 is done, US4 (`DeliveryLog`/`HookReceiver`) and US9 (new action class + help files) touch almost no shared files, so they can be worked on alongside US2/US3. US10's CLI commands are four independent files.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 test suites together:
Task: "Write test/src/test/java/jenkins/webhooks/WebhookEndpointTest.java"
Task: "Write test/src/test/java/jenkins/webhooks/WebhookHookPageTest.java"

# Launch independent US1 building blocks together:
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookOwnership.java (validateOwner, assignCreator)"
Task: "Implement core/src/main/java/jenkins/webhooks/endpoint/WebhookCrumbExclusion.java"
Task: "Implement core/src/main/java/jenkins/webhooks/ui/WebhooksTabFactory.java"

# After WebhooksTab and Webhook web methods exist, build the views together:
Task: "Create core/src/main/resources/jenkins/webhooks/ui/WebhooksTab/{index,newHook}.jelly"
Task: "Create core/src/main/resources/jenkins/webhooks/Webhook/{index,configure,secret}.jelly"
```

## Parallel Example: User Story 7

```bash
Task: "Write core/src/test/java/jenkins/webhooks/CallbackDestinationsTest.java"
Task: "Write test/src/test/java/jenkins/webhooks/WebhookUrlParametersTest.java"
Task: "Write test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java"

Task: "Implement core/src/main/java/jenkins/webhooks/callback/CallbackDestinations.java"
Task: "Implement core/src/main/java/jenkins/webhooks/callback/PendingDeliveries.java"
```

## Parallel Example: User Story 10

```bash
Task: "Implement core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java"
Task: "Implement core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java"
Task: "Implement core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java"
Task: "Implement core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1): signed deliveries start builds that run as the hook creator, and filtered or rejected requests are recorded.
3. **Stop and validate**: run `WebhookEndpointTest` and `WebhookHookPageTest`, and quickstart Scenario A steps 1, 2, 5 and 6.
4. The MVP is demo-ready. It is not release-ready: all P1 stories (US1–US5) are required before shipping, because duplicate safety (G6) and ownership transfer on edit (G3) are hard requirements.

### Incremental Delivery

1. Setup + Foundational, then US1 (MVP demo).
2. Add US2 (mapping), US3 (deliveries tab), US4 (duplicates) and US5 (ownership). This is the **first releasable increment**: every P1 story, with G2, G3, G4 and G6 met.
3. Add US6 (fan-out) and US7 (URL parameters + callback, G5), then US8 (redeliver).
4. Add US9 (migration) and US10 (CLI/REST/JCasC).
5. Finish with Polish (metrics, restart, flag, leak tests, quickstart).

### Parallel Team Strategy

1. The team completes Setup and Foundational together, then one developer completes US1.
2. After that:
   - Developer A: US2, then US6, then US7 (`ParameterBuilder`, processor, callback).
   - Developer B: US3, then US8 (delivery views, redeliver).
   - Developer C: US4, then US5 (receiver claim, ownership, the `AbstractItem` change).
   - Developer D: US9, then US10 (conversion, CLI, REST export).
3. Coordinate edits to the shared files (`Webhook.java`, `WebhooksTab.java`, `DeliveryProcessor.java`, `newHook.jelly`, `configure.jelly`) by merging each story in priority order.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- The [Story] label maps each task to a user story in spec.md for traceability.
- Field constraints are cited as `data-model.md Entity.field`, and data-model.md stays canonical. Where a task narrows a rule (for example `CallbackState.rejectedDeliveryUrl` stored as flag + host only), the narrowing comes from data-model.md itself.
- Commit after each task or logical group, with Spotless applied.
- Stop at any checkpoint to validate a story on its own.
- Never log, render or persist a plain secret outside `Webhook.secret` (`hudson.util.Secret`) and the single-use session key.
