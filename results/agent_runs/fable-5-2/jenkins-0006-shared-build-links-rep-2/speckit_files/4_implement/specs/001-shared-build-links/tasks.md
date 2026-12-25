---

description: "Task list for implementing Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md gate 2 ("new code ships with tests") and the table "Which test proves which promise" in quickstart.md name the tests this feature must ship with. Within each story, write the tests first and see them fail (or fail to compile) before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

All paths are relative to the repository root (existing Maven multi-module build; no new module).

- Java: `core/src/main/java/jenkins/share/` (sub-packages `holder/`, `related/`, `delivery/`)
- Views and messages: `core/src/main/resources/jenkins/share/`
- Scripts and styles: `src/main/js/pages/`, `src/main/scss/pages/`
- Unit tests: `core/src/test/java/jenkins/share/`
- Functional tests: `test/src/test/java/jenkins/share/` (`@WithJenkins`, `JenkinsRule`)
- Script tests: `src/test/js/`

Conventions that apply to every task (plan.md gates 3–5): new types are `@Restricted(NoExternalUse.class)` unless listed in `contracts/extension-points.md` (those are `@Restricted(Beta.class)`, `@since TODO`); all user-visible text goes through `core/src/main/resources/jenkins/share/Messages.properties` or the view's `.properties`; no new third-party dependency. "R*n*" refers to a decision in research.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty package, bundle entries and test helpers that every later task builds on

- [X] T001 Create the package `jenkins.share` with `core/src/main/java/jenkins/share/package-info.java` (plus `holder/`, `related/`, `delivery/` `package-info.java`) and an empty localizer bundle `core/src/main/resources/jenkins/share/Messages.properties`
- [X] T002 [P] Add the two bundle entries `pages/project/share-dialog` and `pages/shared-build/index` to `webpack.config.js`, with stub modules `src/main/js/pages/project/share-dialog.js` and `src/main/js/pages/shared-build/index.js`
- [X] T003 [P] Create `src/main/scss/pages/_shared-build.scss` and import it from `src/main/scss/pages/_index.scss`
- [X] T004 [P] Create functional-test helpers in `test/src/test/java/jenkins/share/support/ShareTestSupport.java`: enable the feature, `MockAuthorizationStrategy` presets (reader, builder, job owner, administrator), create a link through the service as a given user, and a `WebClient` with no credentials for the holder

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, link record and store, the one validity check, the audit notification point, lifecycle listeners and the holder entry point. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T005 [P] Unit test `core/src/test/java/jenkins/share/LinkTokenTest.java`: identifier is 43 base64url characters from 32 random bytes, reference is 16 base32 characters and not derived from the identifier, MAC is stable and keyed, malformed identifiers are rejected (R4)
- [X] T006 [P] Unit test `core/src/test/java/jenkins/share/LinkValidityTest.java`: each clause of the validity rule in data-model.md "Validity" fails on its own; the expiry instant itself is invalid; lowering the maximum suspends an older link and raising it restores it (FR-027, FR-029)
- [X] T007 [P] Functional test `test/src/test/java/jenkins/share/SharedLinkStoreTest.java`: save and reload across a restart, the three in-memory indexes, no identifier in any stored file, synchronous write of access-relevant changes
- [X] T008 [P] Functional test `test/src/test/java/jenkins/share/DefaultsTest.java`: feature enabled on a new home and disabled on an upgraded home, the value is saved so later upgrades do not flip it; `jenkins.share.SharedBuildLinks.AVAILABLE=false` contributes no UI and answers 410 (R14, FR-064)

### Implementation of the foundation

- [X] T009 Add `Run.SHARE` to `Run.PERMISSIONS` in `core/src/main/java/hudson/model/Run.java` (scope `RUN`, implied by `Run.UPDATE`, not enabled by default) with `Run.SharePermission.Description` in `core/src/main/resources/hudson/model/Messages.properties` (R8)
- [X] T010 [P] Create the enum `core/src/main/java/jenkins/share/Section.java` per data-model.md "Section (enum)": display name, one-line explanation (FR-005), `appliesTo(Run)` and `sharerMayGrant(Run)`. Only `CONSOLE` applies in this phase; `TESTS`, `ARTIFACTS`, `RELATED` and `RERUN` return "does not apply" until the story that serves them fills in their row of the table
- [X] T011 [P] Create `core/src/main/java/jenkins/share/LinkToken.java`: generate identifier and reference, `mac(identifier)` with an `HMACConfidentialKey`, syntactic check of an incoming identifier (R4; data-model.md `SharedLink.reference`, `SharedLink.tokenMac`)
- [X] T012 [P] Create `core/src/main/java/jenkins/share/SharedLink.java` and `core/src/main/java/jenkins/share/Revocation.java` with the fields defined in data-model.md: `SharedLink.reference`, `SharedLink.tokenMac`, `SharedLink.jobFullName`, `SharedLink.buildNumber`, `SharedLink.label`, `SharedLink.sections`, `SharedLink.sharerId`, `SharedLink.createdAt`, `SharedLink.lifetimeSetAt`, `SharedLink.expiresAt`, `SharedLink.viewCount`, `SharedLink.firstOpenedAt`, `SharedLink.revocation`, `SharedLink.confirmedJobs`; enforce immutability and set-once rules in the class, and expose the derived state (ACTIVE / SUSPENDED with reason / EXPIRED / REVOKED) from data-model.md "Derived state" as a computed value that is never stored
- [X] T013 [P] Create `core/src/main/java/jenkins/share/SharedBuildLinksConfiguration.java` (`GlobalConfiguration`, own XML file) with data-model.md `SharedBuildLinksConfiguration.enabled`, `SharedBuildLinksConfiguration.maxLifetimeDays`, `SharedBuildLinksConfiguration.allowedSections`, `SharedBuildLinksConfiguration.explicitGrantRequired`, `SharedBuildLinksConfiguration.rerunsPerLinkPerDay`; first-run default for `enabled` from `InstallUtil.getLastExecVersion()` saved immediately; the `AVAILABLE` system property read through `SystemProperties`; `explicitGrantRequired` drives `Run.SHARE.setEnabled` (R8, R14)
- [X] T014 [P] Create the extension point `core/src/main/java/jenkins/share/SharingRestriction.java` per contracts/extension-points.md, with a static helper that walks from a job through every ancestor `Item` and returns the first item where sharing is switched off (R3)
- [X] T015 [P] Create `core/src/main/java/jenkins/share/SharedBuildLinkListener.java`, `core/src/main/java/jenkins/share/SharedBuildLinkEvent.java` and `core/src/main/java/jenkins/share/DeliveryOutcome.java` per contracts/extension-points.md, with a `fire…` helper that logs the same fields at `INFO` on logger `jenkins.share`, calls listeners after persistence and outside any link lock, and isolates listener exceptions (R15, FR-067)
- [X] T016 Create `core/src/main/java/jenkins/share/SharedLinkStore.java`: one `XmlFile` per link under `shared-build-links/links/<reference>.xml` (data-model.md "Storage layout"), load in an `@Initializer(after = JOB_LOADED)`, indexes by `tokenMac`, by `reference` and by `jobFullName` → `buildNumber`, a per-link lock, synchronous save for access-relevant changes and batched save for `SharedLink.viewCount` / `SharedLink.firstOpenedAt` (R4) (depends on T011, T012)
- [X] T017 Create `core/src/main/java/jenkins/share/LinkValidity.java`: `check(link, now)` implementing data-model.md "Validity" in the order given in R6, returning the reason on failure, never cached; plus `sectionAvailable(link, section)` implementing data-model.md "Section availability at request time" (depends on T012, T013, T014)
- [X] T018 Create `core/src/main/java/jenkins/share/SharingPermissions.java`: `checkCanShare(run)` (reject `ACL.isAnonymous2` first, then `Item.READ` or `Run.SHARE` according to `explicitGrantRequired`), `isJobOwner`, `isAdministrator`, and `checkSectionsGrantable(run, sections)` applying `Section.appliesTo`, `Section.sharerMayGrant` and `SharedBuildLinksConfiguration.allowedSections` (data-model.md), each failure mapped to the error codes of contracts/management-http.md (R8, FR-003, FR-007) (depends on T009, T010, T013)
- [X] T019 [P] Create `core/src/main/java/jenkins/share/related/DownstreamIndex.java` per data-model.md "DownstreamIndex": persisted in `shared-build-links/downstream-index.xml`, add edge, remove build, remove job, rename job, bounded lookup of downstream builds (R10)
- [X] T020 Create `core/src/main/java/jenkins/share/SharedBuildLinkLifecycle.java`: `RunListener.onDeleted` and `ItemListener.onDeleted` delete links (FR-033); `onLocationChanged` updates `SharedLink.jobFullName` and `SharedLink.confirmedJobs` (data-model.md) and the downstream index; `RunListener.onInitialize` records one index edge per `UpstreamCause` whether or not the feature is enabled (depends on T016, T019)
- [X] T021 [P] Create `core/src/main/java/jenkins/share/SharedBuildLinkMaintenance.java` (`PeriodicWork`): flush batched counters (also on shutdown) and remove EXPIRED and REVOKED records 30 days after they ended (data-model.md "Derived state") (depends on T016)
- [X] T022 [P] Create `core/src/main/java/jenkins/share/holder/HolderResponses.java` with views `core/src/main/resources/jenkins/share/holder/HolderResponses/gone.jelly` and `core/src/main/resources/jenkins/share/holder/HolderResponses/notFound.jelly`: the fixed 404, 410 (HTML and `{"error":"no-longer-available"}`) answers and the header set of contracts/holder-http.md "Headers on every response"; the same 404 body and headers for unknown path and absent section (FR-023, FR-026, FR-030)
- [X] T023 Create `core/src/main/java/jenkins/share/holder/SharedBuildLinkRootAction.java` (`UnprotectedRootAction`, URL name `share`) and the facade skeleton `core/src/main/java/jenkins/share/holder/HolderView.java`: `getDynamic` follows contracts/holder-http.md "Evaluation order" (MAC lookup → 404; `LinkValidity.check` → 410; redirect to the resource root when one is configured and the request is on the main domain), hands Stapler only the facade, and the facade offers `require(Section)` that answers the shared 404; no `Run`, `Job`, `User` or `Api` object is ever returned from either class (R5, R6, FR-022, FR-024) (depends on T016, T017, T022)
- [X] T024 Allow the `/share/` prefix on the resource domain in `core/src/main/java/jenkins/security/ResourceDomainFilter.java` (R5, FR-011)
- [X] T025 Create `core/src/main/java/jenkins/share/SharedBuildLinksManagementLink.java` with `core/src/main/resources/jenkins/share/SharedBuildLinksManagementLink/index.jelly` and `core/src/main/resources/jenkins/share/SharedBuildLinksConfiguration/config.jelly`: Manage Jenkins → Shared Build Links (Security category, `Jenkins.ADMINISTER`, hidden when the `AVAILABLE` switch is off) with the settings form and POST `configSubmit` for the fields created in T013, range errors per contracts/management-http.md "Settings" (FR-064) (depends on T013)

