# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md (Constitution Check and Testing) and `CONTRIBUTING.md` require unit and integration tests for every package, and plan.md names the test classes. Within each story, test tasks come first and should fail until the implementation they cover is in place.

**Organization**: Tasks are grouped by user story (US1–US7, from spec.md, in priority order) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1–US7). Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root. Java sources are under `core/src/main/java/jenkins/plugins/catalog/` unless noted.
- Field citations such as `data-model.md` `CatalogEntry.policy` refer to the canonical field rules in data-model.md. The task does not restate them.

## Path Conventions

Jenkins core is one Maven module (`core/`), so the paths below follow plan.md's Source Code section:

- Main code: `core/src/main/java/jenkins/plugins/catalog/`
- Views and message bundles: `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/`
- Changed core files: `core/src/main/java/hudson/model/UpdateCenter.java`, `core/src/main/java/hudson/PluginManager.java`
- Tests: `core/src/test/java/jenkins/plugins/catalog/`
- Test fixtures: `core/src/test/resources/jenkins/plugins/catalog/` (generated at test time; no private key is checked in)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package, resource and test layout that every later task writes into.

- [ ] T001 Create `core/src/main/java/jenkins/plugins/catalog/package-info.java` declaring the package `jenkins.plugins.catalog` with a Javadoc summary of the catalog feature, and create the empty directories `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/`, `core/src/test/java/jenkins/plugins/catalog/` and `core/src/test/resources/jenkins/plugins/catalog/`
- [ ] T002 [P] Create the English message bundle `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/Messages.properties` with a placeholder key for the permission group title (used by T006)
- [ ] T003 [P] Create the test fixture helper `core/src/test/java/jenkins/plugins/catalog/support/CatalogTestFixtures.java`. It generates a signing certificate and key pair at test time, signs update-site metadata with it, builds a small `.hpi` archive with a manifest, and serves files and error responses (404, login page, redirect) from a local HTTP server. Nothing private is checked in.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core types, persistence, the permission, the root action and the update-center hooks. Every user story uses these. No story work starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Update center hooks (additive, FR-041)

- [ ] T004 Expose checksum verification to the catalog in `core/src/main/java/hudson/model/UpdateCenter.java`: change the package-private static `verifyChecksums(WithComputedChecksums, UpdateSite.Entry, File)` (around line 2231) and the package-private `WithComputedChecksums` interface (around line 1844) to be accessible from `jenkins.plugins.catalog`, mark them `@Restricted(NoExternalUse.class)`, and change no behaviour (research D5)
- [ ] T005 Expose a `@Restricted(NoExternalUse.class)` method in `core/src/main/java/hudson/model/UpdateCenter.java` that creates and schedules the existing `InstallationJob` for a given plugin entry and site, so that `CatalogRunner` reuses the download, checksum, `.bak` and downgrade code (research D5, D6)

### Permission and root action

- [ ] T006 Create `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` with the `Plugins` `PermissionGroup` and the `Install` permission (`PluginCatalog.INSTALL`, `impliedBy` `Jenkins.ADMINISTER`, `PermissionScope.JENKINS`, independent of `Jenkins.MANAGE`) (FR-038, research D9)
- [ ] T007 Register `PluginCatalog` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` as a `RootAction` at `/pluginCatalog` with no sidebar icon, and require `Jenkins.READ` for the root page (FR-035, contracts/catalog-web.md)

### Enums (shared vocabulary)

- [ ] T008 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogEntryPolicy.java` with the values of `data-model.md` `CatalogEntry.policy` (`PINNED`, `LATEST_PATCH`, `LATEST`), with a `label()` method that returns the display text
- [ ] T009 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRequestStatus.java` with the values of `data-model.md` `CatalogRequest.status` (`PENDING`, `APPROVED`, `REJECTED`)
- [ ] T010 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogActionKind.java` with the values of `data-model.md` `CatalogAction.kind` (`INSTALL`, `UPGRADE`, `ROLLBACK`)
- [ ] T011 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogActionStatus.java` with the values of `data-model.md` `CatalogAction.status`, and a `statusText()` method that returns the text labels used everywhere (for example `Skipped — security warning`, `Failed — checksum mismatch`), so that status is never conveyed by colour alone (FR-046)
- [ ] T012 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogAuditRecord.java` with the event types of `data-model.md` `CatalogAuditRecord.eventType` and the subject types of `data-model.md` `CatalogAuditRecord.subjectType`, plus the record fields (`data-model.md` `CatalogAuditRecord.at`, `CatalogAuditRecord.actor`, `CatalogAuditRecord.subjectId`, `CatalogAuditRecord.outcome`)

### Models and persistence

