---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan's gate "automated tests for every behaviour change" and research R22 require them, and quickstart.md names the test classes: one JenkinsRule integration class per user story, unit tests for the pure logic, `ShareLinkSecurityTest` for SC-005, and Vitest for the frontend scripts. Write each story's tests first and check that they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names its exact file paths

## Path Conventions

Jenkins core monorepo (plan.md "Project Structure"):

- Java: `core/src/main/java/jenkins/share/` (sub-packages `holder`, `holder/model`, `manage`, `delivery`, `cli`)
- Views/translations: `core/src/main/resources/jenkins/share/`
- Frontend: `src/main/js/pages/share/`, `src/main/scss/pages/_share.scss`, entries in `webpack.config.js`, Vitest tests in `src/test/js/`
- Unit tests: `core/src/test/java/jenkins/share/`; integration tests: `test/src/test/java/jenkins/share/`
- Note: plan.md lists `core/src/main/java/hudson/model/Messages.properties`; in this repository that file is `core/src/main/resources/hudson/model/Messages.properties`, which is the path used below.

Conventions for every task: new public API listed in `contracts/java-extension-api.md` carries `@since TODO`; everything else is `@Restricted(NoExternalUse.class)` (R1). The link id is never logged, put in events or telemetry (FR-050).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, message bundle and frontend build wiring

- [ ] T001 Create the package skeleton with `package-info.java` files for `jenkins.share`, `jenkins.share.holder`, `jenkins.share.holder.model`, `jenkins.share.manage`, `jenkins.share.delivery` and `jenkins.share.cli` under core/src/main/java/jenkins/share/ (R1), plus the empty test packages core/src/test/java/jenkins/share/ and test/src/test/java/jenkins/share/
- [ ] T002 [P] Create core/src/main/resources/jenkins/share/Messages.properties with the English base keys used across stories: section display names and one-line holder explanations (FR-004), "This link is no longer available." (FR-017), "This link's downloads have been used. Ask the sender for a new link." (FR-027), the Run-again messages from contracts/holder-endpoints.md, `ShareLinkCause_ShortDescription` ("Started through shared link ''{0}'' (created by {1})"), and "Only supported chat service webhook addresses are accepted."
- [ ] T003 [P] Add webpack entries `pages/share/dialog`, `pages/share/holder` and `pages/share/manage` to webpack.config.js and create the stub modules src/main/js/pages/share/dialog.js, src/main/js/pages/share/holder.js and src/main/js/pages/share/manage.js
- [ ] T004 [P] Create src/main/scss/pages/_share.scss (empty holder-page and dialog blocks) and add `@use "share";` to src/main/scss/pages/_index.scss

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, persisted model, settings, store, validity check and the unauthenticated entry point. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [ ] T005 [P] Unit test core/src/test/java/jenkins/share/ShareLinkModelTest.java: id is 43-char base64url of 32 random bytes and `idHash` is its SHA-256 recomputed on load, `ref` format and uniqueness, `isLive`/`isExpired`/`downloadsExhausted`, and XStream round-trip of `ShareLink` with every embedded type (data-model.md `ShareLink.id`, `ShareLink.idHash`, `ShareLink.ref`)
- [ ] T006 [P] Integration test test/src/test/java/jenkins/share/ShareLinksPermissionTest.java: `ShareLinks.canShare` truth table with `MockAuthorizationStrategy` (explicit `Run.SHARE`, Job/Read with `jobReadImpliesShare` on and off, anonymous always refused), `isEnabled` with system property unset/true/false, and `isSharingAllowed` through job, folder and `SharingPolicy` veto (FR-002, FR-044, FR-049)
- [ ] T007 [P] Integration test test/src/test/java/jenkins/share/ShareLinkStoreTest.java: links persist to `share-links/<ref>.xml`, reload at startup into the id-hash/job/sharer indexes, follow job rename/move, are deleted with their build or job (FR-048), expired/revoked files are removed by the janitor after 30 days, and `ShareLinksConfiguration.enabled` defaults to true on new install and false on upgrade (R17)

### Implementation for the foundation

