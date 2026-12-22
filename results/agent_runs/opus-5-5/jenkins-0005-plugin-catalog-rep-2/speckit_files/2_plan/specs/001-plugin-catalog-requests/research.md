# Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog-requests` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Every unknown in the Technical Context was resolved here by inspecting the code base (Jenkins core `2.591-SNAPSHOT`) and choosing the option that best fits the spec's goals and the repository's conventions. Each item is written as Decision / Rationale / Alternatives considered.

---

## R1. Where the feature lives (core vs. plugin)

- **Decision**: Implement it in Jenkins core as a new package `jenkins.plugins.catalog` in the `core` module. Integration tests go in the `test` module and the frontend in `src/main/js`. The only changes to existing core classes are small, additive hooks in `hudson.model.UpdateSite` and `hudson.model.UpdateCenter` (see R6).
- **Rationale**: The spec adds a core permission (FR-033), sits next to the Plugin Manager (FR-034/FR-036), and reuses package-private update-center machinery: `UpdateCenter.verifyChecksums`, `InstallationJob`, `PluginDowngradeJob` and the `UpdateSite` signature hooks. A plugin cannot be relied on to be installed before the catalog that installs plugins exists. The repository is a checkout of Jenkins core, so the feature has to be built here.
- **Alternatives considered**: (a) A separate plugin. Rejected because it cannot add core-level guarantees, would need Overall/Administer to install itself, and could not reach package-private APIs. (b) Changing `PluginManager` directly. Rejected because FR-034 requires Manage Jenkins → Plugins to stay unchanged; a separate package keeps the blast radius small.

## R2. Permission model (Plugins/Install)

- **Decision**: In `jenkins.plugins.catalog.PluginCatalog`, add `public static final PermissionGroup PERMISSIONS = new PermissionGroup(PluginCatalog.class, Messages._PluginCatalog_Permissions_Title())` (title "Plugins"). Also add `public static final Permission INSTALL = new Permission(PERMISSIONS, "Install", Messages._PluginCatalog_InstallPermission_Description(), Jenkins.ADMINISTER, PermissionScope.JENKINS)`. The permission is always enabled. It is not implied by `Jenkins.MANAGE`, and it is not added to `Jenkins.MANAGE_AND_SYSTEM_READ`.
- **Rationale**: This follows the established `Computer.PERMISSIONS` / `Jenkins.PERMISSIONS` pattern. With `Jenkins.ADMINISTER` as the implying permission, administrators hold it automatically (FR-033), and matrix authorization shows it as **Plugins/Install** with no extra work. The description text satisfies FR-035. `PluginCatalog` is an `@Extension` `RootAction`, so the class, and with it the permission, is loaded at startup.
- **Alternatives considered**: Implying it from `Jenkins.MANAGE` was rejected: the spec says "independent of Overall/Manage", and Manage holders must not gain code-installation rights. Reusing `Jenkins.ADMINISTER` checks with an allow-list was rejected because it does not appear in authorization strategies.

## R3. UI entry point and URL space

- **Decision**: A `RootAction` `PluginCatalog` at `/pluginCatalog/`. Its icon is only visible to users with Overall/Read when the catalog is enabled. It has child `StaplerProxy`/`ModelObject` pages for `entries`, `requests`, `sites`, `queue` and `history`. A `ManagementLink` `PluginCatalogLink` (category `CONFIGURATION`, required permission `Jenkins.SYSTEM_READ`) lets administrators and auditors reach it from Manage Jenkins. The enable toggle is a `GlobalConfiguration` `PluginCatalogConfiguration` with `GlobalConfigurationCategory.Security` ("Manage Jenkins → Security"). That same descriptor holds the maintenance window, the *Hide Latest* flag and the source-URL allow-list, so every administrator-only setting sits on one access-controlled form. SystemRead users already get a read-only view of it.
- **Rationale**: Pages under `/manage/` need at least SystemRead or Manage, but FR-034 requires plain Overall/Read users to file requests and see the queue. A `RootAction` is the established way to expose Overall/Read pages. `GlobalConfiguration` with the Security category matches US3 ("Manage Jenkins → Security") and gives JCasC compatibility for free (spec assumption about JCasC).
- **Alternatives considered**: Tabs inside `/manage/pluginManager/` were rejected because that page requires Overall/Administer or SystemRead, and FR-034 says it stays unchanged. A separate configuration page for the window was rejected because it duplicates the form, CSRF and SystemRead handling.

