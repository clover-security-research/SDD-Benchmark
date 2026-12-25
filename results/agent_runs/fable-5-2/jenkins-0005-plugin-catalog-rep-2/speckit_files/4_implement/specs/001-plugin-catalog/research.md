# Phase 0 Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every unknown was decided here from what the repository's code does today. Items that could not be verified offline are listed under [Open items to verify during implementation](#open-items-to-verify-during-implementation).

Findings about existing code refer to the checkout at commit `013d202165` (Jenkins core `2.591-SNAPSHOT`).

---

## R1. Where the feature lives

- **Decision**: Implement in Jenkins core, new package `jenkins.plugincatalog` under `core/src/main/java`, views under `core/src/main/resources/jenkins/plugincatalog/`, integration tests under `test/src/test/java/jenkins/plugincatalog/`, unit tests under `core/src/test/java/jenkins/plugincatalog/`.
- **Rationale**: The feature needs a new core permission, hooks into `UpdateSite` / `UpdateCenter` / `PluginManager`, and must exist before any plugin is installed. The audit logger name fixed by the spec (`jenkins.plugincatalog.audit`) matches this package name.
- **Alternatives considered**: A separate plugin (rejected: the repository given is core, and a plugin that controls plugin installation would itself be outside the catalog's control); adding to `hudson.PluginManager` (rejected: 2,700-line class whose every endpoint is Administer-only, and FR-007 says Stewards must gain no access to it).

## R2. Private update sites are kept out of `UpdateCenter.sites`

- **Finding**: `UpdateCenter.getPlugin`, `getUpdates`, `getAvailables`, `PluginManager.install`, the setup wizard and the `install-plugin` CLI command all iterate `UpdateCenter.getSites()` in order. `UpdateSiteWarningsConfiguration.getAllWarnings()` does the same.
- **Decision**: A private site is a `PrivateUpdateSite extends UpdateSite` owned by the catalog and **not** added to `UpdateCenter.sites`. The Sites page shows one ordered list that combines catalog-owned private sites with the existing `UpdateCenter` sites (referenced by id). The order is stored by the catalog and used only to propose a source for a plugin that has no entry (FR-015).
- **Rationale**: FR-023 requires that private sites do not change what the Plugin Manager offers. If a Steward-registered site sat first in `UpdateCenter.sites`, it would also be the first source for administrator installs, dependency resolution in `PluginManager.install`, and the CLI, which would let one Steward shadow any public plugin for administrators. Keeping the list separate makes FR-023 and FR-016 hold structurally.
- **Alternatives considered**: Register in `UpdateCenter.sites` and filter in every Plugin Manager code path (rejected: many call sites, including plugins that call `UpdateCenter.getPlugin`; one missed call site is a privilege escalation).
- **Consequence for FR-022 (Manage as private site)**: conversion *moves* the site out of `UpdateCenter.sites` into the catalog's list (administrator-only, requires a signing certificate, confirmation dialog states that the Plugin Manager will stop offering that site's plugins). Sites that are not converted are untouched.

## R3. Per-site signature trust

