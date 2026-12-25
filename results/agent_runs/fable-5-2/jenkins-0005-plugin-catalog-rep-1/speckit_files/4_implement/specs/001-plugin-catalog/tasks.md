---

description: "Task list for the Plugin Catalog & Self-Service Plugin Requests feature"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but the plan's working gates ("New code is tested at unit and controller level", from `CONTRIBUTING.md`) and research R14 require unit and controller tests, and plan.md lists the test locations. Test tasks are listed first in each story; they must pass before the story's checkpoint. Writing them before the implementation is recommended, not mandatory.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing multi-module Maven project (plan.md, Structure Decision). Paths are relative to the repository root.

- Java: `core/src/main/java/jenkins/plugincatalog/`
- Jelly views and message bundles: `core/src/main/resources/jenkins/plugincatalog/`
- Frontend: `src/main/js/pages/plugin-catalog/`, `src/main/scss/pages/_plugin-catalog.scss`
- Unit tests: `core/src/test/java/jenkins/plugincatalog/`
- Controller tests: `test/src/test/java/jenkins/plugincatalog/`, resources in `test/src/test/resources/jenkins/plugincatalog/`
- Frontend tests: `src/test/js/`

## Conventions for every task

These apply to all tasks and are not repeated in each description.

- **Field constraints**: `data-model.md` is the canonical definition of every field. A task that says "fields per `data-model.md`" followed by `Entity.field` names implements those fields exactly as defined there.
- **Endpoints**: method, path, permission and result of every page and action are defined in `contracts/http-endpoints.md`, including its conventions block (POST only with crumb, server-side permission check on the page and on its machine-readable form, `409` while the catalog is off, signed-in rule, no token in any response).
- **Audit**: every state change writes the event named in `contracts/audit-log.md` through `CatalogAudit`. Free text (justification, comment, notes, excerpt, certificate) is never written to it.
- **Text**: every user-visible string comes from `Messages.properties` or a view's `.properties` file (FR-050). Views use no inline script or style and no `<j:out>` for user-supplied values.
- **Recorded strings**: every address, reason or error message stored, logged, exported or displayed passes through `Redactor` (FR-012).
- **Existing code**: nothing in `hudson.PluginManager`, `hudson.model.UpdateCenter` or `hudson.model.UpdateSite` changes behaviour (FR-006, FR-016, SC-011).

## Decisions taken while generating tasks

Nobody was available to ask; these were decided here and should be confirmed.

1. **Tests are included** (see **Tests** above).
2. **Phase order follows the spec's priorities** (US1 to US7). plan.md suggests building US6 (rollback) before US5 (link requests). Both are P3 and do not depend on each other, so either order works; see Dependencies.
3. **The security-warning check is built in US1**, not US3 as plan.md's build order suggests. The MVP already installs plugins, and FR-038/SC-003 allow no install of a version with an active warning. US3 adds the automatic upgrades and their tests.
4. **History page and 400-day retention are in US7**, where the spec's acceptance scenario for them is (US7 scenario 3). Until then completed actions are visible on the Queue page.
5. **One permission-matrix test class** (`PermissionMatrixTest`) is created in US1 and extended by each later story, so the whole table of FR-007 is checked in one place.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package, bundles, frontend entry and test fixtures that everything else builds on

- [X] T001 Create the package with `core/src/main/java/jenkins/plugincatalog/package-info.java` and the message bundle `core/src/main/resources/jenkins/plugincatalog/Messages.properties` (research R1)
- [X] T002 [P] Create the frontend skeleton: empty module `src/main/js/pages/plugin-catalog/index.js`, partial `src/main/scss/pages/_plugin-catalog.scss` with its `@use` in `src/main/scss/pages/_index.scss`, and a new entry `pages/plugin-catalog` in `webpack.config.js` (research R13)
- [X] T003 [P] Create the signed-update-site test helper `test/src/test/java/jenkins/plugincatalog/SignedTestUpdateSite.java` (generates a key and certificate, serves signed `update-center.json` and optional signed `plugin-versions.json`, lets a test publish versions, warnings and plugin files with SHA-256) and its fixtures (small test plugin files, metadata templates) in `test/src/test/resources/jenkins/plugincatalog/` (research R14)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, root action, audit and redaction, which every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create the value types `core/src/main/java/jenkins/plugincatalog/SourceRef.java` and `core/src/main/java/jenkins/plugincatalog/VersionPolicy.java`; fields per `data-model.md`: `SourceRef.kind`, `SourceRef.siteId`, `SourceRef.requestNumber`; `VersionPolicy` carries the three values of `CatalogEntry.policy`. Include the "missing source" check (site id resolves to neither a private site nor an update-center site)
- [X] T005 [P] Implement `core/src/main/java/jenkins/plugincatalog/Redactor.java`: removes URL user-info, removes configured token parameters from addresses, replaces any registered secret value; offers a registration point for secrets and parameter names that later stories use (research R5)
- [X] T006 [P] Unit test `core/src/test/java/jenkins/plugincatalog/RedactorTest.java`: user-info, token parameter in any position, token value inside free text and exception messages, strings without secrets unchanged
- [X] T007 Implement `core/src/main/java/jenkins/plugincatalog/CatalogAudit.java`: logger `jenkins.plugincatalog.audit`, handler appending to `logs/plugin-catalog-audit.log` under `SafeTimerTask.getLogsRoot()` with `ReopenableRotatingFileOutputStream`, line format and escaping of `contracts/audit-log.md`, all values through `Redactor` (research R12, FR-046; depends on T005)
- [X] T008 [P] Unit test `core/src/test/java/jenkins/plugincatalog/CatalogAuditTest.java`: line format, quoting and escaping, removal of line breaks and control characters, redaction of values (`contracts/audit-log.md`)
- [X] T009 Implement `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` as a `GlobalConfiguration` in the Security category with the on/off switch, and its view `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/config.jelly` with `config.properties` and `help-enabled.html`; fields per `data-model.md`: `CatalogSettings.enabled`, `CatalogSettings.everEnabled`; audit `catalog.enabled`/`catalog.disabled`; expose a hook that runs once when `everEnabled` first becomes true (used by T022) (FR-001, research R9)
- [X] T010 Implement the shell of `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`: `RootAction` with URL name `plugin-catalog`; permission group "Plugins" and `INSTALL` (impliedBy `Jenkins.ADMINISTER` only, scope `JENKINS`, registered from an `@Initializer`); shared guards used by all endpoints (catalog-on check answering `409`, signed-in check using `ACL.isAnonymous2`, Overall/Read on every page); side-panel visibility per plan.md decision 10; `getApi()` (FR-006, FR-007, FR-009, research R2, R13; depends on T009)
- [X] T011 Create the page shell `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`, `index.properties`, `sidepanel.jelly` and `tabs.jelly` (tabs: Catalog, Requests, Sites, Queue, History), with the "catalog is off" notice, using the layout components of `core/src/main/resources/hudson/PluginManager/` and loading the `pages/plugin-catalog` bundle (FR-049, research R13)
- [X] T012 Create the controller-test support class `test/src/test/java/jenkins/plugincatalog/CatalogTestSupport.java`: users `admin`, `steward1`, `steward2`, `dev`, `auditor` with `MockAuthorizationStrategy` as in `quickstart.md`, helpers to turn the catalog on, to POST with a crumb as a user and to read the audit log file (depends on T010)
- [X] T013 Controller test `test/src/test/java/jenkins/plugincatalog/PluginCatalogPermissionTest.java`: `INSTALL` is listed in group "Plugins", granted to nobody by default, implied by Overall/Administer, not implied by and not implying Overall/Manage; a user with only Overall/Read and Plugins/Install gets `403` on the state-changing paths under `/manage/pluginManager/` (upload, install, uninstall, enable/disable, site configuration); catalog is off by default and actions answer `409` (FR-001, FR-006)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - A Steward installs a catalog plugin at the maintenance window (Priority: P1) 🎯 MVP

