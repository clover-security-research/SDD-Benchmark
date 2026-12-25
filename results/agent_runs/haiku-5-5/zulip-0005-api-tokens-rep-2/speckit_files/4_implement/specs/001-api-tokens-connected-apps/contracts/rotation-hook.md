# Contract: Rotation hook delivery (outgoing, signed)

**Covers**: FR-028 to FR-035, User Story 5.
**Used by**: a customer's secret store, which receives new secrets from Zulip.

## Delivery

- Method: `POST` to the configured `https` URL (FR-031). Redirects are followed and the delivery succeeds if the final response is 2xx (User Story 5 scenario 7).
- Timeout: 10 seconds per attempt (FR-033).
- Transport: `OutgoingSession` with a dedicated role, so Smokescreen policy applies (research D10).
- Content type: `application/json`.
- Same function is used for real deliveries and test deliveries (FR-035).

## Headers

| Header | Value |
|--------|-------|
| `Content-Type` | `application/json` |
| `X-Zulip-Signature` | `sha256=` followed by the lowercase hex HMAC-SHA256 of the raw request body, keyed with the token's signing secret (FR-030, research D12) |
| `X-Zulip-Delivery` | Delivery identifier (UUID), the same across retries of one rotation, so the receiver can deduplicate |

## Payload (rotation)

```json
{
  "event": "api_token.rotated",
  "token_id": 123,
  "name": "Laptop backup script",
  "secret": "zt_…",
  "expires_at": "2027-01-23T10:00:00Z",
  "previous_secret_valid_until": "2026-12-25T10:00:00Z"
}
```

- `secret` is the new secret. It appears only in rotation deliveries (FR-030).
- `previous_secret_valid_until` is the moment the old secret stops working (FR-029).
- The payload contains no other secrets and no user data beyond the token name.

## Payload (test)

```json
{
  "event": "api_token.test",
  "token_id": 123,
  "name": "Laptop backup script"
}
```

- No `secret` field, so a test delivery cannot leak or change the token's secret (FR-034). The test is signed the same way.

## Response handling

- The response status code and a truncated body (1 KB) are returned to the user on test deliveries (FR-034).
- A non-2xx response or a transport error counts as a failed attempt.
- Each failed attempt is recorded in the token's activity as `hook_failed` with the status code and error class; each success as `hook_delivered` (FR-032).

## Retry schedule

Five retries after the first attempt, at 2, 10, 25, 50 and 120 minutes after the first attempt (research D11; FR-032). The schedule is stored in the database and performed by the periodic sweep.

- Retries for a hook that has been removed do not run (edge case).
- Retries for a token that is revoked or expired do not run.
- When every attempt fails, the token's user receives a Notification Bot direct message (FR-032, FR-054).

## Receiver verification (for the secret store)

1. Read the raw body exactly as received.
2. Compute HMAC-SHA256 with the signing secret shown when rotation was turned on.
3. Compare with the value after `sha256=` using a constant-time comparison.
4. Use `X-Zulip-Delivery` to ignore duplicates.

A receiver should reject bodies whose signature does not match and should not log the `secret` field.
