---

description: "Task list for implementing Inbound Webhook Triggers in Jenkins core"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan makes automated tests a gate (G-F: "new behaviour has automated tests"), states that each security-relevant rule and each data-model invariant "has a dedicated test", and research R17 / quickstart.md name the test classes the build is expected to run (one class per user story, permission matrix, secret exposure, duplicate concurrency, restart, callback, CLI).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

This feature lives in the existing multi-module Maven build (plan.md, *Project Structure*). Abbreviations used in the tasks below:

- **`MAIN`** = `core/src/main/java/jenkins/webhooks/`
- **`RES`** = `core/src/main/resources/jenkins/webhooks/`
- **`UNIT`** = `core/src/test/java/jenkins/webhooks/` (plain JUnit 5 unit tests)
- **`IT`** = `test/src/test/java/jenkins/webhooks/` (`@WithJenkins` / `JenkinsRule` tests)

Design references: `R<n>` = section of [research.md](./research.md); `FR-…`/`SC-…` = [spec.md](./spec.md); "rule *n*" = *Security-relevant rules* in [plan.md](./plan.md); "invariant *n*" = *Invariants* in [data-model.md](./data-model.md). Field constraints are **not** repeated here: a citation such as data-model.md `Webhook.name` means "implement that field exactly as its row in data-model.md says".

## Decisions made while generating this list

Nobody was available to answer questions; these were decided here.

- **Tests are generated** (see **Tests** above) and are listed first in each story. Because Java tests must compile, "write first" means: write them against the class and method names in plan.md and the contracts, see them fail (or not compile) before the story's implementation, and see them pass at the story's checkpoint.
- **`.specify/memory/constitution.md` is still the unfilled template**, so there are no ratified principles to map tasks to. The gates G-A – G-G in plan.md (*Constitution Check*) are used instead; the Polish phase verifies them.
- **`WebhookRegistry.apply` with its full permission rule (FR-009, FR-010) is foundational**, not part of US2, because rule 1 (one enforcement point) must hold from the first hook that can be created. US2 adds the configuration-route reconciler, the ownership UI and the tests that prove the rule on every route.
- **`PayloadPath` and `RefGlob` are foundational** because hook validation needs them when a hook is saved (default mapping rows exist from creation); US3 wires them into delivery processing.
- **Redaction of credential headers is done in US1**, when the first delivery is stored (rule 8), not in US4 where it is displayed.
- **US3 – US8 build on the US1 receive → process → start pipeline.** Apart from that they are independent of each other; the few shared files are called out under *Dependencies*.
- **Optional items in the plan**: the JMH benchmark is kept as an optional Polish task (informative, not a gate); new JavaScript/SCSS is created only if existing components cannot render expandable delivery rows (T065).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared test support. No new Maven module and no new dependency (plan gate G-A).

- [X] T001 Create the package skeleton: `core/src/main/java/jenkins/webhooks/package-info.java` and `core/src/main/java/jenkins/webhooks/cli/package-info.java` (Javadoc summary of the feature; MIT licence header as in neighbouring core files), and the empty directories `core/src/main/resources/jenkins/webhooks/`, `core/src/test/java/jenkins/webhooks/`, `test/src/test/java/jenkins/webhooks/`
- [X] T002 Create `core/src/main/resources/jenkins/webhooks/Messages.properties` with the first keys (feature display name "Webhooks", "Deliveries", preset display names GitHub / GitLab / Bitbucket Cloud / Generic) and confirm `mvn -pl core -am -DskipTests compile` generates `jenkins.webhooks.Messages`
- [X] T003 [P] Create the shared test helper `test/src/test/java/jenkins/webhooks/WebhookTestSupport.java`: HMAC-SHA256 hex signing of a byte body; `postDelivery(url, headers, body)` using `java.net.http` with no session, crumb or credentials; a security fixture that installs a dummy realm and `MockAuthorizationStrategy` with users `owner`, `mate`, `reader` and jobs `A` (string parameters `BRANCH`, `GIT_SHA`, `ENV`) and `X` exactly as the table in quickstart.md *Run a development controller*; a polling `await(condition, timeout)` helper

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data types, secret handling, settings with the feature switch, the authoritative registry with its single enforcement point, and delivery storage. Everything else reads or writes through these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T004 [P] Unit test `core/src/test/java/jenkins/webhooks/PayloadPathTest.java`: grammar accepted/rejected (R10, contracts/delivery-endpoint.md *Default parameter mappings*), scalars → string, objects/arrays → compact JSON, missing/null → unset, truncation to 4 096 UTF-8 bytes on a character boundary
- [X] T005 [P] Unit test `core/src/test/java/jenkins/webhooks/RefGlobTest.java`: `?`, `*` (no `/`), `**` (with `/`), all other characters literal (regex metacharacters quoted), length limit of data-model.md `Webhook.refPattern`
- [X] T006 [P] Unit test `core/src/test/java/jenkins/webhooks/WebhookSecretTest.java`: generated secret shape; GitLab user-supplied strength rule; envelope round-trip for its own hook ID; envelope fails for another hook ID, after tampering, and for a foreign `hudson.util.Secret` ciphertext; HMAC verification with wrong length, wrong prefix, upper-case hex accepted, non-hex rejected; token comparison; `toString()` never contains plaintext (R4, R17)
- [X] T007 [P] Unit test `core/src/test/java/jenkins/webhooks/HeaderRedactorTest.java`: every header listed in R9 *Redaction before storage* is replaced case-insensitively regardless of preset; all other headers are kept unchanged (FR-039)

### Implementation of the foundation

