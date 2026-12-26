---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's Constitution Check requires automated tests for all behaviour, and SC-003 to SC-007 are defined by testing. Write each story's tests before its implementation and see them fail.

**Organization**: Tasks are grouped by user story. User Stories 1 and 2 are both P1 and are released together.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to (US1 to US7)
- "R4" means a section of research.md. Field rules are cited as data-model.md `Entity.field` and are not repeated here

## Path Conventions

- Java: `core/src/main/java/jenkins/share/`. Views, help and messages: `core/src/main/resources/jenkins/share/`
- Unit tests: `core/src/test/java/jenkins/share/`. Functional tests: `test/src/test/java/jenkins/share/`
- JavaScript: `src/main/js/pages/`. SCSS: `src/main/scss/`. Vitest: `src/test/js/`

**Rules for every task**: Keep the eight security rules in plan.md. Add the MIT header used by neighbouring files. Mark new public API `@since TODO`, and everything not listed in contracts/extension-points.md `@Restricted(NoExternalUse.class)`. Put all interface text in properties files. Start Jelly files with `<?jelly escape-by-default='true'?>` and use no inline scripts or styles.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build works and create the front-end entry points.

- [ ] T001 Build the unmodified checkout with `mvn -am -pl war,bom -Pquick-build clean install` as in specs/001-shared-build-links/quickstart.md, and confirm `yarn test` and `yarn lint` pass
- [ ] T002 [P] Create `core/src/main/java/jenkins/share/package-info.java` describing the package and the rule that nothing under `/share` returns a model object, and an empty `core/src/main/resources/jenkins/share/Messages.properties` with the MIT header
- [ ] T003 [P] Add the entries `pages/share`, `pages/share-dialog` and `share-page` to `webpack.config.js`, with minimal sources `src/main/js/pages/share/index.js`, `src/main/js/pages/share-dialog/index.js` and `src/main/scss/share-page.scss`
- [ ] T004 [P] Add a `share` symbol in the style of the existing ones at `war/src/main/resources/images/symbols/share.svg`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Link records, storage, permission, settings, policy, events, redaction and cleanup (plan step 1).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation

- [ ] T005 [P] Write unit tests in `core/src/test/java/jenkins/share/SharedLinkTest.java` for label validation, the effective expiry formula with an injected `Clock`, state transitions, revocation never being cleared, and id and reference format (43 base64url characters; `SL-` plus 16 hex digits)
- [ ] T006 [P] Write functional tests in `test/src/test/java/jenkins/share/SharedLinkStoreTest.java` for: save and reload with `JenkinsSessionExtension`; the id absent from all files under `JENKINS_HOME`; an unreadable record skipped without losing others; build and job deletion removing links; job rename and folder move updating links; a job recreated under the same name not reviving links
- [ ] T007 [P] Write functional tests in `test/src/test/java/jenkins/share/SharePermissionsTest.java` for both `sharers` modes, matrix and folder authorization, anonymous readers refused, Re-run needing Item/Build, and Artifacts needing Run/Artifacts only where that permission is enforced
- [ ] T008 [P] Write functional tests in `test/src/test/java/jenkins/share/ShareConfigurationTest.java` for: on for a new home and off for an upgraded or undeterminable one, decided once and saved; limits on the maximum; lowering the maximum rewriting expiries permanently; Summary always enabled; round trip of the settings form
- [ ] T009 [P] Write functional tests in `test/src/test/java/jenkins/share/SharingPolicyTest.java` for controller, folder, subfolder and job switches where any "off" wins, and for the folder setting surviving rename, move and restart
- [ ] T010 [P] Write unit tests in `core/src/test/java/jenkins/share/ShareUrlsTest.java` for URL building with root URL and resource root URL, no URL when neither exists, and redaction of ids in plain, encoded, context-path and semicolon forms

### Implementation

