# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md names the test classes for each story (`core/src/test/java/jenkins/bundle/`, `test/src/test/java/jenkins/bundle/`), and research.md R20 sets the test approach. Each test task is written before the implementation it covers and must fail first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Citations**: A task that handles a constrained field cites it as `(data-model.md: Entity.field)`. The task does not restate the constraint.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Include exact file paths in descriptions

## Path Conventions

- Production code: `core/src/main/java/jenkins/bundle/` (plus `core/src/main/java/hudson/cli/` for CLI commands, following the existing command convention)
- Resources: `core/src/main/resources/jenkins/bundle/`
- Unit tests: `core/src/test/java/jenkins/bundle/`
- Integration tests (JenkinsRule): `test/src/test/java/jenkins/bundle/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create the package skeleton: `core/src/main/java/jenkins/bundle/package-info.java`, plus the directories `core/src/main/resources/jenkins/bundle/`, `core/src/test/java/jenkins/bundle/` and `test/src/test/java/jenkins/bundle/`
- [ ] T002 [P] Create `core/src/main/java/jenkins/bundle/Messages.java` (Localizer accessor, Jenkins convention) and `core/src/main/resources/jenkins/bundle/Messages.properties`; all later user-facing strings go here (research.md R23)
- [X] T003 Resolve the five open items in research.md ("Open items to confirm when building") by reading `core/src/main/java/hudson/model/AbstractItem.java` (updateByXml writes only config.xml), `core/src/main/java/hudson/util/Secret.java` (decrypt on plain text), `core/src/main/java/jenkins/model/identity/InstanceIdentityProvider.java` (RSA key size and fresh-install availability), and `core/src/main/java/hudson/model/Items.java` (move carries unknown files). Record each outcome under "Open items" in research.md. Item 4 (SameSite cookie) is recorded as unverified until HandoffTest runs.
- [X] T004 [P] Confirm the skeleton compiles with `mvn -pl core -am compile -Pquick-build` and record the result in specs/001-job-bundle-promotion/quickstart.md section 1

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared format, crypto, storage, settings, link and pull transport that every user story uses. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational (write first, must fail)

- [X] T005 [P] Write `core/src/test/java/jenkins/bundle/BundleFormatTest.java`: unsafe entry names (`..`, leading `/`, backslash) refused; a higher major `formatVersion` refused; item types other than job and folder refused (data-model.md: Bundle.formatVersion, Bundle Item.relativePath, Bundle Item.type)
- [X] T006 [P] Write `core/src/test/java/jenkins/bundle/BundleCryptoTest.java`: PBKDF2 + AES-GCM round trip; wrong passphrase fails authentication; changing the manifest's formatVersion or source fingerprint breaks decryption (AAD); RSA-OAEP wrap and unwrap to a target key (data-model.md: Bundle.kdf, Bundle.wrappedKey, Bundle.protection)
- [X] T007 [P] Write `core/src/test/java/jenkins/bundle/SecretHandlingTest.java` and `core/src/test/java/jenkins/bundle/ConfigDiffTest.java`: placeholder substitution; plain text that looks like `{...}` is not treated as a secret; the masked diff never contains a plaintext value (data-model.md: Bundle Item.configuration, Bundle Item.secretCount, Promotion History Entry.diff)
- [X] T008 [P] Write `core/src/test/java/jenkins/bundle/CredentialReferencesTest.java`: IDs are listed from `credentialsId` and `credentialId`, values are never listed, and an absent credentials plugin reports every ID as unknown (data-model.md: Bundle.credentialReferences)
- [X] T009 [P] Write `core/src/test/java/jenkins/bundle/RemoteSourceClientTest.java` against a `com.sun.net.httpserver` stub: redirects are followed; a non-Jenkins response returns the HTTP status and the first 2 KB; the signed request carries the required headers (data-model.md: Source Link.rootAddress, Source Link.sourceFingerprint)

### Implementation for Foundational

- [X] T010 [P] Implement `core/src/main/java/jenkins/bundle/BundleFormat.java`: ZIP entry names, manifest keys, format version 1, entry-path safety checks, item-type enum, and refusal of a higher major version (data-model.md: Bundle.formatVersion, Bundle Item.relativePath, Bundle Item.type)
- [X] T011 [P] Implement `core/src/main/java/jenkins/bundle/BundleManifest.java`: manifest model and JSON read and write for `manifest.json`. Fields: source address and fingerprint, exporter, export time, plugin versions, protection, kdf, wrappedKey, items, credential references. Reject `passphrase` without `kdf`, and `target-key` without `wrappedKey` (data-model.md: Bundle.source.address, Bundle.source.fingerprint, Bundle.exportedBy, Bundle.exportedAt, Bundle.pluginVersions, Bundle.protection, Bundle.kdf, Bundle.wrappedKey, Bundle.items, Bundle.credentialReferences)
- [X] T012 [P] Implement `core/src/main/java/jenkins/bundle/BundleCrypto.java`: PBKDF2WithHmacSHA256 key derivation; AES-256-GCM for `secrets.enc` in the layout nonce, ciphertext, tag, with the manifest's formatVersion and source fingerprint as AAD; RSA-OAEP (SHA-256, MGF1) wrap and unwrap of the content key for the target identity (data-model.md: Bundle.kdf, Bundle.wrappedKey, Bundle.protection, Bundle.formatVersion, Bundle.source.fingerprint)
- [X] T013 [P] Implement `core/src/main/java/jenkins/bundle/SecretHandling.java`: detect stored secrets with `Secret.ENCRYPTED_VALUE_PATTERN` and `Secret.decrypt` (research R6); replace each secret with a `{bundle-secret:<n>}` placeholder on export; re-protect each value with the target's `Secret` on import; never log a value (data-model.md: Bundle Item.configuration, Bundle Item.secretCount)
- [X] T014 [P] Implement `core/src/main/java/jenkins/bundle/ConfigDiff.java`: canonical comparison so equal means "unchanged" (research R8); a side-by-side diff in which every secret is replaced by the mask before diffing (data-model.md: Promotion History Entry.diff)
- [X] T015 [P] Implement `core/src/main/java/jenkins/bundle/CredentialReferences.java`: list credential IDs from `credentialsId` and `credentialId`; check presence through an optional `Credentials` ExtensionList lookup, never as a hard dependency (data-model.md: Bundle.credentialReferences)
- [X] T016 Implement `core/src/main/java/jenkins/bundle/BundleSettings.java` as a `GlobalConfiguration` for the maximum bundle size, staging retention and request expiry, stored in `$JENKINS_HOME/bundles/settings.xml` (data-model.md: Bundle Settings (instance-wide).maxBundleSizeBytes, Bundle Settings (instance-wide).stagingRetention, Bundle Settings (instance-wide).requestExpiry)
- [X] T017 [P] Create `core/src/main/resources/jenkins/bundle/BundleSettings/config.jelly` with the "Bundles" section for the three limits (the trusted-controller and metrics sections are added in later phases)
- [X] T018 [P] Implement `core/src/main/java/jenkins/bundle/FolderBundleSettings.java`: read and write `bundle-settings.xml` in the folder's root directory, holding the protected mark, the source links and the trusted-controller references (data-model.md: Protected Folder Mark.protected, Protected Folder Mark.protectedBy, Protected Folder Mark.protectedAt, Source Link.name)
- [X] T019 [P] Implement `core/src/main/java/jenkins/bundle/SourceLink.java`: link model with validation that the root address is HTTP or HTTPS (data-model.md: Source Link.name, Source Link.rootAddress, Source Link.sourceFingerprint, Source Link.sourcePublicKey, Source Link.status, Source Link.createdBy, Source Link.createdAt)
- [X] T020 [P] Implement `core/src/main/java/jenkins/bundle/TrustedController.java`: model for `$JENKINS_HOME/bundles/trusted-controllers.xml` (data-model.md: Trusted Controller.name, Trusted Controller.fingerprint, Trusted Controller.publicKey, Trusted Controller.acceptedBy, Trusted Controller.acceptedAt, Trusted Controller.removedAt)
- [X] T021 [P] Implement `core/src/main/java/jenkins/bundle/StagingStore.java`: create, read and delete `$JENKINS_HOME/bundles/staging/<id>/` directories holding the bundle, the parsed manifest and the computed preview. The retention cleanup comes in the Polish phase.
- [X] T022 Implement `core/src/main/java/jenkins/bundle/BundleExporter.java` (depends on T010, T013, T015, T016, T018, T021): walk the items the user can read with `Item.EXTENDED_READ` (a folder export includes only those items); write `items/` and `folders/` entries with placeholders; refuse before writing when the uncompressed total is over the maximum bundle size (FR-006, research R17) (data-model.md: Bundle.items, Bundle Item.relativePath, Bundle Item.type, Bundle Item.configuration, Bundle Item.secretCount, Bundle Settings (instance-wide).maxBundleSizeBytes)
- [X] T023 Implement `core/src/main/java/jenkins/bundle/BundleReader.java` (depends on T010, T011, T012): open a bundle with a bounded copy; validate every entry name; parse the manifest; check the passphrase by the GCM tag or the RSA unwrap; a wrong passphrase reports only that it is wrong, with no content beyond the manifest (data-model.md: Bundle.formatVersion, Bundle.protection)
- [X] T024 Implement `core/src/main/java/jenkins/bundle/BundleImporter.java` (depends on T013, T014, T023): compute the preview per item (action, masked diff, missing plugins, unknown credential IDs, unmatched labels, load error); a load error blocks apply; validate that every configuration loads before any write; snapshot prior `config.xml` bytes; `updateByXml` for updates (keeps build history, research R10); `createProjectFromXML` for creates; create missing folders on the path; restore every snapshot and delete created items on any failure (FR-011) (data-model.md: Bundle Item.relativePath, Bundle Item.type, Bundle Item.configuration, Bundle Item "Preview result" fields `action` and `loadError`)
- [X] T025 [P] Implement `core/src/main/java/jenkins/bundle/BundleAuditListener.java`: `ExtensionPoint` with `onEvent(BundleEvent)`, and a nested `BundleEvent` type for export, import, pull and approval (FR-031)
- [X] T026 [P] Implement `core/src/main/java/jenkins/bundle/BundleMetrics.java`: counters for exports, imports (created and updated), pulls and requests (opened, approved, expired); preview-to-apply duration samples with the median; persisted to `$JENKINS_HOME/bundles/metrics.xml` (FR-037, research R18)
- [X] T027 Implement `core/src/main/java/jenkins/bundle/RemoteSourceClient.java` (depends on T011, T012, T019): identity fetch that follows redirects and, for a non-Jenkins response, returns the HTTP status and the first 2 KB (FR-015); signed POST with `SHA256withRSA` over method, path, timestamp, body hash and the target fingerprint (research R12); outbound requests through `ProxyConfiguration.open` (data-model.md: Source Link.rootAddress, Source Link.sourceFingerprint)
- [X] T028 Implement `core/src/main/java/jenkins/bundle/SourceEndpoint.java` as an `UnprotectedRootAction` (depends on T020, T023): `GET /bundle-source/identity`; `POST /bundle-source/pull` verifying the signature, a timestamp within 5 minutes, the replay cache, and a trusted controller with a matching fingerprint that is not removed; refuse with 401 otherwise (FR-018) (data-model.md: Trusted Controller.fingerprint, Trusted Controller.publicKey, Trusted Controller.removedAt)
- [X] T029 [P] Implement `core/src/main/java/jenkins/bundle/BundleApiCrumbExclusion.java` as an `ApiCrumbExclusion` that exempts exactly `/bundle-source/pull` and `<folder>/bundle/stage` and no other bundle path (research R13)
- [X] T030 Create `core/src/main/java/jenkins/bundle/BundleActions.java` as a `TransientActionFactory` for `Item` and `ItemGroup` with an empty action set. Each story adds its own actions to this file.

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Promote a job from a linked dev controller to production (Priority: P1) 🎯 MVP

**Goal**: A release lead promotes one existing job from a linked source controller: browse the source tree, preview, apply in place. Build history and build number are kept, and secrets work without re-entry.

**Independent Test**: Seed a trusted link between two controllers (or a stub source in the test). Promote one existing job with a password parameter and an SCM secret. The preview shows "update" with masked values. After apply, the build number and history are unchanged, and the job's secrets work.

### Tests for User Story 1 (write first, must fail)

- [X] T031 [P] [US1] Write the US1 cases in `test/src/test/java/jenkins/bundle/BundleExportImportTest.java` (new file): promote-update keeps `nextBuildNumber` and build history; an identical item previews as "unchanged" and a second apply writes nothing (US1 scenarios 1 to 3, SC-002)

### Implementation for User Story 1

- [X] T032 [US1] Add `GET <folder>/bundle/promoteFrom?link=<name>` to `core/src/main/java/jenkins/bundle/BundleActions.java`: requires `Item.CREATE` on the folder; lists the source items through a signed "list" pull from `RemoteSourceClient`; refuses with a clear message when the link is not accepted on the source (data-model.md: Source Link.name)
- [X] T033 [US1] Create `core/src/main/resources/jenkins/bundle/PromoteFrom/index.jelly` with a tree view of the source's items, where the user selects jobs or folders
- [X] T034 [US1] Add `POST <folder>/bundle/promoteFrom/preview` to `core/src/main/java/jenkins/bundle/BundleActions.java`: pull the bundle with `target-key` protection (FR-019); unwrap the content key with the controller's identity key through `BundleCrypto`; stage it with `StagingStore`; build the preview with `BundleImporter`. No passphrase is asked.
- [X] T035 [US1] Add the preview rendering to `core/src/main/resources/jenkins/bundle/PromoteFrom/index.jelly`: each item as create, update or unchanged, a side-by-side diff with masked secrets, and warnings for missing plugins and unmatched labels
- [X] T036 [US1] Add `POST <folder>/bundle/promoteFrom/<stagingId>/apply` to `core/src/main/java/jenkins/bundle/BundleActions.java`: requires `Item.CREATE`; calls `BundleImporter` apply; the protected-folder branch is added in the US3 phase
- [X] T037 [US1] Record a promotion history entry in `core/src/main/java/jenkins/bundle/BundleImporter.java` for each created or updated item, in `promotion-history.xml` at the item root (FR-029) (data-model.md: Promotion History Entry.at, Promotion History Entry.importedBy, Promotion History Entry.source, Promotion History Entry.action, Promotion History Entry.manifestRef, Promotion History Entry.diff)
- [X] T038 [US1] Add `GET <item>/bundle/history` to `core/src/main/java/jenkins/bundle/BundleActions.java` (read on the item) and create `core/src/main/resources/jenkins/bundle/PromotionHistory/index.jelly` for the "Promotion history" page (FR-030) (data-model.md: Promotion History Entry.requestId, Promotion History Entry.requestedBy, Promotion History Entry.approvedBy)
- [X] T039 [US1] Fire `BundleAuditListener` events and update `BundleMetrics` for each import and each pull, in `core/src/main/java/jenkins/bundle/BundleImporter.java` and `core/src/main/java/jenkins/bundle/BundleActions.java` (FR-031, FR-037)
- [X] T040 [US1] Add a "Promote from…" action to folders in `core/src/main/java/jenkins/bundle/BundleActions.java`, shown only to users with `Item.CREATE` on the folder (FR-038)

**Checkpoint**: User Story 1 should be fully functional and testable independently.

---

## Phase 4: User Story 2 - Promote from the dev side with a browser handoff (Priority: P1)

**Goal**: A developer on controller A chooses "Promote to…" a linked controller B. The browser lands on B's preview with the bundle staged. Nothing is applied until a signed-in user on B presses Apply.

**Independent Test**: From a job on A with a link to B, use "Promote to…" B. The browser arrives on B's preview, the bundle is pre-loaded, and nothing is written on B until a signed-in user clicks Apply.

### Tests for User Story 2 (write first, must fail)

- [X] T041 [P] [US2] Write `test/src/test/java/jenkins/bundle/HandoffTest.java`: the stage endpoint creates a staged preview only and has no apply path; the token is single use; the token expires after five minutes; a token minted for another destination fingerprint is refused; a forged token is refused; the staged page requires sign-in before Apply (US2 scenarios 1 to 3, FR-021)

### Implementation for User Story 2

- [X] T042 [US2] Create `core/src/main/java/jenkins/bundle/HandoffService.java`: mint a one-time token on the source, bound to the signed-in user, the item list and the destination fingerprint, with a five-minute lifetime; verify and consume it on fetch (research R14)
- [X] T043 [US2] Add `POST <item>/bundle/promoteTo` to `core/src/main/java/jenkins/bundle/BundleActions.java` (requires `Item.EXTENDED_READ`): body `link`; mints the token and returns a page with an auto-submitting form that posts the source address and token to the target's `<folder>/bundle/stage`
- [X] T044 [P] [US2] Create `core/src/main/resources/jenkins/bundle/PromoteTo/index.jelly`: the list of linked controllers to choose from
- [X] T045 [US2] Add `POST /bundle-source/handoff/fetch` to `core/src/main/java/jenkins/bundle/SourceEndpoint.java`: body `token`; verify the token's signature, lifetime and destination fingerprint; return the bundle and consume the token (research R14)
- [X] T046 [US2] Add `POST <folder>/bundle/stage` to `core/src/main/java/jenkins/bundle/BundleActions.java`: form fields `sourceAddress` and `token`; verify the source identity against the `SourceLink` (data-model.md: Source Link.sourceFingerprint); fetch the bundle through `RemoteSourceClient`; stage a preview only; `303` to `<folder>/bundle/staged/<stagingId>`; no apply path (FR-021)
- [X] T047 [US2] Add `GET <folder>/bundle/staged/<stagingId>` and `POST <folder>/bundle/staged/<stagingId>/apply` to `core/src/main/java/jenkins/bundle/BundleActions.java`: sign-in is required; apply needs `Item.CREATE` on the folder and the crumb
- [X] T048 [US2] Create `core/src/main/resources/jenkins/bundle/Staged/index.jelly`: the preview page, with a sign-in redirect first and the Apply button after sign-in

**Checkpoint**: User Stories 1 and 2 should both work independently.

---

## Phase 5: User Story 3 - Protected folder requires a second approver (Priority: P1)

**Goal**: A folder owner marks a folder protected. Imports and promotions into it become promotion requests. A different user with change rights approves, and the change lands. Approval is bound to the previewed content.

**Independent Test**: Mark a folder protected. User A requests a promotion into it. Nothing is applied, the request is listed, A cannot approve it, and user B can approve it. After approval the change lands.

### Tests for User Story 3 (write first, must fail)

- [X] T049 [P] [US3] Write `core/src/test/java/jenkins/bundle/PromotionRequestTest.java`: transitions open to approved to applying to applied; approved to open when the source content changed; open or approved to expired; approver never equals requester (data-model.md: Promotion Request.state, Promotion Request.approver)
- [X] T050 [P] [US3] Write `test/src/test/java/jenkins/bundle/ProtectedFolderTest.java` with the US3 cases: a protected import creates a request holding source, items and preview and writes nothing; the requester cannot approve; a different user with `Item.CREATE` approves and the change lands with both users recorded; a source change after approval sends the request back to open; an unapproved request past expiry is expired (US3 scenarios 1 to 4, SC-005)

### Implementation for User Story 3

- [X] T051 [US3] Implement `core/src/main/java/jenkins/bundle/PromotionRequest.java`: the model and state machine from data-model.md; `expiresAt` is `createdAt` plus the request expiry setting (data-model.md: Promotion Request.id, Promotion Request.destinationFolder, Promotion Request.source, Promotion Request.items, Promotion Request.requester, Promotion Request.approver, Promotion Request.state, Promotion Request.preview, Promotion Request.approvedContentHash, Promotion Request.createdAt, Promotion Request.approvedAt, Promotion Request.appliedAt, Promotion Request.expiresAt, Promotion Request.failureReason, Bundle Settings (instance-wide).requestExpiry)
- [X] T052 [P] [US3] Implement `core/src/main/java/jenkins/bundle/PromotionRequestStore.java`: persist requests in `$JENKINS_HOME/bundles/requests/<id>/`; the id is random and URL-safe and does not change on refresh (data-model.md: Promotion Request.id)
- [X] T053 [US3] Implement `core/src/main/java/jenkins/bundle/PromotionService.java`: create a request instead of writing when the folder is protected (FR-022); approve with `Item.CREATE`, refusing the requester and recording approver and time (FR-024); apply with the re-checks of FR-028; compare the hash of the current content with `approvedContentHash` (SHA-256 over canonical item configurations, research R16), and on mismatch return the request to open with the new preview (FR-025); check expiry (FR-027); mark `failed` with a `failureReason` that holds no secret value when the source is unreachable
- [X] T054 [US3] Route the protected-folder branch in `core/src/main/java/jenkins/bundle/BundleActions.java` (import preview apply, promoteFrom apply, staged apply) to `PromotionService` when `FolderBundleSettings` marks the folder protected (FR-022) (data-model.md: Protected Folder Mark.protected)
- [X] T055 [US3] Add `POST <folder>/bundle/protected` to `core/src/main/java/jenkins/bundle/BundleActions.java` (requires `Item.CONFIGURE`) to set the protected mark through `FolderBundleSettings` (FR-032) (data-model.md: Protected Folder Mark.protected, Protected Folder Mark.protectedBy, Protected Folder Mark.protectedAt)
- [X] T056 [US3] Add `GET <folder>/bundle/requests`, `GET <folder>/bundle/requests/<id>`, `POST .../approve` and `POST .../apply` to `core/src/main/java/jenkins/bundle/BundleActions.java`, with the status codes in contracts/http-api.md (200, 403, 409, 410, 502)
- [X] T057 [US3] Create `core/src/main/resources/jenkins/bundle/PromotionRequests/index.jelly`: the request list, the detail page with the preview shown at request time, and the Approve and Apply buttons
- [X] T058 [US3] Record `requestId`, `requestedBy` and `approvedBy` in the promotion history entry when a request is applied, in `core/src/main/java/jenkins/bundle/PromotionService.java` (FR-029) (data-model.md: Promotion History Entry.requestId, Promotion History Entry.requestedBy, Promotion History Entry.approvedBy)
- [X] T059 [US3] Add the request subcommands `requests`, `request-approve` and `request-apply` as CLICommand subclasses in `core/src/main/java/hudson/cli/` (per contracts/cli.md; `request-refresh` comes in the US7 phase)

**Checkpoint**: User Stories 1, 2 and 3 are each functional and testable.

---

## Phase 6: User Story 4 - Try a job in a sandbox with its secrets (Priority: P2)

**Goal**: A developer exports a job as a passphrase-protected bundle and imports it into a sandbox folder. Secrets work after one passphrase entry. A wrong passphrase is refused before anything is written.

**Independent Test**: Export a job with secrets from A with a passphrase. Import the file into a sandbox folder on B with the same passphrase. The job exists on B with working secrets. A wrong passphrase is rejected before any write.

### Tests for User Story 4 (write first, must fail)

- [X] T060 [P] [US4] Add the US4 cases to `test/src/test/java/jenkins/bundle/BundleExportImportTest.java`: the exported bundle has no plaintext secret; a wrong passphrase fails before any item is written; the correct passphrase imports with working secrets (US4 scenarios 1 to 3, SC-004)
- [X] T061 [P] [US4] Write `test/src/test/java/jenkins/bundle/BundlePermissionTest.java` with the export and import cases: export needs `Item.EXTENDED_READ`; a folder export includes only readable items; import needs `Item.CREATE` and grants nothing more (FR-002, FR-032)

### Implementation for User Story 4

- [X] T062 [US4] Add `GET` and `POST <item>/bundle/export` and `POST <item>/bundle/api/export` to `core/src/main/java/jenkins/bundle/BundleActions.java`: the passphrase and confirmation come in the body, never the URL; `400` for empty or mismatched passphrases; `413` over the limit; `200` as a ZIP attachment (FR-002, FR-003, FR-006)
- [X] T063 [P] [US4] Create `core/src/main/resources/jenkins/bundle/ExportBundle/index.jelly` for the export form
- [X] T064 [US4] Add `GET <folder>/bundle/import` and `POST <folder>/bundle/import/preview` to `core/src/main/java/jenkins/bundle/BundleActions.java`: multipart `bundle` and `passphrase`; a bounded copy that stops at the limit plus one byte and refuses with `413` naming the limit (research R17); stage, then `303` to the preview (data-model.md: Bundle Settings (instance-wide).maxBundleSizeBytes)
- [X] T065 [US4] Add `GET <folder>/bundle/import/<stagingId>` and `POST <folder>/bundle/import/<stagingId>/apply` to `core/src/main/java/jenkins/bundle/BundleActions.java` (staging owner and `Item.CREATE`)
- [X] T066 [P] [US4] Create `core/src/main/resources/jenkins/bundle/ImportBundle/index.jelly` for upload, passphrase, preview and Apply. Move the preview rendering out of `PromoteFrom/index.jelly` into a shared fragment so both pages use it.
- [X] T067 [US4] Add "Export bundle" to every job and folder, and "Import bundle" to every folder and to the root for administrators, in `core/src/main/java/jenkins/bundle/BundleActions.java` (FR-002, FR-007)
- [X] T068 [US4] Implement the CLI commands `export-bundle`, `inspect-bundle` and `import-bundle` as CLICommand subclasses in `core/src/main/java/hudson/cli/` (ExportBundleCommand.java, InspectBundleCommand.java, ImportBundleCommand.java). Read the passphrase only from `--passphrase-stdin` or `--passphrase-file`, and refuse it as an argument. Exit codes as in contracts/cli.md.
- [X] T069 [US4] Re-protect secrets on import with the target's own `Secret` encryption and discard the passphrase after use, in `core/src/main/java/jenkins/bundle/BundleImporter.java` and `core/src/main/java/jenkins/bundle/SecretHandling.java` (FR-012)
- [X] T070 [US4] Fill the manifest's `credentialReferences` in `core/src/main/java/jenkins/bundle/BundleExporter.java`, and list unknown credential IDs in the preview from `core/src/main/java/jenkins/bundle/BundleImporter.java` (FR-005) (data-model.md: Bundle.credentialReferences)

**Checkpoint**: Manual export and import work end to end on a single controller.

---

## Phase 7: User Story 5 - Move a whole team folder (Priority: P2)

**Goal**: An administrator exports a folder tree of hundreds of items with nested folders and imports it into a new controller, creating every folder and job at its relative path.

**Independent Test**: Export a folder with at least 300 jobs and three nesting levels. Import it into an empty folder on another controller. Every item exists at the same relative path, and the preview lists all of them as "create".

### Tests for User Story 5 (write first, must fail)

- [X] T071 [P] [US5] Add the US5 cases to `test/src/test/java/jenkins/bundle/BundleExportImportTest.java`: a 300-item, three-level tree round-trips into an empty folder with every item as "create" at the same path; an oversize bundle is refused up front with the limit named; build history of existing target items is untouched (US5 scenarios 1 to 3, SC-007)

### Implementation for User Story 5

- [X] T072 [US5] Extend `core/src/main/java/jenkins/bundle/BundleExporter.java` to recurse nested folders, write a `folders/<path>/config.xml` for each folder, and stream items one at a time so memory does not grow with item count (plan.md performance goals)
- [X] T073 [US5] Extend `core/src/main/java/jenkins/bundle/BundleImporter.java` to create missing folders on the destination path and nested folders, list them as "create" in the preview, and apply the whole tree all-or-nothing (spec Assumptions, "Folder creation")
- [X] T074 [US5] Pass folder subtrees through the folder export and import actions in `core/src/main/java/jenkins/bundle/BundleActions.java`, and refuse an oversize folder export before any content is returned (FR-006)

**Checkpoint**: Folder-tree moves work at 300-item scale.

---

## Phase 8: User Story 6 - Scripted release with an API token (Priority: P2)

**Goal**: A release tool imports a bundle with an automation user's API token, with apply in one call. The same permissions as the UI apply, and the history names the token's user.

**Independent Test**: Call the API import with `apply` set, using a token of a user with `Item.CREATE` on the destination and no other rights. The item changes, and its history names that user.

### Tests for User Story 6 (write first, must fail)

- [X] T075 [P] [US6] Add the token cases to `test/src/test/java/jenkins/bundle/BundlePermissionTest.java`: a token with `Item.CREATE` applies; a token without it gets `403` and nothing is written; the history `importedBy` names the token's user (FR-034, US6 scenarios 1 and 2)
- [X] T076 [P] [US6] Add the protected case to `test/src/test/java/jenkins/bundle/ProtectedFolderTest.java`: an API import with apply into a protected folder returns `202` with the request id and applies nothing (US6 scenario 3)

### Implementation for User Story 6

- [X] T077 [US6] Add `POST <folder>/bundle/api/import` to `core/src/main/java/jenkins/bundle/BundleActions.java`: multipart `bundle`, `passphrase` and `apply`; one call previews and applies; the JSON response follows contracts/http-api.md; statuses 200, 202, 400, 403, 409, 413 and 422
- [X] T078 [US6] Extend `core/src/main/java/hudson/cli/ImportBundleCommand.java` with `--apply` and `--json`, and exit code 3 when a protected folder turns the apply into a request (contracts/cli.md)

**Checkpoint**: Scripted releases work with the same permissions as the UI.

---

## Phase 9: User Story 8 - Link a source controller once (Priority: P2)

**Goal**: A folder owner adds a source controller by name and URL, checks its fingerprint, and the source administrator accepts the link once. After that the owner can promote without an administrator.

**Independent Test**: Add a source to a folder, confirm the fingerprint matches the source, accept it on the source, then promote an item with no administrator action on the target.

*Note: US1 to US3 need the link and pull transport from Phase 2. This phase adds the UI and admin steps that create and accept links.*

### Tests for User Story 8 (write first, must fail)

- [X] T079 [P] [US8] Write `test/src/test/java/jenkins/bundle/SourceEndpointTest.java`: unsigned, stale (over 5 minutes), replayed, untrusted and removed pulls each get `401`; a pull over a link not yet accepted is refused and returns nothing (FR-018, US8 scenarios 4 and 5)

### Implementation for User Story 8

- [X] T080 [US8] Add `POST <folder>/bundle/links` to `core/src/main/java/jenkins/bundle/BundleActions.java` (requires `Item.CONFIGURE`): body `name` and `rootAddress`; fetch the identity through `RemoteSourceClient`; show the source fingerprint and the target's fingerprint; on failure show the HTTP status and the first 2 KB; on success create the link as pending (FR-014 to FR-016, US8 scenarios 1 to 3) (data-model.md: Source Link.name, Source Link.rootAddress, Source Link.sourceFingerprint, Source Link.status, Source Link.createdBy, Source Link.createdAt)
- [X] T081 [US8] Add `POST <folder>/bundle/links/<name>/test` and `POST <folder>/bundle/links/<name>/remove` to `core/src/main/java/jenkins/bundle/BundleActions.java` (requires `Item.CONFIGURE`) (FR-014)
- [X] T082 [P] [US8] Create `core/src/main/resources/jenkins/bundle/Links/index.jelly` with the add-link form (name, URL, both fingerprints), the link list and the Test and Remove buttons
- [X] T083 [US8] Add `POST /bundle-admin/trust` and `POST /bundle-admin/trust/<fingerprint>/remove` to `core/src/main/java/jenkins/bundle/BundleSettings.java` (requires Administer on this controller). Accept shows the trust scope in plain terms before it is confirmed (spec Assumptions). Write the `TrustedController` record with `acceptedBy` and `acceptedAt` (FR-033) (data-model.md: Trusted Controller.name, Trusted Controller.fingerprint, Trusted Controller.publicKey, Trusted Controller.acceptedBy, Trusted Controller.acceptedAt, Trusted Controller.removedAt)
- [X] T084 [US8] Add a "Trusted controllers" section to `core/src/main/resources/jenkins/bundle/BundleSettings/config.jelly` listing accepted and removed controllers with the accept and remove actions
- [X] T085 [US8] Add `link-add`, `link-test` and `link-remove` as CLICommand subclasses in `core/src/main/java/hudson/cli/` (LinkAddCommand.java, LinkTestCommand.java, LinkRemoveCommand.java), per contracts/cli.md
- [X] T086 [US8] Add an "Add source" action to folders in `core/src/main/java/jenkins/bundle/BundleActions.java`, shown only to users with `Item.CONFIGURE` on the folder

**Checkpoint**: Linked controllers can be set up and accepted without administrator action on the target.

---

## Phase 10: User Story 7 - Refresh a pending request after a source fix (Priority: P3)

**Goal**: The requester of an open request fixes the job on the source and presses "Refresh preview". The request shows the new content, and its id and state are unchanged.

**Independent Test**: Open a request for a linked job. Change the job on the source. Press Refresh preview. The preview shows the new content and the request id is unchanged.

### Tests for User Story 7 (write first, must fail)

- [X] T087 [P] [US7] Add the refresh cases to `test/src/test/java/jenkins/bundle/ProtectedFolderTest.java`: the requester's refresh re-reads from the source and keeps the id and state; any other user's refresh is refused (US7 scenarios 1 and 2)

### Implementation for User Story 7

- [X] T088 [US7] Add `POST <folder>/bundle/requests/<id>/refresh` to `core/src/main/java/jenkins/bundle/BundleActions.java` (requester only). Implement the refresh in `core/src/main/java/jenkins/bundle/PromotionService.java`: re-read the items from the source through `RemoteSourceClient` and replace the preview, keeping the id and the state (data-model.md: Promotion Request.id, Promotion Request.state)
- [X] T089 [US7] Add a "Refresh preview" button, shown only to the requester, to `core/src/main/resources/jenkins/bundle/PromotionRequests/index.jelly`
- [X] T090 [US7] Add the `request-refresh` CLICommand in `core/src/main/java/hudson/cli/RequestRefreshCommand.java` (contracts/cli.md)

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention, documentation, metrics display, static checks and final validation

- [X] T091 Add an hourly `PeriodicWork` to `core/src/main/java/jenkins/bundle/StagingStore.java` that deletes staging data after apply, failure or the retention period, whichever is first (FR-036, research R11), and marks requests past expiry as `expired` (research R16) (data-model.md: Bundle Settings (instance-wide).stagingRetention, Bundle Settings (instance-wide).requestExpiry)
- [X] T092 [P] Write `test/src/test/java/jenkins/bundle/RetentionTest.java`: staging is removed after apply and after the retention period; an unapproved request expires and cannot be applied (FR-036, FR-027)
- [X] T093 [P] Create the in-app help `core/src/main/resources/jenkins/bundle/help-format.html` describing the bundle format and how secrets are protected, so operations staff can inspect bundles with their own tools (FR-004, contracts/bundle-format.md), plus `help-*.html` files for the other bundle actions
- [X] T094 Add a metrics section (exports, imports, pulls, requests opened, approved and expired, and the median preview-to-apply time) to `core/src/main/resources/jenkins/bundle/BundleSettings/config.jelly` (FR-037)
- [X] T095 Add `@since` tags to every new public type in `core/src/main/java/jenkins/bundle/` and `core/src/main/java/hudson/cli/`, then run `update-since-todo.py` (research R23)
- [X] T096 Run `mvn spotless:check` and the SpotBugs check on `core/src/main/java/jenkins/bundle/`, and fix every finding in the new package
- [X] T097 [P] Audit SC-004: grep the new package, the Jelly views and the tests for any path that could log, render or store a plaintext secret, including errors, previews, history and audit events, and fix any it finds
- [X] T098 Run the unit tests (`mvn -pl core test -Dtest='jenkins.bundle.*Test'`) and the integration tests (`mvn -pl test test -Dtest='jenkins.bundle.*Test'`) from quickstart.md section 1, and record the results in specs/001-job-bundle-promotion/quickstart.md
- [ ] T099 Run the single-controller steps of quickstart.md (sections 3, 4, 5, 10 and 12) on a `hpi:run` instance; record the two-controller steps (6 to 9, 11) as manual checks to be done in the design-partner trials

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phases 3 to 10)**: All depend on Foundational. The P1 stories (US1, US2, US3) come first, then P2 (US4, US5, US6, US8), then P3 (US7).
- **Polish (Phase 11)**: Depends on the user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. Its independent test uses a seeded trusted link. The link UI comes in US8, but the model and pull transport are in Foundational.
- **User Story 2 (P1)**: Starts after Foundational. Uses the link records and the stage path. Its end-to-end run needs a link, so it is best run after US8.
- **User Story 3 (P1)**: Starts after Foundational. Its request apply reuses the apply path from US1 (T036) and US4 (T065). Its refresh is US7.
- **User Story 4 (P2)**: Starts after Foundational. Independent of the other stories.
- **User Story 5 (P2)**: Builds on the export and import of US4 (T062 to T065).
- **User Story 6 (P2)**: Builds on the import of US4, and on the protected routing of US3 (T054).
- **User Story 8 (P2)**: Starts after Foundational. Its UI and admin steps are needed for the end-to-end runs of US1 to US3.
- **User Story 7 (P3)**: Builds on the requests of US3 (T051 to T053, T056).

### Within Each User Story

- Tests are written first and must fail before implementation
- Models before services; services before endpoints; endpoints before UI views
- The story is complete before the next priority starts

### Parallel Opportunities

- Setup: T002 and T004 can run in parallel with each other
- Foundational tests T005 to T009 can run in parallel, then the implementations T010 to T015, T018 to T021, T025, T026 and T029 can run in parallel where marked [P]
- Within each story, tests marked [P] can run in parallel, and [P] views can be written alongside endpoints
- Different user stories can be worked on in parallel by different developers once Foundational is done, with the caveat that all of them edit `BundleActions.java` and must merge carefully

---

## Parallel Example: Foundational

```bash
# Launch the foundational tests together:
Task: "BundleFormatTest in core/src/test/java/jenkins/bundle/BundleFormatTest.java"
Task: "BundleCryptoTest in core/src/test/java/jenkins/bundle/BundleCryptoTest.java"
Task: "SecretHandlingTest and ConfigDiffTest in core/src/test/java/jenkins/bundle/"
Task: "CredentialReferencesTest in core/src/test/java/jenkins/bundle/CredentialReferencesTest.java"
Task: "RemoteSourceClientTest in core/src/test/java/jenkins/bundle/RemoteSourceClientTest.java"

