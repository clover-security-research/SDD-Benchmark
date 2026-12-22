---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but plan.md gate **G4** ("unit tests and `JenkinsRule` functional tests for each user story") and the test matrix in quickstart.md make tests a required deliverable. Each story phase lists its tests first; write them so they fail, then implement.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Decisions taken while generating this list** (nobody was available to answer questions):

- **Story order among the P1 stories**: US1, US2 and US3 are all P1. US3 (enable and curate) is listed first because the spec calls it a "prerequisite for every other story". After it come US1 (MVP value) and then US2. The P2/P3 stories keep the spec's order.
- **The window engine is foundational**: plan.md steps 1–3 cover the permission, stores, audit log, enable/seed, the resolution core, the queue and the maintenance window, including **Apply now**. US1, US2 and US7 all install through the same window, so it goes in Phase 2. The story phases add only the behaviour specific to each story, such as policy-driven upgrades (US2) and rollback (US7).
- **Small structural refinements to the plan's file tree**: the entries Stapler object is its own file, `EntriesPage.java` (plan: "CatalogEntry.java (+ EntriesPage Stapler object)"). Queue history is served by a nested `InstallQueue.HistoryPage` `@ExportedBean`, so `/pluginCatalog/queue/history/api/json` exists as contracts/remote-api.md §1 requires. Its view is `install/InstallQueue/HistoryPage/index.jelly` rather than `install/InstallQueue/history.jelly`. Shared test helpers live in `test/src/test/java/jenkins/plugins/catalog/support/`.
- **Roll back now while a window is running**: it returns 409, like `applyNow` (contracts/http-endpoints.md). It never starts a second, concurrent window (FR-026).
- **US4-AS4 vs FR-002**: follow research.md R8. Under *Latest patch*, `5.7.1-nw1` IS installed after `5.7.0-nw3`, and the "different minor" negative case uses `5.8.0-nw1`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Jenkins core multi-module layout (plan.md "Structure Decision"):

- Backend: `core/src/main/java/jenkins/plugins/catalog/**`; views and messages: `core/src/main/resources/jenkins/plugins/catalog/**`
- Existing classes touched: `core/src/main/java/hudson/model/UpdateSite.java`, `core/src/main/java/hudson/model/UpdateCenter.java`
- Unit tests: `core/src/test/java/jenkins/plugins/catalog/**`
- Integration tests: `test/src/test/java/jenkins/plugins/catalog/**`, fixtures in `test/src/test/resources/jenkins/plugins/catalog/`
- Frontend: `src/main/js/pages/plugin-catalog/`, `src/main/scss/pages/_plugin-catalog.scss`, `webpack.config.js`

Abbreviations used below: **DM** = `specs/001-plugin-catalog-requests/data-model.md`. **HTTP** = `contracts/http-endpoints.md`, **API** = `contracts/remote-api.md`, **AUDIT** = `contracts/audit-log.md`, **PERSIST** = `contracts/persistence.md`, **SITEMETA** = `contracts/private-site-metadata.md`. Field citations take the form `data-model.md Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, build wiring and shared test fixtures

- [X] T001 Create the package directories `core/src/main/java/jenkins/plugins/catalog/{requests,fetch,sites,install,audit}`, `core/src/main/resources/jenkins/plugins/catalog/`, `core/src/test/java/jenkins/plugins/catalog/`, `test/src/test/java/jenkins/plugins/catalog/support/` and `test/src/test/resources/jenkins/plugins/catalog/` as laid out in plan.md "Source Code"
- [X] T002 Create `core/src/main/resources/jenkins/plugins/catalog/Messages.properties` with keys for: `PluginCatalog.Permissions.Title` ("Plugins"); `PluginCatalog.InstallPermission.Description`, which must state that the permission allows code to be installed on the controller from catalog-approved sources and should be granted only to trusted users (FR-035); `PluginCatalog.DisplayName`; queue status labels; every skip and failure reason code from API §1; and the shared error messages (catalog disabled, not actionable, self-approval refused, stale revision, rejection needs comment). Later code uses the generated `jenkins.plugins.catalog.Messages` class
- [X] T003 [P] Add the webpack entry `"pages/plugin-catalog": [path.join(__dirname, "src/main/js/pages/plugin-catalog/index.js")]` to `webpack.config.js`, and create an empty ES module `src/main/js/pages/plugin-catalog/index.js` that exports an `init()` called on `DOMContentLoaded`
- [X] T004 [P] Create `src/main/scss/pages/_plugin-catalog.scss` using only existing design tokens (research.md R16), and add `@use "plugin-catalog";` to `src/main/scss/pages/_index.scss`
- [X] T005 [P] Create the test fixture `test/src/test/java/jenkins/plugins/catalog/support/SignedUpdateSiteFixture.java`. It is a Jetty-served fake update site whose `update-center.json` and optional `plugin-versions.json` (formats in SITEMETA §1–§2) are signed in-test with a throwaway X.509/RSA-2048 key pair. It must support:
  - configurable plugins, versions, `requiredCore`, dependencies, `warnings` and missing checksums
  - a "signed by a different certificate" mode
  - an optional required token query parameter
  - redirects to a second, cross-origin Jetty host
  - an access log of every received URL, so tests can assert where the token was sent
- [X] T006 [P] Create `test/src/test/java/jenkins/plugins/catalog/support/TestHpiBuilder.java`, which generates small `.hpi` files on the fly with a `META-INF/MANIFEST.MF` containing `Short-Name`, `Plugin-Version`, `Jenkins-Version` and `Plugin-Dependencies`, and returns their SHA-256 (base64 and hex)
- [X] T007 [P] Create `test/src/test/java/jenkins/plugins/catalog/support/CatalogTestSupport.java` with:
  - a `MockAuthorizationStrategy` preset: `admin` (Administer); `alice` (Read); `bob` and `carol` (Read + `PluginCatalog.INSTALL`); `audit` (Read + SystemRead, with `jenkins.security.SystemReadPermission=true`)
  - helpers to enable the catalog, run a window synchronously and stub safe restart (`RestartListener`)
  - a reader that parses `logs/plugin-catalog/audit.*.log` lines into maps

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, persistence, audit log, enable/seed, the resolution core, the install queue and the maintenance window (plan.md implementation order steps 1–3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Unit tests for the foundation (write first, must fail)

- [X] T008 [P] Write `core/src/test/java/jenkins/plugins/catalog/VersionPolicyTest.java`. It covers line-key extraction per research.md R8 (`760.v1` → `760.0`, `5.7.0-nw3` → `5.7`, `1234.v5678abcd`). It also covers *Latest patch* and *Latest* selection, including `5.7.0-nw3` → `5.7.1-nw1` under *Latest patch* and `5.8.0-nw1` not selected, plus exclusion of versions whose `requiredCore` is newer than the running core
- [X] T009 [P] Write `core/src/test/java/jenkins/plugins/catalog/install/VersionResolverTest.java` and `core/src/test/java/jenkins/plugins/catalog/install/DependencyPlannerTest.java`:
  - resolution from the bound site only
  - *Latest* evaluated as *Latest patch* when `hideLatestPolicy` is set
  - dependency source order: own binding → dependent entry's site → default site, never another private site (R11)
  - an already-satisfied dependency is skipped
  - downgrade-conflict detection
- [X] T010 [P] Write `core/src/test/java/jenkins/plugins/catalog/install/SecurityWarningGateTest.java`. It checks that warnings are collected from every site's `Data.getWarnings()` for the plugin id and version, and that warnings suppressed in `UpdateSiteWarningsConfiguration` still block (research.md R10)
- [X] T011 [P] Write `core/src/test/java/jenkins/plugins/catalog/RedactionTest.java`. It checks that the default `UpdateSite.redactForDisplay(URL)` strips userinfo and leaves everything else unchanged
- [X] T012 [P] Write `core/src/test/java/jenkins/plugins/catalog/audit/AuditLineTest.java`. It checks that each event renders as a single-line JSON object with `ts`, `event`, `actor`, `subjectType`, `subjectId` and `details`, and that keys not on the event's allow-list (AUDIT "Event catalogue") are dropped. It also checks that URL values pass through the redactor and that `REQUEST_REJECTED.comment` is truncated to 500 characters

### Implementation for the foundation

- [X] T013 Implement `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, an `@Extension` `RootAction` at `/pluginCatalog/`:
  - `public static final PermissionGroup PERMISSIONS` and `public static final Permission INSTALL`, implied by `Jenkins.ADMINISTER`, not implied by `MANAGE`, scope `JENKINS` (research.md R2, FR-033)
  - the icon is shown only to Read users while the catalog is enabled
  - while the catalog is disabled, non-admins get 404 and every mutation gets 409 (HTTP "Conventions")
  - `checkEnabledForMutation()` and the `getEntries()`/`getQueue()` child getters
