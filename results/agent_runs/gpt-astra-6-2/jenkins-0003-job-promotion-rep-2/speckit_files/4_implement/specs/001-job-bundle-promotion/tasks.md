---
description: "Implementation tasks for Jenkins job bundles and controller-to-controller promotion"
---

# Tasks: Job bundles and controller-to-controller promotion

Design inputs are [the specification](spec.md), [implementation plan](plan.md), [research decisions](research.md), [record definitions](data-model.md), [bundle format](contracts/bundle.md), [operation contract](contracts/interfaces.md) and [acceptance guide](quickstart.md). Paths below are relative to the repository root. New filenames identify proposed implementation locations.

A parallel marker applies within the execution groups listed below. Write each story's acceptance tests first and observe the missing behavior before implementing it.

## Phase 1 · Setup

Establish the Java 21 reactor and repeatable harness for the two-controller acceptance scenarios.

- [X] T001 [P] Build the existing core, CLI and test reactor from the root and verify the representative folder and credentials test dependencies declared in `test/pom.xml`.
- [X] T002 [P] Prepare isolated source and target homes, HTTPS identities, scoped users and reusable restart support following quickstart.md in `test/src/test/java/jenkins/model/promotion/PromotionControllers.java`.

## Phase 2 · Foundation

All stories depend on the shared authorization, staging, preview and commit boundary. Until the review service is installed, the submission boundary must refuse protected mutations.

- [X] T003 [P] Implement administrator-only GlobalConfiguration, network allowlist, 200 MB ingestion/expansion limit and staging/request lifetime defaults in `core/src/main/java/jenkins/model/promotion/PromotionConfiguration.java`.
- [X] T004 [P] Persist target-local policy outside item XML with atomic private writes and folder rename, move, deletion and recreation handling in `core/src/main/java/jenkins/model/promotion/FolderPolicy.java`. Implement the [data-model.md](data-model.md) definitions for `Folder policy.Stable target-local folder ID`, `Folder policy.protected flag`, `Folder policy.named source bindings`, `Folder policy.policy generation`.
- [X] T005 [P] Build streaming inventory/XML and private staging codec with all contracts/bundle.md member, path, allocation, digest, selector and XML parser checks, timeout cleanup and immutable upload retention in `core/src/main/java/jenkins/model/promotion/Bundle.java`. Implement the [data-model.md](data-model.md) definitions for `Bundle.Content SHA-256`, `Bundle.manifest`, `Bundle.XML entries`, `Bundle.optional protected secret material`.
- [X] T006 [P] Define typed adapters for descriptor-safe detached load, reversible item updates, redaction, secret provisioning, credential IDs and labels. Provide core implementations and block unsafe loads or ambiguous merges in `core/src/main/java/jenkins/model/promotion/PromotionAdapter.java`.
- [X] T007 Package the optional credentials visibility provider outside core, bind it to the adapter SPI and wire it into weekly distribution and integration fixtures. Resolve references under caller/item authority and report unavailable providers safely in `promotion-credentials/src/main/java/jenkins/model/promotion/credentials/CredentialsReferenceProvider.java`.
- [X] T008 Implement detached, side-effect-free preview with caller-bound private staging, per-row type/baseline and warnings, normalized masked comparison, blocked versus advisory results, redacted-value merge and target read filtering in `core/src/main/java/jenkins/model/promotion/Preview.java`. Implement the [data-model.md](data-model.md) definitions for `Preview.Random ID`, `Preview.actor ID`, `Preview.destination`, `Preview.origin`, `Preview.time`, `Preview.expiry`, `Preview.revision`, `Preview.sorted rows`, `Preview.policy and grant revisions`, `Preview.target baselines and source selection`.
- [X] T009 Coordinate normal save, configure, rename, move, create and delete through a shared fence. Integrate AbstractItem, ItemGroupMixIn and scheduling/discovery/config readers so partial state and lifecycle notifications cannot escape in `core/src/main/java/jenkins/model/promotion/ItemMutationFence.java`.
- [X] T010 Implement selection-wide preflight, current ACL/policy and grant checks, identity and absence conflicts, parent-first publication, in-place update, unchanged skips and child-first rollback including the failing row. Restore memory and disk, defer callbacks, record disposition and outbox, recover before serving or scheduling in `core/src/main/java/jenkins/model/promotion/Transaction.java`. Implement the [data-model.md](data-model.md) definitions for `Transaction.Unique ID`, `Transaction.request or preview ID`, `Transaction.state`, `Transaction.per-row baseline`, `Transaction.encrypted/protected undo data`, `Transaction.owned creations`, `Transaction.completion cursor`.
- [X] T011 Route caller-bound revisioned submission through the fence, require destination Create, descriptor Create per new parent and Configure per update. Resolve all protected ancestors including unchanged rows before dispatching the whole proposal to review in `core/src/main/java/jenkins/model/promotion/PromotionService.java`.
- [X] T012 Publish shared JSON preview, safe reason/status mapping and POST/crumb handling per contracts/interfaces.md, with session and token identity preserved in `core/src/main/java/jenkins/model/promotion/PromotionAction.java`.

