# Research: Shared Build Links

Phase 0 output for [plan.md](plan.md). Findings come from reading this checkout (2.591) unless a source is given. Each decision names the requirement it serves.

## R1. Where the feature lives

- **Decision**: Core, new package `jenkins.share`, with UI in the existing Jelly and `src/main/js` structure. No new module or library.
- **Rationale**: It needs a permission on `Run`, a root action, a crumb exclusion and changes to `ResourceDomainFilter`, all core internals. The PRD targets core and LTS.
- **Alternatives**: A bundled plugin. Rejected: `ResourceDomainFilter` is restricted, and `Run/Share` belongs in `Run.PERMISSIONS`.
- **Preview flag**: Not built. The spec requires it only until 2.545 and this checkout is 2.591. The on/off setting (FR-058) is the only switch.

## R2. Serving a link: explicit router over plain data

- **Decision**: `SharedLinkRootAction implements UnprotectedRootAction`, URL name `share`, with one `doDynamic` that splits the raw path and matches a fixed route table. It never returns a `Run`, `Job`, `Action` or `DirectoryBrowserSupport` to Stapler. Each request runs in this order:
  1. **Gate**: hash the id, look up the link, apply every FR-015 check.
  2. **Assemble**: as `ACL.SYSTEM2`, copy only the entitled data into immutable page models (strings, numbers, lists).
  3. **Render**: as `Jenkins.ANONYMOUS2`, render the model as HTML or JSON.
- **Rationale**: Returning a model object would expose every getter, `do*` method and plugin action under it, with system access. With this design an unlisted address has nothing to resolve to (FR-013). HTML and JSON share one model, so they cannot differ (FR-021). The viewer's own session is never consulted (FR-014).
- **Alternatives**: Forwarding to the normal build page under an impersonated user (what `ResourceDomainRootAction` does). Rejected: it depends on the sharer's account and exposes the whole build. Per-page `StaplerProxy` checks. Rejected: any missed path is a leak.
- **Details**:
  - Only `GET` and `HEAD` are accepted, plus `POST` on the re-run route. Anything else is 405.
  - Errors use `setStatus` and our own page, not `sendError`, because `Jenkins.generateNotFoundResponse` renders the full layout with login link and the viewer's identity.
  - Query parameters other than `start` on the console progress route are ignored. Request headers other than `Range`, `If-Range` and `Accept-Language` do not affect content.
  - Exceptions are caught in the router and logged with the link reference, so Stapler and `UncaughtExceptionFilter` do not log the address.

## R3. Page layout

- **Decision**: A new small tag `lib/layout/share-page.jelly`, plus bundles `pages/share` (JS) and `share-page.css` built from existing SCSS components. Do not use `l:layout` or `PageDecorator`s.
- **Rationale**: `l:layout` brings the header, search, breadcrumbs, login link and plugin decorators. `SimplePageDecorator` shows that a separate simple head is normal, but it is replaceable by plugins, so it is not used either.
- **Headers on every response** (FR-023): `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow, noarchive`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and a fixed `Content-Security-Policy`.
- **CSP trap**: `CspFilter` adds `report-uri` and `Reporting-Endpoints`. A browser report contains the page address, hence the link id, and `LoggingReceiver` logs it. Link pages therefore replace the CSP header and remove `Reporting-Endpoints`.

## R4. Link identifiers and stored form

- **Decision**: The id is 32 bytes from `SecureRandom`, base64url without padding (43 characters). Only its SHA-256 is saved. A separate random reference `SL-` plus 16 hex digits is used in lists, logs, events and file names.
- **Rationale**: 256 bits of entropy (FR-005) needs no salt or slow hash. A reader of `JENKINS_HOME` cannot open links (FR-056). The reference is not derived from the id, so nothing can be computed from it (FR-055).
- **Pending delivery**: The id is kept as a `hudson.util.Secret` on the delivery only, and cleared on success, abandonment, revocation or expiry.
- **Alternatives**: Signed self-contained tokens (HMAC, like `ResourceDomainRootAction.Token`). Rejected: revocation, counts and shortened lifetimes need a record anyway.

