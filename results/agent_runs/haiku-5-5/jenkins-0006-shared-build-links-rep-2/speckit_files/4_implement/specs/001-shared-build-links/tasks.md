---

description: "Task list for Shared Build Links"

---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md SC-002, SC-003, SC-004, SC-005 and SC-008 call for automated acceptance and integration checks, and plan.md names the test files. Write each story's tests first and confirm they fail before the implementation tasks in that phase.

**Organization**: Tasks are grouped by user story (spec.md order: P1 stories US1 to US4, then P2 stories US5 to US9) so each story can be implemented, tested and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US9)
- Paths are relative to the repository root. Java packages live under `core/src/main/java/jenkins/share/`, Jelly views under `core/src/main/resources/jenkins/share/`, unit tests under `core/src/test/java/jenkins/share/`, integration tests under `test/src/test/java/jenkins/share/`.
- Where a task touches a constrained field, it cites `data-model.md` and the exact `Entity.field`. The canonical rule is in data-model.md; tasks do not copy it.

## Path Conventions

- **Core feature**: `core/src/main/java/jenkins/share/` (package `jenkins.share`), with `delivery/` and `cli/` sub-packages
- **Views and properties**: `core/src/main/resources/jenkins/share/<ClassName>/`
- **Unit tests**: `core/src/test/java/jenkins/share/`
- **Integration tests**: `test/src/test/java/jenkins/share/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the external dependencies and API points that the plan marks "Verify in tasks", and create the package skeleton.

- [ ] T001 Check whether the Mailer plugin is in the bundled plugin list in `war/pom.xml`; if it is not, declare it there so email delivery has the controller's mail settings (research.md Decision 9)
- [X] T002 [P] Create `package-info.java` for `jenkins.share`, `jenkins.share.delivery` and `jenkins.share.cli` in `core/src/main/java/jenkins/share/package-info.java`, `core/src/main/java/jenkins/share/delivery/package-info.java` and `core/src/main/java/jenkins/share/cli/package-info.java`
- [X] T003 Confirm the API points marked "Verify in tasks" in research.md: the `CrumbExclusion` path matching in `core/src/main/java/hudson/security/csrf/CrumbExclusion.java` (Decision 4), the first-install value of `InstallState` in `core/src/main/java/jenkins/install/InstallState.java` (Decision 1), the `ProxyConfiguration` to `java.net.ProxySelector` path in `core/src/main/java/hudson/ProxyConfiguration.java` (Decision 10), and the `RunListener` hooks for completion, abort and deletion (Decisions 2 and 13). Record each finding as a Javadoc note in the class that depends on it

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persisted model, store, configuration, permission and access decision, and the holder route. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add the `Run.SHARE` permission beside `Run.ARTIFACTS` in the `Run.PERMISSIONS` group with `PermissionScope.RUN` in `core/src/main/java/hudson/model/Run.java`, and add its description message key (FR-045, research.md Decision 5)
- [X] T005 [P] Create `core/src/main/java/jenkins/share/ShareLink.java` with the persisted link record, its fields `ShareLink.id`, `ShareLink.label`, `ShareLink.jobFullName`, `ShareLink.buildNumber`, `ShareLink.sections`, `ShareLink.creatorId`, `ShareLink.creatorName`, `ShareLink.createdAt`, `ShareLink.expiresAt`, `ShareLink.lastExtendedAt`, `ShareLink.downloadLimit`, `ShareLink.downloadsCompleted`, `ShareLink.viewCount`, `ShareLink.revokedAt`, `ShareLink.revokedById` and `ShareLink.deliveries` (data-model.md), and the nested `Section` enum (CONSOLE, TESTS, ARTIFACTS, RELATED_BUILDS, RERUN) that backs `ShareLink.sections`
- [X] T006 [P] Create `core/src/main/java/jenkins/share/delivery/DeliveryRecord.java` with the fields `DeliveryRecord.id`, `DeliveryRecord.type`, `DeliveryRecord.destination`, `DeliveryRecord.service`, `DeliveryRecord.status`, `DeliveryRecord.attempts`, `DeliveryRecord.nextAttemptAt`, `DeliveryRecord.lastResponseStatus`, `DeliveryRecord.lastResponseBody`, `DeliveryRecord.lastError` and `DeliveryRecord.sendWhenFinished` (data-model.md)
- [X] T007 Create `core/src/main/java/jenkins/share/ShareLinkStore.java` as a `Saveable` backed by `hudson.XmlFile` at `$JENKINS_HOME/share-links.xml`, with lookup by `ShareLink.id` (unique across the store and never reused), atomic writes, a lock for mutations, and loading at startup so links survive a restart (FR-053, research.md Decision 2). Depends on T005 and T006
- [X] T008 [P] Create `core/src/main/java/jenkins/share/ShareLinkGlobalConfiguration.java` as a `GlobalConfiguration` that stores `Controller settings.enabled`, `Controller settings.maxLifetimeDays`, `Controller settings.sectionAvailable` (all five sections on by default) and `Controller settings.runShareImpliedByRead` (data-model.md). No form UI yet; that is in US4
- [X] T009 [P] Create `core/src/main/java/jenkins/share/ShareLinkInstallDefault.java` to set `Controller settings.enabled` to off for upgraded controllers and on for new installations (FR-048, research.md Decision 1)
- [X] T010 Create `core/src/main/java/jenkins/share/ShareLinks.java` as the feature facade: reads `Controller settings.enabled`, `Controller settings.maxLifetimeDays` and `Controller settings.sectionAvailable`, and applies the `jenkins.share.ShareLinks.enabled` system property override for preview (spec Assumptions). Depends on T008
- [X] T011 [P] Create `core/src/main/java/jenkins/share/ShareLinkJobProperty.java` as a job property holding `Job and folder sharing switch.sharingEnabled` for a job, default on (FR-046, data-model.md)
- [ ] T012 [P] Create `core/src/main/java/jenkins/share/ShareLinkFolderProperty.java` as a folder property holding `Job and folder sharing switch.sharingEnabled` for a folder and everything under it, default on (FR-046, data-model.md)
- [X] T013 Create `core/src/main/java/jenkins/share/ShareLinkPermissions.java` with the Run/Share check, the Item/Read implication gated by `Controller settings.runShareImpliedByRead`, and the rule that anonymous users never hold Run/Share for creating, extending, sharing again or revoking (FR-045, spec Assumptions, research.md Decision 5). Depends on T004 and T010
- [X] T014 Create `core/src/main/java/jenkins/share/ShareLinkAccess.java` with the per-request decision OK, NOT_FOUND or GONE: unknown id is NOT_FOUND; `ShareLink.revokedAt` set, `ShareLink.expiresAt` passed, the feature off, or sharing off for the job or any ancestor folder (`Job and folder sharing switch.sharingEnabled`) is GONE (FR-041, data-model.md "Derived access decision"). Reads the store on every request and never caches (SC-004). Depends on T007, T010, T011 and T012
- [X] T015 [P] Create `core/src/main/java/jenkins/share/ShareLinkEvent.java` and the extension point `core/src/main/java/jenkins/share/ShareLinkListener.java` that audit extensions subscribe to (FR-055, research.md Decision 14)
- [X] T016 Create `core/src/main/java/jenkins/share/ShareLinkRootAction.java` as an `UnprotectedRootAction` with URL name `share`; `getDynamic(id)` runs `ShareLinkAccess` first, returns 404 for NOT_FOUND and 410 for GONE, and runs every holder request under `ACL.as(ACL.SYSTEM2)` (FR-040, FR-042, FR-043, research.md Decision 3). Depends on T014
- [X] T017 [P] Create the "no longer available" page in `core/src/main/resources/jenkins/share/ShareLinkRootAction/gone.jelly` (text "This link is no longer available.") and the standard not-found response for unknown ids (FR-041)
- [X] T018 [P] Write the foundational unit tests `core/src/test/java/jenkins/share/ShareLinkAccessTest.java` covering NOT_FOUND, GONE for revoked, expired, feature off, job off and folder off, and OK, and `core/src/test/java/jenkins/share/ShareLinkStoreTest.java` covering restart survival (FR-053) and `ShareLink.id` lookup. Run after T007 and T014 land

**Checkpoint**: Foundation ready. Access decisions, store and holder route exist. User story work can begin.

---

## Phase 3: User Story 1 - Share a build with an outsider through a link (Priority: P1) 🎯 MVP

**Goal**: A user with Run/Share creates a labelled, expiring, unguessable link from the build page. An outsider with no account opens it and sees the Summary and only the chosen sections.

**Independent Test**: Sign in as a user who can see a build, create a link with Console and Artifacts selected and a 7-day lifetime, then open the returned URL with no Jenkins session. The Summary, Console and Artifacts are visible; nothing else on the controller is reachable.

### Tests for User Story 1 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [X] T019 [P] [US1] Write the creation policy unit tests in `core/src/test/java/jenkins/share/ShareLinkServiceTest.java`: blank or over-200-character `ShareLink.label` refused; a section that does not apply or is off controller-wide is refused with an error naming it (FR-005); lifetime above `Controller settings.maxLifetimeDays` refused; `ShareLink.id` has at least 256 bits of randomness (FR-008)
- [ ] T020 [P] [US1] Write `test/src/test/java/jenkins/share/ShareLinkCreateIT.java` with `JenkinsRule` and `WebClient`: a signed-in user with Run/Share creates a link, the URL opens with no session and shows only Summary, Console and Artifacts (SC-002, SC-003); a user without Run/Share gets 403 and no Share action (US1 scenario 3)

### Implementation for User Story 1

- [X] T021 [US1] Create `core/src/main/java/jenkins/share/ShareLinkService.java` with `create()`: validates `ShareLink.label` (required, trimmed, max 200), generates `ShareLink.id` from a 256-bit `SecureRandom` source, sets `ShareLink.jobFullName`, `ShareLink.buildNumber`, `ShareLink.sections` (checked against `Controller settings.sectionAvailable` and against whether each section applies to the build), `ShareLink.creatorId`, `ShareLink.creatorName`, `ShareLink.createdAt` and `ShareLink.expiresAt` (checked against `Controller settings.maxLifetimeDays`), refuses anonymous callers, logs at INFO and publishes `ShareLinkEvent` (FR-049, FR-055). Depends on T007, T010, T013 and T015
- [X] T022 [P] [US1] Create the share dialog and sharer strings in `core/src/main/resources/jenkins/share/Messages.properties` and the matching `core/src/main/java/jenkins/share/Messages.java`
- [X] T023 [US1] Create `core/src/main/java/jenkins/share/ShareLinkBuildAction.java` as a `TransientActionFactory<Run>` that adds the Share action to the sidebar and overflow menu for users with Run/Share (FR-001), and a POST `share-links/create` handler that returns 201 with the URL `<root URL>/share/<id>/` (FR-003). Depends on T021
- [ ] T024 [US1] Create `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly` as the share dialog: required label, section checkboxes (Summary always included) that grey out and explain each section that does not apply (FR-002, FR-004), lifetime choices 1, 7, 14 or 30 days or a custom expiry date, a Copy control on success, and the list of live links on the build (FR-035). Depends on T023
- [X] T025 [US1] Create `core/src/main/java/jenkins/share/ShareLinkPage.java` as the holder page model for the Summary: job display name, build display name and number, result, start time, duration, description and causes (FR-009)
- [ ] T026 [US1] Create `core/src/main/resources/jenkins/share/ShareLinkRootAction/layout.jelly` and `core/src/main/resources/jenkins/share/ShareLinkRootAction/index.jelly` for the holder Summary page with no login prompt, sidebar, breadcrumb or search box (FR-009). Depends on T016 and T025
- [X] T027 [US1] Connect `ShareLinkRootAction.java` so the holder index renders `ShareLinkPage` for a live link (FR-009, US1 scenario 2). Depends on T016, T025 and T026

**Checkpoint**: User Story 1 is functional. A sharer creates a link and an outsider opens it with the Summary only.

---

## Phase 4: User Story 2 - Link holders view and download a build (Priority: P1)

**Goal**: A holder reads the build's console (with plain-text download), test results and per-case pages, and downloads artifacts under their original file names with resumable range requests. The JSON representation matches the page.

**Independent Test**: Create a link with Console, Tests and Artifacts for a build with test results and a large artifact. Open it without signing in, read the console and a test case page, interrupt an artifact download, then resume it with a range request. The download completes with its original file name.

**Dependency**: The end-to-end test uses the creation path from US1.

### Tests for User Story 2 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T028 [P] [US2] Write `test/src/test/java/jenkins/share/ShareLinkHolderViewIT.java` (new file, not listed in plan.md) covering: console HTML and `console/text` attachment named `console-<job>-<number>.txt`; `tests/` and `tests/<case>/` with 404 for an unknown case; artifact download with original name and `Range: bytes=N-` resume; the JSON at `api/json` with no `tests`, `relatedBuilds` or `rerun` keys when those sections are not on the link (FR-011); 404 for `tests/` and `related/` when not on the link (SC-003)

### Implementation for User Story 2

- [X] T029 [US2] Add section gating to `core/src/main/java/jenkins/share/ShareLinkRootAction.java`: a single check that returns 404 for any section route that the link does not include, applied before any content is rendered (SC-003, FR-042). Depends on T016 and T027
- [X] T030 [US2] Add the console route to `core/src/main/java/jenkins/share/ShareLinkRootAction.java` and the view `core/src/main/resources/jenkins/share/ShareLinkRootAction/console.jelly`, rendering full console output with the same annotations and masking as the build page through `ConsoleAnnotator` and `ExtendedReadRedaction` under `ACL.SYSTEM2` (FR-012, US2 scenario 1)
- [X] T031 [US2] Add the plain-text console download at `console/text` in `core/src/main/java/jenkins/share/ShareLinkRootAction.java`, served as an attachment named `console-<job>-<number>.txt` (FR-012)
- [X] T032 [US2] Make `core/src/main/resources/jenkins/share/ShareLinkRootAction/console.jelly` refresh the console about every 5 seconds while the build runs, and stop refreshing once it finishes (FR-010, US2 scenario 4)
- [X] T033 [P] [US2] Create `core/src/main/resources/jenkins/share/ShareLinkRootAction/tests.jelly` for the results summary and `core/src/main/resources/jenkins/share/ShareLinkRootAction/testCase.jelly` for per-case pages, and add the `tests/` and `tests/<case>/` routes in `core/src/main/java/jenkins/share/ShareLinkRootAction.java`; unknown case returns 404 (FR-013). Depends on T029
- [X] T034 [US2] Add the artifact list at `artifacts/` (`core/src/main/resources/jenkins/share/ShareLinkRootAction/artifacts.jelly`) and the file route `artifacts/<path>` in `core/src/main/java/jenkins/share/ShareLinkRootAction.java`, serving each file under its original name with single-range `Range: bytes=N-` support (FR-019, contracts/holder-http.md). The download limit is added in US9. Depends on T029
- [X] T035 [US2] Create `core/src/main/java/jenkins/share/ShareLinkApi.java` for `/share/<id>/api/json`, produced from `ShareLinkPage` so it cannot disagree with the HTML page, with keys for sections not on the link omitted rather than null (FR-011, contracts/holder-http.md JSON shape). Depends on T025
- [X] T036 [US2] Extend `core/src/main/java/jenkins/share/ShareLinkPage.java` with the console, tests and artifacts section models, populated only for sections the link includes, and with `result` null while the build is running (FR-009, FR-010). Depends on T025

**Checkpoint**: User Story 2 works. A holder with no account reads and downloads the sections the link includes.

---

## Phase 5: User Story 3 - Links stop working when revoked, expired or switched off (Priority: P1)

**Goal**: A link stops on the holder's next request after revocation, expiry, a job or folder switch-off, or a controller-wide switch-off. Links are never deleted by a switch.

**Independent Test**: Create a link, confirm it opens, revoke it, and confirm the next request is refused. Create a 1-day link and confirm it is refused after expiry. Turn sharing off for its job, confirm refusal, turn it back on, and confirm access returns.

### Tests for User Story 3 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T037 [P] [US3] Write `test/src/test/java/jenkins/share/ShareLinkRevokeIT.java` with `JenkinsRule` and `WebClient`: revoke then next request gets 410 (SC-004); expiry in the past gets 410; job switch off gets 410 and switch on restores access without deleting the link; folder switch off inherited by the job; controller feature off gets 410 and on restores it; unknown id gets 404 (US3 scenario 5)

### Implementation for User Story 3

- [X] T038 [US3] Add `revoke()` to `core/src/main/java/jenkins/share/ShareLinkService.java`: allowed for the creator with Run/Share, for Job/Configure on the job, and for Overall/Administer; sets `ShareLink.revokedAt` and `ShareLink.revokedById`; the link is not deleted; logs and publishes `ShareLinkEvent` (FR-038, FR-039, FR-055). Depends on T021
- [X] T039 [US3] Add the POST `share-links/<id>/revoke` handler and the Revoke action in the live-link list to `core/src/main/java/jenkins/share/ShareLinkBuildAction.java` and `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly` (FR-035, contracts/sharer-and-admin-api.md). Depends on T038 and T024
- [X] T040 [P] [US3] Create the job sharing switch in `core/src/main/resources/jenkins/share/ShareLinkJobProperty/config.jelly`, shown under the job configuration for users with Job/Configure (FR-046)
- [ ] T041 [P] [US3] Create the folder sharing switch in `core/src/main/resources/jenkins/share/ShareLinkFolderProperty/config.jelly`, shown under the folder configuration and applying to every job under the folder (FR-046)

**Checkpoint**: User Story 3 works. Revocation, expiry and switches refuse the holder on the next request, and switch-offs are reversible.

---

## Phase 6: User Story 4 - Administrators set limits and turn the feature on or off (Priority: P1)

**Goal**: An administrator turns the feature on or off, sets the maximum lifetime (default 30, range 1 to 180), turns sections off controller-wide, filters every link on the controller and revokes them in bulk.

**Independent Test**: Set the maximum lifetime to 14 days and confirm the share dialog offers nothing above 14 days. Disable Re-run controller-wide and confirm it is not offered. Open the administration page, filter by job, select several links and revoke them in bulk.

### Tests for User Story 4 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T042 [P] [US4] Write `test/src/test/java/jenkins/share/ShareLinkManagementIT.java` with `JenkinsRule` and `WebClient`: non-administrator gets refused on `/manage/share-links/` (US4 scenario 4); bulk revoke revokes only the selected links and they stop on the next request (US4 scenario 3); the maximum lifetime setting is enforced on create and extend (US4 scenario 1)

### Implementation for User Story 4

- [X] T043 [US4] Create `core/src/main/resources/jenkins/share/ShareLinkGlobalConfiguration/config.jelly` for the global section: enable switch, maximum lifetime (1 to 180 days, default 30) with validation, per-section switches for Console, Tests, Artifacts, Related builds and Re-run, and the Run/Share implication from Item/Read (FR-047, FR-045). Depends on T008
- [X] T044 [US4] Create `core/src/main/java/jenkins/share/ShareLinkManagementLink.java` as a `ManagementLink` at `manage/share-links/`, restricted to Overall/Administer, with filters by job, sharer and expiry and a bulk revoke POST (FR-037). Depends on T038
- [X] T045 [US4] Create `core/src/main/resources/jenkins/share/ShareLinkManagementLink/index.jelly` listing every link with filters and checkboxes for bulk revoke (FR-037). Depends on T044
- [X] T046 [US4] Add `revokeAll()` to `core/src/main/java/jenkins/share/ShareLinkService.java` for the bulk revoke, applying the same authorization as `revoke()` per link (FR-038, US4 scenario 3). Depends on T038
- [ ] T047 [US4] Make the share dialog in `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly` offer only lifetimes up to `Controller settings.maxLifetimeDays` and hide sections turned off by `Controller settings.sectionAvailable` (US4 scenarios 1 and 2, FR-047). Depends on T024 and T043

**Checkpoint**: All P1 stories are complete. The feature can be shared, consumed, revoked and administered.

---

## Phase 7: User Story 5 - Holders re-run a build with edited parameters (Priority: P2)

**Goal**: A holder with Re-run on can change string and choice parameters and queue a new build of the same job. The new build records that it came through the link.

**Independent Test**: Share a parameterised failed build with Re-run on. As the holder, change a choice parameter, press Run again, and confirm a new build is queued with the changed value and a cause naming the link's label and sharer.

**Dependency**: Requires the holder page from US2 and the share dialog from US1.

### Tests for User Story 5 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T048 [P] [US5] Write `test/src/test/java/jenkins/share/ShareLinkRerunIT.java`: string and choice edits applied; other parameter types keep the shared build's values; the cause text `Started through shared link '<label>' (created by <sharer>)` appears on the normal build page (FR-025); POST without a crumb is accepted only on the run-again path of a link with Re-run on (FR-044); a link without Re-run, or a disabled job, is refused (FR-027); a queue refusal records no build (edge case)

### Implementation for User Story 5

- [X] T049 [P] [US5] Create `core/src/main/java/jenkins/share/ShareLinkCause.java` as a `Cause` whose short description reads `Started through shared link '<label>' (created by <sharer>)`, using `ShareLink.label` and `ShareLink.creatorName` (FR-025)
- [X] T050 [P] [US5] Create `core/src/main/java/jenkins/share/ShareLinkCrumbExclusion.java` as a `CrumbExclusion` that matches only the POST `/share/<id>/run-again/` path and nothing else (FR-044, research.md Decision 4)
- [X] T051 [US5] Create `core/src/main/java/jenkins/share/ShareLinkRunAgain.java`: checks `ShareLinkAccess`, the Re-run section on the link, and that the job is enabled and buildable (FR-027); applies holder edits only to string and choice parameters and keeps other values from the shared build (FR-024); queues through `ParameterizedJobMixIn.scheduleBuild2` under `ACL.SYSTEM2` with `ShareLinkCause` (FR-025); on refusal, records nothing and returns the reason. Cites `ShareLink.jobFullName` and `ShareLink.buildNumber`. Depends on T049 and T050
- [X] T052 [US5] Add the POST `run-again/` route and the GET `run-again/status/<number>` route to `core/src/main/java/jenkins/share/ShareLinkRootAction.java` (FR-023, FR-026). Depends on T051
- [X] T053 [P] [US5] Create `core/src/main/resources/jenkins/share/ShareLinkRootAction/runAgain.jelly` for the Run again button and parameter fields, and `core/src/main/resources/jenkins/share/ShareLinkRootAction/runAgainStatus.jelly` showing the new build's number and result until the holder leaves (FR-023, FR-026). Hide the button when the link lacks Re-run (US5 scenario 5)
- [ ] T054 [US5] Make `core/src/main/java/jenkins/share/ShareLinkService.java` grey out Re-run when the job is disabled or cannot be built, at share and at create (FR-004, US5 scenario 5). Depends on T021

**Checkpoint**: User Story 5 works. A holder can retry a run with edited parameters and the build records the link.

---

## Phase 8: User Story 6 - Holders follow related builds (Priority: P2)

**Goal**: With Related builds on, a holder sees the upstream chain and the downstream builds, and can open each related build under the same link.

**Independent Test**: Create a release build that triggers a compliance build and a later deploy build. Share the release build with Related builds on. Open the link, see both related builds, open the compliance build's page at its own URL and follow its related list.

**Dependency**: Requires the holder page from US2.

### Tests for User Story 6 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T055 [P] [US6] Write `core/src/test/java/jenkins/share/ShareLinkRelatedBuildsTest.java` for the upstream and downstream walks with cycles, each related build listed once and the walk terminating, and builds in jobs with sharing off excluded (spec edge cases, US6 scenario 5)
- [ ] T056 [P] [US6] Write `test/src/test/java/jenkins/share/ShareLinkRelatedIT.java` (new file, not listed in plan.md): related list and pages under `related/<job full name>/<number>/`; each related page has Summary, Console and Tests only as the link includes, and never Artifacts, downloads or Run again (FR-016); a build scheduled after link creation appears on the next view (FR-018); 410 for a related build whose job has sharing off

### Implementation for User Story 6

- [X] T057 [US6] Create `core/src/main/java/jenkins/share/ShareLinkRelatedBuilds.java` to walk upstream through `Cause.UpstreamCause` and downstream by reversing that relation, with a visited set of (job full name, build number), computed on each page view and never stored (FR-014, FR-018, research.md Decision 7)
- [X] T058 [US6] Add the `related/` list route and the `related/<job full name>/<number>/` page to `core/src/main/java/jenkins/share/ShareLinkRootAction.java`; a related page reuses `ShareLinkPage` with the link's Console and Tests only and has its own related list (FR-015, FR-016, FR-017). Depends on T029 and T057
- [X] T059 [P] [US6] Create `core/src/main/resources/jenkins/share/ShareLinkRootAction/related.jelly` showing each upstream and downstream build with job name, build number and result (FR-014)
- [X] T060 [US6] Extend `core/src/main/java/jenkins/share/ShareLinkPage.java` with the related-page variant that carries no Artifacts, download or Run again content (FR-016). Depends on T036
- [ ] T061 [US6] Make `core/src/main/java/jenkins/share/ShareLinkService.java` grey out Related builds when the build has no upstream or downstream builds (FR-004). Depends on T021

**Checkpoint**: User Story 6 works. Holders can follow the chain in both directions.

---

## Phase 9: User Story 7 - Send a link through email or chat (Priority: P2)

**Goal**: A sharer sends the link by email or to a chat channel (Slack, Teams, Mattermost, Google Chat), tests the webhook first, and can ask for delivery when a running build finishes. Failed deliveries retry at 1, 5 and 15 minutes.

**Independent Test**: Enter a webhook URL, press Send test, and see the service's status and body. Send a real link to a test channel and see the card. Create a link for a running build with Send when finished ticked and confirm the card is posted after the build completes.

**Dependency**: Requires the share dialog from US1 and the link list from US3.

### Tests for User Story 7 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [X] T062 [P] [US7] Write `core/src/test/java/jenkins/share/delivery/ShareLinkDeliveryServiceTest.java`: retries at 1, 5 and 15 minutes after the first failure; FAILED after the fourth attempt (`DeliveryRecord.attempts` reaches 4); a SENT record is never sent again; one WAITING record per link per destination (data-model.md)
- [ ] T063 [P] [US7] Write `core/src/test/java/jenkins/share/delivery/ShareLinkChatSenderTest.java` against a local HTTP server: redirects followed to the final destination; a 30-second timeout; the status and body returned exactly as received (SC-008); only `https` accepted
- [ ] T064 [P] [US7] Write `test/src/test/java/jenkins/share/ShareLinkDeliveryIT.java`: Send test shows the service's status and body; an invalid webhook shows the service's error text unchanged; email with mail not configured says so and does not report success (FR-028); Send when finished posts once after the build completes or is aborted (US7 scenario 4)

### Implementation for User Story 7

- [X] T065 [US7] Create `core/src/main/java/jenkins/share/delivery/ShareLinkDeliveryService.java` to record attempts, schedule retries from `DeliveryRecord.nextAttemptAt`, move `DeliveryRecord.status` through WAITING, PENDING, SENT and FAILED, set `DeliveryRecord.lastError`, and record deliveries on `ShareLink.deliveries` (FR-033, data-model.md "DeliveryRecord"). Depends on T006 and T007
- [X] T066 [US7] Create `core/src/main/java/jenkins/share/delivery/ShareLinkDeliveryWork.java` as a `PeriodicWork` (about every 30 seconds) that sends due PENDING attempts from `DeliveryRecord.nextAttemptAt`, so a restart neither loses nor repeats a send (FR-033, research.md Decision 11). Depends on T065
- [ ] T067 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/ShareLinkEmailSender.java` to send one message per delivery to each address in `DeliveryRecord.destination` through the Mailer plugin's configured settings; when mail is not configured, set `DeliveryRecord.status` to FAILED with "Mail is not configured on this controller." (FR-028)
- [X] T068 [P] [US7] Create `core/src/main/java/jenkins/share/delivery/ShareLinkChatFormat.java` with the Slack, Teams, Mattermost and Google Chat payloads for `DeliveryRecord.service`, the sample test message, and JSON and Markdown escaping (contracts/delivery-payloads.md)
- [X] T069 [US7] Create `core/src/main/java/jenkins/share/delivery/ShareLinkChatSender.java` with `java.net.http.HttpClient`: `Redirect.NORMAL`, a `ProxySelector` from `Jenkins.getProxy()`, a 30-second timeout per post, `https` only, and the response returned unchanged in `DeliveryRecord.lastResponseStatus` and `DeliveryRecord.lastResponseBody`; logs only the host and service in `DeliveryRecord.destination` (FR-034, FR-030, research.md Decision 10). Depends on T068
- [X] T070 [US7] Create `core/src/main/java/jenkins/share/delivery/ShareLinkRecentDestinations.java` as a `UserProperty` storing `RecentDestinations.webhookUrls`, the five most recent distinct `https` URLs, most recent first, visible only to `RecentDestinations.userId` (FR-031, FR-054, research.md Decision 12)
- [X] T071 [US7] Add the POST `deliver` route, the POST `webhook/test` route (which records no delivery and is not counted in recent destinations) and the GET `recent-destinations` route to `core/src/main/java/jenkins/share/ShareLinkBuildAction.java` (contracts/sharer-and-admin-api.md). Depends on T065, T067, T069 and T070
- [X] T072 [US7] Add the delivery section to `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly`: email recipients, webhook URL and service, Send test with the status and body shown, the recent-webhook dropdown, and the Send when finished option for a running build (FR-028, FR-029, FR-030, FR-031, FR-032). Depends on T071
- [X] T073 [US7] Create `core/src/main/java/jenkins/share/ShareLinkListeners.java` with the `RunListener` that moves WAITING deliveries to PENDING when the build completes or is aborted, under the store lock, so each is sent once (FR-032, research.md Decision 13). Depends on T065
- [ ] T074 [US7] Show the last failure and its retry state for each delivery in the live-link list in `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly`, so a FAILED delivery stays visible after the final retry (FR-033). Depends on T072

