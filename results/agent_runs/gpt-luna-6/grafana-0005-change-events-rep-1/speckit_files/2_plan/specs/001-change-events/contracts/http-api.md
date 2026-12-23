# Change Events HTTP Contract

Version 1 of the management, query, and delivery interfaces. Management operations require Grafana user authentication and source-management authorization. Delivery operations authenticate with the source credential and do not use an interactive Grafana user. All JSON timestamps are RFC 3339 UTC unless an upstream provider format requires another representation.

## Source management

Base path: `/api/change-events/v1/sources`

| Method and path | Purpose | Success |
|---|---|---|
| `GET /sources` | List sources in the active organization; secrets are masked. | `200` with `{items, nextPageToken?}` |
| `POST /sources` | Create a source. | `201` with `{source, deliveryUrl, deliverySecret?, argocdDeliveryUrl?}`; secrets/opaque URLs are returned once. |
| `GET /sources/{sourceUid}` | Read source configuration and lifecycle state. | `200`; secret fields are omitted/masked. |
| `PUT /sources/{sourceUid}` | Replace mutable configuration. Ownership is immutable. | `200` with masked source. |
| `POST /sources/{sourceUid}/disable` | Reject subsequent deliveries immediately. | `200` with state. |
| `POST /sources/{sourceUid}/enable` | Resume an explicitly disabled source. | `200` with state. |
| `POST /sources/{sourceUid}/delete` | Enter 30-day recoverable deletion state; continue processing deliveries. | `202` with `deletedAt` and `purgeAt`. |
| `POST /sources/{sourceUid}/restore` | Restore settings/history and prior enabled/disabled state during recovery. | `200` with restored source. |
| `POST /sources/{sourceUid}/rotate-credential` | Replace shared credential and retain previous credential for 24 hours. | `200` with `{deliverySecret, previousCredentialValidUntil}`; new secret is returned once. |
| `POST /sources/{sourceUid}/sample` | Validate and normalize a representative sample through the provider pipeline. | `200` with normalized preview and validation result. |

Create/update configuration uses these fields:

```json
{
  "name": "payments-production",
  "formats": ["github", "argocd", "generic"],
  "defaultLabels": {"service": "payments", "environment": "production"},
  "dashboardLinks": ["payments-overview"],
  "folderLinks": [],
  "enrichment": {
    "provider": "github",
    "baseUrl": "https://api.github.com",
    "credential": "write-only secret on create/update"
  },
  "quietPeriods": {"enabled": false, "durationSeconds": 900},
  "destinationOrgIds": [2, 3]
}
```

`credential` and `enrichment.credential` are write-only. Create and rotate responses return delivery credentials only once. List/get/update responses never reveal secret values. Source ownership is derived from the authenticated active organization; server administrators use the provisioning surface for organization selection. Delegated readers can list/get; delegated writers can create/update/disable/delete/restore/rotate within their organization. Selecting an additional destination requires manager membership in that organization. Provisioning any organization requires server-administrator control.

## Event query and detail

| Method and path | Purpose | Success |
|---|---|---|
| `GET /events` | Search organization events. | `200` with `{items, nextPageToken?}` |
| `GET /events/{eventUid}` | Read event detail and formatted original delivery. | `200` with full event under annotation-read authorization. |
| `GET /events/{eventUid}/replay-command` | Return a populated `curl` command with credential placeholder, never a credential. | `200` with `{command}` |

`GET /events` accepts `from`, `to`, `service`, `environment`, repeated `kind`, `query`, `sourceUid`, `limit`, and `pageToken`. Results are ordered by `eventTime` descending with a stable UID tie-breaker. The service and environment filters match normalized labels. Missing `service` label is treated as applying to all source-covered services for dashboard/annotation matching.

An event response contains `uid`, `sourceUid`, `sourceName`, `provider`, `kind`, `eventTime`, `receivedAt`, `message`, optional `author`, `deploymentId`, `labels`, `links`, `repository`, `commits`, `enrichment`, `rawDelivery`, and optional `enrichmentError`. Event reads use the Grafana annotation-read permission model; they do not grant source-management access. The annotation adapter returns marker fields compatible with Grafana's annotation query consumers.

## Delivery ingress

### Shared source URL

`POST /api/change-events/v1/deliver/{sourceUid}` accepts GitHub, GitLab, and Generic payloads. The endpoint determines the format from the request rather than a per-source endpoint.

- **GitHub**: configure the source's delivery secret in GitHub; verify `X-Hub-Signature-256` (`sha256=<hex>`) as HMAC-SHA256 of the exact raw request body.
- **GitLab**: prefer its signing token and verify the documented `webhook-id`, `webhook-timestamp`, and `webhook-signature` HMAC-SHA256 format; support `X-Gitlab-Token` shared-secret senders where selected in source setup. For signed requests, enforce timestamp freshness and use `webhook-id` for idempotency.
- **Generic**: require `X-Change-Events-Signature: sha256=<hex>` with the source shared secret over the raw body. Require a JSON object.

Supported Generic JSON shape:

```json
{
  "kind": "deploy_started",
  "eventTime": "2026-12-22T12:00:00Z",
  "message": "Deploy payments 4.2.1",
  "deploymentId": "rollout-042",
  "labels": {"service": "payments", "environment": "production"},
  "links": [{"label": "Build", "url": "https://ci.example/build/42"}],
  "repository": {"url": "https://github.com/example/payments", "commit": "abc123"},
  "commits": [{"sha": "abc123", "url": "https://github.com/example/payments/commit/abc123"}]
}
```

`kind` accepts `deploy_started`, `deploy_finished`, `deploy_failed`, `rollback`, `configuration_change`, `feature_flag_change`, or `custom_change`. Optional repository/commit fields feed best-effort enrichment. Unknown kinds in Generic requests are invalid; recognized provider event types outside the supported set are acknowledged and dropped.

### Argo CD source URL

Argo CD receives a distinct source-specific address:

`POST /api/change-events/v1/argocd/{opaqueSourceToken}`

The opaque URL token is the credential. Treat it as a secret: do not log the full URL, return it after creation, or accept it for disabled or permanently deleted sources. The handler parses supported Argo CD synchronization lifecycle notifications and normalizes them to the same event model.

### Delivery responses

| Condition | HTTP response | Persist event? |
|---|---:|---:|
| Valid supported delivery accepted | `202 Accepted` with `{deliveryId, status:"accepted"}` | Yes, per valid destination |
| Recognized provider event is unsupported | `202 Accepted` with `{status:"ignored"}` | No |
| Invalid payload or failed authentication | `400` / `401` | No |
| Disabled or permanently deleted source | `410 Gone` | No |
| Source in recoverable deletion state | Normal accepted response | Yes |
| Per-source/instance rate limit exceeded | `429 Too Many Requests` | No |
| Temporary service-wide processing failure before acceptance | `503 Service Unavailable` | No; sender may retry |

Apply request body-size and processing-time limits before parsing. Never log credentials, signatures, full Argo CD URLs, or raw request bodies. Record bounded outcome metrics. Destination failures are isolated: successful destination copies remain committed, failed destinations are retried idempotently, and the response acknowledges acceptance once the service has durably accepted the delivery for processing.

## Provisioning contract

File provisioning uses the same source fields and service validation as the management API. Server configuration owns which organizations may be managed and can create/update only the resources allowed to the server administrator. File-managed resources carry provenance and cannot be silently overwritten through ordinary user management. The Terraform provider uses the same source CRUD, validation, secret write-only, and lifecycle operations from its separate provider project; provider-specific drift and import behavior are defined by that project.
