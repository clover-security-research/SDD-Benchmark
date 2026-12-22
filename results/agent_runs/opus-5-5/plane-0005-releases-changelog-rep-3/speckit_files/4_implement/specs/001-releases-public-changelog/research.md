# Research: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Phase 0 resolves every open technical question raised by the Technical Context in [plan.md](./plan.md). Nobody was available to answer questions. Every decision below was made from the spec, the existing code and the constraints in `AGENTS.md`. Each one is recorded as Decision / Rationale / Alternatives considered. Paths are relative to the repository root.

---

## R1. Where the backend code lives

- **Decision**: Use the existing Django layout rather than a new Django app.
  - **Models**: `apps/api/plane/db/models/release.py` and `apps/api/plane/db/models/changelog.py`, exported from `plane/db/models/__init__.py`. One migration in the `db` app, generated with `makemigrations db -n releases_changelog`. It rewrites `apps/api/migrations_lockfile.txt`, and the migration and lockfile are committed together.
  - **Session (app) API**: `plane/app/views/release/` and `plane/app/views/changelog/`, with URLs in `plane/app/urls/release.py`, mounted under `api/workspaces/<slug>/...`.
  - **Public (anonymous) API**: `plane/space/views/changelog.py` and `plane/space/views/changelog_widget.py`, with URLs in `plane/space/urls/changelog.py`, mounted under `api/public/`.
  - **CI API**: `plane/api/views/release.py`, with URLs in `plane/api/urls/release.py`, mounted under `api/v1/` with API-key auth. Its OpenAPI decorators go in `plane/utils/openapi/decorators.py` as `release_docs`.
  - **Domain logic**: framework-light modules in `plane/utils/releases/`:
    - `version.py`, `slug.py`, `transitions.py`, `access.py`, `audience.py`, `render.py`, `snapshot.py`, `identify.py`, `images.py`, `cache.py`, `scheduling.py`.
    - Views stay thin. The rules are unit-testable without HTTP.
  - **Background tasks**:
    - `plane/bgtasks/release_publish_task.py`: publish, the due-release sweep and fan-out.
    - `plane/bgtasks/release_image_task.py`: image copying.
    - `plane/bgtasks/changelog_email_task.py`: confirmation and publish emails.
    - All three are added to `CELERY_IMPORTS`.
- **Rationale**: Every Plane domain (cycles, modules, stickies, intake) keeps models in `plane/db/models`, and the lockfile workflow assumes it. Separating pure rules (state machine, version parsing, visibility filtering, token verification) from views matches the spec's heavy rule set and the test-per-feature requirement in AGENTS.md.
- **Alternatives considered**: A new `plane/releases` Django app with its own migrations. It would add a lockfile line and a cross-app FK onto `db.Issue`/`db.Workspace` with no benefit. Putting the logic in serializers was rejected because it is hard to unit test and is duplicated between the app API and the CI API.

## R2. Storing the per-work-item Release note

- **Decision**: Add a new OneToOne model `IssueReleaseNote` (table `issue_release_notes`) rather than new columns on `issues`.
  - **Fields**: `issue` (OneToOne, `related_name="release_note"`), `note_html`, `note_json`, `note_stripped` (plain text for search and length checks), `updated_by`/`updated_at`.
  - **Writes** go through `plane/utils/releases/notes.py::save_release_note()`. It:
    1. Sanitizes with `validate_html_content` (nh3).
    2. Computes `note_stripped` with `strip_tags`.
    3. Enforces at most 2,000 visible characters on `note_stripped`.
    4. Enqueues `issue_activity` with a new field key `release_note`, handled by a new `track_release_note` in `ISSUE_ACTIVITY_MAPPER`, so both edit paths (work-item view and release editor) record the real actor.
- **Rationale**:
  - `issues` is the hottest table. Many `.values()` and annotate queries and serializers enumerate its columns, so adding three wide text columns would touch every issue read.
  - A side table loads only where needed: detail/peek, the release editor and snapshot rendering.
  - The note's edit permission differs from the issue's: release editors can edit the note without project membership. A separate endpoint and model keep that grant narrow (FR-013).
- **Alternatives considered**: Columns on `Issue` (wider hot table, and the special permission would need field-level checks inside the generic issue PATCH). Reusing `db.Description` was rejected: it is generic and has no length or plain-text guarantees, and it would muddle comment/description semantics.

## R3. Release status machine and approval integrity

