# Research: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised by the Technical Context in `plan.md`. Nobody was available to answer questions during planning, so each item below is an informed decision based on the existing code in this repository. Every decision says what was chosen, why, and what else was considered.

---

## R1. Where the code lives (module placement)

- **Decision**: Follow the existing Plane layout rather than adding a new Django app.
  - Models: `apps/api/plane/db/models/release.py` (release-side) and `apps/api/plane/db/models/changelog.py` (settings, audiences, subscribers, reactions), exported from `plane/db/models/__init__.py`.
  - In-app API (session auth): `apps/api/plane/app/views/release/` and `apps/api/plane/app/urls/release.py`, mounted under `/api/workspaces/{slug}/…`.
  - Public API (Space, anonymous / widget / preview): `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`, mounted under `/api/public/…`.
  - External API (API keys, FR-046): `apps/api/plane/api/views/release.py` and `apps/api/plane/api/urls/release.py`, under `/api/v1/…`.
  - Domain logic (shared by all three): `apps/api/plane/utils/releases/` (version parsing, state machine, permissions, snapshot rendering, image fetching, identify tokens, visibility filtering).
  - Background work: `apps/api/plane/bgtasks/release_publish_task.py`, `release_image_copy_task.py`, `changelog_email_task.py`.
- **Rationale**: Every other workspace feature (cycles, modules, pages, intake) puts models in `plane.db`, views in `plane.app` / `plane.space` / `plane.api`, and tasks in `plane.bgtasks`. A single migration in the `db` app (spec: "One migration adds the new data") is only possible if the models are in `plane.db`. The lockfile `apps/api/migrations_lockfile.txt` stays a one-line change.
- **Alternatives considered**: A new `plane.release` Django app. It would isolate code, but needs a second migration graph entry in the lockfile, a second `INSTALLED_APPS` entry, and breaks the convention followed by every feature in the repository.

## R2. Version parsing, sorting and version slugs

- **Decision**: One pure module `plane/utils/releases/version.py`:
  - `parse_version(text)` matches `^[vV]?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$` after trimming. It returns `(major, minor, patch)` or `None`. Pre-release suffixes (`3.8.0-rc.1`), calendar versions (`2027.04`) and free text do not parse (spec edge cases).
  - Parsed parts are stored on the release as `version_major`, `version_minor`, `version_patch` (nullable integers), so the list can be sorted in SQL: `ORDER BY (version_major IS NULL), version_major DESC, version_minor DESC, version_patch DESC, target_date DESC NULLS LAST, created_at DESC`.
  - `is_patch(parsed)` is `parsed is not None and parsed.patch != 0`.
  - `version_slug(text)`: for parsed versions it is the canonical `MAJOR.MINOR.PATCH` (so `v3.8.0` and `3.8.0` collide and the second is refused, which keeps URLs unique). For other versions it is the lowercased text with every run of characters outside `[a-z0-9.]` replaced by `-`, trimmed of `-`/`.`. An empty result is refused.
  - Reserved slugs are refused: `feed.xml`, `atom.xml`, `widget`, `subscribe`, `unsubscribe`, `confirm`, `preview`, `assets`, `page`.
  - Maximum version length is 40 characters (validated in the serializer and with `max_length=40`).
- **Rationale**: Deterministic, no new dependency. `packaging.version` accepts many forms (`3.8`, `3.8.0rc1`) that the spec says must *not* parse.
- **Alternatives considered**: `semver` / `packaging` libraries (too permissive, new dependency); sorting in Python (breaks pagination).

## R3. Release state machine and authorization

- **Decision**: A single service `plane/utils/releases/workflow.py` owns every transition. Views never assign `status` directly.

  | Transition | From → To | Allowed actor | Extra rules |
  |---|---|---|---|
  | `submit` | `draft` → `in_review` | owner, editor | — |
  | `approve` | `in_review` → `approved` | approver who is **not** owner and **not** editor of this release | stores `approved_by`, `approved_at`, `approved_content_hash`, `approved_content` |
  | `send_back` | `in_review` → `draft` | same as approve | comment required (1–2,000 chars) |
  | `publish_now` | `approved` → `published`; `draft` → `published` if `may_skip_review` | owner, editor | sets `published_without_approval` when from `draft` and approval is required |
  | `schedule` | `approved`/`draft` (as above) → `scheduled` | owner, editor | `publish_at` > now; stores `schedule_timezone`, `scheduled_from` (`approved` or `draft`) |
  | `unschedule` | `scheduled` → `scheduled_from` | owner, editor | — |
  | auto-unschedule | `scheduled` → `draft` | system | version edit removes patch exemption |
  | `publish_due` | `scheduled` → `published` | system (Celery) | `publish_at <= now()` in DB time |
  | `archive` | any non-archived → `archived` | owner, workspace admin | — |

  `may_skip_review(release, settings) = not settings.approval_required or (settings.allow_patch_without_approval and is_patch(parsed_version))`.

  Every transition runs inside `transaction.atomic()` with `Release.objects.select_for_update().get(pk=…)`, re-checks the current status, and writes a `ReleaseActivity` row in the same transaction.
