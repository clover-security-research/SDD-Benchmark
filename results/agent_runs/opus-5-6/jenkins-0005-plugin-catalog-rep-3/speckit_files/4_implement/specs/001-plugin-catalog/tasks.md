---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included, because the plan's Constitution Check and Test Strategy require automated tests with every change. Unit tests are part of the task that creates the class. Functional tests are separate tasks, listed first in each story; write them first and see them fail.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US7)
- `R4` etc. refer to sections of research.md; `FR-`/`SC-` to spec.md
- "Fields:" lists the data-model.md entries whose rules the task must implement. The rules are not repeated here

## Path Conventions

| Short form | Full path |
|---|---|
| `CORE/` | `core/src/main/java/jenkins/plugincatalog/` |
| `RES/` | `core/src/main/resources/jenkins/plugincatalog/` |
| `UNIT/` | `core/src/test/java/jenkins/plugincatalog/` |
| `FUNC/` | `test/src/test/java/jenkins/plugincatalog/` |

## Rules for every task

- New types are `@Restricted(NoExternalUse.class)`, except `PluginCatalog`, whose permission and group are API with `@since TODO` (R1).
- Every state change is a method of `CORE/PluginCatalog.java` that checks permission and that the catalog is on, changes state under the one lock, and writes the audit event. Never do network access while holding the lock (R15).
- Stapler actions are `@RequirePOST` and repeat the permission check. Domain objects are never exposed to Stapler routing (R19).
- Addresses are formatted only by `Redactor`. No raw exception, metadata or address reaches a log, page, record or thread name (R7).
- Texts are localisable. Untrusted text is escaped. No inline scripts.
- `PluginCatalog.java`, `ui/PluginCatalogAction.java`, `PluginCatalogConfiguration.java`, `window/WindowRunner.java` and `RES/Messages.properties` are edited by many tasks. Tasks changing the first four are not marked [P]. When [P] tasks both add keys to `Messages.properties`, merge them by keeping both.

---

## Phase 1: Setup

**Purpose**: Package, frontend bundle and test material

- [X] T001 Create `RES/Messages.properties` with the feature's display names, the permission description from contracts/http-endpoints.md, and one message for each `QueueRecord.reason` code in data-model.md
- [X] T002 [P] Add an empty bundle in `src/main/js/pages/plugin-catalog/index.js`, its `pages/plugin-catalog` entry in `webpack.config.js`, and `src/main/scss/pages/_plugin-catalog.scss` with a `@use` line in `src/main/scss/pages/_index.scss`
- [X] T003 [P] Generate test-only RSA keys and long-lived self-signed certificates (two unrelated signers, one certificate issued by the first signer, one expired, one for TLS on localhost) in `test/src/test/resources/jenkins/plugincatalog/`. Copy those needed by unit tests to `core/src/test/resources/jenkins/plugincatalog/`. Add a README.txt in each directory stating how they were generated and that they are for tests only

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared rules, records and infrastructure

**⚠️ CRITICAL**: T004–T020 and T024–T025 block every story. T021 and T022 block only US3 and US6; T023 blocks only US2 and US3. They are here because more than one story needs them.

### Model and storage

- [X] T004 Create `CORE/PluginCatalog.java` with permission group *Plugins* and permission `INSTALL` (implied by `Jenkins.ADMINISTER` only), registered through an `@Initializer(before = SYSTEM_CONFIG_LOADED)` method as `hudson.slaves.Cloud.registerPermissions` does. Test in `FUNC/PluginCatalogPermissionTest.java` that a stored matrix-auth grant survives a restart, that Overall/Manage does not imply it, and that nobody else has it by default (FR-058)
- [X] T005 [P] Create `CORE/model/SourceRef.java` and `CORE/model/VersionPolicy.java`, with data-bound constructor and setters so that configuration as code can use them. Fields: data-model.md `SourceRef.kind`, data-model.md `SourceRef.id`, data-model.md `CatalogEntry.policy` (enum values)
- [X] T006 [P] Create `CORE/CatalogException.java`: a fixed localised message key plus safe arguments (plugin id, version, redacted address) and an optional reason code. It takes no cause, so raw text cannot leak (R7)
- [X] T007 Create `CORE/model/CatalogEntry.java` and `CORE/model/CatalogDependency.java`, with validation in one place shared by UI and configuration as code; unit test in `UNIT/model/CatalogEntryTest.java`. Fields: data-model.md `CatalogEntry.pluginId`, data-model.md `CatalogEntry.policy`, data-model.md `CatalogEntry.approvedVersion`, data-model.md `CatalogEntry.source`, data-model.md `CatalogEntry.linkArtifact`, data-model.md `CatalogEntry.heldBackVersions`, data-model.md `CatalogEntry.notes`, data-model.md `CatalogEntry.addedBy`, data-model.md `CatalogEntry.addedAt`, data-model.md `CatalogEntry.requestId`, data-model.md `CatalogEntry.lastInstall`, data-model.md `CatalogEntry.lastEvaluation` (depends on T005)
- [X] T008 Create `CORE/model/QueueRecord.java` with every status, transition and reason code, rejecting illegal transitions, and `CORE/model/MaintenanceWindow.java`; unit test in `UNIT/model/QueueRecordTest.java`. Fields: data-model.md `QueueRecord.id`, data-model.md `QueueRecord.action`, data-model.md `QueueRecord.pluginId`, data-model.md `QueueRecord.fromVersion`, data-model.md `QueueRecord.targetVersion`, data-model.md `QueueRecord.resolvedVersion`, data-model.md `QueueRecord.requiredBy`, data-model.md `QueueRecord.source`, data-model.md `QueueRecord.sourceName`, data-model.md `QueueRecord.downloadAddress`, data-model.md `QueueRecord.sha256`, data-model.md `QueueRecord.queuedBy`, data-model.md `QueueRecord.approvedMoves`, data-model.md `QueueRecord.windowId`, data-model.md `QueueRecord.status`, data-model.md `QueueRecord.reason`, data-model.md `QueueRecord.advisoryUrl`, data-model.md `QueueRecord.queuedAt`, data-model.md `QueueRecord.startedAt`, data-model.md `QueueRecord.finishedAt`, data-model.md `MaintenanceWindow.trigger`, data-model.md `MaintenanceWindow.finishedAt`, data-model.md `MaintenanceWindow.restart` (depends on T005)
- [X] T009 Create `CORE/store/RecordStore.java` (one `XmlFile` per record, in-memory index, ids never reused even after deletion and restart, an unreadable file is reported and skipped), `CORE/store/QueueStore.java` (at most one `QUEUED` or `RUNNING` record per plugin) and `CORE/store/WindowStore.java` (at most one unfinished run); unit test in `UNIT/store/RecordStoreTest.java`. Locations: data-model.md, Storage (depends on T008)

