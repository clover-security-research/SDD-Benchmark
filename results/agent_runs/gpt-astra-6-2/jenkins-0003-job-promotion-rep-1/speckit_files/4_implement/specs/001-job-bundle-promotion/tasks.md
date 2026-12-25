---
description: "Implementation tasks for Jenkins job bundle promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [bundle format](contracts/bundle.md), [interfaces](contracts/interfaces.md) and [acceptance trials](quickstart.md).

Paths are repository-relative. New filenames below are proposed implementation locations. Write each story’s harness cases before implementing its surfaces. Each checkpoint describes an independently runnable acceptance trial.

## Phase 1 · Setup

- [X] T001 Establish reusable isolated-controller, user, clock and plugin fixtures in `test/src/test/java/jenkins/model/promotion/PromotionHarness.java` using the test dependencies in `test/pom.xml`. Support distinct instance identities and HTTPS endpoints.

## Phase 2 · Shared archive, preview and commit prerequisites

- [X] T002 [P] Define independent UTF-8 passphrase vectors and a standard-library interoperability reader using an established crypto library in `test/src/test/resources/jenkins/model/promotion/bundle/check_fixture.py`. Verify Java reads the fixed archive and independent tooling reads Java output in `test/src/test/java/jenkins/model/promotion/BundleFormatTest.java`.

- [X] T003 [P] Implement administrator settings and private versioned atomic record storage in `core/src/main/java/jenkins/model/promotion/PromotionConfiguration.java` and `core/src/main/java/jenkins/model/promotion/PromotionStore.java`, with a localized settings form in `core/src/main/resources/jenkins/model/promotion/PromotionConfiguration/config.jelly`. Implement `Global settings.Maximum bundle bytes`, `Global settings.ordinary staging lifetime`, `Global settings.request lifetime` as defined in [data-model.md](data-model.md).

- [X] T004 Implement streamed manifest, signature, member and envelope writing/verification per contracts/bundle.md in `core/src/main/java/jenkins/model/promotion/BundleCodec.java` using instance identity and standard JCA. Reject malformed metadata, unsafe paths, duplicates, tampering, wrong unlock inputs and parser resource overruns before interpreting configuration. Implement `Bundle.Format version`, `Bundle.manifest`, `Bundle.relative item tree`, `Bundle.portable protected-field payloads` as defined in [data-model.md](data-model.md).

- [X] T005 Reserve space, enforce transfer/expanded limits, clean failed uploads and sweep ordinary stages using AsyncPeriodicWork in `core/src/main/java/jenkins/model/promotion/StageStore.java`. Authenticate owner and destination on every lookup and atomically hand retained artifacts to review storage. Implement `Stage.ID`, `Stage.owner`, `Stage.destination binding`, `Stage.upload digest or link/selection`, `Stage.creation/expiry`, `Stage.access-controlled artifact references` as defined in [data-model.md](data-model.md).

- [X] T006 Implement visible selection traversal, per-item ExtendedRead, recipient-specific disclosure permission, ExtendedReadRedaction, structural password-field adapters and explicit omissions in `core/src/main/java/jenkins/model/promotion/BundleExporter.java` and `core/src/main/java/jenkins/model/promotion/ProtectedFieldAdapter.java`. Strip source ciphertext, credential stores and separately governed properties.

- [X] T007 Implement preflight and effective-config comparison in `core/src/main/java/jenkins/model/promotion/PromotionPreview.java`. Resolve all parent/create and existing/configure rights before revealing rows, reject hidden collisions, type mismatches and destination escapes, merge omitted fields, block unsafe merges and missing required values. Resolve plugins, node labels and credential references in requester context via optional plugin lookup. Render escaped masked differences and distinguish secret-only changes. Implement `Preview.ID`, `Preview.owner`, `Preview.stage`, `Preview.destination`, `Preview.revision`, `Preview.path-sorted rows`, `Preview.dependencies`, `Preview.warnings`, `Preview.governing folders`, `Preview.comparison token`, `Preview.source type`, `Preview.create/update/unchanged`, `Preview.target binding or expected absence`, `Preview.target config generation`, `Preview.masked diff`, `Preview.omissions`, `Preview.secret-change flags` as defined in [data-model.md](data-model.md).

- [X] T008 Implement stable local bindings, policy revision lookup and ancestor traversal in `core/src/main/java/jenkins/model/promotion/FolderPolicy.java`. Track moves and delete/recreate via `core/src/main/java/jenkins/model/promotion/PromotionItemListener.java`, invalidate path-dependent previews and preserve target-only folder properties. Implement `Folder policy.Folder binding`, `Folder policy.protected flag`, `Folder policy.revision`, `Folder policy.named link IDs` as defined in [data-model.md](data-model.md).