## R5. Keeping the id out of logs

Core code that records request addresses, and so would record an id:

| Place | When |
|---|---|
| `DiagnosticThreadNameFilter` (from Stapler, `diagnostic-name-filter`) | Every request: the address becomes the thread name, visible in thread dumps |
| `SuspiciousRequestFilter` | WARNING, address with a semicolon |
| `CrumbFilter` | WARNING, `POST` without crumb |
| `ResourceDomainFilter` | FINE and FINER |
| `StaplerDispatchValidator`, `CspFilter` | FINE and FINER |
| `ExpressionFactory2` | WARNING, when an expression in a view fails |
| `ChainedServletFilter2` | FINER, every request |

- **Decision**: Add `ShareUrls.redact(String)`, which replaces the segment after `/share/`, and use it at the core call sites above. The router renames the thread to use the link reference while it handles a request. `SharedLinkThreadNameFilter`, a subclass of the Stapler filter that replaces it in `web-fragment.xml`, keeps the address of a link out of the thread name before that.
- **Outside our control**: Stapler's own request tracing, if an administrator turns on FINE logging for `org.kohsuke.stapler`. Reverse proxy and servlet access logs, and audit plugins that log raw addresses. Administrator help text says so.

## R6. Storage

- **Decision**: One XML file per link at `$JENKINS_HOME/shared-build-links/links/<reference>.xml`, written with `XmlFile` (atomic, forced to disk). `SharedLinkStore` loads all records at startup into memory, indexed by id hash, job and reference. Memory is authoritative, so revocation is effective on the next request (FR-054).
- **Rationale**: Matches how Jenkins stores state. Listing all links does not load builds.
- **Lifecycle**: `RunListener.onDeleted` and `ItemListener.onDeleted` delete records (FR-060). `ItemListener.onLocationChanged` rewrites the job name; core fires it for each descendant of a moved folder. Each record also holds the build's start time, and a mismatch means the link is dead. This covers a job deleted and recreated while Jenkins was down.
- **Alternatives**: Files inside the build directory. Rejected: finding a link by id would need a separate index, and administrators' lists would read every build directory. An `Action` on `Run`. Rejected: it rewrites `build.xml` per view or download and would be exposed through the build's own API.

## R7. Who may share

- **Decision**: Add `Run.SHARE` in `Run.PERMISSIONS`, scope `RUN`, implied by `Jenkins.ADMINISTER`. All checks go through `SharePermissions.canShare(run)`:
  - signed in, not anonymous, and
  - has `Item.READ` on the job, and
  - the setting is "anyone who can read", or the user has `Run.SHARE`.
- **Rationale**: `Permission.impliedBy` is fixed in code. If `SHARE` were implied by `READ`, every `ACL` would report it as granted and FR-010 could not tell explicit grants apart. This way both modes work with matrix and folder authorization without plugin changes.
- **Consequence**: In the default mode `hasPermission(Run.SHARE)` is false for ordinary readers although they may share. The Javadoc and permission description direct callers to the helper.
- **Section rules** (FR-012): `Re-run` needs `Item.BUILD`. `Artifacts` needs `Run.ARTIFACTS` when `Functions.isArtifactsPermissionEnabled()`. Repeated on create, extend and share again.

## R8. Turning sharing off for jobs and folders

- **Decision**: Jobs get `NoSharingJobProperty extends OptionalJobProperty`, shown on the configure page. Folders get a **Shared links** action (Item/Configure) whose checkbox is stored in `shared-build-links.xml` in the folder's own directory. `SharingPolicy.isAllowed(job)` walks from the job to the root; any "off" wins (FR-059).
- **Rationale**: `OptionalJobProperty` is the convention for jobs. Core has no property type for folders: `AbstractFolderProperty` belongs to the `cloudbees-folder` plugin, which core cannot depend on. A file in the folder's directory follows renames, moves and deletion.
- **Caveat**: A Pipeline `properties` step can replace job properties, so people who can edit a Jenkinsfile may remove the job-level setting. Folder and controller settings are not affected. Help text recommends the folder setting for multibranch projects.