- **Role checks** live in `plane/utils/releases/permissions.py` (`can_view_releases`, `can_edit_release`, `can_review`, `can_archive`, `is_approver`). Workspace role comes from `WorkspaceMember` (`ROLE.ADMIN = 20`, `ROLE.MEMBER = 15`, `ROLE.GUEST = 5`, `apps/api/plane/app/permissions/base.py`). Guests (role 5) are refused everywhere (FR-010) and get `404`, not `403`, so the section's existence is not confirmed. Workspace admins may edit and archive any release (FR-045) but are still blocked from approving a release they own or edit.
- **Rationale**: One place for the rules means the in-app API, the external API (FR-046) and the Celery publisher share them. Row locking gives correct behavior under concurrent clicks.
- **Alternatives considered**: `django-fsm` (new dependency, adds little over a dict of transitions); permission logic in DRF permission classes only (cannot express "approver but not editor of *this* release" cleanly and would be duplicated for API keys).

## R4. Exactly-once publishing and the scheduler

- **Decision**:
  1. **Two triggers, one function.** Scheduling enqueues `publish_release.apply_async(args=[release_id, schedule_token], eta=publish_at)`. A Celery beat entry `release-publish-due` runs `publish_due_releases` every minute (`crontab(minute="*")`, added to `app.conf.beat_schedule` in `apps/api/plane/celery.py`) and covers missed ETAs (worker outage, broker restart). Manual "Publish now" calls the same `publish_release` synchronously in the request, via the same code path.
  2. **Atomic claim.** `publish_release` does `UPDATE releases SET status='published', published_at=now(), publish_generation=publish_generation+1 WHERE id=%s AND status IN (…allowed…) AND (status <> 'scheduled' OR publish_at <= now()) RETURNING …` (Django: `filter(...).update(...)` on a locked row). Only the caller that changes the row continues; the other gets 0 rows and stops. `schedule_token` (UUID regenerated on every schedule/unschedule) makes a stale ETA task a no-op.
  3. **Never early.** The comparison uses the database clock (`Now()`), not the worker clock.
  4. **Side effects are idempotent by constraint.** `ReleasePublication(release, kind='initial')` is unique per release; the email fan-out and the webhook are only enqueued by the transaction that inserts that row (`transaction.on_commit`). Each email is a `ChangelogEmailDelivery(release, subscriber)` row with a unique constraint; the sender inserts with `ON CONFLICT DO NOTHING` and sends only if it inserted. Edits after publishing create `ReleasePublication(kind='update')` rows that only re-render the snapshot and bump the cache version (FR-008: no new email/webhook).
- **Latency**: the ETA task fires at the minute; the beat sweep guarantees ≤ 60 s even if the ETA is lost (SC-004). Snapshot preparation (R5) is done **before** `publish_at`, so the claim only flips pointers.
- **Rationale**: Celery + django-celery-beat are already in use (`apps/api/plane/celery.py`, `beat_scheduler = DatabaseScheduler`). Conditional UPDATE + unique rows is the simplest exactly-once pattern that survives retries and races (US3-AS7).
- **Alternatives considered**: Only ETA tasks (lost on broker flush; ETA tasks also sit in worker memory); only a beat sweep (simpler but each minute costs up to 60 s of latency — acceptable alone, but the ETA gives near-instant publishing); Redis locks (expire, not tied to the DB transaction).

## R5. Snapshots, preparation and the embargo

