---
description: "Implementation tasks for Plugin Catalog and Self-Service Plugin Requests"
---

# Tasks — Plugin Catalog and Self-Service Plugin Requests

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/plugin-catalog.md) and [quickstart](quickstart.md).

**Format** — Each task has a sequential ID and exact repository path. [P] indicates work that can run alongside the tasks listed in the parallel examples. Story labels map to the specification. Story acceptance scenarios inform the planned harness coverage. Paths for new classes, views, suites and guides are proposed.

## Phase 1 — Setup (Shared Infrastructure)

**Goal** — Prepare the existing Maven reactor and catalog packages.

- [X] T001 Verify the JDK and Maven prerequisites and prepare the catalog package layout under `core/src/main/java/jenkins/plugincatalog/` and `core/src/main/resources/jenkins/plugincatalog/` using `CONTRIBUTING.md` and `pom.xml`.
- [X] T002 Prepare controlled signed metadata, plugin archives, version overlap, dependency and advisory fixtures in `test/src/test/resources/jenkins/plugincatalog/` using the validation guide.

## Phase 2 — Foundational (Blocking Prerequisites)

**Goal** — Provide shared persistence, authorization, lifecycle records and audit plumbing.

- [X] T003 Implement the schema-versioned controller snapshot and atomic single-writer transactions in `core/src/main/java/jenkins/plugincatalog/CatalogStore.java`, including migration and enabled flags, sequence counters, stable references, UTC attribution and revision/generation checks after off-lock I/O.
- [X] T004 [P] Define Plugins/Install and shared read, ownership, reviewer and administrator checks in `core/src/main/java/jenkins/plugincatalog/CatalogPermissions.java`. Keep existing Plugin Manager permissions and apply Jenkins POST and crumb conventions to catalog mutations.
- [X] T005 [P] Implement the shared event schema, dedicated on-disk audit sink and `jenkins.plugincatalog.audit` logger in `core/src/main/java/jenkins/plugincatalog/CatalogAudit.java` per [data-model.md](data-model.md) (`Audit event.Event ID`, `Audit event.timestamp`, `Audit event.actor or scheduled identity`, `Audit event.event type`, `Audit event.affected IDs`, `Audit event.outcome and sanitized details`), including INFO download events.
- [X] T006 Implement persisted queue and window lifecycle records in `core/src/main/java/jenkins/plugincatalog/QueueAction.java` and `core/src/main/java/jenkins/plugincatalog/MaintenanceRun.java` per [data-model.md](data-model.md) (`Queue action.ID`, `Queue action.entry ID/revision`, `Queue action.action kind`, `Queue action.target/evidence`, `Queue action.actor`, `Queue action.request ID when applicable`, `Queue action.window ID`, `Queue action.state/reason`, `Queue action.advisory link`, `Queue action.queued/start/completion timestamps`, `Queue action.dependency relationships`, `Maintenance configuration and run.Optional cron expression`, `Maintenance configuration and run.controller-local slot`, `Maintenance configuration and run.run ID`, `Maintenance configuration and run.trigger`, `Maintenance configuration and run.actor`, `Maintenance configuration and run.timestamps`, `Maintenance configuration and run.managed action IDs`, `Maintenance configuration and run.restart and reconciliation result`).
- [X] T007 Implement entry and version-policy invariants in `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java` per [data-model.md](data-model.md) (`Catalog entry.Plugin ID`, `Catalog entry.policy`, `Catalog entry.version reference`, `Catalog entry.notes`, `Catalog entry.creator`, `Catalog entry.creation time`, `Catalog entry.optional originating request ID`, `Catalog entry.source binding`, `Catalog entry.rollback hold`, `Catalog entry.revision`). Cover Pinned, Latest patch and Latest, including the Pinned default for versions without a recognizable series.
- [X] T008 Implement Security configuration in `core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogConfiguration/config.jelly`. Default off and cron empty, validate controller-local cron, atomically seed installed versions as pinned with first activation, retain settings and queue on disable, and audit activation changes.
- [X] T009 Implement the root action and localized navigation shell in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly`, with authorized record inspection while disabled and disabled execution commands rejected.

## Phase 3 — User Story 1 — Request and track a plugin (P1, MVP)

**Goal** — A reader can submit and track a registered-site request from filing through safe restart.

**Independent test** — Submit as a reader, verify duplicate approval counts once and a justification edit preserves it, then change the artifact and obtain two fresh approvals. Verify one entry and queue intent, Pending restart while a build runs, Installed after restart and a separate commented rejection with no action.

- [X] T010 [P] [US1] Add the registered-source request, approval, rejection and activation harness scenario in `test/src/test/java/jenkins/plugincatalog/PluginCatalogRequestTest.java` using the independent test above.
- [X] T011 [P] [US1] Implement request, review decision and source-preview records in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java`, `core/src/main/java/jenkins/plugincatalog/ReviewDecision.java` and `core/src/main/java/jenkins/plugincatalog/SourcePreview.java` per [data-model.md](data-model.md) (`Plugin request.Monotonic ID`, `Plugin request.requester`, `Plugin request.selected plugin/version/source`, `Plugin request.preview`, `Plugin request.justification`, `Plugin request.artifact revision`, `Plugin request.applicable policy`, `Plugin request.timestamps`, `Plugin request.status and change/review history`, `Review decision.Request ID`, `Review decision.artifact revision`, `Review decision.user ID`, `Review decision.timestamp`, `Review decision.decision and comment`, `Source and preview.Registered site ID or normalized vendor source`, `Source and preview.selected plugin/version`, `Source and preview.required core`, `Source and preview.dependencies`, `Source and preview.size`, `Source and preview.observed digest if available`, `Source and preview.sanitized URL`, `Source and preview.outcome`, `Source and preview.timestamp and bounded diagnostic`).
- [X] T012 [P] [US1] Implement artifact identity and verification evidence in `core/src/main/java/jenkins/plugincatalog/ArtifactEvidence.java` per [data-model.md](data-model.md) (`Artifact evidence.Plugin ID`, `Artifact evidence.version`, `Artifact evidence.source ID`, `Artifact evidence.sanitized URL`, `Artifact evidence.required core`, `Artifact evidence.dependency constraints`, `Artifact evidence.expected digest and trust reference`, `Artifact evidence.computed SHA-256`).
- [X] T013 [US1] Build the ordered registered-source index and source-bound candidate/dependency resolver in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java` and `core/src/main/java/hudson/model/UpdateSite.java`, preserving legacy resolution for existing callers. Apply version policy, current core compatibility and warning checks, trusted historical inventory rules, required-disabled enablement and optional-installed dependency behavior.
- [X] T014 [US1] Implement submission, pending-owner edit, artifact revision comparison and audited review in `core/src/main/java/jenkins/plugincatalog/RequestService.java`. Allow one approval from an eligible Steward requester. Commit the second distinct current approval, missing entry and single queue intent together, honoring explicit pinning and reporting existing-policy conflicts. Preserve superseded decisions and require rejection comments.
- [X] T015 [US1] Integrate verified staging and catalog-scoped installation in `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java`, `core/src/main/java/hudson/model/UpdateCenter.java` and `core/src/main/java/hudson/PluginManager.java`. Verify trusted checksums before replacement, order required dependencies, block dependents on dependency failure, record already-installed no-ops and keep ordinary update-center paths intact.
- [X] T016 [US1] Implement the singleton execution coordinator, cron polling with persisted minute-slot deduplication, stable window snapshots, source refresh, dispatch eligibility rechecks and crash reconciliation in `core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java` and `core/src/main/java/jenkins/plugincatalog/CatalogSchedule.java`. Persist intent and pending restart before requesting one safe restart, reconcile installed bytes and loaded state after startup, preserve pending restart diagnostics, and audit windows, downloads and outcomes.
- [X] T017 [US1] Implement request list, detail, submit, edit and review handlers and Jelly views in `core/src/main/java/jenkins/plugincatalog/RequestAction.java` and `core/src/main/resources/jenkins/plugincatalog/RequestAction/index.jelly`. Display selection, dependencies, warnings, policy conflicts, attributed history and linked action status with contract access checks.
- [X] T018 [US1] Implement the full reader-visible queue and shared JSON projection in `core/src/main/java/jenkins/plugincatalog/QueueView.java`, `core/src/main/java/jenkins/plugincatalog/QueueActionView.java` and `core/src/main/resources/jenkins/plugincatalog/QueueView/index.jelly`. Whitelist fields from `specs/001-plugin-catalog/contracts/plugin-catalog.md`, including nulls for unknown values, UTC timestamps, stable statuses, sanitized provenance and advisory links.

## Phase 4 — User Story 2 — Delegate catalog maintenance (P1)

**Goal** — Administrators set entry policy and Stewards manage eligible plugin changes.

**Independent test** — Enable on a populated controller, confirm pinned seeding, apply 3.4.1 rather than 3.5 under Latest patch, then verify warning skip, rollback from backup and source fallback, and denial of administrator operations to a Steward.

- [X] T019 [P] [US2] Add policy, permissions, scheduling, disabled/resumed work, entry removal, rollback hold and restart recovery scenarios in `test/src/test/java/jenkins/plugincatalog/PluginCatalogMaintenanceTest.java`.
- [X] T020 [P] [US2] Implement administrator entry CRUD, displayed attribution and policy changes with audit in `core/src/main/java/jenkins/plugincatalog/EntryService.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly`. Invalidate queued work on removal and clear rollback hold on policy change.
- [X] T021 [P] [US2] Implement rollback candidate lookup in `core/src/main/java/jenkins/plugincatalog/RollbackResolver.java` with verified Plugin Manager backup provenance first and eligible source-advertised alternatives when the backup is unavailable. Apply warnings and integrity eligibility to rollback targets.
- [X] T022 [US2] Extend `core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java` and `core/src/main/java/jenkins/plugincatalog/QueueView.java` with audited Steward Install, Upgrade, Roll back and selected-action Roll back now, administrator Apply now and window discovery of newer eligible Latest patch and Latest versions. Reuse equivalent work with all request links, enforce the rollback hold and release it on explicit Upgrade, and share the activation coordinator across triggers.
- [X] T023 [US2] Wire policy and queue controls, rollback selection and maintenance feedback in `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/QueueView/index.jelly`.

## Phase 5 — User Story 3 — Register a private update site (P2)

**Goal** — A Steward can register, test and prioritize authenticated repositories.

**Independent test** — Register a signed private fork, verify signature/count feedback and source precedence through install and patch upgrade, then verify failed verification, deletion and token redaction.

- [X] T024 [P] [US3] Add signed repository, connection failure, ownership, ordering, conversion, fallback blocking and secret projection scenarios in `test/src/test/java/jenkins/plugincatalog/PluginCatalogPrivateSiteTest.java`.
- [X] T025 [P] [US3] Implement private-site persistence and ownership in `core/src/main/java/jenkins/plugincatalog/PrivateSite.java` and `core/src/main/java/jenkins/plugincatalog/PrivateSiteService.java` per [data-model.md](data-model.md) (`Private site.Stable ID`, `Private site.display name`, `Private site.ordered position`, `Private site.metadata URL`, `Private site.PEM trust anchor`, `Private site.encrypted token`, `Private site.token parameter`, `Private site.authorized repository destinations`, `Private site.owner`, `Private site.creation time`, `Private site.verified inventory and refresh result`). Audit mutations and apply owner/admin checks and custom-site conversion.
- [X] T026 [P] [US3] Implement proxy-aware scoped fetching and shared URL/diagnostic sanitization in `core/src/main/java/jenkins/plugincatalog/CatalogFetch.java`. Enforce destination policy for each connection and redirect, scope credentials to approved destinations and support bounded deadline/size reads for US4.
- [X] T027 [US3] Implement site-specific PEM trust and connection results in `core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java` using `core/src/main/java/hudson/model/UpdateSite.java` signature seams. Validate parsed copies, preserve ordinary site trust and the system override, and return discovered count, signature outcome or sanitized fetch failure.
- [X] T028 [US3] Integrate private inventory, ordered refresh and credential-scoped artifact staging in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java` and `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java`. Preserve legacy relative ordering and block deleted bound sources or affected higher-priority refresh failures, including uncertain membership.
- [X] T029 [US3] Add Sites handlers and localized forms in `core/src/main/java/jenkins/plugincatalog/SitesAction.java` and `core/src/main/resources/jenkins/plugincatalog/SitesAction/index.jelly`, with ordered provenance, test connection, owner/admin actions and write-only token preservation/clear controls.

