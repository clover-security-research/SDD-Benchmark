# Contract: Outbound Provider Calls & Summary Comment

**Feature**: `001-git-sync-integration` | Requirements: FR-005, FR-006, FR-035–FR-040, FR-042, FR-049, FR-050 | Research: [research.md](../research.md) R2–R5, R7, R13

## 1. Single egress path

Every request to a provider — Test connection, webhook registration, repository browsing, identity lookups, summary comments, create branch / draft PR, token exchange/revoke — MUST go through `plane.git_sync.http.GitProviderHttpClient.request(connection_or_draft, method, path_or_url, …)`. No other module may call `requests`/`httpx` for Git Sync. A unit test asserts this (import scan of `plane/git_sync/` and `bgtasks/git_sync_*`).

Client guarantees:

| Guarantee | Mechanism |
|---|---|
| Destination policy (FR-006) | `destination_policy.resolve(connection)` → `allowed_ips`, `blocked_ips`, trusted hosts; passed to `url_security` pinned fetch. Refusal raises `DestinationNotAllowed` **before** any socket is opened. |
| Address actually connected = address checked | IP-pinned connection from `plane.utils.url_security` (no second DNS lookup) |
| Redirects | followed manually, max 5, **same scheme/host/port only**, each hop re-validated; cross-host → stop, `error_kind=redirect_blocked` |
| TLS | always verified; per-connection CA bundle appended to certifi bundle |
| No ambient proxy | `trust_env=False`, proxies disabled (existing) |
| Timeouts | connect 5 s, read 15 s (Test connection: 10 s total per check) |
| Rate limit | 50 req/s per connection (Redis token bucket), FR-049 |
| Retry | 429, 403 with `Retry-After`/secondary-rate-limit message, 502/503/504, connection errors → back-off honoring `Retry-After`, `X-RateLimit-Reset`, `RateLimit-Reset`; max 5 attempts |
| Pagination | `Link: rel="next"` (GitHub) / `X-Next-Page` (GitLab), up to 5,000 items (FR-050) |
| Logging | one redacted `GitSyncLogEntry` per attempt (method, redacted URL, redacted request/response headers, status, duration, ≤2 KB redacted body) |
| Body size | responses read with `read_capped_body` (2 MB max for JSON APIs) |

## 2. Test connection checks (FR-005)

| Provider | Check `version` | Check `group` / `installation` |
|---|---|---|
| GitHub.com | `GET https://api.github.com/meta` | `GET /app/installations/{installation_id}` (App JWT) |
| GHES | `GET <base>/api/v3/meta` | `GET <base>/api/v3/app/installations/{installation_id}` (App JWT) |
| GitLab | `GET <base>/api/v4/version` (token) | `GET <base>/api/v4/groups/{url-encoded group_path}` (token) or `GET /user` for personal tokens |

Each check result: `{name, method, url (redacted), status, elapsed_ms, body_excerpt (≤2048 B, redacted incl. echoed credentials), ok, error_kind}`. `error_kind` lets the admin distinguish: `destination_not_allowed`, `dns`, `tls`, `timeout`, `connection_refused`, `redirect_blocked` (SSO interstitial / proxy redirect), `auth_failed` (401/403), `not_json` (HTML page from SSO/proxy), `http_error`.

## 3. Webhook auto-registration (FR-007)

- GitLab: `POST /api/v4/groups/:id/hooks` with `url`, `token=<secret>`, `push_events`, `merge_requests_events`, `pipeline_events`, `enable_ssl_verification=true`; rotate → `PUT …/hooks/:hook_id`. 403/404 → `webhook_registration=manual`.
- GHES / github.com: webhooks are configured on the GitHub App itself (no per-repo hook); GHES admin is shown the URL+secret to paste into the App settings.

## 4. PR summary comment (FR-035–FR-037)

- Endpoints: GitHub `POST/PATCH /repos/{owner}/{repo}/issues/{number}/comments[/{id}]`; GitLab `POST/PUT /projects/:id/merge_requests/:iid/notes[/:note_id]`.
- Sent with the connection of the link that made the PR eligible (oldest active link in the workspace for that repository if several).
- One comment per `(pull_request, workspace)`; content hash compared before editing; 404 on edit → recreate once per content hash (`recreated_for_hash`), never loops.
- Workspace switch off → no create/edit; existing comments untouched.
- Body (Markdown), hidden marker first line `<!-- plane-git-sync:<workspace_id> -->`:

  Private repository, or public with `show_details_publicly=true` on the item's link:

  ```markdown
  **Plane** work items
  | Item | Title | State | Priority | Assignees |
  |---|---|---|---|---|
  | [WEB-123](https://plane.example.com/acme/browse/WEB-123/) | Fix login redirect | In Review | High | Ana Ribeiro |
  ```

  Public/internal repository without opt-in: `**Plane** work items: [SDK-88](…)` (identifier + link only).

  More than 10 items: table wrapped in `<details><summary>N work items</summary>…</details>`.
- Only eligible items (project has the repository linked, FR-036); text is Markdown-escaped (titles cannot inject links/mentions; `@` → `@​`).

## 5. Actions (FR-038–FR-040)

| Action | GitHub | GitLab |
|---|---|---|
| Resolve default branch head | `GET /repos/{o}/{r}/git/ref/heads/{default}` | `GET /projects/:id/repository/branches/:default` |
| Check branch exists | `GET /repos/{o}/{r}/git/ref/heads/{name}` → 200 = exists | `GET /projects/:id/repository/branches/:name` |
| Create branch | `POST /repos/{o}/{r}/git/refs` (`refs/heads/{name}`, sha) — 422 "Reference already exists" → `GIT_SYNC_BRANCH_EXISTS` | `POST /projects/:id/repository/branches` — 400 "already exists" → same |
| Draft PR | `POST /repos/{o}/{r}/pulls` `{draft: true}` | `POST /projects/:id/merge_requests` with title prefixed `Draft: ` |

Branch name: `<identifier lower>-<slug(title)>`, ASCII (NFKD + strip), `[a-z0-9-]`, collapsed dashes, no leading/trailing `-`, no `..`, not ending `.lock`, ≤ 100 chars. Personal-connection links: UI states "Performed as @<login>" (FR-039). Rate limits: 10/min per user, 60/min per connection (DRF throttle + Redis).

## 6. Credential handling in calls

- GitHub App: JWT (RS256, `iat-60s`, `exp+9m`) → installation token cached in Redis encrypted (`encrypt_data`) until `expires_at-5m`.
- OAuth tokens refreshed with `refresh_token` on 401 once; failure → connection `needs_reauthorization`.
- 401/403 that indicates revoked credential → `needs_reauthorization` + `status_message`; affected actions return `422 GIT_SYNC_PROVIDER_REJECTED`.
