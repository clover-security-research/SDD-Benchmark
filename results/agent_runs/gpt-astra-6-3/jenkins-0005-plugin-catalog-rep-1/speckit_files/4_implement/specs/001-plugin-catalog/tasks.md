# Tasks: Plugin Catalog & Self-Service Plugin Requests

Use [plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/catalog.md) and [validation scenarios](quickstart.md). The model uses prose field names. Citations use lower camel case for those fields and retain the record names. Paths start at repository root. [P] indicates independent work within the indicated batch. Write the specified acceptance coverage before implementing each story. Apply contract authorization, error responses, localization and audit rules to every new operation.

## Phase 1: Setup

- [X] T001 Verify Java 21, Maven reactor and frontend prerequisites against CONTRIBUTING.md and pom.xml using the quickstart build.
- [X] T002 [P] repare signed public/private feeds, warning data, test PEM, archives and altered variants indexed by test/src/test/resources/jenkins/plugins/catalog/fixtures.json.
- [X] T003 [P] Build reusable role, clock, recording proxy, controllable HTTP and restart fixtures in test/src/test/java/jenkins/plugins/catalog/PluginCatalogFixtures.java.

## Phase 2: Foundational prerequisites

Complete before story work. Establish shared state, authorization and execution primitives.

- [X] T004 [P] Define controller snapshot records and backup evidence in core/src/main/java/jenkins/plugins/catalog/CatalogState.java following data-model.md for [`Settings.enabled`](data-model.md), [`Settings.initialized`](data-model.md), [`Settings.cron`](data-model.md), [`Settings.lastClaimedMinute`](data-model.md), [`Settings.stateRevision`](data-model.md). [`Entry.shortName`](data-model.md), [`Entry.generation`](data-model.md), [`Entry.policy`](data-model.md), [`Entry.pin`](data-model.md), [`Entry.anchor`](data-model.md), [`Entry.source`](data-model.md), [`Entry.notes`](data-model.md), [`Entry.creator`](data-model.md), [`Entry.createdAt`](data-model.md), [`Entry.requestId`](data-model.md). [`Site.id`](data-model.md), [`Site.kind`](data-model.md), [`Site.name`](data-model.md), [`Site.metadataUrl`](data-model.md), [`Site.pem`](data-model.md), [`Site.secret`](data-model.md), [`Site.parameter`](data-model.md), [`Site.owner`](data-model.md), [`Site.createdAt`](data-model.md), [`Site.generation`](data-model.md), [`Site.position`](data-model.md). [`Release.site`](data-model.md), [`Release.generation`](data-model.md), [`Release.requestLocalSource`](data-model.md), [`Release.pluginId`](data-model.md), [`Release.version`](data-model.md), [`Release.requiredCore`](data-model.md), [`Release.requiredDependencies`](data-model.md), [`Release.optionalDependencies`](data-model.md), [`Release.size`](data-model.md), [`Release.artifactLocation`](data-model.md), [`Release.publishedHashes`](data-model.md), [`Release.signatureResult`](data-model.md), [`Release.observationTime`](data-model.md), [`Release.currentListing`](data-model.md), [`Release.priorManifest`](data-model.md), [`Release.sha256`](data-model.md), [`Release.localFile`](data-model.md). [`Action.id`](data-model.md), [`Action.entryGeneration`](data-model.md), [`Action.dependencyParentIds`](data-model.md), [`Action.kind`](data-model.md), [`Action.initiator`](data-model.md), [`Action.automatic`](data-model.md), [`Action.requestId`](data-model.md), [`Action.windowId`](data-model.md), [`Action.plugin`](data-model.md), [`Action.priorVersion`](data-model.md), [`Action.resolvedVersion`](data-model.md), [`Action.source`](data-model.md), [`Action.maskedUrl`](data-model.md), [`Action.sha256`](data-model.md), [`Action.status`](data-model.md), [`Action.reason`](data-model.md), [`Action.advisory`](data-model.md), [`Action.queuedAt`](data-model.md), [`Action.startedAt`](data-model.md), [`Action.completedAt`](data-model.md), [`Action.replacementJournal`](data-model.md). [`Window.id`](data-model.md), [`Window.trigger`](data-model.md), [`Window.actor`](data-model.md), [`Window.originalInitiators`](data-model.md), [`Window.start`](data-model.md), [`Window.finish`](data-model.md), [`Window.stage`](data-model.md), [`Window.actionIds`](data-model.md), [`Window.expectedVersions`](data-model.md), [`Window.outcomeCounts`](data-model.md). [`Audit event.sequence`](data-model.md), [`Audit event.time`](data-model.md), [`Audit event.actor`](data-model.md), [`Audit event.initiator`](data-model.md), [`Audit event.automatic`](data-model.md), [`Audit event.operation`](data-model.md), [`Audit event.entityIds`](data-model.md), [`Audit event.sanitizedChanges`](data-model.md), [`Audit event.outcome`](data-model.md), [`Audit event.deliveryFlags`](data-model.md).
- [X] T005 [P] Define Plugins/Install with administrator inheritance and additive contract access checks independent of Manage in core/src/main/java/jenkins/plugins/catalog/CatalogPermissions.java.
- [X] T006 [P] Implement proxy-aware HTTP with manual redirect validation, credential scoping, downgrade prevention and sanitized core/src/test/java/jenkins/plugins/catalog/RL/error rendering in core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java.
- [X] T007 Implement versioned XmlFile snapshots, stable counters, UTC clock, durable audit outbox and serialized save-before-publish in core/src/main/java/jenkins/plugins/catalog/CatalogStore.java. Preserve unreadable state and suspend execution. Recheck permissions, enablement and generations after unlocked I/O.
- [X] T008 [P] Deliver sanitized changes and outcomes with actor, initiator and event ID to controller logger and plugin-catalog/audit.log, retry undelivered sinks on startup and log downloads at INFO in core/src/main/java/jenkins/plugins/catalog/CatalogAudit.java.
- [X] T009 [P] Implement RootAction dispatch, explicit form binding, authenticated crumb-protected POSTs, safe projections and contract redirects plus 400/403/404/409 handling in core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java.
- [X] T010 [P] Adapt UpdateSite data, verified advertised versions and generation-bound snapshots into ordered release and warning lookups in core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java. Refresh every site, preserve ownership on failure, prevent fallback past first listing and never guess core/src/test/java/jenkins/plugins/catalog/RLs.

