---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md's working gate "Behaviour changes covered by automated tests in `core` and `test`" and research R25 (requirement-named security tests) make them part of the plan. Test tasks sit at the end of each story phase; they are not required to be written first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US7)
- Every task names the file(s) it touches, relative to the repository root

## Path Conventions

Existing multi-module Maven project, no new module (plan.md "Structure Decision"):

- Java: `core/src/main/java/jenkins/share/` (new package), plus named edits in `core/src/main/java/hudson/`
- Jelly views and messages: `core/src/main/resources/jenkins/share/`, mirroring the Java package of the class a view belongs to (so views of `jenkins.share.holder.SharedBuildPage` are under `core/src/main/resources/jenkins/share/holder/SharedBuildPage/`)
- Front end: `src/main/js/pages/share/`, `src/main/scss/pages/_share.scss`, `webpack.config.js`
- Unit tests: `core/src/test/java/jenkins/share/`; integration tests (`@WithJenkins`): `test/src/test/java/jenkins/share/`; Vitest: `src/test/js/`

## Conventions for every task

- Design references: `R<n>` is a section of research.md; `FR-…`/`SC-…` are in spec.md; field constraints are cited as data-model.md `Entity.field` and are not restated here.
- New public API is limited to contracts/extension-points.md and marked `@since TODO`; every other new class is `@Restricted(NoExternalUse.class)`.
- User-visible text goes in `core/src/main/resources/jenkins/share/Messages.properties` or the view's own `.properties`; Jelly files use `escape-by-default='true'`; no inline script or style.
- State-changing endpoints are `@RequirePOST` and check permission themselves.
- Log lines, audit events and management URLs use data-model.md `ShareLink.ref`, never `ShareLink.id` (FR-047).

## Decisions taken while generating tasks

Nobody was available to confirm these; each is a judgement call that can be revisited.

1. **Tests are included** (see above), placed after implementation in each phase.
2. **The Tests section (FR-022) is built in User Story 1**, after Console, because US1's first acceptance scenario selects it. It is a separable group (T038 to T041); US1's independent test passes without it.
3. **Delete/rename listeners are Foundational** (plan.md build order), but their acceptance tests are in User Story 2, where the scenarios are.
4. **`SectionPolicy` is Foundational and complete for permissions** (FR-004 for all five sections); the "applies to this build" checks for Tests and Related builds are added in the stories that introduce those sections.
5. **Stored sub-records are added to `ShareLink` by the story that first needs them** (`Transfer` in US3, `sharerReadable` in US4, `RerunRecord` in US5, `Delivery` in US6), so US1 and US2 ship without unused fields.
6. **`allowedWebhookHosts` is added to the settings in US6**, the only story that reads it.
7. **Resource root URL support (R11) is in User Story 1**, since FR-006 defines the link URL that story returns.
8. **Two webpack entries**: `pages/share/dialog` (signed-in dialog) and `pages/share/holder` (the bundle research.md calls `share.js`).
9. **The per-build section cache (R22), telemetry (FR-048) and the seven non-English locales are in the final phase**; nothing in a story depends on them.
10. **`.specify/memory/constitution.md` is an unfilled template**, so no constitutional gates were applied; plan.md's working gates are the conventions above.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package, availability flag, message bundle and front-end entries that everything else hangs from

- [X] T001 Create package `jenkins.share` with `core/src/main/java/jenkins/share/SharedBuildLinks.java`: `isAvailable()` reading system property `jenkins.share.SharedBuildLinks.PREVIEW` through `SystemProperties` (R23), the logger `jenkins.share.SharedBuildLinks` (R20), and `package-info.java`
- [X] T002 [P] Create the message bundle `core/src/main/resources/jenkins/share/Messages.properties` with the fixed-page texts and the error messages for every code in contracts/management-api.md ("Errors" table), so dialog, REST and CLI share one source (R24)
- [X] T003 [P] Add webpack entries `pages/share/dialog` and `pages/share/holder` in `webpack.config.js`, with stub modules `src/main/js/pages/share/dialog.js` and `src/main/js/pages/share/holder.js`, and `src/main/scss/pages/_share.scss` imported from `src/main/scss/pages/_index.scss`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, link record and store, the one creation path, and the per-request gate. Nothing under `/share/` or `<build URL>/share/` can exist without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create enum `core/src/main/java/jenkins/share/Section.java` with the five members and external names in data-model.md §2 "Section (enum)", including parsing of external names that rejects unknown values
- [X] T005 Add `Run.SHARE` to `core/src/main/java/hudson/model/Run.java` (group `Run.PERMISSIONS`, scope `RUN`, implied by `Item.READ` unless system property `hudson.model.Run.SHARE_IMPLIED_BY_READ=false`, R7, FR-049) and its description `Run.SharePermission.Description` in `core/src/main/resources/hudson/model/Messages.properties`
- [X] T006 Create `core/src/main/java/jenkins/share/SharedBuildLinksConfiguration.java` (`GlobalConfiguration`, no own config page) with the fields data-model.md `SharedBuildLinksConfiguration.enabled`, `SharedBuildLinksConfiguration.maxLifetimeDays` and `SharedBuildLinksConfiguration.disabledSections`, enforcing the rule column of each in the setters (depends on T004)
- [X] T007 Edit `core/src/main/java/jenkins/install/SetupWizard.java` so the new-install branch of `init` sets data-model.md `SharedBuildLinksConfiguration.enabled` to true; upgraded controllers keep the default (R23, FR-015) (depends on T006)
- [X] T008 Create `core/src/main/java/jenkins/share/ShareLink.java` with nested `Revocation`, holding the fields data-model.md `ShareLink.idHash`, `ShareLink.ref`, `ShareLink.id`, `ShareLink.jobFullName`, `ShareLink.buildNumber`, `ShareLink.buildStartTime`, `ShareLink.label`, `ShareLink.sections`, `ShareLink.sharerId`, `ShareLink.created`, `ShareLink.expires`, `ShareLink.keptBuild`, `ShareLink.views`, `ShareLink.firstOpened` and `ShareLink.revoked`; id generation and hashing per R4; derived states (Live, Revoked, Expired) computed per data-model.md §1 "Derived state", never stored; a per-link lock object (depends on T004)
- [X] T009 Create `core/src/main/java/jenkins/share/ShareLinkStore.java`: one `XmlFile` per link at `$JENKINS_HOME/shared-build-links/<idHash>.xml` keyed by data-model.md `ShareLink.idHash`; in-memory indexes by `idHash`, `ref`, `(jobFullName, buildNumber)` and `sharerId` (data-model.md §10); loaded by `@Initializer(after = JOB_LOADED)`; save, delete, rename-job (rewrites data-model.md `ShareLink.jobFullName`); view counters (data-model.md `ShareLink.views`, `ShareLink.firstOpened`) kept in memory and flushed at most every 30 seconds and on shutdown (R5) (depends on T008)
- [X] T010 [P] Create `core/src/main/java/jenkins/share/SharePermissions.java`: `checkCanShare(run)` requiring `Run.SHARE` and an authenticated caller (anonymous and SYSTEM refused whatever they hold, R7, FR-005), plus `canRevoke(link, run)` and `isSharer(link)` helpers for the permissions table in spec.md (depends on T005, T008)
- [X] T011 [P] Create `core/src/main/java/jenkins/share/SharingRestriction.java` (extension point, contracts/extension-points.md) and add `isSharingAllowed(Job)` to `core/src/main/java/jenkins/share/SharedBuildLinks.java`, consulting every `SharingRestriction` for the job and each ancestor that is an `Item` (R9)
- [X] T012 [P] Create `core/src/main/java/jenkins/share/SectionPolicy.java`: per-section `{available, reasonUnavailable}` for a run and user, covering controller-wide switches (data-model.md `SharedBuildLinksConfiguration.disabledSections`), the "Sharer needs" column of data-model.md §2, and the "Applies to build when" column for CONSOLE, ARTIFACTS and RERUN (R8, FR-003, FR-004); TESTS and RELATED applicability are stubs filled in by T040 and T073 (depends on T004, T005, T006)
- [X] T013 [P] Create `core/src/main/java/jenkins/share/LifetimePolicy.java`: preset days, custom date and instant resolution, extend limit, and the kept-build rule that decides data-model.md `ShareLink.expires` and `ShareLink.keptBuild` at creation, all bounded by data-model.md `SharedBuildLinksConfiguration.maxLifetimeDays` (R18, FR-010 to FR-012) (depends on T006)
- [X] T014 [P] Create `core/src/main/java/jenkins/share/SharedLinkListener.java` and `core/src/main/java/jenkins/share/SharedLinkEvent.java` (with nested `DeliveryOutcome`) exactly as in contracts/extension-points.md, plus a `fire…` helper on each event type that also writes the INFO log line (R20, FR-047)
- [X] T015 Create `core/src/main/java/jenkins/share/ShareLinkService.java` with `CreateRequest` and `create(run, request)`: the single creation path for dialog, REST and CLI, applying every item of data-model.md §1 "Validation" that does not concern downloads or delivery (label per data-model.md `ShareLink.label`, sections per data-model.md `ShareLink.sections`, expiry per data-model.md `ShareLink.expires`), throwing a typed `ShareLinkException` carrying the error codes of contracts/management-api.md, building the link URL (root URL only for now), saving through the store and firing `onCreated` (depends on T009, T010, T011, T012, T013, T014)
- [X] T016 Create `core/src/main/java/jenkins/share/LinkGrant.java` and `core/src/main/java/jenkins/share/ShareLinkGate.java`: `resolve(id)` performing the five ordered checks of R3 on every call, loading job and build inside a narrow `ACL.as2(ACL.SYSTEM2)` block, comparing data-model.md `ShareLink.buildStartTime` and deleting the link on mismatch (R6), counting the view; `LinkGrant.require(Section)` failing with the unknown-address 404 when the section is absent from the link or switched off controller-wide (depends on T009, T011)
- [X] T017 Create `core/src/main/java/jenkins/share/ShareRootAction.java` (`UnprotectedRootAction`, URL name `share`) whose `getDynamic` is the only way into an address under a link and calls the gate on every request; fixed self-contained 404 and 410 pages in `core/src/main/resources/jenkins/share/ShareRootAction/notFound.jelly` and `gone.jelly` with no build information; the response headers listed in contracts/link-holder-api.md on every response including errors; no session creation (R3, R10, FR-017, FR-025). Until T027 it returns the 404 page for a valid link (depends on T016)
- [X] T018 Create `core/src/main/java/jenkins/share/ShareLinkListeners.java`: `RunListener.onDeleted` and `ItemListener.onDeleted` remove links; `ItemListener.onLocationChanged` rewrites data-model.md `ShareLink.jobFullName` for the moved job and everything under a moved folder (R6, FR-018) (depends on T009)
- [X] T019 [P] Unit tests `core/src/test/java/jenkins/share/LifetimePolicyTest.java` (presets, custom date at the boundary, past dates, kept build, extend limit) and `core/src/test/java/jenkins/share/SectionTest.java` (external names)
- [X] T020 [P] Integration test `test/src/test/java/jenkins/share/ShareLinkStoreTest.java`: save and reload across restart, id never stored in clear text or in a file name, indexes consistent after rename and delete
- [X] T021 Integration test `test/src/test/java/jenkins/share/ShareLinkGateTest.java`: each of the five R3 checks gives the status in contracts/link-holder-api.md, unknown and malformed ids are indistinguishable, preview flag off means nothing is served, every response carries the required headers and no `Set-Cookie`

