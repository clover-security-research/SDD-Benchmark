---
description: "Implementation tasks for Shared Build Links"
---

# Tasks: Shared Build Links

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and CLI contract](contracts/shared-links.md) and [validation guide](quickstart.md).

Paths are relative to the Jenkins repository root. New Java classes and Jelly views below are proposed implementation locations. Each field citation uses the entity and field wording from the data model table. For each story, write its acceptance checks first, confirm the missing behavior, then run them again after integration.

## Phase 1 — Setup

- [X] T001 Confirm JDK 21 or 25 and Maven 3.9.6+ against `pom.xml`, build the WAR with the command in `specs/001-shared-build-links/quickstart.md`, and verify the harness dependencies in `test/pom.xml`.
- [X] T002 Prepare reusable private-folder, parameterized release, recipient and role fixtures in `test/src/test/java/jenkins/share/ShareLinkFixtures.java` for signed-in and signed-out JenkinsRule clients.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Implement durable identity allocation, copy handling, move/restart reconciliation and deletion listeners in `core/src/main/java/jenkins/share/RunIdentity.java`. Apply [data-model.md](data-model.md) fields `Run identity.job UUID`, `Run identity.run UUID`, `Run identity.build number` and `Run identity.current full name`.
- [X] T004 [P] Register Run/Share in `core/src/main/java/hudson/model/Run.java` and implement authenticated effective Share on the actual item ACL in `core/src/main/java/jenkins/share/SharePermission.java`, consulting the configured Read implication.
- [X] T005 [P] Persist effective controller and ancestor policy in `core/src/main/java/jenkins/share/SharingPolicy.java` and capture fresh-install provenance during setup in `core/src/main/java/jenkins/install/InstallUtil.java`. Implement the preview property, explicit-policy precedence and release defaults in FR-024. Apply [data-model.md](data-model.md) fields `Sharing policy.controller enablement`, `Sharing policy.maximum days`, `Sharing policy.available section switches`, `Sharing policy.effective Read implication`, `Sharing policy.install default` and `Sharing policy.deny flags`.
- [X] T006 Implement per-grant atomic XML updates, digest lookup, encrypted recoverable bearer material, deletion cleanup and index recovery in `core/src/main/java/jenkins/share/ShareLinkStore.java`. Persist the grant record per [data-model.md](data-model.md) fields `Grant.Version`, `Grant.random bearer`, `Grant.audit ID`, `Grant.original run identity`, `Grant.creator ID`, `Grant.display snapshot`, `Grant.label`, `Grant.created instant`, `Grant.selected sections`, `Grant.frozen readable job-ID set`, `Grant.expiry mode/instant`, `Grant.revoke actor/time`, `Grant.allowance`, `Grant.views`, `Grant.first-view instant`, `Grant.used count` and `Grant.delivery references`.
- [X] T007 Implement the common request guard in `core/src/main/java/jenkins/share/ShareAccess.java` for every holder operation. Verify grant, stable original and target, current ancestor policy and section on each request. Apply contract 404/410 decisions and keep the creator account out of holder authentication.

## Phase 3 — US1 · Show a vendor one build (P1, MVP)

**Independent test** — Open a private build's Summary signed out on each configured host. Alternate two differently scoped links in HTML and JSON and confirm the ordinary job page still requires permission.

- [X] T008 [P] [US1] Cover creation validation, matrix/folder permissions, signed-out projections, scope isolation and both root URLs in `test/src/test/java/jenkins/share/ShareLinkCreationTest.java`.
- [X] T009 [P] [US1] Cover CLI inputs, folder resolution, errors and stdout in `test/src/test/java/jenkins/share/ShareLinkCliTest.java`.
- [X] T010 [US1] Implement shared validation and issuance in `core/src/main/java/jenkins/share/ShareCreation.java` per the creation contract, including label, lifetime, allowance, delegated permissions, availability probes and Related visibility snapshot. Enable each optional capability as its implementation lands. Generate the canonical URL with context path.
- [X] T011 [P] [US1] Expose authenticated build Share in sidebar and overflow, the default Summary dialog, availability explanations, expiry choices, Copy and CSRF-protected JSON create response in `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`.
- [X] T012 [P] [US1] Register equivalent automation options, service invocation and normal CLI exits in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`.
- [X] T013 [US1] Serve canonical holder HTML and explicit JSON projections in `core/src/main/java/jenkins/share/ShareRootAction.java` and `core/src/main/resources/jenkins/share/ShareRootAction/index.jelly`. Render localized title and all FR-006 summary fields with holder-local navigation. Guard GET/HEAD, use private/no-store and no-referrer, reject ambiguous paths, and count only successful top-level views per the data model.
- [X] T014 [US1] Permit the holder route and required inert assets on the resource host in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`, redact bearer paths from logging, and verify signed-out access on both host configurations.

