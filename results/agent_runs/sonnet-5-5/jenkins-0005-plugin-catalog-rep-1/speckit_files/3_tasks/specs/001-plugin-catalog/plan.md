# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add an opt-in, per-controller plugin catalog to Jenkins core. It has a new `Plugins/Install` permission, private update sites, a two-approval request flow, a persisted action queue run by a cron-scheduled maintenance window, rollback, and an audit log. The design extends the existing `UpdateCenter`/`UpdateSite`/`PluginManager` machinery and does not replace it. With the catalog off, nothing changes (SC-009). New code lives in a new package `jenkins.plugins.catalog` in `core/`. Pages are Jelly views under Manage Jenkins, state is stored as XML under `$JENKINS_HOME`, and tests use JUnit 5 and `JenkinsRule`. See [research.md](research.md) for decisions, [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Java 17+ (as the repo's Maven build requires), Jelly/Stapler views, vanilla JS and SCSS for drag-to-reorder and the preview.

**Primary Dependencies**: Existing core classes: `UpdateCenter`, `UpdateSite`, `UpdateSite.Plugin`, `PluginManager`, `hudson.scheduler.CronTab`, `AsyncPeriodicWork`, `Jenkins.doSafeRestart`, `XmlFile`, `Secret`, `ProxyConfiguration`, `PermissionGroup`/`Permission`, `hudson.util.VersionNumber`, `hudson.util.FormValidation`, `org.kohsuke.stapler`. No new third-party libraries.

**Storage**: XML files under `$JENKINS_HOME` via `XmlFile` and `PersistedList`, following the `UpdateCenter` pattern (`jenkins.plugins.catalog.*.xml`). Audit records go to a dedicated append-only file plus a dedicated `java.util.logging` logger. History is pruned after 400 days. Tokens are stored as `Secret`.

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/plugins/catalog/`. `JenkinsRule` integration tests in `test/src/test/java/jenkins/plugins/catalog/` use an embedded HTTP server for fake update sites, plus signature fixtures. Frontend tests (vitest) are not required, since the JS is small.

**Target Platform**: Jenkins controller (Linux/Windows servlet container).

**Project Type**: Existing multi-module Maven project (core, war, test, cli). The feature is a core-module addition with Jelly UI.

**Performance Goals**: A window with 40 queued actions, including downloads and safe restart, completes in under 15 minutes (SC-004). Downloads are sequential, and the metadata refresh runs once per window.

**Constraints**: Preview fetch is at most 20 s and 5 MB, and follows redirects. The feature must be off by default with zero behaviour change. Tokens must never leak. User-triggered fetches must be SSRF-restricted. WCAG 2.1 AA.

**Scale/Scope**: Hundreds of plugins per catalog, tens of sites, thousands of retained history records (400 days).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template. It defines no ratified principles, so there are no formal gates to violate. In its place the plan applies the repository's own conventions (`CONTRIBUTING.md`) and the spec's non-negotiables as gates:

| Gate | Status |
|------|--------|
| Off by default; existing Plugin Manager behaviour unchanged (FR-001, SC-009) | Pass: the catalog is consulted only when enabled |
| Reuse existing signing/checksum and proxy mechanisms (FR-007, FR-034) | Pass |
| Secrets never in logs, API or errors (FR-011) | Pass: `Secret` plus a central redaction helper, with tests |
| Security-sensitive endpoints require permission checks and POST/CSRF (`@RequirePOST`) | Pass |
| Tests accompany behaviour changes (JUnit 5 / `JenkinsRule`) | Pass |
| Localisation via `Messages.properties`/Jelly `.properties` | Pass |

Post-design re-check: still passes. No complexity violations, so no Complexity Tracking entries.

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
│   └── configuration-as-code.md
├── checklists/requirements.md
└── tasks.md              # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java            # root action (/plugin-catalog), on/off, entries, window config; ManagementLink
├── CatalogEntry.java             # entry + VersionPolicy enum (PINNED, LATEST_PATCH, LATEST)
├── VersionPolicyResolver.java    # major.minor / fallback logic
├── request/PluginRequest.java, Approval.java, RequestHistoryEvent.java, RequestStore.java
├── request/SourceUrlPreview.java # bounded fetch + archive/metadata parsing
├── site/PrivateUpdateSite.java   # extends UpdateSite; own-certificate validator, token handling
├── site/SiteOrder.java, SiteShadowApproval.java
├── net/SafeOutboundFetcher.java  # SSRF guard, redirect re-check, host-bound token
├── queue/QueueEntry.java, QueueStore.java, QueueApi.java
├── window/MaintenanceWindow.java # cron + AsyncPeriodicWork trigger, Apply now, non-overlap lock
├── window/WindowRunner.java      # refresh, resolve, install, safe restart
├── audit/AuditLog.java, AuditRecord.java
├── PluginsPermissions.java       # Plugins group + INSTALL permission
└── Messages.properties

core/src/main/resources/jenkins/plugins/catalog/
├── PluginCatalog/ (index, entries, requests, request, sites, queue, history, window .jelly + properties)
└── …/*.js, *.scss                # drag reorder, preview rendering

core/src/test/java/jenkins/plugins/catalog/      # unit tests
test/src/test/java/jenkins/plugins/catalog/      # JenkinsRule tests
docs/                                            # delegation guide, Steward quick-start (per spec Assumptions)
```

**Structure Decision**: One new package in `core` (it needs package-private access to `UpdateCenter` and `PluginManager` internals and its own permission group), with a thin hook in `UpdateCenter` for site ordering. Integration tests go in the `test` module, which is where `JenkinsRule` tests live in this repo.

## Complexity Tracking

No constitution violations. Nothing to justify.
