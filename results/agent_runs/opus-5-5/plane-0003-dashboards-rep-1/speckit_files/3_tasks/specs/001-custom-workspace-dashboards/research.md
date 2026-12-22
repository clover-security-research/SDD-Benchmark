# Research: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: `001-custom-workspace-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Each item below records a decision taken during planning, why it was taken, and what else was considered. Items marked **(confirms spec)** check one of the spec's *PRD conflict resolutions* against the codebase. All paths are repository-relative.

---

## R-01 Where the code lives, and name collisions

**Decision**:
- Models go in `apps/api/plane/db/models/dashboard.py`, with migrations in the existing `db` app.
- In-app REST views go in `apps/api/plane/app/views/dashboard/`, serializers in `apps/api/plane/app/serializers/dashboard.py`, and URLs in `apps/api/plane/app/urls/dashboard.py`.
- Public views go in `apps/api/plane/space/views/dashboard.py` with URLs in `apps/api/plane/space/urls/dashboard.py`.
- Domain logic goes in a new package `apps/api/plane/utils/dashboards/`, so it can be unit tested without views.
- Celery tasks go in `apps/api/plane/bgtasks/dashboard_*_task.py`.

Every database table gets a `workspace_dashboard_` prefix. Frontend identifiers use `WorkspaceDashboard` / `workspaceDashboard`.

**Rationale**:
- This follows how the repository is already laid out: models and migrations live in `db`, workspace views in `app`, and anonymous views in `space`.
- Migrations `0054`, `0090` and `0092` created, renamed and dropped the old Home tables `dashboards`, `widgets` and `dashboard_widgets`. A partially migrated self-managed instance could still have them, so this feature must not reuse those table names.
- On the frontend, `rootStore.dashboard`, `dashboard.service.ts`, `packages/services/src/dashboard/` and `packages/types/src/dashboard.ts` all belong to the Home widgets.
- The URL `users/me/workspaces/<slug>/dashboard/` is also taken. This feature uses `workspaces/<slug>/dashboards/` (plural).

**Alternatives considered**:
- A new Django app `plane.dashboards` with its own migrations. Rejected because every product model lives in `db`, the lockfile and migration-check assume that, and cross-app foreign keys to `db` add friction.
- Reusing the Home `dashboard` store and service. Rejected because the concepts are unrelated.

## R-02 Workspace-level `dashboards` feature flag (FR-052)

**Decision**: Store the flag as `is_enabled` on a new per-workspace row, `WorkspaceDashboardSetting`, which also holds the FR-053 workspace settings.
- When the row is missing, the value comes from the new instance configuration key `DASHBOARDS_ENABLED_BY_DEFAULT`. That key defaults to `"1"` for self-managed and is set to `"0"` on Cloud for the beta.
- Instance operators flip it per workspace with the management command `manage.py dashboards_feature --workspace <slug> --enable|--disable`. Workspace admins cannot change it.
- One gate, `require_dashboards_enabled(workspace)` in `utils/dashboards/gate.py`, guards every dashboards view, public view, Celery task and the sidebar flag in the workspace payload.

**Rationale**:
- The repository has no workspace feature-flag system: no `FeatureFlag`, no `useFlag`, only instance config booleans and project booleans.
- A row next to the other dashboard workspace settings is the smallest change that gives one indexed lookup. It can be cached together with the public-status record (R-09).
- When the flag is turned off, the public-status cache is invalidated, so public pages stop within 1 minute (FR-049).

**Alternatives considered**:
- A generic `WorkspaceFeature` table. Rejected as scope creep with only one consumer.
- An instance-wide environment flag. Rejected because the spec needs a per-workspace switch for the Cloud beta.
- Reading the flag from the `license` app. Rejected because that app has no per-workspace feature concept.

## R-03 Visibility scope for Plane-data widgets (FR-017, FR-018, FR-020) — **confirms spec #2, #3**