**Checkpoint**: User Story 7 works. Links can be sent by email or chat, and failures are retried and shown.

---

## Phase 10: User Story 8 - Sharers and job owners manage links (Priority: P2)

**Goal**: A sharer extends their own link, shares the same build again under a new label, and sees the live links on the build. A job owner sees the job's Shared links tab and revokes any link for the job.

**Independent Test**: Create a link, extend it, duplicate it under another label, and revoke the original. As a job owner, open the Shared links tab, see the links and revoke one.

**Dependency**: Requires the share dialog from US1 and the revoke path from US3.

### Tests for User Story 8 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T075 [US8] Add the extend and share-again rules to `core/src/test/java/jenkins/share/ShareLinkServiceTest.java`: extend only by the creator with Run/Share, never earlier and never past `Controller settings.maxLifetimeDays` counted from today (FR-006, FR-049); share again creates a new `ShareLink.id` with a new `ShareLink.label` and leaves the original unchanged (FR-007); no extension after expiry
- [ ] T076 [US8] Add the job tab permission test to `test/src/test/java/jenkins/share/ShareLinkManagementIT.java`: the Shared links tab is visible to Job/Configure and not to others; revoke from the tab works; a sharer without Job/Configure cannot revoke someone else's link (US8 scenario 3)

### Implementation for User Story 8

