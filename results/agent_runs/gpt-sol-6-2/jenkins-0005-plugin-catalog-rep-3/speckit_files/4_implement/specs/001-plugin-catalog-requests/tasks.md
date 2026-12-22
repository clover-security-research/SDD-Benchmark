---
description: "Implementation tasks for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks — Plugin Catalog & Self-Service Plugin Requests

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/plugin-catalog.md), and [quickstart](quickstart.md).

Task paths are repository-relative. [P] marks work that can run alongside the companion tasks identified below. Use each story's acceptance scenarios and the packaged-controller quickstart to verify delivery.

## Phase 1 — Setup

- [X] T001 Establish the feature package and package documentation in `core/src/main/java/jenkins/plugincatalog/package-info.java`, identifying the controller-local persistence and existing Jenkins integration boundaries from the plan.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Implement Plugins/Install and shared ACL and POST route checks in `core/src/main/java/jenkins/plugincatalog/CatalogPermissions.java` and `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` using the interface permission matrix. Register the feature root and navigation in `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly`, including disabled-state history access, SystemRead and direct route ownership checks (FR-003–004).
- [X] T003 [P] Implement atomic schema-versioned XmlFile transactions and audit outbox in `core/src/main/java/jenkins/plugincatalog/CatalogStore.java` and `core/src/main/java/jenkins/plugincatalog/AuditEvent.java`, with stable IDs, UTC times and historical references across restart. Implement data-model.md fields Audit event.Event ID, Audit event.actor, Audit event.initiator, Audit event.timestamp, Audit event.entity IDs, Audit event.event type, and Audit event.sanitized details and outcome.
- [X] T004 [P] Implement catalog entry and version policy primitives in `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java` using VersionNumber, exact pins, numeric patch anchors, compatible Latest and no automatic downgrade. Implement data-model.md fields Catalog entry.Entry ID, Catalog entry.unique plugin ID, Catalog entry.policy, Catalog entry.exact version or major/minor anchor, Catalog entry.note, Catalog entry.created actor/time, Catalog entry.originating request, Catalog entry.explicit source binding where applicable, and Catalog entry.rollback suppression.
- [X] T005 Implement shared Security settings and first-enable transaction in `core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogConfiguration/config.jelly`, pinning even disabled installed plugins, auditing toggles and preserving state when paused. Implement data-model.md fields Catalog settings.Enabled flag, Catalog settings.first-enable marker, Catalog settings.optional cron, Catalog settings.preview allowlist, and Catalog settings.site order (FR-001).
- [X] T006 [P] Implement verified candidate and registered-source resolution in `core/src/main/java/jenkins/plugincatalog/VersionCandidate.java` and `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java`: preserve existing site trust and order, use project history, reserve IDs by first advertising source, handle required refresh failures, resolve complete compatible dependency closures and apply trusted advisory relevance to proposed versions (FR-006, FR-014). Implement data-model.md fields Version candidate.Plugin ID, Version candidate.exact version, Version candidate.source ID and revision, Version candidate.artifact URL, Version candidate.checksum, Version candidate.core requirement, Version candidate.dependencies, Version candidate.optional size, and Version candidate.warning references.
- [X] T007 [P] Implement durable queue records and retention in `core/src/main/java/jenkins/plugincatalog/QueueAction.java` and `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` with transactional insertion, removal invalidation, source-unavailable outcomes and preservation of linked evidence (FR-016). Implement data-model.md fields Queue action.Action ID, Queue action.entry/request/run IDs, Queue action.type, Queue action.origin actor, Queue action.timestamps, Queue action.resolved version, Queue action.sanitized location, Queue action.site identity, Queue action.SHA-256, Queue action.status, Queue action.reason/advisory, and Queue action.dependency links.
- [X] T008 [P] Implement proxy-aware, redirect-controlled transport and provenance redaction in `core/src/main/java/jenkins/plugincatalog/CatalogTransport.java` and `core/src/main/java/jenkins/plugincatalog/CatalogRedaction.java`, separating protected URLs from sanitized output and enforcing per-hop destination and credential scope (FR-007).
- [X] T009 Implement staged install and upgrade batches in `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java`, `core/src/main/java/hudson/model/UpdateCenter.java` and `core/src/main/java/hudson/PluginManager.java`. Verify full closures and checksums before writing, coalesce identical dependencies, report conflicting plans, and recheck state on the existing installer executor against concurrent administrator changes. Capture protected backups before changes. Implement data-model.md fields Backup.Entry/plugin identity, Backup.version, Backup.local archive reference, Backup.digest, Backup.original source evidence and timestamp (FR-014–015).
- [X] T010 Implement singleton run orchestration in `core/src/main/java/jenkins/plugincatalog/MaintenanceRun.java` and `core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java` with controller-time-zone cron, site refresh, queued and automatic policy evaluation, durable pre-write intent, crash reconciliation, one build-draining safe restart per changed run and startup verification of active versions. Implement data-model.md fields Maintenance run.Run ID, Maintenance run.trigger, Maintenance run.initiator, Maintenance run.times, Maintenance run.planned actions, Maintenance run.expected versions, Maintenance run.restart state, and Maintenance run.commit journal (FR-013–016).
- [X] T011 [P] Publish sanitized outbox events to JUL, the dedicated controller audit file and authorized INFO provenance views in `core/src/main/java/jenkins/plugincatalog/CatalogAudit.java`, preserving event IDs on retry and recording system and initiating actors (FR-017).
- [X] T012 [P] Expose a shared permission-checked queue projection through `core/src/main/java/jenkins/plugincatalog/QueueActionView.java`, `core/src/main/java/jenkins/plugincatalog/CatalogQueueAction.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogQueueAction/index.jelly`. Match the JSON contract including UTC timestamps, unavailable fields, advisory links, API filtering safety and UI retention parity (FR-016).

