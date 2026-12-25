# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing and Constitution Check) requires tests for every behaviour change and negative tests for security-sensitive code (permissions, tokens, outbound fetches), and quickstart.md names the automated test entry points.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Constrained-field citations**: `data-model.md` headings are cited by their class names, as `Entity.field` (for example `CatalogEntry.policy` for the *Catalog Entry* table, `PrivateUpdateSite.tokenParameter` for the *Private Update Site* table, `AuditRecord.type` for the *Audit Record* table).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US8, from spec.md)
- Include exact file paths in descriptions

## Path Conventions

- Core code: `core/src/main/java/jenkins/plugins/catalog/`, plus existing core classes under `core/src/main/java/hudson/model/` and `core/src/main/java/jenkins/util/`
- Views: `core/src/main/resources/jenkins/plugins/catalog/`
- Core unit and `JenkinsRule` tests: `core/src/test/java/jenkins/plugins/catalog/` and `core/src/test/java/hudson/model/`
- Integration and UI tests: `test/src/test/java/jenkins/plugins/catalog/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create the package skeleton with `core/src/main/java/jenkins/plugins/catalog/package-info.java` (package-level Javadoc, `@since TODO`) and the empty view directories `core/src/main/resources/jenkins/plugins/catalog/{requests,sites,queue,window,audit}/` per plan.md Project Structure
- [ ] T002 [P] Create the English message bundle `core/src/main/java/jenkins/plugins/catalog/Messages.properties` with the permission group and feature label keys (R-12, plan.md Project Structure)
- [ ] T003 [P] Record the verified build, test and spotless commands for core and the test module (per `CONTRIBUTING.md`) in `specs/001-plugin-catalog/quickstart.md` section "Prerequisites" and "Automated test entry points", replacing the "verify exact module flags" note

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Define the `Plugins` `PermissionGroup` and the `Plugins/Install` permission (Jenkins scope, implied by `Overall/Administer`, independent of `Overall/Manage`) in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` (R-08, FR-040, FR-041)
- [ ] T005 Add the `PluginCatalog` `RootAction` at `/plugin-catalog` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` with a feature gate that returns 404 on every route while the feature is off (FR-043, FR-044, contracts/web-and-permissions.md)
- [ ] T006 [P] Create the access helper `core/src/main/java/jenkins/plugins/catalog/CatalogAccess.java` with `requireRead`, `requireSystemRead`, `requireInstall` (Plugins/Install or Overall/Administer where the table says so), `requireAdminister`; each throws HTTP 403 with a message and writes no audit record for refusals (contracts/web-and-permissions.md "Refusals", FR-041)
- [ ] T007 [P] Create `core/src/main/java/jenkins/plugins/catalog/VersionPolicy.java` as an enum `PINNED`, `LATEST_PATCH`, `LATEST` (data-model.md `CatalogEntry.policy`)
- [ ] T008 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` with `pluginId`, `policy`, `pinnedVersion`, `notes`, `addedBy`, `addedAt`, `editedBy`, `editedAt`, `requestId`; enforce `CatalogEntry.pinnedVersion` (required when `PINNED`, null otherwise) and keep `CatalogEntry.policy` `LATEST` selectable only when the settings allow it (data-model.md `CatalogEntry.pinnedVersion`, `CatalogEntry.policy`; FR-002, FR-003)
- [ ] T009 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogConfiguration.java` as a `GlobalConfiguration` with `enabled`, `latestEnabled`, `windowCron`, `allowPrivateNetworkPreviews`, defaulting to `CatalogConfiguration.enabled` false, `CatalogConfiguration.latestEnabled` false, `CatalogConfiguration.allowPrivateNetworkPreviews` false, and `windowCron` null (data-model.md `CatalogConfiguration.enabled`, `CatalogConfiguration.latestEnabled`, `CatalogConfiguration.windowCron`, `CatalogConfiguration.allowPrivateNetworkPreviews`; FR-043, FR-024, NFR-005); add `core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/config.jelly` so the toggle appears on Manage Jenkins → Security
- [ ] T010 Create `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java` to load and save `catalog.xml` (entries, settings, `nextRequestId`, `nextQueueId`) with `XmlFile`/XStream, plus `requests/<seq>.xml`, `queue.xml` and `window.xml`, all under `$JENKINS_HOME/plugin-catalog/` with sequential IDs (data-model.md intro and "Catalog Configuration"; plan.md Storage)
- [ ] T011 Create `core/src/main/java/jenkins/plugins/catalog/AuditLog.java`: append-only `audit.jsonl` with one JSON object per line, written with `AuditRecord.type`, `AuditRecord.actor`, `AuditRecord.time` (ISO-8601 instant), `AuditRecord.objectId` and `AuditRecord.detail` (redacted); add a read API for the audit view (data-model.md "Audit Record"; R-09, FR-036, FR-037)
- [ ] T012 [P] Create `core/src/main/java/jenkins/plugins/catalog/RedactedUrl.java` that removes the token query parameter (name from `PrivateUpdateSite.tokenParameter`, default `token`) from any URL before display, log or audit, and is the only path to `QueueEntry.downloadAddress` for output (data-model.md `QueueEntry.downloadAddress`, `PrivateUpdateSite.tokenParameter`; FR-011, FR-033, FR-038)
- [ ] T013 [P] Add `core/src/test/java/jenkins/plugins/catalog/RedactedUrlTest.java` covering removal of the default `token` parameter, a custom parameter name, URLs without a token, and percent-encoded token values (FR-011)
- [ ] T014 [P] Add `core/src/test/java/jenkins/plugins/catalog/AuditLogTest.java` covering append order, the required fields of each `AuditRecord`, and pruning of records older than 400 days (FR-035, FR-036)
- [ ] T015 [P] Add `core/src/test/java/jenkins/plugins/catalog/CatalogStoreTest.java` covering the persistence round-trip of `catalog.xml`, sequence number allocation and reload after restart
- [ ] T016 Add `core/src/test/java/jenkins/plugins/catalog/PluginCatalogGateTest.java` covering: every route returns 404 while the feature is off; with the feature on, a user with only `Overall/Read` receives 403 on every POST route; the refusal writes no audit record (FR-043, FR-044, FR-041)

**Checkpoint**: Foundation ready. Permissions, feature gate, store, audit and URL redaction exist. User story work can now begin.

---

## Phase 3: User Story 1 - Request a plugin and have it installed at the next maintenance window (Priority: P1) 🎯 MVP

**Goal**: A user with only `Overall/Read` files a request for a plugin listed by a registered site; two distinct approvers approve it; an entry and an install action are created; the next window installs the plugin and restarts safely.

**Independent Test**: As a user holding only Overall/Read, file a request for an available plugin; have two approvers approve it; confirm the catalog gains an entry and the queue gains an action; run the window (Apply now) and confirm the plugin is installed and the queue entry shows Installed.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T017 [P] [US1] Add `core/src/test/java/jenkins/plugins/catalog/RequestWorkflowTest.java` covering: two different approvers make the request APPROVED (scenario 2); the same approver approving twice keeps one approval and PENDING (scenario 5); rejection with a comment closes the request as REJECTED with no entry and nothing queued (scenario 4); an approval without a comment on rejection is refused (FR-021)
- [ ] T018 [P] [US1] Add `core/src/test/java/jenkins/plugins/catalog/WindowRunTest.java` with a local update-site fixture: an approved INSTALL installs the plugin and its missing dependencies, the queue entry records the resolved version, site, redacted download address and SHA-256, and a safe restart is requested after the batch (US1 scenario 3, FR-025, FR-029)
- [ ] T019 [P] [US1] Add `test/src/test/java/jenkins/plugins/catalog/RequestToInstallTest.java` as the HtmlUnit end-to-end scenario for the User Story 1 Independent Test

### Implementation for User Story 1

- [ ] T020 [P] [US1] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java` with `id`, `requester`, `pluginId`, `requestedVersion`, `sourceType`, `siteId`, `sourceAddress`, `preview`, `previewStatus`, `justification`, `notes`, `approvals`, `status`, `history`, `rejectionComment`; require `CatalogRequest.justification` non-blank and `CatalogRequest.pluginId` set; `CatalogRequest.siteId` is required when `CatalogRequest.sourceType` is `SITE` (data-model.md `CatalogRequest.pluginId`, `CatalogRequest.justification`, `CatalogRequest.siteId`, `CatalogRequest.sourceType`, `CatalogRequest.status`; FR-014)
- [ ] T021 [P] [US1] Create `core/src/main/java/jenkins/plugins/catalog/Approval.java` with `userId`, `approvedAt`, `artifactSha256` (null for `SITE` requests) (data-model.md `Approval.userId`, `Approval.artifactSha256`; FR-020, FR-022)
- [ ] T022 [P] [US1] Create `core/src/main/java/jenkins/plugins/catalog/QueueEntry.java` with `id`, `pluginId`, `actionType`, `resolvedVersion`, `siteId`, `downloadAddress`, `sha256`, `queuedBy`, `requestId`, `status`, `reason`, `advisoryUrl`, `queuedAt`, `startedAt`, `finishedAt`; `QueueEntry.reason` is required for `FAILED`, `SKIPPED` and `CANCELLED` (data-model.md `QueueEntry.actionType`, `QueueEntry.status`, `QueueEntry.reason`; FR-033)
- [ ] T023 [US1] Create `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java` with file (site-listed plugin and optional version, `CatalogRequest.requestedVersion`), approve (two approvals from two different users; a user holding Plugins/Install or Overall/Administer, `Approval.userId`; repeat approvals ignored) and reject (`CatalogRequest.rejectionComment` required; REJECTED is terminal) (FR-014, FR-020, FR-021; data-model.md status transitions)
- [ ] T024 [US1] On APPROVED, in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java`, create the `CatalogEntry` with policy `LATEST_PATCH` when no version was named or `PINNED` with `CatalogEntry.pinnedVersion` when one was; never create `LATEST`; if an entry exists, queue the approved version as an INSTALL and update a `PINNED` entry's `CatalogEntry.pinnedVersion`, leaving other policies unchanged (data-model.md "Creation on approval"; FR-003, FR-005)
- [ ] T025 [US1] Create `core/src/main/java/jenkins/plugins/catalog/SitePluginLookup.java` that resolves a plugin and version from registered sites using `UpdateCenter.getSites()` order and the first-match `UpdateCenter.getPlugin(artifactId)` rule, returning version, required core, dependencies, active warnings and the site (R-11, FR-008, FR-018)
- [ ] T026 [US1] Build the request preview for `SITE` requests in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java` using `SitePluginLookup`, showing the version that would be installed, dependencies, active security warnings and the site (FR-018; US1 scenario 1)
- [ ] T027 [US1] Implement the edit rule in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java`: justification or notes edits keep approvals; edits to `CatalogRequest.pluginId`, `CatalogRequest.requestedVersion`, `CatalogRequest.sourceAddress` or `CatalogRequest.sourceType` clear all approvals and return status to PENDING; every edit is appended to `history` (FR-019; data-model.md "Edits")
- [ ] T028 [US1] Implement queue operations in `core/src/main/java/jenkins/plugins/catalog/QueueService.java`: enqueue, status transitions per data-model.md "Queue Entry" transitions, supersede older approved requests for the same plugin (the most recently approved wins; the other is CANCELLED with `QueueEntry.reason` "Superseded"), persisted in `queue.xml` (data-model.md `QueueEntry.status`; edge case "Two approved requests", spec Assumptions)
- [ ] T029 [US1] Create `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindow.java` with the single-run lock, `window.xml` run bookkeeping (`lastRunStart`, `lastRunEnd`, `runId`, `lastResult`) and the Apply now entry point; a second run is refused while one is active (data-model.md "Maintenance Window" rules; FR-030)
- [ ] T030 [US1] Create `core/src/main/java/jenkins/plugins/catalog/WindowRun.java` to refresh each enabled site's metadata, resolve each QUEUED INSTALL to a version, build `UpdateCenter.InstallationJob` instances with missing or outdated dependencies, run them as a batch through `UpdateCenter.addJob` and `UpdateCenter.CompleteBatchJob`, and record each result on its `QueueEntry` (R-03, FR-025, FR-028)
- [ ] T031 [US1] Add the safe restart to `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`: after all installs finish, queue `RestartJenkinsJob` in the same way as `doSafeRestart` ("Restart when no jobs are running") (R-04, FR-029)
- [ ] T032 [US1] Add audit records in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java` and `core/src/main/java/jenkins/plugins/catalog/WindowRun.java` for request filed, approved and rejected, action queued, window started and finished, and install result (FR-036; `AuditRecord.type`, `AuditRecord.actor`, `AuditRecord.objectId`)
- [ ] T033 [US1] Add the routes `POST /plugin-catalog/requests/new`, `GET /plugin-catalog/requests/`, `GET /plugin-catalog/requests/{id}/`, `POST /plugin-catalog/requests/{id}/approve`, `POST /plugin-catalog/requests/{id}/reject`, `POST /plugin-catalog/requests/{id}/edit` and `POST /plugin-catalog/window/apply-now` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, each checking the permission in contracts/web-and-permissions.md (Overall/Read to file and edit own; Plugins/Install or Overall/Administer to approve or reject; Overall/Administer for Apply now)
- [ ] T034 [US1] Create the request views `core/src/main/resources/jenkins/plugins/catalog/requests/index.jelly`, `requests/new.jelly` and `requests/detail.jelly` (plugin, version, dependencies, warnings, site, approvals, history; approve and reject forms with a required comment) using Plugin Manager `st:`/`f:` components (FR-018; NFR-004)
- [ ] T035 [US1] Create the queue page `core/src/main/resources/jenkins/plugins/catalog/queue/index.jelly` listing plugin, resolved version, site, redacted download address, SHA-256, queued by, originating request, status and timestamps, visible to Overall/Read (FR-033, FR-034)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. This is the MVP.

