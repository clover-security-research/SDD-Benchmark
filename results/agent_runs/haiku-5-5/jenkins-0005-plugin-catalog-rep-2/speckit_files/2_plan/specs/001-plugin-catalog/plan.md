# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` (informational; no git branch exists, see spec Assumptions) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

**Note**: This plan was produced by the `/speckit-plan` workflow. Phase 0 output is in [research.md](./research.md); Phase 1 output is in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Add an opt-in plugin catalog to Jenkins core. An administrator turns the catalog on (every installed plugin becomes a *Pinned* entry, so nothing changes on enabling). Users with `Overall/Read` file plugin requests, which two distinct approvers must approve. Users with the new `Plugins/Install` permission (Stewards) queue installs, upgrades and rollbacks of catalog plugins. All queued work runs in a maintenance window (cron schedule in the controller time zone) that refreshes site metadata, resolves each action to a version under its policy, skips versions with active security warnings, installs through the existing `UpdateCenter` download/checksum path, and ends with a safe restart.

Technical approach, grounded in the existing core code:

- **Reuse, don't replace**: the existing `UpdateCenter` (site list and ordering, `InstallationJob`, `PluginDowngradeJob`, `CompleteBatchJob`, `RestartJenkinsJob`, checksums, proxy via `ProxyConfiguration.open`), `PluginWrapper` backups, `UpdateSite.Plugin` dependency resolution and warnings, and `JSONSignatureValidator` are the install engine.
- **Core changes required**: (a) `UpdateSite` gains optional per-site signing certificate, access token (`hudson.util.Secret`) and token parameter name; sites without them behave exactly as today (FR-012, FR-013); (b) `JSONSignatureValidator` gains a pinned-certificate mode for private sites, because today it only trusts certificate chains that verify against Jenkins' update-center root CAs; (c) a new `Plugins` `PermissionGroup` with `Plugins/Install`, implied by `Overall/Administer`.
- **New code** lives in a new core package `jenkins.plugins.catalog` (store, policy resolution, request workflow, window scheduler, source-address preview fetcher, audit log, token redaction) plus Jelly/Stapler views under `core/src/main/resources/jenkins/plugins/catalog/`.
- **Feature flag**: off by default; enabled from Manage Jenkins → Security through a `GlobalConfiguration`. When off, no catalog code path runs, the window scheduler is inactive and the Plugin Manager is unchanged (FR-043, FR-044).

## Technical Context

**Language/Version**: Java 21 (JDK 21 or 25 supported per `CONTRIBUTING.md`); Jelly/Stapler views; minimal JavaScript only where a Jelly view cannot express the behaviour.

**Primary Dependencies**: Jenkins core in this repository (`core/`) and its existing internals: `hudson.model.UpdateCenter`, `hudson.model.UpdateSite`, `hudson.PluginManager`, `hudson.PluginWrapper`, `jenkins.util.JSONSignatureValidator`, `hudson.ProxyConfiguration`, `hudson.scheduler.CronTabList`, `hudson.util.Secret`, `hudson.security.PermissionGroup`/`Permission`, `hudson.model.PeriodicWork`/`jenkins.util.Timer`, XStream via `XmlFile`, Stapler/Jelly with `st:`/`f:`/`l:` taglibs. No new third-party libraries.

**Storage**: Files under `$JENKINS_HOME/plugin-catalog/` using the same XML persistence style as `UpdateCenter.xml` (`XmlFile` + XStream): `catalog.xml`, `requests/<seq>.xml`, `queue.xml`, `window.xml`, and `audit.jsonl` (append-only JSON Lines). Private site fields live in the existing `UpdateCenter.xml` sites list. Secrets use `hudson.util.Secret`, which is encrypted with the controller's master key. No database.

**Testing**: JUnit 5 with `JenkinsRule` and `@WithJenkins`/`@Issue`-style tests in `core/src/test/java/jenkins/plugins/catalog/` and `core/src/test/java/hudson/model/`; integration and UI tests in `test/src/test/java/` (HtmlUnit, existing `PluginManager*Test` patterns); a local HTTP fixture server for update sites and preview URLs; `spotless` (`mvn spotless:apply`) and the existing SpotBugs/checkstyle configuration. Jelly/JS pages are covered through the `test` module.

