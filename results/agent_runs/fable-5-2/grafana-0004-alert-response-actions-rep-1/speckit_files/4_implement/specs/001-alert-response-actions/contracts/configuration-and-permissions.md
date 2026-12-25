# Contract: Configuration, Permissions and Observability

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) R16, R17, R19

Covers FR-008, FR-010, FR-051 to FR-058.

## Feature toggle

`alertingResponseActions`: public preview, off by default. Exposed to the frontend.

The feature is active only when the toggle is on **and** `enabled` below is `true`. When inactive: no navigation entries or UI, API routes answer `404`, no action runs, notifications carry no buttons, links are refused, pending runs are left to expire.

## Operator settings

```ini
[unified_alerting.response_actions]
# Second switch next to the alertingResponseActions feature toggle.
enabled = true

# How long run records and acknowledgements are kept.
run_retention = 720h

# Action executions per org per minute, all triggers including tests.
max_executions_per_minute = 60

# Space-separated host names, IPs or CIDRs that actions may not call, in addition to the
# built-in blocks (loopback, link-local including instance-metadata addresses, unspecified).
denied_destinations =

# Space-separated host names, IPs or CIDRs that are allowed even if a deny rule matches.
# If only_allowed_destinations is true, nothing else may be called.
allowed_destinations =
only_allowed_destinations = false

# Redirects followed per request.
max_redirects = 3

# How long links that work without login stay valid after they are issued.
link_validity = 168h

# Longest silence a link without login can create.
max_link_silence_duration = 24h
```

Invalid values (non-positive durations, a cap below 1, unparsable CIDRs) stop startup with a clear message, as other alerting settings do.

## Org setting

Response buttons on or off, per org, changed by an org Admin on the Alerting settings page or through `PUT /api/v1/ngalert/response-actions/settings`. Turning it off refuses every link issued up to that moment, permanently.

## Permissions

| Action | Scope | Allows |
|---|---|---|
| `alert.actions:read` | none | See the library and action settings (never secure values) |
| `alert.actions:write` | none | Create, edit, test and delete actions |
| `alert.actions:approve` | none | Approve and reject pending runs; weaken or rewrite approval-required actions |
| `alert.actions:run` | `folders:uid:<uid>` | Run manual actions of rules in that folder |

Seeing runs needs no new permission: it follows permission to read the rule.

## Fixed roles

| Role | Permissions | Granted to basic role |
|---|---|---|
| `fixed:alerting.actions:reader` | `alert.actions:read` | Viewer |
| `fixed:alerting.actions:writer` | reader + `alert.actions:write` + `alert.actions:run` on `folders:*` | Editor |
| `fixed:alerting.actions:approver` | `alert.actions:read` + `alert.actions:approve` | Admin |

The approver role can be assigned to users and teams. The existing aggregate alerting roles (reader, writer, full access) include the matching new role.

## Who can do what

| Operation | Viewer | Editor | Admin | Approver role only | Link holder, no login |
|---|---|---|---|---|---|
| Read library | yes | yes | yes | yes | no |
| Read runs of a rule they can read | yes | yes | yes | if they can read the rule | no |
| Read a pending run awaiting approval | if they can read the rule | same | yes | yes | no |
| Create, edit, test, delete actions | no | yes | yes | no | no |
| Create or edit a Grafana API request action | no | no | yes | no | no |
| Remove approval, lower quorum, rewrite an approval-required action | no | no | yes | with write | no |
| Attach an action to a rule | no | if they can edit the rule | yes | no | no |
| Run a manual action | no | in folders where they hold run | yes | no | no |
| Approve or reject | no | no | yes, unless requester | yes, unless requester | no |
| Cancel a pending run | requester only | requester only | requester only | requester only | no |
| Acknowledge, silence through a link | — | — | — | — | yes, within the link's limits |
| Turn response buttons on or off | no | no | yes | no | no |

This table is the basis of the permission test matrix required by SC-008 and SC-009.

## Actions service identity

- One service account per org, named `alerting-response-actions`, basic role `None`, created the first time a Grafana action or a link silence needs it.
- Baseline permissions, held through a role managed by Grafana: create and read silences, read rules, write rules (for *Pause rule*), create annotations.
- Org admins may grant it more by the usual service-account permission management.
- Whatever it is granted, Grafana API request actions are refused for paths that manage users, org users, teams, roles, permissions, service accounts, API keys and tokens, authentication, the IAM API group, and the Response Actions API.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_alerting_response_action_runs_total` | counter | `type` (`http`, `grafana`), `trigger` (`automatic`, `manual`, `link`, `test`), `state` (final state) |
| `grafana_alerting_response_action_approvals_total` | counter | `decision` (`approve`, `reject`) |
| `grafana_alerting_response_link_uses_total` | counter | `operation` (`acknowledge`, `silence`, `run`), `result` (`ok`, `refused`, `rate_limited`) |
| `grafana_alerting_response_action_run_duration_seconds` | histogram | `type` |

No org, rule or action labels.

## Logs

- One `info` entry per finished run on logger `ngalert.actions`: `org`, `rule_uid`, `action_uid`, `run_uid`, `trigger`, `state`, `duration`.
- Security events on logger `ngalert.actions.audit` with the acting identity: action created, edited, deleted; approval settings changed; approval; rejection; run requested; link used; link refused; response buttons turned on or off.
- Never logged: secure values, request or response bodies, link tokens or signatures.

## Usage statistics

Reported with the anonymous usage statistics: number of actions per type, number of attachments per mode, share of runs started from links.
