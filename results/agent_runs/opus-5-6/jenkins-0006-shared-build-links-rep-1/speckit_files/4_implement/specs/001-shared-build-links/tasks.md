---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's Test Strategy and rules table require tests with every change. In each story, write the tests first and see them fail (for new classes, failing to compile counts). Commit tests together with the code that makes them pass.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1–US7)
- R-numbers are sections of research.md. FR- and SC-numbers are in spec.md.

## Path Conventions

| Short form | Full path |
|---|---|
| `SRC/` | `core/src/main/java/jenkins/share/` |
| `RES/` | `core/src/main/resources/jenkins/share/` |
| `UNIT/` | `core/src/test/java/jenkins/share/` |
| `FUNC/` | `test/src/test/java/jenkins/share/` |

All other paths are relative to the repository root.

## Rules for every task

- Types are `@Restricted(NoExternalUse.class)` unless listed in contracts/extension-points.md; those carry `@since TODO`.
- Put test classes directly in `UNIT/` and `FUNC/`, not in subpackages, so that the commands in quickstart.md find them.
- Put English texts in the `Messages.properties` of the package that owns the class, or in the view's own `.properties` file. Translations come in the last phase.
- Jelly files start with `<?jelly escape-by-default='true'?>`.
- `data-model.md` is the only source of field rules. Citations such as `SharedLink.label` refer to its tables.
- Never write a link's id, its address, a webhook address or an email recipient to a log, exception message, event or list.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package and frontend skeleton

