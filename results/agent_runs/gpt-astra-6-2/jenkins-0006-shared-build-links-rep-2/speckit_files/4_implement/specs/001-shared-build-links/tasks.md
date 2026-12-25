---
description: "Implementation tasks for Shared Build Links"
---

# Tasks: Shared Build Links

Use [the plan](plan.md) and [specification](spec.md) with the [route contract](contracts/shared-build-links.md), [research decisions](research.md), [persistent model](data-model.md) and [validation guide](quickstart.md). Paths start at the repository root. A parallel marker applies once the prerequisites listed below are ready. Write each story's acceptance tests first and confirm the new behavior is missing before implementing it.

## Phase 1 — Setup

Prepare the existing Maven test harness for independent signed-out journeys.

- [X] T001 Prepare disposable controller, signed-out client, scoped users, controllable time and two folder jobs with overlapping build numbers, using the pinned harness dependencies in `test/src/test/java/jenkins/share/SharedBuildLinkFixtures.java`.

## Phase 2 — Foundation

Provide durable identity, policy and per-request admission for every story.

- [X] T002 [P] Persist the hidden RunAction2 and reconcile its locator on startup, copy, move (including descendants) and deletion. Verify identity on lookup and purge deleted grants in `core/src/main/java/jenkins/share/BuildIdentity.java`. Apply [data-model.md](data-model.md) fields `Build identity.random immutable ID`, `Build identity.current job full name`, `Build identity.number`.

- [X] T003 [P] Persist controller and inherited item settings. Initialize from InstallUtil history before version markers advance, covering fresh, upgrade and wizard-bypass paths. Enforce the expiry clamp during and after a maximum reduction in `core/src/main/java/jenkins/share/SharingPolicy.java`. Apply [data-model.md](data-model.md) fields `Policy.Controller enabled`, `Policy.allowed-section flags`, `Policy.maximum days`, `Policy.read implication`, `Policy.suspension by stable item identity`.

- [X] T004 Declare Run/Share and expose a common eligibility check in the sharing policy using authenticated Job/Read, effective grants and the configurable read implication in `core/src/main/java/hudson/model/Run.java`.

- [X] T005 Persist atomic XmlFile records, generate and resolve bearers, restore indexes on startup and serialize mutations in policy, run, link lock order. Commit before returning success in `core/src/main/java/jenkins/share/ShareRepository.java`. Apply [data-model.md](data-model.md) fields `Shared link.Internal audit reference`, `Shared link.digest of a 256-bit SecureRandom URL-safe bearer`, `Shared link.source identity`, `Shared link.trimmed nonempty label`, `Shared link.creator ID`, `Shared link.display snapshot`, `Shared link.creation time`, `Shared link.last lifetime anchor`, `Shared link.expiry instant`, `Shared link.selected sections`, `Shared link.cap`, `Shared link.views`, `Shared link.opened-once`, `Shared link.completed downloads`, `Shared link.revocation actor/time`, `Shared link.recoverable URL material`.

- [X] T006 Resolve verified live runs and effective sections for every holder request before conditional or range handling. Distinguish missing (404) and inactive (410), keep expiry and revocation terminal, and support reversible suspension independent of creator identity in `core/src/main/java/jenkins/share/ShareAccess.java`.

- [X] T007 Provide post-commit audit extension and jenkins.share INFO lifecycle/delivery and FINE usage events using only the internal reference and specified context. Exclude bearer paths, destinations and response bodies in `core/src/main/java/jenkins/share/ShareAuditListener.java`.

## Phase 3 — US1 Show a vendor one build (P1, MVP)

With anonymous read disabled, alternate two differently scoped links in HTML and JSON. Follow masked console updates to completion after removing the creator.

- [X] T008 [P] [US1] Cover inherited and withdrawn permission, form/JSON/CLI parity, atomic validation, configured origin/context path and CLI stdout/errors in `test/src/test/java/jenkins/share/SharedBuildLinkCreationTest.java`.

- [X] T009 [P] [US1] Exercise alternating scopes, masked annotated/plain logs, running-to-finished polling, both origins and creator removal per quickstart scenario 1 in `test/src/test/java/jenkins/share/SharedBuildLinkHolderTest.java`.

