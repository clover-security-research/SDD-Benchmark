# Research: Shared Build Links

Findings come from reading this checkout (`2.591-SNAPSHOT`) and, where noted, plugin sources and vendor documentation. Paths under `core/src/main/java/` are shortened to their package.

## R1. Module and packaging

- **Decision**: Implement in `core`, in a new package `jenkins.share`, with frontend in `src/main/js` and `src/main/scss`, and functional tests in `test`.
- **Rationale**: The preview switch `jenkins.share.ShareLinks.enabled` fixes the package. The feature needs a new `Run` permission, a first-in-chain servlet filter and a change to `ResourceDomainFilter`, none of which a plugin can supply.
- **Alternatives considered**: A bundled plugin. Rejected for the reasons above.

## R2. Keeping the secret address out of logs and away from other code

- **Decision**: Add `SharedLinkRequestFilter` as the **first** filter in `core/src/main/resources/META-INF/web-fragment.xml`. For a request whose first path segment is `share`, it hashes the second segment, looks up the link, and passes on a wrapped request in which that segment is the link's non-secret reference (or `unknown`). The resolved link travels in a request attribute. `SharedLinkRootAction` serves only requests that have the attribute.
- **Rationale**: FR-054 forbids the address in logs and telemetry. Today the URI is recorded by `SuspiciousRequestFilter`, `DiagnosticThreadNameFilter` (thread names, so also thread dumps), `CrumbFilter`, `ResourceDomainFilter`, `StaplerDispatchValidator` and plugin filters. Rewriting once, before all of them, covers every one. An encoded or doubled-slash variant that the filter doesn't match reaches the root action without the attribute and gets 404, so a mismatch fails closed. A request that uses a reference in place of the secret also gets 404.
- **Details**: Override `getRequestURI`, `getRequestURL`, `getPathInfo` and `getServletPath` consistently, and hide `Referer` when it contains `/share/`. Holder pages use only relative URLs, so the rewrite is invisible to browsers. Before Jenkins has started, the segment is still masked.
- **Residual**: The servlet container's optional access log and any reverse proxy see the original address. This must be in the administrator help text.
- **Alternatives considered**: Editing each log statement (misses plugins and thread names); serving everything from the filter (loses Jelly and localization).

## R3. Isolation of holder requests

- **Decision**: `SharedLinkRootAction` (`UnprotectedRootAction`, URL name `share`) has one entry point, which passes the path to `HolderRouter`, an explicit allowlist of routes. Handlers receive immutable view records, never `Run`, `Job`, `Action` or `Item`. Rendering runs inside `ACL.as2(Jenkins.ANONYMOUS2)`. Only `BuildContentReader` reads builds as `ACL.SYSTEM2`, in short blocks that return records.
- **Rationale**: Stapler exposes public getters, actions and `getDynamic` of any object it can traverse, and `Run` accepts contributions from every plugin. Returning a `Run` under system access would break G1 and FR-015. Rendering as anonymous also removes the effect of a signed-in session.
- **Details**: Holder views don't use `l:layout`, which adds the header, search, breadcrumbs, user menu, page decorators and `/static/` or `/adjuncts/` assets. They use a small template of their own. Unknown routes return the same 404.
- **Alternatives considered**: Impersonating the sharer (breaks G4 and gives too much access); a restricted `Authentication` plus existing `Run` pages (plugins may ignore it); reusing `Run` views with elements hidden.

## R4. Serving from the resource root URL

- **Decision**: `ResourceDomainFilter` additionally accepts `/share/` followed by at least one more segment while the feature is enabled. New links use the resource root URL if configured, otherwise the root URL. Both hosts serve every link, so links survive a later configuration change.
- **Assets**: Holder CSS and JavaScript are served from `/share/assets/<version>/`, a fixed two-file allowlist in the root action. The segment `assets` can't collide with a 43-character id. Nothing else, including `/static/` and `/descriptor/`, is opened on that domain (FR-021).

## R5. Link ids and storage

