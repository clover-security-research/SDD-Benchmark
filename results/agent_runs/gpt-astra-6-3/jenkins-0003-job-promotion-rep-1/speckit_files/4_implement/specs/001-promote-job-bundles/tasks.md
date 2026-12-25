# Tasks: Job Bundles & Controller-to-Controller Promotion

Use plan.md, spec.md, contracts/bundle.md and contracts/promotion.md. Paths start at repository root. Field citations use the literal record and field descriptions in data-model.md. [P] marks independent work within the indicated groups.

## Phase 1 — Setup

- [X] T001 Verify Java 21 reactor setup against pom.xml and Folder, Credentials, identity and job fixtures in test/pom.xml following quickstart.md. Keep plugins test-only.
- [X] T002 Build isolated Jenkins homes, synthetic secrets, role fixtures, controllable clock and restart helpers in test/src/test/java/jenkins/promotion/PromotionFixture.java.

## Phase 2 — Foundational prerequisites

Complete before any story. Exercise the shared engine locally before connecting controllers.

- [X] T003 [P] Cover independent v1 fixtures, canonical JSON, invalid slots, XML, aliases including Windows, archive limits and manifest mismatches in core/src/test/java/jenkins/promotion/BundleCodecTest.java.
- [X] T004 [P] Exercise concurrent edits, revoked permissions, last-write failure and restart on either side of commit in test/src/test/java/jenkins/promotion/PromotionRecoveryTest.java. Compare disk, live objects, registrations and callbacks.
- [X] T005 Implement private versioned atomic records, stable identities, UTC clock and revision checks in core/src/main/java/jenkins/promotion/PromotionStore.java and admin-only GlobalConfiguration in core/src/main/java/jenkins/promotion/PromotionSettings.java with core/src/main/resources/jenkins/promotion/PromotionSettings/config.jelly per data-model.md Settings.Positive byte limit, Settings.staging TTL and Settings.review lifetime.
- [X] T006 [P] Implement bounded streaming ZIP, inert XML parsing, manifest verification and collision-free root mapping per contracts/bundle.md in core/src/main/java/jenkins/promotion/BundleCodec.java following data-model.md Bundle.SHA-256 of original bytes, Bundle.manifest and entries and Bundle.one or more nonoverlapping roots.
- [X] T007 [P] Implement structural Secret slots, authenticated envelope and canonicalization per contracts/bundle.md in core/src/main/java/jenkins/promotion/SecretEnvelope.java. Add optional plugin filters in core/src/main/java/jenkins/promotion/ConfigurationAdapter.java to exclude stores and local policy, retain IDs and reject ambiguous representations.
- [X] T008 Integrate codec and envelope in core/src/main/java/jenkins/promotion/BundleService.java for parent-first eligible traversal, streamed configuration transfer, complete validation and local Secret re-encryption. Reject unsafe types before writes.
- [X] T009 Implement order-sensitive normalized comparison, transient slot equality, ExtendedReadRedaction, optional contextual credential checks, plugin and label warnings in core/src/main/java/jenkins/promotion/PromotionDiff.java per data-model.md Preview.relative path, Preview.type, Preview.destination version or absence, Preview.action, Preview.masked diff, Preview.changed secret count and Preview.warnings.
- [X] T010 Persist private destination hashes and paged results in core/src/main/java/jenkins/promotion/PreviewStore.java following data-model.md Preview.ID, Preview.actor, Preview.destination, Preview.link and selection or upload digest, Preview.staging reference, Preview.created/expiry times, Preview.revision, Preview.stale reason and Preview.policy versions. Clean staging on completion or timeout via core/src/main/java/jenkins/promotion/PromotionCleanup.java.
- [X] T011 Implement submission, root, staged parent, descriptor and update checks in core/src/main/java/jenkins/promotion/PromotionAccess.java. Coordinate ordinary save, move, rename, delete and create with stable path locks and affected queue dispatch in core/src/main/java/jenkins/promotion/PromotionLock.java, core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Items.java, core/src/main/java/hudson/model/ItemGroupMixIn.java and core/src/main/java/hudson/model/Queue.java.
- [X] T012 Factor reversible in-place updates and parent-first creation in core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Items.java and core/src/main/java/hudson/model/ItemGroupMixIn.java. Preserve local stores, policy, builds, numbering and workspaces. Defer listeners, triggers and scheduling until commit.
- [X] T013 Flush snapshots and write intents, restore touched objects and registrations, remove creates child first and recover before dispatch in core/src/main/java/jenkins/promotion/PromotionJournal.java per data-model.md Journal.Operation ID, Journal.affected paths, Journal.original XML and local metadata, Journal.planned creates, Journal.progress, Journal.commit marker and Journal.pending history/events. Retry failed recovery with affected items blocked and safe admin diagnostics.
- [X] T014 Wire preview and single-use actor/destination/revision confirmation in core/src/main/java/jenkins/promotion/PromotionService.java. Serialize commits, recheck drift, protection and ACLs under lock and actual parents at creation, skip unchanged items and finalize committed records idempotently. Block protected writes pending US3.
- [X] T015 Register enabled root and transient item actions in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/java/jenkins/promotion/PromotionActionFactory.java with server-side visibility checks, CSRF, safe contract responses and POST confirm. Build localized paged side-by-side rows, totals, warnings and explicit confirmation in core/src/main/resources/jenkins/promotion/PromotionAction/preview.jelly and core/src/main/resources/jenkins/promotion/Messages.properties.

