# Research: Workspace Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question for the plan. Each entry uses the format Decision / Rationale / Alternatives considered. Existing code paths are project-relative.

Decisions taken without a human to answer are marked **(decided without clarification)**. Each one can be changed before `/speckit-tasks`.

---

## 1. Existing code this feature builds on

Findings from reading the repository:

- **Workspace Analytics**: `apps/api/plane/app/views/analytic/base.py` (`AnalyticsEndpoint`) builds charts with `build_graph_plot` (`plane/utils/analytics_plot.py`) and `issue_filters` (`plane/utils/issue_filters.py`). Its visibility rule is `project__project_projectmember__member=request.user`, `is_active=True`, `deleted_at__isnull=True`. This is the rule FR-013 asks us to match.
- **Advanced analytics**: `plane/app/views/analytic/advance.py` and `plane/utils/build_chart.py` use `get_analytics_filters` (`plane/utils/date_utils.py`) and the same project-membership rule.
- **Saved analytic views**: `plane/db/models/analytic.py` (`AnalyticView`, JSON `query`). Not reused as a model, because dashboards need widgets, layout, sharing and public state.
- **Public sharing precedent**: `plane/db/models/deploy_board.py` (`DeployBoard`, random `anchor`, `is_disabled`). The public-link idea matches it, but the dashboard token scheme (below) is different.
- **SSRF-safe HTTP**: `plane/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`, `read_capped_body`) and `plane/utils/ip_address.py` (`resolve_and_validate`, `validate_url`, `is_blocked_ip`). The module docstring says redirects are followed manually with re-validation and IP pinning. This matches FR-018, FR-019 and FR-020.
- **Email**: `plane/utils/email.py` (`generate_plain_text_from_html`) and `plane/bgtasks/*_email_task.py` (Celery tasks that send via Django email). Templates live in `apps/api/templates`.
- **Celery**: `plane/celery.py` defines `beat_schedule` (5-minute, hourly, daily crontabs) and uses `DatabaseScheduler` from django_celery_beat. Tasks are autodiscovered from `plane/bgtasks`.
- **Cache**: `plane/utils/cache.py` (`cache_response`, `invalidate_cache_directly`) uses Django cache (django-redis).
- **Permissions**: `plane/app/permissions/base.py` defines `ROLE` (ADMIN 20, MEMBER 15, GUEST 5) and `allow_permission(allowed_roles, level=...)`.
- **Storage**: `plane/settings/storage.py` (`S3Storage`), with the recent fix that sets `location` in `__init__`.
- **Frontend charts**: `apps/web/package.json` already depends on `recharts` (catalog). `packages/blocks` exports chart wrappers (`./charts/bar-chart`, `./charts/pie-chart`, `./charts/line-chart`, ...).
- **Frontend analytics UI**: `apps/web/components/analytics/*` and the route `apps/web/app/(all)/[workspaceSlug]/(projects)/analytics/[tabId]/`.
- **Sidebar**: `apps/web/components/workspace/sidebar/helper.tsx` and `workspace-menu.tsx`.
- **Feature flags**: none found. `plane/utils/instance_config_variables/core.py` holds instance-wide env-backed switches (`ENABLE_SIGNUP`, `IS_GOOGLE_ENABLED`, ...). No per-workspace flag mechanism exists.
- **Migrations**: 125 migrations in `apps/api/plane/db/migrations` (latest `0125_reset_project_deploy_board_identity`). `apps/api/migrations_lockfile.txt` records the latest per app.
- **Public app**: `apps/space` (React Router) serves unauthenticated pages. The space API lives in `apps/api/plane/space/`.

---

## 2. Open questions resolved

### R1. Where the dashboard data lives

**Decision**: New Django models in `apps/api/plane/db/models/dashboard.py`. Section 3 of data-model.md lists them. One migration is generated with `makemigrations db -n dashboards` (lockfile updated by the command, never hand-edited).

