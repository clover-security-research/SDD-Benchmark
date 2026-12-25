---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-endpoints.md, contracts/queue-json.md, quickstart.md

**Tests**: Included. plan.md (Constitution Check, Testing) requires unit tests in `core` and `JenkinsRule` tests in `test`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1–US6); omitted in Setup, Foundational and Polish
- "DM" means `specs/001-plugin-catalog-requests/data-model.md`; fields are cited as `data-model.md` `Entity.field`. Do not restate those constraints; the data model is canonical.

## Path Conventions

- Java main: `core/src/main/java/jenkins/plugincatalog/`
- Views and messages: `core/src/main/resources/jenkins/plugincatalog/`
- Unit tests: `core/src/test/java/jenkins/plugincatalog/`
- JenkinsRule tests: `test/src/test/java/jenkins/plugincatalog/`
- HTTP and JSON contracts: `specs/001-plugin-catalog-requests/contracts/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and resource locations

- [X] T001 Create the package `jenkins.plugincatalog` with a `package-info.java` in `core/src/main/java/jenkins/plugincatalog/` and the resource directory `core/src/main/resources/jenkins/plugincatalog/` with an empty `Messages.properties` (English only, per plan.md)
- [X] T002 [P] Create empty test packages `core/src/test/java/jenkins/plugincatalog/` and `test/src/test/java/jenkins/plugincatalog/` with a shared JenkinsRule helper `CatalogTestSupport.java` in the latter (enable catalog, create users with Read/Install/Administer/SystemRead, serve a fake signed update site)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, persistence, redaction, audit and the root object that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Implement `CatalogPermissions.java`: `PermissionGroup` "Plugins" with `INSTALL`, implied by `Jenkins.ADMINISTER` and not by `Jenkins.MANAGE` (research D2, FR-036), plus `Messages.properties` strings
- [X] T004 [P] Implement `UrlRedactor.java`: strip the token query parameter by configured name and any userinfo from a URL (research D4, FR-012); unit test `core/src/test/java/jenkins/plugincatalog/UrlRedactorTest.java`
- [X] T005 [P] Implement `AuditLog.java` (append-only `plugin-catalog/audit.log`, one JSON line per event) with the event types listed in `data-model.md` `AuditEvent.type`, all details passed through `UrlRedactor` (FR-034); unit test `AuditLogTest.java` in `core/src/test/java/jenkins/plugincatalog/`
- [X] T006 [P] Implement `VersionPolicy.java` and `CatalogEntry.java` with fields and rules from `data-model.md` `CatalogEntry.policy`, `CatalogEntry.pinnedVersion`, `CatalogEntry.upgradeCeiling`, `CatalogEntry.installedFromSiteId`, `CatalogEntry.requestId`
- [X] T007 Implement `PluginCatalog.java` root object (URL `/plugin-catalog`) with persisted configuration from `data-model.md` `CatalogConfiguration.enabled`, `CatalogConfiguration.entries`, `CatalogConfiguration.windowSchedule`, `CatalogConfiguration.siteOrder` (via `GlobalConfiguration`/`PersistentDescriptor`), returning 404 on every path except read-only history while `enabled` is false (research D12); depends on T003, T005, T006
- [X] T008 Add a minimal hook in `core/src/main/java/jenkins/model/Jenkins.java` exposing `getPluginCatalog()` / URL binding without altering `PluginManager` (plan.md Structure Decision); depends on T007
- [X] T009 [P] Implement `VersionResolver.java` skeleton with the policy logic: PINNED, LATEST_PATCH (same major.minor via `VersionNumber`), LATEST, honouring `CatalogEntry.upgradeCeiling` (research D7); unit test `VersionResolverTest.java` in `core/src/test/java/jenkins/plugincatalog/`
- [X] T010 [P] Implement `QueueEntry.java` (`@ExportedBean`, redacted fields only) with fields and status values from `data-model.md` `QueueEntry.action`, `QueueEntry.status`, `QueueEntry.downloadUrl`, `QueueEntry.sha256`, `QueueEntry.expectedSha256`, `QueueEntry.advisoryUrl`, and `InstallQueue.java` (persisted history file, add/cancel/list, prune after 400 days per FR-033, research D9); unit test `InstallQueueTest.java` including retention pruning
- [X] T011 [P] Add a regression test in `test/src/test/java/jenkins/plugincatalog/CatalogOffRegressionTest.java` asserting that with the catalog off all `/plugin-catalog/` pages return 404 and the Plugin Manager pages are unchanged (FR-001, SC-010)

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - A developer gets a plugin through request and approval (Priority: P1) 🎯 MVP

**Goal**: A plain Overall/Read user files a request; two distinct reviewers approve; the plugin is catalogued and queued; a window installs it with dependencies and a safe restart.

**Independent Test**: With the catalog on, file a request as an Overall/Read user, approve as two Stewards, run the window (Apply now), and confirm the plugin is installed and the queue shows *Installed*.

### Tests for User Story 1

- [X] T012 [P] [US1] Unit test `CatalogRequestTest.java` in `core/src/test/java/jenkins/plugincatalog/` covering distinct-approver counting, retraction until approved, rejection requiring a comment, edit-after-approval marker, and anonymous refusal (edge cases, FR-020/021)
- [X] T013 [P] [US1] JenkinsRule test `RequestApprovalFlowTest.java` in `test/src/test/java/jenkins/plugincatalog/` for acceptance scenarios 1–5 (pending request visible to requester, second approval creates *Latest patch* entry, pinned request, existing entry policy unchanged, rejection)
- [X] T014 [P] [US1] JenkinsRule test `WindowInstallTest.java` in `test/src/test/java/jenkins/plugincatalog/` for scenario 6: dependencies installed without their own request, safe restart only when something was installed, no concurrent second run (FR-028, FR-031), dependency failure produces no partial install

### Implementation for User Story 1

- [X] T015 [P] [US1] Implement `CatalogRequest.java` and `RequestStore.java` (one XmlFile per request under `plugin-catalog/requests/<id>.xml`, sequential id) using `data-model.md` `CatalogRequest.id`, `CatalogRequest.justification`, `CatalogRequest.approvals`, `CatalogRequest.status`, `CatalogRequest.history`, `CatalogRequest.comments`, `CatalogRequest.version`
- [X] T016 [US1] Implement request actions on `CatalogRequest`/`PluginCatalog` per `contracts/http-endpoints.md`: `/request/new`, `/request/submit`, `/request/<id>`, `/edit`, `/approve`, `/retract`, `/reject`; all state changes `@POST` with `checkPermission` (Read for filing/editing own, `CatalogPermissions.INSTALL` or ADMINISTER to review); audit each event (FR-015, FR-020, FR-021, FR-034); depends on T015
- [X] T017 [US1] On second distinct approval, create or reuse the `CatalogEntry` (FR-005: *Latest patch* or *Pinned* when a version was requested; existing policy unchanged) and enqueue an INSTALL `QueueEntry` attributed to the request (FR-022); depends on T016, T010
- [X] T018 [US1] Implement dependency-complete resolution in `VersionResolver.java`: compute the full plugin set (missing or outdated required dependencies, required core) before any deploy; any blocking dependency skips the whole action with a reason (edge cases, research D7); depends on T009
- [X] T019 [US1] Implement `WindowRunner.java`: single-run guard (FR-031), refresh all sites, resolve queued actions, deploy through `UpdateSite.Plugin.deploy` with checksum verification, record `RUNNING`/`INSTALLED`/`FAILED`, call `Jenkins.safeRestart` only if at least one install succeeded, log "Downloading <plugin> <version> from <url>" with redacted URL (FR-026, FR-028, FR-035); depends on T010, T018
- [X] T020 [US1] Implement `MaintenanceWindow.java` with the `running`, `lastRunAt`, `lastResult` fields from `data-model.md` `MaintenanceWindow` and an `AsyncPeriodicWork` (1-minute granularity, `CronTab`) that triggers `WindowRunner` (research D6); depends on T019
- [X] T021 [P] [US1] Jelly views for the request form, request page (plugin, resolved version, dependencies, active warnings, source site, verified flag per FR-019) and approve/retract/reject controls in `core/src/main/resources/jenkins/plugincatalog/CatalogRequest/` reusing the Plugin Manager layout, with WCAG-compliant labels (FR-037)
- [X] T022 [P] [US1] Jelly view for the request list and a "Request a plugin" entry point in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`, with plugin search across all registered sites (FR-015)
- [X] T023 [US1] Add queue page `core/src/main/resources/jenkins/plugincatalog/InstallQueue/index.jelly` showing the fields required by FR-032 so a requester can follow *Queued* to *Installed* (Overall/Read); depends on T010

