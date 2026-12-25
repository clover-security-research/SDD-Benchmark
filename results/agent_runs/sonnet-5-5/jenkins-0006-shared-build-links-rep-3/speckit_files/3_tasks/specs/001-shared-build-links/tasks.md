---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md, spec.md, research.md (R-1…R-18), data-model.md, contracts/ (http-endpoints.md, rest-and-cli.md, extension-points.md), quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) requires test-first work for the security-critical paths (state check, scope, download counting, SSRF), and the spec's success criteria (SC-002/003/004) are only verifiable by tests. Write each story's tests first and confirm they fail before implementing.

**Organization**: Grouped by user story (US1–US8) so each can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1…US8, from spec.md
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of repeating them.

## Path Conventions

Jenkins core multi-module Maven project (plan.md → Project Structure):

- Production code: `core/src/main/java/jenkins/share/` (abbrev. `J/` below), `core/src/main/java/hudson/cli/`
- Views and messages: `core/src/main/resources/jenkins/share/` (abbrev. `R/`)
- Frontend: `src/main/js/share/`, `src/main/scss/`; Vitest: `src/test/js/share/`
- Integration tests (`JenkinsRule`): `test/src/test/java/jenkins/share/` (abbrev. `IT/`)
- Unit tests: `core/src/test/java/jenkins/share/` (abbrev. `UT/`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and build wiring

- [ ] T001 Create the package skeleton `core/src/main/java/jenkins/share/` (with `package-info.java` marking internals `@Restricted(NoExternalUse.class)`), the `delivery/` subpackage, `core/src/main/resources/jenkins/share/Messages.properties`, and test directories `test/src/test/java/jenkins/share/`, `core/src/test/java/jenkins/share/`, `src/test/js/share/`
- [ ] T002 [P] Register a webpack entry for the share dialog/holder page script in `src/main/js/share/index.js` (plus the entry config in the repository's webpack config) and an empty holder stylesheet `src/main/scss/share/holder.scss` wired into the SCSS build
- [ ] T003 [P] Add shared test helpers in `test/src/test/java/jenkins/share/ShareTestSupport.java` (create a job/build, create a link through the service, anonymous `WebClient` with no session, security realm with a sharer, a job owner and an admin)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The record, store, permission, settings and state check that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests (write first, must fail)

- [ ] T004 [P] Unit tests for id generation and reference: 256-bit URL-safe id, only a SHA-256 hash is kept, `ref` is derived as in `data-model.md` `ShareLink.idHash` and `ShareLink.ref` in `core/src/test/java/jenkins/share/ShareLinkIdTest.java`
- [ ] T005 [P] Unit tests for effective expiry and state evaluation (unknown → not found; revoked, expired, lowered maximum, feature off, sharing off → gone) per `data-model.md` `ShareLink.expiresAt` and the state transitions section, in `core/src/test/java/jenkins/share/ShareLinkStateTest.java`
- [ ] T006 [P] Integration test for persistence: links, counters and revocation survive a restart (`RealJenkinsRule` or `@LocalData`) in `test/src/test/java/jenkins/share/ShareLinkStoreTest.java`

### Implementation

- [ ] T007 [P] Create enum `ShareSection` (CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN; Summary implicit) with localised display names in `core/src/main/java/jenkins/share/ShareSection.java`
- [ ] T008 [P] Create the `ShareLink` persisted entity with the fields in data-model.md; honour the constraints of `data-model.md` `ShareLink.label`, `ShareLink.sections`, `ShareLink.expiresAt`, `ShareLink.downloadLimit`, `ShareLink.downloadsUsed`, `ShareLink.creator` and `ShareLink.revoked`; store `viewCount` lazily and keep `creator` as text only, in `core/src/main/java/jenkins/share/ShareLink.java`
- [ ] T009 [P] Create `CoverageEntry` (data-model.md `CoverageEntry.length`, `CoverageEntry.fingerprint`, `CoverageEntry.intervals`, `CoverageEntry.inFlightClaims`) and `DeliveryRecord` (data-model.md `DeliveryRecord.type`, `DeliveryRecord.destination`, `DeliveryRecord.status`, `DeliveryRecord.attempts`) as XStream-serialisable classes in `core/src/main/java/jenkins/share/CoverageEntry.java` and `core/src/main/java/jenkins/share/delivery/DeliveryRecord.java`
- [ ] T010 Create `ShareLinkStore`: one XML file per link under `$JENKINS_HOME/share-links/<sha256(id)>.xml` via `XmlFile` (atomic write), startup-built idHash index, per-link lock striping, persist-before-return for revocation (R-3, R-4), in `core/src/main/java/jenkins/share/ShareLinkStore.java` (depends on T008, T009)
- [ ] T011 Create the `ShareLinks` `GlobalConfiguration` (`jenkins.share.ShareLinks.xml`) with settings `enabled`, `maxLifetimeDays`, `enabledSections`, `destinationAllowlist`, `rerunMaxOutstanding`, `rerunPerDay`, `sharingOff`, `settingsVersion`, honouring the ranges/defaults of `data-model.md` `ShareLinks.maxLifetimeDays`, `ShareLinks.rerunMaxOutstanding` and `ShareLinks.rerunPerDay`; implement the `-Djenkins.share.ShareLinks.enabled` override and the upgrade-off/new-install-on default (R-18, FR-044); `settingsVersion` bumps on every change, in `core/src/main/java/jenkins/share/ShareLinks.java` (depends on T010)
- [ ] T012 Define the SHARE permission (`ShareLinks.SHARE`/`Item.SHARE` per contracts/extension-points.md, implied by `Item.READ`, scope ITEM, removable in the matrix; R-16) with its message keys in `core/src/main/java/jenkins/share/ShareLinks.java` and `core/src/main/resources/jenkins/share/Messages.properties` (depends on T011)
- [ ] T013 Create `ShareLinkState` (ACTIVE / GONE with reason; effective expiry = min(`expiresAt`, `createdAt` + current maximum) per `data-model.md` `ShareLink.expiresAt`; walks job and parent-folder sharing-off switches) as the single place implementing FR-015/FR-023, in `core/src/main/java/jenkins/share/ShareLinkState.java` (depends on T011)
- [ ] T014 Create `ShareLinkService` as the single funnel for create / extend / revoke / share-again with all validation from the data-model Validation paragraph and `data-model.md` `ShareLink.label`, `ShareLink.sections`, `ShareLink.expiresAt`, `ShareLink.downloadLimit`; snapshot `ShareLink.readableJobs` at creation; custom date = end of day in controller zone; emit INFO logs with `ref` only (FR-047, R-16), in `core/src/main/java/jenkins/share/ShareLinkService.java` (depends on T010–T013)
- [ ] T015 [P] Create the `ShareLinkListener` `ExtensionPoint` and `ShareLinkEvent` (job, build, sharer, sections, non-secret `ref` only; contracts/extension-points.md) in `core/src/main/java/jenkins/share/ShareLinkListener.java`
- [ ] T016 Create `ShareLifecycleListener` (`ItemListener`/`RunListener`): delete links on build/job deletion, update `jobFullName` on rename/move including nested folder prefixes and the `sharingOff` keys (FR-026, R-5), in `core/src/main/java/jenkins/share/ShareLifecycleListener.java` (depends on T010, T011)
- [ ] T017 Create the root action `ShareRootAction` (`UnprotectedRootAction`, urlName `share`) whose `getDynamic(id)` hashes the id, looks it up, runs `ShareLinkState` before anything else, returns 404/410 responses with the "gone" page, and sets `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` on every response; Stapler exposes only `ShareLinkView` (FR-013–016, R-2), in `core/src/main/java/jenkins/share/ShareRootAction.java` with the gone page at `core/src/main/resources/jenkins/share/ShareRootAction/gone.jelly` (depends on T013)
- [ ] T018 Run T004–T006 and fix until they pass; add a `JenkinsRule` check that unknown ids give 404, and that an unguessable-id lookup uses the hash index, in `test/src/test/java/jenkins/share/ShareRootActionStateTest.java`

**Checkpoint**: Foundation ready; user story work can begin

---

## Phase 3: User Story 1 - Share one build through an expiring link (Priority: P1) 🎯 MVP

**Goal**: A sharer creates a link from the build page; an account-less holder sees Summary plus chosen sections, as HTML and JSON, with Copy and live console refresh.

**Independent Test**: Create a link for a finished build with only Console; in a session-less client Summary and console load, Tests/Artifacts/Related/Run again return 404, and no other job, build or page is reachable.

### Tests for User Story 1 (write first, must fail)

- [ ] T019 [P] [US1] Integration test for scope: only Summary + chosen sections served; excluded sections 404 in page, JSON and error pages; edited addresses, `../`, Stapler traversal (`/share/<id>/run/`, `/job/…`, `/api/json` of other objects) all 404; no login prompt/sidebar/search markup (FR-002, FR-006, FR-014, FR-016, SC-002) in `test/src/test/java/jenkins/share/ShareScopeTest.java`
- [ ] T020 [P] [US1] Integration test for REST/dialog-equivalent creation, validation (empty label, past/over-max date, section not applicable, no SHARE permission → 403, not visible → 404), resource-root URL building and JSON equals page content (FR-001, FR-003, FR-008, FR-011) in `test/src/test/java/jenkins/share/ShareCreateTest.java`
- [ ] T021 [P] [US1] Integration test for console: annotated and masked output matches build page, plain-text download, progressive endpoint, running build refreshes and stops when finished (FR-007, FR-009) in `test/src/test/java/jenkins/share/ShareConsoleTest.java`
- [ ] T022 [P] [US1] Vitest for dialog (grey-out with explanation, Copy button, validation) and holder poller (5 s, stops when no more data) in `src/test/js/share/dialog.test.js` and `src/test/js/share/holder.test.js`

### Implementation for User Story 1

- [ ] T023 [US1] Create `ShareLinkView` with a fixed set of Stapler-visible methods per section (summary page, `api/json`), never returning `Run`/`Job` objects; secret parameters omitted (R-2, FR-008, FR-035), in `core/src/main/java/jenkins/share/ShareLinkView.java` (depends on T017)
- [ ] T024 [P] [US1] Create the holder layout (no sidebar, breadcrumb, search or login; theme-neutral; works without JS) and Summary page (job/build names, result, start, duration, description, causes) in `core/src/main/resources/jenkins/share/ShareLinkView/index.jelly` and `core/src/main/resources/jenkins/share/ShareLinkView/holderLayout.jelly`, styles in `src/main/scss/share/holder.scss`
- [ ] T025 [US1] Implement the Console section (`/console`, `/console/text`, `/console/progressive`) streaming through `AnnotatedLargeText` with the build page's annotators and masking and no buffering (R-7, FR-009) in `core/src/main/java/jenkins/share/ShareLinkView.java` and `core/src/main/resources/jenkins/share/ShareLinkView/console.jelly` (depends on T023)
- [ ] T026 [US1] Implement the Tests section (`/tests/`, per-case pages) by rendering the test result data through allowlisted, link-owned views in `core/src/main/java/jenkins/share/ShareLinkView.java` and `core/src/main/resources/jenkins/share/ShareLinkView/tests.jelly` (depends on T023)
- [ ] T027 [US1] Implement the section applicability check (tests exist, archived artifacts, job buildable, related builds exist, section enabled controller-wide) with one-line explanations, shared by dialog, REST and CLI, in `core/src/main/java/jenkins/share/ShareSection.java` and `ShareLinkService.java` (depends on T014)
- [ ] T028 [US1] Create `ShareBuildAction` (build page sidebar "Share" task and "⋯" menu; permission SHARE; `POST <build URL>/share/create` per contracts/rest-and-cli.md, `days` XOR `expires`; returns `url`, `ref`, `expiresAt`) in `core/src/main/java/jenkins/share/ShareBuildAction.java`, registered via a `TransientActionFactory` (depends on T014, T027)
- [ ] T029 [P] [US1] Create the dialog Jelly/JS (label, sections with explanations, lifetime choices 1/7/14/30/custom, download limit, privacy warning that Summary shows causes, Copy button) in `core/src/main/resources/jenkins/share/ShareBuildAction/sidepanel.jelly`, `.../dialog.jelly` and `src/main/js/share/dialog.js` (depends on T002)
- [ ] T030 [P] [US1] Add the holder-page console poller (5 s, stop on finish) and Copy helper in `src/main/js/share/holder.js`
- [ ] T031 [US1] Create the URL builder using the resource root URL when `ResourceDomainConfiguration` is configured, else the root URL, in `core/src/main/java/jenkins/share/ShareLinkService.java` (FR-003)
- [ ] T032 [US1] Add a short-lived response cache for finished-build JSON/console tail keyed by (link ref, section set, `ShareLinks.settingsVersion`, path), bounded LRU, consulted only after the state check (R-6, FR-015/016), in `core/src/main/java/jenkins/share/ShareLinkView.java` or a helper `core/src/main/java/jenkins/share/ShareCache.java`
- [ ] T033 [US1] Add message keys for all holder and dialog strings in `core/src/main/resources/jenkins/share/Messages.properties` and make T019–T022 pass

**Checkpoint**: US1 works alone and is the MVP

---

## Phase 4: User Story 2 - Revoke, expire and switch off sharing immediately (Priority: P1)

**Goal**: Revocation, expiry and the job/folder/controller switches take effect on the next request, even with caches.

**Independent Test**: Create a link, confirm it works, revoke it and request again; repeat for expiry, job off, folder off, controller off, lowered maximum and a disabled sharer.

### Tests for User Story 2 (write first, must fail)

- [ ] T034 [P] [US2] [US2] Integration test: revoke, expiry (with a mocked clock), job off/on, folder off/on, controller off/on, lowered maximum, each returning the "gone" page on every endpoint (page, console, JSON, artifacts, related, rerun) on the next request; unknown id gives "not found" (US2 scenarios 1–5, 8; SC-003) in `test/src/test/java/jenkins/share/ShareGoneTest.java`
- [ ] T035 [P] [US2] [US2] Integration test: a page cached just before revocation returns "gone"; links with different sections or settings on the same build never see each other's cached content (FR-016, SC-003) in `test/src/test/java/jenkins/share/ShareCacheIsolationTest.java`
- [ ] T036 [P] [US2] [US2] Integration test: links keep working when the sharer is disabled, deleted from the security realm or loses all permissions (FR-024, SC-008) in `test/src/test/java/jenkins/share/ShareSharerIndependenceTest.java`

### Implementation for User Story 2

- [ ] T037 [US2] [US2] Implement `ShareLinkService.revoke` (persist before return, record who and when per `data-model.md` `ShareLink.revoked`) and extend (new expiry ≤ maximum from today per `data-model.md` `ShareLink.expiresAt`) in `core/src/main/java/jenkins/share/ShareLinkService.java`
- [ ] T038 [P] [US2] [US2] Create `ShareOffProperty` (`JobProperty`) with config UI in `core/src/main/java/jenkins/share/ShareOffProperty.java` and `core/src/main/resources/jenkins/share/ShareOffProperty/config.jelly`
- [ ] T039 [US2] [US2] Create `ShareSettingsAction` (job/folder "Sharing" sidebar action, `Item.CONFIGURE`, `POST <job>/shareSettings/toggle`) storing folder/job off-switches by full name in `ShareLinks.sharingOff` (R-9), in `core/src/main/java/jenkins/share/ShareSettingsAction.java` and views under `core/src/main/resources/jenkins/share/ShareSettingsAction/` (depends on T011, T038)
- [ ] T040 [US2] [US2] Extend `ShareLinkState` to evaluate the job-property switch, folder switches up the parent chain and the controller switch, and ensure no cache path bypasses it, in `core/src/main/java/jenkins/share/ShareLinkState.java` (depends on T038, T039)
- [ ] T041 [US2] [US2] Verify no log, event or exception message contains the link id (use `ref`) across `ShareRootAction`, `ShareLinkView` and the service (FR-005, SC-009); fix any hit in `core/src/main/java/jenkins/share/`
- [ ] T042 [US2] [US2] Make T034–T036 pass

**Checkpoint**: US1 and US2 are independently verifiable; the security baseline is complete

---

## Phase 5: User Story 7 - Manage links (Priority: P2)

**Goal**: Build-page link list, job "Shared links" tab, admin list with filters and bulk revoke, plus the CLI.

**Independent Test**: Two users on two jobs create links; each role sees and revokes exactly what is allowed; admin filters and bulk revoke work; CLI creates a link.

### Tests for User Story 7 (write first, must fail)

- [ ] T043 [P] [US7] [US7] Integration test of the permissions matrix: sharer, other SHARE user, job owner, admin for list, extend, revoke, share again; no ids shown to users who cannot see the link (US7 scenarios 1–4, FR-045) in `test/src/test/java/jenkins/share/ShareManagementPermissionsTest.java`
- [ ] T044 [P] [US7] [US7] Integration test for the CLI `create-share-link` (success URL on stdout, validation and permission failures on stderr with non-zero exit) in `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java`
- [ ] T045 [P] [US7] [US7] Integration test: deleting a build or job deletes its links; rename/move keeps them working (FR-026, US4-7 prerequisite) in `test/src/test/java/jenkins/share/ShareLifecycleTest.java`

### Implementation for User Story 7

- [ ] T046 [US7] [US7] Add the link list on the build page (label, sections, sharer, expiry, downloads used, view count, delivery status) with Extend / Share again / Revoke, plus `POST <build>/share/<ref>/extend|revoke|shareAgain` and `GET <build>/share/api/json` per contracts/rest-and-cli.md, in `core/src/main/java/jenkins/share/ShareBuildAction.java` and `core/src/main/resources/jenkins/share/ShareBuildAction/index.jelly`
- [ ] T047 [P] [US7] [US7] Create `ShareJobAction` ("Shared links" tab, `Item.CONFIGURE`, `POST <job>/sharedLinks/<ref>/revoke`) in `core/src/main/java/jenkins/share/ShareJobAction.java` and `core/src/main/resources/jenkins/share/ShareJobAction/index.jelly`
- [ ] T048 [P] [US7] [US7] Create `ShareManagementLink` (Manage Jenkins → Shared Build Links, `Jenkins.ADMINISTER`) listing all links with job/sharer/expiry filters, bulk revoke (`POST <root>/manage/shared-build-links/bulkRevoke`) and the settings form for `ShareLinks` (enable, maximum lifetime, section switches, allowlist, rerun limits; ranges per `data-model.md` `ShareLinks.maxLifetimeDays`, `ShareLinks.rerunMaxOutstanding`, `ShareLinks.rerunPerDay`) in `core/src/main/java/jenkins/share/ShareManagementLink.java` and `core/src/main/resources/jenkins/share/ShareManagementLink/index.jelly`
- [ ] T049 [P] [US7] [US7] Create `CreateShareLinkCommand` (`create-share-link JOB BUILD --label --sections [--days | --until] [--download-limit]`) calling `ShareLinkService` and requiring `Item.READ` + SHARE, with help text, in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` and `core/src/main/resources/hudson/cli/CreateShareLinkCommand/help.properties`
- [ ] T050 [US7] [US7] Emit `ShareLinkListener` events and INFO logs for create/extend/revoke (job, build, sharer, sections, `ref` only; FR-047) from `ShareLinkService` in `core/src/main/java/jenkins/share/ShareLinkService.java`
- [ ] T051 [US7] [US7] Make T043–T045 pass

---

## Phase 6: User Story 8 - Administer the feature (Priority: P2)

**Goal**: Controller-wide enable switch, maximum lifetime, per-section switches and the permission toggle are honoured everywhere.

**Independent Test**: Toggle each setting and confirm dialog, REST and CLI all honour it and existing links change accordingly.

### Tests for User Story 8 (write first, must fail)

- [ ] T052 [P] [US8] [US8] Integration test: a controller-wide section off is not offered by dialog/REST/CLI and stops being exposed on existing links; maximum 14 days refuses 30; feature off hides Share and returns "gone"; with SHARE no longer implied by READ only explicit holders can share; startup flag and upgrade/new-install defaults (US8 scenarios 1–4, FR-044, R-18) in `test/src/test/java/jenkins/share/ShareAdminSettingsTest.java`

### Implementation for User Story 8

- [ ] T053 [US8] [US8] Enforce `ShareLinks.enabledSections` and `ShareLinks.enabled` in `ShareLinkService` validation, `ShareBuildAction` visibility, and `ShareLinkView` section checks in `core/src/main/java/jenkins/share/ShareLinkService.java`, `ShareBuildAction.java` and `ShareLinkView.java`
- [ ] T054 [US8] [US8] Enforce `ShareLinks.maxLifetimeDays` at creation, extension and request time (existing links capped at creation + new maximum) with clear messages in `core/src/main/java/jenkins/share/ShareLinkService.java` and `ShareLinkState.java`
- [ ] T055 [US8] [US8] Implement first-run default detection (existing home vs new install; version gate 2.545) and the system-property override in `core/src/main/java/jenkins/share/ShareLinks.java`
- [ ] T056 [US8] [US8] Make T052 pass

---

## Phase 7: User Story 3 - Limited artifact downloads (Priority: P2)

**Goal**: Artifacts download under their original names with range support; the limit counts whole-file delivery by cumulative byte coverage under concurrency.

**Independent Test**: Link with Artifacts and limit 3: three complete downloads succeed, the fourth is refused with the specified message and Console still works; interrupt-and-resume uses one.

### Tests for User Story 3 (write first, must fail)

- [ ] T057 [P] [US3] [US3] Unit tests for `DownloadLedger`: interval merging, whole coverage increments once then resets, resume counts once, abandoned counts zero, split-range and repeated near-complete patterns cannot exceed the limit, file fingerprint change resets coverage, concurrent claims never exceed `data-model.md` `ShareLink.downloadLimit` (SC-004) in `core/src/test/java/jenkins/share/DownloadLedgerTest.java`
- [ ] T058 [P] [US3] [US3] Integration test: artifact list, original file name, `Range` responses with only the requested part on a large sparse file, exact refusal message once `ShareLink.downloadsUsed` reaches the limit while Console keeps working, parallel downloads with limit 1, HTML artifact served as attachment with sandbox CSP (US3 scenarios 1–8, FR-027–031) in `test/src/test/java/jenkins/share/ShareArtifactTest.java`

### Implementation for User Story 3

- [ ] T059 [US3] [US3] Implement `DownloadLedger` operating on `CoverageEntry` under the per-link lock: claim before streaming, record bytes written, merge intervals, count and clear on full coverage, release claims on abort, never exceed the limit including in-flight claims (R-10) in `core/src/main/java/jenkins/share/DownloadLedger.java` (depends on T009, T010)
- [ ] T060 [US3] [US3] Implement `ShareArtifactServer` (list, safe path resolution inside the build's artifact dir, `Content-Disposition: attachment; filename*=UTF-8''…`, sandbox CSP, `Range`/`206`, streaming, ledger integration; R-8) in `core/src/main/java/jenkins/share/ShareArtifactServer.java` (depends on T059)
- [ ] T061 [US3] [US3] Add the `/artifacts/` routes to `ShareLinkView` and the artifact list view showing downloads used/remaining and the exact "This link's downloads have been used. Ask the sender for a new link." message, in `core/src/main/java/jenkins/share/ShareLinkView.java` and `core/src/main/resources/jenkins/share/ShareLinkView/artifacts.jelly`
- [ ] T062 [US3] [US3] Support the resource-domain redirect with a signed, link-scoped, short-lived token validated against the link state on every request (R-8) in `core/src/main/java/jenkins/share/ShareArtifactServer.java`
- [ ] T063 [US3] [US3] Add the download-limit control (1/3/5/10/unlimited, only with Artifacts per `data-model.md` `ShareLink.downloadLimit`) to the dialog in `core/src/main/resources/jenkins/share/ShareBuildAction/dialog.jelly` and `src/main/js/share/dialog.js`; log download counts at FINE (FR-047)
- [ ] T064 [US3] [US3] Make T057–T058 pass

---

## Phase 8: User Story 4 - Related builds for auditors (Priority: P2)

**Goal**: Upstream chain and downstream builds listed and viewable under the same link, strictly chain-verified.

**Independent Test**: Share a release build with Related, Console and Artifacts; walk to the downstream scan and deploy; no Artifacts/Run again on related pages; an out-of-chain build 404s.

### Tests for User Story 4 (write first, must fail)

- [ ] T065 [P] [US4] [US4] Unit tests for chain computation: recursive upstream, cycle guard, depth cap 50, downstream from upstream causes, filtering by `data-model.md` `ShareLink.readableJobs` and sharing-off in `core/src/test/java/jenkins/share/RelatedBuildsTest.java`
- [ ] T066 [P] [US4] [US4] Integration test for US4 scenarios 1–7: list content, later-appearing downstream, no Artifacts/limits/Rerun on related pages (endpoints refused), out-of-chain address 404 even if the job exists, sharing-off job excluded, unreadable-at-creation job excluded, folder full names and rename/move in `test/src/test/java/jenkins/share/ShareRelatedTest.java`

### Implementation for User Story 4

- [ ] T067 [US4] [US4] Implement `RelatedBuilds` (compute upstream/downstream at view time; membership check used for both listing and serving; filters by `readableJobs` and sharing switches; R-12) in `core/src/main/java/jenkins/share/RelatedBuilds.java`
- [ ] T068 [US4] [US4] Add `/related/` and `/related/<job full name>/<number>/…` routes to a related-page view object (Summary, Console/Tests when included, own Related list; Artifacts, downloads and rerun refused) in `core/src/main/java/jenkins/share/ShareLinkView.java` (or `ShareRelatedView.java`) and `core/src/main/resources/jenkins/share/ShareLinkView/related.jelly` (depends on T067)
- [ ] T069 [US4] [US4] Reuse the console/tests rendering from US1 for related builds without exposing the related `Run` object (T025, T026) and confirm no routing path reaches it
- [ ] T070 [US4] [US4] Make T065–T066 pass

---

## Phase 9: User Story 5 - Run again by an external vendor (Priority: P3)

**Goal**: A holder can queue a new build with edited string/choice parameters; secrets carried but never shown; limits and minimal CSRF exemption.

**Independent Test**: With a parameterised job, edit a choice parameter, click Run again; the queued build has edited and unchanged parameters, the cause text, and the holder sees progress; button absent on related pages or without Re-run.

### Tests for User Story 5 (write first, must fail)

- [ ] T071 [P] [US5] [US5] Integration test for parameters (edited string/choice, other types and password values carried unchanged, invalid choice → 400, nothing queued), cause text, status-only progress, disabled job → 409, rerun refused on related pages and without Re-run, no crumb accepted only at this endpoint (US5 scenarios 1–6, 8) in `test/src/test/java/jenkins/share/ShareRerunTest.java`
- [ ] T072 [P] [US5] [US5] Integration test for limits: second concurrent rerun refused, daily cap (`data-model.md` `ShareLinks.rerunMaxOutstanding`, `ShareLinks.rerunPerDay`), clear 429 message, counters persisted in the link's `rerun` record, in `test/src/test/java/jenkins/share/ShareRerunLimitsTest.java`

### Implementation for User Story 5

- [ ] T073 [P] [US5] [US5] Create `ShareLinkCause` with `label` and `sharer` and description "Started through shared link '<label>' (created by <sharer>)" in `core/src/main/java/jenkins/share/ShareLinkCause.java` and `core/src/main/resources/jenkins/share/ShareLinkCause/description.jelly`
- [ ] T074 [US5] [US5] Implement `RerunHandler` (`POST /rerun`, string/choice overrides only, choice validated against `ChoiceParameterDefinition`, others and `PasswordParameterValue` kept, schedule via `Queue.schedule2` with `CauseAction(new ShareLinkCause(...))`, limit tracking, status codes per contracts/http-endpoints.md; R-11) in `core/src/main/java/jenkins/share/RerunHandler.java`
- [ ] T075 [US5] [US5] Add `CrumbExclusion` limited to `/share/<id>/rerun` of the shared build's own page, never related paths (FR-036), in `core/src/main/java/jenkins/share/RerunHandler.java`
- [ ] T076 [US5] [US5] Add the Run again form (editable string/choice parameters; secrets omitted from form and JSON) and `GET /rerun/status` returning `{number, result}` only, plus the status poller, in `core/src/main/java/jenkins/share/ShareLinkView.java`, `core/src/main/resources/jenkins/share/ShareLinkView/rerun.jelly` and `src/main/js/share/holder.js`
- [ ] T077 [US5] [US5] Add the dialog notice that reruns run with the controller's normal triggered-build authorization (FR-037) in `core/src/main/resources/jenkins/share/ShareBuildAction/dialog.jelly`
- [ ] T078 [US5] [US5] Make T071–T072 pass

---

## Phase 10: User Story 6 - Deliver the link by email or chat (Priority: P3)

**Goal**: Send by email or webhook, test sends, send-when-finished with retries, SSRF-safe and secret-preserving.

**Independent Test**: Against a local test receiver, Send test shows status and body; creation with delivery posts the card; a failing receiver causes three retries then a displayed failure.

### Tests for User Story 6 (write first, must fail)

- [ ] T079 [P] [US6] [US6] Unit tests for `DestinationPolicy`/`SafeWebhookSender`: HTTPS only; loopback, link-local, site-local, ULA, multicast, cloud metadata (`169.254.169.254`, `fd00:ec2::254`) refused; checked after name resolution and at every redirect (max 5); DNS-rebinding pinned address; allowlist exceptions; 30 s timeout; proxy use in `core/src/test/java/jenkins/share/delivery/SafeWebhookSenderTest.java`
- [ ] T080 [P] [US6] [US6] Integration test: Send test shows status/body (truncated if long), card contents, send-when-finished delivers once including aborted builds, retries at 1/5/15 min (fake scheduler) with `DeliveryRecord.attempts` up to the maximum then FAILED shown on the link list, webhook URL absent from other users' views, logs and telemetry (US6 scenarios 1–7; SC-009) in `test/src/test/java/jenkins/share/ShareDeliveryTest.java`
- [ ] T081 [P] [US6] [US6] Integration test for `RecentDestinations`: last five kept per user, newest first, visible only to the owner, stored encrypted in `test/src/test/java/jenkins/share/RecentDestinationsTest.java`

### Implementation for User Story 6

- [ ] T082 [P] [US6] [US6] Implement `DestinationPolicy` (scheme, IP-range and allowlist rules) in `core/src/main/java/jenkins/share/delivery/DestinationPolicy.java`
- [ ] T083 [US6] [US6] Implement `SafeWebhookSender` (resolve, validate, pinned connect with original SNI/Host, manual redirects re-validated, `ProxyConfiguration`, 30 s timeout, response status/body capture) in `core/src/main/java/jenkins/share/delivery/SafeWebhookSender.java` (depends on T082)
- [ ] T084 [P] [US6] [US6] Implement `RecentDestinations` `UserProperty` (max five URLs per `data-model.md` `RecentDestinations`, stored as `Secret`, owner-only) in `core/src/main/java/jenkins/share/delivery/RecentDestinations.java`
- [ ] T085 [P] [US6] [US6] Implement card formatters for Slack, Teams, Mattermost and Google Chat (label, build, result, link) in `core/src/main/java/jenkins/share/delivery/CardFormatter.java`
- [ ] T086 [P] [US6] [US6] Implement `MailBridge` (optional Mailer; unavailable with explanation when absent/unconfigured) through an optional extension point, with no hard dependency, in `core/src/main/java/jenkins/share/delivery/MailBridge.java`
- [ ] T087 [US6] [US6] Implement the delivery scheduler and records (statuses and attempts per `data-model.md` `DeliveryRecord.status` and `DeliveryRecord.attempts`; retry at 1, 5, 15 minutes; last failure sanitised without URL; webhook URL stored as `Secret` per `DeliveryRecord.destination`) in `core/src/main/java/jenkins/share/delivery/DeliveryScheduler.java` (depends on T083–T086)
- [ ] T088 [US6] [US6] Add build-finished delivery (once, any result including aborted) to `ShareLifecycleListener` in `core/src/main/java/jenkins/share/ShareLifecycleListener.java` (depends on T087)
- [ ] T089 [US6] [US6] Add the delivery section to the dialog (email, chat URL with recent dropdown, Send test button, Send when finished), a `doSendTest` endpoint, and the delivery status column in the build link list, in `core/src/main/resources/jenkins/share/ShareBuildAction/dialog.jelly`, `src/main/js/share/dialog.js` and `ShareBuildAction.java`
- [ ] T090 [US6] [US6] Add a redacting log helper (scheme + host hash only) and emit delivery events to `ShareLinkListener` in `core/src/main/java/jenkins/share/delivery/DeliveryScheduler.java`
- [ ] T091 [US6] [US6] Make T079–T081 pass

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Telemetry, localisation, performance and final validation

- [ ] T092 [P] Implement opt-in `ShareTelemetry` (links per week, sections, delivery type, share opened at least once; no ids, labels, job names or URLs; FR-048) in `core/src/main/java/jenkins/share/ShareTelemetry.java` with a test in `test/src/test/java/jenkins/share/ShareTelemetryTest.java`
- [ ] T093 [P] Localisation: confirm all holder-facing strings are in `Messages.properties`/Jelly properties files, add the first-8-language bundles per the normal translation flow (FR-049) in `core/src/main/resources/jenkins/share/`
- [ ] T094 [P] Performance test for SC-005: 40 links on one finished build, 10 holders polling JSON every 30 s, p95 < 2 s, bounded memory; confirm holder requests never take the build lock in `test/src/test/java/jenkins/share/SharePerformanceTest.java`
- [ ] T095 [P] Security review pass: Stapler-reachability test enumerating routes under `/share/<id>/` (only contract paths respond), response header assertions on every endpoint, timing-insensitive unknown-id path, no id/webhook in logs in `test/src/test/java/jenkins/share/ShareSecurityRegressionTest.java`
- [ ] T096 [P] Add a Pipeline step usage note and the REST/CLI help for the feature to `core/src/main/resources/hudson/cli/CreateShareLinkCommand/help.properties` and verify the `quickstart.md` scenarios by hand or as a script
- [ ] T097 Run `mvn -pl core,test -am verify` for the new tests plus `yarn test` for Vitest, and fix any checkstyle, spotless or SpotBugs findings in `core/src/main/java/jenkins/share/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)** → **Foundational (Phase 2)** → user stories → **Polish (Phase 11)**.
- Phase 2 blocks all stories.

### User Story Dependencies

- **US1 (P1)**: after Phase 2; no story dependencies (MVP).
- **US2 (P1)**: after Phase 2; uses US1's views only for end-to-end tests (T019 helpers); implement right after US1.
- **US7 (P2)**: after US1 (needs `ShareBuildAction`, `ShareLinkService`).
- **US8 (P2)**: after US1 and US2 (touches service, state, build action).
- **US3 (P2)**: after US1 (needs `ShareLinkView`); independent of US4–US8.
- **US4 (P2)**: after US1 (reuses console/tests rendering).
- **US5 (P3)**: after US1; uses US4's related-page refusal in T071 (can stub until US4 lands).
- **US6 (P3)**: after US1 and US7 (build link list for status display).

Suggested order: US1 → US2 → US7 → US8 → US3 → US4 → US5 → US6.

### Within Each Story

- Tests first and failing → models → services → endpoints/views → integration.
- Tasks touching the same file (`ShareLinkView.java`, `ShareLinkService.java`, `ShareBuildAction.java`, `dialog.jelly`, `dialog.js`) are not marked [P] across stories and must be applied sequentially.

### Parallel Opportunities

- Phase 1: T002, T003. Phase 2: T004–T006 tests, T007–T009 and T015 in parallel.
- US1: T019–T022 tests together; T024, T029, T030 in parallel.
- US7: T043–T045; T047–T049. US3: T057–T058. US4: T065–T066. US5: T071–T072, T073. US6: T079–T081, T082, T084–T086.
- After US1 and US2, US3, US4 and US7 can proceed on different branches by different developers.

## Parallel Example: User Story 1

```text
Task: "Integration test for scope in test/src/test/java/jenkins/share/ShareScopeTest.java"
Task: "Integration test for creation in test/src/test/java/jenkins/share/ShareCreateTest.java"
Task: "Integration test for console in test/src/test/java/jenkins/share/ShareConsoleTest.java"
Task: "Vitest for dialog and holder in src/test/js/share/"
```

## Implementation Strategy

### MVP First (US1 + US2)

1. Phase 1 and Phase 2.
2. Phase 3 (US1) → validate with the independent test.
3. Phase 4 (US2): do not ship US1 without revocation and expiry (the feature is a data leak otherwise), so the MVP release is US1 + US2.

### Incremental Delivery

1. Add US7 and US8 (management and administration) → controlled rollout.
2. Add US3, US4 → artifact and audit use cases.
3. Add US5, US6 last: they let an unauthenticated person start work and make outbound requests, so they come after the read-only stories and carry the highest security review burden.

## Notes

- [P] tasks touch different files and have no incomplete dependencies.
- Verify tests fail before implementing; commit after each task or logical group.
- Never log link ids or webhook URLs; use `ref`.
