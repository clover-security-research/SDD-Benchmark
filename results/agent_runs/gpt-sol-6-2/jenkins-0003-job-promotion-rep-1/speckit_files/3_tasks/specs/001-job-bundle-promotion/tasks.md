---
description: "Implementation tasks for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/promotion.md), and [validation guide](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Tasks marked [P] can run alongside the tasks named in the parallel examples once their prerequisites are ready. Paths in backticks are relative to the repository root.

## Phase 1 — Setup

- [ ] T001 Prepare disposable paired controllers on the existing WAR build and confirm the Folder and Credentials fixtures in `test/pom.xml` are available for the Java 21 and 25 validation in `specs/001-job-bundle-promotion/quickstart.md`.

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Implement persisted global configuration, administrator-only validation, and settings UI in `core/src/main/java/jenkins/promotion/PromotionSettings.java` and `core/src/main/resources/jenkins/promotion/PromotionSettings/config.jelly`. Apply the canonical rules for Settings.bundle limit, Settings.ordinary staging lifetime and Settings.approval deadline in [data-model.md](data-model.md).
- [ ] T003 [P] Implement persisted promotion key management and fingerprint discovery in `core/src/main/java/jenkins/promotion/ControllerIdentity.java` and `core/src/main/java/jenkins/promotion/IdentityAction.java`, citing [data-model.md](data-model.md) for Controller identity.version, Controller identity.public key, Controller identity.fingerprint and Controller identity.private key handle.
- [ ] T004 [P] Implement the bounded, versioned ZIP codec and manifest validation in `core/src/main/java/jenkins/promotion/BundleCodec.java` per [the bundle contract](contracts/promotion.md). Enforce [data-model.md](data-model.md) rules for Bundle.manifest version, Bundle.source URL/fingerprint, Bundle.exporter, Bundle.timestamp, Bundle.referenced plugin versions and Bundle.ordered items with relative path/type/configuration and protected secret material, including each item's relative path, type, configuration and protected secret material.
- [ ] T005 [P] Implement typed embedded-secret adapters and authenticated portable and recipient-bound envelopes in `core/src/main/java/jenkins/promotion/BundleSecrets.java` per [the bundle contract](contracts/promotion.md) and the Bundle.ordered items with relative path/type/configuration and protected secret material definition in [data-model.md](data-model.md). Bind manifest and items, validate protection metadata before loading XML and rewrap supported secret values for the target.
- [ ] T006 Implement common export traversal, permission and disclosure checks, plugin provenance and streaming bundle production in `core/src/main/java/jenkins/promotion/BundleExporter.java` using the codec, identity and secret adapters. Enforce Read and ExtendedRead for included items and Configure for secret disclosure. Report configurations that cannot be faithfully exported before emitting bytes.
- [ ] T007 Implement disk-backed staging, cleanup and preview generation in `core/src/main/java/jenkins/promotion/PromotionStaging.java` and `core/src/main/java/jenkins/promotion/PromotionPreview.java`. Resolve root and item-level authorization, item actions, side-by-side masked diffs, descriptor-aware plugin diagnostics, destination-scoped credential ID warnings and Jenkins label matching. Implement the [data-model.md](data-model.md) definitions for Preview.opaque ID, Preview.target folder and root item name, Preview.actor, Preview.provenance, Preview.staged content reference, Preview.item actions, Preview.masked diff and warnings, Preview.effective content signature, Preview.target baselines and Preview.creation/expiry, including target-private stable comparison and cleanup after successful apply or expiry.
- [ ] T008 Add shared XML validation/load and destination mutation fencing in `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/ItemGroupMixIn.java`, `core/src/main/java/hudson/model/Items.java` and `core/src/main/java/jenkins/promotion/DestinationMutationFence.java`. Cover ordinary configuration, create, move, delete and reload entry points, including folder integrations. Preserve ordinary item update behavior and support transaction-controlled publication.
- [ ] T009 Implement atomic apply, durable journaling and startup reconciliation in `core/src/main/java/jenkins/promotion/PromotionApply.java` and `core/src/main/java/jenkins/promotion/ApplyJournal.java`. Revalidate permissions and baselines inside the fence, apply parents first in place, roll back disk and live changes in reverse order, defer publication until commit and suppress writes and success history for unchanged items. Implement [data-model.md](data-model.md) rules for Apply attempt.ID, Apply attempt.request/generation when applicable, Apply attempt.destination scope, Apply attempt.preimages, Apply attempt.planned creations, Apply attempt.commit state and Apply attempt.history/event intents. Recover interrupted attempts before conflicting writes.
- [ ] T010 Implement committed history, retry-safe audit delivery and permission-gated history views in `core/src/main/java/jenkins/promotion/PromotionHistory.java`, `core/src/main/java/jenkins/promotion/PromotionAuditListener.java` and `core/src/main/resources/jenkins/promotion/PromotionHistory/index.jelly`. Publish from the journal only after commit and apply [data-model.md](data-model.md) rules for History entry.attempt ID and item identity, History entry.importer, History entry.optional approver, History entry.provenance, History entry.filtered manifest, History entry.masked diff and History entry.timestamp.
- [ ] T011 Wire the common preview/apply entry points and contract result mapping in `core/src/main/java/jenkins/promotion/PromotionService.java` and `core/src/main/java/jenkins/promotion/PromotionAction.java`. Use existing session, POST, crumb and API-token handling. Centralize the destination protection decision inside the mutation fence so every channel uses the same gate.

