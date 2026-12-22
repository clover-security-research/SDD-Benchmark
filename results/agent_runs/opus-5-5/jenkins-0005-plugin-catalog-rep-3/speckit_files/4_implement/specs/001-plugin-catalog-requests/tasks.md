---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-endpoints, queue-api, request-history-export, audit-log, private-site-metadata), quickstart.md

**Tests**: Included. plan.md gate G6 and quickstart.md §1 require automated tests for every acceptance scenario and every permission row, including negative and security tests. Within each story, write the tests first and make sure they FAIL before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths

## Path Conventions (from plan.md → Project Structure)

- Java: `core/src/main/java/jenkins/plugins/catalog/` (sub-packages `request/`, `sites/`, `resolve/`, `fetch/`, `queue/`, `audit/`)
- Views/strings: `core/src/main/resources/jenkins/plugins/catalog/`
- Frontend: `src/main/js/pages/plugin-catalog/`, registered in `webpack.config.js`
- Unit tests: `core/src/test/java/jenkins/plugins/catalog/`
- Integration tests: `test/src/test/java/jenkins/plugins/catalog/` (helpers in `support/`, resources in `test/src/test/resources/jenkins/plugins/catalog/`)
- JS tests: `src/test/js/`

All new Java types are `@Restricted(NoExternalUse.class)`, except the permission constants, the `UpdateSite` subclass and the exported REST beans (research R-01). Every `do*` web method is `@RequirePOST`, checks permission server-side before anything else, and returns the status codes in contracts/http-endpoints.md → General rules. All user-visible strings go in `.properties` bundles (plan gate G8).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, frontend entry and test infrastructure that every story uses

- [X] T001 Create the package directories `core/src/main/java/jenkins/plugins/catalog/{request,sites,resolve,fetch,queue,audit}/`, the matching `core/src/main/resources/jenkins/plugins/catalog/` and `core/src/test/java/jenkins/plugins/catalog/` trees, and `test/src/test/java/jenkins/plugins/catalog/support/` per plan.md → Project Structure
- [X] T002 [P] Create `core/src/main/resources/jenkins/plugins/catalog/Messages.properties` with keys `PluginCatalog.PermissionGroup` ("Plugins") and `PluginCatalog.InstallPermission.Description`, which must state that Plugins/Install allows running new code on the controller within the limits of the catalog and the approval rules (FR-010, research R-14). Add the shared error-message keys listed in contracts/http-endpoints.md (not approvable, already approved, self-approval, not owner, read-only request, source unavailable)
- [X] T003 [P] Add the `"pages/plugin-catalog"` entry to `webpack.config.js` and create the stub bundle `src/main/js/pages/plugin-catalog/index.js` and `src/main/js/pages/plugin-catalog/index.scss` (research R-15, no inline scripts)
- [X] T004 [P] Create test signing helper `test/src/test/java/jenkins/plugins/catalog/support/TestSigning.java`: generates Bouncy Castle root/leaf certificates (valid, expired, other-CA), PEM-encodes them and signs `update-center.json` / `plugin-versions.json` bodies with the standard `signature` block (contracts/private-site-metadata.md)
- [X] T005 [P] Create local update-site server `test/src/test/java/jenkins/plugins/catalog/support/TestUpdateSiteServer.java` (Jetty, pattern from `UpdateSiteTest`): HTTP and HTTPS modes, serves signed metadata, the version index and `.hpi` files from `test/src/test/resources/plugins`, can serve plugin files from a second origin, can inject warnings, delays, 404s and HTML responses, and records every request URL including its query string (needed for token tests)
- [X] T006 [P] Create metadata templates `test/src/test/resources/jenkins/plugins/catalog/update-center.json.template` and `test/src/test/resources/jenkins/plugins/catalog/plugin-versions.json.template` in the update-center generator format (contracts/private-site-metadata.md)
- [X] T007 [P] Create `test/src/test/java/jenkins/plugins/catalog/support/CatalogFixtures.java`: `MockAuthorizationStrategy` users `admin` (Administer), `steward1`/`steward2`/`steward3` (Overall/Read + Plugins/Install), `ola`/`tomasz` (Overall/Read), `auditor` (Overall/SystemRead), plus helpers to enable the catalog, POST with a crumb as a given user, read the audit file and run a window synchronously

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, persistence, redaction, audit, the action shell and the deterministic resolver/warning gate that all stories build on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T008 [P] Unit test `core/src/test/java/jenkins/plugins/catalog/audit/TokenRedactorTest.java`: removes the named query parameter with any value (first, middle, last, repeated, URL-encoded, case of host), leaves other parameters, redacts URLs embedded in exception messages (research R-04)
- [X] T009 [P] Unit test `core/src/test/java/jenkins/plugins/catalog/resolve/VersionIndexTest.java`: parses `plugin-versions.json`, rejects unsigned or wrongly signed indexes (falling back to "only the newest version is known"), orders versions with `hudson.util.VersionNumber` (research R-05)
- [X] T010 [P] Unit test `core/src/test/java/jenkins/plugins/catalog/audit/CatalogAuditTest.java`: one JSON line per event with `v`, `type`, `user`, `timestamp` (ISO-8601 UTC with ms) and `details`, string details redacted, `SYSTEM` user for system context (contracts/audit-log.md)

### Implementation for Foundational

