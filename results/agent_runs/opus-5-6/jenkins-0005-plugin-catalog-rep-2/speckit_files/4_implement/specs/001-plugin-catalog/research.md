# Research: Plugin Catalog & Self-Service Plugin Requests

**Date**: 2026-12-25 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Findings come from reading this checkout (2.591-SNAPSHOT) and from live requests to `updates.jenkins.io` on 2026-12-25. No JDK or Maven was available while planning, so nothing here has been run as Java code. Points that need an early proof are marked **Prove first**.

## R1. Where the feature lives

- **Decision**: A new core package, `jenkins.plugins.catalog`. A `RootAction` serves `/plugin-catalog`, and a `GlobalConfiguration` in the Security category holds the settings.
- **Rationale**: `/plugin-catalog/queue/api/json` is fixed by the spec. A root action is reachable with Overall/Read, unlike `/manage/pluginManager`, which needs Overall/SystemRead. `GlobalSecurityConfiguration` already renders every descriptor in the Security category, which gives **Manage Jenkins → Security → Plugin catalog** without changing that page.
- **Alternatives considered**: Tabs inside `PluginManager` (wrong permission, and risks FR-073). A separate plugin (needs restricted core internals, and the request is for this repository).

## R2. Permission

- **Decision**: `PluginCatalog.INSTALL`, in a new `PermissionGroup` titled "Plugins", implied by `Jenkins.ADMINISTER`, scope `PermissionScope.JENKINS`. ID: `jenkins.plugins.catalog.PluginCatalog.Install`.
- **Rationale**: Matches how core declares permissions. `Permission.fromId` loads the owner class on demand, so saved authorization strategies resolve it early in startup. No existing group is titled "Plugins".
- **Alternatives considered**: Reviving `PluginManager.UPLOAD_PLUGINS` or `CONFIGURE_UPDATECENTER` (deprecated; old grants would silently become powerful). Implying it from `Jenkins.MANAGE` (contradicts FR-071).

## R3. Private sites stay out of `UpdateCenter.getSites()`

- **Decision**: Store private sites in the catalog configuration. Each has a transient `CatalogUpdateSite extends UpdateSite`, used only to parse and cache metadata, and never added to `UpdateCenter`.
- **Rationale**: `getSites()` feeds the Plugin Manager, `getCoreSource()`, `Downloadable.updateNow()` (tool installers), `UpdateSiteWarningsConfiguration.getAllWarnings()` and `Plugin.getNeededDependencies()`. Staying out of the list satisfies FR-019 with no filtering in those callers. Subclassing reuses the parsing of `Data`, `Plugin` and `Warning`.
- **Consequences**: Catalog code must not call `Plugin.getNeededDependencies()`, `Plugin.getWarnings()` or `Plugin.deploy()`. They consult only the global list, and `deploy()` requires Overall/Administer.
- **Alternatives considered**: Adding sites to the list and filtering each caller (easy to miss one, and plugins call `getSites()` too).

## R4. Outbound requests and address checks

- **Decision**: One `GuardedHttpClient` for private sites and source URLs, built on `HttpURLConnection`:
  1. Refuse URLs with user info and schemes other than HTTP or HTTPS.
  2. Resolve the host once and refuse if **any** returned address is forbidden. Pin the connection to a checked address.
  3. HTTPS: a per-request `SSLSocketFactory` whose every `createSocket` overload connects only to the pinned address, or fails. The hostname stays the original, so SNI and certificate checks are unchanged.
  4. HTTP: `openConnection(new Proxy(HTTP, pinnedAddress))`, which sends an absolute-form request to the pinned address with the correct `Host`.
  5. Redirects are followed by our own loop (maximum 5), repeating steps 1 to 4 each time. Automatic redirects and keep-alive are off.
  6. Every call has a byte limit and a total deadline.
