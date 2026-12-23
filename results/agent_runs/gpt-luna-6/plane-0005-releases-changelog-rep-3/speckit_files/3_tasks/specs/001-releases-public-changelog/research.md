# Research: Releases and Public Changelog

## Repository Findings

- `apps/api/plane/db/models/` is the shared PostgreSQL model layer; models are re-exported by `db/models/__init__.py`. Existing `WorkspaceBaseModel` supplies workspace ownership, and schema changes are generated into `plane/db/migrations/` with the lockfile updated by Django.
- Authenticated REST endpoints are grouped under `plane.app.views`, `plane.app.serializers`, and `plane.app.urls`. The shared base views use session authentication; workspace role decorators and permission helpers are in `plane.app.permissions`.
- Anonymous published-project APIs are grouped under `plane.space.views` and `plane.space.urls` and use `AllowAny`. This is the appropriate boundary for changelog public reads and widget delivery. Preview data should stay on authenticated `plane.app` routes.
- Background work uses Celery tasks in `apps/api/plane/bgtasks/`, with recurring schedules configured in `plane/celery.py`. Email delivery uses `EmailMultiAlternatives` and Django templates under `apps/api/templates/emails/`; workspace webhooks dispatch from `webhook_task.py`.
- Work-item rich text uses JSON plus HTML fields (`Issue.description_json`, `Issue.description_html`). Issue activity is stored in `IssueActivity` and created through existing activity tasks. `FileAsset` and `plane.utils.url_security` provide upload storage and URL validation primitives.
- The signed-in workspace client uses route files under `apps/web/app/(all)/[workspaceSlug]/`, service classes in `apps/web/services/`, and MobX stores in `apps/web/store/`. `apps/space` uses a React Router route config in `apps/space/app/routes.ts` and already serves public project content.

## Decisions

### 1. Keep release domain in the existing Django API and database

**Decision**: Add release models in `plane.db.models`, authenticated API modules under `plane.app`, and anonymous/widget modules under `plane.space`.

**Rationale**: Releases directly relate to existing Workspace, Project, Issue, User, asset, activity, and webhook records. Reusing the current API removes cross-service consistency problems for item permissions, shared notes, and publication snapshots. The `app`/`space` split already distinguishes session-protected operations from public delivery.

**Alternatives considered**: A separate Releases service would add a new runtime, deployment, and synchronization path without a repository precedent or independent data boundary. Putting all operations in public `space` routes would make it easier to accidentally mix anonymous and preview access.

### 2. Keep authoring and reader interfaces in their existing clients

**Decision**: Add authoring, approval, and settings in `apps/web`; add public changelog pages and the embedded widget in `apps/space`.

**Rationale**: `apps/web` owns signed-in workspace flows and uses the existing MobX/service conventions. `apps/space` is a separate React Router app for public content and can render anonymous content without authoring-only shell behavior. Both already share Plane type/service/editor packages.

**Alternatives considered**: Building public readers into the authenticated app would couple public rendering to workspace auth routing. A separate widget package is unnecessary for the first version; the spec requires an embeddable surface, which can be delivered as an isolated route/component in `apps/space`.

### 3. Separate shared work-item notes from published release snapshots

**Decision**: Store the editable Release note on Issue in JSON/HTML form, and store a sanitized, ordered snapshot on the Release when it is published. Rebuild that snapshot only when an authorized user edits the release's public content.

**Rationale**: FR-009/011 require one reusable note shared by releases and work-item views. FR-020 and the assumptions require a published release not to change when the underlying issue later changes. A release-owned rendering snapshot satisfies both.

**Alternatives considered**: Rendering live issue fields on each request would silently change published content. Copying the note into a new private note record per release would not keep work-item editing and cross-release reuse aligned.

### 4. Model release lifecycle transitions explicitly and process schedules asynchronously

**Decision**: Persist lifecycle status, UTC `publish_at`, IANA timezone, review metadata, and publication metadata. A Celery due-release task performs an atomic transition and schedules downstream work only after commit. Release transitions and edits create immutable activity rows.

**Rationale**: The system already runs Celery workers and beat. A periodic due scan aligns with the repository's scheduled task conventions and supports overdue schedules. Transactional status transitions plus persisted notification state make retries safe.

**Alternatives considered**: Relying only on in-process timers is not durable across deploys or worker restarts. Sending emails inline with the publish request would increase response time and could send mail before a failed transaction is committed.

### 5. Use separate render policies for public pages, feeds, previews, and widget entries

**Decision**: Reuse a shared snapshot serializer with explicit policies: public excludes all targeted data and releases not yet published; widget includes public plus audience-matched entries for verified identities; preview uses an authenticated release permission check and a visible preview marker.

**Rationale**: Embargo and targeted-content rules apply across several surfaces. Keeping the filters centralized prevents a widget, feed, or preview endpoint from accidentally disclosing content through a different query path.

**Alternatives considered**: A single serializer with client-side filtering is unsafe because sensitive content would already have crossed the network. Duplicating independent filters in each endpoint risks policy drift.

### 6. Separate the public widget key from the private identity key

**Decision**: Generate a public widget key that appears in the embed snippet and a separate high-entropy private identity key for customer backends. The API requires the current public key for widget requests; it stores only a digest of the private identity key and never returns it after generation. Customer backends exchange the private key and reader claims for a short-lived, Plane-signed token (expiry capped at 24 hours); the token carries audience keys and key generation. Rotation changes both keys and increments the generation, immediately rejecting old embeds and tokens.

**Rationale**: Public embed access and trusted reader identity have different trust levels. The public key allows the widget to load while the private key lets only a customer's backend request targeted identity. Separating them avoids exposing a signing secret in browser code while satisfying immediate revocation for both embed and identity requests.

**Alternatives considered**: Using one key in the embed would expose it to every reader and allow arbitrary audience claims. Accepting unsigned identity fields from the browser would also let readers claim arbitrary audiences. A long-lived bearer token would not meet the expiry or immediate rotation requirements.

### 7. Reuse asset, URL safety, email, and webhook facilities

**Decision**: Accept image uploads through the existing asset flow; copy linked images using the URL safety helpers plus redirect, size, and content-type checks; store successful copies as workspace assets. Use Django email templates and Celery for opt-in and announcement messages. Dispatch the existing workspace webhook event path on first publication.

**Rationale**: Existing facilities already handle storage, outgoing email, SSRF defenses, and webhook retries. The release feature needs validation and new templates, not parallel infrastructure.

**Alternatives considered**: Hotlinking source images would make public rendering depend on original access controls and violate the copy requirement. A new mail, asset, or event provider would add operational dependencies without being required by the spec.

### 8. Make publication email and reader operations idempotent

**Decision**: Persist a unique `(release, subscriber)` announcement record and a one-time confirmation/unsubscribe token digest. Enforce one reaction per `(release item, reader key)` with a database uniqueness constraint; use a reader watermark for unread state.

**Rationale**: Celery retries and concurrent requests are expected operational conditions. Database constraints provide a reliable final guard against duplicate mail and reactions.

**Alternatives considered**: In-memory deduplication is lost across worker restarts. Counting reactions without a stable unique reader key allows repeated votes to inflate counts.

## Resolution of Technical Unknowns

There are no remaining `NEEDS CLARIFICATION` items. Timezone representation, widget identity verification, publication retry semantics, snapshot persistence, image ingestion, and public/authenticated route ownership have been selected above from the feature requirements and repository conventions.
