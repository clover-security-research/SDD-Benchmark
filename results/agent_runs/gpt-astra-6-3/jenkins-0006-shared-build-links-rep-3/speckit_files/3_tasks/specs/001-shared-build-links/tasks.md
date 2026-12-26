# Tasks: Shared Build Links

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] identifies independent work within the indicated batch. Model citations use the document's section names and prose field names. Independent checks are acceptance criteria for each increment.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Verify Java 21 and frontend prerequisites in `CONTRIBUTING.md` and establish the baseline WAR build from `specs/001-shared-build-links/quickstart.md` using `pom.xml`.
- [ ] T002 Map existing extension and asset registration points in `core/src/main/java/hudson/model/Run.java`, `core/src/main/java/jenkins/security/ResourceDomainFilter.java` and `war/pom.xml` to the plan, keeping JUnit and Mailer optional.

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T003 [P] Persist install eligibility once and implement effective controller, ancestor and job policy with exclusive updates in `core/src/main/java/jenkins/model/sharing/SharingPolicy.java` per data-model.md §Policy and run identity (`Policy.enabled`, `Policy.implicitShare`, `Policy.maxDays`, `Policy.enabledSections`, `Policy.installation decision`, `Policy.policy revision`, `Policy.job`, `Policy.folder ancestor`, `Policy.effective sections`). Apply plan defaults for preview, upgrade, uncertain and clean installs.
- [ ] T004 [P] Assign persisted InvisibleAction identities before publication and verify indexed targets in `core/src/main/java/jenkins/model/sharing/RunIdentity.java` per data-model.md §Policy and run identity (`Run.UUID`, `Location.job full name`, `Location.number`).
- [ ] T005 [P] Define immutable grant snapshots and generate bearer credentials in `core/src/main/java/jenkins/model/sharing/Grant.java` per data-model.md §Grant (`Grant.reference`, `Grant.digest`, `Grant.bearer`, `Grant.original UUID`, `Grant.label`, `Grant.creator ID`, `Grant.display snapshot`, `Grant.creation instant`, `Grant.sections`, `Grant.deadline`, `Grant.retained`, `Grant.revokedAt`, `Grant.revokedBy`, `Grant.expiredAt`, `Grant.allowance`, `Grant.views`, `Grant.firstOpenedAt`, `Grant.completed count`, `Grant.transfers`, `Grant.related grants`, `Grant.deliveries`).
- [ ] T006 Register Run.SHARE in `core/src/main/java/hudson/model/Run.java` and centralize signed-in read plus explicit or implied share checks against each ACL in `core/src/main/java/jenkins/model/sharing/ShareAccess.java`.
- [ ] T007 Implement unique digest lookup, atomic XmlFile commits, policy-before-grant locking, startup reconciliation and fail-closed recovery in `core/src/main/java/jenkins/model/sharing/GrantStore.java`. Keep network I/O outside locks.
- [ ] T008 Implement injectable time, calendar deadlines, terminal expiry, suspension and per-operation identity, scope and validity guards in `core/src/main/java/jenkins/model/sharing/GrantService.java` following data-model.md §Grant. Default unavailable capabilities to denied.
- [ ] T009 Publish isolated post-commit INFO audit callbacks and FINE usage events in `core/src/main/java/jenkins/model/sharing/ShareAudit.java` per contracts/interfaces.md. Redact secrets, parameters, destinations and holder paths from diagnostics and Jenkins-controlled request logs.

**Checkpoint** No handler can publish or resolve a grant before durable identity and policy checks succeed.

## Phase 3: User Story 1 - Share build evidence (P1, MVP)

**Goal** Create scoped links through every client and serve only authorized evidence.

**Independent check** With anonymous read off, alternate Summary and Console plus Tests grants on both roots, signed in and out. Compare HTML, JSON, direct cases, masking, polling and counts. Invalid input leaves no record.

