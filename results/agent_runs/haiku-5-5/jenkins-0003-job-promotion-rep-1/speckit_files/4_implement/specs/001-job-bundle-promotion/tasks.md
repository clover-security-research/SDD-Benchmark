# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (bundle-format.md, cli.md, controller-protocol.md, http-api.md), quickstart.md

**Tests**: Included. The spec's per-story *Independent Test* criteria and the plan's Testing section (JUnit 5 tests under `core/src/test/java/jenkins/bundle/` and `core/src/test/java/hudson/cli/`) call for them. The decision is recorded in the Notes at the end of this file.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Repository**: Jenkins core (`2.591-SNAPSHOT`). All paths are relative to the repository root. Shorthand used below:
- `CORE_MAIN` = `core/src/main/java/jenkins/bundle/`
- `CORE_TEST` = `core/src/test/java/jenkins/bundle/`
- `CLI` = `core/src/main/java/hudson/cli/`
- `VIEWS` = `core/src/main/resources/jenkins/bundle/`

**Citations**: Where a task implements a field or rule that `data-model.md` defines, the task cites it as `(data-model.md \`Entity.field\`)`. Constraints are not restated in the task text; the canonical definition in `data-model.md` governs.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and build baseline

- [X] T001 Create the package skeleton with a Javadoc-only `CORE_MAIN` `package-info.java` (`core/src/main/java/jenkins/bundle/package-info.java`) and the test package directory `core/src/test/java/jenkins/bundle/`
- [X] T002 [P] Create the localized message bundle `core/src/main/java/jenkins/bundle/Messages.java` with `core/src/main/resources/jenkins/bundle/Messages.properties` (strings are added by each later task)
- [X] T003 [P] Record the build baseline before changes: `mvn -pl core -am compile spotless:check checkstyle:check` (plan.md, Constitution Check table). Note any pre-existing failures in the PR description

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Format, crypto, reader and writer, identity and configuration. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create `CORE_MAIN/BundleFormat.java` with the entry names (`manifest.json`, `secrets/verifier.bin`, `secrets/<n>.bin`, `items/<path>/config.xml`), the verifier plaintext `JenkinsBundle-v1`, the placeholder syntax `{bundle-secret:n}` and the format version constant `1` (contracts/bundle-format.md, Container, Secrets, Items: placeholder syntax, Versioning)
- [X] T005 [P] Create `CORE_MAIN/BundleManifest.java` as the JSON model of `manifest.json`: `items` as a list of path and type pairs (data-model.md `Manifest.items`), `kdf` present only for passphrase bundles (data-model.md `Manifest.kdf`), and `encryption` with `mode` and `wrappedKey` where `wrappedKey` is used only for pull bundles (data-model.md `Manifest.encryption`). Unknown keys are ignored on read (contracts/bundle-format.md, manifest.json)
- [X] T006 [P] Create `CORE_MAIN/BundleCrypto.java`: PBKDF2-HMAC-SHA256 with 600 000 iterations and a 16-byte salt for a 256-bit key (research.md R3); AES-256-GCM with a 12-byte random nonce and 16-byte tag per secret, stored as `nonce || ciphertext || tag` (data-model.md `BundleSecret.ciphertext`); the verifier entry; RSA-OAEP with SHA-256 and MGF1-SHA-256 for wrapping and unwrapping the content key of pull bundles (contracts/controller-protocol.md, Secret handling in pulls)
- [X] T007 [P] Create `CORE_MAIN/BundleSecretSink.java`: a thread-local sink, empty outside bundle export and import. On export it records each plaintext secret under a contiguous index and returns the placeholder `{bundle-secret:n}`. On import it maps a placeholder to its decrypted value (research.md R4; data-model.md `BundleSecret.index`)
- [X] T008 Modify `core/src/main/java/hudson/util/Secret.java` so that `ConverterImpl` consults `CORE_MAIN/BundleSecretSink.java` only when a sink is set. Outside bundle operations the converter behaves exactly as before (research.md R4; plan.md, Structure Decision). Depends on T007
- [X] T009 [P] Add `core/src/test/java/hudson/util/SecretBundleSinkTest.java`: the converter is unchanged when no sink is set; with a sink, a secret is replaced by a placeholder on export and restored on import (research.md R4 requires its own tests)
- [X] T010 [P] Create `CORE_MAIN/BundleWriter.java`: a streaming ZIP writer that writes each entry as it is produced, enforces the entry-name rules of contracts/bundle-format.md (Container, Rules), and counts bytes written (research.md R2, R11)
- [X] T011 [P] Create `CORE_MAIN/BundleReader.java`: a validated ZIP reader that also holds the nested `Item` value (path, type, configXml). It enforces zip-slip rules (no absolute paths, no `..`, no backslashes, unique names) and counts bytes while reading, aborting at the configured maximum and stating the limit in the error. It refuses a `formatVersion` above 1 and states the supported version (data-model.md `Bundle.formatVersion`, `Bundle.sizeBytes`). It checks `BundleItem.path` (relative, `/`-separated, unique) and `BundleItem.type` (`job` or `folder`) and `BundleItem.configXml`. It refuses truncated or corrupted archives with `bad-bundle`. It decrypts the verifier entry before any item is read and refuses a wrong passphrase with `bad-passphrase` (FR-011). It checks that every placeholder index in an item exists in `secrets/` (data-model.md `Bundle` validation; contracts/bundle-format.md, Items)
- [X] T012 [P] Create `CORE_MAIN/ControllerIdentity.java`: the fingerprint `SHA256:` followed by colon-separated uppercase hex of SHA-256 over the DER public key, and the PEM public key, both taken from `jenkins.model.identity.InstanceIdentityProvider`. Also defines the protocol identifier `jenkins-bundle/1` (contracts/controller-protocol.md, Identity; data-model.md `Manifest.sourceFingerprint`)
- [X] T013 [P] Create `CORE_MAIN/BundleConfiguration.java` as a `GlobalConfiguration` with three positive-valued settings: `maxBundleBytes` (default 209715200), `stagingRetention` (default 24 hours) and `requestExpiry` (default 7 days) (contracts/http-api.md, Administration; spec FR-046). Its values are the limits that data-model.md `Bundle.sizeBytes` and `PromotionRequest.expiresAt` refer to
- [X] T014 [P] Add `core/src/test/java/jenkins/bundle/BundleCryptoTest.java`: PBKDF2 and AES-GCM round trip; a wrong passphrase fails the verifier; the RSA-OAEP wrap and unwrap of a content key round trips; tampered ciphertext fails authentication (plan.md Testing)
- [X] T015 [P] Add `core/src/test/java/jenkins/bundle/BundleReaderTest.java`: zip-slip entries, duplicate entries, size over the limit, truncated archive, `formatVersion` 2, placeholder index with no secret entry, and a wrong passphrase. Each case must be refused before any item is read (plan.md Testing; contracts/bundle-format.md)

