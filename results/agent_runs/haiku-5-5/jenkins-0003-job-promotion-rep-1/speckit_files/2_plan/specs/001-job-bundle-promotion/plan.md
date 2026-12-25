# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Research**: [research.md](research.md) | **Data model**: [data-model.md](data-model.md) | **Contracts**: [contracts/](contracts/) | **Validation guide**: [quickstart.md](quickstart.md)

## Summary

Teams export a job or folder as one bundle file, with its secrets protected by a passphrase, and import it on another controller after a preview that shows create / update / unchanged per item, masked configuration diffs and warnings. Promotion between controllers runs controller-to-controller: a target controller pulls a bundle from a linked source, using signed requests and fingerprint-accepted trust, and applies it through the same preview. Promotion into protected folders creates a request that a second person approves.

The technical approach (from [research.md](research.md)) is to build this into the Jenkins core codebase in a new `jenkins.bundle` package, reusing the existing item APIs (`createProjectFromXML`, `updateByXml`), the `Secret` converter, the controller's instance identity keys, and the CLI and CSRF extension points. Bundles are ZIP archives with plain JSON and XML entries and a per-secret AES-256-GCM section keyed by PBKDF2 for passphrase bundles or by RSA-OAEP for pulls. Apply is preview-checked (per-item config hashes), locked per item, and all-or-nothing with rollback.

## Technical Context