- [ ] T013 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogSettings.java` with the fields `enabled`, `maintenanceWindow`, `allowedHosts` and `version` (data-model `CatalogSettings.enabled`, `CatalogSettings.maintenanceWindow`, `CatalogSettings.allowedHosts`, `CatalogSettings.version`). The catalog ships off by default (`CatalogSettings.enabled`, FR-042)
- [ ] T014 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` with the fields `id`, `pluginId`, `policy`, `pinnedVersion`, `notes`, `addedBy`, `addedAt`, `originRequestId` and `version` (data-model `CatalogEntry.id`, `.pluginId`, `.policy`, `.pinnedVersion`, `.notes`, `.addedBy`, `.addedAt`, `.originRequestId`, `.version`). `resolutionState` is computed at read time in US2 and is not stored
- [ ] T015 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java` with the fields `id`, `pluginId`, `kind`, `targetPolicy`, `resolvedVersion`, `site`, `downloadUrl`, `sha256`, `queuedBy`, `requestId`, `status`, `advisoryUrl`, `queuedAt`, `startedAt`, `finishedAt` and `windowId` (data-model `CatalogAction.*` for each field)
- [ ] T016 Create `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java` on `hudson.XmlFile` under `$JENKINS_HOME/plugin-catalog/` for `settings.xml`, the entries and the actions. Writes are atomic, and each save with a stale `version` is refused (data-model `CatalogEntry.version`, `CatalogSettings.version`; research D10). Request persistence is added in US1 (T021)
- [ ] T017 Create `core/src/main/java/jenkins/plugins/catalog/CatalogAuditLog.java` that appends one JSON Lines record per event to `$JENKINS_HOME/plugin-catalog/audit.log`. Each record has the fields in `data-model.md` `CatalogAuditRecord.at`, `CatalogAuditRecord.actor` (`system` for scheduled windows), `CatalogAuditRecord.eventType`, `CatalogAuditRecord.subjectType`, `CatalogAuditRecord.subjectId` and `CatalogAuditRecord.outcome`. The token and token parameter value are never written (data-model `CatalogAuditRecord`, FR-011, FR-037)
- [ ] T018 [P] Create `core/src/test/java/jenkins/plugins/catalog/CatalogStoreTest.java` with a persistence round-trip test for settings, entries and actions, a stale-`version` refusal test (`CatalogEntry.version`), a test that `CatalogSettings.enabled` defaults to `false`, and an audit-log append test

**Checkpoint**: The foundation is ready. User story work can begin.

---

## Phase 3: User Story 1 - Request a plugin and get it approved (Priority: P1) 🎯 MVP

**Goal**: Any user with Overall/Read files a request. Two different reviewers with Plugins/Install or Overall/Administer approve it. Approval creates or keeps the catalog entry and queues the install.

**Independent Test**: As a user with Overall/Read only, file a request for a plugin available on a registered site. Then have two different Stewards approve it. Verify that a catalog entry exists with the expected policy and that a queue entry exists (spec US1).

### Tests for User Story 1 ⚠️

> Write these first. They should fail until the implementation below exists.

- [ ] T019 [P] [US1] Create `core/src/test/java/jenkins/plugins/catalog/CatalogRequestWorkflowTest.java` (JenkinsRule). Cover the approval rules: two approvals from two different users, neither the requester (FR-020, US1-2); a self-approval is not counted (US1-4); a rejection requires a comment, closes the request and creates no entry or action (FR-021, US1-3); approval creates a `LATEST_PATCH` entry, or a `PINNED` entry when `requestedPin` is set (FR-005); an existing entry keeps its policy and the requested version is queued (US1-5); an already-installed version closes the request as *Already installed* and still creates the entry (spec Edge Cases); a request with neither `pluginId` nor `sourceUrl` is refused (spec Edge Cases)

### Models

- [ ] T020 [P] [US1] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java` with the fields `id`, `requester`, `pluginId`, `requestedVersion`, `requestedPin`, `sourceUrl`, `justification`, `status`, `approvals`, `rejection`, `history` and `version` (data-model `CatalogRequest.id`, `CatalogRequest.requester`, `CatalogRequest.pluginId`, `CatalogRequest.requestedPin`, `CatalogRequest.sourceUrl`, `CatalogRequest.justification`, `CatalogRequest.status`, `CatalogRequest.approvals`, `CatalogRequest.rejection`, `CatalogRequest.history`, `CatalogRequest.version`). The `preview` field is added in US5
- [ ] T021 [US1] Extend `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java` with request persistence and a sequential request id (data-model `CatalogRequest.id`)

### Services

- [ ] T022 [US1] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java` with filing. It accepts a plugin chosen from the plugins on any registered site (default site and private sites), with an optional version and a justification (data-model `CatalogRequest.justification`, FR-013). A request with no `pluginId` and no `sourceUrl` is refused (data-model `CatalogRequest.pluginId`). A new request starts with `status` `PENDING` (`CatalogRequest.status`) and records `REQUEST_FILED` in the audit log
- [ ] T023 [US1] Add approve and reject to `core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java`. Each user counts once (data-model `CatalogRequest.approvals`). The requester's own approval is ignored. The second approval from a different user sets `APPROVED`. Rejection needs a comment and is terminal (data-model `CatalogRequest.rejection`, `CatalogRequest.status`, FR-021). Bump `CatalogRequest.version` on each save. Record `REQUEST_APPROVED` and `REQUEST_REJECTED`
- [ ] T024 [US1] Add the approval side effects to `core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java` (FR-005, FR-022). Create the entry with `LATEST_PATCH`, or `PINNED` when `CatalogRequest.requestedPin` is set (data-model `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.originRequestId`). If the entry exists, keep its policy and queue the requested version as an install or upgrade (`CatalogAction.kind`, `CatalogAction.requestId`, `CatalogAction.queuedBy`, `CatalogAction.status` `QUEUED`). If the requested version equals the installed version, set the request to *Already installed* and create the entry without an action (spec Edge Cases). Record `ENTRY_ADDED` and `ACTION_QUEUED`

### Web actions and views

- [ ] T025 [US1] Add the request routes to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` (contracts/catalog-web.md). The routes are `requests/` GET and POST (`R`), `requests/new` GET (`R`), `requests/{id}/` GET (`R`), `requests/{id}/approve` POST and `requests/{id}/reject` POST (`I` or `A`, not the requester). Reject returns an inline error if the comment is empty
- [ ] T026 [P] [US1] Create the views `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests/index.jelly`, `requests/new.jelly` and `requests/detail.jelly`. The detail page shows the plugin, the requested version, the justification, the approvals and the rejection comment. Status is shown as text
- [ ] T027 [US1] In `core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java`, list the plugins available to choose from across all registered update sites, for the plugin picker on `requests/new.jelly`