- [X] T008 [P] Implement `core/src/main/java/jenkins/webhooks/PayloadPath.java`: parse/validate and evaluate over `net.sf.json` per R10 and data-model.md `ParameterMapping.path`; `@Restricted(NoExternalUse.class)`
- [X] T009 [P] Implement `core/src/main/java/jenkins/webhooks/RefGlob.java`: validate and compile to `java.util.regex.Pattern` per R10 and data-model.md `Webhook.refPattern`
- [X] T010 [P] Implement `core/src/main/java/jenkins/webhooks/WebhookPreset.java` (enum for data-model.md `Webhook.preset`): per preset the proof header and kind (HMAC / token), event header or body field, delivery-ID header, selectable event list, ref-extraction path and default mapping rows, exactly as the tables in contracts/delivery-endpoint.md
- [X] T011 [P] Implement `core/src/main/java/jenkins/webhooks/ParameterMapping.java` per data-model.md `ParameterMapping.parameter` and `ParameterMapping.path` (path validated with `PayloadPath`, T008)
- [X] T012 [P] Implement `core/src/main/java/jenkins/webhooks/WebhookSecret.java` per R4: generation, GitLab user-supplied rule, hook-bound envelope (`CryptoConfidentialKey` + `HMACConfidentialKey`, encrypt-then-MAC over hook ID ‖ iv ‖ ciphertext) for data-model.md `Webhook.secret`, strict `sha256=<64 hex>` header parsing, HMAC and token verification with `MessageDigest.isEqual` (FR-017), body signing for callbacks (FR-036); no plaintext in `toString()`, logs or exceptions (rule 7)
- [X] T013 Implement `core/src/main/java/jenkins/webhooks/WebhookSecretRedaction.java`: an `ExtendedReadRedaction` extension that blanks the `webhook-v1:` envelope in Extended Read exports (R4; contracts/management-api.md *Job configuration*); depends on T012
- [X] T014 Implement `core/src/main/java/jenkins/webhooks/Webhook.java`: XStream data holder with every field of data-model.md *Webhook* — `Webhook.id`, `Webhook.name`, `Webhook.preset`, `Webhook.secret`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.allowedUrlParameters`, `Webhook.alsoStart`, `Webhook.callbackUrl`, `Webhook.enabled`, `Webhook.owner`, `Webhook.createdBy`, `Webhook.createdAt`, `Webhook.lastEditedBy`, `Webhook.lastEditedAt` — plus a `validate()` that enforces each of those rows (allowed URL parameter names use the same name rule as `ParameterMapping.parameter`, R19) and returns per-field errors, a definition digest for comparison, and a 128-bit ID generator; the secret has no getter reachable from Jelly or `@Exported` and is absent from `toString()` (rule 7); no `readResolve` side effects; depends on T009 – T012
- [X] T015 [P] Implement `core/src/main/java/jenkins/webhooks/ChangeLogEntry.java` per data-model.md `ChangeLogEntry.type`, `ChangeLogEntry.user`, `ChangeLogEntry.at`, `ChangeLogEntry.changedFields`, `ChangeLogEntry.route` (names only, never old or new values)
- [X] T016 Implement `core/src/main/java/jenkins/webhooks/HookRecord.java` (with nested `Notice`) per data-model.md `HookRecord.definition`, `HookRecord.jobFullName`, `HookRecord.owner`, `HookRecord.secretChangedAt`, `HookRecord.nextDeliverySeq`, `HookRecord.changeLog`, `HookRecord.notices`; depends on T014, T015
- [X] T017 Implement `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java` per data-model.md *WebhookJobProperty* (`WebhookJobProperty.hooks`, 0–20 per job): `JobProperty<Job<?, ?>>` with a descriptor applicable to every job type, no configure-form section, `reconfigure(req, form)` returning `this` (R3 *Form route*); depends on T014
- [X] T018 Implement `core/src/main/java/jenkins/webhooks/WebhookSettings.java`: `GlobalConfiguration` with data-bound setters and **no** System-page section (R15), fields and ranges per data-model.md `WebhookSettings.enabled`, `WebhookSettings.workers`, `WebhookSettings.historySize`, `WebhookSettings.callbackTimeoutSeconds`, `WebhookSettings.allowedCallbackDestinations`; setters and getters reachable from Stapler check `Jenkins.ADMINISTER`; static `isFeatureEnabled()` that also honours system property `jenkins.webhooks.WebhookSettings.DISABLED` (FR-051); change listeners so later components can react without restart
- [X] T019 Implement storage and lookup in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`: `$JENKINS_HOME/webhooks/<hookId>/hook.xml` through `XmlFile` (data-model.md *Storage layout*), in-memory `Map<hookId, HookRecord>` and `Map<jobFullName, List<hookId>>`, one lock per hook, hook-ID validation `^[0-9a-f]{32}$` before any lookup or filesystem use (rule 10), load on startup with the registry file as authority, and the derived `active` flag of data-model.md *HookRecord* (*Derived, not stored*); read accessors only — no public mutators; depends on T016 – T018
- [X] T020 Implement the single enforcement point `WebhookRegistry.apply(job, change, actor)` in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` for the changes create, edit, enable, disable, delete, regenerate secret and take ownership: Item/Configure for all (FR-009); Item/Build for the actor on every job of the **resulting** data-model.md `Webhook.alsoStart` list for all except disable and delete (FR-010); 20-hook limit (FR-001); `Webhook.validate()`; `HookRecord.owner` set only by create and take ownership, to the actor (rule 3, invariant 1); system-maintained fields and `HookRecord.secretChangedAt` written here only; `HookRecord.changeLog` appended and trimmed; a hook ID never mapped to two jobs (invariant 2); refusals returned as typed results that never name a job the actor cannot read (rule 12); the accepted definition is then written into the job's `WebhookJobProperty` and the job saved; the plaintext secret is returned only from create and regenerate (rule 7); state transitions per data-model.md *State transitions → Hook*
- [X] T021 [P] Implement the delivery data holders `core/src/main/java/jenkins/webhooks/Delivery.java`, `DeliveryTarget.java`, `RejectedAttempt.java` and `CallbackOutcome.java` per data-model.md `Delivery.seq`, `Delivery.deliveryId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.headers`, `Delivery.queryString`, `Delivery.bodySize`, `Delivery.contentType`, `Delivery.event`, `Delivery.state`, `Delivery.outcome`, `Delivery.reason`, `Delivery.notes`, `Delivery.parameters`, `Delivery.targets`, `Delivery.callback`, `Delivery.originalSeq`, `Delivery.originalDeliveryId`, `Delivery.redeliveredBy`; `DeliveryTarget.jobFullName`, `DeliveryTarget.state`, `DeliveryTarget.queueId`, `DeliveryTarget.buildNumber`, `DeliveryTarget.result`, `DeliveryTarget.reason`; `RejectedAttempt.at`, `RejectedAttempt.sourceAddress`, `RejectedAttempt.claimedEvent`, `RejectedAttempt.claimedDeliveryId`, `RejectedAttempt.reason`; `CallbackOutcome.url`, `CallbackOutcome.state`, `CallbackOutcome.status`, `CallbackOutcome.latencyMillis`, `CallbackOutcome.attempts`, `CallbackOutcome.responseExcerpt`, `CallbackOutcome.note`; plain XStream holders
- [X] T022 [P] Implement `core/src/main/java/jenkins/webhooks/HeaderRedactor.java` per R9 *Redaction before storage* (FR-039), producing the stored form of data-model.md `Delivery.headers`
- [X] T023 Implement `core/src/main/java/jenkins/webhooks/DeliveryStore.java` per R9: `deliveries/<seq>.xml` + `<seq>.body` written atomically with `seq` taken from data-model.md `HookRecord.nextDeliverySeq` (sender-supplied IDs are never file names, rule 10); update of an existing delivery under the hook lock; lazily built in-memory index (delivery ID → seq) and newest-first listing; streamed body read; `rejected.xml` ring bounded as data-model.md *RejectedAttempt* says, with input sanitising for `RejectedAttempt.claimedEvent` / `RejectedAttempt.claimedDeliveryId` and throttled flush; trimming to `WebhookSettings.historySize` after each insert that never removes deliveries still `PENDING`/`PROCESSING` or awaiting a callback; removal of a hook's whole directory; depends on T019, T021

**Checkpoint**: Foundation ready — `mvn -pl core -am verify -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false` passes T004 – T007; user story implementation can now begin

---

## Phase 3: User Story 1 - Connect a provider to a job with one URL and one secret (Priority: P1) 🎯 MVP

**Goal**: A job owner adds a hook on a job, copies the URL and the once-shown secret to the provider, and from then on a delivery that proves knowledge of the secret and matches the hook's events starts a build of that job on the hook owner's authority; anything else does not.

**Independent Test**: Create a hook on a job, send a correctly signed delivery for a selected event and confirm one build starts with the webhook cause; send the same request with a wrong signature and confirm `403`, no build and a `rejected` record (quickstart.md *Scenario 1*).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T024 [P] [US1] Contract test `test/src/test/java/jenkins/webhooks/WebhookReceiverTest.java` for contracts/delivery-endpoint.md: response table rows 1 – 6, 8 and 9 in order (`404` feature off / malformed or unknown ID with nothing recorded, `405` with `Allow: POST`, `413` by `Content-Length` and by actual size with nothing stored, `403` with a metadata-only rejected attempt, `202` + `disabled`, `503` with `Retry-After` when the backlog is full and nothing recorded, `202` with `{"delivery":"<id>"}`); proof of secret for all four presets including GitHub form-encoded `payload=` signed over raw bytes; a build starts with cause "Started by webhook *name* (delivery *id*) from *source IP*" plus a `UserIdCause` for the owner; unselected event → `filtered`; authenticated non-JSON body → `202` then `failed`; generated delivery ID when none or an unusable one is sent; no crumb or login needed on the delivery address while a management POST without crumb is refused (FR-015); stored headers contain no redacted value (invariant 4)
- [X] T025 [P] [US1] Integration test `test/src/test/java/jenkins/webhooks/WebhookHookPagesTest.java` (acceptance scenarios 4 – 6 and FR-001 – FR-006, FR-009): **Webhooks** entry visible with Item/Read on freestyle and other job types; create requires Item/Configure; the created page shows the secret once with `Cache-Control: no-store` and a reload or the hook page does not; GitLab own secret accepted only at the minimum strength; **Regenerate secret** invalidates the old secret immediately; disable/enable/delete; 21st hook refused with an explanation; duplicate name refused; owner and change log (`created`, `edited` with field names only, `secret regenerated`) visible to Item/Read; Generic example request shows a placeholder, never the secret; every management GET answers `404` when the feature is off
- [X] T026 [P] [US1] Restart test `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java` with `JenkinsSessionExtension` (SC-009, R7): deliveries accepted while workers are held back are processed exactly once after restart; a target left in `STARTING` becomes `SKIPPED` "interrupted by restart" and is not retried; hooks and their secrets still verify after restart
- [X] T027 [P] [US1] Secret-exposure test `test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java` (SC-004, FR-004, invariant 4): after create and regenerate, the plaintext secret is absent from every webhook page source, `…/webhooks/api/json?depth=3`, `api/xml`, the job's `config.xml` (only the `webhook-v1:` envelope), `hook.xml`, stored delivery XML, build causes and captured log records; Extended Read export of `config.xml` has the envelope blanked; the envelope pasted into another job's password-parameter default and printed by a build prints only the opaque text (quickstart.md *Scenario 2* step 4)

### Implementation for User Story 1

- [X] T028 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`: exempt exactly `POST /webhook/<32 lower-case hex>/` and nothing under `job/…/webhooks/` or `manage/webhooks/` (R5, FR-015, rule 11)
- [X] T029 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookCause.java` and `core/src/main/resources/jenkins/webhooks/WebhookCause/description.jelly` per data-model.md *Build-side objects* (`WebhookCause.hookName`, `WebhookCause.deliveryId`, `WebhookCause.sourceAddress`, `WebhookCause.redeliveredBy`): display only, read-only getters, the one intended plugin API (`@since TODO`, R18), short description per R8 with all values escaped (FR-030)
- [X] T030 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookDeliveryAction.java` per data-model.md *Build-side objects* (`WebhookDeliveryAction`): `InvisibleAction` + `FoldableAction` holding `(hookId, deliverySeq)` pointers, merged when the queue folds items (R11); never an authorization input (rule 5)
- [X] T031 [US1] Implement `core/src/main/java/jenkins/webhooks/BuildStarter.java` for the hook's own job per R8 steps 1 – 4: resolve the owner from `HookRecord.owner` only and reject missing / disabled / locked / expired accounts with a reason (R19 *Unknown-user backends*); resolve the job **as the owner** and require `ParameterizedJob`, `isBuildable()` and `Item.BUILD` (FR-007, rule 4); parameter values only through the job's `ParametersDefinitionProperty` defaults (rule 6); persist data-model.md `DeliveryTarget.state` before and after each step (`NOT_STARTED → STARTING → QUEUED` or `SKIPPED` with `DeliveryTarget.reason`); schedule inside `ACL.as2(ownerAuth)` with `CauseAction(WebhookCause, new Cause.UserIdCause())` and `WebhookDeliveryAction`; register no `QueueItemAuthenticator` and read no identity from the delivery (FR-012, rule 5); depends on T029, T030
- [X] T032 [US1] Implement `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`: read the stored body, parse JSON or (GitHub preset) form-encoded `payload`; unreadable → `FAILED` with reason; event from the stored preset header or, for Generic, body `event` defaulting to `trigger` (FR-020); event not in data-model.md `Webhook.events` → `FILTERED` with reason (FR-023); otherwise call `BuildStarter` and set exactly one data-model.md `Delivery.outcome` with `Delivery.reason` per data-model.md *State transitions → Delivery* (FR-032, invariant 5); hook data read only from `HookRecord` (rule 2); depends on T031
- [X] T033 [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` per R7: daemon `ThreadPoolExecutor` sized from `WebhookSettings.workers` and resizable live, threads running as `ACL.SYSTEM2`; slot semaphore bounding the backlog (system property `jenkins.webhooks.WebhookDispatcher.backlogSize`, default 1 000) with `tryReserve()`/`release()`; `Delivery.state` written before each step; an `@Initializer(after = JOB_CONFIG_ADAPTED)` that re-enqueues `PENDING` deliveries and marks targets found in `STARTING` as `SKIPPED` "interrupted by restart" without retrying; idle when the feature is off; depends on T032
- [X] T034 [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookReceiver.java` (`UnprotectedRootAction`, URL name `webhook`) with the check order of R6 / contracts/delivery-endpoint.md *Responses* (step 7, the duplicate claim, is added by T069): feature switch; ID validation and registry lookup; method; `Content-Length` then bounded read of at most 5 MiB + 1 byte; proof of secret over the exact bytes via `WebhookSecret` with a `RejectedAttempt` recorded on failure (FR-040, rule 9); disabled → record `DISABLED`, `202`; reserve a backlog slot or answer `503` with `Retry-After: 30`; delivery ID from the preset header per data-model.md `Delivery.deliveryId` or generated with a note; redact headers with `HeaderRedactor` **before** storing (rule 8); persist `PENDING`, enqueue, answer `202` `application/json; charset=UTF-8`; `Delivery.sourceAddress` from `getRemoteAddr()` and used for nothing else (FR-022); error answers carry no detail; nothing sender-supplied is logged (R18); depends on T028, T033
- [X] T035 [P] [US1] Implement `core/src/main/java/jenkins/webhooks/WebhookBuildListener.java`: `QueueListener.onLeft` (cancelled → `CANCELLED`, otherwise build number) and `RunListener.onStarted` / `onFinalized` updating `DeliveryTarget.state`, `DeliveryTarget.buildNumber` and `DeliveryTarget.result` for every pointer in `WebhookDeliveryAction`, only when that delivery already lists the same job and queue ID (R11)
- [X] T036 [US1] Implement `core/src/main/java/jenkins/webhooks/WebhooksAction.java` with its `TransientActionFactory<Job>`: contributed to every job only when the feature is on and the viewer has Item/Read (FR-001, FR-051); hook list; `new` (Item/Configure); `@POST create` calling `WebhookRegistry.apply` and rendering the secret-once answer with `Cache-Control: no-store`; `getHook(id)` answering `404` for a hook of another job; each web method checks its own permission (rule 11); `@ExportedBean` with the hook list per contracts/management-api.md *Exported data*
- [X] T037 [US1] Implement `core/src/main/java/jenkins/webhooks/HookView.java`: per-viewer, `@ExportedBean` view of one hook exposing the `hooks[]` fields of contracts/management-api.md *Exported data* except the secret and the also-start list (added by T051); delivery URL built from the root URL; `configure` (Item/Configure) and `@POST` `configSubmit`, `enable`, `disable`, `doDelete`, `regenerateSecret` (optional own `secret` for GitLab only) — all through `WebhookRegistry.apply`, with form errors per contracts/management-api.md *Refusals*
- [X] T038 [P] [US1] Create the job-level views `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` (hook list: name, preset, URL, owner, enabled), `new.jelly` (preset, name, events from the preset list or free text for Generic, optional own secret for GitLab) and `created.jelly` (URL and secret once with `l:copyButton`); existing layout tags only, `escape-by-default='true'`, no inline script (R13)
- [X] T039 [P] [US1] Create the hook views `core/src/main/resources/jenkins/webhooks/HookView/index.jelly` (settings without secret, URL with copy control, owner shown prominently, enabled state, enable/disable/delete/regenerate controls as crumb-protected POST forms shown only with Item/Configure), `configure.jelly` (name, events, enabled), `changelog.jelly` (FR-005) and `example.jelly` (Generic `curl`/`openssl` example with a `<secret>` placeholder, FR-006)
- [X] T040 [US1] Add the user-visible strings for US1 (outcome reasons, refusal messages, cause text, form errors) to `core/src/main/resources/jenkins/webhooks/Messages.properties` and field help `help-name.html`, `help-preset.html`, `help-events.html`, `help-secret.html` under `core/src/main/resources/jenkins/webhooks/WebhooksAction/`

**Checkpoint**: User Story 1 is fully functional — T024 – T027 pass; quickstart.md *Scenario 1* works by hand

---

## Phase 4: User Story 2 - A hook never extends anyone's reach (Priority: P1)

**Goal**: No configuration route, teammate, reader or sender can use a hook to start — or choose the parameters of — a build they could not start with **Build Now**; owners are assigned by the system only; copies get new IDs, secrets and owners.

**Independent Test**: With `owner` (Build on A and X), `mate` (Configure and Build on A only) and `reader` (Read on A only): `mate` cannot make the hook start X by any route, `reader` cannot start anything, and nobody can create a hook owned by someone else (quickstart.md *Scenario 2*).

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] Integration test `test/src/test/java/jenkins/webhooks/WebhookAuthorityTest.java` (acceptance scenarios 1, 2, 6; FR-007, FR-010 – FR-012): `mate` is refused add-X, edit, enable, take ownership and regenerate on a hook listing X, with an explanation that does not name X, but may disable and delete; when the owner loses Build on a job, is deleted or is disabled, that job is not started, the delivery records why and the hook page shows the warning and **Take ownership**; with a "run as triggering user" `QueueItemAuthenticator` configured the build runs exactly as the owner's **Build Now** would, and with none it runs as the default; no `QueueItemAuthenticator` from `jenkins.webhooks` is registered; forged `WebhookDeliveryAction`/`WebhookCause` data on a build changes no authorization decision
- [X] T042 [P] [US2] Integration test `test/src/test/java/jenkins/webhooks/WebhookConfigRoutesTest.java` covering every row of the R3 reconciliation table and contracts/management-api.md *Job configuration* (acceptance scenarios 3, 5; FR-008, FR-013, FR-042, FR-049): `config.xml` POST, `createItem` with XML, job copy, CLI `create-job` / `update-job` / `copy-job`; submitted `<owner>`, `<createdBy>`, timestamps ignored; owner different from stored → the **submitter** takes ownership or the change is reverted; refused edit reverted with a notice on the Webhooks page and `config.xml` read back equal to the accepted state; unknown ID / ID used on another job / foreign or invalid envelope → new hook owned by the submitter with new ID and secret, stored disabled when the submitter lacks Build on an also-start job; anonymous or `SYSTEM` submitter → disabled, ownerless; more than 20 hooks; removed hook deleted with its history; copy → new IDs, old secret rejected, copier is owner; unchanged export/import keeps ID, secret and owner; a `config.xml` edited on disk then reloaded leaves the hook inactive with the "not accepted" warning; rename/move keeps URL and history; delete (including a parent folder) removes hooks and history
- [X] T043 [P] [US2] Permission-matrix test `test/src/test/java/jenkins/webhooks/WebhookPermissionMatrixTest.java` (SC-003): a table-driven test that drives every management route available so far (HTML form posts for create / edit / enable / disable / delete / regenerate / take ownership, `config.xml` POST, `createItem`, copy) as `owner`, `mate`, `reader` and anonymous, and asserts for each cell the allowed/refused answer and that no build of a job the actor cannot build with **Build Now** results; structured so US7 and US9 can add rows