- [X] T010 [US1] Validate all creation fields and section availability per the contract, default to Summary, resolve expiry in controller time, persist once and construct the immediately copyable URL. Enable optional capabilities as their providers become available in `core/src/main/java/jenkins/share/ShareCreationService.java`.

- [X] T011 [P] [US1] Expose permission-filtered Run actions in sidebar and overflow, authenticated form and JSON POST create (201 URL or validation error), using normal crumb/API-token handling in `core/src/main/java/jenkins/share/BuildShareAction.java`.

- [X] T012 [P] [US1] Implement create-share-link with every named option and success/error convention in the creation contract using the shared service in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`.

- [X] T013 [US1] Render label, mandatory summary, section explanations and availability reasons, expiry presets/custom date, cap, optional delivery controls and Copy result in `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`.

- [X] T014 [US1] Mount explicit sessionless holder HTML/JSON and section routes with no-store and no-referrer. Build one fresh scoped projection with all FR-006 summary fields, inert descriptions/causes and scoped links. Count successful root reads atomically, excluding polls/assets in `core/src/main/java/jenkins/share/ShareRootAction.java`.

- [X] T015 [P] [US1] Admit only canonical holder routes and dedicated assets on the resource origin and redact bearer paths from request logging in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`.

- [X] T016 [P] [US1] Stream complete masked Run log as safe annotated output or plain-text attachment, supporting incremental offsets and completion state in `core/src/main/java/jenkins/share/ShareConsole.java`.

- [X] T017 [US1] Render localized label-titled Jenkins header and logo, summary and effective sections without job navigation. Poll the included running console every five seconds until completion using scoped assets in `core/src/main/resources/jenkins/share/ShareRootAction/index.jelly`.

## Phase 4 — US2 Control outstanding links (P1)

Revoke a viewed link and check the next HTML, JSON and download request. Suspend and resume its parent folder while a sibling remains accessible.

- [X] T018 [US2] Cover quickstart scenario 2, permanent revocation, extension/duplication permissions, maximum changes, install defaults, folder inheritance, restart, move and delete/recreate in `test/src/test/java/jenkins/share/SharedBuildLinkControlTest.java`.

- [X] T019 [US2] Implement live creator extension, creation-eligible duplication with new label, independent counters and cleared delivery, and permission-checked individual/bulk revocation using internal references and durable audit events in `core/src/main/java/jenkins/share/ShareManagementService.java`.

- [X] T020 [P] [US2] Add live list with all FR-017 fields and permitted POST controls for extend, share again and revoke, bound to management handlers on the build action in `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`.

- [X] T021 [P] [US2] Provide Job/Configure Shared links tab, job-wide revocation and configurable job/folder suspension views and handlers with per-target POST checks in `core/src/main/java/jenkins/share/JobShareAction.java`.

- [X] T022 [P] [US2] Add Overall/Administer management page with retained-list job/sharer/expiry filters, individual/bulk revoke and controller settings. Bind read implication in Configure Global Security and recheck permissions on updates in `core/src/main/java/jenkins/share/ShareManagementLink.java`.

## Phase 5 — US3 Deliver limited firmware downloads (P2)

Interrupt and resume one file, complete two more against a cap of three and verify the next download reports exhaustion while Summary remains available.

- [X] T023 [P] [US3] Cover quickstart scenario 3, byte comparison, range/HEAD contract, overlapping ranges, empty files, restart, interrupted writes and concurrent final-slot admission in `test/src/test/java/jenkins/share/SharedBuildLinkDownloadTest.java`.

- [X] T024 [P] [US3] Exercise interval coalescing, validator changes, cancellation, bounded progress commits and one-time completion with a controllable clock in `core/src/test/java/jenkins/share/TransferAccountingTest.java`.

- [X] T025 [US3] Implement per-link admission and per-transfer serialization with durable progress, reservation recovery and atomic completion after successful write and flush in `core/src/main/java/jenkins/share/TransferCoordinator.java`. Apply [data-model.md](data-model.md) fields `Transfer.Link`, `Transfer.opaque transfer ID`, `Transfer.archived path`, `Transfer.file version/size`, `Transfer.merged delivered intervals`, `Transfer.reservation`, `Transfer.completed flag`.

