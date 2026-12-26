---
description: "Implementation tasks for Jenkins job bundles and promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md), [transport contract](contracts/transport.md) and [rehearsal](quickstart.md). Paths below are repository-relative. Field references use the entity and descriptive field names from the data-model table.

## Phase 1 — Setup

- [ ] T001 Prepare shared Jenkins harness fixtures in `test/src/test/java/jenkins/model/promotion/PromotionFixtures.java` using the plugin dependencies in `test/pom.xml`, separate controller homes and identities, controlled time and an injectable mutation failure point. Follow quickstart.md for the runtime and reactor.

## Phase 2 — Foundation

- [ ] T002 [P] Implement administrator configuration and localized form in `core/src/main/java/jenkins/model/promotion/PromotionConfiguration.java` and `core/src/main/resources/jenkins/model/promotion/PromotionConfiguration/config.jelly` per data-model.md (`Global settings.Max bundle bytes`, `Global settings.ordinary staging retention`, `Global settings.unapproved lifetime`).
- [ ] T003 [P] Implement private versioned storage with opaque IDs, restricted files, crash-safe replacement and destination-protected payloads in `core/src/main/java/jenkins/model/promotion/PromotionStore.java`.
- [ ] T004 [P] Implement streaming ZIP read/write, bounded spooling and canonical manifest validation in `core/src/main/java/jenkins/model/promotion/BundleCodec.java` against contracts/transport.md, including compressed, expanded, entry, metadata, count and concurrency bounds. Implement data-model.md (`Bundle.Versioned manifest`, `Bundle.provenance`, `Bundle.relative paths`, `Bundle.type IDs`, `Bundle.plugin versions`, `Bundle.item config entries`, `Bundle.portable secret metadata`, `Bundle.Upload digest`).
- [ ] T005 Define optional typed item adapters and implement the job projection in `core/src/main/java/jenkins/model/promotion/PromotionItemAdapter.java`. Honor ExtendedRead and disclosure rules including plugin redactors, authenticate slot bindings, exclude local state and credential stores, retain IDs, preserve safely matched omissions, block unsafe or required missing fields and rebind portable values with destination Secret APIs.
- [ ] T006 Implement manual-equivalent source and destination checks in `core/src/main/java/jenkins/model/promotion/PromotionAuthorization.java` for complete selections, scoped delegations, ancestor visibility, admin root import, destination Create, parent and descriptor checks, naming and existing-item Configure. Reject inaccessible selections as a unit.
- [ ] T007 Implement immutable revisions, semantic secret comparison, create/update/unchanged classification, scoped credential resolution, plugin/version and unmatched-label warnings, and isolated load preflight in `core/src/main/java/jenkins/model/promotion/PromotionPreview.java`. Implement data-model.md (`Stage and preview revision.Owner`, `Stage and preview revision.destination`, `Stage and preview revision.acquisition mode`, `Stage and preview revision.upload digest or link ID and original selection`, `Stage and preview revision.expanded sorted paths`, `Stage and preview revision.creation/expiry times`, `Stage and preview revision.protected config payloads`, `Stage and preview revision.masked diff and warnings per path`, `Stage and preview revision.destination config revisions or absence`, `Stage and preview revision.item type/identity`, `Stage and preview revision.parent identity`, `Stage and preview revision.applicable protection snapshot`).
- [ ] T008 Coordinate ordinary item reads, saves, moves, deletes, creates and build starts with ordered ancestor, name and protection locks in `core/src/main/java/jenkins/model/promotion/PromotionMutationGuard.java`, `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Queue.java` and `core/src/main/java/hudson/model/ItemGroupMixIn.java`. Recheck revisions, permissions, planned parents and protection under the guard.
- [ ] T009 Implement durable in-place apply and startup recovery in `core/src/main/java/jenkins/model/promotion/PromotionTransaction.java` per plan.md §2 and data-model.md (`Apply journal.Transaction ID`, `Apply journal.reviewed and actual revision IDs`, `Apply journal.actor(s)`, `Apply journal.ordered operations`, `Apply journal.durable old configuration bytes and item identities`, `Apply journal.new paths`, `Apply journal.progress and commit marker`). Defer events until commit, verify reverse rollback including partial writes and gate affected items through restart recovery.
- [ ] T010 Connect acquire, preview and revision-bound apply through `core/src/main/java/jenkins/model/promotion/PromotionService.java`. Reauthorize owner and destination on access, release consumed/expired ordinary stages, skip unchanged items and return sanitized failures with rollback status.