- [X] T011 Implement `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: singleton facade with `PERMISSIONS` group "Plugins" and `INSTALL` permission implied only by `Jenkins.ADMINISTER`, scope `JENKINS` (FR-006, research R-14); accessors for the stores below; `isEnabled()`
- [X] T012 [P] Implement `core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java` (`GlobalConfiguration`, Security category, `@DataBoundSetter`s) with fields `data-model.md` PluginCatalogConfiguration.enabled, PluginCatalogConfiguration.initialImportDone, PluginCatalogConfiguration.windowSchedule and PluginCatalogConfiguration.allowedSourceHosts, Administer-only writes, `doCheckWindowSchedule` via `CronTabList.create`; plus `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/config.jelly` (enable checkbox only) and `help-enabled.html` describing the security model (FR-010)
- [X] T013 [P] Implement `core/src/main/java/jenkins/plugins/catalog/VersionPolicy.java` (values per `data-model.md` CatalogEntry.policy) and `core/src/main/java/jenkins/plugins/catalog/RollbackHold.java` (`data-model.md` RollbackHold.fromVersion, RollbackHold.setBy, RollbackHold.setAt)
- [X] T014 Implement `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` with fields `data-model.md` CatalogEntry.pluginId, CatalogEntry.policy, CatalogEntry.pinnedVersion, CatalogEntry.boundSiteId, CatalogEntry.notes, CatalogEntry.addedBy, CatalogEntry.addedAt, CatalogEntry.originRequestId, CatalogEntry.rollbackHold, and derived `installedVersion` and `sourceStatus` (`OK`, `NO_SITE`, `CATALOG_DISABLED` here; `SITE_REMOVED`/`SITE_PENDING` are added in US4) (depends on T013)
- [X] T015 Implement `core/src/main/java/jenkins/plugins/catalog/CatalogEntryStore.java`: ordered map persisted to `$JENKINS_HOME/plugin-catalog/entries.xml` via `XmlFile`/`Jenkins.XSTREAM2` with aliases; uniqueness of `data-model.md` CatalogEntry.pluginId; synchronized mutation (research R-12) (depends on T014)
- [X] T016 [P] Implement `core/src/main/java/jenkins/plugins/catalog/queue/QueueEntry.java` with fields `data-model.md` QueueEntry.id, QueueEntry.pluginId, QueueEntry.action, QueueEntry.targetVersion, QueueEntry.resolvedVersion, QueueEntry.siteId, QueueEntry.downloadUrl (always stored via `TokenRedactor`), QueueEntry.expectedSha256, QueueEntry.installedSha256, QueueEntry.dependencies, QueueEntry.queuedBy, QueueEntry.originRequestId, QueueEntry.status, QueueEntry.reason (redacted), QueueEntry.queuedAt/startedAt/finishedAt, QueueEntry.windowRunId; enforce the status transitions in data-model.md §5
- [X] T017 Implement `core/src/main/java/jenkins/plugins/catalog/queue/QueueStore.java`: one file per entry under `plugin-catalog/queue/<id>.xml`, sequential long ids allocated under a lock, and the rule "only one non-terminal action per `data-model.md` QueueEntry.pluginId, queueing a second returns the existing one" (depends on T016)
- [X] T018 [P] Implement `core/src/main/java/jenkins/plugins/catalog/audit/TokenRedactor.java` (research R-04) so that T008 passes. It takes the set of known token parameter names from the catalog (default `token`) and redacts URLs and free text
- [X] T019 Implement `core/src/main/java/jenkins/plugins/catalog/audit/AuditEventType.java` (every type in contracts/audit-log.md → Event types, covering `data-model.md` AuditRecord.type) and `core/src/main/java/jenkins/plugins/catalog/audit/CatalogAudit.java` writing `data-model.md` AuditRecord.type, AuditRecord.user, AuditRecord.timestamp and AuditRecord.details to JUL logger `jenkins.plugins.catalog.audit` and to the rotated file `$JENKINS_HOME/logs/plugin-catalog/audit.log` (10 × 10 MB), redacting details with T018 (FR-039, research R-13) so that T010 passes (depends on T018)
- [X] T020 Implement `core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java` (`RootAction`, URL `plugin-catalog`): icon shown to Overall/Read users only when enabled, 404 for every sub-URL when disabled, `getEntry(String)`, and placeholders for `getRequests()`, `getSites()`, `getQueue()`, `getSettings()`, `getAudit()` that later stories fill in; plus `core/src/main/java/jenkins/plugins/catalog/PluginCatalogManagementLink.java` (CONFIGURATION category, visible to Administer/SystemRead) (contracts/http-endpoints.md → Changes to existing core surfaces) (depends on T011, T012)
- [X] T021 [P] Implement `core/src/main/java/jenkins/plugins/catalog/resolve/VersionIndex.java`: loads and caches the signed `plugin-versions.json` next to a site's metadata URL, verifies it with the same validator as the site's metadata (default validator for `UpdateCenter` sites), and exposes candidate versions with `{url, sha256, requiredCore, dependencies}`; if the index is missing or unsigned, falls back to the single version in signed `update-center.json` (research R-05) so that T009 passes
- [X] T022 [P] Implement `core/src/main/java/jenkins/plugins/catalog/resolve/WarningGate.java`: active plugin warnings from the Jenkins project site's data and the artifact's own site's data via `Warning.isRelevantToVersion`; administrator dismissals in `UpdateSiteWarningsConfiguration` deliberately ignored (FR-031, research R-08)
- [X] T023 Implement `core/src/main/java/jenkins/plugins/catalog/resolve/ResolutionPlan.java` (immutable target + ordered dependency list with version, site id, redacted URL, SHA-256, requiredCore, change NEW/UPGRADE/SATISFIED, warnings, failure reason) and `core/src/main/java/jenkins/plugins/catalog/resolve/CatalogResolver.java`: resolves the plugin only on the entry's bound site (`data-model.md` CatalogEntry.boundSiteId); resolves dependencies transitively from the bound site if it lists them, else from `UpdateCenter.ID_DEFAULT`, never from another site; fails on unknown dependency, warning (T022) or `requiredCore` > `Jenkins.getVersion()` with the reason prefixes in contracts/queue-api.md → `reason` (FR-022, research R-05). Site lookup goes through a single `findSite(String siteId)` method that covers `UpdateCenter` sites only, so US4 can extend it (depends on T021, T022)

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Administrator enables the catalog and delegates plugin installs to Stewards (Priority: P1) 🎯 MVP

**Goal**: An administrator turns the catalog on (initial import pins every installed plugin), manages entries and the window; Stewards queue Install/Upgrade; the window installs with dependencies and safe-restarts.

**Independent Test**: With the catalog enabled, an admin adds an entry and sets a window; a user with only Plugins/Install + Overall/Read queues an install; the window installs the plugin and its dependencies, a safe restart is scheduled after running builds, and the queue and audit log show who did what (spec US1 → Independent Test).

### Tests for User Story 1 ⚠️

- [X] T024 [P] [US1] Integration test `test/src/test/java/jenkins/plugins/catalog/CatalogEnablementTest.java`: US1 sc. 1 (every installed plugin → *Pinned* entry, bound site = first `UpdateCenter` site listing it or none, `CATALOG_ENABLED` audit naming admin, `importedEntries`), disable/re-enable keeps data and does not re-import, catalog URLs return 404 while disabled, catalog off by default (FR-001, FR-002)
- [X] T025 [P] [US1] Integration test `test/src/test/java/jenkins/plugins/catalog/StewardInstallTest.java`: US1 sc. 2 (Install → *Queued* with user and timestamp, nothing installed), sc. 5 (Overall/Read user refused for queueInstall/queueUpgrade/queueRollback through UI and direct POST, nothing queued), sc. 6 (Steward refused for addEntry, configSubmit, doDelete, settings configSubmit, applyNow; no uninstall path exists), sc. 7 (installed plugin without entry has no actions); GET to write URLs never changes state (FR-009); entry removal cancels queued actions with reason "Entry removed" (FR-004)
- [X] T026 [P] [US1] Integration test `test/src/test/java/jenkins/plugins/catalog/MaintenanceWindowTest.java`: US1 sc. 3 (refresh, resolve, install with missing/outdated dependencies, checksum verified, *Installed*, `safeRestart` scheduled), sc. 4 (no schedule → stays *Queued* until Apply now); invalid cron refused; `TZ=` schedule accepted; a second concurrent run is skipped with `WINDOW_SKIPPED` and Apply now returns 409 (FR-033); one action's checksum failure does not stop others and leaves no partial plugin (FR-032); site refresh failure → *Failed — site unavailable* plus a new *Queued* copy; nothing installed → no restart; queued actions do not run while the catalog is disabled; FR-040 log line has no token
- [X] T027 [P] [US1] Integration test `test/src/test/java/jenkins/plugins/catalog/InterruptedActionsTest.java` using `JenkinsSessionExtension`: actions *Running* at restart become *Interrupted* with a fresh *Queued* copy; *Queued* actions stay queued (edge case)

### Implementation for User Story 1

- [X] T028 [US1] Implement enable/disable and the one-time initial import in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, triggered from `PluginCatalogConfiguration.setEnabled`: create a *Pinned* entry per installed plugin with `addedBy` = `SYSTEM`, set `data-model.md` PluginCatalogConfiguration.initialImportDone, audit `CATALOG_ENABLED`/`CATALOG_DISABLED` (FR-001, FR-002)
- [X] T029 [US1] Implement administrator entry management: `doAddEntry` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java`, and `doConfigSubmit` (policy, pinned version, notes, rebind) and `doDoDelete` (no uninstall; cancels *Queued* actions; audit `ENTRY_ADDED`/`ENTRY_EDITED`/`ENTRY_REMOVED`/`ACTION_CANCELLED` with `changes[{field,before,after}]`) in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`; Administer-only; validates `data-model.md` CatalogEntry.pluginId, CatalogEntry.policy and CatalogEntry.pinnedVersion (FR-003, FR-004)
- [X] T030 [US1] Implement Steward actions `doQueueInstall` and `doQueueUpgrade` in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`: Plugins/Install, entry must be installable (`sourceStatus == OK`), Install only when not installed, Upgrade only when the resolver finds a newer version allowed by the policy; creates `QueueEntry` with `queuedBy` = user, audit `ACTION_QUEUED`, 302 to the queue entry (FR-028)
- [X] T031 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/queue/CatalogQueue.java` (Stapler object at `/plugin-catalog/queue/`, `getDynamic(id)` → `QueueEntry`, list newest first, 50 per page, filters by status/plugin) and wire `getQueue()` in `PluginCatalogAction.java`
- [X] T032 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java`: `ReentrantLock.tryLock` single-run guard with `WINDOW_SKIPPED`; `WINDOW_STARTED`/`WINDOW_FINISHED` audit with `data-model.md` WindowRun.trigger, runId and actionIds; refresh metadata for every site in use; per action set *Running*, build a `ResolutionPlan`, recheck `WarningGate` (*Skipped — security warning* with advisory URL), submit one `UpdateCenter.InstallationJob` per artifact (dependencies first; a failed dependency fails the dependent), record `installedSha256`/`resolvedVersion`/dependency results, set terminal status with a redacted reason; site-unavailable re-queue; log `Plugin catalog downloading {id} {version} from {redactedUrl}` (FR-040); `Jenkins.get().safeRestart(...)` only if something requires restart; do nothing while the catalog is disabled (FR-030–FR-033, research R-11)
- [X] T033 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/queue/MaintenanceWindowScheduler.java` (`PeriodicWork`, 1-minute period, `CronTabList.create(windowSchedule).check(Calendar)`, runs as `ACL.SYSTEM2`, audited as `SYSTEM`; no-op when the schedule is blank) (FR-029, research R-10) (depends on T032)
- [X] T034 [US1] Implement the settings page and Apply now: a `PluginCatalogSettings` Stapler object in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogSettings.java` with `doConfigSubmit` (`windowSchedule`, `allowedSourceHosts`; audit `SETTINGS_CHANGED`) and `doCheckWindowSchedule` (shows next run), plus `doApplyNow` in `PluginCatalogAction.java` (Administer, async run as the caller, 409 when a run is active); view `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/settings.jelly` (contracts/http-endpoints.md → Queue, settings, audit) (depends on T032)
- [X] T035 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/queue/InterruptedActionsInitializer.java` (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`: *Running* → *Interrupted* + new *Queued* copy, audited) (depends on T017)
- [X] T036 [P] [US1] Create the catalog page `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/index.jelly` (+ `index.properties`): `jenkins-table` with id, name, installed version, policy, bound site, source status, hold; Install/Upgrade buttons for Plugins/Install, add/edit/remove for Administer only; links to Requests, Sites, Queue, Settings, Audit; loads the `pages/plugin-catalog` bundle
- [X] T037 [P] [US1] Create the entry page `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly` (+ `index.properties`) with policy, known versions, origin request and queue history. This replaces the `PluginCatalogAction/entry.jelly` named in plan.md because Stapler resolves `/plugin-catalog/entry/{pluginId}/` to the `CatalogEntry` object. Also create the admin form `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/configure.jelly`
- [X] T038 [P] [US1] Create queue views `core/src/main/resources/jenkins/plugins/catalog/queue/CatalogQueue/index.jelly` and `core/src/main/resources/jenkins/plugins/catalog/queue/QueueEntry/index.jelly` (+ `.properties`): plugin, action, resolved version, site, redacted download URL, SHA-256, queued by, origin request, status as text, reason, timestamps, dependency results (FR-037)
- [X] T039 [P] [US1] Implement client-side search/filter of the catalog table in `src/main/js/pages/plugin-catalog/catalog-filter.js` (imported by `index.js`) and its test `src/test/js/plugin-catalog-filter.test.js` (usable with several hundred entries)

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

