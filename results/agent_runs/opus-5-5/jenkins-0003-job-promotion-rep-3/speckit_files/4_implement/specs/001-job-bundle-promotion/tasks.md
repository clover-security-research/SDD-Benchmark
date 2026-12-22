---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan's gate G-1 requires tests with every change (unit tests in `core/src/test`, functional tests in `test/`), and quickstart.md defines the validation scenarios (S1–S18, S-SEC-1..6, S-REC) that these tasks reference. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task names its exact file path(s)
- Citations of the form `data-model.md` → `Entity.field` point to the canonical field definition and its constraints. Follow the cited definition; tasks restate a constraint only when they narrow or add to it.

## Path Conventions

- Java production code: `core/src/main/java/jenkins/promotion/…` (abbreviated below as `…/promotion/`)
- Jelly views, `Messages.properties`, help files: `core/src/main/resources/jenkins/promotion/…`
- Unit tests: `core/src/test/java/jenkins/promotion/…`
- Functional tests (JenkinsRule, MockFolder, RealJenkinsExtension): `test/src/test/java/jenkins/promotion/…`
- Front end: `src/main/js/pages/promotion/…`, `src/main/scss/pages/_promotion.scss`, Vitest in `src/test/js/…`. **Correction to plan.md**: the plan names `war/src/main/js` and `war/src/main/scss`, but this repository keeps its front-end sources at the root `src/main/js` and `src/main/scss`, and registers entries in `webpack.config.js`.

## Decisions made while generating tasks

Nobody was available to answer questions, so these decisions were made here. They extend plan.md and data-model.md without contradicting them:

1. **URL ownership**: there is one URL-owning action named `promotion` per item. For any item this is `ExportAction`, which serves the export page. For item groups it also delegates `import`, `staged`, `sources`, `protection` and `requests` to `FolderImportAction`. Menu entries are separate, link-only `PromotionLinkAction`s (FR-040). The controller root uses `PromotionRootAction` (a `RootAction` named `promotion`), which delegates root-level import paths to `FolderImportAction` for `Jenkins` and delegates `handoff` to `HandoffReceiver`.
2. **New helper classes** not listed in plan.md: `InstanceIdentityKeys`, `PromotionStorage`, `PromotionEvent`, `PromotionActionFactory`, `PromotionLinkAction`, `PromotionRootAction`, `ManifestItem`, `Preview`, `SourceRef`, `PermissionEvaluator`, `WarningCollector`, `CredentialsLookup`, `ApplyRecoveryMonitor`, `ServedPullRecord`, `SourceLinksPage`, `FolderRequestsView` and `PassphraseStdin`. All except `PromotionEvent` are `@Restricted(NoExternalUse.class)`. `PromotionEvent` is public because the public `PromotionListener` exposes it.
3. **`CredentialsLookup`** is an internal (`NoExternalUse`) hook that core does not implement. Without an implementation, the preview emits `CREDENTIALS_UNVERIFIABLE`. Functional tests register a `@TestExtension` so `MISSING_CREDENTIAL` can be tested (S5).
4. **Hand-off target URL**: data-model.md gives `TrustedController` no URL, but **Promote to…** has to know where to send the browser. An optional `rootUrl` is added to `TrustedController`. It is filled from the `url` parameter that the accept form already takes (contracts/http-api.md), or entered when editing. Only trusted controllers that have a `rootUrl` are offered in **Promote to…**.
5. **Missing instance identity** (research.md R-06 risk): when `InstanceIdentityKeys` is unavailable, exports write `source.fingerprint` as `null`, while linking, pull and hand-off are disabled with a message. Passphrase bundles still work.
6. **Staging cleanup** lives in `RequestExpiryWork`, as plan.md says. It is created in US1 (staging purge, FR-016) and extended in US3 (request expiry).


## Decisions made during implementation

Nobody was available to answer questions during `/speckit-implement` either, so these decisions were recorded here:

7. **JSON codec (T019)**: bundle files and the JSON responses use a small strict codec, `…/promotion/bundle/StrictJson.java`, instead of json-lib. json-lib silently turns strings that look like JSON (`"[1]"`, `"null"`) into other types, which breaks the exact-bytes rules for `manifest.json` (the AAD and the signed payload) and the strict identity-page schema.
8. **Multi-item pulls**: a pull of several sibling items exports them with their common parent as `exportRoot` and no `.` item, so `<relPath>` maps to `D/<relPath>`. A single-item export still uses `.` → `D/<short name>` as in contracts/bundle-format.md.
9. **Request transitions**: `refresh` and `withdraw` are also accepted from `failed` (not only `open`), so that a requester can recover from, or give up on, a failed apply. `PromotionRequestStateTest` encodes the full table.
10. **Content fingerprints** renumber placeholders in order of appearance before hashing, so two exports of the same content have equal fingerprints even though their secret IDs differ.
11. **Hand-off reachability**: `PromotionRootAction` is an `UnprotectedRootAction` so that an anonymous browser can deliver `POST /promotion/handoff`; every other path under it (the root import pages) checks Overall/Read, and the import itself needs Overall/Administer. The hand-off form posts `multipart/form-data` to avoid servlet form-size limits for large base64 bundles. The claim token is `<stagedId>.<random>`; only its SHA-256 is stored.
12. **CLI exit codes**: `import-bundle` without `-apply` exits `1` when the preview has blocked rows (the rows explain why), `0` otherwise. Request commands map HTTP-like refusals to `3` (403/404) and `4` (409).
13. **History entry view**: the entry detail page is `…/history/PromotionHistoryAction/EntryView/index.jelly` (Stapler resolves views per class) rather than `entry.jelly`; entries are numbered from 1 = oldest so URLs stay stable as new entries are added. Its manifest and diff text reuse the masked diff produced at apply time.
14. **Two-controller tests**: `LinkedPullTest`, `RequestRepullTest`, `HandoffTest` and `NoSecretLeakageTest` run the real signed HTTP protocol against a single JenkinsRule controller that trusts and links itself (`PromotionTestSupport.selfLink`), instead of `RealJenkinsExtension` with two JVMs; `ApplyRecoveryTest` uses `JenkinsSessionExtension` restarts and a journal left in progress to simulate the crash. Every code path (signature, scope, nonce, recipient checks) is exercised the same way.
15. **Export page view** is `export/ExportAction/index.jelly` (per T039), and preview/diff fragments shared by staged imports, requests and history live in `importing/Preview/{rows,diff}.jelly`.
16. **Endpoints that receive POSTs on their exact URL** (`/promotion/handoff`, `{item}/promotion/promoteTo`) are Stapler action methods (`doHandoff`, `doPromoteTo`) that delegate to `HandoffReceiver` and `PromoteToAction`, not getters. A getter plus `doIndex` would make Stapler answer `302` with a trailing slash, which loses the POST body and breaks both the crumb exclusion (exact path only) and the auto-submitted hand-off form.
17. **Static analysis**: `File` paths built from validated identifiers (staged/request UUIDs, `Jenkins.checkGoodName`-checked bundle path segments) or internal names carry a method-level `@SuppressFBWarnings("PATH_TRAVERSAL_IN")` with that justification. The accessors of `PromotionRequest` fields that change under its lock are `synchronized`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, message bundles, front-end entry and test helpers

