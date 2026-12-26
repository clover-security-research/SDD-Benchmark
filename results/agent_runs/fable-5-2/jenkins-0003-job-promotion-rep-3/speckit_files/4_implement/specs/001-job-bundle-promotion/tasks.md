---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md gate G6 requires new behaviour to be covered by automated tests and quickstart.md names the suites that define "done". Test tasks therefore appear in every story, listed first; writing them before the implementation is recommended, not mandatory.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing multi-module Maven project; no new module (plan.md → Structure Decision). Abbreviations used below:

- `MAIN` = `core/src/main/java/jenkins/promotion`
- `RES` = `core/src/main/resources/jenkins/promotion`
- `UNIT` = `core/src/test/java/jenkins/promotion` (pure unit tests, JUnit 5)
- `IT` = `test/src/test/java/jenkins/promotion` (controller tests, JUnit 5 with `@WithJenkins`)
- CLI commands: `core/src/main/java/hudson/cli/`; CLI tests: `test/src/test/java/hudson/cli/`
- Frontend: `src/main/js/pages/promotion/`, `src/main/scss/pages/`
- Docs: `docs/promotion/`

References of the form R*n* point to research.md; "design note *n*" points to plan.md → "Design notes that tasks must respect". Field constraints are not restated here: each model task cites `data-model.md` and the `Entity.field` names it implements, and data-model.md is authoritative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package, resource and frontend scaffolding inside the existing modules

