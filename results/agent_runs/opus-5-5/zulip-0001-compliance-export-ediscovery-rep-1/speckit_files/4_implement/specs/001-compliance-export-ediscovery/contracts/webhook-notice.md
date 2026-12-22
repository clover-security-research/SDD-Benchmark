# Contract: Webhook Completion Notice

**Feature**: `001-compliance-export-ediscovery` | Requirements: FR-032, FR-033, FR-034, FR-035, FR-036 | Research: R14

## Request

- `POST <destination.config.url>`. The URL must use HTTPS, must pass
  `check_delivery_url`, and the request goes through Smokescreen.
- Redirects are **not** followed. A `3xx` response counts as a failure
  (`last_error_code="http_3xx"`).
- Timeout: 10 seconds to connect and 30 seconds total.
- Headers:
  - `Content-Type: application/json`
  - `User-Agent: ZulipComplianceWebhook/<ZULIP_VERSION>`
  - `X-Zulip-Compliance-Event: export.completed`
  - `X-Zulip-Compliance-Delivery: <delivery_id>`. This stays the same
    across retries, so the receiver can drop duplicates.
  - `X-Zulip-Compliance-Signature: t=<unix_seconds>,v1=<hex>`

## Signature

```
v1 = HMAC_SHA256(key=signing_secret_utf8, msg=f"{t}.{raw_request_body}").hexdigest()
```

Receivers should:
1. Recompute `v1` and compare it in constant time.
2. Reject the request if `|now - t| > 300` seconds (replay window).
3. Deduplicate on `X-Zulip-Compliance-Delivery`.

The `signing_secret` is generated on the server (32 random bytes,
base64url) and is shown once when the destination is created or its
secret is rotated.

## Body

```json
{
  "event": "export.completed",
  "realm": {"url": "https://org.example.com", "realm_id": 5},
  "export": {
    "id": 42,
    "matter_id": "LIT-2027-014",
    "status": "completed_with_exceptions",
    "snapshot_time": 1795000005,
    "date_completed": 1795003600,
    "expires_at": 1797595600,
    "manifest_summary": {"message_count": 51234, "deleted_message_count": 17,
                         "attachment_count": 803, "conversation_count": 64,
                         "exception_count": 2},
    "bundle_sha256": "…",
    "bundle_size_bytes": 123456789
  },
  "retrieve": {
    "method": "POST",
    "url": "https://org.example.com/api/v1/compliance/exports/42/download_url",
    "authentication": "compliance_credential"
  }
}
```

The body **never** contains a bundle URL that works without
authentication, any part of a download token, message content, custodian
names or emails, or any secret (Deviation 4, FR-035). Custodian IDs are
left out too, so receivers that log request bodies learn as little as
possible.

## Success, retry, and failure

| Receiver response | Result |
|---|---|
| `2xx` | Delivery `SUCCEEDED`, audit `DELIVERY_SUCCEEDED`. |
| `3xx`, `408`, `429`, `5xx`, timeout, connection or TLS error | Retried with exponential backoff (1m to 1h cap, with jitter) until 24 hours after the first attempt, then `FAILED` (audit `DELIVERY_FAILED`). |
| Other `4xx` | Retried in the same way. A misconfiguration on the receiver's side can be fixed within the window. |
| Address not allowed when the retry runs | `FAILED` immediately, `last_error_code="disallowed_address"`. |

The response body is never stored or logged.
