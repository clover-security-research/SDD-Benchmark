# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add a curated plugin catalog to Jenkins core. A new Plugins/Install permission lets Stewards queue what the catalog allows, any signed-in user can request a plugin, and approved work installs at a maintenance window.

The feature is a new package, `jenkins.plugins.catalog`, served at `/plugin-catalog` and configured under **Manage Jenkins → Security**. It reuses core's metadata parsing, signature and checksum verification, cron parsing and safe restart. It has its own resolver, installer and HTTP client, for three reasons:

- The existing install path requires Overall/Administer, picks dependencies from any site and logs full URLs.
- Private sites must not enter `UpdateCenter.getSites()`, which also feeds the Plugin Manager, core upgrades and tool installers.
- Existing HTTP helpers follow redirects without checking the destination address.

Older versions come from the signed `plugin-versions.json` that the Jenkins project already publishes ([research.md](research.md), R7).

## Technical Context

**Language/Version**: Java, built and run on JDK 21 or 25 as in `CONTRIBUTING.md`; Jelly views; JavaScript and SCSS built with webpack

**Primary Dependencies**: Existing core only: Stapler, XStream, json-lib, Guice/SezPoz extensions, SortableJS. No new dependency

**Storage**: XStream XML and JSON files under `$JENKINS_HOME` ([data-model.md](data-model.md))

**Testing**: JUnit 5 and Mockito in `core`; `jenkins-test-harness` in `test`, with `RealJenkinsExtension` for restarts; Vitest for JavaScript

**Target Platform**: Jenkins controller on every supported operating system

**Project Type**: Web application, as a new feature in the existing Maven modules

**Performance Goals**: Previews finish or time out within 20 seconds; a 40-action window finishes in under 15 minutes, excluding running builds

**Constraints**: Off by default with no behaviour change while off; Plugin Manager unchanged; no token in any output; no inline scripts; WCAG 2.1 AA

**Scale/Scope**: About 2,100 plugins and 39,000 versions on the default site; hundreds of entries; 400 days of history; 7 pages and 1 settings section

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. This plan uses the repository's own rules instead, from `CONTRIBUTING.md`, the pull-request template and current core practice. The constitution was not edited.

| Gate | Before research | After design |
|---|---|---|
| Existing behaviour and APIs stay compatible | Pass | Pass: `UpdateCenter` and `JSONSignatureValidator` gain restricted members only, with unchanged defaults |
| New API is minimal, `@Restricted` where internal, and marked `@since TODO` | Pass | Pass: only the permission constant and configuration properties are supported API |
| Every action checks permission on the server; changes use POST and a crumb | Pass | Pass: [contracts/http-endpoints.md](contracts/http-endpoints.md) |
| Secrets use `Secret` and are not disclosed | Pass | Pass: research R5 |
| New behaviour has automated tests, and lint and formatting pass | Pass | Pass: test plan below |
| User-visible text is localisable | Pass | Pass: `Messages.properties` and view properties, English only |
| No unnecessary dependency or complexity | Pass | Pass: exceptions are justified under Complexity Tracking |

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-endpoints.md
│   ├── queue-api.md
│   ├── site-metadata.md
│   ├── audit-and-export.md
│   └── configuration-as-code.md
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                  # RootAction, INSTALL permission
├── PluginCatalogConfiguration.java     # Settings, entries, sites; first activation
├── CatalogEntry.java, VersionPolicy.java, PlannedDependency.java
├── EntrySource.java                    # ExistingSiteSource, PrivateSiteSource, FileSource
├── CatalogStore.java                   # Lock, record files, retention
├── CatalogAudit.java
├── site/
│   ├── PrivateUpdateSite.java, SiteChange.java
│   ├── CatalogUpdateSite.java          # Parses metadata; never registered in UpdateCenter
│   ├── RegisteredCertificateValidator.java
│   ├── VersionHistory.java
│   └── SitesPage.java
├── net/
│   ├── GuardedHttpClient.java, AddressPolicy.java, PinnedSocketFactory.java
│   └── UrlMasker.java
├── request/
│   ├── CatalogRequest.java, ReviewedContent.java, RequestEvent.java
│   ├── SourcePreview.java, SourcePreviewService.java
│   ├── ApprovalExporter.java
│   └── RequestsPage.java
└── install/
    ├── CatalogResolver.java, CatalogWarnings.java
    ├── CatalogInstaller.java, InstalledPlugins.java
    ├── CatalogAction.java, WindowRun.java
    ├── MaintenanceWindow.java          # PeriodicWork and run executor
    ├── StartupReconciler.java
    └── CatalogQueue.java               # /queue and its API

core/src/main/java/hudson/model/UpdateCenter.java            # Two restricted methods
core/src/main/java/jenkins/util/JSONSignatureValidator.java  # verifyCertificates step

core/src/main/resources/jenkins/plugins/catalog/   # Jelly, help and Messages.properties
src/main/js/pages/plugin-catalog/index.js
src/main/scss/pages/_plugin-catalog.scss           # Imported by styles.scss
webpack.config.js                                  # New entry

core/src/test/java/jenkins/plugins/catalog/        # Unit tests
test/src/test/java/jenkins/plugins/catalog/        # Functional tests
test/src/test/resources/jenkins/plugins/catalog/   # Signed metadata, certificates, plugins
src/test/js/plugin-catalog.test.js
```

**Structure Decision**: Keep the existing Maven modules. All new Java code is in one package tree with a sub-package per concern. Classes used across sub-packages are public but `@Restricted(NoExternalUse.class)`.

## Design Overview

```text
Steward / requester ──> pages ──> CatalogStore ──> queued actions
                                                        │
