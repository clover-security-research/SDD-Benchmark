# Contract: Delivery message (server → integration endpoint)

The server sends this to the account's **active** delivery destination. Integrators implement the receiving
side.

## Request

```http
POST <destination URL>
Content-Type: application/json
User-Agent: Nextcloud-ServiceAccounts/<server version>
X-Nextcloud-Delivery: rotation | test
X-Nextcloud-Rotation-Id: <rotationId>
```

Rotation:

```json
{
  "type": "rotation",
  "rotationId": 8123,
  "account": "ward-b-copiers",
  "tokenId": 4711,
  "token": "<new secret>",
  "expiresAt": "2027-04-20T09:00:00+00:00"
}
```

Test (*Send test delivery*): same shape with `"type": "test"`, `"rotationId": 0`, `"tokenId": 0`,
`"token": "sample-not-a-real-token"` and an `expiresAt` one day ahead. It never contains a real secret.

## Expected answer

- Any `2xx` status means delivered. The previous secret of that token stops working immediately afterwards, so
  the endpoint should store the new secret before answering.
- Anything else, no answer within 10 seconds, a TLS failure, or a redirect that is not followed counts as
  failed.
- Redirects: at most 3, and only to the same scheme, host and port.

## Retries

- The same message with the same `rotationId` is sent again after 1, 5, 15 and 30 minutes and then hourly, for
  24 hours. Receivers must treat a repeated `rotationId` as the same rotation.
- After 24 hours the new secret is discarded and never becomes valid. The previous secret stays valid until the
  token expires; managers are notified.
- `expiresAt` is the token's unchanged expiry. Rotation never extends it; only a manager's renewal does.

## What the server records

Time, destination host, status, duration and the first 4096 bytes of the response body with the sent secret
removed. The excerpt is shown to managers and instance admins only.

## Destination rules

- `https` only, unless the host is on the instance's approved list with unencrypted connections allowed.
- Hosts resolving to private, loopback, link-local or other internal addresses are refused unless the host is
  on the approved list. The check is repeated at every attempt against the addresses actually contacted.
