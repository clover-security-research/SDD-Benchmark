# Research: Plugin Catalog & Self-Service Plugin Requests

All decisions made autonomously (no reviewers available); each is revisitable.

## R1. Where the code lives
- **Decision**: New package `jenkins.plugins.catalog` in `core`, plus minimal hooks in `UpdateSite`/`UpdateCenter`.
- **Rationale**: The feature needs a new core permission, private `UpdateSite` handling, and download hooks; a bundled plugin cannot add these cleanly. Pages live at `/plugin-catalog` as required by FR-037.
- **Alternatives**: Separate bundled plugin (cannot alter `Jenkins` permissions/`UpdateCenter` internals); editing `PluginManager` directly (risks FR-045 regressions).

## R2. Permission model
- **Decision**: `PluginCatalogPermissions` defines `PermissionGroup` "Plugins" and `Permission INSTALL` ("Install") implied by `Jenkins.ADMINISTER`, scope `JENKINS`, enabled by default. Reads require `Jenkins.READ`; audit/auditor views accept `Jenkins.SYSTEM_READ` via `Jenkins.MANAGE_AND_SYSTEM_READ`-style checks. Approve/reject accepts `INSTALL` or `ADMINISTER` (implied). Admin-only actions check `ADMINISTER`.
- **Rationale**: Mirrors how `MANAGE`/`SYSTEM_READ` are declared in `Jenkins.java`; independent of `MANAGE` per FR-039.
- **Alternatives**: Reuse `MANAGE` (rejected: spec demands independence).

## R3. Persistence and declarative config
- **Decision**: Entries, window schedule, on/off and private sites stored in XStream XML (`XmlFile`) under `$JENKINS_HOME/plugin-catalog/`; requests and queue entries as one file per item. Entries, window and sites are exposed through `Describable`/`@DataBoundConstructor`/`@DataBoundSetter` with `@Symbol` so a configuration-as-code integration can drive them (FR-047); the integration itself is out of scope.
- **Rationale**: Same pattern as `UpdateCenter` (`PersistedList`) and `GlobalConfiguration`; one file per request/queue entry keeps writes atomic and avoids rewriting large histories; supports 400-day retention by file purge.
- **Alternatives**: Single big XML (contention, rewrite cost); database (not used by core).

## R4. Private update sites
- **Decision**: `PrivateUpdateSite extends UpdateSite`. It overrides `getJsonSignatureValidator(String)` to validate only against the site's registered PEM certificate (default sites unchanged; the existing global skip-signature switch still applies, FR-009). Order is the position in `UpdateCenter.getSites()`; the catalog keeps private sites ahead of the default site and records an `order` index. Existing unconverted custom sites are untouched (FR-014); conversion creates a managed site from its URL/id.
- **Rationale**: Existing `UpdateSite` already handles fetch, caching, plugin resolution and warnings; first-listing-site resolution matches `UpdateCenter.getPlugin(id)` semantics, verified by test.
- **Alternatives**: Parallel site abstraction (duplicates metadata parsing).

## R5. Token handling
- **Decision**: Token is `hudson.util.Secret`; sent as query parameter (name default `token`) only when the download URL host equals the registered metadata host and scheme is https; a `redact(URL)` helper is used for every user-visible or logged URL; changing metadata host requires token re-entry; http+token refused at validation. A small hook in `UpdateCenter.DownloadJob` (via an extension point `DownloadUrlDecorator`, default no-op) appends the token at connection time so the stored/displayed URL never contains it.
- **Rationale**: FR-013/SC-011. Redaction at a single choke point is easier to test than scattered scrubbing; exceptions from `IOException` messages are also passed through `redact`.
- **Alternatives**: Put token in the stored URL (leaks into queue/logs).

## R6. Source-URL preview and SSRF protection
- **Decision**: `SafeFetcher` performs manual redirect following (max 5), re-validating every hop: scheme http/https only; resolve host and reject loopback, link-local, site-local-metadata (169.254.0.0/16, fe80::/10, 127/8, ::1, 100.100.100.200, fd00:ec2::254), and any-local addresses; connect to the validated resolved address to avoid DNS rebinding; connect/read deadline total 20 s; read cap 5 MB; uses `ProxyConfiguration.open`. Parsing: update-site JSON (plain and `updateCenter.post(...)` wrapped, reusing `UpdateSite` data parsing) or `.hpi/.jpi` zip manifest (`Plugin-Version`, `Short-Name`, `Jenkins-Version`, `Plugin-Dependencies`). Failure preview: status, content type, first 2 KB rendered as escaped text. SHA-256 recorded at approval time.
- **Rationale**: FR-017/018/019/029/031. Any user can trigger fetches, so SSRF protection is essential. When a proxy is configured, the destination host check still runs on the requested host before handing to the proxy.
- **Alternatives**: Allow-list of hosts (too restrictive for vendor URLs); skipping redirect re-validation (bypass).