- [ ] T011 [P] Create the enum `core/src/main/java/jenkins/share/ShareSection.java` with the values, lower-case request names and related-build rules from the ShareSection table in data-model.md
- [ ] T012 [P] Create `core/src/main/java/jenkins/share/ShareUrls.java` with `linkUrl(id)` (FR-004), availability check for a missing root URL, and `redact(String)` replacing the segment after `/share/` (R5)
- [ ] T013 Create `core/src/main/java/jenkins/share/SharedLink.java` with id generation and hashing (R4), a per-link lock, effective expiry and `LIVE`/`EXPIRED`/`REVOKED` states. Follow data-model.md `SharedLink.reference`, `SharedLink.idHash`, `SharedLink.jobFullName`, `SharedLink.buildNumber`, `SharedLink.buildStartTime`, `SharedLink.label`, `SharedLink.sections`, `SharedLink.sharerId`, `SharedLink.sharerName`, `SharedLink.createdAt`, `SharedLink.lastExtendedAt`, `SharedLink.expiresAt`, `SharedLink.downloadLimit`, `SharedLink.viewCount`, `SharedLink.revokedAt` and `SharedLink.revokedBy`. Later stories add the remaining fields; a missing field in a saved record must load as empty (depends on T011)
- [ ] T014 Create `core/src/main/java/jenkins/share/SharedLinkStore.java` (R6): one `XmlFile` per link under `$JENKINS_HOME/shared-build-links/links/`, loaded at startup, indexed in memory by id hash, job and reference. Provide `update(link, change)` that changes and saves under the link lock, restoring the old values if saving fails, except that a revocation always stays in force in memory and the error is reported. View counts are saved every minute and at shutdown (depends on T013)
- [ ] T015 Add `RunListener.onDeleted`, `ItemListener.onDeleted` and `ItemListener.onLocationChanged` handling to `core/src/main/java/jenkins/share/SharedLinkStore.java` as nested extensions, implementing FR-060 and data-model.md `SharedLink.jobFullName` (depends on T014)
- [ ] T016 [P] Add `Run.SHARE` to `core/src/main/java/hudson/model/Run.java`, scope `RUN`, implied by `Jenkins.ADMINISTER`, and its description to `core/src/main/resources/hudson/model/Messages.properties`. Javadoc and description direct callers to `SharePermissions.canShare` (R7)
- [ ] T017 Create `core/src/main/java/jenkins/share/ShareConfiguration.java` (Security category, `@Symbol("sharedBuildLinks")`) with `config.jelly` and help files in `core/src/main/resources/jenkins/share/ShareConfiguration/`. Follow data-model.md `ShareConfiguration.enabled`, `ShareConfiguration.maxLifetimeDays`, `ShareConfiguration.enabledSections`, `ShareConfiguration.sharers` and `ShareConfiguration.approvedWebhookHosts`. Decide the initial `enabled` value as in R17, and show the "who may share" setting next to the switch. Help covers proxy access logs containing link ids and the effect of the default that every reader may share (depends on T014)
- [ ] T018 Create `core/src/main/java/jenkins/share/SharePermissions.java` with `canShare(Run)` and `canGrant(Run, ShareSection)`, each also accepting a given `Authentication` (R7) (depends on T011, T016, T017)
- [ ] T019 [P] Create `core/src/main/java/jenkins/share/NoSharingJobProperty.java` with `config.jelly` and help in `core/src/main/resources/jenkins/share/NoSharingJobProperty/`. Presence means off, as defined for data-model.md `NoSharingJobProperty`. Help recommends the folder setting for multibranch projects, because a Pipeline can replace job properties
- [ ] T020 [P] Create `core/src/main/java/jenkins/share/FolderSharingSetting.java` that reads and writes `shared-build-links.xml` in a folder's directory for any `AbstractItem` that is an `ItemGroup`, as defined for data-model.md `FolderSharingSetting`. An unreadable file counts as sharing off
- [ ] T021 Create `core/src/main/java/jenkins/share/SharingPolicy.java` with `isAllowed(Job)`, walking from the job through every containing folder to the controller setting. Never cache the result across requests (FR-015, FR-059) (depends on T017, T019, T020)
- [ ] T022 [P] Create `core/src/main/java/jenkins/share/SharedLinkEvent.java` and the extension point `core/src/main/java/jenkins/share/SharedLinkListener.java` with the methods and fields in contracts/extension-points.md. A failing listener is logged and ignored
- [ ] T023 Create `core/src/main/java/jenkins/share/impl/LoggingSharedLinkListener.java` logging events at INFO with reference, job, build, actor and sections (FR-062), plus a helper for views and downloads at FINE (depends on T022)
- [ ] T024 [P] Create `core/src/main/java/jenkins/share/SharedLinkCleanup.java`, a daily `AsyncPeriodicWork` that removes records 90 days after expiry or revocation (FR-061), and its test with a controlled clock in `test/src/test/java/jenkins/share/SharedLinkCleanupTest.java` (depends on T014)
- [ ] T025 Apply `ShareUrls.redact` to every logged request address in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`, `core/src/main/java/jenkins/security/SuspiciousRequestFilter.java`, `core/src/main/java/hudson/security/csrf/CrumbFilter.java`, `core/src/main/java/jenkins/security/stapler/StaplerDispatchValidator.java` and `core/src/main/java/jenkins/security/csp/impl/CspFilter.java` (R5) (depends on T012)

**Checkpoint**: Links can be stored, loaded and evaluated; settings and permission are visible in Jenkins. T005 to T010 pass.

---

## Phase 3: User Story 1 - Share a build with someone who has no account (Priority: P1) 🎯 MVP

**Goal**: A sharer creates a link from the build page and copies its URL. A holder without an account sees Summary, Console and Tests as chosen, as HTML or JSON.

**Independent Test**: On a controller with no anonymous access, create a link with Console on, open it in a browser with no session, and confirm that only Summary and Console are available.

### Tests for User Story 1

- [ ] T026 [P] [US1] Write unit tests in `core/src/test/java/jenkins/share/web/ShareRouteTest.java` for every route in contracts/holder-http.md, and for refusal of encoded slashes, double encoding, `..`, `;`, empty segments and trailing extras
- [ ] T027 [P] [US1] Write unit tests in `core/src/test/java/jenkins/share/web/ShareHtmlSanitizerTest.java` for the R10 allow-list: scripts, event handlers, malformed and nested tags, dangerous `style` values and URL schemes, relative and controller-root links turned into text, and external links kept
- [ ] T028 [P] [US1] Write functional tests in `test/src/test/java/jenkins/share/SharedLinkIsolationTest.java`: for all 32 combinations of the five optional sections, request every route and its variants, and assert that marker strings planted in other builds, sections and links never appear (SC-003). Include a viewer with a Jenkins session, two links to one build opened alternately, `tree`/`depth`/`jsonp` parameters and an `X-ConsoleAnnotator` header. Create records through the store so that sections of later stories are covered as they are added
- [ ] T029 [P] [US1] Write functional tests in `test/src/test/java/jenkins/share/SharedLinkRefusalTest.java`: for every route, assert the status and generic body after expiry, revocation, controller, folder and job switch-off, and section switch-off, including straight after a successful view (SC-004), and that turning sharing on again restores the link
- [ ] T030 [P] [US1] Write functional tests in `test/src/test/java/jenkins/share/SharedLinkPageTest.java` for: response headers on success, error and asset responses, with no `Reporting-Endpoints`; no login link, sidebar, breadcrumb or search; label as title; removed sharer account; causes shown in general terms; hostile label, description and test names; HTML and JSON holding the same information; 405 for other methods; `HEAD` sending no body
- [ ] T031 [P] [US1] Write functional tests in `test/src/test/java/jenkins/share/SharedConsoleTest.java` for annotations, masking, cause lines hidden in HTML, text and progress output, `start` in the middle of a line, negative and too large, and progress of a running build until it finishes
- [ ] T032 [P] [US1] Write functional tests in `test/src/test/java/jenkins/share/SharedTestsSectionTest.java` against the JUnit plugin in `test/pom.xml`: totals, case pages, no history or links, aggregated results excluded, and the section not applicable when the plugin is absent
- [ ] T033 [P] [US1] Write functional tests in `test/src/test/java/jenkins/share/CreateSharedLinkTest.java` for `POST /create` in contracts/management-http.md: 201 body, every validation error, crumb or API token required, 403 and 409 cases, custom date in the user's time zone, limits above the maximum refused, and dialog visibility and greyed-out reasons per user
- [ ] T034 [P] [US1] Write Vitest tests in `src/test/js/share-console.test.js` (5-second refresh, appending, single reload at the end, stopping on 404 or 410) and `src/test/js/share-dialog.test.js` (required label, section reasons, errors shown per field, URL and Copy after creation)

### Creating a link

- [ ] T035 [US1] Create `core/src/main/java/jenkins/share/SharedLinkService.java` with `create(...)`, the only entry point for dialog, REST and CLI. It checks sharing policy, root URL, permission and section grants, validates against data-model.md `SharedLink.label`, `SharedLink.sections`, `SharedLink.expiresAt` and `SharedLink.downloadLimit`, reports errors by field, saves, fires `onCreated` and returns the id once (FR-002, FR-006, FR-011, FR-012)
- [ ] T036 [US1] Add `sectionAvailability(Run, Authentication)` to `core/src/main/java/jenkins/share/SharedLinkService.java`, returning for each section whether it can be chosen and a localized reason if not, per the ShareSection table in data-model.md and FR-003. `create` uses the same result. Until their stories are done, `ARTIFACTS`, `RELATED` and `RERUN` are reported as unavailable (depends on T035)
- [ ] T037 [US1] Create `core/src/main/java/jenkins/share/manage/RunShareAction.java`, a `TransientActionFactory<Run>` adding **Share** to the sidebar and the "⋯" menu for users allowed by `SharePermissions.canShare`, with `/dialog` and `POST /create` as in contracts/management-http.md (depends on T036)
- [ ] T038 [US1] Create the dialog view and texts in `core/src/main/resources/jenkins/share/manage/RunShareAction/dialog.jelly` and `dialog.properties`: label, sections with one-line explanations and disabled reasons, lifetimes up to the maximum plus custom date, and an explanation instead of the form when no root URL is set or sharing is off (depends on T037)
- [ ] T039 [US1] Implement the dialog in `src/main/js/pages/share-dialog/index.js` using the components in `src/main/js/components/`: load on open, submit with crumb, show field errors, then show the URL with **Copy** and a note that it is not shown again (depends on T038)

### Serving a link

- [ ] T040 [P] [US1] Create `core/src/main/java/jenkins/share/web/ShareRoute.java`, a pure parser from method and raw path to one of the fixed routes in contracts/holder-http.md. Anything else is "unknown"
- [ ] T041 [P] [US1] Create `core/src/main/java/jenkins/share/web/LinkGate.java` applying every FR-015 check in the contract's order and returning a permitted view of the link or a 404 or 410 refusal. Compare data-model.md `SharedLink.buildStartTime` with the build. Read settings afresh on each call
- [ ] T042 [P] [US1] Create `core/src/main/java/jenkins/share/web/ShareHtmlSanitizer.java`, the allow-list sanitizer of R10, for streamed and complete input
- [ ] T043 [P] [US1] Create the immutable page models `LinkPage`, `BuildSummary`, `ConsoleSection`, `TestsSection` and `ErrorPage` and the JSON writer `ShareJsonWriter` in `core/src/main/java/jenkins/share/web/model/`, with the JSON names in contracts/holder-http.md. Models hold only strings, numbers, booleans, times and lists. Sections not available are absent
- [ ] T044 [P] [US1] Create `core/src/main/resources/lib/layout/share-page.jelly` and complete `src/main/scss/share-page.scss` (R3): Jenkins look from existing SCSS components, label as title, no `l:layout` and no page decorators
- [ ] T045 [US1] Create `core/src/main/java/jenkins/share/web/console/CauseLineFilter.java`, replacing in the log the lines printed by the build's upstream causes unless the link may show that build (R10). Take the permitted builds as a parameter; it is empty until User Story 4 (depends on T042)
- [ ] T046 [US1] Create `core/src/main/java/jenkins/share/web/console/SharedConsole.java` (R10): streamed full HTML, last 200 lines, progress from `start` moved to the line beginning, and plain text, all through `CauseLineFilter` and never reading `X-ConsoleAnnotator` (depends on T045)
- [ ] T047 [P] [US1] Create the extension point `core/src/main/java/jenkins/share/SharedTestResultSource.java` and data class `core/src/main/java/jenkins/share/SharedTestResults.java` as in contracts/extension-points.md
- [ ] T048 [US1] Create `core/src/main/java/jenkins/share/impl/JUnitTestResultSource.java`, reading results reflectively through the plugin class loader, last in order, excluding aggregated results (R11) (depends on T047)
- [ ] T049 [US1] Create `core/src/main/java/jenkins/share/web/ShareContentCache.java` (R19, FR-064): 32 MB by weight, 10 minutes from writing, finished builds only, keyed by build, start time, fragment and a hash of description and display name. It accepts only build-level fragments (depends on T043)
- [ ] T050 [US1] Create `core/src/main/java/jenkins/share/web/PageAssembler.java`, which as `ACL.SYSTEM2` builds the page models for Summary (causes per FR-019, description through the markup formatter and `ShareHtmlSanitizer`), Console and Tests from entitled data only, adding link-specific data after any cache read (depends on T043, T046, T048, T049)
- [ ] T051 [US1] Create `core/src/main/java/jenkins/share/web/SharedLinkRootAction.java`, the unprotected root action `share` (R2): gate, assemble, render as `Jenkins.ANONYMOUS2`. Set the fixed headers and remove CSP reporting (R3), rename the thread to the link reference (R5), use our own error page and never `sendError`, catch and log exceptions by reference, count one view per successful page (data-model.md `SharedLink.viewCount`), and serve `assets/console.css` (depends on T040, T041, T050)
- [ ] T052 [US1] Create the holder views `index.jelly`, `console.jelly`, `tests.jelly`, `testCase.jelly` and `error.jelly` with properties files in `core/src/main/resources/jenkins/share/web/SharedLinkRootAction/`, using `share-page.jelly` (depends on T044, T051)
- [ ] T053 [US1] Implement the console refresh in `src/main/js/pages/share/index.js`: every 5 seconds from `X-Text-Size` while `X-More-Data` is true, then one page reload (depends on T052)
- [ ] T054 [US1] Extend `core/src/main/java/jenkins/security/ResourceDomainFilter.java` to accept `/share/...` and the exact static files link pages use (R18), update `core/src/main/resources/jenkins/security/ResourceDomainConfiguration/help-url.html`, and add cases to `test/src/test/java/jenkins/security/ResourceDomainTest.java` for links on both hosts and other addresses still 404 (depends on T052)

**Checkpoint**: Quickstart scenarios 1 to 3 pass. Do not release without User Story 2.

---

## Phase 4: User Story 2 - Stop and control sharing (Priority: P1)

**Goal**: Sharers, job owners and administrators can see, revoke, extend and limit links and turn sharing off.

**Independent Test**: Open a link, then revoke it, turn off its job, turn off its folder and turn off the feature in separate runs. In each case the next request must be refused.

### Tests for User Story 2

- [ ] T055 [P] [US2] Write functional tests in `test/src/test/java/jenkins/share/ManageBuildLinksTest.java` for extend, revoke and share again: own links only, counting from today, refusal when ended or when a section may no longer be granted, a fresh download count, idempotent revocation, revocation while sharing is switched off, 404 for a reference of another build, and crumb required
- [ ] T056 [P] [US2] Write functional tests in `test/src/test/java/jenkins/share/ItemSharedLinksTest.java` for the job and folder pages: Item/Configure required, folder lists limited to jobs the user may configure, revocation limited the same way, and the folder switch stopping links and new creation
- [ ] T057 [P] [US2] Write functional tests in `test/src/test/java/jenkins/share/SharedLinksManagementLinkTest.java` for filters, bulk revoke and administrator-only access, and assert that no list, JSON or HTML response contains a link id

### Implementation for User Story 2

- [ ] T058 [US2] Add `revoke`, `extend` and `shareAgain` to `core/src/main/java/jenkins/share/SharedLinkService.java` with the rules in FR-007, FR-008, FR-012 and FR-054, setting data-model.md `SharedLink.lastExtendedAt`, `SharedLink.expiresAt`, `SharedLink.revokedAt` and `SharedLink.revokedBy` and firing events. Revocation needs no sharing to be switched on
- [ ] T059 [P] [US2] Create the view model `core/src/main/java/jenkins/share/manage/SharedLinkRow.java` with exactly the listed fields in contracts/management-http.md, and the shared table `core/src/main/resources/jenkins/share/manage/links-table.jelly`
- [ ] T060 [US2] Add `/`, `/api/json`, `/again`, `/extend` and `/revoke` to `core/src/main/java/jenkins/share/manage/RunShareAction.java`, and `index.jelly` with properties in `core/src/main/resources/jenkins/share/manage/RunShareAction/` (depends on T058, T059)
- [ ] T061 [US2] Add Extend, Share again and Revoke with confirmation to `src/main/js/pages/share-dialog/index.js`, and cover them in `src/test/js/share-dialog.test.js` (depends on T060)
- [ ] T062 [US2] Create `core/src/main/java/jenkins/share/manage/SharedLinksItemAction.java` for jobs and folders at `shared-links`, with list, `POST /revoke` and, for folders, `POST /setting`, and its views in `core/src/main/resources/jenkins/share/manage/SharedLinksItemAction/` (depends on T058, T059)
- [ ] T063 [US2] Create `core/src/main/java/jenkins/share/manage/SharedLinksTab.java` and `SharedLinksTabFactory.java` for the new job page, following `core/src/main/java/jenkins/job/OverviewTabFactory.java`, and show the sidebar item only when the new job page is not in use (depends on T062)
- [ ] T064 [US2] Create `core/src/main/java/jenkins/share/manage/SharedLinksManagementLink.java` at `shared-build-links` with the filters and bulk revoke in contracts/management-http.md and a link to the settings, and its views in `core/src/main/resources/jenkins/share/manage/SharedLinksManagementLink/` (depends on T058, T059)

**Checkpoint**: Quickstart scenarios 4 to 6 pass. Stories 1 and 2 together are the first releasable version.

---

## Phase 5: User Story 3 - Send artifacts with a download limit (Priority: P2)

**Goal**: Holders list and download artifacts, resume interrupted downloads, and cannot exceed the limit.

**Independent Test**: Share a build with a large artifact and a limit of 1. Interrupt and resume the download, confirm it completes, then confirm that no further copy can be obtained.

### Tests for User Story 3

- [ ] T065 [P] [US3] Write unit tests in `core/src/test/java/jenkins/share/web/artifacts/DownloadLedgerTest.java`: the R12 cases, empty files, a changed file, more than 256 ranges, reload after a crash, and random sequences of concurrent, partial and dropped requests that check the data-model.md byte invariant and limit after each step (SC-006)
- [ ] T066 [P] [US3] Write unit tests in `core/src/test/java/jenkins/share/web/artifacts/ByteRangeTest.java` for open, suffix, single, multiple, unsatisfiable and malformed ranges and for `If-Range`
- [ ] T067 [P] [US3] Write functional tests in `test/src/test/java/jenkins/share/SharedArtifactsTest.java`: resume with one download used (SC-007, with a sparse large file), concurrent requests, limit after restart, exact limit message in HTML and JSON with other sections still working, `HEAD` using no download, headers, non-ASCII file names, path traversal, symbolic links, a removed artifact, no zip or glob, revocation refusing a resume, and an artifact manager with external addresses that must never appear

### Implementation for User Story 3

- [ ] T068 [P] [US3] Create `core/src/main/java/jenkins/share/web/artifacts/ByteRange.java` for one `bytes` range and `If-Range`
- [ ] T069 [US3] Create `core/src/main/java/jenkins/share/web/artifacts/DownloadLedger.java` with the R12 accounting: reserve, lease, settle and complete, saved before data is sent. Follow data-model.md `DownloadLedger.completed`, `DownloadLedger.open`, `Download.path`, `Download.size`, `Download.lastModified`, `Download.sent`, `Download.reserved` and `Download.ranges`. Unlimited links keep at most 100 unfinished entries
- [ ] T070 [US3] Add data-model.md `SharedLink.downloads` to `core/src/main/java/jenkins/share/SharedLink.java`, saved through the store, with reservations reset at startup (depends on T069)
- [ ] T071 [US3] Create `core/src/main/java/jenkins/share/web/artifacts/ArtifactSender.java` (R12): path rules, listing and sending through `VirtualFile` without `toExternalURL` or `DirectoryBrowserSupport`, download headers, and settlement in `finally` however the connection ends. No link lock is held while sending (depends on T068, T070)
- [ ] T072 [US3] Add `ArtifactsSection` to `core/src/main/java/jenkins/share/web/model/`, fill it in `core/src/main/java/jenkins/share/web/PageAssembler.java` (listing may be cached, counts may not), serve the artifact routes in `core/src/main/java/jenkins/share/web/SharedLinkRootAction.java`, and add `artifacts.jelly` in `core/src/main/resources/jenkins/share/web/SharedLinkRootAction/` with the FR-036 message (depends on T071)
- [ ] T073 [US3] Make `ARTIFACTS` available in `core/src/main/java/jenkins/share/SharedLinkService.java`, accept data-model.md `SharedLink.downloadLimit` only with it, add the limit choice to `core/src/main/resources/jenkins/share/manage/RunShareAction/dialog.jelly` and `src/main/js/pages/share-dialog/index.js`, and show downloads used in `core/src/main/java/jenkins/share/manage/SharedLinkRow.java` (depends on T072)

**Checkpoint**: Quickstart scenarios 7 to 9 pass, and T028 and T029 pass with artifact routes.

---

## Phase 6: User Story 4 - Follow related builds (Priority: P2)

**Goal**: Holders follow the shared build's ancestors and descendants that the sharer may share, and nothing else.

**Independent Test**: Share the first build of a three-build chain with Related builds on. Follow the chain to the end, then try the address of an unrelated build under the same link.

### Tests for User Story 4

- [ ] T074 [P] [US4] Write functional tests in `test/src/test/java/jenkins/share/RelatedBuildsTest.java` for: chains in both directions; siblings excluded, including on related pages; loops and bounds with the "incomplete" notice; a job recreated under the same name; permission recorded per job and kept after the sharer leaves; a missing sharer or failing security realm hiding the build without saving a decision; a job with sharing off; job rename and deletion; a build started later appearing within 10 minutes; and a job with a numeric name
- [ ] T075 [P] [US4] Write functional tests in `test/src/test/java/jenkins/share/RelatedBuildAccessTest.java` asserting that hidden, unrelated and nonexistent builds give identical status, headers and body, and that related pages never offer artifacts, limits or Run again
- [ ] T076 [P] [US4] Write functional tests in `test/src/test/java/jenkins/share/DownstreamIndexTest.java` for index lines, forged or damaged lines ignored, nothing written while the feature is off, jobs that are not `AbstractProject`s, and the background scan with its bound

### Implementation for User Story 4

- [ ] T077 [P] [US4] Create `core/src/main/java/jenkins/share/related/DownstreamIndex.java`, a `RunListener` appending to the upstream build's file as defined for data-model.md `DownstreamIndex`, confirming each line against the downstream build's own cause, and recording when indexing was enabled (R9)
- [ ] T078 [US4] Create `core/src/main/java/jenkins/share/related/DownstreamBackfill.java`, the single bounded background scan for builds older than the index (R9), reporting whether it was incomplete (depends on T077)
- [ ] T079 [US4] Create `core/src/main/java/jenkins/share/related/RelatedBuilds.java` (R9): bounded search upward, and downward from the shared build only, cached for 60 seconds per shared build, with an "incomplete" flag (depends on T077)
- [ ] T080 [US4] Add data-model.md `SharedLink.relatedDecisions` to `core/src/main/java/jenkins/share/SharedLink.java`, with renames and deletions in `core/src/main/java/jenkins/share/SharedLinkStore.java`, and compute the permitted set in `core/src/main/java/jenkins/share/related/RelatedBuilds.java` from recorded decisions, the sharer's permission and `SharingPolicy` on every request (FR-026) (depends on T079)
- [ ] T081 [US4] Serve the related routes in `core/src/main/java/jenkins/share/web/ShareRoute.java` and `core/src/main/java/jenkins/share/web/SharedLinkRootAction.java`, matching the raw path against the permitted set and never looking up a job by the supplied name. A related page's own list is limited to that build's relations within the same permitted set (FR-027 to FR-029) (depends on T080)
- [ ] T082 [US4] Add `RelatedSection` to `core/src/main/java/jenkins/share/web/model/`, fill it in `core/src/main/java/jenkins/share/web/PageAssembler.java`, pass the permitted set to the causes and `CauseLineFilter`, and add `related.jelly` in `core/src/main/resources/jenkins/share/web/SharedLinkRootAction/` (depends on T081)
- [ ] T083 [US4] Make `RELATED` available in `core/src/main/java/jenkins/share/SharedLinkService.java`; on creation and share again, record decisions for the jobs already related and start the backfill if needed (depends on T078, T082)

**Checkpoint**: Quickstart scenarios 10 and 11 pass, and T028 and T029 pass with related routes.

---

## Phase 7: User Story 5 - Run the build again (Priority: P3)

**Goal**: Holders queue a new build with changed string or choice parameters, within limits, and see its result.

**Independent Test**: As a user who may build the job, share a parameterized build with Re-run on. As the holder, change a choice value, run again and watch the result.

### Tests for User Story 5

- [ ] T084 [P] [US5] Write functional tests in `test/src/test/java/jenkins/share/RerunTest.java` for: changed and unchanged values; unknown, non-editable, text and password parameters and choices not offered returning 400 with nothing queued; no sensitive value in HTML or JSON; a file parameter, disabled job or changed definitions; the cause as seen by Jenkins users; `QueueItemAuthenticator` respected; `GET` and `HEAD` never queueing; and 403 when the sharer may not build
- [ ] T085 [P] [US5] Write functional tests in `test/src/test/java/jenkins/share/RerunLimitsTest.java` for one unfinished build at a time, 10 in 24 hours with `Retry-After`, concurrent submissions, no merging with a queued item, queue cancellation, scheduling refused, a deleted build, restart in each state, and load with a timeout that detects a deadlock with the queue
- [ ] T086 [P] [US5] Write functional tests in `test/src/test/java/jenkins/share/SharedLinkCrumbExclusionTest.java` showing that only `POST /share/<43 characters>/rerun` works without a crumb, that path tricks and all management actions still need one, and that a signed-in viewer is not recorded as the actor

### Implementation for User Story 5

- [ ] T087 [P] [US5] Create `core/src/main/java/jenkins/share/rerun/SharedLinkCause.java` following data-model.md `SharedLinkCause.label` and `SharedLinkCause.sharerName`, with the FR-041 text for Jenkins users and general text in the log, and its `description.jelly` in `core/src/main/resources/jenkins/share/rerun/SharedLinkCause/`
- [ ] T088 [P] [US5] Create `core/src/main/java/jenkins/share/rerun/SharedLinkRerunAction.java`, an invisible, unexported `Queue.QueueAction` that prevents merging, following data-model.md `SharedLinkRerunAction.reference` and `SharedLinkRerunAction.slotId`
- [ ] T089 [P] [US5] Create `core/src/main/java/jenkins/share/rerun/RerunSlot.java` following data-model.md `RerunSlot.id`, `RerunSlot.requestedAt`, `RerunSlot.queueId`, `RerunSlot.buildNumber`, `RerunSlot.result` and `RerunSlot.state`, and add data-model.md `SharedLink.reruns` to `core/src/main/java/jenkins/share/SharedLink.java`
- [ ] T090 [US5] Create `core/src/main/java/jenkins/share/rerun/RerunService.java` (R13): editable parameters, strict validation, slot reservation, scheduling as `ACL.SYSTEM2` outside the link lock, rollback, the FR-043 limits, and `onRerun` with the actor "link holder" (depends on T087, T088, T089)
- [ ] T091 [US5] Add queue, run and startup listeners to `core/src/main/java/jenkins/share/rerun/RerunService.java` that move slots through data-model.md `RerunSlot.state` and release slots whose queue item or build no longer exists (depends on T090)
- [ ] T092 [P] [US5] Create `core/src/main/java/jenkins/share/web/SharedLinkCrumbExclusion.java` matching exactly `POST /share/<43 characters>/rerun` (R13)
- [ ] T093 [US5] Serve `GET` and `POST /rerun` in `core/src/main/java/jenkins/share/web/SharedLinkRootAction.java` with the status codes in contracts/holder-http.md, add `RerunSection` to `core/src/main/java/jenkins/share/web/model/` and `PageAssembler.java`, and add `rerun.jelly` in `core/src/main/resources/jenkins/share/web/SharedLinkRootAction/` with a confirmation (depends on T091, T092)
- [ ] T094 [US5] Refresh the progress of a started build in `src/main/js/pages/share/index.js` until it finishes, showing only number, state and result (FR-042), with tests in `src/test/js/share-rerun.test.js` (depends on T093)
- [ ] T095 [US5] Make `RERUN` available in `core/src/main/java/jenkins/share/SharedLinkService.java`, and list in `core/src/main/resources/jenkins/share/manage/RunShareAction/dialog.jelly` which parameter names and values the holder will see and may change (FR-040) (depends on T093)

**Checkpoint**: Quickstart scenarios 12 to 14 pass (the CLI part of 14 after User Story 7), and T028 and T029 pass with the re-run route.

---

## Phase 8: User Story 6 - Send the link by email or chat (Priority: P3)

**Goal**: Sharers deliver links by email or approved chat webhooks, now or when the build finishes, with retries.

**Independent Test**: Send a test card to a permitted chat service and see its response, create a link on a running build with **Send when finished**, and confirm delivery on completion.

### Tests for User Story 6

- [ ] T096 [P] [US6] Write unit tests in `core/src/test/java/jenkins/share/delivery/WebhookDestinationsTest.java` for each default service, administrator hosts with and without port, and refusal of `http`, user info, other ports, look-alike hosts, trailing dots, IP literals, encoded characters and wrong path prefixes
- [ ] T097 [P] [US6] Write unit tests in `core/src/test/java/jenkins/share/delivery/WebhookCardsTest.java` for the JSON of each service with hostile labels, including Slack mentions
- [ ] T098 [P] [US6] Write functional tests in `test/src/test/java/jenkins/share/WebhookDeliveryTest.java` against a local HTTPS server approved as an administrator host: unapproved hosts receive no request; redirects checked, at most 3, only 307 and 308; 30-second total timeout including a slow body; 4 KB limit; proxy used; **Send test** permission, plain-text response, no working link, 10 per minute; and addresses absent from logs, errors, JSON and other users' pages
- [ ] T099 [P] [US6] Write functional tests in `test/src/test/java/jenkins/share/DeliveryTimingTest.java` with a controllable scheduler: retries after 1, 5 and 15 minutes, final failure shown in the build list, sending on success, failure and abort, the race with a finishing build, nothing sent once revoked, expired or suspended, restart in each state, and the stored id removed in every final state
- [ ] T100 [P] [US6] Write functional tests in `test/src/test/java/jenkins/share/MailDeliveryTest.java` against the Mailer version in `test/pom.xml` with a local SMTP sink: message content, header injection, more than 20 addresses, and email not offered when Mailer is absent or not configured

### Implementation for User Story 6

- [ ] T101 [P] [US6] Create `core/src/main/java/jenkins/share/delivery/Delivery.java` following data-model.md `Delivery.id`, `Delivery.type`, `Delivery.recipients`, `Delivery.webhookUrl`, `Delivery.linkId`, `Delivery.timing`, `Delivery.attempts`, `Delivery.nextAttemptAt` and `Delivery.lastError` and its state diagram, and add data-model.md `SharedLink.deliveries` to `core/src/main/java/jenkins/share/SharedLink.java`
- [ ] T102 [P] [US6] Create `core/src/main/java/jenkins/share/delivery/WebhookDestinations.java` with the R14 table plus data-model.md `ShareConfiguration.approvedWebhookHosts`, returning a localized reason that an administrator must approve the destination
- [ ] T103 [P] [US6] Create `core/src/main/java/jenkins/share/delivery/WebhookCards.java` producing the Slack, Mattermost, Teams and Google Chat messages of R14, including a sample card without a working link
- [ ] T104 [US6] Create `core/src/main/java/jenkins/share/delivery/WebhookClient.java` (R14): check before every request and redirect, `ProxyConfiguration` client, total timeout, limited body, and failures reduced to a kind and status (depends on T102)
- [ ] T105 [P] [US6] Create the extension point `core/src/main/java/jenkins/share/SharedLinkMailTransport.java` as in contracts/extension-points.md
- [ ] T106 [US6] Confirm the methods of `MimeMessageBuilder` in the Mailer version in `test/pom.xml`, record them in R15 of `specs/001-shared-build-links/research.md`, and create `core/src/main/java/jenkins/share/impl/MailerMailTransport.java` calling them reflectively (depends on T105)
- [ ] T107 [US6] Create `core/src/main/java/jenkins/share/delivery/DeliveryService.java` (R16): claim under the link lock, check the link is live just before each attempt, send outside the lock, retry, resume at startup, send on `RunListener.onFinalized` with a second check after saving, clear data-model.md `Delivery.linkId` in every final state, and fire `onDelivered` (depends on T101, T103, T104, T106)
- [ ] T108 [P] [US6] Create `core/src/main/java/jenkins/share/delivery/RecentWebhooks.java`, a hidden `UserProperty` following data-model.md `RecentWebhooks.id`, `RecentWebhooks.type` and `RecentWebhooks.url`, giving the browser only an entry id and masked form
- [ ] T109 [US6] Accept `email`, `webhookType`, `webhookUrl`, `recentWebhook` and `sendWhen` in `core/src/main/java/jenkins/share/SharedLinkService.java` for create and share again, validated before the link is saved per data-model.md `Delivery.recipients` and FR-045 to FR-050, and abandon unfinished deliveries on revoke (depends on T107, T108)
- [ ] T110 [US6] Add `POST /test` with its limit per user, and the delivery parameters of `/create` and `/again`, to `core/src/main/java/jenkins/share/manage/RunShareAction.java`, and show delivery status in `core/src/main/java/jenkins/share/manage/SharedLinkRow.java` and `core/src/main/resources/jenkins/share/manage/links-table.jelly` (depends on T109)
- [ ] T111 [US6] Add email, chat, recent addresses, **Send test** with its response as text, and **Send when finished** (running builds only) to `core/src/main/resources/jenkins/share/manage/RunShareAction/dialog.jelly` and `src/main/js/pages/share-dialog/index.js`, with cases in `src/test/js/share-dialog.test.js` (depends on T110)

**Checkpoint**: Quickstart scenarios 15 and 16 pass.

---

## Phase 9: User Story 7 - Share from automation (Priority: P3)

**Goal**: Automation creates links by REST and CLI under the same rules, and polls their JSON.

**Independent Test**: Create equivalent links by REST and CLI, and compare each link's JSON with its page.

### Tests for User Story 7

- [ ] T112 [P] [US7] Write functional tests in `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java` for every argument, the URL alone on standard output, and each exit code in contracts/cli.md, with nothing created on error
- [ ] T113 [P] [US7] Write functional tests in `test/src/test/java/jenkins/share/ShareAutomationTest.java` that run the same valid and invalid inputs through REST with an API token and the CLI, and compare results, resulting links and their JSON

### Implementation for User Story 7

- [ ] T114 [US7] Create `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` as in contracts/cli.md, calling only `SharedLinkService.create`, and add `CreateShareLinkCommand.ShortDescription` to `core/src/main/resources/hudson/cli/Messages.properties`
- [ ] T115 [P] [US7] Document `create` and the link JSON with examples for API users in `core/src/main/resources/jenkins/share/manage/RunShareAction/_api.jelly`, linked from the build's sharing page

**Checkpoint**: Quickstart scenario 17 and the CLI part of 14 pass.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Statistics, translations, whole-feature checks and release preparation.

- [ ] T116 [P] Create `core/src/main/java/jenkins/telemetry/impl/SharedLinks.java` with `description.jelly` in `core/src/main/resources/jenkins/telemetry/impl/SharedLinks/`: only the counts in FR-063, ending 12 months after release, with a test in `test/src/test/java/jenkins/telemetry/impl/SharedLinksTest.java` that no label, name, address, id or reference is included
- [ ] T117 [P] Write `test/src/test/java/jenkins/share/SharedLinkSecretsTest.java`: after creating, viewing, downloading, running again, delivering, failing and revoking, search captured logs at `ALL`, listener events, thread names and all of `JENKINS_HOME` for the link id and webhook address (FR-049, FR-055, FR-056)
- [ ] T118 [P] Write `test/src/test/java/jenkins/share/ShareConfigurationAsCodeTest.java` checking through `DescribableModel` or plain data binding that the settings in contracts/management-http.md can be set by those names. Do not add a Configuration as Code dependency
- [ ] T119 Add German, Spanish, French, Italian, Japanese, Brazilian Portuguese, Swedish and Traditional Chinese (`_de`, `_es`, `_fr`, `_it`, `_ja`, `_pt_BR`, `_sv_SE`, `_zh_TW`) properties files beside every English one in `core/src/main/resources/jenkins/share/` (FR-065)
- [ ] T120 Check the holder pages and dialog, built from `src/main/scss/share-page.scss` and `src/main/js/pages/share-dialog/index.js`, for keyboard use, focus, labels, contrast in light and dark, narrow screens and use without JavaScript on holder pages, and fix what is found
- [ ] T121 Run the load check in specs/001-shared-build-links/quickstart.md for SC-008, compare throughput with and without polling, and tune `core/src/main/java/jenkins/share/web/ShareContentCache.java` if a target is missed
- [ ] T122 Check the Teams address format in `core/src/main/java/jenkins/share/delivery/WebhookDestinations.java` against a newly generated webhook and correct R14 in `specs/001-shared-build-links/research.md` if it differs. If no Teams tenant is available, leave this task open and report it as a release blocker
- [ ] T123 Review all of `core/src/main/java/jenkins/share/` against the eight security rules in specs/001-shared-build-links/plan.md and the route table in contracts/holder-http.md, and fix any departure
- [ ] T124 Run all scenarios in specs/001-shared-build-links/quickstart.md, including Pipeline jobs, the secrets check and the resource root URL section
- [ ] T125 Run `mvn spotless:apply`, `yarn lint:fix` and the full test commands in specs/001-shared-build-links/quickstart.md, and confirm all pass

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (1) ─► Foundational (2) ─► US1 (3) ─┬─► US2 (4)   released together with US1
                                          ├─► US3 (5)
                                          ├─► US4 (6)
                                          ├─► US5 (7)
                                          ├─► US6 (8)
                                          └─► US7 (9)
                              all wanted stories ─► Polish (10)
```

