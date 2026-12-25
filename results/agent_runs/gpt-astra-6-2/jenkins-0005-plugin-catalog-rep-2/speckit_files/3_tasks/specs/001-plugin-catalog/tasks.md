---
description: "Implementation tasks for the controller-wide plugin catalog"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

Use [spec.md](spec.md) for acceptance, [plan.md](plan.md) and [research.md](research.md) for integration decisions, [data-model.md](data-model.md) for persistence, and [contracts/catalog.md](contracts/catalog.md) for permissions and projections. Paths below are repository-relative. A [P] task can run alongside its named peer once their common prerequisites are ready.

## Phase 1: Setup

- [ ] T001 Establish disposable controller fixtures in `test/src/test/java/jenkins/plugincatalog/PluginCatalogFixtures.java` with roles from quickstart.md, controlled registered sites, signed release metadata, plugin archives, a proxy and an adjustable clock. Reuse existing Jenkins test harness utilities.

## Phase 2: Foundation

- [ ] T002 [P] Implement atomic versioned XmlFile transactions and consistent read snapshots in `core/src/main/java/jenkins/plugincatalog/CatalogStore.java`. Include sequence allocation, admission and operation keys, pending audit events, disabled defaults and restart-safe loading. Keep network calls outside the writer lock.
- [ ] T003 [P] Define the Plugins/Install permission and common command/read authorization in `core/src/main/java/jenkins/plugincatalog/CatalogPermissions.java`. Apply the contract's authority matrix, including Administer implication, independent Manage permission and SystemRead inspection.
- [ ] T004 Implement transactional event capture and retryable delivery by stable ID in `core/src/main/java/jenkins/plugincatalog/CatalogAudit.java` for the named logger and dedicated controller log. Implement data-model.md fields `Audit event.monotonic ID`, `Audit event.timestamp`, `Audit event.actor or SYSTEM`, `Audit event.type`, `Audit event.before/after or decision`, `Audit event.related IDs`, `Audit event.redacted location`, `Audit event.outcome`. Sanitize before persistence, preserve event order and log each download at INFO with plugin, version and redacted URL.
- [ ] T005 Mount the catalog RootAction in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` with shared read checks and localized navigation in `core/src/main/resources/jenkins/plugincatalog/Messages.properties`. Apply contract conventions throughout subsequent pages: inert GETs, crumb-protected POSTs, service authorization, field errors, stale-state conflicts, redirects, keyboard-operable controls and accessible status feedback.

## Phase 3: US1 — Delegate a curated catalog (P1, MVP)

**Goal and independent check.** Enable on a populated controller, inspect pinned versions, queue as a Steward, then remove the entry before the window. Confirm installation is prevented and Overall/Manage alone cannot queue upgrades.

- [ ] T006 [P] [US1] Cover seed-once restart behavior, read and direct POST permissions, disabled suspension, manual versus scheduled execution and removal before activation in `test/src/test/java/jenkins/plugincatalog/PluginCatalogDelegationTest.java`.
- [ ] T007 [P] [US1] Cover exact and automatic policy resolution, vendor version ordering, transitive constraints, warning blocks and unavailable metadata in `core/src/test/java/jenkins/plugincatalog/PluginCatalogResolverTest.java`.
- [ ] T008 [US1] Implement admin Security configuration and one-transaction seeding in `core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java` and its class-associated `config.jelly` under `core/src/main/resources/jenkins/plugincatalog/CatalogConfiguration/`. Apply data-model.md fields `Controller settings.enabled`, `Controller settings.seeded`, `Controller settings.schedule`, `Controller settings.controller zone`, `Controller settings.ordered site IDs`, `Controller settings.permitted preview destinations`. Audit changes and retain data across disablement.
- [ ] T009 [US1] Implement entry lifecycle, policy validation and generation invalidation in `core/src/main/java/jenkins/plugincatalog/CatalogEntries.java` using data-model.md fields `Catalog entry.plugin short name`, `Catalog entry.policy`, `Catalog entry.exact version or approved major.minor`, `Catalog entry.notes`, `Catalog entry.creator ID`, `Catalog entry.created time`, `Catalog entry.optional originating request`, `Catalog entry.generation`. Audit mutations and preserve installed files.
- [ ] T010 [US1] Build verified release inventories for existing ordered sites and resolve policy and required dependency graphs in `core/src/main/java/jenkins/plugincatalog/ReleaseResolver.java`. Apply data-model.md fields `Release descriptor.site ID or vendor identity`, `Release descriptor.plugin ID`, `Release descriptor.version`, `Release descriptor.required core`, `Release descriptor.required and optional dependencies`, `Release descriptor.bytes if known`, `Release descriptor.sanitized URL`, `Release descriptor.advertised digests`, `Release descriptor.observation time`. Use current advertised candidates, first eligible site, VersionNumber, explicit source restrictions and current advisories. Detect conflicts and cycles and propagate required dependency failures.
- [ ] T011 [US1] Implement durable Install/Upgrade submission, transitions, per-artifact results and causal links in `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` using data-model.md fields `Action.immutable ID`, `Action.kind`, `Action.entry generation`, `Action.actor`, `Action.optional request/window/parent IDs`, `Action.requested selection`, `Action.resolved release`, `Action.source and URL`, `Action.SHA-256`, `Action.status`, `Action.reason/advisory`, `Action.queued/start/completion times`. Persist operation intent and audit original actors and outcomes.
- [ ] T012 [US1] Integrate exact-descriptor execution in `core/src/main/java/hudson/model/UpdateCenter.java`. Stage through the controller proxy, verify existing checksum rules and reviewed identity, then serialize replacement and backup with Plugin Manager jobs. Recheck catalog enablement, generation, source, required dependencies and active warnings before each replacement. Expose blocked reason and advisory link.
- [ ] T013 [US1] Implement cron and admin Apply now in `core/src/main/java/jenkins/plugincatalog/CatalogWindow.java` with data-model.md fields `Window.immutable ID`, `Window.trigger`, `Window.actor`, `Window.cron occurrence or manual ID`, `Window.start/finish`, `Window.refresh results`, `Window.actions`, `Window.restart intent and target inventory`. Deduplicate competing triggers, refresh all sites with bounded concurrency, cache verified inventories, scan all Latest patch and Latest entries even with an empty queue, attribute automatic work to SYSTEM, coalesce identical operations and process dependencies first. Journal results, wait for builds, safely restart and reconcile interrupted work against files and loaded versions.
- [ ] T014 [US1] Wire admin entry CRUD, Steward Install/Upgrade and admin Apply now to `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly`. Keep existing Plugin Manager and uninstall authority intact.
- [ ] T015 [US1] Implement Overall/Read queue/history page and /plugin-catalog/queue/api/json in `core/src/main/java/jenkins/plugincatalog/QueueAction.java` and `core/src/main/resources/jenkins/plugincatalog/QueueAction/index.jelly`. Share the exact projection, field encodings, ordering, request-link access and disabled-state visibility in contracts/catalog.md.

## Phase 4: US2 — Obtain a plugin with two sign-offs (P1)

**Goal and independent check.** File a registered-site request for pipeline-graph-view, approve as two distinct reviewers and trace one installation through restart. Export both decisions as an auditor. Reject a separate request and confirm nothing is queued.

- [ ] T016 [P] [US2] Exercise concurrent second approvals, duplicate decisions, qualified self-approval, edit conflicts, rejection, export permissions and delivery after restart in `test/src/test/java/jenkins/plugincatalog/PluginCatalogAdmissionTest.java`.
- [ ] T017 [P] [US2] Implement filing, registered-site preview, pending-owner edits and revision tracking in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java` using data-model.md fields `Request.monotonic numeric ID`, `Request.requester ID`, `Request.filed time`, `Request.justification`, `Request.requested policy`, `Request.plugin/source/version`, `Request.preview result`, `Request.revision`, `Request.artifact revision`, `Request.edits`, `Request.decisions`, `Request.status`. Bind reviewed identity to its revision, reject stale preview commits and audit field differences.
- [ ] T018 [US2] Implement decisions and atomic admission in `core/src/main/java/jenkins/plugincatalog/CatalogAdmission.java` per data-model.md fields `Decision.request ID plus event ID`, `Decision.reviewer ID`, `Decision.time`, `Decision.approve/reject`, `Decision.comment`, `Decision.edit and artifact revisions`, `Decision.reviewed snapshot reference`. Count current distinct approvals, preserve superseded decisions, block unresolved or policy-conflicting selections and atomically approve, create a Latest patch or explicitly Pinned entry if absent, and queue one linked action.
- [ ] T019 [US2] Wire filing, editing, review, rejection and chronological JSON export in `core/src/main/java/jenkins/plugincatalog/RequestAction.java` and `core/src/main/resources/jenkins/plugincatalog/RequestAction/index.jelly`. Show proposed version, source, dependencies, advisories, revision differences and confirmed Installed receipt separately from approval. Enforce per-request visibility on exports and direct routes.