**Checkpoint**: User Story 1 works end to end.

---

## Phase 4: User Story 2 - Catalog turned on and governed by administrators (Priority: P1)

**Goal**: Administrators turn the catalog on (seeding Pinned entries), manage entries and the window, and Plugin Stewards hold a distinct permission.

**Independent Test**: Turn the catalog on with installed plugins, verify entries, then grant a user only Plugins/Install and verify what is refused.

### Tests for User Story 2

- [X] T024 [P] [US2] JenkinsRule test `CatalogToggleAndEntriesTest.java` in `test/src/test/java/jenkins/plugincatalog/` for scenarios 1, 2, 6 (first enable seeds Pinned entries and records the actor; removal keeps plugin installed and cancels queued actions; no schedule means wait for Apply now)
- [X] T025 [P] [US2] JenkinsRule test `StewardPermissionMatrixTest.java` in `test/src/test/java/jenkins/plugincatalog/` asserting the FR-036 matrix with `MockAuthorizationStrategy` (Install-only user refused on entries, policies, window, Apply now, toggle; SystemRead sees pages with no actions; scenario 3)
- [X] T026 [P] [US2] Extend `CatalogOffRegressionTest.java` (T011) to confirm existing Plugin Manager capabilities are unchanged with the catalog on (scenario 5, SC-010)