## R9. Related builds

- **Upstream**: Follow `Cause.UpstreamCause.getUpstreamRun()` recursively. The cause stores only name and number, so a job recreated under the same name could be a wrong match. Reject an upstream build that started after its downstream build. `JobRenames` remembers until when each former name was used and by which job, so that a name in a cause means the job that had it when the downstream build was queued, even if another job has it now.
- **Downstream**: Core has no general index. `DependencyGraph` covers only `AbstractProject`, not Pipeline. **Decision**: `DownstreamIndex`, a `RunListener` that appends `job name, number, start time` to `shared-build-links-downstream.txt` in the upstream build's directory when a build with an `UpstreamCause` starts. Every edge read back is confirmed against the downstream build's own causes.
- **Builds older than the index**: The index records the time it was enabled. When a link with Related builds is created on an older build, one background scan covers builds started between that build and the enable time, up to 10,000 builds. The same happens when such a link is viewed and sharing was off in the meantime. Scans run one at a time in a thread of their own, not on the shared `Timer`. If it hits the bound, the list says that it is incomplete.
- **Set calculation**: Ancestors by breadth-first search upward. Descendants by breadth-first search downward from the shared build only. Never downward from an ancestor, so siblings cannot appear (FR-025). Bounds: 200 builds, depth 25. Beyond either, the page says the list is incomplete.
- **One set for listing and access**: `/related/...` matches the requested path against the permitted set, never by looking up a job by the supplied name. Hidden, unrelated and nonexistent builds take the same path to the same 404 (FR-027). It also resolves ambiguous paths where a job name is numeric.
- **Freshness**: The graph is cached for 60 seconds per shared build. Permission decisions, job settings and link state are checked on every request.
- **Permission** (FR-026): Evaluated at creation and when a job first appears, as `User.getById(id, false).impersonate2()`, and saved on the link per job. If the user is missing, `impersonate2` fails, or the result is a `LegitimateButUnknownUserDetails`, the build is hidden and nothing is saved, so a temporary realm outage does not become permanent.
- **Accepted limit**: A job that first appears after the sharer has left is not shown. This is what FR-026 asks for.

## R10. Console

- **Decision**: Read with `AnnotatedLargeText.writeRawLogTo` into our own `ConsoleAnnotationOutputStream`, starting from `ConsoleAnnotator.initial(run)`, then through `CauseLineFilter` and `ShareHtmlSanitizer`. The text download uses `PlainTextConsoleOutputStream` and the same cause filter.
- **Rationale**: `writeHtmlTo` reads the `X-ConsoleAnnotator` request header and deserializes it. Holders must not influence that (FR-013).
- **Masking** (FR-018): Credential masking happens when the log is written, so reading the same log gives the same masking.
- **Links**: `ShareHtmlSanitizer` is an allow-list. It keeps formatting tags and `class`, `style` and `title`; keeps `a href` only for absolute `http(s)` addresses outside the controller's root and resource root; removes all other tags but keeps their text. Of `display`, only `none` is kept, which core uses for hidden text. The same class handles the build description after the configured markup formatter has run. Core has no HTML sanitizer library, and adding one would change the class path for plugins.
- **Cause lines** (FR-019): Core prints `Started by upstream project "X" build number N` at the top of the log, which would bypass the causes rule. `CauseLineFilter` replaces the lines that the run's own `UpstreamCause`s print, unless the link may show that build. `SharedLinkCause.print` writes only general terms.
- **Offsets**: The progress route takes `start`. An offset in the middle of a line would defeat the line filter, so the server moves it to the start of that line. Negative or too large values are clamped.
- **Styles**: Annotator CSS is served by core behind Overall/Read. The router serves it combined at `assets/console.css`. Annotator JavaScript is not loaded.
- **Refresh**: Every 5 seconds while running, in our own small script. `progressive-text.js` depends on crumbs and the full layout.

