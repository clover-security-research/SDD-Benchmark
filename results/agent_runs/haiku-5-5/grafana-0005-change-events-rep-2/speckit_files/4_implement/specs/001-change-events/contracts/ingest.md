# Contract: Delivery Ingest

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Public endpoints that tools call. They take no Grafana user and no API key (FR-017). Authentication is the per-format mechanism only (FR-014, FR-015). They are registered outside the authenticated middleware group in `pkg/api/`.

## Endpoints

| Method | Path | Used by | Authentication |
|---|---|---|---|
| `POST` | `/api/change-events/v1/ingest/{sourceUID}` | GitHub, GitLab, Generic | Format's signature or token (below) |
| `POST` | `/api/change-events/v1/argocd/{credential}` | Argo CD | The credential in the path (FR-015) |

Both are only registered when the `changeEvents` toggle is on. When it is off, both return `404 Not Found` (spec Assumptions).

### Routing rules

- A delivery to `/ingest/{sourceUID}` whose format is Argo CD is rejected with `401`. Argo CD must use the credential URL.
- A delivery to `/argocd/{credential}` whose format is not Argo CD is rejected with `400` and the message `format not accepted at this URL`.
- The Argo CD credential is never logged. Logs record the resolved source UID.

## Request

- Body: the tool's native payload, as received. Maximum 5 MiB. Larger bodies return `413`.
- `Content-Type`: `application/json` for all formats. Other content types are rejected with `415`.

### Format detection (FR-005)

Evaluated in order:

1. `X-GitHub-Event` header present: **GitHub**
2. `X-Gitlab-Event` header present: **GitLab**
3. `User-Agent` starts with `argocd-notifications`, or the body is a JSON object with a top-level `app` object: **Argo CD**
4. Anything else: **Generic**

### Authentication per format

| Format | Required header | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 over the raw body with the source's `signing_current` or `signing_previous` secret (if not expired). Constant-time comparison. |
| GitLab | `X-Gitlab-Token: <secret>` | Constant-time comparison with `signing_current` or `signing_previous`. |
| Generic | `X-Change-Events-Timestamp: <unix seconds>` and `X-Change-Events-Signature: v1=<hex>` | HMAC-SHA256 over `<timestamp> + "." + <raw body>` with the secret. Timestamp must be within ±5 minutes of receipt. |
| Argo CD | none | The path credential is the authentication. |

A missing or invalid credential returns `401` and creates nothing (FR-016). The `WWW-Authenticate` header is not set, so tools do not retry with a different scheme.

## Responses

| Status | When | Body | Stored? |
|---|---|---|---|
| `202 Accepted` | Accepted and queued, including recognised formats with unmapped event types (FR-006) | `{"status":"accepted"}` | Yes for mapped events; no for unmapped events |
| `400 Bad Request` | Body invalid for detected format, unknown `kind`, label validation failure, URL and format mismatch | `{"message":"..."}` | No (logged) |
| `401 Unauthorized` | Missing or invalid credential, or Generic timestamp outside the window | `{"message":"..."}` | No |
| `404 Not Found` | Unknown source UID, unknown credential, or toggle off | `{"message":"..."}` | No |
| `410 Gone` | Source is disabled (FR-026) | `{"message":"source is disabled"}` | No |
| `413 Payload Too Large` | Body over 5 MiB | `{"message":"..."}` | No |
| `415 Unsupported Media Type` | Content type is not JSON | `{"message":"..."}` | No |
| `429 Too Many Requests` | Per-source rate limit exceeded (FR-038), with `Retry-After` | `{"message":"..."}` | No (counted) |
| `503 Service Unavailable` | Ingest queue full, with `Retry-After` | `{"message":"..."}` | No (counted) |

A source in `deleted` state is treated as active for ingest (FR-028). Its deliveries are accepted, and the event is visible after restore.

**Timing**: `202` is returned after authentication, parsing and enqueueing. It does not wait for the write, enrichment or deploy window (FR-036). The target is 150 ms at p99.

## Labels (FR-008, FR-009)

- Effective labels are the source's `default_labels` overlaid with the delivery's labels. The delivery's value wins on key conflict.
- Event with no `service` label applies to every service covered by its source (FR-009). The Changes query handles this (research.md, decision 3).
- At most 20 effective labels. Over the limit, the delivery is rejected with `400`.

## Event kinds (FR-007)

Stored kinds: `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`. Mapping per tool is in [data-model.md](../data-model.md#event-mapping-proposed-for-review).

## Test delivery (US1, Acceptance Scenario 2)

"Send test event" on the setup screen calls the same ingest path internally with a synthetic delivery signed by the source's current secret (Generic format, `kind=custom`, label `test=true`). It goes through authentication, rate limiting and the queue like any other delivery. It is not a shortcut around the pipeline.

## Logging and metrics (FR-039, FR-040)

- One info log line per delivery: source UID, format, result. Never the body, headers, signature, secret or Argo CD path.
- Metrics: deliveries by `format` and `result`; queue depth; worker lag; enrichment requests by `provider` and `status`; open deploy windows. No source UID in labels.

## Compatibility

- The format detection order and header names are fixed by this contract. Changing them is a breaking change for every configured tool.
- The Generic header names are new. They are documented in the setup screen and in the docs, not only here.
