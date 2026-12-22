# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a new core feature package, `jenkins.promotion`, to Jenkins core that lets users export jobs and folders as a versioned, documented **bundle** (ZIP: `manifest.json`, per-item `config.xml`, encrypted secrets section). They can import a bundle into any item group through a **staged preview** (create / update / unchanged / blocked, masked side-by-side diff, warnings), then **apply atomically**: existing items are updated in place, and if any item fails, everything is restored from a pre-import copy. On top of that, the feature adds:

- **Linked controllers**: a target folder owner registers a source by URL and confirms its fingerprint. A source administrator accepts the target's fingerprint, scoped to source folders and target folders. Browse and pull requests are signed with the Jenkins **instance identity** RSA key and protected against replay. Pulled secrets are encrypted to the target's identity key.
- **Protected folders**: imports touching a protected folder become **promotion requests**. A different user with Item/Configure approves them. Approval is bound to per-item content fingerprints.
- **Browser hand-off** ("Promote to…"): the target receives the bundle on a stage-only, crumb-exempt endpoint that never applies.
- **Per-item promotion history**, an `ExtensionPoint` for audit listeners, administrator limits (`GlobalConfiguration`), and CLI commands.

All mutations go through the existing core code paths: `ModifiableTopLevelItemGroup#createProjectFromXML` and `AbstractItem#updateByXml`. They run as the acting user, so core's own permission checks remain the last line of defence (spec G4). The spec's 10 PRD deviations are kept as-is.

## Technical Context

**Language/Version**: Java 21 (CI builds on JDK 21 and 25 per `Jenkinsfile`); Jelly/Groovy views; small amount of JavaScript/SCSS under `war/src/main/js` and `war/src/main/scss` for the diff view and the item picker.

**Primary Dependencies**: Existing core stack only. No new third-party libraries.
- Stapler: routing, `@RequirePOST`, `@POST`, `StaplerRequest2`
- XStream2 / `Items.XSTREAM2`: item (de)serialisation
- `hudson.util.Secret`, `ConfidentialKey` / `CryptoConfidentialKey`: controller-local encryption
- `InstanceIdentityProvider.RSA`: controller identity key
- `ProxyConfiguration.newHttpClientBuilder()`: outbound HTTP
- `java.util.zip`: bundle container
- JCA: `AES/GCM/NoPadding`, `PBKDF2WithHmacSHA256`, `RSA/ECB/OAEPWithSHA-256AndMGF1Padding`, `SHA256withRSA`
- Jackson is not in core, so JSON uses `net.sf.json` (json-lib), as elsewhere in core.
- args4j: CLI.

**Storage**: Files under `$JENKINS_HOME` via `XmlFile`/`AtomicFileWriter`:
- `promotion/` holds the global settings, trusted controllers, folder settings, requests, staging, the served-pulls log and the apply journals.
- `<item rootDir>/promotion-history.xml` holds per-item history, so it moves and is deleted together with the item.
- No database.

**Testing**: JUnit 5 (`@WithJenkins` / `JenkinsRule`, `MockFolder` from jenkins-test-harness) in `test/`; plain JUnit 5 unit tests in `core/src/test`; `RealJenkinsExtension` for two-controller scenarios (link, pull, hand-off, restart during apply); `JenkinsRule.WebClient` for UI/CSRF tests; Vitest for any new JS.

**Target Platform**: Jenkins controller (servlet container / embedded Jetty 12, Linux/Windows/macOS), FIPS-140 mode respected (`jenkins.security.FIPS140`).

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `war`, `test`, `cli`).

**Performance Goals**:
- SC-004: preview of a 312-job nested folder in ≤ 60 s.
- SC-001: single-job pull from picker to applied in < 2 min median. This is dominated by user time; server work for one item stays under 5 s.
- PBKDF2 with 600,000 iterations costs about 0.3–1 s per bundle (once per import/export).

**Constraints**:
- Bundles up to 200 MB (configurable) streamed to disk and never fully held in memory. Exceptions: individual `config.xml` entries (capped at 10 MB each) and the diff of one item at a time.
- Plaintext secrets never written to disk or logs.
- Every endpoint needs CSRF protection except the signed source API and the stage-only hand-off endpoint.
- No new `ExtensionPoint` is exposed beyond `PromotionListener` and `PromotionPermissionCheck`. Everything else is `@Restricted(NoExternalUse.class)`.

**Scale/Scope**: Folders with hundreds to low thousands of items per bundle; dozens of linked sources per controller; requests in the hundreds per controller. Roughly 60–80 new Java classes, about 30 Jelly views, 8 CLI commands, about 25 test classes.

No `NEEDS CLARIFICATION` items remain. All were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It defines no principles, so there are no constitution gates to violate. This matches the assumption recorded in the spec. As the effective gates, this plan uses the repository's own contribution rules (`CONTRIBUTING.md`, existing core conventions):

