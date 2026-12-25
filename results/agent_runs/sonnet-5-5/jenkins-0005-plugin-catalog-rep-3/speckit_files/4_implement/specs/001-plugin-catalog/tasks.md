---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md (all present). `.specify/memory/constitution.md` is an unfilled template, so it adds no gates.

**Tests**: Included. plan.md ("Testing", and the Constitution Check row "Tests accompany behavior") requires unit tests in `core/src/test/java/jenkins/plugins/catalog/` and `JenkinsRule` tests in `test/src/test/java/jenkins/plugins/catalog/`. Within a story, write the tests first and confirm they fail.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US8)
- Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraint is defined there and is not repeated here.

## Path Conventions

Short names used below:

- `MAIN` = `core/src/main/java/jenkins/plugins/catalog/`
- `RES` = `core/src/main/resources/jenkins/plugins/catalog/`
- `UNIT` = `core/src/test/java/jenkins/plugins/catalog/`
- `IT` = `test/src/test/java/jenkins/plugins/catalog/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and test scaffolding

- [X] T001 Create the package `jenkins.plugins.catalog` with `MAIN/package-info.java` (`@Restricted(NoExternalUse)` where internal, per repository convention), empty `RES/Messages.properties`, and the test directories `UNIT` and `IT`.
- [X] T002 [P] Confirm the Java/Maven baseline against the root `pom.xml` and parent POM (plan.md "Language/Version") and note any deviation at the top of `specs/001-plugin-catalog/quickstart.md`.
- [X] T003 [P] Create the shared integration-test fixture `IT/UpdateSiteFixture.java`: local `HttpServer` serving a signed update-center JSON (plain and `updateCenter.post(...)` wrapped), plugin archives, a token-checking mode, redirect/404/HTML-login/slow/oversized responses; model it on `UpdateSiteTest` and `UpdateCenterCustomTest`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permissions, persistence, audit, redaction, queue/entry stores and the minimal core hooks every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Implement `MAIN/PluginCatalogPermissions.java`: `PermissionGroup` "Plugins", `Permission INSTALL` ("Install", implied by `Jenkins.ADMINISTER`, independent of `Jenkins.MANAGE`, scope JENKINS) per FR-039 and research R2; add `RES/PluginCatalogPermissions/` message strings.
- [X] T005 [P] Implement `MAIN/AuditLog.java`: logger `jenkins.plugins.catalog.audit` (`useParentHandlers=false`) with a rotating `FileHandler` to `$JENKINS_HOME/logs/plugin-catalog-audit.log`; line format and action names per `contracts/audit-log.md`; `sanitize()` strips CR/LF/control chars, escapes `|`, caps length; users `policy` and `SYSTEM` supported (FR-041).
- [X] T006 [P] Implement the redaction helper `MAIN/Redactor.java` (`redact(URL)`, `redact(String)`, exception-message scrubbing) used at every user-visible or logged URL (FR-013, research R5).
- [X] T007 [P] Implement `MAIN/VersionPolicy.java` (enum PINNED / LATEST_PATCH / LATEST) and `MAIN/CatalogEntry.java` with `@DataBoundConstructor`/`@DataBoundSetter`/`@Symbol`, persisting `data-model.md` `CatalogEntry.pluginId`, `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.originRequestId`, `CatalogEntry.rolledBackFrom`, and the derived `CatalogEntry.patchPolicyDegraded`.
- [X] T008 Implement `MAIN/PluginCatalog.java` as a `RootAction` at `/plugin-catalog` holding `data-model.md` `CatalogSettings.enabled`, `CatalogSettings.seeded`, `CatalogSettings.windowCron`, `CatalogSettings.entries` and `CatalogSettings.lastWindowRun`, persisted atomically via `XmlFile` to `$JENKINS_HOME/plugin-catalog/catalog.xml`; enforce uniqueness of entries by pluginId; provide the catalog-off guard (404/403 with message, FR-045) used by all mutating endpoints (depends on T004, T005, T007).
- [X] T009 [P] Implement `MAIN/QueueEntry.java` and `MAIN/ActionQueue.java`: one XML file per entry in `$JENKINS_HOME/plugin-catalog/queue/<id>.xml`; fields and transitions per `data-model.md` `QueueEntry.status`, `QueueEntry.action`, `QueueEntry.reason`, `QueueEntry.downloadLocation`; synchronized `enqueue` rejecting a second active entry per plugin+action (409, research R14); `downloadLocation` always stored redacted.
- [X] T010 [P] Implement `MAIN/MaintenanceWindow.java` (cron validation via `hudson.scheduler.CronTab` per `data-model.md` `CatalogSettings.windowCron`, `WindowRun` record per `data-model.md` WindowRun, single-run `ReentrantLock.tryLock()` per FR-033).
- [X] T011 [P] Implement `MAIN/PolicyResolver.java` using `VersionNumber`: PINNED / LATEST_PATCH (same `getDigitAt(0)` and `getDigitAt(1)`; no recognizable major.minor degrades to PINNED and flags `CatalogEntry.patchPolicyDegraded`) / LATEST, and rollback suppression via `CatalogEntry.rolledBackFrom` (FR-032, research R9).
- [X] T012 [P] Add behavior-neutral hooks in `core/src/main/java/hudson/model/UpdateSite.java` (overridable signature-validator and a pluggable download-URL decoration point, default no-op) and in `core/src/main/java/hudson/model/UpdateCenter.java` (extension point `DownloadUrlDecorator` applied at connection time in `DownloadJob`, so stored/displayed URLs never contain tokens; private sites sort ahead of the default site) per research R4/R5.
- [X] T013 [P] Unit tests in `UNIT/` for the foundation: `PluginCatalogPermissionsTest`, `AuditLogTest` (injection sanitizing, no token output), `RedactorTest`, `PolicyResolverTest` (Pinned, Latest patch incl. `760.v1` degrade, Latest, rollback suppression), `ActionQueueTest` (uniqueness under concurrency, 400-day purge selection), `MaintenanceWindowTest` (valid/invalid cron, lock contention).
- [X] T014 [P] Regression test `IT/CatalogOffRegressionTest.java`: with the catalog off (default), Plugin Manager pages and administrator install/upgrade behave as before and no catalog action is available (FR-045, SC-012, US2-4); also run the `UpdateCenter*Test,UpdateSiteTest,PluginManagerTest` regression from `quickstart.md` after T012.

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - A developer requests a plugin and watches it land (Priority: P1) 🎯 MVP

**Goal**: Read-only user files a request; two distinct approvals add a *Latest patch* entry and queue an install; a window installs it with dependencies and safe-restarts; the queue shows the status trail.

**Independent Test**: With the catalog on and a window set, file as a read-only user, approve with two different Stewards, run the window; confirm the plugin installed, the catalog lists it, and the queue shows Queued → Installed.

### Tests for User Story 1

- [X] T015 [P] [US1] `IT/RequestApprovalFlowTest.java`: scenarios US1-1 to US1-5 (file, second distinct approval creates entry + Queued item, one approval does nothing, reject needs comment, anonymous cannot file) using `MockAuthorizationStrategy`.
- [X] T016 [P] [US1] `IT/WindowRunInstallTest.java`: queued install runs at a window using `IT/UpdateSiteFixture.java`, installs plugin plus required dependencies, status Installed, exactly one safe restart; a window with nothing queued does not restart; concurrent run is ignored with a message (FR-030, FR-033).
- [X] T017 [P] [US1] `UNIT/CatalogRequestTest.java`: approval set semantics (same user twice counts once, status flips APPROVED at two), closed requests immutable except comments, per `data-model.md` `CatalogRequest.approvals` and `CatalogRequest.status`.

### Implementation for User Story 1

- [X] T018 [P] [US1] Implement `MAIN/RequestHistoryEvent.java` and `MAIN/CatalogRequest.java` with `data-model.md` `CatalogRequest.id`, `CatalogRequest.requester`, `CatalogRequest.pluginId`, `CatalogRequest.version`, `CatalogRequest.pinExactly`, `CatalogRequest.siteId`, `CatalogRequest.justification`, `CatalogRequest.approvals`, `CatalogRequest.status`, `CatalogRequest.rejectionComment`, `CatalogRequest.history`.
- [X] T019 [US1] Implement `MAIN/RequestStore.java`: one file per request in `$JENKINS_HOME/plugin-catalog/requests/<id>.xml`, sequential id allocated under lock (`data-model.md` `CatalogRequest.id`), synchronized approval counting (depends on T018).
- [X] T020 [US1] Implement request endpoints in `PluginCatalog.java`: `POST /request/file` (Read, authenticated, non-anonymous, justification required per `data-model.md` `CatalogRequest.justification`), `POST /request/<id>/approve` and `/reject` (Plugins/Install or Administer; reject requires `comment` per `data-model.md` `CatalogRequest.rejectionComment`), `POST /request/<id>/comment`; all `@RequirePOST`; audit actions `request.filed`, `request.approved`, `request.rejected` (depends on T019, T008).
- [X] T021 [US1] On the second distinct approval, create/queue per FR-006/FR-023: no entry → new entry *Latest patch* (or *Pinned* when `CatalogRequest.pinExactly`) with `CatalogEntry.originRequestId`; existing entry → queue the requested version under the existing policy without altering it, marking "outside policy" when disallowed (edge case 1); enqueue a `QueueEntry` with `requestId`, `queuedBy` and audit `entry.added`/`action.queued` (depends on T020, T009, T011).
- [X] T022 [US1] Implement `MAIN/WindowRunner.java`: refresh all sites → resolve queued actions via `PolicyResolver` → `UpdateSite.Plugin#deploy` with dependencies → record per-entry status Running/Installed/Failed (failures never abort the window) → one `Jenkins#safeRestart()` only if ≥1 success; hold the single-run lock; audit `window.started`, `window.finished`, `install.result` (research R8; depends on T009, T010, T011, T012).
- [X] T023 [P] [US1] Implement `MAIN/CatalogPeriodicWork.java` (`AsyncPeriodicWork`, 1-minute recurrence) that triggers `WindowRunner` when `CatalogSettings.windowCron` fires and the catalog is enabled; queued actions never run while the catalog is off (research R7, edge case "Catalog turned off").
- [X] T024 [P] [US1] Jelly pages in `RES/PluginCatalog/`: `index.jelly` (tabbed layout using Plugin Manager styling), `requests.jelly`, `request.jelly` (plugin, version, status, approvals, history, escaped text), file-request form, `queue.jelly` (all FR-036 columns, redacted location), and `Messages`/`.properties` strings; add `RES/plugin-catalog.css`.
- [X] T025 [P] [US1] Implement `MAIN/PluginCatalogLink.java` (`ManagementLink`, Security category) with `RES/PluginCatalogLink/` resources.
- [X] T026 [US1] Visibility rules for request pages: requester, Plugins/Install, Administer and SystemRead only (FR-019), SystemRead read-only (FR-040); enforce in `PluginCatalog.java` request accessors (depends on T020).