## R11. Tests section

- **Decision**: Extension point `SharedTestResultSource` returning plain data. Core ships `JUnitTestResultSource`, which reads `hudson.tasks.test.AbstractTestResultAction` reflectively through the plugin class loader. Without the JUnit plugin the section does not apply.
- **Rationale**: Core cannot depend on the plugin. `AbstractBuild.getTestResultAction()` already loads this class the same way. The extension point lets the plugin take over later.
- **Limits**: `AggregatedTestResultAction` is excluded, since it contains other builds' results (FR-022). Details, stack traces and output are shown as text.

## R12. Artifacts and the download limit

- **Decision**: Own sender, `ArtifactSender`, using `run.getArtifactManager().root()` and `VirtualFile.open`. It never calls `toExternalURL` (FR-032) and does not use `DirectoryBrowserSupport`, which redirects to storage, offers zip files and glob patterns, and cannot count.
- **Path rules**: Decode each raw segment once. Refuse empty, `.`, `..`, backslash, NUL and absolute segments. Refuse symbolic links and `@tmp` directories, as `DirectoryBrowserSupport` does. Only regular files are served.
- **Response** (FR-031): `application/octet-stream`, `Content-Disposition: attachment` with `filename*`, `nosniff`, CSP `sandbox`, strong `ETag`, `Accept-Ranges: bytes`. No compression.
- **Ranges**: One range is supported. Several ranges in one request get 416 instead of the whole file, which would silently use a download.

**Accounting** (`DownloadLedger`, under a per-link lock):

1. The request needs `L` bytes of file `F` (path, size and modification time).
2. Use an unfinished download of `F` when `sent + reserved + L <= size + floor(size / 10)`. Otherwise start a new one if fewer than `limit` exist. Otherwise refuse.
3. Add `L` to `reserved` and save **before** sending any data.
4. Send in leases. Before each lease, save `sent` as if the whole lease had been sent. Lease size is `size / 64`, between 1 MiB and 64 MiB.
5. When the connection ends for any reason, set `sent` to the actual amount and release the rest.
6. A connection that broke down keeps its reservation until the server notices, which can take 30 seconds. A request for the rest of the same range that starts within what this connection has sent takes over its download and reservation, and the old connection sends nothing more. So resuming works at once and uses no further download.
7. A download is complete when the ranges sent cover the file. Completed and unfinished downloads both count towards the limit.

- **Checks against the spec**: Two simultaneous full requests with a limit of 1: the second needs more than the remaining 10%, so it is refused. Repeating all but the last byte: refused the second time. Many small pieces: bounded by the same total. After a crash, a reservation counts as sent only up to its last lease, so the limit holds and resuming still works for large files.
- **Range list**: Merged, at most 256 separate pieces. A request that would exceed that needs a new download.
- **Unlimited links**: Same accounting without refusal, keeping at most 100 unfinished entries.
- **Known limitation**: The server counts bytes handed to the network, not bytes received. When a small file is interrupted, data in network buffers can exceed the 10% allowance, and the resume is refused or uses another download. FR-034's ceiling is absolute, so this is documented instead of relaxed.
- **Remote storage**: Resuming skips to the offset by reading, because `VirtualFile` has no seek. Slower, but correct.

## R13. Run again