**Checkpoint**: Links can be created through `ShareLinkService` and are validated at `/share/<id>/`, which serves only the fixed pages. User stories can start.

---

## Phase 3: User Story 1 - Share a build and have an outsider view it (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates a link from the build page (or REST) and copies its URL; an outsider with no session sees the Summary and exactly the chosen sections, as HTML and JSON, and nothing else.

**Independent Test**: On a controller with no anonymous access, create a link with Console on for a finished build, open the URL with no session, and confirm Summary and Console appear while tests, artifacts, related, rerun and every other Jenkins URL stay unreachable (quickstart.md scenario 1).

### Creating a link (build page and REST)

- [X] T022 [US1] Create `core/src/main/java/jenkins/share/ShareRunAction.java` with a `TransientActionFactory<Run>` at `<build URL>/share/`: sidebar entry and "⋯" menu entry shown only under FR-001's conditions, `GET options` (per-section availability and explanation from `SectionPolicy`, lifetime presets, maximum expiry, kept-build flag) and `POST create` with the JSON request, `201` response and error mapping of contracts/management-api.md, all delegating to `ShareLinkService` (R19, FR-008)
- [X] T023 [US1] Create views `core/src/main/resources/jenkins/share/ShareRunAction/index.jelly`, `dialog.jelly` and `index.properties`: label, section rows each with a one-line explanation and greyed-out reason, lifetime presets and custom date, result panel with the URL and `l:copyButton` (FR-002, FR-003, FR-006); edit `core/src/main/resources/hudson/model/Run/new-build-page.jelly` and `index.jelly` only if the action cannot place the Share entry itself
- [X] T024 [US1] Implement the dialog in `src/main/js/pages/share/dialog.js` using `src/main/js/components/dialogs`: load `options`, post `create`, show the server's message on error, show the URL and Copy on success; styles in `src/main/scss/pages/_share.scss` (SC-001)

### Viewing a link

