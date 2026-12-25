# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog-requests/spec.md`

## Summary

Add an opt-in (off by default) plugin catalog to Jenkins core: catalog entries with version policies, a new `Plugins/Install` permission (Plugin Steward), private signed update sites, a two-approver request flow with source-URL preview, a maintenance-window-driven install queue with security-warning gating, rollback, a dedicated audit log, and a read-only machine-readable queue. The approach is additive: a new package `jenkins.plugincatalog` in `core` holds the model, persistence and services. It reuses `UpdateCenter`/`UpdateSite` (signature validation via `getJsonSignatureValidator`, `UpdateSite.Plugin.deploy`), `UpdateSiteWarningsMonitor` data, `Jenkins.safeRestart`, `CronTab`, `Secret`, and `Jenkins.MANAGE/SYSTEM_READ/ADMINISTER`. Pages are Jelly views that reuse the Plugin Manager layout. When the catalog is off, no new UI or behaviour is reachable and `PluginManager` is untouched.

## Technical Context

**Language/Version**: Java 17+ (Jenkins core `core` module, version 2.591-SNAPSHOT; follow the `java.level` in `pom.xml`); Jelly/Stapler views; JavaScript/SCSS in `war/src/main` for any client behaviour.

**Primary Dependencies**: Existing core: Stapler, Jelly, XStream/`XmlFile`, `hudson.util.Secret`, `hudson.scheduler.CronTab`, `hudson.model.UpdateCenter`/`UpdateSite`, `jenkins.security.UpdateSiteWarningsConfiguration`, `jenkins.util.Timer`, `ProxyConfiguration`. No new third-party libraries.

**Storage**: XML files under `$JENKINS_HOME` via `XmlFile`/`GlobalConfiguration` (`PersistentDescriptor`): catalog config (on/off, entries, window, sites), `plugin-catalog/requests/<id>.xml`, queue and history files, and an append-only audit log file. Tokens are stored as `Secret`.

**Testing**: JUnit 5 unit tests in `core/src/test/java`; `JenkinsRule` tests in `test/src/test/java/jenkins/plugincatalog` (pattern: `hudson/model/UpdateCenterTest`, `UpdateSiteTest`); HtmlUnit for page and permission checks; Vitest only if new JS is added.

**Target Platform**: Jenkins controller (Linux/Windows servlet container, `war` module).

**Project Type**: Existing multi-module Maven web application (core + war + test).

**Performance Goals**: A window with 40 queued actions, including downloads and safe restart, completes in under 15 minutes (SC-006). Previews finish or time out within 20 s (SC-009).

**Constraints**: Preview fetch is capped at 20 s and 5 MB, follows redirects, uses the controller proxy, and refuses loopback, link-local and cloud-metadata destinations, including after redirects. Tokens are never shown or logged. Catalog off means the existing behaviour is identical (SC-010). WCAG 2.1 AA. New strings go in `Messages.properties`, with the English source only (translations come via the translation process). New public/restricted APIs use `@Restricted(NoExternalUse.class)` where possible.

**Scale/Scope**: Hundreds of entries, tens of sites, thousands of requests and queue entries (400-day retention).

**Unknowns resolved in research.md**: see [research.md](research.md); there are no remaining NEEDS CLARIFICATION items.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no enforceable principles. As a stand-in, the plan is checked against the repository's own documented conventions (`CONTRIBUTING.md`, existing code style):

| Gate | Status |
|------|--------|
| Additive, off by default, no regression to the Plugin Manager | PASS (FR-001; Story 2.4/2.5) |
| Uses existing languages, frameworks, structure and conventions | PASS (core module, Jelly, XmlFile, Messages.properties) |
| Tests accompany behaviour (unit + JenkinsRule) | PASS (see Project Structure) |
| Secrets handled via `Secret`, redacted in output | PASS (FR-012, SC-011) |
| Permissions via `Permission`/`PermissionGroup`, with CSRF `@POST` and `checkPermission` on every action | PASS |
| No new dependencies | PASS |

Post-design re-check: still PASS. No complexity violations. A new top-level module was considered and rejected (see research.md D1).

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-endpoints.md
│   └── queue-json.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugincatalog/
├── PluginCatalog.java              # root object (ExtensionPoint-free singleton, URL /plugin-catalog), on/off, entries, window
├── CatalogPermissions.java         # PluginCatalog permission group, INSTALL
├── CatalogEntry.java, VersionPolicy.java
├── PrivateUpdateSite.java          # extends UpdateSite; own certificate and token
├── PrivateSiteRegistry.java        # ordering, ownership, conversion of pre-existing sites
├── CatalogRequest.java, RequestStore.java, RequestPreview.java
├── SafeFetcher.java                # SSRF-guarded fetch (20 s / 5 MB / redirects / proxy)
├── QueueEntry.java, InstallQueue.java, MaintenanceWindow.java, WindowRunner.java
├── VersionResolver.java            # policy + warnings + dependency resolution
├── AuditLog.java, UrlRedactor.java
└── CatalogConfigurationData.java   # export for the configuration-as-code plugin (FR-038)
core/src/main/resources/jenkins/plugincatalog/   # Jelly views, Messages.properties, help
war/src/main/js, war/src/main/scss               # only if client behaviour is needed
core/src/main/java/jenkins/model/Jenkins.java    # small hook: expose the catalog object, Security-page toggle
core/src/main/resources/jenkins/model/GlobalSecurityConfiguration/  # on/off toggle
core/src/test/java/jenkins/plugincatalog/        # unit tests (resolver, redactor, fetcher guard, cron, approvals)
test/src/test/java/jenkins/plugincatalog/        # JenkinsRule end-to-end and permission tests
```

**Structure Decision**: One new package in `core` with Jelly views beside it, and tests in `core` (pure logic) and `test` (JenkinsRule). Existing classes are changed minimally: `Jenkins` (root URL, hook), `UpdateCenter` (site ordering seam), and the Security configuration page.

## Complexity Tracking

No constitution violations to justify.
