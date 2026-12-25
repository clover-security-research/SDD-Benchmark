# Phase 0 Research: Releases & Public Changelog

No `NEEDS CLARIFICATION` markers remained in the spec; this document records the technical decisions needed to build it on Plane's existing stack. Nobody was available for questions, so each was decided in place.

## R1 – Where the code lives
- **Decision**: Models in `plane/db/models/release.py`; session endpoints in `plane/app`; API-key subset in `plane/api` (v1); anonymous/identified readers in `plane/space` (`/api/public/`).
- **Rationale**: Mirrors how Plane already separates the web app, developer API and public (deploy-board) surfaces, including auth classes and throttling.
- **Alternatives**: New Django app (more wiring, diverges from convention); serving public reads from `app` (needs auth bypass hacks).

## R2 – Release workflow as a guarded state machine
- **Decision**: One module (`utils/releases/workflow.py`) owns transitions `draft→in_review→approved→scheduled→published→archived` (+ send-back, unschedule, restore) and every guard: patch-skip (FR-019, evaluated at publish/schedule time), require-approval setting, no self-approval by owner or submitter (D11), structural edits after approval return to `in_review` and cancel schedule (D4). Views never set `status` directly.
- **Rationale**: Guards are security-relevant and must be identical for app, CI and Celery callers. Table-driven unit tests cover every edge in the spec.
- **Alternatives**: Per-view checks (drift); a state-machine library (new dependency for ~8 transitions).

## R3 – Idempotent, concurrency-safe publish (FR-022)
- **Decision**: `publish_release(release_id, actor)` does `select_for_update()` on the release row inside a transaction, returns early if status is already `published`, otherwise builds the snapshot, sets status/`published_at`, writes the activity row, and registers `transaction.on_commit` hooks that enqueue email fan-out, webhook and cache invalidation. Image copy runs *before* the lock-protected status flip, in a separate step keyed by `(release, url_hash)` so repeats reuse stored copies.
- **Rationale**: Row lock gives "exactly once" for scheduled-vs-manual races; on_commit prevents emitting events for rolled-back publishes. A unique `ReleaseEmailDispatch(release)` marker backs the email once-only guarantee.
- **Alternatives**: Redis lock only (not durable across restarts); optimistic status UPDATE … WHERE status (acceptable but row lock is simpler to reason about).

## R4 – Scheduled publishing
- **Decision**: Celery beat task `publish_due_releases` at `RELEASE_SCHEDULE_CHECK_INTERVAL` (default 60 s, instance config) selects `status=scheduled AND scheduled_at <= now()`, then publishes each through R3. If the changelog is disabled or `RELEASES_ENABLED` is off, it instead sets `overdue_at` and notifies owner/admins once (D8). `scheduled_at` stored as UTC `timestamptz` plus the IANA zone chosen. Local-time conversion uses `zoneinfo`; nonexistent local times are rejected, ambiguous ones require an explicit `fold`/offset from the client.
- **Rationale**: Matches existing `celery.py` beat usage; DatabaseScheduler already configured. Tick of 60 s + selection by `<= now()` meets "within one minute, never before".
- **Alternatives**: Per-release ETA tasks (lost on broker flush, hard to unschedule).

## R5 – Published snapshot and sanitisation (FR-023, FR-042)
- **Decision**: On publish (and on edit of a published release) write a `ReleasePublishedSnapshot` JSON document: ordered sections → entries, each with sanitised HTML (`nh3` with an allow-list: basic text, lists, links with `rel=noopener nofollow`, `img` with only Plane-hosted `src`), plus `audiences` per release/section/entry. Every public surface reads **only** this snapshot, and filtering by audience happens server-side before serialisation. Feed/page/email use the public (untargeted-only) projection.
- **Rationale**: Guarantees "item edits never change published notes", central point for sanitisation and audience filtering.
- **Alternatives**: Render live with a "published" flag (leaks edits, repeats sanitisation everywhere).