**Checkpoint**: Requests can be filed, approved by two Stewards or rejected, and approval queues an install. Entries and actions exist, but no window runs them yet (US2).

---

## Phase 4: User Story 2 - Approved and upgraded plugins land at the maintenance window (Priority: P1)

**Goal**: At each window (cron or **Apply now**) the controller refreshes its sites, resolves each action and each *Latest patch* and *Latest* entry to a version, skips versions with security warnings, installs the plugins with their dependencies, verifies checksums and restarts safely.

**Independent Test**: With a catalog entry and a queued install, set a window a few minutes ahead, wait for it to start, and verify the plugin is installed, its dependencies are present, the restart happens only after running builds finish, and the queue shows *Installed* with the resolved version and URL (spec US2).

### Tests for User Story 2 ⚠️

- [ ] T028 [P] [US2] Create `core/src/test/java/jenkins/plugins/catalog/VersionResolverTest.java`. Cover `PINNED`, `LATEST_PATCH` (3.4 with 3.4.1 published resolves to 3.4.1), `LATEST`, and an unparseable version such as `760.v1` or `5.7.0-nw3`, which sets `POLICY_CANNOT_BE_RESOLVED` (data-model `CatalogEntry.resolutionState`, `CatalogEntry.policy`, spec Edge Cases)
- [ ] T029 [P] [US2] Create `core/src/test/java/jenkins/plugins/catalog/MaintenanceWindowTest.java`. Cover a cron firing with a five-field cron (`CatalogSettings.maintenanceWindow`); an empty window leaves the action `QUEUED` until **Apply now** (US2-1); **Apply now** behaves like a scheduled window (US2-7); a security-warned version gives `SKIPPED_SECURITY_WARNING` with `CatalogAction.advisoryUrl` (US2-4, FR-027); a checksum mismatch gives `FAILED_CHECKSUM_MISMATCH` and keeps the old version (FR-028); two windows cannot overlap
- [ ] T030 [P] [US2] Create `core/src/test/java/jenkins/plugins/catalog/CatalogRunnerTest.java`. Cover: a compatible installed dependency is not reinstalled (US2-5, FR-026); a missing dependency is installed (US2-2); an unreachable site gives `FAILED_SITE_UNREACHABLE`, retried at the next window, and the other sites continue (spec Edge Cases); two approved requests for one plugin give one install and one `SUPERSEDED` action (spec Edge Cases); a running build does not stop installs, and the restart waits for it (FR-029)

### Models and resolution

- [ ] T031 [P] [US2] Create `core/src/main/java/jenkins/plugins/catalog/VersionResolver.java` as a pure function of `(policy, pinnedVersion or installedVersion, versions the site lists)`. `PINNED` resolves to `CatalogEntry.pinnedVersion` when the site lists it. `LATEST_PATCH` resolves to the newest version that shares major and minor. `LATEST` resolves to the newest version. Any version without a readable major and minor sets `resolutionState` to `POLICY_CANNOT_BE_RESOLVED` (data-model `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.resolutionState`; research D2)
- [ ] T032 [US2] Create `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowWork.java` as a `PeriodicWork` that runs every minute. On each tick it checks `CronTabList` against `CatalogSettings.maintenanceWindow` in the controller's default time zone (data-model `CatalogSettings.maintenanceWindow`). It starts the runner only when `CatalogSettings.enabled` is true (data-model `CatalogSettings.enabled`) and never overlaps a running window (research D7)

### Runner

