# Contract: Rotation Delivery (outbound from the Zulip server)

Sent by `zerver/lib/api_token_delivery.py` to a token's `rotation_destination_url` on each automatic rotation, on retry, and for "Send test delivery".

## Transport

- `POST`, `Content-Type: application/json`, `https` only; timeout 10 s per attempt.
- Sent through `OutgoingSession` (Smokescreen). Redirects: up to 3, each hop re-checked for `https` and sent via the same proxy; destinations on non-public addresses succeed only if the operator's Smokescreen ACL allows them (research R6).
- Any 2xx is success. Other status, timeout, TLS error or proxy denial is a failure and is recorded as `delivery_failed` activity (status code and ≤ 1 KiB response excerpt).

## Headers

| Header | Value |
|---|---|
| `X-Zulip-Signature` | `t=<unix timestamp>,v1=<hex HMAC-SHA256(signing_secret, "<t>." + raw_body)>` |
| `X-Zulip-Delivery-Type` | `rotation` or `test` |
| `User-Agent` | `ZulipAPITokenRotation/1` (no instance or user details) |

Receivers should reject timestamps older than 5 minutes.

## Body

```json
{
  "token_id": 12,
  "name": "Reporting tool",
  "secret": "zat_<40 alphanumerics>",
  "expires_at": 1798000000,
  "previous_secret_valid_until": 1797086400,
  "realm_url": "https://org.example.com"
}
```

Test deliveries use the same shape with a clearly fake `secret` (`zat_` followed by 40 `0` characters) and `"test": true`; they never expose the real secret (FR-031 "identical behaviour" refers to transport and signing, not payload secrets).

## Retry and failure

Attempts at T+0, +5, +15, +30, +60 minutes (5 attempts, ≈ 1 h 50 min). The new secret is already valid when the first attempt is made, and the previous secret remains valid 24 hours regardless of delivery outcome. After the fifth failure the token's user receives a DM from the notification bot. The plaintext new secret is retained encrypted only until delivery succeeds or retries are exhausted.

## Signing secret

Generated when rotation with a destination is first saved (or reset on request), shown once in the UI, stored server-side for HMAC computation.
