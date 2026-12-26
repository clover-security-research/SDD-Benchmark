# Contract: Permissions, Configuration and Telemetry

## Permissions (FR-055, FR-056)

| Action | Scope | Allows | Basic roles |
|---|---|---|---|
| `alert.response-actions:read` | none | read the library, action settings, org settings; needed with rule read to see runs | Viewer, Editor, Admin |
| `alert.response-actions:write` | none | create, edit, test and delete actions; see test runs not tied to a rule | Editor, Admin |
| `alert.response-actions:run` | `folders:uid:<uid>` | start manual runs for rules in the folder | Editor, Admin |
| `alert.response-actions:approve` | none | approve and reject runs; change or delete actions that require approval | Admin |

Fixed roles: `fixed:alerting.response-actions:reader`, `fixed:alerting.response-actions:writer`, `fixed:alerting.response-actions:runner`, `fixed:alerting.response-actions:approver`. The approver role can be granted to users and teams.

Further conditions that are not separate permissions:

| Operation | Condition |
|---|---|
| Create or change a *Grafana API request* action | org Admin role |
| Change the org's response-link switch | org Admin role |
| See a run | `alert.rules:read` on the rule's current folder |
| Start a manual run | also `alert.rules:read` and `alert.instances:read` for the rule |
| Attach, change or detach on a rule | rule edit permission and `alert.response-actions:read` |
| Approve | a signed-in user (not a service account or API key), not the run's requester |
| Withdraw a pending run | the run's requester |

## Feature toggle

`alertingResponseActions`: public preview, off by default, owned by the alerting squad. When off, the API returns `404`, no action runs, no buttons are rendered, existing links are refused, and stored data is kept.

## Operator settings

New section in `conf/defaults.ini`, read in `pkg/setting/setting_unified_alerting.go`:

```ini
[unified_alerting.response_actions]
# Switch the feature off for the instance, whatever the feature toggle says.
enabled = true

# How long run records and acknowledgements are kept.
run_retention = 30d

# Maximum executions per org per minute. Runs above it fail with reason "rate limit".
max_runs_per_minute = 60

# Comma-separated host names, host patterns (*.example.com) or CIDR ranges that actions may call.
# Empty means every destination that is not denied.
allowed_destinations =

# Comma-separated host names, host patterns or CIDR ranges that actions may never call.
denied_destinations =

# Whether actions may call private network ranges (10/8, 172.16/12, 192.168/16, fc00::/7).
# Loopback and link-local addresses are always refused.
allow_private_networks = true

# How long acknowledge and silence links in notifications stay valid.
link_validity = 7d

# Longest silence a response link can create.
max_link_silence_duration = 24h

# Unauthenticated uses of response links allowed per client address per minute.
link_rate_limit_per_minute = 10
```

Limits that are fixed in code: timeout maximum 60 s, response body kept 4 KiB, redirects 3, retries 2, approval expiry 2 hours, quorum 1 to 3.

## Metrics (FR-060)

Registered in `pkg/services/ngalert/metrics/`, following `contribute/backend/instrumentation.md`. There are no org, rule, action or user labels.

| Metric | Type | Labels |
|---|---|---|
| `grafana_alerting_response_action_runs_total` | counter | `type` (`http`, `grafana`), `trigger` (`automatic`, `manual`, `link`, `test`), `state` (final state) |
| `grafana_alerting_response_action_run_duration_seconds` | histogram | `type` |
| `grafana_alerting_response_action_approval_decisions_total` | counter | `decision` (`approve`, `reject`) |
| `grafana_alerting_response_link_uses_total` | counter | `operation` (`ack`, `silence`), `result` (`ok`, `duplicate`, `refused`) |

## Logs

Logger `ngalert.response-actions`. One info line per finished run with `orgID`, `ruleUID`, `actionUID`, `runUID`, `trigger`, `state`, `duration`. Header values, request and response bodies, secure values and link tokens are never logged.

## Usage statistics

`stats.alerting.response_actions.http.count`, `…grafana.count`, `…attachments.automatic.count`, `…attachments.manual.count`, `…runs.link_share`.
