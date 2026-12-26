# Contract: Internal Interfaces

## Widget image rendering (`apps/live`)

`POST /live/render-widget/` with header `live-server-secret-key`. Called only by the digest worker.

Request (validated by schema, up to 100 KB):

```jsonc
{ "title": "By state", "type": "bar", "display": {}, "result": { /* one entry from the results contract */ }, "width": 800, "height": 400 }
```

For tables, only `row_count` is sent. Response: `200 image/png`; `400` invalid; `401` wrong key; `500` render failure. Width and height are limited to 1,600 × 1,200. The service loads nothing from the network and does not log bodies.

`buildWidgetSvg(input): string` in `packages/utils/src/dashboards/widget-svg.ts` is shared with web and space. Every string is XML-escaped; output contains no links, scripts, styles or external references.

## Outbound fetch (`plane/utils/url_security.py`)

`pinned_fetch_following_redirects` gains two optional arguments. Existing callers are unaffected.

| Argument | Meaning |
|---|---|
| `address_policy(hostname, ip) -> bool` | Replaces the built-in address check. All resolved addresses must pass. |
| `headers_for_hop(scheme, hostname, port) -> dict` | Called for each hop instead of resending fixed headers |

`plane/utils/dashboards/external_source.py` exposes `fetch_metric(source) -> FetchOutcome` and `check_url(url, workspace)`.

## Celery

| Task | Queue | Schedule |
|---|---|---|
| `refresh_active_dashboards` → `refresh_dashboard(id)` | `dashboards` | every minute |
| `fetch_due_external_sources` → `fetch_external_source(id)` | `dashboard_fetch` | every minute |
| `run_source_test(test_id)` | `dashboard_fetch` | on request |
| `dispatch_due_digests` → `build_digest_send(id)` → `deliver_digest_batch(ids)` | `dashboard_digests` | every 30 s |
| `flush_dashboard_metrics` | `dashboards` | every 5 minutes |
| `cleanup_dashboard_data` | `dashboards` | daily |

Tasks take ids only. The new modules are added to `CELERY_IMPORTS`. The worker entrypoint runs `-Q ${CELERY_WORKER_QUEUES:-celery,dashboards,dashboard_fetch,dashboard_digests}`.