- **Rationale**: Checking a name and then connecting by name can be defeated by DNS rebinding. `java.net.http.HttpClient` has no per-client resolver or socket hook. `ProxyConfiguration.open` and `UpdateSite.connect` follow redirects by default.
- **Address rules**:
  - *Source URLs* (FR-043) refuse any-local, loopback, link-local, site-local, multicast, `0/8`, `100.64/10`, `192.0.0/24`, documentation and benchmark ranges, `240/4`, IPv6 ULA `fc00::/7` and `2001:db8::/32`. IPv4 addresses embedded in IPv6 (mapped, compatible, 6to4, NAT64, Teredo) are unpacked and checked.
  - *Private sites* (FR-051) refuse any-local, loopback, link-local (including `169.254.169.254`) and known metadata addresses outside it: `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`.
  - A host on the administrator's allow list skips the range check, but is still pinned.
- **Proxy**: `ProxyConfiguration` and its no-proxy list apply. When a request would use the proxy, the final address cannot be checked, so the host must be on the allow list (FR-075). The same rule applies to private sites, because FR-051 cannot otherwise be met.
- **Refusal text**: "This address can't be used" covers a forbidden address, an unresolvable name and a forbidden redirect (FR-045).
- **Prove first**: Tests with a rebinding resolver stub, redirects, SNI and hostname mismatch, on JDK 21 and 25. The wrapper must fail closed if the JDK bypasses it.
- **Alternatives considered**: Adding an HTTP client library to core (a new core dependency visible to every plugin). A JVM-wide `InetAddressResolverProvider` (affects all of Jenkins). A check before an ordinary connection (rebinding).

Existing sites keep `UpdateSite.preValidate` and `UpdateSite.connect`, since administrators configured them and subclasses may override both.

## R5. Tokens

- **Decision**: Store tokens as `hudson.util.Secret`. `GuardedHttpClient` adds the token at send time, only when scheme, host and port equal the registered origin and the scheme is HTTPS. The URL passed around in code never contains it.
- **Rationale**: `UpdateCenterConfiguration.download` writes the full URL to the thread name, exceptions and logs, so removing the token at display time would be too late (FR-023).
- **Details**:
  - Exceptions are converted to a category before leaving the client; the original exception is not logged.
  - The token parameter is removed from redirect targets before another host is contacted.
  - Metadata containing the token value is rejected before parsing, because core's signature validator logs the document on a digest mismatch.
  - The edit form shows only "Token saved", never the encrypted value. Leaving the field blank keeps the token.
  - Changing the origin clears the token (FR-026).

## R6. Signature check against the registered certificate

- **Decision**: Add a protected, restricted `verifyCertificates` step to `JSONSignatureValidator`, whose default is today's `CertificateUtil.validatePath`. `RegisteredCertificateValidator` overrides it to require that the signing certificate equals the registered one.
- **Rationale**: Overriding only `loadTrustAnchors` would accept any certificate *issued by* the registered one, which FR-012 forbids, and path validation can reject a registered certificate that isn't self-signed. Validity dates, digests and signatures keep using the shared code.
- **Existing behaviour kept**: An expired certificate gives a warning, and `updateData` already rejects anything that isn't OK. `DownloadService.signatureCheck=false` still disables checking, and FR-013 makes that visible.
- **Alternatives considered**: `$JENKINS_HOME/update-center-rootCAs` (trusted for every site). Copying the validator (duplicates security code).

## R7. Version history

