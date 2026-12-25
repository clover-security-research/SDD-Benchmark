# Phase 0 Research: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions. Every open point from the Technical Context and from the spec's "left to planning" notes is decided here. Findings marked *(repo)* were confirmed by reading this checkout; items marked **VERIFY** rest on knowledge of code or services outside this repository and must be confirmed during implementation.

---

## R1. Where the feature lives

- **Decision**: Implement in Jenkins core, in a new Java package `jenkins.share` (`core/src/main/java/jenkins/share/`), with Jelly views and message bundles under `core/src/main/resources/jenkins/share/`, front-end code under `src/main/js/pages/share/` and `src/main/scss/pages/`, integration tests under `test/src/test/java/jenkins/share/`.
- **Rationale**: The spec requires a new permission in the Run group, an unauthenticated root URL, a CLI command, a change to the resource-domain filter and a hook where a build's "keep forever" mark changes. All of these are core surfaces *(repo: `hudson.model.Run`, `jenkins.security.ResourceDomainFilter`, `hudson.cli`)*. The task also says to build it in this repository.
- **Alternatives considered**: A plugin. Rejected: it could not add `Run.SHARE` to the Run permission group, could not open `/share/` on the resource domain, and is not "this repository".

## R2. Which identity serves a link holder's request

- **Decision**: A link holder's request is processed as whoever the caller happens to be (normally anonymous) and that identity is **never used for anything**. The sharer is **not** impersonated, and the request thread is **not** switched to SYSTEM for rendering. One class, `ShareLinkGate`, resolves the link and loads its build inside a short `ACL.as2(ACL.SYSTEM2)` block. It returns a per-request `LinkGrant` (link record + the resolved `Run` + the effective sections). Every endpoint under `/share/<id>/` reads only what its section allows from that `Run` and copies it into plain view-model objects (`jenkins.share.view.*`) that hold strings, numbers and lists, not model objects. Jelly and the JSON exporter see only those view models.
- **Rationale**:
  - Impersonating the sharer breaks G4 (a link must outlive its sharer's account and access).
  - Running the whole request as SYSTEM and handing Stapler the real `Run` would make every URL under the build (`/share/<id>/artifact/…`, `/api/xml?depth=…`, every `Action`, the workspace, `config.xml` of the job via ancestors) reachable through the link. That is the opposite of G1 and FR-020. Stapler dispatches by reflection over whatever object it is given, so the only safe design is to never give it a `Run`, `Job` or `Action`.
  - View models also make FR-021 straightforward: a response can only contain what was copied into that request's view model.
- **Alternatives considered**: (a) Serve as SYSTEM and filter URLs with a deny list: rejected, deny lists over Stapler's dispatch surface are not maintainable. (b) Serve as the sharer: rejected by G4. (c) A synthetic "link holder" user with an ACL: rejected, the spec rules out any new kind of user and it would still expose the full `Run` object graph.

## R3. Entry point and per-request validation (FR-016, FR-017, FR-020)

- **Decision**: `ShareRootAction implements UnprotectedRootAction` with URL name `share` *(repo: `Jenkins.isSubjectToMandatoryReadPermissionCheck` exempts unprotected root actions, as `ResourceDomainRootAction` relies on)*. Its `getDynamic(id, …)` is the single way into any address under a link and runs `ShareLinkGate.resolve(id)` on every request, in this order:
  1. feature available (R23) and enabled controller-wide, else **410**;
  2. link record found by `SHA-256(id)`, else **404**;
  3. not revoked, not expired (a no-expiry link's build must still be kept, R18), else **410**;
  4. job found (as SYSTEM), sharing allowed for the job and every containing item group (R9), else **410**;
  5. build found and its start timestamp equals the one recorded on the link (R6), else the link is deleted and **404**.

  It returns a `SharedBuildPage` bound to the `LinkGrant`, or throws the 404/410 response. Stapler creates these objects per request; nothing validated is kept between requests. Each sub-endpoint calls `grant.require(Section.X)`, which fails with the same **404** used for an unknown address when the section is not on the link or is switched off controller-wide. A section check is therefore enforced by the endpoint, not by the page hiding a tab.
- The 404 and 410 bodies are fixed, self-contained pages (modelled on `Jenkins/_404_simple.jelly` *(repo)*) with no build, job, label or sharer information. Unknown id and well-formed-but-absent id are indistinguishable.
- **Rationale**: One choke point makes "every address re-checks" (FR-016) true by construction and testable with one parametrised test over all routes. Nothing cached sits in front of it (R22).
- **Alternatives considered**: A servlet filter doing the checks: rejected, it would duplicate routing knowledge and could drift from Stapler's dispatch. Per-endpoint checks only: rejected, easy to forget on a new endpoint.
- **Note**: a response already being streamed (a large download, a console page) is not cut off by a revocation that happens mid-transfer; the *next* request is refused, which is what G3 and SC-003 ask for.

## R4. Link ids (FR-007, FR-044, FR-047)

- **Decision**: An id is 32 bytes from `SecureRandom`, encoded base64url without padding (43 characters). The store indexes links by `idHash = hex(SHA-256(id))`. A short public reference `ref` = the first 16 hex characters of `idHash` identifies the link in logs, audit events, management URLs and REST responses to non-sharers. The id itself is kept only as a `hudson.util.Secret` on the link record so that the sharer can be shown the usable address again (FR-044); it is decrypted only when the current user is the link's sharer.
- **Rationale**: 256 bits meets FR-007. Lookup by hash means no timing-sensitive comparison of secrets and no id in file names. `ref` is derived through a one-way function, so it "cannot be used to open" the link (FR-047). Ids are never reused: creation retries on the (practically impossible) event that the hash already exists, including among tombstones (R5).
- **Alternatives considered**: Store only the hash and show the URL once: simpler and stricter, but contradicts FR-044 (address shown to the sharer on the build page). Use the id as the management key: rejected, it would put the credential in admin URLs, logs and browser history of non-sharers.

## R5. Storage

- **Decision**: One XML file per link, `$JENKINS_HOME/shared-build-links/<idHash>.xml`, written with `XmlFile`/XStream (atomic write), plus an in-memory index (`ShareLinkStore`) by `idHash`, by `(job full name, build number)` and by sharer id, loaded by an `@Initializer(after = JOB_LOADED)`. Settings are a `GlobalConfiguration` (R9). Recent webhook URLs are a `UserProperty` (R17).
  - Download-slot reservations are saved **before** the first byte is sent (R14). View counts are kept in memory and flushed at most every 30 seconds and on shutdown.
  - Revoked and expired links are kept as tombstones so they answer **410** rather than 404, and purged by a daily `AsyncPeriodicWork` 30 days after they ended. Links whose build or job is deleted are removed at once (404).
- **Rationale**: Not storing links as `Run` actions is deliberate: build actions are exported by the build's own REST API and loaded with `build.xml`, which would expose link data to everyone with Job/Read and put a write on `build.xml` behind every download. A central store also lets the administrator page list every link without loading builds (SC-006).
- **Alternatives considered**: A `RunAction2` in `build.xml` (rejected above). A single file for all links (rejected: rewrite of the whole file on each download reservation). A database (rejected: core has none).

## R6. Binding a link to exactly one build (FR-018)

- **Decision**: The record stores job full name, build number and the build's start timestamp (`Run.getStartTimeInMillis()`). `ItemListener.onLocationChanged` rewrites the job full name on rename/move (the address does not change because it never contained the job name). `ItemListener.onDeleted` and `RunListener.onDeleted` remove links. As a backstop the gate compares the stored start timestamp on every request; a mismatch means the name and number now denote a different build (job deleted and recreated while a listener was missed), and the link is deleted.
- **Rationale**: Without the timestamp check, a recycled job name could silently point an old link at a new, unrelated build.

## R7. The Run/Share permission (FR-049, FR-005)

- **Decision**: `Run.SHARE = new Permission(Run.PERMISSIONS, "Share", …, impliedBy, PermissionScope.RUN)`. By default `impliedBy` is `Item.READ`. Starting the controller with the system property `hudson.model.Run.SHARE_IMPLIED_BY_READ=false` constructs it with no implying permission, so it must be granted explicitly (administrators always hold it). Every create/extend/duplicate/revoke path calls one helper, `SharePermissions.checkCanShare(run)`, which requires `run.hasPermission(Run.SHARE)` **and** an authenticated caller: `ACL.isAnonymous2(auth)` and `ACL.SYSTEM2` callers are refused whatever they were granted.
- **Rationale**: `Permission.impliedBy` is final and fixed at class initialisation *(repo: `hudson.security.Permission`)*, so "administrators can remove that implication" has to be a start-up choice. This is the same shape as the existing `hudson.security.ArtifactsPermission` switch *(repo: `Functions.isArtifactsPermissionEnabled`)*. Authorization strategies that walk `impliedBy` (matrix-auth, role-strategy) then behave correctly in both modes without change.
- **Alternatives considered**: A runtime checkbox that changes the implication: not possible without changing `Permission` for every plugin. Skipping the permission and checking Job/Read: rejected by FR-049.

## R8. What a sharer may grant (FR-004)

- **Decision**: Checked by `SectionPolicy.grantable(run, user)` on create, extend and duplicate, on every route (dialog, REST, CLI share one `ShareLinkService.create(...)`):
  - Console, Tests, Related builds: Run/Share is enough.
  - Artifacts: `run.hasPermission(Run.ARTIFACTS)` when the artifacts permission is enabled, otherwise allowed.
  - Re-run: the job is a `ParameterizedJobMixIn.ParameterizedJob`, is buildable, and the user holds `Item.BUILD` on it.
  - Any section the administrator has switched off is refused.

  The dialog's greyed-out state and the server check use the same method, so they cannot disagree.

## R9. Switches (FR-014, FR-015)

- **Decision**:
  - Controller: `SharedBuildLinksConfiguration extends GlobalConfiguration` (enabled, max lifetime days 1–180, per-section availability, allowed webhook hosts), edited on the management page (R19).
  - Job: `DisallowSharingJobProperty` (an `OptionalJobProperty<Job<?,?>>`), shown on the job configuration page as "Don't allow sharing builds of this job". Stored in the job's `config.xml`, so it follows copy, rename, Job DSL and configuration-as-code like any job property.
  - Folder: core has no folder type; folders come from the cloudbees-folder plugin and core only sees `ItemGroup`s that are also `Item`s. Core adds an extension point `SharingRestriction` (`boolean isSharingDisallowed(Item)`) that the gate consults for the job and for each ancestor that is an `Item`. Core ships one implementation for item groups: a "Shared build links" action on any `AbstractItem` that is an `ItemGroup` (visible with Item/Configure), whose page has the same checkbox and stores it in `<item root dir>/sharedBuildLinks.xml`. The file moves and is deleted with the folder.
  - The answer is computed on every request (in-memory lookups; the folder file is cached and invalidated on save, rename and delete).
- **Rationale**: Meets "job or folder and everything under it" without core depending on a plugin, and lets the folder plugin later contribute a native folder property through the same extension point.
- **Alternatives considered**: Keep a central list of disallowed full names in the global config (rejected: must be rewritten on every rename/move and bypasses per-folder Configure permission). Require a folder-plugin change first (rejected: the feature would ship without a folder switch).

## R10. Holder pages: layout, headers, localisation (FR-019, FR-025, edge cases)

- **Decision**: Holder pages do **not** use `<l:layout>`. They use a small dedicated skeleton, `jenkins/share/SharedBuildPage/_layout.jelly`, modelled on `_404_simple.jelly`/`login.jelly` *(repo)*: Jenkins stylesheet bundles, one script bundle (`share.js`), the label as `<title>` and heading, tabs for the link's sections. No header bar, search, sidebar, breadcrumbs, login link, page decorators or session creation.
  - `<l:layout>` was rejected because it always creates an HTTP session, emits a crumb, renders the header (search box, login) and runs page decorators *(repo: `lib/layout/layout.jelly`)*.
  - All Jelly files use `escape-by-default='true'`; the label, job names, causes and parameter values are only ever written as escaped text. The build description is passed through the configured `MarkupFormatter`, exactly as on the build page.
  - Response headers on every `/share/` response: `Cache-Control: no-store`, `Referrer-Policy: no-referrer` (link address leakage edge case; the default layout uses `same-origin`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: deny`, `Cross-Origin-Opener-Policy: same-origin`, `X-Robots-Tag: noindex, nofollow`, and the controller's Content-Security-Policy (`jenkins.security.csp`), with no inline script or style.
  - Links found in console or test output get `rel="noopener noreferrer"`.
  - Pages hold no state in cookies, `localStorage` or `sessionStorage`.
- **Localisation**: English plus de, es, fr, it, ja, pt_BR and zh_TW (eight in total, the best-maintained locales in core's resource bundles), selected by the request's `Accept-Language` as Stapler already does.
- **Theme plugins**: not applied (spec assumption); a consequence of not running page decorators.

## R11. Root URL and the resource domain (FR-006)

- **Decision**: A link's URL is `<resource root URL>share/<id>/` when `ResourceDomainConfiguration` has a URL, else `<root URL>share/<id>/`.
  - `ResourceDomainFilter` currently rejects everything on the resource domain except `/static-files/` *(repo)*; it gains `/share/` as an allowed prefix.
  - When a resource root URL is configured, a request for `/share/…` arriving on the main domain is answered with a **307** redirect to the same path on the resource domain, before the gate runs (no content, no existence hint). Links created before the administrator configured a resource domain therefore keep working.
  - On the resource domain, the skeleton references stylesheets and scripts by absolute URL on the main root URL, because the filter blocks static assets on the resource domain.
- **Rationale**: On the resource domain there is no Jenkins session cookie, so nothing a link page does can act on a signed-in user's session (edge case "active content").
- **Residual risk to review**: the resource domain is also the origin from which Jenkins serves untrusted build files (`/static-files/…`) without a CSP. A hostile HTML artifact served there shares an origin with `/share/…` pages. It cannot discover a link id (no cookies, no storage, ids are unguessable, R10 forbids web storage), and service-worker scope cannot reach `/share/`, so the exposure is limited to a script that has already been given a link address. Flagged for the security review; the alternative is to always serve links from the main root URL, which contradicts FR-006.
- **Alternatives considered**: Always main root URL (contradicts FR-006). A third domain (new configuration burden, not in the spec).

## R12. Console (FR-022, FR-023)

- **Decision**: `ConsoleSection` uses `run.getLogText()` (`AnnotatedLargeText`), which gives the same console annotations as the build page and the log exactly as written, that is, with secrets already masked by whatever masked them when the build ran. Endpoints: the HTML page (`writeHtmlTo`), `console/progressiveHtml?start=N` with the standard `X-Text-Size` / `X-More-Data` headers, and `console/text` as a `text/plain` attachment. `share.js` polls `progressiveHtml` every 5 seconds while `X-More-Data` is true and stops when the build finishes. A finished build's page makes no further requests.
- **Rationale**: Reuses the existing mechanism for every build type (Pipeline overrides `getLogText()`), instead of a second log renderer that could unmask or mis-annotate.

## R13. Test results (FR-022)

- **Decision**: Core has no test-result model; it lives in the junit plugin. Core adds an extension point `SharedTestResultsProvider` returning plain data: a summary (total, failed, skipped, passed, duration) and a list of cases (id, class/suite, name, status, duration, error details, stack trace, captured output). Core renders the summary and per-case pages itself from that data. Core ships a default, lowest-priority provider that reads the junit plugin's `hudson.tasks.test.AbstractTestResultAction` through the plugin class loader, following the existing precedent in `AbstractBuild.getTestResultAction()` *(repo)*. The junit plugin can later register a native provider that takes precedence.
- **VERIFY**: the exact junit-plugin methods the bridge calls, against the version pinned in `test/pom.xml` (1462.x). The `test` module already depends on the junit plugin, so the bridge is covered by integration tests here.
- **Rationale**: Delivers Tests in this repository without a core→plugin dependency, and never hands the plugin's own Stapler objects (which have their own URLs and actions) to a link holder.
- **Alternatives considered**: Proxy the plugin's test-result pages under the link (rejected: exposes the plugin's whole URL surface, R2). Extension point with no bundled implementation (rejected: Tests would not work until a plugin release).

## R14. Artifacts and the download limit (FR-030 to FR-032, SC-007)

- **Decision**: `ArtifactsSection` serves files itself. It does not delegate to `DirectoryBrowserSupport` and never redirects to an artifact manager's external URL (a redirect would bypass counting).
  - A requested path must equal the relative path of an entry in `run.getArtifacts()`; the file is opened through `run.getArtifactManager().root()` (`VirtualFile`) without following links out of the artifact root. Responses are always `Content-Disposition: attachment` with the original file name, `X-Content-Type-Options: nosniff`, the same CSP header `DirectoryBrowserSupport` applies, `Accept-Ranges: bytes`, and support single-range `Range` requests (206) and `HEAD`.
  - **Limit mechanism ("slots and coverage")**. The link has N slots. A *transfer* is (artifact path, the set of byte ranges already handed out). Under the link's lock, before any byte is sent:
    1. If an open transfer exists for the file and the requested range does not overlap its coverage, the range is added to it. No new slot. This is a resume, or a segmented download.
    2. Otherwise a new transfer is needed, which reserves a slot. If none is free the request is refused with **403** and the text from FR-032.
    3. The reservation is saved to disk before streaming starts.

    When a response ends early, coverage is cut back to the bytes actually written, so the client can resume them. A transfer closes when its coverage is the whole file. Bytes are never handed out twice within one slot, so a link can never yield more than N files' worth of content, whatever mix of ranges, parallel connections or abandoned requests is used.
  - "Downloads used" shown to sharers is the number of reserved slots.
  - **Download all** (zip) is offered, uses one slot, and is not resumable.
  - Links without a limit skip the ledger and simply count completed files.
  - After a controller restart, transfers left open are treated as closed (the slot stays used).
- **Consequence, stated plainly**: a download that is started and never resumed keeps its slot. The PRD's rule ("count only when the last byte is sent") cannot be made safe under simultaneous or deliberately unfinished requests; the spec says the cap takes precedence, and this is where it does. A resumed download still costs exactly one.
- **Alternatives considered**: Count at completion with a check at start (the PRD's rule; fails SC-007 scenarios 4 and 5). Count every request (breaks free resume). Per-client tracking by IP or cookie (holders have no identity; trivially evaded).

## R15. Related builds (FR-026 to FR-029)

- **Decision**:
  - **Edges**. Upstream edges come from a build's own `Cause.UpstreamCause` entries, recursively through `getUpstreamCauses()`. Downstream edges are the reverse and core has no index for them (the dependency graph covers only `AbstractProject`). `RelatedBuildIndex` keeps an in-memory edge set for *watched* builds: the shared builds of live links that include Related builds, and every build reachable from them. It is fed by `RunListener.onStarted` (a starting build whose upstream cause chain names a watched build is added, so later builds appear without rescanning), and by a background back-fill when a build becomes watched (link created, controller start, node discovered): each job's builds are walked newest-first until older than the watched build, with a per-job cap. Holder requests never scan.
  - **Reachability**. A related address `/share/<id>/related/<job full name>/<number>/` is served only if a breadth-first walk from the link's shared build over those edges reaches that build, passing only through eligible builds, within 10 hops and 200 builds. Otherwise the response is the same 404 as for a build that does not exist, without loading the named build first. The list on each page is the same walk's direct neighbours, so "listed" and "reachable" cannot differ.
  - **Eligibility (FR-029)**, evaluated on every request and never cached:
    1. sharing is allowed for the build's job and its ancestors (R9);
    2. the link's sharer can read the job. This is checked live by impersonating the sharer (`User.impersonate2()` and `job.hasPermission2(auth, Item.READ)`), and each verdict is recorded on the link (`sharerReadable`: job full name → yes/no, time). If the account can no longer be impersonated (deleted, disabled, unknown to the security realm), the last recorded verdict is used; a job with no recorded verdict is not eligible.
  - The shared build itself never goes through the sharer check (G4).
  - Related pages render Summary, plus Console and Tests if on the link, plus their own Related list. `ArtifactsSection` and `RerunSection` are not reachable from a related page object at all.
- **Rationale**: All uncertainty fails closed: an edge the index has not found yet means a build is not shown, never that an unrelated build is shown. Structural edges are immutable facts and safe to keep; permissions and switches are not, so they are re-evaluated.
- **Alternatives considered**: Trust the job name and number in the address (the PRD's reading; lets a holder read any build's console). Scan all builds on each request (fails SC-006). Persist a controller-wide downstream index (large, new global state for a P2 story). Snapshot the sharer's readable jobs at creation (cannot cover downstream builds that start later).

## R16. Run again (FR-033 to FR-036)

- **Decision**:
  - `POST /share/<id>/rerun` (form-encoded `name=value`). A `CrumbExclusion` covers exactly that path pattern, since the holder has no session to hold a crumb. The link id in the path is the authority; knowing it is also what a cross-site attacker would need.
  - Parameters start from the shared build's `ParametersAction`. For each value, if the job's *current* definition of that name is exactly `StringParameterDefinition` or `ChoiceParameterDefinition` and the holder submitted a value, it is replaced (choice values must be in `getChoices()`, else nothing is queued and the page says why). Everything else keeps the shared build's value object untouched. Submitted names that are not parameters of the shared build are ignored.
  - Values where `ParameterValue.isSensitive()` is true, and any non-editable type, are never rendered into the form or JSON; they are carried server-side only.
  - The build is queued inside `ACL.as2(ACL.SYSTEM2)` with `ParameterizedJobMixIn`'s scheduling and the job's quiet period, with `SharedLinkCause` (label, sharer id, link `ref`). The build then runs under whatever `QueueItemAuthenticator` the controller has configured, as the spec states. Identical queued requests collapse as for any trigger.
  - The link records the queue item ids it created (last 20). `RunListener.onStarted` maps a started build back to its link through the cause. `GET /share/<id>/rerun/status` returns only `{number, result, building}` for those builds; `share.js` polls it.
  - Refused (404, as for a section not on the link) when the job is disabled or not buildable, and on any related page.
- **Not added**: a rate limit. The spec defers it to reviewers. See "Open risks" in plan.md.

## R17. Delivery (FR-037 to FR-043)

- **Webhook destination policy** (`WebhookDestinationPolicy`, one method used by Send test, create, each retry and each redirect hop):
  - scheme must be `https`; no user-info; default port only unless the administrator's entry names a port; IP-literal hosts only if listed by the administrator;
  - host must match the built-in list of hosted chat services or the administrator's allow list (exact host or `*.suffix`). Built-in list: `hooks.slack.com`, `*.webhook.office.com`, `chat.googleapis.com`, `*.cloud.mattermost.com`. **VERIFY** against each vendor's current documentation; hosts not on it (for example Teams Workflows endpoints, self-hosted Mattermost) are added by the administrator;
  - for a host matched only by the built-in list and contacted without a proxy, the resolved addresses must all be public (not loopback, link-local, site-local, unique-local, CGNAT, multicast or unspecified).
- **Sending**: `ProxyConfiguration.newHttpClientBuilder()` *(repo)* with `followRedirects(NEVER)`; up to 3 redirects followed by hand, each re-checked by the policy; 5 s connect and 10 s request timeouts; response body read up to 2,000 characters.
- **Send test** (`POST <build URL>/share/testWebhook`): requires the same checks as creating a link for that build, then returns `{status, body}`; the dialog inserts both with `textContent`, never as HTML.
- **Cards**: one small formatter per service (Slack and Mattermost `text`, Google Chat `text`, Teams card JSON), each escaping the label for its own markup.
- **Email**: core cannot send mail; the Mailer plugin can. Extension point `ShareLinkMailSender` (`isConfigured()`, `send(recipients, subject, plainTextBody)`), with a default bridge to the Mailer plugin's configured session through the plugin class loader (precedent: `HudsonPrivateSecurityRealm.isMailerPluginPresent()` *(repo)*). With no configured sender the option is disabled with an explanation. Plain-text messages; at most 20 recipients per link; addresses validated syntactically. **VERIFY** the Mailer API used by the bridge against the version in `test/pom.xml`.
- **Secrets**: webhook URLs are stored as `Secret` on the delivery record and in `RecentShareWebhooksProperty` (a `UserProperty` holding the user's last five, not exported, with no configuration UI). The full URL is returned only when the current user is the one who entered it; everyone else sees the service name and host.
- **Send when finished**: `RunListener.onCompleted` (fires for every result, including aborted) triggers pending deliveries if the link is still valid.
- **Retries**: on failure, retry after 1, 5 and 15 minutes with `jenkins.util.Timer`; attempt count and next attempt time are persisted so retries survive a restart; the final failure is stored on the delivery record and shown in the build's link list. Each attempt re-checks link validity and the destination policy.

## R18. Lifetime rules (FR-010 to FR-012, edge cases)

- **Decision**:
  - Expiry is stored as an instant. Presets are now + N days. A custom date D is accepted only if D is not after the calendar date of now + maximum (controller time zone); its effective expiry is the earlier of the end of D and now + maximum. REST and CLI apply the same function.
  - Extend: any future instant up to now + maximum, by the link's sharer holding Run/Share, with FR-004 re-checked.
  - Kept builds: if `run.isKeepLog()` is true at creation, the link has no expiry and is flagged `keptBuild`. `Run.keepLog(boolean)` *(repo)* gains a call that, on unmarking, gives such links an expiry of now + maximum. Two backstops: the gate does the same if it meets a no-expiry link whose build is no longer kept, and the daily sweep checks all no-expiry links. Marking a build as kept later changes nothing on existing links.
  - Lowering the maximum: on saving settings, every link with an expiry later than now + new maximum is shortened to it.
  - Turning a section off controller-wide is applied at request time through `grant.require` (R3), so it covers existing links and reverses when switched back on.

## R19. User interface and management surfaces (FR-001 to FR-003, FR-044 to FR-046)

- **Decision**:
  - Build: `ShareRunAction`, contributed by a `TransientActionFactory<Run>`, at `<build URL>/share/`. It provides the sidebar entry and the "⋯" menu entry on the build page (shown only when FR-001's conditions hold), the dialog content, the list of the build's live links, and the REST endpoints (see `contracts/management-api.md`).
  - Dialog: built with the existing dialog component (`src/main/js/components/dialogs`), copy with `l:copyButton`. Each section row has its one-line explanation and its availability computed server-side by `SectionPolicy` (R8).
  - Job: `SharedLinksJobAction` (a `jenkins.model.Tab` for the new job page and a sidebar entry on the classic page), visible with Job/Configure.
  - Administrator: `SharedBuildLinksManagement extends ManagementLink` (Security category) at `manage/sharedBuildLinks/`: settings form, webhook allow list, table of all links with server-side filters (job, sharer, expiry range) and bulk revoke using the existing row-selection component.
  - Every state-changing endpoint is `@RequirePOST`; crumbs apply as usual for signed-in users.
  - Management URLs identify a link by `ref`, never by id.

## R20. Logging and audit (FR-047)

- **Decision**: Logger `jenkins.share.SharedBuildLinks`: INFO for create, extend, revoke, duplicate and delivery outcomes (job, build, sharer, sections, `ref`); FINE for views and downloads. A new extension point `SharedLinkListener` (`onCreated`, `onExtended`, `onRevoked`, `onDelivered`, each receiving an immutable event with the same fields) is what audit plugins implement. Events and log lines never contain the id, the link URL, a webhook URL or an email address (delivery is reported as type plus host or recipient count).

## R21. Usage statistics (FR-048)

- **Decision**: `SharedBuildLinksTelemetry extends jenkins.telemetry.Telemetry` *(repo)*, which is already sent only when the controller has usage statistics enabled. Content: links created per ISO week, counts per section, counts per delivery type (none, email, chat), and the share of links opened at least once. The counters are aggregate numbers kept in the global store; no id, label, job name or destination is included. Telemetry collectors in core are time-boxed; the collection window is set when the change is merged.

## R22. Performance without leaking across links (FR-016, FR-021, SC-006)

- **Decision**: No whole-page or per-link response caching. A small bounded in-memory cache holds only **link-independent, per-build, per-section** data for finished builds: test summary and case list, artifact listing, related-build edges. The key is (job full name, build number, start timestamp, kind). Each request composes its response from the entries for the sections that request's link includes, plus live cheap getters for the Summary, plus the link's own fields. Label, address, counters and re-run results never enter a shared cache. Entries are dropped on `RunListener.onDeleted`. All responses carry `Cache-Control: no-store`, so no intermediary can replay content after revocation.
- **Rationale**: The PRD's idea of reusing rendered pages across links to the same build is what would show a Summary-only link the console (acceptance scenario 1.4). Caching by section below the gate gives the same cost profile: 40 links polling one finished build read the build's data once.
- **Core has** Guava on the class path *(repo: `core/pom.xml`)*; a size-bounded `ConcurrentHashMap`-based cache or Guava cache is used, no new dependency.

## R23. Rollout gate and defaults (FR-015)

- **Decision**: `SharedBuildLinks.isAvailable()` is the only availability check. During the preview it requires the system property `jenkins.share.SharedBuildLinks.PREVIEW=true` (read through `SystemProperties`); when the feature goes default-on this becomes a single-line change. While unavailable, `/share/…` answers 410/404 as in R3, no UI is contributed and the CLI command and REST endpoints refuse.
  - The `enabled` setting defaults to `false`. `SetupWizard.init(newInstall = true)` *(repo)* sets it to `true`, the same place other new-install-only defaults are applied, so upgraded controllers stay off and new installs are on.
- **Version note**: the spec's targets (weekly 2.545, LTS 2.552) are older than this checkout (`pom.xml` revision 2.591). They are delivery targets, not requirements; new API is marked `@since TODO` per the repository convention (`update-since-todo.py`).

## R24. REST, JSON and CLI (FR-008, FR-024)

- **Decision**:
  - `GET /share/<id>/api/json` is served by a purpose-built `ShareApi` that exports the same view model as the page with Stapler's JSON flavour only. No XML, XPath, `tree` over model objects or JSONP: the exported graph contains view models only (R2).
  - `POST <build URL>/share/create` takes the JSON body in `contracts/management-api.md`.
  - `CreateShareLinkCommand` in `hudson.cli` (the command name `create-share-link` follows from the class name, as for the other commands *(repo)*). A webhook URL can be read from stdin with `=` (precedent: `SetBuildDescriptionCommand` *(repo)*) to keep it out of process listings.
  - Dialog, REST and CLI all call `ShareLinkService.create(CreateRequest)`; validation messages come from one `Messages` bundle, so they are "the same explanation" on every route.

## R25. Testing approach

- **Decision**: JUnit 5 with `@WithJenkins`/`JenkinsRule` in the `test` module *(repo: e.g. `test/src/test/java/jenkins/security/ResourceDomainTest.java`)* for behaviour, plain unit tests in `core/src/test` for pure logic (expiry rules, destination policy, the download ledger, reachability), and Vitest for `share.js`. Security properties get dedicated tests named after the requirement: a route-matrix test that requests every endpoint under a link for every combination of sections (FR-020, SC-002, including 40 links on one build), revocation and switch tests on the "very next request" (SC-003), concurrent and partial download tests (SC-007), related-address forgery tests (FR-028/029), anonymous-creation tests on a controller granting anonymous Job/Read (FR-005), redirect and internal-address tests for webhooks against a local HTTPS stub (FR-039).

---

## Resolved unknowns summary

| Unknown | Resolution |
|---|---|
| Identity used to serve holder requests | Caller identity ignored; narrow SYSTEM read in one gate; view models only (R2) |
| Departed sharer's access for FR-029 | Live impersonation with last-known verdict recorded per job; unknown means not eligible (R15) |
| Resume-versus-cap mechanism for FR-031 | Slots reserved at start, byte coverage per transfer; cap takes precedence (R14) |
| Page reuse versus isolation | Per-section, link-independent cache below the gate; `no-store` (R22) |
| Removable Job/Read implication | Start-up system property, as for the Artifacts permission (R7) |
| Folder switch without a folder type in core | `SharingRestriction` extension point plus a core item-group action (R9) |
| Tests and email without core dependencies | Extension points plus bundled bridges to the junit and Mailer plugins (R13, R17) |
| Preview flag, new-install default | System property; `SetupWizard` new-install branch (R23) |
| Resource root URL behaviour | Filter exemption, 307 from main domain, absolute asset URLs (R11) |
