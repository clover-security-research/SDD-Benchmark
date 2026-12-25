# Research: Shared Build Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each entry gives the decision, the reason, and the alternatives considered. The repository was checked directly, so references below are to Jenkins core at `2.591-SNAPSHOT`. The PRD that the spec cites (its section 7 holds the proposed design) is not in the repository, so the decisions are based on the spec and on the code.

## Repository facts that drive the decisions

- Version `2.591-SNAPSHOT` (`pom.xml`). The spec's targets (default-on for new installs in 2.545, LTS 2.552) are lower than this.
- No byte-range handling for artifacts in `core/` or `war/`: no `Range` header code was found.
- Mailer is not in core (no `hudson.tasks.Mailer`, and no `javax.mail` or `jakarta.mail` dependency).
- No audit API in core.
- No folder API in core: `AbstractFolderProperty` was not found; folders come from a plugin.
- Core has `ResourceDomainConfiguration` (second domain), `ResourceDomainRootAction`, `ProxyConfiguration.open(URL)`, `Secret`, `XmlFile`, `jenkins.util.Timer`, `SystemProperties`, Guava `CacheBuilder` (used in `hudson/model/Queue.java`), `UnprotectedRootAction` (used by `WhoAmI`, `CLIAction`, `HealthCheckAction`), `TransientBuildActionFactory`, `TransientActionFactory`, `JobProperty`, `GlobalConfiguration`, `ManagementLink`, `RunListener` (`onCompleted`, `onStarted`, `onDeleted`), `ItemListener` (`onDeleted`, `onRenamed`, `onLocationChanged`).
- `Run.isKeepLog()` exists. `Run` has no upstream or downstream index. `AbstractBuild.getDownstreamBuilds` covers freestyle projects only.
- `Permission` has constructors taking an `impliedBy` permission. `Run.PERMISSIONS` is the permission group for run permissions.
- `ParameterizedJobMixIn.scheduleBuild2` and `ParametersAction` exist. `ParameterDefinition` subclasses are `String`, `Choice`, `Boolean`, and `Password`.
- `ArtifactManager.root()` returns a `VirtualFile`.
- `InstallUtil` has `NEW_INSTALL_VERSION` and `getLastExecVersion()`.
- Localised messages live in `Messages_<lang>.properties`: 31 locales exist for `hudson/model`.
- `.specify/memory/constitution.md` is the unfilled template.

---

## R-1: Package and extension points

**Decision**: A new `jenkins.share` package with subpackages `delivery` and `audit`. Holder pages come from `ShareLinkRootAction` (an `UnprotectedRootAction`). Build and job pages use `TransientBuildActionFactory` and `TransientActionFactory<Job>`. Settings use `GlobalConfiguration`, admin list uses `ManagementLink`, job flag uses `JobProperty`, CLI uses `CLICommand`. Email and audit are extension points (`ShareEmailSender`, `ShareLinkAuditListener`).

**Rationale**: Each of these is an existing core extension point used for the same purpose elsewhere. Holder pages must work on a stock controller with no plugin, so they belong in core.

**Alternatives considered**:
- A plugin: rejected, because the spec makes the feature part of core (release 2.545, `-Djenkins.share.ShareLinks.enabled`) and needs core hooks such as `Run.SHARE` and `RunListener`.
- Serving pages from `Run` `doDynamic` (no root action): rejected, because `/share/` must be reachable without a session and outside `/job/`.

## R-2: Storage

**Decision**:
- Per-build links in `<build dir>/shared-links.xml` via `XmlFile`. Deletion of the build removes them with the directory, and `RunListener.onDeleted` removes the index entries.
- Controller index in `$JENKINS_HOME/shared-links/index.xml`: identifier to job full name and build number. Loaded at startup, updated under a lock, and rebuilt from build directories if missing.
- Controller settings and folder flags in `$JENKINS_HOME/shared-links/settings.xml`, written by `ShareLinksConfiguration`.
- Relations index in `$JENKINS_HOME/shared-links/relations.xml` (see R-6).
- Writes use `XmlFile`, which writes atomically.

