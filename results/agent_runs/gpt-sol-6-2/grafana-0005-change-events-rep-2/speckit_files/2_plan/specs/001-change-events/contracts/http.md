# HTTP and provisioning contracts — Change Events

These are proposed Grafana routes for preview. Management and reader calls use existing Grafana auth and organization context. Resource UIDs never allow a caller to switch organizations. JSON errors use Grafana's existing response conventions. Feature-disabled routes are unavailable. Secret-bearing responses use `Cache-Control: no-store`.

## Source administration

Base path `/api/change-events/sources`.

| Method and suffix | Contract |
|---|---|
| GET | List sources visible to the caller in the current organization. Use a lifecycle filter for Recently deleted and an opaque pagination cursor. |
| POST | Create from name, setup type, default labels, optional scope links, quieting, optional write-only enrichment credentials and destination IDs. Return 201 with the public `source` object and a `setup` envelope containing `ingestUrl` and the one-time `signingSecret`. |
| GET `/{uid}` | Get configuration, lifecycle, revision and credential presence flags. |
| PUT `/{uid}` | Update mutable configuration with an expected revision. Return updated configuration. Reject a conflicting revision or name with 409. Omitted write-only secret fields retain their values. |
| POST `/{uid}/disable`, `/{uid}/enable` | Set delivery eligibility. Disable is available during recovery and returns after the pending-write barrier. |
| DELETE `/{uid}` | Move to Recently deleted and return 204. |
| POST `/{uid}/restore` | Restore within retention and return the source, preserving its enabled/disabled status. |
| POST `/{uid}/rotate` | Rotate the indicated signing or Argo credential. Return the new value once, with overlap expiry for signing rotation. |
| POST `/{uid}/test` | Authorized UI action submits a generated sample for the selected setup type through the same ingest authentication, validation, quota and journal path. Return the ingest outcome. |
| GET `/eligible-destinations` | List organizations available for selection under the caller's membership and destination authorization. Reevaluate on writes. |

Use separate source read and write RBAC actions scoped to sources. Map both fixed roles to Org Admin defaults. Require write authority for mutations and secret setup. Return 403 for missing authority and 404 for inaccessible cross-org resource lookups. Use 400 for invalid settings and 409 for quota, revision or lifecycle conflicts. The setup envelope includes the ingest URL, one-time signing secret and adapter-specific setup information. Argo setup uses its own credential-bearing URL. General list/detail reads expose metadata and credential presence only.

## Ingest

`POST /api/change-events/ingest/{sourceUid}` with a bounded UTF-8 JSON request body. Argo uses `/api/change-events/ingest/{sourceUid}/argo/{token}`. User authentication is unnecessary. Redact the Argo token from access and application logs and exclude credentials and raw bodies from metric labels. Use TLS for provider delivery.

| Detection order | Authentication | Supported mapping |
|---|---|---|
| `X-GitHub-Event` present | `X-Hub-Signature-256` HMAC-SHA256 over exact body | Deployment and in-progress deployment status to start. Success to finish. Failure/error to failed. Default-branch push to config change. Release to custom. |
| `X-Gitlab-Event` present | `X-Gitlab-Token` compared to signing secret | Deployment statuses to start/finish/failure. Default-branch push to config change. Release to custom. |
| Argo notification agent or top-level application object | Independent Argo URL bearer token | Sync running to start, succeeded/deployed to finish, failed to failure. Require application and sync revision to correlate windows. |
| Generic fallback | `X-Grafana-Change-Timestamp` as Unix seconds and `X-Grafana-Change-Signature` as `sha256=<hex>`. HMAC-SHA256 over timestamp text, a period and exact body. Maximum absolute skew 300 seconds. | JSON fields `kind`, `message`, optional `occurredAt` (RFC 3339), `deliveryId`, `deploymentId`, `labels`, `links` and `commits`. Accept the kinds in FR-007. |

Check the selected adapter only. Authenticate before acknowledging any unsupported event. Return 202 with `trackingId` for durable acceptance, including an already accepted retry. Return 204 for authenticated unsupported types, 400 for malformed supported payloads, 401 for invalid credentials, 410 for authenticated disabled sources, 413 for oversized requests and 429 with retry guidance for quota exhaustion. Unknown or purged sources return 404. Persistence failure before acknowledgement returns a retryable 503. Apply bounded parsing and size checks before persisting bodies. Rate accounting is shared across replicas and keyed by source. Use a bounded status enum for logs and metrics. Phase 1 assumes a 1 MiB request limit.

## Timeline and detail

- `GET /api/change-events/events` requires current-org annotation read rights. Accept `from` and `to` in Unix milliseconds (default to the last six hours), `service`, `environment`, `kind`, `text`, and bounded `limit` and `cursor`. Use time and stable event UID ordering. Dashboard context may narrow scope and include unlabeled service events under the coverage rule. Timeline and alert-rule service queries use exact service selection.
- `GET /api/change-events/events/{eventUid}` returns reader-safe event metadata with links and enrichment. Return 404 when the projection is outside the current org or has expired.
- `GET /api/change-events/events/{eventUid}/delivery` requires the same destination annotation access plus write authority on the source in the owning org. Return formatted original JSON and a shell-safe curl replay template with a locally provided credential placeholder. Replay signs the exact body with a fresh Generic timestamp where applicable. Use a new authenticated delivery identity for intentional replays where the adapter supports it. Otherwise replay may acknowledge the original idempotent delivery. Keep source secrets, the Argo token and recorded signature headers out of the response.
- A managed Alertmanager silence may expose an optional typed event link, derived from the organization-scoped mapping. The event endpoint applies its own read and retention rules.

## Declarative management

Use a versioned `provisioning/change-events/` YAML document with source UID, explicit org ID for server-admin provisioning, normal settings, destination IDs and secret references resolved from deployment configuration. Apply desired state idempotently by org and UID through the same validation service. Reject an invalid destination and keep the last valid state. Require explicit lifecycle operations for disable, delete and restore. An omitted source entry leaves it available. Provisioned resources expose management provenance, and the owning configuration is the authoritative settings writer.

Terraform integration uses authenticated CRUD/import by org and UID, revision-aware updates, soft delete on destroy and explicit lifecycle and rotation operations. Read supports drift detection via configuration and credential-presence markers. Supply write-only credentials through secret inputs and keep secret response fields out of resource state. Preview validation can exercise the contract using a generic HTTP Terraform resource. A native Grafana Terraform resource and its import test require coordination with the provider repository before claiming native resource support.
