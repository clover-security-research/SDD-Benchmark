# Contract: External check protocol

Gitea → check service. One request per (check, repository, commit).

## Request

```http
POST <check URL>
Content-Type: application/json
User-Agent: Gitea
X-Gitea-Event: ruleset_check
X-Gitea-Delivery: <uuid>
X-Gitea-Signature: <hex HMAC-SHA256(body, shared secret)>
X-Hub-Signature-256: sha256=<same hex>
```

```json
{
  "check": "policy-gate",
  "test": false,
  "repository": { "id": 4, "full_name": "acme/api", "html_url": "https://gitea.example.com/acme/api", "default_branch": "main" },
  "ref": "refs/heads/feature-x",
  "sha": "1a2b3c4d…",
  "before": "0000…",
  "pull_request": { "number": 17, "html_url": "…", "base_ref": "refs/heads/main", "head_ref": "refs/heads/feature-x" },
  "sender": { "id": 3, "login": "alice" }
}
```

`pull_request` is `null` for direct pushes. **Test connection** sends the same shape with `"test": true` and sample values.

## Response

2xx with JSON:

```json
{ "state": "success", "description": "All policies passed", "target_url": "https://gate.bw.internal/runs/9" }
```

| Received | Recorded state |
|---|---|
| 2xx, `state` = `success` | `success` |
| 2xx, `state` = `failure` | `failure` |
| 2xx with unparsable JSON or another `state` | `failure` (first 1 KB kept as admin-only details) |
| 4xx | `failure`, no retry |
| 429, 5xx, timeout, connection error | retry after 2 s, 4 s, 8 s; status stays `pending` meanwhile; `failure` after the 3rd retry |
| Destination denied by egress policy (any hop) | `failure`, not sent, details carry the policy error |

`description` is truncated to 255 characters and `target_url` is accepted only for http(s). Redirects: at most 5, each hop must pass the policy.

## Commit status written by Gitea

`context = "ruleset/<name>"`, `state` as above, `description` from the response, `target_url = <repo>/rules/checks/<result id>`. Only Gitea's dispatcher can write this context.