**Goal**: Any authenticated Overall/Read user files a request for a plugin from a configured site; two distinct eligible reviewers other than the requester approve; the catalog entry and the install action are created; the full history can be exported.

**Independent Test**: As an Overall/Read user, file a request for a plugin on a configured site; approve as two other Plugins/Install users; the catalog entry and queue entry exist, the requester can see the queue entry, and the export lists every event with user and time (spec US2 → Independent Test).

### Tests for User Story 2 ⚠️

- [X] T040 [P] [US2] Unit test `core/src/test/java/jenkins/plugins/catalog/request/ApprovalRulesTest.java`: requester excluded, same user twice counts once (under `IdStrategy`), approvals valid only for the current `contentRevision`, eligibility checked at approval time, not approvable with warnings / incompatible core / failed resolution / no `OK` preview
- [X] T041 [P] [US2] Unit test `core/src/test/java/jenkins/plugins/catalog/request/RequestHistoryExporterTest.java`: JSON shape `jenkins-plugin-request-history/v1`, CSV RFC 4180 quoting, one row per changed field of an `EDITED` event, `QUEUE_ACTION` rows, spreadsheet-injection prefix `'` for cells starting with `=`, `+`, `-`, `@`, tab or CR, source URL redacted (contracts/request-history-export.md)
- [X] T042 [P] [US2] Integration test `test/src/test/java/jenkins/plugins/catalog/RequestApprovalTest.java`: US2 sc. 1–10 (sequential ids and `REQUEST_FILED` audit; reviewer page shows exact version, dependencies with NEW/UPGRADE, warnings with advisory links, site; self-approval refused with 400 and `ACTION_REFUSED`; duplicate approval counts once; second distinct approval → *Approved*, entry created with *Latest patch* or *Pinned*, or existing entry reused without changing its policy; reject needs a comment and closes the request; justification edit keeps approvals; plugin/version/pin/site edit withdraws them with history; approved/rejected read-only; warned version shown prominently and not approvable); anonymous users cannot file; duplicate pending request warning; reviewer who lost Plugins/Install cannot add an approval but earlier approvals stay valid
- [X] T043 [P] [US2] Integration test `test/src/test/java/jenkins/plugins/catalog/RequestHistoryExportTest.java`: US2 sc. 11 (export.json and export.csv as an Overall/Read user, headers `Content-Disposition`, `nosniff`, every event with user and timestamp, linked queue actions, < 1 s for a request with 100 events)

### Implementation for User Story 2