## Phase 3 — US1 Promote a release from production (P1, MVP)

**Independent check** From an accepted folder link, a lead without a source account previews one masked update, applies it and runs build #413 with the original workspace, build #412 and working password.

- [ ] T011 [US1] Verify accepted and rejected tree/pull requests, pin and receipt checks, masked diffs and the build #412 release rehearsal in `test/src/test/java/jenkins/model/promotion/LinkedPromotionTest.java`. Establish the failing acceptance cases before wiring this story.
- [ ] T012 [P] [US1] Implement folder source settings, proxy-aware HTTPS discovery, authorized bounded redirects, fingerprint display and escaped restricted diagnostics in `core/src/main/java/jenkins/model/promotion/PromotionSources.java` and `core/src/main/resources/jenkins/model/promotion/PromotionSources/config.jelly` per data-model.md (`Folder settings.Destination folder identity`, `Folder settings.protected flag`, `Folder settings.named source links`, `Folder settings.canonical source URL`, `Folder settings.pinned public key/fingerprint`, `Folder settings.delegation identifier`, `Folder settings.allowed source scope`). Preserve bindings on moves and initialize local defaults.
- [ ] T013 [P] [US1] Implement source-admin acceptance/revocation and scoped grant resolution in `core/src/main/java/jenkins/model/promotion/PromotionTrust.java` and `core/src/main/resources/jenkins/model/promotion/PromotionTrust/index.jelly` per data-model.md (`Source delegation.Target public key and fingerprint`, `Source delegation.target team/folder binding`, `Source delegation.allowed source roots`, `Source delegation.allowed configuration and secret disclosure scope`, `Source delegation.accepting administrator ID`, `Source delegation.timestamp and revocation state`).
- [ ] T014 [US1] Implement signed tree/pull endpoints and client, target-bound payload protection and receipt verification using established providers in `core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java` per contracts/transport.md. Verify pins, scope, audience, exact selection, freshness and nonce uniqueness on each operation.
- [ ] T015 [US1] Wire named multi-selection browse, linked preview, side-by-side masked diff and deliberate apply to permission-based Stapler actions in `core/src/main/java/jenkins/model/promotion/PromotionAction.java` and `core/src/main/resources/jenkins/model/promotion/PromotionAction/preview.jelly`. Implement contracts/interfaces.md response fields, visibility, status codes, POST/crumb and private caching rules.
- [ ] T016 [US1] Publish commit-linked history and its item action in `core/src/main/java/jenkins/model/promotion/PromotionHistory.java` and `core/src/main/resources/jenkins/model/promotion/PromotionHistory/index.jelly` per data-model.md (`Promotion record.Commit ID`, `Promotion record.timestamps`, `Promotion record.requester/importer`, `Promotion record.approver if applicable`, `Promotion record.source description`, `Promotion record.sanitized manifest`, `Promotion record.reviewed and actual masked changes`, `Promotion record.per-item create/update relation`). Track moves/deletes and filter each read by current ACL.

## Phase 4 — US2 Try a production job in a sandbox (P1)

**Independent check** Move ios-nightly between unlinked controllers. Enter the passphrase once, see the masked password and missing scoped credential, provision the reference and build the imported job.

- [ ] T017 [US2] Verify interoperable file-mode fixtures, incorrect passphrases, scoped credential warnings and redacted exports preserving existing passwords in `test/src/test/java/jenkins/model/promotion/PortablePromotionTest.java`. Establish the failing acceptance cases before wiring this story.
- [ ] T018 [P] [US2] Implement file-mode authenticated secret payloads and interoperable inspection decoding in `core/src/main/java/jenkins/model/promotion/PortableBundleProtection.java` using the exact JCA parameters, encoding and associated data in contracts/transport.md.
- [ ] T019 [P] [US2] Build permission-based export and multipart import forms in `core/src/main/resources/jenkins/model/promotion/PromotionAction/export.jelly` and `core/src/main/resources/jenkins/model/promotion/PromotionAction/import.jelly` following contracts/interfaces.md.
- [ ] T020 [US2] Connect file export and upload handlers in `core/src/main/java/jenkins/model/promotion/PromotionAction.java` to the shared codec, source authorization and import service. Authenticate the entire upload before preview, preserve its digest and accept a single passphrase without persisting it.