| Gate (repository convention) | Pre-design | Post-design |
|---|---|---|
| G-1 Tests accompany every change (unit in `core/src/test`, functional in `test/`) | PASS: test plan per story in quickstart.md | PASS |
| G-2 `mvn spotless:apply`, Spotbugs and the `access-modifier-checker` pass; new non-API classes are `@Restricted(NoExternalUse.class)` | PASS | PASS: only `PromotionListener` and `PromotionPermissionCheck` are public API, both marked `@since TODO` |
| G-3 i18n: user-visible strings in `Messages.properties` / Jelly `${%…}` | PASS | PASS |
| G-4 Security: `@POST` / `@RequirePOST` + crumb on state changes, explicit permission checks, no new crumb exclusions beyond the two justified ones, no unsafe XML parsing (`XMLUtils.safeTransform`), `XStream2` class filtering kept | PASS | PASS: see Complexity Tracking for the two `CrumbExclusion`s |
| G-5 No new third-party dependency in `core` without strong need | PASS | PASS: none added |
| G-6 Backward compatibility: no change to existing public API signatures or on-disk formats of existing items | PASS | PASS: folder settings stored beside, not inside, folder `config.xml` |
| G-7 Documentation: javadoc on API; user docs (spec "Documentation deliverables") are on jenkins.io and tracked outside this repository | PASS | PASS |

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── bundle-format.md
│   ├── http-api.md
│   ├── source-protocol.md
│   ├── cli.md
│   └── extension-points.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── PromotionConfiguration.java          # GlobalConfiguration: max size, retention, expiry, extra redirect hosts
├── PromotionListener.java               # public ExtensionPoint (FR-037)
├── PromotionPermissionCheck.java        # public ExtensionPoint for "extra permission by hand" (FR-011)
├── PromotionStatistics.java             # counters + timing (FR-039)
├── bundle/
│   ├── BundleManifest.java              # manifest.json model + JSON (de)serialisation
│   ├── BundleWriter.java                # streaming ZipOutputStream export
│   ├── BundleReader.java                # validating ZipFile reader (FR-015)
│   ├── BundleSecrets.java               # secrets section model, placeholder substitution
│   ├── SecretExtractor.java             # finds Secret ciphertexts in config.xml, replaces with placeholders
│   ├── crypto/PassphraseCipher.java     # PBKDF2 + AES-256-GCM (FR-004)
│   ├── crypto/IdentityCipher.java       # RSA-OAEP wrapped AES-256-GCM to target identity (FR-023/026)
│   ├── crypto/ManifestSigner.java       # SHA256withRSA over manifest digest (FR-028)
│   └── ContentFingerprint.java          # per-item and per-bundle SHA-256 / HMAC fingerprints (FR-032)
├── export/
│   ├── BundleExporter.java              # permission-aware export (FR-002/003/006)
│   └── ExportAction.java                # per-item Action "Export bundle" (TransientActionFactory)
├── importing/
│   ├── StagedImport.java                # staged bundle + preview, owner, origin, expiry
│   ├── StagingArea.java                 # $JENKINS_HOME/promotion/staging, owner binding, cleanup (FR-016)
│   ├── PreviewBuilder.java              # rows: create/update/unchanged/blocked + warnings (FR-009/011)
│   ├── PreviewRow.java / PreviewWarning.java
│   ├── LineDiff.java                    # small Myers line diff with secret masking
│   ├── ImportApplier.java               # atomic apply, locking, rollback (FR-012/013/014/017)
│   ├── ApplyJournal.java                # on-disk journal + @Initializer crash recovery
│   ├── PathLockManager.java             # overlapping-path import exclusion
│   └── FolderImportAction.java          # folder Action: upload, staged/<id>, sources, requests
├── link/
│   ├── SourceLink.java                  # per-folder linked source
│   ├── IdentityFetcher.java             # SSRF-hardened identity retrieval (FR-018/019)
│   ├── SourceClient.java                # target → source signed browse/pull (FR-021/024)
│   ├── SignedRequest.java               # canonical form, signature, nonce, timestamp
│   ├── NonceCache.java                  # replay protection (FR-022)
│   ├── TrustedController.java           # source-side accepted target with scopes
│   ├── TrustedControllerStore.java      # persisted list + served-pull log (FR-025)
│   ├── SourceApi.java                   # UnprotectedRootAction /promotion-source/ (signed API)
│   ├── SourceApiCrumbExclusion.java     # CrumbExclusion for /promotion-source/ only
│   └── TrustManagementLink.java         # ManagementLink "Trusted controllers" (FR-020)
├── handoff/
│   ├── PromoteToAction.java             # source-side "Promote to…" (FR-026)
│   ├── HandoffReceiver.java             # target root action /promotion/handoff (stage-only, FR-027/028)
│   └── HandoffCrumbExclusion.java       # CrumbExclusion for exactly /promotion/handoff
├── protect/
│   ├── FolderPromotionSettings.java     # protected flag + sources per item group (beside folder config)
│   ├── FolderPromotionSettingsStore.java# persistence + ItemListener rename/delete maintenance
│   ├── PromotionRequest.java            # lifecycle state machine (FR-030..035)
│   ├── PromotionRequestStore.java       # $JENKINS_HOME/promotion/requests
│   └── RequestExpiryWork.java           # AsyncPeriodicWork: expiry + staging cleanup
├── history/
│   ├── PromotionHistory.java            # <item>/promotion-history.xml (FR-036)
│   └── PromotionHistoryAction.java      # TransientActionFactory per item
└── cli/
    ├── ExportBundleCommand.java         # export-bundle
    ├── ImportBundleCommand.java         # import-bundle
    ├── InspectBundleCommand.java        # inspect-bundle (FR-007)
    ├── ListPromotionRequestsCommand.java
    ├── GetPromotionRequestCommand.java
    ├── ApprovePromotionRequestCommand.java
    ├── RefreshPromotionRequestCommand.java
    └── WithdrawPromotionRequestCommand.java

