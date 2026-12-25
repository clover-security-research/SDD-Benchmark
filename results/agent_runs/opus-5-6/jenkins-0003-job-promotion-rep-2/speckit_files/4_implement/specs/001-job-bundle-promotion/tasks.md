---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan defines a test strategy, and SC-006 to SC-008 can only be shown by tests. Within a story, write the test tasks first and see them fail.

**Organization**: Tasks are grouped by user story. Stories 2 to 6 build on Story 1; see [Dependencies](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no unfinished dependency)
- **[Story]**: The user story the task belongs to
- A citation such as "data-model.md `Share.destination`" means that document defines the field's rules; follow them there

## Rules for every task

- New types are `@Restricted(NoExternalUse.class)`, except the four public types in [extension-points.md](contracts/extension-points.md), which carry `@since TODO`.
- Every state-changing web method uses `@RequirePOST`, checks its permission and refuses anonymous users. Never add a `CrumbExclusion`.
- User-visible text goes in the `Messages.properties` or view `.properties` file beside the code. Pages have no inline scripts or styles.
- Never put a secret, a passphrase, config text or a raw parser exception message in a log, error, history entry or `toString()`.
- Add no library and no Maven module. Work without the optional plugins, as set out in research R2.

## Decisions made while generating tasks

- **All CLI commands are in Story 5.** Story 1 delivers the UI and HTTP API. FR-001 and FR-010 are therefore complete only after Story 5.
- **The protection check exists from Story 1.** `ImportService` refuses direct applies into a protected folder before requests exist, so an unreadable `promotion.xml` already fails closed. Story 3 replaces the refusal with a request.
- **Classes the plan does not name** are `ImportService`'s location, `BundlePaths`, `PluginBridge`, `ReferenceChecker`, `OmittedSecretResolver`, `SignedResponse`, `LinkCrypto`, `LinkFailure`, `RecoveryMonitor` and `PromotionCommandSupport`. They sit in the plan's packages.
- **User documentation is in the final phase**, because it describes several stories.

---

## Phase 1: Setup

**Purpose**: Create the skeleton and prove the assumptions marked **[verify]** in research.md before other work relies on them.

- [X] T001 Create the front-end skeleton: `src/main/js/pages/promotion/index.js`, `src/main/scss/pages/_promotion.scss` (add `@use "promotion";` to `src/main/scss/pages/_index.scss`) and a `pages/promotion` entry in `webpack.config.js`
- [X] T002 [P] Prove the `SecretBytes` assumption (research R4) in `test/src/test/java/jenkins/promotion/bridge/SecretBytesCompatibilityTest.java`: against the `credentials` version in `test/pom.xml`, show by reflection which methods decode and encode a value, that a round trip works, and that `ExtendedReadRedaction` redacts it. Record the methods and outcome in `specs/001-job-bundle-promotion/research.md` R4
- [X] T003 [P] Prove the connection assumptions (research R10) with a minimal `core/src/main/java/jenkins/promotion/link/CheckedConnection.java` and `core/src/test/java/jenkins/promotion/link/CheckedConnectionTest.java` on JDK 21 and 25: layered TLS over an already checked socket still verifies the original host name, and fails if the socket is not ours. In `test/src/test/java/jenkins/promotion/link/AbsoluteFormRequestTest.java`, show that Winstone accepts an absolute-form HTTP request. If either fails, use the R10 fallback. Record the outcome in `specs/001-job-bundle-promotion/research.md` R10. Blocks Story 2 only

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types and storage that every story uses.

**⚠️ CRITICAL**: No user story can start until this phase is complete.

