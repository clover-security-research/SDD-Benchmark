# Research: Shared Build Links

Decisions behind [plan.md](plan.md). Paths are relative to the repository root; `core/…` abbreviates
`core/src/main/java/…`. Items marked **Confirm** are choices made without the PM or engineering lead and should be
checked at design review.

## R1. Where the feature lives

- **Decision**: A new core package `jenkins.share`, with the master switch `jenkins.share.ShareLinks.enabled`.
- **Rationale**: The release plan fixes that property name and ships the feature in core. It needs a new `Run` permission
  and small changes to core security filters, which a plugin cannot make.
- **Alternatives considered**: A bundled plugin (cannot change `ResourceDomainFilter`); extending `hudson.model.Run`
  directly (grows an already large class; transient actions exist for this).

## R2. Serving holder requests

- **Decision**: `ShareRootAction implements UnprotectedRootAction` with URL name `share` and one `doDynamic` method. An
  explicit router (`HolderRouter`) matches the remaining path against the fixed list in
  [contracts/holder-http.md](contracts/holder-http.md). Never return a `Run`, `Job`, `Action`, `Api` or
  `DirectoryBrowserSupport` to Stapler. Views receive immutable view models.
- **Rationale**: Stapler exposes public getters, fields, `do*` methods and views of every object it is given. An
  allow-list is the only practical way to meet FR-017. `Jenkins#isSubjectToMandatoryReadPermissionCheck` already exempts
  unprotected root actions, so holders do not need Overall/Read.
- **Alternatives considered**: Forwarding to the build's own pages as SYSTEM (exposes everything under the build);
  Stapler's `Api` with `tree`/`depth`/`xpath` (lets the caller select data).

## R3. Identity during holder requests

- **Decision**: The handler replaces the caller's identity with `ACL.as2(Jenkins.ANONYMOUS2)` for the whole request.
  Only `BuildLocator` and `ChainResolver` switch to `ACL.SYSTEM2`, just to look up the run or related job. Rendering
  happens as anonymous.
- **Rationale**: Gives the same page whoever is viewing (FR-019) and limits what a mistake in rendering can reach.
- **Alternatives considered**: Impersonating the sharer (breaks when the account goes, FR-050); rendering as SYSTEM.

## R4. Identifiers and storage

- **Decision**: The identifier is 32 bytes from `SecureRandom`, base64url without padding (43 characters). Only its
  SHA-256 is stored. A separate random UUID is the public reference. One XML file per link:
  `$JENKINS_HOME/share-links/links/<reference>.xml`, written with `XmlFile` (atomic, forced to disk), and indexed in memory
  by hash, reference and build. See [data-model.md](data-model.md).
- **Rationale**: A plain hash is enough for a 256-bit random value. Files match how Jenkins persists everything else. An
  in-memory index makes the check on every request cheap.
- **Alternatives considered**: An action in `build.xml` (every view or download would rewrite the build record, and lookup
  would load builds); one file for all links (contention, larger blast radius on corruption); an HMAC-signed stateless
  token (cannot be revoked or counted).

## R5. Expired and revoked links

- **Decision**: Keep a reduced record of dead links until their build is deleted; secrets and deliveries are removed.
  Effective expiry is `min(expiresAt, lastExtendedAt + current maximum)`. When the maximum is lowered, stored expiries are
  also cut to match.
- **Rationale**: FR-016 needs 410 for dead links but 404 for unknown ones. Calculating the limit enforces it even if the
  settings file was edited by hand; cutting the stored value stops a later increase from reviving links (FR-049).
- **Alternatives considered**: Deleting at expiry (would return 404); only calculating (raising the maximum revives links).

## R6. Following renames, moves and deletion

- **Decision**: `ItemListener#onLocationChanged` updates links, approved jobs and restrictions. `RunListener#onDeleted` and
  `ItemListener#onDeleted` delete links. Each link also stores the build's start time, which must match when resolved.
- **Rationale**: `ItemListener#fireLocationChange` already fires for every descendant of a moved folder, and deleting a
  folder deletes its children one by one. The start-time check stops a new job with a reused name and build number from
  inheriting a link, even if files were removed outside Jenkins.

## R7. Run/Share permission

- **Decision**: Add `Run.SHARE` in `PermissionScope.RUN`, implied by `Permission.HUDSON_ADMINISTER`. All code asks
  `SharePermissions.canShare(job, auth)`: signed in (not anonymous, not SYSTEM), Job/Read, and either `Run.SHARE` or the
  setting "Job/Read grants Run/Share".
- **Rationale**: `Permission.impliedBy` is final and read directly by authorization plugins, so it cannot follow a runtime
  setting. Requiring a real user also disables sharing when security is off.