### Implementation for User Story 2

- [X] T027 [US2] Add the on/off toggle to `core/src/main/resources/jenkins/model/GlobalSecurityConfiguration/` and its handling (ADMINISTER only, records `data-model.md` `CatalogConfiguration.enabledBy` and `CatalogConfiguration.enabledAt`, audits CATALOG_TOGGLED); on first enable create a PINNED entry per installed plugin (FR-001, FR-002); depends on T007
- [X] T028 [US2] Implement entry management endpoints `/entries/add|edit|remove` (ADMINISTER only, only ADMINISTER may set LATEST, removal cancels queued actions with a recorded reason) per FR-004 and `data-model.md` `CatalogEntry.policy`; audit ENTRY_* events; depends on T010
- [X] T029 [US2] Implement window configuration `/window/configure` and `/applyNow` (ADMINISTER; validate `data-model.md` `CatalogConfiguration.windowSchedule` as a `CronTab`; null means Apply now only) in `PluginCatalog.java`; depends on T020
- [X] T030 [P] [US2] Jelly views for the entries list (read-only for SystemRead), add/edit forms, window form and Apply now button in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/`
- [X] T031 [US2] Enforce FR-006 and FR-030 in the Steward-facing actions `/entries/<id>/install|upgrade` (permission INSTALL, entry must exist, no uninstall endpoint) in `PluginCatalog.java`; queues an `INSTALL`/`UPGRADE` `QueueEntry` ; depends on T028
- [X] T032 [P] [US2] Implement `CatalogConfigurationData.java` exposing entries, window and sites (tokens write-only) for the configuration-as-code plugin (FR-038, research D10); unit test `CatalogConfigurationDataTest.java` in `core/src/test/java/jenkins/plugincatalog/`

**Checkpoint**: Stories 1 and 2 are independently functional.

---

## Phase 5: User Story 3 - Private update sites (Priority: P1)

**Goal**: Stewards register signed private sites that outrank the project site; tokens are never exposed; a changed source needs confirmation.

**Independent Test**: Register a site listing a patched build of a catalogued plugin, confirm the signature check, and confirm the next window installs the internal build.

### Tests for User Story 3

- [X] T033 [P] [US3] Unit test `PrivateSiteRegistryTest.java` in `core/src/test/java/jenkins/plugincatalog/` for ordering, first-site-wins resolution, and owner-only reorder rules (scenarios 5, 6)
- [X] T034 [P] [US3] JenkinsRule test `PrivateSiteTest.java` in `test/src/test/java/jenkins/plugincatalog/` for scenarios 1–4, 7, 8: registration with ownership, token never rendered after save, bad signature rejected, Test connection result, deletion keeps plugins, pre-existing sites untouched and convertible
- [X] T035 [P] [US3] JenkinsRule test `SourceChangeConfirmationTest.java` in `test/src/test/java/jenkins/plugincatalog/` for scenario 9 (held as AWAITING_SOURCE_CONFIRMATION; owner cannot confirm; administrator or other Steward can)

### Implementation for User Story 3

- [X] T036 [P] [US3] Implement `PrivateUpdateSite.java` extending `UpdateSite`, overriding `getJsonSignatureValidator` to trust only its registered certificate, with fields from `data-model.md` `PrivateUpdateSite.certificatePem`, `PrivateUpdateSite.token`, `PrivateUpdateSite.tokenParam`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.position`, `PrivateUpdateSite.managedAsPrivate`; token appended to download URLs only at request time (research D3, D4, FR-008, FR-012)
- [X] T037 [US3] Implement `PrivateSiteRegistry.java`: persistence, ordering ahead of the default site, first-site-wins plugin resolution including dependencies, conversion of pre-existing sites without changing their position (FR-009, FR-013); small ordering seam in `core/src/main/java/hudson/model/UpdateCenter.java`; depends on T036
- [X] T038 [US3] Implement site endpoints `/sites`, `add|edit|delete|reorder|test|convert` per `contracts/http-endpoints.md` with owner-or-admin checks, PEM validity and expiry validation (HTTP 400), token blank-means-keep, and a Test connection returning plugin count and signature result (FR-007, FR-010, FR-011); audit SITE_* events; depends on T037
- [X] T039 [US3] Wire site order into `VersionResolver.java`/`WindowRunner.java`, record the installed-from site in `CatalogEntry.installedFromSiteId`, and create AWAITING_SOURCE_CONFIRMATION entries when the resolved site differs; implement `/queue/<id>/confirmSource` (ADMINISTER, or INSTALL and not the site owner) per FR-014 and research D8; unreachable or invalid sites are skipped with a reason while other actions proceed; depends on T037, T019
- [X] T040 [P] [US3] Jelly views for the Sites page (token field write-only, never bound back) in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/sites.jelly` and site forms, plus a confirm control on the queue page

**Checkpoint**: Stories 1–3 work independently.

---

## Phase 6: User Story 4 - Request from a vendor URL with a preview (Priority: P2)

**Goal**: Source-URL requests show a safe, bounded preview; the artifact checksum is pinned and verified at install.

**Independent Test**: File requests with a plugin file URL, a metadata URL, a login page URL, a 404 URL and loopback/metadata URLs, and check each preview.

### Tests for User Story 4

- [X] T041 [P] [US4] Unit test `SafeFetcherTest.java` in `core/src/test/java/jenkins/plugincatalog/` for loopback, link-local and metadata refusal (including after a redirect and via DNS rebinding pinning), 5 redirect cap, 20 s deadline, 5 MB cap, and no content for refused destinations
- [X] T042 [P] [US4] JenkinsRule test `SourceUrlPreviewTest.java` in `test/src/test/java/jenkins/plugincatalog/` for scenarios 1–7 using a local server (note: test server on loopback needs a test-only override of the guard)

### Implementation for User Story 4

- [X] T043 [US4] Implement `SafeFetcher.java` per research D5 (host resolution check, manual redirects with re-validation, pinned address, `ProxyConfiguration`, 20 s, 5 MB); depends on T004
- [X] T044 [P] [US4] Implement `RequestPreview.java` with `data-model.md` `RequestPreview.kind`, `RequestPreview.snippet`, `RequestPreview.sha256`, `RequestPreview.signatureResult`, `RequestPreview.verified`, `RequestPreview.httpStatus`, `RequestPreview.contentType`, and parsers for `.hpi/.jpi` manifests (`Plugin-Version`, `Jenkins-Version`, `Plugin-Dependencies`) and legacy script-wrapped metadata
- [X] T045 [US4] Integrate preview into `CatalogRequest.java`/submit and edit and `/request/<id>/preview` (Overall/Read refresh), record `CatalogRequest.recordedSha256`, and display URLs through `UrlRedactor` (FR-016, FR-023); depends on T043, T044, T016
- [X] T046 [US4] Verify `QueueEntry.expectedSha256` against the downloaded artifact in `WindowRunner.java`; mismatch fails the action and is reported (FR-023, scenario 7); depends on T045, T019
- [X] T047 [P] [US4] Jelly preview panel (status, content type, first 2 KB escaped, timeout/size/refused messages, "not verified" label) in `core/src/main/resources/jenkins/plugincatalog/CatalogRequest/preview.jelly`

**Checkpoint**: Story 4 independently functional.

---

## Phase 7: User Story 5 - Staying patched and handling bad upgrades (Priority: P2)

**Goal**: Automatic policy-based upgrades, security-warning gating, and rollback.

**Independent Test**: Publish 3.4.1 for a *Latest patch* entry at 3.4.0, run a window, verify 3.4.1; roll back and verify 3.4.0.

### Tests for User Story 5

- [X] T048 [P] [US5] Extend `VersionResolverTest.java` for scenarios 1–3 and 6 (Latest patch skips 3.5.0, Latest, warning skip for pinned/requests/dependencies, ceiling after rollback cleared by explicit Upgrade)
- [X] T049 [P] [US5] JenkinsRule test `UpgradeAndRollbackTest.java` in `test/src/test/java/jenkins/plugincatalog/` for scenarios 1–5 (including Roll back now with safe restart, version choice when none retained, refusal when none listed)

### Implementation for User Story 5

- [X] T050 [US5] Add security-warning evaluation to `VersionResolver.java` using `UpdateSiteWarningsMonitor`/`UpdateSite.Data.getWarnings`, yielding SKIPPED_SECURITY_WARNING with `QueueEntry.advisoryUrl` (FR-027); depends on T018
- [X] T051 [US5] Make `WindowRunner.java` enqueue and run automatic upgrades for LATEST_PATCH/LATEST entries at each window; depends on T019, T050
- [X] T052 [US5] Implement retention of the previous version on upgrade, and endpoints `/entries/<id>/rollback` and `/rollbackNow` (INSTALL permission) choosing the retained version or a version still listed by the site; set `CatalogEntry.upgradeCeiling`, clear it on explicit upgrade (FR-029); depends on T031, T051
- [X] T053 [P] [US5] Jelly UI: Roll back / Roll back now / Upgrade buttons, version chooser, and *Skipped — security warning* rendering with advisory link in `core/src/main/resources/jenkins/plugincatalog/`

**Checkpoint**: Story 5 independently functional.

---

## Phase 8: User Story 6 - Queue, history, audit trail and exportable approvals (Priority: P2)

**Goal**: Machine-readable queue, audit completeness, approval export, read-only auditor access, and secret-free output.

**Independent Test**: Run a request to install, then confirm the queue, JSON output, audit records and export contain the right users and times and no secrets.

### Tests for User Story 6

- [X] T054 [P] [US6] JenkinsRule test `QueueJsonAndRedactionTest.java` in `test/src/test/java/jenkins/plugincatalog/` checking `/plugin-catalog/queue/api/json` against `contracts/queue-json.md`, and that a site token appears nowhere in pages, JSON, system log or audit log (SC-011)
- [X] T055 [P] [US6] JenkinsRule test `RequestExportAndAuditTest.java` in `test/src/test/java/jenkins/plugincatalog/` for the export contents (scenarios 3, 4), audit coverage of every FR-034 event, SystemRead read-only (scenario 5), and 400-day pruning (scenario 6)

### Implementation for User Story 6

- [X] T056 [US6] Expose `InstallQueue` at `/queue/api/json|xml` with Stapler `tree`/`depth` and Overall/Read, shape per `contracts/queue-json.md`; depends on T010
- [X] T057 [US6] Implement `/request/<id>/export` (JSON and printable HTML, Overall/Read) in `CatalogRequest.java` per `contracts/queue-json.md` "Request export" (FR-024); depends on T016
- [X] T058 [US6] Audit completeness pass: ensure every FR-034 event is emitted from toggle, entries, requests, sites, queueing, window start/finish and install/upgrade/rollback results; schedule daily pruning in the window task (research D9); depends on T005, T020, T038, T052
- [X] T059 [P] [US6] Jelly views for history and an audit/history page (read-only for SystemRead; every action control hidden without permission) in `core/src/main/resources/jenkins/plugincatalog/`

**Checkpoint**: All stories functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T060 [P] Run an accessibility review of all catalog Jelly views (labels, headings, keyboard, contrast; reuse Plugin Manager components) per FR-037; add SCSS/JS in `war/src/main` only if required
- [X] T061 [P] Add `@Restricted(NoExternalUse.class)` to new internal classes and confirm CSRF `@POST` plus `checkPermission` on every action in `core/src/main/java/jenkins/plugincatalog/`
- [X] T062 Add a performance test `WindowScaleTest.java` in `test/src/test/java/jenkins/plugincatalog/` with 40 queued actions (SC-006)
- [ ] T063 (NOT RUN: no JDK/Maven in the implementation environment; run before merging) Run `mvn -pl core test -Dtest='jenkins.plugincatalog.*Test'`, `mvn -pl test test -Dtest='jenkins.plugincatalog.*Test'`, and the existing `UpdateCenter*Test` and `PluginManager` tests; then follow `quickstart.md`; fix any failures
- [ ] T064 (NOT RUN: no JDK/Maven in the implementation environment; run before merging) [P] Run the repository formatting/lint checks (`mvn -pl core,test spotless:check` or the project's configured equivalent) and fix findings

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) → User Stories (3–8) → Polish (9)
- US1 and US2 are both P1; US1 can be tested by enabling the catalog programmatically, but T029 (window config) and T031 build on US1's T020.
- US3 depends on US1's `WindowRunner` (T019) for T039 only; site registration (T036–T038) is independent.
- US4 extends US1's request (T016) and runner (T019).
- US5 extends US1/US2 (T018, T019, T031).
- US6 extends the queue, requests and audit from earlier stories.

### Within Each Story

Tests first (expect failure), then models, services, endpoints, views.

## Parallel Opportunities

- Foundational: T003, T004, T005, T006, T009, T010, T011 in parallel.
- US1: T012–T014 together; T021 and T022 together.
- US2: T024–T026 together; T030 and T032 in parallel.
- US3: T033–T035 and T036 in parallel; T040 in parallel with T038.
- US4: T041, T042, T044, T047 in parallel.
- After Phase 2, different stories can be staffed in parallel, with the cross-story tasks noted above.

### Parallel Example: User Story 1

```text
Task: "Unit test CatalogRequestTest.java in core/src/test/java/jenkins/plugincatalog/"
Task: "JenkinsRule test RequestApprovalFlowTest.java in test/src/test/java/jenkins/plugincatalog/"
Task: "Jelly views for the request page in core/src/main/resources/jenkins/plugincatalog/CatalogRequest/"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Setup, then Foundational.
2. User Story 1, then stop and validate with `RequestApprovalFlowTest` and `WindowInstallTest`.
3. Add User Story 2 immediately after, since the toggle and the permission matrix gate rollout (both P1).

### Incremental Delivery

US1 → US2 → US3 (all P1, the minimum releasable set behind the flag) → US4 → US5 → US6 → Polish. Each story ends at a checkpoint that can be validated alone.

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks.
- New strings go in `Messages.properties` in English only.
- Tokens must pass through `UrlRedactor` anywhere a URL is shown, logged, audited or exported.
- Commit after each task or logical group.
