# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Add to Jenkins core a way to package items (jobs and folders, i.e. `ItemGroup`s) into a single **bundle** file, preview exactly what an import would change, and apply it all-or-nothing. Secrets travel inside the bundle encrypted, either under a passphrase chosen by the exporter (manual export/import) or under the target controller's own identity key (linked pulls). Controllers can be linked so a target pulls from a source with a signed, time-limited request; a browser "Promote to…" handoff stages a preview on the target only. Folders can be marked protected, which turns imports and promotions into approval-gated promotion requests whose approval is bound to the exact previewed content.

Technical approach (from [research.md](research.md)):

- Implemented inside this repository's Jenkins core (`core/`), in a new package `jenkins.bundle`, because the feature depends on core internals: the `Item`/`ItemGroup` model and its permissions, `Secret` and `ConfidentialStore`, the controller identity key (`InstanceIdentityProvider`), and `ProxyConfiguration`.
- Bundle = ZIP container with a JSON `manifest.json`, each item's XML configuration at its relative path, and a `secrets.enc` entry holding secret values encrypted with AES-256-GCM. The content key is derived from the passphrase (PBKDF2-HMAC-SHA256) or wrapped with RSA-OAEP to the target's identity key for pulls.
- Preview and apply are two phases over the same staged data. Apply snapshots every prior configuration before writing and restores them on any failure.
- Stapler/Jelly UI via `TransientActionFactory` on `Item` and `ItemGroup`, plus `UnprotectedRootAction` for the source-side pull endpoint. No feature flag (FR-038).

## Technical Context

**Language/Version**: Java 21 (the minimum in `CONTRIBUTING.md`; CI also runs JDK 25 per `Jenkinsfile`). Jelly views for UI, Localizer `Messages.properties` for strings.

**Primary Dependencies**: Jenkins core only (Stapler/Jelly, XStream2 via `Items.XSTREAM2`, `hudson.util.Secret`, `jenkins.security.ConfidentialStore`, `jenkins.model.identity.InstanceIdentityProvider`, `hudson.ProxyConfiguration`, `net.sf.json` — the JSON library used by 119 core source files). No new third-party dependencies. JDK `java.util.zip`, `javax.crypto`, `java.security`.

**Storage**: Files under `$JENKINS_HOME` (no database, consistent with Jenkins):
- item configuration stays in each item's `config.xml`;
- folder bundle settings (protected mark, source links, trusted controllers) in a `bundle-settings.xml` file in the folder's root directory;
- global settings and counters in `$JENKINS_HOME/bundles/`;
- staging data in `$JENKINS_HOME/bundles/staging/<id>/`;
- promotion requests in `$JENKINS_HOME/bundles/requests/<id>/`.

**Testing**: JUnit 5 (Jupiter) and Mockito for unit tests under `core/src/test/java/jenkins/bundle/`; `jenkins-test-harness` `JenkinsRule` for integration tests under `test/src/test/java/jenkins/bundle/`. Spotless and SpotBugs run as part of the build (`pom.xml`: `spotless.check.skip`, `spotbugs.threshold`). JUnit 4 imports are banned (`ban-junit4-imports`).

**Target Platform**: Jenkins controller (Linux, Windows, macOS). Server-side only; no agent involvement.

**Project Type**: Core feature inside a Jenkins web application (server-side Java with a web UI and an HTTP and CLI API).

**Performance Goals**: Export and preview of a 300-item folder tree on a test controller in under 60 seconds each; apply in under 120 seconds. These are planning targets to be measured in the trials (SC-001, SC-007). Memory must not grow with item count: items are streamed into the ZIP and compared one at a time.

**Constraints**:
- Default maximum bundle size 200 MB, checked before any content is written or returned (FR-006).
- Passphrase only in a POST body or form, never in a URL (FR-003).
- Pulls are signed and accepted only within 5 minutes of the timestamp (FR-018).
- Staging retained 24 hours by default; requests expire after 7 days by default (FR-035, FR-036).
- Public API added to core needs `@since` tags (`update-since-todo.py`) and must stay compatible with the LTS baseline (June 2027).
- Outbound HTTP to a source goes through `ProxyConfiguration` (existing proxy settings, FR and Assumptions).
- No secret value in logs, previews, history or error messages (SC-004).

**Scale/Scope**: One folder tree up to several hundred items (SC-007 targets 300+) at a time; a few linked controllers per folder; tens of open promotion requests. Out of scope: agents, clouds, global configuration, credential stores, build records, artifacts, workspaces, plugin installation, two-way sync.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`), so it has no ratified principles to gate against. Gates are therefore taken from the repository's own conventions (`CONTRIBUTING.md`, `Jenkinsfile`, `pom.xml`) and from the non-negotiable requirements in the spec. This is recorded as a decision in [research.md](research.md) (R0).

| Gate | Source | Status |
|------|--------|--------|
| Build and tests run with the project's own toolchain (Maven, JDK 21+, JUnit 5, JenkinsRule) | `CONTRIBUTING.md`, `pom.xml` | PASS: planned in the existing modules |
| No new third-party dependency | repository convention | PASS: only JDK and existing core libraries |
| Reuse existing permissions (Item/Create, Item/Configure, Item/ExtendedRead) and no new roles | FR-032, Assumptions | PASS |
| No feature flag | FR-038 | PASS |
| Secrets never in plaintext in bundle, preview, history, logs | FR-003, SC-004 | PASS by design (see data-model.md and research.md R4–R6) |
| Public API marked with `@since` | repository convention | PASS: all new public types get `@since` |
| Apply is all-or-nothing | FR-011 | PASS by design (R9) |

**Result**: No gate violations. Nothing requires a Complexity Tracking justification beyond the new package below.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── bundle-format.md # ZIP layout, manifest, secret protection
│   ├── http-api.md      # Stapler endpoints (browser, API, pull, handoff)
│   └── cli.md           # Jenkins CLI commands
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created by /speckit-plan)
```