- [X] T025 [P] [US1] Create view models `core/src/main/java/jenkins/share/view/SharedBuildView.java` and `core/src/main/java/jenkins/share/view/SummaryView.java` as exported plain beans matching the `label`, `build` and `sections` parts of the `api/json` schema in contracts/link-holder-api.md, holding no `Run`, `Job`, `Action`, `User` or `ShareLink` reference (data-model.md §11); description rendered through the configured `MarkupFormatter` (R10)
- [X] T026 [P] [US1] Create the holder skeleton `core/src/main/resources/jenkins/share/holder/SharedBuildPage/_layout.jelly`: no `l:layout`, label as `<title>` and heading, section tabs, stylesheet and `pages/share/holder` bundle by absolute main-root URL, no header, search, sidebar, breadcrumb, login link or page decorators (R10, FR-019)
- [X] T027 [US1] Create `core/src/main/java/jenkins/share/holder/SharedBuildPage.java` bound to a `LinkGrant`, building `SharedBuildView` per request, with `index.jelly` and `summary.jelly` under `core/src/main/resources/jenkins/share/holder/SharedBuildPage/`; return it from `ShareRootAction.getDynamic` in `core/src/main/java/jenkins/share/ShareRootAction.java`; any sub-path it does not define gives the fixed 404 (depends on T025, T026)
- [X] T028 [US1] Create `core/src/main/java/jenkins/share/holder/ConsoleSection.java` reached from `SharedBuildPage.getConsole()` after `grant.require(CONSOLE)`: HTML page from `run.getLogText()`, `progressiveHtml?start=` with `X-Text-Size` and `X-More-Data`, `text` as a `text/plain` attachment, `rel="noopener noreferrer"` on links in output; view `core/src/main/resources/jenkins/share/holder/ConsoleSection/index.jelly`; add `console` to `SharedBuildView` (R12, FR-022)
- [X] T029 [US1] Create `core/src/main/java/jenkins/share/holder/ShareApi.java` serving `GET /share/<id>/api/json` from the same `SharedBuildView`, JSON flavour only (no XML, XPath, JSONP), keys for absent sections omitted (R24, FR-024)
- [X] T030 [US1] Implement console polling in `src/main/js/pages/share/holder.js`: poll `console/progressiveHtml` every 5 seconds while `X-More-Data` is true, stop when the build finishes, make no request for a finished build, use no cookies or web storage (R12, FR-023)
- [X] T031 [US1] Resource root URL support (R11, FR-006): allow the `/share/` prefix in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`; build link URLs from the resource root URL when configured in `core/src/main/java/jenkins/share/ShareLinkService.java`; answer `307` to the resource domain before the gate runs in `core/src/main/java/jenkins/share/ShareRootAction.java`

### Tests for User Story 1

- [X] T032 [P] [US1] Integration test `test/src/test/java/jenkins/share/ShareLinkCreateTest.java`: dialog options and `POST create` happy path, expiry 7 days out, every error code of contracts/management-api.md that applies without delivery, `url` returned to the creator only (scenarios 1, 8)
- [X] T033 [P] [US1] Integration test `test/src/test/java/jenkins/share/AnonymousCannotShareTest.java`: on a controller granting anonymous Job/Read and Run/Share, every creation route is refused `403 not-authenticated` (FR-005, scenario 9)
- [X] T034 [P] [US1] Integration test `test/src/test/java/jenkins/share/SharedBuildPageTest.java`: no session, no `Set-Cookie`, no login prompt, sidebar, breadcrumb or search; summary fields present; label with markup shown as text; running build exposes progressive console; `<root>/job/…` still requires login (scenarios 2, 5; quickstart 1.6)
- [X] T035 [US1] Integration test `test/src/test/java/jenkins/share/ShareRouteMatrixTest.java`: parametrised over every address in contracts/link-holder-api.md and every combination of sections, asserting served or fixed 404 exactly per the "Section" column, plus a set of non-contract paths (`artifact/`, `api/xml`, `ws/`, `config.xml`, action URLs) that must be 404; includes 40 links with different sections on one build (FR-020, SC-002, scenario 3). Rows for sections not yet implemented assert 404 and are extended by T066, T076, T085
- [X] T036 [P] [US1] Integration test `test/src/test/java/jenkins/share/ShareLinkIsolationTest.java`: two links to one build opened in both orders never show each other's console, label, address or counters, in HTML and JSON; `api/json` matches the schema and section limits (FR-021, FR-024, scenarios 4, 6)
- [X] T037 [P] [US1] Vitest spec `src/test/js/share-holder.test.js` for console polling start, 5-second cadence and stop conditions in `src/main/js/pages/share/holder.js`

### Tests section (separable; see decision 2; done after the tests above)

- [X] T038 [P] [US1] Create the extension point `core/src/main/java/jenkins/share/tests/SharedTestResultsProvider.java` with immutable data classes `SharedTestSummary.java` and `SharedTestCase.java` in the same package, as in contracts/extension-points.md (R13)
- [X] T039 [US1] Create `core/src/main/java/jenkins/share/tests/JUnitPluginTestResultsProvider.java`: lowest-priority bridge reading the junit plugin's `AbstractTestResultAction` through the plugin class loader; verify the called methods against the junit plugin version pinned in `test/pom.xml` and record them in the class Javadoc (R13 VERIFY)
- [X] T040 [US1] Create `core/src/main/java/jenkins/share/holder/TestsSection.java` (after `grant.require(TESTS)`): summary and `case/<caseId>/` pages, with view models `core/src/main/java/jenkins/share/view/TestSummaryView.java` and `TestCaseView.java` and views under `core/src/main/resources/jenkins/share/holder/TestsSection/`; empty state when the build has no results; add `tests` to `SharedBuildView`; fill in TESTS applicability in `core/src/main/java/jenkins/share/SectionPolicy.java`
- [X] T041 [P] [US1] Integration test `test/src/test/java/jenkins/share/SharedTestsSectionTest.java`: summary and case pages for a build with junit results, empty state, 404 without the section, no junit-plugin URL reachable under the link

**Checkpoint**: User Story 1 works on its own: create, copy, open, read. Links end only by expiry at this point.

---

## Phase 4: User Story 2 - Links expire, can be revoked, and can be switched off (Priority: P1)

**Goal**: Sharers, job owners and administrators can see, extend and revoke links; job, folder and controller switches suspend them; limits are enforced and kept builds handled.

**Independent Test**: Create a link, confirm it opens, revoke it and confirm the very next request is 410; repeat with expiry, the per-job switch and the controller switch (quickstart.md scenario 2).

### Implementation for User Story 2

- [X] T042 [US2] Add `revoke(link, actor)` and `extend(link, newExpiry)` to `core/src/main/java/jenkins/share/ShareLinkService.java`: revoke sets data-model.md `ShareLink.revoked` under the permissions table in spec.md (FR-013); extend re-applies data-model.md §1 "Validation" including FR-004 and sets data-model.md `ShareLink.expires` within the extend limit (FR-011); both fire the audit event
- [X] T043 [US2] Add `GET api/json` (list item schema of contracts/management-api.md), `POST links/<ref>/revoke` and `POST links/<ref>/extend` to `core/src/main/java/jenkins/share/ShareRunAction.java`; the usable `url` (decrypting data-model.md `ShareLink.id`) only when the caller is the link's sharer (FR-044) (depends on T042)
- [X] T044 [US2] Add the build's live-link list to `core/src/main/resources/jenkins/share/ShareRunAction/index.jelly` (new `links.jelly`): label, sections, sharer, expiry or "no expiry (kept build)", views, Extend and Revoke; wire the buttons in `src/main/js/pages/share/dialog.js` (FR-044, scenario 8) (depends on T043)
- [X] T045 [P] [US2] Create `core/src/main/java/jenkins/share/DisallowSharingJobProperty.java` (`OptionalJobProperty<Job<?,?>>`) with a `SharingRestriction` implementation and `core/src/main/resources/jenkins/share/DisallowSharingJobProperty/config.jelly` ("Don't allow sharing builds of this job"), per data-model.md §8 (FR-014)
- [X] T046 [P] [US2] Create `core/src/main/java/jenkins/share/ItemGroupSharingAction.java` (+ `TransientActionFactory`) for any `AbstractItem` that is an `ItemGroup`: page `<folder URL>/sharedBuildLinks/` and `POST configSubmit` with Item/Configure, storing `{disallowed}` in `<item root dir>/sharedBuildLinks.xml` per data-model.md §8, cached and invalidated on save, rename and delete, exposed as a `SharingRestriction`; views under `core/src/main/resources/jenkins/share/ItemGroupSharingAction/` (R9)
- [X] T047 [P] [US2] Create `core/src/main/java/jenkins/share/SharedLinksJobAction.java` (+ factory; a `jenkins.model.Tab` on the new job page and a sidebar entry on the classic page), visible with Job/Configure: `GET <job URL>/sharedLinks/` and `POST revoke` taking repeatable `ref`; views under `core/src/main/resources/jenkins/share/SharedLinksJobAction/` (FR-045) (depends on T042)
- [X] T048 [US2] Create `core/src/main/java/jenkins/share/SharedBuildLinksManagement.java` (`ManagementLink`, Security category, `manage/sharedBuildLinks/`): settings form and `POST configSubmit` for data-model.md `SharedBuildLinksConfiguration.enabled`, `SharedBuildLinksConfiguration.maxLifetimeDays` and `SharedBuildLinksConfiguration.disabledSections`; table of all links from the store with server-side filters `job`, `sharer`, `expiresBefore`, `expiresAfter`; `POST revoke` for bulk revoke with the existing row-selection component; views under `core/src/main/resources/jenkins/share/SharedBuildLinksManagement/` (FR-015, FR-046) (depends on T042)
- [X] T049 [US2] On saving a lower data-model.md `SharedBuildLinksConfiguration.maxLifetimeDays` in `core/src/main/java/jenkins/share/SharedBuildLinksConfiguration.java`, shorten every link whose data-model.md `ShareLink.expires` is later than now plus the new maximum (R18, edge case "Maximum lifetime lowered")
- [X] T050 [US2] Kept builds (FR-012, R18): call into `jenkins.share` from `keepLog(boolean)` in `core/src/main/java/hudson/model/Run.java` so that unmarking gives links with data-model.md `ShareLink.keptBuild` set an expiry of now plus the maximum and clears the flag; add the same correction to `core/src/main/java/jenkins/share/ShareLinkGate.java` as a backstop
- [X] T051 [P] [US2] Create `core/src/main/java/jenkins/share/ShareLinkMaintenance.java` (daily `AsyncPeriodicWork`): purge links 30 days after they were revoked or expired, and apply the kept-build backstop to every no-expiry link (R5, R18)
- [X] T052 [US2] Hide Share and refuse `options`/`create` with `sharing-disallowed` while the feature is off or sharing is disallowed for the job or an ancestor, in `core/src/main/java/jenkins/share/ShareRunAction.java` and `core/src/main/java/jenkins/share/ShareLinkService.java` (scenarios 3, 4)

### Tests for User Story 2

- [X] T053 [P] [US2] Integration test `test/src/test/java/jenkins/share/ShareLinkRevocationTest.java`: after revoke by sharer, job owner and administrator the very next request to every address under the link is 410 with no build content; a sharer without Run/Share can no longer revoke or extend; expired link gives 410; purge turns 410 into 404 after 30 days (SC-003, scenarios 1, 2)
- [X] T054 [P] [US2] Integration test `test/src/test/java/jenkins/share/SharingSwitchesTest.java`: job property, folder switch (cloudbees-folder), nested folders and controller switch each suspend links on the next request and restore them when reversed; no creation meanwhile; a section turned off controller-wide disappears from existing links and returns (scenarios 3, 4)
- [X] T055 [P] [US2] Integration test `test/src/test/java/jenkins/share/ShareLinkLifetimeTest.java`: 45 days refused at a 30-day maximum with `lifetime-exceeds-maximum`; extend up to the maximum from today and no later; lowering the maximum shortens links; kept-build link has no expiry, gains one when unmarked, and marking later does not remove an expiry (SC-004, scenarios 5, 6)
- [X] T056 [P] [US2] Integration test `test/src/test/java/jenkins/share/ShareLinkLifecycleTest.java`: deleting the build or job removes links (404); renaming and moving a job or its folder keeps the same address working; a job deleted and recreated with the same name does not revive the link; link opens after its sharer is deleted or disabled (SC-005, scenarios 7, 11, 12)
- [X] T057 [P] [US2] Integration test `test/src/test/java/jenkins/share/ShareLinkManagementTest.java`: build list visible with Run/Share and `url` only to the sharer; job tab and revoke need Job/Configure; admin page needs Overall/Administer, validates 1–180, filters and bulk-revokes; every state-changing endpoint rejects GET (scenarios 8, 9, 10)

**Checkpoint**: User Stories 1 and 2 together are the shippable minimum: links can be created, viewed, and reliably stopped.

---

## Phase 5: User Story 3 - Share artifacts with a download limit (Priority: P2)

**Goal**: A link can include Artifacts with resumable downloads and a hard download limit.

**Independent Test**: Create a link with Artifacts and a limit of 1, download a file completely, then confirm a second download is refused with the "downloads have been used" text while the Summary still loads (quickstart.md scenario 3).

### Implementation for User Story 3

- [X] T058 [P] [US3] Create `core/src/main/java/jenkins/share/Transfer.java` with the fields data-model.md `Transfer.path`, `Transfer.length`, `Transfer.covered` and `Transfer.closed`, and range arithmetic (overlap test, add range, cut back to bytes written, whole-file coverage)
- [X] T059 [US3] Add data-model.md `ShareLink.downloadLimit`, `ShareLink.transfers` and `ShareLink.downloadsCompleted` to `core/src/main/java/jenkins/share/ShareLink.java`; accept and validate `downloadLimit` in `CreateRequest` in `core/src/main/java/jenkins/share/ShareLinkService.java` (`invalid-download-limit`; only with Artifacts), and expose it in `options`/`create` in `core/src/main/java/jenkins/share/ShareRunAction.java` (depends on T058)
- [X] T060 [US3] Create `core/src/main/java/jenkins/share/holder/DownloadLedger.java` implementing the slots-and-coverage rules of R14 under the link's lock, upholding the invariants of data-model.md §3 "Transfer" (reservation saved before the first byte, coverage cut back when a response ends early, open transfers closed at start-up per data-model.md `Transfer.closed`); unlimited links only increment data-model.md `ShareLink.downloadsCompleted` (depends on T059)
- [X] T061 [US3] Create `core/src/main/java/jenkins/share/holder/ArtifactsSection.java` reached from `SharedBuildPage.getArtifacts()` after `grant.require(ARTIFACTS)`: list, `file/<relative path>` (GET and HEAD, exact match against `run.getArtifacts()`, served from `run.getArtifactManager().root()` without following links out of the root or redirecting, attachment with original name, single-range `206`, `416`, CSP as `DirectoryBrowserSupport`), `all.zip` using one slot, and the `403` text of FR-032; responses per "Artifact download responses" in contracts/link-holder-api.md (depends on T060)
- [X] T062 [P] [US3] Create `core/src/main/java/jenkins/share/view/ArtifactView.java` and the view `core/src/main/resources/jenkins/share/holder/ArtifactsSection/index.jelly` (list, downloads used of limit, used-up message, empty state); add `artifacts` to `core/src/main/java/jenkins/share/view/SharedBuildView.java` per the `api/json` schema
- [X] T063 [US3] Add the download-limit choice to `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly` and `src/main/js/pages/share/dialog.js`, and "downloads used" to `core/src/main/resources/jenkins/share/ShareRunAction/links.jelly` and the list item JSON (FR-002, FR-044)

### Tests for User Story 3

- [X] T064 [P] [US3] Unit test `core/src/test/java/jenkins/share/TransferTest.java` and `core/src/test/java/jenkins/share/holder/DownloadLedgerTest.java`: resume and segmented ranges use one slot, overlapping range needs a new slot, early end frees unwritten bytes, limit N never yields more than N files' worth under any interleaving
- [X] T065 [P] [US3] Integration test `test/src/test/java/jenkins/share/SharedArtifactsDownloadTest.java`: original file names, range resume totals one download, five simultaneous downloads at limit 1 yield one, repeated partial requests cannot exceed the limit, used-up `403` text while other sections keep working, zip uses one, state survives restart, path traversal and non-artifact paths 404 (SC-007, scenarios 1 to 5)
- [X] T066 [P] [US3] Integration test `test/src/test/java/jenkins/share/ArtifactsSectionPermissionTest.java`: with the artifacts permission enabled and not granted, Artifacts is unavailable in `options` and `create` gives `403 section-not-permitted`; a build with no artifacts shows the empty state (scenario 6); extend the ARTIFACTS rows of `test/src/test/java/jenkins/share/ShareRouteMatrixTest.java`

**Checkpoint**: Artifacts can be shared with a limit that holds under concurrent and partial requests.

---

## Phase 6: User Story 4 - Follow related builds (Priority: P2)

**Goal**: A link with Related builds lists the upstream chain and downstream builds and serves each on its own page under the link, only when verifiably connected and eligible.

**Independent Test**: Share a build with one upstream and one downstream build with Related builds and Console on; follow both; request a related address for an unrelated build and confirm it is refused (quickstart.md scenario 4).

### Implementation for User Story 4

- [X] T067 [P] [US4] Create `core/src/main/java/jenkins/share/related/RelatedBuildIndex.java`: in-memory upstream/downstream edge set for watched builds (data-model.md §10), fed by upstream causes, a bounded background back-fill when a build becomes watched (link created, start-up, node discovered) and entries dropped when builds are deleted; holder requests never scan (R15)
- [X] T068 [US4] Add data-model.md `ShareLink.sharerReadable` to `core/src/main/java/jenkins/share/ShareLink.java` and create `core/src/main/java/jenkins/share/related/SharerAccess.java`: live check by impersonating the sharer for `Item.READ`, recording each verdict, falling back to the last recorded verdict when the account cannot be impersonated, and "no verdict" meaning not eligible (R15, FR-029); rewrite its keys on rename/move in `core/src/main/java/jenkins/share/ShareLinkStore.java`
- [X] T069 [US4] Create `core/src/main/java/jenkins/share/related/RelatedBuildResolver.java`: breadth-first walk from the shared build over index edges through eligible builds only (sharing allowed per `SharedBuildLinks.isSharingAllowed`, sharer verdict per `SharerAccess`), bounded to 10 hops and 200 builds, evaluated on every request and never cached; returns direct neighbours for a page and a reachability answer for an address without loading the named build first (FR-028) (depends on T067, T068)
- [X] T070 [US4] Feed the index from `RunListener.onStarted` in `core/src/main/java/jenkins/share/ShareLinkListeners.java` and start watching a build when a link with RELATED is created or loaded, in `core/src/main/java/jenkins/share/ShareLinkService.java` and `core/src/main/java/jenkins/share/ShareLinkStore.java` (FR-026, scenario 4)
- [X] T071 [US4] Create `core/src/main/java/jenkins/share/holder/RelatedSection.java` (after `grant.require(RELATED)`) serving `related/` and resolving `related/<job full name>/<number>/` (folder segments URL-decoded) through the resolver, answering the fixed 404 for anything unreachable; and `core/src/main/java/jenkins/share/holder/RelatedBuildPage.java` exposing Summary, Console and Tests if on the link, `api/json` and its own related list, with no route to `ArtifactsSection` or `RerunSection` (FR-027) (depends on T069)
- [X] T072 [P] [US4] Create `core/src/main/java/jenkins/share/view/RelatedBuildView.java` and views `core/src/main/resources/jenkins/share/holder/RelatedSection/index.jelly` and `core/src/main/resources/jenkins/share/holder/RelatedBuildPage/index.jelly` (reusing `_layout.jelly`); add `related` to `core/src/main/java/jenkins/share/view/SharedBuildView.java` per the `api/json` schema
- [X] T073 [US4] Fill in RELATED applicability ("at least one related build") in `core/src/main/java/jenkins/share/SectionPolicy.java` so the dialog greys it out when there are none (FR-003)

### Tests for User Story 4

- [X] T074 [P] [US4] Unit test `core/src/test/java/jenkins/share/related/RelatedBuildResolverTest.java`: reachability over a synthetic edge set, hop and size bounds, an ineligible build cuts off everything reachable only through it
- [X] T075 [P] [US4] Integration test `test/src/test/java/jenkins/share/RelatedBuildsTest.java`: upstream chain and downstream listed with job name, number and result; a downstream build started after link creation appears; related pages show Summary and the link's Console/Tests and their own list, never artifacts or Run again; index rebuilt after restart (scenarios 1 to 4)
- [X] T076 [P] [US4] Integration test `test/src/test/java/jenkins/share/RelatedAddressForgeryTest.java`: unrelated job, non-existent build number and job, and a link without RELATED all give the identical 404; a job with sharing off or unreadable by the sharer is neither listed nor reachable, nor is anything behind it; a deleted sharer keeps recorded verdicts and the shared build itself keeps working (FR-028, FR-029, scenarios 5 to 7); extend the RELATED rows of `test/src/test/java/jenkins/share/ShareRouteMatrixTest.java`

**Checkpoint**: Related builds are reachable only when connected and eligible; uncertainty fails closed.

---

## Phase 7: User Story 5 - Let a link holder run the build again (Priority: P3)

**Goal**: A link with Re-run lets the holder queue a new build with edited string and choice parameters and watch its number and result.

**Independent Test**: Share a parameterized build with Re-run on, press Run again with no session, change one string parameter, and confirm a new build is queued with that value, the right cause, and its progress shown on the link page (quickstart.md scenario 5).

### Implementation for User Story 5

- [X] T077 [P] [US5] Create `core/src/main/java/jenkins/share/SharedLinkCause.java` with the fields data-model.md `SharedLinkCause.label`, `SharedLinkCause.sharerId` and `SharedLinkCause.linkRef`, the short description of FR-035 from `Messages.properties`, and `core/src/main/resources/jenkins/share/SharedLinkCause/description.jelly` (public API, contracts/extension-points.md)
- [X] T078 [P] [US5] Create `core/src/main/java/jenkins/share/RerunRecord.java` with the fields data-model.md `RerunRecord.queueId`, `RerunRecord.buildNumber` and `RerunRecord.requestedAt`, and add data-model.md `ShareLink.reruns` to `core/src/main/java/jenkins/share/ShareLink.java`
- [X] T079 [P] [US5] Create `core/src/main/java/jenkins/share/ShareCrumbExclusion.java` covering exactly `POST /share/<id>/rerun` and nothing else (R16)
- [X] T080 [US5] Create `core/src/main/java/jenkins/share/holder/RerunSection.java` reached from `SharedBuildPage.getRerun()` after `grant.require(RERUN)` and a job-buildable check (404 otherwise): `GET rerun/` form, `POST rerun` building parameters per R16 (edit only exact `StringParameterDefinition` and `ChoiceParameterDefinition`, validate choices, keep every other value object, ignore unknown names), queueing inside `ACL.as2(ACL.SYSTEM2)` with `SharedLinkCause` and the quiet period, appending to data-model.md `ShareLink.reruns`, and `GET rerun/status`; responses per "Run again responses" in contracts/link-holder-api.md (depends on T077, T078, T079)
- [X] T081 [US5] Map a started build back to its link through `SharedLinkCause` in `RunListener.onStarted` in `core/src/main/java/jenkins/share/ShareLinkListeners.java`, setting data-model.md `RerunRecord.buildNumber`
- [X] T082 [P] [US5] Create `core/src/main/java/jenkins/share/view/RerunFormView.java` (editable parameters only; sensitive and non-editable values never copied in) and `core/src/main/java/jenkins/share/view/RerunStatusView.java` (number, result, building only); views `core/src/main/resources/jenkins/share/holder/RerunSection/index.jelly` and `invalid.jelly`; add `rerun` to `core/src/main/java/jenkins/share/view/SharedBuildView.java` per the `api/json` schema (FR-034, FR-036)
- [X] T083 [US5] Poll `rerun/status` and render number and result in `src/main/js/pages/share/holder.js`, stopping when no listed build is in progress

### Tests for User Story 5

- [X] T084 [P] [US5] Integration test `test/src/test/java/jenkins/share/SharedRerunTest.java`: no session or crumb needed; edited string and choice values applied, others kept; invalid choice gives 400 and queues nothing; unknown and non-editable submissions ignored; cause text on the new build; status shows only number and result of builds started through this link; disabled job gives 404; GET on the POST address gives 405; no `rerun` under `related/…` (scenarios 1 to 5, 7)
- [X] T085 [P] [US5] Integration test `test/src/test/java/jenkins/share/RerunSecretsAndPermissionTest.java`: password and other sensitive parameter values appear nowhere in the form HTML or any JSON yet are carried into the new build; a sharer without Job/Build cannot select Re-run and REST gives `403 section-not-permitted`; the crumb exclusion matches no other path (FR-034, scenarios 6, 8); extend the RERUN rows of `test/src/test/java/jenkins/share/ShareRouteMatrixTest.java`

**Checkpoint**: Run again works without a session and never exposes or accepts more than string and choice values.

---

## Phase 8: User Story 6 - Send the link by email or chat (Priority: P3)

**Goal**: The sharer can have Jenkins email the link or post it to an allowed chat webhook, test the webhook first, defer until the build finishes, and see failures.

**Independent Test**: With a test chat webhook, press Send test and confirm the sample card arrives and the dialog shows the service's response; create the link and confirm the real card arrives with label, build, result and link (quickstart.md scenario 6).

### Implementation for User Story 6

- [X] T086 [P] [US6] Create `core/src/main/java/jenkins/share/delivery/Delivery.java` with the fields data-model.md `Delivery.type`, `Delivery.emailRecipients`, `Delivery.webhookUrl`, `Delivery.service`, `Delivery.enteredBy`, `Delivery.whenFinished`, `Delivery.status`, `Delivery.attempts`, `Delivery.nextAttempt` and `Delivery.lastError`, and add data-model.md `ShareLink.deliveries` to `core/src/main/java/jenkins/share/ShareLink.java`
- [X] T087 [P] [US6] Add data-model.md `SharedBuildLinksConfiguration.allowedWebhookHosts` to `core/src/main/java/jenkins/share/SharedBuildLinksConfiguration.java` and its field to the settings form in `core/src/main/java/jenkins/share/SharedBuildLinksManagement.java` and `core/src/main/resources/jenkins/share/SharedBuildLinksManagement/index.jelly` (FR-046)
- [X] T088 [US6] Create `core/src/main/java/jenkins/share/delivery/WebhookDestinationPolicy.java`: the single rule of R17 (HTTPS, no user-info, port rule, IP literals only if listed, built-in chat hosts or data-model.md `SharedBuildLinksConfiguration.allowedWebhookHosts`, public-address check for built-in hosts contacted without a proxy), returning the detected `Delivery.service`; verify the built-in host list against each vendor's current documentation and record the result in the class Javadoc (R17 VERIFY) (depends on T087)
- [X] T089 [US6] Create `core/src/main/java/jenkins/share/delivery/WebhookSender.java`: `ProxyConfiguration.newHttpClientBuilder()` with redirects off, up to 3 redirects followed by hand and each re-checked by the policy, 5 s connect and 10 s request timeouts, response body bounded to 2,000 characters as plain text (FR-038 to FR-040) (depends on T088)
- [X] T090 [P] [US6] Create card formatters `core/src/main/java/jenkins/share/delivery/SlackCardFormatter.java`, `TeamsCardFormatter.java`, `MattermostCardFormatter.java` and `GoogleChatCardFormatter.java` behind a common `CardFormatter.java` (label, build, result, link; a sample card for Send test), each escaping the label for its own markup
- [X] T091 [P] [US6] Create the extension point `core/src/main/java/jenkins/share/delivery/ShareLinkMailSender.java` (contracts/extension-points.md) and the bridge `core/src/main/java/jenkins/share/delivery/MailerPluginMailSender.java` through the plugin class loader; verify the Mailer API used against the version in `test/pom.xml` and record it in the class Javadoc (R17 VERIFY, FR-037)
- [X] T092 [P] [US6] Create `core/src/main/java/jenkins/share/delivery/RecentShareWebhooksProperty.java` (`UserProperty`, not exported, no configuration UI) per data-model.md §9 "RecentShareWebhooksProperty", read and written only for the current user (FR-041)
- [X] T093 [US6] Create `core/src/main/java/jenkins/share/delivery/DeliveryService.java`: send now or defer per data-model.md `Delivery.whenFinished`; status and retry state machine of data-model.md §4 using `Delivery.status`, `Delivery.attempts`, `Delivery.nextAttempt` and `Delivery.lastError` with `jenkins.util.Timer` (retries at 1, 5 and 15 minutes, resumed after restart); every attempt re-checks link validity and the destination policy; plain-text email; `onDelivered` audit event and log line with type plus host or recipient count only (FR-042, FR-043, FR-047) (depends on T086, T089, T090, T091)
- [X] T094 [US6] Trigger pending when-finished deliveries from `RunListener.onCompleted` in `core/src/main/java/jenkins/share/ShareLinkListeners.java`, for every result including aborted, dropping them when the link is no longer valid (scenarios 7, 9)
- [X] T095 [US6] Accept `delivery` in `CreateRequest` in `core/src/main/java/jenkins/share/ShareLinkService.java`: the delivery item of data-model.md §1 "Validation" (`destination-not-allowed`, `invalid-email`, `mail-not-configured`, recipient cap per data-model.md `Delivery.emailRecipients`), store the webhook per data-model.md `Delivery.webhookUrl`, remember it in `RecentShareWebhooksProperty`, hand over to `DeliveryService` (depends on T092, T093)
- [X] T096 [US6] Add `POST testWebhook` (same checks as create, returns `{allowed, status, body}`), email availability and the caller's own recent webhook URLs in `options`, and `deliveries` in the list item (full URL only to data-model.md `Delivery.enteredBy`, otherwise service and host) to `core/src/main/java/jenkins/share/ShareRunAction.java` (depends on T095)
- [X] T097 [US6] Add the delivery controls to `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly` and `src/main/js/pages/share/dialog.js` (emails, webhook with recent choices, Send test showing status and body through `textContent`, Send when finished for running builds, email disabled with a reason when no sender is configured), and delivery status with final failure to `core/src/main/resources/jenkins/share/ShareRunAction/links.jelly` (SC-008, scenario 8)

### Tests for User Story 6

- [X] T098 [P] [US6] Unit test `core/src/test/java/jenkins/share/delivery/WebhookDestinationPolicyTest.java` (scheme, user-info, ports, IP literals, built-in hosts, wildcard suffixes, internal addresses, allow-list entries) and `core/src/test/java/jenkins/share/delivery/CardFormatterTest.java` (label escaping per service)
- [X] T099 [P] [US6] Integration test `test/src/test/java/jenkins/share/WebhookDeliveryTest.java` against a local HTTPS stub: card content, Send test returns bounded plain text, disallowed destination sends nothing, redirect to a non-allowed host is not followed and is reported failed, retries then final failure shown on the list, when-finished sends on abort, nothing sent after revoke or expiry, pending retries survive restart (FR-039, scenarios 2 to 5, 7 to 9)
- [X] T100 [P] [US6] Integration test `test/src/test/java/jenkins/share/DeliverySecretsTest.java`: webhook URLs encrypted on disk, recent URLs offered to their owner only (last five), other users see service and host only, no webhook URL or email address in logs or audit events (FR-041, scenario 6)
- [X] T101 [P] [US6] Integration test `test/src/test/java/jenkins/share/EmailDeliveryTest.java` with the Mailer plugin: each recipient receives label, build, result and link; `mail-not-configured` without a sender; more recipients than data-model.md `Delivery.emailRecipients` allows and malformed addresses refused (scenario 1)
- [X] T102 [P] [US6] Vitest spec `src/test/js/share-dialog.test.js` for `src/main/js/pages/share/dialog.js`: Send test output inserted as text, error messages shown, create flow

**Checkpoint**: Delivery works only to allowed destinations, and its secrets stay with the user who entered them.

---

## Phase 9: User Story 7 - Create and reuse links from automation (Priority: P3)

**Goal**: The CLI creates links under the same rules as the dialog and REST; a sharer can duplicate a link with Share again.

**Independent Test**: Create a link with the CLI command and with a REST request for the same build and confirm both return working URLs that obey the same validation as the dialog (quickstart.md scenario 7).

### Implementation for User Story 7

- [X] T103 [P] [US7] Create `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` with the arguments, output and exit codes of contracts/cli.md (webhook from stdin with `=`), mapping onto `ShareLinkService.CreateRequest`, and its `CreateShareLinkCommand.ShortDescription` in `core/src/main/resources/hudson/cli/Messages.properties` (options not backed by an implemented story are refused with a clear message until that story lands)
- [X] T104 [US7] Add `duplicate(link, label)` to `core/src/main/java/jenkins/share/ShareLinkService.java`: new link with its own id, expiry and download count, same build and sections, full data-model.md §1 "Validation" including FR-004, by the link's sharer only (FR-009)
- [X] T105 [US7] Add `POST links/<ref>/duplicate` to `core/src/main/java/jenkins/share/ShareRunAction.java` and a Share again control to `core/src/main/resources/jenkins/share/ShareRunAction/links.jelly` and `src/main/js/pages/share/dialog.js` (depends on T104)

### Tests for User Story 7

- [X] T106 [P] [US7] Integration test `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java`: happy path prints a working URL; each exit code of contracts/cli.md; anonymous refused; webhook read from stdin (scenario 2)
- [X] T107 [P] [US7] Integration test `test/src/test/java/jenkins/share/ShareCreationParityTest.java`: for each rule in scenario 3 (missing label, lifetime over the maximum, section not grantable, section disabled, disallowed webhook, sharing off), REST and CLI refuse with the same message text
- [X] T108 [P] [US7] Integration test `test/src/test/java/jenkins/share/ShareAgainTest.java`: duplicate has its own address, expiry and download count; revoking one leaves the other working; a non-sharer cannot duplicate; FR-004 re-checked (scenario 4)

**Checkpoint**: All seven user stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Performance, usage statistics, localisation, and whole-feature verification

- [X] T109 Add the bounded per-build section cache of R22 as `core/src/main/java/jenkins/share/holder/SectionDataCache.java` (key: job full name, build number, start time, kind; finished builds only; link-independent data only: test summary and cases, artifact listing, related edges), used by `TestsSection`, `ArtifactsSection` and `RelatedSection` below the gate and dropped on `RunListener.onDeleted` in `core/src/main/java/jenkins/share/ShareLinkListeners.java`
- [X] T110 Integration test `test/src/test/java/jenkins/share/ShareLinkPerformanceTest.java`: 40 links on one finished build polled through `api/json` load within SC-006's bound, read the build's data once, never scan jobs, and still pass the isolation assertions of `ShareLinkIsolationTest` with the cache on (depends on T109)
- [X] T111 [P] Create `core/src/main/java/jenkins/share/SharedBuildLinksTelemetry.java` (`jenkins.telemetry.Telemetry`) with aggregate weekly counters stored in `core/src/main/java/jenkins/share/SharedBuildLinksConfiguration.java` (data-model.md §7 "weekly usage counters"): links created per ISO week, per section, per delivery type, share opened at least once from data-model.md `ShareLink.firstOpened`; no id, label, job name or destination (R21, FR-048); test `test/src/test/java/jenkins/share/SharedBuildLinksTelemetryTest.java`
- [X] T112 [P] Add de, es, fr, it, ja, pt_BR and zh_TW translations for holder-facing text: `core/src/main/resources/jenkins/share/Messages_<locale>.properties` and the `_<locale>.properties` of every view under `core/src/main/resources/jenkins/share/holder/` and `core/src/main/resources/jenkins/share/ShareRootAction/` (R10)
- [X] T113 [P] Integration test `test/src/test/java/jenkins/share/ShareResourceDomainTest.java`: with a resource root URL new links use it, main-domain `/share/…` answers 307 before the gate, pages on the resource domain load assets and poll the console, other resource-domain paths stay blocked (R11, quickstart.md scenario 8)
- [X] T114 [P] Integration test `test/src/test/java/jenkins/share/ShareLinkAuditTest.java`: INFO lines and `SharedLinkListener` events for create, extend, revoke and delivery carry job, build, sharer, sections and `ref`; views and downloads at FINE; no id, link URL, webhook URL or email address anywhere in log output or events (FR-047)
- [X] T115 [P] Integration test `test/src/test/java/jenkins/share/SharePermissionImplicationTest.java`: Run/Share implied by Job/Read by default with matrix-auth; with `hudson.model.Run.SHARE_IMPLIED_BY_READ=false` it must be granted explicitly; feature off or preview flag absent contributes no UI, CLI or REST behaviour (FR-049, R23)
- [X] T116 Review every class under `core/src/main/java/jenkins/share/` and `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`: only the API in contracts/extension-points.md is public with `@since TODO`, the rest is `@Restricted(NoExternalUse.class)`; no Jelly view under `core/src/main/resources/jenkins/share/` has inline script or style or lacks `escape-by-default='true'`
- [X] T117 Run `mvn spotless:apply`, `mvn -pl core spotbugs:check`, `yarn lint` and `yarn test` from the repository root and fix findings in the files this feature added or edited
- [X] T118 Run the automated checks and manual scenarios 1 to 8 of `specs/001-shared-build-links/quickstart.md` against `mvn -pl war hpi:run -Djenkins.share.SharedBuildLinks.PREVIEW=true` and fix any deviation from the contracts

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User Story 1 (Phase 3)**: depends on Foundational
- **User Story 2 (Phase 4)**: depends on Foundational; uses the build page action and views from US1 (T022, T023) for the link list
- **User Stories 3 to 6 (Phases 5 to 8)**: each depends on Foundational and on US1's holder page (T025 to T027) and build action (T022 to T024); independent of each other
- **User Story 7 (Phase 9)**: depends on Foundational and T022; Share again uses the link list from US2 (T044)
- **Polish (Phase 10)**: T109 and T110 need US1, US3 and US4; T111 and T114 need US6 for delivery counts and events; the rest need the stories they verify

### User Story Dependencies

```text
Setup ─► Foundational ─► US1 (P1) ─┬─► US2 (P1) ─► US7 (P3, Share again)
                                   ├─► US3 (P2)
                                   ├─► US4 (P2)
                                   ├─► US5 (P3)
                                   └─► US6 (P3)
                                                     all ─► Polish
