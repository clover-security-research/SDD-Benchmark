# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundles-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundles-promotion/spec.md`

## Summary

Add to Jenkins core a "promotion" subsystem that exports jobs/folders as a `.jbundle` archive (item `config.xml` files + manifest + passphrase- or target-key-protected secrets), previews an import (create/update/unchanged, masked diffs, warnings), applies it atomically with in-place updates, and supports signed controller-to-controller pulls, browser handoff, protected folders with second-person approval, CLI/HTTP automation and per-item history.

Technical approach (details in [research.md](research.md)): a new package `jenkins.promotion` in `core` built on existing primitives — `Item`/`ItemGroup`, `AbstractItem.updateByXml` and `Items.load` for in-place updates, `Secret`/`ConfidentialStore` for secrets, `InstanceIdentityProvider` (RSA instance identity, already served at `/instance-identity`) for controller identity and signatures, `ExtensionPoint`s for listeners, `CLICommand` for CLI, `ManagementLink` for the administrator UI, Jelly + Stapler `@RequirePOST` actions for UI/HTTP. No new global permissions (spec assumption); existing `Item.CREATE/CONFIGURE/READ/EXTENDED_READ` and `Jenkins.ADMINISTER` are reused.

## Technical Context

**Language/Version**: Java 17 (core's current baseline), Jelly views, Jenkins message bundles (`Messages.properties`); minimal JavaScript (existing `src/main/js` + SCSS conventions) only for the browsable tree and diff view.

**Primary Dependencies**: Existing core libs only — Stapler, Jelly, XStream (via `XmlFile`/`Items.XSTREAM2`), `hudson.util.Secret`, `jenkins.security.ConfidentialStore`, `jenkins.model.identity.InstanceIdentityProvider`, JDK `javax.crypto` (AES-256-GCM, PBKDF2WithHmacSHA256) and `java.util.zip`, `java.net.http`/`HttpClient` (or existing `ProxyConfiguration.open`) for pulls through the corporate proxy. A text-diff helper is needed; reuse any diff library already in `core/pom.xml`, otherwise a small internal line-diff (see research R9). No new third-party dependency is planned.

**Storage**: XML files under `$JENKINS_HOME` via `XmlFile`/`Saveable`/`GlobalConfiguration`: per-folder `promotion.xml` (protected flag, source links), global `jenkins.promotion.PromotionConfiguration` (limits, trusted controllers), `$JENKINS_HOME/promotion/requests/<id>/` (request XML + staged bundle), `$JENKINS_HOME/promotion/staging/` (short-lived staging), per-item `promotion-history.xml`. Metrics via the existing Metrics plugin API-free counters (see R10).

**Testing**: JUnit 5 + `JenkinsRule` in the `test` module (`test/src/test/java/jenkins/promotion/...`), unit tests in `core/src/test/java/jenkins/promotion/...`, `MockAuthorizationStrategy` for the permission matrix (SC-004), two `JenkinsRule` instances (or one rule + a second embedded Jetty controller) for pull tests, JS unit tests with vitest only if new JS is added.

**Target Platform**: Jenkins controller (servlet container, Linux/Windows), browsers supported by the Jenkins UI.

**Project Type**: Single multi-module Maven project (core library + war + test + cli); feature lives in `core` with tests in `test` and `core`; CLI client needs no change (server-side `CLICommand`s).

**Performance Goals**: 312-job nested folder export/import within the 200 MB limit (SC-007); promote-from browse→apply in under 2 minutes median (SC-001); preview computed from staged files without loading items into the live graph.

**Constraints**: All-or-nothing apply (FR-011) with pre-import copy; no secrets/passphrases in logs or URLs; SSRF-safe fetches (FR-015); signature window 5 min with single-use nonce (FR-018); bundle limit and zip-bomb checks (FR-012); concurrent imports to same items serialized; exports built in memory/temp file within the size limit (no streaming in v1).

**Scale/Scope**: Hundreds of items per bundle, tens of trusted controllers/sources, tens of open requests; ~7 user stories, 32 functional requirements.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (placeholders only; no ratified principles), so there are no project-specific gates to violate. In its absence the plan applies the repository's own conventions (CONTRIBUTING.md, existing code style, security-by-default, tests alongside changes, localisation via `Messages.properties`) as the effective gates:

| Gate (de facto) | Status |
|---|---|
| Follows existing module layout and extension-point conventions | Pass |
| Tests added with each behaviour, incl. permission matrix | Pass (planned) |
| Security-sensitive input validated; POST + crumb for state changes | Pass (planned) |
| No new third-party dependency without justification | Pass |
| No new global permission | Pass |

**Post-design re-check**: Pass. No violations; Complexity Tracking is empty. Recommendation: ratify a real constitution separately.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundles-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── cli.md
│   └── bundle-format.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── bundle/            # BundleWriter, BundleReader, BundleValidator, Manifest, SecretsEnvelope (AES-GCM/PBKDF2, RSA-OAEP)
├── preview/           # ImportPlanner, PreviewRow, ConfigDiff, Warnings (plugins, credentials, labels)
├── apply/             # ImportApplier (snapshot/rollback, in-place update), ImportLock
├── link/              # SourceLink, SourceLinksProperty, SourceClient, SafeUrlFetcher (SSRF guard)
├── trust/             # TrustedController, PromotionConfiguration (+ManagementLink), PullEndpoint (RootAction), SignedRequest, NonceCache
├── request/           # PromotionRequest, PromotionRequestStore, RequestExpiryWork (PeriodicWork)
├── history/           # PromotionHistoryEntry, PromotionHistoryAction (TransientActionFactory)
├── ui/                # ExportAction, ImportAction, PromoteFromAction, PromoteToAction, FolderPromotionAction
├── PromotionListener.java   # ExtensionPoint (FR-029)
└── PromotionMetrics.java
core/src/main/java/hudson/cli/        # ExportBundleCommand, ImportBundleCommand, InspectBundleCommand, ListPromotionRequestsCommand, ApprovePromotionRequestCommand
core/src/main/resources/jenkins/promotion/**   # Jelly views + Messages.properties (+ help HTML)
core/src/main/resources/hudson/cli/Messages.properties   # CLI strings
core/src/main/resources/jenkins/promotion/Messages.properties
core/src/test/java/jenkins/promotion/          # unit: bundle, crypto, validator, diff, SSRF guard, signature
test/src/test/java/jenkins/promotion/          # JenkinsRule: permissions matrix, update-in-place, rollback, pull, handoff, requests, CLI
docs/                                          # promotion guide, bundle format reference, Job Import migration guide (docs deliverable)
src/main/js/ + src/main/scss/                  # only if the tree/diff widgets need JS/CSS
```

**Structure Decision**: Single feature package `jenkins.promotion` in the existing `core` module (like `jenkins.security`, `jenkins.model.identity`), CLI commands beside existing `hudson.cli` commands, integration tests in `test`. Folder-level state (protected flag, source links) is stored by core itself in a `promotion.xml` beside the item's `config.xml` and surfaced through a `TransientActionFactory` on any `ItemGroup`, so it works for the Folders plugin without a dependency and cannot be overwritten by a bundle (FR-013).

## Complexity Tracking

No constitution violations to justify.
