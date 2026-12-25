# Contract: Token Delivery (outbound)

What the instance sends to an account's delivery address, and what it expects back. This is the contract a receiver (for example a scanner hub) implements.

## Which addresses are accepted

An address is accepted when one of these holds:

- **Public**: scheme `https`, no user name or password in the address, and the host resolves only to publicly routable addresses (the instance's standard check for outbound requests).
- **Approved**: scheme, host and port equal an entry on the instance admin's list of approved delivery destinations. Only this way can a private-network, same-machine or `http` address be used.

The check runs when the address is set, when a pending request is confirmed, and before every attempt. For public addresses the connection is made to the addresses that were checked.

## Request

`POST <delivery address>`

Headers: `Content-Type: application/json`, `User-Agent: Nextcloud-Service-Accounts`.

Rotation message:

```json
{
  "type": "token.rotated",
  "deliveryId": 318,
  "account": "warehouse-scanners",
  "tokenId": 42,
  "token": "<new value>",
  "expiresAt": "2027-03-24T00:00:00+00:00"
}
```

- `tokenId` is stable for the life of the credential; `expiresAt` does not change through rotation.
- A retry repeats the same `deliveryId` and the same `token`; receivers should treat it as idempotent.

Test message (contains no credential):

```json
{
  "type": "test",
  "account": "warehouse-scanners",
  "tokenId": null,
  "token": "TEST-NOT-A-CREDENTIAL",
  "expiresAt": null
}
```

## Expected answer

| Answer | Meaning |
|---|---|
| Any `2xx` | Delivered. |
| `3xx` | Failed attempt. Redirects are never followed. |
| Anything else, no answer within 10 seconds, TLS or connection error | Failed attempt. |

The receiver should not echo the token. If it does, the value is removed before the first 4 KB of the answer are stored in the delivery log.

## Timing

| Moment | Behaviour |
|---|---|
| Every 30 days per token (not legacy, not excluded) | A new value is created and sent. |
| Failed attempt | Retried after 1, 5, 15, 30 minutes, then hourly, for 24 hours from the first attempt. The old value keeps working. |
| Delivered | The old value stops working when the new value is first used, or 24 hours after delivery. |
| 24 hours without success | The new value is discarded and never becomes usable; the old value stays valid until the token's expiry; managers are notified. A new rotation is tried at the next daily run. |
| Address changed or removed, account disabled, delivery or feature switched off | Pending values are discarded (address change/removal) or held back (switched off, disabled); existing values stay as they are. |
