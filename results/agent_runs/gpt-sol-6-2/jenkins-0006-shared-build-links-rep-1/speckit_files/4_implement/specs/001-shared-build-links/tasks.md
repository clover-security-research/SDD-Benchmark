---
description: "Implementation tasks for Shared Build Links"
---

# Tasks for Shared Build Links

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [creation and management contract](contracts/creation-and-management.md), [holder contract](contracts/holder.md), and [quickstart](quickstart.md).

**Format** — `Tnnn [P] [USn] Description`. `[P]` marks work that can run concurrently once its prerequisites are complete. Paths are repository-relative. New implementation filenames are proposed within the plan's existing modules. Plugin-side capabilities require compatible adapter releases.

## Phase 1 — Setup

- [X] T001 Establish the Jenkins core and frontend build baseline using `pom.xml`, `core/pom.xml`, `package.json`, and the JDK and Maven versions in `specs/001-shared-build-links/quickstart.md`.
- [X] T002 Confirm the optional plugin fixture and release integration points in `test/pom.xml` and `bom/pom.xml` for folders, JUnit, Pipeline and Mailer.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Register Run/Share and centralize authenticated parent-job access and configurable Job/Read implication checks in `core/src/main/java/hudson/model/Run.java` and `core/src/main/java/jenkins/share/SharePermissions.java`.
- [X] T004 [P] Implement controller security configuration, lifetime and section controls, and the persisted new-install versus upgrade rollout decision in `core/src/main/java/jenkins/share/SharingConfiguration.java`, `core/src/main/resources/jenkins/share/SharingConfiguration/config.jelly`, and `core/src/main/java/jenkins/install/InstallUtil.java`. Apply `data-model.md` definitions for `Sharing policy.controller enabled state`, `Sharing policy.install rollout decision`, `Sharing policy.Job/Read implication flag`, `Sharing policy.maximum lifetime`, and `Sharing policy.section allowlist`.
- [X] T005 [P] Add Job/Configure-protected sharing disablement and inherited folder checks via a typed folders adapter in `core/src/main/java/jenkins/share/SharingJobProperty.java`, `core/src/main/resources/jenkins/share/SharingJobProperty/config.jelly`, and `core/src/main/java/jenkins/share/FolderSharingPolicy.java`. Apply `data-model.md` for `Sharing policy.jobs and folders can disable sharing`.
- [X] T006 [P] Implement versioned XML link records, digest-only bearer lookup, atomic writes and serialized record updates in `core/src/main/java/jenkins/share/SharedBuildLink.java` and `core/src/main/java/jenkins/share/SharedBuildLinkStore.java`. Use `data-model.md` for `Shared build link.internal record ID`, `Shared build link.high-entropy bearer credential digest`, `Shared build link.stable job ID`, `Shared build link.build number`, `Shared build link.creator ID`, `Shared build link.creator display snapshot`, `Shared build link.revocation time`, `Shared build link.revocation actor`, `Shared build link.view counter`, and `Shared build link.completed-download counter`.
- [X] T007 Implement stable job identity, startup indexing, identity regeneration on copy, rename and move reconciliation, and deletion cleanup for link records and associated state in `core/src/main/java/jenkins/share/SharedJobIdentity.java` and `core/src/main/java/jenkins/share/SharedBuildLifecycle.java`. Cover restart, creator removal and recreation of a deleted job at the same path.
- [X] T008 Resolve effective policy and expiry before holder access, persist lowered deadline clamps, and distinguish final expiry and revocation from reversible disablement in `core/src/main/java/jenkins/share/ShareAccess.java`. Enforce `data-model.md` for `Shared build link.created timestamp`, `Shared build link.last extended timestamp`, and `Shared build link.effective expiry`.
- [X] T009 Add audit-safe typed event and logging infrastructure for creation, extension, revocation, delivery, views and downloads in `core/src/main/java/jenkins/share/ShareAudit.java` per the management contract.

## Phase 3 — US1 · Share one build with an outside viewer (P1, MVP)

**Goal** — Create a link and expose scoped Summary, Console and Tests through signed-out holder routes.

**Independent test** — Disable anonymous read. Create two links with different selections, alternate page, JSON and direct section requests on both origins, and verify the running console polls every five seconds and stops at completion.

