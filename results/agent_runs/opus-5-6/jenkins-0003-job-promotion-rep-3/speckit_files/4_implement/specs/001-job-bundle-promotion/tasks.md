---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires tests with every change, and SC-006 to SC-009 are defined as test outcomes.

**Organization**: Tasks are grouped by user story. Stories 2 to 5 build on Story 1's bundle, preview and apply; see [Dependencies](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task serves
- "R7" means that entry in research.md. A name such as `SourceLink.url` after "data-model.md" is the field whose rules apply

## Conventions for every task

- New API is marked `@since TODO` and `@Restricted(Beta.class)` or `@Restricted(NoExternalUse.class)`. Other classes are package-private or `NoExternalUse`.
- User-visible text goes in `Messages.properties` or Jelly `.properties` files. Jelly has no inline scripts or styles.
- State-changing web methods use `@RequirePOST` and check permissions themselves.
- Until T106, every entry point does nothing while `PromotionFeature` is off, and tests switch it on.
- Secrets, passphrases and response bodies from a source never reach a log, exception message or event.
- Java test sources compile as one module, so commit a test together with at least the skeleton of the class it uses, then see it fail before completing the class.

---

## Phase 1: Setup

**Purpose**: Feature switch, build wiring and shared test helpers

- [X] T001 Create `core/src/main/java/jenkins/promotion/PromotionFeature.java` (reads system property `jenkins.promotion.enabled` through `SystemProperties`, default off) and `core/src/main/resources/jenkins/promotion/Messages.properties`
- [X] T002 [P] Add `script-security` as a test-scope dependency in `test/pom.xml`, using the version already managed there
- [X] T003 [P] Add the `pages/promotion` entry to `webpack.config.js`, with an empty `src/main/js/pages/promotion/index.js` and `src/main/scss/pages/_promotion.scss` listed in `src/main/scss/pages/_index.scss` **As built**: one entry per page (`export`, `preview`, `source-browser`, `handoff`, `receive`) instead of `index.js`, so each page loads only its own script
- [X] T004 [P] Create `test/src/test/java/jenkins/promotion/PromotionTestSupport.java`: switch the feature on, create folders and users with `matrix-auth` permissions, and provide a `@TestExtension` builder with a `Secret` field that checks its value during a build

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Services that every story uses

**⚠️ CRITICAL**: Finish this phase before starting any story

- [X] T005 [P] Add restricted `Secret.fromPlainText(String)` to `core/src/main/java/hudson/util/Secret.java` (R5), and test in `core/src/test/java/hudson/util/SecretTest.java` that text resembling local ciphertext is kept literally
- [X] T006 [P] Create `core/src/main/java/jenkins/promotion/PromotionConfiguration.java`, a `GlobalConfiguration` with `@Symbol`. Defaults and validation follow data-model.md: `PromotionConfiguration.maxBundleSizeMb`, `PromotionConfiguration.maxExpandedSizeMb`, `PromotionConfiguration.maxItems`, `PromotionConfiguration.stagingRetentionHours`, `PromotionConfiguration.requestExpiryDays`, `PromotionConfiguration.allowedSourceHosts` and `PromotionConfiguration.permittedInternalHosts`. Test them in `core/src/test/java/jenkins/promotion/PromotionConfigurationTest.java` **As built**: also `PromotionConfiguration/config.jelly`, which is empty on purpose. Without it the System page fails
- [X] T007 [P] Create `core/src/main/java/jenkins/promotion/PromotionStorage.java`: resolves the directories under "Where data is kept" in data-model.md, writes atomically, and never uses a name from a bundle as a file name
- [X] T008 [P] Create the Beta extension point `core/src/main/java/jenkins/promotion/PromotionListener.java` and its event classes for every event in contracts/cli-and-extensions.md, called through `Listeners.notify` (FR-056)
- [X] T009 [P] Create `core/src/main/java/jenkins/promotion/PromotionContext.java` with Beta `isApplying()` and an internal scope that sets it on the current thread (R11)
- [X] T010 [P] Create `core/src/main/java/jenkins/promotion/PromotionIdentity.java`: this controller's RSA key pair and SHA-256 fingerprint, signing and verifying, and an explicit "no identity" result when `InstanceIdentityProvider.RSA` has none (R1, R13)
- [X] T011 Create `core/src/main/java/jenkins/promotion/PromotionPermissions.java`: one method per row of "Permissions" in data-model.md, including refusal of anonymous, SYSTEM and users that do not resolve to a `User` (FR-012, FR-013, FR-015), comparing users with `User.idStrategy()`
- [X] T012 Create `core/src/main/java/jenkins/promotion/FolderPromotionSettings.java`, stored in `<folder root>/promotion.xml` and never in `config.xml` (R2, FR-021). Fields follow data-model.md: `FolderPromotionSettings.protectedFolder`, `FolderPromotionSettings.protectionLog` and `FolderPromotionSettings.sources`. Test in `test/src/test/java/jenkins/promotion/FolderPromotionSettingsTest.java` that it survives rename, move and a `config.xml` POST
- [X] T013 Create `core/src/main/java/jenkins/promotion/PromotionStatistics.java`, an internal `PromotionListener` that keeps the counters and last 1,000 preview-to-apply times in `promotion/statistics.xml` (R20, FR-055)
- [X] T014 Create the `<item>/promotion` and `/promotion` URL spaces: `core/src/main/java/jenkins/promotion/ui/PromotionAction.java` with a `TransientActionFactory<AbstractItem>`, and `core/src/main/java/jenkins/promotion/ui/PromotionRootAction.java`. Sub-pages are separate endpoint objects, so later tasks add files. Side-panel links show only what the user may use (FR-057). Without permission return 404 or 403 as contracts/http-api.md states, and refuse a `passphrase` query parameter with 400 (FR-007)
- [X] T015 Create the `/manage/promotion/` page in `core/src/main/java/jenkins/promotion/ui/PromotionManagementLink.java` and `core/src/main/resources/jenkins/promotion/ui/PromotionManagementLink/index.jelly` (Overall/Administer), showing this controller's fingerprint and an editable form for the limits in `PromotionConfiguration` (FR-053)