**Checkpoint**: Foundation ready. Bundle format, crypto, reader and writer, identity and configuration exist. User story implementation can now begin.

---

## Phase 3: User Story 1 - Export and import a bundle with secrets, after previewing it (Priority: P1) 🎯 MVP

**Goal**: A user exports a job or folder as a passphrase-protected bundle. Another user imports it into a folder after a preview that lists create, update or unchanged per item, shows masked secret values and lists warnings. Nothing changes until Apply is confirmed.

**Independent Test**: Export a job with a password parameter default and an SCM password from a controller. Import it into a folder on another controller using the passphrase. Verify that the preview showed the right create/update status with masked secrets, that nothing changed before Apply, and that after Apply the configuration matches and the secret values work without re-entry.

### Tests for User Story 1 ⚠️

> **NOTE**: Write these tests alongside the implementation. Each must fail before its implementation task is complete.

- [X] T016 [P] [US1] Add `CORE_TEST/BundleExporterTest.java`: no plaintext secret appears in the output; secret values are replaced by placeholders; a passphrase shorter than 12 characters is refused; the passphrase is not stored (contracts/http-api.md, Export; spec Assumptions)
- [X] T017 [P] [US1] Add `CORE_TEST/BundlePreviewerTest.java`: each row is create, update or unchanged (data-model.md `PreviewRow.action`); secret values in `PreviewRow.diff` are `********` on both sides; warnings are produced with the kinds in data-model.md `PreviewWarning.kind`; the preview writes nothing to the target (FR-010, SC-004)
- [X] T018 [P] [US1] Add `CORE_TEST/BundleApplierTest.java`: a create applies the configuration; an injected failure on the second item restores the first and deletes what was created (FR-016); a changed target `config.xml` hash returns `preview-stale` with nothing changed (FR-017; data-model.md `Preview.observedHashes`)
- [X] T019 [P] [US1] Add `core/src/test/java/hudson/cli/BundleCommandsTest.java` for `export-bundle` and `import-bundle` without `-apply`: exit codes 0, 1 and 2 (contracts/cli.md); the passphrase is read from file or stdin and never from an argument

### Implementation for User Story 1

