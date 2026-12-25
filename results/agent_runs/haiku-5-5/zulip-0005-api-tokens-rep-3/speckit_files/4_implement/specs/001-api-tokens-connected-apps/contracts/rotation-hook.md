# Contract: Rotation hook delivery

**Feature**: `001-api-tokens-connected-apps` | **Applies to**: FR-039 to FR-045, User Story 5

Zulip sends this request to a token's rotation hook when the token rotates. Test
deliveries (FR-044) send the same request with `"test": true` and do not change
the token (FR-045).

## Request

`POST <rotation_hook_url>`

Headers:

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `X-Zulip-Timestamp` | Unix time in seconds when the request was signed. |
| `X-Zulip-Signature` | `sha256=` followed by the hex HMAC-SHA256 of `<timestamp>.<raw body>`, keyed with the token's signing secret (FR-041). |

Body:

```json
{
  "token_id": 123,
  "name": "Fleet dashboard",
  "secret": "zt_<40 alphanumeric characters>",
  "expires_at": "<ISO 8601 or null>",
  "previous_secret_valid_until": "<ISO 8601, 24 hours after rotation>",
  "test": false
}
```

Fields are the set required by FR-041: identifier, name, new secret, new expiry,
and the time the previous secret stops working. `test` is added so a receiver can
tell a test delivery apart from a real one.

## Verification (for the receiver)

1. Reject the request if `X-Zulip-Timestamp` is more than five minutes from the
   receiver's clock (this bounds replay).
2. Compute `HMAC-SHA256(signing_secret, timestamp + "." + raw_body)` and compare
   it with the signature in constant time.

The signing secret is shown once, when rotation is turned on (FR-041). It is not
the token secret.

## Delivery behavior

- Each attempt times out after 10 seconds (FR-043).
- Redirects are followed. A redirect to a URL that is not HTTPS is refused, and
  the attempt fails (research R9).
- Success is any `2xx` status on the final response (spec Edge Cases, redirects).
- A failed attempt is retried at 5, 10, 20, 30 and 50 minutes after the previous
  attempt, five retries in total, about two hours (FR-042, research R9).
- If every attempt fails, the token's user receives a Notification Bot direct
  message (FR-042, FR-063). The old secret remains valid until its 24-hour window
  ends (spec User Story 5, scenario 2).
- The retry schedule finishes inside the 24-hour overlap, so a retry that
  succeeds always lands before the old secret stops working (SC-006).

## Test delivery result shown to the owner

The owner sees the HTTP status code and up to 512 bytes of the response body
(spec Assumptions, "Hook response body"). The 512-byte bound is decided (T007):
longer bodies are truncated at 512 bytes before they are stored or shown. The result is recorded as a `hook_delivered` or `hook_failed` activity
event (FR-052).
