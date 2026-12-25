# Research: Shared Build Links

All Technical Context unknowns are resolved; no NEEDS CLARIFICATION remain. Decisions were taken without user input and are recorded here.

## R-1 Where to implement
- **Decision**: In Jenkins core, package `jenkins.share`, as an `UnprotectedRootAction` (`urlName = "share"`) plus extensions.
- **Rationale**: Spec requires `<root>/share/<id>/`, a core permission (FR-046), a `Cause`, crumb exemption and Manage Jenkins page; all are core concepts. Matches the spec's "from 2.545" core rollout and `-Djenkins.share.ShareLinks.enabled` flag.
- **Alternatives**: A bundled plugin (cannot add a core permission cleanly, and URL space/crumb handling are core).

## R-2 Request authorisation model (FR-013–016)
- **Decision**: `ShareRootAction.getDynamic(id)` resolves the id to a `ShareLink` via hashed index, calls `ShareLinkState.evaluate(link)` first (feature enabled, not revoked, not expired incl. lowered maximum, job/folder switch on), and returns a `ShareLinkView` or a 404/410 response. `ShareLinkView` exposes a fixed set of Stapler-visible methods per section; it never returns the `Run` or `Job` as a Stapler node. Requests run as the normal anonymous user; data is read with `ACL.as2(SYSTEM2)` only inside narrow helper methods that return plain value objects.
- **Rationale**: Prevents the Stapler "walk the object graph" escape implied by PRD §7.2. Unknown id and gone are distinguished only as in spec; id lookup uses a hash map on a SHA-256 of the id so timing doesn't reveal near-matches.
- **Alternatives**: `ACL.impersonate(sharer)` (violates FR-013/024); impersonate SYSTEM and delegate to `Run` (graph exposure).

## R-3 Identifier and reference
- **Decision**: 32 random bytes from `SecureRandom`, URL-safe Base64 (256 bits). Log/audit reference = first 8 hex chars of SHA-256(id). Files are named by the full SHA-256 hex, so the id is never on disk in clear.
- **Rationale**: FR-005, SC-009.
- **Alternatives**: UUID (122 bits, too few).

## R-4 Persistence
- **Decision**: One XStream XML file per link (`XmlFile`, atomic write) in `$JENKINS_HOME/share-links/`, in-memory index loaded at startup, per-link lock striping for counters. Revocation is persisted before the call returns. Settings via `GlobalConfiguration` (`jenkins.share.ShareLinks.xml`). Webhook URLs stored as `Secret`.
- **Rationale**: Matches Jenkins storage conventions; survives restart (edge case); deleting a build/job maps to deleting files. Per-file writes avoid rewriting a large global file on each download/view.
- **Alternatives**: Single XML file (contention, write amplification); database (none in core); storing in the build directory (breaks job rename/move semantics and unlinks on build discard only).

## R-5 Link-to-build binding and rename/move
- **Decision**: Store `jobFullName` plus the job's stable identity via `Item` "renamed/moved" callbacks (`ItemListener.onLocationChanged`) which update all links with that prefix; build identified by number plus `Run.getId()`. `onDeleted` for items and `RunListener.onDeleted` delete links.
- **Rationale**: FR-026, US4-7.

## R-6 Caching (FR-015/016, SC-005)
- **Decision**: State check always before cache. Cached values (console tail HTML, JSON of finished builds) keyed by `(linkRef, section set, settingsVersion, path)`; finished-build entries only, bounded Caffeine-free `LinkedHashMap` LRU (≤ 64 entries by size, soft-limited bytes). Never share entries across links.
- **Rationale**: Satisfies "caching must not change what any link shows". Link-private keys give up cross-link reuse but 40 links on one build is cheap since content is derived from the same `Run` data. Responses send `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`.
- **Alternatives**: PRD's build+path key (leaks section differences).

## R-7 Console and annotations (FR-009)
- **Decision**: Reuse `Run.getLogText()`/`AnnotatedLargeText` and console annotators with an `Item.READ`-free path, streamed with `writeLogTo`/`doProgressiveHtml`, after the link's own state check. Masking (`SecretPatterns`, `MaskPasswordsFilter` equivalents) comes from the same log pipeline. Plain-text download via `writeRawLogTo`. Auto-refresh by a small JS poller (5 s) that stops once `X-More-Data` is false.
- **Rationale**: Same output as the build page; no buffering for huge consoles.

## R-8 Artifact serving and content safety (FR-027–031)
- **Decision**: Reuse `DirectoryBrowserSupport`-style serving through a custom `ShareArtifactServer` that forces `Content-Disposition: attachment; filename*=UTF-8''…`, applies Jenkins' sandbox CSP headers, honours `Range`, and uses the resource-domain redirect when `ResourceDomainConfiguration` is set (the resource URL then carries a signed, link-scoped, short-lived token validated against the link state). Directory traversal blocked by `VirtualFile` normalisation and artifact-list membership.
- **Rationale**: Same-or-stricter restrictions than user content.

## R-9 Per-job/folder off switch (FR-025)
- **Decision**: `ShareOffProperty` as a `JobProperty` for jobs; for folders, a `ShareOffFolderProperty` is not possible in core (no folder type), so a general `ItemGroup`-agnostic metadata is stored through `ShareLinks` keyed by full name (set via a "Sharing" section in the job/folder sidebar action `ShareSettingsAction`, permission `Item.CONFIGURE`). Evaluation walks the parent chain via `Item.getParent()`.
- **Rationale**: Works for any `ItemGroup` including Folders-plugin folders without depending on it; keyed storage follows rename/move via R-5.

