# Phase 0 Research: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every open point below was decided here, based on the code already in the repository. Each entry gives the decision, why it was chosen, and the alternatives considered.

---

## R-01 Where the backend code lives

- **Decision**: All models go in the existing `db` Django app (`apps/api/plane/db/models/release.py`, `changelog.py`) with one migration `db/0126_releases_changelog`. App endpoints go under `apps/api/plane/app/views/release/` + `app/urls/release.py`. Public/Space endpoints go under `apps/api/plane/space/views/changelog.py` + `space/urls/changelog.py` (mounted at `/api/public/`). CI endpoints go under `apps/api/plane/api/views/release.py` + `api/urls/release.py` (mounted at `/api/v1/`). Domain logic goes in a new service package `apps/api/plane/utils/releases/` (state machine, permissions, version parsing, snapshot builder, sanitizer, image import, identify-token verification, cache), so the app, the public API and Space call the same functions (FR-057 parity).
- **Rationale**: This follows the existing layout: every model is in `plane.db`, and the three URL trees already map to app, Space and the external API. One domain layer stops the permission and state-machine rules from drifting between the three surfaces.
- **Alternatives**: A new Django app `plane.releases`. Rejected because every existing model lives in `plane.db`, and `migrations_lockfile.txt` tracks apps. A second app would split the migration chain without any benefit.

## R-02 The name "Changelog" is already taken

- **Decision**: Name the workspace-level settings model `ChangelogSetting` (table `changelog_settings`). Don't use the bare name `ChangeLog`.
- **Rationale**: `plane.license.models.ChangeLog` already exists (it holds instance release notes). A different class name avoids import confusion and a clash in admin registration.

## R-03 Feature toggles (FR-011, FR-059)

- **Decision**: Two layers, both checked by one helper `is_releases_enabled(workspace)`:
  1. Instance: a new `InstanceConfiguration` key `IS_RELEASES_ENABLED` (env default `"1"`). It is set from the admin app (god-mode) on the *General → Features* screen and exposed in `/api/instances/` so web and Space can hide the UI.
  2. Workspace: `ChangelogSetting.is_releases_enabled`. Its default comes from the env `RELEASES_WORKSPACE_DEFAULT_ENABLED` (default `"1"`; Cloud sets `"0"` during the beta). It can be changed only through an instance-admin endpoint (`/api/instances/workspaces/<slug>/features/releases/`).
