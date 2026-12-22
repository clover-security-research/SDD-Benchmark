---

description: "Task list for the Plugin Catalog & Self-Service Plugin Requests feature"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but plan.md gate **G5** ("Tests accompany every change") and quickstart.md §5 ("V1–V17 demonstrated by automated tests") make tests part of done. *Decision made without stakeholder input*: each story phase lists its tests first, and they should fail before the implementation is written.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own. Phases are in spec priority order (P1: US1, US2, US7 → P2: US3, US4, US5 → P3: US6). *Decision*: US7 (P1) comes after US1/US2 because the minimal on/off switch, permission and **Apply now** that US1's independent test needs are in Phase 2 (Foundational). US7 adds seeding, curation, scheduling and the read-only views.

**Field constraints**: `data-model.md` is the canonical source for field rules. Tasks cite fields as `data-model.md` `Entity.field` and do not repeat the rules.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Include exact file paths in descriptions

## Path Conventions

Multi-module Maven monolith (plan.md "Project Structure"):

- Production Java: `core/src/main/java/jenkins/plugins/catalog/`
- Jelly views / i18n: `core/src/main/resources/jenkins/plugins/catalog/`
- Unit tests (JUnit 5): `core/src/test/java/jenkins/plugins/catalog/`
- Functional tests (JUnit 5 + jenkins-test-harness `@WithJenkins`): `test/src/test/java/jenkins/plugins/catalog/`
- Test fixtures: `test/src/test/resources/jenkins/plugins/catalog/`
- Front end: `src/main/js/pages/plugin-catalog/`, `src/main/scss/pages/_plugin-catalog.scss`, Vitest in `src/test/js/`

Rules for all tasks (from plan.md and contracts): every class except the public API listed in `contracts/java-api.md` is `@Restricted(NoExternalUse.class)`. New public members carry `@since TODO`. Every `do*` mutator is `@POST`/`@RequirePOST`, checks permission when called, and returns 403 "Plugin catalog is disabled" when the catalog is off. Every URL or free text that is logged, audited, stored on a queue action or rendered goes through `TokenRedactor`. User-visible strings go in `Messages.properties` or the Jelly `.properties` files. No inline JavaScript.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package layout, i18n bundle, front-end entry and test scaffolding

- [X] T001 Create package `jenkins.plugins.catalog` with `core/src/main/java/jenkins/plugins/catalog/package-info.java` (Javadoc summarising the feature and pointing to `PluginCatalog`) and create empty directories `core/src/main/resources/jenkins/plugins/catalog/`, `core/src/test/java/jenkins/plugins/catalog/`, `test/src/test/java/jenkins/plugins/catalog/`, `test/src/test/resources/jenkins/plugins/catalog/`
- [X] T002 [P] Create the i18n bundle `core/src/main/resources/jenkins/plugins/catalog/Messages.properties` with keys for: permission group title "Plugins"; the Plugins/Install description (FR-002: holders can cause reviewed plugin code to be installed on the controller); a localized label for every `ActionStatus`, `RequestStatus`, `VersionPolicy`, `WindowRun` outcome; and the error messages "Plugin catalog is disabled", self-approval refused, already approved, "This request changed since you loaded it; please re-review", rejection comment required, destination not allowed, preview rate limited, preview timeout, preview size limit
- [X] T003 [P] Add entry `"pages/plugin-catalog": [path.join(__dirname, "src/main/js/pages/plugin-catalog")]` to `webpack.config.js` and create `src/main/js/pages/plugin-catalog/index.js` that imports page modules (added later) and initialises them on `DOMContentLoaded`
- [X] T004 [P] Create `src/main/scss/pages/_plugin-catalog.scss` (table, status badge, preview `<pre>` styles reusing Plugin Manager variables) and import it from `src/main/scss/pages/_index.scss`
- [X] T005 [P] Create functional-test helper `test/src/test/java/jenkins/plugins/catalog/CatalogTestSupport.java`. It must: generate a signing key and certificate (and a CA-issued variant) with Bouncy Castle; sign `update-center.json` and `plugin-versions.json` in the Jenkins JSON-signature format; serve them and `.hpi` files from the harness Jetty with a request recorder (so tests can check which query parameters each host received); build minimal `.hpi` fixtures with a given `Short-Name`, version, `Jenkins-Version` and dependencies; configure `MockAuthorizationStrategy` users `admin`, `steward1`, `steward2`, `ola`, `auditor` as in quickstart.md §3; and stub restart the same way existing `UpdateCenter` tests do
- [X] T006 [P] Add fixture templates in `test/src/test/resources/jenkins/plugins/catalog/`: `update-center.template.json`, `plugin-versions.template.json`, `login-page.html` (HTML with `<script>` for escaping tests), `jsonp-wrapper.txt`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, persistence, audit, permission, configuration switch, resolution and the maintenance-window engine that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Model and persistence

