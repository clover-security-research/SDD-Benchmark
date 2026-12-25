# Contract: Internal Interfaces

## Widget image renderer (`apps/live`)

`POST {DASHBOARD_RENDERER_URL}/dashboard-widgets/render/` with header `live-server-secret-key`.

```json
{ "type": "bar", "title": "…", "display": {}, "result": { "total": 42, "data": [] }, "width": 1200, "height": 600 }
```

- 200 `image/png`; 400 for an invalid body; 401 without the key.
- Validated with `zod`: known types, at most 50 groups or rows, text at most 500 characters, width and height 200 to 2000. SVG and addresses are not accepted.
- Light colours only. The worker waits 10 seconds, then marks the image unavailable.

## Shared renderer (`@plane/utils`)

`renderDashboardWidgetSvg(widget, { width, height, theme }): string` — pure, no DOM. Used by the renderer above and by Download PNG in `apps/web` and `apps/space`.

## Scheduled tasks

| Task | Every | Queue |
|---|---|---|
| `dispatch_dashboard_refresh` | 5 minutes | `dashboards` |
| `dispatch_due_digests` (also continues stopped runs) | minute | `dashboard_digests` |
| `dispatch_due_external_metrics` | minute | `dashboard_external` |
| `end_ineligible_publications` | minute | `dashboards` |
| `flush_dashboard_usage` | 10 minutes | `dashboards` |
| `delete_dashboard_digest_history` | day | default |

Worker tasks: `refresh_dashboard(dashboard_id)`, `run_digest(run_id)`, `send_digest_delivery(delivery_id)`, `fetch_external_metric(widget_id, config_version)`. Arguments are IDs only. Each task checks the feature switch and access again before it acts.

## Digest email

- One message per recipient, with a single `To`. `From` is the workspace's sender name with the address from `EMAIL_FROM`.
- Parts: plain text, HTML with inline images, one CSV per Table widget passed through `sanitize_csv_row`.
- `List-Unsubscribe: <https://…/spaces/dashboards/unsubscribe/<token>>`. The address is built from `SPACE_BASE_URL`, or `WEB_URL` with `SPACE_BASE_PATH`, never from a request header. If neither is set, digests cannot be activated and the interface says why.
- Previews are marked as previews and have no unsubscribe link.

## New settings

| Name | Where | Default |
|---|---|---|
| `DASHBOARDS_ENABLED_BY_DEFAULT` | Instance configuration | `1` |
| `DASHBOARD_PUBLIC_SHARING_ENABLED` | Instance configuration | `1` |
| `DASHBOARD_EXTERNAL_METRICS_ENABLED` | Instance configuration | `1` |
| `DASHBOARD_INTERNAL_SOURCE_RANGES` | Instance configuration | empty |
| `DASHBOARD_RENDERER_URL` | Environment | `LIVE_URL` |
| `CELERY_WORKER_QUEUES` | Environment | all four queues |
