---
description: "Implementation tasks for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [catalog contract](contracts/catalog.md), [source contract](contracts/sources.md) and [quickstart](quickstart.md).

Paths are repository-relative. Each field list following a data-model link refers to that record's canonical fields and constraints. Within each phase, write the listed tests first and confirm they expose the missing behavior. Parallel groups are listed below.

## Phase 1: Setup

Prepare the existing Maven reactor and repeatable controller fixtures.

- [X] T001 Verify the quickstart build from `pom.xml` on supported JDKs 21 and 25 and confirm focused core and harness test discovery.
- [X] T002 Create reusable fixture sites, signed release inventories, archives, proxy recorder, role assignments and controllable clock in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogFixtures.java` using the versions and principals in the quickstart.

## Phase 2: Foundational prerequisites

Establish activation, persistence, authorization and network boundaries shared by every story.

- [X] T003 [P] Implement versioned XmlFile snapshots in `core/src/main/java/jenkins/model/plugincatalog/CatalogStore.java` with a controller lock, monotonic request counter, durable operation keys, validation before atomic save and publication only after success.
- [X] T004 [P] Define Plugins/Install implied by Administer, independent of Manage, and shared read, SystemRead, owner and command guards in `core/src/main/java/jenkins/model/plugincatalog/CatalogPermissions.java`. Keep legacy install, uninstall and upload permissions intact.
- [X] T005 [P] Build the shared controller-proxy transport in `core/src/main/java/jenkins/model/plugincatalog/CatalogTransport.java` per the source contract. Authorize actual destinations and addresses at every connection and redirect, enforce origin/path scope for HTTPS credentials, and redact secrets in URLs, errors and response diagnostics.
- [X] T006 Append audit events in the mutation transaction and replay by event ID and durable cursor into a dedicated audit log and Java logger in `core/src/main/java/jenkins/model/plugincatalog/CatalogAudit.java`. Apply [data-model.md](data-model.md) definitions for `Audit event.sequence`, `Audit event.UTC time`, `Audit event.actor`, `Audit event.operation`, `Audit event.subject IDs`, `Audit event.revision`, `Audit event.credential-free changes and outcome`.
- [X] T007 Implement the administrator Security toggle and destination allowlist in `core/src/main/java/jenkins/model/plugincatalog/CatalogSecurityConfiguration.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogSecurityConfiguration/config.jelly`. Commit first-enable seeding with its marker, including disabled wrappers. Suspend dispatch and mutation on disable; retain all state. Apply [data-model.md](data-model.md) definitions for `Configuration.singleton`, `Configuration.enabled`, `Configuration.seeded`, `Configuration.cron expression`, `Configuration.last claimed schedule minute`, `Configuration.effective order of site IDs`. Apply [data-model.md](data-model.md) definitions for `Entry.plugin ID`, `Entry.policy`, `Entry.anchor version`, `Entry.notes`, `Entry.createdAt`, `Entry.creator`, `Entry.optional originating request`, `Entry.modification generation`.
- [X] T008 Register `/plugin-catalog/` and Manage Jenkins navigation in `core/src/main/java/jenkins/model/plugincatalog/CatalogAction.java` and `core/src/main/java/jenkins/model/plugincatalog/CatalogManagementLink.java`, with a Plugin Manager link in `core/src/main/resources/hudson/PluginManager/sidepanel.jelly`. Hide disabled navigation. Apply read guards, POST/crumb mutation routing, field errors, stale conflicts and idempotent retries per catalog contract.

## Phase 3: US1 — Get a plugin at the next window (P1, MVP)

**Independent test** — File for pipeline-graph-view 3.4, obtain two distinct votes, restart with an empty schedule, then run a scheduled window with an active build. Verify one linked installation and an active plugin after build drain and restart.

- [X] T009 [P] [US1] Cover filing, duplicate decisions, rejection and atomic approval under concurrency in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogRequestTest.java`.
- [X] T010 [P] [US1] Cover queue page/JSON parity, authorization, ordering, nulls and redaction per catalog contract in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogQueueTest.java`.
- [X] T011 [P] [US1] Cover scheduled, overlapping and interrupted runs, failed dependencies, checksums, new advisories and safe restart across persistent Jenkins sessions in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogWindowTest.java`.
- [X] T012 [US1] Parse refreshed project and registered site inventories in `core/src/main/java/jenkins/model/plugincatalog/CatalogInventory.java` per sources.md, including signed pluginVersions, relative URLs, duplicate validation, exact identity and first-listing precedence. Record refresh failures and block ambiguous selection.
- [X] T013 [US1] Implement policy resolution and dependency-first planning in `core/src/main/java/jenkins/model/plugincatalog/CatalogResolver.java`. Include required implied dependencies, merge minimums across parents, honor existing entry constraints, detect cycles and block parents of failed prerequisites. Use compatible VersionNumber ordering and numeric patch lines with vendor suffixes.
- [X] T014 [US1] Implement single-plugin filing, durable registered-site preview and pending revisions in `core/src/main/java/jenkins/model/plugincatalog/CatalogRequests.java`. Validate justification and identify the candidate, effective policy/version, dependencies and warnings before a decision. Apply [data-model.md](data-model.md) definitions for `Request.sequential number`, `Request.requester`, `Request.createdAt`, `Request.current revision`, `Request.pending/approved/rejected`, `Request.decision time`, `Request.entry and action links`. Apply [data-model.md](data-model.md) definitions for `Revision.request + sequence`, `Revision.editor`, `Revision.time`, `Revision.changed fields`, `Revision.justification`, `Revision.requested version/policy`, `Revision.site or reviewed URL reference`, `Revision.preview snapshot or diagnostic`.
- [X] T015 [US1] Implement guarded approve/reject commands in `core/src/main/java/jenkins/model/plugincatalog/CatalogDecisions.java`. Revalidate revision and candidate inside the transaction, reuse existing policy or create patch/pin entry, require explicit pin for ambiguous anchors, and atomically persist the qualifying vote, entry, action and audit links. Apply [data-model.md](data-model.md) definitions for `Decision.request + reviewer ID`, `Decision.approve/reject`, `Decision.revision reviewed`, `Decision.time`, `Decision.comment`.
- [X] T016 [US1] Implement durable, retry-safe action transitions and evidence in `core/src/main/java/jenkins/model/plugincatalog/CatalogQueue.java`, including already-satisfied targets, failed prerequisites and checks against original entry identity. Apply [data-model.md](data-model.md) definitions for `Action.stable ID`, `Action.kind`, `Action.plugin`, `Action.policy generation`, `Action.source reference`, `Action.resolved version`, `Action.sanitized artifact URL`, `Action.SHA-256`, `Action.actor`, `Action.executor`, `Action.entry/request/window/dependency links`, `Action.timestamps`, `Action.advisory and result`.
- [X] T017 [US1] Implement controller-zone CronTabList scheduling, admin schedule and Apply now commands in `core/src/main/java/jenkins/model/plugincatalog/CatalogWindow.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/maintenance.jelly`. Claim due actions once, refresh all sites, freeze inputs and coalesce overlapping triggers. Audit window start and finish. Apply [data-model.md](data-model.md) definitions for `Window.ID`, `Window.scheduled slot or immediate trigger`, `Window.trigger actor`, `Window.executor`, `Window.start`, `Window.drain start/end`, `Window.restart intent`, `Window.availability time`, `Window.action IDs and summary`.
- [X] T018 [US1] Integrate single-artifact staging in `core/src/main/java/hudson/model/UpdateCenter.java` and `core/src/main/java/jenkins/model/plugincatalog/CatalogInstaller.java`. Recheck enablement, entry generation, site, compatibility and active warnings for every target immediately before application. Record advisory and “Skipped — security warning” for blocked work. Use existing checksum and backup rules, persist intent and SHA-256 before replacement, disable dynamic loading, and log sanitized download identity.
- [X] T019 [US1] Implement build drain, one safe restart per changed window and startup reconciliation in `core/src/main/java/jenkins/model/plugincatalog/CatalogRecovery.java`. Compare disk digest and active wrapper before success, resume only known untouched work, expose restart failures and ambiguous outcomes, and skip restart for unchanged runs.
- [X] T020 [US1] Wire filing, review and status into `core/src/main/java/jenkins/model/plugincatalog/CatalogAction.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/request.jelly` with localized controls, revision checks, stable links and decision feedback.
- [X] T021 [US1] Expose the same guarded, sanitized actions projection to `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/queue.jelly` and `/plugin-catalog/queue/api/json` in `core/src/main/java/jenkins/model/plugincatalog/CatalogQueueAction.java`, implementing every field and sort rule in contracts/catalog.md.

