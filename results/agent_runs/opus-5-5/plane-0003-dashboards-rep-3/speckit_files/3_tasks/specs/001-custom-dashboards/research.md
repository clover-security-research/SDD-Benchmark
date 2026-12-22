# Research: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: `001-custom-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every unknown raised while filling the Technical Context and records the
design decisions taken without a product/engineering reviewer (nobody was available to answer
questions; each decision below is the planner's informed choice and is open to revision in
`/speckit-clarify` or review).

Findings about the existing codebase are cited with repository paths so tasks can build on them.

---

## R-01 Workspace-level `dashboards` feature flag (FR-046)

**Finding**: The spec assumes an "existing workspace feature-flag mechanism". None exists. There is
no `FeatureFlag` model or decorator; `Workspace` has no features field; project features are plain
booleans on `Project` (`apps/api/plane/db/models/project.py:95-102`) and are mostly gated in the
frontend only. The frontend has no feature-flag system either (gating is role-based through
`access` arrays in `packages/constants/src/workspace.ts`).

- **Decision**: Add a small, generic `WorkspaceFeature` model (`workspace`, `key`, `is_enabled`)
  with a backend helper `is_workspace_feature_enabled(workspace_id, key)` (Redis-cached 30 s,
  invalidated on write) and a DRF permission class `WorkspaceFeatureEnabled("dashboards")` applied
  to every dashboard endpoint (app, public, embed, unsubscribe) and checked by every Celery task.
  When no row exists, the default comes from instance configuration key
  `DASHBOARDS_ENABLED_BY_DEFAULT` (default `"0"` on Cloud during beta, `"1"` for self-managed 1.13).
  Instance admins toggle per-workspace rows from the admin app; the web app learns the state from the
  workspace payload (`features.dashboards`).
- **Rationale**: Backend enforcement is required by FR-046 ("all endpoints … unavailable"), which a
  frontend-only gate cannot give. A generic key/value model avoids adding a dashboards-specific column
  to `Workspace` and can be reused by later rollouts.
- **Alternatives considered**: (a) boolean column on `Workspace` – simpler but one migration per
  future flag; (b) instance-wide env var only – cannot do the design-partner beta; (c) external flag
  service (LaunchDarkly/Unleash) – new infrastructure dependency, unavailable on self-managed.

## R-02 Workspace activity feed (FR-049)

**Finding**: There is no workspace-level activity feed; only `IssueActivity`
(`apps/api/plane/db/models/issue.py:415`) written by `bgtasks/issue_activities_task.py`.

- **Decision**: Add `WorkspaceDashboardActivity` (workspace, dashboard (nullable, SET_NULL so
  deleted-dashboard entries remain), verb, field, old/new value, actor, epoch) written by a Celery
  task `dashboard_activity.delay(...)` mirroring the `issue_activity` pattern. Expose it read-only at
  `GET /api/workspaces/<slug>/dashboard-activity/` (workspace admins) and per dashboard to
  owner/editors, rendered in *Settings → Dashboards → Activity* and the dashboard's *Activity*
  side panel. Activity rows never contain external-metric secrets or URLs.
- **Rationale**: Delivers FR-049 without inventing a cross-cutting workspace feed in this feature;
  the model shape is compatible with a future generic workspace feed (it can be migrated or unioned).
- **Alternatives considered**: Generic `WorkspaceActivity` model for all entities – out of scope, larger
  blast radius; reusing `IssueActivity` – requires an issue/project FK, wrong shape.

## R-03 Data model location and naming collisions

**Finding**: Legacy names are taken: `apps/web/store/dashboard.store.ts`,
`apps/web/services/dashboard.service.ts`, `packages/types/src/dashboard.ts`,
`packages/services/src/dashboard/`, `UserWorkspaceDashboardEndpoint`, route
`users/me/workspaces/<slug>/dashboard/`; legacy DB tables `dashboards`, `widgets`,
`dashboard_widgets` were created by migration `0054` (models later renamed to `Deprecated*`).