- **Decision**: Implement a single transition function, `plane/utils/releases/transitions.py::apply(release, action, actor, **payload)`.
  - **Statuses**: `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`.
  - **Actions**: `submit`, `approve`, `send_back`, `schedule`, `unschedule`, `publish_now`, `mark_published` (worker only), `archive`.
  - **What it does**: validates the actor's role, status preconditions and workspace settings, writes the new status and a `ReleaseActivity`, and returns side-effects (enqueue publish, revoke schedule).
  - **Locking**: all calls run inside `transaction.atomic()` with `select_for_update()` on the release row.
  - **Edit hooks**: another function, `on_content_change(release, change_kind)`, is called by the item, section, audience and version edit endpoints. When the release is `approved` or `scheduled` and `change_kind ∈ {item_added, visibility_widened, became_patch}`, it moves the release back to `draft`. It also clears `approved_by`/`approved_at`, unschedules, and logs the activity `auto_returned_to_draft` with the reason (FR-020).
  - **Patch skip-review**: `skipped_review=True` is stored on the release when it is scheduled or published from `draft` under the patch rule. Unscheduling then returns it to `draft` instead of `approved` (FR-021, US3-5).
  - **Approver eligibility**: active workspace Admin, or a Member listed in `ChangelogApprover`, and not the owner or a current editor (FR-018).
- **Rationale**: One choke point makes the many cross-cutting rules auditable and directly testable: approval required, patch skip, re-approval triggers and self-approval ban.
- **Alternatives considered**: A `django-fsm`-style library (a new dependency for about 8 transitions). Spreading the checks across viewsets was rejected because it is error-prone for embargo and approval integrity.

## R4. Version parsing, sorting and slugs

- **Decision**:
  - **Parsing**: `version.py::parse_version(text)` matches `^[vV]?(\d{1,9})\.(\d{1,9})\.(\d{1,9})$` after trimming. Matches populate `version_major`, `version_minor` and `version_patch` (nullable ints). `is_patch = version_patch is not None and version_patch > 0`.
  - **List ordering**:
    ```python
    F("version_major").desc(nulls_last=True), F("version_minor").desc(nulls_last=True),
    F("version_patch").desc(nulls_last=True), F("target_date").desc(nulls_last=True)
    ```
    Unparsed versions have null majors and naturally sort after parsed ones by target date (FR-007, US1-8). The direction for unparsed target dates is newest first, the same as parsed ties.
  - **Slugs**: `slug.py::make_version_slug(version)`:
    1. Lowercase and NFKD-fold.
    2. Strip the leading `v` when the version parses.
    3. Replace runs of characters outside `[a-z0-9.]` with `-`.
    4. Trim to 60 characters. An empty result becomes `release`.
  - **Uniqueness**: the slug is unique per workspace among non-deleted releases (partial unique constraint). A collision appends `-2`, `-3`, … and retries on `IntegrityError`.
  - **Old slugs**: when the version changes, the old slug goes into `ReleaseSlugRedirect(workspace, slug unique, release)`. The public release endpoint answers an old slug with `{"redirect_to": new_slug}`, which Space turns into a 301. An unpublished or archived target returns not found, so the redirect table cannot leak embargoed slugs.
- **Rationale**: Keeping dots gives readable URLs (`/changelog/3.8.0`). Integer columns give index-friendly ordering without SQL parsing. The redirect table satisfies the "old URL keeps working" edge case.
- **Alternatives considered**: `slugify()` (it drops dots, giving `380`, which is ambiguous). Sorting in Python was rejected because it breaks pagination.

## R5. Work-item access for picking and pasting (FR-004, FR-005)

- **Decision**: `access.py::accessible_issue_queryset(user, workspace)` is the only source for both the picker and paste resolution. It returns issues in projects where either:
  - the user is an active `ProjectMember` with role ≥ Member (15), or
  - the project has `network == ProjectNetwork.PUBLIC (2)` and the user is an active workspace Member or Admin.

  It excludes drafts, soft-deleted issues, archived projects and issues of `deleted_at` projects.
  - **Paste parsing** (`access.py::parse_paste`):
    - Splits on newlines, commas and tabs and trims; blank lines are ignored.
    - Accepts `PROJ-123` (case-insensitive, `^[A-Za-z0-9]{1,12}-\d+$`).
    - Accepts web URLs of the form `/{slug}/browse/PROJ-123/` and `/{slug}/projects/{project_uuid}/issues/{issue_uuid}`. The host must equal the instance's `WEB_URL`/`APP_BASE_URL` host and the slug must equal the current workspace.
  - **Limit**: more than 500 non-blank entries are rejected with 400 before any lookup (US1-4).
  - **Resolution**: a single query on `(project__identifier, sequence_id)` pairs plus UUIDs, intersected with the accessible queryset.
  - **Reporting**: unresolved and inaccessible entries are reported together as `not_found_or_inaccessible`, using the raw input text. Already-present items and in-paste duplicates are reported as `already_in_release`.
