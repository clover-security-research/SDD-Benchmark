# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not generated. The specification does not request tests, and the constitution (`.specify/memory/constitution.md`) is still an unfilled template with no test gate. plan.md lists test files and a JUnit/Jenkins-harness approach; add them as a follow-up if TDD or test coverage is wanted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Citation convention**: Constrained fields are cited as `data-model.md` `Entity.field` in the task that implements them. The canonical constraint lives in data-model.md and is not restated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7, matching spec.md)
- Include exact file paths in descriptions

## Path Conventions

Jenkins core feature (plan.md, Structure Decision):

- Java: `core/src/main/java/jenkins/plugins/catalog/` (new package), plus small edits to `core/src/main/java/hudson/model/UpdateSite.java`, `core/src/main/java/hudson/model/UpdateCenter.java`, `core/src/main/java/hudson/PluginManager.java`
- Views: `core/src/main/resources/jenkins/plugins/catalog/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package layout and build baseline

- [ ] T001 Create the package and resource directories `core/src/main/java/jenkins/plugins/catalog/`, `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/` and `core/src/main/resources/jenkins/plugins/catalog/CatalogSettings/` (plan.md, Source Code)
- [ ] T002 Confirm the baseline compiles with `mvn -pl core -am -DskipTests compile` from the repository root, using `core/pom.xml` (quickstart.md, section 1)
- [ ] T003 [P] Create `core/src/main/java/jenkins/plugins/catalog/Messages.java` and `core/src/main/resources/jenkins/plugins/catalog/Messages.properties` with English keys for catalog page labels, status names (`Skipped — security warning`, `Failed — checksum mismatch`, `Failed — not listed on any site`, `Cancelled — removed from catalog`, `Cancelled — permission withdrawn`) and audit/error text (spec.md, FR-043; plan.md, Views)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core persistence, permissions, audit and the catalog root action. MUST be complete before any user story work.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogPermissions.java`: a `PermissionGroup` with id `Plugins` and a `Permission` named `Install` with `impliedBy = Jenkins.ADMINISTER`. Do not imply it from `Jenkins.MANAGE` (FR-034, FR-035, research.md R2)
- [ ] T005 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogAudit.java`: write one tab-separated record per event in the format in `contracts/audit-log.md` (`timestamp`, `actor`, `event`, `objectType`, `objectId`, `detail`). Send records to a dedicated logger with a FileHandler at `$JENKINS_HOME/logs/plugin-catalog-audit.log` and mirror them at INFO to the `jenkins.plugins.catalog` logger. Replace tabs and line breaks in `detail` with spaces, and strip credential query parameters from URLs (FR-038, FR-007, research.md R11). Cite `data-model.md` `AuditRecord.at`, `AuditRecord.actor`, `AuditRecord.event`, `AuditRecord.objectType`, `AuditRecord.objectId`, `AuditRecord.detail` (detail is redacted; never contains a token)
- [ ] T006 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` with fields `pluginId`, `policy` (enum `PINNED`, `LATEST_PATCH`, `LATEST`), `pinnedVersion`, `notes`, `addedBy`, `addedAt`, `requestId`. Cite `data-model.md` `CatalogEntry.pluginId` (required, unique), `CatalogEntry.policy` (`LATEST` only when latestPolicyEnabled; `LATEST_PATCH` needs a derivable version line), `CatalogEntry.pinnedVersion` (required when PINNED), `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.requestId` (FR-003)
- [ ] T007 [P] Create `core/src/main/java/jenkins/plugins/catalog/CatalogSettings.java`: singleton persisted to `plugin-catalog.xml` with fields `enabled`, `latestPolicyEnabled`, `maintenanceWindowCron` (validated with `hudson.scheduler.CronTabList`, controller time zone) and `seededAt`. Cite `data-model.md` `CatalogSettings.enabled` (default `false`), `CatalogSettings.latestPolicyEnabled` (default `false`), `CatalogSettings.maintenanceWindowCron` (nullable, null means no schedule), `CatalogSettings.seededAt` (nullable) (FR-001, FR-022, FR-044)
- [ ] T008 Create `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java`: a `Saveable` root that persists `CatalogSettings` and the `CatalogEntry` list through `XmlFile` at `$JENKINS_HOME/plugin-catalog.xml`. Provide `findEntry`, `addEntry`, `removeEntry` and enforce one entry per plugin. Cite `data-model.md` `CatalogEntry.pluginId` (unique), `CatalogEntry.policy` (LATEST only when `CatalogSettings.latestPolicyEnabled`), `CatalogEntry.pinnedVersion` (required for PINNED). Depends on T006, T007
- [ ] T009 [P] Create `core/src/main/java/jenkins/plugins/catalog/QueueAction.java` with fields `id`, `pluginId`, `actionType` (enum `INSTALL`, `UPGRADE`, `ROLLBACK`), `requestedVersion`, `resolvedVersion`, `siteId`, `downloadUrl`, `sha256`, `queuedBy`, `queuedAt`, `requestId`, `status` (enum `QUEUED`, `RUNNING`, `INSTALLED`, `SKIPPED`, `FAILED`, `CANCELLED`), `statusDetail`, `startedAt`, `finishedAt`. Cite `data-model.md` `QueueAction.pluginId` (must be a catalog entry at queue and run time), `QueueAction.actionType`, `QueueAction.requestedVersion`, `QueueAction.resolvedVersion`, `QueueAction.siteId`, `QueueAction.downloadUrl`, `QueueAction.sha256`, `QueueAction.queuedBy`, `QueueAction.queuedAt`, `QueueAction.requestId`, `QueueAction.status`, `QueueAction.statusDetail`, `QueueAction.startedAt`, `QueueAction.finishedAt` (FR-031)
- [ ] T010 Create `core/src/main/java/jenkins/plugins/catalog/ActionQueue.java`: a `Saveable` persisting `QueueAction` records to `$JENKINS_HOME/plugin-catalog-queue.xml`, with sequential ids. Persist each state transition before the next action starts. Implement the transitions in `data-model.md` (State transitions, `QueueAction.status`). Prune terminal records after 400 days (FR-033). On startup, reset `RUNNING` to `QUEUED` only when no completion record exists (research.md R4). Depends on T009
- [ ] T011 Create `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: a `RootAction` at `/plugin-catalog` with its `@Extension` registration. Pages require `Jenkins.READ`. Provide helpers `canQueueInstall()` (Plugins/Install) and `canAdminister()` (Overall/Administer), and treat `Overall/SystemRead` as read-only (contracts/web-endpoints.md; FR-035, FR-036). Depends on T004, T008, T010

**Checkpoint**: Foundation ready. Persistence, permissions, audit and the root action exist. User story work can now begin.

---

## Phase 3: User Story 1 - Steward installs a catalog plugin at the maintenance window (Priority: P1) 🎯 MVP

**Goal**: An administrator turns on the catalog, which seeds every installed plugin as a *Pinned* entry. A Plugin Steward queues Install or Upgrade for a catalog plugin. The action runs at a maintenance window or on **Apply now**, and ends with a safe restart.

**Independent Test**: With the catalog enabled and a Steward account, queue an install of a catalog plugin that is not yet installed. Trigger the window, or click **Apply now** as an administrator. Confirm the plugin and its dependencies are installed, the controller restarted safely, and the queue entry reads *Installed* with the resolved version and download URL (spec.md, User Story 1).

### Enabling the catalog and seeding

- [ ] T012 [US1] Modify `core/src/main/java/hudson/PluginManager.java` (minimal change): expose a snapshot of installed plugins (short name to installed version) for catalog seeding, with no behaviour change (FR-002, plan.md, Source Code)
- [ ] T013 [US1] Extend `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java` with first-enable seeding (FR-002): create one `PINNED` entry per installed plugin at its installed version, with `addedBy` = `system`. Set `seededAt`. Re-enabling must not re-seed. Cite `data-model.md` `CatalogSettings.seededAt`, `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`. Depends on T012
- [ ] T014 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogSettings.java`: add the `GlobalSecurityConfiguration` descriptor for the security settings section. The catalog is off by default (`CatalogSettings.enabled`). Enabling and disabling write `catalog.enabled` / `catalog.disabled` to the audit log (FR-001, FR-044, contracts/audit-log.md). Depends on T013
- [ ] T015 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogSettings/config.jelly`: the **Plugin catalog** on/off control in Manage Jenkins → Security, rendered with the existing Jenkins form components (FR-043)

### Queueing and version resolution

- [ ] T016 [US1] Create `core/src/main/java/jenkins/plugins/catalog/VersionResolver.java`: resolve a `PINNED` entry, and an explicit requested version, to a version that the plugin's site lists (`pinnedVersion` for PINNED). Cite `data-model.md` `CatalogEntry.pinnedVersion`, `QueueAction.resolvedVersion` (FR-023)
- [ ] T017 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doQueueAction(pluginId, actionType, version)` for INSTALL and UPGRADE. It requires Plugins/Install. A plugin that is not a catalog entry is refused, with a `catalog.access_denied` audit record (FR-005, US1 scenario 5). A valid request creates a `QUEUED` action and writes `action.queued`. Nothing installs here (FR-021). Cite `data-model.md` `QueueAction.pluginId`, `QueueAction.actionType`, `QueueAction.requestedVersion`, `QueueAction.queuedBy`, `QueueAction.queuedAt`, `QueueAction.status`. Depends on T016
- [ ] T018 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doAddEntry`, `doEditEntry`, `doRemoveEntry` (Overall/Administer, FR-035). Removing an entry does not uninstall the plugin; it stops further catalog installs, upgrades and rollbacks (FR-004). Write `entry.added` / `entry.edited` / `entry.removed`. Cite `data-model.md` `CatalogEntry.notes` (optional, max length enforced at form level), `CatalogEntry.addedBy`. Depends on T017

### Maintenance window and window execution

- [ ] T019 [US1] Create `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindow.java`: an `AsyncPeriodicWork` that wakes every minute and checks the stored cron with `CronTabList` in the controller time zone. It takes no action when no schedule is set. Overlapping windows wait for the running one (FR-022, research.md R4). Cite `data-model.md` `MaintenanceWindow.cron`, `MaintenanceWindow.running`, `MaintenanceWindow.lastStartedAt`, `MaintenanceWindow.lastFinishedAt`
- [ ] T020 [US1] Modify `core/src/main/java/hudson/model/UpdateCenter.java`: add an internal batch-install entry point, usable only by `WindowRunner` and not reachable from web requests. It uses `InstallationJob` and `CompleteBatchJob`, so a dependency shared by several actions is installed once (FR-023, FR-024, research.md R4)
- [ ] T021 [US1] Modify `core/src/main/java/hudson/model/UpdateCenter.java`: add an internal safe-restart entry point that waits for running builds, as `doSafeRestart` does today. It does not check `Jenkins.ADMINISTER`, because a window is not a user action (FR-026, research.md R6). Depends on T020
- [ ] T022 [US1] Create `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: one window run, serialised with the `MaintenanceWindow` lock. Write `window.started` and `window.finished` with actor `system`. Refresh every site's metadata with `UpdateSite.updateDirectly`. Resolve each `QUEUED` action, then process the actions in order. Record the status of each action as it completes, and continue after a failure (FR-023, spec.md US1 scenario 6). Cite `data-model.md` `QueueAction.status`, `QueueAction.startedAt`, `QueueAction.finishedAt`. Depends on T019, T020
- [ ] T023 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: re-validate each action before it installs (research.md R6). If the plugin is no longer a catalog entry, set `CANCELLED — removed from catalog`. If the queuer no longer holds Plugins/Install or Overall/Administer, set `CANCELLED — permission withdrawn`. Cite `data-model.md` `QueueAction.queuedBy`, `QueueAction.pluginId`. Depends on T022
- [ ] T024 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: install INSTALL and UPGRADE actions through the batch from T020, so shared dependencies are installed once (FR-024). Verify the SHA-256 against the site metadata. On a mismatch set `FAILED — checksum mismatch`. On an unreachable download set `FAILED` with the reason, and set `FAILED — not listed on any site` when no site lists it. Record `resolvedVersion`, `siteId`, `downloadUrl` (token stripped) and `sha256`. Write `action.install.result`. Cite `data-model.md` `QueueAction.resolvedVersion`, `QueueAction.siteId`, `QueueAction.downloadUrl`, `QueueAction.sha256`, `QueueAction.statusDetail`. Depends on T023
- [ ] T025 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: log `download.start` and `download.finish` at INFO through `CatalogAudit`, with plugin, version and source (credentials stripped) (FR-039, contracts/audit-log.md). Depends on T024
- [ ] T026 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: after all installs complete, perform one safe restart through the entry point from T021. Skip the restart when nothing was installed (FR-026, spec.md edge case "completes without a restart"). Depends on T024, T021
- [ ] T027 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doApplyNow` (Overall/Administer, FR-027). It calls the same `WindowRunner` as the scheduled window. Depends on T026
- [ ] T028 [US1] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doSaveSettings` (Overall/Administer). It sets `maintenanceWindowCron`, validated with `CronTabList`; null means no schedule. Write an audit record. Cite `data-model.md` `CatalogSettings.maintenanceWindowCron` (FR-022). Depends on T027