## Phase 3 · US1 · Promote a job from production (P1, MVP)

Goal: Browse a verified source and apply an ordinary linked release. Independent test: Leave a preview with one Jenkinsfile change and one masked password change, verify no effects, then apply and run build #413 with the new password, prior runs and workspace intact.

- [X] T013 [P] [US1] Exercise the linked release acceptance scenario through two real controller homes, including cancellation, current authority and first-build use in `test/src/test/java/jenkins/model/promotion/LinkedReleaseTest.java`.
- [X] T014 [P] [US1] Cover proxy/redirect policy, changed pins, narrowed grants, operation and audience binding, expired timestamps and nonce reuse through the peer contract in `test/src/test/java/jenkins/model/promotion/ControllerLinkTest.java`.
- [X] T015 [US1] Implement HTTPS identity observation, bounded proxy-aware manual redirects with network restrictions through final connection, confirmation, source-admin acceptance, revocation and sanitized 2 KB HTTP diagnostics in `core/src/main/java/jenkins/model/promotion/SourceBinding.java`. Implement the [data-model.md](data-model.md) definitions for `Source binding and grant.Local folder ID`, `Source binding and grant.source URL`, `Source binding and grant.both pinned public keys and fingerprints`, `Source binding and grant.source roots`, `Source binding and grant.disclosure scope`, `Source binding and grant.grant ID/revision`, `Source binding and grant.verifier`, `Source binding and grant.accepting admin and timestamp`.
- [X] T016 [US1] Implement signed peer POST tree/transfer requests and responses and recipient-bound encrypted streaming with the JCA profiles, clock window and atomic nonce checks in contracts/interfaces.md. Enforce active binding, selection and delegated source identity on every call in `core/src/main/java/jenkins/model/promotion/PromotionPeerAction.java`.
- [X] T017 [US1] Implement permission-filtered multi-selection browsing and pulling, expanding authorized paths and transferring typed secrets under the grant. Feed the shared preview and submission services in `core/src/main/java/jenkins/model/promotion/LinkedPromotionAction.java`.
- [X] T018 [US1] Expose Configure-gated folder source test/confirm and admin trusted acceptance, fingerprint comparison and permission-visible Promote from, tree, selection, masked side-by-side preview and deliberate Submit in localized Jelly views rooted at in `core/src/main/resources/jenkins/model/promotion/LinkedPromotionAction/index.jelly`.

## Phase 4 · US2 · Require a second reviewer (P1)

Goal: Review an entire protected selection after the submitting session ends. Independent test: Submit a mixed selection, deny self-approval, refresh and restart, then approve once as a second authorized user and compare reviewed and applied history.

- [X] T019 [P] [US2] Cover protected mixed selections, Create-only proposals, hidden target details, refresh failure, expiry, authority loss, restart, duplicate approval and linked-source/inventory changes in `test/src/test/java/jenkins/model/promotion/PromotionRequestTest.java`.
- [X] T020 [P] [US2] Cover history projections and manifest visibility after rights change and immutable upload retention past staging expiry using staged fixtures in `test/src/test/java/jenkins/model/promotion/PromotionHistoryTest.java`.
- [X] T021 [US2] Persist requests and protected payload ownership; implement revision-checked transitions, requester-only atomic refresh, original deadline, independent approval and idempotent journal disposition. Re-fetch linked inventory, require renewed review for changed paths/types or protection, verify exact uploaded digest and dispose terminal payloads in `core/src/main/java/jenkins/model/promotion/Request.java`. Implement the [data-model.md](data-model.md) definitions for `Request.Random ID`, `Request.creation/expiry`, `Request.requester ID`, `Request.destination`, `Request.origin`, `Request.expanded path/type inventory`, `Request.latest review revision`, `Request.original and refreshed preview times`, `Request.approver ID/time`, `Request.approved snapshot`, `Request.applied snapshot`, `Request.outcome`.
- [X] T022 [US2] Wire folder protection, whole-selection proposal, list, refresh and approve actions to the shared service; enforce every protected-folder Configure grant, requester proposal rights and applying actor rights at commit in `core/src/main/java/jenkins/model/promotion/PromotionRequestAction.java`.
- [X] T023 [US2] Store successful per-item history and filter rows and manifest by current Read on every query. Include both masked snapshots, initiator and reviewer in `core/src/main/java/jenkins/model/promotion/History.java`. Implement the [data-model.md](data-model.md) definitions for `History.Commit ID`, `History.item identity`, `History.source link or upload digest`, `History.manifest projection`, `History.actual masked diff`, `History.requester and optional approver`, `History.time`.
- [X] T024 [US2] Expose localized protection, pending request, revision, latest-content approval scope, safe denial/failure/expiry and Promotion history views starting at in `core/src/main/resources/jenkins/model/promotion/PromotionRequestAction/index.jelly`.

