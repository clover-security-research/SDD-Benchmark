# Phase 0 Research: Releases & Public Changelog

All Technical Context unknowns are resolved below. Repo facts were checked in the codebase (e.g. `plane.utils.url_security`, `plane.utils.ip_address`, `apps/api/plane/celery.py`, `plane/space`, `apps/space/app/routes.ts`).

## R1 Feature flag / instance off-switch (FR-040, US8.4)
- **Decision**: Add instance configuration `ENABLE_RELEASES` (default `1`) in `utils/instance_config_variables/core.py`; a `ReleasesEnabledPermission` mixin on every releases/changelog view returns 404 when off; web hides the nav item using the instance config already loaded by the web app. Cloud beta gating (A16) is by the same flag set to `0` by default in cloud env.
- **Rationale**: The repo has no feature-flag service; `InstanceConfiguration` is the existing instance-admin-togglable mechanism.
- **Alternatives**: Env var only (not togglable by instance admin UI); new flag service (over-scope).

## R2 Where public endpoints live
- **Decision**: Anonymous/widget/feed/subscribe endpoints in `plane/space`, mounted at `/api/public/changelog/<workspace_slug>/...`; authenticated in `plane/app`; CI in `plane/api` (API-key auth, existing `X-API-Key` + permission checks as the key owner).
- **Rationale**: Mirrors the existing split; keeps auth classes per module and makes the "anonymous cannot reach preview" invariant structural.
- **Alternatives**: Single module with conditional auth (error-prone for leakage).

## R3 Public pages location & routing
- **Decision**: Render the changelog in `apps/space` (public SSR-less SPA app already served at `/spaces/`). Add routes `:workspaceSlug/changelog` and `:workspaceSlug/changelog/:slug` **before** `:workspaceSlug/:projectId` in `routes.ts` so `changelog` is not treated as a project id. Spec URLs `/{workspace}/changelog` are served by a Caddy rewrite in `apps/proxy` (`/{workspace}/changelog*` → space) and the API serves `/{workspace}/changelog/feed.xml` via a proxy rule to `/api/public/changelog/<slug>/feed.xml`; reserved workspace slugs collision is checked (slug `changelog` is a path segment under workspace, not a workspace slug, so no collision).
- **Rationale**: Reuses an existing public app and anonymous API client; no new deploy unit.
- **Alternatives**: Put it in `apps/web` (authenticated shell, wrong cache profile); new app (over-scope).

## R4 Snapshot as the only public source (FR-021, US4.5)
- **Decision**: On publish, `build_snapshot(release)` produces a sanitized JSON document (sections → entries with `html`, `audiences`, `image` rewrites) stored in `Release.snapshot` (JSONB) plus `snapshot_version`. All public endpoints, feed, email and widget read only this. Published edits (name/version/notes) rebuild the snapshot and bump `snapshot_version`; no work-item reads on public paths. Audience filtering is applied at read time from `audiences` stored in the snapshot.
- **Rationale**: Guarantees "published notes don't change when work items change" and removes live private data from public paths.
- **Alternatives**: Re-render live (violates FR-021); one row per entry (more joins; JSONB is enough for ≤ hundreds of entries).

## R5 Exactly-once publishing (FR-020, FR-022)
- **Decision**: Beat task `publish_due_releases` every `RELEASE_PUBLISH_BEAT_SECONDS` (default 60; implemented as a `schedule(run_every=timedelta(seconds=N))` entry like the existing `push-instance-metrics`) selects `status=scheduled AND publish_at<=now()`, and per release runs `publish_release(id)`: `transaction.atomic` + `select_for_update(skip_locked=True)` + status compare-and-set `scheduled|approved|draft → published`; the image copy happens **before** the CAS commit on a work copy and writes the snapshot in the same transaction, so a failure rolls back and leaves the release `scheduled` for retry (not half-published). `published_at` set by DB `now()`; due check uses `publish_at <= now()` so never early. Webhook `release.published` is enqueued in `transaction.on_commit`.
- **Rationale**: Row lock + CAS is race-safe across beat runs and workers without a new dependency. Beat granularity 60 s satisfies "within a minute" together with a 1 s due-window guard; default beat is intentionally ≤ 60 s minus task time (the beat task also uses `countdown` on `apply_async(eta=publish_at)` at schedule time for precise delivery, with the scan as the safety net).
- **Alternatives**: Per-release ETA only (lost on broker flush); advisory locks (less visible).

## R6 Email exactly-once (FR-029, US6.2)
- **Decision**: `ChangelogEmailDelivery(release, subscriber)` with a unique constraint, created with `get_or_create` before send, state `pending→sent`; task is idempotent and batches subscribers; retries skip `sent` rows. Targeted content is dropped by building email HTML from the public (audience-free) projection of the snapshot; if a release is wholly targeted, no email. Unsubscribe uses a signed, non-expiring token in `List-Unsubscribe` + `List-Unsubscribe-Post: List-Unsubscribe=One-Click` and a GET/POST endpoint that unsubscribes with no further steps. Confirmation tokens signed with `django.core.signing.TimestampSigner`, 48 h `max_age`. Subscribe responses are always the same 202 body (no enumeration) and rate-limited.
- **Alternatives**: Message-id dedupe at provider (not available across SMTP backends).

