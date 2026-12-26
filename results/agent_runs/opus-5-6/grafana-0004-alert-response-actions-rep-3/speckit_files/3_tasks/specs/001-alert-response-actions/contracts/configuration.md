# Contract: Configuration, Permissions, Observability

## Feature toggle

`alertingResponseActions`: public preview, off by default, alerting squad. See [open confirmations](../research.md#open-confirmations) for the release.

## Settings

```ini
[unified_alerting.response_actions]
# Requires the alertingResponseActions feature toggle.
enabled = true
# How long finished runs are kept.
run_retention = 30d
# Executions per organization per minute, across all replicas. 0 removes the limit.
max_runs_per_minute = 60
# Lifetime of acknowledge and silence links. Maximum 30d.
link_lifetime = 7d
# Host names, *.domains, IP addresses or CIDR ranges, separated by commas or spaces.
# Added to the built-in list: loopback, link-local, unspecified and cloud metadata addresses.
blocked_destinations =
# Exceptions. An allowed entry wins over a blocked one, including the built-in list.
allowed_destinations =
```

Invalid values stop Grafana at startup with a clear error, except `link_lifetime` above the maximum, which is capped with a warning. To allow only listed targets, block `0.0.0.0/0, ::/0` and list exceptions.

## Permissions

| Action | Fixed role | Granted to |
|---|---|---|
| `alert.actions:read` | `fixed:alerting.actions:reader` | Viewer |
| `alert.actions:write` | `fixed:alerting.actions:writer` (includes read) | Editor |
| `alert.actions:approve` | `fixed:alerting.actions:approver` (includes read) | Admin |

All are unscoped. Constants go in `pkg/services/accesscontrol/models.go`, roles in `ngalert/accesscontrol/roles.go`, and frontend names in `AccessControlAction`. Running needs no new permission: it uses `alert.rules:read` and `alert.rules:write` on the rule's folder.

## Metrics

Prefix `grafana_alerting_`. Names are proposals until checked against PRD §12. There are no org, rule or action labels.

| Metric | Type | Labels |
|---|---|---|
| `response_action_runs_total` | counter | `type`, `trigger`, `state` |
| `response_action_run_duration_seconds` | histogram | `type` |
| `response_action_queue_delay_seconds` | histogram | none |
| `response_action_pending_observations` | gauge | none |
| `response_action_decisions_total` | counter | `decision`, `outcome` |
| `response_links_total` | counter | `operation`, `result` |

`response_action_queue_delay_seconds` measures SC-002. A growing `pending_observations` means the database is not accepting runs.

## Logs

Logger `ngalert.response-actions`. One line when a run finishes: `org`, `rule`, `action`, `run`, `trigger`, `state`, `reason`, `duration`. Never requests, responses, secure values, links or entered names.

## Usage statistics

Counts per instance: actions by type, rules with attachments by mode, actions requiring approval, runs in the last 24 hours by trigger, link confirmations in the last 24 hours.