## Phase 6 — User Story 4 — Request a plugin from a vendor URL (P2)

**Goal** — A reader can preview vendor metadata and archives and obtain approval bound to the selected artifact.

**Independent test** — Submit public metadata and archive URLs, select one plugin from multiple results, then exercise login, missing, timeout, oversized and blocked-destination responses. Establish independent trust, change the served bytes and confirm the approved action fails before replacement.

- [X] T030 [P] [US4] Add vendor metadata/archive, aggregate bounds, sanitized diagnostics, redirect policy and changed-artifact scenarios in `test/src/test/java/jenkins/plugincatalog/PluginCatalogVendorTest.java`.
- [X] T031 [P] [US4] Implement public HTTP(S) credential-free preview with aggregate 20-second and 5 MB bounds in `core/src/main/java/jenkins/plugincatalog/VendorPreviewService.java`, using `CatalogFetch.java`. Parse JSON/JSONP and HPI/JPI manifests as data and populate the canonical bounded diagnostic in `SourcePreview.java`.
- [X] T032 [P] [US4] Implement administrator-configured vendor trust for metadata signing and trusted checksums or independent archive SHA-256 in `core/src/main/java/jenkins/plugincatalog/VendorTrust.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogConfiguration/config.jelly`.
- [X] T033 [US4] Wire vendor selection and refresh-on-save into `core/src/main/java/jenkins/plugincatalog/RequestService.java`, `core/src/main/java/jenkins/plugincatalog/RequestAction.java` and `core/src/main/resources/jenkins/plugincatalog/RequestAction/index.jelly`. Require explicit selection for multi-plugin results, show inert diagnostics and compare refreshed evidence before preserving approvals.
- [X] T034 [US4] Enforce reviewed vendor source, version and digest alongside independent trust before staging in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java` and `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java`. Record missing trust or changed bytes on the queue and preserve the reviewed archive version for direct URLs.

## Phase 7 — User Story 5 — Verify approvals and artifact provenance (P2)

**Goal** — Auditors can inspect and export attributable, sanitized evidence.

**Independent test** — Process a request and verify queue JSON matches the UI. As an auditor, inspect all pages and export both approvals with artifact provenance. Verify terminal evidence at 399 days, prune eligibility at 400 days and record visibility after site or entry deletion.

- [X] T035 [P] [US5] Add permission, queue JSON contract, export, deletion and injected-clock retention scenarios in `test/src/test/java/jenkins/plugincatalog/PluginCatalogEvidenceTest.java`.
- [X] T036 [P] [US5] Implement terminal queue retention in `core/src/main/java/jenkins/plugincatalog/CatalogRetention.java` under the snapshot writer per [data-model.md](data-model.md) (`Queue action.queued/start/completion timestamps`, `Queue action.state/reason`). Keep audit and approval history independently addressable.
- [X] T037 [US5] Implement read-only history and permission-checked approval export in `core/src/main/java/jenkins/plugincatalog/HistoryAction.java` and `core/src/main/resources/jenkins/plugincatalog/HistoryAction/index.jelly`. Follow the approval JSON contract, preserve superseded revisions, and expose sanitized historical provenance even after deletion.
- [X] T038 [US5] Complete cross-page SystemRead and overall reader access checks in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java`, `core/src/main/java/jenkins/plugincatalog/RequestAction.java`, `core/src/main/java/jenkins/plugincatalog/SitesAction.java` and `core/src/main/java/jenkins/plugincatalog/QueueView.java`. Verify per-request export authorization, direct handler access and shared UI/JSON projection.
- [X] T039 [US5] Verify event coverage and derive request-to-installed, monthly requests, time-to-approval and rollback rate from durable timestamps and outcomes in `core/src/main/java/jenkins/plugincatalog/CatalogAudit.java` and `specs/001-plugin-catalog/quickstart.md`.

