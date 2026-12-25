---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundles-promotion/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, cli.md, bundle-format.md), quickstart.md

**Tests**: Included. The plan and quickstart require unit tests in `core`, `JenkinsRule` tests in `test`, and success criteria SC-003, SC-004, SC-006 and SC-007 are defined as test outcomes. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md; none for Setup, Foundational and Polish
- Data-model citations: `data-model.md` `Entity.field` is the canonical definition of the constraints of that field; tasks cite it instead of restating it.

## Path Conventions

Paths per plan.md. Abbreviations used below:

- `PROMO` = `core/src/main/java/jenkins/promotion`
- `RES` = `core/src/main/resources/jenkins/promotion`
- `UT` = `core/src/test/java/jenkins/promotion` (unit tests)
- `IT` = `test/src/test/java/jenkins/promotion` (JenkinsRule tests)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and resource files

- [X] T001 Create the package skeleton with `package-info.java` in `PROMO`, `PROMO/bundle`, `PROMO/preview`, `PROMO/apply`, `PROMO/link`, `PROMO/trust`, `PROMO/request`, `PROMO/history`, `PROMO/ui`, and the matching test directories `UT` and `IT`
- [X] T002 [P] Create `RES/Messages.properties` (and add `Messages` generation per core convention) and add the CLI message keys to `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T003 [P] Check `core/pom.xml` for an existing text-diff dependency (research R9); record the outcome in a comment at the top of `PROMO/preview/ConfigDiff.java` (reuse it, otherwise implement an internal LCS diff in US1). Do not add a new third-party dependency.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared building blocks used by every user story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement global `PromotionConfiguration` (`GlobalConfiguration`) in `PROMO/trust/PromotionConfiguration.java` with `maxBundleSizeMb`, `stagingRetentionHours`, `requestExpiryDays` and `trustedControllers` per `data-model.md` `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays` and `TrustedController` (name, fingerprint, publicKey, acceptedBy, acceptedAt, exposedPaths per `data-model.md` `TrustedController.exposedPaths`); add form validation (research R16) and a `UT` test `PromotionConfigurationTest.java`
- [X] T005 [P] Implement `Manifest` model with JSON (de)serialisation in `PROMO/bundle/Manifest.java` covering `data-model.md` `Manifest.formatVersion`, `Manifest.items`, `Manifest.secretsMode`, `Manifest.plugins`, `Manifest.sourceUrl`, `Manifest.sourceFingerprint`, `Manifest.exportedBy`, `Manifest.exportedAt`
- [X] T006 [P] Implement `PromotionListener` `ExtensionPoint` (FR-029) in `PROMO/PromotionListener.java` with import-notification callbacks and a static fire helper
- [X] T007 [P] Implement `PromotionMetrics` in `PROMO/PromotionMetrics.java`: atomic counters for exports, imports (create/update split), pulls, requests opened/approved/expired, and preview-to-apply time (FR-031, research R10); never log secrets or passphrases
- [X] T008 [P] Implement `PromotionPermissions` helper in `PROMO/PromotionPermissions.java`: refuses anonymous callers, wraps `Item.CREATE/CONFIGURE/READ/EXTENDED_READ` and `Jenkins.ADMINISTER` checks (research R8, FR-029, FR-032)
- [X] T009 Implement `StagingStore` in `PROMO/apply/StagingStore.java`: per-user-bound token directories under `$JENKINS_HOME/promotion/staging/<token>/` (`data-model.md` `Preview / PreviewRow` staging rules), retention purge using `PromotionConfiguration.stagingRetentionHours`, and a `PeriodicWork` for the purge
- [X] T010 [P] Implement `ImportLock` in `PROMO/apply/ImportLock.java`: fail-fast `tryLock` per destination root, second import refused with a message (research R14); unit test in `UT/ImportLockTest.java`

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Export and import a bundle with secrets and a preview (Priority: P1) 🎯 MVP

**Goal**: Export a job/folder to a passphrase-protected `.jbundle`; import it with a preview and an atomic apply.

**Independent Test**: Export a job with a password parameter default and SCM password from controller A with a passphrase; import into a folder on controller B; preview shows "create" with `••••`; apply; the job builds on B with the secret intact. Wrong passphrase is refused; a failing item rolls back everything.

### Tests for User Story 1

- [X] T011 [P] [US1] Unit test bundle writer/reader round trip, secret placeholder `{{secret:N}}` replacement and bundle-format.md layout in `UT/bundle/BundleRoundTripTest.java`
- [X] T012 [P] [US1] Unit test passphrase `SecretsEnvelope` (AES-256-GCM, PBKDF2, manifest hash as AAD, wrong passphrase fails) in `UT/bundle/SecretsEnvelopeTest.java`
- [X] T013 [P] [US1] Unit test `BundleValidator` for `..`, absolute/backslash paths, symlinks, duplicates, entries outside the manifest, expanded-size, entry-count and per-entry caps in `UT/bundle/BundleValidatorTest.java`
- [X] T014 [P] [US1] Unit test `ConfigDiff` masking and `ImportPlanner` warnings in `UT/preview/ConfigDiffTest.java` and `UT/preview/WarningsTest.java`
- [X] T015 [P] [US1] JenkinsRule test export→preview→apply with secrets, wrong passphrase, extended-read-only export (blank secrets, FR-003) and skipped items in `IT/ExportImportTest.java`
- [X] T016 [P] [US1] JenkinsRule test all-or-nothing rollback when one item fails to load (SC-006) in `IT/ImportRollbackTest.java`
- [X] T017 [P] [US1] JenkinsRule test 312-job nested folder export/import within the size limit (SC-007) in `IT/LargeFolderBundleTest.java`

### Implementation for User Story 1

- [X] T018 [P] [US1] Implement `SecretsEnvelope` (passphrase mode only: KDF PBKDF2WithHmacSHA256, cipher AES-256-GCM, fields per `data-model.md` `SecretsEnvelope`) in `PROMO/bundle/SecretsEnvelope.java`
- [X] T019 [P] [US1] Implement `BundleValidator` (FR-012, research R13, including `Jenkins.checkGoodName` on item names and limit from `PromotionConfiguration.maxBundleSizeMb`) in `PROMO/bundle/BundleValidator.java`
- [X] T020 [P] [US1] Implement secret extraction/placeholder substitution for config XML (`{{secret:N}}`, re-encryption on the target via `Secret.fromString(...).getEncryptedValue()`; strip `nextBuildNumber` for created items) in `PROMO/bundle/SecretPlaceholders.java`
- [X] T021 [US1] Implement `BundleWriter` (manifest with `Manifest.secretsMode` `passphrase`/`none`, secrets only when exporter has CONFIGURE, skipped list, no Credentials-plugin credentials per FR-006) in `PROMO/bundle/BundleWriter.java` (depends on T005, T018, T020)
- [X] T022 [US1] Implement `BundleReader` (validate, decrypt, stage to `StagingStore` without loading into the live graph) in `PROMO/bundle/BundleReader.java` (depends on T009, T018, T019)
- [X] T023 [P] [US1] Implement `ConfigDiff` (pretty-printed, secret-masked side-by-side diff) in `PROMO/preview/ConfigDiff.java`
- [X] T024 [P] [US1] Implement `Warnings` (`PreviewRow.warnings`: `MISSING_PLUGIN`, `OLDER_PLUGIN`, `MISSING_CREDENTIAL` via reflective Credentials API, `NO_MATCHING_NODE`) in `PROMO/preview/Warnings.java`
- [X] T025 [US1] Implement `PreviewRow` and `ImportPlanner` (rows with `PreviewRow.action` and `PreviewRow.blockReason`; initial CREATE support and CREATE permission check on the destination group, whole import blocked if any row is not permitted — FR-009) in `PROMO/preview/ImportPlanner.java` (depends on T022–T024)
- [X] T026 [US1] Implement `ImportApplier` for CREATE with snapshot/rollback of created items, ordering parents before children, under `ImportLock`, firing `PromotionListener` and `PromotionMetrics` in `PROMO/apply/ImportApplier.java` (depends on T006, T007, T010, T025; research R7)
- [X] T027 [US1] Implement `ExportAction` (side-panel on every job/folder; `POST /{item}/promotion/export`, passphrase in body only, `X-Promotion-Skipped` header, EXTENDED_READ required) in `PROMO/ui/ExportAction.java` plus a `TransientActionFactory<Item>` and Jelly views under `RES/ui/ExportAction/`
- [X] T028 [US1] Implement `ImportAction` for `ItemGroup` (`POST preview`, `GET preview/{token}`, `POST apply` with crumb, JSON variant with `Accept: application/json`, 400/403/409/413 errors per http-api.md) in `PROMO/ui/ImportAction.java` with Jelly views (upload form, preview table with diff and warnings) under `RES/ui/ImportAction/`; show actions only to permitted users (FR-032)
- [X] T029 [P] [US1] Add minimal JS/SCSS for the side-by-side diff view only if Jelly alone is insufficient, in `src/main/js/` and `src/main/scss/` (skip otherwise, note in task) — Not needed: the Jelly diff view is sufficient, so no JS/SCSS was added.

**Checkpoint**: US1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Update in place, keeping history (Priority: P1)

**Goal**: Existing items at the same path are updated in place; history, build numbers and workspace stay; unchanged items are not touched.

**Independent Test**: Import a modified bundle over an existing job with build #412; row says "update", diff accurate, after Apply build #412 remains and next build is #413.

### Tests for User Story 2

- [X] T030 [P] [US2] JenkinsRule test history/next-build-number/workspace preserved (SC-003), identical config → UNCHANGED and untouched, extra jobs in folder untouched in `IT/UpdateInPlaceTest.java`
- [X] T031 [P] [US2] JenkinsRule test type mismatch blocks the import and CONFIGURE-missing blocks the whole import (nothing applied) in `IT/UpdateBlockedTest.java`
- [X] T032 [P] [US2] JenkinsRule test rollback restores updated items from snapshot in `IT/UpdateRollbackTest.java`

### Implementation for User Story 2

- [X] T033 [US2] Extend `ImportPlanner` in `PROMO/preview/ImportPlanner.java` to produce UPDATE and UNCHANGED rows, `BLOCKED` with `PreviewRow.blockReason` `NOT_PERMITTED` (CONFIGURE on existing item/folder) and `TYPE_MISMATCH`, and a masked diff against the live configuration
- [X] T034 [US2] Extend `ImportApplier` in `PROMO/apply/ImportApplier.java`: snapshot existing `config.xml`, update via `AbstractItem.updateByXml`, skip UNCHANGED, folder-level config updated while children are handled individually, restore snapshots on failure, re-check permissions under the lock (research R7, R8)
- [X] T035 [US2] Update the preview Jelly view in `RES/ui/ImportAction/` to show update/unchanged/blocked rows and block reasons

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Promote from a linked controller in one step (Priority: P1)

**Goal**: Folder owner links a source; source admin accepts and scopes it once; users browse the source tree and pull with a signed request, no passphrase.

**Independent Test**: Link two test controllers; from the target promote one job (browse, preview, apply) with secrets working; untrusted/bad-signature/stale/replayed/out-of-scope requests are rejected.

### Tests for User Story 3

- [X] T036 [P] [US3] Unit test `SafeUrlFetcher` (loopback, link-local, 169.254.169.254, unspecified, non-HTTP(S), redirect re-check max 5, IP pinning, 2 KB escaped excerpt) in `UT/link/SafeUrlFetcherTest.java`
- [X] T037 [P] [US3] Unit test `SignedRequest` canonical string, signature verification, ±5 min window and `NonceCache` replay (10 min retention per `data-model.md` `NonceRecord`) in `UT/trust/SignedRequestTest.java`
- [X] T038 [P] [US3] Unit test recipient-mode `SecretsEnvelope` (RSA-OAEP-SHA256 wrapped key; only the intended target can unwrap) in `UT/bundle/RecipientEnvelopeTest.java`
- [X] T039 [P] [US3] JenkinsRule test two-controller link lifecycle (`SourceLink.state` transitions, fingerprint confirmation, key change → `KEY_CHANGED`) in `IT/SourceLinkTest.java`
- [X] T040 [P] [US3] JenkinsRule test pull flow plus rejections (unknown controller, bad signature, stale, replay, out-of-scope path, no data in error bodies) in `IT/PullTest.java`

### Implementation for User Story 3

- [X] T041 [P] [US3] Implement `SafeUrlFetcher` (research R6; respects `ProxyConfiguration`) in `PROMO/link/SafeUrlFetcher.java`
- [X] T042 [P] [US3] Implement `SignedRequest` and `NonceCache` (research R5; headers per http-api.md) in `PROMO/trust/SignedRequest.java` and `PROMO/trust/NonceCache.java`
- [X] T043 [P] [US3] Add recipient mode (`Manifest.secretsMode` `recipient`, RSA-OAEP wrapped key using `InstanceIdentityProvider`) to `PROMO/bundle/SecretsEnvelope.java` and `BundleReader.java` (research R4)
- [X] T044 [US3] Implement `SourceLink` (fields and `SourceLink.name` uniqueness, `SourceLink.state`; URL edit resets state) and `SourceLinksProperty` storage in the folder's `promotion.xml` via `FolderPromotionConfig` shell in `PROMO/link/SourceLink.java`, `PROMO/link/SourceLinksProperty.java`, `PROMO/link/FolderPromotionConfig.java` (`data-model.md` `FolderPromotionConfig.sources`)
- [X] T045 [US3] Implement `SourceClient` (fetch identity, fingerprint SHA-256 of the key, tree, signed bundle pull, unwrap secrets) in `PROMO/link/SourceClient.java` (depends on T041–T044)
- [X] T046 [US3] Implement `FolderPromotionAction` (`TransientActionFactory<ItemGroup>`): sources add/edit/remove/test/confirm (CONFIGURE), status + escaped ≤2 KB excerpt on failure, Jelly under `RES/ui/FolderPromotionAction/`, in `PROMO/ui/FolderPromotionAction.java`
- [X] T047 [US3] Implement source-side `PullEndpoint` (`RootAction` under `/promotion/pull/`: `GET tree`, `POST bundle`), verification of trust, signature, time, nonce, exposure scope; pull audit record with initiating user (FR-020, `data-model.md` Pull audit) in `PROMO/trust/PullEndpoint.java`
- [X] T048 [US3] Implement admin `ManagementLink` "Controller promotion" (accept by fingerprint + `TrustedController.exposedPaths`, revoke, configure limits; ADMINISTER) in `PROMO/trust/PromotionManagementLink.java` with Jelly under `RES/trust/PromotionManagementLink/`
- [X] T049 [US3] Implement `PromoteFromAction` (`GET source/{name}/tree`, `POST source/{name}/pull` → preview token; CREATE on destination) in `PROMO/ui/PromoteFromAction.java` with Jelly views and a browsable tree (small JS in `src/main/js/` if needed), reusing the US1/US2 preview and apply; record initiating user for the audit (FR-020)

**Checkpoint**: US1–US3 work independently

---

## Phase 6: User Story 4 - Promote from the dev side with browser handoff (Priority: P2)

**Goal**: "Promote to…" on the source lands the user on the target's preview under their session; nothing applies without a separate confirmation.

**Independent Test**: From the source choose Promote to…; land on the target preview; nothing changed until Apply is confirmed; cross-site post yields only a preview.

### Tests for User Story 4

- [X] T050 [P] [US4] JenkinsRule test handoff: preview only, `apply` field ignored, unauthenticated → login redirect with nothing stored, no CREATE → refused, Apply still needs crumb in `IT/HandoffTest.java`

### Implementation for User Story 4

- [X] T051 [US4] Implement `HandoffAction` (`RootAction`, `POST /promotion/handoff`, authenticated session + CREATE, stage then `303` to preview, ignore `apply`) in `PROMO/ui/HandoffAction.java` and a `CrumbExclusion` for only that path in `PROMO/ui/HandoffCrumbExclusion.java` (research R11)
- [X] T052 [US4] Implement `PromoteToAction` (target selection from configured targets, auto-submitting browser form with the bundle) in `PROMO/ui/PromoteToAction.java` with Jelly under `RES/ui/PromoteToAction/`; the passphrase is entered on the target preview page, never in a URL
- [X] T053 [US4] Ensure `ImportAction` preview/apply handles `HANDOFF` history source kind (`data-model.md` `PromotionHistoryEntry.sourceKind`) in `PROMO/ui/ImportAction.java`

**Checkpoint**: US4 independently testable

---

## Phase 7: User Story 5 - Protected folders and approval (Priority: P2)

**Goal**: Imports into protected folders become requests approved by a second user; linked-source requests re-pull at apply and only land if unchanged.

**Independent Test**: Mark folder protected; import as A → request; A approving refused; B approves → applied; changing source between preview and approval returns the request to open.

### Tests for User Story 5

- [X] T054 [P] [US5] Unit test `PromotionRequest` state machine and rules per `data-model.md` `PromotionRequest.state` (approver ≠ requester, refresh clears approval, expiry) in `UT/request/PromotionRequestTest.java`
- [X] T055 [P] [US5] JenkinsRule test request creation, requester refusal, approver apply, permission re-check at apply, folder deleted/renamed → failed state in `IT/ProtectedFolderTest.java`
- [X] T056 [P] [US5] JenkinsRule test re-pull mismatch reverts to open with explanation, refresh preview, expiry via `RequestExpiryWork`, staged bundle cleanup in `IT/RequestRepullTest.java`
- [X] T057 [P] [US5] JenkinsRule test bundle cannot change protected flag, source links or trusted controllers (FR-013) in `IT/BundleCannotChangeProtectionTest.java`

### Implementation for User Story 5

- [X] T058 [US5] Complete `FolderPromotionConfig` with `FolderPromotionConfig.protectedFolder`, change recording in history, and protected-ancestor lookup in `PROMO/link/FolderPromotionConfig.java`; add a protect toggle to `FolderPromotionAction` (CONFIGURE)
- [X] T059 [US5] Implement `PromotionRequest` and `PromotionRequestStore` (`$JENKINS_HOME/promotion/requests/<id>/request.xml`; fields and states per `data-model.md` `PromotionRequest.id`, `PromotionRequest.state`, `PromotionRequest.expiresAt`, `PromotionRequest.maskedPreview`; staged bundle with secrets in protected form only, FR-026) in `PROMO/request/PromotionRequest.java` and `PROMO/request/PromotionRequestStore.java`
- [X] T060 [US5] Implement `RequestExpiryWork` (`PeriodicWork`; expires per `PromotionConfiguration.requestExpiryDays`; deletes staged files on terminal state) in `PROMO/request/RequestExpiryWork.java`
- [X] T061 [US5] Divert `ImportAction`/`ImportApplier` into request creation for protected folders (`202` + request link) and sanitise bundle folder config to remove protection/source-link properties and never touch trusted controllers (FR-013, research R12) in `PROMO/ui/ImportAction.java` and `PROMO/apply/ImportApplier.java`
- [X] T062 [US5] Implement approve/refresh/cancel and apply-time handling (permission re-check with stored user ids via `ACL.as2`, re-pull via `SourceClient`, compare item list and masked-config SHA-256 hashes, revert to open on mismatch) in `PROMO/request/RequestApplier.java` and `PROMO/ui/RequestsAction.java`
- [X] T063 [US5] Add requests list/detail Jelly views (`GET /{folder}/promotion/requests`, `GET /promotion/requests/api/json`) under `RES/ui/RequestsAction/`, listing for READ users and approve only for CONFIGURE

**Checkpoint**: US5 independently testable

---

## Phase 8: User Story 6 - Scripted import and CLI (Priority: P3)

**Goal**: CLI and HTTP automation with API-token auth and identical permission outcomes.

**Independent Test**: Run export and import with `--apply` via token; permission outcomes match UI; history names the token's user.

### Tests for User Story 6

- [X] T064 [P] [US6] JenkinsRule test CLI commands (exit codes 0/1/3, passphrase from `--passphrase-file`/stdin, request id on protected folder, offline inspect) in `IT/PromotionCliTest.java`
- [X] T065 [P] [US6] JenkinsRule test `POST /{folder}/promotion/import` with API token, invalid/under-privileged token refused, no passphrase in query string in `IT/ScriptedImportTest.java`

### Implementation for User Story 6

- [X] T066 [P] [US6] Implement `ExportBundleCommand` in `core/src/main/java/hudson/cli/ExportBundleCommand.java`
- [X] T067 [P] [US6] Implement `ImportBundleCommand` (`--apply`, preview table default) in `core/src/main/java/hudson/cli/ImportBundleCommand.java`
- [X] T068 [P] [US6] Implement `InspectBundleCommand` (offline, `--diff ITEMPATH`, unmasked secrets with passphrase, no controller state change) in `core/src/main/java/hudson/cli/InspectBundleCommand.java`
- [X] T069 [P] [US6] Implement `ListPromotionRequestsCommand` and `ApprovePromotionRequestCommand` in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java`
- [X] T070 [US6] Add the scripted `POST /{folder}/promotion/import` endpoint (multipart `bundle`, `passphrase`, `apply=true|false`; token auth) to `PROMO/ui/ImportAction.java`

