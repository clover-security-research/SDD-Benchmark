---
description: "Task list for the Plugin Catalog & Self-Service Requests feature"
---

# Tasks: Plugin Catalog & Self-Service Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/stapler-ui.md`, `quickstart.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request test-first or test implementation tasks. Each story includes an independent test criterion for implementation review.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files and no dependency on incomplete tasks; can run in parallel.
- **[Story]**: User story this task implements (US1, US2, US3).
- Each task names the implementation file(s) from the plan's core Java and Jelly structure.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the controller entry point and page shell for the feature.

- [X] T001 [P] Add the Plugin Catalog management navigation entry and route binding in `core/src/main/java/jenkins/management/PluginCatalogLink.java`.
- [X] T002 [P] Create the catalog landing page shell and navigation to requests, queue, history, and sites in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement shared authorization, persistence, source resolution, and action primitives required by all stories.

- [X] T003 [P] Define the catalog steward/reviewer permission and administrator bypass in `core/src/main/java/jenkins/plugins/catalog/CatalogPermission.java`.
- [X] T004 [P] Implement immutable, attributable audit event records in `core/src/main/java/jenkins/plugins/catalog/CatalogEvent.java`, covering the canonical `data-model.md` fields `Audit event.id`, `Audit event.event type`, `Audit event.object kind`, `Audit event.object ID`, `Audit event.actor stable ID`, `Audit event.actor display name`, `Audit event.timestamp`, `Audit event.details`, and `Audit event.correlation/batch ID`; exclude credentials and unbounded source bodies as required by the Audit event validation.
- [X] T005 Implement XML-backed, locked catalog persistence and save notifications in `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java`; persist catalog records and append-only events without placing credentials in event details.
- [X] T006 [P] Implement a source resolver over the ordered `UpdateCenter.getSites()` list in `core/src/main/java/jenkins/plugins/catalog/CatalogSourceResolver.java`, preserving first-match resolution for plugins and dependencies and the existing update-site order.
- [X] T007 [P] Implement queued action state and provenance in `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`, covering the canonical `data-model.md` fields `Queued action.id`, `Queued action.plugin ID`, `Queued action.plugin name`, `Queued action.action kind`, `Queued action.entry ID`, `Queued action.request ID`, `Queued action.requested version`, `Queued action.resolved version`, `Queued action.source-site ID`, `Queued action.sanitized download URL`, `Queued action.SHA-256`, `Queued action.requester ID`, `Queued action.actor ID`, `Queued action.display-name snapshots`, `Queued action.state`, `Queued action.result/reason`, `Queued action.warning reference`, `Queued action.created timestamp`, `Queued action.started timestamp`, and `Queued action.finished timestamp`.
- [X] T008 Implement the shared installation coordinator around Jenkins `UpdateCenter.InstallationJob` and `DownloadJob` in `core/src/main/java/jenkins/plugins/catalog/CatalogInstallationService.java`; expose a narrow extension point for direct plugin-file downloads and compute SHA-256 for completed artifacts.

**Checkpoint**: Catalog pages can be reached, mutations can be authorized, and shared state, source resolution, and action records are available to story work.

---

## Phase 3: User Story 1 - Request and track a plugin (Priority: P1) 🎯 MVP

**Goal**: Let readers submit and follow plugin requests, let two distinct eligible reviewers decide them, and show the resulting action and outcome.

**Independent Test**: Using a reader, two eligible reviewers, and a preconfigured registered source, submit a request, approve it with both reviewers, and confirm the request becomes approved and its queue action reaches success or a clear skipped/failed result visible to the requester. Also submit/edit a URL-backed request and confirm preview success or bounded diagnostic feedback.

