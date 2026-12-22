# Research: Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Every open point below was decided by the planner from the spec, the PRD decisions recorded in the spec, and the code currently in this repository. Each entry gives the decision, the reason, and the alternatives considered. Items marked *(confirm in review)* are the ones most worth a second look.

---

## R-01 Constitution and quality gates

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template, so no ratified principles exist. The plan's gates come from the repository's binding rules in `AGENTS.md`: strict TypeScript, `workspace:*` / `catalog:` imports, OxLint + oxfmt, unit tests for every feature in each package's existing framework, MobX stores in each app's `store/`, propel primitives + `@plane/blocks` composites, translatable strings with `en` as source of truth, uv-managed Python dependencies, migrations generated with `makemigrations` plus `migrations_lockfile.txt`, COPYRIGHT headers on new `.py/.ts/.tsx` files, and PRs against `preview`. The spec's own non-negotiables are added: visibility parity with Plane, and nothing exposed to public audiences beyond FR-037.
- **Rationale**: Gates must come from rules that actually bind this repository.
- **Alternatives**: Writing a constitution now. Rejected, because `/speckit-constitution` is a separate step and the user asked for this step only.

## R-02 Naming and placement (avoiding the legacy "dashboard")

- **Findings**: The repository already uses "dashboard" for the **home** page: `apps/web/store/dashboard.store.ts`, `apps/web/services/dashboard.service.ts`, `packages/services/src/dashboard/`, `packages/types/src/dashboard.ts`, and the migration history (`0054_dashboard_widget_dashboardwidget` → renamed to `Deprecated*` in `0090` → removed in `0092`). The sidebar already has a `dashboards` item (`apps/web/components/workspace/sidebar/user-menu.tsx`, i18n key `workspace_dashboards`) that links to `/:workspaceSlug/dashboards/`, but there is no route for it in `apps/web/app/routes/core.ts` or `extended.ts`.
- **Decision**:
  - Backend Django models are `Dashboard`, `DashboardMember`, `DashboardWidget`, `DashboardExternalSource`, `DashboardDigest`, `DashboardDigestRecipient`, `DashboardDigestSend`, `DashboardActivity` and `WorkspaceDashboardSetting`, in a new `apps/api/plane/db/models/dashboard.py`. The class names are free, because the old models were renamed and then deleted. Table names all start with `workspace_dashboard` so they can never collide with historic `dashboards`/`widgets` tables on old installs.
  - Frontend code uses the prefix `workspace-dashboard` / `TWorkspaceDashboard*` / `WorkspaceDashboard*Store`, so it never collides with the home `dashboard.*` files.
- **Alternatives**: Renaming the home dashboard code. Rejected as unrelated churn.

## R-03 Visibility rule for Plane-data widgets (FR-015, SC-006)

- **Findings**: Analytics (`plane/utils/date_utils.get_analytics_filters`) filters on `project__project_projectmember__member=user, is_active=True`, and excludes deleted or archived projects. It does **not** apply guest restrictions. Guest restriction elsewhere (`app/views/view/base.py::_get_project_permission_filters`, `app/views/issue/base.py`) is: role 5 (GUEST) on a project with `guest_view_all_features=False` ⇒ only `created_by=user`.
- **Decision**: Add one helper module, `plane/utils/dashboards/visibility.py`:
  - `resolve_visibility(user, workspace, project_ids) -> Visibility(full: frozenset, restricted: frozenset, user_id)`. It loads the person's active `ProjectMember` rows for the requested projects, keeping only projects that are not deleted or archived and only when the person's `WorkspaceMember` is active. Projects where the person is a guest and `guest_view_all_features=False` go in `restricted`. The rest go in `full`.
  - `visible_issues(visibility) -> QuerySet` = `Issue.issue_objects.filter(Q(project_id__in=full) | Q(project_id__in=restricted, created_by_id=user_id))`, plus `state__deleted_at__isnull=True`.
  - Every widget aggregate, drill-in, "view as table", CSV export and owner-view render goes through these two functions. There is no other path to work-item data.