**Checkpoint**: US1 end-to-end works and is demoable (MVP). Needs the catalog enabled; the minimal enable path is implemented in T008, and US2 adds the full administrator UI and seeding.

---

## Phase 4: User Story 2 - Administrator turns the catalog on and controls policy and windows (Priority: P1)

**Goal**: On/off with first-enable seeding, entry CRUD, policy, schedule and **Apply now**, with Install permission refused for admin-only actions.

**Independent Test**: Enable with plugins installed → one Pinned entry each; add/edit/remove an entry; set a schedule; Apply now with a queued action.

### Tests for User Story 2

- [X] T027 [P] [US2] `IT/CatalogEnableAndEntriesTest.java`: first enable seeds Pinned entries for installed plugins and audits `catalog.enabled`; disable/re-enable never re-pins (FR-002); removing an entry keeps the plugin installed and blocks catalog actions on it (US2-2); no schedule keeps items Queued until Apply now (US2-3).
- [X] T028 [P] [US2] `IT/CatalogPermissionMatrixTest.java`: a user with Plugins/Install but not Administer is refused for add/remove entry, policy change, window save, Apply now, enable/disable (US2-5); SystemRead sees all pages and no actions (FR-040); *Latest* policy settable only by Administer (FR-005).

### Implementation for User Story 2

