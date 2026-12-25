# Phase 0 Research: Releases & Public Changelog

All Technical Context unknowns are resolved below. No `NEEDS CLARIFICATION` remain. Decisions made without stakeholder input are marked *(assumed)*.

## R1. Where the feature lives
- **Decision**: Extend the existing Django project: models in `plane.db.models`, views in the existing `app` (session), `api` (API key) and `space` (public) packages, Celery tasks in `plane.bgtasks`.
- **Rationale**: Matches repo conventions; reuses auth, roles, webhooks, storage, email and Celery with no new service.
- **Alternatives**: separate changelog microservice (rejected: duplicated auth/storage, more ops for self-managed); new Django app (rejected: repo keeps all models in `db`).

## R2. Release status model and publish concurrency
- **Decision**: `Release.status` choices `draft|in_review|approved|scheduled|published|archived`. All transitions go through one service function using `select_for_update()` on the release row inside `transaction.atomic()`, and a conditional update (`WHERE status IN (...)`) so only one caller wins. Side effects (email, webhook, cache purge, activity) are enqueued with `transaction.on_commit` *only by the winner*, and each is additionally guarded by a persisted `published_at`/`announced_at` marker.
- **Rationale**: FR-024 / Story 5.9: "publish now" racing the scheduled beat must publish and notify exactly once. DB row lock is authoritative; Redis lock alone would not survive failover.
- **Alternatives**: Redis-only lock (rejected: not durable); unique constraint on a publish event row (kept as a secondary guard for `announced_at`).

## R3. Patch-release bypass cannot be gamed
- **Decision**: Persist `requires_review` (bool) on the release at **submit time** (computed from version + workspace approval setting) and at creation from `draft`. Version edits after submission never recompute it downward. A release returns to `draft` clears it; the next submit/publish recomputes. Patch fast path = version parses with `patch != 0` **and** that value is evaluated at the publish/schedule call from `draft` only. Edits that change the version in `in_review|approved|scheduled` keep the stored `requires_review`.
- **Rationale**: Spec Story 3.10 and FR-020.
- **Alternatives**: forbid version edits during review (rejected: FR-009 requires editable name/version at any time).

## R4. Scheduling
- **Decision**: Store `scheduled_at` (UTC) plus `schedule_timezone` (IANA name). Celery beat entry `release_schedule_task.publish_due_releases` runs every minute (`crontab(minute="*")`) and publishes releases with `status=scheduled AND scheduled_at <= now()`, so missed minutes are caught up (FR-023). Never publishes early because the predicate compares to `now()`. DST gaps/overlaps: resolve with `zoneinfo` using `fold=0` for overlaps and shifting forward to the first valid instant for gaps; the API returns the resolved instant and zone-local display for confirmation (Edge Cases).
- **Rationale**: Existing `celery.py` has a beat schedule; the minutely cadence meets SC-005 (99% within 60 s).
- **Alternatives**: per-release ETA tasks (rejected: lost on broker flush, hard to unschedule).

## R5. Snapshot and sanitisation
- **Decision**: On publish, render `ReleaseSnapshot` JSON: ordered sections → entries with `{entry_id, html, audience_keys[]}`, release name/version/published_at, and release-level audience keys. HTML is sanitised with `nh3` (already a dependency) using an allow-list (no script/iframe/style/event attributes, only `http(s)`/relative URLs, images only from Plane-hosted URLs after copy). Re-render on edits to notes, sections, audiences, name, version. Work-item edits alone never touch the snapshot. Public readers read only the snapshot row.
- **Rationale**: FR-025, Story 4.10, Edge case "scripts sanitised on publish".
- **Alternatives**: render on read (rejected: leaks later work-item edits, slower, breaks embargo guarantees).

## R6. Image copy (SSRF safety)
- **Decision**: Reuse `plane.utils.url_security.pinned_fetch_following_redirects` (resolve → validate → pin IP per hop, manual redirect following) with `max_redirects=5`, 30 s timeout, streamed read capped at the size limit (default 10 MB via new `RELEASE_IMAGE_MAX_BYTES` env/instance setting). Pass the workspace's *internal image hosts* (hostnames and CIDRs, resolved to an `allowed_ips` set per hop) into `resolve_and_validate`'s `allowed_ips`; the metadata address block (`169.254.169.254`, `fd00:ec2::254`, link-local, and instance metadata hostnames) stays in the non-overridable path. Type detection by **magic bytes** (PNG, JPEG, GIF, WebP; **SVG excluded**), never by `Content-Type`; store under a server-chosen extension and content type. Serve with `X-Content-Type-Options: nosniff` and `Content-Disposition: inline` only for the recognised raster types. Failures write a `ReleasePublishLog` row containing only URL, HTTP status/reason code; the response body is never recorded. Copies are keyed by `sha256(source_url)` per workspace so republish reuses them.
- **Rationale**: FR-027–031, SC-011. The helper already defeats DNS rebinding and per-hop redirects.
- **Alternatives**: Pillow decode to verify (rejected: new dependency and attack surface; magic-byte allow-list is sufficient for serving as `image/*` with `nosniff`); fetch in the web process (rejected: must run in Celery).
- **Verify during implementation**: confirm `is_blocked_ip` blocks the metadata ranges even when included in `allowed_ips`; add a test (SC-011). If not, add an explicit deny-list check ahead of the allow-list.