## Phase 8 — Polish and Cross-Cutting Concerns

**Goal** — Validate accessibility, operator guidance and release readiness.

- [X] T040 Review keyboard and screen-reader flows against WCAG 2.1 AA and apply Plugin Manager interaction conventions and localized text across `core/src/main/resources/jenkins/plugincatalog/`.
- [X] T041 [P] Write administrator delegation and Steward operating guides in `docs/plugin-catalog-delegation.md` and `docs/plugin-catalog-steward.md`, and signed repository setup guidance in `docs/plugin-catalog-private-sites.md` for Artifactory and Nexus.
- [X] T042 [P] Provide a reviewed entries, sites and cron configuration seam with normal validation and secret handling in `core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java`. Track companion-plugin integration and round-trip validation in `specs/001-plugin-catalog/quickstart.md` for the same release train.
- [ ] T043 Execute and record the reactor, restart, browser and design-partner acceptance checks in `specs/001-plugin-catalog/quickstart.md`. Measure under-one-business-day median request-to-install, zero administrator interventions after setup, approval and warning outcomes, 40 actions through restart in under 15 minutes under the stated build conditions, preview bounds, evidence traceability, at least 90% first-attempt usability and before/after administrator holder counts. Coordinate the 16 March 2027 weekly, April production pilot and June LTS targets.

