# Contract: File Provisioning, Configuration, Metrics

## Provisioning file

Location: `<paths.provisioning>/changesources/*.yaml`. Read at start-up and on provisioning reload.
Only server administrators can place these files.

```yaml
apiVersion: 1

changeSources:
  - name: platform-deploys            # required; unique per org
    orgId: 1                          # or orgName; default 1
    uid: platformdeploys              # optional; generated if omitted
    type: argocd                      # github | gitlab | argocd | generic
    acceptedFormats: [argocd, generic]
    defaultLabels:
      env: prod
    quietDuringDeploys:
      enabled: true
      window: 15m
    enrichmentHosts:
      - url: https://gitlab.internal.example
        provider: gitlab
    alsoPostTo: [2, 3]                # any organizations (FR-042)
    disabled: false
    secureSettings:
      signingSecret: $__file{/run/secrets/change_signing}   # required; min 32 characters
      argoCDToken: $__env{ARGOCD_CHANGE_TOKEN}              # required when argocd is accepted
      enrichmentToken: $__file{/run/secrets/gitlab_ro}

deleteChangeSources:
  - name: old-source
    orgId: 1
```

- Provisioned sources are stored with `provenance: file`; the UI and management API refuse to
  modify, rotate, delete or restore them.
- `signingSecret` is required, and `argoCDToken` is required when `argocd` is an accepted format:
  a provisioned source has no "shown once" screen, and generated secrets are never logged, so there
  would be no way to learn them. A file missing one is rejected with an error naming the key.
  Values shorter than 32 characters are rejected.
- The same validation as the API applies, except the Also post to permission check.

## Configuration (`conf/defaults.ini`, `conf/sample.ini`)

```ini
[change_events]
# Maximum deliveries accepted per source per minute (per Grafana instance).
max_deliveries_per_minute = 600
# Maximum number of change sources per organization. 0 means unlimited.
max_sources_per_org = 100
# Days a deleted source stays in Recently deleted before it is permanently removed.
deleted_retention_days = 30
# Fetch commit and pull request details from approved hosts.
enrichment_enabled = true
# Allow approved enrichment hosts that resolve to private network addresses.
# Loopback and link-local addresses are always refused.
enrichment_allow_private_networks = false
```

Feature toggle: `changeEvents` (public preview, default off).

## Metrics

| Name | Type | Labels (bounded) |
|---|---|---|
| `grafana_change_events_deliveries_total` | counter | `format` (github, gitlab, argocd, generic, unknown), `result` (accepted, duplicate, dropped, unauthorized, not_found, gone, rate_limited, invalid, too_large) |
| `grafana_change_events_processing_lag_seconds` | histogram | — |
| `grafana_change_events_enrichment_requests_total` | counter | `provider` (github, gitlab), `status_class` (2xx, 3xx, 4xx, 5xx, error, blocked) |
| `grafana_change_events_open_deploy_windows` | gauge | — |

No label carries a source UID, organization, host name or anything taken from a delivery.

## Log line per delivery

`logger=changeevents.ingest level=info msg="Delivery handled" sourceUID=… format=… result=…`

Never logged: bodies, headers, signing secrets, Argo CD tokens or URLs, enrichment tokens.

## Usage statistics

`stats.change_events.sources.<type>.count`, `stats.change_events.dashboards_with_changes_annotation.count`;
frontend interaction `grafana_change_events_drawer_opened`.
