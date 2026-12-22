# Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question from the plan's Technical Context. Nobody was available
to answer questions, so each item below is a decision made from the spec, the PRD decisions already recorded in
the spec, and how Jenkins core works today (`hudson.model.UpdateCenter`, `hudson.model.UpdateSite`,
`jenkins.util.JSONSignatureValidator`, `hudson.PluginManager`, `hudson.scheduler.CronTabList`,
`hudson.ProxyConfiguration`). Each item uses the format *Decision / Rationale / Alternatives considered*.

---

## R1. Where the feature lives and how it is packaged

- **Decision**: Implement in Jenkins core (`core` module) in a new package `jenkins.plugins.catalog`
  (next to the existing `jenkins.plugins.DetachedPluginsUtil`). Views go in
  `core/src/main/resources/jenkins/plugins/catalog/**`, front-end code in `src/main/js/pages/plugin-catalog/`
  with a webpack entry `pages/plugin-catalog`, styles in `src/main/scss/pages/_plugin-catalog.scss`, functional
  tests in `test/src/test/java/jenkins/plugins/catalog/`, unit tests in `core/src/test/java/jenkins/plugins/catalog/`.
- **Rationale**: The feature adds a core permission, changes who may trigger plugin installs, and has to reuse
  package-private update-center internals (checksum verification, `.bak` handling). A plugin cannot add a
  permission that core's own install paths honour, and could be uninstalled by the people it is meant to
  constrain. The PRD targets this repository.
- **Alternatives considered**: A separate plugin (rejected: needs non-API access to `UpdateCenter`, and the
  catalog would govern its own installation). Putting classes into `hudson.model` (rejected: new code in core
  uses the `jenkins.*` namespace).

## R2. Permission model

- **Decision**: New `PermissionGroup` `PluginCatalog.PERMISSIONS` (title "Plugins") and
  `PluginCatalog.INSTALL = new Permission(PERMISSIONS, "Install", description, Jenkins.ADMINISTER, PermissionScope.JENKINS)`.
  Overall/Administer implies it; Overall/Manage does not. Read-only access uses `Jenkins.SYSTEM_READ`
  (all catalog pages) and `Jenkins.READ` (catalog, requests, queue, history). Administrator-only actions call
  `Jenkins.get().checkPermission(Jenkins.ADMINISTER)`. Every `do*` method is `@POST`/`@RequirePOST` (crumb
  protected by the existing `CrumbFilter`).
- **Rationale**: Mirrors `PluginManager.UPLOAD_PLUGINS`/`CONFIGURE_UPDATECENTER` (implied by ADMINISTER) while
  being a separate group so matrix-auth/role-strategy render it as "Plugins/Install". The description
  (FR-002) explicitly says holders can cause reviewed plugin code to be installed.
- **Alternatives considered**: Reusing Overall/Manage (rejected by FR-002, and Manage holders would silently
  gain the right). Making it imply Manage (rejected; least privilege).

## R3. Private update sites: in the UpdateCenter list or separate?

- **Decision**: `PrivateUpdateSite extends hudson.model.UpdateSite` instances are stored in the catalog's own
  store (`$JENKINS_HOME/plugin-catalog/sites.xml`) and are **not** added to `UpdateCenter.getSites()`. Their
  ids are namespaced `catalog-<slug>` so their cached metadata files (`$JENKINS_HOME/updates/<id>.json`) cannot
  collide with existing sites. **Manage as private site** (admin) creates a `PrivateUpdateSite` with the existing
  site's URL and a certificate the admin provides. The original `UpdateCenter` site is left as is (FR-019,
  "unconverted sites keep their position and behaviour"); the admin may remove it through the existing
  Plugin Manager UI.