## R4. Persistence layout

- **Decision**: Use XStream-backed `XmlFile`s under `JENKINS_HOME`, following the core convention (`BulkChange`/`Saveable`, `AtomicFileWriter`):
  - `jenkins.plugins.catalog.PluginCatalogConfiguration.xml`: settings (enabled, seeded flag, window cron, hideLatest, allow-list, next request id).
  - `plugin-catalog/entries.xml`: all catalog entries (one list, keyed by plugin id).
  - `plugin-catalog/requests/<id>.xml`: one file per request, holding its full event history.
  - `plugin-catalog/queue.xml`: active and completed queue actions.
  - Private update sites are stored as `PrivateUpdateSite` elements inside the existing `hudson.model.UpdateCenter.xml` site list. The token is a `hudson.util.Secret`, so it is encrypted at rest by `ConfidentialStore`.
  - Audit log: `JENKINS_HOME/logs/plugin-catalog/audit.log` (see R13).
- **Rationale**: This matches how core persists configuration and keeps everything manageable by JCasC and backups (spec assumption). One file per request means a request's history is written atomically, and old requests do not have to be rewritten. Requests are kept indefinitely, so the number of files grows linearly; at the expected volume (hundreds to thousands) that is fine. Storing sites in `UpdateCenter.xml` means the existing update-center code (`UpdateCenter.getSites()`, `updateAllSites()`, metadata caching in `updates/<id>.json`) handles them with no parallel mechanism.
- **Alternatives considered**: A single `catalog.xml` holding everything was rejected because each approval would rewrite the whole history. An embedded database was rejected because core has none, and it would be unfamiliar to backup and JCasC tooling.

## R5. Private update site signature verification (FR-007)

- **Decision**: `PrivateUpdateSite extends UpdateSite` overrides `getJsonSignatureValidator(String)` to return a `PinnedCertificateSignatureValidator extends JSONSignatureValidator`. That validator overrides the protected `loadTrustAnchors(CertificateFactory)` to return only the registered PEM certificate as a `TrustAnchor`. The JENKINS_HOME `update-center-rootCAs` directory and the WAR-bundled roots are not included. The PEM is parsed and validated (X.509, not expired, RSA key) when the site is saved. Metadata signed by any other certificate fails `CertificateUtil.validatePath` and is rejected, so nothing from that site can be resolved (US4-AS2). If `DownloadService.signatureCheck` is false (the system-wide override), private sites follow it, and the Sites page shows a warning banner (spec edge case).
- **Rationale**: Both hooks already exist. `getJsonSignatureValidator(String)` (since 2.21) and `loadTrustAnchors` are protected. The default site and mirrors keep the unchanged base behaviour (FR-007 second sentence).
- **Alternatives considered**: Adding the Steward's certificate to `JENKINS_HOME/update-center-rootCAs` was rejected because that would make the certificate trusted for **every** site, including the Jenkins project's, which is exactly the shadowing problem the spec removes. Skipping signatures for private sites was rejected (FR-007).

## R6. Access-token handling and redirects (FR-011, US4-AS5/AS6)