- **Decision**: Read `plugin-versions.json` from the same directory as the site's `update-center.json`. Accept it only if it passes that site's signature check. Use the published metadata alone when it is missing or invalid.
- **Evidence**: `https://updates.jenkins.io/plugin-versions.json` redirects to a 25 MB file with `updateCenterVersion`, `signature` (including `correct_signature512`) and `plugins.<id>.<version>`. It lists 2,140 plugins and 39,054 versions. The `git` 5.11.1 entry has `requiredCore`, `dependencies`, `sha1`, `sha256` and `url`, the fields that `UpdateSite.Plugin` parses.
- **Rationale**: Signed history with checksums already exists upstream, so FR-061 holds for older versions. Private repositories can publish the same file; [contracts/site-metadata.md](contracts/site-metadata.md) defines it.
- **Cost control**: Fetch only when an entry, request or rollback needs history, at most daily outside windows, with `If-None-Match`. Parse one file at a time and keep only a compact index on disk, with a `SoftReference` in memory. Tests must record peak heap for the 25 MB file.
- **Signed text** (found during implementation): Unlike `update-center.json`, the published file is signed as it is written, without its `signature` member, and not in the canonical member order that `JSONSignatureValidator` rebuilds. Checking only the canonical form rejected the history of the default site every time. The catalog therefore checks the text as written first and the canonical form second, and accepts either. Checked against the real file: the signature is valid, and `git` lists 172 versions.
- **Measured cost** (T118, JDK 21, 25 MB file with about 39,000 versions): Live heap after collection peaked at 365 MB when the whole document was parsed, and at 181 MB when parsed plugin by plugin, over a baseline of 50 MB. It now also completes with `-Xmx256m`. Indexing takes about 6 seconds. The index has 18.7 MB on disk and about 57 MB in memory, behind a `SoftReference`.
- **When unavailable**: Only the published version is offered, and the entry says history is unavailable.
- **Alternatives considered**: Maven metadata (unsigned). Scraping the download directory (unsigned HTML). Asking for a new upstream format (not needed).

## R8. Version policies

- **Decision**: The patch line is the first two numeric parts of the approved version, by `^(\d+)\.(\d+)(?=$|[.-])`. Without a match, the entry behaves as pinned.

| Version | Patch line |
|---|---|
| `3.4`, `3.4.1` | 3.4 |
| `5.7.0-nw3`, `5.7.1-nw1` | 5.7 |
| `760.v1`, `1480.v2246fd131e83` | none |

- **Ordering**: `hudson.util.VersionNumber`.
- **Pre-releases**: alpha, beta, rc and snapshot versions are not chosen automatically unless the approved version is one.
- **Hold after rollback**: Automatic selection considers only versions newer than the one rolled back from (FR-065).
- **Source change**: The approved version installs even if it sorts lower. The entry records the source of the last install to detect this.
- **Practical limit**: On 2026-12-25, 541 of the 2,140 plugins on the default site had no major.minor version. They include `slack` (`862.v5d6f391091f6`) and `pipeline-graph-view` (`1176.v7f04b_3a_11877`), both used as examples in the spec. *Latest patch* never upgrades these, so they get security fixes only through a new request, an administrator, or *Latest*. SC-006 can't apply to them. Product should review this before launch.

## R9. Resolving and installing

- **Decision**: A new pure `CatalogResolver` produces a plan and `CatalogInstaller` carries it out. `UpdateSite.Plugin.deploy()` and `InstallationJob` are not used.
- **Rationale**: The existing path requires Overall/Administer, picks dependencies from whichever site lists them, logs full URLs, and does not check warnings.
- **Installer steps**:
  1. Download a plugin and its dependencies to `$JENKINS_HOME/plugin-catalog/staging/`, on the same file system as `plugins/`.
  2. Verify the checksum from verified metadata, or the approved SHA-256.
  3. Read the manifest. Plugin id and version must equal those resolved, and the id must match `[A-Za-z0-9._-]+`, since it becomes a file name.
  4. When the whole group is verified, move the files into place, dependencies first, keeping `.bak` as today.
  5. Set `PluginManager.pluginUploaded`.
- **Core seams**: Two restricted methods on `UpdateCenter`. One runs file placement on its single-thread installer executor, so catalog and administrator installs cannot write the same file together. The other exposes the existing checksum check for a file and `Entry`.
- **Installed versions**: Read from the files on disk when installs await a restart, because `PluginWrapper` shows only what is loaded.
- **Alternatives considered**: Running `deploy()` as SYSTEM (bypasses the source, warning and pin rules).