- **Decision**:
  - A `ReleaseSnapshot` holds the fully rendered, sanitized content of a release (JSON: release header, intro, sections, entries; each node with `audience_ids`) plus `content_hash`.
  - Snapshots have a `state`: `prepared` (built ahead of time, not public), `live` (the one public surfaces read), `superseded`.
  - A snapshot is **prepared** when a release is scheduled and again (debounced, 30 s) whenever its content changes while `scheduled`. "Publish now" prepares synchronously and then claims.
  - The publish claim (R4) atomically sets the prepared snapshot to `live`, the previous `live` one to `superseded`, and `Release.live_snapshot_id`. If the prepared snapshot is stale (content hash differs) or missing at claim time, the publisher renders it inline, then claims; publishing is late in that case rather than wrong.
  - **Public surfaces only read `live` snapshots** whose release is `published` and whose workspace changelog is enabled. Every public query starts from `ReleaseSnapshot.objects.filter(state='live', release__status='published', release__workspace__changelog_settings__is_enabled=True)`.
  - **Copied images** are `FileAsset` rows with the new entity type `CHANGELOG_IMAGE`, linked to the snapshot (`entity_identifier = snapshot.id`). The public asset endpoint serves an image only if its snapshot is `live`. Images of a prepared (embargoed) snapshot therefore return `404` until the publish minute (US3-AS4, SC-004).
  - Editing a published release renders a new snapshot and swaps it in (FR-023).
- **Rationale**: Doing the slow work (image copying, rendering) before the minute is the only way to meet "visible within 60 s" without risking early exposure. Gating assets on snapshot state closes the "public asset URL" leak listed in US3-AS4.
- **Alternatives considered**: Render at publish time only (image copies can take 30 s each → misses the minute); serve live work items through a public view (violates FR-023 and the embargo).

## R6. Safe image copying (SSRF)

- **Decision**: Reuse `apps/api/plane/utils/url_security.py` (`pinned_fetch_following_redirects`, `read_capped_body`) and `apps/api/plane/utils/ip_address.py` (`resolve_and_validate`, `is_blocked_ip`), with two small, backward-compatible extensions:
  1. `ip_address.is_always_blocked_ip(ip)`: loopback, link-local (includes `169.254.169.254` and IPv6 `fe80::/10`), multicast, unspecified, `0.0.0.0/8`, broadcast, the cloud metadata addresses `169.254.169.254`, `fd00:ec2::254` and `100.100.100.200`, plus the same checks on embedded IPv4 (`_embedded_ipv4`).
  2. `resolve_and_validate(..., never_allow=None)` / `_fetch_validated_hop(..., never_allow=None)`: an optional predicate applied to **every** resolved IP even when the host or IP is on an allow list. Default `None` keeps current webhook/link-preview behavior unchanged.
  - The changelog fetcher `plane/utils/releases/image_fetch.py` calls `pinned_fetch_following_redirects("GET", url, allowed_ips=<internal CIDRs>, allowed_hosts=<internal hostnames>, never_allow=is_always_blocked_ip, max_redirects=5, timeout=30, stream=True)` and `read_capped_body(resp, max_bytes=CHANGELOG_IMAGE_MAX_BYTES, max_seconds=30)`.
  - Only `http`/`https` (checked by `_split_target`). Internal hosts/CIDRs are only passed when the instance setting allows them (FR-030).
  - **Type detection by magic bytes**, no new dependency: PNG `89 50 4E 47 0D 0A 1A 0A`, JPEG `FF D8 FF`, GIF `GIF87a`/`GIF89a`, WebP `RIFF????WEBP`. The declared `Content-Type` is ignored. Anything else (SVG, HTML, octet-stream that is not one of these) → `not_an_image`.
  - Stored with the detected `Content-Type`; served with `X-Content-Type-Options: nosniff`, `Content-Disposition: inline; filename="image.<ext>"`, `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: public, max-age=31536000, immutable` (only after the snapshot is live).
  - Failure categories (`timeout`, `too_large`, `blocked_address`, `not_an_image`, `http_error` + status code, `invalid_url`, `too_many_redirects`, `connection_error`) go to the publish log; **no response body is ever stored** (FR-029). The image node is replaced by its alt text.
  - Runs in Celery task `copy_release_images` with `soft_time_limit=40` per image; images are copied in parallel (Celery `group`) during preparation.
- **Rationale**: The repository already has a reviewed, DNS-rebinding-safe fetcher with per-hop validation (`apps/api/plane/tests/unit/bg_tasks/test_url_security.py`, `test_ssrf_advisories.py`). The only gap is that today's `allowed_hosts` disables *all* checks; the new `never_allow` predicate closes that for this feature without changing other callers.
- **Alternatives considered**: Pillow decode verification (new heavy dependency; magic bytes + `nosniff` + strict type allowlist is sufficient for display safety); hotlinking with a proxy (violates FR-026).

