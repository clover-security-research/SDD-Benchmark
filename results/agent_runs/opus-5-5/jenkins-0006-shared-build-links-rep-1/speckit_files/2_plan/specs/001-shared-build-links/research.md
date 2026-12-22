# Research: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions while this plan was written. Each item below records the
decision taken, why, and what else was considered. Items marked **(gate)** resolve a
"NEEDS CLARIFICATION" raised in the plan's Technical Context.

---

## R1. Governing principles (gate)

- **Decision**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it
  defines no gates. The plan uses the repository's own written rules as the constitution
  (`CONTRIBUTING.md`, `docs/`, the PR template, existing code conventions) and the security goals the
  spec takes from the PRD (G1 nothing else reachable, G2 every link expires, G3 revocation is
  immediate, G4 links outlive the sharer's account). These are listed as gates in plan.md.
- **Rationale**: The plan template needs a gate check. An empty constitution would make the check
  meaningless. The repository's rules are what reviewers will actually hold the change to.
- **Alternatives considered**: Running `/speckit-constitution` first was rejected because the user
  asked for this step only. Skipping the gate check was rejected because it removes the
  security review step.

## R2. Where the code lives (gate)

- **Decision**: Put the feature in `jenkins-core` under a new package **`jenkins.share`**. That
  package name already appears in the required system property `jenkins.share.ShareLinks.enabled`
  (FR-057). Views go in `core/src/main/resources/jenkins/share/**`. Front-end behaviour (share
  dialog, copy, console polling, Run again status) goes in `src/main/js/pages/share-dialog/` and `src/main/js/pages/share-holder/` (new webpack entries) and is bundled
  by the existing webpack config. Functional tests go in `test/src/test/java/jenkins/share/`
  (`@WithJenkins` + JUnit 5, which is the convention: 445 test classes use it and none use `@Rule`).
  Pure unit tests (id generation, destination checks, the download reservation logic) go in
  `core/src/test/java/jenkins/share/`.
- **Rationale**: The feature needs a new core permission (`Run.SHARE`), hooks into `Run`/`Job`
  lifecycles, the resource-domain filter and the CSRF exclusion list. All of those are core.
- **Alternatives considered**: A separate plugin was rejected: the PRD targets a core release, a new
  permission in `Run.PERMISSIONS` has to be in core, and `ResourceDomainFilter` would otherwise need
  a new extension point anyway.

## R3. Target version and `@since` (gate)

- **Decision**: The PRD targets weekly 2.545 / LTS 2.552, but the checkout is at `2.591-SNAPSHOT`
  (root `pom.xml` `<revision>`), so those versions have already shipped. New public API is marked
  `@since TODO`, which `update-since-todo.py` replaces at release (the repository convention).
  "On by default for new installs from 2.545" (FR-055) is implemented as **on for controllers whose
  `JENKINS_HOME` is a new install** (`InstallUtil.getLastExecVersion()` equals
  `InstallUtil.NEW_INSTALL_VERSION.toString()` when `ShareLinksConfiguration` is first loaded) and **off for
  upgraded controllers**. The release number is not hard-coded.
- **Rationale**: This keeps the intent (new installs on, upgrades off) without depending on a
  release number that is already in the past.
- **Alternatives considered**: Comparing against 2.545 was rejected because every current upgrade
  would count as "from 2.545". Defaulting off everywhere was rejected because it contradicts FR-055.

## R4. Tests section: test results are not in core (gate)

- **Decision**: `hudson.tasks.test.*` (test result actions) is no longer in core. It lives in the
  JUnit plugin. Core adds an extension point **`jenkins.share.ShareableSection`** for
  plugin-contributed sections, with a `TestsSection` *contract*. Core provides the section
  registry, the toggle, the gating (FR-012), cache keying and JSON integration. The actual
  test-result rendering is an implementation of the extension point. It is shipped in the JUnit
  plugin and is tracked as a dependent change. When no implementation is installed, Tests is
  greyed out with "No test results on this build" (FR-003), which is correct for that controller.
  Core's functional tests use a test-only `ShareableSection` implementation (`@TestExtension`) to
  check gating, caching and JSON exactly as for Tests.
- **Rationale**: Core cannot depend on a plugin. This is the same pattern core already uses for
  `TransientActionFactory`, `DetailFactory` and `ArtifactManagerFactory`.
- **Alternatives considered**: Detecting `AbstractTestResultAction` reflectively was rejected as
  fragile and against convention. Moving test results back into core was rejected as out of scope.

## R5. Folders: no folder type in core (gate)

- **Decision**: "Don't allow sharing" is answered by a new extension point
  **`jenkins.share.SharingPolicy`** (`isSharingAllowed(Item) -> boolean`). Core contributes:
  (a) **`ShareLinksJobProperty`** (an `OptionalJobProperty`, shown in the job configuration as
  **Don't allow sharing builds of this job**), and (b) a policy that walks `Item.getParent()` up to
  `Jenkins` and asks every `SharingPolicy` about every ancestor. The folder property
  (`AbstractFolderProperty`) is a small implementation in `cloudbees-folder` (dependent change).
  Core tests use a `MockFolder` from the test harness plus a `@TestExtension` policy.
- **Rationale**: `AbstractFolder` is not in core. Walking the ancestors through an extension point
  covers folders, organisation folders and multibranch projects without core knowing about them.
- **Alternatives considered**: Storing a per-item-full-name deny-list in the global settings was
  rejected: it breaks on rename/move and does not match the "configure on the job/folder" UX.

## R6. Email delivery: Mailer is a plugin (gate)

- **Decision**: Delivery channels are an extension point **`jenkins.share.ShareLinkDeliveryChannel`**.
  Core ships the **chat webhook** channel (Slack, Teams, Mattermost, Google Chat payload builders).
  The **email** channel is implemented in the Mailer plugin (dependent change). FR-042 ("hidden when
  Mailer is not installed") follows naturally: no implementation means no email field.
- **Rationale**: Core cannot depend on Mailer. An extension point also lets other plugins (e.g. the
  existing Slack plugin) add channels later.
- **Alternatives considered**: Optional dependency through reflection was rejected (not done in core).

## R7. Link id, storage of the secret, non-secret reference

- **Decision**: The id is 32 bytes from `SecureRandom` (256 bits, FR-009), Base64url without
  padding (43 characters). At rest it is stored as `hudson.util.Secret` (encrypted with the
  controller's `ConfidentialStore`), because sharers/owners/admins must be able to copy the URL
  later (FR-048). In memory, links are indexed by `SHA-256(id)`. Lookup hashes the presented id and
  does a map lookup, so request timing does not depend on how many leading characters match.
  The **public reference** (`ref`) used in logs, audit events, management URLs and JSON for
  managers is the first 12 hex characters of `SHA-256(id)` (FR-058, "non-secret reference").
- **Rationale**: Same approach as API tokens (stored protected, looked up by hash). The ref is a
  digest, so the id cannot be recovered from it.
- **Alternatives considered**: Storing only the hash (like API tokens) was rejected because the
  URL could not be shown again. A separate random public id was rejected as an extra field with no
  added safety.

## R8. Persistence and lifecycle

- **Decision**: **`ShareLinkStore`** (`@Extension`, `Saveable`) keeps all links in memory
  (`ConcurrentHashMap<hash, ShareLink>`) and persists **one XML file per link** under
  `$JENKINS_HOME/share-links/<ref>.xml` through `XmlFile` (XStream). Files are written via
  `AtomicFileWriter`. The store loads at `InitMilestone.JOBS_LOADED`. Counters (views, downloads)
  change often, so they are written by a coalescing writer (`AtmostOneTaskExecutor`, at most once
  per second per link). Download reservations are written **synchronously** before the response
  starts, so a restart cannot reset the count (FR-032).
  Lifecycle:
  - `RunListener.onDeleted` deletes the build's links (FR-053).
  - `ItemListener.onDeleted` deletes the links of all the job's builds.
  - `ItemListener.onLocationChanged(item, old, new)` rewrites `jobFullName` for the job and its
    descendants (rename/move keeps links working, FR-053).
  - A `PeriodicWork` (hourly) removes links more than 30 days past expiry or revocation, so lists
    and files do not grow forever. Until then, a gone link still answers 410 rather than 404.
  - Builds are identified by `jobFullName` + `buildNumber`. When a build is deleted, its links are
    removed too, so a reused number never resolves to an old link (edge case).
- **Rationale**: Per-link files avoid rewriting one large file on every download. All
  persistence goes through XStream and `XmlFile`, as in the rest of core.
- **Alternatives considered**: A single global XML file was rejected (write contention, large
  rewrites). Storing links in the build directory was rejected: it needs a global index anyway
  and makes the admin listing walk every build.

## R9. Serving holder requests without authentication

- **Decision**: **`ShareLinksRootAction`** implements `UnprotectedRootAction` with URL name
  `share`. `getDynamic(id)` runs `ShareLinkGuard.check(link, section)` (exists → feature enabled
  → not revoked → not expired → `SharingPolicy` allows job and ancestors → section enabled
  globally and on the link) **before** anything else, on every request (FR-018). It then returns a
  **`ShareLinkView`** Stapler object. That object only exposes allow-listed web methods
  (`index`, `console`, `consoleText`, `progressiveHtml`, `tests/*`, `artifact/*`, `related/*`,
  `rerun`, `rerunStatus`, `api/json`). It never returns `Run`, `Job` or `Jenkins` to Stapler, so
  Stapler cannot reach the rest of the object graph (FR-010/FR-011).
  Build data is read inside `try (ACLContext ctx = ACL.as2(ACL.SYSTEM2))` blocks scoped to the
  calls that fetch the run, its log, artifacts or causes, and is copied into view-model objects.
  Views render these view models, never the live `Run`.
  Holder pages use a dedicated minimal layout (`jenkins/share/ShareLinkView/layout.jelly`) built on
  `SimplePageDecorator`'s `simple-head` and the existing `simple-page` styles, as the login page
  does. Unlike `l:layout`, this layout does **not** call `request.getSession()`, has no
  sidebar, breadcrumbs, search or login link, and sets `X-Robots-Tag: noindex` and
  `Referrer-Policy: no-referrer`.
  Unknown id → 404 with a static body. Gone → 410 with the short "expired or revoked" page
  (FR-017). Both are logged at `FINE` with the ref only, never the id.
- **Rationale**: `UnprotectedRootAction` is how core already exposes unauthenticated endpoints
  (e.g. the resource-domain root, CLI). Handing view models to Stapler, never model objects, is the
  only robust way to meet G1 when content is read with system rights.
- **Alternatives considered**: Impersonating the sharer for every request was rejected: it breaks
  G4 (links must survive the sharer's account) and depends on the security realm being reachable.
  Granting anonymous read through a custom ACL was rejected as far too broad.

## R10. Resource root URL and same-origin script safety (FR-004, FR-020)

- **Decision**: Link URLs are built from `ResourceDomainConfiguration.get().getUrl()` when
  `ResourceDomainConfiguration.isResourceDomainConfigured()`, otherwise from
  `Jenkins.get().getRootUrl()`. `ResourceDomainFilter` is changed to also allow paths starting with
  `/share/` (in addition to `/static-files/` and the favicon/robots allow-list).
  - With a resource domain, holder pages and artifacts are served from the resource origin. That
    origin carries no Jenkins session cookies, so script in build content cannot act as a user.
  - Without one, holder pages send a strict `Content-Security-Policy` (no inline script, scripts
    only from `resURL`, `frame-ancestors 'none'`, `form-action 'self'`), using the existing
    `jenkins.security.csp` infrastructure (`CspBuilder`). Artifact responses reuse
    `DirectoryBrowserSupport`'s user-content CSP (`hudson.model.DirectoryBrowserSupport.CSP`) and
    `Content-Disposition: attachment; filename*=UTF-8''<name>`.
  - Descriptions go through the configured `MarkupFormatter`. Console HTML goes through the
    existing `AnnotatedLargeText` and `ConsoleNote` pipeline (same annotations and masking as the
    build page, FR-013).
- **Rationale**: This reuses the controller's existing mechanisms for user content.
- **Alternatives considered**: Redirecting artifact downloads to `ResourceDomainRootAction` tokens
  was rejected: those tokens carry an authentication name and expire after 30 minutes, which
  breaks long resumed downloads. Download counting must also stay on the link's own endpoint.

## R11. Downloads: byte ranges, atomic reservation, resume window

- **Decision**: `ShareLinkView.doArtifact` resolves the path against
  `run.getArtifactManager().root()` (`VirtualFile`). It rejects `..`, encoded separators, absolute
  paths and anything not in `run.getArtifacts()` (compared by relative path), and refuses
  symlinks that leave the root (`VirtualFile.child` + `isDescendant`), FR-030. It serves with
  `StaplerResponse2.serveFile(req, url, lastModified, contentLength, fileName)` /
  `serveFile(..., InputStream ...)`, which already supports `Range` and `If-Range` (FR-029).
  Counting goes through `DownloadLedger` (per-link, `synchronized` on the link):
  1. If an unexpired **reservation** exists for `(link, artifact path)` (created ≤ 24 h ago), the
     request reuses it with no new count, whatever its `Range` (resume).
  2. Otherwise, if `limit != null && used >= limit`, refuse with **403** and the "downloads have
     been used" message (FR-033).
  3. Otherwise `used++`, record the reservation `{path, reservedAt}`, persist synchronously, then
     stream.
  With a limit of 1, parallel requests for *different* files: the first wins and the rest are refused.
  Parallel requests for the *same* file all share one reservation, so they deliver one file's bytes
  (one "full copy", FR-032/SC-006). Reservations older than 24 h are pruned.
  `HEAD` requests and requests with `Range: bytes=0-0` style probes count like any other first
  request, because counting happens at start. Without a limit, `used` is still incremented for display
  (FR-031/US4-5).
- **Rationale**: Reserving at start is the only way to enforce the limit against parallel requests
  and against clients that never read the last byte (spec Assumptions).
- **Alternatives considered**: Counting on completion (the PRD's approach) was rejected as
  bypassable. Per-IP counting was rejected (NAT, privacy).

## R12. Page cache keyed by section set (FR-018, FR-019, SC-007)

- **Decision**: **`SharePageCache`** is a Guava `Cache` (Guava is already a core dependency) with a
  weigher (bytes of rendered content), a maximum of 64 MB (overridable by the system property
  `jenkins.share.SharePageCache.maxBytes`), and expiry 10 minutes after access. Keys are
  `(jobFullName, buildNumber, sectionsBitmask, view, locale, relatedPath)`. Only **finished** builds
  are cached, and only the Summary/Tests/Related HTML fragments and the JSON body. Console HTML is
  streamed through `AnnotatedLargeText`. The artifact listing and anything showing per-link state
  (downloads used, Run again status, label) are rendered per request outside the cached fragment.
  Validity (`ShareLinkGuard`) always runs before the cache lookup. The cache is invalidated by
  `RunListener.onDeleted`, by `SaveableListener` on the run (description changes), and by
  controller-wide section changes.
- **Rationale**: Links with the same sections see the same build content, so sharing their cache
  entries is safe. Per-link fields stay outside the cached fragment, so they never leak.
- **Alternatives considered**: An HTTP cache (`Cache-Control: public`) was rejected because it
  would serve content after revocation (US2-2). Holder responses send `Cache-Control: no-store`.

## R13. Related builds traversal (FR-023–FR-028)

- **Decision**: **`RelatedBuildResolver`** does a breadth-first walk from the shared build:
  - Upstream: `Cause.UpstreamCause` objects on the run (including nested `upstreamCauses`),
    resolved with `getUpstreamRun()`.
  - Downstream: for each job that is a downstream project in the dependency graph
    (`AbstractProject.getDownstreamProjects()` where available), plus a scan of the last
    *N* builds (default 50) of jobs that are already related, looking for `UpstreamCause`s that
    name a build in the set. This covers Pipeline `build` steps, which do not use the dependency
    graph.
  - Depth ≤ 10 each way, ≤ 100 builds total, visited set prevents cycles (FR-028), all
    configurable by system properties.
  - Every candidate is filtered by `SharingPolicy` (FR-026) and by the **sharer's read
    permission**. The sharer's `Authentication` comes from `User.getById(sharerId, false).impersonate2()`.
    If that throws `UsernameNotFoundException`, or the user is missing, only builds in the shared
    build's own job are kept (FR-027).
  - `related/<job full name>/<number>/` is answered by computing the set and checking membership.
    Anything else is a 404 with the same body as an unknown id, so it reveals nothing (FR-025). Job
    names are URL-decoded once, and segments of `.`, `..` or containing `\` are rejected.
- **Rationale**: Deriving membership from a fresh walk (rather than trusting the URL) is what
  makes hand-edited addresses safe. Bounded scans protect the controller.
- **Alternatives considered**: Persisting the related set at link creation was rejected because
  FR-023 needs downstream builds started later.

## R14. Run again (FR-034–FR-041)

- **Decision**: `ShareLinkView.doRerun` is `@POST` (`@RequirePOST`). Checks, in order: guard;
  Re-run enabled; job is `ParameterizedJobMixIn.ParameterizedJob` and `isBuildable()`; origin check
  (`Sec-Fetch-Site` must be `same-origin` or absent **and** `Origin`, when present, must equal the
  link's origin. Otherwise 403); no build from this link is still queued or running; daily count <
  `rerunDailyLimit` (default 10). Parameters: start from the shared build's `ParametersAction`.
  Only `StringParameterValue` (length ≤ 1000, configurable) and `ChoiceParameterDefinition`
  (`getChoices().contains(value)`) can be replaced. Every other value is copied unchanged.
  The build is queued with
  `ParameterizedJobMixIn.scheduleBuild2(job, 0, new CauseAction(new ShareLinkCause(label, sharerId)), new ParametersAction(...))`
  inside `ACL.as2(ACL.SYSTEM2)`, only to perform the enqueue. The build then runs with whatever
  `QueueItemAuthenticator` the controller configures, as for any queued build (FR-037).
  `ShareLinkCause` extends `Cause`, renders "Started through shared link '<label>' (created by <user>)",
  and stores the link ref (not the id).
  `rerunStatus` returns `{queueId, number, result, building}` only for queue ids/build numbers
  recorded on this link (FR-040). Password values (`PasswordParameterValue` and any
  `ParameterValue.isSensitive()`) are never rendered, and secret definitions are hidden from the form
  (FR-036).
  `ShareLinkCrumbExclusion` (a `CrumbExclusion`) excludes only `/share/<id>/rerun`.
- **Rationale**: The id is the credential, so the crumb is not needed. The origin check stops
  cross-site form posts (FR-039). Queuing with the system identity but running with the configured
  authenticator is the same pattern core uses for timer-triggered builds.
- **Alternatives considered**: Queuing as the sharer was rejected (breaks G4, and can be elevated
  rights the holder should not have through string parameters).

## R15. Webhook delivery and SSRF protection (FR-043–FR-047)

- **Decision**: `ChatWebhookDeliveryChannel` uses `ProxyConfiguration.newHttpClientBuilder()`
  with `followRedirects(Redirect.NEVER)` and a 30 s timeout. Redirects are followed manually
  (≤ 5 hops). Before **each** hop, `WebhookDestinationValidator` checks that the scheme is `https`,
  resolves all addresses with `InetAddress.getAllByName`, and rejects any address that is
  loopback, any-local, link-local, site-local (RFC 1918), CGNAT `100.64/10`, unique-local
  `fc00::/7`, multicast, or IPv4-mapped versions of these. A host on the administrator
  **allow-list** (`ShareLinksConfiguration.webhookHostAllowList`, exact host match) skips the
  internal-address check but still needs HTTPS.
  To close the DNS-rebinding gap: when the controller has **no proxy** for the host, the request
  is sent to the validated IP literal with the original `Host` header and SNI set through
  `SSLParameters.setServerNames`. When a proxy is configured, the proxy does the resolution (the
  administrator's trust boundary), and validation is by hostname only.
  Payloads: Slack/Mattermost (`text` + `blocks`), Teams (Adaptive Card in `attachments`), Google
  Chat (`cardsV2`). The format is detected from the host, with a manual override in the dialog.
  Send test returns `{status, body}`, where body is decoded as UTF-8, has control characters
  stripped, is truncated to 2048 bytes and is shown with `textContent` (FR-045).
  Retries (FR-047): `ShareLinkDeliveryQueue` uses `jenkins.util.Timer.get()` to schedule attempts at
  +1, +5 and +15 minutes. Delivery state is persisted on the `ShareLink`, so pending deliveries are
  rescheduled after a restart. "Send when finished" is triggered by `RunListener.onFinalized`
  (all results, including ABORTED). It is sent once (an `attempted` flag guards against repeats).
- **Rationale**: Validating every hop and pinning the connection to the validated address is the
  standard SSRF defence. The allow-list covers on-premises Mattermost (spec Assumptions).
- **Alternatives considered**: Following redirects automatically with `Redirect.NORMAL` was rejected
  (no per-hop check). Blocking by hostname patterns only was rejected (DNS can point anywhere).

## R16. Recent webhook destinations (FR-046)

- **Decision**: A `UserProperty`, **`ShareLinkRecentDestinations`**, stores up to 5 `Secret` URLs. It is not
  shown on the user configuration page (its descriptor has no config view and
  `isEnabled() == false` for the form). It is only read by `ShareAction.doRecentDestinations`,
  which returns the current user's own list. Delivery records on a link store the URL as `Secret`.
  Link lists and JSON show only the channel type and the host's first label masked
  (e.g. `hooks.slack.com/…`), and the same goes for logs.
- **Rationale**: Per-user storage keeps the list private. `Secret` gives encryption at rest.

## R17. Permission `Run/Share` (FR-054)

- **Decision**: `Run.SHARE = new Permission(Run.PERMISSIONS, "Share", Messages._Run_SharePermission_Description(), Item.READ, PermissionScope.RUN)`.
  It is implied by `Item.READ`, as FR-054 requires. Matrix-auth shows it automatically as a new
  column, and folder-auth/role-strategy pick it up through `PermissionGroup`. Section limits
  (FR-005) are checked at creation: Re-run needs `job.hasPermission2(sharer, Item.BUILD)`, and
  Artifacts needs `run.hasPermission2(sharer, Run.ARTIFACTS)`.
  Management checks: revoke/extend/copy URL are allowed to the sharer (extend also needs
  `Run.SHARE`), anyone with `Item.CONFIGURE` on the job, or `Jenkins.ADMINISTER`.
  "See links on build page" needs `Run.SHARE`.
- **Rationale**: This follows the existing `Run.ARTIFACTS` pattern. Making Item.READ the implying
  permission is what the spec asks for.

## R18. Administrator settings, management page and system property

- **Decision**: **`ShareLinksConfiguration`** (`GlobalConfiguration`, `@Symbol("shareLinks")`, so it
  is JCasC-compatible) holds: `enabled`, `maxLifetimeDays` (1–180, default 30), `disabledSections`
  (EnumSet), `webhookHostAllowList`, `rerunDailyLimit` (default 10), `rerunStringMaxLength`
  (default 1000). The system property `jenkins.share.ShareLinks.enabled` (read via
  `SystemProperties.getBoolean`) overrides `enabled` when set (FR-057). The UI shows the field as
  read-only with a note when the property is set.
  When `maxLifetimeDays` is lowered, `ShareLinkStore.clampExpiries(now + max)` runs synchronously
  in the `configure()` call (FR-022).
  **`ShareLinksManagementLink`** (`ManagementLink`, category SECURITY, `Jenkins.ADMINISTER`) at
  `/manage/shareLinks/` shows the configuration form and the controller-wide list (filters job /
  sharer / expiry window, bulk revoke via the existing row-selection controller,
  `lib/layout/rowSelectionController.jelly`).
- **Rationale**: These are the standard core patterns for global settings and admin pages.

## R19. UI entry points

- **Decision**:
  - **Share** on the build: `ShareAction` (`Action`) added to every `Run` by
    `ShareActionFactory extends TransientActionFactory<Run>`. It appears in the sidebar and the "⋯"
    overflow menu, as other run actions do (`jenkins.model.menu`). Visible when `ShareLinksConfiguration.isEnabled()`,
    `SharingPolicy` allows it, and `Run.SHARE` is held (FR-001). Its page lists the build's live links
    (FR-048). The **Share** dialog is the existing `dialog` component (`src/main/js/components/dialogs`)
    loaded from `ShareAction/dialog.jelly`.
  - **Shared links** tab on the job: `jenkins.share.JobShareLinksTab extends jenkins.model.Tab`,
    contributed by a `TransientActionFactory<Job>` like `jenkins.job.OverviewTabFactory`. It is
    visible with `Item.CONFIGURE` (FR-049).
  - **Management**: R18.
- **Rationale**: These reuse the run/job tab, overflow menu and dialog infrastructure that is
  already in this branch.

## R20. REST and CLI (FR-006)

- **Decision**: REST is `POST <run>/share/create` (JSON or form body) on `ShareAction`,
  `@RequirePOST`. It goes through the normal crumb/API-token rules (no exclusion). Management
  endpoints are `POST <run>/share/link/<ref>/{revoke,extend,shareAgain}` and
  `POST /manage/shareLinks/revoke` (bulk, `refs` array). The CLI command is
  `hudson.cli` style: `jenkins.share.CreateShareLinkCommand extends CLICommand`, named
  `create-share-link`, args4j `JOB BUILD --label --sections --days --download-limit --notify-email --notify-webhook`.
  It calls the same `ShareLinkService.create(...)` as the dialog and REST.
- **Rationale**: A single service method keeps the rules identical across dialog, REST and CLI
  (US8-3).

## R21. Audit, metrics, logging (FR-058–FR-060)

- **Decision**: Extension point **`jenkins.share.ShareLinkListener`** (`ExtensionPoint`, notified
  through `jenkins.util.Listeners.notify`) with `onCreated`, `onExtended`, `onRevoked`,
  `onSettingsChanged`, `onDelivered`, `onViewed`, `onDownloaded`. Events carry the ref, never the
  id. Core's own `LoggingShareLinkListener` logs INFO for management events and FINE for
  views/downloads/unknown ids (logger `jenkins.share`). Usage stats are collected by
  **`jenkins.telemetry.impl.ShareLinksTelemetry extends Telemetry`** (weekly counts of
  created links, sections histogram, delivery type histogram, share of links viewed ≥ 1). It is
  active only while `UsageStatistics.isEnabled()`, and has a start/end date window, as other
  telemetry trials have. It sends no ids, labels, URLs or names (FR-060).

## R22. Localisation (FR-061)

- **Decision**: All strings go through `Messages.properties` (Java) and Jelly `.properties`. The
  release ships translations for **de, es, fr, ja, pt_BR, zh_CN, zh_TW, it** (the 8 largest
  existing translation sets in core). Other locales follow the normal Crowdin flow.

## R23. Console refresh for running builds (FR-015)

- **Decision**: Reuse `AnnotatedLargeText.doProgressiveHtml` semantics, exposed as
  `share/<id>/console/progressiveHtml`. A small holder-page script polls every 5 s with the
  `start` offset and stops when the response header `X-More-Data` is absent. A finished build page
  renders statically and includes no polling script.
- **Rationale**: This is the same protocol the build console already uses, minus the session.