# Launch the independent model classes together:
Task: "BundleFormat.java in core/src/main/java/jenkins/bundle/BundleFormat.java"
Task: "BundleManifest.java in core/src/main/java/jenkins/bundle/BundleManifest.java"
Task: "BundleCrypto.java in core/src/main/java/jenkins/bundle/BundleCrypto.java"
Task: "SourceLink.java in core/src/main/java/jenkins/bundle/SourceLink.java"
Task: "TrustedController.java in core/src/main/java/jenkins/bundle/TrustedController.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL: blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: promote one existing job in place from a seeded trusted link. Confirm the build number and history are unchanged and no secret is plaintext.
5. Demo or deploy if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. Add User Story 1: test independently. This is the MVP.
3. Add User Story 2 and User Story 3: the P1 flows
4. Add User Story 4, 5, 6 and 8: the P2 flows
5. Add User Story 7 and Polish: the P3 flow and release readiness

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps the task to a user story for traceability
- Each user story can be completed and tested on its own, given the Foundational phase
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Decisions made while generating these tasks (no one was available to confirm them):
  - **Tests included**: plan.md and research.md R20 name the test classes and approach for each story, so test tasks are generated. The spec does not ask for TDD explicitly.
  - **Foundational scope**: the shared engine (format, crypto, exporter, reader, importer, link model and pull transport) is placed in Foundational, because every story uses it. This keeps the story phases independently testable.
  - **Files not named in plan.md**: `Messages.java`, the `help-format.html` page, the `Links/index.jelly` view, the `ImportBundle` preview fragment, and the CLI commands under `core/src/main/java/hudson/cli/` (the existing convention for CLI commands in this repo). These follow Jenkins conventions and are noted here so reviewers can redirect them.
  - **Trusted-controller admin** is placed in `BundleSettings.java` and its config view, not a separate admin class, to keep the class count close to plan.md.
- Avoid: vague tasks, the same file edited in parallel, and cross-story dependencies that break independence