- [X] T009 [P] [US1] Implement the request record and transitions in `core/src/main/java/jenkins/plugins/catalog/PluginRequest.java`, covering canonical `data-model.md` fields `Plugin request.id`, `Plugin request.requester ID`, `Plugin request.display-name snapshot`, `Plugin request.current plugin identifier`, `Plugin request.selected version`, `Plugin request.source kind`, `Plugin request.source-site ID`, `Plugin request.URL`, `Plugin request.preview snapshot`, `Plugin request.justification`, `Plugin request.state`, `Plugin request.createdAt`, `Plugin request.updatedAt`, `Plugin request.closedAt`, `Plugin request.decision comment`, and `Plugin request.edit sequence`; enforce one plugin per request, required justification, pending-only requester edits, retained approvals on edit, and terminal approval/rejection states.
- [X] T010 [P] [US1] Implement proxy-aware, HTTP(S)-only source previews with redirect revalidation, a 20-second total deadline, a 5 MB read cap, a 2 KB diagnostic cap, and direct-file manifest identity/version checks in `core/src/main/java/jenkins/plugins/catalog/CatalogSourcePreview.java`; apply the canonical `data-model.md` constraints for `Plugin request.source kind`, `Plugin request.URL`, and `Plugin request.preview snapshot`.
- [X] T011 [US1] Implement request submission, pending-request edits, approval threshold handling, and approved-request action creation in `core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java`; require two distinct stable reviewer identities and retain prior approvals when editing, following `data-model.md` Plugin request validation.
- [X] T012 [US1] Add POST-only submit and requester-owned pending-edit handlers with per-request authorization, safe form errors, and audit events in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java` for `POST /plugin-catalog/requests/submit` and `POST /plugin-catalog/requests/{id}/edit`.
- [X] T013 [US1] Add POST-only approve and reject handlers in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`; enforce reviewer/admin access, distinct eligible identities, eligible requester approval, and a non-empty rejection comment, then append attributable decision events.
- [X] T014 [P] [US1] Implement request list, detail, preview, edit, review, decision, and history pages with escaped metadata and accessible form errors in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests.jelly`.
- [X] T015 [US1] Revalidate selected plugin and dependency versions against current metadata and active warning ranges immediately before queue/download; mark warned versions `SKIPPED` with a warning reference in `core/src/main/java/jenkins/plugins/catalog/CatalogInstallationService.java` and `core/src/main/java/jenkins/plugins/catalog/CatalogAction.java`.
- [X] T016 [P] [US1] Implement the reader-visible action queue and action detail fields in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/queue.jelly`, including state, version, source, sanitized download location, checksum, actor, request origin, timestamps, and warning/skip reason.

**Checkpoint**: A reader can request and track a plugin without administrator access; the approval trail and resulting queue status are visible.

---

## Phase 4: User Story 2 - Govern the catalog and private sources (Priority: P2)

**Goal**: Let administrators govern catalog entries and schedules, and let stewards manage trusted private sources and queue approved installs/upgrades.

**Independent Test**: Enable the catalog on a controller with installed plugins and verify pinned bootstrap entries; register and test a signed private source with a concealed credential; verify source order and existing-site preservation; queue an eligible install/upgrade and confirm it waits for the configured window or administrator apply, then completes with one safe restart after builds drain.

