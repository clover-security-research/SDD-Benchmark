# Research: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's Technical Context. Nobody was
available to answer questions, so each decision below was made from the spec, the spec's
Assumptions section and the existing Jenkins core code (`core/src/main/java`), and is recorded here.

---

## R1. Where the feature lives and how it is packaged

- **Decision**: Implement in **Jenkins core** (`core` module), Java package `jenkins.share`, with
  Jelly views under `core/src/main/resources/jenkins/share/`, front-end code under
  `src/main/js/pages/share/` and `src/main/scss/pages/_share.scss`, and integration tests in
  `test/src/test/java/jenkins/share/`.
- **Rationale**: The spec adds a core permission (Run/Share), a controller-wide Manage Jenkins page,
  a core CLI command, a core cause and a `jenkins.share` logger, and fixes the `/share/<id>/`
  root address. Recent comparable features (`jenkins.security.ResourceDomainRootAction`,
  `jenkins.run.*Tab`, `jenkins.model.details.*`) live in core with the same layout. The package name
  matches the logger category required by FR-050.
- **Alternatives considered**: A separate plugin. Rejected: the spec requires core permission,
  core defaults by install version and LTS inclusion. It would also have to patch
  `ResourceDomainFilter`, which is `@Restricted(NoExternalUse.class)`.

## R2. Serving holder pages without an identity (FR-012, FR-019, SC-003)

- **Decision**: A new `@Extension` `jenkins.share.ShareRootAction implements UnprotectedRootAction`
  with URL name `share`. `getDynamic(id)` looks the link up and returns a **holder view model**
  (`SharedBuildPage`) that exposes only explicitly whitelisted Stapler routes (`index`, `console`,
  `consoleText`, `logText/progressiveHtml`, `tests/…`, `artifacts/…`, `related/…`, `rerun`,
  `api/json`). The holder view model never returns a Jenkins model object (`Run`, `Job`,
  `TestObject`, `VirtualFile`) to Stapler, so Stapler cannot traverse past it.
  - Model access that needs privileges (resolving the job and run, reading test results and the
    artifact tree) runs in short `try (ACLContext c = ACL.as2(ACL.SYSTEM2))` blocks inside
    `jenkins.share` Java code. Those blocks return immutable DTOs (`BuildSummary`, `TestSummaryView`,
    `ArtifactEntry`, `RelatedBuildEntry`).
  - Jelly rendering runs as the **anonymous** identity, so any core tag or nested view that performs
    a permission check fails closed.
- **Rationale**: `ResourceDomainRootAction` already shows the pattern of an `UnprotectedRootAction`
  that decodes a token and then serves content. Returning DTOs instead of model objects closes the
  main risk of an identity-less endpoint: Stapler dispatching into `Run`/`Job` getters (for example
  `getParent()`, `getDynamic`, `api`). That gives FR-019 and SC-003 structurally instead of by
  auditing every getter.
- **Alternatives considered**:
  1. Impersonating the sharer (as `ResourceDomainRootAction.InternalResourceRequest` does). Rejected:
     it breaks G4 (the link must survive the sharer leaving), and every core page reachable from a
     `Run` would become reachable.
  2. Rendering the whole page under `ACL.SYSTEM2`. Rejected: any nested view or tag would run with
     full rights.

## R3. Resource root URL (FR-008) and isolation from session cookies

- **Decision**: Build link addresses as `ResourceDomainConfiguration.get().getUrl()` + `share/<id>/`
  when a resource root URL is configured, and otherwise `Jenkins.get().getRootUrl()` + `share/<id>/`.
  - Extend `jenkins.security.ResourceDomainFilter` so the resource domain also accepts
    `/share/…` and the static resource prefix (`Functions.getResourcePath()` + `/jsbundles/`,
    `/css/`, `/images/`, `/scripts/`, adjuncts) that holder pages need for the Jenkins look. These are
    static, non-user files.
  - When a resource root URL is configured, a request for `/share/<id>/…` on the main domain gets a
    `302` to the same path on the resource domain. Holder content is then never served on the origin
    that carries the session cookie.
- **Rationale**: FR-008 fixes this. The resource domain exists to serve untrusted, user-controlled
  content away from the session origin. Holder pages contain user-controlled content (console,
  description, labels).
