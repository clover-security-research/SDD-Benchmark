---

description: "Task list for the Plugin Catalog and Self-Service Requests feature"
---

# Tasks: Plugin Catalog and Self-Service Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/stapler-api.md`, and `quickstart.md`

**Tests**: No separate test implementation tasks are included; the feature specification supplies independent test criteria, while the implementation plan and quickstart describe validation.

**Organization**: Tasks are grouped by the six user stories and ordered by their specification priorities.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files and no dependency on incomplete tasks; suitable for parallel work
- **[Story]**: User story label for story-phase tasks
- Every task includes the implementation file path(s)

## Path Conventions

- Jenkins core Java: `core/src/main/java/jenkins/plugin/catalog/`
- Jelly views and messages: `core/src/main/resources/jenkins/plugin/catalog/`
- Browser assets: `src/main/js/` and `src/main/scss/pages/`
- JavaScript views use the existing Plugin Manager asset conventions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the catalog's shared message and browser asset entrypoints to the existing Jenkins project structure.

- [ ] T001 Add catalog message keys in `core/src/main/resources/jenkins/plugin/catalog/Messages.properties` and initialize the browser asset entrypoints in `src/main/js/plugin-catalog-ui.js` and `src/main/scss/pages/_plugin-catalog.scss`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish least-privilege authorization, durable operational storage, and the shared configuration and catalog-entry types needed by every story.

