# Contract: RBAC Actions, Configuration, Feature Toggle, Metrics and Audit

## Feature toggle

`pkg/services/featuremgmt/registry.go`:

```go
{
    Name:        "accessRequests",
    Description: "Enables access requests and just-in-time, time-boxed access grants",
    Stage:       FeatureStageExperimental,
    Owner:       identityAccessTeam,
    Expression:  "false",
    Generate:    Generate{LegacyGo: true, LegacyFrontend: true},
}
```

After adding it, run `make gen-feature-toggles`.

## Instance configuration (`conf/defaults.ini`, `conf/sample.ini`)

```ini
#################################### Access requests ##########################
[access_requests]
# Requires the accessRequests feature toggle.
enabled = false
# Upper bound for any grant. Cannot exceed 24h.
max_grant_duration = 8h
# How often expired grants are reverted and pending requests expired.
sweep_interval = 60s
# Allow users to request access to resources in orgs they are not a member of.
allow_cross_org_requests = true
# How long on-call lookups are cached per policy.
oncall_cache_ttl = 30s
# Comma-separated CIDRs or hostnames that custom on-call endpoints may reach despite being private.
oncall_egress_allowlist =
```

## RBAC actions

| Action | Scope(s) | Granted to |
|--------|----------|------------|
| `accessrequests:create` | none | basic roles `None`, `Viewer` (and above, by inheritance) via `fixed:accessrequests:requester` |
| `accessrequests:read` | `folders:uid:*`, `teams:id:*`, `datasources:uid:*`, `accessrequests:home:org` | managed-permission level **Admin** on folder/team/datasource; org Admin (`fixed:accessrequests:admin`) |
| `accessrequests:decide` | same | same |
| `accessrequests.grants:revoke` | same | same |
| `accessrequests.policies:read` | same | same |
| `accessrequests.policies:write` | same | same |
| `accessrequests.settings:write` | none | org Admin |
| `accessrequests.oncall:write` | none | org Admin |

**Fixed roles**: `fixed:accessrequests:requester` and `fixed:accessrequests:admin`, declared with `DeclareFixedRoles` in `pkg/services/accessrequest/accesscontrol.go`.

**Managed-permission mapping**: the `Admin` entries of the folder, team and data source permission maps in `pkg/services/accesscontrol/ossaccesscontrol/` gain `accessrequests:read`, `accessrequests:decide`, `accessrequests.grants:revoke`, `accessrequests.policies:read` and `accessrequests.policies:write`.

**Domain rules** (FR-019, FR-020) are enforced by the service in addition to these actions. Holding `accessrequests:decide` alone is never enough.

## Metrics (`contribute/backend/instrumentation.md`)

| Name | Type | Labels |
|------|------|--------|
| `grafana_access_requests_total` | counter | `kind`, `state` |
| `grafana_access_requests_time_to_decision_seconds` | histogram | `channel` |
| `grafana_access_requests_active_grants` | gauge | `kind` |
| `grafana_access_requests_oncall_lookup_errors_total` | counter | `source` |
| `grafana_access_requests_slack_interactions_total` | counter | `outcome` (`accepted`, `bad_signature`, `stale`, `replay`, `unknown_message`, `user_unmatched`, `not_eligible`, `not_pending`) |

All label values are bounded enums. There are no user, org or resource labels (FR-051).

## Audit / server log (FR-050)

- Logger: `accessrequests.audit`.
- Each entry has the fields `event`, `orgID`, `requestUID`, `grantUID`, `policyUID`, `kind`, `actorUID` (empty for on-call or the system), `channel`, `outcome` and `reason`.
- Events: `create`, `auto_approve`, `decide`, `decide_refused`, `slack_refused`, `apply`, `revert`, `revoke`, `relinquish`, `cancel`, `expire`, `policy_update`, `policy_delete`, `org_settings_update`.
- `AuditSink` interface: the OSS implementation is a no-op, and Enterprise can bind the audit log.
