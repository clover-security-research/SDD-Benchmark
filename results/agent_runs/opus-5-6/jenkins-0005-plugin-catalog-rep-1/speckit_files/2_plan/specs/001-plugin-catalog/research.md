# Research: Plugin Catalog & Self-Service Plugin Requests

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Findings come from reading this checkout (core 2.591). Items marked **verify** could not be executed here (no JDK or Maven in the planning environment) and must be settled by the first test written for that area.

## R1. Where the feature lives

- **Decision**: In Jenkins core, new package `jenkins.plugins.catalog`, with small changes to `hudson.PluginManager` and `hudson.model.UpdateCenter`. All new types are `@Restricted(NoExternalUse.class)`, except the permission constants.
- **Rationale**: The spec targets a weekly and LTS core release and puts settings on the core Security page. `jenkins.plugins` already exists (`DetachedPluginsUtil`). Restricting types keeps the API free to change.
- **Alternatives**: A plugin (contradicts the release targets; it would also be managing its own upgrade). Adding to `PluginManager` directly (already over 2,700 lines).

## R2. Permission

- **Decision**: In `PluginManager`, add `PermissionGroup PLUGINS` (owner `PluginManager.class`, title "Plugins") and `Permission INSTALL_PLUGINS` named `Install`, implied by `Jenkins.ADMINISTER`, scope `JENKINS`. Resulting id: `hudson.PluginManager.Install`.
- **Rationale**: `PluginManager` is loaded before any authorization strategy is deserialized, so the permission is always registered in time. No existing group uses that owner class. `PLUGINS` must be declared before `INSTALL_PLUGINS`.
- **Note**: `Jenkins.SYSTEM_READ` is only grantable when `jenkins.security.SystemReadPermission=true`. This feature does not change that; the guide must mention it.

## R3. Private sites are not `UpdateCenter` sites

- **Decision**: Store private sites in the catalog configuration. Never add them to `UpdateCenter.getSites()`.
- **Rationale**: That list feeds the Plugins page, core upgrades (`getCoreSource`), tool installers (`DownloadService`), `UpdateSiteWarningsConfiguration.getAllWarnings()` and the `/updateCenter` API. Staying out of it satisfies FR-014 by construction instead of by filtering each consumer, some of which are in plugins.
- **Consequence**: **Manage as private site** removes the site from `UpdateCenter`, so its plugins leave the Plugins page. The confirmation dialog says so. Entries bound to the site are rebound to the new identity, because an administrator performs the conversion.
- **Alternatives**: An `UpdateSite` subclass in the list with filters (one missed consumer breaks the guarantee).

## R4. Signature verification for private sites

- **Decision**: New `PinnedSignatureVerifier`. It requires `signature.certificates[0]` to be byte-equal (DER) to the registered certificate, the certificate to be currently valid, and `correct_digest512` and `correct_signature512` to match, using the same canonical JSON form as today.
- **Rationale**: `JSONSignatureValidator` trusts every CA in `WEB-INF` and `$JENKINS_HOME/update-center-rootCAs`, accepts SHA-1-only signatures, and on a digest mismatch logs the entire document at SEVERE, which could expose a token echoed by a site (FR-016). Subclassing can change only the trust anchors. Exact equality also stops a registered public CA certificate from authorising everything that CA issued.
- `DownloadService.signatureCheck=false` skips verification here too (FR-057). Existing sites keep `UpdateSite.updateDirectlyNow()` unchanged.
- **Alternatives**: Override `loadTrustAnchors` (issues above; PKIX handling of a leaf used as its own anchor is also unclear).

## R5. Outbound HTTP for untrusted or token-bearing URLs

