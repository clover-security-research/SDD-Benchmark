# Contract: Receiving Deliveries and Sending Callbacks

## `POST /webhook/<hook-id>/`

The trailing slash is optional. No login or crumb is needed. Other methods receive `405`, and longer paths `404`.

**Body**: JSON in UTF-8, at most 5 MB (5,242,880 bytes). For GitHub hooks, `application/x-www-form-urlencoded` with exactly one `payload` field is also accepted. Other content types are parsed as JSON.

| Preset | Proof (exactly one header) | Delivery ID | Event |
|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | `X-GitHub-Delivery` | `X-GitHub-Event` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex>` | `X-Request-UUID` | `X-Event-Key` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event-UUID` | `X-Gitlab-Event` |
| Generic | `X-Jenkins-Signature: sha256=<hex>` | `X-Jenkins-Delivery` | body `event`, default `trigger` |

`<hex>` is HMAC-SHA256 over the exact body bytes, keyed with the secret as UTF-8 text (the 64 characters shown, not decoded from hex). For form-encoded bodies, that means the encoded form.

Delivery IDs match `[A-Za-z0-9._:{}-]{1,200}`. A missing ID is replaced with a random UUID, and such a delivery has no duplicate protection. A repeated ID header is invalid.

### Checks, in order

| # | Check | Failure | Recorded as |
|---|---|---|---|
| 1 | Feature enabled and hook exists | `404` | nothing |
| 2 | Processing queue has room and Jenkins is not stopping | `503` | nothing |
| 3 | Body within the limit | `413` | rejected attempt |
| 4 | Body proof | `403` | rejected attempt |
| 5 | URL signature, if there is any query string | `403` | rejected attempt |
| 6 | Delivery ID valid | `400` | `failed`, with a generated ID |
| 7 | Hook enabled | `202` | `disabled` |
| 8 | Body is valid JSON | `400` | `failed` |
| 9 | Stored durably | `503` if storage fails | nothing |

Success is `202` with `Content-Type: application/json` and:

```json
{"delivery": "<delivery id>"}
```

Errors are `{"error": "<fixed text for the status>"}`. They never name the job, the hook or the failed check. The reason is on the Deliveries page. Duplicates and filtered deliveries also receive `202`, because they are identified later.

If a request carries an invalid `Authorization: Basic` header, Jenkins answers `401` before this endpoint runs.

## Signed URL parameters

```text
/webhook/<hook-id>/?ENV=prod-eu&NOTE=a%20b&jenkins_signature=<hex>
```

1. Take all name-value pairs except `jenkins_signature`, decoded as UTF-8 (`+` in a received URL means space).
2. Sort by name, by UTF-8 bytes. A name may occur only once.
3. Percent-encode names and values with RFC 3986: only `A-Z a-z 0-9 - . _ ~` stay as they are, and hex digits are uppercase. Join with `=` and `&`.
4. `urlKey = HMAC-SHA256(secret, "jenkins-webhook-url-key-v1")`, as raw bytes.
5. `jenkins_signature = hex(HMAC-SHA256(urlKey, <hook-id> + "\n" + <canonical query>))`.

The URL signature is required **in addition to** the body proof. Signed values override mapped ones. `callback_url` sets the callback destination and is not passed to builds. A signed URL has no expiry, and regenerating the secret invalidates it.

### Test vector

| Item | Value |
|---|---|
| Secret | `0123456789abcdef0123456789abcdef` |
| Hook ID | `00112233445566778899aabbccddeeff` |
| Body | `{"event":"trigger","ref":"refs/heads/main"}` |
| Body signature | `0c98ec9dc4bf46ed135e216f247f78c6c30a2f9eedd23e3f4242c0450d105e66` |
| Canonical query | `ENV=prod-eu&NOTE=a%20b` |
| `urlKey` (hex) | `fc1586fa0761562b6d2baaa9c7dd881fee2496e5bab1d43f41c79ed7938c59e4` |
| `jenkins_signature` | `3e547c7442ab0848ff5baee98e5dcb38e62c55ee970c6dc16ca4e9a92f989881` |

## Result callback (Jenkins to caller)

One `POST` with `Content-Type: application/json` after every started build has finished:

```json
{
  "hook": "<hook id>",
  "delivery": "<delivery id>",
  "builds": [
    {"job": "team/payments-api", "number": 42, "result": "SUCCESS", "url": "https://jenkins.example/job/team/job/payments-api/42/"},
    {"job": "team/deploy", "number": null, "result": "ABORTED", "url": null}
  ],
  "result": "ABORTED"
}
```

- `result` is the worst build result, in Jenkins' order: `SUCCESS`, `UNSTABLE`, `FAILURE`, `NOT_BUILT`, `ABORTED`.
- `url` is also `null` when no Jenkins URL is configured.
- Jobs that could not be started are not listed. Nothing is sent if no build started.
- Any 2xx answer is success. Connection errors, timeouts and 5xx are retried after 10 s, 60 s and 300 s. Other answers are final.
- Up to 5 redirects are followed, each checked against the allow-list. 301, 302, 307 and 308 repeat the `POST`, and 303 uses `GET`.
- A callback can arrive twice if Jenkins stops while sending. Use `delivery` to recognise repeats.
- Callbacks are not signed in this release.
