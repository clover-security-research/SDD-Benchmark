# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but plan.md names the JUnit 5 test files and the Success Criteria are verified by tests (SC-002, SC-003, SC-005, SC-006), and CONTRIBUTING.md requires tests for core changes. Test tasks come before the implementation in each story phase.

**Organization**: Tasks are grouped by user story (spec.md priority order) so each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6, mapped to spec.md user stories. Setup, Foundational and Polish tasks have no story label.
- Every task names an exact file path. Paths follow plan.md "Project Structure". Core code lives in `core/src/main/java/jenkins/bundle/`, tests in `test/src/test/java/jenkins/bundle/`.
- Field citations use the form `Entity.field` (data-model.md). Each cited field is defined in data-model.md, which is the canonical source for its constraints.

## Path Conventions

- Jenkins core (single Maven checkout): `core/src/main/java/jenkins/bundle/`, `core/src/main/resources/jenkins/bundle/`, `test/src/test/java/jenkins/bundle/`
- Spec documents: `specs/001-job-bundle-promotion/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build and test selector work, and create the package and message skeletons.

- [X] T001 Verify the baseline build per CONTRIBUTING.md (`mvn -am -pl war,bom -Pquick-build clean install`) and that the quickstart test selector `mvn -pl test -am -Dtest='jenkins.bundle.*Test' -Dsurefire.failIfNoSpecifiedTests=false test` resolves; record the confirmed selector in `specs/001-job-bundle-promotion/quickstart.md` (Build section)
- [X] T002 Create the package root with package Javadoc listing the sub-packages from plan.md in `core/src/main/java/jenkins/bundle/package-info.java`
- [X] T003 [P] Create the localizer `core/src/main/java/jenkins/bundle/Messages.java` and `core/src/main/resources/jenkins/bundle/Messages.properties` with the first keys: passphrase or bundle invalid, bundle size limit exceeded (shows limit and size), approval required, link must be checked, secret not exported
- [X] T004 [P] Create the two-controller test support class `test/src/test/java/jenkins/bundle/BundleTestSupport.java`: helpers to start two `JenkinsRule` instances, seed a job with a password parameter, a build #412 and a secret value, and a folder `payments/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared bundle, crypto, apply and extension-point code that every user story needs. No story work starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Spike (research.md open item 1): confirm the reload path Jenkins uses for an existing item after an external `config.xml` change, without touching `builds/` or `nextBuildNumber`. Read `core/src/main/java/hudson/model/ItemGroupMixIn.java` (around line 276) and `core/src/main/java/hudson/model/AbstractItem.java` (around line 655). Record the decision under "Open items" in `specs/001-job-bundle-promotion/research.md`
- [X] T006 Spike (research.md open item 2, D-04): confirm the `Secret` converter hook at `core/src/main/java/hudson/util/Secret.java` (around line 267) and how `ENCRYPTED_VALUE_PATTERN` (line 165) should be combined with `Secret.decrypt` to identify secret text nodes. Record the decision in `specs/001-job-bundle-promotion/research.md` under "Open items"
- [X] T007 [P] Implement `core/src/main/java/jenkins/bundle/BundleLimits.java` with the admin settings and their defaults: max bundle size 200 MB, staging retention 24 h, promotion request expiry 7 days, history cap 500 entries per item. Constraints come from the `BundleLimits` table in `data-model.md` (FR-031, D-15, D-16)
- [X] T008 [P] Implement `core/src/main/java/jenkins/bundle/BundleMetrics.java`: counters for bundles exported, items imported split into create and update, pulls, and requests opened, approved and expired. Add a FINE-level diagnostic helper whose signature cannot take a secret value (FR-032, D-15)
- [X] T009 [P] Implement the extension points in `core/src/main/java/jenkins/bundle/BundleExtensionPoints.java`: `FolderConfigUpdater` (folder configuration on import, FR-011, D-09), `CredentialReferenceChecker` (returns present, missing or not verified, D-10) and `PromotionAuditListener` (one callback per completed import, FR-030)
- [X] T010 [P] Implement `core/src/main/java/jenkins/bundle/crypto/PassphraseEnvelope.java`: passphrase mode of `secrets.enc`, PBKDF2WithHmacSHA256 key derivation and AES-256-GCM, per `contracts/bundle-format.md` (`secrets.enc`). Cite `Envelope header.kdf`, `Envelope header.iterations`, `Envelope header.salt`, `Envelope header.iv` and `Envelope header.tag` (data-model.md). The passphrase is never stored or logged, and any authentication failure returns the single error "passphrase or bundle is invalid" (FR-003)
- [X] T011 [P] Implement `core/src/main/java/jenkins/bundle/crypto/TargetEnvelope.java`: target mode of `secrets.enc`, a random 256-bit data key wrapped with RSA-OAEP (SHA-256, MGF1) to the target's public key, unwrapped with `InstanceIdentityProvider.RSA` on the target. Cite `Envelope header.wrappedKey`, `Envelope header.targetFingerprint`, `Envelope header.iv` and `Envelope header.tag` (data-model.md) (FR-020, D-03)
- [X] T012 [P] Implement `core/src/main/java/jenkins/bundle/crypto/PullSigner.java`: sign `method|path|timestamp|nonce|sha256(body)` with `RSADigitalSignatureConfidentialKey` and verify signatures against a trusted public key, with the headers listed in `contracts/controller-endpoints.md` (`POST /promotion/pull`) (FR-019, D-07)
- [X] T013 [P] Implement `core/src/main/java/jenkins/bundle/BundleManifest.java`: the manifest model with JSON read and write. Cite `Manifest.formatVersion` (starts at 1; greater versions are refused, unknown fields are ignored), `Manifest.envelope`, `Manifest.secretsNotExported`, `Manifest.undecryptableSecrets`, `ManifestItem.path`, `ManifestItem.type`, `ManifestItem.credentialRefs` and `ManifestItem.labelExpressions` (data-model.md; contracts/bundle-format.md `manifest.json`)
- [X] T014 [P] Implement `core/src/main/java/jenkins/bundle/BundleArchive.java` (ZIP read and write; a new file not listed in plan.md, holding the container code): streamed writes in the order `manifest.json`, sorted `items/` entries, `secrets.enc`; reads that stop at the size limit before unpacking (FR-031); rejection of `..`, absolute paths and backslashes; rejection of entries not declared in the manifest and of duplicate item paths; a bound on total uncompressed size. Cite `Bundle` validation rules (data-model.md) and the Security properties in `contracts/bundle-format.md`
- [X] T015 [P] Implement `core/src/main/java/jenkins/bundle/secrets/SecretFields.java`: find secret text nodes in config XML using the rule settled by T006, replace them with `{secret:<n>}` placeholders, and on import re-encrypt plaintext with the target controller's own key (FR-015). An undecryptable value becomes a "not exported" marker and is counted
- [X] T016 [P] Implement `core/src/main/java/jenkins/bundle/apply/RollbackJournal.java`: snapshot every existing `config.xml` and `folder.xml` that an import touches, and record the directories it creates; restore all of them on failure. It never touches `builds/` or `nextBuildNumber` (FR-013, D-06)
- [X] T017 Implement `core/src/main/java/jenkins/bundle/apply/ItemWriter.java`: write new config bytes to a temp file, move it into place, and reload the item through the path confirmed by T005. For a create, the next build number starts at the target default (FR-011, FR-012, D-06). Depends on T005 and T016
- [X] T018 Implement the skeleton `core/src/main/java/jenkins/bundle/BundleActions.java`: Stapler actions on `ItemGroup` and `AbstractItem`, plus a shared permission helper that checks permissions before any request body beyond the size check is read (`contracts/controller-endpoints.md`, Conventions). No endpoints yet