- **Decision**: One small internal GET-only client, `SafeHttpClient`, for private sites and source URLs. For each hop it: parses the URL; resolves the host once; checks **all** resolved addresses against an `AddressPolicy`; connects a socket to a checked address; for HTTPS layers TLS with SNI and hostname verification for the original host; sends a GET with `Connection: close`; reads status, headers and a bounded body (Content-Length or chunked). Redirects are followed by the client, at most 5, repeating every check.
- **Rationale**: FR-040 applies the rule to the address actually contacted. `java.net.http.HttpClient` and `HttpURLConnection` resolve names themselves, so check-then-connect is open to DNS rebinding, and neither offers a per-request resolver. `HttpURLConnection` also logs request URLs through a `java.util.logging` logger that an administrator can enable, which breaks "at any log level" (FR-016).
- **Proxy**: Uses `ProxyConfiguration.createProxy(host)`, so `noProxyHost` applies: absolute-form requests for HTTP, `CONNECT` for HTTPS, Basic proxy authentication (all that `java.net.http` supports as well). Through a proxy the controller cannot see the target address, so source URLs are limited to listed hosts. For private sites, literal addresses and locally resolvable names are still checked; otherwise the request proceeds, as FR-020 does not limit them to listed hosts.
- **Errors**: `FetchException` carries a reason code, optional HTTP status and a redacted address. It never wraps a cause whose message may contain a URL.
- **Alternatives**: Apache HttpClient 5 with a custom `DnsResolver` (core libraries are visible to every plugin, so adding one is a compatibility risk); JVM-wide `InetAddressResolverProvider` (global effect); relying on the JVM DNS cache (depends on configuration and is racy).

## R6. Address rules

| Class | Private sites | Source URLs |
|---|---|---|
| Loopback, unspecified, any address of a local network interface | refuse | refuse unless host listed |
| Link-local, and known metadata addresses outside it (`100.100.100.200`, `168.63.129.16`, `fd00:ec2::254`) | refuse | refuse unless host listed |
| RFC 1918, unique-local IPv6, `100.64.0.0/10` | allow | refuse unless host listed |
| Multicast, reserved, benchmarking, documentation ranges | refuse | refuse unless host listed |
| Global unicast | allow | allow |

IPv4 embedded in IPv6 (mapped, compatible, NAT64 `64:ff9b::/96`, 6to4) is unwrapped and checked again. Listed hosts are exact names with an optional port, no wildcards.

**One generic refusal**: refused addresses and names that do not resolve give the same message, so internal names cannot be probed. Previews are asynchronous; these two results are published at a fixed 3 seconds after the start, and DNS lookup is capped at 2 seconds, so timing gives nothing away.

## R7. Tokens

- **Decision**: Store as `hudson.util.Secret`. Require HTTPS and at least 8 characters. Attach the token only when a hop's scheme, host and effective port equal those of the registered URL. Refuse a cross-origin redirect whose location contains the token (raw or URL-encoded).
- After verification, remove every occurrence of the token from metadata strings before storing. The stored form is stamped with the URL, certificate fingerprint and verification time, and is discarded on load if these no longer match the site.
- The edit form never receives the token, not even encrypted. It shows "A token is saved" with **Replace** and **Remove**. A blank value keeps it, unless the origin changed. **Test connection** may use the saved token only if the origin is unchanged.
- **Alternatives**: `<f:password>` round trip (returns the encrypted value to the browser, contrary to FR-016).

## R8. Installing files

- **Decision**: A catalog-specific installer: download and verify all files of an action to staging names in the plugins directory (`<id>.catalog-tmp`), then move them into place, dependencies first, keeping `.bak` as core does. If a move fails, restore the files already moved. Moves run on the existing single-thread installer executor through a new restricted `UpdateCenter.runExclusively(Callable)`, so they cannot interleave with administrator installs.
- **Rationale**: `UpdateCenter.InstallationJob` cannot be reused safely:
  - `plugin.url` is exported by `/updateCenter/api`, put in thread names, error messages and logs;
  - `addJob` contacts the `connectionCheckUrl` chosen by the site;
  - `Plugin.deploy()` requires Overall/Administer and resolves dependencies through `getNeededDependencies()`, which searches **all** sites;
  - `verifyChecksums` falls back to SHA-1, and compares Base64 digests ignoring case.
- For existing sites the installer still calls `UpdateSite.preValidate` and `connect`, so custom site types keep their authentication hooks.
- Digests are decoded and compared as bytes. If a site provides both SHA-512 and SHA-256, both must match.
- Installed versions are read from the files on disk, because an administrator's install may be waiting for a restart. They are read again just before moving files.
- **Ids**: Plugin ids from metadata become file names. Accept only `[A-Za-z0-9][A-Za-z0-9._-]*`, require exact equality between approved id, metadata key, metadata name and manifest `Short-Name`, and refuse an id that differs from an installed one only by case.
- Development plugins (`.jpl`/`.hpl`) are never replaced. Bundled plugins are pinned with `doPin()` as today.

## R9. Dependency resolution