## Phase 4: US2 — Delegate work on an existing controller (P1)

**Independent test** — Enable twice around a policy edit, try direct operations as administrator and Steward, then publish 3.4.1 and 3.5 against a 3.4 patch line. Verify only 3.4.1 is applied.

- [X] T022 [P] [US2] Exercise first-enable pinning, reactivation, direct permission denials, removed/recreated entries and scheduled tracking in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogDelegationTest.java`.
- [X] T023 [P] [US2] Cover pin, patch and Latest selection, incompatible maxima and ambiguous anchors in `core/src/test/java/jenkins/model/plugincatalog/PluginCatalogPolicyTest.java`.
- [X] T024 [US2] Implement administrator entry CRUD and Steward catalog-bound install/upgrade commands in `core/src/main/java/jenkins/model/plugincatalog/CatalogEntries.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/entries.jelly`, with generation checks, notes, provenance and audit. Removal leaves installed plugins intact.
- [X] T025 [US2] Add per-window evaluation of every tracking entry in `core/src/main/java/jenkins/model/plugincatalog/CatalogWindow.java`, deduplicating automatic and queued actions, preserving initiating identity and blocking outstanding actions after entry removal.

## Phase 5: US3 — Publish an internal build (P1)

**Independent test** — Test the certificate and token, install git 5.7.0-nw3 from the higher-priority site and publish 5.7.1-nw1. Confirm the next window selects the private patch.

- [X] T026 [P] [US3] Exercise private signing, project/mirror trust, signature setting, scoped token and proxy use in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogPrivateSourceTest.java`.
- [X] T027 [P] [US3] Exercise site management, owner-only moves, conversion, removal and retained historical identity in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogSitesTest.java`.
- [X] T028 [US3] Implement ordered private registrations, in-place legacy conversion and owner/admin CRUD in `core/src/main/java/jenkins/model/plugincatalog/CatalogSites.java`. Support explicit keep/replace/clear for Secret and audit reorder; invalidate pending references on removal. Apply [data-model.md](data-model.md) definitions for `Site.stable ID`, `Site.display name`, `Site.owner`, `Site.createdAt`, `Site.metadata URL`, `Site.PEM trust anchor`, `Site.encrypted optional token`, `Site.parameter name`, `Site.legacy site reference`.
- [X] T029 [US3] Integrate fresh Test connection and private metadata verification in `core/src/main/java/jenkins/model/plugincatalog/CatalogPrivateSite.java` with UpdateSite's site-specific validator and existing signature setting. Return signature state, unique count or bounded reason. Feed verified records into preview and window inventory without changing global trust.
- [X] T030 [US3] Expose Sites forms, test results and order controls in `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/sites.jelly` and `src/main/js/plugin-manager-ui.js`. Use existing sortable behavior, keyboard moves and live announcements. Show only credential configuration status.

## Phase 6: US4 — Request a vendor plugin (P2)

**Independent test** — File a landing page, edit to an archive, then select one plugin from wrapped metadata. Verify bounded inert diagnostics and the reviewed identity on execution.

- [X] T031 [P] [US4] Cover vendor response formats, timeout, size limits, redirect restrictions and proxy in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogVendorPreviewTest.java`.
- [X] T032 [P] [US4] Cover changed vendor content, published checksums and reviewed-source execution in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogVendorInstallTest.java`.
- [X] T033 [US4] Implement bounded async preview in `core/src/main/java/jenkins/model/plugincatalog/CatalogVendorPreview.java` per sources.md: parse bare/wrapped indexes and archive manifests as data, require one selection, bound decompression and concurrency, enforce aggregate 20-second/5 MB limits, and retain safe status/type/2 KiB diagnostics or identity, release metadata, size and digests.
- [X] T034 [US4] Wire author-only pending source edits and revision-specific preview completion through `core/src/main/java/jenkins/model/plugincatalog/CatalogRequests.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/request.jelly`. Keep failed previews editable, discard stale completions and block unidentified candidates.
- [X] T035 [US4] Use the reviewed vendor source and compare artifact identity and reviewed digest before staging in `core/src/main/java/jenkins/model/plugincatalog/CatalogInstaller.java`. Require fresh review on mismatch.

## Phase 7: US5 — Document two sign-offs (P2)

**Independent test** — Have the requester sign, edit and sign again, then obtain a different Steward's vote. Export one history as SystemRead and correlate both reviewed revisions and times to the installation.

- [X] T036 [P] [US5] Cover revision retention, reviewer attribution, stale submissions and requester-only pending edits in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogRevisionTest.java`.
- [X] T037 [P] [US5] Cover sanitized JSON history, linked terminal outcome, read-only SystemRead pages and unauthorized export denial in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogExportTest.java`.
- [X] T038 [US5] Complete pending plugin, version, source and justification edits in `core/src/main/java/jenkins/model/plugincatalog/CatalogRequests.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/request.jelly`. Retain votes through edits and display dated changes against each reviewer's observed revision.
- [X] T039 [US5] Provide guarded per-request JSON export and audit history in `core/src/main/java/jenkins/model/plugincatalog/CatalogHistory.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/history.jelly`, including decisions, comments, edits, reviewed revisions, action reference and durable result after queue pruning.

## Phase 8: US6 — Recover from a bad upgrade (P2)

**Independent test** — Restore a backup immediately, then schedule a still-listed version on a fixture without a backup. Verify loaded versions after restart, attributable results and ordinary policy evaluation next window.

- [X] T040 [P] [US6] Exercise immediate backup restore, unrelated queued work, missing backup and scheduled listed-version restore in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogRollbackTest.java`.
- [X] T041 [P] [US6] Cover one-use exception, policy resumption and warned or incompatible rollback targets in `core/src/test/java/jenkins/model/plugincatalog/PluginCatalogRollbackPolicyTest.java`.
- [X] T042 [US6] Implement membership-checked backup inspection and eligible site-listed recovery selection in `core/src/main/java/jenkins/model/plugincatalog/CatalogRollback.java` and `core/src/main/resources/jenkins/model/plugincatalog/CatalogAction/rollback.jelly`. Present continuing policy and both timing choices; submit an attributable one-action exception.
- [X] T043 [US6] Integrate rollback with `core/src/main/java/jenkins/model/plugincatalog/CatalogWindow.java` and `core/src/main/java/jenkins/model/plugincatalog/CatalogInstaller.java`. Limit immediate claims to selected recovery and prerequisites, suppress same-run tracking for the target, and reuse integrity, warning, dependency, restart and reconciliation checks for backups and site downloads.

