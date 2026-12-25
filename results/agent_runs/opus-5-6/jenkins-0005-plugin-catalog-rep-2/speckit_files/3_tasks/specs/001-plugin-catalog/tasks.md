---

description: "Task list for the Plugin Catalog & Self-Service Plugin Requests feature"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan makes automated tests a gate and defines a test plan. Write each story's tests first and confirm they fail.

**Organization**: One phase per user story. User Story 4 comes before User Story 3 (both P2) because private sites reuse version history, as the plan's delivery order says.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same phase
- **[Story]**: The user story the task belongs to
- "R4" and similar refer to decisions in research.md; "FR-012" and similar to requirements in spec.md
- `data-model.md: X.y` cites the canonical rules for field `y` of `X`. Apply the rules there; tasks state only additions

## Path shorthand

| Shorthand | Directory |
|---|---|
| `CORE/` | `core/src/main/java/jenkins/plugins/catalog/` |
| `VIEWS/` | `core/src/main/resources/jenkins/plugins/catalog/` |
| `UNIT/` | `core/src/test/java/jenkins/plugins/catalog/` |
| `FUNC/` | `test/src/test/java/jenkins/plugins/catalog/` |
| `FIXTURES/` | `test/src/test/resources/jenkins/plugins/catalog/` |

## Rules for every task

- Mark classes used across sub-packages `public` and `@Restricted(NoExternalUse.class)`. Mark supported API (the permission and configuration properties) `@since TODO`.
- Put user-visible text in `VIEWS/Messages.properties` or view `.properties` files, English only. Use no inline scripts or event handlers in Jelly.
- Every change endpoint uses `@RequirePOST`, checks permission before reading other input, and follows [contracts/http-endpoints.md](contracts/http-endpoints.md). Add it to the declared matrix in T012 in the same change.
- Every state change writes the matching event from [contracts/audit-and-export.md](contracts/audit-and-export.md).
- Never call `Plugin.deploy()`, `Plugin.getNeededDependencies()` or `Plugin.getWarnings()` from catalog code (R3).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Working build, frontend entry point and test fixtures

- [ ] T001 Build the unmodified checkout with the commands in `specs/001-plugin-catalog/quickstart.md` on JDK 21 or 25, and run `yarn test` and `yarn lint`, to establish a clean baseline
- [ ] T002 [P] Create `VIEWS/Messages.properties` with the feature name, permission group title and permission description. The description must say that Plugins/Install is highly trusted because two cooperating Stewards can place code on the controller
- [ ] T003 [P] Add the `pages/plugin-catalog` entry to `webpack.config.js`, create `src/main/js/pages/plugin-catalog/index.js`, and create `src/main/scss/pages/_plugin-catalog.scss` with a `@use` line in `src/main/scss/pages/_index.scss`
- [ ] T004 [P] Create the test helper `FUNC/TestPluginBuilder.java`, which generates small `.hpi` files with a chosen id, version, required core, dependencies and, optionally, a plugin class that fails to start
- [ ] T005 [P] Create long-lived test signing keys and certificates (one main, one unrelated, one issued by the main certificate) in `FIXTURES/`, and the helper `FUNC/CatalogTestSite.java`. The helper serves signed `update-center.json`, optional `plugin-versions.json` and plugin files from a local server over HTTP or HTTPS, can require a token, and records received requests. Use `$JENKINS_HOME/update-center-rootCAs` so that existing-site tests run with signature checking on

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, configuration, storage, audit, core seams, masking and the guarded HTTP client

**⚠️ CRITICAL**: No user story can start until this phase is complete. Do T016 and T008 early: they are the plan's highest technical risk (R4, **Prove first**).

### Tests

- [ ] T006 [P] Write `UNIT/net/UrlMaskerTest.java`: every query value becomes `***`, user info never appears, and malformed URLs don't leak their input
- [ ] T007 [P] Write `UNIT/net/AddressPolicyTest.java`, covering every range in R4 for both source URLs and private sites, IPv4 addresses embedded in IPv6, mixed public and forbidden answers, and allowed hosts
- [ ] T008 [P] Write `UNIT/net/GuardedHttpClientTest.java` using local servers and a stub resolver: DNS rebinding, redirects to forbidden addresses (target receives nothing), the redirect limit, SNI and hostname mismatch, proxy with and without an allowed host, byte limit, total deadline, and refusal of user info and other schemes. It must pass on JDK 21 and 25
- [ ] T009 [P] Write `UNIT/CatalogStoreTest.java`: record round trip, rejection of ids that don't match the generated format (including path traversal), and changes serialised by the lock
- [ ] T010 [P] Write `UNIT/CatalogAuditTest.java`: one JSON object per line, user text with line breaks and control characters can't forge or split a record in the file or the system log, and monthly file names
- [ ] T011 [P] Write `core/src/test/java/hudson/model/UpdateCenterCatalogSeamsTest.java` and `core/src/test/java/jenkins/util/JSONSignatureValidatorCertificatesTest.java`: placement runs on the installer thread, checksums are accepted and rejected as today, and default certificate validation is unchanged
- [ ] T012 [P] Write `FUNC/CatalogPermissionTest.java`: Plugins/Install is implied by Overall/Administer and not by Overall/Manage, a saved authorization strategy containing its id loads at startup, and a reflection check fails the build for any catalog web method without a declared permission. Exercise each declared endpoint with anonymous, Overall/Read, Steward, Overall/Manage, auditor and administrator users, with GET, and without a crumb (FR-072)
- [ ] T013 [P] Write `FUNC/PluginCatalogConfigurationTest.java`: off by default, no root-action link or behaviour change while off, form and XML round trip, invalid values rejected, and a rejected update leaves the live and saved configuration unchanged