**Checkpoint**: US6 independently testable

---

## Phase 9: User Story 7 - Promotion history and audit (Priority: P3)

**Goal**: Per-item history page with importer, source, manifest, diff and approver, with visibility rules.

**Independent Test**: Apply an import and a protected-folder request; entries appear; read-only users do not see diffs/manifest.

### Tests for User Story 7

- [X] T071 [P] [US7] JenkinsRule test history entries for upload, pull, handoff and approved request (SC-009) and READ vs EXTENDED_READ visibility in `IT/PromotionHistoryTest.java`
- [X] T072 [P] [US7] JenkinsRule test `PromotionListener` is notified of every import in `IT/PromotionListenerTest.java`

### Implementation for User Story 7

- [X] T073 [P] [US7] Implement `PromotionHistoryEntry` (`<item>/promotion-history.xml`; fields per `data-model.md` `PromotionHistoryEntry.sourceKind`, `PromotionHistoryEntry.maskedDiff`, `PromotionHistoryEntry.manifest`, `PromotionHistoryEntry.approver`, `PromotionHistoryEntry.requestId`) in `PROMO/history/PromotionHistoryEntry.java`
- [X] T074 [US7] Implement `PromotionHistoryAction` (`TransientActionFactory<Item>`, `GET /{item}/promotion-history`, READ for entries, EXTENDED_READ for diff/manifest) with Jelly under `RES/history/PromotionHistoryAction/` in `PROMO/history/PromotionHistoryAction.java`
- [X] T075 [US7] Record a history entry for every created/updated item from `ImportApplier` and `RequestApplier`, including folder protect/unprotect changes, and fire `PromotionListener` in `PROMO/apply/ImportApplier.java` and `PROMO/request/RequestApplier.java`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T076 [P] Permission-matrix JenkinsRule test with `MockAuthorizationStrategy` over export, import, pull UI, requests, history and admin endpoints, zero deviations (SC-004, FR-032) in `IT/PermissionMatrixTest.java`
- [X] T077 [P] Test that no secrets or passphrases appear in logs, URLs or stored previews/requests, using a log handler in `IT/NoSecretLeakTest.java`
- [X] T078 [P] Write the promotion guide, bundle format reference (from `contracts/bundle-format.md`) and Job Import plugin migration guide in `docs/promotion-guide.md`, `docs/bundle-format.md`, `docs/job-import-migration.md`
- [X] T079 [P] Add help HTML files and complete localisable strings in `RES/` and `RES/Messages.properties`
- [X] T080 Expose `PromotionMetrics` on the admin page and reflectively via the Metrics plugin registry if present (research R10)
- [X] T081 Run the formatter/checkstyle/spotless build for `core` and `test` and fix findings (`mvn -pl core,test -am verify -DskipTests` then the tests)
- [X] T082 Run quickstart.md validation: automated commands and the manual two-controller scenarios — Automated commands run (unit, integration, checkstyle, spotbugs). The manual two-separate-controller scenarios were not run here; they are covered by single-JVM self-link integration tests.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (10)**
- US1 first (MVP); every other story builds on its bundle, preview and apply components.

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies
- **US2 (P1)**: after US1 (extends `ImportPlanner`/`ImportApplier`)
- **US3 (P1)**: after US1 (reuses preview/apply); can run parallel with US2 except for shared `ImportPlanner` files
- **US4 (P2)**: after US1
- **US5 (P2)**: after US1 and US2; the re-pull path (T062) needs US3's `SourceClient`
- **US6 (P3)**: after US1 (US5 for request commands)
- **US7 (P3)**: after US1/US2; T075 touches `RequestApplier` from US5