- [X] T077 [US8] Add `extend()` and `shareAgain()` to `core/src/main/java/jenkins/share/ShareLinkService.java`: `extend()` moves `ShareLink.expiresAt` later within the maximum counted from today and sets `ShareLink.lastExtendedAt`; `shareAgain()` creates a new link with a new `ShareLink.id` and `ShareLink.label`; the creator (`ShareLink.creatorId`) must still hold Run/Share (FR-006, FR-007, data-model.md). Depends on T021
- [X] T078 [US8] Add the POST extend and share-again routes to `core/src/main/java/jenkins/share/ShareLinkBuildAction.java` and the extend and share-again controls to `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly` (US8 scenarios 1 and 2). Depends on T077 and T039
- [X] T079 [P] [US8] Create `core/src/main/java/jenkins/share/ShareLinkJobAction.java` as the job's Shared links tab, visible to Job/Configure (FR-036)
- [X] T080 [US8] Create `core/src/main/resources/jenkins/share/ShareLinkJobAction/index.jelly` listing the job's live links with label, sharer, sections, expiry and downloads used, and a Revoke action on each (FR-036, US8 scenario 4). Depends on T079 and T038

**Checkpoint**: User Story 8 works. Sharers and job owners manage links.

---

## Phase 11: User Story 9 - Download limits (Priority: P2)

