# Contract: Configuration, RBAC, Metrics and Usage Statistics

**Spec FRs**: FR-005, FR-011, FR-017, FR-021, FR-043–FR-047 | **Research**: R14, R17, R18

## 1. Feature toggle

`alertingResponseActions` is defined in `pkg/services/featuremgmt/registry.go` with:

- `Stage: FeatureStagePublicPreview`
- `Owner: grafanaAlertingSquad`
- `Expression: "false"`
- the generated legacy Go, frontend and React accessors

Turning it on by default at GA is a separate later change.

## 2. Instance configuration (`conf/defaults.ini`, `conf/sample.ini`)

```ini
[unified_alerting.response_actions]
# Enable Response Actions. Also requires the alertingResponseActions feature toggle.
enabled = true
# How long run records, approvals and acknowledgements are kept.
run_retention = 720h
# Maximum executed runs per org per minute (cluster-wide). Runs over the cap are recorded as failed (rate_limited).
max_executions_per_minute = 60
# Maximum concurrently executing runs per Grafana instance.
max_concurrent_runs = 16
# How long response links in notifications remain valid.
link_lifetime = 720h
# Maximum silence duration that a response link may request.
max_link_silence_duration = 168h
# Comma-separated CIDRs or host globs. When set, HTTP actions may only reach these destinations.
allowed_destinations =
# Comma-separated CIDRs or host globs denied in addition to the built-in list
# (169.254.0.0/16, fe80::/10, 100.100.100.200/32, fd00:ec2::254/128, metadata.google.internal).
denied_destinations =
# Respond endpoint confirmations per minute, per org and per client IP.
respond_rate_limit_per_org = 30
respond_rate_limit_per_ip = 10
# Base URL used by "Grafana API request" actions to call this Grafana. Defaults to the server's root_url origin.
grafana_api_url =
```

- The values are parsed into `setting.UnifiedAlertingResponseActionsSettings` (`pkg/setting/setting_unified_alerting.go`).
- Invalid durations, a negative cap, or a malformed CIDR or glob fail startup with a clear error, following the pattern of existing `unified_alerting` validation.

## 3. RBAC

### Actions

| Action | Scope | Meaning |
|---|---|---|
| `alert.actions:read` | none (org-wide) | read the action library and action settings (never secure values) |
| `alert.actions:write` | none (org-wide) | create, edit, test and delete actions (`api_request` actions additionally need org Admin) |
| `alert.actions:approve` | none (org-wide) | approve or reject pending runs |

**Reused permissions**:

- `alert.rules:read` on `folders:uid:<uid>`: read runs and acknowledgements of rules in that folder.
- `alert.instances:create` on `folders:uid:<uid>`: start a manual run, or acknowledge inside Grafana.
- `alert.rules:write` on the folder: change a rule's attachments (also requires `alert.actions:read`).

### Fixed roles (`pkg/services/ngalert/accesscontrol/roles.go`)

| Role | Display name | Permissions | Default grant |
|---|---|---|---|
| `fixed:alerting.actions:reader` | Response actions reader | `alert.actions:read` | Viewer |
| `fixed:alerting.actions:writer` | Response actions writer | `alert.actions:read`, `alert.actions:write` | Editor |
| `fixed:alerting.actions:approver` | Response actions approver | `alert.actions:approve` | Admin |

- `fixed:alerting:reader` and `fixed:alerting:writer` include the reader and writer permissions respectively.
- Frontend: new `AccessControlAction` members are added in `public/app/types/accessControl.ts`, and new `AlertingAction.ViewActions`, `ManageActions` and `ApproveRuns` abilities in `hooks/useAbilities.ts`.

### Alerting actions identity

- A service account named `grafana-alerting-actions` is created per org with basic role **None** (research R13).
- Org admins grant extra permissions for *Grafana API request* actions through the standard Service accounts page.
- It is never granted Admin automatically.

## 4. Metrics (`pkg/services/ngalert/metrics/response_actions.go`)

| Name | Type | Labels (bounded) |
|---|---|---|
| `grafana_alerting_response_action_runs_total` | Counter | `type` = `http\|grafana`; `trigger` = `automatic\|manual\|link\|test`; `state` = final state, or `pending_approval` when created |
| `grafana_alerting_response_action_run_duration_seconds` | Histogram (buckets 0.05s–60s, exponential) | `type` |
| `grafana_alerting_response_action_approvals_total` | Counter | `decision` = `approve\|reject\|duplicate\|refused` |
| `grafana_alerting_response_link_uses_total` | Counter | `operation` = `ack\|silence\|run\|approve\|reject`, `result` = `success\|refused` |

There are no org, rule, action or URL labels, which keeps cardinality bounded (`contribute/backend/instrumentation.md`). The metrics are registered once through `metrics.NGAlert`.

## 5. Logs

Each finished run produces one `Info` line, for example:

```text
logger=ngalert.response-actions msg="Response action run finished" org=1 rule_uid=abc action_uid=restart-ingest run_uid=r-7Hk2 trigger=automatic state=succeeded duration=312ms
```

Log lines never contain rendered URLs, headers, bodies or secure values. A unit test asserts that a secure sentinel value never appears in captured log output (SC-006).

## 6. Usage statistics

The following are reported through `usagestats.Service.RegisterMetricsFunc`:

- `stats.alerting.response_actions.http.count`
- `stats.alerting.response_actions.grafana.count`
- `stats.alerting.response_actions.attachments.automatic.count`
- `stats.alerting.response_actions.attachments.manual.count`
- `stats.alerting.response_actions.runs.total.count`
- `stats.alerting.response_actions.runs.link.count`

The link share is derived from the last two.