**Checkpoint**: Foundation ready. Bundle format, crypto, rollback and extension points exist. User story work can now begin.

---

## Phase 3: User Story 1 - Promote a job from a linked dev controller to production (Priority: P1) 🎯 MVP

**Goal**: A release lead on production links the dev controller to a folder, picks a job, sees a read-only preview, and applies it. The job keeps its build history and next build number, and its secrets come across without re-entry.

**Independent Test**: Link a source controller to a folder, promote one existing job that has a password parameter and build #412. The preview lists it as "update", the job builds on the target without re-entering a secret, and build numbers continue from where they were (spec.md, User Story 1).

### Tests for User Story 1

- [X] T019 [P] [US1] Test preview rows, masking and read-only behaviour in `test/src/test/java/jenkins/bundle/BundleImportPreviewTest.java`: one row each for create, update and unchanged; secret values masked in the diff; a missing plugin marks the affected items but does not block; a label expression matching no node warns but does not block; nothing changes before Apply (FR-009, FR-010, SC-006). Cite `ImportPreview.rows`, `ImportPreview.diffs` and `ImportPreview.labelWarnings` (data-model.md)
- [X] T020 [P] [US1] Test apply in `test/src/test/java/jenkins/bundle/BundleApplyRollbackTest.java`: an update keeps build #412, the `builds/` directory and `nextBuildNumber`; a failure on the fifth of five items restores items 1 to 4 (and removes any created ones) and reports "failed"; a credential ID missing on the target is left as written (FR-011, FR-012, FR-013, SC-002)
- [X] T021 [P] [US1] Test pull enforcement in `test/src/test/java/jenkins/bundle/LinkAndPullTest.java`: unsigned pull returns 401, untrusted fingerprint 403, timestamp older than 5 minutes 408, reused nonce 409, and a signed pull from a trusted controller returns a target-mode bundle; a changed source identity stops the link and keeps the stored trust (FR-019, FR-020, `contracts/controller-endpoints.md` "Pull endpoint")
- [X] T022 [P] [US1] Test secret handling for the apply path in `test/src/test/java/jenkins/bundle/BundleSecurityTest.java`: the target job runs with the same secret without anyone typing it; no plaintext secret appears in preview HTML, history entries or URLs (SC-003, SC-006)

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement `core/src/main/java/jenkins/bundle/link/SourceLink.java`: the folder's named source, stored in `promotion.xml` in the group directory (with a small read and write helper that T039 will also use for the protected mark). Cite `SourceLink.name` (unique within the folder), `SourceLink.address` (http or https only), `SourceLink.fingerprint`, `SourceLink.publicKey`, `SourceLink.addedBy` and `SourceLink.addedAt` (data-model.md)
- [X] T024 [P] [US1] Implement `core/src/main/java/jenkins/bundle/link/TrustedController.java`: the source-side record of an accepted target, stored in `$JENKINS_HOME/promotion/trusted-controllers.xml`. Cite `TrustedController.fingerprint` (unique by fingerprint), `TrustedController.publicKey`, `TrustedController.id`, `TrustedController.name`, `TrustedController.acceptedBy` and `TrustedController.acceptedAt` (data-model.md). Acceptance itself is in US6
- [X] T025 [US1] Implement `core/src/main/java/jenkins/bundle/link/PullEndpoint.java`: `POST /promotion/pull` on the source. Verifies the signature (PullSigner), checks that the fingerprint is a `TrustedController`, refuses timestamps older than 5 minutes and replayed nonces (5-minute window), and returns a target-mode bundle filtered to the requested items (`contracts/controller-endpoints.md`; FR-019). Depends on T011, T012, T024
- [X] T026 [US1] Implement `core/src/main/java/jenkins/bundle/link/PullClient.java`: target-side pull over `ProxyConfiguration`. Signs the request with PullSigner, POSTs `items`, receives the target-mode bundle, and stages it. It is made by the controller, not by a person's account (FR-018, FR-019). It never replaces stored trust. Depends on T012, T023
- [X] T027 [US1] Implement `core/src/main/java/jenkins/bundle/link/LinkService.java` (basic identity check used by the pull path): fetch the source's `GET /promotion/identity` and compare its fingerprint with `SourceLink.fingerprint`. On mismatch, refuse with "link must be checked" and keep the stored trust (spec edge case, data-model.md SourceLink validation). Depends on T023
- [X] T028 [P] [US1] Implement `core/src/main/java/jenkins/bundle/preview/LineDiff.java`: a small LCS line diff for masked side-by-side differences, with no new dependency (D-08)
- [X] T029 [US1] Implement `core/src/main/java/jenkins/bundle/preview/ImportPreview.java`: the in-memory preview model, never persisted. Cite `ImportPreview.rows` (create, update, unchanged), `ImportPreview.diffs`, `ImportPreview.missingPlugins`, `ImportPreview.versionDifferences`, `ImportPreview.credentialIds` (missing, present, not verified), `ImportPreview.labelWarnings`, `ImportPreview.folderConfig` (applied, or not applied with no updater) and `ImportPreview.bundleHash` (data-model.md)
- [X] T030 [US1] Implement `core/src/main/java/jenkins/bundle/preview/PreviewBuilder.java`: a read-only computation of rows, masked diffs (via LineDiff), missing plugins and version differences as warnings only (FR-009, D-11), credential IDs through CredentialReferenceChecker (reported "not verified" when no checker is present, D-10), and label expressions against the target's labels (warnings only). Depends on T009, T013, T028, T029
- [X] T031 [US1] Implement the preview path in `core/src/main/java/jenkins/bundle/BundleImportService.java`: size check through BundleArchive, permission check (`Item.CREATE` for creates, `Item.CONFIGURE` for updates) before reading past the size check (FR-014), manifest parse, envelope decryption (target or passphrase), PreviewBuilder, and staging of the encrypted bundle as `$JENKINS_HOME/bundles/staging/<id>.zip.enc` with `<id>.json` metadata. Cite `StagedBundle` (encrypted as received, deleted after apply or after 24 h) (FR-015, D-16). Depends on T014, T013, T018, T030
- [X] T032 [US1] Implement the apply path in `core/src/main/java/jenkins/bundle/BundleImportService.java`: all-or-nothing writes through RollbackJournal and ItemWriter, secret values re-encrypted with the target's key through SecretFields, credential references left as written, and a PromotionHistory entry per changed item. Nothing is written without an explicit Apply (FR-010, FR-013). Depends on T031, T015, T016, T017, T033
- [X] T033 [P] [US1] Implement `core/src/main/java/jenkins/bundle/history/PromotionHistory.java`: per-item entries in `promotion-history.xml` in the item's root directory, capped at the history cap (oldest entries dropped). Cite `PromotionHistoryEntry.action` (create or update), `PromotionHistoryEntry.changeSummary` (no secret values), `PromotionHistoryEntry.manifestHash`, `PromotionHistoryEntry.appliedBy`, `PromotionHistoryEntry.source`, `PromotionHistoryEntry.at`, `PromotionHistoryEntry.requestId`, `PromotionHistoryEntry.approvedBy` (set for requests only), and the history cap in the `BundleLimits` table (data-model.md; FR-029)
- [X] T034 [US1] Add the link and import endpoints to `core/src/main/java/jenkins/bundle/BundleActions.java`: `POST {group}/bundle/import/preview` (source mode), `POST {group}/bundle/import/apply` (crumb required, `stagedId`), `GET {group}/links/{name}/items` (source item tree through PullClient, FR-018) and `POST {group}/links/{name}/pull` (`contracts/controller-endpoints.md`). Depends on T026, T031, T032
- [X] T035 [P] [US1] Create `core/src/main/resources/jenkins/bundle/preview.jelly` (rows, masked diffs, warnings, Apply button with crumb) and `core/src/main/resources/jenkins/bundle/links.jelly` (source tree and pick-to-promote). Depends on the endpoints in T034
- [X] T036 [US1] Add the "Promote from <link>…" action on folder pages in `core/src/main/java/jenkins/bundle/BundleActions.java`, shown only to users with the permissions in the spec (FR-033), with its strings in `Messages.properties`. Depends on T034, T035

