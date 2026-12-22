# Contract: Delivery request sent to the integration (FR-030–034)

The server sends this request to the account's approved delivery URL.

```http
POST {deliveryUrl}
Content-Type: application/json
User-Agent: Nextcloud-ServiceAccounts/1
X-Nextcloud-Service-Account: warehouse-scanners
X-Nextcloud-Delivery-Id: 6f1c…   (unique per rotation; identical across retries → idempotency key)
```

```json
{
  "type": "token-rotated",
  "test": false,
  "server": "https://cloud.example.org",
  "account": "warehouse-scanners",
  "tokenId": 1234,
  "tokenName": "Zebra MC33 #0042",
  "deviceName": "Zebra MC33 #0042",
  "secret": "<new 72-char app password>",
  "expiresAt": 1798761600
}
```

Test delivery: `"test": true`, `"tokenId": 0`, `"tokenName": "Test delivery"`, `"deviceName": null`, `"secret": "TEST-ONLY-NOT-A-SECRET"` and `"expiresAt": 0`.

## Rules

- **Success** is any `2xx` response within 10 s (connect and total). After success, the new secret becomes active (`replaceSecret`) and the old secret is rejected.
- **Redirects**: `301`, `302`, `303`, `307` and `308` are followed at most 3 times. Each `Location` is resolved relative to the current URL and must pass `DestinationPolicy` (allowlist, HTTPS rule, pinned IPs). The method and body are preserved for every redirect code, so a 303 does not become a GET with the secret dropped. Anything else counts as a failure.
- **Failure** is any other status, a timeout, a TLS error or a policy refusal. The retry schedule is in R-11, and abandonment comes after 24 h.
- **Logging**: each hop is logged with time, URL, status, duration and the first 4096 bytes of the response body. The request body (the secret) is never logged.
- **TLS**: certificates are verified as usual (`IClientService` default CA bundle). There is no option to skip verification.
