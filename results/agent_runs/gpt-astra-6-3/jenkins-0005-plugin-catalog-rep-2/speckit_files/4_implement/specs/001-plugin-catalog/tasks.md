# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/catalog.md) and [validation guide](quickstart.md).

## Format and path conventions

IDs indicate execution order. [P] marks independent work within the batches below. Paths are repository-relative. Model citations use the field wording in each record row, with Revision and Decision nested in Request. Use localized Jelly and Messages.properties for every user-visible change. Write the acceptance checks before implementing each story and confirm they expose missing behavior.

## Phase 1: Setup

- [X] T001 Verify JDK 21 and Maven 3.9.6+ and build the existing reactor from `pom.xml` using the skip-tests command in specs/001-plugin-catalog/quickstart.md.
- [X] T002 [P] Create reusable JenkinsRule roles, optional permissions, installed fixtures and controllable time in test/src/test/java/jenkins/plugins/catalog/PluginCatalogFixture.java per quickstart.md.
- [X] T003 [P] Prepare isolated overlapping signed feeds, warning responses, archives and recording proxy in test/src/test/java/jenkins/plugins/catalog/PluginCatalogHttpFixture.java.

## Phase 2: Foundational (blocking prerequisites)

- [X] T004 [P] Define internal immutable snapshot types in core/src/main/java/jenkins/plugins/catalog/CatalogState.java with schema and counters per data-model.md Controller.enabled, Controller.imported flag, Controller.controller-local cron, Controller.last fired minute, Controller.ordered unique site IDs, Controller.active run, Controller.restart intent, Entry.manifest short name, Entry.generation, Entry.policy, Entry.exact pin, Entry.major.minor baseline, Entry.notes, Entry.contributor, Entry.added time, Entry.request and Entry.approved vendor descriptor.
- [X] T005 [P] Register Jenkins-scoped Plugins/Install implied by Administer in core/src/main/java/jenkins/plugins/catalog/CatalogPermissions.java and implement canonical actor lookup, Read, SystemRead, owner and delegated guards independent of Manage.
- [X] T006 [P] Implement proxy-aware per-hop HTTP transport in core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java per research.md, enforcing destination and resolved-address restrictions, Secret origin/path isolation, redirect stripping and shared URL redaction.
- [X] T007 Implement atomic XmlFile load, single-writer transitions and publish-after-save for JENKINS_HOME/plugin-catalog/state.xml in core/src/main/java/jenkins/plugins/catalog/CatalogStore.java. Persist only values and commit pending events with each change per data-model.md Event.Sequence, Event.UTC time, Event.actor, Event.originating user, Event.entity IDs, Event.event type, Event.sanitized change and Event.result.
- [X] T008 [P] Drain events in order with retry by ID to the catalog logger and JENKINS_HOME/plugin-catalog/audit.log in core/src/main/java/jenkins/plugins/catalog/CatalogAudit.java. Cover FR-022 mutations and outcomes and provide sanitized INFO download logging.
- [X] T009 [P] Register /plugin-catalog RootAction in core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java with disabled navigation gating, nested object authorization, crumb-protected POST mutations and contract 400/403/405/409 handling without partial writes.
- [X] T010 Implement admin Security toggle in core/src/main/java/jenkins/plugins/catalog/CatalogConfiguration.java and core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/config.jelly. Atomically import installed pins and UpdateCenter order once, audit toggles, pause scheduling and queued work on disable and preserve decisions on re-enable.

**Checkpoint** Enablement and file commits share the writer lock. Complete all foundation tasks before story work.

## Phase 3: User Story 1 - Get a plugin without an administrator (P1, MVP)

**Goal** Deliver a scheduled registered-site request from filing through usable installation.

**Independent test** On an enabled scheduled controller, Ola files pipeline-graph-view 3.4. Duplicate approval counts once. Edit the reason, approve with a second account and verify one patch entry, one action, a loaded viewer and an auditor-readable export after restart.

### Tests

- [X] T011 [P] [US1] Cover request routes, privacy, export, self-vote, retained revision votes, concurrent final approvals, stale edits and commented rejection in test/src/test/java/jenkins/plugins/catalog/PluginCatalogRequestTest.java.
- [X] T012 [P] [US1] Cover Queue HTML/JSON parity, clocks, audit replay, interruption, build wait and loaded versions with restart harness in test/src/test/java/jenkins/plugins/catalog/PluginCatalogWindowTest.java.
- [X] T013 [P] [US1] Exercise version lines, pins, conflicting targets, dependency cycles, unavailable sources, core incompatibility, checksum failures and warning isolation in core/src/test/java/jenkins/plugins/catalog/PluginCatalogResolutionTest.java.

### Implementation

