# Contract: Calls Plane makes to code hosts

Code: `plane/utils/git_sync/outbound.py` (transport + policy + logging) and `plane/utils/git_sync/providers/{base,github,gitlab}.py` (provider adapters). No other module in Git Sync may import `requests`, `urllib3`, `httpx` or `plane.utils.url_security` directly; a unit test greps for it.

## Transport guarantees (every call)

| Guarantee | Requirement |
|---|---|
| Destination policy on the **connected address**: never loopback / link-local / metadata; private only if self-managed and trusted by the instance admin; pinned to the validated IP | FR-004 |
| TLS verification always on; optional per-connection CA bundle; plain HTTP only with the stored acknowledgement | FR-003, FR-005 |
| Credentials attached only when the request origin equals `connection.credential_origin` | FR-010 |
| Redirects: ≤ 3, same origin only, re-validated per hop; `Link: rel="next"` followed only on the same origin | Edge case "Redirects and pagination" |
| No ambient proxy, `.netrc` or environment credentials (`trust_env=False`) | existing behaviour |
| Timeouts: connect 5 s, read 20 s; response bodies read with a 5 MB cap | |
| ≤ 50 requests/second per connection; back-off on `429`/`5xx`/secondary rate limits | FR-057 |
| One `GitOutboundCall` row per attempt, built from redacted values | FR-050, FR-051 |

## Provider adapter interface

```text
class Provider(Protocol):
    def check(self) -> list[CheckResult]                       # version + account/installation (FR-006)
    def get_account(self) -> Account
    def list_repositories(self, search, cursor) -> Page[Repo]  # browser (FR-020)
    def get_repository(self, external_id) -> Repo | None       # access proof for linking (FR-021)
    def register_webhook(self, url, secret, repo=None) -> HookRef | ManualSetup
    def remove_webhook(self, hook) -> None
    def get_repo_permission(self, repo, account) -> bool       # write access (FR-038)
    def get_account_attested_email(self, account) -> str | None  # (FR-039 rule 2)
    def create_branch(self, repo, name, from_ref) -> Branch
    def create_draft_pull_request(self, repo, head, base, title) -> PullRequest
    def upsert_comment(self, repo, pr_number, comment_id, body) -> str
    def parse_event(self, event_type, payload) -> list[NormalizedEvent]   # pure, no I/O
```

`parse_event` returns provider-neutral events (`BranchCreated`, `BranchDeleted`, `PullRequestChanged`, `CommitsPushed`, `CiStatusChanged`, `RepositoryChanged`); everything downstream is provider-agnostic.

## Endpoints used

| Operation | GitHub (github.com: `https://api.github.com`; GHES: `<base>/api/v3`) | GitLab (`<base>/api/v4`) |
|---|---|---|
| Version check | `GET /meta` | `GET /version` |
| Account check | `GET /app` + `GET /app/installations/{id}` | `GET /groups/{id}` or `GET /user` |
| Installation token | `POST /app/installations/{id}/access_tokens` | — |
| Installation proof | `GET /user/installations` (user token, discarded) | — |
| List repositories | `GET /installation/repositories`; `GET /user/repos` (personal) | `GET /groups/{id}/projects?include_subgroups=true&search=`; `GET /projects?membership=true` (personal) |
| Get repository | `GET /repositories/{id}` | `GET /projects/{id}` |
| Register webhook | `PATCH /app/hook/config` (GHES app); `POST /repos/{o}/{r}/hooks` (personal) | `POST /groups/{id}/hooks`, else `POST /projects/{id}/hooks` |
| Write access | `GET /repos/{o}/{r}/collaborators/{login}/permission` | `GET /projects/{id}/members/all/{user_id}` |
| Attested e-mail | `GET /user/{id}` → `email` | `GET /users/{id}` → `public_email` |
| Create branch | `GET /repos/{o}/{r}/git/ref/heads/{default}` + `POST /repos/{o}/{r}/git/refs` | `POST /projects/{id}/repository/branches` |
| Draft PR | `POST /repos/{o}/{r}/pulls` (`draft: true`) | `POST /projects/{id}/merge_requests` (title prefixed `Draft:`) |
| Summary comment | `POST /repos/{o}/{r}/issues/{n}/comments`, `PATCH /repos/{o}/{r}/issues/comments/{id}` | `POST` / `PUT /projects/{id}/merge_requests/{iid}/notes[/{note_id}]` |
| OAuth (personal) | `<web>/login/oauth/authorize`, `POST <web>/login/oauth/access_token`, `GET /user` | `<base>/oauth/authorize`, `POST <base>/oauth/token`, `GET /user` |

Path parameters taken from stored data are percent-encoded; owner/repository names are never interpolated from request bodies.

## Summary comment body

```text
<!-- plane-git-sync:<pull_request_uuid> -->
**Plane work items**

| Work item | State | Priority | Assignees |
|---|---|---|---|
| [WEB-123](https://<WEB_URL>/<slug>/browse/WEB-123/) Fix login redirect | In Review | High | Ada L., Sam K. |
```

- Public or unknown-visibility repository without opt-in: a list of `[WEB-123](…)` links only (FR-044).
- More than 10 items: wrapped in `<details><summary>12 work items</summary>…</details>` (FR-047).
- All work-item text is escaped and mention-defused; no e-mail addresses; links point only to `WEB_URL` (FR-045).
- Items from projects that have not linked the repository never appear (FR-029).