## R-10 Download counting (FR-028/029)
- **Decision**: `DownloadLedger` per (link, artifact path) keeps a merged interval set of delivered byte ranges (counted when bytes are written to the socket, flushed on completion/abort), the file's length and mtime/size fingerprint, and a `completedCount`. When the interval set covers [0,length) the ledger increments `used`, then resets coverage. A request starts only if `used + inFlightWholeFileClaims < limit`; for limit N a "claim" is acquired under the link lock when a request could complete the file, and released on abort. Near-complete repeated fetches accumulate in the same coverage, so they cannot avoid counting. Whole-file `Range` or plain GET both claim.
- **Rationale**: Closes the range-splitting bypass the spec calls out; concurrency-safe under one lock per link; resumes cost one.
- **Alternatives**: Count on last byte (bypassable); count at request start (penalises resume, violates FR-028).

## R-11 Run again (FR-032–037)
- **Decision**: `RerunHandler.doRerun` (POST) takes only string/choice overrides, loads the original `ParametersAction`, replaces permitted values (choice validated with `ChoiceParameterDefinition.getChoices()`), keeps all others incl. `PasswordParameterValue`, and schedules via `Jenkins.getQueue().schedule2` with `CauseAction(new ShareLinkCause(...))`, as the Jenkins-wide triggering authorization (`Queue.Item` authentication is the default, stated in the dialog). Limits: per-link counters (default 1 outstanding, 10/day, configurable). A `CrumbExclusion` exempts exactly `/share/<id>/rerun` where the id segment matches the path shape; the handler rejects related-page paths. Holder progress via `status` JSON limited to number/result of the queued build, tracked by a link-held run reference.
- **Rationale**: Minimal exemption; secrets never serialized to the holder (`PasswordParameterValue`/sensitive variables excluded from JSON/forms).

## R-12 Related builds (FR-017–021)
- **Decision**: Compute at view time from `Cause.UpstreamCause` (recursively, cycle-guarded, depth cap 50) for upstream and from `Jenkins.getAllItems(Job)` scanning builds whose `UpstreamCause` names the shared build for downstream, using a cheaper `Run.getDownstreamBuilds`-like indexed lookup via `DependencyGraph` where available with fallback; results filtered by `link.readableJobs` (snapshot of job full names the sharer could read at creation, recorded as a set of `fullName`) and the off switches. Membership re-computed for every related address request.
- **Rationale**: FR-020/021.

## R-13 Delivery and SSRF (FR-038–042, FR-040)
- **Decision**: `SafeWebhookSender`: parse URL, require `https`, resolve host, reject loopback/link-local/site-local/ULA/multicast/`169.254.169.254`/`fd00:ec2::254`, connect to the validated address pinned (so DNS rebinding cannot change it) with SNI/Host of the original name; follow redirects manually (max 5), re-validating each hop; use `ProxyConfiguration` (when a proxy is used, validation still applies to the name and the proxy host is trusted); 30 s timeout; admin allowlist of host patterns in `ShareLinks`. Response status and body (truncated at 4 KB) returned for Send test. Retries via `Timer`-scheduled `AtmostOneTaskExecutor`-style tasks at 1/5/15 min, persisted in the link's delivery record so they survive restart. Finish delivery from `RunListener.onCompleted/onFinalized` once, guarded by a persisted `delivered` flag. Mail through optional `Mailer` bridge discovered via `Jenkins.getInstanceOrNull().getPlugin("mailer")`.
- **Rationale**: Pinned resolution plus per-hop checks defeats rebinding and redirect SSRF.

## R-14 Webhook secrecy (FR-041, SC-009)
- **Decision**: URLs held as `Secret` in `RecentDestinations` (user property, last five, only visible via the owner's own dialog) and in the delivery record; link lists show only host-less "chat"/"email" labels; log statements use a redacting helper that reports scheme+host-hash only.

## R-15 Audit and telemetry
- **Decision**: `ShareLinkListener` `ExtensionPoint` (created/extended/revoked/delivered) with non-secret ref; INFO `Logger` lines; views/downloads FINE. `ShareTelemetry extends Telemetry` reporting aggregated counts only.

## R-16 Permissions
- **Decision**: `ShareLinks.SHARE = new Permission(Item.PERMISSIONS, "Share", Messages._..., Item.READ, PermissionScope.ITEM)`; implied by `Item.READ`, removable by admins in the matrix. Revoke-any for job owners uses `Item.CONFIGURE`; admin pages use `Jenkins.ADMINISTER`. Dialog/REST/CLI funnel through one `ShareLinkService.create` that performs all validation.

## R-17 UI and i18n
- **Decision**: Dialog via the existing `dialog` JS API and `l:task`; holder page uses a stripped `l:layout`-free layout (`<l:view>`-like minimal page) with theme-neutral CSS; strings in `Messages.properties`/`*.jelly` properties following the existing translation flow; first 8 languages added with the normal bundles.
- **Alternatives**: Full `l:layout` (shows sidebar/search, forbidden by FR-006).

## R-18 Feature flag and defaults
- **Decision**: `jenkins.share.ShareLinks.enabled` system property forces enable; persisted `enabled` default is `false` for existing homes (detected by presence of `config.xml` without the new file) and `true` for new installs once version ≥ 2.545 gating constant is satisfied.
