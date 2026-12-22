# Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog-requests` | **Date**: 2026-12-13 | **Plan**: [plan.md](plan.md)

This document resolves every open point from the plan's Technical Context and records the decisions taken without
access to the PRD owner (the run is unattended; each decision states what was chosen and why so it can be revisited
in review). Paths are relative to the repository root.

---

## R-01 Where the feature lives (core vs. plugin)

- **Decision**: Implement in Jenkins core, module `core`, new package `jenkins.plugins.catalog` (Java), Jelly views
  under `core/src/main/resources/jenkins/plugins/catalog/`, one webpack page bundle under
  `src/main/js/pages/plugin-catalog/`, integration tests in `test/src/test/java/jenkins/plugins/catalog/`.
  All new Java types are `@Restricted(NoExternalUse.class)` except the permission constants, the extension of
  `UpdateSite` and the exported REST beans.
- **Rationale**: The spec adds a new core permission (*Plugins/Install*), modifies trust decisions of the core
  update-center machinery (signature validators, connection decoration, install jobs), and is described as an
  opt-in addition to the core Plugin Manager. A plugin cannot add itself to the "things a Steward may install"
  boundary safely (it would itself have to be installed by an administrator and could be removed by one), and the
  PRD treats it as a core feature. `jenkins.plugins` already exists (`DetachedPluginsUtil`) and is the natural home.
  Restricting the API keeps the core public surface minimal, consistent with how recent core features
  (`jenkins.security.csp`, `UpdateSiteWarningsConfiguration`) were introduced.
- **Alternatives considered**: (a) a detached plugin — rejected: the permission and trust hooks would need new core
  extension points anyway, and the feature must exist before any self-service install. (b) extending
  `hudson.PluginManager` directly — rejected: the spec requires Manage Jenkins → Plugins to stay unchanged, and
  `PluginManager` is already very large.

## R-02 Private sites must not join `UpdateCenter.getSites()`

- **Decision**: Private sites are instances of a new `PrivateUpdateSite extends hudson.model.UpdateSite` but are
  held in the catalog's own registry (`PrivateSiteRegistry`), **not** added to `UpdateCenter.getSites()`. The
  catalog's resolver (R-05) is the only code that looks plugins up on them. A hand-configured custom site that an
  administrator converts with **Manage as private site** stays exactly where it is in `UpdateCenter.getSites()`
  (FR-018 "without changing it otherwise"); the registry records an *adopted* record referencing its id.
- **Rationale**: `UpdateCenter.getPlugin(String)` and `UpdateSite.Plugin.getNeededDependencies()` walk all
  `UpdateCenter` sites "first site wins". Adding a Steward-registered site there would let that one person shadow
  `git` or any library plugin for the Plugin Manager *and* every dependency resolution on the controller — exactly
  the controller-wide code injection the spec forbids (FR-015, FR-022, edge case "Plugin id shadowing"). Keeping
  them out of that list also guarantees "Catalog turned off → private sites stop being used" with no extra code
  in the Plugin Manager.
- **Reuse retained**: `UpdateSite.Data` parsing, `Warning` parsing, `Plugin` entries, data-file caching,
  `createInstallationJob(...)`, `connect(URL)` and `getJsonSignatureValidator(String)` overrides all work for an
  `UpdateSite` that is not in the global list (they only use `UpdateSite.this` and `Jenkins.get()`).
- **Alternatives considered**: inserting private sites in `UpdateCenter.getSites()` ahead of `default` (PRD §7.2)
  — rejected for the shadowing reason above; a separate non-`UpdateSite` model — rejected, it would duplicate the
  signed-metadata parser and installation-job plumbing.

## R-03 Per-site signature trust (FR-013)