- **Decision**: `InstallPlanner` builds the plan. For each required dependency (including implied ones from `DetachedPluginsUtil`), and each installed optional dependency that is too old:
  1. It has a catalog entry: use only that entry's source. *Unassigned* or *Source missing* blocks the action.
  2. No entry: use the Jenkins project's site if it lists the id; otherwise the requesting plugin's own site.
- **Rationale**: FR-034 allows either source in case 2. Preferring the Jenkins project's site stops a private site from replacing an uncatalogued public plugin just by listing it.
- **Policies**: Any pin is a ceiling. A first-activation pin may be raised only by an approved request, only to the version shown to its reviewers. A dependency under *Latest patch* may move beyond its minor version when required, since plugin and source are both approved; its approved version then moves too, and this is audited.
- Also blocked: a disabled dependency (an administrator must enable it), a required core newer than the running one, dependency cycles, and automatic plans that need a version previously rolled back.
- Plans share a simulated installed state, so 40 actions with common dependencies fetch each file once.

## R10. *Latest patch* comparison

- **Decision**: Take up to two leading dot-separated numeric parts of each version. They must be equal in number and value. Ordering uses `hudson.util.VersionNumber`. Examples: 3.4 → 3.4.1 yes; 3.4 → 3.5 no; 5.7.0-nw3 → 5.7.1-nw1 yes; 760.v1 → 771.v2 no.
- The approved version, not the installed one, is the base, so repeated upgrades cannot drift.
- **verify**: `VersionNumber` ordering for unusual suffixes (`5.7.0` vs `5.7.0-nw3`). A source change may therefore install the exact approved version even if it compares lower than or equal to the installed one; the request page says "replaces installed X". Without a source change, requests for older versions are refused and point to rollback.

## R11. Which versions are available

- **Decision**: Only the version each site currently lists. No `plugin-versions.json` in v1.
- **Rationale**: Private sites do not publish it, and it would add a second verified format. A blank version in a request is resolved to a concrete one when filed. If that version disappears while pending, the page says so and the requester must edit, which voids approvals.

## R12. What an approval covers

- **Decision**: Two digests.
  - `materialDigest`: plugin, version, pin choice, source identity (including URL and certificate for private sites), file SHA-256 for source URLs, source change, resulting policy, and first-activation pins to be raised with their targets. An approval counts only while its digest equals the current one.
  - `reviewDigest`: the above plus the dependency list and warnings. The approve form submits it; a mismatch means the page is stale, so the approval is refused and the page shown again.
- **Rationale**: The first implements FR-024 and FR-034, the second FR-025. Ordinary dependency releases do not void existing approvals, but a reviewer never approves something not shown.
- **People**: Compared with `User.idStrategy()`, since many realms ignore case. `SYSTEM` and anonymous never count. When the second approval arrives, each reviewer's permission is checked using `User.getById(id, false).impersonate2()`; a user who cannot be loaded does not count.
- Decision, entry creation and queueing happen under one lock, so simultaneous approvals approve and queue once.

## R13. Source-URL previews

- **Decision**: Two background stages.
  1. *Preview*: 20-second overall deadline (DNS, TLS and redirects included), at most 5 MB. Recognises a plugin by reading `META-INF/MANIFEST.MF` from the ZIP stream (manifest limit 1 MB), or an update site by its JSON/JSONP structure.
  2. *Hash*: a separate full fetch, at most 200 MB and 10 minutes, streamed through SHA-256 without keeping the file, with the manifest read again. If id or version differ from the preview, the preview is replaced and approvals are voided.
- For an update site the requester chooses a plugin; its download address then goes through both stages under the same address rules. Unregistered metadata is labelled "signature not verified"; the approved SHA-256 is what protects the install.
- Limits: 10 user-triggered previews per user in 10 minutes, counting retries and edits; the hash stage belongs to its preview. Shared pool of 4 threads and a bounded queue.
- Link queries can hold vendor credentials: the full URL is stored as a `Secret`, and shown without its query plus a note that one exists. Links with user information are refused.
- The first 2 KB of an unrecognised response is stored as text, control characters replaced, visible only under FR-041.

## R14. Windows and restarts

