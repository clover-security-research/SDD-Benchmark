# Contract: Background jobs, cache keys, activity & metrics

## Celery tasks (`plane/bgtasks/`)
| Task | Trigger | Contract |
|---|---|---|
| `dispatch_due_digests` | beat, every 1 min | Creates `DigestRun(digest, occurrence_at)` (unique) then enqueues `send_digest_run`; advances `next_run_at` (DST-safe). Skips disabled workspace/dashboard, paused (owner deactivated) |
| `send_digest_run(run_id)` | dispatcher / send-now | Per member: audience-scoped render + Table CSV; one shared aggregate render for external recipients (no CSV, row counts); header-safe subject/sender; unsubscribe link per recipient; skips unsubscribed/removed members; logs `{digest_id, trigger, recipient_count}` |
| `prewarm_dashboards` / `prewarm_dashboard(id)` | beat, every 10 min | Dashboards with `last_opened_at` ≤7 days; warms owner-aggregate scope + recent viewer scopes; dedicated queue; never writes a result under a broader scope key |
| `refresh_external_metrics` | beat, every 1 min | Refreshes widgets whose interval elapsed; applies SSRF/redirect/header policy; keeps last good value |
| `revoke_public_access(dashboard_id, reason)` | owner removed/deactivated, workspace or instance switch, delete | Bumps epoch/tombstone in Redis, sets paused reason |

All tasks check `dashboards_enabled` and instance toggles at execution time.

## Cache / Redis keys
- `dash:res:{widget}:{config_version}:{scope_hash}:{filters_hash}` TTL 600 s
- `dash:pub:epoch:{link_id}`, `dash:pub:off:{dashboard_id}`
- `dash:scopes:{dashboard}` ZSET (scope_hash → project ids)
- `dash:lock:{key}` stampede locks; throttle counters via DRF throttles

## Activity events (`DashboardActivity`)
`created`, `deleted`, `sharing_changed`, `ownership_transferred`, `public_enabled`, `public_disabled`, `link_rotated` — with actor, never secrets.

## Metrics (structured log/OTLP counters)
`dashboards.created`, `dashboards.weekly_viewers`, `dashboards.digests_sent{trigger}`, `dashboards.public_enabled`, `dashboards.embed_loads`, `dashboards.widget_compute_ms{p50,p95}`, `dashboards.cache{hit,miss}`, `dashboards.external_fetch{ok,fail,latency_ms}` — labelled by workspace id only (no user or secret data).

## Config
- Instance (`instance_config_variables`): `ENABLE_PUBLIC_DASHBOARDS` (default 1), `ENABLE_EXTERNAL_METRICS` (default 1). Env: `ENABLE_DASHBOARDS`, `DASHBOARDS_HONOR_INTERNAL_SOURCES` (true only on self-managed).
- Workspace (`WorkspaceDashboardSettings`): `dashboards_enabled`, `allow_public_dashboards`, `internal_sources`, `digest_sender_name`.
