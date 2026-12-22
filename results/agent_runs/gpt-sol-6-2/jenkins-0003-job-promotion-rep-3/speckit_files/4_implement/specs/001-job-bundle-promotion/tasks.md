---
description: "Implementation tasks for Job Bundles and Controller-to-Controller Promotion"
---

# Tasks — Job Bundles and Controller-to-Controller Promotion

**Input** — `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/interfaces.md`, and `quickstart.md` in this feature directory.

**Format** — `[P]` marks work that can overlap the named companion tasks once their prerequisites are complete. Story tags identify the owning increment. Data-model references use the field phrases from the canonical table, including grouped fields.

## Phase 1 — Setup

- [X] T001 Verify the documented JDK and Maven prerequisites, reactor targets and the existing Folder, Credentials and Instance Identity test dependencies against `pom.xml`, `test/pom.xml` and `specs/001-job-bundle-promotion/quickstart.md`. Record compatibility results in the quickstart.

## Phase 2 — Foundational work

- [X] T002 Add administrator-owned configuration for archive limits, staging retention, review expiry and network allowlists in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java` and `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly`. Implement `Promotion settings and metrics.Bundle, staging and review limits` and `Promotion settings and metrics.approved network destinations` from `data-model.md` and apply the plan's 200 MiB default in bytes.
- [X] T003 [P] Implement bounded controller-owned disk spooling, atomic protected metadata storage and ordinary staging cleanup in `core/src/main/java/jenkins/promotion/PromotionStorage.java`. Apply the retention and separation requirements for `Import preview.Preview ID` and `Promotion request.protected payload reference` in `data-model.md`.
- [X] T004 [P] Implement the JDK-only versioned streaming bundle codec and canonical ZIP/manifest binding in `cli/src/main/java/hudson/cli/JobBundleCodec.java` and `cli/src/main/java/hudson/cli/JobBundleManifest.java` per the Bundle v1 contract. Enforce the `data-model.md` definitions of `Bundle.Manifest version`, `Bundle.source URL and key fingerprint`, `Bundle.exporter`, `Bundle.export timestamp`, `Bundle.item paths and descriptors`, `Bundle.referenced plugins and versions`, `Bundle.XML digests`, `Bundle.credential references`, `Bundle.omitted field descriptors` and `Bundle.optional secret envelope`.
- [X] T005 [P] Implement shared authenticated file and verified-recipient envelopes with bounded KDF parameters in `cli/src/main/java/hudson/cli/JobBundleEnvelope.java`. Follow the Bundle v1 contract and `data-model.md` for `Secret envelope.Format profile`, `Secret envelope.recipient fingerprint or passphrase KDF metadata`, `Secret envelope.nonce`, `Secret envelope.authenticated manifest binding` and `Secret envelope.encrypted records keyed by item and field`.
- [ ] T006 Implement optional capability adapters for transaction-capable item/container types, schema-aware secret omission and destination re-encryption, inherited credential lookup and label validation in `core/src/main/java/jenkins/promotion/PromotionCapabilities.java` and `core/src/main/java/jenkins/promotion/PortableSecretFields.java`. Use isolated plugin loading, exclude credential records and fail safely for unsupported types or ambiguous secret mappings. Implement `Bundle.credential references`, `Bundle.omitted field descriptors` and the import behavior for `Secret envelope.encrypted records keyed by item and field` from `data-model.md`.
- [ ] T007 Implement reusable parent-first bundle export with visible and ExtendedRead traversal, branch pruning, folder XML, item-scoped secret permission and opt-in, and linked grant checks in `core/src/main/java/jenkins/promotion/BundleExporter.java` and `core/src/main/java/jenkins/promotion/PromotionPermissions.java`. Use the shared codec and envelope for both linked pulls and file exports.
- [ ] T008 Implement shared staging, descriptor and Jenkins name validation, per-item authorization including projected containers and admin-only root import, masked side-by-side diffs, all preview warnings and canonical source/destination bindings in `core/src/main/java/jenkins/promotion/ImportPreviewService.java` and `core/src/main/java/jenkins/promotion/ImportPreview.java`. Implement `Import preview.Preview ID`, `Import preview.owner`, `Import preview.source kind and revision`, `Import preview.request selection`, `Import preview.destination identity`, `Import preview.item actions`, `Import preview.masked diffs`, `Import preview.warnings`, `Import preview.affected policies` and `Import preview.base/configuration digests` from `data-model.md`. Classify creates, updates and unchanged items and reject foreign, expired and consumed IDs.
- [ ] T009 Implement shared mutation coordination for ordinary config edits, renames/moves, creates, deletes and protection changes, with consistent locking and a queue start barrier, in `core/src/main/java/jenkins/promotion/PromotionMutationBoundary.java`, `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Items.java`, `core/src/main/java/hudson/model/Queue.java`, and `core/src/main/java/jenkins/model/Jenkins.java`. Require adapter participation for supported plugin mutators and reject unsupported mutations before writes.
- [ ] T010 Implement restricted durable write-ahead records and startup recovery in `core/src/main/java/jenkins/promotion/ApplyJournal.java` and `core/src/main/java/jenkins/promotion/PromotionRecovery.java`. Restore incomplete items before exposure and reconcile committed publication by operation ID. Implement `Apply journal.Operation ID`, `Apply journal.expected destination revisions`, `Apply journal.attempted entries with before-images or create intents`, `Apply journal.commit status` and `Apply journal.audit publication state` from `data-model.md`.
- [ ] T011 Implement the shared apply coordinator in `core/src/main/java/jenkins/promotion/PromotionApplyService.java` and the in-place XML mutation participation in `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/Items.java`. Recheck source, destination, policy and authorization before commit, including protected ancestors and nested targets. Route protected intents through an approval gate that fails closed until review handling is available. Journal each attempt before mutation, defer notifications, preserve identity and storage on updates, and roll back live objects, disk state and new registrations in reverse order, including the failing mutation.
- [ ] T012 Implement durable per-item committed history, current viewer filtering and an audit listener in `core/src/main/java/jenkins/promotion/PromotionHistory.java`, `core/src/main/java/jenkins/promotion/PromotionHistoryAction.java`, `core/src/main/java/jenkins/promotion/PromotionListener.java` and `core/src/main/resources/jenkins/promotion/PromotionHistoryAction/index.jelly`. Publish only changed items and reconcile by operation ID. Implement `History entry.Operation and item IDs`, `History entry.timestamp`, `History entry.action`, `History entry.initiator`, `History entry.reviewer`, `History entry.sanitized source/manifest` and `History entry.masked diff` from `data-model.md`.

## Phase 3 — US1 Promote from a linked controller (P1, MVP)

**Goal** — Configure verified scoped trust and promote an allowed source job or tree from the destination.

**Independent test** — Link two controllers with a constrained grant, preview an allowed job and apply it over a target with build #412. Verify history, next build number and workspace are preserved, out-of-scope names and configurations stay undisclosed, and revocation blocks browse, pull and outstanding applies.

- [ ] T013 [P] [US1] Add peer contract and linked promotion acceptance coverage for discovery, scoped browsing, pull, revocation and existing job identity in `test/src/test/java/jenkins/promotion/LinkedPromotionTest.java` against `specs/001-job-bundle-promotion/contracts/interfaces.md`.
- [ ] T014 [P] [US1] Add acceptance regression coverage for load failure after earlier writes, concurrent destination edits and interrupted apply recovery in `test/src/test/java/jenkins/promotion/PromotionRecoveryTest.java`.
- [ ] T015 [US1] Implement folder-owned source configuration, pinned identity verification and source administrator acceptance, scoping and revocation in `core/src/main/java/jenkins/promotion/ControllerTrustStore.java` and `core/src/main/java/jenkins/promotion/ControllerTrustAction.java`. Implement `Controller link and grant.Link ID`, `Controller link and grant.owner folder`, `Controller link and grant.name`, `Controller link and grant.source URL`, `Controller link and grant.pinned fingerprint`, `Controller link and grant.peer grant ID`, `Controller link and grant.target identity`, `Controller link and grant.allowed source roots`, `Controller link and grant.secret policy` and `Controller link and grant.trust revision` from `data-model.md`.
- [ ] T016 [US1] Implement approved HTTPS destination and redirect validation, request signing and verification, durable atomic replay reservation by sender/nonce and scoped peer operations in `core/src/main/java/jenkins/promotion/PromotionPeerClient.java` and `core/src/main/java/jenkins/promotion/PromotionPeerAction.java`. Enforce the peer contract before serving tree or bundle bytes, and sanitize connection diagnostics.
- [ ] T017 [US1] Wire authorized source listing and pull into preview/apply and revalidate trust and reviewed content at apply in `core/src/main/java/jenkins/promotion/LinkedPromotionService.java` and `core/src/main/java/jenkins/promotion/DestinationPromotionAction.java`. Render masked decisions with explicit POST apply and normal crumbs in `core/src/main/resources/jenkins/promotion/DestinationPromotionAction/index.jelly`.
- [ ] T018 [US1] Add localized source management, discovery feedback and **Promote from…** selection views in `core/src/main/resources/jenkins/promotion/ControllerTrustAction/index.jelly` and `core/src/main/resources/jenkins/promotion/DestinationPromotionAction/sources.jelly`.

## Phase 4 — US2 Export and import a bundle (P1)

**Goal** — Move a permission-filtered tree between unlinked controllers with optional portable secrets.

**Independent test** — Export and import 312 authorized nested jobs with a hidden descendant, supported embedded secret and credential reference. Verify hierarchy, safe offline inspection, secret usability and masking, omitted-value preservation and missing credential warnings.

- [X] T019 [P] [US2] Add Bundle v1 and offline CLI contract coverage for bounded processing, invalid input, wrong passphrase and inspection without network access in `cli/src/test/java/hudson/cli/JobBundleCodecTest.java`.
- [ ] T020 [P] [US2] Add nested migration acceptance coverage with permission pruning, secrets, credentials and unchanged destination-only items in `test/src/test/java/jenkins/promotion/BundleMigrationTest.java`.
- [X] T021 [P] [US2] Implement local `bundle-inspect` dispatch and explicit protected secret inspection in `cli/src/main/java/hudson/cli/CLI.java` and `cli/src/main/java/hudson/cli/BundleInspectCommand.java`.
- [ ] T022 [P] [US2] Implement server CLI export, preview import and reviewed apply with contract-compatible streams, protected passphrase input and structured outcomes in `core/src/main/java/hudson/cli/ExportJobBundleCommand.java`, `core/src/main/java/hudson/cli/ImportJobBundleCommand.java` and `core/src/main/java/hudson/cli/ApplyJobBundleCommand.java`.
- [ ] T023 [US2] Add item export and destination multipart preview routes and localized forms using shared services in `core/src/main/java/jenkins/promotion/ItemPromotionAction.java`, `core/src/main/java/jenkins/promotion/DestinationPromotionAction.java`, `core/src/main/resources/jenkins/promotion/ItemPromotionAction/export.jelly` and `core/src/main/resources/jenkins/promotion/DestinationPromotionAction/importBundle.jelly`. Use the contract's HTTP error mappings and protect passphrase input and archive responses.

## Phase 5 — US3 Approve a protected-folder promotion (P1)

**Goal** — Require one distinct reviewer authorized across all applicable protected folders before committing a protected promotion.

**Independent test** — Use two users to submit and approve a linked request under nested protected ancestors. Verify self and partial-rights approval fail, a same-selection configuration change requires renewed review, and expiry, restart and duplicate approval leave the destination consistent.

- [ ] T024 [P] [US3] Add request contract, authorization, refresh, expiry, restart and duplicate approval cases for linked and uploaded payloads in `test/src/test/java/jenkins/promotion/ProtectedPromotionTest.java`.
- [ ] T025 [US3] Implement folder policy configuration and resolve existing protected ancestors and affected nested destinations under the shared mutation boundary in `core/src/main/java/jenkins/promotion/PromotionProtection.java` and `core/src/main/resources/jenkins/promotion/DestinationPromotionAction/protection.jelly`.
- [ ] T026 [US3] Implement durable compare-and-set request lifecycle and protected upload retention independent of staging in `core/src/main/java/jenkins/promotion/PromotionRequest.java` and `core/src/main/java/jenkins/promotion/PromotionRequestStore.java`. Implement `Promotion request.Request ID`, `Promotion request.requester`, `Promotion request.destination`, `Promotion request.selection/provenance`, `Promotion request.reviewed digest`, `Promotion request.policy snapshot`, `Promotion request.redacted preview`, `Promotion request.reviewer`, `Promotion request.timestamps`, `Promotion request.expiry`, `Promotion request.state` and `Promotion request.protected payload reference` from `data-model.md`. Clean payloads on terminal disposition and keep the original review deadline on refresh.
- [ ] T027 [US3] Integrate protected intents and approval with shared apply in `core/src/main/java/jenkins/promotion/PromotionReviewService.java` and `core/src/main/java/jenkins/promotion/PromotionApplyService.java`. Recheck requester rights and all applicable reviewer rights, refetch linked input under current trust, compare reviewed digests and return changes to pending review. Bind the reviewer to committed history and reconcile interrupted applications.
- [ ] T028 [P] [US3] Implement request list/detail, approval and refresh routes and localized views in `core/src/main/java/jenkins/promotion/PromotionRequestsAction.java` and `core/src/main/resources/jenkins/promotion/PromotionRequestsAction/index.jelly` per the review contract.
- [ ] T029 [P] [US3] Implement destination-scoped request list, approve and refresh commands in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java`, `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java` and `core/src/main/java/hudson/cli/RefreshPromotionRequestCommand.java` per the review contract.