## Phase 3 — US1 Promote a release from production (P1, MVP)

Goal and independent test — A target-only lead sees a script change and one masked change before confirmation. Build 412 and workspace survive, and 413 uses the transferred secret.

- [X] T016 [P] [US1] Test identity redirects, unsafe origins, invalid pages, unaccepted and rotated keys, skew, body binding, response verification and replay across restart in core/src/test/java/jenkins/promotion/ControllerChannelTest.java.
- [X] T017 [P] [US1] Exercise link setup through confirmed settlement-batch release on two isolated controllers in test/src/test/java/jenkins/promotion/LinkedPromotionTest.java including denial before acceptance and the build checks above.
- [X] T018 [US1] Implement proxy-aware HTTPS identity lookup, origin and connection-time address checks, redirect limits, absent-provider behavior and bounded sanitized diagnostics in core/src/main/java/jenkins/promotion/ControllerIdentity.java per contracts/promotion.md.
- [X] T019 [US1] Implement Configure-only links/test and links/save, local mapping and move/delete invalidation in core/src/main/java/jenkins/promotion/FolderPolicy.java and core/src/main/resources/jenkins/promotion/FolderPolicy/config.jelly per data-model.md Folder policy.Local folder ID, Folder policy.revision and Folder policy.unique named links with canonical source URL, pinned key and verification time.
- [X] T020 [US1] Implement admin ManagementLink, trust/accept and trust/revoke with verified fingerprints, grant scope explanation and rotation handling in core/src/main/java/jenkins/promotion/TrustedControllers.java and core/src/main/resources/jenkins/promotion/TrustedControllers/index.jelly per data-model.md Trusted target.Public key, Trusted target.fingerprint, Trusted target.verified target URL, Trusted target.accepting admin and time and Trusted target.revocation time.
- [X] T021 [US1] Implement signed controller/browse and controller/pull POSTs, exact verified crumb exceptions, durable nonce cache, signed responses and recipient wrapping per both contracts in core/src/main/java/jenkins/promotion/ControllerChannel.java. Limit privileged reads to accepted calls without creating sessions.
- [X] T022 [US1] Add creator-authorized browse and pull to core/src/main/java/jenkins/promotion/PromotionAction.java and Promote from… selection in core/src/main/resources/jenkins/promotion/PromotionAction/browse.jelly. Verify replies before shared preview and confirmation.

## Phase 4 — US2 Move a job or team folder offline (P1)

Goal and independent test — Transfer arcade between unlinked homes with one passphrase, preserving 312 eligible jobs, usable secrets, folder views, properties, existing histories and target-only jobs. Last-job failure restores everything.