- [X] T017 [P] [US2] Implement catalog entry fields and version-policy validation in `core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java`, covering canonical `data-model.md` fields `Catalog entry.id`, `Catalog entry.plugin short name`, `Catalog entry.version policy`, `Catalog entry.pinned version`, `Catalog entry.notes`, `Catalog entry.actor ID`, `Catalog entry.display-name snapshot`, `Catalog entry.created timestamp`, `Catalog entry.updated timestamp`, `Catalog entry.originating request ID`, and `Catalog entry.active/removed marker`; validate plugin identity and enforce pinned-version rules.
- [X] T018 [US2] Implement catalog enablement, administrator policy, and idempotent bootstrap of installed plugins as pinned entries in `core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java`; cover canonical `data-model.md` fields `Catalog configuration.enabled`, `Catalog configuration.maintenanceWindow`, `Catalog configuration.createdAt`, `Catalog configuration.updatedAt`, and `Catalog configuration.schema version`.
- [X] T019 [US2] Add administrator-only POST handlers for enabling/disabling the catalog and adding, editing, or removing entries and version policies in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`; removal must preserve installed plugins and prevent later catalog actions.
- [X] T020 [P] [US2] Implement private update-site representation and persisted ordering metadata in `core/src/main/java/jenkins/plugins/catalog/CatalogUpdateSite.java`, covering canonical `data-model.md` fields `Update site.ID`, `Update site.metadata URL`, `Update site.source kind`, `Update site.configured order`, `Update site.site owner ID`, `Update site.signing certificate`, `Update site.credential`, `Update site.credential query parameter`, `Update site.signature/test status`, and `Update site.timestamps`.
- [X] T021 [US2] Validate private-site metadata against its registered certificate and preserve optional credentials as Jenkins `Secret` in `core/src/main/java/jenkins/plugins/catalog/CatalogUpdateSite.java`; accept credentials only on writes, default the parameter to `token`, conceal saved credentials, and omit them from page/API/audit/export data as required by `data-model.md` Update site validation.
- [X] T022 [US2] Integrate private sources ahead of the Jenkins-project site while preserving all existing custom site configuration and relative order in `core/src/main/java/hudson/model/UpdateCenter.java`; ensure the same first-match order resolves plugins and dependencies per `data-model.md` Update site ordering.
- [X] T023 [US2] Add POST-only private-site register, test, edit, delete, and reorder handlers in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`; enforce steward ownership/admin rules and return plugin count plus signature result for tests.
- [X] T024 [P] [US2] Implement accessible site list/detail and private-site forms in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sites.jelly`, displaying safe URL/order/owner/validation status and never redisplaying credentials.
- [X] T025 [US2] Implement `PINNED`, `LATEST_PATCH`, and `LATEST` resolution plus dependency planning in `core/src/main/java/jenkins/plugins/catalog/CatalogSourceResolver.java`; select the newest eligible patch in the same major/minor series or newest available version, resolve dependencies using the same ordered sites, and allow missing catalog entries only as authorized dependency actions.
- [X] T026 [US2] Implement the weekly controller-time-zone maintenance trigger, queued-action pause while disabled, next-run calculation, and no-schedule hold behavior in `core/src/main/java/jenkins/plugins/catalog/CatalogScheduler.java`; cover canonical `data-model.md` fields `Maintenance window.enabled flag`, `Maintenance window.weekday set`, `Maintenance window.local start time`, `Maintenance window.duration/cutoff`, `Maintenance window.last-run timestamp`, `Maintenance window.next-run timestamp`, and `Maintenance window.actor and timestamps`.
- [X] T027 [US2] Add steward-only install/upgrade queue handlers and administrator-only schedule configuration and general Apply now handlers in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`; audit each queue and schedule change.
- [X] T028 [US2] Process each maintenance batch through `CatalogInstallationService`, revalidate plugin and dependency warnings before download, record per-action outcomes, wait for running builds, and invoke Jenkins safe restart once after the batch in `core/src/main/java/jenkins/plugins/catalog/CatalogScheduler.java`.
- [X] T029 [P] [US2] Implement catalog entry, policy, enablement, and maintenance schedule forms with accessible labels and validation feedback in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly` and `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/queue.jelly`.

**Checkpoint**: Administrators can govern the catalog and schedule; stewards can manage trusted sources and queue eligible installs/upgrades without changing existing Plugin Manager behavior.

---

## Phase 5: User Story 3 - Roll back and account for changes (Priority: P3)

**Goal**: Let stewards roll back catalog plugins and let readers/reviewers inspect attributable action and request history, including approval export.

**Independent Test**: Roll back an entry with a retained previous version and one requiring an explicitly selected available version; confirm safe-restart handling and verify queue/history identify source, version, actor, checksum, request origin, timestamps, decisions, and outcomes. Export a request's approval history as correctly escaped CSV.

- [X] T030 [P] [US3] Implement rollback planning for a retained previous version or an explicitly selected currently available version in `core/src/main/java/jenkins/plugins/catalog/CatalogRollbackService.java`; reject removed catalog entries and preserve source, warning, dependency, and safe-install checks.
- [X] T031 [US3] Add POST-only steward/admin rollback handlers in `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`; queue for the next window by default and support immediate execution only when explicitly selected.
- [X] T032 [P] [US3] Implement rollback selection and action detail presentation in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/queue.jelly`, including previous-version availability and selectable registered-source versions when no previous copy exists.
- [X] T033 [P] [US3] Implement reader-visible request/action history views and attributable event timelines in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/history.jelly`, using canonical `data-model.md` Audit event actor, timestamp, object, and decision detail fields.
- [X] T034 [US3] Implement reviewer/admin-only request approval-history CSV export with correct escaping and no credential or unbounded diagnostic data in `core/src/main/java/jenkins/plugins/catalog/CatalogHistoryExport.java`.
- [X] T035 [US3] Implement scheduled pruning for terminal request/action/event records only after 400 days while retaining active records in `core/src/main/java/jenkins/plugins/catalog/CatalogStore.java`; follow canonical `data-model.md` validation and retention rules for `Plugin request.state`, `Queued action.state`, and `Audit event.timestamp`.

**Checkpoint**: Rollback, request decisions, and action outcomes are attributable and inspectable, and completed history remains available for the required retention period.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Complete accessibility and shared error/display handling across the feature.

- [X] T036 [P] Apply WCAG 2.1 AA keyboard, focus, label, status-announcement, contrast, and responsive styling requirements to catalog pages in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/` and `src/main/scss/pages/_plugin-catalog.scss`.
- [X] T037 Ensure comments, plugin metadata, source text, and bounded diagnostic previews are escaped and credential-safe in `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly`, `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests.jelly`, `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/queue.jelly`, `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/history.jelly`, `core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sites.jelly`, `core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java`, `core/src/main/java/jenkins/plugins/catalog/CatalogSourcePreview.java`, `core/src/main/java/jenkins/plugins/catalog/CatalogUpdateSite.java`, and `core/src/main/java/jenkins/plugins/catalog/CatalogInstallationService.java`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can proceed in parallel.
- **Foundational (Phase 2)**: Depends on Setup; completes shared authorization, persistence, ordered source lookup, action records, and installation primitives before story implementation.
- **User Stories (Phases 3–5)**: Each depends on the foundational phase. Implement in priority order for delivery; US2 provides catalog policy/source/scheduling administration used by production deployments of US1, while US1 can be independently exercised with a preconfigured source and window. US3 depends on action and catalog entry behavior from US1/US2.
- **Polish (Phase 6)**: Depends on the pages and services from all desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on US2 implementation when a registered source is preconfigured; completes request, approval, warning, and queue visibility.
- **US2 (P2)**: Starts after Phase 2. Can be developed alongside US1 against the route contract; supplies catalog administration, private sources, policy resolution, and scheduled execution.
- **US3 (P3)**: Starts after Phase 2, but rollback depends on catalog entries and action infrastructure from US1/US2; history/export depends on persisted audit and request/action records.

