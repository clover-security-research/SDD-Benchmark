---
description: "Implementation tasks for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input** · [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/plugin-catalog.md), and [validation guide](quickstart.md).

**Format** · `- [ ] TNNN [P?] [USn?] Action with file path`. A [P] task can run alongside the peer identified below after its prerequisites are met. Data-model citations use the entity and field wording from the model table.

## Phase 1 · Setup

- [X] T001 Establish the catalog package and extension entry point in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` using the existing Security-category GlobalConfiguration and Maven core module. Establish localized configuration resources in `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/config.jelly.`

## Phase 2 · Foundational

**Purpose** · Share access, persistence, trusted resolution and minimum action execution across stories. Put the minimum scheduled install and outcome projection here so US1 can reach Installed with initial administrator configuration.

- [X] T002 [P] Define Plugins/Install, administrator implication, authenticated actor helpers and read/mutation checks in `core/src/main/java/jenkins/plugincatalog/CatalogPermissions.java.` Ensure Overall/Manage grants no install permission and SystemRead alone grants only reads.
- [X] T003 [P] Implement immutable versioned state, serialized per-controller transactions and XmlFile atomic replacement before publishing snapshots in `core/src/main/java/jenkins/plugincatalog/CatalogState.java` and `core/src/main/java/jenkins/plugincatalog/CatalogStore.java.` Persist configuration and append audit events transactionally per [data-model.md](data-model.md), `Controller configuration.Schema version`, `Controller configuration.enabled`, `Controller configuration.initialized flags`, `Controller configuration.cron`, `Controller configuration.destination rules`, `Controller configuration.next request sequence`, `Audit event.Event ID`, `Audit event.event kind`, `Audit event.actor`, `Audit event.timestamp`, `Audit event.object references`, and `Audit event.sanitized outcome and relevant source/decision snapshots`.
- [X] T004 [P] Implement reusable proxy-aware destination validation and transport in `core/src/main/java/jenkins/plugincatalog/CatalogTransport.java` and credential-free URL and diagnostics projection in `core/src/main/java/jenkins/plugincatalog/CatalogRedaction.java.` Enforce administrator destination rules on outbound requests, redirects and connections, origin-bound credentials, aggregate preview deadline/read limits and bounded diagnostic reads per the preview contract.
- [X] T005 [P] Implement shared catalog-policy evaluation and entry shape in `core/src/main/java/jenkins/plugincatalog/CatalogEntry.java` using Jenkins VersionNumber and a fixed release line. Apply [data-model.md](data-model.md) to `Catalog entry.Plugin ID`, `Catalog entry.generation`, `Catalog entry.policy`, `Catalog entry.exact pin`, `Catalog entry.fixed major.minor line`, `Catalog entry.notes`, `Catalog entry.admitted by and at`, `Catalog entry.optional request ID`, and `Catalog entry.rollback hold`. Support the pinned fallback for versions without a recognized line.
- [X] T006 [P] Define durable actions, runs, state transitions and recovery checkpoints in `core/src/main/java/jenkins/plugincatalog/CatalogAction.java` and `core/src/main/java/jenkins/plugincatalog/MaintenanceRun.java` per [data-model.md](data-model.md), covering `Queue action.Action ID`, `Queue action.type`, `Queue action.plugin ID`, `Queue action.entry generation`, `Queue action.resolved version`, `Queue action.source/provenance snapshot`, `Queue action.sanitized download URL`, `Queue action.SHA-256`, `Queue action.actor`, `Queue action.optional request and run IDs`, `Queue action.state`, `Queue action.timestamps`, `Queue action.reason`, `Queue action.advisory URL`, `Maintenance run.Run ID`, `Maintenance run.trigger`, `Maintenance run.actor`, `Maintenance run.cron zone`, `Maintenance run.action IDs`, `Maintenance run.start/end timestamps`, `Maintenance run.durable execution checkpoint`, and `Maintenance run.restart outcome`.
- [X] T007 Implement the atomic first-enable pin import, retained-state re-enable, disabled processing gate, validated cron and destination settings and initial admin configuration UI in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/config.jelly.` Bind enabled state, schedule and destinations through the configuration extension.
- [X] T008 [P] Implement catalog-only root dispatch and a SystemRead gate scoped to catalog routes in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly.` Require explicit ACLs on child routes and POST with Jenkins crumbs on mutations, while preserving legacy Plugin Manager and global dispatch behavior.
- [X] T009 Implement verified inventory refresh and selection in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java` and `core/src/main/java/hudson/model/UpdateSite.java` using CatalogTransport and existing signature trust/override. Accept signed catalogVersions records per contract, reject conflicts, pick the first listing before version filtering for roots and dependencies, and report unresolved precedence after failed refresh.
- [X] T010 Implement dependency planning and preflight in `core/src/main/java/jenkins/plugincatalog/CatalogInstallPlan.java` from verified inventory. Validate core and required constraints, detect cycles, check active warnings for each selected artifact regardless of UI dismissal, deduplicate compatible dependency work and isolate blocked graphs.
- [X] T011 Implement preflighted Update Center staging, digest verification and guarded replacement through `core/src/main/java/hudson/model/UpdateCenter.java` and `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java.` Record parent attribution, verified provenance, download INFO evidence, committed artifact identity and distinct failures. Recheck enablement, generation and warning eligibility before replacement.
- [X] T012 Implement the durable single-run claim, queue processing, dependency-first application and persistence of blocked or failed dependent outcomes in `core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java.` Keep independent graphs runnable, recheck eligibility, retain human attribution, checkpoint refresh/staging/replacement, and reconcile interrupted work and backup identities before retry.
- [X] T013 Connect Jenkins cron in controller time and Apply now to the shared runner in `core/src/main/java/jenkins/plugincatalog/CatalogSchedule.java` and `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java.` Record System for scheduled triggers and use Jenkins safeRestart after changes; persist request, cancellation, unsupported/failure and confirmed startup separately. Leave unscheduled work queued.
- [X] T014 Provide the shared read-only queue projection in `core/src/main/java/jenkins/plugincatalog/CatalogQueueAction.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogQueueAction/index.jelly.` Mount the read-only queue child in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` and publish the contract's page and JSON feed, credential-free fields, advisory links and timestamps, with request links subject to their own ACLs. Keep queue reads available while disabled.

## Phase 3 · User Story 1 — Request and approve a plugin (P1)

**Goal** · A requester and two eligible reviewers can complete a registered-site request through verified installation.

**Independent test** · Configure a near-term window and request an unwarned plugin with a required dependency. Approve once, edit justification, then approve as a second Steward. Replay the approval and verify one admission and one install. Verify a material edit needs new approvals, a rejection needs a comment, and the request reaches Installed after reconciliation.

- [X] T015 [P] [US1] Define request and immutable candidate records and editorial/material revision comparison in `core/src/main/java/jenkins/plugincatalog/PluginRequest.java` and `core/src/main/java/jenkins/plugincatalog/CandidateRevision.java.` Apply [data-model.md](data-model.md) to `Plugin request.Sequential ID`, `Plugin request.requester`, `Plugin request.optional team attribution`, `Plugin request.pin preference`, `Plugin request.justification`, `Plugin request.selected candidate revision`, `Plugin request.edit and review history`, `Plugin request.status`, `Candidate revision.Plugin ID`, `Candidate revision.resolved version`, `Candidate revision.required core`, `Candidate revision.required dependency constraints`, `Candidate revision.artifact size if known`, `Candidate revision.source site or protected original locator`, `Candidate revision.sanitized locator`, `Candidate revision.approved digest/evidence reference`, and `Candidate revision.preview outcome`.
- [X] T016 [P] [US1] Define review decisions and revision-scoped identity keys in `core/src/main/java/jenkins/plugincatalog/ReviewDecision.java` per [data-model.md](data-model.md), `Review decision.Request and revision IDs`, `Review decision.reviewer ID`, `Review decision.approval or rejection`, `Review decision.comment`, and `Review decision.timestamp`.
- [X] T017 [US1] Implement registered-site candidate selection and request filing/editing in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java.` Support exact requested versions and team filing, retain edit snapshots, show active warnings, reject stale submissions and compare revisions after network resolution.
- [X] T018 [US1] Implement review, rejection and atomic second-approval admission in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java.` Recheck reviewer eligibility and current revision, deduplicate retries/races, preserve historical approvals, retain existing entry policy, explain incompatible requests and queue the exact approved install once.
- [X] T019 [US1] Wire verified observed installation and failed/skipped outcomes back to requests and audit in `core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java` and `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java.` Preserve the approved source and artifact identity across restart and link the request to its action.
- [X] T020 [US1] Implement request list, detail, filing, editing and review routes and views in `core/src/main/java/jenkins/plugincatalog/CatalogRequestAction.java`, `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java`, `core/src/main/resources/jenkins/plugincatalog/CatalogRequestAction/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/CatalogRequestAction/request.jelly.` Apply per-request ACLs, hide unavailable controls, prevent caching, and expose candidate, warnings, history and status.

## Phase 4 · User Story 2 — Run and maintain a curated catalog (P1)

**Goal** · Administrators curate entries and Stewards queue maintenance without filing requests.

**Independent test** · Enable on a controller with a preinstalled plugin and verify its pin survives disable/re-enable. Set Latest patch to 3.4, publish 3.4.1 and 3.5, and verify 3.4.1 applies and build drain precedes restart. Verify a warned dependency produces a skip and advisory while independent work proceeds.

- [X] T021 [P] [US2] Implement entry add/edit/remove transactions, audit and generation changes in `core/src/main/java/jenkins/plugincatalog/CatalogEntries.java.` Keep installed bytes, cancel unstarted work for removed generations and clear hold on policy change.
- [X] T022 [P] [US2] Implement the recurring policy-based upgrade planner in `core/src/main/java/jenkins/plugincatalog/CatalogUpgradePlanner.java` using verified inventory. Honor Pinned, Latest patch, Latest and rollback hold; avoid automatic reinstall or downgrade.
- [X] T023 [US2] Integrate recurring planning into refreshed maintenance batches in `core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java` and implement authorized Install and Upgrade submissions in `core/src/main/java/jenkins/plugincatalog/CatalogCommands.java.` Capture action provenance and show waiting behavior with no schedule.
- [X] T024 [US2] Wire entry administration through Security and delegated controls through the catalog in `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java`, `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java`, `core/src/main/resources/jenkins/plugincatalog/PluginCatalogConfiguration/config.jelly` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly.` Show the fixed patch line and actionable validation and queueing outcomes.