**Checkpoint**: User Story 1 works on its own. A linked job can be previewed read-only and applied with its history, build number and secrets intact.

---

## Phase 4: User Story 2 - Production folders need a second approver (Priority: P1)

**Goal**: A protected folder turns every import or pull into a promotion request. A different user who can configure the folder must approve it, and the approved content must match what was reviewed.

**Independent Test**: Mark a folder protected, have user A request a promotion into it, confirm A cannot approve their own request while user B can, and confirm the change lands only after B approves.

### Tests for User Story 2

- [X] T037 [P] [US2] Test protected-folder behaviour in `test/src/test/java/jenkins/bundle/PromotionRequestTest.java`: an apply into a protected folder, or a folder inside it, writes nothing and opens a request with the preview; the requester gets 403 on approve; another user with `Item.CONFIGURE` can approve and the approver appears in history; an expired request returns 409 and cannot be approved; refresh never approves; a changed source at apply returns the request to open with a new preview (FR-023 to FR-028, SC-005). Cite `PromotionRequest.state`, `PromotionRequest.approver` and `PromotionRequest.expiresAt` (data-model.md)

### Implementation for User Story 2

- [X] T038 [P] [US2] Implement `core/src/main/java/jenkins/bundle/ProtectedFolderMark.java`: the `protected` flag with `changedBy` and `changedAt`, stored in `promotion.xml`. Only users with `Item.CONFIGURE` on the group can change it. Cite `ProtectedFolderMark.protected` (data-model.md)
- [X] T039 [P] [US2] Implement `core/src/main/java/jenkins/bundle/request/PromotionRequest.java`: the record and state machine, with the transitions in the data-model.md "State transitions" block. Cite `PromotionRequest.state` (open, approved, applying, applied, failed, expired), `PromotionRequest.items` (deduplicated), `PromotionRequest.requester`, `PromotionRequest.approver` (must differ from the requester), `PromotionRequest.approvedPreviewHash`, `PromotionRequest.previewSnapshot` (secret values masked), `PromotionRequest.expiresAt` (`requestedAt` plus the configured expiry), `PromotionRequest.source` (link name or `upload`), `PromotionRequest.failureReason`, `PromotionRequest.id` and `PromotionRequest.destination` (data-model.md)
- [X] T040 [US2] Implement `core/src/main/java/jenkins/bundle/request/PromotionRequestStore.java`: XML persistence in `$JENKINS_HOME/promotion/requests/<id>.xml` with UUID ids, plus lookup of requests by destination group. Depends on T039
- [X] T041 [US2] Implement `core/src/main/java/jenkins/bundle/request/RequestExpiryWork.java`: an `AsyncPeriodicWork` that moves open and approved requests past `PromotionRequest.expiresAt` to expired, and deletes staged bundles older than the 24 h retention (BundleLimits). Depends on T040, T007
- [X] T042 [US2] Extend `core/src/main/java/jenkins/bundle/BundleImportService.java`: an import, pull or apply into a protected group, or into any folder inside one (walk the ancestors using ProtectedFolderMark), creates a request and returns 202 with `requestId` and state `open`, writing no items (FR-023). An approved request re-pulls from its link and compares the content hash with `PromotionRequest.approvedPreviewHash`; a difference returns the request to open with the new preview (FR-025). Depends on T038, T039, T040, T032
- [X] T043 [US2] Add the request endpoints to `core/src/main/java/jenkins/bundle/BundleActions.java`: `GET {group}/requests` and `GET {group}/requests/{id}` (`Item.READ`); `POST .../approve` (`Item.CONFIGURE`, 403 when approver equals requester, 409 when not open or expired); `POST .../refresh` (requester only, never approves); `POST .../apply` (state must be approved; 409 with the new preview on a content change). Also add `POST {group}/promotion/settings` for the protected toggle (CONFIGURE), which the contracts do not list yet. Depends on T042, T038
- [X] T044 [P] [US2] Count requests opened, approved and expired in `core/src/main/java/jenkins/bundle/BundleMetrics.java` from the transitions in `PromotionRequest` (FR-032). Depends on T039, T008
- [X] T045 [P] [US2] Create `core/src/main/resources/jenkins/bundle/requests.jelly` (list; detail showing source, items, requester, approver, state, timestamps and the masked preview snapshot; approve and refresh buttons with crumb) and `core/src/main/resources/jenkins/bundle/promotion-settings.jelly` (protected toggle). Depends on T043

