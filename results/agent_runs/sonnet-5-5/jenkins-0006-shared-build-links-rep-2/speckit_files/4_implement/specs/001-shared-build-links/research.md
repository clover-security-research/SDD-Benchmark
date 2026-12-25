# Research: Shared Build Links

No NEEDS CLARIFICATION remained in the spec. These decisions resolve design choices, made without user input.

## R1. Where it lives
- **Decision**: Jenkins core, new package `jenkins.model.sharedlinks`; the `Run/Share` permission is added to `Run.PERMISSIONS`.
- **Rationale**: The spec requires a core permission implied by `Job/Read`, a build-page action and a Manage Jenkins page. Core already hosts the comparable anonymous endpoint (`ResourceDomainRootAction`).
- **Alternatives**: A bundled plugin (rejected: the permission and cause need core hooks; the spec is phrased as a core feature with a startup flag).

## R2. Holder endpoint and access gate
- **Decision**: `SharedLinkRootAction implements UnprotectedRootAction` at `/shared/`, with one gate `SharedLinkAccess.resolve(id)` called first by every route (page, JSON, console, artifact, tests, related, rerun). It returns NOT_FOUND (unknown), GONE (HTTP 410: revoked, expired, job/folder off, feature off) or LIVE. Expiry is compared with the current time on each request.
- **Rationale**: One gate makes FR-016/019 testable, and caches can never skip it. Anonymous Stapler dispatch is limited by `@Restricted`/`@WebMethod` so only intended routes exist.
- **Alternatives**: Per-route checks (rejected: easy to miss one); token via the resource-domain token scheme (rejected: those tokens are HMAC-expiring, with no revocation or per-link state).

## R3. Identifier and storage
- **Decision**: 32 random bytes (`SecureRandom`), URL-safe Base64 (256 bits). The store keeps only `SHA-256(id)` and uses its first 8 hex chars as a non-secret `shortRef` for logs and the UI. File name is the hash. Lookup hashes the presented id, so failed lookups do no data-dependent work and give identical responses.
- **Rationale**: FR-008 and the log requirement. A stolen `$JENKINS_HOME` backup does not reveal live links. The full address is shown only at creation (with Copy); lists show the shortRef, never the id.
- **Alternatives**: Store the plain id (rejected: bearer secret at rest); HMAC-signed stateless links (rejected: revocation needs state anyway).
- **Note**: Because only the hash is stored, "Extend" and "Share again" operate on the link record, and Share again issues a new id.

## R4. Persistence and cascade
- **Decision**: One `XmlFile` per link under `$JENKINS_HOME/shared-links/`, in-memory index keyed by hash and by run id (`jobFullName` is NOT the key; a stable run reference `(job item id via `Item` rename listener, build number)` is used). An `ItemListener` handles `onRenamed/onLocationChanged` (re-key) and `onDeleted` (delete links); a `RunListener.onDeleted` deletes a build's links.
- **Rationale**: Mirrors how Jenkins persists small configs; atomic file writes through `XmlFile`; rename/move keep links working (FR-020).
- **Alternatives**: Storing links inside the build directory (rejected: the Manage page needs a global view, and builds are discarded by rotation, so an index would still be needed).

## R5. Expiry and the maximum lifetime
- **Decision**: Expiry is mandatory. On creation, Extend and Share again: `expiry ≤ now + max`. When the admin lowers the max, `SharedLinkConfiguration.setMaxDays` runs a store sweep setting `expiry = min(expiry, created + max)`. The gate also applies `min(expiry, created + currentMax)` at read time, so a missed sweep cannot over-grant.
- **Rationale**: FR-006/021, SC-005. Keep-forever builds are not special (spec assumption).

## R6. Settings and flags
- **Decision**: `SharedLinkConfiguration extends GlobalConfiguration` (enabled, maxDays 1–180 default 30, available sections, allowed internal webhook destinations) shown under Manage Jenkins → a new `ManagementLink`. Default of `enabled`: true on a fresh install, false after upgrade, determined by the absence/presence of the existing `config.xml` at first load (using the existing install-state check). Startup flag `-Djenkins.model.sharedlinks.enabled=true` (system property via `SystemProperties`) forces it on before GA (FR-051).
- **Alternatives**: Always default off (rejected: spec FR-044 says on for new installs).

## R7. Permissions
- **Decision**: `Run.SHARE = new Permission(PERMISSIONS, "Share", description, Item.READ, PermissionScope.RUN)`. `Permission.impliedBy` gives "implied by Job/Read"; administrators remove the implication with the existing implied-permission mechanism (as with other permissions, e.g. `Permission.getImpliedBy` and `hudson.security.Permission` property overrides). Job owner = `Item.CONFIGURE`; admin = `Jenkins.ADMINISTER`.
- **Rationale**: Reuses existing machinery (FR-046, FR-043).

## R8. Section rendering and holder safety
- **Decision**: Holder Jelly views use a dedicated layout (no sidebar/breadcrumbs/search), a `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow` header plus meta, and render content through existing annotators/`ConsoleNote` pipeline with secret masking (`ConsoleLogFilter` output as on the build page), but console notes' links are stripped and `ConsoleNote` hyperlinks are turned into text. Causes are rendered as text via a holder-safe renderer (no user links). Sensitive and non-string/choice parameters are never rendered. Console streaming for running builds uses the existing progressive-text protocol over the root action, with 5 s polling.
- **Rationale**: FR-009/012/014.
- **Alternatives**: Re-using the normal build page with anonymous read (rejected, defeats isolation).

