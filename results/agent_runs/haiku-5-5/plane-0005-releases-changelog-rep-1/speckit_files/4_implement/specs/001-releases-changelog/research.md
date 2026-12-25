# Phase 0 Research: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

No `NEEDS CLARIFICATION` markers were left in the Technical Context. The spec's open questions (section map scope, public reaction counts, archive and sent emails, widget theme, feed size) are resolved as the spec already states them. The decisions below cover the technical unknowns. They were checked against the existing code where possible; the few points that could not be confirmed from the repository are listed under "Items to verify in the tasks phase".

**Method**: The repository was read directly (no sub-agents were dispatched). Facts relied on, all verified in the worktree:

- `apps/api/pyproject.toml`: Django 5.2.17, DRF 3.18.3, Celery 5.5.3, `django_celery_beat`, PyJWT 2.15.1, `nh3==0.2.18`, `requests==2.33.0`, `beautifulsoup4`, `channels`, uv `==0.12.21`.
- `apps/api/plane/celery.py`: beat schedule uses `crontab` and `schedule(run_every=timedelta(...))`, and `DatabaseScheduler`.
- `apps/api/plane/utils/url_security.py`: `pinned_fetch`, `pinned_fetch_following_redirects`, `read_capped_body(response, max_bytes, max_seconds)`. Redirects are followed manually with re-validation per hop.
- `apps/api/plane/utils/ip_address.py`: `validate_url(url, allowed_ips=None, allowed_hosts=None)`, `resolve_and_validate`, `is_blocked_ip`.
- `apps/api/plane/db/models/issue.py`: `Issue.sequence_id`, `description_html`, `description_stripped` (the pattern for release notes); `Project.identifier`.
- `apps/api/plane/db/models/intake.py`: `Intake`, `IntakeIssue` (`intake`, `issue`, `source`, `external_source`).
- `apps/api/plane/db/models/project.py`: `ProjectBaseModel`, `ROLE` (ADMIN=20, MEMBER=15, GUEST=5).
- `apps/api/plane/db/models/webhook.py`: `event_type` on webhook logs; `bgtasks/webhook_task.py` provides `webhook_send_task`.
- `apps/api/plane/space/urls/__init__.py`: Space public API mounted at `/api/public/`.
- `apps/api/plane/urls.py`: `path("api/public/", include("plane.space.urls"))`.
- `apps/api/plane/settings/common.py`: env-var feature toggles (for example `ENABLE_DRF_SPECTACULAR`, `ENABLE_READ_REPLICA`). No feature-flag service exists (grep for flagsmith, posthog, waffle returned nothing).
- `apps/api/plane/license/api/views/configuration.py`: instance configuration endpoint used by frontends.
- `apps/space`: React Router 7 app with `app/[workspaceSlug]` routes, `store/`, and `public/` static assets.
- `apps/web`: React Router 7 app with `app/`, `components/`, `store/`, `services/`, `layouts/`.
- `apps/api/plane/db/migrations`: latest `db` migration is `0125_reset_project_deploy_board_identity`.

---

## D1 — `releases` feature flag

- **Decision**: Read a `RELEASES_ENABLED` environment variable in `plane/settings/common.py` (default on). Expose it in the instance configuration response (`plane/license/api/views/configuration.py`). Every release, changelog, widget and public-changelog endpoint returns 404 when it is off. Frontends hide the Releases navigation and the Changelog settings when it is off.
- **Rationale**: FR-050 requires an instance-level switch named `releases`, and the spec says self-managed 1.15 enables it by default. No feature-flag service exists in the repo, and the existing `ENABLE_*` env-var pattern is the local convention. An env var is also the only switch that instance administrators can change without code.
- **Alternatives considered**: A database-backed instance setting (rejected: needs an admin UI and a migration for a boot-time switch). A third-party flag service (rejected: a new dependency and an external call for a single boolean).

## D2 — Placement of public surfaces