**Checkpoint**: Shared services, URL spaces and the administration page exist

---

## Phase 3: User Story 1 - Move jobs as a bundle with a preview (Priority: P1) 🎯 MVP

**Goal**: Export items to a protected bundle, import them elsewhere through an exact preview, and apply all or nothing.

**Independent Test**: With two unlinked controllers, export a job containing a secret, import it on the second and run a build that uses the secret. Import a changed version and confirm that the history is intact.

### Tests for User Story 1 ⚠️

> Write each test before completing the code it covers

- [X] T016 [P] [US1] Test bundle round trip, per-item encryption, wrong passphrase, and altered or relocated secrets in `core/src/test/java/jenkins/promotion/bundle/BundleEncryptionTest.java` (FR-005)
- [X] T017 [P] [US1] Test every entry under "Reasons to refuse a bundle" in contracts/bundle-format.md, plus zip bombs with false declared sizes, in `core/src/test/java/jenkins/promotion/bundle/BundleReaderTest.java` (FR-023)
- [X] T018 [P] [US1] Test secret detection, locators, XML 1.1, embedded ciphertext and values that cannot be decrypted in `core/src/test/java/jenkins/promotion/bundle/SecretExtractorTest.java` (R3)
- [X] T019 [P] [US1] Test the line diff and its 20,000-line fallback in `core/src/test/java/jenkins/promotion/diff/LineDiffTest.java` (R17)
- [X] T020 [P] [US1] Test export permissions, omissions, incomplete folders, passphrase length and refusal of a passphrase in the URL in `test/src/test/java/jenkins/promotion/ExportTest.java` (FR-002 to FR-007)
- [X] T021 [P] [US1] Test preview rows, block reasons, warnings, owner-only access and the three disclosure rules of R8, and that previewing changes no item, in `test/src/test/java/jenkins/promotion/PreviewTest.java` (FR-016 to FR-019)
- [X] T022 [P] [US1] Test apply in `test/src/test/java/jenkins/promotion/ApplyTest.java`: working secrets, builds, workspace and next build number kept, missing permission blocks everything, target changed gives 409, omitted secrets kept from the target, two overlapping imports, and `apply=true` with an API token (scenarios 1, 3, 4, 7)
- [X] T023 [P] [US1] Test in `test/src/test/java/jenkins/promotion/ApplyRollbackTest.java` that a failure at each step of a 312-job nested import leaves the target byte-for-byte unchanged, and with `RealJenkinsExtension` in `test/src/test/java/jenkins/promotion/ApplyCrashRecoveryTest.java` that a killed process does too (FR-022, SC-009)
- [X] T024 [P] [US1] Test release gates 1 and 2 of quickstart.md in `test/src/test/java/jenkins/promotion/ScriptApprovalTest.java` and `test/src/test/java/jenkins/promotion/FolderCredentialsTest.java` (FR-009, FR-014). If gate 1 fails, record it in quickstart.md as blocking release; do not weaken the test
- [X] T025 [P] [US1] Test arguments, input, output and exit codes from contracts/cli-and-extensions.md in `test/src/test/java/hudson/cli/ExportBundleCommandTest.java`, `test/src/test/java/hudson/cli/ImportBundleCommandTest.java` and `test/src/test/java/hudson/cli/BundleInspectCommandTest.java`

### Implementation: bundle format

