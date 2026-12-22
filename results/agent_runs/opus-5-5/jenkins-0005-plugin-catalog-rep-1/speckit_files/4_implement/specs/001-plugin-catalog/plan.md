# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an opt-in **Plugin Catalog** to Jenkins core: an administrator-curated list of allowed plugins, a new
**Plugins/Install** permission (Plugin Steward), Steward-registered private update sites with per-site signature
trust and confined access tokens, a two-approval request flow open to every Overall/Read user (with
SSRF-hardened source-URL previews), and cron-scheduled maintenance windows that resolve versions by policy
(*Pinned* / *Latest patch* / *Latest*), refuse anything with an active security warning, stage and verify every
artifact before committing, and finish with a safe restart.

Technical approach (details in [research.md](./research.md)): a new core package `jenkins.plugins.catalog`
with a `RootAction` at `/plugin-catalog/`, a `GlobalConfiguration` in **Manage Jenkins → Security**, XStream
persistence under `$JENKINS_HOME/plugin-catalog/`, and `PrivateUpdateSite extends UpdateSite` instances kept
**outside** `UpdateCenter.getSites()` so the administrator's Plugin Manager is unchanged. Every catalog entry is
bound to one source; the site order only affects what requesters are offered first. Downloads reuse the
update center's existing download and checksum code through small `@Restricted(NoExternalUse.class)` helpers.

## Technical Context

**Language/Version**: Java 21 (core baseline; builds on JDK 21 or 25), Jelly views, JavaScript (ES modules bundled with webpack) and SCSS for front end.

**Primary Dependencies**: Jenkins core APIs only — Stapler (routing, `@POST`, `@Exported`), XStream (`XmlFile`, `Jenkins.XSTREAM2`), `hudson.model.UpdateSite`/`UpdateCenter`, `jenkins.util.JSONSignatureValidator`, `hudson.scheduler.CronTabList`, `hudson.ProxyConfiguration` (`java.net.http.HttpClient`), `hudson.util.Secret`, `hudson.util.VersionNumber`, `hudson.model.PeriodicWork`/`AsyncPeriodicWork`, Jenkins design library (Jelly `l:`/`f:` tags). No new third-party dependencies.

**Storage**: Files under `$JENKINS_HOME` (XStream XML): `jenkins.plugins.catalog.PluginCatalogConfiguration.xml`, `plugin-catalog/{entries,sites,queue,windows}.xml`, `plugin-catalog/requests/<n>.xml`, staging dir `plugin-catalog/staging/`, audit log `logs/plugin-catalog/audit.log` (JSON Lines). Tokens as `Secret` (encrypted).

**Testing**: JUnit 5 unit tests in `core` (`core/src/test/java/jenkins/plugins/catalog/`); JUnit 5 + jenkins-test-harness (`@WithJenkins`, `MockAuthorizationStrategy`, `LogRecorder`, HtmlUnit `WebClient`) functional tests in `test` (`test/src/test/java/jenkins/plugins/catalog/`) with update sites served by the harness's Jetty and test-generated signing certificates; Vitest for front-end helpers; existing `UpdateCenterTest`/`UpdateSiteTest`/`PluginManagerTest` as regression gate.

**Target Platform**: Jenkins controller (any OS supported by core), servlet container (Jetty/Winstone); modern browsers supported by Jenkins.

**Project Type**: Web application feature inside an existing multi-module Maven monolith (`core`, `war`, `test`) with a webpack front-end at the repository root.

**Performance Goals**: Window with 40 queued actions completes (downloads + commit, excluding waiting for running builds) in < 15 min (SC-007); source-URL preview returns within 20 s in 100% of cases (SC-008); catalog pages render in < 1 s with 2,000 entries / 5,000 requests (lists are paginated at 100 rows).

**Constraints**: Off by default with zero behaviour change when off (US7-1, FR-005); no secrets in any page/API/export/log (FR-015, FR-042); preview: `http(s)` only, public destinations or allow-list, 20 s total, 5 MB, per-user rate limit (FR-022); only one window at a time (FR-034); no version with an active security warning by any path (FR-033); strict CSP (no inline JS); WCAG 2.1 AA (FR-043); all outbound requests honour the controller's proxy settings.