## R9. Related builds
- **Decision**: `RelatedBuilds` computes upstream (via `Cause.UpstreamCause` and `Run.getUpstreamRelationshipBuild`, recursively) and downstream (via `Run.getDownstreamBuilds`/`DependencyGraph`) at view time. Related-page requests carry `jobFullName` + number and are served only if that run is in the transitive connected set computed from the shared build (cycle-safe, depth/size-bounded) and its job and folders have sharing on. Entries for removed or inaccessible-by-opt-out jobs are skipped.
- **Rationale**: FR-022–024, SC-002. Computing at request time means later deploys appear.
- **Alternatives**: Snapshot at creation (rejected: spec requires later builds to appear).

## R10. Artifact download counting
- **Decision**: Stream artifacts through the root action (original file name in `Content-Disposition`, `Accept-Ranges: bytes`, via `DirectoryBrowserSupport`-style range serving). A per-link, per-artifact-path "transfer ledger" tracks byte ranges delivered. A download is *completed* when the union of delivered ranges covers `[0,len)`; only then is one download counted, atomically, under the link's lock, with `used < limit` checked before starting to stream and re-checked at the moment of counting (compare-and-increment). A request is refused up-front if `used + inflight-that-could-complete ≥ limit` (reserve a slot per started full-file stream; a reservation is released on early termination or on the stream's expiry). Multi-range or out-of-bounds requests (416) never count.
- **Rationale**: FR-026, SC-006: never exceeding N under concurrency; resumption costs one.
- **Alternatives**: Count at request start (rejected: costs interrupted ones); count only on single 200 responses (rejected: resumed downloads would never count).

## R11. Run again
- **Decision**: `RerunHandler` reads the shared build's `ParametersAction`, accepts edits for `StringParameterValue` and `ChoiceParameterValue` only (choice validated against the definition), carries over all others unchanged, and schedules via `Jenkins.getQueue().schedule2` with `SharedLinkCause`, no `Authentication` impersonation (system/default queue authorization, FR-032). One waiting item per link enforced by a lookup of queued items carrying the link's cause. No crumb or session needed (the id is the capability); the POST is exempt from CSRF via the root action's `@RequirePOST` + crumb exclusion (`CrumbExclusion`) limited to `/shared/*/rerun`. After queueing, the link stores the new run reference (queue item → build number), and the page shows its number and result only, via a summary projection.
- **Rationale**: FR-028–032.

## R12. Delivery and SSRF
- **Decision**: `WebhookValidator`: https only; resolve all addresses and reject loopback, site-local, link-local, unique-local, multicast and metadata ranges, unless the host is in the admin allow list. Redirects are followed manually (max 5), re-validating each hop and pinning the validated address for the connection. Posting uses `ProxyConfiguration.open`, 30 s timeouts; response status and a body capped at 4 KB (truncated marker) are returned by Send test. Webhook addresses are `Secret`s; displayed masked (`https://host/…`) except to the entering user. Cards per service: Slack/Mattermost (text/attachments), Teams (MessageCard), Google Chat (`text`/cards). Email via Mailer if `Jenkins.getPlugin("mailer")` is present. Retries via `Timer` scheduling at 1, 5, 15 min; failure state stored on the link. "Send when finished" is a `RunListener.onCompleted/onFinalized` hook (includes aborted).
- **Alternatives**: Ignore proxy rules (rejected by FR-034); a plugin-based `Deliverer` for each service (rejected as too heavy, though `Deliverer` is an `ExtensionPoint` for extension).

## R13. Render cache
- **Decision**: A size-bounded Caffeine-free cache (`LinkedHashMap` LRU with weighted byte size ≤ 64 MB, TTL 10 min) of rendered HTML/JSON for *finished* builds, keyed by `(run, locale, sectionSet, label, view kind)`. The access gate runs before lookup; revocation, expiry and section changes never depend on cache content because the key includes sections and the gate recomputes sections from live link state. Running builds bypass the cache; a build completing invalidates its entries. Cache is dropped for a run when settings sections change.
- **Rationale**: FR-047, edge cases. Uses an existing in-repo cache style, avoiding a new dependency.

## R14. Audit, logging, telemetry
- **Decision**: Java logging with `shortRef`, job, build, sharer, sections; `hudson.model.listeners.SaveableListener`-like and a new `SharedLinkAuditEvent` fired through `Jenkins.get().getExtensionList` of an `ExtensionPoint` for audit plugins. Usage counts via a `Telemetry`-style collector gated by `UsageStatistics.DISABLED`.

## R15. REST, CLI, pipeline
- **Decision**: REST: `POST <build>/share/create` (JSON or form), with `@RequirePOST` and `Run.SHARE` check, returning JSON `{url, expires, ...}`. CLI: `ShareBuildCommand` (`share-build JOB BUILD --label --section... --days --download-limit`) following `BuildCommand`. Pipeline: use the REST/CLI contract (a plugin-side step is out of scope for core; pipelines may call `ShareAction` through `sh`/`curl`, or a future step).
- **Rationale**: FR-004; core has no Pipeline step API, so no step is built here.

## R16. i18n and UI
- **Decision**: All strings in `Messages.properties` and Jelly `.properties`; first eight languages come via the standard translation flow (English source in this change). The dialog uses the existing dialog component (`dialog.jelly`/`window.dialog`) and clipboard helper. Holder pages honour `Accept-Language` through standard Stapler locale handling.

## R17. Tests
- **Decision**: Security tests first (SC-002/003/004): unreachable content, revoked next request, sharer disabled still works. Then counting concurrency, range resume, SSRF validator table tests, related reachability, Run-again validation/queue limit, CLI/REST, upgrade-default.