- [X] T001 Create the package skeleton with package javadoc in `core/src/main/java/jenkins/promotion/package-info.java` and in a `package-info.java` for each subpackage `bundle`, `bundle/crypto`, `export`, `importing`, `link`, `handoff`, `protect`, `history` and `cli`, per plan.md "Project Structure"
- [X] T002 [P] Create `core/src/main/resources/jenkins/promotion/Messages.properties` with the user-visible strings, using these exact texts: "passphrase does not match", "this controller has not been authorised to pull into this folder", "source identity changed", "source unreachable", "re-preview required", "another import is in progress for {0}", "split this import; it touches protected folders {0} and {1}", "secrets not included", "cannot verify credentials". Also add the action labels (Export bundle, Import bundle, Promote from…, Promote to…, Linked sources, Protection, Promotion requests, Promotion history, Trusted controllers), and create `core/src/main/resources/jenkins/promotion/cli/Messages.properties` for the CLI help text listed in contracts/cli.md
- [X] T003 [P] Create the front-end entry `src/main/js/pages/promotion/index.js` (empty module) and `src/main/scss/pages/_promotion.scss`, register `@use "promotion";` in `src/main/scss/pages/_index.scss`, and add the `pages/promotion` entry to `webpack.config.js`
- [X] T004 [P] Create the unit-test helper `core/src/test/java/jenkins/promotion/TestBundles.java`. It builds raw ZIP bundles: valid, `..` traversal, absolute path, backslash, NUL, symlink Unix mode bits in the extra field, duplicate names, 10,001 entries, a >100:1 compression-ratio bomb, an 11 MB `config.xml`, a missing or invalid `manifest.json`, an unknown major `formatVersion`, an unlisted entry, a child listed before its parent, and a `configSha256` mismatch
- [X] T005 [P] Create the functional-test helper `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`. It provides: MockFolder tree builders; a FreeStyle job whose `PasswordParameterDefinition` default holds a known `Secret`; a `MockAuthorizationStrategy` with users `admin` (Administer), `alice` (Configure), `bob` (ExtendedRead only), `carol` (Create only on a folder) and `dave` (Configure, the second approver); a capturing `java.util.logging` handler at `ALL`; and helpers that POST multipart imports with a crumb or an API token

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The bundle format library, crypto, content fingerprints, global configuration, events, statistics, folder settings storage, history storage and routing skeleton that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundation

- [X] T006 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/crypto/PassphraseCipherTest.java`: round trip; wrong passphrase fails the GCM tag check; an envelope with fewer than 600,000 iterations is rejected; salt and nonce are unique per call; changing the manifest bytes (AAD) breaks decryption
- [X] T007 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/BundleManifestTest.java`: JSON round trip; rejects an unknown major `formatVersion`, empty or duplicate `items[].path`, a child before its parent, and `IDENTITY` without `recipientFingerprint`; ignores unknown optional fields
- [X] T008 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/BundleReaderTest.java`: every bundle from `TestBundles` in the S-SEC-1 list is rejected before any entry is extracted, and sizes are measured while reading (header values are not trusted); a valid bundle yields the manifest and item streams
- [X] T009 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/SecretExtractorTest.java`: `Secret` ciphertexts become `{{jenkins-bundle-secret:<id>}}`, IDs match `[a-z0-9]{1,16}` and are unique; the redaction mode yields `********` exactly like `ExtendedReadRedaction.applyAll`; `<credentialsId>` values are untouched (FR-006); `BundleSecrets` substitution puts target-encrypted values back
- [X] T010 [P] Unit test `core/src/test/java/jenkins/promotion/bundle/ContentFingerprintTest.java`: equal fingerprints exactly when both the config and the secret values are equal; a changed secret changes the fingerprint; the per-secret HMACs show which secrets changed
- [X] T011 [P] Functional test `test/src/test/java/jenkins/promotion/protect/FolderPromotionSettingsStoreTest.java`: settings persist across restart, follow a folder rename or move (`onLocationChanged`), are removed on delete, and never appear in the folder's `config.xml`
- [X] T012 [P] Functional test `test/src/test/java/jenkins/promotion/PromotionListenerTest.java`: a listener that throws is logged at `WARNING` and does not affect the operation; other listeners still receive the event
- [X] T013 [P] Functional test `test/src/test/java/jenkins/promotion/history/PromotionHistoryStoreTest.java`: entries are capped at 500 (newest kept), and `promotion-history.xml` moves with the item on rename and is deleted with it

### Implementation for Foundation