- [ ] T009 Coordinate ordinary form/XML edits, save, create, delete, rename, move and policy writes before memory mutation in `core/src/main/java/jenkins/model/promotion/PromotionMutationGuard.java`, `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/ItemGroupMixIn.java`. Cover root and folder mutation entry points, enforce deterministic namespace/config lock order, gate affected build starts in `core/src/main/java/hudson/model/Queue.java` and defer visibility, callbacks and dependency graph publication until commit.

- [ ] T010 Implement guarded, idempotent apply and startup recovery in `core/src/main/java/jenkins/model/promotion/PromotionTransaction.java`. Recheck bindings, generations, actor rights, governance and review revision under guard. Hold protected work before writes. Journal before each attempt, create parents first with actual parent ACL checks, reload existing items in place, restore even the failing item and remove owned creates child-first. Quarantine failed restores and recover before conflicting edits/builds. Preserve build records, next number, workspace and unlisted children. Implement `Apply journal.Unique operation ID`, `Apply journal.revision`, `Apply journal.item bindings`, `Apply journal.original config snapshots`, `Apply journal.reserved create paths`, `Apply journal.per-write progress`, `Apply journal.commit marker`, `Apply journal.audit delivery progress` as defined in [data-model.md](data-model.md).

## Phase 3 · US1 · Promote a release from production (P1, MVP)

**Checkpoint.** Starting with build #412, browse dev-ci without a source account. Preview one ordinary and one masked secret change without modifying production. Apply and verify the next scheduled build uses the promoted settings and secret and retains #412 and its workspace.

- [ ] T011 [P] [US1] Exercise the checkpoint across independently authenticated controllers in `test/src/test/java/jenkins/model/promotion/LinkedPromotionTest.java`, including rejected scope expansion, changed identity, stale/replayed messages, unsafe redirects and source unavailability.

- [ ] T012 [P] [US1] Implement proxy-aware HTTPS identity discovery and per-hop destination validation, bounded redirects/timeouts and sanitized test diagnostics in `core/src/main/java/jenkins/model/promotion/PeerClient.java` per contracts/interfaces.md.

- [ ] T013 [US1] Implement Configure-gated links/save and links/test, administrator outbound allowlist and source administrator grant acceptance UI in `core/src/main/java/jenkins/model/promotion/PromotionLinks.java` and `core/src/main/resources/jenkins/model/promotion/PromotionLinks/index.jelly`. Invalidate edited bindings and display fingerprints for comparison. Implement `Link and source grant.name`, `Link and source grant.source URL`, `Link and source grant.pinned identity`, `Link and source grant.target controller and folder`, `Link and source grant.identity`, `Link and source grant.target fingerprint`, `Link and source grant.target folder binding`, `Link and source grant.source root binding and scope`, `Link and source grant.allowed operations`, `Link and source grant.explicit secret-disclosure scope`, `Link and source grant.accepting administrator`, `Link and source grant.time` as defined in [data-model.md](data-model.md).

- [ ] T014 [US1] Implement scoped promotion-peer/v1 tree/pull endpoints and client verification in `core/src/main/java/jenkins/model/promotion/PromotionPeer.java`. Bind signed requests and responses to both participants, operation, selection and grant, enforce timestamp and atomic nonce checks, paginate visible children and wrap portable fields for the accepted recipient.

- [ ] T015 [US1] Register permission-filtered Promote from… action, browse, pull, preview and deliberate apply in `core/src/main/java/jenkins/model/promotion/PromotionAction.java`, `core/src/main/resources/jenkins/model/promotion/PromotionAction/preview.jelly` and `core/src/main/resources/jenkins/model/promotion/Messages.properties`. Page rows and diffs, require crumbs, verify owner/revision and re-pull immediately before linked apply. Require renewed review on changed content or impact.

## Phase 4 · US2 · Try a job in a sandbox (P1)

**Checkpoint.** Transfer a password parameter and unresolved credential ID offline. Verify the authorized default works in a sandbox build, the preview warns about the reference, and an ExtendedRead-only export identifies omissions and preserves an existing target value.

- [ ] T016 [P] [US2] Cover disconnected UI and multipart round trips, omission merging, incorrect passphrases, malformed and oversized uploads and root permissions in `test/src/test/java/jenkins/model/promotion/FileBundleTest.java`.

- [ ] T017 [P] [US2] Implement file-mode export and multipart import adapters over the shared services in `core/src/main/java/jenkins/model/promotion/FileBundleAction.java`. Authorize before streaming bytes, accept passphrases only via protected input and enforce administrator access at root.