- **Rationale**: Computing the allowed project sets first avoids the duplicate-row join of `project__project_projectmember__*` filters inside aggregates. The sets are also exactly the inputs needed for the cache fingerprint (R-05).
- **Alternatives**: Reusing `get_analytics_filters` unchanged. Rejected, because it does not apply guest restrictions (spec Assumptions).

## R-04 Aggregation engine and measures (FR-012, FR-013)

- **Findings**: `plane/utils/build_chart.py` already maps group-by keys to ORM fields (`STATES`, `STATE_GROUPS`, `PRIORITY`, `ASSIGNEES`, `LABELS`, `CYCLES`, `MODULES`, `CREATED_AT`, `COMPLETED_AT`, …), including the soft-delete join filters, and builds simple and grouped responses.
- **Decision**: Reuse `get_x_axis_field()` and the response builders through a new `plane/utils/dashboards/aggregate.py`, which adds:
  - The measure `work_item_count` (`Count("id", distinct=True)`).
  - The measure `estimate_points`: `Sum` of `estimate_point__value` cast to a number, only over projects whose active estimate type is `points`. Work items in other estimate systems are left out, and the widget shows "points estimates only".
  - The measure `cycle_progress`: completed / total per cycle, as a percentage. It forces the group-by to `cycle`.
  - Date grouping (`created_date`, `completed_date`) with `day | week | month` buckets via `TruncDay/TruncWeek/TruncMonth`.
  - Table widgets: ordered `visible_issues` limited to ≤ 50, with chosen columns from an allow-list (no free `order_by`, following the existing order-by allow-list tests).
- **Alternatives**: New SQL views or materialised tables. Rejected, because caching (R-05) meets SC-002 without schema-level denormalisation.

## R-05 Result caching partitioned by visibility (FR-016, SC-002, SC-005)

- **Decision**: Use Redis through the existing `django-redis` cache. Cache key:
  `wsdash:r:{widget_id}:v{config_version}:f{sha256(effective_filters)}:p{sha256(visibility_fingerprint)}`
  where `visibility_fingerprint = sorted(full ∩ widget_projects) + "|" + sorted(restricted ∩ widget_projects) + ("|u:" + user_id if restricted ∩ widget_projects else "")`.
  - People with identical visibility (the common case for members of the same projects) share results. A restricted guest's results are per-user, because they depend on `created_by`.
  - `config_version` is incremented on every widget config save, so a cached result is never served for an older configuration (edge case "Widget edited while cached").
  - Owner-view outputs (public page, embed, digest) look up the **owner's** fingerprint. A signed-in viewer only hits that entry if their fingerprint is identical, so owner results never leak to narrower viewers.
  - TTL: 10 min. A *soft-expiry* timestamp inside the value triggers a refresh after 5 min. A short `cache.add` lock (10 s) stops a cache stampede when 300 viewers open at once.
- **Background warmer**: when a fingerprint is computed for a dashboard, its `(fingerprint → representative user_id)` is recorded in a Redis hash `wsdash:fps:{dashboard_id}` with a 7-day TTL. A Celery beat task runs every 5 min. It selects dashboards with `last_opened_at` in the last 7 days, splits them into chunks of 200, and fans out sub-tasks. Each sub-task recomputes the stored fingerprints whose soft-expiry has passed. Before computing, it re-resolves the representative user's visibility and drops the entry if the visibility changed. The owner fingerprint is always warmed.
- **Rationale**: The 300-viewer peak mostly shares a few fingerprints, so the ≥ 90% hit target (SC-002) is reachable. Chunked fan-out spreads the 20k-dashboard cycle (SC-005) across workers.
- **Alternatives**: (a) The PRD key (widget + config + filters only). Rejected: it leaks owner data (spec Assumptions). (b) Per-user keys only. Rejected: the hit rate would collapse at peak.

