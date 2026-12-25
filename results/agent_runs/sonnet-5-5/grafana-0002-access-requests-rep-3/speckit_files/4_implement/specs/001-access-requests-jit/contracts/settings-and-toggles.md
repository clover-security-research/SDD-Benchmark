# Contract: settings and feature toggle

Feature toggle `accessRequests` (default false, experimental first, then public preview, per the PRD roll-out).

```ini
[access_requests]
enabled = false
max_duration = 8h          # ceiling for policy maximums; hard limit 24h
sweep_interval = 60s
allow_cross_org = false
oncall_cache_ttl = 30s
oncall_allow_private_addresses = false
create_rate_per_minute = 10
preview_rate_per_minute = 60
```

Both the toggle and `enabled` must be true. Values above the hard limits are clamped with a warning in the log. Org-level switches live in the DB (data-model.md, `access_request_org_settings`).

Permissions (access control): `access.requests:read`, `access.requests:decide`, `access.policies:write`, with scopes `folders:uid:*`, `teams:id:*`, `datasources:uid:*`, held by the matching Admin fixed roles and org admin.

Metrics: `grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds{channel}`, `grafana_access_grants_active`, `grafana_access_oncall_lookup_errors_total{source}`, `grafana_access_grant_revert_failures_total`.