## Phase 3 — User Story 1: Promote an existing job from dev to production (P1)

**Goal** — Pull a job through a reusable verified link, review its changes and update it in place.

**Independent test** — Link two controllers, pull a scoped job with a supported secret and apply to an existing job. Compare masked warnings, functioning secret, build history, next build number and workspace. Repeat unchanged, rotate the identity, and check stale and replayed requests.

- [ ] T012 [P] [US1] Implement protected folder-owned link storage, verified discovery, safe status reporting and retest in `core/src/main/java/jenkins/promotion/ControllerLink.java`. Use Jenkins proxy and timeout conventions and bounded validated discovery redirects. Implement [data-model.md](data-model.md) rules for Controller link.destination folder identity, Controller link.display name, Controller link.source URL and verified fingerprint, Controller link.status and Controller link.last safe test result.
- [ ] T013 [P] [US1] Implement administrator-managed source grants and grant UI in `core/src/main/java/jenkins/promotion/SourceGrant.java` and `core/src/main/resources/jenkins/promotion/SourceGrant/config.jelly`. Enforce current administrator-approved scope and revocation using [data-model.md](data-model.md) definitions for Source grant.destination fingerprint, Source grant.allowed source item roots, Source grant.embedded-secret disclosure flag and Source grant.enabled state.
- [ ] T014 [US1] Implement dedicated peer authentication and browse/pull routes in `core/src/main/java/jenkins/promotion/PeerRequestVerifier.java` and `core/src/main/java/jenkins/promotion/LinkedPromotionAction.java` per the [controller contract](contracts/promotion.md). Require active pinned trust, current per-descendant grant scope, integrity, freshness and replay checks before returning authorized selections or recipient-bound bundles.
- [ ] T015 [US1] Add folder source management and Promote from… browse, pull, preview and deliberate apply in `core/src/main/java/jenkins/promotion/PromoteFromAction.java` and `core/src/main/resources/jenkins/promotion/PromoteFromAction/index.jelly`. Route linked selections to the shared staging and apply service, expose programmatic browsing and localize controls in `core/src/main/resources/jenkins/promotion/Messages.properties`.

## Phase 4 — User Story 2: Export and import a portable bundle (P1)

**Goal** — Move a nested folder using a passphrase-protected portable bundle.

**Independent test** — Export and import a nested folder under a new name and verify paths, settings and authorized secrets. With a wrong passphrase expect zero writes. Force final-item load failure and check earlier updates are restored, creations removed and success history absent.