- [X] T029 [US2] Implement `POST /enable` and `/disable` in `PluginCatalog.java` (Administer, audit `catalog.enabled`/`catalog.disabled`) with first-enable seeding setting `data-model.md` `CatalogSettings.seeded` and creating Pinned entries from installed plugins (FR-001/002); retain all data when disabled.
- [X] T030 [US2] Implement entry endpoints `POST /entry/add`, `/entry/<plugin>/edit`, `/entry/<plugin>/remove` (Administer): validate `data-model.md` `CatalogEntry.pinnedVersion` (required when PINNED) and `CatalogEntry.policy` (LATEST selectable only here), escape `CatalogEntry.notes` on display; audit `entry.added`/`entry.edited`/`entry.removed` (FR-003/004/005).
- [X] T031 [US2] Implement `POST /window/save` and `POST /applyNow` (Administer): validate against `data-model.md` `CatalogSettings.windowCron` (error 400, prior state kept), Apply now runs `WindowRunner` with trigger APPLY_NOW and returns 409 with a message when a run is in progress (FR-026, FR-033).
- [X] T032 [P] [US2] Jelly pages `RES/PluginCatalog/entries.jelly` (list, add/edit/remove, policy selector, degraded-patch notice per `CatalogEntry.patchPolicyDegraded`) and window/enable controls on `index.jelly`; hide admin actions from non-admins and show read-only for SystemRead.
- [X] T033 [P] [US2] Implement Steward queue endpoints `POST /entry/<plugin>/install` and `/upgrade` (Plugins/Install; refuse for plugins with no entry per FR-007; Upgrade only when policy permits a newer version, FR-025) with audit `action.queued`, plus buttons in `entries.jelly`.

