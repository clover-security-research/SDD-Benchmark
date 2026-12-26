# Contract: Configuration, Provisioning and Operations

## `conf/defaults.ini`

```ini
[change_events]
# Maximum number of change sources per organization. 0 means unlimited.
max_sources_per_org = 100

# Maximum size of a delivery body, in bytes.
max_body_size = 1048576

# Authenticated deliveries accepted per source and minute.
rate_limit_per_minute = 600

# Failed authentication attempts per source, client address and minute before Grafana answers 429.
failed_auth_limit_per_minute = 60

# How long deleted sources can be restored.
deleted_source_retention = 30d

# Fetch commit and pull request details from GitHub and GitLab.
enrichment_enabled = true

# Space-separated hostnames, IPs or CIDRs that enrichment may reach on loopback, link-local or private addresses.
enrichment_allowed_private_hosts =
```

`conf/sample.ini` gets the same section, commented out. The 24-hour rotation period, 30-day raw delivery retention, 2-hour window maximum, 6-hour limit and 10-second provider timeout are fixed.

## Feature toggle

`changeEvents`: public preview, off by default in 13.6, on by default in 14.0. Read on each request, so no restart is needed when the flag provider changes it.

## Roles

| Role | Permissions | Granted to |
| --- | --- | --- |
| `fixed:changesources:reader` | `changesources:read` | Admin |
| `fixed:changesources:writer` | `changesources:read`, `changesources:write` | Admin |

Permissions have no scope.

## Provisioning

`<provisioning>/change-sources/*.yaml`

```yaml
apiVersion: 1

deleteChangeSources:
  - uid: old-ci
    orgId: 1

changeSources:
  - uid: payments-ci          # required
    orgId: 1                  # or orgName; default 1
    name: payments-ci
    type: github
    enabled: true
    signingSecret: $__env{PAYMENTS_CI_SECRET}   # required, at least 16 characters
    revokePreviousSecret: false
    argocd:
      enabled: false
      credential: $__file{/run/secrets/argocd}  # required if enabled, at least 32 characters
    defaultLabels: { env: prod, team: payments }
    linkedDashboards: []
    linkedFolders: []
    quiet: { enabled: false, windowSeconds: 900 }
    providers:
      - { kind: gitlab, url: https://gitlab.example.com, token: $__env{GITLAB_TOKEN} }
    targetOrgs: [2, 3]
```

- An invalid source is logged as an error with file and source name. A new one is not created, and an existing one is disabled. Other sources load and startup continues.
- Sources removed from all files are not deleted automatically; use `deleteChangeSources`. Deleted sources go to Recently deleted.
- A changed secret keeps the previous one for 24 hours unless `revokePreviousSecret` is true.
- `POST /api/admin/provisioning/change-sources/reload` needs `provisioning:reload` with scope `provisioners:change-sources`.
- An org that removed the source is not re-added by reloading an unchanged list (research R19).

## Metrics

| Name | Type | Labels |
| --- | --- | --- |
| `grafana_change_events_deliveries_total` | counter | `format`, `result` |
| `grafana_change_events_processing_delay_seconds` | histogram | – |
| `grafana_change_events_enrichment_requests_total` | counter | `provider`, `status` |
| `grafana_change_events_open_windows` | gauge | – |

- `format`: `github`, `gitlab`, `argocd`, `generic`, `unknown`.
- `result`: `accepted`, `duplicate`, `ignored`, `unauthorized`, `gone`, `too_large`, `malformed`, `rate_limited`, `error`.
- `provider`: `github`, `gitlab`. `status`: `2xx`, `3xx`, `4xx`, `5xx`, `timeout`, `blocked`, `error`.
- Unknown sources are not counted per source, and no label contains a UID, host or org.
- Every instance reports the same shared number of open windows, so use `max`, not `sum`.

## Logs

One entry per delivery to a known source, from logger `changeevents.ingest`: `sourceUid`, `format`, `result`, `eventUid`. No body, headers or credentials.

Administrative actions are logged by `changeevents.audit`: `action`, `sourceUid`, `orgId`, `userUid`, and `targetOrgIds` where relevant. Actions: `create`, `update`, `enable`, `disable`, `delete`, `restore`, `rotate`, `revoke`, `target-add`, `target-remove`, `purge`.

## Usage statistics

Backend: `stats.change_sources.<type>.count` and `stats.change_sources.orgs.count`. Frontend: `grafana_changes_drawer_opened` with `origin` (`dashboard`, `explore`), and whether a loaded dashboard has the Changes annotation.