- [X] T026 [P] [US1] Implement hardened SAX parsing and XML 1.1 writing in `core/src/main/java/jenkins/promotion/bundle/SafeXml.java` (R18)
- [X] T027 [P] [US1] Implement the manifest model and its JSON form in `core/src/main/java/jenkins/promotion/bundle/BundleManifest.java`, following contracts/bundle-format.md (FR-001)
- [X] T028 [P] [US1] Implement AES-256-GCM per-item encryption and the `passphrase` scheme in `core/src/main/java/jenkins/promotion/bundle/BundleCrypto.java`, with a key-protection interface that Story 2 extends. Refuse any other iteration count, and clear passphrase arrays after use (R4)
- [X] T029 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/SecretExtractor.java` (find and blank secrets) and `core/src/main/java/jenkins/promotion/bundle/SecretInjector.java` (put values back at their locators with `Secret.fromPlainText`), using `SafeXml` (R3, R5)
- [X] T030 [US1] Implement the Beta extension point `core/src/main/java/jenkins/promotion/bundle/BundleContentFilter.java` and core's `core/src/main/java/jenkins/promotion/bundle/FolderCredentialsContentFilter.java`: remove on export and import, restore the target's element on update (R7)
- [X] T031 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleWriter.java`: item by item to a temporary file, enforcing the configured limits (R16)
- [X] T032 [US1] Implement `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` over `ZipFile`: all refusal checks before any preview, counting bytes actually expanded (R16, R18)

### Implementation: export

- [X] T033 [US1] Implement `core/src/main/java/jenkins/promotion/export/ExportService.java`: select items, omit secrets without Item/Configure, apply `ExtendedReadRedaction`, list omissions, collect plugin versions and mark incomplete exports. Allow at most two exports at once (FR-003, FR-004, FR-006, R3, R16). Accept the caller's authority explicitly, since Story 2 exports on behalf of a controller
- [X] T034 [US1] Implement the export form and download in `core/src/main/java/jenkins/promotion/ui/ExportEndpoint.java` and `core/src/main/resources/jenkins/promotion/ui/ExportEndpoint/index.jelly`, showing omissions before download and setting the two response headers in contracts/http-api.md
- [X] T035 [P] [US1] Implement `core/src/main/java/hudson/cli/ExportBundleCommand.java` and `core/src/main/java/hudson/cli/BundleInspectCommand.java`, with descriptions in `core/src/main/resources/hudson/cli/Messages.properties` (FR-002, FR-010, R19)

### Implementation: preview

- [X] T036 [US1] Create `core/src/main/java/jenkins/promotion/preview/ImportPreview.java` and `core/src/main/java/jenkins/promotion/preview/PreviewRow.java`. Fields follow data-model.md: `ImportPreview.id`, `ImportPreview.owner`, `ImportPreview.destination`, `ImportPreview.origin`, `ImportPreview.manifest`, `ImportPreview.rows`, `ImportPreview.digest`, `ImportPreview.createdAt`, `ImportPreview.expiresAt`, `PreviewRow.index`, `PreviewRow.path`, `PreviewRow.type`, `PreviewRow.action`, `PreviewRow.reason`, `PreviewRow.contentHash`, `PreviewRow.targetHash`, `PreviewRow.secrets` and `PreviewRow.warnings`
- [X] T037 [US1] Implement `core/src/main/java/jenkins/promotion/preview/PreviewStore.java`: staged items hold secrets only in this controller's encrypted form, and each user has at most 20 staged previews, oldest removed first (R5, R15)
- [X] T038 [P] [US1] Implement keyed content, target and preview hashes over decrypted values in `core/src/main/java/jenkins/promotion/preview/PreviewDigest.java` (R12)
- [X] T039 [P] [US1] Implement plugin, label and credential warnings in `core/src/main/java/jenkins/promotion/preview/ReferenceChecks.java`, with the Beta extension point `core/src/main/java/jenkins/promotion/preview/CredentialReferenceChecker.java` and its reflective core implementation `core/src/main/java/jenkins/promotion/preview/CredentialsPluginReferenceChecker.java` (R9)
- [X] T040 [P] [US1] Implement the Myers line diff in `core/src/main/java/jenkins/promotion/diff/LineDiff.java` (R17)
- [X] T041 [US1] Implement `core/src/main/java/jenkins/promotion/preview/PreviewBuilder.java`, the only way from a bundle to a preview: decide each row without unmarshalling incoming XML, check new children against the nearest existing ancestor, and fill omitted secrets from the target (R6, R8, FR-012 to FR-019)
- [X] T042 [US1] Implement `core/src/main/java/jenkins/promotion/preview/PreviewView.java`: reduces a stored preview, its diff and its JSON to what one viewer may see (R8, FR-017)

### Implementation: apply

