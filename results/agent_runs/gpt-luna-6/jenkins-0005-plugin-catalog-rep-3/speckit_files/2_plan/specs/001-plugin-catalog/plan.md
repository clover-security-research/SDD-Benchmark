# Implementation Plan: Plugin Catalog & Self-Service Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add a built-in Jenkins core catalog that allows read-only users to request plugins, eligible stewards to review and queue approved changes, and administrators to control catalog policy and maintenance windows. Keep the existing Plugin Manager as the administrator escape hatch. Store catalog state with Jenkins XML persistence, expose accessible Jelly pages and POST-only Stapler actions, integrate with the existing ordered `UpdateCenter` site list and installation jobs, validate private-site signatures and candidate security warnings, and use Jenkins safe restart after a batch.

## Technical Context

**Language/Version**: Java, using the Java baseline inherited by this Jenkins Maven build; JavaScript ES modules for interactive UI where needed (Node.js 24+ per `package.json`).

**Primary Dependencies**: Jenkins core extension and permission APIs; Stapler, Jelly, `GlobalConfiguration`, `XmlFile`/XStream persistence; existing `UpdateCenter`, `UpdateSite`, proxy configuration, plugin warning and installation APIs. No new runtime dependency is planned.

**Storage**: Jenkins home XML configuration and dedicated persisted catalog/request/action/event data. Persist private source credentials as Jenkins `Secret`. Preserve historical event records for at least 400 days and prune expired completed history.

**Testing**: Maven/JUnit 5 with Jenkins test harness for core behavior and Stapler endpoints; Vitest for any new shared JavaScript behavior. Run repository formatting, lint, and accessibility checks using existing build conventions.

**Target Platform**: Jenkins controller running the repository's supported Java baseline; browser UI served by Jenkins core.

**Project Type**: Existing multi-module Java server with a shared JavaScript/SCSS/Jelly web UI.

**Performance Goals**: Source previews for responses up to 5 MB finish or fail within 20 seconds; 40 queued actions, including downloads and safe restart, finish within 15 minutes on design-partner controllers.

**Constraints**: Honor configured proxy; cap preview bytes and duration; keep existing update-site order and signature behavior; reject active security warnings for selected plugin and dependency versions; enforce authorization on every write endpoint; preserve audit actor/time; pages meet WCAG 2.1 AA.

**Scale/Scope**: Controller-wide catalog and sites; single-plugin requests; approvals by two distinct eligible identities; bounded action batches; 400-day minimum history retention. No notification service or bundle request support.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders (no ratified principles, constraints, or workflow gates). There are no enforceable constitution gates to fail. The implementation follows Jenkins' existing extension, persistence, permission, testing, and UI conventions; post-design review finds no constitution violation. This plan does not amend the constitution.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── stapler-ui.md
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                 # Catalog facade and read-only root action
├── PluginCatalogConfiguration.java    # Enabled state and admin policy/schedule
├── CatalogEntry.java
├── PluginRequest.java
├── CatalogAction.java
├── CatalogEvent.java
├── CatalogStore.java                   # XML persistence, locking, retention
├── CatalogScheduler.java               # Window trigger and bounded action batches
├── CatalogSourcePreview.java           # Bounded proxy-aware preview
├── CatalogUpdateSite.java              # Private-site signature and auth details
├── CatalogPermission.java
└── ...                                 # Resolution, validation, history/export helpers

core/src/main/java/jenkins/management/PluginCatalogLink.java
core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/
├── index.jelly
├── requests.jelly
├── queue.jelly
├── history.jelly
├── sites.jelly
└── ...                                 # Form/row fragments, all escaped by default

core/src/test/java/jenkins/plugins/catalog/
└── ...                                 # Unit and JenkinsRule integration coverage
core/src/test/java/jenkins/management/PluginCatalogLinkTest.java

src/main/js/                            # Add only behavior not handled by Jelly forms
src/main/scss/pages/_plugin-catalog.scss
src/test/js/                            # Vitest coverage for added JavaScript
```

**Structure Decision**: Implement in `core`, not a new plugin or module, because catalog state and actions need first-party access to Jenkins permissions, `UpdateCenter`, plugin installation, warning checks, controller scheduling, and safe restart. Keep the page entry point in `jenkins.management` following `PluginsLink`; keep feature domain types and helpers together under `jenkins.plugins.catalog`. Use Jelly for server-rendered pages and existing shared asset pipelines for any interactive enhancements.

## Design Decisions

1. **Reuse ordered update-site infrastructure.** Treat `UpdateCenter.getSites()` as the canonical ordered source list. Add private `CatalogUpdateSite` entries ahead of the Jenkins-project site without rebuilding or reordering pre-existing sites. Resolve plugins and dependencies in that same order. Keep standard Jenkins-project signature behavior unchanged.
2. **Separate catalog state from UpdateCenter site storage.** Persist catalog enablement, entries, requests, actions, maintenance policy, and audit events in a dedicated catalog store/configuration. Persist private-site credentials as `Secret`; keep source display data separate from request secrets. Reuse the existing UpdateCenter site list for source ordering/resolution, and ensure removing a source does not touch installed plugin files.
3. **Use native installation and restart paths.** Resolve version/dependency plans before queuing. Use `UpdateCenter.InstallationJob`/`DownloadJob` and checksum verification for compatible sources; add a narrow catalog download job only for direct plugin-file URLs. Compute and persist SHA-256 for every completed artifact. Apply a batch once, then call Jenkins safe-restart behavior once after actions finish.
4. **Create explicit catalog authorization.** Add a steward/reviewer permission that can be granted separately from `ADMINISTER`; require administrator permission for enablement, entry/policy management, schedules, and general Apply now. Require steward permission plus ownership for editing/deleting one's own private site. Read views require Jenkins read or system-read access. Use explicit per-endpoint checks in addition to hiding controls.
5. **Bound outbound previews and validate all candidates.** Use Jenkins proxy-aware HTTP support, a 20-second total deadline, a 5 MB read cap, and at most 2 KB diagnostic content. Permit HTTP(S) sources only; reject unsafe URL syntax, credentials embedded in URLs, and unsafe redirect destinations; revalidate each redirect. Evaluate active warning ranges for both selected plugin versions and dependencies immediately before queueing and again before download.
6. **Keep history attributable and bounded.** Store append-only event records with stable user ID, display name snapshot, timestamp, object ID, and action details. Pending/active records are retained; completed action and closed request/event details remain available for at least 400 days, then are eligible for pruning. Export request approval history as escaped CSV.
7. **Model recurring maintenance windows explicitly.** Admins configure a weekly day/time window interpreted in the controller's configured time zone; no second time-zone setting is introduced. The scheduler is an asynchronous Jenkins extension/job, never work inside an HTTP request. When the catalog is disabled, catalog actions remain visible but do not execute; they resume only after re-enable or administrator cancellation.
8. **Record behavioral edge decisions.** Request edits append a versioned edit event while preserving approvals, per the spec. The requester's approval counts only when that user independently has reviewer permission. Two approvals must have distinct stable user IDs. Dependencies may be installed as part of an approved action without catalog entries, but still undergo warning and source validation.

## Complexity Tracking

No constitution gates are defined by the current placeholder constitution, and this design introduces no separate project/module. The dedicated catalog store and narrow direct-file job are required for the feature's request, queue, and history semantics while preserving existing UpdateCenter contracts.
