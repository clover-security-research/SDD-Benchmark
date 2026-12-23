# Credential Delivery Callback

Nextcloud sends a JSON `POST` to the configured HTTPS destination when automatic rotation creates a replacement credential. The destination must accept the callback within the HTTP client's configured timeout. A 2xx response confirms receipt; other responses and timeouts are retried with backoff for up to 24 hours. Redirects are not followed.

Example request body:

```json
{
  "deliveryId": "opaque-attempt-id",
  "account": "scanner-bot",
  "credential": {
    "id": 42,
    "name": "front-desk-01",
    "secret": "one-time-replacement-secret",
    "scopes": ["service_accounts:scans:read", "service_accounts:scans:write"],
    "expiresAt": "2027-03-22T12:00:00Z"
  }
}
```

The receiving system must store the replacement secret before returning 2xx. The secret is never returned by later manager inventory or delivery-history responses. Callback implementations should treat `deliveryId` as an idempotency key because a retry may repeat a successful delivery when the response was lost. No previous credential is included in the callback.