### Within Each Story

Tests first (must fail), then models, services, endpoints/UI; same-file tasks are sequential.

### Parallel Opportunities

- Setup T002/T003; Foundational T005–T008, T010
- All tests of a story (marked [P]); US1 T018–T020, T023, T024
- US3 T041–T043; US6 T066–T069
- After US1, US3 and US4 can proceed in parallel by different developers

---

## Parallel Example: User Story 1

```bash
Task: "Unit test BundleValidator in core/src/test/java/jenkins/promotion/bundle/BundleValidatorTest.java"
Task: "Unit test SecretsEnvelope in core/src/test/java/jenkins/promotion/bundle/SecretsEnvelopeTest.java"
Task: "Implement SecretsEnvelope in core/src/main/java/jenkins/promotion/bundle/SecretsEnvelope.java"
Task: "Implement BundleValidator in core/src/main/java/jenkins/promotion/bundle/BundleValidator.java"
Task: "Implement ConfigDiff in core/src/main/java/jenkins/promotion/preview/ConfigDiff.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational → Phase 3 US1
2. **Stop and validate**: export/import with secrets, preview, rollback (quickstart US1)

### Incremental Delivery

1. Foundation + US1 (MVP)
2. US2 (history-preserving update) → US3 (linked pull, the headline feature)
3. US4 (handoff) → US5 (protected folders/approval)
4. US6 (CLI/HTTP) → US7 (history/audit)
5. Polish: permission matrix, leak tests, docs

---

## Notes

- Tasks that touch the same file (`ImportPlanner`, `ImportApplier`, `ImportAction`, `SecretsEnvelope`, `FolderPromotionConfig`) are sequential across stories.
- Constraints for data-model fields are defined only in `data-model.md`; do not duplicate them in code comments or tasks.
- The Folders plugin must not be a dependency; folder state lives in `promotion.xml` (plan.md Structure Decision).
