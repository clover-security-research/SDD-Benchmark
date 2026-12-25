# Contract: configuration, permissions and observability

## Settings

In `conf/defaults.ini` and `conf/sample.ini`, read in `pkg/setting/setting_unified_alerting.go`:

```ini
[unified_alerting.response_actions]
# Turn response actions on. Also needs the alertingResponseActions feature toggle.
enabled = true

# How long to keep runs and their approvals. Minimum 1d.
run_retention = 30d

# Maximum executions per organization per minute, across all replicas. Minimum 1.
max_runs_per_minute = 60

# How long response links in notifications work. Between 1h and 365d.
link_validity = 7d

# Longest silence a response link can create.
max_link_silence_duration = 24h

# If set, HTTP actions can reach only these destinations. Comma-separated CIDRs, IPs, host names or *.wildcards.
allowed_destinations =

# HTTP actions can never reach these destinations, even if allowed above.
blocked_destinations = 127.0.0.0/8, 0.0.0.0/8, 169.254.0.0/16, 100.100.100.200/32, 168.63.129.16/32, 192.0.0.192/32, ::1/128, ::/128, fe80::/10, fd00:ec2::254/128, fd20:ce::254/128
```

Invalid values stop Grafana at startup with a clear message. An unreadable block list must never be treated as empty.

## Feature toggle

`alertingResponseActions`, owner Alerting, off by default. The effective state is toggle **and** `enabled`. It is checked when observing, claiming, sending, issuing links and handling requests, not only at startup.

## Permissions

| Permission | Scope | Fixed role | Granted to |
|---|---|---|---|
| `alert.actions:read` | none | `fixed:alerting.actions:reader` | Viewer, Editor, Admin |
| `alert.actions:write` | none | `fixed:alerting.actions:writer` (includes reader) | Editor, Admin |
| `alert.actions:approve` | none | `fixed:alerting.actions:approver` (includes reader) | Admin |

They are also added to the combined `fixed:alerting:reader`, `:writer` and `:admin` roles, to `pkg/services/authz/rbac/mapper.go`, to `public/app/types/accessControl.ts` and to the RBAC documentation. `approve` goes only into the admin role.

`sa-alerting-actions` starts with `alert.rules:read`, `alert.rules:write`, `folders:read`, `alert.silences:create` and `alert.silences:read` on all folders, and `annotations:create` for organization and dashboard annotations.

## File provisioning

Two new keys in alerting provisioning files. Actions are applied before rule groups and deleted after them.

```yaml
apiVersion: 1
responseActions:
  - orgId: 1
    uid: restart-worker
    name: Restart ingestion worker
    type: http
    settings:
      method: POST
      url: https://awx.example.com/api/v2/job_templates/42/launch/
      headers:
        - name: Authorization
          secure: true
          value: Bearer $AWX_TOKEN
      body: '{"limit": "{{ .Labels.host }}"}'
    inputs: []
    approval:
      required: false
deleteResponseActions:
  - orgId: 1
    uid: old-action
```

## Metrics

| Name | Labels |
|---|---|
| `grafana_alerting_response_action_runs_total` | `type`, `trigger`, `state` (final states) |
| `grafana_alerting_response_action_run_duration_seconds` | `type` |
| `grafana_alerting_response_action_approvals_total` | `decision` |
| `grafana_alerting_response_link_uses_total` | `operation` |

To be compared with PRD §12 before release ([R21](../research.md#r21-metrics)).

## Log line

One `Info` line from `ngalert.response-actions` when a run ends: `msg="Response action run finished" org_id rule_uid action_uid run_uid trigger state duration_ms error_reason`. No URL, headers, body, response, labels or free-text error.

## Usage statistics

`stats.alerting.response_actions.{http,grafana}.count`, `stats.alerting.response_actions.attachments.{automatic,manual}.count`, `stats.alerting.response_actions.runs.count` and `stats.alerting.response_actions.runs.link.count` (last 24 hours).