- [X] T020 [P] [US1] Create `CORE_MAIN/BundleExporter.java`. It walks only items the user can read (`Item.EXTENDED_READ`), omits the rest and writes parents before children (data-model.md `Bundle.items`; FR-003). It serializes each configuration through `Items.XSTREAM2` with `BundleSecretSink` active, streams entries through `BundleWriter`, and writes the manifest last with `sourceAddress`, `sourceFingerprint` (via `ControllerIdentity`), `exportedBy`, `exportedAt` in UTC and `pluginVersions` taken from `plugin="name@version"` attributes (data-model.md `Manifest.sourceAddress`, `Manifest.sourceFingerprint`, `Manifest.exportedAt`, `Manifest.pluginVersions`; FR-001, FR-002)
- [X] T021 [P] [US1] Create `CORE_MAIN/BundleReferenceChecker.java`. It is the `ExtensionPoint` for missing-reference checks (R12), annotated `@Restricted(Beta.class)`, and contains a core implementation that reports `missingPlugin`, `pluginVersion` and `labelNoNode` (data-model.md `PreviewWarning.kind`, `PreviewWarning.path`, `PreviewWarning.detail`). Warnings never block (FR-019). The missing-credential kind is contributed by other plugins (research.md R12)
- [X] T022 [P] [US1] Create `CORE_MAIN/PreviewStore.java`. It stages each preview under `$JENKINS_HOME/promotion/staging/<previewId>/` holding the parsed bundle, the item list and the `observedHashes` of target `config.xml` files. `previewId` is a random URL-safe value and the record expires after `stagingRetention` (data-model.md `Preview.previewId`, `Preview.targetFolder`, `Preview.rows`, `Preview.warnings`, `Preview.protectedTarget`, `Preview.observedHashes`; research.md R5)
- [X] T023 [US1] Create `CORE_MAIN/BundlePreviewer.java`. It parses a bundle, computes one `PreviewRow` per item with `action` (create, update or unchanged) and a side-by-side `diff` in which secret values appear as `********`, collects warnings from `BundleReferenceChecker`, and stages the result through `PreviewStore`. It performs no writes to the target (data-model.md `PreviewRow.path`, `PreviewRow.action`, `PreviewRow.diff`; FR-009, FR-010). Depends on T021, T022
- [X] T024 [US1] Create `CORE_MAIN/BundleApplier.java`. It re-checks permission per row (`Item.CREATE` for create rows, `Item.CONFIGURE` for update rows), recomputes SHA-256 hashes of target `config.xml` files and returns `409 preview-stale` on any mismatch (FR-017). It takes per-item locks in sorted order (research.md R6), records the prior state of every item, and writes creates through `ItemGroupMixIn.createProjectFromXML`. It re-protects secret values for the target with `Secret.fromString` (FR-012). On any failure it restores every prior state and deletes items created by the apply (FR-016). Depends on T022, T023
- [X] T025 [P] [US1] Create `CORE_MAIN/PromotionHistoryStore.java`. It appends one entry per created or updated item to `promotion-history.xml` in the item's root directory. Each entry records `user`, `sourceKind` (`upload` or `link`), `sourceRef`, `manifestSummary`, `differences`, `approver` (when present), `time` and `action` (`create` or `update`). Reads are limited to users with `Item.READ` on the item (data-model.md `PromotionHistoryEntry.action`, `PromotionHistoryEntry.sourceKind`, `PromotionHistoryEntry.user`, `PromotionHistoryEntry.approver`; FR-042, FR-043)
- [X] T026 [US1] Make `BundleApplier` append history through `PromotionHistoryStore` after a successful write and release its locks in all cases. Depends on T024, T025
- [X] T027 [P] [US1] Create `CORE_MAIN/BundleAction.java` as a `TransientActionFactory` for item groups and the root. It shows the **Export bundle** and **Import bundle** actions only to users who hold the permissions in FR-031 (FR-047)
- [X] T028 [US1] Add the export route `doExport` to `BundleAction` for `POST /{item}/bundle/export` and `POST /bundle/export`. The passphrase and its confirmation must be at least 12 characters and equal (contracts/http-api.md, Export). The route streams `application/zip` with `Content-Disposition` as in the contract, and returns 403 without `Item.EXTENDED_READ` on the root. `recursive` defaults to `true` for folders. Depends on T020, T027
- [X] T029 [US1] Add `doPreview` to `BundleAction` for `POST /{item-or-root}/bundle/preview` (multipart `bundle` and `passphrase`). It returns `201` with `Location` and the preview JSON, `400` with `bad-passphrase` or `bad-bundle`, and `413` with `too-large`. Rows the user cannot act on are marked `forbidden` (contracts/http-api.md, Preview). Also add `doPreviewGet` for `GET /{target}/bundle/previews/{previewId}`, visible to the creator or to users with the permissions in the rows. Depends on T023, T027
- [X] T030 [US1] Add `doApply` to `BundleAction` for `POST /{target}/bundle/previews/{previewId}/apply`. It requires a crumb, re-checks permissions, returns `200` with `created`, `updated` and `unchanged`, `409 preview-stale` with the changed paths, and `500` with `rolledBack` and the failing path (contracts/http-api.md, Apply). Depends on T024, T029
- [X] T031 [P] [US1] Create the Jelly views `VIEWS/BundleAction/export.jelly`, `VIEWS/BundleAction/import.jelly` and `VIEWS/BundleAction/preview.jelly`. The preview shows one row per item with its action, the side-by-side diff with masked secrets, the warnings, and an **Apply** button only for rows the user may apply
- [X] T032 [US1] Create `CLI/ExportBundleCommand.java` (`export-bundle [-recursive] [-passphrase-file PATH] ITEM`). The bundle goes to stdout and diagnostics to stderr. The passphrase comes from the file or from stdin without echo. Exit codes are 0, 1, 2 and 3 (contracts/cli.md). Depends on T020
- [X] T033 [US1] Create `CLI/ImportBundleCommand.java` (`import-bundle [-passphrase-file PATH] TARGET_FOLDER`, without `-apply` for now). It prints the preview JSON to stdout and changes nothing. Exit codes 0, 1 and 2 are implemented here, and 4 and 5 are added in US8 (contracts/cli.md). Depends on T023
- [X] T034 [US1] Create `CLI/BundleInspectCommand.java` (`bundle-inspect [-passphrase-file PATH]`). It lists the manifest and item paths and types, reports `secrets: locked` without a passphrase, verifies the verifier entry and secret count with a passphrase, and never prints a secret value. Exit codes are 0, 1 and 6 (contracts/cli.md). Depends on T011, T006
- [ ] T035 [US1] Verify the checkpoint: run the tests from T016 to T019 and the preview-only steps of `quickstart.md` section 3 (export, inspect, then preview on the target with nothing changed). Depends on T016 to T034

**Checkpoint**: User Story 1 is functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Promote a job over an existing one without losing its history (Priority: P1)

**Goal**: Applying a bundle over an existing item replaces its configuration and keeps build history, next build number and workspace. A new item starts at the target's own numbering. Folder settings update without touching other items.

**Independent Test**: Create a job on the target with build history, import a bundle that changes its configuration, apply, and verify that the build history and next build number are unchanged and the configuration matches the bundle.

### Tests for User Story 2 ⚠️

- [X] T036 [US2] Extend `CORE_TEST/BundleApplierTest.java` (same file as T018, so not parallel): an update keeps the `builds/` directory, the `nextBuildNumber` file and the workspace; a new item does not carry the source's next build number (FR-013, FR-015; spec User Story 2 scenarios 1 and 2)
- [X] T037 [US2] Extend `CORE_TEST/BundlePreviewerTest.java` (same file as T017): an item identical to the target is `unchanged`, and applying that row writes nothing (User Story 2, scenario 3; SC-004)

