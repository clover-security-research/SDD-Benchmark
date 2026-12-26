# Contract: Provider adapter

Internal interface in `apps/api/plane/utils/git_sync/providers/`. Views and tasks use only this interface; only `http.py` opens connections to a provider.

## Obtaining a client

`get_usable_connection(connection_id, *, workspace_id, repository_external_id=None) -> ProviderClient`

Raises `ConnectionNotUsable` unless Git Sync is on, the connection is `active` and in the workspace, the host passes the instance policy, and, for a personal connection, the owner is eligible and the repository is shared (R9). It is called for each unit of work; clients are not stored.

## Operations

| Operation | GitHub | GitLab |
|---|---|---|
| `test()` | `GET /meta` (Enterprise Server), App or installation check | `GET /version`, group or user check |
| `get_account()` | installation or user | group or user |
| `list_repositories(search, cursor)` | installation or user repositories | group or member projects |
| `get_repository(id)` | by ID, so renames keep working | by ID |
| `get_pull_request(repo, number)` | | |
| `get_ci_status(repo, sha)` | check runs and combined status | latest pipeline |
| `has_write_access(repo, account)` | collaborator permission | member access level 30 or more |
| `get_verified_email(account)` | R12 | R12 |
| `list_commits(repo, before, after)` | compare | compare |
| `create_branch`, `create_draft_pull_request` | | title prefixed `Draft: ` |
| `create_comment`, `update_comment`, `delete_comment`, `find_own_comments` | PR conversation comments | MR notes |
| `register_webhook`, `check_webhook`, `remove_webhook` | R7 | R7 |

`test()` accepts no path from the caller. Path segments and query values are always encoded by the client.

`parse_event(event_type, payload) -> NormalizedEvent | None` is a pure function without network access, tested with recorded payloads.

## GitHub App permissions

Metadata read; Contents write; Pull requests write; Checks read; Commit statuses read; Members read (organization).

## HTTP client guarantees

1. Address policy, pinning, redirects and credentials as in research R1.
2. At most 50 requests per second per connection (Redis token bucket). `Retry-After` and provider rate-limit headers pause that connection only.
3. One masked `GitSyncLog` entry per request, including failures.
4. Retries: `GET` up to 3 times on connection errors, 429 and 5xx. Writes are retried by their task after checking whether the first attempt succeeded.
5. `401` marks the connection `needs_reauthorization` after one token refresh. `403` and `404` do not.

## Errors

`GitSyncError(code, retryable)`: `DestinationNotAllowed`, `ConnectionNotUsable`, `AuthenticationFailed`, `PermissionDenied`, `NotFound`, `RateLimited(retry_at)`, `ProviderUnavailable`, `InvalidResponse`. They carry no headers, body or credential and are raised `from None`.
