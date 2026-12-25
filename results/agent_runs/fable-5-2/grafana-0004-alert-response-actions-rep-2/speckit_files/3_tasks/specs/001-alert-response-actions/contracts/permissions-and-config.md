# Contract: Permissions, Configuration, Templates and Telemetry

**Feature**: `001-alert-response-actions`

## Permissions

| Action | Scope | Fixed role | Basic roles |
|---|---|---|---|
| `alert.actions:read` | — | `fixed:alerting.actions:reader` | Viewer, Editor, Admin |
| `alert.actions:write` | — | `fixed:alerting.actions:writer` | Editor, Admin |
| `alert.actions:run` | `folders:uid:<uid>` | `fixed:alerting.actions:runner` (all folders) | Editor, Admin |
| `alert.actions.runs:approve` | — | `fixed:alerting.actions:approver` | Admin |
| `alert.actions.grafana-api:write` | — | `fixed:alerting.actions:admin` | Admin |
| `alert.actions.settings:read`, `alert.actions.settings:write` | — | `fixed:alerting.actions:admin` | Admin |

- `alert.actions:run` is also part of the folder **Edit** and **Admin** permission levels.
- Reading runs additionally requires rule read access in the run's folder. Approving additionally requires rule read access and not being the requester.
- The existing `fixed:alerting:reader` / `fixed:alerting:writer` roles include the reader / writer + runner roles respectively; the approver and admin roles are not included in either.
- Viewers get no run, approve, reject, create, edit, test or delete capability through any route.

## Server configuration

```ini
[feature_toggles]
alertingResponseActions = false

[unified_alerting.response_actions]
# Operator switch; the feature also needs the feature toggle.
enabled = true
# How long run records, acknowledgements and link uses are kept.
run_retention = 30d
# Maximum action executions per organisation per minute. 0 disables execution.
max_runs_per_minute = 60
# How long response links stay valid after the notification is rendered.
link_validity = 7d
# Longest silence a response link may create.
max_link_silence_duration = 24h
# Space-separated host names, IPs or CIDRs HTTP actions must not connect to,
# in addition to loopback, link-local and instance-metadata addresses.
denied_hosts =
# Space-separated host names, IPs or CIDRs exempt from every denial above.
allowed_hosts =
```

Fixed, not configurable: redirect limit 3; approval expiry 2 h; response body kept 4 KiB; action timeout ceiling 60 s; retries 2 (after 5 s and 30 s).

## Template data for actions

Available to URL, header value, body, comment and path templates:

| Name | Content |
|---|---|
| `.Labels`, `.Annotations` | of the alert instance |
| `.Values` | evaluation values of the instance |
| `.Status` | `firing` or `resolved` |
| `.Rule.UID`, `.Rule.Title` | triggering rule |
| `.Inputs` | attachment inputs merged with declared defaults and run-time inputs |
| `.ExternalURL` | Grafana's external URL |

Functions: those of the notification template language. Secure values are not reachable from templates. Every inserted value is escaped for the place it lands in, and a result whose URL structure differs from the author's template is refused (research R5).

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_alerting_response_action_runs_total` | counter | `type` (`http`, `grafana`), `trigger` (`automatic`, `manual`, `link`, `test`), `state` (final states) |
| `grafana_alerting_response_action_run_duration_seconds` | histogram | `type` |
| `grafana_alerting_response_action_approvals_total` | counter | `decision` (`approve`, `reject`) |
| `grafana_alerting_response_link_uses_total` | counter | `operation` (`ack`, `silence`), `result` (`ok`, `refused`) |

No organisation, rule, action or host labels.

## Log line

One `info` line per finished run from logger `ngalert.actions`: `org_id`, `rule_uid`, `action_uid`, `run_uid`, `trigger`, `state`, `duration`. No URL, header, body or error text.

## Usage statistics

`stats.alerting.response_actions.http.count`, `…grafana.count`, `…attachments.automatic.count`, `…attachments.manual.count`, `…runs.link_share`.
