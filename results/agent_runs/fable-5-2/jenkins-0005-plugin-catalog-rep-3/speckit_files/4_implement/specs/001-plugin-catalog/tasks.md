---

description: "Task list for the Plugin Catalog & Self-Service Plugin Requests feature"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md lists the unit and integration test classes as part of the feature, and quickstart.md makes "all listed test classes pass" a completion condition. Tests are not written test-first; each story's test tasks come after its implementation tasks and must pass at the story's checkpoint.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root. Abbreviations used in task descriptions:

- `JAVA` = `core/src/main/java/jenkins/plugins/catalog`
- `RES` = `core/src/main/resources/jenkins/plugins/catalog`
- `UNIT` = `core/src/test/java/jenkins/plugins/catalog` (JUnit 5, no Jenkins instance)
- `IT` = `test/src/test/java/jenkins/plugins/catalog` (JUnit 5, `JenkinsRule` / `@WithJenkins`)
- `JS` = `src/main/js/pages/plugin-catalog`

References in task descriptions: `FR-nnn`, `USn-m` (acceptance scenario m of story n) and edge cases are in spec.md; `Dnn` decisions are in research.md; field definitions are in data-model.md and are cited as `Entity.field`; endpoint addresses, parameters, permissions and status codes are in contracts/http-endpoints.md.

Rules that apply to every task (plan.md, "Working gates" and "Security-relevant rules"):

- New classes are `@Restricted(NoExternalUse.class)`; the only new plugin-facing member is the permission constant, which carries `@since TODO`.
- Every user-visible string goes through `RES/Messages.properties` or the view's sibling `.properties` file.
- Every state-changing web method is `@RequirePOST`, checks its own permission and a signed-in, non-anonymous user, and returns `409` while the catalog is off (contracts/http-endpoints.md, "Common rules").
- Every address is passed through `CatalogUrls.redact` before it is stored, logged, audited or put in an error message.
- No new third-party dependency.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, front-end entry and test fixtures used by every later phase

