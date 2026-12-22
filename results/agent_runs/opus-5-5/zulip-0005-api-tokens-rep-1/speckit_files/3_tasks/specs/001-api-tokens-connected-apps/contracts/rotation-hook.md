# Contract: Rotation hook delivery

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [../plan.md](../plan.md)

This is an outgoing HTTP contract from Zulip to a customer-operated endpoint
(FR-032 – FR-035). Secret stores implement it, so it is a stable public interface.

## Request

```http
POST <rotation_hook_url>            (https only)
Content-Type: application/json
User-Agent: ZulipApiTokenRotation/<ZULIP_VERSION>
X-Zulip-Event-Id: <delivery id>
X-Zulip-Timestamp: <UNIX seconds>
X-Zulip-Signature: sha256=<hex>
```

```json
{
  "event_id": 4211,
  "event_type": "api_token.rotated",
  "test": false,
  "realm_url": "https://example.zulipchat.com",
  "token_id": 17,
  "token_name": "CI deploy bot",
  "email": "ci-bot@example.zulipchat.com",
  "secret": "zt_…40 base62…",
  "expires_at": 1768128000,
  "previous_secret_valid_until": 1765622400
}
```

- **Signature**: `hex(HMAC_SHA256(key=rotation_signing_secret, msg=f"{timestamp}.{raw_body}"))`.
  Receivers should compare in constant time and reject timestamps more than
  5 minutes old. The signing secret is shown once when rotation with a hook is
  enabled or the hook URL changes.
- **Retries**: a delivery can be retried, and **each attempt carries a different
  `secret`**. The latest successfully received secret is the valid one, and
  receivers must store the most recent value. `event_id` stays the same across
  the retries of one rotation.
- **Test deliveries** (`test: true`) contain `"secret": "zt_TEST000…"`, which is
  not a valid token.

## Expected response

- Any `2xx` means delivered.
- Anything else, a timeout (10 s), a connection refused by the outgoing proxy, or
  a redirect to another host or to a non-https URL means failed.
- Redirects: up to 3, and only to the same host over `https`. Each hop goes
  through the outgoing proxy again.
- The response body is ignored and never shown to users.

## Retry schedule

One initial attempt, then 5 retries at +5, +15, +30, +60 and +120 minutes after
the rotation, subject to the 5-minute cron cadence. After the final failure, the
token's user receives a Notification Bot DM. The previous secret remains valid
until `previous_secret_valid_until` (rotation + 24 h).

## Network policy

All deliveries go through `zerver/lib/outgoing_http.py:OutgoingSession`, which
uses Smokescreen in production. Private, loopback, link-local and cloud-metadata
destinations are refused unless the server operator lists them in `zulip.conf`
`[http_proxy] allow_ranges` / `allow_addresses`.