- [ ] T033 [US2] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java` with one window entry point `runWindow(actor, immediate)`, guarded by a lock. It records `WINDOW_STARTED` and `WINDOW_FINISHED`, with `system` as the actor for scheduled windows (FR-025, FR-030, research D7)
- [ ] T034 [US2] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, refresh the metadata of every registered update site at the start of the window, using the update center's existing refresh for each site. An unreachable site is recorded and the window continues (FR-025, spec Edge Cases)
- [ ] T035 [US2] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, resolve each `QUEUED` action and each `LATEST_PATCH` and `LATEST` entry with `VersionResolver`. Set `CatalogAction.resolvedVersion`, `CatalogAction.site`, `CatalogAction.downloadUrl` and `CatalogAction.sha256`, and set `CatalogAction.status` to `FAILED_OTHER` with *version not on site* when a pinned version is missing (data-model `CatalogAction.resolvedVersion`, `.site`, `.downloadUrl`, `.sha256`; FR-034). When several approved requests target one plugin, the highest-precedence version runs and the others become `SUPERSEDED` (`CatalogAction.status`)
- [ ] T036 [US2] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, check each resolved version for active security warnings. A warned version sets `CatalogAction.status` to `SKIPPED_SECURITY_WARNING` and sets `CatalogAction.advisoryUrl`, and nothing is installed (FR-027, SC-003)
- [ ] T037 [US2] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, install each resolved plugin through the `InstallationJob` from T005, together with its dependencies that are missing or outdated. A compatible installed dependency is not reinstalled and needs no entry or request (FR-025, FR-026). Set `CatalogAction.startedAt`, `CatalogAction.finishedAt` and `CatalogAction.windowId`. Log each download at INFO with plugin, version and URL (FR-031)
- [ ] T038 [US2] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, verify each download through `UpdateCenter.verifyChecksums` from T004. A mismatch sets `CatalogAction.status` to `FAILED_CHECKSUM_MISMATCH`, keeps the installed version and installs nothing (FR-028, spec Edge Cases)
- [ ] T039 [US2] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, after all installs finish, trigger the existing safe-restart path so that it waits for running builds (FR-029, research D8). Record `ACTION_RESULT` for each action with its final status and `CatalogAction.status` (`INSTALLED` or `COMPLETED` on success)

### Web actions

- [ ] T040 [US2] Add the install routes to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. `queue/install` POST (`I`) queues an install or upgrade of a catalog plugin and refuses plugins that are not in the catalog (FR-023). `queue/{id}/cancel` POST (`I`) cancels a `QUEUED` action only for its own queuer (contracts/catalog-web.md). Both record `ACTION_QUEUED` or the cancellation. The `kind` and `queuedBy` values follow data-model `CatalogAction.kind` and `CatalogAction.queuedBy`
- [ ] T041 [US2] Add `window/apply-now` POST (`A`) to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. It calls the same `CatalogRunner.runWindow(..., immediate)` entry point as the scheduled window (FR-030)

**Checkpoint**: A queued install lands at the next window or on **Apply now**. The US1 + US2 path works end to end, but the catalog must also be turned on (US3) before anything runs.

---

## Phase 5: User Story 3 - Administrator enables and manages the catalog (Priority: P1)

**Goal**: An administrator turns the catalog on, which pins each installed plugin. The administrator adds, edits and removes entries, sets version policies and the maintenance window. Stewards are refused every administrator action.

**Independent Test**: On a controller with several plugins installed, turn the catalog on and verify that one pinned entry exists per installed plugin. Add an entry, change its policy, remove an entry, and verify that the installed plugin stays installed (spec US3).

### Tests for User Story 3 ⚠️

- [ ] T042 [P] [US3] Create `core/src/test/java/jenkins/plugins/catalog/CatalogPermissionsTest.java` (JenkinsRule). Cover the administrator-only actions: a user with `Plugins/Install` but not `Overall/Administer` is refused adding an entry, changing a policy, setting the window and clicking **Apply now** (US3-3); `LATEST` is refused for a Steward (FR-004); access-denied is a 403. The full FR-039 matrix is completed in T087
- [ ] T043 [P] [US3] Create `core/src/test/java/jenkins/plugins/catalog/CatalogAdministrationTest.java` (JenkinsRule). Cover: enabling creates one `PINNED` entry per installed plugin at its installed version and records `CATALOG_ENABLED` (US3-1, FR-001); removing an entry leaves the plugin installed and stops further catalog actions for it (US3-2, FR-003); with the catalog off, queued actions stay `QUEUED` and nothing runs, and entries are kept (spec Edge Cases); a stale `version` on edit is refused with *changed by someone else* (spec Edge Cases)

### Services

- [ ] T044 [US3] Add enable and disable to `core/src/main/java/jenkins/plugins/catalog/CatalogSettings.java` (or the store it uses). On the first enable, create one `PINNED` entry per installed plugin at its installed version (data-model `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`; FR-001). Record `CATALOG_ENABLED` or `CATALOG_DISABLED` (FR-042, FR-037)
- [ ] T045 [US3] Validate the window in `core/src/main/java/jenkins/plugins/catalog/CatalogSettings.java` with `CronTabList.create`, so an invalid five-field cron is refused with an inline error (data-model `CatalogSettings.maintenanceWindow`, FR-024). Validate `allowedHosts` as host names (data-model `CatalogSettings.allowedHosts`). Record `SETTINGS_CHANGED`
- [ ] T046 [US3] Create `core/src/main/java/jenkins/plugins/catalog/CatalogEntryService.java` for add, edit and remove. Enforce that `pluginId` is unique (data-model `CatalogEntry.pluginId`), that `pinnedVersion` is required for `PINNED` and forbidden otherwise (data-model `CatalogEntry.pinnedVersion`), that `LATEST` is admin-only (data-model `CatalogEntry.policy`, FR-004), and that a save with a stale `version` is refused (data-model `CatalogEntry.version`). Record `ENTRY_ADDED`, `ENTRY_EDITED` and `ENTRY_REMOVED`
- [ ] T047 [US3] In `core/src/main/java/jenkins/plugins/catalog/CatalogEntryService.java`, make removal keep the plugin installed and stop further catalog installs, upgrades and rollbacks for that plugin (FR-003)
- [ ] T048 [US3] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, skip every action and resolution while `CatalogSettings.enabled` is false, and leave `QUEUED` actions queued (spec Edge Cases, data-model `CatalogSettings.enabled`). Skip any action whose plugin has no catalog entry (FR-003)

### Web actions and views

- [ ] T049 [US3] Add to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: `settings/` POST (`A`) for enable or disable, the window cron and the host allow-list; `entries/add` POST, `entries/{id}/edit` POST and `entries/{id}/remove` POST (all `A`). Errors return the form with an inline message and never a stack trace (contracts/catalog-web.md)
- [ ] T050 [US3] Add to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: `entries/` GET (`R`) and `entries/api/json` (`R`). `LATEST` is shown only to `Overall/Administer`. Each entry shows *Policy cannot be resolved* as text when `resolutionState` says so (contracts/catalog-web.md, FR-004)
- [ ] T051 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/settings.jelly` with the enable toggle, the window cron, the **Apply now** button and the host allow-list. Only administrators see the controls (FR-024, FR-030)
- [ ] T052 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/entries/index.jelly`, `entries/add.jelly` and `entries/edit.jelly`. The policy menu omits `LATEST` for non-administrators. The views use the `f:` form tags (research D12)

**Checkpoint**: The catalog can be enabled, administrators manage entries and the window, and the US1–US3 path is usable. This is the recommended first delivery (see Implementation Strategy).

---

## Phase 6: User Story 4 - Teams register private update sites for in-house plugins (Priority: P2)

**Goal**: A Steward registers a private site with its signing certificate and an optional token. Private sites are checked before the default site, and a private metadata file is accepted only when signed by the registered certificate.

**Independent Test**: Register a private site with a test certificate and metadata listing a plugin that is also on the default site. Run **Test connection**, move the private site to the top, queue an install, and verify that the private build is installed and its download URL points to the private site (spec US4).

### Tests for User Story 4 ⚠️

- [ ] T053 [P] [US4] Create `core/src/test/java/jenkins/plugins/catalog/PrivateUpdateSiteTest.java` (JenkinsRule and local HTTP server). Cover: metadata signed by the registered certificate is accepted (FR-007); metadata signed by another certificate gives `SIGNATURE_MISMATCH`, shows the failure on the Sites page and installs nothing from the site (US4-3); **Test connection** reports the plugin count and the signature result (FR-009); the token is never rendered, exported or logged (FR-011); the default site keeps its signature validation (FR-007); the site higher in the order wins (US4-4); a Steward can edit and delete only their own site, while administrators can do both (US4-5, US4-6); an expired token gives `AUTHENTICATION_FAILED` and no download is attempted (spec Edge Cases)

### Models and sites

- [ ] T054 [US4] Create `core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java` extending `hudson.model.UpdateSite`, with the fields `id`, `displayName`, `metadataUrl`, `signingCertificatePem`, `accessToken` (a `Secret`), `tokenParameterName`, `owner`, `createdAt`, `position`, `lastTest` and `status` (data-model `PrivateUpdateSite.id`, `PrivateUpdateSite.displayName`, `PrivateUpdateSite.metadataUrl`, `PrivateUpdateSite.signingCertificatePem`, `PrivateUpdateSite.accessToken`, `PrivateUpdateSite.tokenParameterName`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt`, `PrivateUpdateSite.position`, `PrivateUpdateSite.lastTest`, `PrivateUpdateSite.status`). Override `getJsonSignatureValidator(String)` so the metadata is verified against the registered certificate (research D3, FR-007)
- [ ] T055 [US4] In `core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java`, append the token as the query parameter named by `PrivateUpdateSite.tokenParameterName` on metadata and download requests (FR-006, data-model `PrivateUpdateSite.tokenParameterName`). Exclude the token from `toString()`, logs and exports (FR-011)
- [ ] T056 [US4] Create `core/src/main/java/jenkins/plugins/catalog/CatalogSiteService.java` for register, edit, delete, convert and reorder. Register sets `owner` and `createdAt` and stores the token as a `Secret` (data-model `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt`, `PrivateUpdateSite.accessToken`; FR-006, FR-011). A blank token on edit keeps the stored token (contracts/catalog-web.md). Delete leaves installed plugins in place (FR-010). A new private site is inserted at the top of the order (research D4). Administrators can convert an existing custom site to a private site and keep its position (FR-012). Record `SITE_ADDED`, `SITE_EDITED`, `SITE_DELETED` and `SITE_REORDERED`
- [ ] T057 [US4] In `core/src/main/java/jenkins/plugins/catalog/CatalogSiteService.java`, add move-up and move-down. A Steward can move only their own site, and an administrator can move any site (FR-008, FR-039, data-model `PrivateUpdateSite.position`)
- [ ] T058 [US4] In `core/src/main/java/jenkins/plugins/catalog/CatalogSiteService.java`, implement **Test connection**. Fetch the metadata through `hudson.ProxyConfiguration` (FR-044), report the plugin count and the signature result (FR-009), and store the outcome in `PrivateUpdateSite.lastTest`. Map the outcome to `PrivateUpdateSite.status` (`OK`, `AUTHENTICATION_FAILED`, `SIGNATURE_MISMATCH` or `UNREACHABLE`)
- [ ] T059 [US4] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, use the site order when resolving a plugin, so that the first site in the order wins (FR-008, US4-4). A site whose metadata is rejected contributes no plugin, and its `PrivateUpdateSite.status` is shown on the Sites page (US4-3)