- **Decision**: `POST /share/<id>/rerun` schedules through `ParameterizedJobMixIn.scheduleBuild2` as `ACL.SYSTEM2`, with `SharedLinkCause`, a `ParametersAction` and a hidden `SharedLinkRerunAction`. The configured `QueueItemAuthenticator`s decide the build's identity, as for other triggers (FR-041).
- **Parameters**: Start from the job's **current** definitions. Each takes the shared build's value if present, otherwise its default. Only definitions whose class is exactly `StringParameterDefinition` or `ChoiceParameterDefinition`, and whose value is not sensitive, are editable. `TextParameterDefinition` is a subclass and stays read-only. Unknown names, non-editable names and choices not offered are all refused, and nothing is queued.
- **File parameters**: The uploaded file is not reliably reusable. If the shared build has one, Re-run is unavailable, with that reason.
- **Causes**: The shared build's upstream causes are not copied; doing so would make the new build look related to other builds.
- **Queue merging**: `Queue.scheduleInternal` merges a request into an equal queued item. `SharedLinkRerunAction` implements `Queue.QueueAction` with `shouldSchedule` returning true, so the holder's build is always separate.
- **Limits** (FR-043): Reserve a slot on the link under its lock, release the lock, schedule, and roll back if refused. The lock is never held while calling the queue, because queue listeners need it too. The build is matched to its slot by an id in `SharedLinkRerunAction`. `QueueListener.onLeft` handles cancellation; a startup check releases slots whose queue item no longer exists.
- **Request forgery exemption** (FR-044): `SharedLinkCrumbExclusion` matches exactly `/share/<43 characters>/rerun`. `CrumbFilter` passes a canonical path, so `..` tricks do not match.

## R14. Webhooks

- **Decision**: `WebhookClient` over `ProxyConfiguration.newHttpClientBuilder()` with redirects set to `NEVER`. Each address, and each redirect target, must pass `WebhookDestinations.check` first.
- **Rule**: `https`, no user info, port 443 unless an administrator approved another, host and path prefix on the list:

| Service | Host | Path starts with |
|---|---|---|
| Slack | `hooks.slack.com` | `/services/`, `/workflows/`, `/triggers/` |
| Teams | subdomains of `environment.api.powerplatform.com` | `/powerautomate/automations/direct/` |
| Google Chat | `chat.googleapis.com` | `/v1/spaces/` |