- **Decision**: `PrivateUpdateSite.getJsonSignatureValidator(name)` returns a `PinnedCertificateSignatureValidator`
  (subclass of `jenkins.util.JSONSignatureValidator`) whose `loadTrustAnchors(...)` returns **only** the site's
  registered X.509 certificate. Metadata is accepted only when the signature chain terminates in that
  certificate. The certificate is parsed and validated at registration (PEM decode, X.509, `checkValidity()` now);
  invalid/expired certificates are refused with a form error. **Test connection** runs the same validator on a
  freshly downloaded copy without writing it (FR-014) and maps results to *valid / invalid / certificate mismatch /
  expired*.
- **Rationale**: The default validator trusts `WEB-INF/update-center-rootCAs` plus `$JENKINS_HOME/update-center-rootCAs`.
  Pinning to the registered certificate means a Steward's site can never be trusted by virtue of another site's
  certificate and vice versa, which is what makes the second-person approval of the certificate (FR-012)
  meaningful. `DownloadService.signatureCheck` (`noSignatureCheck`) is honoured unchanged and surfaces as a
  persistent warning (edge case).
- **Alternatives considered**: adding the PEM to `update-center-rootCAs` — rejected: that directory is global, so the
  certificate would also validate the Jenkins project site's slot and every other site.

## R-04 Access-token handling (FR-016)

- **Decision**:
  - Stored as `hudson.util.Secret` (encrypted at rest with the controller's confidential key) in `sites.xml`.
  - Never sent to the browser: the form field is a write-only password field with a "token is set / replace /
    clear" control; no getter is `@Exported` or reachable from Stapler/Jelly (`@Restricted(NoExternalUse.class)`
    and not a bean property).
  - `PrivateUpdateSite.connect(URL)` and the metadata fetch append `<tokenParam>=<token>` **only** when the target
    URL's scheme, host (case-insensitive) and effective port equal those of the site's metadata URL. Redirects are
    followed by `URLConnection` without re-adding the token on a different origin.
  - A single `TokenRedactor` utility removes the parameter (any value) from URLs before they are stored on queue
    entries, exported in the API, written to audit or system logs, or rendered. Exception messages from downloads
    pass through the same redactor before being recorded as failure reasons.
- **Rationale**: Matches Artifactory/Nexus query-token conventions the PRD requires while preventing token leakage
  to third-party hosts and to Overall/Read users (spec decision "Access tokens are sent only to the site's own host
  and never shown"). SC-007 is verified by an automated search for the token value in all outputs (see quickstart).
- **Alternatives considered**: `Authorization` header — better hygiene but not what Artifactory "anonymous with
  token" URLs and Nexus expect in many deployments; can be added later as a token *mode* without changing data.

## R-05 Deterministic resolution and version index (FR-022, Story 3)

- **Decision**: New `CatalogResolver` computes, for one action, an immutable `ResolutionPlan`: the target artifact
  plus every required (non-optional) dependency that is missing or older than required, each with version, source
  site id, download URL (redacted form stored), SHA-256 and core requirement. Rules:
  1. The plugin itself is resolved only on the entry's bound site.
  2. Each dependency is resolved on the bound site if that site lists it, else on the Jenkins project site
     (`UpdateCenter.getById(UpdateCenter.ID_DEFAULT)`), never on any other site; otherwise resolution fails with
     "Dependency X is not available from site Y or the Jenkins project site".
  3. Dependency recursion uses the same rule (bound site → project site) transitively.
  4. Any artifact in the plan with an active security warning (R-08) or `requiredCore` newer than
     `Jenkins.getVersion()` fails the plan with a specific reason.
  The same resolver produces the reviewer preview (FR-021) and the window install (FR-030), so what reviewers saw
  equals what is installed, modulo metadata refresh (re-checked by R-07).
- **Version candidates**: The standard `update-center.json` lists only the newest version per plugin. *Latest patch*,
  rollback-to-listed-version and "request version 3.4" need older versions. The resolver therefore also loads the
  site's **version index** `plugin-versions.json` from the same directory as the metadata URL (the format
  published by the Jenkins update-center generator: `plugins.<id>.<version>` → `{url, sha256, requiredCore,
  dependencies, …}`). Trust rule: the index is used only if it carries a valid signature from the same validator
  as the site's metadata (pinned certificate for private sites, default validator for the project site). If the
  index is absent or unsigned, only the version in signed `update-center.json` is a candidate and the entry shows
  "Only the newest version is known for this site". This never weakens trust; it only reduces choice.