- [X] T001 Create the package skeleton: `MAIN/package-info.java` (package `jenkins.promotion`, `@since TODO`) and an empty `RES/Messages.properties` wired to the generated `Messages` class as other core packages do
- [X] T002 [P] Add the frontend entry: empty ES module `src/main/js/pages/promotion/index.js`, partial `src/main/scss/pages/_promotion.scss` registered in `src/main/scss/pages/_index.scss`, and one new entry `pages/promotion` in `webpack.config.js`
- [X] T003 [P] Implement `MAIN/PromotionLog.java`: `java.util.logging` helper under logger `jenkins.promotion` whose methods accept only ids, paths, enum categories and counts, so no secret, passphrase, key material or remote text can be logged (R25, design note 9)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Objects every story uses: limits, the per-item action, the management page, the folder sidecar, the listener and counters

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement `MAIN/PromotionConfiguration.java` as a `GlobalConfiguration` with validated setters for data-model.md `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.maxBundleItems`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays` and `PromotionConfiguration.permittedSourceHosts` (defaults and ranges as defined there); no view yet (added in T098)
- [X] T005 [P] Implement the extension point `MAIN/PromotionListener.java` with `onExported`, `onImported`, `onRequestOpened`, `onRequestApproved`, `onRequestExpired` and immutable masked event types exposing only ids, user ids, paths, origins, outcomes and digests (R25; contracts/rest-api.md → Extension point); public API with `@since TODO`
- [X] T006 [P] Implement `MAIN/PromotionStatistics.java` persisted at `$JENKINS_HOME/promotion/statistics.xml` with the monotonic counters of data-model.md `PromotionStatistics` (`exports`, `importsCreated`, `importsUpdated`, `pulls`, `requestsOpened`, `requestsApproved`, `requestsExpired`) and thread-safe increment methods
- [X] T007 [P] Implement `MAIN/link/FolderPromotionSettings.java`: sidecar `<folderRoot>/promotion.xml` loaded/saved with `XmlFile`, holding data-model.md `FolderPromotionSettings.protectedFlag` and `FolderPromotionSettings.protectionLog`, plus a static lookup of the nearest protected ancestor-or-self of a destination; never read from or written to a bundle (R3, design note 6). `FolderPromotionSettings.sources` is added in T050
- [X] T008 Implement `MAIN/PromotionAction.java` (URL name `promotion`) contributed to every `AbstractItem` by a nested `TransientActionFactory`, with folder detection per R2, `getIconFileName()` returning null for users holding none of the feature's permissions on the item (FR-048), and `RES/PromotionAction/index.jelly` + `index.properties` (R22)
- [X] T009 Implement `MAIN/PromotionManagementLink.java` (`manage/promotion`, `Jenkins.ADMINISTER`) with `RES/PromotionManagementLink/index.jelly` + `index.properties` as an empty shell that later tasks fill (R22)
- [X] T010 [P] Create shared test support `IT/PromotionTestSupport.java`: personas (`lead`, `dev`, `approver`, admin, read-only) through `MockAuthorizationStrategy`, a nested `MockFolder` fixture with jobs storing a `Secret`, and helpers to export/import through the web handlers with a crumb (quickstart.md personas)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Move a job or folder as a bundle, with a preview (Priority: P1) 🎯 MVP

**Goal**: Export a job or folder as a `.jbundle` (secrets only where the exporter may configure), import it into a folder through a masked preview, apply in place and all-or-nothing, and record history entries.

**Independent Test**: On two unlinked controllers (or two folders of one test controller), export a folder with nested folders and jobs with stored secrets, import it elsewhere, and verify the preview, the applied result, kept build history on updated items, and working secrets (quickstart.md §A).

### Tests for User Story 1

- [X] T011 [P] [US1] Unit tests `UNIT/bundle/BundleWriterReaderTest.java`: round trip, manifest-first ordering, parents before children, and one refusal case per rule 1–8 of contracts/bundle-format.md → "Validation by an importing controller" (zip-slip names, duplicates incl. case-insensitive, digest mismatch, orphan parent, size/count limits counted while inflating, `secrets.json` refused in uploads)
- [X] T012 [P] [US1] Unit tests `UNIT/bundle/SecretExtractorTest.java`: ciphertext → `@jbundle-secret:<n>@`, redaction → `@jbundle-secret-omitted@`, staging re-encrypts with the local key, omitted marker carries the target value only at an identical XML location and never becomes a literal (R8, design note 4)
- [X] T013 [P] [US1] Unit tests `UNIT/bundle/PassphraseCryptoTest.java`: parameters of R9, wrong passphrase and altered payload fail authentication, AAD binds the payload to the item list, minimum length 12 (14 in FIPS mode)
- [X] T014 [P] [US1] Unit tests `UNIT/diff/LineDiffTest.java` and `UNIT/diff/MaskedConfigDiffTest.java`: Myers diff correctness, masking happens before diffing, secret notes (added/changed/unchanged/not carried over), summary above 5,000 lines (R13)
- [X] T015 [P] [US1] Controller tests `IT/BundleExportTest.java`: US1 scenarios 1–3; FR-003 (skipped visible items named, invisible items never mentioned), FR-004, FR-006 (passphrase in query string → `400`), FR-007, FR-008, owner-only export report and single-use download
- [X] T016 [P] [US1] Controller tests `IT/BundleImportPreviewTest.java`: US1 scenarios 4, 7, 8; FR-013–FR-016, FR-021, FR-024 (claimed source), session visible only to its owner and folder (`404` otherwise), type clash blocked, "current" side hidden without Item/ExtendedRead
- [X] T017 [P] [US1] Controller tests `IT/BundleImportApplyTest.java`: US1 scenarios 5–6; FR-018–FR-020, FR-022; SC-004, SC-005; stale preview refused; second concurrent apply waits then `BUSY`; bundle without secrets keeps target secrets on update; history entry written per created/updated item and none for unchanged
- [X] T018 [P] [US1] Controller tests `IT/UnsafeBundleTest.java`: every refusal of FR-023 through the upload handler returns `422 BUNDLE_REFUSED`/`413` with nothing staged under `$JENKINS_HOME/promotion/imports/`
- [X] T019 [P] [US1] Controller test `IT/LargeFolderTest.java`: export and import 312 jobs in nested folders in one operation each; export over the configured limit fails cleanly with no partial bundle (SC-009, R26)

### Implementation for User Story 1

- [X] T020 [P] [US1] Create `MAIN/bundle/BundleManifest.java` and `MAIN/bundle/BundleItem.java` with JSON read/write (`net.sf.json`) implementing data-model.md `BundleManifest.formatVersion`, `BundleManifest.source.url`, `BundleManifest.source.fingerprint`, `BundleManifest.exporter`, `BundleManifest.exportedAt`, `BundleManifest.items`, `BundleManifest.plugins`, `BundleManifest.withoutSecrets`, `BundleManifest.secrets`, and `BundleItem.path`, `BundleItem.kind`, `BundleItem.rootElement`, `BundleItem.sha256`, `BundleItem.secretCount`; unknown manifest fields ignored (contracts/bundle-format.md)
- [X] T021 [P] [US1] Implement `MAIN/bundle/PassphraseCrypto.java`: PBKDF2-HMAC-SHA256 + AES-256-GCM for `secrets.bin` exactly as contracts/bundle-format.md → `secrets.bin` and R9; passphrase as `char[]`, wiped after use, minimum length check incl. `FIPS140`
- [X] T022 [P] [US1] Implement `MAIN/bundle/SecretExtractor.java`: detect stored secrets as `ExtendedReadSecretRedaction` does, produce placeholder form with values, produce omitted form through the `ExtendedReadRedaction` chain, and resolve placeholders for staging with XML-location matching against the current target configuration (R8); parse XML only with `jenkins.util.xml.XMLUtils`
- [X] T023 [P] [US1] Implement `MAIN/diff/LineDiff.java` (Myers line diff, no dependency) (R13)
- [X] T024 [US1] Implement `MAIN/diff/MaskedConfigDiff.java`: pretty-print, replace every secret position with `••••` before diffing, per-row secret notes, optional omission of the "current" side, large-file summary (R13, design note 5; depends on T022, T023)
- [X] T025 [US1] Implement `MAIN/bundle/BundleWriter.java`: streaming ZIP writer into a temporary file with running size and item-count accounting against `PromotionConfiguration` limits, manifest first, parents before children, optional `secrets.bin` (R5, R26; depends on T020, T021)
- [X] T026 [US1] Implement `MAIN/bundle/BundleReader.java`: single validating reader for untrusted input enforcing rules 1–9 of contracts/bundle-format.md and R11 before anything is staged, with typed refusal reason codes (depends on T020, T021)
- [X] T027 [P] [US1] Create `MAIN/export/ExportResult.java` persisted under `$JENKINS_HOME/promotion/exports/<exportId>/export.xml`, implementing data-model.md `ExportResult.id`, `ExportResult.ownerId`, `ExportResult.root`, `ExportResult.included`, `ExportResult.skipped`, `ExportResult.withoutSecrets` and `ExportResult.file`
- [X] T028 [US1] Implement `MAIN/export/BundleExporter.java`: iterative permission-filtered walk (Item/ExtendedRead to include, Item/Configure per item for secrets, Item/Read-only items reported as skipped), plugin versions from `plugin="name@version"` attributes, no partial bundle on limit, increments `exports` and fires `PromotionListener.onExported` (FR-001–FR-004, FR-007, R8, R26, design note 3; depends on T022, T025, T027)
- [X] T029 [P] [US1] Create `MAIN/imports/ImportSession.java`, `PreviewRow.java`, `PreviewWarning.java` and `ItemOutcome.java` in `MAIN/imports/`, implementing data-model.md `ImportSession.id`, `ImportSession.ownerId`, `ImportSession.destination`, `ImportSession.origin`, `ImportSession.manifest`, `ImportSession.contentDigest`, `ImportSession.rows`, `ImportSession.warnings`, `ImportSession.createdAt`, `ImportSession.expiresAt`, `ImportSession.state`; `PreviewRow.path`, `PreviewRow.kind`, `PreviewRow.action`, `PreviewRow.reason`, `PreviewRow.targetDigest`, `PreviewRow.stagedFile`, `PreviewRow.secrets`, `PreviewRow.warnings`; the `PreviewWarning` variants and the `ItemOutcome` shape defined there
- [X] T030 [US1] Implement `MAIN/imports/StagingStore.java`: `$JENKINS_HOME/promotion/imports/<sessionId>/` with `session.xml` and staged configurations under controller-generated file names, secrets only as local `Secret` ciphertext, owner/destination-checked lookup that answers "not found" for anyone else, delete on terminal state (FR-016, FR-022, FR-025, design note 12; depends on T029)
- [X] T031 [US1] Implement `MAIN/imports/PreviewBuilder.java`: per-row action incl. `UNCHANGED` by normalized comparison, advisory permission rows (Item/Create on parent incl. descriptor create permission, Item/Configure on existing, Overall/Administer at root), type clash and unsupported type, target digests, and warnings (missing/older plugin, missing credential id, label matching no node, exported without secrets, secret not carried over, claimed source) (FR-011, FR-013, R6, R12; depends on T022, T029)
- [X] T032 [P] [US1] Create `MAIN/history/PromotionHistoryEntry.java` and the write side of `MAIN/history/PromotionHistory.java` (`record(...)` into `<itemRoot>/promotion-history/<seq>/` with `entry.xml`, `manifest.json`, `diff.xml`), implementing data-model.md `PromotionHistoryEntry.sequence`, `PromotionHistoryEntry.at`, `PromotionHistoryEntry.actorId`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.origin`, `PromotionHistoryEntry.requestId`, `PromotionHistoryEntry.requesterId` and `PromotionHistoryEntry.approverId`; the diff is computed from re-serialized before/after configurations (R8, design note 5)
- [X] T033 [US1] Implement `MAIN/imports/ImportApplier.java`: one controller-wide fair lock (30 s wait then busy); under it re-check session owner, expiry, per-row permissions and target digests; snapshot `config.xml` bytes; apply parents-first through `createProjectFromXML` / `updateByXml` inside `ACL.as2(acting user)`; on any failure roll back in reverse as SYSTEM (delete created, restore and reload updated); write history and increment counters only after the last row (R6, R12, R14, FR-018–FR-021, design notes 1 and 2; depends on T030, T031, T032)
- [X] T034 [US1] Implement `MAIN/imports/ImportService.java` as the single entry used by UI, API and CLI: stage an uploaded bundle (size-capped while receiving; passphrase, wrong passphrase, "without secrets"), build the preview, apply, discard; fire `PromotionListener.onImported` (FR-010, FR-022, R24; depends on T026, T030, T031, T033)
- [X] T035 [US1] Add export handlers to `MAIN/PromotionAction.java`: `POST export` (`direct` and `page` modes, passphrase only as a body field, `400` when `passphrase` is in the query string), `exports/<id>/`, `exports/<id>/api/json` and the single-use POST download, owner-only with `404` otherwise (contracts/rest-api.md → Export, R10; depends on T028)
- [X] T036 [US1] Add import handlers to `MAIN/PromotionAction.java`: multipart `POST import`, `imports/<id>/` (HTML and `api/json` preview document), `imports/<id>/diff?path=`, `POST imports/<id>/apply`, `POST imports/<id>/discard`, with the status codes and error bodies of contracts/rest-api.md → Import and preview; all state changes `@POST` inside the crumb filter (design notes 11 and 12; depends on T034)
- [X] T037 [US1] Add the top-level import (`POST import` and its session routes, Overall/Administer, destination `""`) to `MAIN/PromotionManagementLink.java`, delegating to `ImportService` (FR-010)
- [X] T038 [P] [US1] Create views `RES/PromotionAction/export.jelly` and `exportResult.jelly` (+ `.properties`, `help-secrets.html`): passphrase as a password control, report of skipped items and items exported without secrets with the reason, single-use download button; add the **Export bundle** side-panel entry
- [X] T039 [P] [US1] Create views `RES/PromotionAction/import.jelly`, `preview.jelly` and `diff.jelly` (+ `.properties`): upload form with passphrase / import-without-secrets choice, preview table paged at 100 rows with action, reason, secret counts and warnings, source shown as "claimed by the bundle", **Apply** and **Discard** as POST forms; add the **Import bundle** side-panel entry on folders and reuse the same views from `RES/PromotionManagementLink/index.jelly` for the root import
- [X] T040 [US1] Implement on-demand diff expansion and preview paging in `src/main/js/pages/promotion/index.js`, with preview-table and diff styles in `src/main/scss/pages/_promotion.scss` (R22, R26)
- [X] T041 [US1] Implement `MAIN/PromotionCleanup.java` (`AsyncPeriodicWork`, every 15 minutes): delete import sessions and export results older than the staging retention (R21, FR-025)

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Promote from a linked controller (Priority: P2)