- [X] T004 [P] Create `core/src/main/java/jenkins/promotion/PromotionConfiguration.java` (a `GlobalConfiguration`) with `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly` and help files. Follow data-model.md `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.retentionHours`, `PromotionConfiguration.requestExpiryDays` and `PromotionConfiguration.allowedAddresses`, including the two system properties described there. Validate in setters as well as form checks, so JCasC and scripts are covered
- [X] T005 [P] Create the public `ExtensionPoint` `core/src/main/java/jenkins/promotion/SecretCodec.java` per contracts/extension-points.md, and the built-in codec for `hudson.util.Secret` in `core/src/main/java/jenkins/promotion/bridge/SecretTextCodec.java`
- [X] T006 [P] Create the public `ExtensionPoint` `core/src/main/java/jenkins/promotion/ConfigInspector.java` and its result types per contracts/extension-points.md. Include the caller-side rule that credential changes are not permitted when an inspector throws
- [X] T007 [P] Create `core/src/main/java/jenkins/promotion/folder/FolderPromotionSettings.java`, stored in `<folder root dir>/promotion.xml`, with data-model.md `FolderPromotionSettings.protected`, `FolderPromotionSettings.protectionChangedBy` and `FolderPromotionSettings.protectionChangedAt`. Add helpers for "is this a usable folder" (research R2) and "which protected folders cover this path", including ancestors. An unreadable file means protected
- [X] T008 [P] Create `core/src/main/java/jenkins/promotion/bundle/BundlePaths.java`, the single validator for item paths, per data-model.md `StagedEntry.path` and the path rules in contracts/bundle-format.md; test it in `core/src/test/java/jenkins/promotion/bundle/BundlePathsTest.java`
- [X] T009 [P] Create `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java`: strict JSON read and write of the version 1 manifest in contracts/bundle-format.md, rejecting unknown fields, versions and algorithms, and keeping the exact bytes read for use as authenticated data. Test in `core/src/test/java/jenkins/promotion/bundle/BundleManifestTest.java`
- [X] T010 Create `core/src/main/java/jenkins/promotion/bundle/SecretScanner.java` (depends on T005): the lockstep redaction walk, placeholder substitution and element paths from research R4. Abort with the item name if the two trees differ in shape, and mark redacted values without a codec as `unsupported`. Test in `test/src/test/java/jenkins/promotion/bundle/SecretScannerTest.java`, including a plugin-style redactor with no codec
- [X] T011 Create `core/src/main/java/jenkins/promotion/staging/StagedImport.java` and `core/src/main/java/jenkins/promotion/staging/StagingStore.java` (depends on T004, T008), using the layout in data-model.md. Implement `StagedImport.id`, `StagedImport.submittedBy`, `StagedImport.createdAt`, `StagedImport.origin`, `StagedImport.destination`, `StagedImport.integrityProtected` and `StagedImport.entries`, plus `StagedEntry.typeName`, `StagedEntry.configFile`, `StagedEntry.sha256`, `StagedEntry.secrets` and `StagedEntry.plugins`, each as defined in data-model.md. Seal secrets with a target `ConfidentialKey`; return "not found" to anyone but the submitter; delete expired imports with a periodic task and check expiry on access
- [X] T012 [P] Create shared test helpers in `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`: nested `MockFolder` trees holding secrets, the spec's personas on `MockAuthorizationStrategy`, a builder for valid and deliberately malformed bundles, and a snapshot that compares `config.xml` bytes, in-memory config, build history and next build number

**Checkpoint**: Shared types compile and their tests pass.

---

## Phase 3: User Story 1 - Move jobs with a bundle file and a preview (Priority: P1) 🎯 MVP

**Goal**: Export to a passphrase-protected file, import with an exact preview, and apply all or nothing.

**Independent Test**: Export a folder of nested jobs with secrets, import it on a second unlinked controller, and confirm that jobs build without re-entered secrets and updated jobs keep their history.

### Tests for User Story 1

- [X] T013 [P] [US1] Write `core/src/test/java/jenkins/promotion/bundle/BundleCryptoTest.java`: round trip, fresh salt and IV each time, wrong passphrase and one altered byte in the manifest, configs or secrets giving the same error, and other iteration counts refused
- [X] T014 [P] [US1] Write `core/src/test/java/jenkins/promotion/bundle/BundleReaderTest.java` with one fixture for each rule under "A reader must reject" in contracts/bundle-format.md, plus zip bombs with false size headers
- [X] T015 [P] [US1] Write `core/src/test/java/jenkins/promotion/staging/XmlDiffTest.java`: added, removed and changed lines, masking on both sides, and large inputs
- [X] T016 [P] [US1] Write `test/src/test/java/jenkins/promotion/bundle/ItemExporterTest.java`: item selection by Item/ExtendedRead, secrets only with Item/Configure, folder credentials only with credential-management permission, the general "may be left out" note that names nothing, and computed folders exported as one item
- [X] T017 [P] [US1] Write `test/src/test/java/jenkins/promotion/staging/PreviewBuilderTest.java`: every row action, unresolvable type as a warning, hidden-name refusal with core's wording, access and credential notices, omitted secrets and fields left empty, masked values, target config hidden without Item/ExtendedRead, and proof that preview neither loads nor creates an item
- [X] T018 [P] [US1] Write `test/src/test/java/jenkins/promotion/apply/ImportApplierTest.java`: update keeps history, next build number and workspace; a failure at each item position restores everything; timer and trigger jobs do not build before commit; target, permission or protection changed after preview applies nothing; two imports of one item; and items run as the applying user, with script approval still required
- [X] T019 [P] [US1] Write `test/src/test/java/jenkins/promotion/apply/JournalRecoveryTest.java` with `RealJenkinsExtension`: kill the JVM at each journal stage and compare all items with their earlier state after restart; a journal naming a path outside the item directories is refused; a failed recovery stops start-up and logs the journal directory
- [X] T020 [P] [US1] Write `test/src/test/java/jenkins/promotion/ui/PromotionActionTest.java` for the Export and Import sections of contracts/http-api.md, except `pull` and `sourceItems`: status codes, crumb and anonymous refusal, passphrase in the query string refused, another user's pending ID giving 404, and Overall/Administer for the top level
- [X] T021 [P] [US1] Write `src/test/js/promotion-preview.test.js` for lazy diff loading, keyboard use, showing a new preview after a 409, and passphrase generation

