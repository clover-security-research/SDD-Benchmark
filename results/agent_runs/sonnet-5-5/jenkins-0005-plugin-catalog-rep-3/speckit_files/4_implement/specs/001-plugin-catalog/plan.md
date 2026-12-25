# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add an off-by-default, controller-wide plugin catalog to Jenkins core: a new `Plugins/Install` permission, a catalog of allowed plugins with version policies, Steward-managed private update sites, a request flow needing two distinct approvals, a persisted action queue executed at cron-scheduled maintenance windows (or via **Apply now**), rollback, a dedicated audit log, and a read-only queue JSON API.

The technical approach reuses the existing update-center machinery (`UpdateCenter`, `UpdateSite`, `UpdateSite.Plugin#deploy`, `InstallationJob`, `PluginDowngradeJob`, `Jenkins#safeRestart`, `WarningVersionRange` security warnings, `ProxyConfiguration`) rather than reimplementing it. All new code lives in a new core package `jenkins.plugins.catalog`. Entry points are a `ManagementLink` in the Security category, a `RootAction` at `/plugin-catalog`, and a few small, behavior-neutral hooks in `UpdateSite` and `UpdateCenter`. See [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Java 17 (repo baseline; confirm against `pom.xml`/parent POM at implementation), Jelly views and `.properties` i18n, minimal vanilla JS/CSS under the existing Plugin Manager look

**Primary Dependencies**: Jenkins core APIs only (`UpdateCenter`, `UpdateSite`, `PersistedList`, `XmlFile`/XStream2, `hudson.util.Secret`, `hudson.scheduler.CronTab`, `ProxyConfiguration`, `AsyncPeriodicWork`, Stapler/`@RequirePOST`, `Permission`/`PermissionGroup`, `ManagementLink`, `@Symbol`). No new third-party libraries.

**Storage**: XML files under `$JENKINS_HOME/plugin-catalog/` (`catalog.xml` entries+window+on/off, `sites.xml`, `requests/<id>.xml`, `queue/<id>.xml`, `windows.xml`), written atomically via `XmlFile`. Tokens held as `Secret`. Audit log in `$JENKINS_HOME/logs/plugin-catalog-audit.log`.

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/plugins/catalog/`; `JenkinsRule` integration tests in `test/src/test/java/jenkins/plugins/catalog/` (a local `HttpServer`/`JenkinsRule` update-site fixture and `MockAuthorizationStrategy` for permissions, following `UpdateSiteTest`/`UpdateCenterCustomTest`). Run with `mvn -pl core test` and `mvn -pl test test -Dtest=...`.

**Target Platform**: Jenkins controller (Linux/Windows servlet container), shared multi-user controllers

**Project Type**: Web application inside the existing multi-module Maven project (Stapler/Jelly server-rendered UI)

**Performance Goals**: A window with 40 queued actions, including downloads and safe restart, completes in under 15 minutes (SC-007); source-URL previews return or report timeout within 20 s (SC-008)

**Constraints**: Off by default and zero behavior change when off (FR-045); 20 s fetch timeout, 5 MB read cap, 2 KB excerpt; SSRF refusal incl. redirects; tokens never leaked; single window run at a time; no restart if nothing changed; WCAG 2.1 AA incl. keyboard reordering; CSRF protection on every state change

**Scale/Scope**: Hundreds of plugins/entries, tens of sites, thousands of requests, queue retention 400 days; ~8 pages and one JSON endpoint

All former unknowns are resolved in [research.md](research.md); none remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no ratified principles or gates. Per the workflow, no gate can be violated. The plan instead follows the repository's own conventions as the de facto rules (decision recorded here because nobody was available to ratify a constitution):

| Convention | Status |
|---|---|
| Existing structure/languages (core Java + Jelly + properties, tests in `core/` and `test/`) | Pass |
| Permission-checked, `@RequirePOST` state changes; `@Restricted` on internal API | Pass (see contracts) |
| No new third-party dependencies | Pass |
| Backward compatibility: public API additions only; default off | Pass |
| Tests accompany behavior (unit + JenkinsRule) | Pass |

**Post-design re-check**: Pass. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-endpoints.md
│   ├── queue-api.md
│   ├── configuration-as-code.md
│   └── audit-log.md
├── checklists/
├── spec.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                 # RootAction "/plugin-catalog", singleton state, on/off, first-enable seeding
├── PluginCatalogLink.java             # ManagementLink (Security category)
├── PluginCatalogPermissions.java      # PermissionGroup "Plugins", Permission INSTALL (implied by ADMINISTER)
├── CatalogEntry.java / VersionPolicy.java
├── CatalogRequest.java / RequestHistoryEvent.java / RequestStore.java
├── PrivateUpdateSite.java             # extends UpdateSite: own cert validator, token-aware download
├── SiteRegistry.java                  # ordering, ownership, conversion of custom sites
├── SourceUrlPreview.java / SafeFetcher.java   # SSRF-safe bounded fetch, archive/metadata parsing
├── QueueEntry.java / ActionQueue.java # persisted queue, retention purge
├── MaintenanceWindow.java             # CronTab schedule, WindowRun record, single-run lock
├── WindowRunner.java                  # resolve policy, security gate, deploy, safe restart
├── PolicyResolver.java                # Pinned / Latest patch / Latest, rollback suppression
├── AuditLog.java                      # dedicated logger + file handler, log-injection sanitizing
├── QueueApi.java                      # /plugin-catalog/queue/api/json (@ExportedBean)
├── CatalogPeriodicWork.java           # AsyncPeriodicWork: cron check + retention purge
└── package-info.java
core/src/main/resources/jenkins/plugins/catalog/
├── PluginCatalog/ (index, entries, requests, request, queue, sites, audit jellies, Messages)
├── PluginCatalogLink/ ; Messages.properties ; plugin-catalog.js / .css
core/src/main/java/hudson/model/UpdateSite.java     # small hooks: pluggable download-URL decoration, signature validator override point
core/src/main/java/hudson/model/UpdateCenter.java   # hook so private sites sort ahead of default; token-aware DownloadJob URL
core/src/test/java/jenkins/plugins/catalog/          # unit tests
test/src/test/java/jenkins/plugins/catalog/          # JenkinsRule integration tests
```

**Structure Decision**: Single feature package in `core` (the feature extends core permissions, update center and restart behavior, so it cannot be a separate plugin), with server-rendered Jelly UI matching the Plugin Manager, and the two-tier test layout the repository already uses (`core/src/test` unit, `test/src/test` `JenkinsRule`).

## Complexity Tracking

No constitution violations to justify.