## Phase 5: US3 — Review a vendor link (P2)

**Goal and independent check.** Edit a landing-page request to a permitted archive. Inspect the bounded error excerpt, corrected manifest and revision history. Change the served bytes before installation and verify a visible identity failure.

- [ ] T020 [P] [US3] Exercise redirect and cumulative preview budgets, slow or truncated content, inert excerpts, wrapped multi-plugin metadata, stale preview and changed archive in `test/src/test/java/jenkins/plugincatalog/PluginCatalogPreviewTest.java`.
- [ ] T021 [P] [US3] Implement proxy-aware bounded fetching in `core/src/main/java/jenkins/plugincatalog/VendorFetcher.java`. Revalidate permitted destinations and addresses on every hop, withhold ambient credentials, enforce one 20-second deadline and 5 MB total response budget, cancel pending I/O and redact diagnostic text.
- [ ] T022 [US3] Parse JSON, wrapped site data and archive manifests in `core/src/main/java/jenkins/plugincatalog/VendorPreview.java`. Bound expanded bytes and entry count, expose plugin choices, core, dependencies and known size, and bind complete direct archives to SHA-256. For unrecognized content return status, type and up to 2 KB of inert sanitized text.
- [ ] T023 [US3] Connect URL filing, preview selection and edits to `core/src/main/java/jenkins/plugincatalog/RequestAction.java` and `core/src/main/resources/jenkins/plugincatalog/RequestAction/index.jelly`. Persist the reviewed source and identity through admission and window execution, require reconfirmation on artifact changes and announce preview outcomes accessibly.