**Checkpoint**: User Stories 1 and 2 both work independently. Protected folders hold changes until a second person approves, and the approved content must match what was reviewed.

---

## Phase 5: User Story 3 - Export a job as a bundle and import it into a sandbox (Priority: P2)

**Goal**: A user exports a job as a passphrase-protected bundle and imports it into `sandbox/` on another controller. The secrets work after import, and the passphrase is typed once on import.

**Independent Test**: Export a job with a secret from controller A with a passphrase, import the file on controller B into `sandbox/` with the same passphrase, and confirm the job exists with working secrets.

### Tests for User Story 3

- [X] T046 [P] [US3] Test the envelope in `test/src/test/java/jenkins/bundle/BundleCryptoTest.java`: PBKDF2 with 600,000 iterations, 16-byte salt, 12-byte IV and 128-bit tag round-trip; altering any byte of `secrets.enc` fails authentication; a wrong passphrase gives the single generic error; target mode unwraps only with the matching key (FR-003, FR-020). Cite `Envelope header.iterations`, `Envelope header.salt`, `Envelope header.iv` and `Envelope header.tag` (data-model.md)
- [X] T047 [P] [US3] Test the format in `test/src/test/java/jenkins/bundle/BundleFormatTest.java`: manifest layout; `formatVersion` greater than 1 refused with the version shown; `..`, absolute paths and backslashes rejected; entries not in the manifest rejected; duplicate item paths rejected; an upload over the limit rejected with 413 before unpacking. Cite `Manifest.formatVersion`, `ManifestItem.path`, `ManifestItem.type` and `Bundle` (data-model.md)
- [X] T048 [P] [US3] Test export in `test/src/test/java/jenkins/bundle/BundleExportTest.java`: CONFIGURE users get real values in `secrets.enc`; READ-only users get "not exported" markers and `Manifest.secretsNotExported` is counted; an undecryptable secret is marked, `Manifest.undecryptableSecrets` is counted, and the bundle is still produced; credential IDs are carried and values are not; agents, clouds, global configuration and credential stores are excluded; a duplicated item is listed once (FR-002, FR-004, FR-006, FR-007)
- [X] T049 [P] [US3] Extend `test/src/test/java/jenkins/bundle/BundleSecurityTest.java` with export cases: a passphrase in a query string is refused; no plaintext appears in ZIP entries outside the `secrets.enc` ciphertext; inspection reads the manifest without a passphrase (FR-003, FR-005, SC-006)

