# Contract: Operator configuration, feature flag and metrics

**Feature**: [../spec.md](../spec.md) (User Story 8, FR-050, FR-051, FR-053)

## `[access_requests]` in `conf/defaults.ini` (and commented in `conf/sample.ini`)

Read by `pkg/setting/setting_access_requests.go` into `cfg.AccessRequests`. Values outside a range are clamped with a warning in the log.

| Key | Default | Range | Meaning |
|-----|---------|-------|---------|
| `enabled` | `false` | – | Registers the routes and the navigation item. Turning it off stops new requests and decisions and cancels pending requests; active grants are still reverted on time |
| `max_grant_duration` | `8h` | 5m – 24h | Ceiling for every policy's maximum duration |
| `sweep_interval` | `15s` | 5s – 30s | How often expiries, revokes and retries are processed |
| `allow_cross_org_requests` | `false` | – | Allows resource requests from users who are not members of the owning org |
| `oncall_cache_ttl` | `30s` | 0 – 30s | How long an on-call answer may be reused |
| `oncall_allowed_endpoints` | (empty) | – | Space-separated hosts, `host:port` and CIDRs that on-call lookups may reach in addition to public addresses |
| `irm_api_url` | (empty) | – | Base URL of the Grafana IRM API; the `grafana_irm` source type is unavailable while empty |
| `slack_api_url` | (empty) | – | Base URL of a Slack-compatible Web API used instead of `https://slack.com/api`; replies to button clicks and webhook messages are then sent only to the same origin. Added during implementation so the Slack flow can be tested against a stand-in |
| `max_pending_per_user` | `10` | 1 – 100 | |
| `max_requests_per_hour_per_user` | `20` | 1 – 1000 | |
| `pending_ttl` | `168h` | 1h – 720h | After this, an undecided request lapses |
| `retention` | `9600h` (400 days) | ≥ 8760h | How long finished requests are kept |

Related existing settings: `[smtp]` (email is skipped when disabled), `[users] verify_email_enabled` (on-call and Slack matching need verified addresses unless an identity provider supplies them).

## Feature flag

| Name | Stage | Default | Generated for |
|------|-------|---------|---------------|
| `grafana.accessRequests` | Experimental | `false` | Go and React (OpenFeature) |

Evaluated per request on the backend and through the generated hook on the frontend. With `enabled = true` and the flag off, the routes exist and answer the uniform 404.

## Behaviour when switched off

| Switch | New requests and decisions | Pending requests | Active grants |
|--------|----------------------------|------------------|---------------|
| `enabled = false` (after restart) | Routes absent | Cancelled by the sweeper | Reverted on time |
| Flag off | Uniform 404 | Cancelled by the sweeper | Reverted on time; org admins can still revoke |
| Org switch off | Uniform 404 in that org | Cancelled | Reverted on time; org admins can still revoke |

## Metrics

Registered through the injected `prometheus.Registerer`.

| Name | Type | Labels (fixed values) |
|------|------|-----------------------|
| `grafana_access_requests_total` | counter | `kind` (resource, team, elevation), `outcome` (created, approved, denied, cancelled, lapsed, expired, revoked) |
| `grafana_access_requests_decision_duration_seconds` | histogram | `channel` (web, email_link, slack, oncall) |
| `grafana_access_requests_active_grants` | gauge | `kind` |
| `grafana_access_requests_overdue_reverts` | gauge | – |
| `grafana_access_requests_revert_duration_seconds` | histogram | `outcome` (restored, superseded, target_gone, failed) |
| `grafana_access_requests_oncall_lookup_failures_total` | counter | `source_type` |
| `grafana_access_requests_slack_rejected_total` | counter | `reason` (rate, size, hook, timestamp, signature, replay) |

An overdue revert is a grant past its end time by more than one minute that has not been reverted. It also appears in the server log at error level on every failed attempt and to org admins in the inbox.

## Log and audit events

Logger `accessrequests`. One entry, and one audit event where an audit sink is installed, for each of: request created; decision recorded; decision refused; Slack call rejected; grant applied; grant reverted (with outcome); grant revoked; policy changed (field names only); org settings changed. Keys: `orgId`, `requestUid`, `actorUid`, `channel`, `outcome`, `reason`. Never justification text, secrets, tokens or response bodies.