- **Decision**: The changelog page, release pages and `feed.xml` are routes in `apps/space` (`app/[workspaceSlug]/changelog/...`), which call the public API in `plane/space` (`/api/public/`). The widget script is a static file in `apps/space/public/widget/`, and its data calls go to `/api/public/`. Authenticated authoring is in `plane/app` and `apps/web`.
- **Rationale**: The spec names "public Space pages with session awareness" and "the CDN in front of Space" as dependencies. Space already has session-aware public routes and is the CDN-fronted public site. The `/api/public/` namespace is the existing public API for Space. Putting the feed in Space means the feed and page are cached by the same CDN.
- **Alternatives considered**: Serving the changelog from `plane/web` (rejected: `apps/web` is the authenticated app and is not the public CDN surface). A separate changelog service (rejected: a new deployable for a read-only view).

## D3 — Scheduler

- **Decision**: One Celery beat entry runs `publish_due_releases` every `RELEASES_SCHEDULER_INTERVAL_SECONDS` (default 60, FR-056). Use `schedule(run_every=timedelta(seconds=...))`, the same form as `push-instance-metrics`, because `crontab` cannot express an interval under one minute. The task selects releases with `status='scheduled' AND publish_at <= now()` using `select_for_update(skip_locked=True)`, and publishes each one through the idempotent publish function (D4).
- **Rationale**: Meets SC-003 (visible within 60 s) and the "never earlier" rule, since visibility comes only from the status flip in D4. `skip_locked` makes concurrent runs safe. The interval is configurable per instance as FR-056 requires.
- **Alternatives considered**: A per-release Celery `eta` task (rejected: a rescheduled or unscheduled release would need to revoke a queued task, and lost queued tasks would silently skip publishes). The existing `crontab(minute="*/5")` pattern (rejected: 5-minute granularity breaks SC-003).

## D4 — Atomic publish, idempotency and email ledger

- **Decision**: `publish_release(release_id, actor_id)` runs in three steps:
  1. Under `select_for_update` on the release row, check the status transition (FR-022) and the publish refusals (FR-027: no items, no entry with text). Record the actor and time.
  2. Copy images (D5) and build the snapshot (D6) **before** the visibility switch, so readers never see a snapshot with external image URLs.
  3. In one transaction, write `snapshot`, increment `snapshot_version`, set `status='published'` and `published_at`, and write the activity entry. The idempotency check is `status` under the row lock: a second run sees `published` and does nothing.
  After commit, enqueue the email fan-out (D13) and the `release.published` webhook (`webhook_send_task`), keyed by `(release_id, snapshot_version)`.
  A `ReleaseEmailDelivery` ledger with a unique `(release, snapshot_version, subscriber)` constraint guarantees one email per subscriber per version even if a task is retried.
- **Rationale**: FR-026 and SC-004 require no duplicate emails or webhook events across concurrent scheduled runs. The row lock plus status check gives the first guarantee; the ledger gives the second under retries. Doing the image copy before the status flip keeps the reader-visible state consistent (FR-051).
- **Alternatives considered**: An intermediate `publishing` status (rejected: it adds a status to FR-002, which lists six). Publishing first and copying images afterwards (rejected: readers would briefly see external image URLs, and the spec says readers must never call third-party or internal hosts).

## D5 — Image copying

- **Decision**: Copy each image with `plane.utils.url_security.pinned_fetch_following_redirects` (SSRF-safe: resolve, validate and pin the IP per hop, re-validate every redirect). Pass the workspace's internal image hosts as `allowed_hosts` to `validate_url` so only listed internal hosts are reachable (FR-049, edge case in US9). Read the body with `read_capped_body` at 10 MB and 30 s (FR-052; the limit is instance-configurable through `RELEASES_IMAGE_MAX_BYTES`). Store the bytes through the existing `django-storages` backend and record a `ReleaseImage` row keyed by `(workspace, source_url)` so an already-copied URL is not fetched again (US9 AC7). Keep the source `Content-Type` and accept any type (US9 AC2). On failure, keep the original URL and append a `ReleasePublishLog` row with the URL, status code and first 200 bytes (FR-029).
- **Rationale**: The SSRF protection already exists and is tested. Re-implementing it would open a DNS-rebinding hole the repo has already closed. The `allowed_hosts` argument is the existing hook for "internal but permitted".
- **Alternatives considered**: `requests.get` directly (rejected: no SSRF pinning, and redirects re-resolve). A separate image-proxy service (rejected: a new deployable).
- **To verify in tasks**: that `pinned_fetch_following_redirects` allows five redirects; if its limit differs, pass the limit in.

