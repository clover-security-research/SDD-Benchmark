# Tasks: Shared Build Links

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/interfaces.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] identifies concurrent work within the groups below. Story labels follow spec.md. The model uses prose rows, so Entity.field citations use the row name and descriptive field phrase. Follow the cited row and its transition rules. Write the mandatory scenario tests before implementation and run them at each checkpoint.

## Phase 1: Setup

- [X] T001 Check Java 21 reactor readiness and matrix, folder, JUnit and Mailer fixture availability in `test/pom.xml`, adding missing test-only dependencies without changing the Jenkins revision.
- [X] T002 [P] Register isolated holder and authenticated sharing entries in `webpack.config.js` with entry modules `src/main/js/pages/share-holder/index.js` and `src/main/js/pages/share-build/index.js`.
- [X] T003 [P] Create reusable JenkinsRule and restart fixtures with controllable time, separate folders, actors, anonymous read disabled and running and finished builds in `test/src/test/java/jenkins/model/sharing/SharingFixture.java`.

## Phase 2: Foundational prerequisites

- [X] T004 [P] Define Run.SHARE with RUN scope and administrator implication in `core/src/main/java/hudson/model/Run.java` and localize it in `core/src/main/resources/hudson/model/Messages.properties`. Implement signed-in job ACL checks with conditional inherited read in `core/src/main/java/jenkins/model/sharing/ShareAccess.java`.
- [X] T005 [P] Persist install defaults once via `core/src/main/java/jenkins/install/InstallUtil.java` and global configuration in `core/src/main/java/jenkins/model/sharing/SharingPolicy.java`. Resolve ancestry per data-model.md `Policy.Global enabled flag`, `Policy.maximum days`, `Policy.five section flags`, `Policy.Item UUID`, `Policy.local disablement` and `Policy.Effective enablement`.
- [X] T006 [P] Implement separate item-root identity, copy regeneration, persisted RunAction2 and verified lookup in `core/src/main/java/jenkins/model/sharing/BuildOrigin.java` per data-model.md `Origin.Item UUID`, `Origin.run UUID`, `Origin.current full name` and `Origin.number`.
- [X] T007 Wire data-model.md `Policy.read implication` into `core/src/main/java/hudson/security/GlobalSecurityConfiguration.java` and `core/src/main/resources/hudson/security/GlobalSecurityConfiguration/index.jelly` with administrator-only persistence and runtime access checks.
- [X] T008 Define the durable grant in `core/src/main/java/jenkins/model/sharing/ShareLink.java` per data-model.md `Link.Independent audit UUID`, `Link.digest`, `Link.encrypted token`, `Link.origin`, `Link.immutable creator ID`, `Link.display snapshot`, `Link.trimmed nonempty label`, `Link.creation instant`, `Link.requested sections`, `Link.lifetime choice`, `Link.effective deadline`, `Link.kept flag`, `Link.revokedAt`, `Link.revokedBy`, `Link.view count`, `Link.firstOpenedAt`, `Link.completed count` and `Link.nullable limit`. Use Secret for recovery and implicit Summary.
- [X] T009 Implement atomic XmlFile saves before publication, per-link serialization, all model indexes and startup reconciliation in `core/src/main/java/jenkins/model/sharing/LinkStore.java`. Block reads until identity and pending changes are verified.
- [X] T010 Implement clock-driven lifetime transitions from data-model.md in `core/src/main/java/jenkins/model/sharing/LinkLifetime.java`, hook persisted keep changes in `core/src/main/java/hudson/model/Run.java` and serialize and replay cap reductions and retention events even during suspension.
- [X] T011 Handle descendant moves, invalidation before deletion, dependent work cleanup and missed events through item and run listeners in `core/src/main/java/jenkins/model/sharing/OriginListeners.java`. Centralize current identity, lifetime, ancestry and section checks for every holder operation in `core/src/main/java/jenkins/model/sharing/ShareAccess.java`.
- [X] T012 Implement isolated audit ExtensionPoint callbacks and sanitized INFO lifecycle and delivery events plus FINE view and completion logging in `core/src/main/java/jenkins/model/sharing/ShareAudit.java` following contracts/interfaces.md.