- [ ] T002 Define the independent `Plugins/Install` permission and shared permission checks in `core/src/main/java/jenkins/plugin/catalog/PluginCatalog.java`; preserve existing administrator checks and expose helpers for read, steward, and administrator operations.
- [ ] T003 Implement durable queue-action persistence and restart-safe state updates in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogStore.java`; define every Queue Action field according to `data-model.md` Queue Action.actionId, Queue Action.operation, Queue Action.pluginId, Queue Action.requestedVersion, Queue Action.resolvedVersion, Queue Action.sourceSiteId, Queue Action.sourceUrl, Queue Action.sha256, Queue Action.dependencies, Queue Action.queuedBy, Queue Action.queuedAt, Queue Action.originatingRequestId, Queue Action.status, Queue Action.result, Queue Action.startedAt, Queue Action.completedAt, and Queue Action.message.
- [ ] T004 Implement the persisted controller configuration and Catalog Entry types in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogConfiguration.java`; define Catalog Configuration.enabled, Catalog Configuration.entries, Catalog Configuration.updatedBy, and Catalog Configuration.updatedAt according to `data-model.md`, and define Catalog Entry.pluginId, Catalog Entry.versionPolicy, Catalog Entry.pinnedVersion, Catalog Entry.notes, Catalog Entry.createdBy, Catalog Entry.createdAt, Catalog Entry.updatedBy, Catalog Entry.updatedAt, Catalog Entry.originatingRequestId, Catalog Entry.removedAt, and Catalog Entry.removedBy according to `data-model.md`.
- [ ] T005 Add the catalog root page action, child-action mounting points, and allowlisted JSON export helpers in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogAction.java`, using the shared authorization helpers from `core/src/main/java/jenkins/plugin/catalog/PluginCatalog.java`.

**Checkpoint**: Story implementations can use the common permission, configuration, queue-store, and page-action foundations.

---

## Phase 3: User Story 1 - Request and install a catalog plugin (Priority: P1) 🎯 MVP

**Goal**: Let Overall/Read users submit requests from registered sites, receive two distinct approvals for the current request revision, and follow the resulting queued action.

**Independent Test**: With the catalog enabled and a plugin on a registered site, submit a justified request as an Overall/Read user, approve it as two distinct authorized users, and confirm the catalog entry and queued action appear with source and status details. Edit a pending request after one approval and confirm the earlier approval remains in history but does not count for the new revision; reject another request with a comment and confirm the decision is visible.

### Implementation for User Story 1

- [ ] T006 Implement durable request, revision, and approval records in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequest.java`; define all Catalog Request fields according to `data-model.md` Catalog Request.requestId, Catalog Request.requesterId, Catalog Request.state, Catalog Request.currentRevision, Catalog Request.revisions, Catalog Request.approvals, Catalog Request.decision, Catalog Request.createdAt, Catalog Request.updatedAt, and Catalog Request.closedAt; define all Request Revision fields according to `data-model.md` Request Revision.revision, Request Revision.pluginId, Request Revision.requestedVersion, Request Revision.registeredSiteId, Request Revision.sourceUrl, Request Revision.justification, Request Revision.preview, Request Revision.editedBy, and Request Revision.editedAt; define all Approval fields according to `data-model.md` Approval.actorId, Approval.revision, Approval.approvedAt, and Approval.comment.
- [ ] T007 Implement durable request creation, requester-only pending edits, revision-specific distinct approvals, required rejection comments, reviewer-visible dependencies and active warnings, entry creation at Latest patch or Pinned for an explicit version, reuse of an existing entry's policy, and atomic queue enqueueing through `core/src/main/java/jenkins/plugin/catalog/PluginCatalogStore.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequestService.java`.
- [ ] T008 Add POST handlers for request create, edit, approve, and reject operations in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequestAction.java`, enforcing the permissions and stale-revision behavior in `contracts/stapler-api.md`.
- [ ] T009 [P] Render the registered-site request form, request detail with linked queue status/timestamps, approval history, edit history, and decision state in `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/requests.jelly` and `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/request.jelly`.

**Checkpoint**: The request and approval journey creates an auditable catalog entry and durable queued action without requiring broad administrator permission.

---

## Phase 4: User Story 2 - Enable and govern the controller catalog (Priority: P1)

**Goal**: Let administrators enable and curate the catalog while delegating catalog operations through Plugins/Install without granting Overall/Manage or Overall/Administer.

**Independent Test**: Enable the catalog on a controller with installed plugins and confirm each is seeded once at its installed version. Change an entry's policy, remove an entry without uninstalling its plugin, and verify a Plugin Steward can queue an allowed operation but cannot change catalog membership.

### Implementation for User Story 2

- [ ] T010 Implement enable/disable behavior, one-time installed-plugin seeding, entry add/edit/remove, policy validation, administrator attribution, and JCasC binding for enablement and entries in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogConfiguration.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalog.java`.
- [ ] T011 Add POST handlers for enable/disable and catalog-entry add/edit/remove operations in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogAdminAction.java`, with server-side Overall/Administer checks.
- [ ] T012 [P] Render administrator catalog controls and installed-plugin inventory in `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/admin.jelly`.

**Checkpoint**: Administrators can govern catalog membership and policy; Plugins/Install remains independent of broad Jenkins management permissions.

---

## Phase 5: User Story 3 - Use a private plugin source (Priority: P2)

**Goal**: Let Plugin Stewards register, validate, and manage trusted private update sites with deterministic source precedence and protected credentials.

**Independent Test**: Register a private site with a valid test certificate, confirm its signature and plugin count, and verify that its matching plugin takes precedence over public sites in configured order. Confirm tokens are never returned after save and deleting a site leaves installed plugins intact.

### Implementation for User Story 3

- [ ] T013 Implement the private-site model in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSite.java`; define Private Update Site.siteId, Private Update Site.displayName, Private Update Site.metadataUrl, Private Update Site.signingCertificate, Private Update Site.accessToken, Private Update Site.tokenParameterName, Private Update Site.ownerId, Private Update Site.order, Private Update Site.createdAt, Private Update Site.updatedAt, Private Update Site.lastCheckAt, and Private Update Site.lastCheckResult according to `data-model.md`.
- [ ] T014 Implement private-site validation, per-site certificate signature checks, Secret-backed write-only tokens, owner/admin management, configured ordering ahead of the unchanged legacy update-site order, proxy use, and first-match plugin/dependency source resolution in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSiteService.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSite.java`.
- [ ] T015 Add POST handlers for private-site create/edit/delete/reorder and connection checks in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSiteAction.java`; store ordered sites in Catalog Configuration.privateSites according to `data-model.md` and expose private-site definitions through the `pluginCatalog` JCasC configuration in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogConfiguration.java`.
- [ ] T016 [P] Render private-site details and write-only credential forms in `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/sites.jelly`.

**Checkpoint**: Private metadata is trusted only against its registered certificate, sites precede existing update sites, and secret values stay out of page and JSON output.

---

## Phase 6: User Story 4 - Review a plugin from a supplied source URL (Priority: P2)

**Goal**: Let requesters submit a supported update-site document or plugin archive URL and give reviewers a bounded, actionable source preview.

**Independent Test**: Preview a valid update-site URL and plugin archive URL and verify plugin ID, version, required core version, dependencies, and size. Submit redirected, invalid, login, and portal URLs and confirm status, content type, a response excerpt no larger than 2 KiB, and clear timeout or size-limit outcomes.

### Implementation for User Story 4

- [ ] T017 Implement the source-preview record in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequest.java`; define Source Preview.result, Source Preview.pluginId, Source Preview.version, Source Preview.requiredCoreVersion, Source Preview.dependencies, Source Preview.artifactSize, Source Preview.httpStatus, Source Preview.contentType, Source Preview.bodyExcerpt, Source Preview.resolvedUrl, Source Preview.createdAt, Source Preview.errorCode, and Source Preview.errorMessage according to `data-model.md`.
- [ ] T018 Implement the source preview client in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSourceService.java`; use Jenkins proxy settings, allow only HTTP/HTTPS, enforce the 20-second deadline and 5 MB cumulative read cap, bound redirects and revalidate every target, reject controller-local/loopback/link-local targets, and cap persisted/output excerpts at 2 KiB.
- [ ] T019 Add preview and URL-request handlers in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSourceAction.java`; connect recognized preview identity to request creation and edits in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequestService.java` without exposing URL credentials or token values.
- [ ] T020 [P] Render source URL entry, preview details, and actionable unrecognized/timeout/size-limit messages in `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/source-preview.jelly` and `src/main/js/plugin-catalog-ui.js`.

**Checkpoint**: Reviewers can inspect a recognized source before approval, and unrecognized or unsafe URLs return bounded diagnostics.

---

## Phase 7: User Story 5 - Keep approved plugins current and recover from a bad upgrade (Priority: P2)

**Goal**: Let Stewards queue catalog installs, upgrades, and rollbacks and process them asynchronously during maintenance windows with security checks, dependency handling, and safe restart.

**Independent Test**: Queue pinned, Latest patch, and Latest actions, process a maintenance window, and verify policy resolution, dependency installation, security-warning skips with advisory links, recorded outcomes, and safe restart. Roll back both to a retained prior artifact and to a selected available version when no prior copy exists.

### Implementation for User Story 5

- [ ] T021 Implement persisted maintenance-window state, controller-time-zone cron validation, and JCasC schedule binding in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogScheduler.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalogConfiguration.java`; define Maintenance Window.cronExpression, Maintenance Window.lastStartedAt, Maintenance Window.lastCompletedAt, Maintenance Window.runId, Maintenance Window.triggeredBy, and Maintenance Window.status, plus Catalog Configuration.maintenanceSchedule, according to `data-model.md`.
- [ ] T022 Implement non-overlapping asynchronous scheduled/manual processing, startup reconciliation, version-policy resolution, approved-artifact identity checks, exact artifact URL and verified SHA-256 recording, dependency deduplication/source selection, warning skips with advisory links, proxy-aware Update Center job submission, and safe restart coordination in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogScheduler.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalog.java`.
- [ ] T023 Add Steward install/upgrade/rollback and administrator schedule/apply POST handlers in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogQueueAction.java`; persist state transitions and actor/timestamp details through `core/src/main/java/jenkins/plugin/catalog/PluginCatalogStore.java`.
- [ ] T024 [P] Render queue status, resolved source/artifact details, schedule controls, rollback version choices, and security-skip advisories in `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/queue.jelly`.

