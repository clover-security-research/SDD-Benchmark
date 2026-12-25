---
description: "Implementation tasks for the Jenkins controller plugin catalog"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

Use [the specification](spec.md), [plan](plan.md), [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/catalog.md) and [validation guide](quickstart.md). Paths below are repository-relative. Each model citation names the record and field as described in the model table. Write each story’s acceptance tests first and confirm they fail for the intended behavior.

## Phase 1: Setup

- [ ] T001 Verify the Java 21 baseline and normal Maven test reactor using `pom.xml` and the commands in `specs/001-plugin-catalog/quickstart.md`. Establish a disposable JenkinsRule controller with the four roles, SystemRead, Manage-only and a controllable clock in `test/src/test/java/jenkins/plugincatalog/CatalogFixture.java`.
- [ ] T002 Create repeatable local signed metadata, generated plugin/backup archives, warnings, a capturing proxy and controllable HTTP responses in `test/src/test/java/jenkins/plugincatalog/CatalogRepositoryFixture.java` for use across the six stories.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Implement a versioned controller-owned XmlFile aggregate at JENKINS_HOME/plugin-catalog.xml in `core/src/main/java/jenkins/plugincatalog/CatalogStore.java`. Commit prospective snapshots before publishing, preserve defaults across reload, use UTC instants, realm-aware user IDs and stable identifiers. Implement audit records per data-model.md (`Audit event.stable ID`, `Audit event.time`, `Audit event.actor`, `Audit event.originating user`, `Audit event.kind`, `Audit event.entity IDs`, `Audit event.safe old/new values or outcome`).
- [ ] T004 [P] Define the localized Jenkins-scoped Plugins/Install permission implied by Administer in `core/src/main/java/jenkins/plugincatalog/CatalogPermissions.java` and `core/src/main/resources/jenkins/plugincatalog/Messages.properties`. Provide separate server checks for inspection, filing, stewardship and administration.
- [ ] T005 [P] Implement proxy-aware catalog transport and credential-safe URI/diagnostic projection in `core/src/main/java/jenkins/plugincatalog/CatalogTransport.java`. Validate resolved destinations and each redirect against controller network rules, enforce caller budgets, preserve repository paths and apply secrets only within their registered scope.
- [ ] T006 Emit committed events by stable ID to jenkins.plugincatalog.audit and logs/plugin-catalog-audit.log in `core/src/main/java/jenkins/plugincatalog/CatalogAudit.java`. Include actor, originating user, time, operation, IDs and result for all contract mutations and window events. Log each download at INFO with plugin, version and sanitized URL.
- [ ] T007 Wire the plugin-catalog RootAction and Security ManagementLink in `core/src/main/java/jenkins/plugincatalog/PluginCatalog.java` and `core/src/main/java/jenkins/plugincatalog/CatalogManagementLink.java`. Enforce inspection permissions, crumb-protected POST mutations, 403 and visible stale-state conflicts per contract. Add administrator enable/disable and controller-local cron configuration in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/settings.jelly`. Commit first enable with installed-wrapper pins once, suspend on disable and resume preserved state. Follow data-model.md (`Settings.enabled`, `Settings.seeded`, `Settings.local cron expression`, `Settings.ordered private site IDs`).

## Phase 3: US1 — Get a plugin through two sign-offs (P1, MVP)

**Independent test.** A reader files a registered-site request. One approval leaves it pending. Concurrent second approvals yield one linked install. A running build finishes before restart and the returned controller shows the installed version.

- [ ] T008 [P] [US1] Exercise the request, decision and queue HTTP contracts, duplicate/concurrent approvals, policy conflicts, no-cron waiting and safe restart with a running build in `test/src/test/java/jenkins/plugincatalog/PluginCatalogInstallTest.java`.
- [ ] T009 [P] [US1] Cover version ordering, patch-line fallback, first-provider dependency selection, stale evidence, missing warnings, cycles and incompatible dependencies in `core/src/test/java/jenkins/plugincatalog/PluginCatalogResolverTest.java`.
- [ ] T010 [US1] Implement registered-site filing, optional version, justification, pin preference and reviewer preview with dependencies and active advisories in `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/requests.jelly`. Persist per data-model.md (`Request and revision.sequential ID`, `Request and revision.requester`, `Request and revision.createdAt`, `Request and revision.pending/approved/rejected`, `Request and revision.ordered revisions`, `Request and revision.editor/time`, `Request and revision.plugin/version/source`, `Request and revision.preview`, `Request and revision.justification`, `Request and revision.pin preference`, `Request and revision.comments`).
- [ ] T011 [US1] Implement distinct account sign-offs, revision checks, invalid-preview refusal and atomic second approval in `core/src/main/java/jenkins/plugincatalog/CatalogDecisions.java`. Recheck permission at commit. Create Latest patch or requested pin, retain an existing policy, and atomically persist closure and one origin-bound action, including explained conflicts on both surfaces. Follow data-model.md (`Decision.request ID`, `Decision.reviewer ID`, `Decision.reviewed revision`, `Decision.time`, `Decision.approve/reject`, `Decision.comment`; `Entry.plugin ID`, `Entry.policy`, `Entry.exact anchor`, `Entry.approved origin if bound`, `Entry.notes`, `Entry.contributor`, `Entry.addedAt`, `Entry.originating request`, `Entry.generation`).
- [ ] T012 [US1] Build the per-window resolver in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java`. Refresh every site, honor bound origin or first listing per ID, enforce all three policies using VersionNumber and an exact fallback for unrecognisable patch lines. Preflight the full required dependency graph, core, availability and current applicable advisories including project warnings. Link “Skipped — security warning” to the advisory and distinguish unavailable from valid empty warnings. Follow data-model.md (`Candidate.source ID or reviewed URL`, `Candidate.plugin ID`, `Candidate.version`, `Candidate.required core`, `Candidate.required/optional dependencies and minimum versions`, `Candidate.artifact URI`, `Candidate.size`, `Candidate.published digests or reviewed fingerprint`, `Candidate.metadata generation`).
- [ ] T013 [US1] Add internal exact-artifact staging and installation to `core/src/main/java/hudson/model/UpdateCenter.java` and `core/src/main/java/hudson/model/UpdateSite.java`. Verify identity, version and checksum even for cached files, avoid recursive re-resolution, coordinate legacy jobs, preserve backups and dynamic loading, and sanitize job status.
- [ ] T014 [US1] Implement AsyncPeriodicWork, CronTabList and administrator Apply now in `core/src/main/java/jenkins/plugincatalog/CatalogWindow.java`. Claim each occurrence/action durably, include automatic tracked entries, stage outside the lock, recheck enablement, entry generation and site state at replacement. Apply dependencies in order once, persist each outcome and isolate failures. Persist restart intent before one safe restart per changed batch. Follow data-model.md (`Window.ID`, `Window.trigger/occurrence`, `Window.actor`, `Window.start/finish`, `Window.action IDs`, `Window.restart intent and controller-return time`; `Action.ID`, `Action.kind`, `Action.entry/generation`, `Action.request and revision if linked`, `Action.initiating actor`, `Action.requested version/origin`, `Action.timestamps`, `Action.window/claim`, `Action.resolved candidate`, `Action.dependency results`, `Action.outcome/reason`, `Action.advisory link`, `Action.restart result`).
- [ ] T015 [US1] Reconcile claims, staged and installed digests, loaded versions, partial dependency progress and pending restart on controller return in `core/src/main/java/jenkins/plugincatalog/CatalogRecovery.java`. Resume only unambiguous work, mark uncertain outcomes interrupted, preserve the request’s artifact, actor and result evidence.
- [ ] T016 [US1] Implement the linked queue page and /plugin-catalog/queue/api/json using the same authorized read-only projection in `core/src/main/java/jenkins/plugincatalog/CatalogQueue.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/queue.jelly`. Match every contract field, sort order, UTC timestamps, nulls, safe artifact URL and actual SHA-256 across transitions.