**Rationale**: Dashboards are workspace-scoped, have many child rows (widgets, shares, digests, recipients, metric samples), and need DB-level constraints (for example, the 24-widget and 5-digest limits enforced in the service layer with row locks).

**Alternatives considered**:
- Store the whole dashboard as one JSON field on `Workspace`. Rejected: no per-widget revision or concurrency, and the 7-day metric sample history does not fit.
- Reuse `AnalyticView`. Rejected: it stores a single query, not a grid of widgets with sharing and public state.

### R2. Visibility of Plane data for a viewer

**Decision**: A widget's projects are intersected with the viewer's active project memberships (`ProjectMember.is_active`, `deleted_at IS NULL`), with the same filter `AnalyticsEndpoint` uses. Guests are project members too, so a guest sees only projects they belong to (FR-013). The widget result carries `hidden_project_count`, which is the number of widget projects removed by this rule. The result is empty (not zero) when the intersection is empty (edge case).

**Rationale**: Matches Analytics behaviour that the spec says to follow ("Work-item visibility, project membership and guest roles behave as in the current workspace Analytics"), and avoids a second visibility model.

**Alternatives considered**: Compute visibility from issue-level access rules. Rejected: Analytics does not do that, and the spec pins the behaviour to Analytics.

### R3. Precomputed results and SC-001/SC-002

**Decision**: Cache each widget result in Redis (Django cache) under the key
`dash:w:{widget_id}:r{widget_revision}:p{sha256(sorted visible project ids)}:f{sha256(filters)}`.
A beat task (`precompute_owner_views`, every 5 minutes) fills the owner's view for dashboards that have had a view in the last 24 hours, and for dashboards with public access on or a digest enabled. Cache TTL is 10 minutes. Editing a widget bumps its `revision`, which invalidates its keys.

**Rationale**: The spec says results are reused only among viewers with the same project set (Assumptions, "cache scope"). Keying by visible project set preserves FR-013 and SC-008. The owner's view is precomputed as required.

**Alternatives considered**:
- Per-user cache. Rejected: no reuse across 300 viewers, which breaks SC-001.
- No cache. Rejected: 12 widgets × 300 opens per minute would run 3,600 aggregate queries per minute.

### R4. Public page, embeds and token scheme

**Decision**: Each dashboard has `public_enabled` (bool) and `public_epoch` (int). The public link token and each embed code are signed with `django.core.signing` (HMAC with SECRET_KEY, salt `plane.dashboard.public`) and carry `{dashboard_id, epoch, issued_at}`. On each request the server checks `token.epoch == dashboard.public_epoch`, `public_enabled` is True, and for embeds `issued_at + 365 days > now`.
- Rotate: `public_epoch += 1`, new link issued (old link and all old embeds stop).
- Turn off: `public_enabled = False` and `public_epoch += 1` (embeds stop immediately, FR-039).
- Turn on: `public_enabled = True` and `public_epoch += 1` (old embeds from before the off do not come back, FR-039).
- Copy embed code: new signed token with the current epoch and a new `issued_at`. Each copy is valid for 365 days (FR-040).

**Rationale**: One integer change revokes everything, with no per-embed table and no lookup beyond the dashboard row, which keeps SC-003 (300 ms) and SC-007 (within 1 minute). The signing salt keeps tokens from being reused by other signed features.

**Alternatives considered**:
- Random token per embed in a table. Rejected: revocation requires a per-code row lookup and cleanup, and does not directly express "rotate invalidates all".
- JWT (PyJWT is a dependency). Rejected: `django.core.signing` is enough and avoids key handling in a second library.

### R5. External metric fetch

