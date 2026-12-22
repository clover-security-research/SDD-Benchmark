# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog-requests` | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an opt-in **Plugin Catalog** to Jenkins core: an administrator-curated list of plugins with version policies
(*Pinned* / *Latest patch* / *Latest*), a new **Plugins/Install** permission (Plugin Steward), Steward-registered
**private update sites** with per-site pinned signing certificates and same-origin-only access tokens, a
**two-person request flow** for any Overall/Read user, and an **install queue** executed at cron-defined
**maintenance windows** followed by a safe restart, with a complete audit trail.

Technical approach (details in [research.md](research.md)): a new core package `jenkins.plugins.catalog` that
reuses the existing update-center machinery rather than replacing it. Private sites are `UpdateSite` subclasses
with a pinned-certificate `JSONSignatureValidator` and a token-adding `connect(URL)`, but they are **kept out of
`UpdateCenter.getSites()`** so they can never shadow plugins for the Plugin Manager or other entries (R-02). A
`CatalogResolver` binds each entry to one site and resolves dependencies only from that site or the Jenkins
project site (R-05), producing the same plan for reviewer previews and for installs. Installs go through
`UpdateCenter.InstallationJob`/`PluginDowngradeJob` (temp-file + checksum + move), the security-warnings feed gates
every path (R-08), source-URL previews use an SSRF-guarded `HttpClient` fetcher (R-09), and the window is a
`PeriodicWork` evaluating `CronTabList` with a single-run lock (R-10). UI is Jelly + a small webpack bundle;
persistence is XStream `XmlFile`s under `$JENKINS_HOME/plugin-catalog/`; audit is JSON-lines through a dedicated
JUL logger and file.

## Technical Context

**Language/Version**: Java at the core's release level (inherited from the `org.jenkins-ci:jenkins` parent POM; built with JDK 21 or 25 per `CONTRIBUTING.md`; modern features such as records and pattern matching are already used in core); Jelly views; JavaScript (ES modules, webpack) and SCSS for the page bundle.

**Primary Dependencies**: Jenkins core (`hudson.model.UpdateCenter`/`UpdateSite`, `hudson.PluginManager`/`PluginWrapper`, `jenkins.util.JSONSignatureValidator`, `hudson.ProxyConfiguration`, `hudson.scheduler.CronTabList`, `hudson.model.PeriodicWork`, `hudson.util.Secret`, `hudson.XmlFile`/XStream2, `hudson.security.Permission`/`PermissionGroup`), Stapler (`@RequirePOST`, `HttpResponses`, `@ExportedBean`), Jenkins design library (Jelly `l:`/`f:` tags). No new third-party runtime dependencies.