## Phase 6: US4 — Prefer an in-house build (P2)

**Goal and independent check.** Test the private certificate and count, deny non-owner changes, then use competing private/project git releases and verify a window selects Northwind's 5.7.1-nw1 with its provenance.

- [ ] T024 [P] [US4] Exercise test connection, signature settings, existing site order and adoption, owner restrictions, proxy use, credential redaction and source removal in `test/src/test/java/jenkins/plugincatalog/PluginCatalogSitesTest.java`.
- [ ] T025 [P] [US4] Implement private-site registry and order overlay in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java` using data-model.md fields `Site.immutable ID`, `Site.kind`, `Site.display name`, `Site.metadata URL`, `Site.PEM`, `Site.owner ID`, `Site.created time`, `Site.optional encrypted token and query parameter`, `Site.repository scope`. Preserve custom positions, support admin adoption, insert new private sites before project, constrain owner moves, audit changes and preserve provenance after deletion.
- [ ] T026 [US4] Implement connection testing, private-site refresh and authorized artifact transport in `core/src/main/java/jenkins/plugincatalog/PrivateSiteClient.java`. Reuse UpdateSite validation, bind the signer to site-local trust, honor noSignatureCheck explicitly, preserve mirror/project validation, scope Secret tokens to approved TLS repository paths and use controller proxy settings. Feed ordered verified releases to ReleaseResolver for plugins and dependencies.
- [ ] T027 [US4] Wire read-only listings, owner/admin commands, write-only credential keep/replace/clear, signature outcome and plugin count or explanation in `core/src/main/java/jenkins/plugincatalog/SitesAction.java` and `core/src/main/resources/jenkins/plugincatalog/SitesAction/index.jelly`. Support drag ordering and equivalent keyboard controls.

## Phase 7: US5 — Stay patched and recover a working version (P2)

**Goal and independent check.** Publish 3.4.1 and 3.5.0 for a 3.4.0 Latest patch entry and verify the window takes 3.4.1. Restore an eligible backup during a build, then exercise listed-version fallback without a backup and a warned rollback target.

- [ ] T028 [P] [US5] Exercise automatic patch and Latest selection, rollback precedence, build drain, missing backup, warned transitive or rollback targets and crash recovery in `test/src/test/java/jenkins/plugincatalog/PluginCatalogRecoveryTest.java`.
- [ ] T029 [P] [US5] Implement recovery selection in `core/src/main/java/jenkins/plugincatalog/CatalogRollback.java`. Match backup manifest and previous installation receipt, otherwise offer currently listed versions. Reuse dependency, warning, integrity and activation checks for immediate and deferred recovery.
- [ ] T030 [US5] Integrate next-window rollback and isolated Roll back now with `core/src/main/java/jenkins/plugincatalog/CatalogWindow.java`. Suppress same-run policy updates for a rollback target and resume policy next window.
- [ ] T031 [US5] Add eligible recovery choices, timing and outcome links in `core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalogAction/index.jelly`, checking Steward or administrator authority on both rollback commands.

## Phase 8: Polish and cross-cutting concerns

- [ ] T032 Implement crash-safe completion-date archiving, deduplicated reads and 400-day expiry in `core/src/main/java/jenkins/plugincatalog/CatalogStore.java`. Preserve pending work, request decisions and compact delivery receipts. Exercise the cutoff with a fixed clock in `core/src/test/java/jenkins/plugincatalog/PluginCatalogRetentionTest.java`.
- [ ] T033 Run the focused Maven suites and acceptance journeys in `specs/001-plugin-catalog/quickstart.md` on supported JDKs. Check Surefire discovery, existing Plugin Manager regressions, queue/API parity, both audit sinks, restart boundaries, direct permissions, zero warned installs and WCAG 2.1 AA across every catalog page.
- [ ] T034 Use `specs/001-plugin-catalog/quickstart.md` to measure the 40-action window including build drain and restart. Capture pilot request volume, approval and installation latency, administrator-holder counts and rollback ratio against SC-001–006 using partner records when available.
- [ ] T035 Prepare rollout material in `docs/plugin-catalog.adoc` covering delegation, Steward quick-start and Artifactory/Nexus configuration. Coordinate entries, schedule and write-only site settings with the separately released configuration-as-code plugin.

## Dependencies and parallel execution

Setup → Foundation → US1. US2 and US5 build on US1. US3 builds on US2. US4 builds on US1's ordered-source resolver. US4 exercises the regular automatic scan from T013 independently of rollback. All five stories feed the final validation phase.

| Story | Parallel example |
| --- | --- |
| US1 | T006 and T007 use separate harness and core test files. |
| US2 | T016 can specify the admission contract alongside T017's request model. |
| US3 | T020 can build controlled-response scenarios alongside T021's transport. |
| US4 | T024 can build site scenarios alongside T025's registry. |
| US5 | T028 can build recovery scenarios alongside T029's selection logic. |

## Implementation strategy

Deliver Phases 1–3 as the MVP and demonstrate delegated installation and removal-before-window behavior. Add US2 for the two-reviewer journey, then US3 for vendor requests. US4 and US5 can progress on separate components after US1. Demonstrate unattended private patching in US4 and recovery in US5. Use each independent check before proceeding to pilot measurements.
