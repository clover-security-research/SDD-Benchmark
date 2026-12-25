# Contract: Change Source Management API

Base `/api/change-sources`. Session/token auth. Read = `change.sources:read`; write = `change.sources:write`. Feature toggle off → 404.

| Method & path | Permission | Description |
|---|---|---|
| `GET /` | read | List sources in the caller's org (`?state=deleted` for Recently deleted) |
| `POST /` | write | Create; response includes `deliveryAddress` and `signingSecret` once |
| `GET /{uid}` | read | Settings; `hasSigningSecret`, `hasEnrichmentToken` booleans only; Argo address visible to read holders |
| `PUT /{uid}` | write | Update (org list changes re-checked against actor permissions) |
| `POST /{uid}/disable`, `/enable` | write | State change; disable expires open windows and discards pending deliveries |
| `DELETE /{uid}` | write | Soft delete (retention setting) |
| `POST /{uid}/restore` | write | 409 `name-conflict` if name taken; body may carry `name` |
| `POST /{uid}/rotate-secret` | write | Body `{revokePreviousNow: bool}`; returns new secret once |
| `POST /{uid}/test` | write | Send test event; returns event id |
| `GET /{uid}/events/{eventId}/delivery` | read | Raw delivery body (pretty-printed by client) |
| `GET /target-orgs` | write | Orgs where the caller may manage sources (picker) |

Errors: `400` validation, `403` permission, `404`, `409` conflict, `422` quota reached (`max_sources_per_org`), `412`/`403` for provisioned sources.

Create/update body fields: `name`, `type`, `acceptedFormats[]`, `defaultLabels{}`, `linkedDashboards[]`, `enrichmentToken?`, `allowedEnrichmentHosts[]`, `quiet{enabled, windowSeconds}`, `targetOrgIds[]`, `enabled`.

Secrets (`signingSecret`, `enrichmentToken`) are never present in any GET response, list, log or audit record.

Audit: create, update, enable, disable, delete, restore, rotate → record with acting user and source uid.

OpenAPI: add annotations and run `make swagger-gen`.