- **Rationale**:
  - Plane already expresses "visible project" as `member OR network=2` filters (`app/views/project/base.py`, `search/base.py`).
  - Project Guests are excluded because, depending on `guest_view_all_features`, they may see only their own items. Adding someone else's items through a release would leak them, so the conservative choice is taken.
  - Using one indistinguishable message prevents probing for the existence of secret-project issues.
- **Alternatives considered**: Reusing the global search endpoint (it doesn't support bulk identifier resolution, and its filters differ). Trusting the client to resolve identifiers was rejected because the server check is mandatory.

## R6. Cross-project rows and note editing in the release editor (FR-012, FR-013)

- **Decision**: The release items endpoint returns a deliberately limited serializer, `ReleaseItemRowSerializer`:
  - Item fields: `issue_id`, `identifier` (`PROJECT-seq`), `name`, state `{name, group, color}`, assignees `{id, display_name, avatar_url}`, labels `{name, color}`, `release_note_html`, `draft_note_html` (when the note is empty) and `is_draft_note`.
  - Release placement: `section_id`, `sort_order` and `audience_ids`.

  Note edits use `PATCH /api/workspaces/{slug}/releases/{release_id}/items/{item_id}/release-note/`. Its permission is "release owner, release editor or workspace Admin, and the issue is in this release". It calls `save_release_note` with `actor=request.user`. No other issue endpoint changes its permissions, and the web app renders release rows without links into the project for non-members.
  - **Draft generation** (`render.py::draft_note_html(issue)`): the escaped title as `<p><strong>…</strong></p>` plus the first non-empty `<p>` of `description_html` (BeautifulSoup), re-sanitized. It is computed on read and never stored.
- **Rationale**: Gives exactly the access the spec grants (row view plus note edit) without touching project permissions.
- **Alternatives considered**: Temporary project guest membership (too broad, and it pollutes membership). Storing drafts was rejected because they would go stale.

## R7. Sections, label mapping and audiences

- **Decision**:
  - **Section map**: stored as an ordered JSON list on `ChangelogSettings.section_map`, e.g. `[{"label_name":"feature","section":"New"}, ...]`. Matching is by case-insensitive label name, because labels are per-project and names are the only workspace-wide handle. The default `feature→New`, `improvement→Improved`, `bug→Fixed` applies with fallback `Other`, and the first match in map order wins.
  - **Applying the map**: done once when an item is added. The item is put into the release section with that name, which is created if missing. Later manual moves are kept, and the map is not re-applied.
  - **Audiences**:
    - `ChangelogAudience(workspace, key, display_name)`, soft-deletable.
    - Targeting uses three explicit M2M through tables: `ReleaseAudienceTarget`, `ReleaseSectionAudienceTarget` and `ReleaseItemAudienceTarget`, each a (target FK, audience FK) pair.
    - **Visibility rule** (`audience.py`): a node is visible to reader audiences `A` iff it has no targets (public), or any of its targets is a non-deleted audience whose key ∈ `A`. Targets pointing at soft-deleted audiences still count as "has targets". Content targeted only to deleted audiences therefore stays hidden from everyone (US7-2).
    - **Evaluation order**: release, then section, then item. A child is visible only if all of its ancestors are visible.
    - **Deletion warning**: `GET .../audiences/{id}/usage/` counts distinct releases that reference the audience at any level.
- **Rationale**: Label names are the pragmatic workspace-wide key, given per-project labels. Explicit through tables keep FKs and indexes and avoid JSON-array scans when counting usage.
- **Alternatives considered**: Generic `(target_type, target_id)` rows (no FK integrity). Mapping by label id was rejected because it would need one entry per project.

## R8. Published snapshot and exactly-once publishing (FR-022, FR-023, FR-024)

- **Decision**:
  - **Snapshot model**: `ReleaseSnapshot(release, version:int, content:JSON, created_at)`, unique `(release, version)`. `Release.current_snapshot` points at the live one.
    - `content` is the sanitized public render: release header, ordered sections with sanitized intros, and item notes with `audience_ids` on every node. Image `src` values are rewritten to changelog asset URLs.
    - Readers (page, feed, widget, email, webhook) read only from the snapshot. Each reader applies the audience filter at request time.
  - **Publish path** (`bgtasks/release_publish_task.py`):
    - `publish_release(release_id, schedule_token)` runs inside `transaction.atomic()` with `select_for_update`.
    - It re-checks that the status is `scheduled` and `publish_at <= now`, or that a publish-now request is pending; that `schedule_token` matches (unscheduling rotates it, so a stale ETA task is a no-op); and that the release is not archived.
    - It then:
      1. Calls `snapshot.build()`.
      2. Increments `snapshot_version`.
      3. Sets `status=published` and `published_at`.
      4. Creates `ReleasePublication(release, kind="initial")`, which has a unique partial constraint on `(release) WHERE kind='initial'`.
      5. Writes the activity.
    - `transaction.on_commit` enqueues `fan_out_publication(publication_id)`.
  - **Fan-out claims**: each channel is claimed with a conditional UPDATE, e.g. `ReleasePublication.objects.filter(id=…, webhook_dispatched_at__isnull=True).update(webhook_dispatched_at=now)`. Only the claimant (rowcount 1) dispatches.
  - **Email**: per subscriber, `ReleaseEmailDelivery(publication, subscriber)` is unique. Chunked tasks `get_or_create` it and send only when they flip its status from `pending` to `sending` with a conditional update. Retries resume `pending` rows only.
  - **Cache bump**: publishing increments the changelog generation (R10).
  - **Edits after publish** (name/version, notes, sections): a new snapshot is built with kind `"rerender"`. No email and no webhook are sent (FR-008).
- **Scheduling precision**: two independent triggers, both idempotent:
  1. A Celery `apply_async(eta=publish_at)` enqueued at scheduling time.
  2. A beat task `publish_due_releases` every minute (`crontab(minute="*")`) that publishes any `scheduled` release with `publish_at <= now`.
  
  `publish_at` is stored truncated to the minute (seconds = 0). Both triggers fire at or after `publish_at`, so nothing publishes early, and the beat sweep guarantees publishing within the same minute when the ETA message is lost. If the worker is down, the release stays non-public until a worker runs (edge case).
- **Rationale**: The DB row lock plus unique publication rows give exactly-once semantics even when the ETA task, the beat sweep and a manual retry race. Reading from a snapshot isolates published content from later work-item edits.
- **Alternatives considered**: Redis locks (lost on eviction, not transactional with the status change). Beat only was rejected because the 1-minute crontab alone would still be "within the minute" but becomes fragile under beat drift. Publishing synchronously in the request was rejected because images and fan-out are slow.

## R9. Time zones and DST resolution

- **Decision**: The schedule request carries a `local_datetime` (`YYYY-MM-DDTHH:MM`) and an IANA `timezone` (validated against `zoneinfo.available_timezones()`). `scheduling.py::resolve_local(local_dt, tz)`:
  - **Gap** (non-existent local time): returns the first valid instant after the gap. This is the transition instant, found by checking whether the fold=0 UTC round trip changes the wall time.
  - **Overlap**: returns the first occurrence (fold=0).
  - **Result**: the UTC instant is truncated to the minute. A time ≤ now is rejected.
  
  A dry-run flag (`"dry_run": true`) returns the resolved UTC time without scheduling, so the UI can show it before confirming.
- **Rationale**: Python 3.12 `zoneinfo` is stdlib. A dry run gives the "resolved UTC time is shown before confirming" behaviour without duplicating tz logic in the browser.
- **Alternatives considered**: `pytz` (already a dependency but legacy-API). Client-side resolution was rejected because results would differ between browsers.

## R10. Caching and change propagation (FR-031, FR-032, SC-006)

- **Decision**:
  - **Generation counter**: a per-workspace "changelog generation" integer in Redis (`changelog:gen:{workspace_id}`, with a DB fallback field `ChangelogSettings.cache_generation`). It is bumped on publish, published-release edit/rerender, archive, changelog enable/disable, branding change, audience delete, and widget-key or identify-secret rotation.
  - **Anonymous, non-preview responses** (page list, release page, feed, anonymous widget entries, public assets):
    - `Cache-Control: public, max-age=30, s-maxage=60, stale-while-revalidate=0` and `ETag: "{generation}-{hash}"`.
    - On the server they are cached in Redis under keys that include the generation, so any bump makes new keys immediately.
    - A shared cache therefore serves stale content for at most 60 s, which meets the 1-minute propagation target. The spec's 5-minute ceiling is an upper bound, and 60 s is chosen to meet the 1-minute rule without CDN purge APIs, which self-hosted installs lack.
  - **Personal responses**: any response that depends on the requester gets `Cache-Control: private, no-store` and `Vary: Cookie, Authorization, X-Plane-Changelog-Reader`. This covers:
    - session-authenticated preview;
    - a widget request carrying a valid identify token or preview token;
    - unread state and own reactions.
    
    Endpoints split the shareable part from the personal part. The widget fetches anonymous `entries` (shareable) and then a separate `me` call (no-store) for unread state, own reactions and targeted entries.
  - **Audience-specific entry lists**: cached only server-side in Redis under `changelog:entries:{ws}:{gen}:{sha256(sorted audience keys)}`. They are never marked publicly cacheable (FR-032).
  - **Space SSR**: the route `headers()` for `/:workspaceSlug/changelog*` emits the same public `Cache-Control`. Server-side loaders fetch anonymously and never forward cookies, so SSR HTML is always public content. Preview releases are fetched client-side after hydration from a `no-store` endpoint and merged in with the ribbon (FR-033, US5-2).
- **Rationale**: Splitting public and personal endpoints is the only robust way to keep CDN hit rates high (SC-006 ≥ 95% for anonymous widget entries) while guaranteeing personal data never enters a shared cache (SC-005). Generation keys avoid enumerating keys to invalidate.
- **Alternatives considered**: The existing `plane/utils/cache.py::cache_response` (it keys on path and optional user id only, which is the PRD's unsafe design). CDN purge integration was rejected because it isn't available on self-hosted installs; it can be added later for Cloud.

## R11. Embargo enforcement (FR-029, SC-004)

- **Decision**: Every public read goes through `ChangelogPublicQuerySet.visible()`, which filters `status="published"` and `published_at <= now()` on a workspace with `changelog_enabled` and releases not disabled at the instance level. The rules:
  - **Single response**: the public release endpoint returns the same 404 body and timing path for "unknown slug", "unpublished", "archived" and "changelog disabled". It always runs the same query shape and never branches into a different error message.
  - **Images**: changelog images are stored under a non-public object prefix (`changelog/{workspace_id}/{release_id}/{uuid}`). They are served only through `GET /api/public/changelog/{slug}/assets/{asset_id}/`, which checks that the owning release is visible before redirecting to a short-lived (≤ 5 min) presigned URL. Before publish, the asset returns 404 even if its id is guessed (FR-048).
  - **Feed**: it never queries scheduled releases (spec deviation from the PRD).
  - **Webhook and email**: sent only from the fan-out after the status flip commits.
  - **Preview**: only via session (workspace Member/Admin) or a release-scoped preview token (R13).
  - **Error and log text**: the space-app 404 page is static. The `Release` id is never accepted on public endpoints, only slugs.
- **Rationale**: Centralizing visibility in one queryset makes the embargo test suite (contract tests per surface) straightforward.
- **Alternatives considered**: Public-read S3 objects (unguessable keys are still public once a key leaks, and they can't be revoked at archive).

## R12. Widget delivery and embedding

- **Decision**: A new workspace package, `packages/changelog-widget` (`@plane/changelog-widget`, private):
  - **Build**: framework-free TypeScript built by tsdown (already used for packages) to a single IIFE bundle, `dist/widget.js`. The Space build copies it to `apps/space/public/changelog-widget/v1.js`, served at `{SPACE_BASE_URL}/changelog-widget/v1.js`.
  - **Rendering**: inside a Shadow DOM root (style isolation), with `prefers-color-scheme` light/dark (open question 4).
  - **Snippet**:
    ```html
    <script async src="…/changelog-widget/v1.js" data-workspace="acme" data-key="pcw_…"></script>
    ```
  - **API**: `window.PlaneChangelog.identify(token)` / `.logout()`.
  - **Anonymous reader id**: a random UUID kept in `localStorage` (`plane_changelog_reader`), sent as `X-Plane-Changelog-Reader` for reaction dedup and unread counts.
  - **Preview**: the widget reads `plane_changelog_preview=<token>` from the host page URL.
  - **Network**: calls go to `{API}/api/public/changelog-widget/{slug}/…` with `credentials: "omit"`. The widget never relies on Plane cookies (FR-034).
  - **CORS**: widget endpoints answer `Access-Control-Allow-Origin: *` without credentials, and handle `OPTIONS` themselves. `django-cors-headers` short-circuits preflights for URLs matching `CORS_URLS_REGEX`, so the setting is narrowed to `^(?!/api/public/changelog-widget/).*$` and the widget views add their own headers.
- **Rationale**: React inside third-party pages is heavy and risks clashing with host React. A vanilla IIFE is small (target < 25 kB gzip) and cacheable. tsdown avoids adding a new bundler.
- **Alternatives considered**: An iframe-only widget (simpler isolation, but awkward badge positioning and unread badge on the host's button). A Vite library build in `apps/space` was rejected because it couples the widget release to the app build config.

## R13. Identify tokens, widget key and preview tokens (FR-035, FR-037, FR-034)

- **Decision**:
  - **Widget key**: `"pcw_" + secrets.token_hex(16)`, stored in plain text (public identifier), unique. It is generated when the changelog is first enabled and is regenerable.
  - **Identify secret**: `secrets.token_urlsafe(48)`, stored encrypted with `plane/license/utils/encryption.py::encrypt_data`. It is returned only by the admin settings endpoint (`reveal` action, Admin only), never in the snippet or any public response, and is regenerable.
  - **Token verification** (`identify.py::verify(token, settings)`):
    - `jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "iat", "sub"]})`. PyJWT 2.15.1 is already pinned.
    - It then rejects `exp - iat > 86400`, a non-string `sub`, more than 50 audiences, or more than 200 characters per claim. Any failure degrades to anonymous.
    - **Algorithm pin**: `algorithms=["HS256"]` blocks `none` and alg-confusion. Signing with the widget key fails because it is a different secret.
  - **Key rotation**: requests are keyed by widget key in the URL. The new key is effective immediately, and old-key requests return 404 at the origin. Shared caches may hold old-key responses at most 60 s, matching FR-031 and US6-6 ("no cached response is served for the old key beyond 1 minute").
  - **Preview token**: `django.core.signing.TimestampSigner(salt="plane.changelog.preview")` over `{release_id, workspace_id, nonce}`, `max_age=3600`. The endpoint also re-checks at request time that the release is not archived and still belongs to the workspace. Responses carrying a preview token are `no-store`.
- **Rationale**: This is the spec's deviation (separate admin-only secret) using libraries already pinned. Signing preview tokens needs no DB table and expires naturally.
- **Alternatives considered**: RS256 public keys (harder setup for customers; the spec asks for a single copy of one value). DB-stored preview tokens were rejected because they need cleanup.

## R14. Image copying and SSRF (FR-043 – FR-048, SC-007)

- **Decision**: `bgtasks/release_image_task.py::copy_release_images(release_id)` runs at schedule time (prepare) and again at publish for anything missing.
  - **Collecting sources**: it collects `<img src>` from note and intro HTML.
    - **Plane-stored sources** (`/api/assets/v2/...` or `FileAsset` ids): copied with `S3Storage.copy_object` into the changelog prefix.
    - **External URLs**: fetched with `plane.utils.url_security.pinned_fetch_following_redirects(..., max_redirects=5, timeout=30, stream=True)` and `read_capped_body(max_bytes=CHANGELOG_IMAGE_MAX_BYTES (default 10 MB, instance-configurable), max_seconds=30)`.
  - **Type detection**: by magic bytes (`\x89PNG\r\n\x1a\n`, `\xff\xd8\xff`, `GIF87a`/`GIF89a`, `RIFF....WEBP`) in `images.py::sniff_image_type`. The declared `Content-Type` is ignored and anything else is rejected.
  - **Storing**: the object is stored with the detected `ContentType` and `ContentDisposition: inline`. The redirect presigned URL sets `ResponseContentType` to the detected type. The asset endpoint adds `X-Content-Type-Options: nosniff` and `Content-Security-Policy: default-src 'none'; sandbox`, so the copy can never render as a document.
  - **Internal hosts — new SSRF mode**: the existing `allowed_hosts` path skips all IP checks, so loopback and metadata would be reachable. That violates FR-045, so a new parameter is added: `resolve_and_validate(..., allowed_ips, always_blocked=...)` in `plane/utils/ip_address.py`.
    - `is_always_blocked_ip()` blocks loopback, link-local (incl. `169.254.169.254` and `fd00:ec2::254`), unspecified, multicast and `0.0.0.0/8`.
    - It also blocks the IPs of Plane's own service hostnames (resolved from `DATABASE_URL`, `REDIS_URL`, `AMQP_URL`, `AWS_S3_ENDPOINT_URL` and the API/Space/Web/Live base URLs at worker start).
    - These checks run **before** the allowlist.
    - Configured internal hosts are matched as host names (exact or `*.suffix`), mapped to the `allowed_ips` networks that the instance admin permits, or as CIDRs that must be inside the instance-permitted ranges.
    - The connection is still pinned to the validated IP on every hop.
  - **Instance flags**:
    - `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` (default `"0"`).
    - `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` (CIDR list, default empty).
    - Plane Cloud keeps the flag at 0.
  - **Publish log**: `ReleaseImage` rows hold `source_url`, `status ∈ {pending, copied, failed, blocked}`, `http_status`, `failure_reason` (an enum-like short code plus at most 120 characters of fixed text, never response content), `content_type` and `size`.
  - **Failures**: failed images are dropped from the snapshot render (the `<img>` is removed).
  - **Tests**: the existing `test_url_security.py` and `test_ssrf_advisories.py` patterns are extended.
- **Rationale**: Reuses the hardened, DNS-rebinding-safe fetcher. The single new rule is "hard-blocked before allowlist", which is required by the spec and isn't expressible with today's `allowed_hosts` bypass.
- **Alternatives considered**: Using `WEBHOOK_ALLOWED_HOSTS`-style trust (it bypasses loopback/metadata blocks). Pillow-based validation was rejected: it would be a new dependency, and magic bytes plus a forced content type plus a sandbox CSP are sufficient for serving.

## R15. Subscribers and email (FR-030, US4-4/5)

- **Decision**: `ChangelogSubscriber(workspace, email (lowercased), status ∈ {pending, confirmed, unsubscribed, bounced}, confirm_token_hash, confirm_sent_at, confirmed_at, unsubscribed_at, unsubscribe_token_hash)`, unique `(workspace, email)` among non-deleted rows.
  - **Subscribe**:
    - **Endpoint**: `POST /api/public/changelog/{slug}/subscribe/`. It always returns `202 {"status":"check_email"}`.
    - **New or unsubscribed/bounced address**: it (re)issues a confirmation token (`secrets.token_urlsafe(32)`, SHA-256 hashed in the DB) and sends a confirmation email.
    - **Pending address**: it re-sends at most once per 10 minutes.
    - **Confirmed address**: it does nothing.
  - **Confirm**: `POST /api/public/changelog/{slug}/subscribe/confirm/` with the token. It is valid for 48 hours from `confirm_sent_at`.
  - **Unsubscribe**:
    - The email includes `List-Unsubscribe: <https://…/api/public/changelog/{slug}/unsubscribe/?t=…>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
    - The body link goes to the Space page `/{slug}/changelog/unsubscribe?t=…`, which POSTs automatically on load.
    - No sign-in is needed. The token is per subscriber, random and hashed.
  - **Templates and sending**: `apps/api/templates/emails/changelog/{confirm_subscription,release_published}.html`, sent with the existing `get_email_configuration()` and `EmailMultiAlternatives` pattern. Email content comes from the snapshot with targeted nodes removed.
  - **Bounces**: there is no bounce webhook ingestion today. `bounced` is set when SMTP returns a permanent 5xx for the recipient at send time. Inbound bounce processing is out of scope.
- **Rationale**: Matches existing email tasks, enumeration-safe responses and RFC 8058 one-click.
- **Alternatives considered**: Signed (stateless) unsubscribe links (they can't be revoked or rotated per subscriber).

## R16. Reactions, feedback and rate limits (FR-038 – FR-040)

- **Decision**:
  - **Reactions**: `ChangelogReaction(workspace, release, entry_key, reader_kind ∈ {identified, anonymous}, reader_id, emoji)`, unique `(release, entry_key, reader_kind, reader_id)`.
    - `entry_key` is `"release"` or `"item:{release_item_id}"`.
    - The emoji must be in a fixed allowlist of 8.
    - A new reaction updates the existing row (one per reader per entry).
    - Public counts are aggregated per entry in the snapshot response, using the generation-cached count query, with a 60 s staleness tolerance.
  - **Feedback**: `POST /api/public/changelog-widget/{slug}/feedback/` requires a valid identify token. It:
    1. Validates plain text of at most 5,000 characters.
    2. Creates an `Issue` in the feedback project in its Triage state, like `space/views/intake.py`, with the HTML-escaped feedback as description and the name `Feedback on {release} — {entry}`.
    3. Creates an `IntakeIssue` with the new `SourceType.CHANGELOG_WIDGET`, `source_email = token.email` and `extra = {"requester_name", "requester_sub", "release_id", "entry_key"}`.
    4. Creates an `IssueLink` to the public release URL.
    5. Records activity with a null actor (system).
    
    When `feedback_project` is unset, deleted or archived, or intake is disabled on it, the widget config returns `feedback_enabled: false` and the endpoint returns 404.
  - **Rate limits**: in `plane/throttles/changelog.py`, using `SimpleRateThrottle` subclasses (an existing pattern: `AssetRateThrottle`) keyed by client IP (`get_client_ip`) and by reader id/email.
    - Subscribe: 5/min per IP and 3/hour per email.
    - React: 30/min per IP and 10/min per reader.
    - Feedback: 5/min per IP and 10/hour per reader.
    
    The rates live in `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`.
- **Alternatives considered**: Storing feedback as `IssueComment`s (it would not land in Intake, contrary to the spec).

## R17. Feature gating, instance config and permissions

- **Decision**:
  - **Instance gate**: a new key `IS_RELEASES_ENABLED` (default `"1"`) in `plane/utils/instance_config_variables/core.py`, exposed as `is_releases_enabled` in the instance config payload (`plane/license/api/views/instance.py`) and toggled in the admin app on a new page `apps/admin/app/(all)/(dashboard)/releases/`, which also holds the two internal-image-host settings.
  - **Workspace gate**: when releases are enabled for the instance, they are available to every workspace (there is no per-workspace flag model). The public surfaces additionally require `ChangelogSettings.is_enabled`.
  - **Enforcement**: a `ReleasesFeatureEnabledMixin` (and a permission class) returns 404 on all release, changelog and widget endpoints when the instance flag is off (FR-050).
  - **Role checks**:
    - Releases endpoints use `allow_permission([ROLE.ADMIN, ROLE.MEMBER], level="WORKSPACE")`, so Guests get 403 (FR-010).
    - Settings endpoints use `[ROLE.ADMIN]`.
    - Release-scoped roles (owner, editor, approver) are checked in `access.py`.
  - **Owner reassignment**: `WorkspaceMemberViewSet.partial_update` (role change to Guest), `destroy` and the leave/deactivate paths call `access.handle_member_downgrade(workspace, user, acting_user)`. It transfers ownership to the acting admin, or to the earliest-joined active admin, removes editor rows and logs the activity.
- **Rationale**: Mirrors `DISABLE_WORKSPACE_CREATION` handling end to end. The spec doesn't require per-workspace opt-in beyond the changelog toggle.
- **Alternatives considered**: A generic workspace feature-flag model (scope creep).

## R18. Webhook event `release.published`

- **Decision**: Add `release = BooleanField(default=False)` to `Webhook`, with a checkbox in the web webhook form, a `"release"` branch in `webhook_activity`, and a serializer entry.
  - **Firing**: the fan-out calls `webhook_activity.delay(event="release", verb="published", ...)` once (claimed per R8).
  - **Payload**: `{"event":"release","action":"published","data":{release header + snapshot}}`, with header `X-Plane-Event: release`.
  - **Audience tags**: the payload includes audience tags, because receivers are workspace-configured and the content is already published.
- **Rationale**: Existing webhook plumbing, signing and SSRF-safe delivery are reused. "release.published" maps to event `release` + action `published`, matching existing `issue`/`created`-style payloads.
- **Alternatives considered**: A new event bus (unnecessary).

## R19. Frontend structure

- **Decision**:
  - **apps/web**:
    - Workspace route `:workspaceSlug/releases` (list) and `:workspaceSlug/releases/:releaseId` (editor), registered in `apps/web/app/routes/extended.ts` under `(projects)/releases/`.
    - A sidebar item `releases` in `WORKSPACE_SIDEBAR_DYNAMIC_NAVIGATION_ITEMS` (access: Admin, Member).
    - Settings pages `settings/(workspace)/changelog/{page,widget,audiences}` and a `changelog` entry in `WORKSPACE_SETTINGS` under the FEATURES category.
    - MobX stores `apps/web/store/release/{release.store.ts, release-detail.store.ts, changelog-settings.store.ts}`, registered in `root.store.ts` (constructor and `resetOnSignOut`).
    - Services in `packages/services/src/release/` (`ReleaseService`, `ChangelogSettingsService`, `SitesChangelogService`).
    - Types in `packages/types/src/releases.ts`.
    - Constants in `packages/constants/src/releases.ts`.
    - The release-note editor block is added under the description in `components/issues/issue-detail/main-content.tsx` and `peek-overview/issue-detail.tsx`, using the existing `RichTextEditor` wrapper with a new `EFileAssetType.ISSUE_RELEASE_NOTE` (backend `FileAsset.EntityTypeContext.ISSUE_RELEASE_NOTE`).
  - **apps/space**: routes `:workspaceSlug/changelog`, `:workspaceSlug/changelog/:versionSlug`, `:workspaceSlug/changelog/subscribe/confirm` and `:workspaceSlug/changelog/unsubscribe`. Each has a server `loader` (anonymous fetch), `meta` (overriding `noindex` for public changelog pages), `headers` (public Cache-Control), and a client preview effect.
  - **apps/admin**: a `releases` page.
  - **i18n**: a new namespace `releases` in `packages/i18n/src/locales/<lang>/releases.json` for all 22 locales, added to `NAMESPACES`, following the `translate` skill, and checked with `pnpm --filter=@plane/i18n sync:check`.
- **Tests**: apps/web, space and admin have no test harness. Frontend logic that needs tests (version badge parsing, slug display helpers, snippet generation, widget token/cache logic) goes in packages with Vitest: `packages/utils` (`src/releases/*.test.ts`), `packages/services`, and `packages/changelog-widget` (Vitest + happy-dom, mirroring `packages/blocks`).
- **Alternatives considered**: Adding a Vitest setup to apps/web (a larger change than the feature needs). It is noted as optional.

## R20. CI public API (FR-051)

- **Decision**: `api/v1/workspaces/{slug}/releases/` supports list and create, and `/{release_id}/` supports retrieve and partial update of name, version and target date. `/{release_id}/items/` supports POST with `{"work_items": ["WEB-1", "<uuid>"]}`, which uses the same paste resolver and returns the same report shape, and GET.
  - All of these use `APIKeyAuthentication` and `ApiKeyRateThrottle`, acting as the token's user through the same `access.py` checks.
  - Status transitions, settings and publishing are not exposed in v1 of the API (out of FR-051's scope).
- **Rationale**: Minimal scope that FR-051 asks for, reusing domain functions.