## R7. Dependencies already present
- **Decision**: `PyJWT==2.15.1` (identity tokens) and `nh3==0.2.18` (sanitiser) are already in `apps/api/pyproject.toml`. Atom feed is generated with the standard library (`xml.etree`/string builder with escaping) to avoid a new dependency. No new Python packages are required.
- **Rationale**: AGENTS.md prefers minimal dependency change; any addition would go through `uv add` + `uv.lock`.

## R8. Widget identity (key vs secret)
- **Decision**: `ChangelogSettings.widget_key` = `pcw_` + 32 hex (`secrets.token_hex(16)`), public, unique, used only to look up the workspace. `widget_signing_secret` = `secrets.token_urlsafe(48)`, stored encrypted if the repo's instance secret encryption helper exists, else as-is and never returned except to admins (shown once on regenerate; masked after). Token verified with `jwt.decode(..., algorithms=["HS256"], options={"require": ["exp", "sub"]})`; reject if `exp - now > 24h`, `alg=none`, or any error → anonymous. Audience claims are intersected with existing audience keys.
- **Rationale**: FR-041/043, SC-009 (forged tokens). Pinning `algorithms` prevents alg-confusion.
- **Alternatives**: single shared key (rejected in spec: any visitor could forge audiences).

## R9. Caching strategy (cache must never mix readers)
- **Decision**: Three response classes.
  1. **Neutral** (anonymous, no token, no preview cookie): `Cache-Control: public, s-maxage=30, stale-while-revalidate=0`; the ETag/URL includes `?v=<changelog_version>` where the version is a Redis counter per workspace bumped on publish/edit/archive/settings/key change; the widget key is in the path so regenerating it makes old paths 404 immediately (the key → workspace lookup is never cached at the origin beyond the request, and old-key paths return 404 uncached).
  2. **Reader-dependent** (valid identity token, any `Authorization`/`X-Plane-Widget-Token`, or preview session): `Cache-Control: private, no-store`, `Vary: Authorization, Cookie`.
  3. **Not found / disabled**: `no-store` for 404s that could change quickly.
  Widget serves identified readers' audience content from a **separate path** (`/…/entries/identified`) that is always `private, no-store`, so the edge never has to key on a header. The server computes the neutral entries set from the snapshot via a prebuilt per-release cache blob in Redis keyed by version.
- **Rationale**: FR-036/046, SC-006/007/008; avoids relying on `Vary` correctness at arbitrary CDNs.
- **Alternatives**: `Vary: Authorization` on one path (rejected: fragile, low hit ratio, CDN-dependent); cache by path only (rejected: the PRD flaw called out in the spec).

## R10. Preview
- **Decision**: Space pages detect the Plane session cookie client-side/server-side and call a *private* preview endpoint on the API (`/api/workspaces/<slug>/changelog/preview/...`, session-auth, membership required, Guests refused) returning unpublished releases rendered from live data with a `preview: true` flag. Never goes through public endpoints, always `private, no-store`, so the public response is byte-identical for everyone.
- **Rationale**: FR-037, Story 6.3.
- **Alternatives**: same URL with conditional content (rejected: cache poisoning risk).

## R11. Public URL/host layout
- **Decision**: Space app serves HTML at `/{workspace_slug}/changelog` and `/{workspace_slug}/changelog/{version-slug}` (new React Router routes, static `changelog` segment outranks the existing `:workspaceSlug/:projectId`). The feed is served by the API at `/api/public/workspaces/<slug>/changelog/feed.xml` and exposed at `/{workspace_slug}/changelog/feed.xml` through a proxy rewrite (Caddyfile + documented nginx equivalent in `apps/space/nginx`). `version-slug` is a slugified version, unique per workspace (DB constraint, excluding archived-with-deleted rows).
- **Rationale**: Matches FR-032/034 addresses; the proxy already fronts web/space/api (`/spaces/*` prefix handled by existing base-path config).
- **Alternatives**: feed route in Space SSR (rejected: XML responses belong to the API; keeps caching headers in one place).

