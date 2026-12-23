# Research: Releases & Public Changelog

## Repository Fit

### Decision: Extend the existing Django application and database model package

**Rationale**: Plane's API is a Django/DRF application in `apps/api/plane`. Shared audited models are in `plane/db/models`, with workspace membership and roles in `plane/db/models/workspace.py`. Existing workspace and issue endpoints use DRF views, serializers, and workspace-scoped querysets. The database already uses PostgreSQL and has a migration-lock workflow.

**Alternatives considered**: A new backend service or a separate feature database. Both add deployment, authentication, and data ownership boundaries without a need that Plane's existing API cannot meet.

### Decision: Keep workspace management in `apps/web`, public pages and widget in `apps/space`

**Rationale**: Workspace settings and authenticated product routes live in `apps/web/app/(all)/[workspaceSlug]`; workspace settings navigation and permission checks are shared there. The shared rich-text editor is `@plane/editor`, wrapped by the web app. `apps/space` is the existing separate React Router app for public-facing content and has a matching API namespace in `plane.space`. The embeddable widget will use a Plane-hosted iframe route in `apps/space`, with a small loader snippet generated in workspace settings.

**Alternatives considered**: Put all interfaces in `apps/web`, which would couple anonymous pages to the authenticated workspace shell; use `apps/admin`, which is for instance administration rather than workspace features; create a new frontend app, which would duplicate routing and deployment infrastructure.

### Decision: Use existing PostgreSQL, Celery, Redis, and S3-compatible storage

**Rationale**: The API dependencies pin Django 5.2, DRF 3.18, Celery 5.5, and django-celery-beat; the system already runs workers and a beat scheduler. Existing storage upload flows use `FileAsset` and S3-compatible storage. Celery is already used for email, webhooks, and issue activity.

**Alternatives considered**: Add a separate scheduler, mail platform, or object store. Existing infrastructure supports the necessary functionality and retry patterns.

## Feature Decisions

### Decision: Model releases as workspace-level records with explicit release roles

**Rationale**: Releases span projects and editors may not belong to every source project. Release ownership/editorship is therefore independent of project membership. Every query and mutation remains scoped to the workspace, and Guests are explicitly denied even though generic workspace entity permissions may permit Guest reads.

**Alternatives considered**: Attach each release to a project or rely on the source issue's project permission. Both conflict with cross-project assembly and release editors changing notes outside their project.

### Decision: Store the contributor-authored Release note on the work item and snapshot release content separately

**Rationale**: The spec defines Release note as a work-item property and requires edits made in a release to update that source property and its issue activity. At publication, copy rendered item details and note content into a release publication snapshot, so later issue changes cannot silently change published content. An intentional edit to a published release refreshes that snapshot and updates public surfaces in place.

**Alternatives considered**: Store all notes only on a release item (would fork the work-item note); render current issue fields for public pages (would silently rewrite published releases).

### Decision: Persist a publication snapshot and preserve a version-based canonical public slug

**Rationale**: Release pages need stable links and must represent content at publication. Assign a unique public slug from the parsed/display version when first published and retain it as the canonical path when owners later correct the version or name. Archived releases return unavailable. Use a suffix if two releases share a version slug.

**Alternatives considered**: Recompute the URL from the current version on each request, which would break shared links on version corrections; key only by random UUID, which is stable but does not meet the version-based path requirement.

### Decision: Use persisted `publish_at` with an ETA task and a periodic due-release reconciliation task

**Rationale**: Celery handles immediate work; a persisted schedule is durable state. Queue a publication task after a transaction commits and keep a periodic database sweep to recover missed tasks after worker/broker restarts. The task must re-read and lock the release, compare `publish_at` against UTC now, and perform an idempotent transition. Public queries must require an actually published state and publication time no later than now, so delays fail closed and cannot break embargoes. The UTC instant and the submitted IANA timezone are both stored for display and daylight-saving correctness.

**Alternatives considered**: An in-memory timer or long-lived task without a database sweep, which can be lost during deploys; making Celery beat the only scheduler, which can add up to a beat interval of delay.

### Decision: Keep anonymous public reads in `plane.space`; separate public serialization from preview and identified-widget serialization

**Rationale**: The root URL configuration mounts `plane.space` under `/api/public/`. Anonymous public serializers can hard-filter to published, non-archived releases and untargeted content. Preview requires an authenticated member/admin with release access. Identified widget responses apply audience membership server-side. These paths must not share an authorization shortcut.

