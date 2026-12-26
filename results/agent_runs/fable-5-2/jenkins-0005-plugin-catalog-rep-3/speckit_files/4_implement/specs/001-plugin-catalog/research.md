# Phase 0 Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here, with the reasoning, so that it can be reviewed later. No `NEEDS CLARIFICATION` items remain.

Findings marked *(verified)* were checked against this checkout (`013d202165`). Everything else is a design decision.

## 1. What the existing code gives us

| Area | Finding *(verified)* | Consequence |
|---|---|---|
| Site listings | `hudson.model.UpdateSite` holds one version per plugin (the `plugins` map of `update-center.json`). `UpdateCenter.getPlugin(id)` returns the plugin from the **first** site that lists it. | A private site added to `UpdateCenter.getSites()` would take over any plugin id it lists, and would show up in Manage Jenkins → Plugins. Both are forbidden (FR-007, FR-026). |
| Version history | The Jenkins project's site also publishes `plugin-versions.json` next to `update-center.json`: `plugins[id][version] = {url, sha256, requiredCore, dependencies…}`, with the same `signature` block. Checked live: about 25 MB. Core does not read it today. | This is the only source for "3.4.1 exists although the site's newest is 3.5" (US3) and for choosing a rollback version (FR-041). |
| Signatures | `jenkins.util.JSONSignatureValidator.verifySignature(JSONObject)` validates the signature block against anchors from the protected, overridable `loadTrustAnchors(CertificateFactory)`. Expired or not-yet-valid certificates only produce a **warning**. `DownloadService.signatureCheck` is the controller-wide switch (`-Dhudson.model.DownloadService.noSignatureCheck`). | Per-site trust is possible with a subclass. Certificate validity must be enforced by the feature (FR-020). |
| Downloads | `UpdateCenter.UpdateCenterConfiguration.download` uses `URLConnection` from `UpdateSite.connect(URL)`, follows redirects automatically and puts the source URL in exception messages, which `DownloadJob.run` logs at SEVERE. `DownloadService.loadJSON` opens the URL directly with `ProxyConfiguration.open`. | A token added to the URL or to request headers would leak into logs or to redirect targets. The existing download path cannot carry a token safely (FR-024, FR-025). |
| File placement | `DownloadJob.replace`: move `plugins/<id>.jpi` to `plugins/<id>.bak`, then move the new file in. `PluginDowngradeJob` moves `.bak` back. `PluginWrapper.getBackupVersion()` reads the version of the `.bak`. | "Previous version kept by the Plugin Manager" (FR-041) is the `.bak` file; exactly one is kept. |
| Plugin identity | `PluginWrapper.computeShortName(manifest, fileName)` prefers the manifest's `Short-Name` over the file name. | A file listed as `foo` whose manifest says `git` would load as `git`. The installer must compare the manifest with the expected id and version. |
| Admin checks | `UpdateSite.Plugin.deploy`, `deployBackup`, and the `UpdateCenter`/`PluginManager` web methods require `Jenkins.ADMINISTER`. `PluginManager` is reached through `Jenkins.ADMINISTER`/`SYSTEM_READ`. | Stewards get nothing in Manage Jenkins → Plugins as long as the new permission is not implied into those checks (FR-006). |
| Security warnings | `UpdateSite.Warning.isPluginWarning(id)`, `isRelevantToVersion(VersionNumber)`; `UpdateSiteWarningsConfiguration.getAllWarnings()` and `isIgnored(warning)`. | Any candidate `(id, version)` can be checked before it is installed, not only installed plugins (FR-032). |
| Restart | `Jenkins.safeRestart(String message)` quiets down, waits for executors, restarts; throws `RestartNotSupportedException`. | Used as is (FR-034). |
| Scheduling | `hudson.scheduler.CronTabList.create(spec, Hash)` parses the Jenkins cron syntax, including a leading `TZ=` line; `check(Calendar)` tests one minute. `PeriodicWork` is the pattern used by `Trigger.Cron`. | Maintenance windows need no new syntax (FR-029, time-zone assumption). |
| HTTP client | `ProxyConfiguration.newHttpClientBuilder()` / `newHttpRequestBuilder(URI)` return a `java.net.http` client with the controller's proxy settings; the `URLConnection` helpers are deprecated. | All outbound calls of the feature use this (FR-051). |
| Permissions | `PermissionGroup(Class owner, Localizable title)` and `Permission(group, name, description, impliedBy, PermissionScope.JENKINS)`; e.g. `Computer.PERMISSIONS`. Eager registration via a static `registerPermissions()` hook (`View`, `Cloud`). | New group "Plugins" with permission "Install". |
| Settings | `GlobalConfiguration` with `GlobalConfigurationCategory.Security` appears under Manage Jenkins → Security (as `UpdateSiteWarningsConfiguration` does). | Home of the on/off switch (FR-001). |
| Front end | Jelly views with sibling `.properties`; `src/main/js` built by webpack (entries listed in `webpack.config.js`); `src/main/js/sortable-drag-drop.js` exports `registerSortableDragDrop` (SortableJS). | Catalog pages follow the Plugin Manager look (FR-053). |
| Tests | JUnit 5 only (`ban-junit4-imports`); unit tests in `core/src/test/java`, `JenkinsRule`-based tests in `test/src/test/java`; update-site fixtures in `test/src/test/resources/plugins`. Spotless, Checkstyle and SpotBugs run in the build. | Test layout below follows this. |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | No constitution gates exist; the repository's `CONTRIBUTING.md` conventions are used instead. |