cron or Apply now ──> MaintenanceWindow ────────────────┤
                                                        ▼
        refresh metadata ─> CatalogResolver ─> CatalogInstaller ─> safe restart
           │                   │      │              │                  │
   GuardedHttpClient      policies  warnings   verify, then      StartupReconciler
   VersionHistory         pins      CatalogWarnings  place files
```

**Central rules**

1. An entry has one source, and only that source supplies it. Site order affects suggestions only.
2. Eligibility is decided when the window runs, by `CatalogResolver`. Pages use the same resolver for review and version lists.
3. Every plugin version passes `CatalogWarnings`, including dependencies and both kinds of rollback.
4. No file reaches `plugins/` until its whole group is downloaded, its checksum matches, and its manifest has the expected id and version.
5. Requests to private sites and source URLs go only through `GuardedHttpClient`.
6. Queue, pages, exports and audit records receive masked URLs. The unmasked source URL is read only by the request page.
7. An approval must carry the current content digest, compared under the store lock.

### Requirement coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-010 | `PluginCatalogConfiguration`, `CatalogEntry`, `VersionPolicy`; R8, R18 |
| FR-011 to FR-021 | `site/`; R3, R6, R11, R18 |
| FR-022 to FR-028 | `GuardedHttpClient`, `UrlMasker`; R5 |
| FR-029 to FR-041 | `request/`; R14 |
| FR-042 to FR-051 | `SourcePreviewService`, `AddressPolicy`; R4, R15 |
| FR-052 to FR-062 | `install/`; R9 to R13 |
| FR-063 to FR-065 | `CatalogAction`, `heldVersion`; R8, R12 |
| FR-066 to FR-070 | `CatalogQueue`, `CatalogAudit`; [queue-api.md](contracts/queue-api.md), [audit-and-export.md](contracts/audit-and-export.md) |
| FR-071 to FR-073 | `PluginCatalog.INSTALL`; R2, [http-endpoints.md](contracts/http-endpoints.md) |
| FR-074 to FR-077 | R4, R15, R19; [configuration-as-code.md](contracts/configuration-as-code.md) |

## Delivery Order

Each step can be tested on its own. The catalog stays off by default throughout.

1. **Foundation**: permission, configuration, store, audit, core seams, and masking. Prove the connection pinning in R4 here, because later work depends on it.
2. **User Story 1 (P1)**: entries, first activation, resolver, warnings, installer, window, restart handling, queue page and API.
3. **User Story 2 (P1)**: requests from existing sites, review, digests, approvals and export.
4. **User Story 4 (P2)**: version history and automatic upgrades.
5. **User Story 3 (P2)**: private sites, tokens, certificates, confirmation and conversion.
6. **User Story 5 (P2)**: rollback and holds.
7. **User Story 6 (P3)**: source URLs and previews.
8. **User Story 7 (P3)**: auditor views and a full audit review.
9. **Hardening**: token search, accessibility, 40-action timing and memory measurement.

User Story 4 precedes User Story 3 because private sites reuse version history. The first release needs steps 1 to 3 as a minimum.

## Test Plan

| Level | Focus |
|---|---|
| Unit (`core`) | Patch lines and ordering, resolver conflicts, address ranges, masking, digests, approval counting, CSV escaping, audit escaping |
| Functional (`test`) | Permission matrix for every endpoint, first activation, windows, Plugin Manager unchanged with a private site, signatures, token search, configuration round trip |
| Restart (`RealJenkinsExtension`) | Install, rollback, a plugin that fails to start, a crash during a run, a missed window |
| Network (local test servers) | Redirects, rebinding, proxy, slow and oversized responses, a file changed after approval |
| Frontend (`vitest`) | Preview polling and text-only insertion, keyboard reordering |

The permission test lists endpoints by reflection, so a new endpoint without a declared permission fails the build. Tests use a local update site and don't contact `updates.jenkins.io`.

## Risks

| Risk | Response |
|---|---|
| Connection pinning relies on how the JDK uses a custom `SSLSocketFactory` | Prove first on JDK 21 and 25; fail closed |
| About a quarter of plugins have no major.minor version, so *Latest patch* never upgrades them | Shown on the entry and in review; needs a product decision (R8) |
| First activation pins everything, so upgrades will often be skipped for pinned dependencies | The reason names the pinned plugin, and the review page shows required pin moves for approval |
| The 25 MB history file raises memory use | Load only when needed, one at a time, with a compact index; measure before release |
| The installer doesn't call `UpdateCenterConfiguration` hooks used by some custom distributions | Document it; the catalog is off by default |
| Decisions D1 to D11 in the spec still lack product and engineering sign-off | Get sign-off before step 3; D1, D2 and D3 shape the request model |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own HTTP client wrapper | Address checks on the actual connection, origin-bound tokens, hard limits | `ProxyConfiguration.open` follows redirects and connects by name, so FR-024 and FR-043 fail |
| Own resolver and installer | Per-entry sources, pins, warnings on every version, no token in logs | `UpdateSite.Plugin.deploy()` checks none of these and needs Overall/Administer |
| Two changes to existing core classes | Shared file-placement order and checksum check; exact certificate match | Copying security code would let the two versions drift apart |