### Pages for US1

- [ ] T029 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/settings.jelly`: maintenance window cron field, the catalog on/off display, and the **Apply now** button. Show the controls only to Overall/Administer (FR-022, FR-027, FR-036)
- [ ] T030 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/index.jelly`: the catalog list with each entry's policy, pinned or installed version and notes. Show **Install** and **Upgrade** to Plugins/Install holders, and entry controls only to Overall/Administer (FR-035, FR-043)
- [ ] T031 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/queue.jelly`: the queue page showing plugin, resolved version, site, download URL, SHA-256, queued by, status and timestamps. Queued actions show *Queued*, and finished ones show *Installed*, *Failed* or *Cancelled* with their reason (FR-031)

**Checkpoint**: User Story 1 works end to end: enable, queue, window or **Apply now**, install, safe restart, queue shows *Installed*.

---

## Phase 4: User Story 2 - Developer requests a plugin and it is approved by two reviewers (Priority: P1)

**Goal**: Any Overall/Read user files a request for a plugin chosen from a registered site. Two different reviewers approve it. The approval creates or reuses a catalog entry and queues the install linked to the request.

**Independent Test**: As a user with Overall/Read only, file a request for a plugin available on a registered site. As two different users with Plugins/Install, approve it. Confirm the catalog gains an entry with the requested policy, the queue gains an install linked to the request, and the history shows both approvals with users and times (spec.md, User Story 2).

- [ ] T032 [US2] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java` with fields `id`, `requester`, `pluginId`, `requestedVersion`, `pinRequested`, `siteId`, `justification`, `approvals`, `status`, `decision`, `history`, `createdAt`, plus nested `Approval` (`userId`, `approvedAt`, `artifact`) and `HistoryEvent` (`type`, `userId`, `at`, `detail`). Cite `data-model.md` `CatalogRequest.id` (sequential), `CatalogRequest.requester`, `CatalogRequest.pluginId`, `CatalogRequest.requestedVersion`, `CatalogRequest.pinRequested` (default `false`), `CatalogRequest.siteId`, `CatalogRequest.justification` (required), `CatalogRequest.approvals`, `CatalogRequest.status`, `CatalogRequest.decision`, `CatalogRequest.history`, `CatalogRequest.createdAt`, `Approval.userId`, `Approval.approvedAt`, `Approval.artifact`, `HistoryEvent.type` (FR-013, FR-019)
- [ ] T033 [US2] Create `core/src/main/java/jenkins/plugins/catalog/CatalogRequestStore.java`: a `Saveable` persisting requests to `$JENKINS_HOME/plugin-catalog-requests.xml`, with sequential ids and pruning of terminal requests after 400 days (FR-033). Cite `data-model.md` `CatalogRequest.id`. Depends on T032
- [ ] T034 [US2] Create `core/src/main/java/jenkins/plugins/catalog/RequestService.java`: file a request (Overall/Read). The plugin is chosen from a registered site, with an optional version. Justification is required. The request is saved as `PENDING` with the requester and time, and `request.filed` is audited (FR-013, US2 scenario 1). Cite `data-model.md` `CatalogRequest.pluginId`, `CatalogRequest.requestedVersion`, `CatalogRequest.justification`, `CatalogRequest.status`, `CatalogRequest.requester`. Depends on T033
- [ ] T035 [US2] Modify `core/src/main/java/jenkins/plugins/catalog/RequestService.java`: edit a pending request, by its requester only (FR-017). Changing `pluginId` or `requestedVersion` clears the approvals and writes `request.approval_cleared`. A justification-only edit keeps them (FR-018). Each edit adds a `HistoryEvent` of type `EDITED` and writes `request.edited`. A non-pending request cannot be edited. Cite `data-model.md` `HistoryEvent.type`, `CatalogRequest.history`. Depends on T034
- [ ] T036 [US2] Modify `core/src/main/java/jenkins/plugins/catalog/RequestService.java`: approve and reject. Approval requires Plugins/Install or Overall/Administer. Approvals are keyed by user id, so a repeat by the same user is ignored. The requester's own approval counts (spec.md Assumptions). Two distinct approvals set `APPROVED`. Reject requires a comment, sets `REJECTED` and records the `decision`. Write `request.approved` and `request.rejected`. Cite `data-model.md` `CatalogRequest.approvals`, `CatalogRequest.status`, `CatalogRequest.decision`, `Approval.userId`, `Approval.approvedAt`, `HistoryEvent.type` (FR-019, US2 scenarios 2, 3 and 6). Depends on T035
- [ ] T037 [US2] Modify `core/src/main/java/jenkins/plugins/catalog/RequestService.java`: when a request becomes `APPROVED` (FR-020), create a catalog entry with policy `LATEST_PATCH`, or `PINNED` to `requestedVersion` when `pinRequested` is set. If an entry already exists, reuse it and do not create a duplicate. Queue an INSTALL (or UPGRADE) action linked to the request. Add an `APPLIED_TO_CATALOG` history event and write `entry.added` and `action.queued`. Cite `data-model.md` `CatalogEntry.policy`, `CatalogEntry.requestId`, `CatalogRequest.pinRequested`, `CatalogRequest.requestedVersion`, `QueueAction.requestId`. Depends on T036, T017
- [ ] T038 [US2] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doFileRequest`, `doEditRequest`, `doApproveRequest` and `doRejectRequest` as `@RequirePOST` actions with the permissions in contracts/web-endpoints.md. Approving or editing a non-pending request returns a form error. Depends on T037
- [ ] T039 [P] [US2] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/requests.jelly`: the request list, filterable by status (contracts/web-endpoints.md)
- [ ] T040 [P] [US2] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/request.jelly`: the request page showing plugin, version to be installed, dependencies, any active security warnings (`UpdateSite.Warning`), the site and a warning if the site is no longer listed, approvals, and history. Show approve and reject only to Plugins/Install or Overall/Administer holders (FR-016, spec.md edge case)
- [ ] T041 [P] [US2] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/newRequest.jelly`: the request form for a plugin chosen from a registered site, with an optional version and a justification (FR-013). The source-address field is added in Phase 6

