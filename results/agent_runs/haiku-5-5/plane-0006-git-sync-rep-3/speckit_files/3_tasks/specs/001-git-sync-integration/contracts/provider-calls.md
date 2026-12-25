# Contract: Outbound provider calls

**Feature**: 001-git-sync-integration | **Implemented in**: `apps/api/plane/git_sync/providers/` and
`apps/api/plane/git_sync/http.py` | **Used by**: connection test, repository browser, link creation, comment
updates, branch and draft-PR actions, log replay, and the sweep task.

This contract defines what Plane sends to code hosts and how it behaves when they misbehave. It is the basis for
the sync log (FR-045) and the retry rules (FR-039).

## Provider adapter interface

Each provider implements the same protocol (research R1). Names are illustrative of the contract; the Python
signatures are finalised during implementation.

| Operation | Input | Output | GitHub | GitLab |
|-----------|-------|--------|--------|--------|
| `verify_connection` | connection | checks list (see app-api test endpoint) | `GET /meta` (GHES `/api/v3/meta`), `GET /user` or installation token check | `GET /api/v4/version`, `GET /api/v4/groups?min_access_level=10` |
| `list_repositories` | connection, search, cursor | page of repos, `truncated` | `GET /installation/repositories` (app) or `GET /user/repos` (token), `per_page=100` | `GET /api/v4/projects?membership=true&search=...&simple=true&per_page=100` |
| `get_repository` | connection, repo id | repo | `GET /repositories/{id}` | `GET /api/v4/projects/{id}` |
| `list_pull_requests` | repo, state | PRs | `GET /repos/{full}/pulls?state=all` | `GET /api/v4/projects/{id}/merge_requests?state=all` |
| `list_commits` | repo, limit 20 | commits | `GET /repos/{full}/commits?per_page=20` | `GET /api/v4/projects/{id}/repository/commits?per_page=20` |
| `create_branch` | link, name | branch | `POST /repos/{full}/git/refs` from default branch SHA | `POST /api/v4/projects/{id}/repository/branches?branch=...&ref=default` |
| `create_draft_pr` | link, branch, title | PR | `POST /repos/{full}/pulls` with `draft: true` | `POST /api/v4/projects/{id}/merge_requests` with `Draft:` title prefix |
| `upsert_comment` | PR, body, stored comment id | comment id | `POST /repos/{full}/issues/{n}/comments` / `PATCH /repos/{full}/issues/comments/{id}` | `POST /api/v4/projects/{id}/merge_requests/{iid}/notes` / `PUT .../notes/{note_id}` |
| `get_comment` | PR, comment id | comment or 404 | `GET /repos/{full}/issues/comments/{id}` | `GET .../merge_requests/{iid}/notes/{note_id}` |

Pagination: follow `Link` (GitHub) and `X-Next-Page` / `Link` (GitLab). Stop at 5,000 items and mark `truncated`.

## Authentication

| Provider | Method | Header |
|----------|--------|--------|
| GitHub | Fine-grained or classic token | `Authorization: Bearer <token>` |
| GitHub | GitHub App installation token | `Authorization: Bearer <installation token>` minted from app JWT (RS256 with the app private key) |
| GitLab | Personal, group or project access token | `PRIVATE-TOKEN: <token>` |
| GitLab | OAuth (personal connections) | `Authorization: Bearer <access token>`; refresh on 401 |

Tokens are decrypted only inside the HTTP client for the duration of the call. They are never logged (R12).

## Transport rules (`GitSyncHttpClient`)

| Rule | Value | Source |
|------|-------|--------|
| Address validation | Resolve once, pin to the validated IP literal, keep original `Host` and SNI | R3, `plane.utils.url_security` |
| Allowed targets | Workspace connections: private, loopback and reserved ranges allowed. Personal connections: public hosts or explicit self-managed URL. Always blocked: link-local (`169.254.0.0/16`, `fe80::/10`), multicast, unspecified | R3 (**REVIEW**) |
| Redirects | Followed manually, max 5 hops, each hop re-validated and re-pinned; cross-host redirect drops auth headers | FR-039 |
| TLS | Verify certificates; use the connection's `ca_bundle` when set (FR-004). Disabling verification is not supported | FR-004 |
| Connect timeout | 5 s | R5 |
| Read timeout | 20 s | R5 |
| Total budget per call | 30 s including retries | R5 |
| Concurrency | Per-connection rate limit of 50 calls per second via Redis token bucket | FR-040 |
| User-Agent | `Plane-GitSync/<version>` (no user or workspace identifiers) | Privacy rule |

## Retry policy

| Condition | Retry? | Wait |
|-----------|--------|------|
| Network error, connect or read timeout | Yes | Exponential backoff: 2 s, 4 s, 8 s, 16 s; max 5 attempts |
| `429 Too Many Requests` | Yes | Honour `Retry-After` (seconds or HTTP date), or GitHub `X-RateLimit-Reset`, or GitLab `RateLimit-Reset`; cap 15 min |
| `500`, `502`, `503`, `504` | Yes | Backoff as above; honour `Retry-After` when present |
| GitHub secondary rate limit (`403` with `retry-after` or message containing "secondary rate limit") | Yes | Honour `retry-after`; minimum 60 s |
| `401` | No, mark connection `needs_reauthorization` (refresh once for OAuth) | n/a |
| `403` without rate-limit signal | No | n/a. Surface reason |
| `404` | No | n/a. Surface reason |
| `422` | No | n/a. Surface provider message (for example branch already exists) |
| Other `4xx` | No | n/a |

After the last attempt the event stays `failed` on the delivery (or the action fails for user-initiated calls) and every
attempt is in the sync log (Edge Cases, FR-045).

## Sync log record per call

Each attempt writes one `GitSyncLogEntry` (`kind=outbound`):

| Field | Captured | Redaction |
|-------|----------|-----------|
| `method` | yes | none |
| `url` | yes | query string and userinfo removed |
| `request_headers` | yes | `Authorization`, `PRIVATE-TOKEN`, `Cookie`, `X-Gitlab-Token`, `X-Hub-Signature*`, any name containing `token`, `secret`, `key` are `[redacted]` |
| `response_status` | yes | none |
| `response_headers` | yes | `Set-Cookie`, `Authorization` redacted |
| `duration_ms` | yes | none |
| `response_body_excerpt` | first 2,048 bytes, decoded as UTF-8 with replacement | Stored as-is. The body must not contain secrets echoed by the provider. Known echoed secrets are masked when found (token string match) |
| `result` | `success`, `retry`, or `failed` | none |

## Write permissions

- Comment writes need the connection to have comment permission. A 403 on comment write marks
  `GitSummaryComment.status = skipped_no_permission` and logs the failure. References and automation still run
  (Edge Cases).
- Branch and draft-PR creation use the link's connection. A personal connection is used only when the link itself was
  created through it (FR-035).

## Version pinning

GitHub REST API version header `X-GitHub-Api-Version: 2022-11-28`. GitLab API v4. These are set in one constant per adapter
so an upgrade is a one-line change.