- [ ] T008 Add `public static final Permission SHARE` (group `Run.PERMISSIONS`, id `Share`, impliedBy `Permission.UPDATE`, scope `PermissionScope.RUN`) to core/src/main/java/hudson/model/Run.java and `Run_SharePermission_Description` to core/src/main/resources/hudson/model/Messages.properties (R5, contracts/java-extension-api.md)
- [ ] T009 [P] Create the `Section` enum in core/src/main/java/jenkins/share/Section.java implementing data-model.md `Section` (`displayName()`, `holderExplanation()`, `isAvailableFor(Run)`, `requiredSharerPermission()` per R18); for now RELATED availability checks only `UpstreamCause` and `AbstractProject.getDownstreamProjects()` (US5 T077 extends it)
- [ ] T010 [P] Create embedded value types core/src/main/java/jenkins/share/CountedDownload.java (data-model.md `CountedDownload.countedAt`, `CountedDownload.fileSize`, `CountedDownload.bytesServed`) and core/src/main/java/jenkins/share/RevocationInfo.java (data-model.md `RevocationInfo.revokedBy`, `RevocationInfo.revokedAt`, `RevocationInfo.reason`)
- [ ] T011 [P] Create core/src/main/java/jenkins/share/RerunState.java (data-model.md `RerunState.lastQueueId`, `RerunState.lastRunExternalizableId`, `RerunState.starts`) with a `pruneStarts(now)` helper that drops entries older than 24 h
- [ ] T012 [P] Create core/src/main/java/jenkins/share/Delivery.java with nested `DeliveryStatus` enum and core/src/main/java/jenkins/share/delivery/ChatService.java enum (data-model.md `Delivery.method`, `Delivery.chatService`, `Delivery.webhookUrl`, `Delivery.emailAddresses`, `Delivery.sendWhenFinished`, `Delivery.status`, `Delivery.attempts`, `Delivery.nextAttemptAt`, `Delivery.lastError`); fields and accessors only, delivery behaviour comes in US7
- [ ] T013 Create core/src/main/java/jenkins/share/ShareLink.java with all persisted fields, `SecureRandom` id generation, `ref` generation, `readResolve` recomputing the transient hash, and the derived methods `isExpired`, `isLive`, `downloadsExhausted`, `maskedUrl` (data-model.md `ShareLink.id`, `ShareLink.idHash`, `ShareLink.ref`, `ShareLink.jobFullName`, `ShareLink.buildNumber`, `ShareLink.label`, `ShareLink.sections`, `ShareLink.editableParameters`, `ShareLink.sharerId`, `ShareLink.createdAt`, `ShareLink.expiresAt`, `ShareLink.keptBuildAtLastCheck`, `ShareLink.downloadLimit`, `ShareLink.downloadsUsed`, `ShareLink.downloads`, `ShareLink.views`, `ShareLink.bytesServed`, `ShareLink.revoked`, `ShareLink.rerun`, `ShareLink.deliveries`, `ShareLink.observedDescendantJobs`, `ShareLink.lastExtendedAt`) (depends on T009–T012)
- [ ] T014 Create `ShareLinksConfiguration extends GlobalConfiguration` in core/src/main/java/jenkins/share/ShareLinksConfiguration.java with getters/setters and validation, plus the new-install vs. upgrade default for `enabled` from R17 (data-model.md `ShareLinksConfiguration.enabled`, `ShareLinksConfiguration.maxLifetimeDays`, `ShareLinksConfiguration.keptBuildMaxLifetimeDays`, `ShareLinksConfiguration.disabledSections`, `ShareLinksConfiguration.additionalWebhookHosts`); the settings form and the lifetime-shortening side effect come in US4
- [ ] T015 [P] Create `ShareLinksSecurityConfiguration` (category `GlobalConfigurationCategory.Security`) in core/src/main/java/jenkins/share/ShareLinksSecurityConfiguration.java with core/src/main/resources/jenkins/share/ShareLinksSecurityConfiguration/config.jelly and help-jobReadImpliesShare.html (data-model.md `ShareLinksSecurityConfiguration.jobReadImpliesShare`; FR-002)
- [ ] T016 [P] Create the `SharingPolicy` extension point in core/src/main/java/jenkins/share/SharingPolicy.java and `ShareLinkItemSettings` with its `ItemListener` (rename/move/delete) in core/src/main/java/jenkins/share/ShareLinkItemSettings.java persisted to `share-links/item-settings.xml` (data-model.md `ShareLinkItemSettings.disallowed`; R11)
- [ ] T017 Create core/src/main/java/jenkins/share/ShareLinks.java: `isEnabled()` (system property `jenkins.share.ShareLinks.enabled` true forces on, false forces off, otherwise config), `canShare(Run)`, `checkCanShare(Run)`, `isSharingAllowed(Item)` walking parents plus `SharingPolicy` vetoes, `linkUrl(ShareLink)` using the resource root URL when `ResourceDomainConfiguration.isResourceDomainConfigured()`, and the test-only `ALLOW_LOOPBACK_WEBHOOKS_FOR_TESTING` flag (R5, R7, R17, R22; depends on T008, T014–T016)
- [ ] T018 [P] Create the audit API core/src/main/java/jenkins/share/ShareLinkListener.java, core/src/main/java/jenkins/share/ShareLinkEvent.java and core/src/main/java/jenkins/share/ShareLinkSettingsEvent.java, plus a package-private `ShareLinkAudit` helper in core/src/main/java/jenkins/share/ShareLinkAudit.java that logs INFO to logger `jenkins.share` in the R20 format and fires listeners, catching listener exceptions (FR-050; events carry `ShareLink.ref`, never `ShareLink.id`, per data-model.md)
- [ ] T019 Create core/src/main/java/jenkins/share/ShareLinkStore.java (`@Extension`): load all `share-links/*.xml` at `InitMilestone.JOB_LOADED`, `ConcurrentHashMap` by id hash with secondary indexes by job and sharer, `lookup(String presentedId)` that returns empty for ids not matching `^[A-Za-z0-9_-]{43}$` without hashing, synchronous `save(link)` with `AtomicFileWriter`, `delete`, an `ItemListener` updating `ShareLink.jobFullName` and `ShareLink.observedDescendantJobs` on rename/move and deleting links on job delete, a `RunListener.onDeleted` deleting links of deleted builds (FR-048), a `ShareLinkJanitor` `PeriodicWork` (hourly, removes revoked/expired links after 30 days), and a once-a-minute flush of `ShareLink.views` (data-model.md; R4)
- [ ] T020 Create core/src/main/java/jenkins/share/ShareLinkValidator.java implementing the R6 check order (enabled → exists → not revoked → not expired → job/build resolve → sharing allowed on job and ancestors → section included and not in `ShareLinksConfiguration.disabledSections`), returning a result that maps to 404 (unknown, deleted, section missing/disabled) or 410 (known but revoked, expired, disabled, disallowed) (FR-017; data-model.md `ShareLink.revoked`, `ShareLink.expiresAt`, `ShareLink.sections`, `ShareLinksConfiguration.disabledSections`)
- [ ] T021 Create `ShareRootAction implements UnprotectedRootAction` (URL name `share`) in core/src/main/java/jenkins/share/holder/ShareRootAction.java and the per-request `ShareLinkView` skeleton in core/src/main/java/jenkins/share/holder/ShareLinkView.java: `getDynamic(id)` runs `ShareLinkValidator` before anything else, every response (including 404/410, JSON and downloads) sets `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, and 410 renders the generic page (R2, R6, R8, FR-011, FR-017, FR-018)
- [ ] T022 [P] Create the holder layout core/src/main/resources/jenkins/share/holder/ShareLinkView/layout.jelly (`l:layout type="full-screen"`, no search, sidebar, breadcrumbs or login link, `noindex`/`no-referrer` meta tags) and the generic 410 page core/src/main/resources/jenkins/share/holder/ShareLinkView/gone.jelly that shows no label, job or build (FR-010, FR-017, FR-018)
- [ ] T023 [P] Extend core/src/main/java/jenkins/security/ResourceDomainFilter.java to allow paths starting with `/share/` and the immutable static asset paths under `Functions.getResourcePath()` that holder pages need, and nothing else (R7, FR-006, FR-019)

**Checkpoint**: Foundation ready. `/share/<random 43 chars>/` returns 404 with the privacy headers; user story work can begin.

---

## Phase 3: User Story 1 - Share a build with someone who has no account (Priority: P1) 🎯 MVP

**Goal**: A user with Run/Share creates a link from the build page (dialog), REST or CLI, and a person without a session sees a read-only page with the Summary and exactly the chosen Console/Tests sections.

**Independent Test**: With the feature enabled, a user with Run/Share creates a link with only Console on a finished build and opens it with no session. The holder sees the Summary and console and cannot reach the job, other builds, tests, artifacts or any other Jenkins page through it (quickstart.md S1).

### Tests for User Story 1 ⚠️

> Write these tests first and check that they fail before implementation

- [ ] T024 [US1] Create the integration test helper test/src/test/java/jenkins/share/ShareLinkTestSupport.java: enable the feature, create links through `ShareLinkService`, a no-login `JenkinsRule.WebClient`, and assertions for the privacy headers and for "no anchor to another Jenkins page"
- [ ] T025 [P] [US1] Integration test test/src/test/java/jenkins/share/ShareLinkViewTest.java covering US1 AS1–AS6 and AS8: link URL form and 7-day expiry, holder page content with no sidebar/breadcrumb/search/login, 404 for `tests/`, `artifacts/`, `related/…`, `runAgain` on a Console-only link, `api/json` keys exactly as in contracts/holder-endpoints.md (`api/xml`, `api/python` → 404, `tree`/`depth` ignored), running build page polls and finished page is static, resource root URL used when configured, dialog greying and hidden controller-disabled sections, password parameters never shown (FR-016)
- [ ] T026 [P] [US1] Integration test test/src/test/java/jenkins/share/ShareLinkCreationTest.java covering US1 AS7: REST `create` with an API token returns 201 and the dialog's URL, 400 field errors for every validation rule in contracts/sharer-rest-api.md `POST create`, 403 when the sharer lacks a section's permission (FR-005), anonymous refused even with `Run.SHARE` (FR-002), Share action hidden without permission
- [ ] T027 [P] [US1] Integration test test/src/test/java/jenkins/share/CreateShareLinkCommandTest.java using `CLICommandInvoker`: success prints the URL, and exit codes 2/3/4/6 per contracts/cli.md
- [ ] T028 [P] [US1] Unit test core/src/test/java/jenkins/share/InternalLinkStrippingWriterTest.java: relative, root-relative, root-URL and resource-root-URL anchors become text; external anchors keep their href and get `rel="noopener noreferrer nofollow"`; split writes across buffer boundaries (R10)
- [ ] T029 [P] [US1] Vitest test src/test/js/share-dialog.test.js: greyed sections cannot be ticked, the lifetime choices are capped at the configured maximum, Copy copies the returned URL, and validation errors are shown next to their fields

### Implementation for User Story 1

- [ ] T030 [P] [US1] Create core/src/main/java/jenkins/share/ShareLinkRequest.java parsing the dialog/REST JSON and CLI options into a request object, with per-field validation errors (data-model.md `ShareLink.label`, `ShareLink.sections`, `ShareLink.downloadLimit`, `ShareLink.editableParameters`; task-specific: `lifetimeDays` must be one of 1, 7, 14, 30 from the dialog/REST while the CLI accepts any integer 1..max, per contracts/cli.md)
- [ ] T031 [US1] Implement `ShareLinkService.create(Run, ShareLinkRequest, Authentication)` in core/src/main/java/jenkins/share/ShareLinkService.java: `checkCanShare`, feature/sharing-allowed checks (`IllegalStateException`), per-section permission and availability checks (FR-005, R18), lifetime from preset or end-of-day custom date in the controller time zone capped by the normal or kept-build maximum (data-model.md `ShareLink.expiresAt`, `ShareLinksConfiguration.maxLifetimeDays`, `ShareLinksConfiguration.keptBuildMaxLifetimeDays`, `ShareLink.keptBuildAtLastCheck`), synchronous save, `created` audit event, and return of `ShareLinks.linkUrl` (depends on T030)
- [ ] T032 [P] [US1] Create core/src/main/java/jenkins/share/holder/model/SharedBuildModel.java built under `ACL.as2(ACL.SYSTEM2)`: label, job display name, build display name, number, result, building, start time, duration, description rendered with the markup formatter and internal links stripped, cause short descriptions; never parameters (data-model.md §12 `SharedBuildModel`; FR-016)
- [ ] T033 [P] [US1] Create core/src/main/java/jenkins/share/holder/InternalLinkStrippingWriter.java as specified in R10
- [ ] T034 [US1] Create core/src/main/java/jenkins/share/holder/ShareConsoleSection.java: `console/` streams `getLogText().writeHtmlTo` through `InternalLinkStrippingWriter` without buffering, `console/text` writes plain text as an attachment named `<job>-<n>-console.txt`, `console/progressive?start=` returns HTML with `X-Text-Size`/`X-More-Data` (R10, FR-013, FR-014; depends on T033)
- [ ] T035 [P] [US1] Create core/src/main/java/jenkins/share/holder/model/ShareTestsModel.java and core/src/main/java/jenkins/share/holder/ShareTestsSection.java using the core `hudson.tasks.test` API: totals, failed cases, per-case page `tests/case/<index>`, 404 when there are no results yet (data-model.md §12 `ShareTestsModel`; FR-013)
- [ ] T036 [US1] Complete `ShareLinkView` in core/src/main/java/jenkins/share/holder/ShareLinkView.java: section getters `getConsole()`/`getTests()` that re-run the validator for their section, `doApi`/`api/json` emitting the contracts/holder-endpoints.md schema (only included and allowed sections, `_class: jenkins.share.SharedBuild`, 404 for other API flavours), view counting with `onViewed` and a FINE log (FR-051), and no other dispatchable getters (FR-012, FR-015; depends on T032, T034, T035)
- [ ] T037 [US1] Create holder views core/src/main/resources/jenkins/share/holder/ShareLinkView/index.jelly, console.jelly, tests.jelly and testCase.jelly using layout.jelly, with the label as `<title>`, the polling script only while the build is running, and the plain-text download link (FR-010, FR-013, FR-014)
- [ ] T038 [P] [US1] Implement 5-second console polling of `console/progressive` in src/main/js/pages/share/holder.js, stopping when `X-More-Data` is false (FR-014)
- [ ] T039 [US1] Create `ShareLinksRunAction` and `ShareLinksRunActionFactory` (`TransientActionFactory<Run>`, URL `shareLinks`) in core/src/main/java/jenkins/share/manage/ShareLinksRunAction.java and core/src/main/java/jenkins/share/manage/ShareLinksRunActionFactory.java: sidebar **Share** and "⋯" menu entry with `DialogEvent.of("shareLinks/dialog")` shown only when enabled, sharing allowed and `canShare`; `@RequirePOST doCreate` accepting JSON or the `json` form field and returning 201 with `Location` and the contract body, 400 `{errors}` / 403 / 404-when-disabled (FR-001, FR-006, FR-008; depends on T031)
- [ ] T040 [US1] Create the dialog view core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/dialog.jelly: required label, section checkboxes with availability greying and one-line explanations, controller-disabled sections omitted, lifetime presets 1/7/14/30 plus custom date capped at the maximum, download-limit choice, result area with URL and Copy button (FR-003, FR-004, FR-006); editable-parameter and delivery controls are added in US6/US7
- [ ] T041 [US1] Implement src/main/js/pages/share/dialog.js: enable/disable dependent controls, submit with crumb, show field errors, show the URL with a Copy button (FR-003, FR-006, SC-001; makes T029 pass)
- [ ] T042 [P] [US1] Create `CreateShareLinkCommand` (`create-share-link`) in core/src/main/java/jenkins/share/cli/CreateShareLinkCommand.java and core/src/main/resources/jenkins/share/cli/CreateShareLinkCommand/help.properties, calling `ShareLinkService.create` and mapping exceptions to the exit codes in contracts/cli.md (FR-008; depends on T031)
- [ ] T043 [P] [US1] Style the holder page and dialog in src/main/scss/pages/_share.scss using existing core tokens and components

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md S1).

---

## Phase 4: User Story 2 - Links expire, can be revoked, and can be switched off (Priority: P1)

**Goal**: Expiry, revocation by sharer/job owner/admin, Extend, the job/folder "Don't allow sharing" switch, and the global switch all stop a link on its next request.

**Independent Test**: Create a link, open it, revoke it, and confirm the next request (page, console, artifact, JSON, including previously cached content) returns 410 (quickstart.md S2).

### Tests for User Story 2 ⚠️

- [ ] T044 [P] [US2] Integration test test/src/test/java/jenkins/share/ShareLinkExpiryRevocationTest.java covering US2 AS1–AS7: revoke → 410 on every sub-path with no build details, expiry (advance time through a test clock hook in `ShareLinkService`) → 410, job and folder disallow → 410 and back to 200, global disable → 410 and Share hidden, controller-disabled section → 404 while the page stays 200, unknown/malformed id → 404, Extend capped at the maximum from today and refused (409) for revoked or expired links, revoke permissions (sharer, Job/Configure, admin; others 403) and idempotency
- [ ] T045 [P] [US2] Unit test core/src/test/java/jenkins/share/LifetimePolicyTest.java: preset and custom-date expiry computation, end of day in the controller time zone, normal vs. kept-build maximum, extension counted from today

### Implementation for User Story 2

- [ ] T046 [US2] Extract the lifetime computation from T031 into core/src/main/java/jenkins/share/LifetimePolicy.java and use it from `ShareLinkService` (data-model.md `ShareLink.expiresAt`, `ShareLinksConfiguration.maxLifetimeDays`, `ShareLinksConfiguration.keptBuildMaxLifetimeDays`; FR-046, FR-047)
- [ ] T047 [US2] Implement `ShareLinkService.revoke(ref, Authentication, reason)` in core/src/main/java/jenkins/share/ShareLinkService.java: allowed for the sharer, `Item.CONFIGURE` on the job or `Jenkins.ADMINISTER`; records who and when; idempotent; saved synchronously before returning; `revoked` audit event (data-model.md `RevocationInfo.revokedBy`, `RevocationInfo.revokedAt`, `RevocationInfo.reason`, `ShareLink.revoked`; FR-043)
- [ ] T048 [US2] Implement `ShareLinkService.extend(ref, lifetime, Authentication)` in core/src/main/java/jenkins/share/ShareLinkService.java: sharer only and still `canShare`, live links only (409 otherwise), new expiry capped by `LifetimePolicy` from today; `extended` audit event (data-model.md `ShareLink.expiresAt`, `ShareLink.lastExtendedAt`; FR-009)
- [ ] T049 [US2] Add `@RequirePOST doExtend` and `doRevoke` to core/src/main/java/jenkins/share/manage/ShareLinksRunAction.java with the request/response bodies from contracts/sharer-rest-api.md
- [ ] T050 [US2] Add the sharer's own live links with Copy, Extend and Revoke controls to the build page in core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/summary.jelly and the Extend/Revoke handlers in src/main/js/pages/share/dialog.js (FR-009, FR-043; US4 widens this list to every live link)
- [ ] T051 [US2] Create `ShareLinksItemAction` and `ShareLinksItemActionFactory` (`TransientActionFactory<AbstractItem>` for `Job`s and `ItemGroup`s, URL `sharedLinks`) in core/src/main/java/jenkins/share/manage/ShareLinksItemAction.java and core/src/main/java/jenkins/share/manage/ShareLinksItemActionFactory.java with `@RequirePOST doConfigure` (`{disallowSharing}`, requires `Item.CONFIGURE`) updating `ShareLinkItemSettings` and logging `settings-changed` (data-model.md `ShareLinkItemSettings.disallowed`; FR-044)
- [ ] T052 [US2] Create the item tab core/src/main/resources/jenkins/share/manage/ShareLinksItemAction/index.jelly with the "Don't allow sharing builds of this job" (or folder) toggle and a help file core/src/main/resources/jenkins/share/manage/ShareLinksItemAction/help-disallowSharing.html noting the setting is not stored in the job's `config.xml` (R11)

**Checkpoint**: User Stories 1 and 2 (the P1 scope) work independently.

---

## Phase 5: User Story 3 - Download artifacts with an optional download limit (Priority: P2)

**Goal**: Holders download archived artifacts under their original names with single-range resume; the download limit is reserved atomically per file and cannot be exceeded by concurrent or ranged requests.

**Independent Test**: Create a link with Artifacts and a limit of 1. Download one artifact with an interruption and resume and confirm it counts once; the next new download is refused with the "downloads used" message while Console still works (quickstart.md S3).

### Tests for User Story 3 ⚠️

- [ ] T053 [P] [US3] Unit test core/src/test/java/jenkins/share/DownloadAccountingTest.java: the R9 state machine (counted within 24 h and under 2× size is free, otherwise new reservation, refusal at the limit), 10 concurrent reservations of different files against a limit of 3 on an `ExecutorService` yield exactly 3, and entries older than 24 h are pruned
- [ ] T054 [P] [US3] Unit test core/src/test/java/jenkins/share/holder/RangeRequestTest.java and core/src/test/java/jenkins/share/holder/CappedOutputStreamTest.java: single range, suffix and open ranges, multiple ranges → full body, unsatisfiable → 416, and the stream stops at exactly the cap
- [ ] T055 [P] [US3] Integration test test/src/test/java/jenkins/share/ShareArtifactDownloadTest.java covering US3 AS1–AS5: artifact list, `Content-Disposition` with the original name, sandbox CSP, 206 with `Content-Range`, resume counted once, `concurrentReservations`, exhausted message on page and on download (403) while Console still works, ranged stitching capped at 2× size, `HEAD` never reserves, paths not in `run.getArtifacts()` → 404, HTML artifacts served as attachments (FR-019)

### Implementation for User Story 3

- [ ] T056 [P] [US3] Create core/src/main/java/jenkins/share/holder/RangeRequest.java (parse a single `bytes=a-b` range; several ranges → full; unsatisfiable → 416)
- [ ] T057 [P] [US3] Create core/src/main/java/jenkins/share/holder/CappedOutputStream.java that counts bytes into a callback and closes after the cap
- [ ] T058 [US3] Implement download reservation in core/src/main/java/jenkins/share/ShareLink.java (`reserveDownload(relativePath, fileSize, now)` and `recordBytes`, under `synchronized (this)`, per R9) and save the link synchronously through `ShareLinkStore` on every new reservation (data-model.md `ShareLink.downloadLimit`, `ShareLink.downloadsUsed`, `ShareLink.downloads`, `ShareLink.bytesServed`, `CountedDownload.countedAt`, `CountedDownload.fileSize`, `CountedDownload.bytesServed`; FR-025, FR-026)
- [ ] T059 [P] [US3] Create core/src/main/java/jenkins/share/holder/model/ShareArtifactModel.java built from `run.getArtifacts()` under `ACL.SYSTEM2` (data-model.md §12 `ShareArtifactModel`)
- [ ] T060 [US3] Create core/src/main/java/jenkins/share/holder/ShareArtifactServer.java: `artifacts/file/<relativePath>` resolves only exact `relativePath` matches through `run.getArtifactManager().root()`, sets the headers from contracts/holder-endpoints.md "Artifact download", applies `RangeRequest` and the `CappedOutputStream` cap, returns 403 with the localized "downloads used" text when refused, never reserves on `HEAD`, fires `onDownloaded` and logs FINE (FR-019, FR-024–FR-027, FR-051; depends on T056–T059)
- [ ] T061 [US3] Wire `getArtifacts()` into core/src/main/java/jenkins/share/holder/ShareLinkView.java (validator for ARTIFACTS first) and add the `artifacts` key to `api/json`
- [ ] T062 [US3] Create core/src/main/resources/jenkins/share/holder/ShareLinkView/artifacts.jelly (list with sizes and remaining downloads, or the "downloads used" message when exhausted) and include it from index.jelly (FR-027)

**Checkpoint**: Artifacts with limits work on top of US1; download limits hold under concurrency and ranges.

---

## Phase 6: User Story 4 - Job owners and administrators manage links and settings (Priority: P2)

**Goal**: Build-page link list for everyone with Run/Share, job/folder **Shared links** tab with revoke, and **Manage Jenkins → Shared Build Links** with settings, filters, inactive-sharer flags and bulk revoke.

**Independent Test**: As administrator set the maximum lifetime to 14 days, confirm a sharer can no longer pick 30 days (dialog, REST and CLI), filter the admin list by a sharer, bulk-revoke and confirm all their links return 410 (quickstart.md S4).

### Tests for User Story 4 ⚠️

- [ ] T063 [P] [US4] Integration test test/src/test/java/jenkins/share/ShareLinksManagementTest.java covering US4 AS1–AS5: build-page list fields with `url`/`canExtend` only for the sharer and `canRevoke` for sharer, job configurers and admins; job and folder tab list and revoke (403 without `Item.CONFIGURE`); admin page settings save, filters, paging (50), `revokeBulk` (max 500); lowering the maximum to 14 rejects 30 days through REST (400) and CLI (exit 3) and shortens existing links; inactive sharer flagged and link still working; keep-forever unmark shortens expiry (FR-047)

### Implementation for User Story 4

- [ ] T064 [US4] Add a list-item JSON builder to core/src/main/java/jenkins/share/manage/ShareLinkListing.java producing the contracts/sharer-rest-api.md `GET api/json` link object, with `url`/`canExtend` only for the sharer and webhook targets shown through `ShareLink.maskedUrl` (data-model.md `Delivery.webhookUrl`; FR-037, FR-040)
- [ ] T065 [US4] Add `GET api/json` to core/src/main/java/jenkins/share/manage/ShareLinksRunAction.java and replace the own-links panel from T050 with the full live-link list (label, sections, sharer, expiry, downloads used, views, delivery status) in core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/summary.jelly and core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/list.jelly (FR-040)
- [ ] T066 [US4] Add the live-link list (all jobs under a folder), `api/json` with `job`/`build` fields and `@RequirePOST doRevoke` to core/src/main/java/jenkins/share/manage/ShareLinksItemAction.java and core/src/main/resources/jenkins/share/manage/ShareLinksItemAction/index.jelly (FR-041, FR-043)
- [ ] T067 [US4] Create core/src/main/java/jenkins/share/manage/ShareLinksManagementLink.java (`ManagementLink`, category SECURITY, URL `shareLinks`, `Jenkins.ADMINISTER`): settings form submission to `ShareLinksConfiguration`, `api/json` with `job`/`sharer`/`expiresBefore`/`includeInactive`/`page` filters and 50 per page, `@RequirePOST doRevokeBulk` (≤ 500 refs, reason `BULK`), and the inactive-sharer check cached 10 minutes per id (R19; FR-042, FR-045; data-model.md `RevocationInfo.reason`)
- [ ] T068 [US4] Create core/src/main/resources/jenkins/share/manage/ShareLinksManagementLink/index.jelly and core/src/main/resources/jenkins/share/ShareLinksConfiguration/config.jelly with help files (help-maxLifetimeDays.html, help-keptBuildMaxLifetimeDays.html, help-disabledSections.html, help-additionalWebhookHosts.html including the DNS-rebinding note from R15) in core/src/main/resources/jenkins/share/ShareLinksConfiguration/ (data-model.md `ShareLinksConfiguration.enabled`, `ShareLinksConfiguration.maxLifetimeDays`, `ShareLinksConfiguration.keptBuildMaxLifetimeDays`, `ShareLinksConfiguration.disabledSections`, `ShareLinksConfiguration.additionalWebhookHosts`)
- [ ] T069 [US4] Implement bulk selection and **Revoke selected** with crumb in src/main/js/pages/share/manage.js
- [ ] T070 [US4] On `ShareLinksConfiguration` save in core/src/main/java/jenkins/share/ShareLinksConfiguration.java, shorten every link whose expiry exceeds the new maximum counted from now (kept-build maximum for kept builds), save each, log, and fire `onSettingsChanged` (R17; data-model.md `ShareLink.expiresAt`, `ShareLinksConfiguration.maxLifetimeDays`, `ShareLinksConfiguration.keptBuildMaxLifetimeDays`; FR-046)
- [ ] T071 [P] [US4] Create core/src/main/java/jenkins/share/ShareKeepLogListener.java (`SaveableListener` on `Run`s with links): when keep-forever goes from true to false compared to `ShareLink.keptBuildAtLastCheck`, set expiry to the earlier of the current expiry and now + `ShareLinksConfiguration.maxLifetimeDays`, and update the snapshot (data-model.md `ShareLink.keptBuildAtLastCheck`, `ShareLink.expiresAt`; FR-047)

**Checkpoint**: Links can be operated at scale by job owners and administrators.

---

## Phase 7: User Story 5 - Follow related builds (Priority: P3)

**Goal**: Holders follow the shared build's ancestors and descendants (depth 10, 100 builds) under `/share/<id>/related/<job>/<n>/`, filtered by sharing settings and the sharer's current Job/Read.

**Independent Test**: With `up` → `demo` → `down`, share `demo`'s build with Related and Console; `related/up/<n>/` and `related/down/<n>/` work, `related/up/<n>/artifacts/` and any unrelated build return 404 (quickstart.md S5).

### Tests for User Story 5 ⚠️

- [ ] T072 [P] [US5] Integration test test/src/test/java/jenkins/share/RelatedBuildsTest.java covering US5 AS1–AS5: upstream chain and downstream builds (including ones started after link creation), related pages show Summary plus Console/Tests only, nested related lists limited to ancestors/descendants (siblings → 404), unrelated job/number → 404 with no difference between existing and non-existing jobs, jobs the sharer cannot read or with sharing disallowed are hidden and 404, deleted sharer keeps only the shared build's own job, depth 10 and 100-build bounds

### Implementation for User Story 5

- [ ] T073 [P] [US5] Create the `RelatedBuildsProvider` extension point in core/src/main/java/jenkins/share/RelatedBuildsProvider.java (contracts/java-extension-api.md)
- [ ] T074 [P] [US5] Create core/src/main/java/jenkins/share/holder/ShareLinkDescendantRecorder.java (`RunListener.onInitialize`): walk the new run's upstream chain up to depth 10 and add its job to every live link with RELATED whose build is an ancestor, saving the link (data-model.md `ShareLink.observedDescendantJobs`)
- [ ] T075 [P] [US5] Create core/src/main/java/jenkins/share/holder/model/RelatedBuildModel.java (data-model.md §12 `RelatedBuildModel`)
- [ ] T076 [US5] Create core/src/main/java/jenkins/share/holder/RelatedBuildsResolver.java per R14: ancestors via `UpstreamCause`, BFS descendants from the dependency graph, `ShareLink.observedDescendantJobs` and `RelatedBuildsProvider`s (50 newest builds per candidate job), depth 10 and 100-build bounds, filter by `ShareLinks.isSharingAllowed` and the sharer's current `Item.READ` via impersonation, and only the shared build's own job when the sharer can't be resolved; plus `hasDescendants(Run)` (FR-020, FR-022, FR-023; depends on T073–T075)
- [ ] T077 [US5] Update RELATED availability in core/src/main/java/jenkins/share/Section.java to use `RelatedBuildsResolver.hasDescendants` (data-model.md `Section`)
- [ ] T078 [US5] Create core/src/main/java/jenkins/share/holder/RelatedDispatcher.java: consume path segments and match `(job full name, number)` only against the computed allowed set without calling `Jenkins.getItemByFullName` on other input; return a related-build view that exposes Summary, Console and Tests (if included), its own related list and `api/json`, and never artifacts or runAgain (FR-021, FR-022)
- [ ] T079 [US5] Wire `getRelated()` into core/src/main/java/jenkins/share/holder/ShareLinkView.java (validator for RELATED first), add the `related` key to `api/json`, and create core/src/main/resources/jenkins/share/holder/ShareLinkView/related.jelly used on the shared page and on related pages

**Checkpoint**: Related builds are navigable and bounded.

---

## Phase 8: User Story 6 - Run the build again from the link (Priority: P3)

**Goal**: A holder presses **Run again**, optionally changes sharer-approved String/Choice parameters, and queues one build at a time (10 per day) that carries a `ShareLinkCause`.

**Independent Test**: As a user with Job/Build, share a parameterized build with Re-run and one editable choice parameter; as the holder, run again with another choice and confirm a new build is queued with that value, other parameters unchanged, and a cause naming the label and sharer (quickstart.md S6).

### Tests for User Story 6 ⚠️

- [ ] T080 [P] [US6] Integration test test/src/test/java/jenkins/share/RunAgainTest.java covering US6 AS1–AS7: Re-run requires the sharer's Job/Build (dialog hides it, REST/CLI reject), POST without crumb succeeds (303) only at `runAgain` while other holder and authenticated POSTs still need a crumb (FR-030), editable values applied and others kept, invalid choice and over-long/NUL strings → 400 with nothing queued, cause text on the normal build page, `runAgain/status` progression, 409 while in flight, 429 after 10 in 24 h, 409 when the job is disabled, password parameters never shown, Run again absent on related pages, build runs with the configured `QueueItemAuthenticator`

### Implementation for User Story 6

- [ ] T081 [P] [US6] Create `ShareLinkCause` in core/src/main/java/jenkins/share/ShareLinkCause.java with the short description from `Messages.ShareLinkCause_ShortDescription`, falling back to the sharer id when the user is gone (data-model.md `ShareLinkCause.ref`, `ShareLinkCause.label`, `ShareLinkCause.sharerId`; FR-032)
- [ ] T082 [P] [US6] Create core/src/main/java/jenkins/share/holder/model/RunAgainModel.java listing only editable String/Choice parameters from the job's current definitions, excluding sensitive values (data-model.md §12 `RunAgainModel`; FR-016)
- [ ] T083 [P] [US6] Create `ShareRunAgainCrumbExclusion extends CrumbExclusion` in core/src/main/java/jenkins/share/holder/ShareRunAgainCrumbExclusion.java matching only `^/share/[A-Za-z0-9_-]{43}/runAgain$` (FR-030)
- [ ] T084 [US6] Create core/src/main/java/jenkins/share/holder/RunAgain.java implementing the six R12 steps under `synchronized (link)`, the 400/409/429/303 responses from contracts/holder-endpoints.md, and `runAgain/status` JSON for the most recent build only (data-model.md `RerunState.lastQueueId`, `RerunState.lastRunExternalizableId`, `RerunState.starts`, `ShareLink.editableParameters`; task-specific: string values ≤ 1,024 characters and without NUL, choice values in `getChoices()`; FR-028, FR-029, FR-031, FR-033; depends on T081–T083)
- [ ] T085 [US6] Add a `RunListener.onStarted` in core/src/main/java/jenkins/share/holder/RunAgain.java (nested `@Extension`) that sets `RerunState.lastRunExternalizableId` when a run's `ShareLinkCause.ref` matches a link (data-model.md `RerunState.lastRunExternalizableId`)
- [ ] T086 [US6] Wire `getRunAgain()` into core/src/main/java/jenkins/share/holder/ShareLinkView.java (shared build only, validator for RERUN first), add the `runAgain` key to `api/json`, and create core/src/main/resources/jenkins/share/holder/ShareLinkView/runAgain.jelly with the form and status area
- [ ] T087 [US6] Implement Run-again status polling of `runAgain/status` in src/main/js/pages/share/holder.js (FR-033)
- [ ] T088 [US6] Add the editable-parameter picker (current String/Choice definitions only, shown when Re-run is ticked, Re-run hidden without Job/Build) to core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/dialog.jelly and src/main/js/pages/share/dialog.js, and enforce in core/src/main/java/jenkins/share/ShareLinkService.java that every name is a current String/Choice definition (data-model.md `ShareLink.editableParameters`; FR-005, FR-029)

**Checkpoint**: Run again works with all limits; no other address is crumb-exempt.

---

## Phase 9: User Story 7 - Deliver the link by email or chat (Priority: P3)

**Goal**: Send the link to up to 20 email addresses (through a Mailer-provided method) or to a supported chat webhook, with Send test, Send when finished with retries, recent destinations and a per-user rate limit, all SSRF-restricted.

**Independent Test**: Configure an allowed webhook URL, use Send test and see the service's status and body; create the link with Send when finished on a running build and confirm the card is posted on completion (quickstart.md S7).

### Tests for User Story 7 ⚠️

- [ ] T089 [P] [US7] Unit test core/src/test/java/jenkins/share/delivery/WebhookTargetTest.java: https only, no user-info, port 443, built-in hosts and subdomains, admin-added hosts (including leading `*.`), service type from host, rejection message
- [ ] T090 [P] [US7] Unit test core/src/test/java/jenkins/share/delivery/AddressClassifierTest.java: loopback, any-local, RFC 1918, link-local, CGNAT `100.64/10`, IPv6 ULA and IPv4-mapped forms are refused; public addresses pass
- [ ] T091 [P] [US7] Unit test core/src/test/java/jenkins/share/delivery/DeliveryRateLimiterTest.java: 50 per user per sliding hour, emails count per recipient
- [ ] T092 [P] [US7] Integration test test/src/test/java/jenkins/share/ShareLinkDeliveryTest.java with a local HTTPS stub (allowed through `additionalWebhookHosts` and `ShareLinks.ALLOW_LOOPBACK_WEBHOOKS_FOR_TESTING`) covering US7 AS1–AS6: test email method extension receives label/build/result/link, chat card posted through the proxy configuration, Send test returns status and body truncated to 2,048 bytes, disallowed hosts/private addresses/redirects outside the allow-list post nothing, recent destinations visible only to their owner, Send when finished on completion including ABORTED, retries at 1/5/15 min recorded and shown in the list, 429 over the rate limit, email not offered without an applicable method
- [ ] T093 [P] [US7] Vitest test src/test/js/share-delivery.test.js: Send test renders the response body with `textContent` only, recent destinations dropdown fills the URL field

### Implementation for User Story 7

- [ ] T094 [P] [US7] Create the delivery API core/src/main/java/jenkins/share/delivery/ShareLinkDeliveryMethod.java, core/src/main/java/jenkins/share/delivery/ShareLinkMessage.java and core/src/main/java/jenkins/share/delivery/DeliveryResult.java per contracts/java-extension-api.md, with localized subject/body in core/src/main/resources/jenkins/share/Messages.properties
- [ ] T095 [P] [US7] Create core/src/main/java/jenkins/share/delivery/AddressClassifier.java (R15 address classes)
- [ ] T096 [US7] Create core/src/main/java/jenkins/share/delivery/WebhookTarget.java: `parse(url)` per R15 against the built-in chat hosts and `ShareLinksConfiguration.additionalWebhookHosts`, deriving the service type (data-model.md `ShareLinksConfiguration.additionalWebhookHosts`, `Delivery.chatService`; FR-035; depends on T095)
- [ ] T097 [US7] Create core/src/main/java/jenkins/share/delivery/ChatWebhookDelivery.java (`id() == "chat"`): per-service card payloads (Slack, Teams, Mattermost, Google Chat), `ProxyConfiguration.newHttpClientBuilder()` with redirects off and 30 s timeouts, address check unless a proxy handles the host, at most 3 manual redirects re-validated by `WebhookTarget.parse`, response body truncated to 2,048 bytes (FR-034–FR-036; depends on T094, T096)
- [ ] T098 [P] [US7] Create core/src/main/java/jenkins/share/delivery/DeliveryRateLimiter.java (in-memory sliding window, 50 per user per hour; FR-039)
- [ ] T099 [P] [US7] Create the `ShareLinkRecentDestinations` `UserProperty` with a hidden descriptor in core/src/main/java/jenkins/share/delivery/ShareLinkRecentDestinations.java; accessors require `User.current()` to be the owner (data-model.md `ShareLinkRecentDestinations.webhookUrls`; FR-037)
- [ ] T100 [US7] Extend `ShareLinkRequest` and `ShareLinkService.create` in core/src/main/java/jenkins/share/ShareLinkRequest.java and core/src/main/java/jenkins/share/ShareLinkService.java to validate and store deliveries (email only when an applicable `email` method exists, address syntax by conservative regex, `sendWhenFinished` only for running builds), apply the rate limit (429), deliver immediately unless Send when finished, record recent destinations and log `delivered`/`delivery-failed` without URLs (data-model.md `ShareLink.deliveries`, `Delivery.method`, `Delivery.emailAddresses`, `Delivery.webhookUrl`, `Delivery.sendWhenFinished`, `Delivery.status`, `Delivery.lastError`; FR-034, FR-038, FR-050)
- [ ] T101 [US7] Add `@RequirePOST doSendTest` to core/src/main/java/jenkins/share/manage/ShareLinksRunAction.java (requires `canShare` and a crumb, counts against the rate limit, returns `{status, body}` or `{status: null, error}`, 400 with the webhook error message) (FR-036)
- [ ] T102 [US7] Create core/src/main/java/jenkins/share/delivery/ShareLinkDeliveryRunListener.java: `onFinalized` (any result) sends PENDING deliveries, schedules retries with `Timer.get()` at 1, 5 and 15 minutes, records status and attempts, and on startup resumes PENDING/RETRYING deliveries whose time has passed (data-model.md `Delivery.status`, `Delivery.attempts`, `Delivery.nextAttemptAt`, `Delivery.lastError`; FR-038)
- [ ] T103 [US7] Add delivery controls (emails up to 20, webhook URL with recent-destinations dropdown, Send test with a plain-text result area, Send when finished shown only for running builds) to core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/dialog.jelly and src/main/js/pages/share/dialog.js, and show delivery status in core/src/main/resources/jenkins/share/manage/ShareLinksRunAction/list.jelly (FR-034, FR-036–FR-038, FR-040)

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Performance, security probes, telemetry, localization and release hygiene

- [ ] T104 [P] Create core/src/main/java/jenkins/share/holder/ShareRenderCache.java (Guava `Cache`, 32 MB by weight, 30 s `expireAfterWrite`, key = run externalizable id + page + effective section set + downloads exhausted + build finished; caches only Summary models and related lists of finished builds) and use it from `ShareLinkView` and `RelatedBuildsResolver` strictly after the validator (R13, SC-002–SC-004), with a unit test core/src/test/java/jenkins/share/holder/ShareRenderCacheTest.java for key separation between section sets
- [ ] T105 [P] Create core/src/main/java/jenkins/share/ShareLinkTelemetry.java (`Telemetry` id `shared-build-links`): weekly links created, section histogram, delivery types, share of links viewed at least once; no ids, labels, job names or URLs (FR-052)
- [ ] T106 Integration test test/src/test/java/jenkins/share/ShareLinkSecurityTest.java (SC-005 probes): enumerate every holder path with every section combination, path traversal and encoded segments in `artifacts/file/` and `related/`, other-link cache isolation for two links to the same build, revoked/expired after a cached hit, session cookies ignored, no link id in logs/events/telemetry/admin lists, HTML artifacts cannot run script, `ResourceDomainFilter` serves nothing beyond `/share/` and static assets
- [ ] T107 [P] Translate holder-facing strings into de, es, fr, it, ja, ko, pt_BR and zh_TW: core/src/main/resources/jenkins/share/Messages_<locale>.properties and the `.properties` files next to index, layout, gone, console, tests, testCase, artifacts, related and runAgain in core/src/main/resources/jenkins/share/holder/ShareLinkView/ (FR-053, R21)
- [ ] T108 [P] Review the Javadoc of every public type in contracts/java-extension-api.md under core/src/main/java/jenkins/share/ for `@since TODO`, and make sure everything else is `@Restricted(NoExternalUse.class)` (R1)
- [ ] T109 Run `mvn -pl core spotless:apply`, `mvn -pl core spotless:check spotbugs:check`, `yarn lint` and `yarn test`, and fix findings in the files under core/src/main/java/jenkins/share/ and src/main/js/pages/share/
- [ ] T110 Run the automated checks and manual scenarios S1–S7 in specs/001-shared-build-links/quickstart.md and record any deviation in specs/001-shared-build-links/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories. Provides `ShareLinkService.create`, `ShareLinkView`, `ShareLinksRunAction` and the dialog, which the later stories extend.
- **US2 (P1)**: Starts after Foundational; its tests create links through `ShareLinkService.create` (T031), so in practice it follows US1. The 404/410 validity behaviour itself is already in the foundation (T020, T021).
- **US3 (P2)**: Needs US1 (creation, `ShareLinkView`). Independent of US2 and US4–US7.
- **US4 (P2)**: Needs US1 and US2 (revoke, item action from T051). Independent of US3, US5–US7.
- **US5 (P3)**: Needs US1. Independent of the others.
- **US6 (P3)**: Needs US1. Independent of the others.
- **US7 (P3)**: Needs US1. The delivery status column in `list.jelly` (T103) needs US4's list (T065); without US4 only that sub-step waits.

```text
Setup → Foundational → US1 ─┬→ US2 → US4
                            ├→ US3
                            ├→ US5
                            ├→ US6
                            └→ US7 (list column after US4)
                                     all → Polish
