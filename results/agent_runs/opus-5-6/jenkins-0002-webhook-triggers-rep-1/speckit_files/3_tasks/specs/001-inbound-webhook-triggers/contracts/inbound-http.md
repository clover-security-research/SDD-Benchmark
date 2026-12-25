# Contract: Inbound Endpoint

`POST <root>/webhook/<hook-id>/` (the trailing slash is optional). No login or crumb.

**Body**: JSON, at most 5 MB. GitHub hooks also accept `application/x-www-form-urlencoded` with one `payload` field. Proof is over the exact bytes received.

| | GitHub | GitLab | Bitbucket Cloud | Generic |
|---|---|---|---|---|
| Proof | `X-Hub-Signature-256: sha256=<hex>` | `X-Gitlab-Token: <secret>` | `X-Hub-Signature: sha256=<hex>` | `X-Jenkins-Signature: sha256=<hex>` |
| Delivery ID | `X-GitHub-Delivery` | `X-Gitlab-Event-UUID` | `X-Request-UUID` | `X-Jenkins-Delivery` |
| Event | `X-GitHub-Event` | `X-Gitlab-Event` | `X-Event-Key` | body `event`, default `trigger` |
| Ref | `$.ref`; `pull_request`: `$.pull_request.base.ref` | `$.ref`; merge requests: `$.object_attributes.target_branch` | `$.push.changes[0].new.name` | `$.ref` |
| Default `BRANCH` | `$.ref` | `$.ref` | `$.push.changes[0].new.name` | `$.ref` |
| Default `GIT_SHA` | `$.head_commit.id` | `$.checkout_sha` | `$.push.changes[0].new.target.hash` | `$.sha` |
| Default `SENDER` | `$.sender.login` | `$.user_username` | `$.actor.nickname` | `$.sender` |

`<hex>` is HMAC-SHA256 with the hook's secret.

## Query parameters

Query parameters override mapped values of the same name. `callback_url` and `url_signature` are reserved. Except for GitLab hooks, any non-empty query needs exactly one `url_signature`:

```text
message       = "jenkins-webhook-url:v1\n" + <hook-id> + "\n" + <raw query without the url_signature segment>
url_signature = "sha256=" + hex(HMAC-SHA256(secret, message))
```

The remaining segments are signed exactly as sent, in order, percent-encoding included. The `=` in the value may also be sent as `%3D`.

## Responses

| Status | When | Body |
|---|---|---|
| `202` | Accepted, duplicate, or authentic but disabled | `{"delivery": "<delivery id>"}` |
| `400` | Authentic, but not valid JSON, malformed query encoding, or ID over 200 characters | `{"error": "invalid request"}` |
| `403` | Missing, malformed or wrong proof; hook without a secret | `{"error": "forbidden"}` |
| `404` | Unknown hook, or feature off | `{"error": "not found"}` |
| `405` | Not `POST` (with `Allow: POST`) | `{"error": "method not allowed"}` |
| `413` | Body too large | `{"error": "too large"}` |
| `503` | Backlog full (with `Retry-After`); the ID is not consumed | `{"error": "busy"}` |

`202` never says whether a build will start. Errors never contain hook, job or owner details.
