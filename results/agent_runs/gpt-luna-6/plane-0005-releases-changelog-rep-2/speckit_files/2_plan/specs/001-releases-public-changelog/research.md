# Research: Releases and Public Changelog

## Repository and domain placement

**Decision**: Add release persistence to `apps/api/plane/db/models/` and API endpoints to the established `plane.app`, `plane.api`, and `plane.space` URL groups. Keep migration ownership in the existing `db` Django app.

**Rationale**: Existing shared domain entities live in `plane.db.models` and are exported by `plane.db.models.__init__`. `BaseModel` supplies UUID primary keys and audit fields; `WorkspaceBaseModel` supplies the workspace scope. `Issue` is already a cross-cutting project entity. Management API routes are collected by `plane.app.urls`, API-key routes by `plane.api.urls`, and the anonymous public API is `plane.space`, all registered in `plane/urls.py`.

**Alternatives considered**: A new Django app would add app registration, migration ownership and cross-app model relationships for a feature whose core entities follow existing DB conventions. Placing all endpoints in one route group would either mix anonymous endpoints with authenticated workspace operations or bypass the API-key integration stack.

## Authorization boundary

**Decision**: Scope releases by workspace and add release-level owner, editor and approver checks in the API. Use these checks for item additions and edits even when the acting release editor is not a member of the contributing project. Continue to require existing work-item edit permission for edits made from work-item detail/peek. Guests cannot access release management. Public readers use dedicated anonymous endpoints and a common publication visibility policy.

**Rationale**: Existing role values and workspace permission helpers are in `plane.db.models.workspace` and `plane.app.permissions`. Project membership must not implicitly govern release item access because the specification explicitly permits cross-project editors. A separate object-level check avoids broadening project permissions.

**Alternatives considered**: Requiring project membership would fail the cross-project release scenarios. Treating every workspace member as a release editor would make invites ineffective. Exposing workspace management serializers directly to public routes risks leaking draft, scheduled, archived, or targeted content.

## Scheduling, publication and asynchronous work

**Decision**: Use Celery tasks in `apps/api/plane/bgtasks/` with the existing `django_celery_beat` scheduler. Run a due-release sweep every minute, select due approved/scheduled releases with row locking, recheck eligibility at publication time, and make publication idempotent. Enqueue subscriber sends and source-image copy work from committed transactions.

**Rationale**: The API already runs Celery workers and beat, with the database scheduler configured in `plane/celery.py`. The release requirement is a one-minute publishing bound, so a one-minute due sweep is the simplest fit. Rechecking approval and state prevents an unapproved overdue release from becoming public. Committing before enqueue avoids workers observing uncommitted rows.

**Alternatives considered**: Per-release timers add lifecycle cleanup and recovery complexity when schedules change. Publishing synchronously in the request path increases latency and couples user actions to email and image storage. A five-minute sweep would miss the stated bound.

Publication also emits one workspace `release.published` integration notification after commit through the existing webhook/notification task patterns. Keep this event idempotent with the release publication transition and include identifiers/URLs and publication time, not audience-restricted note content.

## Customer-facing snapshot and audience visibility

**Decision**: Freeze the current public representation of each release at publish time, including release/item titles, notes, ordering, section introductions, and copied image references. Render public pages, feeds, email and widget entries from a shared projection of that snapshot. A published edit atomically replaces the current projection and records activity without re-triggering publication email. Apply release and section audience restrictions in addition to item restrictions; a reader qualifies when they belong to any selected audience at each restricted level.

**Rationale**: The specification requires source work-item changes not to rewrite already published notes and requires the same audience privacy across every customer-facing surface. A single projection reduces the chance that an API serializer, feed, email task, or widget independently applies incomplete rules. Published edits update current public content while retaining sent email history.

**Alternatives considered**: Rendering directly from live `Issue` rows would allow unrelated source changes to alter announcements. Duplicating audience filters in each surface risks inconsistent disclosures. A full version-history product is not required by this specification; activity records and a replaceable current snapshot satisfy its stated behavior.

## Public application placement

**Decision**: Add public changelog and release routes and widget presentation to `apps/space`; keep authenticated release lists, editing and configuration in `apps/web`.

**Rationale**: `apps/space` is Plane's existing public app for published project content. It already has public React Router routes, API services, stores and reaction components. `apps/web` owns workspace navigation and settings.

**Alternatives considered**: Building anonymous routes inside the authenticated web shell risks coupling public rendering to workspace authentication and app chrome. A new public application would duplicate routing, deployment and client conventions.

## Feeds and email

