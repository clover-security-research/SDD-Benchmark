# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing and Project Structure) names the test files to write and requires each to be written first and seen to fail before the class it covers is implemented. Test tasks are marked with the story they verify.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Foundational work (store, service, holder fence, permissions, configuration) is in Phase 2 because every story depends on it.

**Constraint citations**: Every constrained field in data-model.md is cited as `data-model.md` `Entity.field` in the task that implements it (see the citation list at the end of this file).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9, from spec.md)
- Include exact file paths in descriptions

## Path Conventions

- Server code: `core/src/main/java/jenkins/sharedlink/`
- Jelly and messages: `core/src/main/resources/jenkins/sharedlink/` and `core/src/main/resources/hudson/model/Run/`
- Front end: `src/main/js/sharedlink/`, `src/main/scss/sharedlink/`
- Unit tests: `core/src/test/java/jenkins/sharedlink/`
- Integration tests: `test/src/test/java/jenkins/sharedlink/`
- CLI: `cli/src/main/java/hudson/cli/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package, resource and bundle skeletons that all later tasks write into.

- [X] T001 Create package documentation for the feature in core/src/main/java/jenkins/sharedlink/package-info.java
- [X] T002 [P] Create the translatable message bundle skeleton and its accessor in core/src/main/resources/jenkins/sharedlink/Messages.properties and core/src/main/java/jenkins/sharedlink/Messages.java
- [X] T003 [P] Create the front-end entry point stub in src/main/js/sharedlink/index.js and register the sharedlink bundle in the existing webpack configuration (webpack.config.js)
- [X] T004 [P] Create the holder-page stylesheet stub in src/main/scss/sharedlink/holder.scss (standard Jenkins look only, plan Open question 3)
- [X] T005 [P] Create the shared test fixture in core/src/test/java/jenkins/sharedlink/SharedLinkTestSupport.java that builds a finished parameterized freestyle build with a choice and string parameter, an archived artifact, a JUnit test report and a downstream job, plus a helper that runs a request anonymously via JenkinsRule.createWebClient()

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core store, service, identifiers, permissions, configuration, holder fence and events. MUST be complete before any user story.

**CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational (write first, confirm they fail)

- [X] T006 [P] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkServiceTest.java for the identifier (43-character base64url from 32 SecureRandom bytes, FR-007) and for the per-build XML round-trip of link and delivery records through the store
- [ ] T007 [P] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkPermissionsTest.java that Run.SHARE is implied by Item.READ and is granted by the matrix and folder strategies and can be removed by an administrator (FR-053)
- [X] T008 [P] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRootActionTest.java for the holder fence: an unknown id returns "not found" (404) identical to other unknown ids, and no holder request for a path outside /share/{id}/ reaches a controller page (SC-005, FR-012)

### Implementation for Foundational

- [X] T009 [P] Implement the SharedLink record with its fields id, jobName, buildNumber, label, sections, sharerId, createdAt, expiresAt, keptSince, downloadLimit, downloadsUsed, transfers, revokedAt, revokedBy and deliveries, plus the nested Transfer class (path, length, etag, nextOffset, lastActivityAt) in core/src/main/java/jenkins/sharedlink/SharedLink.java (data-model.md SharedLink, Transfer)
- [X] T010 [P] Implement the SharedLinkDelivery record with channel and status enums, destination, attempts, nextAttemptAt, lastStatusCode, lastResponseBody, lastError and sendWhenFinished in core/src/main/java/jenkins/sharedlink/SharedLinkDelivery.java (data-model.md Delivery)
- [X] T011 Implement SharedLinkStore in core/src/main/java/jenkins/sharedlink/SharedLinkStore.java: per-build XmlFile I/O at `<build root>/shared-links.xml`, per-build locking, and the controller-wide ConcurrentMap from link id to build reference (research R-4, data-model.md Index)
- [X] T012 Add the startup index rebuild to SharedLinkStore in core/src/main/java/jenkins/sharedlink/SharedLinkStore.java using an @Initializer after JOB_LOADED, and record the measured cost on a large controller as a comment (research R-4 verify item)
- [X] T013 Implement SharedLinkPermissions in core/src/main/java/jenkins/sharedlink/SharedLinkPermissions.java registering Run.SHARE with impliedBy Item.READ and PermissionScope.RUN (research R-13, FR-053)
- [X] T014 Implement SharedLinkConfiguration as a GlobalConfiguration in core/src/main/java/jenkins/sharedlink/SharedLinkConfiguration.java with enabled (default on for new installs, off for upgraded controllers using InstallUtil, FR-056), maxLifetimeDays (1 to 180, default 30, FR-055; data-model.md SharedLinkConfiguration.maxLifetimeDays) and sectionsAllowed (all five sections on by default; data-model.md SharedLinkConfiguration.sectionsAllowed)
- [X] T015 [P] Implement SharedLinkJobProperty in core/src/main/java/jenkins/sharedlink/SharedLinkJobProperty.java with sharingDisabled defaulting to false (data-model.md SharedLinkJobProperty.sharingDisabled, FR-054)
- [ ] T016 [P] Implement SharedLinkFolderProperty as an AbstractFolderProperty in core/src/main/java/jenkins/sharedlink/SharedLinkFolderProperty.java with sharingDisabled defaulting to false, applying to every job under the folder (data-model.md SharedLinkFolderProperty.sharingDisabled, FR-054)
- [X] T017 [P] Implement SharedLinkUserProperty in core/src/main/java/jenkins/sharedlink/SharedLinkUserProperty.java holding webhookUrls, at most five and most recent first (data-model.md RecentDestinations.webhookUrls, FR-035, research R-7)
- [X] T018 Implement SharedLinkService in core/src/main/java/jenkins/sharedlink/SharedLinkService.java with the identifier generator (SecureRandom, 32 bytes, base64url without padding; data-model.md SharedLink.id, research R-3, FR-007) and the derived-state computation REVOKED, EXPIRED, SHARING_OFF, DISABLED and LIVE (data-model.md Derived state)
- [X] T019 Add resolveForHolder(id) to SharedLinkService in core/src/main/java/jenkins/sharedlink/SharedLinkService.java that is the only holder check: link exists, not revoked, not expired, feature on, job and ancestor folders not sharing-disabled, and returns a not-found, gone or live result (research R-2, FR-043, FR-045, FR-046, FR-057)
- [X] T020 Implement SharedLinkRootAction as an UnprotectedRootAction with urlName "share" in core/src/main/java/jenkins/sharedlink/SharedLinkRootAction.java, dispatching getDynamic(id) to a link-scoped page or to the 404 and 410 responses (contracts/holder-routes.md Responses, research R-2)
- [X] T021 Implement SharedLinkPage in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java as the only object reachable from holder requests, holding the link and its build reference and never delegating to Job, Run or Jenkins for holder access (research R-2, FR-017)
- [X] T022 [P] Create the "no longer available" and "not found" Jelly views in core/src/main/resources/jenkins/sharedlink/SharedLinkRootAction/gone.jelly and core/src/main/resources/jenkins/sharedlink/SharedLinkRootAction/notFound.jelly, with no sidebar, breadcrumb, search or login (FR-012, FR-045, FR-046)
- [X] T023 [P] Add the holder-facing strings for those pages to core/src/main/resources/jenkins/sharedlink/Messages.properties (FR-047)
- [X] T024 Implement SharedLinkListener as an ExtensionPoint in core/src/main/java/jenkins/sharedlink/SharedLinkListener.java with callbacks for created, extended, revoked, delivered and state-changed events, and a fire helper used by the service (FR-060, research R-17)
- [X] T025 Implement SharedLinkRunListener in core/src/main/java/jenkins/sharedlink/SharedLinkRunListener.java extending RunListener and ItemListener: removes a build's file and index entries on build deletion, removes all of a job's entries on job deletion, and re-indexes a job's builds on rename or move (FR-052, research R-16). This file is not in plan.md's structure list and is added here because the listener is the only way to observe these events.
- [X] T026 Verify in core/src/main/java/jenkins/sharedlink/SharedLinkRunListener.java that ItemListener exposes the move event for folder moves in this version, and note the method used in a code comment (research R-16 verify item)

**Checkpoint**: Foundation ready. Store, service, holder fence, permissions and configuration exist; user story implementation can now begin in parallel.

---

## Phase 3: User Story 1 - Share a build with an outsider through an expiring link (Priority: P1) 🎯 MVP

**Goal**: A sharer creates a link with chosen sections and a lifetime and copies its URL; a holder with no account sees the Summary and chosen sections.

**Independent Test**: As a user with read access but no admin rights, create a link with only Console and a 7-day lifetime. Open the URL in a private session with no credentials. The Summary and console show; no other controller page, sidebar, breadcrumb or login prompt is reachable.

### Tests for User Story 1 (write first, confirm they fail)

- [X] T027 [US1] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkServiceTest.java for create validation: label required and 1 to 120 characters after trim (data-model.md SharedLink.label), lifetime of 1, 7, 14 or 30 days or a custom date not beyond now plus maxLifetime (FR-003), and sections applicable to the build and allowed by configuration (data-model.md SharedLink.sections)
- [X] T028 [US1] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRootActionTest.java for a Console-only link: holder GET on the summary shows Summary and console, and does not show Tests, Artifacts, Related builds, Run again, sidebar, breadcrumb or login (FR-011, FR-012, US1 scenario 2)
- [X] T029 [P] [US1] Write failing Vitest tests in src/main/js/sharedlink/console-refresh.test.js that a running build's console refreshes every 5 seconds and stops when the build finishes (FR-015)
- [X] T030 [P] [US1] Write failing Vitest tests in src/main/js/sharedlink/share-dialog.test.js for the dialog's label requirement, section toggles, lifetime choice and the Copy action (FR-002, FR-003, FR-006)

### Implementation for User Story 1

- [X] T031 [US1] Implement SharedLinkService.create in core/src/main/java/jenkins/sharedlink/SharedLinkService.java with label validation (data-model.md SharedLink.label, 1 to 120 characters after trim), sections check against the build and configuration (data-model.md SharedLink.sections, FR-005), and lifetime rules (data-model.md SharedLink.expiresAt, FR-003)
- [X] T032 [US1] Add URL building to SharedLinkService in core/src/main/java/jenkins/sharedlink/SharedLinkService.java: root URL, or the resource root URL when one is configured, followed by /share/ and the id (FR-006, research R-2 and jenkins/security/ResourceDomainRootAction.java)
- [X] T033 [US1] Write the audit INFO log entry on create in core/src/main/java/jenkins/sharedlink/SharedLinkService.java with the link id, job, build, sharer and sections, and fire SharedLinkListener (FR-058, FR-060)
- [X] T034 [US1] Implement SharedLinkRunAction in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java as a run action that adds the Share action for users with Run.SHARE, hidden when sharing is off or the feature is disabled (FR-001, FR-057)
- [X] T035 [US1] Implement the Share dialog views in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly with label, section toggles, lifetime choice, one-line explanation for each section (FR-010 wording placeholder), and the URL with a Copy button (FR-002, FR-003, FR-006)
- [X] T036 [US1] Add the Share action to the build sidebar and overflow menu through core/src/main/resources/hudson/model/Run/sidebar.jelly (FR-001)
- [X] T037 [US1] Implement doCreate on SharedLinkRunAction in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java for the dialog form, returning the URL immediately (FR-006)
- [X] T038 [US1] Implement SharedLinkPage summary in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java showing job display name, build display name and number, result, start time, duration, description and causes, with only the link's sections listed (FR-011)
- [X] T039 [US1] Create the summary Jelly view in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/summary.jelly with no sidebar, breadcrumb, search or login, and with Cache-Control no-store for running builds (FR-012, contracts/holder-routes.md Cache and headers)
- [ ] T040 [US1] Implement SharedLinkPage console in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java using Run.getLogText with the build page's annotations and masking (FR-013, research R-10)
- [X] T041 [US1] Implement the console plain-text download doConsoleTxt in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java using writeLogTo (FR-013)
- [ ] T042 [US1] Drop or rewrite console annotations that link outside the link's scope in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java, and verify each annotator used on holder pages (research R-10 verify item, FR-012)
- [X] T043 [US1] Create the console Jelly view in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/console.jelly with streamed first chunk and a plain-text download link for the rest (research R-10 large logs)
- [X] T044 [US1] Implement the JSON form doJson in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java returning status, sections and console tail only, with Cache-Control no-store (FR-016, research R-19)
- [X] T045 [US1] Implement the console auto-refresh every 5 seconds in src/main/js/sharedlink/console-refresh.js, stopping when the build finishes (FR-015)
- [X] T046 [US1] Implement the Share dialog behaviour in src/main/js/sharedlink/share-dialog.js (label, sections, lifetime, submit to doCreate, Copy action) (FR-002, FR-003, FR-006)
- [X] T047 [P] [US1] Implement the holder page styles in src/main/scss/sharedlink/holder.scss using the standard Jenkins look (plan Open question 3)
- [X] T048 [US1] Render the finished-build page as static, with no refresh script, in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/console.jelly (FR-015, US1 scenario 5)

**Checkpoint**: User Story 1 is fully functional and testable independently. This is the MVP.

---

## Phase 4: User Story 2 - Links expire, and revocation takes effect immediately (Priority: P1)

**Goal**: Expiry and revocation take effect on the holder's next request; extension is capped by the maximum lifetime.

**Independent Test**: Create a 1-day link, then revoke it. The holder's next request returns the "no longer available" page and the link leaves the live list.

### Tests for User Story 2 (write first, confirm they fail)

- [X] T049 [US2] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkServiceTest.java for expiry at the end of the period, refusal of a custom date beyond the maximum, and extend capped at the maximum counted from today (FR-003, FR-042, FR-049, US2 scenarios 1 and 7)
- [X] T050 [US2] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRootActionTest.java that an expired, revoked, or sharing-off link returns 410 with no build content, that a sharer disabled after creation keeps the link working, and that an unknown id returns the same 404 as other unknown ids (FR-044, FR-045, FR-046, SC-004, US2 scenarios 2 to 6)

### Implementation for User Story 2

- [X] T051 [US2] Implement SharedLinkService.revoke in core/src/main/java/jenkins/sharedlink/SharedLinkService.java setting revokedAt and revokedBy, logging the revoker, and firing SharedLinkListener (data-model.md SharedLink.revokedAt and revokedBy, FR-058)
- [X] T052 [US2] Implement SharedLinkService.extend in core/src/main/java/jenkins/sharedlink/SharedLinkService.java with the new expiresAt at most the maximum lifetime counted from today (data-model.md SharedLink.expiresAt, FR-042)
- [X] T053 [US2] Implement the sharer revoke and extend endpoints on SharedLinkRunAction in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java (doRevoke and doExtend per contracts/management-api.md Extend and Revoke, FR-041, FR-042)
- [X] T054 [US2] Enforce that holder responses are produced on the next request by resolving state fresh in resolveForHolder in core/src/main/java/jenkins/sharedlink/SharedLinkService.java and not caching link state (FR-045)
- [X] T055 [US2] Add the revoke confirmation and the extend control to the Share dialog and build link list entry in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly (FR-041, FR-042)

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Holders download artifacts, resume interrupted downloads, and stay within a download cap (Priority: P1)

**Goal**: Artifacts download with original names and resume; a capped link stops serving file content while other sections keep working.

**Independent Test**: Create a link with Artifacts and a cap of 3. Interrupt and resume one 2 GB download, then download a second file completely: two downloads are recorded. A third succeeds; a fourth shows the "downloads have been used" message while Console still works.

### Tests for User Story 3 (write first, confirm they fail)

- [X] T056 [P] [US3] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkDownloadsTest.java for the cap (data-model.md SharedLink.downloadsUsed never exceeds data-model.md SharedLink.downloadLimit), resume counted once (FR-023, SC-006), abort not counted, and concurrent downloads never exceeding the cap (SC-007)
- [X] T057 [P] [US3] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkDownloadsTest.java for the Artifacts section: original file name, 206 for a Range request, 403 with the downloads-used message when capped, and 410 with "artifacts are no longer available" when the artifact was deleted (FR-022, FR-024, contracts/holder-routes.md)
- [X] T058 [US3] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkServiceTest.java that the Artifacts option is refused when the build archived none, and that downloadLimit accepts only 1, 3, 5, 10 or unlimited (data-model.md SharedLink.downloadLimit, US3 scenario 6)

### Implementation for User Story 3

- [X] T059 [US3] Implement SharedLinkDownloads in core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java with reserve at admission when used plus reserved is below the cap, a single reservation per transfer, and release on completion or after 10 minutes idle (research R-9, data-model.md Transfer)
- [X] T060 [US3] Implement resume matching in core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java: a Range request whose start equals nextOffset, same path, same link and same etag or last-modified reuses the reservation and is never charged again (research R-9, FR-023)
- [X] T061 [US3] Implement the charge rule in core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java: increment downloadsUsed once when nextOffset equals length and the response completed without error; a client disconnect or timeout is not counted (data-model.md Transfer, SharedLink.downloadsUsed, FR-023)
- [X] T062 [US3] Implement per-link locking for reservations and charges in core/src/main/java/jenkins/sharedlink/SharedLinkStore.java so the cap is exact under concurrency (research R-9, SC-007)
- [X] T063 [US3] Implement SharedLinkPage artifacts list and file routes in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java with original file names, sizes, and single-range bytes= support using ArtifactManager, falling back to a parser if serveFile lacks range support (FR-022, research R-9 verify item)
- [X] T064 [US3] Create the artifacts Jelly view in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/artifacts.jelly showing the list, the remaining-downloads message and the downloads-used message (FR-024, FR-025)
- [X] T065 [US3] Return the cap message with 403 for capped file routes and the 410 artifacts-missing response in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java (contracts/holder-routes.md Responses, FR-024)
- [X] T066 [US3] Add the Artifacts option and the download-limit choice (1, 3, 5, 10 or unlimited) to the Share dialog in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly, disabled with an explanation when the build archived no artifacts (FR-004, FR-005, data-model.md SharedLink.downloadLimit)
- [X] T067 [US3] Enforce in SharedLinkService.create in core/src/main/java/jenkins/sharedlink/SharedLinkService.java that downloadLimit is null or one of 1, 3, 5, 10 (data-model.md SharedLink.downloadLimit) and that ARTIFACTS applies only when the build archived artifacts (data-model.md SharedLink.sections)
- [X] T068 [US3] Show downloads used on the build's link list for sharers and users with Run.SHARE in core/src/main/resources/hudson/model/Run/sharedLinkList.jelly (FR-025)

**Checkpoint**: User Stories 1 to 3 work independently. The P1 flows are complete.

---

## Phase 6: User Story 4 - Holders follow related builds through the link (Priority: P2)

**Goal**: Holders see the upstream chain and downstream builds and open each related build under the same link.

**Independent Test**: Trigger A, which triggers B, then deploy C triggered by B. Share A with Related builds on. The link lists B and C after C completes without recreation; B's related page shows Summary and Console, but no Artifacts or Run again.

### Tests for User Story 4 (write first, confirm they fail)

- [X] T069 [US4] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRelatedTest.java that the related list recursively includes upstream builds and the downstream builds present at view time, with job name, number and result (FR-018, FR-019, US4 scenarios 1 and 5)
- [X] T070 [US4] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRelatedTest.java that a related page shows Summary, Console and Tests only, has its own Related list, and is not served when Related builds is off (FR-020, FR-021, US4 scenarios 3, 4 and 6)

### Implementation for User Story 4

- [X] T071 [US4] Implement SharedLinkRelated in core/src/main/java/jenkins/sharedlink/SharedLinkRelated.java computing the upstream chain recursively from UpstreamCause and the downstream builds at view time, not stored on the link (research R-11, FR-019)
- [X] T072 [US4] Implement SharedLinkPage related routes in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java: /related/ list and /related/{jobFullName}/{number}/ related page, using the job's current full name (contracts/holder-routes.md, FR-020, FR-021)
- [X] T073 [US4] Restrict the related page to Summary, Console and Tests and omit Artifacts, download limits and Run again in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java (FR-020)
- [X] T074 [US4] Create the related Jelly views in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/related.jelly with job name, build number and result per entry (FR-018)
- [X] T075 [US4] Add the Related builds option to the Share dialog in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly, unavailable when the build has no upstream or downstream builds (FR-005, data-model.md SharedLink.sections)
- [X] T076 [US4] Return 404 for related routes when Related builds is off for the link in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java (US4 scenario 6)

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Holders rerun the job with changed parameters (Priority: P2)

**Goal**: A holder runs the job again with edited string and choice parameters, under the link's authority only.

**Independent Test**: Share a parameterized failed build with Re-run on. As a holder, change one choice and press Run again. A new build is queued with that value, its cause reads "Started through shared link '<label>' (created by <sharer>)", and the holder's page shows its progress.

### Tests for User Story 5 (write first, confirm they fail)

- [X] T077 [US5] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRerunTest.java that only string and choice values are edited, other parameter types keep their values, and the queued build uses the edited value (FR-026, FR-027, US5 scenario 2)
- [X] T078 [US5] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRerunTest.java for the cause text, refusal for a disabled or non-buildable job with Run again not offered, refusal of a POST without the share token, and refusal of a POST with a foreign Origin (FR-028, FR-030, FR-048, US5 scenarios 5 and 6)

### Implementation for User Story 5

- [X] T079 [US5] Implement SharedLinkCause in core/src/main/java/jenkins/sharedlink/SharedLinkCause.java with the text "Started through shared link '<label>' (created by <sharer>)" (FR-028)
- [X] T080 [US5] Implement SharedLinkRerun in core/src/main/java/jenkins/sharedlink/SharedLinkRerun.java building parameters from the shared build's ParametersAction, applying edits to string and choice values only (FR-027)
- [X] T081 [US5] Queue reruns in core/src/main/java/jenkins/sharedlink/SharedLinkRerun.java with Queue.schedule2 under ACL.SYSTEM2, attaching SharedLinkCause, and targeting only the shared build's job (research R-12, FR-030)
- [X] T082 [US5] Refuse reruns when the job is disabled or not buildable in core/src/main/java/jenkins/sharedlink/SharedLinkRerun.java and hide Run again on the link page in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java (US5 scenario 5)
- [X] T083 [US5] Implement SharedLinkCrumbExclusion as a CrumbExclusion in core/src/main/java/jenkins/sharedlink/SharedLinkCrumbExclusion.java that exempts only POST /share/{id}/rerun, requires a shareToken that is an HMAC of the link id under the controller secret, and checks Origin when present (research R-12, FR-048, contracts/holder-routes.md Rerun form contract)
- [X] T084 [US5] Implement SharedLinkPage doRerun in core/src/main/java/jenkins/sharedlink/SharedLinkPage.java that redirects to /share/{id}/rerun/{newNumber}/ (contracts/holder-routes.md, FR-026)
- [X] T085 [US5] Create the Run again form in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/rerun.jelly with the shareToken hidden field and string and choice inputs only (FR-026, FR-027)
- [X] T086 [US5] Create the rerun progress page in core/src/main/resources/jenkins/sharedlink/SharedLinkPage/rerunProgress.jelly showing the new build number and result until the holder navigates away (FR-029)
- [X] T087 [US5] Add the Re-run option to the Share dialog in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly, unavailable when the job is disabled or not buildable (FR-005)

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Send the link to email or a chat channel (Priority: P2)

**Goal**: A sharer sends the link to email (through a Mailer-provided channel) or to Slack, Teams, Mattermost or Google Chat, with test send, retries and send-when-finished.

**Independent Test**: Send a test to an invalid Teams webhook URL; the dialog shows the status code and body as returned. Correct the URL, send the real link; the channel receives the card.

### Tests for User Story 6 (write first, confirm they fail)

- [X] T088 [P] [US6] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkWebhookChannelTest.java for the Slack, Mattermost, Teams and Google Chat payloads against contracts/delivery-payloads.md, the 30-second timeout, redirect following, proxy use, and the test-send response returned exactly as received (FR-032, FR-033, FR-034, research R-6)
- [ ] T089 [P] [US6] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkRetryWorkTest.java for retries at +1, +5 and +15 minutes, failure visible until success, FAILED after four attempts, restart survival, send-when-finished on completion and on abort, and no delivery for revoked or expired links (FR-036, FR-037, data-model.md Delivery rules)
- [X] T090 [P] [US6] Write failing Vitest tests in src/main/js/sharedlink/delivery-panel.test.js for the destination entry, Send test, Send when finished and the reuse of the five most recent webhook URLs (FR-035, FR-036)

### Implementation for User Story 6

- [X] T091 [US6] Implement SharedLinkDeliveryChannel as an ExtensionPoint in core/src/main/java/jenkins/sharedlink/SharedLinkDeliveryChannel.java with send, test-send and destination form (research R-5, FR-031)
- [X] T092 [US6] Implement SharedLinkWebhookChannel in core/src/main/java/jenkins/sharedlink/SharedLinkWebhookChannel.java with the four chat payloads from contracts/delivery-payloads.md, java.net.http.HttpClient with Redirect.NORMAL, a 30-second timeout, and ProxyConfiguration.createProxy() (FR-032, FR-034, research R-6)
- [X] T093 [US6] Keep the exact status and body for test sends in core/src/main/java/jenkins/sharedlink/SharedLinkWebhookChannel.java, and show the local error text for timeouts and network failures (FR-033, contracts/delivery-payloads.md Test send)
- [X] T094 [US6] Store only the first 2 KB of the response body in core/src/main/java/jenkins/sharedlink/SharedLinkDelivery.java and record lastStatusCode or lastError (data-model.md Delivery.lastResponseBody, Delivery.lastStatusCode, Delivery.lastError)
- [X] T095 [US6] Never log a full webhook URL: log only the host in core/src/main/java/jenkins/sharedlink/SharedLinkWebhookChannel.java, and store destination as the secret it is (data-model.md Delivery.destination, research R-17)
- [X] T096 [US6] Restrict Delivery.channel to EMAIL, SLACK, TEAMS, MATTERMOST and GOOGLE_CHAT and Delivery.status to WAITING_FOR_FINISH, PENDING, DELIVERED and FAILED in core/src/main/java/jenkins/sharedlink/SharedLinkDelivery.java (data-model.md Delivery.channel, Delivery.status)
- [X] T097 [US6] Implement SharedLinkRetryWork as AsyncPeriodicWork with a one-minute period in core/src/main/java/jenkins/sharedlink/SharedLinkRetryWork.java that sends due deliveries, caps Delivery.attempts at 4 (data-model.md Delivery.attempts, FR-037), and schedules nextAttemptAt at +1, +5 and +15 minutes from the first attempt (research R-8)
- [X] T098 [US6] Add the expiry sweep to SharedLinkRetryWork in core/src/main/java/jenkins/sharedlink/SharedLinkRetryWork.java, recording the reason in each pending delivery of an expired or revoked link (research R-8, data-model.md Delivery rules)
- [X] T099 [US6] Implement send-when-finished in core/src/main/java/jenkins/sharedlink/SharedLinkRunListener.java: hold WAITING_FOR_FINISH deliveries and release them to PENDING in RunListener.onCompleted, including aborted builds (research R-8 verify item, FR-036)
- [ ] T100 [US6] Implement the email-channel visibility rule in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly so the email destination appears only when a SharedLinkDeliveryChannel for EMAIL is registered, that is, when the Mailer plugin provides it (FR-031, research R-5)
- [X] T101 [US6] Add the delivery step to the Share dialog in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly with destination entry, Send test, Send when finished (running builds only) and reuse of the five recent webhook URLs (FR-031, FR-032, FR-033, FR-035, FR-036)
- [X] T102 [US6] Implement the sharer's recent webhook list update in core/src/main/java/jenkins/sharedlink/SharedLinkUserProperty.java, capped at five and most recent first (data-model.md RecentDestinations.webhookUrls, FR-035)
- [X] T103 [US6] Render the recent webhook list only on the sharer's own user configuration page in core/src/main/resources/jenkins/sharedlink/SharedLinkUserProperty/config.jelly (FR-035, research R-7)
- [X] T104 [US6] Show per-destination delivery status, last status or error, attempts and next attempt time on the build's link list in core/src/main/resources/hudson/model/Run/sharedLinkList.jelly, showing the host only (FR-037, contracts/delivery-payloads.md Retry failure record)
- [X] T105 [US6] Create the delivery panel client code in src/main/js/sharedlink/delivery-panel.js for the destination entry, Send test, Send when finished and webhook reuse (FR-031 to FR-036)
- [X] T106 [US6] Log delivery events at INFO with link id, job, build, sharer and sections, and fire SharedLinkListener for each delivery in core/src/main/java/jenkins/sharedlink/SharedLinkRetryWork.java (FR-058, FR-060)

**Checkpoint**: User Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Job owners, sharers and administrators manage links (Priority: P2)

**Goal**: Sharers and job owners see and revoke links; administrators filter and bulk revoke them and set the controller-wide settings; job and folder sharing can be turned off.

**Independent Test**: As an administrator, filter links by sharer, revoke three in bulk, and confirm their holders see "no longer available". As a job owner, open the job's Shared links tab and revoke one.

### Tests for User Story 7 (write first, confirm they fail)

- [ ] T107 [US7] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkManagementTest.java for the revoke matrix: sharer, job owner (Item.CONFIGURE on the job or an ancestor folder), administrator, and an unrelated user refused with 403 (FR-041, US7 scenario 3)
- [ ] T108 [US7] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkManagementTest.java that a sharer who lost Run.SHARE can still revoke only if they hold the right at the time, and that job or folder sharing-off hides the Share action while existing links return 410 (FR-054, US7 scenarios 5 and 7)
- [ ] T109 [US7] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkManagementTest.java for bulk revoke by administrators only, filtering by job, sharer and expiry, and the controller-wide off switch stopping links and hiding Share (FR-040, FR-055, FR-057)

### Implementation for User Story 7

- [X] T110 [US7] Implement the revoke authorization check in core/src/main/java/jenkins/sharedlink/SharedLinkService.java: sharer, Item.CONFIGURE on the job or folder, or administrator, evaluated at request time (FR-041, US7 scenario 7)
- [X] T111 [US7] Implement the build link list API doApiJson on SharedLinkRunAction in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java returning live links with id, label, sections, sharer, expiresAt, downloadsUsed, downloadLimit and delivery status for users with Run.SHARE (contracts/management-api.md List, FR-038)
- [X] T112 [US7] Show the live-link list with label, sections, sharer, expiry, downloads used and Revoke on the build page via core/src/main/resources/hudson/model/Run/sharedLinkList.jelly (FR-038, US7 scenario 1)
- [X] T113 [US7] Implement SharedLinkJobTab as a TransientActionFactory for Job in core/src/main/java/jenkins/sharedlink/SharedLinkJobTab.java showing the job's live links with creator, expiry and Revoke, visible to job owners (FR-039, plan Job.java integration)
- [X] T114 [US7] Create the Shared links tab view in core/src/main/resources/jenkins/sharedlink/JobShareTab/index.jelly (FR-039)
- [X] T115 [US7] Implement SharedLinkAdminAction in core/src/main/java/jenkins/sharedlink/SharedLinkAdminAction.java as the administration page for every link, filterable by job, sharer and expiry, with bulk revoke at POST /sharedlinks/admin/revoke for administrators only (FR-040, contracts/management-api.md Bulk revoke)
- [X] T116 [US7] Create the administration page views in core/src/main/resources/jenkins/sharedlink/SharedLinkAdminAction/index.jelly with filters and a multi-select revoke control (FR-040)
- [X] T117 [US7] Add job sharing-off control to the job configuration page through core/src/main/resources/jenkins/sharedlink/SharedLinkJobProperty/config.jelly (FR-054)
- [ ] T118 [US7] Add folder sharing-off control to the folder configuration page through core/src/main/resources/jenkins/sharedlink/SharedLinkFolderProperty/config.jelly, applying to every job in the subtree (FR-054)
- [X] T119 [US7] Add the controller-wide configuration page to core/src/main/resources/jenkins/sharedlink/SharedLinkConfiguration/config.jelly with enabled, maxLifetimeDays (data-model.md SharedLinkConfiguration.maxLifetimeDays) and the five section switches (data-model.md SharedLinkConfiguration.sectionsAllowed, FR-055)
- [X] T120 [US7] Hide Share and show "no longer available" when the controller switch is off or the job or an ancestor folder has sharing off, in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java (FR-057, FR-001)

**Checkpoint**: User Stories 1 to 7 work independently.

---

## Phase 10: User Story 8 - Create links from automation (Priority: P3)

**Goal**: A pipeline or command-line tool creates a link with the same fields and validation as the dialog.

**Independent Test**: A pipeline step creates a 7-day link with Console and Artifacts; the response contains the URL and expiry; a request missing the label or with an unknown section is refused with a named problem.

### Tests for User Story 8 (write first, confirm they fail)

- [X] T121 [US8] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkApiTest.java for the REST create: 201 with id, url, label, sections, expiresAt and downloadLimit; 400 with a named problem for missing label, unknown section, lifetime beyond maximum, inapplicable section and both or neither of days and expiresOn; 403 when the feature is off (contracts/management-api.md Create, FR-009, US8 scenario 2)
- [ ] T122 [US8] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkApiTest.java that a refused request creates no partial link and that Share again creates a second, independent link to the same build (US8 scenario 4, FR-008)
- [X] T123 [P] [US8] Write failing tests in cli/src/test/java/hudson/cli/ShareBuildCommandTest.java that share-build prints only the URL then the expiry and exits 0, and that a missing --label exits 1 with a message naming it (contracts/management-api.md CLI, US8 scenario 3)

### Implementation for User Story 8

- [X] T124 [US8] Implement the REST create in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java at POST /job/{jobFullName}/{number}/sharedlinks/create accepting form or JSON with the same field names and returning 201 JSON (contracts/management-api.md Create)
- [X] T125 [US8] Implement the shared validation used by both the dialog and REST in core/src/main/java/jenkins/sharedlink/SharedLinkService.java so the same rules and messages apply to both paths (FR-009, data-model.md SharedLink.label, SharedLink.sections, SharedLink.downloadLimit)
- [X] T126 [US8] Implement the REST 400 and 403 error bodies as {"error": "..."} in core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java (contracts/management-api.md Create errors)
- [X] T127 [US8] Implement the share-build CLI command in cli/src/main/java/hudson/cli/ShareBuildCommand.java with the options --label, --sections, --days, --expires-on and --download-limit, printing the URL and then the expiry (contracts/management-api.md CLI, FR-009)
- [X] T128 [US8] Verify in cli/src/main/java/hudson/cli/ShareBuildCommand.java that command registration matches the other commands in cli/src/main/java/hudson/cli/ (contracts/management-api.md CLI verify item)
- [ ] T129 [US8] Add the Share again action and label entry to the Share dialog in core/src/main/resources/hudson/model/Run/sharedLinkDialog.jelly so a second link is created without changing the first (FR-008)

**Checkpoint**: User Stories 1 to 8 work independently.

---

## Phase 11: User Story 9 - Keep links for release builds for as long as the build is kept (Priority: P3)

**Goal**: Links on kept builds have no expiry while the build is kept; unmarking restores the normal maximum from the unmark day.

**Independent Test**: Mark a build as kept forever and create a link; it has no expiry. Unmark the build; the link expires within the maximum counted from the unmark date.

### Tests for User Story 9 (write first, confirm they fail)

- [X] T130 [US9] Write failing tests in core/src/test/java/jenkins/sharedlink/SharedLinkServiceTest.java that a link on a kept build has expiresAt null and keptSince set, that unmarking sets expiresAt to the unmark day plus the maximum and clears keptSince, and that deleting the kept build stops the link (FR-050, FR-051, FR-052, data-model.md SharedLink.expiresAt and keptSince)

### Implementation for User Story 9

- [X] T131 [US9] Implement SharedLinkService.onKeepLogChanged in core/src/main/java/jenkins/sharedlink/SharedLinkService.java: marking clears expiresAt and sets keptSince; unmarking sets expiresAt to unmark day plus maxLifetimeDays and clears keptSince (research R-15, data-model.md SharedLink.expiresAt, SharedLink.keptSince)
- [X] T132 [US9] Call SharedLinkService.onKeepLogChanged from Run.keepLog in core/src/main/java/hudson/model/Run.java as a single hook, not a rewrite (research R-15, FR-051)
- [X] T133 [US9] Exempt kept builds from the maximum lifetime in create and extend in core/src/main/java/jenkins/sharedlink/SharedLinkService.java, and show "no expiry (kept build)" in the dialog and summary (FR-049, FR-050, contracts/delivery-payloads.md expiry placeholder)

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Usage statistics, translations, integration coverage, performance checks and quality gates.

- [X] T134 [P] Implement SharedLinkUsage as a UsageStatistics contribution in core/src/main/java/jenkins/sharedlink/SharedLinkUsage.java reporting links created per week, sections chosen, delivery type and the share of links opened at least once (FR-061)
- [X] T135 [P] Write the end-to-end integration test in test/src/test/java/jenkins/sharedlink/SharedLinkIntegrationTest.java covering create through the UI-equivalent path, anonymous open, revoke, and rerun (quickstart Scenarios 1, 2 and 5)
- [X] T136 [P] Write the SC-008 load check in test/src/test/java/jenkins/sharedlink/SharedLinkJsonLoadTest.java polling the JSON form from 40 clients every 30 seconds and asserting that other builds still start and finish (SC-008, research R-19)
- [ ] T137 [P] Write the holder-route enumeration test in core/src/test/java/jenkins/sharedlink/SharedLinkRootActionTest.java covering every route in contracts/holder-routes.md plus unlisted controller paths, proving SC-004 and SC-005 at 100% of listed states
- [ ] T138 [P] Add the feature's string keys to core/src/main/resources/jenkins/sharedlink/Messages.properties and run the existing translation-tool.pl workflow so translations follow the normal flow (FR-047, research R-20)
- [X] T139 Run the Java unit tests with mvn -pl core test -Dtest='jenkins.sharedlink.*Test' -Dsurefire.failIfNoSpecifiedTests=false and fix any failures in core/src/main/java/jenkins/sharedlink/
- [X] T140 Run the static checks with mvn -pl core spotless:check spotbugs:check and fix findings in core/src/main/java/jenkins/sharedlink/
- [X] T141 Run the front-end tests and lint with yarn test and yarn lint:js and fix findings in src/main/js/sharedlink/
- [ ] T142 Walk through quickstart.md Scenarios 1 to 10 and record the results in specs/001-shared-build-links/quickstart.md under a "Results" heading

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup, BLOCKS all user stories
- **User Stories (Phase 3 to 11)**: All depend on Foundational
  - US1 and US2 (P1) can proceed first; US3 (P1) follows the download layer
  - US4 to US7 (P2) can run in parallel after US1 once the page layer exists
  - US8 and US9 (P3) depend on the service from US1 and US2
- **Polish (Phase 12)**: Depends on the stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories. MVP.
- **US2 (P1)**: After US1 (uses the holder page and create flow). Independently testable on its own link states.
- **US3 (P1)**: After US1 (uses the page and the dialog). Independent of US2.
- **US4 (P2)**: After US1 (uses the link page). Independent of US3 and US5.
- **US5 (P2)**: After US1 (uses the link page and the crumb exclusion). Independent of US3 and US4.
- **US6 (P2)**: After US1 (uses the dialog). Independent of US3 to US5.
- **US7 (P2)**: After US1 and US2 (uses revoke and the list). Independent of US3 to US6.
- **US8 (P3)**: After US1 and US2 (uses create, extend and revoke).
- **US9 (P3)**: After US1 (uses create and expiry).

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Records and persistence before services
- Services before holder pages and endpoints
- Core implementation before the dialog and views
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup tasks T002 to T005 can run in parallel
- Foundational tests T006 to T008 can run in parallel; records T009 and T010 and properties T015 to T017 can run in parallel
- Within each story, tests marked [P] can run in parallel with each other
- Front-end tasks (T045, T046, T105) can run in parallel with Java tasks of the same story
- Stories US4 to US7 can be staffed in parallel once US1 is complete

---

## Parallel Example: User Story 1

```bash
# Launch the tests for User Story 1 together:
Task: "Write failing Vitest tests in src/main/js/sharedlink/console-refresh.test.js (T029)"
Task: "Write failing Vitest tests in src/main/js/sharedlink/share-dialog.test.js (T030)"

