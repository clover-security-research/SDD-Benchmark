# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/promotion.md) and [acceptance trials](quickstart.md).

Paths start at repository root. [P] marks independent work within the indicated wave. Model citations use the record and descriptive field names from the model table. Apply its versioning, generated IDs, UTC times and stable user IDs throughout.

## Phase 1: Setup

Prepare Java 21 and two isolated controller homes.

- [X] T001 Verify the frontend prerequisites in CONTRIBUTING.md and run the quick build from specs/001-job-promotion/quickstart.md against pom.xml.
- [X] T002 Configure test-only Folders, Credentials and matching job fixtures in test/pom.xml and create paired homes, roles and synthetic secrets in test/src/test/java/jenkins/promotion/PromotionFixture.java.

## Phase 2: Foundational prerequisites

Block all delivery until the common service can reject unsafe batches and recover interrupted writes.

- [X] T003 [P] Implement Administer-only GlobalConfiguration and localized controls in core/src/main/java/jenkins/promotion/PromotionSettings.java and core/src/main/resources/jenkins/promotion/PromotionSettings/config.jelly per data-model.md (System settings.size, System settings.staging TTL, System settings.request lifetime).
- [X] T004 [P] Build private atomic metadata storage, revision checks and encrypted disk staging under JENKINS_HOME/promotion in core/src/main/java/jenkins/promotion/PromotionStore.java per data-model.md (Bundle.content digest, Bundle.protected payloads).
- [X] T005 [P] Define descriptor adapters and bundled folder, credential ID and Secret mappings in core/src/main/java/jenkins/promotion/ItemAdapter.java. Preserve local stores, exclude runtime state, reconcile omissions by stable slot and reject unsupported redactions or lifecycle effects.
- [X] T006 Implement lifecycle-bound policy persistence and ancestor plus descendant evaluation in core/src/main/java/jenkins/promotion/FolderPolicy.java per data-model.md (Folder policy.local folder ID, Folder policy.current full name, Folder policy.protected flag, Folder policy.revision, Folder policy.unique named sources). Track moves and purge deleted bindings.
- [X] T007 Centralize root, parent, descriptor, nested creation, naming and changed-item authorization in core/src/main/java/jenkins/promotion/PromotionAccess.java. Deny unverifiable operations and hold the whole protected batch until the review service authorizes it.
- [X] T008 Implement bounded streaming ZIP and manifest v1 validation in core/src/main/java/jenkins/promotion/BundleCodec.java per contracts/promotion.md Archive and data-model.md (Bundle.manifest, Bundle.ordered entries). Check digests, paths, collisions, hierarchy and expansion limits with one item buffer.
- [X] T009 Implement authenticated manifest and slot encryption, target key wrapping and local restoration in core/src/main/java/jenkins/promotion/BundleProtection.java per contracts/promotion.md Archive. Authenticate before loading and isolate digest-only redacted content.
- [X] T010 Preflight restricted XML without external resolution, descriptor compatibility and dependency warnings under destination ACLs in core/src/main/java/jenkins/promotion/PromotionValidator.java. Reject unloadable items and preserve meaningful XML order and whitespace.
- [X] T011 Persist principal-bound previews with private secret comparison and masked side-by-side rows in core/src/main/java/jenkins/promotion/PreviewService.java per data-model.md (Preview.owner, Preview.destination, Preview.selected roots, Preview.source binding or upload ID, Preview.creation, Preview.expiry, Preview.target configuration and policy revisions including absent paths, Preview.sorted expanded membership, Preview.rows, Preview.type, Preview.operation, Preview.masked diff, Preview.warnings).
- [X] T012 Coordinate ordinary saves, updates, moves, renames, deletes and creates with core/src/main/java/jenkins/promotion/MutationLock.java in core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Items.java and core/src/main/java/hudson/model/ItemGroupMixIn.java. Block affected scheduling and defer triggers, indexing and notifications.
- [X] T013 Implement durable preimages, creation intents, pending evidence, commit marker and startup recovery in core/src/main/java/jenkins/promotion/PromotionJournal.java per data-model.md Commit and recovery. Block affected paths through retries and resume committed delivery idempotently.
- [X] T014 Implement explicit revision-bound apply in core/src/main/java/jenkins/promotion/PromotionService.java. Under lock recheck identity, expiry, ACLs, parent capacity, names, drift and policy. Journal before parent-first creation or in-place update, skip unchanged rows and undo child-first including the failing row in memory and on disk.
- [X] T015 Persist committed evidence and filter every path on read in core/src/main/java/jenkins/promotion/PromotionHistory.java per data-model.md (History.batch and item IDs, History.time, History.initiating and executing users, History.reviewer, History.origin, History.manifest projection, History.reviewed and actual masked changes).
- [X] T016 Register root and transient item actions with common visibility, POST, crumb, JSON status and safe error handling in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/java/jenkins/promotion/PromotionActionFactory.java per contracts/promotion.md. Keep every write behind T014.