- [X] T026 [US3] Connect original-run artifact availability, HTML/JSON listing and scoped GET/HEAD to ArtifactManager VirtualFile. Canonicalize paths, stream original-name attachments with validators and contract range statuses, render the exact exhaustion text and return 409 on exhausted downloads in `core/src/main/java/jenkins/share/ShareArtifacts.java`.

## Phase 6 — US4 Diagnose and retry a test run (P2)

Open a failing case signed out, edit a valid device choice, observe queued then running status, and verify history attribution and preservation of the hidden parameter.

- [X] T027 [P] [US4] Cover quickstart scenario 4, paused executor, queue refusal/cancellation, invalid or hidden-field edits, lost authorization and GET with no queue side effect in `test/src/test/java/jenkins/share/SharedBuildLinkRetryTest.java`.

- [X] T028 [P] [US4] Verify escaped case output, excluded sections, optional JUnit installed/absent and matching HTML/JSON projections in `test/src/test/java/jenkins/share/SharedBuildLinkCasesTest.java`.

- [X] T029 [P] [US4] Probe installed JUnit through an optional class-loader bridge, expose availability and render scoped summary/case handlers and links from the holder projection in `core/src/main/java/jenkins/share/ShareTests.java`.

- [X] T030 [P] [US4] Implement escaped build-history attribution with the exact FR-013 label and creator wording in `core/src/main/java/jenkins/share/ShareLinkCause.java`.

- [X] T031 [US4] Wire explicit bearer-bound POST and narrowly scoped crumb exemption to ParameterizedJobMixIn with ordinary queue authorization, validated edits and preserved opaque values. Implement 202/409 responses and scoped status lookup in `core/src/main/java/jenkins/share/ShareRetry.java`. Apply [data-model.md](data-model.md) fields `Retry submission.Unpredictable status key`, `Retry submission.submitted job`, `Retry submission.link`, `Retry submission.queue item ID`, `Retry submission.eventual run identity/number`, `Retry submission.result`.

- [X] T032 [US4] Expose permitted string/choice edits, submit Run again, and poll only the visit-scoped status handle for queue state, number and progressing result in `core/src/main/resources/jenkins/share/ShareRootAction/rerun.jelly`.

## Phase 7 — US5 Trace release evidence (P2)

Follow a newly connected downstream build in a folder, then its permitted relationships. An unrelated build with the same number returns 404.

- [X] T033 [US5] Cover quickstart scenario 5 including deep HTML/JSON/section URLs, stale or deleted evidence, cycles, duplicate paths and original-only operations in `test/src/test/java/jenkins/share/SharedBuildLinkRelatedTest.java`.

- [X] T034 [P] [US5] Bootstrap cause-backed reverse lookup from existing histories, update on events, repair gaps at read time and validate provenance after moves/deletions in `core/src/main/java/jenkins/share/RelatedBuildIndex.java`. Apply [data-model.md](data-model.md) fields `Related evidence.Directed upstream-to-downstream edges`, `Related evidence.stable run identities`, `Related evidence.upstream causes`.

- [X] T035 [P] [US5] Render scoped relationship links with job name, number and result using the named folder-aware route contract in `core/src/main/resources/jenkins/share/ShareRootAction/related.jelly`.

- [X] T036 [US5] Connect creation availability, listing and deep handlers to fresh verified reachability from the original. Apply recursive upstream/direct downstream at each node with cycle/dedup guards. Stop at disabled nodes and restrict related HTML/JSON/subpaths to allowed evidence in `core/src/main/java/jenkins/share/ShareRelated.java`.

## Phase 8 — US6 Send results where the recipient works (P3)

Test a Teams destination, schedule a running build, finish it and inspect the card and recorded status. Use controlled failures to exercise retries.

- [X] T037 [P] [US6] Exercise all providers, Mailer installed/absent, per-user history, inert diagnostics, redirect validation, proxy and total timeout in `test/src/test/java/jenkins/share/SharedBuildLinkDeliveryTest.java`.

- [X] T038 [P] [US6] Cover quickstart scenario 6 terminal results, restart gaps, stale claims, retry delays, revocation and inspectable final failure in `test/src/test/java/jenkins/share/SharedBuildLinkOutboxTest.java`.

- [X] T039 [P] [US6] Implement provider-specific cards and sample sends for Slack, Teams, Mattermost and Google Chat, approved HTTPS host/path checks including each redirect and admin-configured tenant origins, controller proxy and one 30-second deadline in `core/src/main/java/jenkins/share/ChatDelivery.java`.

