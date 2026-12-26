# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a curated plugin catalog to Jenkins core: a new **Plugins/Install** permission, a root page `/plugin-catalog` with catalog, requests, sites, queue and history, team-owned private update sites, a two-approver request flow, source-link requests with preview and fingerprint, maintenance windows that install and safely restart, rollback, and an audit trail.

Technical approach (details and reasoning in [research.md](./research.md)):

- A new core package `jenkins.plugins.catalog` holds everything. Existing Plugin Manager and Update Center behaviour is left as it is.
- Private sites are stored by the catalog and are **not** added to the Update Center, so registering one cannot change where any plugin or dependency comes from. Each catalog entry names its source; the resolver follows that and nothing else.
- One outbound HTTP component (built on `ProxyConfiguration.newHttpClientBuilder()`, redirects handled by the feature) enforces: token only to the site's own HTTPS host, destination rules for source links, size and time limits, and redacted addresses in every error.
- Addresses and tokens are redacted **before** anything is stored, so pages, the JSON API, exports, logs and audit records cannot leak them.
- Listings are verified with a per-site certificate (subclass of `JSONSignatureValidator`); files are verified by SHA-256/SHA-512 from the verified listing, or by the approved fingerprint for source links, and by their manifest id and version.
- A minute-granular `PeriodicWork` runs maintenance windows from a Jenkins cron expression; a single-run lock serialises windows, **Apply now** and **Roll back now**; `Jenkins.safeRestart` is called only when something changed.
- State is kept in XStream files under `$JENKINS_HOME/plugin-catalog/`; the audit trail is JSON lines in monthly files plus a dedicated logger.

## Technical Context

**Language/Version**: Java 21 (core is built and run on JDK 21 or 25); JavaScript (ES modules, webpack 5) and SCSS for page behaviour and styles; Jelly for views.

**Primary Dependencies**: Existing core only: Stapler (web binding, `@RequirePOST`, `@ExportedBean`), XStream via `hudson.XmlFile`, `java.net.http.HttpClient` via `hudson.ProxyConfiguration`, `jenkins.util.JSONSignatureValidator`, `hudson.scheduler.CronTabList`, `hudson.util.Secret`, `hudson.util.VersionNumber`, json-lib (`net.sf.json`), SortableJS (already bundled). No new third-party dependency.

**Storage**: Files under `$JENKINS_HOME/plugin-catalog/` (`catalog.xml`, `sites.xml`, `queue.xml`, `requests/<n>.xml`, `cache/`, `audit/audit-<yyyy-MM>.log`); settings in `jenkins.plugins.catalog.PluginCatalogConfiguration.xml`. No database.

**Testing**: JUnit 5 (JUnit 4 imports are banned by the build); unit tests in `core/src/test/java`, `JenkinsRule`/`@WithJenkins` tests in `test/src/test/java` with `MockAuthorizationStrategy` and a local HTTP server; Vitest for any non-trivial JavaScript; Spotless, Checkstyle, SpotBugs and ESLint as configured in the repository.

**Target Platform**: Jenkins controller (the `war` module) on Linux, Windows or macOS; browsers supported by Jenkins.

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `war`, `test`) with a webpack-built front end at the repository root.

**Performance Goals**: A window with 40 queued actions finishes downloads and requests the safe restart in under 15 minutes (SC-009): up to 4 parallel downloads. Source-link preview answers within 20 seconds in every case (SC-008). Catalog pages render from in-memory state without network calls.

**Constraints**: No change in behaviour of Manage Jenkins → Plugins (FR-007). Token never stored, shown or logged in clear text and sent only to its own HTTPS host (FR-024, FR-025). Source-link fetches limited to 5 MB / 20 s / 5 redirects for preview and the configured maximum plugin size (default 100 MB) for fingerprint and install (FR-035, FR-038). WCAG 2.1 AA and full keyboard operation (FR-053). All strings localisable through `.properties` files. All outbound traffic through the configured proxy (FR-051).

**Scale/Scope**: Shared controllers with hundreds of installed plugins, tens of private sites, thousands of requests over time, 400 days of queue history. About 35 new Java classes, 10 Jelly pages, one webpack entry, 11 integration test classes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so there are no constitution gates to evaluate and no violations to justify. This was also noted in the spec's assumptions.

In its place, the repository's own rules (`CONTRIBUTING.md`, build configuration) were used as working gates:

| Working gate | Before research | After design |
|---|---|---|
| Use the repository's languages, frameworks and layout (Java in `core`, Jelly + `.properties`, webpack entries, tests in `core`/`test`) | Pass | Pass: see Project Structure |
| No new third-party dependencies without need | Pass | Pass: none added |
| Existing behaviour and public API stay compatible | Pass | Pass: additive only; two small visibility/helper changes in existing classes, listed below |
| New code covered by automated tests; JUnit 5 only | Pass | Pass: test classes listed in [quickstart.md](./quickstart.md) |
| Formatting and static analysis clean (Spotless, Checkstyle, SpotBugs, ESLint) | Pass | Pass: part of the build |
| New internal API marked `@Restricted(NoExternalUse.class)`; new public members carry `@since TODO` | Pass | Pass: the feature exposes no new plugin-facing Java API in v1 except the permission constant |
| User-visible text localisable | Pass | Pass: `Messages.properties` and view `.properties` |

