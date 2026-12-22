# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog-requests` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a curated **plugin catalog** to Jenkins core. Anyone with Overall/Read can request a plugin, either from a registered update site or from a vendor URL with a safe preview. The plugin is installed at the next maintenance window after two independent approvals by **Plugins/Install** holders (a new permission implied by Overall/Administer). Stewards can install, upgrade and roll back catalog entries. Entries with *Latest patch*/*Latest* policies are kept patched automatically. Versions with active security warnings are never installed. Stewards can register **private update sites** whose metadata must be signed by a site-specific pinned certificate, and whose access token never leaves the site's own origin or appears anywhere visible.

Technical approach (details in [research.md](./research.md)):
- New package `jenkins.plugins.catalog` in `core`.
- A `RootAction` at `/pluginCatalog/` for Overall/Read users. A `GlobalConfiguration` in the Security category holds the administrator settings.
- XStream/`XmlFile` persistence under `JENKINS_HOME`.
- `PrivateUpdateSite extends UpdateSite`, with a pinned-certificate `JSONSignatureValidator` and same-origin token transport.
- A cron-driven `PeriodicWork` runs a single-threaded window. The window resolves versions per policy and binding, gates on security warnings, plans dependencies, and installs through the existing `UpdateCenter.InstallationJob`/`PluginDowngradeJob` with checksum verification, followed by `safeRestart`.
- A hardened, SSRF-safe fetcher (manual redirects, destination policy, 20 s / 5 MB limits) produces source-URL previews.
- A dedicated JSON-lines audit log.

Only two small additive hooks touch existing classes: URL redaction in `UpdateSite`/`UpdateCenter`. The Plugin Manager is otherwise unchanged.

## Technical Context

**Language/Version**: Java 21 bytecode, built and tested with JDK 21/25 (as in `CONTRIBUTING.md`). JavaScript (ES modules), built by webpack/Babel per the repository's `package.json`. Jelly/Stapler views.

**Primary Dependencies**: Jenkins core APIs already present:
- `hudson.model.UpdateCenter` / `UpdateSite` / `DownloadService`
- `jenkins.util.JSONSignatureValidator`
- `hudson.PluginManager` / `PluginWrapper`
- `hudson.scheduler.CronTabList`
- `hudson.model.PeriodicWork` / `AsyncPeriodicWork`
- `hudson.security.Permission` / `PermissionGroup` / `ACL`
- `hudson.util.Secret`, `hudson.XmlFile` / XStream2
- `hudson.ProxyConfiguration` (JDK `HttpClient`)
- `jenkins.model.GlobalConfiguration`
- Stapler (`@ExportedBean`, `@POST`)

Frontend uses the existing Jenkins design-library components. **No new third-party dependencies.**

**Storage**: Files in `JENKINS_HOME` (XStream XML via `XmlFile`). Private sites live in the existing `hudson.model.UpdateCenter.xml`. The audit log is `logs/plugin-catalog/audit.<n>.log`. See [contracts/persistence.md](./contracts/persistence.md).

**Testing**:
- JUnit 5 unit tests in `core/src/test/java`.
- JUnit 5 `JenkinsRule`/`@WithJenkins`, `JenkinsSessionExtension` and `MockAuthorizationStrategy` integration tests in `test/src/test/java`, against an in-test Jetty-served signed update site.
- Vitest for the frontend.
- Spotless, SpotBugs (Max/Medium), checkstyle, the access-modifier checker and ESLint/stylelint, as in the existing build.

**Target Platform**: The Jenkins controller (Linux/Windows/macOS JVM, servlet container via Winstone/Jetty), served as part of `jenkins.war`.

**Project Type**: Web application feature inside an existing monolithic Java server (Jenkins core). The backend is in the `core` module, integration tests in the `test` module, and the frontend bundle in `src/main/js` → `war`.

**Performance Goals**:
- A window with 40 queued actions completes downloads and initiates the safe restart in under 15 minutes (SC-005).
- Source-URL previews return in at most 20 s (SC-006).
- Catalog pages render in under 1 s with 500 entries and 5,000 requests (in-memory index; request files loaded lazily).

