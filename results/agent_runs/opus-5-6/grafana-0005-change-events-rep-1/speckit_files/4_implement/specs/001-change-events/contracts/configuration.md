# Contract: Configuration, Provisioning, Metrics and Logs

## `conf/defaults.ini`

```ini
[change_events]
# Accepted deliveries per source, per minute, on each Grafana instance.
rate_limit_per_minute = 600

# Failed authentications per source and client address, per minute, on each Grafana instance.
unauthenticated_rate_limit_per_minute = 60

# Largest delivery body, in bytes.
max_body_size_bytes = 1048576

# Sources per organization, not counting deleted ones. 0 means unlimited.
max_sources_per_org = 100

# How long deleted sources can be restored.
deleted_source_retention = 30d

# Fetch commit and pull request details from GitHub and GitLab.
enrichment_enabled = true

# Provider hosts that may resolve to internal addresses. Comma separated host names, IP addresses or CIDR ranges.
# Host names allow private addresses only. Loopback, link-local and metadata addresses need an IP address or range.
allowed_internal_hosts =

# Longest total time that one deployment can keep alerts quiet.
max_quiet_duration = 6h
```

Also added to `conf/sample.ini` and the configuration documentation. The feature toggle is `changeEvents`.

## Provisioning file

`provisioning/change-sources/*.yaml`:

```yaml
apiVersion: 1

changeSources:
  - orgId: 1
    uid: payments
    name: payments
    type: github
    enabled: true
    defaultLabels:
      env: prod
    linkedDashboards: [abc]
    linkedFolders: []
    signingSecret: $CHANGE_SOURCE_SECRET # at least 32 characters
    revokePreviousSecret: false
    argocd:
      enabled: true
      credential: $ARGOCD_CREDENTIAL # at least 32 characters, [A-Za-z0-9_-]
    enrichment:
      enabled: true
      hosts:
        - provider: gitlab
          url: https://gitlab.example.com
          token: $GITLAB_TOKEN
          allowInsecure: false
    quiet:
      enabled: false
      window: 15m
    alsoPostTo: [2, 3]

deleteChangeSources:
  - orgId: 1
    uid: old-source
```

- `orgId` defaults to 1. `uid`, `name`, `type` and `signingSecret` are required, except that `signingSecret` is optional for type `argocd`.
- A changed secret is treated as a rotation.
- A source left out of the files stays as it is. Use `deleteChangeSources` to delete it.
- An error names the file, source and field, never a value. As with data sources, an invalid file stops startup and fails a reload.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_change_events_deliveries_total` | counter | `format`, `result` |
| `grafana_change_events_processing_delay_seconds` | histogram | none |
| `grafana_change_events_tasks_failed_total` | counter | `kind` |
| `grafana_change_events_enrichment_requests_total` | counter | `provider`, `status` |
| `grafana_change_events_open_windows` | gauge | none |

- `format`: `github`, `gitlab`, `argocd`, `generic`, `unknown`.
- `result`: `accepted`, `duplicate`, `merged`, `ignored`, `unauthorized`, `invalid`, `too_large`, `rate_limited`, `not_found`, `gone`, `error`.
- `status`: `2xx`, `3xx`, `4xx`, `5xx`, `timeout`, `blocked`, `error`.
- `open_windows` is read from the database, so every instance reports the same value. Use `max`, not `sum`.

Registered once with `promauto.With(reg)`, with full names, as `contribute/backend/instrumentation.md` asks.

## Logs

Logger `change-events`. One line per delivery: `sourceUID`, `format`, `result`, `eventUID`, `duration`. An unknown source UID is logged only if it is a valid UID. Never logged: bodies, header values, credentials or validation values. Failures beyond the unauthenticated limit are counted but not logged individually.
