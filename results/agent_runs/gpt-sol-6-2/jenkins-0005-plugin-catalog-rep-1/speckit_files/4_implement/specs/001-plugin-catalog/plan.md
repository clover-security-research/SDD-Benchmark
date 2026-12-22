# Implementation Plan — Plugin Catalog and Self-Service Plugin Requests

**Feature branch** `001-plugin-catalog` (Spec Kit identifier, detached Git checkout at `013d202165`)  
**Date** 2026-12-09  
**Specification** [spec.md](spec.md)

## Summary

Add an opt-in controller-wide catalog with delegated plugin review and maintenance. Bind two attributable approvals to a concrete artifact, then resolve dependencies and execute approved work in maintenance windows through Jenkins' installation and safe restart facilities. Expose catalog, request, site and queue views with permission-checked audit and machine-readable evidence.

## Technical Context

| Area | Repository fit |
|---|---|
| Language and platform | Java on Jenkins controllers. Build with JDK 21 or 25 and Maven 3.9.6+ per `CONTRIBUTING.md`. |
| Web and dependencies | Stapler, Jelly, localized resources and existing Jenkins UI components. Use existing UpdateCenter, UpdateSite, PluginManager, ProxyConfiguration, Secret and cron APIs. |
| Storage | Jenkins-home XML through `XmlFile` and Jenkins secret encryption. Dedicated on-disk audit log. |
| Testing | Core Maven tests and Jenkins test harness under `test/`. Use controlled update sites, clock and restart fixtures, plus browser and rollout validation. |
| Scope and performance | One catalog per controller. Vendor preview at most 20 seconds and 5 MB. Design-partner window of 40 eligible actions in under 15 minutes including safe restart when builds finish in time. Terminal queue evidence retained for 400 days. |

## Constitution Check

**Before research** The constitution file is an unfilled template. No ratified gates apply. Use the specification and existing Jenkins repository conventions as the design constraints.

**After design** The design uses the existing Maven reactor, controller storage, authorization, UI, installation and restart architecture. The design artifacts cover the feature's externally visible interfaces and release validation. No constitution exceptions are required.

## Project Structure

```text
specs/001-plugin-catalog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── plugin-catalog.md

core/src/main/java/jenkins/plugincatalog/       proposed catalog extensions and services
core/src/main/java/hudson/model/               existing UpdateSite and UpdateCenter integration
core/src/main/java/hudson/                     existing PluginManager and ProxyConfiguration
core/src/main/resources/jenkins/plugincatalog/ proposed Jelly views and Messages resources
core/src/test/java/jenkins/plugincatalog/      proposed domain and resolution tests
test/src/test/java/jenkins/plugincatalog/      proposed Jenkins harness tests
test/src/test/resources/jenkins/plugincatalog/ proposed site and artifact fixtures
```

Keep the feature in core, with narrowly scoped changes to existing update-center integration. Reuse Plugin Manager tables, forms, layouts and feedback. Use the existing frontend build under `src/main` if page interactions need JavaScript.

## Design and delivery sequence

1. **Configuration and domain (FR-01–03, FR-12).** Add the Security configuration section and root action. Under the catalog writer lock, seed current PluginWrapper versions into pinned entries and store the migration marker with activation in one commit. Persist enablement separately from execution state. Disabling stops new execution and pauses undispatched work. A committed installation can finish its activation sequence.
2. **Site and artifact resolution (FR-04–06, FR-10).** Add private site management, legacy custom-site conversion, ordered metadata refresh, scoped fetch and signature validation. Parse bounded vendor previews and require explicit plugin selection for multi-plugin metadata. Build source-bound candidates and dependency graphs. Recheck compatibility, current warnings, source trust and verified checksums before installation.
3. **Requests and reviews (FR-06–08).** Record attributed edits, refresh vendor previews, and derive a review revision from plugin, version, source and artifact evidence. Atomically commit the second distinct approval, entry creation where needed, and one queue intent. Surface unresolved policy conflicts in review and queue. Reject with a required comment. Leave approvals in history when superseded.
4. **Queue and activation (FR-09–12).** Use one execution coordinator, including across overlapping cron ticks, administrator Apply now and immediate rollback. Take a stable window snapshot, recheck entry/site eligibility before dispatch, refresh sites, discover automatic upgrades and order required dependencies before dependents. Stage verification before replacement. Record no-ops, skips, blocks, failures and pending restart separately. Persist intent and installation evidence for recovery. Verify already staged or installed artifacts before retrying after a crash. Request one safe restart for applied work requiring activation and verify loaded plugins before recording successful activation.
5. **Evidence and release (FR-12–14).** Implement queue JSON, read-only views and approval export from explicit projections. Record audit and download events and prune terminal queue records after the retention period. Include delegation, Steward, Artifactory and Nexus guides in the release documentation. Coordinate companion-plugin Configuration as Code validation of entries, cron and private sites in the same release train. Carry the spec's weekly, design-partner and LTS rollout targets into release coordination.

Design decisions and alternatives are in [research.md](research.md). See the [data model](data-model.md), [interface contract](contracts/plugin-catalog.md) and [validation guide](quickstart.md).