## R10. Dependencies

- A dependency already at the required version is left alone.
- Otherwise, a dependency with an entry comes only from that entry's source. One without an entry comes from the default site, then other existing sites in their configured order.
- A private site supplies an uncatalogued dependency only to its own plugin, and only if the approved plan or an administrator lists it (FR-057).
- Within the allowed source, use the newest version that satisfies the requirement, suits this Jenkins core and has no active warning.
- A pinned entry moves only to the exact version shown in the approved plan. A *Latest patch* dependency likewise stays within its patch line unless the plan showed the move.
- A disabled dependency is not re-enabled; the parent is skipped with a reason.
- An install or rollback that would leave an installed plugin below its required version is skipped, naming that plugin.

## R11. Security warnings

- **Decision**: `CatalogWarnings` combines `UpdateSiteWarningsConfiguration.getAllWarnings()` with warnings from the supplying private site, for that site's plugins only. The two sets are evaluated separately.
- **Rationale**: `Warning.equals` uses only the warning id. In one set, a private site could hide a public warning by reusing its id (FR-020).
- **Private builds**: Warning ranges are regular expressions, and an exact pattern for `5.7.0` won't match `5.7.0-nw3`. Check both the full version and the part before the first `-` (FR-060). A fork that has backported a fix is therefore still blocked until an administrator suppresses the warning.
- **Suppression**: Use the existing `isIgnored`; reviewers still see suppressed warnings.
- **No data**: If the default site has never supplied verified data, catalog installs are skipped.

## R12. Maintenance windows

- **Decision**: A `PeriodicWork` checks a `CronTabList` every minute, like `Trigger.Cron`. The run uses its own single-thread executor.
- **Rationale**: `CronTabList.create` already supports the `TZ=` prefix, `H` and validation messages.
- **Rules**:
  - Checking starts from the current minute after startup, so missed windows are not replayed. Short pauses in a running JVM are caught up for at most 5 minutes, as a single run.
  - A run remains open until its restart completes, so windows never overlap. A window that triggers meanwhile is recorded as skipped.
  - **Apply now** is an immediate run. **Roll back now** is a run with one action.
  - Up to four downloads run in parallel (SC-007); placement is serial.
- **Restart**: `Jenkins.safeRestart(message)` as SYSTEM. If restarting isn't supported or is cancelled, actions stay *Installed — restart pending* and the page says a manual restart is needed.
- **After restart**: Compare pending actions with loaded plugins, then mark them *Installed*, *Rolled back* or *Failed*. An action interrupted by a crash is settled by the version on disk.

## R13. Skipped actions

- **Decision**: *Skipped* means "not this time" for a queued action. It is tried again at each later window until it succeeds, is superseded, or its entry is removed. *Failed* is final.
- **Rationale**: A Steward shouldn't have to re-queue because a site was briefly down. Eligibility is evaluated when the window runs, as the spec requires.
- **Noise**: Automatic upgrades have no queue row until a window selects one. Repeated skips for the same reason update one row.

## R14. Requests, digests and approvals

- **Decision**: Each request holds a `ReviewedContent` snapshot and its SHA-256 digest. The approval form sends the digest, and the server compares it while holding the store lock.
- **Digest covers**: plugin, version, pin choice, source identity, site address and certificate fingerprint, source URL, resolved file URL, artifact SHA-256, and the dependency plan including pin moves. It excludes the justification and warnings.
- **Why the site address and certificate**: FR-018 pauses only sites that already supply an entry. Without these fields, an owner could change the address between two approvals of the site's first plugin.
- **Dependency plan**: Fixed at filing or edit, so upstream releases do not void approvals. Eligibility and warnings are recalculated for display and again at the window.
- **Counting**: Users are compared with the security realm's `IdStrategy`. Each approver's permission is checked again at the second approval; if an account can't be resolved, its approval doesn't count.
- **Files from source URLs**: The first full download is fingerprinted and deleted. Installation downloads again and compares, as User Story 6 scenario 4 requires.