**Rationale**: `XmlFile` is how core persists build and job metadata today. Per-build files keep deletion and retention in step with the build. The index makes lookup by identifier O(1) and lets unknown identifiers return "not found" without scanning.

**Alternatives considered**:
- Only per-build files, scanning on lookup: rejected. `/share/<id>/` would scan every build, which fails SC-007 on large controllers.
- A database: rejected. Core has no database layer.

## R-3: Permission Run/Share

**Decision**: Add `Run.SHARE` to `Run.PERMISSIONS`, implied by `Item.READ`, enabled by default and removable by administrators through the matrix. `Run.SHARE` gates creating, listing and revoking one's own links on a build. Job owners check `Item.CONFIGURE` on the job, and administrators check `Jenkins.ADMINISTER`.

**Rationale**: The spec defines Run/Share as implied by Job/Read, and says administrators can remove the implication. `impliedBy` provides this directly.

**Alternatives considered**:
- Reuse `Run.UPDATE`: rejected. It would grant keep-forever and description edits along with sharing.
- Reuse `Item.READ` only: rejected. The spec needs a separate permission that administrators can remove.

## R-4: Holder access and routing

**Decision**: `ShareLinkRootAction` implements `UnprotectedRootAction` with URL name `share`. It dispatches requests manually:
- `/share/<id>/` is the page.
- `/share/<id>/api/json` is the JSON form (FR-008).
- `/share/<id>/related/<job full name>/<number>/` is a related build page (FR-010). The job full name and number are checked against the link's relations before anything is shown.
- `/share/<id>/artifact/<relative path>` is an artifact download, handled by `ShareDownloads`.
- `/share/<id>/rerun` is the Run again POST.

Every request first resolves `<id>` through the index, then loads the link, then checks: controller switch, sharing flag for the job and each ancestor folder, expiry, revocation, and the build's existence. Failures return "gone" (revoked, expired, feature off, sharing off) or "not found" (unknown identifier). The two are distinct as the spec requires, but unknown identifiers reveal nothing about whether a link existed (FR-037).

Holder responses carry `Referrer-Policy: no-referrer` (a console can contain URLs, and the identifier is a secret), `X-Robots-Tag: noindex`, and `Cache-Control: no-store` on running-build responses. The page sets a restrictive Content-Security-Policy and does not load Jenkins' main chrome.

**Rationale**: `UnprotectedRootAction` is how core serves public endpoints (`WhoAmI`, `HealthCheckAction`). Enforcing the link check on every path makes revocation take effect on the next request, which is what SC-003 measures.

**Alternatives considered**:
- Authenticating holders with a temporary session: rejected. The spec says holders have no identity (FR-040, Link Holder entity).
- Anonymous read on the job: rejected by FR-044.

## R-5: Artifacts, byte ranges and download counting

**Decision**:
- Artifact paths come from the build's archived list, read through `Run.getArtifactManager().root()` and `VirtualFile.child()`. Paths containing `..` or absolute paths are refused.
- Byte ranges: `ShareDownloads` parses `Range: bytes=a-b` and `bytes=a-`, returns 206 with `Content-Range`, and returns 416 for a range beyond the end or a malformed range (edge case in the spec). The file is streamed from the offset.
- The original file name is used in `Content-Disposition`.
- Counting (FR-016): A file counts once, when its last byte is delivered. A resumed request that continues the same file from the expected offset is part of the same download. The continuation is matched on (link, file path, next expected offset). Partial state is held in memory with a one-hour idle expiry.
- Limit (FR-017): a new download (a request that does not continue a partial) is refused when `downloadsUsed >= limit`. A download already in progress may finish.

**Rationale**: The spec's Assumption chooses FR-13 (a dropped connection costs no download) over §7.5 (count at each request's last byte). Counting on full delivery with continuation matching implements FR-13 without persisting per-request state.

**Accepted limitation**: a server restart loses partial state, so a download resumed after a restart counts again. The spec does not address this, so the decision is recorded here for review.

**Alternatives considered**:
- Persist partial state per byte range: rejected. It adds a write on every range request.
- Count at request start: rejected. It breaks FR-16 and SC-006.
- Rely on the servlet container for ranges: rejected. It would change artifact serving for every build (no existing range handling in core).

