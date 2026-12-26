# Contract: Configuration, feature toggle, metrics and log events

**Feature**: `001-access-requests`

## Feature toggle

| Name | Stage | Default | Owner |
|---|---|---|---|
| `accessRequests` | Experimental (public preview later) | off | `@grafana/identity-access-team` |

Added in `pkg/services/featuremgmt/registry.go`; generated files via `make gen-feature-toggles`.

## Instance settings — `[access_requests]` in `conf/defaults.ini` (and `conf/sample.ini`)

Parsed in `pkg/setting/setting_access_requests.go`.

| Key | Default | Bounds / behaviour |
|---|---|---|
| `enabled` | `false` | Must be `true` together with the toggle for anything to change (FR-047) |
| `max_grant_duration` | `8h` | Values above `24h` are clamped to `24h` with a startup warning (FR-024) |
| `revert_interval` | `30s` | Clamped to 10s–60s (FR-026) |
| `allow_cross_org` | `true` | FR-044 |
| `oncall_cache_ttl` | `30s` | Clamped to 0–30s (FR-036) |
| `oncall_allowed_hosts` | empty | Comma-separated host names (optionally `host:port`) exempt from the private/loopback/link-local refusal for custom on-call endpoints (FR-037). No wildcards, no IP ranges. |
| `oncall_timeout` | `5s` | Max 10s |
| `oncall_max_response_bytes` | `65536` | |
| `irm_api_url` | empty | Base URL for the Grafana IRM source; IRM source unavailable when empty |

Fixed in this version (not configurable): pending request lifetime 7 days; reminder 15 minutes
before end; creation limit 10 per hour and 20 pending per user; preview limit 30 per minute per user;
justification 1–1000 characters.

With `enabled = false` or the toggle off: no route, nav item, menu entry or error-page change is
visible (SC-011). The reverter still ends grants that already exist (FR-026).

## Metrics

Registered once on the injected registerer, following `contribute/backend/instrumentation.md`
(no registerer prefix wrapping, bounded labels, zero-initialised).

| Metric | Type | Labels |
|---|---|---|
| `grafana_access_requests_total` | counter | `kind` (resource, team, role), `state` (pending, approved, denied, cancelled, expired, revoked) |
| `grafana_access_requests_decision_duration_seconds` | histogram | `channel` (web, email, slack, oncall) |
| `grafana_access_requests_active_grants` | gauge | — |
| `grafana_access_requests_oncall_lookup_failures_total` | counter | `source` (irm, pagerduty, opsgenie, custom) |
| `grafana_access_requests_revert_failures_total` | counter | — |

## Log / audit events

Logger `accessrequests.audit`; each event is also passed to the `AuditSink` extension point.
Common keys: `event`, `orgID`, `requestUID`, `actorUserID` (or `actor=oncall|system`), `channel`,
`outcome`. User-supplied text is never part of the message string; justification text and secrets
are not logged.

| `event` | When |
|---|---|
| `request.created`, `request.rejected` | Creation accepted / refused (reason) |
| `request.decided` | Each recorded decision |
| `request.closed` | Cancelled, lapsed |
| `grant.applied`, `grant.apply_failed` | |
| `grant.reverted`, `grant.revert_failed` | Includes reason and attempt number |
| `grant.extended` | |
| `policy.changed`, `settings.changed`, `slack_binding.changed` | Field names changed, never secret values |
| `slack.action_rejected` | With the verification step that failed |
| `oncall.lookup_failed`, `oncall.destination_refused` | |