**Goal**: A sharer caps the Artifacts section at 1, 3, 5 or 10 completed downloads. Once the cap is used up, artifacts are refused while the other sections keep working. The count never exceeds the cap, including with concurrent or resumed downloads.

**Independent Test**: Create a link with Artifacts on and a limit of 3. Download a 1 GB file three times, including one interrupted and resumed. Confirm the fourth attempt is refused with the stated message while Console remains readable.

**Dependency**: Requires the artifact route from US2.

### Tests for User Story 9 ⚠️

> **Write these tests first and confirm they fail before implementing**

- [ ] T081 [P] [US9] Write `core/src/test/java/jenkins/share/ShareLinkDownloadsTest.java` with multi-threaded tests: concurrent reservations never let `ShareLink.downloadsCompleted` plus active reservations exceed `ShareLink.downloadLimit` (SC-005, FR-021); a resumed download counts once; an abandoned download, or one idle for 10 minutes, does not increase the count
- [ ] T082 [P] [US9] Write `test/src/test/java/jenkins/share/ShareLinkDownloadIT.java`: the fourth attempt returns 403 with "This link's downloads have been used. Ask the sender for a new link." (FR-022); Console, Tests and Summary keep working after the limit (US9 scenario 4); a limit above 10 or a limit without Artifacts is refused