## Phase 5 · User Story 3 — Publish and use private plugins (P2)

**Goal** · Stewards can manage their signed sources and affect root and dependency precedence.

**Independent test** · Register two signed sites that share an ID with the project site, check signature and plugin count, move a site as owner, and verify precedence for roots and dependencies. Verify another Steward cannot modify it and removal preserves installed plugins.

- [X] T025 [P] [US3] Implement private-site records and owner/admin mutations, audited reordering and legacy conversion in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java` and `core/src/main/java/jenkins/plugincatalog/PrivateSite.java` per [data-model.md](data-model.md), `Private site.Stable site ID`, `Private site.display name`, `Private site.metadata URL`, `Private site.PEM certificate`, `Private site.encrypted access token`, `Private site.query parameter name`, `Private site.owner`, `Private site.created timestamp`, and `Private site.precedence`. Preserve converted site IDs and historical references, and support keep/replace/clear secret binding.
- [X] T026 [P] [US3] Implement read/write-only site form controls and localization in `core/src/main/resources/jenkins/plugincatalog/CatalogSiteAction/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/CatalogSiteAction/Messages.properties` using the site contract and write-only credential inputs.
- [X] T027 [US3] Integrate per-site PEM trust, credential injection and effective site ordering in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java` and `core/src/main/java/hudson/model/UpdateSite.java`. Preserve existing site order and legacy access, and use effective precedence for dependency selection.
- [X] T028 [US3] Add site routes and sanitized test-connection results in `core/src/main/java/jenkins/plugincatalog/CatalogSiteAction.java` and `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java.` Enforce permissions on direct access and bind ordered site definitions through `core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java.`

