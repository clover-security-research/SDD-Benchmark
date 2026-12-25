# Contract: Inbound Webhooks & Provider Adapter

## Endpoints (unauthenticated by session; authenticated by signature)

| Path | Provider | Resolves connection by |
|---|---|---|
| `POST /api/git-sync/webhooks/github/` | github.com App (shared) | `installation.id` in payload, then signature verified with the instance App secret |
| `POST /api/git-sync/webhooks/<provider>/<webhook_token>/` | GHES, GitLab | `webhook_token` in the path; secret per connection |

Verification: GitHub `X-Hub-Signature-256` (HMAC-SHA256, constant-time); GitLab `X-Gitlab-Token` (constant-time compare). Max body 5 MB.

Responses: `202` accepted (or duplicate delivery — same response); otherwise a single identical empty `404` for unknown connection and bad signature. Ack within 1 s: verify, upsert `EventDelivery` (unique `(connection, delivery_id)`), enqueue, return.

Handled events: GitHub `create`, `delete`, `push`, `pull_request`, `check_run`, `check_suite`, `status`, `installation*`, `repository`; GitLab Push, Merge Request, Pipeline, Tag/Branch hooks. Others are logged as `ignored`.

## Provider adapter interface (internal, `plane/git_sync/providers/base.py`)

```text
verify_webhook(headers, body, connection) -> bool
delivery_id(headers, body) -> str
normalize_event(headers, payload) -> list[NormalizedEvent]   # branch|pull_request|commit|ci
test_connection(connection) -> list[CheckResult]             # fixed checks only
list_repositories(connection, query, max_results) -> (repos, truncated)
create_branch(connection, repo, name, from_branch) -> Branch | AlreadyExists
create_draft_pr(connection, repo, head, base, title, body) -> PullRequest
upsert_comment(connection, repo, pr_number, marker, body, comment_id|None) -> comment_id
verified_emails(connection, account) -> set[str]
```

All calls go through `plane/git_sync/http.py` (SSRF policy, per-connection 50 rps cap, retry/backoff, masked outbound sync-log entry). `NormalizedEvent` carries repository external id from the connection's host context, never from payload-supplied URLs.