- **Decision**: The id is 32 bytes from `SecureRandom`, base64url without padding (43 characters). Only its SHA-256 is stored. Each link has a separate random UUID reference and is one `XmlFile` at `$JENKINS_HOME/share-links/<reference>.xml`, loaded into memory at startup with indexes by hash, reference and job.
- **Rationale**: 256-bit random input needs no salt or slow hash; `ApiTokenStore` uses the same approach. One central store gives constant-time lookup and an administration list without loading builds. Files are written atomically, and one damaged file affects one link, which then returns 404.
- **Pending deliveries** need the address after creation. It is kept as a `Secret` in the delivery record, only until that delivery succeeds or finally fails.
- **Alternatives considered**: An action in `build.xml` (rewrites large files on every change; listing would load every build); one file for all links (contention).

## R6. Build identity, renames and deletion

- **Decision**: A link stores job full name, build number and build start time. `ItemListener.onLocationChanged` updates names; it already fires for each descendant of a moved folder (`ItemListener.fireLocationChange`). `RunListener.onDeleted` and `ItemListener.onDeleted` remove links. Every request also compares the start time and returns 404 on a mismatch.
- **Rationale**: Listeners cover normal operation. The start time covers builds removed on disk while Jenkins was down and numbers that were reused. These listeners run even when the feature is off, so disabling and enabling it can't leave wrong names.
- **Retention**: Expired and revoked records stay until the build is deleted, because FR-018 needs 410 rather than 404. Their delivery secrets and download details are cleared.

## R7. Run/Share permission