## Phase 4 — US2 · Control who can continue viewing (P1)

**Independent test** — Remove a creator, revoke as owner, then suspend and restore a separate folder. Exercise root and nested requests after each transition, including across a restart.

- [X] T015 [P] [US2] Cover creator departure, management ACLs, individual and bulk revoke, sibling-folder isolation and section changes in `test/src/test/java/jenkins/share/ShareLinkControlTest.java`.
- [X] T016 [P] [US2] Cover expiry, keep/unkeep, cap reduction, restart, move, copy, deletion and same-name replacement in `test/src/test/java/jenkins/share/ShareLinkLifecycleTest.java` with controlled time and RestartableJenkinsRule.
- [X] T017 [US2] Implement extension, revocation, fresh Share again, cap reduction and durable keep/unkeep transitions in `core/src/main/java/jenkins/share/ShareLifecycle.java` and `core/src/main/java/hudson/model/Run.java`. Reconcile interrupted changes before reads and preserve elapsed time during suspension.
- [X] T018 [P] [US2] Add the live link list, FR-018 fields, creator controls and Share again to `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`. Revalidate options and caller rights on mutation.
- [X] T019 [P] [US2] Add Job/Configure link listing, POST revoke and stable job/folder suspension controls in `core/src/main/java/jenkins/share/ItemShareAction.java` and `core/src/main/resources/jenkins/share/ItemShareAction/index.jelly`.
- [X] T020 [P] [US2] Implement Overall/Administer retained-link filters, individual/bulk POST revoke and global policy editor in `core/src/main/java/jenkins/share/ShareManagementLink.java` and `core/src/main/resources/jenkins/share/ShareManagementLink/index.jelly`. Expose the Read implication in Configure Global Security via `core/src/main/java/jenkins/share/ShareSecurityConfiguration.java` and `core/src/main/resources/jenkins/share/ShareSecurityConfiguration/config.jelly`.

## Phase 5 — US3 · Retrieve a signed image (P2)

**Independent test** — Resume a partial firmware file, compare bytes and filename, complete two further transfers and check the fourth response and the still-accessible Summary.

- [X] T021 [P] [US3] Cover overlap, concurrency, final-slot contention, suffix-only reads, restart, empty files and reservation expiry in `core/src/test/java/jenkins/share/ShareLinkTransferTest.java`.
- [X] T022 [P] [US3] Exercise the HTTP file contract, byte equality, original name, section disablement and exact exhaustion message in `test/src/test/java/jenkins/share/ShareLinkArtifactTest.java`.
- [X] T023 [US3] Implement persistent quota reservations and interval union under the grant lock in `core/src/main/java/jenkins/share/TransferLedger.java`. Apply the completion and reclamation rules and [data-model.md](data-model.md) fields `Transfer.Grant`, `Transfer.opaque correlation ID`, `Transfer.original archive path`, `Transfer.immutable file version/size`, `Transfer.merged byte intervals`, `Transfer.reservation deadline` and `Transfer.state`.
- [X] T024 [US3] Wire Artifacts into creation and holder HTML/JSON via `core/src/main/java/jenkins/share/ShareArtifacts.java` and `core/src/main/java/jenkins/share/ShareRootAction.java`. Stream contained VirtualFile entries with contract headers, GET/HEAD, range and If-Range handling, intent URLs, retryable contention and link-wide exhaustion.

## Phase 6 — US4 · Diagnose and retry a test run (P2)