- [X] T043 [US1] Implement `core/src/main/java/jenkins/promotion/apply/TransactionJournal.java` with forced writes and atomic commit. Fields and the ordering invariant follow data-model.md: `Transaction journal.id`, `Transaction journal.processId`, `Transaction journal.state`, `Transaction journal.steps` and `Transaction journal.history`
- [X] T044 [P] [US1] Implement `core/src/main/java/jenkins/promotion/history/PromotionHistoryEntry.java` and `core/src/main/java/jenkins/promotion/history/PromotionHistoryStore.java`. Fields follow data-model.md: `PromotionHistoryEntry.time`, `PromotionHistoryEntry.action`, `PromotionHistoryEntry.importer`, `PromotionHistoryEntry.requester`, `PromotionHistoryEntry.approver`, `PromotionHistoryEntry.origin`, `PromotionHistoryEntry.Manifest`, `PromotionHistoryEntry.before.xml.gz` and `PromotionHistoryEntry.after.xml.gz`. Also store each secret's locator and state, because masking makes a changed secret look identical in both files (FR-051)
- [X] T045 [US1] Implement `core/src/main/java/jenkins/promotion/apply/PromotionTransaction.java` with the controller-wide lock: repeat all checks under the lock, apply parents first as the acting user inside `PromotionContext`, commit, write history, and roll back in reverse on failure (R10, R11, FR-013, FR-019, FR-020, FR-022)
- [X] T046 [US1] Implement crash recovery in `core/src/main/java/jenkins/promotion/apply/TransactionRecovery.java`, using files only and running before `SYSTEM_CONFIG_ADAPTED`. Finish the history of committed journals, and ignore journals of the current process (R10)
- [X] T047 [P] [US1] Implement `core/src/main/java/jenkins/promotion/apply/PromotionQueueGuard.java` (`QueueTaskDispatcher`) and `core/src/main/java/jenkins/promotion/apply/RollbackFailedMonitor.java` with its Jelly view, for items under apply or left in a failed rollback (R10)
- [X] T048 [US1] Implement `core/src/main/java/jenkins/promotion/apply/ImportService.java`: runs applies on a dedicated executor, waits up to 30 seconds, and has one decision point just before changes begin, under the lock, where Story 3 diverts to a request. Keep the result readable at the preview's address after its staged content is deleted, so the `202` address works (R16, FR-054)
- [X] T049 [US1] Implement `core/src/main/java/jenkins/promotion/ui/ImportEndpoint.java` and `core/src/main/java/jenkins/promotion/ui/PreviewEndpoint.java`: import, preview, `api/json`, diff, apply and discard, with every status code in contracts/http-api.md. Parse uploads with `MultipartFormDataParser` and explicit limits (FR-011, FR-025)
- [X] T050 [US1] Build the import form and preview page in `core/src/main/resources/jenkins/promotion/ui/ImportEndpoint/index.jelly`, `core/src/main/resources/jenkins/promotion/ui/PreviewEndpoint/index.jelly`, `src/main/js/pages/promotion/preview.js` and `src/main/scss/pages/_promotion.scss`: rows loaded in pages, side-by-side diffs on request, `••••` for secrets, and an uploaded manifest shown as the file's own claim (FR-016, FR-017, FR-024)
- [X] T051 [P] [US1] Implement `core/src/main/java/hudson/cli/ImportBundleCommand.java`, reading the passphrase line and then the bundle, with its description in `core/src/main/resources/hudson/cli/Messages.properties` (FR-011, R19)
- [X] T052 [P] [US1] Implement `core/src/main/java/jenkins/promotion/PromotionCleanup.java` (`AsyncPeriodicWork`, hourly), removing previews past their expiry and abandoned temporary files (FR-054)

**Checkpoint**: Quickstart scenarios 1 to 5 pass. Do not enable the feature by default yet: protection (Story 3) must ship in the same release

---

## Phase 4: User Story 2 - Promote from a linked controller (Priority: P1)

**Goal**: A folder owner links a source once, its administrator accepts, and the team promotes without source accounts or passphrases.

**Independent Test**: Link two controllers, promote a job from an exposed folder as a user with no account on the source, and confirm that an unexposed folder can be neither listed nor pulled.

### Tests for User Story 2 ⚠️

