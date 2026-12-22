# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams need to move jobs and folders between Jenkins controllers as one **bundle** that carries working secrets. They see a preview before anything changes. The plan also covers **promote from a linked source** (pull), **Promote to…** (browser handoff), **protected folders** with second-person approval, and per-item **promotion history**. Throughout, users can do nothing through this feature that they could not do by hand (G4, SC-005).

The technical approach is to build the feature in Jenkins core as package `jenkins.promotion`, reusing the core paths that already enforce "by hand" rules:

- `ModifiableTopLevelItemGroup.createProjectFromXML` for creates and `AbstractItem.updateByXml` for in-place updates. These keep builds, `nextBuildNumber` and the workspace.
- `ExtendedReadRedaction` and `Secret` to detect secrets and decide which ones may leave.
- `InstanceIdentityProvider.RSA` to sign controller-to-controller calls and to encrypt secrets to a target.
- `ProxyConfiguration` for outbound HTTP, hardened against SSRF.
- The normal crumb filter for every target-side action.

Bundles are a documented ZIP format with placeholders for secrets. Secrets are encrypted either under a passphrase (PBKDF2-SHA256 at 600k iterations with AES-256-GCM) or to the target's identity (RSA-OAEP-256 with AES-256-GCM). Imports are staged per user, previewed with masked diffs and reference checks, and applied all-or-nothing under per-item locks. A journal handles crash recovery. Protected folders turn imports into promotion requests tied to a content fingerprint, and the source is re-checked at apply. The 11 spec deviations from the PRD are implemented as written in the spec. Decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java 21 (CI builds on JDK 21 and 25, per `Jenkinsfile`). Jelly views and Groovy-free UI. JavaScript (ES2022) and SCSS through the existing webpack build in `src/main/js`.

**Primary Dependencies**: Only libraries already in Jenkins core: Stapler (web binding, `@RequirePOST`), XStream via `Items.XSTREAM2` and `XmlFile`, commons-fileupload2 (multipart), commons-io, `java.util.zip`, JCA/JCE (PBKDF2, AES-GCM, RSA-OAEP, SHA256withRSA), `java.net.http.HttpClient` through `hudson.ProxyConfiguration`, `org.jenkinsci.remoting.util.KeyUtils` (fingerprints), and the split plugin `instance-identity` (always bundled). **No new third-party dependencies** (research R3, R8, R13, R17).