- When either layer is off, every release, changelog, widget and public endpoint returns 404. Endpoints that need a workspace member return 404, never 403, so they don't show that the feature exists.
- **Rationale**: The repo has no per-workspace feature-flag service. Instance config is the established pattern (`ENABLE_SIGNUP`, `IS_*_ENABLED`). A column on the per-workspace settings row is the smallest change that still lets Cloud control the rollout per workspace.
- **Alternatives**: Adding a third-party feature-flag service (rejected: no such dependency exists, and self-managed instances can't use it). Putting the flag on `Workspace` (rejected: it would add a column to a hot table for a beta-only switch).

## R-04 Version parsing, patch detection, sorting

- **Decision**: Regex `^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$`, applied after trimming. The parsed parts are stored in `version_major/minor/patch` (nullable ints). `is_patch = parsed and patch > 0`. The list is sorted with `ORDER BY version_major DESC NULLS LAST, version_minor DESC NULLS LAST, version_patch DESC NULLS LAST, target_date DESC NULLS LAST, created_at DESC`. The parser is written once in Python (`utils/releases/version.py`) and mirrored in TS (`packages/utils/src/release/version.ts`) for the version badge. Both are tested against the same fixture table (see quickstart).
- **Rationale**: The spec says `3.8`, `2027.04` and `3.8.0-beta.1` must not parse. Storing the parsed integers allows indexed DB sorting without parsing in Python.

## R-05 Slugs and slug redirects

- **Decision**: `slug = slugify(f"{name}-{version}")` with dots turned into hyphens (`web-3-8-0`), at most 100 characters. It is unique per workspace through a partial unique constraint on `(workspace, slug)` where `deleted_at IS NULL`. On a collision, append `-2`, `-3`, … When the slug of a published release changes, the old slug is written to `ReleaseSlugAlias` (unique per workspace). Public lookups resolve an alias with a 301 to the current slug, but only when the target release is currently public. Otherwise they return the generic 404.
- **Rationale**: Covers the `Web 3.8.0` / `Mobile 3.8.0` collision and the "old slug redirects" edge case. Aliases never point to non-public releases, so they can't be used to probe for embargoed releases.

## R-06 Status machine and approval paths

- **Decision**: `Release.status` ∈ `draft | in_review | approved | scheduled | published | archived`. All changes go through `utils/releases/state.py::transition(release, action, actor, **kw)`. It runs inside `transaction.atomic()` with `select_for_update()` on the release row, checks the transition table and permissions, and writes `ReleaseActivity`.

  | Action | From | To | Who / guard |
  |---|---|---|---|
  | submit | draft | in_review | owner, editor. Records `submitted_by` |
  | send_back | in_review | draft | approver; comment required |
  | approve | in_review | approved | approver ∉ {owner, editors, submitted_by} (FR-027) |
  | publish | approved, or draft when `approval_path ∈ {not_required, patch_exempt}` | published | owner, editor |
  | schedule | same as publish | scheduled | owner, editor; `publish_at` must be in the future; IANA tz validated with `zoneinfo` |
  | unschedule | scheduled | approved or draft (per `approval_path`) | owner, editor |
  | archive | any except archived | archived | owner, workspace admin |
  | withdraw_approval (system) | approved, scheduled | in_review | triggered by FR-031 changes |

  `approval_path` is computed when the release is published or scheduled: `approved` when approval is required and was given, `patch_exempt` when the patch exemption was used, `not_required` when the workspace turned approval off. It is stored on the release.
- **Published releases with approval-affecting edits (FR-031)**: The release stays `published` and the live snapshot doesn't change. A separate `revision_status` field (`null | in_review | approved`) tracks re-approval of the working copy. "Update published release" makes a new snapshot only when `revision_status` is `null` (the change doesn't need approval) or `approved`. Approving a revision follows the same FR-027 rules. A version edit from patch to non-patch on a release whose `approval_path = patch_exempt` is refused with `409 approval_required` while approval is required.
- **What counts as approval-affecting** (in `utils/releases/approval.py`): item add/remove, any change to `audience` M2M rows (release, section or item), and a version edit that changes `is_patch` from true to false. Wording, section name, intro and order edits only write activity rows. The activity rows written since `approved_at` are the "what changed since approval" view (FR-030).
- **Rationale**: The live snapshot stays visible while a change is reviewed ("MUST NOT unpublish it"), and the rules live in one place for all three API surfaces.

## R-07 Scheduled publishing (FR-032, embargo)

- **Decision**: Two layers that each publish safely, so running both can't publish twice:
  1. When the release is scheduled, the system queues `publish_scheduled_release.apply_async(args=[id, schedule_token], eta=publish_at_utc)`. `schedule_token` is a UUID stored on the release and regenerated on every schedule/unschedule, so a queued task left from an older schedule does nothing.
  2. Celery beat runs `plane.bgtasks.release_publish_task.publish_due_releases` every minute (`crontab(minute="*")`). It selects `status='scheduled' AND publish_at <= now()` with `select_for_update(skip_locked=True)` and publishes each release.
  - Publishing does a conditional update `UPDATE … SET status='published' WHERE id=? AND status='scheduled'` inside the transaction that builds the snapshot. Only the run whose update changes a row (rowcount 1) continues. Side effects (email, webhook, cache refresh) run in `transaction.on_commit`.
  - Public reads always filter on `status='published' AND published_at <= now()`. So a release can't be shown early even through some unexpected path.