**Scale/Scope**: Shared controllers with ~200–400 plugins, tens of Stewards, hundreds of users, ~50 requests/month, ≤ 20 private sites; 7 user stories, 43 functional requirements; ~35 new Java classes, ~20 Jelly views, 1 JS bundle.

All Technical Context items are resolved; no NEEDS CLARIFICATION remain (see [research.md](./research.md) R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified template (placeholders only). Per research R21, the
gates below are taken from the repository's own written rules (`CONTRIBUTING.md`, `docs/MAINTAINERS.adoc`) and the
spec's security posture.

| # | Gate | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use existing languages, frameworks, modules; no new third-party dependency | PASS | PASS | Java/Jelly/webpack in `core`, `test`, `src/main/js`; R1, R13 rejected Apache HttpClient. |
| G2 | Backward compatibility: no change to existing behaviour when the feature is off; Plugin Manager unchanged for admins | PASS | PASS | R3 keeps private sites out of `UpdateCenter`; UpdateCenter refactor is extract-only; regression suite in quickstart §2. |
| G3 | Public API minimal, `@since TODO`, internals `@Restricted(NoExternalUse.class)` | PASS | PASS | [contracts/java-api.md](./contracts/java-api.md). |
| G4 | Security: permission checks on every action, POST + crumb, no secret disclosure, SSRF protection, signed metadata only | PASS | PASS | R2, R4, R5, R13, R15; contracts/http-routes.md conventions. |
| G5 | Tests accompany every change (unit + functional, JUnit 5, jenkins-test-harness) | PASS | PASS | R20; quickstart V1–V17 map to tests. |
| G6 | Code style: `spotless`, Checkstyle, SpotBugs, ESLint/Stylelint clean | PASS | PASS | Enforced by build (`mvn spotless:apply`, `yarn lint`). |
| G7 | i18n: user-visible strings in `Messages.properties`/Jelly properties | PASS | PASS | R17. |
| G8 | Accessibility & UI consistency with Plugin Manager | PASS | PASS | R17 (no drag-and-drop, labelled controls, text status). |
| G9 | Simplicity: no speculative abstraction | PASS | PASS | Single package; stores are plain XmlFile wrappers; see Complexity Tracking for the two justified extra mechanisms. |

Result: **PASS** (no unjustified violations). Re-check after Phase 1: **PASS**.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-routes.md
│   ├── queue-api.schema.json
│   ├── request-history-export.schema.json
│   └── java-api.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/plugins/catalog/
├── PluginCatalog.java                 # RootAction /plugin-catalog/, PERMISSIONS + INSTALL, sub-object routing
├── PluginCatalogConfiguration.java    # GlobalConfiguration (Security): enabled, schedule, TZ, allow-list
├── PluginCatalogLink.java             # ManagementLink
├── VersionPolicy.java, BoundSource.java, CatalogEntry.java, RollbackHold.java, CatalogEntryStore.java
├── PrivateUpdateSite.java, SiteScopedSignatureValidator.java, PrivateSiteStore.java, SiteIndex.java
├── TokenRedactor.java
├── PluginRequest.java, Approval.java, HistoryEvent.java, SourcePreview.java, PluginRequestStore.java
├── SourceUrlFetcher.java, DestinationPolicy.java, PreviewRateLimiter.java, SourceArtifactParser.java
├── CatalogResolver.java, SecurityWarningIndex.java
├── QueueAction.java, QueueStore.java, CatalogQueue.java (exported view), WindowRun.java, WindowRunStore.java
├── MaintenanceWindowTrigger.java, MaintenanceWindowRunner.java, StagedInstaller.java
├── CatalogStartupReconciler.java, CatalogRetentionWork.java
└── CatalogAuditLog.java, AuditEvent.java, AuditEventType.java

core/src/main/java/hudson/model/UpdateCenter.java     # extract restricted download/verify/replace helpers

core/src/main/resources/jenkins/plugins/catalog/
├── Messages.properties
├── PluginCatalog/{index,requests,newRequest,sites,queue,windows,settings,sidepanel}.jelly (+ .properties)
├── PluginRequest/{index,print}.jelly
├── CatalogEntry/index.jelly
├── PrivateUpdateSite/{index,config}.jelly
└── PluginCatalogConfiguration/{config.jelly,help-*.html}

src/main/js/pages/plugin-catalog/
├── index.js            # preview, plugin search, test connection, rollback version picker (text-only rendering)
└── index.scss          # (or src/main/scss/pages/_plugin-catalog.scss)
webpack.config.js       # + "pages/plugin-catalog" entry

core/src/test/java/jenkins/plugins/catalog/   # unit tests (R20)
test/src/test/java/jenkins/plugins/catalog/   # functional tests (R20, quickstart V1–V17)
test/src/test/resources/jenkins/plugins/catalog/  # test update-center JSON, plugin-versions.json, .hpi fixtures
```

**Structure Decision**: Feature lives in the existing `core` module (Java + Jelly resources), with functional
tests in the existing `test` module and front-end code in the existing root webpack build (`src/main/js`,
`src/main/scss`). No new Maven module. The only edit to existing production classes is an extract-only refactor
of `hudson.model.UpdateCenter` plus a webpack entry.

## Key Design Decisions (summary of research)

1. **Bound sources** (R3, R9): entries resolve only from their bound site; dependencies from their own entry, else
   `default`, else the dependent's site. Private sites are not in `UpdateCenter.getSites()`.
2. **Per-site trust** (R4): one trust anchor per private site; global trust untouched.
3. **Token confinement** (R5): `Secret`, sent only to the metadata URL's origin, manual redirects drop it,
   `TokenRedactor` everywhere.
4. **Version index** (R6, R7): signed metadata + `plugin-versions.json` (signed for private sites); `VersionNumber`
   comparison; *Latest patch* on first two numeric components.
5. **Warnings fail closed** (R8): union across all sites, admin "hide" ignored, stale feed → fail.
6. **Two-phase install** (R10): stage + verify all artifacts of an action, then commit with `.bak` semantics.
7. **Windows** (R11, R12): `PeriodicWork` + `CronTabList` with `TZ=`; single-run guard; safe restart; post-restart
   reconciliation.
8. **Source URLs** (R13, R14): public-destination-only fetches re-checked per redirect, 20 s / 5 MB / rate limit,
   escaped excerpts; artifacts pinned by SHA-256; source-URL entries are *Pinned*.
9. **Approvals** (R15): revision-bound approvals, requester excluded, single lock for state transitions.
10. **Audit** (R19): JSON Lines file + dedicated logger, redacted.

## Decisions Made Without Stakeholder Input

Recorded here and in research.md because nobody was available to confirm them:

- Private sites are kept out of the Plugin Manager's site list (R3) — stricter than the PRD's "insert before
  default", consistent with the spec's "site order never changes resolution" and FR-005.
- *Latest patch* needs a version index; `plugin-versions.json` is used (R6). Private sites must sign it to have
  more than one version considered.
- Admin "hide warning" settings do not unblock catalog installs; missing/stale warnings data fails closed (R8).
- Source-URL requests are always *Pinned* to the approved hash (R14).
- Direct `.hpi` previews keep the spec's 5 MB limit; requesters with larger plugins use metadata URLs (R13).
- Administrators are exempt from the preview destination check (spec wording) but not from scheme/time/size limits.
- Dependencies installed through the catalog get their own *Pinned* entry (R9).
- Preview rate limit: 10 per user per 10 minutes (R13). Retention 400 days via system property (R16).

## Risks

| Risk | Mitigation |
|---|---|
| DNS rebinding between address check and connect | JVM DNS cache returns the checked address; documented residual risk (R13). |
| Non-newest default-site versions rely on HTTPS + `plugin-versions.json` hash (not signature) | Same trust as the Jenkins project's installation tooling; documented (R6). |
| Steward owning a bound private site can publish new code under *Latest patch* | Intended per spec; shown on the request page and in Plugins/Install description. |
| Refactor of `UpdateCenter` download path | Extract-only; existing update-center tests as regression gate. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. Two mechanisms beyond the simplest possible design are recorded for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate private-site store instead of `UpdateCenter.sites` | Prevents Steward sites from changing what admins install and what existing entries resolve to (FR-005, FR-013, spec security decisions) | Adding to `UpdateCenter.sites` makes first-site-wins resolution in the Plugin Manager depend on Steward-controlled ordering |
| Stage-then-commit installer instead of submitting `InstallationJob`s | "Nothing partial is installed for that action" and SHA-256 pinning for source URLs | `InstallationJob` per plugin installs dependencies one by one, leaving partial state on a later failure |