**Storage**: Files under `$JENKINS_HOME`: XmlFile/XStream for settings, requests, history and journal; ZIP and JSON for bundles. Layout is in [data-model.md](./data-model.md#storage-layout). Folder promotion settings live in `<folder>/promotion.xml`, outside `config.xml`, so imports can never change them (R2).

**Testing**:
- JUnit 5 unit tests in `core/src/test/java/jenkins/promotion/**`.
- Functional tests with `JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy` and `JenkinsRule.WebClient` in `test/src/test/java/jenkins/promotion/**`.
- `RealJenkinsRule` for two-controller tests (Stories 2 and 4).
- `JenkinsSessionRule` for crash and restart recovery.
- vitest for the small JavaScript module.

Details are in R20 and [quickstart.md](./quickstart.md).

**Target Platform**: The Jenkins controller (Linux, Windows or macOS JVM), often behind reverse proxies and HTTP proxies. Browsers supported by Jenkins core.

**Project Type**: An existing Maven multi-module web application. This is a feature in `core` with UI resources, CLI commands, and tests in `test`.

**Performance Goals**:
- SC-004: preview a 312-job nested bundle in under 60 s and apply it in under 5 minutes on a standard controller.
- SC-001: a single-job pull end to end in under 2 minutes, dominated by user time; server work should be under 5 s.
- PBKDF2 at 600k iterations costs about 0.3–0.6 s per passphrase operation, once per export or import.

**Constraints**:
- Memory must not grow with bundle size: ZIP entries are streamed, and only one item's XML and the small secrets map are held at a time (Assumption "Large exports").
- Limits: 200 MB per bundle, 10× expanded, 10,000 entries.
- No plaintext secret or passphrase may reach disk or logs.
- Apply is all-or-nothing, including across a restart.
- No CSRF exemption on target endpoints.
- No new `Permission` objects.
- FIPS-140 mode compatible (R5).

**Scale/Scope**: Folders with up to about 10,000 items per bundle (cap), and controllers with tens of thousands of jobs. The feature has 5 user stories and 37 FRs. The work is estimated at roughly 60 new Java classes, 25 Jelly views, 5 CLI commands, 4 extension points and 1 JS page module.

No `NEEDS CLARIFICATION` items remain. All unknowns were resolved in [research.md](./research.md) (R1–R21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it has no ratified principles. The spec's Assumptions already note this. Because no project gates are defined, the plan is gated on the conventions this repository enforces in practice (`CONTRIBUTING.md`, the PR template and existing core patterns) and on the spec's own non-negotiables.

| Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|
| G-1 Existing languages, frameworks and structure only (user input, CONTRIBUTING) | PASS | PASS | Java, Stapler, Jelly, XStream, and webpack JS in `core/`, `src/main/js/` and `test/`. No new modules or third-party dependencies. |
| G-2 Same permissions as by hand, no new permissions (spec G4, FR-010, SC-005) | PASS | PASS | Uses `createProjectFromXML` and `updateByXml` under `ACL.as2(user)`; R21; [http-api.md](./contracts/http-api.md) permission column. |
| G-3 Existing security guarantees kept: secrets redaction, CSRF and SSRF (spec Scope Note, Deviations 1, 4, 6, 7) | PASS | PASS | R4 reuses `ExtendedReadRedaction`. R9 adds no crumb exclusion on target endpoints, and handoff is GET plus a signed back-channel. R10 adds the SSRF policy. R5 keeps the passphrase body-only. |
| G-4 Automated tests for every change (PR template "Testing done") | PASS | PASS | R20; quickstart §1 maps every story and edge case to a test class. |
| G-5 Public API discipline: new APIs carry `@since TODO`, internals are `@Restricted(NoExternalUse)` (core convention, `update-since-todo.py`) | PASS | PASS | [extension-points.md](./contracts/extension-points.md) lists the 4 public extension points; everything else is restricted. |
| G-6 i18n and CSP-safe UI (core convention) | PASS | PASS | R18: `Messages.properties`, no inline scripts. |
| G-7 Formatting and lint (spotless, eslint, stylelint) | PASS | PASS | quickstart §1 lint row. |
| G-8 Backward compatibility: no change to existing `config.xml` formats or URLs | PASS | PASS | Promotion data is stored in new files only. Existing endpoints are untouched, and `AbstractItem` is not modified. |

**Result**: All gates pass and there are no violations, so Complexity Tracking is empty. Recommendation: ratify a constitution with `/speckit-constitution` so that later features have explicit gates.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R21
├── data-model.md        # Phase 1: entities, storage layout, state machines
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── bundle-format.md     # Bundle ZIP format v1 (public, FR-005)
│   ├── http-api.md          # Target-side and user-facing HTTP/JSON endpoints
│   ├── source-protocol.md   # Signed controller-to-controller protocol
│   ├── cli.md               # CLI commands
│   └── extension-points.md  # Public Java extension points
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── PromotionConfiguration.java          # GlobalConfiguration: limits, retention, expiry, private-address allowlist (FR-035)
├── PromotionStatistics.java             # counters (FR-036)
├── PromotionListener.java  PromotionEvent.java  PromotionOrigin.java      # public extension point (FR-034)
├── bundle/
│   ├── BundleManifest.java  ManifestItem.java
│   ├── BundleWriter.java                # streaming export, placeholder substitution (FR-001..FR-004)
│   ├── BundleReader.java                # streaming read + limits + path validation (FR-008)
│   ├── BundlePaths.java                 # entry name <-> item path, checkGoodName
│   ├── SecretPlaceholders.java          # detect via Secret.ENCRYPTED_VALUE_PATTERN, substitute both ways
│   └── BundleExportAction.java          # item action "bundle" (UI + API)  + TransientActionFactory
├── crypto/
│   ├── PassphraseCipher.java            # PBKDF2 + AES-GCM (FR-004)
│   ├── IdentityCipher.java              # RSA-OAEP + AES-GCM to target identity (FR-021)
│   ├── BundleSigner.java                # signature.json
│   ├── ControllerIdentity.java          # wraps InstanceIdentityProvider.RSA + KeyUtils.fingerprint
│   └── ContentFingerprint.java          # HMAC-based stable fingerprint (FR-029)
├── importing/
│   ├── StagedImport.java  StagingStore.java  StagingCleanup.java (AsyncPeriodicWork)   # FR-015
│   ├── PreviewService.java  ImportPreview.java  PreviewRow.java                       # FR-009
│   ├── BundleReferenceInspector.java  PluginVersionInspector.java
│   ├── LabelExpressionInspector.java  CredentialsIdInspector.java  CredentialsIdResolver.java
│   ├── BundleImportGuard.java  ViewChangeGuard.java                                    # FR-010
│   ├── ApplyService.java  ApplyJournal.java  PromotionApplyLock.java                   # FR-011, FR-012
│   └── JournalRecovery.java             # @Initializer before JOB_LOADED
├── folder/
│   ├── PromotionFolderSettings.java     # promotion.xml (protected flag, sources) — FR-013, FR-026
│   ├── SourceLink.java
│   ├── PromotionFolderAction.java       # <folder>/promotion/ : import, staged, sources, from/<name>, handoff, requests
│   └── PromotionFolderActionFactory.java
├── link/
│   ├── PromotionHttp.java  AddressPolicy.java  FetchFailure.java     # FR-017
│   ├── SignedRequest.java  SignedRequestVerifier.java  ReplayCache.java   # FR-020
│   ├── SourceClient.java                # identity / tree / pull / handoff client
│   └── HandoffLanding.java              # GET handoff -> signed fetch -> private stage (FR-023..FR-025)
├── source/
│   ├── PromotionSourceRootAction.java   # /promotion-source/{identity,tree,pull,handoff}
│   ├── PromotionSourceCrumbExclusion.java
│   ├── TrustedTarget.java  TrustedTargets.java   # FR-018
│   ├── HandoffTicket.java  HandoffTicketStore.java
│   ├── PromoteToAction.java             # item action "promote-to" on the source
│   └── PromotionManagementLink.java     # /manage/promotion (trusted targets + statistics)
├── request/
│   ├── PromotionRequest.java  RequestState.java  PromotionRequestStore.java
│   ├── PromotionRequestService.java     # create / approve / refresh / withdraw / apply-with-recheck (FR-027..FR-031)
│   └── PromotionRequestExpiry.java      # AsyncPeriodicWork
├── history/
│   ├── PromotionHistory.java  PromotionHistoryEntry.java
│   └── PromotionHistoryAction.java  PromotionHistoryActionFactory.java   # FR-033
├── diff/LineDiff.java                   # Myers line diff, masked rendering
└── cli/
    ├── ExportBundleCommand.java  ImportBundleCommand.java  BundleInspectCommand.java
    └── ListPromotionRequestsCommand.java  ApprovePromotionRequestCommand.java

core/src/main/resources/jenkins/promotion/**     # Jelly views + Messages.properties + help-*.html
src/main/js/pages/promotion/{index.js,promotion.scss}   # source tree picker, diff toggles (webpack entry)
webpack.config.js                                 # + "pages/promotion" entry
docs/                                             # (bundle format published as an .adoc at implementation time)

core/src/test/java/jenkins/promotion/**           # unit tests (crypto, reader limits, signatures, AddressPolicy, LineDiff, ContentFingerprint, RequestState)
test/src/test/java/jenkins/promotion/
├── ExportImportTest.java  PreviewTest.java  ApplyAtomicityTest.java  PromotionCrashRecoveryTest.java
├── FolderSettingsTest.java  ProtectedFolderRequestTest.java  HistoryTest.java  CliTest.java
├── PullTwoControllersTest.java  HandoffTwoControllersTest.java  PromotionScaleTest.java
└── security/ (SecretExposureTest, PermissionParityTest, CsrfTest, SsrfTest, SignedRequestTest, ApprovalIntegrityTest)
```

**Structure Decision**: Everything lives in the existing `core` module under one new package, `jenkins.promotion`, split by concern. Each concern maps to one or two user stories, so `/speckit-tasks` can schedule them independently:

| Package | Stories |
|---|---|
| `bundle`, `crypto`, `importing`, `history` | Story 1 and Story 5 (P1/P3) |
| `folder`, `link`, `source` | Story 2 (P1) |
| `request` | Story 3 (P2) |
| `link/HandoffLanding` and `source/PromoteToAction` | Story 4 (P3) |

UI follows core's Jelly and `src/main/js/pages/*` pattern. CLI commands follow `jenkins.cli`/`hudson.cli` conventions. Tests follow the `core` (unit) and `test` (functional) split. No change is made to `cli/`, `war/` (beyond the bundled assets) or `websocket/`.

### Delivery order (for `/speckit-tasks`)

1. **Foundation**: `PromotionConfiguration`, `ControllerIdentity`, `crypto/*`, `bundle/*` reader and writer with limits, `LineDiff`.
2. **Story 1 (MVP)**: export action and CLI, staging, preview and inspectors, apply with journal and locks, history, statistics.
3. **Story 2**: folder settings and links, `PromotionHttp` and `AddressPolicy`, the source root action, trusted targets, signed protocol, pull UI.
4. **Story 3**: protection detection in preview and apply, the request store and service, expiry, CLI.
5. **Story 5**: history UI, `PromotionListener` notifications (alongside each story).
6. **Story 4**: handoff tickets, Promote to… action, and the handoff landing page.

## Post-Design Constitution Re-check

The table above shows the post-design column. Phase 1 artifacts introduce no new dependencies, modules, permissions or CSRF exemptions on target endpoints. The single crumb exclusion is limited to the three signature-authenticated, cookie-less source endpoints (R9), which is justified in [source-protocol.md](./contracts/source-protocol.md). All gates still pass.

## Risks & Follow-ups

- **DNS rebinding** between the address check and `HttpClient` resolution (R10). This is mitigated (no response bodies are shown, and only folder owners can trigger the fetch) but not eliminated. It should be flagged to the security review.
- **Credentials check** depends on a `CredentialsIdResolver` from the `credentials` plugin, which is outside this repository. Until it exists, the preview shows "credential IDs could not be checked" (R13).
- **Folder permission properties** (for example matrix-auth on folders) are protected only once their plugins add a `BundleImportGuard` (R14). Core's own promotion settings are protected by construction (R2).
- **The replay cache is per JVM.** Restart is covered by the boot-time rule (R8). Multi-replica controllers (CloudBees HA) are out of scope.

## Complexity Tracking

No Constitution Check violations, so this section is intentionally empty.