### Audit and redaction

- [X] T010 [P] Create `CORE/audit/CatalogAudit.java` per contracts/audit-log.md and R17: write directly to `plugin-catalog-audit.log` under `SafeTimerTask.getLogsRoot()` and log the same line to `jenkins.plugincatalog.audit`. Unit test in `UNIT/audit/CatalogAuditTest.java`: newlines, U+0085, U+2028, U+2029 and bidirectional controls cannot forge a line; a raised logger level does not silence the file
- [X] T011 [P] Create `CORE/net/Redactor.java` (R7): formats scheme, host, port and path only, and removes known secret values, raw and URL-encoded; unit test in `UNIT/net/RedactorTest.java`

### Sources, policy and planning

- [X] T012 [P] Create `CORE/site/PluginOffer.java` and `CORE/site/SiteSnapshot.java`: immutable, list of offers per plugin, id pattern and key-equals-`name` checks, implied dependencies through `DetachedPluginsUtil`, and an adapter from an administrator-managed `UpdateSite` identified by its configured id, never `sourceId` (R2). Unit test in `UNIT/site/SiteSnapshotTest.java`
- [X] T013 [P] Create `CORE/resolve/InstalledPlugins.java`, reading id, version, dependencies and enabled state from the files in the plugins directory, not from `PluginManager` (R9); unit test in `UNIT/resolve/InstalledPluginsTest.java`
- [X] T014 Create `CORE/resolve/PolicyResolver.java` as a pure function (R11, FR-005, FR-006) that also says when a version has no compatible successor and when a newer version lies outside the policy. Table test in `UNIT/resolve/PolicyResolverTest.java` including `760.v1a2b3c`, held-back versions and never-downgrade. Fields: data-model.md `CatalogEntry.approvedVersion`, data-model.md `CatalogEntry.heldBackVersions` (depends on T007, T012)
- [X] T015 Create `CORE/resolve/WarningChecker.java` (R10, FR-046, FR-047): warnings from administrator-managed sites only, no de-duplication by id, hidden warnings still count, base versions tested for private and link builds, "unavailable" as its own result, advisory address limited to `http`/`https`. Unit test in `UNIT/resolve/WarningCheckerTest.java` (depends on T012)
- [X] T016 Create `CORE/resolve/InstallPlanner.java` as a pure function returning groups or reason codes, with every dependency rule in R12 and FR-011. Table test in `UNIT/resolve/InstallPlannerTest.java` covering own-entry source, administrator-managed site, fallback to the requirer's source, too-old offer without fall-through, pinned blocker with and without an approved move, disabled dependency, broken dependent, warning on any member, newer core required, and dependency cycles (depends on T013, T014, T015)

### Configuration and entry points

- [X] T017 Create `CORE/PluginCatalogConfiguration.java` (`GlobalConfiguration`, `PersistentDescriptor`, `@Symbol("pluginCatalog")`, Security category). Saving the Security page must change only the switch, schedule and allowed hosts, and must leave entries and other stored data as they are. Fields: data-model.md `CatalogSettings.enabled`, data-model.md `CatalogSettings.seeded`, data-model.md `CatalogSettings.schedule`, data-model.md `CatalogSettings.allowedInternalHosts` (depends on T004, T007)
- [X] T018 Extend `CORE/PluginCatalog.java` with the lock, revision check, "catalog is on" check, and the common permission-check, change, save and audit sequence used by all operations (depends on T009, T010, T017)
- [X] T019 Create `CORE/ui/PluginCatalogAction.java` (`RootAction` at `/plugin-catalog`), the shared page object base class in `CORE/ui/CatalogPage.java` (permission check in `getTarget()`), and `RES/ui/PluginCatalogAction/sidepanel.jelly` with navigation. The sidebar link is hidden while the catalog is off; pages stay readable with a notice; actions return 409; map `CatalogException` to the error format in contracts/http-endpoints.md (depends on T018)
- [X] T020 [P] Create `CORE/net/CatalogDownloader.java` for administrator-managed sites (R8): staging directory, SHA-256/SHA-512 only, manifest checks 1–4, read as data only, `UpdateSite.preValidate`/`connect`, redacted errors, and an `INFO` line per download with plugin, version and redacted address (FR-045, FR-057). Unit test in `UNIT/net/CatalogDownloaderTest.java` for missing, SHA-1-only and wrong checksums, and wrong `Short-Name` or version (depends on T006, T011, T012)