**Target Platform**: Jenkins controller on Linux, Windows and macOS (all platforms the Jenkins core supports).

**Project Type**: Jenkins core feature (web application server component with Stapler/Jelly UI and REST-style `/api` exports).

**Performance Goals**: Source-address preview completes within 20 s or shows a timeout (NFR-001, SC-005); a window with 40 queued actions completes downloads and the safe restart within 15 minutes on design-partner controllers (NFR-002, SC-006); catalog pages load without blocking on remote calls (metadata refresh runs in the window or in test-connection jobs, not on page render).

**Constraints**: All outbound requests use `ProxyConfiguration.open` (NFR-003). Preview fetches cap the body at 5 MB and follow up to 10 redirects, each re-validated (FR-016, NFR-005). Private and loopback address blocking is on by default, with an administrator opt-out (NFR-005). Tokens never appear in any output (FR-011, SC-008). WCAG 2.1 AA for new pages using existing Plugin Manager components (NFR-004). Existing Plugin Manager and existing update sites behave exactly as before when the feature is off (FR-044).

**Scale/Scope**: One controller per catalog; typically tens to low hundreds of catalog entries; hundreds of requests per year; at most about 40 queued actions per window; up to a few private sites per controller. Completed queue and audit data kept 400 days (FR-035, US8).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: its principles and governance contain placeholder text (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]`, etc.) and no version or ratification date. There are therefore no ratified principles to check against, and no gate can fail on constitutional grounds. The gate evaluation is recorded as **PASS (not enforceable)**.

In place of the constitution, the plan follows the repository's own rules in `CONTRIBUTING.md` and Jenkins core conventions:

- Run `mvn spotless:apply` before committing; add tests for every behaviour change.
- Every new public API carries `@since TODO`, which `update-since-todo.py` resolves at release time.
- New user-visible strings go in `Messages.properties` through the localizer, in English only; translation is a separate workflow (`translation-tool.pl`).
- Security-sensitive code (permissions, token handling, outbound fetches) is tested with negative cases (see Phase 1 contracts and quickstart).

Re-check after Phase 1 design: **PASS (not enforceable)**, same basis. No unjustified complexity was introduced (see Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── web-and-permissions.md
│   ├── json-api.md
│   └── private-update-site.md
├── checklists/
│   └── requirements.md
├── spec.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/
├── hudson/
│   ├── model/
│   │   ├── UpdateCenter.java            # MODIFIED: reuse only; no behaviour change for existing sites
│   │   └── UpdateSite.java              # MODIFIED: optional certificate, token (Secret), token parameter, owner
├── jenkins/
│   ├── util/
│   │   └── JSONSignatureValidator.java  # MODIFIED: pinned-certificate mode for private sites
│   └── plugins/
│       └── catalog/                     # NEW package
│           ├── PluginCatalog.java           # RootAction at /plugin-catalog; permission group Plugins/Install; feature gate
│           ├── CatalogConfiguration.java    # GlobalConfiguration: on/off, Latest enabled, window cron, private-network allowance
│           ├── CatalogStore.java            # Load/save catalog.xml, requests, queue.xml, window.xml; sequence numbers
│           ├── CatalogEntry.java            # Entry: id, policy, pinnedVersion, notes, addedBy, addedAt, requestId
│           ├── VersionPolicy.java           # enum PINNED, LATEST_PATCH, LATEST; resolution rules
│           ├── PolicyResolver.java          # Resolve entry -> version using site metadata; skips warned versions
│           ├── CatalogRequest.java          # Request: plugin id, version, source, preview, justification, approvals, status, history
│           ├── RequestWorkflow.java         # File/edit/approve/reject rules; two-distinct-approver rule; approval clearing
│           ├── SourcePreviewFetcher.java    # Bounded HTTP fetch: redirects, 20 s timeout, 5 MB cap, SSRF guard
│           ├── SourceAddressGuard.java      # Blocks private/loopback/link-local; resolves once and checks all addresses
│           ├── QueueEntry.java              # Install/upgrade/rollback action with status, reason, versions, site, redacted URL
│           ├── QueueService.java            # Enqueue, cancel, supersede, retention (400 days)
│           ├── MaintenanceWindow.java       # PeriodicWork: cron check in controller TZ; Apply now; window run orchestration
│           ├── WindowRun.java               # One run: refresh sites, resolve, batch UpdateCenter jobs, safe restart
│           ├── PrivateSiteService.java      # Register/test/edit/delete/reorder sites; test connection; FR-007 verification
│           ├── RedactedUrl.java             # Removes the token parameter from any URL before display, log or audit
│           ├── AuditLog.java                # Append-only JSON Lines audit; read API; 400-day pruning
│           └── Messages.properties          # English strings (localizer generates Messages.java)
core/src/main/resources/jenkins/plugins/catalog/
├── index.jelly                          # Catalog page (entries, enable/disable, add/edit/remove)
├── requests/                            # Requests list, request detail with preview, approve/reject, edit
├── sites/                               # Sites page with status, test connection, reorder, token-free forms
├── queue/                               # Queue and history (status, redacted URL, SHA-256, reasons)
├── window/                              # Window schedule, last/next run, Apply now
└── audit/                               # Read-only audit view for Overall/SystemRead
core/src/test/java/jenkins/plugins/catalog/   # Unit and JenkinsRule tests for the package above
core/src/test/java/hudson/model/UpdateSiteCertificateTest.java   # Pinned-certificate and legacy-site tests
test/src/test/java/jenkins/plugins/catalog/   # HtmlUnit end-to-end scenarios per user story
```