## Phase 5 — US3 Review a protected release (P1)

**Independent check** Submit a mixed selection below a protected ancestor. Verify zero writes, deny self-approval, refresh linked content under the original ID/deadline and approve as a second eligible person. Check both diffs and deny expired approval.

- [ ] T021 [US3] Verify mixed protected submissions, requester-only refresh, independent approval, changed membership, pinned uploads, expiry and recovery across restart in `test/src/test/java/jenkins/model/promotion/ReviewPromotionTest.java`. Establish the failing acceptance cases before wiring this story.
- [ ] T022 [P] [US3] Implement folder Configure protection controls and whole-selection protected ancestor resolution from existing target state in `core/src/main/java/jenkins/model/promotion/PromotionProtection.java` and `core/src/main/resources/jenkins/model/promotion/PromotionProtection/config.jelly`.
- [ ] T023 [P] [US3] Implement persistent compare-and-set transitions, pinning, periodic cleanup and restart reconciliation in `core/src/main/java/jenkins/model/promotion/PromotionRequest.java` per the lifecycle and data-model.md (`Request.ID`, `Request.revision pointer`, `Request.requester ID`, `Request.destination`, `Request.source selection or upload digest`, `Request.original creation and expiry`, `Request.state/version`, `Request.approval actor/time`, `Request.transaction ID`, `Request.sanitized outcome`).
- [ ] T024 [US3] Integrate the review gate, requester-only linked refresh and independent approval in `core/src/main/java/jenkins/model/promotion/PromotionService.java`. Recheck both actors and all protected folders, repull latest same-list content, reject changed membership until refresh, bind uploads to original bytes and reconcile retries by transaction ID.
- [ ] T025 [US3] Expose filtered list/detail, refresh and approve actions in `core/src/main/java/jenkins/model/promotion/PromotionRequestsAction.java` and `core/src/main/resources/jenkins/model/promotion/PromotionRequestsAction/index.jelly`, including state, original expiry, reviewed revision, latest-content notice and allowed actions.

## Phase 6 — US4 Start on the development controller (P2)

**Independent check** Follow Promote to… with and without an authorized target session. An authorized user reaches a populated preview and must confirm separately to apply.

- [ ] T026 [US4] Verify authenticated target landing and stage-only semantics, including denied destination access and separate confirmation in `test/src/test/java/jenkins/model/promotion/HandoffPromotionTest.java`. Establish the failing acceptance cases before wiring this story.
- [ ] T027 [P] [US4] Add the source job's Promote to… destination picker and navigation carrying only configured source and selection hints in `core/src/main/resources/jenkins/model/promotion/PromotionAction/promoteTo.jelly`.
- [ ] T028 [P] [US4] Implement the authenticated target landing page and crumb-protected stage-only POST in `core/src/main/java/jenkins/model/promotion/PromotionHandoff.java` and `core/src/main/resources/jenkins/model/promotion/PromotionHandoff/index.jelly`. Resolve the known link, check scope and target authority, support login resumption and reject callback URLs, credentials, uploads and apply instructions.

## Phase 7 — US5 Move a team folder (P2)

**Independent check** Migrate 312 nested jobs, preserving relative paths, folder views/settings, target-only items and build records. Repeat unchanged, then inject a mid-apply failure and verify full restoration.

- [ ] T029 [US5] Verify the 312-job migration, unchanged rerun and rollback after both a create and an update, including runtime registries and history in `test/src/test/java/jenkins/model/promotion/FolderPromotionTest.java`. Establish the failing acceptance cases before wiring this story.
- [ ] T030 [P] [US5] Implement optional mutable-folder adapter in `core/src/main/java/jenkins/model/promotion/PromotionFolderAdapter.java` for views, properties, child registries, scoped credential references and destination-local exclusions. Support isolated preflight, in-place reload and rollback with real plugin types.
- [ ] T031 [P] [US5] Implement common-ancestor path mapping, complete recursive enumeration and authorized intermediate folder snapshots in `core/src/main/java/jenkins/model/promotion/PromotionSelection.java`. Reject overlap, hidden descendants and aliases while bounding memory.
- [ ] T032 [US5] Connect folder exports, pulls and bulk imports to selection and folder adapters in `core/src/main/java/jenkins/model/promotion/PromotionService.java` and `core/src/main/java/jenkins/model/promotion/PromotionAction.java`. Create parent-first, reauthorize children in created parents and include the whole expansion in a single transaction or request.