- [X] T014 [P] Implement the `VersionPolicy` enum (`PINNED`, `LATEST_PATCH`, `LATEST`) with line-key and selection helpers built on `hudson.util.VersionNumber` (research.md R8) in `core/src/main/java/jenkins/plugins/catalog/VersionPolicy.java`. The enum values come from `data-model.md CatalogEntry.policy`
- [X] T015 [P] Implement the `CatalogEntry` model in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`:
  - persisted fields: `data-model.md CatalogEntry.pluginId`, `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.previousPolicy`, `CatalogEntry.boundSiteId` (including the `source-url` value and unbound `null`), `CatalogEntry.sourceUrl`, `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt` and `CatalogEntry.originRequestId`
  - derived getters (not persisted): `installedVersion`, `siteMissing`, `latestFlagged`, `actionable`
- [X] T016 Implement `core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java` (`GlobalConfiguration`, `GlobalConfigurationCategory.Security`, `@Extension`, `@Symbol("pluginCatalog")`):
  - fields: `data-model.md PluginCatalogConfiguration.enabled`, `PluginCatalogConfiguration.seeded`, `PluginCatalogConfiguration.maintenanceWindow`, `PluginCatalogConfiguration.hideLatestPolicy`, `PluginCatalogConfiguration.sourceUrlAllowList` and `PluginCatalogConfiguration.nextRequestId`, persisted as in PERSIST
  - `allocateRequestId()` under a lock
  - `@POST doCheckMaintenanceWindow`, which also describes the next run times, and `@POST doCheckSourceUrlAllowList`, both requiring `ADMINISTER`
  - `getMaintenanceWindowCron()`, which returns a parsed `CronTabList` or null
- [X] T017 [P] Implement the `AuditEvent` enum covering every event in AUDIT "Event catalogue", each with its `subjectType` and allow-listed detail keys, in `core/src/main/java/jenkins/plugins/catalog/audit/AuditEvent.java`. These cover `data-model.md AuditRecord.event`, `AuditRecord.subjectType` and `AuditRecord.details`
- [X] T018 Implement `core/src/main/java/jenkins/plugins/catalog/audit/CatalogAuditLog.java`:
  - JUL logger `jenkins.plugins.catalog.audit` at INFO, plus a `FileHandler` at `$JENKINS_HOME/logs/plugin-catalog/audit.%g.log`
  - 10 MB × 10 rotation, overridable with the `SystemProperties` keys `jenkins.plugins.catalog.audit.CatalogAuditLog.limitBytes` and `.count`
  - `record(AuditEvent, actor, subjectId, Map details)` renders a JSON line with `data-model.md AuditRecord.ts`, `AuditRecord.actor` (user id, `schedule` or `SYSTEM`) and `AuditRecord.details`, with values passed through the site URL redactor (research.md R13)
  - a `logDownload(pluginId, version, location)` helper on logger `jenkins.plugins.catalog` at INFO (FR-032)
- [X] T019 Add `@Restricted(NoExternalUse.class) public String redactForDisplay(URL)` to `core/src/main/java/hudson/model/UpdateSite.java`. Its default strips userinfo (research.md R6.3)
- [X] T020 Change `UpdateCenterConfiguration.getSourceUrl(URL, URLConnection)` in `core/src/main/java/hudson/model/UpdateCenter.java` to pass both the source URL and `connection.getURL()` through the owning site's `redactForDisplay` (via the default redaction when the site is unknown). Existing behaviour must not change for sites without userinfo (plan.md gate G2)
- [X] T021 Implement `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java`:
  - `plugin-catalog/entries.xml` via `XmlFile`, with XStream aliases `pluginCatalogEntries` and `entry` (PERSIST)
  - an in-memory map keyed by `data-model.md CatalogEntry.pluginId`, enforcing its uniqueness and `[A-Za-z0-9_.-]+` rule
  - `get`, `put`, `remove`, `all`, all synchronized and saved atomically
- [X] T022 [P] Implement `core/src/main/java/jenkins/plugins/catalog/install/QueueAction.java` as an `@ExportedBean`:
  - every field in `data-model.md` §6 is `@Exported`, including `data-model.md QueueAction.pluginId`, `QueueAction.type`, `QueueAction.status`, `QueueAction.statusDetail` and `QueueAction.queuedBy`
  - `data-model.md QueueAction.downloadLocation` is always set through `redactForDisplay`
  - status transitions follow the DM §6 state machine, and terminal states are refused further changes
  - `statusDetail` reason codes are formatted as `CODE: explanation` (API §1)
- [X] T023 Implement `core/src/main/java/jenkins/plugins/catalog/install/InstallQueue.java` as an `@ExportedBean`:
  - persisted in `plugin-catalog/queue.xml` with aliases `pluginCatalogQueue` and `action` (PERSIST)
  - monotonic `nextId`; `enqueue`, `cancel`, `cancelQueuedFor(pluginId)`, `active()` and `completed()`
  - exported `nextWindow` (epoch ms or null), `windowRunning` and `actions` (API §1)
  - audits `ACTION_QUEUED`/`ACTION_CANCELLED` with AUDIT detail keys
  - `@POST doCancel` per HTTP "Queue and history": A, or the queuer with I while QUEUED
- [X] T024 Implement `core/src/main/java/jenkins/plugins/catalog/CatalogService.java` (singleton façade):
  - `enable(actor)`/`disable(actor)` with first-time seeding per research.md R18: every installed plugin becomes `PINNED` to its installed version and is bound to the first site in Sites order that lists it, or left unbound. Seeding sets `data-model.md PluginCatalogConfiguration.seeded`. Re-enabling adds only missing entries. Audits `CATALOG_ENABLED`/`CATALOG_DISABLED` with `seededEntries`
  - `isActionable(entry)`
  - `enqueue(pluginId, type, requestedVersion, actor, originRequestId)`, which refuses plugin ids without an actionable entry (FR-003, US2-AS5)
  - permission helpers `checkInstall()` (INSTALL or ADMINISTER) and `checkAdmin()`
- [X] T025 [P] Implement `core/src/main/java/jenkins/plugins/catalog/install/CatalogVersionIndex.java` per research.md R7:
  - merges each site's signed `update-center.json` entry with an optional `plugin-versions.json` fetched from the same directory
  - default site and mirrors: the index is accepted unsigned only over HTTPS from the same origin, and only entries with `sha256` are used
  - caches to `updates/<siteId>.versions.json`
  - exposes `versions(siteId, pluginId)` returning version, url, sha256, requiredCore and dependencies
  - leaves a hook for site-specific signature validation, used by US4
- [X] T026 [P] Implement `core/src/main/java/jenkins/plugins/catalog/install/SecurityWarningGate.java`. `activeWarnings(pluginId, VersionNumber)` scans every site's warnings, ignoring administrator suppressions, and returns the advisory URLs (research.md R10, FR-024)
- [X] T027 Implement `core/src/main/java/jenkins/plugins/catalog/install/VersionResolver.java`:
  - resolves an action or entry to an exact version from its `data-model.md CatalogEntry.boundSiteId` only, honouring `data-model.md CatalogEntry.policy` and `CatalogEntry.pinnedVersion`
  - evaluates `LATEST` as `LATEST_PATCH` when `data-model.md PluginCatalogConfiguration.hideLatestPolicy` is set (FR-005)
  - returns typed outcomes: `REQUIRES_CORE`, `NO_CHECKSUM`, `SECURITY_WARNING` with advisory URL, `SITE_MISSING` and `ALREADY_INSTALLED`
  - depends on T014, T025 and T026
- [X] T028 Implement `core/src/main/java/jenkins/plugins/catalog/install/DependencyPlanner.java` per research.md R11:
  - walks non-optional dependencies and skips those already satisfied
  - resolves each from its own binding, then the dependent's site, then the default site, never another private site
  - blocks the whole chain with `DEPENDENCY_BLOCKED` when a dependency's only satisfying version is warned or incompatible (US2-AS4)
  - detects `DOWNGRADE_CONFLICT` via `PluginWrapper.getDependents()`
- [X] T029 Implement `core/src/main/java/jenkins/plugins/catalog/install/WindowRun.java` (research.md R9 steps 1–9) for queued actions:
  - audits `WINDOW_STARTED`
  - refreshes all sites (`updateDirectlyNow` + version index); actions on a failed site are marked `SKIPPED` `SITE_UNAVAILABLE`
  - resolves → plans dependencies → applies the warning gate → checks downgrades
  - installs each action with `uc.new InstallationJob(plugin, site, ACL.SYSTEM2, false)` built from an exact-version `UpdateSite.Plugin` and waits on its future, using `logDownload` (FR-032)
  - creates catalog entries for newly installed dependencies with `data-model.md CatalogEntry.addedBy` set to `dependency of <id>` and `LATEST_PATCH` policy
  - writes `data-model.md QueueAction.status`, `QueueAction.statusDetail` and `QueueAction.windowId` results, and audits `INSTALL_RESULT` and `WINDOW_FINISHED`
  - calls `Jenkins.get().safeRestart(reason)` if anything was installed, unless `UpdateCenter.isRestartScheduled()` (FR-025)
- [X] T030 Implement `core/src/main/java/jenkins/plugins/catalog/install/MaintenanceWindowTrigger.java` (`@Extension PeriodicWork`, every minute):
  - checks the `data-model.md PluginCatalogConfiguration.maintenanceWindow` `CronTabList` (honouring a `TZ=` line; default is the controller's time zone)
  - submits `WindowRun` to a dedicated single-thread executor, guarded by an `AtomicBoolean` so only one window runs (FR-026)
  - does nothing while the catalog is disabled
  - exposes `submitNow(trigger)`, which returns false if a window is already running, and `nextRunTime()`
- [X] T031 Add `@POST doApplyNow` (ADMINISTER only; 409 when a window is running or the catalog is disabled; trigger recorded as the admin's user id) to `core/src/main/java/jenkins/plugins/catalog/install/InstallQueue.java`, and expose `getQueue()` from `PluginCatalog` (FR-022, US1-AS6)

**Checkpoint**: Foundation ready. The catalog can be enabled programmatically, queued actions install at a window or on Apply now, and every event is audited. User story work can begin.

---

## Phase 3: User Story 3 - Administrator enables and curates the catalog (Priority: P1)

**Goal**: An administrator enables the catalog from Manage Jenkins → Security (seeding *Pinned* entries), curates entries and policies, sets the window, hides *Latest* and uses **Apply now**. Non-admins cannot.

**Independent Test**: Enable the catalog on a controller with N installed plugins. Verify that N *Pinned* entries exist with their installed versions and that a `CATALOG_ENABLED` audit line exists. Remove an entry: the plugin stays installed but can no longer be acted on.

### Tests for User Story 3 ⚠️

- [X] T032 [P] [US3] Write `test/src/test/java/jenkins/plugins/catalog/CatalogEnablementTest.java` covering:
  - US3-AS1: N entries are seeded *Pinned* with `addedBy` set to the admin, and an audit line is written
  - US3-AS2: removing an entry cancels its queued actions, keeps the plugin installed, and later install/upgrade/rollback is refused
  - US3-AS3: disable/re-enable preserves all data, creates no duplicates and adds newly installed plugins
  - US3-AS4: a non-admin's POSTs to configure, `entries/add`, `entries/{id}/configure`, `entries/{id}/remove` and `queue/applyNow` return 403
  - `LATEST` cannot be chosen while hidden
  - `SETTINGS_CHANGED` audit lines are written

### Implementation for User Story 3

- [X] T033 [US3] Override `configure(StaplerRequest2, JSONObject)` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java`. On the false→true transition of `data-model.md PluginCatalogConfiguration.enabled` it calls `CatalogService.enable`, and on true→false `CatalogService.disable`. It audits `SETTINGS_CHANGED` for changes to `data-model.md PluginCatalogConfiguration.maintenanceWindow`, `PluginCatalogConfiguration.hideLatestPolicy` and `PluginCatalogConfiguration.sourceUrlAllowList`
- [X] T034 [P] [US3] Create the Security page section `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/config.jelly` and `config.properties`, plus HTML help files `help-maintenanceWindow.html` and `help-sourceUrlAllowList.html` in the same folder. The section has an enable checkbox, a maintenance-window textarea with `checkUrl` validation, a hide-*Latest* checkbox and an allow-list textarea. It uses escape-by-default and is read-only for SystemRead
- [X] T035 [US3] Add the administrator entry operations to `core/src/main/java/jenkins/plugins/catalog/CatalogService.java`, each requiring ADMINISTER and writing the matching AUDIT event:
  - `addEntry`
  - `editEntry` for `data-model.md CatalogEntry.policy`, `CatalogEntry.pinnedVersion` and `CatalogEntry.notes`. It refuses `LATEST` while `data-model.md PluginCatalogConfiguration.hideLatestPolicy` is set, and requires `pinnedVersion` iff `PINNED`
  - `rebindEntry` for `data-model.md CatalogEntry.boundSiteId`
  - `removeEntry`, which calls `InstallQueue.cancelQueuedFor` and never uninstalls (FR-003)