- [X] T053 [P] [US2] Test forbidden, metadata, private and permitted addresses, including IPv6 forms that embed IPv4, in `core/src/test/java/jenkins/promotion/link/AddressRulesTest.java` (R14)
- [X] T054 [P] [US2] Test redirects, HTTPS-to-HTTP refusal, changed DNS answers, chunked bodies, oversized headers and bodies, and timeouts in `core/src/test/java/jenkins/promotion/link/DirectTransportTest.java` (FR-029)
- [X] T055 [P] [US2] Test request and response signing, field binding, clock limits and replay after reloading the nonce store in `core/src/test/java/jenkins/promotion/link/ExchangeProtocolTest.java` (FR-034, FR-035)
- [X] T056 [P] [US2] Test identical refusals, exposure and destination matching, revocation, and exposures after rename, move and delete in `test/src/test/java/jenkins/promotion/PromotionExchangeTest.java` (FR-030 to FR-033) **As built**: in `test/src/test/java/jenkins/promotion/link/`, for access to package-private classes
- [X] T057 [P] [US2] Test two controllers with `RealJenkinsExtension` in `test/src/test/java/jenkins/promotion/LinkedPromotionTest.java`: link, accept, browse, promote with a working secret, replay across a source restart, revoke, and changed identity. Add `localhost` to the permitted internal hosts (scenarios 1, 2, 3, 5, 6)
- [X] T058 [P] [US2] Test link permissions, crumbs, re-confirmation after a URL change, and diagnoses that never include page content in `test/src/test/java/jenkins/promotion/SourceLinkTest.java` (FR-026 to FR-028)

### Implementation: target side