- **Decision**: Add `Run.SHARE` (`PermissionScope.RUN`), implied in code by `Jenkins.ADMINISTER`. All checks go through `ShareAccess.canShare(job)`: a real signed-in user, and `SHARE`, or `Item.READ` when explicit grant is not required.
- **Rationale**: `Permission.impliedBy` is final, is walked independently by each authorization strategy, and may be cached by them. Changing it at runtime could leave a strategy granting access after the administrator turns on the explicit setting. Putting the default implication in one policy method takes effect at once with every strategy, and direct checks of `Run.SHARE` by other code fail closed.
- **Consequences**: Matrix tables show Run/Share as an ordinary box, not as implied by Job/Read. The permission description and help text must explain the default. "Signed in" excludes `ACL.isAnonymous2` and requires a `User`, which also covers controllers with security disabled.
- **Alternatives considered**: `impliedBy = Item.READ` (can't be switched off); making `impliedBy` mutable (stale caches fail open); choosing it at class load (needs a restart).

## R8. Section permissions

- **Decision**: One method, `ShareAccess.checkSections`, is used for create, extend and share again. Artifacts needs `Run.ARTIFACTS` when `Functions.isArtifactsPermissionEnabled()`. Re-run needs `Item.BUILD`. Every section needs `canShare`.
- **Availability** (FR-003) is separate from permission and is also checked on the server.

## R9. Sharing switches

- **Decision**: Jobs use an `OptionalJobProperty` (`SharingDisabledJobProperty`), which works with job configuration as code. Folders use `share-settings.xml` in the folder's root directory, edited from a **Sharing** page that a `TransientActionFactory` adds to any `AbstractItem` that is an `ItemGroup`. `SharingPolicy.isEnabled(job)` requires the global setting, the job and every ancestor to allow sharing.
- **Rationale**: `AbstractFolderProperty` belongs to the Folders plugin, which isn't in this repository. The item's root directory moves with the item, so moves need no code. `ItemListener.onCopied` copies the setting so that a copied sensitive folder stays off.
- **Failure mode**: An unreadable `share-settings.xml` counts as off.

## R10. Global settings and defaults for new installations

- **Decision**: `ShareLinksConfiguration` (`GlobalConfiguration`, symbol `sharedBuildLinks`) is edited on the management page. `enabled` is nullable. During startup, if no saved setting exists and this is a new installation (`InstallUtil.getLastExecVersion()` is `NEW_INSTALL_VERSION` and there was no `config.xml`), `true` is saved. Otherwise an unset value means off, or on if the preview property is `true`. An administrator's saved value always wins.
- **Version note**: FR-058 names 2.545 as the first version with the new-installation default. This checkout is already 2.591, so that condition is met and no version gate is coded. The spec's milestone versions don't match this branch, and the release team must confirm them. To hold the feature behind the switch for longer, change only `ShareLinksConfiguration.defaultForNewInstall()`.
- **Test note**: `JenkinsRule` homes look like new installations, so the feature is on in existing functional tests. Run the full suite for side effects.
- **Lowering the maximum**: Saving clamps and persists every live expiry before the new value is published. Startup clamps again, for settings edited on disk. Raising it changes nothing. Each request also applies the current maximum.

## R11. Console

- **Decision**: Use `run.getLogText()` (Pipeline overrides it) and `AnnotatedLargeText.writeHtmlTo(offset, writer)`, as anonymous, through `HolderMarkupFilter`. Plain text uses `writeLogTo`, which strips notes as `doConsoleText` does. The holder's own progressive endpoint returns `X-Text-Size` and `X-More-Data`, polled every 5 seconds.
- **`HolderMarkupFilter`**: A streaming allowlist. It keeps text, simple formatting tags, and `class` and `style`. It keeps `<a href>` only for absolute `http(s)` addresses outside this controller, and drops scripts, images, event handlers, forms and every other tag while keeping their text. It also applies to the build description after `MarkupFormatter`. This meets "no links to other Jenkins pages" (FR-010).
- **Not usable**: `Run.writeLogTo` and `doProgressiveHtml` write straight to the response; `console-log.jelly` loads scripts from `/descriptor/`.
- **Residual**: FR-012 requires the full log, which can itself contain user names and upstream names (for example "Started by user"). The dialog's Console explanation must say so. `SharedLinkCause.print` writes a neutral line so that the log of a rerun never contains another link's label.

## R12. Causes on Summary

- **Decision**: `CauseSanitizer` maps known types to fixed text: user, remote (no host), timer, SCM, upstream, shared link. An upstream build is named only if the related-build check for this link allows it. Every other type becomes "Started by another trigger".
- **Rationale**: `Cause.getShortDescription()` from plugins can contain user ids, addresses or job names, so unknown types must be denied by default.

## R13. Tests without a compile-time JUnit dependency

- **Decision**: New extension point `SharedTestResultProvider`. The built-in provider finds the run's action with URL name `testReport`, takes the result from its `StaplerProxy.getTarget()`, and reads it through Stapler's in-process export (`ModelBuilder`) with a fixed property list (counts, suites, case name, class, status, duration, error, stack trace, skip message, output). The outcome is copied into records.
- **Rationale**: The current JUnit plugin has this shape: `TestResultAction` implements `StaplerProxy`, and `CaseResult` exports these fields (checked in the plugin source). It works with released plugin versions, and the plugin can later supply its own provider. Results from other builds, such as aggregated child reports, are shown only as counts (FR-013).
- **Failure mode**: An unrecognized result shows "nothing available".

## R14. Related builds

- **Problem**: `UpstreamCause` is recorded only on the downstream build. No core index answers "what did this build start", `DependencyGraph` doesn't know Pipeline `build` steps, and scanning at view time would load unbounded numbers of builds.
- **Decision**: `BuildLineage` writes `share-downstream.xml` in the **upstream** build's directory from `RunListener.onStarted` while the feature is enabled. Each entry has the child's job, number, start time and time recorded. A throttled, resumable background task indexes retained builds when the feature is first enabled. Ancestors come from a run's own causes.
- **Verification per request**: Compute the ancestors and descendants of the shared build, with a visited set and a cap of 1,000 builds. Match the requested path against that set. Never look up a build from the path. Start times must match (child) or not be later than the child's (parent), which rejects reused names and numbers.
- **Renames**: Causes keep old names, so `JobRenameJournal` records location changes with their time, and recorded names are resolved through later renames.
- **Visibility**: A build is visible if its job is confirmed for this link and `SharingPolicy` allows it now. Hidden builds are walked through but never named. A build's downstream list shows its nearest visible descendants, so a visible deploy behind a hidden scan is still reachable. A related page shows only builds from the shared build's own ancestor and descendant set (D5).
- **Incomplete index**: While indexing runs, the dialog keeps Related builds selectable and says that older builds may appear later.
- **Alternatives considered**: Fingerprints (only `AbstractBuild` with fingerprinting); a controller-wide in-memory index (size, and must be cleaned separately).

## R15. Confirming what the sharer could share

- **Decision**: At creation, check visible lineage jobs with the acting user. Later, for an unconfirmed job, load the sharer with `User.getById(id, false)` and `getUserDetailsForImpersonation2()`, reject disabled, locked or missing accounts, impersonate, and call `canShare`. Successes are saved on the link. Failures are cached in memory for one minute.
- **Details**: Confirmations follow job renames and are deleted with the job, so a new job with the same name isn't confirmed. If the security realm can't look users up, core supplies only the "authenticated" authority, which can hide jobs but not expose extra ones. Any exception means unconfirmed.

## R16. Artifacts

- **Decision**: `ArtifactDownload` streams from `run.getArtifactManager().root()` with `VirtualFile.open`, using no-follow options and the same `..`, absolute path, symlink and temporary-directory checks as `DirectoryBrowserSupport`. It always sends `application/octet-stream`, `Content-Disposition: attachment` with an RFC 5987 file name, `nosniff` and `Accept-Ranges`.
- **Rationale**: `DirectoryBrowserSupport` redirects to `toExternalURL()`, which breaks FR-028. It also redirects to `/static-files/`, renders files inline, and accepts globs, `*zip*` and `*fingerprint*`. External managers still work, because `VirtualFile.open` reads through the controller.
- **Ranges**: One range is supported. Multiple ranges are answered with the full file, as HTTP allows. `ETag` comes from path, size and modification time, and `If-Range` is honored.
- **Archive**: `artifacts.zip` is available only on unlimited links and is built with `VirtualFile.zip` without following links.

## R17. Download limit

- **Decision**: `DownloadLedger`, under a per-link lock, keeps open uses. Each has file identity, delivered ranges, repeated bytes and active transfers. Every chunk is charged **before** it is written, so one use can't send more than twice the file size.
- **Attaching to an open use** requires the same file and enough repeat allowance, and:
  1. no active transfer overlaps the requested range (covers download managers fetching separate parts), or
  2. the request starts after byte 0 and overlaps an active transfer: this is a resume whose old connection hasn't been noticed yet, so the old transfer is cancelled, or
  3. the request starts at byte 0 and the overlapping transfer has made no progress for 30 seconds: the old transfer is cancelled.

  Otherwise a new use is reserved, or the limit message is returned.
- **Checks against the spec**: 20 simultaneous starts with one use left: the first reserves, the rest overlap an active transfer from byte 0 and are refused. A 3 GB file interrupted five times and resumed: one use. Omitting the last byte: the use stays open but stops at the repeat allowance.
- **Ending**: The use closes when the union of delivered ranges covers the file. A use that delivered nothing is returned. `HEAD` never reserves. A zero-byte file uses one download on success.
- **Persistence**: Saved before the first byte, every 16 MB or 5 seconds, and at the end. If saving the reservation fails, the download is refused.
- **Residual**: "Delivered" means accepted by the container's connection. If a connection drops after the last bytes were accepted but before they arrived, the use has ended. HTTP offers no confirmation, so the help text recommends a limit above 1 for unreliable connections.

## R18. Run again

- **Decision**: `POST /share/<id>/rerun` only. `ParameterizedJobMixIn.scheduleBuild2` is called with a `CauseAction(SharedLinkCause)`, a `ParametersAction` and `SharedLinkRerunAction`, as anonymous.
- **`SharedLinkRerunAction`** implements `Queue.QueueAction` with `shouldSchedule` returning true, so the queue never merges the request with somebody else's identical item. It carries the link reference, which lets the listener bind the new run to the link (FR-041).
- **Parameters**: Only exact `StringParameterDefinition` and `ChoiceParameterDefinition` classes are editable, because subclasses (such as text) can differ. Submitted names must be editable now, choices must be on the current list, and strings must be one line. Other values are copied from the shared build on the server; missing ones use the job's default. Sensitive or hidden parameters aren't mentioned to holders. File parameters can't be replayed, so Run again is unavailable for such builds.
- **Limits**: Active rerun and accepted times are checked and saved under the link lock before queuing. Queue refusal, cancellation (`QueueListener.onLeft`) and completion clear the active rerun; startup reconciles it with the queue and builds.
- **Cross-site checks**: One `CrumbExclusion` that matches only a `POST` with the filter's attribute and the exact route `rerun`.

## R19. Webhooks

- **Decision**: `WebhookClient` uses `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER` and follows at most five redirects itself, running `WebhookHostPolicy` before each request. The policy requires `https`, no user information, port 443 (or the port an administrator listed) and an approved host. 307 and 308 repeat the POST; 301, 302 and 303 continue as GET. One 30-second deadline covers the whole exchange, including reading the body, of which at most 4 KB is read.
- **Built-in hosts**: `hooks.slack.com`, `chat.googleapis.com`, `*.environment.api.powerplatform.com` (Teams Workflows) and `*.webhook.office.com` (older Teams connectors). Wildcards match on a label boundary.
- **Not built in**: `*.logic.azure.com`. Microsoft moved Power Automate triggers from it to `api.powerplatform.com` on 2025-11-30, and it also hosts anyone's Logic Apps. Administrators can add specific hosts. Recheck the vendor list before release.
- **Payloads**: One `WebhookFormat` per service, chosen from the host; for administrator-added hosts the sharer chooses, with Mattermost as default. Each builds JSON with a library and escapes labels for that service's markup, including mentions.
- **Secrecy**: Exceptions from `HttpClient` can contain the address, so only host, status and exception type are logged.
- **Sources**: [Microsoft 365 developer blog on connector retirement](https://devblogs.microsoft.com/microsoft365dev/retirement-of-office-365-connectors-within-microsoft-teams/), [Power Automate IP address configuration](https://learn.microsoft.com/en-us/power-automate/ip-address-configuration). The exact Teams subdomain was not confirmed there and must be checked with a real webhook.

## R20. Email without a compile-time Mailer dependency

- **Decision**: Extension point `ShareLinkMailSender`, with a default implementation that uses reflection on `hudson.tasks.Mailer.descriptor()` (`createSession`, `getSmtpHost`, `getCharset`) and the mail classes from that session's class loader. It is offered only if the plugin is active and an SMTP host is set. The sender address comes from `JenkinsLocationConfiguration`.
- **Rationale**: Mailer isn't in this repository, and core can't depend on it. The bridge makes FR-043 work with released versions and stays in one class. Current Mailer uses `jakarta.mail`, but older ones use `javax.mail`, so the package is taken from the session class. One message is sent per recipient, so recipients don't see each other.
- **Injection**: Labels can't contain control characters, and addresses are parsed strictly.

## R21. Delivery timing

- **Decision**: Deliveries are part of the link record. `ShareDeliveryWork` (`PeriodicWork`, 30 seconds) picks up due ones, and `RunListener.onFinalized` and creation start it early. A bounded pool of four threads sends. After the first attempt, retries follow at 1, 5 and 15 minutes.
- **Rationale**: The periodic scan covers restarts and builds whose completion event was lost in a crash. Validity is checked immediately before each send. A crash during sending can cause a duplicate, which is preferable to losing the message.

## R22. Prepared content

- **Decision**: `PreparedContent` is a Guava cache (already used in core) with a weigher and a total of 48 MB, entries of at most 2 MB, expiring 5 minutes after writing. It holds only build-level pieces, such as filtered console HTML, the test summary and the artifact list, keyed by build identity and piece. Running builds are never cached. Larger logs are streamed.
- **Rationale**: Validity, sections, label, causes and related builds depend on the link and are computed on each request, outside the cache. A page prepared for one link can therefore never be served for another (D2). Five minutes meets the 10-minute requirement.

## R23. Response headers

- **Decision**: Set on every holder response, including errors: `Cache-Control: no-store, private`, `X-Robots-Tag: noindex, nofollow, noarchive`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Content-Security-Policy: default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`. These replace what `CspFilter` set.
- **Rationale**: Inline styles are needed for colored console output. Inline scripts are never allowed. Static assets under `/share/assets/` may be cached.

## R24. User interface entry points

- **Decision**: `ShareRunAction` comes from a `TransientActionFactory<Run>`, so it appears in the sidebar and the "⋯" menu. It opens an `l:dialog` through `DialogEvent`, and `<build>/share/` works as a full page. `summary.jelly` shows live links. `SharedLinksJobAction` adds the job tab for `Item.CONFIGURE`. `SharedLinksManagementLink` provides the administration page.
- **Rationale**: These are the patterns used by `jenkins.model.run.KeepRunAction` and `jenkins.model.job.BuildJobAction`.

## R25. Metrics, languages and usage statistics

- **Decision**: View and download counts are kept in memory and saved at most once a minute and at shutdown; limits don't depend on them. A `Telemetry` subclass reports aggregates only and has the start and end dates that class requires. The first languages are `de`, `es`, `fr`, `it`, `ja`, `pt_BR`, `sv_SE` and `zh_TW`, the best covered in the views read for this plan. The PRD's own list, if any, takes precedence.
