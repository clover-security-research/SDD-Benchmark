# Contract: Ingest endpoint

**Feature**: `001-change-events` | **Spec**: FR-008 to FR-018, FR-047, FR-049 | **Data**: [data-model.md](../data-model.md) §2

This is the public interface that CI/CD tools call. It is the only interface that accepts requests without a Grafana identity.

## Endpoint

```text
POST /api/change-events/ingest/{sourceName}
POST /api/change-events/ingest/{sourceName}/{routeToken}     (argocd sources only)
```

- `sourceName` is the source's UID (`metadata.name`).
- `routeToken` is the Argo CD route token (research R3). It is returned in the source's `status.ingestPath`.
- The route is registered only when the `changeEvents` feature toggle is on. Otherwise the server answers `404`.

## Request

| Part | Rules |
|---|---|
| Body | Raw bytes, `Content-Type` as sent by the tool. Limit 1 MiB (`413` above it). Read in full before authentication so the signature is computed over the exact bytes. |
| Format | Recognised from the request in this order (FR-009): `X-GitHub-Event` header → GitHub; `X-Gitlab-Event` header → GitLab; Argo CD `User-Agent` or a top-level `application` object in the body → Argo CD; otherwise Generic. |
| Authentication | Per format (table below). |

### Authentication by format

| Format | Credential | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 of the raw body with the signing secret. Constant-time compare. Previous secret accepted during its 24 h overlap. |
| GitLab | `X-Gitlab-Token: <secret>` | Constant-time compare with the signing secret. Previous secret accepted during overlap. |
| Generic | `X-Change-Timestamp: <unix seconds>` and `X-Change-Signature: sha256=<hex>` | HMAC-SHA256 over `<timestamp> + "." + <raw body>` with the signing secret. Timestamp must be within 5 minutes of server time (FR-015). |
| Argo CD | None; the route token in the path | The route token must match the current token or the previous token within its 24 h overlap. |

Generic example (the signed string is the timestamp, a dot, then the raw body):

```text
POST /api/change-events/ingest/payments-prod HTTP/1.1
Content-Type: application/json
X-Change-Timestamp: 1798060800
X-Change-Signature: sha256=<hex of HMAC-SHA256(secret, "1798060800." + body)>

{"kind":"deploy.started","time":"2026-12-24T15:00:00Z","message":"payments 1.4.2","deploymentId":"run-981","labels":{"service":"payments-api","env":"prod"}}
```

## Responses

| Status | When | Body | Side effects |
|---|---|---|---|
| `202 Accepted` | Valid delivery of a recognised, supported event, or an unsupported event of a recognised format (FR-010, FR-011) | Empty | Delivery row written (`pending`, or final result for unsupported). A change event is created later by the worker for supported events. |
| `202 Accepted` | Recognised format, unsupported event (for example a GitHub `star`) | Empty | Delivery row with `dropped_unsupported`. No change event. |
| `400 Bad Request` | Generic-format body that does not match the Generic shape, or malformed JSON | `{"message": "<reason>"}` | Delivery row with `rejected` and the reason, visible to source admins (edge case). |
| `401 Unauthorized` | Signature, token, route token or timestamp check fails (FR-012) | `{"message": "unauthenticated"}` (no detail leaked to the caller) | Delivery row with `rejected` and the specific `auth_result`, visible to admins. No change event. |
| `404 Not Found` | Unknown source name, or a source that has been purged (edge case) | `{"message": "not found"}` | Nothing written. |
| `410 Gone` | Source is disabled (FR-047) | `{"message": "source disabled"}` | Nothing written. No change event or silence. |
| `413 Payload Too Large` | Body above 1 MiB | `{"message": "payload too large"}` | Nothing written. |
| `429 Too Many Requests` | Per-source rate limit exceeded (FR-018). Includes `Retry-After` in seconds. | `{"message": "rate limited"}` | Nothing written. Other sources unaffected. |
| `503 Service Unavailable` | Storage unavailable while writing the delivery row | `{"message": "try again"}` | Nothing written. The tool may retry. |

A delivery to a source in **Recently deleted** is accepted and processed (`202`), so a restored source has no gap (FR-049). This is the one case where a deleted source still accepts writes; see the spec's Assumptions.

## Guarantees

- A `202` means the delivery is stored and will be processed. It does not mean the change is visible yet; visibility follows within seconds (SC-002).
- Target p99 time to `202` is 150 ms under 50 deliveries per second per instance (SC-003). Enrichment is never awaited on this path.
- Authentication failures and unsupported events never produce a change event or a silence.
- Secrets and route tokens are never written to logs, metrics labels or stored delivery headers.

## Logging and metrics

- One operational log line per delivery with source name, format and result (FR-059). The log does not include the body, headers with credentials or the route token.
- Counter `grafana_change_events_deliveries_total` labelled by `format` and `result` (bounded values only). No source label (FR-060).
- Histogram `grafana_change_events_worker_lag_seconds` (time from receive to processed).
- Counter `grafana_change_events_enrichment_requests_total` labelled by `provider` and `status`.
- Gauge `grafana_change_events_open_deployment_windows`.

Metric names and registration follow `contribute/backend/instrumentation.md`. The full name is written in the code, not split across namespace and subsystem.