**Independent test** — Open a failed case and masked console, change an offered device choice and queue once. Verify attribution and progress, refresh safely and confirm disabling the job prevents another submission.

- [X] T025 [P] [US4] Cover masked text/annotations, refresh timing and optional JUnit presence/absence in `test/src/test/java/jenkins/share/ShareLinkDiagnosticsTest.java`.
- [X] T026 [P] [US4] Cover explicit queue submission, normal queue authentication, safe edits, confidential parameters, disabled jobs, cause and scoped progress in `test/src/test/java/jenkins/share/ShareLinkRerunTest.java`.
- [X] T027 [P] [US4] Implement streaming masked plain text and sanitized annotated console in `core/src/main/java/jenkins/share/ShareConsole.java`, with five-second polling only while running in `core/src/main/resources/jenkins/share/ShareConsole/index.jelly`.
- [X] T028 [P] [US4] Implement an isolated optional JUnit adapter for availability, summary and escaped case detail in `core/src/main/java/jenkins/share/ShareTests.java`.
- [X] T029 [P] [US4] Implement explicit JSON POST queue submission, safe parameter reconstruction, normal queue authentication, attribution and restart reconciliation in `core/src/main/java/jenkins/share/ShareRerun.java`. Scope progress to the attempt per [data-model.md](data-model.md) fields `Re-run attempt.Grant reference`, `Re-run attempt.request identifier`, `Re-run attempt.queue item ID` and `Re-run attempt.later verified run identity`.
- [X] T030 [US4] Wire Console, Tests and Re-run availability and holder projections in `core/src/main/java/jenkins/share/ShareCreation.java`, `core/src/main/java/jenkins/share/ShareRootAction.java` and `core/src/main/resources/jenkins/share/ShareRootAction/index.jelly`. Add the exact-route POST crumb exclusion in `core/src/main/java/jenkins/share/ShareRerunCrumbExclusion.java`, enforce Origin rules and expose 202 progress only until navigation away.

## Phase 7 — US5 · Trace release evidence (P2)

**Independent test** — Open the linked scan and a deployment completed after issuance. Follow folder-qualified names, inspect permitted evidence and confirm unrelated runs, related artifacts and related re-runs are inaccessible.

- [X] T031 [P] [US5] Cover ambiguous historical causes, cycles, deletion, moves and late downstream edges in `core/src/test/java/jenkins/share/ShareLinkRelationshipTest.java`.
- [X] T032 [P] [US5] Cover folder-qualified related HTML/JSON, nested diagnostics and original-only operations against the contract in `test/src/test/java/jenkins/share/ShareLinkEvidenceTest.java`.
- [X] T033 [US5] Maintain verified incoming/outgoing cause edges on startup, registration and deletion in `core/src/main/java/jenkins/share/ShareRelationships.java` per [data-model.md](data-model.md) `Relationship.Directed pair of verified run identities`. Apply chronology and stable-anchor checks to historical edges.
- [X] T034 [US5] Integrate Related availability and per-visit traversal into `core/src/main/java/jenkins/share/ShareCreation.java` and `core/src/main/java/jenkins/share/ShareRootAction.java`. Enforce the frozen job set and current target policy before expansion, stop cycles, and render upstream ancestors and direct downstream consumers with name, number, result and segment-encoded evidence URLs. Reuse guarded Summary, Console and Tests on eligible relatives.

## Phase 8 — US6 · Deliver the result where customers work (P3)

**Independent test** — Send a Teams test, check its inert response, finish a deferred build and inspect the received result. Send one immediate link to two email recipients and verify both receive it.

