---
description: "Implementation tasks for Jenkins job promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input and prerequisites** — [spec](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [bundle](contracts/bundle.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

Paths are repository-relative. Use Java 21 core APIs and harness-only plugin fixtures. Write story tests first against the contracts. Run them at each checkpoint. [P] marks independent work within the indicated wave. Model citations use the record and literal field phrases from the model table, which groups several fields in each cell.

## Phase 1: Setup

- [X] T001 [P] Verify Java 21 reactor and harness dependencies for Folders, Credentials, Instance Identity and Pipeline in test/pom.xml and add only missing test fixtures or dependencies.
- [X] T002 [P] Establish the localized Promote action names, masked status and safe error message keys in core/src/main/resources/jenkins/promotion/Messages.properties.

## Phase 2: Foundational prerequisites

Complete before any story. Keep protected submissions blocked until US3 can persist them.

- [X] T003 Build private versioned atomic storage with opaque IDs, UTC clock, canonical users and confidential-key encrypted staging in core/src/main/java/jenkins/promotion/PromotionStore.java.
- [X] T004 [P] Track stable IDs through moves, invalidate affected previews and retire deleted identities via ItemListener in core/src/main/java/jenkins/promotion/ItemIdentity.java. Keep local policy out of XML. Follow [data-model.md](data-model.md) for ‘Folder policy.Local folder ID’, ‘Folder policy.protected flag’, ‘Folder policy.revision’, ‘Folder policy.named links’.
- [X] T005 [P] Implement enabled-by-default GlobalConfiguration and Administer-only positive settings with plan defaults in core/src/main/java/jenkins/promotion/PromotionConfiguration.java and core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly.
- [X] T006 [P] Define reversible job and mutable folder adapters in core/src/main/java/jenkins/promotion/PromotionProvider.java with descriptor discovery, field coverage, scoped reference resolution and rejection of unsafe or computed providers.
- [X] T007 Implement bounded streaming ZIP read/write, disk staging, manifest-last support, provenance, plugin inventory and all bundle.md structural, XML, digest and size checks in core/src/main/java/jenkins/promotion/BundleCodec.java. Follow [data-model.md](data-model.md) for ‘Bundle.Manifest’, ‘Bundle.configuration’, ‘Bundle.Digest’.
- [X] T008 Map provider slots, preserve registered redactions, exclude local state and credential stores, retain IDs and reject uncovered secret formats in core/src/main/java/jenkins/promotion/PortableConfiguration.java.
- [X] T009 Implement permission-filtered subtree traversal, ancestor collapse, explicit parents and per-item ExtendedRead checks in core/src/main/java/jenkins/promotion/BundleExporter.java.
- [X] T010 Map selected roots below destination, detect hidden collisions safely, validate types without construction and index plugins, scoped credentials and label expressions once in core/src/main/java/jenkins/promotion/PreviewService.java. Separate warnings, unknown resolution and blockers.
- [X] T011 Persist owner-bound comparisons and render per-viewer create/update/unchanged rows with normalized XML, internal secret equality, •••• on both sides and change counts in core/src/main/java/jenkins/promotion/Preview.java. Follow [data-model.md](data-model.md) for ‘Preview.Owner’, ‘Preview.destination’, ‘Preview.source reference’, ‘Preview.selection’, ‘Preview.issue/expiry’, ‘Preview.encrypted payload reference’, ‘Preview.path/type set’, ‘Preview.target versions including absence and ancestor policies’, ‘Preview.masked rows’, ‘Preview.warnings’, ‘Preview.blockers’, ‘Preview.ID’, ‘Preview.revision’.
- [X] T012 Coordinate ordinary saves, XML changes, creates, moves, renames and deletes with stable full-name locking in core/src/main/java/jenkins/promotion/MutationBarrier.java, core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Items.java and core/src/main/java/hudson/model/ItemGroupMixIn.java.
- [X] T013 Under the barrier recheck owner, revision, expiry, target absence or versions, ancestor policies and caller rights in core/src/main/java/jenkins/promotion/PromotionPolicy.java. Enforce root import Administer, destination and parent Create, update Configure, good names, naming strategy, descriptor applicability and ACL.checkCreatePermission.
- [X] T014 Flush encrypted before-images, metadata and creation intents before each write in core/src/main/java/jenkins/promotion/PromotionJournal.java. Reverse even the failing entry, reload originals, remove only new paths, recover before serving items and quarantine failed restores for retry.
- [X] T015 Implement parent-first guarded creation and in-place updates in core/src/main/java/jenkins/promotion/PromotionCommit.java. Recheck new parents, preserve children, folder settings from source and local continuity, skip unchanged rows and defer triggers, events and dependency rebuilds until durable commit. Roll back on any load failure.
- [X] T016 Centralize authenticated preview and separate confirmation in core/src/main/java/jenkins/promotion/PromotionService.java and core/src/main/java/jenkins/promotion/PromotionAction.java using RootAction, browser POST crumbs, visibility filtering and sanitized failures per interfaces.md.