**Goal**: An administrator turns the catalog on, adds an entry and sets a window; a Steward without Overall/Administer queues an install; the window installs it with its dependencies and restarts safely; everyone can follow the queue.

**Independent Test**: With the catalog on and one administrator-added entry, a user holding only Overall/Read and Plugins/Install queues an install; an administrator clicks **Apply now**; the plugin is installed after a safe restart and the queue shows who queued it, the version, the source and the result (`quickstart.md` scenarios 1 and 2).

### Tests for User Story 1

- [X] T014 [P] [US1] Unit test `core/src/test/java/jenkins/plugincatalog/VersionResolverTest.java`: *Pinned*, *Latest patch* (first two components, `5.7.0-nw3` → `5.7.1-nw1`, `760.v1` matches only itself), *Latest*, never older than installed, version not offered, active warning refused with advisory link, ignored warning allowed (FR-004, FR-038, research R6)
- [X] T015 [P] [US1] Unit test `core/src/test/java/jenkins/plugincatalog/MaintenanceWindowTriggerTest.java`: schedule evaluation with and without a `TZ=` line, empty schedule never fires, next due time, no start while off, running or quieting down (FR-034)
- [X] T016 [P] [US1] Controller test `test/src/test/java/jenkins/plugincatalog/CatalogSeedingTest.java`: first enable creates one *Pinned* entry per installed plugin attributed to the administrator with its supplying site as source and audit `catalog.enabled` with `seeded-entries`; off and on again changes nothing; a plugin installed later through the existing screens has no entry (FR-002, US1 scenario 1)
- [X] T017 [P] [US1] Controller test `test/src/test/java/jenkins/plugincatalog/PermissionMatrixTest.java` for the Catalog and Queue tables of `contracts/http-endpoints.md`: each path as `admin`, `steward1`, `dev`, `auditor` and anonymous; `GET` on action paths changes nothing; no path installs a plugin without an entry (FR-007, US1 scenarios 5 to 7)
- [X] T018 [P] [US1] Controller test `test/src/test/java/jenkins/plugincatalog/MaintenanceWindowTest.java` using `SignedTestUpdateSite` and the `RestartRequester` seam: **Apply now** installs a queued plugin with its required dependencies and requests one restart; empty queue requests none; a download or checksum failure marks only that action *Failed*; an artifact without SHA-256/SHA-512 is refused; a dependency pinned too old fails the dependent and names the pin; a dependency with an active warning blocks both; an automatically installed dependency gets an entry with `dependencyOf`; a second run cannot start while one runs; nothing runs while the catalog is off; system log has `Downloading <plugin> <version> from <address>` (FR-035 to FR-040, FR-047)
- [X] T019 [P] [US1] Controller test `test/src/test/java/jenkins/plugincatalog/QueueApiTest.java`: `/plugin-catalog/queue/api/json` has exactly the fields, status values and ordering of `contracts/queue-api.md`, the same rows as the Queue page, and is readable with Overall/Read only (FR-043, FR-044)

### Implementation for User Story 1