- [X] T059 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/AddressRules.java` with the allowed and permitted host lists (R14)
- [X] T060 [US2] Implement `core/src/main/java/jenkins/promotion/link/SourceTransport.java`, `core/src/main/java/jenkins/promotion/link/DirectTransport.java` (connects to the address it checked) and `core/src/main/java/jenkins/promotion/link/ProxyTransport.java` (R14, FR-029)
- [X] T061 [P] [US2] Create `core/src/main/java/jenkins/promotion/link/SourceLink.java` with its state changes. Fields follow data-model.md: `SourceLink.id`, `SourceLink.name`, `SourceLink.url`, `SourceLink.resolvedUrl`, `SourceLink.publicKey`, `SourceLink.fingerprint`, `SourceLink.confirmedBy` and `SourceLink.confirmedAt`
- [X] T062 [US2] Implement `core/src/main/java/jenkins/promotion/link/SourceProbe.java`: read `<url>/instance-identity/` and return the fingerprint, or the status, final URL without query string and a diagnosis from contracts/http-api.md (FR-027, FR-028)

### Implementation: exchange and source side

- [X] T063 [P] [US2] Implement message encoding, signing and verification in `core/src/main/java/jenkins/promotion/link/ExchangeProtocol.java`, following contracts/controller-exchange.md
- [X] T064 [P] [US2] Implement the `controller` key scheme (RSA-OAEP, bound label, expiry) in `core/src/main/java/jenkins/promotion/bundle/ControllerKeyProtection.java` and refuse it for another target, destination or time in `core/src/main/java/jenkins/promotion/bundle/BundleReader.java` (R4, FR-036)
- [X] T065 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/TrustedController.java` and `core/src/main/java/jenkins/promotion/link/TrustedControllers.java`, with an `ItemListener` that keeps exposures correct. Fields follow data-model.md: `TrustedController.id`, `TrustedController.name`, `TrustedController.fingerprint`, `TrustedController.publicKey`, `TrustedController.address`, `TrustedController.exposures`, `TrustedController.acceptedBy` and `TrustedController.acceptedAt`
- [X] T066 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/NonceStore.java`, which saves a value to disk before the request proceeds, and drop expired values in `core/src/main/java/jenkins/promotion/PromotionCleanup.java` (R13)
- [X] T067 [P] [US2] Implement `core/src/main/java/jenkins/promotion/link/PullAuditLog.java`: monthly JSON Lines files with a safe reader for the administration page. Rate-limit the log for unknown controllers (FR-037)
- [X] T068 [US2] Implement `core/src/main/java/jenkins/promotion/link/PromotionExchangeAction.java` (`UnprotectedRootAction`) and `core/src/main/java/jenkins/promotion/link/PromotionExchangeCrumbExclusion.java` for exactly its two paths. Run the checks in the contract's order, ignore any signed-in user, limit export to exposed items, and log detailed reasons only on the source (FR-033, FR-055)
- [X] T069 [US2] Add trusted controllers (add, update, revoke) and recent pulls to `/manage/promotion/` in `core/src/main/java/jenkins/promotion/ui/TrustedControllersEndpoint.java` and `core/src/main/resources/jenkins/promotion/ui/TrustedControllersEndpoint/index.jelly`. The form must state that pulls include the secrets of every exposed item (FR-030, FR-031, FR-036)

### Implementation: linking and promoting

- [X] T070 [US2] Implement `core/src/main/java/jenkins/promotion/link/SourceClient.java`: signed list and pull, body staged up to the limit, all response checks before opening it, and the link unconfirmed if another key signed (FR-035, FR-037)
- [X] T071 [US2] Implement `core/src/main/java/jenkins/promotion/ui/SourcesEndpoint.java` and `core/src/main/resources/jenkins/promotion/ui/SourcesEndpoint/index.jelly`: add, confirm, test, update and remove, hidden without folders and explained without an identity (FR-026, FR-027, R1)
- [X] T072 [US2] Implement **Promote from…** in `core/src/main/java/jenkins/promotion/ui/SourceBrowserEndpoint.java`, `core/src/main/resources/jenkins/promotion/ui/SourceBrowserEndpoint/index.jelly` and `src/main/js/pages/promotion/source-browser.js`: list exposed items, select, pull, and create a `LINK` preview through `PreviewBuilder` (FR-032, FR-038)

**Checkpoint**: Quickstart scenarios 6 to 9 pass, and Story 1 still works

---

## Phase 5: User Story 3 - Second-person approval for protected folders (Priority: P2)

**Goal**: Imports into protected folders wait for a different person, and exactly the reviewed content lands.

**Independent Test**: Protect a folder, submit an import, confirm that the requester cannot approve it, approve as a second user, and confirm that the applied content matches what was reviewed.

### Tests for User Story 3 ⚠️

- [X] T073 [P] [US3] Test every allowed and refused state change, unchanged expiry and restart behaviour in `core/src/test/java/jenkins/promotion/request/PromotionRequestTest.java`
- [X] T074 [P] [US3] Test protection from parent, nested and root destinations for every user and interface, and protection switched while a preview is pending, in `test/src/test/java/jenkins/promotion/ProtectedFolderTest.java` (FR-042, FR-043)
- [X] T075 [P] [US3] Test approver rules, self-approval by an administrator, old digests, expiry, lost permissions and concurrent approvals in `test/src/test/java/jenkins/promotion/ApprovalTest.java` (FR-044 to FR-046, FR-049, SC-007)
- [X] T076 [P] [US3] Test approval of linked requests in `test/src/test/java/jenkins/promotion/LinkedApprovalTest.java`: unchanged source, changed job, changed secret only, item missing, source unreachable, and refresh (FR-047, FR-048)
- [X] T077 [P] [US3] Test the two commands in `test/src/test/java/hudson/cli/ListPromotionRequestsCommandTest.java` and `test/src/test/java/hudson/cli/ApprovePromotionRequestCommandTest.java`

### Implementation for User Story 3

- [X] T078 [P] [US3] Implement `core/src/main/java/jenkins/promotion/request/ProtectionService.java`: find every protected folder a set of changes affects, and change the flag and its log only under the import lock (FR-042, FR-043)
- [X] T079 [P] [US3] Create `core/src/main/java/jenkins/promotion/request/PromotionRequest.java` with the state diagram. Fields follow data-model.md: `PromotionRequest.id`, `PromotionRequest.preview`, `PromotionRequest.revision`, `PromotionRequest.requester`, `PromotionRequest.createdAt`, `PromotionRequest.expiresAt`, `PromotionRequest.protectedFolders`, `PromotionRequest.approver`, `PromotionRequest.approvedAt`, `PromotionRequest.approvedDigest`, `PromotionRequest.state` and `PromotionRequest.stateReason`
- [X] T080 [US3] Implement `core/src/main/java/jenkins/promotion/request/PromotionRequestStore.java`: sequential IDs, moving content out of staging, expiry checked on every read, content deleted in final states, and state recovery after the journal is recovered
- [X] T081 [US3] Divert to a request at the decision point in `core/src/main/java/jenkins/promotion/apply/ImportService.java`, so UI, HTTP and `import-bundle` all return the created request, and existing previews follow protection as it is at apply (FR-025, FR-043)
- [X] T082 [US3] Implement `core/src/main/java/jenkins/promotion/request/ApprovalService.java`: check the approver and digest, pull linked content again, rebuild and compare, then apply as the approver, or return to open with the new preview and reason (R12, FR-045 to FR-047). Upload and handoff requests use their stored content
- [X] T083 [US3] Add refresh to `core/src/main/java/jenkins/promotion/request/ApprovalService.java`: requester only, open and linked requests only, revision increased and expiry unchanged (FR-048)
- [X] T084 [US3] Implement `core/src/main/java/jenkins/promotion/ui/RequestsEndpoint.java`, `core/src/main/java/jenkins/promotion/ui/ProtectionEndpoint.java` and their Jelly views under `core/src/main/resources/jenkins/promotion/ui/`: list, detail through `PreviewView`, `api/json`, approve, refresh, protect and unprotect (FR-050)
- [X] T085 [P] [US3] Implement `core/src/main/java/hudson/cli/ListPromotionRequestsCommand.java` and `core/src/main/java/hudson/cli/ApprovePromotionRequestCommand.java`, with descriptions in `core/src/main/resources/hudson/cli/Messages.properties` (FR-050)
- [X] T086 [P] [US3] Expire requests in `core/src/main/java/jenkins/promotion/PromotionCleanup.java` and send the expiry event (FR-049)

**Checkpoint**: Quickstart scenarios 10 and 11 pass. Stories 1 to 3 form the smallest releasable set

---

## Phase 6: User Story 4 - Promote to… from the source controller (Priority: P3)

**Goal**: A developer sends a job from the source page to the target's preview page in their own browser session.

**Independent Test**: Hand off a job between two controllers, confirm that the preview opens and nothing changes until the user confirms there, then repeat from an unrelated page and confirm that it cannot change anything.

### Tests for User Story 4 ⚠️

- [X] T087 [P] [US4] Test handoff messages in `src/test/js/promotion-handoff.test.js`: wrong origin, wrong window, repeated bundle, and an opener that is missing
- [X] T088 [P] [US4] Test in `test/src/test/java/jenkins/promotion/HandoffTest.java`: `receive` ignores `apply` and every other parameter, missing crumb is refused, an anonymous upload leaves nothing on disk, expired or wrong-target bundles are refused, FR-004 applies to secrets, and both pages send the opener policy they need (FR-039 to FR-041)

### Implementation for User Story 4

- [X] T089 [US4] Implement `core/src/main/java/jenkins/promotion/ui/HandoffEndpoint.java` and `core/src/main/resources/jenkins/promotion/ui/HandoffEndpoint/index.jelly` on the source: offer only trusted targets with an address, ask for a destination, and return a `controller`-scheme bundle that expires after 10 minutes (FR-039)
- [X] T090 [US4] Implement `core/src/main/java/jenkins/promotion/ui/ReceiveEndpoint.java` and `core/src/main/resources/jenkins/promotion/ui/ReceiveEndpoint/index.jelly` on the target: needs a signed-in user with Item/Create, only ever stages a `HANDOFF` preview, and falls back to the upload form with an explanation (FR-040, R15)
- [X] T091 [US4] Keep the window link working. `core/src/main/resources/lib/layout/layout.jelly` sends `Cross-Origin-Opener-Policy: same-origin` on every page, which cuts it between controllers. For these two pages only, send `same-origin-allow-popups` from `core/src/main/resources/jenkins/promotion/ui/HandoffEndpoint/index.jelly` and `unsafe-none` from `core/src/main/resources/jenkins/promotion/ui/ReceiveEndpoint/index.jelly`, making sure the value is set after the layout's own. Leave every other page unchanged, and record the finding under R15 in `specs/001-job-bundle-promotion/research.md`
- [X] T092 [US4] Implement the message exchange from contracts/http-api.md in `src/main/js/pages/promotion/handoff.js` and `src/main/js/pages/promotion/receive.js`, checking exact origin and window and accepting one bundle, and add their entries to `webpack.config.js`

**Checkpoint**: Quickstart scenarios 12 and 13 pass. Scenario 12 needs real browsers and two different sites

---

## Phase 7: User Story 5 - See what was promoted, by whom (Priority: P3)

**Goal**: Anyone who can see an item can see who promoted it, when and from where. Users who can view its configuration also see what changed.

**Independent Test**: Import a job directly and another through approval, then view both histories as users with different permissions.

### Tests for User Story 5 ⚠️

- [X] T093 [P] [US5] Test in `test/src/test/java/jenkins/promotion/PromotionHistoryTest.java`: what Item/Read and Item/ExtendedRead each show, hidden items missing from the manifest, a changed secret shown only as changed, and requester and approver both recorded (FR-051, FR-052, SC-011)

### Implementation for User Story 5

- [X] T094 [US5] Implement `core/src/main/java/jenkins/promotion/history/PromotionHistoryView.java`: reduce an entry to what the viewer may see, applying `ExtendedReadRedaction` without Item/Configure and removing manifest items they cannot see (FR-052)
- [X] T095 [US5] Implement `core/src/main/java/jenkins/promotion/ui/HistoryEndpoint.java` and `core/src/main/resources/jenkins/promotion/ui/HistoryEndpoint/index.jelly` with `api/json`, reusing the preview diff view and noting which secrets changed (FR-051)

**Checkpoint**: Quickstart scenario 14 passes. All stories work

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T096 [P] Show the counters and median preview-to-apply time on `core/src/main/resources/jenkins/promotion/ui/PromotionManagementLink/index.jelly` (FR-055)
- [X] T097 [P] Write `docs/job-promotion.adoc`: export and import, linking, protection, handoff, permissions, proxies and allowed hosts, diagnostic loggers, and the limits stated in R9 and R10 (FR-058)
- [X] T098 [P] Write `docs/job-bundle-format.adoc` from contracts/bundle-format.md (FR-010)
- [X] T099 [P] Write `docs/migrating-from-job-import.adoc` (FR-058)
- [X] T100 [P] Test the full permission matrix across UI, HTTP and CLI in `test/src/test/java/jenkins/promotion/PromotionPermissionMatrixTest.java` (FR-057, SC-006)
- [X] T101 [P] Test forged submissions to every state-changing address in `test/src/test/java/jenkins/promotion/PromotionForgeryTest.java` (FR-041, SC-008)
- [X] T102 [P] Test in `test/src/test/java/jenkins/promotion/PromotionSecretLeakTest.java` that no log, error or file under `$JENKINS_HOME/promotion` or a history directory holds a known secret or passphrase after a full run, including failures (FR-008, release gate 3)
- [X] T103 [P] Test a 2,100-job export with a restricted heap while other requests are served in `test/src/test/java/jenkins/promotion/LargeBundleTest.java` (SC-010)
- [X] T104 Run `yarn lint && yarn test`, `mvn spotless:check` and the module checks (Checkstyle, SpotBugs) from `specs/001-job-bundle-promotion/quickstart.md`, and fix findings in the files this feature adds
- [X] T105 Run all scenarios and release gates in `specs/001-job-bundle-promotion/quickstart.md` and record the results there
- [X] T106 Only if every release gate passed: remove `core/src/main/java/jenkins/promotion/PromotionFeature.java` and its uses, so the feature is on. Otherwise leave it off and report which gate failed

---

## Dependencies & Execution Order

### Story order

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┬─▶ US3 (linked approval and refresh)
                              │        └─▶ US4
                              ├─▶ US3 (uploads)
                              └─▶ US5
                                             all ─▶ Polish
```