## Dependencies and Execution Order

- Setup (T001–T002) → Foundation (T003–T009) → US1 (T010–T018).
- US1 → US2 (T019–T023) for manual and policy-driven actions. US1 supplies the baseline registered-source install path.
- US1 → US3 (T024–T029) for private registration and execution. Integrate with US2 for automatic private patch upgrades.
- US1 + US3 fetch path (T026) → US4 (T030–T034). US4 may use public vendor fixtures without private-site registration.
- US1 → US5 (T035–T039) for queue, approval and historical evidence. Run T038 after the Sites route is available.
- Complete the story increments before final release acceptance (T043). Order T040 and T042 after story edits to their shared resources.

## Parallel Execution Examples

| Story | Work that can run in parallel | Integration order |
|---|---|---|
| US1 | T010, T011 and T012 after foundation. | Resolve candidates before review and staging. Connect staged installation to the coordinator before validating the full workflow. |
| US2 | T019, T020 and T021 after US1. | Integrate entry and rollback services into execution, then wire the controls. |
| US3 | T024, T025 and T026 after US1. | Add site-specific verification before resolver and installer integration. Wire site forms after the service. |
| US4 | T030, T031 and T032 once shared fetch is available. | Wire preview and trust into request and execution paths before acceptance. |
| US5 | T035 and T036 after US1. | Wire history and export before cross-page access checks and event coverage verification. |

T004 and T005 can overlap snapshot work in T003. T041 and T042 can run in parallel once their story prerequisites are ready. Coordinate shared edits to the request service, resolver, installer, configuration and queue views in dependency order.

## Implementation Strategy

1. Deliver setup, foundation and US1 as the MVP. Verify that one registered-source request passes two attributable approvals and reaches Installed after safe restart.
2. Deliver US2 for delegated maintenance, then US3 and US4 for additional sources, validating each story with its own fixture.
3. Deliver US5 for historical evidence, then run cross-cutting and release acceptance against the integrated controller.