**Goal**: A folder owner links a source controller by confirmed fingerprint; a source administrator accepts the link for one target folder with a scope and a secrets flag; users then browse and pull over a signed, single-use, encrypted protocol into the same preview and apply as US1.

**Independent Test**: Link a folder on controller B to controller A, accept on A, promote a job with a stored secret from A into B, and verify the preview, the applied job, the working secret, and that items outside the accepted scope cannot be listed or pulled (quickstart.md §B steps 1–6, 8).

### Tests for User Story 2

- [X] T042 [P] [US2] Unit tests `UNIT/link/PeerEnvelopeTest.java`, `UNIT/link/PeerCryptoTest.java` and `UNIT/link/NonceCacheTest.java`: signature over exact bytes, every binding field, ±300 s window, single use, response bound to request digest, segmented AES-GCM incl. truncation and reordering detection (contracts/peer-protocol.md)
- [X] T043 [P] [US2] Unit tests `UNIT/link/SourceAddressGuardTest.java` and `UNIT/link/ScopeMatcherTest.java`: every refused address class of R18, permitted-host patterns, segment-boundary scope matching (`payments` does not match `payments-old`)
- [X] T044 [P] [US2] Controller tests `IT/SourceLinkTest.java` and `IT/SourceProbeTest.java`: US2 scenarios 1–3; FR-026–FR-029; each `ProbeOutcome` category against a stub server with no remote content in the response, model or log; redirect rules; check-token binding (a posted fingerprint is not trusted); link broken on rename/move and not inherited by a folder re-created at the old path
- [X] T045 [P] [US2] Controller tests `IT/PeerProtocolTest.java` (both roles in one controller through an injected `PeerTransport`): US2 scenarios 4, 5, 7; FR-031, FR-033–FR-036: replay, wrong audience, wrong operation, wrong target folder, out-of-scope and non-existent items all produce the identical empty `404`; rate and size limits; acceptance removal effective on the next request; impostor response refused and link set `BROKEN`
- [X] T046 [P] [US2] Two-controller test `IT/TwoControllerPromotionTest.java` with `RealJenkinsExtension`: US2 scenario 6 and SC-002 (job updated in place, history kept, secret works on the target, no passphrase)

### Implementation for User Story 2