## R6 – Image copy at publish (FR-027–030, D5, D9)
- **Decision**: `utils/releases/images.py` extracts `<img src>` that are not Plane-hosted, fetches through `pinned_fetch_following_redirects` (already re-resolves, validates and pins each hop; max 5 redirects; 30 s). Streams with a byte cap (default 10 MB, instance setting `RELEASE_IMAGE_MAX_BYTES`). Type is decided from **magic bytes** (PNG, JPEG, GIF, WebP, AVIF; ignore `Content-Type`); SVG and anything else is refused. Stored via `FileAsset` with the verified content type. Workspace-configured internal hosts/CIDRs are passed as `allowed_hosts`/`allowed_ips` **only** when `IS_SELF_MANAGED` (D9); loopback, link-local and metadata ranges stay blocked regardless (the existing `is_blocked_ip` logic gets a "never allowed" set that `allowed_ips` cannot override — verified/extended in the task list). Failures are replaced by omission/placeholder in the snapshot and recorded in `ReleasePublishLog` (redacted URL, status, short reason; no body).
- **Rationale**: Reuses vetted SSRF code; magic-byte sniffing avoids adding Pillow and handles "unspecific content type" hosts.
- **Alternatives**: Pillow decode (heavier, more attack surface); keep original URL on failure (rejected by D5).

## R7 – Identify tokens and widget keys (FR-037–041, D2)
- **Decision**: Per-changelog **widget key** (public, random 32-byte urlsafe) and **identity secret** (random 48-byte, shown to admins only, regenerable) stored on `ChangelogSettings`; the secret is encrypted at rest with the same mechanism used for instance secrets if available, else stored as-is and excluded from all serializers except the admin settings endpoint. Verification with PyJWT: `algorithms=["HS256"]` only, require `sub`, `exp`; reject `exp - now > 24h`; `audiences` intersected with workspace-defined audiences. Any failure ⇒ anonymous. Widget key is looked up on every request (single indexed DB/Redis read) so regeneration is immediate.
- **Rationale**: Closes the forged-audience hole present in the PRD. HS256 pin prevents `alg=none`/algorithm-confusion.
- **Alternatives**: Asymmetric keys (better but customers asked for HMAC; HS256 mandated by FR-040).

## R8 – Caching without cross-reader leaks (FR-035, D3, FR-042)
- **Decision**: Two-tier. (a) Server-side Redis cache of the *anonymous public projection* keyed by `(workspace, surface, version-counter)`; invalidation = bump a per-workspace counter on publish/edit/archive/restore/branding/audience/widget-key change. (b) Responses are `Cache-Control: public, max-age=60, s-maxage=60` **only** for fully anonymous, key-valid, no-preview requests; any request with a session cookie that resolves to a workspace member, an identify token, a preview code, or `Authorization` gets `private, no-store` and `Vary: Cookie, Authorization, X-Changelog-Identity`. Widget-key validation runs before cache lookup, and the key is part of the cache key. Scheduled/unpublished releases are never in the anonymous projection, so cached anonymous content cannot reveal them.
- **Rationale**: Satisfies SC-004/005/006 and the CDN edge case. Counters avoid keyed-delete scans.
- **Alternatives**: Reuse `cache_response` decorator (keyed by path + user, would not cover widget key/audience semantics).

## R9 – Preview (FR-034, FR-045, D7)
- **Decision**: Session-authenticated workspace Members/Admins hitting the public page endpoints get the preview projection (draft…scheduled with `preview: true`), served `private, no-store`. Widget preview uses `ChangelogPreviewCode` (random, hashed at rest, ≤1 h, created via the app API) sent as `X-Changelog-Preview`; responses `no-store`. Guests/non-members fall through to the anonymous projection.
- **Alternatives**: Sharing session with third-party host (impossible with cookies); long-lived preview URLs (leak risk).

## R10 – Subscribers, email and throttling (FR-036)
- **Decision**: `ChangelogSubscriber` with hashed confirm/unsubscribe tokens (signed with `TimestampSigner`/itsdangerous-style, 48 h confirm validity, unsubscribe non-expiring but single-purpose). Subscribe always returns the same generic response; the confirm email is sent only to new/unconfirmed addresses. Release email: one task per batch of 200 subscribers, idempotency by unique `(release, subscriber)` send-log row; email body built from the public projection; entries empty ⇒ no email (edge case). `List-Unsubscribe` and `List-Unsubscribe-Post` headers for one-click. DRF throttle classes (`plane/throttles/changelog.py`) per IP and per email for subscribe/confirm/unsubscribe, reactions, feedback.
- **Alternatives**: Third-party ESP (not in stack).

