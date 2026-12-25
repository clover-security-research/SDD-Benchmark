# Contract: Operations

## Configuration

```ini
[change_events]
# Valid deliveries accepted per minute for one source
max_deliveries_per_minute = 600
# 0 means unlimited. Deleted sources do not count
max_sources_per_org = 100
# How long a deleted source can be restored
deleted_source_retention = 30d
enrichment_enabled = true
# CIDRs or host names, separated by spaces or commas
enrichment_denied_destinations =
# Exempts from the built-in loopback, link-local and metadata rules only
enrichment_allowed_destinations =
```

Added to `conf/defaults.ini` and `conf/sample.ini`. Invalid values stop startup with a clear message, so a mistyped deny list cannot be ignored silently.

## Permissions

| Role | Permissions | Granted to |
|---|---|---|
| `fixed:changesources:reader` | `changesources:read` | Admin |
| `fixed:changesources:writer` | `changesources:read`, `changesources:write` | Admin |

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_change_events_deliveries_total` | Counter | `format` (`github`, `gitlab`, `argocd`, `generic`, `unknown`), `result` (`accepted`, `duplicate`, `ignored`, `not_found`, `gone`, `format_disabled`, `unauthenticated`, `rate_limited`, `invalid`, `too_large`, `error`) |
| `grafana_change_events_processing_lag_seconds` | Histogram | – |
| `grafana_change_events_enrichment_requests_total` | Counter | `provider`, `status` (`2xx`, `3xx`, `4xx`, `5xx`, `denied`, `timeout`, `error`) |
| `grafana_change_events_open_deploy_windows` | Gauge | – |

The gauge counts database rows, so every replica reports the same number. Use `max`, not `sum`.

## Logs

Logger `changeevents`. One `Info` line per delivery, including refusals: `Change delivery processed` with `sourceUID`, `format`, `result`. An unknown source identifier is logged only if it has the shape of a UID. Never logged: headers, query strings, bodies, labels, or provider responses.

## Audit actions (Enterprise)

`create`, `update`, `enable`, `disable`, `delete`, `restore`, `rotate-credential`, `add-target`, `remove-target`, `block-source`, `unblock-source`. Each has the acting user, org, source UID and changed field names.

## With the toggle off

Every route returns `404`, workers and the reconciler are idle, and open silences expire at their set end. Retention clean-up and the public dashboard filter keep running.