- **Alternatives considered**: Serving only on the main domain. Rejected: it ignores FR-008 and gives
  up the isolation.

## R4. Link id, reference and storage at rest (FR-009, FR-046, FR-050)

- **Decision**:
  - **id**: 32 bytes from `java.security.SecureRandom`, base64url without padding (43 chars),
    giving 256 bits (FR-009).
  - **Lookup key**: `SHA-256(id)` (hex). The in-memory index is keyed by that hash, and lookups
    compare hashes, so request handling never compares raw secrets.
  - **At rest**: the id is stored as `hudson.util.Secret` (encrypted with the controller's
    `ConfidentialStore`) so the **sharer** can copy it again later (FR-046). Only the hash is used
    for lookup.
  - **Reference** (`ref`): a separate random 10-character base32 value, unique per link. It is used
    in logs, audit events, telemetry exclusion, job-owner and admin lists, and admin REST calls.
    It carries no information about the id.
- **Rationale**: This keeps the bearer secret out of logs and lists by construction, and a stolen
  `$JENKINS_HOME` config file alone does not reveal live ids.
- **Alternatives considered**: Storing only the hash. Rejected: the sharer could not copy their link
  again from the build page. Deriving `ref` from the id. Rejected: it couples the secret to a public
  value for no benefit.

## R5. Persistence model (FR-048, FR-049)

- **Decision**: One central store, `jenkins.share.SharedLinkStore`, persisted with
  `hudson.XmlFile` (XStream2) at `$JENKINS_HOME/jenkins.share.SharedLinkStore.xml`, and saved through
  `AtomicFileWriter` (the `XmlFile.write` default) under the store's lock.
  - In-memory indexes: `byIdHash`, `byRef`, `byJobFullName` → list of links.
  - The store also holds the per-item "don't allow sharing" set (item full names), download records,
    re-run state and delivery state, so that all link state changes under one lock.
  - Lifecycle listeners:
    - `RunListener.onDeleted` deletes the build's links.
    - `ItemListener.onDeleted` deletes links for the item and everything under it (by full-name
      prefix).
    - `ItemListener.onLocationChanged` rewrites the job full name (and sharing-disabled entries) for
      renames and moves.
    - Links point at `(jobFullName, buildNumber)`. A new job created later with the same name cannot
      inherit links, because the job's links were deleted with the old job.
  - `jenkins.share.SharedLinkCleanup extends AsyncPeriodicWork` (hourly) removes records that were
    expired or revoked more than 30 days ago (FR-049), prunes download windows older than 24 hours and
    purges stale throttle entries.
  - Saves are coalesced. View counters are flushed at most every 30 s through
    `jenkins.util.Timer`. Security-relevant changes (create, revoke, extend, download reservation,
    re-run reservation, sharing-off flag) are saved synchronously before the response is sent.
- **Rationale**:
  - Lookup by id must be O(1) across all jobs, and the admin page needs all links. Per-build files
    would force loading every build (`RunMap` is lazy) at startup.
  - A single lock makes the download-limit and re-run-limit reservations atomic (FR-027, FR-035).
  - Expected volume (thousands of links, not millions) fits easily in memory.
- **Alternatives considered**:
  1. A `RunAction2` stored in each `build.xml`. Rejected: no global index, it rewrites `build.xml`
     on every counter change, and it races with other build saves.
  2. A database. Rejected: core has none.

## R6. Run/Share permission and its implication (FR-002, FR-003)

- **Decision**: Add `public static final Permission SHARE` to `hudson.model.Run` in `Run.PERMISSIONS`,
  scope `PermissionScope.RUN`, `impliedBy = null`. Grant it effectively through
  `jenkins.share.SharePermissions.canShare(Run)`:
  `run.hasPermission(Run.SHARE) || (config.isShareImpliedByRead() && run.hasPermission(Item.READ))`.
  - `shareImpliedByRead` (default `true`) is a checkbox in **Configure Global Security**. It is
    contributed by `SharedBuildLinksSecurityConfiguration`, a `GlobalConfiguration` in
    `GlobalConfigurationCategory.Security`.
  - Section gating (FR-003):
    - Artifacts requires `Run.ARTIFACTS` when `Run.ARTIFACTS.getEnabled()`, and otherwise `Item.READ`.
    - Re-run requires `Item.BUILD`.
    - Related builds checks `Item.READ` per related job, evaluated as the sharer (R9).
