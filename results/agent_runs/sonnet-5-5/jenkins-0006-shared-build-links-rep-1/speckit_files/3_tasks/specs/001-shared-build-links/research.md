# Research: Shared Build Links

No `NEEDS CLARIFICATION` markers remain. Decisions are made without stakeholder input.

## R1 Where the feature lives
- **Decision**: Core package `jenkins.sharedlinks`, plus `Run.SHARE` in `Run.PERMISSIONS`.
- **Rationale**: It needs a new core permission, lifecycle hooks and a root action. The spec ties release gating to core versions.
- **Alternatives**: A bundled plugin. Rejected because the permission and build-page integration would need core changes anyway.

## R2 Serving holders without identity
- **Decision**: `SharedLinkRootAction implements UnprotectedRootAction` at `share`. Each request first runs `LinkGate.check(idHash, section)`. Content is produced by purpose-written Jelly views over the `Run`, executed as `ACL.SYSTEM`, and never by forwarding to the normal `Run` URL space.
- **Rationale**: This is modelled on `ResourceDomainRootAction`. A closed, explicit view set makes "nothing else is reachable" provable, and unknown paths go to the same 404 as unknown ids. The crumb is not needed for GET. The rerun POST is exempted from crumb checking via a `CrumbExclusion` limited to `/share/<id>/rerun`, and it requires POST with a form content type (FR-025).
- **Alternatives**: Impersonating the sharer (violates FR-009 and breaks when the sharer is disabled). Granting an anonymous ACL (exposes the job URL space).

## R3 Link id and storage
- **Decision**: id = Base64url(no padding) of 32 `SecureRandom` bytes, which is 43 characters. Only SHA-256(id) is stored. Each build's links are in `<buildDir>/shared-links.xml`, and `$JENKINS_HOME/shared-build-links/index.xml` maps hash → (job full name, build id). Lookup is a constant-time compare on the hash.
- **Rationale**: Deleting a build or job removes its links automatically (FR-038). Rename and move only require updating the index through `ItemListener.onLocationChanged`. The index can be rebuilt by scanning if it is missing or corrupt. Hash-only storage means disk or log exposure does not leak working links, and listings cannot reveal addresses (FR-033).
- **Alternatives**: A single global file (rename and delete handling is manual, and it grows without bound). Encrypting ids with `ConfidentialKey` (not needed, because hashing is enough).

## R4 Single access gate and freshness
- **Decision**: `LinkGate` evaluates, in order: exists → feature enabled → not revoked → not expired (also clamped to `created-or-extended + current max`) → job and enclosing folders allow sharing → section included and enabled controller-wide → download limit (artifacts only). It runs on every request and returns an enum. NOT_FOUND and GONE render fixed, generic pages. Rendered content is cached separately from the decision (R9).
- **Rationale**: Satisfies FR-009, FR-037 and SC-003/004. The expiry clamp makes lowering the maximum effective with no rewrite job. An expiry sweep only reclaims space.

## R5 Permissions
- **Decision**: `Run.SHARE` ("Share", scope RUN), registered with no static `impliedBy`. `SharedLinkService.canShare(run)` returns true if the user is authenticated and non-anonymous and holds `SHARE`, or holds `Item.READ` while the setting "read access implies sharing" (default true) is on. Artifacts additionally require `Run.ARTIFACTS` (when enabled) and Re-run requires `Item.BUILD`. Revoke and extend: owner of the link and still `canShare`; job owners need `Item.CONFIGURE` on the job. Admin needs `Jenkins.ADMINISTER`.
- **Rationale**: A static `impliedBy` cannot be removed by an administrator, but FR-007 requires that. The setting gives the same effect and the matrix and folder strategies still see a normal permission.
- **Alternatives**: `impliedBy = Item.READ` (not removable); a custom ACL wrapper (invasive).

## R6 Artifact download accounting
- **Decision**: `ArtifactDownloads` serves files through the existing `DirectoryBrowserSupport`-style confinement, but with its own path resolver. It rejects `..`, absolute paths and any path whose real path is outside the build's artifact directory, which also covers symlinks. Per link and per file it keeps a merged set of served byte intervals under a per-link lock. A download is counted when that file's intervals cover `[0,size)`. The set is then reset and `used++`, persisted before the final bytes are released to the client. Before streaming, each request reserves its byte range against a budget of `(limit − used) × totalSize(file)`. This limits cumulative bytes served and stops concurrent, tiny-range and "skip the last bytes" tricks. Limit-used pages are returned when `used ≥ limit` or when the remaining budget is exhausted. Counts are persisted to the build file at each increment and on reservation changes (batched), so they survive a restart.
- **Rationale**: Meets FR-017–FR-020 and SC-006 without trusting the client. An interrupted download that is never finished is never counted, and a resume only adds the missing intervals. Budget reservation closes the concurrency hole.
- **Trade-off**: A holder who abandons several partial downloads can exhaust the byte budget before completing a file. This is accepted as the conservative, secure behaviour. It is documented in the quickstart and the sharer sees "downloads used".
- **Alternatives**: Counting on first byte (penalises dropped connections, violating FR-018). Counting on request completion (bypassable with range tricks).

