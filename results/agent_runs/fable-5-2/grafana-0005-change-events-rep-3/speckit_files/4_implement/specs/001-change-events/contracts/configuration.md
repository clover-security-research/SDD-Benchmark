# Contract: Configuration, Provisioning and Metrics

Covers FR-002, FR-019, FR-060 to FR-064.

## Feature toggles

| Toggle | Stage | Default | Effect |
|---|---|---|---|
| `changeEvents` | Public preview | off | Ingest addresses, source API, timeline API, background workers, navigation entry and all Change Events UI |
| `changeEventsExploreGraph` | Experimental (frontend) | off | Change markers on the Explore graph. The Changes drawer in Explore does not depend on it |

## Instance settings

Section `[change_events]` in `conf/defaults.ini`.

| Key | Default | Meaning |
|---|---|---|
| `ingest_rate_limit_per_minute` | `600` | Deliveries per source per minute, per Grafana instance |
| `unknown_source_rate_limit_per_minute` | `60` | Requests per client IP per minute for unknown source identifiers |
| `max_body_bytes` | `1048576` | Largest accepted delivery body |
| `max_sources_per_org` | `100` | `0` means unlimited |
| `deleted_retention_days` | `30` | Time in Recently deleted before permanent removal |
| `enrichment_enabled` | `true` | `false` stops all outgoing enrichment requests |
| `enrichment_private_hosts` | empty | Comma-separated `host` or `host:port` entries that enrichment may reach on loopback, link-local or private networks |

Event retention follows the existing `[annotations.api]` settings. The 2-hour maximum window and the 8-hour cumulative limit are not configurable.

## Provisioning

Files: `<provisioning path>/change-sources/*.yaml`. Loaded at start and on provisioning reload. Sources defined here are read-only in the UI and API.

```yaml
apiVersion: 1

sources:
  - uid: platform-deploys          # optional; generated from the name if omitted
    orgId: 1                       # default 1
    name: platform-deploys
    type: github
    formats: [github, argocd]      # default: [<type>]
    enabled: true
    defaultLabels:
      env: prod
    secureSettings:
      signingSecret: $CHANGE_SOURCE_SIGNING_SECRET      # required
      argocdAddressSecret: $CHANGE_SOURCE_ARGOCD_SECRET # required when argocd is in formats
      enrichmentToken: $GITHUB_TOKEN                    # optional
    enrichmentHosts:
      - host: github.example.com
        provider: github
    quietDuringDeploys:
      enabled: true
      windowSeconds: 900
    alsoPostTo:
      - orgId: 7
        deployWindows: true
    links:
      - kind: folder
        uid: payments

deleteSources:
  - orgId: 1
    name: old-source
```

Rules:

- The same validation as the API applies (names, labels, formats, window ≤ 7200 seconds, hosts). An invalid file fails provisioning with a message that names the file and field and never prints a secret value.
- `alsoPostTo` organizations must exist. Listing them is the server admin's authority; no user permission check applies.
- Secrets are taken from the file (normally through environment variables). They are never generated for provisioned sources and never written back.
- Removing a source from the files does not delete it; use `deleteSources`.

## Metrics

| Metric | Type | Labels |
|---|---|---|
| `grafana_changeevents_deliveries_total` | counter | `format` (`github`, `gitlab`, `argocd`, `generic`, `unknown`), `result` (`accepted`, `duplicate`, `ignored`, `unauthorized`, `gone`, `rate_limited`, `too_large`, `invalid`) |
| `grafana_changeevents_processing_lag_seconds` | histogram | none. Time from acceptance to the event being written |
| `grafana_changeevents_enrichment_requests_total` | counter | `provider` (`github`, `gitlab`), `outcome` (`ok`, `cached`, and the failure categories in the data model) |
| `grafana_changeevents_deploy_windows_open` | gauge | none |

No metric has a label with a source identifier, organization, service name or any other unbounded value.

## Logs

- Logger `changeevents.ingest`: one line per delivery with `sourceUID`, `format`, `result`.
- Logger `changeevents.audit`: one line per management action with the acting user, source UID and names of changed settings.
- Neither logger, nor the HTTP request log, nor traces contain secrets, the Argo CD address secret, signatures or delivery bodies.