- **Rationale**: Core's `Permission.impliedBy` is fixed at class-load time and cannot be removed
  from the UI. A runtime-evaluated implication plus an explicit permission gives "implied by default,
  removable by administrators" with any authorization strategy (matrix and role-based ones show
  Run/Share as a grantable column).
- **Alternatives considered**: `impliedBy = Item.READ`. Rejected: administrators could not remove
  the implication (FR-002). `impliedBy = Run.UPDATE`. Rejected: wrong semantics.

## R7. Controller-wide settings and default on/off by install (FR-001, FR-005)

- **Decision**: `jenkins.share.SharedBuildLinksConfiguration extends GlobalConfiguration`
  (`@Symbol("sharedBuildLinks")`, so it works with Configuration as Code). Fields:
  - `enabled` (`Boolean`, `null` means not yet decided)
  - `maxLifetimeDays` (1–180, default 30)
  - `disabledSections` (`EnumSet<ShareSection>`)
  - `webhookHostAllowlist` (list of host names)
  - `shareImpliedByRead` lives in the security configuration (R6)

  It is edited on the **Manage Jenkins → Shared Build Links** page (`SharedLinksManagementLink`,
  `ManagementLink.Category.SECURITY`, requires `Jenkins.ADMINISTER`). Default resolution:
  - On first load with `enabled == null`:
    - If `Jenkins.get().getInstallState()` shows a **new install** (setup wizard / `InstallState.NEW`
      path, or no `jenkins.install.InstallUtil.lastExecVersion` file existed), set
      `enabled = true`.
    - Otherwise (upgrade), set `enabled = false`.

    The result is persisted.
  - System property `jenkins.share.SharedBuildLinks.enabled` (via `SystemProperties`), when set,
    overrides the stored value. This is the "behind a system property" rollout switch.
- **Rationale**: The spec names weekly 2.545 / LTS 2.552, but this checkout is already at `2.591`. The
  intent ("upgraded controllers start off, new installs start on") is implemented by install state,
  not by comparing to a hard-coded version, so it works on whichever release ships it. The release
  numbers in the spec are rollout history, not a code constraint.
- **Alternatives considered**: Comparing `InstallUtil.getLastExecVersion()` with `2.545`. Rejected
  for the reason above.

## R8. Per-job and per-folder "don't allow sharing" (FR-004, US7-6)

- **Decision**: Store the flag in `SharedLinkStore.sharingDisabledItems` (a set of item full names),
  not as a `JobProperty` or a folder property.
  - `SharePolicy.isSharingAllowed(Item)` walks `item` → `getParent()` up to `Jenkins` and returns false
    if any ancestor's full name is in the set.
  - Toggled from the **Shared links** action that `jenkins.share.ItemSharedLinksActionFactory`
    (`TransientActionFactory<AbstractItem>`) adds to every `Job` and to every `ItemGroup` item
    (folders), with permission `Item.CONFIGURE` on that item.
  - Renames and moves are handled in `ItemListener.onLocationChanged` (R5).
- **Rationale**: Folders come from the `cloudbees-folder` plugin, so core cannot add a folder
  property type. A full-name set keyed in core works for any `ItemGroup` (folders, organization
  folders, multibranch projects) and is checked in one place on every request (FR-004, FR-014).
- **Alternatives considered**: A `JobProperty` for jobs and a plugin-supplied folder property.
  Rejected: two mechanisms, and no folder support without a cross-repo change.

## R9. Related builds (FR-020 – FR-025)