- **Consequence**: Plugins must call `SharePermissions`, not `hasPermission(Run.SHARE)`, to see the default grant. This is
  documented in the Javadoc.
- **Alternatives considered**: `impliedBy = Item.READ` (administrators cannot switch it off, FR-001).

## R8. Section permissions

- **Decision**: Re-run needs `Item.BUILD`. Artifacts needs `Run.ARTIFACTS` when `Functions.isArtifactsPermissionEnabled()`.
  Both are checked in `ShareLinkService`, the only write path for dialog, REST and CLI, on create, extend and duplicate.

## R9. Cross-site request protection

- **Decision**: Signed-in actions are `@RequirePOST` under the build, job or Manage Jenkins URL and use normal crumbs. A
  `CrumbExclusion` passes through only `POST /share/<43 characters>/run-again`. For any other POST under `/share/` it sends
  405 itself and reports the request as handled.
- **Rationale**: `CrumbFilter` logs the full request URI at WARNING when a crumb is missing. Answering first keeps
  identifiers out of the log and still exempts nothing else (FR-037).

## R10. Resource domain

- **Decision**: `ResourceDomainFilter` additionally allows `/share/…`. New links use the resource root URL when it is
  configured; existing links work on both hosts. Styles and scripts come from `/share/assets/<file>`, a fixed allow-list of
  files, because `/static/…` stays blocked there.
- **Rationale**: FR-008 allows only shared-link addresses to become available on that domain.
- **Alternatives considered**: Loading assets from the main host (it may be unreachable for holders) or allowing `/static/`.

## R11. Page rendering

- **Decision**: Standalone Jelly views that do not use `l:layout`, `PageDecorator` or `sendError`. They reuse Jenkins
  styles through a `share` webpack entry. Error pages (404, 410, 429, 500) are the feature's own.
- **Rationale**: `l:layout` adds login, search, breadcrumbs and plugin content. `sendError` leads to Jenkins' `_404` page,
  which has the normal header.
