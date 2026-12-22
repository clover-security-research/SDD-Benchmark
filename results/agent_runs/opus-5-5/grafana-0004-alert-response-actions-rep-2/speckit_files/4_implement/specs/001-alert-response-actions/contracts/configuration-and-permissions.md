# Contract: Configuration, Feature Toggle, Permissions and Telemetry

**Feature**: `001-alert-response-actions` | FR-043, FR-044, FR-045, FR-046

## Feature toggle

| Name | Stage | Default | Owner | Frontend |
|---|---|---|---|---|
| `alertingResponseActions` | Public preview | off | `grafanaAlertingSquad` | yes (LegacyGo + LegacyFrontend generation) |

The toggle is defined in `pkg/services/featuremgmt/registry.go`. Run `make gen-feature-toggles` after adding it.

## Instance settings (`conf/defaults.ini`, `conf/sample.ini`)

```ini
[unified_alerting.response_actions]
# Instance-level switch. Only effective when the alertingResponseActions feature toggle is enabled.
enabled = true
# How long run records, approvals and acknowledgements are kept.
run_history_retention = 720h
# Maximum number of action executions per organization per minute, across all replicas.
max_executions_per_minute = 60
# How long response links in notifications remain valid.
link_validity = 168h
# Maximum duration of a silence created from a response link without logging in.
max_link_silence_duration = 24h
# Comma-separated CIDRs that actions may reach even if blocked by default (e.g. 127.0.0.1/32).
outbound_allowed_cidrs =
# Comma-separated CIDRs that actions may never reach, in addition to loopback, link-local and unspecified addresses.
outbound_blocked_cidrs =
# Base URL used by "Grafana API request" actions to call this Grafana instance. Defaults to the local HTTP listener.
grafana_api_url =
# Number of concurrent action executions per replica.
worker_concurrency = 8
# How long response-action audit entries are kept.
audit_retention = 720h
```

**Validation at startup**:
- Durations must be positive.
- `max_link_silence_duration ≤ 720h`.
- `link_validity` must be between 1h and 30d.
- `max_executions_per_minute ≥ 1`.
- CIDRs must parse.

Invalid values fail startup with a clear error, which is consistent with other `unified_alerting` settings.

## Permissions

| Action | Scope | Granted by default to | Used for |
|---|---|---|---|
| `alert.actions:read` | none | Viewer, Editor, Admin | Library and action settings (no secure values) |
| `alert.actions:write` | none | Editor, Admin | Create, edit, test and delete actions. Org Admin is also required for `api_request` actions |
| `alert.actions:approve` | none | Admin | Approve or reject runs (also requires rule read) |
| respond (existing `alert.silences:create` on `folders:uid:<folder>`, or `alert.instances:create`) | folder | Editor, Admin | Manual runs, acknowledgements from the Grafana UI |
| rule read (existing `alert.rules:read` on folder) | folder | Viewer+ | Viewing runs and acknowledgements |

**Fixed roles** (`pkg/services/ngalert/accesscontrol/roles.go`):

| Role | Permissions | Default grant |
|---|---|---|
| `fixed:alerting.actions:reader` | `alert.actions:read` | Viewer |
| `fixed:alerting.actions:writer` | `alert.actions:read`, `alert.actions:write` | Editor |
| `fixed:alerting.actions:approver` | `alert.actions:approve` | Admin |

`fixed:alerting:reader` includes the reader role, and `fixed:alerting:writer` includes the writer role.

## Alerting actions identity (per org)

- **Base permissions**: `alert.silences:create` (`folders:*`), `annotations:create` and `annotations:write` (`annotations:type:*`), `alert.rules:write` (`folders:*`).
- **Never grantable** (action prefixes): `users`, `org.users`, `teams`, `teams.permissions`, `roles`, `permissions`, `serviceaccounts`, `apikeys`, `auth`, `ldap`, `orgs`, `org:`, `settings`, `server`, `licensing`, and `*.permissions:*`.

## Metrics (ngalert registerer, namespace `grafana`, subsystem `alerting`)

| Metric | Type | Labels (bounded) |
|---|---|---|
| `grafana_alerting_response_action_runs_total` | counter | `type` (http, grafana), `trigger` (automatic, manual, link, test), `state` (succeeded, failed, rejected, expired, pending_approval) |
| `grafana_alerting_response_action_run_duration_seconds` | histogram | `type` |
| `grafana_alerting_response_action_approvals_total` | counter | `decision` (approve, reject) |
| `grafana_alerting_response_link_uses_total` | counter | `operation` (ack, silence, run, approve, reject), `result` (ok, invalid, rate_limited, disabled) |
| `grafana_alerting_response_action_deduplicated_total` | counter | none |
| `grafana_alerting_response_action_rate_limited_total` | counter | none |

There are no org, rule, action or URL labels, which keeps cardinality bounded (`contribute/backend/instrumentation.md`).

## Log line (one per finished run, level info, logger `ngalert.responseactions`)

```text
msg="Response action run finished" org=1 rule_uid=r-ingest action_uid=restart-ingest run_uid=run-9 trigger=automatic state=succeeded duration_ms=412
```

The log line never includes URLs with query strings, headers or bodies.

## Navigation

The alerting section of the nav tree (`pkg/services/navtree/navtreeimpl/navtree.go`) gets *Response actions* (`/alerting/response-actions`) with a child *Runs* (`/alerting/response-actions/runs`). Both are shown only when the toggle is on and the user has `alert.actions:read`, or can read any rule (for Runs).
