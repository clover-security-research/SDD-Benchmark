# Contract: REST API (`/api/v1`)

Permissions mirror the UI. Lists paginate (`page`, `limit`, `X-Total-Count`). Errors use `#/responses/error`. Structs live in `modules/structs/ruleset.go`.

| Method & path | Purpose | Who | Success |
|---|---|---|---|
| `GET /orgs/{org}/rulesets` / `POST` | list / create | read: org members; write: org owners | 200 / 201 |
| `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` | get / edit / delete | as above | 200 / 200 / 204 |
| `GET /repos/{owner}/{repo}/rulesets` | repo + inherited (flag `inherited`) | repo read (anonymous on public) | 200 |
| `POST /repos/{owner}/{repo}/rulesets`, `PATCH/DELETE .../{id}` | manage repo rulesets (inherited ones refused 403) | repo admin | 201 / 200 / 204 |
| `GET /repos/{owner}/{repo}/rulesets/insights` | evaluations; filters `ruleset`, `actor`, `outcome`, `branch`, `since`, `before` | repo read | 200 |
| `GET /orgs/{org}/rulesets/insights` | org view, only readable repos | org members | 200 |
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests` | list; filters `status`, `branch`, `ruleset` | repo read | 200 |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests` | body `{ruleset_id, ref, reason}`; only a rejected pusher | authenticated | 201 |
| `POST .../bypass-requests/{id}/decision` | body `{decision: approve|deny, comment}`; first wins (409 if decided), requester refused (403) | reviewer | 200 |
| `GET/POST /repos/{owner}/{repo}/external-checks`, `DELETE .../{name}` | secret write-only | repo admin | 200 / 201 / 204 |
| `POST /repos/{owner}/{repo}/external-checks/test` | `{url, secret}` → `{status, body}` (first 4 KB) | repo admin | 200 |

Ruleset JSON: `{id, name, enforcement, rules[], repository_targets[], ref_targets[], bypass_actors[], bypass_reviewers[]}`. Insights items never contain unmasked matches.