## Phase 3: User Story 1 - Promote from development (P1, MVP)

**Goal** — Pull through verified links without personal source accounts.
**Independent test** — Follow quickstart step 1. Confirm one masked update, intact build 412, next number 413, workspace, usable secret and attributed history. Repeat unchanged with no extra entry.

### Tests

- [X] T017 [P] [US1] Cover proxy policy, redirects, rotated keys, signed payload scope, clock bounds, restart replay and wrong recipients in core/src/test/java/jenkins/promotion/PromotionPeerTest.java.
- [X] T018 [P] [US1] Exercise the independent test across two controllers plus denied operators, stale previews, concurrent local edits and history filtering in test/src/test/java/jenkins/promotion/PromotionLinkedTest.java.

### Implementation

- [X] T019 [P] [US1] Implement HTTPS root normalization, proxy and per-hop DNS and connected-address checks, internal allowlisting, bounded redirects and timeouts, origin isolation and sanitized status excerpts per interfaces.md in core/src/main/java/jenkins/promotion/PeerTransport.java.
- [X] T020 [P] [US1] Implement InstanceIdentityProvider.RSA enrollment, mutual signed challenges, fingerprint comparison, acceptance and suspension on changes in core/src/main/java/jenkins/promotion/ControllerLink.java. Follow [data-model.md](data-model.md) for ‘Link.Destination folder’, ‘Link.alias’, ‘Link.normalized source root’, ‘Link.both public keys and fingerprints’, ‘Link.allowed source roots’, ‘Link.operator scope’, ‘Link.secret grant’, ‘Link.accepting admin and time’, ‘Link.revision’, ‘Link.state’.
- [X] T021 [P] [US1] Publish filtered per-item history and audit ExtensionPoint events from the commit marker with idempotent bookkeeping and durable outbox replay in core/src/main/java/jenkins/promotion/PromotionHistory.java and core/src/main/java/jenkins/promotion/PromotionListener.java. Follow [data-model.md](data-model.md) for ‘History.Commit ID and local item ID’, ‘History.importer’, ‘History.requester’, ‘History.optional approver’, ‘History.time’, ‘History.source link or upload digest’, ‘History.manifest’, ‘History.masked applied diff and reviewed-to-applied delta’.
- [X] T022 [US1] Build Configure-only folder Sources add/edit/retest and source Administer-only Trusted controllers acceptance with operator, root and secret grants in core/src/main/java/jenkins/promotion/LinkAction.java and core/src/main/resources/jenkins/promotion/LinkAction/index.jelly.
- [X] T023 [US1] Verify exact signed bodies and nonce-bound responses for peer/tree and peer/fetch per interfaces.md in core/src/main/java/jenkins/promotion/PeerAction.java. Persist nonce consumption atomically and recheck identities, operator and selection scope on each exchange.
- [X] T024 [US1] Implement bundle.md linked target key wrapping, authenticated slots, pre-preview verification and target Secret restoration in core/src/main/java/jenkins/promotion/ProtectedSlots.java.
- [X] T025 [US1] Connect scoped tree and multi-selection fetch to preview and confirm in core/src/main/java/jenkins/promotion/PromotionService.java. Require target Create, revalidate trust and fail closed on unavailable sources.
- [X] T026 [US1] Expose eligible TransientActionFactory navigation, Promote from…, escaped localized tree, side-by-side preview, confirmation and Read-filtered history in core/src/main/java/jenkins/promotion/PromotionActions.java, core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly and core/src/main/resources/jenkins/promotion/PromotionAction/history.jelly.

## Phase 4: User Story 2 - Move a folder or try a sandbox copy (P1)

**Goal** — Move portable selections offline.
**Independent test** — Run quickstart step 2 without a link. Inspect the manifest and verify 312 jobs, folder views, local numbering, sibling preservation, usable secrets and redacted sandbox warnings.

### Tests