- **Decision**: A one-minute `PeriodicWork` evaluates `CronTabList` (time zone via its `TZ=` line, `Hash.from("plugin-catalog")`) and hands due runs to a single-thread executor. A window missed while the controller was down is not run late.
- A run does not start if another is running, the catalog is off, or `isQuietingDown()`/`isTerminating()` is true.
- After files move, actions become *Installed, waiting for restart* and `Jenkins.safeRestart(message)` is called once. After startup the loaded plugin and version are checked before showing *Installed*. *Running* becomes *Interrupted*.
- If the lifecycle cannot restart, or an administrator cancels the restart, the page says a restart is needed. The next window only requests the restart again, so it never plans on top of files that are not loaded.
- `safeRestart` throws in `JenkinsRule` tests, so it sits behind a `RestartCoordinator` that tests can replace.

## R15. Security warnings

- **Decision**: `WarningGate` uses `UpdateSiteWarningsConfiguration.getAllWarnings()` minus ignored ones, for id and version, on every file in a plan, when it runs. Private sites cannot contribute warnings or suppressions (R3).
- "Ever loaded" means the Jenkins project's site has stored data containing a `warnings` list. Otherwise nothing is installed, including when a mirror omits it.

## R16. Storage

- **Decision**: Files, as elsewhere in core. No database.
  - Settings, entries, sites and order: the `GlobalConfiguration` descriptor file.
  - Requests, actions, window runs: one `XmlFile` each under `$JENKINS_HOME/plugin-catalog/`.
  - Audit: monthly JSON Lines files. JSON escaping makes forged or split records impossible. Each record also goes to the logger `jenkins.plugins.catalog.audit`, so existing log shipping works.
- **Rationale**: Atomic per-file writes, survives restarts, easy to expire after 400 days.
- **Alternatives**: One queue file (rewrites 400 days of history at every status change). A new extension point for auditing (no consumer yet).

## R17. Configuration as code

- **Decision**: `@DataBoundSetter` properties on `PluginCatalogConfiguration`, symbol `pluginCatalog`. Setting `entries` and `privateSites` **merges** by plugin id and site `uid`; it never removes what is not mentioned.
- **Rationale**: Configuration as code is reapplied at every start. Replacing would erase every entry created by an approved request.
- The Security page binds only its own fields, so saving it cannot clear entries or sites.

## R18. First activation

- **Decision**: Activation first tries to refresh the Jenkins project's site, then creates pinned entries for installed plugins that have none. If the site has never been loaded, entries start as *unassigned* and sources are filled in once, at the first successful refresh. A `seeded` flag prevents a second seeding. Activation through configuration as code is delayed until startup completes.

## R19. Identity of sources

- **Decision**: Private sites have a random UUID that is never reused; deleted ones are remembered. The Jenkins project's site is identified by `UpdateCenter.ID_DEFAULT`, so switching to a mirror does not disable the catalog. Other existing sites are identified by id **and** URL, so recreating one with the same id does not inherit approvals.
- **Order**: Kept in the catalog only. It never reorders `UpdateCenter.getSites()`. Private sites always precede the Jenkins project's site.

## R20. User interface

- **Decision**: `RootAction` at `/plugin-catalog` implementing `StaplerProxy` (404 while off). Jelly views reuse `/lib/layout`, `jenkins-table`, `jenkins-app-bar` and dialogs. One webpack entry, `pages/plugin-catalog`, uses the existing `sortablejs` for reordering, plus **Move up** and **Move down** buttons with a live-region announcement. No inline script. No new npm dependency.
- Text from outside goes through `<st:out>`; unlike the Plugins page, excerpts are not rendered as HTML. Links are emitted only for `http` and `https`.

## R21. Rollback

- **Decision**: The kept version is core's `.bak` file, offered only if it is not the installed version or a version already rolled back from. After rolling back to a *listed* version no `.bak` of the bad version is kept, so a second rollback cannot restore it.
- Each entry keeps a set of versions rolled back from. Automatic upgrades skip them; an explicit upgrade clears that version.
- The Steward confirms a specific list of affected dependents; if more are affected when it runs, the action is blocked.

## R22. Test approach

- **Decision**: JUnit 5 and Mockito unit tests in `core`; `@WithJenkins` tests in `test`; `RealJenkinsExtension` for restart, interruption and rollback; Vitest for JavaScript. Test sites use the JDK's `HttpServer`/`HttpsServer`, with long-lived certificates and keys generated once by `keytool` and stored as test resources.
- Test servers listen on loopback, which production rules refuse, so the resolver and `AddressPolicy` are injectable from tests only. No system property weakens them.
