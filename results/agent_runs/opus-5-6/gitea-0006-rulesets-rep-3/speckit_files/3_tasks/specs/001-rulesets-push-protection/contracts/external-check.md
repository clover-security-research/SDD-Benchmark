# Contract: External Check Service

## Request

`POST` to the configured URL, `Content-Type: application/json`, 10 second timeout by default.

| Header | Value |
|---|---|
| `X-Gitea-Event` | `ruleset_check` |
| `X-Gitea-Delivery` | UUID, new for every attempt |
| `X-Gitea-Signature` | Hex HMAC-SHA256 of the body with the shared secret |
| `X-Hub-Signature-256` | `sha256=` followed by the same value |

```json
{
  "check": "policy-gate",
  "test": false,
  "repository": {"id": 5, "full_name": "acme/shop"},
  "ref": "refs/heads/main",
  "before": "…",
  "after": "…",
  "pull_request": {"number": 42, "head_ref": "feature", "html_url": "…"},
  "pusher": {"id": 3, "login": "sam"}
}
```

- `ref` is the target branch for a pull request, and `after` its head commit. `pull_request` is null for a direct push.
- A test sends `"test": true` with all-zero commits.

## Response

Any 2xx status with a JSON body of at most 64 KB:

```json
{"state": "success", "description": "3 policies passed", "target_url": "https://gate.example.com/r/1"}
```

`state` is `success`, `failure` or `pending`. The others are optional. `description` is cut to 255 characters and shown as plain text. A `target_url` that is not `http` or `https` is ignored.

| Response | Result |
|---|---|
| `pending` | Asked again every 60 seconds, `failure` after 1 hour |
| Timeout, connection error, 429, 5xx | Up to 3 retries after 5, 20 and 60 seconds, then `failure` |
| Other status, unparseable body or unknown state | `failure` at once |
| Address not permitted | `failure`, nothing sent |

At most 5 redirects are followed. Every hop is checked against the outbound rules. Signature headers are not sent to another scheme, host or port.

## When it is sent

- After a push to a covered ref, except deletions.
- When a pull request targeting a covered branch is opened, reopened, retargeted or gets a new head.
- On re-run.

Repository checks run for refs covered by any enabled ruleset. Organization checks run where an enabled organization ruleset requires them.

The result is shown as status `ruleset/<name>` or `ruleset/org/<name>` on the commit.