- **US1** needs only the foundation.
- **US2** needs US1's reader, export, preview and apply.
- **US3** needs US1. Only T076, T083 and the pull-again part of T082 need US2's `SourceClient`.
- **US4** needs US1, and US2's trusted controllers and `controller` key scheme.
- **US5** needs US1. Its test of approved imports needs US3.

### Dependencies inside phases

- **Foundational**: T011 and T012 follow T007. T013 follows T008. T014 follows T011. T015 follows T006 and T010.
- **US1**: T026 → T029 → T030 → T031, T032 → T033 → T034, T035. T036 → T037, T038 → T041 → T042. T043, T044 → T045 → T046, T047 → T048 → T049 → T050. T051 follows T048.
- **US2**: T059 → T060 → T062. T063, T064, T065, T066, T067 → T068 → T069. T060, T061, T063 → T070 → T071 → T072.
- **US3**: T078, T079 → T080 → T081 → T082 → T083 → T084. T085 follows T082; T086 follows T080.
- **US4**: T089, T090 → T091 → T092.
- **Polish**: T104 → T105 → T106.

A [P] task whose prerequisite is listed above is parallel with its neighbours only once that prerequisite is done.

### Shared files

These are edited by several tasks, so do not run those tasks at the same time: `Messages.properties` (both), `webpack.config.js`, `PromotionCleanup.java` (T052, T066, T086) and `ImportService.java` (T048, T081).