**Checkpoint**: Foundation ready. A link record can be stored, found by identifier and judged valid; `/share/<identifier>/` answers 404 or 410. User story implementation can now begin.

---

## Phase 3: User Story 1 - Share a build and open it without an account (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates a link from the build page; a person with no session opens it and sees the Summary and only the chosen sections (Console, Tests), as a page and as JSON.

**Independent Test**: A signed-in user creates a link with Console on for a finished build; a browser with no Jenkins session opens it and sees Summary and Console, and cannot reach Tests, Artifacts, the job, or any other page of the controller from it.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T026 [P] [US1] Functional test `test/src/test/java/jenkins/share/HolderViewTest.java`: no-session client sees label as title, Summary fields of FR-016 and the console; no login prompt, header, search, sidebar or breadcrumb; `api/json` matches contracts/holder-http.md and carries no key for an absent section; running build exposes `console/progressiveHtml` (US1 #2, #5, #6; FR-015 – FR-020)
- [X] T027 [P] [US1] Functional test `test/src/test/java/jenkins/share/HolderSectionScopeTest.java`: for a Console-only link, `tests/`, `artifacts/`, `artifacts/file/x`, `related/<job>/1/`, `rerun/`, `rerun/status` and their JSON forms answer a 404 identical in body and headers to a made-up path; a section switched off controller-wide behaves the same (US1 #3; FR-023; SC-003)
- [X] T028 [P] [US1] Functional test `test/src/test/java/jenkins/share/HolderSurfaceTest.java`: crawl every Stapler-routable name of `Run`, `Job` and `Jenkins` below a link (including `api/xml`, `api/python`, `parameters`, `ws`, `configure`, `changes`) and assert 404; `api/json?tree=*&depth=3` equals `api/json` (FR-020, FR-024; SC-003)
- [X] T029 [P] [US1] Functional test `test/src/test/java/jenkins/share/AnonymousCannotShareTest.java`: with `anonymous` granted read and Run/Share, no Share entry is offered and every address of contracts/management-http.md "Build" answers 403 (US1 #7; FR-003)
- [X] T030 [P] [US1] Functional test `test/src/test/java/jenkins/share/ShareDialogTest.java`: Share is offered in the sidebar and the "⋯" menu only to users who may share; create returns the address once and the link then appears in the build's list without its address; all sections are off by default; Tests is greyed out with a reason when the build has no results; a user who can share but is not the sharer sees details and no address (US1 #1, #4; FR-001, FR-004 – FR-006, FR-008, FR-061)
- [X] T031 [P] [US1] Functional test `test/src/test/java/jenkins/share/SectionCacheIsolationTest.java`: two links to one finished build with different sections, opened back to back in both orders as page and JSON, each see exactly their own sections and label (FR-025)
- [X] T032 [P] [US1] Functional test `test/src/test/java/jenkins/share/HolderHeadersTest.java`: every holder answer, including 404 and 410, carries the headers of contracts/holder-http.md; the page has the `robots` meta tag (FR-026)
- [X] T033 [P] [US1] Functional test `test/src/test/java/jenkins/share/HolderResourceDomainTest.java`: with a resource root URL configured (pattern of `ResourceDomainTest`), the created address uses it, the main-domain address redirects, and the page renders with style and script loaded from the main root under the CSP (FR-011, R5 "to verify")
- [X] T034 [P] [US1] Functional test `test/src/test/java/jenkins/share/IdentifierSecrecyTest.java`: after create and view, no file under `JENKINS_HOME` and no captured log record contains the identifier; lists and logs carry the reference (FR-010, FR-067)
- [X] T035 [P] [US1] Functional test `test/src/test/java/jenkins/share/SummaryCausesTest.java`: an upstream cause in a job the sharer could not read reads "Started by an upstream build" with no name, in page and JSON; a readable one is named (FR-016)
- [X] T036 [P] [US1] Test-scope provider `test/src/test/java/jenkins/share/support/JUnitSharedTestResultsProvider.java` (backed by the `junit` plugin test dependency) and functional test `test/src/test/java/jenkins/share/TestsSectionTest.java`: summary and per-case pages for this build only, unknown case id is 404, no history or other builds, text rendered escaped (FR-018)
- [X] T037 [P] [US1] Vitest tests `src/test/js/share-dialog.test.js` (section rows greyed out and not selectable when inapplicable, presets above the maximum absent) and `src/test/js/shared-build-console.test.js` (polls every 5 seconds, stops when `X-More-Data` is absent, never starts for a finished build) (FR-006, FR-019)

### Implementation for User Story 1

- [X] T038 [US1] Create the service `core/src/main/java/jenkins/share/SharedBuildLinks.java` with `create(run, request)`: `SharingPermissions.checkCanShare` and `checkSectionsGrantable`, validation against data-model.md `SharedLink.label`, `SharedLink.sections` and `SharedLink.expiresAt` (from `days` or `expires`), feature-on and `SharingRestriction` checks, identifier and reference from `LinkToken`, synchronous save, `onCreated` event; returns the full address (resource root when configured) exactly once and never logs it. This is the single creation path for dialog, REST and CLI (FR-007 – FR-012, FR-028)
- [X] T039 [P] [US1] Create `core/src/main/java/jenkins/share/related/ConfirmedJobs.java` with `confirmAtCreate(link, run)`: running as the sharer, add to data-model.md `SharedLink.confirmedJobs` every job named in the build's upstream-cause chain that the sharer can `Item.READ`; call it from `SharedBuildLinks.create` (R10; needed for FR-016)
- [X] T040 [P] [US1] Create `core/src/main/java/jenkins/share/holder/SummaryModel.java` and `core/src/main/java/jenkins/share/holder/CauseLine.java`: the Summary fields of FR-016 read under `ACL.SYSTEM2`, description through the configured markup formatter, cause text that hides the name of a job not in `SharedLink.confirmedJobs`
- [X] T041 [P] [US1] Create `core/src/main/java/jenkins/share/holder/SectionCache.java`: per-build, per-section, per-locale fragments for finished builds only, 10-minute lifetime, bounded size, no link data in any entry, entries dropped on build deletion and trimmed by `SharedBuildLinkMaintenance` (R7, FR-025)
- [X] T042 [P] [US1] Create `core/src/main/java/jenkins/share/holder/ConsoleEndpoint.java`: server-side `writeHtmlTo` for a finished build, `console/text` as attachment, `console/progressiveHtml?start=N` with `X-Text-Size` / `X-More-Data`; usable for any build handed to it by a facade (R11, FR-017, FR-019)
- [X] T043 [P] [US1] Create the extension point and its value types `core/src/main/java/jenkins/share/holder/SharedTestResultsProvider.java`, `core/src/main/java/jenkins/share/holder/SharedTestSummary.java` and `core/src/main/java/jenkins/share/holder/SharedTestCase.java` per contracts/extension-points.md, and make `Section.TESTS.appliesTo` in `core/src/main/java/jenkins/share/Section.java` true when a provider reports results (R2)
- [X] T044 [P] [US1] Create `core/src/main/java/jenkins/share/holder/TestsEndpoint.java` with views `core/src/main/resources/jenkins/share/holder/HolderView/tests.jelly` and `core/src/main/resources/jenkins/share/holder/HolderView/testCase.jelly`: `tests/` and `tests/case/<case id>/` from the first provider that answers, all text escaped (FR-018) (depends on T043)
- [X] T045 [US1] Complete `core/src/main/java/jenkins/share/holder/HolderView.java` with the minimal page template `core/src/main/resources/jenkins/share/holder/page.jelly` (no `l:layout`; stylesheet and `pages/shared-build/index` bundle by absolute URL from the main root; `robots` meta) and `core/src/main/resources/jenkins/share/holder/HolderView/index.jelly` (+ `.properties`): root page with label, Summary and each included section, web methods `console` and `tests` guarded by `require(Section)`, one view counted per root request (data-model.md `SharedLink.viewCount`, `SharedLink.firstOpenedAt`), text following `Accept-Language` (FR-015, FR-021, FR-068) (depends on T040 – T044)
- [X] T046 [US1] Create `core/src/main/java/jenkins/share/holder/HolderJson.java` and route `api/json` in `HolderView`: written from the same view models as the page, keys of absent sections omitted, query parameters ignored, no Stapler `Api`; `api/xml` and `api/python` stay 404 (R11, FR-020)
- [X] T047 [US1] Create `core/src/main/java/jenkins/share/ShareRunAction.java` and `core/src/main/java/jenkins/share/ShareRunActionFactory.java` (`TransientActionFactory<Run>`): sidebar entry and "⋯" menu entry (`getGroup()` / `getEvent()` as in `jenkins/model/run/KeepRunAction.java`) shown only when the feature is on, sharing is allowed for the job and `checkCanShare` passes; web methods `index`, `dialog`, `api/json` and POST `create` (form-encoded) per contracts/management-http.md "Build", with the `201` body and the `{"error","message"}` error body defined there (FR-001, FR-061) (depends on T038)
- [X] T048 [US1] Create the views `core/src/main/resources/jenkins/share/ShareRunAction/index.jelly`, `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly` and `core/src/main/resources/jenkins/share/ShareRunAction/_links.jelly` (+ `.properties`): link list with the entry fields of contracts/management-http.md "Link list entry" (no address, label escaped), dialog with label, section rows with explanation and greyed-out reason, lifetime presets not above `maxLifetimeDays` plus custom date, and the bearer-secret notice from spec.md "Other assumptions"
- [X] T049 [US1] Implement `src/main/js/pages/project/share-dialog.js`: open the dialog, section-row state, submit to `share/create`, show the returned address with a Copy button, show server error messages, refresh the link list
- [X] T050 [P] [US1] Implement `src/main/js/pages/shared-build/index.js` (console polling every 5 seconds until `X-More-Data` is absent; nothing for a finished build) and the holder page styles in `src/main/scss/pages/_shared-build.scss`
- [X] T051 [US1] Add the Story 1 texts (section names and explanations, dialog, list, holder page, error messages) to `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: User Story 1 is functional: create from the dialog, open with no account, Summary + Console + Tests, JSON, nothing else reachable.

---

## Phase 4: User Story 2 - Links end: expiry, revocation and switching sharing off (Priority: P1)

**Goal**: Every link stops at its expiry; sharer, job owner or administrator can revoke; job, folder and controller switches stop links on their next request.

**Independent Test**: Create a link, open it successfully, revoke it, and open it again: the holder sees a short "no longer available" page and no build content. Repeat with expiry and with sharing switched off on the job.

### Tests for User Story 2

- [X] T052 [P] [US2] Functional test `test/src/test/java/jenkins/share/LinkEndingTest.java`: revoke, expiry (injected clock), job switch, folder switch (using the `cloudbees-folder` test dependency) and feature off each give 410 on the very next request for page, `console/text` and `api/json`, including right after a cached finished-build page was served; job switch off then on restores the link; the 410 page names no job, build, label or sharer; `unknownIdentifier` gives the ordinary 404 (US2 #1 – #4, #7; FR-027, FR-030, FR-066; SC-004)
- [X] T053 [P] [US2] Functional test `test/src/test/java/jenkins/share/SharerGoneTest.java`: the link still serves after its sharer's account is deleted, and after the sharer loses read access (US2 #5; FR-032)
- [X] T054 [P] [US2] Functional test `test/src/test/java/jenkins/share/LifetimeTest.java`: 45 days with a 30-day maximum is refused through the dialog endpoint with `lifetime-too-long` and a message stating the maximum; a link cannot be created without an expiry, including on a "Keep this build forever" build; lowering the maximum makes an older link answer 410 (US2 #6, US4 #5; FR-028, FR-029; SC-005)
- [X] T055 [P] [US2] Functional test `test/src/test/java/jenkins/share/LifecycleTest.java`: build deleted → 404 and record gone; job deleted → all its links gone; job renamed and moved into a folder → same address still works (FR-033)
- [X] T056 [P] [US2] Functional test `test/src/test/java/jenkins/share/RevokeTest.java`: sharer revokes own link even after losing the share permission; job owner and administrator revoke any; another sharer gets 403; revoke is idempotent and records who and when; Share is not offered and create answers 404 while the feature or the job's sharing is off (FR-031, FR-066)

### Implementation for User Story 2

- [X] T057 [US2] Add `revoke(link, actor)` to `core/src/main/java/jenkins/share/SharedBuildLinks.java`: allowed for the link's sharer, a job owner or an administrator; sets data-model.md `SharedLink.revocation` once, saves synchronously, fires `onRevoked`; idempotent (FR-031)
- [X] T058 [US2] Add POST `link/<reference>/revoke` to `core/src/main/java/jenkins/share/ShareRunAction.java` and a Revoke control, `canRevoke`, `state` and `suspendedReason` to `core/src/main/resources/jenkins/share/ShareRunAction/_links.jelly` and the list JSON (contracts/management-http.md)
- [X] T059 [P] [US2] Create `core/src/main/java/jenkins/share/DisableSharingJobProperty.java` (`OptionalJobProperty` plus its `SharingRestriction`) with `core/src/main/resources/jenkins/share/DisableSharingJobProperty/config.jelly` and `help.html`: "Don't allow sharing builds of this job" (data-model.md "Sharing switch per job / item group"; FR-066)
- [X] T060 [P] [US2] Create `core/src/main/java/jenkins/share/ItemGroupSharingSwitch.java`: reads and writes `sharingDisabled` in `shared-build-links.xml` in the item's own directory (data-model.md "Sharing switch per job / item group") and registers the `SharingRestriction` for `AbstractItem`s that are `ItemGroup`s (R3)
- [X] T061 [US2] Create `core/src/main/java/jenkins/share/SharedLinksItemAction.java` and `core/src/main/java/jenkins/share/SharedLinksItemActionFactory.java` with `core/src/main/resources/jenkins/share/SharedLinksItemAction/index.jelly`: for item groups, the page `<item>sharedLinks/` with the switch and POST `configSubmit`, both requiring `Item.CONFIGURE` (contracts/management-http.md "Folder or other item group") (depends on T060)
- [X] T062 [US2] Add the Story 2 texts (410 page, revoke, switch labels, suspended reasons, lifetime errors) to `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: User Stories 1 and 2 together are the shippable P1 increment: links can be created, opened and reliably ended.

---

## Phase 5: User Story 3 - Hand over artifacts with a download limit (Priority: P2)

**Goal**: A link with Artifacts lets the holder download files with resume; an optional limit of 1, 3, 5 or 10 downloads holds under any request pattern.

**Independent Test**: Create a link with Artifacts and a limit of 1; download a file, interrupting and resuming once; confirm the file is complete and one download was used; confirm a further download is refused with the stated message while the console still opens.

### Tests for User Story 3

- [X] T063 [P] [US3] Unit test `core/src/test/java/jenkins/share/holder/DownloadAccountingTest.java`: property-style over random sequences of ranged, repeated, concurrent and cut-short requests, bytes sent never amount to more than *N* full copies; resume lands on the same ticket; refusal is decided before any byte; released reservations; persisted reservations only make accounting stricter (R9, SC-006)
- [X] T064 [P] [US3] Unit test `core/src/test/java/jenkins/share/holder/RangeRequestTest.java`: single `bytes=a-b`, open-ended and suffix ranges, multi-range → 416, unsatisfiable range, `If-Range` with matching and stale `ETag`
- [X] T065 [P] [US3] Functional test `test/src/test/java/jenkins/share/DownloadLimitTest.java`: original file name and resume; interrupted-then-resumed download uses one; eight parallel requests on a limit-1 link yield at most one full copy; 403 with the fixed message and no bytes once used up while Console still serves; `noBundle` (`artifacts/all.zip` is 404 with a limit, served without); removed artifact is 404; path traversal is 404 (US3 #1 – #4; FR-034 – FR-039)
- [X] T066 [P] [US3] Functional test `test/src/test/java/jenkins/share/SectionGrantTest.java`: a sharer without `Run.ARTIFACTS` cannot select Artifacts in the dialog and gets `section-not-permitted` from the create endpoint; a build with no artifacts gives `section-not-applicable`; a download limit without Artifacts or outside 1/3/5/10 gives `download-limit-invalid` (US3 #5; FR-007)
- [X] T067 [US3] Extend `test/src/test/java/jenkins/share/HolderHeadersTest.java`: artifacts are sent as attachments with `nosniff` and the user-content sandbox CSP, never inline (FR-026)

### Implementation for User Story 3

- [X] T068 [P] [US3] Create `core/src/main/java/jenkins/share/holder/DownloadTicket.java` with the fields defined in data-model.md: `DownloadTicket.artifactPath`, `DownloadTicket.length`, `DownloadTicket.lastModified`, `DownloadTicket.openedAt`, `DownloadTicket.sent`, `DownloadTicket.repeatBytes`; range merge and completeness
- [X] T069 [P] [US3] Create `core/src/main/java/jenkins/share/holder/RangeRequest.java`: parse `Range` / `If-Range`, compute `ETag` from length and last-modified, produce 200 / 206 / 416 decisions
- [X] T070 [US3] Add data-model.md `SharedLink.downloadLimit`, `SharedLink.tickets` and `SharedLink.downloadCount` to `core/src/main/java/jenkins/share/SharedLink.java`, and make `Section.ARTIFACTS` in `core/src/main/java/jenkins/share/Section.java` apply and be grantable per its row in data-model.md "Section (enum)"
- [X] T071 [US3] Create `core/src/main/java/jenkins/share/holder/DownloadAccounting.java`: admission under the per-link lock following the rules of R9 (new bytes, repeat allowance bounded by `DownloadTicket.repeatBytes` in data-model.md, open a ticket only while `SharedLink.tickets` is below `SharedLink.downloadLimit`), reservation persisted before the first byte, release of unsent bytes when a transfer ends; display-only counting when there is no limit (FR-035 – FR-037) (depends on T068, T070)
- [X] T072 [US3] Create `core/src/main/java/jenkins/share/holder/ArtifactsEndpoint.java` with `core/src/main/resources/jenkins/share/holder/HolderView/artifacts.jelly`, and route `artifacts/` from `core/src/main/java/jenkins/share/holder/HolderView.java` behind `require(Section.ARTIFACTS)`: listing, `artifacts/file/<relative path>` for GET and HEAD read through `ArtifactManager.root()` with attachment disposition and the file headers of R5, `artifacts/all.zip` only without a limit, the fixed 403 answer when used up (contracts/holder-http.md; FR-034, FR-038, FR-039) (depends on T069, T071)
- [X] T073 [US3] Add the `artifacts` object to `core/src/main/java/jenkins/share/holder/HolderJson.java` and an artifact-listing fragment to `core/src/main/java/jenkins/share/holder/SectionCache.java`; `downloadLimit`, `downloadsUsed` and `available` are read per request, never cached
- [X] T074 [US3] Accept `downloadLimit` in `core/src/main/java/jenkins/share/SharedBuildLinks.java` `create` (validated against data-model.md `SharedLink.downloadLimit`) and add the download-limit choice, with the note that the limit counts files across the whole link, to `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly`; show downloads used in `core/src/main/resources/jenkins/share/ShareRunAction/_links.jelly` (FR-035, FR-068)
- [X] T075 [US3] Add the Story 3 texts to `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: Artifact hand-off works with and without a limit; Stories 1 and 2 are unchanged.

---

## Phase 6: User Story 4 - See and control links for a job and for the controller (Priority: P2)

**Goal**: Job owners see and revoke all links of a job; administrators filter all links and revoke in bulk; sharers extend and share again.

**Independent Test**: Two users create links on builds of one job; the job owner sees both on the job's tab and revokes one; an administrator filters by the second user and bulk-revokes the rest; both links are then unavailable.

### Tests for User Story 4

- [X] T076 [P] [US4] Functional test `test/src/test/java/jenkins/share/JobSharedLinksTest.java`: the Shared links tab is visible only with `Item.CONFIGURE`, lists live links of all builds with the columns of US4 #1, revokes one or several; a non-owner who may share sees a build's link details with no address, no Revoke and no Extend (US4 #1, #2; FR-061, FR-062)
- [X] T077 [P] [US4] Functional test `test/src/test/java/jenkins/share/AdministrationTest.java`: administrators only; filters by job prefix, sharer, expiry window and state; paging limit 500; bulk revoke of a departed sharer's links returns the count and all answer 410; `maxLifetimeDays` outside 1–180 is a form error; switching a section off removes it from the dialog and from existing links on the next request; the page shows how many live links exceed a lower maximum (US4 #3, #4; FR-063 – FR-065)
- [X] T078 [P] [US4] Functional test `test/src/test/java/jenkins/share/ExtendAndDuplicateTest.java`: extend up to the maximum counted from now and no later; extend re-applies the section rules and names the refused section; downloads used are kept; extend on a revoked or expired link is `link-ended`; a sharer without the share permission cannot extend; Share again produces a new address, label, expiry and download count (US4 #6; FR-013, FR-014)

### Implementation for User Story 4

- [X] T079 [US4] Add `extend(link, actor, expiry)` and `duplicate(link, actor, request)` to `core/src/main/java/jenkins/share/SharedBuildLinks.java`: extend replaces data-model.md `SharedLink.lifetimeSetAt` and `SharedLink.expiresAt`, is accepted only in the states allowed by data-model.md "Derived state", re-runs `checkCanShare`, `checkSectionsGrantable` and `ConfirmedJobs.confirmAtCreate`, fires `onExtended`; duplicate goes through `create` with the source link's sections as defaults (FR-013, FR-014)
- [X] T080 [US4] Add POST `link/<reference>/extend` and `link/<reference>/duplicate` to `core/src/main/java/jenkins/share/ShareRunAction.java`, and Extend / Share again controls with `canExtend` to `core/src/main/resources/jenkins/share/ShareRunAction/_links.jelly` and `src/main/js/pages/project/share-dialog.js` (contracts/management-http.md "Extend", "Duplicate")
- [X] T081 [P] [US4] Create `core/src/main/java/jenkins/share/SharedLinksTab.java` (`jenkins.model.Tab`, as in `core/src/main/java/jenkins/run/ConsoleTab.java`) and extend `core/src/main/java/jenkins/share/SharedLinksItemAction.java`, `core/src/main/java/jenkins/share/SharedLinksItemActionFactory.java` and `core/src/main/resources/jenkins/share/SharedLinksItemAction/index.jelly` for jobs: `<job>sharedLinks/` page, `api/json` and POST `revoke` with repeatable `reference`, all requiring `Item.CONFIGURE`; item groups also list the live links beneath them (contracts/management-http.md "Job"; FR-062)
- [X] T082 [US4] Extend `core/src/main/java/jenkins/share/SharedBuildLinksManagementLink.java` and `core/src/main/resources/jenkins/share/SharedBuildLinksManagementLink/index.jelly`: table of every link with the filters `job`, `sharer`, `expiresBefore`, `expiresAfter`, `state`, row selection, POST `revoke` returning the number revoked, paged `api/json` (`start`, `limit` ≤ 500), and the count of live links exceeding a lower maximum (contracts/management-http.md "Administration"; FR-063)
- [X] T083 [P] [US4] Add in-product help `core/src/main/resources/jenkins/share/SharedBuildLinksConfiguration/help-enabled.html`, `help-maxLifetimeDays.html`, `help-allowedSections.html`, `help-explicitGrantRequired.html` and `help-rerunsPerLinkPerDay.html`
- [X] T084 [US4] Add the Story 4 texts to `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: Oversight is complete for job owners and administrators; sharers can extend and share again.

---

## Phase 7: User Story 5 - Follow related builds (Priority: P3)

**Goal**: With Related builds on, the holder sees upstream and downstream builds of the shared build and can open each one's Summary, Console and Tests, and only builds actually connected, confirmed and shareable.

**Independent Test**: Share build A, which triggered B, which triggered C, with Related builds and Console on; the holder reaches B then C from A's page and sees their Summary and Console; a build D with no connection to A cannot be opened through the link by typing its job name and number.

### Tests for User Story 5

- [X] T085 [P] [US5] Unit test `core/src/test/java/jenkins/share/related/RelatedWalkTest.java` on an in-memory graph: recursive upstream, downstream, membership, no passage through a hidden build, visit cap of 2,000 answers "not connected", 100 per direction with truncation flags, splitting `<job full name>/<number>` at the last digits-only segment for names containing `/` (R10)
- [X] T086 [P] [US5] Functional test `test/src/test/java/jenkins/share/RelatedBuildsTest.java`: A→B→C reachable with Summary and Console; a downstream build started after creation appears on reload; unrelated D is 404 byte-for-byte equal to a non-existent job and build; a job the sharer could never read and a job or folder with sharing off are neither listed nor openable and the chain is not followed through them; a newly connected job is confirmed while the sharer can read it and not after the sharer is deleted; `related/…/artifacts/` and `related/…/rerun/` are 404; without the section every `related/` address is 404; a job in a folder resolves; after a rename the old related address is 404 and the list shows the new one (US5 #1 – #6; FR-040 – FR-046)

### Implementation for User Story 5

- [X] T087 [US5] Create `core/src/main/java/jenkins/share/related/RelatedBuilds.java`: bounded breadth-first walk over `UpstreamCause` edges and `DownstreamIndex`, `isMember(link, job, number)`, capped upstream and downstream lists with truncation flags, and address parsing that resolves only a `Job` by full name under `ACL.SYSTEM2` (R10; FR-040, FR-042, FR-046)
- [X] T088 [US5] Extend `core/src/main/java/jenkins/share/related/ConfirmedJobs.java`: confirm every job connected at create and at extend, and `confirmOnEncounter(link, job)` that impersonates the sharer, adds the job to data-model.md `SharedLink.confirmedJobs` and saves synchronously when the account still exists and has `Item.READ`; `mayShow(link, build)` combining confirmation with `SharingRestriction` (FR-043) (depends on T087)
- [X] T089 [US5] Create `core/src/main/java/jenkins/share/holder/RelatedHolderView.java` with `core/src/main/resources/jenkins/share/holder/RelatedHolderView/index.jelly`, and route `related/` from `core/src/main/java/jenkins/share/holder/HolderView.java` behind `require(Section.RELATED)`: Summary, Console and Tests when included and applicable, its own related list, `api/json`, and no route for Artifacts or Run again (data-model.md "Section availability at request time"; FR-041, FR-044) (depends on T087, T088)
- [X] T090 [US5] Add the related list to `core/src/main/resources/jenkins/share/holder/HolderView/index.jelly` and the `related` object to `core/src/main/java/jenkins/share/holder/HolderJson.java`, computed per request; make `core/src/main/java/jenkins/share/holder/CauseLine.java` emit the `related` address only when that build may be opened through this link (FR-016, FR-040)
- [X] T091 [US5] Make `Section.RELATED` in `core/src/main/java/jenkins/share/Section.java` apply per its row in data-model.md "Section (enum)", and add its row with the FR-045 explanation to `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly` and `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: Related builds work and widen a link only to connected, confirmed, shareable builds.

---

## Phase 8: User Story 6 - Let the holder run the build again (Priority: P3)

**Goal**: With Re-run on, the holder can submit a new build of the same job, editing only text and choice parameters, and see its number and result.

**Independent Test**: Share a parameterised build with Re-run on; without a Jenkins session, press Run again, change a text parameter and a choice parameter, submit; confirm a new build of the same job starts with those values, shows the shared-link cause on its normal build page, and its number and result appear on the holder's page.

### Tests for User Story 6

- [X] T092 [P] [US6] Unit test `core/src/test/java/jenkins/share/holder/RerunParametersTest.java`: only exact `StringParameterDefinition`, `TextParameterDefinition` and `ChoiceParameterDefinition` with non-sensitive values are editable; other definitions keep the shared build's value or their default; names the job no longer defines and non-editable names in a submission are ignored; an invalid choice is rejected (R12; FR-049, FR-050)
- [X] T093 [P] [US6] Functional test `test/src/test/java/jenkins/share/RerunTest.java`: GET of `rerun/`, `rerun/submit` (405) and every other address queues nothing; POST without crumb or session queues a build with edited values and the original password value; password and file values appear in no page, form or JSON; cause text on the new build's page; `rerun/status` exposes only state, number and result and the new build's console is not reachable; second submit while queued or running is 409; daily cap is 429; disabled job hides Run again and refuses with 409; a build without parameters queues with none; revoked link refuses; section off controller-wide refuses; the crumb exclusion matches no other path (US6 #1 – #3, #5 – #7; FR-047 – FR-054)
- [X] T094 [US6] Extend `test/src/test/java/jenkins/share/SectionGrantTest.java`: a sharer without `Item.BUILD` cannot select Re-run by dialog or create endpoint, and Extend is refused naming the section once they lose it (US6 #4; FR-007, FR-013)

### Implementation for User Story 6

- [X] T095 [P] [US6] Create `core/src/main/java/jenkins/share/holder/RerunRecord.java` (data-model.md `RerunRecord.submittedAt`, `RerunRecord.queueId`, `RerunRecord.buildNumber`) and `core/src/main/java/jenkins/share/holder/SharedLinkCause.java` (data-model.md `SharedLinkCause.label`, `SharedLinkCause.sharerId`, `SharedLinkCause.reference`; short description from `Messages`, label escaped where causes render as HTML), and add data-model.md `SharedLink.reruns` with its trimming rule to `core/src/main/java/jenkins/share/SharedLink.java` (FR-051)
- [X] T096 [P] [US6] Create `core/src/main/java/jenkins/share/holder/RerunParameters.java`: build the editable form model from the job's current `ParametersDefinitionProperty` and merge a submission into the final `ParameterValue` list per R12
- [X] T097 [P] [US6] Create `core/src/main/java/jenkins/share/holder/HolderRerunCrumbExclusion.java`: exempt only POST `/share/<43-character identifier>/rerun/submit` (R12)
- [X] T098 [US6] Create `core/src/main/java/jenkins/share/holder/RerunEndpoint.java` with `core/src/main/resources/jenkins/share/holder/HolderView/rerun.jelly`, and route `rerun/` from `core/src/main/java/jenkins/share/holder/HolderView.java` behind `require(Section.RERUN)`: form, POST-only `submit` that under the per-link lock enforces "one in progress" and data-model.md `SharedBuildLinksConfiguration.rerunsPerLinkPerDay`, queues through `ParameterizedJobMixIn.scheduleBuild2` under SYSTEM with `SharedLinkCause`, saves the `RerunRecord`, fires `onRerun`, answers 303; `status`; refusals per contracts/holder-http.md "Run again refusals" (FR-047, FR-048, FR-052 – FR-054) (depends on T095, T096)
- [X] T099 [US6] Show Run again and the re-run status on `core/src/main/resources/jenkins/share/holder/HolderView/index.jelly`, add the `rerun` object to `core/src/main/java/jenkins/share/holder/HolderJson.java`, and poll `rerun/status` after a submit in `src/main/js/pages/shared-build/index.js`
- [X] T100 [US6] Make `Section.RERUN` in `core/src/main/java/jenkins/share/Section.java` apply and be grantable per its row in data-model.md "Section (enum)", and add its row with the FR-049 notice to `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly` and the Story 6 texts to `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: Run again works under its limits; opening or previewing a link never starts a build.

---

## Phase 9: User Story 7 - Send the link by email or to a chat channel (Priority: P3)

**Goal**: The sharer can have the link sent by email or to a permitted chat webhook, test the webhook, and defer delivery until the build finishes.

**Independent Test**: With a permitted webhook address, press Send test and see the service's response in the dialog; create the link and confirm a card with label, build, result and link arrives; with a non-permitted address, confirm nothing is sent and the dialog explains why.

### Tests for User Story 7

- [X] T101 [P] [US7] Unit test `core/src/test/java/jenkins/share/delivery/PermittedDestinationTest.java`: exact host and `*.suffix` matching, case, optional port, rejection of `http`, user-info, other ports, IP literals not on the list, and of patterns containing a scheme, a path or a wildcard elsewhere (R13)
- [X] T102 [P] [US7] Test support `test/src/test/java/jenkins/share/support/FakeWebhookServer.java` (local HTTPS stub that records requests, can redirect and return long or HTML bodies) and `test/src/test/java/jenkins/share/support/MailerSharedLinkMailer.java` (backed by the `mailer` plugin test dependency)
- [X] T103 [P] [US7] Functional test `test/src/test/java/jenkins/share/WebhookDeliveryTest.java`: permitted host receives label, build, result and link; a non-permitted host and a redirect to one are never contacted and are reported as such; a redirect to a permitted host is followed; response body shown as plain text limited to 2,000 characters; Send test over 10 per minute is `rate-limited`; own last five webhooks only; webhook shown masked to others and absent from logs, events and stored files in clear (US7 #1 – #3, #6; FR-056, FR-057, FR-059, FR-060; SC-008)
- [X] T104 [P] [US7] Functional test `test/src/test/java/jenkins/share/EmailDeliveryTest.java`: each recipient gets a message through the mailer extension; without a configured mailer the option is absent and the create endpoint answers `email-unavailable`; 21 addresses and a malformed address are refused; recipients visible only to sharer, job owner and administrator (US7 #4; FR-055, FR-060)
- [X] T105 [P] [US7] Functional test `test/src/test/java/jenkins/share/SendWhenFinishedTest.java` with an injected clock: delivery on completion for any result including aborted; retries after 1, 5 and 15 minutes; final failure listed on the build's link list; the pending identifier is erased after success or final failure; pending deliveries survive a restart; refused for a finished build (US7 #5; FR-058, FR-010)

### Implementation for User Story 7

- [X] T106 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/PermittedDestination.java` (data-model.md `PermittedDestination.hostPattern`, `PermittedDestination.format`; `permits(URI)`) and add data-model.md `SharedBuildLinksConfiguration.permittedDestinations` with its defaults to `core/src/main/java/jenkins/share/SharedBuildLinksConfiguration.java`, its repeatable form block to `core/src/main/resources/jenkins/share/SharedBuildLinksConfiguration/config.jelly` and `help-permittedDestinations.html` beside it (FR-056, FR-064)
- [X] T107 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/DeliveryRecord.java` with the fields defined in data-model.md: `DeliveryRecord.kind`, `DeliveryRecord.recipients`, `DeliveryRecord.webhook`, `DeliveryRecord.webhookHost`, `DeliveryRecord.format`, `DeliveryRecord.whenFinished`, `DeliveryRecord.status`, `DeliveryRecord.attempts`, `DeliveryRecord.nextAttemptAt`, `DeliveryRecord.lastError`, `DeliveryRecord.pendingIdentifier`; and add data-model.md `SharedLink.deliveries` to `core/src/main/java/jenkins/share/SharedLink.java`
- [X] T108 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/ChatMessageFormat.java`: Slack, Microsoft Teams, Mattermost and Google Chat payloads with label, build, result and link, the label as plain text; a sample payload for Send test (FR-055)
- [X] T109 [P] [US7] Create the extension point `core/src/main/java/jenkins/share/delivery/SharedLinkMailer.java` per contracts/extension-points.md (R2)
- [X] T110 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/RecentWebhooksProperty.java` (`UserProperty`, data-model.md `RecentWebhooksProperty.webhooks`), not exported and not shown on other users' configuration pages (FR-059)
- [X] T111 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/SendTestRateLimiter.java`: per-user in-memory limit of 10 per minute (FR-057)
- [X] T112 [US7] Create `core/src/main/java/jenkins/share/delivery/WebhookSender.java`: client from `ProxyConfiguration.newHttpClientBuilder()` with redirects off, at most 5 manually followed hops each checked with `PermittedDestination.permits` before any contact, 30-second overall deadline, result carrying status, first 2,000 characters of the body and the not-permitted / redirect-not-permitted reasons (R13; FR-056, FR-057) (depends on T106, T108)
- [X] T113 [US7] Create `core/src/main/java/jenkins/share/delivery/DeliveryService.java`: immediate send, when-finished send and retries with `jenkins.util.Timer` driving the state machine in data-model.md "DeliveryRecord" (`DeliveryRecord.status`, `DeliveryRecord.attempts`, `DeliveryRecord.nextAttemptAt`, `DeliveryRecord.pendingIdentifier`), synchronous persistence, rescheduling of pending deliveries at start-up, `onDelivered` events with `DeliveryOutcome`, `DeliveryRecord.lastError` free of secrets (FR-058) (depends on T107, T109, T112)
- [X] T114 [US7] Accept `email`, `webhook` and `sendWhenFinished` in `core/src/main/java/jenkins/share/SharedBuildLinks.java` `create` and `duplicate`, validated against data-model.md `DeliveryRecord.recipients`, `DeliveryRecord.webhook` and `DeliveryRecord.whenFinished` with the error codes of contracts/management-http.md; a failed immediate delivery does not undo creation; remember the webhook in `RecentWebhooksProperty`
- [X] T115 [US7] Call `DeliveryService` from `RunListener.onCompleted` in `core/src/main/java/jenkins/share/SharedBuildLinkLifecycle.java` for links with a when-finished delivery (FR-058)
- [X] T116 [US7] Add POST `testWebhook` to `core/src/main/java/jenkins/share/ShareRunAction.java` (`checkCanShare`, rate limit, response per contracts/management-http.md "Send test"), delivery fields and the caller's recent webhooks to `core/src/main/resources/jenkins/share/ShareRunAction/dialog.jelly`, delivery status with masked host and recipient visibility rules to `core/src/main/resources/jenkins/share/ShareRunAction/_links.jelly` and the list JSON (FR-060, FR-061)
- [X] T117 [US7] Add Send test (result inserted with `textContent`), Send when finished and recent-webhook selection to `src/main/js/pages/project/share-dialog.js`, and the Story 7 texts to `core/src/main/resources/jenkins/share/Messages.properties`

**Checkpoint**: Chat delivery works end to end from this repository; email works through the extension point (see Notes, decision 4).

---

## Phase 10: User Story 8 - Create links from automation (Priority: P3)

**Goal**: The REST request and the `create-share-link` CLI command create links with the same fields and rules as the dialog.

**Independent Test**: With a user's credentials, create a link through each interface and open the returned address; repeat with a section the user may not grant and confirm it is refused with a clear error.

### Tests for User Story 8

- [X] T118 [P] [US8] Functional test `test/src/test/java/jenkins/share/ShareRestApiTest.java`: create with API token as form and as `application/json`; the `201` body of contracts/management-http.md; every row of its "Errors" table produces the stated status and code and creates nothing; `url` appears in no later response (US8 #1, #2; FR-012)
- [X] T119 [P] [US8] Functional test `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java`: stdout is exactly one line with the address and the controller log does not contain it; exit codes 2, 3, 4 and 6 for the cases in contracts/cli.md with the same messages as REST; a failed immediate delivery is a warning on stderr with exit code 0 (US8 #1, #2; FR-012)

### Implementation for User Story 8

- [X] T120 [US8] Accept `application/json` request bodies with the same field names in POST `create` and `duplicate` of `core/src/main/java/jenkins/share/ShareRunAction.java`, and complete the mapping of service failures to the status codes and `error` codes of contracts/management-http.md "Errors"
- [X] T121 [US8] Create `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` per contracts/cli.md (args4j arguments and options, calls `SharedBuildLinks.create`, failures mapped to `CmdLineException`, `IllegalArgumentException`, `IllegalStateException` and `AccessDeniedException`) and add `CreateShareLinkCommand.ShortDescription` to `core/src/main/resources/hudson/cli/Messages.properties`

**Checkpoint**: All eight user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Audit and usage statistics across stories, documentation in the product, and final validation

- [X] T122 [P] Functional test `test/src/test/java/jenkins/share/ListenerTest.java`: a test `SharedBuildLinkListener` receives create, extend, revoke, deliver and re-run events with the fields of contracts/extension-points.md and never the identifier, address or a full webhook; a throwing listener affects neither the operation nor other listeners (FR-067)
- [X] T123 [P] Create `core/src/main/java/jenkins/share/SharedBuildLinksTelemetry.java` (`Telemetry`: links created per week, counts per section, counts per delivery type, share of links opened at least once) with `test/src/test/java/jenkins/share/SharedBuildLinksTelemetryTest.java` asserting that no label, address, job name or recipient is included (R15; FR-069)
- [X] T124 Extend `test/src/test/java/jenkins/share/IdentifierSecrecyTest.java` to cover extend, deliver, when-finished, re-run and revoke: the identifier is found only in a pending `DeliveryRecord.pendingIdentifier` (data-model.md) as a `Secret`, and nowhere after the delivery ends (FR-010)
- [X] T125 [P] Add `help.html` for the folder switch and review section explanations and the bearer-secret notice in `core/src/main/resources/jenkins/share/ShareRunAction/dialog.properties`; confirm no hard-coded user-visible text remains in `core/src/main/resources/jenkins/share/` views (FR-021)
- [X] T126 [P] Audit access restrictions in `core/src/main/java/jenkins/share/`: only the four types of contracts/extension-points.md and their value types are `Beta`; everything else `NoExternalUse`; `@since TODO` on new public API; no class in `holder/` returns a model object from a Stapler-visible method
- [X] T127 Run `mvn spotless:check checkstyle:check -pl core,test`, `yarn lint` and `yarn test` from the repository root and fix findings in `core/src/main/java/jenkins/share/`, `test/src/test/java/jenkins/share/`, `src/main/js/pages/` and `src/main/scss/pages/_shared-build.scss`
- [ ] T128 Run the automated checks of `specs/001-shared-build-links/quickstart.md` ("Automated checks") and its manual walkthrough sections 1 – 8 on a development controller; fix what they reveal
- [ ] T129 Run the SC-007 check of `specs/001-shared-build-links/quickstart.md` ("Checking the performance goal"): 40 links polled every 30 seconds, no bulk build loading from `/share/` requests, holder answers under 1 second; record the figures in the pull request description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; its tests create links through `SharedBuildLinks.create` (T038), so it follows US1 in practice
- **US3 – US8 (Phases 5 – 10)**: Each depends on US1 (creation service, dialog, holder facade); independent of one another except where listed below
- **Polish (Phase 11)**: Depends on all stories being complete

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 (P1)         ── P1 increment = US1 + US2
                            ├─► US3 (P2)
                            ├─► US4 (P2)  (revoke from US2)
                            ├─► US5 (P3)  (extend-time confirmation hooks into US4's extend when present)
                            ├─► US6 (P3)
                            ├─► US7 (P3)  (duplicate from US4 when present)
                            └─► US8 (P3)  (exposes whatever fields the landed stories accept)
```

- **US1 (P1)**: No dependency on other stories.
- **US2 (P1)**: Needs US1's create path and link list. Do not ship US1 without it (spec.md, US2 "Why this priority").
- **US3 (P2)**: Needs US1. Independent of US2 and US4.
- **US4 (P2)**: Needs US2's `revoke` (T057) for the job tab and bulk revoke.
- **US5 (P3)**: Needs US1. T088's extend-time confirmation is called from T079 when US4 has landed.
- **US6 (P3)**: Needs US1. T094 exercises Extend and therefore needs US4.
- **US7 (P3)**: Needs US1. T114 touches `duplicate` only when US4 has landed.
- **US8 (P3)**: Needs US1; best last so REST and CLI cover every field.

### Within Each User Story

- Tests are written first and fail before implementation
- Records and value types before services
- Services before endpoints and views
- Endpoints before scripts
- `Messages.properties` additions last in each story (one shared file; never parallel across stories)

### Parallel Opportunities

- Setup: T002, T003, T004 in parallel after T001
- Foundational: tests T005 – T008 in parallel; T010 – T015 and T019 in parallel; then T016 → T017, T018, T020, T021; T022 → T023; T024 and T025 at any point after T013
- Every story: all its test tasks marked [P] in parallel
- US1: T039 – T044 in parallel after T038; T050 alongside T047 – T049
- US3: T068, T069 in parallel; US6: T095 – T097 in parallel; US7: T106 – T111 in parallel
- After US1 and US2, the stories US3, US4, US5, US6 and US7 can be staffed in parallel. Shared files that need coordination: `Section.java`, `SharedLink.java`, `HolderView.java`, `HolderJson.java`, `SharedBuildLinks.java`, `ShareRunAction.java`, `dialog.jelly`, `_links.jelly`, `share-dialog.js`, `Messages.properties`

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Functional test test/src/test/java/jenkins/share/HolderViewTest.java"
Task: "Functional test test/src/test/java/jenkins/share/HolderSectionScopeTest.java"
Task: "Functional test test/src/test/java/jenkins/share/HolderSurfaceTest.java"
Task: "Functional test test/src/test/java/jenkins/share/AnonymousCannotShareTest.java"
Task: "Vitest tests src/test/js/share-dialog.test.js and src/test/js/shared-build-console.test.js"

# After T038, launch the independent holder pieces together:
Task: "Create core/src/main/java/jenkins/share/related/ConfirmedJobs.java"
Task: "Create core/src/main/java/jenkins/share/holder/SummaryModel.java and CauseLine.java"
Task: "Create core/src/main/java/jenkins/share/holder/SectionCache.java"
Task: "Create core/src/main/java/jenkins/share/holder/ConsoleEndpoint.java"
Task: "Create core/src/main/java/jenkins/share/holder/SharedTestResultsProvider.java, SharedTestSummary.java, SharedTestCase.java"
```

## Parallel Example: User Story 7

```bash
# Value types and small collaborators, all in different files:
Task: "Create core/src/main/java/jenkins/share/delivery/PermittedDestination.java"
Task: "Create core/src/main/java/jenkins/share/delivery/DeliveryRecord.java"
Task: "Create core/src/main/java/jenkins/share/delivery/ChatMessageFormat.java"
Task: "Create core/src/main/java/jenkins/share/delivery/SharedLinkMailer.java"
Task: "Create core/src/main/java/jenkins/share/delivery/RecentWebhooksProperty.java"
Task: "Create core/src/main/java/jenkins/share/delivery/SendTestRateLimiter.java"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: quickstart.md walkthrough sections 1 and 2; `HolderSurfaceTest`, `HolderSectionScopeTest`, `LinkEndingTest` and `IdentifierSecrecyTest` green
6. Preview behind `jenkins.share.SharedBuildLinks.AVAILABLE` if ready

User Story 1 alone is demonstrable but is not a release candidate: spec.md states that shipping it without User Story 2 "would be worse than today's workarounds".

### Incremental Delivery

1. Setup + Foundational → foundation ready (feature off, controller unchanged apart from the downstream index)
2. US1 + US2 → validate → P1 increment
3. US3 → validate (walkthrough section 3) → artifact hand-off
4. US4 → validate (section 4) → oversight
5. US5, US6, US7 → validate each (sections 5, 6, 7)
6. US8 → validate (section 8)
7. Polish → full quickstart.md and SC-007

Each step leaves the controller shippable with the feature off (plan.md "Delivery order").

### Parallel Team Strategy

1. Team completes Setup, Foundational, US1 and US2 together
2. Then: Developer A takes US3 then US6; Developer B takes US4 then US8; Developer C takes US5 then US7
3. Coordinate edits to the shared files listed under "Parallel Opportunities"

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Field rules are not repeated in tasks: where a task cites data-model.md and an `Entity.field`, that definition is the rule to implement

### Decisions taken while generating these tasks

Nobody was available to answer questions. These were decided here and should be confirmed with the plan's reviewer:

1. **Tests are included.** The spec does not ask for TDD in so many words, but plan.md gate 2 and quickstart.md require a named test per promise, so each story carries its tests.
2. **The Tests section is built in User Story 1**, not at the end as plan.md "Delivery order" step 8 has it. User Story 1's own scenario has the sharer pick Console and Tests, and the story is not independently testable as written without it. The work is small (extension point, endpoint, two views) and separable (T036, T043, T044) if the team prefers the plan's order.
3. **A section becomes selectable only when its story lands.** `Section.appliesTo` returns "does not apply" for Artifacts, Related builds and Re-run until T070, T091 and T100, so an increment never offers a section the holder page cannot serve.
4. **Tests and Email remain invisible to users after this change alone** (research.md R2, flagged CONFIRM): core ships the extension points and the `test` module ships reference implementations (T036, T102). The follow-up changes in the `junit` and `mailer` plugins are outside this repository and are not tasks here.
5. **A minimal administration page (settings only) is foundational** (T025), because an upgraded controller starts with the feature off and nothing can be tried until an administrator can turn it on; the link table and bulk revoke stay in User Story 4.
6. **Sharer-readable job confirmation starts in User Story 1** (T039), limited to the upstream-cause chain, because the Summary's cause text needs it (FR-016); the full walk and later confirmation arrive with User Story 5 (T088).
7. **Telemetry and the cross-event listener test are in Polish**, since they span every story.
8. **Not tasks here** (plan.md "Risks and follow-ups"): `jenkins.io` user documentation, the ATH test for the dialog, review by the Jenkins security team, and confirmation of the spec's departures from the PRD and of research.md R2, R4, R8 and R10.

### Decisions taken while implementing these tasks

Nobody was available to answer questions. These were decided during implementation and should be confirmed by a reviewer:

1. **T128 and T129 are left open.** The automated checks of quickstart.md were run and pass (core unit tests, functional tests, `yarn test`, `yarn lint`, `spotless:check`, `checkstyle:check`, and `spotbugs:check` on `core`). The manual walkthrough (T128) and the SC-007 check on a development controller (T129) were not carried out: the machine the work was done on has no fonts, so a controller started from the WAR fails its start-up check, and there is no browser. In place of T129 a throw-away test in the functional-test harness polled 40 links (page and `api/json`, 400 requests) on a job with 200 builds after a reload: median 72 ms, 95th percentile 97 ms, slowest (first, cold) 811 ms, 1 of 200 builds loaded, and a 2-second reference build took the same time with and without polling. Both tasks still need to be done on a real controller.
2. **File names that differ from the tasks.** The holder page of T041 is `holder/HolderView/shared.jelly`, not `index.jelly`: Stapler serves a view named `index` at `<link>index` as well, which would have been a second address for the page. The job switch of T055 has `DisableSharingJobProperty/config-details.jelly` (empty) instead of `config.jelly`, because the property extends `OptionalJobProperty`, whose own `config.jelly` draws the checkbox. The folder switch help of T125 is `war/src/main/webapp/help/shared-build-links/folderSharingDisabled.html`, the place from which Jenkins serves help that does not belong to a descriptor.
3. **Classes added beyond the plan**: `ShareException` (refusals with status and code), `SharedLinkEntry` (list row), `holder/HolderPage` and `holder/HolderResponses` (page model and uniform answers), `related/BuildRef`, `holder/SharedTestCaseRef`, the view `holder/HolderResponses/notice.jelly`, and in the tests `support/FakeSmtpServer` (so that `MailerSharedLinkMailer` really sends through the `mailer` plugin).
4. **Error codes added** to contracts/management-http.md "Errors": `delivery-required` (400, `sendWhenFinished` without `email` or `webhook`) and `invalid-request` (400, a body that is not a JSON object). For a finished build `send-when-finished-not-running` is reported first.
5. **Defaults and limits chosen**: `SharedBuildLinks.AVAILABLE` defaults to true; a date-only `expires` means that date at the current time of day; the label is required, at most 100 characters; the maximum lifetime can be set from 1 to 180 days; times on holder pages are in UTC; a finished console longer than 512 KiB shows its last 512 KiB on the page and all of it in the text download.
6. **Download limit and repeats.** Per download, bytes asked for again are served up to `floor((length - 1) / (limit + 1))` in total (research.md R9), also after the file has been sent completely, so that a tail lost in transit can be fetched again; anything beyond that needs a new download. An empty file asked for again is a new download.
7. **Compressed responses and resume.** `If-Range` matches an entity tag that a compressing server or proxy marked (`"...--gzip"`), otherwise a resume through such a server would restart the file.
8. **Addresses.** File-like holder addresses (`api/json`, `console/text`, `console/progressiveHtml`, `rerun/status`, `rerun/submit`, artifact files) are 404 with a trailing slash. An unexpected failure below a link answers a plain-text 500, never the Jenkins error page. Addresses with encoded dot segments are refused by Stapler itself (500) before the feature sees them; nothing is served.
9. **Who sees what.** The build's link list is shown to those who may share, the link's sharer, a job owner and an administrator; the job's "Shared links" page to job owners and administrators. Email recipients appear in the build's list and its JSON for the sharer, a job owner and an administrator; everybody else sees their number. The Share entry on a build opens the list page, whose Share button opens the dialog; Extend asks for the number of days.
10. **Email addresses** are checked without a regular expression (one `@`, no display name or comment, a host name with at least one dot), and split on commas, semicolons and white space before they are counted.
11. **Sections are matched leniently** (`" Console "` is `console`); an unknown name is `section-unknown`.
12. **Existing tests that drive pages with scripts** (`FreeStyleProjectTest`, `ManagementLinkTest`, `RunTest`, `JenkinsTest#testDoScript`) fail on the machine used, with "Fontconfig head is null" from HtmlUnit, for the same missing-fonts reason as item 1. The feature's own functional tests use clients without scripts; the dialog and console scripts are covered by `src/test/js`.
