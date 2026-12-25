# Rotation hook contract (outbound)

`POST <hook_url>` (https only), `Content-Type: application/json`, 10 s timeout, redirects followed (≤5, each re-validated).

```json
{
  "token_id": 123,
  "name": "ci-builds",
  "secret": "zt_…40 chars…",
  "expires_at": "2027-03-01T00:00:00Z",
  "previous_secret_valid_until": "2026-12-25T10:00:00Z"
}
```
Headers: `X-Zulip-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256(signing_secret, "<t>." + raw body)>`,
`X-Zulip-Event: api_token.rotated` (`api_token.test` for test deliveries; test payload uses a dummy secret).

Success: any 2xx. Otherwise retry at +5, +15, +30, +60, +120 minutes; after the fifth failure the token's user receives a
notification-bot DM. Receivers should reject timestamps older than 5 minutes.

Destination rules (FR-034): refuse loopback, link-local/metadata, unspecified, multicast; private ranges only when listed in
`API_TOKEN_HOOK_ALLOWED_PRIVATE_NETWORKS`; checked on the connected IP for every hop. Test deliveries return at most 2 KiB of body.