## Phase 9: Polish and cross-cutting concerns

Verify evidence retention, accessibility, measured outcomes and rollout readiness across the completed stories.

- [X] T044 [P] Implement archive-before-prune at 400 days from completion in `core/src/main/java/jenkins/model/plugincatalog/CatalogRetention.java`. Verify boundary times, retained summaries and survival of pending, running and restart evidence in `test/src/test/java/jenkins/model/plugincatalog/PluginCatalogRetentionTest.java`.
- [X] T045 [P] Derive monthly volumes, approval and installed latencies and completed-rollback rate in `core/src/main/java/jenkins/model/plugincatalog/CatalogReports.java`. Include time zone, denominator, failures and pending counts. Use partner business calendars for median filing-to-install time.
- [X] T046 Run the browser journeys in `specs/001-plugin-catalog/quickstart.md`, checking WCAG 2.1 AA keyboard access, focus, labels, contrast, reading order and announcements. Resolve presentation and localization gaps in the affected Jelly views and `core/src/main/resources/jenkins/model/plugincatalog/Messages.properties`.
- [ ] T047 Run the focused Maven suites and all acceptance scenarios in `specs/001-plugin-catalog/quickstart.md`. Capture 40-action time through availability including build drain, loaded versions, advisory outcomes, zero-admin request flow, median business time and partner-supplied before/after administrator counts; distinguish fixture results from partner measurements.
- [ ] T048 Prepare delegation, Steward, Artifactory and Nexus guidance and companion configuration-as-code handoff for entries, sites and schedule in `docs/plugin-catalog.adoc`; coordinate March 2027 weekly and June 2027 LTS deliverables.

