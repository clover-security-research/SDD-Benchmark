# Contract: Provider adapter (`plane/git_sync/providers/base.py`)

Every call goes through `plane/git_sync/http.py` (pinned IP, destination policy, redaction, sync-log, rate limit).

```text
class ProviderAdapter:
    test_connection(connection) -> list[CheckResult]
    list_repositories(connection, search, limit=5000) -> (list[RepoInfo], truncated)
    get_repository(connection, provider_repo_id) -> RepoInfo      # access check for linking
    register_webhook(connection, repo_or_group, url, secret) -> bool
    parse_webhook(headers, body) -> NormalizedEvent | None
    verify_webhook(headers, body, secret) -> bool
    resolve_actor(connection, event) -> ActorInfo(account_id, verified_emails)
    create_branch(connection, repo, name, from_branch) -> BranchInfo
    create_pull_request(connection, repo, head, base, title, body, draft=True) -> PRInfo
    upsert_comment(connection, repo, pr_number, body, comment_id=None) -> comment_id
```

`NormalizedEvent`: `kind` (branch_created, pr_opened, pr_ready, pr_merged, pr_closed, pr_updated, push, ci_status, repo_deleted/renamed), repository ids, branch/PR/commit data, sender account id, closing-keyword text. Errors raise `ProviderError(kind=auth|not_found|rate_limited(retry_after)|unavailable)`; 429/5xx retried honoring wait hints.
