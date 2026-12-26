# Phase 0 Research: Shared Build Links

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Every open point was decided here and is recorded with its rationale. Items marked **REVIEW** are the ones a maintainer should look at before implementation starts.

Repository facts the decisions rest on (checked in this checkout, Jenkins core 2.591-SNAPSHOT):

- Unauthenticated endpoints are `hudson.model.UnprotectedRootAction` extensions (`jenkins.security.ResourceDomainRootAction`, `jenkins.health.HealthCheckAction`, …); `Jenkins#isSubjectToMandatoryReadPermissionCheck` exempts their URL names.
- The "separate address for user content" is the resource root URL (`jenkins.security.ResourceDomainConfiguration`). `jenkins.security.ResourceDomainFilter` rejects every path on that host except `/static-files/…` and a few icons.
- Core has no HTML parser, no cache library (Caffeine is a banned library-plugin dependency in `core/pom.xml`), no mail support and no test-result model; `mailer` and `junit` are plugins (present only as test-scope dependencies of `test/`). Folders are a plugin too; core only has `ItemGroup` and, in the test harness, `MockFolder`.
- Build and job pages have tabs (`jenkins.model.Tab`, `jenkins.run.*Tab`, `jenkins.job.OverviewTab`) contributed through `TransientActionFactory`; a `Tab` is also an `Action`.
- `Run.ARTIFACTS` is an optional permission whose check is guarded by `Functions.isArtifactsPermissionEnabled()`.
- Outbound HTTP goes through `hudson.ProxyConfiguration.newHttpClientBuilder()` / `newHttpRequestBuilder(URI)`.
- Tests: JUnit 5; integration tests in `test/` use `@WithJenkins` + `JenkinsRule` (445 classes), unit tests live in `core/src/test`. Front end: webpack entries under `src/main/js`, SCSS under `src/main/scss`, vitest.

---

## R1. Where the feature lives

- **Decision**: Jenkins core, new package `jenkins.sharing` (Java in `core/src/main/java/jenkins/sharing/`, views in `core/src/main/resources/jenkins/sharing/`), plus a `Run.SHARE` permission in `hudson.model.Run` and a one-line change to `ResourceDomainFilter`.
- **Rationale**: The spec requires a core permission in the Run group, a Share entry on every build page, a CLI command and a default for new installations. The user asked for the feature to be built in this repository.
- **Alternatives considered**: A plugin (cannot be built in this repository; cannot change `ResourceDomainFilter`). Classes in `hudson.model` (new code in core goes under `jenkins.*`).

## R2. How holder requests are served and confined (FR-008, FR-009, FR-010, SC-003)

- **Decision**: One `UnprotectedRootAction`, `SharedLinkRootAction`, URL name `share`. It implements a single `doDynamic` and routes the remaining path itself against a fixed route table (see [contracts/holder-http.md](./contracts/holder-http.md)). It never returns a `Run`, `Job` or any other model object to Stapler for further navigation. Every route goes through one entry point, `LinkAccess.resolve(id, route)`, which performs all FR-010 checks and the section check for that route and returns an immutable `LinkAccess` (link snapshot + build) or throws the 404/410 response. Handlers receive only that object. Model objects are read inside `ACL.as2(ACL.SYSTEM2)` blocks that are confined to the `jenkins.sharing.holder` package, and views render plain data objects (`SummaryModel`, `RelatedEntry`, …), not `Run`.
- **Rationale**: Stapler's default object navigation exposes every public getter and `doXxx` of whatever it is handed, which is exactly what must not happen for a caller with no identity. A closed route table makes "anything else is 404" true by construction, and one resolver makes "checked on every request, before any content" a property of the code structure rather than of each handler.
- **Alternatives considered**: Returning a facade object from `getDynamic` and letting Stapler dispatch (works, but each new public method becomes reachable; rejected). Impersonating the sharer (contradicts FR-046: links must survive the sharer). Granting `anonymous` a scoped ACL through a custom `ACL` decorator (touches global authorization; far larger blast radius).

## R3. Which address links use and how pages are isolated (FR-004, FR-015, FR-016)