---

## Phase 4: User Story 2 - Stewards install and upgrade catalog plugins without administrator rights (Priority: P1)

**Goal**: A Steward (Plugins/Install only) can queue an install or upgrade of a catalog plugin and approve requests, and is refused every Overall/Administer action with nothing changed.

**Independent Test**: Grant a test user only Plugins/Install. Confirm they can queue an upgrade of a catalog plugin and approve a request, and that they are refused when they try to add a catalog entry, change a version policy, change the maintenance window or turn the catalog off.

### Tests for User Story 2 ⚠️

- [ ] T036 [P] [US2] Add `test/src/test/java/jenkins/plugins/catalog/StewardPermissionsTest.java` covering: a Plugins/Install-only user queues an upgrade and approves a request; add entry, edit policy, change window, Apply now and catalog toggle each return 403 with no change to `catalog.xml`; no uninstall or removal action is offered on a catalog plugin (US2 scenarios 1 to 3; FR-041)
- [ ] T037 [P] [US2] Add `core/src/test/java/jenkins/plugins/catalog/CatalogQueueActionTest.java` covering that a Steward's install or upgrade queues an action with `QueueEntry.queuedBy` set to the Steward and that no `QueueEntry.actionType` other than `INSTALL`, `UPGRADE` or `ROLLBACK` can be created from the install route (FR-023)

