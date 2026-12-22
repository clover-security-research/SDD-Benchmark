# Contract: Rotation delivery (outgoing HTTP)

**Feature**: `001-api-tokens-connected-apps` | Requirements FR-031–FR-037 | Research R8, R9

Zulip sends this request to a token's `rotation_destination` after each automatic or manual rotation, and a marked sample for **Send test delivery**.

## Transport

- Method `POST`, `Content-Type: application/json`, sent via `zerver/lib/outgoing_http.py::OutgoingSession(role="api_token_rotation", timeout=10)`.
- `https` only; redirects are **not** followed (`allow_redirects=False`); any 3xx is a failure with result `redirect_not_followed`.
- Before every attempt the host is resolved and each address must be globally routable unless covered by the operator allow-list (`[http_proxy] allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf`); otherwise result `not_allowed` and no connection is made. In production the Smokescreen proxy enforces the same policy at connect time.
- Success = any 2xx. The response body is never stored or shown.

## Headers

```http
User-Agent: ZulipApiTokenRotation/<ZULIP_VERSION>
X-Zulip-Event: api_token.rotated            # or api_token.test
X-Zulip-Delivery: <delivery id>
X-Zulip-Timestamp: <unix seconds>
X-Zulip-Signature: sha256=<hex HMAC-SHA256(rotation_signing_secret, "<timestamp>." + raw_body)>
```

Receivers should verify the signature with a constant-time compare and reject timestamps older than 5 minutes.

## Body: rotation

```json
{
  "event": "api_token.rotated",
  "realm_url": "https://example.zulipchat.com",
  "token_id": 42,
  "token_name": "CI bot",
  "email": "ci-bot@example.zulipchat.com",
  "secret": "zt_…",
  "expires_at": "2027-06-30T00:00:00Z",
  "previous_secret_valid_until": "2026-12-13T09:00:00Z",
  "rotated_at": "2026-12-12T09:00:00Z"
}
```

`expires_at` is `null` for tokens without expiry.

## Body: test delivery

```json
{
  "event": "api_token.test",
  "test": true,
  "realm_url": "https://example.zulipchat.com",
  "token_id": 42,
  "token_name": "CI bot",
  "secret": "zt_TEST_NOT_A_REAL_SECRET",
  "expires_at": null,
  "previous_secret_valid_until": null,
  "rotated_at": "2026-12-12T09:00:00Z"
}
```

Signed exactly like a real delivery so receivers can test verification. Contains no real secret (FR-036).

## Retry schedule (FR-035)

| Attempt | Delay after previous |
|---|---|
| 1 | immediately (next `process_api_tokens` run) |
| 2 | 5 min |
| 3 | 10 min |
| 4 | 20 min |
| 5 | 40 min |
| 6 | 45 min |

After attempt 6 fails: the delivery row is deleted, `DELIVERY_FAILED` is recorded in the token's Activity, and the token's user receives a Notification Bot DM. The new secret stays valid. A newer rotation supersedes any pending older delivery.
