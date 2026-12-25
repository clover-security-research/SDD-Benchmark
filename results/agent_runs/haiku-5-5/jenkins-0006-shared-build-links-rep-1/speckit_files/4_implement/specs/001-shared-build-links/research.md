# Research: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Every NEEDS CLARIFICATION from the plan's Technical Context is resolved below. Where a decision depends on an API that was checked by reading `core/` in this checkout, the path is given. Where it depends on behaviour that can only be confirmed while writing the code, that is marked **verify during implementation**.

## Repository facts used

- Build: Maven, parent `org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02`; project version `${revision}${changelist}` = `2.591-SNAPSHOT` (`pom.xml`). Java 21 or 25 (`CONTRIBUTING.md`). Maven wrapper is not present at the root; use `mvn`.
- Front-end: `package.json` (`yarn`, webpack, Vitest `npm test`, ESLint, Prettier, Stylelint); sources in `src/main/js`, `src/main/scss`.
- Quality gates in `pom.xml`: Spotless (`spotless.check.skip`), SpotBugs (`spotbugs.effort=Max`, `threshold=Medium`).
- Present in `core/`: `hudson/model/UnprotectedRootAction.java`, `hudson/model/RootAction.java`, `jenkins/security/ResourceDomainRootAction.java` (resource-root URL), `jenkins/security/ApiCrumbExclusion.java` and `hudson/security/csrf/CrumbExclusion.java` (CSRF exemptions), `hudson/security/Permission.java` (constructor with `impliedBy`), `hudson/model/Run.java` (`PERMISSIONS` group, `keepLog(boolean)`), `hudson/model/Cause.java` (`UpstreamCause`), `hudson/model/CauseAction.java`, `hudson/model/ParametersAction.java`, `hudson/model/ParameterDefinition.java`, `hudson/model/AsyncPeriodicWork.java`, `jenkins/util/Timer.java`, `hudson/ProxyConfiguration.java` (`createProxy()`), `hudson/model/UsageStatistics.java`, `jenkins/install/InstallUtil.java`, `jenkins/model/ArtifactManagerFactory.java`, `hudson/console/ConsoleNote.java`, `jenkins/model/RunAction2.java`.
- **Not in `core/`**: `hudson/tasks/Mailer` (it is in the Mailer plugin). This drives decision R-5.

## R-1: Target release line

- **Decision**: Plan for the first release after the repository's current version (2.591-SNAPSHOT). Do not target the PRD's weekly 2.545 / LTS 2.552 named in the spec, because those are already behind this checkout.
- **Rationale**: The checkout is the actual code base; a release train already past its target cannot receive new features.
- **Alternatives considered**: Back-port to 2.545/2.552 (no: the code has moved on, and the PRD milestones are not part of the spec).
- **Action**: Product owner to confirm the release number. Recorded as an open item; does not block design.

## R-2: Holder surface and authorization