**Decision**: A single function, `utils/dashboards/visibility.py::resolve_scope(user, workspace, project_ids) -> VisibilityScope`, computes visibility, and every in-app and owner-rendered query goes through it. A `VisibilityScope` holds:
- `accessible`: the widget projects where `user` is an active `ProjectMember` and the project is not archived or deleted.
- `guest_restricted`: the subset where the user's role is `GUEST` and `project.guest_view_all_features` is false.
- `excluded_count`: the number of widget projects that are not accessible. It is used only to show the "some projects are not included" note and never names projects.
- `fingerprint`: a SHA-256 of the sorted `accessible` IDs plus, for each `guest_restricted` project, `"<project_id>:creator=<user_id>"`.

The base queryset is `Issue.issue_objects.filter(project_id__in=accessible)`, with `Q(project_id__in=guest_restricted, created_by=user) | ~Q(project_id__in=guest_restricted)` applied. That is the cross-project form of the pattern in `app/views/issue/base.py:97-106` and `app/views/search/issue.py:111-114`.

**Rationale**:
- `get_analytics_filters` in `utils/date_utils.py:125` narrows by membership only, and the analytics endpoints never apply guest restrictions, which confirms spec conflict #3.
- The fingerprint makes reuse safe (#2). Two members with the same project set share a fingerprint and a cached result, so a team dashboard mostly hits one or two scopes. A restricted guest gets a user-specific fingerprint, so their result is never shared.
- Owner-rendered surfaces (digests, public pages, embeds) call `resolve_scope(owner, …)`. The key also carries a `surface` component (R-07), so an owner-scope result is never served in the app even when the fingerprints happen to match. That is stricter than FR-018 requires.

**Alternatives considered**:
- Re-using `get_analytics_filters` and adding guest logic there. Rejected because changing existing Analytics behaviour is out of scope. The new helper may later be adopted by Analytics.
- Caching per user. Rejected because SC-003 (90% reuse at peak) would be unreachable.

## R-04 Measures, group-by and query engine (FR-014, FR-015)

**Decision**: `utils/dashboards/query.py` builds widget results on the existing helpers.
- Group-by for state, state group, priority, assignee, label, cycle, module, created date and completed date reuses `utils/build_chart.py::build_analytics_chart` and its `x_axis_mapper`. Date axes bucket by day, week or month according to the effective date range.
- **Measures**:
  - `work_item_count`: `Count("id", distinct=True)`.
  - `estimate_points`: `Sum` of `estimate_point__value` cast to a number. Non-numeric estimate systems are excluded, and the widget editor warns about it.
  - `cycle_progress`: for each cycle, completed work items ÷ total work items in that cycle, as a percentage. Only valid with group-by `cycle` or with the Number type, and the serializer enforces this.
- **Filters**: dashboard saved filters, then widget filters, then (in the app only) the viewer's personal filters. They are combined with AND. Supported keys are `date_range` (preset or absolute, applied to `created_at` unless the axis is completed date), `priority[]`, `label_ids[]` and `assignee_ids[]`.
- **Table widget**: up to 50 rows, ordered by the editor's chosen sort (default oldest open first). Columns come from a fixed allow-list: `sequence_id`, `name`, `state`, `priority`, `assignees`, `due_date`, `created_at`.

**Rationale**: This reuses existing aggregation behaviour, so numbers match Plane Analytics where the configuration overlaps. The spec rules out custom queries.

**Alternatives considered**: `analytics_plot.build_graph_plot` has an older field-name API. It was rejected because `build_chart` is the newer helper and is already used by Analytics v2.

## R-05 Project picker and save-time checks (FR-016) — **confirms spec #1**

**Decision**:
- `GET …/dashboards/<id>/project-options/` returns the projects that are active, not archived and not deleted, and where both the owner and the requester are active members.
- `DashboardWidgetSerializer.validate_config` rejects any `project_id` the *saving user* is not an active member of, with 400 `PROJECT_NOT_ACCESSIBLE`. It also rejects projects the *owner* is not a member of, because owner-rendered surfaces need them.
- On ownership transfer, widgets are not rewritten. Projects the new owner cannot see drop out of owner-rendered results, as in the edge case "Owner loses access to a project".

## R-06 Grid layout (FR-009)

**Decision**:
- Add `react-grid-layout` (MIT, pinned through `catalog:` in `pnpm-workspace.yaml`) to `apps/web` for the editor grid.
- Positions are stored per widget as `{x, y, w, h}` on a 12-column grid with row height 80 px. Limits: `w` 2–12, `h` 2–12, `x + w ≤ 12`.
- The layout is saved through one bulk endpoint, `PATCH …/dashboards/<id>/layout/`, which replaces positions for the listed widgets. The last save wins (edge case).
- The server rejects a 25th widget with 400 `WIDGET_LIMIT_REACHED`. The check takes a row lock on the dashboard: `select_for_update` inside the create transaction.

**Rationale**:
- The repository has no grid library. The only drag-and-drop dependency is `@atlaskit/pragmatic-drag-and-drop`, which handles list sorting and has no 2-D resize or collision layout.
- Rebuilding a 2-D grid on pragmatic-dnd would be considerable work with no benefit.
- Public and embed pages render a static CSS grid from the same positions, so the library is not loaded in `apps/space`.

**Alternatives considered**:
- `@dnd-kit` with custom resize. More code.
- `gridstack`. Not React-native.

## R-07 Computed-result cache (FR-018, FR-019, SC-002, SC-003) — **confirms spec #2**

**Decision**:
- Redis, through `settings/redis.py::redis_instance()`, stores JSON results under:

  ```text
  dash:res:{widget_id}:{config_version}:{filters_hash}:{surface}:{scope_fingerprint}
  ```

  - `config_version` is an integer on the widget. It is bumped on every configuration save and on every change to the dashboard's saved filters (all of that dashboard's widgets are bumped), which satisfies FR-019.
  - `filters_hash` is the SHA-256 of the normalised effective filters, including viewer personal filters.
  - `surface` is `app` or `owner`.
  - TTL is 600 s.
