# Implementation Plan: Plugin Catalog and Self-Service Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add an opt-in, controller-wide plugin catalog to Jenkins core. Implement the catalog, request and approval workflow, private update-site configuration, durable action queue, scheduled maintenance, and audit history in `core`, using Jenkins persistence, permissions, Stapler/Jelly UI, and the existing Update Center download and installation mechanisms wherever they fit. Keep existing administrator Plugin Manager behavior intact. Detailed design choices are recorded in [research.md](research.md), [data-model.md](data-model.md), and [contracts/](contracts/).

## Technical Context

**Language/Version**: Java using the version configured by this checkout's Jenkins parent POM; do not raise the supported JDK baseline. The UI uses the repository's existing JavaScript/Handlebars, Jelly, and SCSS.

**Primary Dependencies**: Jenkins core APIs: `GlobalConfiguration`, `ExtensionList`, `Permission` / `Jenkins.PERMISSIONS`, Stapler, Jelly, `UpdateCenter`, `UpdateSite`, `PluginWrapper`, Jenkins cron scheduling, `Secret`, and `XmlFile`. No new runtime dependency is planned.

**Storage**: Controller-local `$JENKINS_HOME` XML persistence. Keep settings/site registration in a core configuration object; persist catalog entries, requests, actions, and audit events in a dedicated catalog store. Encrypt access tokens with Jenkins `Secret`; do not expose credentials in exported or rendered views.

**Testing**: Core JUnit tests under `core/src/test/java`, with JenkinsRule coverage for persistence, permissions, requests, site resolution and queue processing; browser/accessibility coverage using the repository's existing acceptance-test and JavaScript test conventions. Validation commands and scenarios are in [quickstart.md](quickstart.md). Tests are planned here, not run during planning.

**Target Platform**: Jenkins controller (Java server), installed as Jenkins core; no agent-side component.

**Project Type**: Multi-module Maven server application, with the feature implemented in the `core` module and its web resources.

**Performance Goals**: Source preview returns within 20 seconds while reading at most 5 MB; 40 queued maintenance actions complete downloads and safe restart within 15 minutes on target shared controllers. Keep catalog reads bounded and avoid holding the persistence lock during network I/O or installation.

**Constraints**: Catalog off by default; controller-wide authorization; `Plugins/Install` must not imply `Overall/Manage`; validate and verify update-site metadata using the registered trust certificate; never install versions with active warnings; run changes only in configured windows unless an administrator explicitly applies them; wait for running jobs before restart; preserve action history for 400 days. Existing Plugin Manager actions and public update-site signature verification must continue to work.

**Scale/Scope**: One catalog and queue per controller; v1 requests cover one plugin each. Site and plugin candidate resolution must follow the configured site order. Retain completed actions for at least 400 days and bound preview response storage to the limits in the spec.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the uncustomized Spec Kit placeholder headings and example text; it defines no project principles, required gates, or governance rules. No constitution-specific gate can therefore be applied. The plan follows repository conventions identified in code: put server behavior in `core`, use Jenkins permission and persistence APIs, reuse Update Center installation/security flows, and keep browser resources in their existing source directories. **Pre-research gate: PASS (no ratified gates to fail).**

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── plugin-catalog.md
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugincatalog/
├── PluginCatalogConfiguration.java   # feature flag, policies, schedule, registered sites
├── PluginCatalogStore.java           # durable catalog, requests, queue, audit records
├── PluginCatalogPermission.java      # separate Plugins/Install permission
├── PluginCatalogService.java         # authorization-aware use cases and transitions
├── PluginCatalogScheduler.java       # maintenance-window dispatch and retention cleanup
├── PluginSourceResolver.java         # ordered sites, previews, candidates, warning checks
└── PluginActionRunner.java            # update-center integration, install/rollback, restart

core/src/main/resources/jenkins/plugincatalog/
├── PluginCatalog/                    # Jelly views and message bundles
└── PluginCatalogConfiguration/       # administrator configuration view

core/src/test/java/jenkins/plugincatalog/
└── ...                               # unit and JenkinsRule tests

src/main/js/                          # catalog page behavior following current JS conventions
src/main/scss/pages/                  # catalog page styles
```

The package and class names above are proposed locations; implementation should follow nearby Jenkins naming and view-resource conventions. Keep the UI integrated with Jenkins core's existing resource build and accessibility patterns.

**Structure Decision**: Implement as a cohesive core feature, not a separate plugin or service. Existing controller state, plugin metadata, permissions, Update Center jobs, safe restart, global configuration, and the Plugin Manager UI all live in this repository's `core` module. Keep UI behavior in existing shared `src/main/js` and `src/main/scss` roots where required by the current frontend build, with Jelly resources in `core/src/main/resources`.

## Constitution Check (post-design)

There are still no ratified constitution gates. The design keeps the new permission separate from administrator management, uses Jenkins home for durable controller state, delegates trusted metadata and plugin deployment to existing core mechanisms, and leaves administrator Plugin Manager behavior in place. **Post-design gate: PASS (no ratified gates to fail).**

## Complexity Tracking

No constitution violations identified; no complexity exception is required. The persistent workflow and dedicated catalog permission are required by the specified audit, scheduling, approval, and delegation behavior.