## Phase 4: US2 — Delegate work inside the catalog (P1)

**Independent test.** Enable with an installed plugin, verify its exact pin, queue an upgrade as a Steward and remove the entry as administrator. The queue explains the cancellation and the installed bytes remain intact.

- [ ] T017 [P] [US2] Cover settings and entry form contracts, first seed, suspension across reload, reader/SystemRead/Manage-only limits, removal races, re-addition and legacy upload/uninstall permissions in `test/src/test/java/jenkins/plugincatalog/PluginCatalogDelegationTest.java`.
- [ ] T018 [P] [US2] Write contextual delegation and Steward instructions in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/help-delegation.html` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/help-steward.html`.
- [ ] T019 [US2] Implement administrator entry CRUD and Steward/admin queue-install and upgrade commands in `core/src/main/java/jenkins/plugincatalog/CatalogEntries.java`. Invalidate the removed generation and cancel outstanding actions with reasons in the same commit. Expose policy, anchor, provenance, notes and authorized controls in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/index.jelly`, linking role help. Preserve legacy Plugin Manager authority on both enabled and disabled controllers.

## Phase 5: US3 — Publish and patch an internal build (P1)

**Independent test.** Register Northwind ahead of a public site listing git. Verify signature and count, publish 5.7.1-nw1 after 5.7.0-nw3 and observe the private patch and source at the next window.

- [ ] T020 [P] [US3] Exercise site-management and test-connection contracts, ownership, legacy adoption, credential isolation, mirror trust, project advisories, private dependency precedence and automatic patching in `test/src/test/java/jenkins/plugincatalog/PluginCatalogSitesTest.java`.
- [ ] T021 [P] [US3] Document metadata paths, signed release records, artifact hosting and scoped token setup separately in `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/help-artifactory.html` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/help-nexus.html`.
- [ ] T022 [US3] Persist private registrations, keep/replace/clear Secret handling, owner-only edit/delete/move and administrator adoption/full ordering in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java`. Order managed sites before existing sites, preserve legacy relative order/configuration and installed plugins on deletion. Use data-model.md (`Private site.immutable ID`, `Private site.owner`, `Private site.createdAt`, `Private site.display name`, `Private site.metadata URI`, `Private site.repository scope`, `Private site.certificate`, `Private site.optional Secret token and parameter name`, `Private site.order`).
- [ ] T023 [US3] Integrate site-scoped PEM verification via Jenkins’ existing validator and signed catalogVersions parsing in `core/src/main/java/jenkins/plugincatalog/CatalogSiteMetadata.java` and `core/src/main/java/hudson/model/UpdateSite.java`. Preserve project/mirror trust and administrator noSignatureCheck behavior. Merge verified release records, reject conflicting versions and feed the ordered resolver and scoped download transport.
- [ ] T024 [US3] Add site forms, keyboard reorder, repository help and connection results to `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/sites.jelly` with handlers in `core/src/main/java/jenkins/plugincatalog/CatalogSites.java`. Report verified/failed/unchecked signature, count or reason unavailable and redact stored credentials on all paths.

## Phase 6: US4 — Request a vendor plugin (P2)

**Independent test.** File a landing page, correct it to an archive and inspect identity, size, required core, dependencies, source and edit history. A changed archive must fail verification at installation.

- [ ] T025 [P] [US4] Exercise the source filing/edit contract, redirects, oversized/slow/error responses, inert diagnostics, changed artifacts and wrapped/unwrapped multi-plugin choices in `test/src/test/java/jenkins/plugincatalog/PluginCatalogPreviewTest.java`. Measure cumulative bytes and elapsed time including redirects and parsing.
- [ ] T026 [P] [US4] Implement bounded content classification in `core/src/main/java/jenkins/plugincatalog/CatalogPreview.java` using the shared transport. Cap the entire preview at 5 MB and 20 seconds, bound decompression, clean temporary files, extract manifest and complete digest, parse metadata as data, and retain HTTP status/type and at most 2 KB of redacted inert error text.
- [ ] T027 [US4] Integrate preview refresh, single-plugin selection, owner-only pending edits and revision history into `core/src/main/java/jenkins/plugincatalog/CatalogRequests.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/requests.jelly`. Preserve approvals, block invalid previews, bind signed metadata to recognized trust and enforce the reviewed origin/fingerprint at staging in `core/src/main/java/jenkins/plugincatalog/CatalogResolver.java`.

## Phase 7: US5 — Account for a change (P2)

**Independent test.** Repeat Tomasz’s self-approval, edit justification and obtain Rita’s approval. Export both dated decisions and revisions after queue expiry. Reject a separate request with a comment and verify zero actions.

- [ ] T028 [P] [US5] Test review, rejection and read-only export contracts, stale reviews, immutable closure and retention on both sides of the expiry boundary in `test/src/test/java/jenkins/plugincatalog/PluginCatalogHistoryTest.java`.
- [ ] T029 [P] [US5] Implement clock-driven terminal-action expiry and durable dated summaries for reporting in `core/src/main/java/jenkins/plugincatalog/CatalogRetention.java`. Expire after 400 days from completion, retaining request-linked evidence and non-request rollback counts.
- [ ] T030 [US5] Complete rejection with required reason, immutable closure and per-review revision display in `core/src/main/java/jenkins/plugincatalog/CatalogDecisions.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/requests.jelly`. Preserve prior sign-offs through all permitted edits and count eligible self-review once.
- [ ] T031 [US5] Implement authorized history views and UTF-8 JSON export in `core/src/main/java/jenkins/plugincatalog/CatalogHistory.java` and `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/history.jelly`. Include dated revisions, reviewers, revision seen, rejection, safe source and installed artifact/result evidence through controller return.

## Phase 8: US6 — Recover from a bad upgrade (P2)

**Independent test.** Restore a saved Slack version at a window and a still-listed version immediately on a separate run. Verify build drain and policy resumption, then repeat with an advised target or dependency and verify a visible skip.

- [ ] T032 [P] [US6] Cover rollback command contracts, backup and listed-version recovery, blocked targets, interrupted/replayed triggers, independent actions and next-window policy resumption in `test/src/test/java/jenkins/plugincatalog/PluginCatalogRollbackTest.java`.
- [ ] T033 [P] [US6] Resolve rollback candidates from a version-identified, digest-verified backup or selectable still-listed site releases when no backup exists in `core/src/main/java/jenkins/plugincatalog/CatalogRollback.java`. Reuse the full current warning, dependency, compatibility and artifact checks.
- [ ] T034 [US6] Wire scheduled and immediate Steward/admin rollback controls into `core/src/main/resources/jenkins/plugincatalog/PluginCatalog/queue.jelly` and `core/src/main/java/jenkins/plugincatalog/CatalogWindow.java`. Prioritize rollback over automatic tracking for that run, limit immediate execution to the target and dependencies, record actor/result and use the shared safe restart path.

## Phase 9: Polish and cross-cutting validation

- [ ] T035 [P] Check every catalog form against WCAG 2.1 AA using `specs/001-plugin-catalog/quickstart.md`. Correct labels, focus, keyboard navigation, contrast, announced errors/status and localization in the affected Jelly views and `core/src/main/resources/jenkins/plugincatalog/Messages.properties`.
- [ ] T036 [P] Run the normal Maven reactor tests and WAR build specified in `specs/001-plugin-catalog/quickstart.md`. Check reports include the new suites and existing PluginManagerTest and UpdateSiteTest, validate redaction across HTML/JSON/export/logs, and follow both repository examples.
- [ ] T037 Execute the acceptance and partner measurements in `specs/001-plugin-catalog/quickstart.md` when the corresponding controller is available. Record the 40-action window through restart including drain, business-time median, zero post-setup administrator interventions and warned installs, monthly volumes, lead times, rollback rate and dated administrator counts against SC-01–06.

## Dependencies and execution order

Setup → foundation → US1 (registered-site MVP). US2, US3, US4 and US6 build on US1’s durable entry, request and executor interfaces. US5 uses US4’s pending-edit flow for its end-to-end scenario. All six stories feed final validation. Within each story write the acceptance tests first, then implement and rerun them. Serialize integration edits to shared request, decision and worker files. For optional configuration-as-code coordination use stable IDs and repeatable settings, site and entry setters; decisions and execution records remain runtime-owned.

## Parallel examples

| Story | Independent work once prerequisites are ready |
| --- | --- |
| US1 | T008 and T009 cover HTTP and pure resolution in separate suites. |
| US2 | T017 permission/seed tests and T018 role guides use separate files. |
| US3 | T020 signed-site tests and T021 repository examples use separate files. |
| US4 | After writing T025, T026 can run alongside US2 entry work. |
| US5 | After writing T028, T029 retention can run alongside T030 review handling. |
| US6 | After writing T032, T033 backup resolution can run alongside US3 site forms. |

## Implementation strategy

Deliver phases 1–3 first and demonstrate the registered-site request through a verified restart. Add delegation and private repository support as the next P1 increments. Validate vendor sources, audit reconstruction and rollback at their story checkpoints, then run the combined quickstart and partner measurements.