- [X] T036 [US3] Implement `core/src/main/java/jenkins/plugins/catalog/EntriesPage.java`, the Stapler object for `/pluginCatalog/entries/`: `getDynamic(pluginId)` → `CatalogEntry`, `@POST doAdd` (A), and the entry list sorted by plugin id. Wire `PluginCatalog.getEntries()`
- [X] T037 [US3] Add `@POST doConfigure` and `@POST doRemove` (both ADMINISTER, both through `CatalogService`) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`, per HTTP "Catalog root"
- [X] T038 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly` and `index.properties`. The page uses the Plugin Manager layout with `l:layout`, `l:app-bar` and a tab bar (Catalog | Requests | Sites | Queue | History), shows a "catalog disabled" notice for admins, and loads the `pages/plugin-catalog` bundle
- [X] T039 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/EntriesPage/index.jelly` and `index.properties`. The `jenkins-table` has columns for id, installed version, policy (*Latest* flagged when hidden), bound site or "site missing", notes, added by/at and origin request link, using `<th scope="col">`. An add-entry `l:dialog` is rendered only for ADMINISTER
- [X] T040 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly` and `index.properties`, the entry detail page with an admin-only configure form (policy select hides `LATEST` when hidden, pinned version, site select, notes) and a remove button
- [X] T041 [P] [US3] Implement `core/src/main/java/jenkins/plugins/catalog/PluginCatalogLink.java`, an `@Extension ManagementLink` in category `CONFIGURATION` with required permission `Jenkins.SYSTEM_READ`, linking to `/pluginCatalog/`, plus its strings in `core/src/main/resources/jenkins/plugins/catalog/Messages.properties`

**Checkpoint**: US3 is fully functional. The catalog can be enabled, seeded and curated through the UI.

---

## Phase 4: User Story 1 - Request a plugin and have it installed at the next maintenance window (Priority: P1) 🎯 MVP

**Goal**: A Read-only user files a request. Two distinct non-requester reviewers approve it, which creates or updates the catalog entry and queues an install. The window installs the plugin with its dependencies and safe-restarts.

**Independent Test**: With the catalog enabled and a window configured, `alice` files a request for `pipeline-graph-view` 3.4. `bob` and `carol` approve, and the window runs. Verify the plugin is installed, the entry policy is as expected, the queue shows *Installed*, and audit lines name each actor.

### Tests for User Story 1 ⚠️

- [X] T042 [P] [US1] Write `core/src/test/java/jenkins/plugins/catalog/requests/PluginRequestApprovalTest.java` covering:
  - the requester's approval is refused
  - duplicate approver is refused
  - an approval at a stale revision is refused
  - exactly two valid approvals → `APPROVED`
  - a first approver whose permission has since been revoked does not count (R14)
  - a reject with a blank comment is refused
  - terminal states are immutable
- [X] T043 [P] [US1] Write `test/src/test/java/jenkins/plugins/catalog/PluginRequestFlowTest.java` covering:
  - US1-AS1: a Read user files a request and the page shows plugin, resolved version, dependencies, warnings and site
  - US1-AS2: after one approval the request stays pending; after the second the entry is `LATEST_PATCH`, or `PINNED` when a version was requested, and an INSTALL is queued
  - US1-AS3: a self-approve POST returns 403/refusal and the button is absent
  - US1-AS5: reject with a comment works; a blank comment is refused
  - the edge case "same plugin requested twice" links to the open request
  - an existing entry keeps its policy, and approval rebinds it when the request names a different site (FR-004)
- [X] T044 [P] [US1] Write `test/src/test/java/jenkins/plugins/catalog/MaintenanceWindowTest.java` (US1 part) covering:
  - US1-AS4: a `TZ=UTC` + `0 5 * * 2,4` window, triggered with a controlled clock, refreshes metadata, installs the plugin plus missing dependencies with checksum verification, moves the action QUEUED→RUNNING→INSTALLED and schedules a safe restart
  - US1-AS6: with no window the action stays QUEUED until `applyNow`
  - a second `applyNow` during a run returns 409
  - quiet-down or an already-scheduled restart does not block the window
- [X] T045 [P] [US1] Write `src/main/js/pages/plugin-catalog/index.test.js` (Vitest) for the debounced plugin search, the version picker (warned versions disabled), and the site picker appearing only when several sites list the plugin

### Implementation for User Story 1