## R7. Windows and scheduling
- **Decision**: `CatalogPeriodicWork extends AsyncPeriodicWork` (recurrence 1 minute) checks `CronTab` (`hudson.scheduler.CronTab`, controller default time zone) against the last-run marker; `Apply now` calls the same `WindowRunner.run()`. A `ReentrantLock.tryLock()` enforces one run at a time (FR-033); the loser records "ignored, run in progress".
- **Rationale**: Core already offers `CronTab`/`AsyncPeriodicWork`; no extra scheduler. With no schedule, only Apply now runs (spec assumption).
- **Alternatives**: Quartz-like library (new dependency); `Timer.get().schedule` per cron next-fire (harder to survive config change).

## R8. Run algorithm and install mechanics
- **Decision**: Run = refresh all sites -> resolve each queued action and each automatic policy candidate with `PolicyResolver` -> security gate -> `Plugin.deploy(false, correlationId, ...)` (installs required dependencies as the Plugin Manager does) or `PluginDowngradeJob` for rollbacks -> verify id/version/checksum post-download (extra `InstallationJob` hook / for source-URL archives a catalog-specific job using the approval-time SHA-256) -> if >=1 success, `Jenkins.safeRestart()` once (waits for builds); else no restart. Failures per entry never abort the window.
- **Dependencies**: if resolving a dependency would change a Pinned entry, hit a security warning, or need a newer core, the action fails with the specific reason before anything is installed.
- **Security gate**: use `UpdateSite.Plugin#getWarnings()`/`isNeededDependenciesCompatibleWithInstalledVersion`-style checks and `Warning` advisory URL; no older version is substituted (FR-028).
- **Rationale**: Maximal reuse of `InstallationJob`, which already verifies checksums from site metadata (FR-029).

## R9. Policy semantics
- **Decision**: `PolicyResolver` uses `VersionNumber` (same comparison as the Plugin Manager). *Latest patch*: candidates with equal `getDigitAt(0)` and `getDigitAt(1)`; if no recognizable major.minor (e.g. `760.v1`), behave as Pinned and flag. Rollback suppression: record `rolledBackFrom` on the entry; automatic upgrades only consider versions strictly greater than it (FR-032). Requests for versions outside policy are queued then skipped "outside policy".
- **Rationale**: FR-005/006/027/032 and edge cases.

## R10. Audit logging
- **Decision**: `AuditLog` uses logger `jenkins.plugins.catalog.audit` (`useParentHandlers=false`) with a `java.util.logging.FileHandler` to `$JENKINS_HOME/logs/plugin-catalog-audit.log` (rotating), format `time|user|action|subject|outcome`; every user-supplied field passes `sanitize` (strip CR/LF/control chars, delimiter escaping, length cap). Download logging at INFO continues through the existing `UpdateCenter` logger with redacted URLs (FR-042).
- **Alternatives**: Storing audit only in XML (spec requires logger + file); `AuditTrail` plugin (not in core).

## R11. UI and accessibility
- **Decision**: Jelly pages using `<l:layout>` and Plugin Manager table styling; `/plugin-catalog/` tabs: Catalog, Requests, Queue, Sites, Audit/history. Site reordering uses drag-and-drop plus up/down buttons and `aria-live` announcements (keyboard operability, FR-046). Forms use `<f:form>`/`@RequirePOST` (crumb enforced); all dynamic text via Jelly default escaping; previews rendered in `<pre>` with escaping.
- **Alternatives**: React/SPA (not used in this area).

## R12. Export
- **Decision**: Request history export at `/plugin-catalog/request/<id>/export.json` (JSON via `@ExportedBean`/`Api`) and `/export.html` (printable, no scripts). Authorization identical to viewing the request (FR-019/024).

## R13. Queue API
- **Decision**: `QueueApi` is a Stapler-exposed `@ExportedBean` at `queue/api/json` (so `?tree=`/`depth` work as elsewhere), requiring `Jenkins.READ`, with fields mirroring FR-036 and redacted URLs. Keep an explicit field whitelist so tokens cannot be exported.

## R14. Retention and concurrency
- **Decision**: Queue entries with a completed state older than 400 days are purged by `CatalogPeriodicWork`. Per-plugin uniqueness: `ActionQueue.enqueue` synchronizes and rejects a second active entry for the same plugin/action. Approval counting is a synchronized set keyed by user id on the request.

## R15. Internationalization
- **Decision**: English `Messages.properties` and Jelly `.properties` only; translations are produced by the existing translation workflow.