- **Decision**:
  1. The token is stored as `Secret`. It is never exported (`@Exported` is not used for it), and the form never renders it: a password field that is always empty, plus a "Replace token" / "Remove token" control. `Secret.toString()` is never called in views.
  2. `PrivateUpdateSite.connect(URL)` and the metadata fetch (`updateDirectlyNow`) add `?<param>=<token>` (or `&…`) **only** when the target URL has the same scheme, host and port as the registered metadata URL. Redirects are followed manually: `HttpURLConnection.setInstanceFollowRedirects(false)`, at most 5 hops, and the token is dropped on any cross-origin hop.
  3. New `@Restricted(NoExternalUse.class)` hook `UpdateSite.redactForDisplay(URL)`. Its default is to remove userinfo; `PrivateUpdateSite` also removes the token parameter. `UpdateCenterConfiguration.getSourceUrl(...)` (used in exception messages and the FINE download log) calls this hook, which closes the existing leak path where `connection.getURL()` would echo a tokenised URL.
  4. Catalog code never builds a tokenised URL for storage. `QueueAction.downloadLocation` always comes from the un-tokenised metadata URL and is passed through `redactForDisplay`.
  5. A test-only "canary token" sweep (SC-007) fetches every catalog page, API endpoint and export, plus the audit and system logs, and asserts that the token string is absent.
- **Rationale**: The spec requires the token to go to the site's own origin only, and never to appear anywhere. Repositories such as Artifactory/Nexus accept a query-string token (the PRD's "token parameter name"), so the parameter mechanism is kept but confined to the wire.
- **Alternatives considered**: An `Authorization: Bearer` header was rejected because the spec explicitly lets the site choose the query-parameter name, and some repositories do not accept headers; a header-based mode can be added later. Relying on `HttpURLConnection`'s automatic redirects was rejected because it follows cross-host redirects and exposes the tokenised URL through `getURL()`.

## R7. Which versions can be resolved (policies *Latest patch*, *Pinned*, rollback)

- **Finding**: `update-center.json` (`UpdateSite.Data.plugins`) lists only **one** version per plugin, the newest compatible one. The spec needs older versions: US2-AS1 has the site "listing 3.4.1 and 3.5.0", a request can pin `3.4`, and rollback may pick "a version the entry's site still lists".
- **Decision**: Add a `CatalogVersionIndex` for each site that combines two sources:
  1. The signed `update-center.json` entry, which is always available.
  2. An optional **version index** `plugin-versions.json`, fetched from the same directory as the site's metadata URL. This uses the format published by the Jenkins project's update-center generator: `{"plugins": {"<id>": {"<version>": {"url", "sha256", "requiredCore", "dependencies", ...}}}}`.

  Trust rules for the version index:
  - **Private sites**: the index MUST carry a `signature` block that validates against the site's pinned certificate (same validator as R5). Otherwise it is ignored and only the versions in `update-center.json` can be resolved.
  - **Jenkins project site and mirrors**: if the index carries a signature it is validated with the default trust anchors. If it is unsigned, it is accepted only over HTTPS from the same origin as the site's signed metadata, and only entries with a `sha256` are used. The download is still checked against that SHA-256. This residual risk (integrity rests on TLS for older versions only) is recorded in the plan's Complexity Tracking and can be tightened once the project signs the index.
  - Entries without a checksum are never installable (*Skipped — no checksum in site metadata*, spec edge case).

  The index is refreshed along with the site metadata at the start of each window (FR-023) and cached as `updates/<siteId>.versions.json`.
- **Rationale**: This is the only way to satisfy the multi-version acceptance scenarios without inventing a new signing scheme (out of scope). It degrades safely: without an index, the catalog can still install the newest listed version, and *Latest patch* simply installs nothing when the newest version is a different minor.
- **Alternatives considered**: Building download URLs from the Maven repository (`repo.jenkins-ci.org`) was rejected because those artifacts have no signed checksum and would not work for private sites. Requiring the index to be signed for the Jenkins site was rejected because it would make US2 untestable against the real default site today.

## R8. Version policy semantics