**Constraints**:
- Off by default. No behaviour change to Plugin Manager or update center for existing users (FR-034).
- Tokens never displayed or logged, and only sent to the site's own origin (FR-011).
- SSRF limits on source URLs: public destinations only, 5 redirects, 20 s, 5 MB (FR-015).
- Never install a warned version (FR-024).
- One window at a time (FR-026).
- WCAG 2.1 AA, escape all content (FR-036).
- Approvals are bound to the request revision (FR-017/FR-018).

**Scale/Scope**:
- Controllers with about 100–400 installed plugins (US3 uses 120), a handful of private sites, tens of requests per month (Arcadia baseline ~45/month), and queue history of up to 400 days.
- 8 user stories, 36 functional requirements.
- Roughly 35 new Java classes, about 20 Jelly views, 1 JS entry, and 2 small hooks in existing classes.

All Technical Context items are resolved. The unknowns that came up during planning (multi-version resolution, signature pinning, token redaction, SSRF, scheduling, the spec inconsistency in US4-AS4) are settled in [research.md](./research.md) R1–R19.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: no principles have been ratified, so it defines no project-specific gates. Decision: the gates below come from the repository's own binding conventions (`CONTRIBUTING.md`, the core build's enforced checks, and Jenkins core security practice) and from the spec's non-negotiable requirements. Running `/speckit-constitution` later would replace them.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | **Use the existing stack and structure**: Java/Jelly/Stapler in `core`, tests in `test`, frontend in `src/main/js`; no new third-party dependencies (repository conventions) | PASS | PASS: new package `jenkins.plugins.catalog` plus Jelly views and one webpack entry. No new dependencies (R1, R16). |
| G2 | **Backward compatibility**: off by default; Plugin Manager and update center behaviour unchanged; public API additions only, with `@Restricted(NoExternalUse)` for internal hooks (core API policy, access-modifier checker) | PASS | PASS: two internal hooks (`UpdateSite.redactForDisplay`, its use in `UpdateCenterConfiguration.getSourceUrl`). Behaviour is unchanged for existing sites (default redaction only strips userinfo from display strings). |
| G3 | **Security by default**: permission checks before side effects, POST + CSRF for mutations, escape-by-default Jelly, `Secret` for credentials, no SSRF, no secret in logs or APIs (Jenkins security practice; FR-011/FR-015/FR-036) | PASS | PASS: [contracts/http-endpoints.md](./contracts/http-endpoints.md) conventions; R6 (token), R12 (SSRF), R5 (pinned trust), R10 (warnings), R14 (two-person rule). |
| G4 | **Tested**: unit tests and `JenkinsRule` functional tests for each user story; static analysis (Spotless, SpotBugs, checkstyle, ESLint) clean (`CONTRIBUTING.md`) | PASS | PASS: the test matrix in [quickstart.md](./quickstart.md) maps every user story and SC-007 to test classes (R19). |
| G5 | **Localisation and accessibility**: strings in `Messages.properties` and view `.properties`; WCAG 2.1 AA (repository convention, FR-036) | PASS | PASS (R16). |
| G6 | **Persistence via XStream/XmlFile** under `JENKINS_HOME`, JCasC-friendly (repository convention, spec assumption) | PASS | PASS ([contracts/persistence.md](./contracts/persistence.md)). |
| G7 | **No unresolved clarifications** (Spec Kit rule) | PASS (none in spec) | PASS: all resolved in research.md. One spec inconsistency (US4-AS4 vs FR-002) was resolved in favour of FR-002 and recorded in R8 for `/speckit-analyze`. |