# Launch independent implementation for User Story 1 together:
Task: "Implement the console auto-refresh in src/main/js/sharedlink/console-refresh.js (T045)"
Task: "Implement the holder page styles in src/main/scss/sharedlink/holder.scss (T047)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Open a link in a private session with no credentials; confirm the fence and Console-only content
5. Demo or merge if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1 (+ US2): create, view, expire and revoke. MVP.
3. US3: downloads with resume and cap (P1 complete)
4. US4 to US7 (P2): related builds, rerun, delivery, management
5. US8 and US9 (P3): automation and kept builds
6. Polish: usage statistics, integration, load and quality gates

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps the task to its user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Additions beyond plan.md's structure list: SharedLinkRunListener.java (T025), SharedLinkRelatedTest.java, SharedLinkManagementTest.java, SharedLinkApiTest.java, SharedLinkJobTab.java, SharedLinkRunAction.java, SharedLinkWebhookChannel tests and the Jelly views. Each is needed to realise a plan requirement that the plan's list does not name.

---

## Data-model citation index

Constrained fields from `data-model.md` and the task that cites each one:

| Entity.field | Constraint | Implementing task(s) |
|---|---|---|
| `SharedLink.id` | 43-char base64url, 32 random bytes | T018, T006 |
| `SharedLink.label` | required, 1 to 120 characters after trim | T027, T031, T125 |
| `SharedLink.sections` | subset of CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN, applicable and allowed | T031, T067, T075, T087, T125 |
| `SharedLink.expiresAt` | null only while kept; within maximum unless kept | T031, T049, T052, T131, T133 |
| `SharedLink.keptSince` | set on kept link, cleared on unmark | T131 |
| `SharedLink.downloadLimit` | 1, 3, 5, 10 or null | T058, T066, T067 |
| `SharedLink.downloadsUsed` | starts at 0, increments once per full file, never exceeds limit | T056, T061 |
| `SharedLink.revokedAt` and `revokedBy` | set on revoke; revoker logged | T051 |
| `SharedLink.transfers` / `Transfer` | one reservation per transfer; released on completion or 10 min idle | T059, T060 |
| `Delivery.channel` | EMAIL, SLACK, TEAMS, MATTERMOST, GOOGLE_CHAT | T096 |
| `Delivery.status` | WAITING_FOR_FINISH, PENDING, DELIVERED, FAILED | T096, T099 |
| `Delivery.attempts` | 0 to 4 | T097 |
| `Delivery.destination` | secret, never logged in full | T095 |
| `Delivery.lastResponseBody` | trimmed to 2 KB | T094 |
| `Delivery.lastStatusCode`, `lastError` | null for I/O failure | T094 |
| `RecentDestinations.webhookUrls` | at most 5, most recent first, private to sharer | T017, T102, T103 |
| `SharedLinkConfiguration.enabled` | default on for new installs, off for upgrades | T014 |
| `SharedLinkConfiguration.maxLifetimeDays` | 1 to 180, default 30 | T014, T119 |
| `SharedLinkConfiguration.sectionsAllowed` | all five on by default | T014, T119 |
| `SharedLinkJobProperty.sharingDisabled` | default false | T015 |
| `SharedLinkFolderProperty.sharingDisabled` | default false, applies to subtree | T016, T118 |

## Format validation

Every task above uses the checklist form `- [ ] Txxx [P?] [USn?] Description with file path`. Setup, Foundational and Polish tasks carry no story label. Every story-phase task carries its story label.