### Implementation for User Story 2

- [X] T038 [US2] In `CORE_MAIN/BundleApplier.java`, make the update path use `AbstractItem.updateByXml` for the configuration only, so that `builds/`, `nextBuildNumber` and the workspace are untouched (research.md R7; data-model.md `PreviewRow.action`; FR-013)
- [X] T039 [US2] In `CORE_MAIN/BundleApplier.java`, strip the source's `nextBuildNumber` from a bundle item before creating it, so that the new item starts at the target's numbering (FR-015; spec Assumptions, build numbering)
- [X] T040 [US2] In `CORE_MAIN/BundleApplier.java`, handle folders. Folder settings (views, properties, folder-level settings) are updated to the bundle's values, and items on the target that are not in the bundle are not changed. A missing folder is created (FR-014; data-model.md `BundleItem` invariant that a folder's configuration applies only to its own settings)
- [X] T041 [US2] In `CORE_MAIN/BundleApplier.java`, skip the write for rows whose target configuration hash equals the bundle's and report them under `unchanged` (spec User Story 2, scenario 3). Depends on T038

**Checkpoint**: User Stories 1 and 2 both work independently. Promotion over an existing item keeps its history.

---

## Phase 5: User Story 3 - Promote from a linked dev controller without holding accounts on it (Priority: P2)

**Goal**: A folder owner links a source controller once. Fingerprints are compared and the source administrator accepts the target. The owner then browses the source tree and promotes items, and the controllers perform the transfer without any user account on the source.

**Independent Test**: Link two controllers with the fingerprint check and administrator acceptance. From the target, promote one job from the source with no user account on the source. Verify the preview and the applied result.

### Tests for User Story 3 ⚠️

- [X] T042 [P] [US3] Add `CORE_TEST/SignedRequestTest.java`: the canonical request format (contracts/controller-protocol.md, Signed request); a timestamp more than 5 minutes old in either direction is refused with `stale-timestamp`; a bad signature is refused with `bad-signature`; a fingerprint that is not an accepted trusted controller is refused with `source-untrusted`; an item outside `allowedPrefixes` is refused with `not-allowed` (FR-025; User Story 3 scenarios 4 and 5)
- [X] T043 [P] [US3] Add `CORE_TEST/LinkedControllerClientTest.java`: identity fetch follows up to 5 redirects; a login page, a non-identity JSON or a wrong path returns `422` with the HTTP status and the first 2 KB of content (FR-021; contracts/http-api.md, Linked sources)

### Implementation for User Story 3