**Checkpoint**: User Stories 1 and 2 both work. Together they are the MVP catalog, as spec.md states for the P1 stories.

---

## Phase 5: User Story 3 - Team registers a private update site for in-house plugins (Priority: P2)

**Goal**: Users with Plugins/Install register a private update site with its own signing certificate and optional protected token. The site is checked before the Jenkins project site, and its metadata is accepted only when signed by its own certificate.

**Independent Test**: Register a private site that serves signed metadata for a plugin also available publicly. Confirm **Test connection** reports the plugin count and a valid signature, place the site first, resolve a catalog entry, and confirm the installed version and download source come from the private site (spec.md, User Story 3).

- [ ] T042 [US3] Modify `core/src/main/java/hudson/model/UpdateSite.java`: add optional fields `signingCertificate` (PEM), `accessToken` (`hudson.util.Secret`), `tokenParameter` (default `token`), `owner` and `createdAt`, persisted with `UpdateCenter.xml`. Existing sites are unchanged. Cite `data-model.md` `PrivateUpdateSite.id`, `PrivateUpdateSite.name`, `PrivateUpdateSite.url` (HTTP or HTTPS), `PrivateUpdateSite.signingCertificate` (nullable), `PrivateUpdateSite.accessToken` (nullable, protected), `PrivateUpdateSite.tokenParameter` (default `token`), `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt` (FR-006, FR-045)
- [ ] T043 [US3] Modify `core/src/main/java/hudson/model/UpdateSite.java`: verify a private site's metadata against its registered certificate, using `verifySignatureInternal` and `getJsonSignatureValidator`. Reject metadata that is not signed by it. A site without a certificate keeps the Jenkins project certificate. The `DownloadService.signatureCheck` property still applies to all sites (FR-008, FR-046, research.md R5). Cite `data-model.md` `PrivateUpdateSite.signingCertificate`. Depends on T042
- [ ] T044 [US3] Modify `core/src/main/java/hudson/model/UpdateSite.java`: append the token as the query parameter named by `tokenParameter` when reading metadata or downloading from that site only. The token is never logged or returned to a page (FR-007, research.md R5). Cite `data-model.md` `PrivateUpdateSite.accessToken`, `PrivateUpdateSite.tokenParameter`. Depends on T043
- [ ] T045 [US3] Modify `core/src/main/java/hudson/model/UpdateCenter.java`: add a site-ordered lookup helper. Private sites come before the Jenkins project site, in `position` order. Existing custom sites keep their position and behaviour (FR-009, FR-045). Cite `data-model.md` `PrivateUpdateSite.position`
- [ ] T046 [US3] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doRegisterSite` (Plugins/Install). It takes a name, a metadata URL (HTTP or HTTPS), a PEM certificate, an optional token and a token parameter name (default `token`). It records the owner and creation time, stores the token as a `Secret`, never echoes it, and writes `site.added`. Cite `data-model.md` `PrivateUpdateSite.name`, `PrivateUpdateSite.url`, `PrivateUpdateSite.signingCertificate`, `PrivateUpdateSite.accessToken`, `PrivateUpdateSite.tokenParameter`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt` (FR-006, FR-007). Depends on T045
- [ ] T047 [US3] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doEditSite` and `doDeleteSite`. Allowed for the owner with Plugins/Install, or for Overall/Administer. Other Stewards are refused. Deleting a site does not uninstall plugins from it (FR-011). Replacing a certificate rejects metadata until the new one is registered and writes `site.certificate_replaced`. Write `site.edited` and `site.deleted`. Cite `data-model.md` `PrivateUpdateSite.owner`. Depends on T046
- [ ] T048 [US3] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doReorderSites` (Overall/Administer, writes `site.reordered`) and `doConvertSite` (Overall/Administer). Conversion keeps the site's position unless the administrator chooses otherwise (FR-012, FR-035). Depends on T047
- [ ] T049 [US3] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doTestSite`. It fetches the metadata through the proxy and returns the plugin count and the signature result `VALID`, `INVALID` or `NOT_CHECKED`, without showing the token. A failed signature is shown and audited as `site.signature_failed` (FR-010, US3 scenario 3). Depends on T048
- [ ] T050 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/sites.jelly`: the sites page with drag ordering, **Test connection** results, edit and delete rules, a token field that shows only a placeholder after save, and signature failures (FR-009, FR-010, FR-011, FR-043)