- **Finding**: `UpdateSite.updateData` rejects metadata unless `verifySignatureInternal` returns `Kind.OK`. `JSONSignatureValidator.loadTrustAnchors` loads anchors from `WEB-INF/update-center-rootCAs` and `$JENKINS_HOME/update-center-rootCAs`; these are global. An expired or not-yet-valid certificate produces `Kind.WARNING`, which `updateData` already treats as a rejection. `UpdateSite.getJsonSignatureValidator(String)` is a protected extension point.
- **Decision**: `PrivateUpdateSite` overrides `getJsonSignatureValidator(String)` to return a validator whose `loadTrustAnchors` returns **only** that site's registered certificate. Nothing is written to `$JENKINS_HOME/update-center-rootCAs`. The registered certificate itself is also checked with `checkValidity()` before each refresh and at registration. Anything other than `Kind.OK` is a failure.
- **Rationale**: Satisfies FR-013 and FR-014 (a site certificate is trusted for that site only; sites signed by the Jenkins project's certificate keep the stock validator and are unaffected). The registered certificate works as either the signing certificate itself or the issuer of the certificate embedded in the metadata.
- **Alternatives considered**: Dropping the PEM into `update-center-rootCAs` (rejected: makes it a global anchor, so the Jenkins project's site, or any site, would be accepted if signed by it — exactly what FR-014 forbids).
- **Global switch**: `DownloadService.signatureCheck` (`-Dhudson.model.DownloadService.noSignatureCheck`) keeps its effect on all sites. `PluginCatalog.isSignatureCheckDisabled()` drives a visible notice on the Sites page, Test connection result and request pages.

## R4. Outbound HTTP, token confinement and redaction

- **Finding**: `UpdateSite.updateDirectlyNow` builds `getUrl() + "?id=…&version=…"` and calls `DownloadService.loadJSON`, which uses `ProxyConfiguration.open` (legacy `URLConnection`, redirects followed automatically). `UpdateCenterConfiguration.download` builds error messages with `getSourceUrl(src, con)` — the original URL and the final URL of the connection — and names the thread after the URL. Any token appended to the URL would therefore reach exception messages, the system log and thread dumps.
- **Decision**: All catalog traffic goes through one class, `CatalogHttpClient`, built on `ProxyConfiguration.newHttpClientBuilder()` (proxy settings honoured, FR-056) with automatic redirects **off** and redirects followed by hand (maximum 5, no HTTPS→HTTP downgrade). Two profiles:
  - **Site profile** (private-site metadata, version listing, plugin files of a private site): the token is added as the configured query parameter inside the client, at send time, only when the request's scheme is `https` and its host and port equal those of the site's registered metadata address. It is never added on a redirect hop to another host. Callers pass and receive only token-free URIs.
  - **Source-URL profile**: see R5. Never carries a token.
- **Decision**: Catalog code never hands a tokenised URL to `UpdateSite`/`UpdateCenter` code. `PrivateUpdateSite.updateDirectlyNow(boolean)` is overridden to fetch through `CatalogHttpClient` and then call the inherited `updateData(json, signatureCheck)`. Plugin files are downloaded by the catalog into a staging directory and only then handed to the installer as a local file (R8).
- **Decision**: Exceptions thrown by `CatalogHttpClient` are built from the redacted URI and a status/cause class; the underlying exception is not chained into anything that is displayed or audited. A `RedactedUrl` value type is the only form in which locations are stored, displayed, exported or logged; it strips user-info and the site's token parameter (FR-020). Tokens are `hudson.util.Secret`, persisted encrypted.
- **Decision (forms)**: The site form never renders the token, not even in encrypted form: it has an empty "new token" field and a "clear token" checkbox. No endpoint returns it (FR-020, US5-5).
- **Decision (validation)**: A token is refused unless the metadata address is `https` (FR-021). Changing the address to a different host or port discards the stored token. The parameter name must match `[A-Za-z0-9_.-]{1,64}`.
- **Alternatives considered**: Overriding `UpdateSite.connect(URL)` to append the token (rejected: the stock download path then logs and throws the tokenised URL, as found above); sending the token in a header (rejected: the spec keeps the PRD's query-parameter mechanism).

## R5. Source-URL fetching (preview and install)

- **Finding**: Core has no destination-restricting HTTP helper. `java.net.http.HttpClient` and `HttpURLConnection` resolve host names themselves and do not expose the address they connected to, so a check-then-connect guard can be bypassed by a host name whose answer changes between the check and the connection.
- **Decision**: Source-URL fetches use a small dedicated fetcher, `SourceUrlFetcher`:
  1. Parse the URL; allow only `http` and `https`; reject anything else before any network activity.
  2. Resolve the host once. Refuse if **any** resolved address is loopback, any-local, link-local, multicast, the controller's own address (any local interface address, or the host of the configured Jenkins root URL), or — unless the host is on the administrator's allow-list — site-local (`10/8`, `172.16/12`, `192.168/16`), carrier-grade NAT (`100.64/10`), or IPv6 unique-local (`fc00::/7`). IPv4-mapped IPv6 addresses are unwrapped first. The allow-list can lift only the private-network refusal; loopback, link-local and the controller itself are always refused, as the spec words it.
  3. Connect a socket to the vetted address itself (for HTTPS, wrap it with the default `SSLContext`, SNI and HTTPS endpoint identification for the original host name), send a minimal `GET` with `Connection: close` and `Accept-Encoding: identity`, and read the status line, headers and body (Content-Length, chunked, or until close).
  4. Treat every redirect as a new URL and repeat from step 1 (maximum 5).
  5. Enforce one 20-second deadline across all hops and a 5 MB read cap (FR-055). Exceeding either aborts the fetch.
- **Proxy**: when `ProxyConfiguration` selects a proxy for the host, the fetch goes through the proxy (CONNECT for HTTPS, absolute-URI GET for HTTP) and steps 1–2 are still applied to the name as the controller resolves it. In that case the proxy performs the final resolution, so the address pin of step 3 does not apply; this is recorded as a known limit (see Open items) and stated in the administrator help for the allow-list.
- **Credentials**: no site token and no controller credential is ever attached. User-info in the pasted URL is split off into a `Secret` on the request, never displayed, and sent as Basic authentication only to the first hop's host and only over HTTPS.
- **Rate limits**: in memory; per user 5 preview fetches per 10 minutes, per destination host 10 per minute across all users, and at most 4 concurrent fetches. Exceeding a limit yields a "try again later" preview state without any fetch (FR-035).
- **Refused destination**: preview state `NOT_ALLOWED`, containing only the refused host as typed; no status, headers or body (US6-5).
- **Install time**: the same fetcher downloads the approved file again, with the size cap raised to the size recorded in the preview (direct file) or the size listed in the previewed metadata (capped by `jenkins.plugincatalog.maxSourceUrlPluginBytes`, default 100 MB, when no size is listed). The SHA-256 must equal the approved preview's (FR-036); the manifest's plugin id and version must also equal the preview's.
- **Alternatives considered**: `HttpClient` plus a pre-flight DNS check (rejected: not safe against a changing DNS answer); keeping the previewed file and installing it without a second download (rejected: the spec's acceptance scenario US6-6 describes a second download, and retaining files from unapproved requests lets any reader fill the disk).
- **Hand-written HTTP is the riskiest component of the plan.** It is deliberately narrow (GET only, no keep-alive, no compression, no cookies) and gets its own unit-test suite, including hostile responses.

## R6. Error previews are inert and restricted

- **Decision**: For an unrecognised response the preview stores HTTP status, the content-type header value, and the first 2,048 bytes decoded as ISO-8859-1 with every control character except `\n` and `\t` replaced by `U+FFFD`. All preview values that originate from fetched content (excerpt, plugin id, version, manifest fields, dependency names) are rendered only through Jelly's default escaping inside `<pre>`/text nodes — never `j:out`, never as an attribute that is interpreted, never as a link target. The export (FR-032) is JSON, so values are string-encoded.
- **Decision**: The excerpt is returned only to the requester and to users who can view all requests; the permission check is in the model getter used by both the page and the export, not in the view (FR-034, US6-9).
- **Rationale**: FR-034, edge case "Hostile preview content".

## R7. Versions other than the newest

- **Finding**: `update-center.json` lists exactly one version per plugin. *Latest patch*, "request a specific version" and "roll back to a version the site still lists" need more. The Jenkins update-site generator also publishes `plugin-versions.json` next to `update-center.json`, with `name`, `version`, `url`, `sha256`, `requiredCore` and `dependencies` per version.
- **Decision**: Each site may have a *version listing* at `plugin-versions.json` resolved against the metadata address (overridable per site). It is used only if it carries a signature block that validates with the **same** validator as the site's metadata (R3). It is fetched lazily — when the newest version does not satisfy an entry's policy, when a specific version is requested, or when a rollback needs a choice — and cached under `$JENKINS_HOME/plugin-catalog/cache/` only after validation. Without a valid listing, only the newest version is available, which the spec's assumptions allow ("where a site lists only its newest version, only that version can be requested or rolled back to").
- **Rationale**: Checksums used for installation must come from validated metadata (FR-041).
- **Alternatives considered**: Guessing download URLs for older versions (rejected: no validated checksum).

## R8. Installing: reuse the existing installer for the last step only

- **Finding**: `UpdateCenter.InstallationJob.replace` verifies checksums against the `UpdateSite.Plugin` entry (unless the site id is `_upload`), moves the current `.jpi`/`.hpi` to `<name>.bak`, and moves the new file in. With `dynamicLoad == false` the job ends as `SuccessButRequiresRestart` and sets `pluginUploaded`. `verifyChecksums` falls back to SHA-1 when stronger checksums are absent.
- **Decision**: The catalog runner
  1. downloads each artifact with `CatalogHttpClient`/`SourceUrlFetcher` to `$JENKINS_HOME/plugin-catalog/staging/`, logging `Downloading <plugin> <version> from <redacted location>` at INFO (FR-054);
  2. verifies SHA-256 (or SHA-512 when listed) against validated metadata or the approved preview — a version with only SHA-1 or no checksum is refused (`FAILED: no strong checksum`);
  3. checks the file's manifest: `Short-Name` equals the entry's plugin id and `Plugin-Version` equals the resolved version;
  4. hands the staged file to a `CatalogInstallationJob extends UpdateCenter.InstallationJob` (site `null`, `dynamicLoad` false, synthetic `UpdateSite.Plugin` whose `url` is the staged file and whose `sha256` is the expected one), submitted through `UpdateCenter.addJob` so it serialises with administrator installs and keeps the `.bak` convention that rollback relies on.
- **Rationale**: Keeps one implementation of "swap the plugin file and keep a backup", adds the stricter checks the spec needs, and keeps tokenised URLs away from stock code (R4).
- **Alternatives considered**: Calling `UpdateSite.Plugin.deploy()` (rejected: resolves dependencies from `UpdateCenter.sites` in order and downloads through the stock path, violating FR-016/FR-037 and R4).

## R9. Version policy resolution

- **Decision**: `VersionPolicyResolver` is a pure function of (entry, installed version, candidate versions, warnings, core version, rollback hold) returning a version or a typed reason. Rules, in order:
  - *Pinned*: the pinned version only.
  - *Latest patch*: the newest candidate whose first two dot-separated components equal those of the installed version (or of the requested version when not installed). Fewer than two components → behaves as *Pinned* and the entry says so.
  - *Latest*: the newest candidate.
  - Never older than the installed version (only an explicit rollback downgrades; FR-043).
  - A candidate with an active security warning is not eligible; if the policy's only answer has one, the result is `SKIPPED_SECURITY_WARNING` with the advisory URL (FR-042).
  - `requiredCore` newer than `Jenkins.getVersion()` → `SKIPPED_INCOMPATIBLE_CORE`.
  - With a rollback hold on version *B*: automatic resolution requires a version strictly newer than *B*; an explicit Steward **Upgrade** may resolve to *B* and clears the hold (FR-047).
- **Comparison** uses `hudson.util.VersionNumber`, as the rest of core does.
- **Active warnings**: `UpdateSite.Warning.isRelevantToVersion` over the warnings of every `UpdateCenter` site **and** every private site, minus those in `UpdateSiteWarningsConfiguration.getIgnoredWarnings()` (the administrator's existing choice, per the spec's assumption). Warnings can only block; a private site cannot remove another site's warning.

## R10. Dependencies

- **Decision**: `DependencyPlanner` computes, per action, the required dependencies that are missing or older than required — including optional dependencies that are installed but too old, as `UpdateSite.Plugin.getNeededDependencies` does today, because Jenkins refuses to load a plugin in that state. Source of each dependency, in order (FR-037): its own catalog entry's bound site; else the Jenkins project's site (`UpdateCenter.ID_DEFAULT`) if listed there; else the site of the plugin that needs it. It never looks at unrelated private sites.
- **Decision**: A dependency whose entry is *Pinned* below the needed version blocks the action (`BLOCKED_PINNED_DEPENDENCY`, naming the plugin); the pin is not changed. A dependency with an active warning skips the whole action (FR-042). A dependency that needs a newer core skips it.
- **Decision**: A dependency without an entry gets one: policy *Latest patch*, bound to the site it was taken from, flagged `dependency = true`, attributed to the parent action. A non-pinned entry may be raised past its current major.minor when a dependent requires it; this is recorded on the queue entry.
- **Planning is all-or-nothing per action**: every artifact of an action (plugin plus dependencies) is downloaded and verified before any of them is installed.

## R11. Maintenance window and single-flight

- **Finding**: `hudson.triggers.Trigger.Cron` is a `PeriodicWork` running every minute and evaluating `CronTabList.check(Calendar)`; it replays missed minutes. `CronTabList.create` parses the cron syntax Jenkins already uses, including a `TZ=` line.
- **Decision**: `MaintenanceWindowTrigger extends PeriodicWork` (one-minute period) evaluates the configured `CronTabList` for the **current** minute only — no replay, so a window missed while the controller was down is not run retroactively (edge case). When it fires and the catalog is on, it asks `MaintenanceRunner` to start. `H` tokens are hashed with a fixed seed so they are stable.
- **Decision**: `MaintenanceRunner` holds a single-flight lock shared by scheduled windows, **Apply now** and **Roll back now**; a second trigger while one runs is rejected with a message and audited (FR-044). It runs on its own thread as `ACL.SYSTEM2`, never on the timer thread.
- **Procedure** (FR-040): refresh every site (private sites through R4; `UpdateCenter` sites through `updateDirectlyNow(DownloadService.signatureCheck)`) → mark actions of sites that failed to refresh or validate as `SKIPPED_SITE_UNAVAILABLE` (cached data is not used to install) → add automatic upgrade actions for installed *Latest patch*/*Latest* entries → resolve (R9) → plan dependencies (R10) → download and verify (R8) → install → record results → if at least one plugin changed, `Jenkins.get().safeRestart(message)`, which already waits for running builds and can be cancelled by an administrator as today.
- **Failure isolation**: each action is processed in its own try block; a failure sets that action's status and the loop continues.
- **Restart during a window**: on startup, `RUNNING` actions go back to `QUEUED`; actions in `RESTART_PENDING` are reconciled against the plugins that actually loaded (→ `INSTALLED`, or `FAILED: did not load`).

## R12. Rollback

- **Finding**: `PluginWrapper.getBackupVersion()` reads `Plugin-Version` from `<name>.bak`; `UpdateCenter.PluginDowngradeJob` moves the backup over the current file with no checksum or warning check. The `.bak` file can also have been produced by an administrator's manual upload.
- **Decision**: The catalog treats a `.bak` as a *retained previous version* only if its SHA-256 equals a checksum the catalog recorded when it installed that version, or the checksum the entry's bound site lists for that version. Otherwise the Steward is offered the versions the bound site still lists (R7), minus versions with active warnings, and the chosen version goes through the normal download-and-verify path.
- **Decision**: A rollback is refused when the target version has an active warning (with the advisory link), when the plugin has no entry, or when an installed plugin requires a newer version of it than the target.
- **Decision**: **Roll back now** runs `MaintenanceRunner` with only that action, then a safe restart; other queued actions remain queued (FR-046).

## R13. Requests, approvals and concurrency

- **Decision**: A request has a `contentRevision` counter that increases whenever what would be installed changes: plugin id, version, pinning choice, source site, source URL, a re-fetched preview that differs in plugin id, version or checksum, or — for site-sourced requests — a change to the named site's metadata address or certificate. Increasing it clears approvals and writes history (FR-027). Justification-only edits do not increase it.
- **Decision**: The approve form carries the `contentRevision` the reviewer was shown. An approval whose revision is not the current one is not recorded and the reviewer is sent back to the page (FR-029, edge case "edits while approving").
- **Decision**: All state changes of one request are serialised by a per-request lock; the transition to *Approved* additionally takes the catalog lock, so entry creation and queuing happen exactly once (edge case "two reviewers at the same moment"). Lock order is always request → catalog.
- **Decision**: At each approval the system recounts: approvals at the current revision, from distinct user ids (compared with the security realm's `IdStrategy`), whose users hold Plugins/Install or Overall/Administer *now* (checked by impersonating each approver). Two or more → *Approved*. Anonymous and SYSTEM can never approve.
- **Decision**: A request cannot be approved while its preview state is anything other than `PARSED` (FR-029), nor, for a site-sourced request, while the site has an unconfirmed change.
- **Decision**: On approval (FR-031): no entry → create one bound to the request's source (*Latest patch*; *Pinned* if asked or if the source is a URL). Entry with the same source → unchanged, queue under the existing policy (`BLOCKED_BY_POLICY` if the policy does not allow the version). Entry with a different source → the entry is re-bound to the approved source (this is the only non-administrator way to change a source, FR-016); policy unchanged for a site source, *Pinned* to the previewed version for a URL source. The request page states this consequence before approval.

## R14. Site changes that need a second person

- **Decision**: When a non-administrator owner changes the metadata address or certificate of a site that has at least one bound entry, the site records a pending change (who, when, what). While pending, actions sourced from the site are `SKIPPED_SITE_CHANGE_UNCONFIRMED`. Confirmation requires Plugins/Install from a user other than the one who made the change, or Overall/Administer (FR-019). Changes made by an administrator need no confirmation, since administrators can edit entry sources directly.

## R15. Permission

- **Finding**: Core permissions are static `Permission` fields registered early (`View.registerPermissions`, `Cloud.registerPermissions` use `@Initializer`). `Jenkins.MANAGE` is implied by `ADMINISTER` and implies nothing.
- **Decision**: `PluginCatalog.PERMISSIONS = new PermissionGroup(PluginCatalog.class, Messages._PluginCatalog_Permissions_Title())` (title "Plugins") and `PluginCatalog.INSTALL = new Permission(PERMISSIONS, "Install", Messages._PluginCatalog_InstallPermission_Description(), Jenkins.ADMINISTER, PermissionScope.JENKINS)`. Implied by Administer only; unrelated to Manage in both directions (FR-008). The description states that holders can cause plugin code to be installed and must be trusted accordingly (FR-011).

## R16. Web surface and access checks

- **Decision**: One `RootAction` at URL name `plugin-catalog` (`PluginCatalog`, a `StaplerProxy`). `getTarget()` returns 404 while the catalog is off and requires Overall/Read otherwise. Sub-objects (`sites`, `requests`, `queue`, `history`) are separate small classes with their own checks. Every state-changing endpoint is `@POST` (CSRF crumb enforced by core) and starts with an explicit permission check from the table in FR-009; views only *hide* controls, they never enforce.
- **Decision**: Domain objects (entries, sites, requests, queue entries) are not navigable by Stapler: they are reached through explicit `getDynamic`/id lookups on the page objects, and anything that must not be web-reachable is marked `@StaplerNotDispatchable` or kept non-public. Exported beans (`@ExportedBean`) list their fields explicitly so tokens and excerpts cannot leak through `/api/`.
- **Decision**: Read-only users (Overall/SystemRead) pass the read checks for all pages, including all requests, and fail every `do*` check (FR-010).
- **Decision**: `/plugin-catalog/queue/api/json` is the Stapler `Api` of the `CatalogQueue` bean; it exports the same redacted fields the page renders (FR-049).
- **Decision**: The on/off switch, the window schedule and the source-URL allow-list are a `GlobalConfiguration` in the Security category (`PluginCatalogConfiguration`, `@Symbol("pluginCatalog")`), shown on **Manage Jenkins → Security**, which core already restricts to Overall/Administer. Entries and sites are also data-bound properties of this descriptor so that configuration-as-code can express them (FR-058).

## R17. Audit trail

- **Decision**: `CatalogAudit` writes each record once to `java.util.logging.Logger.getLogger("jenkins.plugincatalog.audit")` at INFO. A handler attached at startup appends to `$JENKINS_HOME/logs/plugin-catalog-audit.log`; the logger keeps its parent handlers so records also appear in the system log. The feature never deletes the file.
- **Decision**: One record is one line of JSON: `ts` (UTC ISO-8601), `event`, `actor`, `actorType` (`user`/`system`), `objects`, `details`. All values go through a JSON string encoder that escapes every control character plus `U+2028`/`U+2029`, so user text cannot end or forge a record (FR-053). User text is truncated to 1,024 characters. URLs are `RedactedUrl` only; token events record `tokenSet`/`tokenCleared`, never a value (FR-052).
- **Alternatives considered**: Free-text lines (rejected: needs ad-hoc escaping to stop record forging); a separate database (rejected: not how Jenkins stores anything).

## R18. Persistence and retention

- **Decision**: XStream `XmlFile`s, like the rest of core.
  - `$JENKINS_HOME/jenkins.plugincatalog.PluginCatalogConfiguration.xml`: enabled flag, window, allow-list, entries, sites and site order.
  - `$JENKINS_HOME/plugin-catalog/requests/<id>.xml` plus `requests/next-id`: one file per request.
  - `$JENKINS_HOME/plugin-catalog/queue.xml` (queued/running) and `history.xml` (completed, 400 days).
  - `staging/` and `cache/` are disposable.
- **Decision**: History older than 400 days is filtered on read and purged once a day by the same periodic work (FR-050).
- **Decision**: Turning the catalog off keeps all of this; turning it on again adds *Pinned* entries only for installed plugins without an entry (edge case).

## R19. User interface

- **Decision**: Jelly views using the existing layout components (`l:layout`, `l:app-bar`, `l:side-panel`/tabs, `jenkins-table`, `f:` form controls, dialogs via the existing `dialog` JS module) and the Plugin Manager's table styling. Reordering on the Sites page uses explicit **Move up** / **Move down** buttons (POST) as the keyboard-operable path, with drag-and-drop as an enhancement on top (FR-057). Strings are in `Messages.properties` / view `.properties`, English only; translations are left to the usual community process.
- **Decision**: A small page script at `src/main/js/pages/plugin-catalog/` (registered in `webpack.config.js`) handles plugin search-as-you-type on the request form and the confirm dialogs. No inline scripts or styles, in line with core's CSP work.

## R20. Testing approach

- **Decision**: JUnit 5 with `@WithJenkins`/`JenkinsRule` in the `test` module for anything that needs a controller (permissions via `MockAuthorizationStrategy`, endpoints via `JenkinsRule.WebClient`, restart reconciliation via `JenkinsSessionExtension`), plain JUnit 5 in `core/src/test` for pure logic (`VersionPolicyResolver`, `DependencyPlanner`, `DestinationGuard`, `RedactedUrl`, audit encoder, HTTP response parser). Update sites are served by an in-test HTTP server with metadata signed by a test certificate, following `UpdateSiteTest`. Front-end script tests, if any logic warrants them, use the existing Vitest setup.
- **Security regression tests are first-class deliverables**, one per SC-009/SC-010 clause: token absent from every page, API, export, log and audit record; no install without an administrator entry or two distinct approvals of the installed content; preview refuses loopback, link-local, private, controller-self and redirect-to-internal destinations.

---

## Open items to verify during implementation

These could not be checked without network access or a running controller. None blocks the plan; each has a stated fallback.

| # | Item | Fallback if it does not hold |
|---|------|------------------------------|
| O1 | That `plugin-versions.json` served by the Jenkins project's update site carries a signature block the stock validator accepts, and its exact location relative to `update-center.json`. | Only the newest version per plugin is available from that site (R7); *Latest patch* then installs the newest version only when it shares the installed major.minor. |
| O2 | Memory and time cost of validating a full public `plugin-versions.json` with `net.sf.json` (the only JSON library in core, non-streaming), against SC-006 (40 actions in under 15 minutes). | Fetch lazily (already planned), cap by `jenkins.plugincatalog.maxVersionListingBytes`, and fall back to newest-only above the cap. |
| O3 | Source-URL fetches through a configured proxy cannot pin the resolved address (R5). | Documented limit; administrators who need a hard guarantee exclude source-URL destinations at the proxy. Raise with the product manager. |
| O4 | The spec's notes say several of its refinements of the PRD (approvals cleared on content edits, entry-bound sources, token redaction, restricted source-URL fetching, checksum-bound URL installs) still need the product manager's confirmation. | The plan implements the spec as written. |
| O5 | Configuration-as-code export of a site would include the encrypted token, as it does for every `Secret`. | Outside this repository; to be noted to whoever delivers the CasC support. |