- [ ] T016 [P] [US2] Add permission-gated browser and programmatic Export Bundle and Import Bundle actions in `core/src/main/java/jenkins/promotion/PortableBundleAction.java` and Jelly forms in `core/src/main/resources/jenkins/promotion/PortableBundleAction/index.jelly`. Use protected POST passphrase inputs, streaming download/upload and the shared preview/apply flow.
- [ ] T017 [P] [US2] Implement framed stdin, masked inspection, streaming export and preview-by-default import with optional apply as specified by the [CLI contract](contracts/promotion.md) in `core/src/main/java/hudson/cli/ExportBundleCommand.java`, `core/src/main/java/hudson/cli/BundleInspectCommand.java` and `core/src/main/java/hudson/cli/ImportBundleCommand.java`.

## Phase 5 — User Story 3: Require a second person for protected destinations (P1)

**Goal** — Bind protected apply to the exact reviewed generation and a distinct authorized approver.

**Independent test** — Submit into a protected descendant, verify no writes, reject self-approval and refresh a linked request in place. Change the source before approval and require fresh review. Apply with an eligible second actor and verify both actors in history. Check upload retention beyond staging expiry.

- [ ] T018 [P] [US3] Implement folder protection settings and governing-folder resolution in `core/src/main/java/jenkins/promotion/PromotionProtection.java` and `core/src/main/resources/jenkins/promotion/PromotionProtection/config.jelly`. Require Configure for settings and resolve the nearest protected ancestor for the destination and each affected item, citing Promotion request.governing folder and Promotion request.destination in [data-model.md](data-model.md).
- [ ] T019 [P] [US3] Implement persisted requests, immutable upload retention and maintenance in `core/src/main/java/jenkins/promotion/PromotionRequest.java` and `core/src/main/java/jenkins/promotion/PromotionRequestStore.java`. Implement the [data-model.md](data-model.md) transitions and field rules for Promotion request.ID, Promotion request.generation, Promotion request.requester, Promotion request.source selection or immutable upload, Promotion request.reviewed preview and signature, Promotion request.approver, Promotion request.timestamps, Promotion request.status and Promotion request.failure reason. Serialize claims, expiry and cleanup and reconcile interrupted applying states from the journal.
- [ ] T020 [US3] Enforce protected submissions, refresh and reviewed-generation approval in `core/src/main/java/jenkins/promotion/PromotionService.java` and `core/src/main/java/jenkins/promotion/PromotionApproval.java`. Retain immutable upload bytes, re-pull linked selections and return changed content or stale destination to review. Recheck requester and distinct approver eligibility on every governing folder before a single atomic apply claim.
- [ ] T021 [P] [US3] Expose authorized list, review, refresh and approval operations in `core/src/main/java/jenkins/promotion/PromotionRequestAction.java` and `core/src/main/resources/jenkins/promotion/PromotionRequestAction/index.jelly` per the [browser and HTTP contract](contracts/promotion.md).
- [ ] T022 [P] [US3] Add request listing and generation-bound approval CLI in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java` per the [CLI contract](contracts/promotion.md).

## Phase 6 — User Story 4: Start promotion on the source controller (P2)

**Goal** — Open a staged target preview from Promote to… while requiring deliberate target-side apply.

**Independent test** — Start a handoff from an authorized source item. Check unauthorized users receive no metadata, an eligible signed-in user can preview and must explicitly apply, and expired references require a restart.

- [ ] T023 [P] [US4] Implement authenticated handoff staging and expiring opaque references bound to the fixed target destination in `core/src/main/java/jenkins/promotion/HandoffStagingAction.java`. Require target session authorization to claim and preview, with the same protection gate at apply.
- [ ] T024 [P] [US4] Implement the source Promote to… item action, authorized export and configured target selection against the [handoff contract](contracts/promotion.md) in `core/src/main/java/jenkins/promotion/PromoteToAction.java` and `core/src/main/resources/jenkins/promotion/PromoteToAction/index.jelly`.
- [ ] T025 [US4] Connect the handoff response and opener to the shared preview and explicit target Apply in `core/src/main/java/jenkins/promotion/PromoteToAction.java` and `core/src/main/java/jenkins/promotion/HandoffStagingAction.java`.

## Phase 7 — User Story 5: Promote from release tooling (P2)

**Goal** — Let API-token users preview and apply in one request under the same approval and attribution rules.

**Independent test** — Submit an authorized token to ordinary and protected destinations. Expect an attributable committed result for the former and HTTP 202 with a pending request ID and zero destination writes for the latter.

- [ ] T026 [P] [US5] Implement API-token preview-and-apply result serialization in `core/src/main/java/jenkins/promotion/PromotionHttpResult.java` for committed, unchanged, queued and error outcomes per the [HTTP contract](contracts/promotion.md).
- [ ] T027 [P] [US5] Wire the authenticated programmatic combined POST operation to shared preview and explicit apply intent in `core/src/main/java/jenkins/promotion/PromotionAction.java`, preserving local permissions, protection routing and token-user attribution.
- [ ] T028 [US5] Connect combined POST responses to the serializer, including 202 on pending approval and safe failure responses, in `core/src/main/java/jenkins/promotion/PromotionAction.java`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T029 [P] Implement bounded counters, preview-to-apply median and sanitized diagnostics at export, pull, request transitions and committed create/update in `core/src/main/java/jenkins/promotion/PromotionMetrics.java`, `core/src/main/java/jenkins/promotion/BundleExporter.java`, `core/src/main/java/jenkins/promotion/LinkedPromotionAction.java`, `core/src/main/java/jenkins/promotion/PromotionRequestStore.java` and `core/src/main/java/jenkins/promotion/PromotionApply.java`.
- [ ] T030 [P] Document promotion workflows, concrete bundle schema and algorithm identifiers, inspection and Job Import plugin migration in `docs/job-bundle-promotion.md` and publish the format interoperability examples in `docs/job-bundle-format.md`.
- [ ] T031 Run the paired-controller acceptance and scale scenarios in `specs/001-job-bundle-promotion/quickstart.md`, including 312 jobs with bounded memory, secret migration and preserved builds, and first-attempt usability and median linked promotion time. Verify recovery under interruption, concurrent ordinary mutations and approval, stale and malformed inputs, safe diagnostics, visibility and once-only logical audit records. Track SC-005 in `specs/001-job-bundle-promotion/spec.md` using its post-release support-ticket measurement window.

## Dependencies and execution order

- Setup → foundation → US1 and US2. US1 and US2 share only the completed foundation.
- US1 and US2 → US3 for linked re-pull and portable upload approval. US1 and US3 → US4 for peer trust and protected apply. US2 and US3 → US5 for upload preview and protected routing. US4 and US5 can proceed concurrently.
- Foundation order: T002–T005 can start together. T006 follows T002–T005. T007 follows T002–T005. T008 can proceed independently of bundle and preview work after setup. T009 follows T007 and T008. T010 follows T009. T011 follows T007 and T009.
- Polish follows the story phases. T031 follows T029 and T030.

## Parallel execution examples

| Story | Tasks that can run together | Integration |
|---|---|---|
| US1 | T012 link configuration and T013 source grants | T014 peer routes, then T015 folder workflow |
| US2 | T016 browser and programmatic actions and T017 CLI commands | Verify both through the same service |
| US3 | T018 protection settings and T019 request persistence | T020 approval service, then T021 browser/HTTP and T022 CLI concurrently |
| US4 | T023 target staging and T024 source action using the handoff contract | T025 connect the target preview |
| US5 | T026 result serialization and T027 POST handler against the HTTP contract | T028 connect HTTP responses |

## Implementation strategy

Validate the shared foundation and US1 first as the linked-promotion MVP on an unprotected destination. Add US2 for portable migration, then complete US3 before releasing protected workflows. Add US4 and US5 using the same apply gate. Run each story's independent acceptance scenario at its checkpoint and complete cross-cutting validation before release.

The P1 stories follow specification order, with the approval story integrating both delivery channels. The plan and quickstart provide verification scenarios. The specification requests acceptance outcomes, so verification uses those scenarios without adding a separate test-writing phase.
