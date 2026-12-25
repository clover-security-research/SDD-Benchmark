# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add a delegated way to install plugins: an administrator's catalog, a Plugins/Install permission, private update sites, requests with two approvals, and maintenance windows that install and restart.

It is built in Jenkins core as a new package, `jenkins.plugins.catalog`, with its own pages at `/plugin-catalog`. It does **not** route work through the existing update-center jobs or site list, because those log and expose download addresses, resolve dependencies across every site, accept SHA-1, and feed the administrators' Plugins page. Four components carry the central guarantee:

| Component | Guarantees |
|---|---|
| `RequestService` | Two independent approvals of exactly what was shown |
| `InstallPlanner` | Each file comes from its approved source, within pins, without active warnings |
| `SafeHttpClient` | Tokens stay on their origin; internal addresses are not reachable |
| `PluginFileInstaller` | Only verified files with the expected id and version reach the plugins directory |

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java 21 (build supports JDK 21 and 25); JavaScript via Babel, Node 24 or later; Jelly; SCSS

**Primary Dependencies**: Existing only: Stapler, XStream, json-lib, Spring Security, `sortablejs`. No new Maven or npm dependency

**Storage**: Files under `$JENKINS_HOME` (`XmlFile`, JSON, JSON Lines); see [data-model.md](./data-model.md)

**Testing**: JUnit 5, Mockito and Hamcrest in `core`; Jenkins Test Harness (`@WithJenkins`, `RealJenkinsExtension`) in `test`; Vitest for JavaScript

**Target Platform**: Any supported Jenkins controller, Linux and Windows

**Project Type**: Existing multi-module Maven web application

**Performance Goals**: 40 actions in under 15 minutes including restart, excluding running builds (SC-007), using 4 parallel downloads; previews within 20 seconds; catalog and queue pages under 1 second with 500 entries and 400 days of history (history paged by 100)

**Constraints**: Off by default with no active pages or work; Plugins page unchanged; tokens never exposed at any log level; no network access while holding the catalog lock; WCAG 2.1 AA

**Scale/Scope**: About 500 entries, 20 private sites, thousands of requests and actions; 9 pages; 57 functional requirements

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are **no ratified principles to check**. The repository's own rules (`CONTRIBUTING.md`, existing code) are used as gates instead:

| Gate | Before research | After design |
|---|---|---|
| Existing API and behaviour unchanged | Pass | Pass: one permission group, one permission, one restricted method; no signature changes |
| Permission check and `@POST`/`@RequirePOST` on every change | Pass | Pass: listed per action in [http-endpoints.md](./contracts/http-endpoints.md) |
| New types restricted unless meant as API; `@since TODO` on public additions | Pass | Pass |
| Automated tests for new behaviour | Pass | Pass: see Test Strategy |
| Text localisable (English bundles only), Jelly escaped by default, no inline script | Pass | Pass |
| No unneeded dependencies or abstractions | Pass | Pass, with three justified items in Complexity Tracking |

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
│   ├── configuration.md
│   ├── private-site-metadata.md
│   └── audit-log.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── hudson/PluginManager.java               # + PLUGINS group, INSTALL_PLUGINS permission
├── hudson/model/UpdateCenter.java          # + restricted runExclusively(Callable)
└── jenkins/plugins/catalog/
    ├── PluginCatalog.java                  # RootAction, StaplerProxy, page objects
    ├── PluginCatalogConfiguration.java     # Security page section, persisted configuration
    ├── CatalogService.java                 # Entries, first activation, on/off, CatalogLock
    ├── CatalogEntry.java, VersionPolicy.java, PluginSource.java
    ├── CatalogStore.java                   # Requests, actions, window runs
    ├── AuditLog.java
    ├── RetentionWork.java
    ├── site/
    │   ├── PrivateSite.java, PrivateSiteService.java
    │   ├── PinnedSignatureVerifier.java
    │   ├── SiteMetadataStore.java          # Verify, scrub, stamp, load
    │   ├── SourceRegistry.java             # Source key → offered plugins; order
    │   └── OfferedPlugin.java
    ├── fetch/
    │   ├── SafeHttpClient.java, AddressPolicy.java, FetchException.java
    │   ├── RedactedUrl.java
    │   ├── PluginFileInspector.java        # Manifest from a bounded stream
    │   ├── SourcePreviewService.java
    │   └── FetchRateLimiter.java
    ├── request/
    │   ├── PluginRequest.java, Approval.java, SourcePreview.java
    │   ├── RequestService.java             # File, edit, approve, reject
    │   └── RequestExport.java
    └── window/
        ├── QueueAction.java, WindowRun.java, CatalogQueue.java
        ├── MaintenanceWindowWork.java      # Schedule check
        ├── WindowRunner.java               # Refresh, plan, install, restart
        ├── InstallPlanner.java, WarningGate.java
        ├── PluginFileInstaller.java
        └── RestartCoordinator.java         # Restart and startup reconciliation