- **Decision**: `jenkins.share.RelatedBuildsResolver`, run as SYSTEM, then filtered.
  - **Upstream chain**: follow `Cause.UpstreamCause` (including nested `getUpstreamCauses()`)
    recursively, with a **depth bound of 10** and a visited set of `(jobFullName, number)`. It
    reports `truncated = true` when the bound is hit.
  - **Downstream builds**: direct builds whose `UpstreamCause` names this build. Discovery:
    1. `jenkins.share.DownstreamRecorder extends RunListener<Run>`. `onStarted` checks every
       `UpstreamCause`. If the upstream build is the target of a live link with Related on, or is in
       a live link's recorded related set, it appends `(jobFullName, number)` to that link's
       `observedDownstream` (persisted, capped). This covers builds started after the link was
       created (US4-1).
    2. At link creation (and on startup for links with Related on), a one-time bounded backfill:
       - For `AbstractBuild`, use `getDownstreamBuilds()` (dependency graph).
       - For other job types, scan builds of all `Job`s (via `Jenkins.allItems(Job.class)`) whose
         start time is ≥ the shared build's start time, with at most 50 builds per job and 5,000
         builds in total.
    3. The **downstream list cap is 50** per build. The list reports `truncated` beyond that.
  - **Reachable related set**: the closure of upstream and downstream from the shared build, with
    a total depth of 10 and at most 200 builds. Only builds in this set resolve under
    `/share/<id>/related/<job full name>/<number>/` (FR-022).
  - **Filters**, applied on every request:
    - The related build's job (and ancestors) has sharing allowed (FR-023).
    - Related is not disabled controller-wide.
    - The **sharer** currently has `Item.READ` on the related job (FR-025). This is evaluated with
      `User.getById(sharerId, false)` → `impersonate2()` → `job.getACL().hasPermission2(auth, Item.READ)`.
      If the user cannot be resolved (`UsernameNotFoundException`, missing user), related builds in
      **other** jobs are hidden. Builds of the shared build's own job stay listed, because they are
      covered by the link itself.
  - The related set for a finished shared build is cached for 60 s per link (R12).
- **Rationale**: Core has no global downstream index for non-`AbstractProject` jobs (Pipeline). A
  recorder keyed on links is cheap and covers the "deploy hours later" scenario. The backfill covers
  builds that already existed. Bounds keep the work predictable (FR-024).
- **Alternatives considered**: A controller-wide upstream→downstream index for every build.
  Rejected: unbounded memory and disk for a feature most builds never use. Scanning all builds on
  every page view. Rejected: cost (SC-006).

## R10. Artifact downloads, Range support and the download limit (FR-026 – FR-030, SC-005)

- **Decision**:
  - Listing and serving go through `run.getArtifactManager().root()` (`jenkins.util.VirtualFile`),
    read as SYSTEM, and only for paths that `VirtualFile.child()` resolves under the artifact root
    (reject `..`, absolute paths and symlinks outside the root, using the same checks as
    `DirectoryBrowserSupport` with `VirtualFile.supportIsDescendant`).
  - **Range support**: a small `jenkins.share.ByteRangeResponder` that implements RFC 9110
    single-range `Range: bytes=a-b` / `a-` / `-n`, `If-Range` (strong ETag from size + lastModified),
    `206` + `Content-Range`, `416` for unsatisfiable ranges, and `Accept-Ranges: bytes`.
    - Multi-range requests are answered with the full `200` body.
    - It writes `Content-Disposition: attachment; filename*=UTF-8''<encoded original name>`,
      `X-Content-Type-Options: nosniff`, and `Content-Type: application/octet-stream`, so no
      artifact is rendered inline.
    - Stapler's `StaplerResponse2.serveFile` is not used because it does not implement partial
      content in a way that lets the share code see the requested range before bytes are committed.
  - **Limit**: `SharedLinkStore.reserveDownload(link, path, now)`, under the store lock:
    - If a `DownloadRecord(path)` exists with `startedAt + 24h > now`, return `RESUME` (free).
    - Else if `downloadsUsed < downloadLimit`, increment, add a record, **save synchronously** and
      return `NEW`.
    - Else return `EXHAUSTED`.

    Any request for any byte of a file (with or without `Range`) goes through this call before the
    first byte is written (FR-027, FR-028). Two concurrent first requests serialize on the lock
    (US3-3).
  - Every request (including resumes) first re-checks link validity: not revoked, not expired,
    sharing allowed, Artifacts not disabled controller-wide. A resume after revocation therefore
    gets `410` (FR-030).
  - Exhausted: the section shows the fixed message, and artifact URLs return `403` with the same
    message page (FR-029).