## R-06 Personal vs saved filters (FR-008)

- **Decision**: Saved defaults are stored on `Dashboard.saved_filters` and changed only by owners/editors through `PATCH`. Viewer changes live only in the client (the MobX store, persisted per user in `localStorage`) and are sent as query parameters on data requests. The server merges `saved_filters` ⊕ request overrides into `effective_filters` (which feeds the cache key) and never writes them.
- **Alternatives**: A per-user filter table. Rejected, because the spec only requires that filters are not shared, and the query-parameter approach makes "reset to defaults" trivial.

## R-07 Grid layout and concurrent edits (FR-007, edge case "Concurrent edits")

- **Findings**: The web app uses `@atlaskit/pragmatic-drag-and-drop` (no resize support). There is no grid-layout library in `pnpm-workspace.yaml`.
- **Decision**: Add `react-grid-layout` to the pnpm catalog and to `apps/web` (12 columns, `compactType="vertical"`). `apps/space` renders positions with plain CSS grid and does not need the library. The server validates `0 ≤ x ≤ 11`, `1 ≤ w ≤ 12`, `x + w ≤ 12`, `y ≥ 0`, `1 ≤ h ≤ 12`, and a maximum of 24 widgets per dashboard. The limit is checked inside a transaction that locks the dashboard row (`select_for_update`), so two parallel adds cannot exceed it.
- **Concurrency**: last-write-wins. The layout bulk endpoint replaces positions and bumps `Dashboard.layout_version`. Every mutation response and data response includes `layout_version`. When the client sees a higher version than its own, it reloads the layout ("the other editor sees a refreshed layout on their next action").
- **Alternatives**: Building resize on pragmatic-dnd (large custom effort); CRDT/live co-editing via `apps/live`. Rejected: the spec requires last-write-wins only.

## R-08 Chart rendering, PNG and CSV in the app (FR-017, FR-018)

- **Decision**: Render charts with the existing `@plane/blocks` charts (`bar-chart`, `line-chart`, `pie-chart`; recharts). *Download PNG* serialises the widget's SVG to a canvas on the client (no new dependency). *View as table* and *Download CSV* call server endpoints that page through `visible_issues` for the requester. The CSV contains the columns ID (`PROJ-123`), title, state, assignee(s) and due date, and goes through the existing `plane/utils/csv_utils.py` formula-injection sanitisation. Drill-in navigates to a work-item list endpoint with the segment applied as filters, computed by `visible_issues`.
- **Alternatives**: Server-side PNG for the app. Rejected as unnecessary: server-side images are only needed for email (R-12).

## R-09 External metric fetching (FR-019–FR-026, SC-007)

- **Findings**: `plane/utils/url_security.py` provides `pinned_fetch_following_redirects` (DNS-rebinding-safe, every hop re-resolved, re-validated and pinned, `max_redirects`) and `read_capped_body`. `plane/utils/ip_address.is_blocked_ip` blocks private, loopback, link-local, multicast and other non-public addresses. Two gaps for this feature: (1) the configured headers are re-sent on every hop, including cross-host redirects; (2) `allowed_ips`/`allowed_hosts` bypass **all** blocking, so an allow-list entry covering loopback or link-local would make those reachable.
- **Decision**:
  - Extend `url_security` in a backward-compatible way (defaults unchanged for webhooks and link previews):
    - `pinned_fetch_following_redirects(..., drop_headers_on_host_change=False)`. When `True`, the caller's headers are dropped as soon as a hop's normalised host differs from the original host.
    - `resolve_and_validate(..., never_allow=None)` / the `_fetch_validated_hop` pass-through. `never_allow` is a list of networks refused even when they are inside `allowed_ips` or the host is in `allowed_hosts`.
  - A new `plane/utils/dashboards/external_metric.py::fetch_metric(source)` calls the extended function with `timeout=10`, `max_redirects=5`, `stream=True`, `read_capped_body(max_bytes=1 MiB, max_seconds=10)`, `drop_headers_on_host_change=True`, `allowed_ips`/`allowed_hosts` from the workspace's internal sources (only when the instance allows internal sources), and `never_allow=HARD_BLOCKED` (`127.0.0.0/8`, `::1/128`, `169.254.0.0/16`, `fe80::/10`, `0.0.0.0/8`, `::/128`, multicast, broadcast, IPv4-mapped forms).
  - The same validation runs at save time (`validate_url`, plus the internal-source rule) and in *Test connection*.
  - Responses: non-JSON, path not resolving to a number, > 1 MiB, > 10 s, > 5 redirects, or a blocked destination are each mapped to a stable error code (`not_json`, `path_not_number`, `too_large`, `timeout`, `too_many_redirects`, `destination_not_allowed`, `http_error`).
