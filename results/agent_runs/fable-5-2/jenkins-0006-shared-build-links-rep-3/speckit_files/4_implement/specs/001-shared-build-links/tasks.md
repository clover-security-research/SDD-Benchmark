---

description: "Task list for implementing Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but plan.md's gate "Automated tests accompany the change" and research R19 require unit tests in `core`, integration tests in `test` (one class per user story plus `HolderRouteConfinementTest`) and vitest specs. Test tasks therefore sit at the end of each phase, after the code they exercise, so that every checkpoint compiles and is green.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in each description

## Path Conventions

Existing multi-module Maven project with a webpack front end at the repository root (plan.md → Project Structure):

- Java: `core/src/main/java/jenkins/sharing/` (sub-packages `holder/`, `delivery/`, `ui/`)
- Jelly views, `.properties`, help files: `core/src/main/resources/jenkins/sharing/…/<ClassName>/`
- Unit tests: `core/src/test/java/jenkins/sharing/`; integration tests: `test/src/test/java/jenkins/sharing/`
- Front end: `src/main/js/pages/share/`, `src/main/scss/`
- Field rules are defined once in [data-model.md](./data-model.md); tasks cite them as `data-model.md` → `Entity.field` instead of repeating them
- "R*n*" refers to a decision in [research.md](./research.md); "FR-*nnn*" / "SC-*nnn*" to [spec.md](./spec.md)

Rules for all Java tasks (plan.md → Constitution Check): new public API is limited to [contracts/extension-points.md](./contracts/extension-points.md) and marked `@since TODO`; every other new class is `@Restricted(NoExternalUse.class)`; all user-visible text comes from `Messages.properties` or per-view `.properties`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package, resource-bundle and front-end scaffolding that later tasks fill in

