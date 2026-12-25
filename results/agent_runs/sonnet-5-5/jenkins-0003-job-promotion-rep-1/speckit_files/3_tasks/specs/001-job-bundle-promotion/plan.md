# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Add bundle export/import, preview-then-atomic-apply, linked-controller pulls (target-signed, source-scoped), browser handoff (stage-only), protected folders with content-bound approval, and per-item promotion history to Jenkins core. Everything lives in a new package `jenkins.promotion` in the `core` module (Java, Stapler/Jelly, `@Extension` discovery), with CLI commands under `hudson.cli`, tests in `core` (unit) and `test` (JenkinsRule / RealJenkinsRule). Key technical choices (details in [research.md](research.md)):

- **Bundle** = ZIP (`manifest.json`, `items/<path>/config.xml`, `secrets.enc`). Secret values are detected in config XML with the same technique as `ExtendedReadSecretRedaction`, replaced by `{jbundle-secret:N}` markers, and stored in `secrets.enc` (AES-256-GCM, PBKDF2-HMAC-SHA256 600k for uploads/exports; RSA-OAEP-wrapped AES-GCM key for pulls).
- **Promotion settings** (sources, protected flag) are stored in a side file in the folder's directory (`promotion-settings.xml`), not in `config.xml`. D5 then holds by construction.
- **Pull** is signed (RS256) by the target with `InstanceIdentityProvider.RSA`, 5-minute lifetime, bound to audience, item digest and a nonce. The source serves it only inside the scope its administrator granted (D2), and signs the response.
- **Apply** is a two-phase, rollback-capable write under one lock (validate-load in scratch, snapshot, write via `updateByXml`/`createProjectFromXML`, restore on any failure). Updates go through `updateByXml`, which preserves builds, next build number and workspace.
- **Approval** binds to a digest of the item list plus each item's resulting configuration, with secrets contributing through an HMAC (so swapping a secret voids approval).

## Technical Context

**Language/Version**: Java (the release level configured in the root `pom.xml`); Jelly views, Stapler routing, small amounts of vanilla JS for the tree picker/diff view (existing `src/main/js` + webpack conventions are not needed for the first cut)

**Primary Dependencies**: Existing core only: Stapler, Jelly, `hudson.util.Secret`, `jenkins.model.identity.InstanceIdentityProvider`, `hudson.security.csrf.CrumbExclusion`, `hudson.cli.CLICommand`, `ProxyConfiguration`, JDK `javax.crypto`, `java.util.zip`, Jackson-free JSON via the already-bundled `net.sf.json` / `json-lib` (see research R9). **No new third-party dependency** (a diff algorithm is reused from the already-present `java-diff-utils` if available in core, otherwise a small internal line diff; see R9).