### Implementation for User Story 9

- [X] T083 [US9] Create `core/src/main/java/jenkins/share/ShareLinkDownloads.java` with the reservation model: reserve only when `ShareLink.downloadsCompleted` plus active reservations is below `ShareLink.downloadLimit`; a `Range` request whose offset equals the open reservation's `DownloadReservation.bytesDelivered` continues it; commit when `DownloadReservation.bytesDelivered` equals `DownloadReservation.contentLength`; release on abandonment, I/O error, or `DownloadReservation.lastActivityAt` idle for 10 minutes; reservations are held in memory with `DownloadReservation.linkId` and `DownloadReservation.artifactPath` (FR-021, research.md Decision 6)
- [X] T084 [US9] Wire `core/src/main/java/jenkins/share/ShareLinkDownloads.java` into the artifact route in `core/src/main/java/jenkins/share/ShareLinkRootAction.java`, returning 403 with the FR-022 message when the limit is used up, and saving `ShareLink.downloadsCompleted` through `ShareLinkStore` on commit. Depends on T034 and T083
- [ ] T085 [US9] Show the used-up message in the Artifacts section in `core/src/main/resources/jenkins/share/ShareLinkRootAction/artifacts.jelly`, leaving the other sections unchanged (FR-022). Depends on T084
- [X] T086 [US9] Add `downloadsRemaining` to `core/src/main/java/jenkins/share/ShareLinkApi.java` only when `ShareLink.downloadLimit` is set and ARTIFACTS is on the link (contracts/holder-http.md). Depends on T035 and T083
- [X] T087 [US9] Add the download limit selector (1, 3, 5, 10 or unlimited, default unlimited) to `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly`, and validate `ShareLink.downloadLimit` in `core/src/main/java/jenkins/share/ShareLinkService.java` so it is only set with ARTIFACTS (FR-020). Depends on T024 and T021