**Alternatives considered**: Reuse workspace APIs for anonymous reads, which broadens their auth behavior and increases accidental data exposure risk; return all content and filter audiences in the browser, which discloses targeted data.

### Decision: Use a public widget identifier and asymmetric reader-token key pair; serve the widget in an iframe

**Rationale**: The generated embed snippet needs a non-secret workspace widget identifier. Customer identity and audience claims must be signed by trusted customer-side code, so signing material must never appear in the browser snippet. Generate an RS256 key pair at setup/rotation, retain the public verification key in Plane, and disclose the private key once for server-side use by the customer application. Rotate the widget identifier and verification key together. Verify short-lived signed identity claims in the widget API; cap expiry at 24 hours. The Plane-hosted iframe keeps Plane's CSS and app code isolated from the embedding page.

**Alternatives considered**: Expose an HMAC signing secret in JavaScript, which would let any visitor forge readers/audiences; retain a shared HMAC secret in Plane, which requires recoverable secret storage; implement a full external OIDC integration, which exceeds the specified widget credential flow and adds configuration dependencies; inject the entire widget DOM into a host page, which couples styles and runtime environments.

### Decision: Persist subscriber confirmations and per-release delivery idempotency

**Rationale**: Use a one-way token hash and expiry for the 48-hour double-opt-in link, and a unique delivery record per subscriber and release. Queue delivery through Celery, retry failures, and mark successful delivery once. Never include targeted release/section/item content in subscriber email.

**Alternatives considered**: Synchronous email from a publish request, which makes publication depend on mail latency; relying on task retries without unique delivery state, which can send duplicates.

### Decision: Extend Plane's webhook event registry for the published event

**Rationale**: The repository already has webhook subscriptions, signing, logs, and retry behavior in `plane/db/models/webhook.py` and `plane/bgtasks/webhook_task.py`. Add a workspace release-published event to that system and dispatch after the database publication transaction commits. Keep delivery idempotent by event/release identifier.

**Alternatives considered**: Add a parallel webhook delivery stack, which duplicates security and retry behavior; emit the event before commit, which could announce a release that did not publish.

### Decision: Copy external/internal images using existing URL security protections and existing asset storage

**Rationale**: Reuse `plane/utils/url_security.py` controls for URL validation, redirects, DNS/IP checks, and bounded fetches, and `FileAsset`/S3 storage for public copies. Restrict internal hosts using workspace-admin allow-list settings. Keep original URL and structured failure status/detail if a copy fails; do not let arbitrary image URLs bypass SSRF controls.

**Alternatives considered**: Have public pages load source URLs directly, which may depend on reader access and expose visitors to source-host requests; use an unrestricted server-side fetch, which creates an SSRF path.

### Decision: Keep release strings in the standard i18n source and synchronize locales

**Rationale**: The repository's source of truth is `packages/i18n/src/locales/en`, and every locale must have the same key set. Add a dedicated release namespace or follow the existing namespace convention for each owning app and include the i18n sync check in implementation validation.

**Alternatives considered**: Inline strings or add English-only keys, which bypass the existing localization workflow.

## Specification Resolutions

- The spec's assumption resolves the feed ambiguity in favor of embargo safety: scheduled releases do not appear in the public feed before publication.
- Parsed semantic versions sort ahead of fallback values; unparseable versions remain usable and sort after parsed versions using target date and stable creation/ID tie-breakers.
- A release's first-publish public slug remains canonical after a name/version correction; current display fields update in place.
- Approval is required by default. A parsed non-zero patch release can publish/schedule from draft without approval; invalid or zero-patch versions follow the configured approval rule.
- Audience-targeted content is excluded from public page/feed/email output even when its parent release is public. For the widget, a reader must match at least one audience at each applicable target level; no match means no disclosure.
- Use RSS 2.0 for the specified public feed, with the latest 50 published releases and full untargeted notes.
- Target performance numbers are treated as API response-time budgets and will need measurement with representative workspace data and cache behavior during implementation.

## Known Product/Deployment Boundary

The spec mentions Cloud beta/GA and self-managed rollout/instance feature control but supplies no concrete deployment flag names or rollout configuration. Implementation should use Plane's existing feature-control mechanism and keep rollout gating at the workspace/API boundary; exact Cloud milestone operations are deployment configuration, not a new service architecture decision.