### Implementation for User Story 2

- [X] T044 [US2] Implement `core/src/main/java/jenkins/webhooks/WebhookReconciler.java` (`ItemListener.onCreated` / `onUpdated`): acting as the submitting user, compare the job's `WebhookJobProperty` with the registry and apply every row of the R3 reconciliation table through `WebhookRegistry.apply` only (rule 1) — identical, edit, owner differs → take ownership by the actor, create (new ID if taken elsewhere, new secret unless the envelope is valid for this unused ID), delete, over-limit / invalid, anonymous or `SYSTEM` actor — always overwriting system-maintained fields (data-model.md `Webhook.owner`, `Webhook.createdBy`, `Webhook.createdAt`, `Webhook.lastEditedBy`, `Webhook.lastEditedAt`) from the registry, then saving the job so `config.xml` equals the accepted state; guard against re-entrancy from its own save; change-log `ChangeLogEntry.route` = `CONFIG`
- [X] T045 [US2] Add copy handling to `core/src/main/java/jenkins/webhooks/WebhookReconciler.java` (`onCopied`): every hook in the copy is a create by the copying user with a new ID and a new generated secret, disabled when the copier lacks Build on an also-start job; `ChangeLogEntry.route` = `COPY` (FR-013)
- [X] T046 [US2] Add job lifecycle handling to `core/src/main/java/jenkins/webhooks/WebhookReconciler.java`: `onLocationChanged` updates data-model.md `HookRecord.jobFullName` (URL and history unchanged); `onDeleted` — including every job inside a deleted folder — removes registry entries and delivery directories through `DeliveryStore` (FR-042)
- [X] T047 [US2] Add refusal notices and inactive detection to `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`: record refused configuration changes in data-model.md `HookRecord.notices` (who, when, why — no secrets) with a `WARNING` log line; on startup and on reload from disk, a property entry whose ID is unknown or whose digest differs from the accepted definition is reported inactive ("not accepted — re-save or take ownership") and starts nothing (R3 *Startup and reload from disk*)
- [X] T048 [US2] Add the derived `ownerProblem` of data-model.md *HookRecord* (*Derived, not stored*) to `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` and expose it as `warnings[]` on `core/src/main/java/jenkins/webhooks/HookView.java`, without revealing which unreadable job causes it
- [X] T049 [US2] Add `@POST takeOwnership` to `core/src/main/java/jenkins/webhooks/HookView.java` (through `WebhookRegistry.apply`; `OWNERSHIP_TAKEN` logged) and make every refusal for a missing Build permission on an also-start job use the single message of contracts/management-api.md *Refusals*
- [X] T050 [US2] Update `core/src/main/resources/jenkins/webhooks/HookView/index.jelly` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`: owner warning with **Take ownership** (shown to Item/Configure), inactive-hook warning, and the list of refusal notices
- [X] T051 [US2] Implement viewer-relative job names in `core/src/main/java/jenkins/webhooks/HookView.java`: export `alsoStart[]` as `{name}` only when `Jenkins.getItemByFullName` resolves for the **viewer**, otherwise `{hidden: true}`, identical for "no permission" and "does not exist" (FR-014, rule 12)
- [X] T052 [US2] Add the US2 strings (refusal explanation, owner warnings, notices, take-ownership confirmation) to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: User Stories 1 and 2 both pass — T041 – T043 pass; quickstart.md *Scenario 2* steps 2 – 5 and 7 work by hand (step 6, redeliver, arrives with US7)

---

## Phase 5: User Story 3 - Build exactly what was pushed (Priority: P2)

**Goal**: Body fields map to build parameters, a ref pattern limits which pushes build, and named parameters may be supplied on the hook URL when the hook allows them.

**Independent Test**: Configure mappings and a ref pattern, send deliveries for matching and non-matching refs and with allowed and disallowed URL parameters, and check the started build's parameters and the recorded `filtered` reason and notes (quickstart.md *Scenario 3*).

### Tests for User Story 3 ⚠️

- [X] T053 [P] [US3] Integration test `test/src/test/java/jenkins/webhooks/WebhookMappingTest.java` (acceptance scenarios 1 – 6; FR-023 – FR-028): mapped `BRANCH`/`GIT_SHA` reach the build; default mapping rows per preset; non-matching and absent ref → `filtered` naming ref and pattern, with the ref path of each preset including GitLab merge requests and Bitbucket `$.push.changes[0].new.name`; allowed URL parameter overrides the body value, first value wins, disallowed ones ignored and noted; absent path → job default; value over 4 KB truncated and noted; parameters the job does not define are dropped; a value rejected by the parameter definition (e.g. a choice) skips that job with a reason; `callback_url` never becomes a build parameter; a value mapped to a password parameter is stored masked, not as the value; invalid path / pattern / names refused on save with a field error

### Implementation for User Story 3

- [X] T054 [US3] Add ref filtering to `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`: extract the ref with the preset's path (contracts/delivery-endpoint.md *Ref extraction*), match with `RefGlob` against data-model.md `Webhook.refPattern`, and record `FILTERED` with a reason naming the ref and the pattern when absent or not matching (FR-024)
- [X] T055 [US3] Add parameter derivation to `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`: evaluate data-model.md `Webhook.mappings` with `PayloadPath`, truncate and note per R10; overlay query-string values only for names in data-model.md `Webhook.allowedUrlParameters` (first value wins, overrides body), listing every other name in `Delivery.notes` (FR-026); keep the reserved target `callback_url` out of the build parameters and carry it separately for US8 (FR-028); fill data-model.md `Delivery.parameters`
- [X] T056 [US3] Extend `core/src/main/java/jenkins/webhooks/BuildStarter.java` per R8 step 3: for each defined `SimpleParameterDefinition` with a supplied value call `createValue(String)`, skip the job with a reason when the definition rejects it, use defaults for unsupplied ones, drop names the job does not define (FR-027, rule 6); mark values whose target is a password-type or sensitive parameter on any target job so `Delivery.parameters` persists a mask instead of the value (R9 *Sensitive parameters*)
- [X] T057 [US3] Extend `core/src/main/java/jenkins/webhooks/HookView.java` and `core/src/main/resources/jenkins/webhooks/HookView/configure.jelly` with the ref pattern, mapping rows (pre-filled with the preset's default rows on create) and allowed URL parameter names; field errors from `Webhook.validate()`; `doCheckRefPattern` / `doCheckPath` validation
- [X] T058 [P] [US3] Add field help `help-refPattern.html`, `help-mappings.html`, `help-allowedUrlParameters.html` under `core/src/main/resources/jenkins/webhooks/HookView/` (glob and path syntax from contracts/delivery-endpoint.md; the query string is not covered by the signature) and the US3 strings to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: T053 passes; quickstart.md *Scenario 3* works by hand

---

## Phase 6: User Story 4 - Developers see why a push did or did not build (Priority: P2)

**Goal**: A user with Item/Read opens the job's **Deliveries** tab and sees every recent delivery with outcome and reason, started builds and callback outcome, and can expand a row to compare headers, query string and body with the derived parameters — with credentials redacted, content inert and unreadable jobs hidden.

**Independent Test**: Send triggered, filtered, disabled and rejected deliveries; as `reader` confirm each appears with the right outcome and reason and that no secret or reusable credential is visible (quickstart.md *Scenario 4*).

### Tests for User Story 4 ⚠️

- [X] T059 [P] [US4] Integration test `test/src/test/java/jenkins/webhooks/WebhookDeliveriesTabTest.java` (acceptance scenarios 1 – 4; FR-038 – FR-041, FR-014): as `reader`, rows show time, source address, event, delivery ID, outcome with reason, build links and callback outcome; the detail shows redacted headers ("redacted — signature valid"), query string, body and parameters; a body and header containing `<script>` are rendered escaped; the body endpoint answers `text/plain; charset=UTF-8` with `nosniff` and `Content-Disposition: attachment`; a target job the viewer cannot read appears as hidden with no name, link or build number in HTML and `api/json`; password-type parameter values are masked; rejected attempts are listed with metadata only; a flood of rejected requests neither grows storage beyond its bound nor displaces authenticated deliveries; history is trimmed to the configured size; anonymous without Item/Read is refused
- [X] T060 [US4] Extend `test/src/test/java/jenkins/webhooks/WebhookRestartTest.java` (acceptance scenario 5): the Deliveries tab shows the same history, outcomes and build links after a controller restart

### Implementation for User Story 4

- [X] T061 [US4] Implement `core/src/main/java/jenkins/webhooks/DeliveryView.java`: per-viewer `@ExportedBean` exposing the `deliveries[]` fields of contracts/management-api.md *Exported data* — targets as `{job, …}` only when the job resolves for the viewer, otherwise `{hidden: true}` (rule 12); parameters as value or `masked: true`; `bodyUrl`; `redeliverable` fixed to false until T079; a body method serving the stored bytes streamed with the headers the contract requires (rule 14); Item/Read checked in every web method
- [X] T062 [US4] Add delivery access to `core/src/main/java/jenkins/webhooks/HookView.java` (`getDelivery(seq)`, exported `deliveries[]` and `rejected[]`) and to `core/src/main/java/jenkins/webhooks/WebhooksAction.java` (`deliveries` page model: all hooks of the job, newest first, paged)
- [X] T063 [P] [US4] Create `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`: tab bar with **Webhooks** / **Deliveries**, `jenkins-table` rows per FR-041, a separate list of rejected attempts per hook, paging; all sender-supplied text through escaped Jelly output, never `<j:out>` (rule 14)
- [X] T064 [P] [US4] Create `core/src/main/resources/jenkins/webhooks/DeliveryView/index.jelly`: headers, query string, body (in `<pre>`, streamed/truncated for display with a link to the body download), derived parameters with source/truncated/masked markers, targets with reasons, notes, callback outcome placeholder
- [X] T065 [US4] Make delivery rows expandable in `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly` using existing components; only if none suffices, add an ES module `src/main/js/pages/webhooks/deliveries.js` (registered in `webpack.config.js`) and styles `src/main/scss/pages/_webhooks.scss` — no inline script (CSP)
- [X] T066 [US4] Add the US4 strings (column titles, redaction and mask markers, "a job you cannot see", empty states) to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: T059 – T060 pass; quickstart.md *Scenario 4* works by hand

---

## Phase 7: User Story 5 - Provider retries never start the same builds twice (Priority: P2)

**Goal**: An authenticated delivery whose ID was already seen in the hook's retained history is recorded as `duplicate` and starts nothing, including when copies arrive at the same moment.

**Independent Test**: Send the same authenticated delivery ID twice — sequentially and simultaneously — and confirm exactly one set of builds starts and the other copies are recorded as `duplicate` (quickstart.md *Scenario 5*).

### Tests for User Story 5 ⚠️

- [X] T067 [P] [US5] Integration test `test/src/test/java/jenkins/webhooks/WebhookDuplicateTest.java` (acceptance scenarios 1 – 4; FR-031, SC-007, invariant 6): sequential repeat → `202` + `duplicate`, no build; 2 – 10 concurrent copies (repeated trials) → exactly one build, the rest `duplicate`; a `rejected` attempt with an ID does not suppress the later genuine delivery; deliveries without an ID get distinct generated IDs; an ID trimmed out of the retained history is treated as new; a copy answered `503` leaves no claim, so the provider's retry is processed

### Implementation for User Story 5

- [X] T068 [US5] Add the duplicate claim to `core/src/main/java/jenkins/webhooks/DeliveryStore.java`: `claim(hookId, deliveryId)` / `release(...)` executed under the hook lock against the index of authenticated deliveries only — rejected attempts never indexed (rule 9); the index follows trimming so the detection window equals the retained history
- [X] T069 [US5] Insert step 7 of R6 into `core/src/main/java/jenkins/webhooks/WebhookReceiver.java`: under the hook's lock, an already-claimed delivery ID is recorded as `DONE`/`DUPLICATE` with a reason naming the earlier delivery and answered `202`; the claim is released when the backlog slot cannot be reserved (`503`); generated IDs are claimed like provider IDs
- [X] T070 [US5] Add the `duplicate` reason text to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: T067 passes; quickstart.md *Scenario 5* works by hand

---

## Phase 8: User Story 6 - One delivery starts several pipelines; a team shares its hooks (Priority: P3)

**Goal**: A hook lists other jobs under **also start** and one delivery starts them all with the same mapped parameters; eligible teammates keep editing the hook without changing its owner, and can take ownership.

**Independent Test**: Configure a hook with three also-start jobs, send one delivery, confirm four builds; have a second job owner with Build on all four edit the filter and confirm the owner is unchanged, the edit is attributed to them and builds still start.

### Tests for User Story 6 ⚠️

- [X] T071 [P] [US6] Integration test `test/src/test/java/jenkins/webhooks/WebhookAlsoStartTest.java` (acceptance scenarios 1 – 4; FR-029, FR-011, edge cases): four jobs start, each receiving only the parameters it defines; an entry that no longer exists, is disabled or that the owner may not build is skipped with a reason while the rest start; an entry listed twice or equal to the hook's own job starts once; jobs in folders addressed by absolute full name; two deliveries merged by the queue both link to the same build; an eligible teammate's edit keeps the owner, appears in the change log under the teammate, and deliveries keep building; **Take ownership** by an eligible job owner changes the owner and is logged; also-start form validation gives the same answer for an unreadable and a non-existent job

### Implementation for User Story 6

- [X] T072 [US6] Extend `core/src/main/java/jenkins/webhooks/BuildStarter.java` to start the hook's own job first and then each data-model.md `Webhook.alsoStart` entry, resolved by absolute full name **as the owner**, de-duplicated by resolved item, each with its own `DeliveryTarget` and owner Build check, one failure never preventing the others (FR-029, R19 *Also-start entries*); `TRIGGERED` iff at least one target reached `QUEUED` (invariant 5); merged queue items recorded for every delivery (R11)
- [X] T073 [US6] Extend `core/src/main/java/jenkins/webhooks/HookView.java` and `core/src/main/resources/jenkins/webhooks/HookView/configure.jelly` with the **also start** list (and the same field on `core/src/main/resources/jenkins/webhooks/WebhooksAction/new.jelly`): entries the viewer cannot resolve are shown as "a job you cannot see" and preserved on save; `doCheckAlsoStart` is not an existence oracle (rule 12); the save goes through `WebhookRegistry.apply` so FR-010 applies to the resulting list
- [X] T074 [US6] Show also-start jobs (viewer-relative) and per-target reasons on `core/src/main/resources/jenkins/webhooks/HookView/index.jelly` and `core/src/main/resources/jenkins/webhooks/DeliveryView/index.jelly`; add `help-alsoStart.html` under `core/src/main/resources/jenkins/webhooks/HookView/` and the US6 strings to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: T071 passes

---

## Phase 9: User Story 7 - Redeliver instead of pushing an empty commit (Priority: P3)

**Goal**: A user allowed to build the hook's job re-runs a stored, authenticated delivery through filtering, mapping and build start under the hook's current configuration, as a new delivery that references the original.

**Independent Test**: Redeliver an authenticated delivery as a user with Item/Build and confirm a new linked delivery and build; attempt it as a Read-only user, on a `rejected` attempt and on a delivery older than the last secret regeneration and confirm refusal (quickstart.md *Scenario 6* and *Scenario 2* step 6).

### Tests for User Story 7 ⚠️

- [X] T075 [P] [US7] Integration test `test/src/test/java/jenkins/webhooks/WebhookRedeliverTest.java` (acceptance scenarios 1 – 4 and US2 scenario 4; FR-043 – FR-046; contracts/management-api.md *Redeliver semantics* and *Refusals*): new delivery `<original>-r<n>` (smallest unused `n`; a redelivery of a redelivery references the root original) naming the user, processed under the **current** configuration; cause mentions "redelivered by"; no button and `403` on direct POST for `reader`; missing crumb refused; rejected attempts not redeliverable; `400` for a delivery older than the last secret regeneration or whose body was trimmed; a job is started only if both the owner and the redelivering user may build it, others skipped with a reason; disabled hook → `disabled`; `503` when the backlog is full; duplicate check skipped
- [X] T076 [US7] Add redeliver rows (HTML POST as `owner`, `mate`, `reader`, anonymous) to `test/src/test/java/jenkins/webhooks/WebhookPermissionMatrixTest.java`

### Implementation for User Story 7

- [X] T077 [US7] Implement `redeliver(hookId, seq, actor)` in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` per R19 (*Redelivery ID*, *Redeliver precondition*): refuse unless the original is an authenticated delivery, its `Delivery.receivedAt` is not earlier than `HookRecord.secretChangedAt`, and its body file still exists; reserve a backlog slot; create a new delivery from the stored body, headers and query string with data-model.md `Delivery.deliveryId` = `<root original>-r<n>`, `Delivery.originalSeq`, `Delivery.originalDeliveryId` and `Delivery.redeliveredBy`; enqueue; hook data read from `HookRecord` only (rule 2)
- [X] T078 [US7] Handle redeliveries in `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java` and `core/src/main/java/jenkins/webhooks/BuildStarter.java`: skip the secret and duplicate checks, record `DISABLED` on a disabled hook (FR-046), require `Item.BUILD` for the redelivering user in addition to the owner on every target (FR-045, invariant 7), and pass `WebhookCause.redeliveredBy` (FR-030); the build is still attributed to the owner (R8 *Note*)
- [X] T079 [US7] Add `@POST redeliver` to `core/src/main/java/jenkins/webhooks/DeliveryView.java` requiring `Item.BUILD` on the hook's job (FR-043), with the answers of contracts/management-api.md *Refusals*; compute `redeliverable` per viewer and delivery; show the **Redeliver** control, the original delivery and the redelivering user in `core/src/main/resources/jenkins/webhooks/DeliveryView/index.jelly` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`; add the US7 strings to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: T075 – T076 pass; quickstart.md *Scenario 6* works by hand