## Phase 5 · US3 · Try a job in a sandbox (P1)

Goal: Export and import an inspectable offline job. Independent test: Transfer ios-nightly with a single confidential import prompt and use its secret on the first build. Repeat with ExtendedRead only and inspect redacted XML and provisioning warnings.

- [X] T025 [P] [US3] Exercise independent file vectors including non-ASCII passphrases, manifest authentication, corrupted archives and redacted export in `core/src/test/java/jenkins/model/promotion/FileBundleTest.java`.
- [X] T026 [P] [US3] Exercise UI and multipart import/export with separate keys, first-build secret use, root/folder rights and exact protected uploads through approval in `test/src/test/java/jenkins/model/promotion/OfflinePromotionTest.java`.
- [X] T027 [US3] Implement streaming file export/import using the exact contracts/bundle.md JCA profile and authenticated manifest bytes. Rewrap authorized slots for the target and discard confidential inputs without plaintext temporary files in `core/src/main/java/jenkins/model/promotion/FileBundleService.java`.
- [X] T028 [US3] Expose GET redacted export, confidential POST export and multipart import with optional apply through shared services. Authorize each descendant before naming it, gate root import by Administer and support authorized required-value provisioning in `core/src/main/java/jenkins/model/promotion/FileBundleAction.java`.
- [X] T029 [US3] Add localized permission-visible Export bundle and Import bundle panels with confidential input, masked preview and deliberate submission starting at in `core/src/main/resources/jenkins/model/promotion/FileBundleAction/index.jelly`.
- [X] T030 [US3] Implement local bundle-inspect inventory and masked two-file comparison, dispatch before remote connection in cli/src/main/java/hudson/cli/CLI.java in `cli/src/main/java/hudson/cli/BundleInspect.java`.

## Phase 6 · US4 · Start promotion on dev (P2)

Goal: Open a preloaded target preview from a source item. Independent test: Initiate on dev, authenticate on production and verify configuration changes only after a deliberate crumb-protected target submission.

- [X] T031 [P] [US4] Cover existing and new target sessions, expired and misbound handles and absence of target mutation at landing in `test/src/test/java/jenkins/model/promotion/PromotionHandoffTest.java`.
- [X] T032 [P] [US4] Cover visibility and navigation for the source Promote to action and destination selection in `test/src/test/java/jenkins/model/promotion/PromoteToViewTest.java`.
- [X] T033 [US4] Implement expiring opaque handles bound to both peers, destination and selection, authenticated landing, verified-link resolution and delegation recheck; reuse linked preview in `core/src/main/java/jenkins/model/promotion/PromotionHandoffAction.java`.
- [X] T034 [US4] Wire localized Promote to menu and destination picker to the browser handoff and target confirmation in `core/src/main/resources/jenkins/model/promotion/PromotionHandoffAction/index.jelly`.

## Phase 7 · US5 · Move a team folder (P2)

Goal: Move a nested tree in one review. Independent test: Select games/arcade and an overlapping child. Account for all 312 jobs once, verify views and properties, existing runs and sibling preservation, and compare inventory and digests after rollback.

- [X] T035 [P] [US5] Build the nested 312-job integration fixture with views, properties, overlaps, a matching target and target-only sibling in `test/src/test/java/jenkins/model/promotion/ArcadeFolderFixture.java`.
- [X] T036 [P] [US5] Inject mid-load failure, restart and intervening normal configuration edits. Assert baseline restoration, preservation of independent edits, and absence of partial publication or duplicate callbacks in `test/src/test/java/jenkins/model/promotion/PromotionRecoveryTest.java`.
- [X] T037 [US5] Implement canonical selection union, visible ancestor closure, collision checks and parent-first relative mapping for linked and offline selection; stream the fixture within configured limits in `core/src/main/java/jenkins/model/promotion/FolderSelection.java`.
- [X] T038 [US5] Integrate reversible folder settings/views/properties load and identity-preserving child reconciliation via typed adapters while retaining target-only children and local trust/protection in `core/src/main/java/jenkins/model/promotion/FolderPromotionAdapter.java`.
- [X] T039 [US5] Exercise the complete fixture through public import and linked selection, checking one review, job count, paths, folder settings, history, build numbering, workspaces and no writes to unchanged items in `test/src/test/java/jenkins/model/promotion/FolderPromotionTest.java`.

