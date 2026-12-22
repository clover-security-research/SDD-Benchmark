# Contract: Outbound token delivery

This is what Nextcloud sends to an integration's delivery URL. Integrators build against this contract.

## Request

```http
POST <delivery_url>
Content-Type: application/json
User-Agent: Nextcloud Server Crawler
X-Nextcloud-Service-Account: warehouse-scanners
X-Nextcloud-Delivery-Kind: rotation            # or "test"
X-Nextcloud-Delivery-Id: 1842                  # sa_delivery_log.id, unique per attempt

{"token_id": 41, "token": "<72-character secret>", "expires_at": 1797465600}
```

- `token_id` is the logical token id (`sa_tokens.id`). It stays the same across rotations.
- `expires_at` is a Unix timestamp. Rotation never changes it.
- **Test delivery** sends `{"token_id": 0, "token": "test-delivery-no-secret", "expires_at": 0}` with `X-Nextcloud-Delivery-Kind: test`. It never contains a real secret (FR-023).

## Transport rules

| Rule | Value |
|---|---|
| Scheme | `https`; `http` only when the admin enables plain HTTP |
| Destination | A public address that passes `IRemoteHostValidator`, or a host or range on the admin delivery allowlist |
| Re-check | When the URL is saved, before every send, and for every redirect hop |
| Redirects | Followed only to the same scheme, host and port, at most 3. Any other redirect fails with `redirect to other origin`. |
| Timeout | 10 s in total |
| Success | Any `2xx` |
| Stored response | The first 4096 bytes of the body |
| Retries | Backoff of 1, 5, 15, 30 and 60 minutes, then hourly, for up to 24 h after rotation |

## Secret validity during delivery

```text
t0 rotation: new secret valid, old secret valid
2xx at t1 (≤ t0+24h): old secret invalid from t1
no 2xx by t0+24h: old secret invalid; managers notified; Activity "delivery failed for 24 h"
revoke at any time: both invalid, pending delivery dropped
```
