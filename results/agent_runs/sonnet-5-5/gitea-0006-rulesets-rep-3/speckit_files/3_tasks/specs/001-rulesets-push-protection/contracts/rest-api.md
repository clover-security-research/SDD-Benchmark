# REST API contract (`/api/v1`, documented via swagger annotations)

Permissions mirror the web UI (FR-007). Org = org owner for write, org member with repo read for filtered reads. Repo = repo admin for write, repo read for read.

| Method & path | Purpose | Auth |
|---|---|---|
| `GET/POST /orgs/{org}/rulesets` | list/create org rulesets | owner (write), member (read) |
| `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` | manage | owner |
| `GET/POST /repos/{o}/{r}/rulesets` | list (includes inherited, `source: "organization"`) / create repo rulesets | read / admin |
| `GET/PATCH/DELETE /repos/{o}/{r}/rulesets/{id}` | inherited ones read-only (403 on write) | admin |
| `GET /repos/{o}/{r}/rulesets/insights` | evaluations; filters `ruleset`, `actor`, `outcome`, `branch`, paging | read (masked) |
| `GET /orgs/{org}/rulesets/insights` | org-wide, only readable repos | member |
| `GET /repos/{o}/{r}/rulesets/bypass-requests` | list requests | read |
| `POST /repos/{o}/{r}/rulesets/{id}/bypass-requests` | submit {branch, reason}; 422 if no reviewers | pusher with write |
| `POST /repos/{o}/{r}/rulesets/bypass-requests/{n}/decision` | {decision: approve|deny, comment}; 403 requester, 409 already decided | reviewer team member |
| `GET/POST/DELETE /repos/{o}/{r}/external-checks[/{id}]` | secret write-only | admin |
| `POST /repos/{o}/{r}/external-checks/{id}/test` | returns {status, body (≤4 KB)} | admin |

Ruleset JSON fields follow [data-model.md](../data-model.md). Findings in API output always carry `masked` only. Errors use the standard Gitea API error body.
