# Contract: Trigger URL

`POST /index.php/apps/files/feeds/trigger/{token}` (without `/index.php` where pretty URLs are set up). No account, no CSRF token. Implemented by `FeedTriggerController`. This is a public interface: changes to it break pipelines.

```bash
# Fetch the saved URL
curl -X POST https://cloud.example.com/index.php/apps/files/feeds/trigger/<token>

# Fetch another URL and name the file, for this run only
curl -X POST -d '{"url":"https://ci.example.com/build/42/app.zip","name":"app.zip"}' <trigger URL>

# With a signing secret
BODY='{"url":"https://ci.example.com/build/42/app.zip"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1)
curl -X POST -H "X-Nextcloud-Signature: sha256=$SIG" -d "$BODY" <trigger URL>
```

## Request

- `token`: 48 letters and digits.
- Body: empty, or a JSON object of at most 16 KiB with only `url` and `name`, both optional non-empty strings. The declared content type does not matter.
- `url`: `http` or `https`, no user info. `name`: a single valid file name.
- Signature: hex HMAC-SHA256 of the exact body bytes; for an empty body, of the empty string. Compared in constant time.

## Response

JSON, checked in this order:

| Status | Body | When |
|--------|------|------|
| `404` | `{"error":"not_found"}` | Unknown token; feed paused or not *When triggered*; feature switched off. Status and body are always identical; only an unknown token counts as a failed attempt |
| `400` | `{"error":"invalid_body"}` | Too long, or multipart: the signature can't be checked |
| `401` | `{"error":"invalid_signature"}` | Feed has a signing secret and the header is missing or wrong, or the secret cannot be read |
| `400` | `{"error":"invalid_body"}` | Not JSON, not an object, unknown field, invalid `url` or `name` |
| `429` | `{"error":"too_many_requests"}` | More than 30 accepted calls for this feed within a minute |
| `202` | `{"run":"queued"}` | Accepted |

- `202` does not mean the address is permitted. That is checked when the run starts and appears as the run's result.
- Accepted calls while a run is waiting replace the waiting one: the last call wins.
- Rejected calls do not use the feed's allowance. Unknown tokens and wrong signatures slow down the caller's address and finally give a generic `429`.
- Sign-in details are sent only if `url` is at the source they were entered for.
- The result is not reported to the caller.