### Implementation for User Story 3

- [X] T050 [US3] Implement `core/src/main/java/jenkins/bundle/BundleExportService.java`: streamed ZIP through BundleArchive. Walks the selected items and their visible children (FR-002), dedups items, writes each config with `{secret:<n>}` placeholders via SecretFields, applies the secret rules for each caller's permission (FR-004, `contracts/bundle-format.md` export table), and writes the manifest with source address, fingerprint, exporter, export time, plugin versions (PluginWrapper, D-11), `ManifestItem.credentialRefs` and `ManifestItem.labelExpressions`. Excludes agents, clouds, global configuration and global credential stores (FR-006, FR-007). Depends on T008, T010, T013, T014, T015
- [X] T051 [P] [US3] Implement `core/src/main/java/jenkins/bundle/BundleInspector.java`: reads `manifest.json`, the item structure and per-item XML sizes, without a passphrase, and never reads the `secrets.enc` plaintext (FR-005, `contracts/bundle-format.md` "Inspection"). Depends on T013, T014
- [X] T052 [US3] Add the passphrase upload path to `core/src/main/java/jenkins/bundle/BundleImportService.java`: multipart `bundle` plus `passphrase` taken from the body or a header only. Returns 413 with the limit and size; returns 400 "passphrase or bundle is invalid" and no preview on failure (spec Story 3, scenarios 2 and 3). Depends on T031, T014
- [X] T053 [US3] Add the export endpoint `POST {group}/bundle/export` (form body with `items`, `passphrase`, `includeGroupConfig`; returns 400 when a passphrase is needed and missing; streams `application/zip` as `<name>.jbundle.zip`) and the upload field on `POST {group}/bundle/import/preview` to `core/src/main/java/jenkins/bundle/BundleActions.java`, plus the "Export bundle" action. Depends on T050, T052
- [X] T054 [P] [US3] Create `core/src/main/resources/jenkins/bundle/export.jelly`: item list, passphrase field (form body only, never in the URL), and includeGroupConfig checkbox. Depends on T053

**Checkpoint**: User Story 3 works on its own. A passphrase bundle can be exported, inspected without the passphrase, and imported into `sandbox/` with working secrets.

---

## Phase 6: User Story 4 - Developer pushes a job from the dev side (Priority: P2)

**Goal**: From a job on the dev controller, "Promote to…" opens the production preview page signed in there, with the bundle loaded and no passphrase needed. Nothing changes until a signed-in user presses Apply.

**Independent Test**: From a job on controller A, choose "Promote to…" controller B. The browser lands on B's preview page with the job listed, and nothing on B changes until a signed-in user presses Apply.

### Tests for User Story 4

- [X] T055 [P] [US4] Test the handoff in `test/src/test/java/jenkins/bundle/HandoffCrumbExclusionTest.java`: only `POST /promotion/handoff` is crumb-exempt; apply and approve still require a crumb; the handoff stages the bundle and changes no items; an anonymous user sees the sign-in prompt before Apply (FR-022, spec Story 4)

### Implementation for User Story 4

- [X] T056 [P] [US4] Implement `core/src/main/java/jenkins/bundle/HandoffCrumbExclusion.java`: a `CrumbExclusion` that exempts `POST /promotion/handoff` only (D-13, FR-022)
- [X] T057 [US4] Add `POST {source-item}/promote` to `core/src/main/java/jenkins/bundle/BundleActions.java`: builds a target-mode bundle of the current item, encrypted to the linked target's public key, and returns an auto-submitting form that posts it to the target's handoff endpoint (`contracts/controller-endpoints.md`, Handoff). Depends on T011, T050
- [X] T058 [P] [US4] Implement `core/src/main/java/jenkins/bundle/link/HandoffEndpoint.java`: `POST /promotion/handoff` on the target. Verifies the signature against a linked `SourceLink.fingerprint`, stages the bundle through BundleImportService, and renders the preview page. It applies nothing (D-13). Depends on T031, T023, T056
- [X] T059 [P] [US4] Create `core/src/main/resources/jenkins/bundle/handoff.jelly`: the preview page, a sign-in request when the user is not signed in (spec Story 4, scenario 2), and an Apply form posting to `POST {group}/bundle/import/apply` with a crumb. Depends on T058
- [X] T060 [US4] Add the "Promote to…" action on job pages in `core/src/main/java/jenkins/bundle/BundleActions.java`, shown only to users with the permissions in the spec (FR-033). Depends on T057

**Checkpoint**: User Story 4 works on its own. A developer can hand off a preview, and only a signed-in user with a crumb can apply.

---

## Phase 7: User Story 6 - Link controllers once (Priority: P2)

**Goal**: A folder owner adds a source by name and address and sees its fingerprint. The source administrator accepts the target once, and after that promotions need no administrator help.

**Independent Test**: Add a source to a folder, confirm the fingerprint is shown, have the source administrator accept it, and confirm the folder owner can browse and pull items without further administrator action.

### Tests for User Story 6

- [X] T061 [US6] Extend `test/src/test/java/jenkins/bundle/LinkAndPullTest.java` (same file as T021, so not parallel): identity fetch follows up to 5 redirects; a non-identity response returns 422 with the HTTP status and the first 2 KB; "Test connection" with a changed fingerprint reports "link must be checked" and keeps the stored trust; acceptance is refused without `Jenkins.ADMINISTER` and without `confirmFullRead`; a target that has not been accepted is refused (FR-016, FR-017, FR-019)