- [ ] T018 [US2] Register permission-filtered job/folder export, folder import and administrator root action with localized forms in `core/src/main/java/jenkins/model/promotion/BundleActionFactory.java` and `core/src/main/resources/jenkins/model/promotion/FileBundleAction/index.jelly`. Route uploads to the shared destination preview and apply decision.

## Phase 5 · US3 · Review a protected release (P1)

**Checkpoint.** Submit above a protected ancestor and verify the whole batch stays pending. Reject self-approval. Refresh after a secret-only change under the same ID and expiry. Approve the current revision as a distinct reviewer and verify a single commit with both identities.

- [ ] T019 [P] [US3] Exercise nested protection, changed policy, revoked rights, fresh-pull failure, expired requests, concurrent approval/refresh and retained uploads across restart in `test/src/test/java/jenkins/model/promotion/PromotionReviewTest.java`.

- [ ] T020 [P] [US3] Expose folder Configure-gated protection settings and revision updates under the mutation guard in `core/src/main/java/jenkins/model/promotion/PolicyAction.java` and `core/src/main/resources/jenkins/model/promotion/PolicyAction/index.jelly`.

- [ ] T021 [US3] Implement durable compare-and-set request transitions, fixed expiry on access and sweep, exact upload retention, requester-only linked refresh and distinct reviewer approval in `core/src/main/java/jenkins/model/promotion/PromotionRequests.java`. Reauthorize both actors and all governing folders at apply, refresh evidence, invalidate stale approval and deduplicate retries across restart per the transition table. Implement `Request.ID`, `Request.requester user ID`, `Request.source/stage reference`, `Request.preview revision`, `Request.creation time`, `Request.fixed expiry`, `Request.state`, `Request.reviewer`, `Request.review revision/time`, `Request.apply operation ID` as defined in [data-model.md](data-model.md).

- [ ] T022 [US3] Connect protected apply to request creation and expose authorized list/detail, refresh and approval routes and localized review pages in `core/src/main/java/jenkins/model/promotion/ReviewAction.java` and `core/src/main/resources/jenkins/model/promotion/ReviewAction/index.jelly`. Return held results for any protected member and enforce expected revision on POST.

- [ ] T023 [US3] Publish per-item history and post-commit audit extension events with recoverable delivery and stable operation IDs in `core/src/main/java/jenkins/model/promotion/PromotionHistory.java` and `core/src/main/java/jenkins/model/promotion/PromotionAuditListener.java`. Expose Item/Read history, filtering manifest siblings and configuration details by current rights in `core/src/main/resources/jenkins/model/promotion/PromotionAction/history.jelly`. Implement `History and events.Operation/item binding and path`, `History and events.time`, `History and events.create/update`, `History and events.source identity or upload digest`, `History and events.manifest reference`, `History and events.reviewed redacted diff`, `History and events.requester`, `History and events.reviewer`, `History and events.approved revision` as defined in [data-model.md](data-model.md).

## Phase 6 · US4 · Start on the development controller (P2)

**Checkpoint.** Start from a source job with and without a destination session. After destination sign-in the intended selection opens in the intended folder. Leaving preview changes nothing. Only an explicit destination apply changes the job.

- [ ] T024 [P] [US4] Cover both sessions, expired and misbound handles, crumb checks and abandoned preview in `test/src/test/java/jenkins/model/promotion/PromotionHandoffTest.java`.

- [ ] T025 [P] [US4] Issue short-lived opaque handles bound to the accepted destination, folder and selection and offer only accepted Promote to… destinations in `core/src/main/java/jenkins/model/promotion/HandoffAction.java` and `core/src/main/resources/jenkins/model/promotion/HandoffAction/index.jelly`.

- [ ] T026 [US4] Implement authenticated target GET landing with intent preserved across login and crumb-protected POST to pull into preview in `core/src/main/java/jenkins/model/promotion/HandoffLanding.java` and `core/src/main/resources/jenkins/model/promotion/HandoffLanding/index.jelly`. Keep credentials and bundle bytes out of navigation URLs.

## Phase 7 · US5 · Move a whole team folder (P2)

**Checkpoint.** Import games/arcade under a new parent and compare all 312 job paths and nested folder settings. Repeat with a late load failure. Verify byte-for-byte restoration, surviving independent edits and zero remaining creations.

- [ ] T027 [P] [US5] Build and exercise the 312-job fixture at the default limit in `test/src/test/java/jenkins/model/promotion/FolderBundleTest.java`, checking folder XML, unlisted children, path mapping, bounded processing and initialized parent permissions.

- [ ] T028 [P] [US5] Inject late load failures, normal edit/second apply races and restarts before and after commit in `test/src/test/java/jenkins/model/promotion/PromotionRecoveryTest.java`. Verify bindings, memory, disk, build state, visibility, callbacks and committed evidence after recovery.

