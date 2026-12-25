# Contract: Configuration, Permissions, Provisioning and Telemetry

## Server configuration

New section in `conf/defaults.ini` and `conf/sample.ini`, read in `pkg/setting/setting_unified_alerting.go`.

```ini
[unified_alerting.response_actions]
# Allow alert response actions. The alertingResponseActions feature toggle must also be on.
enabled = true

# Maximum executions per organization per minute, across all instances.
max_runs_per_minute = 60

# Maximum actions executing at the same time on one instance.
max_concurrent_runs = 100

# How long runs, approvals and acknowledgements are kept.
run_retention = 30d

# How long response links in notifications work.
link_expiration = 30d

# Maximum link confirmations per minute, per source address and per organization.
link_rate_limit_per_source = 10
link_rate_limit_per_org = 120

# Space-separated host names, IP addresses or CIDR ranges.
# Denied destinations always win. Allowed destinations override only the built-in
# block on loopback, link-local and cloud metadata addresses.
denied_destinations =
allowed_destinations =
```

Invalid values stop startup with an error naming the key. Grafana Cloud sets `denied_destinations` to the private and internal ranges.

## Feature toggle

`alertingResponseActions` in `pkg/services/featuremgmt/registry.go`: `FeatureStagePublicPreview`, owner `grafanaAlertingSquad`, `Expression: "false"`, generated for Go and frontend. Changes to on-by-default in 13.5.

## Permissions

| Action | Granted to | Fixed role |
|---|---|---|
| `alert.actions:read` | Viewer and above | `fixed:alerting.actions:reader` |
| `alert.actions:write` | Editor and above | `fixed:alerting.actions:writer` (includes reader) |
| `alert.actions:approve` | Admin | `fixed:alerting.actions:approver` (includes reader) |

None has a scope: the library belongs to the organization. The reader permission is also added to the combined `fixed:alerting:reader` role and the writer permission to `fixed:alerting:writer`.

| Operation | Requirement |
|---|---|
| Attach an action | Permission to save the rule, and `alert.actions:read` |
| Start a manual run | `alert.rules:write` and `alert.rules:read` in the rule's folder. Anonymous users never |
| Approve or reject | `alert.actions:approve`, read access to the rule, interactive session, not the requester |
| Change a protected action | `alert.actions:write` and `alert.actions:approve` |
| `grafana_api` actions, links on or off, identity grants | Org admin |

## File provisioning

New keys in alerting provisioning files. Actions are applied before rules and deleted after rules, so references stay valid.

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
    approval:
      required: true
      quorum: 2
      contactPoint: sre-leads
deleteResponseActions:
  - orgId: 1
    uid: old-action
groups:
  - orgId: 1
    name: ingestion
    folder: Platform
    interval: 1m
    rules:
      - uid: ingestion-lag
        # …
        responseActions:
          - actionUid: restart-worker
            mode: automatic
```

Environment variables are expanded in secure values, `url` and names, and **not** in `body` or header templates, where `$` is common. In rules, a missing `responseActions` key leaves attachments unchanged.

HCL export uses `grafana_alerting_response_action` and a `response_action` block in `grafana_rule_group`. Both names must be agreed with the Terraform provider maintainers.

## Metrics

Prefix `grafana_alerting_`. No organization, rule or action labels.

| Metric | Type | Labels |
|---|---|---|
| `response_action_runs_total` | counter | `type`, `trigger`, `state` |
| `response_action_run_duration_seconds` | histogram | `type` |
| `response_action_start_delay_seconds` | histogram | none. Time from firing tick to start, for automatic runs without approval (SC-002) |
| `response_action_approvals_total` | counter | `decision` |
| `response_link_uses_total` | counter | `operation`, `result` |
| `response_action_queue_length` | gauge | none |
| `response_action_observer_errors_total` | counter | `reason` |

## Logs

- `ngalert.actions`: one entry per finished run with `org`, `rule`, `action`, `run`, `trigger`, `state`, `duration`.
- `ngalert.actions.audit`: `event`, `actor`, `actorType`, `org`, `resource` and `time` for action create, change and delete; approvals and rejections; link uses; links on or off; key rotation; identity grants.

Neither contains requests, responses, links or keys.

## Usage statistics

`stats.alerting.response_actions.by_type.<type>.count`, `stats.alerting.response_actions.attachments.<mode>.count`, `stats.alerting.response_actions.runs_from_links_percent.count` (last 24 hours).
