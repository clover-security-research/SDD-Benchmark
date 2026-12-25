# Contract: Rotation Hook

## Request

`POST` to the hook address with `Content-Type: application/json`.

```json
{
  "token_id": 12,
  "name": "Fleet Dashboard",
  "token": "zt_…",
  "expires_at": 1814313600,
  "previous_valid_until": 1798243200
}
```

Times are UNIX timestamps in seconds.

| Header | Value |
|---|---|
| `X-Zulip-Signature` | `sha256=` and the hexadecimal HMAC-SHA256 of the raw body, keyed with the signing secret |

Receivers must check the signature over the raw bytes with a constant-time comparison before trusting the contents. They must also accept the same delivery more than once, because a response can be lost after it was processed.

## Outcome

| Result | Meaning |
|---|---|
| Any 2xx | Delivered; the stored copy of the secret is erased |
| Permitted redirect | Followed, with the method and body kept |
| Anything else, or no answer in 10 seconds | Failed; retried after 2, 5, 15, 35 and 60 minutes |

The old secret works for 24 hours from the start of the rotation, or until the token expires if sooner. Failed attempts do not extend it.

After the last failure, the new secret is erased, and the token's user is told when the old secret stops working and to rotate the token manually.

## Destination rules

- `https` only, with a valid certificate.
- Requests go through the outgoing proxy, which refuses private addresses unless the server operator allows them with `allow_addresses` or `allow_ranges`.
- At most three redirects, all to `https`. Another host must be in the server setting `API_TOKEN_ROTATION_REDIRECT_HOSTS`.
- In production, nothing is sent if the operator has disabled the proxy.

## Test delivery

Same rules and signature. The body also has `"test": true`, and `token` is `zt_` followed by forty zeros. Nothing rotates and nothing is retried.
