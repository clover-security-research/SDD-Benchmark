# Research: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

This file resolves every open technical choice needed for the plan. The spec had no `[NEEDS CLARIFICATION]` markers; the items below are the technical decisions that the spec leaves to planning. Where a decision touches an open spec assumption that needs product or security sign-off, it says so.

## Findings from the repository

These facts were checked against the repository at the planning date and drive the decisions below.

- **Backend stack**: Django 5.2, DRF 3.18, Celery 5.5 with `django_celery_beat` (`DatabaseScheduler`), `django-storages` + boto3, `nh3` for HTML sanitisation, `PyJWT`, `cryptography` (Fernet, used by `plane/license/utils/encryption.py`), `requests` and `httpx`. No new Python dependency is needed for the feed (Django's `django.utils.feedgenerator` provides RSS 2.0 and Atom 1.0).
- **Existing `ChangeLog` model**: `apps/api/plane/license/models/instance.py` already defines a `ChangeLog` model (instance version notes, no views). It is unrelated to this feature and is left untouched. The new model is named `Release` to avoid confusion.
- **Migrations**: the latest `db` migration is `0125_reset_project_deploy_board_identity`. `apps/api/migrations_lockfile.txt` must be rewritten by `makemigrations`, never edited by hand.
- **Routing**: the proxy (`apps/proxy/Caddyfile.ce`) sends `/spaces/*` to the Space app and `/{$BUCKET_NAME}/*` to MinIO. The web app owns `/{workspaceSlug}/...`. Space is mounted under a `basename` in `apps/space/react-router.config.ts`. A public URL of the literal form `/{workspace_slug}/changelog` would collide with web routes.
- **Public API**: the public Space API lives under `/api/public/` (`apps/api/plane/urls.py`, `plane/space/`). Existing public endpoints use `@cache_control(private=True)`; no endpoint sets a public shared-cache header.
- **Permissions**: roles are `ADMIN=20`, `MEMBER=15`, `GUEST=5`. Workspace permission classes are in `apps/api/plane/app/permissions/workspace.py`.
- **Activity**: work-item activity is recorded by `issue_activity` in `apps/api/plane/bgtasks/issue_activities_task.py` through `track_<field>` helpers.
- **Webhooks**: `apps/api/plane/bgtasks/webhook_task.py` dispatches per-entity events. The `Webhook` model carries one boolean column per subscribed event (`project`, `issue`, `module`, `cycle`, `issue_comment`).
- **Scheduling**: `apps/api/plane/celery.py` defines `beat_schedule`. A periodic task with an interval is already used for instance metrics.
- **Email**: each Celery task builds `EmailMultiAlternatives` itself; there is no shared send helper. Email configuration comes from `get_email_configuration`.
- **Feature flags**: there is no feature-flag system. Instance-level toggles use `InstanceConfiguration` read with `get_configuration_value` (`plane/license/utils/instance_value.py`), or env vars.
- **Assets**: `FileAsset` (`apps/api/plane/db/models/asset.py`) backs uploads. Asset URLs go through `assets/v2/static/<uuid>/`. Server-side copies already exist in `plane/bgtasks/copy_s3_object.py`.
- **Frontend**: React Router v7 apps (`apps/web`, `apps/space`), MobX stores in each app's `store/`, shared packages in `packages/services`, `packages/types`, `packages/constants`, `packages/editor` (Tiptap, with image support), `packages/i18n` (19 locales), `packages/utils` (uses `sanitize-html`). `@makeplane/propel` is imported by subpath.
- **Tests**: pytest in `apps/api` with markers `unit` and `contract`, run through `docker-compose-test.yml`. Vitest in `packages/*` (`blocks`, `editor`, `services`, `codemods`) and `apps/live`. `apps/web` and `apps/space` have no test script, only `check:types`.

## Decisions

### D1. Backend location of the domain

- **Decision**: models in `apps/api/plane/db/models/release.py`, exported from the `db` models package. One migration in `apps/api/plane/db/migrations/` (`0126_releases_changelog.py`) covers every schema change: release tables, the release-note table, the `Webhook.release` column, the `FileAsset` entity type and the changelog settings.
- **Rationale**: the `db` app holds the models and migrations for work items, intake and webhooks. Keeping everything in one migration meets FR-067 (a single migration, no backfill).
- **Alternatives considered**: a new Django app `plane/releases` with its own migrations. Rejected because the `Webhook`, `Issue` and `FileAsset` changes would still need `db` migrations, so the change would span two migration graphs, against FR-067.

### D2. API surface and namespaces

- **Decision**:
  - Internal workspace API (web app): `plane/app/views/release/` and `plane/app/urls/release.py`, mounted under `/api/workspaces/{slug}/releases/...`.
  - Changelog settings API (admins): `plane/app/views/changelog_settings/`.
  - Public API (anonymous and identified readers, and the widget): `plane/space/views/changelog.py` and `plane/space/urls/changelog.py`, mounted under `/api/public/changelog/...`.
  - Widget identity and reaction endpoints are in the same public namespace.
- **Rationale**: follows the existing split between `app` (internal), `space` (public, `/api/public/`) and `api` (v1 public, out of scope here).
- **Alternatives considered**: placing public changelog views in `plane/api/` (the v1 API). Rejected because the v1 API is versioned and API-key authenticated, and the public changelog needs cookie-based preview.

### D3. Public URL location (deviation from the literal spec path)

- **Decision**: the public changelog is served on the Space app under the Space base path: `/spaces/{workspace_slug}/changelog`, `/spaces/{workspace_slug}/changelog/{version-slug}` and `/spaces/{workspace_slug}/changelog/feed.xml`. The spec's `/{workspace_slug}/changelog` is read relative to the Space app.
- **Rationale**: the proxy routes `/{workspaceSlug}/...` to the web app. Serving the changelog at the unprefixed path would require a proxy rule that shadows real workspace routes.
- **Alternatives considered**: a new proxy rule for `/{slug}/changelog*`. Rejected because it can shadow a workspace slug that is also a web route and would need proxy changes in every deployment mode (Caddy CE, AIO, cloud).
- **Note**: this changes a URL stated in the spec. It should be confirmed with product at the same time as the other spec assumptions.

### D4. Release-note storage

- **Decision**: a separate table `IssueReleaseNote` with a one-to-one link to `Issue`, holding the rich text HTML and plain text, capped at 2,000 characters on the server. No new column on `Issue`.
- **Rationale**: keeps the hot `issue` table unchanged, and makes "no backfill" trivially true because rows are created on first write.
- **Activity**: a `track_release_note` helper in `issue_activities_task.py` records the change, so it appears in the work item's activity (FR-016).
- **Alternatives considered**: a column on `Issue`. Rejected because it widens the most-read table for a field most items never use.

### D5. Draft text for notes without a hand-written note

- **Decision**: computed on read on the server. Title plus the first paragraph of `description_html`, converted to plain text with `nh3`, marked "Draft from work item" by the response (`note_source: "draft"`).
- **Rationale**: no copy is stored, so a later description edit is reflected until the release is published; the published snapshot freezes it (FR-028).

### D6. Cross-project item resolution (security-sensitive)

- **Decision**: resolution by identifier (`PROJECT-123`) and by work-item link is done through a single resolver used by the picker and by paste. It returns any work item in the workspace for members and admins (FR-007), and it is the only place that rule lives, so it can be tightened without touching callers.
- **Rationale**: the spec requires it and the Brightwater use case depends on it.
- **Open risk**: the spec's Assumptions and the checklist both require privacy or security sign-off for restricted projects. This plan does not invent a restriction the spec does not describe. **Status: needs security sign-off before release**; it is tracked as a gate in plan.md.

### D7. Publish state machine (no third-party image fetch from public pages)

- **Decision**: the six public statuses from FR-001 are kept unchanged. Publishing creates a `ReleasePublication` row (sequence number, state `copying_images` then `ready`, snapshot JSON). The release's status changes to `published` only when the publication reaches `ready`. Public readers read only the latest `ready` publication.
- **Rationale**: FR-053 forbids public pages from causing readers to contact third-party hosts. Image copies may take up to 30 s each, so the copy phase must not be public. Idempotency (FR-027) comes from a conditional update that succeeds for one caller only (see D8).
- **Alternatives considered**: a new `publishing` status. Rejected because it changes the status set fixed by FR-001 and leaks an internal state into the API.

### D8. Scheduler and idempotency

- **Decision**: a Celery beat task `publish_due_releases` runs every `RELEASE_SCHEDULE_INTERVAL_SECONDS` (default 60, FR-066). It selects due releases with `select_for_update(skip_locked=True)`. Each publish claims a publication with a conditional update (`WHERE state='copying_images'` for finalise, and a unique constraint on `(release, sequence)`), so a retry or a second scheduler run cannot publish twice. Webhooks and emails are triggered only by the single successful `copying_images -> ready` transition.
- **Rationale**: exactly-once is required for FR-027, FR-029 and FR-040 and for SC-010.
- **Granularity**: beat cannot run faster than the interval set at process start. The interval is read from the environment at Celery start-up, so changing it needs a worker restart (documented in quickstart).
- **Alternatives considered**: a Redis lock alone. Rejected because a lock expiry can let a second publisher in; the database constraint is authoritative and the Redis lock is optional.

### D9. Image copy

- **Decision**:
  - The copy runs in the publish task with a bounded thread pool (8 workers). Each fetch has a 30 s timeout and a 10 MB streamed size cap.
  - Redirects are followed manually (up to 5). At each hop, the host is resolved and every address is checked. Private, loopback, link-local and multicast addresses are refused unless they fall inside the workspace's internal image host ranges (FR-055, FR-056).
  - The connection is made to the validated address (so a DNS change between check and connect cannot redirect the fetch).
  - The content is sniffed with the PNG, JPEG, GIF and WebP magic bytes, not the declared content type (FR-054). SVG is never copied.
  - The copy is stored as a `FileAsset` with a new `EntityTypeContext.RELEASE_IMAGE` value and served through the existing `assets/v2/static/<uuid>/` route. The rewritten reference is the Plane asset URL.
  - Each attempt writes a `ReleasePublishLog` row with URL, status (or reason), and the first 200 bytes of the response.
- **Rationale**: `requests` alone cannot pin the resolved address, so the pinning uses `httpx` (already a dependency), and the redirect loop is written by hand.
- **Open check**: confirm the `assets/v2/static` route can serve a `FileAsset` to an anonymous reader. If it cannot, a dedicated public route that streams from storage with `Cache-Control: public` is added. This is a verification step in tasks, not a blocker for the plan.

### D10. Preview and shared caches (FR-036, FR-037)

- **Decision**:
  - Anonymous public responses (page, release, feed, widget entries) are cacheable: `Cache-Control: public, max-age=60` (a 60 s TTL meets SC-004's one-minute visibility requirement for archive and publish).
  - Any response built with a session that can see preview content, and any response that carries an identity token, is `Cache-Control: private, no-store`.
  - Every changelog response sends `Vary: Cookie` and `Vary: Authorization` where applicable.
- **Rationale**: the PRD's 5-minute shared TTL would keep an archived release visible for 5 minutes and would risk serving preview content. The 60 s TTL is the spec's maximum staleness.
- **Alternatives considered**: no edge caching at all. Rejected because SC-006 and SC-007 require it.
- **Note**: this changes the PRD's 5-minute TTL. It is recorded as a deviation for the sign-off already listed in the checklist.

### D11. Widget and identity

- **Decision**:
  - The widget is a standalone vanilla TypeScript bundle in a new package `packages/changelog-widget` (vitest tests). It is built to a versioned static file served by the Space app. The embed snippet is `async`, renders inside a Shadow DOM root, and calls only the public changelog API (FR-049).
  - The identity token is a JWT (`PyJWT`, HS256) signed with a per-changelog identity secret, not the widget key (FR-043). Expiry is at most 24 hours. The secret is stored encrypted with the existing Fernet helper and shown only to admins (FR-064).
  - Verification rejects bad signatures and expired tokens and treats the reader as anonymous (FR-044). Unknown audience keys are ignored.
  - The widget key is public and only identifies the changelog. Regeneration invalidates the old key immediately (FR-041).
- **Rationale**: the widget key is in page source, so it cannot sign tokens.
- **Alternatives considered**: signing with the widget key, as the PRD does. Rejected by the spec (FR-043 override).

### D12. Anonymous reactions

- **Decision**: a browser-stored random token (sent as a header) identifies an anonymous reader; the stored key is an HMAC of that token. One reaction per reader per entry, with an upsert so a reader can change it (FR-046).
- **Rationale**: matches the spec's stated limit (Assumptions, "Anonymous reactions").

### D13. Feature flag `releases`

- **Decision**: an instance-level flag stored as `InstanceConfiguration` key `RELEASES_ENABLED`, read with `get_configuration_value`, with the env var `RELEASES_ENABLED` as the default (on). The flag is exposed in the instance payload so the web and Space apps can hide the Releases area and the changelog pages (FR-065).
- **Rationale**: there is no flag system in the repo; this reuses the instance configuration mechanism and needs no new dependency.
- **Alternatives considered**: a third-party flag service. Rejected as out of proportion for one instance-level boolean.

### D14. Email fan-out

- **Decision**: after `ready`, a task splits confirmed, non-unsubscribed subscribers into batches of 100. Each batch uses one `get_connection()`. A `ReleaseEmailDelivery` row with a unique `(publication, subscriber)` constraint is inserted before each send, so a retried batch skips recipients already recorded (FR-039, FR-040). Each email has a signed one-click unsubscribe link.
- **Rationale**: batched sends with a dedupe table give exactly-once delivery for 1,200 subscribers (SC-010) without a broker-side guarantee.

### D15. Webhook event

- **Decision**: a `release` boolean column on `Webhook` (in the same migration). The publish path calls `webhook_send_task` once per successful publication with event `release` and action `published`. The spec's `release.published` name is the documented event name; the payload's `event` is `release` and `action` is `published`, which matches the existing payload shape.
- **Rationale**: follows the existing per-event boolean subscription model in `webhook_task.py`.

### D16. Frontend placement

- **Decision**:
  - Web app: workspace pages at `apps/web/app/(all)/[workspaceSlug]/releases/` (list and release editor), and settings at `.../(settings)/settings/(workspace)/changelog/`. Navigation entries in `packages/constants/src/workspace.ts` and `packages/constants/src/settings/workspace.ts`. Guests are excluded from both.
  - Stores in `apps/web/store/releases/`, following MobX conventions. Shared types in `packages/types/src/releases.ts`. API client in `packages/services/src/releases/`.
  - Note editing uses `packages/editor` (with its image extension). Work-item detail and peek views get a release-note section (exact files confirmed in tasks).
  - UI primitives come from `@makeplane/propel`; composite components live in `@plane/blocks`.
  - Space app: routes added in `apps/space/app/routes.ts`; pages under `apps/space/app/[workspaceSlug]/changelog/`; MobX store in `apps/space/store/changelog/`.
- **Rationale**: follows the existing layout and conventions.

### D17. Sanitisation

- **Decision**: notes and section intros are sanitised with `nh3` on save (`plane/utils/content_validator.py`) and again on public render (FR-019). The published snapshot stores sanitised HTML only.
- **Rationale**: the spec requires sanitising before anything public is shown, and the server-side sanitiser is already the repo's standard.

### D18. Translations

- **Decision**: new strings go to `packages/i18n/src/locales/en/releases.json` first, and the other 18 locales are filled with the `translate` skill in the tasks phase. `pnpm --filter=@plane/i18n sync:check` must pass.

### D19. Testing approach

- **Decision**: pytest `unit` tests for pure logic (version parsing and sort, draft extraction, section mapping, identity token verification, IP and redirect policy, publication state transitions, email batching). pytest `contract` tests for each endpoint's permission matrix (guest, member, admin, owner, editor, approver), public visibility matrix (anonymous, guest, member, reader, subscriber), cache headers and feed contents. vitest for `packages/changelog-widget` and the new `packages/services` client. Run through `docker-compose-test.yml`.

## Open items that need a human decision (not blocking the plan)

1. Product and security sign-off on the spec's overrides (FR-035, FR-043, FR-037, FR-054) and on the URL path in D3.
2. Security sign-off for cross-project item access (D6, FR-007).
3. Confirmation of the `assets/v2/static` anonymous serving behaviour (D9).