core/src/main/resources/jenkins/promotion/**     # Jelly views, Messages.properties, help-*.html
war/src/main/js/pages/promotion/                 # diff toggling + source item picker (if Jelly-only is insufficient)
war/src/main/scss/pages/_promotion.scss

core/src/test/java/jenkins/promotion/**          # unit: crypto, BundleReader hardening, LineDiff, SignedRequest, NonceCache, state machine
test/src/test/java/jenkins/promotion/**          # JenkinsRule + MockFolder functional tests, RealJenkinsExtension two-controller tests
```

**Structure Decision**: Implement the whole feature inside the existing `core` module under a new `jenkins.promotion` package. Views go in the mirrored `core/src/main/resources` tree, functional tests in the `test` module, following how other recent core features are laid out (`jenkins.security.csp`, `jenkins.telemetry`). Folders are a plugin (`cloudbees-folder`) concept, so core targets the abstractions it owns instead:
- "folder" means any `TopLevelItem` that is a `ModifiableTopLevelItemGroup` (plus `Jenkins` itself as the root);
- folder-scoped settings are kept in a core-owned store keyed by full name, not as an `AbstractFolderProperty`.

This works with `cloudbees-folder` and `MockFolder` without depending on either. Keeping these settings outside the folder's own `config.xml` also guarantees FR-012 / Decision 5: a bundle can never change a folder's protected flag or linked sources.

## Phase summary

- **Phase 0** ([research.md](./research.md)): 16 decisions covering the bundle container, secret extraction, cryptography, the identity and signature scheme, SSRF hardening, atomic apply and crash recovery, permission evaluation, folder-settings storage, diff, CLI passphrase input, hand-off flow, metrics, and limits.
- **Phase 1**:
  - [data-model.md](./data-model.md);
  - contracts: [bundle-format](./contracts/bundle-format.md), [http-api](./contracts/http-api.md), [source-protocol](./contracts/source-protocol.md), [cli](./contracts/cli.md), [extension-points](./contracts/extension-points.md);
  - [quickstart.md](./quickstart.md).

## Post-design Constitution Check

The design was re-checked after Phase 1. There are no constitution principles (template), and repository gates G-1…G-7 still pass. The design adds two crumb exclusions and one unprotected root action. They are justified below and covered by dedicated security tests (quickstart scenarios S-SEC-*).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `CrumbExclusion` + `UnprotectedRootAction` for `/promotion-source/` | Target→source calls are machine-to-machine with no user session on the source (Meridian: no accounts on both controllers) | API-token auth would require a source account per target, which the spec rejects. Instead, each request is authenticated by an RSA signature over a canonical body with timestamp + nonce + scope checks (FR-022) |
| `CrumbExclusion` for exactly `/promotion/handoff` | A cross-origin browser POST from the source cannot carry the target's crumb | A general exclusion on `/promotion/import` would allow CSRF apply (Decision 6). The hand-off endpoint only stages and ignores `apply` (FR-027); it requires a signed manifest from a linked source (FR-028) |
| Crash-recovery journal + `@Initializer` | FR-014 / edge case "controller restarts during apply" | An in-memory rollback alone leaves partial state after a crash |
| Core-owned folder settings store instead of a folder property | Core cannot depend on `cloudbees-folder`; it also enforces Decision 5 structurally | A `JobProperty`-style property would sit in `config.xml` and could be overwritten by a bundle |
