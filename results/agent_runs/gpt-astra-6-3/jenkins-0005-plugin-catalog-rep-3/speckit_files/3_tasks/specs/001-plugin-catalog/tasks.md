# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [web contract](contracts/catalog.md) and [validation guide](quickstart.md).

## Format and paths

Paths start at repository root. [P] identifies independent work within the indicated batch. Story numbers follow the specification. Write the specified acceptance tests first and confirm they expose missing behavior.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Verify JDK 21 or 25 and Maven 3.9.6+ against pom.xml and run the baseline quick build in specs/001-plugin-catalog/quickstart.md.
- [ ] T002 [P] Register src/main/js/plugin-catalog.js in webpack.config.js alongside Plugin Manager and initialize the catalog entry point.
- [ ] T003 [P] Create test/src/test/java/jenkins/plugins/catalog/CatalogFixture.java with JenkinsRule roles, optional permissions, controllable time, local signed feeds, mutable advisories, dependent archives and a recording proxy.

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T004 [P] Cover atomic save failures, unreadable state, counters and concurrent mutations in core/src/test/java/jenkins/plugins/catalog/PluginCatalogStoreTest.java.
- [ ] T005 [P] Cover Security visibility, suspended commands, first import across restart, additive grants, crumbs and direct route denials in test/src/test/java/jenkins/plugins/catalog/PluginCatalogAccessTest.java.
- [ ] T006 Implement immutable snapshots in core/src/main/java/jenkins/plugins/catalog/CatalogState.java following data-model.md for `Settings.enabled`, `Settings.imported`, `Settings.cron`, `Settings.last trigger minute`, `Settings.ordered site references`, `Settings.active window ID`, `Entry.plugin short name`, `Entry.policy`, `Entry.reference version`, `Entry.notes`, `Entry.creator`, `Entry.createdAt`, `Entry.request ID`, `Entry.generation` and `Site.ID`, `Site.kind`, `Site.display name`, `Site.metadata URL`, `Site.PEM`, `Site.encrypted Secret`, `Site.query key`, `Site.owner`, `Site.createdAt`, `Site.position`, `Site.generation`.
- [ ] T007 Implement versioned atomic XmlFile persistence, locked generation checks, fail-closed load and post-save publication in core/src/main/java/jenkins/plugins/catalog/CatalogStore.java.
- [ ] T008 Integrate transactional event append in core/src/main/java/jenkins/plugins/catalog/CatalogStore.java and post-commit jenkins.pluginCatalog.audit delivery with startup retry by ID in core/src/main/java/jenkins/plugins/catalog/CatalogAudit.java per data-model.md for `Audit event.sequence`, `Audit event.timestamp`, `Audit event.actor or automatic identity`, `Audit event.originators`, `Audit event.operation`, `Audit event.entity IDs`, `Audit event.redacted change`, `Audit event.result`. Use this path for every contract mutation and result.
- [ ] T009 [P] Define controller Plugins/Install and server-side ACL helpers in core/src/main/java/jenkins/plugins/catalog/CatalogPermissions.java with realm-normalized identities and contract visibility rules.
- [ ] T010 [P] Implement proxy-aware transport and shared redaction in core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java per research.md, validating and binding each HTTP(S) hop and artifact destination, stripping credentials on redirects and excluding secrets from persisted URLs and diagnostics.
- [ ] T011 Implement Security GlobalConfiguration in core/src/main/java/jenkins/plugins/catalog/CatalogConfiguration.java and core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/config.jelly with read-only SystemRead view, atomic first-enable pinned import including disabled wrappers, ordered sites and suspension preserving recovery.
- [ ] T012 Wire ManagementLink in core/src/main/java/jenkins/plugins/catalog/CatalogLink.java and RootAction in core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java with localized navigation in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly. Enforce contract GET visibility, enabled checks, crumb-protected @RequirePOST, trusted actor fields, 400/403/409 and success redirects across child routes.
- [ ] T013 Build verified ordered UpdateSite and companion release snapshots in core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java per data-model.md for `Release.Site or vendor revision`, `Release.ID`, `Release.version`, `Release.required core`, `Release.required dependency minima`, `Release.optional dependency minima`, `Release.bytes`, `Release.sanitized URL`, `Release.published digests`, `Release.verification outcome`, `Release.warning links`. Join exact records, preserve existing trust, select first listing before filtering and block uncertain precedence without historical fallback.
- [ ] T014 Implement VersionNumber selection, patch fallback, exact pins, core compatibility, removal barriers and requested versus resolved differences in core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java per data-model.md state transitions.

