# Contract: Delivery endpoint (sender → Jenkins)

Covers FR-016 – FR-028, FR-031. This is the only webhook address reachable without a Jenkins login and the only one exempt from request-forgery protection.

## Request

```text
POST <jenkins-root>/webhook/<hook-id>/[?name=value&…]
```

- `<hook-id>`: 32 lower-case hexadecimal characters.
- Body: at most 5 MiB (5 242 880 bytes).
  - `Content-Type: application/json` — the JSON document; or
  - `Content-Type: application/x-www-form-urlencoded` with a `payload` field holding the JSON document (GitHub preset only).
- No Jenkins credentials, session or crumb are required or used. Any that are sent are ignored for authorization and are not stored.

### Per-preset headers

| Preset | Proof of secret (required) | Event | Delivery ID |
|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(secret, raw body)>` | `X-GitHub-Event` | `X-GitHub-Delivery` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC-SHA256(secret, raw body)>` | `X-Event-Key` | `X-Request-UUID` |
| Generic | `X-Jenkins-Signature: sha256=<hex HMAC-SHA256(secret, raw body)>` | body field `event`, default `trigger` | `X-Jenkins-Delivery` |

- The HMAC is computed over the exact bytes of the request body. The hex digest is 64 characters; upper or lower case is accepted. Any other form of the header is a failed proof.
- Comparison is constant-time.
- A delivery ID is used if it is 1–128 printable ASCII characters; otherwise Jenkins generates one (and says so on the delivery).

### Query string

Only parameter names on the hook's **allowed URL parameters** list are used; each supplies a build parameter and overrides a value mapped from the body. `callback_url` is honoured from the query string only if it is on that list. All other parameters are ignored and listed on the delivery record. The query string is not covered by the signature.

## Responses

Checks are made in this order; the first that applies decides the answer.

| # | Condition | Status | Body | Recorded |
|---|---|---|---|---|
| 1 | Feature switched off | `404` | — | nothing |
| 2 | Hook ID malformed or unknown | `404` | — | nothing |
| 3 | Method is not `POST` | `405` (`Allow: POST`) | — | nothing |
| 4 | Body larger than 5 MiB | `413` | — | nothing |
| 5 | Proof of secret missing or wrong | `403` | — | rejected attempt (metadata only) |
| 6 | Hook disabled | `202` | `{"delivery":"<id>"}` | delivery, outcome `disabled` |
| 7 | Delivery ID already in the hook's authenticated history | `202` | `{"delivery":"<id>"}` | delivery, outcome `duplicate` |
| 8 | Processing backlog full | `503` (`Retry-After: 30`) | — | nothing |
| 9 | Otherwise | `202` | `{"delivery":"<id>"}` | delivery, processed asynchronously |

- `202` bodies are `application/json; charset=UTF-8`. Error answers carry no detail about the hook, its job or the reason beyond the status.
- `202` means the delivery is stored and will be processed; it does not mean a build was started. The outcome is on the job's Deliveries tab and, if configured, in the [result callback](./result-callback.md).
- A request body that is not valid JSON is still answered `202` if authenticated; its outcome is `failed`.

## Events per preset (FR-023)

| Preset | Selectable events |
|---|---|
| GitHub | `push`, `pull_request`, `pull_request_review`, `release`, `create`, `delete`, `workflow_dispatch`, `repository_dispatch`, `issue_comment`, `ping` |
| GitLab | `Push Hook`, `Tag Push Hook`, `Merge Request Hook`, `Note Hook`, `Pipeline Hook`, `Release Hook` |
| Bitbucket Cloud | `repo:push`, `pullrequest:created`, `pullrequest:updated`, `pullrequest:fulfilled`, `pullrequest:rejected`, `pullrequest:comment_created` |
| Generic | free text; default `trigger` |

## Ref extraction for the ref pattern (FR-024)

| Preset | Path |
|---|---|
| GitHub, Generic | `$.ref` |
| GitLab | `$.object_attributes.target_branch` for `Merge Request Hook`, otherwise `$.ref` |
| Bitbucket Cloud | `$.push.changes[0].new.name` |

Pattern syntax: `?` one character, `*` any characters except `/`, `**` any characters. With a pattern set, a delivery whose ref is absent or does not match is `filtered`.

## Default parameter mappings (FR-025, FR-028)

| Preset | `BRANCH` | `GIT_SHA` | `SENDER` | `callback_url` |
|---|---|---|---|---|
| GitHub | `$.ref` | `$.head_commit.id` | `$.sender.login` | — |
| GitLab | `$.ref` | `$.checkout_sha` | `$.user_username` | — |
| Bitbucket Cloud | `$.push.changes[0].new.name` | `$.push.changes[0].new.target.hash` | `$.actor.display_name` | — |
| Generic | `$.ref` | `$.sha` | `$.sender` | `$.callback_url` |

Path syntax: `$`, then any sequence of `.name`, `['name']`, `[n]`. A missing path leaves the parameter unset. Values are truncated to 4 096 bytes.

## Guarantees

- No build starts without valid proof of the hook's secret.
- The same authenticated delivery ID starts builds at most once while it is within the hook's retained history, including when copies arrive concurrently.
- The source address is never used to authorize anything.
