# Contract: Instance administration API and background jobs

## Instance administration (`/api/instances/…`, `apps/api/plane/license`, `InstanceAdminPermission`)

| Method & path | Behaviour |
|---|---|
| `GET/PATCH /api/instances/configurations/` (existing) | Now also carries the `DASHBOARDS` category keys: `DASHBOARDS_ENABLED_BY_DEFAULT`, `DASHBOARDS_PUBLIC_ENABLED`, `DASHBOARDS_EXTERNAL_WIDGETS_ENABLED`, `DASHBOARDS_INTERNAL_SOURCES_ENABLED` (values `"0"`/`"1"`) |
| `GET/PATCH /api/instances/workspaces/<workspace_id>/dashboards/` | `{is_enabled}` — the per-workspace rollout switch |
| `GET /api/instances/dashboards/metrics/?from=&to=` | Daily measures of FR-059 (numbers only) |

Effects of switching off (must apply to existing dashboards within 1 minute):

| Switch | Effect |
|---|---|
| Workspace `is_enabled` off | Every in-app and public dashboard route for the workspace answers as not found; no digests sent; no preparation or external refreshes |
| `DASHBOARDS_PUBLIC_ENABLED` off, or workspace `allow_public` off | Public pages and embeds answer `unavailable`; turning public access on is refused; embed codes cannot be issued |
| `DASHBOARDS_EXTERNAL_WIDGETS_ENABLED` off | No external request is made (save check, test, refresh); widgets report `disabled` |
| `DASHBOARDS_INTERNAL_SOURCES_ENABLED` off | Workspace internal-source lists are not offered, not accepted and not applied |

The admin app (`apps/admin`) gets a "Dashboards" page with the three capability switches, the default-enabled switch and a per-workspace toggle in the workspace list.

## Background jobs (`apps/api/plane/bgtasks/dashboard_*.py`, scheduled in `plane/celery.py`)

| Task | Schedule | Contract |
|---|---|---|
| `dispatch_due_dashboard_digests` | every minute | Claims digests with `next_run_at ≤ now`, advances `next_run_at`, enqueues `send_dashboard_digest(digest_id, scheduled_for)`. A digest is claimed at most once per occurrence |
| `send_dashboard_digest` | on demand | Re-checks at run time: workspace enabled, dashboard exists, owner active, recipients active. Builds content once for owner ∩ saver scope; sends one email per recipient; writes one `DashboardDigestSend` row. Arguments are ids only |
| `refresh_due_external_widgets` | every minute | Claims external widgets with `next_fetch_at ≤ now` by conditional update (never more often than the interval), enqueues `refresh_external_widget(widget_id)` |
| `refresh_external_widget` | on demand | One protected fetch (research.md §6); on success updates value/history; on failure keeps the last value and stores the failure summary. Skips when the capability or workspace is off. Soft time limit above the 10 s fetch limit |
| `prepare_recent_dashboards` | every 8 minutes | Fans out `prepare_dashboard(dashboard_id)` for dashboards opened within 7 days in enabled workspaces |
| `prepare_dashboard` | on demand | For each recent viewer (capped) and the owner when public, recomputes that person's scope and stores results under that scope's key only |
| `rollup_dashboard_metrics` | daily | Moves Redis counters into `DashboardDailyMetric` |

No task receives, logs or returns a header value, a work-item title, or an email body.