- [X] T014 [P] [US1] Implement verified legacy/project refresh and plain or recognized wrapped descriptor parsing including versions arrays in core/src/main/java/jenkins/plugins/catalog/CatalogSources.java per contracts/catalog.md and data-model.md Release.Plugin ID, Release.version, Release.origin ID, Release.generation, Release.protected vendor URL, Release.artifact URL, Release.size, Release.required core, Release.dependency IDs, Release.minimum versions, Release.optional flags, Release.published hashes, Release.reviewed digest and Release.advisory links. Validate IDs before path use.
- [X] T015 [P] [US1] Implement durable queue and window records in core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java per data-model.md Action.Stable ID, Action.entry generation, Action.request, Action.parent links, Action.run ID, Action.requested target, Action.resolved release, Action.initiator, Action.execution actor, Action.operation, Action.status, Action.detail, Action.timestamps, Action.digest, Run.ID, Run.trigger, Run.actor, Run.scheduled/start/finish times, Run.action IDs, Run.refresh results, Run.restart requested and ready times, Run.build wait and Run.summary. Apply contracts/catalog.md actions schema and persist all transitions including preflight outcomes.
- [X] T016 [P] [US1] Implement revision and decision history in core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java per data-model.md Request.Sequential ID, Request.requester, Request.filed time, Request.pending/approved/rejected, Request.revisions, Request.decisions, Request.closed time, Request.action ID, Revision.number, Revision.actor, Revision.time, Revision.reason, Revision.single selection, Revision.requested version, Revision.pin choice, Revision.source, Revision.preview snapshot, Decision.canonical voter ID, Decision.revision seen, Decision.vote, Decision.comment and Decision.time.
- [X] T017 [US1] Implement ID-first site resolution and generation-scoped verified history in core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java. Block uncertain higher-priority ownership, apply literal pins, compatible VersionNumber latest and patch lines with suffixes and hold unparseable lines for admin review.
- [X] T018 [US1] Implement submit, own pending edits, approve and reject in core/src/main/java/jenkins/plugins/catalog/CatalogRequests.java. Resolve one selection outside lock, compare revision and source generation, retain votes, enforce distinct canonical voters and atomic closure per data-model.md transitions. Preserve existing policy, record conflicts and commit one request-keyed action with new patch or explicit pin when needed.
- [X] T019 [US1] Expose authorized list, detail and redacted JSON export in core/src/main/java/jenkins/plugins/catalog/CatalogRequests.java and core/src/main/resources/jenkins/plugins/catalog/CatalogRequests/index.jelly and core/src/main/resources/jenkins/plugins/catalog/CatalogRequest/index.jelly. Include effective source, compatibility, size, dependencies, warnings, history, comments, revisions seen and linked outcomes.
- [X] T020 [US1] Implement admin schedule POST and form in core/src/main/java/jenkins/plugins/catalog/CatalogSchedule.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly with CronTabList and AsyncPeriodicWork. Deduplicate controller-minute triggers, leave unscheduled work waiting and serialize run starts.
- [X] T021 [US1] Snapshot queued IDs, refresh all sites and warnings, scan missing and outdated floating entries without automatic downgrade and merge explicit targets in core/src/main/java/jenkins/plugins/catalog/CatalogWindow.java. Report conflicts and share recursive dependency actions by ID, merging minima and checking policies, cycles and branch failures.
- [X] T022 [US1] Stage independent downloads with bounded concurrency in core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java. Verify manifest identity, core, dependency graph, reviewed digest and published SHA-512/SHA-256 via core/src/main/java/hudson/model/CatalogUpdateCenterBridge.java. Compute SHA-256 and log each download.
- [X] T023 [US1] Commit dependency-first via staged Plugin Manager operations without dynamic loading in core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java. Persist intent, recheck enablement, entry and source generations and current warning coverage under commit guard. Fail closed on missing coverage, propagate “Skipped — security warning” and advisory to affected parents and continue unrelated work.
- [X] T024 [US1] Implement one safe restart after changes, build wait timing and startup reconciliation in core/src/main/java/jenkins/plugins/catalog/CatalogRecovery.java. Compare disk identity and digest before retry, flag ambiguity, avoid duplicate restart and surface load failures.
- [X] T025 [US1] Share ordered sanitized projections across /plugin-catalog/queue/api/json, core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly and core/src/main/resources/jenkins/plugins/catalog/CatalogHistory/index.jelly in core/src/main/java/jenkins/plugins/catalog/CatalogViews.java. Implement contract placeholders, advisory links, run summaries and daily 400-day expiry from completion while preserving decisions and audit.

## Phase 4: User Story 2 - Delegate changes within a curated list (P1)

**Goal** Bound Steward operations to listed entries.

**Independent test** Compare imported pins and order on a populated controller. Manage alone cannot queue. Steward work waits without cron until admin Apply now. Removing a queued entry leaves the installed copy usable.