- [X] T001 Create the `jenkins.share` package with `SRC/ShareLinks.java` (holds the preview switch `jenkins.share.ShareLinks.enabled`, read through `SystemProperties`), and `RES/Messages.properties`
- [X] T002 [P] Add two entries to `webpack.config.js`: `pages/share` (from `src/main/js/pages/share/index.js`) and `share/holder` (from `src/main/js/pages/share/holder.js` and `src/main/scss/share/holder.scss`). Create those three files as minimal stubs, and confirm that `yarn build` writes `holder.css` and `holder.js` under `war/src/main/webapp/jsbundles/share/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, permission, storage, secret masking and the single route into holder pages (plan step 1)

**Requirements**: FR-009, FR-010, FR-014–FR-016, FR-018, FR-019, FR-021, FR-054–FR-058, FR-060–FR-063

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T003 [P] Write `UNIT/SharedLinkTest.java`: label validation, effective expiry with a controlled clock (maximum lowered, then raised), permanent revocation, and `BuildRef` resolving only when all three values match
- [X] T004 [P] Write `UNIT/SharedLinkStoreTest.java`: save and reload, lookup by id hash, reference and job, no id in any file, one damaged file affecting only its own link, and revocation staying in effect when saving fails
- [X] T005 [P] Write `UNIT/SharedLinkRequestFilterTest.java`: every path getter and `Referer` masked, context path, encoded and doubled slashes, a reference used in place of the id, `assets`, and a request that arrives before Jenkins has started
- [X] T006 [P] Write `FUNC/ShareAccessTest.java`: default and explicit grant with matrix and folder matrix strategies, `anonymous` with Job/Read, security disabled, and Run/Artifacts and Job/Build for their sections
- [X] T007 [P] Write `FUNC/ShareLinksConfigurationTest.java`: on for a new home, off for an upgraded home (`@LocalData`), the preview switch, a saved value winning over both, range checks, and lowering the maximum shortening live links permanently
- [X] T008 [P] Write `FUNC/SharedLinkLifecycleTest.java`: rename and move of a job and of its folder, deletion of a build, job and folder, a reused job name and build number, all with the feature on and off, and links and revocations surviving a restart
- [X] T009 [P] Write `FUNC/HolderAccessTest.java`: 404 and 410 for each row of "Link state" in data-model.md that applies so far, identical 404 bodies, the R23 headers on success and error responses, no Jenkins page reachable through encoded slashes, `..` or known `Run` addresses, and no login prompt when the request carries an invalid `Authorization` header
- [X] T010 [P] Extend `test/src/test/java/jenkins/security/ResourceDomainTest.java`: a link and the two holder assets work on the resource domain, a link returns 410 there when the feature is disabled, and every other address keeps its current response

### Settings, permission and policy

- [X] T011 [P] Add `Run.SHARE` to `core/src/main/java/hudson/model/Run.java`, implied by `Jenkins.ADMINISTER` only, with a description in `core/src/main/resources/hudson/model/Messages.properties` that explains the Job/Read default (R7)
- [X] T012 [P] Create `SRC/Section.java` with the values and REST names of data-model.md `SharedLink.sections`, and an `isSupported()` flag that is false for all values. Each story turns on the sections it delivers; unsupported sections are missing from the dialog and rejected by the service
- [X] T013 Create `SRC/ShareLinksConfiguration.java` (`GlobalConfiguration`, symbol `sharedBuildLinks`) with the data-model.md fields `ShareLinksConfiguration.enabled`, `ShareLinksConfiguration.maximumDays`, `ShareLinksConfiguration.availableSections`, `ShareLinksConfiguration.requireExplicitGrant` and `ShareLinksConfiguration.approvedWebhookHosts`. Keep the new-installation default in `defaultForNewInstall()` (R10) (depends on T001, T012)
- [X] T014 Create `SRC/SharingPolicy.java`: whether sharing is enabled for a job and whether a section is available. At this point it checks the global settings only; US3 adds the job and folder switches here (depends on T013)
- [X] T015 Create `SRC/ShareAccess.java` with `canShare(job)`, `checkSections` and the revoke and extend rules from the plan's "Creating and managing" table (R7, R8) (depends on T011, T014)

### Links and storage

- [X] T016 [P] Create `SRC/BuildRef.java` as defined in data-model.md `SharedLink.build`
- [X] T017 Create `SRC/SharedLink.java` with the data-model.md fields `SharedLink.reference`, `SharedLink.idHash`, `SharedLink.build`, `SharedLink.label`, `SharedLink.sections`, `SharedLink.sharerId`, `SharedLink.sharerName`, `SharedLink.createdAt`, `SharedLink.extendedAt`, `SharedLink.expiresAt`, `SharedLink.revokedAt`, `SharedLink.revokedBy` and `SharedLink.views`, plus the effective-expiry calculation. Later stories add the remaining fields (depends on T012, T016)
- [X] T018 Create `SRC/SharedLinkStore.java`: id generation and hashing, one `XmlFile` per link in `$JENKINS_HOME/share-links/`, in-memory indexes, per-link locks, and view counts saved at most once a minute and at shutdown (R5, R25) (depends on T017)
- [X] T019 Make `ShareLinksConfiguration` save shortened expiries through `SharedLinkStore` before it publishes a lower maximum, and again at startup, in `SRC/ShareLinksConfiguration.java` (R10) (depends on T013, T018)
- [X] T020 Create `SRC/SharedLinkItemListener.java` and `SRC/SharedLinkRunListener.java` to update names on rename or move and to delete links with their build or job. They run even when the feature is off (R6) (depends on T018)
- [X] T021 Create `SRC/SharedLinkListener.java`, `SRC/SharedLinkEvent.java` and `SRC/SharedLinkAudit.java` as defined in contracts/extension-points.md, including the FINE log entries for views and downloads (depends on T017)

### Holder entry point

- [X] T022 Create `SRC/holder/SharedLinkRequestFilter.java` and register it as the **first** filter and filter mapping in `core/src/main/resources/META-INF/web-fragment.xml` (R2). It looks links up even when the feature is off, leaves `/share/assets/` unchanged, hides the `Authorization` header for link requests, and never reads request parameters, because the encoding filter runs later (depends on T018)
- [X] T023 [P] Create `SRC/holder/HolderHeaders.java`, which sets the R23 headers on every holder response except the assets
- [X] T024 Create `SRC/holder/HolderRouter.java`: evaluate "Link state" from data-model.md in its order, then match an explicit route list, then check the section. Return the status codes in contracts/holder-http.md (depends on T017, T014, T023)
- [X] T025 Create `SRC/holder/SharedLinkRootAction.java` (`UnprotectedRootAction`, URL name `share`): refuse requests without the filter's attribute, render as `Jenkins.ANONYMOUS2`, pass everything to `HolderRouter`, and serve only `holder.css` and `holder.js` under `/share/assets/<version>/` (R3, R4) (depends on T002, T022, T024)
- [X] T026 Create the shared holder page template in `RES/holder/tags/` (with its `taglib` marker file) without `l:layout`, and the "not found" and "no longer available" pages in `RES/holder/SharedLinkRootAction/`, which reveal nothing about the build (depends on T025)
- [X] T027 Allow `/share/<segment>` in `core/src/main/java/jenkins/security/ResourceDomainFilter.java` when the feature is enabled, the request carries a resolved link, or the address is under `/share/assets/`. The second case is what gives 410 instead of 404 when the feature is disabled (FR-018, FR-021) (depends on T022)

**Checkpoint**: All Phase 2 tests pass. A link stored by a test gives 404 or 410 correctly, and its id appears in no log.

---

## Phase 3: User Story 1 - Share a build and view it without an account (Priority: P1) 🎯 MVP

**Goal**: A sharer creates, copies and revokes a link. A holder without an account sees Summary, Console and Tests.

**Independent Test**: With no permissions for `anonymous`, create a Console link, open it without a session, confirm the content, revoke it, and confirm that the next request returns 410 (quickstart.md scenarios 1–4).

**Requirements**: FR-001–FR-006, FR-011–FR-013, FR-017, FR-020, FR-050, FR-053, FR-064 (views), FR-066

### Tests for User Story 1

- [X] T028 [P] [US1] Write `FUNC/CreateShareLinkTest.java`: the `POST /create` contract in contracts/management-http.md with each error code that applies so far, unknown properties, missing crumb, missing root URL, default lifetime, and revocation by sharer, job owner, administrator and others
- [X] T029 [P] [US1] Write `FUNC/HolderPagesTest.java`: Summary, Console, plain text, Tests, one test case and JSON for a finished and a running build; the same page for anonymous, reader and administrator; no sidebar, breadcrumb, search or links to Jenkins pages; and the link still working after its sharer is disabled or deleted
- [X] T030 [P] [US1] Write `FUNC/SectionIsolationTest.java`: for every combination of supported sections and every route, HTML and JSON show only the link's own label and sections, with several links to one build and a warm cache. Take the sections from `Section.isSupported()` so that later stories extend the test automatically (SC-002)
- [X] T031 [P] [US1] Write `UNIT/HolderMarkupFilterTest.java`: tags split across writes, scripts, event handlers, forms, images, and relative, controller and external links
- [X] T032 [P] [US1] Write `UNIT/CauseSanitizerTest.java`: each known cause type and an unknown plugin type, with no user id, address or upstream name in the result
- [X] T033 [P] [US1] Write `UNIT/PreparedContentTest.java`: running builds not cached, size limits, and expiry after 5 minutes
- [X] T034 [P] [US1] Write `src/test/js/share-dialog.test.js` and `src/test/js/share-holder.test.js`: request body, error display, Copy button, and console polling that stops when the build finishes

### Implementation for User Story 1

- [X] T035 [US1] Create `SRC/ShareLinkService.java` with `create` and `revoke`, applying the checks in the order given in the plan's "Creating and managing" and the availability rules of FR-003. Reject download limits and delivery until US2 and US6 add them. Publish audit events after saving
- [X] T036 [P] [US1] Create the immutable records `SummaryView`, `ConsoleView`, `TestsView` and `TestCaseView` in `SRC/holder/`, following "Holder view records" in data-model.md
- [X] T037 [P] [US1] Create `SRC/holder/HolderMarkupFilter.java`, a streaming allowlist filter (R11)
- [X] T038 [P] [US1] Create `SRC/holder/CauseSanitizer.java`. An upstream build is named only if a supplied check allows it; until US4 the check always refuses (R12)
- [X] T039 [P] [US1] Create `SRC/holder/PreparedContent.java`, holding only pieces that are the same for every link (R22)
- [X] T040 [P] [US1] Create the extension point `SRC/holder/SharedTestResultProvider.java`, its result type `SRC/holder/SharedTestResults.java`, and the built-in provider `SRC/holder/JUnitTestResultProvider.java`, without a compile-time JUnit dependency (R13)
- [X] T041 [US1] Create `SRC/holder/BuildContentReader.java`: read a build as `ACL.SYSTEM2` in short blocks and return only records or filtered streams for Summary, Console and Tests (R3, R11) (depends on T036, T037, T038, T039, T040)
- [X] T042 [US1] Create `SRC/holder/HolderJsonWriter.java`, which writes `/api/json` from the same records, limited to the link's sections and ignoring query options (depends on T036)
- [X] T043 [US1] Add the Summary, JSON, Console, progress, plain-text and Tests routes from contracts/holder-http.md to `SRC/holder/HolderRouter.java`, and count views (depends on T041, T042)
- [X] T044 [US1] Create the holder views in `RES/holder/SummaryView/`, `RES/holder/ConsoleView/`, `RES/holder/TestsView/` and `RES/holder/TestCaseView/`, using relative addresses only (depends on T026, T043)
- [X] T045 [P] [US1] Implement 5-second console polling in `src/main/js/pages/share/holder.js` and the page styles in `src/main/scss/share/holder.scss`
- [X] T046 [US1] Create `SRC/ShareRunAction.java`: a `TransientActionFactory<Run>` that adds **Share** to the sidebar and "⋯" menu (FR-001, R24), on both the current and the new build page, and serves `/create` and `/links/<ref>/revoke` (depends on T035)
- [X] T047 [US1] Create the share form and the build's live-link list in `RES/ShareRunAction/index.jelly` and `RES/ShareRunAction/summary.jelly`, with a one-line explanation per section. Use the Console wording required by "Dialog texts that carry risk" in plan.md (depends on T046)
- [X] T048 [US1] Implement the dialog, the Copy button and Revoke in `src/main/js/pages/share/index.js`, posting the REST JSON (depends on T047)
- [X] T049 [US1] Turn on `CONSOLE` and `TESTS` in `SRC/Section.java` and make all US1 tests pass (depends on T044, T048)

**Checkpoint**: US1 works alone and can be demonstrated. Don't enable it for real users before the Phase 6 gate.

---

## Phase 4: User Story 2 - Send artifacts with a download limit (Priority: P1)

**Goal**: A holder downloads and resumes artifacts, within an optional total limit.

**Independent Test**: Share a large artifact with a limit of 1, interrupt and resume it, confirm that it completes, and confirm that a second download is refused (quickstart.md scenarios 6 and 7).

**Requirements**: FR-026–FR-034, FR-064 (downloads)

### Tests for User Story 2

- [X] T050 [P] [US2] Write `UNIT/DownloadLedgerTest.java` with a controlled clock: the three attach rules of R17, random ranges, a missing last byte, the repeat allowance, nothing delivered, a zero-byte file, a changed file and a failed save. No sequence may exceed the bounds in FR-032
- [X] T051 [P] [US2] Write `FUNC/ArtifactDownloadTest.java`: original names, attachment headers, 200, 206 and 416, `If-Range`, `HEAD`, 20 parallel starts, dropped connections, restart with an open use, the limit message with other sections still working, unsafe paths and links, and an `ArtifactManager` with an external address that is never sent to the holder

### Implementation for User Story 2

- [X] T052 [P] [US2] Create `SRC/artifacts/DownloadUse.java` with the data-model.md fields `DownloadUse.path`, `DownloadUse.size`, `DownloadUse.modified`, `DownloadUse.delivered`, `DownloadUse.repeatedBytes` and `DownloadUse.state`, and the in-memory active transfers
- [X] T053 [US2] Add the data-model.md fields `SharedLink.downloadLimit`, `SharedLink.uses` and `SharedLink.downloads` to `SRC/SharedLink.java`, and clear the uses when a link expires or is revoked (R6) (depends on T052)
- [X] T054 [US2] Create `SRC/artifacts/DownloadLedger.java`: reserve, attach, charge before writing, finish and return, under the per-link lock with the save points in R17 (depends on T053)
- [X] T055 [US2] Create `SRC/artifacts/ArtifactDownload.java`: safe path resolution, always-attachment headers, single ranges, streaming through `VirtualFile.open`, and the archive for unlimited links only (R16) (depends on T054)
- [X] T056 [US2] Create `SRC/holder/ArtifactsView.java` and `RES/holder/ArtifactsView/index.jelly` with the file list and the limit message, and add the artifact list to `SRC/holder/BuildContentReader.java` and `SRC/holder/HolderJsonWriter.java`
- [X] T057 [US2] Add the `/artifacts`, `/artifacts/<path>` and `/artifacts.zip` routes to `SRC/holder/HolderRouter.java`, and count downloads (depends on T055, T056)
- [X] T058 [US2] Accept `downloadLimit` in `SRC/ShareLinkService.java`, with the rules of data-model.md `SharedLink.downloadLimit`. Add the limit field, the forwarding warning, and the help about unreliable connections (R17) to `RES/ShareRunAction/index.jelly` and `src/main/js/pages/share/index.js`, and downloads used to `RES/ShareRunAction/summary.jelly` (depends on T053)
- [X] T059 [US2] Turn on `ARTIFACTS` in `SRC/Section.java` and make all US2 tests and `SectionIsolationTest` pass (depends on T057, T058)

**Checkpoint**: US1 and US2 both work.

---

## Phase 5: User Story 3 - Control sharing across jobs and the controller (Priority: P1)

**Goal**: Job owners and administrators see, revoke and switch off sharing, and administrators edit the settings.

**Independent Test**: Create links as several users on several jobs. Check the job tab, administration page, filters, bulk revoke, and the job, folder and controller switches (quickstart.md scenario 5).

**Requirements**: FR-051, FR-052, FR-057, FR-059

### Tests for User Story 3

- [X] T060 [P] [US3] Write `FUNC/SharingSwitchesTest.java`: job and nested folder switches refuse creation and give 410, links resume when sharing is turned back on, a job can't override its folder, moved and copied items, an unreadable `share-settings.xml` counting as off, and job configuration round trip
- [X] T061 [P] [US3] Write `FUNC/SharedLinksManagementTest.java`: the job, folder and administration addresses in contracts/management-http.md with their permissions, filters, bulk revoke, settings changes applying to existing links on the next request, no controls on an upgraded controller, and no address in any list

### Implementation for User Story 3

- [X] T062 [P] [US3] Create `SRC/SharingDisabledJobProperty.java` (`OptionalJobProperty`) and its views in `RES/SharingDisabledJobProperty/`, stored as in "Switches" in data-model.md
- [X] T063 [P] [US3] Create `SRC/SharingFolderAction.java` and `RES/SharingFolderAction/index.jelly`: the **Sharing** page for item groups, stored in `share-settings.xml`, showing when a parent has already turned sharing off (R9)
- [X] T064 [US3] Make `SRC/SharingPolicy.java` require the job and every ancestor to allow sharing, and copy the folder setting from `onCopied` in `SRC/SharedLinkItemListener.java` (depends on T062, T063)
- [X] T065 [P] [US3] Create `SRC/SharedLinksJobAction.java` and `RES/SharedLinksJobAction/index.jelly`: the **Shared links** tab with **Revoke**, for users with Job/Configure
- [X] T066 [P] [US3] Create `SRC/SharedLinksManagementLink.java` and `RES/SharedLinksManagementLink/index.jelly`: settings, filters, list and bulk revoke
- [X] T067 [US3] Write the administrator help in `RES/ShareLinksConfiguration/`: the Job/Read default (R7), and that access logs and reverse proxies record link addresses (R2) (depends on T066)
- [X] T068 [US3] Add row selection and revoke actions for the job and administration lists to `src/main/js/pages/share/index.js` (depends on T065, T066)

**Checkpoint**: All P1 stories work.

---

## Phase 6: P1 Release Gate

**Purpose**: Security review of everything so far (plan step 5). The feature must not be enabled for real users before this phase is complete.

- [X] T069 [P] Write `FUNC/SharedLinkSecrecyTest.java`: capture all loggers at the finest level and thread names over successful and failed requests on both domains, and search `share-links/`, events and lists for the id
- [X] T070 [P] Write `FUNC/StaleAccessTest.java`: revoke, expire, lower the maximum, and use each switch between two requests with a warm cache, for every route (SC-004)
- [X] T071 Review the code of Phases 1–5 against FR-014, FR-015, FR-020, FR-027 and FR-054, run quickstart.md scenarios 1–7 and 13–15, and fix what is found in `SRC/` (depends on T069, T070)
- [X] T072 Run the full `core` and `test` suites, because the feature is on by default in test controllers (R10), and fix side effects on existing tests, such as extra build actions and permission lists, in `test/src/test/java/` (depends on T071)

**Checkpoint**: P1 release candidate.

---

## Phase 7: User Story 4 - Follow related builds (Priority: P2)

**Goal**: A holder follows the shared build's upstream and downstream builds, limited to jobs the sharer could share.

**Independent Test**: Run release → scan → deploy, with an unrelated job and a related job hidden from the sharer. Share the release and check which pages open (quickstart.md scenario 8).

**Requirements**: FR-022–FR-025

### Tests for User Story 4

- [X] T073 [P] [US4] Write `UNIT/BuildLineageTest.java`: loops, missing builds, the 1,000-build cap, reused names and numbers, and names resolved through several renames
- [X] T074 [P] [US4] Write `FUNC/RelatedBuildsTest.java`: later downstream builds, unrelated, hidden, sharing-off, deleted, renamed and recreated jobs, a visible build behind a hidden one, siblings not listed (D5), a disabled or deleted sharer, no Artifacts or Run again on related pages, and identical 404 bodies (SC-003)

### Implementation for User Story 4

- [X] T075 [P] [US4] Create `SRC/lineage/JobRenameJournal.java`, stored as in "Lineage" in data-model.md, with its own `ItemListener`
- [X] T076 [US4] Create `SRC/lineage/BuildLineage.java`: write `share-downstream.xml` from `RunListener.onStarted` while the feature is enabled, and compute ancestors and descendants with the start-time checks in R14 (depends on T075)
- [X] T077 [US4] Create `SRC/lineage/LineageIndexer.java`: throttled, resumable indexing of retained builds when the feature is first enabled (depends on T076)
- [X] T078 [US4] Add data-model.md `SharedLink.confirmedJobs` to `SRC/SharedLink.java`, and keep it current on job rename and deletion in `SRC/SharedLinkItemListener.java`
- [X] T079 [US4] Create `SRC/lineage/RelatedBuilds.java`: confirm jobs at creation and when first encountered (R15), apply `SharingPolicy`, list the nearest visible builds, and match a requested path only against the computed set, never by looking the build up (depends on T076, T078)
- [X] T080 [US4] Create `SRC/holder/RelatedView.java` and `RES/holder/RelatedView/index.jelly`, and add related builds to `SRC/holder/HolderJsonWriter.java` (depends on T079)
- [X] T081 [US4] Add the `/related` routes to `SRC/holder/HolderRouter.java`, reusing the Summary, Console and Tests handlers, and give `CauseSanitizer` the real visibility check (depends on T080)
- [X] T082 [US4] Add the availability rule, confirmation at creation, and the required wording for Related builds to `SRC/ShareLinkService.java` and `RES/ShareRunAction/index.jelly` (depends on T079)
- [X] T083 [US4] Turn on `RELATED` in `SRC/Section.java` and make all US4 tests and `SectionIsolationTest` pass (depends on T077, T081, T082)

**Checkpoint**: Related builds work, and no other build can be opened.

---

## Phase 8: User Story 5 - Let an outside partner rerun a build (Priority: P2)

**Goal**: A holder reruns the shared build with changed string and choice parameters.

**Independent Test**: Rerun a parameterized build with a changed choice. Check the new build's parameters and cause, and the progress on the holder's page (quickstart.md scenarios 9 and 10).

**Requirements**: FR-035–FR-042

### Tests for User Story 5

- [X] T084 [P] [US5] Write `UNIT/RerunParametersTest.java`: each parameter type, text and other subclasses, unknown names, choices no longer on the list, line breaks, and sensitive values never mentioned
- [X] T085 [P] [US5] Write `FUNC/RerunTest.java`: Job/Build required to include the section, cause text, status codes 303, 400, 405, 409 and 429, parallel posts, an identical queued item from another user, queue refusal and cancellation, restart while running, the 21st rerun in 24 hours, `GET` and `HEAD` queuing nothing, no attribution to a signed-in holder, and the crumb still required on every other `POST`

### Implementation for User Story 5

- [X] T086 [P] [US5] Create `SRC/rerun/RerunState.java` with the data-model.md fields `RerunState.acceptedAt`, `RerunState.activeQueueId`, `RerunState.activeBuild` and `RerunState.latestBuild`, and add data-model.md `SharedLink.rerun` to `SRC/SharedLink.java`
- [X] T087 [P] [US5] Create `SRC/rerun/SharedLinkCause.java` and `RES/rerun/SharedLinkCause/description.jelly` with the FR-040 text on the build page and a neutral line in the log (R11), and `SRC/rerun/SharedLinkRerunAction.java` (R18)
- [X] T088 [P] [US5] Create `SRC/rerun/RerunParameters.java`: choose the editable parameters, validate a submission, and copy the other values on the server (R18)
- [X] T089 [US5] Create `SRC/rerun/RerunService.java`: check limits and save under the link lock before queuing, queue as anonymous, track the new build through queue and run listeners, reconcile at startup, and publish the audit event with the requester's address (depends on T086, T087, T088)
- [X] T090 [P] [US5] Create `SRC/rerun/RerunCrumbExclusion.java`, which matches only a `POST` with the filter's attribute and the exact route `rerun` (FR-042)
- [X] T091 [US5] Create `SRC/holder/RerunView.java`, and add the **Run again** form and progress to `RES/holder/SummaryView/index.jelly`, `SRC/holder/HolderJsonWriter.java` and `src/main/js/pages/share/holder.js` (depends on T089)
- [X] T092 [US5] Add `POST /rerun` and `GET /rerun/status` to `SRC/holder/HolderRouter.java`, and map `SharedLinkCause` to its fixed text in `SRC/holder/CauseSanitizer.java` (depends on T091, T090)
- [X] T093 [US5] Add the availability rule for Re-run to `SRC/ShareLinkService.java`, and the FR-038 list of changeable parameters and warning to `RES/ShareRunAction/index.jelly` (depends on T088)
- [X] T094 [US5] Turn on `RERUN` in `SRC/Section.java` and make all US5 tests and `SectionIsolationTest` pass (depends on T092, T093)

**Checkpoint**: Run again works. It is the only holder address that changes anything.

---

## Phase 9: User Story 6 - Deliver the link by email or chat (Priority: P3)

**Goal**: A sharer sends a link by email or to a chat channel, now or when the build finishes.

**Independent Test**: With a stand-in chat service on an approved host, send a test, deliver a link, and deliver on completion. Repeat with a host that isn't approved and confirm that nothing is sent (quickstart.md scenario 11).

**Requirements**: FR-043–FR-049

### Tests for User Story 6

- [X] T095 [P] [US6] Write `UNIT/WebhookHostPolicyTest.java`: built-in and administrator-added hosts, label boundaries, scheme, port, user information, IP addresses and `localhost`
- [X] T096 [P] [US6] Write `UNIT/WebhookClientTest.java`: each redirect status, a redirect to a host that isn't approved never being contacted, five redirects at most, the overall 30-second deadline with a slow body, the 4 KB limit, and no address in logged errors (SC-007)
- [X] T097 [P] [US6] Write `UNIT/WebhookFormatTest.java`: valid JSON for each service, with markup, mentions and quotes in the label escaped
- [X] T098 [P] [US6] Write `FUNC/ShareDeliveryTest.java`: Mailer installed and not configured, separate messages per recipient, `/testWebhook` permission, response and rate limit, send when finished for an aborted build, nothing sent after revocation, retry times, visible final failure, pending delivery after a restart, and recent webhooks hidden from other users and administrators

### Implementation for User Story 6

- [X] T099 [P] [US6] Create `SRC/delivery/Delivery.java` with the data-model.md fields `Delivery.type`, `Delivery.recipients`, `Delivery.webhook`, `Delivery.address`, `Delivery.when`, `Delivery.attempts`, `Delivery.nextAttemptAt`, `Delivery.status` and `Delivery.lastError`, and add data-model.md `SharedLink.deliveries` to `SRC/SharedLink.java`
- [X] T100 [P] [US6] Create `SRC/delivery/WebhookHostPolicy.java` with the built-in hosts of R19 and the hosts in data-model.md `ShareLinksConfiguration.approvedWebhookHosts`
- [X] T101 [P] [US6] Create `SRC/delivery/WebhookFormat.java` with one card format per service, and a sample card that contains no working link
- [X] T102 [US6] Create `SRC/delivery/WebhookClient.java`, which uses the configured proxy and applies `WebhookHostPolicy` before every request, including redirects (R19) (depends on T100)
- [X] T103 [P] [US6] Create the extension point `SRC/delivery/ShareLinkMailSender.java` and its default `SRC/delivery/MailerBridge.java`, with no compile-time Mailer dependency (R20)
- [X] T104 [P] [US6] Create `SRC/delivery/RecentWebhooks.java` as defined in "RecentWebhooks" in data-model.md
- [X] T105 [US6] Create `SRC/delivery/ShareDeliveryWork.java`: pick up due deliveries, check the link immediately before each send, send from a pool of four threads, retry, recover at startup, clear the stored address in final states, and publish audit events (R21) (depends on T099, T102, T101, T103)
- [X] T106 [US6] Accept `delivery` in `SRC/ShareLinkService.java`, with the rules of data-model.md `Delivery.type`, `Delivery.recipients` and `Delivery.when`, and add `/testWebhook` with its rate limit to `SRC/ShareRunAction.java` (depends on T105, T104)
- [X] T107 [US6] Add delivery fields, recent webhooks, **Send test** (response shown as plain text) and **Send when finished** to `RES/ShareRunAction/index.jelly` and `src/main/js/pages/share/index.js`, delivery status to `RES/ShareRunAction/summary.jelly`, and approved hosts to `RES/SharedLinksManagementLink/index.jelly` (depends on T106)
- [X] T108 [US6] Make all US6 tests pass, and extend `FUNC/SharedLinkSecrecyTest.java` to cover webhook addresses, recipients and the stored delivery address (depends on T107)

**Checkpoint**: Delivery works, and requests go only to approved hosts.

---

## Phase 10: User Story 7 - Automate and maintain links (Priority: P3)

**Goal**: Automation creates links by REST and CLI. Sharers extend links and share again.

**Independent Test**: Create links by REST and CLI and confirm the same limits and permission checks as the dialog. Extend one link and share another again (quickstart.md scenario 12).

**Requirements**: FR-006–FR-008

### Tests for User Story 7

- [X] T109 [P] [US7] Write `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java`: output, defaults and every exit code in contracts/cli.md
- [X] T110 [P] [US7] Write `FUNC/ExtendAndShareAgainTest.java`: extension by the sharer only, permissions checked again with the old expiry kept on refusal, the maximum counted from today, links that aren't live, and share again with independent address, count and expiry, limited sections and no copied delivery
- [X] T111 [P] [US7] Write `FUNC/CreateRoutesParityTest.java`: the same invalid and forbidden inputs are refused through the dialog's request, REST with an API token, and the CLI

### Implementation for User Story 7

- [X] T112 [US7] Add `extend` and `shareAgain` to `SRC/ShareLinkService.java`, setting data-model.md `SharedLink.extendedAt` and `SharedLink.expiresAt` under the link lock
- [X] T113 [P] [US7] Create `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` as defined in contracts/cli.md, calling `ShareLinkService`, with its texts in `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T114 [US7] Add `/links/<ref>/extend` and `/links/<ref>/shareAgain` to `SRC/ShareRunAction.java` as defined in contracts/management-http.md (depends on T112)
- [X] T115 [US7] Add **Extend** and **Share again** to `RES/ShareRunAction/summary.jelly` and `src/main/js/pages/share/index.js` (depends on T114)

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Usage statistics, languages, accessibility, load and final checks (plan step 10)

