# Implementation Plan: Plugin Catalog and Self-Service Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add an opt-in, controller-wide plugin catalog to Jenkins core. The catalog will reuse the existing plugin inventory, update-site metadata, dependency resolution, download, installation, warning, proxy, and safe-restart facilities while adding persisted catalog policy, private site trust, request approvals, scheduled queue processing, and attributable history. A new Jenkins-scoped Plugins/Install permission will delegate catalog actions without granting Overall/Manage or Overall/Administer. The web interface will extend the Plugin Manager interaction patterns, and declarative settings will be exposed through a `GlobalConfiguration` with a stable JCasC symbol.

## Technical Context

**Language/Version**: Java in Jenkins 2.591-SNAPSHOT; compiler level is inherited from the Jenkins Maven parent. Frontend uses JavaScript (Node.js >=24, Yarn 4.18.1).

**Primary Dependencies**: Jenkins core APIs (`PluginManager`, `PluginWrapper`, `UpdateSite`, `UpdateCenter`, `GlobalConfiguration`, `Secret`, `ProxyConfiguration`, `CronTabList`, `Jenkins.safeRestart`); Stapler, Jelly, and the existing frontend toolchain (Webpack, Vitest, jsdom). No new external runtime dependency is planned.

**Storage**: Controller-wide configuration serialized under `JENKINS_HOME` through Jenkins `GlobalConfiguration`/`XmlFile` conventions; durable request, queue, and audit records persisted separately from declarative configuration and pruned only after 400 days. Access tokens use `hudson.util.Secret`.

**Testing**: JUnit 5 and Jenkins test harness in `core/src/test/java`; Vitest/jsdom in `src/test/js`; targeted manual browser checks for WCAG 2.1 AA keyboard and assistive-technology behavior. Existing repository checks include Maven module tests and Yarn test/lint scripts.

**Target Platform**: Jenkins controller (WAR), with data and outbound network operations owned by the controller.

**Project Type**: Multi-module Java server with a JavaScript/Jelly web interface.

**Performance Goals**: Source previews complete within 20 seconds and read no more than 5 MB. The specified design-partner target is a 40-action maintenance window, including downloads and safe restart, in under 15 minutes. Queue work must run asynchronously and must not block Stapler request threads or Jenkins timer threads.

**Constraints**: Catalog is off by default; existing administrator plugin-management behavior remains intact. All metadata, preview, and artifact requests use the configured proxy. Every mutating Stapler endpoint is POST-only and checks permissions on the server. Private metadata is trusted only against its registered certificate; default Jenkins sites keep existing trust behavior. Block unsafe URL targets and revalidate redirects for previews. Maintenance uses the controller time zone. History retention is at least 400 days.

**Scale/Scope**: One catalog per controller; each request covers one plugin. Catalog, request, private site, queue, maintenance, and audit records are controller-wide, not folder-scoped. Catalog pages are visible according to Overall/Read or Overall/SystemRead; actions have separate Steward and administrator permission gates.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the unfilled Spec Kit placeholder template. It defines no ratified principles, constraints, or gates to evaluate. No constitutional violations are identified; implementation will follow Jenkins core conventions and the explicit security, permission, and compatibility requirements in the feature specification.

**Post-design re-check**: The design remains within Jenkins core, uses existing persistence, update, and UI mechanisms, and adds no runtime project or dependency. No constitution gates are defined in the current placeholder file, so there are no gate failures.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── stapler-api.md
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugin/catalog/
├── PluginCatalog.java                 # Catalog service, permission group, operations
├── PluginCatalogConfiguration.java    # Persisted settings and JCasC-facing properties
├── PluginCatalogStore.java            # Durable requests, queue actions, and audit history
├── PluginCatalogRequest.java          # Request state and approval/edit history
├── PluginCatalogSite.java             # Private-site config and trusted metadata adapter
├── PluginCatalogScheduler.java        # Schedule evaluation and async maintenance worker
└── PluginCatalogAction.java           # Stapler page and JSON endpoints

core/src/main/resources/jenkins/plugin/catalog/
├── Messages.properties
└── PluginCatalogAction/               # Jelly views and help text

src/main/js/
├── plugin-catalog-ui.js
└── templates/plugin-catalog/          # Existing Handlebars conventions

src/main/scss/pages/_plugin-catalog.scss

core/src/test/java/jenkins/plugin/catalog/
└── ...                                # Model, permission, persistence, and endpoint tests

src/test/js/
└── plugin-catalog-ui.test.js
```

**Structure Decision**: Implement the feature in Jenkins core because it changes the built-in Plugin Manager, `UpdateSite`/`UpdateCenter` installation path, core permissions, and controller restart behavior. Put catalog services and models in a dedicated `jenkins.plugin.catalog` package, keep Jelly resources beside the Java Stapler action, and place browser assets in the existing root frontend source trees. Reuse `hudson.PluginManager` for navigation and existing installation primitives rather than introducing another service or runtime module.

## Complexity Tracking

No constitution violations require justification. No new project, storage service, or runtime library is planned.