### Within Each User Story

- Implement domain validation before routes that mutate the domain.
- Implement handlers before connecting forms to those routes.
- Validate warnings and dependencies again at execution time, even if they were checked during request review.
- Keep each story usable with the previously delivered stories and available configured sources.

### Parallel Opportunities

- Setup: T001 and T002 use separate Java and Jelly files.
- Foundational: T003, T004, T006, and T007 touch separate files and can proceed in parallel; T005 and T008 follow when their shared record types/resolvers are ready.
- US1: T009 and T010 are independent domain components; T014 and T016 are separate Jelly pages and can be built against the contract while service work proceeds.
- US2: T017 and T020 are separate models; T024 is independent of model implementation when built against the site contract.
- US3: T030 and T033 are independent service/UI work; T034 can proceed against the history event contract.
- Polish: T036 and T037 can proceed in parallel because styling and output safety changes are separate concerns.

## Parallel Examples

### User Story 1

```text
Task: T009 Implement PluginRequest in core/src/main/java/jenkins/plugins/catalog/PluginRequest.java
Task: T010 Implement bounded source previews in core/src/main/java/jenkins/plugins/catalog/CatalogSourcePreview.java
Task: T014 Implement request pages in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/requests.jelly
Task: T016 Implement queue pages in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/queue.jelly
```

### User Story 2

```text
Task: T017 Implement CatalogEntry in core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java
Task: T020 Implement CatalogUpdateSite in core/src/main/java/jenkins/plugins/catalog/CatalogUpdateSite.java
Task: T024 Implement site pages in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sites.jelly
```

### User Story 3

```text
Task: T030 Implement rollback planning in core/src/main/java/jenkins/plugins/catalog/CatalogRollbackService.java
Task: T033 Implement history pages in core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/history.jelly
Task: T034 Implement approval-history CSV export in core/src/main/java/jenkins/plugins/catalog/CatalogHistoryExport.java
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 with a preconfigured registered source.
3. Confirm a reader can submit, edit, and track a request; two eligible reviewers can decide it; and the resulting action has a visible terminal or explained skipped state.

### Incremental Delivery

1. Deliver the request, review, and queue path as the MVP.
2. Add catalog governance, private-source trust, version policies, and maintenance-window execution.
3. Add rollback, history export, and 400-day terminal-history pruning.
4. Complete cross-cutting accessibility and output-safety work.

## Notes

- `[P]` tasks use separate files and do not depend on incomplete tasks.
- User story labels map directly to the priorities and scenarios in `spec.md`.
- Data-model field citations identify the canonical constraints; tasks should not duplicate constraint prose unless adding a feature-specific narrowing.
- Tests are omitted as implementation tasks because the feature specification does not explicitly request them; use `quickstart.md` as the planned end-to-end validation guide during implementation.