**Decision**:
- URL validated at save (`validate_url`) and at every redirect hop, through `pinned_fetch_following_redirects` with `allowed_hosts` = the workspace's internal sources (FR-020). Scheme must be http or https, and localhost is refused (FR-019).
- Timeout 10 s, body cap 1 MB via `read_capped_body`, redirect cap 5 (FR-018, FR-021).
- JSON path: a small dotted/bracket path (for example `data.uptime[0].value`). Non-numeric or missing result is a failed fetch (edge case).
- On success: append a `DashboardMetricSample(value, fetched_at, status=ok)`, update `last_good_value` and `last_fetched_at`. On failure: append a sample with `status=error` and `status_code` and a 4 KB `response_excerpt`. Update `last_error`. The last good value is kept (FR-022).
- Refresh: `dispatch_due_metric_fetches` (every minute) selects widgets with `next_fetch_at <= now` using `FOR UPDATE SKIP LOCKED`, then queues `fetch_metric_widget` per widget. `next_fetch_at = now + refresh_interval_minutes`.
- Retention: `prune_metric_samples` (daily) removes samples older than 7 days (FR-023). Sparkline uses the last 7 days, capped at 200 points.

**Rationale**: Reusing the existing SSRF helpers avoids a second implementation. The rebinding-safe pinning is already tested in this repo.

**Alternatives considered**: `requests.get` with a manual check. Rejected: the docstring of `url_security` explains a DNS rebinding gap in that approach.

### R6. Header secret

**Decision**: The external metric header value is stored encrypted with Fernet (`cryptography`). The key is derived from `settings.SECRET_KEY` with HKDF (salt `plane.dashboard.header`). Serializers use two classes: an owner/editor serializer that returns `header_name` and `has_header_value: true` (never the value), and a viewer serializer that omits both. The plaintext is never returned by any endpoint, including "Test connection". To keep the header "filled in for later edits" (FR-017), the editor UI shows a masked placeholder for a saved value and only sends a new value when the editor types one. Duplicating copies the ciphertext, so the new owner's widget works without the new owner ever seeing the value (edge case, FR-024).

**Rationale**: The spec requires the header to be usable by the fetch job and hidden from viewers and dumps. Encryption at rest protects against a database-only leak. The masked UI keeps "stays filled in" by showing "•••• (saved)" and allowing replacement.

**Alternatives considered**: Plain text column. Rejected: stores a bearer token unencrypted. A secrets manager. Rejected: not used elsewhere in this repo.

**Release note** (T133, decision D54): the repo has no release-notes file, so the text lives here and goes into the release PR description. Suggested wording:

> Rotating `SECRET_KEY` makes the header values stored for external metric widgets unreadable. Those widgets then report the error code `header_unreadable` until an editor opens the widget and enters the header value again. No other data is affected.

The code treats a failed decryption as a failed fetch with error code `header_unreadable` (`plane/bgtasks/dashboard_metric_task.py`). The editor shows the saved header as a masked value; typing a new value replaces it.

### R7. Digests: scheduling, DST and dispatch

**Decision**:
- Schedule stored as `frequency` (daily | weekly | monthly), `weekdays` (0–6 for weekly), `day_of_month` (1–28 for monthly), `local_time`, and `time_zone` (IANA name).
- `next_run_at` is computed with stdlib `zoneinfo`, not pytz (pytz is in the repo, but `zoneinfo` handles DST gaps and folds correctly and is the stdlib choice). A local time that falls in a DST gap runs at the first valid instant after the gap. A local time in a fold runs once, at the first occurrence (edge case, "not skipped or doubled").
- `dispatch_due_digests` runs every minute, selects digests with `next_run_at <= now` and `enabled` using `FOR UPDATE SKIP LOCKED`, and queues `send_dashboard_digest(digest_id, trigger="scheduled")`. Advancing `next_run_at` happens in the same transaction as the dispatch, so a crash cannot double-send.
- `send_dashboard_digest` builds the owner snapshot once (see R8), then creates one email per active recipient (FR-028), each with its own unsubscribe token.

**Rationale**: The 2-minute SLA (FR-027, SC-004) needs a 1-minute dispatcher. `SKIP LOCKED` and advancing `next_run_at` in the same transaction give at-most-once per schedule slot.