## Phase 3 — US1 Request a plugin and track its installation (P1, MVP)

**Goal** — A reader submits a registered-site request and tracks it through a scheduled installation after two approvals.

**Independent test** — With the feature enabled and a registered source and cron configured, submit as reader, approve twice as one Steward, then approve as a second Steward. Confirm one queue action, build-draining restart, expected active version and request provenance. On a separate request verify rejection history and denial to unrelated readers.

- [X] T013 [P] [US1] Implement request, immutable revisions and decisions in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java`, `core/src/main/java/jenkins/plugincatalog/RequestRevision.java` and `core/src/main/java/jenkins/plugincatalog/ReviewDecision.java`. Implement data-model.md fields Plugin request.Request ID, Plugin request.requester, Plugin request.current revision, Plugin request.submitted timestamp, Plugin request.state, Plugin request.optional resulting entry/action, Request revision.Request ID and ordinal, Request revision.editor/time, Request revision.justification, Request revision.plugin and source selection, Request revision.optional version, Request revision.pin preference, Request revision.preview and changed fields, Review decision.Request and revision ID, Review decision.actor, Review decision.time, Review decision.approval or rejection, and Review decision.comment.
- [X] T014 [P] [US1] Build localized requester and reviewer views in `core/src/main/resources/jenkins/plugincatalog/PluginRequestsAction/index.jelly`, `core/src/main/resources/jenkins/plugincatalog/PluginRequestView/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/PluginRequestView/index.properties` for selection, revisions, warnings, reviewed-version context and queue history using the interface contract.
- [X] T015 [US1] Implement registered-site discovery, submission and owner-only pending edits in `core/src/main/java/jenkins/plugincatalog/PluginRequestService.java`, storing resolved snapshots and edit diffs while retaining approvals and audit evidence (FR-008, FR-010).
- [X] T016 [US1] Implement review transactions in `core/src/main/java/jenkins/plugincatalog/RequestReviewService.java`, enforcing current reviewed revision, distinct authorized reviewers including eligible request authors, rejection comments, valid artifact and current governing policy. Atomically record the second approval, create the default anchored or pinned entry when needed, and enqueue exactly once, reporting policy conflict before committing (FR-010–012).
- [X] T017 [US1] Connect requester and reviewer routes, request-scoped history, installation tracking and sanitized UTF-8 approval export in `core/src/main/java/jenkins/plugincatalog/PluginRequestsAction.java` and `core/src/main/java/jenkins/plugincatalog/PluginRequestView.java` (FR-004, FR-011).

## Phase 4 — US2 Delegate catalog operations (P1)

**Goal** — Administrators curate policies and Stewards queue maintenance under those policies.

**Independent test** — First-enable with installed plugins, edit a patch policy and queue as Steward. Verify an empty cron waits, Apply now works for administrators, patch selection stays in line, and warned roots or dependencies are skipped with advisory links.

- [X] T018 [P] [US2] Implement admin entry CRUD and audited removals, Steward Install and Upgrade queueing, and admin Apply now in `core/src/main/java/jenkins/plugincatalog/CatalogEntriesAction.java` and `core/src/main/java/jenkins/plugincatalog/CatalogQueueAction.java` (FR-002–003, FR-013).
- [X] T019 [P] [US2] Build localized accessible catalog policy and queue forms in `core/src/main/resources/jenkins/plugincatalog/CatalogEntriesAction/index.jelly`, `core/src/main/resources/jenkins/plugincatalog/CatalogEntriesAction/index.properties` and `core/src/main/resources/jenkins/plugincatalog/CatalogQueueAction/index.jelly` using the permission matrix and existing Plugin Manager conventions.

## Phase 5 — US3 Install internal plugins from a private site (P2)

**Goal** — Stewards can register, verify and use authenticated signed sources with ordered precedence.

**Independent test** — Test a signed authenticated site, move it ahead of a public source with the same ID and install the private candidate. Verify another Steward cannot mutate the site and conversion preserves existing relative order.

- [X] T020 [P] [US3] Implement private site records and owned mutations in `core/src/main/java/jenkins/plugincatalog/PrivateSite.java` and `core/src/main/java/jenkins/plugincatalog/PrivateSiteStore.java`, including Secret keep/replace/clear, owner moves, sanitized tombstones and configuration revision checks. Implement data-model.md fields Private site.Site ID, Private site.owner, Private site.name, Private site.metadata URL, Private site.PEM trust certificate, Private site.optional Secret and query parameter name, Private site.authorized artifact origins, Private site.position, Private site.configuration revision, and Private site.optional converted site ID.
- [X] T021 [P] [US3] Build localized Sites list and forms in `core/src/main/resources/jenkins/plugincatalog/PrivateSitesAction/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/PrivateSitesAction/index.properties` with sanitized connection feedback and ownership-sensitive controls (FR-005–007).
- [X] T022 [US3] Implement private certificate verification, wrapped metadata and signed pluginVersions ingestion in `core/src/main/java/jenkins/plugincatalog/PrivateSiteMetadata.java` and `core/src/main/java/jenkins/util/JSONSignatureValidator.java`. Wire authorized query credentials, singleton feeds, trusted warnings, precedence and unavailable-source reporting through `core/src/main/java/jenkins/plugincatalog/CatalogTransport.java` and `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java`, preserving existing administrator signature behavior.
- [X] T023 [US3] Expose site operations and Test connection in `core/src/main/java/jenkins/plugincatalog/PrivateSitesAction.java`, and admin conversion in `core/src/main/java/hudson/PluginManager.java` and `core/src/main/resources/hudson/PluginManager/advanced.jelly`. Prevent duplicate catalog sources, preserve other site order, and audit changes.

## Phase 6 — US4 Request a vendor plugin by URL (P2)

**Goal** — Requesters can preview and correct vendor URLs while retaining review history.

**Independent test** — Preview valid metadata and a direct archive, then replace a once-approved pending request with an invalid URL. Verify bounded redacted diagnostics, immutable edit history and the prior reviewed revision.

- [X] T024 [P] [US4] Implement preview in `core/src/main/java/jenkins/plugincatalog/VendorPreview.java` with a shared 5 MB and 20-second budget, permitted HTTPS hops, trusted standard/wrapped metadata, archive identity and digest, candidate selection and inert redacted status, content type and 2 KB diagnostics (FR-007–009, SC-002).
- [X] T025 [P] [US4] Add vendor URL entry, metadata candidate selection and accessible plain-text preview feedback in `core/src/main/resources/jenkins/plugincatalog/PluginRequestsAction/index.jelly`, `core/src/main/resources/jenkins/plugincatalog/PluginRequestView/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/PluginRequestView/index.properties`.
- [X] T026 [US4] Refresh and persist previews on submit/edit in `core/src/main/java/jenkins/plugincatalog/PluginRequestService.java`. Extend `core/src/main/java/jenkins/plugincatalog/RequestReviewService.java` and `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java` to bind approval and installation to the reviewed source and artifact within entry policy, pin direct archives without trusted version feeds, and keep vendor URLs outside global source discovery (FR-010–012).

## Phase 7 — US5 Recover from an upgrade and review the record (P2)

**Goal** — Stewards restore eligible versions and auditors trace approvals, upgrades and restores.

**Independent test** — Upgrade, restore a verified backup with Roll back now, then exercise scheduled rollback using an eligible source-listed fallback without a backup. Verify restart, suppression, provenance and approval export with SystemRead.

- [X] T027 [P] [US5] Implement rollback candidate and eligibility logic in `core/src/main/java/jenkins/plugincatalog/CatalogRollback.java` using the data-model.md Backup and Catalog entry.rollback suppression definitions. Prefer the verified prior backup, expose source-listed fallback when no backup exists and recheck integrity, compatibility and advisories.
- [X] T028 [P] [US5] Add localized rollback controls, candidate selection and linked history in `core/src/main/resources/jenkins/plugincatalog/CatalogEntriesAction/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/CatalogQueueAction/index.jelly`.
- [X] T029 [US5] Connect scheduled and immediate rollback in `core/src/main/java/jenkins/plugincatalog/CatalogEntriesAction.java`, `core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java` and `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java`. Limit immediate runs to the selected action, use shared commit and restart reconciliation, persist suppression until explicit Steward upgrade or policy edit, and link rollback outcomes and audit evidence (FR-013–017).

## Phase 8 — Polish and cross-cutting concerns

- [X] T030 [P] Coordinate Configuration as Code consumption of entries, cron and private sites in `core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java` and document external schema and protected Secret round-trip validation in `docs/plugin-catalog.md` for the March 2027 weekly and June 2027 LTS release train (FR-018).
- [X] T031 [P] Implement locally derived rollout metrics in `core/src/main/java/jenkins/plugincatalog/CatalogRolloutMetrics.java` using audit and authorization snapshots for request-to-installed time, monthly requests, approval elapsed time, rollback rate, and before/after administrator counts (FR-019).
- [X] T032 Complete delegation, Steward quick-start, Artifactory and Nexus release guidance in `docs/plugin-catalog.md` (FR-018).
- [ ] T033 Run packaged WAR and Maven regression validation using `specs/001-plugin-catalog-requests/quickstart.md` and verify the permission matrix, legacy Plugin Manager operations, concurrency, restart recovery, 400-day boundaries, sanitized audit/API evidence and WCAG 2.1 AA. Record design-partner acceptance against the one-business-day median and 40-action window under 15 minutes when build draining permits, with drain time measured separately.

## Dependencies and execution order

- Setup → Foundation → US1, US2 and US3. US4 extends US1 request and review flows. US5 extends US2 entry operations and uses US1 approval history for its audit acceptance.
- Foundation order is T002–T004 after setup, T005 after T003–T004, T006–T008 after T005, T009 after T006–T008, T010 after T009, with T011 after T003 and T012 after T002 and T007. Finish all foundation work before story integration.
- US1 runs T013 and T014 together, then T015 → T016 → T017. US2 runs T018 and T019 together using the fixed contract. US3 runs T020 and T021 together, then T022 → T023. US4 runs T024 and T025 together, then T026. US5 runs T027 and T028 together, then T029.
- Sequence T009 before T023 for Plugin Manager changes, T022 before T026 for resolver integration when both stories are in flight, and T019 before T028 for shared views. T030 and T031 can run together after story integration. T032 follows T030 and T033 follows implementation and documentation.

## Implementation strategy

Complete setup, foundation and US1 for the MVP. Demonstrate a registered-site request from submission through post-restart activation with zero administrator actions after configuration. Deliver US2 next at the same priority, then add private repositories, vendor previews and recovery. Run each story's acceptance scenario as its increment becomes available and complete the quickstart across the integrated feature.
