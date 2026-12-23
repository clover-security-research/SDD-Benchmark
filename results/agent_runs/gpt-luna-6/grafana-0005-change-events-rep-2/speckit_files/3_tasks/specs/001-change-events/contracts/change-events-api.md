# Change Events API Contract

This is the proposed versioned contract for the Grafana Change Events app. Namespaced resource requests use the owning Grafana organization as the app-platform namespace. The same source resource contract is consumed by the UI, file provisioning, and the Terraform provider in its own repository.

## Resource API

Base: `/apis/changeevents.grafana.app/v1alpha1/namespaces/{namespace}`

### Change sources

| Method | Path | Permission / behavior |
|---|---|---|
| `GET` | `/changesources` | List sources visible to the caller; ordinary listing excludes deleted sources. |
| `POST` | `/changesources` | Create an organization-owned source. Returns setup address and generated secret once. |
| `GET` | `/changesources/{uid}` | Read source configuration and credential metadata; never returns secret values. |
| `PUT` | `/changesources/{uid}` | Update settings, defaults, destinations, enrichment, and quieting. Requires source-writer permission. |
| `POST` | `/changesources/{uid}/delete` | Logical delete for 30 days; ingestion remains enabled during recovery. Does not physically delete the app-platform resource. |
| `POST` | `/changesources/{uid}/disable` | Immediately stop processing new deliveries. |
| `POST` | `/changesources/{uid}/restore` | Restore a source during retention with its UID and event history. |
| `POST` | `/changesources/{uid}/rotate-credential` | Generate a replacement secret and preserve the previous secret for 24 hours. Returns new secret once. |
| `POST` | `/changesources/{uid}/sample` | Submit a sample through the same validation, normalization, and async processing path. Requires source-writer permission. |

Source management uses distinct reader and writer permissions; organization administrators receive both by default. Credential values are write-only and must not appear in resource reads, errors, logs, or audit records.

### Change events and search

| Method | Path | Permission / behavior |
|---|---|---|
| `GET` | `/changeeventprojections` | Paginated event list in this destination namespace; includes source-organization events through local projections and applies annotation-read permission. Supports time, service, environment, kind, and text filters. |
| `GET` | `/changeeventprojections/{uid}` | Read normalized event and enrichment details from the destination-local projection after annotation-read authorization. |
| `GET` | `/changeeventprojections/{uid}/delivery` | Read exact saved body and safe resend command after annotation-read authorization. Response excludes request authentication headers and signing-secret values. |
| `GET` | `/changes/search` | Custom annotation-compatible query returning event markers for dashboard, Explore, and alert-rule consumers. Supports `from`, `to`, `service`, `environment`, `kind`, and `query`. |

Readers need no additional grant beyond existing annotation read permission. Event responses do not include secret references or credentials.

## Webhook Ingest

`POST /api/change-events/ingest/{sourceUID}` is source-specific and does not require a Grafana user account or session. Every format uses the same address. Provider classification order is GitHub event header, GitLab event header, Argo CD sender/body recognition, then Generic.

| Sender | Authentication |
|---|---|
| GitHub | Verify the body HMAC using the source signing credential and GitHub signature header. |
| GitLab | Verify the provider token header against the source signing credential. |
| Argo CD | Validate the source-scoped credential for the source-specific ingest URL. |
| Generic | `X-Change-Timestamp` plus HMAC over timestamp and exact request body; timestamp must be within five minutes of receipt. |

The request body is the provider's native event payload or the Generic JSON object below. Source defaults are merged first; event labels override duplicate keys. Authentication headers are not retained. Generic `delivery_id` or provider delivery IDs enable retry deduplication.

```json
{
  "delivery_id": "ci-9812",
  "kind": "deployment_start",
  "occurred_at": "2026-12-22T05:00:00Z",
  "message": "Deploy checkout 4f10a2b",
  "deployment_id": "prod-checkout-9812",
  "author": "build-bot",
  "labels": {"service": "checkout", "environment": "production"},
  "links": [{"title": "Build", "url": "https://ci.example/build/9812"}],
  "repository": {"url": "https://github.com/acme/checkout", "host": "github.com"},
  "commits": [{"sha": "4f10a2b"}]
}
```

Supported `kind` values are `deployment_start`, `deployment_finish`, `deployment_failure`, `rollback`, `configuration_change`, `feature_flag_change`, and `custom`. Enrichment is limited to the first 20 commits. Provider-specific mappings are versioned with this contract and summarized in the feature specification.

## Responses

- `202 Accepted`: authenticated, recognized, supported delivery is durably recorded for asynchronous processing. Response includes event UID and processing state only.
- `200 OK` or `204 No Content`: recognized provider delivery was valid but has an unsupported event type; acknowledged without creating an event.
- `400 Bad Request`: malformed supported payload or missing required fields.
- `401 Unauthorized`: missing/invalid credential, invalid signature, or Generic timestamp outside the allowed five-minute window.
- `404 Not Found`: unknown source UID.
- `410 Gone`: disabled source; deleted-but-recoverable sources continue to accept valid deliveries.
- `413 Payload Too Large`: request exceeds configured maximum body size.
- `429 Too Many Requests`: per-source delivery limit exceeded; includes `Retry-After`.
- `5xx`: temporary failure before durable acceptance; sender may retry.

## Limits and Security

- Default per-source rate: 600 deliveries/minute. The server administrator may configure it.
- Default source quota: 100 per organization; configured zero means unlimited.
- Generic timestamps have a five-minute acceptance window. Previous signing credentials expire exactly 24 hours after rotation.
- Source details never return secret values. Generated credentials are shown only at creation or rotation.
- Delivery detail includes exact request body, but excludes all auth headers; the copyable replay command reads the secret from an environment variable.
- Metrics use format, result, provider, and status labels only. Source UID/name, organization, service, repository, and event IDs are forbidden metric labels.

