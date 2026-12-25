# Contract: Configuration, permissions and observability

**Feature**: `001-access-requests` | background in [research.md](../research.md) R8, R13, R18.

## 1. Feature toggle

`accessRequests` — off by default; exposed to the frontend. Nothing user-visible changes while it is off (SC-011).

## 2. Instance settings — `conf/defaults.ini`

```ini
[access_requests]
# Master switch (the accessRequests feature toggle must also be on).
enabled = false
# Longest grant any policy or request may ask for. Values above 24h are clamped to 24h.
max_grant_duration = 8h
# How often overdue grants, reminders and stale requests are processed.
sweep_interval = 60s
# Allow users to request access to resources in orgs they are not a member of.
allow_cross_org_requests = false
# How long an on-call answer may be reused per policy.
oncall_cache_ttl = 30s
# Allow policies to use custom on-call endpoints.
oncall_custom_enabled = true
# Space-separated host[:port] entries that custom / IRM on-call endpoints may reach even though
# they resolve to internal addresses. Empty = public HTTPS destinations only.
oncall_custom_allowed_hosts =
```

Invalid values fall back to the defaults with a warning; `sweep_interval` has a floor of 10 s. Grants that are already active keep being reverted on time when `enabled` or the toggle is turned off.

## 3. Per-org settings (org Admin, in *Administration → Users and access → Access requests*)

`enabled`, `elevationEnabled`, `crossOrgEnabled`, org default policy, elevation rules, Slack integrations.

## 4. RBAC

| Action | Scopes | Meaning |
|---|---|---|
| `accessrequests:read` | `folders:uid:*`, `teams:id:*`, `datasources:uid:*`, `accessrequests:home:org` | view requests whose home is in scope |
| `accessrequests:decide` | same | approve / deny (never one's own) |
| `accessrequests:revoke` | same | end a grant early |
| `accessrequests.policies:read` / `:write` | `folders:uid:*`, `teams:id:*`, `datasources:uid:*` | view / manage the policy of a home |
| `accessrequests.settings:read` / `:write` | none (org) | org settings, default policy, elevation rules, Slack integrations |

Default assignment:

- The **Admin** permission level of folders, teams and data sources includes the first five actions for that resource's scope (folder scopes inherit down the folder tree as for other folder actions).
- Fixed role `fixed:accessrequests:admin` (granted to basic role **Admin**): all actions on all scopes, including `accessrequests:home:org`.
- No role grants anything for *creating* a request: any signed-in user may, including basic role `None`.

Hard rules that no permission overrides:

1. The requester of a request can never approve, deny (other than cancel), or act as approver for it.
2. Role-elevation requests are decidable only with `accessrequests:decide` on `accessrequests:home:org` or by an approver named in an elevation rule; folder, team and data source scopes never apply to them.
3. Service accounts and anonymous users cannot decide or revoke.
4. Holding these actions does not by itself reveal a target's details: the approver view contains the base description only.

## 5. Metrics

Namespace `grafana`, subsystem `access_requests`. Registered once on the injected registerer. All label values come from fixed enumerations.

| Metric | Type | Labels |
|---|---|---|
| `grafana_access_requests_requests_total` | counter | `kind` (resource, team, elevation), `state` (pending, approved, denied, expired, revoked, cancelled) |
| `grafana_access_requests_decision_duration_seconds` | histogram | `channel` (grafana, slack, oncall) |
| `grafana_access_requests_active_grants` | gauge | `kind` |
| `grafana_access_requests_oncall_lookup_errors_total` | counter | `source` (grafana_irm, pagerduty, opsgenie_us, opsgenie_eu, custom) |
| `grafana_access_requests_grant_revert_failures_total` | counter | `kind` |
| `grafana_access_requests_slack_interactions_rejected_total` | counter | `reason` (signature, stale, replay, binding, identity, ineligible) |
| `grafana_access_requests_notification_failures_total` | counter | `channel` (email, inapp, slack) |

No org, user, target, policy or host labels.

## 6. Logs and audit

Logger `accessrequest` (+ `.sweeper`, `.oncall`, `.slack`). One Info entry per lifecycle event with keys such as `requestUID`, `orgID`, `kind`, `actorUserID`, `channel`, `outcome`, `grantUID`, `policyUID`. Never logged: justification text, secrets, header values, on-call or Slack response bodies, e-mail addresses returned by on-call sources.

The same events are stored in `access_request_event` (timeline, policy change history) and passed to an `AuditRecorder` interface — no-op in OSS, bound to the audit log where one is available.
