---

description: "Task list for implementing the Plugin Catalog & Self-Service Plugin Requests feature"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but the plan makes automated coverage a gate (G8) and research R20 names the security regression suites as deliverables, so every story has test tasks. They are listed before the implementation tasks of their story; write them first where practical.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing multi-module Maven web application; paths are relative to the repository root.

- Production Java: `core/src/main/java/jenkins/plugincatalog/` (abbreviated below as `…/plugincatalog/` only inside prose, never in a task's file path)
- Views and strings: `core/src/main/resources/jenkins/plugincatalog/`
- Unit tests (no controller): `core/src/test/java/jenkins/plugincatalog/`
- Controller tests (`@WithJenkins`): `test/src/test/java/jenkins/plugincatalog/`, fixtures in `test/src/test/resources/jenkins/plugincatalog/`
- Front end: `src/main/js/pages/plugin-catalog/`, `src/main/scss/pages/_plugin-catalog.scss`, `webpack.config.js`

References used in task descriptions: `R<n>` = decision in research.md; `FR-…`/`SC-…`/`US<n>-<m>` = requirement, success criterion or acceptance scenario in spec.md; `data-model.md` `Entity.field` = the canonical definition of that field, including its constraints (tasks do not repeat them).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty package, string bundle and front-end entry that every later task adds to

- [X] T001 Create the package `jenkins.plugincatalog` with sub-packages `http` and `audit` (a `package-info.java` in each of `core/src/main/java/jenkins/plugincatalog/`, `core/src/main/java/jenkins/plugincatalog/http/`, `core/src/main/java/jenkins/plugincatalog/audit/`) and an empty `core/src/main/resources/jenkins/plugincatalog/Messages.properties` with the repository's licence header
- [X] T002 [P] Create the page script entry `src/main/js/pages/plugin-catalog/index.js` (empty module) and register it as `"pages/plugin-catalog"` in `webpack.config.js`; create `src/main/scss/pages/_plugin-catalog.scss` and include it from `src/main/scss/pages/_index.scss` (R19)
- [X] T003 [P] Build the shared test fixture `test/src/test/java/jenkins/plugincatalog/CatalogFixtureSite.java`: an in-test HTTP(S) server that serves `update-center.json` and `plugin-versions.json` signed with a generated test certificate, sample `.hpi` files with chosen ids/versions/dependencies/required core, a `warnings` block, and switches to re-sign with another certificate, drop the signature, change a file's bytes, redirect, and record every request it receives (path, query, headers); static fixtures go in `test/src/test/resources/jenkins/plugincatalog/` (R20, modelled on `test/src/test/java/hudson/model/UpdateSiteTest.java`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, on/off switch, root action, audit trail and URL redaction — everything every story relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement the value type `RedactedUrl` in `core/src/main/java/jenkins/plugincatalog/http/RedactedUrl.java`: strips user-info and a named token query parameter, is the only URL form with a display/`toString` and XStream representation (data-model.md "Value types", R4, FR-020)
- [X] T005 [P] Unit-test `RedactedUrl` in `core/src/test/java/jenkins/plugincatalog/http/RedactedUrlTest.java`: user-info, token parameter in any position and encoding, repeated parameters, non-default parameter names, malformed input
- [X] T006 [P] Implement `CatalogAudit` in `core/src/main/java/jenkins/plugincatalog/audit/CatalogAudit.java`: one JSON-lines record per event to logger `jenkins.plugincatalog.audit` and, through a handler attached at startup, to `$JENKINS_HOME/logs/plugin-catalog-audit.log`; record keys, encoding, truncation and the full event-name list exactly as in contracts/audit-log.md (R17, FR-052, FR-053); accepts locations only as `RedactedUrl`
- [X] T007 [P] Unit-test the audit encoder in `core/src/test/java/jenkins/plugincatalog/audit/CatalogAuditTest.java`: line breaks, control characters, `U+2028`/`U+2029`, quotes and 1,024-character truncation in user text never split or forge a record; actor `SYSTEM` / `actorType` `system`
- [X] T008 Implement the root action and permission in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`: `PermissionGroup` "Plugins" and `Permission` `INSTALL` with every property in contracts/permissions.md "New permission" (R15, FR-008, FR-011), registered early with an `@Initializer`; `RootAction` at `plugin-catalog` implementing `StaplerProxy` whose `getTarget()` answers 404 while the catalog is off and requires Overall/Read otherwise (R16, contracts/http-endpoints.md rule 1); shared helpers `checkInstall()`, `checkAdmin()`, `canViewAllRequests()` and `isSignatureCheckDisabled()` (R3); permission title and description strings in `core/src/main/resources/jenkins/plugincatalog/Messages.properties`
- [X] T009 Implement `PluginCatalogConfiguration` in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java`: `GlobalConfiguration` in the Security category with `@Symbol("pluginCatalog")` holding the settings defined in data-model.md `CatalogSettings.enabled`, `CatalogSettings.bootstrapped`, `CatalogSettings.maintenanceWindow`, `CatalogSettings.allowedSourceHosts` and `CatalogSettings.siteOrder` (at this stage the order contains only `UpdateCenter` site ids; apply the load-time normalisation the field defines); `getSitesInOrder()` / `getSite(String id)` lookups; one catalog-wide lock; audit `catalog.enabled` / `catalog.disabled`; `doCheckMaintenanceWindow` and `doCheckAllowedSourceHosts` as `@POST` Administer-only validators (R16, R18, FR-001, FR-039)
- [X] T010 Add the security-page section for `PluginCatalogConfiguration` in `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/config.jelly` with `help-enabled.html`, `help-maintenanceWindow.html` and `help-allowedSourceHosts.html` in the same directory (the allow-list help states what it can and cannot lift and the proxy limit of research O3)
- [X] T011 Add the page shell shared by all catalog pages: `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly` (layout, app bar, empty state) and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/tabs.jelly` (Catalog, Requests, Sites, Queue, History tabs using the Plugin Manager's components; R19, FR-057), loading the `pages/plugin-catalog` bundle without inline script
- [X] T012 Controller test `test/src/test/java/jenkins/plugincatalog/PluginCatalogFoundationTest.java`: catalog is off by default and everything under `/plugin-catalog/` is 404 for every persona; Plugins/Install is implied by Administer, neither implies nor is implied by Overall/Manage, and its description carries the trust warning (FR-008, FR-011); a user without Overall/Read is refused once the catalog is on (US4-7); only Administer can change the switch; `catalog.enabled` is audited with the acting user; settings survive a restart (FR-051)

**Checkpoint**: Foundation ready — the catalog can be switched on and shows an empty page; user stories can now begin

---

## Phase 3: User Story 1 - Curated catalog and delegated installs (Priority: P1) 🎯 MVP

**Goal**: Administrators curate entries with version policies; a Steward without Administer queues Install/Upgrade on an entry; **Apply now** installs it with checksum verification and a safe restart.

**Independent Test**: With the catalog on, an administrator adds an entry for a plugin that is not installed; a user holding only Overall/Read and Plugins/Install queues its install; after **Apply now** the plugin is installed at a version the entry's policy allows. The same Steward cannot install a plugin without an entry and cannot reach any Plugin Manager screen (quickstart scenarios 1 and 2).

### Tests for User Story 1

- [X] T013 [P] [US1] Unit-test policy resolution in `core/src/test/java/jenkins/plugincatalog/VersionPolicyResolverTest.java`: every rule of R9 in order — Pinned, Latest patch (including versions such as `760.v1` and fewer than two components), Latest, never older than installed, active warning, incompatible core, rollback hold with and without an explicit upgrade, version not offered
- [X] T014 [P] [US1] Unit-test dependency planning in `core/src/test/java/jenkins/plugincatalog/DependencyPlannerTest.java`: missing and too-old dependencies, optional-but-installed-too-old, source order of FR-037, pinned dependency blocks, dependency with a warning or newer core skips the whole action, new dependency entries (R10)
- [X] T015 [P] [US1] Controller test `test/src/test/java/jenkins/plugincatalog/CatalogEntriesTest.java`: bootstrap on first enable (US1-1, including a vulnerable installed plugin being flagged), off-then-on adds entries only for plugins without one, add/edit/remove by an administrator (US1-2, US1-5), removal cancels queued actions and leaves the plugin installed, only Administer may select `LATEST`, every administrator-only action refused for a Steward (US1-7), entries survive restart
- [X] T016 [P] [US1] Controller test `test/src/test/java/jenkins/plugincatalog/DelegatedInstallTest.java` using `CatalogFixtureSite` and `JenkinsSessionExtension`: Steward queues install (US1-3), 404 for a plugin without an entry by page and by POST (US1-4), Steward gets 403 on `/pluginManager/` and `/updateCenter/` (FR-007), **Apply now** leads to restart pending then Installed after restart, checksum mismatch / SHA-1-only / wrong manifest id fail only that action (US3-8), dependencies installed with entries marked as dependencies, second **Apply now** answers 409, `RUNNING` returns to `QUEUED` after a restart mid-run

### Implementation for User Story 1

- [X] T017 [P] [US1] Create `CatalogEntry`, `VersionPolicy` and `EntrySource` in `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java` with the fields defined in data-model.md: `CatalogEntry.pluginId`, `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.source` (both `EntrySource` forms: `EntrySource.siteId`, and `EntrySource.sourceUrl` + `EntrySource.approvedSha256` + `EntrySource.approvedVersion`), `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.originRequestId`, `CatalogEntry.dependency`, `CatalogEntry.parentActionId`, `CatalogEntry.rollbackHold`; plus the derived, non-stored values listed there (installed version, policy text, active-warning flag, pending actions, source-unavailable flag); not Stapler-navigable (R16)
- [X] T018 [P] [US1] Create `QueueEntry` (with its status enum and `WindowRun`) in `core/src/main/java/jenkins/plugincatalog/QueueEntry.java` with the fields defined in data-model.md: `QueueEntry.id`, `QueueEntry.pluginId`, `QueueEntry.action`, `QueueEntry.requestedVersion`, `QueueEntry.resolvedVersion`, `QueueEntry.siteId`, `QueueEntry.sourceUrl`, `QueueEntry.downloadLocation`, `QueueEntry.sha256`, `QueueEntry.queuedBy`, `QueueEntry.trigger`, `QueueEntry.requestId`, `QueueEntry.parentActionId`, `QueueEntry.status` (every value, display text and finality in the data-model.md "Status" table), `QueueEntry.reason`, `QueueEntry.queuedAt`, `QueueEntry.startedAt`, `QueueEntry.finishedAt`, `QueueEntry.windowRunId`, and the `WindowRun` record; enforce the transitions data-model.md lists; status display strings in `core/src/main/resources/jenkins/plugincatalog/Messages.properties`
- [X] T019 [P] [US1] Implement `SecurityWarnings` in `core/src/main/java/jenkins/plugincatalog/SecurityWarnings.java`: active warning (with advisory URL) for a plugin id and version across all sites returned by `PluginCatalogConfiguration.getSitesInOrder()`, minus the administrator's ignored warnings (R9 "Active warnings", FR-042)
- [X] T020 [P] [US1] Implement the pure `VersionPolicyResolver` and its `Resolution` result in `core/src/main/java/jenkins/plugincatalog/VersionPolicyResolver.java` following R9; typed reasons map one-to-one to data-model.md `QueueEntry.status` values; honours data-model.md `CatalogEntry.rollbackHold` as an input
- [X] T021 [P] [US1] Implement `CatalogHttpClient` (site profile, without token support yet) in `core/src/main/java/jenkins/plugincatalog/http/CatalogHttpClient.java`: built on `ProxyConfiguration.newHttpClientBuilder()`, automatic redirects off and followed by hand (max 5, no HTTPS→HTTP downgrade), download-to-file with size cap and SHA-256/SHA-512 digest, exceptions built only from `RedactedUrl` plus status/cause class (R4, FR-056)
- [X] T022 [US1] Extend `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` with the persisted entry list (unique per data-model.md `CatalogEntry.pluginId`), the data-bound `entries` property of contracts/permissions.md "Configuration" (FR-058), and the `enabled` false→true transition defined under data-model.md `CatalogSettings` "Transitions" using `CatalogSettings.bootstrapped` (FR-002, R18); bootstrap entries follow data-model.md `CatalogEntry.addedBy`; audit `entry.added` with `bootstrappedEntries` on `catalog.enabled`
- [X] T023 [US1] Implement queue and history storage in `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` and `core/src/main/java/jenkins/plugincatalog/CatalogHistory.java`: `plugin-catalog/queue.xml` and `plugin-catalog/history.xml` per data-model.md "Storage layout"; `enqueue`, `cancel`, `cancelForEntry` (status `CANCELLED_ENTRY_REMOVED`), status updates, moving final entries to history; enqueue re-checks FR-006 against data-model.md `QueueEntry.pluginId`; audit `action.queued` / `action.cancelled` (pages and the API come in US4)
- [X] T024 [US1] Implement `DependencyPlanner` in `core/src/main/java/jenkins/plugincatalog/DependencyPlanner.java` following R10: needed dependencies, their source by FR-037, `BLOCKED_PINNED_DEPENDENCY` / warning / core outcomes, child `QueueEntry` items linked through data-model.md `QueueEntry.parentActionId` with `QueueEntry.trigger` `DEPENDENCY`, and new entries marked with data-model.md `CatalogEntry.dependency` and `CatalogEntry.parentActionId` (depends on T017–T020)
- [X] T025 [US1] Implement `CatalogInstallationJob` in `core/src/main/java/jenkins/plugincatalog/CatalogInstallationJob.java`: `UpdateCenter.InstallationJob` over an already verified staged file, `dynamicLoad` false, submitted with `UpdateCenter.addJob`, keeping the `.bak` convention (R8 step 4); change `core/src/main/java/hudson/model/UpdateCenter.java` only if a visibility change proves unavoidable
- [X] T026 [US1] Implement `MaintenanceRunner` in `core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java`: single-flight lock (rejected second start is audited as `window.rejected`), own thread as `ACL.SYSTEM2`, a `WindowRun` per run, and the R11 procedure for queued actions — refresh `UpdateCenter` sites, re-check the entry exists (FR-006), resolve (T020), plan dependencies all-or-nothing (T024), download to `plugin-catalog/staging/` with the `Downloading <plugin> <version> from <location>` INFO line of contracts/audit-log.md (FR-054), verify strong checksum and manifest id/version (R8 steps 2–3, FR-041), install (T025), record data-model.md `QueueEntry.resolvedVersion`, `QueueEntry.downloadLocation`, `QueueEntry.sha256`, `QueueEntry.status` and `QueueEntry.reason`, isolate each action's failure, audit `window.started` / `window.finished` / `action.result`, and call `Jenkins.safeRestart` only when something changed (FR-044)
- [X] T027 [US1] Implement `CatalogStartupReconciler` in `core/src/main/java/jenkins/plugincatalog/CatalogStartupReconciler.java`: on startup apply the "On controller start" transitions of data-model.md `QueueEntry.status` and clear `plugin-catalog/staging/` (R11)
- [X] T028 [US1] Add the catalog actions to `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`: `addEntry`, `entry/{pluginId}/configSubmit`, `entry/{pluginId}/doDelete`, `entry/{pluginId}/install`, `entry/{pluginId}/upgrade` and `applyNow` with the parameters, status codes and permissions of contracts/http-endpoints.md "Catalog"; every handler is `@POST` and checks its permission first; entries reached by explicit id lookup only (R16); only Administer may set data-model.md `CatalogEntry.policy` to `LATEST` and change `CatalogEntry.source` (FR-004, FR-016); delete cancels queued actions (FR-005); audit `entry.added` / `entry.edited` / `entry.removed`
- [X] T029 [US1] Build the catalog page in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly` with `addEntry.jelly` and `configureEntry.jelly` in the same directory: the columns and flags listed for `/plugin-catalog/` in contracts/http-endpoints.md, pending actions per entry, and Install / Upgrade / Edit / Remove / **Apply now** controls shown only to users who may use them
- [X] T030 [US1] Add confirmation dialogs for Remove entry and **Apply now** (existing `dialog` module, no inline script) in `src/main/js/pages/plugin-catalog/index.js` and catalog-table styles in `src/main/scss/pages/_plugin-catalog.scss`

**Checkpoint**: User Story 1 is fully functional — delegated installs work end to end through **Apply now**

---

## Phase 4: User Story 2 - Request a plugin with two sign-offs (Priority: P1)

**Goal**: Any user with Overall/Read files a request for a plugin offered by a registered site; two different reviewers approve; the plugin joins the catalog and its install is queued.

**Independent Test**: A user with only Overall/Read files a request for a plugin on the default update site; two different Stewards approve; the catalog gains a *Latest patch* entry linked to the request and the queue gains an install linked to the request (quickstart scenario 3).

### Tests for User Story 2

- [X] T031 [P] [US2] Controller test `test/src/test/java/jenkins/plugincatalog/PluginRequestTest.java` covering US2-1 to US2-12: sequential ids, review details, second distinct approval, repeated approval by one user, filing Steward as approver, rejection needs a comment, justification-only edit keeps approvals, content edit clears them and shows "changed since approval", closed requests are not editable, existing entry is not duplicated and `BLOCKED_BY_POLICY` is reported, JSON export with full history, other open requests for the same plugin shown, requests survive restart
- [X] T032 [P] [US2] Controller test `test/src/test/java/jenkins/plugincatalog/PluginRequestSecurityTest.java` (SC-003, SC-009 second clause): requester without Install cannot approve or reject; another user's request detail is 404; only the requester can edit, administrators cannot; stale `contentRevision` on approve answers 409 with no approval recorded; an approver who lost Install no longer counts; two simultaneous approvals, and approve racing reject, end in one final state with at most one entry and one queued action; anonymous and SYSTEM cannot approve; user ids differing only by case count as one under the realm's `IdStrategy`

### Implementation for User Story 2

- [X] T033 [P] [US2] Create the request model in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` with the fields defined in data-model.md for site requests: `PluginRequest.id`, `PluginRequest.requester`, `PluginRequest.createdAt`, `PluginRequest.status`, `PluginRequest.kind` (only `SITE` is accepted until US6), `PluginRequest.pluginId`, `PluginRequest.version`, `PluginRequest.pinToVersion`, `PluginRequest.siteId`, `PluginRequest.justification`, `PluginRequest.contentRevision`, `PluginRequest.approvals`, `PluginRequest.rejection`, `PluginRequest.history` with the `RequestEvent` shape and types listed there; a per-request lock (R13)
- [X] T034 [US2] Implement `CatalogRequests` in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`: storage in `plugin-catalog/requests/<id>.xml` and `next-id` per data-model.md "Storage layout" and `PluginRequest.id`; list own requests, or all for those who can view all; `create` (`@POST`, Overall/Read) applying the default of data-model.md `PluginRequest.siteId` and requiring `PluginRequest.justification`; `searchPlugins` as specified under "Form helpers" in contracts/http-endpoints.md; id lookup that answers 404 to users who are neither the requester nor able to view all; audit `request.filed`; expose it as `requests` from `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`
- [X] T035 [US2] Implement editing in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` (`configSubmit`, requester only, status `PENDING` only): every edit appended to data-model.md `PluginRequest.history` with before/after; justification-only edits leave data-model.md `PluginRequest.approvals` untouched, content edits increment `PluginRequest.contentRevision` and record `APPROVALS_CLEARED` (FR-026, FR-027, R13); audit `request.edited` / `request.approvalsCleared`
- [X] T036 [US2] Implement `approve` and `reject` in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` per contracts/http-endpoints.md "Requests": the "Validation" rules of data-model.md `PluginRequest` (current `PluginRequest.contentRevision` presented, one approval per user in `PluginRequest.approvals`, recount of distinct currently-qualified approvers by impersonation and `IdStrategy`, `PluginRequest.rejection` with required comment), 409 when not approvable (FR-028, FR-029, FR-030, R13); audit `request.approvalRecorded` / `request.rejected`
- [X] T037 [US2] Implement the approval transition in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` under lock order request → catalog (R13 last decision, FR-031): no entry → create one with data-model.md `CatalogEntry.policy` `LATEST_PATCH` (or `PINNED` with `CatalogEntry.pinnedVersion` when data-model.md `PluginRequest.pinToVersion` is set), `CatalogEntry.source` from the request and `CatalogEntry.originRequestId`; same-source entry → unchanged; different-source entry → re-bound; then enqueue one action carrying data-model.md `QueueEntry.requestId`, `QueueEntry.requestedVersion` and `QueueEntry.trigger` `REQUEST`; append `APPROVED`, `ENTRY_CREATED` / `ENTRY_RESOURCED`, `ACTION_QUEUED` events; audit `request.approved` and `entry.added` / `entry.edited`; exactly once
- [X] T038 [US2] Implement `export` in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java`: `application/json` attachment with the request and its full history for users who can view all requests, containing no credential (FR-032, contracts/http-endpoints.md)
- [X] T039 [P] [US2] Build `core/src/main/resources/jenkins/plugincatalog/CatalogRequests/index.jelly` (request list with status, plugin, requester, approvals count) and `core/src/main/resources/jenkins/plugincatalog/CatalogRequests/new.jelly` (plugin search field, optional version, "pin to this version", justification)
- [X] T040 [US2] Build the request page `core/src/main/resources/jenkins/plugincatalog/PluginRequest/index.jelly` with `configure.jelly` in the same directory: plugin, version that would be installed, dependencies, active warnings, source site, same-id notices (installed / in catalog / other open requests), the consequence of approval when an entry exists (R13), "changed since approval" notice, approve form carrying the shown `contentRevision`, reject form with required comment, export link, history table; all user and fetched text escaped (FR-025)
- [X] T041 [P] [US2] Add plugin search-as-you-type for the request form in `src/main/js/pages/plugin-catalog/request-form.js` (imported from `src/main/js/pages/plugin-catalog/index.js`), calling `requests/searchPlugins`, with a Vitest test in `src/main/js/pages/plugin-catalog/request-form.test.js` for the result-rendering logic
- [X] T042 [US2] Link originating requests from entries in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly` (request id visible to everyone with Overall/Read, content not)

**Checkpoint**: User Stories 1 and 2 work — a request approved by two reviewers produces an entry and a queued install

---

## Phase 5: User Story 3 - Maintenance windows and staying patched (Priority: P2)

**Goal**: A cron-scheduled window runs unattended, keeps *Latest patch* / *Latest* plugins patched, brings in dependencies, skips warned versions and restarts safely.

**Independent Test**: With a window a few minutes ahead and one queued install, the window runs with nobody signed in, the plugin is installed, the controller restarts safely and the queue entry shows *Installed*. A newer patch of a *Latest patch* plugin is installed at the following window with no request (quickstart scenario 4).

### Tests for User Story 3

- [X] T043 [P] [US3] Controller test `test/src/test/java/jenkins/plugincatalog/MaintenanceWindowTest.java` covering US3-1 to US3-9 with `CatalogFixtureSite`: no schedule means nothing runs, scheduled start without a signed-in user and `window.started` / `window.finished` with actor `SYSTEM`, 3.4 → 3.4.1 not 4.0, Pinned untouched, dependencies as child actions, *Skipped — security warning* with advisory link for the target and for a dependency, restart only when something changed, one failure does not stop the rest, no concurrent second run, missed minute is not replayed, automatic upgrade never downgrades, catalog off means no window
- [X] T044 [P] [US3] Controller test `test/src/test/java/jenkins/plugincatalog/VersionListingTest.java`: a signed `plugin-versions.json` is used for older/specific versions, an unsigned or wrongly signed one is ignored (newest-only fallback), the size cap `jenkins.plugincatalog.maxVersionListingBytes` falls back to newest-only, nothing is cached before validation (R7)

### Implementation for User Story 3

- [X] T045 [P] [US3] Implement `VersionListing` in `core/src/main/java/jenkins/plugincatalog/VersionListing.java`: lazily fetched `plugin-versions.json` resolved against a site's metadata address, accepted only when its signature validates with the same validator as the site's metadata, cached under `plugin-catalog/cache/` after validation, capped by `jenkins.plugincatalog.maxVersionListingBytes` (contracts/permissions.md "System properties"), yielding per-version url, sha256, required core and dependencies (R7, FR-041)
- [X] T046 [P] [US3] Implement `MaintenanceWindowTrigger` in `core/src/main/java/jenkins/plugincatalog/MaintenanceWindowTrigger.java`: `PeriodicWork` with a one-minute period that evaluates data-model.md `CatalogSettings.maintenanceWindow` for the current minute only (no replay, stable `H`, `TZ=` honoured), does nothing while data-model.md `CatalogSettings.enabled` is false, and asks `MaintenanceRunner` to start a run with `WindowRun` trigger `SCHEDULE` started by `SYSTEM` (R11, FR-039)
- [X] T047 [US3] Extend `core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java` with policy-driven upgrades: after the refresh, add an action for every installed plugin whose data-model.md `CatalogEntry.policy` is `LATEST_PATCH` or `LATEST` and that resolves to a newer version, with data-model.md `QueueEntry.queuedBy` `SYSTEM` and `QueueEntry.trigger` `POLICY`; nothing to do yields no action (FR-040, FR-043)
- [X] T048 [US3] Extend `core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java` to take candidate versions from `VersionListing` when the newest version does not satisfy the policy or a specific data-model.md `QueueEntry.requestedVersion` is set (`UNAVAILABLE_VERSION` when not offered), and to mark actions of a site whose refresh or signature failed `SKIPPED_SITE_UNAVAILABLE` for this run and return them to `QUEUED` afterwards without using cached metadata (R11, spec edge cases)
- [X] T049 [US3] Expose the next scheduled run and the last `WindowRun` from `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` (`nextWindow`, `lastWindow`, `running` of contracts/queue-api.md) and show "next window" beside **Apply now** in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`

**Checkpoint**: Queued actions and compatible fixes land at windows without an administrator

---

## Phase 6: User Story 4 - Install queue, history and audit trail (Priority: P2)

**Goal**: Everyone with Overall/Read follows actions on the Queue page and its API; history is kept 400 days; auditors read everything and change nothing; every audited event has a record.

**Independent Test**: After one request has gone from filed to installed, a user with only Overall/Read sees the action's progression in the queue and the same data from `/plugin-catalog/queue/api/json`; an auditor finds a record with user and time for each step (quickstart scenario 5).

### Tests for User Story 4

- [X] T050 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/CatalogQueueTest.java`: queue page shows every field of US4-1; `/plugin-catalog/queue/api/json` returns exactly the shape of contracts/queue-api.md with the same items and no field beyond it (US4-2); 404 while off; refused without Overall/Read (US4-7); completed actions older than 400 days are neither listed nor kept after the daily purge while newer ones are (US4-4); queue and history survive restart
- [X] T051 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/ReadOnlyAccessTest.java`: a user with Overall/Read + Overall/SystemRead opens the catalog, requests (all), request detail, sites, queue and history pages, and every POST listed in contracts/http-endpoints.md that exists so far answers 403 for them (US4-6, FR-010); the test enumerates the action tables so later stories extend it
- [X] T052 [P] [US4] Controller test `test/src/test/java/jenkins/plugincatalog/AuditTrailTest.java`: drive one request from filing to installed plus an entry edit, a cancel and a rejected concurrent run, then parse `logs/plugin-catalog-audit.log` and assert one well-formed record with actor and timestamp per event of contracts/audit-log.md that these stories can produce, also emitted on logger `jenkins.plugincatalog.audit` (US4-5, SC-008); hostile justification text does not split a line (FR-053)

### Implementation for User Story 4

- [X] T053 [US4] Make `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` the page object at `/plugin-catalog/queue/` and an `@ExportedBean` with a Stapler `Api`, exporting exactly the fields of contracts/queue-api.md (explicit `@Exported` list; `site` or redacted `sourceUrl`; `statusText`, `reasonUrl`); item selection per the "Field notes" there; Overall/Read like the page (R16, FR-048, FR-049); expose it as `queue` from `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`
- [X] T054 [US4] Make `core/src/main/java/jenkins/plugincatalog/CatalogHistory.java` the page object at `/plugin-catalog/history/`: completed actions and window runs, filtered on read to 400 days after data-model.md `QueueEntry.finishedAt` and purged once a day by a `PeriodicWork` (FR-050, R18); expose it as `history` from `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`
- [X] T055 [P] [US4] Build `core/src/main/resources/jenkins/plugincatalog/CatalogQueue/index.jelly`: plugin, action, resolved version, site, redacted download location, SHA-256, queued by, originating request link, status with reason and advisory link, timestamps, dependency rows nested under their parent action
- [X] T056 [P] [US4] Build `core/src/main/resources/jenkins/plugincatalog/CatalogHistory/index.jelly`: completed actions with the same columns plus window runs (trigger, started by, start, finish, changed, restart requested)
- [X] T057 [US4] Review every handler and view added so far against contracts/permissions.md "Access matrix" in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`, `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java` and `core/src/main/java/jenkins/plugincatalog/PluginRequest.java`: SystemRead passes every read check including all requests and fails every `do*` check; views hide but never enforce; fix any event of contracts/audit-log.md found missing by T052

**Checkpoint**: Status and accountability are visible to requesters and auditors

---

## Phase 7: User Story 5 - Private update sites for in-house plugins (Priority: P2)

**Goal**: A Steward registers a private update site with its own signing certificate and optional token; its plugins become requestable and installable; entries stay bound to their source; tokens never leak.

**Independent Test**: A Steward registers a site whose metadata is signed by the supplied certificate; **Test connection** reports the plugin count and a valid signature; a request for an internal-only plugin from that site is approved and installed; a later version published to the site is installed at the next window (quickstart scenario 6).

### Tests for User Story 5

- [X] T058 [P] [US5] Unit-test the HTTP site profile in `core/src/test/java/jenkins/plugincatalog/http/CatalogHttpClientTest.java` against a local server: token added only for `https` and the registered host and port, never on a redirect to another host, never on `http`; redirect limit; no HTTPS→HTTP downgrade; exception messages and causes contain no token; proxy configuration honoured
- [X] T059 [P] [US5] Controller test `test/src/test/java/jenkins/plugincatalog/PrivateUpdateSiteTest.java` with `CatalogFixtureSite`: metadata accepted only when signed by the site's own certificate (US5-3), certificate of site A does not validate site B or the default site and nothing is written to `update-center-rootCAs` (US5-4), expired / not-yet-valid certificate fails, failed refresh makes actions *Skipped — site unavailable*, the Plugin Manager's Updates and Available lists and `UpdateCenter.getSites()` are identical before and after registering a private site (FR-023), new patch from a bound private site is installed at the next window (US5-9), `noSignatureCheck` notice shown on Sites, Test connection and request pages
- [X] T060 [P] [US5] Controller test `test/src/test/java/jenkins/plugincatalog/CatalogSitesTest.java`: registration places the site ahead of the default site with the caller as owner (US5-1); every validation failure listed in contracts/http-endpoints.md "Sites" answers 400; **Test connection** returns only the three documented values (US5-2); owner / other Steward / administrator rights for edit, delete, move, reorder, reassign (US5-10) including an owner who lost Install; pending change pauses installs and cannot be self-confirmed (US5-11); deletion leaves plugins installed and entries *Source unavailable* (US5-12); same plugin id on two sites proposes the first in order and shows the notice (US5-7); an existing entry keeps its source (US5-8); **Manage as private site** conversion; sites survive restart
- [X] T061 [P] [US5] Controller test `test/src/test/java/jenkins/plugincatalog/SiteTokenSecurityTest.java` (SC-009 first clause): after registering a site with a token and running a window that downloads from it, the clear-text token is absent from every catalog page, the site form as owner and as administrator (US5-5), the queue API, a request export, the system log, the audit log, exception messages of a failing download, thread names, and every file under `JENKINS_HOME` (only the encrypted `Secret` exists); the fixture's request log shows the token sent only to the site's host and not to a different download host (US5-6); host change discards the token; token with an `http` address is refused

### Implementation for User Story 5

- [X] T062 [P] [US5] Implement `SiteSignatureValidator` in `core/src/main/java/jenkins/plugincatalog/SiteSignatureValidator.java`: a `JSONSignatureValidator` whose trust anchors are exactly one supplied certificate, with a `checkValidity()` check, treating anything but `Kind.OK` as failure (R3, FR-013, FR-014)
- [X] T063 [US5] Implement `PrivateUpdateSite` in `core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java` (`extends hudson.model.UpdateSite`, never added to `UpdateCenter.sites`; R2) with the fields defined in data-model.md: `PrivateUpdateSite.id`, `PrivateUpdateSite.displayName`, `PrivateUpdateSite.url`, `PrivateUpdateSite.versionListingUrl`, `PrivateUpdateSite.certificatePem`, `PrivateUpdateSite.token`, `PrivateUpdateSite.tokenParameter`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.createdAt`, `PrivateUpdateSite.pendingChange`, `PrivateUpdateSite.lastRefresh`; override `getJsonSignatureValidator(String)` to return T062's validator and `updateDirectlyNow(boolean)` to fetch through `CatalogHttpClient` and call the inherited `updateData` (R3, R4); a `validate(...)` used by forms and data binding that enforces those field rules; change `core/src/main/java/hudson/model/UpdateSite.java` only if a visibility change proves unavoidable
- [X] T064 [US5] Add token confinement to `core/src/main/java/jenkins/plugincatalog/http/CatalogHttpClient.java`: the site profile takes a `PrivateUpdateSite` and adds data-model.md `PrivateUpdateSite.token` under `PrivateUpdateSite.tokenParameter` at send time under the conditions of R4 / FR-021; callers pass and receive token-free URIs only; all returned and logged locations are `RedactedUrl`
- [X] T065 [US5] Extend `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` with the persisted private-site list, the data-bound `sites` and `siteOrder` properties of contracts/permissions.md "Configuration" (FR-058), data-model.md `CatalogSettings.siteOrder` now covering private and `UpdateCenter` sites, and `getSitesInOrder()` / `getSite(id)` returning both kinds; new sites are inserted directly ahead of the Jenkins project's site (FR-015)
- [X] T066 [US5] Implement `CatalogSites` in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java` — list page model and `create`, `{siteId}/configSubmit` (with `newToken` / `clearToken`), `{siteId}/doDelete` per contracts/http-endpoints.md "Sites": permission and ownership checks as in data-model.md `PrivateUpdateSite` "Who may change it" and `PrivateUpdateSite.owner`; validation answers 400 with a field message; host or port change applies the discard rule of data-model.md `PrivateUpdateSite.token`; deletion follows data-model.md `PrivateUpdateSite` "Deletion"; audit `site.added` / `site.edited` / `site.deleted` / `site.tokenSet` / `site.tokenCleared` with redacted values; expose it as `sites` from `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java`
- [X] T067 [US5] Add ordering and ownership actions to `core/src/main/java/jenkins/plugincatalog/CatalogSites.java`: `{siteId}/move`, `reorder`, `{siteId}/reassign` per contracts/http-endpoints.md, updating data-model.md `CatalogSettings.siteOrder` and `PrivateUpdateSite.owner`; audit `site.reordered` / `site.reassigned`
- [X] T068 [US5] Implement pending-change handling in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java` and `core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java`: set data-model.md `PrivateUpdateSite.pendingChange` under the condition that field defines, `{siteId}/confirmChange` with the "who" rule of contracts/http-endpoints.md, state machine of data-model.md `PrivateUpdateSite` "State" (R14, FR-019); a change to a site's address or certificate also increments data-model.md `PluginRequest.contentRevision` of pending requests naming that site (R13); audit `site.changeConfirmed`
- [X] T069 [US5] Implement `testConnection` in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java`: fetch with the form's values or the stored token of `siteId`, answer only `{pluginCount, signature, message}` as in contracts/http-endpoints.md, message free of token and response content, `not-checked` when signature checking is disabled controller-wide (FR-017)
- [X] T070 [US5] Implement `convert` ("Manage as private site") in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java`: Administer only, moves an existing custom site out of `UpdateCenter.sites` into the catalog with a required certificate, keeps its position in the order, never offered for the default site (R2 consequence, FR-022); audit `site.converted`
- [X] T071 [US5] Integrate private sites into the run in `core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java`, `core/src/main/java/jenkins/plugincatalog/VersionListing.java` and `core/src/main/java/jenkins/plugincatalog/SecurityWarnings.java`: refresh each private site through its own client and record data-model.md `PrivateUpdateSite.lastRefresh`; download plugin files of a bound private site with the site profile; statuses `SKIPPED_SITE_CHANGE_UNCONFIRMED` and `SOURCE_UNAVAILABLE` from data-model.md `QueueEntry.status` when the entry's `EntrySource.siteId` is pending confirmation or no longer resolves; version listing from data-model.md `PrivateUpdateSite.versionListingUrl` validated with the site's own validator; warnings of private sites added (they can only block)
- [X] T072 [US5] Make requests and dependencies site-aware in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`, `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` and `core/src/main/java/jenkins/plugincatalog/DependencyPlanner.java`: search and default source follow the site order; the request page data includes "same plugin id also on site X"; not approvable while the named site has an unconfirmed change (data-model.md `PluginRequest` "Validation"); approval of a request naming a different site re-binds data-model.md `CatalogEntry.source` (FR-016); dependencies never come from an unrelated private site (FR-037)
- [X] T073 [P] [US5] Build `core/src/main/resources/jenkins/plugincatalog/CatalogSites/index.jelly`, `new.jelly` and `configure.jelly` in that directory: ordered list with name, redacted address, owner, last refresh result, pending-change banner with Confirm, **Move up** / **Move down** buttons as real POST forms, **Test connection**, **Manage as private site** for eligible existing sites; the token field is always rendered empty with a separate "clear token" checkbox (R4 forms decision); signature-checking-disabled notice (R3)
- [X] T074 [P] [US5] Add drag-to-reorder as an enhancement over the Move buttons, the **Test connection** result area and the conversion confirmation dialog in `src/main/js/pages/plugin-catalog/sites.js` (imported from `src/main/js/pages/plugin-catalog/index.js`), with styles in `src/main/scss/pages/_plugin-catalog.scss` (FR-057)
- [X] T075 [US5] Show source-related state on existing pages: *Source unavailable* and site name on `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`, the other-sites notice and signature-disabled notice on `core/src/main/resources/jenkins/plugincatalog/PluginRequest/index.jelly`; extend `test/src/test/java/jenkins/plugincatalog/ReadOnlyAccessTest.java` with the Sites actions

**Checkpoint**: In-house plugins flow through the catalog from private sites without changing what the Plugin Manager offers

---

## Phase 8: User Story 6 - Request a plugin from a source URL (Priority: P3)

**Goal**: A requester pastes a vendor URL; the controller fetches it safely and stores a preview; reviewers approve exactly that content; the installed file must match the approved checksum.

**Independent Test**: A request with a URL to a valid plugin file produces a parsed preview; after two approvals and a window the installed plugin is byte-identical to the previewed file. A URL returning an HTML login page produces an error preview with status, content type and a text excerpt (quickstart scenario 7).

### Tests for User Story 6

- [X] T076 [P] [US6] Unit-test `DestinationGuard` in `core/src/test/java/jenkins/plugincatalog/http/DestinationGuardTest.java`: every address class of R5 step 2 for IPv4, IPv6 and IPv4-mapped IPv6; a host resolving to several addresses is refused if any is refused; non-HTTP schemes; controller-self by interface address and by root-URL host; allow-list lifts only the private-network refusal
- [X] T077 [P] [US6] Unit-test `SourceUrlFetcher` in `core/src/test/java/jenkins/plugincatalog/http/SourceUrlFetcherTest.java` against raw-socket test servers: Content-Length, chunked and read-until-close bodies; malformed status lines and headers, oversized headers, endless bodies; the 5 MB cap and the single 20-second deadline across hops; every redirect re-vetted and limited to 5; connection made to the vetted address; user-info sent only to the first hop's host over HTTPS; no cookies, no keep-alive, no stored token
- [X] T078 [P] [US6] Controller test `test/src/test/java/jenkins/plugincatalog/SourceUrlRequestTest.java` covering US6-1 to US6-9: parsed preview for a plugin file and for metadata with a selected plugin, error preview (status, content type, ≤ 2 KB excerpt shown literally), timeout, too-large file not approvable, same-id notice, entry *Pinned* to the previewed version, *Failed — content changed since approval* when bytes change and when the manifest id/version differ, re-fetched preview that differs clears approvals, excerpt hidden from an unrelated Overall/Read user on the page and in the export, credentials in the URL never displayed
- [X] T079 [P] [US6] Controller test `test/src/test/java/jenkins/plugincatalog/SourceUrlSecurityTest.java` (SC-010): each URL listed in quickstart scenario 7 — localhost, `127.0.0.1`, `[::1]`, `169.254.169.254`, a `10.x` address, the controller's own host name, `file:`, and a public URL redirecting to each — yields `NOT_ALLOWED` with no response content and no request reaching the target; markup, scripts and control characters in excerpt and manifest fields are rendered inert; per-user, per-host and concurrency rate limits produce `RATE_LIMITED` without a fetch and a `preview.refused` audit record; validation endpoints never fetch

### Implementation for User Story 6

- [X] T080 [P] [US6] Implement `DestinationGuard` in `core/src/main/java/jenkins/plugincatalog/http/DestinationGuard.java`: scheme and address rules of R5 steps 1–2 returning the vetted addresses or a refusal, using data-model.md `CatalogSettings.allowedSourceHosts` exactly as that field limits it (FR-035)
- [X] T081 [P] [US6] Create `SourceUrlPreview` in `core/src/main/java/jenkins/plugincatalog/SourceUrlPreview.java` with the fields defined in the data-model.md "Preview" table: `Preview.state`, `Preview.fetchedAt`, `Preview.fetchedBy`, `Preview.pluginId`, `Preview.version`, `Preview.requiredCore`, `Preview.dependencies`, `Preview.size`, `Preview.sha256`, `Preview.downloadLocation`, `Preview.httpStatus`, `Preview.contentType`, `Preview.excerpt`, `Preview.refusedHost`; the getter for `Preview.excerpt` performs the visibility check itself so page and export share it (R6, FR-034)
- [X] T082 [US6] Implement `SourceUrlFetcher` in `core/src/main/java/jenkins/plugincatalog/http/SourceUrlFetcher.java` following R5 steps 1–5 and its proxy, credential and install-time rules: socket to the vetted address, TLS with SNI and host-name verification for the original name, minimal GET, hand-followed redirects through `DestinationGuard`, one deadline and a caller-supplied size cap (FR-035, FR-055, FR-056)
- [X] T083 [US6] Implement `PreviewService` in `core/src/main/java/jenkins/plugincatalog/PreviewService.java`: fetch, classify the response as plugin file / update-site metadata / other, build the `SourceUrlPreview` (manifest parsing for a file; plugin list and the selected plugin's listed values for metadata; excerpt decoding and control-character replacement of R6), the in-memory rate limits of R5, and audit `preview.fetched` / `preview.refused` (FR-033, FR-034)
- [X] T084 [US6] Add source-URL requests to `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` and `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java`: data-model.md `PluginRequest.kind` `SOURCE_URL`, `PluginRequest.sourceUrl`, `PluginRequest.sourceUrlCredential`, `PluginRequest.selectedPluginInMetadata`, `PluginRequest.preview`, with `PluginRequest.pluginId` set as that field requires for this kind; fetch on create and on every source-URL edit, `refreshPreview` (requester only), `PREVIEW_FETCHED` history events; a re-fetched preview differing in plugin id, version or checksum increments data-model.md `PluginRequest.contentRevision` (FR-027); approvable only under the data-model.md `PluginRequest` "Validation" rule for this kind (FR-029); export omits the credential and applies the excerpt rule
- [X] T085 [US6] Extend the approval transition in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` for URL sources: the entry gets data-model.md `CatalogEntry.source` in its `EntrySource.sourceUrl` + `EntrySource.approvedSha256` + `EntrySource.approvedVersion` form with the policy that form implies, and an existing entry with another source is re-bound and pinned to the previewed version (R13, FR-031, US6-8)
- [X] T086 [US6] Add source-URL installs to `core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java`: download with `SourceUrlFetcher` (size cap from the preview, or `jenkins.plugincatalog.maxSourceUrlPluginBytes` per contracts/permissions.md), require SHA-256, manifest id and version equal to the approved values, otherwise `FAILED` with reason "content changed since approval" and nothing installed; data-model.md `QueueEntry.sourceUrl` and `QueueEntry.downloadLocation` hold redacted values only (FR-036, R5 install time)
- [X] T087 [US6] Extend the request views `core/src/main/resources/jenkins/plugincatalog/CatalogRequests/new.jelly`, `core/src/main/resources/jenkins/plugincatalog/PluginRequest/configure.jelly` and `core/src/main/resources/jenkins/plugincatalog/PluginRequest/index.jelly`: site / source-URL choice, plugin selection when metadata was returned, credential-in-URL warning, a preview panel for each `Preview.state` (parsed details; status, content type and excerpt inside `<pre>`; timeout; too large with the pointer to private sites; destination not allowed; rate limited), prominent same-id notice (US6-7), **Fetch again** button; fetched values only through default escaping, never `j:out`, attributes or link targets (R6); mode switching in `src/main/js/pages/plugin-catalog/request-form.js`
- [X] T088 [US6] Show URL-sourced entries and actions on `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/CatalogQueue/index.jelly` (redacted source URL in place of a site) and export `sourceUrl` from `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` as contracts/queue-api.md describes; extend `test/src/test/java/jenkins/plugincatalog/ReadOnlyAccessTest.java` with `refreshPreview`

**Checkpoint**: Vendor plugins can be requested by URL without opening a path into the controller's network

---

## Phase 9: User Story 7 - Roll back a bad upgrade (Priority: P3)

**Goal**: A Steward restores the previous version of a catalog plugin at the next window or immediately, and the bad version does not come back automatically.

**Independent Test**: Upgrade a catalog plugin through a window, click **Roll back now** as a Steward, and see the previous version running after a safe restart, the rollback in queue, history and audit trail, and no re-upgrade to the bad version at the following window (quickstart scenario 8).

### Tests for User Story 7

- [X] T089 [P] [US7] Controller test `test/src/test/java/jenkins/plugincatalog/RollbackTest.java` covering US7-1 to US7-6 with `CatalogFixtureSite` and `JenkinsSessionExtension`: queued rollback restores A at the next run; **Roll back now** applies only that action and leaves others queued; with no retained version (or a `.bak` whose checksum the catalog cannot vouch for) the listed versions are offered without warned ones and installed with verification; target with an active warning answers 409 with the advisory link; rollback refused when an installed plugin needs a newer version; B is not reinstalled automatically, a version newer than B is, and an explicit Upgrade to B works and clears the hold; 404 without an entry; 403 for a user without Install; audit records present

### Implementation for User Story 7

- [X] T090 [US7] Implement `RollbackSupport` in `core/src/main/java/jenkins/plugincatalog/RollbackSupport.java` following R12: decide whether `<name>.bak` is a retained previous version (checksum recorded by the catalog in history, or listed by the entry's bound site), list selectable versions from `VersionListing` minus warned ones, check the refusal conditions, and execute the restore (verified backup swap, or normal download-and-verify for a chosen version)
- [X] T091 [US7] Add `entry/{pluginId}/rollback` (`version?`, `now?`) to `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java` per contracts/http-endpoints.md: Plugins/Install, 404 without an entry, 409 with reason and advisory link when refused, enqueues data-model.md `QueueEntry.action` `ROLLBACK` with `QueueEntry.requestedVersion`; make `upgrade` with an explicit `version` equal to the held version allowed (FR-045, FR-047)
- [X] T092 [US7] Extend `core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java`: process `ROLLBACK` actions through `RollbackSupport`; a `WindowRun` with trigger `ROLLBACK_NOW` that takes the single-flight lock, runs only the named action and then the safe restart (FR-046); set data-model.md `CatalogEntry.rollbackHold` on a completed rollback and clear it under the conditions that field defines; pass the hold to `VersionPolicyResolver` for policy-driven upgrades (FR-047)
- [X] T093 [US7] Add **Roll back** / **Roll back now** controls, the version chooser shown when no version is retained, and the rollback-hold flag to `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly` (new `rollback.jelly` in the same directory), with a confirmation dialog in `src/main/js/pages/plugin-catalog/index.js`; extend `test/src/test/java/jenkins/plugincatalog/ReadOnlyAccessTest.java` with the rollback action

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories and the plan's remaining gates

- [X] T094 [P] Cross-story security regression suite `test/src/test/java/jenkins/plugincatalog/CatalogInstallAuthorizationSecurityTest.java` (SC-009 second clause, plan gate G4): for every way a file can reach the plugin directory through the catalog (queued install, upgrade, policy upgrade, dependency, site request, URL request, rollback), a user without Administer cannot cause it without an administrator-made entry or two distinct approvals of the exact content; domain objects are not reachable through Stapler navigation or `/api/` (R16)
- [X] T095 [P] Regression test `test/src/test/java/jenkins/plugincatalog/PluginManagerUnchangedTest.java` (FR-007, FR-023, plan gate G2): with the catalog on, private sites registered and one converted, administrators' Plugin Manager pages, `install-plugin` CLI resolution and `UpdateCenter` behaviour for non-converted sites are unchanged; a plugin installed by an administrator through the Plugin Manager gets no entry
- [X] T096 [P] Declarative-configuration test `test/src/test/java/jenkins/plugincatalog/PluginCatalogConfigurationTest.java` (FR-058): setting `enabled`, `maintenanceWindow`, `allowedSourceHosts`, `entries`, `sites` and `siteOrder` through the descriptor's data-bound setters round-trips, applies the same validation as the forms, and attributes changes as contracts/permissions.md states
- [X] T097 Accessibility pass over every view under `core/src/main/resources/jenkins/plugincatalog/` (FR-057, SC-013): labels, headings, table semantics, focus order, dialog focus, status not conveyed by colour alone, keyboard-only operation including Move up / Move down; fix findings in the views and `src/main/scss/pages/_plugin-catalog.scss`
- [X] T098 [P] Performance test `test/src/test/java/jenkins/plugincatalog/MaintenanceWindowPerformanceTest.java` (SC-006, SC-007): 40 queued installs from the fixture site complete and reach the restart well inside the 15-minute budget; a preview against a host that accepts and never answers returns within 20 seconds
- [X] T099 Verify research items O1 and O2 against the real Jenkins update site (signature and location of `plugin-versions.json`; memory and time of validating it) and, if either does not hold, apply the stated fallback in `core/src/main/java/jenkins/plugincatalog/VersionListing.java`; record the outcome in a code comment on that class
- [X] T100 Review all strings in `core/src/main/resources/jenkins/plugincatalog/Messages.properties` and the view `.properties` files for the wording the spec fixes (status texts, *Blocked by catalog policy*, *Skipped — security warning*, *Source unavailable*, *Failed — content changed since approval*), and confirm no view contains inline script or style (R19)
- [X] T101 Run `mvn spotless:apply`, then `mvn -pl core test -Dtest='jenkins.plugincatalog.*Test'`, `mvn -pl test test -Dtest='jenkins.plugincatalog.*Test'`, `mvn spotless:check` and `yarn lint` from the repository root and fix every failure (plan gates G8, G9; commands from `specs/001-plugin-catalog/quickstart.md`)
- [ ] T102 Walk through scenarios 1–8 and the performance and accessibility checks of `specs/001-plugin-catalog/quickstart.md` on `mvn -pl war hpi:run` and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational only
- **US2–US7 (Phases 4–9)**: Each depends on Foundational and on US1, which provides entries, the queue model and the runner; see below for the few further links
- **Polish (Phase 10)**: Depends on all stories being delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ──→ US6
                            ├→ US3 ──→ US7
                            ├→ US4
                            └→ US5
```

- **US1 (P1)**: No dependency on other stories. Delivers the MVP.
- **US2 (P1)**: Needs US1 (entries, queue). Site requests use `UpdateCenter` sites until US5 adds private ones.
- **US3 (P2)**: Needs US1 (runner). Independent of US2; adds `VersionListing`, which US2's "specific version" and US7's version choice benefit from.
- **US4 (P2)**: Needs US1 (queue and history storage). Independent of US2/US3, though T052 is most meaningful once US2 exists; its `ReadOnlyAccessTest` is extended by later stories.
- **US5 (P2)**: Needs US1; T068 and T072 touch request code and apply only if US2 is present; T071 touches `VersionListing` from US3.
- **US6 (P3)**: Needs US2 (requests). Independent of US5.
- **US7 (P3)**: Needs US1 and US3 (`VersionListing`, policy-driven upgrades that the hold must restrain).

### Within Each User Story

- Tests are written first where practical and fail before the implementation exists
- Models before services, services before endpoints, endpoints before views
- Several tasks of one story edit the same class (`MaintenanceRunner.java`, `PluginRequest.java`, `CatalogSites.java`, `PluginCatalog.java`); those are sequential and carry no [P]
- New Java message keys go into the shared `Messages.properties`; add them with the task that needs them and expect trivial merges

### Parallel Opportunities

- Phase 1: T002 and T003 alongside T001
- Phase 2: T004–T007 together; T008 → T009 → T010/T011 → T012
- US1: tests T013–T016 together; models and pure services T017–T021 together; then T022 → T023 → T024 → T025 → T026 → T027 → T028 → T029 → T030
- US2: T031, T032 and T033 together; T039 and T041 alongside T034–T038
- US3: T043–T046 together
- US4: T050–T052 together; T055 and T056 alongside T053/T054
- US5: T058–T062 together; T073 and T074 alongside T066–T072
- US6: T076–T081 together
- After US1, different developers can take US2, US3, US4 and US5 at the same time, coordinating on `MaintenanceRunner.java`

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit-test policy resolution in core/src/test/java/jenkins/plugincatalog/VersionPolicyResolverTest.java"
Task: "Unit-test dependency planning in core/src/test/java/jenkins/plugincatalog/DependencyPlannerTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/CatalogEntriesTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/DelegatedInstallTest.java"

# Models and pure services for User Story 1 together:
Task: "Create CatalogEntry, VersionPolicy and EntrySource in core/src/main/java/jenkins/plugincatalog/CatalogEntry.java"
Task: "Create QueueEntry in core/src/main/java/jenkins/plugincatalog/QueueEntry.java"
Task: "Implement SecurityWarnings in core/src/main/java/jenkins/plugincatalog/SecurityWarnings.java"
Task: "Implement VersionPolicyResolver in core/src/main/java/jenkins/plugincatalog/VersionPolicyResolver.java"
Task: "Implement CatalogHttpClient in core/src/main/java/jenkins/plugincatalog/http/CatalogHttpClient.java"
```

## Parallel Example: User Story 5

```bash
Task: "Unit-test the HTTP site profile in core/src/test/java/jenkins/plugincatalog/http/CatalogHttpClientTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/PrivateUpdateSiteTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/CatalogSitesTest.java"
Task: "Controller test test/src/test/java/jenkins/plugincatalog/SiteTokenSecurityTest.java"
Task: "Implement SiteSignatureValidator in core/src/main/java/jenkins/plugincatalog/SiteSignatureValidator.java"
```

## Parallel Example: User Story 6

```bash
Task: "Unit-test DestinationGuard in core/src/test/java/jenkins/plugincatalog/http/DestinationGuardTest.java"
Task: "Unit-test SourceUrlFetcher in core/src/test/java/jenkins/plugincatalog/http/SourceUrlFetcherTest.java"
Task: "Implement DestinationGuard in core/src/main/java/jenkins/plugincatalog/http/DestinationGuard.java"
Task: "Create SourceUrlPreview in core/src/main/java/jenkins/plugincatalog/SourceUrlPreview.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart scenarios 1 and 2; `CatalogEntriesTest` and `DelegatedInstallTest` green
5. Demo: an administrator curates, a Steward installs, **Apply now** applies

### Incremental Delivery

1. Setup + Foundational → the switch, permission and audit trail exist
2. US1 → delegated installs (MVP)
3. US2 → self-service requests with two sign-offs (completes P1)
4. US3 → unattended windows and automatic patching
5. US4 → queue page, API, history and auditor access
6. US5 → private update sites
7. US6 → source-URL requests
8. US7 → rollback
9. Polish → cross-story security, compatibility, accessibility and performance gates

Each step leaves the earlier stories working; the catalog stays off by default throughout, so partial delivery does not change behaviour on controllers that have not enabled it.

### Parallel Team Strategy

1. The team completes Setup, Foundational and US1 together (US1 defines the runner every other story extends)
2. Then: Developer A — US2 then US6; Developer B — US3 then US7; Developer C — US4; Developer D — US5
3. Changes to `MaintenanceRunner.java` are made in story order (US3, US5, US6, US7) to avoid conflicts

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Security-critical tasks, to be reviewed first (plan "Design notes"): T008/T028 (handler checks, R16), T021/T064 (token confinement, R4), T062/T063 (per-site trust and site isolation, R2/R3), T080/T082 (source-URL fetching, R5), T036/T037 (approval binding, R13)
- Field rules live in data-model.md; tasks cite `Entity.field` and do not restate them. If a task and data-model.md seem to disagree, data-model.md wins
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Do not add third-party dependencies (plan gate G1); do not change `PluginManager` or `UpdateCenter` behaviour (gate G2)

### Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made from the design documents and can be revisited.

- **Tests are included** in every story, because plan gate G8 and research R20 require automated and security regression coverage even though the spec does not ask for TDD.
- **`MaintenanceRunner` with safe restart and single-flight is built in US1**, not US3, because US1's independent test ends with **Apply now** installing a plugin; US3 adds the schedule, policy-driven upgrades and the version listing. This follows item 2 of the plan's design notes and moves "safe restart; single-flight" forward from item 4.
- **`CatalogHttpClient` is created in US1 without token support** (downloads from `UpdateCenter` sites already go through it, R4) and gains the token profile in US5.
- **`VersionListing` is built in US3 rather than US5**, since US3-3 (3.4 → 3.4.1 but not 4.0) cannot pass with newest-only metadata; US5 extends it to private sites.
- **Queue and history storage is built in US1; their pages, API and retention in US4**, matching the plan's split of "queue model" and "queue page and API".
- **Security suites sit in the story that introduces the risk** (T032, T061, T079), with the cross-story clauses in Polish (T094, T095), instead of one late block.
- **The constitution is still the unfilled template**, so no constitutional constraints were applied; the plan's working gates G1–G9 were used instead.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these choices were made during `/speckit-implement` and can be revisited.

- **View files for one entry and one site live with their handle classes.** The edit and rollback pages of an entry are `PluginCatalog/EntryHandle/configure.jelly` and `PluginCatalog/EntryHandle/rollback.jelly` (not `PluginCatalog/configureEntry.jelly` / `PluginCatalog/rollback.jelly`), and a site's edit page is `CatalogSites/SiteHandle/configure.jelly`, because Stapler resolves a view from the class of the object the URL ends on (`entry/{pluginId}`, `sites/{siteId}`). Shared form fragments are `entryFields.jelly`, `siteFields.jelly`, `requestFields.jelly` and `CatalogQueue/items.jelly`.
- **The Vitest test is `src/test/js/plugin-catalog.test.js`** instead of `src/main/js/pages/plugin-catalog/request-form.test.js` (T041), because `vitest.config.mjs` only runs `src/test/js/**/*.test.js`.
- **Confirmation dialogs** for removing an entry and deleting a site use the existing `l:confirmationLink` component; only **Roll back now** needs code in `src/main/js/pages/plugin-catalog/index.js`.
- **`SourceUrlPreview` has one more state, `SELECTION_REQUIRED`,** and the fields `message` and `metadataPlugins`, beyond data-model.md: a source URL that returns update site metadata with several plugins cannot be approved until the requester names one.
- **Allowed source hosts are matched exactly** (`host` or `host:port`, no wildcards), and loopback addresses and the controller's own addresses are refused even when listed. Tests that need a reachable source URL bind the fixture to the machine's non-loopback address and install a test guard.
- **A private site is refreshed when it is registered and when its address or certificate changes,** so that its plugins can be searched and requested before the next window. Installs do not rely on this: every run refreshes all sites first. Opening the rollback form as a Steward may fetch the bound site's version listing.
- **Dependencies include the detached plugins core implies** for plugins built against an old core, exactly as `UpdateSite.Plugin` reports them; they are installed from the Jenkins project's site with their own queue entries.
- **Declarative entries may name a site that is not declared yet;** such an entry shows *Source unavailable* until the site exists. Other rules are the same as in the forms, and a refused list changes and records nothing.
- **A queue entry's advisory link is stored separately from its reason** (`reasonUrl`), window ids have the form `w-yyyyMMdd-HHmmssSSS`, and actions skipped because a site was unavailable or had an unconfirmed change stay in the queue for the next run.
- **Stapler routing:** `PluginCatalog.getSites/getRequests/getQueue/getHistory` are marked `@StaplerDispatchable`; getters that return domain objects are not routable, and view-level access checks throw `AccessDeniedException` because Jelly swallows other exception types.
- **T099 (O1/O2):** `https://updates.jenkins.io/current/plugin-versions.json` was fetched on 2026-12-25: about 25 MB, 2,140 plugins and 39,054 versions, signed with the same `signature` block as `update-center.json` (`correct_digest512`, `correct_signature512`, `certificates`). Both assumptions hold; no fallback was needed. The outcome is recorded in the class comment of `VersionListing`.
- **T098:** the performance test queues 40 installs from the fixture site (generated plugin files of a few hundred bytes) and checks a preview of a host that accepts and never answers. It measures the catalog's own overhead, not the download of 40 real plugins or the restart.
- **Rollback tests restart a real controller** (`JenkinsSessionExtension` with a per-session plugin manager). In those sessions the test harness cannot route URLs to root actions, so the rollback action is invoked directly under impersonation; its HTTP statuses are covered in `DelegatedInstallTest` and `CatalogEntriesTest`.
- **Toolchain:** no JDK, Maven or Yarn was installed on the machine; Temurin 21, Maven 3.9.9 and the repository's Yarn (through Corepack) were used from a temporary directory outside the repository.
- **T101:** spotless, checkstyle and SpotBugs pass for `core` (the SpotBugs run first reported 68 findings in the new package, all fixed); spotless and checkstyle pass for `test`; `yarn lint` and the Vitest suite pass; the `core` unit tests (207) and the controller tests (99 in 20 classes) pass.
- **T102 is left open.** The walkthrough on a running controller could not be done on this machine: it has no fonts, so Jenkins refuses to start outside the test harness (`AWTProblem: Fontconfig head is null`), and there is no browser for the accessibility checks. Scenarios 1–8 are exercised over HTTP by the controller tests instead; keyboard operation, screen-reader output and the 200 % zoom check have not been looked at by anyone.