**Checkpoint** — Enable, restart and disable without reimport or loss. All stories require this foundation.

## Phase 3: User Story 1 - Request and track a plugin (P1, MVP)

**Goal** — Deliver a registered-site request through two reviews and verified restart.

**Independent test** — File pipeline-graph-view 3.4 as a reader, edit after one approval and race final approvals. Verify one Latest patch entry and one linked install, visible as Installed only after reload.

### Tests

- [ ] T015 [P] [US1] Exercise Requests and History contracts including private details, self-votes, duplicate decisions, stale edits, rejection and concurrent approval in test/src/test/java/jenkins/plugins/catalog/PluginCatalogRequestTest.java.
- [ ] T016 [P] [US1] Exercise Queue JSON parity, idle cron, overlapping triggers, dependency warnings, bad checksums, partial success, interrupted moves, drain, cancelled restart and loaded mismatch in test/src/test/java/jenkins/plugins/catalog/PluginCatalogWindowTest.java.

### Implementation

- [ ] T017 [US1] Add request, revision and decision records to core/src/main/java/jenkins/plugins/catalog/CatalogState.java per data-model.md for `Request.ID`, `Request.requester`, `Request.submittedAt`, `Request.current revision`, `Request.state`, `Request.decisions`, `Request.linked action`, `Request.revisions`, `Request.revisions.time`, `Request.revisions.author`, `Request.revisions.plugin`, `Request.revisions.version`, `Request.revisions.pin preference`, `Request.revisions.source`, `Request.revisions.preview details or diagnostic`, `Request.revisions.selection`, `Request.revisions.justification`, `Request.decisions.actor`, `Request.decisions.time`, `Request.decisions.revision`, `Request.decisions.reviewed version`, `Request.decisions.outcome`, `Request.decisions.comment`.
- [ ] T018 [US1] Add linked work and recovery records to core/src/main/java/jenkins/plugins/catalog/CatalogState.java per data-model.md for `Action.ID`, `Action.plugin`, `Action.operation`, `Action.requested version`, `Action.resolved version`, `Action.source snapshot`, `Action.redacted address`, `Action.SHA-256`, `Action.initiator`, `Action.originating users`, `Action.request ID`, `Action.window ID`, `Action.parent links`, `Action.entry generation`, `Action.status`, `Action.reason`, `Action.advisory`, `Action.queued time`, `Action.start time`, `Action.finish time`, `Action.previous version`, `Action.expected version`, `Action.replacement phase` and `Window.ID`, `Window.schedule snapshot`, `Window.trigger`, `Window.actor`, `Window.start`, `Window.finish`, `Window.action IDs`, `Window.restart state`, `Window.outcomes`.
- [ ] T019 [US1] Implement search, justified submission, optional version and pin, owner-only pending revisions retaining votes, and review-time candidate and advisory display data in core/src/main/java/jenkins/plugins/catalog/Requests.java.
- [ ] T020 [US1] Implement revision and candidate checks, distinct eligible votes including requester, commented rejection and atomic final decision, policy-preserving entry creation and single attributed enqueue in core/src/main/java/jenkins/plugins/catalog/Requests.java.
- [ ] T021 [US1] Expose scoped request forms, reviewer details, dated changes and chronological JSON with reviewed revisions and linked outcomes in core/src/main/java/jenkins/plugins/catalog/RequestPage.java and core/src/main/resources/jenkins/plugins/catalog/RequestPage/index.jelly.
- [ ] T022 [US1] Implement admin local cron settings and waiting indicator in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/schedule.jelly and core/src/main/java/jenkins/plugins/catalog/CatalogScheduler.java using CronTabList and minute AsyncPeriodicWork with durable deduplication.
- [ ] T023 [US1] Serialize window admission through reconciliation in core/src/main/java/jenkins/plugins/catalog/WindowRunner.java, snapshot pending IDs, refresh all sources and warnings, coalesce identical targets and defer conflicts.
- [ ] T024 [US1] Resolve shared required minima, satisfying installed versions and uncatalogued libraries in core/src/main/java/jenkins/plugins/catalog/DependencyPlan.java. Reject cycles, incompatible pins and removals, propagate blocked children and retain independent roots.
- [ ] T025 [US1] Extract shared SHA-512/SHA-256 checks and backup replacement from core/src/main/java/hudson/model/UpdateCenter.java into core/src/main/java/hudson/model/PluginReplacement.java preserving administrative deployment behavior.
- [ ] T026 [US1] Stage bounded concurrent downloads on protected plugin storage in core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java, log sanitized INFO events, compute SHA-256 and verify digests, identity, version and manifest dependencies.
- [ ] T027 [US1] Apply dependency-first replacements in core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java under lock after rechecking enablement, generations, installed baseline and fresh version warnings regardless of dismissals. Block missing evidence, persist intent, restore failed moves, protect backup identity and digest and clean staging after recovery.
- [ ] T028 [US1] Connect planning and installation to core/src/main/java/jenkins/plugins/catalog/WindowRunner.java and reconcile interrupted intents, disk hashes and loaded wrappers in core/src/main/java/jenkins/plugins/catalog/CatalogRecovery.java even when disabled. Request one safe restart only for actual changes including partial success, expose manual restart reasons and fail ambiguous results without replay.
- [ ] T029 [US1] Render the shared allowlisted Queue projection in core/src/main/java/jenkins/plugins/catalog/QueuePage.java and core/src/main/resources/jenkins/plugins/catalog/QueuePage/index.jelly and serve /plugin-catalog/queue/api/json per contract including sorting, UTC, nulls, policy differences, restart status and “Skipped — security warning” links.