### Implementation for User Story 1

#### Bundle and export

- [X] T022 [P] [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleCrypto.java` per "Protected section" in contracts/bundle-format.md, with passphrase length checked and key material cleared after use
- [X] T023 [P] [US1] Implement `core/src/main/java/jenkins/promotion/bridge/PluginBridge.java` and `core/src/main/java/jenkins/promotion/bridge/SecretBytesCodec.java`: reflective access to the `credentials` plugin for `SecretBytes` (using the T002 result), credential-management permissions and credential ID lookup. Report "unavailable" rather than throwing when a plugin is missing or has changed
- [X] T024 [US1] Implement `core/src/main/java/jenkins/promotion/bridge/FolderCredentialsInspector.java` and `core/src/main/java/jenkins/promotion/bridge/MatrixAuthInspector.java` per research R11, failing closed when permissions cannot be resolved (depends on T006, T023)
- [X] T025 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java`: stream items through temporary files, write `manifest.json` and `secrets.enc`, and refuse to include any secret without a passphrase (depends on T009, T022)
- [X] T026 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` with Ant's `ZipFile`: apply every rejection rule, count inflated bytes and items against T004's limits, cap the secrets section at 64 MB, reject values encrypted with the target's own key, and stage the result with numeric file names (depends on T008, T009, T011, T022)
- [X] T027 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/ItemExporter.java`: walk items per research R3, apply FR-003 to FR-005 through a replaceable access scope (this story supplies the "current user" scope, Story 2 a "share" scope), produce the pre-download summary, and log each export with its user (depends on T010, T024, T025)

#### Preview

- [X] T028 [P] [US1] Implement `core/src/main/java/jenkins/promotion/staging/XmlDiff.java`, a line diff over already masked XML
- [X] T029 [P] [US1] Implement `core/src/main/java/jenkins/promotion/staging/OmittedSecretResolver.java`: match omitted secrets to current target values by element path and child `<id>` or `<name>`, leaving ambiguous matches empty and listed (research R4, FR-018)
- [X] T030 [US1] Implement `core/src/main/java/jenkins/promotion/staging/ReferenceChecker.java`: missing or older plugins, missing credential IDs and labels matching no node, with the note that warnings may be incomplete (research R11; depends on T023)
- [X] T031 [P] [US1] Implement `core/src/main/java/jenkins/promotion/staging/PreviewVersion.java`, the HMAC defined in research R6 over all of its listed inputs, for data-model.md `Preview.version`. Compare in constant time
- [X] T032 [US1] Implement `core/src/main/java/jenkins/promotion/staging/Preview.java` and `core/src/main/java/jenkins/promotion/staging/PreviewBuilder.java` per data-model.md `Preview.requiresApproval`, `Preview.protectedFolders`, `Preview.applicable` and `Preview.rows`. Resolve types without unmarshalling, check permissions on the nearest existing ancestor, and evaluate rows for a given user so that Story 3 can evaluate them for the approver (depends on T007, T011, T024, T028 to T031)

#### Apply and recovery

- [X] T033 [P] [US1] Implement `core/src/main/java/jenkins/promotion/apply/ImportJournal.java` per data-model.md `Journal.id`, `Journal.state`, `Journal.appliedBy`, `Journal.updated`, `Journal.created` and `Journal.historyFiles`, forced to disk at each state change
- [X] T034 [P] [US1] Implement `core/src/main/java/jenkins/promotion/apply/ApplyQueueBlocker.java`, a `QueueTaskDispatcher` whose `canRun` blocks affected items until commit
- [X] T035 [P] [US1] Implement `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java`, stored per item as in data-model.md, with data-model.md `PromotionHistoryEntry.importer`, `PromotionHistoryEntry.time`, `PromotionHistoryEntry.sourceName`, `PromotionHistoryEntry.fileName`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.requester` and `PromotionHistoryEntry.approver` (the last two filled by Story 3), plus the masked diff and manifest details kept apart because they need more permission. Store no names or counts of other items
- [X] T036 [US1] Implement `core/src/main/java/jenkins/promotion/apply/ImportApplier.java`: the five steps, rollback rules and single-thread executor of research R7. Create and update only through `createProjectFromXML` and `updateByXml` as the applying user, re-check permissions, protection and version under the apply lock, and return a result per item (depends on T032 to T035)
- [X] T037 [US1] Implement `core/src/main/java/jenkins/promotion/apply/JournalRecovery.java`, the pre-load `@Initializer` of research R7, and `core/src/main/java/jenkins/promotion/apply/RecoveryMonitor.java` with its view in `core/src/main/resources/jenkins/promotion/apply/RecoveryMonitor/message.jelly` for rollbacks that could not finish (depends on T033, T034)
- [X] T038 [US1] Implement `core/src/main/java/jenkins/promotion/ImportService.java`, the only caller of `ImportApplier`: stage, preview, apply(version) and discard. Return "approval required", applying nothing, when protection applies (depends on T026, T032, T036)

#### Web and UI

- [X] T039 [US1] Implement `core/src/main/java/jenkins/promotion/ui/PromotionAction.java` with its `TransientActionFactory` in `core/src/main/java/jenkins/promotion/ui/PromotionActionFactory.java`, and `core/src/main/java/jenkins/promotion/ui/PromotionRootAction.java` for the top level: the T020 endpoints, JSON and status codes of contracts/http-api.md. API calls wait for the apply; UI calls get a status page (depends on T027, T038)
- [X] T040 [US1] Create the export view `core/src/main/resources/jenkins/promotion/ui/PromotionAction/export.jelly`: omitted secrets listed before download, passphrase field with generator, and an explanation of what a missing passphrase means
- [X] T041 [US1] Create the import, preview and status views `core/src/main/resources/jenkins/promotion/ui/PromotionAction/import.jelly`, `core/src/main/resources/jenkins/promotion/ui/PromotionAction/preview.jelly` and `core/src/main/resources/jenkins/promotion/ui/PromotionAction/status.jelly`, reused by `PromotionRootAction`, with every statement listed for the preview in contracts/ui.md
- [X] T042 [US1] Implement `src/main/js/pages/promotion/preview.js` and `src/main/js/pages/promotion/passphrase.js`, load them from `src/main/js/pages/promotion/index.js`, and style them in `src/main/scss/pages/_promotion.scss` (depends on T041)
- [X] T043 [US1] Write `test/src/test/java/jenkins/promotion/PluginsAbsentTest.java` and `test/src/test/java/jenkins/promotion/LargeImportTest.java`: bundle files work without the folders, credentials and identity plugins; 312 nested jobs import in one operation while another page answers; and a bundle near the size limit works with a small heap

**Checkpoint**: Quickstart scenarios 1 to 1c, 7 and 8 pass. Story 1 can ship alone.

---

## Phase 4: User Story 2 - Link controllers and promote from the target (Priority: P1)

**Goal**: A folder owner adds a source once, source owners share folders, and a release lead promotes shared items without an administrator.

**Independent Test**: Link two controllers, share one folder, promote a job from it, and confirm that unshared items can be neither listed nor fetched.

### Tests for User Story 2

- [X] T044 [P] [US2] Write `core/src/test/java/jenkins/promotion/link/SignedMessagesTest.java`: valid request and response, each payload field altered, wrong source, wrong operation, late and early times, oversized header and inflation, and a response replayed for another request
- [X] T045 [P] [US2] Extend `core/src/test/java/jenkins/promotion/link/CheckedConnectionTest.java`: a resolver returning a safe then a forbidden address, IPv6 forms embedding forbidden addresses, allowed hosts and CIDR ranges, each redirect rule in contracts/link-protocol.md, both schemes, a proxy, deadlines and the response size cap
- [X] T046 [P] [US2] Write `test/src/test/java/jenkins/promotion/link/LinkRootActionTest.java`: the source checks in order, a replay refused before and after restart, identical answers for unshared and missing items, removal of a controller effective at once and not undone by accepting it again, no session or cookie used, and pulls logged as FR-035 requires
- [X] T047 [P] [US2] Write `test/src/test/java/jenkins/promotion/folder/LinkSettingsTest.java`: permissions for sources, shares and accepted controllers; sharing refused if any contained item lacks Item/Configure; folder credentials only when the sharer manages them; and shares following a source rename but not a destination rename
- [X] T048 [P] [US2] Write `test/src/test/java/jenkins/promotion/link/PromoteFromTest.java` between two controllers: a user without a source account promotes, history is kept, a changed identity is refused until confirmed, link containers and upload bundles are not interchangeable, and a split pull that fails part-way stages nothing
- [X] T049 [P] [US2] Write `src/test/js/promotion-source-picker.test.js` for browsing folders, selecting items and showing classified failures

### Implementation for User Story 2

- [X] T050 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/TrustedControllers.java`, stored in `promotion/trusted-controllers.xml`, per data-model.md `TrustedController.fingerprint`, `TrustedController.name`, `TrustedController.url`, `TrustedController.acceptedBy` and `TrustedController.acceptedAt`; log acceptance and removal
- [X] T051 [P] [US2] Implement `core/src/main/java/jenkins/promotion/folder/SourceLink.java` per data-model.md `SourceLink.id`, `SourceLink.name`, `SourceLink.url`, `SourceLink.publicKey`, `SourceLink.fingerprint`, `SourceLink.confirmedBy` and `SourceLink.confirmedAt`
- [X] T052 [P] [US2] Implement `core/src/main/java/jenkins/promotion/folder/Share.java` per data-model.md `Share.id`, `Share.controllerFingerprint`, `Share.destination`, `Share.includeFolderCredentials`, `Share.createdBy` and `Share.createdAt`
- [X] T053 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/NonceStore.java`: append and force to disk before returning, reload at start-up, and prune after the period in contracts/link-protocol.md
- [X] T054 [US2] Add data-model.md `FolderPromotionSettings.sources` and `FolderPromotionSettings.shares` to `core/src/main/java/jenkins/promotion/folder/FolderPromotionSettings.java`, including effective sources inherited from ancestors, and implement `core/src/main/java/jenkins/promotion/folder/ShareIndex.java` with its `ItemListener` (depends on T050 to T052)
- [X] T055 [P] [US2] Complete `core/src/main/java/jenkins/promotion/link/CheckedConnection.java` per research R10 and the connection rules in contracts/link-protocol.md, and create `core/src/main/java/jenkins/promotion/link/LinkFailure.java` with that contract's failure classes and plain-language causes (depends on T003)
- [X] T056 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/SignedRequest.java` and `core/src/main/java/jenkins/promotion/link/SignedResponse.java` per contracts/link-protocol.md, with this feature's own SHA-256 fingerprint rather than `KeyUtils.fingerprint`
- [X] T057 [US2] Implement `core/src/main/java/jenkins/promotion/link/LinkCrypto.java` (ECDH P-256, HKDF-SHA256, AES-256-GCM) and add the `jenkins-link-response` container to `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java`, `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` and `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java`, so that each reader rejects the other's format
- [X] T058 [US2] Implement `core/src/main/java/jenkins/promotion/link/LinkRootAction.java`, an `UnprotectedRootAction` at `promotion-link` with `identity`, `list` and `pull`. Run the source checks in contract order, compare paths as text before any lookup, and export through the "share" scope of `core/src/main/java/jenkins/promotion/bundle/ItemExporter.java`, limited to the shared folders (depends on T053, T054, T056, T057)
- [X] T059 [US2] Implement `core/src/main/java/jenkins/promotion/link/LinkClient.java`: fetch identity, list and pull. Download to a size-limited temporary file, verify with the confirmed key before parsing, re-sign after each redirect, split long selections, and stage as one import or not at all (depends on T055 to T057)
- [X] T060 [US2] Add `pull` and `sourceItems` to `core/src/main/java/jenkins/promotion/ImportService.java` and `core/src/main/java/jenkins/promotion/ui/PromotionAction.java`, with the permission rule for `sourceItems` in contracts/http-api.md (depends on T059)
- [X] T061 [US2] Add `testSource`, `addSource`, `editSource`, `removeSource`, `share` and `unshare` to `core/src/main/java/jenkins/promotion/ui/PromotionAction.java`, each logged with its user. Require the confirmed fingerprint when an address is added or changed (depends on T054, T059)
- [X] T062 [P] [US2] Implement `core/src/main/java/jenkins/management/LinkedControllersLink.java` and its view `core/src/main/resources/jenkins/management/LinkedControllersLink/index.jelly`: this controller's fingerprint, accept, list and remove, and an explanation when `instance-identity` is missing (depends on T050)
- [X] T063 [US2] Create `core/src/main/resources/jenkins/promotion/ui/PromotionAction/settings.jelly` (sources and shares, with the plain-HTTP, later-items and who-can-use-it notices in contracts/ui.md) and `core/src/main/resources/jenkins/promotion/ui/PromotionAction/promoteFrom.jelly` (depends on T060, T061)
- [X] T064 [US2] Implement `src/main/js/pages/promotion/source-picker.js` and load it from `src/main/js/pages/promotion/index.js` (depends on T063)

**Checkpoint**: Quickstart scenarios 2 and 2a pass, and Story 1 tests still pass.

---

## Phase 5: User Story 3 - Second-person approval for protected folders (Priority: P2)

**Goal**: Imports into protected folders become requests that someone else must approve, and only reviewed content lands.

**Independent Test**: Protect a folder, raise a request from an uploaded bundle, and confirm that the requester cannot approve it, a second authorised user can, and changed content does not land.

### Tests for User Story 3

- [X] T065 [P] [US3] Write `test/src/test/java/jenkins/promotion/request/PromotionRequestTest.java`: every transition in data-model.md and refusal of all others, concurrent approve, refresh and cancel, expiry on access and unchanged by refresh, state after restart, folder rename and deletion, and payload deletion in final states
- [X] T066 [P] [US3] Write `test/src/test/java/jenkins/promotion/request/ApprovalTest.java`: self-approval refused for administrators and for IDs differing only by case; SYSTEM and anonymous refused; approver permissions on every affected protected folder; a protected subfolder converting the whole import; and a change to source, target, secret or protection after review landing nothing and reopening the request
- [X] T067 [P] [US3] Write `test/src/test/java/jenkins/promotion/request/RequestEndpointsTest.java` for the Requests section and `protect` in contracts/http-api.md, including raising a request with only Item/ExtendedRead, details hidden per item, and 409 with the new preview

### Implementation for User Story 3

- [X] T068 [US3] Implement `core/src/main/java/jenkins/promotion/request/PromotionRequest.java` with the states and transitions of data-model.md `PromotionRequest.state`, and `PromotionRequest.id`, `PromotionRequest.requester`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt`, `PromotionRequest.payload`, `PromotionRequest.previewVersion`, `PromotionRequest.approver`, `PromotionRequest.approvedAt`, `PromotionRequest.approvedVersion`, `PromotionRequest.notice`, `PromotionRequest.finishedAt` and `PromotionRequest.journalId` as defined there
- [X] T069 [US3] Implement `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java`: storage inside the destination folder or at the top level, a per-request lock for every transition, the destination taken from the folder that holds the request so that renames work, and visibility under FR-047 (depends on T068)
- [X] T070 [P] [US3] Implement `core/src/main/java/jenkins/promotion/request/PromotionRequestExpiry.java`, a periodic task that tidies up expired requests (depends on T069)
- [X] T071 [US3] Add requests to `core/src/main/java/jenkins/promotion/ImportService.java`: raise a request instead of refusing (FR-040, FR-041), approve(version) as the approver with the checks in the plan's approval rule, re-pull linked sources before taking the apply lock, reopen on any difference, refresh and cancel. Pass requester and approver to history (depends on T069; the re-pull and refresh parts depend on T059)
- [X] T072 [US3] Reconcile APPROVED and APPLYING requests with their journals after items load, in `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java`. Keep each request's journal outcome in `core/src/main/java/jenkins/promotion/apply/ImportJournal.java` and `core/src/main/java/jenkins/promotion/apply/JournalRecovery.java` until the request has reached a final state (depends on T071)
- [X] T073 [US3] Add the request endpoints and `protect` to `core/src/main/java/jenkins/promotion/ui/PromotionAction.java` and `core/src/main/java/jenkins/promotion/ui/PromotionRootAction.java`, logging protection changes with user and time, and return `approval-required` with status 201 where the contract says so (depends on T071)
- [X] T074 [US3] Create `core/src/main/resources/jenkins/promotion/ui/PromotionAction/requests.jelly` and `core/src/main/resources/jenkins/promotion/ui/PromotionAction/request.jelly`, add protection to `core/src/main/resources/jenkins/promotion/ui/PromotionAction/settings.jelly`, and show **Request promotion** in `core/src/main/resources/jenkins/promotion/ui/PromotionAction/preview.jelly`. If Story 2 is not built yet, create `settings.jelly` with protection only (depends on T073)
- [X] T075 [US3] Extend `src/main/js/pages/promotion/preview.js` and `src/test/js/promotion-preview.test.js`: approve submits the displayed version, and a 409 shows the new preview and notice without approving (depends on T074)

**Checkpoint**: Quickstart scenarios 3 and 3a pass.

---

## Phase 6: User Story 4 - Start a promotion from the source (Priority: P2)

**Goal**: **Promote to…** on the source opens the target's preview for that item.

**Independent Test**: Follow **Promote to…** between two host names, signed out on the target, and confirm that the preview opens after sign-in and nothing changes until it is applied.

### Tests for User Story 4

- [X] T076 [P] [US4] Write `test/src/test/java/jenkins/promotion/ui/HandoffTest.java`: the action appears only with Item/ExtendedRead on an item in a valid share; sign-in returns to the same hand-off with its parameters; a GET changes, stages and requests nothing; an unknown source, destination or item is explained without revealing hidden folders; and the POST needs a crumb
- [X] T077 [P] [US4] Write `src/test/js/promotion-handoff.test.js`: one crumb-protected POST, then the preview or an explanation

### Implementation for User Story 4

- [X] T078 [US4] Add **Promote to…** links to `core/src/main/java/jenkins/promotion/ui/PromotionAction.java` and create `core/src/main/resources/jenkins/promotion/ui/PromotionAction/promoteTo.jelly`: one link per destination, from `core/src/main/java/jenkins/promotion/folder/ShareIndex.java` and `TrustedController.url`, in the form given in research R12
- [X] T079 [US4] Add `handoff` to `core/src/main/java/jenkins/promotion/ui/PromotionRootAction.java` and create `core/src/main/resources/jenkins/promotion/ui/PromotionRootAction/handoff.jelly`: require sign-in, find the source by fingerprint among the destination's effective sources, and stage only through the existing `pull` POST
- [X] T080 [US4] Implement `src/main/js/pages/promotion/handoff.js` and load it from `src/main/js/pages/promotion/index.js` (depends on T079)

**Checkpoint**: Quickstart scenario 4 passes.

---

## Phase 7: User Story 5 - Automate imports from release tooling (Priority: P2)

**Goal**: Scripts export, inspect, import, promote and approve with an API token under the same rules as the UI.

**Independent Test**: Run a preview-and-apply import with an API token and compare results, permissions and history with the same import in the UI.

### Tests for User Story 5

- [X] T081 [P] [US5] Write `test/src/test/java/hudson/cli/PromotionBundleCommandsTest.java` for `export-bundle`, `import-bundle` and `inspect-bundle`: passphrase line followed by binary data, a tar of two bundles, malformed tars, no secret values shown, and each exit code in contracts/cli.md
- [X] T082 [P] [US5] Write `test/src/test/java/hudson/cli/PromotionRequestCommandsTest.java` for `promote-from` and the three request commands, including anonymous refusal and approval of an outdated version
- [X] T083 [P] [US5] Write `test/src/test/java/jenkins/promotion/ui/AutomationApiTest.java`: apply with an API token gives per-item results and the same history as the UI, a protected destination returns the request and applies nothing, a session without a crumb is refused, and an apply completes after the client disconnects

### Implementation for User Story 5

- [X] T084 [US5] Create `core/src/main/java/hudson/cli/PromotionCommandSupport.java`: folder argument (`/` for the top level), `-passphrase-stdin` reading one line without consuming later bytes, text and JSON output, exit codes and anonymous refusal
- [X] T085 [US5] Implement `core/src/main/java/hudson/cli/ExportBundleCommand.java` and `core/src/main/java/hudson/cli/ImportBundleCommand.java`, with short descriptions in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T084)
- [X] T086 [US5] Implement `core/src/main/java/hudson/cli/InspectBundleCommand.java` with `-compare`, applying the bundle size limits to the tar and staging nothing, with its description in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T084)
- [X] T087 [US5] Implement `core/src/main/java/hudson/cli/PromoteFromCommand.java`, with its description in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T060, T084)
- [X] T088 [US5] Implement `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java`, `core/src/main/java/hudson/cli/ShowPromotionRequestCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java`, with descriptions in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T071, T084)

**Checkpoint**: Quickstart scenarios 5 and 5a pass.

---

## Phase 8: User Story 6 - See who promoted what (Priority: P3)

**Goal**: Each promoted item shows who promoted and approved it; administrators see counts; plugins can observe imports.

**Independent Test**: Apply one direct import and one approved request, then view the history as users with different permissions.

### Tests for User Story 6

- [X] T089 [P] [US6] Write `test/src/test/java/jenkins/promotion/history/PromotionHistoryActionTest.java`: Item/Read and Item/ExtendedRead views in both the page and JSON, no names or counts of other items, masked secrets, no action without entries, and history following a renamed item
- [X] T090 [P] [US6] Write `test/src/test/java/jenkins/promotion/PromotionStatisticsTest.java` and `test/src/test/java/jenkins/promotion/PromotionListenerTest.java`: each counter, the median and its limit, persistence, administrator-only access, notification only after commit, and a throwing listener not affecting the import

### Implementation for User Story 6

- [X] T091 [US6] Implement `core/src/main/java/jenkins/promotion/history/PromotionHistoryAction.java` at `promotion-history` with its factory, JSON API and view `core/src/main/resources/jenkins/promotion/history/PromotionHistoryAction/index.jelly`, checking permissions per field as in data-model.md `PromotionHistoryEntry`
- [X] T092 [P] [US6] Create the public types `core/src/main/java/jenkins/promotion/PromotionListener.java` and `core/src/main/java/jenkins/promotion/CompletedImport.java` per contracts/extension-points.md, and call listeners after commit from `core/src/main/java/jenkins/promotion/apply/ImportApplier.java`
- [X] T093 [US6] Implement `core/src/main/java/jenkins/promotion/PromotionStatistics.java` with the counters and duration window in data-model.md `PromotionStatistics`. Record from `core/src/main/java/jenkins/promotion/bundle/ItemExporter.java`, `core/src/main/java/jenkins/promotion/ImportService.java`, `core/src/main/java/jenkins/promotion/link/LinkClient.java` and the `request` package, and show the figures on `core/src/main/resources/jenkins/management/LinkedControllersLink/index.jelly` and in its JSON (depends on T092)

**Checkpoint**: Quickstart scenario 6 passes. All stories work.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T094 [P] Write `test/src/test/java/jenkins/promotion/PermissionMatrixTest.java`: persona × route (UI, API, CLI, link) × action from the spec's permission summary, with `MockAuthorizationStrategy` and `matrix-auth` (SC-007)
- [X] T095 [P] Write `test/src/test/java/jenkins/promotion/SecretLeakTest.java`: send a distinctive secret and passphrase through export, upload, pull, request, failure and history, then search the home directory, logs, responses and bundle files for them
- [X] T096 [P] Write `docs/job-promotion.adoc`: promoting between controllers, sharing, protection, automation, recovering from a failed rollback, and migrating from the Job Import plugin (FR-055)
- [X] T097 [P] Write `docs/jbundle-format.adoc` from contracts/bundle-format.md (FR-009)
- [X] T098 Review help text and permission-based visibility (FR-054) of every view in `core/src/main/resources/jenkins/promotion/ui`, and fix gaps
- [X] T099 Do a security review of `core/src/main/java/jenkins/promotion/bundle`, `core/src/main/java/jenkins/promotion/link` and `core/src/main/java/jenkins/promotion/apply` against FR-020 to FR-038, and fix what it finds
- [X] T100 Check the preview and request pages in `core/src/main/resources/jenkins/promotion/ui` for keyboard use, screen reader names, contrast, state shown without colour, and the content security policy; fix what fails
- [X] T101 Run every automated command in `specs/001-job-bundle-promotion/quickstart.md` on JDK 21 and 25, including lint and Spotless, and fix failures
- [X] T102 Run all manual scenarios and the secret leak check in `specs/001-job-bundle-promotion/quickstart.md` on two controllers. Time a single-job promotion for SC-001

---

## Dependencies & Execution Order

### Story completion order

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┬─► US4
                              │        ├─► US5: promote-from (T087)
                              │        └─► US3: re-pull and refresh (part of T071)
                              ├─► US3 ───► US5: request commands (T088)
                              ├─► US5: bundle commands (T085, T086)
                              └─► US6
All wanted stories ─► Polish
```

- **Setup**: T002 must finish before T023. T003 blocks only Story 2.
- **Foundational**: blocks every story.
- **US1**: needs no other story.
- **US2**: needs US1's exporter, reader and `ImportService`.
- **US3**: needs US1. It can be built and tested with uploaded bundles; T071's re-pull and refresh wait for T059.
- **US4**: needs US2.
- **US5**: needs US1. T087 needs US2 and T088 needs US3.
- **US6**: needs US1. Approver details and request counters need US3, pull counts need US2, and the statistics display needs T062.
- **Polish**: T094, T095, T101 and T102 need all stories.

### Within a story

Tests first, then types, services, endpoints, views and scripts. Tasks that name the same file run in order. The files most often shared are `ImportService.java`, `PromotionAction.java`, `settings.jelly`, `index.js` and the CLI `Messages.properties`.

### Release constraint

Do not tell teams to promote into regulated folders until Story 3 has shipped.

## Parallel Opportunities

| Phase | Can run together |
|---|---|
| Setup | T002, T003 |
| Foundational | T004 to T009 and T012, then T010 and T011 |
| US1 | T013 to T021; then T022, T023, T028, T029, T031 and T033 to T035 |
| US2 | T044 to T049; then T050 to T053, T055 and T056 |
| US3 | T065 to T067; T070 alongside T071 |
| US4 | T076, T077 |
| US5 | T081 to T083 |
| US6 | T089, T090; then T091 and T092 |
| Polish | T094 to T097 |

After US1, one developer can take US2 while another takes US3.

### Examples

```text
US1: T022 BundleCrypto | T028 XmlDiff | T033 ImportJournal | T034 ApplyQueueBlocker
US2: T050 TrustedControllers | T053 NonceStore | T055 CheckedConnection | T056 SignedRequest
US3: T065 PromotionRequestTest | T066 ApprovalTest | T067 RequestEndpointsTest
US4: T076 HandoffTest | T077 promotion-handoff.test.js
US5: T081 bundle command tests | T082 request command tests | T083 AutomationApiTest
US6: T091 PromotionHistoryAction | T092 PromotionListener
```

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational.
2. Complete Story 1, then stop and run quickstart scenarios 1 to 1c, 7 and 8.
3. Ship it if useful: it already replaces copy scripts and re-typed secrets.

### Incremental delivery

1. **US2** adds the headline outcome, promotion over a link.
2. **US3** makes it suitable for protected folders.
3. **US4** and **US5** add the source-side start and scripting.
4. **US6** completes the history page and measurement; history records exist from Story 1.
5. **Polish** is required before release, not optional: it holds the permission matrix, leak test and security review.