- **Decision**: If a resource root URL is configured, links are issued as `<resource root URL>share/<id>/`, `ResourceDomainFilter` additionally admits paths starting with `/share/`, and a GET for a link on the main address is redirected to the same path on the resource address (other methods get 404). Otherwise links are issued on the normal root URL. In both cases every holder response carries: `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` (plus the `robots` meta tag), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and a fixed Content-Security-Policy (`default-src 'none'; style-src 'self'; style-src-attr 'unsafe-inline'; script-src 'self'; img-src 'self' data:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`). Artifacts are always sent with `Content-Disposition: attachment`, `application/octet-stream` and `Content-Security-Policy: sandbox`. Holder pages load their own two static files, `share/assets/holder.css` and `share/assets/holder.js`, built by webpack and served by the root action from a fixed allow-list, so pages work on the resource address where `/static/…` and `/adjuncts/…` are blocked.
- **Rationale**: The resource address has no session cookies, so nothing served through a link can act in the main UI even if a sanitising step fails. Without a resource address, the CSP and forced downloads give the same property on the main address. Redirecting old main-address links keeps them working if an administrator configures a resource URL later.
- **Alternatives considered**: Always serving on the main address (weaker isolation when a resource address exists, and the spec asks for the separate address). Reusing `DirectoryBrowserSupport`/`ResourceDomainRootAction` tokens for artifacts (their tokens expire after 30 minutes, impersonate a user and bypass download counting).

## R4. Holder page layout (FR-008)

- **Decision**: A dedicated Jelly layout `lib/layout/share-page.jelly` modelled on `l:view`-based simple pages (`jenkins/model/Jenkins/login.jelly`): Jenkins styling, no header, sidebar, breadcrumbs, search or command palette, no session creation, no page decorators. Views live under `core/src/main/resources/jenkins/sharing/holder/SharedLinkPage/`.
- **Rationale**: `l:layout` renders the header, search box and login link and runs page decorators supplied by plugins, any of which can add links into the controller. The spec also excludes theme-plugin headers for this release.
- **Alternatives considered**: `l:layout type="full-screen"` (still emits header and decorators).

## R5. Link id, reference and storage (FR-007, FR-042, FR-047)