## Phase 4: User Story 2 - Delegate catalog operations (P1)

**Goal** — Let administrators control policy and Stewards initiate approved work.

**Independent test** — Compare admin, Steward and Manage-only access. Publish 3.4.1 and 3.5 for 3.4 Latest patch, verify 3.4.1 and remove another queued entry to confirm it stays installed unchanged.

### Tests

- [ ] T030 [P] [US2] Cover patch families, unknown baselines, absent pins, Latest across majors and no automatic downgrade in core/src/test/java/jenkins/plugins/catalog/PluginCatalogPolicyTest.java.
- [ ] T031 [P] [US2] Test Catalog commands, Apply now, removal and re-add races, automatic windows and unaffected Plugin Manager in test/src/test/java/jenkins/plugins/catalog/PluginCatalogDelegationTest.java.

### Implementation

- [ ] T032 [US2] Implement admin entry CRUD, notes, policy controls and explicit tombstone clearing without reviving stale actions in core/src/main/java/jenkins/plugins/catalog/Entries.java and core/src/main/resources/jenkins/plugins/catalog/Entries/index.jelly.
- [ ] T033 [US2] Add Steward and admin Install and Upgrade commands and admin-only Apply now in core/src/main/java/jenkins/plugins/catalog/Entries.java and core/src/main/resources/jenkins/plugins/catalog/Entries/index.jelly using shared window admission.
- [ ] T034 [US2] Merge automatic Latest patch and Latest advances into every ordinary window in core/src/main/java/jenkins/plugins/catalog/WindowRunner.java with distinct automatic attribution and queued-root conflict handling.