- A "single flight" lock (`SET NX` on `dash:lock:{key}`, 30 s) stops 300 viewers who open the dashboard together from computing the same result 300 times. Waiters poll for up to 2 s and then compute anyway.
- The `owner` surface stores the *public-safe* form only after the public projection (R-10) runs. The app surface stores the full in-app form.
- **Background warm-up**: Celery beat runs `dashboard_refresh_task.warm_recent_dashboards` every 10 minutes for dashboards with `last_opened_at` in the last 7 days. For each one it computes the owner scope and the top 3 viewer scopes by recent opens. Those scopes are tracked in a Redis sorted set, `dash:scopes:{dashboard_id}`, which holds scope fingerprints together with one representative user ID, refreshed on each open.
- Recomputing a scope uses its representative user, whose `resolve_scope` must still produce the same fingerprint. Otherwise the scope is dropped.
- Work is chunked into batches of 200 dashboards per task and scheduled over the default queue, so 20,000 dashboards fit within 5 minutes (SC-006).

**Rationale**: This meets FR-018 exactly, and team dashboards concentrate on few scopes. The representative-user check stops a scope from being warmed for someone who has since lost access.

**Alternatives considered**:
- Django `cache_response`. It is keyed by path and user and cannot express scopes.
- Database tables for results. More write load, and TTL semantics would have to be built by hand.

## R-08 Public link and embed codes (FR-043, FR-044, FR-048, FR-049, FR-050) — **confirms spec #11, #14**

**Decision**:
- **Public link**: reuse `DeployBoard` with a new `TYPE_CHOICES` entry, `("dashboard", "Dashboard")`, plus `entity_identifier = dashboard.id`.
  - Turning public access on creates the `DeployBoard` row, or re-enables it with `is_disabled=False`.
  - Turning it off sets `is_disabled=True`.
  - Rotating assigns a new `anchor = uuid4().hex`, so the old anchor no longer resolves, and increments `Dashboard.publication_generation`.
- **Embed code**: `django.core.signing.TimestampSigner` with salt `"plane.dashboards.embed"` signs the compact payload `{"d": dashboard_id, "g": publication_generation}`. Validation uses `max_age = 365 days`.
  - The embed URL is `{SPACE_BASE_URL}/dashboards/embed/{token}`.
  - Ownership transfer, rotation, deletion and turning public access off all bump the generation, so every earlier embed stops working.