## R-6: Related builds

**Decision**:
- Upstream: walk `Cause.UpstreamCause` on the shared build and recursively on each upstream run (`getUpstreamRun()`), with a depth limit and cycle detection.
- Downstream: `ShareRelationIndex` listens to `RunListener.onStarted`. For each run with an `UpstreamCause`, it records an edge (upstream job, upstream number) to (downstream job, downstream number) in `relations.xml`. On first start after upgrade, a one-time background backfill scans existing builds.
- Related builds are determined when the page is opened (FR-013), by querying the index then.
- A related build is listed and reachable only if its job allows sharing (job flag and folder ancestors). Its page shows Summary, Console and Tests only. Related builds are not limited to the sharer's permissions, as the spec states. This is the point most in need of security review (see R-11).

**Rationale**: Pipeline builds have no downstream index in core; `AbstractBuild.getDownstreamBuilds` covers only freestyle projects. Recording edges when builds start keeps the page query fast and includes downstream builds scheduled after the link was created (US6, scenario 2).

**Alternatives considered**:
- Scanning all builds' causes on each page open: rejected. It is O(all builds) per request.
- Recording edges when the link is created: rejected by FR-013, and it would miss later downstream builds.

## R-7: Run again

**Decision**:
- The holder may change string and choice values only. Boolean values keep the shared build's values. Password and secret values are never shown and never editable (spec Assumptions).
- Server-side validation: the link is live and includes Re-run; the job exists, is not disabled, and is buildable; each changed choice is in `ChoiceParameterDefinition.getChoices()`, else the request is refused with the parameter's error. Unknown parameter names are refused.
- Queueing: `ParameterizedJobMixIn.scheduleBuild2` (through the job) with a `ParametersAction` and a `ShareLinkCause`. The cause text is "Started through shared link '<label>' (created by <sharer>)".
- Authorization: the queued build runs as `ACL.SYSTEM2` after the checks above pass. The sharer may be disabled or removed (FR-038), so the sharer's identity cannot be used, and the holder has no identity.
- Progress: after queueing, the holder's page polls the link's run-status JSON, which resolves the queue item to its build number and shows the result until the holder leaves (FR-021). The page is scoped to the same link.

**Rationale**: The spec says Run again uses "the controller's normal authorization for queued builds" and flags it for security review. The only identity that is always available is the system identity, so the decision is recorded rather than silently assumed.

**Alternatives considered**:
- Running as the sharer: rejected. Disabled or removed sharers would break links (FR-038).
- Running as anonymous: rejected. Anonymous does not have Item.BUILD on most controllers, so Run again would never work.

## R-8: Delivery

**Decision**:
- Chat (Slack, Microsoft Teams, Mattermost, Google Chat) through `ChatWebhookClient`. It builds the message per service and sends it with `ProxyConfiguration.open(url)`, so the controller's outbound proxy applies. Timeout 30 seconds. Redirects are followed, and the test result reports the final response (spec edge case). The result shown to the sharer is the status and body exactly as returned.
- Test send: `Send test` posts a sample message immediately (SC-010). Its result is shown in the dialog and is not stored.
- Email: `ShareEmailSender` is an extension point. Core provides no implementation. When none is installed, the Email option is disabled and the dialog says why (US5 scenario 6). Recipient addresses are stored only with the link and removed when the link is deleted (spec Assumptions).
- Retries: failed deliveries retry at 1, 5 and 15 minutes after the failure, on `jenkins.util.Timer`. Retry records persist, so schedules are rebuilt at startup. Failures appear on the build's link list (FR-026).
- Send when finished: `RunListener.onCompleted` posts pending deliveries for the build once, for any result including aborted (spec Assumptions).
- Webhook URL: stored as `Secret`. It is never shown to holders, never logged in full, and shown only to the sharer who entered it. The last five URLs per user are kept in a `UserProperty` (FR-024).

**Rationale**: Reusing `ProxyConfiguration.open` honours the outbound proxy dependency in the spec. Core has no mail stack, so email must be an extension point.