**Checkpoint**: Private sites can be registered, tested, ordered and used by the window.

---

## Phase 6: User Story 4 - Requester pastes a vendor URL and sees what it contains (Priority: P2)

**Goal**: A request can use a source address (update-site metadata or a direct plugin file link). The system fetches and previews it, and shows the HTTP status, content type and the first 2 KB when the link is broken.

**Independent Test**: File requests with a valid direct plugin file link, a link to a sign-in page, and a link that returns 404. Confirm the valid link shows the plugin id, version, core requirement and dependencies, and the other two show status, content type and the beginning of the response (spec.md, User Story 4).

- [ ] T051 [US4] Create `core/src/main/java/jenkins/plugins/catalog/SourcePreviewService.java`: fetch a source address. Allow HTTP and HTTPS only, and follow redirects with a fixed hop limit, checking each hop. Use `hudson.ProxyConfiguration`, a 20-second total timeout and a 5 MB read cap (FR-014, FR-041, FR-042, research.md R7). Return a status of `OK`, `HTTP_ERROR`, `TIMEOUT`, `TOO_LARGE`, `UNRECOGNISED` or `NETWORK_ERROR`. Cite `data-model.md` `SourcePreview.status`, `SourceRef.address` (HTTP or HTTPS only; redacted in UI and logs)
- [ ] T052 [US4] Modify `core/src/main/java/jenkins/plugins/catalog/SourcePreviewService.java`: parse a direct plugin file (plugin id, version, required Jenkins version, dependencies, size, computed SHA-256) and update-site metadata, including the script-wrapped form, into `candidates` for the requester to pick from. Set `SourceRef.kind` (`UPDATE_SITE_METADATA` or `PLUGIN_FILE`). Cite `data-model.md` `SourcePreview.pluginId`, `SourcePreview.version`, `SourcePreview.requiredJenkins`, `SourcePreview.dependencies`, `SourcePreview.sizeBytes`, `SourcePreview.sha256`, `SourcePreview.candidates`, `SourceRef.kind`, `SourcePreview.fetchedAt` (FR-014, US4 scenarios 1 and 2). Depends on T051
- [ ] T053 [US4] Modify `core/src/main/java/jenkins/plugins/catalog/SourcePreviewService.java`: for `HTTP_ERROR` and `UNRECOGNISED`, return `httpStatus`, `contentType` and the first 2 KB of the response as `leadingBytes`. Show the timeout and size-limit messages (FR-015, US4 scenario 5). Cite `data-model.md` `SourcePreview.httpStatus`, `SourcePreview.contentType`, `SourcePreview.leadingBytes`. Depends on T052
- [ ] T054 [US4] Modify `core/src/main/java/jenkins/plugins/catalog/RequestService.java`: accept a source address on file and edit. The preview is fetched on each of those (FR-014). The request is refused unless `preview.status` is `OK` (FR-015). Store `source`, `preview` and the candidate chosen by the requester. A change to the source address clears the approvals (FR-018), and the approved artifact snapshot includes the preview SHA-256. Cite `data-model.md` `CatalogRequest.source`, `CatalogRequest.preview` (required before submission for source requests), `SourceRef.address`, `SourceRef.kind`, `SourcePreview.status`, `SourcePreview.sha256`, `Approval.artifact`. Depends on T053, T035, T036
- [ ] T055 [US4] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doPreviewSource` as a POST with Overall/Read (contracts/web-endpoints.md). It returns the preview without caching. Depends on T053
- [ ] T056 [US4] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: a direct-link request installs from its request source, which a site list cannot override (research.md R7). Verify the downloaded SHA-256 against the approved artifact. On a mismatch set `FAILED — checksum mismatch`. An unreachable source sets `FAILED` with the reason, and the catalog entry is kept (spec.md edge case). Cite `data-model.md` `QueueAction.sha256`, `QueueAction.downloadUrl`. Depends on T054, T024
- [ ] T057 [US4] Modify `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/newRequest.jelly`: add the source address field with a live preview. Show plugin id, version, required Jenkins version, dependencies and size on success, or status, content type and the first 2 KB on failure. Disable submit until the preview is `OK` (FR-014, FR-015, FR-043). Depends on T055, T041

**Checkpoint**: Source-address requests work, and broken links are diagnosed without contacting an administrator.

---

## Phase 7: User Story 5 - Approved plugin stays patched without a new request (Priority: P2)

**Goal**: A `LATEST_PATCH` entry is raised to the newest same-line version at each window. A version with an active security warning is never installed.

**Independent Test**: Hold a catalog entry on *Latest patch* at an installed version, publish a newer patch on a site, run the window, and confirm the patch is installed. Then publish a newer version with an active security warning and confirm it is skipped with the advisory link (spec.md, User Story 5).

- [ ] T058 [US5] Modify `core/src/main/java/jenkins/plugins/catalog/VersionResolver.java`: resolve `LATEST_PATCH` to the newest version in the same derived major.minor line. Compare with the `PluginManager` version ordering, ignore suffixes when comparing candidates, and refuse with a clear message when no numeric line can be derived (research.md R9). Gate `LATEST` behind `CatalogSettings.latestPolicyEnabled`. Cite `data-model.md` `CatalogEntry.policy`, `CatalogSettings.latestPolicyEnabled` (FR-023)
- [ ] T059 [US5] Modify `core/src/main/java/jenkins/plugins/catalog/VersionResolver.java`: a `PINNED` entry is not changed by a window (US5 scenario 3). A version with an active `UpdateSite.Warning` is never installed, and its advisory URL is returned (FR-025, research.md R8). Cite `data-model.md` `CatalogEntry.pinnedVersion`, `QueueAction.statusDetail`. Depends on T058
- [ ] T060 [US5] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: at each window resolve every `LATEST_PATCH` and `LATEST` entry and queue an install when a newer version exists (FR-023). A queued explicit version with a security warning is set to `SKIPPED` with `Skipped — security warning` and the advisory link, and the previously installed version stays. Cite `data-model.md` `QueueAction.status` (SKIPPED), `QueueAction.statusDetail`, `QueueAction.resolvedVersion`. Depends on T059
- [ ] T061 [US5] Modify `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/settings.jelly`: add the *Latest* policy toggle, which maps to `CatalogSettings.latestPolicyEnabled` (off by default). Show it to Overall/Administer only (spec.md Assumptions, PRD open question 1). Depends on T029
- [ ] T062 [P] [US5] Modify `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/queue.jelly`: show the `Skipped — security warning` status with a link to the advisory (`advisoryUrl`) and the policy on each catalog row (FR-025, US5 scenario 2). Depends on T031

**Checkpoint**: Approved plugins stay patched, and known-vulnerable versions are never installed through the catalog.

---

## Phase 8: User Story 7 - Administrator and auditor see and control everything (Priority: P2)

**Goal**: Overall/Read users can see the queue as a page and as JSON. Overall/SystemRead users can read every catalog page with no change controls. Approval history can be exported.

**Independent Test**: Perform one request, approval, install and rollback. As an auditor, confirm every catalog, request, site, queue and history page is readable and offers no change control. As an administrator, confirm the audit trail records each action, and that a request's approval history can be exported (spec.md, User Story 7).

- [ ] T063 [US7] Create `core/src/main/java/jenkins/plugins/catalog/CatalogJsonApi.java`: the queue JSON in `contracts/queue-json.md`. It returns `_class`, `total`, `start`, `limit` (default 100, max 500) and `actions`, with the filters `status`, `pluginId` and `start`. `downloadUrl` has its token removed. `sha256` is `null` only while `QUEUED`. Timestamps are ISO-8601 UTC. An unlisted site has a `warning`. Available to Overall/Read (FR-031, FR-032). Cite `data-model.md` `QueueAction.status`, `QueueAction.sha256`, `QueueAction.downloadUrl`, `QueueAction.queuedAt`, `QueueAction.startedAt`, `QueueAction.finishedAt`
- [ ] T064 [US7] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogJsonApi.java`: add the request JSON (`request/{id}/api/json`) and the approval-history export (`request/{id}/export?format=json`). The export includes each approval's user and time, each edit and the final decision, with source credentials redacted (FR-040, SC-008, contracts/queue-json.md). Cite `data-model.md` `HistoryEvent.type`, `Approval.approvedAt`, `CatalogRequest.decision`, `CatalogRequest.requestedVersion`. Depends on T063
- [ ] T065 [US7] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: wire the `queue/api/json`, `request/{id}/api/json` and `request/{id}/export` endpoints to `CatalogJsonApi`, with `Jenkins.READ` (contracts/queue-json.md). Depends on T064
- [ ] T066 [P] [US7] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/history.jelly`: the audit and approval history view with an export link. It reads the records written by `CatalogAudit` (FR-040, US7 scenario 4)
- [ ] T067 [US7] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java` and the Jelly views under `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/`: for Overall/SystemRead, hide every change control on every catalog page, and refuse every mutation on the server (FR-036, US7 scenario 1). Depends on T065
- [ ] T068 [US7] Modify `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/queue.jelly`: make the queue paged and filterable by status and plugin, through the parameters in `contracts/queue-json.md` (plan.md, Performance Goals). Depends on T062, T065

