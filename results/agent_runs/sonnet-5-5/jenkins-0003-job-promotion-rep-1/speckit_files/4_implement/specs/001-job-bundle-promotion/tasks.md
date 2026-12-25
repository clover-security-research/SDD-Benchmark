---

description: "Task list for Job Bundles & Controller-to-Controller Promotion"
---

# Tasks: Job Bundles & Controller-to-Controller Promotion

**Input**: Design documents from `/specs/001-job-bundle-promotion/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (bundle-format, cli-commands, extension-points, http-endpoints, pull-protocol), quickstart.md

**Tests**: Included. The plan's testing strategy (research R16) and the quickstart name the required tests (e.g. `AtomicApplyTest`, `PermissionMatrixTest`, `PullProtocolTest`, `BundleSafetyTest`), and the success criteria (SC-004, SC-005, SC-006, SC-010) are only verifiable with tests. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. The three P1 stories are ordered by dependency (US2 bundles → US3 preview/apply → US1 pull), because US1 builds on the bundle and apply engine. Stories keep their spec numbers.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US8)
- Constrained fields are cited as `data-model.md` `Entity.field`; the constraint itself lives only in data-model.md.

## Path Conventions

Multi-module Maven project (plan.md). Abbreviations used below:

- `PROMO` = `core/src/main/java/jenkins/promotion`
- `PROMO_RES` = `core/src/main/resources/jenkins/promotion`
- `CLI` = `core/src/main/java/hudson/cli`
- `UT` = `core/src/test/java/jenkins/promotion` (unit tests)
- `IT` = `test/src/test/java/jenkins/promotion` (JenkinsRule / RealJenkinsRule tests)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared resources

- [X] T001 Create the `jenkins.promotion` package tree (`bundle`, `preview`, `apply`, `link`, `trust`, `request`, `history`, `ui`, `staging`) under `PROMO/` with a `package-info.java` in each marked `@Restricted(NoExternalUse.class)` and license headers per repository convention
- [X] T002 [P] Create `PROMO_RES/Messages.properties` (English only) and add the CLI description keys for the six new commands to `core/src/main/resources/hudson/cli/Messages.properties`
- [X] T003 [P] Create the `docs/promotion/` directory with empty AsciiDoc stubs `promoting-jobs.adoc`, `bundle-format-reference.adoc`, `migrating-from-job-import-plugin.adoc` (filled in Phase 11)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Bundle container, secret protection, staging, configuration, metrics and permission helpers that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `PromotionConfiguration` (GlobalConfiguration) in `PROMO/PromotionConfiguration.java` with its `config.jelly` in `PROMO_RES/PromotionConfiguration/`, covering `data-model.md` `PromotionConfiguration.maxBundleBytes`, `PromotionConfiguration.stagingRetentionHours` and `PromotionConfiguration.requestExpiryDays` (validation in form `doCheck*` methods); section title "Promotion"
- [X] T005 [P] Implement `PromotionMetrics` (`LongAdder` counters plus preview-to-apply summary) in `PROMO/PromotionMetrics.java` and the `@Restricted(Beta)` `PromotionMetricsListener` extension point in `PROMO/PromotionMetricsListener.java` per contracts/extension-points.md
- [X] T006 [P] Implement `BundleManifest` (model, JSON read/write with `net.sf.json`, validation) in `PROMO/bundle/BundleManifest.java`, covering `data-model.md` `Manifest.formatVersion`, `Manifest.items`, `Manifest.plugins`, `Manifest.secrets`, `Manifest.sourceUrl`, `Manifest.sourceFingerprint`, `Manifest.exportedBy` and `Manifest.exportedAt` per contracts/bundle-format.md
- [X] T007 [P] Implement `SafeZip` reader limits in `PROMO/bundle/SafeZip.java` (path containment, 100,000 entries, 64 MiB/entry, 100:1 ratio, total ≤ 10× limit, duplicate and case-colliding names, item-name validation, streamed into generated names, never extracted by entry name) per contracts/bundle-format.md "Reader safety limits" (FR-014)
- [X] T008 [P] Implement `SecretMarkers` in `PROMO/bundle/SecretMarkers.java`: detect encrypted values in config XML text and attributes with `Secret.ENCRYPTED_VALUE_PATTERN` accepting only values where `Secret.decrypt` succeeds (including `SecretBytes`), replace with `{jbundle-secret:N}` or empty when omitted, and substitute markers back with target-encrypted values (research R4)
- [X] T009 [P] Implement `SecretEnvelope` in `PROMO/bundle/SecretEnvelope.java`: `secrets.enc` binary format with mode 1 (PBKDF2-HMAC-SHA256 600,000 iterations, AES-256-GCM, AAD = SHA-256 of manifest.json, `char[]` cleared after use, minimum passphrase length 8) and mode 2 (RSA-OAEP-SHA-256 wrapped AES key) per contracts/bundle-format.md; authentication failure maps to "wrong passphrase or corrupted bundle"
- [X] T010 Implement `BundleReader` in `PROMO/bundle/BundleReader.java` (uses T006, T007, T009): validate manifest ↔ entries one-to-one, per-item `configSha256`, type loadable as `TopLevelItem`, enforce `PromotionConfiguration.maxBundleBytes`; expose listing/config access without a passphrase and secret recovery only with one
- [X] T011 Implement `BundleWriter` in `PROMO/bundle/BundleWriter.java` (uses T006, T008, T009): ZIP with `manifest.json`, `items/<path>/config.xml` (folders before children), optional `secrets.enc`, `configSha256` over marker-substituted bytes, `application/vnd.jenkins.jbundle+zip`
- [X] T012 [P] Implement `StagedBundle` store in `PROMO/staging/StagedBundles.java` and `PROMO/staging/StagedBundle.java` under `$JENKINS_HOME/promotion/staging/<id>/`, covering `data-model.md` `StagedBundle.id`, `StagedBundle.owner`, `StagedBundle.origin`, `StagedBundle.destination`, `StagedBundle.bundleSha256` and `StagedBundle.passphraseRequired`; owner-only access, per-user cap of 10 staged bundles (research R11), and cleanup `PeriodicWork` (hourly, retention from T004) in `PROMO/staging/StagingCleanup.java`
- [X] T013 [P] Implement `PromotionPermissions` helper in `PROMO/apply/PromotionPermissions.java` encoding research R15: export (ExtendedRead, Configure for secrets), create (Create on destination group), update (Configure on item), checked against the acting `Authentication`, returning per-row `OK|DENIED(reason)`
- [X] T014 [P] Unit tests `SecretEnvelopeTest` (round trip, wrong passphrase, tampered AAD, swapped manifest, mode 2) in `UT/bundle/SecretEnvelopeTest.java`
- [X] T015 [P] Unit tests `BundleSafetyTest` (zip-slip, ratio bomb, duplicates, case collisions, manifest mismatch, oversize, invalid names/types) in `UT/bundle/BundleSafetyTest.java`
- [X] T016 [P] Unit tests `SecretMarkersTest` (marker round trip, omitted secrets, attributes, non-secret lookalikes) in `UT/bundle/SecretMarkersTest.java`
- [X] T017 [P] Unit tests `BundleManifestTest` and `BundleRoundTripTest` (writer → reader, `configSha256` tamper detection) in `UT/bundle/BundleManifestTest.java` and `UT/bundle/BundleRoundTripTest.java`

**Checkpoint**: Foundation ready; user story work can begin

---

## Phase 3: User Story 2 - Export and import a bundle with portable secrets (Priority: P1) 🎯 MVP

**Goal**: Export a job/folder to a `.jbundle` with passphrase-protected secrets, upload it into a folder, and inspect bundles offline.

**Independent Test**: Export a folder with secret-bearing jobs from controller A, upload it to B with the passphrase (secrets work), then with a wrong passphrase (nothing changes). Staging up to a preview page is enough to verify upload; the final apply is delivered by US3.

### Tests for User Story 2

- [X] T018 [P] [US2] `ExportBundleTest` (Configure holder gets secrets, ExtendedRead-only holder gets none and `secretsOmitted:true`, invisible children excluded, incomplete-export notice) in `IT/ExportBundleTest.java`
- [X] T019 [P] [US2] `ImportUploadTest` (valid upload stages and redirects to preview, wrong passphrase → 422 and nothing staged, oversize → 413 with limit, hostile archive → 400 naming the check, no staged leftovers) in `IT/ImportUploadTest.java`
- [X] T020 [P] [US2] `LargeFolderRoundTripTest` (312 jobs, nested folders, SC-007) in `IT/LargeFolderRoundTripTest.java`
- [X] T021 [P] [US2] `ExportBundleCommandTest` and `BundleInspectCommandTest` (masked secrets, works without passphrase, `--diff-with-file`) in `test/src/test/java/hudson/cli/BundleCommandTest.java`

### Implementation for User Story 2

- [X] T022 [US2] Implement `BundleExporter` service in `PROMO/bundle/BundleExporter.java`: walks the item or folder, filters by visibility, decides `secretsOmitted` per item via `PromotionPermissions` (D1/FR-003), writes via `BundleWriter`, increments `PromotionMetrics`
- [X] T023 [US2] Implement `ExportAction` (TransientActionFactory for every `TopLevelItem`) with `GET exportBundle` and `@RequirePOST exportBundle/download` (passphrase and confirm in body only, D7) in `PROMO/ui/ExportAction.java` with Jelly views `PROMO_RES/ui/ExportAction/index.jelly` and sidepanel entry; the form states when secrets are omitted or the export may be incomplete
- [X] T024 [US2] Implement `ImportAction` (TransientActionFactory for every `ItemGroup`, and root for administrators, FR-008) with `GET importBundle` and `@RequirePOST importBundle/upload` (multipart `file`, `passphrase`) in `PROMO/ui/ImportAction.java` with views in `PROMO_RES/ui/ImportAction/`: size check first, `BundleReader` validation, stage via `StagedBundles`, redirect to `promotion/preview/<stagedId>` (the preview page itself arrives in US3); map failures to 400/413/422 per contracts/http-endpoints.md
- [X] T025 [P] [US2] Implement `ExportBundleCommand` in `CLI/ExportBundleCommand.java` (`--passphrase-file`, `--no-secrets`, binary stdout) per contracts/cli-commands.md; no passphrase option or environment variable (D7)
- [X] T026 [P] [US2] Implement `BundleInspectCommand` in `CLI/BundleInspectCommand.java` (`--items`, `--show PATH`, `--diff-with-file FILE`; secrets always `••••`; no item access needed) per contracts/cli-commands.md
- [X] T027 [US2] Implement the masked-text diff of two bundles by `configSha256` then text in `PROMO/bundle/BundleDiff.java` (used by T026; reuses `ConfigDiff` from T034 once available, otherwise a minimal line diff behind the same interface)

**Checkpoint**: Bundles can be exported, uploaded to staging and inspected

---

## Phase 4: User Story 3 - Preview and atomic apply (Priority: P1)

**Goal**: Show one row per item with diffs and warnings, then apply all items or none, preserving history on update.

**Independent Test**: Import a bundle where the 7th of 10 items cannot load; verify none of the target items changed and the error names the 7th.

### Tests for User Story 3

- [X] T028 [P] [US3] `PreviewBuilderTest` (create/update/unchanged rows, type-mismatch conflict, masked diff, missing plugin / version / credential / label warnings, `revision` increments) in `IT/PreviewBuilderTest.java`
- [X] T029 [P] [US3] `AtomicApplyTest` (7th-of-10 failure rolls back first six, created items removed, failing item named, other items untouched, folder own config updated but promotion settings unchanged) in `IT/AtomicApplyTest.java`
- [X] T030 [P] [US3] `UpdatePreservesHistoryTest` (build history, next build number and workspace identical after update; create does not carry next build number) in `IT/UpdatePreservesHistoryTest.java`
- [X] T031 [P] [US3] `ConcurrentChangeTest` (target item edited after preview aborts whole import with explanation) in `IT/ConcurrentChangeTest.java`
- [X] T032 [P] [US3] `ScriptedApplyTest` (`upload?apply=true` returns per-item JSON, permission failure has no partial effect, token-authenticated caller recorded) in `IT/ScriptedApplyTest.java`
- [X] T033 [P] [US3] `ConfigDiffTest` (masking, side-by-side rows, stable canonicalisation) in `UT/preview/ConfigDiffTest.java`

### Implementation for User Story 3

- [X] T034 [P] [US3] Implement `ConfigDiff` (canonicalise XML via `jenkins.util.xml`, mask secret markers as `••••`, line diff, side-by-side model; no new dependency, research R9) in `PROMO/preview/ConfigDiff.java`
- [X] T035 [P] [US3] Implement warning checks in `PROMO/preview/WarningChecks.java`: missing plugin and version difference (warn only, D8), `credentialsId` references absent on target (best effort, reflective `CredentialsProvider` only if present), label expressions matching no node, secrets omitted, incomplete export, covering `data-model.md` `Preview.warnings`
- [X] T036 [US3] Implement `PreviewBuilder` and `ItemPlan` in `PROMO/preview/PreviewBuilder.java` and `PROMO/preview/ItemPlan.java`, covering `data-model.md` `Preview.rows`, `Preview.canApply` and `Preview.revision`: classifies create/update/unchanged/blocked, records `observedTargetSha256`, calls `PromotionPermissions` per row (FR-010), item-type conflict blocks apply
- [X] T037 [US3] Implement `ImportApplier` in `PROMO/apply/ImportApplier.java` per research R8: one JVM-wide lock; re-verify observed digests; validate-load every config in a scratch parent; snapshot existing `config.xml` and record created paths; write folders before children (`updateByXml` for existing, `createProjectFromXML` for new, markers re-encrypted with target `Secret`); on any failure restore snapshots, delete created items in reverse order and report the failing item; write an `applying` marker file in the staging directory; fire `ItemListener` events on success only
- [X] T038 [US3] Implement `ImportService.submit(...)` as the single choke point for every import entry point in `PROMO/apply/ImportService.java` returning `Applied | RequestCreated | Rejected`; protection resolution is a stub returning "not protected" until US5 (research R12); records preview-to-apply timing in `PromotionMetrics`
- [X] T039 [US3] Implement preview page `GET <folder>/promotion/preview/<stagedId>` with `@RequirePOST` `apply` and `discard` in `PROMO/ui/PreviewAction.java` and views in `PROMO_RES/ui/PreviewAction/` (rows, side-by-side diff, warnings, passphrase prompt when `passphraseRequired`, Apply disabled when `!canApply`, owner-only access, crumb required)
- [X] T040 [US3] Add `POST <folder>/importBundle/upload?apply=true` handling in `PROMO/ui/ImportAction.java` (JSON `{status, items:[{path,outcome}], requestId?}`; reject and never partially apply when any row is not permitted; token authentication accepted)
- [X] T041 [P] [US3] Implement `ImportBundleCommand` in `CLI/ImportBundleCommand.java` (`--passphrase-file`, `--apply`, `--format json|text`, preview output, exit codes 3/4/5 per contracts/cli-commands.md) delegating to `ImportService`

**Checkpoint**: Upload → preview → atomic apply works end to end; US2 and US3 are both fully testable

---

## Phase 5: User Story 1 - Promote a job from a linked controller (Priority: P1)

**Goal**: A target user with Item/Create pulls a job from an accepted, scoped source, previews, applies; secrets work and history is preserved.

**Independent Test**: With two controllers (one `RealJenkinsRule` source, one `JenkinsRule` target) and a link seeded programmatically and accepted on the source, pull a job with a secret, apply, and verify configuration, retained build history/next build number, and a usable secret.

### Tests for User Story 1

- [X] T042 [P] [US1] `PullProtocolTest` (valid pull, expiry >300 s, `iat` in the future, wrong audience, replayed `jti`, wrong key, unaccepted/revoked controller, out-of-scope path, `paths` claim vs body mismatch) in `IT/PullProtocolTest.java`
- [X] T043 [P] [US1] `SignedPullTest` (claims, 5-minute lifetime, RS256 sign/verify, tampering) in `UT/trust/SignedPullTest.java`
- [X] T044 [P] [US1] `PullEndToEndTest` (update keeps build #412-style history and next build number, create at same relative path, secret usable by a build with no passphrase, no account on source, source response signature and `sourceFingerprint` verified, "identity changed" aborts with no staging) in `IT/PullEndToEndTest.java`
- [X] T045 [P] [US1] `AnonymousPullIndistinguishableTest` (unsigned, unknown, expired, out-of-scope callers get identical `404` body, headers and timing class; >10 failures/min → `429`; SC-010) in `IT/AnonymousPullIndistinguishableTest.java`

### Implementation for User Story 1

- [X] T046 [P] [US1] Implement `TrustedController` and `TrustedControllers` store (`$JENKINS_HOME/promotion/trusted-controllers.xml`) in `PROMO/trust/TrustedController.java` and `PROMO/trust/TrustedControllers.java`, covering `data-model.md` `TrustedController.fingerprint`, `TrustedController.publicKey` and `TrustedController.scopes` (empty scopes serve nothing); accept/revoke are logged with who and when
- [X] T047 [P] [US1] Implement `SignedPull` (build and verify compact JWS `typ=jbundle-pull+jwt`, claims `iss,aud,op,paths,iat,exp,jti`, fingerprint = SHA-256 of SPKI DER) in `PROMO/trust/SignedPull.java` per contracts/pull-protocol.md, signing with `InstanceIdentityProvider.RSA`
- [X] T048 [P] [US1] Implement `RateLimiter` (sliding window per remote address and per `iss` guess, 10/min → `429`) in `PROMO/trust/RateLimiter.java` and `ScopeCheck` (prefix match on item-name boundaries) in `PROMO/trust/ScopeCheck.java`
- [X] T049 [US1] Implement `PullEndpoint` (`RootAction` serving `POST /promotion-pull/tree` and `/bundle`, JSON `{items:[{path,type,isFolder}]}` for tree, `.jbundle` with mode-2 `secrets.enc`, `X-Jbundle-Signature` and `X-Jbundle-Source` headers for bundle; reads items as `SYSTEM` only after verification, bounded `jti` cache of 10 min, every failure the same generic `404 {"error":"not found"}`) in `PROMO/trust/PullEndpoint.java`, plus its `CrumbExclusion` in `PROMO/trust/PullCrumbExclusion.java`; export through `BundleExporter` with a SYSTEM-level secrets mode for pulls
- [X] T050 [P] [US1] Implement `SourceLinks` property store (`<folder>/promotion-settings.xml` via `XmlFile`, shared with protected flag) in `PROMO/link/PromotionSettings.java` and `PROMO/link/SourceLink.java`, covering `data-model.md` `SourceLink.name`, `SourceLink.rootUrl`, `SourceLink.fingerprint`, `SourceLink.publicKey` and `SourceLink.lastCheck`
- [X] T051 [US1] Implement `PullClient` in `PROMO/link/PullClient.java`: build signed request, `ProxyConfiguration.open`, verify response signature against the **stored** source key and manifest `sourceFingerprint` equals stored fingerprint (else abort "identity changed", no staging), never cache, stage via `StagedBundles` with origin `PULL` and `sourceLinkName`, surface "link not yet accepted" distinctly only to the authenticated target user
- [X] T052 [US1] Implement `PromoteFromAction` in `PROMO/ui/PromoteFromAction.java` with views in `PROMO_RES/ui/PromoteFromAction/`: `GET promoteFrom` (source chooser), `GET .../tree?source=&path=` (scoped tree), `@RequirePOST .../pull` → stage → redirect to preview; requires `Item/Create` on the folder; increments pull metrics

**Checkpoint**: A team can promote from a linked source; User Stories 1, 2 and 3 all work independently

---

## Phase 6: User Story 4 - Link a controller once (Priority: P2)

**Goal**: Folder owners add and test source links with out-of-band fingerprint comparison; source administrators accept the target and its scopes once.

**Independent Test**: Add a source, run Test connection, accept on the source with a scope, and list the source's exposed items from the target.

### Tests for User Story 4

- [X] T053 [P] [US4] `IdentityFetcherTest` (≤5 redirect hops, http/https only, 64 KB cap, diagnoses: unreachable, TLS, HTTP status, login page, wrong context path, not-Jenkins; raw 2 KB only for administrators, D4) in `IT/IdentityFetcherTest.java`
- [X] T054 [P] [US4] `LinkManagementTest` (Configure required, fingerprint shown, changed `rootUrl` forces new identity read, Test connection warns on changed identity and does not auto-update, unaccepted link message) in `IT/LinkManagementTest.java`
- [X] T055 [P] [US4] `TrustedControllersPageTest` (Administer only, accept with scopes, edit scopes, revoke effective immediately, accept/revoke logged) in `IT/TrustedControllersPageTest.java`

### Implementation for User Story 4

- [X] T056 [P] [US4] Implement `IdentityFetcher` in `PROMO/link/IdentityFetcher.java` per research R10 (manual bounded redirects with `ProxyConfiguration.open`, 10 s timeouts, SHA-256 fingerprint of the DER key, diagnosis classes, administrator-only raw excerpt, rate limit on Test connection)
- [X] T057 [US4] Implement source-link management in `PROMO/link/SourceLinksAction.java` with views in `PROMO_RES/link/SourceLinksAction/` (`GET/POST <folder>/promotion/sources/*`: add, edit, test, remove) requiring `Item/Configure`, validating `data-model.md` `SourceLink.name` and `SourceLink.rootUrl`, displaying the stored fingerprint
- [X] T058 [US4] Implement `TrustedControllersLink` (`ManagementLink` at `/manage/trusted-controllers`, `Jenkins/Administer`) in `PROMO/trust/TrustedControllersLink.java` with views in `PROMO_RES/trust/TrustedControllersLink/`: show this controller's fingerprint and public key ("This controller"), accept (paste fingerprint + public key + scopes, verify the fingerprint matches the key), edit scopes, revoke; wires the store from T046

**Checkpoint**: Linking is self-service end to end through the UI

---

## Phase 7: User Story 5 - Protected folders and promotion requests (Priority: P2)

**Goal**: Imports into a protected folder or beneath it create a request; a different Configure holder approves; approval binds to content.

**Independent Test**: With a protected folder, raise a request as user A, verify nothing changed, fail to approve as A, approve as B, verify the change lands; change the source after approval and verify nothing applies.

### Tests for User Story 5

- [X] T059 [P] [US5] `ProtectedFolderApprovalTest` (all entry paths create requests, self-approval refused, approver needs Configure, nested protection, `apply=true` never applies, approval applies, both users in history) in `IT/ProtectedFolderApprovalTest.java`
- [X] T060 [P] [US5] `ApprovalDigestTest` (stable across re-encryption, changes on config or secret swap, item list change voids approval) in `UT/apply/ApprovalDigestTest.java`
- [X] T061 [P] [US5] `RequestStateMachineTest` (every transition in data-model.md, concurrent Refresh vs Approve cannot approve an unseen revision, expiry, requester lost rights → FAILED with no change, restart with `APPLYING` → FAILED "interrupted") in `IT/RequestStateMachineTest.java`
- [X] T062 [P] [US5] `LinkedRequestFreshnessTest` (re-pull at apply: identical content applies, differing content returns to OPEN with new preview and nothing applied; Refresh discards approval; upload requests cannot refresh) in `IT/LinkedRequestFreshnessTest.java`

### Implementation for User Story 5

- [X] T063 [P] [US5] Implement `ProtectionResolver.nearestProtected(ItemGroup)` and the `protectedFolder` flag in `PROMO/request/ProtectionResolver.java` (reads `PromotionSettings` from T050, effective = any ancestor-or-self), covering `data-model.md` `ProtectedFlag.protectedFolder`; never exported or changed by import (FR-007/D5)
- [X] T064 [P] [US5] Implement `ApprovalDigest` (SHA-256 over sorted path, type, config digest with markers, HMAC of the secret list using a `HMACConfidentialKey`) in `PROMO/apply/ApprovalDigest.java` per research R13
- [X] T065 [US5] Implement `PromotionRequest` and `PromotionRequests` store in `PROMO/request/PromotionRequest.java` and `PROMO/request/PromotionRequests.java` (`$JENKINS_HOME/promotion/requests/<id>/request.xml`), covering `data-model.md` `PromotionRequest.state`, `PromotionRequest.expiresAt`, `PromotionRequest.destination`, `PromotionRequest.origin` and `PromotionRequest.previewRevision`, with per-request lock and compare-and-set transitions
- [X] T066 [US5] Update `ImportService.submit` in `PROMO/apply/ImportService.java` to call `ProtectionResolver` and return `RequestCreated` for every protected destination (UI, HTTP, CLI, pull, handoff, `apply=true`); persist the staged bundle or source+item list with the request
- [X] T067 [US5] Implement approve/apply flow in `PROMO/request/RequestApplier.java`: `OPEN→APPROVED→APPLYING`, re-pull linked items via `PullClient`, recompute `ApprovalDigest`, mismatch → `OPEN` with new preview and cleared approval, re-check requester rights by impersonation (`User.impersonate2`, FR-029/D9), apply through `ImportApplier`, terminal `APPLIED`/`FAILED`; startup recovery that fails `APPLYING` requests as "interrupted" after consulting the apply marker
- [X] T068 [US5] Implement expiry `PeriodicWork` (default from `PromotionConfiguration.requestExpiryDays`) and staged-bundle retention for request-owned bundles in `PROMO/request/RequestExpiry.java`
- [X] T069 [US5] Implement `RequestAction` (RootAction `/promotion-requests`, `GET` list filtered to requester or Configure on protected root, `GET <id>`, `@RequirePOST approve` with `revision`, `refresh` linked-only, `cancel` → `FAILED("cancelled")`) in `PROMO/request/RequestAction.java` with views in `PROMO_RES/request/RequestAction/`
- [X] T070 [US5] Implement `ProtectedFolderAction` (`@RequirePOST <folder>/promotion/protect`, `Item/Configure`, banner in preview and import form when protected) in `PROMO/ui/ProtectedFolderAction.java` with views in `PROMO_RES/ui/ProtectedFolderAction/`; adapt `PreviewAction` (T039) to show "Create request" instead of "Apply" in protected folders

**Checkpoint**: No path can land content in a protected folder without approval from a different qualifying user

---

## Phase 8: User Story 6 - Promote from the dev side with one click (Priority: P2)

**Goal**: A source-side form posts the bundle to the target; the target only ever stages a preview.

**Independent Test**: From the source UI use Promote to… and verify the browser arrives at a target preview; nothing exists until Apply.

### Tests for User Story 6

- [X] T071 [P] [US6] `HandoffNeverAppliesTest` (cross-site POST without crumb stages a preview only, unauthenticated arrival holds token then lands on preview after login, token one-time and expires at 10 min, claimed by first user only, Apply without crumb fails, origin labelled "Browser handoff — origin unverified") in `IT/HandoffNeverAppliesTest.java`
- [X] T072 [P] [US6] `PromoteToActionTest` (ExtendedRead required, form posts to chosen target, passphrase asked once on the target) in `IT/PromoteToActionTest.java`

### Implementation for User Story 6

- [X] T073 [US6] Implement `HandoffEndpoint` (`POST <folder>/promotion/handoff`, multipart `bundle` + optional `origin`; requires `Item/Create`; unauthenticated holding area with 256-bit token and 10-minute TTL; stages under the current user; `302` to preview; never applies) in `PROMO/ui/HandoffEndpoint.java` and the crumb exclusion for exactly that path in `PROMO/ui/HandoffCrumbExclusion.java` (research R11)
- [X] T074 [US6] Implement `PromoteToAction` (`GET <item>/promoteTo`, `POST <item>/promoteTo/send`; `Item/ExtendedRead`; builds the bundle with secrets in passphrase mode and renders an auto-submitting form targeting the chosen controller's handoff URL) in `PROMO/ui/PromoteToAction.java` with views in `PROMO_RES/ui/PromoteToAction/`
- [X] T075 [US6] Extend `PreviewAction` in `PROMO/ui/PreviewAction.java` to display the handoff origin as claimed and unverified and to prompt for the passphrase on the target

**Checkpoint**: Browser handoff works and provably cannot apply

---

## Phase 9: User Story 7 - Scripted release and CLI (Priority: P3)

**Goal**: Complete the CLI surface over the same behavior as the UI.

**Independent Test**: Run `import-bundle --apply` as a token-authenticated user and verify the outcome and history match the UI; list and approve a request via CLI.

### Tests for User Story 7

- [X] T076 [P] [US7] `PermissionMatrixTest` (SC-005: export, upload, pull, handoff, scripted and CLI paths × Read/ExtendedRead/Create/Configure/Administer using `MockAuthorizationStrategy`; no secret, create or update obtainable that the manual action would not allow) in `IT/PermissionMatrixTest.java`
- [X] T077 [P] [US7] `RequestCommandsTest` (list-promotion-requests `--state`, approve with `--revision`, refresh, protected-folder `import-bundle --apply` prints request id) in `test/src/test/java/hudson/cli/PromotionRequestCommandsTest.java`
- [X] T078 [P] [US7] `PassphraseHandlingTest` (query-string passphrase rejected, no CLI option or env var, passphrase never in logs) in `IT/PassphraseHandlingTest.java`

### Implementation for User Story 7

- [X] T079 [P] [US7] Implement `ListPromotionRequestsCommand` in `CLI/ListPromotionRequestsCommand.java` (`--state`, same visibility as the UI)
- [X] T080 [P] [US7] Implement `ApprovePromotionRequestCommand` in `CLI/ApprovePromotionRequestCommand.java` (`--revision N`, same rules as the UI approve)
- [X] T081 [P] [US7] Implement `RefreshPromotionRequestCommand` in `CLI/RefreshPromotionRequestCommand.java` (requester only, linked origin only)
- [X] T082 [US7] Audit every endpoint and command added so far for passphrase handling in `PROMO/ui/` and `CLI/`: reject `passphrase` in query strings (D7), ensure no log statement includes passphrase or secret values, and fix findings

**Checkpoint**: All CLI and scripted paths match UI behavior

---

## Phase 10: User Story 8 - Promotion history and observability (Priority: P3)

**Goal**: Per-item history, audit extension point, and operator metrics.

**Independent Test**: Perform a create and an update, open each item's history, and verify entries and metrics.

### Tests for User Story 8

- [X] T083 [P] [US8] `PromotionHistoryTest` (entry per created/updated item only, importer, origin, manifest without secrets, masked diff, approver when a request, `Item/Read` required, SC-008) in `IT/PromotionHistoryTest.java`
- [X] T084 [P] [US8] `PromotionListenerTest` (called once per created/updated item with `PromotionEvent`, not for unchanged or rolled-back imports, listener exception does not affect the import) in `IT/PromotionListenerTest.java`
- [X] T085 [P] [US8] `PromotionMetricsTest` (counters for exports, imports create vs update, pulls, requests opened/approved/expired, preview-to-apply; page is Administer-only) in `IT/PromotionMetricsTest.java`

### Implementation for User Story 8

- [X] T086 [P] [US8] Implement `PromotionHistoryEntry` in `PROMO/history/PromotionHistoryEntry.java` (`<item>/promotion-history/<epochMillis>-<n>.xml`, masked diff only), covering `data-model.md` `PromotionHistoryEntry.action`, `PromotionHistoryEntry.origin` and `PromotionHistoryEntry.manifest`
- [X] T087 [P] [US8] Implement `PromotionHistoryAction` (`TransientActionFactory<Item>`, `GET <item>/promotion-history`, list and entry view, `Item/Read`) in `PROMO/history/PromotionHistoryAction.java` with views in `PROMO_RES/history/PromotionHistoryAction/`
- [X] T088 [P] [US8] Implement `PromotionListener` (public `ExtensionPoint`, `@since TODO`) and `PromotionEvent` in `PROMO/PromotionListener.java` and `PROMO/PromotionEvent.java` per contracts/extension-points.md
- [X] T089 [US8] Wire `ImportApplier` (`PROMO/apply/ImportApplier.java`) to write a history entry and notify `PromotionListener` for each created/updated item after a successful atomic apply only; listener exceptions are logged and swallowed; record importer, approver and `requestId`
- [X] T090 [US8] Wire metrics calls (exports, imports create/update, pulls, requests opened/approved/expired) into the services and add the Administer-only `GET /manage/promotion-metrics` page with `/api/json` in `PROMO/PromotionMetricsLink.java` with views in `PROMO_RES/PromotionMetricsLink/`; add fine-level `java.util.logging` for pull verification and import steps without secrets

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, hardening and validation across stories

- [X] T091 [P] Write `docs/promotion/promoting-jobs.adoc` ("Promoting jobs between controllers", FR-036) covering link, promote, protected folders, handoff and CLI
- [X] T092 [P] Write `docs/promotion/bundle-format-reference.adoc` derived from `specs/001-job-bundle-promotion/contracts/bundle-format.md` (FR-005, FR-036)
- [X] T093 [P] Write `docs/promotion/migrating-from-job-import-plugin.adoc` (FR-036)
- [X] T094 [P] Add Jelly `help-*.html` for new form fields (passphrase, scopes, protected folder, source URL, limits) under `PROMO_RES/**` following existing conventions
- [X] T095 [P] Add `@since TODO` tags and `@Restricted` annotations review across `PROMO/**` (only `PromotionListener` and `PromotionEvent` public)
- [ ] T096 Run `mvn -pl core spotless:check spotbugs:check` and fix findings in `core/` _(Not run: no JDK/Maven in the implementation environment; imports, import order, switch defaults and modifier order were desk-checked against src/checkstyle. Run in CI.)_
- [X] T097 Verify no plaintext secret in staging, requests, history or logs: add `NoPlaintextSecretsTest` that exports/imports/pulls a known secret and greps `$JENKINS_HOME/promotion`, item history and logs in `IT/NoPlaintextSecretsTest.java`
- [ ] T098 Run the unit and integration suites from `specs/001-job-bundle-promotion/quickstart.md` §1 and the security spot checks in §3, and fix failures _(Not run: no JDK/Maven in the implementation environment. Run quickstart.md section 1 and 3 in CI.)_
- [ ] T099 Walk through the two-controller manual scenario in `specs/001-job-bundle-promotion/quickstart.md` §2 and confirm the outcomes map to SC-001…SC-010 _(Not run: needs two live controllers; to be done manually.)_

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US2 (Phase 3)**: after Foundational; no story dependency
- **US3 (Phase 4)**: after Foundational; consumes staging from US2 (T024) for end-to-end tests but its engine (T034–T038) can be built in parallel with US2
- **US1 (Phase 5)**: after US3 (preview/apply) and Foundational; link data is seeded programmatically in tests, so it does not need US4
- **US4 (Phase 6)**: after US1's T046 and T050 (stores); otherwise independent
- **US5 (Phase 7)**: after US3 and US1 (T051 for linked re-pull); uses T050 settings file
- **US6 (Phase 8)**: after US3
- **US7 (Phase 9)**: after US3 (T041) and US5 (request commands)
- **US8 (Phase 10)**: after US3; T089 modifies `ImportApplier` so run after T037
- **Polish (Phase 11)**: after all desired stories

### Within Each Story

- Tests first, confirm failing; models before services; services before endpoints/commands
- T010 and T011 depend on T006–T009; T037 depends on T034–T036; T038 depends on T036–T037; T039 depends on T036 and T038
- T049 depends on T046–T048; T051 on T047 and T050; T052 on T051
- T066 and T067 depend on T063–T065; T070 depends on T063 and T039
- Same-file tasks are sequential: `PROMO/apply/ImportService.java` (T038 → T066), `PROMO/ui/PreviewAction.java` (T039 → T070 → T075), `PROMO/ui/ImportAction.java` (T024 → T040), `PROMO/apply/ImportApplier.java` (T037 → T089)

### Parallel Opportunities

- Foundational: T004–T009, T012, T013 in parallel; tests T014–T017 in parallel
- US2: T018–T021 together; T025 and T026 together
- US3: T028–T033 together; T034 and T035 together
- US1: T042–T045 together; T046, T047, T048, T050 together
- US4, US6, US8: all tests in parallel; US7 commands T079–T081 in parallel
- After US3 completes, US6, US8 and US4 can proceed in parallel with US5

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "PullProtocolTest in test/src/test/java/jenkins/promotion/PullProtocolTest.java"
Task: "SignedPullTest in core/src/test/java/jenkins/promotion/trust/SignedPullTest.java"
Task: "PullEndToEndTest in test/src/test/java/jenkins/promotion/PullEndToEndTest.java"

# Independent building blocks together:
Task: "TrustedController store in core/src/main/java/jenkins/promotion/trust/TrustedControllers.java"
Task: "SignedPull in core/src/main/java/jenkins/promotion/trust/SignedPull.java"
Task: "RateLimiter and ScopeCheck in core/src/main/java/jenkins/promotion/trust/"
Task: "PromotionSettings and SourceLink in core/src/main/java/jenkins/promotion/link/"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup and Phase 2 Foundational
2. Phase 3 US2 (bundles), Phase 4 US3 (preview and atomic apply): an uploaded bundle can be reviewed and applied safely
3. **STOP and VALIDATE**: `AtomicApplyTest`, `UpdatePreservesHistoryTest`, `ExportBundleTest`
4. Phase 5 US1 (pull from a linked source): the headline value; validate with `PullEndToEndTest`

The smallest independently shippable increment is US2 + US3 (upload-based promotion); US1 completes the primary scenario, with link setup UI arriving in US4.

### Incremental Delivery

1. Foundation → US2 → US3 (manual bundle promotion) 
2. US1 → US4 (linked promotion with self-service linking)
3. US5 (protected folders) → required by regulated users before production use
4. US6 (handoff), then US7 and US8 (CLI completion, audit, metrics)
5. Polish and documentation

### Parallel Team Strategy

After Foundational: one developer on US2, one on US3's engine (T034–T038), then US1 and US4 in parallel, and US5/US6/US8 in parallel once US3 is complete.

---

## Notes

- [P] tasks touch different files and have no incomplete dependencies
- The [Story] label maps each task to its spec story; Setup, Foundational and Polish tasks carry none
- Verify tests fail before implementing; commit after each task or logical group
- Avoid vague tasks, same-file conflicts and cross-story coupling beyond the listed dependencies