**Result**: no gate failures, no entries needed in Complexity Tracking.

**Recommendation**: run `/speckit-constitution` before `/speckit-tasks` if the project wants real gates applied to this feature.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-endpoints.md
│   ├── queue-api.md
│   ├── request-export.md
│   └── audit-log.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                  # RootAction "plugin-catalog"; PermissionGroup "Plugins", Permission INSTALL; page and POST entry points
├── PluginCatalogConfiguration.java     # GlobalConfiguration (Security): on/off, window, allowed hosts, max size
├── CatalogStore.java                   # catalog.xml: entries, provenance, request numbering, first-enable import
├── CatalogEntry.java, SourceRef.java, VersionPolicy.java
├── CatalogSites.java, CatalogSite.java, PendingSiteChange.java   # sites.xml, ownership, order, change confirmation
├── RequestStore.java, PluginRequest.java, Approval.java,
│   RequestEvent.java, LinkPreview.java, RequestExport.java       # requests/<n>.xml, state machine, export
├── CatalogQueue.java, QueueEntry.java, QueueStatus.java          # queue.xml, @ExportedBean API, 400-day pruning
├── listing/
│   ├── SiteListing.java, ListedPlugin.java, ListedVersion.java   # one model for all sources
│   ├── ListingService.java                                       # refresh, cache, Update Center adapter, plugin-versions.json
│   └── PinnedCertificateSignatureValidator.java                  # per-site trust anchor, validity enforced
├── net/
│   ├── CatalogHttp.java                # HttpClient wrapper: proxy, manual redirects, limits, redacted errors, token rule
│   ├── DestinationPolicy.java          # source-link address rules
│   ├── CatalogUrls.java                # redact()
│   └── FetchLimiter.java               # per-user and global limits
├── preview/
│   ├── LinkPreviewer.java              # classify plugin file / listing / other; 20 s, 5 MB, 2 KB excerpt
│   └── FingerprintTask.java            # full download for SHA-256 when the preview could not read the whole file
├── install/
│   ├── CatalogResolver.java, InstallPlan.java   # policy, source and dependency resolution; warnings; pin conflicts
│   ├── CatalogInstaller.java                    # download, checksum, manifest check, .bak + move, rollback from .bak
│   ├── WindowRunner.java                        # single-run lock; window, Apply now, Roll back now; safe restart
│   ├── MaintenanceWindowWork.java               # PeriodicWork, CronTabList check each minute
│   └── RestartReconciler.java                   # after startup: Awaiting restart → Installed / Rolled back / Failed
└── audit/
    └── CatalogAudit.java               # JSON-lines files + logger jenkins.plugins.catalog.audit; retention

core/src/main/resources/jenkins/plugins/catalog/
├── Messages.properties
├── PluginCatalog/
│   ├── index.jelly, queue.jelly, history.jelly, sites.jelly, requests.jelly, newRequest.jelly
│   ├── sidepanel.jelly, banners.jelly  # shared navigation; "catalog off / no window / signature checking off" notices
│   └── *.properties
├── PluginRequest/index.jelly, edit.jelly (+ .properties)
├── CatalogSite/configure.jelly (+ .properties, help-*.html)
└── PluginCatalogConfiguration/config.jelly (+ .properties, help-*.html)

src/main/js/pages/plugin-catalog/
├── index.js                            # site reorder (existing sortable helper + Move up/down), request form search, Test connection
└── index.scss
webpack.config.js                       # new entry "pages/plugin-catalog"

core/src/test/java/jenkins/plugins/catalog/      # unit tests (no Jenkins instance)
├── VersionPolicyTest.java, CatalogUrlsTest.java, DestinationPolicyTest.java,
│   FetchLimiterTest.java, PluginRequestStateTest.java, SiteListingParseTest.java,
│   QueueEntryTransitionsTest.java

test/src/test/java/jenkins/plugins/catalog/      # integration tests (JenkinsRule)
├── CatalogEnableTest.java, CatalogPermissionTest.java, RequestApprovalTest.java,
│   VersionPolicyWindowTest.java, RollbackTest.java, PrivateSiteTest.java,
│   TokenSecrecyTest.java, SourceLinkPreviewTest.java, QueueApiTest.java,
│   AuditTrailTest.java, WindowRestartTest.java
└── support/SignedSiteFixture.java               # local HTTP server, listings signed at test time