## Phase 8 — US6 Automate a release (P2)

**Independent check** Use a token on ordinary and protected destinations. Verify attributed success versus pending review, then list and independently approve via CLI. Concurrent approval produces one commit.

- [ ] T033 [US6] Verify CLI and HTTP response parity for staged, direct and protected token imports, client-local secret input, attribution and concurrent approval in `test/src/test/java/jenkins/model/promotion/AutomationPromotionTest.java`. Establish the failing acceptance cases before wiring this story.
- [ ] T034 [P] [US6] Implement local passphrase-file and no-echo prompt handling in `cli/src/main/java/hudson/cli/CLI.java`, framing secret input separately from streamed archive bytes.
- [ ] T035 [P] [US6] Implement revision-bound list and approval commands in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java` using current caller permissions and shared request transitions.
- [ ] T036 [US6] Implement `core/src/main/java/hudson/cli/ExportBundleCommand.java` and `core/src/main/java/hudson/cli/ImportBundleCommand.java` with args4j, the client framing, ZIP/JSON stdout, stderr diagnostics, staged apply and standard exit codes per contracts/interfaces.md.
- [ ] T037 [US6] Wire explicit token-authenticated combined import/apply for multipart and CLI in `core/src/main/java/jenkins/model/promotion/PromotionService.java` and `core/src/main/java/jenkins/model/promotion/PromotionAction.java`. Preserve token-owner identity, return 200 for commit or 202 for whole-batch review and reject session-based combined apply.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T038 [P] Implement durable transition counters, median preview-to-commit time over a documented interval, correlated sanitized diagnostics and replay-identifiable import audit events in `core/src/main/java/jenkins/model/promotion/PromotionMetrics.java` and `core/src/main/java/jenkins/model/promotion/PromotionAuditListener.java`. Wire producers to service and recovery paths.
- [ ] T039 [P] Localize action labels, settings and command help in `core/src/main/resources/jenkins/model/promotion/Messages.properties` and `core/src/main/resources/hudson/cli/Messages.properties`. Publish manual, linked, protected, scripted, authenticated inspection and Job Import migration guides in `core/src/main/resources/jenkins/model/promotion/promotion-guide.html`.
- [ ] T040 Verify all six journeys with the reactor, restart, two-controller and plugin fixtures in `specs/001-promote-job-bundles/quickstart.md`. Include format interoperability, authorization changes, stale revisions, malformed/oversized archives, interrupted apply, concurrent approval, retention, audit redaction and zero successful changes after rollback. Record counts, timing, peak heap and staging space for the 312-job run, and the post-LTS ticket measurement window and baseline.

## Dependencies and parallel execution

Setup → foundation → US1. US2 can start after foundation. US3 integrates the linked and uploaded acquisition paths from US1 and US2. US4 needs US1. US5 extends US1 and US2 and exercises US3 for protected folders. US6 needs US2 and US3. Polish and full rehearsal follow all six stories.

| Story | Parallel execution example |
| --- | --- |
| US1 | T012 folder discovery and T013 source acceptance can proceed together against the transport contract. |
| US2 | T018 file protection and T019 forms can proceed together before T020. |
| US3 | T022 folder policy and T023 request persistence can proceed together before T024. |
| US4 | T027 source navigation and T028 target landing share only the interface contract. |
| US5 | T030 folder adaptation and T031 selection mapping can proceed together before integration. |
| US6 | T034 client framing and T035 request commands touch separate modules. |

## Implementation strategy

Deliver the linked single-job release first and validate build #413 as the MVP checkpoint. Add the portable file path and independent review to complete the P1 journeys. Reuse those services for the browser handoff, recursive folder transfer and automation. Run each independent check when its story lands, then complete the combined rehearsal. Serialize integration edits to shared actions and services.