- [X] T023 [P] [US2] Exercise file round trips, hidden branches, denied secret export, incorrect passphrase and damaged archives in test/src/test/java/jenkins/promotion/OfflineBundleTest.java.
- [X] T024 [P] [US2] Run the mixed Folder scenario above with plugin-backed jobs, credential, version and node warnings, rollback and restart in test/src/test/java/jenkins/promotion/FolderMigrationTest.java.
- [X] T025 [US2] Implement streamed POST export and Export bundle form in core/src/main/java/jenkins/promotion/FileTransfer.java and core/src/main/resources/jenkins/promotion/PromotionAction/export.jelly with per-item visibility, secret-specific Configure checks and file key wrapping per contracts/bundle.md.
- [X] T026 [US2] Add multipart POST import and eligible folder/root Import bundle actions in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/import.jelly. Unwrap once, validate before preview and route confirmation through the shared service.

## Phase 5 — US3 Require independent release review (P1)

Goal and independent test — Submit a mixed protected batch with Create alone. Self-approval leaves it open. Independent approval applies latest same-list values once. Membership drift or expiry prevents writes.

- [X] T027 [P] [US3] Test revision races, repeated refresh, stale source, fixed deadline, terminal retries and restart during claims in core/src/test/java/jenkins/promotion/PromotionRequestTest.java.
- [X] T028 [P] [US3] Exercise nested policies, identity separation, rights withdrawal, changed membership, dual diffs and offline upload approval after staging expiry in test/src/test/java/jenkins/promotion/ProtectedPromotionTest.java.
- [X] T029 [US3] Implement Configure-only protection POST and folder control in core/src/main/java/jenkins/promotion/FolderPolicy.java and core/src/main/resources/jenkins/promotion/FolderPolicy/config.jelly per data-model.md Folder policy.protection flag. Resolve all protected ancestors and affected folders for the entire batch.
- [X] T030 [US3] Route protected confirmations in core/src/main/java/jenkins/promotion/PromotionService.java to core/src/main/java/jenkins/promotion/PromotionRequest.java with separate immutable upload storage and ConfidentialKey wrapping per data-model.md Request.ID, Request.revision, Request.requester, Request.submitted time, Request.fixed deadline, Request.state and transition log, Request.preview revisions and Request.retained upload or linked selection.
- [X] T031 [US3] Implement requester-only linked refresh, stale marking, upload resubmission on drift, inline and periodic expiry and resolution cleanup in core/src/main/java/jenkins/promotion/ReviewService.java and core/src/main/java/jenkins/promotion/PromotionCleanup.java.
- [X] T032 [US3] Implement independent approval, fresh pull, exact membership checks, locked deadline and participant authorization, exclusive claim and journal reconciliation in core/src/main/java/jenkins/promotion/ReviewService.java per data-model.md Request.approver, Request.reviewed revision, Request.applied snapshot, Request.operation ID and Request.safe failure reason.
- [X] T033 [US3] Expose scoped filtered GET requests and revision-bound refresh/approve POSTs in core/src/main/java/jenkins/promotion/PromotionAction.java and core/src/main/resources/jenkins/promotion/PromotionAction/requests.jelly with stale guidance and explicit acknowledgement of later value and secret changes.

## Phase 6 — US4 Start on the source (P2)

Goal and independent test — Start interlock-tests on dev with and without a production session. Require login and destination rights before preview and leave production untouched.

- [X] T034 [P] [US4] Cover both sessions, denied users, tampered selection and ignored apply flags with HtmlUnit in test/src/test/java/jenkins/promotion/PromotionHandoffTest.java.
- [X] T035 [P] [US4] Build the localized target chooser and login continuation view in core/src/main/resources/jenkins/promotion/PromotionAction/handoff.jelly using only registered identifiers and selection.
- [X] T036 [US4] Bind Promote to… to accepted target URLs in core/src/main/java/jenkins/promotion/PromotionActionFactory.java. Implement read-only GET handoff in core/src/main/java/jenkins/promotion/PromotionAction.java with target-local link resolution and authorized CSRF-protected preview POST. Carry no credentials or configuration.

## Phase 7 — US5 Automate and audit releases (P2)