## Phase 6 — US4 Start promotion from the source (P2)

**Goal** — Carry the selected source item to an authorized target session for explicit preview.

**Independent test** — Open a source handoff in a signed-out target session, verify destination authorization and confirm with a target-origin POST. Check that preview loading leaves jobs unchanged and expired or redeemed handles fail.

- [ ] T030 [P] [US4] Add browser and peer handoff contract coverage for sign-in, authorization, crumbs, expiry and replay in `test/src/test/java/jenkins/promotion/PromotionHandoffTest.java`.
- [ ] T031 [US4] Implement opaque handoff issuance, storage and authorized one-time redemption in `core/src/main/java/jenkins/promotion/PromotionHandoffService.java` and `core/src/main/java/jenkins/promotion/PromotionPeerAction.java`. Implement `Handoff.Digest of opaque handle`, `Handoff.link`, `Handoff.selected item and destination`, `Handoff.issue/expiry timestamps` and `Handoff.redemption state` from `data-model.md`.
- [ ] T032 [US4] Add localized **Promote to…**, target landing and authorized confirmation that calls the shared linked preview in `core/src/main/java/jenkins/promotion/PromotionHandoffAction.java` and `core/src/main/resources/jenkins/promotion/PromotionHandoffAction/index.jelly`.

## Phase 7 — US5 Import from release tooling (P2)