**Checkpoint** All stories use the same policy, durable identity and authorization decisions.

## Phase 3: User Story 1 - Share a result with a vendor (P1, MVP)

**Goal and independent test** With anonymous read off, compare a default link and a diagnostic link in HTML and JSON before and after creator removal.

### Tests

- [X] T013 [P] [US1] Cover sidebar, overflow, REST and CLI parity, authorization, invalid inputs, trusted roots and response formats in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksCreationTest.java`.
- [X] T014 [P] [US1] Exercise both domains, ambient login parity, creator departure, direct route denials, status codes, masking, cases, missing plugins and view counts in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksHolderTest.java`.

### Implementation

- [X] T015 [US1] Implement the shared creation service in `core/src/main/java/jenkins/model/sharing/CreateLink.java` with current eligibility checks, contract validation, model lifetime defaults, secure token generation, trusted context-aware resource or main URL, durable commit and creation audit. Keep unimplemented options unavailable.
- [X] T016 [P] [US1] Project escaped Summary, safe AnnotatedLargeText fragments with fresh context, masked text and optional version-checked JUnit totals and cases into immutable HTML and JSON models in `core/src/main/java/jenkins/model/sharing/Evidence.java`.
- [X] T017 [P] [US1] Allow only canonical holder routes and isolated assets on validated resource origins and redact URL logging in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`.
- [X] T018 [US1] Implement closed UnprotectedRootAction routing in `core/src/main/java/jenkins/model/sharing/ShareHolder.java` for page, api/json, console and console.txt with contract methods, headers, denials and per-request checks independent of sessions. Count and log successful HTML opens only.
- [X] T019 [P] [US1] Render isolated titled evidence without Jenkins navigation in `core/src/main/resources/jenkins/model/sharing/ShareHolder/index.jelly` and implement incremental five-second console refresh until completion in `src/main/js/pages/share-holder/index.js`.
- [X] T020 [P] [US1] Implement CLI arguments, sensitive delivery stdin, URL-only success and nonzero diagnostics in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java`.
- [X] T021 [US1] Expose authenticated crumb-protected JSON creation with contract statuses and both build menu entries via TransientActionFactory in `core/src/main/java/jenkins/model/sharing/BuildShareAction.java`. Implement label, fixed Summary, explained unchecked options, availability, dates, retention and copy in `core/src/main/resources/jenkins/model/sharing/BuildShareAction/index.jelly` and `src/main/js/pages/share-build/index.js`.

## Phase 4: User Story 2 - Control outstanding access (P1)

**Goal and independent test** Exercise two creators in separate folders. Verify selective withdrawal on the next request, suspension and resumption, and filtered administrator bulk actions.

### Tests

- [X] T022 [P] [US2] Test matrix and folder grants, strict mode, owner and Configure boundaries, selected scope validation, switches and independent copies in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksManagementTest.java`.
- [X] T023 [P] [US2] Cover preview 2.543, fresh and upgrade 2.545, preserved 2.552 settings, restart, move, deletion and name reuse in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksRestartTest.java`.
- [X] T024 [P] [US2] Exercise exact expiry, local midnight, extension, cap changes and keep transitions during suspension with fake time in `core/src/test/java/jenkins/model/sharing/SharedBuildLinksLifetimeTest.java`.

### Implementation

