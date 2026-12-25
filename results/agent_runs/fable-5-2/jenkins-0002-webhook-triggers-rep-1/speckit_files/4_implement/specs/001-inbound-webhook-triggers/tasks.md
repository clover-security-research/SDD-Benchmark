---

description: "Task list for the Inbound Webhook Triggers feature"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context, "Testing") and research.md R20 require a test for every acceptance scenario and edge case, and negative tests through every channel for the security-relevant requirements. Test tasks are listed first in each story; write them first and see them fail.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US8)
- Every task names the file(s) it creates or edits

## Path Conventions

Paths are relative to the repository root. Short forms used below:

- `MAIN/` = `core/src/main/java/jenkins/webhook/`
- `RES/` = `core/src/main/resources/jenkins/webhook/`
- `UNIT/` = `core/src/test/java/jenkins/webhook/` (plain JUnit 5, no controller)
- `IT/` = `test/src/test/java/jenkins/webhook/` (JUnit 5 with a running controller, `MockAuthorizationStrategy`)

References: `R<n>` = section of [research.md](research.md); `FR-…`/`SC-…` = [spec.md](spec.md); `data-model.md → Entity.field` = the canonical definition of that field in [data-model.md](data-model.md) (types, limits and rules are taken from there and are not repeated here).

Rules that apply to every task:

- All new classes are `@Restricted(NoExternalUse.class)` unless stated otherwise; new public API gets `@since TODO`.
- User-visible strings go into `RES/Messages.properties` or the view's own `.properties` file. `Messages.properties` is shared: add keys prefixed with the class name, append only.
- Jelly views use `escape-by-default='true'`; sender- or destination-supplied text is only written through escaped expressions inside `<pre>`/`<code>`, never `<j:out>`, never as an `href`, never through the markup formatter; no inline script (R14).
- Only `WebhookManager` writes sealed records. Every decision (owner, permissions, targets, secret) reads the sealed record, never the `WebhookJobProperty` and never a `Cause`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared test support. No new dependency is added (R2).

- [X] T001 Create the package skeleton: `MAIN/package-info.java` (package Javadoc naming the feature and pointing to the sealed-record rule), empty `RES/Messages.properties`, and `MAIN/cli/package-info.java`
- [X] T002 [P] Create the shared integration-test helper `IT/WebhookTestSupport.java`: HMAC-SHA256 `sha256=<hex>` signing of a body, raw `POST` to `/webhook/<id>/` with arbitrary headers and no Jenkins credentials or crumb, a `MockAuthorizationStrategy` set-up with users `alice`, `bob`, `carol` and an administrator as in quickstart.md, and a "wait until this delivery is closed" poll

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hook model, sealed-record storage, the one writer, the portable copy in `config.xml`, administrator settings and the feature switch.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 [P] Create `MAIN/WebhookPreset.java`: enum with the four values of data-model.md → `Webhook.preset`; per value: selectable event list (Generic: free text), default mappings from the "Preset defaults" table of data-model.md, the proof header, event header and delivery-ID header from contracts/receiver.md, and the ref path of FR-027
- [X] T004 [P] Create `MAIN/PayloadPath.java` (compile and validate the path syntax of data-model.md → `ParameterMapping.path` and R13; evaluation against a parsed document is added in T044) and `UNIT/PayloadPathTest.java` (valid and invalid paths, length limit)
- [X] T005 [P] Create `MAIN/RefGlob.java` (glob of R13 compiled to a quoted regular expression; limit of data-model.md → `Webhook.refPattern`) and `UNIT/RefGlobTest.java` (`*`, `**`, `?`, regex metacharacters taken literally, over-long pattern refused)
- [X] T006 [P] Create `MAIN/ParameterMapping.java` and `MAIN/AlsoStartEntry.java` with the fields of data-model.md → `ParameterMapping.parameter`, `ParameterMapping.path`, `AlsoStartEntry.job`, `AlsoStartEntry.stale` (the reserved target `callback_url` is a constant on `ParameterMapping`)
- [X] T007 Create `MAIN/Webhook.java` with the fields of data-model.md → `Webhook.id`, `Webhook.name`, `Webhook.preset`, `Webhook.secret`, `Webhook.ownerId`, `Webhook.enabled`, `Webhook.events`, `Webhook.refPattern`, `Webhook.mappings`, `Webhook.allowedUrlParameters`, `Webhook.alsoStart`, `Webhook.callbackUrl`; immutable value object with a copy-with builder, content equality that includes the secret, and no `toString`, getter or log path that yields the plain secret (R5) (depends on T003, T006)
- [X] T008 [P] Create `MAIN/HookHistoryEntry.java` and `MAIN/SealedHook.java` with the fields of data-model.md → `HookHistoryEntry.type`, `HookHistoryEntry.userId`, `HookHistoryEntry.time`, `HookHistoryEntry.changedFields`, `HookHistoryEntry.note`, `SealedHook.hook`, `SealedHook.jobFullName`, `SealedHook.secretSetAt`, `SealedHook.createdBy`, `SealedHook.createdAt`, `SealedHook.lastEditedBy`, `SealedHook.lastEditedAt`, `SealedHook.nextSeq`, `SealedHook.history`, `SealedHook.orphanedSince`; include the hook state (`ACTIVE`, `DISABLED`, `SECRET_PENDING`, `ORPHANED`) derived as in "Hook state" of data-model.md and the history cap stated there (depends on T007)
- [X] T009 [P] Create `MAIN/WebhookGlobalConfiguration.java` (`GlobalConfiguration`, `@Symbol("webhooks")`, R18) with the fields, defaults and ranges of data-model.md → `WebhookGlobalConfiguration.enabled`, `WebhookGlobalConfiguration.deliveryWorkers`, `WebhookGlobalConfiguration.historySize`, `WebhookGlobalConfiguration.callbackTimeoutSeconds`, `WebhookGlobalConfiguration.approvedCallbackDestinations`; setters reject out-of-range values; `@POST` form-validation methods that check Overall/Administer; view `RES/WebhookGlobalConfiguration/config.jelly` (section **Webhooks**); static `isFeatureEnabled()` used by every entry point (FR-048, FR-049)
- [X] T010 Create `MAIN/WebhookStore.java`: files under `$JENKINS_HOME/webhooks/<hookId>/hook.xml` per "Storage layout" of data-model.md; the hook ID is validated against data-model.md → `Webhook.id` before any path is formed; in-memory index hook ID → `SealedHook` and job full name → hooks, loaded at start-up; atomic write through `XmlFile`; delete of the whole hook directory; package-private mutators so that only `WebhookManager` writes (R3, R4, R8) (depends on T008)
- [X] T011 Create `MAIN/WebhookManager.java` with operations `create`, `edit`, `delete`, `enable`, `disable`, `regenerateSecret` (R3, R4, R5): each checks Item/Configure on the hook's job for the acting user itself (FR-006); enforces every rule of data-model.md → `Webhook.id` (generated by `SecureRandom`, never taken from the caller), `Webhook.name`, `Webhook.preset`, `Webhook.secret` (generated, or supplied for GitLab only, FR-005), `Webhook.ownerId` (creator on create; never changed by `edit`, FR-012), `Webhook.events`, `Webhook.refPattern` (via `RefGlob`), `Webhook.mappings` with `ParameterMapping.parameter`/`ParameterMapping.path` (via `PayloadPath`), `Webhook.allowedUrlParameters`, `Webhook.callbackUrl`, and the per-job hook limit (FR-001); **until T056, refuses any non-empty `Webhook.alsoStart`**; appends `HookHistoryEntry` records (changed field names only, never values) and sets `SealedHook.secretSetAt`, `SealedHook.createdBy`/`createdAt`, `SealedHook.lastEditedBy`/`lastEditedAt` (FR-007); serialises changes per job; after writing the sealed record updates the job's `WebhookJobProperty` and saves the job; returns the plain secret only as the return value of `create`/`regenerateSecret`; validation failures are typed so that callers can map them to `400`/exit codes (depends on T004, T005, T009, T010)
- [X] T012 Create `MAIN/WebhookJobProperty.java` (`JobProperty<Job<?, ?>>`, one field `hooks`, no `config.jelly`, `reconfigure` returns `this`, R16) with the safe interim import rule of plan.md "Design notes": in `setOwner(job)` under `Items.currentlyUpdatingByXml()` the incoming hook list is discarded and replaced by the sealed records bound to this job (hooks with unknown or foreign IDs are dropped; the sealed records are not changed); reconciliation replaces this rule in T059 (depends on T011)
- [X] T013 Create `MAIN/WebhookItemListener.java` (`ItemListener`, R19) — basic lifecycle only: `onDeleted` deletes the job's hooks through `WebhookManager`/`WebhookStore` (FR-041); `onLocationChanged` updates `SealedHook.jobFullName` (hook IDs, URLs and history unchanged, FR-003); `onUpdated`/`onCreated`/`onCopied`/`onLoaded` re-save the job when its property differs from the sealed records; `onLoaded` sets `SealedHook.orphanedSince` for records whose job cannot be found and clears it when the job is back (depends on T012)
- [X] T014 [P] Write `IT/WebhookManagerTest.java`: create/edit/delete/enable/disable/regenerate with and without Item/Configure; every field rule of T011 (one refusal per rule); 21st hook refused; duplicate name refused; non-empty also-start refused (interim rule); owner unchanged by edit; history entries with field names and no values; `SealedHook` survives a restart; hook follows a job rename/move with the same ID; hook directory removed when the hook or the job is deleted; the plain secret appears in no log record
- [X] T015 [P] Write `IT/WebhookJobPropertyInterimTest.java`: hooks appear in `GET job/x/config.xml` with an encrypted `<secret>`; `POST config.xml`, `update-job`, `createItem` with XML and job copy cannot add, change (owner, secret, also-start, any field) or remove a hook — sealed records and, after the operation, the property are unchanged, and a copied or created job has no hooks; saving the job configuration form keeps the hooks

