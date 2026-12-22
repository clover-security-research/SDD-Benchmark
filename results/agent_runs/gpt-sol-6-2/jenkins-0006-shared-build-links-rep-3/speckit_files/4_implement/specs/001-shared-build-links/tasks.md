---
description: "Implementation tasks for Shared Build Links"
---

# Tasks — Shared Build Links

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

Paths are repository-relative. The proposed Java, Jelly, and JavaScript filenames below follow the plan’s package layout. [P] identifies tasks that can proceed alongside the tasks named in the parallel examples.

## Phase 1 — Setup

- [X] T001 Verify the Jenkins JDK and Maven baseline and the existing frontend build using `CONTRIBUTING.md`, `pom.xml` and `package.json`.

## Phase 2 — Foundation

- [X] T002 Implement atomic XML persistence, digest/build/creator indexes, secure token issuance and protected bearer material in `core/src/main/java/jenkins/model/share/ShareStore.java` and `core/src/main/java/jenkins/model/share/SharedLink.java`, following `data-model.md` fields `Shared link.Token lookup digest`, `Shared link.protected bearer material for copy and delivery`, `Shared link.independent audit ID`, `Shared link.original run locator`, `Shared link.creator ID and captured display name`, `Shared link.label`, `Shared link.sections`, `Shared link.issue/extension time`, `Shared link.requested expiry`, `Shared link.effective expiry ceiling`, `Shared link.revoked timestamp/actor`, `Shared link.views`, `Shared link.allowance` and `Shared link.used downloads`.
- [X] T003 Implement live policy and section resolution, durable expiry ceilings, restart reconciliation and Run/Share authorization in `core/src/main/java/jenkins/model/share/SharePolicy.java` and `core/src/main/java/jenkins/model/share/ShareAccess.java`. Apply `data-model.md` fields `Sharing policy.Controller enablement and origin of setting`, `Sharing policy.max days`, `Sharing policy.enabled sections`, `Sharing policy.Job/Read implication` and `Sharing policy.Optional job and folder opt-out flags`.
- [X] T004 Maintain original run locators on rename and move, reconcile on startup and purge grant state on build or job deletion in `core/src/main/java/jenkins/model/share/ShareLifecycle.java` and `core/src/main/java/jenkins/model/share/RunLocator.java`. Apply `data-model.md` field `Run locator and relationship.Job full name and run number`.
- [X] T005 [P] Implement persistent redacted audit events and count diagnostics in `core/src/main/java/jenkins/model/share/ShareAudit.java`, following `data-model.md` fields `Audit and usage.Independent correlation ID`, `Audit and usage.event time`, `Audit and usage.actor or creator snapshot`, `Audit and usage.run locator`, `Audit and usage.selected sections` and `Audit and usage.outcome`. Expose the events to authorized operators.

## Phase 3 — US1 Share one build with an external recipient (P1)

**Goal** — Create a scoped, expiring link and open it signed out.

**Independent test** — With anonymous read disabled, create a Summary-only link and a Console/Tests link to the same run. Compare page, polling and direct section requests in both orders. Verify refresh every five seconds while running, stopping on completion.

