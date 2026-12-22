# Contract: Rotation Delivery (outgoing webhook)

Nextcloud sends this request to an integration's delivery URL. The integration implements the receiving side.

## Request

```http
POST {delivery_url}
Content-Type: application/json
User-Agent: Nextcloud Service Accounts
X-Nextcloud-Service-Account: warehouse-scanners
X-Nextcloud-Delivery-Kind: rotation        # or "test"

{
  "token_id": 4711,
  "token": "<new secret>",
  "expires_at": "2027-03-12T10:00:00+00:00"
}
```

- `token_id` is the stable ID of the service token (`oc_sa_tokens.id`). It is unchanged across rotations and identical to `tokenId` in the pairing response and the token list.
- `expires_at` is the token's unchanged expiry, in RFC 3339 UTC. Rotation never extends it.
- **Test delivery** uses the same shape with `"token": "test-not-a-secret"`, `"token_id": 0` and kind `test`.

## Response handling

| Receiver answer | Result |
|---|---|
| Any `2xx` | Success. The new secret is active and the old secret is invalidated immediately afterwards. |
| `3xx` | Failure (`error = redirect`). The redirect is **not** followed. |
| `4xx`/`5xx`, timeout (10 s), TLS error, connection refused | Failure, and a retry is scheduled |
| Resolved or connected address is loopback, link-local, metadata or the server itself | Failure (`error = destination_refused`), and a retry is scheduled. The secret is never sent. |

The response body is read up to 4096 bytes and stored in the delivery log. The request body is never logged.

## Retry schedule

Retries follow the first attempt at roughly +1 min, +5 min, +15 min, +30 min, then hourly, until 24 h after the rotation started. Throughout this window the **old secret keeps working**. The new secret also works from the moment it is generated.

After 24 h without success:
- the new secret is discarded;
- the old secret stays valid until its expiry;
- managers are notified;
- the rotation is tried again in the next hourly cycle.

## Cancellation

A pending delivery is cancelled, and its secret is discarded and never sent, when any of these happens:
- the delivery URL changes or is removed;
- the token is revoked;
- the account is disabled or deleted;
- delivery is turned off instance-wide.

## Destination rules

- `https://` is required, unless the admin enabled "Allow unencrypted delivery URLs".
- Private networks (RFC 1918, ULA, CGNAT) are allowed.
- Always refused: loopback, unspecified, link-local, cloud metadata addresses, multicast and the Nextcloud server itself.
- Credentials in the URL (`user:pass@`) are refused.

## Integration guidance

- Respond `2xx` only after the new secret is stored durably.
- Make the handler idempotent per `(token_id, token)`. A delivery can be repeated if the 2xx response was lost.
- Integrations that prefer to rotate on their own schedule call `POST /ocs/v2.php/core/apppassword/rotate` with the current token and get `{"apppassword": "<new>"}`.
