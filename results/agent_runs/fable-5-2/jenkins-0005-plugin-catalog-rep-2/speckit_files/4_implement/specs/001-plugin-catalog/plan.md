# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a curated plugin catalog to Jenkins core: a new **Plugins/Install** permission for Plugin Stewards, catalog entries with version policies, private update sites with per-site signing certificates, a two-approval request flow (including requests from a source URL with a preview), a queue applied at maintenance windows followed by a safe restart, rollback, and an audit trail.

Technical approach, from [research.md](./research.md):

- A new core package `jenkins.plugincatalog`, exposed as a `RootAction` at `/plugin-catalog/` and a security-category `GlobalConfiguration` for the on/off switch and window.
- Private sites extend `UpdateSite` but are kept **out of** `UpdateCenter.sites`, so the Plugin Manager, the CLI and dependency resolution for administrators see exactly what they see today. Each private site validates metadata against its own certificate only.
- All outbound traffic goes through two purpose-built clients: one that confines a site's token to that site's HTTPS host and never lets a tokenised URL reach stock code or logs, and one for source URLs that pins the connection to an address it has vetted and re-vets every redirect.
- A single-flight `MaintenanceRunner` refreshes sites, resolves versions with a pure `VersionPolicyResolver`, plans dependencies, downloads and verifies into a staging directory, and hands verified local files to the existing `UpdateCenter.InstallationJob` machinery for the final swap, then calls the existing `Jenkins.safeRestart`.
- State is stored in XStream files under `$JENKINS_HOME`, audit records as JSON lines.

## Technical Context

**Language/Version**: Java 21 (the repository builds with JDK 21 or 25); Jelly views; JavaScript (ES modules bundled by webpack) and SCSS for page behaviour and styling

**Primary Dependencies**: Jenkins core itself — Stapler (routing, `@POST`, `Api`/`@Exported`), XStream via `XmlFile`, `hudson.model.UpdateSite` / `UpdateCenter` / `PluginManager`, `jenkins.util.JSONSignatureValidator`, `hudson.ProxyConfiguration`, `hudson.scheduler.CronTabList`, `hudson.util.Secret`, `hudson.security.Permission`, `net.sf.json`. No new third-party libraries.

**Storage**: Files under `$JENKINS_HOME` (XStream XML for configuration, requests, queue and history; an append-only JSON-lines audit log in `logs/`). See [data-model.md](./data-model.md).

**Testing**: JUnit 5; `@WithJenkins`/`JenkinsRule` and `JenkinsSessionExtension` from jenkins-test-harness in the `test` module; plain JUnit 5 in `core/src/test`; Vitest for any front-end logic; `spotless`, Checkstyle, SpotBugs, ESLint/Prettier/Stylelint as already configured.

**Target Platform**: Jenkins controller (any OS/servlet container core supports); modern browsers as supported by core

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `war`, `test`) with a webpack front end

**Performance Goals**: A window with 40 queued actions completes, downloads and safe restart included, in under 15 minutes (SC-006); a source-URL preview answers or times out within 20 seconds (SC-007); catalog pages render from in-memory state without network calls

**Constraints**: Preview reads at most 5 MB and shows at most 2 KB of an unrecognised response; history kept 400 days; one run at a time; tokens never displayed, exported or logged; controller proxy settings honoured; no change to any existing Plugin Manager capability; WCAG 2.1 AA; core's CSP-compatible views (no inline scripts)

**Scale/Scope**: Controllers with hundreds of installed plugins, tens of private sites, thousands of requests over the retention period; about 25 new Java classes, 6 pages, 1 new permission, roughly 30 endpoints ([contracts/http-endpoints.md](./contracts/http-endpoints.md))