**Alternatives considered**:
- Adding a mail dependency to core: rejected (see plan Complexity Tracking).
- Storing the webhook in plain text: rejected. The spec calls it a credential.

## R-9: Settings, default and feature switch

**Decision**:
- `ShareLinksConfiguration` (a `GlobalConfiguration`) holds: enabled (boolean), maximum lifetime (1 to 180 days, default 30), and one switch each for Console, Tests, Artifacts, Related builds and Re-run (all on by default, FR-045).
- Default for enabled (FR-047): off on upgraded controllers, on for new installations of version 2.545 or later. "New installation" is determined from `InstallUtil` (`NEW_INSTALL_VERSION` and `getLastExecVersion()`). The version check compares against `Jenkins.VERSION`. On this repository (2.591) the rule gives "on" for new installations.
- Feature override: if `jenkins.share.ShareLinks.enabled` is set through `SystemProperties`, it overrides the stored setting. Otherwise the setting applies.
- Lowering the maximum: when saved, existing links whose expiry is later than creation plus the new maximum are shortened to that point, except links on kept builds (spec Assumptions). Expiry is also clamped at read time so that SC-004 holds even if a save fails.

**Rationale**: Upgrade versus new-install detection is already in core, and the feature override matches the PRD's flag.

**Alternatives considered**:
- Hard-coding enabled: rejected. FR-047 needs different defaults.
- Shortening only at read time: rejected. The spec's behaviour is a shortened stored expiry.

**Open point for the release owner**: the spec's version targets (2.545, LTS 2.552) are below this repository's version. The default rule above is implemented as written, and the owner must confirm the release that turns it on for new installations.

## R-10: Caching, live refresh and performance