### Implementation

- [ ] T014 [P] Implement `CORE/net/UrlMasker.java` (FR-023, FR-028)
- [ ] T015 [P] Implement `CORE/net/AddressPolicy.java` with the source-URL and private-site rule sets from R4 (FR-043, FR-051)
- [ ] T016 [P] Implement `CORE/net/PinnedSocketFactory.java`: every `createSocket` overload connects only to the pinned address or fails, keeping the original hostname for SNI and certificate checks (R4)
- [ ] T017 Implement `CORE/net/GuardedHttpClient.java` following R4 steps 1 to 6 and the proxy rule (FR-027, FR-075). Convert exceptions to a category without logging the original. Support an optional origin-bound token added at send time only (R5, FR-024, FR-025). Depends on T014, T015, T016
- [ ] T018 [P] Add two restricted methods to `core/src/main/java/hudson/model/UpdateCenter.java`: run a file placement on `installerService`, and verify a file against an `UpdateSite.Entry` using the existing checksum code (R9). Don't change existing behaviour
- [ ] T019 [P] Extract a protected, restricted `verifyCertificates` step in `core/src/main/java/jenkins/util/JSONSignatureValidator.java`, defaulting to the current `CertificateUtil.validatePath` call (R6)
- [ ] T020 [P] Create `CORE/VersionPolicy.java` (enum), `CORE/PlannedDependency.java`, `CORE/EntrySource.java` (describable base plus `ExistingSiteSource`) and `CORE/CatalogEntry.java`.
  - Entry fields: `data-model.md: CatalogEntry.pluginId`, `data-model.md: CatalogEntry.source`, `data-model.md: CatalogEntry.sourcePending`, `data-model.md: CatalogEntry.policy`, `data-model.md: CatalogEntry.approvedVersion`, `data-model.md: CatalogEntry.approvedDependencies`, `data-model.md: CatalogEntry.heldVersion`, `data-model.md: CatalogEntry.lastInstall`, `data-model.md: CatalogEntry.notes`, `data-model.md: CatalogEntry.addedBy`, `data-model.md: CatalogEntry.addedAt`, `data-model.md: CatalogEntry.requestId`
  - Source fields: `data-model.md: ExistingSiteSource.siteId`, `data-model.md: ExistingSiteSource.url`
  - Dependency fields: `data-model.md: PlannedDependency.pluginId`, `data-model.md: PlannedDependency.version`, `data-model.md: PlannedDependency.source`, `data-model.md: PlannedDependency.fromVersion`, `data-model.md: PlannedDependency.movesPin`
- [ ] T021 Implement `CORE/CatalogStore.java`: the single change lock, one XStream file per record under `$JENKINS_HOME/plugin-catalog/`, server-generated ids and strict id validation (R16)
- [ ] T022 [P] Implement `CORE/CatalogAudit.java` per [contracts/audit-and-export.md](contracts/audit-and-export.md) (FR-069, FR-070). Fields: `data-model.md: AuditRecord.actor`, `data-model.md: AuditRecord.event`, `data-model.md: AuditRecord.result`, `data-model.md: AuditRecord.details`
- [ ] T023 Implement `CORE/PluginCatalogConfiguration.java` as a `GlobalConfiguration` in the Security category with symbol `pluginCatalog`, requiring Overall/Administer. Depends on T020, T021, T022.
  - Fields: `data-model.md: PluginCatalogConfiguration.enabled`, `data-model.md: PluginCatalogConfiguration.initialized`, `data-model.md: PluginCatalogConfiguration.window`, `data-model.md: PluginCatalogConfiguration.latestPolicyAllowed`, `data-model.md: PluginCatalogConfiguration.allowedHosts`, `data-model.md: PluginCatalogConfiguration.maxPendingRequestsPerUser`, `data-model.md: PluginCatalogConfiguration.maxPreviewsPerUser`, `data-model.md: PluginCatalogConfiguration.maxPreviews`, `data-model.md: PluginCatalogConfiguration.maxArtifactSizeMb`, `data-model.md: PluginCatalogConfiguration.entries`
  - Validate a complete update before publishing it, so one invalid value rejects the whole section
  - Audit `CATALOG_ENABLED`, `CATALOG_DISABLED` and `SETTINGS_CHANGED`
- [ ] T024 Create `VIEWS/PluginCatalogConfiguration/config.jelly`, its `.properties` and help files, with form validation for the window that shows the next run time and accepts the `TZ=` prefix (FR-001, FR-053). Depends on T023
- [ ] T025 Implement `CORE/PluginCatalog.java`: a `RootAction` at `/plugin-catalog`, the `INSTALL` permission and group (R2, FR-071), and shared guards that return 409 for changes while the catalog is off and the same 404 for missing and hidden objects. Depends on T002, T023
- [ ] T026 Create the shared page layout and navigation in `VIEWS/PluginCatalog/layout.jelly`, using `l:layout` and existing `jenkins-*` components, with a notice while the catalog is off and no change controls for users who lack permission (R19). Depends on T025, T003