**Checkpoint**: Queue work runs outside Stapler and timer request threads, respects catalog policy and source identity, and requests safe restart only when plugin changes require it.

---

## Phase 8: User Story 6 - Review the queue and prove what happened (Priority: P2)

**Goal**: Let authorized read-only users inspect catalog operations, request decisions, queue state, source/artifact identity, and retained history with actor and time attribution.

**Independent Test**: Perform a request, approval, site change, install, and rollback; verify Overall/Read and Overall/SystemRead users can inspect the permitted records and history, exports include required actors/timestamps/source/checksum/status fields, unauthorized users cannot mutate state, and completed actions remain available through day 400.

### Implementation for User Story 6

- [ ] T025 Implement append-only audit records and retention queries that retain completed actions for at least 400 days in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogStore.java`; define Audit Record.eventId, Audit Record.eventType, Audit Record.actorId, Audit Record.occurredAt, Audit Record.targetType, Audit Record.targetId, Audit Record.requestId, Audit Record.actionId, Audit Record.runId, Audit Record.summary, and Audit Record.outcome according to `data-model.md`.
- [ ] T026 Add audit emission for catalog configuration, requests and edits, approvals/rejections, site changes/order/checks, queue transitions, maintenance runs, and install/upgrade/rollback outcomes in `core/src/main/java/jenkins/plugin/catalog/PluginCatalog.java`, `core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequestService.java`, `core/src/main/java/jenkins/plugin/catalog/PluginCatalogSiteService.java`, and `core/src/main/java/jenkins/plugin/catalog/PluginCatalogScheduler.java`.
- [ ] T027 [P] Add read-only history, request-history, queue, catalog, and site handlers with Overall/Read or Overall/SystemRead checks and allowlisted JSON exports in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogHistoryAction.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalogAction.java`.
- [ ] T028 [P] Render read-only catalog, request, queue, and retained history views with actor, time, result, and artifact fields in `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/index.jelly`, `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/requests.jelly`, `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/queue.jelly`, and `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/history.jelly`.