## Dependencies and parallel execution

Setup → foundation → US1. The MVP supplies the request, queue and window used by the other stories. US2 adds tracking to that window. US3 uses US2 tracking for its second private release. US4 extends US1 filing and staging. US5 extends US1 revisions and consumes US4's URL edit path for full source history. US6 uses US2 tracking for policy resumption. Run polish after all six stories.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | T009, T010 and T011 cover distinct request, API and window contracts. |
| US2 | T022 and T023 exercise controller delegation and pure policy selection separately. |
| US3 | T026 and T027 cover transport trust and site ownership separately. |
| US4 | T031 and T032 cover preview and execution separately. |
| US5 | T036 and T037 cover edits and export separately. |
| US6 | T040 and T041 cover rollback lifecycle and policy separately. |

Within the foundation, T003–T005 work in separate files. Serialize changes to shared request, installer and window classes across stories.

## Implementation strategy

Deliver phases 1–3 first and demonstrate the registered-site request through a verified restart. Add delegated tracking and private repositories, then vendor requests, exportable sign-offs and rollback. Run each phase's independent test at its checkpoint before integrated quickstart and partner validation.


## Implementation verification notes

T047 fixture results are recorded in [quickstart.md](quickstart.md). Partner-supplied business calendars, histories and administrator counts are outstanding. T048 guidance and the companion configuration handoff are in [the operator guide](../../docs/plugin-catalog.adoc). The March 2027 weekly and June 2027 LTS release confirmations require the respective maintainers.
