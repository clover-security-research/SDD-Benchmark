---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md names the unit and integration test classes for this feature and requires security tests to be written with the stage that introduces each surface, so every story phase has test tasks.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root and follow the structure in plan.md:

- Java: `core/src/main/java/jenkins/promotion/` (sub-packages `bundle`, `imports`, `link`, `request`, `history`, `cli`)
- Views and text: `core/src/main/resources/jenkins/promotion/`
- Unit tests: `core/src/test/java/jenkins/promotion/`
- Integration tests: `test/src/test/java/jenkins/promotion/`
- Front end: `src/main/js/pages/promotion/`
- User documentation: `docs/promotion/`

Conventions that apply to every task (plan.md, Constitution Check gates): new public API is marked `@since TODO`; everything else is `@Restricted(NoExternalUse.class)`; user-visible text goes in `Messages.properties` or the view's `.properties` file; no new third-party dependency; no `CrumbExclusion`; every state-changing endpoint is `@POST`.

Field rules are not repeated in tasks. A citation of the form `data-model.md` `Entity.field` means: implement that field with the rules given for it in [data-model.md](./data-model.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, front-end entry and shared test support

- [X] T001 Create the package skeleton: `package-info.java` in `core/src/main/java/jenkins/promotion/` and in its `bundle/`, `imports/`, `link/`, `request/`, `history/` and `cli/` sub-packages, and an empty `core/src/main/resources/jenkins/promotion/Messages.properties`
- [X] T002 [P] Add the webpack entry `pages/promotion` in `webpack.config.js` pointing at new stub files `src/main/js/pages/promotion/index.js` and `src/main/js/pages/promotion/index.scss`
- [X] T003 [P] Create shared integration-test support in `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`: create folders (`cloudbees-folder`) and jobs with a stored secret, set up users with `MockAuthorizationStrategy`, generate N jobs in nested folders, build a `.jbundle` byte array by hand for malformed-bundle cases, and post multipart forms with a crumb

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, identity, extension points and the action skeleton every story attaches to (plan.md delivery stage 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement the `GlobalConfiguration` in `core/src/main/java/jenkins/promotion/PromotionConfiguration.java` with `core/src/main/resources/jenkins/promotion/PromotionConfiguration/config.jelly` and `help-*.html` for each field, holding `data-model.md` `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.maxUnpackedSizeMb`, `PromotionConfiguration.maxItems`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays` and `PromotionConfiguration.permittedSourceAddresses[]`, plus a method that tests a URI against the permitted-address patterns (FR-027, FR-053)
- [X] T005 [P] Create the target-side link record in `core/src/main/java/jenkins/promotion/link/SourceLink.java` with `data-model.md` `SourceLink.name`, `SourceLink.url`, `SourceLink.publicKey`, `SourceLink.fingerprint`, `SourceLink.addedBy`, `SourceLink.addedAt`, `SourceLink.lastStatus` and `SourceLink.lastStatusAt`, validating name and URL in its constructor
- [X] T006 Implement the side-car settings in `core/src/main/java/jenkins/promotion/FolderPromotionSettings.java` per research.md R2 and the storage layout in data-model.md: `data-model.md` `FolderPromotionSettings.protectedFolder` and `FolderPromotionSettings.sources[]`, load/save through `XmlFile` with `SaveableListener.fireOnChange`, lookup for any `ModifiableTopLevelItemGroup` item or the `Jenkins` root, the permission needed to change them (Item/Configure, Overall/Administer for the root), and a helper returning the nearest protected folder at or above a given destination path (depends on T005)
- [X] T007 [P] Implement `core/src/main/java/jenkins/promotion/link/ControllerIdentity.java` per research.md R12: read the key from `InstanceIdentityProvider.RSA`, compute the SHA-256 fingerprint over the DER-encoded public key, format and parse the `sha256:<64 hex>` and grouped display forms, and report "no identity available" when the provider is absent
- [X] T008 [P] Define the extension point `core/src/main/java/jenkins/promotion/PromotionListener.java` with the methods and event types in contracts/extension-points.md (`ExportEvent`, `PullEvent`, `ImportEvent`, `PromotionRequestEvent`), no-op defaults, and a static `fire` helper that logs and swallows listener exceptions
- [X] T009 [P] Define the extension point `core/src/main/java/jenkins/promotion/BundleConfigFilter.java` per contracts/extension-points.md and research.md R6, including the core-registered implementation that names the folder-stored credentials property element, and a static helper that returns the combined element names for an item type
- [X] T010 [P] Define the extension point `core/src/main/java/jenkins/promotion/CredentialReferenceInspector.java` per contracts/extension-points.md and research.md R10, with the core implementation that finds `credentialsId`-style elements and the reflective adapter that is active only when the Credentials plugin is installed and always checks with the given user's `Authentication` and destination
- [X] T011 Create the action skeleton: `core/src/main/java/jenkins/promotion/PromotionAction.java` (URL name `promotion`, attached to an `AbstractItem`), `core/src/main/java/jenkins/promotion/PromotionActionFactory.java` (`TransientActionFactory<AbstractItem>`), `core/src/main/java/jenkins/promotion/PromotionRootAction.java` (same for the top level) and `core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly` with `index.properties`; the side-panel link is shown only to users holding a permission one of its actions needs (FR-054), and a shared guard answers `400` to any request carrying a `passphrase` query parameter before processing (FR-006, contracts/rest-api.md)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Move a job between controllers with a bundle and a preview (Priority: P1) 🎯 MVP

**Goal**: Export jobs and folders as a `.jbundle` with passphrase-sealed secrets; import with a preview; apply in place, all-or-nothing, with by-hand permissions (plan.md delivery stage 2)

**Independent Test**: Export a job with a stored secret, import it into a folder where a job of the same name already has builds, and confirm the preview shows an update, the build history and next build number are intact after Apply, and the secret works (quickstart.md scenario 1)

### Tests for User Story 1

> Write these tests first and confirm they fail before implementation

- [X] T012 [P] [US1] Unit tests for the bundle format in `core/src/test/java/jenkins/promotion/bundle/BundleReaderWriterTest.java`: round trip, manifest first, percent-encoded segments, and every rejection listed in contracts/bundle-format.md and research.md R8 (unknown `formatVersion`, extra/missing/duplicate entries, symlink mode bits, `.`/`..`/empty/separator segments, bad item names, missing parent, digest mismatch, size and item-count limits measured while inflating)
- [X] T013 [P] [US1] Unit tests for secrets in `core/src/test/java/jenkins/promotion/bundle/SecretSealerTest.java` and `core/src/test/java/jenkins/promotion/bundle/ConfigSecretsTest.java`: passphrase seal/open, wrong passphrase, altered manifest/config/`secrets.bin` detected, passphrase under 12 characters refused, parameters weaker than version 1 refused, token lift/restore on parsed text nodes (a secret containing markup cannot inject configuration), masking as `••••`
- [X] T014 [P] [US1] Unit tests for the diff in `core/src/test/java/jenkins/promotion/imports/ConfigDiffTest.java`: line diff correctness and secret text masked on both sides with `NEW`/`CHANGED`/`OMITTED` markers
- [X] T015 [P] [US1] Integration tests in `test/src/test/java/jenkins/promotion/BundleExportTest.java`: Item/ExtendedRead required; folder export leaves out unreadable items without naming them (FR-003); secrets carried only for items with Item/Configure and recorded as omitted otherwise (FR-004); `GET` export never carries secrets; folder credentials and promotion settings absent from the bundle (FR-007, FR-008); `passphrase` query parameter answered `400`
- [X] T016 [P] [US1] Integration tests in `test/src/test/java/jenkins/promotion/BundleImportPreviewTest.java`: nothing changes at preview; rows `CREATE`/`UPDATE`/`UNCHANGED`/`CONFLICT`/`NOT_PERMITTED`; warnings for missing plugin (blocking), older plugin, missing credential ID scoped to the user, omitted secrets and labels matching no node; existing side of a diff only with Item/ExtendedRead; uploaded manifest shown as unverified; staged import visible only to its owner; wrong passphrase stages nothing (acceptance scenarios 3, 5, 6, 7)
- [X] T017 [P] [US1] Integration tests in `test/src/test/java/jenkins/promotion/BundleImportApplyTest.java`: in-place update keeps builds and next build number; created items start numbering fresh; secrets work after import; nested paths preserved; folder update preserves the target's promotion settings and folder credentials (FR-021); rollback when the 7th of 10 items fails; apply refused when the target changed or permissions were lost since preview; apply by a non-owner answered `404`; staging deleted after apply; interrupted apply rolled back on restart (acceptance scenarios 1, 2, 4, 8)
- [X] T018 [P] [US1] Integration tests in `test/src/test/java/jenkins/promotion/BundleSafetyTest.java`: each unsafe or oversized upload from spec.md Edge Cases is rejected as a whole with `400` and nothing staged, including a small file that inflates past the unpacked-size limit
- [X] T019 [P] [US1] Integration tests in `test/src/test/java/jenkins/promotion/PromotionPermissionsTest.java` for by-hand equivalence (SC-006, SC-007): for each row of the permission matrix in data-model.md that concerns export, import and apply, a user without the permission is refused and obtains no configuration or secret they could not obtain by hand; an existing item the user cannot read is reported as `NOT_PERMITTED` with a generic reason

### Implementation for User Story 1

- [X] T020 [P] [US1] Create `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java` and `core/src/main/java/jenkins/promotion/bundle/BundleItem.java` with JSON read/write matching contracts/bundle-format.md: `data-model.md` `BundleManifest.formatVersion`, `BundleManifest.source.url`, `BundleManifest.source.identityFingerprint`, `BundleManifest.exportedBy`, `BundleManifest.exportedAt`, `BundleManifest.items[]`, `BundleManifest.plugins[]`, `BundleManifest.secrets`, and `data-model.md` `BundleItem.path`, `BundleItem.kind`, `BundleItem.type`, `BundleItem.configSha256`, `BundleItem.secretStatus`, `BundleItem.secretCount`
- [X] T021 [P] [US1] Implement `core/src/main/java/jenkins/promotion/bundle/ConfigSecrets.java` per research.md R4 and R5: find stored secret text nodes by the same rule as `ExtendedReadSecretRedaction`, lift them to `{jbundle-secret:N}` tokens, restore tokens to this controller's encrypted form, and mask for display, all on XML parsed with `XMLUtils`
- [X] T022 [P] [US1] Implement passphrase mode in `core/src/main/java/jenkins/promotion/bundle/SecretSealer.java` per contracts/bundle-format.md "Secrets" and research.md R4: PBKDF2-HMAC-SHA256 key, AES-256-GCM seal and open with the manifest digest as additional data, minimum passphrase length, refusal of parameters weaker than version 1, passphrase held as `char[]` and cleared
- [X] T023 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java` per research.md R3, R5 and R6: walk the item and its descendants as the exporting user, skip items without Item/ExtendedRead, apply `ExtendedReadRedaction` or lift secrets per item, remove `BundleConfigFilter` elements, derive `data-model.md` `BundleManifest.plugins[]` and `BundleItem.secretStatus`, and stream the ZIP without holding all items in memory (depends on T020, T021, T022)
- [X] T024 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` per research.md R8 and contracts/bundle-format.md: enforce the `PromotionConfiguration` limits while reading and inflating, validate entries against the manifest and `data-model.md` `BundleItem.path` and `BundleItem.configSha256`, open `secrets.bin`, and return typed rejection reasons (`bundle_invalid`, `bundle_too_large`, `wrong_passphrase`, `unsupported_format`) (depends on T020, T022)
- [X] T025 [US1] Implement `core/src/main/java/jenkins/promotion/imports/StagedImport.java` and `core/src/main/java/jenkins/promotion/imports/StagingStore.java` per research.md R7 and the storage layout in data-model.md: `data-model.md` `StagedImport.id`, `StagedImport.ownerId`, `StagedImport.destination`, `StagedImport.origin`, `StagedImport.uploadFileName`, `StagedImport.bundleSha256`, `StagedImport.createdAt`, `StagedImport.previewedAt`, `StagedImport.previewDigest` and `StagedImport.requestId`; strip `BundleConfigFilter` elements from incoming configurations; re-encrypt secrets with the controller key before writing; owner check on every access; nothing listed under "No passphrase, session key, signature or nonce is stored" is written (depends on T024)
- [X] T026 [P] [US1] Implement `core/src/main/java/jenkins/promotion/imports/ConfigDiff.java` per research.md R9: Myers line diff producing two-column rows, with secret text nodes masked before diffing and marked new, changed or omitted
- [X] T027 [P] [US1] Create `core/src/main/java/jenkins/promotion/imports/Preview.java` and `core/src/main/java/jenkins/promotion/imports/PreviewRow.java` with XML persistence as `preview.xml`: `data-model.md` `Preview.rows[]`, `Preview.warnings`, `Preview.blocked`, `Preview.digest`, and `data-model.md` `PreviewRow.path`, `PreviewRow.kind`, `PreviewRow.action`, `PreviewRow.reason`, `PreviewRow.missingPermission`, `PreviewRow.targetConfigSha256`, `PreviewRow.newConfigSha256`, `PreviewRow.secretMarkers[]`
- [X] T028 [US1] Implement `core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java` per research.md R9: compute rows without instantiating items, the per-item permission decisions of FR-011 and FR-016, the warnings (plugins, labels, omitted secrets, `CredentialReferenceInspector`), secret comparison only for users with Item/Configure, the merge of the target folder's `BundleConfigFilter` elements into the configuration that would be written (FR-021), and `data-model.md` `Preview.digest` as defined under "Preview digest" (depends on T025, T027)
- [X] T029 [US1] Implement `core/src/main/java/jenkins/promotion/imports/ImportApplier.java` per research.md R11: one controller-wide fair lock, owner check, recompute and compare `data-model.md` `StagedImport.previewDigest`, journal under `staging/<id>/journal/`, parents-first create through `createProjectFromXML` and update through `updateByXml` as the acting user, reverse-order rollback as `ACL.SYSTEM2`, typed result (`APPLIED`, `ROLLED_BACK` with failed item and reason, `preview_stale`, busy), delete staging on success (depends on T028)
- [X] T030 [US1] Implement `core/src/main/java/jenkins/promotion/imports/ApplyJournalRecovery.java`: an `@Initializer` after jobs are loaded that finds any staging directory with a journal and rolls it back using the applier's rollback (depends on T029)
- [X] T031 [P] [US1] Implement `core/src/main/java/jenkins/promotion/PromotionCleanupWork.java` as `AsyncPeriodicWork` deleting staged imports older than `data-model.md` `PromotionConfiguration.stagingRetentionHours` counted from `data-model.md` `StagedImport.createdAt`, except those whose `data-model.md` `StagedImport.requestId` is set
- [X] T032 [US1] Add the export routes to `core/src/main/java/jenkins/promotion/PromotionAction.java` per contracts/rest-api.md "Export": `GET export` without secrets and `POST export` with `includeSecrets` and `passphrase` form fields, response headers and `400 passphrase_too_short` (depends on T023)
- [X] T033 [US1] Add the import routes to `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java` per contracts/rest-api.md "Import and preview": `POST import` (multipart upload counted against the size limit while reading; preview only in this story), `GET staged/{id}/`, `GET staged/{id}/diff`, `POST staged/{id}/apply` with `previewDigest`, `POST staged/{id}/discard`, with the status codes in the responses table and `404` for a staged import the caller does not own (depends on T029, T032)
- [X] T034 [US1] Create the views `index.jelly` (export form), `import.jelly`, `preview.jelly` and `diff.jelly` with their `.properties` files under `core/src/main/resources/jenkins/promotion/PromotionAction/`: one row per item with action and reason, warning lists, secrets as `••••` with marker, manifest details of an upload labelled as unverified claims (FR-017), Apply disabled when `data-model.md` `Preview.blocked` is true, all forms crumb-protected (depends on T033)
- [X] T035 [P] [US1] Implement preview row and diff toggles in `src/main/js/pages/promotion/index.js` and `src/main/js/pages/promotion/index.scss`, loading a row's diff from `staged/{id}/diff?item=` on demand

**Checkpoint**: User Story 1 is fully functional and testable on its own: `mvn -pl test test -Dtest='jenkins.promotion.Bundle*,jenkins.promotion.PromotionPermissionsTest'`

---

## Phase 4: User Story 2 - Promote from a linked source controller (Priority: P2)

**Goal**: One-time scoped link between controllers; browse and pull from the source under the target's identity with signed, single-use requests and a verified, target-only-readable bundle; same preview and apply as Story 1 (plan.md delivery stage 3)

**Independent Test**: Link a controller to a source, pull a job that exists on both through **Promote from…**, and confirm preview and in-place update work with no passphrase and no account on the source (quickstart.md scenario 2)

### Tests for User Story 2

- [X] T036 [P] [US2] Unit tests in `core/src/test/java/jenkins/promotion/link/LinkEnvelopeTest.java`: build/sign/verify request and response signatures per contracts/controller-link-protocol.md; altered envelope, wrong key, wrong audience, oversized envelope, wrong operation and response-body tampering all fail
- [X] T037 [P] [US2] Unit tests in `core/src/test/java/jenkins/promotion/link/LinkScopeTest.java` and `core/src/test/java/jenkins/promotion/link/ReplayGuardTest.java`: scope matching by path segments (`payments` does not cover `payments-old`), exact destination match, nonce reuse refused, timestamps outside ±5 minutes or before controller start refused
- [X] T038 [P] [US2] Unit tests in `core/src/test/java/jenkins/promotion/link/IdentityProbeTest.java` against a local `com.sun.net.httpserver.HttpServer`: every outcome in contracts/controller-link-protocol.md "Probe rules", redirect cap, non-`http`/`https` redirect refused, each hop checked against permitted addresses, body cap, timeouts, and no remote body, header or redirect target in the result
- [X] T039 [P] [US2] Integration tests in `test/src/test/java/jenkins/promotion/LinkSetupTest.java`: add/update/test/remove a source needs Item/Configure; probe result shows only outcome, status and fingerprints (acceptance scenarios 2, 3); link inactive until accepted; accepting needs Overall/Administer and a matching fingerprint; scope change and revoke take effect on the next request (scenario 7); permitted-address restriction enforced; link features hidden when no identity provider is present
- [X] T040 [P] [US2] Integration tests in `test/src/test/java/jenkins/promotion/LinkProtocolTest.java` using a test double that signs with a second key pair: out-of-scope item, wrong destination, unknown issuer, revoked issuer, replayed request, stale and future timestamps, and "no trusted controllers" all return the same empty `404` (scenarios 4, 5; FR-034, FR-054); repeated failures answer `429`; verified refusals and successes appear in the pull records with the stated acting user; cookies and `Authorization` are ignored
- [X] T041 [P] [US2] Integration tests in `test/src/test/java/jenkins/promotion/PromoteFromTest.java` linking the controller to itself with distinct source and destination folders: browse lists only in-scope items; pull, preview and apply update in place with secrets working and no passphrase (scenario 1); a response that is altered or signed by another key yields `502 source_response_invalid` and nothing staged (scenario 6); source unreachable yields `502 source_unavailable`; clock difference reported; `GET` browse pages make no outbound call

### Implementation for User Story 2

- [X] T042 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/LinkEndpoint.java` as an `UnprotectedRootAction` at `promotion-link` serving `GET identity` per contracts/controller-link-protocol.md "Identity document" (`404` when there is no identity)
- [X] T043 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/IdentityProbe.java` per research.md R13 and contracts/controller-link-protocol.md "Probe rules": manual redirect following through `ProxyConfiguration`, per-hop checks against `data-model.md` `PromotionConfiguration.permittedSourceAddresses[]`, strict parse of the identity document with the fingerprint recomputed, fixed outcome list, per-user throttle, and logging limited to outcome and status at `FINE`
- [X] T044 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/LinkScope.java`, `core/src/main/java/jenkins/promotion/link/TrustedController.java` and `core/src/main/java/jenkins/promotion/link/TrustedControllerStore.java` (persisted as `promotion/trusted-controllers.xml`): `data-model.md` `LinkScope.sourceFolder` and `LinkScope.destinationFolder`, and `data-model.md` `TrustedController.id`, `TrustedController.name`, `TrustedController.url`, `TrustedController.publicKey`, `TrustedController.fingerprint`, `TrustedController.scopes[]`, `TrustedController.acceptedBy`, `TrustedController.acceptedAt` and `TrustedController.revoked`; lookups read current state on every call
- [X] T045 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/LinkEnvelope.java` per contracts/controller-link-protocol.md "Signed operations": envelope fields and encoding, size limit, item-count rules per operation, RSASSA-PSS request and response signatures with their domain-separation prefixes
- [X] T046 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/ReplayGuard.java` (validity window, not-before-start rule, per-issuer nonce set kept for the window) and `core/src/main/java/jenkins/promotion/link/RefusalLimiter.java` (failure counts per remote address and per claimed issuer with a cooling-off period) per research.md R14
- [X] T047 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/PullRecord.java` and `core/src/main/java/jenkins/promotion/link/PullRecordStore.java` (under `promotion/pull-records/`, rolled by size): `data-model.md` `PullRecord.at`, `PullRecord.controllerId`, `PullRecord.operation`, `PullRecord.actingUser`, `PullRecord.destinationFolder`, `PullRecord.items[]` and `PullRecord.outcome`, with the bounded recording of unverified refusals described there
- [X] T048 [US2] Add link mode to `core/src/main/java/jenkins/promotion/bundle/SecretSealer.java` (ephemeral EC P-256 ECDH and HKDF-SHA256 per contracts/bundle-format.md, private keys discarded after use), to `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java` (write as the system for a given item list with `secrets.mode` = `link`) and to `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` (open with the target's ephemeral key), extending `core/src/test/java/jenkins/promotion/bundle/SecretSealerTest.java` for link mode
- [X] T049 [US2] Add the signed operations `status`, `tree` and `bundle` to `core/src/main/java/jenkins/promotion/link/LinkEndpoint.java` per contracts/controller-link-protocol.md: the seven verification steps in order, the uniform refusal and `429` behaviour, pull records for every request that passed signature verification, signed responses, and refusal of everything when no trusted controller exists (depends on T042, T044–T048)
- [X] T050 [US2] Implement `core/src/main/java/jenkins/promotion/link/LinkClient.java`: signed `status`, `tree` and `bundle` calls sent only to `data-model.md` `SourceLink.url` with no redirects, cookies or credentials; response signature verified against `data-model.md` `SourceLink.publicKey`; bundle limits and safety checks applied through `BundleReader`; clock-difference detection from the `Date` header; typed failures `source_unavailable`, `source_refused`, `source_response_invalid`; updates `data-model.md` `SourceLink.lastStatus` and `SourceLink.lastStatusAt` (depends on T045, T048)
- [X] T051 [US2] Add the source management routes to `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java` per contracts/rest-api.md "Sources and pulls": `sources/add`, `sources/{name}/update` (a different key is a new link), `sources/{name}/test`, `sources/{name}/remove`, returning the probe result document; enforce `data-model.md` `FolderPromotionSettings.sources[]` and `SourceLink.name`; refuse with an explanation when the controller has no identity (depends on T043, T050)
- [X] T052 [US2] Add the pull routes to `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java`: `GET from/{name}/` (no outbound call), `POST from/{name}/tree`, `POST from/{name}/pull`, staging the pulled bundle with `data-model.md` `StagedImport.origin` = `LINK`, `StagedImport.sourceLinkName`, `StagedImport.sourceFingerprint` and `StagedImport.selectedItems[]`, requiring an active link on the destination, then the Story 1 preview and apply unchanged (FR-038) (depends on T051)
- [X] T053 [US2] Implement `core/src/main/java/jenkins/promotion/PromotionManagement.java` (`ManagementLink`, Overall/Administer) with `core/src/main/resources/jenkins/promotion/PromotionManagement/index.jelly` and `index.properties` per contracts/rest-api.md "Administration": this controller's fingerprint and address, `trusted/add` (probe, typed fingerprint must match), `trusted/{id}/update`, `trusted/{id}/revoke`, the pull record list, the residual-risk note beside the address restriction (research.md R13), and the administrator message when no identity provider is installed (depends on T043, T044, T047)
- [X] T054 [US2] Create `sources.jelly` and `from.jelly` with their `.properties` files under `core/src/main/resources/jenkins/promotion/PromotionAction/`: add/edit/test/remove forms showing the source fingerprint to compare and this controller's fingerprint and address to send, link status, the source tree browser, and a verified-source label on previews of pulled bundles (FR-017) (depends on T051, T052)
- [X] T055 [P] [US2] Implement the source tree browser in `src/main/js/pages/promotion/index.js` and `src/main/js/pages/promotion/index.scss`: load one level at a time from `from/{name}/tree` with a crumb, select jobs or folders, submit to `pull`

**Checkpoint**: User Stories 1 and 2 both work: `mvn -pl test test -Dtest='jenkins.promotion.Link*,jenkins.promotion.PromoteFromTest'`

---

## Phase 5: User Story 3 - Second-person approval for protected folders (Priority: P2)

**Goal**: Imports and pulls that land in or beneath a protected folder become promotion requests that a different, entitled person approves, applying exactly the reviewed content (plan.md delivery stage 4)

**Independent Test**: Protect a folder, raise a request as one user, confirm the requester cannot approve it, approve as a second user, and confirm the applied configuration equals the preview the approver saw (quickstart.md scenario 3)

### Tests for User Story 3

- [X] T056 [P] [US3] Integration tests in `test/src/test/java/jenkins/promotion/ProtectedFolderRequestTest.java`: setting the flag needs Item/Configure; an import into the protected folder, a nested folder, or from an unprotected parent with an item landing inside creates one request and applies nothing (acceptance scenarios 1, 2); raising needs the import permissions (FR-043); visibility limited to the requester and Item/ExtendedRead holders on an affected protected folder (FR-049); a bundle cannot change the flag; staged bundle kept while the request is open; expiry after the configured period (scenario 7); removing the source link marks open requests `FAILED`
- [X] T057 [P] [US3] Integration tests in `test/src/test/java/jenkins/promotion/RequestApprovalTest.java`: requester refused through the page and the `approve` endpoint, including with a different API token of the same account and under a case-insensitive `IdStrategy` (scenario 3); approver needs Item/Configure on every affected protected folder and the per-item import permissions; approval with a matching digest applies exactly the reviewed content and records both people; source changed before opening shows `sourceChanged` and the new preview (scenario 4); source changed between view and approve answers `409`, applies nothing and leaves the request `OPEN` (scenario 5); requester refresh records an entry and raises no new request (scenario 6); only the requester may refresh; item removed at source blocks approval; source unavailable leaves the request `OPEN`; closed and expired requests answer `410`; failed apply ends `FAILED` and rolled back

### Implementation for User Story 3

- [X] T058 [US3] Add `POST protect` to `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java` and a protection section to `core/src/main/resources/jenkins/promotion/PromotionAction/sources.jelly` (create this view with only that section if Story 2 is not built), changing `data-model.md` `FolderPromotionSettings.protectedFolder` under its stated permission (FR-041)
- [X] T059 [US3] Extend `core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java`, `Preview.java` and `PreviewRow.java` to compute and persist `data-model.md` `PreviewRow.protectedBy` and `Preview.requiresRequest` from the settings of each row's folder and its ancestors, and include them in the preview page
- [X] T060 [P] [US3] Create `core/src/main/java/jenkins/promotion/request/PromotionRequest.java` and `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java` (under `promotion/requests/<id>/request.xml`): `data-model.md` `PromotionRequest.id`, `PromotionRequest.destination`, `PromotionRequest.protectedFolders[]`, `PromotionRequest.origin`, `PromotionRequest.sourceLinkName`, `PromotionRequest.uploadFileName`, `PromotionRequest.bundleSha256`, `PromotionRequest.items[]`, `PromotionRequest.requesterId`, `PromotionRequest.approverId`, `PromotionRequest.state`, `PromotionRequest.previewDigest`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt`, `PromotionRequest.approvedAt`, `PromotionRequest.closedAt`, `PromotionRequest.refreshes[]` and `PromotionRequest.failureReason`, with the state machine under "State transitions" enforced in one place so terminal states cannot be left
- [X] T061 [US3] Implement opening and visibility in `core/src/main/java/jenkins/promotion/request/PromotionRequestService.java` per research.md R17: create a request from a staged import whose `data-model.md` `Preview.requiresRequest` is true, set `data-model.md` `StagedImport.requestId` so the request owns the staged bundle, list and fetch only for users entitled under FR-049, and show the existing side of diffs under FR-016 (depends on T059, T060)
- [X] T062 [US3] Route apply through the request check in `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java`: when a submitted preview requires a request, `staged/{id}/apply` creates the request and answers `202` with `REQUEST_CREATED` instead of applying, on every route that can apply (depends on T061)
- [X] T063 [US3] Implement review refresh, on-demand refresh and approval in `core/src/main/java/jenkins/promotion/request/PromotionRequestService.java` per research.md R17 and FR-044 to FR-048: re-pull and re-stage for linked requests when opened for review and at approval; requester-only refresh recorded in `data-model.md` `PromotionRequest.refreshes[]`; approver identity compared with `data-model.md` `PromotionRequest.requesterId` under the realm's `IdStrategy`; recompute the preview as the approver, re-check the requester's permissions by impersonation, compare with the submitted `data-model.md` `PromotionRequest.previewDigest`, answer `409` and stay `OPEN` on any difference, otherwise apply through `ImportApplier` as the approver; mark `FAILED` when the link is gone or its key changed (depends on T061)
- [X] T064 [US3] Add the request routes to `core/src/main/java/jenkins/promotion/PromotionRootAction.java` per contracts/rest-api.md "Protection and requests": `GET promotion/requests/` with the `state` filter, `GET promotion/requests/{id}/`, `POST promotion/requests/{id}/approve` with `previewDigest`, `POST promotion/requests/{id}/refresh`, with the `approve` response codes listed there (depends on T063)
- [X] T065 [US3] Create the request list and request views with their `.properties` files under `core/src/main/resources/jenkins/promotion/PromotionRootAction/` (`requests.jelly`, `request.jelly`): source, items, preview with masked secrets, a notice when the source changed, the refresh history, Approve shown only to users who may approve and carrying the digest of the preview on screen, Refresh shown only to the requester (depends on T064)
- [X] T066 [US3] Extend `core/src/main/java/jenkins/promotion/PromotionCleanupWork.java` to move `OPEN` requests past `data-model.md` `PromotionRequest.expiresAt` to `EXPIRED` and release their staged bundles, and extend the `sources/{name}/remove` handler in `core/src/main/java/jenkins/promotion/PromotionAction.java` to mark open requests from that source `FAILED` with the reason (depends on T063)

**Checkpoint**: Stories 1–3 work: `mvn -pl test test -Dtest='jenkins.promotion.ProtectedFolderRequestTest,jenkins.promotion.RequestApprovalTest'`

---

## Phase 6: User Story 4 - Start a promotion from the source controller (Priority: P3)

**Goal**: **Promote to…** on the source navigates the browser to a confirmation page on the target with the item pre-selected; nothing happens there until a crumb-protected confirmation (plan.md delivery stage 5)

**Independent Test**: From a job page on the source choose **Promote to…**, arrive on the target with the item pre-selected, confirm, and see the standard preview (quickstart.md scenario 4)

### Tests for User Story 4

- [X] T067 [P] [US4] Integration tests in `test/src/test/java/jenkins/promotion/PromoteToTest.java`: targets are offered only to Item/ExtendedRead holders and only for trusted controllers whose scope covers the item; the link has the form in research.md R16; arriving on the landing page makes no outbound call, stages nothing and writes no pull record (acceptance scenarios 1, 2); a hostile `item` value is escaped and only pre-selects; an unknown fingerprint or insufficient permission gives the normal `404`/access-denied behaviour (scenario 4); Continue performs the pull and shows the preview
- [X] T068 [P] [US4] Integration tests in `test/src/test/java/jenkins/promotion/PromotionCsrfTest.java` (SC-012): every `POST` endpoint in contracts/rest-api.md is refused without a crumb for a session-authenticated user; every state-changing action answers `405` or changes nothing when sent as `GET`; no `CrumbExclusion` in `ExtensionList` matches a promotion path

### Implementation for User Story 4

- [X] T069 [US4] On the source side, list in `core/src/main/java/jenkins/promotion/PromotionAction.java` each non-revoked trusted controller whose `data-model.md` `LinkScope.sourceFolder` covers the item, and render the **Promote to…** links in `core/src/main/resources/jenkins/promotion/PromotionAction/index.jelly` built from `data-model.md` `TrustedController.url`, `LinkScope.destinationFolder` and this controller's fingerprint per research.md R16 (FR-039)
- [X] T070 [US4] On the target side, add `GET from-identity/{fingerprint}/` to `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java` with a confirmation view `core/src/main/resources/jenkins/promotion/PromotionAction/fromIdentity.jelly` and `.properties`: resolve the link by `data-model.md` `SourceLink.fingerprint`, validate the `item` parameter as a path, name the item, make no outbound call and write nothing; **Continue** is a crumb-protected `POST` to the existing `from/{name}/pull` (FR-040)
- [X] T071 [P] [US4] Pre-select the item given by `?item=` in the tree browser in `src/main/js/pages/promotion/index.js` and `core/src/main/resources/jenkins/promotion/PromotionAction/from.jelly`, without loading the tree until the user acts

**Checkpoint**: Stories 1–4 work: `mvn -pl test test -Dtest='jenkins.promotion.PromoteToTest,jenkins.promotion.PromotionCsrfTest'`

---

## Phase 7: User Story 5 - Scripted promotion from release tooling (Priority: P3)

**Goal**: One-call preview-and-apply, machine-readable documents, and the five CLI commands, all through the same services and checks as the UI (plan.md delivery stage 6)

**Independent Test**: With an API token, call import with `apply=true` and confirm the result matches what the same user gets through the UI (quickstart.md scenario 5)

### Tests for User Story 5

- [X] T072 [P] [US5] Integration tests in `test/src/test/java/jenkins/promotion/PromotionApiTest.java` with API tokens: `apply=true` applies and lists each item's outcome (acceptance scenario 1); without it the preview document is returned and nothing changes (scenario 2); a missing permission answers `403` naming the item and permission (scenario 3); protected destination answers `202` (Story 3 scenario 8); `400`, `409` and `422` bodies match contracts/rest-api.md; `staged/{id}/api/json` and `promotion/requests/…/api/json` match their documents; no secret value in any document
- [X] T073 [P] [US5] Integration tests in `test/src/test/java/jenkins/promotion/PromotionCliTest.java` for each command and exit code in contracts/cli.md: passphrase read from the first line of standard input and never an argument; `inspect-bundle` masks unless `-reveal-secrets` with the right passphrase and stages nothing (scenario 4); `import-bundle -apply` into a protected folder exits 3; `approve-promotion-request` by the requester is refused; `-preview-digest` is required and a stale digest exits 4; `list-promotion-requests` shows only what the caller may see

### Implementation for User Story 5

- [X] T074 [US5] Add the `apply` option to `POST import` and `POST from/{name}/pull` in `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java`: preview then apply in one call with every check unchanged (FR-019), answering `200` result, `202` request created, `403` blocked by permissions with the preview document, `409` or `422` per contracts/rest-api.md
- [X] T075 [US5] Add the machine-readable documents in `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java`: preview document at `staged/{id}/api/json`, result document, request list and request documents at `promotion/requests/…/api/json`, and the JSON error body `{"error","message","items"}` when `Accept: application/json` is sent, exactly as in contracts/rest-api.md
- [X] T076 [P] [US5] Implement `core/src/main/java/jenkins/promotion/cli/ExportBundleCommand.java` (`export-bundle`) per contracts/cli.md, with its descriptions in `core/src/main/resources/jenkins/promotion/Messages.properties`
- [X] T077 [P] [US5] Implement `core/src/main/java/jenkins/promotion/cli/ImportBundleCommand.java` (`import-bundle`) per contracts/cli.md, including `/` for the top level and `-format text|json`
- [X] T078 [P] [US5] Implement `core/src/main/java/jenkins/promotion/cli/InspectBundleCommand.java` (`inspect-bundle`) per contracts/cli.md: Overall/Read only, reads through `BundleReader` with the controller limits, stages nothing, contacts nothing
- [X] T079 [P] [US5] Implement `core/src/main/java/jenkins/promotion/cli/ListPromotionRequestsCommand.java` (`list-promotion-requests`) and `core/src/main/java/jenkins/promotion/cli/ApprovePromotionRequestCommand.java` (`approve-promotion-request`) per contracts/cli.md, calling `PromotionRequestService` (FR-050)

**Checkpoint**: Stories 1–5 work: `mvn -pl test test -Dtest='jenkins.promotion.PromotionApiTest,jenkins.promotion.PromotionCliTest'`

---

## Phase 8: User Story 6 - See who promoted what (Priority: P3)

**Goal**: A lasting per-item record of each import, with the summary for Item/Read and the manifest and masked diff for Item/ExtendedRead (plan.md delivery stage 7)

**Independent Test**: Apply two imports to a job, one direct and one through an approved request, and confirm both entries appear with the right people and sources (quickstart.md scenario 6)

### Tests for User Story 6

- [X] T080 [P] [US6] Integration tests in `test/src/test/java/jenkins/promotion/PromotionHistoryTest.java`: a direct import and an approved request each add an entry with importer, time and source, the second with requester and approver (acceptance scenario 1); created and updated items both get entries, unchanged items do not; a rolled-back apply adds none; Item/Read sees the summary and is denied the manifest and diff (scenario 2); secrets masked in every diff (scenario 3); entries survive a rename; changing the protected flag adds a `PROTECTION_CHANGED` entry on the folder; the token owner is named for API-token imports (SC-009)

### Implementation for User Story 6

- [X] T081 [P] [US6] Create `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java` and `core/src/main/java/jenkins/promotion/history/PromotionHistory.java` per research.md R18 and the storage layout in data-model.md (`promotions/<seq>/` in the item's root directory): `data-model.md` `PromotionHistoryEntry.sequence`, `PromotionHistoryEntry.at`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.importerId`, `PromotionHistoryEntry.origin`, `PromotionHistoryEntry.sourceLinkName`, `PromotionHistoryEntry.sourceFingerprint`, `PromotionHistoryEntry.uploadFileName`, `PromotionHistoryEntry.bundleSha256`, `PromotionHistoryEntry.requestId`, `PromotionHistoryEntry.requesterId` and `PromotionHistoryEntry.approverId`, with the manifest and before/after configurations stored beside the entry with secrets in the controller's encrypted form
- [X] T082 [US6] Write an entry for every created and updated item at the end of a successful apply in `core/src/main/java/jenkins/promotion/imports/ImportApplier.java`, passing request, requester and approver from `core/src/main/java/jenkins/promotion/request/PromotionRequestService.java` when the apply comes from an approval (FR-051) (depends on T081)
- [X] T083 [US6] Write a `PROTECTION_CHANGED` entry on the folder from the `protect` handler in `core/src/main/java/jenkins/promotion/PromotionAction.java` and `core/src/main/java/jenkins/promotion/PromotionRootAction.java` each time `data-model.md` `FolderPromotionSettings.protectedFolder` changes (FR-041) (depends on T081)
- [X] T084 [US6] Add `GET history/`, `GET history/api/json` and `GET history/{n}/` to `core/src/main/java/jenkins/promotion/PromotionAction.java` with `history.jelly`, `historyEntry.jelly` and their `.properties` files under `core/src/main/resources/jenkins/promotion/PromotionAction/`, applying the "Visible with" column of `data-model.md` PromotionHistoryEntry and rendering the diff through `ConfigDiff` masking (FR-052) (depends on T081)

**Checkpoint**: All user stories are functional: `mvn -pl test test -Dtest='jenkins.promotion.**'`

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Statistics, listener events, logging review, documentation and scale (plan.md delivery stage 8)

- [X] T085 Implement `core/src/main/java/jenkins/promotion/PromotionStatistics.java` (persisted as `promotion/statistics.xml`) with `data-model.md` `PromotionStatistics.bundlesExported`, `PromotionStatistics.bundlesImported`, `PromotionStatistics.itemsCreated`, `PromotionStatistics.itemsUpdated`, `PromotionStatistics.pulls`, `PromotionStatistics.requestsOpened`, `PromotionStatistics.requestsApproved`, `PromotionStatistics.requestsExpired` and the preview-to-apply duration summary; increment them in `BundleWriter`, `ImportApplier`, `LinkEndpoint`, `PromotionRequestService` and `PromotionCleanupWork`; show them in `core/src/main/resources/jenkins/promotion/PromotionManagement/index.jelly` and `manage/promotion/api/json` (FR-055)
- [X] T086 Fire the `PromotionListener` events of contracts/extension-points.md after each event is persisted, from `BundleWriter.java`, `ImportApplier.java`, `LinkEndpoint.java` and `PromotionRequestService.java` under `core/src/main/java/jenkins/promotion/`, and add assertions with a recording test listener to `test/src/test/java/jenkins/promotion/BundleImportApplyTest.java` and `test/src/test/java/jenkins/promotion/RequestApprovalTest.java`, including that no event exposes a secret, passphrase, signature, nonce or configuration body (FR-057)
- [X] T087 [P] Review logging across `core/src/main/java/jenkins/promotion/`: loggers named under `jenkins.promotion`, step detail for link verification and import at `FINE`, and add `test/src/test/java/jenkins/promotion/PromotionLoggingTest.java` using `LogRecorder` to assert that an export, import, pull and refused link request log no secret value, passphrase, signature, nonce or remote response content (FR-056)
- [X] T088 [P] Write `docs/promotion/promoting-jobs-between-controllers.adoc`: bundles, preview and apply, linking controllers and scopes, protected folders and requests, history, administrator settings, API and CLI usage (FR-058)
- [X] T089 [P] Write `docs/promotion/bundle-format.adoc` from contracts/bundle-format.md, including how secrets are sealed and how to inspect a bundle (FR-009, FR-058)
- [X] T090 [P] Write `docs/promotion/migrating-from-job-import-plugin.adoc` (FR-058)
- [X] T091 [P] Add inline `help-*.html` for the form fields of the export, import, sources and trusted-controller forms under `core/src/main/resources/jenkins/promotion/PromotionAction/` and `core/src/main/resources/jenkins/promotion/PromotionManagement/`
- [X] T092 [P] Add `test/src/test/java/jenkins/promotion/PromotionScaleTest.java`: export and import at least 500 jobs in nested folders in one operation while another thread requests the dashboard, asserting success and that the dashboard keeps answering (SC-010); record the apply time, and note in research.md R11 whether the background-apply fallback is needed
- [X] T093 Run the static checks from quickstart.md (`mvn -pl core spotless:check checkstyle:check spotbugs:check`, `yarn lint`) and fix findings in `core/src/main/java/jenkins/promotion/` and `src/main/js/pages/promotion/`; confirm every new public type carries `@since TODO`, every other type is `@Restricted(NoExternalUse.class)`, and no view contains hard-coded user-visible text
- [X] T094 Run the full validation in `specs/001-job-bundle-promotion/quickstart.md` (automated suites, then scenarios 1–7 on two local controllers) and fix what it finds

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (bundle, staging, preview, apply)
- **US3 (Phase 5)**: Depends on US1; the linked-source parts (re-pull at review and approval, on-demand refresh, link removal) also need US2
- **US4 (Phase 6)**: Depends on US2
- **US5 (Phase 7)**: Depends on US1; the `202` response, `list-promotion-requests` and `approve-promotion-request` need US3; `apply` on `pull` needs US2
- **US6 (Phase 8)**: Depends on US1; approver fields and `PROTECTION_CHANGED` entries need US3
- **Polish (Phase 9)**: Depends on all stories being complete

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US4
                            │        │
                            ├─▶ US3 ◀┘ (linked refresh)
                            ├─▶ US5 (needs US3 for requests, US2 for pull)
                            └─▶ US6 (needs US3 for approver and protection entries)
                                                   all ─▶ Polish
```

The stories are not fully independent of one another: this follows the delivery order in plan.md, in which US1 is the base for every later story.

### Within Each User Story

- Tests are written first and fail before implementation
- Data classes before stores and services; services before routes; routes before views
- Tasks naming the same file (`PromotionAction.java`, `PromotionRootAction.java`, `LinkEndpoint.java`, `SecretSealer.java`, `PreviewBuilder.java`, `PromotionRequestService.java`, `index.js`) are done in ID order

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: T004, T005, T007, T008, T009, T010 together; then T006 and T011
- US1: all tests T012–T019 together; T020, T021, T022, T026, T027, T031 together; T035 alongside the server work
- US2: all tests T036–T041 together; T042–T047 together; T055 alongside the server work
- US3: T056 and T057 together; T060 alongside T058 and T059
- US4: T067 and T068 together; T071 alongside T069 and T070
- US5: T072 and T073 together; T076–T079 together once T074 and T075 are done
- US6: T080 alongside T081
- Polish: T087–T092 together
- After US1, one developer can take US2 while another takes the upload-only parts of US3 and a third takes US6

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for the bundle format in core/src/test/java/jenkins/promotion/bundle/BundleReaderWriterTest.java"
Task: "Unit tests for secrets in core/src/test/java/jenkins/promotion/bundle/SecretSealerTest.java and ConfigSecretsTest.java"
Task: "Unit tests for the diff in core/src/test/java/jenkins/promotion/imports/ConfigDiffTest.java"
Task: "Integration tests in test/src/test/java/jenkins/promotion/BundleExportTest.java"
Task: "Integration tests in test/src/test/java/jenkins/promotion/BundleImportPreviewTest.java"
Task: "Integration tests in test/src/test/java/jenkins/promotion/BundleImportApplyTest.java"
Task: "Integration tests in test/src/test/java/jenkins/promotion/BundleSafetyTest.java"
Task: "Integration tests in test/src/test/java/jenkins/promotion/PromotionPermissionsTest.java"

# Launch the independent building blocks together:
Task: "Create BundleManifest.java and BundleItem.java in core/src/main/java/jenkins/promotion/bundle/"
Task: "Implement ConfigSecrets.java in core/src/main/java/jenkins/promotion/bundle/"
Task: "Implement passphrase mode in core/src/main/java/jenkins/promotion/bundle/SecretSealer.java"
Task: "Implement ConfigDiff.java in core/src/main/java/jenkins/promotion/imports/"
Task: "Create Preview.java and PreviewRow.java in core/src/main/java/jenkins/promotion/imports/"
```

## Parallel Example: User Story 2

```bash
Task: "Create LinkEndpoint.java serving GET identity in core/src/main/java/jenkins/promotion/link/"
Task: "Implement IdentityProbe.java in core/src/main/java/jenkins/promotion/link/"
Task: "Create LinkScope.java, TrustedController.java and TrustedControllerStore.java in core/src/main/java/jenkins/promotion/link/"
Task: "Implement LinkEnvelope.java in core/src/main/java/jenkins/promotion/link/"
Task: "Implement ReplayGuard.java and RefusalLimiter.java in core/src/main/java/jenkins/promotion/link/"
Task: "Create PullRecord.java and PullRecordStore.java in core/src/main/java/jenkins/promotion/link/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run the US1 checkpoint command and quickstart.md scenario 1
5. This already replaces the `get-job | create-job` scripts and carries secrets, with no controller link

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → bundles, preview, in-place apply (MVP)
3. US2 → linked controllers and **Promote from…**
4. US3 → protected folders and approval; do this before letting teams promote into production folders on their own
5. US4, US5, US6 in any order → **Promote to…**, scripting, history
6. Polish → statistics, listener events, logging review, documentation, scale test

Each increment is validated with its checkpoint command before the next starts.

### Parallel Team Strategy

1. The team completes Setup, Foundational and US1 together (US1's building blocks T020–T027 split well)
2. Then: Developer A takes US2 followed by US4; Developer B takes US3; Developer C takes US6 followed by US5
3. B and C pick up the parts that need US2 or US3 (see Phase Dependencies) once those land

---

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks
- Every security rule introduced by a story is tested in that story's phase, not at the end (plan.md)
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own
- The four decisions flagged for review in research.md (R2, R4, R10, R13) are implemented as written there; none is reopened by these tasks

### Decisions made while generating tasks

Nobody was available to confirm these; each follows the design documents.

1. **Test tasks are included.** The spec does not ask for TDD in so many words, but plan.md lists the test classes and makes security tests part of each stage, so they are treated as requested and placed before implementation in each story.
2. **`SourceLink` is created in the Foundational phase** although links are a Story 2 feature, because `FolderPromotionSettings` (plan.md stage 1) holds a list of them and would not compile without the type.
3. **Statistics and listener events are wired in the Polish phase**, as plan.md stage 8 has it, not story by story. The `PromotionListener` type itself is foundational.
4. **History entries, including `PROTECTION_CHANGED` for FR-041, are written in Story 6**, because the history store is plan.md stage 7. Until Story 6 is built, changing the protected flag is announced only through `SaveableListener`.
5. **The `apply` option on `import` and `pull` is Story 5**, as plan.md stage 6 has it; Stories 1–3 apply through `staged/{id}/apply`.
6. **`Preview.requiresRequest` and `PreviewRow.protectedBy` are added in Story 3**, with the protected flag, not in Story 1.
7. **Names not given in plan.md were chosen here**: `PromotionTestSupport`, `BundleReaderWriterTest`, `PromotionLoggingTest`, and the views `fromIdentity.jelly`, `requests.jelly`, `request.jelly`, `historyEntry.jelly`.
8. **`.specify/memory/constitution.md` is the unfilled template**, so no constitutional constraint was applied; the gates in plan.md's Constitution Check are used as the conventions for every task.

### Decisions made while implementing

Nobody was available to confirm these; each was decided during `/speckit-implement` and follows the design documents unless it says otherwise.

1. **JSON is read by a small strict parser** (`bundle/SimpleJson.java`) rather than the lenient JSON library on the class path, so that a manifest or a link envelope with duplicate keys, trailing content or unexpected types is rejected. No dependency was added.
2. **The preview digest covers a canonical form of the preview** (rows, actions, permissions, warnings and the digest of the staged content), so a change of the target, of the caller's permissions or of the content invalidates it.
3. **Each `{jbundle-secret:N}` token is referenced once.** Export refuses a configuration whose ordinary text already looks like a token, so a bundle cannot be made to place one secret into another field.
4. **A secret that was omitted from a bundle keeps the value the target already has** when the item is updated; for a created item the field is left empty and listed in the preview.
5. **A pull over a link carries paths relative to the scoped source folder**; parent folders that were not selected are implied and created only if missing.
6. **Promote to… names the item by its full name on the source** in the `item` parameter. The parameter is untrusted and only pre-selects.
7. **Rollback restores the saved bytes of each `config.xml` and reloads the item** (the fallback named in research.md R11) and deletes created items in reverse order.
8. **Extra reader limits**: one configuration may not exceed 32 MiB; ZIP64 extras, encrypted entries and entries with symbolic-link mode bits are rejected.
9. **Rate limits**: the link endpoint answers `429` to an address or issuer after 20 failures in 5 minutes; identity probes are limited to 10 a minute for each user. The first `REFUSED_RATE` for an address in a minute is always recorded; other unverified refusals are summarised.
10. **History is stored in `promotions/<sequence>/`** in the item directory, as research.md R18 has it. The Promoted Builds plugin uses a directory of the same name in a job directory for its own purposes; the two have not been tested together and the name should be reviewed before release.
11. **Sub-resources of the pages are inner classes** of `PromotionAction`, `PromotionRootAction` and `PromotionManagement` (staged imports, sources, linked source, history, requests, trusted controllers), not separate top-level types.
12. **Documents or pages**: a request that accepts `text/html` is answered with a page or a redirect; any other request is answered with the JSON document of contracts/rest-api.md.
13. **A missing plugin blocks a row only when the item kind itself cannot be resolved.** Other missing or older plugins are warnings, as the spec has them.
14. **Permitted source addresses are glob patterns**: without `://` a pattern is compared with the host, with `://` with the whole address. An empty list permits any `http` or `https` address.
15. **One `Messages.properties`** in `jenkins/promotion/` serves the whole feature, including the CLI commands and the bundle errors.
16. **T091 deviates from its wording.** The export, import, sources and trusted-controller forms belong to actions, not to `Describable` types, so Jenkins does not resolve `help-*.html` files beside them. Their guidance is given as field descriptions in the views' `.properties` files. `help-*.html` files exist for the fields of `PromotionConfiguration`, which is a `Descriptor`.
17. **`/manage/promotion` and the root action share the URL name `promotion`.** The root action hands a request that arrives through Manage Jenkins to `PromotionManagement`.
18. **Item kinds are XStream element names in escaped form**, so nested item classes resolve.
19. **Unit tests in `core` build bundles by hand** (`BundleTestKit`); the round trip through the real writer needs items and is covered by the integration tests in `test`.
20. **T092 result**: 500 jobs in nested folders were exported in about 3 s, staged and previewed in about 5 s and applied in about 51 s on the test machine, while 2066 dashboard requests were answered (slowest 1.2 s). The apply stays in the request thread; see research.md R11.
21. **T094 was carried out with the automated suites only.** The seven quickstart scenarios are exercised by the integration tests against one controller linked to itself. They were not repeated by hand on two separately running controllers.
