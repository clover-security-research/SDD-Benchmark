# Contract: External check service

What the instance sends to a check service and how it reads the answer. Covers FR-024 to FR-029 and FR-031.

## Request

- **Method**: `POST` to the check URL.
- **Content-Type**: `application/json`.
- **Body** (JSON):

```json
{
  "repository": "owner/repo",
  "ref": "refs/heads/main",
  "before": "<old commit sha>",
  "after": "<new commit sha>",
  "pull_request": { "number": 12, "head": "<head sha>", "base": "main" },
  "pusher": "username"
}
```

  `pull_request` is present only for pull request head updates.

- **Signature**: header `X-Gitea-Ruleset-Signature: sha256=<hex>`, where `<hex>` is HMAC-SHA256 over the exact raw request body, keyed with the check's shared secret. The receiver must compare in constant time.
- **Redirects**: followed up to 5 times (FR-028).
- **Timeout**: 10 seconds by default, configurable per check (FR-028).
- **Retries**: on timeout or connection error, up to 3 retries with increasing delays before the result is recorded as failure (FR-029).
- **Network**: uses the instance's outbound settings for proxies. Private and internal addresses are allowed without instance configuration (FR-027, R6).

## Response

The service replies with JSON:

```json
{ "state": "success | failure | pending", "description": "short text", "target_url": "https://..." }
```

| Condition | Recorded state | Shown |
|---|---|---|
| 2xx, JSON with a valid `state` | `state` as sent | `description`, `target_url` |
| 2xx, `state: pending` | pending. Merge stays blocked until success (US6 scenario 4) | `description` |
| Non-2xx status | `failure` | First 1 KB of the body (FR-031) |
| 2xx, body not parseable or `state` missing or invalid | `failure` | First 1 KB of the body (edge case) |
| Unreachable, DNS failure, timeout after retries | `failure` | The error reason (edge case) |

## Commit status

Each result is written as a commit status on the new commit:

- **Context**: `ruleset/<check name>` (FR-024).
- **State**: `success`, `pending` or `failure`, mapped from the table above.
- **Description**: the service `description`, or the failure excerpt.
- **Target URL**: the service `target_url` when it is a valid `http` or `https` URL.

## Test connection

Sends one sample request built from the same contract, with the repository set to the repository of the check and `before`, `after` set to the zero object ID. Returns the status code and the first 4 KB of the body. The request completes within 15 seconds (SC-010).