### User Story Dependencies

- **US1**: Needs only the foundation.
- **US2**: Needs US1's service and `RunShareAction`. The switches themselves are in the foundation and are enforced by US1's `LinkGate`.
- **US3, US4, US5**: Each needs US1's router, page models and dialog. They do not need each other. T073 also uses `SharedLinkRow` from T059, and T083 also covers share again from T058 (both US2).
- **US6**: Needs US1 to create links, and US2 for the link list (T110), share again and revocation (T109).
- **US7**: Needs US1. Its tests cover whichever sections exist.

### Within Each User Story

- Tests first, and failing. Then records, services, routes and views, and the dialog last.
- A section becomes selectable only in its story's last task (T073, T083, T095), so an unfinished section can never be shared.

### Files Shared Between Stories

US3 to US6 all change `SharedLink.java`, `SharedLinkService.java`, `dialog.jelly` and `share-dialog/index.js`. US3 to US5 also change `SharedLinkRootAction.java` and `PageAssembler.java`. Changes are additions, but parallel developers should merge often.

### Parallel Opportunities

- Setup: T002 to T004
- Foundation: tests T005 to T010 together; then T011, T012, T016, T019, T020 and T022
- After US1: US2 and US7 in parallel, then US3 to US6 in parallel
- Within stories: all test tasks marked [P], and the implementation tasks shown below