- **Rationale**: The ETA task gives seconds-level timing. The every-minute beat sweep covers a worker restart or a lost ETA message (the "late beat" edge case), so the 60-second limit is met. Row locking plus the conditional update keeps publishing to exactly once when runs overlap.
- **Alternatives**: Beat only (rejected: crontab minute granularity plus queue delay can go over 60 s), django-celery-beat `ClockedSchedule` per release (rejected: it adds a DB row per release and still needs the idempotency guard).

## R-08 Published snapshot

- **Decision**: `ReleaseSnapshot` rows can't be changed once written (no update endpoints; `save()` refuses updates). Each holds `version` (1, 2, …), `content` JSON (sections → entries, each with sanitized HTML and an `audiences` key list, effective and merged across levels), `release_audiences`, and `image_map`. `Release.current_snapshot` points to the live one. Name, version and slug are read from the `Release` row at request time, so FR-009 edits show up in place without a new snapshot. Only snapshot version 1 triggers the `release.published` webhook and subscriber emails.
- **Rationale**: FR-034 requires public surfaces to read only the snapshot. Storing the effective audiences per entry makes visibility filtering a simple subset check at read time.

## R-09 Audience visibility rule (FR-021/022/023)

- **Decision**: Each entry gets an effective requirement made of up to three sets (release, section, item); an unset level puts no limit. A reader holding audience set `A` sees the entry only if `A ∩ S ≠ ∅` for **every** non-empty level set `S`. Public readers have `A = ∅`, so they only see entries where every level is empty. When an audience is deleted, its key stays in snapshots and in a `ReleaseAudienceTarget.audience_key` text column (FK set null). No token can hold a deleted key, because unknown keys are dropped when the token is checked against the workspace's current audiences. So content targeted at a deleted audience stays hidden and never becomes public.
- **Rationale**: This matches "visible only to readers who match at every level", and it fails closed on deletion.

## R-10 HTML sanitization for public surfaces (FR-019)

- **Decision**: A new `utils/releases/sanitize.py::sanitize_public_html(html)` uses `nh3` (already a dependency at 0.2.18). It is separate from the in-app `validate_html_content` allowlist, which allows Plane's editor custom tags. Allowed tags: `p, br, strong, em, u, s, code, pre, blockquote, ul, ol, li, h2, h3, h4, a, img, hr`. Attributes: `a[href,title]`, `img[src,alt,width,height]`. URL schemes: `http, https, mailto`, plus `img src` limited to the instance's own changelog-asset path after image rewriting. Links get `rel="noopener noreferrer nofollow"`. `style`, `class`, `on*` and `id` are dropped. Plane editor nodes (mentions, issue embeds) are changed to plain text before sanitizing. Branding fields (title, accent color `^#[0-9a-fA-F]{6}$`, back link `http/https`) are validated at the serializer.
- **Rationale**: Public pages, the feed, the widget and email need a stricter allowlist than the authenticated app. Using the existing dependency means no new package.

## R-11 Image import at publish (FR-036–FR-040)