**Alternatives considered**: One django_celery_beat `PeriodicTask` per digest. Rejected: thousands of rows and reload churn in DatabaseScheduler.

### R8. Digest snapshot and PNG rendering

**Decision**: Use a headless-Chromium renderer, a separate worker image `apps/digest-renderer` (Playwright, Python, `uv` managed like the API). It renders the read-only public route `/public/dashboards/<token>?theme=light&render=1` from `apps/space`, using a short-lived render token (signed, 10-minute lifetime, bound to the digest run and the owner's epoch), and returns one PNG per widget (element screenshot by widget id) and the CSV bytes come from the API, not the renderer.
The API calls the renderer with a shared secret (`DASHBOARD_RENDERER_URL`, `DASHBOARD_RENDERER_TOKEN`). PNG and CSV files are stored in S3 under `dashboards/digests/{digest_id}/{run_id}/` and attached or linked per the email contract.

**Rationale**: The spec requires each recipient to receive "the same snapshot, rendered as the dashboard owner would see it" (FR-028) and PNG of each widget (FR-027). Rendering the same React route guarantees this. A renderer also keeps Chromium out of the API image.

**Alternatives considered**:
- matplotlib or Plotly/kaleido on the API side. Rejected: second chart implementation, drift from the UI, and a new heavy dependency on the API image.
- cairosvg from server-generated SVG. Rejected for the same drift reason.
- Send only numbers and CSV, no PNG. Rejected: violates FR-027.

**Risk**: This is the largest new infrastructure item. It is recorded in Complexity Tracking. If it cannot ship, FR-027 needs a spec change. Tasks must include an image-size and memory budget test.

### R9. Email sending and sender name

**Decision**: Use the existing Django email backend and the existing email helpers. Each email sets `From` to `"{digest_sender_name}" <{DEFAULT_FROM_EMAIL}>` (FR-031). The default sender name is the workspace name. Email body: HTML + text via `generate_plain_text_from_html`. Unsubscribe link: `/public/dashboards/unsubscribe/<token>` on the space app (FR-030).

**Rationale**: Reuses "the workspace's existing email setup" (Dependencies in spec).

### R10. Feature flag and workspace settings

**Decision**: `WorkspaceDashboardSettings` (one row per workspace, created lazily) holds:
- `is_enabled` (the `dashboards` flag, default False, FR-047)
- `internal_sources` (JSON list of hosts or CIDR ranges, FR-020)
- `digest_sender_name` (FR-031, FR-046)
- `public_dashboards_allowed` (default True, FR-046)

Instance-wide switches are added to `plane/utils/instance_config_variables/core.py`:
`ENABLE_PUBLIC_DASHBOARDS` (default "1") and `ENABLE_EXTERNAL_METRIC_WIDGETS` (default "1") (FR-045). The frontend reads them through the existing instance-config endpoint.

**Rationale**: No per-workspace flag mechanism exists in the repo, so a settings row is the lightest option. It also holds the admin settings from FR-046 in one place.

**Alternatives considered**: a JSON key on `Workspace`. Rejected: no typed constraints and no clean place for defaults.

### R11. Concurrent widget edits

**Decision**: `DashboardWidget.revision` (int) increments on each save. A PATCH may send `base_revision`. If it differs from the stored revision, the save still succeeds (last save wins, Assumptions), and the response includes `conflict: {widget_changed_since_open: true, updated_by}`. The editor UI shows the notice to the user whose change was overwritten (edge case).

**Rationale**: Matches the spec decision exactly, without blocking saves.

### R12. Activity feed

**Decision**: Dashboard create, delete, sharing changes, public access on/off, and digest runs are written through `plane/services/dashboard/activity.py`. Entries go to the existing workspace activity mechanism if one exists for non-issue entities; otherwise to a new `DashboardActivity` table (verb, dashboard_id, digest_id, trigger, recipient_count, actor, created_at, no recipient addresses per Assumptions).
**Check result (T016, 2026-12-24)**: no existing model fits, so `DashboardActivity` was added (`plane/db/models/dashboard.py`, migration `0126_dashboards`). Candidates checked in `apps/api/plane/db/models`:
- `IssueActivity` (`issue.py`): issue-bound and `ProjectBaseModel`, so `project` is required. Dashboards are workspace-level, and `ExportWorkspaceUserActivityEndpoint` reads this table, so dashboard rows would leak into issue activity exports.
- `APIActivityLog` (`api.py`): logs API requests, not user-visible changes.
- `PageLog` (`page.py`), `WebhookLog`, `EmailNotificationLog`, `ExporterHistory`: each is tied to one domain (pages, webhooks, email, exports).
No generic workspace activity table exists. Writes go through `plane/services/dashboard/activity.py` only, which takes counts and never addresses.

### R13. Presentation mode

**Decision**: Client-side route `dashboards/[dashboardId]/present`. Refresh by re-requesting widget data every 5 minutes (FR-008). Personal filters are kept (Acceptance 3 of US6). No server state.

### R14. Duplicate

**Decision**: Duplicate copies the dashboard row (new owner, name "… (copy)", `public_enabled=False`, `public_epoch` reset), widgets (new ids, revision 1), layout, filter defaults, and encrypted header ciphertext. Digests and shares are not copied (FR-007). The copy's metric widgets fetch on their own schedule.

### R15. Testing approach

**Decision**:
- Backend unit tests (`plane/tests/unit/services/dashboard/`): visibility intersection, hidden-project count, DST schedule math, URL/redirect rules (with fake resolver), JSON path extraction, token epoch rules, header encryption round-trip, digest limits.
- Backend contract tests (`plane/tests/contract/app/test_dashboard_*_app.py`): permission matrix from the spec table, guest scope, 24-widget and 5-digest limits, header never returned to viewers.
- Space contract tests (`plane/tests/contract/space/test_dashboard_public_*.py`): no titles, comments or contact details in any public response (SC-006), CSV not offered, row-count-only tables, epoch behaviour.
- Renderer: an integration test in the docker test stack with a fixture dashboard, checking one PNG per widget.
- Frontend: component tests for widget editors and the external metric test flow, using each package's existing runner.

Run through `docker-compose-test.yml` per AGENTS.md.

---

## 3. Items the spec leaves to planning, with decisions

| Spec item | Decision |
|-----------|----------|
| Where the public page runs | `apps/space` (no-login app already used for deploy boards) |
| Embed size and theme | iframe shell with `theme=light` by default; the owner can pick light or dark in the embed dialog |
| Digest attachment vs link | Inline PNG images via CID plus CSV attachments; if one email exceeds 10 MB, PNGs are linked instead (decided without clarification) |
| Maximum digest recipients per email | Recipients are one email each (FR-028), so no per-email cap beyond the 20-external limit |
| Metric sample storage | Postgres rows, 7-day retention (FR-023); no time-series store |
| Language strings | New `dashboards` namespace in every locale, en first |

---

## 4. Known risks carried to tasks

1. Renderer (R8) is new infrastructure. Needs Docker image, memory limits and a timeout.
2. Digest external recipients receive CSV with work-item titles (spec Assumptions, "digests carry owner's data"). This is a deliberate exception to the public-page rule, and it needs a privacy review before beta.
3. SECRET_KEY rotation makes stored header values unreadable (R6).
4. Activity-feed location unverified (R12).
5. `react-grid-layout` licence and bundle size need a check when added to the catalog.
   **Result (T001, 2026-12-24)**: pinned `3.1.0` in `pnpm-workspace.yaml`. Licence MIT, compatible with AGPL-3.0 use. Bundled with esbuild (minify, `react` and `react-dom` external, includes `react-draggable` and `react-resizable`): about 107 KB minified, about 36 KB gzipped. It is the largest new frontend dependency, so the grid should be loaded only on the dashboard routes.