- **Rationale**: Reserving at the start is the only scheme that is both atomic and range-proof, as
  the spec's Assumptions require. A 24-hour window per file keeps resumes free.
- **Alternatives considered**: Counting on the last byte (PRD §7.5). Rejected by the spec.
  Delegating to `DirectoryBrowserSupport`. Rejected: it is a model object that exposes `*zip*`,
  directory listings and `*view*`, and it is not range-aware.

## R11. Console, tests and the JSON form (FR-015 – FR-017)

- **Decision**:
  - **Console**:
    - Use `run.getLogText()` (`AnnotatedLargeText`). `writeHtmlTo` gives the same annotations as the
      build page, and `ConsoleNote` plus `TaskListener` masking means secrets are already masked in
      the stored log.
    - Truncation reuses the build page's "show last N KB / full log" behaviour (`Run.getLogText`
      with offset, as `console.jelly` does).
    - Plain text download is at `consoleText`.
    - For running builds, `logText/progressiveHtml` is exposed through a thin wrapper that forwards
      only to the run's `AnnotatedLargeText.doProgressiveHtml`. The page polls every **5 s** using the
      existing `progressiveText` JS with a custom interval, and stops when `X-More-Data` is false.
  - **Tests**: use only core's abstract test API (`run.getAction(AbstractTestResultAction.class)`,
    `getResult()`, `hudson.tasks.test.TestResult` and `TabulatedResult.getChildren()`), copied into
    DTOs. Per-case pages are addressed by a stable index path
    (`tests/<suite-index>/<case-index>/`), not by the plugin's own URL space. The plugin's Jelly views
    are never delegated to, because they link outside the link. Error messages and stack traces are
    escaped.
  - **JSON**: `api/json` is a custom `doApi`-style method that writes a `net.sf.json.JSONObject`
    built only from the same DTOs as the page (Summary plus enabled sections). It is not the generic
    `hudson.model.Api` (no `tree`, `depth`, `xpath` or `jsonp`). The shape is fixed in
    [contracts/holder-http.md](./contracts/holder-http.md).
  - **Description**: `Jenkins.get().getMarkupFormatter().translate(description)`, as on the build
    page.
- **Rationale**: This reuses core rendering paths so annotations, masking and truncation match the
  build page, while keeping a whitelist boundary.
- **Alternatives considered**: Re-exporting `Run` with `@Exported` filtering. Rejected: hard to
  prove that no other field leaks (SC-003).

## R12. Caching and load (SC-002, SC-006, "Shared with many holders")

- **Decision**:
  - DTO cache `jenkins.share.ShareViewCache`, a bounded `com.google.common.cache.Cache` (Guava is
    already a core dependency), weighted by approximate DTO size, with a **48 MB** maximum weight and
    10-minute access expiry.
    - Key: `(jobFullName, buildNumber, effectiveSectionSet, relatedTarget|null, locale)`, so two links
      with different sections never share an entry (spec Assumption "Cache keying").
    - **Only finished builds** are cached.
    - Per-link state (downloads used, re-run status, expiry banner) is never cached and is merged
      into the response on each request.
  - HTTP:
    - Holder HTML and JSON send `Cache-Control: private, no-cache` plus an `ETag` built from the
      link's state version, the build's completion time and the effective sections. Pollers then get
      `304` cheaply.
    - Console polling of a running build uses the existing progressive offset protocol.
    - Gone and not-found responses send `Cache-Control: no-store`, so revocation is never masked by a
      cache (SC-004).
- **Rationale**: 40 links × poll every 30 s is about 1.3 req/s. With the DTO cache and `304`s this
  is negligible. The 48 MB cap leaves headroom under the 64 MB budget.
- **Alternatives considered**: Caching rendered HTML by build plus path (PRD). Rejected by the spec.

## R13. Response hardening (FR-018, edge cases)

- **Decision**:
  - Every response under `/share/` sets:
    - `Referrer-Policy: no-referrer`
    - `X-Robots-Tag: noindex, nofollow`
    - `X-Frame-Options: DENY`
    - `X-Content-Type-Options: nosniff`
    - CSP `frame-ancestors 'none'`, through the existing `jenkins.security.csp` contributor mechanism
  - Pages also include `<meta name="robots" content="noindex,nofollow">` and
    `<meta name="referrer" content="no-referrer">`.
  - All user text (labels, descriptions, parameter values, test messages) is escaped in Jelly with
    `escape-by-default='true'` and in chat and email payloads with JSON encoding and HTML escaping.