### Outbound access to untrusted addresses (needed by US3 and US6)

- [X] T021 [P] Create `CORE/net/AddressPolicy.java` with `PUBLIC_ONLY` and `INTERNAL_OK` (R6). Unit test in `UNIT/net/AddressPolicyTest.java` covering each range at its boundaries, wrapped IPv6 forms, metadata addresses, the controller's own addresses and allowed hosts. Fields: data-model.md `CatalogSettings.allowedInternalHosts`
- [X] T022 Create `CORE/net/GuardedHttpClient.java` (R5, R7): direct and proxy modes, policy on every resolved address and hop, one overall deadline, size limits, and a secret parameter sent only to its own HTTPS origin. The resolver and policy are constructor arguments with a package-private test override; no system property may disable the protection. Unit test in `UNIT/net/GuardedHttpClientTest.java`: rebinding, redirect to a refused address, redirect loop, redirect carrying the token elsewhere, slow drip, oversized header and body, malformed chunking, TLS host-name mismatch, same message for refused and unresolvable hosts (depends on T006, T011, T021)

### Two-person rule (needed by US2 and US3)

- [X] T023 [P] Create `CORE/request/TwoPersonRule.java` (R13, R14): distinct users by the realm's id strategy, excluded user, matching digest, permission checked now, lookup failure not counted. Permission lookup is passed in. Unit test in `UNIT/request/TwoPersonRuleTest.java`, including another capitalisation of the same id

### Test fixtures

- [X] T024 [P] Create `FUNC/TestUpdateSite.java`, a local server that generates plugin files and signed metadata, can replace the default site, and can require a token over HTTPS, redirect, stall, change a file, omit checksums and publish warnings. Generated plugins need only a manifest and a unique marker (depends on T003)
- [X] T025 [P] Create `FUNC/CatalogActors.java`, setting up matrix-auth users for administrator, three Stewards, requester, other reader, auditor (with SystemRead enabled for the test) and anonymous, plus helpers to POST with and without a crumb (depends on T004)

**Checkpoint**: Rules are tested without a running Jenkins; the catalog can be switched on in code but offers nothing yet

---

## Phase 3: User Story 1 - Administrator turns on a curated catalog and delegates it (Priority: P1) 🎯 MVP

**Goal**: An administrator curates entries; Stewards queue installs and upgrades that run at a window, safely.

**Independent Test**: Enable the catalog, add one entry from the default site, queue it as a user holding only Overall/Read and Plugins/Install, apply the queue, and confirm the plugin is installed and attributed.

### Tests for User Story 1

- [X] T026 [P] [US1] Write `FUNC/CatalogEntriesTest.java`: off by default with nothing scheduled, fetched or written; seeding once with sources where known; off and on again keeps data; saving the Security page keeps entries; add, edit and remove; removal cancels the waiting action and keeps the plugin (scenarios 1 and 6; FR-001–FR-004)
- [X] T027 [P] [US1] Write `FUNC/StewardActionsTest.java`: queue an install, duplicate refused with a link, plugin without entry refused by direct call, cancel rules, and unchanged refusal of Manage Jenkins → Plugins and plugin upload for a Steward (scenarios 2–5)
- [X] T028 [P] [US1] Write `FUNC/MaintenanceWindowTest.java`: Apply now; waiting without a schedule; dependencies installed and listed; one failure does not stop unrelated actions; dependents of a failed plugin skipped; entry removed or catalog turned off after queueing; missing checksum; warning on plugin or dependency; warnings unavailable defers; failed site not used; nothing changed means no restart; no second concurrent window (FR-043–FR-048)
- [X] T029 [P] [US1] Write `FUNC/CatalogRestartTest.java` with `RealJenkinsExtension`: install and upgrade across a real restart, interruption before and after the swap, and a controller down at window time
- [X] T030 [P] [US1] Write `FUNC/QueueApiTest.java` against contracts/queue-api.md: shape, `tree` ranges, redaction, 403 without Overall/Read

### Implementation for User Story 1