**Checkpoint**: US1 and US2 independently functional.

---

## Phase 5: User Story 3 - Stewards manage private update sites (Priority: P2)

**Goal**: Register/test/reorder/edit/delete private signed sites with secret tokens that never leak; private sites win resolution.

**Independent Test**: Register a site signed by the supplied certificate listing a newer build of a cataloged plugin; Test connection shows count and signature OK; the next window installs the private build.

### Tests for User Story 3

- [X] T034 [P] [US3] `IT/PrivateSiteTest.java`: US3-1 to US3-5 and US3-7 (register, Test connection, bad signature hides plugins and shows failure, private-first resolution including dependencies, owner/admin reorder rules, delete keeps installed plugins) using `IT/UpdateSiteFixture.java`.
- [X] T035 [P] [US3] `IT/TokenLeakTest.java`: token sent only to the registered metadata host over https, never over http or to other hosts in metadata; token absent from the Sites page, queue page, queue JSON, logs, audit file, previews and error messages; http+token refused; host change requires re-entry (US3-6, FR-013, SC-011).

### Implementation for User Story 3

- [X] T036 [P] [US3] Implement `MAIN/PrivateUpdateSite.java` extending `UpdateSite`: validator against only the registered PEM certificate (default sites unchanged; global skip-signature switch still applies, FR-009); token-aware download via the hook from T012; `lastRefreshError` surfaced.
- [X] T037 [US3] Implement `MAIN/SiteRegistry.java` persisting `$JENKINS_HOME/plugin-catalog/sites.xml` with `data-model.md` `PrivateSite.id`, `PrivateSite.name`, `PrivateSite.metadataUrl`, `PrivateSite.certificatePem`, `PrivateSite.token` (a `Secret`; requires https; metadata host change requires re-entry), `PrivateSite.tokenParam`, `PrivateSite.owner`, `PrivateSite.createdAt`, `PrivateSite.position`, `PrivateSite.lastRefreshError`; keep private sites ahead of the default site in `UpdateCenter.getSites()`; owner-only reorder of own site, admin any (FR-010/012; depends on T036).
- [X] T038 [US3] Site endpoints in `PluginCatalog.java`: `POST /site/add` (Install), `/site/<id>/test` (owner/Admin; reports plugin count and signature result, no state change, FR-011), `/site/<id>/edit`, `/site/<id>/delete` (owner with Install, or Admin), `/site/<id>/move` (`to` index); audit `site.added`/`site.edited`/`site.deleted`/`site.reordered` (depends on T037).
- [X] T039 [US3] Implement shadowing visibility (FR-015): when a private site becomes first provider of a cataloged plugin, the queue entry records `QueueEntry.siteId` and `QueueEntry.downloadLocation` (redacted) and emit audit `site.shadowing` (update `WindowRunner.java`/`PolicyResolver.java`).
- [X] T040 [P] [US3] `POST /site/convert` (Administer) converting an existing custom update site into a managed private site while leaving unconverted custom sites and their positions untouched (FR-014); add a test case in `IT/PrivateSiteTest.java`.
- [X] T041 [P] [US3] Jelly `RES/PluginCatalog/sites.jelly` plus `RES/plugin-catalog.js`: drag-and-drop **and** keyboard up/down reordering with `aria-live` announcements, token field write-only, failure and owner columns (FR-046, research R11).

