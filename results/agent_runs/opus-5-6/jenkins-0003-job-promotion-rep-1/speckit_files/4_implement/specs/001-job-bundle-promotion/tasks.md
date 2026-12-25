---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R19), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan makes automated tests a gate and lists the required cases under "Testing".

**Organization**: One phase per user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- `data-model.md: Entity.field` cites the canonical rule for that field. The rule is not repeated here

## Rules for every task

- New public API is only what [extension-points.md](./contracts/extension-points.md) lists, marked `@since TODO`. Every other class is `@Restricted(NoExternalUse.class)`.
- Web methods and CLI commands only translate input and output. Rules belong in the services.
- State-changing web methods use `@RequirePOST` and check permission in the method, as [http-api.md](./contracts/http-api.md) states.
- User text goes in the `Messages.properties` of the class's own package, or the `.properties` file beside the Jelly view. No inline scripts.
- A task that adds a web method or CLI command also passes `PromotionPermissionTest` once its story's permission task is done.
- Tests come first in each story. Add the minimal class signatures needed to compile them, so that they fail on behaviour and do not break the module's build.

---

## Phase 1: Setup

**Purpose**: Confirm external facts and prepare the build and test fixtures

- [X] T001 [P] Confirm every fact marked **[verify]** in `specs/001-job-bundle-promotion/research.md` against the plugin sources or jars (versions in `test/pom.xml` where present): the folder credentials property class name (R8), `CredentialsProvider` list method signatures (R9), which signed-out pages send `X-Instance-Identity` (R12), and the promoted-builds job URL (R16). Also confirm the matrix-auth and authorize-project property class names. Replace each marker with the confirmed fact, and correct the decision if the fact differs
- [X] T002 [P] Add webpack entry `pages/promotion` in `webpack.config.js`, with an empty `src/main/js/pages/promotion/index.js` and `src/main/scss/pages/_promotion.scss` registered in `src/main/scss/pages/_index.scss`
- [X] T003 [P] Create shared fixtures in `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`: nested Folder plugin folders, a freestyle job with a password parameter, a user for each persona (none, Read, ExtendedRead, Create only, Configure, administrator) through `MockAuthorizationStrategy`, crumb and API-token requests, and a two-controller `RealJenkinsExtension` set-up with separate host names, instance-identity, and `jenkins.promotion.OutboundAddressPolicy.allowLoopback=true`

---

## Phase 2: Foundational

**Purpose**: Pieces that every story uses

**⚠️ CRITICAL**: Finish this phase before starting any story

- [X] T004 [P] Create the `PromotionListener` extension point and its event types in `core/src/main/java/jenkins/promotion/PromotionListener.java`, with the callbacks and failure handling in [extension-points.md](./contracts/extension-points.md). Event types have no field that can hold a secret or configuration. The import event also carries created and updated counts and preview-to-apply duration, for T113
- [X] T005 [P] Create the extension point types `core/src/main/java/jenkins/promotion/PromotionConfigFilter.java`, `core/src/main/java/jenkins/promotion/CredentialAvailability.java` and `core/src/main/java/jenkins/promotion/AccessControlElement.java` with the signatures in [extension-points.md](./contracts/extension-points.md)
- [X] T006 [P] Create the global configuration `core/src/main/java/jenkins/promotion/PromotionConfiguration.java` with its form and help in `core/src/main/resources/jenkins/promotion/PromotionConfiguration/`, restricted to Overall/Administer, implementing the defaults and validation of data-model.md: `PromotionConfiguration.maxBundleSizeMb`, data-model.md: `PromotionConfiguration.stagingRetentionHours`, data-model.md: `PromotionConfiguration.requestExpiryDays` and data-model.md: `PromotionConfiguration.allowedSourceHosts`
- [X] T007 [P] Create `core/src/main/java/jenkins/promotion/PromotionAuditLog.java`: append-only, rotated JSON Lines in `$JENKINS_HOME/promotion/audit.log`, with records for exports with secrets and for pulls (FR-044, R18). Record types have no field for secrets, passphrases or signatures
- [X] T008 [P] Create `core/src/main/java/jenkins/promotion/link/ControllerIdentity.java`: this controller's RSA identity through `InstanceIdentityProvider.RSA`, the `SHA256:` fingerprint over the encoded public key, the `KeyUtils.fingerprint` value for display, and an "unavailable" state (R1, R12)
- [X] T009 Create `core/src/main/java/jenkins/promotion/ItemPromotionAction.java` with its `TransientActionFactory<AbstractItem>`: address `promotion`, always-registered alias `job-promotion` used for links when another action claims `promotion` (R16), visibility by permission (FR-047), and shared helpers for the common rules in [http-api.md](./contracts/http-api.md) (anonymous refusal, 404 or 403, JSON or page errors)
- [X] T010 Create `core/src/main/java/jenkins/promotion/PromotionRootAction.java` at `/promotion`, using the helpers from T009. It must be an `UnprotectedRootAction`, because signed callers have no Overall/Read. Every web method except the later `tree` and `pull` must therefore check permission itself
- [X] T011 Create `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java`: a table of address or command, persona and expected result, which finds the web methods of the promotion actions and their nested objects by reflection, and the promotion CLI commands, and fails on any that is not listed. Include crumb enforcement for each POST
- [X] T012 [P] Test defaults, validation and administrator-only access of the configuration in `test/src/test/java/jenkins/promotion/PromotionConfigurationTest.java`, and escaping, rotation and append-only behaviour of the log in `core/src/test/java/jenkins/promotion/PromotionAuditLogTest.java`

**Checkpoint**: The actions resolve, settings save, and the permission table runs

---

## Phase 3: User Story 1 - Export a job and import it with a preview (Priority: P1) 🎯 MVP