- **Decision**: `utils/releases/image_import.py` runs inside the publish task (before the status update is committed, so a release never goes live with dangling image references):
  - It parses `<img src>` from each entry's HTML. **Plane assets** (`/api/assets/v2/...` URLs or asset UUIDs in the workspace) are copied in storage with `S3Storage.copy_object`, after checking that the asset belongs to this workspace. **External URLs** are fetched with the existing `plane.utils.url_security.pinned_fetch_following_redirects(max_redirects=5, timeout=…, stream=True)`, which re-resolves, re-validates and pins every hop (FR-038), then read with `read_capped_body(max_bytes=CHANGELOG_IMAGE_MAX_BYTES (10 MB), max_seconds=30)`. The task has a Celery soft time limit for a hard overall cap.
  - The content type comes from the bytes: magic numbers for PNG (`89 50 4E 47 0D 0A 1A 0A`), JPEG (`FF D8 FF`), GIF (`GIF87a/GIF89a`) and WebP (`RIFF....WEBP`). The declared `Content-Type` is ignored. Anything else, including SVG and HTML, gets category `not_an_image`.
  - Allowed internal hosts (FR-039): `allowed_ips` is built from the intersection of the workspace's `internal_image_hosts` and the instance-wide `CHANGELOG_INTERNAL_IMAGE_CIDRS`. It is used only when the instance config `CHANGELOG_ALLOW_INTERNAL_IMAGE_HOSTS == "1"` and `IS_MULTI_TENANT` is false. Hostname entries are resolved, and every resolved address must fall inside the instance CIDRs. Loopback, link-local/metadata (`169.254.0.0/16`, `fe80::/10`) and the instance's own service hosts (API, web, space, admin, live, Redis, Postgres, MinIO hosts from settings) are removed from the allowed list before each fetch, so they stay blocked.
  - Results go to `ReleasePublishLogEntry` with `failure_category ∈ {timeout, too_large, not_an_image, blocked_address, too_many_redirects, http_error, invalid_url, storage_error}`, the HTTP status, size, and the source URL (truncated to 2,048 characters). The response body is never stored.
  - A failed image is removed from the snapshot HTML. Successful images are stored as `FileAsset(entity_type="CHANGELOG_IMAGE", workspace=…, is_uploaded=True, attributes={"type": verified})` and the `src` is rewritten to `/api/public/changelog-assets/<asset_id>/`.
