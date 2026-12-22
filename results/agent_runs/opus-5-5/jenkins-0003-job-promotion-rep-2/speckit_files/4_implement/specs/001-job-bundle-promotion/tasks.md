---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's acceptance scenarios, plan gate G-7 ("Tests with every change", from `CONTRIBUTING.md`) and
quickstart.md (which names the expected test classes) all call for automated tests. Within each story, the tests are written
first and must fail before the implementation is done.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US6)
- Each description includes exact file paths

## Path Conventions

This is the existing Jenkins core Maven multi-module build (plan.md "Structure Decision"):

- Production Java: `core/src/main/java/jenkins/promotion/` (sub-packages `bundle`, `importing`, `link`, `request`, `history`, `web`, `cli`)
- Views, `Messages.properties` and help files: `core/src/main/resources/jenkins/promotion/...` (same package layout, one directory per class for Jelly views)
- Frontend: `src/main/js/pages/promotion/`, `src/main/scss/pages/_promotion.scss`, entry registered in `webpack.config.js`
- Unit tests (JUnit 5): `core/src/test/java/jenkins/promotion/`
- Integration and security tests (`JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy`, `CLICommandInvoker`): `test/src/test/java/jenkins/promotion/`

Conventions for every task (plan.md Constitution Check G-1…G-10): Java classes are `@Restricted(NoExternalUse.class)`, except `PromotionListener`, `PromotionEvent` and `CredentialIdResolver`, which are public API marked `@since TODO`. Stapler web methods use `@POST`/`@RequirePOST`/`@GET`. User-visible strings go in `Messages.properties` or Jelly `.properties` files. Only JDK crypto and FIPS-approved algorithms are used. No secret value or passphrase is ever logged.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, resources and build wiring for the new feature