## Phase 6 · User Story 4 — Request from a vendor URL (P2)

**Goal** · Requesters can preview a permitted vendor source and submit a reviewed candidate.

**Independent test** · Preview signed plain and wrapped metadata and a direct archive, select one plugin from a multi-plugin response, and edit to a login-page URL. Verify safe diagnostics, transport limits and the evidence requirement before installation.

- [X] T029 [P] [US4] Implement vendor preview and trusted-evidence handling in `core/src/main/java/jenkins/plugincatalog/CatalogVendorPreview.java` using CatalogTransport. Parse plain/wrapped metadata and read bounded HPI/JPI manifest data, expose allowed candidate fields, redact and escape diagnostic output at the rendering boundary, and enforce the approved bytes and independently trusted evidence boundary.
- [X] T030 [P] [US4] Implement URL preview, candidate picker and correction UI in `core/src/main/resources/jenkins/plugincatalog/CatalogRequestAction/vendorPreview.jelly` and `core/src/main/resources/jenkins/plugincatalog/CatalogRequestAction/Messages.properties` using the preview contract.
- [X] T031 [US4] Wire filing and editing previews, stale revision handling and candidate selection in `core/src/main/java/jenkins/plugincatalog/CatalogRequestAction.java`, `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogRequestAction/request.jelly.` Keep reviewed locators protected and credential-free in output, and prevent failed or unverified previews from authorizing an install.
- [X] T032 [US4] Bind vendor actions to approved artifact evidence in `core/src/main/java/jenkins/plugincatalog/CatalogInstallPlan.java` and `core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java.` Revalidate the exact approved artifact on execution and permit subsequent automatic updates only through eligible trusted inventory.