**Checkpoint**: Read-only users can inspect the complete attributable record without receiving mutation controls or secret values.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-view accessibility and protect operational history during declarative configuration reloads.

- [ ] T029 Verify and refine semantic labels, keyboard operation, visible focus, validation messages, and modal/error-state accessibility across `core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/*.jelly`, `src/main/js/plugin-catalog-ui.js`, and `src/main/scss/pages/_plugin-catalog.scss` to meet WCAG 2.1 AA.
- [ ] T030 Ensure `pluginCatalog` JCasC reloads apply and audit declarative configuration without replacing request, queue, or audit history in `core/src/main/java/jenkins/plugin/catalog/PluginCatalogConfiguration.java` and `core/src/main/java/jenkins/plugin/catalog/PluginCatalogStore.java`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the shared message and browser asset entrypoints.
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories. T002–T004 touch separate files and can proceed in parallel after T001; T005 uses T002's shared authorization helpers.
- **User Stories (Phases 3–8)**: Each depends on the foundational permission, persistence, configuration, and root-action work. Complete stories in priority order for staged delivery; the request journey and catalog governance can be validated independently after the foundation.
- **Polish (Phase 9)**: Depends on all desired stories because it covers the completed views and configuration lifecycle.

### User Story Dependencies

- **User Story 1 (P1)**: Depends only on Foundational. The baseline supports registered existing update sites; private-site support and URL previews are later increments.
- **User Story 2 (P1)**: Depends only on Foundational. Catalog enablement and curation can be validated independently of request approval.
- **User Story 3 (P2)**: Depends on Foundational; it extends configuration with private sites and adds source resolution.
- **User Story 4 (P2)**: Depends on Foundational and the User Story 1 request model/service because URL previews become request revisions.
- **User Story 5 (P2)**: Depends on Foundational queue records and catalog policy. It can be implemented with existing update sites; private-site and source-preview integrations are added when those stories are present.
- **User Story 6 (P2)**: Read views can be implemented after Foundational. Complete audit coverage requires the mutation paths from User Stories 1–5 to emit events.

### Parallel Opportunities

- Foundational tasks T002, T003, and T004 use separate Java files and can run concurrently after T001; T005 can be developed alongside them against the Stapler contract.
- UI tasks T009, T012, T016, T020, T024, and T028 are in Jelly/JavaScript resources separate from their story services and can run in parallel with those services when handlers follow `contracts/stapler-api.md`.
- User Stories 1 and 2 have no functional dependency on each other after the foundation; separate request and administration action classes keep their implementation paths distinct.
- User Stories 3 and 5 use separate site and scheduling services; their source-resolution integration can be connected after both pieces exist.

---

## Parallel Example: User Story 1

```bash
# After the foundational route and permission contracts exist, work on the request page separately:
Task: "Render the registered-site request form and request detail in core/src/main/resources/jenkins/plugin/catalog/PluginCatalogAction/requests.jelly and request.jelly"

# Then implement the request model, service, and POST action in dependency order:
Task: "Implement durable request, revision, and approval records in core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequest.java"
Task: "Implement request lifecycle operations in core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequestService.java"
Task: "Add request mutation handlers in core/src/main/java/jenkins/plugin/catalog/PluginCatalogRequestAction.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Include the minimal User Story 2 enablement path so an administrator can turn on the default-off catalog.
3. Complete User Story 1 using a registered existing update site.
4. Validate request, two distinct approvals, edit history, rejection comment, and queued-action visibility independently; then deliver the remaining P2 scope incrementally.

### Incremental Delivery

1. Complete Setup + Foundational to establish permissions, durable records, configuration, and the page root.
2. Add User Story 1 for self-service requests and approvals, alongside the minimum User Story 2 enablement needed to turn on the default-off catalog.
3. Complete User Story 2 catalog curation and administrator governance.
4. Add User Stories 3 and 4 for private sources and supplied-source previews.
5. Add User Story 5 for scheduled installation, upgrades, and rollback.
6. Add User Story 6 for complete read-only history and attribution, then complete cross-cutting accessibility and JCasC persistence work.

### Parallel Team Strategy

1. Complete Setup first.
2. Split foundational permission, storage, configuration, and page-root tasks across contributors.
3. After the foundation, assign separate request and administration workstreams; keep tasks that edit the same configuration file coordinated.
4. Develop story-specific Jelly views alongside their backend actions using the documented Stapler contract.
5. Integrate audit emission across all write paths before considering User Story 6 complete.