```

US1 is the base every other story extends (it owns the build-page action and the holder page). US3, US4, US5 and US6 do not depend on one another or on US2. The CLI part of US7 (T103, T106, T107) needs only Foundational.

### Within Each User Story

- Stored types and view models before the services and sections that use them
- Sections before their views, JSON and JavaScript
- A story's tests after its implementation; all must pass before the checkpoint
- Tasks that edit `ShareLink.java`, `ShareLinkService.java`, `ShareRunAction.java`, `ShareLinkListeners.java`, `SharedBuildView.java`, `dialog.jelly`, `links.jelly`, `dialog.js`, `holder.js` or `ShareRouteMatrixTest.java` are never parallel with another task touching the same file, including across stories

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: T004 first; then T010 to T014 in parallel once T005, T006 and T008 are done; T019 and T020 in parallel
- US1: T025 and T026 together; T032, T033, T034, T036, T037 together after implementation; T038 with anything
- US2: T045, T046, T047 and T051 together; all five test tasks together
- After US1, US3 to US6 can be staffed in parallel provided the shared files listed above are edited by one person at a time
- Polish: T111 to T115 together

---

## Parallel Example: User Story 1

```bash
# View-layer pieces with no shared files:
Task: "T025 Create view models SharedBuildView.java and SummaryView.java in core/src/main/java/jenkins/share/view/"
Task: "T026 Create the holder skeleton core/src/main/resources/jenkins/share/holder/SharedBuildPage/_layout.jelly"
Task: "T038 Create the extension point core/src/main/java/jenkins/share/tests/SharedTestResultsProvider.java"

