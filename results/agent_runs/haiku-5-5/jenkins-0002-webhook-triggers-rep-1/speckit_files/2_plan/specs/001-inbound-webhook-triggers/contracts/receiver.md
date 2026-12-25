# Contract: Inbound Delivery Endpoint

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This is the interface that external senders (GitHub, GitLab, Bitbucket Cloud, internal tools) use. Jenkins implements it in `jenkins.webhook.WebhookReceiver` and `WebhookEndpoint` (plan.md, Source Code).

## Endpoint

```text
POST https://<jenkins>/webhook/<webhook-id>/
```

- `<webhook-id>`: the 32-hex-character identifier shown on the webhook's page.
- No Jenkins login and no crumb are required. Authentication is the signature in the headers below.
- Request body: JSON (`Content-Type: application/json`), or form-encoded with a single field `payload=<JSON>` (GitHub's "application/x-www-form-urlencoded" delivery format).
- Query string: optional build parameters, applied to every delivery to this webhook (FR-017). A query parameter named the same as a mapped parameter wins over the mapping.
- Body limit: 5 MB. Larger bodies are refused (see responses).

## Authentication per preset (FR-013)

| Preset | Header carrying proof | Proof | Event header (FR-014) | Delivery id header (FR-018) |
|--------|-----------------------|-------|------------------------|------------------------------|
| GitHub | `X-Hub-Signature-256` | `sha256=` + hex HMAC-SHA256 of the body with the secret | `X-GitHub-Event` | `X-GitHub-Delivery` |
| GitLab | `X-Gitlab-Token` | the secret itself (compared in constant time) | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Bitbucket Cloud | `X-Hub-Signature` | `sha256=` + hex HMAC-SHA256 of the body | `X-Event-Key` | `X-Request-UUID` |
| Generic | `X-Jenkins-Signature` | `sha256=` + hex HMAC-SHA256 of the body | body field `event` (default `trigger`) | `X-Jenkins-Delivery` |

- If the provider sends no delivery id header, Jenkins generates one (UUID). Such deliveries are never matched as duplicates (FR-018, US8-3).
- The HMAC is computed over the raw body bytes exactly as received, before any decoding.
- The signature is not computed over the query string (spec Assumptions; risk R-3 in research.md).

## Responses

| Status | When | Body | Recorded | Starts builds |
|--------|------|------|----------|---------------|
| `202 Accepted` | Accepted for processing (FR-015); also for `disabled` (FR-019) and `duplicate` (FR-030) | `{"deliveryId": "<id>", "outcome": "accepted" \| "disabled" \| "duplicate"}` | `accepted` (later `triggered`, `filtered`, `failed`), `disabled`, `duplicate` | Only for `accepted` |
| `403 Forbidden` | Missing or wrong signature/token (FR-021) | `{"error": "signature"}` | `rejected` with source address and headers | No |
| `404 Not Found` | Unknown webhook id, or feature disabled system-wide (D-17) | none | Nothing (FR-020) | No |
| `413 Payload Too Large` | Body over 5 MB (research.md D-11) | `{"error": "body-too-large"}` | `rejected` ("body too large"), no signature check | No |
| `415 Unsupported Media Type` | Body is neither JSON nor form-encoded `payload=` JSON (edge case) | `{"error": "unsupported-format"}` | `rejected` with reason | No |
| `503 Service Unavailable` | Processing queue full (edge case) | `{"deliveryId": "<id>", "error": "queue-full"}` plus `Retry-After: 30` | `dropped` | No |
| `405 Method Not Allowed` | Non-POST request | — | Nothing | No |

Notes:

- The `202` body for `accepted` is returned after the delivery is persisted and before processing starts (FR-015).
- The acknowledgement target is 200 ms at p99 with 50 deliveries/s (FR-016). Only signature check, dedupe lookup, persistence and enqueue run before the response.
- A `403` or `413` is sent without indicating whether the webhook is enabled.

## Processing outcomes (after `202`)

These are visible in the Deliveries tab and the JSON API, not in the HTTP response:

| Outcome | Condition | Reason text (example) |
|---------|-----------|-----------------------|
| `filtered` | Event not in the webhook's event list (FR-023) | `filtered: event "ping" is not in the webhook's event list` |
| `filtered` | Reference does not match the glob (FR-024) | `filtered: ref "refs/heads/feature/x" does not match "refs/heads/main"` |
| `triggered` | At least one job started (FR-027) | `triggered: 2 builds started` |
| `failed` | Nothing started and at least one job failed (FR-028/FR-029) | `failed: owner cannot build this job` |
| `triggered` with failures | Some jobs started, others failed (FR-028) | Failures listed under the delivery |

## Example request (GitHub-preset webhook)

```text
POST /webhook/3f9c0a1e7b2d4c58a1e0f2d3c4b5a697/ HTTP/1.1
Host: jenkins.example.com
Content-Type: application/json
X-GitHub-Event: push
X-GitHub-Delivery: 72d3162e-cc78-11e3-81ab-4c9367dc0958
X-Hub-Signature-256: sha256=<hex HMAC-SHA256 of the body with the webhook secret>

{"ref":"refs/heads/main","head_commit":{"id":"0123456789abcdef0123456789abcdef01234567"}, ...}
```

Expected (with default GitHub mappings `BRANCH ← $.ref`, `GIT_SHA ← $.head_commit.id`):

```text
HTTP/1.1 202 Accepted
Content-Type: application/json

{"deliveryId":"72d3162e-cc78-11e3-81ab-4c9367dc0958","outcome":"accepted"}
```

## Compatibility

- The deprecated remote-trigger URL (`/job/<name>/build?token=…`) is unchanged (FR-045, US10-3). A converted Generic webhook accepts the same secret as the signature; the sender changes only the path.