### Web actions and views

- [ ] T060 [US4] Add to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: `sites/` GET (`R`, in precedence order with status and last test); `sites/new` POST (`I`); `sites/{id}/test` POST (owner with `I`, or `A`); `sites/{id}/edit` POST and `sites/{id}/delete` POST (owner with `I`, or `A`); `sites/{id}/move-up` POST and `sites/{id}/move-down` POST (owner for own site, `A` for any). A non-owner Steward gets the 403 (contracts/catalog-web.md)
- [ ] T061 [US4] Add `sites/api/json` (`R`) to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. It never includes the token or the certificate's private material (contracts/catalog-web.md)
- [ ] T062 [P] [US4] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sites/index.jelly`, `sites/new.jelly` and `sites/edit.jelly`. The Sites page shows the order, the status as text, the last test result and move-up and move-down buttons. The edit form never pre-fills the token (FR-011, FR-046)

**Checkpoint**: Private sites are registered, tested and ordered, and their signature checks hold. Plugins from the first site in the order win.

---

## Phase 7: User Story 5 - Requesters check a source URL and fix a pending request (Priority: P2)

**Goal**: When a request is filed or edited with a source URL, the system fetches it and shows a preview. A failed preview still saves the request. A pending request can be edited, and approvals are kept or cleared depending on which field changed.

**Independent Test**: File a request with a valid update-site URL and confirm the preview. File another with a URL that returns 404 and confirm the preview shows the status and content. Approve a request twice, edit only the justification, and confirm both approvals remain (spec US5).

### Tests for User Story 5 ⚠️

- [ ] T063 [P] [US5] Create `core/src/test/java/jenkins/plugins/catalog/SourceUrlPreviewerTest.java` (local HTTP server). Cover: a valid update-site file gives plugin id, version, required core, dependencies and size (US5-1); a valid plugin archive gives identity and version from its manifest (US5-2); a 404 and a login page give `FAILED` with the HTTP status, content type and at most 2 KB of body, and the request is still saved as *Preview failed* (US5-3, FR-015); a redirect is followed (US5-4); a response over 20 seconds gives `TIMEOUT` and one over 5 MB gives `TOO_LARGE` (US5-5, FR-016); an `ftp://` URL gives `UNSUPPORTED_SCHEME` (FR-016); a page for a different plugin shows the plugin actually found (spec Edge Cases)
- [ ] T064 [US5] Extend `core/src/test/java/jenkins/plugins/catalog/CatalogRequestWorkflowTest.java` with the edit rules. A justification-only edit keeps the approvals (FR-019, US5-6). A change to plugin, version or source URL clears the approvals and returns the request to `PENDING` (FR-019, US5-7). Every edit appears in `CatalogRequest.history`. An approved or rejected request cannot be edited (data-model `CatalogRequest.status`)