## Phase 7 · User Story 5 — Recover from an upgrade and review history (P2)

**Goal** · A Steward can restore an eligible prior version and an auditor can trace actions, runs and approvals.

**Independent test** · Upgrade and roll back a fixture with a retained backup, confirm safe restart and hold, and exercise missing and warned candidates. As a SystemRead-only auditor, compare history, queue JSON and approval CSV, then verify queue retention around 400 days and continued access to the approval trail.

- [X] T033 [P] [US5] Implement verified rollback candidate selection in `core/src/main/java/jenkins/plugincatalog/CatalogRollback.java.` Validate backup manifest and digest against trusted installed provenance, allow an eligible site fallback when the prior version is unavailable, and apply dependency, warning and compatibility checks.
- [X] T034 [P] [US5] Implement read-only approval CSV in `core/src/main/java/jenkins/plugincatalog/CatalogApprovalExport.java` with explicit ACL, cache protection, historical revision rows and spreadsheet-safe field escaping as specified in the interface contract.
- [X] T035 [P] [US5] Implement audit/run projections and views in `core/src/main/java/jenkins/plugincatalog/CatalogHistoryAction.java` and `core/src/main/resources/jenkins/plugincatalog/CatalogHistoryAction/index.jelly.` Show sanitized actor, linked objects, provenance and outcomes with scheduled timestamps in controller time.
- [X] T036 [US5] Integrate queued and immediate rollback through `core/src/main/java/jenkins/plugincatalog/CatalogCommands.java` and `core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java` using the shared run claim, commit the hold on verified restoration, and preserve recovery and restart outcomes.
- [X] T037 [US5] Wire rollback controls, history routes and approval export in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java`, `core/src/main/java/jenkins/plugincatalog/CatalogRequestAction.java`, `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly` and `core/src/main/resources/jenkins/plugincatalog/CatalogRequestAction/request.jelly.` Apply child ACLs and authorized link visibility.
- [X] T038 [US5] Add clock-driven terminal queue pruning in `core/src/main/java/jenkins/plugincatalog/CatalogRetention.java` using [data-model.md](data-model.md) `Queue action.timestamps` and `Queue action.state` to apply terminal retention from completion. Preserve request decisions, approval export and audit independently of queue rows.

## Phase 8 · Polish and cross-cutting concerns

- [X] T039 [P] Write delegation and Steward guides in `docs/plugin-catalog-delegation.md` and `docs/plugin-catalog-steward.md`, covering ACLs, scheduling, troubleshooting and recovery.
- [X] T040 [P] Write signed metadata, credential and version inventory setup for Artifactory and Nexus in `docs/plugin-catalog-private-sites.md`.
- [ ] T041 [P] Document the configuration binding and verify companion JCasC round-trip and export confidentiality with the companion release. Record the dependency and March 2027 weekly, April partner rollout and June LTS targets in `docs/plugin-catalog-release.md`.
- [X] T042 [P] Document design-partner collection for request-to-installed business time, monthly volume, second-approval latency, rollback rate and baseline/follow-up administrator counts in `docs/plugin-catalog-measurement.md`. Derive timestamps from catalog records, collect counts from partner authorization data, and record the 40-action performance and drain scenario from quickstart.
- [ ] T043 Run the applicable controller scenarios in `specs/001-plugin-catalog-requests/quickstart.md` and record results and partner-dependent measurements in `docs/plugin-catalog-release.md`. Check legacy Plugin Manager, JDK 21/25 builds, restart and interruption recovery, secret-free projections and WCAG 2.1 AA keyboard, focus, labels, errors and contrast across the affected Jelly views under `core/src/main/resources/jenkins/plugincatalog/`.

Site and request views use Jenkins per-view localization bundles. A `Messages.properties` file inside a view directory generates a Java package that clashes with the action class name.

See the [release validation record](../../docs/plugin-catalog-release.md) for the checks completed locally and the remaining companion, accessibility, and partner verification.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US4
                   → US2 → US5
                   → US3
US1 → US5 approval export and full auditor scenario
All selected stories → Release validation
```