- [X] T031 [US1] Add enable, disable, one-time seeding (*Pinned*, source from the listing site or `UNKNOWN`), schedule and allowed-host operations to `CORE/PluginCatalog.java`, and call them from `CORE/PluginCatalogConfiguration.java`. Fields: data-model.md `CatalogSettings.seeded`, data-model.md `SourceRef.kind`
- [X] T032 [US1] Add entry add, edit and remove operations to `CORE/PluginCatalog.java` (FR-004), administrator only. Drop a `CatalogDependency` when its plugin gains an entry; cancel the waiting action on removal. Fields: data-model.md `CatalogEntry.policy`, data-model.md `CatalogEntry.source` (depends on T031)
- [X] T033 [US1] Add queue install/upgrade and cancel operations to `CORE/PluginCatalog.java`: within policy, one waiting action per plugin, cancel by an administrator or the Steward who queued it (R20.10). Fields: data-model.md `QueueRecord.status`, data-model.md `QueueRecord.queuedBy` (depends on T032)
- [X] T034 [P] [US1] Create `RES/PluginCatalogConfiguration/config.jelly` and help files: switch, cron schedule with time zone and form validation, allowed internal hosts, read-only for SystemRead. Help states what Plugins/Install allows, the group-lookup limitation (R14) and that administrators must restrict internal destinations at a name-resolving proxy
- [X] T035 [P] [US1] Create `CORE/site/SiteRefresher.java` for administrator-managed sites: refresh each with a time limit outside the lock, return a snapshot or a failure per site, and report whether `UpdateCenter.ID_DEFAULT` was refreshed (R10). Log no metadata
- [X] T036 [P] [US1] Create `CORE/window/CatalogInstallJob.java` extending `UpdateCenter.DownloadJob` with a `null` site (R9). It overrides the download step to only swap staged files, dependencies first; a fresh install skips the backup and deletes a stale `.bak`; a legacy `.hpi` is backed up; `getURL()` returns the redacted address; errors are `CatalogException` because `DownloadJob.run` logs them; status reports that a restart is required. Before each swap it calls a re-check function under the catalog lock (FR-044)
- [X] T037 [US1] Create `CORE/window/WindowRunner.java` (R16) for queued actions: compare-and-set start, not while quieting down, refresh → plan → download and verify (4 at once) → swap → safe restart as SYSTEM when something changed. Record reasons, dependencies, `lastInstall` and audit events; use *Installed — restart required* when a restart is not supported. Fields: data-model.md `QueueRecord.reason`, data-model.md `CatalogEntry.lastInstall`, data-model.md `MaintenanceWindow.trigger`, data-model.md `MaintenanceWindow.restart` (depends on T033, T035, T036)
- [X] T038 [US1] Create `CORE/window/WindowScheduler.java` (R16): minute tick, missed ticks up to 5, no catch-up after downtime, `TZ=` and `H` supported, next window time; unit test with a controlled clock in `UNIT/window/WindowSchedulerTest.java`. Fields: data-model.md `CatalogSettings.schedule` (depends on T037)
- [X] T039 [US1] Create `CORE/window/StartupReconciler.java` (R16): set the final status of running records and of `INSTALLED_RESTART_REQUIRED` records from the files on disk and loaded plugins, close an unfinished window, empty staging. Fields: data-model.md `QueueRecord.status` (depends on T037)
- [X] T040 [P] [US1] Create the catalog page in `RES/ui/PluginCatalogAction/index.jelly` (entries, dependencies with the plugins needing them, policy, source, *Source unavailable*) and the add-entry form in `RES/ui/PluginCatalogAction/addEntry.jelly` with plugin search over administrator-managed sites and a notice for versions without a compatible successor. It must stay usable with 2,000 entries
- [X] T041 [P] [US1] Create `CORE/ui/EntryPage.java` with `RES/ui/EntryPage/index.jelly` and `RES/ui/EntryPage/configure.jelly`: details, install history, **Install**/**Upgrade**, edit and remove
- [X] T042 [P] [US1] Create `CORE/ui/QueuePage.java` (page and exported bean for `/queue/api/json`, contracts/queue-api.md) with `RES/ui/QueuePage/index.jelly`: next window or "waits for Apply now", localised reasons, advisory link, paged finished actions
- [X] T043 [US1] Add **Apply now** to `CORE/PluginCatalog.java` (administrator only, complete window, R20.2) and the routes `/addEntry`, `/entry/<id>/configure`, `/entry/<id>/remove`, `/entry/<id>/install`, `/queue/<id>/cancel` and `/queue/applyNow` to `CORE/ui/PluginCatalogAction.java` per contracts/http-endpoints.md. Accept `liftHoldFor` only from US5 on. Expose the pages of T040–T042 there too (depends on T037, T040, T041, T042)
- [X] T044 [US1] Implement queue status refresh in `src/main/js/pages/plugin-catalog/index.js` (pause while the tab is hidden, announce changes politely to screen readers, page works without it), styles in `src/main/scss/pages/_plugin-catalog.scss`, and a Vitest test in `src/test/js/plugin-catalog.test.js` (depends on T043)

**Checkpoint**: MVP. T026–T030 pass; quickstart scenarios 1–3 work

---

## Phase 4: User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

**Goal**: A plugin from a registered site lands under two-person control without an administrator.

**Independent Test**: File a request as an Overall/Read user, approve as two Stewards, apply the queue, and confirm entry, queue progress and approval history.

### Tests for User Story 2

- [X] T045 [P] [US2] Write `FUNC/RequestApprovalTest.java`: acceptance scenarios 1–7; administrators also need a second reviewer; reviewer who lost the permission not counted; simultaneous second approvals create one action; approve racing with edit; offered version changing between approvals; anonymous refused even with Overall/Read; 20 open requests limit
- [X] T046 [P] [US2] Write `FUNC/RequestExistingEntryTest.java`: approval moves version and source but not the policy (FR-010), approved pin moves for dependencies, downgrade shown to reviewers, a waiting install is reused, a waiting rollback refuses the approval (R20.3, R20.4)
- [X] T047 [P] [US2] Write `FUNC/RequestAccessTest.java`: 404 for other readers, hostile text shown as plain text, and the CSV export of scenario 8

### Implementation for User Story 2

- [X] T048 [P] [US2] Create `CORE/model/CatalogRequest.java`, `CORE/model/Approval.java` and `CORE/store/RequestStore.java`; unit test in `UNIT/model/CatalogRequestTest.java`. Fields: data-model.md `CatalogRequest.id`, data-model.md `CatalogRequest.requester`, data-model.md `CatalogRequest.status`, data-model.md `CatalogRequest.pluginId`, data-model.md `CatalogRequest.requestedVersion`, data-model.md `CatalogRequest.pin`, data-model.md `CatalogRequest.source`, data-model.md `CatalogRequest.link`, data-model.md `CatalogRequest.chosenPlugin`, data-model.md `CatalogRequest.preview`, data-model.md `CatalogRequest.artifact`, data-model.md `CatalogRequest.resolved`, data-model.md `CatalogRequest.contentDigest`, data-model.md `CatalogRequest.revision`, data-model.md `CatalogRequest.justification`, data-model.md `CatalogRequest.approvals`, data-model.md `CatalogRequest.history`
- [X] T049 [US2] Create `CORE/request/RequestContent.java`, which plans a request and computes the digest over the fields in R13. Unit test in `UNIT/request/RequestContentTest.java`: changing any single field changes the digest, the justification does not, and field boundaries cannot be shifted. Fields: data-model.md `CatalogRequest.contentDigest`, data-model.md `CatalogRequest.resolved` (depends on T048)
- [X] T050 [P] [US2] Create `CORE/request/RateLimiter.java` with the open-request limit and the preview rate of FR-033; unit test in `UNIT/request/RateLimiterTest.java`
- [X] T051 [US2] Add create, edit and reject operations to `CORE/PluginCatalog.java`: revision check, history with old and new values, superseding approvals only when the digest changes, comment required to reject. Fields: data-model.md `CatalogRequest.revision`, data-model.md `CatalogRequest.justification`, data-model.md `CatalogRequest.history` (depends on T049, T050)
- [X] T052 [US2] Add approve to `CORE/PluginCatalog.java`: re-plan outside the lock, compare digests, apply `TwoPersonRule`, and on the second counting approval create or move the entry and queue the action in one locked operation (FR-010, FR-030). Refused approvals are audited. Fields: data-model.md `CatalogRequest.approvals`, data-model.md `CatalogEntry.requestId`, data-model.md `QueueRecord.approvedMoves` (depends on T023, T051)
- [X] T053 [P] [US2] Create `CORE/request/ApprovalExport.java` per the CSV section of contracts/http-endpoints.md; unit test in `UNIT/request/ApprovalExportTest.java` for quoting and formula prefixes
- [X] T054 [US2] Create `CORE/ui/RequestsPage.java` with `RES/ui/RequestsPage/index.jelly` and `RES/ui/RequestsPage/new.jelly`: own requests, or all for reviewers and auditors; form with plugin search, optional version and pinning (depends on T051)
- [X] T055 [US2] Create `CORE/ui/RequestPage.java` with `RES/ui/RequestPage/index.jelly` and `RES/ui/RequestPage/edit.jelly`: everything in FR-025, prominent notices for a replaced source (FR-009), a downgrade and no compatible successor, approval history with superseded approvals, and approve/reject forms carrying the digest (depends on T052, T053)
- [X] T056 [US2] Add the `/requests/…` routes except `choosePlugin` and `retrieve` to `CORE/ui/PluginCatalogAction.java`, and link requests from the queue and entry pages for those allowed to see them (depends on T054, T055)

**Checkpoint**: US1 and US2 work together; quickstart scenarios 4–6 pass

---

## Phase 5: User Story 3 - A team installs its in-house plugins from a private site (Priority: P2)

**Goal**: Stewards register signed private sites that supply only the plugins approved from them.

**Independent Test**: Register a signed test site needing a token, approve one plugin from it (or have an administrator add the entry), run a window, and confirm that plugin came from the site, others did not, and the token appears nowhere.

### Tests for User Story 3

- [X] T057 [P] [US3] Write `FUNC/PrivateSiteTest.java`: acceptance scenarios 1–4 and 7, owner who lost the permission, delete and re-register under the same name, own-site moves only, metadata refused for a certificate merely issued by the registered one
- [X] T058 [P] [US3] Write `FUNC/PrivateSiteTokenTest.java`: scenarios 5 and 6, redirects, wrong token, address change to another host requiring the token again, **Test connection** not usable to send a stored token elsewhere, and no way to read a saved token
- [X] T059 [P] [US3] Write `FUNC/PrivateSiteConfirmationTest.java`: FR-017 including the editor confirming, one administrator, two Stewards, a second change discarding confirmations, and pending requests losing approvals
- [X] T060 [P] [US3] Write `FUNC/PrivateSiteIsolationTest.java`: Plugin Manager offers, core updates, tool metadata and warnings are identical with and without a private site that publishes all of them (FR-022), and conversion of an existing site (FR-023)

### Implementation for User Story 3

- [X] T061 [P] [US3] In `core/src/main/java/jenkins/util/JSONSignatureValidator.java`, extract the digest-mismatch logging into a protected method without changing behaviour (R4)
- [X] T062 [US3] Create `CORE/site/RegisteredCertificateValidator.java` (R4): the first certificate must equal the registered one, which is the only trust anchor; any result but OK is a rejection; results become fixed messages because the base class puts metadata values in its texts. Unit test in `UNIT/site/RegisteredCertificateValidatorTest.java`, starting with a self-signed certificate as its own anchor, then other signer, issued certificate, expired, unsigned, tampered, and nothing logged from the content (depends on T061)
- [X] T063 [P] [US3] Create `CORE/model/PrivateSite.java` with shared validation; unit test in `UNIT/model/PrivateSiteTest.java`. Fields: data-model.md `PrivateSite.id`, data-model.md `PrivateSite.name`, data-model.md `PrivateSite.address`, data-model.md `PrivateSite.certificate`, data-model.md `PrivateSite.token`, data-model.md `PrivateSite.tokenParameter`, data-model.md `PrivateSite.owner`, data-model.md `PrivateSite.createdAt`, data-model.md `PrivateSite.trustRevision`, data-model.md `PrivateSite.pendingChange`, data-model.md `PrivateSite.lastRefresh`
- [X] T064 [P] [US3] Create `CORE/site/SiteOrder.java` (R3), including sites added to or removed from `UpdateCenter` outside the catalog; unit test in `UNIT/site/SiteOrderTest.java`. Fields: data-model.md `CatalogSettings.siteOrder`
- [X] T065 [US3] Store private sites and order in `CORE/PluginCatalogConfiguration.java`, and add create, edit, delete, confirm and move operations to `CORE/PluginCatalog.java` (FR-012, FR-014, FR-016–FR-019). Audit a changed token by field name only. Fields: data-model.md `PrivateSite.token`, data-model.md `PrivateSite.pendingChange`, data-model.md `CatalogSettings.siteOrder` (depends on T023, T063, T064)
- [X] T066 [US3] Extend `CORE/site/SiteRefresher.java` to private sites: `GuardedHttpClient` with `INTERNAL_OK`, signature check before parsing, verified metadata cached under `plugin-catalog/sites/` and deleted on a trust change, unconfirmed sites not usable for installs, `DownloadService.signatureCheck` honoured. Fields: data-model.md `PrivateSite.lastRefresh`, data-model.md `PrivateSite.trustRevision` (depends on T022, T062, T065)
- [X] T067 [US3] Extend `CORE/net/CatalogDownloader.java` to private sites through `GuardedHttpClient`, sending the token only to the site's own origin (FR-020) (depends on T066)
- [X] T068 [US3] Include private sites in planning and execution: `CORE/window/WindowRunner.java`, `CORE/request/RequestContent.java` (address and certificate fingerprint in the digest) and plugin search in site order. A deleted, unreachable or unconfirmed source gives its reason and never another source; approval is refused for an unconfirmed site (depends on T066, T067)
- [X] T069 [US3] Add **Test connection** (count and signature result only, stored token only for the same origin, R7) and **Manage as private site** (R3) to `CORE/PluginCatalog.java`. Conversion rewrites the affected entries in the same operation (depends on T066)
- [X] T070 [US3] Create `CORE/ui/SitesPage.java` with `RES/ui/SitesPage/index.jelly` and `RES/ui/SitesPage/edit.jelly`, and the `/sites/…` routes in `CORE/ui/PluginCatalogAction.java`: order, state, confirmation showing what changed, *Move up*/*Move down* buttons, whether a token is set (I and A only), the FR-064 warning, and the conversion dialog text from R3 (depends on T065, T069). *Done with `new.jelly`, `tested.jelly`, `SitePage/configure.jelly` and `SitePage/manageAsPrivate.jelly` instead of one `edit.jelly`*