- [X] T116 [P] Create `SRC/SharedLinkTelemetry.java` with the aggregates in FR-065 only, its texts, and `FUNC/SharedLinkTelemetryTest.java`, which checks that no label, name, address or reference is reported
- [X] T117 [P] Add `de`, `es`, `fr`, `it`, `ja`, `pt_BR`, `sv_SE` and `zh_TW` translations for the texts in `RES/`, `core/src/main/resources/hudson/model/` and `core/src/main/resources/hudson/cli/` (R25)
- [ ] T118 [P] Check the holder pages and the dialog with keyboard only, with a screen reader, and for contrast in light and dark themes. Fix problems in `RES/holder/`, `RES/ShareRunAction/`, `src/main/js/pages/share/` and `src/main/scss/share/holder.scss` (FR-066)
- [X] T119 Confirm that `FUNC/SectionIsolationTest.java` now covers all 32 section combinations and every route in contracts/holder-http.md, and add any that are missing (SC-002)
- [X] T120 Run the load check in quickstart.md and fix problems in `SRC/holder/` (SC-006)
- [X] T121 [P] Recheck the vendors' webhook domains, test Teams with a real webhook if one is available, and update `SRC/delivery/WebhookHostPolicy.java` (R19)
- [X] T122 Repeat the security review for Phases 7–10 in `SRC/`: route list, crumb exclusion, lineage checks, outbound requests and stored secrets
- [X] T123 Run every manual scenario in `specs/001-shared-build-links/quickstart.md` and record any that couldn't be run (depends on T122)
- [X] T124 Run the full `core` and `test` suites, `yarn lint`, `yarn test`, checkstyle, spotless and SpotBugs, and fix all findings in the source and test paths listed in `specs/001-shared-build-links/plan.md` (depends on all earlier tasks)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┐
                            ├→ US3 ─┴→ P1 gate ─┬→ US4 ─┐
                            │                   ├→ US5 ─┤
                            │                   ├→ US6 ─┼→ Polish
                            │                   └→ US7 ─┘