- [X] T014 [P] Implement `…/promotion/PromotionConfiguration.java` (`GlobalConfiguration`, Security category, `@DataBoundSetter`s, Administer-only) with `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly` and help files. Fields: data-model.md → `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays`, `PromotionConfiguration.additionalRedirectHosts`
- [X] T015 [P] Implement the public API `…/promotion/PromotionEvent.java` (immutable payload classes `Exported`, `PullServed`, `ImportApplied`, `RequestEvent` with `time`, `userId`, `source`, `destination`, `items`, `outcome`) and `…/promotion/PromotionListener.java` per contracts/extension-points.md. Include a restricted static `fire(...)` helper that calls listeners synchronously after commit and catches and logs exceptions at `WARNING`. Payloads never carry secrets, passphrases or XML. Mark both `@since TODO`
- [X] T016 [P] Implement `…/promotion/PromotionStatistics.java`, persisted to `promotion/statistics.xml`, with thread-safe increments. Fields: data-model.md → `PromotionStatistics` counters (`bundlesExported`, `importsCreatedItems`, `importsUpdatedItems`, `pullsServed`, `pullsPerformed`, `requestsOpened`, `requestsApproved`, `requestsExpired`) and `PromotionStatistics.previewToApplyMillis`
- [X] T017 [P] Implement `…/promotion/PromotionStorage.java`: resolves `$JENKINS_HOME/promotion/` subdirectories and creates `staging`, `requests` and `journals` owner-only (POSIX `rwx------` where supported), per the data-model.md on-disk layout
- [X] T018 [P] Implement `…/promotion/bundle/crypto/InstanceIdentityKeys.java`: the own key pair from `InstanceIdentityProvider.RSA`, `isAvailable()`, the SHA-256 colon-hex fingerprint over DER `SubjectPublicKeyInfo`, the legacy `KeyUtils.fingerprint`, and public-key parsing from base64 DER (research.md R-06). Fingerprint format: data-model.md → `BundleManifest.source.fingerprint`
- [X] T019 [P] Implement `…/promotion/bundle/BundleManifest.java` and `…/promotion/bundle/ManifestItem.java` with json-lib (`net.sf.json`) (de)serialisation and validation, following contracts/bundle-format.md "manifest.json" and its reader rejection rules. Fields: data-model.md → `BundleManifest.formatVersion`, `BundleManifest.bundleId`, `BundleManifest.exportRoot`, `BundleManifest.items`, `BundleManifest.source.rootUrl`, `BundleManifest.source.fingerprint`, `BundleManifest.exportedBy`, `BundleManifest.exportedAt`, `BundleManifest.plugins`, `BundleManifest.secretsMode`, `BundleManifest.recipientFingerprint`, `BundleManifest.omittedCount`, `ManifestItem.path`, `ManifestItem.type`, `ManifestItem.secretsRedacted`, `ManifestItem.secretIds`, `ManifestItem.configSha256`
- [X] T020 [P] Implement `…/promotion/bundle/crypto/PassphraseCipher.java` (PBKDF2WithHmacSHA256 + AES/GCM/NoPadding, FIPS-compatible, research.md R-05). Fields: data-model.md → `SecretsEnvelope.kdf`, `SecretsEnvelope.cipher`, `SecretsEnvelope.aad`, `SecretsEnvelope.ciphertext`. On top of the canonical rule, the passphrase char array is zeroed after key derivation
- [X] T021 Implement `…/promotion/bundle/BundleSecrets.java`: the `secrets.json` envelope model and JSON, and placeholder substitution that replaces each `{{jenkins-bundle-secret:<id>}}` with `Secret.fromString(plain).getEncryptedValue()` under the target key (research.md R-04). Fields: data-model.md → `SecretsEnvelope.mode` (`PASSPHRASE` only in this task; `IDENTITY` is added in T066), `SecretsEnvelope.wrappedKey` (null for `PASSPHRASE`), `ManifestItem.secretIds`. Depends on T019 and T020
- [X] T022 [P] Implement `…/promotion/bundle/SecretExtractor.java`, which detects matches of `Secret.ENCRYPTED_VALUE_PATTERN` that `Secret.decrypt` accepts and produces either placeholders plus an in-memory secrets map, or `ExtendedReadRedaction.applyAll` output. Fields: data-model.md → `ManifestItem.secretIds`, `ManifestItem.secretsRedacted`
- [X] T023 [P] Implement `…/promotion/bundle/ContentFingerprint.java` with `HMACConfidentialKey("jenkins.promotion.content")`, providing per-item fingerprints, per-secret HMACs and the bundle fingerprint. Definitions: data-model.md → `ContentFingerprint`, `Bundle.bundleFingerprint`, `PreviewRow.secretChanges`
- [X] T024 Implement `…/promotion/bundle/BundleWriter.java`, a streaming `ZipOutputStream` writer that writes `manifest.json` first, then `items/<relPath>/config.xml` entries, then `secrets.json`, with a hook for an optional `manifest.sig` (used in US2) and computing `configSha256` while writing. Fields: data-model.md → `Bundle.manifest`, `Bundle.items`, `Bundle.secrets`, `Bundle.signature`, `ManifestItem.configSha256`. Depends on T019 and T021
- [X] T025 Implement `…/promotion/bundle/BundleReader.java`, a validating `ZipFile` reader that applies every rule in research.md R-03 and contracts/bundle-format.md "Limits", then checks each path segment with `Jenkins.checkGoodName`. Fields: data-model.md → `Bundle.manifest`, `Bundle.items`, `Bundle.secrets`, `Bundle.signature`, `BundleManifest.formatVersion`, `BundleManifest.items`, `ManifestItem.path`, `ManifestItem.configSha256`, `PromotionConfiguration.maxBundleSizeMb`. Depends on T014, T019 and T021
- [X] T026 [P] Implement the data classes `…/promotion/link/SourceLink.java` and `…/promotion/protect/FolderPromotionSettings.java`. Fields: data-model.md → `SourceLink.name`, `SourceLink.rootUrl`, `SourceLink.fingerprint`, `SourceLink.publicKey`, `SourceLink.addedBy`, `SourceLink.addedAt`, `SourceLink.confirmedAt`, `SourceLink.status`, `FolderPromotionSettings.protectedFolder`, `FolderPromotionSettings.sources`
- [X] T027 Implement `…/promotion/protect/FolderPromotionSettingsStore.java`: persists `promotion/folders.xml` keyed by folder full name (`""` = root), and adds a nested `ItemListener` for `onLocationChanged` and `onDeleted` (research.md R-11). This store is the only reader and writer of data-model.md → `FolderPromotionSettings.protectedFolder` and `FolderPromotionSettings.sources`. Depends on T026 and T017
- [X] T028 [P] Implement `…/promotion/history/PromotionHistory.java` (with nested or sibling `PromotionHistoryEntry`), stored at `<item rootDir>/promotion-history.xml` via `XmlFile`/`AtomicFileWriter`, with `record(Item, entry)` and read accessors. Fields: data-model.md → `PromotionHistoryEntry.time`, `PromotionHistoryEntry.kind`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.user`, `PromotionHistoryEntry.requester`, `PromotionHistoryEntry.approver`, `PromotionHistoryEntry.source`, `PromotionHistoryEntry.outcome`, `PromotionHistoryEntry.manifest`, `PromotionHistoryEntry.diff` (cap per data-model.md)
- [X] T029 [P] Implement the routing skeleton: `…/promotion/PromotionActionFactory.java` (`TransientActionFactory<Item>`), `…/promotion/PromotionLinkAction.java` (link-only action whose label, icon and relative URL are null unless a permission predicate passes on every request, FR-040) and `…/promotion/PromotionRootAction.java` (`RootAction` named `promotion` with a null icon), as described in "Decisions made while generating tasks" item 1

**Checkpoint**: Foundation ready. The bundle library, crypto and storage are unit tested, so user-story work can begin.

---

## Phase 3: User Story 1 - Export a job or folder and import it on another controller with a preview (Priority: P1) 🎯 MVP

**Goal**: Export items as a passphrase-protected bundle, then import them into any folder through a staged preview (create/update/unchanged/blocked, masked diff, warnings) and an all-or-nothing apply that updates existing items in place. This works through the UI, the HTTP API and the CLI.

**Independent Test**: On two independent controllers, export a job with a stored password default and import it into `sandbox/`; check the preview, apply, and confirm the secret is intact; repeat against an existing job with 412 builds and confirm its history and next build number are kept (quickstart.md S1–S8, S-SEC-2, S-SEC-3, S-SEC-6, S-REC).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T030 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/importing/ExportImportTest.java` covering S1, S2, S3 (312 nested jobs, preview ≤ 60 s), S5 (warnings, with a `@TestExtension` `CredentialsLookup`), S6 (ExtendedRead exporter → `********` and "secrets not included"). It also checks: new items start at build 1 (FR-013); target items not in the bundle are untouched; a type conflict (folder vs job) produces a `TYPE_CONFLICT` row that blocks apply; the `.` root path maps to `D/<exportRoot short name>`
- [X] T031 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/importing/AtomicApplyTest.java` covering S4: fault injection after the k-th write for every k leaves the target in its pre-import state and names the failing item. It also checks that a concurrent change between preview and apply → `409` "re-preview required", and that an overlapping import → `409` "another import is in progress"
- [X] T032 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/importing/ImportHttpApiTest.java` covering S7 (`apply=true` with an API token returns the per-item results), S8 (wrong passphrase → `400`, staging directory empty), S-SEC-2 (import without a crumb or API token → `403`) and S-SEC-3 (user B gets `404` on user A's staged import). It also checks: export with `passphrase` in the query string → `400`; a passphrase shorter than 12 characters is rejected when secrets are present; the Preview JSON shape matches contracts/http-api.md; `discard` works; an expired staged import is purged
- [X] T033 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/importing/PermissionEscalationTest.java` covering S-SEC-6: Create without Configure cannot update an existing job; a non-administrator cannot import a changed `*AuthorizationMatrixProperty`, or any class listed in `jenkins.promotion.sensitivePropertyClasses`; a root import without Administer is blocked (`ROOT_REQUIRES_ADMIN`); folder export omits invisible items (`omittedCount`) and redacts secrets on items without Configure; a `@TestExtension` `PromotionPermissionCheck` overrides the fallback
- [X] T034 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/importing/ApplyRecoveryTest.java` covering S-REC with `RealJenkinsExtension`: kill the controller after the journal is written. After restart, items match their pre-import state; with a corrupted backup, `ApplyRecoveryMonitor` is shown and the backup is retained
- [X] T035 [P] [US1] Functional test `test/src/test/java/jenkins/promotion/cli/BundleCliTest.java`: `export-bundle`, `import-bundle` (preview, `-apply`, `-format json`) and `inspect-bundle` follow the exit codes and `-passphrase-stdin` framing (CRLF stripped) in contracts/cli.md; without the flag, a passphrase bundle is refused with exit 2
- [X] T036 [P] [US1] Unit test `core/src/test/java/jenkins/promotion/importing/LineDiffTest.java`: Myers diff correctness, placeholders rendered as `••••` with changed/unchanged indicators, and collapsing beyond 2,000 lines
- [X] T037 [P] [US1] Unit test `core/src/test/java/jenkins/promotion/importing/PathLockManagerTest.java`: overlapping paths (ancestor or descendant) conflict, disjoint paths don't, and locks are released on exception

### Implementation for User Story 1

- [X] T038 [P] [US1] Implement `…/promotion/export/BundleExporter.java`, which runs as the acting user (research.md R-04, FR-002/003/006). It serialises with `Items.XSTREAM2.toXMLUTF8`, includes only items with ExtendedRead, extracts secrets with `SecretExtractor` only where Configure is held (otherwise applies redaction), collects `plugin="name@version"` attributes, requires a passphrase of ≥ 12 characters when any secret is included, and streams through `BundleWriter`. It fires `PromotionEvent.Exported` and increments `bundlesExported`. Fields: data-model.md → `BundleManifest.exportRoot`, `BundleManifest.source.rootUrl`, `BundleManifest.source.fingerprint` (`null` when identity is unavailable, per Decision 5 above), `BundleManifest.exportedBy`, `BundleManifest.exportedAt`, `BundleManifest.plugins`, `BundleManifest.secretsMode`, `BundleManifest.omittedCount`, `ManifestItem.type`, `ManifestItem.secretsRedacted`
- [X] T039 [US1] Implement `…/promotion/export/ExportAction.java` (the `promotion` URL owner for every item, requiring ExtendedRead), with `core/src/main/resources/jenkins/promotion/export/ExportAction/index.jelly` (passphrase form) and `doExport` (`@RequirePOST`). `doExport` rejects a query-string `passphrase` with `400` and streams `application/vnd.jenkins.bundle+zip` with `Content-Disposition: attachment; filename="<name>.jenkins-bundle"` (contracts/http-api.md "Export"). Depends on T038 and T029
- [X] T040 [P] [US1] Implement the preview model `…/promotion/importing/Preview.java`, `…/promotion/importing/PreviewRow.java`, `…/promotion/importing/PreviewWarning.java` and `…/promotion/importing/SourceRef.java`, with JSON rendering matching contracts/http-api.md "Preview JSON". Fields: data-model.md → `PreviewRow.relPath`, `PreviewRow.targetFullName`, `PreviewRow.action`, `PreviewRow.blockedReason`, `PreviewRow.secretsIncluded`, `PreviewRow.secretChanges`, `PreviewRow.diff`, `PreviewRow.contentFingerprint`, `PreviewRow.warnings`, `Preview.protectedFolder` (always null until US3), `Preview.applicable`, `StagedImport.sourceRef`
- [X] T041 [US1] Implement `…/promotion/importing/StagedImport.java` and `…/promotion/importing/StagingArea.java`. `StagingArea` streams the upload to `promotion/staging/<id>/bundle.zip` while counting bytes, validates it with `BundleReader`, checks the passphrase by decrypting immediately (a failure deletes everything and reports "passphrase does not match"), re-encrypts the secrets map under `CryptoConfidentialKey("jenkins.promotion.staging")` into `secrets.enc`, and then discards the passphrase. It binds the staged import to its owner (`404` for anyone else), and deletes it on apply, expiry or discard. Fields: data-model.md → `StagedImport.id`, `StagedImport.owner`, `StagedImport.destination`, `StagedImport.origin`, `StagedImport.sourceRef`, `StagedImport.preview`, `StagedImport.targetConfigDigests`, `StagedImport.createdAt`, `StagedImport.expiresAt`, `StagedImport.secrets`, `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.stagingRetentionHours`; lifecycle as in data-model.md "StagedImport". Depends on T025, T017 and T040
- [X] T042 [P] [US1] Implement the public API `…/promotion/PromotionPermissionCheck.java` (`@since TODO`) per contracts/extension-points.md, and `…/promotion/importing/PermissionEvaluator.java`. The evaluator handles: update requires Configure; create requires Create plus `hasCreatePermission2` plus `isApplicableIn` on the nearest existing ancestor; root requires Administer; and it applies the fail-closed sensitive-property fallback (a simple name containing `Authorization`/`RoleBased`, or a class listed in system property `jenkins.promotion.sensitivePropertyClasses`), comparing each `<properties>` child by its XStream XML (research.md R-09). Fields: data-model.md → `PreviewRow.blockedReason` (`PERMISSION`, `ROOT_REQUIRES_ADMIN`)
- [X] T043 [P] [US1] Implement `…/promotion/importing/LineDiff.java`, a Myers line diff over pretty-printed XML that masks placeholders as `••••` and collapses output beyond 2,000 lines; the target side is masked like `ExtendedReadSecretRedaction` (research.md R-14). Field: data-model.md → `PreviewRow.diff`
- [X] T044 [P] [US1] Implement `…/promotion/importing/CredentialsLookup.java` (internal hook, Decision 3 above) and `…/promotion/importing/WarningCollector.java`. The collector checks for missing or older plugins (`VersionNumber`), `<credentialsId>` values that can't be resolved (or emits `CREDENTIALS_UNVERIFIABLE`), and label expressions that match no node or cloud (research.md R-15). Field: data-model.md → `PreviewRow.warnings`
- [X] T045 [US1] Implement `…/promotion/importing/PreviewBuilder.java`, which runs as the acting user. It maps paths (contracts/bundle-format.md "Layout") and decides CREATE/UPDATE/UNCHANGED by comparing the config digest and the per-secret HMACs. It applies `PermissionEvaluator`, `ProjectNamingStrategy.checkName` (`INVALID_NAME`) and type-conflict detection, and runs a pre-flight `Items.XSTREAM2.fromXML` into a detached object (`LOAD_FAILURE`). It also records `targetConfigDigests`, computes `secretChanges`, collects warnings, and computes the diff lazily so a 312-item preview stays ≤ 60 s (SC-004). Fields: data-model.md → `PreviewRow.action`, `PreviewRow.blockedReason`, `PreviewRow.secretsIncluded`, `PreviewRow.secretChanges`, `PreviewRow.contentFingerprint`, `Preview.applicable`, `StagedImport.targetConfigDigests`. Depends on T040–T044 and T023
- [X] T046 [P] [US1] Implement `…/promotion/importing/PathLockManager.java`, which locks affected full names and their ancestors; an overlap fails immediately instead of queuing (research.md R-10 step 1)
- [X] T047 [US1] Implement `…/promotion/importing/ApplyJournal.java`, which writes `promotion/journals/<importId>.xml` and `backup/<n>.xml` with the states `IN_PROGRESS`/`COMMITTED`/`FAILED_RECOVERY`, plus `@Initializer(after = PLUGINS_STARTED, before = JOB_LOADED)` recovery. Also implement `…/promotion/importing/ApplyRecoveryMonitor.java` (`AdministrativeMonitor`) with `core/src/main/resources/jenkins/promotion/importing/ApplyRecoveryMonitor/message.jelly` (research.md R-10 step 4 and the recovery paragraph). Depends on T017
- [X] T048 [US1] Implement `…/promotion/importing/ImportApplier.java`. Steps: lock; re-validate `targetConfigDigests` (`409` "re-preview required"); pre-flight; write the journal; substitute placeholders with target-encrypted values (`BundleSecrets`); apply parents before children with `updateByXml`/`createProjectFromXML` as the acting user; on failure, roll back in reverse order as SYSTEM and report the failing item; commit and delete staging. Then record one `PromotionHistory` entry per created or updated item, with `kind` derived from data-model.md → `StagedImport.origin` (`IMPORT`/`PULL`/`HANDOFF`), and fire `PromotionEvent.ImportApplied` (including failures). Update `importsCreatedItems`/`importsUpdatedItems`/`previewToApplyMillis`, and log the steps at `FINE` without secrets. Leave a routing seam that US3 uses to return `REQUESTED`. Fields: data-model.md → `PromotionHistoryEntry.kind`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.source`, `PromotionHistoryEntry.outcome`. Depends on T041, T045–T047 and T028
- [X] T049 [US1] Implement `…/promotion/importing/FolderImportAction.java` per contracts/http-api.md "Import / preview / apply". `import` is GET or POST (`apply=false` → `303` to `staged/<id>/`, or JSON `201`; `apply=true` → `200 {result, rows}`). Staged imports support `staged/<id>/` (HTML and JSON), `diff?row=`, `apply` and `discard`; all state changes use `@RequirePOST`, and permission is Create or Configure on the folder (Administer at root). Wire it into `ExportAction` for item groups and into `PromotionRootAction` for the root. Depends on T048 and T039
- [X] T050 [US1] Create the import UI views: `core/src/main/resources/jenkins/promotion/importing/FolderImportAction/index.jelly` (upload and passphrase form), `core/src/main/resources/jenkins/promotion/importing/StagedImport/index.jelly` (row table with action, warnings, blocked reason and "secrets not included", plus Apply and Discard) and `core/src/main/resources/jenkins/promotion/importing/StagedImport/diff.jelly` (side-by-side masked diff). Add diff expand/collapse in `src/main/js/pages/promotion/index.js` and styles in `src/main/scss/pages/_promotion.scss`. Depends on T049
- [X] T051 [US1] Implement `…/promotion/protect/RequestExpiryWork.java` (`AsyncPeriodicWork`, hourly), which for now only purges staged imports past `expiresAt` (Decision 6 above). Field: data-model.md → `StagedImport.expiresAt`. Depends on T041
- [X] T052 [P] [US1] Implement `…/promotion/cli/PassphraseStdin.java` (first line up to `\n`, `\r` stripped, the remaining bytes are the bundle) and `…/promotion/cli/ExportBundleCommand.java` (`export-bundle ITEM`, `-passphrase-stdin`, exit codes 0/3/6) per contracts/cli.md. Depends on T038
- [X] T053 [US1] Implement `…/promotion/cli/ImportBundleCommand.java` (`import-bundle FOLDER`, `-passphrase-stdin`, `-apply`, `-format text|json`, exit codes 0/1/2/3/4) per contracts/cli.md. Depends on T048 and T052
- [X] T054 [P] [US1] Implement `…/promotion/cli/InspectBundleCommand.java` (`inspect-bundle`), which shows the manifest, the items and, given a passphrase, the secret IDs present but never their values (FR-007). Depends on T052
- [X] T055 [US1] Register the **Export bundle** link (ExtendedRead) and the **Import bundle** link (Create or Configure on the folder; Administer at root) in `…/promotion/PromotionActionFactory.java` and `…/promotion/PromotionRootAction.java`. Re-check permissions on every request (FR-040). Depends on T039 and T049

**Checkpoint**: User Story 1 is fully functional. S1–S8, S-SEC-2, S-SEC-3, S-SEC-6 and S-REC pass. This is the MVP.

---

## Phase 4: User Story 2 - Pull a job from a linked dev controller in one step (Priority: P1)

**Goal**: A folder owner links a source by URL and fingerprint, the source administrator accepts the target with source and target scopes, and users with Create can then browse and pull items with no passphrase and no source account, through the US1 preview/apply.

**Independent Test**: Link target `payments/` to source `payments/` on two `RealJenkinsExtension` controllers, pull `payments/settlement-batch`, and apply; build #412 and the history are kept (quickstart.md S9–S13, S-SEC-4).

**Depends on**: US1 (staging, preview, apply).

### Tests for User Story 2 ⚠️

- [X] T056 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/bundle/crypto/IdentityCipherTest.java`: an RSA-OAEP-SHA256-wrapped AES-256-GCM round trip; the wrong private key fails; AAD binding
- [X] T057 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/bundle/crypto/ManifestSignerTest.java`: sign and verify; a tampered manifest or a different key fails
- [X] T058 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/link/SignedRequestTest.java`: the signature covers the exact body bytes; `|now − ts| > 300 s` and `ts` before controller start are refused
- [X] T059 [P] [US2] Unit test `core/src/test/java/jenkins/promotion/link/NonceCacheTest.java`: a duplicate within 10 minutes is refused, entries are evicted after that, and concurrent inserts are safe
- [X] T060 [P] [US2] Functional test `test/src/test/java/jenkins/promotion/link/IdentityFetcherTest.java` covering S12, with stub HTTP servers returning a login page, a redirect loop, an off-host redirect, non-JSON, an `X-Instance-Identity` mismatch, a timeout and a TLS error. Each yields its categorised error, and a marker string served by the stub is never in the response or the logs; a redirect to a host in `additionalRedirectHosts` is allowed; the endpoint is POST-only and requires Configure
- [X] T061 [P] [US2] Functional test `test/src/test/java/jenkins/promotion/link/LinkedPullTest.java` (`RealJenkinsExtension`, two controllers) covering S9 (fingerprints on both sides, browse limited to scope, update keeps build #412, history kind `PULL`, secrets intact), S10 ("this controller has not been authorised to pull into this folder"), S11 (`403 not authorised`, nothing returned), S13 ("source identity changed" until re-confirmed) and a revoked trust or removed link (a clear message)
- [X] T062 [P] [US2] Functional test `test/src/test/java/jenkins/promotion/link/SourceApiSecurityTest.java` covering S-SEC-4: a replayed signed pull → `403`; a 6-minute-old timestamp → `403`; a bad signature, unknown fingerprint, out-of-scope folder or out-of-scope item each give an identical `403 {"error":"not authorised"}`; a body over 256 KB is refused; only `/promotion-source/browse` and `/promotion-source/pull` are crumb-exempt
- [X] T063 [P] [US2] Functional test `test/src/test/java/jenkins/promotion/link/TrustManagementTest.java`: `/manage/promotion-trust/` requires Administer; accept rejects a fingerprint that doesn't match the key, an empty scope, or a nonexistent source scope; edit and revoke work; the served-pull log and statistics are visible only to administrators

### Implementation for User Story 2

- [X] T064 [P] [US2] Implement `…/promotion/bundle/crypto/IdentityCipher.java` (random AES-256 key, AES-GCM, RSA/ECB/OAEPWithSHA-256AndMGF1Padding wrap; research.md R-06). Fields: data-model.md → `SecretsEnvelope.mode` (`IDENTITY`), `SecretsEnvelope.wrappedKey`, `BundleManifest.recipientFingerprint`
- [X] T065 [P] [US2] Implement `…/promotion/bundle/crypto/ManifestSigner.java` (`SHA256withRSA` over the manifest digest, verified only with a pinned key, per contracts/bundle-format.md "manifest.sig"). Field: data-model.md → `Bundle.signature`
- [X] T066 [US2] Extend `…/promotion/bundle/BundleSecrets.java` (IDENTITY mode), `…/promotion/bundle/BundleWriter.java` (write `manifest.sig`) and `…/promotion/bundle/BundleReader.java` (require and verify the signature against a supplied pinned key for `PULL`/`HANDOFF`, and require `recipientFingerprint` to equal our own fingerprint). Fields: data-model.md → `Bundle.signature`, `BundleManifest.recipientFingerprint`, `SecretsEnvelope.mode`. Depends on T064 and T065
- [X] T067 [P] [US2] Implement `…/promotion/link/SignedRequest.java`: the JSON body (`targetFingerprint`, `targetRootUrl`, `targetFolder`, `path`, `items`, `ts`, `nonce`), signing and verification over the exact bytes, and the time-window checks per contracts/source-protocol.md
- [X] T068 [P] [US2] Implement `…/promotion/link/NonceCache.java`, an in-memory cache with 10-minute retention and atomic check-and-record (research.md R-08)
- [X] T069 [P] [US2] Implement `…/promotion/link/TrustedController.java`, `…/promotion/link/ServedPullRecord.java` and `…/promotion/link/TrustedControllerStore.java`. The store persists `promotion/trusted-controllers.xml` and a capped JSON-lines `promotion/served-pulls.log` (newest 10,000). It applies the scope rule from data-model.md "TrustedController" to normalised paths. Fields: data-model.md → `TrustedController.name`, `TrustedController.fingerprint`, `TrustedController.publicKey`, `TrustedController.sourceScopes`, `TrustedController.targetScopes`, `TrustedController.acceptedBy`, `TrustedController.acceptedAt`, `TrustedController.revoked`, `ServedPullRecord` (all fields, including `kind`)
- [X] T070 [US2] Implement `…/promotion/link/SourceApi.java` (`UnprotectedRootAction` `/promotion-source/`), which provides `identity` (< 4 KB, plus the `X-Instance-Identity` header), and `browse` and `pull`. `browse` and `pull` run the six checks in order, return a uniform `403` with timing that doesn't depend on which check failed, and cap the body at 256 KB. A pull exports as SYSTEM, limited to the scope, through `BundleExporter`, with `secretsMode: IDENTITY`, `exportedBy: SYSTEM:<fp>` and a signed manifest, and reports missing items in `X-Jenkins-Promotion-Missing`. Every call appends a `ServedPullRecord`, fires `PromotionEvent.PullServed` and increments `pullsServed`; verification is logged at `FINE`. Depends on T066–T069 and T038
- [X] T071 [P] [US2] Implement `…/promotion/link/SourceApiCrumbExclusion.java`, which exempts exactly `/promotion-source/browse` and `/promotion-source/pull`
- [X] T072 [US2] Implement `…/promotion/link/TrustManagementLink.java` (`ManagementLink`, Administer, URL `promotion-trust`) with `accept`, `<name>/edit` and `<name>/revoke` (`@POST`), plus views under `core/src/main/resources/jenkins/promotion/link/TrustManagementLink/` (`index.jelly`: own SHA-256 and legacy fingerprints, the trusted list, the accept form with scopes, the served-pull log, `PromotionStatistics`). Validation: data-model.md → `TrustedController.fingerprint`, `TrustedController.sourceScopes`, `TrustedController.targetScopes`. Depends on T069
- [X] T073 [P] [US2] Implement `…/promotion/link/IdentityFetcher.java`: `ProxyConfiguration.newHttpClientBuilder()` with redirects off and up to 5 manual hops; a 10 s timeout; a 16 KB read cap; a strict JSON schema plus header key match; and the categorised `HTTP_STATUS`/`REDIRECT_OFF_HOST`/`NOT_IDENTITY_PAGE`/`TLS_ERROR`/`TIMEOUT`/`UNREACHABLE` results, with the body never returned or logged (research.md R-07). Fields: data-model.md → `SourceLink.rootUrl`, `PromotionConfiguration.additionalRedirectHosts`
- [X] T074 [US2] Implement `…/promotion/link/SourceClient.java`: signed `browse` (30 s timeout) and `pull` (10 min, streamed into `StagingArea`), using the proxy. It verifies `X-Instance-Identity` and `manifest.sig` against the pinned key; a mismatch sets `SourceLink.status = IDENTITY_CHANGED` and reports "source identity changed". It maps `403` to the "not authorised to pull into this folder" message and an unreachable source to "source unreachable". Fields: data-model.md → `SourceLink.fingerprint`, `SourceLink.publicKey`, `SourceLink.status`. Depends on T066, T067, T073 and T041
- [X] T075 [US2] Implement `…/promotion/link/SourceLinksPage.java`, served at `{folder}/promotion/sources/` and wired from `FolderImportAction` and `PromotionRootAction`. It supports list plus own fingerprint, `fetchIdentity`, `add` (requires `confirmedFingerprint` to equal the freshly fetched value), `<name>/test`, `<name>/reconfirm`, `<name>/remove`, `<name>/browse` and `<name>/pull` (stages with origin `PULL`, a `SourceRef` of link name plus fingerprint, and the initiating user as owner, and increments `pullsPerformed`). It persists through `FolderPromotionSettingsStore`. Permissions follow contracts/http-api.md "Linked sources". When `InstanceIdentityKeys` is unavailable, it shows a disabled message (Decision 5 above). Fields: data-model.md → `SourceLink.name`, `SourceLink.addedBy`, `SourceLink.addedAt`, `SourceLink.confirmedAt`, `StagedImport.origin`, `StagedImport.sourceRef`. Depends on T074 and T027
- [X] T076 [US2] Create the linked-source UI: `core/src/main/resources/jenkins/promotion/link/SourceLinksPage/index.jelly` (manage sources, fingerprint comparison) and `core/src/main/resources/jenkins/promotion/link/SourceLinksPage/browse.jelly` (item picker). Add the picker script `src/main/js/pages/promotion/source-picker.js`, registered in `webpack.config.js`, and register the **Linked sources** (Configure) and **Promote from…** (Create) links in `…/promotion/PromotionActionFactory.java`. Depends on T075

**Checkpoint**: User Stories 1 and 2 both work independently. S9–S13 and S-SEC-4 pass.

---

## Phase 5: User Story 3 - Protected folder with second-person approval (Priority: P2)

**Goal**: Imports, pulls and hand-offs touching a protected folder become promotion requests. A different user with Configure approves the exact content, which is then applied. Approval is bound to content fingerprints, and re-pulls detect source changes.

**Independent Test**: Mark a folder protected; import as `alice` → a request is created and nothing changes; `alice` approving is refused (UI, API token, CLI); `dave` approving applies; history shows requester `alice` and approver `dave` (quickstart.md S14–S16).

**Depends on**: US1. The re-pull at apply and Refresh for `PULL`-origin requests (T088) also depend on US2's `SourceClient`; upload-origin requests do not.

### Tests for User Story 3 ⚠️

- [X] T077 [P] [US3] Unit test `core/src/test/java/jenkins/promotion/protect/PromotionRequestStateTest.java`: every transition in data-model.md "PromotionRequest" state transitions is allowed, and all others are refused (approve outside `open`/`failed`, refresh in `applying`, any change from a terminal state); a refresh clears the approval
- [X] T078 [P] [US3] Functional test `test/src/test/java/jenkins/promotion/protect/ProtectedFolderTest.java` covering S14 (self-approval refused through UI, API token and CLI; the second user's approval applies; history has the requester and approver) and S16 (refresh clears approval; expiry → `expired`, which can't be approved; importing into the parent of a protected folder still becomes a request; importing a protected folder's own config keeps its protected flag and sources). It also covers: `MULTIPLE_PROTECTED_FOLDERS` blocks the import; approval with stale `fingerprints` → `409`; an approver lacking FR-011 permission for a row is refused; a protection toggle records `PROTECTION_CHANGED`
- [X] T079 [P] [US3] Functional test `test/src/test/java/jenkins/promotion/protect/RequestRepullTest.java` (`RealJenkinsExtension`) covering S15 (the source changed after approval → back to `open`, approval cleared, nothing applied). It also covers: source unreachable → `failed` with the reason, and can be re-approved later; revoked trust or removed link → `failed`; a deleted source item → `open` with the missing item in the preview
- [X] T080 [P] [US3] Functional test `test/src/test/java/jenkins/promotion/cli/PromotionRequestCliTest.java`: `list-promotion-requests`, `get-promotion-request`, `approve-promotion-request -fingerprints`, `refresh-promotion-request` and `withdraw-promotion-request` follow the outputs and exit codes in contracts/cli.md

### Implementation for User Story 3

- [X] T081 [P] [US3] Implement `…/promotion/protect/PromotionRequest.java`, a state machine with a per-request lock that fires `PromotionEvent.RequestEvent` on every transition. Fields and transitions: data-model.md → `PromotionRequest.id`, `PromotionRequest.protectedFolder`, `PromotionRequest.destination`, `PromotionRequest.origin`, `PromotionRequest.sourceRef`, `PromotionRequest.items`, `PromotionRequest.preview`, `PromotionRequest.requester`, `PromotionRequest.approver`, `PromotionRequest.approvedFingerprints`, `PromotionRequest.state`, `PromotionRequest.createdAt`, `PromotionRequest.approvedAt`, `PromotionRequest.expiresAt` (from `PromotionConfiguration.requestExpiryDays`), `PromotionRequest.lastTransitionAt`, `PromotionRequest.failureReason`
- [X] T082 [US3] Implement `…/promotion/protect/PromotionRequestStore.java`: `promotion/requests/<id>/{request.xml, bundle.zip, secrets.enc}` (owner-only), moved from staging, with the secrets kept under the staging key; lookup by folder and state; and a nested `ItemListener` that updates `PromotionRequest.protectedFolder` and `PromotionRequest.destination` on rename. Depends on T081 and T041
- [X] T083 [US3] Add the protection toggle to `…/promotion/importing/FolderImportAction.java` (`doProtection`, `@POST`, Configure) with the view `core/src/main/resources/jenkins/promotion/importing/FolderImportAction/protection.jelly`. It writes through `FolderPromotionSettingsStore`, records a history entry with `kind = PROTECTION_CHANGED` and fires `SaveableListener` (research.md R-11). Fields: data-model.md → `FolderPromotionSettings.protectedFolder`, `PromotionHistoryEntry.kind`. Depends on T027 and T028
- [X] T084 [US3] Add protected-folder routing to `…/promotion/importing/PreviewBuilder.java`. It computes the nearest protected ancestor-or-self for every row, chooses the outermost covering protected folder, and blocks with `MULTIPLE_PROTECTED_FOLDERS` when rows fall under unrelated protected folders (research.md R-12). Fields: data-model.md → `Preview.protectedFolder`, `PreviewRow.blockedReason`. Depends on T045
- [X] T085 [US3] Use the US1 routing seam in `…/promotion/importing/ImportApplier.java` and `…/promotion/importing/FolderImportAction.java`. When `Preview.protectedFolder` is set, apply (UI, `apply=true` API, CLI `-apply`) converts the staged import into a `PromotionRequest` and returns `REQUESTED` with a `requestId` instead of writing items. Also add `staged/<id>/requestPromotion` (`comment`, `303`), increment `requestsOpened` and fire `onRequestOpened`. Field: data-model.md → `StagedImport.origin` (lifecycle `CONVERTED_TO_REQUEST`). Depends on T082 and T084
- [X] T086 [US3] Implement `…/promotion/protect/FolderRequestsView.java` (`{folder}/promotion/requests/`, Read, `state=` filter) and the web methods on `PromotionRequest`: the index (summary with Read; preview and diff need ExtendedRead), `approve`, `refresh` (requester only; `409` while `applying`) and `withdraw` (requester only). `approve` requires `fingerprints` to equal the current fingerprints; refuses self-approval via `User.idStrategy()`, with `403`; requires Configure on the protected folder and FR-011 via `PermissionEvaluator` as the approver. Add views `core/src/main/resources/jenkins/promotion/protect/FolderRequestsView/index.jelly` and `core/src/main/resources/jenkins/promotion/protect/PromotionRequest/index.jelly`, and wire them from `FolderImportAction` and `PromotionRootAction`. Fields: data-model.md → `PromotionRequest.requester`, `PromotionRequest.approver`, `PromotionRequest.approvedFingerprints`, `PromotionRequest.state`. Depends on T082
- [X] T087 [US3] Implement the approved-apply path in `…/promotion/protect/PromotionRequest.java`: `approved` → `applying` → `ImportApplier` runs as the approver. History entries have `kind = REQUEST_APPLIED` with the requester and approver; `requestsApproved` is incremented and `onRequestApproved` fired. A removed source link or revoked trust gives `failed` with the reason. Fields: data-model.md → `PromotionHistoryEntry.requester`, `PromotionHistoryEntry.approver`, `PromotionRequest.failureReason`. Depends on T085 and T086
- [X] T088 [US3] For requests with origin `PULL`, add the re-pull in `…/promotion/protect/PromotionRequest.java`, using `SourceClient` both at apply and on **Refresh preview**. It compares the new `ContentFingerprint`s with `PromotionRequest.approvedFingerprints`: any difference or missing item → `open` with the preview replaced and the approval cleared; unreachable → `failed`. Refresh fires `onRequestRefreshed`. Uploads and hand-offs are applied from the stored content. Fields: data-model.md → `ContentFingerprint`, `PromotionRequest.items`, `PromotionRequest.preview`. Depends on T087 and T074
- [X] T089 [US3] Extend `…/promotion/protect/RequestExpiryWork.java` so that `open` or `failed` requests past `PromotionRequest.expiresAt` become `expired` (data-model.md → `PromotionRequest.expiresAt`). It also fires `onRequestExpired` and increments `requestsExpired`. Depends on T081 and T051
- [X] T090 [P] [US3] Implement `…/promotion/cli/ListPromotionRequestsCommand.java` and `…/promotion/cli/GetPromotionRequestCommand.java` per contracts/cli.md. Depends on T086
- [X] T091 [US3] Implement `…/promotion/cli/ApprovePromotionRequestCommand.java` (`-fingerprints` required; the same self-approval check regardless of authentication method), `…/promotion/cli/RefreshPromotionRequestCommand.java` and `…/promotion/cli/WithdrawPromotionRequestCommand.java` per contracts/cli.md. Depends on T087
- [X] T092 [US3] Register the **Protection** (Configure) and **Promotion requests** (Read) links in `…/promotion/PromotionActionFactory.java`, and add the request-related strings to `core/src/main/resources/jenkins/promotion/Messages.properties`. Depends on T083 and T086

**Checkpoint**: User Stories 1–3 work. S14–S16 pass, and changes in protected folders require a second person.

---

## Phase 6: User Story 4 - Promote from the dev side with a browser hand-off (Priority: P3)

**Goal**: **Promote to…** on the source sends the user's browser to the target with a signed, target-encrypted bundle. The target only stages it; the user applies (or requests) it with a normal CSRF-protected action.

**Independent Test**: From the source, use **Promote to… → target → payments** and land on the target's staged preview; nothing is applied until **Apply** is clicked; a forged POST with `apply=true` only stages; an anonymous user goes through login and claim (quickstart.md S17).

**Depends on**: US1 and US2 (`TrustedController`, `SourceLink`, `IdentityCipher`, `ManifestSigner`). Routing into US3 requests works automatically when US3 is present.

### Tests for User Story 4 ⚠️

- [X] T093 [P] [US4] Functional test `test/src/test/java/jenkins/promotion/handoff/HandoffTest.java` (`RealJenkinsExtension`) covering S17. It also checks: an unsigned bundle, or one signed by a controller that isn't a `SourceLink` on the folder, is refused (FR-028); `apply=true` is ignored; no request is created even for a protected folder; the claim token is single-use and expires after 15 minutes; an oversized bundle is refused; a staged hand-off expires with normal retention
- [X] T094 [P] [US4] Functional test `test/src/test/java/jenkins/promotion/handoff/HandoffCrumbExclusionTest.java`: exactly `POST /promotion/handoff` is crumb-exempt, while `/promotion/handoff/claim`, `/promotion/import` and `{folder}/promotion/import` still require a crumb or API token (S-SEC-2)

### Implementation for User Story 4

- [X] T095 [US4] Add the optional `rootUrl` to `…/promotion/link/TrustedController.java` (Decision 4 above), filled from the accept form's `url` or set when editing, in `…/promotion/link/TrustManagementLink.java` and `core/src/main/resources/jenkins/promotion/link/TrustManagementLink/index.jelly`. The canonical fields (data-model.md → `TrustedController.fingerprint`, `TrustedController.targetScopes`) are unchanged
- [X] T096 [US4] Implement `…/promotion/handoff/PromoteToAction.java`, served at `{item}/promotion/promoteTo` from `ExportAction` and requiring Configure. The GET chooses a trusted controller that has a `rootUrl` and a folder within its `TrustedController.targetScopes`. The POST builds the bundle with `BundleExporter` (`secretsMode: IDENTITY` to the target key, signed manifest) and renders `core/src/main/resources/jenkins/promotion/handoff/PromoteToAction/handoff.jelly`, an auto-submitting form that posts `bundle` (b64), `folder` and `sourceFingerprint` to `<target>/promotion/handoff`. Fires `onExported`. Fields: data-model.md → `BundleManifest.secretsMode`, `BundleManifest.recipientFingerprint`, `Bundle.signature`. Depends on T095, T066 and T038
- [X] T097 [US4] Implement `…/promotion/handoff/HandoffReceiver.java`, served at `/promotion/handoff` from `PromotionRootAction`. It checks the size, verifies the signature against a `SourceLink` on `folder`, stages with origin `HANDOFF`, ignores `apply`, and never creates a request. A signed-in user gets `303` to `{folder}/promotion/staged/<id>/`. An anonymous user's import is held under a random 256-bit, single-use claim token that expires after 15 minutes, and they are sent to login and then `/promotion/handoff/claim?token=…`; `claim` (authenticated) binds the owner. Fields: data-model.md → `StagedImport.origin`, `StagedImport.owner`, `StagedImport.claimTokenHash`, `StagedImport.expiresAt`. Depends on T066, T041 and T027
- [X] T098 [P] [US4] Implement `…/promotion/handoff/HandoffCrumbExclusion.java`, which exempts exactly the path `/promotion/handoff`
- [X] T099 [US4] Register the **Promote to…** link (Configure, shown only when at least one trusted controller with a `rootUrl` exists) in `…/promotion/PromotionActionFactory.java`. Depends on T096

**Checkpoint**: User Stories 1–4 work. S17 passes.

---

## Phase 7: User Story 5 - Promotion history and audit (Priority: P3)

**Goal**: A per-item **Promotion history** page: the summary for Item/Read, and the manifest and masked diff for Item/ExtendedRead. Audit plugins receive every promotion event.

**Independent Test**: Import, pull and approve a request, then open **Promotion history** as Read-only and as ExtendedRead users; a test `PromotionListener` receives every event (quickstart.md S18).

**Depends on**: US1 (entries are recorded by `ImportApplier`). Entries from pulls and requests appear once US2 and US3 are present.

### Tests for User Story 5 ⚠️

- [X] T100 [P] [US5] Functional test `test/src/test/java/jenkins/promotion/history/PromotionHistoryTest.java` covering S18: a Read user sees the date, user, source and approver but gets `403` on the entry detail; an ExtendedRead user sees the manifest and the masked diff, never a secret value; a `@TestExtension` `PromotionListener` receives `onExported`, `onImportApplied` (including a failure outcome), `onRequestOpened`, `onRequestApproved`, `onRequestRefreshed` and `onRequestExpired` with the common fields filled in

### Implementation for User Story 5

- [X] T101 [US5] Implement `…/promotion/history/PromotionHistoryAction.java` (`TransientActionFactory<Item>`, URL `promotion-history`, link shown only with Read and only when entries exist), with `index` (summary, Read), `<n>/` (manifest and masked diff, requiring ExtendedRead) and JSON via `@ExportedBean`. Visibility: data-model.md → `PromotionHistoryEntry.manifest`, `PromotionHistoryEntry.diff` (ExtendedRead) and `PromotionHistoryEntry.user`, `PromotionHistoryEntry.source`, `PromotionHistoryEntry.approver` (Read)
- [X] T102 [US5] Create the views `core/src/main/resources/jenkins/promotion/history/PromotionHistoryAction/index.jelly` and `core/src/main/resources/jenkins/promotion/history/PromotionHistoryAction/entry.jelly`, reusing the side-by-side diff fragment from `core/src/main/resources/jenkins/promotion/importing/StagedImport/diff.jelly`. Depends on T101
- [X] T103 [US5] Audit the event coverage of `…/promotion/PromotionEvent.java` against contracts/extension-points.md. Every operation (`BundleExporter`, `SourceApi`, `ImportApplier`, `PromotionRequest` transitions, `PromoteToAction`) must fire its event after commit, with `userId` (or `SYSTEM:<fingerprint>`), `source`, `destination`, `items` and `outcome`. Fill any gaps in those classes

**Checkpoint**: All user stories are independently functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story security verification, quality gates and documentation

- [X] T104 [P] Functional test `test/src/test/java/jenkins/promotion/NoSecretLeakageTest.java` covering S-SEC-5. With a capturing log handler at `ALL`, run export, import, pull, hand-off, request and history flows, then assert that no log record, HTTP response, staging file, request file, journal or `promotion-history.xml` contains the plaintext secret or the passphrase (FR-004/017/039)
- [X] T105 [P] Vitest tests `src/test/js/promotion-diff.test.js` and `src/test/js/promotion-source-picker.test.js` for `src/main/js/pages/promotion/index.js` and `src/main/js/pages/promotion/source-picker.js`
- [X] T106 [P] Add inline help files (`help-*.html`) for every form field (passphrase, URL, scopes, protection, configuration limits) under `core/src/main/resources/jenkins/promotion/**`
- [X] T107 [P] API hygiene in `core/src/main/java/jenkins/promotion/**`: make sure every class except `PromotionListener`, `PromotionEvent` and `PromotionPermissionCheck` is `@Restricted(NoExternalUse.class)`, and that the public types have javadoc with `@since TODO`
- [X] T108 Review the logging in `core/src/main/java/jenkins/promotion/**`: loggers are under `jenkins.promotion.*`; signature verification and import steps log at `FINE`; no message includes secrets, passphrases or remote response bodies (FR-039)
- [X] T109 Run `mvn spotless:apply`, `mvn -pl core -am verify -DskipTests` (Spotbugs, access-modifier-checker) and `yarn lint`; fix findings in the affected files under `core/src/main/java/jenkins/promotion/` and `src/main/js/pages/promotion/`
- [X] T110 Run the automated validation in `specs/001-job-bundle-promotion/quickstart.md` (`mvn -pl core test -Dtest='jenkins.promotion.**.*Test'` and `mvn -pl test test -Dtest='jenkins.promotion.**.*Test'`) and the manual two-controller smoke test, and record any deviation against the referenced FR/SC

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies; can start immediately
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all user stories
- **US1 (Phase 3, P1)**: depends on Foundational only. This is the MVP and the base for every other story (spec: "the foundation every other story builds on")
- **US2 (Phase 4, P1)**: depends on US1 (staging, preview, apply, `BundleExporter`)
- **US3 (Phase 5, P2)**: depends on US1. Only T088 (re-pull/refresh for `PULL` origin) also needs US2 (T074)
- **US4 (Phase 6, P3)**: depends on US1 and US2
- **US5 (Phase 7, P3)**: depends on US1; can run in parallel with US2–US4
- **Polish (Phase 8)**: depends on all desired stories

### User Story Dependency Graph

```text
Setup → Foundational → US1 (MVP) ─┬─→ US2 ─┬─→ US4
                                  │        └─→ (T088 of US3)
                                  ├─→ US3 (T077–T087, T089–T092)
                                  └─→ US5
                                           all ─→ Polish
```

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Models before services; services before endpoints; endpoints before views and links
- Key chains: T040 → T041 → T045 → T048 → T049 → T050/T055 (US1); T064+T065 → T066 → T070 / T074 → T075 → T076 (US2); T081 → T082 → T085/T086 → T087 → T088 (US3); T095 → T096, T097 (US4); T101 → T102 (US5)

### Parallel Opportunities

- Setup: T002–T005 run in parallel after T001
- Foundational: tests T006–T013 run in parallel; implementation T014–T020, T022, T023, T026, T028 and T029 run in parallel; then T021 → T024/T025, and T027
- US1: tests T030–T037 in parallel; T038, T040, T042, T043, T044 and T046 in parallel; T052 and T054 in parallel once T038 is done
- US2: tests T056–T063 in parallel; T064, T065, T067, T068, T069, T071 and T073 in parallel
- US3: tests T077–T080 in parallel; T081 in parallel with T083 and T084
- US4: T093, T094 and T098 in parallel
- After US1, the US3 (upload path) and US5 teams can work in parallel with the US2 team

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "ExportImportTest in test/src/test/java/jenkins/promotion/importing/ExportImportTest.java"
Task: "AtomicApplyTest in test/src/test/java/jenkins/promotion/importing/AtomicApplyTest.java"
Task: "ImportHttpApiTest in test/src/test/java/jenkins/promotion/importing/ImportHttpApiTest.java"
Task: "PermissionEscalationTest in test/src/test/java/jenkins/promotion/importing/PermissionEscalationTest.java"
Task: "LineDiffTest in core/src/test/java/jenkins/promotion/importing/LineDiffTest.java"

# Launch independent US1 building blocks together:
Task: "BundleExporter in core/src/main/java/jenkins/promotion/export/BundleExporter.java"
Task: "Preview model in core/src/main/java/jenkins/promotion/importing/Preview*.java"
Task: "PromotionPermissionCheck + PermissionEvaluator"
Task: "LineDiff in core/src/main/java/jenkins/promotion/importing/LineDiff.java"
Task: "WarningCollector + CredentialsLookup"
Task: "PathLockManager in core/src/main/java/jenkins/promotion/importing/PathLockManager.java"
```

## Parallel Example: User Story 2

```bash
Task: "IdentityCipher in core/src/main/java/jenkins/promotion/bundle/crypto/IdentityCipher.java"
Task: "ManifestSigner in core/src/main/java/jenkins/promotion/bundle/crypto/ManifestSigner.java"
Task: "SignedRequest in core/src/main/java/jenkins/promotion/link/SignedRequest.java"
Task: "NonceCache in core/src/main/java/jenkins/promotion/link/NonceCache.java"
Task: "TrustedController store in core/src/main/java/jenkins/promotion/link/TrustedControllerStore.java"
Task: "IdentityFetcher in core/src/main/java/jenkins/promotion/link/IdentityFetcher.java"
```

## Parallel Example: User Story 3

```bash
Task: "PromotionRequestStateTest in core/src/test/java/jenkins/promotion/protect/PromotionRequestStateTest.java"
Task: "ProtectedFolderTest in test/src/test/java/jenkins/promotion/protect/ProtectedFolderTest.java"
Task: "PromotionRequest state machine in core/src/main/java/jenkins/promotion/protect/PromotionRequest.java"
Task: "Protected routing in core/src/main/java/jenkins/promotion/importing/PreviewBuilder.java"
```

## Parallel Example: User Stories 4 and 5

```bash
Task: "HandoffTest in test/src/test/java/jenkins/promotion/handoff/HandoffTest.java"
Task: "HandoffCrumbExclusion in core/src/main/java/jenkins/promotion/handoff/HandoffCrumbExclusion.java"
Task: "PromotionHistoryTest in test/src/test/java/jenkins/promotion/history/PromotionHistoryTest.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL; blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run S1–S8, S-SEC-2, S-SEC-3, S-SEC-6 and S-REC
5. The MVP already replaces `get-job | create-job` scripts (sandbox, team move and scripted release use cases)

### Incremental Delivery

1. Setup + Foundational → the bundle library is ready
2. US1 → export/import with preview and atomic apply (MVP)
3. US2 → linked controllers and one-step pull (headline goal G1/G7)
4. US3 → protected folders and second-person approval (G5)
5. US4 → browser hand-off; US5 → history UI and audit (either order)
6. Polish → the cross-story leakage test and quality gates

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. One developer finishes US1 (critical path)
3. Then: Developer A takes US2 → US4; Developer B takes US3 (upload path first, T088 once US2's T074 lands); Developer C takes US5 and Polish tests

---

## Notes

- [P] tasks = different files and no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- All state-changing endpoints use `@POST`/`@RequirePOST` with a crumb, except the two justified exclusions (T071, T098)
- All item mutations go through `createProjectFromXML`/`updateByXml` as the acting user (or the approver); never write `config.xml` directly
- Commit after each task or logical group, and run `mvn spotless:apply` before committing
- Stop at any checkpoint to validate a story independently