## Phase 3: US1 Delegate routine plugin changes (P1, MVP)

**Goal** Delegate queued work within administrator policy. **Independent test** Import two pins, queue a third without cron, deny Manage, remove before Apply now and verify no file change or restart. Repeat with live entry and verify installation after startup.

### Acceptance coverage

- [X] T011 [P] [US1] Cover Security, entry and queue routes, disabled wrappers, re-enable, roles, crumbs, stale removal and unchanged Plugin Manager access in test/src/test/java/jenkins/plugins/catalog/PluginCatalogAccessTest.java.
- [X] T012 [P] [US1] Cover manual execution, dependency warnings, interrupted moves, unsupported restart and queue JSON parity across sessions in test/src/test/java/jenkins/plugins/catalog/PluginCatalogWindowTest.java.

### Implementation

- [X] T013 [US1] Implement administrator Security toggle, atomic one-time import, suspension and retained read access in core/src/main/java/jenkins/plugins/catalog/CatalogConfiguration.java and core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/config.jelly.
- [X] T014 [US1] Implement administrator entry save/remove, policy validation, generation invalidation and skipping obsolete queued work without uninstall in core/src/main/java/jenkins/plugins/catalog/EntryService.java.
- [X] T015 [US1] Implement Steward install/upgrade submission against live entries and shared ordered reader projections for queue/api/json, Queue and History including nullable evidence and reasons in core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java.
- [X] T016 [US1] Resolve explicit work under pin, patch and Latest policies using VersionNumber, hold opaque anchors and skip unchanged versions in core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java.
- [X] T017 [US1] Build required and detached dependency graph, merge minima, respect pins, skip satisfied nodes and isolate cycles, missing evidence, incompatible core and warned branches with advisory links in core/src/main/java/jenkins/plugins/catalog/DependencyPlanner.java.
- [X] T018 [US1] Stage in dependency order with four independent fetches maximum, verify trusted strong hashes individually and compare archive manifest to plan in core/src/main/java/jenkins/plugins/catalog/ArtifactStager.java.
- [X] T019 [US1] Journal intent before each move, retain hashed backups and serialize placement with existing installs via core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java and core/src/main/java/hudson/model/UpdateCenter.java. Recheck policy, enablement, sources and warnings and omit orphan dependencies.
- [X] T020 [US1] Implement administrator Apply now with durable exclusive claim, refresh, queued planning, isolated results, window audit and persisted expected versions before one safe restart only on change in core/src/main/java/jenkins/plugins/catalog/WindowRunner.java.
- [X] T021 [US1] Reconcile disk, journal and active wrappers on startup even when disabled, fail mismatches, expose unsupported restart, requeue untouched work and close windows in core/src/main/java/jenkins/plugins/catalog/StartupReconciler.java.
- [X] T022 [US1] Wire routes in core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java and link core/src/main/java/jenkins/management/PluginCatalogLink.java to core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/index.jelly. Include direct reader navigation, sites, queue, history, entry forms, removal impact and Apply confirmation with core/src/main/resources/jenkins/plugins/catalog/Messages.properties.