## R7. Sanitization of release notes and snapshots

- **Decision**:
  - **Authoring**: the work-item Release note and release/section intros are validated with the existing `validate_html_content` (`apps/api/plane/utils/content_validator.py`, nh3-based), the same as work-item descriptions. Length limit 2,000 characters is measured on the stripped plain text (`strip_tags`, `plane/utils/html_processor.py`).
  - **Snapshot**: a stricter nh3 pass in `plane/utils/releases/render.py`: tags `p, br, strong, em, u, s, code, pre, blockquote, ul, ol, li, h2, h3, h4, a, img, hr`; attributes `a[href]`, `img[src|alt|width|height]`; URL schemes `https`, `http`, `mailto` for links; `img[src]` must be a Plane changelog asset path after copying; `rel="noopener noreferrer nofollow"` and `target="_blank"` added to links; no `style`, no `svg`, no `iframe`, no event handlers. Mentions (`mention-component`) are rendered to plain text names, never user IDs or emails.
  - **Feedback text** from the widget is stored as plain text (HTML-escaped into the Intake item description).
- **Rationale**: nh3 is already a dependency (`nh3==0.2.18`). The authoring allowlist must support the editor's custom nodes; the public allowlist must not.
- **Alternatives considered**: bleach (deprecated); client-side sanitization only (untrusted).

## R8. Caching and the CDN (no reader-dependent content in shared caches)

- **Decision**: **Separate URLs for public and reader-dependent data**, so that no shared cache ever has to vary by reader.
  - Public, cacheable endpoints (`/api/public/changelog/{slug}/…` page, release, feed, widget public entries) use `authentication_classes = []` and `permission_classes = [AllowAny]`. They never read cookies or `Authorization`, so they cannot produce reader-dependent output. Responses carry `Cache-Control: public, max-age=60, s-maxage=300, stale-while-revalidate=60` and an `ETag` built from the workspace's `changelog_content_version`.
  - Reader-dependent endpoints (`…/widget/me/entries`, `…/preview/…`, reactions, feedback, unread state) are separate URLs that set `Cache-Control: private, no-store`, `Vary: Authorization, Cookie`, and are never wrapped in the server cache.
  - Server-side cache (Redis via `django.core.cache`): public payloads are cached under `changelog:{workspace_id}:{content_version}:{endpoint}:{params}`. `ChangelogSettings.content_version` is incremented (`F()+1`) on every publish, edit-after-publish, archive, branding change, enable/disable, and audience change, which invalidates everything in O(1). TTL 300 s caps staleness at 5 minutes (FR-036).
  - **Space SSR**: the changelog loaders in `apps/space` fetch only public endpoints on the server and pass their `Cache-Control` through `headers()` exports. Preview entries are fetched **in the browser after hydration** from the preview endpoint with `credentials: "include"`, so server-rendered HTML never contains preview content (US7-AS2).
  - The existing `@cache_response` decorator (`plane/utils/cache.py`) is **not** used: it keys on path + user id and would put anonymous and per-user data in the same key space.
  - **Throttling**: the default DRF `AnonRateThrottle` is `30/minute`. Public read endpoints get their own throttle class `ChangelogPublicReadThrottle` (scope `changelog_public`, `600/minute` per IP) so CDN misses from busy offices are not blocked; write endpoints get dedicated scopes (R11, R12).
- **Rationale**: Splitting by URL is the only design where a misconfigured CDN (ignoring `Vary`) still cannot leak targeted or preview content (spec Decision 3, SC-007).
- **Alternatives considered**: Same URL with `Vary: Authorization, Cookie` (many CDNs ignore or collapse `Vary: Cookie`; one mistake leaks embargoed content); per-user server cache (memory heavy, no CDN benefit).

## R9. Widget key, identify secret and identify tokens