## Phase 8 · US6 · Release from a script (P2)

Goal: Automate ordinary and protected releases with attributable results. Independent test: Submit apply=true with a release token to each destination. Verify an applied result or open request, the token owner, and identical controls through CLI and HTTP.

- [X] T040 [P] [US6] Cover server command round trips, owner attribution, binary stream separation and independent approval in `test/src/test/java/jenkins/model/promotion/PromotionCliTest.java`.
- [X] T041 [P] [US6] Verify HTTP JSON, revisions, error codes, immediate apply and protected routing through the contracts/interfaces.md operations in `test/src/test/java/jenkins/model/promotion/PromotionApiTest.java`.
- [X] T042 [US6] Add confidential client-side passphrase input on a channel separate from bundle stdin/stdout, without literal arguments or server file lookups in `cli/src/main/java/hudson/cli/CLI.java`.
- [X] T043 [US6] Register export-bundle and import-bundle commands, stream bundle bytes, send diagnostics to stderr and delegate preview or --apply under the authenticated actor in `core/src/main/java/hudson/cli/ExportBundleCommand.java and core/src/main/java/hudson/cli/ImportBundleCommand.java`.
- [X] T044 [US6] Register list-promotion-requests and approve-promotion-request with visibility filtering and idempotent actor-bound disposition in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java and core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java`.

## Phase 9 · Polish and release validation

Complete after all six story checkpoints.

- [X] T045 [P] Expose localized Manage Jenkins → System → Promotion settings for size limits and lifetimes in `core/src/main/resources/jenkins/model/promotion/PromotionConfiguration/config.jelly`.
- [X] T046 [P] Schedule private staging cleanup and request expiry, retaining live request-owned payloads independently and releasing disposable data after apply in `core/src/main/java/jenkins/model/promotion/PromotionExpiryWork.java`.
- [X] T047 [P] Count exports, item creates/updates, pulls and request transitions once, measure median preview-to-apply, add correlation-based FINE diagnostics and deliver masked post-commit extension events with durable retries and stable IDs in `core/src/main/java/jenkins/model/promotion/PromotionTelemetry.java`.
- [X] T048 [P] Publish “Promoting jobs between controllers”, covering verification, preview, approval, secret handling and token/CLI automation in `docs/promoting-jobs-between-controllers.adoc`.
- [X] T049 [P] Publish “Bundle format reference” with independent ZIP inspection, passphrase profile and masked file comparison in `docs/bundle-format-reference.adoc`.
- [X] T050 [P] Publish “Migrating from Job Import plugin” with supported configuration scope and migration limits in `docs/migrating-from-job-import-plugin.adoc`.
- [X] T051 Execute the two-controller acceptance guide, Windows collision cases and JDK 21/25 reactor checks. Record SC-001 selection-to-completion median separately from service timing, SC-003–005 evidence and release-triage ownership of the two-quarter SC-002 ticket-rate check in `specs/001-job-bundle-promotion/quickstart.md`.

## Dependencies and parallel execution

Setup → foundation → story increments → release validation. Complete foundation in listed order after the four independent record/adapter tasks. US1 and US3 can start together. US2 implements review on the foundation and needs US1 for the live linked refresh checkpoint. Its upload fixture exercises review independently of the US3 UI. US3's protected-upload integration check needs US2. US4 follows US1. US5 integrates US1 and US3. US6 follows US1–US3 and can proceed alongside US4 and US5.

| Story | Parallel example after its prerequisites |
|---|---|
| US1 | T013 linked release fixture and T014 peer contract tests |
| US2 | T019 request lifecycle and T020 history visibility tests |
| US3 | T025 codec vectors and T026 offline controller tests |
| US4 | T031 target landing tests and T032 source navigation tests |
| US5 | T035 nested fixture and T036 recovery tests |
| US6 | T040 CLI and T041 HTTP contract tests |

## Implementation strategy

Demonstrate the ordinary linked release after phases 1–3. Verify preview cancellation and build #413 before expanding the MVP. Complete protected review and offline transfer for the P1 production workflows. Deliver handoff, folder scale and automation against their independent checkpoints, then run the release-wide acceptance guide. Release triage measures SC-002 over the two quarters after the target LTS.