## Parallel Examples

- **Foundational**: T005, T006, T007, T008, T009 and T010 together.
- **US1**: T026, T027 and T028 together; then T038, T039 and T040 once T036 is done.
- **US2**: T059, T061, T063, T064 and T065 together, then T066 and T067.
- **US3**: T078 and T079 together, then T085 and T086.
- **US4**: T087 and T088 together; T089 and T090 touch different files.
- **US5**: can run beside US2 once US1 is done.
- **Polish**: T096 to T103 together.

## Implementation Strategy

1. **MVP**: Phases 1 to 3. Stop and run quickstart scenarios 1 to 5. This can be demonstrated with the property on, but not released.
2. **First release candidate**: Add US2 and US3. The plan requires protection to ship with apply and links.
3. **Full feature**: Add US4 and US5, in either order, then Polish.

Run release gate 1 (T024) as soon as US1 can apply. A failure needs a change in the Script Security plugin, which has the longest lead time.

Before starting US2 and US3, get product confirmation of exposure scope (FR-030) and exact approval (FR-046, FR-047). The plan names these as the costliest decisions to reverse. If no answer is available, follow the spec.

## Decisions made while generating tasks

- **Tests are included**, because the plan's gates require them although the spec does not ask for test-first work.
- **History is stored in US1 and displayed in US5**, because the transaction must write it before its journal is deleted.
- **The opener policy task (T091) is new.** The plan and R15 did not account for the header in `layout.jelly`.
- **The preview's address keeps the result of an apply** (T048), because the contract returns `202` with an address but does not say what stays there once staging is deleted.
- **History records secret states** (T044), because the masked files alone cannot show that a secret changed (US5, scenario 3).