**Decision**:
- Rendered pages and JSON of finished builds are cached for 10 minutes, shared across links to the same build (FR-048). The cache is a Guava `Cache` with `expireAfterWrite(10 min)`, `maximumWeight(64 MB)` and a weigher on content size (SC-007). Cache keys are the build and the section set. Running builds are never cached (FR-048).
- Per-link assembly (the link's own sections, label and expiry) is done per request, so it is cheap.
- Running build: the page refreshes the console every 5 seconds. Polling is client-side via a link-scoped console fragment endpoint. Polling stops when the build finishes (FR-007). Finished builds have no script.
- Console text: streamed through the existing large-text APIs, with `ConsoleNote` annotations removed, and HTML-escaped.

**Rationale**: Guava `CacheBuilder` is used in core already (`Queue`, `UserDetailsCache`). The weight limit makes SC-007's 64 MB bound enforceable.

**Alternatives considered**:
- Server-side push (websocket) for live console: rejected. The spec asks for a 5-second refresh, and polling is simpler and works behind proxies.

## R-11: Security review items, audit and logging

**Decision**:
- Audit: every sharing action (create, extend, share again, revoke, delivery, expiry, download-limit use) writes a line to the controller log (`jenkins.share` logger, INFO) with identifier, job, build, sharer and sections, and is passed to every `ShareLinkAuditListener` (see [contracts/audit-events.md](contracts/audit-events.md)). The full identifier is logged, as the spec requires. Deployers are told that logs contain link access keys (spec Assumptions).
- Items flagged for security review (open in the spec, not decided here):
  1. Related builds are reachable regardless of the sharer's permissions (spec Assumptions). Implemented as the spec says, with the job-sharing check and the three-section limit.
  2. Run again runs as the system identity (R-7).
  3. Full identifiers in logs (see above).
  4. Holder POST endpoints (Run again, the webhook test is sharer-only) cannot rely on a Jenkins crumb, because holders have no session. Mitigations: the identifier is the capability, Run again is limited to Re-run links, and cross-site `Sec-Fetch-Site` requests are refused.
- Sharer-only endpoints (create, extend, revoke, webhook test) are `@POST`, require the Jenkins crumb when the caller uses a session, and check `Run.SHARE` first.

**Rationale**: The spec leaves these questions open for review, so the plan makes the choices visible and gives the reviewer the decisions to confirm.

## R-12: Folder flag and job flag

**Decision**:
- Job: `ShareJobProperty` (a `JobProperty`) with the checkbox "Don't allow sharing builds of this job". It is set from the job configuration page (FR-036). Job owners (Item.CONFIGURE) can change it.
- Folder: core has no folder type, so the flag cannot be a folder property in core. The flag is stored in `settings.xml`, keyed by folder full name. It is edited on the folder's Shared links page, which is attached through a `TransientActionFactory` for folders. The exact hook must be verified against the folder plugin at implementation time.
- Sharing check: a link is live for sharing only if the build's job and every ancestor folder allow sharing (FR-034, FR-036).
- Rename and move: `ItemListener.onRenamed` and `onLocationChanged` update the stored job full names in the index, relations index and link records, so links keep working under the new name (FR-043).
- Deletion: `ItemListener.onDeleted` removes the job's links, index entries, and relation edges. A link to a missing build also returns "gone" (edge case), so a missed deletion fails closed.

**Rationale**: The folder type is provided by a plugin, which core cannot depend on, so the setting is kept controller-side and keyed by name.

**Alternatives considered**:
- A folder property in core: impossible, since core has no folder type.
- Keying links by a stable item id: rejected. Core items have no stable id for this purpose, so the update-on-rename path is used instead.

## R-13: Lifetime, keep-forever and validation rules

**Decision**:
- Lifetime choices: 1, 7, 14 or 30 days, or a custom date. The custom date must be after now and no later than the administrator's maximum counted from now (FR-002). A link's expiry is the requested time, clamped to the maximum.
- Keep-forever (FR-033): if `Run.isKeepLog()` is true, the link has no expiry. When the build is unmarked, the link's expiry is set to the unmark time plus the maximum. The unmark time is taken on the first request after the change, because `Run` exposes no keep-log change hook that core guarantees here (to verify at implementation).
- Label: required, 1 to 200 characters, trimmed. Shown on the page and in the cause text.
- Download limit: none (unlimited, the default), or 1, 3, 5 or 10 (FR-015).
- Section applicability (FR-046): Tests needs test results; Artifacts needs at least one archived file; Re-run needs a non-disabled, buildable job; Related builds needs at least one upstream or downstream build. Each section shows a one-line explanation.
- Extend (FR-005): only for live links. New expiry is no later than the maximum counted from today. Expired links use Share again.
- Share again: creates a new link with a new label and identifier. The original is unchanged.

**Rationale**: These come directly from the spec's requirements and assumptions. Recording them here makes the validation one table in `data-model.md`.

## R-14: CLI, programmatic API and translations

**Decision**:
- CLI: `CreateShareLinkCommand` (`CLICommand`) with `create-share-link JOB BUILD --label ... --sections console,artifacts --days 7`, using the same service method as the dialog, so rules and results match (FR-004).
- HTTP: `POST` to the build's share links endpoint with a JSON body that mirrors the dialog fields. Authentication is the normal Jenkins mechanism, with the crumb when a session is used (see R-11).
- Strings: English source in `jenkins/share/Messages.properties`, with the generated `Messages` class (the existing localizer pattern). Translations go through the existing translation workflow. The eight languages are provisional: the list from the documentation team is not in the repository, so the plan names the first eight locales already present in core (de, es, fr, it, ja, pt_BR, ru, zh_TW) and records them for confirmation. English is the fallback (FR-050).

**Rationale**: One service method behind all three entry points keeps the rules in one place. The translation mechanism is the one core already uses.

**Alternatives considered**:
- A separate API for each entry point: rejected, because the rules would diverge.

## Unresolved items after research

None block planning. These are open for review and recorded above:

1. Release owner: confirm the release that turns on default-on for new installations (R-9).
2. Folder page hook: confirm the `TransientActionFactory` for folders against the folder plugin (R-12).
3. Keep-forever change hook: confirm whether a keep-log change can be observed directly (R-13).
4. Security reviewers: Related builds reach, Run again identity, identifiers in logs, holder POST protection (R-11).
5. Translation list: confirm the eight languages (R-14).