## R11 – Reactions, read state, feedback (FR-043/044)
- **Decision**: `ChangelogReaction` unique on `(entry_key, reader_key)` where `reader_key` is `user:<sub>` or `anon:<browser-id>`; reaction change = upsert. Unread tracking: `ChangelogReadState(reader_key, last_seen_published_at)` for identified readers; anonymous unread is kept client-side (localStorage). Feedback creates an Intake item through the existing intake creation path in the configured project, as a system/bot actor, with the reader's name/email in the description/requester metadata and a link to the release; the control is hidden if no feedback project or Intake is disabled for it. Anonymous feedback → 403.
- **Open implementation detail resolved**: "release linked" is stored as a `IssueLink`-style URL to the release page (no schema change to Intake).

## R12 – Widget delivery
- **Decision**: A dependency-free vanilla TypeScript script built with the existing space/web tooling (esbuild/Vite) into `apps/space/public/widget/plane-changelog.js`, loaded by the snippet `<script src=".../widget/plane-changelog.js" data-workspace data-key>`; renders in Shadow DOM, follows `prefers-color-scheme` of the host, calls `/api/public/workspaces/<slug>/changelog/widget/entries/`. Identify token passed via `window.PlaneChangelog.identify(token)`.
- **Rationale**: Smallest embed, no iframe cookies. Kept as one file so CDN caching is simple.
- **Alternatives**: iframe app (cannot badge the host's button); web component library (new dependency).

## R13 – Feature switch and instance config (FR-047/048)
- **Decision**: Instance configuration variables in `utils/instance_config_variables/core.py`: `RELEASES_ENABLED` (default on), `RELEASE_IMAGE_MAX_BYTES` (10485760), `RELEASE_SCHEDULE_CHECK_INTERVAL` (60). A single guard (`plane/utils/releases/permissions.py::releases_enabled`) is checked by app, api, space views and the beat task and surfaced through the instance-config endpoint so the web UI hides navigation. Beta-by-date rollout on Cloud is a deployment concern (workspace-level flag can be layered on later); self-managed default is on. Data preserved when off.
- **Alternatives**: Django `waffle`-style flags (no precedent in the repo).

## R14 – Test strategy
- **Decision**: pytest unit tests for workflow guards, version parsing/slug uniqueness, paste resolution, snapshot sanitisation, audience filtering, JWT verification (alg confusion, `exp` > 24 h, unknown audiences), image fetcher (sniffing, size/time, redirect cap, blocked ranges) and idempotent publish (threaded double-publish). Contract tests for each endpoint family (permissions matrix: Guest, Member, editor, owner, approver, admin, anonymous, non-member session) and cache-header tests (preview/identify never `public`). Frontend: unit tests for the paste parser, section grouping and token-less widget rendering. Quickstart lists the runnable end-to-end checks.

## R15 – Other resolved details
- **Release page address**: `slug = slugify(version)`; on collision append `-<slugify(name)>`, then a numeric suffix; stored unique per workspace; old slugs return 404 (spec edge cases).
- **Release note on Issue**: new `release_note_json/html` (`JSONField`/`TextField`, 2,000 char limit on plain text) added to `Issue`; edits through the release editor go through a dedicated endpoint that bypasses project-membership checks **only** for this field and writes `IssueActivity` via the existing `issue_activity` task (FR-013). Searchable by adding the field to the existing issue search vector/query if present.
- **Item picker scope**: picker queries only projects the user is a member of; paste resolves workspace-wide by `(project.identifier iexact, sequence_id)`; links are parsed by host/workspace slug and rejected if workspace differs.
- **Events/metrics (FR-050)**: reuse the existing PostHog/analytics event helper where present; otherwise structured log events from the `plane.release` logger.
- **Webhook**: new event `release.published` added to webhook dispatch via `webhook_task` with the payload in `contracts/webhook-event.md`.
- **Concurrent note edit**: optimistic concurrency via `updated_at`/version in the PATCH body; mismatch returns 409 with current content.