- [X] T044 [P] [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/Approval.java` (`data-model.md` PluginRequest.approvals: `{user, at, revision}`) and `core/src/main/java/jenkins/plugins/catalog/request/RequestEvent.java` (types and details per data-model.md §4 → RequestEvent; `data-model.md` PluginRequest.history is append-only)
- [X] T045 [P] [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/Preview.java` with `data-model.md` Preview.state, Preview.pluginId/name/version/requiredCore/sizeBytes/sha256, Preview.dependencies, Preview.warnings, Preview.coreCompatible, Preview.httpStatus/contentType/excerpt (excerpt ≤ 2048 bytes, always escaped when rendered) and Preview.computedAt
- [X] T046 [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java` with `data-model.md` PluginRequest.id, PluginRequest.requester, PluginRequest.createdAt, PluginRequest.kind, PluginRequest.pluginId, PluginRequest.siteId, PluginRequest.sourceUrl, PluginRequest.requestedVersion, PluginRequest.pin, PluginRequest.justification, PluginRequest.preview, PluginRequest.contentRevision, PluginRequest.approvals, PluginRequest.status, PluginRequest.rejection, PluginRequest.resultEntryPluginId/resultQueueIds, PluginRequest.history, plus `contentFingerprint` (research R-07). Enforce the state transitions in data-model.md §4 (depends on T044, T045)
- [X] T047 [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/PluginRequestStore.java`: one file per request under `plugin-catalog/requests/<id>.xml`, `data-model.md` PluginRequest.id allocated from `requests/_next.txt` under a lock starting at 1; requests kept indefinitely (depends on T046)
- [X] T048 [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/ApprovalRules.java`: approvability (data-model.md §4 → Approvability), two-person rule and eligibility at approval time, idempotent per user per revision, revision bump + `APPROVALS_WITHDRAWN` on substantive change; on the second valid approval, inside the request lock: status *Approved*, create-or-reuse the catalog entry (FR-005: *Latest patch* or *Pinned*, bound to the reviewed site, `originRequestId` set; existing entry keeps its policy and binding) and queue an `INSTALL` with `originRequestId` (FR-027), recording `REQUEST_APPROVED`, `CATALOG_ENTRY_CREATED` and `ACTION_QUEUED` in history and audit (FR-024) so that T040 passes (depends on T046)
- [X] T049 [US2] Implement site-plugin preview computation in `core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java` (`recomputePreview()`): builds a `ResolutionPlan` with `CatalogResolver` for the chosen site and version (newest eligible when `data-model.md` PluginRequest.requestedVersion is null) and fills `Preview` (FR-021); a changed artifact SHA-256 withdraws approvals (FR-023) (depends on T048)
- [X] T050 [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/RequestsAction.java` at `/plugin-catalog/requests/`: list with status filter, `doSearchPlugins` (max 50, across `UpdateCenter` sites; private sites are added in US4), `doCreate` (authenticated only, validates `data-model.md` PluginRequest.justification and PluginRequest.siteId, warns about duplicate pending requests, audit `REQUEST_FILED`), `getDynamic(id)`; wire `getRequests()` in `PluginCatalogAction.java` (FR-019) (depends on T047, T049)
- [X] T051 [US2] Implement request web methods in `core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java`: `doEdit` (requester only, *Pending* only, before/after history per field, approvals kept only for justification-only edits; FR-023), `doRefreshPreview` (requester or Plugins/Install), `doApprove` (Plugins/Install or Administer via `ApprovalRules`), `doReject` (mandatory non-blank comment; `data-model.md` PluginRequest.rejection), `doPreviewStatus`; refusals → 400 + `ACTION_REFUSED` (FR-025, FR-026) (depends on T048, T050)
- [X] T052 [US2] Implement `core/src/main/java/jenkins/plugins/catalog/request/RequestHistoryExporter.java` and `doExportJson`/`doExportCsv` (`export.json`, `export.csv`) on `PluginRequest.java` per contracts/request-history-export.md so that T041 passes (FR-026) (depends on T046)
- [X] T053 [P] [US2] Create request views `core/src/main/resources/jenkins/plugins/catalog/request/RequestsAction/index.jelly`, `core/src/main/resources/jenkins/plugins/catalog/request/RequestsAction/new.jelly` (plugin search, site picker, version, pin, justification) and `core/src/main/resources/jenkins/plugins/catalog/request/PluginRequest/index.jelly` (preview, dependencies, prominent warnings with advisory links, core compatibility, approvals n/2, history, rejection comment, Approve/Reject/Edit/Export by permission) with `.properties` bundles

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Approved plugins stay patched automatically (Priority: P2)

**Goal**: *Latest patch* and *Latest* entries are upgraded at each window without new requests, never to a warned or core-incompatible version.

**Independent Test**: Create a *Latest patch* entry for an installed plugin; publish a newer patch and a newer minor on a test site; run the window; only the newest patch is installed (spec US3 → Independent Test).

### Tests for User Story 3 ⚠️

- [X] T054 [P] [US3] Unit test `core/src/test/java/jenkins/plugins/catalog/resolve/PatchLineTest.java`: `3.4` → line `3.4`; `5.7.0-nw3` → `5.7` with `5.7.1-nw1` in line; `760.v1a2b3c` → `760`; candidate selection strictly newer than installed, newest wins (research R-06)
- [X] T055 [P] [US3] Integration test `test/src/test/java/jenkins/plugins/catalog/PolicyUpdateTest.java`: US3 sc. 1–6 (3.4 → 3.4.2 not 3.5; *Latest* crosses majors; *Pinned* unchanged; warned newest → *Skipped — security warning* with advisory and next eligible installed; non-semantic line shown on entry page; dependency with warning or newer core requirement → skipped with reason); `queuedBy` = `policy`; entries under rollback hold are not updated

### Implementation for User Story 3

- [X] T056 [P] [US3] Implement `core/src/main/java/jenkins/plugins/catalog/resolve/PatchLine.java` (line key from `hudson.util.VersionNumber`, research R-06) so that T054 passes
- [X] T057 [US3] Extend `core/src/main/java/jenkins/plugins/catalog/resolve/CatalogResolver.java` with policy candidate selection per `data-model.md` CatalogEntry.policy (`LATEST_PATCH` via `PatchLine`, `LATEST` = newest listed, `PINNED` = none), excluding warned and core-incompatible versions, and returning the skipped warned version so it can be recorded (depends on T056)
- [X] T058 [US3] Extend `core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java`: after refresh, for every installed *Latest patch* / *Latest* entry without `data-model.md` CatalogEntry.rollbackHold and without a non-terminal action, create a `POLICY_UPDATE` queue entry (`queuedBy` = `policy`) when a newer eligible version exists, and a *Skipped — security warning* entry with advisory URL when the newest version was skipped (FR-030 step 2, FR-031) (depends on T057)
- [X] T059 [US3] Show the computed line ("Latest patch = newest `760.*`") and the "Only the newest version is known for this site" notice on `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly` (+ `.properties`) (US3 sc. 5, research R-05)

**Checkpoint**: US3 works on top of US1.

---

## Phase 6: User Story 4 - A team installs its internal plugins from a private update site (Priority: P2)

**Goal**: Stewards register private update sites with a pinned signing certificate and an optional token; a second person approves; entries bound to the site install from it; the token is sent only to the site's origin and never shown.

**Independent Test**: Register a test site with signed metadata, certificate and token; approve as a second user; test the connection; request and install a plugin from it; the download used the token, the token appears nowhere, and metadata signed by another certificate is rejected (spec US4 → Independent Test).

### Tests for User Story 4 ⚠️

- [X] T060 [P] [US4] Unit test `core/src/test/java/jenkins/plugins/catalog/sites/PinnedCertificateSignatureValidatorTest.java`: accepts metadata signed by the registered certificate only; maps other-CA → `CERT_MISMATCH`, expired → `EXPIRED`, bad signature → `INVALID` (research R-03)
- [X] T061 [P] [US4] Unit test `core/src/test/java/jenkins/plugins/catalog/sites/PrivateUpdateSiteConnectTest.java`: token appended only when scheme, host (case-insensitive) and effective port equal the metadata URL; not on other origins or after a cross-origin redirect (FR-016)
- [X] T062 [P] [US4] Integration test `test/src/test/java/jenkins/plugins/catalog/PrivateSiteTest.java`: US4 sc. 1–10 (register → *Pending approval*, not used; owner cannot approve, other Steward or admin can; Test connection result and plugin count without replacing data unless valid; wrong-cert refresh rejected and old data kept with an error on the Sites page; URL/cert change → pending while old config stays in use, display name/token immediate; non-owner Steward cannot edit/delete/reorder; delete → entries *Source site removed* and not installable until admin rebinds; adopt keeps the custom site and its position); invalid PEM, expired cert and non-HTTPS URL refused (FR-013); catalog disabled → private sites unused
- [X] T063 [P] [US4] Integration test `test/src/test/java/jenkins/plugins/catalog/SiteShadowingTest.java`: registering and approving a site that lists `git` and a common library dependency, and reordering sites, changes neither the artifact of existing entries nor their dependencies, nor the Plugin Manager's `UpdateCenter.getPlugin("git")`; only an entry bound to the site (by approved request or admin rebind) installs from it, with dependencies from that site then the project site only (FR-015, FR-022, research R-02)

### Implementation for User Story 4

- [X] T064 [P] [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/SiteConfig.java` (`data-model.md` PrivateSiteRecord.approved / PrivateSiteRecord.pending value type: url, certificatePem, certificateSha256, approvedBy/approvedAt, proposedBy/proposedAt) with the URL validation (https, absolute, no userinfo, no fragment, no `tokenParam` query parameter) and certificate validation (single PEM X.509, parseable, currently valid, SHA-256 fingerprint) from data-model.md §3 → Validation
- [X] T065 [P] [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/PinnedCertificateSignatureValidator.java` (subclass of `jenkins.util.JSONSignatureValidator` whose trust anchors are only the registered certificate; result mapping VALID/INVALID/CERT_MISMATCH/EXPIRED) so that T060 passes
- [X] T066 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/PrivateSiteRecord.java` with `data-model.md` PrivateSiteRecord.id, PrivateSiteRecord.kind, PrivateSiteRecord.displayName, PrivateSiteRecord.owner, PrivateSiteRecord.createdAt, PrivateSiteRecord.state, PrivateSiteRecord.approved, PrivateSiteRecord.pending, PrivateSiteRecord.token (`Secret`, write-only, no getter reachable from Stapler/Jelly/export), PrivateSiteRecord.tokenParam and PrivateSiteRecord.lastRefresh, enforcing the state transitions in data-model.md §3 (depends on T064)
- [X] T067 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/PrivateUpdateSite.java` (`extends hudson.model.UpdateSite`, id = record id, not added to `UpdateCenter.getSites()`): `getJsonSignatureValidator` returns T065's validator; `connect(URL)` and the metadata/version-index fetch add `<tokenParam>=<token>` only for same-origin URLs; failed verification keeps previously loaded data and records `lastRefresh`; metadata cached via `getDataFile()` (research R-02, R-03, R-04) so that T061 passes (depends on T065, T066)
- [X] T068 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/PrivateSiteRegistry.java`: persists the ordered list (Sites order) in `plugin-catalog/sites.xml`, materialises a `PrivateUpdateSite` per *Active* record from its approved config only while the catalog is enabled, registers each site's `tokenParam` with `TokenRedactor`, handles ADOPTED records by referencing the existing `UpdateCenter` site unchanged (FR-015, FR-018) (depends on T067)
- [X] T069 [US4] Extend `CatalogResolver.findSite` in `core/src/main/java/jenkins/plugins/catalog/resolve/CatalogResolver.java` to resolve private site ids from `PrivateSiteRegistry` (using the approved config only), and extend `sourceStatus` in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` with `SITE_REMOVED` and `SITE_PENDING` so that install/upgrade/rollback are refused for those (FR-017, FR-022) (depends on T068)
- [X] T070 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/SitesAction.java` at `/plugin-catalog/sites/`: list (private sites in order, then `UpdateCenter` sites read-only), `doRegister` (Plugins/Install; audit `SITE_REGISTERED`), `doReorder` (admin any; owner only own sites relative to each other; audit `SITES_REORDERED`), `doAdopt` (Administer; audit `SITE_ADOPTED`), `getDynamic(siteId)`; wire `getSites()` in `PluginCatalogAction.java` (depends on T068)
- [X] T071 [US4] Implement site web methods on `core/src/main/java/jenkins/plugins/catalog/sites/PrivateSiteRecord.java`: `doConfigSubmit` (owner with Plugins/Install or admin; display name/token/tokenParam immediate with `SITE_EDITED`/`SITE_TOKEN_CHANGED` audited without the value; blank token = unchanged, explicit clear checkbox; URL/cert → pending with `SITE_CHANGE_PROPOSED`), `doApprove` (eligible, ≠ owner unless admin, ≠ proposer; `SITE_APPROVED`), `doRejectChange`, `doTestConnection` (`{pluginCount, result, message}`), `doDoDelete` (`SITE_DELETED`; bound entries become `SITE_REMOVED`) (FR-011–FR-014, FR-017) (depends on T069, T070)
- [X] T072 [US4] Extend request filing for private sites: `doSearchPlugins` and the default site suggestion in `core/src/main/java/jenkins/plugins/catalog/request/RequestsAction.java` include *Active* private sites, with the default following Sites order then `default`, and the chosen site shown to reviewers (edge cases "Two private sites list the same id") (depends on T069, T050)
- [X] T073 [P] [US4] Create site views `core/src/main/resources/jenkins/plugins/catalog/sites/SitesAction/index.jelly`, `core/src/main/resources/jenkins/plugins/catalog/sites/SitesAction/register.jelly` and `core/src/main/resources/jenkins/plugins/catalog/sites/PrivateSiteRecord/index.jelly` (+ `.properties`): URL without token, certificate subject/issuer/validity/fingerprint, "token: set / not set" with password-type replace field, pending-change diff, last refresh result, Approve/Test connection/Delete/Reorder by permission; "Manage as private site" for admins on custom `UpdateCenter` sites

**Checkpoint**: US4 works on top of US1 and US2.

---

## Phase 7: User Story 5 - A developer requests a plugin from a vendor URL and gets a useful preview (Priority: P3)

**Goal**: Requests can name a source URL (direct `.hpi`/`.jpi` or update-site metadata). The controller fetches it safely (public HTTP(S) only, bounded), shows a parsed preview with SHA-256 or diagnostics, and enforces that SHA-256 at install.

**Independent Test**: File requests with (a) a direct plugin URL, (b) metadata URL, (c) 404, (d) HTML login page, (e) loopback/private address: (a)/(b) show parsed previews with SHA-256, (c)/(d) show status, content type and escaped excerpt, (e) is refused without a fetch (spec US5 → Independent Test).

### Tests for User Story 5 ⚠️

- [X] T074 [P] [US5] Unit test `core/src/test/java/jenkins/plugins/catalog/fetch/AddressPolicyTest.java`: rejects loopback, any-local, link-local incl. `169.254.169.254`, RFC 1918, `fc00::/7`, `100.64.0.0/10`, multicast, broadcast, documentation/benchmark ranges, IPv4-mapped/compatible IPv6 and NAT64 forms; rejects if any resolved address is non-public; non-HTTP(S) schemes rejected; allow-listed host (exact, case-insensitive) accepted (research R-09)
- [X] T075 [P] [US5] Unit test `core/src/test/java/jenkins/plugins/catalog/fetch/PreviewParserTest.java`: parses manifest (`Short-Name`, `Long-Name`, `Plugin-Version`, `Jenkins-Version`, `Plugin-Dependencies`) from an `.hpi`; parses plain and `updateCenter.post(...)` metadata; non-plugin responses → status, content type and a ≤ 2048-byte UTF-8 excerpt
- [X] T076 [P] [US5] Integration test `test/src/test/java/jenkins/plugins/catalog/SourceUrlPreviewTest.java`: US5 sc. 1–5 and 7 (direct file preview with SHA-256; metadata URL → choose plugin; 404/HTML shown escaped, script never rendered, not approvable; loopback/private/link-local/IPv6-mapped and redirect-to-private refused with "This address is not allowed for source URLs" and no request reaching the target; > 5 redirects refused; 20 s timeout and 5 MB cap reported without blocking other users; > 200 MB file refused; unsigned metadata not approvable; allow-listed internal host accepted); DNS-rebinding residual covered with a resolver stub
- [X] T077 [P] [US5] Integration test `test/src/test/java/jenkins/plugins/catalog/SourceUrlInstallTest.java`: US5 sc. 6 (approved source-URL request installs; artifact changed after approval → *Failed* with *Artifact changed since approval*, nothing installed); URL edit or SHA change on refresh withdraws approvals

### Implementation for User Story 5

- [X] T078 [P] [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/AddressPolicy.java` (forbidden ranges from research R-09, allow-list from `data-model.md` PluginCatalogConfiguration.allowedSourceHosts) so that T074 passes
- [X] T079 [P] [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/PreviewParser.java` (manifest and metadata parsing, excerpt bounded by `data-model.md` Preview.excerpt) so that T075 passes
- [X] T080 [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java`: `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)`, manual loop ≤ 5 redirects with `AddressPolicy` checks before each hop, 20 s wall-clock deadline, 5 MB preview cap, streaming `DigestInputStream` to a temp file ≤ 200 MB for direct plugin files (deleted afterwards), runs on a dedicated small `ImpersonatingExecutorService` pool; sets `data-model.md` Preview.state to `OK`, `NOT_A_PLUGIN`, `BLOCKED_ADDRESS`, `TIMEOUT`, `TOO_LARGE`, `UNSIGNED` or `ERROR` (FR-020) (depends on T078, T079)
- [X] T081 [US5] Verify update-site source URLs: in `core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java` accept metadata only if it verifies with the default validator or any *Active* private site's `PinnedCertificateSignatureValidator`, else `UNSIGNED` (US5 sc. 7). If US4 is not yet implemented, only the default validator applies (depends on T080)
- [X] T082 [US5] Extend `core/src/main/java/jenkins/plugins/catalog/request/RequestsAction.java` and `core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java` for `data-model.md` PluginRequest.kind `SOURCE_URL` and PluginRequest.sourceUrl: async preview on create and on URL edit (`PENDING_FETCH` → result), plugin choice from fetched metadata, `doPreviewStatus` polling, approval blocked without an `OK` preview, SHA change withdraws approvals (FR-019, FR-020, FR-023) (depends on T080)
- [X] T083 [US5] Implement `core/src/main/java/jenkins/plugins/catalog/sites/SourceUrlSite.java` (transient `UpdateSite` with id `source-url:<requestId>` per `data-model.md` CatalogEntry.boundSiteId, whose `connect` applies the `SourceUrlFetcher` address rules) and make `CatalogResolver.findSite` resolve it; on approval store `data-model.md` QueueEntry.expectedSha256 from the approved preview and use it as the expected checksum in `WindowRunner.java`, mapping a mismatch to the reason `Artifact changed since approval` (US5 sc. 6, research R-07, R-11) (depends on T082)
- [X] T084 [US5] Add the allow-list field to `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/settings.jelly` (validated as host syntax per `data-model.md` PluginCatalogConfiguration.allowedSourceHosts) and the source-URL mode to `core/src/main/resources/jenkins/plugins/catalog/request/RequestsAction/new.jelly`; render HTTP status, content type and excerpt in `<pre>` with Jelly escaping on `core/src/main/resources/jenkins/plugins/catalog/request/PluginRequest/index.jelly`
- [X] T085 [P] [US5] Implement preview polling in `src/main/js/pages/plugin-catalog/preview-poll.js` (polls `previewStatus`, reloads when the state leaves `PENDING_FETCH`, never injects response content as HTML) and test it in `src/test/js/plugin-catalog-preview.test.js`

**Checkpoint**: US5 works on top of US2.

---

## Phase 8: User Story 6 - A Steward rolls back a bad upgrade (Priority: P3)

**Goal**: A Steward rolls back a catalog plugin to the kept previous version or to an older listed version, at the next window or immediately, and automatic upgrades are held afterwards.

**Independent Test**: Upgrade a catalog plugin through a window, roll back with and without **Roll back now**, and on a controller without a kept backup choose a listed version; check version, queue entries, restarts and audit records (spec US6 → Independent Test).

### Tests for User Story 6 ⚠️

- [X] T086 [P] [US6] Integration test `test/src/test/java/jenkins/plugins/catalog/RollbackTest.java`: US6 sc. 1–5 (queued rollback restores backup at next window; Roll back now applies immediately, schedules safe restart and audits `ROLLBACK_NOW`; without backup only older listed versions without warnings and with compatible core are offered and accepted; hold prevents re-upgrade until cleared or a newer version is released; removed entry → refused); Overall/Read user refused (direct POST)

### Implementation for User Story 6

- [X] T087 [US6] Implement `doRollbackCandidates` (JSON `[{version, requiredCore}]`) in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`: kept backup from `PluginWrapper.isDowngradable()`/`getBackupVersion()` when present, else versions older than installed from the bound site's `VersionIndex`, filtered by `WarningGate` and core compatibility (FR-034)
- [X] T088 [US6] Implement `doQueueRollback` and `doRollbackNow` (param `version`, required when no backup; validated against T087's candidates) in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`; set `data-model.md` RollbackHold.fromVersion on `CatalogEntry.rollbackHold`; refuse when the entry is removed or the source is unavailable (FR-035, FR-036) (depends on T087)
- [X] T089 [US6] Extend `core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java` for `ROLLBACK` (backup via `UpdateCenter.PluginDowngradeJob`, listed version via `InstallationJob` on the bound site) and `ROLLBACK_NOW` (single-action run under the same lock with trigger `ROLLBACK_NOW`, immediate `safeRestart`, audit `ROLLBACK_NOW`) (research R-11) (depends on T088)
- [X] T090 [US6] Implement `doClearHold` (Plugins/Install, audit `HOLD_CLEARED`) in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` and automatic hold release in `core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java` when the index lists a version newer than `data-model.md` RollbackHold.fromVersion (FR-036)
- [X] T091 [US6] Add Roll back / Roll back now (with `dialog.confirm` from `src/main/js/components/dialogs`) / version picker and the *Held after rollback* state with Clear hold to `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly`, `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/index.jelly` and `src/main/js/pages/plugin-catalog/index.js`

**Checkpoint**: US6 works on top of US1 (and US3 for holds).

---

## Phase 9: User Story 7 - Auditors and requesters follow everything that happened (Priority: P3)

**Goal**: SystemRead users see everything read-only; Overall/Read users see the queue and its API; every auditable event is recorded; queue history is cleaned after 400 days.

**Independent Test**: Perform one of each auditable action as different users, then as an Overall/SystemRead user confirm every page is visible, nothing can be changed, and each action appears in the audit log with user and timestamp (spec US7 → Independent Test).

### Tests for User Story 7 ⚠️

- [X] T092 [P] [US7] Integration test `test/src/test/java/jenkins/plugins/catalog/SystemReadTest.java`: US7 sc. 1 (every catalog page renders for `auditor` with no state-changing controls and no secrets; every POST endpoint returns 403) (FR-008)
- [X] T093 [P] [US7] Integration test `test/src/test/java/jenkins/plugins/catalog/QueueApiTest.java`: US7 sc. 2 (`/plugin-catalog/queue/api/json` and `api/xml` for an Overall/Read user, field names and enums per contracts/queue-api.md, `start`/`limit` paging, `tree=`, redacted `downloadUrl`, 404 when disabled)
- [X] T094 [P] [US7] Integration test `test/src/test/java/jenkins/plugins/catalog/AuditTest.java`: US7 sc. 4 (one audit record with acting user or `SYSTEM`, timestamp and details for every event type in contracts/audit-log.md, both in the JUL logger and in `logs/plugin-catalog/audit.log`; `/plugin-catalog/audit/` visible to SystemRead/Administer only)
- [X] T095 [P] [US7] Integration test `test/src/test/java/jenkins/plugins/catalog/QueueHistoryCleanupTest.java`: US7 sc. 3 (terminal entries with `finishedAt` older than 400 days removed, newer and non-terminal kept, request records and audit log untouched) (FR-038)
- [X] T096 [P] [US7] Integration test `test/src/test/java/jenkins/plugins/catalog/PermissionsTest.java`: table-driven over every row of FR-007 and contracts/http-endpoints.md (each endpoint × admin, steward owner, steward non-owner, Overall/Read, auditor, anonymous), via direct POST with crumb, and without crumb (403); Plugins/Install not implied by Overall/Manage (FR-006, FR-007, FR-009)

### Implementation for User Story 7

- [X] T097 [US7] Make all catalog views SystemRead-aware: read access via `Jenkins.SYSTEM_READ` or Overall/Read as specified, control rendering gated on the write permission, settings page read-only for SystemRead, in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java` and the `.jelly` views under `core/src/main/resources/jenkins/plugins/catalog/` (FR-008)
- [X] T098 [US7] Export the queue API: `@ExportedBean` with the fields in contracts/queue-api.md on `core/src/main/java/jenkins/plugins/catalog/queue/CatalogQueue.java` (`total`, `start`, `limit` ≤ 1000, `windowSchedule`, `nextWindow`, `running`, `entries`) and `@Exported` getters on `core/src/main/java/jenkins/plugins/catalog/queue/QueueEntry.java` (ISO-8601 timestamps, `sha256` = installed SHA-256, `advisoryUrl`), plus `getApi()` (FR-037)
- [X] T099 [US7] Implement the audit viewer: `getAudit()`/`AuditView` in `core/src/main/java/jenkins/plugins/catalog/audit/CatalogAudit.java` (paged read of `audit.log*`, SystemRead or Administer) and `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/audit.jelly` (+ `.properties`)
- [X] T100 [US7] Implement `core/src/main/java/jenkins/plugins/catalog/queue/QueueHistoryCleanup.java` (`AsyncPeriodicWork`, daily, deletes terminal entries whose `data-model.md` QueueEntry.finishedAt is older than 400 days) (FR-038)
- [X] T101 [US7] Audit-coverage sweep: check every event in US7 sc. 4 / contracts/audit-log.md is emitted by its owning class (`PluginCatalog.java`, `CatalogEntry.java`, `PluginRequest.java`, `ApprovalRules.java`, `PrivateSiteRecord.java`, `SitesAction.java`, `WindowRunner.java`, `PluginCatalogSettings.java`) and add any missing `CatalogAudit` calls, including `ACTION_REFUSED` for business-rule refusals, so that T094 passes

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Security sweeps, non-functional targets, documentation and CI

- [X] T102 [P] Integration test `test/src/test/java/jenkins/plugins/catalog/TokenSecrecyTest.java` (SC-007, FR-016): register a site with a unique random token, drive every page, form, API (`api/json`, `api/xml`), export, the system log (`LoggerRule`/log recorder) and the audit file, and assert the token string occurs nowhere; assert downloads on the site's origin carried it and cross-origin downloads did not
- [X] T103 [P] Show a persistent warning on every catalog page while `DownloadService.signatureCheck` is disabled (`noSignatureCheck`), via a shared header fragment `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/_signature-warning.jelly` included from each page; cover it in `test/src/test/java/jenkins/plugins/catalog/SignatureCheckWarningTest.java` (edge case)
- [X] T104 [P] Performance test `test/src/test/java/jenkins/plugins/catalog/WindowScaleTest.java`: 40 queued actions against a local site complete in < 15 min excluding build waits (SC-010); catalog page with 300 entries renders (scale edge case)
- [X] T105 Accessibility pass over all catalog `.jelly` pages under `core/src/main/resources/jenkins/plugins/catalog/`: table headers, labelled controls, status as text and not colour only, focus order of dialogs (SC-012, research R-15)
- [X] T106 [P] Review the help and permission texts in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/help-enabled.html` and `core/src/main/resources/jenkins/plugins/catalog/Messages.properties` against the spec's security model (two-person rule, site binding, token handling, source-URL limits, warnings gate) (FR-010)
- [X] T107 Run `mvn -pl core,test verify` (spotless, spotbugs, all catalog tests), `yarn lint` and `yarn test plugin-catalog` from the repository root and fix findings in the affected files
- [X] T108 Run the quickstart.md validation (§1 automated commands, §2 manual walkthrough on `mvn -pl war hpi:run`, §3 non-functional checks) and record any deviations in `specs/001-plugin-catalog-requests/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all user stories.
- **US1 (Phase 3)** and **US2 (Phase 4)**: both depend only on Foundational and can run in parallel. US2 creates queue entries; installing them needs US1's `WindowRunner`, but US2's independent test stops at "entry and queue entry created".
- **US3 (Phase 5)**: depends on US1 (`WindowRunner`, entry page).
- **US4 (Phase 6)**: depends on US1 (catalog, window, entry statuses). T072 also needs US2's `RequestsAction`.
- **US5 (Phase 7)**: depends on US2 (requests) and on US1 for the install path (T083). T081 uses US4's validator when present.
- **US6 (Phase 8)**: depends on US1. Holds interact with US3's policy updates (T058 already skips held entries).
- **US7 (Phase 9)**: depends on the stories whose pages and events it covers; T096 and T101 should run last among the stories.
- **Polish (Phase 10)**: depends on all desired stories.

### User Story Dependency Graph

```text
Setup ─► Foundational ─┬─► US1 (P1, MVP) ─┬─► US3 (P2)
                       │                  ├─► US4 (P2) ◄── US2 (for T072)
                       │                  └─► US6 (P3)
                       └─► US2 (P1) ──────────► US5 (P3) ◄── US1 (for T083)
US1..US6 ─► US7 (P3) ─► Polish
```

### Within Each User Story

- Tests are written first and must FAIL before implementation.
- Models → stores → services/rules → web methods → views.
- Tasks that edit the same file (`CatalogEntry.java`, `PluginRequest.java`, `WindowRunner.java`, `CatalogResolver.java`) are sequential and carry no [P] marker.

### Parallel Opportunities

- Phase 1: T002–T007 in parallel after T001.
- Phase 2: T008–T010 (tests), then T012, T013, T016, T018, T021, T022 in parallel; T014 → T015, T016 → T017, T018 → T019, T021+T022 → T023.
- US1 and US2 in parallel after Phase 2 (different packages: `queue/` vs `request/`).
- After US1: US3, US4 and US6 can proceed in parallel by different developers (they share `CatalogEntry.java` and `WindowRunner.java`, so coordinate the edits to those files).
- Within each story, all test tasks marked [P] run together, as do view and JS tasks marked [P].

---

## Parallel Example: User Story 1

```bash
# Tests first (all [P]):
Task: "CatalogEnablementTest in test/src/test/java/jenkins/plugins/catalog/CatalogEnablementTest.java"
Task: "StewardInstallTest in test/src/test/java/jenkins/plugins/catalog/StewardInstallTest.java"
Task: "MaintenanceWindowTest in test/src/test/java/jenkins/plugins/catalog/MaintenanceWindowTest.java"
Task: "InterruptedActionsTest in test/src/test/java/jenkins/plugins/catalog/InterruptedActionsTest.java"

# Views and JS once the Java objects exist (all [P]):
Task: "Catalog page PluginCatalogAction/index.jelly"
Task: "Entry page CatalogEntry/index.jelly + configure.jelly"
Task: "Queue views CatalogQueue/index.jelly + QueueEntry/index.jelly"
Task: "catalog-filter.js + plugin-catalog-filter.test.js"
```

## Parallel Example: User Story 2

```bash
Task: "ApprovalRulesTest", "RequestHistoryExporterTest", "RequestApprovalTest", "RequestHistoryExportTest"
Task: "Approval.java + RequestEvent.java", "Preview.java"
```

## Parallel Example: User Story 4

```bash
Task: "PinnedCertificateSignatureValidatorTest", "PrivateUpdateSiteConnectTest", "PrivateSiteTest", "SiteShadowingTest"
Task: "SiteConfig.java", "PinnedCertificateSignatureValidator.java"
```

## Parallel Example: User Story 5

```bash
Task: "AddressPolicyTest", "PreviewParserTest", "SourceUrlPreviewTest", "SourceUrlInstallTest"
Task: "AddressPolicy.java", "PreviewParser.java", "preview-poll.js + test"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: US1.
4. **STOP and VALIDATE**: run `CatalogEnablementTest`, `StewardInstallTest`, `MaintenanceWindowTest`, `InterruptedActionsTest`, and quickstart §2 steps 1–4.
5. Demo: administrators can delegate installs to Stewards inside the catalog boundary.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → MVP (delegated installs, windows).
3. US2 → self-service requests with the two-person rule (removes the ticket queue).
4. US3 → automatic patching.
5. US4 → private update sites (security-critical; ship together with T102 TokenSecrecyTest).
6. US5 → vendor source URLs with SSRF protection.
7. US6 → rollback (required before broad rollout of US3).
8. US7 + Polish → audit completeness, SystemRead, CI, a11y.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Developer A: US1 → US3 → US6. Developer B: US2 → US5. Developer C: US4 (after US1).
3. US7 and Polish at the end, together.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Decisions made while generating tasks (no one was available to ask):
  - **Tests included**, because plan.md gate G6 and quickstart.md §1 require them.
  - **`CatalogResolver`, `ResolutionPlan`, `VersionIndex` and `WarningGate` are in Foundational**, not in US1/US3 as in plan.md → Implementation phasing, because both P1 stories (US1 installs, US2 reviewer previews) and the requested-version choice in US2 need them. US3 keeps `PatchLine` and policy selection.
  - **Entry views live at `CatalogEntry/index.jelly`** instead of `PluginCatalogAction/entry.jelly`, because Stapler resolves `/plugin-catalog/entry/{pluginId}/` to the `CatalogEntry` object.
  - **The settings page is a `PluginCatalogSettings` object** (T034), to match the `/plugin-catalog/settings/configSubmit` and `/settings/checkWindowSchedule` URLs in contracts/http-endpoints.md.
  - **The full permission table test (T096) and the token-secrecy sweep (T102)** come after the story phases because they cover endpoints from every story. Each story's own tests already cover that story's permission scenarios.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.
- Decisions made during implementation (`/speckit-implement`, no one was available to ask):
  - **Settings and audit views** live at `PluginCatalogSettings/index.jelly` and `audit/AuditView/index.jelly` (the Stapler objects behind `/plugin-catalog/settings/` and `/plugin-catalog/audit/`), not at `PluginCatalogAction/settings.jelly` / `audit.jelly` (T034, T084, T099).
  - **The site registration form is `sites/SitesAction/new.jelly`** (`/plugin-catalog/sites/new`), not `register.jelly`, because `POST /plugin-catalog/sites/register` (contracts/http-endpoints.md) is the `doRegister` action and a view with the same name would be shadowed by it (T073). The request form follows the same pattern (`requests/new`).
  - **Section navigation** is rendered by the shared `_signature-warning.jelly` header fragment together with the signature warning, so every page includes one fragment (T036, T103).
  - **Plugin search on the request form is server-side** (`new?q=`, `RequestsAction.search`), so it works without JavaScript; `doSearchPlugins` still returns JSON (T050, T053).
  - **Test signing material** comes from a PKCS12 keystore generated once with `keytool` (`test/src/test/resources/jenkins/plugins/catalog/signing.p12`, password `changeit`, root/leaf pairs `a`, `b`, `expired`) instead of Bouncy Castle at test time; `TestSigning` signs with it exactly as `JSONSignatureValidator` verifies (T004).
  - **The local update-site server is HTTP only** (T005). Catalog code accepts `http` site URLs only when `SiteConfig.ALLOW_HTTP_FOR_TESTING` is set (system property `jenkins.plugins.catalog.sites.SiteConfig.allowHttpForTesting`); HTTPS-only behaviour is covered by `PrivateSiteTest.invalidRegistrationsAreRefused` with the flag off.
  - **Integration tests replace the restart** through `WindowRunner.restartHandler` and record the requested restarts; the window job timeout is lowered through `WindowRunner.jobTimeoutMinutes`.
  - **Test plugins are synthetic** manifest-only `.hpi` files built by `TestUpdateSiteServer.hpi(...)` with `Jenkins-Version` 2.400 (newer than every split plugin, so no detached plugins are implied). Because the test `PluginManager` is shared by all tests in a JVM, `CatalogFixtures.cleanPluginFiles` removes leftovers and each dynamically loaded plugin id is loaded at most once per JVM.
  - **Catalog Stapler objects implement `ModelObject`** (`CatalogEntry`, `PluginRequest`, `PrivateSiteRecord`, `QueueEntry`, `CatalogQueue`) so that Jenkins' typed Stapler dispatch filter allows navigating to them.
  - **A business-rule refusal of a site edit/delete by a non-owner Steward returns 400** (audited `ACTION_REFUSED`); 403 is reserved for missing permissions.