- [X] T001 Create the package skeleton with `package-info.java` in `core/src/main/java/jenkins/sharing/`, `core/src/main/java/jenkins/sharing/holder/`, `core/src/main/java/jenkins/sharing/delivery/` and `core/src/main/java/jenkins/sharing/ui/`, and the resource bundle `core/src/main/resources/jenkins/sharing/Messages.properties`
- [X] T002 [P] Add webpack entries `pages/share/dialog`, `pages/share/manage` and `share-holder` (holder script plus stylesheet, emitted as `holder.js` / `holder.css`) to `webpack.config.js`, with stub sources `src/main/js/pages/share/dialog.js`, `src/main/js/pages/share/manage.js`, `src/main/js/pages/share/holder.js`, `src/main/scss/share-holder.scss`, and `src/main/scss/pages/_share.scss` registered in `src/main/scss/pages/_index.scss`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Availability switch, settings, link record and store, permission, policy and event types that every story uses (plan.md → Design overview, stage 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create `core/src/main/java/jenkins/sharing/SharedBuildLinks.java`: start-up switch `jenkins.sharing.SharedBuildLinks.AVAILABLE` read through `SystemProperties` into a non-final static field (tests flip it), `isAvailable()`, `isEnabled()` (available and configuration enabled), and the `jenkins.sharing` logger (R16, contracts/extension-points.md → System properties)
- [X] T004 [P] Create enum `core/src/main/java/jenkins/sharing/Section.java` per data-model.md → Section: required sharer permission per section (R6), `appliesTo(Run)`, `availableOnRelatedPages()`, and the lower-case external names used by contracts/management-http.md and contracts/cli.md
- [X] T005 [P] Create `core/src/main/java/jenkins/sharing/LinkId.java`: generate the 43-character id, compute the hash stored as data-model.md → `SharedLink.idHash`, generate data-model.md → `SharedLink.reference`, and validate the id's shape for routing (R5)
- [X] T006 Add `Run.SHARE` to `core/src/main/java/hudson/model/Run.java` (group `Run`, scope `RUN`, implied by `Item.CONFIGURE`, enabled only when `SharedBuildLinks.isAvailable()`), with its title and description in `core/src/main/resources/hudson/model/Messages.properties` (R6, contracts/extension-points.md → Permission)
- [X] T007 Create `core/src/main/java/jenkins/sharing/SharedBuildLinksConfiguration.java` (`GlobalConfiguration`, no form of its own) with data-model.md → `SharedBuildLinksConfiguration.enabled`, `SharedBuildLinksConfiguration.maxLifetimeDays`, `SharedBuildLinksConfiguration.availableSections` and `SharedBuildLinksConfiguration.restrictToSharePermission`; the `enabled` default is decided once from `Jenkins#getInstallState` (R16)
- [X] T008 Create `core/src/main/java/jenkins/sharing/SharedLink.java` with the fields data-model.md → `SharedLink.idHash`, `SharedLink.reference`, `SharedLink.jobFullName`, `SharedLink.buildNumber`, `SharedLink.buildTimestamp`, `SharedLink.label`, `SharedLink.sections`, `SharedLink.sharerId`, `SharedLink.sharerDisplayName`, `SharedLink.createdAt`, `SharedLink.expiresAt`, `SharedLink.revokedBy` and `SharedLink.revokedAt`; a per-link lock; the derived state LIVE / SUSPENDED / EXPIRED / REVOKED from data-model.md → SharedLink → State (never stored); an immutable snapshot for readers; and `clampExpiry(now, maxLifetimeDays)`
- [X] T009 [P] Create `core/src/main/java/jenkins/sharing/SharingPolicy.java` persisting data-model.md → `SharingPolicy.disabledItems` in `jenkins.sharing.SharingPolicy.xml`, with `isAllowed(Job)` walking the enclosing items, `setAllowed(Item, boolean)`, and an `ItemListener` that keeps names current on rename, move and delete (R7)
- [X] T010 Create `core/src/main/java/jenkins/sharing/SharedLinkStore.java`: one `XmlFile` per link at `shared-build-links/<reference>.xml`, load at start-up, indexes by id hash, by reference and by job full name, save-before-visible mutation under the link's lock, `ItemListener.onLocationChanged` re-keying, deletion on `ItemListener.onDeleted` and `RunListener.onDeleted`, purge on a data-model.md → `SharedLink.buildTimestamp` mismatch, `clampAll(maxLifetimeDays)`, and a daily `AsyncPeriodicWork` removing EXPIRED and REVOKED records 30 days after expiry (R5, FR-042)
- [X] T011 [P] Create the audit extension point `core/src/main/java/jenkins/sharing/SharedLinkListener.java` and `core/src/main/java/jenkins/sharing/SharedLinkEvent.java` exactly as in contracts/extension-points.md (no accessor for the id, address or any destination), with a `fire…` helper that logs each event at `INFO` on the `jenkins.sharing` logger and isolates listener exceptions (R18, FR-047)
- [X] T012 Create `core/src/main/java/jenkins/sharing/SharePermissions.java`: `requireRealUser` (refuses `anonymous` and `SYSTEM`), `canCreate(Run, Authentication)` (feature enabled, `SharingPolicy` allows the job, `Item.READ`, plus `Run.SHARE` when data-model.md → `SharedBuildLinksConfiguration.restrictToSharePermission` is on), per-section grant check with a reason message (available, applicable, permitted), `canRevoke(SharedLink, Authentication)` (sharer always, `Item.CONFIGURE`, `Jenkins.ADMINISTER`), and `validate(Request, Run, Authentication)` over a nested `Request` value type (label, sections, days or expiry date) that enforces data-model.md → `SharedLink.label`, `SharedLink.sections` and `SharedLink.expiresAt` and returns a field-error list (R6, FR-002, FR-003, FR-045)
- [X] T013 [P] Unit tests in `core/src/test/java/jenkins/sharing/LinkIdTest.java`: id length and alphabet, uniqueness, hash stability, reference independent of the id, shape validation rejects anything else
- [X] T014 [P] Unit tests in `core/src/test/java/jenkins/sharing/SharedLinkTest.java`: derived states, revocation never cleared, expiry clamping when the maximum is lowered, expiry never past the maximum
- [X] T015 Create the integration-test helper `test/src/test/java/jenkins/sharing/SharingTestSupport.java`: turns the availability switch and the feature on, installs `MockAuthorizationStrategy` with **no anonymous access** and users `alice` (Job/Read, Job/Build), `bob` (Job/Read), `owner` (Job/Configure), `admin`, creates a link directly through the store, and returns a session-less `WebClient` for the holder (R19, quickstart.md → Run a controller by hand)
- [X] T016 [P] Integration tests in `test/src/test/java/jenkins/sharing/SharedLinkStoreTest.java`: records survive a restart, the stored XML contains no id, links follow job rename and move, are deleted with their build or job, are not inherited by a re-created job of the same name, and old terminal records are purged
- [X] T017 [P] Integration tests in `test/src/test/java/jenkins/sharing/SharePermissionsTest.java`: anonymous refused even with anonymous Job/Read, `SYSTEM` refused, default versus restricted Run/Share, per-section rules (Artifacts with and without the artifacts permission enabled, Re-run needs Job/Build), lifetime over the maximum refused, `SharingPolicy` on a job and on a `MockFolder`, no `Run.SHARE` permission when the switch is off

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Share a build and have an outsider view it (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates a link from the build page, the remote interface or the CLI; a holder with no session opens it and sees the Summary and Console, as a page and as `api/json`, and can reach nothing else.

**Independent Test**: On a controller with no anonymous access, create a link with Console on, open it in a browser with no session, and confirm that the Summary and console are shown and that no other page on the controller is reachable (quickstart.md scenarios 1–5).

### Implementation for User Story 1

- [X] T018 [US1] Create `core/src/main/java/jenkins/sharing/SharedLinkService.java` with `create(Request, Run)`: `SharePermissions.validate` for the current user, id and reference from `LinkId`, record saved through `SharedLinkStore`, `onCreated` event, and a result holding the reference, expiry and the address `<resource root URL or root URL>share/<id>/` — the only place the id leaves the service (R3, R5, FR-004, FR-007)
- [X] T019 [US1] Create `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java` with its nested `TransientActionFactory<Run>`: URL name `share`, sidebar and "⋯" menu entry shown only when `SharePermissions.canCreate`, and the web methods `GET share/`, `GET share/dialog`, `POST share/create` and `GET share/api/json` from contracts/management-http.md → Build (fields `label`, `sections`, `days`, `expires`; responses 200/400/403; 404 when the feature is unavailable or disabled) (R17, FR-001, FR-005)
- [X] T020 [P] [US1] Create the build-side views `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/index.jelly` (list of the build's live links: label, sections, sharer, expiry, views; never an address), `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/dialog.jelly` (label, sections each with enabled/disabled state and one-line reason, lifetime choices 1/7/14/30 days or a custom date capped by the maximum) and their `.properties` files
- [X] T021 [P] [US1] Implement `src/main/js/pages/share/dialog.js` and `src/main/scss/pages/_share.scss`: open the dialog with the existing `dialogs` component, submit `share/create` with the crumb, show field errors, and show the returned address once with a Copy button (FR-004, SC-001)
- [X] T022 [P] [US1] Create `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` (registered only when the feature is available) with `JOB`, `BUILD`, `--label`, `--sections`, `--days` / `--expires`, the output and the exit codes of contracts/cli.md, calling `SharedLinkService.create`; add its description to `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T023 [US1] Create `core/src/main/java/jenkins/sharing/holder/LinkAccess.java`: `resolve(id, route)` performing checks 1–5 of contracts/holder-http.md → Order of checks, returning an immutable result (link snapshot, resolved build, route) or throwing the fixed 404 / 410 response; this is the only place in the holder package that looks up links and builds (R2, FR-009, FR-010)
- [X] T024 [US1] Create `core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java` (`UnprotectedRootAction`, URL name `share`): a single `doDynamic` with the closed route table of contracts/holder-http.md → Routes for the page, `api/json`, `console`, `console/progressive`, `consoleText` and `assets/holder.css` / `assets/holder.js` (fixed allow-list); `HEAD` wherever `GET` is allowed; redirect to add the trailing slash; the header set of contracts/holder-http.md → Headers on every link response; one fixed 404 body and one 410 body; no session or cookie; never returns a model object to Stapler (R2, R3, FR-015)
- [X] T025 [US1] Admit paths starting with `/share/` on the resource address in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`, and in `core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java` redirect a `GET` for a link on the main address to the resource address when one is configured (other methods 404) (R3)
- [X] T026 [P] [US1] Create the bare holder layout `core/src/main/resources/lib/layout/share-page.jelly`: Jenkins styling through `share/assets/holder.css`, `robots` meta tag, no header, sidebar, breadcrumbs, search, command palette or page decorators (R4, FR-008)
- [X] T027 [P] [US1] Create `core/src/main/java/jenkins/sharing/holder/HolderMarkupFilter.java`: the streaming allow-list filter of R8 (text re-escaped, permitted tags keep only `class` and `style`, `a` kept only for absolute `http(s)` targets outside the root and resource URLs, everything else dropped) (FR-013, FR-016)
- [X] T028 [US1] Create `core/src/main/java/jenkins/sharing/holder/SummaryModel.java`: plain data for the Summary read inside an `ACL.as2(ACL.SYSTEM2)` block from a `LinkAccess` only — job display name, build display name and number, building, result, start time, duration, description through the configured markup formatter then `HolderMarkupFilter`, and cause lines built per R9 with the link's own job as the only nameable scope (FR-008, FR-014)
- [X] T029 [US1] Create `core/src/main/java/jenkins/sharing/holder/ConsoleHandler.java`: full annotated console page, `console/progressive?start=<n>` with `X-Text-Size` / `X-More-Data`, and `consoleText` as a `text/plain` attachment, all written through `HolderMarkupFilter` where HTML (R8, FR-011, FR-013)
- [X] T030 [US1] Create `core/src/main/java/jenkins/sharing/holder/HolderJson.java` producing the fixed document of contracts/holder-http.md → `api/json` document with `label`, `expiresAt`, `build` and `console` (key absent when the link lacks the section), ignoring every query parameter (FR-012)
- [X] T031 [US1] Create the holder views `index.jelly`, `console.jelly`, `gone.jelly`, `notFound.jelly` and their `.properties` in `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/`, using `share-page.jelly`, titled with the label as text, rendering only `SummaryModel` and handler data, with no link to any controller page
- [X] T032 [P] [US1] Implement `src/main/js/pages/share/holder.js` and `src/main/scss/share-holder.scss`: poll `console/progressive` every 5 seconds from the last offset, append the fragment, stop when `X-More-Data` is absent; export the offset/stop helpers for unit testing (FR-011)
- [X] T033 [US1] Add data-model.md → `SharedLink.views` to `core/src/main/java/jenkins/sharing/SharedLink.java`, count one view per `GET` of the link page in `core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java` (never for `HEAD`, logged at `FINE`), and flush counts once a minute and at shutdown from `core/src/main/java/jenkins/sharing/SharedLinkStore.java` (R11, FR-047)

### Tests for User Story 1

- [X] T034 [P] [US1] Unit tests in `core/src/test/java/jenkins/sharing/holder/HolderMarkupFilterTest.java`: scripts, forms, images and event attributes dropped; controller-internal and relative links become text; external links keep `rel`; malformed and nested markup never yields a tag the filter did not build
- [X] T035 [P] [US1] Integration tests in `test/src/test/java/jenkins/sharing/ShareAndViewTest.java` covering spec.md User Story 1 acceptance scenarios 1–6: address returned once and absent from the list and its JSON, Summary and console without login prompt or navigation, Console absent from page, routes and JSON when not on the link, progressive console on a running build, anonymous create refused, non-permitted section refused on the dialog and REST routes, response headers, resource-address issue and redirect
- [X] T036 [P] [US1] Integration tests in `test/src/test/java/jenkins/sharing/HolderRouteConfinementTest.java` (SC-003, scenario 7): for a valid link request every other address pattern (Stapler getters and `doXxx` of `Run` and `Job`, `api/xml`, `api/json?tree=…&depth=…`, path traversal, `../../job/…`, unknown routes, wrong methods) and assert the identical 404 body and headers, and that an unknown id and a known id with a disallowed route are indistinguishable
- [X] T037 [P] [US1] Integration tests in `test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java`: success prints exactly the address; exit codes 2, 3, 5 and 6 of contracts/cli.md; anonymous invocation refused; a section the caller may not grant refused
- [X] T038 [P] [US1] vitest spec `src/main/js/pages/share/holder.spec.js` for the console polling helpers (offset tracking, stop condition)

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Links expire and can be stopped immediately (Priority: P1)

**Goal**: Revocation by sharer, job owner or administrator, the job/folder/controller switches and the maximum lifetime all stop a link on its very next request.

**Independent Test**: Create a link, open it successfully, revoke it, and confirm the next request for any of its pages (including `api/json`) returns the "no longer available" page (quickstart.md scenarios 6, 7, 11, 16).

### Implementation for User Story 2

- [X] T039 [US2] Add `revoke(reference)` and `revokeAll(references)` to `core/src/main/java/jenkins/sharing/SharedLinkService.java`: `SharePermissions.canRevoke`, set data-model.md → `SharedLink.revokedBy` and `SharedLink.revokedAt` under the link's lock, save before returning, fire `onRevoked`; irreversible (FR-041)
- [X] T040 [US2] Add `POST share/link/<reference>/revoke` to `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java` and a Revoke control per row in `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/index.jelly`, shown to those `SharePermissions.canRevoke` allows; available to administrators while the feature is disabled (contracts/management-http.md → Build)
- [X] T041 [P] [US2] Create `core/src/main/java/jenkins/sharing/ui/SharedLinksTab.java` (a `jenkins.model.Tab`, URL `shared-links`, with its nested `TransientActionFactory<Job>`, `Item.CONFIGURE`) with `POST setSharingAllowed` and `POST revoke`, and `core/src/main/resources/jenkins/sharing/ui/SharedLinksTab/index.jelly` plus `.properties` holding the "Allow sharing builds of this job" switch (contracts/management-http.md → Job, R7, FR-044)
- [X] T042 [P] [US2] Create `core/src/main/java/jenkins/sharing/ui/SharedLinksItemGroupAction.java` with its nested `TransientActionFactory` for any `AbstractItem` that is an `ItemGroup`: the same page and methods as the job tab, covering every job beneath the folder, with `core/src/main/resources/jenkins/sharing/ui/SharedLinksItemGroupAction/index.jelly` plus `.properties`
- [X] T043 [P] [US2] Create `core/src/main/java/jenkins/sharing/ui/SharedBuildLinksManagementLink.java` (URL `shared-build-links`, Security category, `Jenkins.ADMINISTER`, present only when the feature is available) with `POST configSubmit` saving data-model.md → `SharedBuildLinksConfiguration.enabled`, `SharedBuildLinksConfiguration.maxLifetimeDays` and `SharedBuildLinksConfiguration.restrictToSharePermission`, and `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/index.jelly` plus `.properties` with the settings form
- [X] T044 [US2] In `core/src/main/java/jenkins/sharing/SharedBuildLinksConfiguration.java`, make saving a lower maximum call `SharedLinkStore.clampAll` in the same operation, before the response is sent (data-model.md → `SharedLink.expiresAt`, FR-045)
- [X] T045 [US2] Verify and complete in `core/src/main/java/jenkins/sharing/holder/LinkAccess.java` that step 4 of contracts/holder-http.md reads revocation, expiry, `SharedBuildLinksConfiguration` enabled state and `SharingPolicy` live on every request (no cached decision), that the 410 response carries no label, job or build information, and that the Share entry and create endpoints in `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java` disappear when the feature or the job's sharing is off

### Tests for User Story 2

- [X] T046 [US2] Integration tests in `test/src/test/java/jenkins/sharing/ExpiryAndRevocationTest.java` covering spec.md User Story 2 acceptance scenarios 1–8: revoke by sharer, owner and administrator then 410 on page, console, `consoleText` and `api/json`; sharer can revoke after losing Job/Read; expiry by moving the clock; job and `MockFolder` switch off and on again; feature off hides Share and gives 410; 45 days against a 30-day maximum refused through dialog, REST and CLI; "Keep this build forever" build still gets an expiry; link survives sharer losing access and account deletion; unknown id is a plain 404; lowering the maximum clamps existing links; deleting the build gives 404

**Checkpoint**: User Stories 1 and 2 both work; a created link can always be stopped

---

## Phase 5: User Story 3 - Send artifacts with a download cap (Priority: P2)

**Goal**: Artifacts are downloadable through a link with resume support, and an optional limit is an effective cap under parallel, partial and interrupted requests.

**Independent Test**: Create a link with Artifacts on and a limit of 1, download a file with an interruption and a resume, confirm the full file arrives and one download is used, then confirm that no further artifact content can be obtained (quickstart.md scenarios 8, 9).

### Implementation for User Story 3

- [X] T047 [P] [US3] Create `core/src/main/java/jenkins/sharing/holder/ByteRanges.java`: parse a single `Range` header (`a-b`, `a-`, `-n`; multi-range means whole file), evaluate `If-Range` against a length+mtime validator, and coalesce, intersect and subtract range lists (R12)
- [X] T048 [P] [US3] Create `core/src/main/java/jenkins/sharing/holder/CountedDownload.java` with data-model.md → `CountedDownload.path`, `CountedDownload.length`, `CountedDownload.lastModified`, `CountedDownload.startedAt`, `CountedDownload.delivered`, `CountedDownload.reserved` (transient) and `CountedDownload.resendable`, keeping the invariant stated under data-model.md → CountedDownload
- [X] T049 [US3] Add data-model.md → `SharedLink.downloadLimit`, `SharedLink.downloadsUsed` and `SharedLink.countedDownloads` to `core/src/main/java/jenkins/sharing/SharedLink.java`, and accept `downloadLimit` in `SharePermissions.Request` validation in `core/src/main/java/jenkins/sharing/SharePermissions.java` (requires the Artifacts section; contracts/management-http.md → Create fields)
- [X] T050 [US3] Create `core/src/main/java/jenkins/sharing/holder/DownloadLedger.java` implementing rules 1–4 of R12 under the link's lock with the record saved before the first byte: attach-or-open as one step, reservation before streaming, release of unwritten bytes, one-time resend window from `jenkins.sharing.holder.DownloadLedger.resendWindowBytes`, 24-hour attach window, archive downloads not resumable (FR-025)
- [X] T051 [US3] Create `core/src/main/java/jenkins/sharing/holder/ArtifactDownloadHandler.java`: list archived artifacts as plain `ArtifactEntry` data; stream a file from `run.getArtifactManager().root()` only when the path equals an archived-artifact entry (no directory browsing, external redirect or symlink following); `200` / `206` / `416` with `Accept-Ranges`, attachment disposition with the original file name, `application/octet-stream` and `Content-Security-Policy: sandbox`; `artifacts.zip`; limited links go through `DownloadLedger`, unlimited links count requests starting at offset 0; downloads logged at `FINE` (R3, R12, FR-023, FR-016)
- [X] T052 [US3] Add the routes `artifact/<relative path>` and `artifacts.zip` (section ARTIFACTS, 403 "downloads have been used" response) to `core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java`, create `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/downloadsUsed.jelly`, and add the Artifacts section with its used-up state to `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/index.jelly` (FR-026, FR-027)
- [X] T053 [US3] Add `artifacts` and `downloads` to `core/src/main/java/jenkins/sharing/holder/HolderJson.java` per contracts/holder-http.md, without touching the ledger
- [X] T054 [US3] Add the download-limit choice (unlimited, 1, 3, 5, 10) and the cap's explanatory text to `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/dialog.jelly` and `src/main/js/pages/share/dialog.js`, the `downloadLimit` field to `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java`, `--download-limit` to `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`, and a "downloads used" column to `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/index.jelly`

### Tests for User Story 3

- [X] T055 [P] [US3] Unit tests in `core/src/test/java/jenkins/sharing/holder/ByteRangesTest.java`: header forms, unsatisfiable and malformed ranges, multi-range fallback, coalescing and subtraction
- [X] T056 [P] [US3] Unit tests in `core/src/test/java/jenkins/sharing/holder/DownloadLedgerTest.java` (SC-006): concurrent opens never exceed the limit; stop-before-last-byte loops, overlapping ranges and repeated partial requests never deliver a byte position twice beyond one resend of an interrupted tail; resend window of 0; file changed or 24 hours elapsed opens a new download; the 64-range bound closes the download
- [X] T057 [US3] Integration tests in `test/src/test/java/jenkins/sharing/DownloadLimitTest.java` covering spec.md User Story 3 acceptance scenarios 1–6: original file name and attachment headers, interrupted then resumed download costs one, limit 3 with 2 used and five parallel requests lets exactly one through, exhausted link shows the message while Console still works, page / `HEAD` / `api/json` requests use no download, archive uses one, a path that is not an archived artifact is 404

**Checkpoint**: Artifact hand-off works with an enforceable cap

---

## Phase 6: User Story 4 - Manage links (Priority: P2)

**Goal**: Oversight lists for build, job, folder and controller, bulk revoke, section switches, Extend and Share again.

**Independent Test**: Create links on two jobs as two users, then verify that each list shows the right links to the right people, that no list ever shows a link's address, and that revoke, bulk revoke, extend and share-again behave as specified.

### Implementation for User Story 4

- [X] T058 [US4] Add `extend(reference, days or expiry date)` and `shareAgain(reference, Request)` to `core/src/main/java/jenkins/sharing/SharedLinkService.java`: extend is for the link's sharer only, re-runs `SharePermissions.validate` for every section on the link and keeps data-model.md → `SharedLink.expiresAt` within the maximum counted from now, firing `onExtended`; share-again creates an independent link through `create` with sections and limits defaulting to the source link's (FR-006)
- [X] T059 [US4] Add `POST share/link/<reference>/extend` and `POST share/link/<reference>/shareAgain` to `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java`, with Extend and Share again controls in `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/index.jelly` and `src/main/js/pages/share/dialog.js` (contracts/management-http.md → Build)
- [X] T060 [US4] Complete the build's link list in `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java` and `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/index.jelly` to the content allowed by contracts/management-http.md → What lists and JSON may contain, for both the page and `share/api/json`
- [X] T061 [P] [US4] List every live link of the job (build, label, sections, sharer, expiry) with Revoke on each in `core/src/main/java/jenkins/sharing/ui/SharedLinksTab.java` and `core/src/main/resources/jenkins/sharing/ui/SharedLinksTab/index.jelly`
- [X] T062 [P] [US4] List every live link beneath the folder with Revoke on each in `core/src/main/java/jenkins/sharing/ui/SharedLinksItemGroupAction.java` and `core/src/main/resources/jenkins/sharing/ui/SharedLinksItemGroupAction/index.jelly`
- [X] T063 [US4] Add the controller-wide table to `core/src/main/java/jenkins/sharing/ui/SharedBuildLinksManagementLink.java` and `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/index.jelly`: query filters `job`, `sharer`, `expiresBefore`, `state`, revocation (who, when) for terminal records, and `POST revoke` with repeatable `reference` for bulk revoke (contracts/management-http.md → Controller, FR-040)
- [X] T064 [P] [US4] Implement `src/main/js/pages/share/manage.js`: filter form handling and bulk revoke of the selected rows using the existing row-selection component
- [X] T065 [US4] Add the per-section switches for data-model.md → `SharedBuildLinksConfiguration.availableSections` to the settings form in `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/index.jelly` and to `configSubmit` in `core/src/main/java/jenkins/sharing/ui/SharedBuildLinksManagementLink.java` (dialog greying and per-request enforcement already come from `SharePermissions` and `LinkAccess`) (FR-043, FR-045)

### Tests for User Story 4

- [X] T066 [US4] Integration tests in `test/src/test/java/jenkins/sharing/ManageLinksTest.java` covering spec.md User Story 4 acceptance scenarios 1–7: build list content and visibility with no address, id or hash in any page or JSON; job tab and folder page need Job/Configure and revoke works; administrator filters and bulk revoke; extend capped at the maximum, refused for a non-sharer and for a section the sharer can no longer grant; share-again gives a new address, expiry and zero counts and is validated for the caller; a section switched off cannot be selected and stops on existing links at the next request

**Checkpoint**: Sharing can be overseen by job owners and administrators

---

## Phase 7: User Story 5 - Follow related builds (Priority: P2)

**Goal**: A link with Related builds lists upstream and downstream builds inside its related scope and serves their pages under the link, and nothing outside that scope.

**Independent Test**: Share a build that has one upstream and one downstream build plus an unrelated build in another job; verify that the related builds open under the link and that the unrelated build's address under the link returns the same not-found as a build that does not exist (quickstart.md scenarios 10, 11).

### Implementation for User Story 5

- [X] T067 [US5] Add data-model.md → `SharedLink.relatedScope` and `SharedLink.relatedScopeState` to `core/src/main/java/jenkins/sharing/SharedLink.java`, and make `core/src/main/java/jenkins/sharing/SharedLinkStore.java` rename and remove scope entries when jobs are renamed, moved or deleted
- [X] T068 [US5] Create `core/src/main/java/jenkins/sharing/holder/RelatedScopeCalculator.java`: background calculation on `jenkins.util.Timer` under the sharer's captured `Authentication`, with the walk and the bounds of R10 → Scope, storing only jobs the sharer can read and switching the state from `PENDING` to `READY`; trigger it from `create` and `extend` in `core/src/main/java/jenkins/sharing/SharedLinkService.java` when the link has the Related section (FR-021)
- [X] T069 [US5] Create `core/src/main/java/jenkins/sharing/holder/RelatedBuildResolver.java`: listing per R10 → Listing (each build once, 100 per direction, truncated flag, plain `RelatedEntry` data) and the bounded reachability check of R10 → Serving, both limited to jobs in scope for which `SharingPolicy` currently allows sharing (FR-018, FR-020)
- [X] T070 [US5] Add the routes `related/<job full name>/<number>/`, `…/api/json`, `…/console`, `…/console/progressive` and `…/consoleText` to `core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java`, with the reachability check as the route-specific step 6 in `core/src/main/java/jenkins/sharing/holder/LinkAccess.java` so that every failure returns the identical 404; job full names containing `/` must parse (FR-019, FR-022)
- [X] T071 [US5] Extend `core/src/main/java/jenkins/sharing/holder/SummaryModel.java` so upstream causes name (and link to the related page of) a build only when its related page would be served, and are generic otherwise (R9, FR-014)
- [X] T072 [US5] Create `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/related.jelly` (Summary, Console if on the link, its own related list; never artifacts, download controls or Run again), add the related list with its truncation note to `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/index.jelly`, and make `core/src/main/java/jenkins/sharing/holder/ConsoleHandler.java` serve a related build resolved by `LinkAccess`
- [X] T073 [US5] Add `related` to the link document and the reduced related-build document (without `artifacts`, `downloads`, `rerun`, `runs`) to `core/src/main/java/jenkins/sharing/holder/HolderJson.java`

### Tests for User Story 5

- [X] T074 [US5] Integration tests in `test/src/test/java/jenkins/sharing/RelatedBuildsTest.java` covering spec.md User Story 5 acceptance scenarios 1–7: upstream chain and downstream builds listed; a downstream build started after creation appears; related page content and absence of artifact and rerun routes; unrelated job, out-of-scope job, unknown job and unknown number give byte-identical 404 responses; link without Related gives 404; job or folder with sharing off is unlisted and 404; out-of-scope cause is generic; a job the sharer could not read is never in scope; scope is empty while `PENDING`; cycles and the 100-entry cap; scope follows a rename

**Checkpoint**: The audit use case works without widening access beyond the sharer's own

---

## Phase 8: User Story 6 - Let a holder run the build again (Priority: P3)

**Goal**: A holder can queue a new build of the shared job through an explicit confirmed submission, changing only the parameters the sharer allowed, within run limits.

**Independent Test**: Share a parameterised build with Re-run on and one changeable choice parameter; as a holder, run again with another choice and verify the new build's parameters and cause text, and that out-of-list values, non-changeable parameters and over-limit requests are refused (quickstart.md scenario 12).

### Implementation for User Story 6

- [X] T075 [P] [US6] Create `core/src/main/java/jenkins/sharing/SharedLinkCause.java` per data-model.md → SharedLinkCause and contracts/extension-points.md → Other public types, with the short description in `core/src/main/resources/jenkins/sharing/Messages.properties` (FR-032)
- [X] T076 [US6] Add data-model.md → `SharedLink.changeableParameters`, `SharedLink.parameterSignature`, `SharedLink.runsUsed` and `SharedLink.startedRuns` to `core/src/main/java/jenkins/sharing/SharedLink.java`, with a nested `StartedRun` type holding data-model.md → `StartedRun.queueId`, `StartedRun.buildNumber` and `StartedRun.finished`
- [X] T077 [US6] Add data-model.md → `SharedBuildLinksConfiguration.maxRunsPerLink` to `core/src/main/java/jenkins/sharing/SharedBuildLinksConfiguration.java` and to the settings form in `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/index.jelly` and `core/src/main/java/jenkins/sharing/ui/SharedBuildLinksManagementLink.java`
- [X] T078 [US6] Validate `changeableParameters` in `core/src/main/java/jenkins/sharing/SharePermissions.java` (requires the Re-run section; each name must satisfy data-model.md → `SharedLink.changeableParameters`) and record the parameter signature at creation in `core/src/main/java/jenkins/sharing/SharedLinkService.java` (FR-029)
- [X] T079 [US6] Create `core/src/main/java/jenkins/sharing/holder/RerunHandler.java` per R13: `GET` builds the confirmation form data (changeable parameters only, sensitive values never included, time-bound confirmation value from an `HMACConfidentialKey`); `POST` verifies the confirmation, refuses on signature mismatch, disabled or non-buildable job, runs used up or a run in progress, validates submitted values through the job's current definitions, ignores all other parameters, and under the link's lock increments `runsUsed`, records the `StartedRun` and schedules the build as `SYSTEM` with `SharedLinkCause`; status codes per contracts/holder-http.md → Routes; runs logged at `FINE` (FR-028 to FR-031)
- [X] T080 [P] [US6] Create `core/src/main/java/jenkins/sharing/holder/RerunCrumbExclusion.java`: a `CrumbExclusion` matching exactly `POST /share/<43-character id>/rerun` and nothing else (FR-031)
- [X] T081 [US6] Add `QueueListener` and `RunListener` hooks in `core/src/main/java/jenkins/sharing/holder/RerunHandler.java` that match builds through the cause's reference, set the build number on the `StartedRun`, and mark it finished on cancel or completion (R13)
- [X] T082 [US6] Add the `GET rerun` and `POST rerun` routes to `core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java`, create `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/rerun.jelly` (confirmation form, values as text), and add the Run again button and the list of runs started through the link (number and result only) to `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/index.jelly`
- [X] T083 [US6] Add `rerun` and `runs` to `core/src/main/java/jenkins/sharing/holder/HolderJson.java`, and refresh the run status from `api/json` while a run is in progress in `src/main/js/pages/share/holder.js` (FR-033)
- [X] T084 [US6] Add the changeable-parameter picker (text and choice parameters only, shown when Re-run is selected) to `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/dialog.jelly` and `src/main/js/pages/share/dialog.js`, the `changeableParameters` field to `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java`, and `--changeable-param` to `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`

### Tests for User Story 6

- [X] T085 [US6] Integration tests in `test/src/test/java/jenkins/sharing/RerunTest.java` covering spec.md User Story 6 acceptance scenarios 1–9: Re-run not grantable without Job/Build; confirmed submission queues one build with the shared values and the exact cause text; choice outside the current list and invalid text are 400; value for a non-changeable parameter ignored; password, credentials-style and file parameters absent from form and JSON; second submission while one is queued or running is 409; run limit is 403; disabled job and redefined parameters are 409 with nothing queued; `GET` of every link route queues nothing; missing, forged and expired confirmation values are 400; the crumb exclusion matches only the rerun path and crumb protection elsewhere is unchanged; label and submitted values render as text

**Checkpoint**: Run again works within its limits

---

## Phase 9: User Story 7 - Deliver the link by email or chat (Priority: P3)

**Goal**: The sharer can send the link by email or to an allowed chat webhook, test a webhook, and delay delivery until a running build finishes.

**Independent Test**: With a test chat endpoint on an allowed host, create a link with chat delivery and verify the message content; then verify that a webhook address on a host that is not an allowed chat destination is refused without the controller contacting it (quickstart.md scenarios 13, 14).

### Implementation for User Story 7

- [X] T086 [P] [US7] Create `core/src/main/java/jenkins/sharing/delivery/DeliveryRecord.java` with data-model.md → `DeliveryRecord.type`, `DeliveryRecord.destination`, `DeliveryRecord.whenFinished`, `DeliveryRecord.status`, `DeliveryRecord.pendingAddress` and `DeliveryRecord.failureSummary`, including the masked form of the destination for viewers who did not enter it
- [X] T087 [US7] Add data-model.md → `SharedLink.deliveries` to `core/src/main/java/jenkins/sharing/SharedLink.java` (with the per-link email limit stated under data-model.md → DeliveryRecord), and data-model.md → `SharedBuildLinksConfiguration.additionalChatHosts`, `SharedBuildLinksConfiguration.emailDeliveryEnabled` and `SharedBuildLinksConfiguration.chatDeliveryEnabled` to `core/src/main/java/jenkins/sharing/SharedBuildLinksConfiguration.java`, with their settings fields in `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/index.jelly` and `core/src/main/java/jenkins/sharing/ui/SharedBuildLinksManagementLink.java`
- [X] T088 [P] [US7] Create `core/src/main/java/jenkins/sharing/delivery/ChatDestinationPolicy.java`: `check(URI)` per R14 → Chat (https only, no user-info, default port unless an added host names one, no IP literal, built-in hosts or administrator-added exact hosts); confirm the built-in Microsoft Teams host patterns against current vendor documentation before finalising (plan.md → Points for maintainer review, item 6) (FR-035)
- [X] T089 [P] [US7] Create `core/src/main/java/jenkins/sharing/delivery/SharedLinkMessage.java` (subject and plain-text body from a fixed, translatable template: label as escaped text, build, result, link) and the extension point `core/src/main/java/jenkins/sharing/delivery/SharedLinkMailSender.java` as declared in contracts/extension-points.md (FR-034)
- [X] T090 [US7] Create `core/src/main/java/jenkins/sharing/delivery/ChatWebhookSender.java`: JSON post through `ProxyConfiguration.newHttpClientBuilder()` with automatic redirects off, 30-second connect and request timeouts, `ChatDestinationPolicy.check` before the first connection and before each of at most 3 manually followed redirects, payload shape chosen by host, response body read only up to the first 1,000 characters (R14, FR-035)
- [X] T091 [P] [US7] Create `core/src/main/java/jenkins/sharing/delivery/RecentChatDestinationsProperty.java` per data-model.md → RecentChatDestinationsProperty (a `UserProperty` with no configuration UI and no export) (FR-037)
- [X] T092 [US7] Create `core/src/main/java/jenkins/sharing/delivery/DeliveryService.java`: immediate delivery after creation; "when finished" delivery from `RunListener.onCompleted` for any result, set to `SKIPPED` when the link is no longer LIVE, erasing data-model.md → `DeliveryRecord.pendingAddress` once sent or abandoned; in-memory retries after 1, 5 and 15 minutes on `jenkins.util.Timer`; final failure stored in data-model.md → `DeliveryRecord.failureSummary`; `onDelivered` event and `INFO` log without any destination; pending retries become `FAILED` at start-up (R14, FR-038, FR-047)
- [X] T093 [US7] Accept `emails`, `webhook` and `sendWhenFinished` in `core/src/main/java/jenkins/sharing/SharePermissions.java` validation (availability of each delivery type, email count, `ChatDestinationPolicy`, build running) and hand the created link's address to `DeliveryService` from `core/src/main/java/jenkins/sharing/SharedLinkService.java`, so that a request failing any rule creates nothing and contacts nothing; record the webhook in the caller's `RecentChatDestinationsProperty`
- [X] T094 [US7] Add `POST share/testDelivery` (create permission, per-user in-memory limiter of 10 per minute, 200 / 400 / 429 per contracts/management-http.md → Build) and the `emails`, `webhook`, `sendWhenFinished` create fields to `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java`, and offer the caller's own recent webhooks in the dialog data (FR-036, FR-037)
- [X] T095 [US7] Add the delivery part of the dialog to `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/dialog.jelly` and `src/main/js/pages/share/dialog.js`: email addresses, webhook with recent choices, Send test showing status and body as text, Send when finished only for a running build, each option present only when available
- [X] T096 [US7] Show delivery type, status and final failure, and the destination under the visibility rules of data-model.md → `DeliveryRecord.destination`, in `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/index.jelly`, `core/src/main/resources/jenkins/sharing/ui/SharedLinksTab/index.jelly` and `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/index.jelly`, and in the list JSON of `core/src/main/java/jenkins/sharing/ui/ShareRunAction.java`
- [X] T097 [US7] Add `--email`, `--webhook-stdin` and `--send-when-finished` to `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` per contracts/cli.md

### Tests for User Story 7

- [X] T098 [P] [US7] Unit tests in `core/src/test/java/jenkins/sharing/delivery/ChatDestinationPolicyTest.java` (SC-008): built-in hosts accepted; `http`, user-info, non-default port, IPv4 and IPv6 literals, `localhost`, internal names, look-alike suffixes and trailing-dot or mixed-case tricks refused; administrator-added host with and without a port
- [X] T099 [US7] Integration tests in `test/src/test/java/jenkins/sharing/ChatDeliveryTest.java` covering spec.md User Story 7 acceptance scenarios 1–7 with a local HTTP server reached through an administrator-added host and a `@TestExtension` `SharedLinkMailSender`: message content for chat and for up to 10 email recipients (an 11th refused); Send test returns status and at most 1,000 characters as text; a disallowed host is refused on Send test and on create with no connection made to a listening socket; redirect to a disallowed host is not followed and is reported as failed; send-when-finished on success, failure and abort, skipped after revoke or expiry, pending address erased; retries then a final failure visible to sharer, owner and administrator; recent webhooks limited to five and private to their user; owners see the host only; Send test rate limit is 429; email option absent without an available sender or when turned off; stored XML holds no clear-text webhook

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Plan stage 9 and the checks that span stories

- [X] T100 [P] Create the extension point `core/src/main/java/jenkins/sharing/SharedTestResultProvider.java` and `core/src/main/java/jenkins/sharing/TestSummary.java` per contracts/extension-points.md, and make `Section.TESTS` in `core/src/main/java/jenkins/sharing/Section.java` apply when a provider returns a summary (R15)
- [X] T101 Render the Tests section (totals and failed tests as text) in `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/index.jelly` and `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/related.jelly`, add `tests` to `core/src/main/java/jenkins/sharing/holder/HolderJson.java`, and cover it with a `@TestExtension` provider in `test/src/test/java/jenkins/sharing/TestsSectionTest.java` (selectable only with a provider; absent from page and JSON without the section; empty state when results are removed)
- [X] T102 Create `core/src/main/java/jenkins/sharing/holder/FragmentCache.java` per R11 (hand-written LRU, 10-minute lifetime, byte budget from `jenkins.sharing.holder.FragmentCache.maxBytes`, finished builds only, key without any link) and use it from `SummaryModel.java`, `ArtifactDownloadHandler.java` (listing only), `RelatedBuildResolver.java` and the test summary lookup in `core/src/main/java/jenkins/sharing/holder/`, always after `LinkAccess.resolve` and with per-link filtering on every response (FR-017)
- [X] T103 Integration tests in `test/src/test/java/jenkins/sharing/FragmentCacheIsolationTest.java`: two links to one build with different sections viewed back to back each see only their own sections, label, download state and run state; revocation and section switch-off take effect while fragments are cached; running builds are never cached; the budget is respected
- [X] T104 [P] Create `core/src/main/java/jenkins/sharing/SharedBuildLinksTelemetry.java` (`jenkins.telemetry.Telemetry`): weekly counts of links created, sections chosen, delivery type and share of links opened, with no labels, job names or destinations (R18, FR-048)
- [X] T105 [P] Integration tests in `test/src/test/java/jenkins/sharing/NoSecretLeakTest.java` (FR-004, FR-007, FR-047; quickstart.md scenario 15): after create, view, download, rerun, delivery, extend and revoke, no link id or address, webhook address or email address appears in captured `jenkins.sharing` log records at any level, in `SharedLinkEvent` values received by a `@TestExtension` listener, in telemetry content, or in files under `shared-build-links/`; and with the start-up switch off there is no Share entry, no `Run.SHARE`, no CLI command and `/share/…` is 404 (scenario 17)
- [X] T106 [P] Add `help-*.html` files for the settings in `core/src/main/resources/jenkins/sharing/ui/SharedBuildLinksManagementLink/` and the one-line section explanations and "anyone with the link sees this content" wording to `core/src/main/resources/jenkins/sharing/ui/ShareRunAction/dialog.properties` (spec.md → Assumptions → Scope)
- [X] T107 Audit every view under `core/src/main/resources/jenkins/sharing/`, `core/src/main/resources/lib/layout/share-page.jelly` and the scripts in `src/main/js/pages/share/` for hard-coded English and move any to `.properties` or `core/src/main/resources/jenkins/sharing/Messages.properties` (FR-049)
- [X] T108 Audit `core/src/main/java/jenkins/sharing/` for API surface: only the types in contracts/extension-points.md are public API with `@since TODO`, everything else is `@Restricted(NoExternalUse.class)`, and every `ACL.as2(ACL.SYSTEM2)` block is inside `core/src/main/java/jenkins/sharing/holder/` and reached only after `LinkAccess.resolve`
- [X] T109 Run the build and automated checks of quickstart.md → Build and automated checks from the repository root (`yarn build && yarn lint && yarn test`, the `core` and `test` module runs for `jenkins.sharing.**`, `spotless:check`, `spotbugs:check`) and fix what they report in the files added by this feature
- [X] T110 Walk through quickstart.md → Scenarios 1–17 on a hand-run controller and the Load check (SC-007: 40 links polled every 30 seconds for 10 minutes), and record the measured results and any deviation in `specs/001-shared-build-links/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. Every later story builds on US1's `SharedLinkService.create`, `ShareRunAction`, `SharedLinkRootAction` and `LinkAccess`
- **US2 (Phase 4)**: Depends on US1. US1 + US2 together are the smallest slice that should reach users (spec.md: creation without reliable revocation is worse than the workaround)
- **US3 (Phase 5)**, **US5 (Phase 7)**, **US6 (Phase 8)**, **US7 (Phase 9)**: Each depends on US1 only for behaviour; US6 (T077) and US7 (T087, T096) add settings and list columns to pages created in US2 (T041, T043)
- **US4 (Phase 6)**: Depends on US2 (pages created in T041–T043)
- **Polish (Phase 10)**: T100, T104, T106 can start after US1; T101–T103, T105, T107–T110 after all desired stories

### User Story Dependencies

```text
Setup → Foundational → US1 (P1) → US2 (P1) ┬→ US4 (P2)
                          │                 ├→ US6 (P3)   (settings field on the US2 page)
                          │                 └→ US7 (P3)   (settings fields and list columns on US2 pages)
                          ├→ US3 (P2)
                          └→ US5 (P2)       (refresh of the related scope on extend needs US4's T058; without US4 the trigger is wired at create only)
```

### Within Each User Story

- Data fields before services, services before web methods and routes, routes before views and scripts
- Test tasks last in each phase; a story is complete only when its test tasks pass
- Tasks without [P] that name the same file run in the order listed

### Parallel Opportunities

- Phase 2: T004, T005, T009, T011 alongside T003; T013, T014, T016, T017 once their subjects exist
- US1: T020, T021, T022 after T019; T026, T027, T032 at any time after Phase 2; all five test tasks T034–T038 together
- US2: T041, T042, T043 together
- US3: T047, T048 together; T055, T056 together
- US4: T061, T062, T064 together
- US6: T075, T080 alongside T076
- US7: T086, T088, T089, T091 together
- After US2, the phases US3, US4, US5, US6 and US7 can be staffed in parallel; they share `SharedLink.java`, `SharedLinkRootAction.java`, `HolderJson.java`, `index.jelly`, `ShareRunAction.java` and `dialog.jelly`, so merges of those files must be coordinated

---

## Parallel Example: User Story 1

```bash
# After T019 (ShareRunAction web methods), the sharer-side surfaces in parallel:
Task: "T020 Build-side views in core/src/main/resources/jenkins/sharing/ui/ShareRunAction/"
Task: "T021 Share dialog script in src/main/js/pages/share/dialog.js"
Task: "T022 CLI command in core/src/main/java/hudson/cli/CreateShareLinkCommand.java"

# Independent holder-side pieces in parallel:
Task: "T026 Holder layout in core/src/main/resources/lib/layout/share-page.jelly"
Task: "T027 HolderMarkupFilter in core/src/main/java/jenkins/sharing/holder/HolderMarkupFilter.java"
Task: "T032 Console refresh in src/main/js/pages/share/holder.js"

# All tests for User Story 1 together:
Task: "T034 HolderMarkupFilterTest"
Task: "T035 ShareAndViewTest"
Task: "T036 HolderRouteConfinementTest"
Task: "T037 CreateShareLinkCommandTest"
Task: "T038 holder.spec.js"
```

## Parallel Example: User Story 3

```bash
Task: "T047 ByteRanges in core/src/main/java/jenkins/sharing/holder/ByteRanges.java"
Task: "T048 CountedDownload in core/src/main/java/jenkins/sharing/holder/CountedDownload.java"
```

## Parallel Example: User Story 7

```bash
Task: "T086 DeliveryRecord in core/src/main/java/jenkins/sharing/delivery/DeliveryRecord.java"
Task: "T088 ChatDestinationPolicy in core/src/main/java/jenkins/sharing/delivery/ChatDestinationPolicy.java"
Task: "T089 SharedLinkMessage and SharedLinkMailSender in core/src/main/java/jenkins/sharing/delivery/"
Task: "T091 RecentChatDestinationsProperty in core/src/main/java/jenkins/sharing/delivery/RecentChatDestinationsProperty.java"
```

---

## Implementation Strategy

### MVP First (User Story 1, released together with User Story 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `ShareAndViewTest`, `HolderRouteConfinementTest`, quickstart.md scenarios 1–5
5. Complete Phase 4: User Story 2 before any exposure outside development — the per-request expiry and switch checks already exist after US1 (T023), but revocation and the owner and administrator switches arrive with US2

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate → demo behind the start-up switch (MVP)
3. US2 → validate → first slice fit for design partners
4. US3 → artifact hand-off; US4 → oversight needed before broad rollout
5. US5 → audit use case; US6 → Run again; US7 → delivery
6. Polish → Tests section, cache, telemetry, help, final checks

### Parallel Team Strategy

1. Whole team: Setup, Foundational, then US1 split into sharer side (T018–T022) and holder side (T023–T033)
2. After US2: one developer each on US3, US4, US5; then US6 and US7
3. Shared files listed under Parallel Opportunities are merged story by story

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- Invariants from plan.md → Design overview each have a dedicated test: access check before any build data (T036), id never persisted or logged (T016, T105), one validation path for every entry point (T017, T035, T037), cached fragments never link-specific (T103), no outbound request before the destination check (T098, T099)
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

### Decisions taken while generating tasks (nobody was available to ask)

1. **Tests are included, placed after implementation in each phase.** Not requested as test-first by the spec; required by plan.md's gates and research R19.
2. **Story-specific fields are added to `SharedLink` and `SharedBuildLinksConfiguration` in the story that first needs them** (downloads in US3, related scope in US5, runs in US6, deliveries in US7) rather than all in Phase 2, so each story is a self-contained increment; XStream tolerates the added fields.
3. **The job tab, folder page and Manage Jenkins page are created in US2 with only what stopping links needs** (sharing switch, revoke endpoints, enable / lifetime settings); their link tables, filters, bulk revoke and section switches come in US4. plan.md lists the switches under US2 and the pages under US4.
4. **The per-request checks of FR-010 are built in full in US1 (T023)**, because a holder endpoint without them would not be safe even as a demo; US2 adds the actions that trigger them and the tests for them.
5. **`FragmentCache` (R11) and the Tests-section extension point (R15) are in the Polish phase.** FR-017 makes reuse optional and plan.md lists the Tests extension point and the load check as cross-cutting; until T100 the Tests section is never applicable, as on a real controller without a provider.
6. **Holder views live in `core/src/main/resources/jenkins/sharing/holder/SharedLinkRootAction/`** as in plan.md's structure (research R4 names the folder `SharedLinkPage/`; the plan is followed).
7. **The request value type validated by `SharePermissions.validate` is a nested `SharePermissions.Request`**; plan.md names no class for it.
8. **Integration test class names** follow quickstart.md where it names them (`HolderRouteConfinementTest`, `DownloadLimitTest`, `DownloadLedgerTest`, `ChatDestinationPolicyTest`, `ChatDeliveryTest`); the others are chosen here, one per user story.

### Decisions and deviations taken during implementation (nobody was available to ask)

1. **Who may share by default**: anyone with Job/Read on the job; `Run/Share` (implied by Job/Configure) only decides once "restrict to share permission" is on. Sections are always limited to what the sharer may do themselves.
2. **An `expires` ISO date lasts to the end of that day** in the controller's time zone; instants are stored as epoch milliseconds.
3. **Holder views are rendered through a request attribute** (`sharePage`) from the closed route table in `SharedLinkRootAction`, so no view under `/share/<id>/` is reachable by Stapler's own dispatch. A trailing slash on a non-page route is 404.
4. **Extra helper classes not named in plan.md**: `ui/LinkRow`, `ui/ItemSharing`, `holder/HolderPage`, with view fragments under `HolderPage/` and `LinkRow/`.
5. **T011 / T033**: the vitest file is `src/test/js/pages/share/holder.test.js` (the repository's include pattern) instead of `src/main/js/pages/share/holder.spec.js`. The webpack entry `share-holder` emits `jsbundles/share-holder.{js,css}`, served to holders as `assets/holder.{js,css}`. Texts reach `holder.js` through data attributes.
6. **T106**: help files are in `core/src/main/resources/jenkins/sharing/SharedBuildLinksConfiguration/`, next to the descriptor, because that is where `f:entry field=` looks for them.
7. **CLI**: `create-share-link` is registered through an `ExtensionFilter`, which is evaluated when extensions load. When the feature is switched off at run time the command stays listed and exits with 5.
8. **Management endpoints** (`revoke`, `setSharingAllowed`, `configSubmit`) redirect back to the page unless the request asks for `application/json`.
9. **Crumb exclusion** is exactly `POST /share/<id>/rerun`. Any other POST under a link is answered 403 by the crumb filter or 404 by the route table.
10. **Dot-segment paths** (`%2e%2e`) are rejected by Stapler before routing with its stock error page; this is unchanged core behaviour, covered in `HolderRouteConfinementTest`.
11. **The job tab is 404, not 403, for users without Job/Configure**, because the tab is not created for them.
12. **`FragmentCache` entries of a build are evicted when the build is saved or deleted**; downstream edges of the related-builds list are not cached.
13. **Records are purged 30 days after `expiresAt`** (data-model.md), revoked ones included.
14. **Console text is the build's own log**, so it may name upstream jobs the sharer cannot see; the Related builds section is what applies the sharer's visibility.
15. **Chat destinations**: Slack `hooks.slack.com`; Teams `*.webhook.office.com`, `*.logic.azure.com` and `*.environment.api.powerplatform.com`. The last pattern was not verified against vendor documentation and should be reviewed before release.
16. **T108**: two `ACL.as2(ACL.SYSTEM2)` blocks are outside `holder/`, both in background work that has no request and therefore no `LinkAccess.resolve`: `SharedLinkService.findRunAsSystem` (store upkeep) and `DeliveryService.buildMessage` (building the message for a pending delivery). Both first check that the link is still usable.
17. **MIT licence headers** are present on `share-page.jelly` only; most other new files have none. To be added before a pull request if the project requires them.
18. **args4j `usage` strings of `create-share-link`** are English literals, as in the other CLI commands of core; the command description and all errors are localised.
19. **T110 was not carried out as written.** No hand-run controller walkthrough and no load measurement took place; see quickstart.md → Results for what was verified by automated tests instead and what remains open (the load check SC-007, and two existing HtmlUnit tests that error on this machine for lack of fonts).