### Tests

- [X] T026 [P] [US2] Exercise Security toggle, import, nested routes, role matrix, methods, crumbs and unchanged administrator Plugin Manager access in test/src/test/java/jenkins/plugins/catalog/PluginCatalogAccessTest.java.
- [X] T027 [P] [US2] Exercise unscheduled work, disable/restart/re-enable, removal during staging and re-add cancellation in test/src/test/java/jenkins/plugins/catalog/PluginCatalogDelegationTest.java.

### Implementation

- [X] T028 [US2] Add admin entry create/edit/remove handlers in core/src/main/java/jenkins/plugins/catalog/CatalogEntries.java with policy validation, notes, audit and generation cancellation serialized against replacement. Never uninstall on removal.
- [X] T029 [US2] Add listed-only Steward install/upgrade POSTs returning action links and admin Apply now through the serialized worker in core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java. Keep upload, uninstall and controller configuration outside delegation.
- [X] T030 [US2] Render readable policies, effective sources and role-appropriate entry and window controls in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly using Plugin Manager conventions.

## Phase 5: User Story 3 - Use an internal build (P1)

**Goal** Resolve private releases and dependencies with isolated trust.

**Independent test** Compare correct and mismatched PEM, deny another Steward’s moves and install private git 5.7.1-nw1 over 5.7.0-nw3 despite newer public git. Break preferred refresh and verify no substitution.

### Tests

- [X] T031 [P] [US3] Cover site route ownership, conversion, drag and keyboard order, deletion and saved token lifecycle in test/src/test/java/jenkins/plugins/catalog/PluginCatalogSitesTest.java.
- [X] T032 [P] [US3] Exercise overlapping signed feeds, override, mirror trust, proxy redirects, token confinement and dependency provenance in test/src/test/java/jenkins/plugins/catalog/PluginCatalogTrustTest.java.

### Implementation

- [X] T033 [US3] Implement private registration, owner/admin mutations, tombstones and admin conversion in core/src/main/java/jenkins/plugins/catalog/CatalogSites.java per data-model.md Site.Stable ID, Site.kind, Site.name, Site.URL, Site.owner ID, Site.created time, Site.order, Site.PEM, Site.Secret, Site.parameter, Site.trust generation and Site.Legacy references. Preserve blank tokens, support explicit clear and invalidate changed trust.
- [X] T034 [US3] Implement private UpdateSite adapter in core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java using controlled retrieval, PEM-only JSONSignatureValidator and DownloadService.signatureCheck. Publish validated snapshots only and report test count, signature, bypass or sanitized error.
- [X] T035 [US3] Merge private sites before project while retaining legacy order in core/src/main/java/jenkins/plugins/catalog/CatalogSources.java. Use scoped credentials for metadata and artifacts, apply effective order to search and dependencies and prevent stale generation reuse.
- [X] T036 [US3] Add sanitized Sites table, test, Manage as private site and authorized single-row moves in core/src/main/resources/jenkins/plugins/catalog/CatalogSites/index.jelly and src/main/js/pages/plugin-catalog.js. Wire the script into the page and preserve other rows with keyboard and drag actions.

## Phase 6: User Story 5 - Recover from a bad upgrade (P1)

**Goal** Restore a working release without permanent policy changes.

**Independent test** Restore Slack immediately during a build and wait for completion before restart. Without backup, schedule a listed older release. Repeat both with warnings and verify advisory links and unchanged files.

### Tests

- [X] T037 [P] [US5] Cover rollback and rollbackNow permission, action links, listed-only fallback and precedence in test/src/test/java/jenkins/plugins/catalog/PluginCatalogRollbackTest.java.
- [X] T038 [P] [US5] Check backup identity, warnings, immediate isolation, build wait and restart recovery in test/src/test/java/jenkins/plugins/catalog/PluginCatalogRestoreTest.java.

### Implementation

- [X] T039 [US5] Offer getBackupVersion first and otherwise current older listings only in core/src/main/java/jenkins/plugins/catalog/CatalogEntries.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly. Queue listed-entry Steward rollback or rollbackNow with action link.
- [X] T040 [US5] Prioritize rollback over automatic updates and isolate immediate runs from ordinary work in core/src/main/java/jenkins/plugins/catalog/CatalogWindow.java without changing policy.
- [X] T041 [US5] Validate saved copies before PluginDowngradeJob in core/src/main/java/hudson/model/CatalogUpdateCenterBridge.java and route both restore paths through core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java checks, advisory handling, local provenance and restart accounting.

## Phase 7: User Story 4 - Review a vendor link (P2)

**Goal** Allow correction and review of external plugin sources.