### Source Code (repository root)

This is a feature inside the existing Jenkins core module. The layout follows the existing packages (`jenkins.security`, `jenkins.model`, `jenkins.util`).

```text
core/src/main/java/jenkins/bundle/
├── BundleFormat.java            # ZIP entry names, manifest keys, format version constants
├── BundleManifest.java          # Manifest model (source, fingerprint, exporter, time, plugin versions, protection mode)
├── BundleExporter.java          # Walks items the user can EXTENDED_READ, streams ZIP, size pre-check
├── BundleReader.java            # Opens a bundle, checks passphrase/key, parses manifest and items
├── BundleImporter.java          # Builds preview (create/update/unchanged) and applies all-or-nothing
├── BundleCrypto.java            # PBKDF2 + AES-256-GCM; RSA-OAEP key wrap to target identity
├── SecretHandling.java          # Finds encrypted Secret values in config XML; placeholders; re-protection on apply
├── ConfigDiff.java              # Canonical configuration comparison and side-by-side view with secrets masked
├── CredentialReferences.java    # Lists credential IDs referenced by config (FR-005)
├── StagingStore.java            # Staging directories, retention cleanup (PeriodicWork)
├── PromotionRequest.java        # Request model and state machine (open, approved, applying, applied, failed, expired)
├── PromotionRequestStore.java   # Persistence under $JENKINS_HOME/bundles/requests
├── PromotionService.java        # Approve, refresh, apply with re-checks (FR-024–FR-028)
├── FolderBundleSettings.java    # bundle-settings.xml per ItemGroup: protected flag, links, trusted controllers
├── SourceLink.java              # Link model: name, root URL, fingerprint, acceptance status
├── TrustedController.java       # Accepted controller: name, fingerprint, public key, acceptor, time
├── RemoteSourceClient.java      # Identity fetch (redirects, 2 KB snippet), signed pull via ProxyConfiguration
├── SourceEndpoint.java          # UnprotectedRootAction: signed pull and identity page on the source
├── HandoffService.java          # One-time handoff token minted on source; staging on target
├── BundleSettings.java          # GlobalConfiguration: max size, retention, request expiry (FR-035)
├── BundleMetrics.java           # Counters (FR-037) and median preview-to-apply time
├── BundleAuditListener.java     # ExtensionPoint for audit consumers (FR-031)
├── BundleActions.java           # TransientActionFactory<Item> and <ItemGroup>: Export, Import, Promote to/from, History
└── BundleApiCrumbExclusion.java # ApiCrumbExclusion limited to pull and handoff-staging paths

core/src/main/resources/jenkins/bundle/
├── BundleSettings/config.jelly
├── Messages.properties
├── help-*.html                  # In-app help; includes the bundle format description (FR-004)
├── ImportBundle/index.jelly     # Upload, passphrase, preview, Apply
├── ExportBundle/index.jelly
├── PromoteFrom/index.jelly      # Browse source tree as a tree, select items
├── PromoteTo/index.jelly        # Controller choice; POSTs to the linked controller's staging endpoint
├── Staged/index.jelly           # Preview page reached through the handoff (sign-in first)
├── PromotionRequests/index.jelly
└── PromotionHistory/index.jelly

core/src/test/java/jenkins/bundle/          # Unit tests (no Jenkins instance)
├── BundleCryptoTest.java
├── BundleFormatTest.java
├── SecretHandlingTest.java
├── ConfigDiffTest.java
├── CredentialReferencesTest.java
├── PromotionRequestTest.java
└── RemoteSourceClientTest.java  # Against a local com.sun.net.httpserver stub

test/src/test/java/jenkins/bundle/          # JenkinsRule integration tests
├── BundleExportImportTest.java      # US1, US4, US5: round-trip, unchanged, update keeps builds, all-or-nothing
├── BundlePermissionTest.java        # FR-002, FR-032, FR-034: rights checks, token user attribution
├── ProtectedFolderTest.java         # US3, FR-022–FR-028: request, self-approval refused, content-change re-approval
├── SourceEndpointTest.java          # US8, FR-018: signed pulls, stale/unsigned/untrusted refused
├── HandoffTest.java                 # US2, FR-020–FR-021: staging only, no apply, token single use
└── RetentionTest.java               # FR-036, FR-027: staging cleanup, request expiry
```

**Structure Decision**: All production code goes into one new package `core/src/main/java/jenkins/bundle/`, with its resources under `core/src/main/resources/jenkins/bundle/`. Tests follow the existing split: pure unit tests in `core/src/test/java`, and `JenkinsRule` integration tests in `test/src/test/java`. No new Maven module, no new dependency and no Markdown files in the repository beyond the Spec Kit documents. The format description for operations staff is an in-app help page (`help-*.html`), matching how Jenkins documents features. Two-controller behaviour is verified with a stub HTTP source in tests and with two real controllers in the quickstart.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No constitution violations to justify. The new package has about 25 classes. That size follows directly from the spec's scope (export, import, linking, pulls, handoff, protected requests, settings, audit and metrics). Two alternatives were considered and rejected as recorded in research.md:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate package with about 25 classes instead of extending existing classes | Spec covers six separate concerns (format, crypto, import, linking, requests, UI) | Adding all of it to `Items`, `ItemGroup` or `Job` would mix unrelated responsibilities and make the security-sensitive parts hard to review |
| Folder settings in a separate file rather than a `Folder` property | Folders (the `cloudbees-folder` plugin) are not in this repository; core only has `ItemGroup` | A property would bind the feature to a plugin that core does not ship (see research.md R2) |