---

## Parallel Examples

```text
US1  Tests: T026 T027 T028 T029 T030 T031 T032 T033 T034
     Then:  T040 T041 T042 T043 T044 T047, beside T035 → T036 → T037 → T038 → T039
US2  Tests: T055 T056 T057
     Then:  T058 and T059; after both, T060, T062 and T064 change different files
US3  Tests: T065 T066 T067
     Then:  T068 and T069
US4  Tests: T074 T075 T076
     Then:  T077; after it, T078 and T079 change different files
US5  Tests: T084 T085 T086
     Then:  T087 T088 T089 T092
US6  Tests: T096 T097 T098 T099 T100
     Then:  T101 T102 T103 T105 T108
US7  Tests: T112 T113
     Then:  T114 and T115
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Setup and Foundational.
2. Complete User Story 1 and validate it with its independent test.
3. Complete User Story 2. **Stop and validate** with quickstart scenarios 1 to 6.
4. This is the smallest version to release. Story 1 alone can be demonstrated but not released, because links could not be revoked.

### Incremental Delivery

1. US3 (artifacts), then US4 (related builds): the main requests of two design partners.
2. US5 (run again), US6 (delivery), US7 (automation), in any order.
3. After each story, run the isolation and refusal tests (T028, T029) again, since they cover every route.
4. Polish. T116 to T118 can start as soon as the stories they cover are done.

## Requirement Coverage

Implementing tasks only. Tests are listed in each story.

| Requirement | Tasks |
|---|---|
| FR-001 | T037 |
| FR-002 | T035, T038, T073 |
| FR-003 | T036, T038 |
| FR-004 | T012, T035, T039, T054 |
| FR-005 | T013 |
| FR-006 | T035, T037, T114 |
| FR-007 | T058, T060 |
| FR-008 | T058, T060 |
| FR-009 | T016, T018 |
| FR-010 | T017, T018 |
| FR-011 | T018, T035 |
| FR-012 | T018, T035, T058 |
| FR-013 | T040, T050, T051 |
| FR-014 | T041, T051 |
| FR-015 | T021, T041 |
| FR-016 | T041, T051, T052 |
| FR-017 | T044, T052 |
| FR-018 | T042, T046 |
| FR-019 | T045, T050, T082 |
| FR-020 | T046, T053 |
| FR-021 | T043, T051 |
| FR-022 | T048 |
| FR-023 | T051 |
| FR-024 | T077, T079, T082 |
| FR-025 | T079, T080 |
| FR-026 | T080, T083 |
| FR-027 | T081 |
| FR-028 | T081, T082 |
| FR-029 | T081 |
| FR-030 | T077, T079 |
| FR-031 | T071 |
| FR-032 | T071 |
| FR-033 | T069 |
| FR-034 | T069 |
| FR-035 | T069, T070, T071 |
| FR-036 | T072 |
| FR-037 | T071 |
| FR-038 | T090, T093 |
| FR-039 | T090 |
| FR-040 | T093, T095 |
| FR-041 | T087, T090 |
| FR-042 | T093, T094 |
| FR-043 | T089, T090, T091 |
| FR-044 | T092 |
| FR-045 | T106, T109 |
| FR-046 | T103, T104 |
| FR-047 | T102, T104 |
| FR-048 | T104, T110, T111 |
| FR-049 | T101, T104, T108 |
| FR-050 | T107, T111 |
| FR-051 | T104, T107, T110 |
| FR-052 | T060, T062, T063 |
| FR-053 | T064 |
| FR-054 | T058, T060, T062, T064 |
| FR-055 | T013, T023, T025, T039, T059 |
| FR-056 | T013, T014, T101, T107 |
| FR-057 | T013, T017 |
| FR-058 | T017 |
| FR-059 | T019, T020, T021, T062 |
| FR-060 | T015 |
| FR-061 | T024 |
| FR-062 | T022, T023, T051 |
| FR-063 | T116 |
| FR-064 | T049, T050 |
| FR-065 | T052, T119 |

---

## Notes

- **Decision: artifact listing is in US3.** plan.md puts it in step 2, but also says that Artifacts cannot be chosen until step 4. Listing and download are therefore built and tested together.
- **Decision: added classes.** `PageAssembler`, `SharedLinksTabFactory`, `SharedLinkRow`, `WebhookCards`, `RerunSlot` and `Delivery` are named here but only implied in plan.md.
- **Pipeline**: `test/pom.xml` has no Pipeline job plugin. T076 uses a test job type that is not an `AbstractProject`, and T124 covers real Pipeline jobs.
- Commit after each task or logical group, and stop at any checkpoint to validate the story.
