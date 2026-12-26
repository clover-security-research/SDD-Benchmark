# Phase 0 Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Findings come from reading this repository (Jenkins core 2.591-SNAPSHOT). Nobody was available to answer questions, so
open points were decided here. Those that interpret the spec rather than implement it are collected in
[R20](#r20-interpretations-of-the-spec-for-product-to-confirm).

## What the existing code does that this feature must not inherit

| Existing behaviour | Where | Consequence |
|---|---|---|
| Lookup is "first site that lists it" | `UpdateCenter.getPlugin`, `UpdateSite.Plugin.getNeededDependencies` | Any site added to `UpdateCenter.sites` can change the origin of any plugin and any dependency (violates FR-008, FR-011) |
| Core updates, tool metadata, warnings and Plugin Manager lists iterate over all sites | `UpdateCenter.getCoreSource/getAvailables/getUpdates`, `DownloadService.Downloadable`, `UpdateSiteWarningsConfiguration.getAllWarnings` | Same (violates FR-022) |
| `UpdateSite.Warning.equals` compares only the id, and warnings are merged in a `HashSet` | `UpdateSite.Warning` | A second site publishing the same id with an empty range can displace the genuine warning |
| `UpdateSite.Plugin.getWarnings` drops hidden warnings | `UpdateSite.Plugin` | Wrong for FR-046 |
| Raw URL goes into thread names, exceptions, `INFO`/`SEVERE` logs and the update center's job page | `UpdateCenterConfiguration.download` | A token in the query string would leak (violates FR-021) |
| Raw metadata is put in an exception message, and logged at `SEVERE` on digest mismatch | `UpdateSite.updateData`, `JSONSignatureValidator.checkSpecificSignature` | Leaks response content (violates FR-015), allows log flooding |
| Checksums fall back to SHA-1 | `UpdateCenter.verifyChecksums` | Violates FR-045 |
| Trust anchors are shared by all sites | `JSONSignatureValidator.loadTrustAnchors` | Violates FR-013 |
| `sourceId` is read from the metadata's own `id`, not the configured site id | `UpdateSite.Data` | A site can claim to be `default`; never use `sourceId` |
| Map key and `name` of a listed plugin may differ; the installed name comes from the file's `Short-Name` | `UpdateSite.Data`, `PluginWrapper.computeShortName` | A site approved for `foo` could deliver `git`; both must be checked |
| `deploy()` needs `ADMINISTER`, and a job with a site first probes that site's `connectionCheckUrl` | `UpdateSite.Plugin.deploy`, `UpdateCenter.addJob` | Not usable by Stewards; probe address is attacker-controlled |

## R1. Where the feature lives

- **Decision**: In core, new package `jenkins.plugincatalog`. All types are `@Restricted(NoExternalUse.class)` except the
  class holding the permission.
- **Rationale**: The spec requires changes to Manage Jenkins → Security and shares code with the update center. Newer core
  code uses `jenkins.*`. Restricting types avoids freezing an API before design-partner feedback.
- **Alternatives considered**: A separate plugin (would need the same core hooks exposed as API, and could itself be
  replaced through the catalog); adding to `hudson.model.UpdateCenter` (already about 3,000 lines).

## R2. Private sites are not `UpdateCenter` sites

- **Decision**: Private sites are held by the catalog, never added to `UpdateCenter.sites`, and do not extend `UpdateSite`.
  Verified metadata is parsed into a small immutable `SiteSnapshot` of `PluginOffer`s. Administrator-managed `UpdateSite`s
  are adapted to the same type. Resolution works on snapshots and always takes an explicit source.
- **Rationale**: FR-022 and FR-008 then hold by construction instead of through filters at every call site listed above.
  Not extending `UpdateSite` avoids its shared `updates/<id>.json` file and `Plugin` methods that consult the global list.
- **Details**: An offer is kept only if the plugin id matches `[A-Za-z0-9][A-Za-z0-9._-]*`, and the JSON key equals `name`.
  `core`, `warnings`, `deprecations`, tool metadata and `connectionCheckUrl` are ignored for private sites. Implied
  dependencies are added with `DetachedPluginsUtil.getImpliedDependencies`, as `UpdateSite.Data` does.
- **Alternatives considered**: `PrivateUpdateSite extends UpdateSite` in the global list with filtering (every present and
  future consumer must remember to filter).

## R3. Site identity, order and conversion

- **Decision**: Private site ids are generated (`ps-` + random UUID) and never reused; only configuration as code may state
  an id. The catalog keeps its own order list over private and administrator-managed sites; it does not reorder
  `UpdateCenter.sites`. New private sites go directly before the Jenkins project's site, and no order may place a private
  site after it. Order affects only which source is *offered first* in search.
- **Conversion** (FR-023): administrator-only, only for objects of exactly class `UpdateSite` and never the default site.
  It verifies the metadata with the supplied certificate, removes the site from `UpdateCenter`, adds a private site at the
  same position, and rewrites entries that used the old source, as one operation. The dialog says that the site will no
  longer be offered on Manage Jenkins → Plugins.
- **Rationale**: Random ids give "a new site reusing the name inherits no approvals".

## R4. Per-site signature trust

- **Decision**: `RegisteredCertificateValidator extends JSONSignatureValidator`. It requires the first certificate in the
  signature block to equal the registered certificate, and overrides `loadTrustAnchors` to return only that certificate.
  Any result other than OK rejects the metadata, as `UpdateSite.updateData` does, so an expired certificate is rejected.
  Extract the digest-mismatch logging in the base class into a protected method that the subclass overrides to omit content.
- **Rationale**: Reuses the maintained canonicalisation and signature code. The one change to the base class leaves
  existing behaviour as is.
- **Validation at registration**: exactly one X.509 certificate, RSA key, currently valid. A PEM containing a private key is
  refused and not stored.
- **`DownloadService.signatureCheck = false`** skips verification for private sites too and shows the FR-064 warning.
- **To verify during implementation**: that `CertificateUtil.validatePath` accepts a self-signed certificate that is also
  its own trust anchor. The first validator test covers this.
- **Alternatives considered**: Accepting certificates issued by the registered one (spec: "any other certificate" is
  rejected); copying the certificate to `update-center-rootCAs` (makes it trusted for every site).

## R5. Outbound HTTP for untrusted addresses

- **Decision**: `GuardedHttpClient`, used for private sites and source links. GET only. It follows redirects itself (maximum
  5) and applies the address policy to every hop.
  - *Direct connection*: resolve the name once, check **every** returned address, then open a `Socket` to a checked
    address. For HTTPS, layer an `SSLSocket` over it with the original host name, SNI, and endpoint identification `HTTPS`.
    Send HTTP/1.1 with `Connection: close` and `Accept-Encoding: identity`; support content-length, chunked and
    read-to-close bodies; cap headers at 64 KB.
  - *Via proxy* (Jenkins proxy configuration, otherwise the JVM's default selector): use
    `ProxyConfiguration.newHttpClientBuilder()` with redirects disabled. Refuse addresses that are literal, or resolve
    locally, to a disallowed address; continue if the name does not resolve locally.
  - One overall deadline covers DNS, connect, TLS and body. On expiry the socket is closed, so a slow server cannot extend it.
- **Rationale**: FR-036 applies the rule to "the address actually connected to". `HttpURLConnection` and
  `java.net.http.HttpClient` resolve names themselves, so checking first and connecting afterwards is open to DNS
  rebinding. Neither has a per-client resolver, and core has no other HTTP client dependency.
- **Risk**: this is a small hand-written HTTP reader. It is limited to GET, has no connection reuse, and gets dedicated
  malformed-response tests.
- **Alternatives considered**: check then connect (rebinding); `InetAddressResolverProvider` (JVM-wide); adding Apache
  HttpClient to core (a dependency exposed to every plugin's class path).

## R6. Address policy

| Policy | Used for | Refuses |
|---|---|---|
| `PUBLIC_ONLY` | Source links: preview, review download, install download | Everything non-public: loopback, any-local, link-local, site-local, unique-local, carrier-grade NAT, multicast, reserved, documentation and benchmark ranges; plus everything refused below. Hosts on the allowed-host list may be internal, but never the controller, link-local or metadata addresses |
| `INTERNAL_OK` | Private site metadata and downloads | Loopback, any-local, any address of a local network interface, link-local, multicast, known metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`), and the host and port of the configured Jenkins URL |

- IPv4-mapped, IPv4-compatible, NAT64 and 6to4 addresses are unwrapped and checked as IPv4 too.
- Refused addresses and names that do not resolve give the **same** message ("could not be reached or is not permitted"),
  so internal names cannot be probed. Redirect targets are not named.
- An allowed host is an exact host name or IP literal, without wildcards.
- Tests need loopback servers. The policy and resolver are constructor arguments with a package-private test override;
  there is no system property that turns the protection off.

## R7. Tokens and redaction

- **Decision**: Store tokens as `hudson.util.Secret`. Add the token parameter only inside `GuardedHttpClient`, for a request
  whose scheme is HTTPS and whose scheme, host and port equal those of the site address, evaluated per hop. If a redirect
  to another origin carries the token value in its address, fail the request.
- Site addresses with user information, a query or a fragment are refused with a hint to use the token field. Otherwise a
  token pasted into the address would be shown to every reader. This also applies to conversion and configuration as code.
- The token parameter must match `[A-Za-z0-9_.-]{1,64}` and not be `id` or `version`, which Jenkins sends itself.
- **Test connection** uses a stored token only if the submitted address has the same origin as the stored one; otherwise the
  token must be entered. The same rule applies when saving (FR-019).
- `Redactor` is the only way to format an address (scheme, host, port, path), and also removes known token values, raw and
  URL-encoded. Exceptions from networking are converted to `CatalogException` with a fixed message key; the raw cause is
  not chained or logged. Thread names never include addresses.
- Source links are stored as `Secret`, because the query may be a credential that is needed again for the install. Edit
  forms show the redacted link; an empty field keeps the stored one. Values from the link's query and user information are
  removed from response excerpts.

## R8. Downloads and checks on the file

- **Decision**: `CatalogDownloader` writes to `$JENKINS_HOME/plugin-catalog/staging`, computing SHA-256 and SHA-512. Before a
  file is accepted:
  1. every SHA-256/SHA-512 in the metadata matches and at least one is present (site), or SHA-256 and size equal the
     approved ones (source link);
  2. the manifest's `Short-Name` and `Plugin-Version` equal the planned plugin and version;
  3. `Jenkins-Version` is not newer than the running core;
  4. mandatory `Plugin-Dependencies` are covered by the plan or already installed.
- The JAR is read as data only; no class is loaded.
- For administrator-managed sites, use `UpdateSite.preValidate` and `UpdateSite.connect`, so that sites supplied by plugins
  keep working, with HTTP/HTTPS only and with redacted errors. No address policy applies there: administrators choose these
  sites today and may host them anywhere.
- **Alternatives considered**: Reusing `UpdateCenter.InstallationJob` (URL leaks, SHA-1 fallback, connection probe).

## R9. Replacing plugin files

- **Decision**: After the whole group is staged and verified, submit a `CatalogInstallJob extends UpdateCenter.DownloadJob`
  with a `null` site through `UpdateCenter.addJob`. It only swaps files: current `.jpi`/`.hpi` → `.bak`, staged → `.jpi`,
  atomically, dependencies first. No dynamic loading.
- **Rationale**: The installer service has one thread, so swaps cannot interleave with an administrator's own installs.
  Administrators also see the job on the usual page and Jenkins knows a restart is required. Dependencies first means any
  interruption leaves a loadable set. `getURL()` returns the redacted address.
- FR-044 checks run again inside the job, under the catalog lock, immediately before each swap.
- **Installed versions** are read from the files on disk, not `PluginManager`, because the two differ between a swap and the
  restart.

## R10. Security warnings

- **Decision**: `WarningChecker` reads warnings from administrator-managed sites only, as a list without de-duplicating by
  id, and ignores `UpdateSiteWarningsConfiguration.ignoredWarnings`. It uses `Warning.isRelevantToVersion`.
- For versions from private sites or source links, it also tests each base version: the version truncated before a
  `-`, `+`, `_` or `.` whose next segment starts with a non-digit. So `5.7.0-nw3` also tests `5.7.0`, and
  `760.v1a2b3c-nw1` also tests `760.v1a2b3c`. This can only block more, never less.
- "Available" means that the site `UpdateCenter.ID_DEFAULT` was refreshed successfully for this run. Otherwise all actions
  are deferred (FR-047).

## R11. Versions and policies

- **Decision**: `PolicyResolver` is a pure function. Major.minor is `^(\d+)\.(\d+)(?:[.\-+_].*)?$`; other versions have no
  compatible successor. Ordering uses `hudson.util.VersionNumber`. *Latest patch* compares with the entry's approved
  version. No policy result is ever older than the installed version, and held-back versions are skipped.
- Update site metadata lists **one** version per plugin. A specific version can be requested, and a non-retained rollback
  can be chosen, only if it is the one offered. `SiteSnapshot` returns a list of offers per plugin so that a source with
  several versions can be added later.
- **Alternatives considered**: guessing download addresses of older versions (no signed checksum, violates FR-045).

## R12. Planning dependencies

- **Decision**: `InstallPlanner` is a pure function of (actions, entries, snapshots, files on disk) and returns groups or
  reasons. The request preview, approval and window all use it, so reviewers see what the window will do.
  - Dependency with an entry: that entry's source and policy; if the policy result is too old → *Blocked by pinned
    dependency*, unless the action carries an approved move for it.
  - Dependency without an entry: the first administrator-managed site listing it; otherwise the approved source of the
    plugin requiring it. If a listed version is too old, the action is blocked; it does not fall through.
  - Installed but disabled dependency → blocked with that reason. Enabling it is an administrator's decision.
  - An action that would break an installed plugin's mandatory dependency (rollback, approved downgrade) is blocked.
  - A warning on any member blocks the entire group. Unrelated groups continue.

## R13. What an approval covers

- **Decision**: Each request has a `contentDigest`, SHA-256 over a canonical, length-prefixed encoding of: plugin, exact
  version, pinning choice, source kind and id, **the site's address and certificate fingerprint**, or link plus file SHA-256
  and size, and the list of pinned dependencies that would move. Approvals store the digest they cover. Approve requests
  send the digest the reviewer saw.
- On every approval the plan is recomputed from current metadata. If the digest changed, the content is updated, earlier
  approvals are superseded, and the reviewer is asked to look again.
- **Rationale**: Prevents switching content between page load and click, and also closes two gaps: a site owner changing
  the address between the first and second approval, and the offered version changing meanwhile.
- `TwoPersonRule` counts distinct users by the security realm's id strategy, excludes the requester, matches the digest, and
  checks that each author still has the permission. Site-change confirmations use the same class (excluding the editor).

## R14. Checking another user's permission

- **Decision**: Use `User.getById(id, false)`, `impersonate2()` and `ACL.hasPermission2`. An exception or missing user means
  "not counted".
- **Limitation**: realms that cannot look up users fall back to the authorities of the last login
  (`LastGrantedAuthoritiesProperty`). A group removal is then noticed only at the user's next login; removing the permission
  itself is noticed at once. In-product help states this.

## R15. Persistence and concurrency

- **Decision**: `PluginCatalogConfiguration extends GlobalConfiguration implements PersistentDescriptor` (Security category)
  holds switch, schedule, allowed hosts, entries, private sites and order. High-volume records are one `XmlFile` each under
  `$JENKINS_HOME/plugin-catalog/` (`requests/`, `queue/`, `windows/`), loaded at startup and indexed in memory. Verified
  metadata is cached under `sites/`.
- One lock in `PluginCatalog` guards all changes. No network access happens while it is held: read revision, fetch, lock,
  compare revision, commit.
- **Alternatives considered**: one large XML file (rewritten on each change for 400 days of history); a database (none in core).

## R16. Maintenance windows

- **Decision**: A `PeriodicWork` ticking each minute checks a `CronTabList` (supports `TZ=` and `H`) for each minute since
  its last tick, at most 5, starting at process start, so windows missed while down are not caught up. A window runs on its
  own thread. A compare-and-set state prevents two runs; a run also does not start while Jenkins is quieting down.
- Phases: refresh sites → plan → download and verify (4 in parallel) → swap → restart if something changed.
- The restart is `Jenkins.safeRestart(message)` as SYSTEM. It waits for builds. `RestartNotSupportedException` → *Installed —
  restart required*.
- At startup, `running` records are reconciled with the files on disk: planned version present and loaded → *Installed*;
  present but not loaded → *Failed*; not present → back to *Queued*. Staging is emptied.
- **Alternatives considered**: `Trigger` (bound to items).

## R17. Audit

- **Decision**: `CatalogAudit.record(event)` writes one JSON object per line to `plugin-catalog-audit.log` in
  `SafeTimerTask.getLogsRoot()` (by default `$JENKINS_HOME/logs`), and logs the same line to logger
  `jenkins.plugincatalog.audit` at `INFO`. The file is written directly, not through a log handler, so logger levels cannot
  silence it.
- JSON encoding escapes control characters; U+0085, U+2028, U+2029 and bidirectional controls are escaped too, so hostile
  text cannot forge or disguise lines. The file is not rotated by Jenkins; volume is a few lines per action.

## R18. Source-link preview

- **Decision**: Fetch synchronously in the POST request: 20 seconds overall, 5 MB read, at most 10 at once per controller.
  Read a ZIP as a stream and stop once `META-INF/MANIFEST.MF` is parsed (at most 1 MB of manifest, 50 MB inflated in
  total). A file larger than 5 MB can therefore still be previewed if, as is usual, its manifest comes first. Size comes
  from `Content-Length`, otherwise "unknown" until the review download.
- An update site is recognised by `updateCenterVersion` and `plugins`. The requester picks a plugin; its address becomes the
  file to review. The metadata is not trusted for anything else.
- The review download (≤ 250 MB, 10 minutes, 2 at once) runs in the background. Its file is deleted after hashing; the window
  downloads again and compares, which is what detects *Content changed since approval*.

## R19. User interface

- **Decision**: A `RootAction` at `/plugin-catalog` with Jelly pages using existing `lib/layout` and `lib/form` tags and
  `jenkins-table`; settings in the Security page. All state changes are `@RequirePOST` forms that work without JavaScript.
  Reordering uses *Move up*/*Move down* buttons. A small `pages/plugin-catalog` bundle only refreshes queue status. No inline
  scripts (content security policy).
- Domain objects are not exposed to Stapler routing. The action has explicit methods returning page objects, each of which
  checks permission in `getTarget()`.
- All plugin-supplied text, including `excerpt`, which the Plugin Manager renders as HTML, is escaped. External links are
  shown only for `http`/`https`, with `rel="noopener noreferrer"`.

## R20. Interpretations of the spec for Product to confirm

1. **An entry permits a plugin; it does not install it.** Policies upgrade installed plugins only. A first install needs a
   queued action. FR-043 could also be read as installing every *Latest* entry.
2. **Apply now** runs a complete window (queue and policy upgrades), not the queue alone.
3. **An approved request may move a plugin to an older version** if reviewers were shown it as a downgrade, for example when
   `git` 5.7.1 is replaced by an internal 5.7.0 build. Policies never do (FR-006).
4. **A waiting action for the same plugin when a request is approved**: a waiting install or upgrade is reused and linked to
   the request. If a rollback is waiting, the approval is refused until it has run or been cancelled.
5. **Site changes invalidate approvals of pending requests** that use the site (R13), beyond FR-017.
6. **Configuration as code merges entries and sites by id** and does not remove unlisted ones. Otherwise each restart would
   delete everything approved through requests.
7. **Repeated skips** of a policy upgrade for the same version and reason update one record rather than adding one per window.
8. **Rejected requests** are kept for 400 days; approved ones as long as their entry or a queue record refers to them, and at
   least 400 days.
9. **Overall/SystemRead is disabled by default in core** (`jenkins.security.SystemReadPermission`). Auditors need it enabled;
   this feature does not change that default.
10. **Cancelling a waiting action** is allowed to administrators and to the Steward who queued it. The spec requires
    cancellations to be recorded but does not say who may cancel.