---

## Phase 10: User Story 8 - The caller learns the result (Priority: P3)

**Goal**: When every build a delivery started has finished, Jenkins posts one signed result summary to the delivery's callback address — the hook's configured address, or a per-delivery address inside it — and records the outcome on the delivery.

**Independent Test**: Configure a callback address, send a delivery with a per-request address under it, let the builds finish and confirm exactly one signed POST and its recorded outcome; repeat with an address outside the allowed destination and confirm it is not called (quickstart.md *Scenario 7*).

### Tests for User Story 8 ⚠️

- [X] T080 [P] [US8] Unit test `core/src/test/java/jenkins/webhooks/CallbackScopeTest.java` for contracts/result-callback.md *Where* and R12: same scheme / host (case-insensitive) / effective port; path equal or below at a `/` boundary (`/api/requests` vs `/api/requests-evil`); user-info, fragment, `..`, encoded `/`, encoded `.`, backslash, non-http schemes and relative addresses rejected; administrator allow-list entries `scheme://host[:port][/prefix]` matched by the same rule; empty allow-list = unrestricted
- [X] T081 [P] [US8] Integration test `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java` against a local `com.sun.net.httpserver.HttpServer` (acceptance scenarios 1 – 5; FR-033 – FR-037, SC-010, SC-011, invariant 8): exactly one POST after all builds finish with the JSON body and headers of contracts/result-callback.md, signature verifying with the hook secret, overall result = worst result, a build cancelled in the queue reported as `NOT_BUILT` with null number and URL, skipped jobs not listed, no secret / headers / parameter values in the body; per-delivery address used only inside the configured address, otherwise the configured one is used and the ignored address noted; `callback_url` from the query string only when allowed; `5xx` and connection failure retried up to 3 times then recorded; `4xx` final; cross-host redirect not followed and recorded, same-origin redirect followed (max 5); administrator allow-list enforced on save, at send time and per hop; timeout from settings; outcome (address, status, latency, attempts, first 4 KB as escaped text) shown on the delivery; no callback when nothing started; after restart a callback found `SENDING` is `UNKNOWN` and not resent, a `PENDING` one whose builds finished is sent