**Structure Decision**: Implement the feature in core, in the new `jenkins.plugins.catalog` package, reusing the existing `UpdateCenter` install engine rather than writing a second one. Changes to existing classes are limited to `UpdateSite` (optional fields, all defaulting to today's behaviour), `JSONSignatureValidator` (pinned-certificate mode), and the Plugin Manager page (a link only). The alternative of a separate plugin was rejected because the feature needs core-only hooks: the Plugin Manager permission model, the update-center install path, the safe restart and the signature check.

## Phase 0 Outcome

All NEEDS CLARIFICATION items in Technical Context are resolved. The research tasks and their decisions are recorded in [research.md](./research.md). Key findings that shape the design:

1. `JSONSignatureValidator` trusts only certificate chains that verify against Jenkins' update-center root CAs, so private sites need a pinned-certificate mode (R-01).
2. `UpdateCenter` already provides batched jobs, SHA-1/256/512 verification, downgrade jobs backed by plugin backups, and a safe restart job, so the window reuses them (R-03, R-04).
3. Source-address installs have no site metadata, so a synthetic per-request site is built from the preview and bound by the SHA-256 recorded at approval (R-06).
4. A DNS-rebinding-safe fetch needs the resolved address to be checked and then used for the connection (R-05).

## Phase 1 Outcome

- **Data model**: [data-model.md](./data-model.md) defines the catalog entry, request, approval, private site extensions, queue entry, window, audit record and status transitions, with the spec's status names mapped onto the implementation.
- **Contracts**: [contracts/web-and-permissions.md](./contracts/web-and-permissions.md) (pages, routes, verbs and required permission per route), [contracts/json-api.md](./contracts/json-api.md) (machine-readable queue, requests, approval export, sites without tokens), and [contracts/private-update-site.md](./contracts/private-update-site.md) (the metadata and signing rules a private site must satisfy).
- **Quickstart**: [quickstart.md](./quickstart.md) gives build, run and validation steps that map to each user story's Independent Test.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitutional violations (the constitution is unratified). Design choices that add complexity relative to the simplest option, with justification:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| New `jenkins.plugins.catalog` package with about 15 classes | Distinct state machines (request, queue, window) and the audit/token rules need clear boundaries | Putting it all in `UpdateCenter` would make an already large class harder to change safely |
| Pinned-certificate mode in `JSONSignatureValidator` | FR-007 requires verification against each site's own certificate; the existing validator only accepts Jenkins root CAs | Trusting private sites without signature checks would violate FR-007 and SC-008 |
| Source-address DNS pinning in `SourceAddressGuard` | NFR-005 must hold against DNS rebinding, not only against literal private IPs | Checking the hostname once, then letting `HttpURLConnection` re-resolve, leaves an SSRF window |
| Synthetic per-request site for source-address installs | The install engine (`UpdateCenter.InstallationJob`) only accepts `UpdateSite.Plugin` | A parallel download path would duplicate checksum and restart logic |