- [X] T020 [P] [US1] Create `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java`; fields per `data-model.md`: `CatalogEntry.pluginId`, `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.baselineVersion`, `CatalogEntry.source`, `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.requestNumber`, `CatalogEntry.dependencyOf`; validation of those rules in one place used by forms and approvals (FR-003)
- [X] T021 [P] [US1] Create `core/src/main/java/jenkins/plugincatalog/QueueEntry.java` and `core/src/main/java/jenkins/plugincatalog/WindowRun.java` as `@ExportedBean`s; fields per `data-model.md`: `QueueEntry.id`, `QueueEntry.pluginId`, `QueueEntry.action`, `QueueEntry.requestedVersion`, `QueueEntry.resolvedVersion`, `QueueEntry.source`, `QueueEntry.downloadUrl`, `QueueEntry.sha256`, `QueueEntry.queuedBy`, `QueueEntry.causeEntry`, `QueueEntry.requestNumber`, `QueueEntry.windowRunId`, `QueueEntry.status`, `QueueEntry.reason`, `QueueEntry.advisoryUrl`, `QueueEntry.queuedAt`, `QueueEntry.startedAt`, `QueueEntry.finishedAt`, `WindowRun.id`, `WindowRun.trigger`, `WindowRun.startedBy`, `WindowRun.startedAt`, `WindowRun.finishedAt`, `WindowRun.installedCount`, `WindowRun.failedCount`, `WindowRun.skippedCount`, `WindowRun.restart`; exported names and omissions per `contracts/queue-api.md`; allow only the status transitions of `data-model.md`
- [X] T022 [US1] Add the entry store to `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java` (`plugin-catalog/entries.xml`, case-insensitive map by plugin id, `XmlFile` save) and first-enable seeding through the hook of T009 in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java`: one *Pinned* entry per installed plugin, source = the update-center site that currently offers it or none, attributed to the administrator (FR-002; depends on T020)
- [X] T023 [US1] Implement `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java`: store `plugin-catalog/queue.xml` with window runs; enqueue with the rule "at most one *Queued* entry per plugin and action, a repeat returns the existing one"; cancel by the queuing Steward or an administrator; cancel all queued actions of an entry (*Cancelled — entry removed*); exported API and ordering per `contracts/queue-api.md`; audit `action.queued`/`action.cancelled` (FR-043, FR-044, plan.md decisions 7 and 8; depends on T021)
- [X] T024 [US1] Add administrator entry management to `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`: `newEntry`, `createEntry`, `entry/{pluginId}/configure`, `configSubmit`, `doDelete`, all checked for Overall/Administer on the server (forms readable with Overall/SystemRead); removal cancels the entry's queued actions and uninstalls nothing; `LATEST` only from this path; audit `entry.added`/`entry.edited`/`entry.removed` (FR-005, FR-007; depends on T022, T023)
- [X] T025 [US1] Implement `core/src/main/java/jenkins/plugincatalog/VersionResolver.java`: from an entry and its source, return a version with address and checksums, or a refusal reason (no source, version not offered, outside policy, requires newer Jenkins, active security warning with advisory link); policies per research R6 using `hudson.util.VersionNumber`; warnings from `UpdateSiteWarningsConfiguration` respecting ignored ones; versions taken only from the entry's source; in this story the offered releases are the newest release of the source's verified `update-center.json` (FR-004, FR-014, FR-038; depends on T020)
- [X] T026 [US1] Implement `core/src/main/java/jenkins/plugincatalog/DependencyResolver.java` per FR-036 and research R6: required dependencies, optional ones only when installed and too old; a dependency with an entry resolves on that entry's source within its policy, otherwise fails the dependent naming the dependency and its policy; a dependency without an entry resolves on `UpdateCenter.ID_DEFAULT`, else on the dependent's source, and gets an entry with `CatalogEntry.dependencyOf` set and policy *Latest patch* with the installed version as baseline (plan.md decision 1); a warning on any dependency blocks the dependent. Must not call `UpdateSite.Plugin.getNeededDependencies()` (depends on T025)
- [X] T027 [P] [US1] Create the seam `core/src/main/java/jenkins/plugincatalog/RestartRequester.java` around `Jenkins.get().safeRestart(message)`: returns the value for `WindowRun.restart` (`REQUESTED`, or `NOT_SUPPORTED` on `RestartNotSupportedException`), replaceable in tests (FR-039, research R8)
- [X] T028 [US1] Implement `core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java`: single-flight run that refuses to start while the catalog is off, another run is active or the controller is quieting down; steps refresh sites, collect queued entries, resolve each with T025/T026, refuse artifacts without SHA-256/SHA-512, log `Downloading <plugin> <version> from <address>`, install through `UpdateCenter.InstallationJob` (`dynamicLoad=false`) as `ACL.SYSTEM2` with the artifact built as an `UpdateSite.Plugin` on the source site, record version, redacted address, SHA-256, status and reason per entry, isolate failures, complete *Already installed* when nothing is to do, then restart through `RestartRequester` only if something was installed; audit `window.started`/`window.finished` and `action.*` with `cause-user`; if `UpdateCenter.verifyChecksums` is not reachable from the package, widen only its visibility in `core/src/main/java/hudson/model/UpdateCenter.java` (FR-035, FR-037, FR-039, FR-040, FR-047, FR-048, research R7, R8; depends on T023, T026, T027)
- [X] T029 [US1] Add the schedule: field per `data-model.md` `CatalogSettings.maintenanceWindow` with `doCheckMaintenanceWindow` (reports the next due time) and audit `window.schedule.changed` in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` and its `config.jelly`/`help-maintenanceWindow.html`; create `core/src/main/java/jenkins/plugincatalog/MaintenanceWindowTrigger.java` (`PeriodicWork`, every minute, `CronTabList.check`, `next()` for "next window due", no catch-up of missed windows) (FR-034; depends on T028)
- [X] T030 [US1] Add the Steward and window actions to `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`: `entry/{pluginId}/install` and `upgrade` (Plugins/Install, entry must exist and have a usable source, queue attributed to the caller), `applyNow` (Overall/Administer, `409` if a run is active), and `queue/{id}/cancel` routing to `CatalogQueue` (FR-033, FR-034; depends on T024, T028)
- [X] T031 [US1] Add start-up reconciliation to `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java`: an entry left *Running* becomes *Installed* if the plugin manager reports its resolved version, otherwise *Failed* ("interrupted by restart"); an unfinished `WindowRun` is closed (research R8)
- [X] T032 [P] [US1] Create the catalog views: entries table with Install/Upgrade buttons, source or "source missing", next window due and **Apply now** in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`; `PluginCatalog/newEntry.jelly`; `CatalogEntry/configure.jelly`; their `.properties` files. Controls are rendered only for users who may use them (the server check of T024/T030 is the control)
- [X] T033 [P] [US1] Create the queue view `core/src/main/resources/jenkins/plugincatalog/CatalogQueue/index.jelly` and `index.properties` with the columns of FR-043, status labels (including *Cancelled — entry removed*, "restart required" when `WindowRun.restart` is `NOT_SUPPORTED`) and a Cancel button
- [X] T034 [US1] Add confirmation dialogs for **Apply now**, entry removal and cancel in `src/main/js/pages/plugin-catalog/index.js`, and table and status styles in `src/main/scss/pages/_plugin-catalog.scss`

**Checkpoint**: User Story 1 is functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

**Goal**: Any signed-in user files a request for a plugin from a registered site; two different reviewers approve; the plugin joins the catalog and is queued; the history can be exported.

**Independent Test**: A user with only Overall/Read files a request; two different Stewards approve; the catalog shows the new entry with policy *Latest patch* and the queue shows an install linked to the request (`quickstart.md` scenario 3).

### Tests for User Story 2

- [X] T035 [P] [US2] Unit test `core/src/test/java/jenkins/plugincatalog/PluginRequestTest.java` for the state machine of `data-model.md`: same user counts once; justification-only edit keeps approvals; edit of plugin, version, pin or source clears them and records `APPROVALS_CLEARED`; reject needs a comment; final states refuse edit, approve and reject; every edit records field, old and new value
- [X] T036 [P] [US2] Controller test `test/src/test/java/jenkins/plugincatalog/RequestFlowTest.java`: US2 scenarios 1 to 8 end to end; Steward-requester plus one other Steward approves; an approver who lost Plugins/Install or whose account is gone does not count at the moment of approval; anonymous with Overall/Read cannot file; removed requester leaves the request reviewable and not editable; existing entry keeps its policy and a version outside it yields a queue entry saying so; already installed version completes as *Already installed*; two pending requests for one plugin (FR-020, FR-025 to FR-030, edge cases)
- [X] T037 [P] [US2] Controller test `test/src/test/java/jenkins/plugincatalog/RequestExportTest.java`: `text/plain` attachment `plugin-request-{n}.txt` with requester, content, every edit, approval, rejection and comment with user and time, and outcome; allowed for Steward, administrator and auditor, `403` for others (FR-032, US2 scenario 9)
- [X] T038 [US2] Extend `test/src/test/java/jenkins/plugincatalog/PermissionMatrixTest.java` with the Requests table of `contracts/http-endpoints.md`, including edit by a non-requester and the `api/json` forms (FR-007)

### Implementation for User Story 2

- [X] T039 [P] [US2] Create `core/src/main/java/jenkins/plugincatalog/RequestEvent.java`; fields per `data-model.md`: `RequestEvent.at`, `RequestEvent.user`, `RequestEvent.type`, `RequestEvent.field`, `RequestEvent.oldValue`, `RequestEvent.newValue`, `RequestEvent.comment`
- [X] T040 [US2] Create `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` with one lock per request and the transitions of `data-model.md`; fields per `data-model.md`: `PluginRequest.number`, `PluginRequest.requester`, `PluginRequest.createdAt`, `PluginRequest.pluginId`, `PluginRequest.version`, `PluginRequest.pinRequested`, `PluginRequest.source`, `PluginRequest.justification`, `PluginRequest.approvals`, `PluginRequest.status`, `PluginRequest.decidedAt`, `PluginRequest.history`; approval validity (two distinct users who hold review rights now, checked with `User.impersonate2()` and `ACL.hasPermission2`) is recomputed inside the lock (FR-026 to FR-028, research R11; depends on T039)
- [X] T041 [US2] Implement `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`, bound at `/plugin-catalog/requests`: store `plugin-catalog/requests/<number>.xml` and `next-number`; list, `new`, `search` (plugins offered by registered, verified sites, with the sites offering each in site order), `create`, detail and `api/json`, `edit` (requester only, while *Pending*, account must exist); audit `request.filed`/`request.edited`/`request.approvals-cleared` (FR-020, FR-026, FR-027; depends on T040)
- [X] T042 [US2] Add the review data to `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`: for a request compute the version that would be installed, its dependencies, active warnings for the plugin and its dependencies, the source, already installed / already in catalog, and whether approval replaces a build supplied from a different source, using `VersionResolver` and `DependencyResolver` without side effects (FR-025)
- [X] T043 [US2] Add `approve` and `reject` to `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java` (Plugins/Install or Overall/Administer; `409` if not *Pending*) and the approval effect in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`: create the entry with the reviewed source, policy *Latest patch* with the approved version as baseline or *Pinned* if `PluginRequest.pinRequested`, never `LATEST`, `CatalogEntry.requestNumber` set; for an existing entry leave the policy untouched; queue an `INSTALL` linked to the request with the requested version; audit `request.approval`/`request.approved`/`request.rejected` and `entry.added` (FR-028, FR-030; depends on T041, T042)
- [X] T044 [US2] Add `export` to `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`: plain-text attachment per `contracts/http-endpoints.md` for Plugins/Install, Overall/Administer and Overall/SystemRead, content through `Redactor` (FR-032, plan.md decision 3)
- [X] T045 [P] [US2] Create the request views `core/src/main/resources/jenkins/plugincatalog/CatalogRequests/index.jelly`, `CatalogRequests/new.jelly` and `PluginRequest/index.jelly` with `.properties` files: review data of T042, approvals, history, "changed after earlier approvals" notice, edit form for the requester, Approve/Reject (comment field required) and Export controls for those who may use them; justification and comments rendered escaped
- [X] T046 [US2] Add the plugin search of the request form (query `/plugin-catalog/requests/search`, choose plugin, version and proposed source) to `src/main/js/pages/plugin-catalog/index.js` and request styles to `src/main/scss/pages/_plugin-catalog.scss`
- [X] T047 [US2] Link requests from the other pages: request column in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly` and `CatalogQueue/index.jelly`, and a **Request a plugin** button for signed-in users

**Checkpoint**: User Stories 1 and 2 both work

---

## Phase 5: User Story 3 - An approved plugin stays patched without a new request (Priority: P2)

**Goal**: Installed plugins whose entry is *Latest patch* or *Latest* are upgraded by the window without a request; versions with an active warning are skipped with a link to the advisory; pinned plugins never move.

**Independent Test**: With an entry at *Latest patch* and 3.4 installed, publish 3.4.1 and run a window: installed. Publish 3.5: not installed. Mark 3.4.2 with an active warning: skipped with the advisory link (`quickstart.md` scenario 4).

### Tests for User Story 3

- [X] T048 [P] [US3] Controller test `test/src/test/java/jenkins/plugincatalog/AutomaticUpgradeTest.java`: US3 scenarios 1 to 4; the automatic queue entry has `queuedBy` `maintenance-window` and `causeEntry`; a skipped action has status *Skipped — security warning* and the advisory link and does not fall back to an older version; an entry for a plugin that is not installed is not installed automatically; nothing to upgrade means no restart
- [X] T049 [P] [US3] Unit test `core/src/test/java/jenkins/plugincatalog/SiteVersionIndexTest.java`: reads all releases of one plugin from a large index without loading the whole file, rejects an index that does not verify, a site without index offers only its newest release
- [X] T050 [US3] Extend `core/src/test/java/jenkins/plugincatalog/VersionResolverTest.java` with multi-release sources: *Latest patch* picks the newest release of the baseline's major.minor, a *Pinned* older release resolves when the index lists it and fails with "version not offered by source" when it does not

### Implementation for User Story 3

- [X] T051 [US3] Implement `core/src/main/java/jenkins/plugincatalog/SiteVersionIndex.java`: fetch `plugin-versions.json` at the sibling address of a site's metadata through the proxy settings, accept it only if it verifies with the same validator as the site, store it under `plugin-catalog/cache/<site-id>/`, read per plugin on demand (address, SHA-256, required Jenkins version, dependencies per release) (research R6, FR-048)
- [X] T052 [US3] Use `SiteVersionIndex` in `core/src/main/java/jenkins/plugincatalog/VersionResolver.java`: offered releases are the index's releases plus the newest release of `update-center.json` (depends on T051)
- [X] T053 [US3] Add automatic upgrades to `core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java`: refresh each source's version index with the site refresh; for every installed plugin whose entry is `LATEST_PATCH` or `LATEST` and that has no queued action, create an `UPGRADE` entry when the resolver selects a newer version, with `QueueEntry.queuedBy` `maintenance-window` and `QueueEntry.causeEntry`; record a warning refusal as *Skipped — security warning* with `QueueEntry.advisoryUrl`, at most once per plugin and version; audit with `cause-entry` (FR-035, FR-038; depends on T052)
- [X] T054 [P] [US3] Show the advisory link for skipped actions and the automatic attribution (window run and entry) in `core/src/main/resources/jenkins/plugincatalog/CatalogQueue/index.jelly`, and the policy with its baseline major.minor in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`