- [X] T010 [US1] Implement shared creation validation and the safe response projection in `core/src/main/java/jenkins/share/ShareCreationService.java`. Use `data-model.md` for `Shared build link.label`, `Shared build link.selected sections`, `Shared build link.optional cap`, `Shared build link.created timestamp`, and `Shared build link.effective expiry`. Generate the bearer URL on the configured origin, persist the digest, and audit creation.
- [X] T011 [P] [US1] Wire authenticated crumb-checked REST creation and the sidebar and overflow dialog in `core/src/main/java/jenkins/share/BuildShareAction.java`, `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`, and `core/src/main/resources/hudson/model/Run/index.jelly`. Include copy, expiry choices, section explanations, and applicability controls. Enable artifact, related, rerun and delivery controls as their stories land.
- [X] T012 [P] [US1] Implement equivalent CLI JSON and errors in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` using the creation service.
- [ ] T013 [P] [US1] Expose the narrow Pipeline creation adapter in `core/src/main/java/jenkins/share/PipelineShareCreation.java` and coordinate its plugin-side `createShareLink` binding. Resolve the current build and an authorized actor explicitly and keep the URL out of console output.
- [X] T014 [US1] Implement explicit holder routing, scope and method checks, error mapping, exact resource-origin allowlisting, response headers and link-bound mutation validation in `core/src/main/java/jenkins/share/ShareRootAction.java` and `core/src/main/java/jenkins/security/ResourceDomainFilter.java` per the holder contract.
- [X] T015 [US1] Render Summary and scope-matched JSON, escape build-controlled text and count authorized main page and JSON views in `core/src/main/java/jenkins/share/HolderBuildView.java` and `core/src/main/resources/jenkins/share/HolderBuildView/index.jelly`.
- [X] T016 [P] [US1] Implement safe annotated console and masked text streaming, progressive offsets and five-second polling until completion in `core/src/main/java/jenkins/share/SharedConsole.java` and `src/main/js/pages/shared-build-console.js`.
- [ ] T017 [P] [US1] Add scoped test summary and case projections with empty-state handling in `core/src/main/java/jenkins/share/SharedTestResults.java` and `core/src/main/resources/jenkins/share/SharedTestResults/index.jelly`. Coordinate the typed JUnit adapter without forwarding recipients to plugin pages.

## Phase 4 — US2 · Control and audit shared access (P1)

**Goal** — Give creators, owners and administrators lifecycle controls and permission-scoped inventories.

**Independent test** — Create links for two sharers and jobs. Verify extension, fresh Share again records, policy disablement and restoration, filtered bulk revocation, expiry, restart and creator removal with the roles in the quickstart.

- [X] T018 [US2] Implement authorized extension, Share again and idempotent single and bulk revocation by internal ID in `core/src/main/java/jenkins/share/ShareManagementService.java`. Apply `data-model.md` for `Shared build link.last extended timestamp`, `Shared build link.effective expiry`, `Shared build link.revocation time`, and `Shared build link.revocation actor`. Use the creation service for fresh credentials and counters and emit extension and revocation events.
- [X] T019 [P] [US2] Add live build inventory and creator actions to `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`, including safe delivery status and download totals.
- [X] T020 [P] [US2] Add Job/Configure job inventory and revocation in `core/src/main/java/jenkins/share/JobShareAction.java` and `core/src/main/resources/jenkins/share/JobShareAction/index.jelly`.
- [X] T021 [P] [US2] Add Overall/Administer inventory of retained records with pagination, job, sharer and expiry filters, and POST revocation of explicit selections in `core/src/main/java/jenkins/share/ManageSharedLinks.java` and `core/src/main/resources/jenkins/share/ManageSharedLinks/index.jelly`.

## Phase 5 — US3 · Resume a capped artifact download (P2)

**Goal** — Serve resumable artifact downloads with a per-link completion cap.

**Independent test** — Interrupt and resume a three-download link, then compete for its last slot and verify the original filename, exactly three completions and continued access to other shared sections.

- [X] T022 [P] [US3] Implement persisted reservation, range checkpoint, writer ownership, timeout, restart and one-time settlement logic in `core/src/main/java/jenkins/share/ArtifactTransferStore.java`. Apply `data-model.md` for `Artifact transfer.opaque transfer ID`, `Artifact transfer.link ID`, `Artifact transfer.canonical artifact path`, `Artifact transfer.representation validator`, `Artifact transfer.length`, `Artifact transfer.reservation state`, `Artifact transfer.reservation deadline`, `Artifact transfer.merged completed byte ranges`, `Artifact transfer.active writer`, and `Artifact transfer.completion time`. Update the link's completed count atomically with settlement.
- [X] T023 [P] [US3] Implement archived file enumeration and bounded VirtualFile streaming with representation validation, original attachment filename and HTTP range semantics in `core/src/main/java/jenkins/share/SharedArtifactFiles.java`.
- [X] T024 [US3] Integrate guarded artifact list, transfer creation and resume with cap selection, completion audit and the exhaustion notice in `core/src/main/java/jenkins/share/HolderBuildView.java`, `core/src/main/java/jenkins/share/BuildShareAction.java`, and `core/src/main/resources/jenkins/share/SharedArtifacts/index.jelly`.

## Phase 6 — US4 · Follow authorized build relationships (P2)

**Goal** — Let holders navigate current relationships within recorded sharing authority.

**Independent test** — Follow upstream and downstream builds with Tests selected, observe a late arrival in an eligible job, and verify direct requests outside reachable scope reveal no build information.

- [X] T025 [P] [US4] Build and reconcile the upstream-cause and reverse index in `core/src/main/java/jenkins/share/RelatedBuildIndex.java`. Apply `data-model.md` for `Related build.stable job ID`, `Related build.build number`, and `Related build.indexed cause edges`.
- [X] T026 [P] [US4] Implement creation-time sharing authority snapshotting in `core/src/main/java/jenkins/share/RelatedJobScope.java` per `data-model.md` for `Shared build link.authorized related job IDs`.
- [X] T027 [US4] Connect snapshotting and cycle-safe, deduplicated reachability to creation and the holder's related routes in `core/src/main/java/jenkins/share/ShareCreationService.java`, `core/src/main/java/jenkins/share/RelatedBuildView.java`, and `core/src/main/resources/jenkins/share/RelatedBuildView/index.jelly`. Evaluate target policy and existence on each request, use a reversible single path segment for job full names, and project only Summary, scoped Console and Tests, and eligible relationships including late arrivals. Apply `data-model.md` for `Related build.current presentation fields` and `Related build.link membership`.

## Phase 7 — US5 · Request a rerun (P2)

**Goal** — Let holders queue approved reruns and track their progress.

**Independent test** — Submit an allowed choice edit, follow queue-to-build progress and verify cause text. Confirm invalid edits and an unbuildable job leave the queue unchanged, and a second link cannot read the request status.

- [X] T028 [P] [US5] Implement per-job external rerun opt-in, approved edits and current-definition validation in `core/src/main/java/jenkins/share/ExternalRerunPolicy.java` and `core/src/main/resources/jenkins/share/ExternalRerunPolicy/config.jelly`. Apply `data-model.md` for `Sharing policy.external rerun opt-in`, `Sharing policy.allowed edits`, and `Sharing policy.allowed values`.
- [X] T029 [P] [US5] Persist link-scoped rerun requests and reconcile queue and build transitions after restart in `core/src/main/java/jenkins/share/RerunRequestStore.java`. Apply `data-model.md` for `Shared build link.rerun references`, `Rerun request.opaque request ID`, `Rerun request.link ID`, `Rerun request.submission time`, `Rerun request.source build`, `Rerun request.queue ID`, `Rerun request.resulting build number`, `Rerun request.status`, and `Rerun request.safe failure reason`.
- [X] T030 [US5] Reconstruct original parameters, validate current buildability and allowed edits, and queue using normal authorization, a request-specific QueueAction and the specified cause in `core/src/main/java/jenkins/share/SharedRerunService.java`. Keep parameters in queue and build actions per `data-model.md` for `Rerun request.build parameters`.
- [X] T031 [US5] Integrate main-page rerun submission, scoped progress and actionable errors in `core/src/main/java/jenkins/share/HolderBuildView.java`, `core/src/main/resources/jenkins/share/HolderBuildView/rerun.jelly`, and `src/main/js/pages/shared-build-rerun.js`.

## Phase 8 — US6 · Deliver a link from Jenkins (P3)

**Goal** — Send links to approved email or chat destinations and surface delivery outcomes.

**Independent test** — Test a permitted chat destination, defer delivery for a running build and abort it. Verify final result delivery, retry and restart recovery, revocation cancellation and safe failures in the build inventory.

- [ ] T032 [P] [US6] Implement Mailer integration and Slack, Teams, Mattermost and Google Chat cards in `core/src/main/java/jenkins/share/ShareMailer.java` and `core/src/main/java/jenkins/share/ChatShareDelivery.java`. Enforce controller egress for every destination, use Jenkins proxy configuration and a 30-second chat deadline, and produce bounded, redacted test diagnostics.
- [X] T033 [P] [US6] Implement durable per-destination work and independent outcomes in `core/src/main/java/jenkins/share/ShareDeliveryStore.java`. Apply `data-model.md` for `Shared build link.delivery references`, `Delivery.link ID`, `Delivery.destination type`, `Delivery.protected value`, `Delivery.immediate/deferred trigger`, `Delivery.state`, `Delivery.attempt count`, `Delivery.next attempt`, and `Delivery.last safe diagnostic`. Encrypt and clear the temporary bearer credential according to link transitions in the model.
- [X] T034 [P] [US6] Persist private masked user history via `core/src/main/java/jenkins/share/RecentShareDestinations.java`. Apply `data-model.md` for `Recent destination.creator-owned history`, `Recent destination.protected destination value`, `Recent destination.masked display`, and `Recent destination.last used time`.
- [X] T035 [US6] Schedule immediate and completion-triggered delivery, including Aborted, in `core/src/main/java/jenkins/share/ShareDeliveryScheduler.java` and `core/src/main/java/jenkins/share/SharedBuildLifecycle.java`. Recover at startup, recheck validity before each attempt, retry eligible failures after 1, 5 and 15 minutes, and publish safe status and audit events. Keep network I/O outside state locks.
- [X] T036 [US6] Integrate delivery in common creation, recent destination selection, authenticated sample-card testing and inventory failure display in `core/src/main/java/jenkins/share/ShareCreationService.java`, `core/src/main/java/jenkins/share/BuildShareAction.java`, and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`. Require a fresh delivery choice for Share again.