**Checkpoint**: US3 works with US1/US2 untouched.

---

## Phase 6: User Story 4 - Source URL with a useful preview (Priority: P2)

**Goal**: SSRF-safe bounded fetch with preview of metadata/archive or a failure excerpt.

**Independent Test**: File requests with a valid metadata URL, valid archive URL, 404 and an HTML login page; confirm each preview.

### Tests for User Story 4

- [X] T042 [P] [US4] `UNIT/SafeFetcherTest.java`: scheme allow-list, loopback/link-local/`169.254.169.254`/`100.100.100.200`/`fd00:ec2::254`/IPv6 forms refused including via redirect and DNS pinning, max 5 redirects, 5 MB cap, 20 s deadline, proxy used.
- [X] T043 [P] [US4] `IT/SourceUrlPreviewTest.java`: US4-1 to US4-6 (wrapped legacy metadata, archive via redirect, 404/HTML excerpt ≤ 2 KB as inert text, timeout message within 20 s, oversize says what is unverified, edit replaces preview and logs history).

### Implementation for User Story 4

- [X] T044 [P] [US4] Implement `MAIN/SafeFetcher.java` per research R6 (manual redirects re-validated each hop, connect to the validated address, total 20 s deadline, 5 MB read cap, `ProxyConfiguration.open`, FR-018/FR-043).
- [X] T045 [US4] Implement `MAIN/SourceUrlPreview.java` (preview model in `data-model.md` `SourcePreview.pluginId`, `SourcePreview.version`, `SourcePreview.requiredCore`, `SourcePreview.dependencies`, `SourcePreview.sizeBytes`, `SourcePreview.unverified`, `SourcePreview.httpStatus`, `SourcePreview.contentType`, `SourcePreview.excerpt`, `SourcePreview.error`, `SourcePreview.fetchedAt`): parse update-site JSON (plain and wrapped) and `.hpi/.jpi` manifest; compute SHA-256 (depends on T044).
- [X] T046 [US4] Wire previews: `POST /request/preview` (Read, no persistence), fetch on file/edit storing `data-model.md` `CatalogRequest.preview` and validating `data-model.md` `CatalogRequest.sourceUrl` (http/https only); render excerpt in escaped `<pre>` in `request.jelly`; visible only to the audience in FR-019 (depends on T045, T020).
- [X] T047 [P] [US4] Source-URL installs: record `data-model.md` `CatalogRequest.approvedSha256` at approval; catalog-specific install job verifying that SHA-256 and the plugin id/version after download, refusing on mismatch with nothing activated (FR-029/031; update `MAIN/WindowRunner.java`); add a mismatch test in `IT/SourceUrlPreviewTest.java`.

**Checkpoint**: US4 works with US1.

---

## Phase 7: User Story 5 - Two sign-offs with an exportable trail (Priority: P2)

**Goal**: Editing semantics for approvals, reviewer security-warning display, immutability, and history export.

**Independent Test**: One approval; justification edit keeps it; plugin/version edit clears it; two approvals; export JSON and HTML.

### Tests for User Story 5

- [X] T048 [P] [US5] `IT/RequestEditAndExportTest.java`: US5-1 to US5-6, including concurrent double approval yielding one approval per person, export contents (SC-010) and export authorization equal to request visibility.

### Implementation for User Story 5

- [X] T049 [US5] Implement `POST /request/<id>/edit` (requester, pending only): justification-only edits keep approvals; edits to plugin, version, `CatalogRequest.pinExactly` or `CatalogRequest.sourceUrl` withdraw approvals, add history and audit `request.edited`/`approval.withdrawn` (FR-021); approved/rejected requests refuse edit/approve/reject.
- [X] T050 [P] [US5] Show active security warnings (via `UpdateSite.Plugin#getWarnings()`), resolved version, dependencies and originating site/source URL on `request.jelly` (FR-020, US5-4).
- [X] T051 [P] [US5] Export endpoints `GET /request/<id>/export.json` (`@ExportedBean`/`Api`) and `/export.html` (printable, no scripts) with full history: requester, plugin, version, source, justification, approvals with time, edits, comments, final status (FR-024, research R12).

