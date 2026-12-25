# Contract: Rotation Hook

Zulip sends this request to the address the token's user configured.

```http
POST /zulip HTTP/1.1
Host: secrets.example.com
Content-Type: application/json
X-Zulip-Signature: sha256=<hex HMAC-SHA256 of the raw request body, keyed with the signing secret>

{"token_id": 42, "name": "Fleet Dashboard", "token": "zt_…", "expires_at": 1830297600, "previous_valid_until": 1800835200}
```

| Field | Notes |
|---|---|
| `token` | The new secret. Usable from the moment of the first delivery attempt |
| `expires_at` | Unchanged by rotation |
| `previous_valid_until` | 24 hours after the new secret was generated, or the token's expiry if sooner |

**Test deliveries** go through the same code with `"test": true`, and `"token"` set to `"test-delivery-not-a-token"`, which can't be mistaken for or used as a secret.

## What the receiver must do

1. Check the signature against the raw body, using a constant-time comparison.
2. Store the secret.
3. Answer with any `2xx`, once and only once the secret is stored.

Every retry of a rotation has an identical body, so storing it twice is harmless. If all attempts fail, the new secret stops working and the old one continues.

## What Zulip does

| Case | Result |
|---|---|
| `2xx` | Delivered |
| `307`/`308` to the same host over `https`, or to a host in `API_TOKEN_HOOK_REDIRECT_HOSTS` | Followed, up to 3 times; the signature is unchanged |
| Any other redirect | Failed |
| Any other status, TLS error, or 10 seconds in total | Failed |
| Address refused by the outgoing proxy | Failed; nothing is connected to |

Retries come 2, 8, 20, 50 and 120 minutes after the first attempt.

**Accepted addresses**: `https` only, no user name or password, no fragment, at most 2,000 characters. Redirect targets follow the same rules.

The signing secret is `zts_` followed by 40 random letters and digits. It is shown when rotation is turned on or returned with the claimed token, and is replaced when the address changes.