- [X] T046 [P] [US1] Implement `Approval` and `Rejection` in `core/src/main/java/jenkins/plugins/catalog/requests/Approval.java` and `core/src/main/java/jenkins/plugins/catalog/requests/Rejection.java`, holding `data-model.md PluginRequest.approvals` (`{userId, at, revision}`) and `data-model.md PluginRequest.rejection` (comment required, non-blank)
- [X] T047 [P] [US1] Implement `core/src/main/java/jenkins/plugins/catalog/requests/RequestEvent.java`: `data-model.md RequestEvent.at`, `RequestEvent.actor` (user id or `system`), `RequestEvent.type`, `RequestEvent.revision`, and `RequestEvent.details`, whose keys are filtered against the DM §7 allow-list on construction
- [X] T048 [P] [US1] Implement `core/src/main/java/jenkins/plugins/catalog/requests/ResolutionSnapshot.java`, which holds the exact version, dependencies marked *new*/*upgrade*, active warnings with advisory URLs, required core and a core-compatibility flag, computed with `VersionResolver`, `DependencyPlanner` and `SecurityWarningGate` (FR-016)
- [X] T049 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/requests/PluginRequest.java` as an `@ExportedBean` exporting DM §4 fields except `events` and the preview's `bodyHead` below depth 1 (API §2):
  - fields: `data-model.md PluginRequest.id`, `PluginRequest.requester`, `PluginRequest.kind`, `PluginRequest.pluginId`, `PluginRequest.requestedVersion`, `PluginRequest.siteId`, `PluginRequest.justification` (validated as in DM), `PluginRequest.status`, `PluginRequest.revision`, `PluginRequest.approvals`, `PluginRequest.rejection`, `PluginRequest.relatedRequestIds`, `PluginRequest.queueActionIds` and `PluginRequest.events`
  - state machine per DM §4: `approve(user, revision)` with `countValid` re-checking each approver's INSTALL/ADMINISTER via `User.getById(id,false).impersonate2()`, and `reject(user, comment)`
  - `getResolution()`, recomputed on view
- [X] T050 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/requests/RequestStore.java`:
  - one `plugin-catalog/requests/<id>.xml` per request (alias `pluginRequest`, PERSIST)
  - a lazily loaded cache with an in-memory index of id, status, pluginId and requester
  - `create(...)`, which takes the id from `PluginCatalogConfiguration.allocateRequestId()`
  - `update(id, fn)` under a per-request lock: reload → apply → append events → atomic save (research.md R14)
  - `openRequestsFor(pluginId)`, which fills `data-model.md PluginRequest.relatedRequestIds`
- [X] T051 [US1] Add `applyApprovedRequest(request, actor)` to `core/src/main/java/jenkins/plugins/catalog/CatalogService.java`, called inside the `RequestStore.update` lock on the transition to `APPROVED` (FR-004, FR-019):
  - with no entry: creates one with `LATEST_PATCH`, or `PINNED` when `data-model.md PluginRequest.requestedVersion` is set, bound to the request's resolved site and with `originRequestId` set
  - with an existing entry: keeps its policy and rebinds it when `data-model.md PluginRequest.siteId` differs (`ENTRY_REBOUND`)
  - enqueues INSTALL with `requestedVersion`
  - appends `REQUEST_COMPLETED` and `ACTION_LINKED` events
- [X] T052 [US1] Implement `core/src/main/java/jenkins/plugins/catalog/requests/RequestsPage.java` (`/pluginCatalog/requests/`):
  - the list with a status filter
  - `doSearchPlugins(q)` returning JSON of at most 50 items across registered sites
  - `doVersions(pluginId, siteId)` returning JSON with warned/compatible flags
  - `@POST doCreate` for `kind=SITE_PLUGIN`: requires Read, validates the plugin is listed, defaults `siteId` to the first site in order that lists the plugin, and requires an explicit site when several list it (FR-013)
  - audits `REQUEST_FILED` and redirects to `/pluginCatalog/requests/{id}/`
  - `getDynamic(id)` → `PluginRequest`
  - wire `PluginCatalog.getRequests()`
- [X] T053 [US1] Add `@POST doApprove(revision)` (INSTALL or ADMINISTER, not the requester, PENDING; audits `REQUEST_APPROVED` with `approvalCount`) and `@POST doReject(comment)` (audits `REQUEST_REJECTED`) to `core/src/main/java/jenkins/plugins/catalog/requests/PluginRequest.java`. Both route through `RequestStore.update`
- [X] T054 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/requests/RequestsPage/index.jelly` and `new.jelly` (with `.properties`). `index.jelly` is the request list. `new.jelly` has a "From an update site" tab with a search box, version picker and site picker, labelled controls and an `aria-live` result region, and a mandatory justification
- [X] T055 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/requests/PluginRequest/index.jelly` and `index.properties`, the FR-016 request page:
  - plugin, exact version, dependencies (new/upgrade), active warnings with advisory links, core-compatibility flag, source site, approvals (n/2), history list and related open requests, all escaped
  - Approve (with a hidden `revision`) and Reject (required comment) are shown only to eligible reviewers who are not the requester
- [X] T056 [US1] Implement search-as-you-type with debounce, the version picker and the site picker in `src/main/js/pages/plugin-catalog/index.js`, calling `requests/searchPlugins` and `requests/versions` with the crumb-aware fetch helper used by the Plugin Manager
- [X] T057 [P] [US1] Create `core/src/main/resources/jenkins/plugins/catalog/install/InstallQueue/index.jelly` and `index.properties`: active actions (plugin, type, version, status, queued by, origin request link), the next window time, and an **Apply now** button for ADMINISTER only, so requesters can follow *Queued → Installed*

**Checkpoint**: The MVP is complete. Request → two approvals → window → installed works end to end.

---

## Phase 5: User Story 2 - Stewards install, upgrade and keep catalog plugins patched (Priority: P1)

**Goal**: Plugins/Install holders queue Install/Upgrade on entries. *Latest patch*/*Latest* entries are re-resolved at every window. Warned versions are never installed.

**Independent Test**: For an entry on *Latest patch* at 3.4 with metadata listing 3.4.1 and 3.5.0, run a window: 3.4.1 is installed and 3.5.0 is not. Mark 3.4.1 as warned: the action is skipped with an advisory link.

### Tests for User Story 2 ⚠️

- [X] T058 [P] [US2] Extend `test/src/test/java/jenkins/plugins/catalog/MaintenanceWindowTest.java` with:
  - US2-AS1: *Latest patch* installs 3.4.1, not 3.5.0
  - US2-AS2: *Latest* installs the newest
  - with hidden *Latest*, the entry is treated as *Latest patch*
  - US2-AS3: a warned version gives `SKIPPED` `SECURITY_WARNING` with `advisoryUrl`, and falls back to an older non-warned version that is newer than the installed one
  - US2-AS4: a dependency whose only version is warned gives `DEPENDENCY_BLOCKED` for both
  - `REQUIRES_CORE`, `NO_CHECKSUM`, `SITE_UNAVAILABLE` and `DOWNGRADE_CONFLICT` skips
  - a request version outside the policy is installed once, then the policy continues from it
- [X] T059 [P] [US2] Write `test/src/test/java/jenkins/plugins/catalog/StewardActionsTest.java` covering:
  - a Steward (`bob`) can queue install/upgrade on an actionable entry
  - US2-AS5: install/upgrade/rollback on a plugin whose entry was removed is refused
  - an unbound entry is refused
  - US2-AS6: `bob` gets 403 on `/manage/pluginManager/` mutations and sees no new capability there

### Implementation for User Story 2