- **Serving**: `GET /api/public/changelog-assets/<uuid>/` streams the object from storage (no redirect to a presigned URL, because S3 can't add `X-Content-Type-Options`). Headers: `Content-Type: <verified type>`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: public, max-age=31536000, immutable`. The asset is served only while its release has a `current_snapshot` that references it and the release is published, and otherwise returns the generic 404. Responses are long-cached and the ID is a random UUID. When a release is archived, the CDN key is evicted through the cache-refresh hook (R-13).
- **Rationale**: This reuses the SSRF-hardened, DNS-rebinding-safe fetch helpers that already protect webhooks and link unfurling. A proxy-served asset is the only way to guarantee `nosniff`.
- **Alternatives**: Re-encoding images with Pillow (rejected: it adds a dependency, and byte checking plus nosniff plus CSP sandbox is enough), presigned redirects (rejected: no `nosniff`).

## R-12 Draft-image privacy before publish (FR-018)

- **Decision**: Images uploaded in the release editor (section intros, release intro) use the new `FileAsset.EntityTypeContext.RELEASE_DESCRIPTION`, with `workspace` set and `entity_identifier=release_id`. They are served only through the authenticated workspace asset endpoint, gated on `can_view_release`. Images inside a work item's Release note use the existing `ISSUE_DESCRIPTION` flow (project-scoped). Images pasted by URL are stored as the external URL in the draft and imported only at publish. None of these is reachable without authentication. Only the publish-time copies (R-11) are public.

## R-13 Caching (FR-045, SC-006) and the preview split (FR-046)

- **Decision**: Reader-independent responses and reader-dependent responses use **different endpoints**, so a shared-cache key never needs to vary by reader:
  - Anonymous public endpoints (`/api/public/workspaces/<slug>/changelog/…`, `…/feed.xml`, `…/widget/entries/` with the widget key in the query) **never read cookies or auth headers**. They use `authentication_classes = []` and `permission_classes = [AllowAny]`. Responses carry `Cache-Control: public, max-age=0, s-maxage=50, stale-while-revalidate=10` and an `ETag`. They are cached server-side in Redis under `changelog:{workspace_id}:{cache_gen}:{route}:{params}`.
  - Reader-dependent endpoints are separate paths: `…/changelog/preview/` (session), `…/widget/identified/entries/` (`Authorization: Bearer <identify token>`), `…/widget/identified/state/`, and reaction/feedback POSTs. They send `Cache-Control: private, no-store`, plus `Vary: Cookie, Authorization` as a second safeguard.
  - Invalidation: `ChangelogSetting.cache_generation` is incremented (`F()+1`) in `on_commit` after publish, unpublish, archive, published edits, setting changes and audience deletion. The Redis keys move to the new generation immediately. The CDN/browser copy expires within 50 s, which meets "appears within 60 seconds" without needing a CDN purge API. An optional hook `CHANGELOG_CDN_PURGE_URL` (instance config, unset by default) is called with the affected paths for deployments whose CDN supports purging.
- **Space SSR**: The Space loaders for the changelog page and release page call only the anonymous endpoints, server-side, **without forwarding cookies**. Preview content is fetched in the browser after hydration from the session-only preview endpoint and rendered with a "Preview" ribbon. The HTML of the Space page is therefore the same for every reader and can be cached.
- **Rationale**: Separate endpoints remove the PRD's cache-poisoning risk (spec Assumptions) by construction. A 50 s shared TTL is inside the "at most 5 minutes" limit and meets the 60-second invalidation limit without any CDN integration. The p95 targets (200 ms TTFB, 150 ms widget) are met by edge/Redis hits for anonymous traffic.
- **Alternatives**: `s-maxage=300` plus mandatory CDN purge (rejected: OSS deployments have no CDN API), `Vary: Cookie` on shared URLs (rejected: most CDNs ignore or fragment on `Vary: Cookie`, and the spec forbids relying on the URL alone).

## R-14 Preview visibility (FR-046)

- **Decision**: The preview endpoint uses the Plane session (`BaseSessionAuthentication`, the same cookie Space already uses). It returns 404 unless the user is an active workspace Member or Admin (role ≥ 15). It then returns the releases with status in `draft | in_review | approved | scheduled` that the user can view in Plane. "Can open in Plane" means `can_view_release(user, release)`, which in v1 is any workspace Member or Admin (FR-057 "View releases: workspace Members/Admins"). Unpublished entries are rendered from a live, non-persisted snapshot build using the same builder and sanitizer, without image import. Images keep their authenticated URLs, which load for the signed-in user.
- **Rationale**: FR-057 sets visibility at workspace-member level. Acceptance scenario 6.3 is still met because guests and non-members get nothing.

## R-15 Widget embedding

- **Decision**: An **iframe widget plus a small loader script**:
  - Loader `apps/space/widget/loader.ts`, built with a separate Vite library config (`apps/space/vite.widget.config.ts`) to `apps/space/public/widget/changelog.js` (less than 5 KB gzipped). Snippet:
    `<script src="https://<space-host>/widget/changelog.js" data-workspace="<slug>" data-key="pcw_…" async></script>`.
    It renders a "What's new" badge with the unread count into a Shadow-DOM host and opens a Space iframe at `/<slug>/changelog/widget?key=…&theme=light|dark`.
  - Theme (FR-056): the loader reads `window.matchMedia('(prefers-color-scheme: dark)')` and the host's `color-scheme` meta. It passes the result as a query param and later through `postMessage` when it changes.
  - Identify: the host page calls `window.PlaneChangelog.identify(token)`. The loader sends the token to the iframe with `postMessage`, using an exact target origin. The iframe calls the identified endpoints with `Authorization: Bearer`. The token is never put in a URL.
  - Anonymous unread count: `localStorage` last-seen timestamp in the iframe origin. Identified: server-side `ChangelogReaderState`.
- **Rationale**: The iframe isolates the host page from changelog HTML (no XSS reaches the customer's page) and reuses the Space React stack and design system. The loader stays tiny.
- **Alternatives**: Shadow-DOM-only widget that renders HTML in the host page (rejected: it runs note HTML in the customer's origin), a new npm package (rejected: the loader is small enough to live in Space).

## R-16 Identify tokens (FR-051, FR-053)

- **Decision**: PyJWT (already pinned at 2.15.1): `jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]}, leeway=30)`. The header `alg` is checked before decoding, and anything other than `HS256`, including `none`, is rejected. Lifetime check: if `iat` is present, `exp - iat ≤ 86400`. In all cases `exp - now ≤ 86400 + 30`. `audiences` must be a list of strings (at most 50). They are intersected with the workspace's current audience keys, and unknown keys are ignored. `email` and `name` are optional strings (max 255). Any failure means the request is anonymous: the identified endpoint answers `401 {"identified": false}` and the iframe falls back to the anonymous endpoint.
- **Secrets**: `identify_secret` is generated with `secrets.token_urlsafe(48)` and stored encrypted with the existing `plane.license.utils.encryption.encrypt_data` / `decrypt_data`. It is shown only to admins, through a separate `GET …/changelog/settings/identify-secret/` that is audited. The widget key is `"pcw_" + secrets.token_hex(16)`, kept as plaintext with a unique index. Regenerating either one replaces the value at once. Every request validates against the current value, and validation results are not cached (FR-051 "immediately").

## R-17 Paste resolution (FR-006)

- **Decision**: The parser (`utils/releases/paste.py`) splits on newlines, commas, tabs and whitespace, trims, and drops blanks. It accepts `PREFIX-123` (case-insensitive) and Plane work-item URLs: `/<ws>/browse/<PREFIX-123>/` and `/<ws>/projects/<project_id>/issues/<issue_id>`. It rejects (as a 400, with nothing added) more than 500 raw non-blank entries. Duplicates are collapsed after normalising. Resolution runs one query: `Issue.issue_objects.filter(workspace=release.workspace, project__identifier__in=…, sequence_id__in=…)` limited to projects where the user is an active `ProjectMember`, **or** projects with `network = 2` (public to the workspace) when the user is a workspace Member or Admin. Guest-limited visibility rules (`guest_view_all_features`) apply as in existing issue lists. Every unresolved entry is returned in the original input text under `not_found`, with no reason given.

## R-18 Release note field on work items (FR-012)

- **Decision**: Add `Issue.release_note_html` (TextField, default `""`) and `release_note_stripped` (TextField, null) to `issues`. They are nullable or defaulted, so no backfill is needed. The 2,000-character limit is checked on the stripped text with `strip_tags` (existing `plane.utils.html_processor`). It is saved through the existing issue PATCH (app + `/api/v1`), with HTML validated by `validate_html_content`. Activity goes through a new `track_release_note` in `issue_activities_task.py`, mapped in the field tracker. The release editor writes through `utils/releases/notes.py::update_release_note(issue, html, actor)`, which uses the same validation and activity (the actor is the editor) and also writes `ReleaseActivity(note_edited)`.
- **UI**: The web work-item detail and peek views render a `RichTextEditor` from `@plane/editor` (non-collaborative, the same as comments) below the description, with a live character counter.

## R-19 Draft text from a work item (FR-013)

- **Decision**: This is done deterministically in `utils/releases/draft.py::build_draft(issue)`: `<p><strong>{escape(name)}</strong></p>` plus the first non-empty top-level `<p>` from `description_html` (via BeautifulSoup, already a dependency), then sanitized. It is computed at read time in the editor serializer and at snapshot time for items without a note. It is never stored on the work item.

## R-20 Section map

- **Decision**: `ChangelogSetting.section_map` is an ordered JSON list `[{"label": "feature", "section": "New"}, {"label": "improvement", "section": "Improved"}, {"label": "bug", "section": "Fixed"}]`. Labels are matched case-insensitively by **label name**, because labels are per-project and the map is workspace-wide (Assumption 1). The fallback section is "Other". When an item is added, a `ReleaseSection` with that name is created if missing, and the item is placed in it. Labels are not re-read later, so manual moves stick.

## R-21 Subscribers and email (FR-047–FR-049)

- **Decision**: `ChangelogSubscriber` (unique `(workspace, email_normalised)`). Subscribing always returns `202 {"status": "check_your_inbox"}`. If the address is already confirmed, it does nothing and sends no email. Otherwise it sets `confirm_token_hash = sha256(token)` and `confirm_expires_at = now + 48h`, then emails the link. Confirming checks the hash, the expiry and the single-use rule (the hash is cleared on use). `unsubscribe_token` is a 32-byte random value per subscriber, stored as a hash. The link is `/<slug>/changelog/unsubscribe/<token>`. The page does the unsubscribe with a `POST` and also supports RFC 8058 `List-Unsubscribe-Post` one-click. Rate limits: DRF `SimpleRateThrottle` subclasses in `plane/throttles/changelog.py`, keyed per normalised email (`3/hour`) and per client IP (`20/hour`).
- **Email**: `send_release_published_emails(release_id, snapshot_id)` sends a chunked fan-out of `send_release_email(subscriber_id, release_id)`. Idempotency comes from `ReleaseEmailDelivery` (unique `release, subscriber`), with insert-or-skip before sending. Uses the existing `EmailMultiAlternatives` / `get_email_configuration` path from other bgtasks, and an HTML template in `apps/api/templates/emails/changelog/`. The content is the public filter of snapshot version 1 only. If the whole release is targeted, no emails are sent.

## R-22 Reactions, feedback, reader state

- **Decision**:
  - `ChangelogReaction`: `(release, entry_key, reader_sub nullable, emoji)`. A partial unique constraint on `(release, entry_key, reader_sub)` where `reader_sub IS NOT NULL` gives the identified upsert that replaces the old reaction. Anonymous rows have no reader and are rate-limited per IP (`30/hour/widget key`). The public count is aggregated per release (FR-044) and never shows who reacted.
  - Feedback: `POST …/widget/identified/feedback/` creates an `Issue` plus an `IntakeIssue` in `ChangelogSetting.feedback_project` with `source="CHANGELOG_WIDGET"`, `source_email=email` and `extra={"requester_name", "requester_email", "release_id", "entry_key"}`. A link to the public release URL is added with `IssueLink`. The title is ``f"Feedback on {release.name} {release.version} — {entry_title}"[:255]``. It is refused with `409 feedback_unavailable` if the project is deleted or archived, `intake_view` is false, or there is no `Intake` row. Settings shows a warning computed from the same check. Rate limits: per `(widget_key, sub)` `10/hour` and per widget key `200/hour`.
  - `ChangelogReaderState`: `(workspace, reader_sub)` → `last_seen_at`, used for the identified unread count.

## R-23 Webhooks (FR-035)

- **Decision**: Add a `release` BooleanField to `Webhook` (default False) and a "Releases" checkbox to the existing web webhook form. The new event `release.published` goes through `webhook_activity.delay(event="release", verb="published", …)`. The payload is the public release representation: id, name, version, slug, url, published_at, sections without targeted content. It fires only for snapshot version 1.

## R-24 Ownership transfer and removed approvers (edge cases)

- **Decision**: Add a `utils/releases/membership.py::on_workspace_member_removed(workspace, user, removed_by)` hook, called from the existing workspace member delete/leave/deactivation code paths. It reassigns `Release.owner` to `removed_by` if that user is an Admin, otherwise to the earliest-joined active Admin, and writes `ReleaseActivity(owner_transferred, reason="member_removed")`. It also removes the user from `ReleaseEditor` rows. Approver rights are checked live on every request (`role == Admin` or (`role == Member` and listed in `ChangelogApprover`)), so a demoted or removed approver loses rights immediately and no cleanup is needed.

## R-25 Deleted work items

- **Decision**: `ReleaseItem.issue` has `on_delete=CASCADE`. Soft-deleted issues are excluded with `issue__deleted_at__isnull=True` in every release queryset. A hook in the existing issue delete path (`IssueViewSet.destroy` / `issue_activity` "deleted" branch) removes `ReleaseItem` rows from releases whose status is not `published` or `archived`, and writes `ReleaseActivity(item_removed, reason="work_item_deleted")`. Published snapshots are unaffected. Plane doesn't support moving work items between workspaces, so that case can't happen.

## R-26 Frontend structure

- **Decision**:
  - Types: `packages/types/src/release/` (exported from the index).
  - Constants: `packages/constants/src/release.ts` (statuses, default section map, limits 500/2000/40).
  - Services: `packages/services/src/release/` (`ReleaseService`, `ChangelogSettingsService`, `ChangelogPublicService`), the same pattern as other services in that package.
  - Web: MobX stores in `apps/web/store/release/` (`release.store.ts`, `release-editor.store.ts`, `changelog-settings.store.ts`), wired into `root.store.ts`. Routes: `:workspaceSlug/releases`, `:workspaceSlug/releases/:releaseId` under the `(projects)` layout, and `:workspaceSlug/settings/changelog` under `(settings)/settings/(workspace)`. Components in `apps/web/components/releases/` and `apps/web/components/settings/changelog/`, built from `@makeplane/propel` primitives and `@plane/blocks` composites. Drag-and-drop uses the `@atlaskit/pragmatic-drag-and-drop` the web app already uses.
  - Space: routes `:workspaceSlug/changelog`, `:workspaceSlug/changelog/feed.xml` (resource route that proxies the API XML with its cache headers), `:workspaceSlug/changelog/widget`, `:workspaceSlug/changelog/confirm/:token`, `:workspaceSlug/changelog/unsubscribe/:token`, `:workspaceSlug/changelog/:releaseSlug`. Static segments beat the existing `:workspaceSlug/:projectId` in React Router ranking, and project IDs are UUIDs, so they don't collide. The store goes in `apps/space/store/changelog.store.ts`.
  - i18n: a new namespace `packages/i18n/src/locales/<lang>/release.json` for every locale (en is the source; the others are added through the `translate` skill), plus keys in `workspace-settings.json` for the settings nav.
  - Admin: a "Releases" toggle on the instance features page.
- **Unit tests for frontend logic**: The pure helpers (version parse, paste parse, audience visibility, draft text) go in `packages/utils/src/release/`. `@plane/utils` has no test runner today, so `vitest` (already in the pnpm catalog and used by `@plane/services`, `@plane/editor` and `@plane/blocks`) is added to `@plane/utils` with a `test` script. Service request shaping is tested in `@plane/services` with its existing vitest setup.

## R-27 Public API for CI (FR-057)

- **Decision**: `/api/v1/workspaces/<slug>/releases/` (list/create), `…/<release_id>/` (get/patch), `…/<release_id>/items/` (add by IDs or paste text), `…/<release_id>/submit/`, `…/<release_id>/publish/`, `…/<release_id>/schedule/`. Authentication uses the existing `APIKeyAuthentication` and `ApiKeyRateThrottle`, and the API token's user is the actor. Permissions are the same `utils/releases/permissions.py` functions. A parity contract test (following `test_api_permission_parity.py`) asserts that app and v1 return the same allow/deny for each role × action. OpenAPI annotations use `drf-spectacular`, as the existing v1 views do.

## R-28 Testing strategy

- **Decision**: Backend with pytest under `apps/api/plane/tests/`:
  - `unit/utils/releases/`: version, paste, sanitize, audience visibility, identify token, image type sniffing, SSRF allowlist composition, draft builder, state machine.
  - `unit/bg_tasks/`: publish task idempotency (two concurrent invocations → one snapshot, one email per subscriber), image import with a mocked `pinned_fetch_following_redirects`.
  - `contract/app/`: release CRUD, permissions matrix, approval rules, FR-031 withdrawal, settings admin-only.
  - `contract/space/` (new folder): embargo (freezegun at 08:59/09:01), the identical 404 for unpublished/archived/missing, feed contents, widget key/identify-token rejection, cache headers on anonymous vs reader endpoints, preview isolation.
  - `contract/api/`: v1 parity.
  - Frontend with vitest in `@plane/utils` and `@plane/services`.

## Constitution note

`.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles to check. The plan uses the binding rules in `AGENTS.md` as its gates instead (see plan.md → Constitution Check).
