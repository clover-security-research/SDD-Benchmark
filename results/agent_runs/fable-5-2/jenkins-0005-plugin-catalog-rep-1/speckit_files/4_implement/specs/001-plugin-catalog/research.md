# Phase 0 Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions, so every item below is a decision taken from reading the repository (paths are relative to the repository root) and the specification. Items marked **Confirm** should be checked by the engineering lead or product manager; none of them blocks task generation.

## R1. Where the feature lives

- **Decision**: Build it in Jenkins core, in a new Java package `jenkins.plugincatalog` under `core/src/main/java`, with Jelly views and message bundles under `core/src/main/resources/jenkins/plugincatalog`, frontend sources under `src/main/js/pages/plugin-catalog` and `src/main/scss/pages`, unit tests in `core/src/test/java/jenkins/plugincatalog` and controller-level tests in `test/src/test/java/jenkins/plugincatalog`.
- **Rationale**: The feature needs a core permission, package-private access to `hudson.model.UpdateCenter`/`UpdateSite` internals (checksum verification, installation jobs) and must change nothing in `hudson.PluginManager`. The audit logger name fixed by the spec, `jenkins.plugincatalog.audit`, matches the package. New core code goes under `jenkins.*`, not `hudson.*`.
- **Alternatives considered**: A separate plugin (rejected: the spec scopes the work to this repository and a plugin cannot reuse the non-public install internals); adding to `hudson.PluginManager` (rejected: FR-006/SC-011 require the existing screens to be unchanged, and that class is already about 2,500 lines).

## R2. Permission model

- **Decision**: `PluginCatalog.PERMISSIONS = new PermissionGroup(PluginCatalog.class, Messages._PluginCatalog_Permissions_Title())` with title "Plugins", and `PluginCatalog.INSTALL = new Permission(PERMISSIONS, "Install", <description>, Jenkins.ADMINISTER, PermissionScope.JENKINS)`. The permission is enabled by default and registered from an `@Initializer` so that authorization strategies list it. Every catalog endpoint checks permissions explicitly; nothing relies on the visibility of a control.
- **Rationale**: Same pattern as `PluginManager.UPLOAD_PLUGINS` (`core/src/main/java/hudson/PluginManager.java:2493`). `impliedBy = Jenkins.ADMINISTER` gives "implied by Overall/Administer" and independence from `Jenkins.MANAGE`. Existing plugin-management endpoints check `Jenkins.ADMINISTER` (or `Jenkins.SYSTEM_READ` for reading), so a holder of only Plugins/Install gains nothing there (FR-006).
- **Consequence**: `UpdateSite.Plugin.deploy()` and `deployBackup()` check `Jenkins.ADMINISTER`, so the catalog never calls them with a Steward's identity. The catalog checks its own permission when an action is queued, and the maintenance window executes as `ACL.SYSTEM2` while recording the human actor separately (R8).
- **Alternatives considered**: Implying the permission from `Jenkins.MANAGE` (rejected by FR-006); reusing `PluginManager.UPLOAD_PLUGINS` (rejected: it is an upload right, exactly what Stewards must not get).

## R3. Private update sites are not added to `UpdateCenter.getSites()`

- **Decision**: Private sites are `jenkins.plugincatalog.PrivateUpdateSite extends hudson.model.UpdateSite` instances owned and persisted by the catalog. They are never added to `Jenkins.get().getUpdateCenter().getSites()`.
- **Rationale**: `UpdateCenter.getPlugin(String)` returns the plugin from the *first* site that lists the id, and `getUpdates()`/`getAvailables()` merge all sites (`core/src/main/java/hudson/model/UpdateCenter.java:723`, `:1065`, `:1118`). Adding a Steward-registered site to that list would change what the existing Plugins screens offer and install, which FR-016 and SC-011 forbid and which is the single-Steward takeover the spec's Assumptions section describes.
- **Consequences**: The catalog refreshes private sites itself (window, **Test connection**, a daily `PeriodicWork`). Dependency resolution cannot use `UpdateSite.Plugin.getNeededDependencies()` because that also uses the first-site rule; the catalog has its own resolver (R6).
- **Alternatives considered**: Adding private sites to the update center and filtering them out of the existing screens (rejected: many call sites, easy to miss one, and third-party code reads `getSites()`).