### Implementation for User Story 8

- [X] T082 [P] [US8] Implement `core/src/main/java/jenkins/webhooks/CallbackScope.java` per R12 *Address selection* and FR-034: syntactic validity of a callback address, "is under configured address", "is within the administrator's allowed destinations" (data-model.md `WebhookSettings.allowedCallbackDestinations`), and selection of the address for a delivery with the note for an ignored per-delivery address
- [X] T083 [US8] Enforce data-model.md `Webhook.callbackUrl` when a hook is saved: call `CallbackScope` from `Webhook.validate()` in `core/src/main/java/jenkins/webhooks/Webhook.java` (including the allow-list when one is set), and add the callback address field with `help-callbackUrl.html` to `core/src/main/java/jenkins/webhooks/HookView.java` and `core/src/main/resources/jenkins/webhooks/HookView/configure.jelly`
- [X] T084 [US8] In `core/src/main/java/jenkins/webhooks/DeliveryProcessor.java`, after build start choose the callback address with `CallbackScope` from the hook's address and the per-delivery `callback_url` (mapping, or query string only if allowed — T055) and initialise data-model.md `Delivery.callback` with `CallbackOutcome.url` and `CallbackOutcome.state` (`PENDING`, or `NOT_SENT` when no build started or no address), noting an ignored address in `Delivery.notes`
- [X] T085 [US8] Implement `core/src/main/java/jenkins/webhooks/CallbackSender.java` per R12 and contracts/result-callback.md: own small scheduled executor; JSON summary built from the delivery's started targets only; `Content-Type`, `User-Agent`, `X-Jenkins-Delivery`, `X-Jenkins-Signature` signed with `WebhookSecret`; `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER`; timeout from `WebhookSettings.callbackTimeoutSeconds`; manual redirects (max 5) only same-origin and inside the allow-list, rechecked per hop (rule 13); retries after 2 s, 10 s, 30 s on connection failure, timeout or `5xx`; persist `CallbackOutcome.state` `PENDING → SENDING → SENT | FAILED` with `CallbackOutcome.status`, `CallbackOutcome.latencyMillis`, `CallbackOutcome.attempts`, `CallbackOutcome.responseExcerpt` and `CallbackOutcome.note`; never a second logical callback (invariant 8); idle when the feature is off
- [X] T086 [US8] Trigger and recover callbacks: in `core/src/main/java/jenkins/webhooks/WebhookBuildListener.java` detect "every target finished, cancelled or never started" and hand the delivery to `CallbackSender` exactly once; in the startup initializer of `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` mark callbacks found `SENDING` as `UNKNOWN` "interrupted by restart" and send `PENDING` ones whose builds have already finished
- [X] T087 [US8] Show the callback outcome (address, state, status, latency, attempts, answer excerpt in `<pre>` as escaped text, note) in `core/src/main/resources/jenkins/webhooks/DeliveryView/index.jelly` and the callback column of `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`; export `callback{…}` from `core/src/main/java/jenkins/webhooks/DeliveryView.java`; add the US8 strings to `core/src/main/resources/jenkins/webhooks/Messages.properties`

