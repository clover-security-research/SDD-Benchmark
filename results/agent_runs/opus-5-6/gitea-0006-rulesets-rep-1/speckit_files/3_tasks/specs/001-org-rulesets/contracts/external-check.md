# Contract: External check service

## Request

`POST` to the configured URL, `Content-Type: application/json`.

| Header | Value |
|---|---|
| `X-Gitea-Signature` | hex HMAC-SHA-256 of the raw body, keyed with the shared secret |
| `X-Gitea-Event` | `ruleset_check` |
| `X-Gitea-Delivery` | unique per attempt |

```json
{
  "repository": {"id": 3, "full_name": "acme/api", "…": "as in webhooks"},
  "ref": "refs/heads/main",
  "before": "<commit>",
  "after": "<commit>",
  "pull_request": {"number": 12, "…": "as in webhooks"},
  "pusher": {"login": "dana", "…": "as in webhooks"}
}
```

- `ref` is the protected target. The result applies to `after`.
- For a pull request, `after` is its head and `before` the previous head, or the merge base when opened. `pull_request` is `null` for pushes and tags.
- **Test connection** sends the same shape with zero commits and event `ruleset_check_test`; its result is not recorded.

## Response

Any 2xx status with a JSON body of at most 1 MB:

```json
{"state": "success", "description": "All policies satisfied", "target_url": "https://policy.example.com/runs/42"}
```

- `state` is required: `success`, `failure` or `pending`.
- `description` is cut to 255 characters and shown as plain text.
- `target_url` must be http(s), otherwise it is dropped.

## Behavior

| Situation | Result |
|---|---|
| `success` / `failure` | recorded |
| `pending` | same request repeated from 30 s, doubling to 30 min; `failure` after 24 hours |
| Connection error, timeout, 429, 5xx | up to 3 retries (10 s, 30 s, 90 s), then `failure` |
| Other non-2xx, invalid body or state | `failure` |
| Address denied by the outbound policy, or more than 5 redirects, or https→http redirect | `failure`, no request to that address |

Redirects re-send the same signed `POST`. The policy applies to each address actually connected to. A re-run repeats the request, so services should treat requests as repeatable.