**Language/Version**: Java (release level of the repository's parent POM, `pom.xml` / `core/pom.xml`; the repository is Jenkins core `2.591-SNAPSHOT`)

**Primary Dependencies**: None added. Uses the JDK (`java.util.zip`, `javax.crypto`, `java.security`), Jenkins core APIs (`hudson.model.ItemGroupMixIn`, `AbstractItem.updateByXml`, `hudson.util.Secret`, `jenkins.model.identity.InstanceIdentityProvider`, `hudson.cli.CLICommand`, `hudson.security.csrf.CrumbExclusion`, `hudson.model.PeriodicWork`), Stapler and Jelly for HTTP and views, XStream via `Items.XSTREAM2` for item configuration.

**Storage**: Files under `$JENKINS_HOME/promotion/` (XML via `XmlFile`, JSON for the manifest in bundles, staged ZIP files), and per-item `promotion-history.xml` in each item's root directory. No database.

**Testing**: JUnit 5 Jupiter tests in `core/src/test/java/jenkins/bundle/` and `core/src/test/java/hudson/cli/` (existing pattern: `core/src/test/java/hudson/cli/ListJobsCommandTest.java`), with the Jenkins test harness for controller-level tests. Formatting checks through Spotless and Checkstyle (`pom.xml`, `src/checkstyle/`).

**Target Platform**: Linux, macOS and Windows controllers, as for Jenkins core. Browser UI for the web interface.

**Project Type**: Web application core (Stapler HTTP and Jelly UI, CLI, and a controller-to-controller protocol) within an existing Maven multi-module build.

**Performance Goals**: Export and import of a 300+ job nested tree as a single operation (SC-007) without unbounded memory (streamed export, R11). Preview for a 300-item bundle completes in one request. Median preview-to-apply under 2 minutes for a single job (SC-001), which is a user-time measure; apply of one job is expected well under 1 second on the controller.

**Constraints**: Bundle size at most 200 MB by default (FR-046). Secrets never readable without the passphrase (FR-004). No target change before Apply (FR-010, SC-004). Signed requests accepted only within 5 minutes (FR-025). PBKDF2 at 600 000 iterations per passphrase derivation. No passphrase stored (spec Assumptions). Must not grant permissions beyond the UI (FR-032).

**Scale/Scope**: Folder trees of up to several hundred items per operation (SC-007); a handful of linked sources per folder; promotion requests retained for the expiry window (7 days) and history kept per item.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance sections contain placeholders (`[PRINCIPLE_1_NAME]` and so on), and no version is ratified. **No constitutional gates can be evaluated**, so no gate passes or fails on that basis. This is recorded rather than silently skipped.

The repository's own conventions are applied as the working standard instead:

| Convention | How the plan meets it |
|---|---|
| Spotless and Checkstyle must pass (`pom.xml`, `src/checkstyle/`) | All new Java is formatted to the Spotless configuration; tasks include a spotless and checkstyle check. |
| JUnit 5 for new tests (`core/pom.xml`, existing tests) | All new tests are Jupiter tests; no JUnit 4 imports (the build bans them, `ban-junit4-imports`). |
| Use existing core extension points and APIs rather than new frameworks | Uses `CLICommand`, `CrumbExclusion`, `PeriodicWork`, `ItemListener`, `ExtensionPoint`. No new dependency. |
| Restricted APIs annotated | New internal classes that must not be called by plugins are annotated `@Restricted(NoExternalUse.class)`. Public extension points are `@Restricted(Beta.class)` until the design review. |
| Security-sensitive code reviewed against existing crypto (`jenkins.security`) | Secret handling uses `Secret` and the identity keys; no new key storage. |

**Post-design re-check**: the same conventions hold after Phase 1. The design adds one core change to a sensitive class (`hudson.util.Secret.ConverterImpl`, R4), which is recorded in Complexity Tracking below.

**Gate result**: PASS on repository conventions; constitution not evaluated (unfilled).

## Design Overview

Components (all new unless noted; package `jenkins.bundle` in `core/src/main/java/`):

- **Bundle format**: `BundleWriter` (streaming ZIP writer), `BundleReader` (validated ZIP reader with size limit and zip-slip checks), `BundleManifest` (JSON model), `BundleFormat` (constants: entry names, verifier plaintext, placeholder syntax). Contract: [contracts/bundle-format.md](contracts/bundle-format.md).
- **Secrets**: `BundleCrypto` (PBKDF2 key derivation, AES-256-GCM per value, RSA-OAEP wrap for pulls), `BundleSecretSink` (thread-local hook used by the export serialization path, R4). Core change: `hudson.util.Secret.ConverterImpl` consults the sink when set.
- **Export**: `BundleExporter` walks the tree the user may read (`Item.EXTENDED_READ`), serializes each item's configuration through `Items.XSTREAM2` with the sink active, and streams entries to `BundleWriter`.
- **Preview**: `BundlePreviewer` parses a bundle, computes per-item action and diff (secrets masked), collects warnings through the core `BundleReferenceChecker` extension point and plugin contributions (R12), and stages the result in `PreviewStore`.
- **Apply**: `BundleApplier` re-checks permissions and per-item hashes (R5), takes per-item locks in sorted order (R6), records prior state, writes through `ItemGroupMixIn.createProjectFromXML` or `AbstractItem.updateByXml` (R7), and rolls back on any failure. For protected targets it creates a request instead (`PromotionRequestStore`).
- **Promotion requests**: `PromotionRequestStore`, `PromotionRequestService` (approve, expire, refresh), state machine from [data-model.md](data-model.md). Expiry via a `PeriodicWork` (`BundleCleanupWork`), which also removes staged files after 24 hours.
- **Protected folders and history**: `ProtectedFolderStore` (keys updated by `ItemListener`), `PromotionHistoryStore` (per item, FR-042/043).
- **Linked controllers**: `SourceLinkStore` (per folder), `TrustedControllerStore` (source side), `ControllerIdentity` (fingerprint, public key from `InstanceIdentityProvider`), `SignedRequestClient` and `SignedRequestVerifier` (canonical request, timestamp window, RSA-SHA256, see [contracts/controller-protocol.md](contracts/controller-protocol.md)), `LinkedControllerClient` (identity fetch with redirects, tree, pull).
- **Web and HTTP**: `BundleAction` (`TransientActionFactory` on item groups and the root), Jelly views under `core/src/main/resources/jenkins/bundle/`. Browser handoff: `BundleHandoffCrumbExclusion` (`CrumbExclusion`, GET-only, preview only, R9).
- **CLI**: `ExportBundleCommand`, `ImportBundleCommand`, `BundleInspectCommand`, `ListPromotionRequestsCommand`, `ApprovePromotionRequestCommand` in `core/src/main/java/hudson/cli/`. Contract: [contracts/cli.md](contracts/cli.md).
- **Configuration**: `BundleConfiguration` (`GlobalConfiguration`: max size, staging retention, request expiry).
- **Statistics**: `BundleStatistics` for FR-044 counters and median preview-to-apply.

Apply sequence (identical for upload, pull, CLI and handoff sources):

1. Re-check permissions for every row.
2. If the target is protected (or inside a protected folder), create a request (`202`) and stop.
3. Take per-item locks in sorted order; recompute `config.xml` hashes; refuse with `409` on mismatch (FR-017).
4. For each row, record the prior state and write. On any failure, restore every prior state and delete items created by this apply (FR-016).
5. Append history entries (FR-042) and release locks.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 decisions (R1–R12)
├── data-model.md            # Phase 1 entities and state machine
├── quickstart.md            # Phase 1 validation guide
├── contracts/
│   ├── bundle-format.md     # ZIP layout, manifest, secret encoding
│   ├── http-api.md          # Web and HTTP routes
│   ├── cli.md               # CLI commands and exit codes
│   └── controller-protocol.md  # Identity, trust, signed requests, pulls
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks (not created here)
```

### Source Code (repository root)

Repository layout (existing): `core/` (Jenkins core Java sources and resources), `cli/` (the CLI client), `test/` (test harness support), `war/`, `websocket/`, `bom/`. The feature is added to `core/`.

```text
core/src/main/java/jenkins/bundle/
├── BundleFormat.java
├── BundleReader.java
├── BundleWriter.java
├── BundleManifest.java
├── BundleCrypto.java
├── BundleSecretSink.java
├── BundleExporter.java
├── BundlePreviewer.java
├── BundleApplier.java
├── BundleReferenceChecker.java          # extension point (R12)
├── PreviewStore.java
├── PromotionRequest.java
├── PromotionRequestStore.java
├── PromotionRequestService.java
├── PromotionHistoryStore.java
├── ProtectedFolderStore.java
├── ProtectedFolderListener.java         # ItemListener: rename and delete keys
├── SourceLink.java
├── SourceLinkStore.java
├── TrustedController.java
├── TrustedControllerStore.java
├── ControllerIdentity.java
├── SignedRequestClient.java
├── SignedRequestVerifier.java
├── LinkedControllerClient.java
├── BundleAction.java
├── BundleHandoffCrumbExclusion.java
├── BundleCleanupWork.java               # PeriodicWork: expiry, staging retention
├── BundleConfiguration.java             # GlobalConfiguration
└── BundleStatistics.java

core/src/main/java/hudson/cli/
├── ExportBundleCommand.java
├── ImportBundleCommand.java
├── BundleInspectCommand.java
├── ListPromotionRequestsCommand.java
└── ApprovePromotionRequestCommand.java

core/src/main/java/hudson/util/Secret.java   # modified: ConverterImpl consults BundleSecretSink

core/src/main/resources/jenkins/bundle/
├── BundleAction/                        # Jelly views: export, import, preview, requests, links
├── PromotionRequest/
├── BundleConfiguration/
└── Messages.properties                  # localized strings (translation via repo tooling)

core/src/test/java/jenkins/bundle/
├── BundleCryptoTest.java
├── BundleReaderTest.java                # zip-slip, size limit, truncation, verifier
├── BundleExporterTest.java              # permission filtering, secret placeholders
├── BundlePreviewerTest.java             # create/update/unchanged, masking, warnings
├── BundleApplierTest.java               # build-number preservation, rollback, stale hash
├── PromotionRequestServiceTest.java     # approval rules, expiry, item-list hash
├── SignedRequestTest.java               # canonical form, timestamp window, trust
├── BundleHandoffTest.java               # crumb exemption scope
└── BundleCliTest.java                   # exit codes in core/src/test/java/hudson/cli/ style

core/src/test/java/hudson/cli/
└── BundleCommandsTest.java              # command-level behaviour
```

**Structure Decision**: Everything goes into `core` because the feature needs core-only pieces (controller identity, `Secret` converter, CLI, CSRF). The package `jenkins.bundle` groups the feature so it can be reviewed and removed as one unit. Folder semantics are written against `ItemGroup`, so the feature does not depend on the Folders plugin. Public surface is limited to the CLI commands, the HTTP routes and the `BundleReferenceChecker` extension point; everything else is `@Restricted`.

## Decisions Recorded for the Design Review

These are the choices made without a human reviewer, as the Spec Kit workflow asks. Each one is also in [research.md](research.md).

| # | Decision | Where |
|---|---|---|
| D1 | Implement in Jenkins core, package `jenkins.bundle` | R1 |
| D2 | ZIP container, JSON manifest, per-entry streaming | R2, R11 |
| D3 | PBKDF2-HMAC-SHA256 (600 000 iterations) + AES-256-GCM for passphrases | R3 |
| D4 | Secret detection through the `Secret` converter, not regex over XML | R4 |
| D5 | Hash-checked apply instead of holding locks across a preview | R5 |
| D6 | Per-item locks and file-level rollback for all-or-nothing apply | R6 |
| D7 | Keep build history with `updateByXml`; new items get target numbering | R7 |
| D8 | Instance RSA identity, SHA-256 fingerprints, signed requests with 5-minute window, RSA-OAEP key wrap for pulls | R8 |
| D9 | Browser handoff preview exempt from crumbs; apply is never exempt | R9 |
| D10 | State under `$JENKINS_HOME/promotion/`, per-item history with the item | R10 |
| D11 | Missing-reference checks as an extension point; warnings never block | R12 |
| D12 | Pulls are limited to a source-administrator allow-list per link, empty by default (see Risks) | controller-protocol.md |

## Risks and Open Points

1. **Pull visibility (highest priority to decide)**: the controller protocol authenticates the *controller*, not the folder owner. A folder owner on the target could browse and pull items on the source that they could not see there. The contract currently defaults to "all items the source administrator accepted the target to read". The design review must choose one of: (a) default to a per-link item allow-list chosen by the source administrator, (b) add a user-delegated check that uses the user's identity, which conflicts with FR-026 and the "no account on the source" requirement, or (c) accept the default and document it. The plan implements (a) as the default: the source administrator's acceptance includes an item-prefix allow-list, which defaults to empty, so no items are pullable until the administrator grants one. This keeps the spec's acceptance flow but makes the trust decision explicit. **Confirm at design review.**
2. **Folder type**: core has no folder implementation. The feature is written against `ItemGroup`; behaviour on the Folders plugin's folders is untested until the tasks step adds an integration test with that plugin.
3. **Core scope and release**: the spec requires no feature flag (FR-047), so this ships in every core release that includes it. The design review should confirm this is intended.
4. **Secret converter hook (R4)**: a small change to `hudson.util.Secret.ConverterImpl`, a sensitive class. It is guarded by a thread-local that is empty outside bundle export and import, and it needs its own tests.
5. **FIPS**: PBKDF2 and AES-GCM are approved algorithms, but the controller's FIPS mode (`jenkins.security.FIPS140`) must be tested with the JDK provider.
6. **Passphrase strength and cost**: the 12-character minimum (contract) and PBKDF2 cost are chosen here; both should be reviewed against the security team's standard.
7. **Protocol transport**: plain HTTP is permitted only by explicit administrator choice; the link form warns.
8. **Spec open points resolved here**: large-export streaming (R11), build numbering (R7) and plugin warnings (R12) follow the spec's Assumptions.

## Complexity Tracking

> No constitution is ratified, so there are no constitution violations to justify. The table records the complexity this plan adds beyond the spec's minimum, and why.

| Added complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| New crypto format (PBKDF2 + AES-GCM, RSA-OAEP key wrap) | FR-004 (passphrase), FR-027 (no passphrase for pulls) | Reusing the master key would make passphrase bundles unreadable elsewhere; plain RSA cannot carry a variable-size payload. |
| Change to `Secret.ConverterImpl` (R4) | Reliable identification of secret fields for export and placeholder import | Regex over XML matches almost every alphanumeric string (`Secret.ENCRYPTED_VALUE_PATTERN`), which would corrupt ordinary values. |
| Five persistent stores under `$JENKINS_HOME/promotion/` (R10) | No folder type in core; state must survive restarts | Storing state on folder config is not possible in core. |
| Signed controller protocol (R8) | FR-025, FR-026, FR-027 | Shared API tokens would require accounts on the source (forbidden) and would be anonymous (FR-033). |
| Separate preview and apply routes for handoff (R9) | FR-030 crumb exemption without allowing cross-site apply | Exempting apply would allow a cross-site change under a victim's session. |