**Checkpoint**: T080 – T081 pass; quickstart.md *Scenario 7* works by hand

---

## Phase 11: User Story 9 - Automation, administration and migration (Priority: P4)

**Goal**: Hooks are manageable from the CLI and readable through the remote API with the same permissions and redactions as the UI; administrators tune instance-wide settings and see statistics; jobs using "Trigger builds remotely" can be converted.

**Independent Test**: Create, list and delete a hook from the command line; read hooks and deliveries from the API as a Read-only user and check no secret appears; change settings as an administrator without restart; convert a job with a legacy token and confirm a working Generic hook with a new secret while the legacy trigger still works (quickstart.md *Scenario 8*).

### Tests for User Story 9 ⚠️

- [X] T088 [P] [US9] CLI test `test/src/test/java/jenkins/webhooks/WebhookCliTest.java` for contracts/cli.md (acceptance scenarios 1, 2; FR-047): `create-webhook` prints ID, URL and the secret once and makes the CLI user owner, with `--event` and `--disabled`; exit code `2` for the 21st hook or a taken name; `list-webhooks` (table, `--deliveries HOOK`, `--format json`) as `reader` shows no secret, redacted headers, masked values and no unreadable job names; `delete-webhook` by ID and by name; `redeliver-webhook` prints the new ID, exit `6` without Item/Build and `2` for refusals; all four commands unavailable when the feature is off
- [X] T089 [P] [US9] Remote API test `test/src/test/java/jenkins/webhooks/WebhookRemoteApiTest.java` (acceptance scenario 2; FR-048): `…/webhooks/api/json`, `api/xml` and `hook/<id>/api/json` with `depth`/`tree` return exactly the structure of contracts/management-api.md *Exported data* with the same redactions, masking, hidden jobs and permission checks as the pages; a hook requested under another job answers `404`
- [X] T090 [P] [US9] Administration test `test/src/test/java/jenkins/webhooks/WebhookAdminTest.java` (acceptance scenarios 4, 6; FR-050, FR-051, FR-054): `manage/webhooks/` and its `api/json` require Overall/Administer and are refused for Overall/Manage and Overall/SystemRead; the settings do not appear on the System page; out-of-range values refused; worker count, history size, callback timeout and allowed destinations take effect without restart; feature off (setting and system property) → delivery address, every webhook page, API and CLI command answer "not found", the **Webhooks** link and **Convert to webhook** disappear, nothing is processed or called back; statistics report deliveries by outcome including `rejected`, answer time, backlog depth, delivery-to-build-start time and callback success/failure
- [X] T091 [P] [US9] Migration test `test/src/test/java/jenkins/webhooks/WebhookConvertTest.java` (acceptance scenario 5; FR-052, FR-053): **Convert to webhook** is offered only on jobs with a "Trigger builds remotely" token and only to Item/Configure; it creates a Generic hook named after the job, owned by the converting user, with a **new** secret shown once and event `trigger`; the legacy `…/build?token=` URL still works unchanged; the legacy trigger's configuration help mentions Webhooks
- [X] T092 [US9] Add CLI rows (`create-webhook`, `delete-webhook`, `redeliver-webhook`, `list-webhooks`) and the convert action to `test/src/test/java/jenkins/webhooks/WebhookPermissionMatrixTest.java`, and CLI / `api/json` / `api/xml` / admin-API outputs to `test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java`