- **Decision**:
  - **Widget key**: `pcw_` + `secrets.token_hex(16)` (32 hex chars), stored in plain text (it is public), unique index. Generated when the changelog is first enabled. Regenerate replaces it; because every widget request looks up the key in the DB (cached ≤ 60 s under a key that includes the widget key itself, and that cache entry is deleted on regenerate), the old key stops working immediately (US6-AS8).
  - **Identify secret**: `pcs_` + `secrets.token_urlsafe(32)`; stored encrypted with the existing `encrypt_data` / `decrypt_data` (`apps/api/plane/license/utils/encryption.py`, key derived from `SECRET_KEY`). Revealed only through an admin-only endpoint; never returned by the settings `GET`; never in the snippet. Rotation replaces it immediately (US6-AS8).
  - **Token verification** (`plane/utils/releases/identify.py`) with PyJWT (already pinned, `PyJWT==2.15.1`): `jwt.decode(token, secret, algorithms=["HS256"], audience=f"plane-changelog:{workspace_slug}", options={"require": ["exp", "iat", "sub", "aud"]}, leeway=30)`. Then reject if `exp - iat > 86400` or `exp - now > 86400 + leeway`. `alg: none`, RS/ES algorithms, tokens signed with the widget key, expired tokens and wrong `aud` all fail → reader is anonymous (US6-AS4). `audiences` must be a list of ≤ 50 strings; unknown keys are ignored. `email` and `name` are length-limited and stored only when the reader sends feedback or reacts.
  - Identified reader ID = `sha256(workspace_id + ":" + sub)` hex, so `sub` values from the customer are not stored in plain text for reactions/unread state.
  - Docs include minimal Node (`jsonwebtoken`) and Python (`PyJWT`) signing examples — see [contracts/widget-embed.md](./contracts/widget-embed.md).
- **Rationale**: Spec Decision 2. HS256 is what customers' backends can produce with one line; pinning `algorithms` prevents algorithm-confusion attacks; `aud` binds a token to one workspace.
- **Alternatives considered**: Asymmetric keys (customers upload a public key — more setup, no benefit for a shared-secret relationship); storing the secret hashed (cannot be revealed again, which the spec requires).

## R10. Embeddable widget architecture

- **Decision**:
  - A small, dependency-free loader script served by Space at `/{base}/changelog-widget.js` (`apps/space/public/changelog-widget.js`). The snippet sets `window.PlaneChangelog = { workspace: "<slug>", key: "pcw_…" }` and loads the script.
  - The loader renders the badge (unread count) in the host page with a closed Shadow DOM, and opens an **iframe** to the Space route `/:workspaceSlug/changelog/widget?key=…` for the panel. The iframe isolates the host page from Plane content and vice versa.
  - The host page passes the identify token to the loader via `PlaneChangelog.identify(token)`; the loader forwards it to the iframe with `postMessage` targeted to the Space origin only. The iframe sends it as `Authorization: Bearer <token>` to the reader endpoints. No third-party cookies are needed for identified readers.
  - Anonymous reader state (unread "last seen" timestamp, anonymous reader UUID for reactions) is kept in the iframe origin's `localStorage`; the anonymous ID is sent as `X-Changelog-Anon-Id`. Nothing personal is stored server-side for anonymous readers.
  - Theme: follows `prefers-color-scheme` with an admin override (`widget_theme: auto|light|dark`).
  - Preview in the widget works only where the browser sends the Plane session cookie to the Space origin in an iframe (same-site staging, or browsers that allow it); otherwise the widget shows public content only. This is fail-safe.
- **Rationale**: An iframe is the standard way to embed third-party UI safely; postMessage + bearer token avoids third-party-cookie restrictions.
- **Alternatives considered**: Rendering the full panel in the host page DOM (CSS collisions, the host page could read Plane responses — acceptable for public content but not for audience-targeted content of a different reader); a separate npm package (heavier release process, not needed for GA).

## R11. Subscribers and email