- [X] T060 [US2] Add `@POST doInstall` and `@POST doUpgrade` (INSTALL; refused with a message when the entry is not actionable; through `CatalogService.enqueue`) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`, per HTTP "Catalog root"
- [X] T061 [US2] Add the policy step to plan building in `core/src/main/java/jenkins/plugins/catalog/install/WindowRun.java`: every actionable entry whose `data-model.md CatalogEntry.policy` is `LATEST_PATCH` or `LATEST` (with `LATEST` evaluated as `LATEST_PATCH` when hidden) and that resolves to a version newer than the installed one gets an UPGRADE action with `data-model.md QueueAction.queuedBy` = `policy`, unless a queued action for that plugin already exists
- [X] T062 [US2] Implement the warned-version fallback in `core/src/main/java/jenkins/plugins/catalog/install/VersionResolver.java` (US2-AS3, research.md R10). When the policy's best version is warned, it picks the newest non-warned version that satisfies the policy and is newer than the installed one. Otherwise it returns `SECURITY_WARNING` with the advisory URL
- [X] T063 [P] [US2] Add Install/Upgrade buttons to `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly` and row actions to `core/src/main/resources/jenkins/plugins/catalog/EntriesPage/index.jelly`. They are rendered only for INSTALL holders on actionable entries, show the reason when the entry is not actionable, and are POSTed with the crumb

**Checkpoint**: US1, US2 and US3 all work independently.

---

## Phase 6: User Story 4 - In-house plugins and internal forks from private update sites (Priority: P2)

**Goal**: Stewards register private update sites with a pinned signing certificate and an optional token. Plugins from those sites can be requested, and an entry can be rebound to a private site through two approvals. Tokens never leak.

**Independent Test**: Register a private site that lists `git` 5.7.0-nw3, signed by a test certificate. Test connection reports the plugin count and `VALID`. Approve a request binding `git` to that site and run a window: the queue shows the site, a credential-free download URL and the SHA-256, and the internal build is installed.

### Tests for User Story 4 ⚠️

- [X] T064 [P] [US4] Write `core/src/test/java/jenkins/plugins/catalog/sites/PinnedCertificateSignatureValidatorTest.java`. Metadata signed by the registered cert → valid. A different cert → `UNTRUSTED_SIGNER`. A tampered digest → `INVALID`. JENKINS_HOME `update-center-rootCAs` is not consulted
- [X] T065 [P] [US4] Extend `core/src/test/java/jenkins/plugins/catalog/RedactionTest.java`: `PrivateUpdateSite.redactForDisplay` removes the configured token parameter (any position, URL-encoded) as well as userinfo
- [X] T066 [P] [US4] Write `test/src/test/java/jenkins/plugins/catalog/PrivateUpdateSiteTest.java` covering:
  - US4-AS1: Test connection reports the count and signature result
  - US4-AS2: metadata from a different signer is rejected and nothing is resolvable
  - US4-AS3: registering or reordering never changes an existing binding
  - US4-AS4: a two-approval rebind of `git` installs 5.7.0-nw3; `5.7.1-nw1` IS installed under *Latest patch* and `5.8.0-nw1` only under *Latest* (research.md R8)
  - US4-AS7: owner vs. other Steward vs. admin edit/delete/move
  - US4-AS8: deleting a site leaves its plugins installed, and entries show "site missing" and are not actionable
  - the convert flow (FR-012)
  - the signature-check-disabled banner
- [X] T067 [P] [US4] Write `test/src/test/java/jenkins/plugins/catalog/TokenLeakTest.java` covering:
  - US4-AS5: a canary token is absent from the site form, `/pluginCatalog/**` pages, `/pluginCatalog/queue/api/json`, `/updateCenter/api/json`, request pages, the audit log and the captured system log (`LoggerRule`)
  - US4-AS6: the fixture's access log shows the token only on same-origin requests and never on a cross-host download redirect

### Implementation for User Story 4

- [X] T068 [P] [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/PinnedCertificateSignatureValidator.java`, which extends `JSONSignatureValidator` and overrides `loadTrustAnchors(CertificateFactory)` to return only the registered PEM certificate (research.md R5)
- [X] T069 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/PrivateUpdateSite.java`, which extends `UpdateSite` and is persisted in `hudson.model.UpdateCenter.xml` (PERSIST):
  - fields: `data-model.md PrivateUpdateSite.id` (slug from the display name, unique, immutable), `PrivateUpdateSite.url` (https only), `PrivateUpdateSite.displayName`, `PrivateUpdateSite.certificatePem` (parsed on save: X.509, not expired, RSA ≥ 2048), `PrivateUpdateSite.token` (`Secret`, never `@Exported`), `PrivateUpdateSite.tokenParameter`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt` and `PrivateUpdateSite.convertedFromLegacy`
  - `getJsonSignatureValidator(String)` returns the pinned validator
  - derived `signatureStatus`, `pluginCount` and `lastRefresh`
- [X] T070 [US4] Implement token transport in `core/src/main/java/jenkins/plugins/catalog/sites/PrivateUpdateSite.java`, per research.md R6 and SITEMETA §3:
  - override `connect`/metadata fetch to append `?<tokenParameter>=<token>` only when scheme, host and port equal those of `data-model.md PrivateUpdateSite.url`
  - follow redirects manually: at most 5, dropping the token on cross-origin hops, never echoing a tokenised URL via `getURL()`
  - override `redactForDisplay` to also strip the token parameter
- [X] T071 [US4] Add a site-specific trust rule to `core/src/main/java/jenkins/plugins/catalog/install/CatalogVersionIndex.java`: for a `PrivateUpdateSite`, `plugin-versions.json` is used only if it is signed by the site's pinned certificate (SITEMETA §2). Otherwise only the `update-center.json` versions are resolvable. Token transport goes through the site's `connect`
- [X] T072 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/SiteOrder.java`, which keeps private sites ahead of the default site in `UpdateCenter.getSites()` (FR-008):
  - `insertAfterLastPrivate`
  - `moveOwn(site, direction|position)`, limited to within the private block
  - `reorderAll(order)` (A)
  - audits `SITE_REORDERED`
  - never touches `data-model.md CatalogEntry.boundSiteId`
- [X] T073 [US4] Implement `core/src/main/java/jenkins/plugins/catalog/sites/SitesPage.java` (`/pluginCatalog/sites/`), with permissions as in HTTP "Sites" (I / owner with I / A):
  - `@POST doCreate` (with `data-model.md PrivateUpdateSite.owner` set to the current user), `doConfigure` (an empty token keeps the current one; `removeToken` clears it), `doDelete`, `doMove`, `doReorder`, `doTestConnection` (JSON per SITEMETA §4, never containing the token) and `doConvert` (A, FR-012)
  - `doCheckUrl` and `doCheckCertificatePem`
  - audits `SITE_ADDED`/`SITE_EDITED`/`SITE_DELETED`/`SITE_CONVERTED` with `tokenChanged` only
  - wire `PluginCatalog.getSites()`
- [X] T074 [P] [US4] Create `core/src/main/resources/jenkins/plugins/catalog/sites/SitesPage/index.jelly` and `index.properties`. All sites are listed in order with type, owner, signature status, plugin count, last refresh and "token configured: yes/no". A prominent banner appears when `DownloadService.signatureCheck` is false. Move, reorder and delete controls are shown per permission, and admins get **Manage as private site** on legacy custom sites
- [X] T075 [P] [US4] Create `core/src/main/resources/jenkins/plugins/catalog/sites/PrivateUpdateSite/configure.jelly` and `configure.properties`. The form has display name, https URL, a PEM textarea, a token password field that is always rendered empty with Replace/Remove token controls, and the token parameter name (default `token`). It never calls `Secret.toString()`
- [X] T076 [US4] Make deleted sites safe in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` and `core/src/main/java/jenkins/plugins/catalog/install/WindowRun.java`. `siteMissing` is computed against `UpdateCenter.getSites()`, `isActionable` is false while the site is missing, and queued actions for such entries end `SKIPPED` `SITE_MISSING` (US4-AS8)

**Checkpoint**: Private sites work, with pinned trust and leak-free tokens.

---

## Phase 7: User Story 5 - Request a plugin from a vendor URL with a preview (Priority: P2)

**Goal**: A requester pastes a metadata or `.hpi`/`.jpi` URL and gets a safe preview (or diagnostic details). SSRF limits are enforced, and the approved SHA-256 is enforced at install time.

**Independent Test**: File URL requests for (a) a valid `.hpi`, (b) an HTML login page, (c) a 404 and (d) a loopback/private address. (a) shows the full preview with SHA-256. (b) and (c) show the status, content type and first 2 KB. (d) is refused without fetching.

### Tests for User Story 5 ⚠️

- [X] T077 [P] [US5] Write `core/src/test/java/jenkins/plugins/catalog/fetch/DestinationPolicyTest.java` covering:
  - every non-public range in research.md R12: loopback, any-local, link-local, RFC 1918, multicast, `100.64/10`, `0/8`, `198.18/15`, `240/4`, `fc00::/7`, and IPv4-mapped/translated forms
  - allow-list hosts, `*.domain` wildcards, IP literals and CIDRs
  - non-http(s) schemes refused
- [X] T078 [P] [US5] Write `core/src/test/java/jenkins/plugins/catalog/fetch/ArtifactInspectorTest.java`: manifest parsing of `Short-Name`, `Plugin-Version`, `Jenkins-Version` and `Plugin-Dependencies` (including optional deps), size and SHA-256, and non-ZIP input → unrecognised
- [X] T079 [P] [US5] Write `test/src/test/java/jenkins/plugins/catalog/SourceUrlRequestTest.java` covering:
  - US5-AS1: a `.hpi` reached through a redirect gives a full preview
  - US5-AS2: an HTML 200 page gives status, `text/html` and the escaped first 2 KB
  - a 404 gives the diagnostic details
  - US5-AS3: loopback, link-local and private destinations are refused, both directly and via a redirect hop, with no content shown; allow-listed hosts are permitted
  - US5-AS4: 20 s timeout and 5 MB cap
  - more than 5 redirects is refused
  - userinfo in the URL is refused
  - US5-AS5: the artifact is re-downloaded at the window and a mismatch gives `FAILED` `CHECKSUM_MISMATCH`
  - a direct-archive entry is `PINNED` with `boundSiteId` = `source-url`

### Implementation for User Story 5

- [X] T080 [P] [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/DestinationPolicy.java`. It resolves every hop's host with `InetAddress.getAllByName` and refuses if any address is non-public (research.md R12) unless it matches `data-model.md PluginCatalogConfiguration.sourceUrlAllowList`. It also provides the allow-list parser used by `PluginCatalogConfiguration.doCheckSourceUrlAllowList`
- [X] T081 [P] [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/RequestPreview.java`:
  - `data-model.md RequestPreview.outcome`, `RequestPreview.fetchedAt`, `RequestPreview.pluginId`, `RequestPreview.version`, `RequestPreview.requiredCore`, `RequestPreview.dependencies`, `RequestPreview.sizeBytes`, `RequestPreview.sha256` and `RequestPreview.artifactUrl` (credential-free)
  - `RequestPreview.httpStatus` and `RequestPreview.contentType`
  - `RequestPreview.bodyHead`, which is never set for `REFUSED_DESTINATION`
  - `RequestPreview.message`
- [X] T082 [P] [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/ArtifactInspector.java`. It detects ZIP magic and a `META-INF/MANIFEST.MF` with `Short-Name`, reads the plugin attributes and computes size and SHA-256. It parses update-site JSON (plain or `updateCenter.post(...)`) for a plugin entry and its listed archive URL
- [X] T083 [US5] Implement `core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java` with `ProxyConfiguration.newHttpClientBuilder().followRedirects(NEVER)`:
  - a manual redirect loop of at most 5 hops, applying `DestinationPolicy` before every hop
  - one 20 s overall deadline and a counting stream that aborts at 5 MB
  - produces a `RequestPreview`: `RECOGNISED` via `ArtifactInspector`, following a metadata file's listed archive under the same policy; or `UNRECOGNISED`, `REFUSED_DESTINATION`, `TIMEOUT`, `TOO_LARGE` or `ERROR`. `bodyHead` is UTF-8-decoded with replacement characters
  - `download(url, targetFile)` for install time
  - depends on T080–T082
- [X] T084 [US5] Extend `core/src/main/java/jenkins/plugins/catalog/requests/PluginRequest.java` and `core/src/main/java/jenkins/plugins/catalog/requests/RequestsPage.java`. `doCreate` accepts `kind=SOURCE_URL` with `data-model.md PluginRequest.sourceUrl` (http/https only; userinfo refused at input), fetches synchronously into `data-model.md PluginRequest.preview` and fills `data-model.md PluginRequest.pluginId` from the preview. `REQUEST_FILED` audits the redacted `sourceUrl`
- [X] T085 [P] [US5] Implement `core/src/main/java/jenkins/plugins/catalog/sites/SourceUrlSite.java`, a transient `UpdateSite` with id `source-url` that is never registered in `UpdateCenter`. Its `connect()` goes through `SourceUrlFetcher`'s destination policy, and its `UpdateSite.Plugin` carries the approved `data-model.md RequestPreview.sha256`, so `UpdateCenter.verifyChecksums` rejects mismatches (FR-021)
- [X] T086 [US5] Extend `applyApprovedRequest` in `core/src/main/java/jenkins/plugins/catalog/CatalogService.java` for `SOURCE_URL` requests. The entry gets `data-model.md CatalogEntry.policy` = `PINNED` to the preview version, `data-model.md CatalogEntry.boundSiteId` = `source-url` and `data-model.md CatalogEntry.sourceUrl`. The queued action carries the SHA-256 of the preview at the approved revision in `data-model.md QueueAction.sha256`, and `data-model.md QueueAction.siteId` = `source-url`
- [X] T087 [US5] Add the source-URL install path to `core/src/main/java/jenkins/plugins/catalog/install/WindowRun.java`. It installs through `SourceUrlSite` (re-download + checksum verification). A mismatch maps to `FAILED` with `statusDetail` `CHECKSUM_MISMATCH: …`, and other download errors to `DOWNLOAD_FAILED: …`. `source-url` entries are never policy-updated
- [X] T088 [P] [US5] Add the "From a URL" tab to `core/src/main/resources/jenkins/plugins/catalog/requests/RequestsPage/new.jelly`, and a preview section (id, version, required core, dependencies, size, SHA-256, or status/content type/escaped `<pre>` body head/message) to `core/src/main/resources/jenkins/plugins/catalog/requests/PluginRequest/index.jelly`
- [X] T089 [US5] Add the URL-tab submit state to `src/main/js/pages/plugin-catalog/index.js`: a busy indicator in an `aria-live` region during the ≤ 20 s synchronous fetch, and form errors shown inline. Cover it in `src/main/js/pages/plugin-catalog/index.test.js`

**Checkpoint**: Vendor-URL requests work with SSRF protection and checksum pinning.

---

## Phase 8: User Story 6 - Two sign-offs with an exportable trail and safe edits (Priority: P2)

**Goal**: Requesters edit pending requests. Justification-only edits keep approvals, while material edits clear them. The full history can be exported as JSON and as printable HTML.

**Independent Test**: File a request and obtain one approval. Edit only the justification: the approval stays. Change the version: approvals are cleared and the history shows both edits. Export the history: every event is listed with actor and timestamp.

### Tests for User Story 6 ⚠️

- [X] T090 [P] [US6] Extend `core/src/test/java/jenkins/plugins/catalog/requests/PluginRequestApprovalTest.java`. A justification-only edit keeps approvals and `revision`. A change to plugin, version, site or source URL, or to the preview's `(pluginId, version, sha256)`, increments `revision`, clears approvals and records `APPROVALS_CLEARED` with `clearedApprovers`
- [X] T091 [P] [US6] Write `test/src/test/java/jenkins/plugins/catalog/RequestEditAndExportTest.java` covering:
  - US6-AS1/AS2: edit behaviour, reviewers shown as "needs re-review"
  - US6-AS3: edits to approved or rejected requests, and edits by non-requesters, are refused
  - an approval posted with a stale revision is refused (concurrent-edit edge case)
  - US6-AS4: `history.json` matches API §3 (`schemaVersion` 1, ordered events, `queueActions`, `Content-Disposition`), and the printable `history` page has no scripts; both are readable by `alice` and `audit`

### Implementation for User Story 6

- [X] T092 [US6] Implement `edit(user, changes)` in `core/src/main/java/jenkins/plugins/catalog/requests/PluginRequest.java` (FR-017, DM §4). It is allowed only for the requester while PENDING. A material change to `data-model.md PluginRequest.pluginId`, `PluginRequest.requestedVersion`, `PluginRequest.siteId`, `PluginRequest.sourceUrl` or the preview identity increments `data-model.md PluginRequest.revision`, clears `data-model.md PluginRequest.approvals` and records `needsReReview` user ids. It appends `REQUEST_EDITED` (`field`/`from`/`to`) and `APPROVALS_CLEARED` events, and audits `REQUEST_EDITED` (`fields`, `material`, `revision`) and `REQUEST_APPROVAL_CLEARED`
- [X] T093 [US6] Add `@POST doEdit` (Read + requester + PENDING; same body as create; routed through `RequestStore.update`) to `core/src/main/java/jenkins/plugins/catalog/requests/PluginRequest.java`. For `SOURCE_URL` requests (when US5 is present) it re-fetches the preview through `SourceUrlFetcher`. Also create the edit form `core/src/main/resources/jenkins/plugins/catalog/requests/PluginRequest/edit.jelly`, reusing the fields from `RequestsPage/new.jelly`
- [X] T094 [US6] Implement `core/src/main/java/jenkins/plugins/catalog/requests/HistoryExport.java`. It builds the API §3 document (`schemaVersion`, `controllerUrl`, `exportedAt`, `exportedBy`, `request`, events ordered by `at`, current `queueActions`) and serves `doHistoryJson` from `PluginRequest` at `history.json`, with `Content-Disposition: attachment; filename="plugin-request-{id}-history.json"`. It requires Read
- [X] T095 [P] [US6] Create `core/src/main/resources/jenkins/plugins/catalog/requests/PluginRequest/history.jelly` and `history.properties`, a printable HTML table of all events (time, actor, type, revision, details) and the linked queue actions. It has a print stylesheet and no scripts or interactive controls
- [X] T096 [P] [US6] Update `core/src/main/resources/jenkins/plugins/catalog/requests/PluginRequest/index.jelly`: show reviewers flagged "needs re-review", the current revision, an Edit link for the requester while PENDING, and Export (JSON) / Print history links

**Checkpoint**: Approvals are bound to revisions and the history can be exported.

---

## Phase 9: User Story 7 - Roll back a bad upgrade (Priority: P3)

**Goal**: A Steward rolls an entry back to the kept previous version, or to a site-listed non-warned version, either at the next window or immediately. The entry is then pinned.

**Independent Test**: Upgrade a plugin through a window and click **Roll back now**. After the safe restart the previous version is active, the entry is *Pinned* to it, and the next window does not re-upgrade it.

### Tests for User Story 7 ⚠️

- [X] T097 [P] [US7] Write `test/src/test/java/jenkins/plugins/catalog/RollbackTest.java` covering:
  - US7-AS1: a queued rollback runs at the window; Roll back now runs immediately and schedules a safe restart; Roll back now during a running window returns 409
  - US7-AS2: the entry becomes `PINNED` with `previousPolicy` saved, the next window does not re-upgrade, and the admin can `restorePolicy`
  - US7-AS3: with no kept version, `rollbackOptions` lists site versions with warned versions flagged, and a POST of a warned version is refused
  - a warned kept version is refused
  - a downgrade conflict is skipped

### Implementation for User Story 7

- [X] T098 [US7] Add `doRollbackOptions` (INSTALL; JSON `{keptVersion, keptVersionWarned, siteVersions:[{version, warned, advisoryUrl, requiredCore}]}` per HTTP, using `PluginWrapper.getBackupVersion()`, `CatalogVersionIndex` and `SecurityWarningGate`) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`. Also add `@POST doRollback(version?, now)`, which refuses warned or unlisted versions, enqueues ROLLBACK with `data-model.md QueueAction.requestedVersion` and `QueueAction.immediate`, and for `now=true` calls `MaintenanceWindowTrigger.submitNow` (409 if a window is running)
- [X] T099 [US7] Add the rollback path to `core/src/main/java/jenkins/plugins/catalog/install/WindowRun.java`:
  - uses `uc.new PluginDowngradeJob(...)` when the target is the kept `.bak` version, and otherwise an `InstallationJob` for the chosen version
  - applies the warning gate and downgrade-conflict check
  - an immediate run processes only the immediate action(s), then safe-restarts
  - on success, sets `data-model.md CatalogEntry.previousPolicy` to the old policy and `data-model.md CatalogEntry.policy` = `PINNED` with `data-model.md CatalogEntry.pinnedVersion` = restored version, auditing `POLICY_CHANGED` with `reason=rollback`
- [X] T100 [US7] Add `@POST doRestorePolicy` (ADMINISTER) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`. It restores `data-model.md CatalogEntry.previousPolicy`, clears `pinnedVersion` when the restored policy is not `PINNED`, and audits `POLICY_CHANGED` with `reason=restore`
- [X] T101 [P] [US7] Add a Roll back `l:dialog` to `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly`. It offers the kept version or a select of site versions (warned versions disabled, with an advisory link), plus "Roll back" and "Roll back now" buttons for INSTALL holders, and a "Restore previous policy" button for ADMINISTER
- [X] T102 [US7] Load `rollbackOptions` into the dialog and handle submission in `src/main/js/pages/plugin-catalog/index.js`, with a Vitest case in `src/main/js/pages/plugin-catalog/index.test.js` checking that warned options cannot be selected

**Checkpoint**: Rollback works and pins the entry.

---

## Phase 10: User Story 8 - Follow the install queue and audit everything (Priority: P3)

**Goal**: Overall/Read users see the full queue and history in the UI and API with identical, credential-free fields. SystemRead users see everything read-only. Every event is audited, and completed actions are purged after 400 days.

**Independent Test**: After a window, the queue UI and its JSON API show the same fields with no credentials. Audit lines exist for each event type, and completed actions older than 400 days are purged.

### Tests for User Story 8 ⚠️

- [X] T103 [P] [US8] Write `test/src/test/java/jenkins/plugins/catalog/CatalogQueueApiTest.java` covering:
  - US8-AS1: for `alice`, every FR-028 field shown on `/pluginCatalog/queue/` and in the history page equals the corresponding `api/json` field, `downloadLocation` has no userinfo or token parameter, and `history/api/json?start=&limit=` paging caps at 1000
  - US8-AS3: `CatalogHousekeeping` removes completed actions with `finishedAt` older than 400 days and keeps newer and active ones
- [X] T104 [P] [US8] Write `test/src/test/java/jenkins/plugins/catalog/CatalogPermissionsTest.java`. It walks the whole FR-034 matrix of HTTP endpoints for `alice`, `bob`, `admin` and `audit`. US8-AS2: `audit` can read entries, requests, sites, queue and history, and every mutating control is absent and every POST refused. It also checks GET on mutating URLs returns 405, and that the catalog-disabled behaviour is 404 for non-admins and 409 for mutations

### Implementation for User Story 8

- [X] T105 [US8] Complete `core/src/main/resources/jenkins/plugins/catalog/install/InstallQueue/index.jelly` with every FR-028 column: plugin, type, resolved version, site, credential-free download location, SHA-256, queued by, origin request link, status with reason and advisory link, and timestamps. Cancel buttons follow HTTP "Queue and history" permissions
- [X] T106 [US8] Add a nested `@ExportedBean` `HistoryPage` to `core/src/main/java/jenkins/plugins/catalog/install/InstallQueue.java`, exposed via `getHistory()`. It serves completed actions newest first, 100 per page in the UI, and `api/json?start=&limit=` with limit ≤ 1000 (API §1). Point the root "History" tab at it from `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly`
- [X] T107 [P] [US8] Create `core/src/main/resources/jenkins/plugins/catalog/install/InstallQueue/HistoryPage/index.jelly` and `index.properties`, a paged table of completed actions with the same columns as the queue page
- [X] T108 [P] [US8] Implement `core/src/main/java/jenkins/plugins/catalog/install/CatalogHousekeeping.java` (`@Extension AsyncPeriodicWork`, daily, period overridable through `SystemProperties` for tests). It purges completed `QueueAction`s whose `data-model.md QueueAction.finishedAt` is more than 400 days old (FR-030) and never purges requests
- [X] T109 [US8] Do a SystemRead pass across `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, `EntriesPage.java`, `requests/RequestsPage.java`, `sites/SitesPage.java` and `install/InstallQueue.java` and their Jelly views. Read access is granted to `Jenkins.READ` or `Jenkins.SYSTEM_READ` holders. Every mutating control is wrapped in `l:hasPermission` for its HTTP permission, and every `do*` mutation re-checks permission before side effects (FR-034, plan gate G3)

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, persistence, coverage and static checks across all stories (plan.md implementation order step 8)

- [X] T110 [P] Write `test/src/test/java/jenkins/plugins/catalog/CatalogPersistenceTest.java` with `JenkinsSessionExtension`. Settings, entries, requests (with events), the queue and private sites survive a restart. `<token>` in `hudson.model.UpdateCenter.xml` holds only the encrypted value (PERSIST "Invariants"). Disabling changes only `<enabled>`
- [X] T111 [P] Write `test/src/test/java/jenkins/plugins/catalog/AuditCoverageTest.java`. Driving every story flow produces at least one audit line for every FR-031 / AUDIT "Event catalogue" event, each with actor and timestamp (SC-008), and no line contains the canary token
- [X] T112 Extend `test/src/test/java/jenkins/plugins/catalog/TokenLeakTest.java` to sweep the pages and endpoints added by US5–US8: request pages, `history`, `history.json`, queue history API, `rollbackOptions` and `testConnection` responses (SC-007)
- [X] T113 [P] Write `test/src/test/java/jenkins/plugins/catalog/CatalogScaleTest.java`. `/pluginCatalog/entries/` and `/pluginCatalog/requests/` render in under 1 s with 500 entries and 5,000 requests (plan.md Performance Goals). A window with 40 queued actions against the local fixture completes and initiates the safe restart well within the SC-005 budget
- [X] T114 [P] Do an accessibility review of all Jelly views under `core/src/main/resources/jenkins/plugins/catalog/`: labelled controls, `aria-live` status regions, `<th scope>`, keyboard-reachable dialogs and escape-by-default headers (FR-036, WCAG 2.1 AA). Fix any findings in place
- [X] T115 [P] Do a localisation pass. Every user-visible string in `core/src/main/java/jenkins/plugins/catalog/**` comes from `core/src/main/resources/jenkins/plugins/catalog/Messages.properties`, and every string in a view comes from its `*.properties` (plan.md gate G5)
- [X] T116 Run `mvn -pl core verify -DskipTests` (Spotless, SpotBugs Max/Medium, checkstyle, access-modifier checker) and `yarn lint`, then fix findings in `core/src/main/java/jenkins/plugins/catalog/**`, `core/src/main/java/hudson/model/UpdateSite.java`, `core/src/main/java/hudson/model/UpdateCenter.java` and `src/main/js/pages/plugin-catalog/`
- [X] T117 Run the full automated validation in `specs/001-plugin-catalog-requests/quickstart.md` §2 (core unit tests, test-module integration tests, `yarn test`). Then walk through the manual end-to-end scenario in §3 against `mvn -pl war hpi:run`, and record any deviations as follow-up tasks in `specs/001-plugin-catalog-requests/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phases 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on every story in scope.

### User Story Dependencies

- **US3 (P1)**: Needs only Foundational. Supplies the admin UI that the manual flows of the other stories use. Their automated tests can enable the catalog through `CatalogTestSupport` instead.
- **US1 (P1, MVP)**: Needs only Foundational. Its tests enable the catalog programmatically. It shares `CatalogService.java` with US3, so the two can be developed in parallel but must merge carefully.
- **US2 (P1)**: Needs Foundational. Its views extend the US3 entry pages (T039/T040), so do T063 after them.
- **US4 (P2)**: Needs Foundational. The rebind-through-request scenario (US4-AS4) needs US1's request flow.
- **US5 (P2)**: Needs US1 (request model, `RequestsPage`, `applyApprovedRequest`).
- **US6 (P2)**: Needs US1. Re-fetching the preview on edit uses US5 when it is present.
- **US7 (P3)**: Needs Foundational, plus US3's entry views (T040) for the dialog. Its rollback scenarios are easiest to set up after US2's Install/Upgrade.
- **US8 (P3)**: Needs Foundational and the queue view from US1 (T057). The SystemRead pass (T109) must come after every story's pages exist.

### Within Each User Story

- Write the tests first and confirm they fail.
- Models before stores, stores before services, services before Stapler endpoints, endpoints before views and JS.
- Tasks that edit the same file (`CatalogService.java`, `WindowRun.java`, `PluginRequest.java`, `CatalogEntry.java`, `index.js`) are sequential and carry no [P].

### Parallel Opportunities

- Setup: T003–T007 run in parallel.
- Foundational: T008–T012 (unit tests) run in parallel. Of the implementation tasks, T014, T015, T017, T022, T025 and T026 can run in parallel. T027 needs T014, T025 and T026. T029 needs T022–T028.
- After Foundational, US3, US1 and US4 can be staffed in parallel. US5 and US6 can start once US1's T049–T052 are done.
- Within stories, tasks marked [P] touch different files.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "T042 PluginRequestApprovalTest in core/src/test/java/jenkins/plugins/catalog/requests/PluginRequestApprovalTest.java"
Task: "T043 PluginRequestFlowTest in test/src/test/java/jenkins/plugins/catalog/PluginRequestFlowTest.java"
Task: "T044 MaintenanceWindowTest (US1 part) in test/src/test/java/jenkins/plugins/catalog/MaintenanceWindowTest.java"
Task: "T045 Vitest in src/main/js/pages/plugin-catalog/index.test.js"

# Launch the independent request models together:
Task: "T046 Approval/Rejection in core/src/main/java/jenkins/plugins/catalog/requests/"
Task: "T047 RequestEvent in core/src/main/java/jenkins/plugins/catalog/requests/RequestEvent.java"
Task: "T048 ResolutionSnapshot in core/src/main/java/jenkins/plugins/catalog/requests/ResolutionSnapshot.java"

# Once the endpoints exist, build the views together:
Task: "T054 RequestsPage views"
Task: "T055 PluginRequest/index.jelly"
Task: "T057 InstallQueue/index.jelly"
```

## Parallel Example: User Story 4

```bash
Task: "T064 PinnedCertificateSignatureValidatorTest"
Task: "T065 RedactionTest (private site)"
Task: "T066 PrivateUpdateSiteTest"
Task: "T067 TokenLeakTest"
Task: "T068 PinnedCertificateSignatureValidator"
# then T069 → T070 → T071/T072 → T073, with T074/T075 in parallel
```

## Parallel Example: User Story 5

```bash
Task: "T077 DestinationPolicyTest"
Task: "T078 ArtifactInspectorTest"
Task: "T079 SourceUrlRequestTest"
Task: "T080 DestinationPolicy"
Task: "T081 RequestPreview"
Task: "T082 ArtifactInspector"
Task: "T085 SourceUrlSite"
# then T083 → T084 → T086 → T087
```

---

## Implementation Strategy

### MVP First (US3 + US1)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational. This is critical, because it blocks all stories.
3. Complete Phase 3 (US3), so an administrator can enable and curate the catalog from the UI.
4. Complete Phase 4 (US1): request → two approvals → window → installed.
5. **STOP and VALIDATE**: run `CatalogEnablementTest`, `PluginRequestFlowTest` and `MaintenanceWindowTest` (US1 part), plus quickstart.md §3 steps 1–6.
6. Demo. This delivers G1/G2: plugins reach a shared controller without an Overall/Administer holder.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US3 + US1 → MVP
3. US2 → Steward workflow and automatic patching (G3, G4)
4. US4 → private sites (G5)
5. US5 → vendor URLs with preview
6. US6 → edit integrity and export (Brightline)
7. US7 → rollback
8. US8 → full queue/history UI, API parity, housekeeping, SystemRead pass
9. Polish → token sweep, persistence, audit coverage, scale, a11y, static checks

Each increment is independently testable and leaves earlier stories working.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Then:
   - Developer A: US3 → US2 → US7
   - Developer B: US1 → US6 → US5
   - Developer C: US4 → US8
3. Coordinate edits to shared files: `CatalogService.java`, `WindowRun.java`, `PluginRequest.java`, `CatalogEntry.java` and `src/main/js/pages/plugin-catalog/index.js`.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- [Story] labels map each task to a spec user story for traceability.
- `data-model.md` is the canonical source for field constraints. Tasks cite `Entity.field` instead of restating them.
- research.md R8 resolves the US4-AS4 vs FR-002 inconsistency in favour of FR-002. `/speckit-analyze` should flag the spec text.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.

---

## Implementation Notes

Decisions taken during `/speckit-implement`. Nobody was available for questions, so each choice below was made by the implementer and is recorded here.

### Deviations from task text

- **T045, T089, T102 (JS test path)**: the Vitest file is `src/test/js/pages/plugin-catalog/index.test.js`, not `src/main/js/...`. It follows the repository's Vitest convention, which keeps tests out of the webpack source tree.
- **T039, T101 (dialogs)**: the add-entry and roll-back dialogs are native `<dialog>` elements driven by `src/main/js/pages/plugin-catalog/index.js`, not `l:dialog`. Their content is server-rendered and has to be readable without JavaScript. Native `<dialog>` is keyboard-reachable and closes on Escape.
- **Request forms**: the create and edit request forms submit with `fetch` so that the synchronous source-URL fetch (≤ 20 s) can show a busy indicator in an `aria-live` region. Without JavaScript, the forms still post normally.
- **Site reordering**: administrators reorder all sites with a comma-separated order on `/pluginCatalog/sites/reorder`. Owners use the up and down buttons on `/pluginCatalog/sites/{id}/move`.
- **Requests list**: `/pluginCatalog/requests/` is paged at 100 rows (`RequestsPage.PAGE_SIZE`, `?start=`) so that it renders in under 1 s with 5,000 requests (T113).
- **Mutating endpoints**: they use `@RequirePOST`, not Stapler's `@POST`, so that a GET returns 405 as `contracts/http-endpoints.md` requires (`@POST` gives 404).

### Technical decisions

- **Reason codes**: two codes were added to the reason-code list. `VERSION_NOT_LISTED` is used when a requested or pinned version is not published by the bound site. `NO_VERSION` is used when nothing satisfies the policy or no kept version exists.
- **Effective installed version**: it is read from the plugin archive on disk, falling back to the loaded plugin. Upgrades and rollbacks inside a window, and before the restart, therefore see the version that will be active after the restart.
- **Restart hook**: `WindowRun.setRestarter` is the test seam for the safe restart. Production code uses `Jenkins.safeRestart`.
- **Source-URL installs**: they are installed through a transient `SourceUrlSite` whose URL is a `file:` URI of the downloaded archive. Its `connect`/`preValidate` only allow that work directory, and its connection-check URL is `null`. As a result, Jenkins' own update-center code never contacts the source URL outside `DestinationPolicy`.
- **Rollback**: the kept version comes from `PluginWrapper.getBackupFile()` (`$JENKINS_HOME/plugins/<id>.bak`). `rollbackOptions` excludes the effective installed version.
- **XStream allow-list**: `java.time.Instant` was added to `jenkins/security/whitelisted-classes.txt` so that catalog timestamps persist through the built-in XStream converter.
- **JSON responses**: endpoints that return JSON use `CatalogService.json(...)`, which writes bare JSON with `nosniff`. `HttpResponses.okJSON` wraps its payload in `{status, data}`, which does not match the contracts.
- **Connection check**: Jenkins' `?uctest` connection check to a private site's URL is sent without the access token. This is acceptable because it only checks reachability and never sends the token.
- **SpotBugs**: findings were fixed with null guards, and with a label-by-label host-name check in place of a backtracking regex. Path-traversal and SSRF findings on fixed `JENKINS_HOME` paths, integer ids and the validated `SourceUrlSite` are suppressed with written justifications.

### Validation (T116, T117)

- `mvn -pl core verify -DskipTests` passes: Spotless, SpotBugs, checkstyle and the access-modifier checker.
- ESLint, Prettier and Stylelint are clean on the new JS and SCSS. They were run with `npx` because `yarn` is not installed in the implementation environment.
- **Automated tests**: core unit tests (`core/src/test/java/jenkins/plugins/catalog/**`), test-module integration tests (`test/src/test/java/jenkins/plugins/catalog/*Test`) and Vitest (`src/test/js/pages/plugin-catalog/`) all pass.
- **Manual walkthrough**: the quickstart §3 walkthrough against `mvn -pl war hpi:run` was not done interactively; there is no browser in the implementation environment. Its steps are covered by the integration tests:
  - `PluginRequestFlowTest`, `MaintenanceWindowTest`, `PrivateUpdateSiteTest`, `SourceUrlRequestTest`, `RollbackTest`.
  - **Follow-up**: run the §3 walkthrough by hand before release.