### Implementation for User Story 9

- [X] T093 [P] [US9] Implement `core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java` per contracts/cli.md `list-webhooks`: Item/Read; tab-separated hook and `--deliveries` listings and `--format json`, all rendered from `HookView` / `DeliveryView` so redaction, masking and hidden job names are shared with the UI (R14)
- [X] T094 [P] [US9] Implement `core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java` per contracts/cli.md `create-webhook`: `--preset`, `--name`, repeatable `--event`, `--disabled`; create through `WebhookRegistry.apply` with `ChangeLogEntry.route` = `CLI`; print ID, URL and secret once
- [X] T095 [P] [US9] Implement `core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java` per contracts/cli.md `delete-webhook` (hook addressed by ID or by name within the job; through `WebhookRegistry.apply`)
- [X] T096 [P] [US9] Implement `core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java` per contracts/cli.md `redeliver-webhook`, calling the same redeliver path and permission check as T079
- [X] T097 [US9] Add the CLI command descriptions and argument usage strings to `core/src/main/resources/jenkins/webhooks/Messages.properties`, map refusals to the exit codes of contracts/cli.md, and make all four commands answer "no such command" when the feature is off (R15)
- [X] T098 [US9] Complete the remote API in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`, `HookView.java` and `DeliveryView.java`: `getApi()` on each, `@Exported` on exactly the fields of contracts/management-api.md *Exported data* (`secretChangedAt`, `changeLog[]`, `rejected[]`, `originalId`, `redeliveredBy`, `redeliverable` included) and on nothing that carries the secret or its stored form (R14)
- [X] T099 [P] [US9] Implement `core/src/main/java/jenkins/webhooks/WebhookStatistics.java` per R15: in-memory per-minute counters for the last 60 minutes — deliveries by outcome including `rejected`, answer-time histogram/percentiles, backlog depth, delivery-to-build-start time, callback successes and failures — as an `@ExportedBean`
- [X] T100 [US9] Record statistics from `core/src/main/java/jenkins/webhooks/WebhookReceiver.java` (answer time, rejected, disabled, duplicate), `WebhookDispatcher.java` (backlog depth), `DeliveryProcessor.java` (outcome, delivery-to-build-start time) and `CallbackSender.java` (success/failure)
- [X] T101 [US9] Implement `core/src/main/java/jenkins/webhooks/WebhooksManagementLink.java` and `core/src/main/resources/jenkins/webhooks/WebhooksManagementLink/index.jelly` per contracts/management-api.md *Administration*: `ManagementLink` at `manage/webhooks` with `getRequiredPermission()` = `Jenkins.ADMINISTER`; settings form with range validation from data-model.md `WebhookSettings.workers`, `WebhookSettings.historySize`, `WebhookSettings.callbackTimeoutSeconds`, `WebhookSettings.allowedCallbackDestinations` and the `WebhookSettings.enabled` switch; `@POST configSubmit`; statistics tables; `getApi()`; the advice on setting allowed callback destinations (plan *Risks*); the link itself stays visible to administrators when the feature is off so it can be switched back on
- [X] T102 [US9] Apply setting changes without restart: `WebhookSettings` change listeners resize the `WebhookDispatcher` pool, re-trim histories in `DeliveryStore` lazily on next insert, and feed the timeout and allow-list to `CallbackSender` / `CallbackScope`, in `core/src/main/java/jenkins/webhooks/WebhookSettings.java` and `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`
- [X] T103 [US9] Implement **Convert to webhook** per R16: `@POST convert` in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` (job is a `ParameterizedJob` with a non-null `getAuthToken()`, Item/Configure, create through `WebhookRegistry.apply` with `ChangeLogEntry.route` = `CONVERT`, new secret shown once on `created.jelly`, legacy token untouched) and the button on `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`
- [X] T104 [P] [US9] Edit `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` so the "Trigger builds remotely" help points to the job's **Webhooks** page (FR-053; English text, existing translations untouched); no behavioural change to the legacy trigger (plan gate G-B)

**Checkpoint**: All user stories are independently functional — T088 – T092 pass; quickstart.md *Scenario 8* works by hand

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Verification of the plan's gates and rules across all stories

- [X] T105 [P] Audit `core/src/main/java/jenkins/webhooks/**`: `@Restricted(NoExternalUse.class)` on every type except `WebhookCause`, `@since TODO` on `WebhookCause`, class-named loggers, and no secret, header value, query string or body content in any log call, exception message or `toString()` (R18, plan gate G-G)
- [X] T106 [P] Audit `core/src/main/resources/jenkins/webhooks/**`: every user-visible string localisable (`Messages.properties` or `${%…}`), every view `escape-by-default='true'` with no `<j:out>` on stored or sender-supplied data, no inline script or inline event handlers (plan gate G-E, R13)
- [X] T107 Add `test/src/test/java/jenkins/webhooks/WebhookInvariantsTest.java` for the data-model.md invariants and plan security rules not already pinned by a story test: rule 1/2 (no caller of `HookRecord` mutators outside `WebhookRegistry`; runtime classes never reference `WebhookJobProperty` — checked by a source/bytecode scan), rule 10 (path-traversal and upper-case hook IDs answer `404` without touching the filesystem), rule 11 (every `do*` web method in the package is permission-checked and state-changing ones reject GET), and FR-015 (the crumb exclusion matches nothing but the delivery address)
- [X] T108 [P] Optional: add a JMH benchmark `test/src/test/java/benchmarks/WebhookReceiveBenchmark.java` for the receive path at 50 deliveries/s (SC-006; informative, not a build gate — R17)
- [X] T109 Run the full checks from quickstart.md *Build and automated checks* — `mvn -pl core -am verify -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false` and `mvn -pl test -am verify -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false` — and fix every Spotless, Checkstyle and SpotBugs finding in `core/src/main/java/jenkins/webhooks/` and the tests (plan gate G-F); also run the existing `test/src/test/java/hudson/model/BuildAuthorizationTokenTest.java` to confirm the legacy trigger is unchanged (G-B)
- [X] T110 Walk through quickstart.md *Scenario 1* – *Scenario 8* on a development controller (`mvn -pl war jetty:run`) with users `owner`, `mate`, `reader`, and correct any deviation in `core/src/main/java/jenkins/webhooks/` or `core/src/main/resources/jenkins/webhooks/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. It delivers the receive → process → start pipeline and the hook pages every later story extends
- **US2 (Phase 4)**: Depends on Foundational and on US1's pages (`HookView`, `WebhooksAction`). The reconciler tasks T044 – T047 need only the foundation and can start in parallel with US1
- **US3 – US8 (Phases 5 – 10)**: Each depends on US1; none depends on another of them except as listed below
- **US9 (Phase 11)**: Depends on US1; individual tasks depend on US4 (T093, T098 use `DeliveryView`), US7 (T096) and US8 (T100, T102 touch `CallbackSender`)
- **Polish (Phase 12)**: Depends on all stories that are to be shipped

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1, MVP) ─┬─▶ US2 (P1)
                                        ├─▶ US3 (P2) ──▶ (US8 uses the callback_url value carried by T055)
                                        ├─▶ US4 (P2) ──▶ (US7 and US8 add controls/columns to US4's views)
                                        ├─▶ US5 (P2)
                                        ├─▶ US6 (P3)
                                        ├─▶ US7 (P3)   needs DeliveryView from US4
                                        ├─▶ US8 (P3)   needs T055 (US3) and DeliveryView from US4
                                        └─▶ US9 (P4)   see Phase Dependencies
```