## R12. Email
- **Decision**: New Celery task fans out in batches of 500 using existing `plane.utils.email`/Django email backend; one `ReleaseEmailDelivery(release, subscriber)` row per recipient with a unique constraint provides exactly-once semantics under retries. Confirmation tokens are random, stored hashed, expire after 48 h; at most one outstanding per address (unique partial constraint + replace-on-request). Unsubscribe uses a signed token in the URL: GET page with POST one-click (RFC 8058 `List-Unsubscribe` + `List-Unsubscribe-Post`). Subscribe responses are constant ("check your inbox") regardless of state. Throttles per IP and per address via `plane/throttles/changelog.py`.
- **Rationale**: FR-038–040, SC-013.

## R13. Cross-project paste resolution without leaks
- **Decision**: Parse input (identifiers like `WEB-1412`, case-insensitive, or `/{slug}/browse/WEB-1412/` or project-id URLs), normalise, dedupe, cap at 500 (reject whole request if more). Resolve with two batched queries (project identifier → project; then `(project, sequence_id)` → issue) over the workspace, then **filter to projects visible to the user** (member of project, or project is public to workspace members under Plane's existing rules). Anything not visible is returned as `unknown`, indistinguishable from nonexistent. Response: `{added, already_present, unknown[]}`. Single transaction → no partial import.
- **Rationale**: FR-005/006, SC-002. The *picker* is limited to projects the user belongs to (FR-004).

## R14. Release note on Issue
- **Decision**: Add `Issue.release_note_html` (TextField, default `""`) plus a plain-text `release_note_stripped` for search; validate ≤ 2,000 characters of *text* (not HTML) in the serializer; sanitise via existing `validate_html_content`. Edits go through the existing issue update path so `issue_activities_task` records them; the release editor's endpoint calls the same service as the actor, bypassing project-membership checks only for this field and only for release owner/editors/admins.
- **Rationale**: FR-012/014. Nullable-free defaulted column; no backfill (FR-057). Added as a regular column rather than a related table to keep issue list queries untouched.
- **Alternatives**: separate `IssueReleaseNote` table (rejected: needed in peek/detail on every fetch, complicates activity and search).

## R15. Feature flag
- **Decision**: Instance-level switch through the existing instance configuration (`InstanceConfiguration` key `IS_RELEASES_ENABLED`, default on for self-managed) and a workspace-level enablement for Cloud beta rollout via the existing licensing/feature mechanism for workspaces. Web hides nav and API returns 404 when off; public surfaces return `404`.
- **Rationale**: FR-054. *(assumed)* exact Cloud flag backend is outside this repository; the plan defines a single `is_releases_enabled(workspace)` helper so rollout logic is swappable.

## R16. Feedback into intake
- **Decision**: Create an `Issue` + `IntakeIssue` in the configured feedback project via the existing intake service path, title `Feedback on <release> — <entry>` (truncate to field limit), `external_source="changelog_widget"`, requester name/email stored in the intake issue's `extra` data, release linked through a `ReleaseItem`-free link (stored as `external_id = release_id` and a link in the description). Text limit 2,000 chars, HTML-escaped. Throttled per reader and per workspace.
- **Rationale**: FR-045; reuse of intake avoids a parallel inbox.

## R17. Widget bundle
- **Decision**: New workspace package built with esbuild/Vite library mode to a single IIFE, no framework, Shadow DOM for style isolation, `async` loading, target ≤ 20 KB gzip enforced by a build check, `prefers-color-scheme` for light/dark. Served as a static asset from the Space/API static path with long cache and hashed filename referenced by the snippet (`/spaces/widget/v1.js`, versioned).
- **Rationale**: FR-047, Story 8.10.
- **Alternatives**: reuse React app (rejected: size).

## R18. Metrics (FR-056)
- **Decision**: Use the existing instance telemetry/PostHog pathway for server events; page views/feed fetches/widget opens counted at the API with Redis counters rolled up daily into `ReleaseMetricDaily` (workspace, date, metric, value). Edge timings and cache hit ratio come from the proxy/CDN, documented in quickstart. Email opens use a tracking pixel only if enabled (*assumed* off by default for privacy; counted when on).

## R19. Instance image limit and host list
- **Decision**: `RELEASE_IMAGE_MAX_BYTES` env var (default 10485760). Internal hosts stored on `ChangelogSettings.internal_image_hosts` as a JSON list of validated strings (hostname or CIDR), max 100 entries.

## R20. Authorization
- **Decision**: New `plane/app/permissions/release.py` with helpers `is_workspace_member_not_guest`, `can_edit_release`, `is_approver`, `can_archive`; every view uses them. Guests get 404 (not 403) on release endpoints to avoid revealing the feature. API-key views reuse the same helpers with the key's user.
