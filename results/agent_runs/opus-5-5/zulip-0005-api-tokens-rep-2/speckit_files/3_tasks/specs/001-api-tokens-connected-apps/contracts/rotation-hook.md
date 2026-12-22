# Contract: Rotation Hook Delivery

**Feature**: `001-api-tokens-connected-apps` | Implements FR-033 – FR-038,
User Story 6. Design rationale: [research.md](../research.md) R9.

## Request sent by Zulip

```http
POST <rotation_hook_url>
Content-Type: application/json
User-Agent: ZulipApiTokenRotation/<ZULIP_VERSION>
X-Zulip-Signature: sha256=<hex HMAC-SHA256(signing_secret, raw request body)>
X-Zulip-Delivery-Id: <uuid4>

{
  "token_id": 17,
  "name": "Brightwater deploy bot",
  "token": "zt_<40 base62>",
  "expires_at": 1768122000,
  "previous_valid_until": 1765616400,
  "test": false
}
```

- `test: true` and `token: "zt_test_" + random` for **Send test delivery**.
- Sent through `OutgoingSession(role="api_token_rotation_hook", timeout=10)`
  (Smokescreen in production), `allow_redirects=False`.
- Receivers verify the signature with a constant-time comparison of the
  hex digest over the exact body bytes.

## Success / failure

| Outcome | Condition | Effect |
|---|---|---|
| Delivered | HTTP 2xx | Rotation committed; `hook_delivered` event; failures counter reset |
| Failed | non-2xx (incl. 3xx), timeout >10 s, connection error | No rotation; retry scheduled |
| Destination not allowed | Smokescreen refuses (HTTP 407/403 from proxy with deny header) | Treated as failure; reported as `destination_not_allowed` |

Retries (scheduled rotations only): after 5, 15, 30, 30 and 40 minutes
(5 retries, ≈2 hours). After the 5th failure: `hook_failed` event,
Notification Bot DM to the token's user, `next_rotation_at` set to the next
regular interval. The token keeps working on its current secret.

Only `delivered`, `status_code` and the error category are ever stored or
shown — never response bodies or headers (FR-037).

## Overlap semantics

- On commit: `previous_secret_hash ← secret_hash`,
  `previous_secret_valid_until ← now + 24h` (or `now` when
  `revoke_previous_immediately`), `secret_hash ← sha256(new)`.
- A further rotation inside the overlap drops the oldest secret.
- `expires_at` is never changed by rotation; no rotation is scheduled after
  `expires_at - interval` would pass expiry.