## R7 Related builds
- **Decision**: `RelatedBuilds.compute(run, snapshot)` walks `CauseAction`/`Cause.UpstreamCause` upward recursively and finds downstream builds by looking for builds whose `UpstreamCause` names the node. Caps: depth 10, 100 nodes total, a visited set for cycles. The `snapshot` is the set of job full names the sharer could see at creation, stored as job IDs/full names on the link at creation. It is evaluated once, so the link survives the sharer leaving. Related pages are served only if the requested (job, number) appears in the freshly computed set. A job that has sharing off is skipped.
- **Rationale**: FR-014–FR-016, with address tampering refused as NOT_FOUND. Downstream discovery scans recent builds of candidate jobs (bounded) using the `Run` upstream-cause lookup, because there is no reverse index in core. Results are cached for a short time for finished chains only.
- **Alternatives**: Using `Job.getDownstreamProjects`/the dependency graph (misses non-graph triggers).

## R8 Rerun
- **Decision**: `RerunSupport` reads the shared build's `ParametersAction`, merges holder edits only for `StringParameterValue` and choice (`StringParameterValue` backed by a `ChoiceParameterDefinition`, verified against valid choices), keeps all other values, and never renders sensitive values (`ParameterValue.isSensitive()`). It queues through `ParameterizedJobMixIn.scheduleBuild2` with a `CauseAction(new SharedLinkCause(label, sharer))`. Queued builds run under the configured `QueueItemAuthenticator` (FR-022). Per-link state: at most one pending/running rerun and 10 per rolling day (settings, tunable). The rerun is accepted from POST only.
- **Rationale**: Keeps rerun a normal build with normal audit trails, and holders only see number and result via a fragment that polls the link's own status endpoint.

## R9 Rendering performance
- **Decision**: `PageCache` holds rendered HTML fragments for finished builds keyed by (build, fragment kind, locale), weighted by size, 10-minute expiry, 32 MB weight cap, so the p99 target of 64 MB is met with headroom. Fragments never include the label, links or other per-link data. The label and section selection are applied at assembly time. Running builds are never cached. The console is streamed via a bounded, annotation-aware `AnnotatedLargeText` with the same `ConsoleNote` masking and `ConsoleLogFilter` as the build page. Large tests report pages are paginated or truncated as in the normal UI.
- **Rationale**: FR-042, SC-007, SC-008.

## R10 Safe webhook delivery
- **Decision**: `SafeWebhookClient` uses `ProxyConfiguration.open`/Jenkins HTTP support with redirects disabled. It follows up to 3 redirects manually, re-validating each hop. Validation requires scheme `https`, an allowlisted host (defaults to `hooks.slack.com`, `*.webhook.office.com`/`*.logic.azure.com`, `chat.googleapis.com`, plus admin-added hosts), and, unless the host is explicitly allowed, rejects loopback, private, link-local and metadata IPs after DNS resolution (connecting to the checked address to defeat rebinding). Failures show one generic "destination not permitted" message. Rate limiting is per user (token bucket). 30-second timeout. Response body is shown as plain text, truncated to 4 KB. Retries use `Timer` at 1, 5 and 15 minutes. Pending retries are re-queued from persisted records at startup.
- **Rationale**: FR-026–FR-032, SC-011. Email goes through the Mailer plugin if present and is hidden otherwise.

## R11 Browser protections
- **Decision**: Holder responses set `Cache-Control: no-store, private`, `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and a strict CSP (no inline script, scripts from the Jenkins static assets only). Artifacts use `Content-Disposition: attachment` with the original name and the same sandbox CSP as normal artifacts (`ContentSecurityPolicy`/resource-domain handling). If a resource root URL is configured, the link address uses it (FR-002) and artifacts are served there. The label is always escaped by Jelly. The JSON view serializes an explicit DTO, so `tree`, `depth` and similar parameters are ignored (FR-012).

## R12 Versioning and rollout
- **Decision**: The repository is at 2.591, which is later than the spec's 2.545/2.552 targets, so the "default on for new installs" logic is implemented through a first-run marker file (`$JENKINS_HOME/shared-build-links/settings.xml` absent on a pre-existing install → disabled; fresh install → enabled). Until general availability the setting can only be switched on with `-Djenkins.sharedlinks.SharedLinkSettings.enableFlag=true`. New API gets `@since TODO` for the release process. The date/version targets in the spec are carried as release notes, not code.
- **Alternatives**: Hard-coding a version comparison (brittle).

## R13 Audit, metrics, telemetry
- **Decision**: `SharedLinkAudit` logs at INFO with job, build, sharer, sections and `linkRef` (first 8 hex characters of the hash), and fires through the `Listeners`/audit extension point (an `ExtensionPoint` `SharedLinkListener` that audit plugins can implement). Views and downloads are logged at FINE. A `Telemetry` implementation reports weekly counts, sections, delivery types and the opened ratio, with no ids or labels.

## R14 CLI and REST
- **Decision**: `CreateShareLinkCommand` (`create-share-link`), and `POST <build>/share/create` via `BuildSharingAction`. Both call `SharedLinkService.create`, so validation is shared. The secret address is returned only in the create response.