- [X] T006 [US1] Implement the shared create input, policy and availability checks, expiry presets and custom expiry validation, audit event and resource-origin URL construction in `core/src/main/java/jenkins/model/share/ShareCreation.java` (FR-001, FR-002, FR-004).
- [X] T007 [P] [US1] Add the permission-gated sidebar and overflow Share action and authenticated, crumb-protected JSON creation endpoint in `core/src/main/java/jenkins/model/share/ShareBuildAction.java` and `core/src/main/resources/jenkins/model/share/ShareBuildAction/index.jelly`. Implement the 201, 400 and 403 contract responses.
- [X] T008 [P] [US1] Add the CLI command in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` using shared creation validation and normal CLI authorization.
- [X] T009 [P] [US1] Publish the optional Pipeline adapter boundary in `core/src/main/java/jenkins/model/share/SharePipelineSupport.java` and integrate `createShareLink` through the optional plugin fixture in `test/src/test/java/jenkins/model/share/SharePipelineTest.java`. Resolve the authorized initiator and apply the shared creation path.
- [X] T010 [P] [US1] Implement the labeled copy dialog, Summary default, unchecked optional sections, disabled reasons and lifetime controls in `core/src/main/resources/jenkins/model/share/ShareBuildAction/dialog.jelly` and `src/main/js/share-dialog.js`.
- [X] T011 [P] [US1] Add a narrow signed-out Stapler root action and resource-domain routing in `core/src/main/java/jenkins/model/share/SharedBuildRootAction.java` and `core/src/main/java/jenkins/security/ResourceDomainFilter.java`. Apply per-request grant/section checks, generic 404 versus 410, private no-store and no-referrer headers before metadata exposure.
- [X] T012 [P] [US1] Create explicit Summary, annotated and masked Console, incremental offsets, masked text attachment and optional Tests projections in `core/src/main/java/jenkins/model/share/SharedBuildContent.java` and `core/src/main/java/jenkins/model/share/ShareTestResults.java`. Strip internal navigation links from descriptions, causes and annotations.
- [X] T013 [US1] Bind holder page, scoped JSON, console and tests routes to the projections, count successful page views and isolate link state from render reuse in `core/src/main/java/jenkins/model/share/SharedBuildRootAction.java`, `core/src/main/resources/jenkins/model/share/SharedBuildRootAction/index.jelly`, `src/main/js/shared-build.js` and `src/main/scss/pages/_shared-build.scss`. Use same-origin assets and stop five-second console polling at terminal result (FR-005, FR-006).

## Phase 4 — US2 Govern access to shared builds (P1)

**Goal** — Support owner, job and controller controls over existing links.

**Independent test** — Remove the creator’s access, verify the link still opens, disable and restore folder sharing, then revoke as job owner. Confirm subsequent requests fail and exercise administrator filtering and bulk revocation.

- [X] T014 [P] [US2] Add POST extend, revoke and duplicate operations with creator permissions, independent duplication and audit in `core/src/main/java/jenkins/model/share/ShareManagement.java`. Enforce the current lifetime cap on extension and preserve terminal revocation (FR-003).
- [X] T015 [P] [US2] Expose controller, job and inherited folder policy controls via `core/src/main/java/jenkins/model/share/ShareConfiguration.java`, `core/src/main/java/jenkins/model/share/ShareScopePolicy.java` and `core/src/main/resources/jenkins/model/share/ShareConfiguration/config.jelly`. Apply narrower lifetimes and section settings on the next request (FR-004, FR-013).
- [X] T016 [US2] Wire permission-scoped build, job and controller lists, creator actions, filters, paging and individual/bulk revocation in `core/src/main/java/jenkins/model/share/ShareManagementAction.java` and `core/src/main/resources/jenkins/model/share/ShareManagementAction/index.jelly`. Show all FR-012 columns, including delivery state once US6 is enabled.

## Phase 5 — US3 Download release artifacts (P2)

**Goal** — Stream resumable archived artifacts within each link’s completed-download allowance.

**Independent test** — Interrupt and resume a one-download transfer, verify the digest and filename, then race two transfers on a fresh one-download link and confirm Summary remains available.

- [X] T017 [P] [US3] Implement durable interval, reservation, restart recovery and atomic quota completion in `core/src/main/java/jenkins/model/share/ShareTransfers.java` following `data-model.md` fields `Transfer.Transfer ID`, `Transfer.link ID`, `Transfer.canonical artifact path`, `Transfer.version validator and length`, `Transfer.delivered intervals`, `Transfer.active reservation` and `Transfer.completion marker`. Keep streaming outside the record lock.
- [X] T018 [P] [US3] Implement archive listing and streaming through ArtifactManager and VirtualFile in `core/src/main/java/jenkins/model/share/SharedArtifacts.java`. Preserve filename and archive path protections. Implement HEAD, validator checks, 206 and 416 and observe write and flush outcomes.
- [X] T019 [US3] Integrate artifact availability and allowance presets, root-only holder routes, resume URLs and the exhausted-capacity message/409 in `core/src/main/java/jenkins/model/share/SharedBuildRootAction.java`, `core/src/main/java/jenkins/model/share/ShareCreation.java`, `core/src/main/resources/jenkins/model/share/SharedBuildRootAction/artifacts.jelly` and `core/src/main/resources/jenkins/model/share/ShareBuildAction/dialog.jelly` (FR-008).

## Phase 6 — US4 Follow related builds for an audit (P2)

**Goal** — Navigate verified run relationships with the original selected scope.

**Independent test** — Add a downstream build after creating the link, revisit the list and open its canonical job/build path. Check permitted Console/Tests, then verify root-only sections and unrelated builds are denied.

- [X] T020 [P] [US4] Index recorded relationships, reconcile on startup and update on run lifecycle changes in `core/src/main/java/jenkins/model/share/ShareRelationships.java`, following `data-model.md` fields `Run locator and relationship.recorded upstream locators and derived direct reverse edges`. Verify reachable membership with bounded cycle-safe traversal, deleted-run handling and target policy.
- [X] T021 [P] [US4] Build the related list partial for job name, build number and result in `core/src/main/resources/jenkins/model/share/SharedBuildRootAction/relatedList.jelly` using the related route contract.
- [X] T022 [US4] Wire opt-in availability, encoded nested job paths and related page, polling and direct section routes in `core/src/main/java/jenkins/model/share/ShareCreation.java` and `core/src/main/java/jenkins/model/share/SharedBuildRootAction.java`. Recompute the list on revisit, include the reachable page’s own list and share only Summary, Related and permitted Console/Tests (FR-007).

## Phase 7 — US5 Re-run a test build (P2)

**Goal** — Queue the linked job with permitted parameter edits and show scoped progress.

**Independent test** — Submit valid choice edits signed out and verify the retained parameters, cause and new run status. Disable the job and confirm a repeat submission queues nothing.

- [X] T023 [P] [US5] Implement parameter validation and queue submission with ParameterizedJobMixIn, normal queue authentication and the specified cause in `core/src/main/java/jenkins/model/share/ShareRerun.java` and `core/src/main/java/jenkins/model/share/SharedLinkCause.java`. Check current buildability and preserve unedited parameter values.
- [X] T024 [P] [US5] Implement durable scoped queue progress and short-lived link-bound nonce validation in `core/src/main/java/jenkins/model/share/ShareRerunInteraction.java` following `data-model.md` fields `Re-run interaction.Opaque interaction ID`, `Re-run interaction.originating link`, `Re-run interaction.queue item ID` and `Re-run interaction.resulting run locator and result`.
- [X] T025 [US5] Add root-only Re-run availability, explicit nonce-protected POST, 202 handle and limited JSON progress in `core/src/main/java/jenkins/model/share/ShareCreation.java`, `core/src/main/java/jenkins/model/share/SharedBuildRootAction.java`, `core/src/main/resources/jenkins/model/share/SharedBuildRootAction/rerun.jelly` and `src/main/js/shared-build.js`. Stop progress polling upon navigation (FR-009).

## Phase 8 — US6 Deliver a link from Jenkins (P3)

**Goal** — Send sample, immediate and terminal-result messages with durable retry and visible outcomes.

**Independent test** — Send an approved Teams sample with safe diagnostics, then defer a live send until the build aborts. Simulate provider failure and verify retries and displayed status.

- [X] T026 [P] [US6] Implement the four provider card formats, optional configured Mailer delivery and a common transport with a 30-second chat deadline and redirect-by-redirect authorization in `core/src/main/java/jenkins/model/share/ShareDeliveryTransport.java` and `core/src/main/java/jenkins/model/share/ShareMailer.java`. Apply `data-model.md` field `Sharing policy.egress destinations`, bound and redact diagnostics, and omit live links from sample cards.
- [X] T027 [P] [US6] Implement the durable outbox, terminal RunListener and periodic retry scheduling in `core/src/main/java/jenkins/model/share/ShareDelivery.java` and `core/src/main/java/jenkins/model/share/ShareDeliveryListener.java` following `data-model.md` fields `Delivery.Link ID`, `Delivery.channel`, `Delivery.encrypted destination details`, `Delivery.immediate/deferred mode`, `Delivery.state`, `Delivery.attempts`, `Delivery.next attempt and redacted outcome`. Recover interrupted attempts, check live policy at dispatch and audit outcomes.
- [X] T028 [P] [US6] Store validated destinations privately per sharer in `core/src/main/java/jenkins/model/share/ShareWebhookRecents.java` following `data-model.md` fields `Recent webhook destination.Creator ID`, `Recent webhook destination.provider`, `Recent webhook destination.encrypted endpoint`, `Recent webhook destination.masked display value and last validation time`.
- [X] T029 [US6] Wire delivery options into shared creation and the dialog, add authorized sample POST and masked recents, and expose delivery outcomes in `core/src/main/java/jenkins/model/share/ShareCreation.java`, `core/src/main/java/jenkins/model/share/ShareBuildAction.java`, `core/src/main/resources/jenkins/model/share/ShareBuildAction/dialog.jelly` and `core/src/main/resources/jenkins/model/share/ShareManagementAction/index.jelly` (FR-010, FR-011).

## Phase 9 — Polish and cross-cutting concerns

- [X] T030 [P] Implement opt-in aggregate reporting for weekly volume, selections, channel and first-open rate in `core/src/main/java/jenkins/model/share/ShareUsage.java` and `core/src/main/java/hudson/model/UsageStatistics.java`, following `data-model.md` field `Audit and usage.weekly aggregate counts` (FR-015).
- [X] T031 [P] Implement preview, fresh-install and explicit upgrade enablement with the planned release boundaries in `core/src/main/java/jenkins/model/share/ShareRollout.java` and `core/src/main/java/jenkins/install/SetupWizard.java` (FR-016).
- [X] T032 [P] Localize holder labels and messages in the eight specified languages using `core/src/main/resources/jenkins/model/share/SharedBuildRootAction/index.properties` and its locale-specific sibling bundles (FR-016).
- [X] T033 Run the acceptance scenarios and controller integration suite in `specs/001-shared-build-links/quickstart.md`. Verify next-request behavior across holder surfaces and restart persistence, then run the SC-005 scoped polling and heap gate. Use the opt-in, design partner and support measurements defined in `specs/001-shared-build-links/spec.md` for the separate post-release SC-001–003 review.

## Dependencies and execution order

Setup → Foundation → US1 core → US2, US3, US4 and US5. US6 uses US1 creation and US2 management status. Polish validation follows the completed stories. Integration tasks that touch the same holder route, create path or dialog run serially. Story-specific helpers and partials can proceed independently on separate files after their prerequisites.

### Parallel examples

| Story | Tasks that can proceed together |
|---|---|
| US1 | T007–T010 after T006. T011 and T012 can proceed alongside creation work after the foundation. |
| US2 | T014 and T015 after the foundation, then T016 integrates the management surface. |
| US3 | T017 and T018 after the foundation, then integrate via T019. |
| US4 | T020 and T021 after the foundation using the related route contract, then integrate via T022. |
| US5 | T023 and T024 after the foundation, then integrate via T025. |
| US6 | T026–T028 after the foundation, then integrate via T029. |

## Implementation strategy

1. Complete setup and foundation, then deliver US1 as the MVP and run its signed-out acceptance scenario.
2. Add US2 lifecycle controls, then deliver US3–US5 as independently verifiable increments. Serialize changes to the common routes and create flow.
3. Add US6 delivery and run the release acceptance, localization and polling checks after the cross-cutting work.