## D6 — Sanitizing and storing notes

- **Decision**: Store each work item's Release note as `release_note_html` (sanitized) plus `release_note_stripped` (plain text, used for search and the 2,000-character check), following the `description_html` / `description_stripped` pattern on `Issue`. Sanitize with `nh3` against an allowlist (no script, style, iframe or event attributes; `img src` limited to `http`/`https`) on every write and again when the snapshot is built. Conflicting edits: the client sends the `release_note_updated_at` it last read, and the server returns 409 if it has changed (edge case: two editors).
- **Rationale**: Mirrors how the repo already stores issue descriptions, so search and sanitizing reuse the same helpers. Sanitizing twice means a snapshot is safe even if a rule changed after the note was saved. Comparing timestamps gives the conflict behaviour the edge case asks for, without a lock.
- **Alternatives considered**: Storing Markdown only (rejected: the editor is TipTap and images must survive a round trip). A separate note table (rejected: FR-012 says every work item has one note field).

## D7 — Draft from work item

- **Decision**: The draft is computed on read in `plane/utils/release/draft.py`: the item title plus the text of the first paragraph of `description_html` (parsed with `beautifulsoup4`, which is already a dependency). It is never written to the note unless someone saves it (FR-013). The UI labels it *Draft from work item*.
- **Rationale**: Keeps the "not stored until saved" rule trivially true, and it stays correct when the description changes later.
- **Alternatives considered**: Persisting the draft on add (rejected: it would then become a stored note the spec says must not happen).

## D8 — Widget identity tokens and the widget key

