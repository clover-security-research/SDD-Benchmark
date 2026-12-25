# Contract: Delivery and Integration Self-Service

## Manager and admin endpoints

Base `/ocs/v2.php/apps/service_accounts/api/v1`.

| Verb / path | Who | Purpose |
|---|---|---|
| `GET /accounts/{uid}/delivery` | admin, manager | URL, who set it and when, last result. |
| `PUT /accounts/{uid}/delivery` | admin, manager | Body: `url`. Validated by `DeliveryUrlValidator`. Notifies managers and audits. |
| `DELETE /accounts/{uid}/delivery` | admin, manager | Remove the URL. |
| `POST /accounts/{uid}/delivery/test` | admin, manager | Send the sample payload now. Returns the log entry. |
| `GET /accounts/{uid}/delivery/log` | admin, manager | Attempt log, newest first, with `limit` and `offset`. |

Validation errors for `url`: `400` for a non-http(s) scheme, for a host in an internal range that is not in the admin allow-list, or for a URL that is longer than 2048 characters.

## Integration endpoints (the caller is a service token of the account)

These work with a token that authenticates as the account itself and uses the `NoTokenScopeRequired`-style exemption that existing rotation uses.

| Verb / path | Purpose |
|---|---|
| `PUT /self/delivery` | Set the URL. Allowed only when none is set (`set_by_type = integration`). Otherwise `403`. Managers are notified. |
| `GET /self/delivery/log` | Read the log for its own account. |
| `POST /core/apppassword/rotate` | Existing endpoint. Returns a new secret and invalidates the old one. The new expiry is capped by the FR-016 rule. |

## Request sent to the delivery URL

`POST <url>` with `Content-Type: application/json`, `User-Agent: Nextcloud-ServiceAccounts`, timeout 10 s, at most 3 redirects, and each hop passing the same allow-list check.

```json
{
  "event": "token.rotated",
  "account": "warehouse-scanners",
  "tokenId": 41,
  "token": "<new secret>",
  "expiresAt": 1774341000
}
```

The new token keeps the name and scope of the one it replaces. Headers: `X-Nextcloud-Delivery-Id: <delivery id>` (stable across retries so receivers can de-duplicate).

### Test delivery

```json
{
  "event": "token.test",
  "account": "warehouse-scanners",
  "tokenId": 0,
  "token": "TEST-NOT-A-SECRET",
  "expiresAt": 0
}
```

It is clearly marked and never contains a real secret.

## Response handling

- Any `2xx` status counts as success. The old token is deleted, the stored encrypted secret is erased, and the delivery is `delivered`.
- Any other status, a network error or a timeout counts as failure. It is retried at 1 min, 5 min, 15 min, 1 h, 3 h, then every 6 h, until 24 h after creation. Then it is `abandoned`, managers are notified, activity records it, and the old token keeps working until its own expiry.
- Every attempt writes a log row: time, URL, status, duration and the first 4 KB of the response with the secret masked as `****`. Tokens are never logged.

## Schedule

`RotationJob` runs hourly. It rotates the tokens of an account when delivery is enabled instance-wide, the account has a URL, and the token was last rotated 30 or more days ago. Nothing is rotated while delivery is off or the feature is off.