**Checkpoint**: US5 complete.

---

## Phase 8: User Story 6 - Plugins stay patched within policy (Priority: P3)

**Goal**: Automatic policy upgrades at each window with security and core-compatibility gates.

**Independent Test**: *Latest patch* at 3.4.0 with 3.4.1 and 3.5.0 published → window installs 3.4.1 only.

### Tests for User Story 6

- [X] T052 [P] [US6] `IT/PolicyUpgradeTest.java`: US6-1 to US6-5 (patch applied, only-minor-bump ignored, Pinned never moves, security-warning skip with advisory link, newer-core skip) and dependency failure cases from the edge cases (pinned dependency, warned dependency, newer-core dependency fail with specific reason, nothing changed silently).

### Implementation for User Story 6

- [X] T053 [US6] In `WindowRunner.java` add the automatic pass: for every LATEST_PATCH/LATEST entry resolve the newest permitted compatible version and enqueue an UPGRADE with `queuedBy` = `policy` and audit user `policy` (FR-027, SC-009).
- [X] T054 [US6] Implement the security gate (FR-028, SC-005): skip versions with active warnings, including dependencies and source-URL installs, setting `QueueEntry.status` SKIPPED with `QueueEntry.reason` "Skipped — security warning" and the advisory URL; never substitute an older version.
- [X] T055 [US6] Implement dependency pre-check failing before any install when a dependency would change a Pinned entry, carries a warning, or needs newer core (research R8); and core-version skip reason.

**Checkpoint**: US6 complete.

---

## Phase 9: User Story 7 - Roll back a bad upgrade (Priority: P3)

**Goal**: Roll back to retained or site-listed version, immediately or at the next window, without immediate re-upgrade.

**Independent Test**: Upgrade, Roll back, run window, confirm prior version; repeat with Roll back now and with no retained version.

### Tests for User Story 7

- [X] T056 [P] [US7] `IT/RollbackTest.java`: US7-1 to US7-5, including the suppression of re-upgrade in following windows until a newer version than `data-model.md` `CatalogEntry.rolledBackFrom` appears (FR-032).

### Implementation for User Story 7

- [X] T057 [US7] Implement `POST /entry/<plugin>/rollback` and `/rollbackNow` (Plugins/Install): queue a ROLLBACK (`QueueEntry.immediate` for now); with no retained previous version offer versions listed by the plugin's site; refuse targets with active warnings with an explanation (FR-034/035); audit `action.queued`.
- [X] T058 [US7] Execute rollbacks in `WindowRunner.java` via `PluginDowngradeJob`, followed by a safe restart for Roll back now; set `CatalogEntry.rolledBackFrom`; audit `rollback.result`; ROLLBACK_NOW trigger recorded in `WindowRun`.
- [X] T059 [P] [US7] Add Roll back / Roll back now controls and version chooser to `RES/PluginCatalog/entries.jelly`.

**Checkpoint**: US7 complete.

---

## Phase 10: User Story 8 - Everyone can see what happened (Priority: P3)

**Goal**: Complete audit coverage, read-only auditor views, queue JSON API, 400-day retention.

**Independent Test**: Perform one of each action and verify an audit line each; view all pages as Read and SystemRead users; fetch queue JSON.

### Tests for User Story 8

- [X] T060 [P] [US8] `IT/AuditCoverageTest.java`: every action in `contracts/audit-log.md` yields a record with user and time (SC-006); log-injection input sanitized.
- [X] T061 [P] [US8] `IT/QueueApiTest.java`: `/plugin-catalog/queue/api/json` matches `contracts/queue-api.md`, Read required, `tree`/`depth` work, field whitelist, token-free, same data as the queue page (US8-4); completed entries older than 400 days absent, newer present (US8-3).

### Implementation for User Story 8

- [X] T062 [P] [US8] Implement `MAIN/QueueApi.java` (`@ExportedBean`, explicit field whitelist, redacted `downloadLocation`, Jenkins.READ) per `contracts/queue-api.md` and research R13.
- [X] T063 [P] [US8] Add the retention purge to `CatalogPeriodicWork.java`: delete completed queue files older than 400 days (FR-038, research R14).
- [X] T064 [P] [US8] Audit/history page `RES/PluginCatalog/audit.jelly` for Read and SystemRead (read-only, FR-040); audit any gap found by T060 in endpoints from earlier phases.

