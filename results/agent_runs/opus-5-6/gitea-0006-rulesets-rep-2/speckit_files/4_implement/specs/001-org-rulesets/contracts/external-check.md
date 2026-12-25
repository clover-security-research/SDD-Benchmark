# Contract: External checks

## Request

`POST` to the configured address.

```http
Content-Type: application/json
X-Gitea-Signature: <hex HMAC-SHA256 of the raw body, keyed with the shared secret>
```

```json
{
  "repository": {"id": 5, "full_name": "acme/payments", "clone_url": "https://git.example.com/acme/payments.git", "html_url": "https://git.example.com/acme/payments"},
  "ref": "refs/heads/main",
  "before": "<commit>",
  "after": "<commit to judge>",
  "pull_request": {"number": 42, "html_url": "…", "base": "main", "head": "feature", "head_repository": "acme/payments"},
  "pusher": {"id": 3, "login": "dana"}
}
```

- For a pull request, `ref` is the base branch, `before` its current commit and `after` the head commit.
- For a push, `pull_request` is `null`. The call is made after the push is accepted.
- A connection test sends the default branch's current commit as both `before` and `after`, and stores nothing. In an organization, `repository` is `null` and the commits are zero IDs.
- The same commit may be sent more than once. Services should answer consistently.

## Response

Any 2xx status with:

```json
{"state": "success", "description": "All policies met", "target_url": "https://policy.example.com/runs/9"}
```

- `state`: `success`, `failure` or `pending`. Anything else is a failure.
- `description` is optional, shown as plain text and cut at 255 characters.
- `target_url` is optional. Values other than `http` or `https` are dropped.
- At most 64 KB is read.

## Behavior

| Situation | Result |
|---|---|
| Timeout (`EXTERNAL_CHECK_TIMEOUT`), connection error, non-2xx or unreadable body | Up to 3 retries, then `failure` |
| Address refused by the outbound policy | `failure` without retries; managers are told which setting the operator must change |
| Redirect to the same scheme, host and port | Followed, at most 5 |
| Any other redirect | `failure`; the target is not requested |
| `pending` | Asked again every minute until final, or `failure` after 60 minutes |
| Re-run by a user with write access | Result returns to `pending` until the new answer arrives |

The result is published as the commit status `ruleset/<name>` on `after`, in the repository that owns the ref. Merging and direct pushes are judged on Gitea's stored result, not on that status.