core/src/main/resources/jenkins/plugins/catalog/   # Jelly views, help, *.properties, Messages.properties
core/src/main/resources/hudson/Messages.properties # Permission titles

src/main/js/pages/plugin-catalog/           # Site order, preview polling, dialogs
src/main/scss/pages/_plugin-catalog.scss    # Registered in _index.scss
webpack.config.js                           # + pages/plugin-catalog entry

core/src/test/java/jenkins/plugins/catalog/**      # Unit tests
test/src/test/java/jenkins/plugins/catalog/**      # Integration tests
test/src/test/resources/jenkins/plugins/catalog/   # Test keys, certificates, plugin files
src/test/js/plugin-catalog*.test.js                  # Vitest
```

**Structure Decision**: Follow the existing layout: production Java and views in `core`, harness tests in `test`, front-end source in `src/main`. Subpackages separate sites, fetching, requests and windows so that each can be tested and reviewed alone.

## Design

### Window run

1. **Start** only if the catalog is on, nothing else is running, Jenkins is not shutting down, and the audit log is writable. If earlier files still wait for a restart, just request the restart.
2. **Refresh** every site in parallel. Record results. Stale warnings are usable and recorded; if none were ever loaded, all actions end as `NO_WARNING_DATA`.
3. **Collect** queued actions in order, then automatic upgrades for installed *Latest patch* and *Latest* entries, by plugin id.
4. **Plan** each action from the entry as it is now: source, version, dependencies, pins, required core, warnings.
5. **Download** to staging names; verify checksum, id and version.
6. **Commit** under the installer executor and catalog lock: check again that the catalog is on, the entry, site and approval basis are unchanged, installed versions are as planned, and warnings are still clear. Then move files, dependencies first, undoing on failure.
7. **Finish**: mark committed actions `RESTART_PENDING`, save the run, request one safe restart if anything changed.
8. **After startup**: confirm loaded versions, mark interrupted work, delete staging files.

**Roll back now** follows the same steps for one action and collects no others.

### Approval

Under the catalog lock: check permission and that the reviewer is not the requester → rebuild the review content from stored metadata → compare `reviewDigest` → void approvals whose `materialDigest` no longer matches → add this one → count valid approvals by distinct users → at two, update or create the entry, store the snapshot, queue the action, write audit records.

### Existing code: what is reused and what is not

| Need | Reused | Not used, and why |
|---|---|---|
| Existing sites | `UpdateSite.updateDirectlyNow`, `getPlugin`, `preValidate`, `connect` | `UpdateCenter.getPlugin` – searches all sites |
| Private sites | JSON format, `UpdateSite.Plugin` parsing through a detached instance | `UpdateCenter.getSites()` – feeds other features |
| Signatures | `DownloadService.signatureCheck` | `JSONSignatureValidator` – broad trust, SHA-1, logs content |
| Installing | Installer thread, `.jpi`/`.bak` layout, `doPin` | `InstallationJob`, `Plugin.deploy` – expose URLs, need Administer |
| Warnings | `UpdateSiteWarningsConfiguration` | – |
| Schedule, restart | `CronTabList`, `PeriodicWork`, `Jenkins.safeRestart` | – |

### Security review points

| Threat | Control | Requirements |
|---|---|---|
| Steward's site offers a fork of a catalog plugin | Entries bound to source; Jenkins project preferred for uncatalogued dependencies | FR-006, FR-034 |
| Request changed after approval or while a page is open | `materialDigest`, `reviewDigest`, lock | FR-024, FR-025 |
| Same person counted twice through letter case | `User.idStrategy()` | FR-026 |
| Site changed after approval of its plugins | Confirmation by a second person | FR-012 |
| Token leaks by redirect, metadata, error or log | Same-origin rule, scrubbing, redacted errors, own client | FR-016 to FR-018 |
| Reaching internal services, including by DNS rebinding | Address checked, then that same address is contacted | FR-020, FR-040 |
| Probing internal names by message or timing | One message, fixed delay | FR-041 |
| Path traversal by plugin id | Strict id pattern and exact match | FR-036 |
| Script, spreadsheet or log injection | Escaping, link limits, CSV and JSON encoding | FR-019, FR-049 |
| Large or compressed malicious files | Byte, time and manifest limits; files not loaded | FR-042, FR-043 |
| Role gaps on direct calls | Checks in every method, role-by-endpoint test | FR-051 to FR-053 |

## Delivery Order

Each step can be merged separately; the feature stays off by default.

1. **Foundation**: permission, configuration, storage, audit log, page shell, `runExclusively`.
2. **US1**: entries, first activation, planner, warnings, installer, windows, restart, basic queue page and API. Uses existing sites only.
3. **US2**: site-based requests, approvals, export.
4. **US5**: automatic upgrades (small once US1 exists; may run in parallel with US2).
5. **US3**: `SafeHttpClient`, private sites, confirmation, ordering, conversion.
6. **US4**: source-URL previews and installs. Needs the client from step 5.
7. **US6**: rollback.
8. **US7**: full history, audit page, retention, accessibility and performance checks.

US3 precedes US4 although both are P2, because US4 needs its HTTP client.

## Test Strategy

- **Unit (`core`)**: version policy; planner sources, pins, dependencies and shared state; address rules including embedded IPv4; HTTP parsing with malformed input; signature pinning; digests; CSV and audit encoding; id validation.
- **Integration (`test`)**: every acceptance scenario and edge case; every endpoint against every role, asserting unchanged state after refusal; rejection of `GET` and missing crumbs.
- **Token test**: distinctive token, all successful and failing site operations with all loggers at `ALL`; search pages, APIs, logs and `$JENKINS_HOME` for the raw and encoded value (SC-009).
- **DNS rebinding test**: resolver whose answer changes between calls; assert a single lookup and the contacted address.
- **Concurrency**: simultaneous approvals; administrator install during a window; entry removed during download.
- **Real restart**: successful window, process stopped mid-window, rollback followed by another window, plugin that fails to load.
- **Regression**: existing `PluginManager*`, `UpdateCenter*`, `UpdateSite*` tests unchanged and passing; Plugins page and `/updateCenter/api` identical with private sites registered.
- **Manual**: keyboard and screen reader use, contrast in light and dark themes, 40-action timing.

## Risks

| Risk | Response |
|---|---|
| Own HTTP client has parsing or TLS faults | GET only, HTTP/1.1, no connection reuse or decompression; strict limits; malformed-input tests; security team review before enabling US3 and US4 |
| Proxies requiring NTLM or Digest | Not supported; clear error. Document |
| Private sites with SHA-1-only metadata cannot be used | Test connection reports it; document for Artifactory and Nexus |
| Entries stay unpatched because first-activation pins block dependencies | Block message names the pin; administrators change its policy |
| `VersionNumber` ordering of fork suffixes | First unit test in US1; exact approved version is used on source change |
| Overall/SystemRead is not grantable by default | Documented; not changed here |
| Nine differences from the PRD await product confirmation | Two-approver and source rules are isolated in `RequestService` and `InstallPlanner` |

## Complexity Tracking

No constitution violations. Items that add more than the minimum:

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own HTTP client | Contact exactly the checked address, and never log token URLs | JDK clients resolve names themselves; `HttpURLConnection` can log URLs; a library added to core is visible to all plugins |
| Own installer beside `InstallationJob` | Source binding, no URL exposure, strong checksums, all-or-nothing per action | Changing the existing job would alter administrators' behaviour and public API |
| Own signature verifier | Trust one exact certificate; no content in logs | Subclassing changes only trust anchors |
