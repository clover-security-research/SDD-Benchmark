# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add to Jenkins core a portable **job bundle** (a ZIP with item `config.xml` files, a JSON manifest, an
integrity block and an encrypted secrets section) plus the flows that use it: export, staged import with
a preview, atomic apply (create or update in place, keeping build history), linked-controller pulls
signed with the instance identity key, a browser handoff that only stages, protected folders with
second-person approval bound to a content fingerprint, per-item promotion history, CLI commands, an
extension point for audit listeners, and global configuration.

The technical approach reuses what core already has: `AbstractItem.updateByXml` (keeps builds,
`nextBuildNumber`, workspace) and `ModifiableTopLevelItemGroup.createProjectFromXML` for apply;
`hudson.util.Secret` and the `ExtendedReadSecretRedaction` secret pattern to find secrets in
`config.xml`; `InstanceIdentityProvider.RSA` for signing and for encrypting pulled secrets to the
target; `ProxyConfiguration.newHttpClientBuilder()` for outbound calls; Stapler actions with
`@POST`/`@RequirePOST` and crumbs; `CLICommand` extensions; `GlobalConfiguration`; `AsyncPeriodicWork`
for retention; `@Initializer` for crash rollback. No new third-party dependency is needed: crypto uses
the JDK (PBKDF2-HMAC-SHA256 at 600,000 iterations, AES-256-GCM, RSA-OAEP-SHA256, SHA256withRSA) and
the line diff is a small in-house Myers implementation. The security departures D1–D8 from the spec
are built in (see research.md R-01…R-27).

## Technical Context

**Language/Version**: Java 21 (core targets the release set by the `org.jenkins-ci:jenkins` parent POM; Java 21 and 25 are supported at runtime), Jelly views, JavaScript (ES modules bundled by webpack from `src/main/js`), SCSS.

**Primary Dependencies**: Jenkins core only — Stapler (`StaplerRequest2`/`StaplerResponse2`, `@POST`, `@RequirePOST`, `@QueryParameter`), XStream (`XmlFile`, `Items.XSTREAM2`), `json-lib` (already in core) for manifest/protocol JSON, JDK `java.util.zip`, `javax.crypto`, `java.security`, `java.net.http.HttpClient` via `ProxyConfiguration`. Instance identity via `jenkins.model.identity.InstanceIdentityProvider` (keys supplied by the detached `instance-identity` plugin, present on standard installs). No new library is added to `core/pom.xml` or `bom/pom.xml`.

**Storage**: Files under `$JENKINS_HOME`, like the rest of core: `promotion/staging/<id>/` (staged bundles), `promotion/requests/<id>/` (promotion requests), `promotion/journal/<applyId>.xml` (apply journal for rollback), `promotion/nonces.xml` (seen request ids, source side); per item `promotion-history/` under the item's root dir; per item group `promotion.xml` under the folder's root dir (protected flag, source links); global settings in `jenkins.promotion.PromotionConfiguration.xml` and source-side trusts in `jenkins.promotion.TrustedControllersConfiguration.xml`. Secret values at rest are always `Secret`-encrypted with the controller's own key.

**Testing**: JUnit 5 (Jupiter) + Mockito in `core/src/test/java` for pure units (bundle reader/writer, crypto, validation, diff, fingerprint, protocol signing); `jenkins-test-harness` (`JenkinsRule`/`@WithJenkins`, `MockFolder`, `MockAuthorizationStrategy`, `JenkinsRule.WebClient`, `CLICommandInvoker`) in `test/src/test/java` for integration, permissions, CSRF and two-controller tests (two `JenkinsRule` instances in one test); `vitest` for any frontend module logic; Spotless/SpotBugs/ESLint via existing build.

**Target Platform**: Jenkins controller (servlet container: Winstone/Jetty), Linux/Windows/macOS; FIPS-140 mode must keep working (only FIPS-approved algorithms are used).

**Project Type**: Web application + CLI inside the existing Jenkins core Maven multi-module build (`core`, `war`, `test`, `src/main/js`).

**Performance Goals**: Export+import+apply of a 312-job nested folder in < 10 min on typical hardware (SC-004); preview of a single typical job in < 2 s; linked-controller promote end-to-end < 2 min median (SC-001); PBKDF2 derivation once per bundle (≈0.3–1 s).

