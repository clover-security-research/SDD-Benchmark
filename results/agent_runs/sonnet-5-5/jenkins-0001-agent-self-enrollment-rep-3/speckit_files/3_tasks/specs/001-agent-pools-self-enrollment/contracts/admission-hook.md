# Contract: Admission hook (outbound)

Jenkins sends `POST <hookUrl>`, `Content-Type: application/json`, optional `X-Jenkins-Pool-Secret: <secret>`, 10 s timeout, instance proxy settings.

Request body: the enrollment request fields plus `pool` and `tokenNote`.

Expected: HTTP 200 with
```json
{"allow": true, "reason": "optional text", "labels": ["rack-b4"]}
```
- `allow:false` → enrollment refused 403 with `reason`.
- Transport failure/timeout → per pool setting (refuse = 503, allow = continue).
- Non-200 or unparseable → always 503 and recorded; never allow.
- Destinations and every redirect hop must resolve to routable addresses (research R7); the secret is not sent to a different host after a redirect.