**Checkpoint**: User Stories 1 to 3 work

---

## Phase 6: User Story 4 - A team's private update site supplies in-house plugins and in-house builds (Priority: P2)

**Goal**: A Steward registers a private site with its own certificate and optional token; its plugins can be requested and installed; an in-house build of a public plugin replaces the public one only through an approved request or an administrator's edit; the token never appears anywhere.

**Independent Test**: A Steward registers a signed test site offering an internal-only plugin and a patched build of a public plugin. The internal plugin can be requested, approved and installed. The public plugin keeps coming from the Jenkins project's site until an approved request changes its entry's source; then the patched build is installed and a later patched version is picked up at the next window (`quickstart.md` scenario 5).

### Tests for User Story 4

- [X] T055 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/PrivateSiteSignatureTest.java`: metadata signed by the registered certificate is accepted; wrong certificate, unsigned or tampered metadata gives a visible failure and the site supplies nothing (no stale data, absent from request search); a certificate registered for one site is not trusted for another site or for the default site; with signature checking disabled controller-wide the Sites page and **Test connection** say so; **Test connection** returns only count, signature result and error category (FR-011, FR-017, US4 scenarios 1 and 2)
- [X] T056 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/PrivateSiteIsolationTest.java`: before and after registering, reordering and deleting a private site that lists an installed public plugin, `UpdateCenter.getSites()`, `getPlugin`, `getUpdates`, `getAvailables`, `/manage/pluginManager/` pages, `/manage/updateCenter/api/json` and `site/*/api/json` are identical; every entry's source and installed build are unchanged after a window (FR-016, SC-011, US4 scenario 3)
- [X] T057 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/TokenSecrecyTest.java`: token requires an `https` address; after successful and failing metadata refreshes and downloads (HTTP 403, redirect, checksum failure) the token value and its parameter are absent from every catalog page and `api/json` for owner, administrator and auditor, from the queue, the request export, the system log, the audit log and the download-progress page; the form never pre-fills it; the token is sent only to the registered scheme, host and port, not to a redirect target or to a plugin file on another host (FR-012, FR-013, SC-009, US4 scenario 6)
- [X] T058 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/SourceSwitchTest.java`: US4 scenarios 4, 5 and 8; the request page states the replacement; after two approvals the entry's source is the private site and the window installs its build even if not newer; a later in-house version is installed under *Latest patch*; site order only changes the proposed source; an administrator's source edit shows the same notice; deleting the site leaves plugins installed and entries "source missing" and not installable (FR-014 to FR-016, FR-018)
- [X] T059 [US4] Extend `test/src/test/java/jenkins/plugincatalog/PermissionMatrixTest.java` with the Sites table of `contracts/http-endpoints.md`: another Steward cannot edit, delete, move or test a site they do not own, owner and administrator can, convert is administrator-only (FR-018, US4 scenario 7)
- [X] T060 [P] [US4] Vitest test `src/test/js/plugin-catalog.test.js` for the site reorder helper: Move up/Move down compute the same target position as drag-and-drop and are disabled at the ends