- **Decision**: Use the prefix `WorkspaceDashboard*` for models and `workspace_dashboard*` for tables,
  `workspace-dashboard` for TS files/folders, `workspaceDashboards` for the store, and the URL segment
  `/dashboards/` (plural) for new routes. Models go in a new module
  `apps/api/plane/db/models/workspace_dashboard.py`.
- **Rationale**: Avoids table-name clashes with any leftover legacy tables and ambiguity in imports.
- **Alternatives considered**: Reusing/renaming the deprecated tables – they carry different semantics
  and may still hold data on old instances.

## R-04 Visibility rule and computation for Plane-data widgets (FR-013, FR-015)

**Finding**: Workspace Analytics restricts by active project membership via
`get_analytics_filters()` (`apps/api/plane/utils/date_utils.py:125`) and builds charts with
`build_analytics_chart()` (`apps/api/plane/utils/build_chart.py:153`), which supports x-axis/group-by
on states, state groups, labels, assignees, cycles, modules, priority, created/completed date, but
only the `WORK_ITEM_COUNT` measure. Analytics does **not** apply guest scoping; the guest rule used
by workspace views (`WorkspaceViewIssuesViewSet._get_project_permission_filters`,
`apps/api/plane/app/views/view/base.py:176-197`) is: role 5 sees all issues only if
`project.guest_view_all_features`, otherwise only issues it created; roles > 5 see all.

- **Decision**: Introduce a `VisibilityScope` value object computed per request:
  `full_projects` (viewer is active admin/member, or guest with `guest_view_all_features`) and
  `own_only_projects` (guest without `guest_view_all_features`, scoped to `created_by = viewer`).
  Both are intersected with the widget's projects and filtered to non-archived, non-deleted
  projects. The widget queryset is `Issue.issue_objects` (excludes drafts/archived/triage like
  workspace views) filtered by `Q(project_id__in=full) | Q(project_id__in=own_only, created_by=viewer)`.
  This is the "same rule Analytics applies" plus the guest rule the spec requires (FR-015, US2-AS2).
  Computation lives in a new service module `apps/api/plane/utils/dashboards/compute.py` that reuses
  `build_analytics_chart` helpers and adds:
  - measure `ESTIMATE_POINTS`: `Sum(Cast("estimate_point__value", FloatField()))` restricted to
    numeric (points-type) estimates; non-numeric estimates are ignored;
  - measure `CYCLE_PROGRESS`: per cycle, `completed / total` issues (state group `completed`),
    returned as a percentage; only valid with x-axis `CYCLES` or for Number widgets (single
    current-cycle-average);
  - Table widget: ordered queryset limited to 50 rows with allow-listed columns.
  Category labels (state/label/cycle/module names) are produced only from rows the scope returns, so
  hidden projects never contribute names (edge case "no zero-padded categories").
- **Rationale**: Reuses the tested chart builder; makes the scope an explicit, hashable object for
  caching (R-05) and for owner-scoped renders (public/digest).
- **Alternatives considered**: Calling the analytics endpoints from the frontend per widget – no guest
  scoping, no server-side caching, unusable for digests/public pages.

## R-05 Result caching and reuse keyed on effective visibility (FR-016, FR-019, SC-002–SC-004)