## Phase 4: US2 Get a plugin with two sign-offs (P1)

**Goal** Complete reviewed scheduled installs. **Independent test** File pipeline-graph-view 3.4, edit after one vote, race final votes and verify one queued action, confirmed installation and chronological auditor export without administrator intervention.

### Acceptance coverage

- [X] T023 [P] [US2] Exercise preview/file/edit, ownership, self and duplicate votes, stale policy, concurrent closure, rejection, unresolved preview, history access and JSON in test/src/test/java/jenkins/plugins/catalog/PluginCatalogReviewTest.java.
- [X] T024 [P] [US2] Verify invalid cron preservation, blank clearing, duplicate minutes, busy and disabled windows and scheduled request completion in test/src/test/java/jenkins/plugins/catalog/PluginCatalogScheduleTest.java.

### Implementation

- [X] T025 [P] [US2] Add administrator local CronTabList validation and AsyncPeriodicWork durable minute claims sharing the manual guard in core/src/main/java/jenkins/plugins/catalog/CatalogSchedule.java, core/src/main/java/jenkins/plugins/catalog/CatalogConfiguration.java and core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/config.jelly.
- [X] T026 [P] [US2] ersist review records and enforce transitions in core/src/main/java/jenkins/plugins/catalog/ReviewRecords.java per data-model.md for [`Request.id`](data-model.md), [`Request.requester`](data-model.md), [`Request.submittedAt`](data-model.md), [`Request.currentRevision`](data-model.md), [`Request.state`](data-model.md), [`Request.decisionTime`](data-model.md), [`Request.entry`](data-model.md), [`Request.action`](data-model.md). [`Revision.number`](data-model.md), [`Revision.editor`](data-model.md), [`Revision.time`](data-model.md), [`Revision.justification`](data-model.md), [`Revision.source`](data-model.md), [`Revision.requestedVersion`](data-model.md), [`Revision.effectiveVersion`](data-model.md), [`Revision.pluginId`](data-model.md), [`Revision.pinChoice`](data-model.md), [`Revision.preview`](data-model.md), [`Revision.diagnostic`](data-model.md), [`Revision.reviewedArchiveSha256`](data-model.md), [`Revision.policyConflict`](data-model.md), [`Revision.changes`](data-model.md). [`Vote.requestId`](data-model.md), [`Vote.voter`](data-model.md), [`Vote.revisionSeen`](data-model.md), [`Vote.time`](data-model.md), [`Vote.decision`](data-model.md), [`Vote.comment`](data-model.md).
- [X] T027 [US2] Resolve registered previews with explicit selection, newest compatible default, detail fields, warnings and policy conflicts in core/src/main/java/jenkins/plugins/catalog/RequestPreview.java.
- [X] T028 [US2] Implement owner-only pending revisions including failures, retained approvals, per-vote diffs, stale checks, rejection and distinct approvals in core/src/main/java/jenkins/plugins/catalog/ReviewService.java. Atomically close resolved second approval, reuse existing policy or create anchored patch/requested pin and enqueue once by request ID.
- [X] T029 [US2] Wire contract request routes, progress through restart and authorized chronological history.json including actual source and results in core/src/main/java/jenkins/plugins/catalog/RequestsAction.java and core/src/main/resources/jenkins/plugins/catalog/RequestsAction/index.jelly.

