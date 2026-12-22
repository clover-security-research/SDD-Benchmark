---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's gate G-4 ("automated tests for every change", PR template), research R20 and quickstart §1 require unit, functional, two-controller, restart and security tests. Within each story, tests are written first and must fail before implementation.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5, as numbered in spec.md)
- Every task names the exact file path(s)

## Path Conventions

Existing Maven multi-module repository (plan.md "Project Structure"):

- Production Java: `core/src/main/java/jenkins/promotion/**`
- Jelly views, `Messages.properties`, help files: `core/src/main/resources/jenkins/promotion/**`
- Page JavaScript and SCSS: `src/main/js/pages/promotion/`, webpack entry in `webpack.config.js`
- Unit tests (JUnit 5): `core/src/test/java/jenkins/promotion/**`
- Functional tests (`JenkinsRule`, `RealJenkinsRule`, `JenkinsSessionRule`): `test/src/test/java/jenkins/promotion/**`

Citations such as `data-model.md` `BundleManifest.formatVersion` point to the canonical field definition and its rules; implement the rule given there. Error codes come from the contracts files named in each task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, i18n, front-end entry point and shared test fixtures

- [X] T001 Create the package skeleton with a `package-info.java` (Javadoc describing the concern, `@Restricted(NoExternalUse.class)` is applied per class, not per package) in `core/src/main/java/jenkins/promotion/package-info.java` and in each sub-package `bundle/`, `crypto/`, `importing/`, `folder/`, `link/`, `source/`, `request/`, `history/`, `diff/`, `cli/` under `core/src/main/java/jenkins/promotion/`
- [X] T002 [P] Create `core/src/main/resources/jenkins/promotion/Messages.properties` with a localised message key for every error code and failure category listed in `contracts/http-api.md` (§2, §3, §4, §5, §7), `contracts/source-protocol.md` §2, `contracts/bundle-format.md` and `contracts/cli.md`, plus UI labels "Export bundle", "Import bundle", "Promote from…", "Promote to…", "Promotion history", "Promotion requests"
- [X] T003 [P] Add the `"pages/promotion"` entry to `webpack.config.js` (same pattern as `pages/dashboard`) and create empty modules `src/main/js/pages/promotion/index.js` and `src/main/js/pages/promotion/promotion.scss` (no inline scripts, CSP-safe per research R18)
- [X] T004 [P] Create unit-test fixture builder `core/src/test/java/jenkins/promotion/BundleFixtures.java` that generates in-memory ZIPs: a valid one-job bundle, zip-slip (`items/../../x/config.xml`), backslash and drive-letter names, a symlink entry (`externalAttributes` mode `0120000`), a compression bomb (> 10× inflated), and a 10,001-entry bundle (FR-008, research R12)
- [X] T005 [P] Create functional-test support `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`: helpers to build `MockFolder` trees, configure `MockAuthorizationStrategy` users (`alice`, `dana`, `lee`, read-only and extended-read users), create a freestyle job with a password parameter default, obtain API tokens, and add loopback to `PromotionConfiguration.allowedPrivateDestinations` for two-controller tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, identity, crypto, bundle read/write, diff, fingerprint, folder settings storage, the folder action shell and the listener extension point. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundation (write first, must fail) ⚠️

- [X] T006 [P] Unit test `core/src/test/java/jenkins/promotion/crypto/PassphraseCipherTest.java`: round trip; wrong passphrase gives `WRONG_PASSPHRASE`; passphrase < 12 characters refused; AAD bound to manifest bytes (swapping manifests fails); iteration count below the minimum rejected on read
- [X] T007 [P] Unit test `core/src/test/java/jenkins/promotion/crypto/IdentityCipherTest.java`: round trip to an RSA key pair; another controller's key gives `BUNDLE_NOT_FOR_THIS_CONTROLLER`; tampered ciphertext gives `BUNDLE_TAMPERED`
- [X] T008 [P] Unit test `core/src/test/java/jenkins/promotion/crypto/BundleSignerTest.java`: signs and verifies canonical sorted `digests`; a modified entry or digest fails; signer fingerprint reported
- [X] T009 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/BundleReaderTest.java` using `BundleFixtures`: every rejection in `contracts/bundle-format.md` §2 gives `BUNDLE_PATH_REJECTED`; size, entry-count and inflated limits give `BUNDLE_TOO_LARGE`, `BUNDLE_TOO_MANY_ENTRIES`, `BUNDLE_EXPANDS_TOO_LARGE`; `formatVersion` 2 gives `BUNDLE_UNSUPPORTED_VERSION`; manifest/entry mismatch and bad `sha256` give `BUNDLE_INVALID`; memory use stays bounded (streamed read)
- [X] T010 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/SecretPlaceholdersTest.java`: secrets matching `Secret.ENCRYPTED_VALUE_PATTERN` are replaced with `{bundle-secret:NNNN}` and restored; omitted secrets become `{bundle-secret-omitted:NNNN}`; placeholders never match the pattern; a placeholder without a key or `omitted[]` entry gives `BUNDLE_INVALID`
- [X] T011 [P] Unit test `core/src/test/java/jenkins/promotion/diff/LineDiffTest.java`: Myers diff correctness, masking of secret values as `••••`, 20,000-line cap with "diff too large" fallback
- [X] T012 [P] Unit test `core/src/test/java/jenkins/promotion/crypto/ContentFingerprintTest.java`: stable under re-encryption of secrets, changes when any config or secret changes, independent of entry order, does not equal a plain SHA-256 of any secret

### Implementation for Foundation