- [X] T001 Create the package skeleton with a `package-info.java` (package Javadoc only) in each of `core/src/main/java/jenkins/promotion/`, `.../bundle/`, `.../importing/`, `.../link/`, `.../request/`, `.../history/`, `.../web/` and `.../cli/` per plan.md "Source Code"
- [X] T002 [P] Create `Messages.properties` files for each package (`core/src/main/resources/jenkins/promotion/Messages.properties` plus `bundle/`, `importing/`, `link/`, `request/`, `history/`, `web/`, `cli/`) with the display names used across the feature ("Export bundle", "Import bundle", "Promote from…", "Promote to…", "Promotion requests", "Promotion history")
- [X] T003 [P] Register a `pages/promotion` webpack entry in `webpack.config.js` pointing at `src/main/js/pages/promotion/`, and create the stub entry `src/main/js/pages/promotion/index.js`
- [X] T004 [P] Create `src/main/scss/pages/_promotion.scss` (preview table, side-by-side diff, warning list, tree picker) and import it from `src/main/scss/pages/_index.scss`
- [X] T005 [P] Create the shared integration-test fixture `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`: `MockFolder` trees (`mobile/`, `sandbox/`, `payments/`, `release/`, `signalling/`), `MockAuthorizationStrategy` users `dana`, `eli`, `rel`, `rev` and `admin` as in quickstart.md "Prerequisites", and a helper that creates a freestyle job with a password-parameter default and a stored `Secret`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, limits, path rules, safe XML, events, metrics and per-folder storage that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Implement `PromotionConfiguration` (`GlobalConfiguration`, Security category) with defaults and bounds from `data-model.md` `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays`, `PromotionConfiguration.allowedInternalAddresses` and `PromotionConfiguration.historyLimit`. Add form validation (`doCheck*`) for each in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java`, the view `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly` and one `help-<field>.html` per field
- [X] T007 [P] Implement `BundleLimits` in `core/src/main/java/jenkins/promotion/bundle/BundleLimits.java`. The maximum bundle size comes from `PromotionConfiguration.maxBundleSizeMb`. The internal limits (unpacked size, entry count, per-entry compression ratio, single-config size, handoff ticket TTL, clock-skew window) use the values in the `data-model.md` `Bundle.entries` validation rules and research.md R-25, and each can be overridden with a `SystemProperties` property
- [X] T008 [P] Implement `ItemPaths` (validates and normalises relative item paths; `Jenkins.checkGoodName` per segment; rejects `.`, `..`, empty segments, a leading `/`, `\`, NUL, drive letters and case-insensitive duplicates) per the "Path" definition in `data-model.md` and `data-model.md` `ManifestItem.path`, in `core/src/main/java/jenkins/promotion/bundle/ItemPaths.java`
- [X] T009 [P] Implement `SafeXml` (hardened StAX input/output factories: no DTDs or external entities; pretty-printer used by the diff) in `core/src/main/java/jenkins/promotion/bundle/SafeXml.java` per research.md R-05
- [X] T010 [P] Implement the public extension point `PromotionListener` (empty defaults; exceptions are logged and ignored) and the immutable event types `ExportEvent`, `SourceRequestEvent`, `StagedEvent`, `AppliedEvent` and `RequestEvent`, plus a static `fire…` helper, in `core/src/main/java/jenkins/promotion/PromotionListener.java` and `core/src/main/java/jenkins/promotion/PromotionEvent.java` per contracts/extension-points.md
- [X] T011 [P] Implement `PromotionMetrics` counters (`AtomicLong` exports, pulls, importsCreated/Updated/Failed, requestsOpened/Approved/Expired) and the fixed-bucket `previewToApplyMillis` histogram, as an `@ExportedBean`, in `core/src/main/java/jenkins/promotion/PromotionMetrics.java` per research.md R-23 (the HTTP exposure comes in Polish)
- [X] T012 [P] Implement `PromotionLog` (FINE-level helpers for the loggers `jenkins.promotion.bundle`, `jenkins.promotion.link` and `jenkins.promotion.importing` that accept only paths, ids, fingerprints and codes, never configuration content, secrets or passphrases) in `core/src/main/java/jenkins/promotion/PromotionLog.java`
- [X] T013 Implement `PromotionFolderSettings` persistence (XStream `promotion.xml` in the item group's root dir; `$JENKINS_HOME/promotion/root.xml` for the root; lazy `WeakHashMap` cache; `ItemListener.onDeleted` eviction and rename/move handling) holding `data-model.md` `PromotionFolderSettings.protectedFolder` and `data-model.md` `PromotionFolderSettings.sources`. Create a plain `SourceLink` data holder for the `sources` list (its behaviour comes in US3). Files: `core/src/main/java/jenkins/promotion/link/PromotionFolderSettings.java` and `core/src/main/java/jenkins/promotion/link/SourceLink.java`, per research.md R-08
- [X] T014 [P] Unit test `ItemPathsTest` (valid names, traversal, absolute paths, case-insensitive duplicates) in `core/src/test/java/jenkins/promotion/bundle/ItemPathsTest.java`
- [X] T015 [P] Integration test `PromotionConfigurationTest` (defaults, bounds, round-trip through `/manage/configure`) and `PromotionFolderSettingsTest` (persisted per folder, survives rename/move, evicted on delete) in `test/src/test/java/jenkins/promotion/PromotionConfigurationTest.java` and `test/src/test/java/jenkins/promotion/link/PromotionFolderSettingsTest.java`

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Export and import a bundle with a preview (Priority: P1) 🎯 MVP

**Goal**: Export a job or folder as a passphrase-protected `.jbundle`, import it into a folder, show a full preview (rows, masked diff, warnings, omitted secrets), and apply it, creating the items with working secrets and a Promotion history entry.

**Independent Test**: On two independent controllers, export a job that has a password-parameter default and an SCM password, import it on the other controller with the passphrase, apply, and run a build that uses both secrets without anyone re-entering them (quickstart.md scenarios 1–3).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T016 [P] [US1] Unit test `BundleWriterReaderTest` (round-trip of items, manifest and secrets; entry order; placeholder checks; `formatVersion` > 1 rejected) in `core/src/test/java/jenkins/promotion/bundle/BundleWriterReaderTest.java`
- [X] T017 [P] [US1] Unit test `SecretsEnvelopeTest` for the passphrase scheme (PBKDF2 key split, GCM with manifest digest as AAD, wrong passphrase → `wrongPassphrase`, minimum passphrase length incl. FIPS mode) in `core/src/test/java/jenkins/promotion/bundle/SecretsEnvelopeTest.java`
- [X] T018 [P] [US1] Unit test `BundleLimitsTest` (oversized file, zip bomb ratio, too many entries, `..`/absolute/backslash/NUL names, duplicate entries, extra entries, a missing parent folder item, one tampered byte → `tampered`) in `core/src/test/java/jenkins/promotion/bundle/BundleLimitsTest.java`
- [X] T019 [P] [US1] Unit test `ContentFingerprintTest` (ignores export time/user; changes on any config or secret change; secrets enter only as HMACs) in `core/src/test/java/jenkins/promotion/bundle/ContentFingerprintTest.java`
- [X] T020 [P] [US1] Unit test `ConfigDiffTest` (Myers line diff on pretty-printed XML, secrets rendered as `••••`, secret change summary) in `core/src/test/java/jenkins/promotion/importing/ConfigDiffTest.java`
- [X] T021 [P] [US1] Integration test `ExportPermissionTest`: ExtendedRead + Configure → secrets included; ExtendedRead only → secrets omitted and listed (D1); folder export leaves out items without ExtendedRead completely; a `passphrase` query parameter → 400 `passphraseInUrl`. File: `test/src/test/java/jenkins/promotion/ExportPermissionTest.java`
- [X] T022 [P] [US1] Integration test `ImportFlowTest` (US1 scenarios 3–6: staging changes nothing; apply creates under `sandbox/` keeping relative paths; secrets stored with the target's key; history entry with user and file SHA-256; wrong passphrase stages nothing; missing plugin/credential/label warnings; another user gets 404 on someone else's staged import) in `test/src/test/java/jenkins/promotion/ImportFlowTest.java`
- [X] T023 [P] [US1] Integration test `ImportPermissionTest` for creates (Item/Create on the parent, `ACL.checkCreatePermission` for the item type, root import needs Overall/Administer, an existing item the user cannot see shows as a `nameTaken` conflict without revealing anything) in `test/src/test/java/jenkins/promotion/ImportPermissionTest.java`
- [X] T024 [P] [US1] Integration test `ImportCsrfTest` (a session POST to `<folder>/promotion/import` and `staged/<id>/apply` without a crumb → 403, nothing staged or applied; no `CrumbExclusion` covers `/promotion/`) in `test/src/test/java/jenkins/promotion/ImportCsrfTest.java`

### Implementation for User Story 1

- [X] T025 [P] [US1] Implement `BundleManifest` with `ManifestItem`, JSON (de)serialisation via json-lib and canonical bytes for digests. Follow `data-model.md` `BundleManifest.formatVersion` (reject higher versions with `unsupportedFormatVersion`), `BundleManifest.items` (parent-first, then by path), `ManifestItem.path` (validated with `ItemPaths`), `ManifestItem.kind`, `ManifestItem.type`, `ManifestItem.sha256`, `ManifestItem.secretIds`, `BundleManifest.source.identityFingerprint`, `BundleManifest.exportedBy`, `BundleManifest.exportedAt`, `BundleManifest.plugins`, `BundleManifest.omittedSecrets` and `BundleManifest.secretCount`. Unknown JSON fields are ignored. File: `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java`
- [X] T026 [P] [US1] Implement `SecretsHeader` JSON model per `data-model.md` `SecretsHeader.scheme`, `SecretsHeader.kdfIterations`, `SecretsHeader.salt`, `SecretsHeader.iv`, `SecretsHeader.wrappedKey` and `SecretsHeader.recipientFingerprint`, in `core/src/main/java/jenkins/promotion/bundle/SecretsHeader.java`
- [X] T027 [US1] Implement `SecretsEnvelope` for the `pbkdf2-sha256+aes-256-gcm` and `none` schemes (64-byte PBKDF2 output split into the AES key and the HMAC key; random 12-byte IV; manifest digest as AAD; passphrase as `char[]`, wiped after use; minimum length 12, or 14 under `FIPS140.useCompliance()`) in `core/src/main/java/jenkins/promotion/bundle/SecretsEnvelope.java` per research.md R-04 and contracts/bundle-format.md (depends on T026)
- [X] T028 [P] [US1] Implement `BundleIntegrity` with the HMAC-SHA256 algorithm (per-entry SHA-256 map, MAC over the canonical sorted JSON, constant-time compare; the `SHA256withRSA` variant is added in US3) in `core/src/main/java/jenkins/promotion/bundle/BundleIntegrity.java`
- [X] T029 [P] [US1] Implement `SecretExtractor`, a streaming StAX pass using `SafeXml` that finds values matching `Secret.ENCRYPTED_VALUE_PATTERN` which `Secret.decrypt` accepts. It replaces them with `{jenkins-bundle-secret:<sid>}`, or with `{jenkins-bundle-secret-omitted:<sid>}` plus an element path when the exporter lacks Item/Configure, filling `data-model.md` `ManifestItem.secretIds` and `BundleManifest.omittedSecrets`. It also collects `plugin="name@version"` attributes into `BundleManifest.plugins`. File: `core/src/main/java/jenkins/promotion/bundle/SecretExtractor.java`, per research.md R-05
- [X] T030 [P] [US1] Implement `SecretInjector` (replaces placeholders with `Secret.fromString(value).getEncryptedValue()`; omitted placeholders become empty on create; any undeclared `sid` → reject) in `core/src/main/java/jenkins/promotion/bundle/SecretInjector.java`
- [X] T031 [US1] Implement the streaming `BundleWriter` (walks the item and its descendants as the current user; includes only items with Item/ExtendedRead and never mentions the others; secrets only where Item/Configure; writes `items/<path>/config.xml` first, then `manifest.json`, `secrets-header.json`, `secrets.json.enc` and `integrity.json` last; never buffers the whole bundle in memory) in `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java` (depends on T025–T029)
- [X] T032 [US1] Implement `BundleReader` and the read-only `Bundle` view over a `ZipFile` copy. Validation follows `data-model.md` `Bundle.entries`, in the order given in contracts/bundle-format.md: limits → entry names vs manifest → per-entry SHA-256 → MAC → decrypt → placeholder check → name validation. Errors use the stable codes (`tooLarge`, `tooManyEntries`, `unsafeEntry`, `invalidItemName`, `tampered`, `wrongPassphrase`, `unsupportedFormatVersion`). Files: `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` and `core/src/main/java/jenkins/promotion/bundle/Bundle.java` (depends on T007, T008, T025–T028)
- [X] T033 [P] [US1] Implement `ContentFingerprint` (SHA-256 over sorted `(path, type, sha256(config with placeholders))` plus `HMAC-SHA256(k_local, sid ‖ value)` per secret, with `k_local` a `ConfidentialKey` named `jenkins.promotion.ContentFingerprint`; 16-hex short form for the UI) per research.md R-07 and `data-model.md` `Bundle.contentFingerprint`, in `core/src/main/java/jenkins/promotion/bundle/ContentFingerprint.java`
- [X] T034 [P] [US1] Implement the public `CredentialIdResolver` extension point (`enum Result {FOUND, MISSING, UNKNOWN}`, `resolve(String, ItemGroup<?>)`) in `core/src/main/java/jenkins/promotion/CredentialIdResolver.java` per contracts/extension-points.md
- [X] T035 [P] [US1] Implement `ConfigDiff` (in-house Myers line diff over `SafeXml`-pretty-printed XML; secret values rendered as `••••`; secret summary from secret HMAC comparison) in `core/src/main/java/jenkins/promotion/importing/ConfigDiff.java` per research.md R-26
- [X] T036 [P] [US1] Implement the preview models `Preview`, `PreviewRow` and `PreviewWarning` per `data-model.md` `Preview.rows`, `Preview.warnings`, `Preview.applicable` (false if any row has `canApply=false` or is `CONFLICT`), `Preview.protectedFolder`, `Preview.targetHashes`, `PreviewRow.action` (`CREATE`, `UPDATE`, `UNCHANGED`, `CONFLICT`), `PreviewRow.canApply`, `PreviewRow.reason` (localised keys `noCreatePermission`, `noConfigurePermission`, `kindMismatch`, `nameTaken`, `invalidName`), `PreviewRow.diff`, `PreviewRow.secretSummary` and `PreviewWarning.type`. Files: `core/src/main/java/jenkins/promotion/importing/Preview.java`, `PreviewRow.java` and `PreviewWarning.java`
- [X] T037 [US1] Implement `PreviewBuilder`, which runs as the importing user (research.md R-10). It resolves each manifest item under the destination parent-first and classifies it as create/update/unchanged/conflict (`kindMismatch`, `nameTaken` for invisible items, `invalidName`). It checks the permissions per FR-009 (Item/Create + `ACL.checkCreatePermission` for creates, Item/Configure for updates, Overall/Administer at the root) and records `Preview.targetHashes`. It produces the `MISSING_PLUGIN`, `OLDER_PLUGIN`, `MISSING_CREDENTIAL`, `CREDENTIAL_UNVERIFIABLE` (through `CredentialIdResolver`), `EMPTY_LABEL` (`Label.parseExpression(...).isEmpty()`) and `OMITTED_SECRET` warnings. File: `core/src/main/java/jenkins/promotion/importing/PreviewBuilder.java` (depends on T033–T036)
- [X] T038 [US1] Implement `StagedImport` and `StagingStore` (`$JENKINS_HOME/promotion/staging/<id>/` with the validated bundle copy and `staged.xml`). Follow `data-model.md` `StagedImport.id` (random UUID), `StagedImport.owner` (other users get 404), `StagedImport.destination` (must exist at apply time), `StagedImport.origin` (`UPLOAD{fileSha256, fileName}` here), `StagedImport.manifest`, `StagedImport.contentFingerprint`, `StagedImport.secrets` (re-encrypted as `Secret`; the passphrase is never stored), `StagedImport.preview`, `StagedImport.createdAt` and `StagedImport.expiresAt`, and the lifecycle `STAGED → APPLIED | DISCARDED | EXPIRED` (`CONVERTED_TO_REQUEST` is added in US4). Fire `PromotionListener.onStaged`. Files: `core/src/main/java/jenkins/promotion/importing/StagedImport.java` and `core/src/main/java/jenkins/promotion/importing/StagingStore.java` (depends on T032, T037)
- [X] T039 [US1] Implement `ImportApplier` for creates. It runs as the acting user (`ACL.as2`), parent-first, through `ModifiableTopLevelItemGroup.createProjectFromXML`, injecting secrets with `SecretInjector`. It re-checks FR-009 permissions at apply time, deletes the staged import on success, updates `PromotionMetrics` (importsCreated, previewToApplyMillis) and fires `PromotionListener.onApplied`. File: `core/src/main/java/jenkins/promotion/importing/ImportApplier.java` (depends on T030, T038)
- [X] T040 [P] [US1] Implement `PromotionHistoryEntry` (XML under `<item rootDir>/promotion-history/<epochMillis>-<id>.xml`; rotation at `PromotionConfiguration.historyLimit`; not written for `UNCHANGED` rows) per `data-model.md` `PromotionHistoryEntry.action`, `PromotionHistoryEntry.actor`, `PromotionHistoryEntry.origin`, `PromotionHistoryEntry.manifest` and `PromotionHistoryEntry.diff` (masked), in `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java`
- [X] T041 [US1] Implement `PromotionHistoryAction` (`TransientActionFactory<AbstractItem>`; list at `<item>/promotion-history/` and `/api/json` with Item/Read; entry detail with manifest and masked diff needs Item/ExtendedRead per D8). Files: `core/src/main/java/jenkins/promotion/history/PromotionHistoryAction.java` and views `core/src/main/resources/jenkins/promotion/history/PromotionHistoryAction/index.jelly` and `entry.jelly`. Call it from `ImportApplier` to write entries (depends on T039, T040)
- [X] T042 [US1] Implement `ExportBundleAction` (`TransientActionFactory<AbstractItem>`, Item/ExtendedRead, link shown only with that permission). `GET export-bundle/` shows the passphrase form and lists which secrets will be omitted. `POST export` reads `passphrase` from the body only (400 `passphraseInUrl` if present in the query string), streams `application/vnd.jenkins.bundle+zip` with `Content-Disposition` and `X-Jenkins-Bundle-Omitted-Secrets`, and updates `PromotionMetrics.exports`/`onExported`. `GET omitted/api/json` returns the omitted-secret data. Files: `core/src/main/java/jenkins/promotion/web/ExportBundleAction.java` and `core/src/main/resources/jenkins/promotion/web/ExportBundleAction/index.jelly` per contracts/http-api.md "Export" (depends on T031)
- [X] T043 [US1] Implement `PromotionFolderAction` (`TransientActionFactory` for items that are `ItemGroup`s; URL `promotion`) with the import part: `GET import` form; `POST import` (multipart `bundle` + `passphrase`; browsers get `303 → staged/<id>/`, and the JSON variant is per contracts/http-api.md; `apply=true` is ignored here and handled in US6); `staged/<id>/` preview page and `/api/json`; `POST staged/<id>/apply` and `POST staged/<id>/discard` (owner only, crumb-protected). Map reader errors to 400/413/422 `{error, message}`. Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java` and views `core/src/main/resources/jenkins/promotion/web/PromotionFolderAction/import.jelly` and `core/src/main/resources/jenkins/promotion/importing/StagedImport/index.jelly` (rows, side-by-side diff, warnings, omitted secrets shown as "secret not included – will be empty") (depends on T038, T039)
- [X] T044 [US1] Implement `PromotionRootAction` (`RootAction` at `/promotion/`, Overall/Administer) with the same import/staged/apply/discard endpoints for the root destination, sharing code with `PromotionFolderAction`. Files: `core/src/main/java/jenkins/promotion/web/PromotionRootAction.java` and `core/src/main/resources/jenkins/promotion/web/PromotionRootAction/index.jelly` (depends on T043)
- [X] T045 [P] [US1] Implement the preview page script (expand/collapse of each diff, "only changes" toggle; the page stays usable without JS) in `src/main/js/pages/promotion/preview.js`, imported from `src/main/js/pages/promotion/index.js`
- [X] T046 [US1] Implement `PromotionMaintenance` (`AsyncPeriodicWork`) that deletes staged imports past `data-model.md` `StagedImport.expiresAt` (the `EXPIRED` lifecycle state), in `core/src/main/java/jenkins/promotion/PromotionMaintenance.java` (extended in US3 and US4) (depends on T038)