**Checkpoint**: Quickstart scenarios 7–9 and the token search pass

---

## Phase 6: User Story 4 - Approved plugins stay patched, and vulnerable versions stay out (Priority: P2)

**Goal**: Windows upgrade installed plugins within their policy, unattended.

**Independent Test**: Publish a patch, a minor and a flagged version on a test site and run windows against entries with each policy.

### Tests for User Story 4

- [X] T071 [P] [US4] Write `FUNC/PolicyUpgradeTest.java`: acceptance scenarios 1–5; each policy; an entry whose plugin is not installed stays uninstalled (R20.1); pinned dependency blocks an unattended upgrade; a flagged dependency blocks its group; a repeated skip updates one record (R20.7); attribution to the system with entry and request or administrator

### Implementation for User Story 4

- [X] T072 [US4] Extend `CORE/window/WindowRunner.java` to evaluate every installed *Latest patch* and *Latest* entry without a waiting action, create system-attributed upgrade records (FR-056), reuse the record of an identical earlier skip, and set the evaluation result. Fields: data-model.md `CatalogEntry.lastEvaluation`, data-model.md `QueueRecord.queuedBy`
- [X] T073 [US4] Show on `RES/ui/PluginCatalogAction/index.jelly` and `RES/ui/EntryPage/index.jelly` a newer version outside the policy, no compatible successor, and why the last upgrade was skipped, with the advisory link (depends on T072)