- [X] T007 [P] Create public enum `VersionPolicy` (`PINNED`, `LATEST_PATCH`, `LATEST`, localized display names) in `core/src/main/java/jenkins/plugins/catalog/VersionPolicy.java` for `data-model.md` `CatalogEntry.policy`. The *Latest patch* version arithmetic is added in US5
- [X] T008 [P] Implement `TokenRedactor` in `core/src/main/java/jenkins/plugins/catalog/TokenRedactor.java`. It replaces the value of any token parameter name (default `token`, plus every registered private site's `tokenParameter`, registered via a static hook used in US3) with `****` in URLs and in free text, and handles URL-encoded and repeated parameters. Per research R5
- [X] T009 [P] Create the immutable value type `BoundSource` with variants `UpdateCenterSite`, `PrivateSite` and `SourceUrl` in `core/src/main/java/jenkins/plugins/catalog/BoundSource.java`. Implements `data-model.md` §2a `BoundSource.siteId`, `BoundSource.url`, `BoundSource.artifactUrl`, `BoundSource.sha256`, `BoundSource.version`. Include XStream aliases and a `getDisplayName()` that redacts URLs with `TokenRedactor`
- [X] T010 [P] Create `RollbackHold` in `core/src/main/java/jenkins/plugins/catalog/RollbackHold.java` implementing `data-model.md` `RollbackHold.version`, `RollbackHold.setBy`, `RollbackHold.setAt`, `RollbackHold.queueActionId`
- [X] T011 Create public data-bound `CatalogEntry` (with nested enum `EntryFlag`) in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`. Implements `data-model.md` `CatalogEntry.pluginId`, `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.source`, `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.originRequest`, `CatalogEntry.hold`, `CatalogEntry.flags`. Add `validate(boolean callerIsAdmin)` that enforces those field rules and returns a `FormValidation`. Use `@DataBoundConstructor`/`@DataBoundSetter` for CasC (R22). Depends on T007, T009, T010
- [X] T012 [P] Create `QueueAction` with nested enums `ActionType` and `ActionStatus` in `core/src/main/java/jenkins/plugins/catalog/QueueAction.java`. Implements `data-model.md` `QueueAction.id`, `QueueAction.pluginId`, `QueueAction.type`, `QueueAction.requestedVersion`, `QueueAction.resolvedVersion`, `QueueAction.siteId`, `QueueAction.sourceUrl`, `QueueAction.downloadLocation`, `QueueAction.sha256`, `QueueAction.dependencies`, `QueueAction.queuedBy`, `QueueAction.queuedAt`, `QueueAction.originRequest`, `QueueAction.windowRunId`, `QueueAction.status`, `QueueAction.reason`, `QueueAction.advisoryUrl`, `QueueAction.startedAt`, `QueueAction.finishedAt`. Make it an `@ExportedBean` whose `@Exported` names match `contracts/queue-api.schema.json` `$defs.action`, plus `statusText` from Messages. Add `isTerminal()`
- [X] T013 [P] Create `WindowRun` with nested enums `Trigger` and `Outcome` in `core/src/main/java/jenkins/plugins/catalog/WindowRun.java`. Implements `data-model.md` `WindowRun.id`, `WindowRun.trigger`, `WindowRun.triggeredBy`, `WindowRun.startedAt`, `WindowRun.finishedAt`, `WindowRun.actionIds`, `WindowRun.outcome`, `WindowRun.siteRefresh` (`siteRefresh` values redacted)
- [X] T014 [P] Create enum `AuditEventType` in `core/src/main/java/jenkins/plugins/catalog/AuditEventType.java` and value class `AuditEvent` in `core/src/main/java/jenkins/plugins/catalog/AuditEvent.java`. Implements `data-model.md` `AuditEvent.time`, `AuditEvent.type`, `AuditEvent.user`, `AuditEvent.object`, `AuditEvent.summary`. The `summary` builder takes only `String` values and runs each through `TokenRedactor`. It has no overload that accepts `Secret`
- [X] T015 Implement `CatalogAuditLog.record(AuditEvent)` in `core/src/main/java/jenkins/plugins/catalog/CatalogAuditLog.java`. It appends one JSON object per line to `$JENKINS_HOME/logs/plugin-catalog/audit.log` through a `java.util.logging.FileHandler` that rotates 10 × 10 MB, and also logs each event at INFO on logger `jenkins.plugins.catalog.audit` (research R19, `contracts/java-api.md` "Events and logging contract"). Depends on T014, T008
- [X] T016 [P] Implement `CatalogEntryStore` in `core/src/main/java/jenkins/plugins/catalog/CatalogEntryStore.java`: an `XmlFile` at `$JENKINS_HOME/plugin-catalog/entries.xml` using `Jenkins.XSTREAM2`, with one lock and `get/list(page)/add/update/remove`. It enforces uniqueness of `data-model.md` `CatalogEntry.pluginId` and pages lists at 100 rows
- [X] T017 [P] Implement `QueueStore` in `core/src/main/java/jenkins/plugins/catalog/QueueStore.java`: an `XmlFile` at `$JENKINS_HOME/plugin-catalog/queue.xml`. It enforces the `data-model.md` §5 duplicate guard on `QueueAction.pluginId` and the `QueueAction.status` state diagram (illegal transitions throw). Add `enqueue`, `nextQueued`, `update`, `listAll(page)`, `cancelNonTerminal(pluginId)`
- [X] T018 [P] Implement `WindowRunStore` in `core/src/main/java/jenkins/plugins/catalog/WindowRunStore.java`: an `XmlFile` at `$JENKINS_HOME/plugin-catalog/windows.xml` that enforces the `data-model.md` §6 invariant on `WindowRun.finishedAt` (at most one open run)

### Permission, configuration, navigation

- [X] T019 Implement public `PluginCatalogConfiguration` (`GlobalConfiguration`, `GlobalConfigurationCategory.Security`, configurable by Administer only) in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java` with `core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/config.jelly` and `help-enabled.html`, `help-schedule.html`, `help-timeZone.html`, `help-destinationAllowList.html`, `help-allowHttpSites.html`. Implements `data-model.md` `PluginCatalogConfiguration.enabled`, `PluginCatalogConfiguration.seeded`, `PluginCatalogConfiguration.schedule`, `PluginCatalogConfiguration.timeZone`, `PluginCatalogConfiguration.destinationAllowList`, `PluginCatalogConfiguration.allowHttpSites`. Add `doCheckSchedule` (validates schedule + timeZone and shows the next run, as in `contracts/http-routes.md` Settings) and `doCheckDestinationAllowList`. On save, audit `CATALOG_ENABLED`/`CATALOG_DISABLED`/`SETTINGS_CHANGED` with before/after values, and call `PluginCatalog#onEnabledChanged(boolean)` (seeding is filled in by US7)
- [X] T020 Implement public `PluginCatalog` (`RootAction`, `@Extension`, url name `plugin-catalog`) in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. Add `PERMISSIONS` (`PermissionGroup` "Plugins") and `INSTALL` (`Permission` id `jenkins.plugins.catalog.PluginCatalog.Install`, implied by `Jenkins.ADMINISTER`, scope `JENKINS`, description from Messages); `get()`; `isEnabled()`; and a side-panel icon `symbol-plugins` shown to Overall/Read only when enabled. Add helpers `checkEnabled()` (403 "Plugin catalog is disabled"), `checkAdmin()`, `checkSteward()`, and Stapler getters for `entry/{pluginId}`, `requests`, `sites`, `queue`, `windows`, `settings` (returning the stores/views added by later tasks). Follow `contracts/java-api.md` "Public API" and research R2/R18. Depends on T016, T017, T018
- [X] T021 [P] Implement `PluginCatalogLink` (`ManagementLink`, category `CONFIGURATION`, required permission `Jenkins.SYSTEM_READ`, url `../plugin-catalog/`) in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogLink.java`
- [X] T022 [P] Create the shared layout `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sidepanel.jelly` (tabs: Catalog, Requests, Sites, Queue, Windows, Settings; each tab shown only with its read permission from `contracts/http-routes.md`). Load the `pages/plugin-catalog` bundle with `<script src>` (no inline JS). Add `sidepanel.properties`

### Install engine (used by US1, US3, US4, US5, US6)

- [X] T023 Do an extract-only refactor of `core/src/main/java/hudson/model/UpdateCenter.java`. Expose the existing download+checksum verification (`UpdateCenterConfiguration#download` + `verifyChecksums`) as `@Restricted(NoExternalUse.class) File downloadAndVerify(UpdateSite site, UpdateSite.Entry entry, URL src, File dest)`, and the `.jpi`/`.bak` replace logic of `InstallationJob#replace` as `@Restricted(NoExternalUse.class) void replacePluginFile(File staged, String shortName)`. Existing `InstallationJob`/`DownloadJob` must call the extracted code, with no behaviour change (contracts/java-api.md "Minimal changes")
- [X] T024 [P] Create interface `SiteIndex` and its `UpdateCenterSiteIndex` implementation in `core/src/main/java/jenkins/plugins/catalog/SiteIndex.java`. It builds the version candidates `{version, url, sha256, requiredCore, dependencies}` from the signed metadata of a site in `UpdateCenter.getSites()` plus the sibling `plugin-versions.json` (accepted only over `https` from the same origin as the signed metadata). It caches per site, refreshes with the metadata, and compares versions with `hudson.util.VersionNumber` (research R6)
- [X] T025 [P] Implement `SecurityWarningIndex` in `core/src/main/java/jenkins/plugins/catalog/SecurityWarningIndex.java`: `isBlocked(pluginId, version)` and `advisoryUrl(...)` over the union of `UpdateSite.Warning` (type `PLUGIN`, `isRelevantToVersion`) from all `UpdateCenter` sites. It ignores `UpdateSiteWarningsConfiguration` hiding, and exposes a registration hook for extra sites (US3) and `isStale()` (default-site data older than 48 h) for fail-closed behaviour (research R8)
- [X] T026 Implement `CatalogResolver` in `core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java` as pure logic over `SiteIndex` + `SecurityWarningIndex` + the running core version. It resolves one `QueueAction` to an install plan using only the entry's `data-model.md` `CatalogEntry.source`, choosing `QueueAction.requestedVersion` or `CatalogEntry.pinnedVersion` or the newest candidate (US5 adds the policy arithmetic). It filters out versions whose required core is newer than the running core and versions with active warnings. It plans required dependencies per FR-014 / research R9 (dependency's own entry and bound site, else `default`, else the dependent's site; optional dependencies only when installed and too old). Cycles or unresolvable dependencies fail the whole action, naming the dependency. Results are a plan or a terminal `QueueAction.status` + `QueueAction.reason` + `QueueAction.advisoryUrl`. Depends on T011, T012, T024, T025
- [X] T027 Implement `StagedInstaller` in `core/src/main/java/jenkins/plugins/catalog/StagedInstaller.java` (research R10). **Stage** downloads every artifact of a plan into `$JENKINS_HOME/plugin-catalog/staging/<actionId>/` via `UpdateCenter#downloadAndVerify` and logs `Downloading <plugin> <version> from <location>` at INFO with the location redacted (FR-041). **Commit**, only when every artifact verified, uses `UpdateCenter#replacePluginFile`. Any failure deletes staging and installs nothing (`FAILED` "checksum mismatch"/"download failed"). It records `data-model.md` `QueueAction.downloadLocation` (redacted), `QueueAction.sha256`, `QueueAction.dependencies`, and creates a *Pinned* `CatalogEntry` for each installed dependency that had none (`addedBy` = parent's `queuedBy`, `originRequest` = parent's). Depends on T023, T026
- [X] T028 Implement `MaintenanceWindowRunner` in `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java` (research R11/R12), using `data-model.md` `WindowRun.trigger`, `WindowRun.triggeredBy`, `WindowRun.outcome`, `WindowRun.siteRefresh`, `WindowRun.actionIds`. It runs on a single-thread executor as `ACL.SYSTEM2` behind an `AtomicReference<WindowRun>` guard (`SKIPPED_ALREADY_RUNNING`). It waits up to 10 min for non-terminal `UpdateCenter` jobs, then records `SKIPPED_PLUGIN_MANAGER_BUSY`; when disabled it records `CATALOG_DISABLED`. It refreshes metadata of the sites relevant to queued actions and marks actions whose site failed as `SKIPPED_SITE_UNAVAILABLE`. Each `QUEUED` action goes through `CatalogResolver` + `StagedInstaller`, isolating failures per action (FR-034); actions whose entry was removed are refused. If anything committed, actions move to `AWAITING_RESTART` and it calls `Jenkins.get().safeRestart(...)` (on `RestartNotSupportedException` it records `AWAITING_RESTART` with an admin message); otherwise there is no restart. It audits `WINDOW_STARTED`, `WINDOW_FINISHED` and `ACTION_RESULT`, and exposes `start(Trigger, String user)` and listener hooks `onActionFinished(QueueAction)`. Depends on T027, T018, T015
- [X] T029 Add `doApplyNow` (POST, Administer, `checkEnabled`) to `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`. It starts an `APPLY_NOW` window through `MaintenanceWindowRunner`. If a window is running it returns a message and does not start a second one (FR-031, FR-034)
- [X] T030 Implement `CatalogStartupReconciler` (`@Initializer(after = InitMilestone.PLUGINS_STARTED)`) in `core/src/main/java/jenkins/plugins/catalog/CatalogStartupReconciler.java`. It moves `AWAITING_RESTART` actions to `INSTALLED` when the active `PluginWrapper` version equals `data-model.md` `QueueAction.resolvedVersion`, else to `FAILED` "not active after restart", sets `QueueAction.finishedAt`, closes the open `WindowRun`, and calls the runner's `onActionFinished` hooks

### Foundational tests

- [X] T031 [P] Unit test `core/src/test/java/jenkins/plugins/catalog/TokenRedactorTest.java`: custom parameter names, encoded values, repeated parameters, free text containing URLs, no false positives on parameter names that merely start with the token name
- [X] T032 [P] Unit test `core/src/test/java/jenkins/plugins/catalog/CatalogResolverTest.java` with a fake `SiteIndex`/`SecurityWarningIndex`: bound-site-only resolution, dependency routing (own entry → default → dependent's site), cycle and unresolvable dependency, core filter, warning filter
- [X] T033 [P] Functional test `test/src/test/java/jenkins/plugins/catalog/CatalogAuditLogTest.java`: JSON Lines format, logger output via `LogRecorder`, redaction of token-bearing URLs
- [X] T034 [P] Functional test `test/src/test/java/jenkins/plugins/catalog/StagedInstallerTest.java`: a checksum mismatch on a dependency leaves `plugins/` unchanged and the action `FAILED` "checksum mismatch" while another action in the same window succeeds; `.bak` is created on replace; the `Downloading …` log line is redacted
- [X] T035 [P] Functional test `test/src/test/java/jenkins/plugins/catalog/MaintenanceWindowRunnerTest.java`: second concurrent start → `SKIPPED_ALREADY_RUNNING`; no restart when nothing committed; one site unavailable does not stop others; reconciler sets `INSTALLED`/`FAILED` after a simulated restart

**Checkpoint**: Foundation ready. The catalog can be switched on, actions can be queued programmatically, and **Apply now** installs them.

---

## Phase 3: User Story 1 - Request a plugin and have it installed without an administrator (Priority: P1) 🎯 MVP

**Goal**: Any Overall/Read user files a request for a plugin from a registered site. Two Stewards other than the requester approve it, which creates the catalog entry and queues an install. The next window installs the plugin, and the queue (page and API) shows the result to every reader.

**Independent Test**: Enable the catalog, grant `steward1`/`steward2` Plugins/Install, file a request as `ola` (Overall/Read only), approve twice, click **Apply now** as `admin`, simulate the restart, and confirm the plugin is installed and the queue shows *Installed* (quickstart V1, V2).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T036 [P] [US1] Unit test `core/src/test/java/jenkins/plugins/catalog/PluginRequestTest.java` (state machine): filing creates `PENDING`, one approval stays `PENDING`, a second distinct approval → `APPROVED`, requester approval refused and not counted, rejection without comment refused, rejection with comment → `REJECTED`, `contentDigest` stable for identical content
- [X] T037 [P] [US1] Functional test `test/src/test/java/jenkins/plugins/catalog/RequestFlowTest.java` covering US1 scenarios 1–7 and quickstart V1/V2: request page content, entry created with *Latest patch* (or *Pinned*), exactly one install action referencing the request, **Apply now** → *Awaiting restart* → *Installed* with version/site/redacted location/SHA-256/timestamps, `ola` can read `/plugin-catalog/queue/` and `queue/api/json` and the JSON validates against `specs/001-plugin-catalog/contracts/queue-api.schema.json`

### Implementation for User Story 1

- [X] T038 [P] [US1] Create the request value types in `core/src/main/java/jenkins/plugins/catalog/`: `RequestStatus.java` (for `data-model.md` `PluginRequest.status`), `RequestSource.java` with variants `Site(siteId)`/`Url(url)` (for `PluginRequest.source`), `Approval.java` `{user, time, revision, contentDigest}` (for `PluginRequest.approvals`), `Rejection.java` (for `PluginRequest.rejection`), and `HistoryEvent.java` implementing `data-model.md` `HistoryEvent.type`, `HistoryEvent.user`, `HistoryEvent.time`, `HistoryEvent.details`
- [X] T039 [US1] Create `PluginRequest` (`@ExportedBean`, exported shape equal to the `request` object of `contracts/request-history-export.schema.json`) in `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java`. Implements `data-model.md` `PluginRequest.number`, `PluginRequest.requester`, `PluginRequest.createdAt`, `PluginRequest.status`, `PluginRequest.pluginId`, `PluginRequest.version`, `PluginRequest.policy`, `PluginRequest.source`, `PluginRequest.preview` (field only; populated in US4), `PluginRequest.justification`, `PluginRequest.revision`, `PluginRequest.contentDigest`, `PluginRequest.approvals`, `PluginRequest.rejection`, `PluginRequest.catalogEntry`, `PluginRequest.queueActionId`, `PluginRequest.history`. Add `computeContentDigest()` (SHA-256 hex over canonical plugin/version/source/policy + preview hash, research R15). Depends on T038
- [X] T040 [US1] Implement `PluginRequestStore` in `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java`: one file per request at `$JENKINS_HOME/plugin-catalog/requests/<n>.xml` plus `requests/nextNumber` (sequential `data-model.md` `PluginRequest.number`), one store-wide lock, paginated `list(status, requester, page)`. Add the transitions `file`, `approve` and `reject`. `approve` checks eligibility at call time (Plugins/Install, user ≠ `PluginRequest.requester`, not already in `PluginRequest.approvals`). On the second distinct approval, inside the same critical section and guarded by `status == PENDING`, it sets `APPROVED`, creates the `CatalogEntry` (FR-009: request policy, bound to the request's source) or reuses an existing entry without changing its policy/source, and enqueues exactly one `INSTALL` `QueueAction` (`originRequest`, `requestedVersion`). It records `PluginRequest.catalogEntry`, `PluginRequest.queueActionId` and history `APPROVED`, `ADDED_TO_CATALOG`, `QUEUED`. Each transition writes `REQUEST_FILED`/`REQUEST_APPROVED`/`REQUEST_REJECTED`/`ACTION_QUEUED` audit events. Depends on T039
- [X] T041 [US1] Add the Stapler routes for `/plugin-catalog/requests/` to `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java` per `contracts/http-routes.md` "Requests": `getDynamic(n)`; `doSearch(q)` (JSON across `UpdateCenter` sites with `{pluginId, title, siteId, siteName, version, requiredCore, compatible, warnings[]}`); `doCreate` for the site variant (`pluginId+siteId+version?`, `policy` restricted to `LATEST_PATCH|PINNED` (FR-010), `justification`; when no site is chosen, the first site in Sites order is stored explicitly; validates `data-model.md` `PluginRequest.version` and `PluginRequest.justification`; adds a `FILED` history event; redirects to `/plugin-catalog/requests/{n}/`). Wire `PluginCatalog#getRequests()` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`
- [X] T042 [US1] Add `doApprove` and `doReject` (POST, Plugins/Install or Administer, `checkEnabled`) to `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java`, delegating to `PluginRequestStore`. Refusals (requester, not pending, missing comment) return a localized message and are not counted
- [X] T043 [US1] Add reviewer view data to `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java` (FR-023): `getResolvedVersion()`, `getDependencyPlan()` and `getActiveWarnings()` computed by a `CatalogResolver` dry run on the request's source, `getPinnedConflict()` when an existing *Pinned* entry differs from the requested version, and `getSourceDisplay()` (redacted)
- [X] T044 [P] [US1] Create the request list view `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests.jelly` (+ `.properties`) with `status`/`requester` filters, 100-row pages, `<th scope>`, and text+icon status
- [X] T045 [P] [US1] Create the request form `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/newRequest.jelly` (+ `.properties`): a plugin search box backed by `requests/search`, a site/version picker showing compatibility and warnings, a policy radio (*Latest patch* / *Pinned* only), a required justification, labelled fields
- [X] T046 [P] [US1] Create the reviewer page `core/src/main/resources/jenkins/plugins/catalog/PluginRequest/index.jelly` (+ `.properties`): plugin, exact version, bound site, dependency plan with versions, active warnings with advisory links, pinned-conflict warning, approvals (user, time), history list, and Approve/Reject forms (reject has a required comment) shown only to eligible users
- [X] T047 [P] [US1] Implement plugin search in `src/main/js/pages/plugin-catalog/search.js` (imported by `index.js`): debounced `fetch` of `requests/search`, results inserted with `textContent` only, keyboard-accessible result list
- [X] T048 [US1] Implement `CatalogQueue` (`@ExportedBean`: `catalogEnabled`, `nextWindow`, `runningWindow`, `actions`) in `core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java`, shaped exactly like `contracts/queue-api.schema.json` and readable by Overall/Read. Wire `PluginCatalog#getQueue()` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`
- [X] T049 [P] [US1] Create the queue page `core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly` (+ `.properties`) per FR-035: plugin, type, resolved version, site, redacted download location, SHA-256, queued by, link to the originating request, status text, reason/advisory link, timestamps. Paginated
- [X] T050 [US1] Register a `MaintenanceWindowRunner`/`CatalogStartupReconciler` `onActionFinished` listener in `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java` that appends `INSTALLED`/`SKIPPED`/`FAILED` history events to the originating request (`data-model.md` `QueueAction.originRequest`)

**Checkpoint**: US1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Two independent sign-offs with an exportable trail (Priority: P1)

**Goal**: Approvals are bound to the content the reviewer saw. Substantive edits reset approvals. Terminal requests are immutable. The full history can be exported as JSON and as a printable page.

**Independent Test**: File a request as `steward1`, try to approve it as `steward1` (refused), approve as two other reviewers, export the history and confirm that every event has a user and a timestamp (quickstart V3–V6).

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Functional test `test/src/test/java/jenkins/plugins/catalog/TwoApprovalTest.java`: US2 scenarios 1–5 and V3/V6 (self-approval refused, duplicate approval not counted, justification edit keeps approval, version edit clears approvals and logs `APPROVALS_RESET`, stale `revision` refused, edit of approved/rejected request refused, approver who later loses permission still counts)
- [X] T052 [P] [US2] Functional test `test/src/test/java/jenkins/plugins/catalog/ApprovalRaceTest.java` (V5): two threads submit the second approval at the same moment → exactly one `APPROVED` transition, one entry, one queue action
- [X] T053 [P] [US2] Functional test `test/src/test/java/jenkins/plugins/catalog/RequestHistoryExportTest.java` (V4, US2-6): the JSON export validates against `specs/001-plugin-catalog/contracts/request-history-export.schema.json`, has `Content-Disposition` filename `plugin-request-{n}-history.json` and contains every event type that occurred; the print page shows the same events; Overall/Read can access both

### Implementation for User Story 2

- [X] T054 [US2] Add `edit(...)` to `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java` and `doEdit` (POST, requester only, `PENDING` only) to `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java` (FR-024). An edit that changes only `data-model.md` `PluginRequest.justification` keeps `PluginRequest.approvals`. Any change to plugin, version, source, policy or bound site increments `PluginRequest.revision`, recomputes `PluginRequest.contentDigest`, clears approvals and appends `APPROVALS_RESET` (reason, cleared approvers). Every edit appends `EDITED` with per-field before/after in `HistoryEvent.details`. It audits `REQUEST_EDITED` and `REQUEST_APPROVALS_RESET`. Edits of `APPROVED`/`REJECTED` requests are refused
- [X] T055 [US2] Bind approvals to a revision in `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java` and `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java` (FR-026, research R15). `doApprove`/`doReject` require the `revision` parameter; a mismatch is refused with "This request changed since you loaded it; please re-review". Each `Approval` stores the `revision` and `contentDigest` it approved (`data-model.md` `PluginRequest.approvals`). A repeat approval by the same user is a no-op with a message. Refused approvals are audited as `REQUEST_APPROVAL_REFUSED` and are not stored in history
- [X] T056 [US2] Extend `core/src/main/resources/jenkins/plugins/catalog/PluginRequest/index.jelly`: an edit form for the requester while pending, a hidden `revision` field in the approve/reject forms, the history rendering of `EDITED` before/after values and `APPROVALS_RESET` reasons, and links to the JSON export and print view
- [X] T057 [US2] Add `getHistory()` (returns `this`, so `/history/export` and `/history/print` resolve on the request) and `doExport(format=json)` (Overall/Read) to `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java`. The JSON matches `contracts/request-history-export.schema.json` (`formatVersion` 1, ISO-8601 times, redacted URLs) and is served with `Content-Disposition: attachment; filename="plugin-request-{n}-history.json"`
- [X] T058 [P] [US2] Create the printable history `core/src/main/resources/jenkins/plugins/catalog/PluginRequest/print.jelly` (+ `.properties`): same data as the export, no navigation chrome. Add `@media print` rules to `src/main/scss/pages/_plugin-catalog.scss`

**Checkpoint**: US1 and US2 both work on their own

---

## Phase 5: User Story 7 - Administrator enables, curates and schedules (Priority: P1)

**Goal**: The first enable seeds the catalog from the installed plugins. Administrators add, edit and remove entries and set the maintenance schedule. Stewards queue installs and upgrades. Overall/SystemRead sees every page read-only. Nothing changes while the catalog is off.

**Independent Test**: Enable the catalog on a controller with plugins installed and check the seeded *Pinned* entries. Add and remove an entry, set a schedule, and confirm that a Steward is refused for each of these actions (quickstart V15, V16).

### Tests for User Story 7 ⚠️

- [X] T059 [P] [US7] Functional test `test/src/test/java/jenkins/plugins/catalog/CatalogAdminTest.java`: US7 scenarios 1–6 and V15. Covers: catalog off → mutators 403 "disabled" and Plugin Manager pages unchanged; first enable seeds one *Pinned* entry per installed plugin and audits `CATALOG_ENABLED` + `CATALOG_SEEDED`; re-enable does not re-seed; removing an entry leaves the plugin installed and later queue/rollback is refused; invalid cron rejected; `H 2 * * 6` with `Europe/Berlin` shows the next run; a schedule tick starts a window; **Apply now** runs; Steward refused for add/edit/remove/policy/schedule/Apply now/toggle; catalog disabled after use keeps data and runs no windows
- [X] T060 [P] [US7] Functional test `test/src/test/java/jenkins/plugins/catalog/CsrfAndPermissionsTest.java` (V16, US7-7, FR-004). For every POST route in `specs/001-plugin-catalog/contracts/http-routes.md`: 403 without a crumb, 403 for insufficient permission. `auditor` (SystemRead) can GET every page (catalog, requests, sites, queue, windows, settings) and sees no mutating controls

### Implementation for User Story 7

- [X] T061 [US7] Implement `PluginCatalog#onEnabledChanged(boolean)` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` (FR-006). On the first enable (`data-model.md` `PluginCatalogConfiguration.seeded` false) it creates one *Pinned* `CatalogEntry` per installed `PluginWrapper`, bound to `UpdateCenterSite("default")`, with `addedBy` = the enabling admin, then sets `seeded` and audits `CATALOG_SEEDED`
- [X] T062 [US7] Add the admin entry routes (FR-008, FR-010) per `contracts/http-routes.md` "Catalog": `doAddEntry` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, and `doConfigSubmit` and `doRemove` in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`. They validate `data-model.md` `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.source`, `CatalogEntry.notes` via `CatalogEntry#validate(true)`. `doRemove` cancels non-terminal queue actions and leaves the plugin installed. They audit `ENTRY_ADDED`/`ENTRY_EDITED`/`ENTRY_REMOVED` with before/after
- [X] T063 [US7] Add `doQueue(type=INSTALL|UPGRADE)` (POST, Plugins/Install) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` (FR-030). It is refused when a non-terminal action exists for the plugin (the `QueueStore` duplicate guard) and audits `ACTION_QUEUED`
- [X] T064 [P] [US7] Create the catalog list page `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly` (+ `.properties`): entries with policy, bound source, installed version, hold, flags; 100-row pages; an add-entry form for admins only; a "Request a plugin" link for readers
- [X] T065 [P] [US7] Create the entry detail page `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly` (+ `.properties`): fields, the action history of this plugin, an edit form and Remove (`l:confirmationLink`) for admins, Queue Install/Upgrade buttons for Stewards
- [X] T066 [US7] Implement `MaintenanceWindowTrigger` (`PeriodicWork`, 1-minute recurrence aligned to the minute) in `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowTrigger.java` (research R11). It evaluates `CronTabList.create("TZ=" + tz + "\n" + schedule, Hash.from("plugin-catalog"))` from `data-model.md` `PluginCatalogConfiguration.schedule` and `PluginCatalogConfiguration.timeZone`, and starts a `SCHEDULE` window. It does nothing when the catalog is disabled or the schedule is blank. Add `getNextRun()` for the settings page and `CatalogQueue.nextWindow`
- [X] T067 [P] [US7] Create the read-only settings page `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/settings.jelly` (+ `.properties`, SystemRead): enabled state, schedule, time zone, next run, allow-list, `allowHttpSites`; a link to **Manage Jenkins → Security** for admins
- [X] T068 [P] [US7] Create the windows page `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/windows.jelly` (+ `.properties`, Overall/Read): runs with trigger, triggered by, start/end, outcome, actions, per-site refresh results; an **Apply now** button for admins
- [X] T069 [US7] Enforce the read permissions in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`: Overall/Read for catalog, requests, queue and windows; SystemRead for sites and settings; RootAction hidden while disabled (`contracts/http-routes.md` conventions). Add `hasAdmin()`/`hasSteward()` helpers that the Jelly views use to hide mutators

**Checkpoint**: US1, US2 and US7 (all P1) work

---

## Phase 6: User Story 3 - In-house plugins and internal forks from private update sites (Priority: P2)

**Goal**: Stewards register signed private update sites with per-site trust and confined, never-displayed tokens. Entries bound to a private site resolve and download only from it. Site order never changes an existing binding.

**Independent Test**: Register a private site serving signed metadata for an id that also exists on `default`, bind an entry to it through an approved request, run a window, and confirm that the private build is installed and the token is absent from every page, API, export and log (quickstart V7–V10).

### Tests for User Story 3 ⚠️

- [X] T070 [P] [US3] Unit test `core/src/test/java/jenkins/plugins/catalog/SiteScopedSignatureValidatorTest.java`: metadata signed by the registered certificate or by a certificate issued by the registered CA is accepted; another site's certificate is rejected; `update-center-rootCAs` locations are never read
- [X] T071 [P] [US3] Functional test `test/src/test/java/jenkins/plugins/catalog/PrivateSiteTest.java`: US3 scenarios 1–5 and 7–9, V7/V8/V10 (register + Test connection count/signature; wrong-signature metadata unresolvable; bound entry installs the private build although `default` lists the same id; a new site moved to the top changes no binding; non-owner Steward refused for edit/delete/move; URL change clears the token; deleting a site flags entries `SOURCE_SITE_MISSING` and skips them; `noSignatureCheck` banner)
- [X] T072 [P] [US3] Functional test `test/src/test/java/jenkins/plugins/catalog/TokenLeakTest.java` (US3-1/4/6, V7/V9, SC-006). The token string must not appear in any catalog page HTML, `api/json`, history export, audit log, `LogRecorder` output, Test connection message or form re-render. The recorder must show that the token is sent only to the metadata origin, never to another host or across a redirect

### Implementation for User Story 3

- [X] T073 [P] [US3] Implement `SiteScopedSignatureValidator extends JSONSignatureValidator` in `core/src/main/java/jenkins/plugins/catalog/SiteScopedSignatureValidator.java`. `loadTrustAnchors` returns exactly one `TrustAnchor` built from the site's PEM, and the class never touches the global root-CA locations (research R4, FR-012)
- [X] T074 [US3] Implement public `PrivateUpdateSite extends UpdateSite` in `core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java` (research R5). Implements `data-model.md` `PrivateUpdateSite.id`, `PrivateUpdateSite.displayName`, `PrivateUpdateSite.url`, `PrivateUpdateSite.certificatePem`, `PrivateUpdateSite.token`, `PrivateUpdateSite.tokenParameter`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt`, `PrivateUpdateSite.convertedFrom`, with `@DataBoundConstructor`/`@DataBoundSetter` for CasC. Overrides: `getJsonSignatureValidator` → `SiteScopedSignatureValidator`; `connect(URL)` appends the token only when scheme, host and port equal the metadata URL, follows redirects manually (max 5) and drops the token on any cross-origin hop; `preValidate(URL)` enforces `https` unless `PluginCatalogConfiguration.allowHttpSites`. Expose derived plugin count, last signature result, last refresh, and certificate subject/issuer/expiry. Register `tokenParameter` with `TokenRedactor`. Depends on T073
- [X] T075 [US3] Implement `PrivateSiteStore` in `core/src/main/java/jenkins/plugins/catalog/PrivateSiteStore.java`: `$JENKINS_HOME/plugin-catalog/sites.xml` with list order = Sites order. It generates `data-model.md` `PrivateUpdateSite.id` unique across `UpdateCenter` and catalog sites; `moveUp`/`moveDown` swap with the neighbour (owner may move only their own site, admins any; FR-003b); a URL change clears `PrivateUpdateSite.token` (FR-016); delete sets `SOURCE_SITE_MISSING` on `data-model.md` `CatalogEntry.flags` of the bound entries without uninstalling (FR-018). It audits `SITE_ADDED`/`SITE_EDITED`/`SITE_DELETED`/`SITE_REORDERED`/`SITE_TOKEN_CHANGED`/`SITE_TOKEN_CLEARED` and never includes the token value
- [X] T076 [US3] Add `PrivateSiteIndex` to `core/src/main/java/jenkins/plugins/catalog/SiteIndex.java`: candidates from the private site's signed metadata plus `plugin-versions.json` only if signed under that site's certificate, otherwise only the metadata's single version (research R6). Register catalog private sites with `SecurityWarningIndex` in `core/src/main/java/jenkins/plugins/catalog/SecurityWarningIndex.java` so their warnings join the union (research R8)
- [X] T077 [US3] Teach `core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java` and `core/src/main/java/jenkins/plugins/catalog/StagedInstaller.java` about `BoundSource.PrivateSite` (FR-014). Resolution uses only that site's index, downloads go through `PrivateUpdateSite#connect` (token confined), recorded `downloadLocation` values are redacted, and `MaintenanceWindowRunner` refreshes private sites used by queued actions. Entries with `SOURCE_SITE_MISSING` become `SKIPPED_SOURCE_SITE_MISSING` in `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java`
- [X] T078 [US3] Add the site routes per `contracts/http-routes.md` "Sites". In `core/src/main/java/jenkins/plugins/catalog/PrivateSiteStore.java`: `doCreate` (Steward; owner = caller; the response never echoes the token) and `doConvert` (admin, **Manage as private site**, FR-019; sets `PrivateUpdateSite.convertedFrom` and leaves the `UpdateCenter` site untouched). In `core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java`: `doConfigSubmit` (owner or admin; blank token keeps, `clearToken=true` clears), `doDelete` (owner or admin), `doMove(direction)` (owner of own site or admin), `doTestConnection` (Steward; returns `{pluginCount, signature: valid|invalid|disabled, message}`, message redacted, FR-017). Wire `PluginCatalog#getSites()` in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`
- [X] T079 [P] [US3] Create the sites list `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sites.jelly` (+ `.properties`): ordered private sites with **Move up**/**Move down** form buttons (no drag and drop, FR-043) shown only to the owner or an admin; a read-only list of `UpdateCenter` sites with **Manage as private site** for admins; a banner when `hudson.model.DownloadService.noSignatureCheck` is active; a register-site form for Stewards
- [X] T080 [P] [US3] Create `core/src/main/resources/jenkins/plugins/catalog/PrivateUpdateSite/index.jelly` (details, certificate subject/issuer/expiry, owner, last signature result, Test connection button) and `core/src/main/resources/jenkins/plugins/catalog/PrivateUpdateSite/config.jelly` (`f:password` always rendered empty, "clear token" checkbox, token parameter name, certificate PEM textarea) with `.properties` files
- [X] T081 [P] [US3] Implement Test connection in `src/main/js/pages/plugin-catalog/test-connection.js` (imported by `index.js`): crumbed `fetch` POST, result written with `textContent` into an `aria-live` region
- [X] T082 [US3] Integrate private sites into requests in `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java`: `doSearch` lists private sites first in Sites order, then `UpdateCenter` sites (FR-013); a request with no chosen site stores the first listing site explicitly in `data-model.md` `PluginRequest.source`; approval binds the new entry to `BoundSource.PrivateSite`. Show the bound site prominently in `core/src/main/resources/jenkins/plugins/catalog/PluginRequest/index.jelly`, with a note when the site's owner can publish future builds under *Latest patch*

**Checkpoint**: US3 works on its own. P1 stories are unaffected

---

## Phase 7: User Story 4 - Request a plugin from a vendor URL with a useful preview (Priority: P2)

**Goal**: Requesters paste a `.hpi`/`.jpi` or update-site metadata URL and get either a parsed preview with SHA-256 or a safe error excerpt. Fetches cannot reach internal networks. Approved artifacts are pinned by hash.

**Independent Test**: File requests with a valid `.hpi`, valid metadata (JSON and JSONP), an HTML login page, a 404, loopback/link-local/private targets and redirects, `file:`, an oversize and a slow response, then approve one and change its bytes before the window (quickstart V11, V12).

### Tests for User Story 4 ⚠️

- [X] T083 [P] [US4] Unit test `core/src/test/java/jenkins/plugins/catalog/DestinationPolicyTest.java`: classification table for `127.0.0.1`, `0.0.0.0`, `169.254.169.254`, `10.0.0.1`, `172.16.0.1`, `192.168.1.1`, `100.64.0.1`, `[::1]`, `[fe80::1]`, `[fc00::1]`, multicast, IPv4-mapped IPv6 forms, public addresses; allow-list exact and `*.suffix` matches; non-`http(s)` schemes refused
- [X] T084 [P] [US4] Unit test `core/src/test/java/jenkins/plugins/catalog/SourceArtifactParserTest.java`: `.hpi` manifest parsing (id, version, required core, dependencies incl. optional), oversize manifest refused, JSON and JSONP metadata with one and several plugins, metadata entry without `sha256` flagged as not approvable, unrecognised content
- [X] T085 [P] [US4] Functional test `test/src/test/java/jenkins/plugins/catalog/SourceUrlPreviewTest.java` (US4 scenarios 1–5 and 7, V11): previews, plugin picker, escaped 2 KB excerpt with status/content type, blocked destinations refused before connecting and audited `PREVIEW_BLOCKED`, redirect to a private address refused, `file:` refused, > 5 MB and > 20 s cut off, 11th preview rate-limited, no cookies/`Authorization` forwarded, client-supplied preview data ignored by `doCreate`
- [X] T086 [P] [US4] Functional test `test/src/test/java/jenkins/plugins/catalog/SourceUrlInstallTest.java` (US4-6, V12): an approved URL request installs when the hash matches; after the served bytes change, the action is *Failed — artifact changed since approval* and nothing is installed; *Latest patch* is refused for URL requests
- [X] T087 [P] [US4] Vitest `src/test/js/plugin-catalog-preview.test.js`: preview rendering inserts excerpts containing `<script>`/markup as text only and the candidate picker is built from data without `innerHTML`

### Implementation for User Story 4

- [X] T088 [P] [US4] Implement `DestinationPolicy` in `core/src/main/java/jenkins/plugins/catalog/DestinationPolicy.java` (research R13). It allows only the schemes `http`/`https`, resolves every address with `InetAddress.getAllByName` and requires all to be public (rejecting the controller's own interface addresses and the Jenkins root-URL host), unless the host matches `data-model.md` `PluginCatalogConfiguration.destinationAllowList`
- [X] T089 [P] [US4] Implement `PreviewRateLimiter` in `core/src/main/java/jenkins/plugins/catalog/PreviewRateLimiter.java`: an in-memory per-user token bucket, 10 per 10 min, overridable by system properties (plan "Decisions")
- [X] T090 [P] [US4] Implement `SourceArtifactParser` in `core/src/main/java/jenkins/plugins/catalog/SourceArtifactParser.java`. It recognises ZIP magic + `META-INF/MANIFEST.MF` with `Short-Name`, parsed from a temp file without class loading and capped at 64 KB, and JSON/JSONP (`updateCenter.post(...)`) with a `plugins` object (research R13/R14)
- [X] T091 [P] [US4] Create `SourcePreview` (with nested enum `Kind`) in `core/src/main/java/jenkins/plugins/catalog/SourcePreview.java`. Implements `data-model.md` `SourcePreview.fetchedAt`, `SourcePreview.fetchedBy`, `SourcePreview.kind`, `SourcePreview.pluginId`, `SourcePreview.version`, `SourcePreview.requiredCore`, `SourcePreview.dependencies`, `SourcePreview.size`, `SourcePreview.sha256`, `SourcePreview.artifactUrl`, `SourcePreview.candidates`, `SourcePreview.httpStatus`, `SourcePreview.contentType`, `SourcePreview.bodyExcerpt`, `SourcePreview.message`. Stored URLs pass through `TokenRedactor`
- [X] T092 [US4] Implement `SourceUrlFetcher` in `core/src/main/java/jenkins/plugins/catalog/SourceUrlFetcher.java` (research R13, FR-022). It uses `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)`, no cookie handler and no `Authorization`; follows up to 5 redirects manually with a `DestinationPolicy` check before every hop (skipped for administrators, which is audited); applies one 20 s total deadline; reads through a counting stream capped by `jenkins.plugins.catalog.SourceUrlFetcher.maxBytes` (default 5 MiB); computes SHA-256 while reading; and builds a `SourcePreview` (excerpt ≤ 2048 bytes, UTF-8 with replacement). It audits `PREVIEW_BLOCKED`. It also provides `download(url, expectedSha256, dest)` for windows. Depends on T088, T090, T091
- [X] T093 [US4] Add `doPreview(url)` (POST, Overall/Read, `checkEnabled`, rate-limited) to `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java`. It returns `SourcePreview` JSON, or `{"status":"error","code":"RATE_LIMITED"|"DESTINATION_NOT_ALLOWED"}` per `contracts/http-routes.md`
- [X] T094 [US4] Support the URL variant in `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java` and `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java`. `doCreate` with `url+selectedPluginId?` re-fetches on the server (client preview data is never trusted) and stores `data-model.md` `PluginRequest.preview`. It forces `PluginRequest.policy` to `PINNED` and refuses *Latest patch* with an explanation (research R14). `doEdit` re-fetches when the URL changes (a substantive edit) and appends a `PREVIEWED` history event. `doApprove` is refused while `SourcePreview.sha256` is missing
- [X] T095 [US4] On approval of a URL request in `core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java`, create the entry with `BoundSource.SourceUrl` built from the approved preview (`data-model.md` `BoundSource.url`, `BoundSource.artifactUrl`, `BoundSource.sha256`, `BoundSource.version`) and policy *Pinned* to that version
- [X] T096 [US4] Handle `BoundSource.SourceUrl` in `core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java` and `core/src/main/java/jenkins/plugins/catalog/StagedInstaller.java`: download through `SourceUrlFetcher#download` (destination checks re-applied), install only if the SHA-256 equals `BoundSource.sha256` (else `FAILED` "artifact changed since approval", FR-029), and apply security-warning and dependency checks as for any other source (FR-033)
- [X] T097 [P] [US4] Implement the preview UI in `src/main/js/pages/plugin-catalog/preview.js` (imported by `index.js`): crumbed POST to `requests/preview`, details table and plugin picker built with DOM APIs, error excerpt in a `<pre>` via `textContent`, rate-limit/blocked/timeout/size messages in an `aria-live` region
- [X] T098 [US4] Add the source-URL section (URL field, preview container, candidate picker) to `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/newRequest.jelly`, and add preview details (id, version, required core, dependencies, size, SHA-256, redacted URL, escaped excerpt for errors) to `core/src/main/resources/jenkins/plugins/catalog/PluginRequest/index.jelly`

**Checkpoint**: US4 works on its own

---

## Phase 8: User Story 5 - Stay patched automatically, never onto a known-vulnerable version (Priority: P2)

**Goal**: Each window upgrades *Latest patch* and *Latest* entries by policy without new requests, never installs a warned or core-incompatible version on any path, and explains every skip.

**Independent Test**: With a *Latest patch* entry at 3.4, publish 3.4.1 and 3.5.0 and run a window (3.4.1 installed). Mark 3.4.2 as warned and run again (*Skipped — security warning* with advisory). Then try a version that needs a newer core and a dependency with a warning (quickstart V13).

### Tests for User Story 5 ⚠️

- [X] T099 [P] [US5] Unit test `core/src/test/java/jenkins/plugins/catalog/VersionPolicyTest.java`: numeric components (`760.v1` → `[760]`, `5.7.0-nw3` → `[5,7]`, `3.4.1` → `[3,4]`), *Latest patch* availability, selection of the newest same-major.minor candidate, *Latest* crossing majors, *Pinned* stability
- [X] T100 [P] [US5] Functional test `test/src/test/java/jenkins/plugins/catalog/PatchPolicyTest.java` (US5 scenarios 1–6, V13, SC-009): 3.4 → 3.4.1 not 3.5.0; *Latest* takes 3.5.0; *Pinned* unchanged; a warned version is skipped with an advisory link; a warned dependency blocks the dependent and names it; an incompatible core falls back to the newest compatible version or is skipped; a stale default-site warnings feed → *Failed — security warnings unavailable*; a warning hidden by an admin still blocks

### Implementation for User Story 5

- [X] T101 [US5] Add `numericComponents(String)`, `isLatestPatchApplicable(String baseline)` and `select(List<candidate>, baseline)` to `core/src/main/java/jenkins/plugins/catalog/VersionPolicy.java` (research R7). Use them in `CatalogEntry#validate` in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` to enforce the `data-model.md` `CatalogEntry.policy` rule on non-semantic baselines and `SourceUrl` sources
- [X] T102 [US5] Extend `core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java` with policy resolution (FR-032, FR-033, research R7). Baseline = installed version, else requested version. Filters run in order: core-compatible, warning-free, ≥ baseline (upgrades only). An empty set gives `SKIPPED_INCOMPATIBLE_CORE` or `SKIPPED_SECURITY_WARNING` (with `data-model.md` `QueueAction.advisoryUrl`); a dependency blocked by a warning blocks the dependent with `QueueAction.reason` naming the dependency; already at the target gives `SKIPPED_UP_TO_DATE`; `SecurityWarningIndex#isStale()` gives `FAILED` "security warnings unavailable"
- [X] T103 [US5] In `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java`, before processing the queue, create a `POLICY_UPDATE` action (`data-model.md` `QueueAction.queuedBy` = `SYSTEM`) for every *Latest patch*/*Latest* entry that has no `CatalogEntry.hold`, has no non-terminal action, and has a newer allowed version on its bound site
- [X] T104 [P] [US5] Update `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly`: a note when *Latest patch* is unavailable for non-semantic versions, and the next version the policy would pick. Update `core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly`: skip/fail reasons with advisory links and the blocking dependency

**Checkpoint**: US5 works on its own

---

## Phase 9: User Story 6 - Roll back a bad upgrade (Priority: P3)

**Goal**: Stewards roll back a catalog plugin to the kept previous version or to a chosen warning-free version from the bound site, at the next window or immediately. Auto-upgrading entries are held until someone releases them.

**Independent Test**: Upgrade a catalog plugin through a window, roll it back via **Roll back** and via **Roll back now**, confirm the prior version is active and the entry is on hold, then release the hold (quickstart V14).

### Tests for User Story 6 ⚠️

- [X] T105 [P] [US6] Functional test `test/src/test/java/jenkins/plugins/catalog/RollbackTest.java` (US6 scenarios 1–5, V14): queued rollback restores the `.bak` version at the next window; **Roll back now** starts a `ROLLBACK_NOW` window and a safe restart; with no `.bak` a version is required, must be listed by the bound site, and warned versions are refused; the hold is set on *Latest patch*/*Latest* entries and blocks `POLICY_UPDATE` until `doReleaseHold`; rollback of a removed entry is refused; a `.bak` version with an active warning is refused

### Implementation for User Story 6

- [X] T106 [US6] Add `doVersions` (GET `entry/{pluginId}/versions`, Plugins/Install) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`, returning JSON `{version, requiredCore, compatible, warnings[]}` from the bound site's `SiteIndex`, with warned versions flagged unselectable (`contracts/http-routes.md`)
- [X] T107 [US6] Add `doRollback(version?, now)` (POST, Plugins/Install, `checkEnabled`) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java` (FR-037, FR-038). It is refused when the entry no longer exists. With a `.bak`, it targets that version. Without one, `version` is required and must be listed by the bound site and warning-free. It queues a `ROLLBACK` action (`data-model.md` `QueueAction.requestedVersion`), and with `now=true` starts a `ROLLBACK_NOW` window via `MaintenanceWindowRunner`. It audits `ACTION_QUEUED`
- [X] T108 [US6] Support `ROLLBACK` in `core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java` and `core/src/main/java/jenkins/plugins/catalog/StagedInstaller.java`: restore `<id>.bak` (swap with the current file using the extracted `UpdateCenter` helpers) or stage the chosen version from the bound site; apply the security-warning check to the target version and its dependencies (FR-033); downgrades are allowed only for this action type
- [X] T109 [US6] Implement the hold (FR-039). In `core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java`, a committed rollback on a *Latest patch*/*Latest* entry sets `data-model.md` `CatalogEntry.hold` with `RollbackHold.version`, `RollbackHold.setBy`, `RollbackHold.setAt`, `RollbackHold.queueActionId` and audits `HOLD_SET`. Add `doReleaseHold` (POST, Plugins/Install) to `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`, which clears the hold and audits `HOLD_RELEASED`
- [X] T110 [P] [US6] Add rollback UI: **Roll back**, **Roll back now** (`l:confirmationLink`, safe-restart warning), the hold indicator and **Release hold** in `core/src/main/resources/jenkins/plugins/catalog/CatalogEntry/index.jelly`; the version picker in `src/main/js/pages/plugin-catalog/rollback.js` (imported by `index.js`) fetching `versions`, with warned versions disabled and labelled as text

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Retention, accessibility, API hygiene, quality gates and end-to-end validation

- [X] T111 [P] Implement `CatalogRetentionWork` (`AsyncPeriodicWork`, daily) in `core/src/main/java/jenkins/plugins/catalog/CatalogRetentionWork.java` (FR-036, research R16). It purges terminal queue actions by `data-model.md` `QueueAction.finishedAt` and window runs by `WindowRun.finishedAt` older than `jenkins.plugins.catalog.retentionDays` (default 400). It never purges requests or audit files
- [X] T112 [P] Functional test `test/src/test/java/jenkins/plugins/catalog/CatalogRetentionTest.java` (V17): a completed action 401 days old is purged, a 399-day-old one is kept, a 500-day-old request is kept
- [X] T113 [P] Do an accessibility pass (FR-043, WCAG 2.1 AA) over all Jelly views in `core/src/main/resources/jenkins/plugins/catalog/`: `<th scope>`, labelled controls, status as text+icon, focus order, keyboard-only Move up/down and rollback picker, `aria-live` for async results. Fix any gaps
- [X] T114 [P] Check API hygiene across `core/src/main/java/jenkins/plugins/catalog/`: only the classes listed in `contracts/java-api.md` "Public API" are unrestricted and carry `@since TODO`; all others are `@Restricted(NoExternalUse.class)`; every user-visible string comes from `Messages.properties` or Jelly `.properties`
- [X] T115 Run the regression gate `mvn -pl test test -Dtest='UpdateCenterTest,UpdateSiteTest,UpdateCenterPluginInstallTest,PluginManagerTest'` and fix any regression from the `core/src/main/java/hudson/model/UpdateCenter.java` refactor (FR-005)
- [X] T116 Run `mvn spotless:apply`, the Checkstyle/SpotBugs build checks for `core` and `test`, and `yarn lint && yarn test` for `src/main/js/pages/plugin-catalog/` and `src/main/scss/pages/_plugin-catalog.scss`, and fix all findings
- [X] T117 Run `specs/001-plugin-catalog/quickstart.md` §2 and the §5 done criteria (including the token `grep` over `$JENKINS_HOME/logs` and `$JENKINS_HOME/plugin-catalog`). Confirm that V1–V17 are each covered by an automated test

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational
  - P1: US1 → US2 → US7. US2 builds on US1's request model. US7 needs only Foundational and can run in parallel with US1/US2
  - P2: US3, US4, US5 each depend on US1 (requests/approval path) and can then run in parallel with each other
  - P3: US6 depends on Foundational and US7 (entry page, `doQueue`). It is independent of US3–US5
- **Polish (Phase 10)**: Depends on all desired stories being complete

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 ─┬─► US2
                       │        ├─► US3 (private sites in requests)
                       │        ├─► US4 (URL requests)
                       │        └─► US5 (policy updates; independent test uses entries only)
                       └─► US7 ──► US6 (entry page, hold)
```

- **US1 (P1)**: After Foundational. No other story dependencies
- **US2 (P1)**: After US1 (extends `PluginRequest`, `PluginRequestStore`, `PluginRequest/index.jelly`)
- **US7 (P1)**: After Foundational. Independent of US1/US2
- **US3 (P2)**: After US1 (request search/binding). Its site registration and resolution parts only need Foundational
- **US4 (P2)**: After US1 (request filing/approval)
- **US5 (P2)**: After Foundational (resolver/runner). It edits `CatalogEntry/index.jelly` created in US7, so run it after US7 or coordinate that file
- **US6 (P3)**: After US7 (`CatalogEntry` routes and page)

### Within Each User Story

- Tests first; they must FAIL before implementation
- Model/value types → stores → Stapler routes → Jelly views/JS → integration hooks
- Tasks without [P] that touch the same Java file (`PluginCatalog.java`, `PluginRequestStore.java`, `PluginRequest.java`, `CatalogEntry.java`, `CatalogResolver.java`, `StagedInstaller.java`, `MaintenanceWindowRunner.java`) run sequentially in ID order

### Parallel Opportunities

- Setup: T002, T003, T004, T005, T006
- Foundational: model types T007, T008, T009, T010, T012, T013, T014; then stores T016, T017, T018; T021, T022, T024, T025 alongside; all foundational tests T031–T035
- After Foundational: US1 and US7 in parallel. After US1: US2, US3, US4 in parallel (different files except the shared request classes; coordinate edits to `PluginRequestStore.java`)
- Within stories: all test tasks marked [P]; Jelly views and JS modules marked [P]

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Unit test core/src/test/java/jenkins/plugins/catalog/PluginRequestTest.java"
Task: "Functional test test/src/test/java/jenkins/plugins/catalog/RequestFlowTest.java"

# After the model/store/routes, views and JS together:
Task: "Create core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests.jelly"
Task: "Create core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/newRequest.jelly"
Task: "Create core/src/main/resources/jenkins/plugins/catalog/PluginRequest/index.jelly"
Task: "Implement src/main/js/pages/plugin-catalog/search.js"
Task: "Create core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly"
```

## Parallel Example: User Story 3

```bash
Task: "Unit test core/src/test/java/jenkins/plugins/catalog/SiteScopedSignatureValidatorTest.java"
Task: "Functional test test/src/test/java/jenkins/plugins/catalog/PrivateSiteTest.java"
Task: "Functional test test/src/test/java/jenkins/plugins/catalog/TokenLeakTest.java"
Task: "Implement core/src/main/java/jenkins/plugins/catalog/SiteScopedSignatureValidator.java"
# after routes:
Task: "Create PluginCatalog/sites.jelly", "Create PrivateUpdateSite/index.jelly + config.jelly", "Implement test-connection.js"
```

## Parallel Example: User Story 4

```bash
Task: "Unit test DestinationPolicyTest.java", "Unit test SourceArtifactParserTest.java", "Functional test SourceUrlPreviewTest.java", "Functional test SourceUrlInstallTest.java", "Vitest plugin-catalog-preview.test.js"
Task: "Implement DestinationPolicy.java", "Implement PreviewRateLimiter.java", "Implement SourceArtifactParser.java", "Create SourcePreview.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL; blocks all stories). This includes the on/off switch, Plugins/Install and **Apply now**
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run `RequestFlowTest` and quickstart V1/V2
5. Demo: request → two approvals → Apply now → *Installed*

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP (self-service requests installed at a window)
3. US2 → revision-bound approvals and exportable trail (needed before letting real users in, because of the approval-swap risk recorded in spec.md)
4. US7 → seeding, curation, schedule, read-only auditor views (completes P1; a shippable release)
5. US3, US4, US5 (P2) in any order or in parallel
6. US6 (P3) → rollback and holds
7. Polish → retention, a11y, regression gate, quickstart validation

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. Then: Developer A takes US1 → US2; Developer B takes US7 → US6
3. After US1: Developer C takes US3, Developer D takes US4, Developer B (after US6) or E takes US5
4. Shared-file hot spots to coordinate: `PluginRequestStore.java`, `PluginRequest/index.jelly`, `CatalogEntry.java`, `CatalogEntry/index.jelly`, `CatalogResolver.java`, `StagedInstaller.java`, `MaintenanceWindowRunner.java`

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story on its own
- Security invariants apply to every task: permission checked when called, POST + crumb, `TokenRedactor` on every displayed or logged URL, no `Secret` value in any output