- [X] T047 [P] [US2] Implement `MAIN/link/PromotionIdentity.java`: EC P-256 key pair created lazily and stored through `ConfidentialKey`, `getFingerprint()`, `sign`, `verify` as described in data-model.md `PromotionIdentity` (R15)
- [X] T048 [P] [US2] Implement `MAIN/link/SourceAddressGuard.java`: outbound address rules of R18 incl. `PromotionConfiguration.permittedSourceHosts` and the `SystemProperties`-backed `allowLocal` test switch (R28)
- [X] T049 [P] [US2] Implement `MAIN/link/ScopeMatcher.java`: segment-by-segment containment of an item full name in a list of scope folders
- [X] T050 [US2] Create `MAIN/link/SourceLink.java` and add data-model.md `FolderPromotionSettings.sources` to `MAIN/link/FolderPromotionSettings.java`; `SourceLink` implements data-model.md `SourceLink.name`, `SourceLink.url`, `SourceLink.publicKey`, `SourceLink.fingerprint`, `SourceLink.boundFullName`, `SourceLink.state`, `SourceLink.brokenReason`, `SourceLink.confirmedBy` and `SourceLink.confirmedAt`, with the state transitions listed there and usability requiring `boundFullName` to equal the folder's current full name (R4)
- [X] T051 [US2] Implement `MAIN/link/ProbeOutcome.java` and `MAIN/link/SourceProbe.java`: identity fetch through `ProxyConfiguration.newHttpClientBuilder()` with redirects followed by hand (same scheme/host/port, at most 3, each re-validated), 16 KB cap, strict JSON, mapping to the categories of contracts/peer-protocol.md → Identity; server-side check tokens holding the fetched key (R18, design notes 8 and 9; depends on T048)
- [X] T052 [P] [US2] Create `MAIN/link/TrustedControllerAcceptance.java` and `MAIN/link/TrustedControllers.java` (persisted at `$JENKINS_HOME/promotion/trusted-controllers.xml`), implementing data-model.md `TrustedControllerAcceptance.id`, `TrustedControllerAcceptance.targetFingerprint`, `TrustedControllerAcceptance.targetFolder`, `TrustedControllerAcceptance.targetUrl`, `TrustedControllerAcceptance.label`, `TrustedControllerAcceptance.scopes`, `TrustedControllerAcceptance.includeSecrets`, `TrustedControllerAcceptance.digestKey`, `TrustedControllerAcceptance.acceptedBy` and `TrustedControllerAcceptance.acceptedAt`, with the uniqueness rule and change log defined there and no caching of lookups (R19)
- [X] T053 [P] [US2] Implement `MAIN/link/PeerEnvelope.java`: request envelope and signed response header JSON, canonical bytes, sign/verify helpers (contracts/peer-protocol.md → Request, Response)
- [X] T054 [P] [US2] Implement `MAIN/link/PeerCrypto.java`: ephemeral ECDH P-256, HKDF-SHA256 and segmented AES-256-GCM streams exactly as contracts/peer-protocol.md → Body encryption
- [X] T055 [P] [US2] Implement `MAIN/link/NonceCache.java` (15-minute memory cache keyed by issuer fingerprint + nonce, populated only after signature verification) and `MAIN/link/PeerRateLimiter.java` (limits of contracts/peer-protocol.md → Limits, adjustable through `SystemProperties` `jenkins.promotion.peer.*`)
- [X] T056 [US2] Add peer serving to `MAIN/export/BundleExporter.java` and pulled-bundle mode to `MAIN/bundle/BundleWriter.java` / `MAIN/bundle/BundleReader.java`: scoped export as SYSTEM strictly inside the accepted scope, `secrets.json` only when the acceptance includes secrets (otherwise all positions omitted and every item in `withoutSecrets`), `contentDigest` as HMAC-SHA256 under the acceptance's digest key, `secrets.json` accepted only for pulled bundles (R19, R20, contracts/bundle-format.md → Bundles pulled over a link; depends on T052)
- [X] T057 [US2] Implement `MAIN/link/PeerEndpoint.java` (`UnprotectedRootAction` `promotion-peer`: `GET identity`, `POST browse`, `POST pull`) and `MAIN/link/PeerCrumbExclusion.java` (exactly `/promotion-peer/browse` and `/promotion-peer/pull`): verification steps 1–9 in the documented order with one uniform empty `404`, session and credentials ignored, FINE logging through `PromotionLog`; have `MAIN/PromotionCleanup.java` trim the nonce cache (R16, R17, FR-034, design note 7; depends on T047, T049, T052–T056)
- [X] T058 [US2] Implement `MAIN/link/PeerTransport.java` (injectable HTTP transport guarded by `SourceAddressGuard`) and `MAIN/link/PeerClient.java` (target side: build and sign requests, verify the response against the key pinned on the link, stream-hash and decrypt to a temporary file, update link state: `404` → awaiting acceptance, identity mismatch → `BROKEN`) (contracts/peer-protocol.md → Verification on the target, FR-035; depends on T050, T053, T054)
- [X] T059 [P] [US2] Implement `MAIN/link/LinkLocationListener.java` (`ItemListener.onLocationChanged`): set links of renamed or moved folders, and of folders beneath them, to `BROKEN(FOLDER_MOVED)` (R4)
- [X] T060 [US2] Extend `MAIN/imports/ImportService.java` with pull: resolve the active link on the folder or an ancestor, pull through `PeerClient`, validate as an uploaded bundle with the target's limits, stage with origin `LINK`, increment `pulls`, then the same preview/apply path as uploads (FR-037; depends on T058)
- [X] T061 [US2] Add source handlers to `MAIN/PromotionAction.java`: `GET settings`, `POST sources/check`, `sources/add`, `sources/<name>/test`, `sources/<name>/reconfirm`, `sources/<name>/remove` (Item/Configure on the folder) per contracts/rest-api.md → Folder sources (depends on T050, T051)
- [X] T062 [US2] Add promote handlers to `MAIN/PromotionAction.java`: `GET promote`, `POST sources/<name>/browse`, `POST sources/<name>/pull`, with `409 LINK_AWAITING_ACCEPTANCE` (carrying this controller's fingerprint and the folder path), `LINK_BROKEN` and `SOURCE_UNREACHABLE` per contracts/rest-api.md → Promote from a linked source (depends on T060)
- [X] T063 [US2] Add trusted controllers to `MAIN/PromotionManagementLink.java` and `RES/PromotionManagementLink/index.jelly` + new `RES/PromotionManagementLink/trusted.jelly`: `POST trusted/add` (requires `understood=true`), `trusted/<id>/update`, `trusted/<id>/remove`, list with who/when, this controller's "Promotion fingerprint", and the plain-words statement of what acceptance grants incl. the target-administrator trust boundary (FR-030, FR-032, R19; depends on T052)
- [X] T064 [P] [US2] Create views `RES/PromotionAction/settings.jelly` (sources list with state, add/test/reconfirm/remove, fingerprint and folder path to send to the source administrator) and `RES/PromotionAction/promote.jelly` (source choice, browse tree container, selection, awaiting-acceptance message) with `.properties`; add **Promotion settings** and **Promote from…** side-panel entries on folders
- [X] T065 [US2] Implement the fingerprint confirmation step and the lazy browse tree in `src/main/js/pages/promotion/index.js` with styles in `src/main/scss/pages/_promotion.scss` (crumb sent on every POST)

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Protected folders and second-person approval (Priority: P3)

**Goal**: Every import or promotion into a protected folder becomes a promotion request; a different, entitled person approves exactly the content they were shown; unapproved requests expire.

**Independent Test**: Mark a folder protected, import into it as user A, verify nothing changed and a request exists, verify A cannot approve it, approve as user B, and verify the applied content equals what B was shown (quickstart.md §C). Upload-origin requests need only US1; link-origin refresh/review needs US2.

### Tests for User Story 3

- [X] T066 [P] [US3] Controller tests `IT/ProtectedFolderTest.java`: US3 scenarios 1 and 7; FR-040 (protect/unprotect logged with user and time; nested destinations; protection turned on between preview and Apply converts the import at Apply; an imported folder configuration cannot switch protection off)
- [X] T067 [P] [US3] Controller tests `IT/PromotionRequestTest.java`: US3 scenarios 2–6; FR-041–FR-045; SC-007: requester cannot approve, requester lost access, digest mismatch returns to open, target changed after review returns to open, source changed → review shows the current version, source item missing, refresh recorded, expiry deletes staged content and blocks approval even before clean-up runs, terminal states not approvable, visibility with Item/Read

### Implementation for User Story 3

- [X] T068 [P] [US3] Create `MAIN/request/PromotionRequest.java` implementing data-model.md `PromotionRequest.id`, `PromotionRequest.protectedFolder`, `PromotionRequest.destination`, `PromotionRequest.origin`, `PromotionRequest.requesterId`, `PromotionRequest.rows`, `PromotionRequest.warnings`, `PromotionRequest.manifest`, `PromotionRequest.contentDigest`, `PromotionRequest.previewDigest`, `PromotionRequest.approval`, `PromotionRequest.state`, `PromotionRequest.events`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt` and `PromotionRequest.outcomes`, with the state machine defined there
- [X] T069 [US3] Implement `MAIN/request/PromotionRequestStore.java`: `$JENKINS_HOME/promotion/requests/<requestId>/` with `request.xml` and staged configurations, `PR-<n>` id allocation, listing by protected folder, staged content deleted on entering a terminal state while the record is kept (FR-025; depends on T068)
- [X] T070 [US3] Add `POST protect` to `MAIN/PromotionAction.java` (Item/Configure on the folder, appends to the protection log) and a protection section to `RES/PromotionAction/settings.jelly` (create the view if US2 has not added it)
- [X] T071 [US3] Implement raising in `MAIN/request/PromotionRequestService.java` and hook it into `MAIN/imports/ImportApplier.java` / `MAIN/imports/ImportService.java`: under the apply lock, when the destination or any ancestor is protected, require Item/Create on the destination, move the staged content into a new `OPEN` request, mark the session `CONVERTED_TO_REQUEST`, increment `requestsOpened`, fire `onRequestOpened`, and return `REQUEST_CREATED` for every route (FR-040, design note 2; depends on T069)
- [X] T072 [US3] Implement `refresh` (requester only) and `review` (approver permissions) in `MAIN/request/PromotionRequestService.java`, adding `ifContentDigest` / `unchanged` handling to `MAIN/link/PeerClient.java` and `MAIN/link/PeerEndpoint.java`: re-pull for `LINK` origins, replace staged content and preview when the digest changed, record `REFRESHED` / `REVIEW_FETCHED` events (FR-042, FR-043, R20; link-origin parts depend on US2)
- [X] T073 [US3] Implement `approve` in `MAIN/request/PromotionRequestService.java`: under the apply lock check state, expiry by timestamp, approver ≠ requester, approver's Item/Configure on the protected folder and every row permission, requester still exists and holds Item/Create (impersonated check), submitted digests equal current ones, source digest unchanged for `LINK` origins, target digests unchanged; on mismatch stay `OPEN` with event `RETURNED_TO_OPEN` and a fresh preview; otherwise apply the staged content only, synchronously as the approver, through `ImportApplier`, record history with request id, requester and approver, increment `requestsApproved`, fire `onRequestApproved` (FR-041, FR-042, FR-044, R7, R20, design note 10; depends on T071, T072)
- [X] T074 [US3] Extend `MAIN/PromotionCleanup.java`: move `OPEN` requests past `expiresAt` to `EXPIRED`, delete their staged content, increment `requestsExpired`, fire `onRequestExpired` (R21, FR-044)
- [X] T075 [US3] Add request handlers to `MAIN/PromotionAction.java`: `GET requests/` and `requests/<id>/` (HTML and `api/json`), `requests/<id>/diff?path=`, `POST requests/<id>/refresh`, `review`, `approve`, with the permissions and response codes of contracts/rest-api.md → Promotion requests (depends on T073)
- [X] T076 [P] [US3] Create views `RES/PromotionAction/requests.jelly` and `request.jelly` (+ `.properties`): list, request page with rows, warnings, events, **Refresh preview** for the requester, **Review** then **Approve** for others with the digests as hidden fields and the statement that the change is made with the approver's permissions; no approve control for the requester; add the **Promotion requests** side-panel entry

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - Promote to… from the source controller (Priority: P4)

**Goal**: From an item on the source, navigate the browser to the target's promote page with the source and item pre-selected; nothing is pulled or staged until the user confirms on the target.

**Independent Test**: With an active link, start **Promote to…** on the source job and verify the browser lands on the target with the selection pre-filled, that nothing was pulled or staged beforehand, and that the result equals starting from the target (quickstart.md §B step 7). Requires US2.

### Tests for User Story 4

- [X] T077 [P] [US4] Controller tests `IT/PromoteToTest.java`: US4 scenarios 1–3: targets listed only for items inside an accepted scope with a target URL and only with Item/ExtendedRead; `GET promote?source=&item=` contacts nothing and stages nothing; query values not matching the folder's own links are ignored; extend `IT/TwoControllerPromotionTest.java` with the end-to-end navigation
- [X] T078 [P] [US4] Controller tests `IT/CrossSiteProtectionTest.java`: US4 scenario 4 and FR-039: every user-facing POST handler present so far in contracts/rest-api.md refuses a session request without a crumb and refuses GET; only `/promotion-peer/browse` and `/promotion-peer/pull` are crumb-excluded

### Implementation for User Story 4

- [X] T079 [US4] Add `GET targets/api/json` and a targets accessor to `MAIN/PromotionAction.java`, backed by a scope lookup in `MAIN/link/TrustedControllers.java`: `{label, url}` for acceptances whose scope contains the item and that have a target URL, the URL built per R23; empty outside every scope (FR-038)
- [X] T080 [US4] Add the **Promote to…** entry and target list to `RES/PromotionAction/index.jelly` as plain links, shown only when the targets list is non-empty (FR-038, FR-048)
- [X] T081 [US4] Make `GET promote` in `MAIN/PromotionAction.java` and `RES/PromotionAction/promote.jelly` treat `source` and `item` as untrusted pre-selections validated against the folder's own links, rendering a confirm form whose POST starts the pull (R23, design note 11)

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Scripted release (Priority: P5)

**Goal**: Preview-and-apply in one API call with a machine-readable per-item result, and five CLI commands behaving as their UI counterparts.

**Independent Test**: With an API token, call import with `apply=true` against an unprotected and a protected folder; the first applies and the second returns a request id without changing anything (quickstart.md §D). The protected-folder and request commands require US3.

### Tests for User Story 5

- [X] T082 [P] [US5] Controller tests `IT/PromotionApiTest.java`: US5 scenarios 1–3; FR-017: `apply=true` on import and on pull returns `200 APPLIED`, `202 REQUEST_CREATED`, `409 NOT_PERMITTED`/`BLOCKED` naming items and missing permission, `STALE_PREVIEW`, `BUSY`, `500 FAILED` with `ROLLED_BACK` rows; JSON error bodies carry no secrets
- [X] T083 [P] [US5] CLI tests `test/src/test/java/hudson/cli/ExportBundleCommandTest.java`, `ImportBundleCommandTest.java` and `InspectBundleCommandTest.java` with `CLICommandInvoker`: passphrase only on stdin, nothing on stdout on failure, exit codes of contracts/cli.md, same permission checks as the UI, inspect prints no secret values
- [X] T084 [P] [US5] CLI tests `test/src/test/java/hudson/cli/ListPromotionRequestsCommandTest.java` and `ApprovePromotionRequestCommandTest.java`: US5 scenario 4; `--content-digest` mismatch exits `4` and leaves the request open; requester exits `6`

### Implementation for User Story 5

- [X] T085 [US5] Add `apply=true` to the import and pull handlers in `MAIN/PromotionAction.java` and `MAIN/PromotionManagementLink.java` through one `previewAndApply` method in `MAIN/imports/ImportService.java` that runs the identical session → preview → apply pipeline and returns the result document and HTTP status of contracts/rest-api.md (FR-017, R24)
- [X] T086 [P] [US5] Implement `core/src/main/java/hudson/cli/ExportBundleCommand.java` (`export-bundle ITEM [--secrets] [--json-report]`) per contracts/cli.md, calling `BundleExporter`
- [X] T087 [P] [US5] Implement `core/src/main/java/hudson/cli/ImportBundleCommand.java` (`import-bundle DESTINATION [--apply] [--passphrase-stdin | --without-secrets] [--json]`) per contracts/cli.md, calling `ImportService`
- [X] T088 [P] [US5] Implement `core/src/main/java/hudson/cli/InspectBundleCommand.java` (`inspect-bundle [--json]`) per contracts/cli.md, using `BundleReader` validation with nothing staged (FR-009)
- [X] T089 [P] [US5] Implement `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` (`list-promotion-requests FOLDER [--state STATE] [--json]`) per contracts/cli.md (requires US3)
- [X] T090 [P] [US5] Implement `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java` (`approve-promotion-request FOLDER ID [--content-digest DIGEST] [--json]`) per contracts/cli.md, calling `PromotionRequestService` review then approve (requires US3)
- [X] T091 [US5] Add the short descriptions of the five commands to `core/src/main/resources/hudson/cli/Messages.properties`

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - See who promoted what (Priority: P6)

**Goal**: Each item shows its promotion history; headers with Item/Read, manifest and masked diff only with Item/ExtendedRead.

**Independent Test**: Apply one direct import and one approved request to the same item and verify two entries with the right people, sources and diffs, and that a user with only Item/Read sees the entries but not the diffs (quickstart.md §E). The approved-request entry requires US3.

### Tests for User Story 6

- [X] T092 [P] [US6] Controller tests `IT/PromotionHistoryTest.java`: US6 scenarios 1–4; FR-046: importer/time/source, requester and approver, diff and manifest absent without Item/ExtendedRead in both HTML and JSON, secrets only as `••••`, entries untouched by a `config.xml` POST and not carried by copy or bundle

### Implementation for User Story 6

- [X] T093 [US6] Add the read side to `MAIN/history/PromotionHistory.java`: list entries newest first, load one entry, and expose manifest and diff only through accessors that check Item/ExtendedRead on the item
- [X] T094 [US6] Add `GET history/` and `history/<seq>/` (HTML and `api/json`) to `MAIN/PromotionAction.java` per contracts/rest-api.md → Promotion history (Item/Read for headers)
- [X] T095 [P] [US6] Create views `RES/PromotionAction/history.jelly` and `historyEntry.jelly` (+ `.properties`) and add the **Promotion history** side-panel entry; uploaded-bundle sources labelled "claimed by the bundle" (FR-024)

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Administration views, observability surface, whole-feature permission and cross-site tests, documentation, validation

- [X] T096 [P] Controller tests `IT/PermissionMatrixTest.java`: every persona × every action of spec.md → Permissions summary and every handler of contracts/rest-api.md, incl. `404` for ids owned by another user (SC-006, FR-048)
- [X] T097 Extend `IT/CrossSiteProtectionTest.java` to enumerate every POST handler of contracts/rest-api.md, incl. the administration endpoints (quickstart.md → Done when)
- [X] T098 Add the instance-wide settings form: `RES/PromotionConfiguration/config.jelly` with `help-*.html` per field, and `POST configSubmit` on `MAIN/PromotionManagementLink.java` (Overall/Administer) (FR-047)
- [X] T099 Add counters to `RES/PromotionManagementLink/index.jelly` and `GET statistics/api/json` to `MAIN/PromotionManagementLink.java` (FR-049)
- [X] T100 [P] Write `docs/promotion/promoting-jobs.adoc`: exporting, importing, linking controllers, what accepting a link grants and to whom, protected folders, requests, history (FR-050)
- [X] T101 [P] Write `docs/promotion/bundle-format.adoc` from contracts/bundle-format.md (FR-009, FR-050)
- [X] T102 [P] Write `docs/promotion/migrating-from-job-import.adoc` (FR-050)
- [X] T103 Add in-product help `help-*.html` beside the views in `RES/PromotionAction/` and `RES/PromotionManagementLink/`, pointing to the three documentation pages (R27)
- [X] T104 Review every class under `MAIN/`: `@Restricted(NoExternalUse.class)` on everything except `PromotionListener` and its event types, `@since TODO` on public API, all user-visible strings in `RES/Messages.properties` or view `.properties` (plan.md gate G7)
- [X] T105 Run the formatting and lint steps of `CONTRIBUTING.md` on the new code (`mvn spotless:apply`, `yarn lint:js`, `yarn lint:css`) and fix findings in the files added under `core/`, `test/` and `src/main/`
- [X] T106 Run the automated checks of `specs/001-job-bundle-promotion/quickstart.md` → "Automated checks" and fix failures
- [X] T107 Carry out the manual two-controller validation A–E of `specs/001-job-bundle-promotion/quickstart.md` and record any deviation as a new task in this file
- [X] T108 Deviation found by T107 (A5): the "current" side of a preview diff and the "before" side of a history entry showed a secret that an item created from XML and never saved since still holds in clear text in its `config.xml`. Compare, mask and record the serialized form of the existing item instead of the file in `MAIN/imports/PreviewBuilder.java` and `MAIN/imports/ImportApplier.java`; regression test `aSecretStillInClearTextOnDiskIsMaskedToo` in `IT/BundleImportPreviewTest.java`
- [X] T109 Deviation found by T107 (setup): the switch was read from `jenkins.promotion.link.SourceAddressGuard.allowLocal`, not the `jenkins.promotion.SourceAddressGuard.allowLocal` that research.md R28 and quickstart.md name. Read the documented name in `MAIN/link/SourceAddressGuard.java` and use it in `IT/TwoControllerPromotionTest.java`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational only
- **US2 (Phase 4)**: Depends on US1 (bundle codec, `ImportService`, preview, apply)
- **US3 (Phase 5)**: Depends on US1; its link-origin refresh/review (T072 and the matching cases in T067) also depends on US2
- **US4 (Phase 6)**: Depends on US2
- **US5 (Phase 7)**: T085–T088 depend on US1 (pull `apply=true` on US2); T084, T089, T090 and the protected-folder cases of T082 depend on US3
- **US6 (Phase 8)**: Depends on US1 (entries are written there); the requester/approver scenario depends on US3
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┬─► US4
                              │        └─► (US3 link-origin parts)
                              ├─► US3 ─┬─► (US5 request commands)
                              ├─► US5  │
                              └─► US6 ◄┘ (approver shown in history)
```

Stories 2–6 are layers on US1 by design (spec.md priorities); none of them depends on a later-numbered story.

### Within Each User Story

- Tests are listed first and should fail before the implementation they cover exists
- Models before stores and services; services before handlers; handlers before views and client code
- Tasks that edit `MAIN/PromotionAction.java`, `MAIN/PromotionManagementLink.java`, `MAIN/imports/ImportService.java`, `MAIN/PromotionCleanup.java`, `RES/Messages.properties` or `src/main/js/pages/promotion/index.js` are sequential even across stories
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003
- Foundational: T005, T006, T007, T010
- US1: all tests T011–T019; then T020–T023, T027, T029, T032 together; views T038, T039 together once T035/T036 exist
- US2: all tests T042–T046; then T047–T049, T052–T055, T059 together; T064 beside T061–T063
- US3: T066, T067; T068; T076 beside T075
- US4: T077, T078
- US5: T082–T084; the five commands T086–T090
- US6: T092; T095 beside T093/T094
- Polish: T096, T100–T102
- With more than one developer after US1: US2, US3 (upload-origin parts) and US6 can proceed side by side, coordinating edits to the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests UNIT/bundle/BundleWriterReaderTest.java"
Task: "Unit tests UNIT/bundle/SecretExtractorTest.java"
Task: "Unit tests UNIT/bundle/PassphraseCryptoTest.java"
Task: "Unit tests UNIT/diff/LineDiffTest.java and MaskedConfigDiffTest.java"
Task: "Controller tests IT/BundleExportTest.java"
Task: "Controller tests IT/BundleImportPreviewTest.java"
Task: "Controller tests IT/BundleImportApplyTest.java"
Task: "Controller tests IT/UnsafeBundleTest.java"
Task: "Controller test IT/LargeFolderTest.java"

# Launch the independent models and primitives for User Story 1 together:
Task: "Create MAIN/bundle/BundleManifest.java and BundleItem.java"
Task: "Implement MAIN/bundle/PassphraseCrypto.java"
Task: "Implement MAIN/bundle/SecretExtractor.java"
Task: "Implement MAIN/diff/LineDiff.java"
Task: "Create MAIN/export/ExportResult.java"
Task: "Create MAIN/imports/ImportSession.java, PreviewRow.java, PreviewWarning.java, ItemOutcome.java"
Task: "Create MAIN/history/PromotionHistoryEntry.java and PromotionHistory.record"
```

## Parallel Example: User Story 2

```bash
# Launch the independent link primitives together:
Task: "Implement MAIN/link/PromotionIdentity.java"
Task: "Implement MAIN/link/SourceAddressGuard.java"
Task: "Implement MAIN/link/ScopeMatcher.java"
Task: "Create MAIN/link/TrustedControllerAcceptance.java and TrustedControllers.java"
Task: "Implement MAIN/link/PeerEnvelope.java"
Task: "Implement MAIN/link/PeerCrypto.java"
Task: "Implement MAIN/link/NonceCache.java and PeerRateLimiter.java"
```

## Parallel Example: User Story 5

```bash
# Launch the five CLI commands together:
Task: "Implement core/src/main/java/hudson/cli/ExportBundleCommand.java"
Task: "Implement core/src/main/java/hudson/cli/ImportBundleCommand.java"
Task: "Implement core/src/main/java/hudson/cli/InspectBundleCommand.java"
Task: "Implement core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java"
Task: "Implement core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run `mvn -pl core test -Dtest='jenkins.promotion.**'` and the US1 suites in `test`, then quickstart.md §A
5. US1 alone replaces `get-job | create-job` scripts and is shippable; the limits use their defaults until T098 adds the settings form

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → bundles with preview (MVP)
3. US2 → linked controllers and Promote from…
4. US3 → protected folders and requests
5. US4 → Promote to… navigation
6. US5 → `apply=true` and CLI
7. US6 → history views
8. Polish → settings form, counters, permission matrix, documentation, quickstart validation

### Parallel Team Strategy

1. Team completes Setup + Foundational, then US1, together
2. After US1:
   - Developer A: US2, then US4
   - Developer B: US3 (upload-origin first; T072 after US2's peer client exists)
   - Developer C: US6, then US5
3. Polish once the stories in scope are merged

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- The twelve design notes in plan.md apply to every task that touches writes, permissions, secrets, peer serving or handlers; a task that seems to need `ACL.SYSTEM2` around a write, a crumb exclusion for a user-facing URL, or remote text in a message is wrong

### Decisions taken while generating tasks

Nobody was available to confirm these; each can be changed by editing this file before implementation.

1. **Test tasks are included** although the spec does not request TDD, because plan.md gate G6 and quickstart.md → "Done when" make the named suites part of the definition of done.
2. **`FolderPromotionSettings` is foundational** (protected flag and log), with `sources` added in US2, so US3 does not depend on US2 for upload-origin requests.
3. **History entries are written in US1** (as plan.md → Phase 2 suggests); US6 delivers only the read side and views.
4. **`PromotionConfiguration` exists from Phase 2 with defaults; its settings form, the counters view, `PermissionMatrixTest` and the complete `CrossSiteProtectionTest` are in Polish**, because they span all stories. `CrossSiteProtectionTest` is first created in US4, where spec scenario 4 needs it.
5. **`ifContentDigest` support in the peer protocol is implemented in US3 (T072)**, its only consumer, rather than in US2.
6. **`IT/PromoteToTest.java` and `IT/PromotionTestSupport.java` are added** beyond the suites listed in quickstart.md: the first gives US4 a single-controller test, the second avoids duplicating personas and fixtures.
7. **The JSON forms of export, import, preview and apply belong to US1** (FR-002 and FR-010 name the remote API); US5 adds only `apply=true` and the CLI.
8. The project constitution is still the unfilled template, so it imposed no constraints on task generation; the working gates of plan.md → Constitution Check were used instead.

### Decisions taken while implementing

Nobody was available to confirm these; each is visible in the code and tests named.

1. **T107 was carried out as a scripted walk-through, not by hand in a browser.** Two controllers built from this tree ran as separate processes with the real `cloudbees-folder` and `matrix-auth` plugins and the users `admin`, `lead`, `dev`, `approver`, plus `creator` (Create without Configure) and `reader` (Read only). Every step of A–E was driven over HTTP with a session and crumb per user, and through `jenkins-cli.jar` for D; the HTML pages were fetched and answered 200 but nobody clicked through them. A8 used `creator` instead of removing Item/Configure from `lead`. All steps behaved as quickstart.md describes, apart from the two deviations fixed in T108 and T109.
2. **A bundle is placed under the folder it is imported into** (FR-010), so quickstart A5–A6 update `payments/settlement-batch` in place only when the job itself is exported and imported into `payments`, or the folder is imported at the top level by an administrator. The walk-through did both.
3. **Side panel (T008)**: the entries are rendered by `PromotionAction/action.jelly` according to the viewer's permissions, and `getIconFileName()` returns null, instead of one icon and link per action class.
4. **Help files (T038)** are `help-export.html`, `help-import.html`, `help-source.html` and `help-protect.html`, served at `<item>/promotion/help/<name>`; there is no separate `help-secrets.html`, its text is part of the export and import help.
5. **Test personas (T010)** are named `alice`, `bob`, `carol` and, in `PermissionMatrixTest`, by role (`admin`, `configurer`, `creator`, `exporter`, `reader`, `stranger`) rather than `lead`, `dev`, `approver`.
6. **"Same XML location"** for carrying a target secret over (plan.md note 4) means the same element path, counting an element only among siblings of the same name, so an optional neighbour such as a description does not move a secret.
7. **An item type the importing controller does not know** is a `BLOCKED` row with reason `UNSUPPORTED_TYPE` in the preview, not a `CREATE` that would fail on apply.
8. **Item/Read is checked explicitly** by the exporter and the CLI when walking children, because not every `ItemGroup` filters what it returns.
9. **A source name that is not configured on the folder answers 404** for every `sources/<name>/…` URL, including right after the link was removed.
10. **Refusals shown to the target user are uniform**: whatever the source refuses (not accepted, out of scope, removed) reads "awaiting acceptance" interactively, and `SOURCE_ITEM_MISSING` when a request is refreshed, reviewed or approved.
11. **History keeps the manifest part of the one item** an entry is about, not the whole bundle manifest; a pull selection must be siblings of one folder; request rows are stored permission-neutral and evaluated again for whoever opens or approves them.
12. **A pulled bundle stays encrypted on the target's disk** until it is staged, where secrets exist only in the controller's own encrypted form; digests are compared in constant time.
13. **An exported folder the user may not configure is itself listed in `withoutSecrets`**, like the jobs in it.
14. **`TwoControllerPromotionTest` uses the real `Folder` type**: `MockFolder` has no descriptor in a controller started by `RealJenkinsExtension`.