- **Rationale**: Reuses an existing, documented artifact; no new server-side format for teams to host (Artifactory/
  Nexus users publish generator output). Signature requirement keeps unsigned data from steering installs.
- **Alternatives considered**: trusting an unsigned version index over HTTPS — rejected (download URLs and hashes
  would be unauthenticated); requiring a new catalog-specific format — rejected (adoption cost).

## R-06 Version policy semantics

- **Decision**: `VersionPolicy` enum `PINNED`, `LATEST_PATCH`, `LATEST`. *Latest patch* "line" key = first two
  numeric components of `hudson.util.VersionNumber` digit sequence if the version has ≥2 leading numeric components
  (`5.7.0-nw3` → `5.7`), else the single leading number (`760.v1a2b3c` → `760`). Candidates = index versions with the
  same key, strictly newer than installed (`VersionNumber.compareTo`), not under hold, no active warning, core
  compatible; newest wins. If the newest has a warning it is recorded as *Skipped — security warning* and the next
  newest eligible one is chosen (Story 3 scenario 4). The entry page shows the computed line ("Latest patch = newest
  `760.*`").
- **Rationale**: Exactly the spec's Assumption; reuses core's version comparison used by the Plugin Manager.
- **Alternatives considered**: semver library — rejected, Jenkins plugin versions are not semver.

## R-07 Approval binding and artifact pinning (FR-023, FR-024, Story 5 sc. 6)

- **Decision**: Each `PluginRequest` has a monotonically increasing `contentRevision` and a `contentFingerprint` =
  SHA-256 over the canonical tuple (plugin id, site id or source URL, requested version, pin flag, resolved artifact
  SHA-256). Every approval records the revision it was given against. Valid approvals = approvals with
  `revision == contentRevision`. Any substantive edit, or a refresh that changes the resolved artifact SHA-256,
  increments the revision and writes a `APPROVALS_WITHDRAWN` history event listing withdrawn approvers. On approval,
  the queue action records the approved SHA-256; the installation job uses it as the expected checksum
  (`UpdateSite.Entry.getSha256()`), so a changed artifact fails with *Artifact changed since approval* through
  core's existing `postValidate` checksum verification.
- **Two-person rule**: eligibility (`Plugins/Install` or `Overall/Administer`, not the requester, distinct users by
  `User.getId()` under the configured `IdStrategy`) is checked at approval time inside a request-level lock;
  approval is idempotent per user per revision. Status flips to *Approved* atomically when the second valid approval
  lands, then FR-005/FR-027 effects run in the same critical section.
- **Confirmed spec refinements**: All "Decisions that refine the PRD (security)" in the spec are adopted as-is for the
  plan (no PRD owner was reachable; each closes a single-person code-injection or disclosure path and none removes a
  PRD goal). They are tracked in plan.md → Constitution Check → Security gate.

## R-08 Security-warning gate (FR-031, SC-004)

- **Decision**: `WarningGate` evaluates, per artifact, all `UpdateSite.Warning` objects of type plugin for that id from
  the Jenkins project site's data **and** the artifact's own site's data, using `Warning.isRelevantToVersion(...)`.
  Administrator dismissals in `UpdateSiteWarningsConfiguration` are deliberately **not** honoured for catalog paths
  (they suppress a UI monitor, not an install decision). The gate runs at preview, at approval, and again
  immediately before each install in the window after metadata refresh.
- **Rationale**: "Zero plugin versions with an active security warning are installed through the catalog".
- **Alternatives considered**: honouring dismissals — rejected; an administrator who wants such a version can still
  install it through Manage Jenkins → Plugins.

## R-09 Source-URL fetching / SSRF protection (FR-020, Story 5)

- **Decision**: New `SourceUrlFetcher` built on `ProxyConfiguration.newHttpClientBuilder()` with
  `followRedirects(NEVER)` and a manual redirect loop (max 5). For the initial URL and every redirect target:
  scheme ∈ {http, https}; host resolved with `InetAddress.getAllByName`; **all** returned addresses must be public —
  reject loopback, any-local (`0.0.0.0`, `::`), link-local (incl. `169.254.169.254`), site-local/RFC 1918,
  unique-local `fc00::/7`, CGNAT `100.64.0.0/10`, multicast, broadcast, documentation/benchmark ranges,
  IPv4-mapped/compatible IPv6 forms of those, and NAT64 `64:ff9b::/96` of those — unless the host (exact,
  case-insensitive) is on the administrator allow-list. The request then proceeds immediately (JVM DNS cache makes
  the client reuse the validated answer); this residual DNS-rebinding window is documented and covered by a test
  with a resolver stub. Overall timeout 20 s (`HttpRequest.timeout` + wall-clock deadline across redirects); preview
  body read capped at 5 MB; direct plugin files streamed through a `DigestInputStream` to a temp file up to 200 MB to
  compute SHA-256 and read `META-INF/MANIFEST.MF` (`Short-Name`, `Long-Name`, `Plugin-Version`, `Jenkins-Version`,
  `Plugin-Dependencies`), then deleted. Fetches run on a bounded executor (`Computer.threadPoolForRemoting` is not
  used; a dedicated small pool with `ImpersonatingExecutorService`) so one slow URL does not block other users; the
  request page polls for the preview.
- **Non-plugin responses**: preview stores status, content type and first 2 KB decoded as UTF-8 with replacement;
  rendered only via Jelly escaping inside `<pre>` (never `j:out` raw).
- **Update-site source URLs**: metadata (plain JSON or `updateCenter.post(...)` JSONP wrapper) must verify against
  the default validator **or** any *Active* private site's pinned certificate (Story 5 sc. 7); unsigned → preview
  marked "unsigned, cannot be approved".
- **Rationale**: Prevents Overall/Read users from using the controller as an SSRF/read oracle while still giving
  requesters enough diagnostics to fix links (SC-008, SC-009).
- **Alternatives considered**: custom `SocketFactory` pinning the validated IP — stronger against rebinding but
  incompatible with `HttpClient` + proxy settings; can be revisited.

## R-10 Maintenance window scheduling and single-run guarantee (FR-029, FR-033)

- **Decision**: `MaintenanceWindowScheduler extends hudson.model.PeriodicWork` with a 1-minute period (like
  `hudson.triggers.Trigger.Cron`) that evaluates `CronTabList.create(schedule).check(Calendar)` (supports `TZ=`
  first line, so time zones come for free, matching the spec Assumption). Schedule validated on save with
  `CronTabList.create` and `doCheckWindowSchedule` (`FormValidation`). `WindowRunner` holds a `ReentrantLock`;
  `tryLock()` failing records a `WINDOW_SKIPPED` audit event. Scheduled runs execute as `ACL.SYSTEM2` (audited as
  `SYSTEM`); **Apply now** runs asynchronously as the clicking administrator (audited with their id).
- **Rationale**: Reuses the exact cron dialect Jenkins administrators know; no new scheduler.

## R-11 Executing installs, restarts and rollback (FR-030, FR-032, FR-034–036)

- **Decision**:
  - For each action, `WindowRunner` builds the `ResolutionPlan` and submits one `UpdateCenter.InstallationJob` per
    artifact via `site.createInstallationJob(plugin, uc, /*dynamicLoad*/ false)` and `uc.addJob(...)`, waiting on the
    returned futures. Core already downloads to `<dst>.tmp`, verifies SHA-256/SHA-512 from metadata
    (`postValidate`), then moves into place — so no partially downloaded plugin is ever installed (FR-032).
    Dependencies are installed before dependents; if any dependency fails, the dependent is not submitted and the
    action fails with the dependency's reason.
  - Source-URL actions use a synthetic `UpdateSite.Plugin` carrying the approved URL and SHA-256 on a transient
    `SourceUrlSite` (an `UpdateSite` subclass whose `connect` uses the SSRF-guarded fetch rules).
  - Rollback to the kept backup uses `UpdateCenter.PluginDowngradeJob` (`PluginWrapper.isDowngradable()`); rollback to
    a listed older version uses an `InstallationJob` on the bound site with the chosen index entry.
  - After all actions: if any job reported `SuccessButRequiresRestart`, call `Jenkins.get().safeRestart(reason)`
    (waits for running builds, as the existing *Restart when no jobs are running*). **Roll back now** does the same
    immediately for a single action.
  - Restart-interrupted runs: an `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` marks queue entries still
    *Running* as *Interrupted* and enqueues a fresh *Queued* copy (edge case).
- **Rationale**: Reuses the Plugin Manager's install path verbatim ("the way the Plugin Manager installs plugins today").

## R-12 Persistence layout

- **Decision**: Everything under `$JENKINS_HOME/plugin-catalog/`, XStream via `XmlFile` with `Jenkins.XSTREAM2`
  aliases, atomic writes (`AtomicFileWriter`, which `XmlFile.write` uses):
  - `jenkins.plugins.catalog.PluginCatalogConfiguration.xml` (root of `$JENKINS_HOME`, standard `GlobalConfiguration`
    location): enabled, window schedule, allow-listed hosts, `initialImportDone`.
  - `plugin-catalog/entries.xml` (all entries; hundreds at most).
  - `plugin-catalog/sites.xml` (private site records incl. `Secret` tokens, order).
  - `plugin-catalog/requests/<id>.xml` (one file per request; `nextRequestId` in `requests/_next.txt`).
  - `plugin-catalog/queue/<id>.xml` (one file per queue entry; cleaned after 400 days by an `AsyncPeriodicWork` running
    daily — FR-038).
  - Private-site metadata cache: `updates/<siteId>.json` via the existing `UpdateSite.getDataFile()` (site ids are
    prefixed `catalog-` so they can't collide with `UpdateCenter` ids).
- **Rationale**: One file per request/queue entry keeps writes small and history append-only; XStream/XmlFile is the
  repository's standard persistence; `GlobalConfiguration` makes the admin settings Configuration-as-Code friendly
  (spec Assumption) with no extra work.
- **Alternatives considered**: single `catalog.xml` for all — rejected (400 days × 40 actions/window would rewrite
  a multi-MB file on every status change).

## R-13 Audit log (FR-039, FR-040)

- **Decision**: `CatalogAudit` writes one JSON object per line (`type`, `user`, `timestamp` ISO-8601 UTC, `details`)
  to `java.util.logging.Logger("jenkins.plugins.catalog.audit")` at `INFO` and to a dedicated `FileHandler` at
  `$JENKINS_HOME/logs/plugin-catalog/audit.log` (size-rotated, 10 × 10 MB). All string details are passed through
  `TokenRedactor`; `Secret` values are never passed in. Downloads are logged on the regular class logger at `INFO`
  as `Downloading <id> <version> from <redacted-url>` (FR-040). The audit log is viewable read-only in the catalog UI
  for Overall/SystemRead.
- **Rationale**: Jenkins core has no audit subsystem; JUL + file handler matches how `logs/` and the system log work and
  lets the Audit Trail plugin or log shippers consume it.

## R-14 Permissions model wiring (FR-006, FR-007, FR-010)

- **Decision**: In `PluginCatalog`:
  `PERMISSIONS = new PermissionGroup("Plugins", PluginCatalog.class, Messages._PluginCatalog_PermissionGroup())`;
  `INSTALL = new Permission(PERMISSIONS, "Install", Messages._PluginCatalog_InstallPermission_Description(), Jenkins.ADMINISTER, PermissionScope.JENKINS)`.
  Implied only by `ADMINISTER` (not `MANAGE`). The description string carries the "allows running new code on the
  controller within the catalog and approval rules" warning (FR-010). Every `do*` method is annotated
  `@RequirePOST` (CSRF crumb + POST, FR-009) and starts with an explicit `checkPermission`/ownership check; Jelly
  views only hide controls. `PluginCatalogAction` (a `RootAction`, URL `/plugin-catalog`) is visible to users with
  Overall/Read when enabled and returns 404 when disabled; filing requests additionally requires a non-anonymous
  authentication (spec Assumption).
- **Rationale**: Mirrors `Jenkins.MANAGE`/`SYSTEM_READ` definitions; group gives the "Plugins/Install" label in
  matrix-auth.

## R-15 UI technology

- **Decision**: Server-rendered Jelly pages using the existing design library (`l:layout`, `l:app-bar`, `f:` form
  tags, `jenkins-table`, `l:tabBar`), no inline JavaScript (CSP-compatible); one small ES module bundle
  `pages/plugin-catalog` (registered in `webpack.config.js`) for client-side catalog search/filter, preview polling
  and confirmation dialogs (`dialog.confirm` from `src/main/js/components/dialogs`). Strings in `.properties`
  resource bundles (English base). Accessibility (SC-012): semantic tables with headers, labelled form controls,
  status conveyed by text not color only.
- **Rationale**: Matches how Manage Jenkins pages are built in this repository; vitest covers JS.

## R-16 Testing strategy

- **Decision**:
  - Unit tests (JUnit 5, `core/src/test/java/jenkins/plugins/catalog/`): `VersionPolicy` lines, `TokenRedactor`,
    `AddressPolicy` (all forbidden ranges, mapped forms), `ApprovalRules`, CSV escaping, version-index parsing.
  - Integration tests (`test/src/test/java/jenkins/plugins/catalog/`, `@WithJenkins` + `JenkinsRule`,
    `MockAuthorizationStrategy`): local Jetty servers (pattern from `UpdateSiteTest`) serving signed
    `update-center.json`/`plugin-versions.json` and `.hpi` files from `test/src/test/resources/plugins`; test-only
    signing keys/certs generated with Bouncy Castle (`bouncycastle-api` is already a test dependency of the `test`
    module). Cover every acceptance scenario, permission table row (UI and direct POST), token non-disclosure (search
    every HTTP response, API output, export, `JenkinsRule` log recorder and audit file for the token), SSRF matrix,
    window concurrency, restart interruption (`JenkinsSessionExtension`/`RealJenkinsExtension` where a restart is
    needed).
  - JS tests (vitest, `src/test/js/plugin-catalog-*.test.js`).
- **Rationale**: Repository standard tooling; the security boundaries get explicit negative tests.

## R-17 Performance and scale

- **Decision**: Window processes actions sequentially per dependency order but downloads through the update
  center's existing single install executor; 40 actions × typical 1–5 MB plugins fits SC-010 (≤15 min) on normal
  links. Catalog page renders server-side up to ~1000 rows with client-side filtering; queue page is paginated
  (50 per page) and API supports `?tree=` and `start/limit` parameters.
- **Rationale**: Measured targets in spec are modest; no new infrastructure required.

## R-18 Items intentionally deferred

- Notifications, batch requests (spec Assumptions), per-folder plugins, Steward uninstall, installation without
  restart: out of scope.
- Configuration-as-Code: `PluginCatalogConfiguration` is a `GlobalConfiguration` with `@DataBoundSetter`s, so the
  CasC plugin can bind it; entries and sites are exposed by CasC in that plugin's release (spec dependency).