No gate violations, so nothing needs to be justified in Complexity Tracking. That section lists only accepted residual risks.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-endpoints.md
│   ├── remote-api.md
│   ├── audit-log.md
│   ├── persistence.md
│   └── private-site-metadata.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                 # @Extension RootAction /pluginCatalog/, PERMISSIONS group + INSTALL permission (FR-033/035)
├── PluginCatalogLink.java             # ManagementLink (CONFIGURATION, SYSTEM_READ) pointing to /pluginCatalog/
├── PluginCatalogConfiguration.java    # GlobalConfiguration (Security): enabled, seeded, window, hideLatest, allow-list, nextRequestId
├── CatalogService.java                # Façade: enable/seed, entry CRUD, applyApprovedRequest, enqueue, permission helpers
├── CatalogEntry.java                  # Entry model (+ EntriesPage Stapler object)
├── CatalogStore.java                  # plugin-catalog/entries.xml
├── VersionPolicy.java                 # PINNED / LATEST_PATCH / LATEST + line-key logic (R8)
├── requests/
│   ├── PluginRequest.java             # Model + state machine (R14), @ExportedBean
│   ├── RequestStore.java              # plugin-catalog/requests/<id>.xml, per-request locks
│   ├── RequestsPage.java              # /pluginCatalog/requests/ (create, search, versions)
│   ├── Approval.java, Rejection.java, RequestEvent.java, ResolutionSnapshot.java
│   └── HistoryExport.java             # history.json + printable view (FR-020)
├── fetch/
│   ├── SourceUrlFetcher.java          # HttpClient, manual redirects, 20 s / 5 MB (R12)
│   ├── DestinationPolicy.java         # non-public address classification + allow-list
│   ├── ArtifactInspector.java         # .hpi/.jpi manifest + SHA-256
│   └── RequestPreview.java
├── sites/
│   ├── PrivateUpdateSite.java         # extends UpdateSite: pinned validator, token transport, redaction (R5/R6)
│   ├── PinnedCertificateSignatureValidator.java  # extends JSONSignatureValidator (loadTrustAnchors)
│   ├── SourceUrlSite.java             # transient UpdateSite for source-URL installs
│   ├── SitesPage.java                 # /pluginCatalog/sites/ (create/edit/delete/move/reorder/test/convert)
│   └── SiteOrder.java
├── install/
│   ├── InstallQueue.java              # plugin-catalog/queue.xml, @ExportedBean (FR-028/029)
│   ├── QueueAction.java               # @ExportedBean, status machine
│   ├── MaintenanceWindowTrigger.java  # PeriodicWork, CronTabList check (R9)
│   ├── WindowRun.java                 # single-threaded window execution + safeRestart
│   ├── CatalogVersionIndex.java       # update-center.json + plugin-versions.json (R7)
│   ├── VersionResolver.java           # policy + binding + core compatibility
│   ├── DependencyPlanner.java         # binding rules, downgrade conflicts (R11)
│   ├── SecurityWarningGate.java       # R10
│   └── CatalogHousekeeping.java       # AsyncPeriodicWork, 400-day purge (FR-030)
└── audit/
    ├── CatalogAuditLog.java           # logger + rotating file (R13)
    └── AuditEvent.java

core/src/main/java/hudson/model/UpdateSite.java      # + @Restricted(NoExternalUse) redactForDisplay(URL)
core/src/main/java/hudson/model/UpdateCenter.java    # getSourceUrl(...) uses site.redactForDisplay

core/src/main/resources/jenkins/plugins/catalog/
├── Messages.properties                              # permission title/description, statuses, errors
├── PluginCatalog/index.jelly (+ .properties)        # tabs: Catalog | Requests | Sites | Queue | History
├── PluginCatalogConfiguration/config.jelly          # Security page section
├── CatalogEntry/…, requests/RequestsPage/{index,new}.jelly, requests/PluginRequest/{index,history}.jelly
├── sites/SitesPage/index.jelly, sites/PrivateUpdateSite/configure.jelly
└── install/InstallQueue/{index,history}.jelly

src/main/js/pages/plugin-catalog/index.js            # search, version picker, preview state (webpack entry "pages/plugin-catalog")
src/main/scss/pages/_plugin-catalog.scss             # minimal styles reusing existing tokens (if needed)
webpack.config.js                                    # + entry "pages/plugin-catalog"

core/src/test/java/jenkins/plugins/catalog/          # unit tests (VersionPolicyTest, DestinationPolicyTest, ArtifactInspectorTest,
                                                     #   RedactionTest, PluginRequestApprovalTest, AuditLineTest)