- US1 and US2 can start after the foundation. US1's baseline journey uses registered inventory and queued execution without curated automatic upgrades. US2 can be verified with administrator-created entries and no requests.
- US3 can start after the foundation. Its end-to-end precedence check uses the shared resolver; test private dependency installation through the shared runner.
- US4 builds on US1's request and review flow. US5 end-to-end validation uses an upgrade from US2 and historical decisions from US1.
- Sequence edits to shared configuration, routing, resolver and maintenance files across phases. Within the foundation, state, ACLs and transport can start together after setup. Complete entry and action models before wiring the runner; complete resolver, dependency planning and installation before enabling runner triggers.

## Parallel execution examples

- US1 · Define request/candidate records and review decisions together, then implement the transaction.
- US2 · Implement entry administration and recurring upgrade selection together before integrating the runner.
- US3 · Build site records and forms together against the site contract, then integrate routes and verified inventory.
- US4 · Build vendor preview parsing and its Jelly component together, then wire the request flow.
- US5 · Build rollback selection, CSV export and audit/run views together before wiring workflows.
- Polish · Draft delegation, private-site and measurement guides while arranging companion validation. Finish release validation after its documentation and all relevant story work.

## Implementation strategy

1. Deliver setup, foundation and US1 as the MVP. Verify the registered-site request through confirmed installation with no administrator action after configuration.
2. Add US2 for independent curated maintenance, then US3 for managed signed sources and US4 for reviewed vendor sources.
3. Add US5 for rollback and audit workflows. Complete release validation and record design-partner outcomes as those environments become available.
