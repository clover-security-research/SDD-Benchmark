# Contract: Rotation Hook Delivery

**Feature**: [../spec.md](../spec.md) (FR-052 – FR-057) | **Research**: [../research.md](../research.md) (R3, R7, R8)

What a rotation hook destination receives, and what Zulip will and will not
contact.

## Request

```http
POST <rotation_hook_url>
Content-Type: application/json
User-Agent: ZulipRotationHook/<zulip version>
X-Zulip-Delivery-Id: <unique id per attempt>
X-Zulip-Timestamp: <unix seconds>
X-Zulip-Signature: v1=<hex HMAC-SHA256>
```

```json
{
  "type": "api_token_rotated",
  "api_token_id": 41,
  "name": "CI bot — builds",
  "secret": "zt_…",
  "expires_at": 1814313600,
  "previous_secret_valid_until": 1798416000,
  "realm_url": "https://example.zulipchat.com",
  "email": "ci-bot@example.zulipchat.com"
}
```

A test delivery has `"type": "test"` and `"secret": "zt_TEST_DELIVERY_NOT_A_REAL_SECRET"`,
and is signed the same way.

## Signature

`HMAC-SHA256(signing_secret, "<X-Zulip-Timestamp>.<raw request body>")`,
hex-encoded, prefixed `v1=`. Destinations should compare in constant time and
reject timestamps more than five minutes old. The signing secret is per
token, shown once when the hook is set, or delivered once with the token when
the hook came from a connection request.

## Outcome

- Any `2xx` response: delivered. For automatic rotations the new secret
  becomes current at that moment and the previous one remains valid for
  24 hours.
- Anything else: failed. The response body is not stored. For automatic
  rotations the new secret is discarded and the current secret keeps
  working.
- A destination that stored a secret from an attempt Zulip saw as timed out
  may use it; first use confirms it.

## Retries

After a failed first attempt: retries after 2, 5, 15, 30 and 60 minutes. Each
retry carries a freshly generated secret and a new delivery id. After the
fifth failed retry the token's user receives a Notification Bot direct
message; automatic rotation stays on and is attempted again at the next
interval.

## Manual rotation

When a person rotates a token by hand and a hook is set, the secret shown to
them is also posted to the hook once, within that request. It is not retried
(Zulip does not keep the secret to retry with); a failure is shown to the
person, who already holds the new secret, and is recorded in the token's
activity.

## Destinations

Checked when the URL is saved, when it is submitted in a connection request,
and at every delivery and every redirect hop:

- scheme `https`;
- not the Zulip server or any of its organization hosts.

Checked against the address actually contacted, at connect time:

- public addresses are allowed;
- loopback, link-local, cloud metadata and private-network addresses are
  refused unless the server operator has listed them in
  `allow_addresses`/`allow_ranges` under `[http_proxy]` in
  `/etc/zulip/zulip.conf`.

Redirects: at most 3, each hop checked as above before anything is sent to
it. A refused destination is reported only as "destination not allowed".

Timeout: 10 seconds per attempt.