**Checkpoint**: User Story 9 works. Download caps hold under concurrency and resume.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Caching, controller lifecycle, keep-forever builds, view counts, telemetry, and validation.

- [X] T088 [P] Write `core/src/test/java/jenkins/share/ShareLinkCacheTest.java`: finished-build HTML and JSON cached for 10 minutes and shared by links with the same section set; running builds never cached (FR-058)
- [X] T089 [P] Create `core/src/main/java/jenkins/share/ShareLinkCache.java` as a Guava cache with `expireAfterWrite(10, MINUTES)`, keyed by `ShareLink.jobFullName`, `ShareLink.buildNumber`, the `ShareLink.sections` set and the format, never written for a running build (FR-058, research.md Decision 8)
- [ ] T090 Wire `ShareLinkCache` into the holder HTML in `core/src/main/java/jenkins/share/ShareLinkRootAction.java` and the JSON in `core/src/main/java/jenkins/share/ShareLinkApi.java`. Depends on T089, T027 and T035
- [ ] T091 Count holder page views in `ShareLink.viewCount` in `core/src/main/java/jenkins/share/ShareLinkRootAction.java`, log them at FINE, and show the count on the live-link list in `core/src/main/resources/jenkins/share/ShareLinkBuildAction/index.jelly` (FR-056). Reloading does not consume a download (edge case)
- [X] T092 Add the ItemListener to `core/src/main/java/jenkins/share/ShareLinkListeners.java`: on job or build deletion remove the links (`ShareLink.jobFullName`, `ShareLink.buildNumber`); on job rename or move update `ShareLink.jobFullName` so links keep working (FR-051, FR-052, research.md Decision 2). Depends on T073
- [X] T093 Handle keep-forever builds in `core/src/main/java/jenkins/share/ShareLinkListeners.java`: while a build is kept, `ShareLink.expiresAt` is null; when unmarked, set `ShareLink.expiresAt` to now plus `Controller settings.maxLifetimeDays` and update `ShareLink.lastExtendedAt` (FR-050, data-model.md "Kept builds"). Depends on T092
- [X] T094 [P] Create `core/src/main/java/jenkins/share/ShareLinkTelemetry.java` to report weekly link count, sections chosen, delivery type and share of links opened, only when the existing opt-in usage statistics are enabled and with no user, job or controller identifiers (FR-057, research.md Decision 14, verify the core extension point in tasks T003)
- [X] T095 Run the unit tests with `mvn -pl core test -Dtest='jenkins.share.**.*Test'` and fix failures
- [ ] T096 Run the integration tests with `mvn -pl test verify -Dit.test='jenkins.share.*IT'` and fix failures
- [ ] T097 Run `specs/001-shared-build-links/quickstart.md` sections 1 to 11 on a local controller and record results; run section 12 (SC-007 load check) as a manual benchmark

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; starts immediately
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 11)**: Each depends on Foundational. Priority order is US1, US2, US3, US4 (P1) then US5 to US9 (P2)
- **Polish (Final Phase)**: Depends on the user stories it wires into (US2 holder pages, US7 delivery, US9 downloads)

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency. Provides the creation path used in tests by later stories
- **US2 (P1)**: After Foundational. Its end-to-end test uses the creation path from US1
- **US3 (P1)**: After Foundational. Its end-to-end test uses the creation path from US1
- **US4 (P1)**: After Foundational. Its dialog changes depend on US1
- **US5 (P2)**: Depends on US2 (holder page) and US1 (dialog)
- **US6 (P2)**: Depends on US2 (holder page)
- **US7 (P2)**: Depends on US1 (dialog) and US3 (link list)
- **US8 (P2)**: Depends on US1 (dialog) and US3 (revoke)
- **US9 (P2)**: Depends on US2 (artifact route)

