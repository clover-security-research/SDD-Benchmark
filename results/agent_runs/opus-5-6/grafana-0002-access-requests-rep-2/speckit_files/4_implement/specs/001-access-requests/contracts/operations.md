# Contract: Configuration, Permissions, Telemetry, UI

## `[access_requests]` in `conf/defaults.ini` and `conf/sample.ini`

| Key | Default | Rule |
|---|---|---|
| `enabled` | `false` | Instance switch; the toggle must also be on |
| `max_grant_duration` | `8h` | Clamped to 24h with a warning |
| `sweep_interval` | `60s` | Between 5s and 60s |
| `allow_cross_org_requests` | `true` | |
| `oncall_cache_ttl` | `30s` | At most 30s |
| `oncall_allowed_destinations` | empty | Comma-separated host, host:port or CIDR |

Toggles: `accessRequests` (experimental, off); `accessRequests.orgAdminElevation` (off until FR-036 coverage is complete, research R4).

## Permissions

| Action | Scopes | Granted to |
|---|---|---|
| `accessrequests:read` | `folders:uid:*`, `teams:id:*`, `datasources:uid:*` | folder Admin, org Admin |
| `accessrequests:decide` | same | same |
| `accesspolicies:write` | same | same |

Team and data source Admins qualify through their existing `*.permissions:write` (research R3). Nobody needs a permission to create or see their own requests.

## Metrics

| Name | Type and labels |
|---|---|
| `grafana_access_requests_total` | counter: `kind` (resource, team, role), `state` |
| `grafana_access_request_decision_seconds` | histogram: `channel` |
| `grafana_access_grants_active` | gauge, read from the database; every server reports the same value, so aggregate with `max` |
| `grafana_access_oncall_lookup_errors_total` | counter: `source` (irm, pagerduty, opsgenie, custom) |
| `grafana_access_grant_revert_failures_total` | counter: `kind` |
| `grafana_access_grants_overdue` | gauge: grants more than 2 minutes past their end; aggregate with `max` |
| `grafana_access_grant_unattributed_effects_total` | counter |

Registered with `promauto.With(reg)`, full names written out, all label values from fixed sets.

## Logs and audit

Logger `accessrequests`. Keys: `requestUID`, `grantUID`, `orgID`, `actorID`, `channel`, `kind`, `state`. Justifications, secrets, signatures, on-call bodies and full endpoint URLs are never logged. A revert failing 5 times logs at error on each further attempt.

## UI routes

| Route | Page |
|---|---|
| `/access-requests` | Inbox: *My requests* and *Awaiting my decision*, with a count in navigation |
| `/access-requests/new?kind=&uid=&ownerOrgId=` | Request page |
| `/access-requests/:uid` | One request, same layout for everyone |
| `/dashboards/f/:uid/:slug/access-requests` | Folder policy tab |
| `/org/teams/edit/:uid/access-requests` | Team policy tab |
| `/connections/datasources/edit/:uid/access-requests` | Data source policy tab |
| `/admin/access-requests` | Org settings and default policy |

The request page also renders in place of the not-found page for dashboards, folders and data sources, but only after preview succeeds. If it fails, today's error stays. Policy and settings pages are hidden with the toggle off; `/access-requests/:uid` remains reachable for history.