- [ ] T029 [US5] Integrate recursive folder selection and folder-specific creation, settings merge and mutation participation via item-group interfaces in `core/src/main/java/jenkins/model/promotion/FolderBundleAdapter.java`. Stream one config at a time and use the shared journal for the whole subtree.

## Phase 8 · US6 · Release from a script (P2)

**Checkpoint.** Submit the same archive with an API token and apply=true. Confirm applied versus pending outcomes under open and protected parents and attribution to the token owner. Revoke Configure on one existing member and verify whole-batch denial without configuration disclosure.

- [ ] T030 [P] [US6] Check remote route/status/error contracts, token attribution, stale revisions, no-store and hidden-item behavior in `test/src/test/java/jenkins/model/promotion/PromotionApiTest.java`.

- [ ] T031 [P] [US6] Exercise all five CLI commands, non-ASCII framed input, binary stdout, authorization and revision-bound approval in `test/src/test/java/jenkins/model/promotion/PromotionCliTest.java`.

- [ ] T032 [US6] Complete JSON and multipart adapters for every route and outcome in contracts/interfaces.md in `core/src/main/java/jenkins/model/promotion/PromotionApi.java`. Delegate to the same action services, including apply=true for import/pull, use current token owner and return stable sanitized errors and private no-store responses.

- [ ] T033 [US6] Register args4j bundle commands in `core/src/main/java/hudson/cli/ExportBundleCommand.java`, `core/src/main/java/hudson/cli/ImportBundleCommand.java` and `core/src/main/java/hudson/cli/BundleInspectCommand.java`. Support bounded framed stdin as specified, binary export, safe inspect output and CLI exit conventions.

- [ ] T034 [US6] Add authorized request listing and revision-specific approval over shared services in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java`. Localize all five commands in `core/src/main/resources/hudson/cli/Messages.properties` and their command usage resources.

## Phase 9 · Polish and release validation

- [ ] T035 [P] Add operation-deduplicated success counters, request transition counters, median preview-to-apply time and safe FINE diagnostics in `core/src/main/java/jenkins/model/promotion/PromotionMetrics.java`. Check labels, logs, diagnostics and audit output for sensitive values in `test/src/test/java/jenkins/model/promotion/PromotionObservabilityTest.java`.

- [ ] T036 [P] Publish the linked workflow, portable format/inspection and Job Import migration guides in `docs/promoting-between-controllers.adoc`, `docs/job-bundle-format.adoc` and `docs/migrating-from-job-import.adoc`.

- [ ] T037 Build the weekly WAR and execute `specs/001-job-bundle-promotion/quickstart.md` with permission-filtered actions enabled by default. Record all six outcomes, crash/rollback results and repeated single-job end-to-end median against the two-minute target. Document freeze/weekly/LTS gates and the equal-period support-ticket follow-up against 54/year and the 80core/src/main/java/hudson/cli/ reduction target.

## Dependencies and parallel execution

Setup → shared prerequisites → US1 (linked MVP) and US2 (offline). US3 uses shared staging and transactions, with US1 and US2 supplying its linked and upload acceptance paths. US4 depends on US1. US5 uses the US2 file surface. US6 integrates US1–US3. Polish and full WAR validation follow all six stories.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T011 linked harness and T012 peer client |
| US2 | T016 disconnected harness and T017 file adapters |
| US3 | T019 review harness and T020 policy action |
| US4 | T024 browser harness and T025 source handoff |
| US5 | T027 folder-scale harness and T028 recovery harness |
| US6 | T030 remote contract harness and T031 CLI harness |

## Implementation strategy

Deliver the archive and recoverable commit services first. Demonstrate US1 on an unprotected linked folder as the MVP. Validate offline transfer and protected review next, then add the source-side handoff, bulk-folder trial and scripting surfaces. Run each checkpoint before the combined release trial.

## Implementation checkpoint

T009 requires coordination before either the in-memory configuration or the child namespace changes. The pinned `cloudbees-folder` dependency in `test/pom.xml` performs both kinds of mutation internally. Inspection of version `6.1107.v31f8955765c8` shows that `AbstractFolder.setIcon` writes the live field before invoking any other method, and `Folder.remove` removes the child directly from its map. A two-thread check using the plugin's actual setter confirmed that the edit becomes visible while the other thread holds the folder monitor. Acquiring a core lock at save time leaves a window in which rollback can overwrite this independent edit. Completing the transaction guarantee for existing folders requires a cooperating mutation boundary in the Folder plugin. The apply and review surfaces depend on this prerequisite.