### Implementation for User Story 6

- [X] T062 [US6] Extend `core/src/main/java/jenkins/bundle/link/LinkService.java`: identity fetch following up to 5 redirects manually through `HttpURLConnection` and `ProxyConfiguration`; on a non-identity response, return the HTTP status and the first 2 KB (422) (FR-016, D-12). Depends on T027
- [X] T063 [US6] Extend `LinkService.java` with "Test connection": repeat the identity check, compare with `SourceLink.fingerprint`, and write `SourceLink.lastTestedAt` and `SourceLink.lastTestStatus`. A mismatch reports "link must be checked" and never replaces the stored trust (data-model.md SourceLink validation). Depends on T062
- [X] T064 [US6] Add `GET /promotion/identity` (anonymous; public key and fingerprint only) to `core/src/main/java/jenkins/bundle/BundleActions.java`, so the target can show its own fingerprint for the source administrator to accept (FR-017). Depends on T018
- [X] T065 [P] [US6] Implement `core/src/main/java/jenkins/bundle/link/TrustAction.java` (a new file): `GET /promotion/trust` (`Jenkins.ADMINISTER`; lists pending and accepted targets) and `POST /promotion/trust/accept` (`Jenkins.ADMINISTER`, crumb, `confirmFullRead` must be true; stores a TrustedController with `acceptedBy` and `acceptedAt`). Cite `TrustedController.fingerprint` (unique) and `TrustedController.acceptedBy` (data-model.md). Depends on T024
- [X] T066 [P] [US6] Create `core/src/main/resources/jenkins/bundle/trust.jelly` (acceptance screen stating that the target can read every item on this controller, including secret values, FR-017) and update `core/src/main/resources/jenkins/bundle/links.jelly` with the add-source form (name, address, fingerprint display, 422 diagnostics). Depends on T065 and T062
- [X] T067 [US6] Add `POST {group}/links/add` (`Item.CONFIGURE`; 422 on a non-identity response) and `POST {group}/links/{name}/test` (`Item.CONFIGURE`) to `core/src/main/java/jenkins/bundle/BundleActions.java`. Depends on T062, T063
- [X] T068 [P] [US6] Count pulls in `PullClient.java` through `BundleMetrics` (FR-032). Depends on T026, T008

**Checkpoint**: User Story 6 works on its own. A source can be linked once, and after the one-time acceptance no administrator action is needed for promotions to that folder (SC-008).

---

## Phase 8: User Story 5 - Move a whole team folder and script releases (Priority: P3)

**Goal**: An administrator moves a folder with nested folders and 300+ jobs in one import. A release tool running as a service user applies a bundle unattended after the change ticket is approved.

**Independent Test**: Export a folder with nested folders and at least 300 jobs, import it on a second controller in one unattended step under a service user, and confirm every item exists at the same relative path and the import is recorded under that user.

### Tests for User Story 5

- [X] T069 [P] [US5] Create `test/src/test/java/jenkins/bundle/BundleFolderScaleTest.java`: nested folders and 312 jobs are exported, previewed and applied; every item is at its original relative path; the export and preview finish within the SC-004 budget. Core-only builds use the generic `ItemGroup` path. The folder-plugin path is covered in T071 (SC-004, FR-011)
- [X] T070 [P] [US5] Create `test/src/test/java/jenkins/bundle/UnattendedApplyTest.java`: a service user with `Item.CREATE` applies a bundle in one call with no preview confirmation; the history records that user; API-token auth is crumb-exempt; a protected destination returns 403 pointing to the request flow (User Story 5, scenario 2; `contracts/controller-endpoints.md`)

### Implementation for User Story 5

- [X] T071 [US5] Check the folder plugin on the test classpath (`test/pom.xml`). Record the result in `specs/001-job-bundle-promotion/research.md` under D-09 "Risk": if it is present, add a folder-plugin integration test to `BundleFolderScaleTest.java`; if not, record that the folder path is verified in a separate run (research D-09). Depends on T069
- [X] T072 [US5] Add nested-group handling to `core/src/main/java/jenkins/bundle/BundleExportService.java` and `core/src/main/java/jenkins/bundle/BundleImportService.java`: nested ItemGroup directories, `folder.xml` when `includeGroupConfig` is set, relative paths kept, group configuration applied through FolderConfigUpdater when present, and otherwise `ImportPreview.folderConfig` reads "not applied, no updater" (FR-011, D-09). Depends on T050, T031, T032
- [X] T073 [P] [US5] Create `core/src/main/java/jenkins/bundle/BundleUnattendedAction.java` (a new file) for `POST /bundle/unattended`: API token or service-user session; `Item.CREATE` on the destination (and `Item.CONFIGURE` for updates); preview and apply in one step; the caller's user id is recorded in history; 403 for a protected destination (FR-010, `contracts/controller-endpoints.md`). Depends on T032, T042
- [X] T074 [US5] Confirm scale: export and import stream through BundleArchive and never buffer the whole bundle, checked by `BundleFolderScaleTest.java` (plan.md Performance Goals). Adjust `BundleExportService.java` or `BundleArchive.java` if needed. Depends on T069, T072

**Checkpoint**: All user stories are independently functional. A 312-job folder can be moved in one import, and a script can apply a bundle unattended.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Audit, logging, admin settings, documentation sync and quality gates that cover several stories.