- **Headers**: `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: private, no-store`
  (downloads: `private, no-cache`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and a strict CSP without
  reporting. `CspFilter` has already set its own headers, so both CSP header names and `Reporting-Endpoints` are replaced;
  otherwise violation reports would carry the link URL.

## R12. Keeping link URLs out of logs

- **Decision**: A helper `ShareUrls.redact(String)` replaces the identifier in log messages. Apply it in
  `SuspiciousRequestFilter` and `ResourceDomainFilter`, which log request URLs. Stapler names the request thread
  "Handling GET <URI>", so the handler renames the thread using the reference; Stapler restores the original name. The
  handler catches its own exceptions and logs only the reference.
- **Limit**: Servlet-container access logs and reverse proxies are outside Jenkins' control. Administrator help will say
  that they record link URLs. **Confirm**.

## R13. Console

- **Decision**: The link's front page shows the last 150 KB, as the classic console page does, with a link to
  `console/`, which streams the full output. `consoleText` uses `PlainTextConsoleOutputStream`. Running builds poll
  `console/progress?start=N` every 5 seconds.
- **State header**: `AnnotatedLargeText` accepts annotator state from the `X-ConsoleAnnotator` request header. It is
  accepted only on `console/progress`. Other console requests carrying it get 400, so it cannot affect reusable content.
- **Annotations**: Markup is kept. Stylesheets of annotators are served through `/share/assets/console-annotations.css`;
  plugin scripts are not loaded. Links inside the log still point to normal Jenkins pages, which stay protected.
- **Known exposure**: Console text can name upstream jobs ("Started by upstream project …"). FR-020 requires full output,
  so it is not altered; the dialog's Console explanation says so. **Confirm**.

## R14. Test results

- **Decision**: A new extension point `SharedTestResultProvider` returns plain data. Core includes an implementation that
  reads the JUnit plugin's `AbstractTestResultAction` by reflection through `uberClassLoader`. Case addresses use a hash of
  the test ID, resolved only within that build.
- **Rationale**: Test results moved out of core, and core cannot depend on plugins. `AbstractBuild` already loads the same
  class this way. `getFailedTests()`, `getPassedTests()`, `getSkippedTests()` and the `TestResult` detail getters were
  checked in the plugin version used by `test/pom.xml` (1462).
- **Alternatives considered**: Rendering the plugin's pages (full layout, wider navigation); waiting for a plugin release.

## R15. Email

- **Decision**: An extension point `ShareMailSender`, with a built-in reflective implementation using
  `Mailer.descriptor().createSession()` and `jakarta.mail` from the Mailer plugin's class loader. It is unavailable, with an
  explanation, when the plugin is missing or has no SMTP host.
- **Rationale**: Same constraint as R14; `HudsonPrivateSecurityRealm` sets the precedent for reflecting on Mailer. The
  plugin version used by `test/pom.xml` (534) uses `jakarta.mail`, not `javax.mail`.
- One message is sent per recipient, so recipients do not see each other's addresses.

## R16. Related builds

- **Upstream**: Follow `Cause.UpstreamCause#getUpstreamRun()` from real run to real run. The nested copies inside a cause
  are trimmed at depth 10, so they are not used.
- **Downstream**: Core keeps no general downstream record for Pipeline and freestyle jobs alike. A `RunListener` appends each
  started build with an `UpstreamCause` to `<upstream build dir>/downstream-builds.txt`. The file moves and disappears with the
  build.
- **Existing builds**: When Related builds is selected for a build older than the index, a background task scans builds
  that started later, up to 10,000. If it reaches the cap, the page says the list was shortened.
- **Renames**: `JobRenameHistory` records old name, new name and time. Recorded names are followed through later renames;
  start times must agree, so a reused name is rejected.
- **Membership of a named build**: Walk upstream from the target to the shared build (descendant), or from the shared build
  to the target (ancestor). This proves membership without listing the whole tree. Cycles are cut with a visited set;
  limits are 1,000 builds walked and 100 listed.
- **Hidden builds are barriers**: A build the link may not show also ends the traversal, so nothing hints that it exists.
- **Alternatives considered**: `DependencyGraph` (misses Pipeline, reflects configuration, not actual runs); fingerprints
  (only when recorded); scanning all jobs on every view (too slow).

## R17. Checking a related job as the sharer

- **Decision**: Use `ImpersonatingUserDetailsService2` directly, not `User#impersonate2()`. Omit the job if the user is
  unknown, may or may not exist, or is disabled, locked or expired. Approvals are remembered per link; refusals are not.
- **Rationale**: `impersonate2()` falls back to minimum authenticated access for a user the realm cannot confirm. FR-025
  requires omission in that case.
- **When**: At creation for builds already in the chain, when a new downstream build is recorded, and on view. The second
  makes later builds appear even if the sharer leaves before a holder looks.
- **Limit**: With realms that cannot look users up, this depends on the authorities Jenkins saved at the sharer's last
  login. If none exist, later jobs are omitted.

## R18. Causes

- **Decision**: Show the short description only for `UserIdCause`, `TimerTriggerCause` and `SCMTriggerCause`. Upstream
  causes show the job only when the link exposes that build. This link's own re-run cause may show its label. Everything else, including
  causes from plugins, becomes "Started by an automated trigger".
- **Rationale**: Plugin descriptions are free text and may name jobs; FR-018 needs a guarantee.
- **Log line**: `Cause#print` writes to the build log. `SharedLinkCause` overrides it to print the reference without the
  label, otherwise the label would leak when the new build's console is itself shared.

## R19. Downloads and limits

- **Decision**: A dedicated `ArtifactDownload` handler, not `DirectoryBrowserSupport`. It supports one byte range, sends
  `Content-Disposition: attachment` and `application/octet-stream`, refuses symlinks and paths outside the archive, and
  never redirects to `VirtualFile#toExternalURL()`.
- **Rationale**: `DirectoryBrowserSupport` offers zip, glob and view modes and redirects to external storage, all of which
  bypass the limit. Files from external artifact managers are therefore streamed by the controller.
- **Counting** (rules in [data-model.md](data-model.md#download-claim)): the claim is written to disk before the first byte.
  Under the link's lock, requested bytes are reserved up front, so parallel ranges cannot exceed twice the file size plus the
  request that reaches it. A file is complete when every byte has been sent, not when the last byte has.
- **Resume after completion**: A request starting above byte 0 may still use the claim's remaining allowance. A dropped
  connection can lose bytes the server believes it sent.
- **Alternatives considered**: Counting on the last byte (bypassed by omitting it); a cookie per holder (breaks `curl` and
  download managers).

## R20. Run again

- **Decision**: Schedule with `ParameterizedJobMixIn.scheduleBuild2`, a `CauseAction` and a `SharedLinkRerunAction`. The
  action implements `Queue.QueueAction#shouldSchedule` returning `true`, so the request is not merged into another queued
  build. No authentication is attached; `QueueItemAuthenticator` decides, as for other triggers.
- **Parameters**: Only the exact classes `StringParameterDefinition` and `ChoiceParameterDefinition` are editable;
  `TextParameterDefinition` is a subclass and keeps its value. Other current parameters keep the shared build's value, or the
  job's default if they did not exist then. Parameters no longer defined are dropped. A choice that is no longer offered must
  be chosen again.
- **File parameters**: Their temporary file is deleted after the first build, so the value cannot be kept. Run again is
  unavailable for such jobs, with an explanation. **Confirm**.
- **Limits**: The slot is reserved and saved under the link's lock before scheduling, and released if scheduling fails.

## R21. Reuse of prepared content

- **Decision**: `BuildContentCache`, a Guava cache (already used in core) of link-independent fragments for finished builds:
  rendered console tail and test summary. Key: job name, build number, build start time, fragment, locale and context path.
  Limit 48 MB by weight, 4 MB per entry, 10 minutes after write.
- **Rationale**: Labels, sections, related builds and download state are never cached, so links cannot leak into each other
  while 40 links to one build still share the expensive work. Link checks run and the build is resolved before the cache is
  read, so revocation and deletion apply at once.
- **Alternatives considered**: Caching whole pages by URL (the leak found in the PRD design); caching per link (no sharing).

## R22. Webhooks

- **Decision**: `ProxyConfiguration.newHttpClientBuilder()` with automatic redirects off. Follow at most 5 redirects by
  hand, checking scheme, host and port each time. 30-second limit for the whole exchange. Read at most 4 KB of the response.
- **Allow-list**: Host patterns, exact or `*.suffix`, on HTTPS port 443 unless the entry says otherwise. Plain HTTP needs an
  explicit flag on the entry. Defaults: `hooks.slack.com`, `chat.googleapis.com`, `*.webhook.office.com`,
  `*.logic.azure.com`, `*.api.powerplatform.com`. The last two serve Teams workflow webhooks. **Confirm** the Teams hosts
  against Microsoft's current documentation before release.
- **Message safety**: Labels and build names are sent as plain-text fields where the service has them; otherwise they are
  escaped, and mention syntax is broken up.

## R23. Protecting stored secrets

- **Decision**: Encrypt pending link URLs and webhook URLs with a dedicated `CryptoConfidentialKey` and a random IV.
- **Rationale**: `hudson.util.Secret` values can be decrypted by anyone able to place the ciphertext in a job or credential
  field. A separate key prevents that.

## R24. Delivery scheduling

- **Decision**: Deliveries are stored in the link record and run on `jenkins.util.Timer`. On startup, pending ones are
  rescheduled, including "send when finished" for builds that ended while Jenkins was down. "Finished" is
  `RunListener#onFinalized`.
- **Guarantee**: At least once. A crash between sending and saving can repeat a message.
- **Hourly limit**: Counted per sharer in memory and includes retries; an attempt over the limit is postponed without using
  up a retry. A restart resets the count.

## R25. Turning sharing off for a job or folder

- **Decision**: Restrictions are full names in `$JENKINS_HOME/share-links/restrictions.xml`, edited on the item's **Shared
  links** page. An item is off if it or any ancestor is listed.
- **Rationale**: Core has no folder type to attach a property to, and a central list works for every `ItemGroup`.
  `ItemListener#onLocationChanged` keeps it correct.
- **Limit**: The setting is not in the job's `config.xml`, so copying a job or exporting its configuration does not carry
  it. The folder's setting still applies. **Confirm**.

## R26. Default on new installs and version numbers

- **Decision**: When no settings file exists, the first start decides once and saves the result: on if
  `InstallUtil.getLastExecVersion()` equals `NEW_INSTALL_VERSION`, otherwise off. The master property defaults to `false`
  until general release.
- **Version conflict**: The spec names 2.543 and 2.545, but this checkout is already `2.591-SNAPSHOT`. The code compares no
  version number: "new installs from 2.545" becomes "new installs from the release that turns the property on". New API uses
  `@since TODO`, as the repository does. **Confirm** the real release numbers.

## R27. Translations

- **Decision**: English plus pt_BR, it, fr, bg, ja, es, zh_TW and sv_SE, for holder-facing text only.
- **Rationale**: The spec does not name the "first 8 languages". These have the most translated lines in
  `core/src/main/resources` today. German is ninth. **Confirm**.

## R28. Usage statistics and audit

- **Decision**: A `Telemetry` implementation reporting weekly totals, following the opt-in and end-date rules of the class.
  Audit plugins get `ShareLinkListener` events, which carry the reference, never the URL.

## R29. Tests

- **Decision**: JUnit 5 unit tests in `core/src/test`, `@WithJenkins` functional tests, and `JenkinsSessionExtension` for restarts, in
  `test/src/test/java/jenkins/share`, and Vitest for scripts. JUnit, Mailer, folders and matrix-auth plugins are already
  test dependencies. Time is injected through `java.time.Clock`.
- **Gap**: No Pipeline job type is available in the `test` module. Related builds are covered through `UpstreamCause`, which
  Pipeline also uses; Pipeline itself is checked manually ([quickstart.md](quickstart.md)).