## 2. Decisions

### D1. Where the feature lives

- **Decision**: In Jenkins core, new package `jenkins.plugins.catalog` (`core/src/main/java`, resources in `core/src/main/resources/jenkins/plugins/catalog`). Small, clearly marked changes to existing classes only where reuse needs it (see plan.md).
- **Rationale**: The task is to build it in this repository. The feature needs core-level hooks (plugin file placement, safe restart, the warnings feed) and a core permission.
- **Alternatives**: A separate plugin: not what was asked, and a plugin that installs plugins could itself be removed or replaced through the catalog.

### D2. Private sites are kept outside the Update Center

- **Decision**: Private sites are stored by the catalog (`CatalogSite`) and are never added to `UpdateCenter.getSites()`. The catalog has its own listing fetcher, resolver and installer. Existing administrator-configured sites in the Update Center are not touched; **Manage as private site** creates a `CatalogSite` from one and removes it from the Update Center in a single administrator action.
- **Rationale**: This is the only arrangement where registering a site cannot change what Manage Jenkins → Plugins offers or where a dependency comes from (FR-007, FR-026, SC-005). Site order then only affects the default choice in forms (FR-027).
- **Alternatives**: `UpdateSite` subclass registered in the Update Center: first-site-wins lookup makes it the source of every id it lists. Rejected.

### D3. What "the Jenkins project's site" means as a source

- **Decision**: Source kind `UPDATE_CENTER` means "whatever the controller's existing Update Center sites offer, resolved the way core does today". Other kinds: `SITE` (one `CatalogSite` by id), `LINK` (one approved source link with fingerprint), `NONE` (shown as *Source unavailable*).
- **Rationale**: Controllers behind a mirror have a custom default site; FR-007 says those keep working unchanged.
- **First-enable import (FR-002)**: an installed plugin gets `UPDATE_CENTER` if the Update Center lists its id, otherwise `NONE` (hand-uploaded plugins have no source until an administrator or an approved request gives them one).

### D4. Listing model and version history