- [X] T035 [P] [US6] Cover provider payloads, redirects, proxy/deadline, Mailer availability, recipient fan-out and private history in `test/src/test/java/jenkins/share/ShareLinkDeliveryTest.java`.
- [X] T036 [P] [US6] Exercise restart, success/failure/abort, retries, cancellation and offline Copy with controlled time in `test/src/test/java/jenkins/share/ShareLinkDeferredTest.java`.
- [X] T037 [P] [US6] Implement Slack, Teams, Mattermost and Google Chat adapters with validated destinations at every hop, controller proxy and overall deadline in `core/src/main/java/jenkins/share/ShareWebhooks.java`. Store the sharer's encrypted recent destinations in `core/src/main/java/jenkins/share/ShareWebhookHistory.java` per the Delivery row in [data-model.md](data-model.md).
- [X] T038 [P] [US6] Implement multi-recipient email using the installed, configured optional Mailer in `core/src/main/java/jenkins/share/ShareMail.java`.
- [X] T039 [US6] Implement durable immediate/deferred delivery worker, completion listener, lease recovery and cancellation synchronized with revocation in `core/src/main/java/jenkins/share/ShareDelivery.java`. Apply retry timing and per-destination outcomes per [data-model.md](data-model.md) fields `Delivery.Grant`, `Delivery.creator`, `Delivery.encrypted destination(s)`, `Delivery.provider`, `Delivery.timing`, `Delivery.due time`, `Delivery.attempts`, `Delivery.claimed lease`, `Delivery.status` and `Delivery.private result`.
- [X] T040 [US6] Wire equivalent delivery options into `core/src/main/java/jenkins/share/BuildShareAction.java`, `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly` and `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`. Keep Copy available, expose exact Send test status/body as inert text privately, offer recent destinations and show final failure on the link list.

## Phase 9 — Polish and cross-cutting validation

- [X] T041 [P] Emit immutable ExtensionPoint events and redacted INFO lifecycle/delivery and FINE view/download records through `core/src/main/java/jenkins/share/ShareAudit.java` at committed transitions. Check event fields, request logs and confidential destination handling in `test/src/test/java/jenkins/share/ShareLinkAuditTest.java`.
- [X] T042 [P] Add fixed weekly cohort aggregates to existing opt-in `core/src/main/java/hudson/model/UsageStatistics.java` and verify privacy and counts in `test/src/test/java/jenkins/share/ShareLinkStatisticsTest.java`.
- [X] T043 [P] Localize all holder messages and controls in `core/src/main/resources/jenkins/share/Messages.properties` and sibling bundles for fr, de, ja, ko, pt_BR, es and zh_CN. Verify language selection and English fallback in `test/src/test/java/jenkins/share/ShareLinkLocaleTest.java`.
- [X] T044 [P] Verify preview, explicit override, fresh and upgrade behavior against FR-024 in `test/src/test/java/jenkins/share/ShareLinkRolloutTest.java`, using persisted controller homes and install provenance.
- [X] T045 Run the reactor, focused suite and acceptance scenarios in `specs/001-shared-build-links/quickstart.md`. Check Surefire executed the intended cases. Exercise 40 grants every 30 seconds for 30 minutes across a policy change, profile p99 retained reused content below 64 MB, and paginate listings or bound buffers where needed.
- [ ] T046 Record unaided manufacturer, lab and auditor trial outcomes and release-gate evidence against `specs/001-shared-build-links/quickstart.md`. Hand off the specified post-LTS consenting-cohort adoption, first-view timing and ticket measurements to release owners.

## Dependencies and execution order

Setup → foundation → US1 (creation and holder entry points). US2, US3, US4 and US6 consume US1. US5 uses US1 identity and delegation plus US4 diagnostics for its full acceptance check. Complete all six stories before integrated validation. Sequence edits to shared entry points, including ShareCreation, ShareRootAction and BuildShareAction. Within a story, finish its acceptance checks before the implementation group.

## Parallel execution examples

| Story | Work that can proceed together |
|---|---|
| US1 | HTTP and CLI acceptance checks, then dialog and CLI adapters after issuance is available. |
| US2 | Control and lifecycle checks, then build, item and administrator surfaces after the lifecycle service. |
| US3 | Interval accounting checks and HTTP transfer checks. |
| US4 | Console projection, JUnit adapter and queue service before route integration. |
| US5 | Graph fixture checks and holder HTTP evidence checks. |
| US6 | Webhook adapters and Mailer integration before worker integration. |

## Implementation strategy

Demonstrate US1 first with a private build, a vendor browser and two isolated grants. Add US2 next for the second P1 checkpoint. Deliver file retrieval, lab diagnostics, related evidence and delivery in priority order, running each story's independent scenario as it lands. Use the integrated quickstart and rollout checks for the release decision.