- **US1 (P1)**: No dependency on other stories.
- **US2 (P1)**: Extends US1's pages; its tests set also-start lists through `WebhookRegistry.apply` or `config.xml`, so it does not need US6's form field.
- **US3 (P2)**: Independent of US2, US4 – US9.
- **US4 (P2)**: Independent of US2, US3, US5 – US9 (shows whatever the pipeline has recorded).
- **US5 (P2)**: Independent of all but US1.
- **US6 (P3)**: Independent of all but US1; the permission rule it relies on is foundational (T020) and proven in US2.
- **US7 (P3)**: Needs US4's `DeliveryView` (T061) for its web method and button.
- **US8 (P3)**: Needs T055 (US3) for the per-delivery address and US4's views for display; without them it still works with the hook's configured address only.
- **US9 (P4)**: See Phase Dependencies.

### Files shared across stories (edit sequentially)

| File | Tasks |
|---|---|
| `WebhookRegistry.java` | T019, T020, T047, T048 |
| `WebhookReconciler.java` | T044, T045, T046 |
| `WebhookReceiver.java` | T034, T069, T100 |
| `DeliveryStore.java` | T023, T068 |
| `DeliveryProcessor.java` | T032, T054, T055, T078, T084, T100 |
| `BuildStarter.java` | T031, T056, T072, T078 |
| `WebhookDispatcher.java` | T033, T077, T086, T100, T102 |
| `WebhookBuildListener.java` | T035, T086 |
| `HookView.java` / `HookView/*.jelly` | T037, T039, T048 – T051, T057, T062, T073, T074, T083, T098 |
| `WebhooksAction.java` / `WebhooksAction/*.jelly` | T036, T038, T050, T062, T063, T065, T073, T079, T087, T098, T103 |
| `DeliveryView.java` / `DeliveryView/index.jelly` | T061, T064, T074, T079, T087, T098 |
| `Messages.properties` | T002, T040, T052, T058, T066, T070, T074, T079, T087, T097 |
| `WebhookPermissionMatrixTest.java` | T043, T076, T092 |
| `WebhookSecretExposureTest.java` | T027, T092 |
| `WebhookRestartTest.java` | T026, T060 |

### Within Each User Story

- Tests are written first and fail (or do not compile) before the implementation tasks of that story
- Data holders before services; services before web methods; web methods before Jelly views
- Tasks naming the same file run in ID order
- A story is complete when its checkpoint's tests pass

### Parallel Opportunities

- Phase 1: T003 alongside T001 – T002
- Phase 2: T004 – T007 (tests) together; T008 – T012 together; T015, T021, T022 together with T014
- Once Phase 2 is done: US1 implementation and the US2 reconciler tasks (T044 – T047) can proceed side by side
- Once US1 is done: US3, US4, US5 and US6 can be developed in parallel by different people, coordinating on the shared files in the table above
- Within US9: the four CLI commands (T093 – T096), `WebhookStatistics` (T099) and the help-text edit (T104) are independent files
- All test tasks marked [P] within a story can be written in parallel

---

## Parallel Example: Foundational phase

```bash
# Unit tests first, all in different files:
Task: "Unit test core/src/test/java/jenkins/webhooks/PayloadPathTest.java"        # T004
Task: "Unit test core/src/test/java/jenkins/webhooks/RefGlobTest.java"            # T005
Task: "Unit test core/src/test/java/jenkins/webhooks/WebhookSecretTest.java"      # T006
Task: "Unit test core/src/test/java/jenkins/webhooks/HeaderRedactorTest.java"     # T007

# Then the independent building blocks:
Task: "Implement core/src/main/java/jenkins/webhooks/PayloadPath.java"            # T008
Task: "Implement core/src/main/java/jenkins/webhooks/RefGlob.java"                # T009
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookPreset.java"          # T010
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookSecret.java"          # T012
```

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract test test/src/test/java/jenkins/webhooks/WebhookReceiverTest.java"          # T024
Task: "Integration test test/src/test/java/jenkins/webhooks/WebhookHookPagesTest.java"      # T025
Task: "Restart test test/src/test/java/jenkins/webhooks/WebhookRestartTest.java"            # T026
Task: "Secret-exposure test test/src/test/java/jenkins/webhooks/WebhookSecretExposureTest.java"  # T027

# Launch the independent implementation files together:
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java"            # T028
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookCause.java + description.jelly" # T029
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookDeliveryAction.java"            # T030
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookBuildListener.java"             # T035
# After T036/T037 define the page models:
Task: "Create WebhooksAction/index.jelly, new.jelly, created.jelly"                         # T038
Task: "Create HookView/index.jelly, configure.jelly, changelog.jelly, example.jelly"        # T039
```

## Parallel Example: User Story 2

```bash
Task: "Integration test test/src/test/java/jenkins/webhooks/WebhookAuthorityTest.java"          # T041
Task: "Integration test test/src/test/java/jenkins/webhooks/WebhookConfigRoutesTest.java"       # T042
Task: "Permission-matrix test test/src/test/java/jenkins/webhooks/WebhookPermissionMatrixTest.java"  # T043
```

## Parallel Example: User Stories 3 – 8

```bash
# One test class per story, each in its own file — can be written together once US1 exists:
Task: "test/src/test/java/jenkins/webhooks/WebhookMappingTest.java"         # T053 (US3)
Task: "test/src/test/java/jenkins/webhooks/WebhookDeliveriesTabTest.java"   # T059 (US4)
Task: "test/src/test/java/jenkins/webhooks/WebhookDuplicateTest.java"       # T067 (US5)
Task: "test/src/test/java/jenkins/webhooks/WebhookAlsoStartTest.java"       # T071 (US6)
Task: "test/src/test/java/jenkins/webhooks/WebhookRedeliverTest.java"       # T075 (US7)
Task: "core/src/test/java/jenkins/webhooks/CallbackScopeTest.java"          # T080 (US8)
Task: "test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java"        # T081 (US8)
```

## Parallel Example: User Story 9

```bash
Task: "Implement core/src/main/java/jenkins/webhooks/cli/ListWebhooksCommand.java"       # T093
Task: "Implement core/src/main/java/jenkins/webhooks/cli/CreateWebhookCommand.java"      # T094
Task: "Implement core/src/main/java/jenkins/webhooks/cli/DeleteWebhookCommand.java"      # T095
Task: "Implement core/src/main/java/jenkins/webhooks/cli/RedeliverWebhookCommand.java"   # T096
Task: "Implement core/src/main/java/jenkins/webhooks/WebhookStatistics.java"             # T099
Task: "Edit core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly"   # T104
```

---

## Implementation Strategy

### MVP First (User Story 1, shipped together with User Story 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories; contains the single enforcement point)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: T024 – T027 pass; quickstart.md *Scenario 1*
5. US1 alone is demonstrable. **Do not release it without Phase 4 (US2)**: both are P1, and until the reconciler (T044 – T047) exists, hooks arriving through `config.xml`, copy or CLI job commands are merely inert rather than handled, and the permission-matrix evidence for SC-003 is missing

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate → demo (MVP)
3. US2 → validate → first releasable increment (P1 complete)
4. US3, US4, US5 (P2) → validate each → release
5. US6, US7, US8 (P3) → validate each → release
6. US9 (P4) → validate → release
7. Polish → run T109 and T110 before the feature is declared complete

### Parallel Team Strategy

With several developers:

1. Everyone completes Setup + Foundational together (T008 – T012 and the test tasks split across people)
2. Then: Developer A — US1 receive pipeline (T028 – T035); Developer B — US1 pages (T036 – T040); Developer C — US2 reconciler (T044 – T047) and the US2 tests
3. After US1: one developer each on US3, US4, US5, US6, merging edits to the shared files in ID order
4. US7 and US8 after US4 (and T055); US9 last

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- `Messages.properties` is shared: each task adds only its own keys; when [P] tasks of different stories run at the same time, merge key additions one after another
- data-model.md is the source for every field rule; a task that cites `Entity.field` implements that row as written and adds nothing unless the task says so
- Security rules 1 – 14 in plan.md apply to every task; a task that would require breaking one is wrong — stop and re-read the rule rather than work around it
- Verify tests fail before implementing; commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Outside this repository and therefore not tasks here: the Pipeline Graph View "started by" line, external remote-trigger documentation, and the post-release measures SC-008 and SC-012 (spec.md *Other assumptions*)
