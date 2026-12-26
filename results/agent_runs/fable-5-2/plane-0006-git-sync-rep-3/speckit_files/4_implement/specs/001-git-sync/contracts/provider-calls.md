# Contract: Outbound calls to GitHub and GitLab

What Plane sends to code hosts, and the rules every such call obeys. Endpoint paths are the providers' documented REST APIs as understood at planning time; confirm each against current documentation (and the minimum supported GHES / GitLab versions) during implementation.

## Rules for every call

1. Made only by `plane/utils/git_sync/http.py`, on behalf of exactly one `active` connection (or one unsaved connection during *Test connection*).
2. The destination policy runs on the addresses actually resolved, for every request, and the socket is pinned to a validated address (FR-003).
3. The target host is the connection's own host. Redirects and `Link: rel="next"` are followed only to the same origin; anything else ends the call with `redirect_to_other_host`. Credentials are never sent elsewhere (FR-004).
4. TLS certificates are always verified — against the system trust store plus the connection's CA bundle, if any (FR-002).
5. No ambient proxy, `.netrc` or environment credentials are used.
6. Timeouts: 5 s connect, 15 s read, 30 s overall. Bodies are read with a size cap.
7. At most 50 calls per second per connection; `429`/secondary-limit and 5xx responses are retried with back-off, honouring provider hints (FR-054).
8. Every call produces a sync-log entry with secrets masked before it is written (FR-046, FR-047).
9. `User-Agent: Plane-Git-Sync`. No workspace, user or work-item data is sent other than what the specific call needs.

## Credentials used

| Connection | Header |
|------------|--------|
| github.com / GHES app | `Authorization: Bearer <installation token>` — minted from an app JWT (RS256, ≤ 10 min), cached in Redis until shortly before expiry, never stored in the database |
| GitHub personal | `Authorization: Bearer <user token>` (refreshed when it expires) |
| GitLab token | `PRIVATE-TOKEN: <token>` |
| GitLab personal | `Authorization: Bearer <oauth token>` (refreshed when it expires) |

## Calls by purpose

| Purpose | GitHub (`<api>` = `https://api.github.com` or `<base>/api/v3`) | GitLab (`<api>` = `<base>/api/v4`) |
|---------|------|------|
| Test: version | `GET <api>/meta` | `GET <api>/version` |
| Test: account | `GET <api>/installation/repositories?per_page=1` (app) · `GET <api>/user` (personal) | `GET <api>/groups?min_access_level=…&per_page=1` or `GET <api>/user` |
| Verify installation belongs to the connecting user | `GET <api>/user/installations` (with that user's token) | — |
| OAuth token exchange / refresh | `POST <web>/login/oauth/access_token` | `POST <base>/oauth/token` |
| Browse repositories | `GET <api>/installation/repositories` · `GET <api>/user/repos` | `GET <api>/groups/:id/projects?include_subgroups=true&search=` · `GET <api>/projects?membership=true&search=` |
| Verify repository + rights at link time | `GET <api>/repositories/:id` | `GET <api>/projects/:id` |
| Register / remove webhook | `POST` / `DELETE <api>/repos/:owner/:repo/hooks[/:id]` (personal) — app and GHES hooks are app-level | `POST` / `DELETE <api>/groups/:id/hooks[/:id]` or `<api>/projects/:id/hooks[/:id]` |
| Re-read PR | `GET <api>/repos/:owner/:repo/pulls/:number` | `GET <api>/projects/:id/merge_requests/:iid` |
| CI status | `GET <api>/repos/:owner/:repo/commits/:sha/check-runs` (or combined status) | head pipeline from the MR response |
| Acting account: write access | `GET <api>/repos/:owner/:repo/collaborators/:login/permission` | `GET <api>/projects/:id/members/all/:user_id` |
| Acting account: verified e-mail | `GET <api>/user/:id` | `GET <api>/users/:id` |
| Summary comment create / edit | `POST <api>/repos/:owner/:repo/issues/:number/comments` · `PATCH …/issues/comments/:id` | `POST <api>/projects/:id/merge_requests/:iid/notes` · `PUT …/notes/:id` |
| Create branch | `GET …/git/ref/heads/:default` then `POST …/git/refs` | `POST <api>/projects/:id/repository/branches` |
| Open draft PR | `POST <api>/repos/:owner/:repo/pulls` with `draft: true` | `POST <api>/projects/:id/merge_requests` with a `Draft:` title |

## What Plane writes to the provider

Only: webhooks it registers, the single summary comment per PR and workspace, and branches / draft PRs a user explicitly requested. Summary-comment content is limited to identifier, title, state, priority, assignee display names and the Plane link of eligible work items, rendered as inert text (FR-039, FR-040).
