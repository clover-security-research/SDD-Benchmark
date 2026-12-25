# Contract: External check protocol

What Gitea sends to an external check service and what it expects back.

## Request

`POST <check URL>`, sent for every pull request head update and every push to a ref targeted by a ruleset that requires the check, and by *Test connection*.

Headers:

| Header | Value |
|--------|-------|
| `Content-Type` | `application/json` |
| `X-Gitea-Event` | `external_check` |
| `X-Gitea-Delivery` | unique ID of this attempt |
| `X-Gitea-Signature` | hex HMAC-SHA256 of the body with the shared secret |

Body:

```json
{
  "check": {"id": 3, "name": "policy-gate"},
  "repository": {"id": 5, "full_name": "acme/api"},
  "ref": "refs/heads/feature-x",
  "commit_sha": "…",
  "pull_request": {"index": 42, "base": "main"},
  "sample": false
}
```

`pull_request` is `null` for a push. `sample` is `true` for *Test connection*, whose commit is the default branch head.

## Response

A status `2xx` with a JSON body:

```json
{"state": "success"}
```

`state` is `success` or `failure`. Other fields are ignored.

## Result

| Answer | Recorded as |
|--------|-------------|
| `2xx`, `state: success` | `success` |
| `2xx`, `state: failure` | `failure` |
| other status, unreadable body, no answer within the timeout | retried 3 times, then `failure` |
| destination refused by the outbound request policy | `failure`, nothing is sent |

The result becomes commit status `ruleset/<name>` on the commit with a generic description. While attempts are running the status is `pending`, which does not satisfy *Require status checks*.

## Network rules

- The destination, and each of at most 5 redirect hops, must be permitted by the outbound request policy that governs webhooks (`[security] EGRESS_MODE`, `[webhook] ALLOWED_HOST_LIST`). The address is checked when the connection is made.
- Timeout per attempt: the check's timeout, at most `[rulesets] EXTERNAL_CHECK_TIMEOUT`.
- Gitea reads at most 4 KB of the response.
