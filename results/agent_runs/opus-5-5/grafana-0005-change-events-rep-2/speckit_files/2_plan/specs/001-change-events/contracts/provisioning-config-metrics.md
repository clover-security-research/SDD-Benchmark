# Contract: Provisioning file, instance settings, metrics, RBAC

## File provisioning (`conf/provisioning/change_sources/*.yaml`)

Implemented in `pkg/services/provisioning/changesources/`, wired into
`pkg/services/provisioning/provisioning.go` alongside datasources/dashboards. Values support
`$__env{VAR}` / `$__file{path}` interpolation (`pkg/services/provisioning/values`).

```yaml
apiVersion: 1

deleteChangeSources:
  - name: old-ci
    orgId: 1

changeSources:
  - name: payments-ci
    orgId: 3
    uid: payments-ci-prod          # optional; generated if omitted (≥16 chars if provided)
    type: github
    defaultLabels: { env: prod, team: payments }
    linkedDashboards: [abc123]
    linkedFolders: []
    enrichmentHosts: [https://ghe.kestrel.example]
    quietDuringDeploys: { enabled: true, windowMinutes: 30 }
    allowUnverifiedArgoCD: false
    alsoPostTo: [4, 5]             # server admin: exempt from per-org check (FR-045)
    state: active                  # active | disabled
    secureSettings:
      secret: $__env{PAYMENTS_CI_SECRET}            # required
      enrichmentToken: $__file{/run/secrets/gh-token} # optional
```

Rules: provisioned sources get `provisioned=true` and are read-only in UI/API (FR-009). Missing `secret` →
provisioning error for that entry. Source limit (FR-008) applies; exceeding it is logged as an error.
Re-provisioning updates in place by `(orgId, name)` or `uid`.

## Instance settings (`conf/defaults.ini`, `conf/sample.ini`; parsed in `pkg/setting/setting_change_events.go`)

```ini
[change_events]
# Maximum deliveries per minute accepted for one change source (per Grafana instance)
max_deliveries_per_minute = 600
# Maximum change sources per org, 0 = unlimited
max_sources_per_org = 100
# Days a deleted change source can be restored before it is purged
deleted_retention_days = 30
# Fetch commit and pull/merge request details from GitHub/GitLab
enrichment_enabled = true
```

Feature toggle: `[feature_toggles] changeEvents = true`.

## Metrics (namespace `grafana`, subsystem `change_events`)

| Name | Type | Labels (bounded) |
|---|---|---|
| `grafana_change_events_deliveries_total` | counter | `format` ∈ {github,gitlab,argocd,generic,unknown}, `result` ∈ {accepted,ignored,duplicate,rejected_auth,rejected_invalid,rejected_gone,rejected_not_found,rejected_too_large,rate_limited} |
| `grafana_change_events_processing_lag_seconds` | histogram | `job` ∈ {write,window,enrich} |
| `grafana_change_events_enrichment_requests_total` | counter | `provider` ∈ {github,gitlab}, `status` ∈ {2xx,3xx,4xx,5xx,timeout,blocked,error} |
| `grafana_change_events_deploy_windows_open` | gauge | none |

No per-source, per-org or per-host labels (FR-055). Registered once through the Wire-injected
`prometheus.Registerer` (see `contribute/backend/instrumentation.md`).

## Logging (FR-056)

Logger `changeevents`. Per delivery: `Info("Change delivery", "source", uid, "format", f, "result", r,
"reason", code)`. Never logged: body, headers, signatures, secrets, tokens, enrichment responses.

## RBAC

| Fixed role | Permissions | Default grant |
|---|---|---|
| `fixed:changesources:reader` ("Change sources reader") | `changesources:read` on `changesources:*` | Admin |
| `fixed:changesources:writer` ("Change sources writer") | `changesources:read`, `changesources:write` on `changesources:*` | Admin |

Frontend: `AccessControlAction.ChangeSourcesRead/Write` added to `public/app/types/accessControl.ts`.