**Checkpoint**: Hooks can be created and maintained through `WebhookManager`, are mirrored into `config.xml`, and nothing can change them from outside.

---

## Phase 3: User Story 1 - Connect a provider and build on push (Priority: P1) 🎯 MVP

**Goal**: A job owner adds a hook on the job's **Webhooks** page, sees URL and secret once, and an authenticated delivery starts a build of the job on the owner's authority; anything without proof of the secret starts nothing.

**Independent Test**: Create a GitHub-preset hook, send a correctly signed `push` to the hook URL → `202` and a build with a "Started by webhook" cause; send the same body with a wrong or missing signature → `403` and no build (quickstart.md, scenario 1).

Interim rules for this phase (lifted by later phases): the receiver stores **no** headers and **no** query string (T034 adds redacted capture); event and ref filters are not applied and no parameters are passed (Phase 5); delivery IDs are not checked for duplicates (Phase 6); deliveries that started a build stay open (T036 closes them).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T016 [P] [US1] Write `UNIT/SignatureVerifierTest.java`: per preset the header and form of contracts/receiver.md; upper- and lower-case hex accepted; missing prefix, non-hex, wrong length, wrong value, empty secret and *secret pending* all fail; GitLab token of different length fails; no code path compares anything from a query string (R7)
- [X] T017 [P] [US1] Write `IT/WebhookReceiverTest.java` against contracts/receiver.md: `202` with `{"delivery":"<id>"}` for JSON and for form-encoded `payload=` bodies (signature over the raw bytes); `403` constant body for missing/wrong proof on enabled, disabled and secret-pending hooks, each leaving one `RejectedRecord` and no delivery; `404` for unknown and malformed IDs and with the feature switched off, nothing recorded; `405` with `Allow: POST`; `413` by `Content-Length` and by streamed size, nothing stored; disabled hook → `202`, delivery `disabled`, no build; no crumb needed; a valid Jenkins API token on the request without proof of the secret still gets `403`; response headers of the contract; sender-supplied delivery ID outside the allowed format is replaced by a generated one and no file or directory name contains sender input (FR-019–FR-025)
- [X] T018 [P] [US1] Write `IT/WebhookTriggerTest.java`: authenticated delivery starts one build whose `WebhookCause` names hook, delivery ID, source address and owner; `WebhookCause` is not a `Cause.UserIdCause` and no `QueueItemAuthenticator` from `jenkins.webhook` is registered (FR-017, R11); owner without Item/Build, owner without Item/Read, deleted owner and unknown owner ID each → `failed` with "hook owner may not build this job"; disabled or non-buildable job → `failed` with reason; the owner is read from the sealed record even if the job's `config.xml` on disk names someone else (FR-011); a delivery waiting when the hook is deleted starts nothing; a slow delivery does not block others and a full backlog answers `503` with `Retry-After` (FR-053)
- [X] T019 [P] [US1] Write `IT/WebhookJobActionTest.java`: **Webhooks** link on freestyle and other `Job` types for Item/Read, absent when the feature is off; hook list shows name, preset, state, owner, URL; add with GitHub preset shows URL and secret exactly once with `Cache-Control: no-store`, and no later page, reload or session contains the secret (FR-004); GitLab hook with own secret accepted, a too-short one refused (FR-005); `carol` (Item/Read only) cannot create, edit, enable/disable, delete or regenerate (`403`); `GET` on state-changing URLs → `405`; hook of another job → `404`; regenerate shows a new secret once and the old one then gets `403`; owner shown at the top of the hook page (FR-009); history entries visible (FR-007)

### Implementation for User Story 1