- **Decision**: The widget key is `pcw_` plus 32 hex characters (`secrets.token_hex(16)`), stored on `ChangelogSettings`, and shown in the embed snippet (FR-039). Regeneration replaces it and the old key is refused at once (FR-040). **Identity tokens are not signed with the widget key.** Each workspace also has a separate server-only **identity secret**, generated with the key, shown to the admin once and rotated with the key. Tokens are HS256 JWTs (PyJWT) carrying `sub`, `email`, `name`, `aud_keys` (audience keys), `iat` and `exp`. Verification rejects tokens that are expired, unsigned, incorrectly signed, malformed, or whose `iat` is more than 24 h old (FR-042, US6 AC7). Audience keys that match nothing are ignored (edge case).
- **Rationale**: FR-039 places the widget key in a page that every visitor can read. If that same value signs tokens (as FR-042 literally says), any visitor can mint a token with any audience and read restricted entries, which breaks SC-008. Using a separate server-only secret keeps FR-039 and FR-042's security intent. **This is a deviation from the literal FR-042 wording and needs a spec amendment**; see the flag at the end of this document.
- **Alternatives considered**: Sign with the widget key (rejected: forgeable, see above). Asymmetric signing with a customer-registered public key (rejected: heavier setup for customers than the spec's "signed token" model needs; can be a later change).

## D9 — Caching, CDN purge and Preview

- **Decision**: Anonymous responses (page, release page, feed, widget entries) send `Cache-Control: public, s-maxage=300, stale-while-revalidate=60` (FR-035, at least five minutes) and an `ETag` derived from `(workspace, snapshot_version, changelog_settings.updated_at)`. Responses that include Preview content (a signed-in Member or Admin, D14) send `Cache-Control: private, no-store`, so the CDN never caches drafts or serves them to others. The feed and widget entries are separate cache keys because widget entries are audience-filtered.
- **Rationale**: Edge timing targets (SC-006, SC-007) need CDN caching. `Vary` on cookies would make every signed-in view a cache miss, so Preview is kept out of the public cache entirely.
- **Open point**: The repo contains no CDN purge client, so a publish or archive relies on the short `s-maxage` (5 minutes) to become visible. FR-035 asks for a refresh after publish, unpublish, archive and edit. Whether a purge call is possible depends on the CDN in front of Space and is **not verified**; it is a task to confirm with the infrastructure owners. Until then, the visible-after-publish window is at most the `s-maxage` value.
- **Alternatives considered**: `Vary: Cookie` for preview (rejected: it defeats the cache for everyone). Caching drafts privately only (rejected: the CDN would not cache them anyway, and the public cache must not hold them).

## D10 — Reactions

- **Decision**: One reaction per identified reader per entry, enforced by a unique constraint on `(release, entry_key, reader_key)` (where `entry_key` is the work item id and `reader_key` is the token `sub`). Reacting with a different emoji replaces the earlier one. Concurrent requests use `get_or_create` plus the unique constraint, so the count cannot exceed one per reader per entry (edge case). Anonymous requests get 401 for reactions (US6 AC8).
- **Rationale**: The spec says "one reaction per reader per entry" (FR-044), which implies replacement rather than stacking. The constraint, not application logic, gives the no-inflation guarantee across tabs.
- **Alternatives considered**: Allowing one reaction per emoji (rejected: it contradicts "one reaction per reader per entry" in FR-044).

## D11 — Feedback as intake

- **Decision**: Feedback creates an `Issue` in the workspace's configured feedback project, through that project's `Intake` (the existing `IntakeIssue` model, source set to an in-app value), titled `Feedback on <release> — <entry>` with the reader's name and email recorded as the requester, and the release linked in the description. If no feedback project is configured, the endpoint returns a clear "unavailable" response and creates nothing (FR-045).
- **Rationale**: The spec says feedback should be triaged like other intake items. Using the existing intake flow makes that automatic.
- **To verify in tasks**: the exact intake fields that carry the requester's name and email (`intake.py`), and whether an `external_source` value fits this case.

## D12 — Subscriptions and unsubscribe

- **Decision**: `Subscriber(workspace, email_normalized)` is unique per workspace. A confirmation token is random, stored only as a SHA-256 hash, and expires 48 h after issue (FR-036). Expired confirmations are re-issued on request (US5 AC3). Each email carries a per-subscriber unsubscribe token (stored hashed, no sign-in needed, idempotent; US5 AC6, edge case). The subscribe endpoint responds the same way whether or not the address exists, to avoid revealing subscribers.
- **Rationale**: Double opt-in and one-click unsubscribe are required (FR-036, FR-038). Hashing tokens means a database read cannot be used to confirm or unsubscribe arbitrary addresses.
- **Alternatives considered**: Django signed tokens with no stored state (rejected: they cannot be revoked after unsubscribe and cannot be single-use).

## D13 — Email delivery

- **Decision**: Use the existing transactional email path (the pattern in `bgtasks/email_notification_task.py` and `bgtasks/forgot_password_task.py`), and add two templates (confirmation and release email) under the existing `apps/api/templates` tree. Fan-out is a Celery task that splits confirmed, non-unsubscribed subscribers into batches of 100 (FR-037). Each batch writes a `ReleaseEmailDelivery` row per recipient before sending, and skips any recipient already recorded for that `snapshot_version`.
- **Rationale**: Reuses the instance's email configuration (spec Assumptions: "Existing transactional email delivery is reused"). Batches bound memory and make retries cheap.
- **Alternatives considered**: One task per subscriber (rejected: thousands of tasks per publish). Sending from the publish request (rejected: slow and blocks the publish).

## D14 — Authorization and cross-project paste

- **Decision**:
  - Create and edit releases: workspace Member or Admin (Guests are refused everywhere, FR-011).
  - Owner, editors and workspace Admins can edit a release. The owner can invite editors (any Member or Admin) and transfer ownership.
  - Approvers are workspace Admins plus the `approvers` on `ChangelogSettings`. An approver cannot approve a release they own (FR-019).
  - Search results are filtered to projects where the user is a `ProjectMember`.
  - Paste resolves `PROJECT-SEQ` identifiers within the workspace (`Project.identifier` + `Issue.sequence_id`) and links by the item they point to. An item is added only if the user can view it; otherwise it is reported as unresolved and its existence is not revealed (edge case).
  - Changelog settings, audiences, widget key and image hosts: workspace Admin only (FR-048).
- **Rationale**: Matches the spec's stated roles and the existing `ROLE` values. The unresolved-without-reveal rule avoids leaking the existence of other projects' items.
- **Alternatives considered**: Letting release editors edit notes only if they are project members (rejected: FR-014 explicitly allows non-members).

## D15 — Versions, sorting and slugs

- **Decision**: `plane/utils/release/version.py` parses `^v?(\d+)\.(\d+)\.(\d+)$`. Parsed versions sort by `(major, minor, patch)`, then unparsed versions after them by target date (edge case). `is_patch` is true when the parsed patch is non-zero (FR-020). The version is free text up to 40 characters (FR-001). The URL slug is the lowercased, `v`-stripped version made URL-safe; a duplicate version gets a numeric suffix and a `duplicate_version` flag (edge case).
- **Rationale**: Matches FR-003 and the edge cases exactly, and keeps sort and patch detection in one tested function used by the list, the publish rule and the changelog.
- **Alternatives considered**: A semver library (rejected: the spec accepts non-semver values such as `2027.04` that must not be treated as patch releases).

---

## Flag for the spec owner: FR-039 and FR-042

FR-039 says the embed snippet contains the widget key. FR-042 says identity tokens are signed "with the widget key". The key is visible to every visitor of a page that embeds the widget. Anyone who can read the page could then sign a token for any audience and read restricted entries (SC-008). D8 therefore uses a separate, server-only identity secret for signing. This decision is taken for this plan. The spec should be amended to match, and the task list depends on it, so this needs confirmation before the implementation tasks are finalised.

## Items to verify in the tasks phase (not blockers for planning)

- CDN purge capability for the CDN in front of Space (D9).
- Redirect limit of `pinned_fetch_following_redirects` (D5).
- Intake requester fields for feedback (D11).
- Whether `apps/space` public routes already receive a session cookie for Preview (D9, D14). The spec states this as a dependency.
- **2026-12-24 (T088, checked by reading code; no browser run)**: Partly yes, with one gap.
  - API: Space public views use `BaseAPIView` with `authentication_classes = [BaseSessionAuthentication]` and `permission_classes = [AllowAny]` (`apps/api/plane/space/views/base.py`, `apps/api/plane/authentication/session.py`). DRF resolves `request.user` from the `session-id` cookie (`SESSION_COOKIE_NAME`, `COOKIE_DOMAIN`) on any request that carries it, so `AllowAny` routes can still see a signed-in Member. `SESSION_COOKIE_SAMESITE` is not set, so Django's default `Lax` applies: the cookie is sent for same-site API and Space hosts, not for cross-site embeds. The changelog tests (`test_public_changelog.py`, `force_login`) exercise this path.
  - Browser: `packages/services/src/api.service.ts` creates its axios instance with `withCredentials: true`, and the Sites services extend it against `API_BASE_URL`. Client-side calls from `apps/space` therefore send the session cookie.
  - Gap: `apps/space` SSR loaders call `fetch(`${VITE_API_BASE_URL}/api/public/...`)` without forwarding the incoming `Cookie` header (for example `apps/space/app/issues/[anchor]/layout.tsx`). A loader-side changelog fetch never carries the session, so Preview would be missing from SSR output. Preview data must be fetched client-side with credentials, or the loader must forward `request.headers.get("cookie")` and never cache that response (it is `private, no-store`).
  - Not verified: an end-to-end run through the compose proxy (cookie domain and TLS termination).