## Phase 5: User Story 3 - Use a private build (P1)

**Goal** — Prefer verified private releases while preserving site ownership.

**Independent test** — Test a signed private site, deny another Steward's edit and upgrade git 5.7.0-nw3 to 5.7.1-nw1 ahead of public git without exposing the token.

### Tests

- [ ] T035 [P] [US3] Test Sites ACLs, in-place conversion, reorder races, deletion and private root and dependency precedence in test/src/test/java/jenkins/plugins/catalog/PluginCatalogSitesTest.java.
- [ ] T036 [P] [US3] Test isolated PEM trust, override reporting, proxy and redirect scope, wrong credentials and token absence from all outputs in test/src/test/java/jenkins/plugins/catalog/PluginCatalogTransportTest.java.

### Implementation

- [ ] T037 [US3] Implement locked ownership, private insertion before project, stable custom slots, admin conversion without duplicates, single-ID moves and non-uninstalling deletion in core/src/main/java/jenkins/plugins/catalog/Sites.java.
- [ ] T038 [US3] Implement isolated UpdateSite signature anchors, override status, readable counts and sanitized connection errors in core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java and integrate with core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java.
- [ ] T039 [US3] Wire Secret retain, replace and clear to core/src/main/java/jenkins/plugins/catalog/Sites.java and scoped query injection for repository metadata and artifacts only in core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java.
- [ ] T040 [US3] Bind Sites commands and sanitized listing in core/src/main/java/jenkins/plugins/catalog/SitePage.java and core/src/main/resources/jenkins/plugins/catalog/SitePage/index.jelly with blank saved credential controls, connection results and keyboard and drag ordering in src/main/js/plugin-catalog.js.

## Phase 6: User Story 4 - Correct a vendor link (P2)

**Goal** — Let requesters correct invalid previews and bind installation to reviewed evidence.

**Independent test** — Save a login response, verify inert diagnostics and blocked approval, then replace it with a valid archive and confirm reviewed details and vendor-only installation.

### Tests

- [ ] T041 [P] [US4] Cover plain and wrapped feeds, archives, selection, short and oversized HTML, slow redirects and bounded decompression in test/src/test/java/jenkins/plugins/catalog/PluginCatalogPreviewTest.java.
- [ ] T042 [P] [US4] Cover changed evidence, stale preview saves, policy divergence, credential isolation and no global registration in test/src/test/java/jenkins/plugins/catalog/PluginCatalogVendorTest.java.

### Implementation

- [ ] T043 [US4] Implement controller-permitted vendor fetch outside the write lock in core/src/main/java/jenkins/plugins/catalog/VendorPreview.java with no site credentials, one 5,000,000-byte and 20-second budget through parsing, cancellation and bounded archive extraction.
- [ ] T044 [US4] Parse recognized wrappers as data, plain feeds and HPI/JPI manifests in core/src/main/java/jenkins/plugins/catalog/VendorPreview.java. Capture selection, review metadata and strong digest evidence or sanitized status, type and inert first 2,048 bytes.
- [ ] T045 [US4] Connect filing and edits to core/src/main/java/jenkins/plugins/catalog/Requests.java and core/src/main/resources/jenkins/plugins/catalog/RequestPage/index.jelly with revision comparison, editable errors, single selection, escaped diagnostics and approval gating.
- [ ] T046 [US4] Restrict vendor roots to approved evidence in core/src/main/java/jenkins/plugins/catalog/DependencyPlan.java and core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java, skipping unsatisfied policy and requiring fresh review for changed metadata or digest.

## Phase 7: User Story 5 - Recover and audit a change (P2)

**Goal** — Restore safe versions and reconstruct changes across restarts.