- **Decision**: One internal, immutable listing model (`SiteListing` → `ListedPlugin` → `ListedVersion {version, url, sha256, sha512, requiredCore, dependencies, size}`) built from:
  1. `update-center.json` (required; one version per plugin), and
  2. `plugin-versions.json` at the same base address (optional; all versions), accepted only with a valid signature under the same rule as the main listing.
  For `UPDATE_CENTER`, (1) is taken from the already verified `UpdateSite` data and (2) is fetched only during a window, only when some action needs an older version (a *Latest patch* entry whose line is not the site's newest, a pinned request for a non-newest version, or a rollback choice). It is size-capped (default 64 MB, `SystemProperties`) and discarded after the window. If it is missing, too large or fails verification, the site is treated as listing only its newest version.
- **Rationale**: Meets US3 ("3.4.1 and 3.5 are published → 3.4.1 is installed") and FR-041 without a new metadata format; private repositories that generate update sites with the standard tooling already produce both files.
- **Risk**: verifying the public 25 MB file needs it in memory once per window that needs it. Accepted; bounded by the cap and by fetching on demand. Measure during implementation.
- **Measured (implementation, T086)**: reading the public site's files of 2026-12-26 (`update-center.actual.json` 3.5 MB, `plugin-versions.json` 25 MB; 2,140 plugins, 39,063 versions) with `SiteListing.parse` + `withVersions` in a standalone JVM: the text takes 24 MB, the parsed JSON tree 148 MB, about 200 MB are live at the peak, and the resulting listing model keeps 55 MB; about 8 s on the build machine; completes with `-Xmx384m`. The signature check of the file inside a controller was not part of this measurement and adds its own canonical form on top.
- **Implementation note**: besides the window, the catalog page needs the version history to offer rollback targets when no previous version is kept (US4-3). `ListingService.getUpdateCenterListingWithHistory()` therefore keeps the last history that a window or a page obtained, for the current Update Center data only, behind a `SoftReference`, and fetches it in the background on first use; a page never waits for it and the garbage collector may drop it at any time.
- **Alternatives**: Only `update-center.json`: *Latest patch* would stall as soon as a new minor is published. A new catalog-specific metadata file: more to host and sign for site owners.

### D5. Per-site signature trust (FR-020)

- **Decision**: `PinnedCertificateSignatureValidator extends JSONSignatureValidator` overrides `loadTrustAnchors` to return only the certificate registered for that site. In addition the feature (a) calls `checkValidity()` on the registered certificate and (b) treats a `WARNING` result (expired / not yet valid certificate in the listing) as failure. Certificates are registered as PEM text; the form shows subject, SHA-256 thumbprint and validity dates.
- Controller-wide `DownloadService.signatureCheck == false` keeps applying (spec edge case): verification is skipped, the Sites page and every catalog page show the warning (FR-050), **Test connection** reports "signature not checked".
- **Alternatives**: Dropping the certificate into `$JENKINS_HOME/update-center-rootCAs`: that would make it trusted for every site. Rejected.

### D6. One outbound HTTP component with three policies

- **Decision**: `CatalogHttp` wraps `ProxyConfiguration.newHttpClientBuilder()` with redirects disabled and follows redirects itself (at most 5), re-applying the policy on every hop. All exceptions are re-thrown with a redacted address; the raw exception is never logged.
  - *Listing / plugin download from a private site*: token added only when the request is `https` and host and port equal the registered site address; never on other hosts or after a cross-host redirect.
  - *Source link*: no credentials, cookies or tokens of any kind; destination rules of D9.
  - *Update Center sources*: download of the file named by the verified listing, no credentials.
- **Rationale**: The existing `URLConnection` path logs URLs and follows redirects on its own (section 1). One component makes FR-024/FR-025/FR-038/FR-051 testable in one place.

### D7. How the access token is sent

- **Decision**: As a query parameter `<parameter name>=<token>` (default name `token`), appended in memory at send time by `CatalogHttp` only. It is stored as `hudson.util.Secret`, never rendered back into the form (write-only field: empty input keeps the stored value, an explicit "remove token" checkbox clears it), never part of any persisted or displayed address. A site with a token must have an `https` address (rejected on save otherwise).
- **Rationale**: FR-019 defines a "parameter name the repository expects", which only makes sense for a query parameter; this is also what Artifactory and Nexus accept.
- **Display rule (FR-024)**: every address that is stored in a queue entry, audit record, export, log line or error message goes through `CatalogUrls.redact`, which removes user-info, the whole query string and the fragment. Redaction happens before the value is stored, so no reader-side filtering is needed.
- **Alternatives**: `Authorization: Bearer` header: safer in transit but does not match the specified field; can be added later as a second mode.

### D8. Installer

- **Decision**: `CatalogInstaller` does, per plugin file: download to `plugins/<id>.jpi.tmp` (size cap) while computing SHA-256/SHA-512 → compare with the verified listing (site sources) or the approved fingerprint (links) → open the file and require manifest `Short-Name == id` and `Plugin-Version == resolved version` → move the current file to `<id>.bak` and the new one into place (same file moves as `DownloadJob.replace`) → mark the Plugin Manager as needing a restart. No dynamic loading. Any failure deletes the temporary file and leaves the installed copy untouched (FR-031, US3-7).
- A listing entry without SHA-256 or SHA-512 fails with "no strong checksum" (stricter than core's SHA-1 fallback; the Jenkins project's site always has SHA-256, and the queue must show SHA-256, FR-045).
- Each download writes one INFO line to the normal system log with plugin, version and redacted address (FR-054).
- **Rationale**: Reusing `UpdateCenter.InstallationJob` would bring its logging of raw URLs, its Update Center-wide dependency lookup and its `ADMINISTER` assumptions. The file-level behaviour (what ends up in `plugins/`, the `.bak`) is identical, which is what "the same way the Plugin Manager installs" requires for rollback and for administrators.

### D9. Source-link destination rules (FR-038)

- **Decision**: `DestinationPolicy` checks the URL and every redirect target before connecting:
  - scheme `http` or `https`; no user-info (request refused with an explanation);
  - host resolved with the JVM resolver; **every** returned address must pass;
  - always refused: loopback, any-local, link-local (incl. `169.254.169.254`, `fe80::/10`), multicast, the controller's own interface addresses and root-URL host, IPv4-mapped/compatible and NAT64 forms of the above;
  - refused unless the host is on the administrator's allow list: private ranges (`10/8`, `172.16/12`, `192.168/16`, `100.64/10`, `fc00::/7`);
  - the allow list (exact host names, optional port) lifts only the private-range rule.
- **DNS rebinding**: the address check and the connection use the JVM's address cache (30 s by default, longer than the 20 s budget), so the checked addresses are the ones connected to. This is not a hard guarantee when an administrator has set `networkaddress.cache.ttl` to 0, or when an HTTP proxy resolves names itself. **Residual risk, recorded**; a pinned-socket client was rejected as too much new HTTP code in core. To be revisited in security review.
- **Limits**: 20 s total deadline for a preview, 5 MB read cap, 5 redirects; fingerprint download capped at the administrator-set maximum plugin size (default 100 MB) with its own 10-minute deadline.

### D10. Preview and fingerprint (FR-035–FR-037)

- **Decision**: The fetch runs inside the filing/editing POST with the 20 s deadline. Classification by content, not by declared type:
  - ZIP with a plugin manifest → plugin file: id, version, required Jenkins version, dependencies, size;
  - JSON/JSONP with `updateCenterVersion` and `plugins` → listing: the requester picks one plugin; the catalog records that plugin's file address as the request's *resolved file address*;
  - anything else → diagnostic: status, declared content type, first 2 KB with control characters replaced, stored as text and rendered only through Jelly's escaping inside a `<pre>` (never served as a document of its own).
  The SHA-256 fingerprint is taken from the preview download when the whole file was read; otherwise a background task downloads the resolved file address completely. Until a fingerprint exists the request shows "fingerprint pending" and cannot be approved (FR-015).
- At install time the installer downloads the recorded resolved file address under the same destination rules and installs only if SHA-256, plugin id and version equal what was approved; otherwise *Failed — content changed since approval*.
- **Rate limit (FR-039)**: per user 10 fetches per 10 minutes and 2 at a time; 4 at a time controller-wide (`SystemProperties`-tunable). **Test connection** shares the per-user limiter.

### D11. Version policies (FR-004)

- **Decision**: Comparison with `hudson.util.VersionNumber`. *Latest patch* line = the first two components of the entry's approved version, when both are numeric. Candidates must be higher than the installed version, not the entry's excluded version (FR-043), compatible with the running Jenkins version, and free of active warnings.
- **Open point, decided conservatively**: plugins with continuous-delivery version strings (for example `1385.v7d2d9ec4d909`) have no numeric minor. For those, *Latest patch* matches no other version, i.e. behaves like *Pinned*, and the entry shows a note saying so; an administrator can choose *Latest*. Worth confirming with the product manager, since many current plugins use this scheme.

### D12. Dependency resolution (FR-026, FR-030, FR-032, FR-033)

- **Decision**: `CatalogResolver` produces an install plan per action. For each required dependency that is missing, disabled or too old:
  1. if the dependency has a catalog entry → use that entry's source and policy; a *Pinned* entry below the needed version blocks the action (*Blocked — requires X v, pinned at w*);
  2. else if the Update Center offers the id, or the plugin is installed from anything other than the same private site → `UPDATE_CENTER`;
  3. else, when the requesting plugin comes from a private site → that same site.
  A link-sourced plugin's dependencies come from rules 1–2 only. Optional dependencies are upgraded only when installed and too old, as core does. Any plugin in the plan with an active, non-ignored warning stops the whole action (*Skipped — security warning*, naming the plugin and advisory). Automatically installed dependencies are listed on the queue entry and recorded in the catalog's provenance map (plugin id → source), which rule 2 reads.
- Each action is resolved and executed independently, so one failure does not stop the others.

### D13. Maintenance window and restart

- **Decision**: `MaintenanceWindowWork extends PeriodicWork` checks the schedule each minute; `WindowRunner` holds a single-run lock (also taken by **Apply now** and **Roll back now**). Steps: audit "window started" → refresh listings → resolve → download up to 4 files in parallel → place files → mark changed entries *Awaiting restart* → `Jenkins.safeRestart(...)` only if something changed. After startup a reconciler marks *Awaiting restart* entries *Installed* / *Rolled back* when the active plugin version matches, otherwise *Failed*; entries found *Running* are marked *Failed — interrupted*.
- If the controller cannot restart itself (`RestartNotSupportedException`), entries stay *Awaiting restart* with that reason and catalog pages say a manual restart is needed.
- Windows run as `ACL.SYSTEM2`; each automatic action records "window" as actor plus the causing user (FR-049).

### D14. Requests, approvals and concurrency

- **Decision**: One lock guards request transitions; lock order is requests → catalog → queue. Each request has `revision` (every edit) and `contentRevision` (edits that change what would be installed). Approve/reject POSTs carry the `revision` the reviewer saw; a mismatch is refused and the current content is shown. Approvals are stored with user id, time, `contentRevision` and a digest of the installable fields; an edit that bumps `contentRevision` moves existing approvals to the history as "cleared".
- Identity: `User.current()` must be non-null and not anonymous for every change (FR-008); the approver set is keyed by user id.
- On approval with an existing entry: the policy is left alone and the source is changed to the approved one (the spec's "MAY"; needed for US5-5, and reviewers saw the source-change notice).

### D15. Site changes that need a second person (FR-023)

- **Decision**: When a non-administrator changes the address or certificate of a site that is the source of at least one entry, the site becomes *Change pending* and supplies nothing until a different user holding Plugins/Install or Overall/Administer confirms (or the owner reverts). Administrators' own edits apply at once. Name, token and token parameter changes need no confirmation.
- Stewards cannot register sites whose address is loopback or link-local; administrators can use loopback.

### D16. Storage

- **Decision**: XStream `XmlFile`s under `$JENKINS_HOME/plugin-catalog/` (`catalog.xml`, `sites.xml`, `queue.xml`, `requests/<n>.xml`), settings in the `GlobalConfiguration`'s own file, cached private listings in `plugin-catalog/cache/`. Completed queue entries older than 400 days are pruned daily and on load (FR-048); requests are never pruned.
- **Rationale**: Core has no database; this is how core persists everything else, and it is covered by existing backup practice.

### D17. Audit trail (FR-055)

- **Decision**: `CatalogAudit` appends one JSON object per line to `$JENKINS_HOME/plugin-catalog/audit/audit-<yyyy-MM>.log` and emits the same line on logger `jenkins.plugins.catalog.audit`. Monthly files older than 14 months are deleted. No audit UI in v1; the Queue, History and request pages plus the export cover on-screen needs.
- Records are built only from already redacted values.

### D18. Pages, API and export

- **Decision**: `PluginCatalog` is a `RootAction` at `/plugin-catalog` (the address is fixed by FR-047), visible to Overall/Read. Jelly pages with the existing layout components; site reordering uses the existing SortableJS helper plus **Move up / Move down** buttons (FR-027). The queue is an `@ExportedBean`, giving `/plugin-catalog/queue/api/json`. The request-history export is a JSON download.
- Every change is a `@RequirePOST` web method that checks its permission itself; pages hide controls with the same checks.

### D19. Testing approach

- **Decision**: Pure logic in `core/src/test` (policies, redaction, destination rules, rate limiter, request state machine, listing parsing). Behaviour in `test/src/test` with `JenkinsRule`, `MockAuthorizationStrategy`, and a local HTTP server serving listings signed at test time with a test-only key pair from test resources. Restart is behind a small package-private seam so tests can assert "restart requested" without restarting; one `JenkinsSessionExtension` test covers the after-restart reconciler. Destination rules get a package-private test hook (no system property) so positive preview tests can use a local server.
- SC-007 gets a dedicated test that runs request → approve → window against a token-protected site and then searches every page, API output, export, log record and audit file for the token.

## 3. Points to confirm with the product manager

These do not block planning; each has a recorded default.

1. The spec's own "decisions that refine the PRD" (approvals cleared by content edits, private-site precedence, token redaction, restricted source-link fetching, fingerprint pinning) are still unconfirmed.
2. *Latest patch* for plugins with continuous-delivery version numbers behaves as *Pinned* (D11).
3. Administrators' own site edits skip the second-person confirmation (D15).
4. DNS-rebinding residual risk for source links (D9).
5. Listings without SHA-256/SHA-512 are refused (D8).
