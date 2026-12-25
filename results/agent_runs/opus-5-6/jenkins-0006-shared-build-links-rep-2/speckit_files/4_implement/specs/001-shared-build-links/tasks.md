---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (R1–R29), [data-model.md](data-model.md),
[contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's Testing section and SC-002 to SC-006 require them.

**Organization**: Tasks are grouped by user story so each story can be built and tested separately.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighbouring [P] tasks (different files, no unfinished dependency)
- **[Story]**: The user story the task belongs to (US1–US7)

## Path Conventions

| Short form | Full path |
|------------|-----------|
| `SHARE/` | `core/src/main/java/jenkins/share/` |
| `VIEWS/` | `core/src/main/resources/jenkins/share/` |
| `UNIT/` | `core/src/test/java/jenkins/share/` |
| `FUNC/` | `test/src/test/java/jenkins/share/` |

All other paths start at the repository root.

## Conventions for every task

- A name in the form `data-model.md` `Entity.field` points to the field's rules. Implement them as written there.
- New types are `@Restricted(NoExternalUse.class)`, except the public ones in `contracts/cli-and-extensions.md`. Public API uses `@since TODO`.
- Text shown to users goes in `Messages.properties` or a view's `.properties` file. Holder-facing text goes only in
  `VIEWS/holder/Messages.properties` and the views of holder view models, so it can be translated as one set (T099).
- Log messages about links use the reference, never the identifier or URL.

## Decisions made while generating the tasks

1. **Sections appear as they are built.** `Section` has a set of implemented sections, starting with Summary, Console and Tests. US3, US4 and
   US5 each add theirs. Until then the dialog, REST and CLI refuse the others.
2. **Fields arrive with their story.** `ShareLink` starts with the fields US1 and US2 need. Later stories add their own, and files saved
   earlier must still load.
3. **Holder views belong to view models, not to `ShareRootAction`.** Stapler serves any view of a root action by name, for example
   `/share/front`, before `doDynamic` runs. That would skip the link checks.
4. **The downstream index records whenever the master switch is on**, even if an administrator has turned the feature off, so related builds
   are complete when it is turned on.
5. **Usage statistics are counted in memory** and restart at zero with Jenkins, because dead link records drop most fields.
6. **Changing the master switch default to on is not a task here.** See "Left for release".

## Decisions made while implementing

1. **All sections landed together**, so `Section` has no set of implemented sections (replaces decision 1 above).
2. **`ChainResolverTest` is in `FUNC/related/` and `WebhookClientTest` in `FUNC/delivery/`**, because they need package-private access.
3. **`..` in holder addresses is answered by `SHARE/holder/SharePathFilter.java`.** Stapler refuses such paths with an exception that has the
   full address, and Jenkins logs it at `WARNING` before `ShareRootAction` runs.
4. **More classes redact addresses than planned** (R12): `ChainedServletFilter2`, `CrumbFilter`, `StaplerDispatchValidator` and
   `CspDecorator`. Stapler, Jetty and other libraries still log addresses at `FINE` or lower, which is off by default, and Stapler names the
   request thread after the address until the handler starts.
5. **Status codes the contract leaves open**: creating a link for a restricted job or with the feature off gives 409, after the 403 check;
   extending or revoking a dead link gives 409; `create` accepts only JSON (else 415). Suspended links can be revoked.
6. **Extending must move the expiry later.** Shortening is done by revoking and sharing again.
7. **`duplicate` without `downloadLimit` keeps the original limit**; an explicit `null` means no limit.
8. **The page without scripts posts to `<build URL>/share/form`**; "share again" uses `?duplicate=<ref>`.
9. **The CLI returns exit code 3 for a permalink that points to no build.**
10. **Any `POST` below `/share/` except the link's own `run-again` gives 405**, also for related builds.
11. **A failing test-result provider counts as "no results"** and is asked again on the next request.

---

## Phase 1: Setup

**Purpose**: The switch, script and style entries, and test support

- [X] T001 Create `SHARE/ShareLinks.java` with the master switch read from `jenkins.share.ShareLinks.enabled` (default `false`, changeable by tests) and a replaceable `java.time.Clock` that all feature code uses for the current time (R1, R29)
- [X] T002 [P] Create empty `src/main/js/pages/share/holder.js`, `src/main/js/pages/share/dialog.js`, `src/main/scss/pages/_share.scss` and `src/main/scss/share-holder.scss`; add `_share` to `src/main/scss/pages/_index.scss`; add the `pages/share/holder` (script and `share-holder.scss`) and `pages/share/dialog` entries to `webpack.config.js`. Build `share-holder.scss` from the existing partials, as `src/main/scss/simple-page.scss` does
- [X] T003 [P] Create `FUNC/ShareLinksTestSupport.java`: turns the switch and feature on and restores them afterwards, sets a fake clock, creates users with given permissions, creates a link through `POST <build URL>/share/create`, and requests link addresses without a session

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, link records and the single write path

**⚠️ CRITICAL**: No user story can start until this phase is complete

- [X] T004 [P] Add `Run.SHARE` (scope `PermissionScope.RUN`, implied by `Permission.HUDSON_ADMINISTER`) in `core/src/main/java/hudson/model/Run.java` and its description in `core/src/main/resources/hudson/model/Messages.properties`; the Javadoc tells plugins to call `SharePermissions` instead (R7)
- [X] T005 [P] Create `SHARE/model/Section.java` with the values in `data-model.md` under ShareLink and the set of implemented sections (decision 1)
- [X] T006 [P] Create `SHARE/ShareUrls.java`: generate a 32-byte `SecureRandom` base64url identifier, hash it with SHA-256, build the link URL on the resource root URL when configured or else the root URL, and `redact(String)` identifiers from any text, including URL-encoded paths (R4, R10, R12)
- [X] T007 Create `SHARE/ShareLinksConfiguration.java` as a `GlobalConfiguration` with symbol `sharedBuildLinks` and no view on the System page. Implement `ShareLinksConfiguration.enabled`, `ShareLinksConfiguration.maximumLifetimeDays`, `ShareLinksConfiguration.availableSections` and `ShareLinksConfiguration.jobReadGrantsShare` as defined in `data-model.md`. Decide and save `enabled` once on first start as described in R26
- [X] T008 Create `SHARE/SharePermissions.java` with public `canShare(Job, Authentication)` following R7: real signed-in user, Job/Read, and either `Run.SHARE` or the setting (depends on T004, T007)
- [X] T009 Create `SHARE/model/ShareLink.java`. Implement these fields as defined in `data-model.md`: `ShareLink.reference`, `ShareLink.idHash`, `ShareLink.jobFullName`, `ShareLink.buildNumber`, `ShareLink.buildStartTime`, `ShareLink.label`, `ShareLink.sections`, `ShareLink.sharerId`, `ShareLink.sharerName`, `ShareLink.createdAt`, `ShareLink.lastExtendedAt`, `ShareLink.expiresAt`, `ShareLink.revokedAt`, `ShareLink.revokedBy`, `ShareLink.views` and `ShareLink.firstViewedAt`. Calculate the state with the `data-model.md` State table, in its order. Give each link one lock (depends on T001, T005)
- [X] T010 [P] Create `SHARE/store/SharingRestrictions.java`, saved in `share-links/restrictions.xml`, implementing the `data-model.md` Restriction record (`Restriction` full name) and the check that an item or any ancestor is restricted (R25)
- [X] T011 Create `SHARE/store/ShareLinkStore.java`: one `XmlFile` per link, indexes by hash, reference and build, and the save, failure and unreadable-file rules in `data-model.md` under Files. A periodic task saves view counts and reduces dead links to the fields the State table needs (R4, R5) (depends on T009)
- [X] T012 Create `SHARE/store/ItemAndRunListener.java`: on rename or move, update links and restrictions; on job or build deletion, delete links; on job or folder deletion, remove its restriction (R6) (depends on T010, T011)
- [X] T013 [P] Create `SHARE/ShareLinkListener.java`, public, with the callbacks and event fields in `contracts/cli-and-extensions.md`. A failing listener is logged and ignored. Also write the `INFO` log line for each event here, with control characters escaped
- [X] T014 Create `SHARE/ShareLinkService.java` with `create` and its typed request and error objects (field and message). Follow "Creating, extending, sharing again" steps 1, 2 and 5 in `data-model.md`, and the defaults and refusals in `contracts/management-http.md` under Create. Return the URL only from this call (R8) (depends on T006, T008, T011, T013)
- [X] T015 [P] Redact logged request URLs with `ShareUrls.redact` in `core/src/main/java/jenkins/security/SuspiciousRequestFilter.java`, and extend `test/src/test/java/jenkins/security/SuspiciousRequestFilterTest.java` to check it (depends on T006)
- [X] T016 [P] Unit tests in `UNIT/model/ShareLinkTest.java` (every State row and its order, boundary times, lowered and raised maximum) and `UNIT/ShareUrlsTest.java` (length, uniqueness, hash, redaction)
- [X] T017 [P] Functional tests in `FUNC/ShareLinkServiceTest.java`: permission rules including anonymous, no security, matrix-auth `Run/Share` with the default off, Job/Build and Run/Artifacts; every invalid value names its field; first-start default for new installs and upgrades
- [X] T018 [P] Functional tests in `FUNC/ShareLinkLifecycleTest.java`: restart with `JenkinsSessionExtension`, rename, folder move, build and job deletion, reuse of a job name and build number, unreadable link file, failed save of a revocation

**Checkpoint**: Links can be created through the service, saved and looked up

---

## Phase 3: User Story 1 - Share a build and view it without an account (Priority: P1) 🎯 MVP

**Goal**: A sharer creates a link in a dialog; anyone with it sees Summary and the chosen Console and Tests.

**Independent Test**: Create links with different sections for one build, open them without a session, and compare what is shown with what
was chosen (quickstart scenarios 1–3 and 13).

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests in `UNIT/holder/HolderRouterTest.java`: every address in `contracts/holder-http.md` for this story, plus unknown, encoded, `..`, double-slash, semicolon and Stapler-style paths (`/api/xml`, `/build/`, `/front`)
- [X] T020 [P] [US1] Unit tests in `UNIT/holder/CauseRendererTest.java`: each cause type in R18, with upstream and plugin causes giving only the generic text
- [X] T021 [P] [US1] Functional tests in `FUNC/HolderPagesTest.java`: every section combination against every address with links to one build used alternately (SC-002); same response with and without a signed-in session; headers from the contract; no cookie; identical 404 pages and identical 410 pages; views of `ShareRootAction` and its view models not reachable by name; markup in label and description cannot run script
- [X] T022 [P] [US1] Functional tests in `FUNC/HolderConsoleTest.java`: annotations and masking kept in both forms, progress on a running build, 400 for `X-ConsoleAnnotator` elsewhere, 150 KB limit on the front page
- [X] T023 [P] [US1] Functional tests in `FUNC/HolderTestResultsTest.java` with the JUnit plugin: summary, case pages, unknown case key, build without results
- [X] T024 [P] [US1] Functional tests in `FUNC/ShareDialogTest.java`: who sees **Share**; greyed-out sections (FR-007); `POST create` status codes 201, 400, 403, 404 and 415; missing crumb refused; page works without scripts
- [X] T025 [P] [US1] Functional tests in `FUNC/ShareLinkLeakTest.java`: capture all logging at `ALL`, use a link normally and with bad paths, methods, crumbs and semicolons, force an error in a handler, then check that no log record, thread name or file under `$JENKINS_HOME` contains the identifier
- [X] T026 [P] [US1] Extend `test/src/test/java/jenkins/security/ResourceDomainTest.java`: `/share/…` works on the resource domain with its styles, other pages still return 404, and new links use that domain
- [X] T027 [P] [US1] Vitest tests in `src/test/js/share-dialog.test.js` (create, field errors, copy) and `src/test/js/share-holder.test.js` (refresh every 5 seconds, stop when the build finishes)

### Holder pages

- [X] T028 [P] [US1] Create `SHARE/holder/BuildLocator.java`: find the run as SYSTEM and check job, number and start time (R3, R6)
- [X] T029 [P] [US1] Create `SHARE/holder/CauseRenderer.java` following R18; upstream causes always use the generic text until US4
- [X] T030 [P] [US1] Create `SHARE/holder/BuildContentCache.java` with the key and limits in R21, for finished builds only
- [X] T031 [P] [US1] Create `SHARE/holder/ShareAssets.java`: serve a fixed list of files from `war/src/main/webapp/jsbundles/pages/share/` and needed icons at `/share/assets/<file>`, and `console-annotations.css` built from annotator stylesheets (R10, R13). Every `url(…)` in the served CSS must resolve to a file on the list; styles that use `../images/svgs/` do not, so avoid or rewrite them
- [X] T032 [P] [US1] Create `SHARE/holder/ShareCrumbExclusion.java`: answer 405 to every POST under `/share/` for now, without passing it on or logging the address (R9)
- [X] T033 [P] [US1] Create `SHARE/tests/SharedTestResultProvider.java` (public) with its plain result types, and `SHARE/tests/JUnitPluginResults.java`, which reads the JUnit plugin by reflection and gives each case a hashed key (R14)
- [X] T034 [US1] Create `SHARE/holder/HolderContext.java` (constructor usable only by the request sequence; holds link, target run and effective sections) and `SHARE/holder/HolderRouter.java`, which maps method and path to a handler or 404, 405 or a redirect that adds the final slash (depends on T028)
- [X] T035 [US1] Create `SHARE/holder/ConsoleSection.java`: front-page tail, full output, `consoleText` and `console/progress` with the parameters and headers in `contracts/holder-http.md` (R13) (depends on T030, T034)
- [X] T036 [US1] Create the immutable view models `SHARE/holder/FrontPageView.java` (also produces the contract's JSON), `SHARE/holder/ConsoleView.java`, `SHARE/holder/TestsView.java`, `SHARE/holder/TestCaseView.java` and `SHARE/holder/ErrorView.java`. A section that is not available has no data in the model (depends on T029, T033, T035)
- [X] T037 [US1] Create standalone Jelly views and `.properties` files in `VIEWS/holder/<view model>/index.jelly` for the five view models and shared text in `VIEWS/holder/Messages.properties`. No `l:layout`, inline script or inline style; descriptions go through the markup formatter (R11) (depends on T036)
- [X] T038 [US1] Create `SHARE/holder/ShareRootAction.java`, an `UnprotectedRootAction` at `share` with only `doDynamic`. Follow the plan's "Holder request" sequence and the contract's order of checks, headers and status codes. Rename the thread, run as anonymous, count views, catch all exceptions and log only the reference (R2, R3, R11, R12) (depends on T031, T032, T034, T037)
- [X] T039 [US1] Allow `/share/…` in `core/src/main/java/jenkins/security/ResourceDomainFilter.java` and redact its log messages (R10, R12)
- [X] T040 [P] [US1] Write `src/main/js/pages/share/holder.js`: poll `console/progress` every 5 seconds while the build runs, then reload the summary once. Import nothing from `node_modules`, so no `vendors` bundle is needed
- [X] T041 [P] [US1] Style holder pages in `src/main/scss/pages/_share.scss` and `src/main/scss/share-holder.scss` for narrow screens, keyboard focus and dark mode

### Share dialog

- [X] T042 [US1] Create `SHARE/ui/RunShareAction.java` and its `TransientActionFactory`, shown only when `SharePermissions.canShare` and the feature is on, with URL `share`: `dialog`, a page version without scripts, and `@RequirePOST` `create` that follows `contracts/management-http.md`, including the error body and refusal of unknown fields (depends on T014)
- [X] T043 [US1] Create `VIEWS/ui/RunShareAction/action.jelly` (sidebar entry with `data-type="dialog-opener"`), `dialog.jelly`, `index.jelly` and `.properties` files: label, sections with the explanations in FR-006 and R13, FR-007 states, lifetime, and the result with **Copy**. For the "⋯" menu and the new build page, return a `JavaScriptEvent` that opens the dialog and loads the dialog script; avoid duplicate entries (depends on T042)
- [X] T044 [US1] Write `src/main/js/pages/share/dialog.js`: submit JSON with the crumb, show errors beside their fields, show the URL once and copy it (depends on T043)

**Checkpoint**: US1 works on its own. Do not release it without US2, which adds revocation

---

## Phase 4: User Story 2 - Control and revoke links (Priority: P1)

**Goal**: Sharers, job owners and administrators see, extend and revoke links, restrict sharing and set limits.

**Independent Test**: Create links as several users, revoke them or change settings in each role, and confirm the next request to each link is
refused (quickstart scenarios 4 and 11).

### Tests for User Story 2

- [X] T045 [P] [US2] Functional tests in `FUNC/ManageLinksTest.java`: revoke, extend and share again for every role; refusals 403, 404 and 409; sharer who lost Run/Share; lists contain no URL or hash
- [X] T046 [P] [US2] Functional tests in `FUNC/LinkStopsWorkingTest.java`: view a link, then check that the next request to every address fails after revocation, expiry, a job or folder restriction, feature off, and a section turned off (SC-003); restoring sharing brings back only links that are otherwise live; a link outlives its sharer's account
- [X] T047 [P] [US2] Functional tests in `FUNC/SharedBuildLinksManagementTest.java`: filters, bulk revoke of exactly the selected links, administrator only, lowering then raising the maximum does not lengthen links (SC-004), settings survive a restart

### Implementation for User Story 2

- [X] T048 [US2] Add `extend`, `duplicate` and `revoke` to `SHARE/ShareLinkService.java`, following steps 3–5 of "Creating, extending, sharing again" in `data-model.md` and the roles in `contracts/management-http.md`. Setting `data-model.md` `ShareLink.revokedAt` and `ShareLink.revokedBy` blocks the link in memory even if saving fails
- [X] T049 [US2] In `SHARE/ShareLinksConfiguration.java`, shorten stored `data-model.md` `ShareLink.expiresAt` values through `SHARE/store/ShareLinkStore.java` when `ShareLinksConfiguration.maximumLifetimeDays`, also defined in `data-model.md`, is lowered by any route (R5)
- [X] T050 [US2] Create `SHARE/ui/LinkRow.java` and `VIEWS/ui/LinkRow/row.jelly`: one list row used by all three lists, with the fields under Lists in `contracts/management-http.md`. Columns for downloads and delivery stay empty until US3 and US6
- [X] T051 [US2] Add the live-link list and `links/<ref>/{extend,duplicate,revoke}` to `SHARE/ui/RunShareAction.java`, `VIEWS/ui/RunShareAction/index.jelly` and `src/main/js/pages/share/dialog.js` (depends on T048, T050)
- [X] T052 [P] [US2] Create `SHARE/ui/SharedLinksTab.java` with its factory and `VIEWS/ui/SharedLinksTab/index.jelly`: the job's links, **Revoke** and the sharing switch, for Job/Configure (depends on T048, T050)
- [X] T053 [P] [US2] Create `SHARE/ui/FolderSharingAction.java` with its factory and `VIEWS/ui/FolderSharingAction/index.jelly`: the sharing switch for item groups other than Jenkins itself, for Job/Configure (depends on T010)
- [X] T054 [P] [US2] Create `SHARE/ui/SharedBuildLinksManagement.java`, a `ManagementLink` in the Security category at `shared-build-links`, with `VIEWS/ui/SharedBuildLinksManagement/index.jelly` and help files: filters, bulk revoke with a result for each link, and settings. Help covers log exposure (R12), external storage and what each setting does to existing links (depends on T048, T049, T050)

**Checkpoint**: US1 and US2 together are the smallest version to preview

---

## Phase 5: User Story 3 - Send artifacts with a download limit (Priority: P2)

**Goal**: Holders list and download archived artifacts, resuming when needed, within a limit.

**Independent Test**: Share a large artifact with a limit, interrupt and resume it, download in parallel, and check the count and refusal message
(quickstart scenarios 5 and 6).

### Tests for User Story 3

- [X] T055 [P] [US3] Unit tests in `UNIT/download/ByteRangeTest.java` (valid, suffix, open, multiple, malformed, unsatisfiable) and `UNIT/download/ClaimLedgerTest.java` (every row of the `data-model.md` Download claim tables, twice-size boundary, missing last byte, simultaneous requests, changed file, restart)
- [X] T056 [P] [US3] Functional tests in `FUNC/ArtifactDownloadTest.java`: five interruptions use one download and parallel starts respect the limit (SC-006); refusal message while other sections work; headers, `If-Range` and 304; symlinks, `..`, zip and glob addresses return 404; an external artifact manager is streamed without redirect; an HTML artifact is an attachment; a claim that cannot be saved gives 503

### Implementation for User Story 3

- [X] T057 [P] [US3] Create `SHARE/download/ByteRange.java`: parse one range; several ranges mean the whole file
- [X] T058 [P] [US3] Create `SHARE/model/DownloadClaim.java` implementing `DownloadClaim.path`, `DownloadClaim.size`, `DownloadClaim.lastModified`, `DownloadClaim.sentRanges`, `DownloadClaim.bytesCharged`, `DownloadClaim.claimedAt`, `DownloadClaim.completedAt` and `DownloadClaim.activeFull` as defined in `data-model.md` under Download claim
- [X] T059 [US3] Add `ShareLink.downloadLimit` and `ShareLink.claims`, as defined in `data-model.md`, to `SHARE/model/ShareLink.java`; accept and validate the limit in `SHARE/ShareLinkService.java`; mark Artifacts as implemented in `SHARE/model/Section.java` (depends on T058)
- [X] T060 [US3] Create `SHARE/download/ClaimLedger.java`: choose or create a claim and reserve bytes under the link's lock, save before returning, give back unsent bytes at the end, and save progress at the rate in `data-model.md` (depends on T059)
- [X] T061 [US3] Create `SHARE/download/ArtifactDownload.java` following Files in `contracts/holder-http.md` and R19. No file data is sent while holding the lock (depends on T057, T060)
- [X] T062 [US3] Add the artifact addresses to `SHARE/holder/HolderRouter.java`; add the list, limit and use to `SHARE/holder/FrontPageView.java` and its view; create `SHARE/holder/ArtifactsView.java` and `VIEWS/holder/ArtifactsView/index.jelly` with the "downloads used" message (depends on T061)
- [X] T063 [US3] Add the Artifacts section, explanation and limit to `VIEWS/ui/RunShareAction/dialog.jelly` and `src/main/js/pages/share/dialog.js`, and downloads used to `SHARE/ui/LinkRow.java` and its view (depends on T059)

**Checkpoint**: Artifacts can be sent with a limit

---

## Phase 6: User Story 4 - Follow related builds (Priority: P2)

**Goal**: Holders follow upstream and downstream builds under the same link, seeing only what the sharer may share.

**Independent Test**: Share the middle build of a chain, follow it both ways, and try unrelated builds and jobs the sharer cannot read
(quickstart scenarios 7 and 8).

**Start T067 and T068 straight after Phase 2 if possible**: the index and rename history only cover what happens after they exist.

### Tests for User Story 4

- [X] T064 [P] [US4] Unit tests in `UNIT/store/JobRenameHistoryTest.java`: repeated renames, folder moves, a name reused by another job
- [X] T065 [P] [US4] Functional tests in `FUNC/ChainResolverTest.java` with triggered jobs: the list rules in `data-model.md` under Related builds for the shared build, ancestors and descendants; cycles; the limits in R16; hidden builds as barriers; index backfill and its cap; index write failure does not affect the build
- [X] T066 [P] [US4] Functional tests in `FUNC/RelatedBuildsTest.java` (SC-005): unrelated, hidden and missing builds give the same 404; Artifacts and Run again never offered; restriction turned on later; a downstream build that starts after the sharer is removed is omitted for a new job and listed for an approved one; job names containing `console` or numbers; upstream cause text for shown and hidden builds

### Implementation for User Story 4

- [X] T067 [P] [US4] Create `SHARE/store/JobRenameHistory.java`, saved in `share-links/renames.xml`, and record renames from `SHARE/store/ItemAndRunListener.java`
- [X] T068 [P] [US4] Create `SHARE/related/DownstreamIndex.java`: a `RunListener` that appends to `downstream-builds.txt` in the upstream build's directory, and a reader. Record whenever the master switch is on (decision 4); log failures only (R16)
- [X] T069 [P] [US4] Create `SHARE/related/SharerAccess.java`: check a job as the sharer with `ImpersonatingUserDetailsService2`, omitting it if the account cannot be confirmed (R17)
- [X] T070 [US4] Add `ShareLink.approvedJobs`, as defined in `data-model.md`, to `SHARE/model/ShareLink.java` and keep it correct in `SHARE/store/ItemAndRunListener.java`; mark Related builds as implemented in `SHARE/model/Section.java` (depends on T067)
- [X] T071 [US4] Create `SHARE/related/IndexBackfill.java`: a background scan for builds older than the index, with the cap in R16 (depends on T068)
- [X] T072 [US4] Create `SHARE/related/ChainResolver.java`: visibility, lists, membership proof, limits and barriers, as in `data-model.md` under Related builds and R16 (depends on T067, T068, T069, T070)
- [X] T073 [US4] Record approvals when a link is created (`SHARE/ShareLinkService.java`), when a downstream build is recorded (`SHARE/related/DownstreamIndex.java`) and on view; start the backfill on creation (R17) (depends on T071, T072)
- [X] T074 [US4] Add related addresses, read from the right, to `SHARE/holder/HolderRouter.java` and the chain check to `SHARE/holder/ShareRootAction.java`; add the list and "shortened" note to `SHARE/holder/FrontPageView.java` and its view; name visible upstream builds in `SHARE/holder/CauseRenderer.java` (depends on T072)
- [X] T075 [US4] Add the Related builds section, with the FR-007 note when there are none yet, to `VIEWS/ui/RunShareAction/dialog.jelly` (depends on T070)

**Checkpoint**: A chain can be followed under one link

---

## Phase 7: User Story 5 - Run a build again (Priority: P2)

**Goal**: Holders start a new build with changed string or choice values and follow its result.

**Independent Test**: Share a parameterized build with Re-run on, submit allowed and disallowed values, and inspect the new build
(quickstart scenario 9).

### Tests for User Story 5

- [X] T076 [P] [US5] Functional tests in `FUNC/RunAgainTest.java`: values kept and changed; each refusal in `contracts/holder-http.md` (400, 409, 429) queues nothing; password value absent from page, JSON and errors; GET and HEAD never queue; identical queued builds are not merged; cause text on the build and only the reference in its log; status refused for builds from another link; limits survive a restart; job with a file parameter; no crumb needed for `run-again` but still needed elsewhere

### Implementation for User Story 5

- [X] T077 [P] [US5] Create `SHARE/rerun/SharedLinkCause.java` with the text in FR-035 and a `print` that writes only the reference (R18), and `SHARE/rerun/SharedLinkRerunAction.java` with `shouldSchedule` returning `true` (R20)
- [X] T078 [US5] Create `SHARE/model/Rerun.java` implementing `Rerun.rerunRef`, `Rerun.queueId`, `Rerun.buildNumber`, `Rerun.requestedAt` and `Rerun.finished`, add `ShareLink.reruns` to `SHARE/model/ShareLink.java`, all as defined in `data-model.md`, and mark Re-run as implemented in `SHARE/model/Section.java`
- [X] T079 [US5] Create `SHARE/rerun/RunAgain.java`: form model, parameter checks, reserving and releasing the slot under the link's lock, scheduling and status, following R20 and Run again in `contracts/holder-http.md`. Fire `onRerun` (depends on T077, T078)
- [X] T080 [US5] Add `POST run-again` and `GET run-again/<rerunRef>` to `SHARE/holder/HolderRouter.java`; let `SHARE/holder/ShareCrumbExclusion.java` pass only the exact POST address in R9; add the form and status to `SHARE/holder/FrontPageView.java`, its view and `src/main/js/pages/share/holder.js`; show this link's own cause in `SHARE/holder/CauseRenderer.java` (depends on T079)
- [X] T081 [US5] Add the Re-run section, explanation and FR-007 states, including jobs with file parameters, to `VIEWS/ui/RunShareAction/dialog.jelly` (depends on T078)

**Checkpoint**: Holders can run the build again within the limits

---

## Phase 8: User Story 6 - Deliver a link by email or chat (Priority: P3)

**Goal**: Sharers test a destination and send the link now or when the build finishes.

**Independent Test**: Deliver to permitted email and chat destinations, provoke service errors, and try destinations that are not permitted
(quickstart scenario 10).

### Tests for User Story 6

- [X] T082 [P] [US6] Unit tests in `UNIT/delivery/DestinationPolicyTest.java` (patterns, ports, HTTP flag, user info, IP addresses, look-alike hosts) and `UNIT/delivery/MessageFormatsTest.java` (each service, markup, control characters, `@here`, `<!channel>`)
- [X] T083 [P] [US6] Functional tests in `FUNC/WebhookDeliveryTest.java` with a local HTTP server: status and first 4 KB shown as text; redirect to a destination that is not permitted makes no request; timeout; proxy; retries after 1, 5 and 15 minutes with the fake clock; send when finished, including aborted builds and a restart; cancelled when the link is not live; hourly limit; stored files contain no readable link or webhook URL
- [X] T084 [P] [US6] Functional tests in `FUNC/EmailDeliveryTest.java` with the Mailer plugin (one message per address, 20-address limit, no header injection, unavailable without an SMTP host) and `FUNC/RecentDestinationsTest.java` (last five, only the owner sees them, absent from the user API and configuration page)

### Implementation for User Story 6

- [X] T085 [P] [US6] Add `ShareLinksConfiguration.permittedDestinations`, as defined in `data-model.md`, with the defaults in R22 to `SHARE/ShareLinksConfiguration.java` and `VIEWS/ui/SharedBuildLinksManagement/index.jelly`, and create `SHARE/delivery/DestinationPolicy.java`
- [X] T086 [P] [US6] Create `SHARE/delivery/DeliverySecrets.java`: encrypt and decrypt with a dedicated `CryptoConfidentialKey` and random IV (R23), and mask webhook URLs as in `contracts/management-http.md` under Lists
- [X] T087 [P] [US6] Create `SHARE/delivery/MessageFormat.java` with one implementation each for Slack, Teams, Mattermost and Google Chat, a sample card without a working link, and escaping as in R22
- [X] T088 [P] [US6] Create `SHARE/delivery/ShareMailSender.java` (public) and `SHARE/delivery/MailerPluginSender.java` (R15)
- [X] T089 [US6] Create `SHARE/delivery/WebhookClient.java` with the redirect, time and size limits in R22 (depends on T085)
- [X] T090 [US6] Create `SHARE/delivery/RecentDestinationsProperty.java` implementing the `data-model.md` RecentDestinationsProperty record (`RecentDestinationsProperty` type and encrypted URL pairs) (depends on T086)
- [X] T091 [US6] Create `SHARE/model/Delivery.java` implementing `Delivery.type`, `Delivery.recipient`, `Delivery.sendWhen`, `Delivery.encryptedLinkUrl`, `Delivery.attempts`, `Delivery.nextAttemptAt` and `Delivery.lastError`, and add `ShareLink.deliveries` to `SHARE/model/ShareLink.java`, all as defined in `data-model.md` (depends on T086)
- [X] T092 [US6] Create `SHARE/delivery/DeliveryScheduler.java`: the state diagram and checks in `data-model.md` under Delivery, rescheduling on startup, `onFinalized`, and the hourly limit per sharer (R24). Fire `onDelivery` (depends on T087, T088, T089, T091)
- [X] T093 [US6] Accept `delivery` in `create` and `duplicate` in `SHARE/ShareLinkService.java`, and add `@RequirePOST` `testDelivery` to `SHARE/ui/RunShareAction.java`, following `contracts/management-http.md` (depends on T090, T092)
- [X] T094 [US6] Add delivery fields, recent destinations, **Send test** and **Send when finished** to `VIEWS/ui/RunShareAction/dialog.jelly` and `src/main/js/pages/share/dialog.js`; show delivery status in `SHARE/ui/LinkRow.java` and its view; cover the service response shown as plain text in `src/test/js/share-dialog.test.js` (depends on T093)

**Checkpoint**: Links can be delivered and failures are visible

---

## Phase 9: User Story 7 - Automate sharing and polling (Priority: P3)

**Goal**: Automation creates links by REST or CLI and polls the result as JSON.

**Independent Test**: Create equivalent links through the dialog, REST and CLI and compare them; poll JSON for links with different sections.

`POST create` and `api/json` already exist from US1. This story adds the CLI and checks that all routes agree.

### Tests for User Story 7

- [X] T095 [P] [US7] Functional tests in `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java`: output is only the URL, permalinks, defaults equal to REST, every exit code in `contracts/cli-and-extensions.md`
- [X] T096 [P] [US7] Functional tests in `FUNC/HolderJsonTest.java`: for every section combination, JSON matches the contract and holds only what the page shows; `tree`, `depth` and `xpath` change nothing; polling does not count as a view

### Implementation for User Story 7

- [X] T097 [US7] Create `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`, which calls `ShareLinkService.create`, and add its description to `core/src/main/resources/hudson/cli/Messages.properties`

**Checkpoint**: All stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Translations, statistics, documentation and whole-feature checks

- [X] T098 [P] Create `SHARE/telemetry/ShareLinksTelemetry.java` with only the totals in FR-053, counted in memory (decision 5), and check in `FUNC/ShareLinksTelemetryTest.java` that no reference, label, job, person or destination is included (R28)
- [X] T099 [P] Translate `VIEWS/holder/Messages.properties` and the holder views' `.properties` files into the languages in R27, and add `UNIT/holder/HolderTranslationsTest.java` to check that every language has every key
- [X] T100 [P] Add functional tests in `FUNC/ShareLinkAuditTest.java`: each listener event has the contract's fields and no URL, a failing listener blocks nothing, and log lines cannot be forged through a label (FR-052)
- [X] T101 Extend `FUNC/HolderPagesTest.java`, `FUNC/LinkStopsWorkingTest.java` and `FUNC/ShareLinkLeakTest.java` to the addresses and sections added by US3 to US6 (SC-002, SC-003)
- [X] T102 Run the automated checks in `specs/001-shared-build-links/quickstart.md` and fix failures
- [X] T103 Run scenarios 1–13 in `specs/001-shared-build-links/quickstart.md` against a running controller and fix failures
- [X] T104 Measure SC-007 on a running controller as described under Manual checks in `specs/001-shared-build-links/quickstart.md`, add the figures and machine details to that file, and tune `SHARE/holder/BuildContentCache.java` if a target is missed

---

## Left for release

These need people, outside services or a release decision, so they are not tasks:

- The remaining manual checks in [quickstart.md](quickstart.md): Pipeline, real chat services, screen reader.
- The items in the plan's "To confirm at design review", especially the Teams hosts and the eight languages.
- Changing the default of `jenkins.share.ShareLinks.enabled` to `true` in the general release.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┐
                            ├→ US3 ─┤
                            ├→ US4 ─┼→ Polish
                            ├→ US5 ─┤
                            ├→ US6 ─┤
                            └→ US7 ─┘
```

- **US1** needs only Foundational. All other stories extend its holder pages, dialog or endpoints.
- **US2** must ship with US1.
- **US3 to US7** do not depend on each other. T063 and T094 also change the list row from T050, and T085 the settings page from T054, so those
  three need US2.
- **T067 and T068** need only Foundational and are best done early.

### Within Each User Story

- Write tests first and see them fail. Java tests must compile, so create the empty types they name in the same change.
- Models, then services, then routes and views, then the dialog.

### Files changed by several stories

Do not edit these in two stories at once: `model/ShareLink.java`, `model/Section.java`, `ShareLinkService.java`, `holder/HolderRouter.java`,
`holder/FrontPageView.java` and its view, `holder/CauseRenderer.java`, `ui/RunShareAction.java`, `dialog.jelly`, `dialog.js`, `holder.js`.

---

## Parallel Examples

```text
Foundational: T004, T005, T006 together; then T010 and T013 beside T007–T009
US1: T019–T027 together; then T028–T033 together; T040 and T041 beside T034–T038
US2: T045–T047 together; then T052, T053, T054 together after T048–T050
US3: T055 and T056 together; then T057 and T058
US4: T064–T066 together; then T067, T068, T069
US5: T076 and T077 together
US6: T082–T084 together; then T085–T088
US7: T095 and T096 together
Polish: T098, T099, T100 together
```

---

## Implementation Strategy

### MVP

1. Complete Setup, Foundational and US1, then check US1 on its own. This is the MVP for internal demonstration.
2. Add US2 before anyone outside the team uses it. US1 and US2 together are the smallest version to preview.

### Incremental Delivery

Then add US3, US4 and US5 in the order partners need them, followed by US6 and US7. Everything stays behind the master switch. Run each
story's independent test at its checkpoint before starting the next.