**Checkpoint** Unapproved protected writes remain blocked even when a selection starts above the protected folder.

## Phase 3: User Story 1 - Promote from development into production (P1, MVP)

**Independent test** Promote settlement-batch without a personal source account. Verify masked password and script changes before confirmation, then check build 412, numbering, workspace and lead attribution.

- [X] T017 [P] [US1] Cover discovery, proxy redirects, bounded diagnostics, rotation, scoped peer routes, replay, skew and altered selections with paired homes in test/src/test/java/jenkins/promotion/PromotionPeerTest.java.
- [X] T018 [P] [US1] Exercise tree, pull, apply and history with WebClient in test/src/test/java/jenkins/promotion/PromotionLinkedTest.java including denied access, stale targets, concurrent edits, preserved builds and unchanged retries.
- [X] T019 [US1] Implement HTTPS discovery, explicit permitted redirects, proxy timeouts, key pinning and redacted identity diagnostics in core/src/main/java/jenkins/promotion/PeerDiscovery.java per contracts/promotion.md.
- [X] T020 [US1] Implement signed challenge, tree and pull exchanges with nonce replay storage, scope checks and response verification in core/src/main/java/jenkins/promotion/PeerProtocol.java per contracts/promotion.md Controller protocol.
- [X] T021 [US1] Persist mutual acceptance and invalidate rotated or revoked trust in core/src/main/java/jenkins/promotion/ControllerTrust.java per data-model.md (Source and trust.destination folder, Source and trust.canonical root URL, Source and trust.pinned key, Source and trust.fingerprint, Source and trust.target identity, Source and trust.status, Source and trust.target name, Source and trust.verification key, Source and trust.approved roots, Source and trust.destination bindings, Source and trust.secret scope, Source and trust.accepting admin and time).
- [X] T022 [US1] Wire Configure-only source add/edit/test and Administer-only Trusted controllers management with both fingerprints in core/src/main/java/jenkins/promotion/TrustedControllers.java, core/src/main/resources/jenkins/promotion/TrustedControllers/index.jelly and core/src/main/resources/jenkins/promotion/PromotionAction/sources.jelly.
- [X] T023 [US1] Serve scoped names and types and stream target-bound selections using controller identity in core/src/main/java/jenkins/promotion/LinkedPromotion.java. Require destination Create, expand multiple roots and reject unavailable or untrusted sources without fallback.
- [X] T024 [US1] Wire Promote from, tree, pull, deliberate apply and Item/Read history in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly. Limit masked target XML to ExtendedRead and localize review and warning text in core/src/main/resources/jenkins/promotion/PromotionAction/Messages.properties.

## Phase 4: User Story 2 - Move a portable bundle (P1)

**Independent test** Transfer arcade offline with one passphrase. Check all 312 jobs, nested views, working secrets and unresolved ID warnings. Fail the last row and verify exact restoration.

