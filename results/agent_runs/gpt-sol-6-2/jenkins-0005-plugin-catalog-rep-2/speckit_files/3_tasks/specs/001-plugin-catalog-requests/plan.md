# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Feature** · `001-plugin-catalog-requests` (checkout detached at `013d202165`)  
**Date** · 2026-12-09  
**Specification** · [spec.md](spec.md)

## Summary

Add an opt-in controller-wide catalog with delegated plugin installation, two-person request approval, signed private update sites and maintenance-window execution. Add catalog-specific policy and audit around existing Jenkins plugin installation, verification and safe restart. Keep the administrator Plugin Manager available independently.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and build | Java, Jenkins Maven reactor and existing JDK 21/25 CI matrix. Jelly, localized properties and existing frontend assets. |
| Dependencies | Stapler, Jenkins ACL and permission groups, Update Center, ProxyConfiguration, Secret, XmlFile, VersionNumber, cron and lifecycle. Companion JCasC integration at release. |
| Storage | Versioned atomic XML under `JENKINS_HOME` and existing Update Center caches and plugin staging/backup files. |
| Testing | Core unit tests and Maven `test` module Jenkins Test Harness, browser and restartable controller tests. |
| Target and project type | Jenkins core controller web application, including existing supported lifecycle implementations. |
| Performance | 20-second aggregate preview deadline and 5 MB aggregate remote-read cap. Measure 40 eligible actions through safe restart against 15 minutes on partner controllers with representative network and drain. |
| Constraints and scale | One catalog across the controller, one plugin per request and one active batch. Keep completed queue rows for 400 days. Off by default. |

## Constitution Check

**Before research.** The constitution contains only template placeholders, so there are no ratified gates to evaluate. Repository conventions and the approved specification supply the design constraints.

**After design.** The design stays inside existing modules, requires no new runtime framework, preserves legacy Plugin Manager entry points, and specifies access checks, verified artifacts, compatibility and recovery validation. No constitution exception is required.

## Project Structure

```text
specs/001-plugin-catalog-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/plugin-catalog.md

core/src/main/java/
├── jenkins/plugincatalog/     # Proposed catalog configuration, controller and services
└── hudson/model/             # UpdateSite and UpdateCenter integration
core/src/main/resources/
├── jenkins/plugincatalog/     # Proposed Jelly views and localized messages
└── hudson/PluginManager/      # Existing Plugin Manager conventions
core/src/test/java/jenkins/plugincatalog/
test/src/test/java/jenkins/plugincatalog/
test/src/test/resources/jenkins/plugincatalog/
docs/
```

**Structure decision.** Keep catalog state and orchestration together in core. Share narrowly scoped Update Center hooks for artifact verification and installation. Use the functional test module for controller restart, permissions, and end-to-end scenarios.

## Implementation Design

1. **Configuration and access (FR-001–005).** Add the Security configuration and root action. Import installed versions in the same commit as first enablement and retain the import marker on disable. Require Overall/Administer for catalog configuration and Plugins/Install for delegated actions, with admin implication and no implication from Overall/Manage. Enforce server-side permissions on each route and use dedicated output projections.
2. **Sources and previews (FR-006–010).** Persist owner and order, validate certificates and manage private sites through catalog-aware Update Center integration. Apply destination controls and transport limits before parsing plain or wrapped update metadata or HPI/JPI manifests. Record a candidate preview with credential-free projection. Keep all existing sites usable by the legacy administrator flow.
3. **Requests and admission (FR-011–013).** Store revisioned candidate and decision history. Treat justification edits independently. Commit approval, catalog admission and exactly one request-linked install submission in one transaction. Retain the reviewed candidate and source through installation, then evaluate later automatic fixes under entry policy.
4. **Execution and rollback (FR-014–017).** Refresh site inventory per batch. Snapshot eligible actions, resolve required dependency graph with cycle and compatibility checks, and preflight each affected graph. Check active warnings and integrity for every artifact, including backups. Execute dependency-first with shared eligible dependency work deduplicated. Block dependents of failures, continue independent actions, and restart safely only when plugin changes require it. Use the same serialized runner for Roll back now, with a durable hold on successful restore. Revalidate entry generation and feature enablement before each new mutation.
5. **Observability and release (FR-018–021).** Publish the redacted queue feed, audit trail and CSV export. Emit per-download INFO evidence, track batch and restart outcomes, and expose lifecycle timings for local rollout reporting. Validate WCAG 2.1 AA with keyboard, focus, screen-reader and contrast checks. Deliver delegation, Steward, Artifactory and Nexus guides and coordinate JCasC binding and round-trip confidentiality tests. Preserve March 2027 weekly, April partner rollout and June LTS targets as release dependencies.

See [research decisions](research.md), [state and invariants](data-model.md), [interface contracts](contracts/plugin-catalog.md) and [validation guide](quickstart.md).

## Complexity Tracking

No constitution exception.