**Constraints**: Streaming export/import (never hold the whole bundle in memory; FR/PRD OQ4); bundle ≤ 200 MB default, unpacked ≤ 2 GB and ≤ 50,000 entries, compression ratio ≤ 100:1 per entry; clock skew window 5 min; no passphrase or secret in URLs, logs, history or staging; no CSRF exemption on any user-session endpoint; outbound fetches via proxy settings, no response-body echo; atomic apply with crash recovery.

**Scale/Scope**: Bundles of 1 to several thousand items; dozens of source links per controller; hundreds of open requests; history entries per item unbounded but rotated (default keep last 50).

No item in Technical Context remains **NEEDS CLARIFICATION**; every choice is resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only, no ratified
principles). Per the "no one available" instruction, the gates below are taken from this repository's
own binding conventions (`CONTRIBUTING.md`, the core security model, the build's quality checks) and
from the spec's security goals G4–G6. They are recorded here so later steps evaluate the same gates.

| # | Gate (source) | Pre-design (Phase 0) | Post-design (Phase 1) |
|---|---------------|----------------------|-----------------------|
| G-1 | **Use existing languages/frameworks/structure** (user input; CONTRIBUTING) — Java in `core`, Jelly views, `src/main/js` for JS, tests in `core/src/test` and `test/src/test` | PASS — no new module, no new framework | PASS — all classes in new package `jenkins.promotion` (+ `jenkins.promotion.cli`), views under `core/src/main/resources/jenkins/promotion/...` |
| G-2 | **No new third-party dependency without need** (core dependency policy, `bom`) | PASS — JDK crypto, json-lib, in-house diff | PASS — R-04, R-17, R-26 confirm |
| G-3 | **Permission parity / no privilege escalation** (spec G4, SC-005, D1/D2/D6) | PASS — design checks Item/Create, Item/Configure, ExtendedRead, Overall/Administer exactly as by hand | PASS — permission matrix in [contracts/http-api.md](./contracts/http-api.md) and [contracts/cli.md](./contracts/cli.md); apply runs as the acting user via `ACL.as2` |
| G-4 | **CSRF protection: no new `CrumbExclusion` on user-session endpoints** (spec D3, FR-011, FR-024) | PASS | PASS — the only exclusion is `/promotion-source/` which never uses ambient authentication (anonymous, signature-authenticated, R-16) |
| G-5 | **Secrets never in URLs/logs/history/plain staging** (core `Secret` conventions, FR-003, FR-015, FR-038) | PASS | PASS — passphrase only in POST body / CLI stdin; staging stores `Secret`-encrypted values |
| G-6 | **API hygiene**: new Java types `@Restricted(NoExternalUse.class)` unless part of the extension point; public API marked `@since TODO`; Stapler web methods annotated (`@POST`/`@RequirePOST`/`@GET`) so the routing allow-list accepts them | PASS | PASS — only `PromotionListener`, its event types and `CredentialIdResolver` (R-10) are public API |
| G-7 | **Tests with every change; Spotless, SpotBugs, ESLint clean** (CONTRIBUTING "Testing changes", "Linting") | PASS | PASS — test plan in quickstart.md |
| G-8 | **Localization**: user-visible strings in `Messages.properties` / Jelly `.properties` | PASS | PASS |
| G-9 | **Backward compatibility**: no change to existing `config.xml` formats, existing endpoints or CLI commands | PASS | PASS — feature is additive; root-level import limited to administrators |
| G-10 | **FIPS-140 compatibility** (`jenkins.security.FIPS140`) | PASS | PASS — PBKDF2-HMAC-SHA256, AES-GCM, RSA-OAEP, SHA256withRSA only; passphrase minimum length enforced in FIPS mode (R-04) |

No violation → Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── bundle-format.md         # On-disk bundle format (FR-001, FR-004, FR-007)
│   ├── http-api.md              # User-facing HTTP endpoints and permissions
│   ├── source-protocol.md       # Signed target→source protocol (FR-020–FR-024)
│   ├── cli.md                   # CLI commands
│   └── extension-points.md      # PromotionListener + metrics (FR-034, FR-038)
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── bundle/
│   ├── Bundle.java                    # read-only view over a validated bundle file (ZipFile)
│   ├── BundleManifest.java            # manifest model + JSON (de)serialisation
│   ├── BundleWriter.java              # streaming export (ZipOutputStream)
│   ├── BundleReader.java              # validation: size, entries, paths, integrity
│   ├── BundleLimits.java              # max size / unpacked / entry count / ratio
│   ├── SecretExtractor.java           # finds Secret values in config.xml, swaps for placeholders
│   ├── SecretInjector.java            # re-inserts secrets on the target (Secret-encrypted)
│   ├── SecretsEnvelope.java           # passphrase (PBKDF2+AES-GCM) and identity (RSA-OAEP+AES-GCM) schemes
│   ├── BundleIntegrity.java           # per-entry SHA-256, HMAC or RSA signature
│   └── ContentFingerprint.java        # FR-023 fingerprint
├── importing/
│   ├── StagedImport.java              # owned, expiring staged bundle + preview
│   ├── StagingStore.java              # $JENKINS_HOME/promotion/staging
│   ├── PreviewBuilder.java            # create/update/unchanged/conflict rows, warnings, permissions
│   ├── Preview.java, PreviewRow.java, PreviewWarning.java
│   ├── ConfigDiff.java                # in-house Myers line diff, secrets masked
│   ├── ImportApplier.java             # atomic apply (journal, restore, delete created)
│   ├── ApplyJournal.java              # crash-safe journal
│   └── ApplyJournalRecovery.java      # @Initializer rollback before JOB_LOADED
├── link/
│   ├── PromotionFolderSettings.java   # per-ItemGroup promotion.xml: protected flag + SourceLinks
│   ├── SourceLink.java
│   ├── SourceConnectionTester.java    # identity fetch, redirects, SSRF guard, plain-language reasons
│   ├── AddressGuard.java              # loopback/link-local/etc. refusal + admin allow-list
│   ├── SignedRequest.java             # sign/verify request envelope
│   ├── TrustedControllersConfiguration.java # source side GlobalConfiguration: TrustedController + scopes
│   ├── TrustedController.java, TrustScopeRule.java
│   ├── NonceStore.java                # replay protection
│   ├── PromotionSourceAction.java     # UnprotectedRootAction /promotion-source/ (identity, tree, pull, handoff-fetch)
│   ├── PromotionSourceCrumbExclusion.java
│   └── PullClient.java                # target-side client for tree/pull/handoff-fetch
├── request/
│   ├── PromotionRequest.java          # state machine
│   ├── PromotionRequestStore.java
│   └── PromotionRequestApprover.java  # approve → re-pull → fingerprint compare → apply
├── history/
│   ├── PromotionHistoryEntry.java
│   └── PromotionHistoryAction.java    # TransientActionFactory on AbstractItem
├── web/
│   ├── ExportBundleAction.java        # per item (TransientActionFactory<AbstractItem>)
│   ├── PromotionFolderAction.java     # per ItemGroup item: import, sources, protected, requests, promote-from
│   ├── PromotionRootAction.java       # root import (admin) + /promotion/receive handoff landing
│   └── PromoteToAction.java           # source-side "Promote to…"
├── cli/
│   ├── ExportBundleCommand.java, ImportBundleCommand.java, BundleInspectCommand.java
│   └── ListPromotionRequestsCommand.java, ApprovePromotionRequestCommand.java
├── PromotionConfiguration.java        # GlobalConfiguration (size, retention, expiry, allow-list, history cap)
├── PromotionMaintenance.java          # AsyncPeriodicWork: staging/request expiry, nonce pruning
├── PromotionListener.java             # public ExtensionPoint (FR-034)
├── CredentialIdResolver.java          # public ExtensionPoint: credential ID lookup for preview warnings
├── PromotionEvent.java                # public event types
└── PromotionMetrics.java              # counters (FR-038), @ExportedBean

core/src/main/resources/jenkins/promotion/   # Jelly views, Messages.properties, help-*.html
src/main/js/pages/promotion/                 # preview diff toggle, tree picker (webpack entry)
src/main/scss/pages/_promotion.scss

core/src/test/java/jenkins/promotion/        # unit tests (JUnit 5)
test/src/test/java/jenkins/promotion/        # JenkinsRule integration/security tests
```

**Structure Decision**: Single existing Maven multi-module project. All production code goes in Jenkins
**core** under one new package `jenkins.promotion` (sub-packages above), views in the matching
resources directory, JS/SCSS in the existing webpack tree, unit tests in `core/src/test`, integration
tests in `test/src/test`. Folders are a plugin, so core addresses folders through `ItemGroup` /
`ModifiableTopLevelItemGroup` / `AbstractItem` and stores per-folder settings in a side file
(`promotion.xml`) inside the folder's root dir (R-08) rather than a plugin-specific folder property.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