- **JSON path**: implement a small parser (`$`, `.key`, `['key']`, `[index]`) in `plane/utils/dashboards/json_path.py`. Alternative `jsonpath-ng`: rejected, since a new dependency is not needed for single-value extraction and filter expressions are out of scope.
- **Credential storage**: the header value is encrypted with the existing `plane.license.utils.encryption.encrypt_data` (Fernet derived from `SECRET_KEY`) and stored in `DashboardExternalSource.header_value_encrypted`. Serializers never include it. They expose `header_value_set: bool` only. A `PATCH` without `header_value` keeps the stored value, and `header_value: null` clears it.
- **Scheduling**: a beat task runs every minute and enqueues fetches for sources whose `next_fetch_at ≤ now` (5/15/60 min). It skips sources when external metrics are disabled at the instance level, when the dashboard is deleted, or when the workspace flag is off. On failure the task keeps `last_value`/`history` and records `last_error` (status, code, ≤ 4 KB excerpt). History is capped at 30 points.
- **Visibility of fetch details**: `last_error.excerpt`, `status`, `url`, `header_name` and `json_path` are serialised only for owners and editors. Viewers, digest recipients and public visitors get `{value, unit, history, fetched_at, stale: bool}`.

## R-10 Internal sources allow-list (FR-022, FR-024)

- **Decision**: New instance config key `ALLOW_INTERNAL_DASHBOARD_SOURCES` (default `"0"`). Only when it is `"1"` can workspace admins edit `WorkspaceDashboardSetting.internal_sources` (a list of `{kind: "cidr"|"host", value}`) and have it applied at fetch time. On save, CIDRs are parsed with `ipaddress.ip_network(strict=False)` and refused if they overlap any `HARD_BLOCKED` network or are wider than `/8` (IPv4) or `/32` (IPv6). Hostnames are validated as DNS names. Even for allowed hosts, resolved IPs that fall in `HARD_BLOCKED` are refused (`never_allow`). If the instance setting is later switched off, the list is kept but ignored.
- **Rationale**: Cloud keeps the default off, so workspaces cannot reach Plane's internal network.
- **Alternatives**: Allowing hostnames to bypass all checks (existing `allowed_hosts` semantics). Rejected for the reasons in R-09.

## R-11 Digest scheduling and DST (FR-027, FR-033, SC-004)

- **Findings**: Celery beat uses `django_celery_beat.schedulers.DatabaseScheduler` together with a static `app.conf.beat_schedule` in `plane/celery.py`. The shortest existing interval is 5 min.
- **Decision**:
  - Each `DashboardDigest` stores `next_run_at` (UTC). It is computed by `plane/utils/dashboards/schedule.py::next_run(digest, after)` using `zoneinfo.ZoneInfo(timezone)`. For local times that do not exist (spring-forward gap), the digest is sent at the first valid local minute after the gap. For ambiguous local times (fall-back), the first occurrence (`fold=0`) is used. Monthly `month_day = -1` means the last day of the month.
  - A new beat entry `dispatch-due-dashboard-digests` runs every minute (`crontab(minute="*")`). It claims due digests with `select_for_update(skip_locked=True)`, advances `next_run_at` in the same transaction (so overlapping beats cannot send twice), and enqueues `send_dashboard_digest(digest_id, trigger="scheduled", run_id)`. With a 1-minute beat and per-recipient send tasks, delivery within 2 minutes is achievable (SC-004).
  - If the owner is inactive or no longer an admin/member, the digest is not sent. A `DashboardDigestSend` row with `status="skipped_owner_inactive"` is written, and workspace admins are emailed once per dashboard until ownership is transferred (`Dashboard.owner_inactive_notified_at`).