**Checkpoint**: User Story 1 works on its own. Export → import → preview → apply → history (MVP).

---

## Phase 4: User Story 2 - Update an existing job in place, keeping history (Priority: P1)

**Goal**: Apply updates existing jobs and folders in place (build records, next build number and workspace kept), skips unchanged items, keeps existing values for omitted secrets, and is atomic, including crash recovery.

**Independent Test**: Run several builds of a job on controller B, import a modified bundle of the same job, apply, and check that the configuration changed while the build records, next build number and workspace are intact (quickstart.md scenarios 4–6).

### Tests for User Story 2 ⚠️

- [X] T047 [P] [US2] Integration test `ImportUpdateInPlaceTest` (US2 scenarios 1, 2 and 5: builds #1–#n, `nextBuildNumber` and workspace kept; folder settings updated and extra target items left alone; `UNCHANGED` rows untouched and no history entry; omitted secrets kept from the existing item; "1 secret updated" summary) in `test/src/test/java/jenkins/promotion/ImportUpdateInPlaceTest.java`
- [X] T048 [P] [US2] Extend `ImportPermissionTest` for updates (Item/Create without Item/Configure on an existing job → row `noConfigurePermission`, Apply refused for the whole import; `kindMismatch` conflict) in `test/src/test/java/jenkins/promotion/ImportPermissionTest.java`
- [X] T049 [P] [US2] Integration test `AtomicApplyTest` (a 20-item bundle where item 14 fails to load because of a missing plugin class → all items byte-identical to before, created ones removed, failure names the item and reason; an item changed after the preview → "item changed since preview"; a change made by someone else during rollback is reported and not overwritten; concurrent applies on one destination are serialised) in `test/src/test/java/jenkins/promotion/AtomicApplyTest.java`
- [X] T050 [P] [US2] Integration test `ApplyJournalRecoveryTest` (use `RealJenkinsRule` or a `JenkinsSessionExtension` restart with a journal left on disk → backups restored and created directories removed before jobs load, `ROLLED_BACK` history entry, journal directory empty) in `test/src/test/java/jenkins/promotion/ApplyJournalRecoveryTest.java`

### Implementation for User Story 2

- [X] T051 [P] [US2] Implement `ApplyJournal` (XML at `$JENKINS_HOME/promotion/journal/<applyId>.xml`, fsynced before the first change and after each step, deleted after success or a completed rollback). Follow `data-model.md` `ApplyJournal.steps` (`targetFullName`, `rootDir`, `action: CREATE|UPDATE`, `backupFile` for UPDATE, `writtenSha256`, `done`). File: `core/src/main/java/jenkins/promotion/importing/ApplyJournal.java`
- [X] T052 [US2] Extend `SecretInjector` so that on update, omitted placeholders keep the existing item's stored value at the same element path (FR-012) instead of becoming empty, in `core/src/main/java/jenkins/promotion/bundle/SecretInjector.java`
- [X] T053 [US2] Extend `ImportApplier` with in-place updates and atomicity. Updates use `AbstractItem.updateByXml(Source)` for jobs and folders, and `UNCHANGED` rows are skipped. Add a per-top-level-destination lock, and re-validate against `data-model.md` `Preview.targetHashes`, aborting with "item changed since preview". Write the journal with a backup of each existing `config.xml`. On any exception, roll back in reverse order: delete created items as SYSTEM, and restore backups only if the current hash equals `ApplyJournal.steps.writtenSha256`, otherwise report "changed by someone else, not restored". Treat an `OldDataMonitor` entry for a loaded item as a failure (R-27). Update `PromotionMetrics.importsUpdated`/`importsFailed` and write `UPDATED` history entries. File: `core/src/main/java/jenkins/promotion/importing/ImportApplier.java` (depends on T051, T052)
- [X] T054 [US2] Implement `ApplyJournalRecovery` (`@Initializer(after = PLUGINS_STARTED, before = JOB_CONFIG_ADAPTED)`: restores backup `config.xml` files on disk, deletes directories of created items, deletes the journal, and queues a `ROLLED_BACK` history entry with action `data-model.md` `PromotionHistoryEntry.action`, written once items have loaded) in `core/src/main/java/jenkins/promotion/importing/ApplyJournalRecovery.java` (depends on T051)
- [X] T055 [US2] Update the preview and apply views. Rows the user cannot apply show "you cannot update this item" with Apply disabled for the whole import. Add an "unchanged" badge and an apply-failure page naming the failed item, the reason and the rollback result. Files: `core/src/main/resources/jenkins/promotion/importing/StagedImport/index.jelly`, `core/src/main/resources/jenkins/promotion/importing/StagedImport/failed.jelly` and `core/src/main/resources/jenkins/promotion/importing/Messages.properties`

**Checkpoint**: US1 and US2 both work. Import can create and update atomically, keeping history.

---

## Phase 5: User Story 3 - Promote from a linked dev controller in one step (Priority: P2)

**Goal**: A folder owner links a source controller (identity fetched, SSRF-guarded, fingerprints compared). The source administrator accepts the target with a scope. Users on the target then browse and pull items within that scope through signed, replay-protected requests. Secrets are encrypted to the target, and the same preview/apply flow is used.

**Independent Test**: Link two controllers with a scoped trust, promote a job from the source's allowed folder into the allowed target folder in under two minutes, and confirm that items outside the scope can be neither listed nor pulled (quickstart.md scenarios 7–9).

### Tests for User Story 3 ⚠️

- [X] T056 [P] [US3] Unit test `AddressGuardTest` (loopback, any-local, link-local incl. `169.254.0.0/16` and `fe80::/10`, multicast, `100.64.0.0/10`, broadcast, IPv4-mapped forms refused; RFC 1918/ULA allowed; host/CIDR allow-list honoured) in `core/src/test/java/jenkins/promotion/link/AddressGuardTest.java`
- [X] T057 [P] [US3] Unit test `SignedRequestTest` (sign/verify over exact body bytes; tampered body, wrong key, clock skew > 5 min, timestamp before start time) and `NonceStoreTest` (replay refused, pruning after 10 min, persistence) in `core/src/test/java/jenkins/promotion/link/SignedRequestTest.java` and `core/src/test/java/jenkins/promotion/link/NonceStoreTest.java`
- [X] T058 [P] [US3] Extend `SecretsEnvelopeTest` and `BundleWriterReaderTest` for the `rsa-oaep-sha256+aes-256-gcm` scheme and `SHA256withRSA` integrity (a bundle addressed to another fingerprint → `notAddressedToThisController`; signer key mismatch → `tampered`/`identityChanged`) in `core/src/test/java/jenkins/promotion/bundle/SecretsEnvelopeTest.java` and `core/src/test/java/jenkins/promotion/bundle/BundleWriterReaderTest.java`
- [X] T059 [P] [US3] Integration test `SourceConnectionTesterTest` (with a local test HTTP server and the allow-list: identity found; redirect to `/login` → `signInPage` with status and final URL; no identity → `noIdentity`; unreachable; a redirect to a link-local address → `addressNotAllowed`; the response body never appears in the result, page or logs) in `test/src/test/java/jenkins/promotion/link/SourceConnectionTesterTest.java`
- [X] T060 [P] [US3] Two-controller integration test `SourceProtocolTest` (two `JenkinsRule`s: link + scoped trust; the tree lists only the scope; pulls outside the source scope or into an uncovered target folder → `out_of_scope` shown as "not covered by the trust granted by dev-ci"; replayed body → `replayed`; revoke → immediately `revoked`; untrusted/bad signature; pulled job lands with working secrets and no passphrase; source audit log entry and `onSourceRequest` fired; source key change → `identityChanged`) in `test/src/test/java/jenkins/promotion/SourceProtocolTest.java`

### Implementation for User Story 3

- [X] T061 [P] [US3] Implement `PromotionIdentity` (wraps `InstanceIdentityProvider.RSA`; fingerprint = SHA-256 of the DER public key as colon-separated hex; PEM encode/decode; `isAvailable()`, used to disable the linking/pull/handoff UI with "instance identity not available") in `core/src/main/java/jenkins/promotion/link/PromotionIdentity.java` per research.md R-13
- [X] T062 [P] [US3] Implement `AddressGuard` (resolve the host, refuse the ranges listed in research.md R-14 unless the host or CIDR is in `data-model.md` `PromotionConfiguration.allowedInternalAddresses`) in `core/src/main/java/jenkins/promotion/link/AddressGuard.java`
- [X] T063 [US3] Implement `SourceConnectionTester` (`ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER`; up to 5 manual redirects, each hop checked by `AddressGuard`; `GET <root>/promotion-source/identity` with fallback to the `X-Instance-Identity` header; reads at most 64 KB and never returns or logs the body; reason codes `ok|signInPage|noIdentity|unreachable|tls|timeout|addressNotAllowed|identityChanged`) in `core/src/main/java/jenkins/promotion/link/SourceConnectionTester.java` (depends on T061, T062)
- [X] T064 [US3] Complete `SourceLink` behaviour per `data-model.md` `SourceLink.name` (valid Jenkins name, unique in the folder), `SourceLink.rootUrl` (absolute `http(s)`, normalised with a trailing `/`; a change clears the fingerprint and requires re-confirming), `SourceLink.identityFingerprint`, `SourceLink.publicKeyPem`, `SourceLink.addedBy`, `SourceLink.addedAt` and `SourceLink.lastTest`. Add the effective-sources lookup for a destination (own and ancestor links, closest wins). File: `core/src/main/java/jenkins/promotion/link/SourceLink.java` (and the lookup in `core/src/main/java/jenkins/promotion/link/PromotionFolderSettings.java`) (depends on T013)
- [X] T065 [US3] Add the source-link endpoints to `PromotionFolderAction` (all Item/Configure, crumb-protected): `sources/` page and `/api/json` showing the folder's own fingerprint (FR-017), `sources/add`, `sources/<name>/confirm` (submitted fingerprint must equal the fetched one), `sources/<name>/test`, `sources/<name>/edit` and `sources/<name>/delete`. Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java` and `core/src/main/resources/jenkins/promotion/web/PromotionFolderAction/sources.jelly` and `addSource.jelly` (depends on T063, T064)
- [X] T066 [P] [US3] Implement `TrustedController` and `TrustScopeRule` per `data-model.md` `TrustedController.name`, `TrustedController.fingerprint` (unique), `TrustedController.publicKeyPem` (must hash to `fingerprint`), `TrustedController.rootUrl`, `TrustedController.acceptedBy`, `TrustedController.acceptedAt`, `TrustedController.revoked`, `TrustedController.revokedAt`, `TrustedController.revokedBy`, `TrustedController.scopes` (at least one), `TrustScopeRule.sourceFolder` (`""` = whole controller, needs explicit UI confirmation) and `TrustScopeRule.targetFolders` (≥ 1; prefix match on path segments, case-sensitive, normalised). Files: `core/src/main/java/jenkins/promotion/link/TrustedController.java` and `core/src/main/java/jenkins/promotion/link/TrustScopeRule.java`
- [X] T067 [US3] Implement `TrustedControllersConfiguration` (`GlobalConfiguration`, Overall/Administer; `accept` with `publicKeyPem` or with `fingerprint`+`rootUrl` fetched through `SourceConnectionTester` and compared; `edit`; `revoke` takes effect immediately because checks read the live config; scope matching `covers(sourcePaths, targetFolder)`) and `PromotionManagementLink` (`ManagementLink` at `/manage/promotion/`, with the `trusted/` pages). Files: `core/src/main/java/jenkins/promotion/link/TrustedControllersConfiguration.java`, `core/src/main/java/jenkins/promotion/web/PromotionManagementLink.java` and views `core/src/main/resources/jenkins/promotion/web/PromotionManagementLink/index.jelly` and `trusted.jelly` (depends on T063, T066)
- [X] T068 [P] [US3] Implement `SignedRequest` (JSON envelope `{protocol, type, targetFingerprint, targetRootUrl, destination, items[], ticket, requestId, timestamp}`; `X-Jenkins-Promotion-Signature` SHA256withRSA over the exact body bytes; verification of the clock-skew window and controller start time; signed responses) in `core/src/main/java/jenkins/promotion/link/SignedRequest.java` per contracts/source-protocol.md (depends on T061)
- [X] T069 [P] [US3] Implement `NonceStore` (`$JENKINS_HOME/promotion/nonces.xml`, `requestId → expiresAt` = timestamp + 10 min, lazy pruning on insert, batched save at most every 1 s) per `data-model.md` `NonceStore`, in `core/src/main/java/jenkins/promotion/link/NonceStore.java`
- [X] T070 [US3] Extend `SecretsEnvelope` with `rsa-oaep-sha256+aes-256-gcm` (random AES key wrapped with RSA-OAEP SHA-256/MGF1-SHA-256; `data-model.md` `SecretsHeader.wrappedKey`; `SecretsHeader.recipientFingerprint` must equal this controller's fingerprint, else `notAddressedToThisController`), and `BundleIntegrity` with `SHA256withRSA` signed by the source key and verified against the pinned `SourceLink.publicKeyPem`. Add `requestId` to `BundleManifest` for pulled bundles. Files: `core/src/main/java/jenkins/promotion/bundle/SecretsEnvelope.java`, `core/src/main/java/jenkins/promotion/bundle/BundleIntegrity.java` and `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java` (depends on T061)
- [X] T071 [US3] Implement `PromotionSourceAction` (`UnprotectedRootAction` at `/promotion-source/`). `GET identity` returns the JSON per the contract. `POST tree` and `POST pull` ignore session authentication and run as `ACL.SYSTEM2`. The checks run in the contract order: size/JSON/protocol → trusted → not revoked → signature → clock skew → nonce → type → scope → exists. Errors are returned as `{error, message}`. The tree lists only in-scope items. A pull streams a bundle exported as SYSTEM with `exportedBy = SYSTEM:<targetFingerprint>`, secrets to the target key and an RSA signature. Every call is audit-logged at INFO, `onSourceRequest`/`onExported` are fired and `PromotionMetrics.pulls` is updated. Add `PromotionSourceCrumbExclusion`, limited to the exact prefix `/promotion-source/`. Files: `core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java` and `core/src/main/java/jenkins/promotion/link/PromotionSourceCrumbExclusion.java` (depends on T067–T070, T031)
- [X] T072 [US3] Implement `PullClient` (target side; `ProxyConfiguration` HTTP client with `AddressGuard`; builds and signs `tree`/`pull` requests; verifies the response signature against the pinned key, where a mismatch → `identityChanged` and nothing is staged; maps `out_of_scope` to "not covered by the trust granted by <link name>" and `clock_skew` to a message naming clock skew) in `core/src/main/java/jenkins/promotion/link/PullClient.java` (depends on T068, T070, T064)
- [X] T073 [US3] Add the promote-from endpoints to `PromotionFolderAction` (Item/Create on the destination; shown only when the user holds it and identity is available): `promote-from/<source>/` tree picker page, `tree/api/json?path=`, and `POST promote-from/<source>/pull`, which stages the pulled bundle for the user with `data-model.md` `StagedImport.origin` = `PULL{sourceLinkName, sourceFingerprint, items[]}` and redirects to the standard preview. Also record link name + fingerprint as the history origin. Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java`, `core/src/main/resources/jenkins/promotion/web/PromotionFolderAction/promoteFrom.jelly` and `core/src/main/java/jenkins/promotion/importing/StagedImport.java` (depends on T072)
- [X] T074 [P] [US3] Implement the tree picker script (lazy expansion through `tree/api/json`, multi-select of jobs/folders, refusal message display) in `src/main/js/pages/promotion/tree-picker.js`, imported from `src/main/js/pages/promotion/index.js`
- [X] T075 [US3] Extend `PromotionMaintenance` to prune `NonceStore` entries past their expiry, in `core/src/main/java/jenkins/promotion/PromotionMaintenance.java` (depends on T069)

**Checkpoint**: US3 works. Linked, scoped, signed pulls feed the US1/US2 preview and apply.

---

## Phase 6: User Story 4 - Protected folders and second-person approval (Priority: P2)

**Goal**: Folder owners mark folders as protected. Any import or pull that writes into a protected area becomes a promotion request. A different user with Item/Configure approves it. Approval is bound to the content fingerprint, and changed content reopens the request.

**Independent Test**: Mark a folder protected. As user A, import into it and confirm a request is created and nothing changed. As user A, try to approve (refused). As user B, with Item/Configure, approve and confirm the exact previewed content landed and history shows both users (quickstart.md scenarios 10–11).

### Tests for User Story 4 ⚠️

- [X] T076 [P] [US4] Unit test `PromotionRequestStateTest` (every allowed transition from the `data-model.md` "State transitions" table; terminal states cannot be approved; approval cleared on refresh/reopen) in `core/src/test/java/jenkins/promotion/request/PromotionRequestStateTest.java`
- [X] T077 [P] [US4] Integration test `PromotionRequestTest` (US4 scenarios 1–4, 6, 7: an import into a protected folder or below → request, nothing changed; parent import touching a protected subfolder → request for the highest protected ancestor; the requester cannot approve even with Configure; another user approves → applied, history records requester and approver; approve with a stale fingerprint → 409; withdraw; expiry → `EXPIRED`; unprotecting keeps open requests; approver losing permission → `FAILED`) in `test/src/test/java/jenkins/promotion/PromotionRequestTest.java`
- [X] T078 [P] [US4] Two-controller integration test `LinkedRequestReapprovalTest` (US4 scenario 5: re-pull identical → applied; job changed on the source after approval → back to `OPEN`, approval cleared, nothing applied; source unreachable, revoked or item deleted → `FAILED`, nothing changed) in `test/src/test/java/jenkins/promotion/LinkedRequestReapprovalTest.java`

### Implementation for User Story 4

- [X] T079 [US4] Add `POST setProtected` to `PromotionFolderAction` and `PromotionRootAction` (Item/Configure on the folder, Administer at the root; writes `data-model.md` `PromotionFolderSettings.protectedFolder`) with a toggle on the folder's promotion page. Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java`, `core/src/main/java/jenkins/promotion/web/PromotionRootAction.java` and `core/src/main/resources/jenkins/promotion/web/PromotionFolderAction/index.jelly`
- [X] T080 [US4] Extend `PreviewBuilder` to set `data-model.md` `Preview.protectedFolder` to the highest protected ancestor of any item written (CREATE/UPDATE rows), walking up from each target parent to the root (research.md R-20), in `core/src/main/java/jenkins/promotion/importing/PreviewBuilder.java`
- [X] T081 [P] [US4] Implement `PromotionRequest` (state machine enforcing the transitions and guards in the `data-model.md` "State transitions" table) per `data-model.md` `PromotionRequest.id` (`PR-<yyyyMMdd>-<6 random base32>`), `PromotionRequest.protectedFolder`, `PromotionRequest.destination`, `PromotionRequest.origin`, `PromotionRequest.items`, `PromotionRequest.requester`, `PromotionRequest.state`, `PromotionRequest.preview`, `PromotionRequest.contentFingerprint`, `PromotionRequest.approval`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt` (`createdAt + requestExpiryDays`), `PromotionRequest.updatedAt`, `PromotionRequest.failure` and `PromotionRequest.payload` (secrets `Secret`-encrypted), in `core/src/main/java/jenkins/promotion/request/PromotionRequest.java`
- [X] T082 [US4] Implement `PromotionRequestStore` (`$JENKINS_HOME/promotion/requests/<id>/request.xml` + payload; lookup by protected folder and state; on startup, requests left in `APPLYING` become `FAILED` ("interrupted") after journal rollback) in `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java` (depends on T081)
- [X] T083 [US4] Convert staged imports into requests. When `Preview.protectedFolder` is set, `staged/<id>/apply` creates a request instead of applying: it re-checks FR-009 for the requester, moves the payload, sets the staged state `CONVERTED_TO_REQUEST` (`data-model.md` `StagedImport` lifecycle), fires `onRequestChanged`, updates `PromotionMetrics.requestsOpened` and redirects with `303 → requests/<rid>/`. The Apply button reads "Create request". Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java`, `core/src/main/java/jenkins/promotion/importing/StagedImport.java` and `core/src/main/resources/jenkins/promotion/importing/StagedImport/index.jelly` (depends on T080, T082)
- [X] T084 [US4] Implement `PromotionRequestApprover`. Approve requires the approver ≠ requester (user id compared per `IdResolver`), Item/Configure on `PromotionRequest.protectedFolder` at approval time, and a submitted fingerprint equal to the current `contentFingerprint` (else 409 "content changed, review again"). It records `data-model.md` `PromotionRequest.approval` and goes `APPROVED → APPLYING`. For `PULL` origins it re-pulls through `PullClient`: a mismatch → `OPEN` with the approval cleared, a new preview and `onRequestChanged`; an error → `FAILED`. It applies through `ImportApplier` as the approver (`ACL.as2(approver.impersonate2())`) with full FR-009 checks. Also implement refresh (requester only; re-pull, replace preview and fingerprint, clear approval) and withdraw (requester only). File: `core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java` (depends on T082, T053; re-pull also depends on T072)
- [X] T085 [US4] Add the request endpoints to `PromotionFolderAction`: `requests/` list and `/api/json` (Item/Read; details need ExtendedRead; `state` filter) with a count badge on the side-panel link; `requests/<id>/` page (ExtendedRead on the protected folder, or the requester); `POST approve`, `POST refresh` and `POST withdraw` (crumb-protected). Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java`, `core/src/main/resources/jenkins/promotion/request/PromotionRequest/index.jelly` and `core/src/main/resources/jenkins/promotion/web/PromotionFolderAction/requests.jelly` (depends on T084)
- [X] T086 [US4] Record requester, approver and `requestId` in history entries for applied requests, per `data-model.md` `PromotionHistoryEntry.requester` and `PromotionHistoryEntry.requestId`, in `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java` and `core/src/main/java/jenkins/promotion/importing/ImportApplier.java` (depends on T084)
- [X] T087 [US4] Extend `PromotionMaintenance`: open requests past `data-model.md` `PromotionRequest.expiresAt` → `EXPIRED` (`requestsExpired` metric, `onRequestChanged`); delete payloads 24 h after a terminal state; delete request records after 90 days. File: `core/src/main/java/jenkins/promotion/PromotionMaintenance.java` (depends on T082)

**Checkpoint**: US4 works. Protected folders produce requests, and only a second person can approve exactly the reviewed content.

---

## Phase 7: User Story 5 - Promote to… from the source side (browser handoff) (Priority: P3)

**Goal**: From a source item, **Promote to… → <target>** sends the browser to the target, which fetches a single-use ticketed bundle server-to-server, stages it for the signed-in user and shows the preview. Nothing is applied or requested without the crumb-protected Apply.

**Independent Test**: From the source page, trigger **Promote to…**, land on the target's preview while signed in, confirm nothing was applied, click Apply, and confirm it lands and history shows the target user (quickstart.md scenarios 12–13).

### Tests for User Story 5 ⚠️

- [X] T088 [P] [US5] Two-controller integration test `HandoffTest` (US5 scenarios 1 and 3: the user lands on the destination picker with nothing changed; staging requires Item/Create + crumb; the preview's Apply applies with history showing the target user; protected destination → request; a ticket that is reused, expired or addressed to another target → `bad_ticket`; an unlinked target shows the "Download bundle" passphrase fallback; ExtendedRead-only on the source → no secrets carried) in `test/src/test/java/jenkins/promotion/HandoffTest.java`
- [X] T089 [P] [US5] Extend `ImportCsrfTest` for US5 scenario 2 (a third-party form POST to `/promotion/receive/stage` or `<folder>/promotion/import` with `apply=true` from a session → 403, no request created; `GET /promotion/receive` changes no state) in `test/src/test/java/jenkins/promotion/ImportCsrfTest.java`

### Implementation for User Story 5

- [X] T090 [P] [US5] Implement `HandoffTicket` and its store (in memory + `$JENKINS_HOME/promotion/handoff/<id>/`) per `data-model.md` `HandoffTicket.id` (128-bit random), `HandoffTicket.targetFingerprint`, `HandoffTicket.itemFullName`, `HandoffTicket.exportingUser`, `HandoffTicket.bundleFile`, `HandoffTicket.expiresAt` (10 min) and `HandoffTicket.used` (single-use), with cleanup of expired tickets added to `PromotionMaintenance`. Files: `core/src/main/java/jenkins/promotion/link/HandoffTicket.java` and `core/src/main/java/jenkins/promotion/PromotionMaintenance.java`
- [X] T091 [US5] Add `POST handoff-fetch` to `PromotionSourceAction` (same signed checks; the ticket must be valid, unused, unexpired and addressed to the caller, else `bad_ticket`; returns the ticket's bundle and consumes it) and `PullClient.handoffFetch`. Files: `core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java` and `core/src/main/java/jenkins/promotion/link/PullClient.java` (depends on T090, T071, T072)
- [X] T092 [US5] Implement `PromoteToAction` (source side, `TransientActionFactory<AbstractItem>`, Item/ExtendedRead). `GET promote-to/` lists trusted targets whose scope covers the item, plus a "Download bundle" passphrase fallback for unlinked targets. `POST promote-to/go` (crumb) builds the bundle as the current user under the D1 rules, encrypted to the target key, creates a ticket and returns `302 → <targetRoot>/promotion/receive?source=<fp>&ticket=<id>`. Files: `core/src/main/java/jenkins/promotion/web/PromoteToAction.java` and `core/src/main/resources/jenkins/promotion/web/PromoteToAction/index.jelly` (depends on T090, T067)
- [X] T093 [US5] Add the receive endpoints to `PromotionRootAction`. `GET receive?source=&ticket=` requires authentication (login redirect otherwise), shows a destination picker limited to folders with a confirmed Source Link for that fingerprint where the user has Item/Create, and changes nothing. `POST receive/stage` (crumb, Item/Create) runs a signed `handoff-fetch`, stages for the current user with `data-model.md` `StagedImport.origin` = `HANDOFF{sourceFingerprint, ticketId}`, and returns `303` to the standard preview. Files: `core/src/main/java/jenkins/promotion/web/PromotionRootAction.java`, `core/src/main/resources/jenkins/promotion/web/PromotionRootAction/receive.jelly` and `core/src/main/java/jenkins/promotion/importing/StagedImport.java` (depends on T091)

**Checkpoint**: US5 works. The browser handoff only ever stages, and Apply on the target is the only way to commit.

---

## Phase 8: User Story 6 - Scripted import and folder-level migration (Priority: P3)

**Goal**: Scripts import with `apply=true` using an API token. The CLI offers `export-bundle`, `import-bundle`, `bundle-inspect`, `list-promotion-requests` and `approve-promotion-request` with the same permissions as the UI. A 300+ job folder migrates within SC-004.

**Independent Test**: Run a CLI export of a folder with 300+ jobs and a CLI import with apply on a fresh controller, then run the HTTP import with `apply=true` using an API token. Both succeed and history shows the token's user (quickstart.md scenario 14 and the "HTTP smoke test").

### Tests for User Story 6 ⚠️

- [X] T094 [P] [US6] Integration test `ImportApiTokenApplyTest` (API token + `apply=true` → 200 with a per-item `result`; protected destination → 202 with `requestId`; non-applicable row → 409 with the preview; apply failure → `rolledBack: true`; session + `apply=true` → staged only; history actor = token owner) in `test/src/test/java/jenkins/promotion/ImportApiTokenApplyTest.java`
- [X] T095 [P] [US6] Integration test `PromotionCliTest` with `CLICommandInvoker` (each command's permissions and exit codes `0/1/3/6/4`; passphrase read only from stdin; `bundle-inspect` without a passphrase shows "integrity not verified" and never values; `import-bundle` without `-apply` prints the staged id and URL; `list-promotion-requests -state`; `approve-promotion-request -fingerprint` mismatch → fails) in `test/src/test/java/jenkins/promotion/PromotionCliTest.java`
- [X] T096 [P] [US6] Integration test `LargeFolderBundleTest` (312 jobs in nested folders: export + import + apply via the CLI; every item at its relative path; items the exporter cannot see are absent from the bundle and manifest; bounded heap use during export, i.e. streaming; elapsed time logged against SC-004) in `test/src/test/java/jenkins/promotion/LargeFolderBundleTest.java`

### Implementation for User Story 6

- [X] T097 [US6] Honour `apply=true` in `POST <folder>/promotion/import` and `/promotion/import` only when the request was authenticated with an API token (the `BasicHeaderApiTokenAuthenticator` request attribute). Stage, then either apply (200 with `result[]`), create a request (202 with `requestId`, when `Preview.protectedFolder` is set), refuse (409 with the preview when `Preview.applicable` is false) or report a rolled-back failure (`{failedItem, reason, rolledBack: true}`). Session requests ignore `apply=true`. Files: `core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java` and `core/src/main/java/jenkins/promotion/web/PromotionRootAction.java` (the request path depends on T083)
- [X] T098 [P] [US6] Implement `ExportBundleCommand` (`export-bundle ITEM`; first stdin line = passphrase; bundle to stdout; omitted secrets on stderr; Item/ExtendedRead) in `core/src/main/java/jenkins/promotion/cli/ExportBundleCommand.java` per contracts/cli.md
- [X] T099 [P] [US6] Implement `ImportBundleCommand` (`import-bundle FOLDER` with `/` = root for admins; stdin = passphrase line + bundle bytes; `-apply`; `-preview-format text|json`; exit code 4 with the request id for protected destinations; without `-apply` prints the staged id and `<folder>/promotion/staged/<id>/` URL) in `core/src/main/java/jenkins/promotion/cli/ImportBundleCommand.java`
- [X] T100 [P] [US6] Implement `BundleInspectCommand` (`-passphrase` reads the passphrase line first and verifies integrity, showing secret names but never values; `-format text|json`; needs only Overall/Read) in `core/src/main/java/jenkins/promotion/cli/BundleInspectCommand.java`
- [X] T101 [P] [US6] Implement `ListPromotionRequestsCommand` (`list-promotion-requests FOLDER -state … -format text|json`; Item/Read) in `core/src/main/java/jenkins/promotion/cli/ListPromotionRequestsCommand.java` (depends on T082 from US4)
- [X] T102 [P] [US6] Implement `ApprovePromotionRequestCommand` (`approve-promotion-request FOLDER ID [-fingerprint FP]`; outcome `APPLIED`, `REOPENED` or `FAILED: reason`; Item/Configure on the protected folder and not the requester) in `core/src/main/java/jenkins/promotion/cli/ApprovePromotionRequestCommand.java` (depends on T084 from US4)
- [X] T103 [US6] Check that the large-folder path streams. Make sure `BundleWriter` and `BundleReader` never buffer whole entries beyond the single-config limit, that `PreviewBuilder` computes diffs lazily for large bundles (diff rendered on demand per row), and that `ImportApplier` journals incrementally. Files: `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java`, `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` and `core/src/main/java/jenkins/promotion/importing/PreviewBuilder.java` (depends on T096)

**Checkpoint**: All user stories work on their own.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Observability, documentation, hygiene and end-to-end validation across all stories

- [X] T104 [P] Expose `PromotionMetrics` at `GET /manage/promotion/api/json` (Overall/Administer) through `PromotionManagementLink`, and check that every story increments its counters, in `core/src/main/java/jenkins/promotion/web/PromotionManagementLink.java`
- [X] T105 [P] Add `help-*.html` inline help for the export form, import form, source link form, trust scope form and protected-folder toggle under `core/src/main/resources/jenkins/promotion/web/` and `core/src/main/resources/jenkins/promotion/link/`
- [X] T106 [P] Integration test `SecretLeakTest` (after scenarios covering export, import, pull, request and history, no passphrase or secret value appears in logs captured with `LoggerRule` at FINE, in `promotion/staging`, request payload XML, history files or journal files) in `test/src/test/java/jenkins/promotion/SecretLeakTest.java`
- [X] T107 [P] Integration test `PromotionVisibilityTest` (FR-037: each action/link is rendered only for users holding its permission; D8 history detail needs ExtendedRead) in `test/src/test/java/jenkins/promotion/PromotionVisibilityTest.java`
- [X] T108 [P] Add `vitest` tests for the preview toggles and the tree picker in `src/main/js/pages/promotion/preview.test.js` and `src/main/js/pages/promotion/tree-picker.test.js`
- [X] T109 Review the API surface: every class in `core/src/main/java/jenkins/promotion/**` is `@Restricted(NoExternalUse.class)` except `PromotionListener`, `PromotionEvent` and `CredentialIdResolver` (which get `@since TODO` and Javadoc), and every web method is annotated so the Stapler routing allow-list accepts it
- [X] T110 Run `mvn spotless:apply`, `mvn -pl core spotbugs:check`, `yarn lint` and `yarn test`, and fix the findings across `core/src/main/java/jenkins/promotion/` and `src/main/js/pages/promotion/`
- [X] T111 Run the quickstart.md "Automated tests" commands and manual scenarios 1–14 and the HTTP smoke test against two `hpi:run` controllers, and record any deviation in `specs/001-job-bundle-promotion/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US1 (Phase 3, P1)**: Depends on Foundational only. This is the MVP.
- **US2 (Phase 4, P1)**: Depends on US1 (extends `ImportApplier`, `SecretInjector` and the preview views).
- **US3 (Phase 5, P2)**: Depends on US1 (bundle format, staging, preview, apply). Works without US2, but promotion onto existing production jobs needs US2.
- **US4 (Phase 6, P2)**: Depends on US1 and US2 (atomic apply). For uploaded bundles it is independent of US3; the linked-source re-pull (T084 re-pull branch, T078) needs US3.
- **US5 (Phase 7, P3)**: Depends on US1 and US3 (trust, signed protocol, `PullClient`). Requests into protected folders need US4.
- **US6 (Phase 8, P3)**: The `apply=true` path, `export-bundle`, `import-bundle` and `bundle-inspect` depend on US1/US2 only. The request return (202 / exit code 4), `list-promotion-requests` and `approve-promotion-request` depend on US4.
- **Polish (Phase 9)**: Depends on the stories that are delivered.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─> US2 ─┬─> US4 ──┬─> US6 (request parts)
                            │        │         └─> US5 (protected destination)
                            ├─> US3 ─┼─> US4 (linked re-pull)
                            │        └─> US5
                            └─> US6 (export/import/inspect/apply=true)
```

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Models (manifest, header, preview, request, trust) before services (reader/writer, builder, applier, approver)
- Services before web actions, CLI commands and views
- Story complete (checkpoint) before moving to the next priority

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001
- Foundational: T007–T012, T014 and T015 in parallel; T006 and T013 are independent single files too
- US1: all tests T016–T024 in parallel; models T025, T026, T028, T029, T030, T033–T036, T040 and T045 in parallel
- US2: tests T047–T050 in parallel; T051 in parallel with T052
- US3: tests T056–T060 in parallel; T061, T062, T066, T068, T069 and T074 in parallel
- US4: tests T076–T078 in parallel; T081 in parallel with T079/T080
- US5: tests T088/T089 and T090 in parallel
- US6: tests T094–T096 in parallel; CLI commands T098–T102 in parallel (separate files)
- Polish: T104–T108 in parallel
- With more developers: once US1 is done, US2 and US3 can proceed in parallel, because they touch different files except `StagedImport.java` (US3 T073 adds only the `PULL` origin)

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit test BundleWriterReaderTest in core/src/test/java/jenkins/promotion/bundle/BundleWriterReaderTest.java"
Task: "Unit test SecretsEnvelopeTest in core/src/test/java/jenkins/promotion/bundle/SecretsEnvelopeTest.java"
Task: "Unit test BundleLimitsTest in core/src/test/java/jenkins/promotion/bundle/BundleLimitsTest.java"
Task: "Integration test ExportPermissionTest in test/src/test/java/jenkins/promotion/ExportPermissionTest.java"
Task: "Integration test ImportFlowTest in test/src/test/java/jenkins/promotion/ImportFlowTest.java"

# Launch the independent models together:
Task: "Implement BundleManifest in core/src/main/java/jenkins/promotion/bundle/BundleManifest.java"
Task: "Implement SecretsHeader in core/src/main/java/jenkins/promotion/bundle/SecretsHeader.java"
Task: "Implement ConfigDiff in core/src/main/java/jenkins/promotion/importing/ConfigDiff.java"
Task: "Implement Preview/PreviewRow/PreviewWarning in core/src/main/java/jenkins/promotion/importing/"
```

## Parallel Example: User Story 2

```bash
Task: "Integration test ImportUpdateInPlaceTest in test/src/test/java/jenkins/promotion/ImportUpdateInPlaceTest.java"
Task: "Integration test AtomicApplyTest in test/src/test/java/jenkins/promotion/AtomicApplyTest.java"
Task: "Integration test ApplyJournalRecoveryTest in test/src/test/java/jenkins/promotion/ApplyJournalRecoveryTest.java"
Task: "Implement ApplyJournal in core/src/main/java/jenkins/promotion/importing/ApplyJournal.java"
```

## Parallel Example: User Story 3

```bash
Task: "Unit test AddressGuardTest in core/src/test/java/jenkins/promotion/link/AddressGuardTest.java"
Task: "Two-controller test SourceProtocolTest in test/src/test/java/jenkins/promotion/SourceProtocolTest.java"
Task: "Implement PromotionIdentity in core/src/main/java/jenkins/promotion/link/PromotionIdentity.java"
Task: "Implement AddressGuard in core/src/main/java/jenkins/promotion/link/AddressGuard.java"
Task: "Implement TrustedController/TrustScopeRule in core/src/main/java/jenkins/promotion/link/"
Task: "Implement NonceStore in core/src/main/java/jenkins/promotion/link/NonceStore.java"
```

## Parallel Example: User Story 4

```bash
Task: "Unit test PromotionRequestStateTest in core/src/test/java/jenkins/promotion/request/PromotionRequestStateTest.java"
Task: "Integration test PromotionRequestTest in test/src/test/java/jenkins/promotion/PromotionRequestTest.java"
Task: "Implement PromotionRequest in core/src/main/java/jenkins/promotion/request/PromotionRequest.java"
```

## Parallel Example: User Story 5

```bash
Task: "Two-controller test HandoffTest in test/src/test/java/jenkins/promotion/HandoffTest.java"
Task: "Implement HandoffTicket in core/src/main/java/jenkins/promotion/link/HandoffTicket.java"
```

## Parallel Example: User Story 6

```bash
Task: "Implement ExportBundleCommand in core/src/main/java/jenkins/promotion/cli/ExportBundleCommand.java"
Task: "Implement ImportBundleCommand in core/src/main/java/jenkins/promotion/cli/ImportBundleCommand.java"
Task: "Implement BundleInspectCommand in core/src/main/java/jenkins/promotion/cli/BundleInspectCommand.java"
Task: "Implement ListPromotionRequestsCommand in core/src/main/java/jenkins/promotion/cli/ListPromotionRequestsCommand.java"
Task: "Implement ApprovePromotionRequestCommand in core/src/main/java/jenkins/promotion/cli/ApprovePromotionRequestCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run the US1 tests and quickstart.md scenarios 1–3
5. Demo: export/import with portable secrets and a preview already replaces the `get-job | create-job` scripts (G2)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → export/import/preview/create (MVP)
3. US2 → in-place update and atomic apply (production-usable, G3)
4. US3 → linked, scoped pulls (G1, G7)
5. US4 → protected folders and approvals (G5)
6. US5 → browser handoff convenience
7. US6 → API-token apply, CLI and bulk migration
8. Each increment is validated at its checkpoint without breaking the earlier stories

### Parallel Team Strategy

1. The team completes Setup + Foundational + US1 together (shared bundle core)
2. Then: Developer A on US2, Developer B on US3, Developer C on the US6 CLI export/import/inspect commands
3. After US2 (and US3 for re-pull): US4; after US3: US5; finally the US6 request commands and Polish

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- `data-model.md` is the canonical source for field constraints; tasks cite `Entity.field` instead of repeating them
- Decision taken without a reviewer: tests are included because plan gate G-7 and quickstart.md require them, even though the spec does not explicitly ask for TDD
- Decision taken without a reviewer: `PromotionIdentity`, `PromotionManagementLink`, `SecretsHeader`, `ItemPaths`, `SafeXml`, `PromotionLog` and `HandoffTicket` are small classes not listed in plan.md's source tree. They were added to keep responsibilities separate and to give `/manage/promotion/` (named in contracts/http-api.md) an owner
- Decision taken without a reviewer: `PromotionFolderSettings` and a plain `SourceLink` holder sit in Foundational so that US4 (protected flag) does not depend on US3
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own
- Decision taken during implementation: `PromotionConfiguration` uses the default global configuration category, so its section appears on `/manage/configure` as contracts/http-api.md and T015 require (T006 mentioned the Security category, which renders on a different page)
- Decision taken during implementation: `ApplyJournalRecovery` runs at `@Initializer(after = PLUGINS_STARTED, before = SYSTEM_CONFIG_ADAPTED)`. Jobs are loaded by the `JOB_CONFIG_ADAPTED` milestone itself, so recovering "before job load" requires the earlier milestone (T054 said `before = JOB_CONFIG_ADAPTED`). The `ROLLED_BACK` history entry is written straight to the item directory on disk
- Decision taken during implementation: JSON inside bundles and signed protocol messages uses an in-house strict codec (`jenkins.promotion.bundle.Json`) instead of json-lib, because json-lib reinterprets string values that look like JSON (e.g. `"[abc]"`), which would break digests and signatures. Preview JSON is written with Stapler's exporter for the same reason
- Decision taken during implementation: passphrase exports always use the `pbkdf2-sha256+aes-256-gcm` scheme, even when the bundle has no secrets, so that the HMAC integrity check (and `wrongPassphrase`) works uniformly; `none` is only produced for recipient bundles without secrets
- Decision taken during implementation: bundle validation maps a manifest item whose parent folder is not in the bundle to `invalidItemName`, ZIP entries not named by the manifest to `unsafeEntry`, entries named by the manifest but missing to `tampered`, and an exceeded compression ratio to `tooLarge`
- Decision taken during implementation: unloadable configuration (missing plugin classes) is detected before writing by a dry-run `Items.XSTREAM2.fromXML` plus `OldDataMonitor` inspection; the dry-run's `OldDataMonitor` entry is removed afterwards
- Decision taken during implementation: the FIPS minimum passphrase length uses `jenkins.security.FIPS140.useCompliantAlgorithms()`
- Decision taken during implementation: the vitest tests (T108) live in `src/test/js/promotion-preview.test.js` and `src/test/js/promotion-tree-picker.test.js`, because the repository's vitest configuration only collects tests from `src/test/js/`
- Decision taken during implementation: `PromoteToAction` is shown only when at least one non-revoked trusted controller is configured (otherwise there is nothing to promote to and the export link already offers the download); `PromotionRootAction` has no side-panel icon and is reached from Manage Jenkins » Job Promotion and from links
- Decision taken during implementation: trust scopes are entered as the JSON list described in contracts/http-api.md (`[{sourceFolder, targetFolders[]}]`) in a text area with inline help, rather than a dynamic form
- Decision taken during implementation: `handoff-fetch` additionally checks that the ticket's item and the requested destination are covered by a trust scope rule of the calling controller (`out_of_scope` otherwise), consistent with `tree`/`pull`
- Decision taken during implementation: the Manage Jenkins page is at `/manage/job-promotion/` (metrics at `/manage/job-promotion/api/json`) instead of `/manage/promotion/`, because `/manage/<token>` falls back to `Jenkins.getDynamic`, where the root `PromotionRootAction` (`/promotion/`) already owns the name `promotion`
- Decision taken during implementation: Jelly views reached through `do*` methods are named differently from their URL tokens (`importForm`, `sourcesPage`, `requestsPage`, `receiveForm`, `trustedPage`), so that Stapler cannot render them directly and bypass the permission checks in the Java methods; inline help (T105) is included as `help-*.jelly` fragments under `core/src/main/resources/jenkins/promotion/web/<Action>/`
- Decision taken during implementation: the dry-run load that detects unloadable configuration runs as SYSTEM, because `OldDataMonitor` only records problems for SYSTEM/administrators
- Decision taken during implementation: the JUnit harness runs one Jenkins per JVM, so the "two-controller" tests (T060, T078, T088) use one controller acting as both source and target: it trusts its own fingerprint and links its folders to its own root URL. All calls still go over HTTP through the signed `/promotion-source/` protocol; identity changes are simulated. `ApplyJournalRecoveryTest` lives in `test/src/test/java/jenkins/promotion/importing/` to use package-private `ApplyJournal` methods