Where two phases edit the same file (for example `ShareLinkService.java`, `ShareLinkRootAction.java`, `ShareLinkBuildAction/index.jelly`), the later phase follows the earlier one. Those tasks are not marked [P].

### Within Each User Story

- Tests come first and must fail before implementation
- Models before services
- Services before routes and views
- Core implementation before integration

### Parallel Opportunities

- Setup: T002 runs alongside T001 and T003
- Foundational: T005, T006, T008, T009, T011, T012, T015, T017 and T018 run in parallel once their inputs exist
- Each story's test files (T019, T020, T028, T037, T042, T048, T055, T056, T062 to T064, T081, T082) run in parallel with each other
- Within a story, tasks marked [P] touch different files and can run together

### Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "T019 creation policy unit tests in core/src/test/java/jenkins/share/ShareLinkServiceTest.java"
Task: "T020 creation integration test in test/src/test/java/jenkins/share/ShareLinkCreateIT.java"

# Then the independent strings file:
Task: "T022 strings in core/src/main/resources/jenkins/share/Messages.properties"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create a link, open it with no session, check that only the Summary is visible
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: sharer creates a link, holder sees Summary (MVP)
3. US2 and US3: holders read and download; revocation and switches work
4. US4: administrator controls
5. US5 to US9 (P2): re-run, related builds, delivery, management, download limits
6. Polish: cache, lifecycle, telemetry, validation

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- The `[Story]` label maps each task to its user story for traceability
- Setup, Foundational and Polish tasks have no story label, as the format requires
- Tests in the story phases are written first and must fail before the implementation is merged
- **Decisions made without a user to answer** (for review):
  1. Tests are included in each story phase, because spec.md SC-002 to SC-005 and SC-008 call for automated acceptance checks and plan.md names the test files.
  2. Two integration test files are not in plan.md's list: `ShareLinkHolderViewIT.java` (US2, console, tests, artifacts and JSON) and `ShareLinkRelatedIT.java` (US6, related pages). They follow the plan's `*IT.java` convention and cover acceptance scenarios that plan.md's list leaves uncovered.
  3. Stories are ordered by spec.md priority (P1 then P2), keeping spec order within each priority.
  4. Download counting follows FR-021 and the US9 test (each completed download counts once; a resumed download counts once in total), as plan.md Decision 3 records.
  5. Release number and default-on rule: tasks use install state (T009) and do not hard-code a version. The PM must confirm the release number (research.md Decision 1).
  6. The anonymous-user rule (anonymous users cannot create, extend, share again or revoke links) is implemented in `ShareLinkPermissions` (T013) pending PM confirmation (spec Assumptions).