Goal and independent test — A named token submits one archive twice. Verify ordinary counts, protected open ID and masked item-scoped attribution after approval.

- [X] T037 [P] [US5] Verify all scripted routes, status codes, default preview, token-only apply and five CLI commands with CLICommandInvoker and remote client streams in test/src/test/java/jenkins/promotion/PromotionAutomationTest.java.
- [X] T038 [P] [US5] Verify reader isolation, masked history, commit-only events, listener failure, restart deduplication and metrics in test/src/test/java/jenkins/promotion/PromotionAuditTest.java.
- [X] T039 [US5] Stage item projections with the journal and expose Item/Read Promotion history in core/src/main/java/jenkins/promotion/PromotionHistory.java and core/src/main/resources/jenkins/promotion/PromotionHistory/index.jelly per data-model.md History.Operation ID and item ID, History.importer, History.approver if any, History.origin/digest, History.sanitized manifest, History.reviewed and actual item diffs, History.action and History.commit time.
- [X] T040 [US5] Publish retryable post-commit ExtensionPoint events in core/src/main/java/jenkins/promotion/PromotionListener.java and report transition-deduplicated FR-19 counters, median and opt-in safe FINE timings in core/src/main/java/jenkins/promotion/PromotionMetrics.java.
- [X] T041 [US5] Complete contracts/promotion.md scripted responses in core/src/main/java/jenkins/promotion/PromotionAction.java with verified named API-token immediate import/pull only, shared review routing and safe errors.
- [X] T042 [US5] Frame client files and protected console input separately from diagnostics in cli/src/main/java/hudson/cli/CLI.java and core/src/main/java/hudson/cli/PromotionCommand.java without transport changes or controller-side client paths.
- [X] T043 [P] [US5] Implement export, import and authenticated inert inspection/comparison in core/src/main/java/hudson/cli/ExportBundleCommand.java, core/src/main/java/hudson/cli/ImportBundleCommand.java and core/src/main/java/hudson/cli/InspectBundleCommand.java with shared token checks and masked comparison by structural location.
- [X] T044 [P] [US5] Implement scoped listing and acknowledged revision approval in core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java and core/src/main/java/hudson/cli/ApprovePromotionCommand.java using shared authorization and standard JSON output and exit conventions.

## Phase 8 — Polish & cross-cutting concerns

- [X] T045 [P] Document setup, trust scope, limits, transfer, review, CLI/API, independent verification and comparison, diagnostics and Job Import migration without password copying in docs/job-promotion.adoc.
- [X] T046 [P] Run specs/001-promote-job-bundles/quickstart.md builds and suites on JDK 21 and 25, check Surefire execution, Windows collisions, concurrency, interruption, replay and synthetic secret absence across logs, responses and history.
- [ ] T047 Run acceptance trials from specs/001-promote-job-bundles/quickstart.md against SC-01 and SC-03–05. Record the separate two-quarter SC-02 baseline, follow-up schedule and zero-baseline handling in docs/job-promotion.adoc.
  - Automated trials recorded in docs/job-promotion.adoc. Pending external evidence for SC-05 (five release leads) and SC-02 (two quarters of classified support tickets before LTS release). Follow-up schedule and zero-baseline handling documented.

## Dependencies & execution order

Setup → foundation → US1 and US2 → US3 → US5. US4 needs only US1. Finish all stories before polish. Serialize shared action and resource edits. Within each phase start with acceptance coverage, implement in ID order except independent groups, then verify the phase goal before moving on.

## Parallel examples

- Foundation — T003 with T004, then T006 with T007 after T005.
- US1 — T016 protocol checks with T017 controller scenarios.
- US2 — T023 file cases with T024 Folder trials.
- US3 — T027 state tests with T028 integration scenarios.
- US4 — T034 browser scenarios with T035 view markup against the contract.
- US5 — T037 automation with T038 audit, then T043 with T044 after T042.

## Implementation strategy

Validate the common offline engine first. Demonstrate US1 on an unprotected destination as the MVP. Add offline UI and protected review for the complete P1 release. Integrate source handoff and automation incrementally, repeating earlier acceptance checks after shared service changes.