- [X] T025 [P] [US2] Cover archive round trips, malformed paths, size bounds, corruption, wrong passwords and omission handling in core/src/test/java/jenkins/promotion/PromotionBundleTest.java.
- [X] T026 [P] [US2] Exercise export, inspect and import with real plugins, redacted roles, warnings and bounded 312-job transfer in test/src/test/java/jenkins/promotion/PromotionOfflineTest.java.
- [X] T027 [P] [US2] Inject late mutation and restart failures before and after commit with RestartableJenkinsRule in test/src/test/java/jenkins/promotion/PromotionRecoveryTest.java. Compare inventory, XML, runtime data and event counts.
- [X] T028 [US2] Implement ExtendedRead traversal including folder XML, inaccessible branch pruning, Configure plus field authority and advance omission notices in core/src/main/java/jenkins/promotion/BundleExporter.java.
- [X] T029 [US2] Add contract password wrapping and single unlock to core/src/main/java/jenkins/promotion/BundleProtection.java and sanitized inspection, asserted provenance and staged upload preview to core/src/main/java/jenkins/promotion/BundleImporter.java.
- [X] T030 [US2] Expose .jbundle download, protected passphrase input, inspect and preview-first multipart import at eligible folders and root in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/bundle.jelly. Route confirmation through T014.

## Phase 5: User Story 3 - Review protected releases (P1)

**Independent test** Submit through a protected subtree, deny self-approval, refresh twice and race reviewers. Expect one fresh apply with both versions or zero writes on drift, expiry or outage.

- [X] T031 [P] [US3] Cover protection, reader proposals, requests list/detail, refresh and approve permissions across nested folders in test/src/test/java/jenkins/promotion/PromotionReviewTest.java.
- [X] T032 [P] [US3] Cover restart, fixed deadlines, pinned uploads, duplicate claims, membership changes and fresh content in test/src/test/java/jenkins/promotion/PromotionRequestLifecycleTest.java.
- [X] T033 [US3] Persist revision-checked transitions in core/src/main/java/jenkins/promotion/PromotionRequest.java per data-model.md (Request.ID, Request.requester, Request.origin, Request.destination, Request.preview revision, Request.creation, Request.fixed expiry, Request.reviewer, Request.approval time, Request.state, Request.reviewed and actual preview references, Request.failure code, Request.submitted encrypted snapshot, Request.selection).
- [X] T034 [US3] Add Configure-only protection and whole-batch pending submission to core/src/main/java/jenkins/promotion/PromotionService.java and core/src/main/java/jenkins/promotion/FolderPolicy.java. Permit protected reader upload or scoped handoff proposals without granting browsing or XML access.
- [X] T035 [US3] Implement requester refresh and atomic distinct reviewer claim in core/src/main/java/jenkins/promotion/ReviewService.java. Check every governing Configure and execution right, repull under current trust, compare expanded paths and types, reopen on drift or expire, and apply same-membership updates or pinned uploads through T014. Record both previews and terminal outcome.
- [X] T036 [US3] Expire overdue requests on access and via periodic work in core/src/main/java/jenkins/promotion/PromotionCleanup.java. Pin pending material, release terminal payloads and sweep abandoned staging independently of history.
- [X] T037 [US3] Wire protection, own and reviewable queues, filtered details, refresh and revision-bound approval in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/requests.jelly.

## Phase 6: User Story 4 - Start on the source (P2)

**Independent test** Start Promote to for interlock-tests with and without a target session. Require target authentication and stop at preview with no submission.

- [X] T038 [P] [US4] Exercise browser and peer handoff contracts, login return, denied destinations, expiry and reuse in test/src/test/java/jenkins/promotion/PromotionHandoffTest.java.
- [X] T039 [P] [US4] Build localized eligible destination selection and deliberate Promote to form in core/src/main/resources/jenkins/promotion/PromotionAction/handoff.jelly.
- [X] T040 [US4] Implement scoped signed handoff storing only selection behind a short-lived single-use opaque reference in core/src/main/java/jenkins/promotion/PromotionHandoff.java.
- [X] T041 [US4] Connect source POST and target login continuation in core/src/main/java/jenkins/promotion/PromotionAction.java. Reauthorize locally and open the selected preview without submitting or applying.