test/src/test/resources/jenkins/plugins/catalog/ # test-only key pair and certificate, small plugin files in two versions
```

Changes to existing files (kept minimal and additive):

| File | Change |
|---|---|
| `core/src/main/java/hudson/PluginManager.java` | Nothing behavioural. The installer sets the existing `pluginUploaded` flag after placing a file, as the upload path does. |
| `core/src/main/java/hudson/model/UpdateCenter.java` | Extract the atomic "move current file to `.bak`, move new file in" step into a `@Restricted(NoExternalUse.class)` static helper so the catalog installer and `DownloadJob.replace` share one implementation. No behaviour change. |
| `core/src/main/resources/hudson/security/GlobalSecurityConfiguration` | No edit expected: the new `GlobalConfiguration` appears through its Security category. |
| `webpack.config.js` | One new entry. |

**Structure Decision**: The feature is a new self-contained package in the `core` module with its Jelly resources beside it, front-end code as one new page bundle under `src/main/js/pages/`, unit tests in `core/src/test` and Jenkins-backed tests in `test/src/test`. This mirrors how existing core features such as `jenkins.security.*` and `jenkins.install.*` are laid out. Sub-packages (`listing`, `net`, `preview`, `install`, `audit`) separate the parts that carry the security requirements so they can be reviewed and tested on their own.

## Design Overview

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001, FR-002, FR-050 | `PluginCatalogConfiguration`, `CatalogStore` (import), `banners.jelly` |
| FR-003 – FR-005 | `CatalogEntry`, `VersionPolicy`, `PluginCatalog` entry endpoints |
| FR-006 – FR-008 | `PluginCatalog.INSTALL` (implied only by Administer), per-endpoint checks; nothing added to `PluginManager`/`UpdateCenter` |
| FR-009 – FR-018 | `RequestStore`, `PluginRequest`, `RequestExport`, `PluginRequest/index.jelly` |
| FR-019 – FR-027 | `CatalogSites`, `CatalogSite`, `PinnedCertificateSignatureValidator`, `CatalogHttp` (token rule), `CatalogUrls` |
| FR-028 – FR-034 | `CatalogQueue`, `MaintenanceWindowWork`, `WindowRunner`, `CatalogResolver`, `CatalogInstaller` |
| FR-035 – FR-040 | `LinkPreviewer`, `FingerprintTask`, `DestinationPolicy`, `FetchLimiter`, installer fingerprint check |
| FR-041 – FR-044 | `CatalogInstaller` (rollback), `CatalogEntry.excludedVersion`, resolver warning check |
| FR-045 – FR-049 | `QueueEntry`, `CatalogQueue` (`@ExportedBean`), pruning, `queuedBy` / `causedBy` |
| FR-051 – FR-056 | `CatalogHttp` (proxy), Jelly escaping, page components and keyboard controls, download log line, `CatalogAudit`, timestamps in the data model |

### Security-relevant rules the implementation must keep

1. **Permission**: every POST endpoint checks its permission and a signed-in identity itself. `Plugins/Install` is not implied by Overall/Manage and implies nothing.
2. **Source of truth for "where from"**: only `CatalogEntry.source`, plus the dependency rules in research D12. Site order never decides an install.
3. **Two-person rule**: approvals are bound to `contentRevision` and a content digest; approval, entry creation and queueing happen in one locked step.
4. **Trust**: a private listing is accepted only under its own registered, currently valid certificate; a file is installed only if its checksum, plugin id and version match what was verified or approved.
5. **Secrets**: token stored as `Secret`, write-only in forms, attached only by `CatalogHttp` to the site's own HTTPS host; redaction before storage; raw HTTP exceptions never logged.
6. **Source links**: destination rules on the first address and every redirect, no credentials sent, limits and per-user rate limiting, diagnostics stored and shown as text to the permitted roles only.
7. **Warnings**: no version with an active, non-ignored warning is installed as main plugin, dependency, automatic upgrade or rollback target.

### Implementation order suggested for `/speckit-tasks`

1. Foundation: permission, settings, stores, audit, `CatalogUrls`, page shell and banners.
2. US1: entries, queue, `ListingService` for the Update Center, resolver, installer, window, restart reconciler.
3. US2: requests and approvals, export.
4. US3: version policies in the resolver, `plugin-versions.json`, warning checks.
5. US4: rollback.
6. US5: private sites, per-site signature, token handling, change confirmation, reorder.
7. US6: source links, preview, fingerprint, destination rules, rate limit.
8. US7: history pruning, queue API hardening, read-only checks for SystemRead, accessibility pass.

### Known risks and open points

Recorded in [research.md](./research.md), section 3. In short: the spec's refinements of the PRD are unconfirmed by the product manager; *Latest patch* behaves like *Pinned* for plugins with continuous-delivery version numbers; DNS rebinding on source links is mitigated but not fully closed; reading the public `plugin-versions.json` (about 25 MB) costs memory during a window that needs it.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations: the constitution defines no principles yet, and the working gates above all pass.