**Goal** — Support authenticated immediate import while retaining the same preview, authorization and review semantics.

**Independent test** — Apply a bundle using an API-token automation identity in an authorized unprotected destination. Verify operation results and attribution, then verify protected apply opens a request and missing Create or Configure produces a denial.

- [ ] T033 [P] [US5] Add API-token HTTP and CLI automation contract coverage for status, permission denial, protected requests and attributable history in `test/src/test/java/jenkins/promotion/PromotionAutomationTest.java`.
- [ ] T034 [US5] Wire multipart `mode=apply` and CLI `--apply` through the shared preview and apply intent in `core/src/main/java/jenkins/promotion/DestinationPromotionAction.java` and `core/src/main/java/hudson/cli/ImportJobBundleCommand.java`. Preserve normal Jenkins authentication and crumb behavior and return the contract's committed operation or review request result with automation attribution.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T035 [P] Add administrator-only aggregate reporting, idempotent transition accounting and safe outcome diagnostics in `core/src/main/java/jenkins/promotion/PromotionMetrics.java`, `core/src/main/java/jenkins/promotion/PromotionMetricsAction.java`, `core/src/main/java/jenkins/promotion/BundleExporter.java`, `core/src/main/java/jenkins/promotion/LinkedPromotionService.java`, `core/src/main/java/jenkins/promotion/PromotionReviewService.java` and `core/src/main/java/jenkins/promotion/PromotionApplyService.java`. Implement `Promotion settings and metrics.scoped counters` and `Promotion settings and metrics.preview-to-commit observation data` from `data-model.md`.
- [ ] T036 [P] Write operator, interoperability and Job Import migration guides in `docs/job-promotion.md`, `docs/job-bundle-format.md` and `docs/job-import-migration.md`. Publish deterministic interoperability fixtures in `cli/src/test/resources/hudson/cli/job-bundle-v1.json` and document permissions, capability compatibility and protected input.
- [ ] T037 Build the weekly WAR, confirm permission-gated rollout without a feature flag, run the affected reactor suites and two-controller acceptance matrix, and record results and rollout measurements in `specs/001-job-bundle-promotion/quickstart.md`. Capture the 312-job run, routine promotion median, first-attempt completion across five release leads, and the support-ticket baseline and two-LTS-quarter follow-up.