- [X] T025 [US2] Implement reference-based management in `core/src/main/java/jenkins/model/sharing/LinkManagement.java` with current role checks, creator extension, scoped revocation, persisted actor and time, prevalidation of entire selections and audit events.
- [X] T026 [P] [US2] Add live link columns per FR-19, owner POST controls and Share again with fresh label, independent state and delivery reconfirmation in `core/src/main/java/jenkins/model/sharing/BuildShareAction.java` and `core/src/main/resources/jenkins/model/sharing/BuildShareAction/index.jelly`.
- [X] T027 [P] [US2] Add Configure-scoped job and folder shared-links tab, subtree listing, disablement and revoke POSTs in `core/src/main/java/jenkins/model/sharing/ItemShares.java` and `core/src/main/resources/jenkins/model/sharing/ItemShares/index.jelly`.
- [X] T028 [P] [US2] Add Administer-only shared-build-links ManagementLink with all records, job/creator/expiry filters, single and bulk revoke and controller policy POSTs in `core/src/main/java/jenkins/model/sharing/ManageShares.java` and `core/src/main/resources/jenkins/model/sharing/ManageShares/index.jelly`.

## Phase 5: User Story 3 - Retrieve firmware over a slow connection (P1)

**Goal and independent test** Interrupt and resume one of two files under a shared three-file limit. Race the final slot and confirm Summary survives exhaustion.

### Tests

- [X] T029 [P] [US3] Test overlapping ranges, disconnect, empty files, abandoned reservations and concurrent settlement with controlled streams in `core/src/test/java/jenkins/model/sharing/SharedBuildLinksTransferTest.java`.
- [X] T030 [P] [US3] Verify attachment names, byte equality, resume headers, changed versions, path containment, withdrawal and all quota responses in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksArtifactsTest.java`.

### Implementation

- [X] T031 [US3] Implement durable reservation, flush accounting, resume, restart cleanup and once-only settlement with FINE logging in `core/src/main/java/jenkins/model/sharing/TransferLedger.java` per data-model.md `Transfer.Link`, `Transfer.random handle`, `Transfer.canonical archive path`, `Transfer.immutable file version`, `Transfer.length`, `Transfer.merged inclusive intervals`, `Transfer.reservation` and `Transfer.settlement state`.
- [X] T032 [US3] Resolve exact VirtualFile entries under ArtifactManager.root in `core/src/main/java/jenkins/model/sharing/SharedArtifacts.java`. Reject escapes and external symlinks, stream bounded single ranges without redirects or link locks and implement contract validators, busy and exhausted responses.
- [X] T033 [US3] Wire archive availability and limit selection into `core/src/main/java/jenkins/model/sharing/CreateLink.java` and `core/src/main/resources/jenkins/model/sharing/BuildShareAction/index.jelly`. Provide stable transfer URLs before streaming, sizes, allowance and exact exhaustion text in HTML and JSON through `core/src/main/java/jenkins/model/sharing/ShareHolder.java` and `core/src/main/resources/jenkins/model/sharing/ShareHolder/index.jelly`.

## Phase 6: User Story 4 - Follow release evidence (P2)

**Goal and independent test** Add a downstream deployment after sharing and reload. Follow connected pages and verify unrelated targets and origin-only features stay inaccessible.

### Tests

- [X] T034 [P] [US4] Cover new, moved, missing, disabled and unrelated nested targets and restricted HTML, JSON and console routes in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksRelatedTest.java`.
- [X] T035 [P] [US4] Verify recursive upstream, direct downstream, cycle termination and duplicate suppression in `core/src/test/java/jenkins/model/sharing/SharedBuildLinksGraphTest.java`.

### Implementation

- [X] T036 [US4] Implement lazy historical reconciliation, listener updates and UUID-bound lookup in `core/src/main/java/jenkins/model/sharing/RelatedIndex.java` per data-model.md `Relationship.Cause.UpstreamCause edges` and `Relationship.reverse edges`.
- [X] T037 [US4] Revalidate reachability from origin across allowed transitions per request with visited IDs and policy boundaries in `core/src/main/java/jenkins/model/sharing/RelatedEvidence.java`. Encode folder segments individually and project only permitted related evidence.
- [X] T038 [US4] Enable connected-only selection in `core/src/main/java/jenkins/model/sharing/CreateLink.java` and wire further traversal, related summaries, optional console and tests and scoped JSON into `core/src/main/java/jenkins/model/sharing/ShareHolder.java` and `core/src/main/resources/jenkins/model/sharing/ShareHolder/index.jelly`.