- **Decision**:
  - `ChangelogSubscriber` stores email (lowercased), `status` (`pending`/`active`/`unsubscribed`), `confirm_token_hash` + `confirm_expires_at` (48 h), and `unsubscribe_token_hash`. Tokens are `secrets.token_urlsafe(32)`; only SHA-256 hashes are stored.
  - Subscribe always returns the same `202` response regardless of the address's state (no account enumeration). A confirmation email is sent at most once per address per 10 minutes (`last_confirmation_sent_at`). Rate limit: `5/hour` per email (hashed key) and `20/hour` per IP via `ChangelogSubscribeThrottle`.
  - Unsubscribe: one-click `GET` shows a confirmation page in Space, `POST` performs it; every email has `List-Unsubscribe: <https://…/unsubscribe?token=…>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058) handled by the API without login.
  - Sending uses the existing email configuration (`get_email_configuration`, `plane/license/utils/instance_value.py`) and `EmailMultiAlternatives`, like the other tasks in `plane/bgtasks/*_email_task.py`. Fan-out task `send_release_emails(release_id)` iterates active subscribers in chunks of 200 and enqueues `send_release_email(release_id, subscriber_id)`; idempotency as in R4.
  - Email content is the **public** view of the live snapshot (no audience-targeted content), rendered with a Django template `apps/api/templates/emails/changelog/release_published.html`.
- **Rationale**: Reuses existing email plumbing; hashed tokens limit damage from a DB leak; uniform responses avoid enumeration.
- **Alternatives considered**: `django.core.signing` stateless tokens (cannot be revoked; fine for confirm but not for unsubscribe state); third-party ESP list management (out of scope).

## R12. Reactions, unread state and feedback

- **Decision**:
  - `ChangelogReaction(workspace, release_item, reader_key, reader_kind, emoji)` with a unique constraint on `(release_item, reader_key)`; upsert replaces the old reaction (US6-AS6). Emoji must be one of a fixed allowlist of 8 emoji. Anonymous reader key = `sha256("anon:" + anon_id)`. Throttle `60/hour` per reader key and `120/hour` per IP.
  - Public reaction **counts** are aggregated per item in the public payload (cached), hidden if `show_reaction_counts` is off.
  - Unread state: anonymous → browser only. Identified → `ChangelogReaderState(workspace, reader_key, last_seen_at)`; unread count = entries visible to the reader with `published_at > last_seen_at` (capped at 20).
  - Feedback → `IntakeIssue` in the configured feedback project's default `Intake`, created through the same model calls as `plane/space/views/intake.py` (`Issue` + `IntakeIssue` with `source="CHANGELOG"`, `source_email=<reader email>`, `extra={"release_id", "release_item_id", "reader_name", "reader_email"}`), title `Feedback on <release name> — <entry title>` truncated to 255. The issue is created with `created_by=None` (readers are not Plane users, and attributing it to the release owner would be false); the requester is recorded in `source_email` and `extra`, and shown as the requester in the Intake UI. The Intake item description links to the release in Plane. Throttle `10/hour` per reader and `200/hour` per workspace.
  - If the feedback project is deleted, its intake disabled, or it is unset, `feedback_enabled=false` is returned to the widget and settings show a warning.
- **Rationale**: Matches existing Intake usage from Space; unique constraint gives one reaction per reader per entry for free.
- **Alternatives considered**: Store reactions on snapshot entries (lost on re-render); create a Plane user per reader (pollutes workspace members).

## R13. Release note on work items and narrow cross-project editing

- **Decision**:
  - Add to `Issue` (`apps/api/plane/db/models/issue.py`): `release_note_html` (Text, default `""`), `release_note_stripped` (Text, nullable), `release_note_json` (JSON, default `{}`). `save()` keeps `release_note_stripped` in sync, the same way it does for `description_stripped`. No backfill.
  - Work-item serializers (`plane/app/serializers/issue.py`, `plane/api/serializers/issue.py`) expose and accept the field; changes go through the existing `issue_activity` task with a new `track_release_note` handler in `plane/bgtasks/issue_activities_task.py` (field `release_note`).
  - Release editor endpoint `PATCH /api/workspaces/{slug}/releases/{release_id}/items/{item_id}/note/` accepts **only** `release_note_html`/`release_note_json`. It checks `can_edit_release`, that the item belongs to that release, and updates just those fields with `Issue.objects.filter(pk=…).update(…)` plus `issue_activity.delay(type="issue.activity.updated", requested_data={"release_note_html": …}, actor_id=request.user.id, …)`. No other issue field or endpoint is opened.
  - Release editor item rows: for projects the viewer is a member of, the row includes the normal fields; otherwise the serializer `ReleaseItemLimitedSerializer` returns exactly identifier, title, state (name, group, color), assignees (display name + avatar only), labels (name + color), release note (FR-012/FR-013).
  - "Can view a work item" (FR-005) = active `ProjectMember` of the item's project, respecting `issue_hidden_from_guest` (`plane/app/permissions/base.py`) for project guests without `guest_view_all_features`; item not deleted or archived; workspace match.
  - Draft generation (`plane/utils/releases/draft.py`): `"<p><strong>{title}</strong></p>" + first non-empty <p> of description_html`, sanitized, trimmed to 2,000 chars, deterministic (FR-012).
- **Rationale**: Same activity pipeline as other fields (FR-011); a dedicated endpoint makes the narrow permission easy to audit and test.
- **Alternatives considered**: Storing notes on `ReleaseItem` (spec says the note lives on the work item and is editable there); granting editors temporary project membership (far too broad).

## R14. "Changed since approval"

- **Decision**: On approve, store `approved_content` (JSON, the same structure as a snapshot but unsanitized-for-public, i.e. what reviewers saw) and `approved_content_hash`. The release detail returns `changed_since_approval = current_hash != approved_content_hash`. `GET …/releases/{id}/approval-diff/` returns a per-node diff (sections/items added, removed, moved, and text diffs from `difflib.HtmlDiff`-free unified diff on stripped text). Edits while `approved`/`scheduled` write `ReleaseActivity(verb="edited_after_approval")`.
- **Rationale**: FR-020 requires a visible diff without re-approval; hashing the canonical JSON makes the indicator cheap.
- **Alternatives considered**: Version every edit (heavier, not needed).

## R15. Scheduling across time zones and DST

- **Decision**: The client sends `{ "local_datetime": "2027-03-22T09:00", "timezone": "Europe/Oslo", "fold": null|0|1 }`. The server uses `zoneinfo`:
  - non-existent local time (spring-forward gap): detected by round-tripping (`dt.astimezone(UTC).astimezone(tz).replace(tzinfo=None) != local`) → `400 {"code": "SCHEDULE_TIME_NONEXISTENT"}`;
  - ambiguous (fall-back overlap): `fold=0` and `fold=1` give different UTC offsets → if `fold` missing, `400 {"code": "SCHEDULE_TIME_AMBIGUOUS", "options": [{fold, utc}, …]}`;
  - result in the past (≤ now + 0 s) → `400 {"code": "SCHEDULE_TIME_IN_PAST"}` and the UI offers "Publish now".
  - Stored as absolute `publish_at` (UTC) plus `schedule_timezone` for display. Minute precision: seconds are zeroed.
- **Rationale**: `zoneinfo` is stdlib in Python 3.12; the repository already depends on `pytz` but new code should use `zoneinfo`.
- **Alternatives considered**: Client-computed UTC only (cannot detect DST problems server-side).

## R16. Feature flag (`releases`)

- **Decision**: There is no generic feature-flag service in this repository. Add two instance configuration keys in `apps/api/plane/utils/instance_config_variables/core.py`:
  - `ENABLE_RELEASES` (default `os.environ.get("ENABLE_RELEASES", "1")` → on for self-managed 1.15; Cloud sets `0` until GA), toggled in God mode (`apps/admin/app/(all)/(dashboard)/general/`).
  - `RELEASES_WORKSPACE_ALLOWLIST` (comma-separated workspace slugs; empty = all workspaces). Cloud beta sets the beta workspace slugs from 2027-03-08 and clears it at GA.
  - Plus `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` (default `"1"` self-managed, Cloud sets `"0"`) and `CHANGELOG_IMAGE_MAX_BYTES` (default `10485760`) for FR-027/FR-030.
  - Helper `releases_enabled_for(workspace)` (cached 60 s) is checked by a DRF permission class `ReleasesFeatureEnabled` on every in-app, external and public endpoint (public endpoints return `404` when off), and exposed to the web app in the workspace payload as `releases_enabled`.
- **Rationale**: Uses the existing `InstanceConfiguration` mechanism and admin UI; supports the Cloud beta cohort without new infrastructure.
- **Alternatives considered**: A new `WorkspaceFeatureFlag` model (more general but larger scope than this feature needs); environment variables only (not toggleable in God mode as FR-047 requires).

## R17. Webhook `release.published`

- **Decision**: Add a boolean `release` to `Webhook` (`apps/api/plane/db/models/webhook.py`), shown in the webhook form in web settings. On initial publish (R4), enqueue `webhook_send_task` for active webhooks with `release=True` with `event="release"`, `action="published"` (header `X-Plane-Event: release`), consistent with existing events (`event` + `action`). The documented event name is `release.published` ([contracts/webhook-release-published.md](./contracts/webhook-release-published.md)). Payload = public live snapshot + `audience_ids` metadata, never live work-item data. Edits after publishing do not emit.
- **Rationale**: Fits the existing delivery, signing and logging code in `plane/bgtasks/webhook_task.py`.
- **Alternatives considered**: A new event channel (unnecessary).

## R18. Frontend structure and testing

- **Decision**:
  - **Types**: `packages/types/src/release/` (release, item, section, settings, audience, snapshot, public changelog payloads), exported from `packages/types/src/index.ts`.
  - **Services**: `packages/services/src/release/` (`ReleaseService`, `ChangelogSettingsService`) for the web app and `packages/services/src/changelog/` (`ChangelogPublicService`) for Space. `packages/services` has vitest → service tests live there.
  - **Web app**: routes in `apps/web/app/routes/core.ts` for `:workspaceSlug/releases`, `:workspaceSlug/releases/:releaseId`, `:workspaceSlug/settings/changelog` (+ subpages `audiences`, `widget`, `subscribers`); pages under `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/` and `(settings)/settings/(workspace)/changelog/`; components under `apps/web/components/releases/` and `apps/web/components/settings/changelog/`; MobX stores `apps/web/store/release/` (`release.store.ts`, `release-detail.store.ts`, `changelog-settings.store.ts`) registered in `apps/web/store/root.store.ts`. The Release note field is added under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`, using the existing rich-text editor from `@plane/editor`.
  - **Space app**: routes in `apps/space/app/routes.ts` — `:workspaceSlug/changelog`, `:workspaceSlug/changelog/feed.xml`, `:workspaceSlug/changelog/atom.xml` (resource routes relaying the API XML with its cache headers), `:workspaceSlug/changelog/subscribe/confirm`, `:workspaceSlug/changelog/unsubscribe`, `:workspaceSlug/changelog/widget`, `:workspaceSlug/changelog/:versionSlug`. React Router ranks static segments above `:projectId`, so these do not collide with `:workspaceSlug/:projectId` (project IDs are UUIDs). Store `apps/space/store/changelog.store.ts`.
  - **Primitives** from `@makeplane/propel`; composites (`emoji-reaction`, `toast`, `empty-state`) from `@plane/blocks`.
  - **i18n**: new namespace `packages/i18n/src/locales/<lang>/release.json` and keys in `workspace-settings.json`; all locales get the same keys (via the `translate` skill), checked by `pnpm --filter=@plane/i18n sync:check`.
  - **Tests**: The web and space apps have no unit test runner. Business rules are therefore server-side and tested with pytest; frontend unit tests cover services (`packages/services`, vitest) and any new `@plane/blocks` component (vitest). End-to-end validation is described in [quickstart.md](./quickstart.md).
- **Rationale**: Mirrors how webhooks, stickies and intake are built today.
- **Alternatives considered**: Add vitest to `apps/web` (infrastructure change outside this feature's scope).

## R19. Labels to sections

- **Decision**: Labels are project-scoped in Plane (`Label.project`), so the section map matches **label names, case-insensitively**, across projects: `section_map = [{"label": "feature", "section": "New"}, …]` on `ChangelogSettings`. When an item has several mapped labels, the first matching rule in map order wins. Unmapped → "Other". The placement is computed when an item is added; manual moves set `ReleaseItem.section_locked=True` so later label changes do not move it.
- **Rationale**: Workspace-wide map (spec open question 1) over project-scoped labels requires name matching.
- **Alternatives considered**: Map by label ID (would need one rule per project).

## R20. Audiences and fail-closed deletion

- **Decision**: `ChangelogAudience` uses the repository's soft delete (`deleted_at`, `BaseModel`). Targeting is stored as `audience_ids` (`ArrayField(UUIDField)`) on `Release`, `ReleaseSection` and `ReleaseItem`, and copied into the snapshot. The visibility function (`plane/utils/releases/visibility.py`) is: a node is visible to a reader iff `audience_ids` is empty, **or** the intersection of `audience_ids` with the **active** audiences whose `key` is in the reader's token is non-empty. Deleted audiences never match, so their content stays hidden from everyone (FR-044). Keys are unique among non-deleted audiences (partial unique constraint `deleted_at IS NULL`), so recreating a key does not revive old content. A targeted release appears only in the widget's identified endpoint; the page, release page, feed and email omit any node with non-empty `audience_ids`.
- **Rationale**: Fail-closed by construction, one function used by every surface.
- **Alternatives considered**: M2M with cascade delete (deleting the audience would silently make content public — exactly what FR-044 forbids).

## R21. Constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template (no principles ratified). The plan uses the repository's own rules in `AGENTS.md` as the gates (tests required, migrations + lockfile, copyright headers, i18n parity, uv lockfile, oxlint/oxfmt, propel/blocks components, MobX stores per app). See the Constitution Check in [plan.md](./plan.md).
- **Rationale**: The user asked not to run other Spec Kit steps (e.g. `/speckit-constitution`); AGENTS.md is the binding project guidance.
- **Alternatives considered**: Skip the gate (the skill requires one).