- [X] T027 [P] [US2] Cover bundle.md malformed inputs, expansion, duplicate mappings, tampering, passphrase failures and literal marker text in core/src/test/java/jenkins/promotion/PromotionBundleTest.java.
- [X] T028 [P] [US2] Exercise the independent test across distinct controller keys with missing dependencies, hidden subtrees, omitted replacements and folder updates in test/src/test/java/jenkins/promotion/PromotionOfflineTest.java.

### Implementation

- [X] T029 [P] [US2] Implement offline key wrapping per bundle.md in core/src/main/java/jenkins/promotion/OfflineProtection.java using shared authenticated slots, one passphrase entry, immediate local rewrap and passphrase disposal.
- [X] T030 [P] [US2] Implement metadata and masked XML inspection without decryption and persistent marked offline identity fallback in core/src/main/java/jenkins/promotion/BundleInspector.java and core/src/main/java/jenkins/promotion/OfflineIdentity.java.
- [X] T031 [US2] Wire export and upload into core/src/main/java/jenkins/promotion/PromotionService.java with per-item Configure for portable values, safe preservation or explicit replacement for omissions, digest attribution and no implicit trust.
- [X] T032 [US2] Add eligible Export bundle side actions, folder and root Import bundle, multipart intake, ZIP download and preview-only default in core/src/main/java/jenkins/promotion/PromotionActions.java, core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/bundle.jelly.

## Phase 5: User Story 3 - Review protected releases (P1)

**Goal** — Hold the whole selection for independent authorization.
**Independent test** — Run quickstart step 3 including restart, repeated refresh, concurrent approval and expired, stale or changed selections. Require one authorized commit or zero writes.

### Tests

- [X] T033 [P] [US3] Cover transition races, fixed deadlines, terminal retries, interrupted approval and revision checks in core/src/test/java/jenkins/promotion/PromotionRequestTest.java.
- [X] T034 [P] [US3] Exercise the independent test plus pinned uploads past cleanup, mixed ancestors, Create-only proposals, admin self-approval denial and revoked rights in test/src/test/java/jenkins/promotion/PromotionReviewTest.java.

### Implementation

- [X] T035 [US3] Add Configure-only protection controls in core/src/main/java/jenkins/promotion/FolderPolicyAction.java and core/src/main/resources/jenkins/promotion/FolderPolicyAction/index.jelly. Increment policy revisions under the barrier.
- [X] T036 [US3] Implement durable serialized transitions, encrypted independent pins, deadline checks on access, terminal release and checked restart recovery in core/src/main/java/jenkins/promotion/PromotionRequest.java. Follow [data-model.md](data-model.md) for ‘Request.ID’, ‘Request.revision’, ‘Request.requester’, ‘Request.created and fixed expiry’, ‘Request.source and destination’, ‘Request.immutable upload or linked selection’, ‘Request.current preview’, ‘Request.reviewed and applied snapshots’, ‘Request.approver and time’, ‘Request.state’, ‘Request.sanitized failure code’.
- [X] T037 [US3] Route every explicit submission under the barrier through all affected ancestors in core/src/main/java/jenkins/promotion/PromotionService.java. Persist one protected batch before responding, allowing Create-only proposals without granting write rights.
- [X] T038 [US3] Implement requester-only linked refresh and reviewer approval in core/src/main/java/jenkins/promotion/ReviewService.java. Fetch fresh outside locks, recheck revision, trust, targets, distinct identity, all protecting Configure and manual rights inside. Keep changed path/type sets open, recompute latest content or use pinned upload, persist reviewed and applied delta and commit once.
- [X] T039 [US3] Expose filtered states, refresh and revision-bound approval with explicit latest-content notice and sanitized failures in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/requests.jelly.
- [X] T040 [US3] Implement AsyncPeriodicWork expiry and cleanup in core/src/main/java/jenkins/promotion/PromotionCleanup.java with immediate transient release after apply, independent request pins and retained masked history.

## Phase 6: User Story 4 - Start on the source (P2)

**Goal** — Open a populated target preview through the browser.
**Independent test** — Repeat signed in, signed out and unauthorized. Require target login and Create, with no writes or requests before separate confirmation.

### Tests

- [X] T041 [P] [US4] Check expired, altered, replayed and misdirected selections in core/src/test/java/jenkins/promotion/PromotionHandoffTest.java.
- [X] T042 [P] [US4] Exercise the independent test and forged confirmation denial against protected and ordinary targets in test/src/test/java/jenkins/promotion/PromotionLandingTest.java.

