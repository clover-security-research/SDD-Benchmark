# Tasks: Shared Build Links

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/shared-links.md](contracts/shared-links.md) and [quickstart.md](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within the stated batch. Model citations use Entity.field with the prose names in each bold model entry. Time rules apply to Link and Policy. Each story starts with contract coverage. Confirm failures before implementing and rerun at its checkpoint.

## Phase 1 — Setup

- [ ] T001 Check Java 21, Maven and frontend prerequisites in CONTRIBUTING.md and baseline the reactor using specs/001-shared-build-links/quickstart.md.
- [ ] T002 Prepare reusable JenkinsRule fixtures with anonymous read off, two folders, roles, controllable time and optional plugins from test/pom.xml in test/src/test/java/jenkins/model/sharing/SharedBuildLinkFixtures.java.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Declare Run.SHARE in core/src/main/java/hudson/model/Run.java with RUN scope and administrator implication.
- [ ] T004 [P] Persist installation-aware defaults and inherited settings in core/src/main/java/jenkins/model/sharing/SharingPolicy.java following research.md rollout including preview and uncertain upgrades. Apply data-model.md `Policy.global enable`, `Policy.default read implication`, `Policy.optional flag mask`, `Policy.maximum days`, `Policy.disabled item roots`, `Policy.effective enable`, `Policy.effective sections`.
- [ ] T005 [P] Implement private atomic XmlFile records, digest lookup, per-link locking and fail-closed reads in core/src/main/java/jenkins/model/sharing/LinkStore.java. Apply data-model.md `Link.public audit reference`, `Link.SHA-256 lookup digest`, `Link.bearer`, `Link.label`, `Link.creator ID`, `Link.display snapshot`, `Link.creation instant`, `Link.selected flags`, `Link.expiry`, `Link.revocation actor/time`, `Link.allowance`, `Link.completed count`, `Link.views`, `Link.first-open instant`, `Link.recoverable bearer`.
- [ ] T006 Persist RunAction2 and rebuild verified unique identities on startup in core/src/main/java/jenkins/model/sharing/BuildBinding.java. Handle subtree moves and deletion via listeners, invalidating before cascading cleanup including policy roots. Apply data-model.md `Build binding.UUID`, `Build binding.current job full name`, `Build binding.number`.
- [ ] T007 Centralize signed-in read and effective Share ACL checks plus fresh binding, policy and deadline decisions under coordinated locks in core/src/main/java/jenkins/model/sharing/SharingAccess.java. Separate holder rights from session and creator permissions. Apply data-model.md `Link.expiry`, `Link.selected flags`. Apply data-model.md `Policy.effective sections`.
- [ ] T008 Provide post-commit INFO events and isolated ExtensionPoint notifications with contract fields and FINE usage logs in core/src/main/java/jenkins/model/sharing/SharingAudit.java. Exclude bearer and destination data.

## Phase 3 — User Story 1 — Share a build with a vendor (P1, MVP)

**Goal** Create independent links through three channels and deliver limited files.

### Tests

- [ ] T009 [P] [US1] Compare dialog, CLICommandInvoker and REST success, invalid inputs, ACL denial and trusted roots in test/src/test/java/jenkins/model/sharing/SharedBuildLinkCreationTest.java.
- [ ] T010 [P] [US1] Exercise signed-out HTML/JSON parity, alternating scopes, resource origin, response headers, 404/410 and forbidden traversal in test/src/test/java/jenkins/model/sharing/SharedBuildLinkHolderTest.java.
- [ ] T011 [P] [US1] Cover range contract, concurrent last slot, empty files, interruption, version changes and restart recovery in test/src/test/java/jenkins/model/sharing/SharedBuildLinkTransferTest.java.


### Implementation

- [ ] T012 [US1] Validate contract fields, availability and retained or confirmation-relative lifetime using injected time in core/src/main/java/jenkins/model/sharing/LinkCreation.java. Default to capped seven days using custom date when needed, reject unsupported providers until wired, commit before returning trusted URL and audit creation. Apply data-model.md `Link.label`, `Link.creation instant`, `Link.selected flags`, `Link.expiry`, `Link.allowance`, `Link.bearer`, `Link.creator ID`, `Link.display snapshot`.
- [ ] T013 [P] [US1] Expose authenticated crumb-protected create POST with contract JSON and errors through transient core/src/main/java/jenkins/model/sharing/BuildLinksAction.java and authorized sidebar/overflow entry.
- [ ] T014 [P] [US1] Implement stdin creation, stdout JSON and error exits in core/src/main/java/hudson/cli/ShareBuildCommand.java with help in core/src/main/resources/hudson/cli/ShareBuildCommand/shortDescription.properties.
- [ ] T015 [US1] Build the localized form with section explanations, disabled states, expiry preview and one-time Copy in core/src/main/resources/jenkins/model/sharing/BuildLinksAction/index.jelly and src/main/js/pages/shared-build-links.js.
- [ ] T016 [US1] Implement explicit UnprotectedRootAction dispatch, contract headers and errors before any response in core/src/main/java/jenkins/model/sharing/ShareRoot.java. Restrict resource exceptions to canonical routes and dedicated assets and redact paths in core/src/main/java/jenkins/security/ResourceDomainFilter.java.
- [ ] T017 [US1] Project only contract Summary fields and eligible child links into JSON and standalone escaped Jenkins-styled core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly via core/src/main/java/jenkins/model/sharing/Evidence.java. Count successful landing opens atomically excluding polling and refresh. Apply data-model.md `Link.views`, `Link.first-open instant`.
- [ ] T018 [US1] Implement durable reservation, interruption, resume, interval merging, final flush settlement and uncertain crash quarantine in core/src/main/java/jenkins/model/sharing/TransferLedger.java. Apply data-model.md `Transfer.link`, `Transfer.archive-relative path`, `Transfer.stable file version`, `Transfer.length`, `Transfer.opaque continuation`, `Transfer.merged written byte intervals`, `Transfer.active claim`, `Transfer.pending completion`. Apply data-model.md `Link.allowance`, `Link.completed count`.
- [ ] T019 [US1] Wire original-only VirtualFile listing and bounded downloads in core/src/main/java/jenkins/model/sharing/ArtifactRoutes.java and core/src/main/java/jenkins/model/sharing/ShareRoot.java. Check containment and symlinks, implement contract HEAD, Range, Transfer-Id and default continuation, safe names, 409/416 and FR-012 list and 403 responses.


**Checkpoint** Signed out, resume one file and finish two more. Deny a fourth while both Summaries remain usable and the narrower URL exposes no files.


## Phase 4 — User Story 2 — Control access throughout a link's lifetime (P1)

**Goal** Support scoped withdrawal, duplication and predictable lifetime changes.

### Tests

- [ ] T020 [P] [US2] Exercise matrix and folder ACLs, all management POST scopes, filtered bulk actions, list redaction and sibling isolation in test/src/test/java/jenkins/model/sharing/SharedBuildLinkManagementTest.java.
- [ ] T021 [P] [US2] Use RestartableJenkinsRule and a controlled clock for rollout, exact deadlines, retention, maximum changes, creator removal, moves, copied IDs and deletion/recreation in test/src/test/java/jenkins/model/sharing/SharedBuildLinkLifecycleTest.java.


### Implementation

- [ ] T022 [US2] Journal explicit keepLog transitions in core/src/main/java/hudson/model/Run.java and reconcile retention and maximum reductions before reads after restart in core/src/main/java/jenkins/model/sharing/LinkLifetime.java. Preserve terminal states. Apply data-model.md `Policy.maximum days`, `Policy.change instant`. Apply data-model.md `Link.expiry`.
- [ ] T023 [US2] Implement scoped creator extension, independent Share again and role-checked revocation even during suspension in core/src/main/java/jenkins/model/sharing/LinkManagement.java with post-commit audit. Apply data-model.md `Link.expiry`, `Link.revocation actor/time`, `Link.label`, `Link.creator ID`, `Link.selected flags`, `Link.allowance`, `Link.completed count`, `Link.views`, `Link.first-open instant`.
- [ ] T024 [P] [US2] Add live build list with FR-018 columns and authenticated POST controls in core/src/main/java/jenkins/model/sharing/BuildLinksAction.java and core/src/main/resources/jenkins/model/sharing/BuildLinksAction/index.jelly.
- [ ] T025 [P] [US2] Implement job list, scoped revoke and inherited job/folder disable controls with Configure checks in core/src/main/java/jenkins/model/sharing/ItemLinksAction.java and core/src/main/resources/jenkins/model/sharing/ItemLinksAction/index.jelly. Apply data-model.md `Policy.disabled item roots`.
- [ ] T026 [P] [US2] Implement ADMINISTER ManagementLink, all-state filters, individual and selected revoke and global controls in core/src/main/java/jenkins/model/sharing/SharedLinksManagement.java and core/src/main/resources/jenkins/model/sharing/SharedLinksManagement/index.jelly. Expose read implication in Global Security via core/src/main/resources/jenkins/model/sharing/SharingPolicy/config.jelly. Apply data-model.md `Policy.global enable`, `Policy.optional flag mask`, `Policy.maximum days`, `Policy.default read implication`.


**Checkpoint** With two creators and folders, extend and duplicate independently, suspend one subtree, bulk revoke and restore. Verify next-request denial, sibling access and survival after creator removal.


## Phase 5 — User Story 3 — Diagnose and retry a failed test (P2)

**Goal** Show masked diagnostics and delegate one explicit retry.

### Tests

- [ ] T027 [P] [US3] Check annotated offsets, masked text, final drain, escaped case isolation and absent JUnit in test/src/test/java/jenkins/model/sharing/SharedBuildLinkDiagnosticsTest.java.
- [ ] T028 [P] [US3] Check nonce reuse, origin, creator authority loss, incompatible edits, protected inputs, refusal, cancellation, cause and progress isolation in test/src/test/java/jenkins/model/sharing/SharedBuildLinkRetryTest.java.


### Implementation

- [ ] T029 [P] [US3] Implement sanitized Run.getLogText chunks and masked download in core/src/main/java/jenkins/model/sharing/ConsoleRoutes.java.
- [ ] T030 [P] [US3] Implement optional JUnit class-loader adapter, report availability, totals and scoped case details in core/src/main/java/jenkins/model/sharing/TestReports.java.
- [ ] T031 [US3] Validate current definitions and original string/choice edits, preserve other values privately and check creator BUILD at selection and submission in core/src/main/java/jenkins/model/sharing/RetryService.java and core/src/main/java/jenkins/model/sharing/LinkCreation.java.
- [ ] T032 [US3] Schedule via ParameterizedJobMixIn under creator authority with normal quiet period, distinct queue action and FR-014 cause in core/src/main/java/jenkins/model/sharing/RetryService.java. Track queue and run events in core/src/main/java/jenkins/model/sharing/RetryTracker.java with binding cleanup. Apply data-model.md `Retry.link reference`, `Retry.one-use submission ID`, `Retry.queue ID`, `Retry.resulting run identity`, `Retry.status`, `Retry.opaque progress handle`.
- [ ] T033 [US3] Wire contract diagnostics, original-only POST rerun and minimal progress routes in core/src/main/java/jenkins/model/sharing/ShareRoot.java and core/src/main/java/jenkins/model/sharing/Evidence.java with exact CrumbExclusion, same-origin and single-use nonce checks.
- [ ] T034 [US3] Render cases, console and retry controls in core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly and src/main/js/pages/shared-evidence.js. Poll output every five seconds through final drain and keep progress only in page memory.


**Checkpoint** Read a running masked log and failed case, change device, verify original protected inputs and cause, then observe assigned number and result without granting new access.


## Phase 6 — User Story 4 — Trace release evidence (P2)

**Goal** Follow live cause relationships within the original evidence scope.

### Tests

- [ ] T035 [P] [US4] Check nested encoded routes, new deployments, denied children and HTML/JSON parity in test/src/test/java/jenkins/model/sharing/SharedBuildLinkRelatedTest.java.
- [ ] T036 [P] [US4] Cover cycles, duplicate paths, warm-up, moves and disabled intermediates in test/src/test/java/jenkins/model/sharing/SharedBuildLinkGraphTest.java.


### Implementation

- [ ] T037 [US4] Build a background reverse cause index maintained by RunListener and ItemListener with authoritative warm-up fallback in core/src/main/java/jenkins/model/sharing/CauseIndex.java. Apply data-model.md `Relationship.directed upstream → downstream pair`.
- [ ] T038 [US4] Revalidate edges, visited identities and every intermediate policy from the original on each request in core/src/main/java/jenkins/model/sharing/RelatedEvidence.java. Wire creation availability in core/src/main/java/jenkins/model/sharing/LinkCreation.java. Apply data-model.md `Relationship.recursive ancestors`, `Relationship.direct children`.
- [ ] T039 [US4] Implement unambiguous related paths, per-page lists and restricted child projections in core/src/main/java/jenkins/model/sharing/ShareRoot.java, core/src/main/java/jenkins/model/sharing/Evidence.java and core/src/main/resources/jenkins/model/sharing/ShareRoot/index.jelly. Deny files, retries and unrelated targets directly.


**Checkpoint** Add a downstream deployment after sharing and reload. Follow a cycle once, verify permitted diagnostics and confirm disabled nodes stop navigation.


## Phase 7 — User Story 5 — Deliver a hotfix update (P3)

**Goal** Send now or on finalization and expose per-recipient failures.

### Tests

- [ ] T040 [P] [US5] Use local HTTP fixtures for four card formats, proxy, destination checks, redirects, timeout, inert test responses and private history in test/src/test/java/jenkins/model/sharing/SharedBuildLinkWebhookTest.java.
- [ ] T041 [P] [US5] Cover optional Mailer, abort, mixed success, restart, backoff, withdrawal and audit redaction in test/src/test/java/jenkins/model/sharing/SharedBuildLinkDeliveryTest.java.


### Implementation

- [ ] T042 [US5] Atomically persist distinct validated recipients with creation in core/src/main/java/jenkins/model/sharing/LinkCreation.java and core/src/main/java/jenkins/model/sharing/DeliveryStore.java, clearing recoverable bearer when no longer needed and purging on deletion. Apply data-model.md `Delivery.link`, `Delivery.distinct destination`, `Delivery.channel`, `Delivery.Secret address`, `Delivery.timing`, `Delivery.attempt count`, `Delivery.next due time`, `Delivery.sanitized outcome`. Apply data-model.md `Link.recoverable bearer`.
- [ ] T043 [P] [US5] Implement configured Mailer adapter via optional class loading in core/src/main/java/jenkins/model/sharing/EmailDelivery.java.
- [ ] T044 [P] [US5] Build Slack, Teams, Mattermost and Google Chat cards and sample transport in core/src/main/java/jenkins/model/sharing/WebhookDelivery.java with contract HTTPS origin checks on each redirect, proxy and deadline.
- [ ] T045 [P] [US5] Store private recent choices by user-scoped reference in core/src/main/java/jenkins/model/sharing/WebhookHistory.java. Apply data-model.md `Delivery.five distinct most recently used webhook destinations`.
- [ ] T046 [US5] Implement bounded dispatch outside controller locks, finalization wakeup, startup and AsyncPeriodicWork recovery in core/src/main/java/jenkins/model/sharing/DeliveryWorker.java. Recheck validity before sends, isolate successes, flag ambiguous claims and audit outcomes. Apply data-model.md `Delivery.timing`, `Delivery.attempt count`, `Delivery.next due time`, `Delivery.sanitized outcome`.
- [ ] T047 [US5] Add timing, multiple destinations, private history, authorized sample POST with exact inert status/body and list outcomes in core/src/main/java/jenkins/model/sharing/BuildLinksAction.java, core/src/main/resources/jenkins/model/sharing/BuildLinksAction/index.jelly and src/main/js/pages/shared-build-links.js.


**Checkpoint** Correct a rejected Teams sample, finish and abort scheduled builds, verify successful recipients receive once and failed ones show status after retries. Revoke during backoff.


## Phase 8 — Polish and cross-cutting concerns

- [ ] T048 [P] Integrate consent-gated weekly aggregates and disabled-period discard in core/src/main/java/jenkins/model/sharing/SharingMetrics.java and core/src/main/java/hudson/model/UsageStatistics.java. Verify empty cohorts, first-open deduplication and privacy in test/src/test/java/jenkins/model/sharing/SharedBuildLinkMetricsTest.java. Apply data-model.md `Metrics.weekly creation cohort counts`, `Metrics.per-section and channel counts`, `Metrics.first opens among that cohort divided by creations`.
- [ ] T049 [P] Localize all holder and client strings in core/src/main/resources/jenkins/model/sharing/Messages.properties and sibling Messages_{fr,de,es,pt_BR,ja,zh_CN,ko}.properties bundles. Verify fallback and all locales in test/src/test/java/jenkins/model/sharing/SharedBuildLinkLocaleTest.java.
- [ ] T050 Run focused Maven checks on JDK 21 and 25 and exercise frontend polling and Copy with Vitest in src/test/js/shared-build-links.test.js. Repeat with and without optional plugins per specs/001-shared-build-links/quickstart.md.
- [ ] T051 Execute SC-004 and SC-005 from specs/001-shared-build-links/quickstart.md including 800 observations, immediate withdrawal and checksum-verified large transfers. Record SC-006 partner outcomes separately and schedule SC-001–003 follow-up against specs/001-shared-build-links/spec.md.


## Dependencies & Execution Order

Setup T001–T002 → foundation T003–T008 → US1 T009–T019 → {US2 T020–T026, US3 T027–T034} → US4 T035–T039 and US5 T040–T047 → polish T048–T051.

US4 needs US3 diagnostics. US5 needs US2 list integration. These branches can progress independently after US1. Merge edits to LinkCreation.java and shared routes sequentially. Within each phase finish each consecutive [P] batch before dependent work, separating tests from implementation. Foundation starts with T003–T005 together. Polish starts with T048 and T049 together.

## Parallel examples by story

- US1 runs T009–T011 together, then splits REST and CLI in T013–T014 after validation.
- US2 runs T020–T021 together, then splits the three management surfaces in T024–T026 after T023.
- US3 runs T027–T028 together, then builds console and report adapters in T029–T030 concurrently.
- US4 runs T035 and T036 together before the index and traversal work.
- US5 runs T040 and T041 together, then splits email, chat and history across T043–T045 after persistence.

## Implementation Strategy

Demonstrate US1 first with anonymous read disabled. Complete both P1 stories before rollout. Add QA and audit evidence, then delivery, checking each independent scenario at its phase boundary. Keep unavailable selections disabled until their implementation lands. Finish with cross-story acceptance and track post-release measures separately.
