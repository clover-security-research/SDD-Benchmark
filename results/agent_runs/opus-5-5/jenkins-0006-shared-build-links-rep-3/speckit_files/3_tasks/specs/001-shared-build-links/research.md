# Research: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Each entry records a decision taken without stakeholder input (nobody was available to answer questions), why it was taken, and what else was considered. Code references are to this repository.

---

## R1. Where the feature lives (core vs. plugin), package and naming

- **Decision**: Implement in Jenkins core (`core/` module), Java package `jenkins.share`, with the entry class `jenkins.share.ShareLinks` (so the preview switch is the system property `jenkins.share.ShareLinks.enabled`, FR-049, and the logger name is `jenkins.share`, FR-050). Views live under `core/src/main/resources/jenkins/share/...`, JavaScript under `src/main/js/pages/share/`, styles under `src/main/scss/pages/_share.scss`. Integration tests in `test/src/test/java/jenkins/share/`, unit tests in `core/src/test/java/jenkins/share/`. New public API carries `@since TODO` (replaced at release by `update-since-todo.py`), and everything not meant for plugins is `@Restricted(NoExternalUse.class)`.
- **Rationale**: The spec adds a permission on `Run`, a crumb exclusion, a resource-domain change and a build-page action, all of which are core concerns. The spec's target versions (weekly 2.545 / LTS 2.552) are older than the repository's current `2.591-SNAPSHOT`; the plan targets the next weekly and lets `@since TODO` take the real number.
- **Alternatives considered**: A separate plugin. Rejected because the permission, the resource-domain allow-list and the crumb exemption need core changes anyway, and the PRD targets a core release.

## R2. Serving holder pages without authentication

- **Decision**: `jenkins.share.ShareRootAction implements UnprotectedRootAction` with URL name `share`. `getDynamic(id)` looks the link up, runs the validity check (R6) and returns a `ShareLinkView` Stapler object. All model data for holder pages is read inside `ACL.as2(ACL.SYSTEM2)` blocks in Java and copied into plain view-model objects (`SharedBuildModel`, `SharedSectionModel`). Holder Jelly views only see these view models, never `Run`, `Job` or `Jenkins`, so a view cannot reach anything outside the link (FR-012).
- **Rationale**: The same pattern as `ResourceDomainRootAction` and `jenkins.health.HealthCheckAction`. Keeping `SYSTEM2` scoped to small Java methods (not whole page renders) keeps the privilege use auditable.
- **Alternatives considered**: (a) Rendering the standard build page with a synthetic "holder" `Authentication` and a custom `ACL`. Rejected: every action, sidebar link and plugin contribution on the build page would need auditing, which makes FR-010/FR-012 impossible to guarantee. (b) Impersonating the sharer. Rejected: it breaks G4 (sharer left) and leaks everything the sharer can see.

## R3. Link id, non-secret reference and storage of the id