## R7 Caching vs preview vs audience (FR-027/028/035, A2)
- **Decision**: Three response classes: (a) **public anonymous** (no cookie, no widget identity): `Cache-Control: public, s-maxage=60, stale-while-revalidate=0` + `ETag`, identical for every anonymous reader, also stored in Redis keyed by `(workspace, snapshot_version, class)`; invalidated on publish/unpublish/archive/edit by deleting the key and bumping a workspace `changelog_epoch` (visibility ≤ 60 s even if only CDN caches). (b) **preview** (valid session of a workspace Member/Admin): `Cache-Control: private, no-store`, `Vary: Cookie`, never written to Redis. (c) **audience** (verified assertion present): `private, no-store`, never shared-cached. Widget key validated on every request (DB/Redis lookup of the current key hash; no cacheable response is returned before validation, and cached entries are keyed after validation). A request that carries a session cookie or assertion **always** bypasses class (a) cache — decided before the cache lookup.
- **Rationale**: Directly resolves the PRD's path-keyed caching flaw.
- **Alternatives**: Vary-only caching (CDNs differ in Vary support); token in path.

## R8 Identity assertions (FR-032, A3)
- **Decision**: Separate `identity_secret` stored encrypted (it must be recoverable to verify the HMAC) using the existing instance secret-encryption helper, shown to admins once per regeneration, independently regenerable from the widget key. Assertion = HS256 JWT `{uid,email,name,audiences[],iat,exp}`, `exp-iat ≤ 24h`, `exp` required, algorithm pinned (reject `none`), unknown audience keys ignored, any failure ⇒ anonymous. Widget sends it as `Authorization: Bearer` header per request (not cached).
- **Alternatives**: Signing with widget key (forgeable, rejected by A3).

## R9 Image copy (FR-036–039, A4)
- **Decision**: `release_image_copy.copy_images(release)` extracts `<img src>` from note HTML; skips Plane-hosted assets; for the rest uses `pinned_fetch_following_redirects` with `allowed_ips/allowed_hosts` built from the workspace `internal_image_hosts` (hosts, IPs and CIDR), max 5 hops, 30 s total, streaming via `read_capped_body` with `RELEASE_IMAGE_MAX_BYTES` (default 10 MB). Content type is detected by magic bytes (Pillow `Image.open().verify()`) restricted to PNG/JPEG/GIF/WebP; SVG and everything else rejected; stored with the **detected** content type as a `FileAsset` (`entity_type=RELEASE_NOTE_IMAGE`) and served via the existing asset path whose inline MIME allowlist (`settings` line ~616) already pins safe types. Failures keep the original URL, and log `{url,status,excerpt≤200B}` into `ReleasePublishLog`, never blocking publish.
- **Rationale**: SSRF helpers already close DNS rebinding and redirect pivots.
- **Alternatives**: New fetch client (duplicate security surface).

## R10 Cross-project note editing without project access (FR-013)
- **Decision**: A dedicated endpoint `PATCH /releases/<id>/items/<issue_id>/note/` authorizes by release role and updates **only** `Issue.release_note` (via `update_fields`), writing an `IssueActivity` (field `release_note`) and `ReleaseActivity`. No project-scoped permission class is used and no read endpoints on the issue are exposed. Item summaries returned by the release endpoints are a fixed projection (A12).
- **Alternatives**: Grant temporary project membership (violates FR-013).

## R11 Release note on Issue (FR-011)
- **Decision**: Add `release_note` (TextField, HTML, validated ≤ 2000 plain-text chars in serializer using `strip_tags`) and `release_note_stripped` to `Issue`; include in issue serializers, search (`issue_search.py`) and `issue_activities_task` field map. Editing in detail/peek uses the existing issue PATCH.
- **Alternatives**: Separate table (extra join on every issue fetch; spec says a field).

## R12 Version parsing & slugs (FR-003, edge cases)
- **Decision**: `^v?(\d+)\.(\d+)\.(\d+)$` stored as `version_major/minor/patch` nullable ints; sort by `(major,minor,patch)` desc with unparsed last by target date. `slug` = slugified version, with `-2`, `-3` suffix on clash, unique per workspace. A5: version may become patch only if `first_submitted_at IS NULL`; patch eligibility evaluated at publish with the current version.

## R13 Approval and owner constraints (FR-016/017, A14)
- **Decision**: Transition table enforced in `plane/utils/release_workflow.py` (pure functions, unit tested); owner cannot approve own release; owner/editor eligibility revalidated on membership change via a signal on `WorkspaceMember` save/delete that reassigns ownership to the earliest admin and removes ineligible editors.

## R14 Widget delivery
- **Decision**: Widget is a small script served from `apps/space/public/changelog-widget.js` that renders in a shadow DOM, follows `prefers-color-scheme` (A9), and calls `/api/public/changelog/<slug>/widget/*` with `X-Widget-Key`. Anonymous reactions: cookie/localStorage client id, throttled (DRF `SimpleRateThrottle` subclass in `plane/throttles`). Unread state: per-identified-user `ChangelogReadState` rows; anonymous unread in localStorage.

## R15 Metrics (FR-043)
- **Decision**: Emit structured log events (existing `plane.utils.logging`) for adoption/quality/reach/perf (publish duration, copy failures, widget loads); no new analytics store. PRD metric list not in repo; recorded as counters in logs for later export.

## R16 Observability / CI API (FR-010)
- **Decision**: `plane/api` v1: `POST /api/v1/workspaces/<slug>/releases/`, `POST .../releases/<id>/items/` (identifiers or ids), reusing the app-layer service functions so permission checks are identical to the key owner's.
