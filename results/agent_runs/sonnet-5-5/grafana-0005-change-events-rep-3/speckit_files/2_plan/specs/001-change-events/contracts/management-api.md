# Contract: Management and read API

Base: `/api/change-events`. All routes require the `changeEvents` toggle (else 404). Authenticated with normal Grafana auth.

## Sources (`changeevents.sources:read` for GET, `:write` for others, scoped to org)

| Method | Path | Notes |
|---|---|---|
| GET | `/sources` | list; excludes deleted unless `?deleted=true`; target orgs the caller cannot see appear as `{"hiddenTargetOrgs": n}` |
| POST | `/sources` | body: `name,type,defaultLabels,linkedDashboardUids,linkedFolderUids,enrichmentToken,enrichmentTokenHost,approvedHosts,acceptArgocd,quietEnabled,quietWindowSeconds,targetOrgIds`. Response includes `ingestUrl` and `secret` (only time) |
| GET | `/sources/{uid}` | never returns secrets; returns `ingestUrl`, `hasEnrichmentToken` |
| PUT | `/sources/{uid}` | 403 if provisioned; adding target org checks the caller's rights in that org |
| POST | `/sources/{uid}/rotate` | body `{}`; returns new `secret` once; previous valid 24 h |
| POST | `/sources/{uid}/revoke-previous` | clears previous secret |
| POST | `/sources/{uid}/disable`, `/enable` | disable ends open silences |
| DELETE | `/sources/{uid}` | soft delete |
| POST | `/sources/{uid}/restore` | |
| POST | `/sources/{uid}/test` | sends a sample delivery through the real ingest path |
| GET | `/eligible-orgs` | orgs where the caller can manage sources, write annotations and silences |

Errors: 400 validation (including source limit reached message), 403, 404, 409 name collision.

## Events (`annotations:read`, org scope)

| Method | Path | Notes |
|---|---|---|
| GET | `/timeline` | query `service,env,kind,from,to,query,limit`; returns normalised events with enrichment; never raw/ingestUrl/credentials |
| GET | `/events/{id}` | event detail: message, author, enrichment, labels, source name, received time |
| GET | `/events/{id}/raw` | `changeevents.sources:read`; pretty-printed raw body |
| GET | `/events/{id}/curl` | `changeevents.sources:read`; command with placeholder secret/signature |

## Annotations API change
`POST/PUT/PATCH /api/annotations` reject (400) tags equal to `change` or starting with `change_` when the toggle is on. Otherwise unchanged (FR-043).

## Provisioning file (`provisioning/change-events/*.yaml`)
```yaml
apiVersion: 1
sources:
  - orgId: 1
    name: payments
    type: github
    defaultLabels: { service: payments-api, env: prod }
    quietEnabled: true
    quietWindowSeconds: 900
deleteSources:
  - { orgId: 1, name: old }
```

## Permissions
`changeevents.sources:read`, `changeevents.sources:write` (Org Admin by default); fixed roles `fixed:changeevents.sources:reader|writer`.