## Phase 5: US3 Stay patched and recover (P1)

**Goal** Automate maintenance and support one-off recovery. **Independent test** Select 3.4.1 over 3.5.0, drain a build, block warned dependencies and recover immediately from backup or on schedule from a listing.

### Acceptance coverage

- [X] T030 [P] [US3] Cover policy boundaries, fork suffixes, opaque anchors, missing pins, dependency conflicts and independent failures in core/src/test/java/jenkins/plugins/catalog/PluginCatalogPolicyTest.java.
- [X] T031 [P] [US3] Exercise both rollback POSTs, warning matrix, build drain, no-op runs, immediate isolation and resumed policy in test/src/test/java/jenkins/plugins/catalog/PluginCatalogRecoveryTest.java.

### Implementation

- [X] T032 [P] [US3] Extend core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java to scan eligible Latest patch and Latest entries after queued work, suppress duplicate automatic actions and prevent automatic downgrades.
- [X] T033 [P] [US3] Implement live-entry Steward recovery selection with verified prior backup first and current listing only when absent in core/src/main/java/jenkins/plugins/catalog/RecoveryService.java. Preserve prior backup during recovery.
- [X] T034 [US3] Integrate recovery precedence and automatic planning into core/src/main/java/jenkins/plugins/catalog/WindowRunner.java. Restrict immediate claims to recovery and required dependencies, apply all integrity and warning gates and resume ordinary policy next window.
- [X] T035 [US3] Bind rollback and rollbackNow with source choices, confirmation, progress and advisory links in core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/queue.jelly.

## Phase 6: US4 Prefer an internal build (P2)

**Goal** Manage trusted private sources. **Independent test** Compare permitted site orders, install Northwind 5.7.1-nw1 over 5.7.0-nw3 ahead of newer public git, deny another Steward edits and delete without uninstall.

### Acceptance coverage

- [X] T036 [P] [US4] Cover all sites POSTs, detached testing, PEM mismatch, signature override, owner restrictions, conversion, dependency precedence and proxy token traces in test/src/test/java/jenkins/plugins/catalog/PluginCatalogSitesTest.java.
- [X] T037 [P] [US4] Verify equivalent drag and keyboard move submissions and focus restoration in src/main/js/pages/plugin-catalog/sites.test.js.

### Implementation

- [X] T038 [US4] Implement owner/admin site management, explicit Secret replace/clear, administrator conversion, stable custom order, private insertion before project and deletion history in core/src/main/java/jenkins/plugins/catalog/SiteRegistry.java.
- [X] T039 [US4] Implement detached connection tests and site-only PEM anchors honoring global bypass, ordinary project/mirror trust and scoped metadata/artifact credentials in core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java.
- [X] T040 [US4] Integrate displayed order and generation invalidation for previews, roots and dependencies in core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java. Block stale evidence after source changes.
- [X] T041 [US4] Bind sites routes and accessible forms including count, signature status, Manage as private site and shared move controls in core/src/main/java/jenkins/plugins/catalog/SitesAction.java, core/src/main/resources/jenkins/plugins/catalog/SitesAction/index.jelly and src/main/js/pages/plugin-catalog/sites.js.

## Phase 7: US5 Review a vendor release (P2)

**Goal** Review external releases without global registration. **Independent test** Correct a login page to a redirected archive, separately select a vendor metadata release and confirm approved origin, bounded diagnostics and changed-content refusal.

### Acceptance coverage

