# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Add a new `jenkins.promotion` subsystem to Jenkins core that exports jobs/folders as a `.jbundle` zip (per-item `config.xml` + manifest + passphrase- or recipient-protected secrets section), imports it through a staged preview and an atomic apply, pulls bundles from linked controllers using requests signed with the instance identity, gates protected folders behind a two-person promotion request, and records per-item promotion history. Surfaces: item/folder side-panel actions, Manage Jenkins → Promotion, HTTP endpoints, and five CLI commands. Approach is detailed in [research.md](research.md).

## Technical Context

**Language/Version**: Java 17+ (as built by the root `pom.xml`, parent POM 2.1413), Jelly views, minimal vanilla JS/SCSS in `war/src/main`
**Primary Dependencies**: Jenkins core APIs only (Stapler, `Secret`, `ConfidentialStore`, `InstanceIdentityProvider`, `ItemListener`, `Items`, `ExtensionPoint`, `CLICommand`, `ManagementLink`, `GlobalConfiguration`, `Timer`, `java.util.zip`, `javax.crypto`); no new third-party libraries. A text diff uses an existing bundled library if one is present in `core` (checked during implementation), else a small internal line-diff.
**Storage**: XML files under `$JENKINS_HOME` via `XmlFile`/`AtomicFileWriter` (`jenkins.promotion/` for trusted controllers, requests, staging; per-item `promotion.xml` and `promotion-history.xml` in the item's root dir). Bundles are temp files on disk, streamed.
**Testing**: JUnit 5 unit tests in `core/src/test`; `JenkinsRule` tests in `test/src/test/java/jenkins/promotion` and `hudson/cli`; permission-matrix tests with `MockAuthorizationStrategy`. Run with `mvn -pl core,test -am test -Dtest=...`.
**Target Platform**: Jenkins controller on any JVM host (Linux server typical)
**Project Type**: Multi-module Maven project (`core`, `war`, `test`, `cli`); one feature inside `core` with tests in `test`
**Performance Goals**: 312-job nested folder export/import with preview (SC-007); median promote under 2 min (SC-001)
**Constraints**: Streamed zip I/O with bounded buffers (FR-015); PBKDF2 600k iterations; max bundle 200 MB, expansion ratio and entry-count limits; pull request skew 5 min; staging 24 h; request expiry 7 days
**Scale/Scope**: ~25 new classes, 6 Jelly view groups, 5 CLI commands, 3 docs pages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no ratified principles, so there are no formal gates to violate. In its place the plan applies the repository's own conventions (CONTRIBUTING.md, existing code style, `@Restricted(NoExternalUse.class)` for internal packages, `Messages.properties` i18n, `@RequirePOST` + permission checks, JenkinsRule tests) and the spec's security requirements.

| Gate (derived) | Pre-design | Post-design |
|---|---|---|
| Follows existing module/package structure | PASS | PASS |
| No new third-party dependency | PASS | PASS |
| Every state change is POST + CSRF-protected + permission-checked | PASS | PASS (handoff only stages; see contracts) |
| Tests accompany each requirement (incl. permission matrix) | PASS | PASS |
| No secrets in logs/history/requests | PASS | PASS (data-model field rules) |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── cli.md
│   ├── bundle-format.md
│   └── extension-points.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── bundle/        # BundleWriter, BundleReader, BundleValidator, Manifest, SecretsSection, BundleCrypto
├── preview/       # PreviewBuilder, PreviewRow, ConfigDiff, SecretMasker, Warnings
├── apply/         # ImportApplier (snapshot/restore), PromotionHistory
├── link/          # SourceLink(s), SourceFetcher, TrustedController(s), PullSigner, PullVerifier, PullAction
├── request/       # PromotionRequest, PromotionRequestStore, RequestLifecycle
├── staging/       # StagedImport, StagingStore (retention cleanup via AsyncPeriodicWork)
├── ui/            # ExportAction, ImportAction, PromoteFromAction, PromoteToAction, PromotionManagementLink, PromotionConfiguration
├── cli/           # (CLI commands live in hudson.cli per convention)
├── PromotionListener.java   # audit ExtensionPoint
└── PromotionMetrics.java
core/src/main/java/hudson/cli/
├── ExportBundleCommand.java  ImportBundleCommand.java  BundleInspectCommand.java
├── ListPromotionRequestsCommand.java  ApprovePromotionRequestCommand.java
core/src/main/resources/jenkins/promotion/**   # Jelly, Messages.properties, help
core/src/test/java/jenkins/promotion/          # unit tests (crypto, validator, diff, masker)
test/src/test/java/jenkins/promotion/          # JenkinsRule integration + permission matrix
test/src/test/java/hudson/cli/                 # CLI tests
docs/                                          # three documentation pages
```

**Structure Decision**: Single feature package in `core` mirroring existing `jenkins.*` subsystems (`jenkins.security`, `jenkins.management`), because Item/permission/XML/identity APIs live there. Folders are a plugin, not core, so folder-level settings (protected flag, source links) are stored by core in a per-item `promotion.xml` for any `ItemGroup` that is an `AbstractItem`, avoiding a plugin dependency (see research.md R2).

## Complexity Tracking

No constitution violations to justify.