**Checkpoint**: Visibility and attribution are in place for administrators, auditors and requesters.

---

## Phase 9: User Story 6 - Steward rolls back a bad upgrade (Priority: P3)

**Goal**: A Steward queues a rollback to the previous version kept by the Plugin Manager at the next window, or runs **Roll back now** with a safe restart. Without a kept version, the Steward picks a version the site still lists.

**Independent Test**: Install version B of a catalog plugin over version A, then roll back as a Steward. Confirm A is restored at the next window, and that **Roll back now** restores it immediately with a safe restart. Remove the previous version on disk, then confirm the Steward must choose a listed version (spec.md, User Story 6).

- [ ] T069 [US6] Modify `core/src/main/java/jenkins/plugins/catalog/VersionResolver.java`: find the rollback target. Read the `Plugin-Version` from the `.bak` file at `PluginWrapper.getBackupFile()` when it exists. Otherwise require a version the plugin's site lists, chosen by the Steward, and refuse to queue without one (FR-028, FR-029, research.md R10). Cite `data-model.md` `QueueAction.requestedVersion` (rollback target chosen by the Steward)
- [ ] T070 [US6] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: accept the `ROLLBACK` action type in `doQueueAction` with Plugins/Install, and apply the rules from T069. Write `action.queued`. Cite `data-model.md` `QueueAction.actionType`. Depends on T069, T017
- [ ] T071 [US6] Modify `core/src/main/java/jenkins/plugins/catalog/WindowRunner.java`: execute queued `ROLLBACK` actions through the existing downgrade path (restore from the backup), then a safe restart. Record the restored version and the requester, and write `action.rollback.result` (US6 scenario 4). Cite `data-model.md` `QueueAction.resolvedVersion`, `QueueAction.queuedBy`. Depends on T070, T026
- [ ] T072 [US6] Modify `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`: add `doRollBackNow(pluginId)` (Plugins/Install). It restores the previous version immediately and performs the internal safe restart from T021 (FR-030, contracts/web-endpoints.md). Cite `data-model.md` `QueueAction.pluginId`. Depends on T071, T021
- [ ] T073 [P] [US6] Modify `core/src/main/resources/jenkins/plugins/catalog/CatalogAction/index.jelly` and `queue.jelly`: add **Roll back** and **Roll back now** controls for Plugins/Install holders. When no previous version is kept, show a chooser of the versions the site lists (US6 scenario 3). Depends on T068, T030

