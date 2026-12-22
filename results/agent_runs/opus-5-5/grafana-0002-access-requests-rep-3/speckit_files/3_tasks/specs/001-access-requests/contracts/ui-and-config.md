# Contract: UI Routes, Entry Points, Configuration and Metrics

**Feature**: `001-access-requests` | Related: FR-002, FR-033, FR-034, FR-044, FR-045

## Frontend routes (`public/app/routes/routes.tsx`)

| Route | Page | Who |
|-------|------|-----|
| `/access-requests` | Inbox with tabs *To decide* (`view=to_decide`) and *My requests* (`view=mine`). Org admins also get *All* | Any signed-in user |
| `/access-requests/:uid` | Request page: the same card for requester and approver, with timeline, Approve/Deny (+ comment), Cancel, Revoke, Extend depending on `viewer.*` flags | Requester, approvers, org admins |
| `/access-requests/new` | Request form. Query: `kind`, `targetType`, `targetUid`, `orgId?`, `contextDashboardUid?`, `extends?` | Any signed-in user |
| `/admin/access-requests` (Administration → Users and access) | Org settings switches + org default policy editor | Org admins |

All pages render only when `config.featureToggles['iam.accessRequests']` and `config.accessRequests.enabled` are on.

## Entry points

| Location | Behaviour |
|----------|-----------|
| Dashboard load 403/404 (`DashboardScenePageStateManager` / `DashboardScenePage`) | Shows `RequestAccessGate`: calls `GET /preview`. If `alreadyHeld`, it reloads; if `existingPendingUid`, it links to the pending request; otherwise it shows the inline form (level radio, duration select pre-filled, justification textarea, Submit = at most 3 interactions, SC-002). For another org with cross-org disabled, it shows the original not-found page |
| Folder view 403/404 (`browse-dashboards`) | Same gate with `targetType=folder` |
| Data source edit 403/404 (`datasources` / `connections` edit page) | Same gate with `targetType=datasource` (only if supported, research R6) |
| Team page (`features/teams/TeamPages.tsx`) | *Request to join* button for non-members. An *Access requests* tab next to *Permissions* for users who can edit the policy |
| Folder page tabs | *Access requests* tab next to *Permissions* (Admin on folder or org admin) |
| Data source page tabs | *Access requests* tab next to *Permissions* |
| Dashboard toolbar "more" menu, and profile menu | *Request elevation* (hidden when `roleElevationEnabled=false` or the user is already Admin) opens `RequestElevationModal` with role, duration and justification. Sends `context.dashboardUid` from the dashboard |
| Nav (`pkg/services/navtree/navtreeimpl`) | *Access requests* item under the profile/"me" section, with badge = `unreadCount + pendingToDecide` from `GET /notifications` (polled every 60 s while visible) |
| Reminder notification | *Extend* button → `/access-requests/new?extends=<grantUid>` pre-filled |

Policy editor fields: approvers (user and team pickers; empty = "Admins of this folder/team/data source"), required approvals (1/2), default and max duration (max capped to the instance value with inline help), allowed kinds and levels, permanent membership (teams only), Slack contact point (a picker of org contact points that have Slack integrations, showing whether the selected one is *interactive*), and on-call source (type, schedule IDs, region, URL, JMESPath, secret inputs using `SecretInput` showing "configured"), with a **Test source** button that shows `ok`, `httpStatus` and `emails[]`. An inherited policy is shown read-only with "Inherited from <folder>" and *Override*.

Every user-visible string goes through `t()` / `<Trans>` with keys `access-requests.*` (`make i18n-extract`). Interactive elements get `data-testid` from `packages/grafana-e2e-selectors` (`selectors.pages.AccessRequests.*`).

## Instance configuration (`conf/defaults.ini`, `conf/sample.ini`)

```ini
#################################### Access requests ####################
[access_requests]
# Enable access requests and just-in-time access. Also requires the iam.accessRequests feature toggle.
enabled = false
# Longest time-boxed grant any policy may allow. Hard ceiling 24h.
max_grant_duration = 8h
# How often expired grants are reverted and reminders sent.
sweep_interval = 60s
# Allow users to request access to resources in orgs they are not a member of.
allow_cross_org_requests = false
# On-call lookup cache TTL, timeout and response size cap.
oncall_cache_ttl = 30s
oncall_timeout = 5s
oncall_max_response_bytes = 1048576
# Comma-separated hosts or CIDRs that custom on-call endpoints may reach even though they are internal.
oncall_allowed_hosts =
# Reminder lead time before a grant ends.
reminder_lead_time = 15m
```
Environment overrides follow the standard `GF_ACCESS_REQUESTS_<KEY>` mapping. Invalid values (`max_grant_duration` > 24h, `sweep_interval` < 10s) fail startup with a clear error.

## Feature toggle

`iam.accessRequests` in `pkg/services/featuremgmt/registry.go`. Stage experimental, `Expression: "false"`, `Generate{Go: true, React: true}`. Regenerate with `make gen-feature-toggles`.

## Metrics (Prometheus, `grafana_access_requests_*`)

| Metric | Type | Labels |
|--------|------|--------|
| `grafana_access_requests_requests_total` | counter | `kind`, `state` (state entered) |
| `grafana_access_requests_decision_duration_seconds` | histogram (buckets 1s … 24h) | `channel` |
| `grafana_access_requests_active_grants` | gauge | `kind` |
| `grafana_access_requests_oncall_lookup_errors_total` | counter | `source` (`irm`, `pagerduty`, `opsgenie`, `custom`) |
| `grafana_access_requests_sweep_errors_total` | counter | `operation` (`revert`, `apply`, `reminder`, `validate`) |
| `grafana_access_requests_sweep_duration_seconds` | histogram | — |

No per-user, per-org or per-resource labels (FR-044).

## Server log / audit

The logger `accessrequests.audit` writes Info lines with `action ∈ {request_created, decision, grant_applied, grant_reverted, grant_revoked, policy_changed, settings_changed}` and keys `orgID, requestUID, kind, targetType, targetUID, actorUserID, channel`. The `AuditSink` interface (OSS no-op) receives the same events for Enterprise audit logging (FR-043).