```

### Within Each User Story

- Tests are written first and fail before implementation
- Models/value types before services; services before endpoints; endpoints before views and JavaScript
- Tasks touching the same file (`ShareLinkService.java`, `ShareLinkView.java`, `ShareLinksRunAction.java`, `dialog.jelly`, `dialog.js`) are sequential, even across stories
- Story complete before moving to the next priority when working alone

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational tests T005–T007; value types T009–T012; T015, T016, T018; views T022 and T023
- US1: tests T025–T029; T030, T032, T033, T035; T038, T042, T043 once their dependencies are met
- US3: T053–T055; T056, T057, T059
- US5: T073, T074, T075
- US6: T081, T082, T083
- US7: T089–T093; T094, T095, T098, T099
- After US1 (and US2 for US4), US3, US5, US6 and US7 can be built by different developers in parallel, coordinating on the shared files listed above
- Polish: T104, T105, T107, T108

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together (after T024):
Task: "Integration test ShareLinkViewTest in test/src/test/java/jenkins/share/ShareLinkViewTest.java"
Task: "Integration test ShareLinkCreationTest in test/src/test/java/jenkins/share/ShareLinkCreationTest.java"
Task: "Integration test CreateShareLinkCommandTest in test/src/test/java/jenkins/share/CreateShareLinkCommandTest.java"
Task: "Unit test InternalLinkStrippingWriterTest in core/src/test/java/jenkins/share/InternalLinkStrippingWriterTest.java"
Task: "Vitest test in src/test/js/share-dialog.test.js"

# Launch the independent US1 building blocks together:
Task: "ShareLinkRequest in core/src/main/java/jenkins/share/ShareLinkRequest.java"
Task: "SharedBuildModel in core/src/main/java/jenkins/share/holder/model/SharedBuildModel.java"
Task: "InternalLinkStrippingWriter in core/src/main/java/jenkins/share/holder/InternalLinkStrippingWriter.java"
Task: "ShareTestsModel/ShareTestsSection in core/src/main/java/jenkins/share/holder/"
```