- **Teams**: Office 365 connectors (`*.webhook.office.com`) were due to be disabled in May 2026 ([Microsoft notice MC1181996](https://mc.merill.net/message/MC1181996?v=2)), and `logic.azure.com` trigger addresses moved to `environment.api.powerplatform.com` with a 30 November 2025 deadline ([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/5616429/power-automate-http-triggers-url-domain-change), [format example](https://dev.classmethod.jp/en/articles/aws-step-functions-teams-workflows-new-webhook-url/)). Only the current form is a default. These are secondary sources: check a freshly generated address before release.
- **Administrator entries**: Exact host with optional port and no wildcards. They may be internal, because that is a deliberate approval.
- **Redirects**: At most 3, and only 307 and 308 are followed, since others turn the `POST` into a `GET`. Any other redirect is reported as a failure.
- **Timeout**: 30 seconds for the entire attempt, including the body. At most 4 KB is read.
- **Cards**: Slack and Mattermost: `text` and `attachments`. Teams: Adaptive Card. Google Chat: `cardsV2`. Values are JSON-encoded, and Slack `&`, `<`, `>` are escaped so a label cannot mention a channel.
- **Secrets** (FR-049): Addresses are `Secret`s. Exceptions are reduced to a class of failure before logging, since their messages may contain the address. Recent addresses are in a `UserProperty`; the browser receives an entry id and a masked form.

## R15. Email

- **Decision**: Extension point `SharedLinkMailTransport`. Core ships `MailerMailTransport`, which calls the Mailer plugin's `MimeMessageBuilder` reflectively and sends the result. Email is offered only if Mailer is active, an SMTP host is set and a Jenkins URL exists.
- **Rationale**: Core no longer contains a mail library (`split-plugins.txt`). [`MimeMessageBuilder`](https://javadoc.jenkins-ci.org/plugin/mailer/jenkins/plugins/mailer/tasks/MimeMessageBuilder.html) returns a Jakarta `MimeMessage` from version 435 on.
- **Confirmed for Mailer 534** (the version in `test/pom.xml`): `setMimeType`, `setSubject`, `setBody`, `addRecipients(String)` and `buildMimeMessage` of `MimeMessageBuilder`, then `jakarta.mail.Transport.send`, with the class loader of that class as context class loader. A functional test guards the reflection.
- **Time limit** (FR-051): Mailer allows 60 seconds for each read, so sending runs in a separate pool of 4 threads and counts as failed after 30 seconds. The server may still accept a message that was given up on, so a recipient can rarely get it twice.
- **Validation** (FR-045): At most 20 addresses, one plain address each. Control characters, commas, semicolons, angle brackets and quotes are refused. The label may not contain control characters.

## R16. Delivery timing

- **Decision**: State saved on the link, run by `jenkins.util.Timer`. Attempts: first, then after 1, 5 and 15 minutes. On startup, unfinished deliveries are scheduled again.
- **Send when finished**: Triggered by `RunListener.onFinalized`, which also fires for aborted builds. After saving a waiting delivery, check again whether the build has finished, to close the race. At startup, waiting deliveries for finished builds are sent.
- **At most one sender**: A delivery is claimed under the link lock, and the link's state is checked immediately before each attempt (FR-051).

## R17. Settings and lifetime

- **Decision**: `ShareConfiguration extends GlobalConfiguration` with `@Symbol("sharedBuildLinks")`, in the Security category. **Manage Jenkins → Shared Build Links** is a `ManagementLink` holding the list and a link to the settings.
- **On for new, off for upgraded** (FR-058): Decided once, on first start without a saved setting. "New" means `InstallUtil.getLastExecVersion()` reports no earlier version, read in an initializer before `saveLastExecVersion()` runs. The result is saved at once. If it cannot be determined, the feature is off. Installations that skip the setup wizard are covered, which `InstallState.NEW` would miss.
- **Expiry**: Always checked as the earlier of the saved expiry and `base + maximum`, where base is creation or last extension. Lowering the maximum also rewrites saved expiries, so raising it later does not bring links back.
- **Custom date**: Converted to a number of whole days from today in the user's time zone, then handled like a preset.
- **Records**: `AsyncPeriodicWork`, daily, removes records 90 days after expiry or revocation (FR-061).

## R18. Resource root URL

- **Decision**: `ResourceDomainFilter` additionally accepts `/share/...` and the few static files link pages use, matched exactly under `Functions.getResourcePath()`. Links use the resource root when it is set (FR-004).
- **Rationale**: Untrusted content is then on an origin without a Jenkins session. The other rules of that domain are unchanged. The help text that says the domain serves only static files is updated.

## R19. Reuse of content

- **Decision**: `ShareContentCache`, a Guava cache (already used by `Queue` and `UserDetailsCache`) limited to 32 MB by weight, for finished builds only. It holds build-level fragments: test results, artifact listing and base summary data. Lifetime 10 minutes from writing.
- **Key**: Build, start time, fragment, and a hash of description and display name (FR-064).
- **Never cached**: Labels, sections, counts, permitted causes, related lists, parameters, rendered pages, console text. They are added per request after the gate, so one link's data cannot reach another. Console text is streamed.
- **Alternatives**: Caching rendered pages per link. Rejected: 40 links would hold 40 copies, and counts would be stale.

## R20. Logging, events, statistics

- **Decision**: `SharedLinkListener` extension point (like `SecurityListener`) with created, extended, revoked, delivered and re-run events, carrying the reference and never the id. A core listener logs them at INFO; views and downloads at FINE.
- **Statistics**: `SharedLinks extends Telemetry` with counts only. Telemetry is a time-limited trial by design, so it needs an end date; proposed 12 months from release.
- **View count**: One per successful HTML or JSON page. Not counted: console refreshes, assets, errors. Kept in memory and saved every minute; a crash may lose the last minute of views. Download counts are always saved first.

## R21. Interface text

- **Decision**: `Messages.properties` and Jelly properties files. The first 8 languages: German, Spanish, French, Italian, Japanese, Brazilian Portuguese, Swedish and Traditional Chinese, the best covered in core. Others, including Simplified Chinese (maintained in a plugin), follow the normal process.
