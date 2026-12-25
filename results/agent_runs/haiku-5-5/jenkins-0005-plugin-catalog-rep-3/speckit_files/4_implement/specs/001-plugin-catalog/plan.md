# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` (spec directory name; no git branch was created by this step, and the checkout is at `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-plugin-catalog/spec.md`

**Note**: Filled in by the `/speckit-plan` workflow. Phase 0 output is [research.md](research.md); Phase 1 outputs are [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

On a shared Jenkins controller, add an opt-in **plugin catalog** (off by default) that lets users without `Overall/Administer` get plugins installed through a reviewed, audited path:

- a new permission **Plugins/Install** (group *Plugins*, independent of `Overall/Manage`) for Plugin Stewards;
- **catalog entries** with a version policy (*Pinned*, *Latest patch*, *Latest*), created by administrators or by approved requests;
- **private update sites** with their own signing certificate, ordered ahead of the default Jenkins site;
- **requests** filed by any `Overall/Read` user, with a source-URL preview, two independent approvals and a justification history;
- a **maintenance window** (five-field cron, controller time zone, or **Apply now**) that refreshes sites, resolves versions, skips versions with security warnings, installs dependencies, verifies SHA-256 checksums and then restarts safely;
- a **queue and audit log** visible to `Overall/Read` and machine-readable.

**Technical approach**: this repository is Jenkins core. The feature is implemented in core as a new package `jenkins.plugins.catalog`, with small, targeted hooks into the existing update center (`hudson.model.UpdateCenter`, `hudson.model.UpdateSite`) so that the feature reuses the proven download, checksum, `.bak` backup, downgrade and safe-restart code instead of duplicating it. State is persisted as XML under `$JENKINS_HOME/plugin-catalog/`, the access token is stored with `hudson.util.Secret`, and the UI follows the existing Plugin Manager components (Stapler + Jelly). Manage Jenkins → Plugins keeps its behaviour (FR-041). The research decisions, including one spec-level gap about version history, are recorded in [research.md](research.md).

## Technical Context

**Language/Version**: Java, at the JDK level the repository requires (JDK 21 or 25 per `CONTRIBUTING.md`; the compiler release is set in the parent POM and is confirmed at implementation time). Jelly views for UI. No new JavaScript is planned beyond what existing Plugin Manager scripts already do.

**Primary Dependencies**: Jenkins core internals only; no new third-party library is planned.
- `hudson.model.UpdateCenter` (site list and order, `InstallationJob`, `DownloadJob`, `verifyChecksums`, `.bak` handling, `doSafeRestart`)
- `hudson.model.UpdateSite` (metadata, `Warning`s, `getJsonSignatureValidator(String)` extension point)
- `hudson.model.DownloadService` and `hudson.ProxyConfiguration` (outbound requests through the controller's proxy)
- `hudson.PluginManager` (installed plugins, Plugin Manager UI components)
- `hudson.security.Permission` and `PermissionGroup` (new Plugins group), `jenkins.model.Jenkins` (`ADMINISTER`, `MANAGE`, `SYSTEM_READ`, `READ`)
- `hudson.model.PeriodicWork` and `hudson.scheduler.CronTabList` (maintenance window)
- `hudson.XmlFile`, `hudson.util.Secret`, `hudson.util.FormValidation`

**Storage**: XML files via `hudson.XmlFile` under `$JENKINS_HOME/plugin-catalog/` (settings, entries, requests, queue actions). Private update sites are persisted with the existing update center site list. Audit records are an append-only JSON Lines file in the same directory. The token is stored as a `Secret`. No database.

**Testing**: JUnit 5 with the Jenkins test harness (`@WithJenkins` / `JenkinsRule`), following the existing `core/src/test/java/hudson/model/UpdateCenterTest.java`. Fixtures are generated in tests: an update-site metadata file signed with a generated test certificate, a small `.hpi` archive, and a local HTTP server for sites, 404 and redirect responses. UI behaviour is checked with the harness's HtmlUnit web client. Repository standard checks: Spotless (`mvn spotless:apply`) and the existing Javadoc/`@since` checks.

**Target Platform**: Jenkins controller JVM on Linux, Windows and macOS, shipped in `war/`.

**Project Type**: Jenkins core (library and web application: Stapler/Jelly UI, extensions, persistence).

**Performance Goals**: A maintenance window with 40 queued actions completes downloads and the safe restart in under 15 minutes on design-partner controllers (SC-006). A source-URL preview returns, or times out, within 20 seconds (FR-016, SC-005). The Queue page stays responsive with 400 days of history, so it is paginated.

**Constraints**:
- Off by default; turning it on is an audited administrator action (FR-042).
- No behavioural change to Manage Jenkins → Plugins (FR-041).
- Token is a secret: never rendered after save, never in logs or exports (FR-011).
- All outbound requests use the configured proxy (FR-044); only `http` and `https` (FR-016).
- SHA-256 (and the existing SHA-512/SHA-1 where present) checksum verification before install (FR-028).
- The existing "disable signature checking" system property applies to all sites (FR-043).
- WCAG 2.1 AA, keyboard-only use, status conveyed as text (FR-045, FR-046).

**Scale/Scope**: Design-partner controllers. Working assumptions: up to 10 private update sites, up to about 500 catalog entries, a few hundred requests per year, 400 days of queue and audit retention. One window may process up to 40 actions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: its principles and governance sections contain placeholders (`[PRINCIPLE_1_NAME]` and so on) and no version. **No ratified project principles exist to check against.** The gates below therefore come from the repository's own rules (`CONTRIBUTING.md`) and from the specification's non-negotiable requirements.

| Gate | Source | Status | Notes |
|---|---|---|---|
| Contributions are tested | `CONTRIBUTING.md` | PASS | Unit and integration tests with the Jenkins test harness for every package (see Testing). |
| Code is formatted and checked | `CONTRIBUTING.md` (Spotless) | PASS | Spotless is part of the build; applied before review. |
| New public API is marked | Repository convention (`update-since-todo.py`) | PASS | New public types and methods carry `@since TODO`, filled in at release. |
| User-visible strings in the base resource bundle | Repository convention | PASS | English strings in `Messages.properties`; translations follow the existing translation process. |
| Existing Plugin Manager behaviour unchanged | FR-041 | PASS | Hooks into `UpdateCenter`/`UpdateSite` are additive; existing tests must keep passing. |
| Secrets not exposed | FR-011 | PASS | Token stored as `Secret`; never re-rendered or logged. |
| Outbound traffic through the proxy, http/https only | FR-016, FR-044 | PASS | All fetches go through `ProxyConfiguration`. |
| Off by default, audited enable | FR-042, FR-037 | PASS | Setting defaults to disabled. |
| Spec requirements traceable | Spec | PASS | Every FR maps to a component in the structure below. |

**Post-design re-check**: PASS. Design decisions and their risks are recorded in [research.md](research.md). The version-history gap (R1) is the one spec-level risk and needs a product decision before *Latest patch* and the rollback picker can be fully delivered.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output (/speckit-plan)
├── data-model.md                 # Phase 1 output (/speckit-plan)
├── quickstart.md                 # Phase 1 output (/speckit-plan)
├── contracts/                    # Phase 1 output (/speckit-plan)
│   ├── catalog-web.md            # Pages, actions, permissions, machine-readable forms
│   └── queue-entry.schema.json   # JSON Schema for the machine-readable queue
├── checklists/
│   └── requirements.md           # Spec quality checklist (existing)
└── tasks.md                      # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

Jenkins core is a single Maven module (`core/`) with resources, tests and the WAR packaging alongside. The feature follows that layout; there is no separate frontend or service.

```text
core/src/main/java/jenkins/plugins/catalog/          # NEW package
├── PluginCatalog.java                # RootAction at /pluginCatalog; permission group Plugins/Install;
│                                     #   page and api/json handlers; enable/disable
├── CatalogSettings.java              # enabled flag, maintenance-window cron, optional host allow-list
├── CatalogStore.java                 # XmlFile persistence, optimistic versions, pruning (400 days)
├── CatalogEntry.java                 # entry: plugin id, policy, pinned version, notes, origin request
├── CatalogEntryPolicy.java           # enum PINNED, LATEST_PATCH, LATEST (LATEST admin-only)
├── VersionResolver.java              # policy -> version; "Policy cannot be resolved" detection
├── CatalogRequest.java               # request, approvals, edit history, status transitions
├── CatalogRequestStatus.java         # enum PENDING, APPROVED, REJECTED (+ preview state)
├── SourceUrlPreviewer.java           # fetch http/https, follow redirects, 20 s / 5 MB limits, parse
├── SourceUrlPreview.java             # parsed details or error details (status, type, first 2 KB)
├── CatalogAction.java                # queue entry: install/upgrade/rollback, status, resolved version, URL, SHA-256
├── CatalogActionStatus.java          # enum QUEUED, RUNNING, INSTALLED, SKIPPED_SECURITY_WARNING,
│                                     #   FAILED_*, SUPERSEDED, COMPLETED
├── MaintenanceWindowWork.java        # PeriodicWork ticking every minute; fires CronTabList matches; Apply now
├── CatalogRunner.java                # one window: refresh sites, resolve, skip, install deps, verify,
│                                     #   rollback, safe restart; reports per-action results
├── CatalogAuditLog.java              # append-only JSON Lines audit records; pruning
└── PrivateUpdateSite.java            # extends hudson.model.UpdateSite: signing certificate (PEM),
                                      #   Secret token, token parameter name, owner; overrides
                                      #   getJsonSignatureValidator(String)

core/src/main/java/hudson/model/UpdateCenter.java    # CHANGED (additive): expose checksum verification
                                                     #   and job creation to jenkins.plugins.catalog
                                                     #   (today verifyChecksums is package-private);
                                                     #   site order hook used by Sites page reorder
core/src/main/java/hudson/model/UpdateSite.java      # CHANGED (minimal, if needed): version-list hook
                                                     #   for R1; no change to signature behaviour
core/src/main/java/hudson/PluginManager.java         # CHANGED (additive): link to the catalog from the
                                                     #   Plugins page; no behaviour change

core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/   # NEW Jelly views
├── index.jelly                       # overview: catalog state, queue summary, sites
├── entries/ requests/ sites/ queue/  # list, detail and edit pages (plus api/json forms)
├── settings.jelly                    # enable/disable, window cron, Apply now, host allow-list
└── Messages.properties               # English strings (translations via the existing process)

core/src/test/java/jenkins/plugins/catalog/          # NEW tests
├── CatalogStoreTest.java             # persistence round-trip, optimistic versioning, pruning
├── VersionResolverTest.java          # Pinned / Latest patch / Latest, unparseable versions
├── CatalogRequestWorkflowTest.java   # two approvals, self-approval, reject, edit rules (FR-018..022)
├── SourceUrlPreviewerTest.java       # valid site file, plugin archive, 404, login page, redirect,
│                                     #   timeout, size limit, http/https only
├── MaintenanceWindowTest.java        # cron firing, Apply now, skip security warnings, checksum mismatch
├── CatalogRunnerTest.java            # dependencies, unreachable site, superseded actions, restart gating
├── PrivateUpdateSiteTest.java        # certificate-signed metadata accepted; other signature rejected;
│                                     #   Test connection; token never rendered
├── CatalogPermissionsTest.java       # matrix in FR-039 (Read, SystemRead, Install, Administer)
└── CatalogWebUiTest.java             # pages render for each role, keyboard-only controls, api/json shape

core/src/test/resources/jenkins/plugins/catalog/  # NEW fixtures (generated keys, small .hpi, metadata)
```

**Structure Decision**: Single core module. The new code lives in one package, `jenkins.plugins.catalog`, so the feature can be reviewed as a unit, and it touches the existing update center only through the small, additive hooks listed above. Nothing in the existing Plugin Manager flow is rewritten (FR-041). Core is the only place that can add the core permission group and reuse the update center's internals, so a separate plugin was rejected (see Complexity Tracking).

## Complexity Tracking

> The constitution has no ratified principles, so there are no constitution violations to justify. The table records the cost of new structure against the simpler alternatives that were considered.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New package with about 15 classes plus persistence and a scheduler tick | The spec needs approvals, policies, windows, queue, audit and retention, which have no home in the current update center | Extending only the existing Plugin Manager pages cannot express two-approval workflow, version policies, a maintenance window or a queue with history |
| Implementation in core, not a separate plugin | `Plugins/Install` must sit beside `Overall/Manage` in the core permission model; the feature must reuse `UpdateCenter` internals (`verifyChecksums`, `.bak`, safe restart) that are not public API | A separate plugin would need to duplicate checksum, backup and restart code or depend on unstable internals; it would also make FR-041 harder to guarantee |
| Additive changes to `UpdateCenter` (widened visibility, job hooks) | Reuse of the existing download and install jobs keeps behaviour identical for administrators and avoids a second installer | A parallel installer in the new package would drift from the update center's safety behaviour (checksums, `.bak`, restart) |
| Persisting state in XML files, not in global configuration | Requests, actions and audit records are many, structured and append-heavy; global configuration is a single document | Storing everything in `GlobalConfiguration` would rewrite the whole document on each event and cannot enforce per-record retention |