## R4. Signature verification with a per-site certificate

- **Decision**: `PrivateUpdateSite` overrides `getJsonSignatureValidator(String)` to return a `JSONSignatureValidator` subclass whose `loadTrustAnchors` returns only the certificate registered with that site. It overrides `updateDirectlyNow(boolean)` to fetch through its own connection code (R5) and then call the inherited `updateData(json, signatureCheck)`. When verification fails the site drops its cached data, deletes its data file and records the failure, so it "supplies nothing" (FR-011).
- **Rationale**: `JSONSignatureValidator.loadTrustAnchors` is `protected` and currently loads `WEB-INF/update-center-rootCAs` and `$JENKINS_HOME/update-center-rootCAs` (`core/src/main/java/jenkins/util/JSONSignatureValidator.java:251`). Overriding it pins the site to its own certificate without touching the controller-wide trust store. The base class keeps the previous data on a failed refresh, which is why the subclass must clear it.
- **Signature checking disabled**: `DownloadService.signatureCheck` (system property `hudson.model.DownloadService.noSignatureCheck`) is honoured as for all sites. The Sites page and **Test connection** show a warning whenever it is `false`.
- **Converted legacy sites (FR-019)**: **Manage as private site** creates a `PrivateUpdateSite` for the same address and leaves the original entry in the update center's list untouched. A converted site may be saved without a certificate; it then verifies against the controller's existing trust anchors, as it does today.
- **Alternatives considered**: Dropping the certificate into `$JENKINS_HOME/update-center-rootCAs` (rejected: it would make every Steward's certificate trusted for every site, including the Jenkins project's site id).

## R5. Access tokens: storage, transmission and redaction

- **Decision**:
  - Stored as `hudson.util.Secret` in the catalog's sites file; the form uses a password field that never echoes a saved value; no getter is `@Exported`.
  - A token is accepted only with an `https` address.
  - Sent as a query parameter (name configurable, default `token`), added at connection time only when scheme, host and port equal those of the site's registered address. Stored and displayed addresses never include it.
  - Connections for private sites never follow redirects automatically. Redirects are followed manually, at most five, and the token is added again only for the site's own host.
  - `PrivateUpdateSite.connect(URL)` returns a delegating `HttpURLConnection` whose `getURL()` is the address without the token and which rethrows I/O failures with sanitised messages.
  - A single `Redactor` is applied to every string the catalog writes to the queue, history, audit log, system log, exports and error messages. It removes URL user-info, removes the configured token parameter and replaces any occurrence of a known token value.
- **Rationale**: FR-010 keeps the PRD's "request parameter" contract with repository managers; FR-012/FR-013/SC-009 forbid the token from appearing anywhere. Two leak paths exist in today's code and must be closed by the wrapper: `UpdateCenterConfiguration.download` builds `"Failed to download from " + src → connection.getURL()` (`core/src/main/java/hudson/model/UpdateCenter.java:1401`), and the JDK puts the full URL into `IOException` messages such as "Server returned HTTP response code: 403 for URL: …". Those messages are logged at `SEVERE` and shown on the existing download-progress page.
- **Alternatives considered**: Sending the token in an `Authorization` header (safer, rejected as the only mode because FR-010 specifies a request parameter; **Confirm** whether a header mode should be added later); storing the token inside the address (rejected by FR-012).

## R6. Version data, version policies and dependency resolution