- **Rationale**: This is required by FR-018 and the "Link leakage" and "user text" edge cases.

## R14. Failed-lookup throttling (edge case "Link id guessing", FR-014)

- **Decision**: `jenkins.share.LookupThrottle` keeps an in-memory token bucket per client address
  (`req.getRemoteAddr()`, the address Jenkins already uses behind its configured reverse proxy).
  After **20 unknown-id lookups per minute** it answers `429 Too Many Requests` with `Retry-After`.
  - Entries are capped at 10,000 addresses (LRU) and purged by the cleanup task.
  - The unknown-id response is the same `404` page and timing path (hash, map lookup) for every
    unknown id.
- **Rationale**: 256-bit ids already make guessing infeasible. Throttling limits noise and
  enumeration attempts at little cost.

## R15. Run again (FR-031 – FR-037)

- **Decision**:
  - The holder page renders a form that POSTs to `/share/<id>/rerun`, with hidden field `shareToken`.
  - The token is
    `HMACConfidentialKey(SharedLinkRerunToken.class, "key").mac(idHash + ":" + issuedAtMinute)`.
    It is valid for 60 minutes and tied to the link (FR-036).
  - `GET /share/<id>/rerun` returns `405`. Because holders have no session,
    `jenkins.share.ShareCrumbExclusion extends CrumbExclusion` exempts only `POST /share/*/rerun`
    from the session crumb. The link token replaces it.
  - Checks at request time (FR-034):
    - Feature enabled, and Re-run allowed controller-wide.
    - Link live and includes Re-run.
    - Job is a `ParameterizedJobMixIn.ParameterizedJob` and `isBuildable()`.
    - Sharing allowed for the job.
    - The sharer resolves and has `Item.BUILD` (impersonated, as in R9).
    - Rate limits (FR-035): `activeRerun` (queue item id or run number) is not still queued or
      running, and `rerunsToday < 10`. The rerun is reserved under the store lock.
  - Parameters (FR-032):
    - Start from the shared build's `ParametersAction` values. For each submitted name:
      - It must exist in the original action.
      - If the job's current definition is a `ChoiceParameterDefinition`, the value must be in
        `getChoices()`, else `400`.
      - If it is a `StringParameterDefinition` and the name is in `link.editableStringParams`, use the
        value.
      - Otherwise ignore the submitted value and keep the original.
    - Unknown names are ignored.
  - Queue via `ParameterizedJobMixIn.scheduleBuild2(job, -1, new CauseAction(new ShareLinkCause(...)),
    new ParametersAction(values))`. This runs as SYSTEM, because the authorization was checked
    explicitly above. The build's own authorization (`QueueItemAuthenticator`) is unaffected.
  - `jenkins.share.ShareLinkCause extends Cause` shows
    "Started through shared link '<label>' (created by <sharer display name>)" (FR-033). It stores
    the label, sharer id and link `ref`, never the id.
  - Progress (FR-037): the holder page shows the queued or started build's number and result
    (Summary-only DTO) from `link.rerunHistory`. Nothing else of the new build is reachable.
- **Rationale**: This is the safest arrangement consistent with the spec's Assumptions on parameters
  and CSRF.

## R16. Delivery: chat webhooks and email (FR-038 – FR-042)