```

- **US1** needs only the foundation. Every later story extends its service, router or form.
- **US2 and US3** need US1 and are independent of each other.
- **P1 gate** needs US1–US3.
- **US4–US7** are independent of each other. By code they need only US1; they come after the gate because the P1 release candidate has priority. US6's approved-hosts field also needs the administration page from US3, and US7's checks for download limits need US2.
- **Early merge**: T075 and T076 can be merged any time after Phase 2. Doing so reduces later indexing (plan.md, "Delivery Order").

### Within each story

Tests, then records and state, then services, then routes and views, then the form, then turning the section on. A section stays off until its tests pass, so unfinished stories can be merged safely.

### Files shared between stories

These files are changed by several stories, so coordinate when stories run in parallel: `SRC/SharedLink.java`, `SRC/ShareLinkService.java`, `SRC/ShareRunAction.java`, `SRC/Section.java`, `SRC/holder/HolderRouter.java`, `SRC/holder/HolderJsonWriter.java`, `RES/ShareRunAction/` and `src/main/js/pages/share/index.js`.

### Confirmations wanted

Spec decisions D1, D4 and D6 affect the data model or permissions. The plan asks for them to be confirmed before US1, US4 and US5. If nobody is available, continue with them as written.

---

## Parallel Examples

| Phase | Can run together |
|---|---|
| Foundational | Tests T003–T010; then T011, T012, T016 and T023 |
| US1 | Tests T028–T034; then T036, T037, T038, T039, T040 and T045 |
| US2 | Tests T050 and T051, with T052 |
| US3 | Tests T060 and T061; then T062, T063, T065 and T066 |
| US4 | Tests T073 and T074, with T075 |
| US5 | Tests T084 and T085; then T086, T087, T088 and T090 |
| US6 | Tests T095–T098; then T099, T100, T101, T103 and T104 |
| US7 | Tests T109–T111; then T112 and T113 |

---

## Implementation Strategy

1. **MVP**: Phases 1–3. Stop and validate US1 alone. This is enough for a demonstration, but not for real users.
2. **P1 release candidate**: Add US2 and US3, then complete the Phase 6 gate.
3. **Increments**: Add US4, US5, US6 and US7 in that order, validating each at its checkpoint.
4. **Release**: Complete Phase 11.

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

| Decision | Reason |
|---|---|
| Tests are included and written first | Required by the plan, although the spec doesn't ask for test-first development |
| The P1 security review is its own phase | It is step 5 of the plan and belongs to no single story |
| The resource domain accepts a known link even when the feature is disabled (T027) | R4 accepts links only while the feature is enabled, which would give 404 there instead of the 410 that FR-018 requires |
| `Authorization` is hidden for link requests (T022) | Jenkins answers invalid credentials with 401, which would show the login prompt that FR-010 forbids |
| A `POST` to a link address other than `rerun` may get the standard 403 for a missing crumb instead of 405 | The crumb check runs before the router, and FR-042 limits the exemption to `rerun`. The response reveals nothing about the link |
| Each story turns on its own sections in `Section` | The plan requires unfinished sections to be missing from the dialog and rejected |

## Decisions Made During Implementation

Nobody was available to confirm these.

| Decision | Reason |
|---|---|
| Members of the **Share** action and the **Shared links** tab exist only for signed-in users | Anonymous visitors can never share, and other visitors get the usual 404 |
| `ShareLinksConfiguration/config.jelly` is empty | The settings are on their own page, but the security page includes this view, and configuration as code ignores settings without one |
| A link record is deleted only if its job exists but the build is gone | A job that fails to load must not destroy its links |
| Only `GET` requests for HTML pages count as views. `HEAD` is answered like `GET` | Link previews and scripts would distort the count |
| On links with a used-up limit, the artifacts page lists only files whose download can still be resumed | FR-031 allows resuming, and nothing else can be downloaded |
| Creating a link while sharing is off for the job returns `409 sharing_disabled`, failing to save returns `500 save_failed`, a malformed body returns `400 invalid_request`, and a failed webhook connection returns `502 test_failed` | These cases have no code in the contract |
| CLI exit codes: 2 for missing or conflicting options, 3 for rejected values, 4 for states that forbid sharing, 6 for missing permissions | Matches the codes of other commands |
| Email recipients are stored in the link's file until the delivery has ended. Webhooks and the address in a pending delivery are encrypted | Recipients aren't credentials |
| `share/holder` doesn't use the shared `vendors` bundle | Holder pages must not load the rest of Jenkins' scripts |
| Telemetry runs from 2027-01-01 to 2028-01-01 | A trial needs an end date; the release team should confirm it |

## Validation Notes

- **T118**: The holder pages and the dialog were checked in Chromium with axe in light and dark mode, and by keyboard. No problems remain. **No screen reader was available**, so that check is still open and the task isn't ticked. On the signed-in pages, axe also reports the contrast, checkbox labels and help buttons of Jenkins' shared controls, which this feature doesn't change.
- **T120**: Run as specified for 15 minutes with 40 links while builds and the full test suites ran on the same machine: 2400 requests, 95th percentile 0.143 s, maximum 5.530 s, 0 errors. Prepared content is capped at 48 MB. Build throughput was only compared in a 20-second run at about 15 times the request rate, and didn't drop.
- **T121**: Public sources confirm the built-in domains, including `environment.api.powerplatform.com` for Teams. **No real Teams webhook was available.** Whether GovSlack uses another host couldn't be confirmed; administrators can approve it.
- **T123**: Scenarios 1–10 and 12–15 were run against a real controller. For 11, unapproved hosts were tried there; the redirect from an approved host is covered only by `WebhookClientTest`. Pending deliveries in 13 are covered only by the automated tests.
- **T124**: All `core` tests pass. In the final `test` run, only `JobTest.interruptOnDelete` failed: it took 1.17 s with a limit of 1 s, under heavy parallel load. It passed three times out of three when repeated alone.
