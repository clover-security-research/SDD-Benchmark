---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-endpoints.md, queue-api.md, configuration-as-code.md), quickstart.md

**Tests**: Included. plan.md (Constitution Check, Testing) requires tests with behaviour changes: JUnit 5 unit tests in `core/src/test/java/jenkins/plugins/catalog/` and `JenkinsRule` tests in `test/src/test/java/jenkins/plugins/catalog/`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md
- Paths: `CORE` = `core/src/main/java/jenkins/plugins/catalog`, `RES` = `core/src/main/resources/jenkins/plugins/catalog`, `UT` = `core/src/test/java/jenkins/plugins/catalog`, `IT` = `test/src/test/java/jenkins/plugins/catalog`
- Field citations like "data-model.md `Entity.field`" point to the canonical constraint; they are not repeated here.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and test scaffolding

- [X] T001 Create the package skeleton `CORE/{request,site,net,queue,window,audit}/` with `package-info.java` files, and the empty `CORE/Messages.properties`
- [X] T002 [P] Create resource directory `RES/PluginCatalog/` with a placeholder `index.jelly` and `index.properties`
- [X] T003 [P] Create test directories `UT/` and `IT/` and a shared fake update-site HTTP server helper (embedded server serving update-center JSON, signed with a test certificate, plugin `.hpi` files, redirects, slow and oversized responses) in `IT/FakeUpdateSiteServer.java`, plus signature fixtures under `test/src/test/resources/jenkins/plugins/catalog/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, persistence, audit, redaction and the root action, needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `PluginsPermissions` with the "Plugins" `PermissionGroup` and `INSTALL` permission (id `Install`) implied by `Jenkins.ADMINISTER` in `CORE/PluginsPermissions.java` (research.md #2, FR-032)
- [X] T005 [P] Implement the `Redaction` helper that strips token query parameters from URLs and messages in `CORE/net/Redaction.java` (FR-011, research.md #7)
- [X] T006 [P] Implement `AuditRecord` and `AuditLog` (JSON lines in `$JENKINS_HOME/logs/plugin-catalog-audit.log`, logger `jenkins.plugins.catalog.audit`, 400-day pruning via a daily `AsyncPeriodicWork`) in `CORE/audit/AuditRecord.java` and `CORE/audit/AuditLog.java`; the action enum covers every action in FR-033, and data-model.md `AuditRecord.action` and `AuditRecord.details` (details run through `Redaction`) govern the fields
- [X] T007 [P] Implement `CatalogEntry` and the `VersionPolicy` enum (PINNED, LATEST_PATCH, LATEST) as data-bound classes with `@Symbol`, per data-model.md `CatalogEntry.policy`, `CatalogEntry.pluginId`, `CatalogEntry.pinnedVersion`, `CatalogEntry.heldAtVersion` and `CatalogEntry.policyFlag`, in `CORE/CatalogEntry.java`
- [X] T008 Implement the `PluginCatalog` root action (`/plugin-catalog`, `ManagementLink` under Security shown when enabled, XML persistence through `XmlFile`, load on start) with fields per data-model.md `PluginCatalog.enabled`, `PluginCatalog.enabledBy`, `PluginCatalog.enabledAt`, `PluginCatalog.entries`, `PluginCatalog.allowedFetchHosts` and `PluginCatalog.siteOrder`, in `CORE/PluginCatalog.java` (depends on T004, T006, T007)
- [X] T009 [P] Implement `QueueEntry` and `QueueStore` (`PersistedList`, atomic XML writes, `RUNNING` → `INTERRUPTED` at load, 400-day pruning) per data-model.md `QueueEntry.type`, `QueueEntry.status` and `QueueEntry.downloadUrl`, in `CORE/queue/QueueEntry.java` and `CORE/queue/QueueStore.java` (depends on T005)
- [X] T010 [P] Implement `QueueApi` exposing `/plugin-catalog/queue/api/json` with `@Exported` fields and no token field, per `contracts/queue-api.md` and data-model.md `QueueEntry.downloadUrl`, in `CORE/queue/QueueApi.java` (depends on T009)
- [X] T011 [P] Implement `SafeOutboundFetcher`: http/https only, loopback/link-local/any-local/metadata refusal, resolved-IP check at connect time, manual redirect loop (max 5) with re-check at each hop, allow-list from `PluginCatalog.allowedFetchHosts` (data-model.md), `ProxyConfiguration.open`, 20 s total and 5 MB limits, host-bound token (research.md #7, #8; FR-011, FR-012, FR-015) in `CORE/net/SafeOutboundFetcher.java` (depends on T005)
- [X] T012 [P] Implement `VersionPolicyResolver` (major.minor "latest patch", `760.v1` fallback that sets `CatalogEntry.policyFlag`, `heldAtVersion` filtering; research.md #14, #15) in `CORE/VersionPolicyResolver.java` (depends on T007)
- [X] T013 [P] Unit tests for `PluginsPermissions` implication, `Redaction`, `AuditLog` (redaction, pruning), `QueueStore` (persistence, interrupted-at-load, pruning) and `VersionPolicyResolver` in `UT/PluginsPermissionsTest.java`, `UT/RedactionTest.java`, `UT/AuditLogTest.java`, `UT/QueueStoreTest.java`, `UT/VersionPolicyResolverTest.java`
- [X] T014 [P] Unit tests for `SafeOutboundFetcher` (loopback, link-local, `169.254.169.254`, IPv6 equivalents, redirect to blocked host, DNS-rebinding check, allow-list, size and time limits, token not sent to other hosts) in `UT/SafeOutboundFetcherTest.java`

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - A developer gets a plugin without an administrator (Priority: P1) 🎯 MVP

**Goal**: File a request, two approvals, catalog entry created and install queued, installed at the next window (or Apply now) with dependencies and a safe restart.

**Independent Test**: With the catalog on, an Overall/Read user files a request, two Stewards approve it, the window fires (or Apply now), and the queue shows *Installed*.

### Tests for User Story 1

- [X] T015 [P] [US1] Unit tests for the request state machine (approvals keyed by user id, requester counts once, `PENDING → APPROVED`/`REJECTED`, mandatory rejection comment, read-only terminal states) in `UT/PluginRequestTest.java`
- [X] T016 [P] [US1] Unit tests for window cron evaluation in the controller time zone, non-overlap lock and skip-while-restarting in `UT/MaintenanceWindowTest.java`
- [X] T017 [P] [US1] `JenkinsRule` end-to-end test: enable, file as Read-only user, two approvals, Apply now, plugin and dependencies installed, safe restart requested, queue shows *Installed*; also existing-entry request keeps policy (scenario 3), rejection (scenario 6), no window configured (scenario 5), duplicate/no-op, failed checksum, one failed action not stopping others, in `IT/RequestToInstallTest.java`

### Implementation for User Story 1

- [X] T018 [P] [US1] Implement `Approval`, `RequestHistoryEvent` and `PluginRequest` per data-model.md `PluginRequest.id`, `PluginRequest.status`, `PluginRequest.revision`, `PluginRequest.approvals`, `PluginRequest.history` and `PluginRequest.rejectionComment` in `CORE/request/Approval.java`, `CORE/request/RequestHistoryEvent.java` and `CORE/request/PluginRequest.java`
- [X] T019 [US1] Implement `RequestStore` (sequential ids per data-model.md `PluginRequest.id`, XML persistence, restart-safe) in `CORE/request/RequestStore.java` (depends on T018)
- [X] T020 [US1] Implement request endpoints on `PluginCatalog`: `/requests/file`, `/request/{id}/approve` and `/reject` with `revision` check (409 stale, 403 without Plugins/Install or Administer), all `@RequirePOST`, with audit records, per `contracts/http-endpoints.md` in `CORE/PluginCatalog.java` (depends on T008, T019)
- [X] T021 [US1] On second approval create the catalog entry (`LATEST_PATCH`, or `PINNED` when a pinned version was requested) or queue the version under the existing entry's policy without changing it (FR-005, FR-019), and enqueue an `INSTALL` entry, in `CORE/request/RequestStore.java` and `CORE/queue/QueueStore.java` (depends on T019, T009)
- [X] T022 [US1] Implement `MaintenanceWindow` (`AsyncPeriodicWork` ticking each minute, `CronTab` in the controller time zone per data-model.md `PluginCatalog.windowCron`, **Apply now**, `ReentrantLock` plus persisted `windowRunning` flag, `/window/save` and `/window/applyNow` as `@RequirePOST` for Administer) in `CORE/window/MaintenanceWindow.java` (depends on T008)
- [X] T023 [US1] Implement `WindowRunner`: refresh site metadata once, resolve queued actions through `VersionPolicyResolver`, install through `UpdateSite.Plugin.deploy(false)` with missing or outdated dependencies and checksum verification, record failures per action without stopping others, no-op detection, `Jenkins.safeRestart` only if something was installed (FR-023, FR-025, FR-026; research.md #11, #12) in `CORE/window/WindowRunner.java` (depends on T009, T012, T022)
- [X] T024 [US1] Record audit entries for window started/finished, queued and install results in `CORE/window/WindowRunner.java` (depends on T023)
- [X] T025 [P] [US1] Jelly views and properties: `index`, `entries` (read-only list for now), `requests`, `request`, `queue`, `history`, `window` under `RES/PluginCatalog/`, reusing the Plugin Manager layout with `<l:layout permission=…>` and WCAG-compliant markup; messages in `CORE/Messages.properties`
- [X] T026 [US1] Enable/disable flow: `/enable` and `/disable` (`@RequirePOST`, Administer), first-enable seeding of `PINNED` entries from installed plugins, audit and enabling record (FR-001, FR-002) in `CORE/PluginCatalog.java` (depends on T008)

**Checkpoint**: US1 works end to end and is the MVP

---

## Phase 4: User Story 7 - Administrators govern the catalog and keep full control (Priority: P2)

**Goal**: Off-by-default behaviour, entry management, read-only SystemRead views, permission matrix, audit.

**Independent Test**: Enable on a controller with plugins, check seeded entries and the enabling record, and verify each persona against the permission matrix.

### Tests for User Story 7

- [X] T027 [P] [US7] `JenkinsRule` test: catalog off by default and Plugin Manager flows unchanged (SC-009), seeding on first enable, entry removal leaves the plugin installed but blocks catalog actions, SystemRead sees pages with disabled controls, Steward cannot add/remove entries, set window or use Apply now, in `IT/CatalogGovernanceTest.java`
- [X] T028 [P] [US7] `JenkinsRule` permission-matrix test running Anonymous, Read, SystemRead, Plugins/Install and Administer against every endpoint in `contracts/http-endpoints.md` in `IT/PermissionMatrixTest.java`

### Implementation for User Story 7

- [X] T029 [US7] Implement entry endpoints `/entries/add`, `/entries/{id}/edit`, `/entries/{id}/remove` (`@RequirePOST`, Administer, enforcing data-model.md `CatalogEntry.pluginId` uniqueness and `CatalogEntry.pinnedVersion` required when PINNED, audit; removal never uninstalls) in `CORE/PluginCatalog.java` (depends on T026)
- [X] T030 [US7] Make installs, upgrades and rollbacks refuse plugins without an entry (FR-021, spec edge cases) via a shared guard in `CORE/queue/QueueStore.java` (depends on T029)
- [X] T031 [P] [US7] Complete `entries.jelly` with add/edit/remove controls shown only with Administer and disabled for SystemRead, and add `window.jelly` form validation using `FormValidation` for `PluginCatalog.windowCron` per data-model.md, in `RES/PluginCatalog/`
- [X] T032 [US7] Hide the catalog entirely when disabled (no Manage Jenkins link, `/plugin-catalog` offers only an enable action to Administer) and ensure no catalog hooks run in `PluginManager`/`UpdateCenter` while off, in `CORE/PluginCatalog.java` (depends on T026)
- [X] T033 [P] [US7] Configuration as code: `@Symbol("pluginCatalog")`, `@DataBoundConstructor`/`@DataBoundSetter` on `PluginCatalog` (`enabled`, `maintenanceWindow`, `allowedFetchHosts`, `entries`, `privateSites`) and `CatalogEntry`, per `contracts/configuration-as-code.md`, with a round-trip test in `CORE/PluginCatalog.java`, `CORE/CatalogEntry.java` and `IT/CatalogConfigurationTest.java` (depends on T029)

**Checkpoint**: Governance and permissions verified

---

## Phase 5: User Story 4 - Two sign-offs with an exportable approval trail (Priority: P2)

**Goal**: Reviewer information, edits that keep approvals, stale-revision protection and approval-history export.

**Independent Test**: File, edit and approve as different users and export the history, checking approvers, timestamps and edits.

### Tests for User Story 4

- [X] T034 [P] [US4] `JenkinsRule` test: edit after one approval keeps it and records history, approving a stale `revision` returns 409, duplicate approval not counted, requester with Plugins/Install counts once but a second person is required, Read-only user denied, terminal requests not editable, export content, in `IT/ApprovalFlowTest.java`

### Implementation for User Story 4

- [X] T035 [US4] Implement `/request/{id}/edit` (requester only, pending only, bumps `PluginRequest.revision`, keeps approvals, appends history, per data-model.md `PluginRequest.revision` and `PluginRequest.history`) in `CORE/PluginCatalog.java` and `CORE/request/PluginRequest.java`
- [X] T036 [US4] Implement `/request/{id}/export` (CSV and JSON of approvals and history, Read permission) in `CORE/request/PluginRequest.java`
- [X] T037 [US4] Reviewer detail in `request.jelly`: plugin, resolved version, dependencies, active security warnings (via `UpdateSite.Data.getWarnings()`, research.md #13), source site, signed/unsigned indicator (FR-016, FR-020) in `RES/PluginCatalog/request.jelly` and `CORE/request/PluginRequest.java`
- [X] T038 [US4] Carry the loaded `revision` in the approve/reject forms and show a clear message on 409 in `RES/PluginCatalog/request.jelly`

**Checkpoint**: Approval trail complete

---

## Phase 6: User Story 2 - Request a plugin from a vendor URL with a helpful preview (Priority: P2)

**Goal**: Bounded, SSRF-safe URL preview with diagnostics, and installs from the source URL.

**Independent Test**: File requests with a valid site URL, a valid archive URL, a login page, a 404, and a slow or oversized response, and verify the preview for each.

### Tests for User Story 2

- [X] T039 [P] [US2] Unit tests for `SourceUrlPreview` parsing: plain and `updateCenter.post(...)`-wrapped metadata, `.hpi` manifest, unrecognised body with status, content type and ≤2 KB escaped excerpt in `UT/SourceUrlPreviewTest.java`
- [X] T040 [P] [US2] `JenkinsRule` test using the fake server: redirect to object storage, timeout at 20 s, over 5 MB, loopback and metadata address refused including via redirect, install from an approved source URL with checksum where metadata supplies one, in `IT/SourceUrlRequestTest.java`

### Implementation for User Story 2

- [X] T041 [P] [US2] Implement `PreviewResult` per data-model.md `PreviewResult.kind`, `PreviewResult.bodyExcerpt`, `PreviewResult.sizeBytes` and `PreviewResult.signed` in `CORE/request/PreviewResult.java`
- [X] T042 [US2] Implement `SourceUrlPreview` (site JSON then archive manifest via `JarInputStream`, fallback diagnostics, `signed=false` unless the URL belongs to a registered site; research.md #9) using `SafeOutboundFetcher` in `CORE/request/SourceUrlPreview.java` (depends on T011, T041)
- [X] T043 [US2] Run the preview on filing and on every edit, store it on the request, and expose `/request/{id}/preview` (`@RequirePOST`); a failed preview must still allow saving, in `CORE/PluginCatalog.java` and `CORE/request/PluginRequest.java` (depends on T042, T035)
- [X] T044 [US2] Resolve installs for approved source-URL requests from the URL (or the site it points to) with the same checksum rules, and tell reviewers when the source is unsigned (FR-020), in `CORE/window/WindowRunner.java` (depends on T042, T023)
- [X] T045 [P] [US2] Preview rendering (escaped excerpt, status, content type, timeout/size/blocked messages) and request form with source URL field in `RES/PluginCatalog/request.jelly` and `RES/PluginCatalog/requests.jelly`

**Checkpoint**: Source-URL requests work

---

## Phase 7: User Story 3 - Private update sites for in-house plugins and forks (Priority: P2)

**Goal**: Stewards register signed private sites, ordered before the default site, with tokens handled safely and shadowing gated by administrators.

**Independent Test**: Register a site signed by its own certificate that offers a plugin also on the default site; verify Test connection, resolution and install from it, and rejection of metadata signed by another certificate.

### Tests for User Story 3

- [X] T046 [P] [US3] Unit tests for `PrivateUpdateSite` signature validation (own certificate accepted, other rejected, malformed/expired/non-PEM certificate errors, `signatureCheck=false` still honoured) in `UT/PrivateUpdateSiteTest.java`
- [X] T047 [P] [US3] `JenkinsRule` tests: registration and Test connection output, token never displayed or present in queue, audit, logs, API, errors and previews, token only sent to the site host (not after a cross-host redirect), site order and dependency resolution from private site first, delete keeps plugins, existing custom site untouched until **Manage as private site**, shadowing waits for administrator approval, owner/admin edit rules, in `IT/PrivateSiteTest.java`

### Implementation for User Story 3

- [X] T048 [P] [US3] Implement `PrivateUpdateSite` extending `UpdateSite` with a validator against the site's own PEM certificate, token as `Secret` and query parameter appended only for the site host, per data-model.md `PrivateUpdateSite.certificatePem`, `PrivateUpdateSite.token`, `PrivateUpdateSite.tokenParam`, `PrivateUpdateSite.owner`, `PrivateUpdateSite.position` and `PrivateUpdateSite.adminManaged`, in `CORE/site/PrivateUpdateSite.java`
- [X] T049 [P] [US3] Implement `SiteShadowApproval` per data-model.md `SiteShadowApproval` in `CORE/site/SiteShadowApproval.java`
- [X] T050 [US3] Implement `SiteOrder` (persisted order, private sites inserted ahead of the default site in `UpdateCenter`, owners reorder only their own site; research.md #4, #5) and the thin ordering hook in `core/src/main/java/hudson/model/UpdateCenter.java` plus `CORE/site/SiteOrder.java` (depends on T048)
- [X] T051 [US3] Site endpoints `/sites/add`, `/sites/{id}/edit`, `/delete`, `/reorder`, `/testConnection` (plugin count and signature result, using `SafeOutboundFetcher`), `/convert` (Administer) and `/sites/approveShadow` (Administer), all `@RequirePOST` with ownership checks per FR-010 and audit, in `CORE/PluginCatalog.java` (depends on T050, T049, T011)
- [X] T052 [US3] Shadow detection in the resolver: a private-site plugin whose id is installed, in the catalog or offered by another site and has no `SiteShadowApproval` yields `WAITING_ADMIN_APPROVAL` (FR-037; research.md #6), in `CORE/window/WindowRunner.java` and `CORE/VersionPolicyResolver.java` (depends on T049, T023)
- [X] T053 [US3] Unreachable site at window time: mark it failed, skip it, and never resolve its plugins from a lower-priority site (spec edge case), in `CORE/window/WindowRunner.java` (depends on T050)
- [X] T054 [US3] Handle revoked Plugins/Install holders: set `PrivateUpdateSite.adminManaged` and keep their queued actions attributable, in `CORE/site/PrivateUpdateSite.java` (depends on T048)
- [X] T055 [P] [US3] `sites.jelly` with registration form (token write-only), drag-to-reorder script, keyboard up/down buttons, and Test connection, plus a Shadow-approval control for Administer, in `RES/PluginCatalog/sites.jelly`, `RES/PluginCatalog/sites.js` and `RES/PluginCatalog/sites.scss`
- [X] T056 [US3] Add `privateSites` to the configuration-as-code surface (token exposed only as `Secret`) in `CORE/PluginCatalog.java` and `CORE/site/PrivateUpdateSite.java` (depends on T048, T033)

**Checkpoint**: Private sites usable independently

---

## Phase 8: User Story 5 - Staying patched automatically (Priority: P3)

**Goal**: Policy-driven re-resolution at every window with security-warning skips.

**Independent Test**: Publish a newer patch; after the next window it is installed while a pinned entry is unchanged.

### Tests for User Story 5

- [X] T057 [P] [US5] `JenkinsRule` test: Latest patch 3.4 → 3.4.1 but not 3.5.0, Latest takes a new major, Pinned untouched, active warning gives *Skipped — security warning* with advisory link (including for a dependency), in `IT/PolicyUpgradeTest.java`

### Implementation for User Story 5

- [X] T058 [US5] In `WindowRunner`, re-resolve every `LATEST_PATCH` and `LATEST` entry against freshly refreshed metadata and queue `UPGRADE` entries; leave `PINNED` alone, in `CORE/window/WindowRunner.java` (depends on T023)
- [X] T059 [US5] Security-warning gate using `UpdateSite.Data.getWarnings()` and `Warning.isRelevantToVersion` for the plugin and its dependencies, setting `SKIPPED_SECURITY_WARNING` and `QueueEntry.advisoryUrl` per data-model.md `QueueEntry.status`, in `CORE/window/WindowRunner.java` (depends on T023)
- [X] T060 [P] [US5] Show *Skipped — security warning* with an advisory link and policy flag notes in `RES/PluginCatalog/queue.jelly` and `RES/PluginCatalog/entries.jelly`
- [X] T061 [US5] Steward **Upgrade** and **Install** actions on entries via `/entries/{id}/queue` (`@RequirePOST`, Plugins/Install, catalog entries only) in `CORE/PluginCatalog.java` (depends on T030)

**Checkpoint**: Auto-patching works

---

## Phase 9: User Story 6 - Roll back a bad upgrade (Priority: P3)

**Goal**: Roll back to the retained previous version, or a chosen listed version, at the next window or immediately, without immediate re-upgrade.

**Independent Test**: Upgrade through a window, roll back both ways, verify versions and queue records.

### Tests for User Story 6

- [X] T062 [P] [US6] `JenkinsRule` test: rollback with retained backup, with none (version chosen from the site list), **Roll back now** with safe restart, and no re-upgrade to the rolled-back version at the next window until a newer version is published or an upgrade is explicitly queued, in `IT/RollbackTest.java`

### Implementation for User Story 6

- [X] T063 [US6] Implement `ROLLBACK` queueing via `/entries/{id}/queue` (`rollback`, `rollbackNow`) using `PluginWrapper.getBackupVersion` or a chosen listed version (research.md #12), in `CORE/PluginCatalog.java` and `CORE/window/WindowRunner.java` (depends on T061)
- [X] T064 [US6] Set `CatalogEntry.heldAtVersion` on rollback and clear it on explicit upgrade or newer published version (FR-028; research.md #15), in `CORE/window/WindowRunner.java` and `CORE/CatalogEntry.java` (depends on T063, T012)
- [X] T065 [P] [US6] Roll back / Roll back now controls and the version chooser in `RES/PluginCatalog/entries.jelly`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T066 [P] Write the delegation guide and Steward quick-start (including Artifactory and Nexus notes) in `docs/plugin-catalog-delegation.md` and `docs/plugin-catalog-steward-quickstart.md`
- [X] T067 [P] Add `Messages.properties` and Jelly `.properties` keys for every user-visible string; confirm no hard-coded text in `CORE/` and `RES/`
- [X] T068 [P] Accessibility pass (WCAG 2.1 AA: labels, focus order, keyboard reorder, contrast, escaped excerpts) over all `RES/PluginCatalog/*.jelly`
- [X] T069 Secret-leak sweep: test that a token never appears in queue API, audit log, logger output, exception messages, previews or CSV/JSON exports, in `IT/TokenLeakTest.java`
- [X] T070 Performance check: a window with 40 queued actions completes in under 15 minutes (SC-004) in `IT/WindowPerformanceTest.java`
- [X] T071 Run the `quickstart.md` scenarios and the commands `mvn -pl core test -Dtest='jenkins.plugins.catalog.**'` and `mvn -pl test test -Dtest='jenkins.plugins.catalog.**'`; fix failures
- [X] T072 Run the repository formatting/spotless and static-analysis checks required by `CONTRIBUTING.md` over the new code

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)** → **Foundational (Phase 2)** → user stories → **Polish (Phase 10)**
- US1 (P1) first; it supplies the request, queue and window machinery the others extend.

### User Story Dependencies

- **US1**: after Foundational. No other story dependencies.
- **US7**: after US1 for T026 onward (shares `PluginCatalog.java`); otherwise independent.
- **US4**: after US1 (extends requests).
- **US2**: after US1 and US4's T035 (edit triggers preview); uses T011.
- **US3**: after US1 (needs `WindowRunner`); T056 needs US7's T033.
- **US5**: after US1; T061 needs US7's T030.
- **US6**: after US5's T061.

### Within Each Story

- Tests first and failing, then models, services, endpoints, views.
- Tasks editing the same file (`CORE/PluginCatalog.java`, `CORE/window/WindowRunner.java`) are sequential.

### Parallel Opportunities

- Foundational T004–T007, T009–T012 and tests T013–T014 run in parallel (different files).
- After US1, US7, US4, US3 and US5 can proceed in parallel by different developers, mindful of shared files.
- Within a story, all `[P]` test tasks and views run in parallel.

## Parallel Example: User Story 1

```text
Task: "Unit tests for the request state machine in UT/PluginRequestTest.java"
Task: "Unit tests for window cron evaluation in UT/MaintenanceWindowTest.java"
Task: "JenkinsRule end-to-end test in IT/RequestToInstallTest.java"
Task: "Jelly views under RES/PluginCatalog/"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational.
2. Phase 3 (US1).
3. **Stop and validate** with the end-to-end test and the quickstart "End to end" scenario.

### Incremental Delivery

1. Foundation + US1 → MVP.
2. US7 (governance, permissions) and US4 (approval trail) → safe to roll out.
3. US2 (preview), US3 (private sites).
4. US5 (auto-patching), US6 (rollback).
5. Polish.

## Notes

- [P] = different files, no dependencies on incomplete tasks.
- Commit after each task or logical group.
- With the catalog off, no behaviour may change (SC-009); every task touching `UpdateCenter` or `PluginManager` must be guarded.
