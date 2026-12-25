# Phase 0 Research: Shared Build Links

**Feature**: `001-shared-build-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the spec and from what the repository actually contains. Items marked **CONFIRM** are the ones a reviewer should look at first, because they change what ships from this repository.

## What the repository gives us (facts checked in the checkout)

| Area | Finding | Where |
|------|---------|-------|
| Build | Maven multi-module (`core`, `war`, `test`, `cli`, `bom`, `websocket/*`, `coverage`), version `2.591-SNAPSHOT`, JDK 21 or 25 | `pom.xml`, `CONTRIBUTING.md` |
| Web | Stapler + Jelly views beside classes under `core/src/main/resources`, `Messages.properties` via localizer | `core/` |
| Frontend | ES modules bundled by webpack from `src/main/js`, SCSS in `src/main/scss`, Vitest tests in `src/test/js`, yarn 4 | `package.json`, `webpack.config.js` |
| Tests | Unit tests in `core/src/test/java`; functional tests in `test/src/test/java` with JUnit 5 `@WithJenkins` + `JenkinsRule`; security regression tests live in `test/src/test/java/jenkins/security` | `test/` |
| Unauthenticated endpoints | `UnprotectedRootAction` (e.g. `ResourceDomainRootAction`, `HealthCheckAction`) | `core/src/main/java/jenkins/security/` |
| User-content domain | `ResourceDomainConfiguration` + `ResourceDomainFilter`; the filter answers 404 for every path on that domain except `/static-files/` and a few icons | `jenkins/security/ResourceDomainFilter.java` |
| User-content protections | `DirectoryBrowserSupport` sets the sandbox CSP (`DEFAULT_CSP_VALUE`) on the main domain | `hudson/model/DirectoryBrowserSupport.java` |
| Run permissions | `Run.PERMISSIONS` group with `DELETE`, `UPDATE`, `ARTIFACTS` (the last one switched on by a flag through `Permission.enabled`) | `hudson/model/Run.java` |
| Disabled permissions | `ACL` walks `impliedBy` while a permission is not `enabled` | `hudson/security/ACL.java` |
| Build page | Classic sidebar actions; new build page (behind `NewBuildPageUserExperimentalFlag`) takes `Action`s with `getGroup()`/`getEvent()` (`DialogEvent`, `LinkEvent`) for the "⋯" menu and `jenkins.model.Tab` for tabs | `jenkins/model/run/KeepRunAction.java`, `jenkins/run/*Tab*.java`, `hudson/model/Job.java#getJobTabs` |
| Causes | `Cause.UpstreamCause` gives the upstream direction; **there is no reverse (downstream) index for arbitrary `Run`s** — only `AbstractBuild` has fingerprint-based lookups | `hudson/model/Cause.java`, `AbstractBuild.java` |
| Console | `Run.getLogText()` → `AnnotatedLargeText` (`writeHtmlTo`, `doProgressiveHtml`, `writeLogTo`) with no permission check of its own | `hudson/console/AnnotatedLargeText.java` |
| Parameters | `StringParameterDefinition`, `TextParameterDefinition`, `ChoiceParameterDefinition`, `PasswordParameterDefinition`, `FileParameterDefinition`, `ParameterValue#isSensitive`, `ParameterizedJobMixIn.scheduleBuild2(job, quiet, actions…)` | `hudson/model/`, `jenkins/model/ParameterizedJobMixIn.java` |
| Outbound HTTP | `ProxyConfiguration.newHttpClientBuilder()` / `newHttpRequestBuilder(URI)` (java.net.http, proxy-aware) | `hudson/ProxyConfiguration.java` |
| Secrets | `HMACConfidentialKey` (keyed MAC), `hudson.util.Secret` (encrypted at rest) | `jenkins/security/`, `hudson/util/` |
| Settings / admin UI | `GlobalConfiguration`, `ManagementLink`, `OptionalJobProperty` | `jenkins/model/`, `hudson/model/` |
| CLI | `hudson.cli.CLICommand` subclasses with args4j (`SetBuildDescriptionCommand`) | `hudson/cli/` |
| Lifecycle | `RunListener` (`onInitialize`, `onCompleted`, `onDeleted`), `ItemListener` (`onDeleted`, `onLocationChanged`) | `hudson/model/listeners/` |
| Usage statistics | `jenkins.telemetry.Telemetry` extension point | `jenkins/telemetry/` |
| Install state | `InstallUtil.getLastExecVersion()` returns `1.0` on a new install | `jenkins/install/InstallUtil.java` |
| Not in core | Test results (`junit` plugin), mail (`mailer` plugin), folders (`cloudbees-folder`), credentials parameters. All four are **test-scope** dependencies of the `test` module only. Caffeine is excluded from core. | `test/pom.xml`, `core/pom.xml` |
| Constitution | `.specify/memory/constitution.md` is the unfilled template | `.specify/memory/` |

---

## R1. Where the feature lives

- **Decision**: Jenkins core, in a new package `jenkins.share` (`core/src/main/java/jenkins/share`, views in `core/src/main/resources/jenkins/share`), with small edits to `hudson.model.Run` (permission), `jenkins.security.ResourceDomainFilter` (path allowance), `webpack.config.js` and the localizer bundles. New types are `@Restricted(NoExternalUse.class)` unless listed in [contracts/extension-points.md](./contracts/extension-points.md); those are `@Restricted(Beta.class)` with `@since TODO`.
- **Rationale**: The request is to build in this repository. The feature needs a `Run` permission, a root URL, build-page and job-page entries and a change to the resource-domain filter, all of which are core.
- **Alternatives considered**: A separate plugin — rejected because it is outside this repository and cannot change `ResourceDomainFilter` or add to `Run.PERMISSIONS`. Spreading classes over existing packages (`hudson.model`, `jenkins.security`) — rejected; one package keeps the access-restriction surface reviewable.

## R2. Tests and Email depend on things core does not have — **CONFIRM**

- **Decision**: Core defines two small extension points and ships no implementation of either:
  - `SharedTestResultsProvider` — "does this build have test results; give me the summary and the cases for this build".
  - `SharedLinkMailer` — "is outgoing mail configured; send this message to these addresses".
  
  With no provider installed, Tests is greyed out (FR-006: the build "has no test results" as far as the controller can tell) and email is not offered (spec edge case "Mail service not installed or not configured"). The `test` module carries test-scope implementations backed by the `junit` and `mailer` plugins that are already test dependencies, so the Tests and Email behaviour is exercised end-to-end in this repository.
- **Rationale**: Test results and mail are owned by the `junit` and `mailer` plugins. Core cannot depend on plugins. An extension point is how core lets a plugin contribute.
- **Consequence to confirm**: After this repository's change alone, users get Summary, Console, Artifacts, Related builds, Re-run and chat delivery. **Tests and Email become available to users only when the `junit` and `mailer` plugins ship an implementation** (two small follow-up changes outside this repository; the test-scope implementations here are the reference).
- **Alternatives considered**: Reflection into plugin classes from core — brittle and against core conventions. Adding a mail client to core — the spec says mail "is not provided by this feature". Moving `junit` types into core — far out of scope.

## R3. Folder-level "sharing off" without the folder plugin

- **Decision**: One extension point `SharingRestriction` answers "is sharing switched off at this item?". Validity checks walk from the job up through every parent `Item`. Core implementations:
  - Jobs: `DisableSharingJobProperty` (an `OptionalJobProperty`), shown on the job configuration page as "Don't allow sharing builds of this job".
  - Any other `AbstractItem` that is an `ItemGroup` (folders, multibranch projects, organisation folders): a `TransientActionFactory<AbstractItem>` adds a "Shared links" action whose page has the same switch, guarded by `Item.CONFIGURE` and POST. The flag is stored in `shared-build-links.xml` in the item's own directory, so it moves with a rename or move and is deleted with the item.
- **Rationale**: Core has `ItemGroup` but no folder property mechanism; the folder plugin's configuration page cannot be extended from core. A per-item file in the item's directory needs no bookkeeping on rename.
- **Alternatives considered**: A central map keyed by full name — needs rename tracking and can drift. Leaving folders to the folder plugin — FR-066 would not be met from this repository.

## R4. Link identifier, reference and storage

- **Decision**:
  - **Identifier (secret)**: 32 bytes from `SecureRandom`, base64url without padding (43 characters, 256 bits). Never stored. The record keeps `tokenMac = HMAC-SHA-256(key, identifier)` using an `HMACConfidentialKey`; lookup is a map from MAC to link.
  - **Reference (not secret)**: an independent random 80-bit value, base32 (16 characters). It is what lists, logs, events and management addresses use. It is not derived from the identifier.
  - **Retention for pending delivery (FR-010 exception)**: when "Send when finished" or a retry is outstanding, the identifier is kept in that delivery record as a `Secret` and erased when the delivery succeeds or finally fails.
  - **Address shown once**: the full address is returned by the create response only. Nobody, including the sharer, can retrieve it later; "Share again" makes a new one.
  - **Store**: one XStream file per link at `$JENKINS_HOME/shared-build-links/links/<reference>.xml`, written with `XmlFile` (atomic), loaded into memory in an `@Initializer(after = JOB_LOADED)`. In-memory indexes: by MAC, by reference, by job full name → build number. View counters are batched and flushed by a `PeriodicWork` (and on shutdown); everything that affects access (revocation, expiry, download accounting, confirmed jobs) is written synchronously.
- **Rationale**: Someone who reads `JENKINS_HOME`, a backup or a support bundle must not be able to open links (FR-010). A central store allows lookup by identifier without loading builds (builds are lazily loaded), and allows controller-wide listing for the administration page.
- **Alternatives considered**: Storing links in `build.xml` as a `RunAction` — lookup by identifier would need every build loaded. Plain SHA-256 — a keyed MAC costs nothing more and makes the stored value useless off the controller. Reversible encryption of every identifier so the sharer can re-copy — contradicts FR-010's "MUST NOT allow … to reconstruct".

## R5. Serving holders: routing, isolation and the user-content domain

- **Decision**:
  - `SharedBuildLinkRootAction implements UnprotectedRootAction` with URL name `share`. `getDynamic(identifier)` resolves the link, runs the validity check (R6) and returns a `HolderView` facade, or throws the 404 / 410 response.
  - The facade and everything reachable from it expose **only view-model objects** built for that link (plain values, no `Run`, `Job`, `User`, `Api` or `DirectoryBrowserSupport` instances). Model objects are read under `ACL.as2(ACL.SYSTEM2)` inside the facade and never handed to Stapler, so no URL below `/share/<identifier>/` can be routed into the controller's object graph (FR-024).
  - Every web method on the facade starts with `require(Section.X)`. A missing section and an unknown path give the same 404 body and headers (FR-023).
  - **Statuses**: unknown identifier → 404 (the controller's ordinary not-found page); revoked / expired / switched off → 410 with a fixed short page; build or job deleted → 404 (the link is deleted with it, FR-033).
  - **Addresses (FR-011)**: when a resource root URL is configured, link addresses are `<resource root>/share/<identifier>/`. `ResourceDomainFilter` gains `/share/` as an allowed prefix. On the main domain `/share/<identifier>/…` redirects to the resource domain when one is configured.
  - **Page chrome**: holder pages do not use `l:layout` (it renders header, search, login link, sidebar and loads bundles that call authenticated endpoints). They use a dedicated minimal page template in the feature's package that loads the Jenkins stylesheet and one small script bundle by absolute URL from the main root URL, because the resource domain serves nothing but `/static-files/` and `/share/`.
  - **Headers on every holder response**: `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` (plus the `robots` meta tag), `X-Content-Type-Options: nosniff`, `X-Frame-Options: deny`, and a CSP that permits only the main root URL for style and script.
  - **Files (FR-026)**: artifacts are sent with `Content-Disposition: attachment` and the original file name, the content type from the file name, `nosniff`, and `DirectoryBrowserSupport`'s sandbox CSP when the request arrives on the main domain. Nothing a build produced is rendered inline as HTML.
- **Rationale**: This is the same isolation the controller already gives user content for signed-in users, and it keeps session cookies of the main domain away from holder pages. A facade of values is the only way to make "nothing else is reachable" hold by construction rather than by a block list.
- **Alternatives considered**: Impersonating the sharer for the request (as `ResourceDomainRootAction` does) — breaks G4 when the sharer leaves and would expose everything the sharer can see. Returning the real `Run` wrapped in a filter — Stapler getters and actions contributed by plugins would be reachable. Allowing `/static/…` on the resource domain — that prefix resolves to any controller URL.
- **To verify during implementation**: cross-origin loading of the stylesheet and bundle from the main root URL under the chosen CSP, in the functional test that configures a resource domain (pattern in `ResourceDomainTest`).

## R6. Validity is evaluated on every request, before anything else

- **Decision**: One method, `LinkValidity.check(link, now)`, is the only way to obtain a usable link. In order: preview/kill switch on; feature enabled; link not revoked; `now < expiry`; `now < lastSetAt + currentMaximumLifetime` (FR-029); job resolves and build exists; `SharingRestriction` clear on the job and each ancestor. It runs at the top of `getDynamic`, i.e. for pages, JSON, downloads, console polls, re-run submit and re-run status. No result of this check is cached.
- **Rationale**: G3 and SC-004 require the very next request to fail. All inputs are in memory (settings, link record, item tree), so the check is cheap enough for SC-007.
- **Alternatives considered**: Caching validity for a few seconds — rejected, the spec says validity is never stale.

## R7. Reusing prepared content without leaking between links (FR-025, SC-007)

- **Decision**: A small in-memory cache holds **per-build, per-section fragments** for finished builds only: the summary model, the test summary model, the artifact listing, the parameter form model. Key = build identity + section + locale; lifetime 10 minutes; bounded size; entries for a build are dropped when it is deleted. A page or JSON answer is assembled per request, after R6, by taking only the fragments for sections that link includes and adding the link's own data (label, downloads used, re-run state), which is never cached. Related-build lists, cause rendering and anything depending on the link's confirmed jobs are computed per request. Console text is not cached; it is streamed from the log file.
- **Rationale**: Cache entries contain no link data and are selected by the requesting link's own section set, so a narrower link cannot receive a wider link's content. Forty links to one finished build share the same few fragments.
- **Alternatives considered**: The PRD's whole-page cache per build — the cause of the leak and the revocation lag the spec calls out. A cache per link — no sharing, no benefit. Caffeine — excluded from core; a `ConcurrentHashMap` with timestamps and a size bound is enough.

## R8. Permission model

- **Decision**:
  - New `Run.SHARE` in `Run.PERMISSIONS`, scope `RUN`, implied by `Run.UPDATE`, **not enabled by default**.
  - Setting "Only users explicitly granted Run/Share may share" (default off). Off: the check is `Item.READ` on the build. On: `Run.SHARE.setEnabled(true)` so authorization strategies show it, and the check is `Run.SHARE`.
  - A single helper `SharingPermissions.checkCanShare(run)` is used by the dialog, REST, CLI, link list, Extend and Share again. It first rejects `ACL.isAnonymous2(...)` (FR-003), then applies the rule above.
  - Section rules at create/extend (FR-007): Artifacts needs `Run.ARTIFACTS` on the build; Re-run needs `Item.BUILD` on the job; any section needs to be enabled controller-wide.
  - Job owner = `Item.CONFIGURE` on the job. Administrator = `Jenkins.ADMINISTER`.
- **Rationale**: If `Run.SHARE` were implied by `Item.READ`, matrix-style strategies would grant it to every reader for ever and FR-002's "administrators can remove that default" could not be met. The `enabled` flag is the existing pattern (`Run.ARTIFACTS`). A direct check of the disabled permission falls back to `Run.UPDATE`, which fails safe.
- **Alternatives considered**: Always-enabled permission that administrators must grant — breaks "granted by default to everyone who can read". A system property like `hudson.security.ArtifactsPermission` — FR-002 wants an administrator setting, not a restart.

## R9. Download limits that hold under any request pattern (FR-034 – FR-039, SC-006)

- **Decision**: Artifacts are served by the feature's own range-aware handler (single `Range: bytes=a-b`, `206`, `Accept-Ranges`, `ETag`/`If-Range`), reading through `ArtifactManager.root()` (`VirtualFile.open()`), not through `DirectoryBrowserSupport`.

  When a link has limit *N*, accounting is by **download ticket**:
  - A ticket belongs to one link and one artifact (path, length, last-modified). Opening a ticket uses one download; `downloadsUsed` = tickets opened. A ticket can only be opened while `downloadsUsed < N`.
  - A ticket records which byte ranges have been sent or are being sent. A request is admitted against the link's open ticket for that file if the bytes it asks for are new, or if the bytes already covered that it asks for again fit in the ticket's **repeat allowance** of `floor((length − 1) / (N + 1))` bytes in total.
  - If the request does not fit and a new ticket can be opened, it opens one (another download used). Otherwise it is refused **before any byte is sent** with the "downloads have been used" answer.
  - Admission, ticket opening and range reservation happen under one per-link lock and are persisted before the first byte is written. When a transfer ends, bytes reserved but not sent are released.
  - With no limit there are no tickets; downloads are only counted for display. The zip bundle is offered only then (FR-038).
- **Why the limit holds**: per ticket, bytes sent ≤ length + allowance, and *N* × allowance < length, so *t* tickets on a file can never add up to *t* + 1 full copies; at most *N* tickets exist per link. Concurrency cannot help because admission is serialised and counts in-flight bytes. Stopping short of the end does not help because the download was counted when the ticket opened.
- **Why resume costs nothing extra**: a resumed request asks for bytes not yet sent (plus at most what was lost in transit, which the allowance covers — 750 MB for a 3 GB file with limit 3), so it lands on the same ticket.
- **Crash behaviour**: reservations are persisted as sent, so after a restart the accounting can only be stricter, never looser.
- **Alternatives considered**: The PRD's "count when the last byte is sent" — unlimited copies by parallel requests or by never fetching the last byte. Counting every request — breaks resume (FR-036). Strict "each byte once" — breaks resume when bytes were written to the socket but never arrived.

## R10. Related builds (FR-040 – FR-046)

- **Decision**:
  - **Upstream**: follow `Cause.UpstreamCause` (job full name + build number) recursively.
  - **Downstream**: a new persistent `DownstreamIndex` maintained by a `RunListener` (`onInitialize`: record an edge for each `UpstreamCause`; `onDeleted`: remove) and an `ItemListener` (rename/move/delete). It is always maintained, whether or not the feature is on, so it is populated by the time an administrator enables sharing.
  - **Membership (FR-042)**: a requested `related/<job full name>/<number>/` is served only if a bounded breadth-first walk from the shared build over upstream and downstream edges reaches it, passing only through builds that may be shown (FR-043). The walk is capped (2,000 builds visited); hitting the cap answers "not found". Not connected, not confirmed, sharing off, unknown job and unknown build all give the same 404.
  - **Confirmed jobs (FR-043, FR-016)**: at create and at extend, running as the sharer, every job connected at that time that the sharer can `Item.READ` is added to the link's `confirmedJobs` (this is done whether or not Related builds is selected, because Summary causes need it). Later, when a walk meets an unconfirmed job, the sharer's `User` is impersonated (`User.impersonate2()`); if the account still exists and has `Item.READ`, the job is added and saved; otherwise the build is skipped and the walk does not continue through it.
  - **Address parsing**: the path after `related/` is split at its last segment (the build number, digits only); the rest is the job full name, resolved with `Jenkins.getItemByFullName(name, Job.class)` under SYSTEM and then compared with the walk's result. Nothing else is resolved from that path.
  - **Rename**: `confirmedJobs` and the index are updated on `onLocationChanged`.
  - **Lists**: 100 per direction, with a "more exist" flag (FR-046).
- **Limitation to confirm — CONFIRM**: downstream builds that started **before this version was installed** are not in the index and will not be listed (their upstream chain still works, because that comes from the builds' own causes). A back-fill would have to load every build on the controller, which conflicts with SC-007; it is left out.
- **Alternatives considered**: Scanning candidate jobs' builds per request — loads builds and competes with the controller's real work. `AbstractBuild.getDownstreamBuilds` — freestyle only, fingerprint-based. Resolving the address and showing whatever it names (the PRD) — the G1 hole the spec closes.

## R11. Console and JSON

- **Decision**:
  - **Console**: finished build → rendered into the page on the server with `AnnotatedLargeText.writeHtmlTo`, no script (FR-019 "static"). Running build → the page's script calls `<link>console/progressiveHtml` every 5 seconds until the response says the log is complete. Plain text at `<link>console/text`. Same log file and same annotators as the build page, so masking is identical (FR-017).
  - **JSON (FR-020)**: `<link>api/json` is written by the feature from the same view model as the page. It does not use Stapler's `Api`/`@Exported`, so `tree`, `depth`, `xpath`, `wrapper` and `jsonp` do not exist. `api/xml` and `api/python` are 404.
- **Rationale**: The general-purpose API exporter is exactly what FR-020 forbids.
- **Note**: console annotations may contain hyperlinks into the controller (for example to a user or another job). They are kept, as FR-017 asks for the same annotations; they lead to the normal login-protected pages.

## R12. Run again (FR-047 – FR-054)

- **Decision**:
  - Submit is `POST <link>rerun/submit` only; GET of any address never queues (FR-048). The form carries no ambient authority (the identifier in the address is the credential), so the POST is exempted from the crumb with a `CrumbExclusion` limited to that one path shape; there is no session to forge against.
  - Parameter set = the job's **current** `ParametersDefinitionProperty`. For each definition: if its class is exactly `StringParameterDefinition`, `TextParameterDefinition` or `ChoiceParameterDefinition` and the shared build's value is not sensitive, the holder sees and may change it; submitted values go through the definition's own `createValue(String)` and choice membership check. Every other definition takes the shared build's value of the same name if present, otherwise its default. Names the job does not define and non-editable names in the submission are ignored.
  - Queued with `ParameterizedJobMixIn.scheduleBuild2(job, 0, new CauseAction(new SharedLinkCause(label, sharerId, reference)), new ParametersAction(values))` under SYSTEM. `SharedLinkCause.getShortDescription()` is "Started through shared link '<label>' (created by <sharer>)"; the label is escaped where causes are rendered as HTML.
  - Limits: refused while the link's last re-run is still queued or building; refused beyond the administrator's per-link 24-hour count (default 10). Refused when the job is not buildable or the section is off.
  - `<link>rerun/status` returns only the new build's number (once it has one) and result.
- **Alternatives considered**: Delegating to `doBuildWithParameters` — it accepts every parameter type and checks `Item.BUILD` for the anonymous caller. Requiring a crumb — holders have no session and `/crumbIssuer` is not reachable on the resource domain.

## R13. Delivery (FR-055 – FR-060)

- **Decision**:
  - **Chat**: `WebhookSender` builds a client from `ProxyConfiguration.newHttpClientBuilder()` with redirects set to *never* and follows redirects itself, at most 5, re-validating every hop. A destination is permitted only if the scheme is `https`, there is no user-info, the port is the default (or the one named in the list entry) and the host matches an entry in the administrator's list (exact host, or `*.suffix`). The whole exchange has a 30-second deadline. A non-permitted first hop or redirect target is never contacted; the sharer sees "destination is not permitted" (and, for a redirect, that the redirect was not followed).
  - **List entries** carry a host pattern and a message format (Slack, Microsoft Teams, Mattermost, Google Chat). Defaults: `hooks.slack.com` (Slack), `*.webhook.office.com` (Teams), `chat.googleapis.com` (Google Chat).
  - **Send test**: authenticated POST, `checkCanShare`, per-user in-memory limit of 10 per minute; the answer is the status code and the first 2,000 characters of the response body, returned as a JSON string and inserted with `textContent`.
  - **Send when finished**: `RunListener.onCompleted` (fires for every result including aborted). Failures retry after 1, 5 and 15 minutes with `jenkins.util.Timer`; delivery state is persisted and pending deliveries are rescheduled at start-up.
  - **Secrets**: webhook addresses are `Secret`s in the link's delivery record and in a `UserProperty` holding the user's last five; everywhere else only the host is shown.
  - **Email**: through `SharedLinkMailer` (R2), at most 20 addresses, each validated syntactically.
- **Note**: the allow-list is by host name. A listed name that an administrator points at an internal address is the administrator's decision; the feature does not second-guess name resolution.
- **Alternatives considered**: Letting the client follow redirects — cannot be checked per hop. Blocking by resolved IP ranges instead of a list — the spec asks for an administrator-managed list, and deny-lists are routinely bypassed.

## R14. Settings, defaults and the preview switch

- **Decision**: `SharedBuildLinksConfiguration extends GlobalConfiguration` holds the settings in its own file; it is edited on the **Manage Jenkins → Shared Build Links** page (`ManagementLink`, Security category, `Jenkins.ADMINISTER`), not on the general system page. First-time default for "enabled": on when `InstallUtil.getLastExecVersion()` reports a new installation, otherwise off; the result is saved immediately so later upgrades do not flip it. A system property `jenkins.share.SharedBuildLinks.AVAILABLE` (read through `SystemProperties`) gates the whole feature for the design-partner preview and stays afterwards as an escape hatch; when false, no UI is contributed and every link answers "no longer available".
- **To verify during implementation**: the timing of `getLastExecVersion()` relative to extension loading on a fresh `JENKINS_HOME` (the functional test uses a real start-up via `RealJenkinsExtension`/`JenkinsSessionExtension` if `JenkinsRule` hides it).

## R15. Records, audit and usage statistics

- **Decision**: `SharedBuildLinkListener` extension point (`onCreated`, `onExtended`, `onRevoked`, `onDelivered`, `onRerun`) receiving an immutable event with reference, job full name, build number, acting user id, sections and time — never the identifier, never a full webhook address. The feature logs the same fields at `INFO` through `java.util.logging`. A `Telemetry` implementation reports only: links created per week, counts per section, counts per delivery type, share of links opened at least once.

## R16. Testing approach

- **Decision**: Unit tests in `core/src/test/java/jenkins/share` for pure logic (identifier/MAC, lifetime arithmetic, ticket accounting, destination matching, parameter merging, related-walk on an in-memory graph). Functional tests in `test/src/test/java/jenkins/share` with `@WithJenkins`, `MockAuthorizationStrategy` and a `WebClient` without credentials for the holder. Each security property of the spec gets a named test (see [quickstart.md](./quickstart.md)). Frontend logic that is more than wiring (console polling stop condition, dialog section state) gets Vitest tests in `src/test/js`. An ATH test for the dialog is a follow-up in the ATH repository, as `CONTRIBUTING.md` asks for UI changes.

---

## Outstanding items for a reviewer

All Technical Context unknowns are resolved. These decisions were taken without a reviewer and deserve a look:

1. **R2** — Tests and Email reach users only once `junit` and `mailer` implement the new extension points.
2. **R10** — downstream builds older than the upgrade are not listed.
3. **R4** — the link address cannot be shown again after creation, even to its sharer.
4. **R8** — "remove the default" is one administrator setting that turns Run/Share into an explicitly granted permission.
5. The spec's own "Decisions that differ from the PRD" list is still awaiting PM / engineering-lead confirmation; this plan follows the spec as written.