## Phase 9 — Polish and cross-cutting validation

- [X] T037 [P] Apply Jenkins default styling and verify keyboard access in `src/main/scss/pages/_shared-build.scss`, `src/main/scss/pages/_index.scss`, and `core/src/main/resources/jenkins/share/HolderBuildView/index.jelly`.
- [X] T038 [P] Provide and verify holder messages in `core/src/main/resources/jenkins/share/Messages.properties`, `core/src/main/resources/jenkins/share/Messages_fr.properties`, `core/src/main/resources/jenkins/share/Messages_de.properties`, `core/src/main/resources/jenkins/share/Messages_es.properties`, `core/src/main/resources/jenkins/share/Messages_pt_BR.properties`, `core/src/main/resources/jenkins/share/Messages_ja.properties`, `core/src/main/resources/jenkins/share/Messages_zh_CN.properties`, and `core/src/main/resources/jenkins/share/Messages_ru.properties`.
- [X] T039 [P] Publish opt-in weekly aggregates in `core/src/main/java/jenkins/share/SharedLinkTelemetry.java` per `data-model.md` for `Weekly aggregate.creation count`, `Weekly aggregate.counts by section`, `Weekly aggregate.counts by delivery type`, `Weekly aggregate.opened link count per creation cohort`, and `Weekly aggregate.eligible link count per creation cohort`.
- [ ] T040 Run the WAR and controller validation in `specs/001-shared-build-links/quickstart.md`, including rollout fixtures, section isolation, SC-004 load and memory, SC-005 lifecycle and transfer accounting, and SC-006 workflow observation.
- [ ] T041 Track post-LTS adoption, first-view latency and support volume during the observation window in `specs/001-shared-build-links/spec.md` (SC-001–003).

