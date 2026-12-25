# Contract: Delivery Endpoint

```text
POST <Jenkins URL>/webhook/<hook-id>/[?<parameters>&jenkins_signature=sha256=<hex>]
```

The trailing slash is optional; there is no redirect. No login or crumb is needed. Cookies and `Authorization` are ignored.

**Body**: up to 5 MB of JSON. The GitHub preset also accepts `application/x-www-form-urlencoded` with the JSON in `payload`; other form fields are ignored.

## Authentication

HMACs are lower-case hex HMAC-SHA256 of the exact body bytes, keyed with the hook's secret. For a form-encoded body, these are the bytes before decoding.

| Preset | Required header |
|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hmac>` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hmac>` |
| GitLab | `X-Gitlab-Token: <secret>` |
| Generic | `X-Jenkins-Signature: sha256=<hmac>` |

A repeated authentication header is refused.

## Query string

Query parameters set build parameters and `callback_url`, and take precedence over the body. The first value of a repeated name is used.

For GitHub, Bitbucket Cloud and Generic hooks, a non-empty query must end with a signature:

```text
jenkins_signature=sha256=HMAC-SHA256(secret, "jenkins-webhook-query-v1" + "\n" + <raw query before "&jenkins_signature=">)
```

```bash
QUERY='ENV=prod-eu'
SIG=$(printf 'jenkins-webhook-query-v1\n%s' "$QUERY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
URL="$JENKINS_URL/webhook/$HOOK_ID/?$QUERY&jenkins_signature=sha256=$SIG"
```

- The text is signed exactly as sent, without decoding.
- `jenkins_signature` must appear once, last. Otherwise the call is `403`.
- A body beginning with `jenkins-webhook-query-v1` and a newline is `403`.
- GitLab hooks do not need the signature. If present, it is ignored and not stored.

## Responses

| Status | When | Body |
|---|---|---|
| `202` | Stored; also for disabled hooks and duplicates | `{"delivery": "<id>"}` |
| `400` | Unusable delivery ID | `{"error": "…"}` |
| `403` | Missing or wrong proof, whether or not the hook is enabled | `{"error": "…"}` |
| `404` | Unknown hook, or feature switched off | `{"error": "…"}` |
| `405` | Not `POST`; includes `Allow: POST` | `{"error": "…"}` |
| `413` | Body over 5 MB | `{"error": "…"}` |
| `503` | Backlog full, delivery cannot be stored, or Jenkins starting or stopping; includes `Retry-After` | `{"error": "…"}` |

Error text never says which part of the proof was wrong. Filtering and JSON errors happen after the `202` and are visible only in the history.

## Presets

### Events and delivery IDs

| Preset | Event from | Delivery ID from (first present) | Events offered |
|---|---|---|---|
| GitHub | `X-GitHub-Event` | `X-GitHub-Delivery` | `push`, `pull_request`, `release`, `create` |
| GitLab | `X-Gitlab-Event` | `webhook-id`, `Idempotency-Key`, `X-Gitlab-Event-UUID` | `Push Hook`, `Tag Push Hook`, `Merge Request Hook`, `Release Hook` |
| Bitbucket Cloud | `X-Event-Key` | `X-Request-UUID` | `repo:push`, `pullrequest:created`, `pullrequest:updated`, `pullrequest:fulfilled` |
| Generic | body `$.event`, else `trigger` | `X-Jenkins-Delivery` | Free text |

If no ID is sent, Jenkins generates a UUID.

### Refs and default mappings

"Short" removes `refs/heads/` or `refs/tags/`.

| Preset and event | Ref for the pattern | `BRANCH` | `GIT_SHA` | `SENDER` |
|---|---|---|---|---|
| GitHub `push` | `$.ref` | Short `$.ref` | `$.after` | `$.sender.login` |
| GitHub `pull_request` | `refs/heads/` + `$.pull_request.base.ref` | `$.pull_request.head.ref` | `$.pull_request.head.sha` | `$.sender.login` |
| GitHub `release` | `refs/tags/` + `$.release.tag_name` | `$.release.tag_name` | None | `$.sender.login` |
| GitHub `create` | From `$.ref_type` and `$.ref` | `$.ref` | None | `$.sender.login` |
| GitLab push, tag push | `$.ref` | Short `$.ref` | `$.checkout_sha` | `$.user_username` |
| GitLab merge request | `refs/heads/` + `$.object_attributes.target_branch` | `$.object_attributes.source_branch` | `$.object_attributes.last_commit.id` | `$.user.username` |
| GitLab release | `refs/tags/` + `$.tag` | `$.tag` | `$.commit.id` | None |
| Bitbucket `repo:push` | From `new.type` and `new.name` of the selected change | `new.name` | `new.target.hash` | `$.actor.nickname`, else `$.actor.display_name` |
| Bitbucket pull request | `refs/heads/` + `$.pullrequest.destination.branch.name` | `$.pullrequest.source.branch.name` | `$.pullrequest.source.commit.hash` (may be abbreviated) | As above |
| Generic | `$.ref` | Short `$.ref` | None | None |

"None" means unmapped, so the job's default applies. The GitLab release and Bitbucket actor fields were not confirmed in the documentation reviewed; check them with recorded sample payloads during implementation.

For `repo:push`, the selected change is the first in `$.push.changes` whose ref matches the pattern.

### Refs that are deleted

GitHub `deleted: true`, GitLab `after` all zeros, or Bitbucket pushes in which every matching change has `new: null` are `filtered`.

### Ref patterns

`*` matches within a path segment, `**` matches whole segments, `?` matches one character. Matching is case-sensitive and tries the full ref, then the short name. `main` and `refs/heads/main` both match a push to `main`.

### Mapping paths

`$`, `.name`, `[n]` and `['name']`. In quoted names, `\'` and `\\` are escapes. Filters, wildcards and `..` are not supported. A path to `null` or nothing is unmapped. Objects and arrays are passed as their original JSON text.