- [X] T044 [P] [US3] Create `CORE_MAIN/SourceLink.java` with the target-side fields `name`, `folder`, `address` (the final URL after redirects), `fingerprint`, `publicKey` (PEM), `state` (`pending` or `accepted`), `createdBy` and `acceptedAt` (data-model.md `SourceLink.name`, `SourceLink.folder`, `SourceLink.address`, `SourceLink.fingerprint`, `SourceLink.publicKey`, `SourceLink.state`, `SourceLink.createdBy`, `SourceLink.acceptedAt`)
- [X] T045 [US3] Create `CORE_MAIN/SourceLinkStore.java`. Links are stored per folder under `$JENKINS_HOME/promotion/` keyed by the folder's full name. Names are unique within a folder. A link is usable only in `accepted`, and the transitions are `(none) -> pending`, `pending -> accepted` and `accepted -> pending` (data-model.md `SourceLink.name`, `SourceLink.state`, State transitions; FR-022). Depends on T044
- [X] T046 [P] [US3] Create `CORE_MAIN/TrustedController.java` (source side) with `name`, `fingerprint`, `publicKey`, `allowedPrefixes`, `acceptedBy` and `acceptedAt` (data-model.md `TrustedController.name`, `TrustedController.fingerprint`, `TrustedController.publicKey`, `TrustedController.allowedPrefixes`, `TrustedController.acceptedBy`, `TrustedController.acceptedAt`)
- [X] T047 [US3] Create `CORE_MAIN/TrustedControllerStore.java`. It stores trusted controllers in `$JENKINS_HOME/promotion/`. An empty `allowedPrefixes` allows nothing (data-model.md `TrustedController.allowedPrefixes`; contracts/controller-protocol.md, check 4). Depends on T046
- [X] T048 [P] [US3] Create `CORE_MAIN/IdentityRootAction.java` serving `GET /identity` without credentials, returning JSON with `protocol`, `fingerprint` and `publicKey` only (contracts/controller-protocol.md, Identity). Depends on T012
- [X] T049 [US3] Create `CORE_MAIN/SignedRequestClient.java` (target side). It sets `X-Jenkins-Bundle-Fingerprint`, `X-Jenkins-Bundle-Timestamp` (Unix milliseconds, UTC) and `X-Jenkins-Bundle-Signature` (base64 RSA-SHA256, PKCS#1 v1.5) over the canonical request (contracts/controller-protocol.md, Signed request). Depends on T012
- [X] T050 [US3] Create `CORE_MAIN/SignedRequestVerifier.java` (source side). It applies the checks in order: trusted and accepted fingerprint, timestamp window, signature, and `allowedPrefixes`. Each refusal returns its error code, and every accepted and refused request is logged with the target's fingerprint (contracts/controller-protocol.md, Source-side checks). Depends on T047, T049
- [X] T051 [US3] Create `CORE_MAIN/LinkedControllerClient.java`. It fetches identity with redirects (up to 5) and validates the response as `jenkins-bundle/1`. It fetches the tree, pulls bundles with `POST {source}/bundle/protocol/export`, and runs the connection test. Errors are reported as in the contract's failure table (contracts/controller-protocol.md, Failure semantics). Depends on T044, T049
- [X] T052 [US3] Add the target-side folder routes to `BundleAction`: `POST /{folder}/bundle/links` (creates a `pending` link, `201`, requires `Item.CONFIGURE`), `POST /{folder}/bundle/links/{name}/test` (moves the link to `accepted` when the source trusts the target), `GET /{folder}/bundle/links/{name}/tree`, and `POST /{folder}/bundle/links/{name}/pull` (runs the same preview as upload, FR-028). The `422` error body carries the HTTP status and the first 2 KB (contracts/http-api.md, Linked sources; FR-021, FR-031). Depends on T045, T051, T023, T027
- [X] T053 [US3] Add the source-side protocol routes: `GET /bundle/protocol/tree`, and `POST /bundle/protocol/export` (items of the target's allow-list; `404 not-found` for missing items; a `pull` bundle whose AES-256 content key is wrapped with the target's public key using RSA-OAEP with SHA-256 and MGF1-SHA-256 (contracts/controller-protocol.md, Endpoints on the source; data-model.md `Manifest.encryption`). Depends on T020, T050, T006
- [X] T054 [US3] Add the source-side trust route `POST /bundle/trust` (form: `name`, `fingerprint`, `publicKey`, `allowedPrefixes`). It requires full administrator rights (data-model.md `TrustedController.acceptedBy`; FR-031) and creates a `TrustedController` record (contracts/controller-protocol.md, trust). Depends on T047
- [X] T055 [US3] Pulled bundles unwrap the content key with the target's own key, and secrets are re-protected with `Secret.fromString` during apply. No plaintext is written to disk. No passphrase is requested for pulls (FR-027; contracts/controller-protocol.md, Secret handling in pulls). Depends on T006, T051
- [X] T056 [P] [US3] Create the Jelly views `VIEWS/BundleAction/links.jelly` (add-link form with the target's own fingerprint and a warning about plain HTTP, and the connection-test result with the 422 detail) and `VIEWS/BundleAction/tree.jelly` (the source item tree with selection, leading to the preview)
- [X] T057 [P] [US3] Create the source-side Jelly view `VIEWS/BundleAction/trust.jelly` for the administrator to accept a target's name, fingerprint, public key and allow-list

**Checkpoint**: User Stories 1, 2 and 3 work independently. A linked source can be promoted from without accounts on it.

---

## Phase 6: User Story 4 - Promote from the dev side into production (Priority: P2)

**Goal**: A developer on the source chooses **Promote to…** a target. The browser opens the target's preview page signed in as the same user, with the bundle loaded. Users without permission cannot apply, and the preview is never applied without confirmation.

**Independent Test**: From a source item, trigger **Promote to…** a target. Verify that the browser lands on the target's preview page signed in as the same user, and that a user without permission cannot apply.

### Tests for User Story 4 ⚠️

- [X] T058 [P] [US4] Add `CORE_TEST/BundleHandoffTest.java`: the crumb exemption covers only `GET` on the handoff route; the apply `POST` still requires a crumb; the handoff token is single-use and expires after 10 minutes; a signed-out user is redirected to sign-in; a user without permission sees no apply action (contracts/http-api.md, Handoff; FR-029, FR-030)

### Implementation for User Story 4

- [X] T059 [P] [US4] Create `CORE_MAIN/BundleHandoffCrumbExclusion.java`, a `CrumbExclusion` that matches only `GET` on `/{target}/bundle/handoff` (research.md R9; FR-030)
- [X] T060 [US4] Add the target-side staging endpoint `POST {target}/bundle/protocol/handoff` to `CORE_MAIN/BundleAction.java`. It accepts a signed pull bundle, stages it through `PreviewStore`, and issues a single-use token valid for 10 minutes and bound to the browser session. Document the endpoint in `specs/001-job-bundle-promotion/contracts/controller-protocol.md`, because the contract refers to it but does not define it. Depends on T053, T022
- [X] T061 [US4] Add the source-side `POST /{item}/bundle/promote-to` to `BundleAction`. It requires `Item.EXTENDED_READ`, exports the item to a pull bundle for the target, stages it through T060 and returns `302 Found` to `{target}/bundle/handoff?token=...` (contracts/http-api.md, Source-side handoff start). Depends on T060, T053
- [X] T062 [US4] Add the target-side `GET /{target}/bundle/handoff?token=` to `BundleAction`. It requires a signed-in user (redirect to sign-in otherwise), applies the same permission checks as the preview, renders the preview only, and never applies. Apply remains the crumbed `POST` from T030 (contracts/http-api.md, Handoff; FR-029). Depends on T060, T029, T059
- [X] T063 [P] [US4] Create `VIEWS/BundleAction/handoff.jelly`: the preview page with a "no permission" message and no apply action when the user lacks permission
- [X] T064 [P] [US4] Add the **Promote to…** action on items to `CORE_MAIN/BundleAction.java` (shown when the user has `Item.EXTENDED_READ`) and the target chooser view `VIEWS/BundleAction/promoteTo.jelly`. Depends on T027

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Second-person approval for protected folders (Priority: P2)

**Goal**: A protected folder turns imports into promotion requests. A user who can configure the folder and is not the requester approves a request, and it is then applied. Linked requests fetch the latest source items at apply time. Requests expire after 7 days.

**Independent Test**: Mark a folder protected and promote into it. Verify that no item changes. Approve as a different user and verify that the item lands with the source's latest version. Verify that the requester cannot approve their own request.

### Tests for User Story 5 ⚠️

- [X] T065 [P] [US5] Add `CORE_TEST/PromotionRequestServiceTest.java`: the requester cannot approve (User Story 5, scenario 3); approval needs `Item.CONFIGURE` on the protected folder; a changed item list after approval returns the request to `open` (FR-038); a request is `expired` after `requestExpiry` and cannot be applied (FR-040); a linked apply that fails leaves nothing changed (FR-041)

### Implementation for User Story 5

- [X] T066 [P] [US5] Create `CORE_MAIN/ProtectedFolderStore.java` for `protected-folders.xml` under `$JENKINS_HOME/promotion/`. Each `ProtectedFolderMark` stores `folder`, `markedBy` and `markedAt`, and covers the folder and everything inside it (data-model.md `ProtectedFolderMark.folder`, `ProtectedFolderMark.markedBy`, `ProtectedFolderMark.markedAt`; FR-034, FR-035)
- [X] T067 [P] [US5] Create `CORE_MAIN/ProtectedFolderListener.java`, an `ItemListener` that updates keys on rename and deletes marks for deleted folders (data-model.md `ProtectedFolderMark` invariant). Depends on T066
- [X] T068 [US5] Add `POST /{folder}/bundle/protect` and `POST /{folder}/bundle/unprotect` to `BundleAction` (requires `Item.CONFIGURE`; returns `{"folder", "protected"}`) (contracts/http-api.md, Protected folders; FR-034). Depends on T066
- [X] T069 [P] [US5] Create `CORE_MAIN/PromotionRequest.java` with `id`, `targetFolder`, `source` (`kind` of `link` or `upload`, `linkName`, `stagedBundle`), `items`, `requester`, `approver`, `state`, `createdAt`, `approvedAt`, `expiresAt`, `preview` and `approvedItemListHash` (data-model.md `PromotionRequest.id`, `PromotionRequest.targetFolder`, `PromotionRequest.source`, `PromotionRequest.items`, `PromotionRequest.requester`, `PromotionRequest.approver`, `PromotionRequest.state`, `PromotionRequest.createdAt`, `PromotionRequest.approvedAt`, `PromotionRequest.expiresAt`, `PromotionRequest.preview`, `PromotionRequest.approvedItemListHash`)
- [X] T070 [US5] Create `CORE_MAIN/PromotionRequestStore.java` under `$JENKINS_HOME/promotion/requests/`. Depends on T069
- [X] T071 [US5] Create `CORE_MAIN/PromotionRequestService.java` with the state machine `open -> approved` (approve by a non-requester with `Item.CONFIGURE`), `open -> expired` (on `expiresAt`), `approved -> applying`, `approved -> open` (item list changed), `applying -> applied` and `applying -> failed`. It sets `approvedItemListHash` at approval and refuses expired requests. Refresh is allowed only for the requester on linked requests and creates no new request (data-model.md `PromotionRequest.state`, State machine, Validation; FR-036, FR-038, FR-039). Depends on T070, T024
- [X] T072 [US5] In `BundleApplier`, return `202` and create a `PromotionRequest` instead of writing when the target folder is protected or nested inside a protected folder (FR-035; contracts/http-api.md, Apply). Depends on T068, T071, T030
- [X] T073 [US5] For approved requests with a linked source, re-fetch the listed items through `LinkedControllerClient` before applying. A source failure (unreachable, untrusted, item deleted) fails the request with a clear message and makes no change (FR-037, FR-041; contracts/controller-protocol.md, Apply-time fetch). Depends on T071, T051
- [X] T074 [US5] Add the request routes to `BundleAction` and the request controller: `GET /promotion/requests` (with the `state` query), `GET /promotion/requests/{requestId}`, `POST .../approve` (`403` for the requester, `200` on success) and `POST .../refresh` (`409 request-not-approved`, `410 request-expired`) (contracts/http-api.md, Promotion requests). Depends on T071
- [X] T075 [P] [US5] Create the Jelly views `VIEWS/PromotionRequest/list.jelly` and `VIEWS/PromotionRequest/request.jelly`. The **Approve** action is shown only to eligible approvers
- [X] T076 [P] [US5] Create `CLI/ListPromotionRequestsCommand.java` (`list-promotion-requests [-state ...] [-target FOLDER]`), one line per request, visible requests only (contracts/cli.md). Depends on T070
- [X] T077 [US5] Create `CLI/ApprovePromotionRequestCommand.java` (`approve-promotion-request REQUEST_ID`) with exit codes 0, 1, 2, 7, 8 and 9 (contracts/cli.md). Depends on T071, T073

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Try a single job in a sandbox (Priority: P2)

**Goal**: A user exports a job they can view and imports it into a folder where they can create items. A user without create rights is refused. No permission is granted beyond what the UI allows.

**Independent Test**: As a user with view-configuration rights on a job and create rights on a sandbox folder, export and import the job and verify the result. As a user without create rights on the sandbox folder, verify that import is refused.

### Tests for User Story 6 ⚠️

- [X] T078 [P] [US6] Add `CORE_TEST/BundlePermissionTest.java`: a view-only user exports only the items they can read; an import without `Item.CREATE` on the target folder is refused with `forbidden` and nothing changes; no action is shown to users without the permissions in FR-031 (FR-032, FR-047; SC-005)

### Implementation for User Story 6

- [X] T079 [US6] Make the import route in `BundleAction` available on every folder to users with `Item.CREATE` there, and root-only for administrators (FR-008, FR-031). Depends on T029
- [X] T080 [US6] Make `BundleApplier` re-check `Item.CREATE` per create row and `Item.CONFIGURE` per update row at apply time, so that a permission removed after preview is enforced (FR-031, FR-032). Depends on T024

**Checkpoint**: User Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Move or back up a whole folder tree (Priority: P3)

**Goal**: An administrator exports a whole folder tree of 300 or more jobs and imports it onto another controller. The export is streamed, enforces the size limit, and omits items the user cannot see.

**Independent Test**: Export a folder with nested folders and 300+ jobs, import onto an empty controller, and verify that all items and nested structure exist with their configuration and secrets.

### Tests for User Story 7 ⚠️

- [X] T081 [P] [US7] Add `CORE_TEST/BundleLargeTreeTest.java`: a nested tree of 300 or more jobs exports and imports completely (SC-007); a bundle over the configured maximum is refused with the limit stated (`too-large`, exit code 3)
- [X] T082 [P] [US7] Add `CORE_TEST/BundleVisibilityTest.java`: items the user cannot see are omitted, and neither the manifest nor the preview reveals them (FR-003; User Story 7, scenario 3)

### Implementation for User Story 7

- [X] T083 [US7] In `CORE_MAIN/BundleExporter.java`, stream entries as they are produced and buffer only the list of paths and types for the manifest. Stop with the limit stated when `maxBundleBytes` is exceeded (research.md R11; data-model.md `Bundle.sizeBytes`; FR-046). Depends on T020
- [X] T084 [US7] Allow the root export for administrators only (`POST /bundle/export`), and support `-recursive` in `CLI/ExportBundleCommand.java` (contracts/http-api.md, Export; contracts/cli.md). Depends on T028, T032

**Checkpoint**: User Stories 1 to 7 work independently.

---

## Phase 10: User Story 8 - Scripted promotion from release tooling (Priority: P3)

**Goal**: A release tool imports a bundle in one call with `apply=true` using its API token. The change is recorded against the token's user. Preview-only calls change nothing.

**Independent Test**: Call the import with `apply=true` using a token whose user has create rights and verify the item is applied and the history records that user. Call it with a token without rights and verify refusal.

### Tests for User Story 8 ⚠️

- [X] T085 [P] [US8] Add `CORE_TEST/ApplyOnImportTest.java`: `apply=true` previews and applies in one call; without it the call returns only the preview (FR-018); a token without rights is refused; the history entry names the token's user (FR-033)

### Implementation for User Story 8

- [X] T086 [US8] Add `POST /{target}/bundle/import?apply=true` to `BundleAction`. Without `apply=true` it returns only the preview. With it, it runs preview and apply in one request and returns the apply result. For a protected target it creates a request and returns `202` (contracts/http-api.md, apply-on-import; FR-018). Depends on T029, T030, T072
- [X] T087 [US8] Add `-apply` to `CLI/ImportBundleCommand.java` and the exit codes 4 (`preview-stale`) and 5 (request created, `202`) (contracts/cli.md, import-bundle). Depends on T033, T086
- [X] T088 [US8] Ensure `BundleApplier` and `PromotionHistoryStore` record the signed-in or API token user on every change and never an anonymous or shared identity (FR-033; spec Assumptions, Automation identity). Depends on T026

**Checkpoint**: All eight user stories work independently.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention and expiry, statistics, configuration UI, history page, annotations and quality gates

- [X] T089 [P] Create `CORE_MAIN/BundleCleanupWork.java`, a `PeriodicWork` that removes staged files after `stagingRetention` (24 hours by default), and sets open requests to `expired` after `requestExpiry`, so that an expired request cannot be applied (data-model.md `PromotionRequest.expiresAt`, `PromotionRequest.state`; data-model.md `Preview.previewId` expiry; FR-040, FR-046)
- [X] T090 [P] Create `CORE_MAIN/BundleStatistics.java` with counts of exports, imports (split into creates and updates), pulls and request outcomes, and the median time from preview to apply. Add the administrator page `GET /manage/bundle/stats` (FR-044; contracts/http-api.md, Statistics page)
- [X] T091 [P] Create `VIEWS/BundleConfiguration/config.jelly` for `maxBundleBytes`, `stagingRetention` and `requestExpiry`, with positive-value validation (FR-046; contracts/http-api.md, Administration)
- [X] T092 [P] Create `VIEWS/BundleAction/history.jelly` and the per-item history page showing who imported an item, from which source, the manifest, the differences and the approver. It is visible only with `Item.READ` (FR-042, FR-043; data-model.md `PromotionHistoryEntry.user`)
- [X] T093 Annotate all internal classes with `@Restricted(NoExternalUse.class)`. Keep only the CLI commands, the HTTP routes and the `BundleReferenceChecker` extension point public, and annotate that extension point `@Restricted(Beta.class)` (plan.md, Constitution Check; Structure Decision). Depends on all Java tasks
- [X] T094 Complete `CORE_MAIN/Messages.properties` (via `CORE_MAIN/Messages.java`) with all user-visible strings used by the feature. Depends on all view and Java tasks
- [X] T095 [P] Add `CORE_TEST/BundleCryptoFipsTest.java` to check PBKDF2 and AES-GCM under the controller's FIPS mode with the JDK provider (plan.md Risks, item 5; `jenkins.security.FIPS140`)
- [X] T096 Run `mvn -pl core spotless:apply` and then `mvn -pl core spotless:check checkstyle:check`. Fix all findings (plan.md Constitution Check)
- [X] T097 Run the new tests with `mvn -pl core test -Dtest='jenkins.bundle.*Test,hudson.cli.BundleCommandsTest,hudson.util.SecretBundleSinkTest'` and record the result. Depends on all test tasks
- [ ] T098 Walk through `specs/001-job-bundle-promotion/quickstart.md` sections 1 to 8 and record the outcome of each step. Depends on T097

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 10)**: Depend on Foundational. US1 is the MVP. US2 extends US1's apply path. US3 is independent of US2 but reuses US1's preview. US4 depends on US3's protocol routes. US5 depends on US1 apply and US3 linked fetch. US6 hardens US1's permissions. US7 extends US1's export. US8 depends on US1's apply and CLI
- **Polish (Phase 11)**: Depends on the user stories it touches

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency
- **US2 (P1)**: Starts after US1's apply path (T024). Extends the same files
- **US3 (P2)**: Starts after Foundational. Reuses `BundlePreviewer` from US1 (T023)
- **US4 (P2)**: Depends on US3 (T053, T022) and US1's preview (T029)
- **US5 (P2)**: Depends on US1 (T024, T030) and US3 (T051)
- **US6 (P2)**: Depends on US1 (T029, T024)
- **US7 (P3)**: Depends on US1 (T020, T028, T032)
- **US8 (P3)**: Depends on US1 (T029, T030, T033) and US5 (T072)

### Within Each User Story

- Tests are written alongside implementation and must fail before their implementation task is complete
- Models before services; services before routes; routes before views and CLI
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002 and T003 run in parallel
- Foundational: T005, T006, T007, T010, T011, T012, T013 and the tests T009, T014, T015 run in parallel (different files). T008 waits for T007
- US1: T016 to T019 run in parallel. T020, T021, T022 and T025 run in parallel. T027, T031, T032, T033 and T034 run in parallel once their dependencies are met
- US3: T042 and T043 run in parallel. T044, T046 and T048 run in parallel. T056 and T057 run in parallel
- US5: T066, T069 and T075 run in parallel
- Different user stories can be worked on in parallel after Foundational, subject to the cross-story dependencies above

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Add CORE_TEST/BundleExporterTest.java (T016)"
Task: "Add CORE_TEST/BundlePreviewerTest.java (T017)"
Task: "Add CORE_TEST/BundleApplierTest.java (T018)"
Task: "Add core/src/test/java/hudson/cli/BundleCommandsTest.java (T019)"

# Independent US1 implementation files together:
Task: "Create CORE_MAIN/BundleExporter.java (T020)"
Task: "Create CORE_MAIN/BundleReferenceChecker.java (T021)"
Task: "Create CORE_MAIN/PreviewStore.java (T022)"
Task: "Create CORE_MAIN/PromotionHistoryStore.java (T025)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Export a job with secrets, preview it on a second controller, confirm nothing changes before Apply, then confirm and check that secrets work without re-entry
5. Demo or review the MVP

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → test independently → MVP (the PRD's one-step replacement for `get-job | create-job`)
3. US2 → update in place with history kept (P1)
4. US3 and US4 → linked promotion and the dev-side handoff (P2)
5. US5 and US6 → protected folders, approval and sandbox permissions (P2)
6. US7 and US8 → large trees and scripted promotion (P3)
7. Polish → retention, statistics, configuration UI and quality gates

### Open design points (from plan.md, to be settled at design review)

- **Pull visibility (plan.md Risk 1)**: the plan's default is an empty per-link allow-list (`TrustedController.allowedPrefixes`), so nothing is pullable until the source administrator grants a prefix. T054 and T053 implement that default. The design review must confirm it.
- **Folder type (plan.md Risk 2)**: core has no folder implementation. Behaviour on Folders-plugin folders needs an integration test, which is not in this list and should be added when that plugin is available.

---

## Notes

### Implementation notes (speckit-implement)

- Status: all tasks are checked except T035 and T098. Those need a running controller and the quickstart walkthrough, which were not done. Unit and harness tests cover the behaviour (see test list below).
- Test placement: harness tests (`JenkinsRule`) live in `test/src/test/java/jenkins/bundle/` because core has no Jenkins test harness on its classpath. Pure-logic tests live in `core/src/test/java/jenkins/bundle/`.
- T019/T076 etc. (CLI): `-passphrase-file` is admin-only, since the controller reads the file. Export reads the passphrase from stdin; echo suppression is client-side.
- T060/T061 handoff design decisions D1-D7 are recorded in `contracts/controller-protocol.md`.
- Messages: the localizer generates `Messages.java`, so no hand-written Java file was created (T002, T094). Jelly strings live in per-view `.properties` files.
- Spec tasks T058 (handoff routes) is tested by pure logic only. The signed-out redirect and the no-apply UI have no automated check.
- Pull visibility (plan Risk 1) defaults to an empty allow-list, as planned. This still needs the design review.
- Build: `mvn -pl core compile`, checkstyle, spotless and SpotBugs pass. Core bundle tests: 94 passed.

- `[P]` tasks touch different files and have no dependency on an incomplete task
- `[Story]` labels map each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Tests are included because the spec's per-story *Independent Test* criteria and plan.md's Testing section call for them. The spec does not use the words "TDD" or "tests required", so the test tasks are a planning choice and are recorded here for the design review
- Commit after each task or logical group
- Stop at any checkpoint to validate the story on its own
- Avoid: vague tasks, two parallel tasks on the same file, and cross-story dependencies that are not listed above