- [X] T013 Implement `PromotionConfiguration` (`GlobalConfiguration`, Security category, `@Extension`, `@Symbol("promotion")`) with fields `data-model.md` `PromotionConfiguration.maxBundleBytes`, `PromotionConfiguration.stagingRetention`, `PromotionConfiguration.requestExpiry`, `PromotionConfiguration.historyMaxEntries` and `PromotionConfiguration.allowedPrivateDestinations` (defaults and ranges as defined there; form validation `doCheck*` methods) in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java`, with its view `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly` and help files `help-*.html`
- [X] T014 [P] Implement `PromotionStatistics` (`AtomicLong` counters and preview-to-apply count/sum/max per `data-model.md` §14, public getters, in memory only) in `core/src/main/java/jenkins/promotion/PromotionStatistics.java`
- [X] T015 [P] Implement `PromotionOrigin` (immutable; `UPLOAD(fileSha256, fileName)`, `PULL(linkName, sourceFingerprint)`, `HANDOFF(linkName, sourceFingerprint, sourceUser)` as in `data-model.md` `StagedImport.origin`; XStream-friendly; `@since TODO`) in `core/src/main/java/jenkins/promotion/PromotionOrigin.java`
- [X] T016 [P] Implement `PromotionListener` and immutable `PromotionEvent` exactly as in `contracts/extension-points.md` (`@since TODO`, `all()`, notification via `jenkins.util.Listeners.notify`, static `fire*` helpers, no secrets or config content in events) in `core/src/main/java/jenkins/promotion/PromotionListener.java` and `core/src/main/java/jenkins/promotion/PromotionEvent.java`
- [X] T017 Implement `ControllerIdentity` (wraps `InstanceIdentityProvider.RSA`, exposes key pair, public key PEM/base64, `KeyUtils.fingerprint`, `isAvailable()` returning false when the identity is missing per research R7) in `core/src/main/java/jenkins/promotion/crypto/ControllerIdentity.java`
- [X] T018 [P] Implement `PassphraseCipher` (PBKDF2WithHmacSHA256, 16-byte salt, AES/GCM/NoPadding, 12-byte IV, 128-bit tag, AAD = SHA-256 of manifest bytes; passphrase as `char[]` wiped after use; 14-character minimum in FIPS mode) honouring `data-model.md` `SecretsEnvelope.kdf.salt`, `SecretsEnvelope.kdf.iterations`, `SecretsEnvelope.iv` and `SecretsEnvelope.ciphertext` in `core/src/main/java/jenkins/promotion/crypto/PassphraseCipher.java`
- [X] T019 [P] Implement `IdentityCipher` (random AES-256 key, AES-GCM with the same AAD rule, key wrapped with `RSA/ECB/OAEPWithSHA-256AndMGF1Padding`) honouring `data-model.md` `SecretsEnvelope.recipient` and `SecretsEnvelope.wrappedKey` in `core/src/main/java/jenkins/promotion/crypto/IdentityCipher.java`
- [X] T020 [P] Implement `ContentFingerprint` (SHA-256 over sorted `(path, sha256(configWithPlaceholders))` then sorted `(secretId, HMAC-SHA256(HMACConfidentialKey("jenkins.promotion.request"), plaintext))`) per `data-model.md` `PromotionRequest.contentFingerprint` in `core/src/main/java/jenkins/promotion/crypto/ContentFingerprint.java`
- [X] T021 Implement `BundleSigner` (`SHA256withRSA` over canonical sorted JSON of entry digests; sign with `ControllerIdentity`; verify against a given public key) per `data-model.md` `BundleSignature.signer`, `BundleSignature.alg`, `BundleSignature.digests` and `BundleSignature.value` in `core/src/main/java/jenkins/promotion/crypto/BundleSigner.java`
- [X] T022 [P] Implement `BundlePaths` (entry name ↔ item path, allowed-name regex from research R12, rejection of `\`, `:`, leading `/`, `.`/`..`, NUL, symlink mode; segment checks with `Jenkins.checkGoodName` and the target's `ProjectNamingStrategy`; `Path.normalize().startsWith(stagingDir)` guard) enforcing `data-model.md` `ManifestItem.path` and `ManifestItem.entry` in `core/src/main/java/jenkins/promotion/bundle/BundlePaths.java`
- [X] T023 [P] Implement `BundleManifest` and `ManifestItem` (JSON read/write with the JSON library already in core, field order from `contracts/bundle-format.md` §3) enforcing `data-model.md` `BundleManifest.formatVersion`, `BundleManifest.bundleId`, `BundleManifest.kind`, `BundleManifest.source.rootUrl`, `BundleManifest.source.fingerprint`, `BundleManifest.items`, `BundleManifest.plugins`, `BundleManifest.secretsIncluded`, `BundleManifest.recipient`, `ManifestItem.type`, `ManifestItem.isFolder`, `ManifestItem.secrets` and `ManifestItem.sha256` in `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java` and `core/src/main/java/jenkins/promotion/bundle/ManifestItem.java`
- [X] T024 [P] Implement `SecretsEnvelope` (`secrets.json` model; dispatches to `PassphraseCipher` or `IdentityCipher`; maps GCM failures to `WRONG_PASSPHRASE` / `BUNDLE_TAMPERED` / `BUNDLE_NOT_FOR_THIS_CONTROLLER`) enforcing `data-model.md` `SecretsEnvelope.scheme` and `SecretsEnvelope.omitted` in `core/src/main/java/jenkins/promotion/bundle/SecretsEnvelope.java`
- [X] T025 Implement `SecretPlaceholders` (detect with the same rule as `jenkins.security.ExtendedReadSecretRedaction`: text matching `Secret.ENCRYPTED_VALUE_PATTERN` with `Secret.decrypt != null`; substitute to placeholders on export and back to `Secret` ciphertext of the target on import; omitted-secret handling for research R4) in `core/src/main/java/jenkins/promotion/bundle/SecretPlaceholders.java`
- [X] T026 Implement streaming `BundleWriter` (writes `manifest.json`, `items/**/config.xml`, `secrets.json`, optional `signature.json` to an `OutputStream`; one item's XML in memory at a time; serialises with `Items.XSTREAM2.toXMLUTF8`; computes per-entry `sha256` and the plugin union) per `data-model.md` `Bundle.entries`, `Bundle.manifest`, `Bundle.itemConfigs`, `Bundle.secrets` and `Bundle.signature` in `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java`
- [X] T027 Implement streaming `BundleReader` (copies the upload to a target file while enforcing `PromotionConfiguration.maxBundleBytes`, then the 10,000 entry cap, then per-entry and total inflated bytes ≤ 10×; validates every name with `BundlePaths`; one-to-one manifest/entry match; digest check; optional signature check with `BundleSigner`) per `data-model.md` `Bundle.entries` and `ManifestItem.sha256`, with errors from `contracts/bundle-format.md`, in `core/src/main/java/jenkins/promotion/bundle/BundleReader.java`
- [X] T028 [P] Implement `LineDiff` (Myers line diff, side-by-side rows, masking of secret values and placeholders as `••••`, 20,000-line cap per side) in `core/src/main/java/jenkins/promotion/diff/LineDiff.java`
- [X] T029 Implement `PromotionFolderSettings` and `SourceLink` (XmlFile at `<folder rootDir>/promotion.xml`, root at `$JENKINS_HOME/promotion/root.xml`; `forGroup(ItemGroup)` lookup; `isProtected(fullName)` checks the item and every ancestor; `SaveableListener.fireOnChange` on save; package-private writers so only `PromotionFolderAction` can write) with fields `data-model.md` `PromotionFolderSettings.protectedFolder`, `PromotionFolderSettings.sources`, `PromotionFolderSettings.protectedChangedBy` / `At`, `SourceLink.name`, `SourceLink.rootUrl`, `SourceLink.fingerprint`, `SourceLink.publicKey`, `SourceLink.state` and `SourceLink.addedBy` / `addedAt` in `core/src/main/java/jenkins/promotion/folder/PromotionFolderSettings.java` and `core/src/main/java/jenkins/promotion/folder/SourceLink.java`
- [X] T030 Implement the `PromotionFolderAction` shell (URL `promotion`; `getDynamic` routing for `staged`, `sources`, `from`, `handoff`, `requests`; shared helpers that refuse any request carrying `passphrase` in the query string with `400 PASSPHRASE_IN_URL` and render errors as `{"error","message","details"}` JSON or HTML) and `PromotionFolderActionFactory` (`TransientActionFactory` for `ModifiableTopLevelItemGroup` items, contributing only when the user holds Item/Create, Item/Configure or Item/Read per FR-037) plus a root-level `@Extension` `RootAction` for `/promotion/` that requires Overall/Administer, in `core/src/main/java/jenkins/promotion/folder/PromotionFolderAction.java` and `core/src/main/java/jenkins/promotion/folder/PromotionFolderActionFactory.java`

**Checkpoint**: `mvn -pl core test -Dtest='jenkins.promotion.**.*Test'` passes for T006–T012. User story work can begin.

---

## Phase 3: User Story 1 - Export and import a bundle with its secrets (Priority: P1) 🎯 MVP

**Goal**: Export a job or folder as a passphrase-protected bundle; upload it into a folder, preview create/update/unchanged rows with masked diffs and reference checks, and apply all-or-nothing, keeping builds, build numbers and workspaces.

**Independent Test**: spec.md Story 1 "Independent Test": export folder with two jobs (one with a password default) from controller A, import into an empty folder on B and apply; change one job, re-export and re-import; the row shows **update**, builds and next build number are kept, and the password default works.

### Tests for User Story 1 (write first, must fail) ⚠️

- [X] T031 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/ExportImportTest.java`: Story 1 scenarios 1 (manifest contents, no plaintext secret), 2 (ExtendedRead-only export omits secrets, header `X-Jenkins-Bundle-Secrets: NONE`, UI notice), 3 (hidden nested items left out without revealing names), 5 (update keeps builds #1–#57, next build #58, workspace untouched), 7 (wrong passphrase stops before preview, nothing staged) and 8 (API token, `apply=true`, JSON `result.status`); passphrase < 12 characters refused; root import requires Overall/Administer
- [X] T032 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/PreviewTest.java`: Story 1 scenario 4 (rows create/update/unchanged, masked diff, nothing changes before Apply) and edge cases: missing plugin blocks (`MISSING_PLUGIN`), older plugin warns, type conflict blocks, no permission to update blocks without existence oracle, label matching no node warns, `CREDENTIALS_UNCHECKED` without a resolver and `MISSING_CREDENTIAL` with a `@TestExtension` `CredentialsIdResolver`, view changes need View permissions (`ViewChangeGuard`)
- [X] T033 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/ApplyAtomicityTest.java`: Story 1 scenario 6 (fourth of five items fails, none created or changed, failing item and reason reported) and concurrent applies on the same item give `409 ITEM_BUSY` and never interleave; staged imports deleted after apply, cancel and retention; only owner or admin can see a stage (404 otherwise)
- [X] T034 [P] [US1] Restart test `test/src/test/java/jenkins/promotion/PromotionCrashRecoveryTest.java` using `JenkinsSessionRule` and the apply fault-injection hook: after an injected failure mid-apply and restart, updated items have their pre-import config, created items are gone, history shows `FAILED`
- [X] T035 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/CliTest.java`: `export-bundle`, `import-bundle` (dry run stages nothing; `--apply` exit codes `0`/`4`/`5`/`7`/`1`), `bundle-inspect` (masked by default, plaintext only with `--passphrase-stdin --show-secrets`), `--passphrase-stdin` first-line convention per `contracts/cli.md`
- [X] T036 [P] [US1] Security test `test/src/test/java/jenkins/promotion/security/SecretExposureTest.java`: no secret in bundle entries, staging files, diffs, JSON responses or logs; ExtendedRead-only exporter never receives secrets (SC-005)
- [X] T037 [P] [US1] Security test `test/src/test/java/jenkins/promotion/security/PermissionParityTest.java`: create needs Item/Create on the direct parent, update needs Item/Configure on the item, view changes need View permissions, checks run for the user pressing Apply (FR-010, SC-005)
- [X] T038 [P] [US1] Security test `test/src/test/java/jenkins/promotion/security/CsrfTest.java`: a session-authenticated POST to `<folder>/promotion/import` and `…/staged/<id>/apply` without a crumb returns 403 and stages nothing; `apply=true` from a browser session is ignored; `passphrase` in the query string gives `400 PASSPHRASE_IN_URL`

### Implementation for User Story 1

- [X] T039 [P] [US1] Implement `PreviewRow`, `BlockingReason` and `Warning` value types with fields `data-model.md` `PreviewRow.sourcePath` / `destinationPath`, `PreviewRow.action`, `PreviewRow.blocking`, `PreviewRow.warnings` and `PreviewRow.diff` (diff shown only to users with Item/ExtendedRead on the existing item, always for creates) in `core/src/main/java/jenkins/promotion/importing/PreviewRow.java`
- [X] T040 [P] [US1] Implement `ImportPreview` with `data-model.md` `ImportPreview.rows`, `ImportPreview.requiresRequest`, `ImportPreview.protectedFolders` and `ImportPreview.applicable` (computed from rows), plus JSON export in the `contracts/http-api.md` §2 shape (`@ExportedBean`) in `core/src/main/java/jenkins/promotion/importing/ImportPreview.java`
- [X] T041 [P] [US1] Implement public extension points `BundleReferenceInspector` (with `InspectionContext` and `PreviewRowBuilder`), `CredentialsIdResolver` and `BundleImportGuard` exactly as in `contracts/extension-points.md` (`@since TODO`) in `core/src/main/java/jenkins/promotion/importing/BundleReferenceInspector.java`, `core/src/main/java/jenkins/promotion/importing/CredentialsIdResolver.java` and `core/src/main/java/jenkins/promotion/importing/BundleImportGuard.java`
- [X] T042 [P] [US1] Implement `PluginVersionInspector` (missing plugin → `MISSING_PLUGIN` blocking; older version → `PLUGIN_OLDER` warning, per spec Assumptions) in `core/src/main/java/jenkins/promotion/importing/PluginVersionInspector.java`
- [X] T043 [P] [US1] Implement `LabelExpressionInspector` (`<assignedNode>` matching no node and no cloud → `LABEL_MATCHES_NOTHING`) in `core/src/main/java/jenkins/promotion/importing/LabelExpressionInspector.java`
- [X] T044 [P] [US1] Implement `CredentialsIdInspector` (collects `credentialsId` values; `MISSING_CREDENTIAL(id)` via `CredentialsIdResolver`; `CREDENTIALS_UNCHECKED` when none installed) in `core/src/main/java/jenkins/promotion/importing/CredentialsIdInspector.java`
- [X] T045 [P] [US1] Implement `ViewChangeGuard` (`BundleImportGuard` requiring `View.CREATE`, `View.CONFIGURE`, `View.DELETE` for added, changed or removed folder views) in `core/src/main/java/jenkins/promotion/importing/ViewChangeGuard.java`
- [X] T046 [US1] Implement `StagedImport` and `StagingStore` (directory `$JENKINS_HOME/promotion/staging/<id>/` holding `bundle.zip`, `stage.xml`, `preview.xml`, `secrets.bin`; secrets re-encrypted with `CryptoConfidentialKey("jenkins.promotion.staging")` so the passphrase is never kept; owner-or-admin access check returning 404 otherwise) with fields `data-model.md` `StagedImport.id`, `StagedImport.ownerId`, `StagedImport.destination`, `StagedImport.origin`, `StagedImport.itemPaths`, `StagedImport.contentFingerprint`, `StagedImport.preview`, `StagedImport.secretsBlob` and `StagedImport.createdAt` in `core/src/main/java/jenkins/promotion/importing/StagedImport.java` and `core/src/main/java/jenkins/promotion/importing/StagingStore.java`
- [X] T047 [P] [US1] Implement `StagingCleanup` (`AsyncPeriodicWork`, hourly; deletes stages older than `data-model.md` `PromotionConfiguration.stagingRetention`) in `core/src/main/java/jenkins/promotion/importing/StagingCleanup.java`
- [X] T048 [US1] Implement `PreviewService` (research R13 steps 1–4: resolve destination as SYSTEM then filter by discoverability; classify create/update/unchanged by canonical re-serialisation; type conflict; FR-010 permission checks via `BundleImportGuard`s; dry class resolution with `Items.XSTREAM2` for `UNLOADABLE`/`MISSING_PLUGIN`; redacted-current vs incoming diff with `LineDiff`; run all `BundleReferenceInspector`s) in `core/src/main/java/jenkins/promotion/importing/PreviewService.java`
- [X] T049 [P] [US1] Implement `PromotionApplyLock` (per-full-name `ReentrantLock`s in a `ConcurrentHashMap`; lock all touched paths sorted with `tryLock(30 s)`; timeout → `ITEM_BUSY`) in `core/src/main/java/jenkins/promotion/importing/PromotionApplyLock.java`
- [X] T050 [P] [US1] Implement `ApplyJournal` (`$JENKINS_HOME/promotion/journal/<importId>/journal.xml` and `backup/<n>.config.xml`) with fields `data-model.md` `ApplyJournal.importId`, `ApplyJournal.state`, `ApplyJournal.actingUserId`, `ApplyJournal.created` and `ApplyJournal.updated` and its transitions in `core/src/main/java/jenkins/promotion/importing/ApplyJournal.java`
- [X] T051 [P] [US1] Implement `PromotionHistory` and `PromotionHistoryEntry` storage (`<item rootDir>/promotion-history/index.xml`, `entry-<n>.xml`, `entry-<n>.diff.xml`; append and prune to `PromotionConfiguration.historyMaxEntries`; pending FAILED entries written by recovery are attached after `JOB_LOADED`) with fields `data-model.md` `PromotionHistoryEntry.n`, `PromotionHistoryEntry.kind`, `PromotionHistoryEntry.actingUserId`, `PromotionHistoryEntry.requesterId` / `approverId`, `PromotionHistoryEntry.origin`, `PromotionHistoryEntry.requestId`, `PromotionHistoryEntry.at`, `PromotionHistoryEntry.outcome` / `message`, `PromotionHistoryEntry.manifest` and `PromotionHistoryEntry.diffFile` in `core/src/main/java/jenkins/promotion/history/PromotionHistory.java` and `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java`
- [X] T052 [US1] Implement `ApplyService` (re-run preview and permission checks; refuse if not `applicable`; take locks; write journal; apply parents first with `createProjectFromXML` / `updateByXml` under `ACL.as2(actingUser)` after restoring secrets with `SecretPlaceholders`; on failure roll back in reverse under SYSTEM; on success write history entries, commit and delete journal; update `PromotionStatistics`; fire `PromotionListener` `onApplied`/`onFailed` after commit or rollback; `@Restricted(NoExternalUse)` static fault-injection point and `jenkins.promotion.testing.slowApplyMillis` for tests; FINE logging without secrets) in `core/src/main/java/jenkins/promotion/importing/ApplyService.java`
- [X] T053 [US1] Implement `JournalRecovery` (`@Initializer(after = PLUGINS_STARTED, before = JOB_LOADED)`: for journals in `APPLYING`, restore backups on disk, delete created item directories, mark `ROLLED_BACK`, queue `FAILED` history entries) in `core/src/main/java/jenkins/promotion/importing/JournalRecovery.java`
- [X] T054 [US1] Implement `BundleExportAction` and its `TransientActionFactory<AbstractItem>` (action `bundle` for users with Item/ExtendedRead; `GET bundle/` form, `@RequirePOST doExport` per `contracts/http-api.md` §1: visible descendants only, secrets only for items with Item/Configure and per-item `ManifestItem.secrets` flags, passphrase from body only, `X-Jenkins-Bundle-Secrets` header, signed when identity is available, streamed response, `bundlesExported` counter) in `core/src/main/java/jenkins/promotion/bundle/BundleExportAction.java`
- [X] T055 [P] [US1] Create the export page with passphrase field, include-secrets toggle and "secrets will be left out" notice in `core/src/main/resources/jenkins/promotion/bundle/BundleExportAction/index.jelly` (+ `index.properties`)
- [X] T056 [US1] Implement import and staged endpoints in `PromotionFolderAction`: `@RequirePOST doImport` (multipart via `StaplerRequest2.getFileItem2`, `BundleReader` → decrypt → `StagingStore` → `PreviewService`; browser 303 to `staged/<id>/`; API JSON; `apply=true` honoured only for API-token requests) and a `StagedImportAction` web object for `staged/<id>/` (`index`, `api/json`, `diff/<row>` with Item/ExtendedRead check, `@RequirePOST doApply`, `@RequirePOST doCancel`) returning results per `contracts/http-api.md` §2–§3 in `core/src/main/java/jenkins/promotion/folder/PromotionFolderAction.java` and `core/src/main/java/jenkins/promotion/folder/StagedImportAction.java`
- [X] T057 [P] [US1] Create the import upload page and staged preview pages (rows, blocking reasons, warnings, side-by-side masked diff, disabled Apply when not applicable) in `core/src/main/resources/jenkins/promotion/folder/PromotionFolderAction/import.jelly`, `core/src/main/resources/jenkins/promotion/folder/StagedImportAction/index.jelly` and `core/src/main/resources/jenkins/promotion/folder/StagedImportAction/diff.jelly`
- [X] T058 [P] [US1] Implement diff expand/collapse toggles and styling in `src/main/js/pages/promotion/index.js` and `src/main/js/pages/promotion/promotion.scss`
- [X] T059 [P] [US1] Implement `ExportBundleCommand` (`export-bundle ITEM… [--no-secrets] [--passphrase-stdin]`, siblings check, stdout bundle, `secrets:` on stderr) per `contracts/cli.md` in `core/src/main/java/jenkins/promotion/cli/ExportBundleCommand.java`
- [X] T060 [P] [US1] Implement `ImportBundleCommand` (`import-bundle FOLDER [--apply] [--passphrase-stdin] [--format json|text]`; dry run stages nothing; exit codes per `contracts/cli.md`) in `core/src/main/java/jenkins/promotion/cli/ImportBundleCommand.java`
- [X] T061 [P] [US1] Implement `BundleInspectCommand` (`bundle-inspect [--passphrase-stdin] [--show-secrets] [--item PATH]`; Overall/Read; same limits as import; signature status; RSA-scheme bundles always masked) in `core/src/main/java/jenkins/promotion/cli/BundleInspectCommand.java`

**Checkpoint**: Story 1 is fully functional; T031–T038 pass. This is the MVP.

---

## Phase 4: User Story 2 - Promote from a linked source controller (pull) (Priority: P1)

**Goal**: Folder owners link a folder to a source controller; source admins accept the target and share specific folders; users with Item/Create pull items through the same preview and apply, with secrets encrypted to the target.

**Independent Test**: spec.md Story 2 "Independent Test": link `payments/` on B to source A, accept B on A sharing `payments/`, pull `payments/settlement-batch`, check preview, that B's existing build #412 is kept, and that a changed secret works.

**Depends on**: US1 preview/apply pipeline (T046–T056).

### Tests for User Story 2 (write first, must fail) ⚠️

- [X] T062 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/link/AddressPolicyTest.java`: loopback, link-local, `169.254.169.254`, any-local, multicast, `fd00:ec2::254`, metadata host names refused; allowlist hosts and CIDRs override; failure categories mapped correctly
- [X] T063 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/link/SignedRequestVerifierTest.java`: each refusal in `contracts/source-protocol.md` §2 in order (`BAD_REQUEST`, `UNKNOWN_SIGNER`, `SIGNER_REVOKED`, `BAD_SIGNATURE`, `STALE_REQUEST` incl. future and pre-boot timestamps, `REPLAYED_REQUEST`, `WRONG_AUDIENCE`, `ITEM_NOT_SHARED`); request ID recorded only after signature verifies
- [X] T064 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/source/TrustedTargetsTest.java`: sharing rule from `data-model.md` §6 (exact match, descendant, `""` only with explicit flag, revoked target fails every check, evaluation on current full name)
- [X] T065 [P] [US2] Functional test `test/src/test/java/jenkins/promotion/FolderSettingsTest.java`: Story 2 scenarios 1–2 (add, confirm, test, remove sources need Item/Configure; both fingerprints shown; failure shows HTTP status and category only, never the body)
- [X] T066 [P] [US2] Two-controller test `test/src/test/java/jenkins/promotion/PullTwoControllersTest.java` with `RealJenkinsRule`: Story 2 scenarios 3–7 (accept target with shared folders; browse only shared items; pull goes through preview and apply, keeps build #412, secret works; unshared item gives `ITEM_NOT_SHARED`; source re-keyed gives `SOURCE_IDENTITY_CHANGED` and link becomes `IDENTITY_CHANGED`; revoked target fails at once)
- [X] T067 [P] [US2] Security test `test/src/test/java/jenkins/promotion/security/SsrfTest.java`: identity fetch refuses private addresses without allowlist, follows only same-host same-scheme redirects (≤ 3), refuses HTTPS→HTTP, never echoes response bodies, uses `ProxyConfiguration`
- [X] T068 [P] [US2] Security test `test/src/test/java/jenkins/promotion/security/SignedRequestTest.java`: end-to-end unsigned, replayed, edited-body, wrong-audience and stale requests to `/promotion-source/tree` and `/pull` return 403 with no item data

### Implementation for User Story 2

- [X] T069 [P] [US2] Implement `FetchFailure` (categories from `contracts/http-api.md` §4 with HTTP status, no body) and `AddressPolicy` (address classification and allowlist from `data-model.md` `PromotionConfiguration.allowedPrivateDestinations`) in `core/src/main/java/jenkins/promotion/link/FetchFailure.java` and `core/src/main/java/jenkins/promotion/link/AddressPolicy.java`
- [X] T070 [US2] Implement `PromotionHttp` (`ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)`; manual redirects ≤ 3, same scheme and host only; `AddressPolicy` before each hop; timeouts 10 s connect, 30 s request, 10 min pull stream; maps exceptions to `FetchFailure`; Javadoc records the DNS-rebinding residual risk from research R10) in `core/src/main/java/jenkins/promotion/link/PromotionHttp.java`
- [X] T071 [P] [US2] Implement `SignedRequest` (JSON body `v`, `op`, `requestId`, `timestamp`, `target`, `audienceFingerprint`, `audienceUrl`, sorted `items`, optional `ticket`; `SHA256withRSA` over exact body bytes; headers `X-Jenkins-Promotion-Signature` and `X-Jenkins-Promotion-Signer`) per `contracts/source-protocol.md` §2 in `core/src/main/java/jenkins/promotion/link/SignedRequest.java`
- [X] T072 [P] [US2] Implement `ReplayCache` (`requestId → expiry`, 10-minute retention, boot-time cutoff of start − 5 min per `data-model.md` §14) in `core/src/main/java/jenkins/promotion/link/ReplayCache.java`
- [X] T073 [US2] Implement `TrustedTarget` and `TrustedTargets` (controller-wide XmlFile; unique name and fingerprint; public key checked against fingerprint; `isShared(target, fullName)` rule) with fields `data-model.md` `TrustedTarget.name`, `TrustedTarget.fingerprint`, `TrustedTarget.publicKey`, `TrustedTarget.rootUrl`, `TrustedTarget.sharedFolders`, `TrustedTarget.acceptedBy` / `acceptedAt` and `TrustedTarget.revoked` / `revokedBy` / `revokedAt` in `core/src/main/java/jenkins/promotion/source/TrustedTarget.java` and `core/src/main/java/jenkins/promotion/source/TrustedTargets.java`
- [X] T074 [US2] Implement `SignedRequestVerifier` (verification order and codes from `contracts/source-protocol.md` §2 using `TrustedTargets`, `ReplayCache` and `ControllerIdentity`; FINE log of code and signer, never body) in `core/src/main/java/jenkins/promotion/link/SignedRequestVerifier.java`
- [X] T075 [US2] Implement `PromotionSourceRootAction` (`/promotion-source/`: `GET identity` JSON or `503 IDENTITY_UNAVAILABLE`; `POST tree` listing shared items; `POST pull` streaming a `kind=PULL` bundle built as SYSTEM for shared items only, secrets encrypted with `IdentityCipher` to the signer, signed with `BundleSigner`, `404 SOURCE_ITEMS_MISSING` when items vanished, `pulls` counter) per `contracts/source-protocol.md` §1, §3, §4 in `core/src/main/java/jenkins/promotion/source/PromotionSourceRootAction.java`
- [X] T076 [P] [US2] Implement `PromotionSourceCrumbExclusion` limited to `POST /promotion-source/tree`, `/pull` and `/handoff` (no other paths) in `core/src/main/java/jenkins/promotion/source/PromotionSourceCrumbExclusion.java`
- [X] T077 [US2] Implement `PromotionManagementLink` (`/manage/promotion/`, Overall/Administer: list, `@RequirePOST` add (fingerprint must match fetched or pasted key; "share entire controller" checkbox off by default), update shared folders, revoke; `api/json` with statistics) per `contracts/http-api.md` §9 in `core/src/main/java/jenkins/promotion/source/PromotionManagementLink.java`
- [X] T078 [P] [US2] Create the management pages (trusted targets table, accept form showing this controller's fingerprint, revoke button, statistics card) in `core/src/main/resources/jenkins/promotion/source/PromotionManagementLink/index.jelly` and `core/src/main/resources/jenkins/promotion/source/PromotionManagementLink/add.jelly`
- [X] T079 [US2] Implement `SourceClient` (identity fetch with cross-check of `X-Instance-Identity`; signed `tree` and `pull` through `PromotionHttp`; verifies pulled bundle signer equals pinned `SourceLink.fingerprint`, else sets link state `IDENTITY_CHANGED` and fails `SOURCE_IDENTITY_CHANGED`; maps source 403 codes to user errors such as `ITEM_NOT_SHARED`, `SOURCE_LINK_REVOKED`) per `contracts/source-protocol.md` §6 in `core/src/main/java/jenkins/promotion/link/SourceClient.java`
- [X] T080 [US2] Add source-link endpoints to `PromotionFolderAction` (`GET promotion/` page data; `@RequirePOST` `sources/add`, `sources/<name>/confirm`, `sources/<name>/test`, `sources/<name>/remove`, all requiring Item/Configure; `SourceLink.rootUrl` normalisation and `SourceLink.name` validation; `UNCONFIRMED → ACTIVE` transition) per `contracts/http-api.md` §4 in `core/src/main/java/jenkins/promotion/folder/PromotionFolderAction.java`
- [X] T081 [US2] Add pull endpoints to `PromotionFolderAction` via a `SourceBrowseAction` web object (`GET from/<name>/`, `GET from/<name>/tree?path=`, `@RequirePOST from/<name>/pull` requiring Item/Create and an `ACTIVE` link; staged with `PromotionOrigin.PULL`, then the US1 preview/apply flow) per `contracts/http-api.md` §5 in `core/src/main/java/jenkins/promotion/folder/SourceBrowseAction.java`
- [X] T082 [P] [US2] Create the folder promotion page (own fingerprint, sources list with state, add/confirm/test/remove forms, **Promote from…** menu) and browse page in `core/src/main/resources/jenkins/promotion/folder/PromotionFolderAction/index.jelly` and `core/src/main/resources/jenkins/promotion/folder/SourceBrowseAction/index.jelly`
- [X] T083 [US2] Implement the source tree picker (fetches `tree?path=`, lazy expansion, multi-select, posts `items`) in `src/main/js/pages/promotion/index.js`

**Checkpoint**: Stories 1 and 2 work; T062–T068 pass.

---

## Phase 5: User Story 3 - Protected folders and second-person approval (Priority: P2)

**Goal**: Imports, pulls or handoffs that touch a protected folder at any depth become promotion requests that a different user with the right permissions approves; only the approved content fingerprint lands.

**Independent Test**: spec.md Story 3 "Independent Test": mark `release/` protected, promote as D, check a request exists and nothing changed, D cannot approve, L approves and it lands with D and L recorded, a source change after approval needs a new approval.

**Depends on**: US1 (preview/apply). Refresh and apply-time re-check for linked sources use US2's `SourceClient`; upload-origin requests work without US2.

### Tests for User Story 3 (write first, must fail) ⚠️

- [X] T084 [P] [US3] Unit test `core/src/test/java/jenkins/promotion/request/RequestStateTest.java`: every allowed transition in `data-model.md` §10 and refusal of all others; terminal states stay terminal
- [X] T085 [P] [US3] Functional test `test/src/test/java/jenkins/promotion/ProtectedFolderRequestTest.java`: Story 3 scenarios 1 (incl. import from parent and nested protected subfolder → single request), 2, 3, 6 and 7 (protection and sources never changed by an import; changing them needs Item/Configure), withdraw by requester, listing needs Item/Read and preview needs Item/ExtendedRead; scenarios 4–5 with a `@TestExtension` fake source that returns changed content
- [X] T086 [P] [US3] Security test `test/src/test/java/jenkins/promotion/security/ApprovalIntegrityTest.java`: self-approval refused for the same user ID via session and API token (`SELF_APPROVAL`); approver needs Item/Configure on the protected folder and FR-010 on every item; only the approved fingerprint is applied; expired requests cannot be approved
- [X] T087 [US3] Extend `test/src/test/java/jenkins/promotion/CliTest.java` with `list-promotion-requests` and `approve-promotion-request` cases and exit codes `0`/`6`/`8`/`9`/`5` per `contracts/cli.md`

### Implementation for User Story 3

- [X] T088 [US3] Add the protected flag endpoint `@RequirePOST configure` to `PromotionFolderAction` (Item/Configure; updates `PromotionFolderSettings.protectedFolder` and `protectedChangedBy` / `At`; writes a `SETTINGS_CHANGED` history entry) and the protected toggle to `core/src/main/resources/jenkins/promotion/folder/PromotionFolderAction/index.jelly`, in `core/src/main/java/jenkins/promotion/folder/PromotionFolderAction.java`
- [X] T089 [US3] Add protection detection to `PreviewService` (research R13 step 5: any destination at or under a protected folder sets `data-model.md` `ImportPreview.requiresRequest` and `ImportPreview.protectedFolders`; whole import becomes one request) in `core/src/main/java/jenkins/promotion/importing/PreviewService.java`
- [X] T090 [P] [US3] Implement `RequestState` enum with a transition table matching `data-model.md` `PromotionRequest.state` in `core/src/main/java/jenkins/promotion/request/RequestState.java`
- [X] T091 [US3] Implement `PromotionRequest` and `PromotionRequestStore` (`$JENKINS_HOME/promotion/requests/<id>/` with `request.xml`, `bundle.zip` re-encrypted to this controller via `IdentityCipher`, `preview.xml`; `PR-<n>` sequence; list by protected folder and state; prune terminal requests after 90 days) with fields `data-model.md` `PromotionRequest.id`, `PromotionRequest.protectedFolder`, `PromotionRequest.destination`, `PromotionRequest.origin`, `PromotionRequest.itemPaths`, `PromotionRequest.contentFingerprint`, `PromotionRequest.approvedFingerprint`, `PromotionRequest.preview`, `PromotionRequest.requesterId`, `PromotionRequest.approverId`, `PromotionRequest.notice`, `PromotionRequest.failureReason` and `PromotionRequest.createdAt` / `updatedAt` / `approvedAt` / `expiresAt` in `core/src/main/java/jenkins/promotion/request/PromotionRequest.java` and `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java`
- [X] T092 [US3] Implement `PromotionRequestService` (create from a stage; approve: lazy expiry check, `User.idStrategy()` self-approval refusal, Item/Configure on the protected folder and FR-010 for every row as approver, set `approvedFingerprint`, go to `APPLYING`; for `PULL`/`HANDOFF` origins re-pull with `SourceClient`, recompute `ContentFingerprint`, on mismatch return to `OPEN` with new content and `SOURCE_CHANGED`; failures `SOURCE_ITEMS_MISSING`, `SOURCE_LINK_REVOKED`; apply via `ApplyService` as approver with requester and approver recorded in history; refresh and withdraw by requester; fire `onRequested`/`onApproved`/`onApplied`/`onFailed`; counters `requestsOpened`, `requestsApproved`) in `core/src/main/java/jenkins/promotion/request/PromotionRequestService.java`
- [X] T093 [US3] Route `requiresRequest` stages to `PromotionRequestService` from staged apply (`StagedImportAction#doApply`, API `apply=true`, CLI `import-bundle --apply`), returning `{"status":"REQUESTED",…}` per `contracts/http-api.md` §3, in `core/src/main/java/jenkins/promotion/folder/StagedImportAction.java`
- [X] T094 [P] [US3] Implement `PromotionRequestExpiry` (`AsyncPeriodicWork`, every 15 minutes; `OPEN` past `expiresAt` → `EXPIRED`; `onExpired` and `requestsExpired`) in `core/src/main/java/jenkins/promotion/request/PromotionRequestExpiry.java`
- [X] T095 [US3] Implement request web objects (`requests/` list + `api/json?state=`, `requests/<id>/` detail with preview gated by Item/ExtendedRead, `@RequirePOST approve`, `refresh`, `withdraw`; errors per `contracts/http-api.md` §7) in `core/src/main/java/jenkins/promotion/request/PromotionRequestsAction.java` and wire it into `PromotionFolderAction#getDynamic`
- [X] T096 [P] [US3] Create request list and detail pages (state, requester, approver, notice banner "source changed since approval" / "source link revoked", preview, Approve/Refresh/Withdraw buttons shown only to eligible users) in `core/src/main/resources/jenkins/promotion/request/PromotionRequestsAction/index.jelly` and `core/src/main/resources/jenkins/promotion/request/PromotionRequest/index.jelly`
- [X] T097 [P] [US3] Implement `ListPromotionRequestsCommand` and `ApprovePromotionRequestCommand` per `contracts/cli.md` in `core/src/main/java/jenkins/promotion/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/jenkins/promotion/cli/ApprovePromotionRequestCommand.java`

**Checkpoint**: Stories 1–3 work; T084–T087 pass.

---

## Phase 6: User Story 5 - Promotion history and audit (Priority: P3)

**Goal**: A per-item Promotion history page and API showing who imported what and from where, with manifest and diff gated by Item/ExtendedRead, and audit listeners notified.

**Independent Test**: spec.md Story 5 "Independent Test": apply an upload and an approved request on one job; two entries show correct users, sources and approver; an Item/Read-only user sees entries but not the diff.

**Depends on**: US1 (history storage and apply); the requester/approver case needs US3.

### Tests for User Story 5 (write first, must fail) ⚠️

- [X] T098 [P] [US5] Functional test `test/src/test/java/jenkins/promotion/HistoryTest.java`: Story 5 scenarios 1–3 (metadata with Item/Read; manifest and diff hidden without Item/ExtendedRead in page and `api/json`; a `@TestExtension` `PromotionListener` receives applied, failed, requested, approved and expired events with item, users and origin and no secrets); retention prunes to `historyMaxEntries`; crash-recovery `FAILED` entry is visible (SC-007)

### Implementation for User Story 5

- [X] T099 [US5] Implement `PromotionHistoryAction` and `PromotionHistoryActionFactory` (`TransientActionFactory<AbstractItem>`, URL `promotion-history`, shown only with Item/Read and when entries exist; `@ExportedBean` `api/json`; `getManifest()` and `doDiff` for entry `n` check Item/ExtendedRead per `data-model.md` `PromotionHistoryEntry.manifest` and `PromotionHistoryEntry.diffFile` visibility) in `core/src/main/java/jenkins/promotion/history/PromotionHistoryAction.java` and `core/src/main/java/jenkins/promotion/history/PromotionHistoryActionFactory.java`
- [X] T100 [P] [US5] Create the history page (table of entries with kind, user, requester, approver, origin, request link, time, outcome; manifest and diff links only with Item/ExtendedRead) and diff page in `core/src/main/resources/jenkins/promotion/history/PromotionHistoryAction/index.jelly` and `core/src/main/resources/jenkins/promotion/history/PromotionHistoryAction/diff.jelly`
- [X] T101 [US5] Audit that every apply path (upload, API, CLI, pull, request approval, crash recovery) writes a history entry and fires the matching `PromotionListener` callback; fix gaps in `core/src/main/java/jenkins/promotion/importing/ApplyService.java`, `core/src/main/java/jenkins/promotion/importing/JournalRecovery.java` and `core/src/main/java/jenkins/promotion/request/PromotionRequestService.java`

**Checkpoint**: Stories 1, 2, 3 and 5 work; T098 passes.

---

## Phase 7: User Story 4 - Promote to… from the source side (browser handoff) (Priority: P3)

**Goal**: From the source, a user chooses **Promote to… → target**; the browser lands (via GET) on the target's handoff page, which fetches the bundle with a signed request and stages it privately; nothing happens until a crumb-protected Apply on the target.

**Independent Test**: spec.md Story 4 "Independent Test": link dev → prod, choose **Promote to… → prod-ci** on a job, land on prod's preview under the prod identity, nothing changes until **Apply**; a cross-site page posting a bundle to prod's import endpoint changes nothing.

**Depends on**: US2 (source links, trusted targets, signed protocol, `SourceClient`) and US1 (staging, preview, apply).

### Tests for User Story 4 (write first, must fail) ⚠️

- [X] T102 [P] [US4] Two-controller test `test/src/test/java/jenkins/promotion/HandoffTwoControllersTest.java` with `RealJenkinsRule`: Story 4 scenarios 1, 2 (login redirect with `from=` back to the landing URL), 3, 5 (no Item/Create → "you cannot import here", no stage created); unknown `source` fingerprint → `403 HANDOFF_SOURCE_UNKNOWN`; reused, expired or wrong-target ticket → `HANDOFF_TICKET_INVALID`; secrets included only per FR-003
- [X] T103 [US4] Extend `test/src/test/java/jenkins/promotion/security/CsrfTest.java` with Story 4 scenario 4: a cross-site form POST (with and without `apply=true`) to `<folder>/promotion/import` creates, changes and requests nothing

### Implementation for User Story 4

- [X] T104 [P] [US4] Implement `HandoffTicket` and `HandoffTicketStore` (`$JENKINS_HOME/promotion/handoff-tickets/<id>/ticket.xml` + `bundle.zip`; single use; 10-minute expiry; periodic cleanup) with fields `data-model.md` `HandoffTicket.id`, `HandoffTicket.targetFingerprint`, `HandoffTicket.sourceUserId`, `HandoffTicket.destinationFolder`, `HandoffTicket.bundle` and `HandoffTicket.createdAt` in `core/src/main/java/jenkins/promotion/source/HandoffTicket.java` and `core/src/main/java/jenkins/promotion/source/HandoffTicketStore.java`
- [X] T105 [US4] Implement `PromoteToAction` and its `TransientActionFactory<AbstractItem>` (action `promote-to` shown with Item/ExtendedRead and at least one non-revoked trusted target with `TrustedTarget.rootUrl`; `@RequirePOST <targetName>` builds a `kind=HANDOFF` bundle with the user's permissions (FR-003), encrypted to the target, stores a ticket, 303 to the target landing URL) per `contracts/http-api.md` §6 in `core/src/main/java/jenkins/promotion/source/PromoteToAction.java`
- [X] T106 [P] [US4] Create the Promote to… page (target choice, destination folder field) in `core/src/main/resources/jenkins/promotion/source/PromoteToAction/index.jelly`
- [X] T107 [US4] Add `POST /promotion-source/handoff` to `PromotionSourceRootAction` (verified signed request with `ticket`; ticket must exist, be unexpired, unused, `targetFingerprint == signer`; returns the bundle with `X-Jenkins-Promotion-Source-User` and `X-Jenkins-Promotion-Destination`; deletes the ticket) per `contracts/source-protocol.md` §5 in `core/src/main/java/jenkins/promotion/source/PromotionSourceRootAction.java`, and the `handoff` op in `core/src/main/java/jenkins/promotion/link/SourceClient.java`
- [X] T108 [US4] Implement `HandoffLanding` (`GET <folder>/promotion/handoff?source=&ticket=`: anonymous → login redirect with `from=`; `source` must match an `ACTIVE` `SourceLink` fingerprint on any folder else `HANDOFF_SOURCE_UNKNOWN`; no Item/Create → "you cannot import here" page with the ask-a-folder-owner hint and no stage; else signed fetch, verify, stage privately with `PromotionOrigin.HANDOFF`, redirect to the staged preview; makes no other state change) and route it from `PromotionFolderAction#getDynamic`, in `core/src/main/java/jenkins/promotion/link/HandoffLanding.java`
- [X] T109 [P] [US4] Create the handoff landing and "you cannot import here" pages (source controller, source user, destination, link to Story 2 pull) in `core/src/main/resources/jenkins/promotion/link/HandoffLanding/index.jelly` and `core/src/main/resources/jenkins/promotion/link/HandoffLanding/denied.jelly`

**Checkpoint**: All user stories work independently; T102–T103 pass.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, performance, API hygiene, log secrecy and final validation

- [X] T110 [P] Publish the bundle format as `docs/promotion-bundle-format.adoc`, derived from `contracts/bundle-format.md` (FR-005)
- [X] T111 [P] Performance smoke test `test/src/test/java/jenkins/promotion/PromotionScaleTest.java` (312-job nested bundle: preview < 60 s, apply < 300 s; forced failure on item 200 leaves the target unchanged; runs only with `-Djenkins.promotion.scaleTest=true` / `all-tests` profile) (SC-004)
- [X] T112 [P] Unit test `core/src/test/java/jenkins/promotion/LogSecrecyTest.java`: capture all `jenkins.promotion.*` log records at FINEST during export, import, pull and approval and assert no passphrase or secret value appears (FR-036)
- [X] T113 Review public API markers across `core/src/main/java/jenkins/promotion/**`: only the types listed in `contracts/extension-points.md` (plus `PromotionOrigin`, `PromotionEvent`) are public with `@since TODO`; every other class is `@Restricted(NoExternalUse.class)`
- [X] T114 [P] Review i18n and CSP: every user-visible string in `core/src/main/resources/jenkins/promotion/**` comes from `Messages.properties` or view `.properties`; no inline `<script>` or `on*` attributes
- [X] T115 Run `mvn spotless:apply -pl core,test` then `mvn spotless:check -pl core,test` and `yarn lint`; fix findings in `core/src/main/java/jenkins/promotion/**`, `core/src/test/java/jenkins/promotion/**`, `test/src/test/java/jenkins/promotion/**` and `src/main/js/pages/promotion/**`
- [X] T116 Run every automated row of `specs/001-job-bundle-promotion/quickstart.md` §1 and the manual two-controller walk-through in §2; record any deviation as a follow-up

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational only.
- **US2 (Phase 4)**: Depends on Foundational and US1's staging/preview/apply (T046–T056).
- **US3 (Phase 5)**: Depends on US1. Its linked-source refresh and apply-time re-check (T092) use US2's `SourceClient` (T079); with US1 only, upload-origin requests are fully testable.
- **US5 (Phase 6)**: Depends on US1 (history storage T051, apply T052). Its requester/approver checks need US3.
- **US4 (Phase 7)**: Depends on US2 and US1.
- **Polish (Phase 8)**: Depends on all desired stories.

Story completion order: **US1 → US2 → US3 → US5 → US4**. US4 and US5 are both P3; US5 is scheduled first because it follows the plan's delivery order and is cheap once US1–US3 exist.

### Within Each User Story

- Tests first; they must fail before implementation.
- Value types and storage before services; services before web actions; web actions before Jelly views and JS; CLI last.
- `PromotionFolderAction.java` is edited by T030, T056, T080, T081 (routing), T088, T095 (routing) and T108 (routing). These edits are sequential, never [P] with each other.
- `PreviewService.java` (T048, T089), `ApplyService.java` (T052, T101), `PromotionSourceRootAction.java` (T075, T107), `SourceClient.java` (T079, T107), `CliTest.java` (T035, T087), `CsrfTest.java` (T038, T103) and `src/main/js/pages/promotion/index.js` (T058, T083) are each edited in more than one phase; respect phase order.

### Parallel Opportunities

- Setup: T002, T003, T004, T005 in parallel after T001.
- Foundational: all tests T006–T012 in parallel; T014, T015, T016, T018, T019, T020, T022, T023, T024, T028 in parallel; T021 after T017; T025 after T023/T024; T026 and T027 after T021–T025; T030 after T029.
- US1: tests T031–T038 in parallel; T039–T045 in parallel; T047, T049, T050, T051 in parallel after T046; T055, T057, T058, T059, T060, T061 in parallel once T052–T056 are done.
- US2: tests T062–T068 in parallel; T069, T071, T072, T076 in parallel; T078 and T082 in parallel with services once their actions exist.
- US3: tests T084–T086 in parallel; T090, T094, T096, T097 in parallel once T091/T092 exist.
- US4: T102 in parallel with T104; T106 and T109 in parallel.
- Polish: T110, T111, T112, T114 in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Functional test ExportImportTest in test/src/test/java/jenkins/promotion/ExportImportTest.java"
Task: "Functional test PreviewTest in test/src/test/java/jenkins/promotion/PreviewTest.java"
Task: "Functional test ApplyAtomicityTest in test/src/test/java/jenkins/promotion/ApplyAtomicityTest.java"
Task: "Restart test PromotionCrashRecoveryTest in test/src/test/java/jenkins/promotion/PromotionCrashRecoveryTest.java"
Task: "Security test SecretExposureTest in test/src/test/java/jenkins/promotion/security/SecretExposureTest.java"

# Launch the preview value types and inspectors together:
Task: "PreviewRow in core/src/main/java/jenkins/promotion/importing/PreviewRow.java"
Task: "ImportPreview in core/src/main/java/jenkins/promotion/importing/ImportPreview.java"
Task: "PluginVersionInspector in core/src/main/java/jenkins/promotion/importing/PluginVersionInspector.java"
Task: "LabelExpressionInspector in core/src/main/java/jenkins/promotion/importing/LabelExpressionInspector.java"
Task: "ViewChangeGuard in core/src/main/java/jenkins/promotion/importing/ViewChangeGuard.java"
```

## Parallel Example: User Story 2

```bash
Task: "AddressPolicyTest in core/src/test/java/jenkins/promotion/link/AddressPolicyTest.java"
Task: "SignedRequestVerifierTest in core/src/test/java/jenkins/promotion/link/SignedRequestVerifierTest.java"
Task: "PullTwoControllersTest in test/src/test/java/jenkins/promotion/PullTwoControllersTest.java"
Task: "FetchFailure + AddressPolicy in core/src/main/java/jenkins/promotion/link/"
Task: "SignedRequest in core/src/main/java/jenkins/promotion/link/SignedRequest.java"
Task: "ReplayCache in core/src/main/java/jenkins/promotion/link/ReplayCache.java"
```

## Parallel Example: User Story 3

```bash
Task: "RequestStateTest in core/src/test/java/jenkins/promotion/request/RequestStateTest.java"
Task: "ProtectedFolderRequestTest in test/src/test/java/jenkins/promotion/ProtectedFolderRequestTest.java"
Task: "ApprovalIntegrityTest in test/src/test/java/jenkins/promotion/security/ApprovalIntegrityTest.java"
Task: "RequestState in core/src/main/java/jenkins/promotion/request/RequestState.java"
```

## Parallel Example: User Story 5 and User Story 4

```bash
Task: "HistoryTest in test/src/test/java/jenkins/promotion/HistoryTest.java"
Task: "HandoffTwoControllersTest in test/src/test/java/jenkins/promotion/HandoffTwoControllersTest.java"
Task: "HandoffTicket + HandoffTicketStore in core/src/main/java/jenkins/promotion/source/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run T031–T038 and quickstart §2 "Story 1".
5. Ship or demo: export/import with secrets already removes `secrets/lost-after-copy` (G2) and delete-and-recreate (G3).

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test → MVP.
3. US2 (pull) → test with two controllers → core of G1/G7.
4. US3 (protected folders) → test → production adoption for regulated partners.
5. US5 (history UI and audit) → test.
6. US4 (Promote to… handoff) → test.
7. Polish → scale test, docs, lint, quickstart.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Then: Developer A takes US1. After US1's T046–T056 land, Developer B starts US2 and Developer C starts US3 (upload-origin path first).
3. US5 and US4 follow once US1/US3 and US2 land respectively.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability (US4 and US5 keep the spec's numbering even though US5 is scheduled first).
- Decision recorded (no one available to confirm): `data-model.md` lists the trusted-targets file as `jenkins.promotion.trust.TrustedTargets.xml`, while plan.md places `TrustedTargets` in `jenkins.promotion.source`. Tasks follow plan.md's package; the XmlFile name follows the class's fully qualified name (`jenkins.promotion.source.TrustedTargets.xml`).
- Decision recorded: plan.md does not name classes for the secrets envelope, the staged-import web object, the source-browse web object or the request web objects. Tasks add `bundle/SecretsEnvelope.java`, `folder/StagedImportAction.java`, `folder/SourceBrowseAction.java` and `request/PromotionRequestsAction.java` within the plan's package layout.
- Decision recorded: `PromotionFolderSettings`/`SourceLink` storage and the `PromotionFolderAction` shell are foundational because US1 (import URL), US2 (sources) and US3 (protected flag) all need them.
- No plaintext secret or passphrase may reach disk or logs in any task (plan Constraints).
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.

---

## Implementation Notes (recorded during `/speckit-implement`)

Decisions made without anyone available to confirm, and deviations from the task text:

- **Unchanged detection** (T048): rows are classified `UNCHANGED` by a canonical text comparison (XML declaration, plugin version attributes and whitespace between tags removed; secrets compared by SHA-256 of the plaintext) rather than by an XStream round trip.
- **Hidden existing items** (T048, FR-010): an existing item the user cannot see is reported as `CREATE` with a `NO_PERMISSION` (Item/Configure) blocking reason, so the preview never reveals whether it exists.
- **Pull selection** (T081): pulled items must share a parent (`ITEMS_NOT_SIBLINGS`), as for export.
- **Apply-time source re-check** (T092): done for `PULL` origins only. Handoff tickets are single-use, so a `HANDOFF` request is applied from the stored bundle, which is bound to the approved content fingerprint.
- **Request secrets** (T091): `secrets.bin` is an identity envelope encrypted to this controller when the instance identity is available, otherwise a `CryptoConfidentialKey` blob (`secretsScheme` field).
- **Replay window across restarts** (T072): signed requests timestamped before the controller start time are refused (the spec said start − 5 minutes, which does not close the window because the replay cache is in memory only).
- **Bundle-level note**: `SECRETS_LEFT_OUT` is shown when `secretsIncluded` is not `ALL`.
- **Crash simulation** (T034, T052): `ApplyService.FAULT_INJECTION` may throw `ApplyService.SimulatedCrash` to stop an apply without rollback.
- **View names** (T057, T100, T109): the per-row diff pages are separate web objects, so their views are `folder/StagedImportAction/DiffPage/index.jelly`, `history/PromotionHistoryAction/EntryPage/index.jelly` and `history/PromotionHistoryAction/DiffView/index.jelly` instead of `diff.jelly`. `link/HandoffLanding` renders only `denied.jelly`; its `doIndex` redirects to the staged preview otherwise. Shared fragments: `diff/LineDiff/table.jelly` and `importing/ImportPreview/rows.jelly`. A staged apply that fails renders `folder/StagedImportAction/result.jelly`.
- **`GET <folder>/promotion/import`** shows the upload form; `doImport` checks the method itself (POSTs are crumb-checked by the crumb filter as usual).
- **`InspectionContext`** (T041) exposes the destination, nearest existing parent, incoming XML (DOM and text), existing item, item path, destination path, item type, manifest plugins and bundle kind instead of the restricted `BundleManifest`.
- **Failed applies** (T101): FAILED history entries are written for rolled-back updated items and for the item whose write failed when it exists.
- **SpotBugs**: core builds with `spotbugs:check`; entry-name and class-name validation is done per segment (no backtracking regular expressions); path-traversal warnings are suppressed with justifications where paths come from validated IDs.
- **Test commands** (T116): the `-Dtest` patterns in quickstart.md §1 were corrected (`jenkins.promotion.**.*Test` does not match classes directly in `jenkins.promotion`). `RealJenkinsExtension` tests need fonts on hosts without fontconfig (`-Dsun.awt.fontconfig=…` via `JAVA_TOOL_OPTIONS`).

Follow-ups (T116):

- The manual two-controller walk-through in quickstart.md §2 was not performed (no interactive browser, and it needs `cloudbees-folder` and `matrix-auth` installed from the update center); its scenarios are covered by `PullTwoControllersTest` and `HandoffTwoControllersTest`.
- Not automated: an HTTPS → HTTP downgrade redirect end to end (needs a TLS server) and an expired handoff ticket (the 10-minute lifetime has no clock hook).
- The preview diff URL (`…/diff/0`) and the handoff landing URL redirect once to their trailing-slash form; harmless but could be avoided.