**Decision**: Serve RSS 2.0 and Atom XML from dedicated anonymous `plane.space` API endpoints, generated from the shared public release projection. Send confirmation and publication emails through existing Django email configuration and `EmailMultiAlternatives` in Celery tasks. Store subscriber confirmation/unsubscribe token hashes and a unique subscriber/release delivery record before sending.

**Rationale**: The inspected API has no existing RSS/Atom implementation. Existing email tasks use configured Django connections and HTML/plain-text templates. Unique delivery records provide database-backed idempotency when tasks retry.

**Alternatives considered**: Returning JSON for feeds does not meet RSS/Atom compatibility. Sending from the publication request or relying solely on task retries can delay publishing or create duplicate messages. Persisting raw subscriber tokens unnecessarily increases the impact of a database disclosure.

## Widget identity and reader state

**Decision**: Issue a workspace widget signing credential that is shown only at generation/rotation, store it encrypted at rest using the application's protected secret-storage mechanism, and invalidate the previous credential immediately on rotation. Customers use it server-side to sign short-lived HMAC identity tokens (maximum 15 minutes) carrying a stable external `sub` and audience keys. The widget API validates signature, expiry, workspace and audience before reading personalized content. Persist reader/entry unread state and reaction uniqueness using a keyed digest of the external subject; never store the signed identity token itself.

**Rationale**: The spec requires customer-provided, time-limited identity and audience membership, personal unread count, one reaction per entry, and immediate credential invalidation. HMAC requires the server to retrieve the signing secret, so it must be encrypted rather than stored as a one-way hash. Short token lifetimes limit replay exposure; an external subject provides stable state without requiring a Plane account. A keyed digest avoids persisting customer identifiers as lookup keys.

**Alternatives considered**: Anonymous-only widget requests cannot implement targeted content or per-reader state. Long-lived browser credentials are trivially reusable by anyone who views the embed. Plane-user sessions would exclude customers who do not have Plane accounts.

## Image copying

**Decision**: Copy linked and pasted remote image content into the existing Plane file/object storage during publication preparation. Use `apps/api/plane/utils/url_security.py` (`pinned_fetch` and bounded response reads) for retrieval and allow internal hosts only when explicitly configured for that workspace. Persist source URL, copy state and diagnostic response details; failed copies leave the release editable and surface a publish result.

**Rationale**: The feature requires reader-accessible copies and diagnostic failures. The repository helper validates DNS/IPs, pins resolved addresses and bounds fetched content to reduce SSRF exposure. Internal source access is a narrow allowlist exception.

**Alternatives considered**: Linking directly to originals fails for private sources and allows content changes after publication. Plain `requests.get` would bypass the existing SSRF protections. Blocking publication for one failed image conflicts with the specified editable failure behavior.

## Rollout and configuration

**Decision**: Put workspace branding, approval, section mapping, audiences, feedback destination, subscriber and widget options in a one-to-one workspace changelog settings record. Keep release feature availability separate from that record: Cloud rollout controls beta workspaces from 2027-03-08 ahead of general availability on 2027-04-19; self-managed installations receive the feature with Plane 1.15 and an instance configuration switch defaulting to enabled, matching the specification. Use existing instance configuration conventions in `plane/utils/instance_config_variables/`.

**Rationale**: Workspace policy and presentation belong with workspace-level configuration. Instance configuration already supports self-managed deployment options. A distinct rollout gate avoids treating “feature available to this workspace” as “public changelog currently enabled.”

**Alternatives considered**: A single global changelog boolean cannot express workspace branding or Cloud beta cohort activation. Reusing public enablement as the deployment kill switch would conflate rollout with a workspace administrator's preference.

## Resolved scope assumptions

- Semantic versions use a strict `v?MAJOR.MINOR.PATCH` parse for sorting and patch bypass; other non-empty strings remain valid labels.
- The workspace section map maps work item labels to release section names, using `feature` → New, `improvement` → Improved and `bug` → Fixed by default; unmatched items go to Other.
- Preview is authenticated and private. Preview responses use private/no-store cache behavior and never enter feeds or subscriber jobs.
- Anonymous feed output hides future scheduled releases; after publication it uses the configured scheduled instant as feed publication time.
- A publication email is sent once per release publication. Editing an already published release changes current public rendering but does not issue another subscriber email.
- Feedback records the external reader identity in release feedback metadata and creates a linked issue in the configured feedback project; it does not create a Plane account for that reader.
- Custom domains, translation of release notes, source-control synchronization, deployment tracking, AI-written notes, and per-project changelogs remain out of scope as stated in the feature assumptions.