## Phase 7: User Story 5 - Retry a device test (P2)

**Goal and independent test** Edit a device choice and follow the assigned run to completion. Verify history attribution, preserved protected values and no queue entry after disablement.

### Tests

- [X] T039 [P] [US5] Check original values, changed definitions, invalid choices, unsupported edits and protected field omission in `core/src/test/java/jenkins/model/sharing/SharedBuildLinksParametersTest.java`.
- [X] T040 [P] [US5] Exercise explicit submission, replay, disabled jobs, veto, queue separation, history, cancellation and link-scoped progress in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksRetryTest.java`.

### Implementation

- [X] T041 [US5] Implement submission persistence and snapshot Cause in `core/src/main/java/jenkins/model/sharing/SharedRetry.java` per data-model.md `Retry.Link`, `Retry.submission nonce`, `Retry.queue ID`, `Retry.assigned run UUID`, `Retry.number`, `Retry.state`, `Retry.cause label` and `Retry.creator snapshot`. Use exact FR-15 history wording.
- [X] T042 [US5] Recheck buildability and original ParametersAction against exact current string and choice definitions, retain untouched values privately and schedule with ParameterizedJobMixIn, normal authorization and unique QueueAction in `core/src/main/java/jenkins/model/sharing/RetryService.java`. Correlate queue and run listeners.
- [X] T043 [US5] Wire eligibility in `core/src/main/java/jenkins/model/sharing/CreateLink.java` and editable-only JSON, same-origin single-use rerun POST, exact-route crumb exclusion and scoped status GET in `core/src/main/java/jenkins/model/sharing/ShareHolder.java` with contract errors and no new grant.
- [X] T044 [US5] Render explicit Run again and poll number and result until terminal state or navigation in `core/src/main/resources/jenkins/model/sharing/ShareHolder/index.jelly` and `src/main/js/pages/share-holder/index.js`.

## Phase 8: User Story 6 - Deliver release notifications (P2)

**Goal and independent test** Display a rejected sample response literally, then abort a deferred build and verify final-result delivery or visible failure after retries.

### Tests

- [X] T045 [P] [US6] Test provider payloads, optional Mailer, mock SMTP, proxy, redirects, timeout, inert sample errors and user isolation in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksProvidersTest.java`.
- [X] T046 [P] [US6] Verify immediate and deferred UI/REST/CLI delivery, abort, restart between retries, suppression, settled destinations, copy and audit privacy in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksDeliveryTest.java`.

### Implementation

- [X] T047 [US6] Persist destination work and UserProperty history in `core/src/main/java/jenkins/model/sharing/Delivery.java` per data-model.md `Delivery.Link`, `Delivery.distinct destination`, `Delivery.encrypted address`, `Delivery.type`, `Delivery.timing`, `Delivery.attempt`, `Delivery.due instant`, `Delivery.state`, `Delivery.sanitized error` and `Delivery.UserProperty`.
- [X] T048 [P] [US6] Implement escaped Slack, Mattermost, Teams and Google Chat cards and token-free samples in `core/src/main/java/jenkins/model/sharing/ChatDelivery.java` with Jenkins proxy, total 30-second deadline and service-specific HTTPS, address and credential checks at every hop.
- [X] T049 [P] [US6] Implement optional version-checked Mailer adapter using configured session and sender for multiple recipients in `core/src/main/java/jenkins/model/sharing/MailDelivery.java`.
- [X] T050 [US6] Implement post-commit wakeup, RunListener finalization and bounded AsyncPeriodicWork recovery in `core/src/main/java/jenkins/model/sharing/DeliveryWorker.java`. Recheck validity before sending, persist and audit each outcome independently and retry failures after 1, 5 and 15 minutes.
- [X] T051 [US6] Connect shared destination and timing validation and durable scheduling to `core/src/main/java/jenkins/model/sharing/CreateLink.java`. Add Share-protected one-shot test POST and personal history to `core/src/main/java/jenkins/model/sharing/BuildShareAction.java`. Render exact status and body via textContent, timing, reconfirmation, independent copy and failures in `core/src/main/resources/jenkins/model/sharing/BuildShareAction/index.jelly` and `src/main/js/pages/share-build/index.js`.

## Phase 9: Polish and cross-cutting concerns

- [X] T052 [P] Implement durable creation and first-open accounting through `core/src/main/java/jenkins/model/sharing/SharingTotals.java` and opt-in export in `core/src/main/java/hudson/model/UsageStatistics.java` per data-model.md `Weekly totals.Creation cohort`, `Weekly totals.counts by section and delivery type` and `Weekly totals.opened count`. Compute cohort fractions and preserve anonymous totals after deletion.
- [X] T053 [P] Localize all views and scripts through `core/src/main/resources/jenkins/model/sharing/Messages.properties` and sibling fr, de, es, pt_BR, ja, zh_CN and ko bundles with English fallback.
- [X] T054 [P] Implement SC-05 in `test/src/test/java/jenkins/model/sharing/SharedBuildLinksPollingTest.java` using quickstart.md's 40 links and 20 synchronized rounds, checking exact keys and next-request withdrawals across all 800 responses.
- [X] T055 [P] Exercise timer cleanup, static finished views and retry progress with Vitest in `src/main/js/pages/share-holder/index.test.js`.
- [X] T056 Run `specs/001-shared-build-links/quickstart.md` and Vitest on the assembled feature, checking Java 21 and JDK 25 compatibility, locales, audit isolation, redaction and opt-in cohort accuracy. Review SC-01–04 follow-up measures in `specs/001-shared-build-links/plan.md` separately from automated acceptance.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US3, US4, US5, US6} → polish. Deliver P1 before P2. Each later story can be verified with US1 and its own fixtures. Serialize changes to shared creation, dispatcher and view files in phase order. Run each story's tests before moving on.

## Parallel examples by story

| Story | Concurrent work after prerequisites |
|---|---|
| US1 | T013 and T014, then T016 and T017 after T015, T019 and T020 after T018 |
| US2 | T022–T024, then T026–T028 after T025 |
| US3 | T029 and T030 |
| US4 | T034 and T035 |
| US5 | T039 and T040 |
| US6 | T045 and T046, then T048 and T049 after T047 |

## Implementation strategy

Use US1 through T021 as the internal MVP. Demonstrate two independently scoped links before adding governance and resumable downloads for the P1 milestone. Add traversal, retry and delivery one at a time. Split independent fixtures and adapters across contributors and integrate shared files serially. Require zero polling mismatches before release.

## Implementation validation

- Built the WAR and BOM with the Java 21 quick-build profile. Started the packaged WAR under JDK 25 on a disposable controller with the /jenkins context path. The management and security pages returned 200, an unknown share returned 404, and a fresh home persisted sharing enabled with a 30-day maximum.
- Used JenkinsRule and JenkinsSessionExtension for authenticated creation, anonymous access, restart, movement, retention, downloads, retry and delivery. Used a loopback SMTP fixture and simulated webhook responses so no real recipients received a link.
- For SC-05 the harness advances an injected clock by 30 seconds per round. All 800 HTTP responses matched expected scope and withdrawal status. This checks correctness without measuring ten minutes of wall-clock performance.
- SC-01 through SC-04 remain post-release or partner measurements. Review the consenting controller cohort and vendor-open times at LTS +90 days, count support tickets quarterly, and collect confirmations from all five partners separately from anonymous usage statistics.