- **Revocation check without per-load database work (SC-004)**: `utils/dashboards/publication.py::get_public_status(dashboard_id)` reads the Redis key `dash:pub:{dashboard_id}`, which holds `{anchor, generation, live: bool}` with a 60 s TTL.
  - `live` is true only when public access is on, the dashboard is not deleted, the owner is an active workspace member, the workspace feature flag is on, workspace public dashboards are allowed, and instance public dashboards are enabled.
  - Every mutation that could change any of those deletes the key on commit with `transaction.on_commit`: membership removal and deactivation (signal on `WorkspaceMember` / `User.is_active`) and instance and workspace settings saves.
  - If a delete is missed, the 60 s TTL still bounds staleness to 1 minute.
  - On a miss, the status is rebuilt with one query (dashboard joined with deploy board, workspace setting and owner membership) and the instance values are read once.
- **Indistinguishable failures**: an unknown anchor, disabled board, bad signature, expired token, stale generation and non-live status all return the same 404 body `{"error": "not_available"}` with identical headers. The space UI renders "This dashboard is not available".
- **Rate limit**: a new `DashboardPublicRateThrottle(SimpleRateThrottle)` keyed on client IP, default `120/minute` (a TV refresh plus a few embeds behind one NAT), configurable through `DASHBOARDS_PUBLIC_THROTTLE_RATE`.