**Storage**: Files under `$JENKINS_HOME`: `jenkins.plugins.catalog.PluginCatalogConfiguration.xml`; `plugin-catalog/{entries.xml, sites.xml, requests/<id>.xml, queue/<id>.xml}`; site metadata cache `updates/catalog-*.json`; audit log `logs/plugin-catalog/audit.log` (R-12, R-13).

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/plugins/catalog/`; JenkinsRule integration tests (`@WithJenkins`, `MockAuthorizationStrategy`, local Jetty update sites with Bouncy Castle–generated test certificates) in `test/src/test/java/jenkins/plugins/catalog/`; restart scenarios with `JenkinsSessionExtension`; vitest for JS in `src/test/js/` (R-16).

**Target Platform**: Jenkins controller (WAR on Linux/Windows/macOS JVM, containers), modern browsers supported by Jenkins.

**Project Type**: Web application inside an existing monorepo (Jenkins core `core` module + `war` frontend bundle + `test` module).

**Performance Goals**: Source-URL preview completes or times out within 20 s (SC-009); window with 40 actions completes in < 15 min excluding build waits (SC-010); request history export < 1 min (target < 1 s, SC-006); catalog page usable with several hundred entries (client-side filter).

**Constraints**: No change in behaviour of *Manage Jenkins → Plugins* or existing update sites; catalog off by default; every write is POST + CSRF + server-side permission check; tokens never rendered/logged; preview fetch caps 5 MB preview / 200 MB plugin hash / ≤ 5 redirects / public addresses only unless allow-listed; CSP-compatible UI (no inline scripts); WCAG 2.1 AA.

**Scale/Scope**: Hundreds of catalog entries per controller, tens of requests/month, 400 days of queue history (~10⁴ entries worst case), a handful of private sites; ~8 new pages, ~40 new Java classes.

All Technical Context items are resolved; no NEEDS CLARIFICATION remains (see [research.md](research.md) R-01–R-18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only, no ratified
principles). In its absence the gates below are derived from this repository's own rules (`CONTRIBUTING.md`,
existing core conventions) and from the spec's security posture. Each gate is evaluated before research and again
after design.

| # | Gate | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | **Use existing stack & structure** — Java/Jelly/Stapler in `core`, frontend in `src/main/js` bundled by `webpack.config.js`, tests in `core`/`test`/`src/test/js`; no new runtime dependencies. | PASS | PASS | R-01, R-15, Project Structure below. |
| G2 | **Backward compatibility** — Manage Jenkins → Plugins, `UpdateCenter.getSites()` and existing custom sites unchanged; catalog off by default; new Java API `@Restricted(NoExternalUse.class)` except permission constants. | PASS | PASS | R-02 (private sites outside global list), FR-018 adopt keeps site untouched. |
| G3 | **Security: no single non-administrator can bring unreviewed code onto the controller** — two distinct non-requester approvals; second-person site approval; per-entry site binding; dependency source rule; SHA-256 pinning for source URLs; warnings gate on every path. | PASS | PASS | R-03, R-05, R-07, R-08; data-model §3–§4 transitions. |
| G4 | **Security: secrets & SSRF** — tokens as `Secret`, write-only, same-origin only, redacted everywhere; source-URL fetch limited to public HTTP(S) with caps; excerpts escaped. | PASS | PASS | R-04, R-09; contracts/http-endpoints.md rules; audit-log.md secrecy rule. |
| G5 | **Server-side authorization & CSRF on every endpoint** (FR-007, FR-009). | PASS | PASS | contracts/http-endpoints.md permission column + general rules. |
| G6 | **Test coverage** — every acceptance scenario and every permission row covered by automated tests, incl. negative/security tests; repository CI (`mvn verify`, spotless/spotbugs, `yarn lint`, vitest) must pass. | PASS | PASS | R-16, quickstart.md §1 coverage table. |
| G7 | **Observability & attribution** — audit record for every event in Story 7 sc. 4; FR-040 download log. | PASS | PASS | contracts/audit-log.md. |
| G8 | **Accessibility & i18n** — design-library components, labelled controls, strings in `.properties` / `Messages.properties`. | PASS | PASS | R-15. |
| G9 | **Simplicity** — reuse `InstallationJob`, `JSONSignatureValidator`, `CronTabList`, `safeRestart`, `XmlFile`; no new scheduler, persistence engine or signing scheme. | PASS | PASS | R-05, R-10, R-11, R-12. |

**Spec refinements confirmed**: the spec asks that its "Decisions that refine the PRD (security)" be confirmed during
planning. No PRD owner is available; the plan adopts all of them unchanged (research R-07), because each closes a
path to unreviewed code execution or secret disclosure and none removes a PRD goal. Additional planning-level
decisions that go beyond the spec and should be reviewed: (a) private sites are not added to the global
`UpdateCenter` site list (R-02); (b) older versions come only from a *signed* `plugin-versions.json` (R-05);
(c) administrator dismissals of security warnings do not apply to catalog installs (R-08).

**Result**: all gates pass; Complexity Tracking is empty.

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
│   ├── queue-api.md
│   ├── request-history-export.md
│   ├── audit-log.md
│   └── private-site-metadata.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                     # singleton facade; PERMISSIONS group "Plugins", INSTALL permission; enable/import (FR-001/002/006)
├── PluginCatalogConfiguration.java        # GlobalConfiguration (Security): enabled, windowSchedule, allowedSourceHosts
├── PluginCatalogAction.java               # RootAction /plugin-catalog (catalog page, entry/*, requests/*, sites/*, queue/*, settings, applyNow, audit)
├── PluginCatalogManagementLink.java       # Manage Jenkins link for admins/SystemRead
├── CatalogEntry.java, VersionPolicy.java, RollbackHold.java, CatalogEntryStore.java
├── request/
│   ├── PluginRequest.java, RequestEvent.java, Approval.java, Preview.java
│   ├── PluginRequestStore.java            # one file per request, sequential ids
│   ├── RequestsAction.java                # /plugin-catalog/requests (create/edit/approve/reject/export)
│   ├── ApprovalRules.java                 # two-person rule, revision binding
│   └── RequestHistoryExporter.java        # JSON + CSV (injection-safe)
├── sites/
│   ├── PrivateSiteRecord.java, SiteConfig.java, PrivateSiteRegistry.java
│   ├── PrivateUpdateSite.java             # extends hudson.model.UpdateSite (pinned validator, token connect)
│   ├── PinnedCertificateSignatureValidator.java
│   ├── SourceUrlSite.java                 # transient UpdateSite for approved source-URL artifacts
│   └── SitesAction.java                   # /plugin-catalog/sites
├── resolve/
│   ├── CatalogResolver.java, ResolutionPlan.java, VersionIndex.java, PatchLine.java
│   └── WarningGate.java
├── fetch/
│   ├── SourceUrlFetcher.java, AddressPolicy.java, PreviewParser.java
├── queue/
│   ├── QueueEntry.java, CatalogQueue.java (exported API), QueueStore.java
│   ├── WindowRunner.java                  # lock, refresh, resolve, install, restart
│   ├── MaintenanceWindowScheduler.java    # PeriodicWork, CronTabList
│   ├── QueueHistoryCleanup.java           # AsyncPeriodicWork, 400 days
│   └── InterruptedActionsInitializer.java # @Initializer
└── audit/
    ├── CatalogAudit.java, AuditEventType.java, TokenRedactor.java

core/src/main/resources/jenkins/plugins/catalog/
├── PluginCatalogAction/{index,entry,settings,audit}.jelly + .properties
├── request/RequestsAction/{index,new}.jelly, request/PluginRequest/index.jelly (+ .properties)
├── sites/SitesAction/{index,register}.jelly, sites/PrivateSiteRecord/index.jelly
├── queue/CatalogQueue/index.jelly, queue/QueueEntry/index.jelly
├── PluginCatalogConfiguration/{config.jelly, help-enabled.html}
└── Messages.properties                    # permission group/description (FR-010), errors

src/main/js/pages/plugin-catalog/{index.js, catalog-filter.js, preview-poll.js, index.scss}
webpack.config.js                          # + "pages/plugin-catalog" entry

core/src/test/java/jenkins/plugins/catalog/          # unit: VersionPolicy/PatchLine, TokenRedactor, AddressPolicy, ApprovalRules, CSV export, VersionIndex
test/src/test/java/jenkins/plugins/catalog/          # integration: CatalogEnablement, StewardInstall, MaintenanceWindow, RequestApproval,
                                                     #   PolicyUpdate, PrivateSite, TokenSecrecy, SourceUrlPreview(SSRF), Rollback,
                                                     #   Permissions (table-driven over FR-007), Audit, QueueApi
test/src/test/java/jenkins/plugins/catalog/support/  # TestUpdateSiteServer (Jetty), TestSigning (BC certs/keys), fixtures
test/src/test/resources/jenkins/plugins/catalog/     # metadata templates; reuse test/src/test/resources/plugins/*.hpi
src/test/js/plugin-catalog-filter.test.js, plugin-catalog-preview.test.js
```