### Models and previewer

- [ ] T065 [P] [US5] Create `core/src/main/java/jenkins/plugins/catalog/SourceUrlPreview.java` with the fields `state`, `pluginId`, `version`, `requiredCore`, `dependencies`, `sizeBytes`, `httpStatus`, `contentType`, `bodyPrefix`, `errorKind` and `fetchedAt` (data-model `SourceUrlPreview.state`, `.pluginId`, `.version`, `.requiredCore`, `.dependencies`, `.sizeBytes`, `.httpStatus`, `.contentType`, `.bodyPrefix`, `.errorKind`, `.fetchedAt`)
- [ ] T066 [P] [US5] Create `core/src/main/java/jenkins/plugins/catalog/ArchiveManifestReader.java`, which reads the plugin's identity, version, required core and dependencies from the manifest of a plugin archive. It opens nothing from the network
- [ ] T067 [US5] Create `core/src/main/java/jenkins/plugins/catalog/SourceUrlPreviewer.java`. Accept only `http` and `https` (`SourceUrlPreview.errorKind` `UNSUPPORTED_SCHEME`, FR-016). Open connections through `hudson.ProxyConfiguration.open` (FR-044). Follow redirects. Enforce a 20-second deadline (`TIMEOUT`) and a 5 MB read limit (`TOO_LARGE`). Recognise an update-site JSON file by reusing the update center's parser, and a plugin archive through `ArchiveManifestReader`. Anything else gives `UNRECOGNISED` with the status, content type and the first 2 KB (`SourceUrlPreview.httpStatus`, `SourceUrlPreview.contentType`, `SourceUrlPreview.bodyPrefix`; FR-014, FR-015)
- [ ] T068 [US5] Add the `preview` field to `core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java` (data-model `CatalogRequest.preview`). In `CatalogRequestService`, fetch the preview when a request with a `CatalogRequest.sourceUrl` is filed or its source URL is edited. A failed preview sets the request to *Preview failed* and does not block saving (data-model `SourceUrlPreview.state`, FR-013, FR-015)

### Edits and views

- [ ] T069 [US5] In `core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java`, add the requester's edit of a pending request (FR-018). Only the requester can edit it. A justification-only edit keeps `CatalogRequest.approvals`. A change to `pluginId`, `requestedVersion` or `sourceUrl` clears `CatalogRequest.approvals`, sets `CatalogRequest.status` back to `PENDING`, re-fetches the preview if the source URL changed, and appends to `CatalogRequest.history`. Record `REQUEST_EDITED`
- [ ] T070 [US5] Add `requests/{id}/edit` POST (`R` and owner) to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` (contracts/catalog-web.md). Add the request detail to show the preview, the approvals and the mismatch when the preview's `pluginId` differs from the requested plugin (spec Edge Cases)
- [ ] T071 [P] [US5] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests/edit.jelly`. Update `requests/detail.jelly` (created in T026) to show the preview's fields, or the HTTP status, content type and body prefix when the preview failed

**Checkpoint**: Source URLs are previewed, and pending requests can be fixed without losing approvals they have not earned back.

---

## Phase 8: User Story 6 - Roll back a bad upgrade (Priority: P2)

**Goal**: A Steward queues a rollback of a catalog plugin for the next window, or runs it now with a safe restart. If the previous version is kept, the rollback restores it. If not, the Steward chooses a version the site still lists.

**Independent Test**: Upgrade a catalog plugin, roll it back with **Roll back**, and verify that the next window restores the previous version. Repeat with **Roll back now** and verify that it runs immediately with a safe restart (spec US6).

### Tests for User Story 6 ⚠️

- [ ] T072 [P] [US6] Extend `core/src/test/java/jenkins/plugins/catalog/CatalogRunnerTest.java`. Cover: rollback restores the `.bak` version at the next window (US6-1, research D6); **Roll back now** runs immediately and then restarts safely (US6-2, FR-033); with no `.bak`, the rollback target is one of the versions the site still lists (US6-3, FR-032); removing the entry before the window cancels the queued rollback (US6-4)

### Implementation

- [ ] T073 [US6] In `core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java`, run a `ROLLBACK` action (`CatalogAction.kind`). Restore the `.bak` version through the existing downgrade path (research D6, data-model `CatalogAction.kind`). When there is no `.bak`, use the version chosen by the Steward, which is stored in `CatalogAction.targetPolicy`, and check that the site still lists it (FR-032)
- [ ] T074 [US6] Add `entries/{id}/rollback` POST (`I`) and `entries/{id}/rollback-now` POST (`I`) to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. Queue the rollback for the next window, or call `CatalogRunner.runWindow(..., immediate)` followed by the safe restart (FR-033). Refuse plugins that are not in the catalog. Record `ACTION_QUEUED`
- [ ] T075 [US6] In `core/src/main/java/jenkins/plugins/catalog/CatalogEntryService.java`, when an entry is removed, set every `QUEUED` `ROLLBACK` action for that plugin to `CANCELLED` (data-model `CatalogAction.status`, US6-4)
- [ ] T076 [P] [US6] Add the rollback controls and the rollback target picker to `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/entries/index.jelly`. The picker offers only versions the site still lists. Use text labels, and keep the controls reachable by keyboard (FR-046)

