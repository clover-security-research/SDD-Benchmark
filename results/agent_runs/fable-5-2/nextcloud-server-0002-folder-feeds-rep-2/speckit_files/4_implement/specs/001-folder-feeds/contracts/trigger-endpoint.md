# Contract: Feed trigger endpoint

The only entry point of the feature that needs no Nextcloud account. Used by build systems.

```text
POST {instance}/index.php/apps/files_feeds/trigger/{token}
```

`{token}` is the secret part of the trigger URL: 48 random alphanumeric characters, unrelated to the feed's number. The complete URL is shown to folder members in the Feeds tab and can be regenerated there.

## Minimal use

```sh
curl -X POST https://cloud.example.org/index.php/apps/files_feeds/trigger/<token>
```

No headers, cookies or body are required. CSRF and OCS headers are not required. Only `POST` is routed.

## Request

| Part | Required | Meaning |
|---|---|---|
| Body | no | Empty, or a JSON object (`Content-Type: application/json`), at most 16 KiB. |
| `url` (body) | no | Address to fetch for this run only. Must be on the same site (scheme, host, port) as the feed's saved address and satisfy the address rules. The saved address is not changed. |
| `filename` (body) | no | Plain file name the feed's file carries from this run on. No path separators; must be a name the instance allows. |
| `X-Feed-Signature` header | only if the feed has a signing secret | `sha256=` followed by the lower-case hex HMAC-SHA256 of the raw request body, keyed with the signing secret. For an empty body the HMAC of the empty string. |

Unknown body keys are rejected.

## Responses

All bodies are JSON.

| Status | Body | When |
|---|---|---|
| `202` | `{"status":"queued"}` | A run was queued, or an identical run is already waiting. |
| `404` | `{"message":"Not found"}` | The token matches no feed; the feed is paused; the feed is not a *When triggered* feed; *Allow add from link* or *Allow feeds* is off. Status, headers and body are identical in all these cases. |
| `403` | `{"message":"Invalid signature"}` | The feed has a signing secret and the header is missing or wrong. No run is queued. |
| `400` | `{"message":"Invalid request"}` | Body is not a JSON object, has unknown keys, `url` is on another site or not reachable, or `filename` is not a plain allowed name. One message for all; nothing is fetched and the feed's sign-in details are sent nowhere. |
| `413` | `{"message":"Request too large"}` | Body above 16 KiB. |
| `429` | `{"message":"Too many requests"}` | More than 30 calls for this feed within one minute, the feed already has 20 runs waiting, or the per-origin limit was reached. No run is queued. |

`403`, `400`, `413` and the per-feed `429` are only reachable with a valid token.

## Guarantees

- The order of checks is: switches → token → feed state → rate → size → signature → body → address and name. Nothing after "token" is evaluated for an unknown token.
- Calls with an unknown token count as failed attempts for the caller's network address and are progressively delayed (brute-force protection, action `files_feeds_trigger`).
- A queued run executes later in the background under the same checks as every other run: the creator must still be a folder member with an enabled account, the folder must support feeds, the address rules are applied again to the address contacted and to each redirect, and the size and budget limits apply. The transfer counts against the feed creator's daily budget.
- A `filename` that is already used by another file in the folder makes the run fail; that file is not touched.
- The token never appears in Activity, notifications, the audit log or server logs. The audit log records accepted and rejected calls with the caller's network address.
- Regenerating the trigger URL invalidates the old token immediately.

## Examples

Per-build artefact on the same site as the saved address:

```sh
curl -X POST "$FEED_TRIGGER_URL" \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://artifacts.nordwind.example/builds/4711/app.tar.gz","filename":"app-4711.tar.gz"}'
```

Signed call:

```sh
BODY='{"url":"https://artifacts.nordwind.example/builds/4711/app.tar.gz"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$FEED_SIGNING_SECRET" -r | cut -d' ' -f1)
curl -X POST "$FEED_TRIGGER_URL" -H 'Content-Type: application/json' \
  -H "X-Feed-Signature: sha256=$SIG" -d "$BODY"
```