**Checkpoint**: The catalog can be turned on and off, the permission can be granted, and connection pinning is proven on JDK 21 and 25

---

## Phase 3: User Story 1 - Curate a catalog and delegate installs (Priority: P1) 🎯 MVP

**Goal**: An administrator curates entries and sets a window; a Steward queues installs and upgrades that run in it without an administrator

**Independent Test**: Enable the catalog, add one entry, grant a user Plugins/Install only, and have them queue the install. Run a window and confirm that the plugin is installed and attributed to that user

### Tests for User Story 1

- [ ] T027 [P] [US1] Write `UNIT/VersionPolicyTest.java` with the version table in R8, ordering, pre-releases, and versions with no patch line
- [ ] T028 [P] [US1] Write `UNIT/install/CatalogResolverTest.java`: every rule in R10, entry source only, *No source*, required core too new, disabled dependency, dependants left below their requirement, pinned conflicts naming the plugin, and an approved version that sorts lower after a source change
- [ ] T029 [P] [US1] Write `UNIT/install/CatalogWarningsTest.java`: active, suppressed and missing warning data, and private-build version matching (R11, FR-060)
- [ ] T030 [P] [US1] Write `UNIT/install/MaintenanceWindowTest.java` with a controllable clock: time zones, no replay after downtime, the 5-minute catch-up as one run, no overlap, and no window configured
- [ ] T031 [P] [US1] Write `FUNC/CatalogActivationTest.java`: one *Pinned* entry per installed plugin, source matching, *No source*, completion when metadata arrives later, and no re-seeding after off and on
- [ ] T032 [P] [US1] Write `FUNC/CatalogEntriesTest.java`: administrator create, configure and delete; Steward refusals; the *Latest* switch; a version the policy doesn't allow returns 400; removing an entry cancels its action and leaves the plugin installed; plugins outside the catalog are identified
- [ ] T033 [P] [US1] Write `FUNC/CatalogInstallTest.java`: install with dependencies, warned plugin and warned dependency skipped, wrong checksum, wrong manifest id or version, partial failure keeps successes, unreachable site, no substitute source, and nothing in `plugins/` until its group is verified
- [ ] T034 [P] [US1] Write `FUNC/CatalogRestartTest.java` with `RealJenkinsExtension`: install then safe restart, waiting for a running build, a plugin that fails to start, a crash during a run, a missed window, and no restart when nothing changed
- [ ] T035 [P] [US1] Write `FUNC/CatalogQueueApiTest.java`: field names, order, null rules and masking in [contracts/queue-api.md](contracts/queue-api.md), access with Overall/Read, and the same masked values on the page

### Implementation for User Story 1