- [X] T040 [P] [US6] Probe optional Mailer configured SMTP session, validate one or more recipients and send labeled build/result/URL messages in `core/src/main/java/jenkins/share/MailDelivery.java`.

- [X] T041 [P] [US6] Persist owner-only webhook suggestions on the sharer UserProperty in `core/src/main/java/jenkins/share/RecentDestinations.java`. Apply [data-model.md](data-model.md) fields `Recent destinations.encrypted webhook URLs`, `Recent destinations.last use`.

- [X] T042 [US6] Atomically record creation with pending delivery, dispatch immediate or after any terminal result, serialize and recover claims, recheck liveness before sending, retry after successive 1/5/15 minutes, and publish sanitized status and audit events in `core/src/main/java/jenkins/share/DeliveryOutbox.java`. Apply [data-model.md](data-model.md) fields `Delivery outbox.Link reference`, `Delivery outbox.provider`, `Delivery outbox.encrypted destination`, `Delivery outbox.timing`, `Delivery outbox.attempt number`, `Delivery outbox.next due instant`, `Delivery outbox.status`, `Delivery outbox.sanitized outcome`.

- [X] T043 [US6] Wire creation UI, JSON and CLI delivery options to provider validation and outbox. Add permission-checked Send test POST with exact status/body as inert requester-only text or connection diagnostic, history suggestions and build-list outcomes in `core/src/main/resources/jenkins/share/BuildShareAction/delivery.jelly`.

## Phase 9 — Polish and cross-cutting verification

Integrate localization and opt-in reporting, then run the release acceptance scenarios.

- [X] T044 [P] Integrate durable idempotent creation-week aggregates across restart/deletion with the existing opt-in payload and no holder identifiers in `core/src/main/java/hudson/model/UsageStatistics.java`. Apply [data-model.md](data-model.md) fields `Usage and audit.Per-creation-week totals for links`, `Usage and audit.section selections`, `Usage and audit.destination types`, `Usage and audit.first-open count`, `Usage and audit.fraction`.

- [X] T045 [P] Externalize holder strings and supply sibling French, German, Spanish, Brazilian Portuguese, Japanese, Korean and Simplified Chinese bundles, verifying all eight locales and standard fallback in `core/src/main/resources/jenkins/share/Messages.properties`.

- [X] T046 [P] Exercise SC-005 with 40 mixed scopes, HTML/JSON every 30 seconds for at least 100 rounds, verify isolation each round and measure nearest-rank p99 retained reusable content below 64,000,000 bytes in `test/src/test/java/jenkins/share/SharedBuildLinkScopeLoadTest.java`.

- [X] T047 Execute the build and all signed-out journeys against the validation guide, including install gates at 2.543/2.545, restart and optional-plugin fixtures. Verify sanitized events, opt-in metrics and SC-004/005. Record SC-001–003 as field measurements at the specified LTS review dates in `specs/001-shared-build-links/quickstart.md`.

## Dependencies and execution order

Setup → foundation → US1. US2, US3, US4, US5 and US6 each extend the US1 creation/holder surface. US5 can verify Summary and Console independently, then verify related Tests once US4 is integrated. US2 can check inactive download paths immediately and repeat with a previously served file after US3. Integrate shared action, projection and form changes sequentially. Complete all stories before final acceptance.

## Parallel execution examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | Write creation and holder harness suites together. After the service exists, implement CLI and build action separately. |
| US2 | After the management service, implement build, job and admin controls in separate files. |
| US3 | Write transfer accounting and HTTP harness cases together before implementing the coordinator. |
| US4 | Write the cases and queue suites together, then build the JUnit bridge alongside history attribution. |
| US5 | After defining acceptance cases, implement the reverse index alongside the relationship view using the route contract. |
| US6 | After defining delivery cases, build chat, Mailer and per-user history independently before wiring dispatch. |

## Implementation strategy

Demonstrate US1 first with two live links to the same build and anonymous read disabled. Add US2 before partner preview so operators can withdraw access. Deliver downloads, diagnosis/retry and related evidence as independently validated increments, then add delivery. Run the full validation guide before weekly enablement.