## Phase 7: User Story 5 - Automate a release (P2)

**Independent test** Submit identical authenticated imports to ordinary and protected folders. Verify token-owner attribution on explicit apply and a pending ID without writes under protection.

- [X] T042 [P] [US5] Exercise scripted export, import, pull, refresh and approval including status codes, denied users and apply=true in test/src/test/java/jenkins/promotion/PromotionApiTest.java.
- [X] T043 [P] [US5] Verify all five commands with CLICommandInvoker including stream framing, binary output, safe errors and nonzero failures in test/src/test/java/jenkins/promotion/PromotionCliTest.java.
- [X] T044 [US5] Implement token-authenticated structured responses and explicit immediate import or pull through shared authorization and review in core/src/main/java/jenkins/promotion/PromotionAction.java per contracts/promotion.md.
- [X] T045 [US5] Implement protected stdin framing, structured output and safe exit handling in core/src/main/java/hudson/cli/PromotionCommand.java.
- [X] T046 [P] [US5] Register export, preview-default import with --apply and inspect in core/src/main/java/hudson/cli/PromotionExportCommand.java, core/src/main/java/hudson/cli/PromotionImportCommand.java and core/src/main/java/hudson/cli/PromotionInspectCommand.java.
- [X] T047 [P] [US5] Register filtered listing and revision-bound approval in core/src/main/java/hudson/cli/PromotionRequestsCommand.java and core/src/main/java/hudson/cli/PromotionApproveCommand.java.

## Phase 8: Polish & cross-cutting concerns

- [X] T048 [P] Publish sanitized committed events with stable IDs and retry listener failures without rollback in core/src/main/java/jenkins/promotion/PromotionListener.java and core/src/main/java/jenkins/promotion/PromotionJournal.java.
- [X] T049 [P] Implement persistent deduplicated export, pull, create, update and request counters, median preview-to-apply reporting and redacted FINE trust/import diagnostics in core/src/main/java/jenkins/promotion/PromotionMetrics.java and core/src/main/java/jenkins/promotion/PromotionService.java.
- [X] T050 [P] Document setup, permissions, warnings, review, automation and SC-002 quarterly ticket measurement in docs/promotion.adoc, passphrase inspection, comparison and secret conventions in docs/job-bundles.adoc and migration limits in docs/job-import-migration.adoc.
- [X] T051 Verify localized Jelly and CLI messages in core/src/main/resources/jenkins/promotion/PromotionAction/Messages.properties and core/src/main/resources/hudson/cli/Messages.properties. Check logs, diagnostics and history for disclosure.
- [ ] T052 Run specs/001-job-promotion/quickstart.md across JDK 21/25 and Linux/Windows. Record SC-001 and SC-003–006 results including selection-to-completion median, preservation, distinct participants and five-lead usability in target/promotion-acceptance.txt. Schedule SC-002 comparison after two LTS quarters.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → {US4, US5} → polish. This delivery order serializes shared action edits. US2 needs the shared review UI but no live link. US3 integrates both transfer modes. US4 and US5 can proceed independently after US3 except for T041 and T044. Run each story's checks before moving on. Enable plugin mappings only after compatibility checks pass.

## Parallel examples

- Foundation — T003–T005 after setup.
- US1 — T017 and T018 against separate homes.
- US2 — T025–T027 in separate suites.
- US3 — T031 and T032 with isolated request stores.
- US4 — T038 alongside T039 against the handoff contract.
- US5 — T042 alongside T043, then T046 alongside T047 after T045.
- Polish — T048–T050 before final verification.

## Implementation strategy

Demonstrate US1 first on an unprotected destination with the shared fail-closed checks. Add offline transfer and protected review to complete P1. Deliver source navigation and automation as separate P2 increments. Run the full recovery and acceptance matrix before release.
