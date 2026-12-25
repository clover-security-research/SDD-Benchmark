# Contract: Delivery Request

What Nextcloud sends to a delivery URL. The receiver is the customer's integration.

## Request

```http
POST <delivery URL>
Content-Type: application/json
User-Agent: Nextcloud-Server-Crawler/…
X-Nextcloud-Delivery: 9f3c…
```

```json
{
  "version": 1,
  "event": "token.rotated",
  "deliveryId": "9f3c…",
  "account": "ward-copiers",
  "tokenId": 4711,
  "secret": "ncs_…",
  "expiresAt": 1781000000
}
```

A test uses `"event": "test"`, `"test": true` and `"secret": null`.

- `deliveryId` is the same for all attempts to hand over one secret. Receivers use it to ignore repeats.
- `expiresAt` is unchanged by rotation. Someone must renew the token before that date.

## Response

| Answer | Result |
|---|---|
| Any 2xx within 10 seconds | Success; the old secret stops working |
| 307 or 308 to the same scheme, host and port | Followed with the body, at most 3 times, within the same 10 seconds |
| Any other redirect | Failure; nothing is sent to the new address |
| Anything else, or no answer | Failure; tried again |

Receivers must store the secret **before** answering 2xx. Using the new secret also counts as success, even if the answer was lost.

## Retries

After 5, 15 and 30 minutes, then 1, 2, 4 and 8 hours, and a last time 24 hours after the first attempt. The old secret works all that time, but never past the token's expiry. Then the new secret is discarded, managers are notified, and the next automatic attempt follows 30 days later. Times depend on the server's cron interval.

## Where delivery is allowed

| Destination | `https` | `http` |
|---|---|---|
| Public address | Yes | No |
| Internal address, approved for this scheme, host and port | Yes | Only if the approval allows it |
| Internal address, not approved | No | No |
| The server itself, link-local and metadata addresses | Never | Never |

Every address a name resolves to must be allowed. Certificates must be valid; internal certificate authorities are added with `occ security:certificates:import`.

## Log

`error` is one of `not_approved`, `forbidden_address`, `encryption_required`, `dns_failed`, `tls_failed`, `connect_failed`, `timeout`, `redirect_refused`, `http_status`.
