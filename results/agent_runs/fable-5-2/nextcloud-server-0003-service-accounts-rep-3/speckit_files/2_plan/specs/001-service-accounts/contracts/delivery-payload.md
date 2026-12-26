# Contract: Token delivery to an integration

What the instance sends to a service account's confirmed delivery URL, and what it expects back.

## Request

```text
POST <delivery URL>
Content-Type: application/json
User-Agent: Nextcloud-Server
```

Rotation:

```json
{
  "event": "token.rotated",
  "test": false,
  "account": "warehouse-scanners",
  "tokenId": 4712,
  "tokenName": "Zebra MC33 #0042",
  "secret": "<new secret>",
  "expiresAt": "2027-03-26T00:00:00+00:00"
}
```

Test delivery (*Send test delivery*, or the self-service call): same shape with `"test": true`, `"tokenId": 0`, `"tokenName": "Test delivery"` and `"secret": "test-delivery-no-secret"`. It never contains a real secret.

Requests are not signed. A receiver that must authenticate the sender relies on its network placement or on a secret in the URL path.

## Expected answer

- Any `2xx` status within 10 seconds counts as delivered. The body is not interpreted.
- The receiver must store the new secret **before** answering. As soon as the instance sees the success status, the previous secret stops working.
- The same `secret` for the same `tokenId` may arrive more than once (retries after an answer that was lost or late). Receivers treat a repeat as success.
- `expiresAt` is unchanged by rotation. A manager still has to renew the token before that date.

## Failure and retry

- Anything else (other status, timeout, connection or TLS error, refused destination or redirect) is a failed attempt.
- Retries after 1, 5, 15 and 60 minutes, then hourly, for 24 hours from the first attempt.
- While undelivered, the previous secret stays valid and the new one is not accepted anywhere.
- After 24 hours the new secret is discarded, managers are notified, and rotation is tried again at the next daily run.
- A pending delivery is dropped without further attempts when the token is revoked or rotates itself, the account is disabled or deleted, or the delivery URL is changed or removed.

## Destinations

- Public destination: `https` only; every address the host resolves to must be public.
- Internal destination (private, local or loopback address): only if an instance admin approved its `host:port`; `http` or `https`.
- URLs with a user-info part (`user:pass@`) are refused.
- The rule is applied when the URL is saved, when a proposal is confirmed, and on every request against the address actually contacted.
- Redirects: at most 3, each hop must itself satisfy the rule; otherwise the attempt fails as `redirect_refused` or `too_many_redirects`.

## Schedule

With a confirmed URL, every unexpired token of the account receives a new secret 30 days after its last rotation (or its creation). Nothing is rotated or delivered while the account is disabled, delivery is turned off instance-wide, or the feature is turned off.

## What is logged

Each attempt: time, URL, token id, status or error, duration and the first 4 KB of the response body as plain text. If the receiver echoes the request, the secret is masked in the excerpt.
