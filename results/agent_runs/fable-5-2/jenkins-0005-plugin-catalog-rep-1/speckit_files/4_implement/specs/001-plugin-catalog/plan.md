# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a delegated plugin-management path to Jenkins core, next to the unchanged **Manage Jenkins → Plugins** screens: a catalog of allowed plugins (each with a version policy and exactly one source), a new **Plugins/Install** permission, private update sites verified against their own certificate, a two-approver request flow, maintenance windows that install queued and automatic work and then restart safely, rollback, and a queue, history and audit log.

Technical approach, from [research.md](./research.md):

- A new core package `jenkins.plugincatalog`, exposed as a root action at `/plugin-catalog`, with settings as a `GlobalConfiguration` in the Security category.
- Private sites are `UpdateSite` subclasses owned by the catalog and **not** registered in the update center, so the existing screens and their first-site-wins lookup are unaffected (FR-016, SC-011).
- The catalog resolves versions and dependencies itself (policy, source, security warnings) and then hands verified artifacts to the existing `UpdateCenter.InstallationJob`/`PluginDowngradeJob`, executed by the window as `SYSTEM` after the catalog's own permission checks.
- Requester-supplied links are fetched only by one guarded fetcher (address rules, manual redirects, 20 s/5 MB limits) and installs are pinned to the previewed file's SHA-256.
- Site tokens are `Secret`s, added to requests only for the site's own HTTPS host, and removed from every recorded or displayed string by one redactor.

## Technical Context

**Language/Version**: Java 21 (CI builds on JDK 21 and 25); JavaScript ES modules and SCSS for the frontend (Node.js ≥ 24, Yarn, webpack)

**Primary Dependencies**: Jenkins core itself: Stapler and Jelly (pages, forms, remote API via `@ExportedBean`), XStream (`XmlFile`) for persistence, `hudson.model.UpdateCenter`/`UpdateSite`, `jenkins.util.JSONSignatureValidator`, `hudson.ProxyConfiguration`, `hudson.scheduler.CronTabList`, `hudson.util.Secret`, `java.util.logging`; frontend reuses SortableJS (already a dependency). No new third-party dependency.

**Storage**: XML files under `$JENKINS_HOME` (`jenkins.plugincatalog.PluginCatalogConfiguration.xml`, `plugin-catalog/{entries,sites,queue}.xml`, `plugin-catalog/requests/<n>.xml`), cached site metadata in `updates/` and `plugin-catalog/cache/`, audit log in `logs/plugin-catalog-audit.log`

**Testing**: JUnit 5 and Mockito in `core/src/test`; `jenkins-test-harness` (`@WithJenkins`/`JenkinsRule`, `MockAuthorizationStrategy`, HtmlUnit, Awaitility, session/real-Jenkins extensions for restart cases) in `test/src/test`; Vitest and ESLint/Prettier for JavaScript; Spotless and Checkstyle for Java

**Target Platform**: Jenkins controller (WAR), any OS and servlet setup Jenkins supports; pages in the browsers Jenkins supports

**Project Type**: Web application inside an existing multi-module Maven project (server-rendered Jelly pages plus bundled JavaScript)

**Performance Goals**: Link preview result, failure or timeout within 20 s in all cases (SC-007); a window with 40 queued actions completes, including downloads and safe restart, in under 15 min (SC-006); catalog pages render from in-memory state without network calls

**Constraints**: Existing plugin-management behaviour unchanged with the catalog on or off (SC-011); a Plugins/Install holder must not be able to change which plugin or source is installed without an administrator or two approvers (SC-004); no token in any output (SC-009); no install without a verified SHA-256/SHA-512 (FR-037); link fetch limited to 5 MB and public addresses unless allowed (FR-022/023); all outbound connections through the configured proxy (FR-048); WCAG 2.1 AA (FR-049); all text localisable (FR-050); no inline scripts (controller content security policy)

**Scale/Scope**: Controllers with tens to a few hundred installed plugins and catalog entries, a handful of private sites, tens of requests per month, 400 days of queue history (thousands of entries); public version index of about 25 MB handled on disk, not in memory. About 35 Java classes, 5 page groups (catalog, requests, sites, queue/history, settings), 1 new permission

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates and there can be no violations. This was also recorded in the spec. Filling it in is a separate step (`/speckit-constitution`) and was not done here.

In its absence the plan is held to the repository's own rules (`CONTRIBUTING.md`, build configuration) and to the spec's invariant. These are the working gates:

| Gate | Source | Pre-research | Post-design |
|---|---|---|---|
| Use the repository's languages, frameworks and layout; no new third-party dependency without need | User instruction, `pom.xml`, `package.json` | PASS | PASS (none added) |
| Existing plugin management unchanged | FR-006, FR-016, SC-011 | PASS | PASS (private sites kept out of the update center; no edits to `PluginManager` behaviour; regression tests listed) |
| Plugins/Install is less than Overall/Administer | Spec overview, SC-004 | PASS | PASS (source and policy changes need an administrator or two approvers; every endpoint checked server-side; see [contracts/http-endpoints.md](./contracts/http-endpoints.md)) |
| No secret in any output | FR-012, SC-009 | PASS | PASS (single redactor, wrapped connections, write-only token field) |
| Server-side fetches of user-supplied addresses are restricted | FR-023 | PASS | PASS with a documented residual risk (DNS rebinding, research R10) to be reviewed by the security team |
| New code is tested at unit and controller level; formatting and lint pass | `CONTRIBUTING.md` | PASS | PASS (research R14, [quickstart.md](./quickstart.md)) |
| All user-visible text localisable; pages accessible | FR-049, FR-050 | PASS | PASS (message bundles; keyboard alternative for reordering) |

No unresolved `NEEDS CLARIFICATION` remains; all were decided in [research.md](./research.md). Result: **gates pass**; nothing to record under Complexity Tracking.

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
│   └── audit-log.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugincatalog/
├── PluginCatalog.java                 # RootAction "plugin-catalog"; permission group "Plugins" and INSTALL; entries; entry actions
├── PluginCatalogConfiguration.java    # GlobalConfiguration (Security): on/off, window schedule, allowed internal hosts; first-enable seeding
├── CatalogEntry.java, VersionPolicy.java, SourceRef.java
├── VersionResolver.java               # policy + source + warnings -> version / refusal reason
├── DependencyResolver.java            # FR-036 dependency sourcing and automatic entries
├── SiteVersionIndex.java              # verified plugin-versions.json per site, read on demand
├── PrivateUpdateSite.java             # UpdateSite subclass: pinned-certificate validator, token-aware connect, no stale data on failure
├── PinnedCertificateSignatureValidator.java
├── TokenConnection.java               # delegating HttpURLConnection: host-bound token, manual redirects, sanitised errors
├── CatalogSites.java                  # /plugin-catalog/sites: register, edit, delete, move, test, convert
├── PluginRequest.java, RequestEvent.java, LinkPreview.java
├── CatalogRequests.java               # /plugin-catalog/requests: file, edit, approve, reject, export, search
├── LinkFetcher.java, AddressPolicy.java, LinkPreviewService.java, LinkUpdateSite.java
├── PluginFileInspector.java           # bounded manifest read + SHA-256; update-site file recognition
├── QueueEntry.java, WindowRun.java
├── CatalogQueue.java                  # /plugin-catalog/queue and /history, exported API, retention
├── MaintenanceWindow.java             # single-flight run: refresh, resolve, install/rollback via UpdateCenter jobs, safe restart
├── MaintenanceWindowTrigger.java      # PeriodicWork evaluating the schedule
├── RestartRequester.java              # seam around Jenkins.safeRestart
├── CatalogAudit.java                  # audit logger + file handler
├── Redactor.java
└── package-info.java

core/src/main/resources/jenkins/plugincatalog/
├── Messages.properties
├── PluginCatalog/                     # index.jelly, newEntry.jelly, sidepanel/tabs, *.properties
├── PluginCatalogConfiguration/        # config.jelly, help-*.html
├── CatalogEntry/                      # configure.jelly, rollback dialog
├── CatalogSites/, PrivateUpdateSite/  # index.jelly, new.jelly, configure.jelly
├── CatalogRequests/, PluginRequest/   # index.jelly, new.jelly, index (detail).jelly
└── CatalogQueue/                      # index.jelly, history.jelly

core/src/main/java/hudson/model/UpdateCenter.java   # only if needed: widen visibility of verifyChecksums for the new package (no behaviour change)

src/main/js/pages/plugin-catalog/      # index.js (request search, preview polling, site reorder with keyboard buttons, confirmations)
src/main/scss/pages/_plugin-catalog.scss
webpack.config.js                      # new entry "pages/plugin-catalog"

core/src/test/java/jenkins/plugincatalog/   # unit tests: VersionResolver, AddressPolicy, Redactor, PluginRequest state machine,
                                            # PluginFileInspector, schedule evaluation, audit line format
test/src/test/java/jenkins/plugincatalog/   # controller tests: permissions matrix, seeding, request flow, window + install,
                                            # private-site isolation and signature, token secrecy, link preview, rollback/hold,
                                            # retention, unchanged PluginManager; signed-update-site test helper