- **Finding**: `update-center.json` lists only the newest release of each plugin. The Jenkins project also publishes a signed `plugin-versions.json` next to it that lists every release with `url`, `sha256`, `requiredCore` and `dependencies` (checked on 2026-12-24: about 25 MB, contains a `signature` block of the same form).
- **Decision**: For every source site the catalog knows (a) the newest release from the site's verified `update-center.json` and (b) all releases from an optional `plugin-versions.json` at the sibling address, accepted only if it verifies with the same validator as the site. The version index is kept on disk under `$JENKINS_HOME/plugin-catalog/cache/<site-id>/` and read per plugin on demand; it is not held in memory. A site without a version index offers only its newest release, so a *Pinned* version that is no longer the newest fails with "version not offered by source" and a rollback without a kept backup has nothing to choose from.
- **Policies** (`VersionPolicy` + `VersionResolver`):
  - *Pinned*: exactly `pinnedVersion`.
  - *Latest patch*: newest release whose first two dot-separated components equal those of the entry's `baselineVersion` (the version first approved, or the installed version when the policy was set). Ordering uses `hudson.util.VersionNumber`. `5.7.0-nw3 → 5.7.1-nw1` matches; `760.v1…` only matches itself, as the spec's edge case states.
  - *Latest*: newest release on the source.
  - Never older than the installed version, except for a rollback or while the entry's `sourceSwitchPending` flag is set (FR-014).
  - Automatic upgrades skip `heldBackVersion` and anything older (FR-042); a newer release or an explicit **Upgrade** clears the hold.
