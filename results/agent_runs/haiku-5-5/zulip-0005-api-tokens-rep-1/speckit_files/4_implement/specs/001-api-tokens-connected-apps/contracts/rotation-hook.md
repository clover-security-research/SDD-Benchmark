# Contract: Rotation hook delivery

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R4, R5)

When a token has rotation turned on and a hook address set, Zulip delivers each new secret to
the hook. The receiver is customer-owned, usually inside the customer's network (PRD §7.4).

## 1. Setup

- Turning on rotation shows the per-token signing secret once (FR-037). The owner or requester
  stores it on the receiving side.
- The hook address must use `https` (FR-034). Plain `http` is refused on save (US5 scenario 2).
- Private-network addresses are delivered to only when the operator has set
  `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` (research.md, R5). Flagged for security review.
- "Send test delivery" sends the same payload as a real rotation, marked as a test, and shows the
  status code and response body (FR-040, US5 scenario 3).

## 2. Request

```text
POST <rotation_hook_url>
Content-Type: application/json
X-Zulip-Token-Timestamp: <unix seconds>
X-Zulip-Token-Signature: sha256=<hex HMAC-SHA256 over "<timestamp>.<raw body>" with the signing secret>
```

Body:

```json
{
  "event": "rotated",
  "test": false,
  "token": {
    "id": 42,
    "name": "Dashboard",
    "secret": "zt_<40 alphanumeric characters>",
    "expires_at": "2027-06-30T00:00:00Z"
  },
  "previous_secret_valid_until": "2026-12-25T12:00:00Z"
}
```

- `secret` is the new secret (FR-036). `previous_secret_valid_until` is when the old secret stops
  working, 24 hours after rotation (FR-035).
- The receiver verifies the signature over the timestamp and the raw body. The timestamp lets the
  receiver reject replays. The exact replay window is a documented receiver rule, to be fixed in
  implementation.
- The signing key is the per-token signing secret. The raw body is signed, not a re-serialized
  object.

Header names are proposals. They are finalized in implementation, and their final form is
documented for customers.

## 3. Response handling

- Delivery times out after 10 seconds (FR-039).
- Redirects are followed. A delivery counts as successful only if the final response is 2xx
  (FR-039, US5 scenario 6).
- A failed delivery is retried 5 times with backoff over 2 hours (FR-038). The old secret keeps
  working throughout (Edge Cases).
- When all retries fail, the token's owner receives a direct message from Notification Bot, and a
  `HOOK_FAILED` event is recorded in the token's activity (US5 scenario 5, data-model.md).
- Each delivery attempt writes a `HOOK_DELIVERED` or `HOOK_FAILED` activity event, with the
  status code, not the response body, in `extra_data`. Response bodies are shown only to the test
  delivery (FR-040), so that a receiver cannot leak data into logs.

## 4. Schedule

- Each rotation is created once per due token per scheduler run (FR-041). Two due rotations for
  the same token in one run produce one rotation (Edge Cases).
- The previous secret stays valid for exactly 24 hours, enforced at request time from
  `previous_secret_valid_until` (research.md, R3).
- Rotation is not sub-day (spec Assumptions). Intervals are 1 to 90 days.