**Checkpoint**: Rollback works both ways (at the next window and now), and removing an entry stops queued rollbacks.

---

## Phase 9: User Story 7 - Anyone can see what was installed, from where and by whom (Priority: P2)

**Goal**: Every user with Overall/Read can see the queue and history with the FR-034 fields, in HTML and in the same data as JSON. Completed actions are kept for 400 days. Every catalog change is audited. Overall/SystemRead users can read every page and change nothing.

**Independent Test**: Run one install and one rollback, open the Queue as a user with Overall/Read and as a user with Overall/SystemRead, confirm that every field is present and identical in the JSON form, and confirm that the audit log records each action with actor and timestamp (spec US7).

### Tests for User Story 7 ⚠️

- [ ] T077 [P] [US7] Create `core/src/test/java/jenkins/plugins/catalog/CatalogWebUiTest.java` (JenkinsRule with the HtmlUnit web client). Cover: the queue page shows the FR-034 fields to an `Overall/Read` user; `queue/api/json` validates against `contracts/queue-entry.schema.json` and matches the HTML page (FR-035, US7-1); an `Overall/SystemRead` user can open every read-only page and no action control is shown or accepted (FR-040, US7-2); the audit page is admin-only; each read-only page has an `api/json` form
- [ ] T078 [P] [US7] Create `core/src/test/java/jenkins/plugins/catalog/CatalogAuditTest.java`. Cover: every event in `data-model.md` `CatalogAuditRecord.eventType` (the FR-037 list) is written with the acting user and time (FR-037, SC-004); a token never appears in the audit log (FR-011); a scheduled window is recorded with the actor `system`
- [ ] T079 [US7] Extend `core/src/test/java/jenkins/plugins/catalog/CatalogStoreTest.java` with pruning. Terminal actions and history are removed 400 days after `CatalogAction.finishedAt` (FR-036). The audit log follows the same 400-day retention (research D10). Prune during the daily tick (T082)

### Implementation

- [ ] T080 [P] [US7] Create `core/src/main/java/jenkins/plugins/catalog/CatalogJson.java`, which serialises `CatalogAction` to the object in `contracts/queue-entry.schema.json`. It includes `statusText` from `CatalogActionStatus.statusText()` and a `site` object with `id`, `displayName` and `private` (data-model `CatalogAction.site`, `.downloadUrl`, `.sha256`, `.queuedBy`, `.requestId`, `.status`, `.advisoryUrl`, `.queuedAt`, `.startedAt`, `.finishedAt`)
- [ ] T081 [US7] Add to `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java` a `pruneOlderThan(400 days)` for terminal actions and their history, and an audit-log prune that rewrites `audit.log` without the expired lines (FR-036, research D10)
- [ ] T082 [P] [US7] Create `core/src/main/java/jenkins/plugins/catalog/CatalogPruneWork.java` as a daily `PeriodicWork` that calls `CatalogStore.pruneOlderThan` (FR-036)
- [ ] T083 [US7] Add to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: `queue/` GET (`R`, paginated, with FR-034 fields and history older than 400 days hidden); `queue/api/json` (`R`) that uses `CatalogJson`, so both forms carry the same data (FR-034, FR-035)
- [ ] T084 [P] [US7] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/queue/index.jelly`. It shows plugin, resolved version, site, download URL, SHA-256, who queued it, the request, status as text and timestamps (FR-034, FR-046)
- [ ] T085 [US7] Add to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: `requests/api/json` (`R`), without other requesters' private edit history (contracts/catalog-web.md); and `audit/` GET (`A`). `audit/` is also readable with `Overall/SystemRead` (contracts/catalog-web.md)
- [ ] T086 [P] [US7] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/audit/index.jelly`
- [ ] T087 [US7] Enforce `Overall/SystemRead` read-only access in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. On every read-only page, hide action controls for `SYSTEM_READ`-only users. Refuse every POST for them with 403 (FR-040, contracts/catalog-web.md). Also complete the FR-039 matrix in `core/src/test/java/jenkins/plugins/catalog/CatalogPermissionsTest.java`
- [ ] T088 [P] [US7] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly` as the overview: catalog on or off, the next window, a queue summary and a link to each page (contracts/catalog-web.md, `/pluginCatalog/`)

**Checkpoint**: Queue, history, audit and retention work for every role. The catalog is complete for v1.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Compatibility, accessibility, localisation, API hygiene and the validation runs.

- [ ] T089 Add a link from the Plugins page to `/pluginCatalog/` in `core/src/main/java/hudson/PluginManager.java` and its Jelly view, with no behaviour change to Manage Jenkins → Plugins (FR-041, contracts/catalog-web.md Compatibility)
- [ ] T090 Run the existing `hudson.model.UpdateCenterTest` and the Plugin Manager tests unchanged after the hooks in T004 and T005, and confirm they still pass (FR-041, plan Constitution Check)
- [ ] T091 [P] Complete the English strings in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/Messages.properties`, including every `CatalogActionStatus.statusText()` value and every error message in contracts/catalog-web.md (plan Constitution Check)
- [ ] T092 [P] Add `@since TODO` to every new public type and method in `core/src/main/java/jenkins/plugins/catalog/`, and confirm that the repository's `update-since-todo.py` check passes (plan Constitution Check)
- [ ] T093 Check accessibility in `core/src/test/java/jenkins/plugins/catalog/CatalogWebUiTest.java`. Every catalog page is keyboard-operable, every control has a label, and status is given as text, not colour alone (FR-045, FR-046, SC-010)
- [ ] T094 [P] Reconcile `contracts/catalog-web.md` with the routes implemented in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. Update the contract if a route changed during implementation
- [ ] T095 Run `mvn spotless:apply`, then `mvn -pl core test -Dtest='jenkins.plugins.catalog.*Test,hudson.model.UpdateCenterTest'` (quickstart.md Automated checks)
- [ ] T096 Run the quickstart.md validation scenarios A to G on a controller with the catalog on. Also time a window with 40 queued actions against SC-006 (under 15 minutes on a design-partner controller). Record the results in the feature's notes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3–9)**: All depend on Foundational. US1 → US2 → US3 is the recommended order because it is the priority order in spec.md and the order in which the flow is usable. US4 and US5 can follow US3 in either order. US6 needs US2 (runner) and US3 (entries). US7 needs the queue data from US2 and the audit records from every story.
- **Polish (Phase 10)**: Depends on the stories that are being shipped.

