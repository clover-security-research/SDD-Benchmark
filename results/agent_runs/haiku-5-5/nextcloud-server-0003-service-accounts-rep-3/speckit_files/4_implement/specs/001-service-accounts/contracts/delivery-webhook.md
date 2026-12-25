# Contract: Token Delivery (outbound)

**Direction**: Nextcloud sends HTTP requests to the account's delivery address (FR-021, FR-022).
**Owner**: the integration (for example a scanner hub) receives the request and passes the token to its devices.

## Request

```http
POST <delivery address> HTTP/1.1
Content-Type: application/json
User-Agent: Nextcloud service_accounts
X-Nextcloud-Service-Account: warehouse-scanners
X-Nextcloud-Delivery-Id: 7c1e...   (one id per rotation, same on retries)
```

Body for a rotated token:

```json
{
  "event": "token_rotated",
  "account": "warehouse-scanners",
  "token": {
    "id": 58,
    "value": "<new token, shown only in this request>",
    "expires": 1813552000
  },
  "previousTokenExpires": 1805776000,
  "sentAt": 1798100000
}
```

Rules:

- One request per new token. Every token of the account is rotated and sent (FR-022). A rotation of N tokens sends N requests.
- `value` is sent over the configured address. Managers should use HTTPS (the instance may warn for plain HTTP).
- Delivery id is stable across retries of the same rotation, so the receiver can deduplicate.

Body for a test delivery (FR-025). It does not rotate any token:

```json
{
  "event": "test",
  "account": "warehouse-scanners",
  "sentAt": 1798100000
}
```

## Response handling

- Any `2xx` status is success (FR-023, US5 scenario 4). The rotation then retires the old token (FR-024).
- `3xx` is followed up to 3 times. More than 3 redirects is a failure (FR-023, US5 scenario 5).
- Any other status, timeout, or connection error is a failure. The attempt is logged (FR-026).
- Failed deliveries retry with increasing waits for 24 hours (FR-023). After 24 hours the managers are notified, and the previous token keeps its original expiry at the latest (FR-024).
- The response body is kept only as the first 4 KB in the delivery log (FR-026).
- Local network addresses are allowed (FR-027).

## Receiver expectations

- Respond quickly. A slow response counts as a timeout and triggers a retry.
- Treat a repeated `X-Nextcloud-Delivery-Id` as already received.
- The old token keeps working until the new one is delivered, so the receiver may keep using the old token until it sees the new one.
