# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` (feature directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 decisions are in [research.md](./research.md); Phase 1 design is in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Add a curated, delegated plugin path to Jenkins core, alongside (not replacing) the Overall/Administer-only Plugin Manager:

1. **Catalog**: an off-by-default catalog (security settings) seeded with every installed plugin as *Pinned*. Entries carry a version policy (*Pinned*, *Latest patch*, *Latest*; *Latest* gated behind a setting).
2. **Plugins/Install permission** in a new `Plugins` permission group, implied by Overall/Administer only. Stewards with it queue Install / Upgrade / Roll back for catalog plugins only.
3. **Maintenance window + queue**: queued actions run at a cron-scheduled window (controller time zone) or on **Apply now**. A window refreshes site metadata, resolves versions per policy, verifies SHA-256, installs with dependencies through the existing `UpdateCenter` install jobs, and then performs the existing safe restart.
4. **Private update sites**: per-site signing certificate (PEM), optional protected access token, ordering ahead of the Jenkins project site. Existing custom sites keep their behaviour.
5. **Requests**: any Overall/Read user files a request for a plugin on a registered site or for a source address. Source addresses are fetched and previewed (20 s, 5 MB, controller proxy). Two approvals from different users (self-approval counts as one, per spec assumption) turn a request into a catalog entry plus a queued install.
6. **Visibility**: catalog, sites, queue and history are readable by Overall/Read (queue also as JSON), and read-only for Overall/SystemRead. Every change is written to the system log and to a dedicated audit log file.

The implementation lives in Jenkins core (`core/`), reusing `hudson.model.UpdateCenter`, `hudson.model.UpdateSite`, `hudson.PluginManager`, `hudson.PluginWrapper`, `hudson.ProxyConfiguration`, `hudson.util.Secret`, `hudson.scheduler.CronTabList` and the Stapler/Jelly UI conventions already used by the Plugin Manager.

## Technical Context

**Language/Version**: Java (Maven build of Jenkins core; source level inherited from the parent POM `org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02`), Jelly views, and the existing ES/CSS assets used by the Plugin Manager pages.

**Primary Dependencies**: Jenkins core only. No new third-party libraries are planned. Reused core APIs:
- `hudson.model.UpdateCenter` (sites list via `getSites()`, `addJob`, `InstallationJob`, `CompleteBatchJob` for dependency-aware batches, `RestartJenkinsJob`, `doSafeRestart`)
- `hudson.model.UpdateSite` (metadata parsing, `getWarnings()` for security advisories, `verifySignatureInternal` / `getJsonSignatureValidator`)
- `hudson.PluginManager` and `hudson.PluginWrapper` (installed plugins, `.bak` backup file used for downgrade/rollback)
- `hudson.ProxyConfiguration` (outbound proxy, FR-041)
- `hudson.util.Secret` (protected access token, FR-007)
- `hudson.scheduler.CronTabList` and `hudson.model.AsyncPeriodicWork` / `PeriodicWork` (maintenance window)
- `hudson.security.Permission` / `PermissionGroup` and `jenkins.model.Jenkins` permissions (FR-034/035)
- `hudson.security.GlobalSecurityConfiguration` (catalog on/off, FR-001/044)
- `hudson.XmlFile` persistence under `$JENKINS_HOME` (as `UpdateCenter.xml` does today)

