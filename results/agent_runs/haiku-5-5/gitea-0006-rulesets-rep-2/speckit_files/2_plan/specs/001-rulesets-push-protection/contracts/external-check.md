# Contract: External Check Service

The HTTP contract that Gitea uses to call a repository's external check (spec User Story 7, FR-025 to FR-029). Gitea is the client. The check service is implemented by the repository's operator.

## Request

Gitea sends one `POST` per push to a targeted ref and per pull request head update.

```http
POST <check url>
Content-Type: application/json
User-Agent: Gitea
X-Gitea-Ruleset-Check: <check name>
X-Gitea-Ruleset-Timestamp: <unix seconds>
X-Gitea-Ruleset-Signature: sha256=<hex>
```

Body:

```json
{
  "event": "push | pull_request",
  "repository": "<owner>/<name>",
  "ref": "refs/heads/main",
  "old_commit": "<sha or null for a new ref>",
  "new_commit": "<sha>",
  "pull_request_index": 12,
  "actor": "<username>"
}
```

- `pull_request_index` appears only for `event: pull_request`.
- `old_commit` is `null` for a new ref or a new pull request head.
- The sample request from Test connection uses `event: "test"` and `new_commit` set to all zeros.

### Signature

`X-Gitea-Ruleset-Signature` is `sha256=` followed by the hex HMAC-SHA256 of the string `<timestamp>.<raw body>`, keyed with the check's shared secret. The receiver should reject a timestamp more than 5 minutes from its own clock, which limits replay.

## Response handling

| Response | Commit status | Detail shown |
|---|---|---|
| 2xx with a parseable body | `success` | Body summary if present, otherwise the status line |
| 2xx with a body that cannot be parsed | `failure` | First 1 KB of the body (FR-027) |
| Non-2xx | `failure` | First 1 KB of the body (FR-027) |
| Timeout after 10 s on each of up to 4 attempts (1 try plus 3 retries with backoff) | `failure` | "Check did not respond" |
| Connection error after retries | `failure` | "Check unreachable" |

Parsing: the body must be a JSON object with an optional `state` field. `"success"` or `"failure"` are the only accepted values; any other value, a non-object or invalid JSON is a parse failure. Without a `state` field, a 2xx response is `success`.

Redirects: up to 5 are followed (spec scenario 5).

The commit status context is `ruleset/<name>`. Its target URL links to the Rule Insights entry for the evaluation.

## Test connection

`POST` from the repository settings UI sends the same request with `event: "test"`. The UI shows the response status and the first 4 KB of the body. The shared secret is not returned.

## Limits

- Only HTTP and HTTPS URLs are accepted.
- Response bodies are read up to 4 KB; anything beyond is discarded.
- Operators can disable external checks with the `[ruleset]` section; when disabled, requests are not sent and required external checks stay pending, which blocks merges.