**Checkpoint**: All user stories functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T065 [P] Declarative configuration (FR-047): make entries, window and sites round-trip per `contracts/configuration-as-code.md` (`@Symbol` `pluginCatalog`, `@DataBoundSetter`, Secret exported encrypted); validation failures (bad cron, PINNED without version, token with http URL) leave prior state intact; add `UNIT/ConfigurationShapeTest.java`.
- [X] T066 [P] Accessibility pass on all pages (WCAG 2.1 AA: labels, focus order, `aria-live`, contrast) and CSRF/escaping review: every POST has `@RequirePOST`, all user text escaped (FR-044/046).
- [X] T067 [P] Concurrency tests `UNIT/ConcurrencyTest.java`: simultaneous approvals and simultaneous queueing of the same plugin/action stay consistent.
- [X] T068 [P] Performance check: a window with 40 queued actions including downloads and safe restart completes under 15 minutes (SC-007) and previews return or time out within 20 s (SC-008); record results in `specs/001-plugin-catalog/quickstart.md`.
- [X] T069 Final security sweep for token leakage (grep logs, queue JSON, audit file; SC-011) and edge cases not yet covered (site deleted with queued actions, unreachable site/invalid signature at window time, site owner losing Install permission).
- [X] T070 Run the full `quickstart.md` validation: unit tests, integration tests, regression `UpdateCenter*Test,UpdateSiteTest,PluginManagerTest`, and the manual end-to-end steps; fix findings.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything → **US1 (3)** and **US2 (4)** (both P1) → US3–US8 → **Polish (11)**.
- US1's tests enable the catalog through the model in T008 directly; US2 adds the administrator enable UI.

### User Story Dependencies

- **US1**: after Foundational; no other story required.
- **US2**: after Foundational; shares `PluginCatalog.java` and `WindowRunner.java` with US1 (sequence edits).
- **US3**: after Foundational; independent of US1 except end-to-end install check uses `WindowRunner` (T022).
- **US4**: depends on US1 request endpoints (T020) to wire previews.
- **US5**: depends on US1 request model/endpoints (T018–T020).
- **US6**: depends on US1 `WindowRunner` (T022).
- **US7**: depends on `WindowRunner` (T022) and entries (US2 T030 for UI).
- **US8**: depends on audit calls from earlier stories; T062/T063 independent.

### Within Each Story

- Tests first and failing; models → services → endpoints → Jelly.
- Tasks touching the same file (`PluginCatalog.java`, `WindowRunner.java`, `entries.jelly`) are not marked [P].

### Parallel Opportunities

- Foundational: T004, T005, T006, T007, T009, T010, T011, T012, T013, T014 in parallel (T008 after T004/T005/T007).
- After Foundational, US1 and US3 can proceed in parallel by different developers; US4 and US5 can run in parallel after US1's T020.
- Within stories: all [P] test tasks together; models T018 ∥ T036 ∥ T044.

## Parallel Example: User Story 1

```text
Task: "RequestApprovalFlowTest in IT/RequestApprovalFlowTest.java"        (T015)
Task: "WindowRunInstallTest in IT/WindowRunInstallTest.java"              (T016)
Task: "CatalogRequestTest in UNIT/CatalogRequestTest.java"                (T017)
Task: "CatalogRequest model in MAIN/CatalogRequest.java"                  (T018)
Task: "CatalogPeriodicWork in MAIN/CatalogPeriodicWork.java"              (T023)
Task: "Jelly pages in RES/PluginCatalog/"                                 (T024)
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1–2, then Phase 3 (US1).
2. **Stop and validate** US1 independently (quickstart steps 2–5), then demo.
3. Add US2 immediately after since both are P1 and the administrator controls make delegation safe.

### Incremental Delivery

US1 → US2 → US3 → US4 → US5 → US6 → US7 → US8 → Polish; each increment is tested against its own Independent Test and the catalog-off regression (T014) stays green.

## Notes

- [P] = different files and no unfinished dependencies.
- Hooks in `UpdateSite`/`UpdateCenter` (T012) must remain behavior-neutral for administrators (FR-045).
- Commit after each task or logical group.