- **Rationale**: `UpdateCenter.getPlugin(id)` and the Plugin Manager's *Updates* tab are first-site-wins. If
  Steward-owned sites were in that list, any Steward could change what an administrator installs with
  "Update all" (violates FR-005 and the spec's "site order never changes resolution" decision). Subclassing
  `UpdateSite` still reuses metadata download, JSONP stripping, the `Data`/`Plugin`/`Warning` model, and
  signature checks.
- **Alternatives considered**: Inserting private sites into `UpdateCenter.sites` before `default` as the PRD
  describes (rejected for the reasons above). A completely new metadata parser (rejected: duplicates
  well-tested code).

## R4. Per-site signature trust

- **Decision**: `PrivateUpdateSite#getJsonSignatureValidator(String)` returns a `SiteScopedSignatureValidator`
  (subclass of `JSONSignatureValidator`) whose `loadTrustAnchors` returns exactly one `TrustAnchor` built from
  the site's stored PEM certificate. It never reads `WEB-INF/update-center-rootCAs` or
  `$JENKINS_HOME/update-center-rootCAs`, and nothing writes the PEM there. The registered certificate may be the
  signing certificate itself or the CA that issued it; both are tested. `DownloadService.signatureCheck`
  (`hudson.model.DownloadService.noSignatureCheck`) keeps its controller-wide meaning and is surfaced on the Sites
  page and in Test connection (spec edge case).
- **Rationale**: FR-012: certificate trusted only for its own site, never global. Overriding the existing
  protected hook (`@since 2.21`) is the supported extension mechanism.
- **Alternatives considered**: Dropping the PEM into `update-center-rootCAs` (rejected: global trust, would let
  any Steward sign metadata for the default site).

## R5. Access tokens: storage, transmission, redaction

- **Decision**: Stored as `hudson.util.Secret` (encrypted at rest by `ConfidentialStore`), never serialised to
  views (the form field is a `f:password` that is always rendered empty; leaving it blank keeps the stored
  value; a "clear token" checkbox removes it). `PrivateUpdateSite#connect(URL)` appends
  `<tokenParam>=<token>` **only** if the target URL's scheme, host and port equal those of the site's metadata
  URL; redirects are followed manually (`setInstanceFollowRedirects(false)`, max 5 hops) and the token is
  dropped on any hop to a different origin. `UpdateSite.preValidate(URL)` is overridden to enforce
  `https` (unless an admin allowed `http` for that site). A shared `TokenRedactor` replaces the value of the
  token parameter with `****` in every URL that is logged, stored on a queue action, audited or rendered.
  Changing the metadata URL clears the token (FR-016).
- **Rationale**: FR-015/016/041/042, spec decision "tokens are confined to their site". Manual redirects are
  needed because `HttpURLConnection` re-sends the full URL (with query) on cross-host redirects if the server's
  `Location` preserves it.
- **Alternatives considered**: Sending the token as an HTTP header (preferred technically, but Artifactory/Nexus
  setups in the PRD use a query parameter; a header option can be added later without data changes).

## R6. Which versions exist on a site (needed for *Latest patch*, rollback picker)

- **Decision**: Version candidates for a site come from (1) the signed site metadata (`update-center.json`,
  newest version per plugin, already tiered by the controller's core version for the Jenkins project site) and
  (2) the sibling `plugin-versions.json` at the same base URL when present. `plugin-versions.json` from a
  private site is accepted only if it carries a valid signature under that site's certificate (same JSON
  signature format); otherwise only the metadata's single version is used. For the Jenkins project site,
  `plugin-versions.json` is accepted when fetched over `https` from the same origin as the signed metadata and
  every artifact downloaded through it must match its `sha256`. Versions are compared with
  `hudson.util.VersionNumber`. The parsed version index is cached per site and refreshed with the metadata.
- **Rationale**: Standard update-site metadata lists only the newest version, so *Latest patch* (3.4 → 3.4.1
  while 3.5.0 exists) and "pick a version from the bound site" for rollbacks are impossible without a version
  index. `plugin-versions.json` is the established format used by the Jenkins project's tooling.
- **Alternatives considered**: Only the newest version (rejected: breaks US5 scenario 1 and US6 scenario 3).
  Download each candidate `.hpi` to inspect it (rejected: cost, and still no signed hash).
- **Residual risk (documented in plan)**: integrity of non-newest default-site versions relies on HTTPS to the
  Jenkins project's origin plus the `sha256` in `plugin-versions.json`, as for the project's own installation
  tooling.

## R7. Version policy resolution

- **Decision**: `VersionPolicy` is an enum `PINNED`, `LATEST_PATCH`, `LATEST`. *Latest patch* = the newest
  candidate whose first two numeric components equal those of the baseline (installed version, else requested
  version). Numeric components are parsed from the leading dotted digits (`760.v1` → `[760]`; `5.7.0-nw3` →
  `[5,7]`). If fewer than two can be found, the entry page states *Latest patch* is not available and the
  validation for that policy fails (spec edge case). Candidates are filtered, in order: requiredCore ≤ running
  core; no active security warning; newer than or equal to the baseline (upgrades only; downgrades only through
  rollback). If the filtered set is empty because of core, the action is *Skipped — incompatible core*; if
  because of warnings, *Skipped — security warning*.
- **Rationale**: Spec assumption "first two numeric components", FR-032, FR-033, US5.
- **Alternatives considered**: Semver libraries (rejected: Jenkins versions are not semver).

## R8. What counts as an "active security warning"

- **Decision**: A version is blocked if any `UpdateSite.Warning` of type `PLUGIN` with `name == pluginId` and
  `isRelevantToVersion(version)` exists in the metadata of **any** site the controller knows (all
  `UpdateCenter` sites plus all catalog private sites), regardless of whether an administrator has hidden that
  warning in `UpdateSiteWarningsConfiguration` (hiding is a notification preference, not an approval). If the
  Jenkins project (`default`) site is configured and its metadata could not be refreshed in this window and the
  cached copy is older than 48 hours, catalog actions fail with *Failed — security warnings unavailable*
  (fail closed). Advisory links come from `Warning.url`.
- **Rationale**: FR-033, SC-004: "no path" may install a warned version, so a private site must not be able to
  suppress a warning published by the Jenkins project for the same id, and stale data must not be treated as
  "no warnings".
- **Alternatives considered**: Only the bound site's warnings (rejected: private site could omit them).
  Honouring admin suppression (rejected: G3 is a hard rule).

## R9. Dependency resolution

- **Decision**: `CatalogResolver` computes an install plan per action before any download: for each required
  (non-optional) dependency that is missing or older than required, use the dependency's own catalog entry and
  bound site; otherwise the `default` site; otherwise the dependent's bound site. Optional dependencies are only
  upgraded when installed and too old, as `PluginManager` does today. Cycles or unresolvable dependencies fail
  the whole action naming the dependency. Any dependency blocked by a warning or incompatible core blocks the
  dependent (*Skipped — security warning: dependency `<id>`*). Dependencies installed through the catalog that
  had no entry get a new entry *Pinned* to the installed version, `addedBy` = the user who queued the parent,
  `origin` = the parent's request, so the catalog stays the complete list (G2).
- **Rationale**: FR-014, US5 scenario 5, edge case "dependency cycle".
- **Alternatives considered**: `UpdateSite.Plugin.deploy()` dependency handling (rejected: first-site-wins via
  `UpdateCenter.getPlugin`).

## R10. Download, verification and atomic install

- **Decision**: Two-phase per action. **Stage**: download every artifact in the action's plan into
  `$JENKINS_HOME/plugin-catalog/staging/<actionId>/` using the existing download path
  (`UpdateCenter.UpdateCenterConfiguration#download` via the site's `connect`) and verify checksums with the
  existing `UpdateCenter.verifyChecksums(WithComputedChecksums, UpdateSite.Entry, File)` against the signed entry
  (or, for source-URL actions, against a synthetic entry whose only digest is the approved SHA-256).
  **Commit**: only if all artifacts verified, move them into `plugins/` with the same `.jpi`/`.bak` semantics as
  `InstallationJob#replace` (previous file becomes `<id>.bak`, which is what rollback and the Plugin Manager's
  "Downgrade" use). To avoid duplication, the minimal core change is to expose the existing download+verify and
  replace helpers as `@Restricted(NoExternalUse.class)` methods on `UpdateCenter` rather than copying them.
  Each download logs `Downloading <plugin> <version> from <redacted location>` at INFO (FR-041).
- **Rationale**: Spec: "nothing partial is installed for that action"; FR-029 SHA-256 pinning; reuse existing
  checksum code (FR-032 "same way the Plugin Manager installs plugins today").
- **Alternatives considered**: Submitting `InstallationJob`s directly (rejected: installs dependencies one by one,
  so a later checksum failure leaves a partial install).

## R11. Maintenance window scheduling and execution

- **Decision**: `MaintenanceWindowTrigger extends PeriodicWork` (`getRecurrencePeriod()` = 1 minute, aligned to
  the minute) evaluates `CronTabList.create(("TZ=" + tz + "\n") + spec, Hash.from("plugin-catalog"))` against
  the current time, exactly like `hudson.triggers.Trigger` evaluates cron, so `H`, aliases and `TZ=` work.
  Schedule validation reuses `CronTabList.checkSanity()` and `CronTabList.getValidTimezone()` in a
  `doCheckSchedule` form validator. Execution runs on a dedicated single-thread executor
  (`MaintenanceWindowRunner`) guarded by an `AtomicReference<WindowRun>`; a trigger while running is recorded as
  *Skipped — window already running*. If the UpdateCenter has non-terminal `InstallationJob`/`DownloadJob`s, the
  window waits up to 10 minutes, then is skipped and recorded. Windows run as `ACL.SYSTEM2`; the triggering user
  (Apply now / Roll back now) is recorded on the run.
- **Rationale**: FR-031, FR-034, edge case "two windows never run at once".
- **Alternatives considered**: A hidden job with a TimerTrigger (rejected: shows up as an item, needs an executor).

## R12. Safe restart and completion tracking

- **Decision**: If at least one action committed, call `Jenkins.get().safeRestart("Plugin catalog maintenance window <id>")`
  (waits for running builds, like **Restart when no jobs are running**). Committed actions are set to
  *Awaiting restart*. An `@Initializer(after = InitMilestone.PLUGINS_STARTED)` hook reconciles after startup:
  if the active `PluginWrapper` version equals the resolved version → *Installed*, else *Failed — not active
  after restart*. If `RestartNotSupportedException`, the run is recorded as *Awaiting restart* with a message
  for administrators (no automatic restart possible).
- **Rationale**: FR-032, FR-038, US1 scenario 6, edge case "running builds never finish".

## R13. Source-URL fetching (preview and install) and SSRF protection

- **Decision**: `SourceUrlFetcher` uses `ProxyConfiguration.newHttpClientBuilder()` with
  `followRedirects(NEVER)`, a 20 s total deadline (single `CompletableFuture` deadline, not per read),
  no cookie handler, no `Authorization`, and manual redirects (max 5). Before every hop:
  scheme ∈ {http, https}; host resolved with `InetAddress.getAllByName`; **every** address must be public
  (reject loopback, any-local, link-local incl. `169.254.0.0/16`/`fe80::/10`, site-local/RFC 1918,
  `100.64.0.0/10`, unique-local `fc00::/7`, multicast, IPv4-mapped forms of those, and the controller's own
  interface addresses and Jenkins root-URL host) unless the host matches the admin allow-list (exact host or
  `*.suffix`). The body is read through a counting stream capped at 5 MB (configurable via system property
  `jenkins.plugins.catalog.SourceUrlFetcher.maxBytes`, default 5 MiB); exceeding it aborts with a size-limit
  message. Recognition: ZIP magic + `META-INF/MANIFEST.MF` with `Short-Name` → plugin file (manifest parsed
  from a temp file, no class loading; manifest entry capped at 64 KB); JSON or JSONP (`updateCenter.post(...)`)
  with a `plugins` object → metadata. Otherwise: status, content type and first 2 KB, rendered escaped
  (`<pre>` with Jelly default escaping, `escape-by-default='true'`). Rate limit: per-user token bucket,
  10 previews per 10 minutes (system property overridable), in memory. Blocked previews are audited.
  Administrators are subject to the same scheme/time/size limits; the destination check is skipped for
  administrators per the spec ("when previewed by a non-administrator"), and audited.
  The same destination checks apply again when the window downloads a source-URL artifact.
- **DNS rebinding**: the address check and the connection resolve the same name within milliseconds; the JVM's
  positive DNS cache (default 30 s, `networkaddress.cache.ttl`) returns the checked address to the HTTP client.
  When a proxy is configured, the proxy performs the connection; the check still runs on the controller's view
  of the name. Both are documented as residual risk.
- **Rationale**: FR-021, FR-022, US4 scenarios 3–5, 7.
- **Large plugin files**: a direct `.hpi` larger than 5 MB cannot be previewed; the size-limit message tells the
  requester to use the vendor's update-site metadata URL instead (metadata is small and carries the SHA-256).
  This keeps the spec's 5 MB limit literal.
- **Alternatives considered**: Apache HttpClient with a custom DNS resolver to pin IPs (rejected: new core
  dependency). Raising the cap for plugin archives only (rejected: contradicts FR-022 as written; admins can
  change the property).

## R14. Source-URL metadata requests

- **Decision**: For an update-site metadata URL, the requester picks one plugin; the preview records that
  plugin's id, version, `url`, declared `sha256`, requiredCore and dependencies. The metadata need not be signed
  (there is no registered certificate), so the approved artifact is pinned by the declared `sha256` (required:
  a metadata entry without `sha256` cannot be approved and the preview says so) and the recorded download URL.
  At install the artifact must match (FR-029). Policy for source-URL entries is effectively *Pinned* to the
  approved hash; *Latest patch* is refused for source-URL requests with an explanation (no signed source for
  later versions).
- **Rationale**: Only reviewed bytes may be installed from an unsigned source.
- **Alternatives considered**: Allow *Latest patch* on unsigned vendor metadata (rejected: unreviewed code path).

## R15. Request workflow, approval binding and concurrency

- **Decision**: `PluginRequest` has a monotonically increasing `revision` incremented on every substantive edit
  (plugin, version, source URL, policy, bound site) and a `contentDigest` (SHA-256 over a canonical string of
  those fields plus the preview's artifact hash). The approve form posts the `revision` it rendered; a mismatch
  is refused with "This request changed since you loaded it; please re-review" (FR-026). All state transitions
  go through `PluginRequestStore` methods that hold one store-wide lock, persist the request, then create the
  catalog entry and queue action inside the same critical section, guarded by `request.status == PENDING`, so
  concurrent approvals produce exactly one transition (edge case "approval races", FR-027). Approvals record
  user id, time, revision and digest. Eligibility is checked at approval time
  (`INSTALL` permission and `user != requester`); earlier approvals stay valid if the approver later loses the
  permission. Rejection requires a non-blank comment. Approved/rejected requests are immutable.
- **Rationale**: FR-024–FR-027, US2.

## R16. Persistence

- **Decision**: XStream XML via `hudson.XmlFile` and `Jenkins.XSTREAM2` with class aliases, using
  `AtomicFileWriter` (default `XmlFile` behaviour):
  - `$JENKINS_HOME/jenkins.plugins.catalog.PluginCatalogConfiguration.xml` — enabled flag, schedule, time zone,
    allow-list, `http` allowance (a `GlobalConfiguration`).
  - `$JENKINS_HOME/plugin-catalog/entries.xml` — catalog entries.
  - `$JENKINS_HOME/plugin-catalog/sites.xml` — private sites, order, owners, encrypted tokens.
  - `$JENKINS_HOME/plugin-catalog/requests/<number>.xml` — one file per request, including its history; plus
    `requests/nextNumber`.
  - `$JENKINS_HOME/plugin-catalog/queue.xml` and `windows.xml` — queue actions and window runs.
  - `$JENKINS_HOME/logs/plugin-catalog/audit.log` — append-only JSON Lines audit log, plus logger
    `jenkins.plugins.catalog.audit`.
  Retention: `CatalogRetentionWork extends AsyncPeriodicWork` (daily) purges completed queue actions and window
  runs older than 400 days (`jenkins.plugins.catalog.retentionDays`). Requests are never purged (FR-036).
  The audit log rotates at 10 MB keeping 10 files (`java.util.logging.FileHandler` pattern) — audit files are
  never purged by the catalog.
- **Rationale**: Jenkins core stores configuration as XStream XML under `JENKINS_HOME`; one file per request
  scales to thousands of requests and keeps writes small. Configuration-as-code (in the CasC plugin, out of
  scope) binds to the `GlobalConfiguration` and data-bound setters.
- **Alternatives considered**: An embedded database (rejected: not used in core).

## R17. UI technology and accessibility

- **Decision**: Jelly views with the existing layout library (`l:layout`, `l:app-bar`, `l:tabBar`/side panel as on
  the Plugin Manager pages, `f:form`, `f:entry`, `l:confirmationLink`), Jenkins design-library components and
  icons, no inline JavaScript (CSP: behaviour in `src/main/js/pages/plugin-catalog/*.js` bundled by webpack,
  loaded with `st:adjunct`/`<script src>`), i18n via `Messages.properties`/Jelly `.properties`. Site reordering
  uses **Move up** / **Move down** buttons (form POSTs), no drag and drop. Tables use `<th scope>`, status uses
  text plus icon (not colour only), forms have labels, focus order follows the DOM (WCAG 2.1 AA, FR-043).
  Preview fetches and Test connection are asynchronous `fetch()` POST calls with crumbs, results inserted as text
  nodes.
- **Rationale**: FR-043 "existing Plugin Manager look and components".

## R18. Navigation and URL space

- **Decision**: `PluginCatalog` is a `RootAction` at `/plugin-catalog/`, visible in the side panel to Overall/Read
  when enabled (icon `symbol-plugins`). A `ManagementLink` (`PluginCatalogLink`, category `CONFIGURATION`,
  required permission `SYSTEM_READ`) links to it from **Manage Jenkins**. The on/off switch, schedule, time zone,
  allow-list live in `PluginCatalogConfiguration`, a `GlobalConfiguration` with
  `GlobalConfigurationCategory.Security` so it renders on **Manage Jenkins → Security** (Administer only,
  FR-001); the catalog's *Settings* tab is a read-only mirror for SystemRead with a link for admins.
  When disabled, all `do*` mutators return 403 with "Plugin catalog is disabled" (US7-1), the RootAction is
  hidden from Read users, and no window runs.
- **Rationale**: Spec places the toggle in Manage Jenkins → Security; requests must be reachable by any reader.

## R19. Audit events

- **Decision**: `CatalogAuditLog.record(AuditEvent)` writes one JSON object per line
  (`time`, `type`, `user`, `object`, `summary` before/after) and logs at INFO on `jenkins.plugins.catalog.audit`.
  Event types are an enum covering FR-040's list. Every value passes through `TokenRedactor` and summaries
  never include `Secret` values (only "token changed"/"token cleared"). Request history events are stored on the
  request itself (for export) and also mirrored to the audit log.
- **Rationale**: FR-040–FR-042, SC-006.

## R20. Testing approach

- **Decision**:
  - Unit tests (JUnit 5, `core/src/test/java/jenkins/plugins/catalog/`): `VersionPolicyTest`,
    `DestinationPolicyTest` (address classification table), `TokenRedactorTest`, `PluginRequestTest`
    (state machine), `CatalogResolverTest` (pure, with fake site data), `SourceArtifactParserTest`.
  - Functional tests (JUnit 5 `@WithJenkins`, `test/src/test/java/jenkins/plugins/catalog/`): permissions with
    `MockAuthorizationStrategy`; request → two approvals → Apply now → restart simulation (assert staged files
    and queue state; `RestartListener`/`Lifecycle` stubbed as in existing UpdateCenter tests); private site
    served from the harness's Jetty with metadata signed by a test certificate generated in the test (Bouncy
    Castle is available in the test classpath via `bouncycastle-api`); token never in page HTML, `api/json`,
    audit log or `LoggerRule` output; SSRF table against `127.0.0.1`, `169.254.169.254`, `10.0.0.1`, `[::1]`,
    redirects to private addresses; approval race with two concurrent threads; CSRF (`WebClient` without crumb).
  - Front-end: Vitest for the preview/test-connection helpers (escape-only rendering).
  - Existing suites `UpdateCenterTest`, `UpdateSiteTest`, `PluginManagerTest` must still pass (FR-005).
- **Rationale**: Repository conventions (CONTRIBUTING.md test profiles; JUnit 5 + jenkins-test-harness).

## R21. Constitution

- **Decision**: `.specify/memory/constitution.md` is the unfilled template (no ratified principles). The plan's
  gates therefore use the Jenkins core contribution conventions (CONTRIBUTING.md, `docs/`): existing modules and
  frameworks only, tests with every change, `spotless`/Checkstyle/SpotBugs clean, `@since TODO` on new public API,
  `@Restricted(NoExternalUse.class)` for internal API, i18n via `Messages`, security review for
  permission/HTTP changes, and backward compatibility of existing behaviour.
- **Rationale**: The skill requires a constitution check; with no ratified constitution the repository's own
  written rules are the closest authority. Recorded here so the next step can ratify a constitution if desired.

## R22. Configuration-as-code friendliness

- **Decision**: `PluginCatalogConfiguration`, `CatalogEntry`, and `PrivateUpdateSite` use `@DataBoundConstructor`
  / `@DataBoundSetter` and `Secret` for the token so the CasC plugin (separate release, out of scope) can bind them.
- **Rationale**: Spec assumption on CasC; no work beyond exposing data-bound configuration.