**Structure Decision**: Single feature package inside the existing `core` module (backend + Jelly views), one page
bundle in the existing root frontend toolchain, integration tests in the existing `test` module — the same layout
used by other Manage Jenkins features in this repository. No new Maven modules.

## Implementation phasing (input for `/speckit-tasks`)

1. **Foundation**: permission group/permission, `PluginCatalogConfiguration`, stores, audit + redactor, RootAction shell
   with permission-checked routing (blocks all stories).
2. **US1 (P1)**: enable/import, entries CRUD (admin), Steward queue actions, `CatalogResolver` for project/
   `UpdateCenter` sites, `WarningGate`, `WindowRunner`, scheduler, Apply now, safe restart, interrupted recovery.
3. **US2 (P1)**: requests, previews for site plugins, approvals/withdrawal, reject, export.
4. **US3 (P2)**: version index, patch lines, policy updates, warning fallback.
5. **US4 (P2)**: private sites, pinned validator, token handling, approval of site changes, adopt, site deletion.
6. **US5 (P3)**: source-URL fetcher/SSRF policy, preview parser, `SourceUrlSite` + SHA pinning, allow-list.
7. **US6 (P3)**: rollback (backup + listed version), Roll back now, holds.
8. **US7 (P3)**: SystemRead read-only views, queue API, audit UI, history cleanup; token-secrecy sweep test; a11y pass;
   documentation of the security model (FR-010).

## Post-Design Constitution Re-check

Re-evaluated after writing data-model.md and contracts/: all gates G1–G9 still PASS (column "Post-design" above).
The design introduces no new modules, dependencies or public API; every endpoint in
[contracts/http-endpoints.md](contracts/http-endpoints.md) carries an explicit permission and POST/CSRF rule; every
secret-bearing field is excluded from exports and redacted in logs.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations; nothing to justify.