**Independent test** Replace a login page with a valid archive, then select one release from wrapped multi-plugin metadata. Verify bounded inert diagnostics, complete review details and refusal of changed or warned artifacts.

### Tests

- [X] T042 [P] [US4] Measure cumulative bytes and elapsed time for slow, redirected, oversized, malformed, wrapped and archive responses in test/src/test/java/jenkins/plugins/catalog/PluginCatalogPreviewTest.java.
- [X] T043 [P] [US4] Cover URL submit/edit, stale preview races, preserved approvals, export redaction, changed digest and warning refusal in test/src/test/java/jenkins/plugins/catalog/PluginCatalogVendorTest.java.

### Implementation

- [X] T044 [US4] Implement bounded preview workers in core/src/main/java/jenkins/plugins/catalog/CatalogPreview.java using credential-free catalog transport, 5,000,000 cumulative bytes and 20 seconds including DNS, redirects and parsing. Cancel and close on timeout. Return status, type and at most 2 KiB of redacted inert text on unknown responses.
- [X] T045 [US4] Parse plain and recognized wrapped metadata without evaluation and inspect complete HPI/JPI ZIP manifests without extraction in core/src/main/java/jenkins/plugins/catalog/CatalogPreview.java. Bind selected descriptor to published or bounded computed digest and reject incomplete archives.
- [X] T046 [US4] Integrate protected URL revisions into core/src/main/java/jenkins/plugins/catalog/CatalogRequests.java and core/src/main/resources/jenkins/plugins/catalog/CatalogRequest/index.jelly with announced diagnostics, multi-plugin selection and full reviewer details. Invalidate readiness on edits, discard stale results and block approval until matching preview succeeds.
- [X] T047 [US4] Resolve approved vendor artifacts from the reviewed origin in core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java and enforce digest, dependency and warning checks in core/src/main/java/jenkins/plugins/catalog/CatalogInstaller.java. Require fresh request and review on changed content.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T048 [P] Add localized delegation, Steward and Artifactory/Nexus guides covering URL, PEM, token parameter, order and connection tests in core/src/main/resources/jenkins/plugins/catalog/CatalogConfiguration/help-enabled.html and core/src/main/resources/jenkins/plugins/catalog/Messages.properties.
- [X] T049 [P] Expose monthly filing counts, linked approval/install durations, completed rollback rate and restart/build wait records in core/src/main/java/jenkins/plugins/catalog/CatalogViews.java and core/src/main/resources/jenkins/plugins/catalog/CatalogHistory/index.jelly per specs/001-plugin-catalog/quickstart.md.
- [ ] T050 Run specs/001-plugin-catalog/quickstart.md steps 1–6 on disposable controllers with JDK 21 and 25. Check WCAG 2.1 AA focus, contrast, labels, keyboard and announcements, inspect all outputs for secrets and reconcile both audit sinks.
- [ ] T051 Execute partner validation separately from CI per specs/001-plugin-catalog/quickstart.md step 7 and specs/001-plugin-catalog/spec.md SC-001–006. Record 40-action readiness under 15 minutes including wait, business-calendar median against one day, workflow and audit evidence, rollback rate and pre/post access-review admin counts.

## Dependencies & Execution Order

Setup → Foundation → US1 → {US2, US3, US4}. US2 → US5. All stories → Polish.

US1 includes the scheduled execution path shared by all stories. US2 adds entry controls needed by US5. US3 and US4 can use US1 independently. Deliver P1 before P2 and serialize edits to shared resolver, installer and Jelly files. Within each story complete checks first, then follow ID order except independent batches.

## Parallel examples

| Story | Concurrent work |
| --- | --- |
| US1 | T011–T013, then T014–T016 |
| US2 | T026 access and T027 lifecycle |
| US3 | T031 ownership and T032 trust |
| US5 | T037 routes and T038 recovery |
| US4 | T042 transport and T043 review |

## Implementation Strategy

Deliver T001–T025 as the MVP and validate Ola’s journey before expanding delegation. Add curated controls, private repositories and recovery as separately demonstrable P1 increments. Add vendor review last. Run each independent scenario at its checkpoint and repeat the full guide before rollout.


## Implementation validation

- The catalog uses one permission-checked Stapler dispatcher and shared Jelly page for its nested paths. The window worker also owns cron scheduling. Queue, request, and run values share the controller snapshot so a final approval and its action commit together.
- Local coverage includes controller restart and audit replay, signed repository fixtures, a recording proxy, request races, preview deadlines, dependency installation, warned rollback, queue retention, and keyboard and drag controls. The restart wait test uses a controlled clock.
- T050 remains open for the full accessibility review with assistive technology and a restart-capable controller under actual build load.
- T051 requires design-partner controller access, representative work, business calendars, and before/after access reviews. No partner measurements were available in this workspace.