**Goal**: Move jobs between unlinked controllers in a bundle file, with secrets, a preview and an all-or-nothing apply

**Independent Test**: Export a job with a stored secret, import it over an older version in a folder on another controller, apply, and run a build that uses the secret. Quickstart rows 1 to 7

### Tests for User Story 1

- [X] T013 [P] [US1] Test bundle round trip, fixed test vectors for independent tools, a wrong passphrase, and tampering with each authenticated field (moved secret, changed configuration, swapped manifest) in `core/src/test/java/jenkins/promotion/bundle/BundleCryptoTest.java`, with vectors in `core/src/test/resources/jenkins/promotion/bundle/`
- [X] T014 [P] [US1] Test every refusal in the "Validation, before preview" list of [data-model.md](./data-model.md#bundle) in `core/src/test/java/jenkins/promotion/bundle/BundleReaderTest.java`, including zip bombs, path traversal, case-insensitive duplicates, DOCTYPE, raw Jenkins ciphertext, wrong KDF parameters and recipient mode in a file. The exception is a bundled `promotion.xml`, which is ignored (see T028)
- [X] T015 [P] [US1] Test secret detection and withheld-value matching in `core/src/test/java/jenkins/promotion/bundle/ConfigSecretsTest.java`: ordinary words that match the pattern, ciphertext that does not decrypt, reordered parameters, and uncertain matches left empty (R3, R5)
- [X] T016 [P] [US1] Test line diff, normalisation and the work limit in `core/src/test/java/jenkins/promotion/imports/ConfigDiffTest.java` (R17)
- [X] T017 [P] [US1] Test export by page and API for each persona in `test/src/test/java/jenkins/promotion/BundleExportTest.java`: secrets only with Item/Configure, withheld items named, no ciphertext in the file, short or query-string passphrase refused, folder credentials and promotion settings absent, and an audit record written
- [X] T018 [P] [US1] Test the preview in `test/src/test/java/jenkins/promotion/ImportPreviewTest.java`: nothing changes, each blocking reason, plugin, credential and label warnings, access-control call-outs, visibility for every row of the R15 table, staged content hidden from other users, and behaviour without the Credentials plugin (in `WithoutCredentialsPluginTest.java`, which needs its own controller)
- [X] T019 [P] [US1] Test apply in `test/src/test/java/jenkins/promotion/ImportApplyTest.java`: history, next build number and workspace preserved; a promoted secret works in a build; failure at each step restores live objects and disk; stale baseline applies nothing; overlapping applies; naming strategy, item type and script controls enforced; folder credentials kept; name conflict with a hidden item; a bundled `promotion.xml` ignored
- [X] T020 [P] [US1] Test a halt after each journal step followed by a restart in `test/src/test/java/jenkins/promotion/ImportCrashTest.java`, and that a failed recovery stops startup and names the journal path (R7)
- [X] T021 [P] [US1] Test `export-bundle` and `bundle-inspect` in `test/src/test/java/hudson/cli/ExportBundleCommandTest.java` and `test/src/test/java/hudson/cli/BundleInspectCommandTest.java`: arguments, stdin passphrase, exit codes, and no secret value in any output
- [X] T022 [P] [US1] Test on-demand diff loading, error display and keyboard use in `src/test/js/promotion.test.js`

### Bundle and export

- [X] T023 [P] [US1] Create `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java` with the JSON in [bundle-format.md](./contracts/bundle-format.md), implementing data-model.md: `Bundle.bundleId` and data-model.md: `Bundle.manifest`
- [X] T024 [P] [US1] Create `core/src/main/java/jenkins/promotion/bundle/SecretCipher.java`: passphrase mode, `check` value and authenticated data exactly as in [bundle-format.md](./contracts/bundle-format.md), implementing data-model.md: `Bundle.secrets` and the `passphrase` value of data-model.md: `Bundle.mode`. Refuse passphrases under 14 characters when encrypting
- [X] T025 [P] [US1] Create `core/src/main/java/jenkins/promotion/bundle/ConfigSecrets.java`: find secrets in a parsed configuration, replace them with secret or withheld placeholders, run `ExtendedReadRedaction` and fail closed on structural change, restore values, and match withheld values against a target configuration (R3, R5)
- [X] T026 [P] [US1] Create `core/src/main/java/jenkins/promotion/bundle/LocalElements.java`: remove, detect and splice back elements matched by `PromotionConfigFilter`, by unescaped name, `class` or `resolves-to`, and report XStream references into or past them. Register the core filter for the folder credentials property (R8)
- [X] T027 [US1] Create `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java`: stream items to a temporary file with one configuration in memory at a time, implementing data-model.md: `Bundle.configs`. Set data-model.md: `Bundle.mode` to `none` when there are no secrets (depends on T023, T024, T025)
- [X] T028 [US1] Create `core/src/main/java/jenkins/promotion/bundle/BundleReader.java`, the only way bundle bytes become objects: follow the reading order in [bundle-format.md](./contracts/bundle-format.md) and apply every validation in [data-model.md](./data-model.md#bundle), with the limit from data-model.md: `PromotionConfiguration.maxBundleSizeMb`. Exception for promotion settings: skip an `items/<path>/promotion.xml` entry unread, counting it towards the limits, instead of refusing the bundle, because FR-007 says to ignore it. Accept recipient mode only through a separate entry point for verified responses (depends on T023, T024, T025, T026)
- [X] T029 [US1] Create `core/src/main/java/jenkins/promotion/export/BundleExporter.java`: walk an item and its nested items as the user, checking Item/ExtendedRead and Item/Configure on each; children only from `ModifiableTopLevelItemGroup`; report withheld items by name and omissions only for items the user may know about; write the audit record and call `PromotionListener.onExported` (depends on T027, T026)
- [X] T030 [US1] Add `GET` and `POST export` and the export page to `core/src/main/java/jenkins/promotion/ItemPromotionAction.java` and `core/src/main/resources/jenkins/promotion/ItemPromotionAction/export.jelly`, with the headers and errors in [http-api.md](./contracts/http-api.md). The page names withheld and omitted items (depends on T029)
- [X] T031 [US1] Create `core/src/main/java/hudson/cli/ExportBundleCommand.java` per [cli.md](./contracts/cli.md), with its description in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T029)

### Preview

- [X] T032 [P] [US1] Create `core/src/main/java/jenkins/promotion/imports/ConfigDiff.java`: Myers line diff over normalised XML with a work limit (R17)
- [X] T033 [P] [US1] Create the core `CredentialAvailability` implementation in `core/src/main/java/jenkins/promotion/imports/CredentialsPluginBridge.java`, reflective through `uberClassLoader` and reporting every ID as missing without the plugin, and the core matchers in `core/src/main/java/jenkins/promotion/imports/CoreAccessControlElements.java` (R9, [extension-points.md](./contracts/extension-points.md))
- [X] T034 [P] [US1] Create `core/src/main/java/jenkins/promotion/imports/ImportPreview.java` with its `PreviewRow`, implementing data-model.md: `ImportPreview.previewId`, data-model.md: `ImportPreview.contentDigest`, data-model.md: `ImportPreview.rows`, data-model.md: `ImportPreview.warnings`, data-model.md: `ImportPreview.protectedFolders` (empty until T081), data-model.md: `PreviewRow.status`, data-model.md: `PreviewRow.blocking reasons` and data-model.md: `PreviewRow.baseline`
- [X] T035 [US1] Create `core/src/main/java/jenkins/promotion/imports/StagedImport.java` and `core/src/main/java/jenkins/promotion/imports/StagingStore.java`: storage, owner-only access, secrets under the local key and the R14 content digest, implementing data-model.md: `StagedImport.id`, data-model.md: `StagedImport.owner`, data-model.md: `StagedImport.createdAt`, data-model.md: `StagedImport.destination`, data-model.md: `StagedImport.origin`, data-model.md: `StagedImport.content`, data-model.md: `StagedImport.contentDigest` and data-model.md: `StagedImport.preview`. Add `core/src/main/java/jenkins/promotion/imports/PromotionCleanup.java`, an hourly `AsyncPeriodicWork` using data-model.md: `PromotionConfiguration.stagingRetentionHours`, and check expiry on use too (depends on T028, T034)
- [X] T036 [US1] Create `core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java`: compute rows, baselines, permission checks (FR-011), diffs, access-control and secret changes, and all warnings as the acting user, and give each computation a new preview ID. A preview check that throws adds a "could not run" warning (depends on T035, T032, T033, T026)
- [X] T037 [US1] Create `core/src/main/java/jenkins/promotion/imports/PreviewView.java`, the only form of a preview that leaves the server: filter per viewer by the R15 table and produce the JSON in [http-api.md](./contracts/http-api.md) (depends on T036)

### Apply

- [X] T038 [P] [US1] Create `core/src/main/java/jenkins/promotion/imports/ApplyJournal.java`: before-images forced to disk and an atomic rename as the commit point, implementing data-model.md: `ApplyJournal.state`, data-model.md: `ApplyJournal.actingUser`, data-model.md: `ApplyJournal.stagedId`, data-model.md: `ApplyJournal.requestId`, data-model.md: `ApplyJournal.updates`, data-model.md: `ApplyJournal.creations` and data-model.md: `ApplyJournal.historyFiles`
- [X] T039 [P] [US1] Create `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java` and `core/src/main/java/jenkins/promotion/history/PromotionHistory.java` for writing and reading `promotion-history/<timestamp>-<id>.xml`, storing the fields of [data-model.md](./data-model.md#promotionhistoryentry): importer, time, approver, source with its verified or unverified label, masked diff, manifest, and whether a secret changed. No edit or delete operation
- [X] T040 [US1] Create `core/src/main/java/jenkins/promotion/imports/JournalRecovery.java`: `@Initializer(after = SYSTEM_CONFIG_LOADED, before = SYSTEM_CONFIG_ADAPTED)` that restores uncommitted journals on disk, refuses paths outside the item directories, and stops startup with the journal path and instructions on failure (depends on T038)
- [X] T041 [P] [US1] Create `core/src/main/java/jenkins/promotion/imports/AffectedItemsDispatcher.java`: a `QueueTaskDispatcher.canRun` that holds builds of affected items until commit or completed rollback
- [X] T042 [US1] Create `core/src/main/java/jenkins/promotion/imports/ImportApplier.java` following "Apply sequence" in [plan.md](./plan.md#apply-sequence): controller-wide lock, re-evaluation, parents first, `createProjectFromXML` and `updateByXml` as the acting user, history inside the transaction, and rollback as `SYSTEM2` that also reloads earlier XML into live objects. Skip unchanged rows. Leave step 2's request branch to T083 (depends on T036, T038, T039, T041)
- [X] T043 [US1] Create `core/src/main/java/jenkins/promotion/imports/ImportService.java`: refuse anonymous users, check Item/Create on the destination, stage, preview, and apply a named `previewId`, returning the result kinds in [http-api.md](./contracts/http-api.md). Call `PromotionListener.onImported` after commit (depends on T042, T037)
- [X] T044 [US1] Create `core/src/main/java/jenkins/promotion/imports/ImportEndpoints.java`, shared by folder and root, with `import` (preview only), `staged/<id>`, `/diff`, `/apply` and `/discard`. Expose it from `core/src/main/java/jenkins/promotion/ItemPromotionAction.java` on folders only. Stream uploads to a temporary file and enforce the size limit while reading (depends on T043)
- [X] T045 [US1] Create the upload form, preview and result pages in `core/src/main/resources/jenkins/promotion/imports/ImportEndpoints/`: rows, warnings, access-control call-outs, withheld and unverified-source labels, final paths, and Apply and Discard forms (depends on T044)
- [X] T046 [US1] Implement on-demand side-by-side diffs with keyboard support in `src/main/js/pages/promotion/index.js` and styles in `src/main/scss/pages/_promotion.scss` (depends on T045)
- [X] T047 [US1] Create `core/src/main/java/hudson/cli/BundleInspectCommand.java` per [cli.md](./contracts/cli.md), including `--against` through `PreviewView`, storing nothing, with its description in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T037, T031)
- [X] T048 [US1] Add the export, import, staged and CLI rows of this story to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T030, T044, T047)

**Checkpoint**: Story 1 works alone and can be released. No setting to protect a folder is visible

---

## Phase 4: User Story 2 - Link a source controller to a folder (Priority: P1)

**Goal**: A folder owner adds a source, and the source's administrator accepts it for a chosen scope

**Independent Test**: Add a source, compare fingerprints, accept it for one folder, and confirm that only that folder can be browsed. Quickstart rows 8 and 14

### Tests for User Story 2

- [X] T049 [P] [US2] Test schemes, loopback, link-local, metadata, multicast, IPv4 embedded in IPv6, hosts with several addresses, the allowed-hosts list and the proxy case in `core/src/test/java/jenkins/promotion/link/OutboundAddressPolicyTest.java`
- [X] T050 [P] [US2] Test in `core/src/test/java/jenkins/promotion/link/IdentityProbeTest.java` that the probe connects to the checked address, re-checks each redirect, stops after 5, reads at most 64 KB, and reports status, final address without query and likely cause but no content
- [X] T051 [P] [US2] Test every rejection in [controller-protocol.md](./contracts/controller-protocol.md) in `core/src/test/java/jenkins/promotion/link/SignedProtocolTest.java`: altered, wrong source, wrong target or folder, clock, replay, oversize header, unknown link, forged response, wrong request digest and wrong body hash
- [X] T052 [P] [US2] Test on two controllers in `test/src/test/java/jenkins/promotion/ControllerLinkTest.java`: add, confirm, accept, scope, narrow, revoke, a second folder without acceptance, identity change, replay across a restart, scope entries following rename and deletion, and a re-created folder needing new acceptance

### Implementation for User Story 2

- [X] T053 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/OutboundAddressPolicy.java` per R13, applying data-model.md: `PromotionConfiguration.allowedSourceHosts`, with the `allowLoopback` system property for tests
- [X] T054 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/FolderPromotionSettings.java` and `core/src/main/java/jenkins/promotion/link/SourceLink.java`, stored in the folder's `promotion.xml` (R2), implementing data-model.md: `FolderPromotionSettings.sources`, data-model.md: `SourceLink.linkId`, data-model.md: `SourceLink.name`, data-model.md: `SourceLink.rootUrl`, data-model.md: `SourceLink.publicKey`, data-model.md: `SourceLink.confirmedBy`, data-model.md: `SourceLink.confirmedAt` and data-model.md: `SourceLink.identityMismatch`
- [X] T055 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/TrustedControllers.java`: accepted links, path-segment scope matching, and an `ItemListener` that keeps scope through renames and drops deleted items, implementing data-model.md: `TrustedController.linkId`, data-model.md: `TrustedController.targetFolder`, data-model.md: `TrustedController.name`, data-model.md: `TrustedController.rootUrl`, data-model.md: `TrustedController.publicKey`, data-model.md: `TrustedController.scope`, data-model.md: `TrustedController.wholeController`, data-model.md: `TrustedController.acceptedBy` and data-model.md: `TrustedController.acceptedAt`
- [X] T056 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/NonceStore.java`: record a nonce on disk before the request is served, with the lifetime in [data-model.md](./data-model.md#storage-layout). Purge from `core/src/main/java/jenkins/promotion/imports/PromotionCleanup.java`
- [X] T057 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/SignedProtocol.java`, the only class that parses protocol headers: sign and verify requests and responses over raw bytes per [controller-protocol.md](./contracts/controller-protocol.md), using `ControllerIdentity`
- [X] T058 [US2] Create `core/src/main/java/jenkins/promotion/link/IdentityProbe.java`: a direct client that connects to the checked address, verifies TLS against the original host name, and reads the identity header or the PEM fallback (R12, R13) (depends on T053)
- [X] T059 [US2] Create `core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java` with `sources/check`, `save`, `<linkId>/test` and `<linkId>/delete` per [http-api.md](./contracts/http-api.md), and expose it from `core/src/main/java/jenkins/promotion/ItemPromotionAction.java` on folders only. `save` fetches the identity again and requires the same fingerprint. It takes an optional `linkId` to edit a source, and is also how a changed identity is confirmed (depends on T054, T058)
- [X] T060 [US2] Create the sources page in `core/src/main/resources/jenkins/promotion/link/SourceSettingsEndpoints/`: list, add, edit, test and remove, fingerprint confirmation with both fingerprint forms, failure diagnosis, and the copyable link request text. Hide it when no identity is available (depends on T059)
- [X] T061 [US2] Create `core/src/main/java/jenkins/promotion/link/PromotionLinksManagement.java`, a `ManagementLink` at `promotion-links`, with pages in `core/src/main/resources/jenkins/promotion/link/PromotionLinksManagement/`: paste a link request, fetch the target's identity and refuse a different fingerprint, choose scope with nothing preselected and whole controller as an explicit choice, narrow, revoke, and show the audit log (depends on T055, T058)
- [X] T062 [US2] Create `core/src/main/java/jenkins/promotion/link/SourceEndpoint.java` with the source checks in contract order, the uniform 403, the dummy-key check and the signed `tree` response, and expose `tree` from `core/src/main/java/jenkins/promotion/PromotionRootAction.java` (depends on T055, T057, T056)
- [X] T063 [US2] Create `core/src/main/java/jenkins/promotion/link/SourceClient.java`: `ProxyConfiguration.newHttpClientBuilder()` without redirects, the address policy, response verification before parsing, the target messages in [controller-protocol.md](./contracts/controller-protocol.md), and the identity-mismatch block (depends on T053, T054, T057, T058)
- [X] T064 [US2] Add `browse` to `core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java`, requiring a signed-in user with Item/Create on the folder, and returning one level of the source's tree (depends on T059, T063)
- [X] T065 [US2] Add the sources, browse, `tree` and management-page rows to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T061, T062, T064)

**Checkpoint**: A link can be created, scoped, browsed and revoked. Ask the Jenkins security team for an early review now, as the plan recommends

---

## Phase 5: User Story 3 - Promote from a linked controller (Priority: P1)

**Goal**: Pick items on the source from the target folder, preview and apply

**Independent Test**: With an active link, promote one changed job and confirm the preview, the result and the preserved history. Quickstart row 9

### Tests for User Story 3

- [X] T066 [P] [US3] Test on two controllers in `test/src/test/java/jenkins/promotion/PullPromotionTest.java`: job and folder pull with secrets and no source account or passphrase, one item outside scope refuses the whole pull, revoked link, forged and truncated responses, redirect refused, stale target, final path of a nested item, verified origin, and audit records with the reported user
- [X] T067 [P] [US3] Test recipient mode in `core/src/test/java/jenkins/promotion/bundle/RecipientModeTest.java`: round trip, wrong recipient, and refusal through the uploaded-file entry point
- [X] T068 [P] [US3] Test tree expansion, selection and keyboard use in `src/test/js/promotion-tree.test.js`

### Implementation for User Story 3

- [X] T069 [US3] Add recipient mode to `core/src/main/java/jenkins/promotion/bundle/SecretCipher.java`, `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java` and the verified-response entry point of `core/src/main/java/jenkins/promotion/bundle/BundleReader.java`, implementing the `recipient` value of data-model.md: `Bundle.mode` (R4)
- [X] T070 [US3] Add operation `pull` to `core/src/main/java/jenkins/promotion/link/SourceEndpoint.java` and expose it from `core/src/main/java/jenkins/promotion/PromotionRootAction.java`: use `BundleExporter` as `SYSTEM2` limited to the scope, write to a temporary file, sign its hash, write the audit record and call `PromotionListener.onPulled` (depends on T069)
- [X] T071 [US3] Add `pull` to `core/src/main/java/jenkins/promotion/link/SourceClient.java`: limit the body to the maximum size, and verify signature, digest, source and hash before `BundleReader` sees it (depends on T069)
- [X] T072 [US3] Add linked-source staging to `core/src/main/java/jenkins/promotion/imports/ImportService.java`, recording the link and items in data-model.md: `StagedImport.origin` as verified (depends on T071)
- [X] T073 [US3] Add `POST pull` to `core/src/main/java/jenkins/promotion/imports/ImportEndpoints.java`, with the 502 error codes in [http-api.md](./contracts/http-api.md) (depends on T072)
- [X] T074 [US3] Add the **Promote from…** menu to `core/src/main/java/jenkins/promotion/ItemPromotionAction.java`, the picker page in `core/src/main/resources/jenkins/promotion/ItemPromotionAction/promoteFrom.jelly`, and the tree in `src/main/js/pages/promotion/tree.js`, imported by `src/main/js/pages/promotion/index.js`, with styles in `src/main/scss/pages/_promotion.scss` (depends on T073)
- [X] T075 [US3] Add the target `pull` and signed `pull` rows to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T070, T074)

**Checkpoint**: All P1 stories work and can be released without the later ones

---

## Phase 6: User Story 4 - Second-person approval for protected folders (Priority: P2)

**Goal**: Imports into protected folders become requests that another authorised person approves

**Independent Test**: Protect a folder, promote into it as one user and approve as another. Repeat with the source changed between review and approval. Quickstart rows 12 and 13

### Tests for User Story 4

- [X] T076 [P] [US4] Test protection in `test/src/test/java/jenkins/promotion/ProtectedFolderTest.java`: imports started on the folder, an ancestor and a descendant all become requests, with no exempt role; changes are recorded; a change cannot enter a running apply; and an imported folder cannot alter protection or sources
- [X] T077 [P] [US4] Test requests in `test/src/test/java/jenkins/promotion/PromotionRequestTest.java`: each transition in [data-model.md](./data-model.md#promotionrequest), self-approval by page, API and CLI with user IDs differing only in case, lost permissions, old `previewId`, refresh, expiry on use, 404 for others, restart in `APPROVED` and `APPLYING`, renamed and deleted folders, and protection removed while open
- [X] T078 [P] [US4] Test re-pull on two controllers in `test/src/test/java/jenkins/promotion/LinkedApprovalTest.java`: unchanged content applies and records both people; a configuration change, a secret-only change and a deleted source item return the request to open; an unreachable source and a revoked link keep it open with a reason
- [X] T079 [P] [US4] Test the two request commands in `test/src/test/java/hudson/cli/ListPromotionRequestsCommandTest.java` and `test/src/test/java/hudson/cli/ApprovePromotionRequestCommandTest.java`

### Implementation for User Story 4

- [X] T080 [US4] Add protection to `core/src/main/java/jenkins/promotion/link/FolderPromotionSettings.java`, taking the apply lock for a change, implementing data-model.md: `FolderPromotionSettings.protectedFolder` and data-model.md: `FolderPromotionSettings.protectionChanges`
- [X] T081 [US4] Fill data-model.md: `ImportPreview.protectedFolders` in `core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java` from item objects and all their ancestors, including the destination's (depends on T080)
- [X] T082 [P] [US4] Create `core/src/main/java/jenkins/promotion/request/PromotionRequest.java` and `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java`: per-request lock, visibility check, content deletion on closure, and an `ItemListener` for renames and deletion, implementing data-model.md: `PromotionRequest.id`, data-model.md: `PromotionRequest.requester`, data-model.md: `PromotionRequest.createdAt`, data-model.md: `PromotionRequest.expiresAt`, data-model.md: `PromotionRequest.destination`, data-model.md: `PromotionRequest.origin`, data-model.md: `PromotionRequest.items`, data-model.md: `PromotionRequest.content`, data-model.md: `PromotionRequest.contentDigest`, data-model.md: `PromotionRequest.preview`, data-model.md: `PromotionRequest.state`, data-model.md: `PromotionRequest.stateReason`, data-model.md: `PromotionRequest.approver` and data-model.md: `PromotionRequest.approvedAt`
- [X] T083 [US4] Add the request branch to `core/src/main/java/jenkins/promotion/imports/ImportApplier.java` and `core/src/main/java/jenkins/promotion/imports/ImportService.java`: under the apply lock, an import that affects a protected folder and is not an approved request moves its staged content into a request instead. `NOT_PERMITTED` rows do not prevent this; other blocking reasons do. Call `PromotionListener.onRequestOpened` (depends on T081, T082)
- [X] T084 [US4] Create `core/src/main/java/jenkins/promotion/request/ApprovalService.java`: approval following "Approval sequence" in [plan.md](./plan.md#approval-sequence), eligibility checked again under the apply lock, refresh by the requester, approver passed to the history entry, and `PromotionListener.onRequestApproved` (depends on T083)
- [X] T085 [US4] Add request restart recovery to `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java`, using the outcome of the journal named by data-model.md: `ApplyJournal.requestId`, and expiry to `core/src/main/java/jenkins/promotion/imports/PromotionCleanup.java`, using data-model.md: `PromotionConfiguration.requestExpiryDays` and calling `PromotionListener.onRequestExpired`. A journal's outcome must stay readable until its request is updated (depends on T084)
- [X] T086 [US4] Create `core/src/main/java/jenkins/promotion/request/RequestEndpoints.java` with the request list, detail, `approve` and `refresh`, exposed from `core/src/main/java/jenkins/promotion/ItemPromotionAction.java` and, for administrators, `core/src/main/java/jenkins/promotion/PromotionRootAction.java`. Add `POST protection` to `core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java` (depends on T084)
- [X] T087 [US4] Create the request pages in `core/src/main/resources/jenkins/promotion/request/RequestEndpoints/`, reusing the preview view and showing state, reason and people. Add the protection control and its change record to `core/src/main/resources/jenkins/promotion/link/SourceSettingsEndpoints/`, visible only from this story on (depends on T086)
- [X] T088 [US4] Create `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java` per [cli.md](./contracts/cli.md), with descriptions in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T084)
- [X] T089 [US4] Add the protection, request and request-CLI rows to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T087, T088)

**Checkpoint**: No route applies an import to a protected folder without a second person

---

## Phase 7: User Story 5 - Promote to another controller from the source side (Priority: P2)

**Goal**: Start on the source and land on the target's preview page

**Independent Test**: Hand off a job and confirm that the target shows a preview and changes nothing until confirmed there. Quickstart rows 10 and 11

### Tests for User Story 5

- [X] T090 [P] [US5] Test on two controllers in `test/src/test/java/jenkins/promotion/HandoffTest.java`: signed-in handoff, sign-in on the way, nothing stored for an anonymous visitor, single use, expiry, ticket used by another link, scope narrowed after handoff, secrets withheld by the exporter's permissions, and a protected destination
- [X] T091 [P] [US5] Test in `test/src/test/java/jenkins/promotion/CrossSiteImportTest.java` that a cross-site POST to `promotion/import` with `apply=true` gets 403 and stages, changes and requests nothing, and that `GET receive` with `apply=true` only previews

### Implementation for User Story 5

- [X] T092 [P] [US5] Create `core/src/main/java/jenkins/promotion/link/HandoffStore.java`: a random one-time ticket stored only as a hash, bound to a link and its items, with the lifetime in [data-model.md](./data-model.md#storage-layout). Purge from `core/src/main/java/jenkins/promotion/imports/PromotionCleanup.java`
- [X] T093 [US5] Add operation `handoff` to `core/src/main/java/jenkins/promotion/link/SourceEndpoint.java`: check the ticket and that its items are still in scope, then serve and delete the stored bundle (depends on T092)
- [X] T094 [US5] Add `POST handoff` to `core/src/main/java/jenkins/promotion/ItemPromotionAction.java`: export with the user's own permissions in recipient mode, store it, and redirect with `ClientHttpRedirect` to the target's `receive` address (R10). Offer **Promote to…** in `core/src/main/resources/jenkins/promotion/ItemPromotionAction/promoteTo.jelly` only for links whose scope includes the item (depends on T092)
- [X] T095 [US5] Add handoff fetching to `core/src/main/java/jenkins/promotion/link/SourceClient.java` and `core/src/main/java/jenkins/promotion/imports/ImportService.java`, and `GET receive` to `core/src/main/java/jenkins/promotion/imports/ImportEndpoints.java`: require sign-in before contacting the source, stage as `HANDOFF` in data-model.md: `StagedImport.origin`, show the preview, ignore any apply option, and tell the user to repeat an expired or used handoff (depends on T093)
- [X] T096 [US5] Add the `handoff` and `receive` rows to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T094, T095)

**Checkpoint**: Handoff works, and no other site can cause a change

---

## Phase 8: User Story 6 - Move or back up a whole folder (Priority: P3)

**Goal**: Export and import a large nested folder, including at the root

**Independent Test**: Export a nested folder of at least 312 jobs, import it at the root of an empty controller and compare the item trees

### Tests for User Story 6

- [X] T097 [P] [US6] Test 312 nested jobs in `test/src/test/java/jenkins/promotion/LargeFolderTest.java`: trees match, another page responds during export and import, other target items stay untouched, and a bundle near the size limit works with a restricted heap
- [X] T098 [P] [US6] Test in `test/src/test/java/jenkins/promotion/FolderExportImportTest.java`: root import by an administrator and refusal for others, omitted items reported only when the exporter may know of them, computed children left out, missing parent blocked, and an existing folder's own configuration needing Item/Configure

### Implementation for User Story 6

- [X] T099 [US6] Support the root as destination in `core/src/main/java/jenkins/promotion/imports/ImportService.java` and `core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java`, and expose `ImportEndpoints` from `core/src/main/java/jenkins/promotion/PromotionRootAction.java` with Overall/Administer checked on every method. Do not offer sources or protection there
- [X] T100 [US6] Add a root import entry point for administrators in `core/src/main/resources/jenkins/promotion/PromotionRootAction/page.jelly`, linked from `core/src/main/resources/jenkins/promotion/link/PromotionLinksManagement/` (depends on T099)
- [X] T101 [US6] Make large previews usable in `core/src/main/resources/jenkins/promotion/imports/ImportEndpoints/` and `src/main/js/pages/promotion/index.js`: status counts, a filter by status, and blocked rows first (depends on T099)
- [X] T102 [US6] Run `LargeFolderTest` and fix what it shows in `core/src/main/java/jenkins/promotion/export/BundleExporter.java`, `core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java` and `core/src/main/java/jenkins/promotion/imports/ImportApplier.java`: one configuration in memory at a time, stored diffs read on demand, and no Jenkins-wide lock held during export or preview (depends on T097, T099)
- [X] T103 [US6] Add the root import rows to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T100)

**Checkpoint**: A 312-job folder moves in one operation

---

## Phase 9: User Story 7 - Import from release tooling (Priority: P3)

**Goal**: Preview and apply in one call by API or CLI, under the same rules

**Independent Test**: Import and apply using an API token, then repeat against a protected folder

### Tests for User Story 7

- [X] T104 [P] [US7] Test one-call import and pull with an API token in `test/src/test/java/jenkins/promotion/ScriptedImportTest.java`: each status and `result` in [http-api.md](./contracts/http-api.md), attribution, a blocked preview applying nothing, and 202 for a protected folder
- [X] T105 [P] [US7] Test `import-bundle` in `test/src/test/java/hudson/cli/ImportBundleCommandTest.java`: stdin parsing with and without a passphrase line, `--apply`, `--json`, root destination, protected folder, anonymous refusal and every exit code

### Implementation for User Story 7

- [X] T106 [US7] Add preview-and-apply in one call to `core/src/main/java/jenkins/promotion/imports/ImportService.java`, applying exactly the preview it computed, and the `apply` parameter to `import` and `pull` in `core/src/main/java/jenkins/promotion/imports/ImportEndpoints.java`
- [X] T107 [US7] Create `core/src/main/java/hudson/cli/ImportBundleCommand.java` per [cli.md](./contracts/cli.md), with its description in `core/src/main/resources/hudson/cli/Messages.properties` (depends on T106)
- [X] T108 [US7] Add the `apply=true` and `import-bundle` rows to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T107)

**Checkpoint**: Release tools can promote, with no rule relaxed

---

## Phase 10: User Story 8 - See how an item got here (Priority: P3)

**Goal**: A Promotion history page on each promoted item

**Independent Test**: Import and update a job, then view the page as users with different permissions

### Tests for User Story 8

- [X] T109 [P] [US8] Test in `test/src/test/java/jenkins/promotion/PromotionHistoryTest.java`: fields shown for each permission in [data-model.md](./data-model.md#promotionhistoryentry), manifest without items the viewer cannot see, secret changes only with Item/Configure, unverified label, both people after approval, and entries kept after a restart and rename

### Implementation for User Story 8

- [X] T110 [US8] Create the per-viewer form of an entry in `core/src/main/java/jenkins/promotion/history/HistoryView.java`, enforcing the visibility table in [data-model.md](./data-model.md#promotionhistoryentry). Pages and JSON must use only this form
- [X] T111 [US8] Add `history` to `core/src/main/java/jenkins/promotion/ItemPromotionAction.java` with its page in `core/src/main/resources/jenkins/promotion/ItemPromotionAction/history.jelly`, showing the link only when entries exist and loading diffs on demand (depends on T110)
- [X] T112 [US8] Add the history rows, including an anonymous user with Item/Read, to `test/src/test/java/jenkins/promotion/PromotionPermissionTest.java` (depends on T111)

**Checkpoint**: All stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T113 [P] Create `core/src/main/java/jenkins/promotion/PromotionStatistics.java`, a persisted `PromotionListener` with every counter in FR-046 and the median preview-to-apply time, and test it in `test/src/test/java/jenkins/promotion/PromotionStatisticsTest.java`
- [X] T114 Show the counters in `core/src/main/resources/jenkins/promotion/link/PromotionLinksManagement/`, and create the time-limited `core/src/main/java/jenkins/telemetry/impl/JobPromotion.java` with `core/src/main/resources/jenkins/telemetry/impl/JobPromotion/description.jelly`, sending counts only (depends on T113)
- [X] T115 [P] Test in `test/src/test/java/jenkins/promotion/PromotionListenerTest.java` that every callback fires, that an exception never undoes an import, and that a third-party `PromotionConfigFilter` works on export, import and update and refuses the operation when it throws
- [X] T116 [P] Test in `test/src/test/java/jenkins/promotion/PromotionAliasTest.java`, with a stand-in action that claims `promotion`, that links use `job-promotion` and work (R16)
- [X] T117 [P] Write `docs/promotion/promoting-jobs-between-controllers.adoc`, covering permissions, links, protection, the limits in R9, and recovery from a stopped startup
- [X] T118 [P] Write `docs/promotion/bundle-format-reference.adoc` from [bundle-format.md](./contracts/bundle-format.md), with the test vectors from T013 and a worked decryption example
- [X] T119 [P] Write `docs/promotion/migrating-from-job-import-plugin.adoc`
- [X] T120 Review `core/src/main/java/jenkins/promotion/` against "Security rules to hold during implementation" in [plan.md](./plan.md#security-rules-to-hold-during-implementation), fix gaps, and check that `PromotionPermissionTest` covers every address in [http-api.md](./contracts/http-api.md) and every command in [cli.md](./contracts/cli.md)
- [X] T121 Run the "Automated checks" in `specs/001-job-bundle-promotion/quickstart.md` plus Checkstyle and SpotBugs on `core` and `test`, and fix all failures (depends on all tasks above)
- [X] T122 Run the 14 manual scenarios in `specs/001-job-bundle-promotion/quickstart.md` on two controllers and fix any difference from the expected result (depends on T121)

---

## Dependencies & Execution Order

### Story completion order

```text
Setup ─► Foundational ─┬─► US1 (bundle, preview, apply) ─┬─► US3 (pull) ─┬─► US4 (approval) ─► US7 (automation)
                       │                                 │       ▲       └─► US5 (handoff)
                       │                                 │       │
                       │                                 ├───────┼─► US6 (whole folder)
                       │                                 └───────┼─► US8 (history page)
                       └─► US2 (links) ──────────────────────────┘
                                                      all stories ─► Polish
```

| Story | Needs | Reason |
|---|---|---|
| US1 | Foundational | |
| US2 | Foundational | Browsing needs no bundle. T056 also edits the clean-up class from T035; if US2 goes first, create that class in T056 |
| US3 | US1, US2 | Bundle and apply; link and signed protocol |
| US4 | US1, US3 | Approval re-pulls from the source |
| US5 | US3 | Recipient mode and signed `pull`. Its protected-destination test case also needs US4 |
| US6 | US1 | The root page is linked from the US2 management page |
| US7 | US1, US3, US4 | One-call pull, and the 202 result for protected folders |
| US8 | US1 | Records exist from US1. The approver test case needs US4 |

### Within a story

Tests, then models, services, web or CLI, pages, and last the permission rows. T048, T065, T075, T089, T096, T103, T108 and T112 edit one file, so do not run them together. The same applies to tasks that edit `ItemPromotionAction.java`, `ImportService.java`, `ImportEndpoints.java`, `PromotionCleanup.java` or the shared CLI `Messages.properties`.

## Parallel Examples

| Phase | Can run together |
|---|---|
| Setup | T001, T002, T003 |
| Foundational | T004, T005, T006, T007, T008 |
| US1 | Tests T013 to T022; then T023, T024, T025, T026, T032, T033, T034, T038, T039, T041 |
| US2 | Tests T049 to T052; then T053, T054, T055, T056, T057 |
| US3 | Tests T066, T067, T068; after T069, T070 alongside T071 |
| US4 | Tests T076 to T079; then T080 alongside T082; after T084, T088 alongside T086 |
| US5 | Tests T090, T091; after T092, T093 alongside T094 |
| US6 | Tests T097, T098; after T099, T100 alongside T101 |
| US7 | Tests T104, T105 |
| US8 | None within the story; the whole story can run beside US3 to US6 |
| Polish | T113, T115, T116, T117, T118, T119 |

US1 and US2 can be built by two people at once after Phase 2.

## Implementation Strategy

1. **MVP**: Phases 1 to 3. Stop and run quickstart rows 1 to 7. This already replaces manual copying of `config.xml`.
2. **Headline outcome**: add US2 and US3. This completes the P1 stories. Request the security review after US2.
3. **Production controls**: add US4, then US5.
4. **Remaining stories**: US6, US7 and US8 in any order that respects the table above.
5. **Polish**, before the code freeze on 2 March 2027.

There is no feature flag, so merge a story only when its pages, permission rows and tests are complete.

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

- **Editing a source**: FR-023 requires it, but [http-api.md](./contracts/http-api.md) lists no parameter for it. T059 adds an optional `linkId` to `sources/save`.
- **Promotion settings in a bundle are ignored, not refused**: FR-007 and User Story 4, scenario 8 say to ignore them, while data-model.md and bundle-format.md refuse them. The specification takes precedence, so T028 skips `promotion.xml` entries. Those two documents should be aligned.
- **Root action is unprotected**: signed callers have no Jenkins session, so Jenkins' Overall/Read check would refuse them before the signature is read. T010 therefore uses `UnprotectedRootAction`, and other methods check permission themselves.
- **`import-bundle` is in US7**, with the other one-call imports. Until then, imports go through the page or the API in two steps.
- **Classes not named in the plan**: `LocalElements`, `CredentialsPluginBridge`, `CoreAccessControlElements`, `PromotionCleanup`, `ImportEndpoints`, `SourceSettingsEndpoints`, `RequestEndpoints` and `HistoryView`. They give parts of the planned design their own files and add no new scope.