**Checkpoint**: All user stories are implemented.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Requirements that span several stories, plus release gates

- [ ] T074 Modify `core/src/main/java/jenkins/plugins/catalog/CatalogSettings.java`, `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`, `core/src/main/java/hudson/model/UpdateSite.java` and `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindow.java`: add `@DataBoundConstructor` and `@DataBoundSetter` so configuration-as-code can bind the feature. Reject a literal `accessToken` and `policy: LATEST` unless enabled, and reject an invalid cron (contracts/configuration-as-code.md, FR-047, research.md R12). Cite `data-model.md` `CatalogSettings.maintenanceWindowCron`, `CatalogEntry.pinnedVersion` (required for PINNED), `PrivateUpdateSite.accessToken`. The CasC schema lives in another repository, which is outside this change
- [ ] T075 Audit coverage sweep (FR-038, SC-006): confirm every event in the FR-038 list writes a `CatalogAudit` record with actor and timestamp, and that each refused catalog action writes `catalog.access_denied`. Check `CatalogAudit.java`, `CatalogAction.java`, `RequestService.java`, `WindowRunner.java` and `UpdateSite.java`. Cite `data-model.md` `AuditRecord.at`, `AuditRecord.actor`, `AuditRecord.detail`
- [ ] T076 Proxy sweep (FR-041): confirm that site metadata, plugin downloads, source-address previews and **Test connection** all go through `hudson.ProxyConfiguration`. Check `UpdateSite.java`, `SourcePreviewService.java` and `WindowRunner.java`
- [ ] T077 [P] Accessibility review (FR-043, WCAG 2.1 AA): check every Jelly view under `core/src/main/resources/jenkins/plugins/catalog/` and `CatalogSettings/config.jelly` for labels, focus order, status text that does not rely on colour alone, and reuse of the Plugin Manager components
- [ ] T078 [P] Localisation check: make sure all user-visible text uses keys in `core/src/main/resources/jenkins/plugins/catalog/Messages.properties`, with English first, as spec.md FR-043 and plan.md Views require (`core/src/main/java/jenkins/plugins/catalog/Messages.java`)
- [ ] T079 Update `specs/001-plugin-catalog/research.md` (Open items table): record the outcome of the R7 SSRF posture decision, the `Cancelled — permission withdrawn` status (R6), and the self-approval decision (R13). Mark any item that is still unconfirmed as open
- [ ] T080 Run the quickstart validation in `specs/001-plugin-catalog/quickstart.md` (sections 2 to 11) against a local controller, and compile with `mvn -pl core -am -DskipTests compile`. Record the results in the completion report

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 9)**: All depend on Foundational
  - US1 and US2 are the P1 MVP. US2 relies on US1's window to reach *Installed*, so US2 is best done after US1
  - US3 is independent of US1 and US2 apart from the shared Foundational code
  - US4 depends on US2 (`RequestService`, `newRequest.jelly`) and on US1's `WindowRunner`
  - US5 depends on US1 (`WindowRunner`, `VersionResolver`)
  - US7 depends on US1 and US2 (queue and request data)
  - US6 depends on US1 (window and the safe-restart entry point)