## Dependencies and execution order

- Setup → foundation → US1 and US2. US1 and US2 share the foundation and can start independently. Sequence T017 and T023 because they both edit the destination action.
- US1 and US2 → US3 for end-to-end acceptance of both linked and uploaded requests. US3 implementation uses the shared apply boundary and can begin with T024–T026 after the foundation.
- US1 → US4 for peer trust and preview. US2 and US3 → US5 for upload and protected apply. US4 and US5 can complete independently.
- Foundation chains are T002 → T003–T005, T004–T006 → T007, T003–T007 → T008, and T008–T010 → T011 → T012.
- Within each story, write the acceptance coverage first, then implement in checklist order except where marked parallel below. Final acceptance follows all implementation and documentation.

## Parallel execution examples

| Story | Work that can overlap |
|---|---|
| US1 | T013 and T014 cover linked behavior and recovery in separate files. |
| US2 | T019 and T020 cover codec and migration in separate files. T021 and T022 can then implement client and server CLI in separate modules. |
| US3 | After T027, T028 and T029 expose the same review service through separate web and CLI files. |
| US4 | T030 can develop handoff acceptance coverage alongside US5's T033 once both stories' prerequisites are ready. |
| US5 | T033 covers automation while US4's T030 covers handoff. T034 follows T033 and can overlap T032. |

## Implementation strategy

1. Complete the foundation and US1, then validate scoped linked promotion and transactional update as the MVP.
2. Deliver US2 for offline migrations, then US3 for protected review across both inputs.
3. Deliver US4 and US5 once their dependencies are available. Complete final validation before weekly release.