No item is left as NEEDS CLARIFICATION. Points that could not be verified offline are listed with fallbacks in [research.md](./research.md#open-items-to-verify-during-implementation).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so there are no constitutional gates to pass or fail. Rather than invent a constitution, this plan was checked against the rules the repository and the spec already impose. These are working gates for this feature, not project governance.

| # | Gate | Source | Before research | After design |
|---|------|--------|:-:|:-:|
| G1 | Existing languages, frameworks, layout and conventions; no new third-party dependency | user instruction, `CONTRIBUTING.md` | PASS | PASS |
| G2 | No existing Plugin Manager capability removed or altered; Stewards gain no access to it | FR-007, FR-023 | PASS | PASS — private sites are not in `UpdateCenter.sites` (research R2) |
| G3 | Every action enforces its permission in the handler, for pages and API alike | FR-009, FR-010 | PASS | PASS — [contracts/permissions.md](./contracts/permissions.md) |
| G4 | Nothing is installed without an administrator-made entry or two distinct approvals of the exact content | SC-003, SC-009 | PASS | PASS — research R13, R8 |
| G5 | Tokens never leave the site's HTTPS host and never appear in any output | FR-020, FR-021, SC-009 | PASS | PASS — research R4 |
| G6 | Source-URL fetching cannot reach the controller or unapproved internal destinations | FR-035, SC-010 | PASS | PASS with one recorded limit (proxied fetches, research O3) |
| G7 | No version with an active security warning is installed by any path | FR-042, SC-004 | PASS | PASS — research R9, R10, R12 |
| G8 | New behaviour is covered by automated tests, security properties included | `CONTRIBUTING.md`, SC-009/010 | PASS | PASS — research R20 |
| G9 | Code passes spotless, Checkstyle, SpotBugs and front-end lint | repository build | PASS | PASS (to be shown by the build) |

No gate is violated, so Complexity Tracking has no entries. The one qualified result (G6) is a limit of going through a proxy, not a design choice that could be simplified away; it is listed for the product manager in research O3.

**Carried over from the spec**: its checklist notes that several refinements of the PRD (approvals cleared on content edits, entries bound to their source, token redaction, restricted source-URL fetching, checksum-bound URL installs) still await the product manager's confirmation. Nobody was available; the plan implements the spec as written (research O4).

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
│   ├── permissions.md
│   └── audit-log.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugincatalog/
├── PluginCatalog.java                 # RootAction "/plugin-catalog", permission group + Plugins/Install, entry actions, Apply now
├── PluginCatalogConfiguration.java    # GlobalConfiguration (Security): enabled, window, allowed hosts, entries, sites, order
├── CatalogEntry.java                  # entry, VersionPolicy, EntrySource
├── CatalogSites.java                  # "/plugin-catalog/sites": list, register, edit, move, confirm, convert, test connection
├── PrivateUpdateSite.java             # extends hudson.model.UpdateSite; per-site trust anchor, token, owner, pending change
├── SiteSignatureValidator.java        # JSONSignatureValidator limited to one certificate
├── VersionListing.java                # validated plugin-versions data for a site
├── CatalogRequests.java               # "/plugin-catalog/requests": list, file
├── PluginRequest.java                 # request model + page: edit, approve, reject, export; history, approvals
├── SourceUrlPreview.java              # preview states and parsed/error content
├── PreviewService.java                # fetch + classify (plugin file / site metadata / other), rate limits
├── CatalogQueue.java                  # "/plugin-catalog/queue" + exported bean for /api/json
├── CatalogHistory.java                # "/plugin-catalog/history", 400-day retention
├── QueueEntry.java                    # action model and statuses
├── MaintenanceRunner.java             # single-flight run: refresh, resolve, plan, download, verify, install, restart
├── MaintenanceWindowTrigger.java      # PeriodicWork evaluating the cron schedule each minute
├── VersionPolicyResolver.java         # pure policy resolution
├── DependencyPlanner.java             # dependency sources and pin/warning/core checks
├── SecurityWarnings.java              # active-warning lookup across sites
├── CatalogInstallationJob.java        # UpdateCenter.InstallationJob over a verified staged file
├── RollbackSupport.java               # retained-backup validation and rollback execution
├── CatalogStartupReconciler.java      # RUNNING → QUEUED, RESTART_PENDING → INSTALLED/FAILED after restart
├── http/
│   ├── CatalogHttpClient.java         # site profile: proxy, manual redirects, token confinement
│   ├── SourceUrlFetcher.java          # source-URL profile: vetted, pinned connection, deadline and size caps
│   ├── DestinationGuard.java          # address and scheme rules, allow-list
│   └── RedactedUrl.java               # the only URL form that is stored, shown or logged
└── audit/
    └── CatalogAudit.java              # JSON-lines records to logger + logs/plugin-catalog-audit.log

core/src/main/resources/jenkins/plugincatalog/
├── Messages.properties
├── PluginCatalog/                     # index.jelly, sidepanel/tabs, entry forms
├── PluginCatalogConfiguration/        # config.jelly, help-*.html
├── CatalogSites/                      # index.jelly, new.jelly, configure.jelly
├── CatalogRequests/                   # index.jelly, new.jelly
├── PluginRequest/                     # index.jelly (detail, preview, history)
├── CatalogQueue/                      # index.jelly
└── CatalogHistory/                    # index.jelly

core/src/main/java/hudson/model/UpdateSite.java      # only if a small visibility change is needed for reuse (none expected)
core/src/main/java/hudson/model/UpdateCenter.java    # same; InstallationJob is already subclassable

src/main/js/pages/plugin-catalog/      # request-form search, confirm dialogs, optional drag-to-reorder
src/main/scss/pages/_plugin-catalog.scss
webpack.config.js                      # new "pages/plugin-catalog" entry

core/src/test/java/jenkins/plugincatalog/            # unit tests: resolver, planner, guard, redaction, audit encoding, HTTP parsing
test/src/test/java/jenkins/plugincatalog/            # JenkinsRule tests per user story + *SecurityTest suites
test/src/test/resources/jenkins/plugincatalog/       # signed fixture sites, test certificates, sample plugins
```

**Structure Decision**: The feature is added to the existing modules rather than as a new module: production code in `core` under the new package `jenkins.plugincatalog` (with `http` and `audit` sub-packages for the two cross-cutting concerns that must have a single implementation), views beside it under `core/src/main/resources`, page script and styles in the root front-end tree registered in `webpack.config.js`, unit tests in `core/src/test`, and controller-level tests in the `test` module, which is where core's `JenkinsRule` tests live. Existing classes are reused through their public and protected extension points (`UpdateSite.getJsonSignatureValidator`, `UpdateSite.updateData`, `UpdateCenter.InstallationJob`, `UpdateCenter.addJob`, `Jenkins.safeRestart`); no behaviour of `PluginManager` or `UpdateCenter` is changed.

## Design notes for task generation

Order of work that keeps each user story independently testable:

1. **Foundation** (blocks everything): permission and group; configuration with on/off and bootstrap; `PluginCatalog` root action with the off-means-404 rule; persistence; `CatalogAudit`; `RedactedUrl`.
2. **US1**: entries and administrator editing; queue model; `VersionPolicyResolver`; `SecurityWarnings`; `DependencyPlanner`; staging download and verification for `UpdateCenter` sites; `CatalogInstallationJob`; `MaintenanceRunner` with **Apply now**; startup reconciliation.
3. **US2**: requests, revisions, approvals, rejection, export; approval-to-entry-and-queue transition.
4. **US3**: `MaintenanceWindowTrigger`; automatic upgrades; safe restart; single-flight.
5. **US4**: queue page and API, history with retention, read-only access for auditors.
6. **US5**: `PrivateUpdateSite`, `SiteSignatureValidator`, `CatalogHttpClient` with token confinement, Sites page, pending-change confirmation, conversion, version listing.
7. **US6**: `DestinationGuard`, `SourceUrlFetcher`, `PreviewService`, preview states on the request page, checksum-bound install.
8. **US7**: retained-backup validation, rollback and **Roll back now**, rollback hold.
9. **Cross-cutting**: accessibility pass, security test suites for SC-009/SC-010, performance check for SC-006, verification of research items O1 and O2.

Points a reviewer should look at first, because a mistake there is a security defect rather than a bug: research R2 (site isolation), R3 (per-site trust), R4 (token confinement), R5 (source-URL fetching), R13 (approval binding to content), R16 (handler-level checks and non-navigable domain objects).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution defines no principles, and none of the working gates above is violated.
