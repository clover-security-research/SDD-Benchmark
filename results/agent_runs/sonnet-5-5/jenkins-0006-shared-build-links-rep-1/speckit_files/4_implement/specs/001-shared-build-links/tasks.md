---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R14), data-model.md, contracts/ (holder-http.md, sharer-api.md, cli-and-events.md), quickstart.md

**Tests**: Included. The spec makes security behaviour (SC-002, SC-003, SC-006, SC-011) a measurable outcome, and plan.md and quickstart.md require a tamper/expansion matrix and unit and integration tests.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US8)
- Constrained fields are cited as `data-model.md` `Entity.field`. Do not restate the canonical constraint.

## Path Conventions

- Java: `core/src/main/java/jenkins/sharedlinks/` (abbreviated `SL/` below), resources in `core/src/main/resources/jenkins/sharedlinks/` (abbreviated `SLR/`)
- Unit tests: `core/src/test/java/jenkins/sharedlinks/`; integration tests: `test/src/test/java/jenkins/sharedlinks/`
- Front end: `src/main/js/pages/shared-links/`, `src/main/scss/pages/_shared-links.scss`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared enums

- [X] T001 Create package `jenkins.sharedlinks` with `package-info.java` in core/src/main/java/jenkins/sharedlinks/ and the resource directory core/src/main/resources/jenkins/sharedlinks/ with an empty `Messages.properties`
- [X] T002 [P] Create `Section` enum (CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN) in core/src/main/java/jenkins/sharedlinks/Section.java per data-model.md `Section`
- [X] T003 [P] Create test scaffolding (shared helper for building a job, finished build, archived artifacts and links) in test/src/test/java/jenkins/sharedlinks/SharedLinksTestSupport.java
- [X] T004 [P] Add the `shared-links` entry point and empty `index.js` in src/main/js/pages/shared-links/ and an empty src/main/scss/pages/_shared-links.scss, registered the way the other pages are in the webpack config

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, storage, permission, settings, gate and holder-serving shell. No user story can start before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add `Run.SHARE` permission ("Share", RUN scope, no static `impliedBy`, per research R5) to `Run.PERMISSIONS` in core/src/main/java/hudson/model/Run.java, with its `Messages` text and `@since TODO`
- [X] T006 [P] Implement `SharedLinkSettings` (GlobalConfiguration persisted to `$JENKINS_HOME/shared-build-links/settings.xml`) in core/src/main/java/jenkins/sharedlinks/SharedLinkSettings.java for the fields in data-model.md `SharedLinkSettings.enabled`, `SharedLinkSettings.maxLifetimeDays`, `SharedLinkSettings.enabledSections`, `SharedLinkSettings.readImpliesShare`, `SharedLinkSettings.permittedWebhookHosts`, `SharedLinkSettings.rerunPerDay`, `SharedLinkSettings.emailRecipientLimit`; include the first-run marker default and the `-Djenkins.sharedlinks.SharedLinkSettings.enableFlag` startup gate (research R12, FR-039)
- [X] T007 [P] Implement `SharedLink` persisted model with XStream mapping in core/src/main/java/jenkins/sharedlinks/SharedLink.java for data-model.md `SharedLink.idHash`, `SharedLink.label`, `SharedLink.sections`, `SharedLink.sharer`, `SharedLink.createdAt`, `SharedLink.expiresAt`, `SharedLink.lastExtendedAt`, `SharedLink.downloadLimit`, `SharedLink.downloadsUsed`, `SharedLink.byteCoverage`, `SharedLink.views`, `SharedLink.revokedAt`, `SharedLink.revokedBy`, `SharedLink.visibleJobs`, `SharedLink.rerunState`, `SharedLink.deliveries`, with the Live/Revoked/Expired state helper
- [X] T008 [P] Implement `DeliveryRecord` (and `Destination` type enum EMAIL, SLACK, TEAMS, MATTERMOST, GCHAT) in core/src/main/java/jenkins/sharedlinks/delivery/DeliveryRecord.java and Destination.java for data-model.md `DeliveryRecord.type`, `DeliveryRecord.destinationDisplay`, `DeliveryRecord.destinationSecret`, `DeliveryRecord.status`, `DeliveryRecord.attempts`, `DeliveryRecord.nextAttemptAt`, `DeliveryRecord.lastFailure`, `DeliveryRecord.sendWhenFinished`
- [X] T009 Implement `SharedLinkStore` in core/src/main/java/jenkins/sharedlinks/SharedLinkStore.java: per-build `<buildDir>/shared-links.xml` via `XmlFile`/`AtomicFileWriter`, the `$JENKINS_HOME/shared-build-links/index.xml` index of data-model.md `SharedLinkIndex`, id generation (43-char Base64url of 32 `SecureRandom` bytes) and SHA-256 hashing, constant-time hash lookup, per-link locking, index rebuild by scanning (depends on T007)
- [X] T010 [P] Implement `SharedLinkProperty` (job/folder "Don't allow sharing builds of this job", ancestor-walking lookup) in core/src/main/java/jenkins/sharedlinks/SharedLinkProperty.java and its config.jelly/help in core/src/main/resources/jenkins/sharedlinks/SharedLinkProperty/ for data-model.md `SharedLinkProperty.denySharing`
- [X] T011 Implement `LinkGate` returning the decision enum (OK, GONE, NOT_FOUND, LIMIT_USED) with the order in research R4, including the expiry clamp to created-or-extended plus current max, in core/src/main/java/jenkins/sharedlinks/LinkGate.java (depends on T006, T007, T009, T010)
- [X] T012 [P] Implement `HolderResponse` (headers from research R11: no-store/private, noindex, no-referrer, X-Frame-Options, nosniff, strict CSP; fixed generic 404 and 410 pages; DTO-only JSON helper) in core/src/main/java/jenkins/sharedlinks/HolderResponse.java with the generic page views in core/src/main/resources/jenkins/sharedlinks/HolderResponse/ (generic 404/410 pages are written by HolderResponse, not Jelly)
- [X] T013 [P] Implement `SharedLinkAudit` (INFO log lines per contracts/cli-and-events.md using the 8-hex `ref`, FINE for views/downloads, never the address) and the `SharedLinkListener` extension point (`@Restricted(NoExternalUse.class)`) in core/src/main/java/jenkins/sharedlinks/SharedLinkAudit.java and SharedLinkListener.java
- [X] T014 Implement `SharedLinkService` (create, canShare per research R5, applicability and rights validation per FR-006, lifetime validation per data-model.md `SharedLink.expiresAt`, label validation per data-model.md `SharedLink.label`, anonymous rejection per FR-005) in core/src/main/java/jenkins/sharedlinks/SharedLinkService.java (depends on T005, T006, T009, T013)
- [X] T015 Implement `SharedLinkRootAction` (`UnprotectedRootAction` at `/share/`, runs under `ACL.SYSTEM`, gate on every request, closed dispatch set, unknown path → same 404 as unknown id) skeleton in core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java (depends on T011, T012)
- [X] T016 [P] Add unit tests for id generation/hashing, store round-trip and index rebuild in core/src/test/java/jenkins/sharedlinks/SharedLinkStoreTest.java
- [X] T017 [P] Add `LinkGateTest` (every decision in research R4's order, expiry clamp after lowering the maximum, feature off, job and folder switch) in test/src/test/java/jenkins/sharedlinks/LinkGateTest.java

**Checkpoint**: Foundation ready, user stories can begin

---

## Phase 3: User Story 1 - Share a build and have an outsider view it (Priority: P1) 🎯 MVP

**Goal**: A sharer creates a link (dialog, Copy) and an outsider sees the summary plus chosen Console/Tests sections, with no login.

**Independent Test**: Create a Console-only link, open it without a session, confirm summary and console appear and nothing else is reachable (quickstart scenario 1).

### Tests for User Story 1

- [X] T018 [P] [US1] Tamper/expansion matrix test (other builds, job page, excluded section addresses, `tree`/`depth`/`pretty` on `/api/json`, unknown id) in test/src/test/java/jenkins/sharedlinks/TamperTest.java
- [X] T019 [P] [US1] Holder page test (summary fields, label as escaped title, no sidebar/login/search, security headers, resource root URL address, anonymous cannot create, 5 s refresh only while running) in test/src/test/java/jenkins/sharedlinks/HolderPageTest.java
- [X] T020 [P] [US1] Log redaction test: link address never in logs or audit events in test/src/test/java/jenkins/sharedlinks/LogRedactionTest.java
- [X] T021 [P] [US1] Vitest test for the share dialog (validation, Copy button, inapplicable sections greyed out with explanation) in src/main/js/pages/shared-links/share-dialog.test.js (implemented in src/test/js/share-dialog.test.js because vitest only includes src/test/js)

### Implementation for User Story 1

- [X] T022 [P] [US1] Create the minimal holder layout and summary view (job/build display names, number, result, start, duration, description, causes without outbound links) in core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/ (`layout.jelly`, `index.jelly`) (holder pages are rendered in Java by HolderPages, not Jelly, so every output is escaped explicitly and the route set stays closed)
- [X] T023 [P] [US1] Implement console view with annotations and secret masking, bounded streaming via `AnnotatedLargeText`, plain-text `/console.txt` and 5 s refresh script in core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java and core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/console.jelly
- [X] T024 [P] [US1] Implement tests views (results summary and per-case pages) in core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/tests*.jelly with dispatch in SharedLinkRootAction.java
- [X] T025 [US1] Implement the fixed-DTO `/api/json` view (summary plus included sections, ignoring expansion parameters) in core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java and HolderResponse.java (depends on T022–T024)
- [X] T026 [US1] Implement link address building (root URL, or resource root URL when configured, FR-002) in core/src/main/java/jenkins/sharedlinks/SharedLinkService.java (the address always uses the Jenkins root URL: the resource-domain filter only serves static-files)
- [X] T027 [P] [US1] Implement `PageCache` (finished builds only, keyed by build/fragment/locale, 10-minute expiry, 32 MB weight cap, no per-link data in fragments) in core/src/main/java/jenkins/sharedlinks/PageCache.java and use it from the views
- [X] T028 [US1] Implement `BuildSharingActionFactory` (`TransientActionFactory<Run>`, Share entry in sidebar and "⋯" menu) and `POST <build>/share/create` per contracts/sharer-api.md (400/403/409 behaviour, address only in this response) in core/src/main/java/jenkins/sharedlinks/BuildSharingActionFactory.java
- [X] T029 [US1] Create the Share dialog Jelly/JS/SCSS (label, sections, lifetime choices within the maximum, download limit, Copy button) in core/src/main/resources/jenkins/sharedlinks/BuildSharingActionFactory/, src/main/js/pages/shared-links/index.js and src/main/scss/pages/_shared-links.scss
- [X] T030 [P] [US1] Add `CreateShareLinkCommand` (`create-share-link`, options per contracts/cli-and-events.md) in core/src/main/java/hudson/cli/CreateShareLinkCommand.java calling `SharedLinkService.create`, with a CLI test in test/src/test/java/jenkins/sharedlinks/CreateShareLinkCommandTest.java
- [X] T031 [P] [US1] Add English messages and help for US1 views in core/src/main/resources/jenkins/sharedlinks/Messages.properties

**Checkpoint**: US1 is fully functional and independently testable (MVP)

---

## Phase 4: User Story 2 - Revoke, expire and switch off sharing immediately (Priority: P1)

**Goal**: Revocation, expiry, job/folder switch and controller switch take effect on the next holder request; links survive sharer changes and job rename/move, and are removed with their build or job.

**Independent Test**: Create a link, revoke, confirm 410 on the next request; repeat for the job, controller and expiry cases (quickstart scenarios 2 and 8).

### Tests for User Story 2

- [X] T032 [P] [US2] Integration test: revoke, expiry, job and folder switch (off and back on), controller switch, each on the next request across page/console/artifact/JSON/rerun/related in test/src/test/java/jenkins/sharedlinks/RevocationTest.java
- [X] T033 [P] [US2] Lifecycle test: sharer disabled or deleted keeps the link working, build and job deletion remove links, rename and move keep working, restart persistence, lowered maximum clamps expiry in test/src/test/java/jenkins/sharedlinks/LifecycleTest.java

### Implementation for User Story 2

- [X] T034 [US2] Add `revoke` to `SharedLinkService` (no un-revoke, data-model.md `SharedLink.revokedAt`, `SharedLink.revokedBy`, rights per research R5 and FR-036) and the POST endpoint under `<build>/share/revoke` in core/src/main/java/jenkins/sharedlinks/SharedLinkService.java and BuildSharingActionFactory.java
- [X] T035 [US2] Implement `SharedLinkLifecycle` (`ItemListener` for delete and `onLocationChanged` updating the index and data-model.md `SharedLink.visibleJobs`, `RunListener` for build deletion, startup expiry sweep) in core/src/main/java/jenkins/sharedlinks/SharedLinkLifecycle.java
- [X] T036 [US2] Wire the 410 "no longer available" page for GONE and the feature-disabled gate through every dispatch path in SharedLinkRootAction.java and HolderResponse.java
- [X] T037 [P] [US2] Add the job/folder property to the job configuration UI and verify folder inheritance in core/src/main/resources/jenkins/sharedlinks/SharedLinkProperty/config.jelly (register for jobs and folders) (jobs use the property directly; enclosing folders are honoured through a reflective `getProperties()` lookup because folders live in a plugin)

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Share artifacts with a download limit (Priority: P2)

**Goal**: Artifacts download under original names with resume, and the limit counts complete downloads only, without circumvention.

**Independent Test**: Limit 3: three full downloads succeed, the fourth is refused; an interrupt-and-resume counts once (quickstart scenario 3).

### Tests for User Story 3

- [X] T038 [P] [US3] Unit tests for interval-coverage accounting, merging and budget reservation in core/src/test/java/jenkins/sharedlinks/ArtifactCoverageTest.java
- [X] T039 [P] [US3] Integration test: limit exhaustion message, resume counts once, abandoned download counts zero, concurrent/tiny/skip-final-bytes range abuse never yields more than N copies, other sections still work, count survives restart, path traversal and symlink escape refused in test/src/test/java/jenkins/sharedlinks/DownloadsTest.java

### Implementation for User Story 3

- [X] T040 [US3] Implement `ArtifactDownloads` (path confinement with real-path check, Range support, `Content-Disposition: attachment` with original name, `Accept-Ranges: bytes`, per-link/per-file interval set under lock, byte-budget reservation, persist count before releasing final bytes) in core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java for data-model.md `SharedLink.downloadLimit`, `SharedLink.downloadsUsed`, `SharedLink.byteCoverage`
- [X] T041 [US3] Add `/artifacts/` list and `/artifacts/<path>` dispatch and the "downloads have been used" page (LIMIT_USED, Artifacts only) in core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java and core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/artifacts.jelly
- [X] T042 [US3] Serve artifacts from the resource root URL when configured and apply the artifact CSP/sandbox from research R11 in ArtifactDownloads.java
- [X] T043 [P] [US3] Add messages for the limit-used text in core/src/main/resources/jenkins/sharedlinks/Messages.properties

**Checkpoint**: US3 works independently

---

## Phase 6: User Story 4 - Auditor follows related builds (Priority: P2)

**Goal**: Upstream and downstream builds are listed and served under the same link, only if in the chain.

**Independent Test**: Share a build with an upstream and downstream build; both open, a later downstream appears, and an unrelated build is refused as unknown (quickstart scenario 4).

### Tests for User Story 4

- [X] T044 [P] [US4] Unit tests for bounded, cycle-safe chain resolution (depth 10, 100 nodes) in core/src/test/java/jenkins/sharedlinks/RelatedBuildsTest.java (bounded-resolution unit coverage lives in RelatedTest because it needs real builds)
- [X] T045 [P] [US4] Integration test: listing, later downstream appears, edited address to unrelated build gives identical 404, sharing-off job and invisible job excluded, related page never has artifacts or rerun, link without Related refuses in test/src/test/java/jenkins/sharedlinks/RelatedTest.java

### Implementation for User Story 4

- [X] T046 [US4] Implement `RelatedBuilds.compute` (upstream via `Cause.UpstreamCause`, downstream via bounded scan, visited set, filter by `SharedLink.visibleJobs` and job sharing switch) in core/src/main/java/jenkins/sharedlinks/RelatedBuilds.java per data-model.md `Related-build result`, citing data-model.md `SharedLink.visibleJobs`
- [X] T047 [US4] Record the `SharedLink.visibleJobs` snapshot at creation in SharedLinkService.java (depends on T046)
- [X] T048 [US4] Add `/related/<job full name>/<n>/` (plus `console`, `tests`) dispatch with chain-membership check and related list views in SharedLinkRootAction.java and core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/related*.jelly
- [X] T049 [P] [US4] Add short-lived caching of finished chains in RelatedBuilds.java

**Checkpoint**: US4 works independently

---

## Phase 7: User Story 5 - Holder reruns the build (Priority: P2)

**Goal**: Holder presses Run again, with limited parameter edits, and sees only the new build's number and result.

**Independent Test**: Run again with an edited choice parameter queues a build with the edit and cause (quickstart scenario 5).

### Tests for User Story 5

- [X] T050 [P] [US5] Integration test: string/choice edits, invalid choice rejected, other and sensitive parameters kept and never shown, cause visible, status shows number and result only, refused when revoked/expired/off/disabled job, one pending, daily limit gives 429, no rerun on related pages, GET does not trigger in test/src/test/java/jenkins/sharedlinks/RerunTest.java

### Implementation for User Story 5

- [X] T051 [P] [US5] Implement `SharedLinkCause` (description "Started through shared link '<label>' (created by <sharer>)") in core/src/main/java/jenkins/sharedlinks/SharedLinkCause.java per data-model.md `SharedLinkCause`
- [X] T052 [US5] Implement `RerunSupport` (parameter merge rules, choice validation, abuse limits stored in data-model.md `SharedLink.rerunState`, `SharedLinkSettings.rerunPerDay`, queue via `ParameterizedJobMixIn`) in core/src/main/java/jenkins/sharedlinks/RerunSupport.java
- [X] T053 [US5] Add `POST /rerun` (form content type only) and `GET /rerun/status` plus the Run again form view in SharedLinkRootAction.java and core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/rerun.jelly
- [X] T054 [US5] Add a `CrumbExclusion` limited to `/share/<id>/rerun` in core/src/main/java/jenkins/sharedlinks/SharedLinkCrumbExclusion.java
- [X] T055 [P] [US5] Add the status-polling script for the rerun fragment in src/main/js/pages/shared-links/rerun-status.js

**Checkpoint**: US5 works independently

---

## Phase 8: User Story 6 - Send the link from Jenkins (Priority: P3)

**Goal**: Deliver by email or chat webhook, with safe destinations, Send test, recents, send-when-finished and retries.

**Independent Test**: Chat destination on a local test server: Send test shows the response, the card arrives, a failing endpoint is retried and shown (quickstart scenario 6).

### Tests for User Story 6

- [X] T056 [P] [US6] Unit tests for URL validation, IP classification, allowlist, redirect re-validation and masking in core/src/test/java/jenkins/sharedlinks/SafeWebhookClientTest.java
- [X] T057 [P] [US6] Integration test: disallowed destinations make no connection (SC-011), test endpoint output as plain text, proxy used, redirect handling, retries at 1/5/15 min, send-when-finished including aborted and skipped when revoked, recents last five, email option absent without Mailer in test/src/test/java/jenkins/sharedlinks/DeliveryTest.java

### Implementation for User Story 6

- [X] T058 [P] [US6] Implement `SafeWebhookClient` (HTTPS only, allowlist defaults and admin hosts, resolved-IP checks and connect to checked address, manual redirects max 3 re-validated, proxy, 30 s timeout, per-user rate limit) in core/src/main/java/jenkins/sharedlinks/delivery/SafeWebhookClient.java
- [X] T059 [P] [US6] Implement `ChatCardFormatter` for Slack, Teams, Mattermost, Google Chat in core/src/main/java/jenkins/sharedlinks/delivery/ChatCardFormatter.java
- [X] T060 [P] [US6] Implement `EmailSender` (reflective Mailer use, recipient limit from data-model.md `SharedLinkSettings.emailRecipientLimit`) in core/src/main/java/jenkins/sharedlinks/delivery/EmailSender.java
- [X] T061 [P] [US6] Implement `RecentDestinations` UserProperty (last five, masked display, encrypted URL) in core/src/main/java/jenkins/sharedlinks/delivery/RecentDestinations.java per data-model.md `RecentDestinations`
- [X] T062 [US6] Implement `DeliveryService` (immediate and WAITING_FOR_BUILD, retry schedule on `Timer`, sanitised failures with no URL, audit calls) in core/src/main/java/jenkins/sharedlinks/delivery/DeliveryService.java (depends on T058–T061)
- [X] T063 [US6] Hook delivery into create and add the finish trigger in SharedLinkService.java and SharedLinkLifecycle.java (`RunListener.onCompleted`)
- [X] T064 [US6] Add `test-webhook` endpoint and delivery fields/Send test/recents UI to the dialog in BuildSharingActionFactory.java, core/src/main/resources/jenkins/sharedlinks/BuildSharingActionFactory/ and src/main/js/pages/shared-links/index.js

**Checkpoint**: US6 works independently

---

## Phase 9: User Story 7 - Manage links (Priority: P3)

**Goal**: Build link lists, extend, share again, job tab and admin listing with bulk revoke.

**Independent Test**: Links by two users list correctly for sharer, job owner and admin, and permissions are enforced (quickstart scenario 7).

### Tests for User Story 7

- [X] T065 [P] [US7] Integration test: list contents never show addresses, extend capped at max from today, share again new id and label, non-owner denied, job owner revokes any, admin filters and bulk revoke in test/src/test/java/jenkins/sharedlinks/ManagementTest.java

### Implementation for User Story 7

- [X] T066 [US7] Add `extend` and `duplicate` to `SharedLinkService` and their POST endpoints (see contracts/sharer-api.md) in SharedLinkService.java and BuildSharingActionFactory.java, honouring data-model.md `SharedLink.lastExtendedAt`
- [X] T067 [P] [US7] Create the live-link list view on the build page (label, sections, sharer, expiry, downloads, views, delivery status, `ref`) in core/src/main/resources/jenkins/sharedlinks/BuildSharingActionFactory/
- [X] T068 [P] [US7] Implement `JobSharedLinksAction` ("Shared links" tab, `Item.CONFIGURE`, Revoke) in core/src/main/java/jenkins/sharedlinks/JobSharedLinksAction.java and its Jelly view
- [X] T069 [P] [US7] Implement `SharedLinksManagementLink` (`Jenkins.ADMINISTER`, list all, filters job/sharer/expiry, bulk revoke) in core/src/main/java/jenkins/sharedlinks/SharedLinksManagementLink.java and its Jelly view
- [X] T070 [US7] Count views per page load in SharedLinkRootAction.java and expose delivery status/failures in the lists

**Checkpoint**: US7 works independently

---

## Phase 10: User Story 8 - Administrator and job-owner controls (Priority: P3)

**Goal**: Admin settings and job-owner controls drive the dialog and existing links.

**Independent Test**: Change each setting and verify dialog options and existing links react (quickstart scenario 7).

### Tests for User Story 8

- [X] T071 [P] [US8] Integration test: section off controller-wide hides it and stops serving, 7-day maximum limits choices, read no longer implies share removes the Share entry, feature off hides Share and refuses creation by REST and CLI, default-off on upgrade and startup flag in test/src/test/java/jenkins/sharedlinks/AdminSettingsTest.java

### Implementation for User Story 8

- [X] T072 [US8] Add the settings form (`config.jelly`, validation for data-model.md `SharedLinkSettings.maxLifetimeDays`, host list) in core/src/main/resources/jenkins/sharedlinks/SharedLinkSettings/ and show it on the admin page from T069
- [X] T073 [US8] Make the dialog and `SharedLinkService.create` respect enabled sections, maximum and `readImpliesShare` in SharedLinkService.java and BuildSharingActionFactory.java
- [X] T074 [P] [US8] Implement `SharedLinkTelemetry` (weekly links, sections, delivery type, opened ratio) in core/src/main/java/jenkins/telemetry/impl/SharedLinkTelemetry.java

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T075 [P] Add `Messages_*.properties` for the first 8 supported languages for holder pages and dialog in core/src/main/resources/jenkins/sharedlinks/ (FR-013a)
- [X] T076 [P] Performance test: 40 links on one finished build, p95 under 1 s and `PageCache` under 64 MB, in test/src/test/java/jenkins/sharedlinks/PerformanceTest.java
- [ ] T077 [P] Add `@since TODO` and `@Restricted(NoExternalUse.class)` markers across the package and run the project's formatting/checkstyle/spotbugs build for core
- [ ] T078 [P] Run all Java and `yarn test` suites and fix regressions
- [ ] T079 Run the quickstart.md manual scenarios 1–8 and confirm no leaks (SC-002)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup, blocks all stories
- **User Stories (Phases 3–10)**: after Foundational. Priority order: US1, US2 (P1), then US3–US5 (P2), then US6–US8 (P3)
- **Polish (Phase 11)**: after the desired stories

### User Story Dependencies

- **US1**: only Foundational. MVP.
- **US2**: only Foundational (T034 builds on the endpoint class from T028, so run after US1 in a single stream)
- **US3, US4, US5**: Foundational plus the root action from US1 (T022–T025). Independent of each other.
- **US6**: needs T028 (create) and T035 (lifecycle listener)
- **US7**: needs T028 and T034
- **US8**: needs T028 and T069

### Within Each Story

Tests first (they should fail), then models, services, endpoints, views.

### Parallel Opportunities

- Setup T002–T004; Foundational T006–T008, T010, T012, T013, T016, T017
- US1 T018–T021 and T022–T024, T027, T030, T031
- After US1, US3/US4/US5 can proceed in parallel
- US6: T058–T061 in parallel; US7: T067–T069 in parallel

## Parallel Example: User Story 1

```bash
Task: "Tamper/expansion matrix test in test/src/test/java/jenkins/sharedlinks/TamperTest.java"
Task: "Holder page test in test/src/test/java/jenkins/sharedlinks/HolderPageTest.java"
Task: "Summary view in core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/"
Task: "Tests views in core/src/main/resources/jenkins/sharedlinks/SharedLinkRootAction/tests*.jelly"
```

## Implementation Strategy

### MVP First

1. Phase 1 and 2
2. Phase 3 (US1), then validate independently
3. Phase 4 (US2): both P1 stories are needed before any release, since links without revocation are a security regression

### Incremental Delivery

Add US3, US4, US5 (P2) one at a time, then US6–US8 (P3), testing each independently. Polish last.

## Implementation Notes

- T077-T079 stay open: the environment has no JDK, Maven or node_modules, so nothing could be compiled or run. The Java was parsed for syntax only and checked by hand against the existing APIs.
- Pending deliveries keep the link address in memory only (never persisted), so they do not survive a restart and are marked failed.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- SharedLinkRootAction.java, SharedLinkService.java and BuildSharingActionFactory.java are touched by several stories. Tasks that edit them are not marked [P].
- The plan says data-model.md is the canonical source for field constraints; tasks cite it instead of restating.
