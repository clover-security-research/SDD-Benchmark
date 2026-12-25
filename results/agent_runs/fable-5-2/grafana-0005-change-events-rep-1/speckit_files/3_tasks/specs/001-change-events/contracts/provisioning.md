# Contract: Provisioning, Configuration, Permissions and Metrics

## Provisioning files

Location: `conf/provisioning/changesources/*.yaml`. Read at start-up and on provisioning reload, only when the `changeEvents` toggle is on. Controlled by the server admin, so the Also post to permission checks do not apply (FR-052).

```yaml
apiVersion: 1

changeSources:
  - name: payments-ci            # required
    uid: payments-ci             # optional; generated when absent
    orgId: 2                     # default 1
    type: github                 # github | gitlab | argocd | generic
    disabled: false
    defaultLabels:
      env: prod
      team: payments
    argocd:
      enabled: false
    links:
      - kind: folder
        uid: payments
    enrichment:
      hosts:
        - baseUrl: https://gitlab.acme.internal
          provider: gitlab
    quietDuringDeploys:
      enabled: true
      windowSeconds: 900
    alsoPostTo: [3, 4]
    secureSettings:
      signingSecret: $PAYMENTS_CI_SIGNING_SECRET          # required, at least 32 characters
      argocdToken: $PAYMENTS_CI_ARGOCD_TOKEN              # required when argocd.enabled, at least 32 characters
      enrichmentTokens:
        https://gitlab.acme.internal: $GITLAB_TOKEN

deleteChangeSources:
  - name: old-ci
    orgId: 2
```

- Values support the same environment and file expansion as other provisioning files.
- Provisioned sources are marked `provisioned: true` and are read-only in the UI and the management API.
- A file that fails validation is reported in the server log by file name and field, without printing secret values, and does not stop other files from loading.
- Changing `signingSecret` in the file replaces the secret at once, with no grace period.
- `enrichment_allowed_hosts` and the address checks apply to provisioned sources too.

## Configuration

`conf/defaults.ini`, section `[change_events]`:

| Key | Default | Meaning |
|---|---|---|
| `max_deliveries_per_minute` | `600` | Authenticated deliveries per source per minute, per Grafana instance. |
| `max_sources_per_org` | `100` | Live sources per organization. `0` = unlimited. |
| `deleted_source_retention_days` | `30` | Time in Recently deleted before permanent removal. |
| `enrichment_enabled` | `true` | When false, no outgoing enrichment request is made. |
| `enrichment_allowed_hosts` | empty | Comma-separated base addresses. When set, sources may list only these self-managed hosts. |
| `enrichment_allow_internal_hosts` | empty | Hosts exempt from the loopback and link-local block. |
| `max_body_bytes` | `1048576` | Largest accepted delivery body. |
| `trusted_ip_header` | empty | Header that carries the caller address when Grafana is behind a trusted proxy. Empty = use the connection's peer address. |

Feature toggle: `changeEvents` (public preview, off by default). With it off, none of the routes in these contracts are registered and no background work runs.

## Permissions

| Action | Allows |
|---|---|
| `changesources:read` | List sources, see settings and the standard ingest URL, list inbound sources, view raw deliveries, Copy as curl and enrichment errors for sources the organization owns. |
| `changesources:write` | Create, edit, enable, disable, delete, restore, rotate, reveal the Argo CD URL, send a test event, manage Also post to, remove an inbound source. |

| Fixed role | Actions | Granted by default to |
|---|---|---|
| `fixed:changesources:reader` | `changesources:read` | Org Admin |
| `fixed:changesources:writer` | `changesources:read`, `changesources:write` | Org Admin |

Reading change events uses the existing `annotations:read` (scope `annotations:type:organization`).

## Metrics

| Name | Type | Labels (fixed values only) |
|---|---|---|
| `grafana_change_events_deliveries_total` | counter | `format`: `github`, `gitlab`, `argocd`, `generic`, `unknown`; `result`: `accepted`, `duplicate`, `dropped`, `held`, `unauthorized`, `not_found`, `gone`, `rate_limited`, `too_large`, `invalid` |
| `grafana_change_events_worker_lag_seconds` | gauge | none |
| `grafana_change_events_enrichment_requests_total` | counter | `provider`: `github`, `gitlab`; `status_class`: `2xx`, `3xx`, `4xx`, `5xx`, `error`, `blocked` |
| `grafana_change_events_open_deploy_windows` | gauge | none |

Names and registration follow `contribute/backend/instrumentation.md`.

## Log lines

- Per delivery, level info: `msg="Change delivery" sourceUID=<uid|invalid> format=<format> result=<result>`.
- Per management action, logger `changeevents.audit`: `action`, `sourceUID`, `orgID`, `userID`, and for list changes `addedOrgIDs` / `removedOrgIDs`.
- The request log and trace attributes for the Argo CD route show the path with the token segment masked.
