# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a bundle subsystem to Jenkins core that can package jobs and folders (ItemGroups) into one ZIP bundle, carry their secrets safely, preview the change set against a target, and apply it all-or-nothing. Controllers link to each other once (fingerprint acceptance by an administrator). After that, a target pulls signed, target-encrypted bundles from a linked source without a person's account on the source. Protected folders turn applies into approval-gated promotion requests.

Technical approach (from [research.md](research.md)):

- Implement inside this checkout (Jenkins core, `core/`) as a new package `jenkins.bundle`, reusing the core pieces the spec depends on: `Items`/`XmlFile` for `config.xml`, `Secret` for secret storage, `InstanceIdentityProvider.RSA` for the controller identity key, `CrumbExclusion` for the handoff endpoint, `ItemListener` and `AsyncPeriodicWork` for lifecycle, and `ProxyConfiguration` for outbound pulls.
- Bundle = ZIP with a JSON manifest, XML configs per item, and a single encrypted secrets envelope. Two key-wrap modes: passphrase (PBKDF2-HMAC-SHA256, 600,000 iterations, AES-256-GCM) for files, and RSA-OAEP wrap to the target's public key for pulls and handoffs. Passphrases are never stored or put in URLs.
- Apply is staged: the bundle is verified and parsed, a preview is computed read-only, and apply writes item files while keeping a rollback snapshot of every touched file (FR-013).
- Core has no folder type (the Folder implementation ships as a plugin), so "folder" means any `ItemGroup`. Folder-level state (protected flag, source links) is stored in a core-owned XML file in the group's directory. Folder-specific configuration updates (FR-011) are delegated to an extension point that a folder implementation supplies.

## Technical Context

**Language/Version**: Java, at the level the core build already uses (CONTRIBUTING.md: JDK 21 or 25). No new language. Jelly views for UI, Stapler for HTTP endpoints, JavaScript only where existing Jelly/JS patterns require it.

**Primary Dependencies**: Only existing core facilities and JDK APIs (`java.util.zip`, `javax.crypto`, `java.security`, `java.net`). Existing core types: `hudson.model.Items`, `XmlFile`, `hudson.util.Secret`, `jenkins.model.identity.InstanceIdentityProvider` (RSA), `jenkins.security.RSADigitalSignatureConfidentialKey`, `hudson.security.csrf.CrumbExclusion`, `hudson.model.listeners.ItemListener`, `AsyncPeriodicWork`, `hudson.ProxyConfiguration`, `hudson.model.Job#updateNextBuildNumber`. No new third-party dependency (see research.md, decision D-08).

**Storage**: Files only, under `$JENKINS_HOME`, as Jenkins already does. Staged bundles in `$JENKINS_HOME/bundles/staging/` (encrypted, 24 h retention). Promotion requests in `$JENKINS_HOME/promotion/requests/`. Per-group settings (protected flag, source links) in `promotion.xml` in the group's directory. Per-item history in `promotion-history.xml` in the item's root directory. Trusted controllers in `$JENKINS_HOME/promotion/trusted-controllers.xml`.

**Testing**: JUnit 5 (Jupiter) with `org.jvnet.hudson.test.JenkinsRule` and `@WithJenkins`, in the `test` module, following `test/src/test/java/hudson/model/ItemsTest.java`. Unit tests for crypto, bundle format, diffing and state machine in the same module. Security tests in the style of `AbstractItemSecurityTest`. Two-controller tests use two `JenkinsRule` instances in one test or a recorded HTTP stub; a real two-JVM run is part of quickstart.md.

**Target Platform**: Jenkins controller (Linux, Windows, macOS, as core runs), modern browsers for the preview UI.

**Project Type**: Library-grade feature inside a web application (Jenkins core). Exposes HTTP endpoints and UI, so the contracts are HTTP and bundle-format contracts.

**Performance Goals**: SC-004: a folder with 312 jobs exports and previews on the target within 10 minutes. Target: export and preview of that folder in under 2 minutes on a typical controller, with streaming writes and no whole-bundle buffering in memory.

**Constraints**:
- Bundle upload max 200 MB (FR-031, configurable), enforced while streaming, before unpacking.
- No plaintext secret in staging files, logs, previews, history, or URLs (FR-015, SC-006).
- All-or-nothing apply (FR-013).
- Pulls are unsigned-refused, untrusted-refused, or stale (>5 min) refused (FR-019).
- No feature flag (FR-033).
- Permission checks before any file beyond the size check is read (Edge case: unauthorized import).

**Scale/Scope**: One folder with up to ~312 jobs and nested folders in the acceptance tests. Typical promotion is one job. Dozens of linked sources per controller at most.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). No ratified principles exist, so no gate can be evaluated against it. This is recorded as a finding for the project owner, not treated as a pass.

Gates taken from the repository's own rules instead (CONTRIBUTING.md and the spec):

- Build and style: Java code formatted with `mvn spotless:apply` (CONTRIBUTING.md). PASS by design.
- Public API: new public types and methods get `@since TODO`, as the rest of core does. Internal classes use `@Restricted(NoExternalUse.class)`. PASS by design.
- Tests: new behaviour is covered by JUnit 5 tests in `test/` (Jenkins requires tests for changes). PASS by design.
- i18n: user-visible strings go into `core/src/main/resources/jenkins/bundle/Messages.properties` through the existing `Messages` localizer. PASS by design.
- Spec requirements: each FR maps to a component in the Project Structure below. Items with external dependencies (credential ID check, folder configuration update) are isolated behind extension points and recorded as risks in research.md. PASS with recorded risks.