- [ ] T010 [P] [US1] Implement optional JUnit discovery, counts and run-bound opaque case lookup with unavailable fallback in `core/src/main/java/jenkins/model/sharing/TestEvidence.java`.
- [ ] T011 [P] [US1] Build sanitized annotated and masked plain log writers with incremental byte offsets and completion in `core/src/main/java/jenkins/model/sharing/ConsoleEvidence.java`.
- [ ] T012 [P] [US1] Resolve configured resource or main context URL in `core/src/main/java/jenkins/model/sharing/ShareUrl.java` and narrowly admit share routes in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`.
- [ ] T013 [US1] Implement shared creation validation, availability providers, lifetime preview, retention, atomic publication and one-time URL return in `core/src/main/java/jenkins/model/sharing/CreateShare.java`. Reject missing roots, unknown fields and invalid combinations before writes.
- [ ] T014 [US1] Attach transient run actions and implement authenticated crumb-protected create POST with contract fields and 201/400/403/404 responses in `core/src/main/java/jenkins/model/sharing/SharedLinksAction.java`.
- [ ] T015 [P] [US1] Implement share-build JOB NUMBER with stdin JSON, URL stdout and sanitized nonzero failures in `core/src/main/java/hudson/cli/ShareBuildCommand.java`.
- [ ] T016 [P] [US1] Document Pipeline REST creation using BUILD_URL, bound API credentials, tracing disabled and private response capture in `specs/001-shared-build-links/quickstart.md`.
- [ ] T017 [P] [US1] Wire sidebar and overflow Share to `core/src/main/resources/jenkins/model/sharing/SharedLinksAction/dialog.jelly` and `src/main/js/share-build.js`. Require label, lock Summary, explain five initially unchecked options, disable unavailable ones, warn about unmasked logs, preview presets/custom expiry or retention and offer Copy.
- [ ] T018 [US1] Project all contract Summary fields, safe causes, descriptions and selected evidence into immutable HTML and JSON data in `core/src/main/java/jenkins/model/sharing/ShareProjection.java`. Strip active markup, external resources and ordinary Jenkins navigation.
- [ ] T019 [US1] Implement closed sessionless UnprotectedRootAction routing in `core/src/main/java/jenkins/model/sharing/ShareRoot.java` for GET/HEAD, local assets, original HTML, api/json, console, text, progress and test routes. Apply contract headers, 404/410 and guards on every request, prevent model traversal and count original opens only.
- [ ] T020 [US1] Render label-titled standalone evidence, cases and text download in `core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly` with `src/main/scss/shared-build.scss` and `src/main/js/shared-build.js`. Poll running logs every five seconds until complete and exclude Jenkins chrome.

## Phase 4: User Story 2 - Control access over time (P1)

**Goal** Manage link lifetimes, inherited restrictions and inventories independently of creator survival.

**Independent check** Use two folders and a departed creator. Toggle policies, keep and release, change maxima, extend, copy and bulk revoke with a controlled clock. Verify first-request denial, unaffected links, restart, moves and deletion followed by name reuse.

- [ ] T021 [P] [US2] Expose implicit Share through GlobalSecurityConfiguration in `core/src/main/java/jenkins/model/sharing/ShareSecurity.java` and `core/src/main/resources/jenkins/model/sharing/ShareSecurity/config.jelly`. Honor explicit matrix and folder grants.
- [ ] T022 [P] [US2] Add Configure-checked JobProperty and folder subtree registry action in `core/src/main/java/jenkins/model/sharing/ShareRestrictions.java` and `core/src/main/resources/jenkins/model/sharing/ShareRestrictions/config.jelly`. Enforce inherited denials on creation and access.
- [ ] T023 [US2] Journal and replay policy and keep transitions in `core/src/main/java/jenkins/model/sharing/GrantTransitions.java` and hook `core/src/main/java/hudson/model/Run.java` keepLog changes per data-model.md §Grant (`Transition.effective time`). Materialize elapsed expiry first, clamp on reductions and prevent revival.
- [ ] T024 [US2] Handle move barriers, subtree location and restriction migration, orphan reconciliation and run/item deletion cleanup in `core/src/main/java/jenkins/model/sharing/ShareLifecycle.java`, including edges and pending work.
- [ ] T025 [US2] Add run-scoped POST extend, copy and revoke in `core/src/main/java/jenkins/model/sharing/SharedLinksAction.java` with contract ownership checks, fresh reviewed grants, reset usage, fresh recipients and audit events.
- [ ] T026 [P] [US2] Render live Share-authorized build rows with all FR-021 fields and permitted controls in `core/src/main/resources/jenkins/model/sharing/SharedLinksAction/index.jelly`.
- [ ] T027 [P] [US2] Implement Configure-only job Shared links tab, live inventory and job-scoped revocation in `core/src/main/java/jenkins/model/sharing/JobShares.java` and `core/src/main/resources/jenkins/model/sharing/JobShares/index.jelly`.
- [ ] T028 [P] [US2] Implement Administer-only ManagementLink, global switches and maximum, all-state inventory, job/creator/expiry filters and validated single or bulk POST revocation in `core/src/main/java/jenkins/model/sharing/ManageShares.java` and `core/src/main/resources/jenkins/model/sharing/ManageShares/index.jelly`.

## Phase 5: User Story 3 - Download firmware (P2)

**Goal** Resume large original archives under one link allowance.

**Independent check** Interrupt and resume a 3 GB file, compare checksum and filename, overlap ranges, restart and race two files for the last of three completions. Verify bounded memory, expiry denial, exhaustion and working Summary.

- [ ] T029 [P] [US3] Enumerate safe VirtualFile archives through ArtifactManager, exclude escapes and symlinks and resolve scoped file IDs in `core/src/main/java/jenkins/model/sharing/ArchiveEvidence.java`.
- [ ] T030 [P] [US3] Implement persistent transfer state in `core/src/main/java/jenkins/model/sharing/Transfer.java` per data-model.md §Transfer (`Transfer.handle`, `Transfer.grant`, `Transfer.original archived path`, `Transfer.immutable file version`, `Transfer.size`, `Transfer.backend version`, `Transfer.content digest`, `Transfer.byte intervals`, `Transfer.in-flight lease`, `Transfer.completion status`).
- [ ] T031 [US3] Implement atomic reservations, flushed coverage checkpoints, disconnect release, restart recovery, empty file completion, replay prevention and once-only audited counting in `core/src/main/java/jenkins/model/sharing/TransferService.java`.
- [ ] T032 [US3] Register archive availability and allowance validation in `core/src/main/java/jenkins/model/sharing/CreateShare.java` and `core/src/main/resources/jenkins/model/sharing/SharedLinksAction/dialog.jelly`. Add original-only listings and stable resume URLs to `core/src/main/java/jenkins/model/sharing/ShareProjection.java` and `core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly`.
- [ ] T033 [US3] Route guarded original downloads from `core/src/main/java/jenkins/model/sharing/ShareRoot.java` to `core/src/main/java/jenkins/model/sharing/ArchiveDownload.java` with bounded streaming, free HEAD, contract filename and long range headers, 200/206/416, contention Retry-After and exact FR-012 exhaustion notice in both section and 409 response.

## Phase 6: User Story 4 - Trace release evidence (P2)

**Goal** Traverse eligible live connections without job browsing.

**Independent check** Complete a later nested deployment and follow it through cycles. Check duplicate suppression, blocked branches, creator departure, unrelated direct addresses and absence of files and retries.

- [ ] T034 [P] [US4] Index creation, completion and historical UpstreamCause observations, including embedded causes, with restart reconciliation and ambiguous replacement rejection in `core/src/main/java/jenkins/model/sharing/ConnectionIndex.java` per data-model.md §Connections (`Connections.upstream UUID`, `Connections.downstream UUID`).
- [ ] T035 [P] [US4] Implement segment-wise nested job path encoding and strict number parsing in `core/src/main/java/jenkins/model/sharing/RelatedPath.java`.
- [ ] T036 [US4] Recompute recursive upstream and direct downstream sets per load in `core/src/main/java/jenkins/model/sharing/RelatedEvidence.java`. Traverse from original with visited identities, prune excluded branches and persist first admission using verified current creator ACLs per data-model.md §Connections (`Connections.admitted target UUIDs`).
- [ ] T037 [US4] Wire eligibility into `core/src/main/java/jenkins/model/sharing/CreateShare.java` and reachable-only related routes into `core/src/main/java/jenkins/model/sharing/ShareRoot.java`. Render names, numbers, results and further links in `core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly` using `core/src/main/java/jenkins/model/sharing/ShareProjection.java` with intersected Summary, Console and Tests scopes for HTML and JSON.

## Phase 7: User Story 5 - Retry a device test (P2)

**Goal** Delegate one attributed retry per confirmation without new evidence access.

**Independent check** Submit a device choice twice with one nonce. Inspect one queue entry, preserved protected values, exact cause and progress. Invalid edits, disabled jobs and queue vetoes schedule nothing.

- [ ] T038 [P] [US5] Implement confirmation consumption and progress lookup in `core/src/main/java/jenkins/model/sharing/RetryConfirmation.java` per data-model.md §Delivery and retry (`Retry.link reference`, `Retry.original UUID`, `Retry.expiry`, `Retry.consumed flag`, `Retry.queue ID`, `Retry.progress handle`, `Retry.state`).
- [ ] T039 [P] [US5] Bind only original plain string and choice edits against unchanged current definitions, preserving untouched typed values privately in `core/src/main/java/jenkins/model/sharing/RetryParameters.java`.
- [ ] T040 [US5] Require Job/Build and supported buildability at delegation in `core/src/main/java/jenkins/model/sharing/CreateShare.java`. Recheck under guard and call Queue.schedule2 with normal authorization, fresh actions, unique queue identity and exact FR-014 cause in `core/src/main/java/jenkins/model/sharing/RetryService.java`.
- [ ] T041 [US5] Add original-only same-origin nonce POST, narrow CrumbExclusion and guarded status GET in `core/src/main/java/jenkins/model/sharing/ShareRoot.java` and `core/src/main/java/jenkins/model/sharing/RetryEndpoint.java` with contract 202/400/409 responses. Follow queue cancellation and Run.getQueueId via listeners.
- [ ] T042 [US5] Render Run again and permitted edits in `core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly` and poll only queue state, number and evolving result until terminal or navigation in `src/main/js/shared-build.js`.

## Phase 8: User Story 6 - Deliver a result (P3)

**Goal** Send immediately or on completion and report destination failures privately.

**Independent check** Use fake transports to inspect rejected test bodies, timeout, redirects, isolated history and Mailer availability. Abort a deferred build, restart between retries and verify failure rows and invalidation suppression.

- [ ] T043 [P] [US6] Implement encrypted destination records and private UserProperty history in `core/src/main/java/jenkins/model/sharing/Delivery.java` and `core/src/main/java/jenkins/model/sharing/WebhookHistory.java` per data-model.md §Delivery and retry (`Delivery.ID`, `Delivery.type`, `Delivery.endpoint`, `Delivery.address`, `Delivery.timing`, `Delivery.attempt count`, `Delivery.due instant`, `Delivery.state`, `Delivery.failure category`, `UserProperty.webhook URLs`).
- [ ] T044 [P] [US6] Implement optional configured Mailer discovery and per-address messages in `core/src/main/java/jenkins/model/sharing/EmailTransport.java`.
- [ ] T045 [P] [US6] Build four provider cards and proxy-aware HTTP transport in `core/src/main/java/jenkins/model/sharing/WebhookTransport.java`. Enforce all contract destination, regional redirect and timeout rules and expose approved Mattermost origins in `core/src/main/java/jenkins/model/sharing/ManageShares.java` and `core/src/main/resources/jenkins/model/sharing/ManageShares/index.jelly`.
- [ ] T046 [US6] Validate delivery arrays before publication in `core/src/main/java/jenkins/model/sharing/CreateShare.java` and implement authenticated test POST in `core/src/main/java/jenkins/model/sharing/SharedLinksAction.java` using identical validation. Return exact transient status/body or connection errors.
- [ ] T047 [US6] Implement durable immediate and terminal-result dispatch, RunListener wakeup, AsyncPeriodicWork claims, startup recovery, pre-send validity, cancellation, retries and sanitized audit outcomes in `core/src/main/java/jenkins/model/sharing/DeliveryWorker.java`. Remove encrypted bearer when pending work ends.
- [ ] T048 [US6] Wire fresh recipients, caller-only recent channels, deferred timing and inert test feedback into `core/src/main/resources/jenkins/model/sharing/SharedLinksAction/dialog.jelly` and `src/main/js/share-build.js`. Surface per-destination failures in `core/src/main/resources/jenkins/model/sharing/SharedLinksAction/index.jelly`.

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T049 [P] Aggregate deletion-independent opt-in cohorts in `core/src/main/java/jenkins/model/sharing/ShareStatistics.java` and `core/src/main/java/hudson/model/UsageStatistics.java` per data-model.md §Grant (`Weekly creation cohorts.totals`, `Weekly creation cohorts.section counts`, `Weekly creation cohorts.delivery counts`, `Weekly creation cohorts.distinct first opens`). Report opened fraction without identifiers.
- [ ] T050 [P] Localize all holder messages in `core/src/main/resources/jenkins/model/sharing/Messages.properties` and sibling Messages_{fr,de,es,pt_BR,ja,zh_CN,it}.properties bundles with English fallback.
- [ ] T051 [P] Document proxy log redaction, bearer forwarding, delivery crash semantics and separate consenting-partner SC-001–004 observations in `specs/001-shared-build-links/quickstart.md`.
- [ ] T052 Execute the acceptance matrix in `specs/001-shared-build-links/quickstart.md` on JDK 21 and 25, including optional plugin absence, both roots, audit privacy and SC-005 with 40 clients every 30 seconds for ten minutes. Require zero scope mismatches and immediate denial after withdrawal.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → {US3, US4, US5, US6} → Polish. US2 builds on the run action. Later stories use lifecycle controls and can ship independently of one another. Follow task order within each phase except for the batches below. Serialize shared creation, routing and view edits across stories.

## Parallel examples

| Story | Independent batch |
| --- | --- |
| US1 | T010–T012, then T015–T017 after T014 |
| US2 | T021–T022, then T026–T028 after T025 |
| US3 | T029 and T030 |
| US4 | T034 and T035 |
| US5 | T038 and T039 |
| US6 | T043–T045 |

## Implementation Strategy

Demonstrate US1 first on a disposable controller with optional capabilities disabled until implemented. Complete US2 before wider rollout. Deliver downloads, traversal, retry and delivery incrementally, repeating each independent check after integration. Finish with T049–T051 in parallel and T052 last. Track post-LTS outcomes separately from implementation acceptance.