- [X] T020 [P] [US1] Create `MAIN/SignatureVerifier.java` per R7: HMAC-SHA256 over the raw body for GitHub, Bitbucket Cloud and Generic, SHA-256-then-`MessageDigest.isEqual` for the GitLab token, same work for enabled, disabled and secret-pending hooks (random key when data-model.md → `Webhook.secret` is null); returns a fixed reason from data-model.md → `RejectedRecord.reason`
- [X] T021 [P] [US1] Create `MAIN/Delivery.java`, `MAIN/TargetRecord.java`, `MAIN/CallbackOutcome.java` and `MAIN/RejectedRecord.java` as XStream-persisted records with the fields of data-model.md → `Delivery.seq`, `Delivery.id`, `Delivery.hookId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.event`, `Delivery.headers`, `Delivery.query`, `Delivery.contentType`, `Delivery.bodySize`, `Delivery.state`, `Delivery.outcome`, `Delivery.reason`, `Delivery.parameters`, `Delivery.notes`, `Delivery.targets`, `Delivery.callback`, `Delivery.redeliveryOf`, `Delivery.redeliveredBy`, `Delivery.ownerAtProcessing`; `TargetRecord.job`, `TargetRecord.phase`, `TargetRecord.queueId`, `TargetRecord.buildNumber`, `TargetRecord.result`, `TargetRecord.skipReason`; `CallbackOutcome.destination`, `CallbackOutcome.source`, `CallbackOutcome.status`, `CallbackOutcome.httpStatus`, `CallbackOutcome.latencyMs`, `CallbackOutcome.attempts`, `CallbackOutcome.responseExcerpt`, `CallbackOutcome.failure`; `RejectedRecord.time`, `RejectedRecord.sourceAddress`, `RejectedRecord.claimedEvent`, `RejectedRecord.reason`; include the nested `HeaderRecord`, `QueryRecord` and `DerivedParameter` types and the state transitions of "Delivery state transitions"
- [X] T022 [P] [US1] Create `MAIN/WebhookCause.java` (extends `hudson.model.Cause` directly, fields and short description per "WebhookCause (on builds)" in data-model.md; exported getters are the feature's only public API) and `RES/WebhookCause/description.jelly`
- [X] T023 [US1] Create `MAIN/DeliveryStore.java` per R8 and "Storage layout" of data-model.md: allocate data-model.md → `Delivery.seq` from `SealedHook.nextSeq` through `WebhookManager`; write `deliveries/<seq>.body` and `deliveries/<seq>.xml` and the `open/<seq>` marker and force them to disk before returning; update a delivery; remove the marker exactly when data-model.md → `Delivery.state` becomes `CLOSED`; rejected ring in `rejected.xml` with the bound of "RejectedRecord" in data-model.md, held in memory and flushed at most every few seconds; a write failure is reported to the caller, never swallowed (depends on T021)
- [X] T024 [US1] Create `MAIN/DeliveryProcessor.java` — minimal version per R11: load the delivery and the hook's sealed record; hook gone → `failed`; set data-model.md → `Delivery.event` for Generic hooks (FR-023); set `Delivery.ownerAtProcessing`; resolve the owner (`anonymous` → `Jenkins.ANONYMOUS2`, else `User.getById(id, false)` and `impersonate2()`); resolve the hook's job as `ACL.SYSTEM2`; require Item/Read and Item/Build for the owner on the job; write `TargetRecord.phase` `STARTING` before and `TargetRecord.queueId` after `ParameterizedJobMixIn.scheduleBuild2(job, -1, new CauseAction(new WebhookCause(…)))`; record outcome and reason (`triggered`, or `failed` with the fixed reasons of data-model.md → `TargetRecord.skipReason`); nothing runs under `ACL.as(owner)` (FR-010, FR-011, FR-017) (depends on T022, T023)
- [X] T025 [US1] Create `MAIN/WebhookDispatcher.java` per R10: queue bounded as in FR-053, fixed worker pool sized by data-model.md → `WebhookGlobalConfiguration.deliveryWorkers`, `offer` that reports "full" to the receiver, each delivery handled by `DeliveryProcessor` inside a catch of `Throwable` that records `failed`; workers take nothing while the feature is switched off (depends on T024)
- [X] T026 [US1] Create `MAIN/WebhookRootAction.java` (`@Extension`, `UnprotectedRootAction`, URL name `webhook`) with its `CrumbExclusion`, implementing steps 1–8 and 10 of R6 in that order and the responses of contracts/receiver.md: raw body read from `getInputStream()` through a stream bounded at the size limit before anything calls `getParameter*`; request identity ignored; data-model.md → `Delivery.id` taken from the preset's header only when it has the allowed format, else generated; `Delivery.event` from the preset's event header and `RejectedRecord.claimedEvent` cut as defined; `Delivery.sourceAddress` from `getRemoteAddr()`; `Delivery.headers` and `Delivery.query` left empty (interim rule); `202` only after `DeliveryStore` has stored the delivery; a store failure or full backlog → `503` (depends on T020, T023, T025)
- [X] T027 [US1] Create `MAIN/WebhookJobAction.java` with a `TransientActionFactory<Job>` (R16; nothing contributed when the feature is off; visible with Item/Read) and views `RES/WebhookJobAction/index.jelly`, `new.jelly`, `created.jelly` (+ `.properties`): hook list, add form (name, preset, events as multi-select per preset or free text for Generic, own secret for GitLab), `@RequirePOST` `create` that checks Item/Configure, calls `WebhookManager.create` and renders URL and secret directly in the POST response with `l:copyButton` and `Cache-Control: no-store` — never via session, redirect or flash (R5); routing `hook/<id>/` to `WebhookPage` with `404` for hooks of other jobs (contracts/job-webhooks.md)
- [X] T028 [US1] Create `MAIN/WebhookPage.java` (per-request, per-viewer model of one hook, no secret property) and views `RES/WebhookPage/index.jelly`, `configure.jelly`, `secret.jelly`: owner at the top, configuration, state, secret-pending warning, history; `@RequirePOST` `configSubmit`, `enable`, `disable`, `doDelete`, `regenerateSecret`, each checking Item/Configure itself and delegating to `WebhookManager`; refusals mapped to `403`/`404`/`400` per contracts/job-webhooks.md (depends on T027)
- [X] T029 [US1] Add the strings used by T020–T028 (outcome reasons, refusal messages, cause description, page texts) to `RES/Messages.properties` and make T016–T019 pass with `mvn -pl core test -Dtest='jenkins.webhook.**.*Test'` and `mvn -pl test test -Dtest='jenkins.webhook.**.*Test'`

**Checkpoint**: A signed delivery builds the job; unsigned ones are refused. Story 1 is demonstrable on its own.

---

## Phase 4: User Story 2 - See what arrived and why it did or did not build (Priority: P1)

**Goal**: The job's **Deliveries** tab shows every delivery with outcome, reason and build links, expandable to the redacted request, and the history survives restarts.

**Independent Test**: Produce `triggered`, `disabled`, `rejected` and `failed` deliveries, then as `carol` (Item/Read only) see each with time, source, event, ID, outcome, reason and build link, and an expanded view with the payload but no credential (quickstart.md, scenario 2). `filtered` and `duplicate` rows are covered by the tests of Phases 5 and 6.

### Tests for User Story 2 ⚠️

- [X] T030 [P] [US2] Write `UNIT/RequestRedactorTest.java`: every header named in FR-038 and every name pattern of R14 is stored without its value for every preset; `X-Event-Key` is kept; query names containing `token`, `secret`, `password`, `key`, `signature` are redacted case-insensitively; limits of data-model.md → `Delivery.headers` applied; first occurrence of a repeated query parameter kept
- [X] T031 [P] [US2] Write `IT/DeliveriesPageTest.java`: as `carol`, the **Deliveries** tab lists newest first, 50 per page, with the columns of contracts/job-webhooks.md and the `?hook=<id>` filter; the detail page shows headers, query and body as received with redacted values marked "redacted"; a GitLab delivery shows the token nowhere in list, detail or stored files (SC-007); body, header, event and delivery ID containing `<script>`/markup are rendered as inert text and never as links (FR-040); a target job the viewer cannot read is not named and is counted as "not shown" (FR-018); rejected records show only time, address, claimed event and reason; the build link carries the build number and result once the build has finished
- [X] T032 [P] [US2] Write `IT/DeliveryPersistenceTest.java` with the repository's restart-capable Jenkins test fixture: history identical after a restart (FR-041); a delivery accepted but not yet processed before the restart is processed exactly once after it, including when the restart falls between "starting" and the recorded queue ID (SC-011, R10); retention keeps data-model.md → `WebhookGlobalConfiguration.historySize` closed deliveries per hook and never deletes an open one; a flood of unauthenticated requests leaves at most the bounded rejected ring, evicts no delivery and writes no file per request (FR-025)

### Implementation for User Story 2

- [X] T033 [P] [US2] Create `MAIN/RequestRedactor.java` per R14: builds data-model.md → `Delivery.headers` and `Delivery.query` from the request with redaction applied before anything is stored; redacts user-info and credential-like query values for data-model.md → `CallbackOutcome.destination`
- [X] T034 [US2] Edit `MAIN/WebhookRootAction.java`: capture headers and the parsed query string through `RequestRedactor` when storing a delivery (lifts the interim rule of T026); hand the unredacted values of allowed-looking query parameters to the dispatcher in memory only, never to disk (R14) (depends on T033)
- [X] T035 [US2] Edit `MAIN/DeliveryStore.java`: lazy per-hook in-memory index (seq, delivery ID, time, outcome) built from the directory; paged newest-first listing and lookup by seq and by delivery ID; retention after each accepted delivery per R8 (closed deliveries only, rejected records not counted)
- [X] T036 [P] [US2] Create `MAIN/BuildTracker.java` — tracking part of R15: a `QueueListener` and a `RunListener` that match queue items and runs to open deliveries by job full name and queue ID through an in-memory index (never through `WebhookCause`), fill data-model.md → `TargetRecord.buildNumber`, `TargetRecord.result` and `TargetRecord.phase` (cancelled item → `NOT_BUILT`; deleted run → last known result or `ABORTED`), and close the delivery when every target is `DONE` or `SKIPPED`
- [X] T037 [US2] Edit `MAIN/WebhookDispatcher.java` and `MAIN/BuildTracker.java`: start-up recovery per R10 — re-enqueue deliveries listed in `open/` that are `ACCEPTED`/`PROCESSING` (counted against the backlog bound), adopt or schedule targets left in `STARTING` (looked up in the queue and in newer builds by `WebhookCause` hook ID and delivery seq — the only use of the cause), rebuild the tracker index for `AWAITING_BUILDS` deliveries and close those whose builds finished while the controller was down (depends on T035, T036)
- [X] T038 [US2] Create `MAIN/DeliveryPage.java`: per-request, per-viewer model of one delivery and of a list row — targets and skipped jobs only for jobs the viewer holds Item/Read on, the rest as a count (FR-018); masked parameter values absent (FR-039); redacted values null; no property yields a secret (depends on T035)
- [X] T039 [US2] Edit `MAIN/WebhookJobAction.java` and `MAIN/WebhookPage.java` and create `RES/WebhookJobAction/deliveries.jelly` and `RES/DeliveryPage/index.jelly`: **Webhooks**/**Deliveries** tabs with `l:tabBar`, the list and its rejected section, pagination, hook filter, routing `hook/<id>/delivery/<seq>/` (Item/Read; `404` for unknown or foreign deliveries), detail view with headers, query, body, derived parameters, notes, targets (depends on T038)
- [X] T040 [US2] Add the strings of T033–T039 to `RES/Messages.properties` and make T030–T032 pass

**Checkpoint**: Stories 1 and 2 work together: a read-only user can explain every delivery; history and pending deliveries survive restarts.

---

## Phase 5: User Story 3 - Build exactly what the event describes (Priority: P2)

**Goal**: Hooks react only to selected events and matching refs, pass mapped payload fields as build parameters, and accept URL parameters only when the hook allows them.

**Independent Test**: Configure an event list, a ref pattern, two mappings and one allowed URL parameter; send matching and non-matching deliveries and check which build and with which values (quickstart.md, scenario 3).

### Tests for User Story 3 ⚠️

- [X] T041 [P] [US3] Write `UNIT/PayloadDocumentTest.java` **before T044** (R13, open item 3) — characterisation: a string that looks like JSON stays a string; `"null"` stays a string; JSON `null` and missing paths give no value; duplicate keys; deep nesting; large numbers and booleans keep their JSON text; objects/arrays come back as compact JSON; invalid JSON is reported, not guessed; form-encoded `payload=` is decoded from raw bytes; plus path evaluation for `.name`, `[n]`, `['name']`
- [X] T042 [P] [US3] Write `IT/DeliveryFilterAndParameterTest.java`: all seven acceptance scenarios of story 3; ref extraction per preset (FR-027) including a missing ref → `filtered`; Generic event from the body with default `trigger`; undefined parameters dropped and nothing else about the build altered (FR-030); a value invalid for a choice parameter and unsupported definition types fall back to the default with a note; truncation on a character boundary with the `truncated` flag; allowed URL parameter overrides the body value, first occurrence of a repeated one wins, others are listed as ignored; a value mapped to a password parameter is masked in list, detail and stored file (FR-039); a mapping to `callback_url` never becomes a build parameter; authenticated non-JSON body → `failed` with reason
- [X] T043 [P] [US3] Extend `IT/WebhookJobActionTest.java` with form cases: ref pattern, mapping rows (preset defaults pre-filled, editable) and allowed URL parameters are saved, validated (`doCheck*` are `@POST` and check Item/Configure) and recorded as changed field names in an `edited` entry

### Implementation for User Story 3

- [X] T044 [US3] Create `MAIN/PayloadDocument.java` (json-lib behind a small wrapper; if T041 shows json-lib deviating, give the wrapper a minimal strict reader of its own, R13) and add evaluation to `MAIN/PayloadPath.java` with the result forms of R13
- [X] T045 [US3] Edit `MAIN/DeliveryProcessor.java`: parse the body in the worker; event filter against data-model.md → `Webhook.events` (FR-026); ref filter with `RefGlob` against the preset's ref path and data-model.md → `Webhook.refPattern` (FR-027); reasons that quote event, ref and pattern as inert text (depends on T044)
- [X] T046 [US3] Edit `MAIN/DeliveryProcessor.java`: derive values from data-model.md → `Webhook.mappings`, truncate per FR-028, apply URL parameters named in `Webhook.allowedUrlParameters` over them (FR-029), mark `QueryRecord` entries `used`/`ignored` and add notes; for the started job keep only names in its `ParametersDefinitionProperty`, convert with `SimpleParameterDefinition.createValue(String)` and `isValid`, pass a `ParametersAction`; store data-model.md → `Delivery.parameters` with `masked` and no value for sensitive definitions; keep `callback_url` out of build parameters; a redacted allowed URL parameter reaches the build from the in-memory value only and is noted as unavailable when processing resumes after a restart (R13, R14) (depends on T045)
- [X] T047 [US3] Edit `RES/WebhookJobAction/new.jelly`, `RES/WebhookPage/configure.jelly`, `RES/WebhookPage/index.jelly`, `MAIN/WebhookJobAction.java` and `MAIN/WebhookPage.java`: fields and `doCheck*` methods for ref pattern, mapping rows and allowed URL parameters; preset defaults filled in on creation; add strings to `RES/Messages.properties`; make T041–T043 pass

**Checkpoint**: Filtering and parameters work for single-job hooks.

---

## Phase 6: User Story 4 - Provider retries never start the same builds twice (Priority: P2)

**Goal**: A delivery ID accepted once for a hook is never processed again, including when two copies arrive at the same moment.

**Independent Test**: Send the same authenticated delivery ID twice, back-to-back and concurrently → one set of builds, one `duplicate` record (quickstart.md, scenario 4).

### Tests for User Story 4 ⚠️

- [X] T048 [P] [US4] Write `UNIT/DedupIndexTest.java`: `claim` is atomic under many concurrent callers (exactly one winner); claims are reloaded from the day files; files older than the window of FR-031 are dropped and newer ones kept; `release` makes an ID claimable again; the files contain hashes, not IDs; file names derive only from the date
- [X] T049 [P] [US4] Write `IT/DuplicateDeliveryTest.java`: the four acceptance scenarios of story 4; concurrent copies repeated many times always give exactly one build (SC-005); a `rejected` request and a delivery to a disabled hook do not claim the ID; the same ID on two different hooks is independent; a duplicate is still detected after the original left the visible history and after a restart; a failed durable write releases the claim and answers `503`; the `duplicate` delivery stores its redacted request and is closed at once

### Implementation for User Story 4

- [X] T050 [US4] Create `MAIN/DedupIndex.java` per R9 and "Dedup index" of data-model.md: per-hook concurrent map of truncated SHA-256 → day, `claim`/`release`, append to `dedup/<yyyy-MM-dd>.log`, reload at start-up, a daily `AsyncPeriodicWork` that drops expired day files, removal with the hook
- [X] T051 [US4] Edit `MAIN/WebhookRootAction.java`: step 9 of R6 — after authentication, the disabled check and the backlog check, claim the ID; loser → store a `duplicate` delivery (`CLOSED`) and answer `202`; release the claim when storing fails; add the reason string to `RES/Messages.properties`; make T048–T049 pass (depends on T050)

**Checkpoint**: Retries and concurrent copies start one set of builds.

---

## Phase 7: User Story 5 - One event starts several jobs, maintained by a team (Priority: P2)

**Goal**: **Also start** fan-out, shared editing and **Take ownership**, with no channel — form, REST, `config.xml` import, `createItem`, copy — able to assign ownership to someone else or to extend a hook beyond the editor's own reach. This phase replaces the interim import rule with full reconciliation and must be complete before the feature ships.

**Independent Test**: With `alice` and `bob` as in quickstart.md scenario 5, create a hook as one, edit it as the other, and check which also-start entries can be saved and which jobs start.

### Tests for User Story 5 ⚠️

- [X] T052 [P] [US5] Write `IT/AlsoStartTest.java`: acceptance scenarios 1, 2, 4 and 5 of story 5; each started job receives only the parameters it defines (FR-016); an also-start job's own hooks record no delivery; a job the owner may not build is skipped with its reason while the others start; all targets skipped → `failed`; deleting, renaming or moving an also-start job marks the entry stale, it is never started — also not when a new job takes the old name — and re-saving by an editor who may build it clears the flag; limits and rules of data-model.md → `Webhook.alsoStart` (count, duplicates, own job)
- [X] T053 [P] [US5] Write `IT/HookOwnershipChannelsTest.java` — negative tests for FR-013 and FR-015 through **every** channel (UI form, `configSubmit`/`create` with JSON `Accept`, `POST job/x/config.xml`, CLI `update-job`, `createItem` with XML, CLI `create-job`, UI copy, CLI `copy-job`): `bob` cannot save a hook containing a job he may not build (message identical for a missing job and a forbidden one, FR-015), cannot make `alice` or the administrator owner, cannot create a hook owned by someone else; after each refused attempt every hook of the job is unchanged; enable/disable and delete stay possible for `bob`; **Take ownership** makes only the acting user owner and writes an `ownership taken` entry; an administrator may name an existing user as owner by import but not a non-existent one
- [X] T054 [P] [US5] Write `IT/WebhookReconcilerTest.java` — one test per row of contracts/config-xml.md "Import rules" and R3a: unchanged hook kept without checks; changed hook validated as an edit by the importer with an `edited` entry; foreign `<ownerId>` ignored; changed `<secret>` accepted only for GitLab with the minimum length, else refused; unknown ID created with the importer as owner, malformed ID refused, unusable secret → *secret pending*; copy → new ID, *secret pending*, copier as owner, entries the copier may not build removed and noted, the source hook untouched and the old secret refused at the new URL (FR-014); ID of another job with different content refused; hook missing from the XML deleted with its history; more than 20 hooks refused; a refused import leaves every hook as it was; hooks staged by an import that then fails stay inert and are discarded; history cannot be altered by import (FR-007); hooks adopted at load time as a system operation only when owner, ID and secret are well-formed (R3)
- [X] T055 [P] [US5] Write `IT/AlsoStartVisibilityTest.java` for FR-018: hook page, edit form and delivery views name also-start jobs, builds and skipped jobs only to viewers with Item/Read on them and show "*n* entries not shown" otherwise; `GET config.xml` writes `hidden:<token>` for such entries **also for readers holding Item/Configure**; re-importing that XML unchanged is accepted and keeps the entries; an unknown `hidden:` token is refused; `bob` cannot save an edit while hidden entries remain; `doCheck`/auto-completion for the field answer from the caller's own visibility only; tokens differ between hooks for the same job name

### Implementation for User Story 5

- [X] T056 [US5] Edit `MAIN/WebhookManager.java`: replace the interim refusal of T011 by `validateAlsoStart(actor)` — the acting user must resolve every entry and hold Item/Build on it, evaluated as themselves; one fixed refusal sentence listing the entries as typed (FR-015, R12); rules of data-model.md → `Webhook.alsoStart` and `AlsoStartEntry.job`; applies to `create` and `edit`, not to enable/disable/delete; add `takeOwnership` (Item/Configure; data-model.md → `Webhook.ownerId` becomes the acting user; `OWNERSHIP_TAKEN` entry with the previous owner in `HookHistoryEntry.note`, FR-012); add `markStale(jobFullName)` setting data-model.md → `AlsoStartEntry.stale`
- [X] T057 [US5] Edit `MAIN/DeliveryProcessor.java`: build the target list from the hook's job plus data-model.md → `Webhook.alsoStart`; per target repeat the owner checks of T024 independently, skip stale, missing and non-buildable entries with a reason, filter parameters per target job, schedule each with the same `WebhookCause`; `triggered` when at least one build was scheduled (skipped jobs listed), otherwise `failed`; builds started here never create deliveries for the target jobs' hooks (FR-010, FR-016) (depends on T056)
- [X] T058 [US5] Create `MAIN/WebhookReconciler.java` implementing the table of R3a / contracts/config-xml.md as a pure decision step: input = incoming hook list, sealed records, the job, the importing `Authentication`, and whether the operation is an XML update or a load; output = refusal (with message) or a staged plan of creates, edits, deletes and copies; includes the `hidden:<token>` scheme of R12 (truncated HMAC of hook ID and job name under an `HMACConfidentialKey`) with resolution against the sealed record before comparison; uses the same validation code as `WebhookManager` (field rules of T011, `validateAlsoStart`, data-model.md → `Webhook.secret` and `Webhook.ownerId` rules) (depends on T056)
- [X] T059 [US5] Edit `MAIN/WebhookJobProperty.java`: replace the interim rule of T012 — in `setOwner(job)` under `Items.currentlyUpdatingByXml()` run `WebhookReconciler` as `Jenkins.getAuthentication2()`; on refusal restore the property from the sealed records and throw `hudson.model.Failure`; otherwise stage the plan (staged hooks are inert: no sealed record yet, URL answers `404`) (depends on T058)
- [X] T060 [US5] Edit `MAIN/WebhookItemListener.java` and `MAIN/WebhookManager.java`: commit staged plans to sealed records in `onUpdated`/`onCreated`/`onCopied` with the audit entries of R3a (`HookHistoryEntry.note` "created by copy" where applicable) and discard plans whose operation did not complete; `onDeleted`/`onLocationChanged` call `markStale` for also-start references to the old name; `onLoaded` outside an XML update adopts hooks without a sealed record as a system operation under the conditions of R3 and rewrites properties that differ from sealed records (depends on T059)
- [X] T061 [US5] Edit `core/src/main/java/hudson/model/AbstractItem.java`: in `writeConfigDotXml` add a per-reader redaction step that also runs for readers with Item/Configure (R12, plan.md "Complexity Tracking"), restricted to internal use and leaving `ExtendedReadRedaction` behaviour unchanged; implement it for webhooks in `MAIN/WebhookReconciler.java` so that also-start names the reader may not read are written as `hidden:<token>`
- [X] T062 [US5] Edit `MAIN/WebhookPage.java`, `MAIN/WebhookJobAction.java`, `MAIN/DeliveryPage.java`, `RES/WebhookJobAction/new.jelly`, `RES/WebhookPage/configure.jelly` and `RES/WebhookPage/index.jelly`: **Also start** field with `@POST` `doCheck`/auto-completion limited to the caller's own visibility; entries filtered by the viewer's Item/Read with a count of the rest; stale entries flagged to those who can see them; `@RequirePOST` `takeOwnership` button for Item/Configure; add strings to `RES/Messages.properties`; make T052–T055 pass and re-run `IT/WebhookJobPropertyInterimTest.java`, updating its expectations from "ignored" to the reconciliation rules

**Checkpoint**: Fan-out works; hooks travel with `config.xml` and copies under the reconciliation rules; G3 holds through every channel.

---

## Phase 8: User Story 6 - Redeliver after a fix (Priority: P3)

**Goal**: A user with Item/Build re-runs a stored delivery as a new delivery under the hook's current configuration.

**Independent Test**: Redeliver a stored delivery as `alice` and as `carol`; check the new record, builds and refusals (quickstart.md, scenario 6).

### Tests for User Story 6 ⚠️

- [X] T063 [P] [US6] Write `IT/RedeliveryTest.java`: the five acceptance scenarios of story 6; new ID `<root id>-r<n>` also when redelivering a redelivery, with data-model.md → `Delivery.redeliveryOf` pointing to the root and `Delivery.redeliveredBy` set; current configuration and current owner used; no secret check and no duplicate check; a job is started only if both the owner and the redelivering user may build it, otherwise skipped with "redelivering user may not build this job" (FR-045); `rejected` records and deliveries received before data-model.md → `SealedHook.secretSetAt` → `409` (FR-044); `carol` → `403` on a direct `POST`, no button rendered; `GET` → `405`; request without crumb refused; full backlog → `503`; a redacted allowed URL parameter is not replayed and is noted

### Implementation for User Story 6

- [X] T064 [US6] Edit `MAIN/WebhookManager.java` and `MAIN/DeliveryStore.java`: `redeliver(job, hookId, seq, actor)` — check Item/Build on the hook's job, refuse non-redeliverable deliveries (FR-042, FR-044), store a new `ACCEPTED` delivery that reuses the original's body, redacted headers/query and source address with the next `-r<n>` ID, enqueue it; expose `redeliverable` for the view model
- [X] T065 [US6] Edit `MAIN/DeliveryProcessor.java`: for deliveries with `Delivery.redeliveredBy`, require Item/Read and Item/Build on each target for the redelivering user in addition to the owner; carry the user into `WebhookCause` (depends on T064)
- [X] T066 [US6] Edit `MAIN/DeliveryPage.java`, `RES/WebhookJobAction/deliveries.jelly` and `RES/DeliveryPage/index.jelly`: `@RequirePOST` `redeliver` at `hook/<id>/delivery/<seq>/redeliver` with the status codes of contracts/job-webhooks.md; **Redeliver** rendered as a POST form button only for viewers with Item/Build and only on redeliverable rows; links between a redelivery and its original; add strings to `RES/Messages.properties`; make T063 pass (depends on T065)

**Checkpoint**: Redelivery works and cannot be used to start anything the user could not start themselves.

---

## Phase 9: User Story 7 - Tell the caller what happened (Priority: P3)

**Goal**: When all builds of a delivery have finished, one result message goes to the delivery's or the hook's callback URL — only if the administrator approved the destination.

**Independent Test**: Approve a local test destination, send a delivery with `callback_url`, let the builds finish, check the single callback and its recorded outcome; repeat with a non-approved destination (quickstart.md, scenario 7).

### Tests for User Story 7 ⚠️

- [X] T067 [P] [US7] Write `UNIT/CallbackDestinationsTest.java`: entry syntax of data-model.md → `WebhookGlobalConfiguration.approvedCallbackDestinations`; matching per R15 (scheme, host ignoring case, `*.` sub-domains but not the bare suffix or look-alike hosts, default ports, path prefix at a segment boundary); user-info, other schemes, relative and malformed URIs never match; empty list matches nothing
- [X] T068 [P] [US7] Write `IT/CallbackTest.java` with an embedded HTTP server: the five acceptance scenarios of story 7; body and headers exactly as in contracts/callback.md with no cookie, authorization, secret or signature; exactly one callback per delivery, none for deliveries that started nothing; delivery URL beats hook URL, URL parameter `callback_url` only when allowed; non-approved destination and non-approved redirect hop receive **zero** connections (SC-008), also for `https→http` and for the sixth hop; retries only on 5xx/timeout/connection failure with the recorded attempt count; aborted build, cancelled queue item and deleted run count as complete with the results of the contract; excerpt bound and inert display of the response (FR-036, FR-040); pending callback sent after a restart; hook deleted meanwhile → nothing sent; a slow destination does not delay delivery processing; saving a hook with a non-approved URL succeeds and shows the warning (FR-034); the proxy configuration is used

### Implementation for User Story 7

- [X] T069 [P] [US7] Create `MAIN/CallbackDestinations.java`: parse and validate entries of data-model.md → `WebhookGlobalConfiguration.approvedCallbackDestinations` and decide whether a URI is approved per R15; use it for the setter and form validation in `MAIN/WebhookGlobalConfiguration.java`
- [X] T070 [US7] Edit `MAIN/DeliveryProcessor.java`: resolve the callback URL per FR-033 (mapping target `callback_url`, overridden by an allowed URL parameter `callback_url`, else data-model.md → `Webhook.callbackUrl`) and, when builds were scheduled, record a `CallbackOutcome` with `CallbackOutcome.status` `PENDING`, `CallbackOutcome.source` and the redacted `CallbackOutcome.destination`
- [X] T071 [US7] Create `MAIN/CallbackSender.java` per R15 and contracts/callback.md: own executor separate from the delivery workers; destination checked with `CallbackDestinations` before any connection and again for every redirect hop followed by hand (`followRedirects(NEVER)`); client from `ProxyConfiguration.newHttpClientBuilder()`; timeout from data-model.md → `WebhookGlobalConfiguration.callbackTimeoutSeconds`; retry schedule of the contract; reads no more of the response than data-model.md → `CallbackOutcome.responseExcerpt` allows; fills `CallbackOutcome.httpStatus`, `CallbackOutcome.latencyMs`, `CallbackOutcome.attempts`, `CallbackOutcome.failure` and the final `CallbackOutcome.status` (depends on T069)
- [X] T072 [US7] Edit `MAIN/BuildTracker.java` and `MAIN/WebhookDispatcher.java`: when all targets are complete and a callback is pending, move the delivery to `CALLBACK_PENDING`, compute the overall result with `Result.combine`, hand it to `CallbackSender` and close the delivery afterwards; hook deleted → `NOT_SENT`; resume `CALLBACK_PENDING` deliveries at start-up (depends on T070, T071)
- [X] T073 [US7] Edit `RES/WebhookJobAction/new.jelly`, `RES/WebhookPage/configure.jelly`, `RES/WebhookPage/index.jelly`, `RES/WebhookJobAction/deliveries.jelly`, `RES/DeliveryPage/index.jelly`, `MAIN/WebhookPage.java` and `MAIN/DeliveryPage.java`: callback URL field with validation; "callback destination not approved" warning on the hook page; callback outcome column and detail (destination, status, latency, attempts, response excerpt as inert text); add strings to `RES/Messages.properties`; make T067–T068 pass

**Checkpoint**: Callers get one result per delivery, and Jenkins contacts approved destinations only.

---

## Phase 10: User Story 8 - Administer, migrate and automate (Priority: P3)

**Goal**: Administrator settings and observability, **Convert to webhook**, CLI commands and REST reads.

**Independent Test**: Change each setting and observe its effect; convert a job using a remote-trigger token; run each CLI command and API read with and without the needed permission (quickstart.md, scenario 8).

### Tests for User Story 8 ⚠️

- [X] T074 [P] [US8] Write `IT/WebhookCliTest.java` with `CLICommandInvoker` against contracts/cli.md: output formats; exit codes; `list-webhooks` (also `--format json`) never prints a secret; `create-webhook` prints the secret once, has no owner option, omits the secret with `--secret-stdin`, enforces the GitLab minimum and the FR-015 rule for `--also-start` with the indistinguishable message; `carol` is refused for `create-webhook`, `delete-webhook` and `redeliver-webhook`; `redeliver-webhook` follows FR-042–FR-045; a hook ID of another job is "no such webhook"; all commands exit 3 while the feature is off
- [X] T075 [P] [US8] Write `IT/WebhookRestApiTest.java` against contracts/job-webhooks.md: `api/json` and `api/xml` of hooks, `hook/<id>/deliveries/api/json` (paging, `limit` cap, `rejected` section) and `hook/<id>/delivery/<seq>/api/json` for Item/Read; no `secret` property at any depth or `tree=` expression; redacted and masked values are `null`; `alsoStartHidden`/`targetsHidden` counts per caller (FR-018); JSON answers of `create`, `regenerateSecret`, `convert` and `redeliver` with `Accept: application/json`; `404` while the feature is off
- [X] T076 [P] [US8] Write `IT/WebhookAdministrationTest.java`: only Overall/Administer (not Overall/Manage) can read or change the settings; range validation of every field; configuration round-trip; changing the worker count resizes the pool; history size applies to retention; switching the feature off hides links and banner, makes hook URLs answer `404` and stops workers, and switching it on again finds hooks and history intact (FR-049); `manage/webhooks/` and its `api/json` show the values of FR-052 and orphaned hooks to administrators only
- [X] T077 [P] [US8] Write `IT/ConvertToWebhookTest.java`: banner on jobs with "Trigger builds remotely" for Item/Configure only; converting creates a Generic hook owned by the converting user with a new secret shown once and a "created by conversion" history note; the old `build?token=` URL still works and the old token is not accepted as the hook secret; `GET convert` → `405`; job without a token → refused; the Generic hook page shows the example request with `<SECRET>` in place of the secret (FR-050, FR-051)

### Implementation for User Story 8

- [X] T078 [P] [US8] Create `MAIN/cli/ListWebhooksCommand.java` (tab-separated and `--format json` output per contracts/cli.md, filtered per caller like the REST model)
- [X] T079 [P] [US8] Create `MAIN/cli/CreateWebhookCommand.java` (options of contracts/cli.md mapped to `WebhookManager.create` as the calling user; secret printed to stdout only here)
- [X] T080 [P] [US8] Create `MAIN/cli/DeleteWebhookCommand.java` and `MAIN/cli/RedeliverWebhookCommand.java` (delegating to `WebhookManager.delete`/`redeliver`; no permission logic of their own)
- [X] T081 [US8] Add CLI short descriptions and error messages to `RES/Messages.properties` and map `WebhookManager` refusals and the feature switch to the exit codes of contracts/cli.md in a shared helper `MAIN/cli/WebhookCliSupport.java`; make T074 pass (depends on T078–T080)
- [X] T082 [US8] Edit `MAIN/WebhookJobAction.java`, `MAIN/WebhookPage.java` and `MAIN/DeliveryPage.java`: `@ExportedBean`/`@Exported` properties and `getApi()` exactly as in contracts/job-webhooks.md "REST reads", built per request for the calling user; `hook/<id>/deliveries/` list model with `start`/`limit`; JSON answers for `create`, `regenerateSecret`, `convert` and `redeliver` when `Accept: application/json`; make T075 pass
- [X] T083 [P] [US8] Create `MAIN/WebhookStatistics.java` (in-memory rolling counters and latency histograms for the five values of FR-052, R18) and record into it from `MAIN/WebhookRootAction.java`, `MAIN/WebhookDispatcher.java`, `MAIN/DeliveryProcessor.java` and `MAIN/CallbackSender.java`
- [X] T084 [US8] Create `MAIN/WebhookManagementLink.java` and `RES/WebhookManagementLink/index.jelly`: `manage/webhooks/` and its `api/json` for Overall/Administer with the statistics and the list of orphaned hooks (with a `@RequirePOST` remove action) (depends on T083)
- [X] T085 [US8] Edit `MAIN/WebhookGlobalConfiguration.java` and `MAIN/WebhookDispatcher.java` and create `RES/WebhookGlobalConfiguration/help-enabled.html`, `help-deliveryWorkers.html`, `help-historySize.html`, `help-callbackTimeoutSeconds.html`, `help-approvedCallbackDestinations.html`: apply a changed worker count and the feature switch to the running pool without a restart; make T076 pass (depends on T084)
- [X] T086 [US8] Edit `MAIN/WebhookManager.java` and `MAIN/WebhookJobAction.java`, create `RES/WebhookJobAction/convertBanner.jelly`, and edit `core/src/main/resources/hudson/model/Job/index.jelly`, `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and `war/src/main/webapp/help/project-config/triggerRemotely.html`: `convert` (Item/Configure, job has a remote-trigger token; Generic hook, generated secret, converting user as owner, remote trigger untouched), banner included on the job page for Item/Configure while the feature is on, pointers to Webhooks in the remote-trigger text and help (FR-050)
- [X] T087 [US8] Edit `RES/WebhookPage/index.jelly` and `RES/WebhookPage/index.properties`: example `curl`/`openssl` request for Generic hooks with `<SECRET>` as placeholder (FR-051); make T077 pass

**Checkpoint**: All eight stories work independently and together.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature checks that span stories.

- [X] T088 [P] Write `IT/WebhookSecretLeakTest.java` for SC-007: after creating hooks of every preset, regenerating, converting, receiving, redelivering and sending a callback, the plain secrets, received signatures/tokens and credential headers occur in no page of the feature, no `api/json`/`api/xml` output, no CLI output other than the one-time `create-webhook` line, no log record, no file under `$JENKINS_HOME/webhooks/`, and `config.xml` holds the secret only in encrypted form (redacted for Item/ExtendedRead readers)
- [X] T089 [P] Write `IT/WebhookAuthorityTest.java` for SC-004 as one matrix: for every way a build can be started by the feature (delivery, also-start, redelivery, delivery recovered after restart, hook created by import, copy, conversion and CLI) assert that no build starts without proof of the secret and that no job starts which the hook's owner — and for redeliveries the redelivering user — could not start with **Build Now**
- [X] T090 [P] Add help for the hook forms in `RES/WebhookJobAction/help-events.html`, `help-refPattern.html`, `help-mappings.html`, `help-allowedUrlParameters.html`, `help-alsoStart.html`, `help-callbackUrl.html`, including the two statements the spec assigns to documentation: delivery bodies, query strings and source addresses are visible to everyone with Item/Read (anonymous users included where they have it), and duplicate detection is not replay protection, so hook URLs must be served over HTTPS
- [X] T091 Only if a view needs behaviour beyond existing components: add `src/main/js/pages/webhooks/index.js` and `src/main/scss/pages/_webhooks.scss`, register the entry in `webpack.config.js`, and load it from the views with an adjunct — no inline script; run `yarn lint`
- [X] T092 Review every class under `core/src/main/java/jenkins/webhook/` for `@Restricted(NoExternalUse.class)`/`@since TODO`, `@RequirePOST`/`@POST` plus an explicit permission check on every web method, and absence of secrets in `toString`/logging; then run `mvn spotless:apply` and the build's checkstyle and SpotBugs checks for `core` and `test` and fix every finding in `jenkins/webhook`
- [X] T093 Run the load check of quickstart.md ("Load check") against `MAIN/DeliveryStore.java`: 50 signed deliveries per second for five minutes; if the 99th percentile to `202` exceeds 200 ms, implement the group-commit fallback of R8 in `DeliveryStore` (several deliveries per `force()`, `202` still only after the delivery's own data is on disk) and repeat (SC-002, SC-005)
- [X] T094 Run all automated commands and the eight manual scenarios of `specs/001-inbound-webhook-triggers/quickstart.md` on a development instance and fix what does not match the expected results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: after Setup; blocks every story.
- **US1 (Phase 3)**: after Foundational.
- **US2 (Phase 4)**: after US1 (it displays and completes the deliveries US1 stores).
- **US3 (Phase 5)**, **US4 (Phase 6)**, **US5 (Phase 7)**: after US2 for their tests (they assert outcomes through delivery records); independent of each other in behaviour, but US3 and US5 both edit `DeliveryProcessor.java` and the hook forms, and US4 edits `WebhookRootAction.java` — do them in this order unless different people coordinate on those files.
- **US6 (Phase 8)**: after US2; its also-start scenario (acceptance scenario 5) needs US5.
- **US7 (Phase 9)**: after US2 (uses `BuildTracker`); the delivery-supplied `callback_url` needs US3.
- **US8 (Phase 10)**: after US1 for conversion and settings; `redeliver-webhook` needs US6, `--also-start` needs US5, the callback success rate needs US7.
- **Polish (Phase 11)**: after all stories.

### User Story Dependency Graph

```text
Setup ─► Foundational ─► US1 ─► US2 ─┬─► US3 ─────────┬─► US7 ─┐
                                     ├─► US4          │        ├─► US8 ─► Polish
                                     └─► US5 ─► US6 ──┴────────┘
```

### Within Each User Story

- Tests first; they must fail before the implementation tasks start.
- Records/models → stores → processing → endpoints → views.
- The last implementation task of each story makes that story's tests pass.

### Release gate

Phases 3–6 are demonstrable on their own, but the feature MUST NOT ship before Phase 7 is complete: until then the portable copy in `config.xml` is ignored on import (safe, but FR-008 and FR-014 are not met), and T053–T055 are the proof of goal G3. T088 and T089 must pass before release.

### Parallel Opportunities

- Phase 2: T003, T004, T005, T006, T009 together; then T007 → T008 → T010 → T011 → T012 → T013; T014 and T015 together.
- Every story: all test tasks marked [P] together.
- US1: T020, T021, T022 together.
- US2: T033 and T036 together.
- US7: T069 alongside the tests.
- US8: T078, T079, T080, T083 together.
- Polish: T088, T089, T090 together.
- With several developers, after US2: one on US3 → US7, one on US4 then US8's CLI, one on US5 → US6, coordinating edits to `DeliveryProcessor.java`, `WebhookRootAction.java`, the hook form views and `Messages.properties`.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Write UNIT/SignatureVerifierTest.java"            # T016
Task: "Write IT/WebhookReceiverTest.java"                # T017
Task: "Write IT/WebhookTriggerTest.java"                 # T018
Task: "Write IT/WebhookJobActionTest.java"               # T019

# Independent classes of User Story 1 together:
Task: "Create MAIN/SignatureVerifier.java"               # T020
Task: "Create MAIN/Delivery.java, TargetRecord.java, CallbackOutcome.java, RejectedRecord.java"   # T021
Task: "Create MAIN/WebhookCause.java and RES/WebhookCause/description.jelly"                      # T022
```

## Parallel Example: User Story 5

```bash
Task: "Write IT/AlsoStartTest.java"                      # T052
Task: "Write IT/HookOwnershipChannelsTest.java"          # T053
Task: "Write IT/WebhookReconcilerTest.java"              # T054
Task: "Write IT/AlsoStartVisibilityTest.java"            # T055
```

## Parallel Example: User Story 8

```bash
Task: "Create MAIN/cli/ListWebhooksCommand.java"         # T078
Task: "Create MAIN/cli/CreateWebhookCommand.java"        # T079
Task: "Create MAIN/cli/DeleteWebhookCommand.java and RedeliverWebhookCommand.java"   # T080
Task: "Create MAIN/WebhookStatistics.java"               # T083
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 and T016–T019
5. Demo only — not a release (see "Release gate")

### Incremental Delivery

1. Setup + Foundational → hooks exist and are protected
2. US1 → a signed push builds the job (MVP demo)
3. US2 → deliveries are visible, completed and restart-safe (both P1 stories done)
4. US3, US4 → the right build, once
5. US5 → fan-out, team maintenance, import/copy rules (**earliest point at which the feature may ship**)
6. US6, US7, US8 → redelivery, callbacks, CLI/REST/administration/conversion
7. Polish → leak and authority matrices, load check, quickstart

### Parallel Team Strategy

1. Whole team: Setup + Foundational, then US1 and US2 (they share most files).
2. Then split as described under "Parallel Opportunities".

---

## Notes

- [P] = different files and no dependency on an unfinished task. `RES/Messages.properties` is the one shared file: append keys under your class-name prefix.
- Field limits and rules are defined once, in data-model.md; a task that names `Entity.field` implements exactly that definition.
- Verify that tests fail before implementing; commit after each task or logical group.
- Decisions taken while generating these tasks (nobody was available to ask):
  1. **Tests are included**, because plan.md and research.md R20 require them; they are ordered test-first within each story.
  2. **`PayloadPath` and `RefGlob` (syntax part) are foundational**, not US3 as in plan.md's order, because `WebhookManager` has to validate paths and patterns whenever a hook is saved.
  3. **Recording of `rejected` requests is in US1** (its acceptance scenario 3 needs it); showing them is in US2 as planned.
  4. **Build tracking (`BuildTracker`, tracking part) and restart recovery are in US2**, not US7: the Deliveries tab needs build numbers and results, and deliveries must be closed for retention to work. US7 adds only the callback steps.
  5. **Interim safety rules** keep every intermediate state safe: no headers or query stored before `RequestRedactor` exists (T026 → T034); also-start refused before the FR-015 check exists (T011 → T056); `config.xml` imports ignored before reconciliation exists (T012 → T059).
  6. **Hook form fields arrive with their story** (events in US1; ref pattern, mappings and URL parameters in US3; also start in US5; callback URL in US7) so that no phase offers a setting that does nothing.
  7. **The Generic example request (FR-051) is in US8** with the other adoption aids.
- Open items from research.md that a maintainer should confirm; none blocks these tasks: accepting well-formed unused hook IDs from imports (R3a, affects T058); webhook builds executing under the controller's rule for builds without a triggering user (R11, affects T022/T024); the still-unfilled constitution.
- Decisions taken while implementing these tasks (nobody was available to ask):
  1. **Interim rules were not built as separate steps** (T011, T012, T026): the tasks were implemented in one pass, so the code has the final behaviour of T034, T056 and T059 directly.
  2. **T091 was not needed**: every view works with existing components and without script (the add form is one form per preset; lists are entered in text areas), so no JavaScript, SCSS or webpack entry was added and `yarn lint` was not run.
  3. **JSON bodies are read by a small strict reader of the feature's own** (`PayloadDocument`), so that numbers and strings reach parameters exactly as sent and depth and size are bounded.
  4. **Imports**: a document that leaves out the whole webhook property leaves the job's hooks as they are; a refused update of an existing job is followed by a reload of that job from disk; an import naming a job the importing user may not build is refused as a whole. A pipeline `properties` step can drop the portable copy from `config.xml` until the next synchronisation; the sealed record is unaffected.
  5. **Also start**: names the viewer cannot see are shown only as a count (administrators and the hook's owner see them); the edit form has an explicit "remove entries not shown" choice. Taking ownership is allowed even if the list names jobs the new owner may not build; those are skipped at delivery with "hook owner may not build this job".
  6. **Callbacks**: redirects are followed only to approved destinations and are sent as `POST`; any `2xx` counts as sent. Build addresses in the message are absolute only when the Jenkins URL is configured (documented in the field's help). The hook's own callback URL is configuration and is stored as entered in `config.xml`, the sealed record and the edit form (documented in the field's help); on deliveries and in the REST API it is shown redacted.
  7. **Receiver**: missing or wrong proof is answered `403`; a duplicate is answered `202` and recorded as `duplicate`; a delivery whose hook was disabled before a worker reached it ends as `disabled`; a hook whose job is missing answers `202` and the delivery ends `failed`. Paths containing `%2e%2e` are refused by Stapler itself with `500` before the receiver sees them.
  8. **Builds**: webhook builds honour the job's quiet period, and the queue may fold deliveries with identical parameters into one build; each delivery then records that build.
  9. **Orphans and adoption** happen at start-up only (`ItemListener.onLoaded`); deleting a job deletes its hooks.
  10. **REST**: properties are exported with visibility 3 so that a plain `api/json` shows what contracts/job-webhooks.md lists; `manage/webhooks` answers `404` while the feature is off.
  11. **`RefGlob`** is matched without backtracking, so that no pattern can make a delivery expensive.
  12. **T093, storage**: the first measurement (50 deliveries per second, five minutes, one Generic hook) missed the target (99th percentile about 390 ms), so the fallback was built, in this form rather than as a shared journal: the `open/<seq>` marker carries a checksummed copy of metadata and body and is the one forced write before `202`; the two delivery files are written without waiting and are restored from the marker at start-up if they did not reach the disk; a marker that is incomplete belongs to a request that was never answered and is discarded. Of the later changes only the note written before a build is requested and the closing change are forced; the others are worked out again at start-up from the marker, the queue and the builds. Delivery IDs are recorded after the delivery is stored, forced when the delivery is closed, and claimed again from open deliveries at start-up. Per-hook locking no longer covers disk writes. Start-up recovery ignores deliveries accepted since the start. Result of the repeated check on a development instance: 15,000 sent, 15,000 answered `202`, 15,000 `triggered`, no `503`, median 5 ms and 99th percentile 139 ms on `manage/webhooks/` (client side 8 ms / 202 ms); the machine was shared and heavily loaded, so the figures are indicative.
  13. **T094**: the automated commands were run with a JDK 21 and Maven installed outside the repository. The manual scenarios were run against a real instance without a security realm, so everything that needs several users (ownership, visibility of also-start jobs, readers versus configurers) was verified by the integration tests only; signatures were computed with a short script because the machine has no `openssl`.
