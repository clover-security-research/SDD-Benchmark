# Contract: Feed trigger URL

The interface outside tools (build systems, instruments, scripts) are written against. No Nextcloud account is involved; holding the URL is the authorisation (FR-028).

## Request

```text
POST {instance}/index.php/apps/files/feeds/trigger/{secret}
```

- `{secret}`: unguessable, URL-safe value shown (with a copy button) in the folder's Feeds tab. It does not contain and cannot be derived from the feed's number. Regenerating the URL invalidates the previous value at once (FR-035).
- No cookies, no CSRF token, no `OCS-APIRequest` header.
- Body: empty, or JSON (`Content-Type: application/json`), at most 4 KiB:

| Member | Type | Meaning |
|---|---|---|
| `url` | string, optional | Address to fetch for this run only. Must be on the same site as the feed's saved address: same scheme, host and port. No user name or password in the address. |
| `name` | string, optional | File name the feed's own file carries after this run. A single plain file name allowed on the instance; must not be the name of another item in the folder. |

No other members are accepted.

- Optional header, **required when the feed has a signing secret** (FR-033):

```text
X-Nextcloud-Signature: sha256=<lower-case hex HMAC-SHA256 of the raw request body, keyed with the signing secret>
```

For an empty body the HMAC is computed over the empty string.

## Responses

| Status | Body | When |
|---|---|---|
| `202 Accepted` | `{"run":"queued"}` | A run was queued (or an identical one was already waiting). |
| `400 Bad Request` | `{"error":"invalid_body"}` | Body is not empty and not a JSON object, or has unknown or non-string members. |
| `401 Unauthorized` | `{"error":"invalid_signature"}` | Feed has a signing secret and the signature is missing or wrong. Nothing is queued. |
| `404 Not Found` | `{"error":"not_found"}` | Identical for: unknown or outdated secret, paused feed, feed that is not *When triggered*, feeds or the whole feature switched off (FR-032). |
| `413 Content Too Large` | `{"error":"body_too_large"}` | Body above 4 KiB. |
| `422 Unprocessable Content` | `{"error":"url_not_allowed"}` | `url` is not on the feed's site, is not `http(s)`, or embeds sign-in. Nothing is fetched and no sign-in is sent anywhere (FR-030). |
| `422 Unprocessable Content` | `{"error":"name_not_allowed"}` | `name` has path elements or is not allowed on the instance. |
| `429 Too Many Requests` | `{"error":"rate_limited"}` | More than 30 calls for this feed within a minute (FR-034), or the caller is being slowed after repeated wrong secrets. |

Checks run in the order: existence (404) → rate (429) → body (413/400) → signature (401) → `url`/`name` (422).

## Guarantees

- `202` means queued, not fetched. The run starts with the next background-job cycle and is subject to all run-time rules: reachable-address check on every request and redirect, size limit, the responsible person's budget and access. Their outcome is visible in the Feeds tab and the audit log, not in this response.
- A `name` that turns out to belong to another item when the run executes fails that run; no other file is touched (FR-031).
- The saved address, name and sign-in of the feed are never changed by a trigger.
- Calls for one feed never run at the same time; a burst results in runs one after another.
- Signed requests are not protected against replay in this release (see spec, Assumptions).

## Examples

```sh
# Fetch the feed's saved address
curl -X POST https://cloud.example.com/index.php/apps/files/feeds/trigger/3q…Zk

# Per-build artefact on the same build server
curl -X POST -H 'Content-Type: application/json' \
  -d '{"url":"https://jenkins.nordwind.internal:8443/job/app/1482/artifact/app.zip","name":"app-1482.zip"}' \
  https://cloud.example.com/index.php/apps/files/feeds/trigger/3q…Zk

# Signed
body='{"name":"report.pdf"}'
sig=$(printf '%s' "$body" | openssl dgst -sha256 -hmac "$SIGNING_SECRET" -hex | sed 's/^.* //')
curl -X POST -H 'Content-Type: application/json' -H "X-Nextcloud-Signature: sha256=$sig" \
  -d "$body" https://cloud.example.com/index.php/apps/files/feeds/trigger/3q…Zk
```