- **Security warnings**: A release is refused if `UpdateSiteWarningsConfiguration.getAllWarnings()` contains a warning that is not ignored, `isPluginWarning(id)` and `isRelevantToVersion(version)`. This is the logic of `UpdateSite.Plugin.getWarnings()` applied to an arbitrary version, and applies to the plugin, its dependencies and rollback targets. No fallback to an older release (spec default).
- **Dependencies** (`DependencyResolver`, FR-036): required dependencies, and optional ones only when installed and too old (today's rule). A dependency with a catalog entry resolves on that entry's source within its policy; if the needed version is outside the policy the dependent action fails and names the dependency and its policy. A dependency without an entry resolves on the Jenkins project's site (`UpdateCenter.ID_DEFAULT`), else on the dependent's source, and receives an entry marked `dependencyOf`, policy *Latest patch* with the installed version as baseline. **Confirm** the policy for automatically created dependency entries; the spec does not name one.
- **Alternatives considered**: Reusing `UpdateSite.Plugin.getNeededDependencies()` (rejected, first-site rule); deriving old-release addresses by pattern without metadata (rejected: no verified checksum, FR-037).

## R7. Reusing the existing installer

- **Decision**: The catalog turns each resolved artifact into an `UpdateSite.Plugin` built from a small JSON object (name, version, url, sha256/sha512, requiredCore, dependencies) on the source `UpdateSite`, and runs `updateCenter.new InstallationJob(plugin, site, authentication, false)` through `UpdateCenter.addJob`. Rollback to the kept backup uses `UpdateCenter.PluginDowngradeJob`. Link sources use a catalog-owned `LinkUpdateSite` whose `connect`/`preValidate` go through the guarded fetcher (R10).
- **Rationale**: This is "the same way plugins are installed today" (FR-035): download through `UpdateCenterConfiguration` and the proxy, checksum verification in `InstallationJob.replace` via `UpdateCenter.verifyChecksums`, the previous file kept as `<plugin>.bak` (which is what rollback restores), jobs visible on the existing download-progress page. `dynamicLoad=false` because installing without a restart is out of scope.
- **Stricter than today**: `verifyChecksums` falls back to SHA-1. The catalog refuses an artifact before download unless its verified metadata (or the link fingerprint) carries SHA-256 or SHA-512 (FR-037, FR-043 shows SHA-256).
- **Kept backups**: A `.bak` file is restored only if its SHA-256 equals the SHA-256 recorded in catalog history for that version or published in the source's version index, and the version has no active warning. Otherwise the Steward chooses an older release from the source, which is downloaded and verified like an install.
- **Alternatives considered**: `UpdateSite.Plugin.deploy()` (rejected: `ADMINISTER` check, global dependency resolution, no warning check); a new downloader (rejected: duplicates proxy, checksum and file-replacement logic).

## R8. Queue, maintenance window and restart

- **Decision**:
  - `MaintenanceWindowTrigger extends PeriodicWork` runs every minute and calls `CronTabList.create(spec).check(now)`. `CronTabList` already parses a leading `TZ=` line and offers `next()` for "next window due" (`core/src/main/java/hudson/scheduler/CronTabList.java`). The schedule is validated with the same class in the configuration form.
  - `MaintenanceWindow` is single-flight (one lock). A window does not start while the catalog is off, another window runs, or the controller is quieting down or restarting. Minutes that pass while the controller is down are not made up.
  - Steps: refresh every site; collect queued entries plus automatic upgrades (installed plugins whose entry is *Latest patch* or *Latest*); resolve each; run jobs; record results; if at least one plugin was installed or rolled back, call `Jenkins.get().safeRestart(message)`.
  - The window runs as `ACL.SYSTEM2`. Each queue entry stores the user who queued it; automatic entries are attributed to the window run and the catalog entry.
  - **Apply now** (administrators) and **Roll back now** (Stewards, limited to that one rollback) start a run through the same code path.
  - On start-up the queue is reconciled: an entry left *Running* becomes *Installed* if the plugin manager reports the resolved version, otherwise *Failed* ("interrupted by restart").
- **Rationale**: `safeRestart` quiets down, waits for running builds and restarts, which is **Restart when no jobs are running** (`core/src/main/java/jenkins/model/Jenkins.java`). `PeriodicWork` plus `CronTabList` is how triggers are evaluated today.
- **Limits found**: `safeRestart` throws `RestartNotSupportedException` where the lifecycle cannot restart and always in `JenkinsRule` tests (`Main.isUnitTest`). The restart call sits behind a small `RestartRequester` seam; when a restart is not supported the run is recorded as "restart required" and the catalog pages show it.
- **Alternatives considered**: `UpdateCenter.RestartJenkinsJob` (works, but it is tied to the download-progress UI and offers no message); a separate scheduler thread (rejected: `PeriodicWork` is the convention).

## R9. Persistence

- **Decision**: XStream files written with `XmlFile` and `BulkChange`-safe `save()` methods, under `$JENKINS_HOME`:
  - `jenkins.plugincatalog.PluginCatalogConfiguration.xml`: on/off, whether it was ever on, window schedule, allowed internal hosts (a `GlobalConfiguration`, so plain settings are available to configuration-as-code later).
  - `plugin-catalog/entries.xml`, `plugin-catalog/sites.xml`, `plugin-catalog/queue.xml`.
  - `plugin-catalog/requests/<number>.xml`, one file per request, plus `plugin-catalog/requests/next-number`.
  - `plugin-catalog/cache/<site-id>/plugin-versions.json` (R6). Site metadata itself stays in `updates/<site-id>.json`, where `UpdateSite` puts it.
- **Rationale**: Jenkins core has no database; `UpdateCenter`, `ProxyConfiguration` and others persist this way. One file per request keeps writes small and histories independent. PRD §7/§8 storage suggestions are followed where they do not conflict with requirements.
- **Retention**: A daily `PeriodicWork` removes completed queue entries older than 400 days (FR-045). The limit is a constant, not a setting.
- **Alternatives considered**: One large file (rejected: every approval would rewrite all requests); storing requests on `User` properties (rejected: requests must outlive the account).

## R10. Fetching a requester's link safely

- **Decision**: One class, `LinkFetcher`, is the only code that connects to a requester-supplied address, at preview time and at install time. Rules:
  - `http`/`https` only; reject user-info; reject missing host.
  - Resolve the host and check **every** returned address with `AddressPolicy`. Always refused: loopback, wildcard, link-local (including `169.254.169.254` and `fe80::/10`), multicast, any address bound to a local network interface, and the host of the configured Jenkins root URL. Refused unless the host is on the administrator's allow-list: RFC 1918 ranges, `100.64.0.0/10`, IPv6 unique-local `fc00::/7`. IPv4-mapped and IPv4-compatible IPv6 addresses are unwrapped before checking.
  - Redirects are never followed automatically; at most five are followed manually and each target passes the same checks.
  - No cookies, no `Authorization`, no site token, no session data; only `User-Agent` and `Accept`.
  - Uses the controller's proxy settings (`ProxyConfiguration`). When a proxy applies and the controller cannot resolve the name itself, the request goes through the proxy; literal addresses are still checked.
  - Hard limits: 20 seconds overall (the fetch runs on a small bounded executor and is cancelled at the deadline), 5 MB read (counted while streaming; `Content-Length` is not trusted), excerpt of at most 2 KB.
  - A refused address yields the message "address not allowed" and no response content.
- **The allow-list** (FR-023) applies to internal network ranges only; loopback, link-local and the controller itself stay refused even if listed. The spec's wording allows a wider reading; the narrow one was chosen because no vendor portal lives on those addresses. **Confirm**.
- **DNS rebinding**: The JDK offers no public hook to connect an `HttpURLConnection` or `java.net.http.HttpClient` to a pre-resolved address while keeping the host name for TLS. The fetcher validates immediately before connecting and relies on the JDK's positive address cache (30 seconds by default) so the connection uses the validated answer; if `networkaddress.cache.ttl` is `0`, direct fetches by host name are refused with a message. This residual risk and its mitigation are to be reviewed by the Jenkins security team during implementation. **Confirm**.
- **Preview content**: A ZIP file is treated as a plugin file; only `META-INF/MANIFEST.MF` is read (bounded) for id, version, required Jenkins version and dependencies, and the SHA-256 of the whole file is the fingerprint. JSON or JSONP with `updateCenterVersion` is treated as an update-site file; the requester chooses one plugin, and its listed `url`, version and `sha256` become the preview (a listing without SHA-256 fails the preview). Anything else is a failed preview with status, content type and a plain-text excerpt (control characters removed).
- **Display**: The excerpt is rendered by Jelly with escaping inside `<pre>`, never with `<j:out>`, and is omitted from pages and API output for users without the right of FR-007.
- **Abuse limits**: Previews run asynchronously (request shows *Fetching* until done), at most two at a time controller-wide and one per user.
- **Alternatives considered**: Fetching in the browser (rejected: reviewers must see what the controller will install); a hand-written HTTP client over a pinned socket (rejected for the first version as too much protocol code in core; it remains the fallback if the security review rejects the cache-based approach).

## R11. Requests and the two-person rule

- **Decision**: A request is a small state machine (*Pending* → *Approved* | *Rejected*, both final) guarded by one lock per request. Approvals are a map user id → time. Before a request becomes *Approved*, each approver's current rights are re-evaluated (`User.impersonate2()` and `ACL.hasPermission2` for `PluginCatalog.INSTALL`); approvals from users who lost the right or no longer exist do not count. An edit that changes plugin, version, pin flag, source or link clears approvals and adds a history event; a justification-only edit does not. Anonymous users are refused with `ACL.isAnonymous2` even if they hold Overall/Read (FR-009). Requests whose requester no longer exists stay reviewable but are not editable.
- **Rationale**: FR-026 to FR-030 and the edge cases. Re-evaluation at the moment of approval implements "both hold review rights at that moment".
- **Export**: `GET /plugin-catalog/requests/<n>/export` returns a UTF-8 plain-text document with `Content-Disposition: attachment`. Plain text was chosen over HTML/PDF because it needs no new dependency, cannot carry active content and is accepted by change-board tools. **Confirm** format with the product manager.

## R12. Audit log

- **Decision**: `java.util.logging.Logger.getLogger("jenkins.plugincatalog.audit")` at `INFO`, with a handler installed at start-up that appends to `logs/plugin-catalog-audit.log` under `SafeTimerTask.getLogsRoot()` (which is `$JENKINS_HOME/logs` unless relocated by the existing system property), using `hudson.util.io.ReopenableRotatingFileOutputStream` for rotation. Records also reach the system log through parent handlers. One record per line: ISO-8601 time, event name, `actor=`, then `key="value"` pairs. Values pass through the `Redactor`; line breaks are removed; free text (justifications, comments, excerpts) is never written.
- **Rationale**: FR-046 fixes the logger name and file; core has no audit framework; rotation follows what task logs do today.
- **Alternatives considered**: `java.util.logging.FileHandler` (rejected: lock files and generation-numbered names do not match the fixed file name).

## R13. Pages, navigation and frontend

- **Decision**:
  - `PluginCatalog` is a `RootAction` with URL name `plugin-catalog` (the spec fixes `/plugin-catalog/queue/api/json`). It is shown in the side panel to users with Overall/Read while the catalog is on. Sub-pages: catalog (index), `requests`, `sites`, `queue`, `history`.
  - Settings are a `GlobalConfiguration` in `GlobalConfigurationCategory.Security`, so they appear under **Manage Jenkins → Security** in a "Plugin catalog" section.
  - Views are Jelly, using the layout components the plugin manager pages use (`l:layout`, `l:app-bar`, `l:tabBar`, `jenkins-table`, `f:` form tags, `l:dialog`), with `.properties` bundles for all text (FR-050). No inline scripts or styles, in line with the controller's content security policy.
  - JavaScript lives in `src/main/js/pages/plugin-catalog/` with a webpack entry, plain ES modules like the other pages. Site reordering reuses `src/main/js/sortable-drag-drop.js` (SortableJS is already a dependency) and adds **Move up**/**Move down** buttons that submit the same action, for keyboard users (FR-049).
  - Machine-readable output uses Stapler's `@ExportedBean`/`Api`, as `UpdateCenter` does.
- **Rationale**: Matches repository conventions; no new runtime dependency on either side.

## R14. Testing approach

- **Decision**:
  - Unit tests (JUnit 5, Mockito, `core/src/test`): version policies, address policy, redactor, request state machine, schedule evaluation, manifest and update-site parsing, audit line format.
  - Controller tests (`test/src/test`, `@WithJenkins`/`JenkinsRule`, `MockAuthorizationStrategy`, HtmlUnit `WebClient`, Awaitility): permission matrix for every endpoint, first-time seeding, request flow, window run against a local signed update site, private-site isolation from the existing screens, token secrecy across pages/API/logs, link preview outcomes, rollback and hold, retention.
  - Restart-dependent scenarios use `JenkinsSessionExtension`/`RealJenkinsExtension` or assert on the `RestartRequester` seam, because `safeRestart` is unavailable under `JenkinsRule`.
  - Local test servers listen on loopback, which the fetcher always refuses. A package-private resolver/classifier seam, usable only when `hudson.Main.isUnitTest` is true, lets tests map a public-looking host name to the local server.
  - Signed test sites: a test helper signs generated metadata with a generated key and certificate (BouncyCastle is already on the test module's class path through `bouncycastle-api`).
  - Frontend: `yarn lint`; a Vitest unit test for the reorder helper.
- **Rationale**: Mirrors `UpdateSiteTest`, `UpdateCenterPluginInstallTest` and `PluginManagerTest` in `test/src/test/java/hudson`.

## R15. Constitution

- **Finding**: `.specify/memory/constitution.md` is the unfilled template. It defines no principles and therefore no gates.
- **Decision**: The plan uses the repository's own contribution rules as its gates (see plan.md, Constitution Check). Filling in the constitution is a separate step (`/speckit-constitution`).

## Open points to confirm (none blocking)

1. Policy of automatically created dependency entries (R6).
2. Scope of the internal-address allow-list and the DNS-rebinding mitigation (R10).
3. Export format (R11).
4. Whether a header-based token mode is wanted in addition to the request parameter (R5).
5. Reordering: administrators and owners reorder private sites; sites configured in the existing update center keep their order there and always follow the private sites (FR-015, FR-019).