- **Decision**: The id is 32 bytes from `SecureRandom`, encoded as unpadded base64url (43 characters, 256 bits, FR-007). The store keeps it as a `hudson.util.Secret` (encrypted at rest with the controller's confidential store) and indexes links in memory by `SHA-256(id)`. Lookup hashes the presented id and looks up that hash. Each link also gets a non-secret reference `ref` (e.g. `sl-` plus 12 random hex characters) used in logs, listener events, admin lists, file names and telemetry (FR-050). Ids that do not match `^[A-Za-z0-9_-]{43}$` get 404 without a lookup.
- **Rationale**: The sharer must be able to see their URL again later (FR-040), so the id has to be recoverable, but it should not be stored in clear text on disk. A separate random `ref` guarantees the logged value can't be turned back into the id.
- **Alternatives considered**: Storing only a hash. Rejected because the sharer could not re-copy the link. HMAC-signed stateless tokens (like `ResourceDomainRootAction.Token`). Rejected because revocation, download counting and run counts need server-side state anyway.

## R4. Persistence

- **Decision**: One XStream XML file per link under `$JENKINS_HOME/share-links/<ref>.xml`, written through `XmlFile`/`AtomicFileWriter`. `ShareLinkStore` (an `@Extension` singleton) loads them all at `InitMilestone.JOB_LOADED` into a `ConcurrentHashMap` keyed by the id hash, plus secondary indexes by job full name and by sharer. Controller-wide settings are a `GlobalConfiguration` (`ShareLinksConfiguration`, saved to `jenkins.share.ShareLinksConfiguration.xml`). Settings for disallowing sharing on folders (R11) are kept in `$JENKINS_HOME/share-links/item-settings.xml`. Counters that change often (views) are kept in memory and flushed at most once a minute by a `PeriodicWork`. Changes that matter for security (revocation, download reservation, run reservation, expiry change) are saved synchronously before the response is returned.
- **Rationale**: Per-link files avoid rewriting one large file for every change and make bulk revoke cheap. In-memory indexes keep lookup off disk (SC-002). Saving security-relevant state synchronously means a restart can't bring back a revoked link or give back used downloads.
- **Alternatives considered**: Storing links in each build directory (`builds/N/share-links.xml`). This handles deletion and rename for free, but the admin list (FR-042) and id lookup would need a scan of every build. Rejected. A single global XML file. Rejected because of write amplification.

## R5. Run/Share permission and the "Job/Read implies Run/Share" setting

- **Decision**: Add `Run.SHARE = new Permission(Run.PERMISSIONS, "Share", Messages._Run_SharePermission_Description(), Permission.UPDATE, PermissionScope.RUN)` so administrators and matrix-style strategies can grant it explicitly. Add a security setting `ShareLinksSecurityConfiguration` (`GlobalConfigurationCategory.Security`, so it shows in Configure Global Security) with `jobReadImpliesShare` (default `true`). All share checks go through one method: `ShareLinks.canShare(Run)` = caller is not anonymous (`ACL.isAnonymous2`) AND (`run.hasPermission(Run.SHARE)` OR (`jobReadImpliesShare` AND `run.hasPermission(Item.READ)`)). There is a matching `checkCanShare(Run)` that throws `AccessDeniedException3`.
- **Rationale**: `Permission.impliedBy` is a static, final field and can't be switched off at runtime, so the "remove the implication" requirement (FR-002) needs a separate setting. Putting the check in one place keeps UI, REST and CLI consistent (FR-008).
- **Alternatives considered**: `impliedBy = Item.READ`. Rejected because administrators then couldn't remove the implication without a third-party authorization strategy.

## R6. Validity check on every request (FR-017, SC-004)

- **Decision**: `ShareLinkView` runs `ShareLinkValidator.check(link, section)` in its constructor (so in `ShareRootAction.getDynamic`) and again in each section getter. It checks, in order: feature enabled (system property or config) → link exists (otherwise 404) → not revoked → `now < expiresAt` → job still exists and resolves (otherwise 404) → sharing allowed on the job and every ancestor `ItemGroup` → the section is in the link AND enabled controller-wide. A failure for a known link returns `410 Gone` with the generic `gone.jelly` page (no build details). A section that is missing or disabled returns 404. The check runs before any cache lookup (R13).
- **Rationale**: Running it once per Stapler dispatch through a single object means it can't be skipped on a sub-path (console, artifacts, JSON, related, runAgain).
- **Alternatives considered**: A servlet filter. Rejected because the section-level check needs the resolved link and section anyway.

## R7. Resource root URL (FR-006, FR-019)

- **Decision**: When `ResourceDomainConfiguration.isResourceDomainConfigured()` is true, link URLs are built on the resource root URL (`<resource root>/share/<id>/`). `ResourceDomainFilter` gets a narrow extra allow rule: paths starting with `/share/` and immutable static asset paths under `Functions.getResourcePath()` (`/static/<hash>/…`) that holder pages need (CSS, the holder JS bundle, symbols). Artifact downloads under a link are always served by `ShareArtifactServer` (R9) with `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox; default-src 'none'`, on either domain. On the main domain, holder pages are rendered without using the visitor's session (they never read `Jenkins.getAuthentication2()`) and carry the core CSP headers (`jenkins.security.csp`).
- **Rationale**: The resource domain has no session cookie, so even a script running there can't act as a Jenkins user. Serving artifacts as attachments under a sandbox CSP covers the case where no resource domain is configured.
- **Alternatives considered**: Loading holder-page assets from the main root URL across origins. Rejected because of CSP complexity, and because a holder page would then depend on the main domain being reachable. Serving artifacts inline through `DirectoryBrowserSupport`. Rejected because its CSP is configurable (`DirectoryBrowserSupport.CSP_PROPERTY_NAME`) and could be loosened by administrators, and because it can't enforce the byte cap of FR-026.

## R8. Response headers on holder pages (FR-018)

- **Decision**: Holder pages use a dedicated layout `jenkins/share/ShareLinkView/layout.jelly` built on `l:layout type="full-screen"` with no header search, sidebar or breadcrumbs. `ShareLinkView` sets these headers on every response, including JSON, downloads and 404/410: `Referrer-Policy: no-referrer` (overriding the `same-origin` that `l:layout` sets, by setting it last in the Java response wrapper), `X-Robots-Tag: noindex, nofollow`, `Cache-Control: private, no-store`, plus `<meta name="robots" content="noindex,nofollow">` and `<meta name="referrer" content="no-referrer">` in the head. `/robots.txt` stays as it is.
- **Rationale**: Header plus meta covers browsers and crawlers that look at either one. `private, no-store` stops shared proxies from caching, so revocation takes effect immediately.
- **Alternatives considered**: Relying on the layout defaults. Rejected because `same-origin` would leak the link id to same-origin pages only, but the requirement is "do not send", and the layout does not set `noindex`.

## R9. Artifact downloads and download limits (FR-024 – FR-027, SC-005)

- **Decision**: `ShareArtifactServer` serves files from `run.getArtifactManager().root()` (`VirtualFile`), so it works with external artifact managers. Path traversal: the requested relative path must equal the `relativePath` of an entry in `run.getArtifacts()`. Symlinks that leave the root are refused, as `VirtualFile.open` already does with `NO_FOLLOW_LINKS`. Ranges: a single `Range: bytes=a-b` is honoured (206, `Accept-Ranges: bytes`, `Content-Range`), a request with several ranges gets a full 200, and an unsatisfiable range gets 416. Download accounting lives in `ShareLink.downloads`, a map from `relativePath` to `CountedDownload{countedAt, fileSize, bytesServed}`, and is changed only under `synchronized (link)`:
  1. If there is an entry for the path less than 24 h old and `bytesServed < 2 × fileSize`, the download is already counted. Serve it, capping output at `2 × fileSize − bytesServed`.
  2. Otherwise, if `limit != null && downloadsUsed >= limit`, refuse with 403 and the "downloads used" message (FR-027).
  3. Otherwise reserve: `downloadsUsed++`, put a new entry, save the link file synchronously, then serve.
  The output stream is wrapped to add bytes to `bytesServed` and stop at the cap. An entry older than 24 h, or one that has hit its byte cap, counts as a new download.
- **Rationale**: Reserving when the first request starts, while holding the link's lock, makes concurrent starts safe (US3 AS3). The time window and byte cap stop range-stitching abuse (US3 AS5, FR-026). Without a limit, no reservation is needed, but bytes are still counted for the statistics.
- **Alternatives considered**: Counting when a download completes, as the PRD does. Rejected in the spec's Assumptions. A database-style compare-and-set. Not needed, because a JVM monitor per link is enough on a single controller.

## R10. Console and Tests sections (FR-013, FR-014, FR-016)

- **Decision**:
  - **Console**: `ShareConsoleSection` streams `run.getLogText().writeHtmlTo(offset, writer)` through `InternalLinkStrippingWriter`, which replaces `<a href=…>` anchors emitted by `ConsoleAnnotator`s with their text when the href is relative, root-relative, or starts with the Jenkins root URL or resource root URL. External links stay, with `rel="noopener noreferrer nofollow"`. Masking is the same as on the build page because secrets are masked when the log is written (`ConsoleLogFilter`/credential masking), and the same annotators run. The plain-text download (`console/text`) uses `AnnotatedLargeText.writeLogTo` with notes removed and `Content-Disposition: attachment`. While the build runs, the page polls `console/progressive?start=<offset>` every 5 s, which returns HTML plus `X-Text-Size`/`X-More-Data` headers like `AnnotatedLargeText.doProgressiveHtml`. Once the build has finished, the page renders the full log statically and includes no polling script.
  - **Tests**: Read `run.getAction(AbstractTestResultAction.class)`. Show totals (total, failed, skipped), the list of failed cases, and per-case pages at `tests/case/<n>` using the core `hudson.tasks.test.TestResult`/`TestObject` API (name, status, duration, error details, stack trace). The plugin's own `TestResult` pages are not rendered, because they link to the job and history pages.
  - **Sensitive values**: The Summary never includes parameters. The Run-again form only lists the editable string and choice parameters (R12). `ParameterValue.isSensitive()` values are never copied into any view model.
- **Rationale**: Annotated HTML gives the same look as the build page, while removing internal links meets FR-010/FR-012 ("no link to other Jenkins pages"). Test classes from core (`hudson.tasks.test`) avoid a hard dependency on the JUnit plugin.
- **Alternatives considered**: Turning off console annotators entirely. Rejected because the console would look different from the build page, which FR-013 forbids. Embedding the JUnit plugin's views. Rejected because they leak navigation.

## R11. Job- and folder-level "Don't allow sharing" (FR-044)

- **Decision**: One mechanism for jobs and folders. `ShareLinkItemSettings` stores the set of item full names (jobs or folders) with sharing disallowed, persisted in `share-links/item-settings.xml`. An `ItemListener` keeps it updated on `onLocationChanged` (rename/move) and `onDeleted`. The toggle is on the item's **Shared links** tab (`ShareLinksItemAction`, contributed by a `TransientActionFactory<AbstractItem>` for `Job`s and for items that are `ItemGroup`s), and changing it requires `Item.CONFIGURE`. `ShareLinks.isSharingAllowed(Item)` walks the item and its parents up to `Jenkins`. An extension point `SharingPolicy` lets plugins (e.g. Folders) add more vetoes.
- **Rationale**: Core has no folder-property API (folder properties live in the `cloudbees-folder` plugin), so a core-owned store is the only way to cover folders without a plugin release. Using the same store for jobs gives one code path and one place for the UI.
- **Alternatives considered**: A `JobProperty` for jobs plus a plugin change for folders. Rejected: two code paths, and the folder part would ship separately. Note: the setting isn't in `config.xml`, so job-config-as-code tools don't carry it over. This is documented in the help text.

## R12. Run again (FR-028 – FR-033)

- **Decision**: `POST /share/<id>/runAgain` is handled by `ShareLinkView.doRunAgain` with `@RequirePOST`. `ShareRunAgainCrumbExclusion extends CrumbExclusion` exempts only paths matching `^/share/[A-Za-z0-9_-]{43}/runAgain$` (FR-030). Steps, under `synchronized (link)`:
  1. Validate the link and the `RERUN` section, and check that the job is `ParameterizedJob`, buildable and not disabled.
  2. In-flight check: `link.rerun.lastQueueId` / `lastRunId` still queued or building → refuse ("a run from this link is already in progress").
  3. Daily limit: drop timestamps older than 24 h from `link.rerun.starts`; refuse when 10 remain.
  4. Build parameters: start from the shared build's `ParametersAction`. For each name in `link.editableParameters` whose current job definition is a `StringParameterDefinition` or `ChoiceParameterDefinition`, take the posted value. Strings are capped at 1,024 characters and must not contain NUL. Choices must be in `getChoices()`, otherwise 400 and nothing is queued. Values for other names are ignored.
  5. Schedule with `ParameterizedJobMixIn.scheduleBuild2(job, 0, new CauseAction(new ShareLinkCause(ref, label, sharerId)), new ParametersAction(values))` inside `ACL.as2(ACL.SYSTEM2)` (scheduling only; the build then runs with whatever `QueueItemAuthenticator` is configured, FR-032).
  6. Record the queue id and start time, then save.

  `ShareLinkCause extends Cause` gives the short description "Started through shared link '<label>' (created by <sharer display name>)". It is stored with `ref`, label and sharer id, never the link id. Progress (FR-033): `GET /share/<id>/runAgain/status` returns JSON `{queued|number, result, building}` for the most recently started build only.
- **Rationale**: Exempting one exact path keeps CSRF protection everywhere else. Validating against the job's *current* parameter definitions blocks injection through definitions that have since been removed.
- **Alternatives considered**: Using `ParametersDefinitionProperty._doBuild`. Rejected because it reads every parameter from the request.

## R13. Caching and memory budget (SC-002, SC-003)

- **Decision**: `ShareRenderCache` is a Guava `Cache` (Guava is already a core dependency) bounded by weight (32 MB total, `maximumWeight` by string length) with `expireAfterWrite(30 s)`. It caches only the Summary model and the related-builds list of **finished** builds. Key: `(run externalizable id, page, effective section set, downloadsExhausted, build-finished flag)`. Console HTML is never cached; it is streamed from the log file. The validity check (R6) always runs before the cache is read. Every response is `Cache-Control: private, no-store`.
- **Rationale**: A key that includes the section set stops one link's content from being shown under another link (spec Assumptions). Streaming the console keeps memory flat when 40 links poll the same build. The weight limit keeps the cache well under the 64 MB budget.
- **Alternatives considered**: Caching by build and path, as the PRD does. Rejected because it mixes sections between links. Caffeine. Rejected because it is explicitly excluded in `core/pom.xml`'s enforcer configuration.

## R14. Related builds (FR-020 – FR-023)

- **Decision**: `RelatedBuildsResolver` computes, when a page is served (memoised in R13 for finished builds):
  - **Ancestors**: follow `Cause.UpstreamCause.getUpstreamRun()` recursively on the shared build (each cause, up to depth 10).
  - **Descendants**: breadth-first search, up to depth 10. Candidate jobs for a run R are (a) `AbstractProject.getDownstreamProjects()` from the dependency graph when R is an `AbstractBuild`, (b) jobs recorded for this link by `ShareLinkDescendantRecorder` (a `RunListener.onInitialize` that walks the new run's upstream chain up to depth 10 and, if any ancestor is the build of a live link with Related builds, adds the new run's job full name to that link's `observedDescendantJobs`), and (c) jobs from any `RelatedBuildsProvider` extension (for Pipeline plugins). For each candidate job, scan at most the 50 newest builds that started after R started and keep those with an `UpstreamCause` where `pointsTo(R)`.
  - **Bounds**: 100 builds in total. Stop when the limit is reached.
  - **Filter**: For every related build, its job must allow sharing (R11) and the sharer must currently have `Item.READ` on it. This is checked with `ACL.as2(User.getById(sharerId,false).impersonate2())`. When the sharer can't be resolved (deleted, or `UsernameNotFoundException`), only builds in the shared build's own job are kept (FR-023).

  `/share/<id>/related/<segments…>/<number>/` is resolved by `RelatedDispatcher`, which consumes path segments and matches `(job full name, number)` **only** against the computed allowed set. It never calls `Jenkins.getItemByFullName` on input that isn't already in that set, so the response can't reveal which jobs exist. Related pages show the Summary plus Console and Tests (if included). They never show Artifacts or Run again. Each page lists its own related builds, limited to the same allowed set (FR-022).
- **Rationale**: Core has no generic "downstream builds" index. The dependency graph covers freestyle and Maven jobs, the recorder covers downstream builds started after the link was created (US5 AS1), and the extension point lets Pipeline plugins fill the remaining gap. The bounds stop the controller from walking unlimited history.
- **Alternatives considered**: Scanning every job's history. Rejected for cost. A global upstream→downstream index for all builds. Rejected as too large a change to core persistence for this feature. **Known limitation (recorded)**: Pipeline `build`-step children that started *before* the link was created are only found if a `RelatedBuildsProvider` is installed.

## R15. Delivery: chat webhooks (FR-034 – FR-039)

- **Decision**: The `ShareLinkDeliveryMethod` extension point (`ExtensionPoint`) has core implementations `ChatWebhookDelivery` (Slack, Microsoft Teams, Mattermost, Google Chat) and an email method provided by the Mailer plugin (R16). `WebhookTarget.parse(url)` requires `https`, no user-info, a default or explicit port 443, and a host that exactly matches or is a subdomain of one of the built-in hosts (`hooks.slack.com`; `*.webhook.office.com`, `*.logic.azure.com`, `*.environment.api.powerplatform.com` for Teams workflows; `chat.googleapis.com`) or of a host in `ShareLinksConfiguration.additionalWebhookHosts` (needed for self-hosted Mattermost). The service type comes from the host (Mattermost is used for admin-added hosts) and decides the payload format.
  - **Network**: Use `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)` and a 30 s connect and request timeout. Before connecting, resolve all addresses for the host and refuse if any is loopback, any-local, site-local (RFC 1918), link-local, CGNAT `100.64/10`, IPv6 ULA `fc00::/7` or IPv4-mapped forms of these. The check is skipped only when a proxy is used for the host, because the proxy then resolves it. Redirects (3xx) are followed manually at most 3 times, and only if the `Location` passes `WebhookTarget.parse` again.
  - **Send test**: `POST …/shareLinks/sendTest` with a crumb, `Run/Share` and the rate limit. The response JSON contains `status` and `body`, the body cut to 2,048 bytes of UTF-8. The dialog shows it with `textContent` (plain text).
  - **Rate limit**: `DeliveryRateLimiter` is an in-memory sliding window of 50 sends per user per hour (emails count once per recipient), shared by Send test, immediate delivery and Send when finished. It resets on restart, which is accepted.
  - **Send when finished**: `ShareLinkDeliveryRunListener.onFinalized` (any result, including `ABORTED`) delivers pending deliveries. A failure schedules retries with `Timer.get().schedule` at 1, 5 and 15 minutes. The state (`PENDING`, `SENT`, `FAILED`, attempts, last error with no response body) is saved on the link, and on restart `PENDING` deliveries whose retry time has passed are picked up again.
  - **Secrets**: Webhook URLs are stored as `Secret` and shown masked (`https://hooks.slack.com/…/****`) in lists. Recent destinations are a `UserProperty` (`ShareLinkRecentDestinations`, max 5 `Secret`s, no config UI, readable only when `User.current()` is the owner).
- **Rationale**: Host allow-listing is the main SSRF control. The address check covers DNS that points to internal addresses for admin-added hosts. Turning off automatic redirects closes the redirect bypass. Plain-text rendering of a truncated body covers the remaining risk of reflecting responses.
- **Alternatives considered**: Pinning the resolved IP in the HTTP client. `java.net.http.HttpClient` can't do this without a custom `SocketFactory`. Accepted risk: a DNS-rebinding race against an *admin-allow-listed* host, documented in the admin help.

## R16. Email delivery and the Mailer plugin

- **Decision**: Core defines `ShareLinkDeliveryMethod` with `isApplicable()`, `validate(destinations)` and `deliver(ShareLinkMessage)`. Email is offered only when some extension returns `id() == "email"` and `isApplicable()`. That implementation belongs in the Mailer plugin (a separate change, outside this repository). Core supplies the localized subject and body (`ShareLinkMessage`: label, build display name, result, URL), the 20-recipient cap and address syntax validation (`jakarta.mail` is not in core, so validation uses a conservative regex and leaves strict validation to the plugin).
- **Rationale**: Core can't depend on the Mailer plugin, and the spec already says email is offered only when Mailer is installed (Edge Cases).
- **Alternatives considered**: Calling Mailer reflectively from core. Rejected as fragile and against core conventions.

## R17. Settings, defaults on upgrade vs. new install, lifetimes (FR-045 – FR-047, FR-049)

- **Decision**: `ShareLinksConfiguration extends GlobalConfiguration` holds `enabled`, `maxLifetimeDays` (1–180, default 30), `keptBuildMaxLifetimeDays` (between `maxLifetimeDays` and 400, default = `maxLifetimeDays`), `disabledSections`, `additionalWebhookHosts` and `jobReadImpliesShare` (R5). It is shown on its own page, **Manage Jenkins → Shared Build Links** (`ShareLinksManagementLink`, category `SECURITY`), together with the link list (FR-042).
  - **Default of `enabled`**: The field is a `Boolean`. When the configuration file doesn't exist on first load and `InstallUtil.getLastExecVersion()` equals `InstallUtil.NEW_INSTALL_VERSION` (a new install), it is set to `true` and saved. Otherwise (an upgrade) it is `false`.
  - **System property**: `ShareLinks.isEnabled()` = `SystemProperties.getBoolean("jenkins.share.ShareLinks.enabled", false) || config.enabled`, so the preview can be turned on without the UI. When the property is set explicitly to `false`, the feature is forced off.
  - **Lowering the maximum**: On save, every link with `expiresAt > now + newMax` is set to `now + newMax` (or the kept-build maximum for kept builds), saved, and logged.
  - **Keep forever**: `ShareKeepLogListener extends SaveableListener` reacts to saves of `Run`s that have links. When `isKeepLog()` goes from `true` to `false` (compared to `link.keptBuildAtLastCheck`), the expiry becomes `min(expiresAt, now + maxLifetimeDays)`. Creating or extending a link on a kept build allows expiry up to the kept-build maximum.
  - **Custom date**: Turned into an end-of-day `Instant` in the controller's time zone and validated as `<= now + max`.
- **Rationale**: This follows the existing pattern for "on for new installs only" (the install-state checks used by the setup wizard) and keeps every limit in one configuration.

## R18. Creation API: UI dialog, REST, CLI (FR-001, FR-003 – FR-009)

- **Decision**:
  - **Build action**: `ShareLinksRunAction` (a `TransientActionFactory<Run>`, `ShareLinksRunActionFactory`), URL `shareLinks`, holds the dialog, the list and the REST endpoints. It shows as the sidebar item **Share** and, through `Action.getGroup()`/`getEvent()` (`jenkins.model.menu`), in the build's "⋯" menu with `DialogEvent.of("shareLinks/dialog")`, like `KeepRunAction`. It is visible only when `ShareLinks.isEnabled()`, sharing is allowed for the job and `canShare(run)`.
  - **REST**: `POST <build>/shareLinks/create` takes `application/json` (or a `json` form field from the dialog) and returns `201` with `{ref, url, expiresAt, sections, downloadLimit}`. Other endpoints are `extend`, `revoke`, `sendTest` and `api/json` (the list). All are `@RequirePOST` except reads, all go through the normal crumb filter, and API-token requests are exempt as usual (`ApiCrumbExclusion`).
  - **CLI**: `jenkins.share.cli.CreateShareLinkCommand extends CLICommand`, name `create-share-link`, args4j `JOB BUILD --label --sections (comma list) --days N [--download-limit N] [--editable-param NAME]…`. It prints the URL on stdout.
  - **Shared logic**: All three call `ShareLinkService.create(run, ShareLinkRequest, Authentication)`, which validates and checks permissions (FR-005: Console requires `Item.READ`, Artifacts requires `Run.ARTIFACTS` when that permission is enabled, Tests requires `Item.READ`, Related requires `Item.READ`, Re-run requires `Item.BUILD`, and every section requires `canShare`).
- **Rationale**: A single service means the three entry points can't drift apart.

## R19. Management lists (FR-040 – FR-043)

- **Decision**: The build page gets a **Shared links** panel in `ShareLinksRunAction/summary.jelly`, shown when `canShare`. Each row shows label, sections, sharer, expiry, downloads used, views and delivery status. The URL and Extend/Revoke are shown only to the sharer (`link.sharerId == User.current().getId()`). Revoke is also shown to users with `Item.CONFIGURE` and to administrators. The job tab is `ShareLinksItemAction` (index view; requires `Item.CONFIGURE`). The admin page has filters (job substring, sharer id, expiring before date) with server-side paging (50 per page), checkboxes and **Revoke selected** (`POST revokeBulk` with a list of refs). Inactive sharers are flagged: `User.getById(id,false) == null` or the security realm reports the account disabled (`loadUserByUsername2` throws `DisabledException`/`UsernameNotFoundException`). The result is cached for 10 minutes per id.
- **Rationale**: Uses existing core UI building blocks (`l:app-bar`, `table.jenkins-table`, `jenkins-button`) and keeps the link id away from users not allowed to see it.

## R20. Audit logging, listener and metrics (FR-050 – FR-052)

- **Decision**: Logger `jenkins.share` (`Logger.getLogger("jenkins.share")`). INFO for created, extended, revoked, settings-changed, delivered and delivery-failed, in the format `"{event} ref={ref} job={fullName} build=#{n} sharer={id} sections={…}"`. FINE for views and downloads. `ShareLinkListener` is an `ExtensionPoint` with `onCreated/onExtended/onRevoked/onSettingsChanged/onDelivered/onViewed/onDownloaded`, receiving a read-only `ShareLinkEvent` that carries `ref` but no id. `ShareLinkTelemetry extends Telemetry` (id `shared-build-links`) reports weekly counts: links created, a histogram of sections, delivery types, and the share of links viewed at least once. No ids, labels, job names or URLs (FR-052).

## R21. Localization (FR-053)

- **Decision**: Holder-facing strings live in `Messages.properties` and `*.properties` next to the Jelly views, translated into **de, es, fr, it, ja, ko, pt_BR, zh_TW**. These are the eight non-English locales with the broadest existing coverage in core resources (e.g. `hudson/model/Run/console_*.properties`). Sharer and admin UI strings are English only and are translated through the normal flow.

## R22. Testing approach

- **Decision**: Unit tests (`core/src/test/java/jenkins/share/`, JUnit 5) cover id generation and format, `WebhookTarget` parsing and address classification, the download accounting state machine (including concurrent reservations with an `ExecutorService`), range parsing, lifetime clamping and `InternalLinkStrippingWriter`. Integration tests (`test/src/test/java/jenkins/share/`, `JenkinsRule`/`@WithJenkins`, `JenkinsRule.WebClient` with no login) cover each acceptance scenario of US1–US7, including 404/410 responses, permission checks with `MockAuthorizationStrategy`, resource domain on/off, CLI via `CLICommandInvoker`, REST with an API token, crumb exemption on `runAgain` only, related-build traversal bounds and the "unrelated build" 404, and Run again limits. Webhook tests use a local HTTPS stub, which is allowed by adding its host to `additionalWebhookHosts` together with a test-only loopback override `ShareLinks.ALLOW_LOOPBACK_WEBHOOKS_FOR_TESTING` (`@Restricted(NoExternalUse.class)`, not a system property). Frontend tests cover the dialog JS with Vitest (`vitest.config.mjs`). Linting uses `mvn spotless:apply`, `yarn lint` and SpotBugs, as the build already runs them.