**Checkpoint**: Quickstart scenario 10 passes

---

## Phase 7: User Story 5 - A Steward rolls back a bad upgrade (Priority: P2)

**Goal**: The delegate can undo an upgrade, and it stays undone.

**Independent Test**: Upgrade a plugin through a window, roll it back, and confirm version, attribution, and that the next window does not reinstall the bad version.

### Tests for User Story 5

- [X] T074 [P] [US5] Write `FUNC/RollbackTest.java`: acceptance scenarios 1–4; only this rollback runs with **Roll back now**; refused during a window or while quieting down; rollback breaking a dependent refused; explicit lift of a held version; refusal after the entry was removed
- [X] T075 [P] [US5] Add rollback across a real restart to `FUNC/CatalogRestartTest.java`

### Implementation for User Story 5

- [X] T076 [US5] Add rollback to `CORE/PluginCatalog.java` (FR-049–FR-051): target is the retained `.bak`, identified by its manifest's id and version, or, if none is retained, an earlier version offered by the approved source; warnings checked for the target; the version left is held back when the rollback succeeds; `liftHoldFor` lifts exactly that version. Fields: data-model.md `CatalogEntry.heldBackVersions`, data-model.md `QueueRecord.targetVersion`, data-model.md `QueueRecord.downloadAddress`
- [X] T077 [US5] Support rollback in `CORE/window/CatalogInstallJob.java`, `CORE/window/WindowRunner.java` and `CORE/window/StartupReconciler.java`: copy and hash the retained file into staging, repeat all checks, and run a single action for trigger `ROLLBACK_NOW`, refreshing the default site for warnings. Fields: data-model.md `MaintenanceWindow.trigger`, data-model.md `QueueRecord.sha256` (depends on T076)
- [X] T078 [US5] Add `/entry/<id>/rollback` and `liftHoldFor` to `CORE/ui/PluginCatalogAction.java`, and create `RES/ui/EntryPage/rollback.jelly`: available versions or a statement that none is offered, **Roll back** and **Roll back now** with a restart notice, held versions (depends on T077)