test/src/test/resources/jenkins/plugincatalog/   # small test plugin files and metadata templates
src/test/js/plugin-catalog.test.js     # Vitest test for the reorder helper
```

**Structure Decision**: The feature is added to the existing modules rather than as a new module: Java and Jelly in `core` under the new package `jenkins.plugincatalog`, frontend sources in the root `src/main/js` and `src/main/scss` trees bundled by the existing webpack build, unit tests in `core/src/test` and controller tests in `test/src/test`, which is how plugin management itself (`hudson.PluginManager`, `hudson.model.UpdateCenter`) is organised. Existing classes are reused, not modified, apart from a possible visibility change with no behavioural effect.

## Design overview

Details and alternatives are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/).

### Components and responsibilities

| Area | Component | Key behaviour | Requirements |
|---|---|---|---|
| Access | `PluginCatalog.INSTALL`, explicit checks in every `doXxx` | New group "Plugins"; implied only by Overall/Administer; anonymous refused for state changes | FR-006 to FR-009 |
| Settings | `PluginCatalogConfiguration` | Off by default; seeding on first enable only; schedule validated with `CronTabList` | FR-001, FR-002, FR-034 |
| Catalog | `PluginCatalog`, `CatalogEntry` | Administrator-only entry management; removal cancels queued actions, never uninstalls | FR-003 to FR-005 |
| Sites | `PrivateUpdateSite`, `CatalogSites` | Own list, own certificate, write-only token, owner/administrator edit, order for proposals only | FR-010 to FR-019 |
| Requests | `PluginRequest`, `CatalogRequests` | State machine, approvals cleared on content edits, rights re-checked at approval, export | FR-020, FR-025 to FR-032 |
| Links | `LinkFetcher`, `AddressPolicy`, `LinkPreviewService` | Only path to user-supplied addresses; fingerprint pinning | FR-021 to FR-024, FR-029, FR-031 |
| Resolution | `VersionResolver`, `DependencyResolver`, `SiteVersionIndex` | Policy, source, warnings, rollback hold, dependency sourcing | FR-004, FR-014, FR-035, FR-036, FR-038, FR-042 |
| Execution | `MaintenanceWindow`, `MaintenanceWindowTrigger`, `RestartRequester` | Single-flight; per-action failure isolation; restart only if something was installed | FR-033 to FR-035, FR-037, FR-039 to FR-041 |
| Records | `CatalogQueue`, `CatalogAudit`, `Redactor` | Queue page and API with identical data; 400-day retention; audit file | FR-043 to FR-047, FR-012 |
| Pages | Jelly views, `pages/plugin-catalog` bundle | Plugin-manager look, keyboard reordering, message bundles | FR-049, FR-050 |

### Decisions taken here beyond the spec

These fill gaps the spec leaves to planning. Items 1 to 4 are flagged for confirmation in [research.md](./research.md).

1. Automatically created dependency entries get policy *Latest patch* with the installed version as baseline.
2. The internal-address allow-list covers internal network ranges only; loopback, link-local and the controller itself are always refused.
3. Request history export is a plain-text attachment.
4. The token travels as a query parameter (as FR-010 implies), only to the site's own HTTPS host; redirects are followed manually.
5. A site without a signed version index offers only its newest release; pins to older releases and choice of rollback targets need the index.
6. A kept backup is restored only if its SHA-256 is known from catalog history or the source's version index; otherwise the Steward picks a listed older version.
7. A *Queued* action can be cancelled by the Steward who queued it or by an administrator (FR-046 mentions cancellation without naming who).
8. At most one queued action per plugin and action type; previews run at most two at a time and one per user.
9. Administrators and owners reorder private sites; sites already configured in the update center keep their order there and always follow the private sites.
10. While the catalog is off, catalog actions answer `409` and the side-panel link is hidden for users without Overall/Administer or Overall/SystemRead.

### Risks

| Risk | Mitigation |
|---|---|
| A private site influences the existing screens through a missed call site | Private sites are never in `UpdateCenter.getSites()`; controller test asserts available/updates lists and API are identical before and after registering a site |
| Token leaks through exception text from the existing download code or the JDK | `TokenConnection` hides the real address and sanitises errors; `Redactor` on all outputs; test greps pages, API, logs and export for the token after success and failure paths |
| Server-side request forgery through link previews, including redirects and DNS rebinding | `AddressPolicy` on every hop, manual redirects, no credentials sent; rebinding mitigation and its limit documented for security review (research R10) |
| 25 MB public version index | Stored on disk, verified once per refresh, read per plugin; refresh only at windows and daily |
| Safe restart unsupported on some installations | `RestartRequester` records "restart required" and pages show it; behaviour otherwise as today |
| Window crashes or controller stops mid-run | Start-up reconciliation of *Running* entries against installed versions |
| Concurrent approvals or edits | One lock per request; approval validity recomputed inside the lock |

### Suggested build order (input for `/speckit-tasks`)

1. Foundation: package, permission, settings, persistence, audit logger, redactor, root action shell and side-panel link.
2. US1: entries and seeding, queue, resolver for existing sites, window with **Apply now**, schedule trigger, safe restart, queue page and API.
3. US2: requests, approvals, request pages, export.
4. US3: automatic upgrades, version index, warning skips.
5. US4: private sites (certificate, token, order, test, convert), source switching.
6. US6: rollback and hold.
7. US5: link fetcher, preview, link-sourced installs.
8. US7 and polish: auditor read-only pass, history retention, accessibility review, regression suite for existing plugin management.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations: the constitution defines no principles yet, and the working gates above all pass.