**Storage**: Files under `$JENKINS_HOME`: `promotion/staging/<id>/` (staged bundles), `promotion/requests/<id>/` (requests), `promotion/trusted-controllers.xml`, `<folder>/promotion-settings.xml`, `<item>/promotion-history/<timestamp>.xml`. XStream/`XmlFile` for records, consistent with the rest of core. No database.

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/promotion/`; `JenkinsRule`/`RealJenkinsRule` integration tests in `test/src/test/java/jenkins/promotion/` and `test/src/test/java/hudson/cli/`; a permission-matrix test (SC-005) using `MockAuthorizationStrategy`; two-controller pull tests with one `RealJenkinsRule` source and the `JenkinsRule` target. Run with `mvn -pl core test` and `mvn -pl test test -Dtest='jenkins.promotion.*Test'`.

**Target Platform**: Jenkins controller (Linux/Windows servlet container); agents are not involved.

**Project Type**: Existing multi-module Maven web application (`core`, `war`, `cli`, `test`).

**Performance Goals**: Export+import of a 312-job nested folder within the 200 MB default limit (SC-007), preview computation proportional to item count, end-to-end single-job promotion under 2 minutes of human time (SC-001); no server-side step should exceed a few seconds for single-job promotion.

**Constraints**: No plaintext secret in bundle, staging, preview, history, logs or URLs (FR-004, D7); apply all-or-nothing (FR-012); no feature flag (FR-035); all new web methods `@RequirePOST` where state-changing; restricted API via `@Restricted(NoExternalUse)` except the audit extension point; FIPS-compatible primitives only (AES-GCM, PBKDF2-HMAC-SHA256, RSA-OAEP, RS256).

**Scale/Scope**: Up to several hundred items per bundle, bundles up to 200 MB (configurable), tens of linked sources per instance.

**NEEDS CLARIFICATION**: none remaining; all resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unmodified Spec Kit template (no ratified principles), so there are no project-specific gates to violate. The plan is instead held to the repository's own de facto standards from `CONTRIBUTING.md` and existing code: `@since TODO` tags, `@Restricted` on internal API, `Messages.properties` for i18n, license headers, SpotBugs/Spotless clean, tests alongside code, and the "never a new set of powers" rule from the spec (G4).

**Pre-Phase 0**: PASS (no gates). **Post-Phase 1**: PASS. The design adds no new module and no new third-party dependency; its one notable structural choice (a `jenkins.promotion` package in `core` rather than a plugin) is recorded in Complexity Tracking because the spec (FR-035, "no feature flag", CLI and core item actions) calls for core integration.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundle-format.md
│   ├── http-endpoints.md
│   ├── pull-protocol.md
│   ├── cli-commands.md
│   └── extension-points.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── bundle/            # BundleWriter, BundleReader, BundleManifest, SecretEnvelope (passphrase + RSA), SafeZip limits, SecretMarkers
├── preview/           # PreviewBuilder, ItemPlan, ConfigDiff, Warning checks (plugins, credential IDs, labels)
├── apply/             # ImportApplier (lock, validate-load, snapshot, write, rollback), ApprovalDigest
├── link/              # SourceLink(s) property, IdentityFetcher (bounded redirects, diagnosis), PullClient
├── trust/             # TrustedController(s), TrustedControllersLink (ManagementLink), PullEndpoint (RootAction), SignedPull, RateLimiter, ScopeCheck
├── request/           # PromotionRequest, PromotionRequests store, expiry PeriodicWork, RequestAction
├── history/           # PromotionHistoryEntry, PromotionHistoryAction (TransientActionFactory<Item>)
├── ui/                # ExportAction, ImportAction, PromoteFromAction, PromoteToAction, HandoffEndpoint (+CrumbExclusion), ProtectedFolderAction
├── staging/           # StagedBundle store, cleanup PeriodicWork
├── PromotionConfiguration.java   # GlobalConfiguration: max size, retention, expiry
├── PromotionMetrics.java
└── PromotionListener.java        # public ExtensionPoint for audit plugins
core/src/main/java/hudson/cli/
├── ExportBundleCommand.java, ImportBundleCommand.java, BundleInspectCommand.java
└── ListPromotionRequestsCommand.java, ApprovePromotionRequestCommand.java, RefreshPromotionRequestCommand.java
core/src/main/resources/jenkins/promotion/**   # Jelly views + Messages.properties (English only; translations follow the normal flow)
core/src/main/resources/hudson/cli/Messages.properties  # CLI command descriptions (existing file, new keys)
core/src/test/java/jenkins/promotion/**         # unit tests (crypto, safe zip, digest, diff, markers)
test/src/test/java/jenkins/promotion/**         # integration + permission matrix + two-controller
test/src/test/java/hudson/cli/*BundleCommandTest.java
docs/promotion/                                  # AsciiDoc: promoting-jobs, bundle-format-reference, migrating-from-job-import-plugin
```

**Structure Decision**: Single feature package in the existing `core` module (no new Maven module), with item/folder actions contributed through `TransientActionFactory` so they apply to jobs and to any `ItemGroup` (including folders from the Folders plugin, which is not part of core), and CLI commands in `hudson.cli` following `CopyJobCommand`/`GetJobCommand`. Documentation goes under `docs/promotion/` as AsciiDoc next to the existing `docs/MAINTAINERS.adoc`.

## Complexity Tracking

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature in core, not a plugin | Spec requires universal item actions, CLI commands, instance-identity use, crumb exclusion and no feature flag | A plugin could not guarantee presence on both controllers or hook core item loading consistently; but it keeps all code in one restricted package so it can be extracted later |
| Custom rollback instead of a transaction | Jenkins storage has no transactions, FR-012 requires all-or-nothing | Writing directly without snapshots cannot satisfy SC-004 |
| Side-file for promotion settings | Keeps D5/FR-007 true by construction and works for folders from a plugin | A `FolderProperty` would require a dependency on the Folders plugin and would be exported in `config.xml` |