### Implementation for User Story 4

- [X] T061 [P] [US4] Implement `core/src/main/java/jenkins/plugincatalog/PinnedCertificateSignatureValidator.java`: `JSONSignatureValidator` subclass whose `loadTrustAnchors` returns only the site's registered certificate (research R4)
- [X] T062 [P] [US4] Implement `core/src/main/java/jenkins/plugincatalog/TokenConnection.java`: delegating `HttpURLConnection` that adds the token parameter only when scheme, host and port equal the site's registered address, never follows redirects automatically (at most five followed manually, token re-added only for the site's own host), reports the address without the token from `getURL()`, and rethrows I/O failures with sanitised messages; uses the proxy settings (FR-012, FR-013, FR-048, research R5)
- [X] T063 [US4] Implement `core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java` extending `hudson.model.UpdateSite`, never added to `UpdateCenter.getSites()`; fields per `data-model.md`: `PrivateSite.id`, `PrivateSite.displayName`, `PrivateSite.url`, `PrivateSite.certificate`, `PrivateSite.token`, `PrivateSite.tokenParameter`, `PrivateSite.owner`, `PrivateSite.createdAt`, `PrivateSite.convertedFrom`, `PrivateSite.lastCheck`; overrides `getJsonSignatureValidator`, `connect` and `updateDirectlyNow`; on a failed verification drops cached data and its data file and records the failure; registers its token and parameter name with `Redactor`; no `@Exported` getter for the token (FR-010 to FR-013, research R3, R4; depends on T061, T062)
- [X] T064 [US4] Implement `core/src/main/java/jenkins/plugincatalog/CatalogSites.java`, bound at `/plugin-catalog/sites`: store `plugin-catalog/sites.xml` (ordered list); list and `api/json` (private sites first, then update-center sites in their order; token shown as set yes/no only); `create` (Plugins/Install, owner = caller), `configSubmit` and `doDelete` (owner or administrator; empty token field keeps the token, "remove token" clears it; changing `PrivateSite.url` or `PrivateSite.certificate` invalidates cached metadata), `move`, `test` and `testNew` (count, signature result, error category only), `convert` (administrator; original site untouched; certificate optional for converted sites); a daily `PeriodicWork` refresh; banner state when `DownloadService.signatureCheck` is off; audit `site.*`. No operation here writes any `CatalogEntry.source` (FR-010, FR-015 to FR-019; depends on T063)
- [X] T065 [US4] Make private sites usable as sources: resolve `SourceRef.siteId` to private or update-center sites and report a missing one in `core/src/main/java/jenkins/plugincatalog/SourceRef.java`; include verified private sites in the request search and propose the source by site order in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`; refresh private sites and their version index in `core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java` and download their artifacts through `PrivateUpdateSite.connect` so that failure messages are sanitised (FR-015, FR-035; depends on T064)
- [X] T066 [US4] Implement source switching: field per `data-model.md` `CatalogEntry.sourceSwitchPending` in `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java`; on approval of a request naming a different source for an existing entry change only that entry's source and set the flag, and set it on an administrator's source edit, in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`; while the flag is set `core/src/main/java/jenkins/plugincatalog/VersionResolver.java` allows a version that is not newer and `MaintenanceWindow.java` clears it after the install; an entry with a missing source is refused for install, upgrade and rollback (FR-014, FR-018, FR-030; depends on T065)
- [X] T067 [P] [US4] Create the site views `core/src/main/resources/jenkins/plugincatalog/CatalogSites/index.jelly`, `CatalogSites/new.jelly` and `PrivateUpdateSite/configure.jelly` with `.properties` and help files: ordered list with last check result, signature-check banner, password field that is never pre-filled, **Test connection**, **Manage as private site** for existing custom sites, drag handle plus **Move up**/**Move down** buttons that submit `move` (FR-015, FR-049)
- [X] T068 [US4] Add the replacement notice ("replaces the build currently supplied by …") and the "source missing" state to `core/src/main/resources/jenkins/plugincatalog/PluginRequest/index.jelly`, `CatalogEntry/configure.jelly` and `PluginCatalog/index.jelly` (FR-016, FR-018, FR-025)
- [X] T069 [US4] Add site reordering (reusing `src/main/js/sortable-drag-drop.js` plus the keyboard buttons, both posting `move`) and the **Test connection** result display to `src/main/js/pages/plugin-catalog/index.js`, with the reorder helper exported for T060

**Checkpoint**: User Stories 1 to 4 work

---

## Phase 7: User Story 5 - A developer requests a plugin by pasting a vendor's link (Priority: P3)

**Goal**: A request can carry a link to a plugin file or update-site file; the controller fetches it under strict address, time and size limits, shows reviewers what it is, and later installs exactly the previewed file.

**Independent Test**: A link to a valid plugin file shows its details. A link returning a login page shows status, content type and the first part of the page as plain text. Approve the first request and replace the file behind the link before the window: the install is refused (`quickstart.md` scenario 6).

### Tests for User Story 5

- [X] T070 [P] [US5] Unit test `core/src/test/java/jenkins/plugincatalog/AddressPolicyTest.java`: loopback, wildcard, link-local (`169.254.169.254`, `fe80::/10`), multicast, local interface addresses and the Jenkins root URL host always refused, also when on the allow-list; RFC 1918, `100.64.0.0/10` and `fc00::/7` refused unless the host (or `host:port`) is allowed; IPv4-mapped and IPv4-compatible IPv6 unwrapped; a host resolving to several addresses is refused if any is refused; non-web schemes, missing host and user-info refused (FR-023, research R10)
- [X] T071 [P] [US5] Unit test `core/src/test/java/jenkins/plugincatalog/PluginFileInspectorTest.java`: plugin file gives id, version, required Jenkins version, dependencies, size and SHA-256 with a bounded manifest read; update-site JSON and JSONP recognised and listed; a listing without SHA-256 fails; other content gives an excerpt of at most 2 KB with control characters removed
- [X] T072 [P] [US5] Controller test `test/src/test/java/jenkins/plugincatalog/LinkPreviewTest.java` using the test-only resolver seam: US5 scenarios 1 to 5 and 7; redirect to a refused address fetches nothing from it and yields no excerpt; more than five redirects fail; no cookie, `Authorization`, token or session data is sent; result within 20 seconds for a server that never answers and for one that streams more than 5 MB without `Content-Length`; markup in the excerpt appears as text in the page source; excerpt absent from page and `api/json` for a user who is not requester, Steward, administrator or auditor; link with user-info refused when filing and when editing; a failed or missing preview cannot be approved (`409`); editing the link refetches and clears approvals; at most two previews at a time and one per user (FR-021 to FR-024, FR-029, SC-007)
- [X] T073 [P] [US5] Controller test `test/src/test/java/jenkins/plugincatalog/LinkInstallTest.java`: approval creates a *Pinned* entry with a `LINK` source; the window installs the file when its SHA-256 equals the previewed one; a changed file gives *Failed* with "file no longer matches what was approved" and installs nothing; the install-time fetch applies the same address rules (FR-031, US5 scenario 6)
- [X] T074 [US5] Extend `test/src/test/java/jenkins/plugincatalog/PermissionMatrixTest.java` with `choosePlugin` and `refreshPreview` (requester only) and the allow-list setting (administrator only) (FR-007)

### Implementation for User Story 5

- [X] T075 [P] [US5] Implement `core/src/main/java/jenkins/plugincatalog/AddressPolicy.java` per research R10 with the package-private resolver/classifier seam that is honoured only when `hudson.Main.isUnitTest` is true (FR-023, plan.md decision 2)
- [X] T076 [P] [US5] Implement `core/src/main/java/jenkins/plugincatalog/PluginFileInspector.java`: bounded read of `META-INF/MANIFEST.MF`, SHA-256 of the whole file, recognition of update-site JSON/JSONP (`updateCenterVersion`), plain-text excerpt builder (research R10)
- [X] T077 [P] [US5] Create `core/src/main/java/jenkins/plugincatalog/LinkPreview.java`; fields per `data-model.md`: `LinkPreview.state`, `LinkPreview.fetchedAt`, `LinkPreview.pluginId`, `LinkPreview.version`, `LinkPreview.requiredCore`, `LinkPreview.dependencies`, `LinkPreview.size`, `LinkPreview.sha256`, `LinkPreview.fileUrl`, `LinkPreview.failureKind`, `LinkPreview.httpStatus`, `LinkPreview.contentType`, `LinkPreview.excerpt`; the excerpt getter takes the viewer into account so that it cannot be exported to users without the right of FR-024
- [X] T078 [US5] Add the allow-list: field per `data-model.md` `CatalogSettings.allowedInternalHosts` in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` with its text area in `PluginCatalogConfiguration/config.jelly`, `help-allowedInternalHosts.html` and audit `link.allowlist.changed` (FR-023)
- [X] T079 [US5] Implement `core/src/main/java/jenkins/plugincatalog/LinkFetcher.java`, the only code that connects to a requester-supplied address: `AddressPolicy` on every resolved address of every hop immediately before connecting, manual redirects (at most five), only `User-Agent` and `Accept` sent, proxy settings, overall 20-second deadline on a bounded executor, 5 MB counted while streaming, refusal when `networkaddress.cache.ttl` is `0` for host names, "address not allowed" with no content for refused targets (FR-022, FR-023, FR-048, research R10; depends on T075, T078)
- [X] T080 [US5] Implement `core/src/main/java/jenkins/plugincatalog/LinkPreviewService.java`: asynchronous previews (state `FETCHING` until done), at most two at a time and one per user, result stored on the request with a `PREVIEW_UPDATED` event, plugin choice for update-site files (depends on T076, T077, T079)
- [X] T081 [US5] Add link requests to `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` and `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`; fields per `data-model.md`: `PluginRequest.link`, `PluginRequest.chosenPlugin`, `PluginRequest.preview`; `create` and `edit` accept a link (refusing user-info and non-web schemes), start the preview and clear approvals on a link change; `choosePlugin`, `refreshPreview`; `approve` answers `409` unless `LinkPreview.state` is `OK`; `PluginRequest.pinRequested` is forced for link requests; excerpt omitted from page and API per FR-024 (FR-020, FR-021, FR-026, FR-027, FR-029; depends on T080)
- [X] T082 [US5] Implement link-sourced installs: `core/src/main/java/jenkins/plugincatalog/LinkUpdateSite.java` whose `connect`/`preValidate` go through `LinkFetcher`; on approval create a *Pinned* entry with a `LINK` `SourceRef` in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`; resolve it in `VersionResolver.java` to `LinkPreview.fileUrl` and `LinkPreview.sha256`; in `MaintenanceWindow.java` refuse the install with "file no longer matches what was approved" when the downloaded file's SHA-256 differs (FR-014, FR-031, FR-037, research R7; depends on T081)
- [X] T083 [P] [US5] Add the link field, the preview panel (details, or status, content type and excerpt inside an escaped `<pre>`; timeout, size-limit and "address not allowed" messages), the plugin chooser and a refresh button to `core/src/main/resources/jenkins/plugincatalog/CatalogRequests/new.jelly` and `PluginRequest/index.jelly`
- [X] T084 [US5] Add preview polling while a preview is *Fetching* to `src/main/js/pages/plugin-catalog/index.js`; the excerpt is inserted with `textContent`, never as HTML

**Checkpoint**: User Stories 1 to 5 work

---

## Phase 8: User Story 6 - A Steward rolls back a bad upgrade (Priority: P3)

**Goal**: A Steward restores the previous version of a catalog plugin at the next window or immediately, and later windows do not put the bad version back.

**Independent Test**: Upgrade a catalog plugin through a window, click **Roll back now** as a Steward: after a safe restart the previous version runs; the next window does not reinstall the version that was rolled back (`quickstart.md` scenario 7).

### Tests for User Story 6

- [X] T085 [P] [US6] Controller test `test/src/test/java/jenkins/plugincatalog/RollbackTest.java`: US6 scenarios 1 to 6; **Roll back now** runs only that rollback and requests a restart; a kept backup whose SHA-256 is unknown or different is not restored and the Steward must choose a listed version; a chosen version is downloaded and verified like an install; a target with an active warning is refused with the advisory link; after rolling back from B to A, windows do not reinstall B, a version newer than B or an explicit **Upgrade** resumes upgrades; rollback of a plugin without an entry or with a missing source is refused (FR-041, FR-042)
- [X] T086 [US6] Extend `core/src/test/java/jenkins/plugincatalog/VersionResolverTest.java` (automatic upgrades skip the held-back version and anything older; an explicit upgrade ignores the hold) and `test/src/test/java/jenkins/plugincatalog/PermissionMatrixTest.java` (`rollback`, `rollbackNow`, `rollbackVersions`)

### Implementation for User Story 6

- [X] T087 [US6] Add the rollback hold: field per `data-model.md` `CatalogEntry.heldBackVersion` in `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java`; `core/src/main/java/jenkins/plugincatalog/VersionResolver.java` skips it and anything older for automatic upgrades and offers the list of older releases of the entry's source as rollback targets (FR-042, research R6)
- [X] T088 [US6] Execute rollbacks in `core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java`: restore the kept backup through `UpdateCenter.PluginDowngradeJob` only if its SHA-256 equals the one in catalog history or in the source's version index, otherwise install the chosen older release as a verified download; apply the warning check to the target; set `CatalogEntry.heldBackVersion` to the version rolled back from; add a run with `WindowRun.trigger` `ROLLBACK_NOW` that processes only the given queue entry and then restarts (FR-037, FR-038, FR-041, plan.md decision 6; depends on T087)
- [X] T089 [US6] Add `entry/{pluginId}/rollback`, `rollbackNow` and `rollbackVersions` to `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java` (Plugins/Install; entry must exist with a usable source; `version` required when no usable backup; refused with advisory link when the target has an active warning), and make `upgrade` clear `CatalogEntry.heldBackVersion` (FR-041, FR-042; depends on T088)
- [X] T090 [P] [US6] Create the rollback dialog `core/src/main/resources/jenkins/plugincatalog/CatalogEntry/rollback.jelly` with `.properties` (previous version or version chooser, **Roll back** and **Roll back now**), add the Roll back button and the held-back version to `PluginCatalog/index.jelly`
- [X] T091 [US6] Open the rollback dialog, load `rollbackVersions` and confirm **Roll back now** (it restarts the controller) in `src/main/js/pages/plugin-catalog/index.js`

**Checkpoint**: User Stories 1 to 6 work

---

## Phase 9: User Story 7 - An auditor reviews what happened (Priority: P3)

**Goal**: A user with Overall/SystemRead reads every catalog page without being able to change anything and finds every action, with user and time, in the queue, the history and the audit log; history is kept for 400 days.

**Independent Test**: After running Stories 1 to 6, a user holding only Overall/Read and Overall/SystemRead can open every catalog page, cannot change anything, finds every action in the queue, history and audit log with user and time, and finds no access token anywhere (`quickstart.md` scenario 8).

### Tests for User Story 7

- [X] T092 [P] [US7] Controller test `test/src/test/java/jenkins/plugincatalog/AuditorReadOnlyTest.java`: `auditor` can open every `GET` path of `contracts/http-endpoints.md` including the entry and site forms and the request export; every `POST` path answers `403` and changes nothing; no page or `api/json` shows a token or a pre-filled token field (FR-008, US7 scenario 1)
- [X] T093 [P] [US7] Controller test `test/src/test/java/jenkins/plugincatalog/AuditTrailTest.java`: a scripted run through enable, entry add/edit/remove, request file/edit/approve/reject, site add/edit/move/delete/convert, allow-list and schedule change, queue, cancel, window, install, upgrade, skip, failure and rollback produces every event of `contracts/audit-log.md` with actor and time; window actions carry `window` and `cause-user` or `cause-entry`; no justification, comment, note, excerpt, certificate or token is in the file (FR-046, US7 scenario 4)
- [X] T094 [P] [US7] Controller test `test/src/test/java/jenkins/plugincatalog/HistoryRetentionTest.java`: a completed action older than 400 days is removed and absent from the page and the API, a younger one and every unfinished one stay (FR-045, US7 scenario 3)

### Implementation for User Story 7

- [X] T095 [US7] Add history to `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java`: `/plugin-catalog/history/` with completed actions and window runs, and a daily `PeriodicWork` that removes entries with a final status older than 400 days (constant, not a setting) and window runs with no remaining entries (FR-045, research R9)
- [X] T096 [P] [US7] Create `core/src/main/resources/jenkins/plugincatalog/CatalogQueue/history.jelly` with `.properties`: actions with all columns of FR-043 and window runs (trigger, started by, start, finish, counts, restart)
- [X] T097 [US7] Close the gaps found by T092 and T093: read-only rendering of forms for Overall/SystemRead in `core/src/main/resources/jenkins/plugincatalog/CatalogEntry/configure.jelly` and `PrivateUpdateSite/configure.jelly`, catalog pages readable to auditors while the catalog is off, and any missing permission check or audit event in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`, `CatalogRequests.java`, `CatalogSites.java` and `CatalogQueue.java` (FR-007, FR-008, FR-046)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T098 [P] Controller test `test/src/test/java/jenkins/plugincatalog/CatalogOffTest.java`: after use, turning the catalog off keeps queued actions queued, starts no window, answers `409` on every action of `contracts/http-endpoints.md`, hides the side-panel link from users without Overall/Administer or Overall/SystemRead; turning it on again keeps entries and resumes (FR-001, edge case "Catalog turned off")
- [X] T099 [P] Localisation pass over `core/src/main/resources/jenkins/plugincatalog/`: no literal user-visible text in any `.jelly` file or Java class, status and reason codes of `QueueEntry.reason` resolved through `Messages.properties`, help files present for every settings and site field (FR-050)
- [X] T100 Accessibility pass over the views in `core/src/main/resources/jenkins/plugincatalog/` and `src/main/js/pages/plugin-catalog/index.js` against WCAG 2.1 AA: labels, table headers, focus order and return in dialogs, status not conveyed by colour alone, announced results for **Test connection** and previews, site reordering fully operable by keyboard (FR-049, SC-012)
- [X] T101 [P] Controller test `test/src/test/java/jenkins/plugincatalog/WindowScaleTest.java`: a window with 40 queued actions against `SignedTestUpdateSite` completes without holding site indexes in memory and renders the queue and history pages with several thousand history entries (SC-006, plan.md Scale/Scope)
- [X] T102 Run the regression suite for existing plugin management unchanged, `mvn -pl test test -Dtest='PluginManagerTest,UpdateCenter*Test,UpdateSiteTest'`, with no edit to any of those tests, and confirm that the only change outside `jenkins.plugincatalog` in `core/src/main/java` is the optional visibility change in `core/src/main/java/hudson/model/UpdateCenter.java` (SC-011)
- [X] T103 Run `mvn spotless:apply`, `mvn -pl core test -Dtest='jenkins.plugincatalog.*Test'`, `mvn -pl test test -Dtest='jenkins.plugincatalog.*Test'`, `yarn lint` and `yarn test` from the repository root and fix what they report (`quickstart.md`, Automated checks)
- [X] T104 Walk through manual scenarios 1 to 9 of `specs/001-plugin-catalog/quickstart.md` on a development controller (`mvn -pl war hpi:run`) and fix deviations — done without a browser: scenarios 1, 2, 7, 8 and 9 driven over HTTP against a real controller started from `war/target/jenkins.war` (real downloads from the Jenkins project's site, real restarts, upgrade and rollback from the kept backup); scenarios 3 to 6 exercised through the controller tests only. Deviations found and fixed: rollback dialog unreachable, history page refused while the catalog is off, version index of the Jenkins project's site rejected (`DocumentOrderSignature`). A click-through in a browser is still to be done by a person
- [X] T105 Write up for the security team, in the pull request description, the residual risks that research.md marks **Confirm** (DNS rebinding mitigation in `core/src/main/java/jenkins/plugincatalog/LinkFetcher.java`, allow-list scope, token as request parameter) and the open points 1 to 5 at the end of `specs/001-plugin-catalog/research.md` — no pull request is opened in this step; the write-up was handed over as text with the implementation report, to be pasted into the pull request description. The security team has not reviewed it yet

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 9)**: all depend on Foundational; see below for dependencies between stories
- **Polish (Phase 10)**: depends on the stories that are to be delivered

### User Story Dependencies

```text
Foundational ──> US1 ──┬──> US2 ──┬──> US4 (source switch by request)
                       │          └──> US5 (link requests)
                       ├──> US3 ──┬──> US4 (version index for private sites)
                       │          └──> US6 (hold only matters with automatic upgrades; rollback targets need the index)
                       └──> US6
US1 … US6 ──> US7 (reads the records the other stories produce)
```

- **US1 (P1)**: needs only the foundation. Everything else builds on its entries, queue and window.
- **US2 (P1)**: needs US1 (entry creation and queueing on approval). Testable with update-center sites only.
- **US3 (P2)**: needs US1. Independent of US2.
- **US4 (P2)**: needs US1; needs US2 for requests that choose a private site and US3 for older in-house versions. Site registration, signature, isolation and token secrecy (T055 to T057, T061 to T064, T067) need only US1.
- **US5 (P3)**: needs US2. Independent of US3, US4 and US6.
- **US6 (P3)**: needs US1 and US3. Independent of US2, US4 and US5; plan.md suggests building it before US5.
- **US7 (P3)**: history and retention (T094 to T096) need only US1; the read-only and audit-trail checks (T092, T093, T097) cover whichever stories are present and are complete once US1 to US6 are.

### Within Each User Story

- Tests are listed first and must pass before the checkpoint
- Entities before stores and services; services before endpoints; endpoints before views and JavaScript
- Tasks that name the same file run in ID order (`PluginCatalog.java`, `CatalogRequests.java`, `MaintenanceWindow.java`, `VersionResolver.java`, `PermissionMatrixTest.java`, `VersionResolverTest.java`, `index.js` and the shared `.jelly` files are touched by several tasks)

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: T004, T005, T006 and T008 in parallel; T009 → T010 → T011/T012 → T013 in sequence
- In every story, the test tasks marked [P] can be written in parallel with each other and with the entity tasks
- After US1: US2 and US3 can be built in parallel by different people; after US2 and US3: US4, US5 and US6 can be built in parallel if changes to the shared files listed above are coordinated
- Views marked [P] (T032, T033, T045, T054, T067, T083, T090, T096) can be built alongside the Java work of their story once the endpoints' contracts are fixed

---

## Parallel Example: User Story 1

```bash
# Tests of User Story 1, all in different files:
Task: "Unit test core/src/test/java/jenkins/plugincatalog/VersionResolverTest.java"
Task: "Unit test core/src/test/java/jenkins/plugincatalog/MaintenanceWindowTriggerTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/CatalogSeedingTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/PermissionMatrixTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/MaintenanceWindowTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/QueueApiTest.java"

# Entities and the restart seam:
Task: "Create core/src/main/java/jenkins/plugincatalog/CatalogEntry.java"
Task: "Create core/src/main/java/jenkins/plugincatalog/QueueEntry.java and WindowRun.java"
Task: "Create core/src/main/java/jenkins/plugincatalog/RestartRequester.java"

# Views, once T024 and T030 fix the actions:
Task: "Catalog views in core/src/main/resources/jenkins/plugincatalog/PluginCatalog/ and CatalogEntry/"
Task: "Queue view core/src/main/resources/jenkins/plugincatalog/CatalogQueue/index.jelly"
```

## Parallel Example: User Story 2

```bash
Task: "Unit test core/src/test/java/jenkins/plugincatalog/PluginRequestTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/RequestFlowTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/RequestExportTest.java"
Task: "Create core/src/main/java/jenkins/plugincatalog/RequestEvent.java"
Task: "Request views in core/src/main/resources/jenkins/plugincatalog/CatalogRequests/ and PluginRequest/"
```

## Parallel Example: User Story 3

```bash
Task: "Controller test test/src/test/java/jenkins/plugincatalog/AutomaticUpgradeTest.java"
Task: "Unit test core/src/test/java/jenkins/plugincatalog/SiteVersionIndexTest.java"
Task: "Advisory link and attribution in CatalogQueue/index.jelly and PluginCatalog/index.jelly"
```

## Parallel Example: User Story 4

```bash
Task: "Controller test test/src/test/java/jenkins/plugincatalog/PrivateSiteSignatureTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/PrivateSiteIsolationTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/TokenSecrecyTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/SourceSwitchTest.java"
Task: "Vitest test src/test/js/plugin-catalog.test.js"
Task: "Implement core/src/main/java/jenkins/plugincatalog/PinnedCertificateSignatureValidator.java"
Task: "Implement core/src/main/java/jenkins/plugincatalog/TokenConnection.java"
Task: "Site views in core/src/main/resources/jenkins/plugincatalog/CatalogSites/ and PrivateUpdateSite/"
```

## Parallel Example: User Story 5

```bash
Task: "Unit test core/src/test/java/jenkins/plugincatalog/AddressPolicyTest.java"
Task: "Unit test core/src/test/java/jenkins/plugincatalog/PluginFileInspectorTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/LinkPreviewTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/LinkInstallTest.java"
Task: "Implement core/src/main/java/jenkins/plugincatalog/AddressPolicy.java"
Task: "Implement core/src/main/java/jenkins/plugincatalog/PluginFileInspector.java"
Task: "Create core/src/main/java/jenkins/plugincatalog/LinkPreview.java"
```

## Parallel Example: User Story 6

```bash
Task: "Controller test test/src/test/java/jenkins/plugincatalog/RollbackTest.java"
Task: "Rollback dialog core/src/main/resources/jenkins/plugincatalog/CatalogEntry/rollback.jelly"
```

## Parallel Example: User Story 7

```bash
Task: "Controller test test/src/test/java/jenkins/plugincatalog/AuditorReadOnlyTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/AuditTrailTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/HistoryRetentionTest.java"
Task: "History view core/src/main/resources/jenkins/plugincatalog/CatalogQueue/history.jelly"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `quickstart.md` scenarios 1, 2 and 9; T013 and T014 to T019 pass
5. Demo: an administrator curates entries, a Steward installs at the window

US1 alone removes the administrator from routine installs of plugins already in the catalog. The feature's headline (no ticket, two-person approval) arrives with US2, so the first release candidate is US1 + US2.

### Incremental Delivery

1. Setup + Foundational → permission, settings, empty catalog page
2. US1 → catalog, queue, window (MVP)
3. US2 → requests and approvals (first release candidate)
4. US3 → automatic patch upgrades
5. US4 → private sites and in-house builds
6. US6 → rollback (plan.md's order), then US5 → link requests, the highest-risk part, after the security team has seen T105's points
7. US7 → history, retention, auditor pass
8. Polish → off-state, localisation, accessibility, scale, regression, quickstart

Each step leaves the existing **Manage Jenkins → Plugins** screens unchanged; T056 and T102 guard that.

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Developer A: US1 Java (T020 to T031); Developer B: US1 tests and views (T014 to T019, T032 to T034)
3. After US1: Developer A on US2, Developer B on US3
4. After US2 and US3: US4, US5 and US6 by three developers, with one owner for each shared file (`PluginCatalog.java`, `MaintenanceWindow.java`, `VersionResolver.java`, `CatalogRequests.java`, `index.js`)
5. US7 and Polish together

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- The permission checks, the redaction and the address rules are requirements of the tasks that add an endpoint, an output or a fetch, not items for the polish phase; T092, T093, T057 and T072 only confirm them
- `LATEST` policy and any change of `CatalogEntry.policy` or `CatalogEntry.source` outside an approved request stay administrator-only in every story (SC-004)
- Commit after each task or logical group; stop at any checkpoint to validate the story
- The constitution (`.specify/memory/constitution.md`) is still the unfilled template and adds no gates; plan.md's working gates apply