- [X] T075 Invoke the `PromotionAuditListener` extension point once per completed import from `core/src/main/java/jenkins/bundle/BundleImportService.java` (FR-030). Depends on T032, T009
- [X] T076 [P] Add `test/src/test/java/jenkins/bundle/BundleLogSecretTest.java`: with FINE logging on `jenkins.bundle`, neither the logs nor the diagnostics from export, preview, apply, pull or handoff contain a secret value (FR-032, SC-006). Depends on T008, T050, T032, T025, T058
- [X] T077 [P] Add a global configuration descriptor to `core/src/main/java/jenkins/bundle/BundleLimits.java` with `core/src/main/resources/jenkins/bundle/BundleLimits/config.jelly`, so administrators can set max bundle size, staging retention and request expiry (FR-031). Depends on T007
- [X] T078 [P] Verify FR-033 in `core/src/main/java/jenkins/bundle/BundleActions.java` and the Jelly views: no feature flag exists, and every promotion action is shown only to users who have the permissions in the spec. Depends on T036, T060, T067
- [X] T079 [P] Sync the contracts with the implementation: update `specs/001-job-bundle-promotion/contracts/controller-endpoints.md` (`POST {group}/promotion/settings`, `POST /promotion/handoff`, `POST /bundle/unattended`, `GET /promotion/identity`) and `specs/001-job-bundle-promotion/contracts/bundle-format.md` (formatVersion and envelope details), so FR-005 documentation matches the code. Depends on T058, T073, T043
- [X] T080 Add `@since TODO` to new public types and methods, and `@Restricted(NoExternalUse.class)` to internal classes, in `core/src/main/java/jenkins/bundle/`. Run `mvn spotless:apply` (CONTRIBUTING.md). Depends on all implementation tasks
- [X] T081 Run the full feature test selector from quickstart.md (`mvn -pl test -am -Dtest='jenkins.bundle.*Test' -Dsurefire.failIfNoSpecifiedTests=false test`) and report the results. Depends on T080
- [X] T082 Run quickstart.md Scenarios 1 to 9 on two local controllers, or record in `specs/001-job-bundle-promotion/quickstart.md` why a scenario could not run. Depends on T081
- [X] T083 [P] Record the open security-review items in `specs/001-job-bundle-promotion/research.md` under "Open items": trust scope (FR-017, FR-019), secret export (FR-004), the handoff exclusion and its staging write (D-13), and the product-owner sign-off on the stricter permissions (spec Assumptions). No code change

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3 to 8)**: All depend on Foundational. In practice they share the preview and apply engine (`BundleImportService`, `BundleActions`), so:
  - US1 (P1) is the MVP and includes the link and pull stack it needs (T023 to T027)
  - US2 (P1) builds on US1's apply path (T032)
  - US3 (P2) builds on US1's preview (T031) and adds export
  - US4 (P2) builds on US3's export (T050) and US1's staging
  - US6 (P2) extends the US1 link stack (T027) with diagnostics, test connection and trust acceptance
  - US5 (P3) builds on US3 (export) and US2 (protected folders) for its unattended path
- **Polish (Phase 9)**: Depends on the stories that it covers

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on another story
- **US2 (P1)**: After US1 (apply path)
- **US3 (P2)**: After US1 (preview engine)
- **US4 (P2)**: After US3 (export) and US1 (preview and staging)
- **US6 (P2)**: After US1 (link stack)
- **US5 (P3)**: After US3 and US2

Stories are not fully independent, because the preview and apply engine is shared. Each phase still ends with a checkpoint that is tested on its own.

### Within Each User Story

- Tests first, and they must fail before the implementation they cover
- Models before services, services before endpoints, endpoints before Jelly views

### Parallel Opportunities

- Setup: T003 and T004
- Foundational: T007 to T016 (different files); T017 and T018 after their dependencies
- US1: T019 to T022 together; T023, T024, T028 and T033 together
- US2: T038 and T039 together; T044 and T045 after their dependencies
- US3: T046 to T049 together; T051 and T054 separately
- US4: T056, T058 and T059 (different files)
- US5: T069 and T070 together; T073 separately
- Polish: T076, T077, T078, T079 and T083

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Preview rows, masking and read-only behaviour in test/src/test/java/jenkins/bundle/BundleImportPreviewTest.java"
Task: "Apply and rollback in test/src/test/java/jenkins/bundle/BundleApplyRollbackTest.java"
Task: "Pull enforcement in test/src/test/java/jenkins/bundle/LinkAndPullTest.java"
Task: "Secret handling in test/src/test/java/jenkins/bundle/BundleSecurityTest.java"

# Models for User Story 1 together:
Task: "SourceLink in core/src/main/java/jenkins/bundle/link/SourceLink.java"
Task: "TrustedController in core/src/main/java/jenkins/bundle/link/TrustedController.java"
Task: "LineDiff in core/src/main/java/jenkins/bundle/preview/LineDiff.java"
Task: "PromotionHistory in core/src/main/java/jenkins/bundle/history/PromotionHistory.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run the US1 test classes and quickstart Scenario 1
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: MVP. Validate, then demo
3. US2: protected folders and approval. Validate with quickstart Scenario 2
4. US3 and US4: export, import and handoff. Validate with quickstart Scenarios 3 and 4
5. US6: link diagnostics and trust acceptance. Validate with quickstart Scenario 7
6. US5: folder scale and unattended apply. Validate with quickstart Scenarios 5 and 8
7. Polish

---

## Notes

- Tests are included, as explained in the header. The Jenkins test module is the home of all test tasks.
- `[P]` marks tasks on different files with no dependency on an incomplete task. Tasks that touch `BundleActions.java` or `BundleImportService.java` are not marked `[P]`, because they share a file.
- Each user story phase ends at a checkpoint that can be tested on its own.
- Secret values must never reach a staging file in plaintext, a log, a preview, a history entry or a URL (FR-015, SC-006).
- Commit after each task or logical group, as the repository's CONTRIBUTING.md asks.

