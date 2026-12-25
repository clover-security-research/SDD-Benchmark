---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, cli.md, bundle-format.md, extension-points.md), quickstart.md

**Tests**: Included. plan.md ("Tests accompany each requirement, incl. permission matrix") and quickstart.md commit to unit tests in `core/src/test/java/jenkins/promotion/` and `JenkinsRule` tests in `test/src/test/java/jenkins/promotion/` and `test/src/test/java/hudson/cli/`. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. `data-model.md` is cited as `data-model.md Entity.field` wherever a constrained field is implemented.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: US1–US6, mapping to spec.md user stories

## Path Conventions

- Main code: `core/src/main/java/jenkins/promotion/<subpackage>/`; CLI in `core/src/main/java/hudson/cli/`
- Views/messages/help: `core/src/main/resources/jenkins/promotion/**`
- Unit tests: `core/src/test/java/jenkins/promotion/`; integration: `test/src/test/java/jenkins/promotion/`; CLI: `test/src/test/java/hudson/cli/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared resources

- [X] T001 Create package skeleton with `package-info.java` marking internal packages `@Restricted(NoExternalUse.class)` under `core/src/main/java/jenkins/promotion/{bundle,preview,apply,link,request,staging,ui}/` and test directories `core/src/test/java/jenkins/promotion/`, `test/src/test/java/jenkins/promotion/`
- [X] T002 [P] Create `core/src/main/resources/jenkins/promotion/Messages.properties` with the initial message keys (action names "Export bundle", "Import bundle", "Promote from…", "Promote to…", error texts for 400/403/404/409/410)
- [X] T003 [P] Check whether `core` already bundles a text-diff library (research.md R12) and record the decision in a comment atop `core/src/main/java/jenkins/promotion/preview/ConfigDiff.java`; if none, this file will hold the internal LCS line diff

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Components every story reuses: bundle read/write/crypto/validation, preview, apply, the single `submit()` entry point, configuration, history store, metrics

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `PromotionConfiguration` (`GlobalConfiguration`) with `data-model.md PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays`, `PromotionConfiguration.allowedSourceHosts`, plus `config.jelly` "Promotion" section, in `core/src/main/java/jenkins/promotion/ui/PromotionConfiguration.java` and `core/src/main/resources/jenkins/promotion/ui/PromotionConfiguration/config.jelly` (Administer only, FR-030)
- [X] T005 [P] Implement `Manifest` model and JSON (de)serialisation per `data-model.md Manifest.formatVersion`, `Manifest.items`, `Manifest.sourceUrl`, `Manifest.sourceFingerprint`, `Manifest.exportedBy`, `Manifest.exportedAt`, `Manifest.plugins`, `Manifest.secretsMode`, `Manifest.omitted` in `core/src/main/java/jenkins/promotion/bundle/Manifest.java`
- [X] T006 [P] Implement `BundleCrypto` (AES-256-GCM, PBKDF2-HMAC-SHA256 600,000 iterations random salt/IV, RSA-OAEP key wrapping for recipient mode, `char[]` zeroing) and the `secrets.json` envelope per `contracts/bundle-format.md` in `core/src/main/java/jenkins/promotion/bundle/BundleCrypto.java`
- [X] T007 [P] Implement `SecretsSection` (locator → secret map, `{bundle-secret:<locator>}` placeholders, extraction of `Secret`-decryptable values from config XML on export, substitution and re-encryption with the target `Secret` key on import; R4) in `core/src/main/java/jenkins/promotion/bundle/SecretsSection.java`
- [X] T008 Implement streaming `BundleWriter` (temp-file zip, one item config in memory at a time, per-item `configSha256`, omitted[] recording; R3, FR-015) in `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java` (depends on T005, T007)
- [X] T009 Implement `BundleReader` and `BundleValidator` (max size from `PromotionConfiguration.maxBundleSizeMb`, entry-count and expansion-ratio limits, normalised path confinement, no absolute/`..`/backslash/duplicate entries, manifest↔entries match, digest check; FR-012) in `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` and `BundleValidator.java` (depends on T004, T005, T006)
- [X] T010 [P] Implement `ConfigDiff` (normalised pretty-printed XML line diff) and `SecretMasker` (mask to `********` before diffing; R9) in `core/src/main/java/jenkins/promotion/preview/ConfigDiff.java` and `SecretMasker.java`
- [X] T011 [P] Implement `PreviewRow` with `data-model.md PreviewRow.action`, `PreviewRow.blockReason`, `PreviewRow.maskedDiff`, `PreviewRow.warnings` and the `Warnings` enum (MISSING_PLUGIN, OLDER_PLUGIN, MISSING_CREDENTIAL_ID, UNMATCHED_LABEL, SECRETS_BLANKED) in `core/src/main/java/jenkins/promotion/preview/PreviewRow.java` and `Warnings.java`
- [X] T012 [P] Add `CredentialIdResolver` extension point (default none → "unverified") and `PromotionListener` extension point with `ImportResult`, per `contracts/extension-points.md`, in `core/src/main/java/jenkins/promotion/preview/CredentialIdResolver.java`, `core/src/main/java/jenkins/promotion/PromotionListener.java`, `core/src/main/java/jenkins/promotion/ImportResult.java`
- [X] T013 Implement `PreviewBuilder` (create/update/unchanged/blocked rows; type-mismatch → BLOCKED; per-item permission checks Create on destination and Configure on existing items blocking the whole import per FR-009; plugin, credential-ID and label warnings; FR-014 warnings never block) in `core/src/main/java/jenkins/promotion/preview/PreviewBuilder.java` (depends on T009, T010, T011, T012)
- [X] T014 [P] Implement `PromotionHistory` store and `data-model.md PromotionHistoryEntry.time`, `PromotionHistoryEntry.importer`, `PromotionHistoryEntry.sourceLabel`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.approver`, `PromotionHistoryEntry.manifestJson`, `PromotionHistoryEntry.diff`, `PromotionHistoryEntry.requestId` persisted to per-item `promotion-history.xml` via `XmlFile` in `core/src/main/java/jenkins/promotion/apply/PromotionHistory.java`
- [X] T015 Implement `ImportApplier` (per-destination lock, snapshot of existing configs to temp dir, update via existing item objects to keep history/next build number/workspace, create new items without bundle's next-build-number, restore + delete-created on failure, re-validate existence/type/permissions immediately before writing, `ItemListener` suppression; FR-010, FR-011, R5), writing history via T014 and notifying `PromotionListener` in `core/src/main/java/jenkins/promotion/apply/ImportApplier.java` (depends on T013, T014)
- [X] T016 [P] Implement `PromotionMetrics` counters (exported, imported create/update, pulls, requests opened/approved/expired, preview-to-apply time) in `core/src/main/java/jenkins/promotion/PromotionMetrics.java` (FR-031)
- [X] T017 Implement `PromotionService.submit()` as the single entry point deciding apply vs request (initially always apply; protection hook added in US3), shared by UI, HTTP, CLI, and handoff (R8), in `core/src/main/java/jenkins/promotion/PromotionService.java` (depends on T015, T016)
- [X] T018 Implement `StagedImport`/`StagingStore` (`data-model.md StagedImport.id`, `StagedImport.owner`, `StagedImport.destination`, `StagedImport.bundleFile`, `StagedImport.createdAt`, `StagedImport.sourceDescription`, `StagedImport.secretsMode`; owner-only access; deleted after apply or retention) and retention `AsyncPeriodicWork` in `core/src/main/java/jenkins/promotion/staging/StagedImport.java`, `StagingStore.java`, `StagingCleanup.java` (depends on T004, T013; FR-013)
- [X] T019 [P] Unit tests for foundations: `BundleCryptoTest` (round trip, wrong passphrase fails GCM before preview), `BundleValidatorTest` (traversal, absolute path, duplicates, oversize, expansion ratio, manifest mismatch), `ConfigDiffTest`, `SecretMaskerTest` in `core/src/test/java/jenkins/promotion/`

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Export a bundle and import it elsewhere, secrets intact (Priority: P1) 🎯 MVP

**Goal**: Export job/folder as passphrase-protected `.jbundle`; import via staged preview and atomic apply with secrets working on the target.

**Independent Test**: Export a job with a password parameter default and SCM password from controller A; import into a folder on B with the passphrase; preview shows one masked CREATE row; Apply; job builds with secrets working.

### Tests for User Story 1

- [X] T020 [P] [US1] Integration test for export→import with secrets, wrong passphrase rejection, update-in-place keeping build history/next build number/workspace (SC-002, SC-003) in `test/src/test/java/jenkins/promotion/ExportImportRoundTripTest.java`
- [X] T021 [P] [US1] Integration test for atomic failure (job from uninstalled plugin; prior items restored; SC-004) and nested-folder partial overlap (existing updated, new created, extra target items untouched) in `test/src/test/java/jenkins/promotion/AtomicApplyTest.java`
- [X] T022 [P] [US1] Permission-matrix test: export with secrets needs Configure, ExtendedRead blanks secrets, folder export omits unviewable items, import needs Create/Configure, root import admin-only (SC-005) in `test/src/test/java/jenkins/promotion/PermissionMatrixTest.java`
- [X] T023 [P] [US1] Scale test: 312-job nested folder export/import with preview (SC-007, FR-015) in `test/src/test/java/jenkins/promotion/LargeFolderBundleTest.java`
- [X] T024 [P] [US1] Preview warnings test: missing plugin, missing credential ID (not exported, FR-005), unmatched label, SECRETS_BLANKED in `test/src/test/java/jenkins/promotion/PreviewWarningsTest.java`

### Implementation for User Story 1

- [X] T025 [US1] Implement `ExportAction` (`<item>/promotion/export`, POST with `passphrase`, streamed response, omitted-items header, Configure vs ExtendedRead rules per FR-004; passphrase never logged per FR-006) as a `TransientActionFactory` for jobs and folders in `core/src/main/java/jenkins/promotion/ui/ExportAction.java` and `ExportActionFactory.java`
- [X] T026 [US1] Implement `ImportAction` (`<folder>/promotion/import` multipart `bundle`,`passphrase`,`apply`; `<folder>/promotion/staged/<id>` GET/POST apply; JSON outcome and error codes per `contracts/http-api.md`; root import for administrators) in `core/src/main/java/jenkins/promotion/ui/ImportAction.java` and `ImportActionFactory.java` (depends on T017, T018)
- [X] T027 [P] [US1] Create export dialog view (passphrase field, side-panel entry) in `core/src/main/resources/jenkins/promotion/ui/ExportAction/{index,sidepanel}.jelly`
- [X] T028 [P] [US1] Create import upload view, staged preview view (rows, masked side-by-side diff, warnings, Apply button) in `core/src/main/resources/jenkins/promotion/ui/ImportAction/{index,staged}.jelly` and minimal SCSS in `war/src/main/scss/` if needed
- [X] T029 [US1] Wire audit-log fine-grained logging for import steps and add `PromotionMetrics` increments for export/import in `ExportAction`/`ImportApplier` (FR-031)
- [X] T030 [US1] Add i18n keys for US1 views and messages in `core/src/main/resources/jenkins/promotion/Messages.properties`

**Checkpoint**: US1 fully functional and independently testable (MVP)

---

## Phase 4: User Story 2 - Promote from a linked controller in one step (Priority: P1)

**Goal**: Link controllers with a pinned fingerprint, source admin accepts with scope, target pulls signed/encrypted bundle without passphrase.

**Independent Test**: Link two controllers, accept with scope, pull a job into a target folder, preview, apply, history preserved; replayed/stale/wrong-source requests rejected.

### Tests for User Story 2

- [X] T031 [P] [US2] Unit tests for `PullSigner`/`PullVerifier` (altered body, >5 min skew, reused nonce, wrong source/target fingerprint, out-of-scope item) in `core/src/test/java/jenkins/promotion/PullSignatureTest.java`
- [X] T032 [P] [US2] Integration test with two controllers: link, unaccepted refusal, accept with scope, browse in-scope tree only, pull, secrets decrypt on target without passphrase, revoke takes immediate effect in `test/src/test/java/jenkins/promotion/LinkedPullTest.java`
- [X] T033 [P] [US2] Source-link fetch test: redirects ≤5, http/https only, no credential forwarding, non-identity response shows status + ≤2 KB escaped text only for textual content, host allow-list, fingerprint mismatch refusal, audit log entry in `test/src/test/java/jenkins/promotion/SourceFetcherTest.java`

### Implementation for User Story 2

- [X] T034 [P] [US2] Implement `SourceLink`/`SourceLinks` per-folder `promotion.xml` storage with `data-model.md SourceLink.name`, `SourceLink.url`, `SourceLink.pinnedFingerprint`, `SourceLink.pinnedAt`, `SourceLink.pinnedBy` (unique name, http/https, host allow-list from `PromotionConfiguration.allowedSourceHosts`); handle copy/rename via `ItemListener` (R2) in `core/src/main/java/jenkins/promotion/link/SourceLink.java`, `SourceLinks.java`, `PromotionItemListener.java`
- [X] T035 [P] [US2] Implement `TrustedController`/`TrustedControllers` store `jenkins.promotion/trusted.xml` with `data-model.md TrustedController.fingerprint`, `TrustedController.displayName`, `TrustedController.publicKey`, `TrustedController.scopes`, `TrustedController.acceptedBy`, `TrustedController.acceptedAt` (empty scope serves nothing; delete = revoke) and `data-model.md PullNonce.targetFingerprint`, `PullNonce.nonce`, `PullNonce.seenAt` persisted nonce cache pruned after 10 min in `core/src/main/java/jenkins/promotion/link/TrustedController.java`, `TrustedControllers.java`, `PullNonceStore.java`
- [X] T036 [P] [US2] Implement `PullSigner` and `PullVerifier` (RSA SHA-256 over source fingerprint, items, timestamp, nonce, target fingerprint using `InstanceIdentityProvider`; 5-minute skew) in `core/src/main/java/jenkins/promotion/link/PullSigner.java`, `PullVerifier.java`
- [X] T037 [US2] Implement `SourceFetcher` (identity-page fetch with `ProxyConfiguration`, ≤5 redirects, no credential forwarding, status + escaped excerpt rule of FR-017, signed pull and tree requests, verification of returned bundle signature against pinned fingerprint, recipient-mode decryption) in `core/src/main/java/jenkins/promotion/link/SourceFetcher.java` (depends on T034, T036)
- [X] T038 [US2] Implement source-side `PullAction` (`/promotion-pull/` and `/promotion-pull/tree`, `UnprotectedRootAction`, signature-only auth, runs as SYSTEM restricted to scope, serves recipient-encrypted signed bundle, logs each pull; FR-022) in `core/src/main/java/jenkins/promotion/link/PullAction.java` (depends on T035, T036, T008)
- [X] T039 [US2] Implement `PromoteFromAction` (`<folder>/promotion/sources`, `configure`, `test`, `browse?link=`, `pull`; Configure for link management, Create for browse/pull; pulled bundle goes to staging and the common preview) in `core/src/main/java/jenkins/promotion/ui/PromoteFromAction.java` (depends on T037, T018)
- [X] T040 [US2] Implement `PromotionManagementLink` with Trusted controllers page (accept by fingerprint with folder scope, revoke; Administer) at `/manage/promotion/trusted` in `core/src/main/java/jenkins/promotion/ui/PromotionManagementLink.java`
- [X] T041 [P] [US2] Create views: source links list/edit/test, browsable source tree + pick, trusted controllers page in `core/src/main/resources/jenkins/promotion/ui/PromoteFromAction/*.jelly` and `core/src/main/resources/jenkins/promotion/ui/PromotionManagementLink/*.jelly`
- [X] T042 [US2] Add pull metrics, audit log of each fetch (user + URL) and i18n keys for US2 in `PromotionMetrics.java`, `SourceFetcher.java`, `Messages.properties`

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Protected folders require a second person's approval (Priority: P2)

**Goal**: Protected flag makes all import/pull entry points create a promotion request approved by a different Configure holder.

**Independent Test**: Mark folder protected; import as X → request open, nothing changed; X cannot approve; Y approves → applied; linked-source content change forces re-approval; expiry works.

### Tests for User Story 3

- [X] T043 [P] [US3] Integration test for all entry points (UI, HTTP `apply=true`, pull, handoff stage+apply, CLI) creating a request in protected folder or descendants, and mixed bundle into unprotected parent becoming a request (SC-006) in `test/src/test/java/jenkins/promotion/ProtectedFolderTest.java`
- [X] T044 [P] [US3] Integration test for request lifecycle: requester cannot approve, approver applies and both are recorded, linked-source digest mismatch returns to OPEN with new preview, refresh clears approval, expiry, approver losing Configure in `test/src/test/java/jenkins/promotion/PromotionRequestLifecycleTest.java`

### Implementation for User Story 3

- [X] T045 [US3] Implement protected flag in per-folder `promotion.xml` with `data-model.md ProtectedFlag.protectedFolder`, `ProtectedFlag.changedBy`, `ProtectedFlag.changedAt` and effective-protection ancestor walk in `core/src/main/java/jenkins/promotion/link/ProtectionSettings.java` (shares file with T034; reuse its XmlFile holder)
- [X] T046 [P] [US3] Implement `PromotionRequest` with `data-model.md PromotionRequest.id`, `PromotionRequest.destination`, `PromotionRequest.source`, `PromotionRequest.itemPaths`, `PromotionRequest.requester`, `PromotionRequest.approver`, `PromotionRequest.reviewedDigests`, `PromotionRequest.preview`, `PromotionRequest.state`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt`, `PromotionRequest.decidedAt`, `PromotionRequest.failureReason`, and `PromotionRequestStore` (`jenkins.promotion/requests/<id>.xml`; uploaded bundle kept until terminal state) in `core/src/main/java/jenkins/promotion/request/PromotionRequest.java`, `PromotionRequestStore.java`
- [X] T047 [US3] Implement `RequestLifecycle` (open→approved→applying→applied|failed|expired; approver ≠ requester and Configure check; linked re-fetch and digest comparison, APPLYING→OPEN on mismatch; refresh clears approval) and expiry `AsyncPeriodicWork` using `PromotionConfiguration.requestExpiryDays` in `core/src/main/java/jenkins/promotion/request/RequestLifecycle.java`, `RequestExpiry.java` (depends on T046, T015, T037)
- [X] T048 [US3] Update `PromotionService.submit()` to route to a request whenever any destination path is protected, including preview-and-apply, returning `REQUEST_CREATED` in `core/src/main/java/jenkins/promotion/PromotionService.java` (depends on T045, T047)
- [X] T049 [US3] Implement protect toggle (`<folder>/promotion/protect`, Configure) and request endpoints (`<folder>/promotion/requests`, `<id>/approve`, `<id>/refresh`) in `core/src/main/java/jenkins/promotion/ui/ProtectAction.java` and `RequestsAction.java`
- [X] T050 [P] [US3] Create views: protect checkbox, requests list/detail with preview, approve and refresh buttons in `core/src/main/resources/jenkins/promotion/ui/{ProtectAction,RequestsAction}/*.jelly`
- [X] T051 [P] [US3] Implement CLI `ListPromotionRequestsCommand` and `ApprovePromotionRequestCommand` per `contracts/cli.md` in `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `ApprovePromotionRequestCommand.java`
- [X] T052 [P] [US3] CLI test for list/approve (requester refused, exit codes 3/4/1) in `test/src/test/java/hudson/cli/PromotionRequestCommandTest.java`
- [X] T053 [US3] Add request metrics and `PromotionListener` notification with approver on applied requests; i18n keys for US3 in `PromotionMetrics.java`, `RequestLifecycle.java`, `Messages.properties`

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Promote from the dev side with "Promote to…" (Priority: P2)

**Goal**: Browser handoff stages an unapplied preview on the target for the signed-in user.

**Independent Test**: Trigger Promote to… on source; target preview opens for the user; nothing applied until a crumb-protected Apply on the target.

### Tests for User Story 4

- [X] T054 [P] [US4] Integration test: authenticated handoff stages only and is visible only to that user; anonymous handoff redirects to login and preserves request; cross-site POST without crumb cannot apply; apply attributed to user; passphrase supplied on target; size/rate limits in `test/src/test/java/jenkins/promotion/HandoffTest.java`

### Implementation for User Story 4

- [X] T055 [US4] Implement `/promotion/receive` handoff endpoint (authenticated stage-only, short-lived server-side holder for login redirect, rate/size limits, no Referer/Origin trust; redirects to staged preview) in `core/src/main/java/jenkins/promotion/ui/ReceiveAction.java` (depends on T018)
- [X] T056 [US4] Implement `PromoteToAction` (target selection, builds bundle and renders auto-submitting form POST to the target's `/promotion/receive`) in `core/src/main/java/jenkins/promotion/ui/PromoteToAction.java` and view `core/src/main/resources/jenkins/promotion/ui/PromoteToAction/index.jelly` (depends on T008)
- [X] T057 [US4] Add passphrase prompt on staged preview for handoff bundles and i18n keys in `core/src/main/resources/jenkins/promotion/ui/ImportAction/staged.jelly` and `Messages.properties`

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Scripted import and promotion (Priority: P3)

**Goal**: API-token and CLI access for export, import, inspect.

**Independent Test**: `apply=true` import with a token into an unprotected folder gives per-item outcomes and history naming the token's user; protected folder yields a request; `bundle-inspect` prints manifest and secrets.

### Tests for User Story 5

- [X] T058 [P] [US5] CLI tests for `export-bundle`, `import-bundle` (`-apply`, protected folder → request), `bundle-inspect` (`-json`, passphrase file/stdin only) in `test/src/test/java/hudson/cli/BundleCommandTest.java`
- [X] T059 [P] [US5] HTTP API token test for import `apply=true` outcome JSON and history attribution in `test/src/test/java/jenkins/promotion/ScriptedImportTest.java`

### Implementation for User Story 5

- [X] T060 [P] [US5] Implement `ExportBundleCommand` in `core/src/main/java/hudson/cli/ExportBundleCommand.java` (omitted items on stderr)
- [X] T061 [P] [US5] Implement `ImportBundleCommand` in `core/src/main/java/hudson/cli/ImportBundleCommand.java` (empty FOLDER = root for admins; prints preview rows; says whether applied or request opened)
- [X] T062 [P] [US5] Implement `BundleInspectCommand` (manifest, paths, decrypted secrets section as JSON with passphrase) in `core/src/main/java/hudson/cli/BundleInspectCommand.java`
- [X] T063 [US5] Add CLI help resources and i18n for the five commands in `core/src/main/resources/hudson/cli/*Command/help.properties` (or the repository's existing CLI message location) and confirm the HTTP `apply=true` JSON shape matches `contracts/http-api.md`

**Checkpoint**: US1–US5 independently functional

---

## Phase 8: User Story 6 - Promotion history and audit (Priority: P3)

**Goal**: Per-item history with split visibility and audit extension point.

**Independent Test**: Apply an import; history page shows who/when/source to Item/Read users and diff/manifest only to ExtendedRead.

### Tests for User Story 6

- [X] T064 [P] [US6] Integration test for history entries (importer, source label, approver for requests), Read vs ExtendedRead visibility, API-token attribution (SC-009), and `PromotionListener` notification (failures in listeners ignored) in `test/src/test/java/jenkins/promotion/PromotionHistoryTest.java`

### Implementation for User Story 6

- [X] T065 [US6] Implement `PromotionHistoryAction` (`<item>/promotion/history`, Item/Read; details gated by Item/EXTENDED_READ) in `core/src/main/java/jenkins/promotion/ui/PromotionHistoryAction.java` and views `core/src/main/resources/jenkins/promotion/ui/PromotionHistoryAction/index.jelly`
- [X] T066 [US6] Ensure `ImportApplier` records `PromotionHistoryEntry.approver` and `PromotionHistoryEntry.requestId` for request-applied imports and the importer is always a known user, in `core/src/main/java/jenkins/promotion/apply/ImportApplier.java`
- [X] T067 [US6] Make `PromotionListener` dispatch catch-and-log listener failures in `core/src/main/java/jenkins/promotion/PromotionService.java`

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T068 [P] Write documentation pages "Promoting jobs between controllers", "Bundle format reference" (mirroring `contracts/bundle-format.md`), "Migrating from Job Import plugin" in `docs/promoting-jobs-between-controllers.adoc`, `docs/bundle-format-reference.adoc`, `docs/migrating-from-job-import-plugin.adoc` (adjust extension to the repo's docs convention)
- [X] T069 [P] Verify all state-changing endpoints are `@RequirePOST` and permission-checked, action visibility follows FR-032, and no secret/passphrase appears in logs, history, requests or staged data (grep + review) across `core/src/main/java/jenkins/promotion/`
- [X] T070 [P] Add remaining unit tests for `PreviewBuilder`, `ImportApplier` snapshot/restore, `RequestLifecycle` transitions in `core/src/test/java/jenkins/promotion/`
- [X] T071 Run Spotless/formatting and `mvn -pl core,test -am test -Dtest='jenkins.promotion.**,*BundleCommandTest,*PromotionRequestCommandTest'` and fix failures
- [X] T072 Run the manual scenarios in `specs/001-job-bundle-promotion/quickstart.md` and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks all stories) → **User Stories (3–8)** → **Polish (9)**

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies. MVP.
- **US2 (P1)**: after Foundational; reuses staging/preview/apply, independent of US1 UI (shares `ImportAction` staged view T028 for display).
- **US3 (P2)**: after Foundational; request apply for linked sources uses US2's `SourceFetcher` (T037), so schedule after US2 or stub for uploaded-only first.
- **US4 (P2)**: after Foundational; uses staged view from US1 (T028).
- **US5 (P3)**: after Foundational; CLI request-related behaviour needs US3 for protected-folder cases.
- **US6 (P3)**: after Foundational; history store exists (T014); request approver fields need US3.

### Within Each Story

- Tests first (must fail), then models, services, endpoints, views, integration.

### Parallel Opportunities

- Foundational: T004–T007, T010–T012, T014, T016 in parallel; T019 alongside.
- Per story, all `[P]` tests together; models marked `[P]` together.
- After Foundational, US1 and US2 can proceed in parallel; US3/US4 next in parallel.

## Parallel Example: User Story 1

```bash
Task: "T020 Round-trip integration test in test/src/test/java/jenkins/promotion/ExportImportRoundTripTest.java"
Task: "T022 Permission matrix test in test/src/test/java/jenkins/promotion/PermissionMatrixTest.java"
Task: "T027 Export dialog view in core/src/main/resources/jenkins/promotion/ui/ExportAction/"
Task: "T028 Import/preview views in core/src/main/resources/jenkins/promotion/ui/ImportAction/"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → 2. Phase 2 Foundational → 3. Phase 3 US1 → 4. **Stop and validate** with the quickstart scenarios 1–3.

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (headline pull flow) → US3 (approval) → US4 (handoff) → US5 (automation) → US6 (audit) → Polish.
2. Each story adds value without breaking earlier ones; re-run prior story tests at each checkpoint.

## Notes

- `[P]` = different files, no dependency on incomplete tasks. T045 and T034 share the per-folder `promotion.xml` holder, so T045 is therefore sequential after T034.
- Constrained fields are cited as `data-model.md Entity.field`; their canonical rules live only in `data-model.md`.
- Commit after each task or logical group.

## Implementation Notes (recorded during /speckit-implement)

- **T071 result**: `mvn -pl war -am install -DskipTests` (Checkstyle, SpotBugs, yarn lint/Prettier) passes; Spotless check passes; 31 core unit tests and 54 `JenkinsRule`/CLI tests in `jenkins.promotion.*`, `BundleCommandTest`, `PromotionRequestCommandTest` pass.
- **T072**: no browser/second-controller session was available, so quickstart scenarios 1-8 were covered by the automated tests instead (1-2: `ExportImportRoundTripTest`; 3: `AtomicApplyTest`; 4: `LinkedPullTest`/`SourceFetcherTest` (a controller linked to itself); 5: `ProtectedFolderTest`/`PromotionRequestLifecycleTest`; 6: `HandoffTest`; 7: `BundleCommandTest`/`ScriptedImportTest`; 8: `PromotionHistoryTest`). Not exercised: a real second controller and visual rendering of the Jelly views.
- **Deviations**: item-level URLs hang off one `PromotionAction` hub (`<item>/promotion/`) with `export`/`import` POST handlers and `staged/<id>`; the staged preview view is `ui/StagedImportPage/index.jelly` rather than `ImportAction/staged.jelly`; the preview diff is a unified-style masked diff rather than side by side; CLI exit codes follow `CLICommand`'s real mapping (400→3, 404→4, 409→5, 403→6); `-passphrase-file` reads a controller-local file and requires Administer, `-passphrase-stdin` is available to everyone; uploaded-bundle requests keep secrets by re-wrapping them to the controller's instance-identity key so no passphrase is stored; handoff is capped at 20 MB.