**Storage**: XML files under the controller home directory, written through the same persistence approach as `UpdateCenter.xml`:
- `plugin-catalog.xml` — catalog settings (enabled flag, *Latest* enablement, maintenance window cron) and catalog entries
- `plugin-catalog-requests.xml` — requests, approvals, comments, edit/decision history
- `plugin-catalog-queue.xml` — queue actions and completed records (pruned after 400 days, FR-033)
- Private site fields (certificate, protected token, token parameter, owner) are stored on the existing `UpdateSite` entries in `UpdateCenter.xml`
- Audit log file: `$JENKINS_HOME/logs/plugin-catalog-audit.log` (rotated by the controller's log rotation, per spec)

**Testing**: JUnit 5 (`org.junit.jupiter`), matching existing core tests such as `core/src/test/java/hudson/model/UpdateCenterTest.java` and `core/src/test/java/hudson/PluginManagerTest.java`. Jenkins test-harness integration tests for window/queue/permissions and Jelly rendering. Source-address preview tests against a local HTTP server (no external network). Accessibility checks are a manual WCAG 2.1 AA review plus the existing Jenkins UI test conventions.

**Target Platform**: Jenkins controller on Linux, Windows and macOS (as core supports today).

**Project Type**: Jenkins core feature: server-side Java services and persistence, Stapler web actions, Jelly UI, and a JSON endpoint for the queue.

**Performance Goals**:
- Source-address preview completes or times out within 20 s and reads at most 5 MB (FR-042, SC-005)
- A maintenance window with 40 queued actions, including downloads and the safe restart, completes in under 15 min (SC-003)
- Queue and catalog pages render without loading all completed records (paged/filtered in the queue view)

**Constraints**:
- Off by default; enabled only by an administrator in security settings (FR-001, FR-044)
- No existing capability removed; Overall/Administer keeps every Plugin Manager action (FR-037)
- All outbound requests use the controller proxy configuration (FR-041)
- Existing custom update sites keep position and behaviour (FR-045); `hudson.model.UpdateSite`/`UpdateCenter` signature-check bypass property still applies to all sites (FR-046)
- Tokens never displayed after save; never logged (FR-007)
- WCAG 2.1 AA and reuse of Plugin Manager UI components (FR-043)
- Cron window uses the controller time zone only (spec assumption)
- Safe restart only after running builds finish (FR-026)

**Scale/Scope**: Design-partner controllers with tens of catalog entries and windows of up to ~40 queued actions; a handful of registered sites per controller; plugins remain controller-wide (per-folder sets out of scope).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` still contains the unfilled template placeholders (`[PRINCIPLE_1_NAME]` etc.); it defines no principles, sections or gates. There are therefore no gate violations to evaluate, and nothing is recorded in Complexity Tracking. Repository conventions that do apply (Jenkins core contribution rules, the existing Plugin Manager patterns, and the spec's own constraints) are checked below instead:

| Check | Status | Notes |
|---|---|---|
| Off by default, admin-only enablement (FR-044) | PASS | Catalog flag defaults to false; enable is Overall/Administer only |
| No existing capability removed (FR-037) | PASS | Plugins/Install is additive; UPLOAD_PLUGINS and CONFIGURE_UPDATECENTER unchanged |
| Reuse of existing install / downgrade / restart mechanics | PASS | Window calls `UpdateCenter` install jobs and the existing safe restart |
| Least privilege for window execution | PASS with design constraint | Window re-checks catalog membership and the queuer's Plugins/Install at run time (see research R6) |
| Proxy and TLS posture | PASS | All fetches go through `ProxyConfiguration`; signature verification enforced for private sites |
| Auditability (FR-038/039) | PASS | Single audit service used by every mutating action |
| Constitution file populated | NOT APPLICABLE | Template only; run `/speckit-constitution` to define principles if the project wants them enforced at plan time |

**Result**: No gate failures. Proceed to Phase 1 (design already done here; re-check below).

**Post-design re-check**: PASS. The data model keeps approvals bound to the approved artifact (plugin, version, source address and approved SHA-256); the window re-validates membership and permission at run time; contracts expose only read endpoints to Overall/Read and mutations behind the permission matrix in FR-035.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions for every open technical question
├── data-model.md        # Phase 1 output: entities, fields, state transitions
├── quickstart.md        # Phase 1 output: how to validate the feature end-to-end
├── contracts/           # Phase 1 output
│   ├── web-endpoints.md       # Stapler/JSON endpoints and permission matrix
│   ├── queue-json.md          # Machine-readable queue/history format (FR-032)
│   ├── audit-log.md           # Audit record format and events (FR-038/039/040)
│   └── configuration-as-code.md  # Configuration schema for FR-047
├── checklists/
│   └── requirements.md
└── tasks.md             # NOT created by /speckit-plan (created by /speckit-tasks)
```

### Source Code (repository root)

Jenkins core is a single Maven module (`core/`). The feature adds one new package and makes small, contained changes to existing classes.

```text
core/src/main/java/jenkins/plugins/catalog/          # NEW package (sits beside DetachedPluginsUtil)
├── CatalogPermissions.java        # Plugins group + Plugins/Install permission (impliedBy Overall/Administer)
├── CatalogSettings.java           # Global config: enabled, allowLatest, maintenance window cron; GlobalSecurityConfiguration section
├── CatalogEntry.java              # Entry: pluginId, policy, pinnedVersion, notes, addedBy, addedAt, requestId
├── CatalogStore.java              # Saveable root: entries + settings persistence, seeding on first enable (FR-002)
├── CatalogRequest.java            # Request: id, requester, plugin/source, preview, approvals, status, history
├── CatalogRequestStore.java       # Saveable: sequential ids, persistence, pruning rules
├── RequestService.java            # File/edit/approve/reject rules; approval reset on artifact change (FR-018)
├── SourcePreviewService.java      # Fetch with proxy, 20 s timeout, 5 MB cap, redirect following, metadata/plugin parsing (FR-014/015)
├── QueueAction.java               # INSTALL / UPGRADE / ROLLBACK; status; resolved version; site; URL; SHA-256; requestId
├── ActionQueue.java               # Saveable: queued/running/completed actions, 400-day pruning (FR-033)
├── VersionResolver.java           # Pinned / Latest patch / Latest resolution; security-warning skip (FR-025)
├── MaintenanceWindow.java         # AsyncPeriodicWork that checks CronTabList each minute; single-run lock; Apply now entry point
├── WindowRunner.java              # One window: refresh sites, resolve, re-validate, batch install, restart, record results
├── CatalogAudit.java              # Audit writer: system log + dedicated audit log file (FR-038/039)
├── CatalogAction.java             # RootAction at /plugin-catalog: Stapler web methods and Jelly pages
└── CatalogJsonApi.java            # Queue + history JSON (FR-032, FR-040 export)

core/src/main/java/hudson/model/UpdateSite.java      # MODIFIED: optional signingCertificate, protected token, token parameter name, owner, createdAt
core/src/main/java/hudson/model/UpdateCenter.java    # MODIFIED: site-ordered lookup helper, batch install entry point usable by WindowRunner,
                                                      #           internal restart entry point that does not require a user with Overall/Administer
core/src/main/java/hudson/PluginManager.java         # MODIFIED (minimal): expose installed-plugin snapshot used by catalog seeding

core/src/main/resources/jenkins/plugins/catalog/     # NEW Jelly views and assets
├── CatalogAction/index.jelly          # Catalog list (entries, policies, actions by permission)
├── CatalogAction/requests.jelly       # Request list
├── CatalogAction/request.jelly        # Request page: plugin, version, deps, warnings, site, approvals, history
├── CatalogAction/newRequest.jelly     # Request form with live source preview
├── CatalogAction/sites.jelly          # Sites page: order (drag), Test connection, edit/delete rules
├── CatalogAction/queue.jelly          # Queue page (paged, filterable)
├── CatalogAction/history.jelly        # Audit/approval history with export
├── CatalogAction/settings.jelly       # Maintenance window + catalog controls (Overall/Administer)
└── Messages*.properties               # Localised strings (English first)

core/src/main/resources/jenkins/plugins/catalog/CatalogSettings/config.jelly   # Security settings section

core/src/test/java/jenkins/plugins/catalog/        # NEW tests
├── CatalogPermissionsTest.java
├── CatalogStoreTest.java              # Seeding on first enable, entry rules, Latest gate
├── RequestServiceTest.java            # Two approvals, self-approval counting, duplicate approvals, approval reset
├── SourcePreviewServiceTest.java      # Plugin file, metadata, script-wrapped metadata, redirects, 404/sign-in page, 20 s, 5 MB
├── VersionResolverTest.java           # Latest patch, security-warning skip, pinned no-op
├── WindowRunnerTest.java              # Queue ordering, dependencies installed once, checksum mismatch, removed-entry cancel, restart after installs
├── ActionQueueTest.java               # Persistence across restart, 400-day pruning, no repeat of completed actions
├── CatalogAuditTest.java              # Every FR-038 event produces a record with user and time
└── CatalogWebIT.java                  # Permission matrix over HTTP (Overall/Read, Plugins/Install, Administer, SystemRead)

core/src/test/java/hudson/model/UpdateSiteSigningTest.java   # NEW: per-site certificate acceptance/rejection, Jenkins-signed mirrors unchanged
```

**Structure Decision**: One new package `jenkins.plugins.catalog` in `core/`, because the feature is controller-wide, persists under `$JENKINS_HOME`, and needs the Plugin Manager internals (`UpdateCenter`, `UpdateSite`, `PluginWrapper`) that are not public API. Reuse of the existing `hudson.model` install pipeline is preferred over a second download/verify/install path (FR-023 requires "the same download, checksum and installation behaviour the Plugin Manager uses today"). Plugins that depend on the catalog are out of scope for this change.

## Complexity Tracking

No Constitution Check violations to justify. The following are deliberate additions beyond the minimum and are recorded so reviewers can challenge them:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate queue store (`plugin-catalog-queue.xml`) rather than reusing `UpdateCenter`'s in-memory job list | Queue must survive restarts and loss of power, keep completed records for 400 days, and expose a stable machine-readable form (FR-031/032/033, edge case on restart) | `UpdateCenter` jobs are in-memory and pruned on restart; reusing them would lose queued actions |
| Per-site signing certificate on `UpdateSite` | FR-008 requires private sites to be accepted only when signed by their own certificate | Using the global Jenkins certificate would fail the spec's private-site requirement |
| Dedicated audit log file in addition to the system log | FR-038 requires readability in both places | System log alone does not meet the dedicated-file requirement |
