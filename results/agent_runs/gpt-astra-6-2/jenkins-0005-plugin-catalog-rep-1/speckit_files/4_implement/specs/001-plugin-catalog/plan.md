# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Feature** `001-plugin-catalog` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Build a controller-wide catalog in Jenkins core. A reader can propose one plugin. Two distinct authorized accounts can approve it. The second sign-off commits the catalog decision and a linked queue action together. A maintenance worker resolves the exact artifacts, checks dependencies and warnings, applies eligible changes and requests a safe restart. The feature defaults off.

## Technical Context

| Area | Implementation choice |
| --- | --- |
| Platform and tooling | Jenkins controller, Java 21 baseline, Maven reactor, core JAR packaged in the WAR. Use the existing Stapler/Jelly form controls, localized messages and Jenkins test harness. |
| Dependencies | Jenkins ACL and Secret, UpdateCenter and UpdateSite, ProxyConfiguration, VersionNumber, CronTabList, AsyncPeriodicWork, Jenkins.safeRestart. Extend internal integration points where the legacy path assumes administrator authority or a single current version. |
| Storage | Controller-local XML state via XmlFile and XStream, existing plugin archives and backups, sanitized JUL events and controller audit file. One controller owns each home. |
| Performance | Bound the entire preview to 20 seconds and 5 MB of input. Validate 40 queued actions in under 15 minutes through completed restart, including build drain. Measure business lead time during rollout. |
| Scope | One approved origin per source request, one plugin per request, multiple sites and concurrent reviewers. Two roles can review, while Overall/Administer alone controls global policy and schedule. |
| Testing | Unit-test resolution, clocks and validation in core. Exercise ACLs, real HTTP fixtures, persistence, installation and build drain in the test module. Verify WCAG 2.1 AA and partner outcomes in the validation guide. |

## Constitution Check

**Before research — pass.** The checkout's constitution is an unratified template with no operative principles. Apply the specification and existing core conventions. No constitutional exception is required.

**After design — pass.** The design uses existing Maven modules, controller storage, ACL checks and lifecycle services. New core code is scoped to catalog operations and narrowly shared installation primitives. The constitution introduces no additional gates.

## Project Structure

| Repository path | Responsibility |
| --- | --- |
| `core/src/main/java/jenkins/plugincatalog/` (proposed) | Controller state, commands, ACL/ownership enforcement, catalog routes, preview, resolver, audit and maintenance worker |
| `core/src/main/java/hudson/model/{UpdateCenter,UpdateSite}.java` | Integrate exact-version descriptors, verified artifact staging and backup handling with existing install semantics |
| `core/src/main/resources/jenkins/plugincatalog/` (proposed) | Jelly pages, messages, accessible forms and contextual help for delegation, Steward operations, Artifactory and Nexus setup |
| `core/src/{main,test}/java/` | Keep parsing, version policy, warning matching and state transitions independently testable |
| `test/src/test/{java,resources}/jenkins/plugincatalog/` (proposed) | JenkinsRule HTTP/permission tests, restart tests, signed sites, archives, warnings and controllable clock fixtures |
| `specs/001-plugin-catalog/` | This plan, [research](research.md), [data model](data-model.md), [interface contract](contracts/catalog.md) and [validation guide](quickstart.md) |

## Implementation sequence

1. Establish durable state, permission and audit records. Seed each installed wrapper once on first enablement. Add administrator security configuration, read-only views and server-side access checks (FR-01–03, FR-22–25).
2. Add private-site ownership and ordered resolution, trust and credential isolation. Expose site testing, bounded preview and one-plugin selection. Carry the reviewed artifact identity through approval and installation (FR-05–12).
3. Add revisions, distinct approvals and the atomic second-approval transition. Preserve existing policy on reuse. Publish linked queue state and immutable export history (FR-04, FR-13–16, FR-21–24).
4. Route cron, Apply now and rollback through one durable executor. Resolve policy, source, dependencies and warnings against refreshed evidence. Recheck cancellation before applying files. Batch safe restart and reconcile outcomes after reload (FR-03, FR-16–21).
5. Validate legacy Plugin Manager behavior with catalog on and off. Exercise the six stories, accessibility and measurements. Ship role-specific help and tested examples of repository metadata, signing, artifact hosting and token configuration for both repository products (FR-25–26).

Target the March 2027 weekly, April partner trial and June LTS per the spec. Coordinate optional declarative support for entries, sites and schedule with the configuration-as-code plugin on that train. Use repeatable setters and stable IDs for configuration. Keep request decisions and execution records under runtime control.

## Complexity Tracking

No constitutional deviations.