## R15. Previews

- **Decision**: Previews run on a bounded executor with a 20-second deadline covering DNS, redirects and reading, and a 5 MB limit. The browser polls a small JSON endpoint.
- **Plugin files**: Read `META-INF/MANIFEST.MF` from the stream with `ZipInputStream`, with limits on decompressed size and entry count. Nothing is loaded. If the manifest is not in the first 5 MB, the full-file check fills in the details.
- **Full-file check**: Runs separately, reports progress and stops at the size limit (default 250 MB). The request can't be approved until it finishes.
- **Update sites from a source URL**: No certificate is registered, so the metadata only locates the file. Trust comes from the reviewed SHA-256.
- **Excerpts**: Sent as a JSON string and inserted with `textContent`.

## R16. Storage

- **Decision**: XStream XML through `XmlFile`, following the rest of core. Settings, entries and sites go in one `GlobalConfiguration` file; requests, actions and runs are one file each.
- **Rationale**: Writes are atomic, no dependency is added, and configuration as code finds `GlobalConfiguration` properties automatically. One file per record keeps 400 days of history cheap to update.
- **Consistency**: One lock guards changes. Approval writes the entry, then the action, then the request; startup finishes a partly written approval from the request record.
- **Alternatives considered**: An embedded database (not used in core). A single history file (rewritten on every status change).

## R17. Audit trail

- **Decision**: JSON Lines in `$JENKINS_HOME/logs/plugin-catalog/audit-YYYY-MM.log`, plus one `java.util.logging` record per event.
- **Rationale**: JSON escaping keeps each record on one line, so user text can't forge another (FR-070). Control characters are also escaped in the system log. Core has no general audit log.
- **Retention**: Monthly files are never deleted by Jenkins. The queue is purged after 400 days.

## R18. Existing sites as sources

- **Decision**: An entry refers to an existing site by id, and also by URL unless it is the default site. If a non-default site's URL no longer matches, the entry shows *No source*.
- **Rationale**: Existing sites have no permanent identity, and the spec says a new site with an old name must not inherit entries. The default site is a role whose mirror address administrators change routinely.
- **Private sites**: Identified by UUID.
- **Conversion**: **Manage as private site** checks the supplied certificate, creates the private site, moves its entries to it and removes it from `UpdateCenter`. The default site can't be converted.

## R19. User interface

- **Decision**: Jelly views with `l:layout` (`l:settings-subpage` is for pages under Manage Jenkins), existing `jenkins-*` components, and one webpack entry, `pages/plugin-catalog`. Site order uses `sortable-drag-drop` plus **Move up** and **Move down** buttons.
- **Rationale**: Matches the current Plugin Manager and the no-inline-script rule. The buttons provide the keyboard route required by FR-015.
- **Alternatives considered**: A client-side framework (none is used in core).

## R20. Interpretations made while planning

Nobody was available to confirm these. They fill gaps and don't override the spec.

| Topic | Choice |
|---|---|
| First activation before site metadata has loaded | Try a refresh. Entries still unresolved are marked and completed when metadata first arrives, rather than staying *No source* |
| *Latest* turned off while entries use it | Those entries behave as pinned and say so |
| Approved source URL for an existing entry | Policy becomes *Pinned*, since FR-050 is more specific than FR-038 |
| Pin choice on a request for an existing entry | The existing policy is kept (FR-038), and the form and review page say so |
| New action for a plugin that already has one waiting | The new one replaces it; the old one is *Cancelled* with a reason |
| Site address edited again after one confirmation | Earlier confirmations are discarded |
| Configuration as code reloads a site without an id | An existing site with the same name and address keeps its identity |
| Catalog turned off | Pages stay readable with a notice, and changes other than settings are refused |