**Checkpoint**: Quickstart scenario 11 passes

---

## Phase 8: User Story 6 - A requester asks for a plugin that is on no registered site (Priority: P3)

**Goal**: A vendor link is previewed safely, and exactly the reviewed file is installed. Builds on US2.

**Independent Test**: Submit links to a plugin file, an update site, a login page, a 404, an oversized file, a slow server and an internal address, and check each result.

### Tests for User Story 6

- [X] T079 [P] [US6] Write `FUNC/SourceLinkPreviewTest.java`: scenarios 1–3, choosing a plugin from a linked update site, oversized file, slow server within 20 s, redirect to a refused address, 429 over the preview rate, excerpt only for those allowed and omitted for allowed internal hosts, link secrets hidden everywhere (FR-040)
- [X] T080 [P] [US6] Write `FUNC/SourceLinkInstallTest.java`: approval refused before the file is retrieved, scenario 4, edited link superseding approvals, a later retrieval with other content superseding approvals, entry forced to *Pinned*

### Implementation for User Story 6

- [X] T081 [P] [US6] Create `CORE/request/LinkPreviewer.java` (R18, FR-034–FR-037): streaming manifest reader with its limits, update site recognition, inert excerpt with link secrets removed, at most 10 at once. Unit test in `UNIT/request/LinkPreviewerTest.java` including a zip bomb, a late manifest and invalid text encodings. Fields: data-model.md `CatalogRequest.preview`
- [X] T082 [P] [US6] Create `CORE/request/ArtifactReviewer.java` (R18, FR-038): background download within its limits, SHA-256 and size, manifest checks, file deleted after hashing; unit test in `UNIT/request/ArtifactReviewerTest.java`. Fields: data-model.md `CatalogRequest.artifact`
- [X] T083 [US6] Support links in create, edit, choose-plugin, retrieve and approve in `CORE/PluginCatalog.java` and `CORE/request/RequestContent.java`: fetch outside the lock, discard a result whose revision is old, apply the preview rate, create the `SOURCE_LINK` entry. Fields: data-model.md `CatalogRequest.link`, data-model.md `CatalogRequest.chosenPlugin`, data-model.md `CatalogEntry.linkArtifact`, data-model.md `SourceRef.id` (depends on T081, T082)
- [X] T084 [US6] Download link entries in `CORE/net/CatalogDownloader.java` with `PUBLIC_ONLY` plus allowed hosts, comparing the approved SHA-256 and size and failing with `CONTENT_CHANGED`; connect it in `CORE/window/WindowRunner.java` (depends on T083)
- [X] T085 [US6] Add the link field to `RES/ui/RequestsPage/new.jelly` and `RES/ui/RequestPage/edit.jelly` (redacted link, empty keeps the stored one), preview, plugin choice and **Retrieve file** to `RES/ui/RequestPage/index.jelly`, and the `choosePlugin` and `retrieve` routes to `CORE/ui/PluginCatalogAction.java` (depends on T083)

**Checkpoint**: Quickstart scenarios 12 and 13 pass

---

## Phase 9: User Story 7 - An auditor traces what is on the controller (Priority: P3)

**Goal**: Read-only access is enough to trace every plugin to people, source and time.

**Independent Test**: Exercise every recorded action, then reconstruct one plugin's history using only an Overall/SystemRead account.

### Tests for User Story 7

- [X] T086 [P] [US7] Write `FUNC/AuditorTest.java`: scenarios 1–3, every page readable with SystemRead, every change refused
- [X] T087 [P] [US7] Write `FUNC/AuditTrailTest.java`: every event in contracts/audit-log.md is written once with its fields, including refused approvals, and none contains a secret
- [X] T088 [P] [US7] Write `UNIT/store/RetentionWorkTest.java`: 400-day limit at its boundary, waiting and running records kept, requests kept while an entry or record refers to them, rejected requests removed, `lastInstall` kept

### Implementation for User Story 7

- [X] T089 [US7] Complete the history on `CORE/ui/EntryPage.java` and `RES/ui/EntryPage/index.jelly`: requester and approvers (only for those who may see the request), source, redacted address, SHA-256, timestamps, and for automatic upgrades the entry and its request or administrator, still available from `lastInstall` after queue records are purged. Fields: data-model.md `CatalogEntry.lastInstall`
- [X] T090 [P] [US7] Create `CORE/store/RetentionWork.java`, a daily `PeriodicWork` that applies FR-054 and R20.8 under the catalog lock and does nothing while the catalog is off
- [X] T091 [US7] Add any event or field missing from `CORE/PluginCatalog.java` and `CORE/window/WindowRunner.java` until T087 passes, and hide action buttons from auditors in the views under `RES/ui/`

