# Contract: Rotation Delivery

Sent to the receiver a token's user configured.

```http
POST <delivery address>
Content-Type: application/json
User-Agent: ZulipAPITokenRotation/<version>
X-Zulip-Signature: sha256=<hex HMAC-SHA256 of the raw body, keyed with the signing secret>

{
  "type": "api_token.rotated",
  "delivery_id": "6f1c…",
  "sent_at": 1798300000,
  "token": {"id": 42, "name": "Dispatch dashboard", "secret": "zt_…", "expires_at": 1805000000},
  "previous_secret_valid_until": 1798386400
}
```

- A test has `"type": "api_token.test"` and `"secret": "zt_EXAMPLE_NOT_A_REAL_SECRET"`, and is otherwise handled identically.
- Any 2xx within 10 seconds is success. The body is ignored.
- `previous_secret_valid_until` is 24 hours after sending, or the token's expiry if sooner. The real limit counts from success, so it is never earlier. For a manual rotation without an overlap it equals `sent_at`.

**Receivers should** verify the signature over the raw body in constant time, reject an old `sent_at`, and treat a repeated `delivery_id` as the same delivery: retries carry the same secret. The new secret works on receipt.

## Retries

First attempt, then 1, 5, 15, 45 and 120 minutes after it. If all fail, the new secret stops working, the current one is unaffected, the token's user is told, and a new rotation is tried a day later. Using the new secret at any time during delivery counts as success.

## Destination rules

Applied to every attempt, retry, test and redirect, against the address actually contacted:

1. `https` with a certificate valid for the hostname. No credentials in the URL.
2. Every address the name resolves to is public, or the destination is in `API_TOKEN_ROTATION_ALLOWED_INTERNAL_DESTINATIONS`.
3. At most three redirects, 307 or 308 only, to the same host and port or an operator-allowed destination.

```python
# /etc/zulip/settings.py — self-hosted only
API_TOKEN_ROTATION_ALLOWED_INTERNAL_DESTINATIONS = [
    "vault.corp.example.com:8200",
    "10.20.0.0/24",
]
```