### Implementation

- [X] T043 [US4] Add eligible Promote to… navigation and short-lived signed selection POST to verified targets in core/src/main/java/jenkins/promotion/HandoffAction.java and core/src/main/resources/jenkins/promotion/HandoffAction/index.jelly.
- [X] T044 [US4] Validate selection, session, verified link and Create in core/src/main/java/jenkins/promotion/LandingAction.java. Carry only opaque login continuation and invoke preview alone, leaving submission to crumb-protected target confirmation.

## Phase 7: User Story 5 - Automate releases (P2)

**Goal** — Provide authenticated remote and CLI parity.
**Independent test** — Run quickstart steps 4–5. Compare default and explicit submission, token ownership, protected request IDs and complete disk/live rollback without success events.

### Tests

- [X] T045 [P] [US5] Assert every interfaces.md route, status, JSON field, visibility and token attribution in test/src/test/java/jenkins/promotion/PromotionApiTest.java.
- [X] T046 [P] [US5] Verify all five CLI commands, protected input, stream separation, failure exits and parity in test/src/test/java/jenkins/promotion/PromotionCliTest.java.
- [X] T047 [P] [US5] Inject late onLoad failures and restarts before and after commit in test/src/test/java/jenkins/promotion/PromotionRecoveryTest.java. Check failing item, creations, quarantine retry, deferred events and idempotent bookkeeping.

### Implementation

- [X] T048 [US5] Implement shared explicit apply=true comparison and single submission for uploads and pulls in core/src/main/java/jenkins/promotion/PromotionService.java preserving evaluated rows and review routing.
- [X] T049 [P] [US5] Complete authenticated export, upload, pull, confirm, request list/refresh/approve and history bindings in core/src/main/java/jenkins/promotion/PromotionAction.java with interfaces.md encodings, IDs, status mapping and permitted errors.
- [X] T050 [P] [US5] Register export-bundle, import-bundle, inspect-bundle, list-promotion-requests and approve-promotion as CLICommand extensions in core/src/main/java/jenkins/promotion/PromotionCommands.java. Follow interfaces.md streams, protected prompt, --apply, JSON and exit rules.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T051 [P] Wire admin-only counters and medians per interfaces.md, separate selection timing and sanitized verification/import log recorders in core/src/main/java/jenkins/promotion/PromotionMetrics.java and core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly.
- [X] T052 [P] Document scoped enrollment, promotion, approval and recovery with a worked permissions example in docs/promotion/controllers.adoc.
- [X] T053 [P] Document inspectable v1 layout, protection, permissions and failure handling with a worked archive in docs/promotion/bundle.adoc.
- [X] T054 [P] Map Job Import to preview, review and verified history with a worked migration, permissions, local credentials and recovery in docs/promotion/migration.adoc.
- [X] T055 Run specs/001-job-promotion/quickstart.md suites and WAR build on JDK 21 and repeat CI checks on 25. Verify disclosure, recovery, bounded staging, counters and SC-01–04 against specs/001-job-promotion/spec.md.
- [ ] T056 Record the five-lead SC-05 trial and schedule the SC-06 post-LTS quarterly ticket comparison in docs/promotion/validation.adoc using specs/001-job-promotion/quickstart.md thresholds.

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 → US5 → Polish
                       └───────────→ US4 ───→ Polish
```

US2 reuses the shared slot handling and history delivered in US1. US3 validates both intake modes. US4 can start after US1 with the protected submission check repeated after US3. US5 needs both intake modes and review. Finish both P2 branches before final validation. Within each phase follow ID order except for the parallel waves below. Complete tests as a separate wave before implementation.

### Parallel opportunities

Run T001–T002 together, then T004–T006 after T003. Run T051–T054 together before T055.

| Story | Parallel execution example |
|---|---|
| US1 | Write T017 and T018 together, then split transport, enrollment and history across T019–T021. |
| US2 | Write T027 and T028 together, then run T029 alongside T030. |
| US3 | Split state tests T033 from controller tests T034. Serialize service changes. |
| US4 | Run signature tests T041 alongside browser tests T042. |
| US5 | Split T045–T047 by harness suite. After T048, implement HTTP T049 and CLI T050 concurrently. |

## Implementation Strategy

Demonstrate the MVP after T026 using two disposable controllers and an unprotected target. Add offline transfer and protected review incrementally, rerunning each independent scenario after shared service changes. Integrate handoff and automation before release checks. Keep the post-LTS measurement separate from pre-release validation.