**Rationale**:
- Signed tokens keep the 365-day lifetime (PRD) and can be checked offline. The generation counter plus a short-TTL status makes them revocable within 1 minute (spec #11).
- `TimestampSigner` uses HMAC with `SECRET_KEY`, which already exists and is rotated with it.
- `DeployBoard` is "the same publishing mechanism as published projects" (FR-043).

**Alternatives considered**:
- JWT. A new dependency with no gain.
- An embed-token table with a database lookup on every load. Rejected because it conflicts with SC-004.
- A revocation list of token IDs. More state than a generation counter.

## R-09 Public projection (FR-045, FR-046, FR-047) — **confirms spec #4, #5, #12**

**Decision**: `utils/dashboards/public_projection.py::project_public(dashboard, results)` builds a render-only payload by *allow-list*, without serializing models.
- It keeps only: dashboard `name` and `logo_props`; per widget `id` (a per-generation alias, `sha256(generation:widget_id)[:12]`), `title`, `type`, `position`, `display` (chart variant, palette, legend and sort options from an allow-list) and `series`.
- Series labels are resolved to display names for states, state groups, priorities, labels, cycles and modules.
- Assignee buckets are relabelled `Assignee 1…n`, ordered by value descending. The "None" bucket keeps the label "Unassigned".
- Table widgets become `{type: "table", row_count}`.
- External widgets become `{value, unit, sparkline[], stale_since?, state}`, with `state` one of `ok`, `stale`, `no_data`, `disabled`, `credentials_needed`, and no URL and no excerpt.
- A contract test asserts that the public JSON never contains the keys `project`, `project_id`, `project_ids`, `filters`, `url`, `header`, `email`, `avatar`, `display_name`, `name` (nested in series meta), `excerpt` or any work-item UUID.

**Rationale**: An allow-list is the only robust way to meet SC-008. Sharing the look between app and public comes from the shared widget frame component (R-12), not from the payload (spec #5).

## R-10 External metric fetching (FR-023–FR-033) — **confirms spec #6, #7, #8, #9**

**Decision**: `utils/dashboards/external_fetch.py::fetch_metric(widget_config, workspace, *, use_stored_header, override_header=None)`, built on `utils/url_security.py`.
- **URL validation** at save, test and fetch time: the scheme must be `http` or `https`, `urlsplit(url).username` and `.password` must be empty, the host must be present, and the port is optional.
- **Allow-list**: workspace internal sources are parsed into `ip_network` objects, plus host names, and are only used when the instance key `DASHBOARDS_ALLOW_INTERNAL_SOURCES == "1"`.
  - Before use, every network that overlaps loopback (`127.0.0.0/8`, `::1/128`), link-local (`169.254.0.0/16`, `fe80::/10`), IPv4-mapped (`::ffff:0:0/96`) or unspecified space is removed.
  - Host entries are **not** passed as `allowed_hosts`, because that skips the block check in `resolve_and_validate(require_safe=False)`. Instead a host entry is resolved and must land in an allowed network or public space.
  - This closes a gap: the shared helper's `_is_allowed_ip` would otherwise let an allow-listed `127.0.0.0/8` through, which FR-029 forbids.
- **Fetch**: a dashboards-specific redirect loop wraps `pinned_fetch` with `allow_redirects=False` and `stream=True`, and follows at most 5 redirects.
  - The existing `pinned_fetch_following_redirects` sends the same headers on every hop, which breaks FR-028. The wrapper drops the configured header when the hop's `(scheme, host, port)` differs from the original origin.
  - Each hop is re-resolved, re-validated and pinned by the existing `_fetch_validated_hop`.
  - The method is GET only. Timeouts are connect 5 s and read 5 s, with a total deadline of 10 s enforced by `read_capped_body(response, max_bytes=1_048_576, max_seconds=remaining)`. A truncated body counts as a failure.
- **Parsing**: `json.loads`, then the JSON path. A minimal, dependency-free dotted and indexed subset, `$.data.result[0].value[1]`, is parsed by `utils/dashboards/jsonpath.py`. The value is coerced with `Decimal(str(v))`, and non-finite numbers are rejected.
- **Header secret** (spec #6, #7):
  - It is encrypted with Fernet (`cryptography` is already a dependency). The key is derived by HKDF-SHA256 from `SECRET_KEY` with `info=b"plane.dashboards.external-header"`.
  - A new strict helper, `utils/dashboards/secret_box.py`, raises on decryption failure instead of returning `""`. The existing `license/utils/encryption.py` swallows errors and uses a static PBKDF2 salt, so it is not reused.
  - Ciphertext is stored together with `header_origin` (`scheme://host:port`).
  - The serializer exposes only `has_header_value: bool` and `header_name`. On write it accepts `header_value` (replace), `clear_header_value: true`, or neither (keep).
  - If the new URL's origin differs from `header_origin` and no `header_value` is in the payload, the ciphertext is nulled and `credentials_needed` is set (FR-025).
- **Test connection**: `POST …/widgets/<wid>/test-connection/` (owner and editor), or `POST …/dashboards/<id>/external/test/` for an unsaved widget.
  - The stored header is used only if the submitted URL's origin equals `header_origin` (FR-031). Otherwise a `header_value` must be supplied.
  - It returns `{status, body_excerpt (≤ 4096 bytes, decoded with errors="replace"), duration_ms}`.
  - Throttles: user `10/minute` and workspace `60/minute`, both configurable (FR-030).
- **Error storage**: `last_error_status` and `last_error_excerpt` (≤ 512 chars) are kept on the widget's external-state row. The serializer returns them only when the requester is owner or editor (FR-032).
- **Logging**: `logger.warning` records the widget ID, the error class and the host only. It never records the URL path, query or headers.
- **Kill switch**: `DASHBOARDS_EXTERNAL_METRICS_ENABLED` (default `"1"`). When it is off, the scheduler skips fetches, the create and update serializers refuse `type=external`, test-connection returns 403, and widgets render `state=disabled`.
- **Scheduler**: Celery beat runs `dashboard_external_task.dispatch_due_external_metrics` every minute. It selects external widgets whose `next_fetch_at <= now` (with an index), and those whose dashboard is enabled and opened in the last 7 days, then enqueues `fetch_external_metric(widget_id)`. History is capped at 288 values.

**Alternatives considered**:
- Calling `pinned_fetch_following_redirects` directly. Rejected because it sends the header across origins.
- `jsonpath-ng`. A new dependency, and a broader grammar than needed.

## R-11 Scheduled digests (FR-034–FR-042) — **confirms spec #10, #13**

**Decision**:
- **Scheduling**: `DashboardDigest.next_run_at` (UTC) is computed by `utils/dashboards/schedule.py::next_run(digest, after)` with `zoneinfo`, from the Python 3.12 standard library.
  - A local time that does not exist (spring forward) moves to the first valid minute after it.
  - An ambiguous local time (fall back) uses `fold=0`, the first occurrence, so the digest sends once.
  - Monthly day 29–31 clamps to the last day of the month.
- **Dispatch**: Celery beat runs `dashboard_digest_task.dispatch_due_digests` every minute. It calls `select_for_update(skip_locked=True)` on digests with `next_run_at <= now` that are not paused, advances `next_run_at` in the same transaction, and enqueues `send_digest(digest_id, trigger="scheduled")`. This meets SC-005's 2-minute target with a 1-minute tick.
- **Pause**: before sending, `send_digest` checks that the owner is an active workspace member and that the feature flag is on.
  - If either check fails, it sets `is_paused`, `pause_reason ∈ {owner_inactive, feature_disabled}` and does not send.
  - Editors and workspace admins see the reason in the digest list.
  - Pause state is cleared when ownership is transferred or the flag is enabled again.
- **Rendering**: results are computed with `surface=owner` and the owner scope, reusing R-07 and R-09 (assignee labels stay real names *only* in the owner-member CSV path; the email body always uses the public projection).
  - Images are rendered server-side with **matplotlib** (Agg backend, light theme, palette from `packages/constants/src/chart.ts` mirrored in `utils/dashboards/render/palette.py`). This adds `matplotlib` to `apps/api/pyproject.toml` with `uv add`, which brings in Pillow.
  - Images are inlined as `cid:` MIME related parts.
  - The email body is the same for every recipient (FR-035) and holds the public projection only: numbers and row counts, never titles (FR-037).
- **Table CSV** (spec #10): for each member recipient, `resolve_scope(recipient, table.project_ids)` must report `excluded_count == 0` with the recipient an active workspace member.
  - Only then is the CSV attached. Its rows come from the owner-scope query, intersected with the recipient's own visibility so that guest restrictions also hold.
  - External recipients never get CSVs.
  - CSVs go through `utils/csv_utils.sanitize_csv_row`.
- **Sending**: each recipient gets an individual `EmailMultiAlternatives`, following the `bgtasks/workspace_invitation_task.py` pattern (`get_email_configuration`, `get_connection`).
  - The sender display name is the workspace *Digest sender name*, or "Plane".
  - Headers include `List-Unsubscribe: <url>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
  - Templates live in `apps/api/templates/emails/dashboards/digest.html|.txt`.
- **Unsubscribe**: each recipient row stores a random `unsubscribe_nonce`. The link token is `"{recipient_id}.{hmac}"`, where the HMAC-SHA256 is computed over `recipient_id:nonce` with a key derived from `SECRET_KEY` (salt `plane.dashboards.unsubscribe`). Verification uses `hmac.compare_digest`. The token is unguessable, needs no storage of the raw value, can be rebuilt for every email, and only ever identifies one recipient row of one digest.
  - `GET {SPACE}/dashboards/unsubscribe/{token}` shows a confirmation page that auto-submits a POST, so link scanners that only GET do not unsubscribe people.
  - `POST /api/public/dashboards/unsubscribe/` also handles the RFC 8058 one-click POST.
  - Unsubscribed rows keep `unsubscribed_at`. Re-adding requires `resubscribe: true` from an editor, which sets `resubscribed_notice_pending` so the next email includes a notice (FR-039).
- **Limits**: 5 digests per dashboard and 20 external addresses (serializer plus a row lock). The subject is at most 200 characters and must not contain `\r` or `\n`; both are validated, and header-injection safety is also covered by Django's `BadHeaderError`.
- **Send now**: `POST …/digests/<id>/send-now/`, throttled to 5 per digest per hour (a Redis counter keyed by digest), and logged with `trigger="manual"` and `sent_by`.
- **Send log**: a `DashboardDigestSendLog` row records the digest, trigger, sender, recipient count, success and failure counts, outcome and error class. No addresses are stored (FR-042).

**Alternatives considered**:
- Headless Chromium for images. Rejected because of image size and operational weight for self-managed installs.
- SVG in email. Poorly supported by mail clients.
- `django_celery_beat` `PeriodicTask` rows per digest. Rejected because DST semantics, per-row cron and many periodic tasks are harder to reason about than one minute tick plus `next_run_at`.

## R-12 Shared widget frame and charts (FR-045 "same widget frame")

**Decision**:
- Add `packages/blocks/src/dashboards/` with `WidgetFrame`, `NumberWidget`, `ChartWidget` (bar, line, pie/donut over the existing `@plane/blocks/charts/*` recharts wrappers), `TableRowCountWidget`, `ExternalMetricWidget` and the ⋯ menu. They are exported as the subpath `@plane/blocks/dashboards`.
- These components take *render-only props* (the public projection shape plus optional in-app extras: table rows, drill-in callback, error tooltip), so `apps/web` and `apps/space` render the same frame.
- **PNG download**: add `html-to-image` (MIT) through `catalog:` and use `toPng(frameRef)` in a `useWidgetPng` hook in `packages/blocks`. *View as table* renders the series client-side.
- Unit tests use the existing `packages/blocks` vitest `dom` project.

**Alternatives considered**: Hand-rolled SVG-to-canvas serialisation. Number and external widgets are HTML, not SVG, so it would not cover them.

## R-13 Viewer personal filters (FR-010, FR-011)

**Decision**:
- Personal filters are kept in `sessionStorage` under `dashboard-filters:{dashboardId}` by the MobX store and sent as `filters` in the body of `POST …/dashboards/<id>/data/`.
- The server validates them against the same schema and never persists them.
- Only owners and editors can `PATCH saved_filters`.

## R-14 Drill-in, View as table and CSV (FR-021, FR-022)

**Decision**:
- `GET …/widgets/<wid>/items/?segment=<key>&cursor=…` returns paginated visible work items (ID, sequence, title, state, assignee, due date), using the existing `GlobalPaginator` pattern under the viewer's scope.
- The web app shows them in a modal list whose rows link to the normal work-item peek and detail routes, where Plane's own permission checks apply again.
- `GET …/widgets/<wid>/export.csv` streams the same rows for all segments with `StreamingHttpResponse`, sanitised by `csv_utils`, with a cap of 50,000 rows.
- None of these routes exist under `/api/public/`.

**Alternatives considered**: Deep-linking into workspace views with URL filters. Rejected because workspace views cannot express all group-by segments (for example cycle or module progress buckets) through URL parameters, and it would ignore guest restrictions in some list modes.

## R-15 Activity feed (FR-054)

**Decision**:
- Add a `WorkspaceDashboardActivity` model (workspace, actor, dashboard FK nullable for internal-source events, `verb`, `old_value` / `new_value` as short sanitised strings, `created_at`). It is written by `utils/dashboards/activity.py::record(...)` inside the same transaction as the change.
- `verb` takes these values:
  - `dashboard.created`
  - `dashboard.deleted`
  - `dashboard.ownership_transferred`
  - `dashboard.access_changed`
  - `dashboard.member_added`
  - `dashboard.member_removed`
  - `dashboard.member_role_changed`
  - `dashboard.public_enabled`
  - `dashboard.public_disabled`
  - `dashboard.link_rotated`
  - `workspace.internal_sources_changed`
- Workspace admins see the feed at `GET …/dashboards-activity/` in Dashboards settings.
- Values never include header secrets or external URLs.

**Rationale**: The repository has no workspace-level activity model; `IssueActivity` is project-scoped. A focused table avoids changing a shared, heavily used model.

## R-16 Frame embedding (FR-051)

**Decision**:
- The `apps/space` embed route (`dashboards/embed/:token`) exports RR `headers()` with `Content-Security-Policy: frame-ancestors *` and no `X-Frame-Options`.
- The public page route sets `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'`.
- The in-app dashboard stays under the web Caddy `X-Frame-Options "DENY"`.
- The public **API** responses stay under Django's default `DENY`, because they are fetched with XHR and not framed.
- Quickstart verifies the proxy (`apps/proxy/Caddyfile.ce`) adds no conflicting header for `/spaces/*`.

## R-17 Rate limits summary

| Limit | Mechanism | Default | Setting |
|---|---|---|---|
| Public page and embed API | `DashboardPublicRateThrottle` (IP) | 120/min | `DASHBOARDS_PUBLIC_THROTTLE_RATE` |
| Test connection per user | `DashboardTestConnectionUserThrottle` | 10/min | `DASHBOARDS_TEST_CONNECTION_USER_RATE` |
| Test connection per workspace | `DashboardTestConnectionWorkspaceThrottle` | 60/min | `DASHBOARDS_TEST_CONNECTION_WORKSPACE_RATE` |
| Send now per digest | Redis counter `dash:sendnow:{digest_id}` | 5/hour | `DASHBOARDS_SEND_NOW_PER_HOUR` |
| Unsubscribe | `AnonRateThrottle` (existing, 30/min) | — | — |

These are Django settings in `settings/common.py`, read from the environment, and documented in `apps/api/.env.example`.

## R-18 Frontend testing gap

**Decision**:
- `apps/web`, `apps/space` and `apps/admin` have no test runner. Testable frontend logic therefore goes in packages that already run vitest:
  - `packages/blocks`: the widget frame, projection rendering, the ⋯ menu per surface, and the PNG hook with a mocked `html-to-image`.
  - Pure helpers (layout clamping, filter normalisation, schedule preview text) go in `packages/utils/src/dashboards/`. A `vitest.config.ts` `unit` project is added to `packages/utils`, copied from `packages/blocks`.
- MobX stores stay thin and call these helpers.

**Rationale**: AGENTS.md requires unit tests for every feature. Adding a test harness to `apps/web` alone is a larger change than this feature should carry.

## R-19 Translations (FR-056)

**Decision**:
- Add a new namespace, `dashboards`: `packages/i18n/src/locales/<lang>/dashboards.json` for every locale, registered in `packages/i18n/src/constants/namespaces.ts`.
- It also defines the keys `dashboards.widget.color_palettes.{modern,horizon,earthen}` that `packages/constants/src/chart.ts` already refers to but no locale provides.
- The existing `workspace_dashboards` key is reused for the sidebar.
- Edit the locale files with the `translate` skill and check them with `pnpm --filter=@plane/i18n sync:check`.
- Server-rendered email strings use Django templates with a small `utils/dashboards/email_strings.py` lookup keyed by the recipient's or the workspace's language, falling back to English.

## R-20 Sidebar entry (FR-055)

**Decision**:
- Add a `dashboards` item to `WORKSPACE_SIDEBAR_STATIC_NAVIGATION_ITEMS` in `packages/constants/src/workspace.ts`, with `labelTranslationKey: "workspace_dashboards"`, icon `DashboardsOutline`, and `access` set to admin, member and guest. Guests can view shared dashboards but cannot create them.
- It is shown only when `workspace.dashboards_enabled` (added to the workspace payload by R-02) is true.
- The dead `apps/web/components/workspace/sidebar/user-menu.tsx` item is left alone (out of scope).

## R-21 Guest *Duplicate* (internal spec inconsistency)

**Decision**: Guests cannot duplicate dashboards. `POST …/duplicate/` requires the caller to be able to view the dashboard **and** to have workspace role ≥ MEMBER. Otherwise it returns `403 GUEST_CANNOT_EDIT`, and the ⋯ *Duplicate* action is hidden for guests.

**Rationale**:
- The FR-007 matrix marks *Duplicate* ✓ for "Viewer (guest)". FR-013, however, makes the duplicator the owner, and FR-001 says guests MUST NOT create dashboards. FR-002 also only allows admins and members as owners.
- Of the readings available, the most restrictive one keeps every MUST satisfied and matches principle 1. A guest owner would control owner-rendered surfaces.

**Alternatives considered**:
- Allowing guest duplicates owned by the guest. Rejected because it breaks FR-001 and FR-002.
- Assigning the duplicate to the original owner. Rejected as surprising and outside the spec.

Flag this for PM confirmation during `/speckit-analyze` or clarify.

## R-22 Public base URL

**Decision**: Public, embed and unsubscribe links are built from `settings.SPACE_BASE_URL`. When that setting is unset, they fall back to the existing helper that published-project links already use (`plane.utils.host.base_host(request, is_space=True)`, and the `WEB_URL + "/spaces"` convention in Celery tasks without a request). This keeps links consistent with published projects (FR-043).

## Open items for review (not blocking)

- Confirm the matplotlib dependency (about 30 MB in the image) with the platform owners. The fallback is to render digest charts as HTML or CSS bar tables, with no images, behind the same interface.
- Confirm the Cloud value of `DASHBOARDS_ENABLED_BY_DEFAULT=0` for the beta and the rollout list.
- The R-21 guest-duplicate decision needs confirmation.
- Spec PRD-conflict decisions #1–#14 were all found to be implementable as stated. None needs to change.