- **Decision**: The id is 32 bytes from `SecureRandom`, encoded as 43 characters of URL-safe Base64. Only its SHA-256 (hex) is stored and it is the in-memory lookup key. Each link also has an independent random 12-hex-character **reference** used in lists, logs, audit events, management URLs and as the file name. Records are stored one file per link, `$JENKINS_HOME/shared-build-links/<reference>.xml`, through `XmlFile`/XStream; all are loaded at start-up into `SharedLinkStore` (maps by id hash, by reference, by job full name). Records hold the job full name, build number and the build's start timestamp; a link whose build's timestamp no longer matches is treated as non-existent and purged (covers a job re-created under the same name while Jenkins was down). `ItemListener.onLocationChanged` re-keys links on rename/move, `ItemListener.onDeleted` and `RunListener.onDeleted` delete them. Revoked and expired records are kept for 30 days (so "who revoked, when" is available to administrators) and then removed by a daily `AsyncPeriodicWork`.
- **Rationale**: With 256 random bits, an unsalted SHA-256 cannot be reversed, so a config dump or backup yields no working address. A separate reference lets logs and UIs identify a link without disclosing anything derived from the id. One file per link keeps counter updates small and avoids rewriting `build.xml`.
- **Alternatives considered**: A `RunAction2` on the build (would expose records through the build's own API, rewrite `build.xml` on every count, and need every build loaded at start-up to build the lookup index). One global XML file (rewritten on every download). HMAC with a `ConfidentialKey` (no benefit over SHA-256 for a 256-bit random input, and adds a dependency on `secrets/`).

## R6. Run/Share permission and who may create links (FR-002, FR-003)

- **Decision**: `Run.SHARE` is added to `Run.PERMISSIONS` (scope `RUN`, implied by `Item.CONFIGURE` so job owners always hold it; enabled only when the feature is available, like `Run.ARTIFACTS`). A controller setting **Restrict sharing to users with Run/Share** (default off) decides the check: off → any signed-in user with `Item.READ` on the job may share ("hold by default"); on → `Run.SHARE` must be granted. All checks go through `SharePermissions`, which always first requires a real, non-anonymous user (`!ACL.isAnonymous2(auth)` and `User.current() != null`; `SYSTEM` is refused as well). Per-section rules: Console/Tests/Related → `Item.READ`; Artifacts → `Run.ARTIFACTS` when that permission is enabled, else `Item.READ`; Re-run → `Item.BUILD` and the job is a buildable `ParameterizedJobMixIn.ParameterizedJob`. The same `SharePermissions.validate(request, run, auth)` is called by the dialog (to grey out), the web method, the REST form and the CLI command.
- **Rationale**: A Jenkins permission cannot be both "implied by Job/Read" and "restrictable" — an implied permission cannot be taken away in matrix-style strategies. The existing optional-permission precedent (`Run.ARTIFACTS`, `Item.EXTENDED_READ`) is a switch that turns the explicit check on.
- **Alternatives considered**: `impliedBy = Item.READ` (not restrictable). Always requiring an explicit grant (not "held by default"; every controller would need reconfiguring).
- **REVIEW**: the exact `impliedBy` permission for `Run.SHARE`.

## R7. Sharing on/off per job and folder (FR-044)

- **Decision**: One mechanism for both: `SharingPolicy`, a core store (`$JENKINS_HOME/jenkins.sharing.SharingPolicy.xml`) holding the set of item full names where sharing is turned off. `SharingPolicy.isAllowed(job)` checks the job and each enclosing `ItemGroup` that is an `Item`. The toggle is on the **Shared links** page of the job and, for any `AbstractItem` that is an `ItemGroup`, on a **Shared links** action contributed by a `TransientActionFactory`; both require `Item.CONFIGURE` on that item. `ItemListener` keeps the names current on rename, move and delete.
- **Rationale**: Core has no folder type and no folder-property facility, so a `JobProperty` could only cover jobs. One store gives one code path for the per-request check and behaves identically for jobs, plugin folders and `MockFolder`.
- **Alternatives considered**: `JobProperty` for jobs plus a separate folder mechanism (two code paths for a check that runs on every holder request). Depending on the folder plugin from core (not possible).

## R8. Console (FR-011, FR-013)

- **Decision**: Console HTML is produced with the build's `AnnotatedLargeText` (same annotations; masking is already applied in the stored log), written through `HolderMarkupFilter`, a streaming filter that re-serialises output from an allow-list: text is re-escaped; `span`, `b`, `i`, `strong`, `em`, `code`, `pre`, `br` keep only `class` and `style`; `a` is kept only for absolute `http(s)` targets outside the controller's root and resource URLs (with `rel="noopener noreferrer nofollow"`), otherwise replaced by its text; everything else (scripts, forms, images, event attributes) is dropped. The same filter is applied to the description after `Jenkins.get().getMarkupFormatter().translate(…)`. Running builds: `holder.js` polls `console/progressive?start=<offset>` every 5 s using the `X-Text-Size` / `X-More-Data` convention of `Run`'s progressive log and stops when `X-More-Data` is absent. `consoleText` is a `text/plain` attachment.
- **Rationale**: Console notes are plugin-generated markup and commonly link to controller pages; core has no HTML sanitiser. A filter that only ever emits tags it constructed itself is safe by construction and small enough to unit-test exhaustively.
- **Alternatives considered**: Plain text only (drops annotations the spec requires). Passing annotated HTML through unchanged under CSP (controller links remain; CSP is not a link filter).

## R9. Causes (FR-014)

- **Decision**: `SummaryModel` builds cause lines itself. `UpstreamCause` naming a job inside the link's scope → "Started by upstream build <job> #<n>" (linked to the related page when that page would be served); outside → "Started by another build". `UserIdCause`, `TimerTrigger.TimerTriggerCause`, `SCMTrigger.SCMTriggerCause`, `SharedLinkCause` → their own short description as plain text. `RemoteCause` → "Started remotely" (no host or note). Any other `Cause` class → "Started by another trigger".
- **Rationale**: `Cause#getShortDescription()` is free text written by plugins and may name jobs; only known types can be shown verbatim without breaking FR-014.
- **Alternatives considered**: Showing all short descriptions (leaks out-of-scope names). An extension point for plugins to declare holder-safe text (reasonable follow-up; not needed for this release).
- **REVIEW**: plugin causes such as branch indexing become generic text for holders.

## R10. Related builds and related scope (FR-018 to FR-022)

- **Decision**:
  - *Scope*: computed at creation and on extend, under the sharer's `Authentication` captured in the request, by `RelatedScopeCalculator` on a background thread (`jenkins.util.Timer`). It walks upstream through `UpstreamCause`s of the job's retained builds and downstream through `DependencyGraph` plus a scan of readable jobs' recent builds for `UpstreamCause`s naming a job already in scope (bounded: 50 most recent builds per job, depth 10, 500 jobs in scope). Only jobs for which the sharer has `Item.READ` are added. Until the calculation finishes the link's related scope is empty (state `PENDING`), so the list is empty rather than over-wide. The result is stored as job full names and follows renames.
  - *Listing* (`RelatedBuildResolver`): upstream chain from the shared build's `UpstreamCause`s recursively; downstream by scanning builds of in-scope jobs started at or after the shared build for an `UpstreamCause` naming it. Each build once, 100 per direction, truncated note.
  - *Serving* `related/<job>/<n>/`: allowed only if a breadth-first walk from the shared build over the same relations, visiting only builds whose job is in scope and currently share-allowed, reaches that exact build (bounded to 1,000 visited builds). Any failure — unknown job, unknown number, out of scope, sharing off, unreachable — returns the identical 404 body and headers.
- **Rationale**: This is FR-020/FR-021 as written. Scanning every readable job synchronously in the create request would make link creation slow on large controllers, so it runs in the background with the identity captured at the moment of creation.
- **Alternatives considered**: Evaluating the sharer's permissions at view time (breaks when the sharer leaves, FR-046). Fingerprint-based relations (only for jobs that record fingerprints).
- **REVIEW**: the bounds, and the short window after creation in which the related list is empty.

## R11. Reuse of prepared content (FR-017, SC-007)

- **Decision**: `FragmentCache`, a small hand-written LRU (`LinkedHashMap` under a lock) with a 10-minute time-to-live and a byte budget (default 16 MiB, system property), holding **link-independent** fragments of **finished** builds only, keyed by (job full name, build number, build start time, fragment kind): raw summary data, test summary, artifact listing, relation edges. Each response is composed per request from these fragments by the handler, after `LinkAccess.resolve`, filtering by the requesting link's sections and scope and adding the link's own label, download state and run state. Nothing rendered and nothing link-specific is ever cached. Console output is streamed from the log file and not cached. View counts are kept in memory and flushed to disk once a minute and at shutdown.
- **Rationale**: Keeps holder polling cheap without any cache entry that could be served to the wrong link; the cache key contains no link and the cache is unreachable before the access check. A fixed byte budget keeps SC-007's 64 MB bound.
- **Alternatives considered**: Caching rendered pages per build (the PRD mechanism the spec rejects). Caching per link (little reuse; more memory). Caffeine (not available to core).

## R12. Download limit (FR-023 to FR-027, SC-006)

- **Decision**: Artifacts are streamed by a dedicated `ArtifactDownloadHandler` from `run.getArtifactManager().root()`; the requested path must equal an entry of the build's archived-artifact list (no directory browsing, no external-URL redirect, no symlink following). It implements single-range requests itself (`Range: bytes=a-b | a- | -n`, `If-Range` against a length+mtime validator; multi-range is answered with the whole file). For limited links a `DownloadLedger` on the link does the accounting under the link's lock, and the record is saved before the first byte is written:
  1. A request for file F and range R is attached to an open *counted download* of F (same length and mtime, started less than 24 h ago) if R does not overlap bytes that download has already reserved or delivered. Otherwise, if `downloadsUsed < limit`, `downloadsUsed` is incremented and a new counted download is opened in the same step. Otherwise the request is refused with the "downloads have been used" response.
  2. R is reserved before streaming, so parallel requests cannot share bytes. When the response ends, bytes actually written become *delivered*; the unwritten remainder of the reservation is released.
  3. If a response ended abnormally, the last `RESEND_WINDOW` (default 4 MiB, system property, may be 0) of bytes it delivered for the first time may be requested once more, to cover data that was written to the socket but never reached the client. Re-sent bytes never create a further window.
  4. "Download all as one archive" opens one counted download and is not resumable.
  Unlimited links skip the ledger and only count requests starting at offset 0 for display. No page, list or JSON request touches the ledger.
- **Guarantee**: a link limited to N opens at most N counted downloads, under any concurrency; within one counted download every byte position of the file is delivered at most once, plus at most one repeat of the tail of each interrupted response. A holder can therefore never assemble more than N copies of file content, and a download that is interrupted and resumed costs one.
- **Rationale**: Counting at the start closes the "stop before the last byte" and parallel-request holes; tracking byte ranges rather than a byte total is what lets a genuine resume succeed. A server cannot know which written bytes arrived, so some bounded repeat is unavoidable if resumed downloads are to cost one.
- **Alternatives considered**: Count on last byte (PRD; unlimited copies). Strict byte budget of one file length (a real resume almost always re-requests a few already-written bytes and would be charged a second download, failing SC-006). Stapler's `serveFile` (handles ranges, but offers no hook for accounting).
- **REVIEW**: rule 3 means the raw bytes sent for one counted download can exceed one file length by the repeated tails, although no new content is obtained. Setting the window to 0 makes the byte count strict at the price of resumed downloads sometimes costing two.

## R13. Run again (FR-028 to FR-033)

- **Decision**: `GET rerun` shows a confirmation form listing only the changeable parameters and containing a short-lived confirmation value (HMAC over link hash and time, 10-minute validity, `HMACConfidentialKey`). `POST rerun` with that value is the only request that queues anything. A `CrumbExclusion` exempts exactly `POST /share/<43-char id>/rerun`. Changeable parameters must be `StringParameterDefinition`, `TextParameterDefinition` or `ChoiceParameterDefinition` (or subclasses); submitted values go through the current definition's `createValue(String)` and `isValid`. All other values are copied from the shared build's `ParametersAction`; sensitive values (`ParameterValue#isSensitive`) are never rendered. At creation the link stores a parameter signature (ordered names and definition classes); rerun is refused if the job's current signature differs, the job is disabled/not buildable, the link has used its runs, or a run started through the link is still queued or building. The build is scheduled as `SYSTEM` with `SharedLinkCause(reference, label, sharerId)`; the check-and-increment happens under the link's lock. `QueueListener`/`RunListener` record the resulting build number on the link (matched through the cause's reference) and clear the in-progress marker on cancel or completion. The page shows number and result of the builds recorded on the link, nothing else.
- **Rationale**: GET never changes state, so previews and scanners cannot queue builds; the confirmation value makes the submission deliberate and time-bound without a session. The exclusion is anchored to one path shape so no other request loses crumb protection.
- **Alternatives considered**: Issuing crumbs to holders (needs a session on a cookie-less address). Accepting any parameter value (rejected by the spec).

## R14. Delivery (FR-034 to FR-038, SC-008)

- **Decision**:
  - *Chat*: `ChatWebhookSender` posts JSON with `ProxyConfiguration.newHttpClientBuilder()`, redirects disabled, 30 s connect and request timeouts. `ChatDestinationPolicy.check(URI)` runs before any connection and again for each manually followed redirect (at most 3): scheme `https`, no user-info, default port, host not an IP literal, host matches a built-in entry (`hooks.slack.com`, `*.webhook.office.com`, `*.logic.azure.com`, `chat.googleapis.com`) or an administrator-added host (exact name, optional port). The payload shape is chosen by host (Slack/Mattermost/Google Chat `{"text": …}`, Teams card); text is built from a fixed template with the label inserted as escaped plain text.
  - *Send test*: web method on the build's share action, POST, requires the create permission, per-user in-memory limiter (10 per minute), returns status and the first 1,000 characters of the body as text.
  - *Email*: core has no mailer, so email is an extension point, `SharedLinkMailSender` (`isAvailable()`, `send(recipients, message)`). The email option is offered only when an available implementation exists and the administrator has left email delivery on. No implementation ships in core.
  - *Send when finished*: a `RunListener.onCompleted` hook delivers pending records if the link is still valid. Until then the link address is kept in the record as a `hudson.util.Secret` and erased once sent or abandoned.
  - *Retries*: after 1, 5 and 15 minutes on `jenkins.util.Timer`, state in memory only; a restart during retries marks the delivery failed. The final failure is stored on the delivery record.
  - *Recent webhooks*: `RecentChatDestinationsProperty`, a `UserProperty` without configuration UI or export, holding up to five `Secret`s.
- **Rationale**: Host allow-listing before connecting, with TLS verifying the host's identity, is what stops the controller being used to reach internal addresses; admin-added hosts are the only way to an internal Mattermost. Keeping retry state in memory honours FR-007's single exception for stored addresses.
- **Alternatives considered**: Resolving the host and rejecting private addresses (cannot be combined with self-hosted Mattermost on internal networks; the allow-list already bounds the hosts). Persisting retry state (would store link addresses beyond the one case FR-007 allows).
- **REVIEW**: (1) the built-in Microsoft Teams host patterns should be checked against Microsoft's current webhook documentation when implementing; (2) email works on a controller only once the Mailer plugin implements `SharedLinkMailSender`, which is outside this repository.

## R15. Tests section

- **Decision**: An extension point `SharedTestResultProvider` (`TestSummary getSummary(Run)`: total, failed, skipped, and up to 200 failed-test names with duration, as plain data). The Tests section "applies to the build" when some provider returns a summary. No implementation ships in core; integration tests use a `@TestExtension`.
- **Rationale**: Test results belong to the JUnit plugin; core cannot depend on it, and reflection on plugin classes is not an accepted core practice. The spec states the section depends on the installed test-reporting capability.
- **REVIEW**: Tests is selectable on a controller only once the JUnit plugin implements the extension point, which is outside this repository.

## R16. Administration, lifetime and availability (FR-043, FR-045)

- **Decision**: `SharedBuildLinksConfiguration` (a `GlobalConfiguration` in its own category, edited from the management page) holds: enabled, maximum lifetime days (1–180, default 30), available sections, maximum runs per link (default 10), restrict-to-Run/Share, extra chat hosts, email delivery on/off, chat delivery on/off. Saving a lower maximum clamps every live link's expiry to `now + new maximum` in the same operation. Section availability and `enabled` are read on every holder request. The whole feature is gated by the start-up switch `-Djenkins.sharing.SharedBuildLinks.AVAILABLE=true` (read through `SystemProperties`): without it there is no permission, UI, CLI command or `/share` response other than 404. When the switch is on, `enabled` defaults to on for a new installation and off for an upgraded one (decided once, when the configuration is first created, from `Jenkins#getInstallState`). Removing the switch at the target release is a one-line change.
- **Rationale**: Matches FR-043's three-stage rollout with existing core mechanisms.
- **Alternatives considered**: A user experimental flag (per-user; this is a controller-wide capability).

## R17. Management UI, remote interface and CLI (FR-001, FR-005, FR-039 to FR-041)

- **Decision**: `ShareRunAction` (URL `share`, `TransientActionFactory<Run>`) provides the sidebar/overflow entry, the dialog (existing `dialogs` component), the build's link list as an action summary, and the POST web methods. `SharedLinksTab` (a `jenkins.model.Tab`, URL `shared-links`) on jobs and `SharedLinksItemGroupAction` on folders list links and hold the sharing toggle. `SharedBuildLinksManagementLink` (URL `shared-build-links`, Security category) hosts settings, the controller-wide table with filters, and bulk revoke using the existing row-selection component. `CreateShareLinkCommand` is an args4j `CLICommand`. All state-changing web methods are `@POST`, so the standard crumb and API-token rules apply. Lists and their JSON never contain the id; rows are addressed by reference. See [contracts/management-http.md](./contracts/management-http.md) and [contracts/cli.md](./contracts/cli.md).
- **Rationale**: These are the standard core extension points for each surface.

## R18. Audit, logging and statistics (FR-047, FR-048)

- **Decision**: `SharedLinkListener` extension point (`onCreated`, `onExtended`, `onRevoked`, `onDelivered`) receiving a `SharedLinkEvent` that has no accessor for the id or any destination. The same events are logged at `INFO` by the `jenkins.sharing` logger with reference, job, build, sharer and sections; views, downloads and runs at `FINE`. A `jenkins.telemetry.Telemetry` implementation reports weekly counts only (links created, sections chosen, delivery type, share of links opened).
- **Rationale**: Core's audit integration model is listener extension points that audit plugins implement. An event type without the secret fields makes "never logged" structural.

## R19. Testing approach

- **Decision**: Unit tests (JUnit 5) in `core/src/test/java/jenkins/sharing/` for `DownloadLedger`, `ChatDestinationPolicy`, `HolderMarkupFilter`, range parsing, id/hash handling and expiry clamping. Integration tests in `test/src/test/java/jenkins/sharing/` with `@WithJenkins`, `MockAuthorizationStrategy` with **no anonymous access**, `MockFolder`, and a local HTTP server standing in for a chat service (reached through an admin-added host). One test class per user story plus `HolderRouteConfinementTest`, which requests every other address pattern under a link (SC-003). `holder.js` helpers are covered with vitest.
- **Rationale**: Follows the repository's existing split and tooling.

## Constitution

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles or gates. The plan uses the repository's own contribution rules (`CONTRIBUTING.md`, the pull-request template, Spotless/SpotBugs/ESLint/Stylelint checks) as its gates instead; see plan.md.