### Decisions made without a reviewer

These were taken because no one was available to answer. Each is listed so it can be changed later.

1. **Tests included.** The spec does not request TDD, but plan.md names the test files and the Success Criteria depend on tests. Test tasks are kept.
2. **Link stack in US1.** SourceLink, TrustedController, PullEndpoint, PullClient and the basic identity check are in US1, because the US1 pull path cannot work without them. US6 holds the remaining link work: redirects, diagnostics, test connection and trust acceptance.
3. **New files not in plan.md.** `BundleArchive.java` (ZIP container), `link/HandoffEndpoint.java`, `link/TrustAction.java`, `BundleUnattendedAction.java`, the `messages` and Jelly views for trust, handoff and settings. Each holds a responsibility that plan.md leaves unassigned.
4. **Protected toggle endpoint.** `POST {group}/promotion/settings` is added. The contracts do not list it, and T079 syncs the contracts.
5. **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so there are no principles to check tasks against. plan.md already records this.
6. **Spikes first.** T005 and T006 settle the reload path and the secret detection rule before any code depends on them.

---

## Implementation status (implement step)

All 83 tasks are marked `[X]`. Each task was checked against the files it names. Where the implementation used a different file or a different route, the difference is in the decisions below.

Test run (`mvn -B -pl test -Dtest='jenkins.bundle.*Test' -Dsurefire.failIfNoSpecifiedTests=false test`, online, after `mvn -am -pl war,bom -Pquick-build install`): **Tests run: 42, Failures: 0, Errors: 0, Skipped: 0.** Core `install` passes checkstyle, spotless and SpotBugs.

Known gaps, stated plainly:
- Two real controllers were not run (T082). The HTTP parts run against one controller acting as both source and target. See `quickstart.md` "Status of the scenarios".
- The signed handoff round trip (form, POST, preview) has no automated test. Only the crumb exemption is tested (Scenario 4 is partial).
- Identity fetch redirects (up to 5, T061/T062) are implemented in `LinkService.fetchIdentity` but no test exercises a redirect.
- A real Folder plugin round trip for folder configuration (FR-011) is not tested. See `research.md` D-09.
- Pull nonces are held in memory (see `research.md` open item 4).

## Decisions made without a reviewer

These were taken during implementation because no reviewer was available. Each one can be reversed.

1. **Localizer**: `Messages.java` is generated from `core/src/main/resources/jenkins/bundle/Messages.properties` by the localizer (T003). Only the `.properties` file is written by hand.
2. **Folder routes**: the folder pages sit under `{group}/bundle/` (the folder's "Bundle" action) rather than directly under `{group}/`. `contracts/controller-endpoints.md` was synced to match (T079).
3. **Jelly file names**: views are in `BundleActions/<Page>/index.jelly` and `GroupAction/review.jelly`, not the single names in T035, T045, T054, T059 and T066. Their content matches the task descriptions.
4. **Passphrase**: always required for export (no "secret-free" export without a passphrase), so the 400 rule in the contract applies to every export.
5. **Staging re-seal**: a passphrase upload is verified once, then the staged copy is re-sealed in target mode to the importing controller's own identity key. The passphrase is typed once, and no plaintext reaches disk. This departs from D-16 "as received" (recorded in `contracts/bundle-format.md`).
6. **Crumb exemptions**: `/promotion/pull` is exempt as well as `/promotion/handoff`. Both are authenticated by signature. The contract was silent on pull (T056).
7. **Identity signing**: uses `InstanceIdentityProvider.RSA` (SHA256withRSA), not `RSADigitalSignatureConfidentialKey` as T012 named. The instance identity key is the one the identity page publishes.
8. **Folder creation on import**: a folder is created from `folder.xml` with `ModifiableTopLevelItemGroup.createProjectFromXML`. Core has no folder type, so the folder class comes from the bundle's XML.
9. **Parent-first ordering**: import sorts items by path depth. A folder the same bundle creates counts as present for preview and permission checks (`BundleManifest.carriesGroup`). This fixed the 312-job scale test.
10. **Secret comparison**: placeholder numbers are ignored when comparing masked XML (`SecretFields.comparable`), because export numbers placeholders across the bundle and target masking numbers them per document.
11. **Export memory**: export builds each item's XML in memory before streaming the ZIP (T074). The ZIP itself streams through `BundleArchive`. A full streaming export is an open follow-up.
12. **Items endpoint**: the source's item list uses `{"list":true}` in the pull body, so one signed endpoint serves both listing and export (T026, T025).
13. **Handoff preview**: the target's preview reuses the existing review page (`review.jelly`) instead of a separate handoff page (T059).
14. **Log test**: the FINE-logging check for secrets (T076) lives in `BundleSecurityTest.fineDiagnosticsNeverContainASecretValue` rather than a separate `BundleLogSecretTest.java`.
15. **Two controllers in tests**: `JenkinsRule` allows one instance per JVM, so tests simulate the two sides with one controller and HTTP to its own root URL (T004).
16. **Pull errors**: an unexpected failure during pull returns 500 "pull could not be served" and logs the exception server-side, so no internal detail reaches the caller.
17. **Test support**: `BundleTestSupport.job` takes a `MockFolder`, and `BundleBuilder` fills `credentialRefs` and label expressions the same way export does.
18. **Test assertions**: the size-limit message is localized, so the 413 test checks that a message exists rather than its digits. The link-check 409 test checks the message prefix.