- **Decision**: `VersionPolicy` has three values: `PINNED(version)`, `LATEST_PATCH` and `LATEST`. The "line key" of a version is its first two numeric dot-separated components as parsed by `hudson.util.VersionNumber`. A missing minor counts as `0`, so `760.v1` has key `760.0`; `5.7.0-nw3` has key `5.7`. *Latest patch* means the highest version in the index with the same line key as the installed version (or the pinned version, if not installed) that is not older than it. *Latest* means the highest version overall. Both exclude versions whose `requiredCore` is newer than the running core (spec edge case *Skipped — requires Jenkins X*) and versions with an active security warning (R10). If `hideLatest` is set, `LATEST` is evaluated as `LATEST_PATCH`, and the UI flags the entry (FR-005).
- **Spec inconsistency recorded**: US4 acceptance scenario 4 says that under *Latest patch*, `5.7.1-nw1` "is not installed (different minor)" after `5.7.0-nw3`. Under FR-002's definition (same major.minor), `5.7.1` and `5.7.0` share minor `7`, and the story's own narrative says later internal releases "are picked up by the entry's policy". **Decision: FR-002 governs, so `5.7.1-nw1` IS installed under *Latest patch*.** The acceptance test will use `5.8.0-nw1` to show the "different minor → not installed" case. `/speckit-analyze` should flag this so the spec text can be corrected.
- **Alternatives considered**: Interpreting "patch" as semver with qualifiers was rejected because many Jenkins plugin versions are not semver (`1234.v5678abcd`); `VersionNumber` is the comparator core already uses everywhere.

## R9. Maintenance window scheduling and execution (FR-022–FR-026)

