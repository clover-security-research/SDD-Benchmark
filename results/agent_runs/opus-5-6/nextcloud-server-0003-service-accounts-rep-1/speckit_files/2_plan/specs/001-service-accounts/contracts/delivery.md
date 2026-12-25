# Contract: Token Delivery

The request the server sends to an account's delivery URL.

## Request

`POST <delivery URL>`, `Content-Type: application/json`, `User-Agent: Nextcloud-Service-Accounts`

```json
{
  "version": 1,
  "event": "token.rotated",
  "deliveryId": "b1f0c9…",
  "server": "https://cloud.example.org",
  "account": "warehouse-scanners",
  "tokenId": 812,
  "tokenName": "Copier 3rd floor",
  "token": "…",
  "expires": 1774776000
}
```

- `deliveryId` stays the same for all attempts of one rotation, and so does `token`. Receivers can use it to ignore repeats.
- A test has `event: "test"`, `tokenId: 0` and the fixed value `SAMPLE-NOT-A-REAL-TOKEN`.
- New fields may be added; receivers must ignore unknown ones.

## Reply

| Result | Treated as |
|---|---|
| 2xx within 10 seconds | Delivered; the old value stops working |
| 3xx | Failed; not followed |
| Other status, timeout, TLS or connection error | Failed; retried for 24 hours |

The first 4 KB of the reply are kept in the delivery log. Receivers should not echo the token; if they do, it is removed before logging.

## Timing

Attempts are made at once and then after 5, 15 and 30 minutes and 1, 2, 4 and 8 hours, with a last one at 24 hours. Actual times depend on the server's cron interval.

Until delivery succeeds, both values work. A receiver may use the new value as soon as it has it; first use also completes the rotation. After 24 hours without success the new value is discarded and rotation starts again a day later with another value.

## Reachability

- Public destinations need HTTPS with a certificate the server trusts.
- Internal or unencrypted destinations need approval of scheme, host and port by an instance admin.
- Loopback and link-local addresses are never contacted.
- The address is checked before every attempt, and all addresses the name resolves to must be allowed.
- The server's outgoing proxy setting is not used.
