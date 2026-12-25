# Contract: Trigger URL

External build systems depend on this contract. Changes need a new path version.

```text
POST /index.php/apps/files/api/v1/feeds/{feedId}/trigger/{secret}
```

`{secret}` is 32 random letters and digits. The Feeds tab shows the complete URL. No account, cookie or custom header is needed.

```bash
curl -X POST "$URL"
curl -X POST -d '{"url":"https://build.example.internal/42/app.zip"}' "$URL"
```

## Request

- Body: empty, or a JSON object of at most 16 KB. `Content-Type` is ignored, except that `multipart/form-data` is rejected because PHP does not provide its raw body.
- `url` (optional string): must have the same scheme, host and port as the saved address and pass the address check.
- `name` (optional string): a valid file name without a path.
- Other fields are ignored.
- Both values apply to this run only.
- With a signing secret: `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body>`. For a call without a body, sign the empty string.

## Response

Checks run in this order, and the first failure is returned.

| # | Situation | Status | Body |
|---|---|---|---|
| 1 | Client address blocked after repeated wrong calls | `429` | |
| 2 | Unknown feed, wrong secret, paused, not triggered, or feature off | `404` | `{}` |
| 3 | Signature missing or wrong | `401` | `{}` |
| 4 | Body malformed or too large, `name` invalid, `url` with another origin | `400` | `{}` |
| 5 | More than 30 accepted calls per minute for this feed | `429` | `{}` |
| 6 | `url` refused by the address check | `400` | `{}` |
| 7 | Accepted | `202` | `{ "run": "queued" }` |

- The framework may answer `400` for malformed JSON sent as `application/json` before step 2. This is the same for every feed number, so it reveals nothing.
- Unknown feeds, wrong secrets and wrong signatures count towards slowing down the client address. They do not use the feed's allowance.
- `202` means queued, not finished. If a run is already waiting, the new request replaces it.
- Responses never describe the source or its content.
