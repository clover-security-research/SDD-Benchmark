# Hook delivery contract

`POST <hook_url>` (https only), `Content-Type: application/json`, 10-second timeout.

```json
{"token_id": 123, "name": "ops-dashboard", "api_key": "zt_…", "expires_at": "2027-01-01T00:00:00Z",
 "previous_secret_valid_until": "2026-12-25T00:00:00Z", "test": false}
```

Headers: `X-Zulip-Signature: sha256=<hex HMAC-SHA256 of the raw body with the signing secret>`,
`X-Zulip-Timestamp`. Success = 2xx. Redirects are followed at most 3 times, re-validated each hop.
Retries: 1, 5, 15, 30, 60 minutes, then DM to the token's user. Test deliveries use `"test": true`
with a sample secret and the same code path; the response status and body (truncated to 2 KiB) are
returned only to a user able to edit the hook.