### Implementation for User Story 2

- [ ] T038 [US2] Add the route `POST /plugin-catalog/entries/{pluginId}/install` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, requiring Plugins/Install, which queues an `UPGRADE` action when the catalog entry has a newer compatible version and an `INSTALL` action otherwise, with `QueueEntry.queuedBy` set to the acting user (FR-023; data-model.md `QueueEntry.actionType`; contracts/web-and-permissions.md)
- [ ] T039 [US2] Ensure Steward refusals in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` for every Overall/Administer route (catalog entries, policies, Latest, window settings, Apply now, catalog on/off, Sites reorder for others) go through `CatalogAccess.requireAdminister` and return 403 without changing state or writing audit records (FR-041; contracts "Refusals")
- [ ] T040 [US2] Update `core/src/main/resources/jenkins/plugins/catalog/index.jelly` (created in US3 as the catalog page) so that an Install or Upgrade control appears only for users with Plugins/Install, and no uninstall or remove control appears for them (US2 scenario 3; FR-041)

**Checkpoint**: At this point, Stewards can run the request and install flow without any Overall/Administer right.

---

## Phase 5: User Story 3 - Administrator turns on the catalog and governs its contents (Priority: P1)

**Goal**: An administrator turns the catalog on (every installed plugin becomes a PINNED entry with no version change), manages entries and their policies, and sets the maintenance window.

**Independent Test**: On a controller with several plugins installed, turn the catalog on and confirm one pinned entry exists per installed plugin with no version change. Then add an entry, change its policy, remove it, and confirm that removing an entry does not uninstall the plugin.

### Tests for User Story 3 ⚠️

- [ ] T041 [P] [US3] Add `core/src/test/java/jenkins/plugins/catalog/CatalogEnableTest.java` covering: enabling creates one `PINNED` `CatalogEntry` per installed plugin at its installed version; no INSTALL, UPGRADE or ROLLBACK is queued and no plugin changes version; `catalog.enabled` is audited with the actor and time (US3 scenarios 1 and 4; FR-001, FR-043)
- [ ] T042 [P] [US3] Add `core/src/test/java/jenkins/plugins/catalog/CatalogEntryManagementTest.java` covering: add rejects a `CatalogEntry.pluginId` not installed and not listed by an enabled site; policy change is audited and takes effect at the next window; removing an entry leaves the plugin installed and cancels its QUEUED actions with `QueueEntry.reason` "Entry removed" (US3 scenarios 2 and 3; FR-004)
- [ ] T043 [P] [US3] Add `core/src/test/java/jenkins/plugins/catalog/MaintenanceWindowScheduleTest.java` covering: a null `windowCron` means no automatic run and Apply now still works; a matching minute runs the window once; an invalid cron expression is rejected; the time zone is the controller's (FR-024; data-model.md `MaintenanceWindow.cron`, `MaintenanceWindow.timeZone`)
- [ ] T044 [P] [US3] Add `core/src/test/java/jenkins/plugins/catalog/LatestPolicyGateTest.java` covering that `LATEST` is refused unless `CatalogConfiguration.latestEnabled` is true and an administrator makes the change, and that no approved request creates a `LATEST` entry (FR-003; data-model.md `CatalogEntry.policy`, `CatalogConfiguration.latestEnabled`)

### Implementation for User Story 3

- [ ] T045 [US3] Create `core/src/main/java/jenkins/plugins/catalog/CatalogService.java` for the catalog rules: enable (create one `PINNED` entry per installed plugin with `CatalogEntry.pinnedVersion` set to the installed version), disable, add, edit and remove entries, with `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.editedBy` and `CatalogEntry.editedAt` set (FR-001, FR-002, FR-004; data-model.md "Creation on enable")
- [ ] T046 [US3] In `core/src/main/java/jenkins/plugins/catalog/CatalogService.java`, make removal delete the entry, leave the plugin installed, and cancel its QUEUED actions with `QueueEntry.reason` "Entry removed"; a RUNNING action for the plugin is recorded as CANCELLED after the run (FR-004; spec Assumptions "Cancelled actions"; data-model.md "Removal")
- [ ] T047 [US3] Enforce in `core/src/main/java/jenkins/plugins/catalog/CatalogService.java` that `CatalogEntry.policy` `LATEST` is selectable only by an administrator with `CatalogConfiguration.latestEnabled` true, and that the `latestEnabled` change is audited (FR-003; data-model.md `CatalogEntry.policy`, `CatalogConfiguration.latestEnabled`)
- [ ] T048 [US3] Add the routes `POST /plugin-catalog/enable`, `POST /plugin-catalog/entries/new`, `POST /plugin-catalog/entries/{pluginId}/edit` and `POST /plugin-catalog/entries/{pluginId}/delete` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, each requiring Overall/Administer (contracts/web-and-permissions.md)
- [ ] T049 [US3] Add the routes `GET /plugin-catalog/window/` and `POST /plugin-catalog/window/settings` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`; settings require Overall/Administer and store `MaintenanceWindow.cron` (copied from `CatalogConfiguration.windowCron`) with `MaintenanceWindow.timeZone` set to the controller's time zone (FR-024; data-model.md "Maintenance Window")
- [ ] T050 [US3] Create `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowScheduler.java` as a `PeriodicWork` that checks once a minute on `jenkins.util.Timer` with `hudson.scheduler.CronTabList` in the controller time zone, runs the window once per matching minute, updates `MaintenanceWindow.nextRun` and `lastRunStart`/`lastRunEnd`, and stays inactive when the feature is off (R-07, FR-024, FR-044)
- [ ] T051 [US3] Create the catalog page `core/src/main/resources/jenkins/plugins/catalog/index.jelly` listing `CatalogEntry` rows (plugin, policy, pinned version, notes, added by and when, request), the enable toggle, and the add, edit and remove forms for Overall/Administer; show the same page read-only for Overall/SystemRead (FR-001, FR-004, FR-042)
- [ ] T052 [US3] Create the window page `core/src/main/resources/jenkins/plugins/catalog/window/index.jelly` showing the cron schedule, controller time zone, last and next run, and the Apply now button for Overall/Administer (FR-024, FR-030)
- [ ] T053 [US3] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/latest.jelly` or extend `config.jelly` so administrators can enable `CatalogConfiguration.latestEnabled` and `CatalogConfiguration.allowPrivateNetworkPreviews`; both changes are audited (FR-003, NFR-005; data-model.md `CatalogConfiguration.latestEnabled`, `CatalogConfiguration.allowPrivateNetworkPreviews`)
- [ ] T054 [US3] Add a link to the catalog from Manage Jenkins → Plugins in `core/src/main/resources/hudson/PluginManager/index.jelly`, shown only when the feature is enabled; the link is the only change to the Plugin Manager (plan.md Structure Decision; FR-044)

**Checkpoint**: The catalog is on, governed by administrators, and scheduled windows run. Stories 1 to 3 are complete as the P1 set.

---

## Phase 6: User Story 4 - Stay patched without a new request (Priority: P2)

**Goal**: `LATEST_PATCH` entries pick up compatible patch releases at the next window; versions with active security warnings are never installed through the catalog; PINNED entries never change version without a queued action.

**Independent Test**: Create an entry with *Latest patch* for a plugin at 3.4.0, publish 3.4.1 on the site, run a window, and confirm 3.4.1 is installed. Then make the newest patch carry an active security warning and confirm it is skipped with a visible reason.

### Tests for User Story 4 ⚠️

- [ ] T055 [P] [US4] Add `core/src/test/java/jenkins/plugins/catalog/PolicyResolverTest.java` covering: `LATEST_PATCH` 3.4.0 installs 3.4.1 and not 3.5.0 (US4 scenarios 1 and 2); `PINNED` never changes version without a queued action (scenario 4); the newest patch with an active warning is skipped and the previous version remains (scenario 3)
- [ ] T056 [P] [US4] Add `test/src/test/java/jenkins/plugins/catalog/LatestPatchTest.java` as the HtmlUnit and fixture-server scenario for the User Story 4 Independent Test, including the Skipped — security warning entry with its advisory link

### Implementation for User Story 4

- [ ] T057 [US4] Create `core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java` that resolves a `CatalogEntry` to a version from site metadata in site order: `PINNED` uses `CatalogEntry.pinnedVersion` from the first site that lists it; `LATEST_PATCH` uses the newest version sharing the installed or pinned major.minor; `LATEST` uses the newest overall only when enabled (contracts/private-update-site.md "Version and policy resolution"; FR-025; data-model.md `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`)
- [ ] T058 [US4] In `core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java`, exclude every version that has an active security warning for that version (`UpdateSite.Plugin.getWarnings()`), so such a version is never selected through the catalog (FR-027, SC-004)
- [ ] T059 [US4] In `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`, for a blocked version set the `QueueEntry` status to SKIPPED with `QueueEntry.reason` "Security warning" and `QueueEntry.advisoryUrl` set to the advisory link; the previously installed version remains (FR-027; data-model.md `QueueEntry.advisoryUrl`; US4 scenario 3)
- [ ] T060 [US4] In `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`, at each window refresh every enabled site's metadata and resolve each `LATEST_PATCH` and `LATEST` entry into a queued action; an unreachable site is reported as failed in `MaintenanceWindow.lastResult` while reachable sites still install (FR-025; spec edge case "default update site is unreachable")
- [ ] T061 [US4] In `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`, ensure a `PINNED` entry is not changed by the window unless an explicit queued action names the version (US4 scenario 4; data-model.md "Creation on approval")

**Checkpoint**: Approved plugins stay current under their policy with security warnings respected.

---

## Phase 7: User Story 5 - Use a private update site for in-house plugins (Priority: P2)

**Goal**: A Steward registers a private update site with its signing certificate and optional token; metadata is verified against that certificate; private sites are checked before the default site; tokens are never displayed.

**Independent Test**: Register a private site that lists a plugin with the same id as a public plugin but a different version. Make a catalog entry for that id, run a window, and confirm the private build is installed. Then edit the site's token and confirm the token is never shown again.

### Tests for User Story 5 ⚠️

- [ ] T062 [P] [US5] Add `core/src/test/java/hudson/model/UpdateSiteCertificateTest.java` covering: metadata signed by the registered certificate verifies; metadata signed by a different certificate or with no signature block fails for a private site (FR-007; contracts/private-update-site.md "Test fixtures"); a legacy site with no certificate behaves as before (FR-013)
- [ ] T063 [P] [US5] Add `test/src/test/java/jenkins/plugins/catalog/PrivateSiteTest.java` covering the six US5 acceptance scenarios: signature failure shows on the Sites page and installs nothing from that site; the private site's `git` is used over the public default; the token value is never displayed after saving; deleting a site keeps installed plugins; an existing custom site keeps its position when converted (FR-006 to FR-012)
- [ ] T064 [P] [US5] Add `core/src/test/java/jenkins/plugins/catalog/PrivateSiteTokenTest.java` covering that the token is absent from forms, audit records, queue output, the JSON API and logs, that an empty submission keeps the stored token, and that the `token` parameter name is applied to metadata and download requests (FR-011, SC-008; data-model.md `PrivateUpdateSite.token`)

### Implementation for User Story 5

- [ ] T065 [US5] Add optional fields to `core/src/main/java/hudson/model/UpdateSite.java`: `displayName`, `signingCertificatePem`, `token` (`hudson.util.Secret`), `tokenParameter` defaulting to `token`, `owner`, `createdAt` and `lastVerification` (enum and message); all default to today's behaviour when unset (data-model.md `PrivateUpdateSite.displayName`, `PrivateUpdateSite.signingCertificatePem`, `PrivateUpdateSite.tokenParameter`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.lastVerification`; FR-012, FR-013); keep `token` out of every `@Exported` property (FR-011)
- [ ] T066 [US5] Add pinned-certificate mode to `core/src/main/java/jenkins/util/JSONSignatureValidator.java` so a site with `PrivateUpdateSite.signingCertificatePem` verifies its metadata signature against that certificate only, and sites without one keep the existing root-CA path unchanged (R-01; FR-007, FR-013)
- [ ] T067 [US5] Append `PrivateUpdateSite.tokenParameter` with the token to metadata and download requests in `core/src/main/java/hudson/model/UpdateCenter.java` and `core/src/main/java/hudson/model/UpdateSite.java`, sending them through `ProxyConfiguration.open` (NFR-003; contracts/private-update-site.md "Download contract"); map HTTP 401 or 403 on metadata to `PrivateUpdateSite.lastVerification` `TOKEN_REJECTED`
- [ ] T068 [US5] Create `core/src/main/java/jenkins/plugins/catalog/PrivateSiteService.java` for register (Plugins/Install; `PrivateUpdateSite.displayName` and `PrivateUpdateSite.signingCertificatePem` required; inserted before the default site, R-11, FR-008), test connection (plugin count and signature result, FR-009), edit and delete (the owning Steward or Overall/Administer, `PrivateUpdateSite.owner`, FR-010), and reorder (Overall/Administer for any site; a Steward moves only own sites) (FR-006, FR-010, contracts/web-and-permissions.md)
- [ ] T069 [US5] In `core/src/main/java/jenkins/plugins/catalog/PrivateSiteService.java`, implement token handling: a token is replaced only by a non-empty submission (R-02); forms show "token saved" only; the token is never placed in a URL, audit `AuditRecord.detail`, queue output or log, and `RedactedUrl` is applied to `metadataAddress` for display (FR-011; data-model.md `PrivateUpdateSite.token`)
- [ ] T070 [US5] Enforce in `core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java` (or the window's site selection) that a site whose `PrivateUpdateSite.lastVerification` is `SIGNATURE_FAILED`, `UNREACHABLE` or `TOKEN_REJECTED` contributes no plugins to installs, upgrades or rollbacks (FR-007; contracts/private-update-site.md "Failure behaviour")
- [ ] T071 [US5] Add the convert-to-private path in `core/src/main/java/jenkins/plugins/catalog/PrivateSiteService.java`: an administrator adds `PrivateUpdateSite.signingCertificatePem` and an optional token to an existing custom `UpdateSite` without changing its content or position (FR-012)
- [ ] T072 [US5] Add the routes `GET /plugin-catalog/sites/`, `POST /plugin-catalog/sites/new`, `POST /plugin-catalog/sites/{siteId}/edit`, `POST /plugin-catalog/sites/{siteId}/delete`, `POST /plugin-catalog/sites/{siteId}/test` and `POST /plugin-catalog/sites/reorder` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` with the permissions in contracts/web-and-permissions.md
- [ ] T073 [US5] Create the Sites page `core/src/main/resources/jenkins/plugins/catalog/sites/index.jelly` with the status, `lastVerification` message, test connection, reorder controls and token-free forms (`token saved` placeholder), using Plugin Manager table components (FR-007, FR-009, NFR-004)
- [ ] T074 [US5] Audit site added, edited, deleted and reordered in `core/src/main/java/jenkins/plugins/catalog/PrivateSiteService.java` (FR-036; `AuditRecord.type`, `AuditRecord.objectId`)

**Checkpoint**: Private sites work end to end; signed-site failures are visible; tokens stay secret.

---

## Phase 8: User Story 6 - Request a plugin that is not on any registered site (Priority: P2)

**Goal**: A requester pastes a vendor update-site address or a direct plugin-file address; the preview shows what Jenkins found or what came back; requests with a failed preview cannot be approved; source-address fetches are bounded and cannot reach private networks by default.

**Independent Test**: File one request with a valid update-site address and one with an address that returns a login page. Confirm the first shows a complete preview, and the second shows the status, content type and start of the response instead.

### Tests for User Story 6 ⚠️

- [ ] T075 [P] [US6] Add `core/src/test/java/jenkins/plugins/catalog/SourceAddressGuardTest.java` covering: literal loopback, RFC 1918, link-local, unique-local and unspecified addresses are refused; a hostname that resolves first to a public address and then to a loopback address is refused (stub resolver, R-05); the `allowPrivateNetworkPreviews` setting permits private addresses; redirects into private addresses are refused (NFR-005)
- [ ] T076 [P] [US6] Add `core/src/test/java/jenkins/plugins/catalog/SourcePreviewFetcherTest.java` covering: redirects are followed to the final response with each hop re-validated (up to 10); a 20-second timeout returns the timeout message; the body is capped at 5 MB; a login page, a not-found page and a portal landing page return HTTP status, content type and the first 2 KB (FR-015, FR-016, NFR-001, SC-005) against a local HTTP fixture server
- [ ] T077 [P] [US6] Add `test/src/test/java/jenkins/plugins/catalog/SourceAddressRequestTest.java` covering: a valid update-site preview shows plugin id, version, required core, dependencies and size; a failed preview saves the draft and returns HTTP 409 on approve; a later successful edit allows approval; an artifact that changed after approval is refused with `QueueEntry.reason` "Artifact changed" and the request returns to PENDING (US6 scenarios 1 to 4; FR-017, FR-022)

### Implementation for User Story 6

- [ ] T078 [US6] Create `core/src/main/java/jenkins/plugins/catalog/SourceAddressGuard.java` that resolves the host once, rejects the request when any resolved address is loopback, site-local, link-local, multicast, unspecified or in the RFC 1918 or unique-local ranges (unless `CatalogConfiguration.allowPrivateNetworkPreviews` is true), and connects only to a validated address; hostnames are kept for TLS SNI and the Host header (R-05, NFR-005; data-model.md `CatalogConfiguration.allowPrivateNetworkPreviews`). Resolve the open implementation risk from R-05 (`HttpURLConnection` cannot pin the connected address) with a `SocketFactory` that connects only to validated addresses, and record the choice in research.md
- [ ] T079 [US6] Create `core/src/main/java/jenkins/plugins/catalog/SourcePreviewFetcher.java` using `ProxyConfiguration.open(URL)` (NFR-003), manual redirect following up to 10 hops with `SourceAddressGuard` on each hop, 20-second connect and read timeouts, a 5 MB body cap, parsing as an update site or a plugin file, and on failure a preview with HTTP status, content type and the first 2 KB (FR-015, FR-016; data-model.md `CatalogRequest.preview`)
- [ ] T080 [US6] Extend `core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java` and `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java` for `SOURCE_ADDRESS` requests: `CatalogRequest.sourceAddress` is required and stored with tokens removed; `CatalogRequest.pluginId` is filled from the preview; `CatalogRequest.previewStatus` is `OK`, `FAILED` or `NOT_RUN`; a request whose preview is not `OK` is saved as a draft and cannot be approved (FR-017; data-model.md `CatalogRequest.sourceAddress`, `CatalogRequest.previewStatus`)
- [ ] T081 [US6] In `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java`, refuse approval of a request whose `CatalogRequest.previewStatus` is not `OK` with HTTP 409 and a reason (contracts/json-api.md "Errors"; FR-017)
- [ ] T082 [US6] On each approval of a `SOURCE_ADDRESS` request in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java`, record `Approval.artifactSha256` as the SHA-256 of the fetched artifact; `Approval.artifactSha256` stays null for `SITE` requests (FR-022; data-model.md `Approval.artifactSha256`)
- [ ] T083 [US6] On approval of a `SOURCE_ADDRESS` request, materialise a synthetic `UpdateSite` with a single `UpdateSite.Plugin` built from the preview in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java` so the install uses the same `UpdateCenter.InstallationJob` path (R-06)
- [ ] T084 [US6] In `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`, recompute the download's SHA-256 before install for source-address actions; on mismatch set `QueueEntry.status` to SKIPPED with `QueueEntry.reason` "Artifact changed" and return the request's `CatalogRequest.status` to PENDING (FR-022; data-model.md `QueueEntry.reason`, `CatalogRequest.status`)
- [ ] T085 [US6] Create the source-address request form and preview panel views in `core/src/main/resources/jenkins/plugins/catalog/requests/new.jelly` and `requests/detail.jelly`: plugin id, version, required core, dependencies and size on success; HTTP status, content type and the first 2 KB on failure; the timeout message after 20 seconds (US6 scenarios 1 to 3; SC-005)
- [ ] T086 [US6] Audit request preview outcomes and source-address filing and edits in `core/src/main/java/jenkins/plugins/catalog/RequestWorkflow.java`, with the redacted source address (FR-036; `AuditRecord.detail` redacted via `RedactedUrl`)

**Checkpoint**: Source-address requests work with bounded fetches and artifact binding.

---

## Phase 9: User Story 7 - Roll back a bad upgrade (Priority: P2)

**Goal**: A Steward rolls a catalog plugin back to its previous version at the next window, or immediately with Roll back now (followed by a safe restart); if no backup exists, the Steward picks any version the site lists.

**Independent Test**: Upgrade a plugin through a window, then roll it back and confirm the earlier version returns at the next window. Then roll back again with Roll back now and confirm an immediate restart. Remove the earlier version's backup and confirm the Steward can choose any version the site still lists.

### Tests for User Story 7 ⚠️

- [ ] T087 [P] [US7] Add `core/src/test/java/jenkins/plugins/catalog/RollbackTest.java` covering: a next-window rollback restores the backup kept by `PluginWrapper.getBackupFile()` through `UpdateCenter.PluginDowngradeJob`; Roll back now runs immediately and is followed by a safe restart; with no backup, the Steward can choose any version listed by the site; the window lock refuses a concurrent run (US7 scenarios 1 to 3; FR-031, FR-032)

### Implementation for User Story 7

- [ ] T088 [US7] Add the route `POST /plugin-catalog/entries/{pluginId}/rollback` with `mode=next-window` or `mode=now` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, requiring Plugins/Install; it queues a `ROLLBACK` `QueueEntry` (contracts/web-and-permissions.md; data-model.md `QueueEntry.actionType`; FR-031)
- [ ] T089 [US7] In `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`, execute ROLLBACK actions with `UpdateCenter.PluginDowngradeJob` using `PluginWrapper.hasBackup` and `PluginWrapper.getBackupVersion`; when no backup exists, use a version the plugin's site still lists; set `QueueEntry.status` to ROLLED_BACK on success (R-04; FR-031)
- [ ] T090 [US7] In `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindow.java`, implement Roll back now as the same run logic applied immediately, followed by the safe restart once no jobs are running (FR-032; R-04)
- [ ] T091 [US7] Add the Roll back and Roll back now controls with `f:confirmationLink` confirmation, and the version chooser when no backup exists, to `core/src/main/resources/jenkins/plugins/catalog/index.jelly` for users with Plugins/Install (contracts/web-and-permissions.md "Accessibility and UI conventions"; FR-031)

**Checkpoint**: Rollback works at the next window and immediately.

---

## Phase 10: User Story 8 - Audit who did what, and show the approval trail (Priority: P3)

**Goal**: Overall/SystemRead users see every audited change in a read-only audit view; approval history is exportable; machine-readable queue, sites, entries and requests are available; completed records older than 400 days are no longer shown.

**Independent Test**: Perform one of each audited action and confirm each appears in the audit record with the acting user and time. Export the approval history of one approved request and confirm it lists both approvers with times.

### Tests for User Story 8 ⚠️

- [ ] T092 [P] [US8] Add `core/src/test/java/jenkins/plugins/catalog/ApprovalExportTest.java` covering that `approvals.json` lists every approver with `Approval.userId` and `Approval.approvedAt`, the justification and the history (FR-039; contracts/json-api.md)
- [ ] T093 [P] [US8] Add `core/src/test/java/jenkins/plugins/catalog/AuditCoverageTest.java` covering that every FR-036 event type is written to `audit.jsonl` with `AuditRecord.actor` and `AuditRecord.time` (SC-003)
- [ ] T094 [P] [US8] Add `core/src/test/java/jenkins/plugins/catalog/RetentionTest.java` covering that completed `QueueEntry` records and `AuditRecord` records older than 400 days are omitted from the views and the API (FR-035; US8 scenario 2)
- [ ] T095 [P] [US8] Add `test/src/test/java/jenkins/plugins/catalog/ReadOnlyAuditTest.java` covering that a user with Overall/SystemRead sees every catalog page with no form, button or accepted POST (FR-042; US8)

### Implementation for User Story 8

- [ ] T096 [US8] Create the read-only audit view `core/src/main/resources/jenkins/plugins/catalog/audit/index.jelly` for Overall/SystemRead, showing `AuditRecord.type`, `AuditRecord.actor`, `AuditRecord.time` and `AuditRecord.objectId` (FR-037, FR-042)
- [ ] T097 [US8] Add the route `GET /plugin-catalog/audit/` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, requiring Overall/SystemRead (contracts/web-and-permissions.md)
- [ ] T098 [US8] Add the route `GET /plugin-catalog/requests/{id}/approvals.json` to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` returning the export in contracts/json-api.md with the request's justification, approvers and times, and redacted `sourceAddress` for source requests (FR-039; requires Overall/Read)
- [ ] T099 [US8] Add `@Exported` `api/json` output in `core/src/main/java/jenkins/plugins/catalog/` for the queue (with `?status=` and `?pluginId=` filters), sites (with `tokenSaved` boolean only and `lastVerification`), catalog entries and requests, following contracts/json-api.md "Global rules" (FR-034; SC-008)
- [ ] T100 [US8] Implement retention in `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java` and `core/src/main/java/jenkins/plugins/catalog/AuditLog.java`: prune completed `QueueEntry` records and `AuditRecord` entries older than 400 days when the store loads or writes (FR-035, R-09; data-model.md `AuditRecord`, "Queue Entry" rules)
- [ ] T101 [US8] Sweep every catalog write path in `core/src/main/java/jenkins/plugins/catalog/` to confirm each FR-036 event (catalog enabled or disabled, entry added, edited or removed, request filed, edited, approved or rejected, site added, edited, deleted or reordered, action queued, window started or finished, install, upgrade or rollback result) is audited; add any missing record (FR-036, SC-003)

**Checkpoint**: Compliance views, exports and retention are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T102 Run `mvn spotless:apply` over `core/src/main/java/jenkins/plugins/catalog/`, `core/src/main/java/hudson/model/UpdateSite.java` and `core/src/main/java/jenkins/util/JSONSignatureValidator.java`, and add `@since TODO` to each new public class and method (plan.md Constitution Check; R-12)
- [ ] T103 [P] Route every user-visible string in the catalog views and classes through `core/src/main/java/jenkins/plugins/catalog/Messages.properties` with English-only keys, and generate `Messages.java` through the localizer (R-12)
- [ ] T104 [P] Add `core/src/test/java/jenkins/plugins/catalog/ProxyUsageTest.java` asserting that every outbound request (site metadata, downloads, previews, test connection) goes through `ProxyConfiguration.open` (NFR-003)
- [ ] T105 [P] Add `test/src/test/java/jenkins/plugins/catalog/TokenLeakTest.java` searching queue pages, audit output, JSON API, logs and forms for the token string after registration, edit, download and failure (SC-008)
- [ ] T106 [P] Check the catalog, requests, sites, queue, window and audit pages for WCAG 2.1 AA (visible labels, text status, focus order) in `test/src/test/java/jenkins/plugins/catalog/AccessibilityTest.java` (NFR-004)
- [ ] T107 Add `test/src/test/java/jenkins/plugins/catalog/WindowScaleTest.java` for a window of 40 queued actions, including the safe restart, to show it completes within 15 minutes on a fixture controller (NFR-002, SC-006)
- [ ] T108 Run the quickstart.md validation sections 1 to 12 against a running controller and record the results in `specs/001-plugin-catalog/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, start immediately
- **Foundational (Phase 2)**: Depends on Setup, BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
  - **US1, US2, US3 (P1)**: Build the MVP path. US1 creates requests, the queue and the window run; US2 adds Steward actions on top of US1; US3 adds the catalog governance and scheduling used by US1 and US2
  - **US4 (P2)**: Depends on US1 (window and queue) and US3 (catalog entries and policies)
  - **US5 (P2)**: Depends on Foundational and the window from US1; can run in parallel with US4
  - **US6 (P2)**: Depends on US1 (request flow) and US5 (site fields and the Plugin Manager download path)
  - **US7 (P2)**: Depends on US1 (queue and window) and US3 (catalog entries)
  - **US8 (P3)**: Depends on the audit and queue data from earlier stories; its audit view and export can start after Foundational
- **Polish (Phase 11)**: Depends on all desired stories

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on another story
- **US2 (P1)**: Starts after US1 request and queue tasks. Independent test runs with US1 in place
- **US3 (P1)**: Starts after Foundational. Its catalog pages are needed by US2 (T040) and US7 (T091)
- **US4 (P2)**: After US1 and US3
- **US5 (P2)**: After Foundational and US1 window; independent of US4, US6 and US7
- **US6 (P2)**: After US1 and US5
- **US7 (P2)**: After US1 and US3
- **US8 (P3)**: After Foundational; the sweep task T101 runs after the other stories

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Models before services, services before routes and views
- Core implementation before integration
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002 and T003 can run in parallel
- Foundational: T006, T007, T008, T009, T012, T013, T014, T015 can run in parallel once T004 and T005 are in place
- US1 tests T017 to T019 can run in parallel; models T020, T021 and T022 can run in parallel
- US2, US3, US4, US5, US6, US7 and US8 tests marked [P] can each run in parallel within their phase
- US5 can run in parallel with US4 once US1 is complete
- Polish tasks marked [P] can run in parallel (T103 to T106)

---

## Parallel Example: User Story 1

```bash
# Launch the User Story 1 tests together:
Task: "RequestWorkflowTest in core/src/test/java/jenkins/plugins/catalog/RequestWorkflowTest.java"
Task: "WindowRunTest in core/src/test/java/jenkins/plugins/catalog/WindowRunTest.java"
Task: "RequestToInstallTest in test/src/test/java/jenkins/plugins/catalog/RequestToInstallTest.java"

# Launch the User Story 1 models together:
Task: "CatalogRequest in core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java"
Task: "Approval in core/src/main/java/jenkins/plugins/catalog/Approval.java"
Task: "QueueEntry in core/src/main/java/jenkins/plugins/catalog/QueueEntry.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the User Story 1 Independent Test (quickstart.md section 5)
5. Deploy or demo if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 (with US2 and US3 for the P1 set): request, approve and install
3. US4 then US7: keep patched and safe rollback
4. US5 then US6: private sites and source-address requests
5. US8 and Polish: compliance views, exports, and release hardening

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps each task to a user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
- Avoid vague tasks, same-file conflicts and cross-story dependencies that break independence

### Generation decisions (recorded for review)

- **Tests included**: plan.md requires tests for every behaviour change and negative tests for security-sensitive code, so test tasks are included in each story phase.
- **Extra class**: `CatalogService.java` (T045) and `MaintenanceWindowScheduler.java` (T050) are added to the plan's package layout to keep entry rules and cron scheduling out of `PluginCatalog.java`. Both sit in `jenkins.plugins.catalog`.
- **Entity names in citations**: `Entity.field` uses the class names of the data-model.md sections (`CatalogEntry`, `CatalogConfiguration`, `CatalogRequest`, `Approval`, `PrivateUpdateSite`, `QueueEntry`, `MaintenanceWindow`, `AuditRecord`).
- **Out of scope for tasks**: the user documentation named in spec.md Assumptions ("Delegating plugin management" guide, Steward quick-start, Artifactory and Nexus pages) is not specified in the spec and has no tasks here.
- **Unfilled constitution**: `.specify/memory/constitution.md` still holds template placeholders, so no constitutional gate was applied.