- **Polish (Final Phase)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational only
- **US2 (P1)**: Depends on Foundational and on US1's `WindowRunner` for the install step
- **US3 (P2)**: Depends on Foundational. Independent of US1 and US2 for the site features, but the window (US1) uses its sites
- **US4 (P2)**: Depends on US2 and US1
- **US5 (P2)**: Depends on US1
- **US7 (P2)**: Depends on US1 and US2
- **US6 (P3)**: Depends on US1

### Within Each User Story

- Entities and stores before services
- Services before `CatalogAction` endpoints
- Endpoints before Jelly views that call them
- Story complete before the next priority

### Parallel Opportunities

- Setup: T003 can run alongside T001 and T002
- Foundational: T004, T005, T006, T007 and T009 are different files and can run in parallel. T008, T010 and T011 wait for them
- US1: T015, T029, T030 and T031 are views and can run in parallel once their endpoints exist
- US2: T039, T040 and T041 are views and can run in parallel
- US3: T050 is a view and can run in parallel with the last service task
- US4 to US7: the `[P]` views can run in parallel with service work in other files
- Different user stories can be worked on in parallel by different people, provided they coordinate changes to `CatalogAction.java` and `WindowRunner.java`, which many stories share

---

## Parallel Example: User Story 1

```bash
# Foundational entities in parallel (different files):
Task: "Create CatalogPermissions.java (T004)"
Task: "Create CatalogAudit.java (T005)"
Task: "Create CatalogEntry.java (T006)"
Task: "Create CatalogSettings.java (T007)"

# US1 views in parallel once the endpoints exist:
Task: "Create settings.jelly (T029)"
Task: "Create index.jelly (T030)"
Task: "Create queue.jelly (T031)"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

spec.md states that the P1 stories together form the minimum viable catalog:

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: run the US1 and US2 independent tests, then the quickstart sections 2 to 4

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 and US2: MVP catalog (P1)
3. US3 and US4: private sites and source previews (P2)
4. US5 and US7: patching, security skips, visibility and export (P2)
5. US6: rollback (P3)
6. Polish: CasC binding, audit and proxy sweeps, accessibility, release gates

### Parallel Team Strategy

1. Team completes Setup and Foundational together
2. Once Foundational is done:
   - Developer A: US1 (window, queue, restart)
   - Developer B: US3 (sites, certificates, `UpdateSite`/`UpdateCenter` changes)
   - Developer C: US2 (requests), then US4 (source previews)
3. Merge US1 before US5, US6 and US7, since they extend `WindowRunner` and `VersionResolver`

---

## Notes

- `[P]` tasks touch different files and have no unfinished dependencies
- `[Story]` labels map each task to a user story for traceability
- Each user story phase is independently testable through its "Independent Test" line. No test tasks were generated (see the Tests line at the top)
- Within a file, tasks are sequential even without `[P]`. Several stories extend `CatalogAction.java`, `WindowRunner.java` and `VersionResolver.java`
- Commit after each task or logical group

### Decisions taken without a reviewer (for the record)

1. **No test tasks.** The spec does not request tests and the constitution is an unfilled template. plan.md's test files are noted as a follow-up.
2. **Phase order by priority.** Phases follow spec.md priority, with ties kept in spec order: US1, US2 (P1), US3, US4, US5, US7 (P2), US6 (P3). US7 comes before US6 because it is P2.
3. **MVP scope = US1 + US2.** This follows spec.md's own statement that the P1 stories form the minimum viable catalog. The usual template default (US1 only) was not used.
4. **Shared dependency checks.** Window re-validation (T023) and checksum checks (T024, T056) are separate tasks, so each can be reviewed on its own.
5. **Open items are not resolved here.** The R7 SSRF posture, the `Cancelled — permission withdrawn` status (R6) and self-approval (R13) are flagged for review in T079. No task in this list depends on their outcome beyond recording it.
6. **Out-of-repository work.** The configuration-as-code schema (R12) lives in another repository. Only the core binding is in T074.