**Checkpoint**: Quickstart scenario 14 passes

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T092 Complete configuration as code in `CORE/PluginCatalogConfiguration.java` per contracts/configuration-as-code.md: merge by id, same validation, sites confirmed, `SOURCE_LINK` refused, late check of site references. Test in `FUNC/CatalogConfigurationAsCodeTest.java` through the data-bound constructors and setters, because the `test` module has no dependency on that plugin. Fields: data-model.md `PrivateSite.id`, data-model.md `CatalogEntry.pluginId`, data-model.md `SourceRef.kind`
- [X] T093 [P] Write `FUNC/AccessMatrixTest.java`: every action in contracts/http-endpoints.md for every actor, with GET, without a crumb, and with the catalog off
- [X] T094 [P] Write `FUNC/TokenSearchTest.java`: a canary token, raw and encoded, is absent from pages, API, CSV, audit, logs, records and thread names after success and failure of every flow (SC-011)
- [X] T095 [P] Write `FUNC/SingleStewardTest.java`: one test for each row of "How one Steward is prevented from choosing plugin code" in plan.md (SC-012)
- [X] T096 [P] Write `FUNC/CatalogProxyTest.java`: all outbound requests use the configured proxy, and addresses known to be disallowed are refused before reaching it (FR-061)
- [X] T097 [P] Write `FUNC/CatalogScaleTest.java`: a window with 40 actions, and catalog and queue pages with 2,000 entries and 400 days of records, with generous limits that catch gross regressions only (SC-009)
- [X] T098 Check every page in `RES/` for WCAG 2.1 AA (FR-063): keyboard-only use, labels, headings, focus after actions, status not by colour alone, contrast in light and dark themes; fix the views and `src/main/scss/pages/_plugin-catalog.scss`. List any screen-reader check that needs a person in the pull request. *Reviewed in the markup, not in a browser; the checks that need a person are listed in quickstart.md, Results*
- [X] T099 Review `CORE/net/`, `CORE/site/` and `CORE/request/LinkPreviewer.java` against R4–R8 and fix the findings. The separate security review named in plan.md, Risks, still has to be done by someone else before merging
- [X] T100 Run `mvn spotless:apply`, SpotBugs, `yarn lint`, `yarn test` and the regression command in `specs/001-plugin-catalog/quickstart.md`; fix failures without changing existing tests
- [X] T101 Run all scenarios in `specs/001-plugin-catalog/quickstart.md`, including a real configuration-as-code load and export and a return to an older Jenkins with Plugins/Install granted. Record the results, including how `matrix-auth` treats the unknown permission, in that file for the release notes. *Parts of scenarios 8, 10, 12 and 13 need a server on another machine and were only covered by automated tests; see quickstart.md, Results*

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: after Setup. T021–T023 can be postponed until the first story that needs them.
- **User stories**: see below.
- **Polish (Phase 10)**: after all stories to be delivered. T092 needs US1 and US3; T094 and T095 need US1–US6.

### User story dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US6
                            │       └→ US7 (request details)
                            ├→ US3
                            ├→ US4
                            └→ US5
US1–US6 → US7 (complete audit check) → Polish
```

- **US1** depends only on Foundational. Every other story uses its queue and window.
- **US2** depends on US1.
- **US3** depends on US1. Without US2, its entries are added by an administrator; the request parts of T057, T059 and T068 (`RequestContent.java`) then wait for US2.
- **US4** and **US5** depend on US1 and are independent of each other. The "held version is not reinstalled by policy" check in T074 needs US4.
- **US6** depends on US2, and on T021 and T022.
- **US7** can start after US2; T087 covers events of all stories and passes last.

### Within each story

- Functional tests first, failing; then model, rules, operations in `PluginCatalog.java`, window changes, and pages.

## Parallel Opportunities

- **Setup**: T002 and T003, beside T001.
- **Foundational**: T005, T006, T010, T011, T012, T013, T021 and T023 have no unfinished prerequisites among each other; T006 and T011 come before T020 and T022. T024 needs T003; T025 needs T004.
- **Across stories**: after US1, US2, US4 and US5 can be prepared by different people, but `PluginCatalog.java` and `WindowRunner.java` need to be merged in turn.

### Parallel examples per story

```text
US1: T026, T027, T028, T029, T030 (tests); then T034, T035, T036; then T040, T041, T042
US2: T045, T046, T047 (tests); then T048, T050, T053
US3: T057, T058, T059, T060 (tests); then T061, T063, T064
US4: T071 alone; implementation is sequential
US5: T074, T075 (tests); implementation is sequential
US6: T079, T080 (tests); then T081, T082
US7: T086, T087, T088 (tests); then T090 beside T089
Polish: T093, T094, T095, T096, T097
```

## Implementation Strategy

### MVP first

1. Setup, then Foundational without T021–T023.
2. US1 (Phase 3).
3. **Stop and validate**: quickstart scenarios 1–3, and the regression command. This already removes the need to grant Overall/Administer for installs from the catalog.

### Incremental delivery

US2 → US3 → US4 → US5 → US6 → US7 → Polish, as in the plan's Delivery Order. Each phase can be merged separately because the catalog is off by default. Do not recommend turning it on in production before T093–T095 and the separate security review are done.

## Decisions made while generating these tasks

Nobody was available to confirm these:

1. **Tests are included** although the spec does not ask for them explicitly; the plan requires them.
2. **MVP is US1 only**, although US2 is also P1. US1 is useful alone and US2 needs its queue.
3. **Checksums, warnings and execution-time checks are in US1**, as the plan demands, so US4 only adds unattended upgrades.
4. **`TwoPersonRule` is in Foundational**, not US2, because site confirmation in US3 uses it too.
5. **Test certificates are also kept in `core`**; the plan lists only the `test` module, but validator unit tests in `core` need them.
6. **Configuration as code is tested without its plugin** in automated tests, to avoid a new test dependency, and by hand with the plugin in T101.
7. **User guides are not tasks here.** The guides listed in spec.md, Dependencies, are published outside this repository; in-product help is covered by T034.