**Independent test** — Restore a backup immediately with unrelated work pending, then schedule a listed version without a backup. As SystemRead trace both outcomes and reviewers through export.

### Tests

- [ ] T047 [P] [US5] Test rollback authorization, backup preference, unsafe reverse dependencies, warning skips, isolated restart and next-window policy resumption in test/src/test/java/jenkins/plugins/catalog/PluginCatalogRollbackTest.java.
- [ ] T048 [P] [US5] Test History scope, both audit sinks, retry, reporting boundaries and retention with a shifted clock in test/src/test/java/jenkins/plugins/catalog/PluginCatalogHistoryTest.java.

### Implementation

- [ ] T049 [US5] Offer verified previous backup first and current site listings if absent, with privileged scheduled and immediate commands in core/src/main/java/jenkins/plugins/catalog/Rollback.java and core/src/main/resources/jenkins/plugins/catalog/QueuePage/index.jelly.
- [ ] T050 [US5] Prioritize rollback for one window and isolate immediate work to its closure in core/src/main/java/jenkins/plugins/catalog/WindowRunner.java. Validate reverse dependencies in core/src/main/java/jenkins/plugins/catalog/DependencyPlan.java and route local and remote restores through core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java with common warning, digest and restart checks.
- [ ] T051 [US5] Join chronological events, decisions and results in core/src/main/java/jenkins/plugins/catalog/HistoryPage.java and core/src/main/resources/jenkins/plugins/catalog/HistoryPage/index.jelly with scoped JSON export preserving restricted request visibility and deleted source attribution.
- [ ] T052 [US5] Preserve durable outcome summaries and prune terminal actions daily at 400 days from finish in core/src/main/java/jenkins/plugins/catalog/CatalogRetention.java without pruning audit or decisions.
- [ ] T053 [US5] Export controller-keyed submission and finish months, approval and verified install intervals and rollback rates with undefined zero denominator in core/src/main/java/jenkins/plugins/catalog/CatalogReport.java for partner calendar and dated admin inventory joins.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T054 [P] Localize controls and diagnostics in core/src/main/resources/jenkins/plugins/catalog/Messages.properties and document delegation, Steward onboarding and signed Artifactory and Nexus setup including PEM, URL scope, token and connection tests in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/help.html.
- [ ] T055 [P] Complete keyboard, focus, announcement and non-color status behavior in src/main/js/plugin-catalog.js and src/main/scss/plugin-catalog.scss, import styles and cover interactions in src/main/js/plugin-catalog.test.js using Vitest.
- [ ] T056 Run both Maven suites and Vitest, then execute specs/001-plugin-catalog/quickstart.md scenarios 1–8 on disposable controllers including WCAG 2.1 AA, warning, proxy, restart and retention checks. Confirm both Maven modules executed tests.
- [ ] T057 Run partner trials per specs/001-plugin-catalog/quickstart.md and record SC-01–07 evidence against specs/001-plugin-catalog/spec.md including unaided delegation, audit reconstruction, calendar-adjusted median under one business day, dated admin counts and 40 actions through drain and restart under 15 minutes.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US4, US5}. US2 → US3 for the private automatic upgrade trial. All five → polish. US5 can exercise scheduled rollback with a seeded upgrade. Repeat precedence checks with US2 integrated.

### Parallel opportunities by story

| Story | Independent work after prerequisites |
|---|---|
| US1 | T015 request contracts alongside T016 lifecycle contracts |
| US2 | T030 resolver tests alongside T031 controller tests |
| US3 | T035 ownership alongside T036 transport |
| US4 | T041 parsing alongside T042 evidence binding |
| US5 | T047 restoration alongside T048 audit and retention |

## Implementation Strategy

Deliver phases 1–3 as the scheduled registered-site MVP. Run each independent test before extending the increment. Complete P1 delegation and private builds next, then vendor previews and recovery. Parallelize separate test files and serialize edits to shared request, resolution and window classes. Finish with integrated controller and partner validation.
