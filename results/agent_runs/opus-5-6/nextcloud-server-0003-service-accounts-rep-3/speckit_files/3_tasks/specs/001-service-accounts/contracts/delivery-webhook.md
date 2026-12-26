# Delivery to a receiver

The server sends `POST <delivery URL>` with `Content-Type: application/json`. If the URL contains user name and password, they are sent as Basic authentication, only to that host.

## Rotated token

```json
{
  "event": "token.rotated",
  "deliveryId": "5d0e…",
  "accountName": "warehouse-scanners",
  "tokenId": 4711,
  "secret": "<72 characters>",
  "expiresAt": 1806019200
}
```

## Test

The same fields with `"event": "test"`, `"tokenId": 0` and `"secret": "sample-not-a-real-token"`.

## Rules for receivers

- Any `2xx` within 10 seconds, including redirects, counts as delivered. The old secret stops working at that moment. Store the new secret before answering.
- Anything else is retried for 24 hours with the **same** `deliveryId` and `secret`. Handle repeated deliveries as one.
- Until delivery is confirmed both secrets work. The first use of the new secret also confirms it.
- `expiresAt` is not extended by rotation. Only a manager's renewal extends it.
- 301, 302, 307 and 308 are followed with the same POST, at most 3 times, and only to destinations that would be accepted as delivery URL. 303 is a failure.
- The first 4 KB of the answer are kept for 30 days and shown to the managers. Do not put secrets in it.

## Accepted destinations

`https` with a valid certificate on a public address. Internal addresses, and `http`, only for host and port approved by an instance admin. Never the server itself, link-local or cloud metadata addresses. Details: [research.md, R19](../research.md#r19-checking-the-address-actually-contacted).