- **Decision**:
  - **Destination policy** (`jenkins.share.delivery.WebhookDestinationPolicy`):
    - The scheme must be `https`.
    - The host (IDN normalized to ASCII, lowercase, no user-info) must match either a built-in list
      or the admin allowlist.
      - Built-in list:
        - Slack: `hooks.slack.com`
        - Microsoft Teams: `*.webhook.office.com` and Power Automate workflow hosts
          `*.logic.azure.com` / `*.environment.api.powerplatform.com`
        - Google Chat: `chat.googleapis.com`
      - Admin allowlist: exact hosts, or `*.domain` suffixes (Mattermost self-hosted).
    - Port must be 443 or explicitly listed with the host.
    - The check runs **before** any network request (US6-2).
  - **HTTP**: `ProxyConfiguration.newHttpClientBuilder().followRedirects(HttpClient.Redirect.NEVER)
    .connectTimeout(30 s)`, request timeout 30 s.
    - Redirects (`301/302/303/307/308`) are followed manually, at most 3 hops, each re-validated
      against the policy (US6-3).
    - The response body is read up to 2 KB, decoded as UTF-8 with replacement, and returned escaped
      (FR-040).
  - **Payload formatters**, one per service (`SlackPayload`, `TeamsPayload` as an Adaptive Card,
    `MattermostPayload` in Slack-compatible format, `GoogleChatPayload` as cardsV2). The service is
    chosen from the host, or explicitly for allowlisted hosts.
  - **Email**: a new extension point `jenkins.share.delivery.SharedLinkMailSender`, with
    `isConfigured()` and `send(List<InternetAddress-like String>, MessageModel)`.
    - The Email option is shown only if an implementation is present and configured. Core ships no
      implementation and does not depend on Mailer.
    - The Mailer plugin integration (a small `@Extension` implementing `SharedLinkMailSender` in the
      Mailer plugin) is a follow-up deliverable outside this repository. Core uses no reflection on
      Mailer. Until the integration ships, the Email option is hidden, which matches US6-4 ("When the
      Mailer plugin is not available, the Email option is hidden"). Integration tests register a
      test `SharedLinkMailSender` through `@TestExtension`.
  - **Send when finished**:
    - The `Delivery` record has `pendingUntilComplete = true`.
    - `jenkins.share.SharedLinkRunListener.onCompleted` (any result, including `ABORTED`) dispatches
      it on `jenkins.util.Timer`.
    - Retries happen after 1, 5 and 15 minutes. The final status (`DELIVERED` or `FAILED: <short
      error>`) is shown in the build's link list.
    - Pending deliveries survive restarts: on startup the store reschedules them, and deliveries for
      builds that completed while the controller was down are dispatched immediately.
  - **Secrets**:
    - Webhook URLs are stored as `Secret` (on `Delivery`) and in the sharer's
      `jenkins.share.delivery.RecentWebhookDestinationsProperty extends UserProperty`. That property
      holds 5 `Secret`s, has no `UserPropertyDescriptor` configure page, and is only read and written
      through the share dialog for the current user (FR-041).
    - Lists show only the host (FR-046).
  - Send test POSTs require `Run/Share` on the build and a crumb (normal session request).
- **Rationale**: This is the SSRF-safe design from the spec's Assumptions, built on core's proxy
  configuration.

## R17. Sharer UI: Share action, dialog and lists (FR-006 – FR-008, FR-043)

- **Decision**:
  - `jenkins.share.ShareBuildActionFactory extends TransientActionFactory<Run>` adds
    `ShareBuildAction` (icon `symbol-share-social-outline plugin-ionicons-api`, or core symbol
    `symbol-share`, added to `war/src/main/resources/images/symbols` if missing).
    - It is visible when the feature is enabled, sharing is allowed for the job and the user
      `canShare` the run.
    - `getGroup()` returns `Group.IN_MENU`, so it shows in the sidebar and in the "⋯" overflow menu of
      the run app bar.
  - The dialog is an in-page `dialog.form` (`src/main/js/components/dialogs`) loaded from
    `ShareBuildAction/dialog.jelly`. It submits by `fetch` to `…/share-build/create` with the crumb
    and returns JSON (`{url, ref, expiresAt}`).
    - The Copy button uses the existing `l:copyButton`.
    - Greyed-out sections and their one-line explanations come from `ShareBuildAction.getSectionStates()`
      (FR-007).
  - The build page shows a "Shared links" panel (a `Detail`/`Tab` contribution under
    `jenkins.run`, `jenkins.share.SharedLinksTabFactory`) listing live links for users with Run/Share.
    Copy (own links only), Extend, Share again and Revoke are shown according to role.
  - Job and folder: `ItemSharedLinksAction` (R8) lists all live links for the job or folder subtree,
    with Revoke and the "Don't allow sharing" toggle.
  - Manage Jenkins: `SharedLinksManagementLink` shows the settings form plus a filterable table
    (job, sharer, expiry before/after) with row selection (`row-selection-controller`) and bulk
    revoke.
- **Rationale**: This reuses the current core UI primitives (app bar overflow, dialogs,
  `row-selection-controller`, `copyButton`, run tabs), so the feature matches the rest of the UI.

## R18. CLI and REST creation (FR-010)

- **Decision**:
  - CLI `jenkins.share.CreateShareLinkCommand extends CLICommand`, name `create-share-link`.
    - Arguments: `JOB` and `BUILD#`.
    - Options: `-label`, `-section` (repeatable), `-days N | -until yyyy-MM-dd`, `-download-limit N`,
      `-editable-param NAME` (repeatable).
    - It prints the URL on stdout.
  - Companion `revoke-share-link REF` for administrators and automation.
  - REST: `POST <build>/share-build/create` (form or JSON body) on `ShareBuildAction`, protected by
    the normal crumb filter (API-token requests are exempt through the existing
    `ApiCrumbExclusion`/token rules).
  - All three paths call one service method, `SharedLinkService.create(run, request, actor)`, so
    checks and limits are identical.
- **Rationale**: This follows existing CLI command conventions (`hudson.cli.*Command`, `@Extension`,
  args4j) and one-service-many-entry-points.

## R19. Audit, metrics, telemetry (FR-050 – FR-052)

- **Decision**:
  - Logger `Logger.getLogger("jenkins.share")`. INFO for create, extend, share-again, revoke, rerun
    and delivery, with `ref`, job, build, actor and sections. FINE for views and downloads.
  - Extension point `jenkins.share.SharedLinkListener` (abstract class, `ExtensionPoint`) with
    `onCreated`, `onExtended`, `onRevoked`, `onRerun`, `onDelivered`, `onDeliveryFailed`.
    - Its event objects expose `ref`, never the id.
    - Listeners are invoked through `Listeners.notify` to isolate failures.
  - Views and downloads are counted per link in the store.
  - Telemetry `jenkins.share.SharedBuildLinksTelemetry extends Telemetry`:
    - Weekly counts of links created, section-choice counts, delivery-type counts and the fraction
      of links opened at least once.
    - It reports aggregates only.
    - Start and end dates follow the existing telemetry convention (about 1 year window).
- **Rationale**: This matches core's existing telemetry and listener patterns.

## R20. Localisation (FR-053)

- **Decision**: Holder-facing strings live in `Messages.properties` for `jenkins.share` and in
  per-view `.properties`, with translations for **de, es, fr, it, ja, pt_BR, ru, zh_CN**.
  - These are the eight most-used non-English UI languages, consistent with the existing complete
    translations in core.
  - Other locales follow the normal Crowdin flow.
- **Rationale**: FR-053 requires 8 languages. The selection follows locale coverage in core's
  `Messages_*.properties`.

## R21. Testing strategy

- **Decision**:
  - **Unit tests** (`core/src/test/java/jenkins/share/`, JUnit 5) for:
    - id generation and reference format
    - `ByteRangeResponder` parsing
    - `WebhookDestinationPolicy`
    - download-reservation concurrency (multi-threaded)
    - parameter filtering
    - lifetime validation
    - payload formatting and escaping
  - **Integration tests** (`test/src/test/java/jenkins/share/`, `@WithJenkins` / `JenkinsRule`,
    HtmlUnit `WebClient`) for every acceptance scenario US1–US7 and every SC-003 path class. The
    SC-003 "path fuzzing" test walks a list of Stapler-reachable suffixes under `/share/<id>/` and
    asserts that only whitelisted content is returned.
  - Webhook tests use a local HTTPS stub (an embedded Jetty test server already used by core tests)
    with the host allowlist set to `localhost`.
  - Front-end: Vitest for the dialog module (`src/main/js/pages/share/*.test.js`), following the
    repository's `vitest.config.mjs`.
  - Static checks: Spotless, SpotBugs, ESLint and Stylelint as configured in the build.
- **Rationale**: This follows the repository's testing structure, where most core behaviour tests
  are in the `test` module with `JenkinsRule`.