## Parallel Example: User Story 7

```bash
Task: "WebhookTargetTest in core/src/test/java/jenkins/share/delivery/WebhookTargetTest.java"
Task: "AddressClassifierTest in core/src/test/java/jenkins/share/delivery/AddressClassifierTest.java"
Task: "DeliveryRateLimiterTest in core/src/test/java/jenkins/share/delivery/DeliveryRateLimiterTest.java"
Task: "AddressClassifier in core/src/main/java/jenkins/share/delivery/AddressClassifier.java"
Task: "DeliveryRateLimiter in core/src/main/java/jenkins/share/delivery/DeliveryRateLimiter.java"
Task: "ShareLinkRecentDestinations in core/src/main/java/jenkins/share/delivery/ShareLinkRecentDestinations.java"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1, then **validate** with quickstart.md S1
4. Complete Phase 4: User Story 2. The spec says US2 "must ship together with Story 1" (both P1), so US1 alone is demo-able but the releasable MVP is US1 + US2
5. Validate with quickstart.md S1–S2 and keep the feature behind `jenkins.share.ShareLinks.enabled` for the design-partner preview (FR-049)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 → MVP (preview behind the system property)
3. US3 (artifacts with limits) → firmware design partner
4. US4 (management and settings) → operable at scale
5. US5, US6, US7 in any order → audit, device-lab and delivery partners
6. Polish (cache, telemetry, security probes, translations) before turning the feature on by default

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. One developer does US1, then US2
3. After US1: developer A on US3, B on US5, C on US6, D on US7; US4 follows US2
4. Coordinate edits to `ShareLinkService.java`, `ShareLinkView.java`, `ShareLinksRunAction.java`, `dialog.jelly` and `dialog.js`

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable once its dependencies above are met
- Verify that tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story on its own
- Never log, emit or display the link id except where FR-040 allows; use `ref` instead