test/src/test/java/jenkins/plugins/catalog/          # integration tests listed in quickstart.md
test/src/test/resources/jenkins/plugins/catalog/     # fixture metadata templates (signed in-test), small test .hpi files
src/main/js/pages/plugin-catalog/*.test.js           # Vitest
```

**Structure Decision**: Use the existing Jenkins core multi-module layout. Backend code and views go in `core`, functional tests in `test`, and frontend sources in `src/main/js`, bundled into `war`. All new code is isolated in `jenkins.plugins.catalog` (next to the existing `jenkins.plugins.DetachedPluginsUtil`). Existing classes get only the two redaction hooks.

## Phase 0: Research (complete)

See [research.md](./research.md). The decisions with the largest impact are:

| Topic | Decision |
|---|---|
| R1 Location | In core, new package, minimal hooks |
| R2 Permission | `PluginCatalog.INSTALL` in a new "Plugins" group, implied by `ADMINISTER`, independent of `MANAGE` |
| R3 UI | `RootAction /pluginCatalog/` for Read users. Admin settings in Security `GlobalConfiguration` |
| R5 Signatures | `PrivateUpdateSite` pins its registered certificate as the only trust anchor |
| R6 Tokens | `Secret` storage, same-origin-only query parameter, manual redirects, display redaction hook |
| R7 Versions | `plugin-versions.json` index (signed for private sites) to support *Latest patch*, pinning and rollback |
| R8 Policy | Line key = first two numeric components. **US4-AS4 vs FR-002 conflict resolved in favour of FR-002** |
| R9 Window | `CronTabList` + `PeriodicWork`, single-thread executor, existing install jobs, `safeRestart` |
| R10 Warnings | Block every warned version, including admin-suppressed warnings |
| R12 SSRF | DNS check at every hop, allow-list, 20 s / 5 MB, checksum re-verified at install |
| R14 Approvals | Revision-bound approvals, permission re-checked at the second approval, per-request lock |

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, validation, request and queue-action state machines.
- [contracts/http-endpoints.md](./contracts/http-endpoints.md): every URL, method and permission (FR-034 matrix).
- [contracts/remote-api.md](./contracts/remote-api.md): queue API and history export JSON schemas.
- [contracts/audit-log.md](./contracts/audit-log.md): audit sinks, line format, event catalogue (FR-031).
- [contracts/persistence.md](./contracts/persistence.md): on-disk files and invariants.
- [contracts/private-site-metadata.md](./contracts/private-site-metadata.md): what private repositories must publish.
- [quickstart.md](./quickstart.md): build, test matrix per user story, manual end-to-end scenario.

### Implementation order (input for `/speckit-tasks`)

1. **Foundation**: permission, configuration, store classes, audit log, `RootAction` shell, enable and seed (US3).
2. **Resolution core**: `CatalogVersionIndex`, `VersionPolicy`/`VersionResolver`, `SecurityWarningGate`, `DependencyPlanner` (unit-tested in isolation).
3. **Queue and window**: `InstallQueue`, `QueueAction`, `MaintenanceWindowTrigger`, `WindowRun`, Apply now (US1-AS4/AS6, US2).
4. **Requests**: model and state machine, pages, approvals, edits, export (US1, US6).
5. **Private sites**: `PrivateUpdateSite`, validator, token transport, redaction hooks, Sites page, conversion (US4).
6. **Source URLs**: fetcher, destination policy, inspector, `SourceUrlSite` install path (US5).
7. **Rollback** (US7). **Queue/history UI, API parity, housekeeping, SystemRead pass** (US8).
8. **Hardening**: `TokenLeakTest` canary sweep, accessibility review, localisation keys, Spotless/SpotBugs.

## Complexity Tracking

No constitution or gate violations. The following **accepted residual risks** are recorded for reviewers:

| Item | Why accepted | Simpler / stricter alternative rejected because |
|---|---|---|
| An unsigned `plugin-versions.json` is accepted for the Jenkins project site (HTTPS, same origin, per-version SHA-256 required) (R7) | It is needed for *Latest patch*, pinned older versions and rollback against the real default site. Private sites must sign theirs. | Requiring a signature would make US2/US7 unusable against today's default site. Using only the latest version cannot meet US2-AS1. |
| SSRF DNS-rebinding window between the check and the connection, and proxy-side resolution (R12) | Mitigated by checking every hop, the JVM's positive DNS cache (validated address reused), and no response content for refused fetches. | Pinning connections to a resolved IP needs a custom socket layer not available through `ProxyConfiguration`'s `HttpClient`. |
| Admin-suppressed security warnings still block catalog installs (R10) | Required for SC-004 (zero warned versions through the catalog). Administrators keep the Plugin Manager. | Honouring suppressions would let a display preference widen delegated install rights. |