- **Decision**: Register one `UnprotectedRootAction` (`urlName = "share"`) in `jenkins.sharedlink.SharedLinkRootAction`. It is the only entry point for holders. `getDynamic(id)` resolves the id through `SharedLinkService` and returns a link-scoped `SharedLinkPage` object, or a "no longer available" / "not found" response. No object reachable from this action delegates to a `Job`, `Run` or `Jenkins` object for holders. Every holder request goes through `SharedLinkService.resolveForHolder(id)`, which checks: link exists, not revoked, not expired, feature on, job sharing not disabled, and for related/rerun paths the requested build is in the link's scope.
- **Rationale**: `UnprotectedRootAction` bypasses ACL checks for its URL space, so the fence has to live in one place (FR-043, FR-045, FR-046, SC-005). The root action is the same pattern used by core for unauthenticated endpoints.
- **Alternatives considered**: Anonymous read on the controller (the workaround this replaces, rejected by the spec). A new Stapler root with a per-request ACL impersonation (more moving parts, no security gain). A servlet filter (would sit outside Stapler's object routing and duplicate it).
- **Verify during implementation**: that `UnprotectedRootAction` requests do not pass through `CrumbFilter` for GET (they do not need to) and that `ResourceDomainRootAction` is not reused for holder pages (its purpose is resource downloads on a separate domain).

## R-3: Link identifier

- **Decision**: 32 bytes from `java.security.SecureRandom`, encoded as base64url without padding (43 characters). Stored in clear in the link record so the index can look it up.
- **Rationale**: FR-007 asks for at least 256 bits of randomness encoded as a URL path segment. Base64url is URL-safe without percent-encoding.
- **Alternatives considered**: UUID v4 (122 random bits, fails FR-007). Storing only a hash of the id (stronger at rest, but the id must be re-derivable for the sharer's list view and for copying the URL; the controller's own disk is already trusted, so storing it in clear matches how other Jenkins tokens are stored in `jenkins.security`).

## R-4: Persistence and lookup

- **Decision**: One XML file per build, `<build root>/shared-links.xml`, written with `XmlFile` (the pattern used for other per-build metadata). It holds that build's `SharedLink` and `SharedLinkDelivery` records. A controller-wide in-memory index `ConcurrentMap<String linkId, String buildRef>` maps each live link id to its build, built at startup by scanning builds that have a file, and updated on every create, revoke, expiry sweep, and build or job change.
- **Rationale**: Per-build files make the spec's lifecycle rules automatic: deleting a build deletes its links (FR-052) and the file goes with it. The index keeps holder lookups O(1) (SC-008) without a database. Jenkins has no database; per-build XML is the established storage.
- **Alternatives considered**: One global `shared-links.xml` (needs explicit delete hooks and a large rewrite on every change). Scan every build on each holder request (too slow; rejected). A separate SQL or embedded database (adds a new dependency to core; rejected).
- **Index rebuild on startup**: **verify during implementation** the cost on a controller with many builds. If it exceeds a few seconds, build the index lazily per job in the background and mark unknown ids as "not found" only after the job scan has completed. The spec's unknown-id response must not reveal whether an id has existed (acceptance scenario 5), so unknown ids must still return "not found" while the index is warming.
- **Build reference**: The index stores `Run.getExternalizableId()`-style references and resolves them at lookup. Renames are handled by re-indexing the affected job from `ItemListener.onRenamed` / location-change events (R-19).

## R-5: Email delivery and the Mailer dependency

- **Decision**: Core defines the ExtensionPoint `jenkins.sharedlink.SharedLinkDeliveryChannel` (send, test-send, and the form for the destination). Core ships the four chat-webhook channels (R-6). The email channel is an implementation of the same ExtensionPoint that uses the Mailer's SMTP settings and is provided by the Mailer plugin, so it only appears when the Mailer is installed (FR-031). Core does not duplicate SMTP.
- **Rationale**: `hudson/tasks/Mailer` is not in `core/` (checked), so core cannot read the Mailer's settings directly without a reflective or classpath dependency. An ExtensionPoint keeps core independent of the plugin and gives the "when installed" behaviour for free.
- **Alternatives considered**: Reflection into the Mailer plugin from core (fragile across plugin versions, rejected). Core SMTP configuration (duplicates the Mailer, and the spec says to reuse the existing settings, rejected).
- **Action**: Confirm with the product owner that the email channel lands in the Mailer plugin in the same release. Until then the email option is hidden and the rest of the feature is complete. This is an open item, not a blocker.

## R-6: Chat webhooks

- **Decision**: Use `java.net.http.HttpClient` with `Redirect.NORMAL`, a 30-second request timeout (FR-034), and the proxy from `Jenkins.get().proxy` through `ProxyConfiguration.createProxy()`. Payload shapes per service are in [contracts/delivery-payloads.md](./contracts/delivery-payloads.md). The "Send test" action returns the exact HTTP status and body (FR-033) without parsing or trimming them.
- **Rationale**: JDK client is already available to core; it supports redirects and per-request timeouts without a new dependency. Using `ProxyConfiguration` keeps the controller's proxy rules.
- **Alternatives considered**: Apache HttpClient or OkHttp (new dependency, rejected). Plugin-per-service (the spec asks for four services in core, and the team wants one code path).
- **Verify during implementation**: the current Teams and Google Chat incoming-webhook payload schemas, since those services change formats; the contract lists the minimum fields and the test suite pins them.

## R-7: Recent webhook list per sharer

- **Decision**: A `UserProperty` (`jenkins.sharedlink.SharedLinkUserProperty`) on each user, holding the five most recent webhook URLs. It is written only when the user sends to a webhook and is rendered only on that user's own configuration page (which only that user and administrators can see). Holder identity is never stored (spec Assumptions).
- **Rationale**: User properties are the existing per-user store and already follow the user's privacy rules.
- **Alternatives considered**: A global list (violates "visible only to that sharer", FR-035). A cookie (lost across browsers, not private from the controller's own admins).

## R-8: Retries, send-when-finished, and housekeeping

- **Decision**: One `AsyncPeriodicWork` (`SharedLinkRetryWork`, period 1 minute). It sends every delivery whose `nextAttemptAt` has passed. Attempt 1 is made at once. A failed attempt schedules the next at 1, 5 and 15 minutes after the first attempt (FR-037), then stops and leaves the failure visible on the link list. Expiry sweep runs in the same work. "Send when finished" deliveries are held in state `WAITING_FOR_FINISH` and released from `RunListener.onCompleted`, which covers aborts (FR-036).
- **Rationale**: A persisted due-time survives restarts (`Timer` tasks would not). One periodic work item keeps the number of scheduled tasks small on busy controllers.
- **Alternatives considered**: Per-delivery `Timer` tasks (lost on restart, rejected). Retrying immediately (ignores the spec's schedule).
- **Verify during implementation**: the `RunListener` method that fires for aborted builds (`onCompleted` vs `onFinalized`) so that aborted runs deliver once.

## R-9: Download accounting

- **Decision**: Admission and reservation: a new transfer of a file is admitted when `used + reserved < cap` (or the cap is unlimited), and then holds one reservation. The reservation is released when the transfer completes (then `used` is incremented once) or when the transfer is abandoned (no completion and no resume within 10 minutes). A resumed request (`Range` header whose start equals the transfer's next offset, same file, same link, same `ETag`/`Last-Modified`) reuses the existing reservation and is never charged again. A file counts as delivered when the bytes written equal the file length and the response finished without an I/O error.
- **Rationale**: Reserving at admission is the only way to keep the cap exact under concurrency (SC-007, edge case: two holders at once). Keeping the reservation across a disconnect for a short lease is what makes resume free (FR-023, SC-006).
- **Trade-off**: With cap = 1, an abandoned transfer blocks other downloads of the same link for up to 10 minutes. This is the reading the spec's edge case allows ("the cap is reached while transfers are in progress, new downloads are refused"), and it is documented in the user help text.
- **Alternatives considered**: Count on completion only (lets concurrent transfers overshoot the cap, violates SC-007). Count per request (violates FR-023 for resumes).
- **Verify during implementation**: whether Stapler's `serveFile` and `ArtifactManager` support single-range `Range` requests in this version. If not, `SharedLinkDownloads` parses one `bytes=` range itself and streams from `ArtifactManager` with `206`.

## R-10: Console and test pages

- **Decision**: Console uses `Run.getLogText()` with the same annotations and masking as the build page (`hudson/console/ConsoleNote.java`), streamed through the existing progressive-text mechanism with the link's own URL. Plain-text download uses `writeLogTo`. The running-build refresh is 5 seconds (FR-015) from `src/main/js/sharedlink`. Test results use the build's existing `AbstractTestResultAction`; per-case pages are rendered only for cases of the shared build.
- **Rationale**: Reusing the build page's console pipeline is what FR-013 requires, and it avoids a second masking implementation (a common source of leaks).
- **Large logs**: The HTML page streams the first chunk and links to the plain-text download for the rest; the controller is not asked to render the whole log in one response (edge case: very large console).
- **Verify during implementation**: whether any console annotator emits links to other build or job pages. Such links must be rewritten or dropped on holder pages so that no link leaves the link's scope (FR-012).

## R-11: Related builds

- **Decision**: Compute the upstream chain recursively from `Cause.UpstreamCause` on each view, and the downstream builds from the build's downstream relation, at page-view time (FR-019). Related pages use the URL `/share/<id>/related/<jobFullName>/<number>/` and are served by `SharedLinkPage` with the same link.
- **Rationale**: The spec says these are read when viewed, not stored (Key Entities). Recomputing is cheap compared with storing a moving graph.
- **Alternatives considered**: Store the graph on the link (stale as soon as a downstream starts, violates FR-019).

## R-12: Re-run

- **Decision**: A holder POST to `/share/<id>/rerun` builds the new parameter set from the shared build's `ParametersAction`, applies the holder's edits to string and choice parameters only (FR-027), attaches a `SharedLinkCause` (text in FR-028), and queues the job with `Queue.schedule2` under `ACL.SYSTEM2`, the same authority used by builds triggered from configuration (FR-030). Only the shared build's job can be targeted. The page then polls the new build's number and status (FR-029).
- **Rationale**: The spec fixes the authority as "the controller's normal queued-build authorization", and `ACL.SYSTEM2` is what timer- and SCM-triggered builds use. Acting as the sharer would fail once the sharer loses rights (spec edge case), so that is rejected.
- **CSRF (FR-048)**: `SharedLinkCrumbExclusion` (a `CrumbExclusion`) exempts only the exact path `/share/<id>/rerun` POST, and only when the request carries a form token that is an HMAC of the link id under the controller's secret, and whose `Origin` (if present) matches the controller root. Holders get the token embedded in the Run again form. Other `/share` POSTs are not exempt.
- **Alternatives considered**: Exempting the whole `/share` tree (too broad). Running as the sharer (see above).

## R-13: Permissions

- **Decision**: `Run.SHARE = new Permission(Run.PERMISSIONS, "Share", …, Item.READ, PermissionScope.RUN)` in `jenkins.sharedlink.SharedLinkPermissions`, so the existing Job/Read grants it (FR-053). It appears in the matrix and folder strategies and can be unchecked by administrators.
- **Rationale**: The `Permission` constructor with `impliedBy` (`hudson/security/Permission.java`) gives the spec's behaviour with no new strategy code.
- **Job owner rights** (revoke any link, turn sharing off) use `Item.CONFIGURE` on the job or the folder, as in FR-041 and FR-054.

## R-14: Sharing switches (job, folder, controller)

- **Decision**: `SharedLinkJobProperty` (a `JobProperty`) and `SharedLinkFolderProperty` (an `AbstractFolderProperty`) store "sharing disabled". The effective state walks from the job up through its folders. The controller switch and the per-section switches live in `SharedLinkConfiguration` (a `GlobalConfiguration`), with the maximum lifetime (1–180 days, default 30).
- **Default state**: On for new installs and off for upgraded controllers (FR-056). **Verify during implementation** with `jenkins/install/InstallUtil.java` which signal distinguishes a new install from an upgrade.

## R-15: Kept builds and the maximum lifetime

- **Decision**: A link on a build with `Run.isKeepLog()` true gets no expiry (FR-050). `Run.keepLog(boolean)` (`hudson/model/Run.java`) calls `SharedLinkService.onKeepLogChanged(run)`: unmarking sets expiry to the unmark day plus the maximum (FR-051); marking clears it. Deleting the build deletes the links (FR-052).
- **Rationale**: Calling the service from the one method that changes the mark gives an exact day-of-unmark rule. A periodic sweep would only approximate it.
- **Open item** (already recorded in the spec's Assumptions): the product owner confirms that kept builds are exempt from the maximum lifetime.

## R-16: Renames, moves, deletions

- **Decision**: Deleting a build removes its file and its index entries (`RunListener.onDeleted`). Deleting a job removes all its builds' entries (`ItemListener.onDeleted`). Renaming or moving a job re-indexes its builds (`ItemListener.onRenamed` / location changed) so the index refers to the new location while the link id and build stay the same (FR-052, edge case).
- **Verify during implementation**: that `ItemListener` exposes the move event used for folder moves in this version.

## R-17: Auditing, plugin events, usage statistics

- **Decision**: Create, extend, revoke, delivery and related-state changes are logged at `INFO` with the link id, job, build, sharer, and sections; revocation also logs the revoker (FR-058). Views and downloads are logged at `FINE` (FR-059). `SharedLinkListener` (ExtensionPoint) receives the same events (FR-060). `SharedLinkUsage` contributes the weekly numbers to `hudson/model/UsageStatistics.java` (FR-061).
- **Log hygiene**: Logs use only the link id, never the holder's address or the webhook URL's secret path beyond its host (webhook URLs are themselves secrets in Slack, Teams and Google Chat).

## R-18: Caching

- **Decision**: No page cache in this release.
- **Rationale**: SC-002 (under 5 seconds for a finished build with a typical console) is expected to be met by streaming. The spec allows a cache as a delivery detail, but adding it now adds an invalidation problem for revocation (SC-004: no content from a revoked link). Reconsider only if the measured SC-002 fails.

## R-19: JSON form and polling load

- **Decision**: The JSON form returns status, sections and the console tail only (never the full console), with `Cache-Control: no-store`. It is not rate-limited (the spec sets no per-link limit). SC-008 is verified by a load test in `test/`.

## R-20: Localisation

- **Decision**: Holder-facing strings are added to `jenkins/sharedlink/Messages.properties` through the normal `Localizer` mechanism; translations follow the existing `translation-tool.pl` flow. The first-release language list is confirmed by Docs (spec Assumptions); the design does not fix it.

## Open items for the product owner (do not block design)

1. Release number (R-1).
2. Email channel delivered from the Mailer plugin in the same release (R-5).
3. Kept builds exempt from the maximum lifetime (R-15, already in spec Assumptions).
4. First-release language list (R-20).