- [X] T001 Create the package skeleton: directories `JAVA/{listing,net,preview,install,audit}`, `RES/{PluginCatalog,PluginRequest,CatalogSite,PluginCatalogConfiguration}`, `UNIT`, `IT/support`, and `RES/Messages.properties` with the first keys (permission group title "Plugins", permission name and description for "Install", root action display name "Plugin Catalog")
- [X] T002 [P] Add the webpack entry `pages/plugin-catalog` to `webpack.config.js` (same form as the `pages/cloud-set` entry) and create empty `JS/index.js` and `JS/index.scss`
- [X] T003 [P] Add test resources under `test/src/test/resources/jenkins/plugins/catalog/`: a test-only key pair with its X.509 signing certificate (PEM), a second unrelated certificate, an expired certificate, and two small plugin files per plugin id (two versions each, with `Short-Name`, `Plugin-Version`, `Jenkins-Version` and one `Plugin-Dependencies` case) for the ids used by quickstart.md
- [X] T004 Create `IT/support/SignedSiteFixture.java` (depends on T003): a local HTTP/HTTPS server that serves `update-center.json` and optional `plugin-versions.json` signed at test time with the test key, plugin files with SHA-256/SHA-512, and switchable behaviours: require a token query parameter, redirect to another host, wrong signature, changed file content, HTML page, 404, never-answering address; it records every request it receives (host, path, query) for the token and redirect assertions

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, settings, stores, audit trail, redaction and page shell (plan.md, implementation order step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement `JAVA/net/CatalogUrls.java` with `redact(String)` that removes user-info, the whole query string and the fragment (D7 display rule, FR-024), and `UNIT/CatalogUrlsTest.java` covering user-info, query, fragment, IPv6 hosts, ports and unparseable input (must never return the input unredacted)
- [X] T006 [P] Implement `JAVA/audit/CatalogAudit.java` per contracts/audit-log.md and D17: append one JSON object per line to `$JENKINS_HOME/plugin-catalog/audit/audit-<yyyy-MM>.log` with the fields of the data-model.md "Audit record" section (`time`, `actor`, `causedBy`, `action`, `target`, `details`), emit the same line at `INFO` on logger `jenkins.plugins.catalog.audit`, expose one constant per action name in the contract, and delete monthly files older than 14 months
- [X] T007 [P] Implement `JAVA/VersionPolicy.java` (values per data-model.md `CatalogEntry.policy`) with the selection rules of D11 and FR-004: `allows(approvedVersion, candidate)` and `select(candidates, installedVersion, approvedVersion, excludedVersion)` using `hudson.util.VersionNumber`, never selecting a version lower than or equal to the installed one, and treating non-numeric major.minor (continuous-delivery versions) under `LATEST_PATCH` as matching only the approved version; add `UNIT/VersionPolicyTest.java` (US3-1 to US3-4 as pure logic, the continuous-delivery case, the excluded version of FR-043)
- [X] T008 [P] Implement `JAVA/SourceRef.java` with the fields data-model.md `SourceRef.kind`, `SourceRef.siteId`, `SourceRef.linkAddress`, `SourceRef.resolvedFileAddress` (internal: never exported or rendered) and `SourceRef.sha256`, plus a display label ("Update center", site display name, "Source link", "Source unavailable")
- [X] T009 [P] Implement `JAVA/QueueStatus.java` and `JAVA/QueueEntry.java` (with nested `ResolvedDependency`) with the fields data-model.md `QueueEntry.id`, `QueueEntry.pluginId`, `QueueEntry.action`, `QueueEntry.requestedVersion`, `QueueEntry.resolvedVersion`, `QueueEntry.sourceLabel`, `QueueEntry.downloadAddress`, `QueueEntry.sha256`, `QueueEntry.dependencies`, `QueueEntry.queuedBy`, `QueueEntry.causedBy`, `QueueEntry.requestNumber`, `QueueEntry.status`, `QueueEntry.reason`, `QueueEntry.advisoryUrl`, `QueueEntry.previousVersion`, `QueueEntry.queuedAt`, `QueueEntry.startedAt`, `QueueEntry.completedAt`; enforce the data-model.md "Status transitions" diagram (illegal transitions throw), define the fixed reason texts listed there as message keys in `RES/Messages.properties`, and annotate both classes `@ExportedBean` with the field names of contracts/queue-api.md (`sourceLabel` is exported as `source`); add `UNIT/QueueEntryTransitionsTest.java`
- [X] T010 Implement `JAVA/CatalogEntry.java` (depends on T007, T008) with the fields data-model.md `CatalogEntry.pluginId`, `CatalogEntry.source`, `CatalogEntry.policy`, `CatalogEntry.approvedVersion`, `CatalogEntry.excludedVersion`, `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.requestNumber` and the validation rules stated under that table (FR-003, FR-004, FR-040)
- [X] T011 Implement `JAVA/CatalogStore.java` (depends on T010): `catalog.xml` under `$JENKINS_HOME/plugin-catalog/` through `hudson.XmlFile`, holding data-model.md `CatalogStore.importedAt`, `CatalogStore.importedBy`, `CatalogStore.entries`, `CatalogStore.provenance` and `CatalogStore.nextRequestNumber`; thread-safe add / edit / remove / lookup of entries and a lock object that follows the lock order of D14 (requests → catalog → queue)
- [X] T012 Implement `JAVA/CatalogQueue.java` (depends on T009; this is the class data-model.md calls `QueueStore`): `queue.xml` persistence, add, cancel, find by id / plugin id / request number, "open entry exists for plugin" check, status updates that persist, and the `@ExportedBean` top-level shape of contracts/queue-api.md (`catalogEnabled`, `maintenanceWindow`, `windowRunning`, `entries` newest first)
- [X] T013 Implement `JAVA/PluginCatalog.java` (depends on T011, T012): `RootAction` with URL name `plugin-catalog` visible with Overall/Read; `PermissionGroup` "Plugins" and `Permission INSTALL` (implied only by `Jenkins.ADMINISTER`, `PermissionScope.JENKINS`, implies nothing, not implied by Overall/Manage; eager registration as in `View`/`Cloud`, research section 1 "Permissions") per FR-006; accessors for the stores; shared guards `requireSignedInUser()` (anonymous → sign-in redirect, FR-008), `requireEnabled()` (`409` "The plugin catalog is turned off") and `requirePermission(...)`; Stapler bindings `getQueue()` so that `plugin-catalog/queue/api/json` resolves (FR-047)
- [X] T014 Implement `JAVA/PluginCatalogConfiguration.java` (depends on T006, T013) as a `GlobalConfiguration` in `GlobalConfigurationCategory.Security` with the fields data-model.md `PluginCatalogConfiguration.enabled`, `PluginCatalogConfiguration.maintenanceWindow`, `PluginCatalogConfiguration.allowedInternalHosts` and `PluginCatalogConfiguration.maxPluginSizeMb`; changes require Overall/Administer, an invalid schedule refuses the save (FR-029), `doCheckMaintenanceWindow` validates and shows the next run time, and each change writes `catalog.enabled` / `catalog.disabled` / `catalog.window.changed` / `catalog.host.allowed` / `catalog.host.disallowed` audit records; add `RES/PluginCatalogConfiguration/config.jelly`, `config.properties` and `help-*.html` for each field (read-only rendering for Overall/SystemRead)
- [X] T015 Create the page shell (depends on T013, T014): `RES/PluginCatalog/sidepanel.jelly` (Catalog, Requests, Request a plugin, Sites, Queue, History), `RES/PluginCatalog/banners.jelly` showing the notices of FR-050 (catalog off; no maintenance window; controller-wide signature checking disabled via `DownloadService.signatureCheck`), a minimal `RES/PluginCatalog/index.jelly` that includes both and loads the `pages/plugin-catalog` bundle, and their `.properties` files; use the layout components of the existing Plugin Manager pages (FR-053)

**Checkpoint**: Foundation ready - `/plugin-catalog/` renders with banners, the permission exists, settings save and are audited; user story implementation can now begin

---

## Phase 3: User Story 1 - Curated catalog that a Steward can act on (Priority: P1) 🎯 MVP

**Goal**: An administrator enables the catalog (installed plugins are imported as *Pinned* entries), maintains entries and a maintenance window; a Steward queues Install / Upgrade; the window (or **Apply now**) installs from the Update Center with dependencies and restarts safely.

**Independent Test**: spec.md, User Story 1 "Independent Test"; quickstart.md, walk-through 1.

### Implementation for User Story 1

- [X] T016 [US1] Add the first-enable import to `JAVA/CatalogStore.java` and call it from `JAVA/PluginCatalogConfiguration.java` when `enabled` changes to true: when data-model.md `CatalogStore.importedAt` is unset, create one `PINNED` entry per installed plugin at its installed version, source `UPDATE_CENTER` if the Update Center lists the id and `NONE` otherwise (D3), attributed to the enabling administrator, set `CatalogStore.importedAt` / `CatalogStore.importedBy`, and record the number of imported entries in the `catalog.enabled` audit record; later enables neither import nor overwrite (FR-002, edge case "Catalog turned off with actions queued")
- [X] T017 [US1] Add the administrator entry endpoints `entries/create`, `entry/<pluginId>/update`, `entry/<pluginId>/delete` to `JAVA/PluginCatalog.java` per contracts/http-endpoints.md "Catalog actions": `409` when the id already has an entry, validation through `CatalogEntry`, delete keeps the plugin installed and moves the id's open queue entries to `CANCELLED` (FR-005, US1-7), update re-evaluates `BLOCKED` queue entries for the id, audit `entry.added` / `entry.edited` / `entry.removed` / `queue.cancelled`
- [X] T018 [US1] Add the Steward queue endpoints `entry/<pluginId>/install`, `entry/<pluginId>/upgrade` and `queue/<id>/cancel` to `JAVA/PluginCatalog.java` per contracts/http-endpoints.md: Plugins/Install required, refused for ids without an entry (US1-6), `409` if already installed or already queued, `upgrade` clears data-model.md `CatalogEntry.excludedVersion`, cancel only from `QUEUED` or `BLOCKED`, `QueueEntry.queuedBy` = caller, audit `queue.queued` / `queue.cancelled` (FR-028)
- [X] T019 [US1] Build the catalog page `RES/PluginCatalog/index.jelly` and `index.properties`: table of entries (plugin, installed version, policy, source label, notes, added by, originating request link, status notices including "Source unavailable"), **Install** / **Upgrade** buttons only with Plugins/Install, add / edit / remove entry forms only with Overall/Administer, all text escaped (FR-052), every control reachable and operable by keyboard (FR-053)
- [X] T020 [P] [US1] Build the queue page `RES/PluginCatalog/queue.jelly` and `queue.properties`: open entries (`QUEUED`, `RUNNING`, `AWAITING_RESTART`, `BLOCKED`) with plugin, action, versions, source, who queued it, status and reason; **Cancel** only with Plugins/Install; **Apply now** only with Overall/Administer; a "manual restart needed" notice when an entry is `AWAITING_RESTART` with a restart-unavailable reason (D13)
- [X] T021 [P] [US1] Implement the listing model `JAVA/listing/SiteListing.java`, `JAVA/listing/ListedPlugin.java`, `JAVA/listing/ListedVersion.java` as immutable classes with the content defined in D4 (`version`, `url`, `sha256`, `sha512`, `requiredCore`, `dependencies`, `size`)
- [X] T022 [US1] Implement `JAVA/listing/ListingService.java` (depends on T021) with the Update Center adapter: refresh the controller's existing update sites the way core does, then expose their already verified data as a `SiteListing` for source kind `UPDATE_CENTER` (D3, D4 item 1); no change to `UpdateCenter` site lists (FR-007)
- [X] T023 [P] [US1] Implement `JAVA/net/CatalogHttp.java` base behaviour per D6: built on `ProxyConfiguration.newHttpClientBuilder()` (FR-051), automatic redirects disabled and followed by the component (at most 5), read-size cap and total deadline per call, streaming download to a file while computing SHA-256 and SHA-512, every exception re-thrown with a redacted address and the raw exception never logged; in this task only the "Update Center source" policy (no credentials)
- [X] T024 [US1] Implement `JAVA/install/InstallPlan.java` and `JAVA/install/CatalogResolver.java` (depends on T022): resolve one queue entry to a version from its entry's source and policy using `VersionPolicy`, check compatibility with the running Jenkins version, add required dependencies that are missing, disabled or too old by rules 1 and 2 of D12 (optional dependencies only when installed and too old), produce `BLOCKED` with "requires \<plugin\> \<version\>, pinned at \<version\>" for pin conflicts without touching the pin (FR-033), `FAILED` "not available from \<site\>" when the version is not listed, and `FAILED` "source unavailable" for source kind `NONE`; fill `QueueEntry.resolvedVersion`, `QueueEntry.downloadAddress` (redacted), `QueueEntry.sha256`, `QueueEntry.dependencies` and `QueueEntry.previousVersion`
- [X] T025 [US1] In `core/src/main/java/hudson/model/UpdateCenter.java`, extract the "move current file to `.bak`, move new file in" step of `DownloadJob.replace` into a `@Restricted(NoExternalUse.class)` static helper used by the existing code paths, with no behaviour change (plan.md, "Changes to existing files")
- [X] T026 [US1] Implement `JAVA/install/CatalogInstaller.java` (depends on T023, T025) per D8: download to `plugins/<id>.jpi.tmp` under the size cap of data-model.md `PluginCatalogConfiguration.maxPluginSizeMb`, compare SHA-256/SHA-512 with the verified listing (no strong checksum → fail, FR-031), require manifest `Short-Name` and `Plugin-Version` to equal the resolved id and version, place the file with the helper from T025, set `PluginManager.pluginUploaded`, record the source in data-model.md `CatalogStore.provenance` for the plugin and each installed dependency, write one INFO system-log line per download with plugin, version and redacted address (FR-054); any failure deletes the temporary file and leaves the installed copy untouched (US3-7)
- [X] T027 [US1] Implement `JAVA/install/WindowRunner.java` (depends on T024, T026) per D13: single-run lock (a second start returns "already running", FR-033), run as `ACL.SYSTEM2`, steps audit `window.started` (with `details.trigger`) → refresh listings → resolve each `QUEUED` entry independently → download up to 4 files in parallel → place files → `AWAITING_RESTART` → audit `action.*` per entry and `window.finished` with counts → `Jenkins.safeRestart` through a package-private restart seam only when at least one file was placed (FR-034, US3-8); on `RestartNotSupportedException` keep entries `AWAITING_RESTART` with that reason; does nothing while the catalog is off (FR-001); expose `windowRunning` to `CatalogQueue`
- [X] T028 [US1] Add `queue/applyNow` to `JAVA/PluginCatalog.java` (Overall/Administer, `409` if a run is in progress, audit trigger `apply-now`) and implement `JAVA/install/MaintenanceWindowWork.java` as a one-minute `PeriodicWork` that evaluates data-model.md `PluginCatalogConfiguration.maintenanceWindow` with `CronTabList.check` (including a leading `TZ=` line) and starts `WindowRunner`; no run when no window is set (US1-4), no retroactive run for missed minutes, no start while a run is in progress (edge case "Missed and overlapping windows")
- [X] T029 [US1] Implement `JAVA/install/RestartReconciler.java` per D13: after startup, move `AWAITING_RESTART` entries to `INSTALLED` when the active plugin version equals `QueueEntry.resolvedVersion`, otherwise `FAILED`; move entries found `RUNNING` to `FAILED` (interrupted); write the matching `action.*` audit records and set `QueueEntry.completedAt`

### Tests for User Story 1

- [X] T030 [P] [US1] Write `IT/CatalogEnableTest.java`: catalog off by default and no catalog action possible while off; first enable imports every installed plugin as `PINNED` with the enabling administrator (US1-1); disable and re-enable does not import or overwrite; the enable is in the audit file (FR-001, FR-002)
- [X] T031 [P] [US1] Write `IT/CatalogPermissionTest.java` for the surfaces that exist after this phase, using `MockAuthorizationStrategy` with Read-only, Steward (Read + Plugins/Install), Administrator and anonymous users: US1-5 and US1-6 (no controls and `403` for Read-only; Steward refused on entry create / update / delete, `applyNow`, settings, an id without an entry, and every `pluginManager/` and `updateCenter/` address), anonymous with Overall/Read is sent to sign-in for every POST, Overall/Manage does not imply Plugins/Install (FR-006, FR-008)
- [X] T032 [US1] Write `IT/WindowRestartTest.java` using `SignedSiteFixture` as the controller's update site and the restart seam: queue → `applyNow` installs the plugin with its required dependency and requests exactly one safe restart (US1-2, US1-3); a run that installs nothing requests none; no window configured keeps entries `QUEUED` (US1-4); a scheduled minute starts a run; removing an entry cancels its queued action and leaves the plugin installed (US1-7); checksum mismatch and wrong manifest id leave the installed file unchanged; one `JenkinsSessionExtension` case proves `AWAITING_RESTART` → `INSTALLED` after restart

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

**Goal**: Any signed-in reader files a request for a listed plugin; two different reviewers approve; the entry is created (*Latest patch* or *Pinned*) and an install is queued; the history can be exported.

**Independent Test**: spec.md, User Story 2 "Independent Test"; quickstart.md, walk-through 2.

### Implementation for User Story 2

- [X] T033 [P] [US2] Implement `JAVA/Approval.java` with the fields data-model.md `Approval.user`, `Approval.time`, `Approval.contentRevision`, `Approval.contentDigest`, `Approval.requesterIsApprover`, and `JAVA/RequestEvent.java` with data-model.md `RequestEvent.time`, `RequestEvent.user`, `RequestEvent.type`, `RequestEvent.changes`, `RequestEvent.comment`
- [X] T034 [US2] Implement `JAVA/PluginRequest.java` (depends on T033; nested `Rejection` class) with the fields data-model.md `PluginRequest.number`, `PluginRequest.requester`, `PluginRequest.filedAt`, `PluginRequest.status`, `PluginRequest.revision`, `PluginRequest.contentRevision`, `PluginRequest.kind`, `PluginRequest.pluginId`, `PluginRequest.version`, `PluginRequest.pin`, `PluginRequest.source`, `PluginRequest.justification`, `PluginRequest.approvals`, `PluginRequest.rejection`, `PluginRequest.decidedAt`, `PluginRequest.queueEntryId`, `PluginRequest.history`, and the pure state machine of data-model.md "Request state machine": edit (justification-only keeps approvals; installable-content change bumps `PluginRequest.contentRevision`, moves approvals to history as `APPROVALS_CLEARED`, FR-012), approve (once per user id, bound to `Approval.contentRevision` and a SHA-256 `Approval.contentDigest` over the installable content, stale `PluginRequest.revision` refused), reject (comment mandatory), immutability after a decision (FR-014); in this phase only `PluginRequest.kind` = `LISTED` is accepted
- [X] T035 [P] [US2] Write `UNIT/PluginRequestStateTest.java` (depends on T034) covering US2-3 to US2-8, the stale-revision guard, the content digest changing with each installable field, and `Approval.requesterIsApprover`
- [X] T036 [US2] Implement `JAVA/RequestStore.java` (depends on T034): one `requests/<number>.xml` per request, numbers taken from data-model.md `CatalogStore.nextRequestNumber`, a single lock for request transitions with the lock order of D14, create / edit / approve / reject operations that require `User.current()` to be a real user, and the atomic "Effect of `APPROVED`" step of data-model.md (create the entry with `PINNED` or `LATEST_PATCH`, or keep the existing entry's policy and set its source; queue an `INSTALL` with `QueueEntry.requestNumber`, as `BLOCKED` "outside version policy" when the entry's policy does not allow the version, FR-016, FR-017, US2-9) so that simultaneous decisions produce exactly one transition, one entry and one queue entry; audit `request.filed` / `request.edited` / `request.approval` / `request.approvals-cleared` / `request.approved` / `request.rejected` / `entry.added` / `entry.edited` / `queue.queued` / `queue.blocked` (never the justification text)
- [X] T037 [US2] Add the request endpoints to `JAVA/PluginCatalog.java` and `JAVA/PluginRequest.java` per contracts/http-endpoints.md "Request actions" and "Form validation": `requests/create` (signed-in user with Overall/Read, FR-009), `requests/<n>/update` (requester only, FR-011), `requests/<n>/approve` and `requests/<n>/reject` (Plugins/Install, `revision` parameter, `409` on stale revision or non-pending request with the current content re-displayed, `400` on a rejection without comment), `requests/searchPlugins?q=` (Update Center plugins: id, title, newest version, offering sources), and Stapler routing for `requests/`, `requests/new` and `requests/<n>/`
- [X] T038 [US2] In `JAVA/CatalogQueue.java`, when an entry that has `QueueEntry.requestNumber` reaches a completed status, append a `QUEUE_OUTCOME` event to that request through `RequestStore` (data-model.md "Status transitions", last paragraph)
- [X] T039 [P] [US2] Build `RES/PluginCatalog/requests.jelly` (list with status filter, number, plugin, version, requester, status, approvals count) and `RES/PluginCatalog/newRequest.jelly` (plugin search field backed by `searchPlugins`, optional version, "pin to this version", mandatory justification with the limit of data-model.md `PluginRequest.justification`) with their `.properties` files, and the search behaviour in `JS/index.js`; anonymous visitors of `requests/new` are sent to sign-in (US2-11)
- [X] T040 [US2] Build `RES/PluginRequest/index.jelly` and `RES/PluginRequest/edit.jelly` with `.properties` (depends on T037): everything FR-010 requires reviewers to see (plugin, version that would be installed, source, dependencies and the source each would come from via `CatalogResolver`, active security warnings for the plugin and its dependencies, prominent notices for a source change of an installed or catalogued plugin and for a version-policy conflict), current approvals with the "approver is also the requester" mark (US2-4), full history, **Approve** / **Reject** forms carrying `revision` only for Plugins/Install, **Edit** only for the requester while `PENDING`, link to the resulting queue entry, **Export** link for the permitted roles
- [X] T041 [US2] Implement `JAVA/RequestExport.java` and the `requests/<n>/export` endpoint in `JAVA/PluginRequest.java` exactly per contracts/request-export.md: permission (requester, Plugins/Install, Overall/Administer, Overall/SystemRead; others `403`), response headers, shape (`Approval.requesterIsApprover` is exported as `approverIsRequester`), ISO-8601 UTC times, complete time-ordered history, `queue` null until something is queued, redacted addresses (FR-018)

### Tests for User Story 2

- [X] T042 [US2] Write `IT/RequestApprovalTest.java`: US2-1 to US2-11 end to end through the web endpoints, two threads approving at once (exactly one `APPROVED` transition, one entry, one queue entry), approval and rejection racing (first recorded wins, the other gets `409`), approval with a stale revision refused, an approver who lost Plugins/Install cannot approve while an earlier approval still counts (edge case "Approver loses permission"), the export matches contracts/request-export.md including the queue outcome after a run, and `filedAt` / `decidedAt` / queue `completedAt` allow the FR-056 measures to be computed

**Checkpoint**: User Stories 1 and 2 both work; a plugin reaches the controller with no administrator action after the catalog is enabled (SC-002)

---

## Phase 5: User Story 3 - Staying patched without installing known-vulnerable versions (Priority: P2)

**Goal**: Windows upgrade *Latest patch* / *Latest* entries automatically, never install a version with an active security warning, and isolate failures.

**Independent Test**: spec.md, User Story 3 "Independent Test"; quickstart.md, walk-through 5.

### Implementation for User Story 3

- [X] T043 [US3] Add listing parsing to `JAVA/listing/SiteListing.java`: build a listing from `update-center.json` content (one version per plugin) and merge `plugin-versions.json` content (all versions) per D4; add `UNIT/SiteListingParseTest.java` (both files, JSONP wrapper, missing checksums, entries without `plugin-versions.json`)
- [X] T044 [US3] Extend `JAVA/listing/ListingService.java` (depends on T043) to fetch `plugin-versions.json` next to the Update Center's `update-center.json` through `CatalogHttp`, only during a run and only when an action needs a version other than the newest (D4), verify its signature with the Update Center's existing rule, apply the size cap (default 64 MB, `SystemProperties`), discard it after the run, and fall back to "newest version only" when it is missing, too large or fails verification
- [X] T045 [US3] Extend `JAVA/install/WindowRunner.java` and `JAVA/install/CatalogResolver.java` with the automatic upgrade sweep of FR-030: for every installed entry with `LATEST_PATCH` or `LATEST` and no open queue entry, select a candidate with `VersionPolicy.select` (respecting data-model.md `CatalogEntry.excludedVersion`) and, if there is one, create an `UPGRADE` queue entry with `QueueEntry.queuedBy` = `window` and `QueueEntry.causedBy` = the requester of the entry's originating request or else `CatalogEntry.addedBy` (FR-049); `PINNED` entries are never touched (US3-4); clear `CatalogEntry.excludedVersion` when a higher version has been installed
- [X] T046 [US3] Add the security-warning check to `JAVA/install/CatalogResolver.java` (FR-032, D12): using `UpdateSiteWarningsConfiguration` (ignored warnings excluded) and `UpdateSite.Warning.isRelevantToVersion`, any plugin in the plan (main plugin or dependency) with an active warning turns the whole action into `SKIPPED_SECURITY_WARNING` with `QueueEntry.reason` naming the plugin and `QueueEntry.advisoryUrl` set (US3-5, US3-6); expose the same check as a reusable method for the request page and rollback
- [X] T047 [P] [US3] Show outcomes in `RES/PluginCatalog/queue.jelly` and `RES/PluginCatalog/index.jelly`: localized status labels for every value of FR-046, the reason text, the advisory link for *Skipped — security warning*, "window (caused by \<user\>)" attribution, and the note on `LATEST_PATCH` entries whose version has no numeric major.minor (D11)

### Tests for User Story 3

- [X] T048 [US3] Write `IT/VersionPolicyWindowTest.java` with `SignedSiteFixture` publishing several versions: US3-1 to US3-8, the dependency pin conflict (*Blocked — requires … pinned at …*, pin unchanged), a failing download next to a succeeding one in the same run, "not available from \<site\>" when the version disappears, and no warning-carrying version installed as main plugin, automatic upgrade or dependency (SC-003, SC-004)

**Checkpoint**: Approved plugins stay current and warning-carrying versions are never installed

---

## Phase 6: User Story 4 - Rolling back a bad upgrade (Priority: P2)

**Goal**: A Steward restores the previous version of a catalog plugin at the next window or at once, and the bad version is not re-installed automatically.

**Independent Test**: spec.md, User Story 4 "Independent Test".

### Implementation for User Story 4

- [X] T049 [US4] Add rollback to `JAVA/install/CatalogInstaller.java` and `JAVA/install/CatalogResolver.java`: when the Plugin Manager keeps a previous version (`PluginWrapper.getBackupVersion()`), restore `<id>.bak` the way `PluginDowngradeJob` does; otherwise install the chosen `QueueEntry.requestedVersion` from the entry's source listing (including `plugin-versions.json`) through the normal download-and-verify path, allowing a version lower than the installed one only for `ROLLBACK` actions (FR-041); set data-model.md `CatalogEntry.excludedVersion` to the version rolled back from (FR-043); refuse targets with an active warning using the check from T046 (FR-044)
- [X] T050 [US4] Add `entry/<pluginId>/rollback` to `JAVA/PluginCatalog.java` per contracts/http-endpoints.md (Plugins/Install; `version` accepted only when no previous version is kept; `now` boolean; `409` with the advisory link and the "an administrator can do this in Manage Jenkins → Plugins" note when the target has an active warning, US4-5; refused for ids without an entry, US4-6) and a `rollback-now` run in `JAVA/install/WindowRunner.java` that takes the single-run lock, processes only that entry and requests a safe restart (FR-042)
- [X] T051 [US4] Extend `JAVA/install/RestartReconciler.java` to finish `ROLLBACK` entries as `ROLLED_BACK` (audit `action.rolled-back`) when the active version equals the target, otherwise `FAILED`
- [X] T052 [P] [US4] Add **Roll back** and **Roll back now** to `RES/PluginCatalog/index.jelly` (Plugins/Install only, only for installed plugins with an entry): shows the kept previous version, or a chooser of the versions the entry's source still lists when none is kept (US4-3), with a confirmation that names the restart for **Roll back now**

### Tests for User Story 4

- [X] T053 [US4] Write `IT/RollbackTest.java`: US4-1 to US4-6, the rolled-back-from version not re-installed by the next two runs while a newer version is (US4-4), an explicit **Upgrade** clears the exclusion, and `ROLLED_BACK` after the restart reconciler

**Checkpoint**: Delegated upgrades can be undone without an administrator

---

## Phase 7: User Story 5 - In-house plugins from a private update site (Priority: P2)

**Goal**: Stewards register private, certificate-pinned, optionally token-protected update sites that supply only the plugins the catalog names them for, with the token never exposed.

**Independent Test**: spec.md, User Story 5 "Independent Test"; quickstart.md, walk-through 3.

### Implementation for User Story 5

- [X] T054 [P] [US5] Implement `JAVA/CatalogSite.java` and `JAVA/PendingSiteChange.java` with the fields data-model.md `CatalogSite.id`, `CatalogSite.displayName`, `CatalogSite.address`, `CatalogSite.certificatePem`, `CatalogSite.token` (never exported, never rendered), `CatalogSite.tokenParameterName`, `CatalogSite.owner`, `CatalogSite.createdAt`, `CatalogSite.pendingChange`, and `PendingSiteChange.newAddress`, `PendingSiteChange.newCertificatePem`, `PendingSiteChange.proposedBy`, `PendingSiteChange.proposedAt`; validation on save: `https` required when a token is set (FR-025), no user-info in the address, loopback and link-local addresses refused for non-administrators (D15); derived certificate subject, SHA-256 thumbprint and validity dates
- [X] T055 [US5] Implement `JAVA/CatalogSites.java` (depends on T054): `sites.xml` as an ordered list whose order is the site order (data-model.md `CatalogSite`, "list position", FR-027), add at the end with the caller as owner, edit, delete (also drops the cached listing; entries keep `SourceRef.siteId` and read as `NONE`, FR-022), move, owner reassignment by administrators, the `ACTIVE` / `CHANGE_PENDING` state machine of data-model.md `PendingSiteChange` (propose when a non-administrator changes address or certificate of a site used by at least one entry, confirm only by a different user, discard by proposer or administrator, FR-023, D15), the "owner while holding Plugins/Install, or administrator" rule for every change, and audit `site.added` / `site.edited` (changed field names only) / `site.change-proposed` / `site.change-confirmed` / `site.change-discarded` / `site.deleted` / `site.reordered`
- [X] T056 [P] [US5] Implement `JAVA/listing/PinnedCertificateSignatureValidator.java` per D5: subclass of `JSONSignatureValidator` whose `loadTrustAnchors` returns only the site's registered certificate; `checkValidity()` on that certificate and a `WARNING` result both count as failure (FR-020)
- [X] T057 [US5] Add the private-site policy to `JAVA/net/CatalogHttp.java` per D6 and D7: the token is appended in memory as query parameter data-model.md `CatalogSite.tokenParameterName` only when the request is `https` and host and port equal those of `CatalogSite.address`; never on another host, never after a cross-host redirect, never in an exception message, log line or returned address (FR-024, FR-025)
- [X] T058 [US5] Extend `JAVA/listing/ListingService.java` (depends on T055, T056, T057) to refresh each `ACTIVE` private site at the start of a run: fetch `update-center.json` and optional `plugin-versions.json`, verify both with `PinnedCertificateSignatureValidator` (skipped, and reported as "not checked", only when `DownloadService.signatureCheck` is off), cache the verified listing in memory and under `plugin-catalog/cache/`, keep `lastRefresh` / `lastResult`; a site that is unreachable, fails verification or is `CHANGE_PENDING` supplies nothing; private sites are never consulted while the catalog is off (FR-001) and never added to `UpdateCenter.getSites()` (D2)
- [X] T059 [US5] Extend `JAVA/install/CatalogResolver.java` and `JAVA/install/CatalogInstaller.java` for source kind `SITE` (depends on T058): resolve the main plugin only from the site named by `CatalogEntry.source`; apply all three dependency rules of D12 using data-model.md `CatalogStore.provenance` so a private site supplies a dependency only under FR-026 (US5-4); fail affected actions with the fixed reasons "site signature not valid", "site change awaiting confirmation", "source unavailable" or "not available from \<site\>" while other sites' actions proceed (US5-3, US5-8, US5-9); download through the private-site policy of `CatalogHttp` and store only redacted download addresses
- [X] T060 [US5] Add the site endpoints to `JAVA/PluginCatalog.java` and `JAVA/CatalogSite.java` per contracts/http-endpoints.md "Site actions" and "Form validation": `sites/create`, `sites/<id>/update` (empty `token` keeps the stored one, `removeToken` clears it, `owner` only for administrators), `confirmChange`, `discardChange`, `delete`, `move` (`direction` or `position`), `testConnection` (returns only the JSON object defined in the contract, shares the per-user limiter when it exists, FR-021), `sites/checkCertificate`, and `sites/convert` (**Manage as private site**: Overall/Administer, creates a `CatalogSite` from an Update Center site and removes that one in the same action, audit `site.converted`, FR-007)
- [X] T061 [P] [US5] Build `RES/PluginCatalog/sites.jelly` (sites in order ahead of "Update center": name, redacted address, owner, certificate subject / thumbprint / validity, "token set: yes/no", state, last refresh result, pending-change notice with **Confirm** / **Discard**, **Move up** / **Move down** buttons, the "signature checking disabled" warning) and `RES/CatalogSite/configure.jelly` with `help-*.html` (token field always rendered empty with a "remove token" checkbox, certificate details from `checkCertificate`, **Test connection**, read-only for Overall/SystemRead), plus their `.properties` files
- [X] T062 [US5] Add to `JS/index.js` and `JS/index.scss` (depends on T061): drag-and-drop reorder of the sites list with `registerSortableDragDrop` from `src/main/js/sortable-drag-drop.js` posting to `sites/<id>/move`, the keyboard-operable **Move up** / **Move down** alternative (FR-027), and the **Test connection** button that renders plugin count, signature result and error category as text
- [X] T063 [US5] Offer private sites as sources (depends on T058): `requests/searchPlugins` in `JAVA/PluginCatalog.java` also searches `ACTIVE` private sites and lists the sites offering an id in site order; `RES/PluginCatalog/newRequest.jelly`, `RES/PluginRequest/edit.jelly` and the entry forms in `RES/PluginCatalog/index.jelly` preselect the first offering site (FR-027) and submit `siteId`; `RES/PluginRequest/index.jelly` shows the source-change notice of FR-010 when the requested site differs from the plugin's current source

### Tests for User Story 5

- [X] T064 [US5] Write `IT/PrivateSiteTest.java` with `SignedSiteFixture`: US5-1 to US5-5 and US5-7 to US5-9, a listing signed by another certificate, an expired registered certificate, `git` listed on a private site is not taken over directly or as a dependency before a request or administrator names the site (SC-005), a Steward's address or certificate change supplies nothing until a different user confirms while an administrator's edit applies at once, site reorder changes no installed or catalogued plugin's source, a former Steward cannot manage their site, **Manage as private site** leaves Manage Jenkins → Plugins otherwise unchanged, and `testConnection` returns only the contract's fields
- [X] T065 [US5] Write `IT/TokenSecrecyTest.java` (SC-007, US5-6): run register → request → two approvals → run against a token-protected HTTPS fixture site, then search every catalog page as owner, administrator and auditor, the site form, `queue/api/json` and `api/xml`, the request export, all captured log records, and every file under `plugin-catalog/` except `sites.xml` for the token value (and `sites.xml` for its clear text); assert from the fixture's request log that the token was sent only to the site's own host over HTTPS and not after a redirect to another host; assert a tokenised site with an `http` address is rejected on save

**Checkpoint**: In-house plugins are first-class and cannot displace public ones without approval

---

## Phase 8: User Story 6 - Requesting a plugin from a vendor's link (Priority: P3)

**Goal**: A requester pastes a vendor link, sees a preview or a safe diagnostic within 20 seconds, and exactly the reviewed file is what gets installed.

**Independent Test**: spec.md, User Story 6 "Independent Test"; quickstart.md, walk-through 4.

### Implementation for User Story 6

- [X] T066 [P] [US6] Implement `JAVA/net/DestinationPolicy.java` per D9 (scheme, no user-info, every resolved address checked, always-refused ranges including the controller's own addresses and root-URL host, private ranges refused unless the host is in data-model.md `PluginCatalogConfiguration.allowedInternalHosts`, package-private test hook per D19) and `UNIT/DestinationPolicyTest.java` (loopback, any-local, link-local and `169.254.169.254`, `fe80::/10`, multicast, IPv4-mapped / compatible / NAT64 forms, each private range with and without the allow list, user-info, non-http schemes)
- [X] T067 [P] [US6] Implement `JAVA/net/FetchLimiter.java` per D10 (per user 10 fetches per 10 minutes and 2 at a time, 4 at a time controller-wide, `SystemProperties`-tunable) and `UNIT/FetchLimiterTest.java`; use it in the `testConnection` endpoint of `JAVA/PluginCatalog.java`
- [X] T068 [P] [US6] Implement `JAVA/LinkPreview.java` with the fields data-model.md `LinkPreview.outcome`, `LinkPreview.fetchedAt`, `LinkPreview.pluginId`, `LinkPreview.version`, `LinkPreview.requiredCore`, `LinkPreview.dependencies`, `LinkPreview.size`, `LinkPreview.listedPluginIds`, `LinkPreview.sha256`, `LinkPreview.fingerprintState`, `LinkPreview.httpStatus`, `LinkPreview.contentType`, `LinkPreview.excerpt`, and add data-model.md `PluginRequest.preview` to `JAVA/PluginRequest.java` with `LINK` accepted as `PluginRequest.kind` (`PluginRequest.pin` forced true, previewed `pluginId` / `version` / `sha256` included in the installable content and its digest, approval guard `LinkPreview.fingerprintState` = `RECORDED`, FR-015)
- [X] T069 [US6] Add the source-link policy to `JAVA/net/CatalogHttp.java` (depends on T066): `DestinationPolicy` applied to the first address and every redirect before connecting, no credentials, cookies, tokens or session information sent (FR-038), 20 s total deadline, 5 MB read cap and 5 redirects for previews, the data-model.md `PluginCatalogConfiguration.maxPluginSizeMb` cap and a 10-minute deadline for fingerprint and install downloads (D9 "Limits")
- [X] T070 [US6] Implement `JAVA/preview/LinkPreviewer.java` (depends on T067, T068, T069) per D10: fetch under `FetchLimiter`, classify by content (plugin file → manifest details; update-site listing → `LinkPreview.listedPluginIds` and, once chosen, that plugin's details and file address as `SourceRef.resolvedFileAddress`; anything else → `DIAGNOSTIC` with status, declared content type and an excerpt within the limit of data-model.md `LinkPreview.excerpt`), map deadline, refused destination, limiter and oversize to `TIMEOUT`, `NOT_PERMITTED`, `RATE_LIMITED`, `TOO_LARGE`, and record the SHA-256 when the whole file was read
- [X] T071 [US6] Implement `JAVA/preview/FingerprintTask.java` (depends on T070): background complete download of `SourceRef.resolvedFileAddress` under the source-link policy when the preview could not read the whole file, moving `LinkPreview.fingerprintState` from `PENDING` to `RECORDED` or `FAILED` and storing `LinkPreview.sha256` and `SourceRef.sha256`
- [X] T072 [US6] Extend `JAVA/RequestStore.java`, `JAVA/PluginRequest.java` and `JAVA/PluginCatalog.java` for link requests (depends on T070, T071) per contracts/http-endpoints.md: `requests/create` with `kind=LINK` and `link` runs the preview inside the POST, refuses links with embedded sign-in details with an explanation, returns `429` when the limiter refuses; `requests/<n>/update` re-fetches when the link changed and accepts `chosenPluginId`; `requests/<n>/refreshPreview` re-fetches and clears approvals when the result identifies a different plugin, version or content (FR-012), adding `PREVIEW_REFRESHED` events; `approve` returns `409` on a failed preview or missing fingerprint; approval creates a `PINNED` entry with source kind `LINK`, `SourceRef.linkAddress` (redacted), `SourceRef.resolvedFileAddress` and `SourceRef.sha256` (FR-040)
- [X] T073 [US6] Extend `JAVA/install/CatalogInstaller.java` and `JAVA/install/CatalogResolver.java` for source kind `LINK`: download `SourceRef.resolvedFileAddress` under the source-link policy, install only when SHA-256, manifest id and version equal what was approved, otherwise `FAILED` "content changed since approval" (FR-037, US6-8); dependencies by rules 1 and 2 of D12 only; the displayed `QueueEntry.downloadAddress` is the redacted address
- [X] T074 [US6] Extend the request views `RES/PluginCatalog/newRequest.jelly`, `RES/PluginRequest/edit.jelly` and `RES/PluginRequest/index.jelly` with their `.properties`: link input as the alternative to the plugin search, plugin chooser for a previewed listing (US6-2), preview block (id, version, required Jenkins version, dependencies, size, fingerprint or "fingerprint pending"), timeout / not-permitted / rate-limited / too-large messages, the diagnostic block (status, content type, excerpt inside an escaped `<pre>`) rendered only for the requester, Plugins/Install, Overall/Administer and Overall/SystemRead while others see "preview failed" (FR-036, US6-6), **Refresh preview** for the requester, and the prominent "approval would replace \<plugin\> with the file from the link" notice (US6-9)

### Tests for User Story 6

- [X] T075 [US6] Write `IT/SourceLinkPreviewTest.java` with `SignedSiteFixture` and the destination-rule test hook: US6-1 to US6-9, a redirect to a refused address fetches nothing from it, more than 5 redirects, an HTML response containing script is shown only as text, the excerpt is hidden from an unrelated reader and absent from the export and audit records, no cookie / authorization header / site token reaches the link's server, the per-user limit returns `429`, approval refused while the fingerprint is pending or failed, a file changed after approval is not installed (SC-006), and every preview POST answers within 20 seconds (SC-008)

**Checkpoint**: Vendor links work without widening what the controller can be made to fetch or install

---

## Phase 9: User Story 7 - Following and auditing everything (Priority: P3)

**Goal**: Readers follow the queue and history, the machine-readable queue matches its contract, auditors can read everything and change nothing, and every action is in the audit trail.

**Independent Test**: spec.md, User Story 7 "Independent Test".

### Implementation for User Story 7

- [X] T076 [US7] Complete `RES/PluginCatalog/queue.jelly` and add `RES/PluginCatalog/history.jelly` with `.properties`: every column of FR-045 (plugin, action type, resolved version, source, redacted download address, SHA-256, dependencies pulled in, who queued it and the causing user, originating request link, status with reason, timestamps); the history page lists completed entries of the last 400 days newest first
- [X] T077 [US7] Add retention to `JAVA/CatalogQueue.java` (FR-048, D16): remove completed entries more than 400 days after `QueueEntry.completedAt` on load and once a day (a `PeriodicWork` in the same file), never `BLOCKED` or other open entries, never requests; the same boundary applies to the page, `api/json` and `api/xml`
- [X] T078 [US7] Make every catalog surface readable and unchangeable with Overall/SystemRead alone (US7-4): in `JAVA/PluginCatalog.java`, `JAVA/CatalogSite.java`, `JAVA/PluginRequest.java` and `JAVA/PluginCatalogConfiguration.java` allow the read views (including `sites/<id>/configure` and the settings section in read-only form, the diagnostic excerpt and the export) and keep every POST refused; verify in the Jelly views that each change control is rendered only under its own permission check
- [X] T079 [P] [US7] Write `IT/QueueApiTest.java` against contracts/queue-api.md: field names, enum values and null rules of `queue/api/json`, `api/xml` availability, `tree` / `depth`, Overall/Read required, download addresses without user-info, query or fragment for a token-protected site (US7-2), an entry completed 399 days ago listed and one completed 401 days ago not (US7-3), `queuedBy` = `window` with `causedBy` set for automatic upgrades (FR-049), rollback rate derivable from the statuses (FR-056)
- [X] T080 [P] [US7] Write `IT/AuditTrailTest.java`: perform each action of contracts/audit-log.md once (settings changes, entry add / edit / remove, request file / edit / approval / approvals cleared / approved / rejected, site add / edit / change proposed / confirmed / discarded / reorder / delete / convert, queue / cancel / blocked, scheduled run, **Apply now**, **Roll back now**, install / rollback / failure / skip results) and assert one record each with actor, ISO-8601 UTC time, target and `causedBy` for window actions, the same line on logger `jenkins.plugins.catalog.audit`, no token, query string, excerpt or justification text in any record, and deletion of monthly files older than 14 months (FR-055, SC-010)
- [X] T081 [US7] Complete `IT/CatalogPermissionTest.java` as the full matrix of FR-008: every GET and POST address of contracts/http-endpoints.md against Read-only, requester, Steward, site owner vs. other Steward, SystemRead-only, Administrator and anonymous-with-read, asserting the documented status (`403`, sign-in redirect, `409` while the catalog is off) and that no page rendered for a user contains a control whose POST that user would be refused

**Checkpoint**: All user stories are independently functional and attributable

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Requirements that span stories, and final validation

- [X] T082 [P] Accessibility pass over all views in `RES/PluginCatalog/`, `RES/PluginRequest/`, `RES/CatalogSite/` and `RES/PluginCatalogConfiguration/` and the behaviour in `JS/index.js` for WCAG 2.1 AA (FR-053, SC-013): labels and accessible names, focus order and visible focus, status changes announced, table headers, colour-independent status, every task completable by keyboard only including site reorder
- [X] T083 [P] Add a hostile-text case to `IT/CatalogPermissionTest.java` (FR-052): plugin title, site name, notes, justification, rejection comment, response excerpt and address containing markup are rendered escaped on every catalog page and never executed
- [X] T084 [P] Review `RES/Messages.properties` and every view `.properties` file for completeness (no hard-coded user-visible text in Java, Jelly or `JS/index.js`), and review all new classes under `JAVA/` for `@Restricted(NoExternalUse.class)` and `@since TODO` on the permission constant
- [X] T085 Add a regression case to `IT/CatalogEnableTest.java` for FR-007: with the catalog enabled and a private site registered, `pluginManager/` pages, available-plugin lists and `UpdateCenter.getSites()` are identical to before for an administrator, and administrator-configured custom update sites keep their position
- [X] T086 Add a timing case to `IT/WindowRestartTest.java` for SC-009: a run with 40 queued actions against the local fixture uses at most 4 parallel downloads and reaches the restart request well inside the 15-minute budget; record the measured memory cost of reading `plugin-versions.json` noted as a risk in research.md D4
- [X] T087 Run `mvn spotless:apply`, the Checkstyle / SpotBugs build for `core` and `test`, and `yarn lint`; fix every finding in the new code
- [X] T088 Run quickstart.md end to end: the build and both test commands, then the five manual walk-throughs; confirm the three "Done when" conditions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story dependencies below
- **Polish (Phase 10)**: Depends on all user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1) ─┬─▶ US2 (P1) ───▶ US6 (P3) ─┐
                                   └─▶ US3 (P2) ─┬─▶ US4 (P2) ─┼─▶ US7 (P3) ─▶ Polish
                                                 └─▶ US5 (P2) ─┘
```

- **US1 (P1)**: After Foundational. No dependency on other stories. Provides resolver, installer, window and queue that every later story uses.
- **US2 (P1)**: After US1 (approval creates entries and queues installs that US1 carries out).
- **US3 (P2)**: After US1. Independent of US2.
- **US4 (P2)**: After US1; uses the warning check (T046) and `plugin-versions.json` (T044) from US3.
- **US5 (P2)**: After US1; uses `plugin-versions.json` parsing (T043) from US3. T063 and the request parts of T064 / T065 need US2; with US1 alone a private site can still be tested through an administrator-set entry source.
- **US6 (P3)**: After US2. T067's use in `testConnection` needs US5 (skip that line if US5 is not built yet).
- **US7 (P3)**: T076, T077 and T079 need only US1; T078, T080 and T081 cover every earlier story and come last.

### Within Each User Story

- Models before stores, stores before endpoints, endpoints before views
- Implementation before that story's integration test; the test must pass at the checkpoint
- Tasks that name the same file run in the order listed (`PluginCatalog.java`, `CatalogResolver.java`, `CatalogInstaller.java`, `WindowRunner.java`, `ListingService.java`, `Messages.properties` and the Jelly views are each touched by several tasks)

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: T005 – T009 in parallel; then T010 → T011, T012 → T013 → T014 → T015
- US1: T020, T021 and T023 in parallel with T016 – T019; T030 and T031 in parallel once the implementation is done
- US2: T033 first; T035 and T039 in parallel with T036 – T038
- US3: T047 in parallel with T044 – T046
- US5: T054 and T056 in parallel; T061 in parallel with T057 – T060
- US6: T066, T067 and T068 in parallel
- US7: T079 and T080 in parallel
- Polish: T082, T083 and T084 in parallel
- Across stories, once US1 is complete: US2, US3 and US5 touch mostly different files and can be staffed separately, but all three edit `CatalogResolver.java` / `PluginCatalog.java`, so merge in priority order

---

## Parallel Example: User Story 1

```bash
# After T016–T019 are under way, these touch files nobody else is editing:
Task: "T020 Build the queue page RES/PluginCatalog/queue.jelly"
Task: "T021 Implement the listing model in JAVA/listing/"
Task: "T023 Implement JAVA/net/CatalogHttp.java base behaviour"

# When the implementation is complete:
Task: "T030 Write IT/CatalogEnableTest.java"
Task: "T031 Write IT/CatalogPermissionTest.java"
```

## Parallel Example: User Story 6

```bash
Task: "T066 Implement JAVA/net/DestinationPolicy.java and UNIT/DestinationPolicyTest.java"
Task: "T067 Implement JAVA/net/FetchLimiter.java and UNIT/FetchLimiterTest.java"
Task: "T068 Implement JAVA/LinkPreview.java and the preview field on PluginRequest"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `mvn -pl core test -Dtest='jenkins.plugins.catalog.*Test'`, `mvn -pl test test -Dtest='jenkins.plugins.catalog.*Test'`, and quickstart.md walk-through 1
5. Demo: a Steward installs from an administrator-approved list without Overall/Administer

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate → MVP
3. US2 → validate → the headline flow (request, two approvals, install) works; this is the first increment worth showing to design partners
4. US3 → validate → automatic patching and the security-warning guarantee
5. US4 → validate → rollback
6. US5 → validate → private sites
7. US6 → validate → source links (highest-risk story; plan a security review of T066, T069 – T073 before release)
8. US7 + Polish → validate with the full permission matrix, audit and token-secrecy tests

### Parallel Team Strategy

1. Whole team: Setup + Foundational, then US1 (one developer each on resolver / installer / window, endpoints / views, tests)
2. After US1: Developer A takes US2 then US6; Developer B takes US3 then US4; Developer C takes US5
3. US7 and Polish together at the end

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Field constraints are defined once, in data-model.md; tasks cite `Entity.field` and do not restate them

### Decisions made while generating these tasks (nobody was available to ask)

1. **Tests are included.** The spec does not ask for TDD, but plan.md and quickstart.md name the test classes and make them a completion condition, so each story has test tasks after its implementation tasks.
2. **Constitution**: `.specify/memory/constitution.md` is still the unfilled template; the working gates in plan.md were used instead and are listed under "Rules that apply to every task".
3. **Names that differ between documents**: data-model.md calls the queue store `QueueStore`; plan.md names the class `CatalogQueue` and that name is used. `QueueEntry.sourceLabel` is exported as `source` (contracts/queue-api.md) and `Approval.requesterIsApprover` as `approverIsRequester` (contracts/request-export.md). `Rejection` and `ResolvedDependency` have no file in plan.md and are nested classes of `PluginRequest` and `QueueEntry`.
4. **Story placement**: `VersionPolicy` (with its unit test) is foundational because US1, US2 and US3 all need it. A basic queue page and the exported queue bean are in US1 / Foundational because US1 cannot be tested without them; US7 completes columns, history, retention and the contract test. `LinkPreview` and `PluginRequest.preview` are added in US6, so US2 ships listed-plugin requests only. `CatalogHttp` is created in US1 with the credential-free policy; the token policy is added in US5 and the source-link policy in US6.
5. **`SignedSiteFixture` serves HTTPS** as well as HTTP, because a token is only ever sent over `https` (FR-025). This needs a test-only way for `CatalogHttp` to trust the fixture's certificate; it should be a package-private seam like the destination-rule hook in research D19, not a system property.
6. **US5 before US6 for `FetchLimiter` in `testConnection`**: research D10 shares the limiter with **Test connection**; since the limiter is built in US6, T067 wires it into the US5 endpoint afterwards.
7. **Unconfirmed product points** listed in research.md section 3 (approval clearing, private-site precedence, token redaction, restricted link fetching, *Latest patch* for continuous-delivery versions, administrators skipping site-change confirmation, DNS-rebinding residual risk, strong checksums required) are implemented as decided there; no task waits on them.

### Decisions and deviations recorded during implementation (nobody was available to ask)

1. **T003 — no binary plugin files in the tree.** `SignedSiteFixture` builds its plugin files (manifest-only `.hpi` archives) and signs its listings at test time. Only the test-only key stores and certificates (`site-signing`, `other-signing`, `expired-signing`, `https-server`, each as `.p12` and `.pem`) are checked in under `test/src/test/resources/jenkins/plugins/catalog/`.
2. **T032 — no `JenkinsSessionExtension` case.** The plugin manager of the test harness is shared by all tests of a JVM and does not load a replaced plugin file again, so a restarted session cannot show the new version. The restart is stood in for by `CatalogHarness.completeRestart` (loads the placed files, makes replaced versions the active ones, runs `RestartReconciler.reconcile()`); for the same reason every test uses plugin ids of its own (`CatalogHarness.id`). The real path — safe restart, then `AWAITING_RESTART` → `INSTALLED` — was checked by hand on a running controller (see 9). The checksum-mismatch case of this task is in `VersionPolicyWindowTest`, the wrong-manifest case in `WindowRestartTest`.
3. **T061 — no `help-*.html` files for the site form.** The fields of `RES/CatalogSite/configure.jelly` carry their explanation as visible descriptions next to the field, because the form is not a `Describable` form and has no help buttons to attach help files to.
4. **Rollback targets from the Update Center (T050, T052; research D4).** D4 says the version history of the Update Center is fetched only during a window and then dropped. The catalog page also needs it to offer rollback targets when no previous version is kept (US4-3), so `ListingService.getUpdateCenterListingWithHistory()` keeps the last history behind a `SoftReference` and fetches it in the background on first use. Noted in research.md D4 together with the measurement of T086.
5. **Kept previous version.** The catalog looks for `<id>.bak` in the plugin manager's directory (`PluginManager.rootDir`), where it and the Plugin Manager put it, instead of `PluginWrapper.getBackupFile()`. Both are the same file on a controller; they differ only in the test harness.
6. **Existing code touched outside the feature package:** `hudson.model.UpdateCenter` gained two `@Restricted(NoExternalUse.class)` static helpers, `replacePluginFile` and `restorePluginBackup`, which the existing install and downgrade jobs now call (same steps as before, moved); `webpack.config.js` gained the `pages/plugin-catalog` entry.
7. **Behaviour settled while writing the tests:** a version that was skipped for a security warning is tried again once the warning no longer applies; `causedBy` of a result that comes from a request names the requester (contracts/audit-log.md); `confirmChange` and `discardChange` answer `403` to a caller who may not use them before they look at anything else; dependency fields of the queue data are visible at the default depth, as in contracts/queue-api.md; a request may name a private site whose listing cannot be verified at that moment — it is then not offered by the plugin search, and nothing is installed from it until it verifies.
8. **T086 — measured:** 40 queued actions against the local fixture: at most 4 parallel downloads, well under two minutes (`WindowRestartTest`). Memory for the public `plugin-versions.json`: see research.md D4.
9. **T087 / T088 — what was run.** `mvn spotless:apply` (core, test); `mvn -pl core,war install -Dtest='jenkins.plugins.catalog.*Test'` with Checkstyle and SpotBugs: success, 75 unit tests; `mvn -pl test test -Dtest='jenkins.plugins.catalog.*Test'` with Checkstyle: success, 77 tests, plus the case added to `WindowRestartTest` afterwards (9 of 9 in that class); `eslint .`, `prettier --check .`, `stylelint src/main/scss` and `webpack --mode production`: clean (Yarn is not installed on the build machine, so the tools were called directly, and the Maven build there did not rebuild the front-end bundles). SpotBugs was not run for the `test` module. Walk-throughs 1, 2, 4 and 5 of quickstart.md were done against a controller started from the built war, over HTTP with `curl` rather than in a browser: catalog off/on, entry, Steward install, refusals for a Steward and a reader, **Apply now**, safe restart and *Installed*; request with two approvals, the same Steward approving twice, export; links to a plugin file, to an HTML page, to the controller itself and to `169.254.169.254`; an invalid schedule refused, a scheduled window on the minute, no restart for an empty window. **Not done by hand:** walk-through 3 (private HTTPS site with a token; covered only by `PrivateSiteTest` and `TokenSecrecyTest`), any check in a real browser (rendering, the script of the page, keyboard use, screen reader), and the accessibility pass of T082 beyond a review of the markup (labels, table headers, status regions, keyboard-operable reorder buttons).