- **Alternatives**: A `django_celery_beat` `PeriodicTask` + `CrontabSchedule` per digest (it handles timezones). Rejected: its DST behaviour is harder to test, and it is harder to keep exactly-once semantics with many rows.

## R-12 Digest rendering and email (FR-029–FR-031, FR-034)

- **Findings**: Emails are sent with `EmailMultiAlternatives` and `get_connection(...)` from `get_email_configuration()` (`plane/license/utils/instance_value.py`). Templates live under `apps/api/templates/emails/`. The Python stack has no chart or image library.
- **Decision**:
  - Images are rendered server-side with **matplotlib** (Agg backend, light theme, 2× DPI PNG ≤ 120 KB per widget), added with `uv add matplotlib==<latest 3.x>` to the main dependency group, with `uv.lock` committed. They are embedded as inline CID attachments, and the key numbers (totals, top groups, Number values, External values) are written into the HTML so they show even with images blocked.
  - One snapshot per send: render once from the owner's view (R-03 with the owner's visibility and `saved_filters`), then build one message per recipient.
    - Member recipients: images, numbers, plus one CSV per Table widget (columns per R-08, rows from the owner's visibility).
    - External recipients: the same images and numbers, but Table widgets appear as "N work items" only, with no CSV. Assignee display names can appear in chart labels, consistent with FR-037.
  - Sender: `"{WorkspaceDashboardSetting.digest_sender_name or instance EMAIL_FROM name}" <instance EMAIL_FROM address>`. Only the display name changes, so SPF/DKIM keep working.
  - New template `apps/api/templates/emails/dashboards/digest.html` plus a plain-text alternative. Headers `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058) point at the recipient's personal endpoint.
  - *Send preview to me*: rendered from the **requester's** visibility, sent only to the requester's address, and logged as trigger `preview`.
- **Alternatives**: (a) Headless Chromium screenshots of the space page. Rejected: a heavy new runtime in the worker image. (b) Inline SVG. Rejected: Gmail and Outlook do not render it. (c) Drawing charts with Pillow. Rejected: more custom code for the same result. *(confirm in review: matplotlib adds roughly 40 MB to the API image.)*

## R-13 Unsubscribe links (FR-031)

- **Decision**: Each recipient row gets a token from `secrets.token_urlsafe(32)`, created when the row is created. Only `sha256(token)` is stored, and the token appears only in the email. The public endpoints are `GET /api/public/dashboard-digests/unsubscribe/<token>/` (status: active / unsubscribed / no longer active, showing only the digest subject and the masked recipient) and `POST` on the same URL (performs the unsubscribe). The space app page `/dashboards/unsubscribe/:token` shows a confirm button, so link scanners that prefetch GET do not unsubscribe people. One-click POST from mail clients is supported via RFC 8058. If the dashboard or digest is deleted, both calls return the neutral "no longer active" state. The endpoints are throttled with the anonymous rate.
- **Alternatives**: Signed stateless tokens. Rejected: a stored hash allows exact per-recipient revocation, and there is nothing to rotate.

## R-14 Public page and embeds (FR-035–FR-039, SC-003, SC-007, SC-008)

- **Findings**: Published boards use `DeployBoard` (`anchor = uuid4().hex`, unique), served by `plane/space` under `/api/public/anchor/<anchor>/…` and rendered by `apps/space`. Neither `apps/space/nginx/nginx.conf` nor `apps/proxy/Caddyfile.ce` sets `X-Frame-Options` for the space app. Django's `XFrameOptionsMiddleware` affects API responses only, and those are fetched by XHR, not framed.
- **Decision**:
  - **Public share** reuses `DeployBoard` with a new `entity_name="dashboard"` choice (`entity_identifier=dashboard.id`). Turning it on creates the row (a new anchor). Turning it off soft-deletes the row. Rotating replaces `anchor` with a fresh `uuid4().hex`. Re-enabling after "off" always issues a new anchor.
  - **Embed code** is stateless, which keeps per-load database reads off the hot path: a JWT (PyJWT, already a dependency) with HS256, signed with a key derived from `SECRET_KEY` with the purpose salt `"plane.dashboard.embed"`. Payload: `{v:1, did, wid, gen: sha256(anchor)[:16], th: "light"|"dark", iat, exp: iat+365d}`. Copying an embed code is refused (409) while public access is off.
  - **Revocation check**: every public or embed load reads `wsdash:share:{dashboard_id}` from the cache (TTL 60 s). On a miss it is rebuilt from the database: share row present, `gen` matches, dashboard not deleted, workspace flag on, workspace `allow_public_dashboards`, instance `ENABLE_PUBLIC_DASHBOARDS`, owner active. Every state change (toggle, rotate, delete, flag/setting change, owner deactivation via the dashboard owner check) also **deletes** the key, so revocation is normally immediate and at most 60 s late (SC-008).
  - **Payload containment**: a dedicated `PublicDashboardSerializer` / `PublicWidgetSerializer` built on an allow-list (title, type, position, display options, aggregated series/totals, Table row count, External `{value, unit, history, fetched_at, stale}`). Group labels for assignees use `display_name` only. Group keys are replaced by opaque per-response indexes, so no project, state, label, cycle or module UUIDs are exposed. Work-item identifiers, titles, comments and emails cannot appear, because the public path never queries row-level data. Contract tests assert the absence of forbidden keys (SC-007).
  - **Public actions refused**: there are no public routes for CSV, table rows or drill-in. Requests to the authenticated routes without a session get 401, and public tokens are not accepted there.
  - **Embed rendering**: the space route `/embed/dashboards/:token` renders a chrome-less view (CSS grid layout, `@plane/blocks` charts). Expired, invalid and revoked tokens all show the same neutral "This dashboard is unavailable" view. The API returns `404 {"error":"unavailable"}` for invalid or revoked tokens and `410 {"error":"expired"}` for expired ones; the space app shows the "expired" variant only for 410, which reveals nothing about the dashboard (FR-039).
- **Alternatives**: Storing embed codes as rows. Rejected: unbounded rows and a database read per load, against the PRD goal. Pure stateless tokens without the share check. Rejected: not revocable (spec decision 7).

## R-15 Feature flag and instance/workspace settings (FR-041)

- **Findings**: Community edition has no feature-flag service. Instance settings are key/value rows defined in `plane/utils/instance_config_variables/core.py` and read with `get_configuration_value`. The admin app (`apps/admin`) has pages per settings group.
- **Decision**:
  - Instance config keys (env-overridable, edited in the admin app under a new "Dashboards" page): `ENABLE_DASHBOARDS_BY_DEFAULT` = "1", `ENABLE_PUBLIC_DASHBOARDS` = "1", `ENABLE_EXTERNAL_METRIC_WIDGETS` = "1", `ALLOW_INTERNAL_DASHBOARD_SOURCES` = "0".
  - Workspace-level flag: `WorkspaceDashboardSetting.is_enabled`, created lazily with the default from `ENABLE_DASHBOARDS_BY_DEFAULT`. Instance admins toggle it per workspace through the instance workspace API. When it is off, every dashboard endpoint returns 404 `feature_disabled`, beat tasks skip the workspace, and data is kept.
  - Workspace admin settings (web → Workspace settings → Dashboards): `allow_public_dashboards` (default true), `internal_sources` (only shown when allowed), `digest_sender_name`.
- **Alternatives**: An env-only flag. Rejected: it cannot be set per workspace.

## R-16 Activity feed and send log (FR-042)

- **Findings**: There is no workspace-level activity feed. Activities are per issue (`IssueActivity`) or per user.
- **Decision**: Add a `DashboardActivity` model (workspace-scoped; `dashboard` FK `SET_NULL` plus a `dashboard_name` snapshot, so the entry survives deletion; `actor`, `verb`, `old_value`, `new_value`, `created_at`). It is written synchronously in the same transaction as each audited change. Exposed via `GET /api/workspaces/<slug>/dashboard-activity/` (workspace admins, paginated) and `GET …/dashboards/<id>/activity/` (people who can manage). The web app shows it in Workspace settings → Dashboards → Activity. Digest sends are logged in `DashboardDigestSend` (digest, trigger, recipient_count, status, actor).
- **Alternatives**: Building a general workspace activity system. Out of scope. *(confirm in review: "workspace activity feed" is interpreted as this workspace-admin dashboard activity view.)*

## R-17 Permission resolution (FR-003–FR-006, FR-040)

- **Decision**: A single resolver, `plane/utils/dashboards/access.py::resolve_dashboard_role(user, dashboard) -> Role`, where Role is one of `owner | editor | viewer | admin_manager | none`. It is evaluated on every request with no caching, so changes apply on the next request (FR-006):
  1. The person must be an active `WorkspaceMember`; otherwise `none`.
  2. Owner ⇒ `owner`, but only while the owner's workspace role is ≥ MEMBER.
  3. Active `DashboardMember` editor and workspace role ≥ MEMBER ⇒ `editor`. If the editor has been downgraded to guest, they are treated as a viewer.
  4. Viewer membership with access mode `specific`, or any active member when access is `workspace` ⇒ `viewer`.
  5. Workspace admin ⇒ `admin_manager`. They can manage via the matrix; they can view data only when 4 applies, and in that case `viewer` capabilities are added.
  - DRF permission classes map each endpoint action to the FR-040 matrix (see [contracts/app-api.md](./contracts/app-api.md)). Dashboards a person cannot view return **404** (not 403), so private dashboards are not revealed (US2-1). Actions on a visible dashboard that the person is not allowed to do return 403.
- **List**: `GET dashboards/` returns only dashboards the person can view. `GET dashboards/?scope=manage` (workspace admins) returns every dashboard with metadata only (name, owner, access, public state, widget count) and no widget data (FR-005).
- **Editor project picker (FR-014)**: `GET dashboards/<id>/eligible-projects/` returns projects (not archived or deleted) where both the dashboard owner and the requester have an active project membership of any role. Widget save rejects any *newly added* project id outside this set. Project ids already on a widget that the editor cannot see are preserved untouched, and are hidden from the editor's serialized config as `hidden_project_count: n` (US2-4).

## R-18 Presentation mode (FR-009)

- **Decision**: A web route `/:workspaceSlug/dashboards/:dashboardId/present` with no app chrome (it renders outside the sidebar layout) and the Fullscreen API. It refetches the batch data endpoint every 5 min. On 401/403/404 it clears all widget data and shows the "access ended" state.

## R-19 Frontend placement

- **Decision**:
  - `packages/types/src/workspace-dashboard/` (types), `packages/constants/src/workspace-dashboard.ts` (enums, limits: 24 widgets, 20 external recipients, 5 digests, refresh intervals), `packages/services/src/workspace-dashboard/` (`WorkspaceDashboardService`, `SitesWorkspaceDashboardService` following the existing `sites-*.service.ts` pattern), and `packages/utils/src/workspace-dashboard/` (pure helpers: layout validation, filter merge, chart-data mapping) with vitest tests (see R-23).
  - `apps/web`: routes in `app/routes/core.ts` (`:workspaceSlug/dashboards`, `:workspaceSlug/dashboards/:dashboardId`, `…/present`, plus Workspace settings → Dashboards); stores in `store/workspace-dashboard/` (`dashboard.store.ts`, `widget.store.ts`, `digest.store.ts`) registered in `root.store.ts`; hooks in `hooks/store/use-workspace-dashboard.ts`; components in `components/workspace-dashboard/`.
  - Sidebar: the existing `dashboards` item gets `GUEST` access added, so guests can open Workspace or shared dashboards. The list shows only dashboards they can view, and the create button is hidden for them. The item is hidden when the workspace flag is off.
  - `apps/space`: routes `dashboards/:anchor`, `embed/dashboards/:token`, `dashboards/unsubscribe/:token`, plus `store/workspace-dashboard.store.ts`.
  - `apps/admin`: a new `(dashboard)/dashboards` settings page for the four instance keys, plus a per-workspace flag toggle on the workspace list.
  - i18n: a new namespace `dashboard` (registered in `packages/i18n/src/constants/namespaces.ts`) with keys in every locale (the `translate` skill and `sync:check`).

## R-20 Rate limits (FR-021, FR-032, edge case "Send-now abuse")

- **Decision**:
  - *Test connection*: a DRF `SimpleRateThrottle` subclass `DashboardTestConnectionThrottle` (scope `dashboard_test_connection`, 10/min per user) in `plane/throttles/`.
  - *Send preview*: scope `dashboard_digest_preview`, 5/hour per user.
  - *Send now*: enforced in the database (`last_manual_send_at` checked and updated under `select_for_update`), 1 per digest per 5 min across all users, returning 429 with `retry_after`.

## R-21 Bounces (edge case "Digest recipient becomes invalid")

- **Findings**: Plane has no bounce-webhook or inbound-mail processing.
- **Decision**: SMTP-time rejections (`SMTPRecipientsRefused`, 5xx on `RCPT TO`) and send exceptions are recorded per recipient (`last_delivery_status="failed"`, `last_error`, `last_attempt_at`) and shown to the owner in the digest editor. Asynchronous bounces (DSN emails received later) are out of scope for v1. *(confirm in review)*

## R-22 Duplicate (FR-010)

- **Decision**: `POST dashboards/<id>/duplicate/` is allowed for viewers whose workspace role is ≥ MEMBER (guests get 403). In one transaction it creates a Private dashboard owned by the requester with `saved_filters`, `layout`, and widgets with `config_version=1`. Project ids outside the requester's active memberships are removed. External sources are copied without `header_value_encrypted` (status `credentials_needed`) unless the requester is the owner or an editor of the source. Members, digests, share and activity are not copied. A `created` activity is written with `{"duplicated_from": source_id}`.

## R-23 Testing approach

- **Decision**:
  - Backend: pytest in the existing layout. `plane/tests/unit/utils/dashboards/` covers visibility, aggregate, cache key, json_path, schedule/DST, embed token and HARD_BLOCKED validation. `plane/tests/unit/bg_tasks/` covers digest dispatch/send, the external fetch task and the warmer. `plane/tests/contract/app/test_dashboard_*_app.py` covers the permission matrix, visibility parity, the editor picker, duplicate, digests and settings. `plane/tests/contract/space/test_dashboard_public_*.py` covers payload containment, revocation and expiry. SSRF tests extend `test_url_security.py` / `test_ssrf_advisories.py` patterns with mocked DNS.
  - Frontend: vitest for the pure helpers in `packages/utils`. That package has no test runner today, so add `vitest` (`catalog:`) and a `test` script the same way `packages/services` does; this is the framework the monorepo already uses. `packages/blocks` already uses vitest if shared chart wrappers are added there. `apps/web` and `apps/space` have no unit-test runner, so UI is validated with [quickstart.md](./quickstart.md).