# Once implementation is in, the independent test classes:
Task: "T032 ShareLinkCreateTest in test/src/test/java/jenkins/share/"
Task: "T033 AnonymousCannotShareTest in test/src/test/java/jenkins/share/"
Task: "T034 SharedBuildPageTest in test/src/test/java/jenkins/share/"
Task: "T036 ShareLinkIsolationTest in test/src/test/java/jenkins/share/"
Task: "T037 Vitest spec src/test/js/share-holder.test.js"
```

## Parallel Example: User Story 2

```bash
Task: "T045 DisallowSharingJobProperty in core/src/main/java/jenkins/share/"
Task: "T046 ItemGroupSharingAction in core/src/main/java/jenkins/share/"
Task: "T047 SharedLinksJobAction in core/src/main/java/jenkins/share/"
Task: "T051 ShareLinkMaintenance in core/src/main/java/jenkins/share/"
```

## Parallel Example: User Story 6

```bash
Task: "T086 Delivery.java in core/src/main/java/jenkins/share/delivery/"
Task: "T090 Card formatters in core/src/main/java/jenkins/share/delivery/"
Task: "T091 ShareLinkMailSender and MailerPluginMailSender in core/src/main/java/jenkins/share/delivery/"
Task: "T092 RecentShareWebhooksProperty in core/src/main/java/jenkins/share/delivery/"
```

---

## Implementation Strategy

### MVP First

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: User Story 1; validate with quickstart.md scenario 1
4. **Stop and validate.** US1 can be demonstrated behind the preview flag, but links at this point end only by expiry. Because the spec makes reliable stopping a condition of shipping ("Without this the feature cannot ship"), **the smallest releasable increment is US1 plus US2**; treat US1 alone as a demo milestone, not a release.

### Incremental Delivery

1. Setup + Foundational → gate and creation path ready
2. US1 → demo (create, view)
3. US2 → first releasable increment (revoke, expire, switches, management)
4. US3 (artifacts, download limit) and US4 (related builds), in either order
5. US5 (run again), US6 (delivery), US7 (CLI, Share again), in any order
6. Polish: cache, telemetry, locales, whole-feature checks

Each increment leaves `ShareRouteMatrixTest` green: sections not yet built answer 404.

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. One developer on US1's creation side (T022 to T024), one on the holder side (T025 to T031)
3. After US1: one developer each on US2, US3 and US4; then US5, US6 and US7
4. Agree an owner for each shared file listed under "Within Each User Story"

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- The open risks in plan.md (no rate limit on Run again or Send test, kept-build links without expiry, resource-domain origin sharing, external plugin APIs) are not turned into tasks beyond the VERIFY steps in T039, T088 and T091; they need a reviewer's decision first
- SC-009 is measured after release and has no task
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

---

## Implementation notes

Decisions taken during implementation where the design left a choice, and what was and was not verified.

### Decisions

- **Extra error codes**: `lifetime-required`, `invalid-request`, `not-permitted` and `link-not-found` were added to the codes in the contracts, for requests the contracts did not cover. REST and CLI share them.
- **Lifetime**: `days` accepts any whole number from 1 to the administrator's maximum; the dialog offers the presets.
- **Sections that do not apply** (for example Tests on a build without test results) are greyed out in the dialog with the reason, but are not refused by REST or CLI; the holder sees the empty state. Sections that are not permitted or are disabled are refused.
- **Views** are counted when the main page of a link is loaded, not for JSON, console or download requests.
- **Share again** gives the copy the lifetime the original was created with, capped at the current maximum, and requires a label.
- **Packages**: `SharedTestResultsProvider` and its value classes are in `jenkins.share.tests`, `ShareLinkMailSender` in `jenkins.share.delivery`.
- **Expiry backstop**: the gate clamps an expiry that is further away than the current maximum allows.
- **Share on the build page** is a plain `Action` (`<build>/share/`); the page opens the dialog (at once when the build has no live links) and lists the build's links.
- **Job "Shared links" page** is a plain sidebar `Action`, not a `jenkins.model.Tab` as research.md suggested: tabs are deliberately left out of the classic sidebar, so job owners would not have found it.
- **Console** keeps the annotations Jenkins adds to console output (FR-022, R12), which can include links into the controller; `rel="noopener noreferrer"` is added to every anchor.
- **Holder JSON**: `artifacts` has `downloadLimit` and `downloadsUsed`, as in the contract; there is no `usedUp` or `zipUrl`.
- **Downloads** are counted whether or not the link has a limit.
- **Fixed pages**: a fixed 500 page was added so that holders never get the controller's error page. The 410 text follows the contract ("This link is no longer available.").
- **Routing** uses the raw request address after `/share/<id>`, so Stapler's implicit names (`index` and the like) are 404.
- **Content security policy**: on the main root URL holder pages carry the controller's own policy; on the resource root URL they carry a strict policy that names the main origin for assets.
- **Mail failures** are logged with the kind of exception only, since the exception text can contain an address.

### Verified

- `mvn -pl core -DskipTests install` with checkstyle, SpotBugs and the other build checks on; `mvn spotless:apply` on core and test.
- Core unit tests `jenkins.share.**`; integration tests `jenkins.share.**` and `CreateShareLinkCommandTest`, plus the existing `ResourceDomainTest`, `SetupWizardTest` and `HelpCommandTest`.
- `eslint`, `prettier --check`, `stylelint`, `vitest run` and the production webpack build (run from `node_modules/.bin`; `yarn` is not on the path of this machine).
- T118, against the built WAR started with the preview flag, with `curl` and `jenkins-cli.jar`: quickstart scenarios 1, 2 (steps 1, 3 and 4), 3, 5, 7 and 8, and holder pages in German.

### Not verified

- The Share dialog and the console refresh were not exercised in a browser; their logic is covered by the Vitest suites and the endpoints they call by the integration tests.
- Quickstart scenarios 4 (related builds) and 6 (delivery), and steps 2, 5, 6, 7 and 8 of scenario 2, were checked by the integration tests only, not by hand.
- The built-in chat service hosts and card formats were not checked against the vendors' current documentation, and no message was sent to a real chat service or mail server.
- `hudson.model.Run.SHARE_IMPLIED_BY_READ=false` is read once when `Run` is initialised, so `SharePermissionImplicationTest` covers the default and an explicit grant, not a controller started with the property.
- The translations (de, es, fr, it, ja, pt_BR, zh_TW) were written without review by native speakers.
- The repository's whole test suite was not run; `hudson.model.RunTest.preventXssInBadgeTooltip` failed on this machine with HtmlUnit's missing-fonts error ("Fontconfig head is null"); it was not re-run without this feature's changes.