### User Story Dependencies

- **US1 (P1)**: Foundational only. Approval creates entries and queues actions (T024). Those actions run only after US2 (window) and US3 (enable).
- **US2 (P1)**: Needs the entries and actions from US1 and the foundation. Runs actions only when `CatalogSettings.enabled` is true (US3).
- **US3 (P1)**: Needs the foundation. Turns the catalog on, which US2 and US1 need in order to run anything.
- **US4 (P2)**: Needs the foundation and the runner's site order (T059 touches `CatalogRunner.java` after US2).
- **US5 (P2)**: Needs the request model and service from US1 (T020–T024). Edit rules extend the same service.
- **US6 (P2)**: Needs the runner from US2 and the entries from US3.
- **US7 (P2)**: Needs the queue from US2 and the records from all stories. Retention and the audit tests cover them all.

### Within Each User Story

- Tests come first and must fail before the implementation they cover.
- Models before services. Services before web actions. Web actions before views.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T002 and T003 can run in parallel.
- Foundational: the enums T008–T012 and the models T013–T015 are different files and can run in parallel. T016, T017 and T018 follow them.
- US1: T019, T020 and T026 can run in parallel. T021–T025 and T027 touch shared files and run in order.
- US2: T028, T029 and T030 (tests), T031 and T032 (different files) can run in parallel. T033–T039 all touch `CatalogRunner.java` and run in order.
- US3: T042 and T043 (tests) and T051 and T052 (views) can run in parallel.
- US4: T053 (test) and T062 (views) can run in parallel. T054 and T055 are the same file and run in order.
- US5: T063, T065 and T066 can run in parallel. T067 follows T066.
- US6: T076 (view) can run alongside T073–T075.
- US7: T077, T078, T080, T082, T084, T086 and T088 are different files and can run in parallel.
- Polish: T091, T092 and T094 can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch the request test, the request model and the request view together:
Task: "CatalogRequestWorkflowTest in core/src/test/java/jenkins/plugins/catalog/CatalogRequestWorkflowTest.java"
Task: "CatalogRequest model in core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java"
Task: "Request views in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: File and approve a request on its own (the approval queues an action, but nothing installs yet)

### Recommended First Delivery (US1 + US2 + US3)

On its own, US1 cannot deliver an installed plugin. The catalog is off by default (FR-042), and nothing runs until an administrator turns it on (US3). The smallest useful delivery is therefore:

1. Phases 1–2
2. Phase 3 (US1), Phase 4 (US2) and Phase 5 (US3)
3. **STOP and VALIDATE**: quickstart.md scenarios A, B and C

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 + US3 → request, approve, enable and install (recommended first delivery)
3. US4 → private sites
4. US5 → source URL preview and request edits
5. US6 → rollback
6. US7 → queue, history, audit and retention
7. Polish → compatibility, accessibility and validation

### Parallel Team Strategy

With multiple developers, after Phase 2:

1. Developer A: US1 (requests) and then US5 (source URL and edits)
2. Developer B: US2 (runner) and then US6 (rollback)
3. Developer C: US3 (administration) and US4 (private sites)
4. US7 starts once the queue data from US2 exists

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps each task to its user story for traceability
- Each user story should be independently completable and testable
- Tests were written first and should fail before the code they cover
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Avoid tasks that touch the same file in parallel: `CatalogRunner.java`, `PluginCatalog.java`, `CatalogRequestService.java`, `CatalogStore.java` and `CatalogEntryService.java` are each edited by several tasks, and those tasks run in order

### Decisions recorded for task generation

No one was available to answer, so these choices were made in place of clarification:

1. **Tests included.** The spec does not request test-first development. Tests are included because plan.md's Constitution Check and Testing sections, and `CONTRIBUTING.md`, require them, and the plan names the test classes.
2. **Test-only additions to plan's list.** `CatalogAdministrationTest.java` (T043), `CatalogAuditTest.java` (T078) and `CatalogTestFixtures.java` (T003) are not in plan.md's list. They cover FR-001/FR-003, FR-037 and the test fixtures plan.md describes. Add them to the plan's test list when it is next updated.
3. **Helper classes added to plan's list.** `CatalogSiteService`, `CatalogEntryService`, `CatalogRequestService`, `CatalogJson`, `ArchiveManifestReader`, `CatalogPruneWork`, and the enums (`CatalogActionKind`, `CatalogActionStatus`, `CatalogRequestStatus`) are not in plan.md's list. They split the services out of the web layer and keep `PluginCatalog.java` to routing. They sit in the same package.
4. **Resource path.** `Messages.properties` is placed at `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/`, as plan.md lists. This matches the per-class bundle convention in `core/src/main/resources/hudson/model/`.
5. **Edit rule.** Justification-only edits keep approvals, and any change to plugin, version or source URL clears them, as the spec's Assumptions (FR-019) record. Tasks follow that rule.
6. **Open product items** (research R1–R4) are not decided here. Their defaults from research.md are used, and T059 keeps site precedence as in research D4.