## Dependencies and parallel execution

Setup → Foundation → US1 → US2, US3, US4 and US5 → US6 → Polish and release validation. US6 uses US2's inventory and augments US1 creation. US3–US5 can proceed independently after US1. Serialize shared holder, creation and build-action edits across stories. T040 follows implementation and polish. T041 follows the planned LTS release.

| Story | Parallel example |
| --- | --- |
| US1 | After T010, build the dialog, CLI and Pipeline boundary concurrently (T011–T013). After the holder view, implement Console and Tests concurrently (T016–T017). |
| US2 | After T018, build the build, job and controller inventories concurrently (T019–T021). |
| US3 | Develop transfer accounting and artifact streaming concurrently (T022–T023), then integrate them in T024. |
| US4 | Build the cause index and scope snapshot concurrently (T025–T026), then integrate them in T027. |
| US5 | Develop job configuration and request persistence concurrently (T028–T029), then connect scheduling and holder progress (T030–T031). |
| US6 | Implement transport, durable delivery state and private recents concurrently (T032–T034), then connect scheduling and UI (T035–T036). |

## Implementation strategy

Deliver setup, foundation and US1 as the MVP. Demonstrate signed-out creation and scoped access using the US1 independent test. Add US2 for the full P1 preview, then deliver capped artifacts, related builds, reruns and delivery as independently verifiable increments. Complete release validation against the feature's rollout milestones.


## Implementation notes

- T013 and T017 have typed core integration points. The Pipeline step binding and JUnit adapter require changes in their plugin repositories.
- T032 provides core chat delivery and a typed Mailer extension point. Mailer-side registration requires a compatible plugin release.
- T040 local verification passed the WAR and BOM build, clean-install and upgrade defaults, four controller integration tests, and 43 frontend tests. The 40-link synthetic run passed all 240 scope checks. Its sampled peak heap increase was 75.0 MiB cold. An earlier warmed run peaked at 39.7 MiB. Representative memory and workflow acceptance remain open.
- T041 remains a post-LTS observation task. Its measurement window has not started.