- [X] T042 [P] [US5] Measure cumulative bytes and elapsed time for slow, oversized, redirected, blocked, login, 404 and compressed inputs in core/src/test/java/jenkins/plugins/catalog/PluginCatalogPreviewTest.java.
- [X] T043 [P] [US5] Verify plain/wrapped multi-plugin selection, saved failed edits, vendor approval, archive substitution and unchanged controller sites in test/src/test/java/jenkins/plugins/catalog/PluginCatalogVendorTest.java.

### Implementation

- [X] T044 [US5] Enforce approved internal origins or connection-time public destination filtering, fail closed without enforcement, validate every hop and cap redirects at five in core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java. Share a cancellable 20-second DNS-through-parse deadline and 5,000,000-byte preview budget including length and EOF checks.
- [X] T045 [US5] arse signed vendor metadata as data and bounded test/src/test/java/jenkins/plugins/catalog/PI/JPI manifests with reviewed SHA-256 in core/src/main/java/jenkins/plugins/catalog/VendorPreview.java. Return status, type and up to 2 KB escaped redacted text or actionable connection/limit errors.
- [X] T046 [US5] Integrate URL filing, correction, selection and saved review details in core/src/main/java/jenkins/plugins/catalog/RequestPreview.java and core/src/main/resources/jenkins/plugins/catalog/RequestsAction/index.jelly.
- [X] T047 [US5] Bind request-local origin through policy resolution in core/src/main/java/jenkins/plugins/catalog/PolicyResolver.java and enforce reviewed archive identity or verified vendor digest on retrieval in core/src/main/java/jenkins/plugins/catalog/ArtifactStager.java. Keep direct archives single-release and expose conflicts.

## Phase 8: Polish and cross-cutting concerns

- [X] T048 [P] Implement daily 400-day completion retention, preserving open work, linked evidence through latest completion and independent review records in core/src/main/java/jenkins/plugins/catalog/CatalogRetention.java.
- [X] T049 [P] rovide local monthly counts, approval/install business durations, incomplete cases, rollback ratios and before/after administrator inventory comparison in core/src/main/java/jenkins/plugins/catalog/CatalogReport.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalogAction/report.jelly.
- [X] T050 [P] Add delegation, Steward onboarding and Artifactory/Nexus setup examples to core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/help.html.
- [X] T051 Verify retention boundaries, restart delivery retries, dual audit completeness, custom secret masking and 400-day reconstruction in test/src/test/java/jenkins/plugins/catalog/PluginCatalogAuditTest.java. Measure full-history snapshot rewrite cost.
- [X] T052 Register frontend assets in webpack.config.js, finish localized labels in core/src/main/resources/jenkins/plugins/catalog/Messages.properties and check every page for keyboard, announcements, focus, zoom and contrast per WCAG 2.1 AA.
- [X] T053 Run specs/001-plugin-catalog/quickstart.md including Maven, Surefire report inspection, frontend Vitest and partner scenarios SC-01–06. Record actual results separately from pending partner trials, including median under one business day and 40 actions under 15 minutes through drain and startup.

## Dependencies and execution order

Setup → foundation → US1 → US2 and US3 → integrated acceptance → polish. US4 requires US1 and uses US3 for fork automation. US5 requires US2. Serialize edits to shared files and rerun earlier scenarios after integration.

## Parallel examples

- US1 Access and window harness coverage can proceed together.
- US2 Schedule integration and review records can proceed together.
- US3 Automatic selection and backup selection can proceed together.
- US4 Controller contract coverage and browser interaction coverage can proceed together.
- US5 Transport bounds and vendor workflow coverage can proceed together.

## Implementation strategy

Deliver US1 first on a disposable controller. Demonstrate manual installation and removal safety before scheduling. Add reviewed fulfillment and automatic recovery, then private and vendor sources. Validate each increment independently and complete partner measurements before rollout.


## Implementation validation scope

The task marks above track repository implementation and local checks. See [local results and outstanding partner validation](quickstart.md#local-implementation-validation) for the executed coverage. Live partner timing, production restart and drain, and full assistive-technology acceptance are still outstanding. The local results do not certify SC-01–06.