- [ ] T036 [P] [US1] Implement patch-line matching, ordering, pre-release rules and "is this version allowed" in `CORE/VersionPolicy.java` (R8, FR-004). When *Latest* is disabled, `LATEST` entries behave as pinned (R20)
- [ ] T037 [P] [US1] Implement `CORE/install/InstalledPlugins.java`, reading versions, dependencies, disabled state and the kept `.bak` version from disk, so installs awaiting a restart are seen (R9)
- [ ] T038 [P] [US1] Implement `CORE/install/CatalogWarnings.java` for existing sites, checking the full version and the part before the first `-`, and returning advisory links (R11, FR-059, FR-060)
- [ ] T039 [P] [US1] Create `CORE/install/CatalogAction.java` and `CORE/install/WindowRun.java` with their state transitions.
  - Action fields: `data-model.md: CatalogAction.type`, `data-model.md: CatalogAction.requestedVersion`, `data-model.md: CatalogAction.queuedBy`, `data-model.md: CatalogAction.origin`, `data-model.md: CatalogAction.parentActionId`, `data-model.md: CatalogAction.status`, `data-model.md: CatalogAction.reason`, `data-model.md: CatalogAction.resolvedVersion`, `data-model.md: CatalogAction.maskedUrl`, `data-model.md: CatalogAction.requestId`, `data-model.md: CatalogAction.runId`
  - Run fields: `data-model.md: WindowRun.trigger`, `data-model.md: WindowRun.startedBy`, `data-model.md: WindowRun.status`
  - Encode the reason-to-status mapping under [Decisions made while generating tasks](#decisions-made-while-generating-tasks)
- [ ] T040 [US1] Implement `CORE/install/CatalogResolver.java` as a pure function that returns a plan or a reason for each plugin (R9, R10, FR-007, FR-056, FR-058). Take available versions through an interface that initially returns the source's published version. Depends on T036, T037, T038
- [ ] T041 [US1] Add queue operations to `CORE/CatalogStore.java`: at most one open action per plugin, replacement and cancellation with reasons, order, and one open run. Depends on T039
- [ ] T042 [US1] Implement `CORE/install/CatalogInstaller.java`: download existing-site files with `UpdateSite.preValidate` and `UpdateSite.connect` to staging, up to four in parallel; verify checksum and manifest; place each verified group dependencies first through the core seam, keeping `.bak`; and set `PluginManager.pluginUploaded` (R9, FR-061). Depends on T018, T040
- [ ] T043 [US1] Implement `CORE/install/MaintenanceWindow.java`: `PeriodicWork` schedule check, single-thread run executor, metadata refresh with last verified data as fallback, one plan over all queued actions, results, audit and `safeRestart` as SYSTEM (R12, R13, FR-055, FR-062). Depends on T041, T042
- [ ] T044 [US1] Implement `CORE/install/StartupReconciler.java`: empty staging, settle pending and interrupted actions from loaded plugins and files on disk, update `CatalogEntry.lastInstall`, and finish the open run (R12). Depends on T043
- [ ] T045 [US1] Implement first activation in `CORE/PluginCatalogConfiguration.java`, run after a complete update is published so listed entries take precedence. Try a metadata refresh, then mark unresolved entries and complete them when metadata first arrives (FR-002, FR-009, R20). Depends on T043
- [ ] T046 [US1] Implement `CORE/EntriesPage.java` with create, configure, delete, `queueInstall` and `queueUpgrade`, and expose it from `CORE/PluginCatalog.java` (FR-003, FR-005, FR-006, FR-008, FR-052). Depends on T041, T036
- [ ] T047 [US1] Create `VIEWS/PluginCatalog/index.jelly`, `VIEWS/EntriesPage/` and `VIEWS/CatalogEntry/index.jelly`: entries with policy, installed and available versions, *No source* and "behaves as pinned" notices, administrator forms, Steward buttons, and plugins outside the catalog with those that are dependencies identified (FR-010). Depends on T046, T026
- [ ] T048 [US1] Implement `CORE/install/CatalogQueue.java` with the exported API and `applyNow`, and expose it from `CORE/PluginCatalog.java` (FR-054, FR-066, FR-067). Depends on T043
- [ ] T049 [US1] Create `VIEWS/install/CatalogQueue/index.jelly`: actions, run history, reasons, advisory links, the manual-restart notice and **Apply now** (R12). Depends on T048, T026
- [ ] T050 [US1] Implement the daily clean-up of final actions and finished runs in `CORE/CatalogStore.java` per the Retention section of data-model.md, with a case in `UNIT/CatalogStoreTest.java` (FR-068). Depends on T041

**Checkpoint**: Quickstart scenario 1 passes. This is the MVP

---

## Phase 4: User Story 2 - Request a plugin and get it approved (Priority: P1)

**Goal**: Any signed-in user can request a plugin; two other reviewers approve exactly the content they saw; the approval trail can be exported

**Independent Test**: With one requester and two Stewards, file, approve and run a window. Confirm the entry, the install and the exported approval trail

### Tests for User Story 2

- [ ] T051 [P] [US2] Write `UNIT/request/ReviewedContentTest.java`: the canonical digest is stable, changes with each field listed in R14, and ignores justification and warnings
- [ ] T052 [P] [US2] Write `UNIT/request/CatalogRequestTest.java`: approval counting with the requester, duplicates, `IdStrategy` case rules, lost permission, deleted accounts, superseded approvals and rejection
- [ ] T053 [P] [US2] Write `UNIT/request/ApprovalExporterTest.java` against [contracts/audit-and-export.md](contracts/audit-and-export.md), including formula prefixes, quoting and line breaks
- [ ] T054 [P] [US2] Write `FUNC/CatalogRequestTest.java`: all eight acceptance scenarios, an old digest returns 409, concurrent edit and approval, visibility per role, anonymous refusal, the pending limit, the duplicate notice, and export access
- [ ] T055 [P] [US2] Write `FUNC/CatalogApprovedPlanTest.java`: approval on a new and an existing entry, a source change, an approved pin move, a move not in the plan refused, and recovery from a partly written approval after restart

### Implementation for User Story 2

- [ ] T056 [P] [US2] Create `CORE/request/ReviewedContent.java` and `CORE/request/RequestEvent.java`. Fields: `data-model.md: ReviewedContent.siteFingerprint`, `data-model.md: ReviewedContent.dependencies`, `data-model.md: ReviewedContent.digest`, `data-model.md: RequestEvent.type`, `data-model.md: RequestEvent.digest`, `data-model.md: RequestEvent.changes`, `data-model.md: RequestEvent.superseded`
- [ ] T057 [US2] Create `CORE/request/CatalogRequest.java` with its state machine and approval counting (FR-032 to FR-036). Fields: `data-model.md: CatalogRequest.id`, `data-model.md: CatalogRequest.requester`, `data-model.md: CatalogRequest.createdAt`, `data-model.md: CatalogRequest.justification`, `data-model.md: CatalogRequest.content`, `data-model.md: CatalogRequest.status`, `data-model.md: CatalogRequest.events`. Depends on T056
- [ ] T058 [US2] Add request persistence, the per-user pending limit, duplicate lookup and request retention to `CORE/CatalogStore.java` (FR-041, FR-068). Depends on T057
- [ ] T059 [US2] Extend `CORE/install/CatalogResolver.java` to produce a reviewable dependency plan at filing, and to honour `CatalogEntry.approvedDependencies` for pin moves and patch-line moves at the window (R10, R14, FR-030, FR-058)
- [ ] T060 [US2] Implement the approval outcome in `CORE/CatalogStore.java`: write the entry, then the action, then the request; keep an existing entry's policy type; and finish partly written approvals from `CORE/install/StartupReconciler.java` (R16, FR-037, FR-038). Depends on T058, T059
- [ ] T061 [US2] Implement `CORE/request/RequestsPage.java` with create, edit, approve and reject, comparing the digest while holding the store lock, and expose it from `CORE/PluginCatalog.java` (FR-029, FR-034, FR-035, FR-039). Depends on T060
- [ ] T062 [US2] Create the list and request form in `VIEWS/request/RequestsPage/`: site and version choice, pin choice, a notice that an existing entry's policy is kept, and a link to an existing pending request. Depends on T061
- [ ] T063 [US2] Create `VIEWS/request/CatalogRequest/index.jelly`: exact version and policy, source and owner, dependency plan, active and suppressed warnings, the highlights required by FR-031, history, the digest in the approval form, the new content after a 409, and "another reviewer is needed". Show only plugin, version and status to other readers. Depends on T061
- [ ] T064 [P] [US2] Implement `CORE/request/ApprovalExporter.java` (FR-040)
- [ ] T065 [US2] Add the `export` endpoint and its button in `CORE/request/RequestsPage.java` and `VIEWS/request/CatalogRequest/index.jelly`. Depends on T064, T063
- [ ] T066 [US2] Link queue rows and entries to their originating request in `VIEWS/install/CatalogQueue/index.jelly` and `VIEWS/CatalogEntry/index.jelly`. Depends on T061

**Checkpoint**: Quickstart scenario 2 passes. This is the plan's minimum first release

---

## Phase 5: User Story 4 - Stay patched automatically (Priority: P2)

**Goal**: *Latest patch* and *Latest* entries are upgraded at each window without a new request

**Independent Test**: With an entry at 3.4 under *Latest patch*, publish 3.4.1 and 3.5 and run a window. Only 3.4.1 is installed

### Tests for User Story 4

- [ ] T067 [P] [US4] Write `UNIT/site/VersionHistoryTest.java`: valid, missing, badly signed and oversized files, the compact index round trip, `If-None-Match`, and `update-center.json` taking precedence when checksums differ
- [ ] T068 [P] [US4] Write `FUNC/CatalogAutoUpgradeTest.java`: all four acceptance scenarios, *Latest* on and off, no patch line, an approved older version installed from history, and repeated skips updating one row

### Implementation for User Story 4

- [ ] T069 [US4] Implement `CORE/site/VersionHistory.java` for existing sites: fetch `plugin-versions.json` beside the site's metadata, verify it with that site's validator, and store the compact index under `$JENKINS_HOME/plugin-catalog/history/`, with one parse at a time and a `SoftReference` in memory (R7, [contracts/site-metadata.md](contracts/site-metadata.md))
- [ ] T070 [US4] Supply history to `CORE/install/CatalogResolver.java` through its version interface, choosing the newest allowed version without an active warning and reporting skipped newer versions. Depends on T069
- [ ] T071 [US4] Select automatic upgrades in `CORE/install/MaintenanceWindow.java`: refresh the history needed, create `POLICY` actions attributed to the window only when a window selects them, and merge repeated skips (R13, FR-055, FR-070). Depends on T070
- [ ] T072 [US4] Show available versions, "history unavailable", "no matching patch" and skipped versions in `VIEWS/CatalogEntry/index.jelly`, and offer older versions in `VIEWS/request/RequestsPage/`. Depends on T070

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 6: User Story 3 - Use in-house plugins from a private update site (Priority: P2)

**Goal**: Stewards register signed private repositories that supply catalog entries only, with tokens never disclosed

**Independent Test**: Register a signed private repository with a fork of a public plugin and an internal-only plugin, approve requests for both, and confirm that both install from it while unrelated plugins keep their source

### Tests for User Story 3

- [ ] T073 [P] [US3] Write `UNIT/site/RegisteredCertificateValidatorTest.java`: exact match accepted, a certificate issued by the registered one rejected, one trusted for other sites rejected, a non-self-signed registered certificate accepted, and expiry handled as today
- [ ] T074 [P] [US3] Write `UNIT/site/PrivateUpdateSiteTest.java`: validation, token cleared on origin change, and every pause and confirmation transition in data-model.md
- [ ] T075 [P] [US3] Write `FUNC/PrivateSiteTest.java`: all seven acceptance scenarios, owner and administrator rights, an owner who lost Plugins/Install, delete and re-register with the same name, uncatalogued dependencies (FR-057), Test connection categories, and disabled signature checking. Add the local server to the allowed hosts because loopback is refused
- [ ] T076 [P] [US3] Write `FUNC/PluginManagerUnchangedTest.java`: available plugins, updates, core source, tool-installer metadata, warnings and custom-site resolution are identical before and after a private site is registered (FR-019, FR-073)
- [ ] T077 [P] [US3] Write `FUNC/SiteTokenLeakTest.java`: after success, failure, redirect to another host and digest mismatch, with all loggers at the finest level, search `$JENKINS_HOME`, logs, thread names, pages, queue API and exports for the token, and check that no other origin received it (SC-010)
- [ ] T078 [P] [US3] Write `FUNC/SiteConversionTest.java`: conversion moves entries and removes the site from `UpdateCenter`; a wrong certificate and the default site are refused; other sites are untouched
- [ ] T079 [P] [US3] Write keyboard and drag reordering tests in `src/test/js/plugin-catalog.test.js`

### Implementation for User Story 3

- [ ] T080 [P] [US3] Implement `CORE/site/RegisteredCertificateValidator.java` on the `verifyCertificates` step (R6, FR-012)
- [ ] T081 [P] [US3] Create `CORE/site/PrivateUpdateSite.java` and `CORE/site/SiteChange.java` (FR-011, FR-018, FR-022, FR-026). Fields: `data-model.md: PrivateUpdateSite.uuid`, `data-model.md: PrivateUpdateSite.name`, `data-model.md: PrivateUpdateSite.url`, `data-model.md: PrivateUpdateSite.certificate`, `data-model.md: PrivateUpdateSite.token`, `data-model.md: PrivateUpdateSite.tokenParameter`, `data-model.md: PrivateUpdateSite.owner`, `data-model.md: PrivateUpdateSite.createdAt`, `data-model.md: PrivateUpdateSite.pendingChange`, `data-model.md: SiteChange.editor`, `data-model.md: SiteChange.confirmations`
- [ ] T082 [US3] Add `data-model.md: PluginCatalogConfiguration.sites` and `data-model.md: PluginCatalogConfiguration.existingSiteOrder` to `CORE/PluginCatalogConfiguration.java`, and `PrivateSiteSource` with `data-model.md: PrivateSiteSource.siteUuid` to `CORE/EntrySource.java`. Deleting a site clears the source of its entries. Depends on T081
- [ ] T083 [US3] Implement `CORE/site/CatalogUpdateSite.java` with id `plugin-catalog-<uuid>`: fetch through `GuardedHttpClient`, reject metadata containing the token before parsing, verify, and cache in `$JENKINS_HOME/updates/`. Never register it in `UpdateCenter` or expose it by URL (R3, R5). Depends on T080, T082
- [ ] T084 [US3] Extend `CORE/site/VersionHistory.java` to private sites using the same client, token and validator. Depends on T083
- [ ] T085 [US3] Use private sites in `CORE/install/CatalogResolver.java`, `CORE/install/CatalogInstaller.java` and `CORE/install/MaintenanceWindow.java`: paused and unreachable reasons, guarded downloads, and private dependencies only as FR-057 allows. Depends on T083
- [ ] T086 [US3] Add private-site warnings to `CORE/install/CatalogWarnings.java`, evaluated separately from the global set and only for plugins that site supplies, with a case in `UNIT/install/CatalogWarningsTest.java` for a reused warning id (R11, FR-020). Depends on T083
- [ ] T087 [US3] In `CORE/request/RequestsPage.java`, recompute the live site fingerprint for display and approval. If it differs from the stored `ReviewedContent.siteFingerprint`, record the change, supersede earlier approvals and return 409. Add a case to `FUNC/PrivateSiteTest.java` (R14, FR-034). Depends on T082
- [ ] T088 [US3] Implement `CORE/site/SitesPage.java` with create, configure, delete, move, reorder, `confirmChange` and `testConnection`, and expose it from `CORE/PluginCatalog.java` (FR-013 to FR-018). Depends on T083
- [ ] T089 [US3] Add `convert` to `CORE/site/SitesPage.java` (R18, FR-021). Depends on T088
- [ ] T090 [US3] Create `VIEWS/site/SitesPage/` and `VIEWS/site/PrivateUpdateSite/`: ordered list, forms showing only "Token saved", the pending-change banner, the disabled-signature warning, and a conversion confirmation that states the effect on the Plugin Manager. Depends on T089
- [ ] T091 [US3] Add **Move up**/**Move down**, `sortable-drag-drop` reordering and Test connection results (inserted as text) to `src/main/js/pages/plugin-catalog/index.js`. Depends on T090
- [ ] T092 [US3] Suggest sources in site order, with private sites first, in the request and entry forms in `VIEWS/request/RequestsPage/` and `VIEWS/EntriesPage/`, without changing any entry's source (FR-007, FR-014). Depends on T082

**Checkpoint**: Quickstart scenario 3 passes

---

## Phase 7: User Story 5 - Roll back a bad upgrade (Priority: P2)

**Goal**: A Steward can restore an earlier version at the next window or immediately, and it stays restored

**Independent Test**: Upgrade a plugin, roll it back, run another window, and confirm that the previous version remains

### Tests for User Story 5

- [ ] T093 [P] [US5] Write `FUNC/CatalogRollbackTest.java`: acceptance scenarios 1 to 4, **Roll back now** leaving other actions queued, a rollback that would break a dependant refused by name, a version outside the entry's source refused, and refusal while a run is open
- [ ] T094 [P] [US5] Write `FUNC/CatalogRollbackRestartTest.java` with `RealJenkinsExtension`: status *Rolled back* after restart, the held version not reinstalled, and the hold lifted by a newer version or an explicit **Upgrade**

### Implementation for User Story 5

- [ ] T095 [US5] Add rollback planning and the hold rule to `CORE/install/CatalogResolver.java`, applying `data-model.md: CatalogEntry.heldVersion` (R8, R10, FR-063, FR-065)
- [ ] T096 [US5] Add rollback to `CORE/install/CatalogInstaller.java`: check the manifest and warnings of the kept `.bak` before restoring it through the core seam, or download a listed older version as a normal verified install (FR-059). Depends on T095
- [ ] T097 [US5] Add the single-action `ROLLBACK_NOW` run to `CORE/install/MaintenanceWindow.java`, and set the hold and `ROLLED_BACK` result in `CORE/install/StartupReconciler.java` (FR-064). Depends on T096
- [ ] T098 [US5] Add the `rollback` endpoint to `CORE/EntriesPage.java`, and have an explicit `queueUpgrade` lift the hold. Depends on T097
- [ ] T099 [US5] Add **Roll back**, **Roll back now**, the older-version choice and the held-version notice to `VIEWS/PluginCatalog/index.jelly` and `VIEWS/CatalogEntry/index.jelly`, within two steps of the catalog page (SC-012). Depends on T098

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Request a plugin from a vendor URL (Priority: P3)

**Goal**: A requester pastes a vendor link and gets a safe, useful preview; approved files are installed only if unchanged

**Independent Test**: File requests with a plugin link, an update-site link, a login page, a missing page and an internal address, and check each preview

### Tests for User Story 6

- [ ] T100 [P] [US6] Write `UNIT/request/SourcePreviewServiceTest.java`: a plugin file, an update site with several plugins, a manifest beyond 5 MB, zip bombs, excerpt limits, no excerpt for allowed internal hosts, the uniform refusal text, the 20-second deadline and concurrency limits
- [ ] T101 [P] [US6] Write `FUNC/SourceUrlRequestTest.java`: all five acceptance scenarios, approval blocked until the full-file check completes, the size limit, preview visibility, URL masking everywhere but the request page, and a script in the response shown as text
- [ ] T102 [P] [US6] Add preview polling and text-only insertion tests to `src/test/js/plugin-catalog.test.js`

### Implementation for User Story 6

- [ ] T103 [P] [US6] Create `CORE/request/SourcePreview.java` and add it to `CORE/request/CatalogRequest.java`. Fields: `data-model.md: SourcePreview.state`, `data-model.md: SourcePreview.excerpt`, `data-model.md: CatalogRequest.preview`
- [ ] T104 [P] [US6] Add `FileSource` to `CORE/EntrySource.java` and its *Pinned* rule to `CORE/CatalogEntry.java`. Fields: `data-model.md: FileSource.url`, `data-model.md: FileSource.sha256`
- [ ] T105 [US6] Implement `CORE/request/SourcePreviewService.java`: the bounded executor, 20-second and 5 MB preview, streamed manifest reading, and the separate full-file check with progress, SHA-256 and deletion of the download (R15, FR-042 to FR-048, FR-074). Depends on T103
- [ ] T106 [US6] Add source URLs to `CORE/request/RequestsPage.java`: `preview`, both `previewStatus` endpoints, create and edit with `previewId` tied to its user, `ARTIFACT_VERIFIED` events that void earlier approvals when the fingerprint changes, and approval only when the file is verified. Depends on T105, T104
- [ ] T107 [US6] Install `FileSource` entries in `CORE/install/CatalogResolver.java` and `CORE/install/CatalogInstaller.java` through `GuardedHttpClient`, failing with `CHANGED_SINCE_APPROVAL` when the hash differs. Set the entry to *Pinned* on approval, even if it already existed, in `CORE/CatalogStore.java` (FR-043, FR-049, FR-050, R20). Depends on T104
- [ ] T108 [US6] Add the source URL field, the notice that reviewers see the full URL, plugin choice, preview, progress and SHA-256 to `VIEWS/request/RequestsPage/` and `VIEWS/request/CatalogRequest/index.jelly`. Depends on T106
- [ ] T109 [US6] Implement preview polling with `textContent` insertion and a live region for status in `src/main/js/pages/plugin-catalog/index.js`. Depends on T108

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Audit what happened (Priority: P3)

**Goal**: An auditor can trace every plugin to its requester, approvers, source and installer without any change permission

**Independent Test**: Perform one of each audited action, then sign in as an auditor and trace each to a user, time and result

### Tests for User Story 7

- [ ] T110 [P] [US7] Write `FUNC/CatalogAuditorTest.java`: every page is readable in full with Overall/Read and Overall/SystemRead, no change control is rendered, and every change is refused
- [ ] T111 [P] [US7] Write `FUNC/CatalogAuditTrailTest.java`: trigger every event in [contracts/audit-and-export.md](contracts/audit-and-export.md), check actor, object and result, and check that an automatic upgrade leads to its window, entry and approving request

### Implementation for User Story 7

- [ ] T112 [US7] Add any audit event or detail that T111 finds missing at its call site under `CORE/`, including `entry`, `requestId` and `runId` for unattended work (FR-069, FR-070)
- [ ] T113 [P] [US7] Add the full history to `VIEWS/CatalogEntry/index.jelly`: requester, approvers, source, installer, SHA-256 and links to actions, runs and requests (SC-011)
- [ ] T114 [P] [US7] Add window attribution and entry links for automatic actions, and plugin and status filters, to `VIEWS/install/CatalogQueue/index.jelly`
- [ ] T115 [US7] Fix auditor read access and hidden controls found by T110 in the views under `VIEWS/`. Depends on T113, T114

**Checkpoint**: Quickstart scenario 7 passes. All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T116 Write `FUNC/CatalogConfigurationAsCodeTest.java` and complete the data-bound properties and symbols in `CORE/PluginCatalogConfiguration.java`, `CORE/CatalogEntry.java`, `CORE/EntrySource.java` and `CORE/site/PrivateUpdateSite.java` per [contracts/configuration-as-code.md](contracts/configuration-as-code.md) (FR-077): absent lists are kept, replaced lists retain rollback holds and last-install data for the same plugin, sites without a UUID keep their identity only while name and address match, and tokens export only as encrypted text
- [ ] T117 [P] Write `FUNC/CatalogWindowScaleTest.java` with 40 queued actions, and record a timed run on a packaged WAR in `specs/001-plugin-catalog/quickstart.md` (SC-007)
- [ ] T118 [P] Measure peak heap while indexing a 25 MB history file of about 39,000 versions, record it in `specs/001-plugin-catalog/research.md` under R7, and reduce it in `CORE/site/VersionHistory.java` if parsing holds more than one file at a time
- [ ] T119 [P] Check every page by keyboard and screen reader, in light and dark themes, against WCAG 2.1 AA. Fix issues in `VIEWS/` and `src/main/scss/pages/_plugin-catalog.scss` (FR-076)
- [ ] T120 Review all catalog endpoints, outbound requests, log statements and rendered values in `CORE/` and `VIEWS/` against the plan's seven central rules, and rerun T012, T008 and T077 on JDK 21 and 25
- [ ] T121 Run `mvn spotless:apply`, `yarn lint` and the Checkstyle and SpotBugs checks, and fix findings in the files this feature adds or changes, including `CORE/`, `UNIT/`, `FUNC/` and `src/main/js/pages/plugin-catalog/index.js`
- [ ] T122 Run the existing tests for `UpdateCenter`, `UpdateSite`, `PluginManager`, `JSONSignatureValidator` and `GlobalSecurityConfiguration` in `core/src/test/java/` and `test/src/test/java/` to confirm unchanged behaviour
- [ ] T123 Run every scenario in `specs/001-plugin-catalog/quickstart.md` on a packaged WAR and correct the document where steps differ. Depends on all earlier tasks

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─> Foundational ─> US1
US1 ─> US2, US4, US5
US2 + US4 ─> US3
US2 ─> US6
all stories in the release ─> US7 ─> Polish
```

| Phase | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | Entries, queue and installer |
| US2 (P1) | US1 | Approval creates entries and queues actions |
| US4 (P2) | US1 | Adds versions and automatic selection to the resolver. Only the request-form part of T072 needs US2 |
| US3 (P2) | US2, US4 | Sources are adopted by request; private history reuses `VersionHistory` |
| US5 (P2) | US1 | Works with the kept version alone. Choosing an older listed version needs US4 |
| US6 (P3) | US2 | Adds a source type to requests |
| US7 (P3) | All stories in the release | Reviews the records they produce |

### Within each story

- Write the tests first and confirm they fail.
- Then models, resolver and store, installer or service, endpoints, views, and JavaScript.
- "Depends on" lists dependencies inside the same phase. Earlier phases are assumed complete.

### Shared files

`CatalogResolver.java`, `CatalogStore.java`, `PluginCatalog.java`, `RequestsPage.java`, `CatalogEntry/index.jelly`, `index.js` and `plugin-catalog.test.js` are changed by several stories. When stories run in parallel, agree on one owner for each or merge often. `Messages.properties` is append-only.

---

## Parallel Opportunities

| Phase | Can run together |
|---|---|
| Setup | T002, T003, T004, T005 |
| Foundational | All tests; then T014, T015, T016, T018, T019, T020, T022 |
| US1 | All tests; then T036, T037, T038, T039 |
| US2 | All tests; then T056, T064 |
| US4 | T067, T068 |
| US3 | All tests; then T080, T081 |
| US5 | T093, T094 |
| US6 | All tests; then T103, T104 |
| US7 | T110, T111; then T113, T114 |
| Polish | T117, T118, T119 |

After US1, separate developers can take US2, US4 and US5. After US2 and US4, they can take US3 and US6.

### Example: User Story 1

```text
Tests:   T027 VersionPolicyTest, T028 CatalogResolverTest,
         T029 CatalogWarningsTest, T030 MaintenanceWindowTest
Then:    T036 VersionPolicy, T037 InstalledPlugins,
         T038 CatalogWarnings, T039 CatalogAction and WindowRun
```

---

## Implementation Strategy

1. **MVP**: Setup, Foundational and US1. Stop and run quickstart scenario 1. Administrators can already delegate installs.
2. **First release**: Add US2. The plan treats this as the minimum to ship. Get sign-off on spec decisions D1 to D11 before starting it, because D1 to D3 shape the request model.
3. **Later increments**: US4, US3, US5, US6, then US7. Each ends at a checkpoint that can be demonstrated alone.
4. **Before release**: Complete Polish. The catalog stays off by default throughout.

---

## Decisions made while generating tasks

Nobody was available to confirm these. They fill gaps in the design documents.

| Topic | Choice |
|---|---|
| Class for `/entries` | The plan names none, so tasks add `EntriesPage.java` beside `PluginCatalog.java` |
| Which reasons fail and which skip | *Failed*: `VERSION_NOT_AVAILABLE`, `CHECKSUM_MISMATCH`, `CHANGED_SINCE_APPROVAL`, `DOWNLOAD_FAILED`, `PLUGIN_FAILED_TO_START`, `INTERRUPTED`. *Cancelled*: `ENTRY_REMOVED`, `REPLACED`. All others are *Skipped* and tried again as R13 describes |
| Site edited while a request is pending | The request's fingerprint is refreshed and its approvals are superseded (T087), so approvals always match the live site |
| Configuration reload that replaces `entries` | Rollback holds and last-install data are carried over by plugin id (T116), because the contract says holds aren't reset by a reload |

**Open point for product**: the configuration-as-code contract says a present `entries` list replaces the saved one. Reapplying the file, for example at restart, would therefore remove entries created by first activation or approved requests. Tasks follow the contract as written; confirm this before T116.