- **Decision**:
  - The schedule is a `CronTabList` string, which already supports a leading `TZ=` line (`CronTabList.create`). It is validated with `doCheckMaintenanceWindow` on the configuration form. When there is no `TZ=` line, the controller's default time zone is used.
  - `MaintenanceWindowTrigger extends PeriodicWork` runs every minute (aligned like `hudson.triggers.Trigger.Cron`) and calls `CronTabList.check(Calendar)`. If the schedule matches and no window is running (`AtomicBoolean`), it hands a `WindowRun` to a dedicated single-thread executor (`Computer.threadPoolForRemoting` is not used). **Apply now** (Overall/Administer, POST) submits the same `WindowRun`. Only one runs at a time (FR-026); actions queued during a run wait for the next one (spec edge case).
  - Steps of a `WindowRun`:
    1. Mark the window started and audit it.
    2. Refresh every site with `UpdateSite.updateDirectlyNow()` and the version index. A site that fails marks its dependent actions *Skipped — site unavailable*.
    3. Build the plan: queued actions plus *Latest patch*/*Latest* entries that resolve to a newer version.
    4. Resolve dependencies (R11).
    5. Run the security-warning gate (R10).
    6. Run the downgrade-conflict check.
    7. For each install, submit `uc.new InstallationJob(plugin, site, ACL.SYSTEM2, false)` built from a resolved `UpdateSite.Plugin` for the exact version, then wait on the `Future`. Rollbacks use `uc.new PluginDowngradeJob(...)` or an install job for a chosen version.
    8. Record the results.
    9. If anything was installed, call `Jenkins.get().safeRestart(reason)`, unless a restart is already scheduled (`UpdateCenter.isRestartScheduled()`), in which case rely on that one (spec edge case). Quiet-down does not block the window.
  - Install jobs run as `ACL.SYSTEM2`, but audit and queue records keep the human actor (`queuedBy`) and the window trigger ("schedule" or the administrator who clicked Apply now).
- **Rationale**: This reuses the exact download, checksum verification, backup (`.bak`) and restart paths the Plugin Manager uses ("the same way the Plugin Manager installs plugins today", FR-023). Installing with `dynamicLoad=false` followed by a safe restart matches the "safe restart" requirement and avoids dynamic-load edge cases.
- **Performance (SC-005)**: `UpdateCenter`'s installer executor is sequential. For 40 plugins at a typical size of 1–10 MB, download time is dominated by bandwidth and stays well under 15 minutes. The safe restart then waits for running builds, which the spec counts as "initiated". No parallel downloader is added.
- **Alternatives considered**: A `Trigger`/`TimerTrigger` was rejected because those are bound to jobs. Using `Timer.get()` directly was rejected: a dedicated executor keeps a long window from blocking other timer tasks.

## R10. Security-warning gate (FR-024, G3)

- **Decision**: `SecurityWarningGate.activeWarnings(pluginId, VersionNumber)` collects warnings from every site's `Data.getWarnings()` where `isPluginWarning(id) && isRelevantToVersion(version)`. It applies to installs, upgrades, policy updates, rollbacks (including the kept `.bak` version from `PluginWrapper.getBackupVersion()`) and every dependency. Warnings that an administrator suppressed in `UpdateSiteWarningsConfiguration` **still block** catalog installs. Administrators who need such a version can use the Plugin Manager, which is unchanged. When the resolved version is warned, the resolver may fall back to the newest non-warned version that satisfies the policy and is newer than the installed one (US2-AS3, "MAY"). It does fall back. If no such version exists, the action is *Skipped — security warning* and the advisory URL (`Warning.url`) is recorded.
- **Rationale**: SC-004 requires zero warned versions installed through the catalog. Suppression is an administrator-UI concession, not an authorization for delegated installs.
- **Alternatives considered**: Honouring suppressions was rejected, because it would let an administrator's local noise filter silently widen what Stewards can install.

## R11. Dependency resolution and binding (FR-023, edge cases)

- **Decision**: `DependencyPlanner` walks the resolved version's `dependencies` (non-optional only). For each dependency:
  1. If it is installed at a sufficient version, skip it.
  2. If it has a catalog entry, resolve from that entry's bound site.
  3. Otherwise resolve from the dependent entry's site, then fall back to the Jenkins project site (`UpdateCenter.getById(ID_DEFAULT)`). It **never** resolves from another private site.

  Newly installed dependencies become catalog entries with policy *Latest patch* and `addedBy = "dependency of <id>"`. If a dependency's only satisfying version is warned or incompatible, the whole chain is skipped with an explanation (US2-AS4). Downgrade conflict: if an install or rollback would set plugin P below a version required by another installed plugin (from `PluginWrapper.getDependents()` and the manifests), the action is not performed and the queue entry explains the conflict.
- **Rationale**: This mirrors `UpdateSite.Plugin.getNeededDependencies()` but adds the binding rules, which the base class does not know about.
- **Alternatives considered**: Calling `UpdateSite.Plugin.deploy()` was rejected because it resolves dependencies from any site via `UpdateCenter.getPlugin`, which would violate the binding rule.

## R12. Source-URL fetch and SSRF protection (FR-014, FR-015, FR-021)

- **Decision**: `SourceUrlFetcher` uses `ProxyConfiguration.newHttpClientBuilder().followRedirects(HttpClient.Redirect.NEVER).connectTimeout(…)` with a manual redirect loop (≤ 5 hops, `http`/`https` only). Before every hop, `DestinationPolicy` resolves the host (`InetAddress.getAllByName`) and refuses the request if **any** resolved address is any of:
  - loopback, any-local, link-local, site-local (RFC 1918) or multicast
  - CGNAT `100.64/10`, `0/8`, `198.18/15` or `240/4`
  - IPv6 ULA `fc00::/7`, or an IPv4-mapped or translated form of any of the above
  - a literal private IP

  The only exception is a host or CIDR on the administrator allow-list. A refusal shows an explanatory message and never any content. Limits: one 20-second overall deadline (`HttpRequest.timeout` plus an elapsed-time check while reading the body), and a 5 MB cap enforced by a counting stream that aborts. For recognised archives (ZIP magic, `META-INF/MANIFEST.MF` with `Short-Name`), `ArtifactInspector` reads the manifest attributes `Short-Name`, `Plugin-Version`, `Jenkins-Version` and `Plugin-Dependencies` and computes the size and SHA-256. For update-site JSON, it parses the plugin's entry and checksum (an unsigned URL-provided `update-center.json` is preview-only; its listed artifact is then fetched with the same policy). Unrecognised responses keep the status, the content type and the first 2048 bytes, decoded as UTF-8 with replacement characters and rendered escaped (`<pre>` with Jelly escape-by-default). When a proxy is configured, the destination check still runs on the locally resolved addresses, and the proxy's own policy applies after that. The JVM's positive DNS cache (default 30 s) means the connection reuses the address that was just validated, which mitigates DNS rebinding. The remaining risk is recorded.
- **Install time (FR-021)**: The same fetcher downloads the artifact again into the window's work directory. A transient `SourceUrlSite extends UpdateSite` (never registered in `UpdateCenter`) supplies `connect()` with the same destination policy, and its `UpdateSite.Plugin` carries the approved SHA-256, so `UpdateCenter.verifyChecksums` rejects a mismatch. The queue status maps to *Failed — Checksum mismatch*.
- **Rationale**: The spec's SSRF rules are explicit. The JDK `HttpClient` plus `ProxyConfiguration` is the modern core pattern (the old `ProxyConfiguration.open` is deprecated for new code).
- **Alternatives considered**: An allow-list of public domains only was rejected because the spec wants public destinations by default. Doing no DNS check and relying on a proxy was rejected because many controllers have no proxy.

## R13. Audit log (FR-031, FR-032)

- **Decision**: `CatalogAuditLog` writes one line per event to the JUL logger `jenkins.plugins.catalog.audit` at `INFO`, and to a `java.util.logging.FileHandler` at `JENKINS_HOME/logs/plugin-catalog/audit.%g.log` (size-based rotation, 10 MB × 10 files). The rotation size and count are configurable via `SystemProperties`, consistent with other core log files. Lines are a single-line JSON object: `{ts, event, actor, subjectType, subjectId, details}`. Details come from an allow-listed set of fields per event type, so tokens can never be passed. Download logging (FR-032) goes to the logger `jenkins.plugins.catalog` at `INFO` with the plugin id, version and redacted location.
- **Rationale**: A dedicated logger lets administrators route it to SIEM through the existing log recorder UI. The JSON line format is machine-readable for Brightline. Rotation keeps disk use bounded ("follows the controller's log retention").
- **Alternatives considered**: Writing into the system log only was rejected because the spec requires a dedicated file. Using the audit-trail plugin was rejected because it is not part of core.

## R14. Request approvals, revisions and concurrency (FR-017, FR-018, edge cases)

- **Decision**: `PluginRequest` has an integer `revision` that increments on every **material** edit (plugin, version, site, URL, or a preview whose id, version or SHA-256 differs). Each `Approval` stores `{userId, timestamp, revision}`. The approve form posts the revision the reviewer saw; a mismatch is refused with "the request changed, please review again". Approval is counted only if:
  - the approver ≠ requester,
  - the approvers are distinct,
  - `approval.revision == request.revision`, and
  - each approver **currently** holds `PluginCatalog.INSTALL` or `Jenkins.ADMINISTER`. This is re-checked for the first approver when the second approval arrives, using `User.getById(id,false).impersonate2()` and the ACL; if the user cannot be impersonated, the approval does not count.

  All mutations go through `RequestStore.update(id, fn)`, which holds a per-request lock, reloads, applies, appends `RequestEvent`s and saves atomically. The second of two concurrent operations therefore sees the latest state. On approval the transition to *Approved* runs `CatalogService.applyApprovedRequest(...)` inside the same lock, so it happens exactly once. The SHA-256 used at install time is the preview's SHA-256 at the approved revision (FR-021).
- **Rationale**: This implements the spec's tightened two-person rule and integrity guarantees directly in the data.
- **Alternatives considered**: Optimistic concurrency based on file timestamps was rejected because a revision counter is explicit and testable.

## R15. Remote API and export (FR-020, FR-029)

- **Decision**: `QueueAction` and `PluginRequest` are `@ExportedBean`s. `/pluginCatalog/queue/api/json` (and `/xml`) exports exactly the fields the queue page shows, with `downloadLocation` already redacted at the model level, so UI and API cannot diverge (US8-AS1). Request history export: `/pluginCatalog/requests/<id>/history.json` (machine-readable, stable schema in `contracts/`) and `/pluginCatalog/requests/<id>/history` (printable HTML using a print stylesheet). Both require Overall/Read. Overall/SystemRead implies Read, so auditors can use them too.
- **Rationale**: Stapler `@Exported` is the core remote-API convention, and redacting at the model level is the safest way to keep both views identical.
- **Alternatives considered**: CSV export was rejected: the history has nested events, and JSON plus a printable page meet "machine-readable and printable".

## R16. Frontend

- **Decision**: Use Jelly views in `core/src/main/resources/jenkins/plugins/catalog/**` built from existing components: `l:layout`, `l:app-bar`, `jenkins-table`, `l:tabBar`, `f:form`, `l:dialog`, the same layout and icons as `hudson/PluginManager/*.jelly`, and Jelly escape-by-default (`<?jelly escape-by-default='true'?>`). A small ES module `src/main/js/pages/plugin-catalog/index.js` (registered as webpack entry `pages/plugin-catalog`) handles the plugin search-as-you-type (reusing the Plugin Manager search endpoint pattern), the version picker and the preview polling. Styles use existing SCSS tokens, with no new colour palette. Strings live in `Messages.properties` and `*.properties` next to the Jelly views. Accessibility (WCAG 2.1 AA, FR-036): labelled form controls, status messages in `aria-live` regions, and tables with `<th scope>`.
- **Rationale**: Matches FR-036 ("existing Plugin Manager look and components") and the repository's Jelly + webpack setup.
- **Alternatives considered**: A React or SPA page was rejected because core does not use it.

## R17. Housekeeping (FR-030)

- **Decision**: `CatalogHousekeeping extends AsyncPeriodicWork` runs daily and removes completed `QueueAction`s whose `finishedAt` is older than 400 days. The period is a `SystemProperties` constant for tests. Requests are never purged (spec assumption).
- **Alternatives considered**: Purging at window time was rejected because controllers without a window would never purge.

## R18. Enablement seeding (FR-001, US3-AS3)

- **Decision**: The first time the catalog is enabled (the `seeded` flag is false), every `PluginWrapper` in `Jenkins.get().getPluginManager().getPlugins()` becomes `CatalogEntry(PINNED(version))`, bound to the site that currently lists the plugin. The site is chosen in Sites order; when no site lists it, the entry is left unbound ("installed manually") and must be bound by an administrator before it can be acted on. `addedBy` is the administrator. `seeded` is then set to true. On re-enable, only installed plugins without an entry are added as *Pinned*, and nothing is duplicated. Disabling hides the catalog UI, stops windows and refuses mutations, but keeps all data.
- **Rationale**: Directly implements FR-001 and US3-AS1/AS3.

## R19. Testing strategy

- **Decision**:
  - **Unit tests** (JUnit 5, `core/src/test/java/jenkins/plugins/catalog/`) cover `VersionPolicy` resolution, `DestinationPolicy` address classification (IPv4/IPv6/mapped/allow-list CIDR), `ArtifactInspector` manifest parsing, URL redaction, approval counting and revision rules, and audit-line rendering.
  - **Integration tests** (JUnit 5 `@WithJenkins` / `JenkinsRule`; `JenkinsSessionExtension` for persistence across restarts; `test/src/test/java/jenkins/plugins/catalog/`) cover every user-story acceptance scenario. They use a local Jetty-served fake update site, whose signed metadata is generated in-test with a throwaway X.509 key pair (the approach already used for update-center signature tests). They use test `.hpi`s from `test/src/test/resources/plugins/` and `MockAuthorizationStrategy` for permissions, and stub restarts via `RestartListener`/`JenkinsRule`.
  - **Frontend**: Vitest for the JS module, for search debounce and preview state.
  - **Static checks**: Spotless, SpotBugs (Max/Medium), the access-modifier checker and ESLint must pass, as in the existing build.
- **Rationale**: This is the repository's existing test stack. No new test dependencies are needed.