- **Decision**: Cache widget results in Redis (django-redis, `apps/api/plane/settings/common.py:295`)
  under
  `wdash:{widget_id}:{config_version}:{filters_hash}:{scope_fingerprint}:{audience}`, TTL 6 minutes,
  where
  - `config_version` increments on every widget config save (FR-019: new config ⇒ new key);
  - `filters_hash` = SHA-256 of the canonicalised effective filters (saved defaults merged with the
    viewer's personal filters);
  - `scope_fingerprint` = SHA-256 of the canonical `VisibilityScope` *restricted to the widget's
    projects* (sorted full project ids, sorted own-only project ids **plus the viewer id** when
    own-only is non-empty, because guest-own results are per person);
  - `audience` ∈ `app` | `public` | `digest` so owner-computed public/digest results are never served
    in the app and vice versa (FR-016, US6-AS7), even when fingerprints coincide.
  The scope is recomputed on every request from `ProjectMember` (one indexed query per request), so
  membership changes take effect on the next load (FR-005, US2-AS8); only the *result* is cached.
  Most viewers of a team dashboard are full members of the same projects, so they share a fingerprint
  – the basis for the SC-003 ≥ 90 % reuse target.
  A background refresher (R-07) pre-computes the scopes seen in the last 60 minutes, stored per widget
  in a Redis sorted set `wdash:scopes:{widget_id}` (member = serialized scope, score = last-seen time;
  capped at 50 most recent). The stored scope contains project ids and, for own-only scopes, a user
  id; no results or names.
- **Rationale**: Satisfies FR-016 exactly (reuse only when effective visibility is identical) while
  meeting the reuse target in the common case. The existing `cache_response` decorator
  (`apps/api/plane/utils/cache.py:25`) keys by user and path and is disabled when `DEBUG` is on, so it
  is not suitable; an explicit cache service is used instead (tests run it against `mock_redis`).
- **Alternatives considered**: Per-user cache (correct but defeats SC-003); PRD's key without viewer
  identity (violates FR-016); materialised aggregate tables (heavy, premature).

## R-06 Response shape and preventing data leaks to viewers/public (FR-023, FR-041)

- **Decision**: Three explicit serializer families instead of one detail payload:
  - `DashboardEditorSerializer`/`WidgetEditorSerializer` (owner/editors): full config; external
    `header_value` replaced by `has_header_value: bool`; inaccessible project ids replaced by a
    count `hidden_project_count` + opaque placeholder tokens so the editor can preserve them (FR-014).
  - `WidgetViewerSerializer` (viewers): type, title, layout, Plane-data presentation options (chart
    kind, axis labels) but **no** external URL/header name/JSON path/error excerpt; external state is
    `{value, unit, sparkline, stale_since}`.
  - `PublicWidgetSerializer` (public/embed): presentation + aggregated `data` only; table widgets
    return `{row_count}`; assignee groups return `display_name` only; no ids of work items, projects,
    users, labels or states are returned (categories are keyed by positional index + display label;
    state groups/priorities use their fixed enum keys).
  Each public response is validated in tests by a "forbidden keys" assertion (SC-007).
- **Rationale**: Making the safe shape the only shape per audience removes the PRD's single
  detail-payload leak path.
- **Alternatives considered**: One serializer with `fields=` trimming – easy to regress silently.

## R-07 Background refresh and external-metric scheduling (SC-004, FR-020)

**Finding**: Celery beat uses `django_celery_beat.schedulers.DatabaseScheduler`, schedule in
`apps/api/plane/celery.py:46-103`; task modules must be listed in `CELERY_IMPORTS`
(`apps/api/plane/settings/common.py:395`); one default queue (RabbitMQ).

- **Decision**:
  - Beat entry `dashboard_refresh_tick` every 5 minutes: selects dashboards with
    `last_opened_at >= now - 24h` (index on `last_opened_at`), fans out
    `refresh_dashboard_widgets.delay(dashboard_id)` in chunks of 200 so a full cycle for 20,000
    dashboards spreads across workers (SC-004). Each task recomputes the recently seen scopes (R-05)
    and the owner's `public` scope if public access is on.
  - Beat entry `external_metric_tick` every minute: selects external widgets whose
    `next_fetch_at <= now` (5/15/60-minute intervals), dispatches `fetch_external_metric.delay(id)`
    with `soft_time_limit=20`. Fetches are never performed on the request path except
    *Test connection* and the save-time check.
  - Beat entry `dispatch_due_digests` every minute (R-10).
  - New Celery task routes: `queue="dashboards"` for refresh/fetch/digest tasks so they cannot starve
    existing tasks; worker entrypoint consumes `-Q celery,dashboards` by default (documented for
    self-managed; no new container required).
- **Rationale**: Matches existing beat conventions; per-dashboard fan-out bounds task size.
- **Alternatives considered**: Refresh on read only (fails SC-003 at Monday peak); per-widget periodic
  tasks in `django_celery_beat` (20k+ rows of schedule, heavy beat DB churn).

## R-08 External metric outbound fetch safety (FR-024–FR-028, SC-008)

**Finding**: `apps/api/plane/utils/url_security.py` already provides `pinned_fetch` and
`pinned_fetch_following_redirects` (resolve-once, validate, pin to IP literal, manual redirect
following with per-hop re-validation, `max_redirects=5`, no proxies) plus `read_capped_body()`;
`apps/api/plane/utils/ip_address.py` blocks loopback/private/link-local/CGNAT/NAT64/6to4/Teredo etc.
Gaps for this feature:
1. `pinned_fetch_following_redirects` sends the **same** `headers` to every hop – violates
   "header only to the originally configured host".
2. `allowed_ips` bypasses *all* blocking for matching IPs, so an over-broad allowlist could include
   loopback/link-local.
3. `allowed_hosts` makes a host fully trusted (skips IP checks) – unsuitable for workspace-admin input.
4. `localhost` name is not explicitly rejected before resolution.

- **Decision**:
  - Extend `pinned_fetch_following_redirects` with an optional `origin_only_headers` dict: these
    headers are added only on hops whose (scheme, host, port) equals the original URL's origin
    (backwards compatible; existing callers unchanged). Downgrade https→http on any hop is refused
    when `origin_only_headers` is set.
  - New module `apps/api/plane/utils/dashboards/external_fetch.py` wraps it: rejects non-http(s),
    `localhost`/`*.localhost`, and userinfo in URL; computes `allowed_ips` =
    (workspace internal CIDRs ∩ operator-permitted ranges) minus never-permittable ranges
    (`127.0.0.0/8`, `::1/128`, `169.254.0.0/16`, `fe80::/10`, `fd00:ec2::254/128`, `0.0.0.0/8`,
    `::/128`, multicast); workspace *host* entries are **not** passed as `allowed_hosts` – they only
    allow the operator-permitted ranges for that hostname, and the resolved IP is still checked;
    timeout 10 s (connect+read), `stream=True` + `read_capped_body(max_bytes=1 MiB, max_seconds=10)`;
    `Accept: application/json`; parses JSON and evaluates the JSON path.
  - JSON path: a restricted dotted/bracket syntax (`$.data.result[0].value[1]`) implemented in-house
    (no expression evaluation, max depth 32); result must be int/float or a numeric string.
  - Instance switch `ENABLE_EXTERNAL_METRIC_WIDGETS` checked at save, test and fetch time (FR-028).
  - Test connection: owner/editor only, DRF throttle `DashboardTestConnectionThrottle` 10/min/user,
    returns status code + first 4 KB of body decoded as UTF-8 with replacement; never returns
    response headers.
- **Rationale**: Reuses the hardened client (webhooks/link previews) and closes the four gaps.
- **Alternatives considered**: Egress proxy (smokescreen) – strongest but new infrastructure for
  self-managed; reusing `WEBHOOK_ALLOWED_IPS` – conflates two operator decisions.

## R-09 Write-only header secret storage (FR-021, FR-022, FR-011)

**Finding**: `apps/api/plane/license/utils/encryption.py` exposes `encrypt_data`/`decrypt_data`
(Fernet with a key derived from `SECRET_KEY`), already used for encrypted instance configuration.

- **Decision**: Store `header_value_encrypted` (TextField) on the widget's external config table using
  `encrypt_data`; decrypt only inside `external_fetch`. Serializers expose `has_header_value`; input
  accepts `header_value_action ∈ {keep, replace, clear}` + `header_value`. On update, if the parsed
  origin (scheme, host, port) of `url` changes and action is `keep`, the stored value is cleared and
  the save is rejected with `header_value_required` if `header_name` is non-empty (FR-022). Duplicate
  copies everything except `header_value_encrypted` and sets `credentials_required = true` when a
  header name exists (FR-011, US5-AS7). Logging: `header_value` is added to the API request-log
  redaction list, and activity rows never record it.
- **Rationale**: Uses an existing primitive; no new key management.
- **Alternatives considered**: Separate secrets table/KMS – not available on self-managed.

## R-10 Digest scheduling, timezones and delivery (FR-029–FR-037, SC-006)

**Finding**: Email tasks use `get_email_configuration()` + `EmailMultiAlternatives` with HTML
templates under `apps/api/templates/emails/` and the attachment pattern in
`bgtasks/analytic_plot_export.py:86`. No shared send helper. `pytz` is a dependency; Python 3.12
ships `zoneinfo`.

- **Decision**:
  - Store `next_run_at` (UTC) per digest; compute with `zoneinfo` from (frequency, weekdays, day of
    month, local time, IANA tz). Monthly day > month length ⇒ last day of month. DST gap ⇒ the next
    valid local time (e.g. 02:30 → 03:00); DST overlap ⇒ first occurrence (`fold=0`).
  - Beat `dispatch_due_digests` every minute: `SELECT … WHERE next_run_at <= now AND is_paused = false
    FOR UPDATE SKIP LOCKED LIMIT 500`, advance `next_run_at` in the same transaction, then
    `send_digest.delay(digest_id, trigger="scheduled", run_at)`. Idempotency: a
    `WorkspaceDashboardDigestSend` row with a unique `(digest, scheduled_for)` prevents double sends.
  - `send_digest` computes **one** snapshot: audience `digest`, scope = owner scope ∩ author's
    project memberships (author = `last_saved_by`), saved filters only (FR-031). Renders images once,
    then sends one email per recipient (individual unsubscribe link) via a single SMTP connection;
    per-recipient failures are logged and do not block others.
  - Pause conditions evaluated at dispatch and at send: dashboard deleted, owner not active workspace
    admin/member, feature flag off ⇒ mark `paused_reason` and skip (FR-036).
  - *Send now*: Redis `SET NX EX 300` on `wdash:digest:sendnow:{id}` ⇒ 429 if present (FR-034).
  - A shared helper `apps/api/plane/utils/dashboards/mailer.py` wraps the repeated connection setup.
  - Email headers: `List-Unsubscribe` + `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
- **Rationale**: Minute-granularity beat + skip-locked meets the 2-minute SLA (SC-006) and is safe with
  multiple beat/worker instances.
- **Alternatives considered**: One `django_celery_beat.PeriodicTask` per digest – crontab cannot
  express "last day of month" or per-digest IANA tz well and churns the beat DB.

## R-11 Digest images (FR-030)

**Finding**: No server-side charting or image library in `apps/api/pyproject.toml`; no headless
browser in `apps/live`.

- **Decision**: Add `matplotlib` (Agg backend, no system deps beyond wheels) to `apps/api` main
  dependencies via `uv add`, and render light-theme PNGs (bar, line, pie/donut, number tile, table
  preview) in `apps/api/plane/utils/dashboards/render_png.py`, using the same palette constants as
  `packages/constants/src/chart.ts` (copied into a Python constant with a sync test). Images are
  attached as inline `multipart/related` parts (`cid:`) – not remote URLs – so no public image hosting
  and no tracking pixels. Table widgets also get a CSV attachment (≤ 50 rows, same columns).
- **Rationale**: Runs inside the existing Celery worker; deterministic; no browser to sandbox.
- **Alternatives considered**: Headless Chromium rendering of the real React widgets (pixel-identical
  but heavy, new sandboxing surface, poor fit for self-managed); SVG in email (unsupported by Gmail/
  Outlook); QuickChart-style external service (sends data to a third party).

## R-12 Unsubscribe links (FR-035)

- **Decision**: Each `WorkspaceDashboardDigestRecipient` row (member or external) gets a random
  32-byte URL-safe token; only its SHA-256 is stored (`unsubscribe_token_hash`, unique). Link:
  `{WEB_URL}/spaces/dashboards/unsubscribe/{token}` (space app). GET renders a confirmation page
  (scanners pre-fetching links do not unsubscribe); POST to
  `POST /api/public/dashboard-digests/unsubscribe/{token}/` sets `unsubscribed_at`. RFC 8058 one-click
  POST hits the same API. Tokens do not expire and identify exactly one recipient of one digest.
  Response reveals only the digest subject and the masked address.
- **Rationale**: Unguessable, per-recipient, no sign-in, safe against link scanners.
- **Alternatives considered**: Signed JWT (tokens are reversible to claims and harder to revoke per
  recipient).

## R-13 Public page, embed tokens and revocation within 60 s (FR-038–FR-045, SC-005, SC-009)

**Finding**: `DeployBoard` (`apps/api/plane/db/models/deploy_board.py`) gives a unique `anchor`
(`uuid4().hex`), entity types via `entity_name`; `is_disabled` exists but **no non-test code checks
it**. Public API is mounted at `api/public/` (`plane/space/urls/`). The space app (React Router,
SSR) serves `issues/:anchor`; it sets no `X-Frame-Options`/CSP, while web/admin Caddyfiles set
`X-Frame-Options DENY` and Django's `XFrameOptionsMiddleware` defaults to DENY.

- **Decision**:
  - Add `("dashboard", "Dashboard")` to `DeployBoard.TYPE_CHOICES`. Turning public access on creates a
    `DeployBoard(entity_name="dashboard", entity_identifier=dashboard.id)`; turning it off soft-deletes
    it; *Rotate link* replaces `anchor` with a new `uuid4().hex`. `WorkspaceDashboard.public_generation`
    (int) increments on off/rotate.
  - Embed token = PyJWT HS256 (PyJWT already a dependency) signed with a key derived as
    `HMAC(SECRET_KEY, "plane.dashboard-embed.v1")`; claims `{v:1, did, wid, gen, iat, exp=iat+365d,
    aud:"plane-dashboard-embed"}`. Verification checks signature, `aud`, `exp`, then that `gen` equals
    the current share state.
  - **Share state cache**: `wdash:share:{dashboard_id}` in Redis = `{enabled, anchor_hash, gen,
    workspace_id, owner_active, feature_on, ws_allow_public, instance_allow_public}`, TTL 30 s, and
    explicitly **deleted** on every state-changing event (toggle, rotate, delete, workspace/instance
    setting change, owner removal signal, feature flag change). Worst case staleness = 30 s ≤ 60 s
    (SC-009), while an embed load needs only JWT verify + one Redis GET + cached widget results
    (SC-005).
  - Public endpoints: anonymous, `PublicDashboardThrottle` 120/min per client IP per dashboard (uses
    DRF `get_ident`, honouring the existing `NUM_PROXIES` setting). Any failure returns an identical
    `404 {"error": "dashboard_not_shared"}` with no name/data.
  - Public/embed widget data is computed with audience `public` under the owner's scope; the owner's
    scope is the owner's project memberships (FR-040, US6-AS7).
  - Space routes: `dashboards/:anchor` (public page) and `embed/dashboards/:token` (embed). Only the
    embed route sends `Content-Security-Policy: frame-ancestors *` (and no `X-Frame-Options`); the
    public page keeps the default (no framing header today → add `frame-ancestors 'self'`). Embed
    HTML is served with `Referrer-Policy: no-referrer` so the token does not leak via referrers.
  - Embed code = `<iframe src="{SPACE_BASE_URL}/embed/dashboards/{token}" …>` returned by
    `POST …/dashboards/<id>/embed-code/` (owners/editors, only while public).
- **Rationale**: Reuses the publish/anchor model as the spec requires, while closing the
  self-contained-token revocation gap with a short-TTL, actively invalidated share state.
- **Alternatives considered**: Storing each embed token in DB (lookup on every load, still needs cache);
  long-lived tokens without generation (cannot be revoked – rejected by spec).

## R-14 Permissions model (FR-001–FR-006)

**Finding**: `allow_permission(allowed_roles, level="WORKSPACE")` (`apps/api/plane/app/permissions/
base.py:19`) checks workspace role per request; `BaseViewSet.initial` requires restrictive
permission classes or explicit action definitions.

- **Decision**: A single policy module `apps/api/plane/app/permissions/workspace_dashboard.py` with
  `DashboardAccess.resolve(user, dashboard) -> EffectiveRole` (owner | editor | viewer |
  ws_admin_manage_only | none), computed per request from `WorkspaceMember` (active, role) and
  `WorkspaceDashboardMember`, implementing the FR-005 matrix as a table of action → allowed roles.
  Editors whose workspace role dropped to guest are treated as viewers (edge case). Owners who are no
  longer active members are treated as none. Views call `self.require(action)`; denial returns 404
  (not 403) for anything below "view" to avoid revealing existence (FR-006).
- **Rationale**: One tested truth table; per-request evaluation meets FR-005.
- **Alternatives considered**: Spreading `allow_permission` decorators + ad-hoc checks per view.

## R-15 Frontend grid, charts, PNG export, presentation mode

**Finding**: Charts are recharts wrappers in `packages/blocks/src/charts/*` (exported as
`@plane/blocks/charts/*`); the only DnD library is `@atlaskit/pragmatic-drag-and-drop`; no grid
layout or DOM-to-image library; apps/web has no test setup; `packages/blocks` has Vitest (unit +
jsdom); `CHART_COLOR_PALETTES` reference missing `dashboards.widget.color_palettes.*` i18n keys.

- **Decision**:
  - Add `react-grid-layout` (12 columns, drag + resize, collision handling) to the pnpm catalog and
    `apps/web` only (editing happens only in web).
  - Shared, read-only widget renderers in `packages/blocks/src/workspace-dashboard/` (Number, Bar, Line,
    Pie/Donut, Table, External, frame with menu, stale badge, empty state) used by both web and space
    so public pages use "the same widget presentation" (FR-040). They take typed data props; no
    data fetching inside.
  - PNG export with `html-to-image` (added to the catalog, used by `packages/blocks`), rendering the
    widget frame in light/dark as on screen.
  - CSV download is server-generated (`GET …/widgets/<id>/csv/`) so the visibility rule applies
    (FR-017), not built client-side.
  - Presentation mode: web route `/:workspaceSlug/dashboards/:dashboardId/present` with no app chrome,
    Fullscreen API, SWR `refreshInterval: 300_000`; a 404/403 response switches to an access-denied
    state (edge case).
  - Drill-in: navigate to the workspace views work-item list with filters
    (`project`, `state`/`priority`/`labels`/… from the clicked segment + effective dashboard filters)
    — the existing workspace view list already applies the guest rule.
  - Add the missing `dashboards.*` i18n keys to `en` and all locales (translate skill), including
    the palette keys already referenced.
- **Rationale**: Maximises reuse; puts testable logic where Vitest already runs.
- **Alternatives considered**: Building drag/resize on pragmatic-drag-and-drop (much more custom code
  for resize/collision); client-side CSV (would need full work-item payloads in the browser).

## R-16 Instance and workspace settings (FR-026, FR-047, FR-048)

**Finding**: Instance settings live in `InstanceConfiguration` with defaults in
`apps/api/plane/utils/instance_config_variables/core.py`, read via `get_configuration_value`, edited
by the admin app through `PATCH /api/instances/configurations/`; `TInstanceConfigurationKeys` in
`packages/types/src/instance/base.ts:81`. Webhook allowlists are env-only (`WEBHOOK_ALLOWED_IPS`).
Workspace settings registry: `packages/constants/src/settings/workspace.ts` with an empty `FEATURES`
category.

- **Decision**:
  - New instance keys (category `DASHBOARDS`): `ENABLE_PUBLIC_DASHBOARDS` ("1"),
    `ENABLE_EXTERNAL_METRIC_WIDGETS` ("1"), `DASHBOARD_PERMITTED_INTERNAL_RANGES` ("" = none),
    `DASHBOARDS_ENABLED_BY_DEFAULT`. Ranges are validated on PATCH: valid CIDRs, never overlapping
    the never-permittable ranges (R-08). Exposed to the web app as `IInstanceConfig` booleans
    `is_public_dashboards_enabled`, `is_external_metric_widgets_enabled`,
    `has_dashboard_internal_ranges` (no ranges themselves).
  - Admin app page *Dashboards* (`apps/admin/app/(all)/(dashboard)/dashboards/page.tsx`) with two
    switches, a ranges textarea, and per-workspace feature toggles.
  - Workspace `WorkspaceDashboardSetting` (one per workspace): `allow_public` (default true),
    `digest_sender_name`, `internal_sources` (list of `{kind: cidr|host, value}`) — managed under
    *Settings → Dashboards* (FEATURES category), workspace admins only. Entries outside operator ranges
    are rejected on save with an explanation; if operator ranges are empty the section is shown as
    unavailable (FR-026).
  - Digest sender name is applied as the display name only (`"{name} via Plane" <EMAIL_FROM>`), never
    changing the sending address (prevents spoofing), max 64 chars, no CR/LF.
- **Rationale**: Follows the existing admin/configuration and settings-registry patterns.

## R-17 Concurrency on widget saves (edge case "two editors save the same widget")

- **Decision**: Optimistic concurrency with `config_version`: PATCH must include the
  `config_version` the client loaded; mismatch ⇒ `409 {"error": "widget_changed", "current": …}`.
  The client shows "This widget changed since you opened it" and offers reload. Layout updates use a
  dashboard-level `layout_version` with last-write-wins for positions (positions are low-risk) but the
  same 409 signal so the UI can refresh. (Spec says "last save wins and the other editor is told":
  the first save wins the version, the second editor is told and can re-apply — the closest safe
  interpretation; recorded as a decision.)
- **Alternatives considered**: Silent last-write-wins (other editor never told); real-time co-editing
  via `apps/live` (out of scope for v1).

## R-18 Observability (FR-051)

- **Decision**: Emit OpenTelemetry metrics (the API already depends on `opentelemetry-*`):
  `dashboards.widget.compute_ms` (histogram, by widget type), `dashboards.widget.cache_hit`
  (counter, hit/miss, audience), `dashboards.refresh.cycle_ms`, `dashboards.external.fetch`
  (counter by outcome) and `dashboards.external.fetch_ms`; adoption counters
  (`dashboards.created`, `dashboards.digest.sent`, `dashboards.embed.load`) plus a weekly
  viewers distinct count via a Redis HyperLogLog per dashboard per ISO week
  (`wdash:viewers:{id}:{yyyy-ww}`). Instance telemetry push (`license.bgtasks.telemetry_metrics`)
  gains aggregate counts (dashboards, public-on count) only — no names.

## R-19 Testing approach

**Finding**: pytest with markers `unit`, `contract`, `smoke`; fixtures in `apps/api/plane/tests/
conftest.py`; contract tests under `tests/contract/app/` and `tests/contract/api/`; Vitest in
`packages/blocks` (node + jsdom) and `packages/services`; no tests in `apps/web`/`apps/space`.

- **Decision**:
  - Backend contract tests per endpoint group (`tests/contract/app/test_workspace_dashboard_*.py`,
    `tests/contract/space/test_public_dashboard_*.py`), including a permission-matrix test generated
    from the FR-005 table and leak tests asserting forbidden keys on every public/embed/viewer
    response (SC-007).
  - Unit tests: scope/fingerprint, compute per measure/axis, schedule calculation (DST, day 29–31),
    JSON path, external fetch (mock resolver: loopback, metadata, rebinding between save and fetch,
    redirect to private, header stripping on cross-origin redirect, 1 MB cap, timeout) (SC-008),
    embed token (tamper, expiry, wrong workspace, old generation), unsubscribe token.
  - Frontend: Vitest for `packages/blocks/src/workspace-dashboard/*` renderers (public mode hides CSV/
    drill-in), `packages/utils` helpers (filter merge, layout validation – adds a Vitest config to
    `packages/utils` mirroring `packages/blocks`), `packages/services` URL building.
  - Performance validation (SC-002/SC-003/SC-005) via a Locust-style script documented in
    quickstart, not part of CI.