Re-check after Phase 1: unchanged. The design adds no new dependency, no feature flag, and no plaintext persistence.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions and alternatives
├── data-model.md        # Phase 1 output: entities, states, persisted files
├── quickstart.md        # Phase 1 output: runnable validation scenarios
├── contracts/
│   ├── bundle-format.md         # ZIP layout, manifest, encryption envelope
│   └── controller-endpoints.md  # HTTP endpoints for export, import, links, pulls, requests, handoff
├── checklists/
│   └── requirements.md  # Existing spec quality checklist
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/bundle/
├── BundleExportService.java       # FR-001..007: builds the bundle for selected items (streamed ZIP)
├── BundleImportService.java       # FR-008..015: parse, preview, apply (all-or-nothing)
├── BundleInspector.java           # FR-005: manifest and structure without passphrase
├── BundleManifest.java            # Manifest model and JSON (de)serialization
├── BundleLimits.java              # FR-031 size, staging retention, request expiry settings
├── crypto/
│   ├── PassphraseEnvelope.java    # PBKDF2-HMAC-SHA256 (600k) + AES-256-GCM
│   ├── TargetEnvelope.java        # AES-256-GCM data key wrapped with RSA-OAEP(SHA-256) to target key
│   └── PullSigner.java            # FR-019 request signature with the controller RSA key
├── secrets/
│   └── SecretFields.java          # Locates encrypted Secret values in config XML; re-encrypts on import
├── preview/
│   ├── ImportPreview.java         # Preview model: rows, missing plugins, credential IDs, labels
│   ├── PreviewBuilder.java        # Computes create/update/unchanged and warnings, read-only
│   └── LineDiff.java              # Small LCS line diff for masked side-by-side differences
├── apply/
│   ├── ItemWriter.java            # Writes config.xml and reloads items, keeps build data
│   └── RollbackJournal.java       # Snapshot of touched files for FR-013 restore
├── link/
│   ├── SourceLink.java            # Folder's named source (address, fingerprint, public key)
│   ├── LinkService.java           # Add, test, and identity fetch with redirects (FR-016)
│   ├── TrustedController.java     # Source-side accepted target (FR-017, FR-019)
│   ├── PullClient.java            # Target-side pull over ProxyConfiguration (FR-018, FR-019)
│   └── PullEndpoint.java          # Source-side pull handler, refuses bad signatures and stale requests
├── request/
│   ├── PromotionRequest.java      # FR-023..028 state machine and record
│   ├── PromotionRequestStore.java # Persistence under $JENKINS_HOME/promotion/requests
│   └── RequestExpiryWork.java     # AsyncPeriodicWork: expiry and staging cleanup
├── history/
│   └── PromotionHistory.java      # FR-029 per-item entries
├── ProtectedFolderMark.java       # FR-023 flag stored in promotion.xml
├── BundleMetrics.java             # FR-032 counters and FINE-level diagnostics (no secrets)
├── BundleExtensionPoints.java     # ExtensionPoints: FolderConfigUpdater, CredentialReferenceChecker, PromotionAuditListener
├── HandoffCrumbExclusion.java     # FR-022: exclusion limited to the handoff preview endpoint
└── BundleActions.java             # Stapler actions on ItemGroup and AbstractItem (export, import, links, requests, history)

core/src/main/resources/jenkins/bundle/
├── Messages.properties            # User-visible strings
├── *.jelly                        # Preview, import, link, request, history pages
└── *.js                           # Only if a page needs client-side diff toggling; otherwise none

test/src/test/java/jenkins/bundle/
├── BundleCryptoTest.java
├── BundleFormatTest.java
├── BundleExportTest.java
├── BundleImportPreviewTest.java
├── BundleApplyRollbackTest.java
├── BundleSecurityTest.java        # Permissions, secret masking, no plaintext in logs/history/URLs
├── LinkAndPullTest.java           # Two-JenkinsRule scenario with signature, staleness, trust
├── PromotionRequestTest.java      # Protected folders, self-approval refusal, re-pull, expiry
└── HandoffCrumbExclusionTest.java
```

**Structure Decision**: Single core package `jenkins.bundle` with sub-packages by responsibility, placed in the existing core source tree because this checkout is Jenkins core and the spec depends on core APIs (`Secret`, identity key, `ItemGroup`, CSRF). Tests go in the `test` module, the convention for core behaviour. No new Maven module. Each spec requirement area maps to one sub-package: export, import, crypto, link, request, history.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. The following are deliberate complexity choices, not violations:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Two key-wrap modes (passphrase and target RSA) | FR-003 requires passphrase files; FR-020 requires passphrase-free pulls | One mode cannot satisfy both: passphrases cannot be used by unattended pulls, and a bare target key cannot protect a manual export |
| Rollback journal for apply | FR-013 requires all-or-nothing across many items | Writing directly and hoping for no failure would break the stated requirement |
| Promotion request state machine with re-pull | FR-025 and FR-028 require approved content to match reviewed content | A single approval flag would apply content nobody reviewed |
| Extension points for folder config and credential checks | Core has no folder type or credential store | Hard-coding either would make core depend on plugins it does not ship with |
