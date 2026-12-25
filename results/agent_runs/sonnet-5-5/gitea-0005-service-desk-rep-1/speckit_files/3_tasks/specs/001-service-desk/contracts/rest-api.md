# REST API contract (`/api/v1`)

Authenticated like other repo endpoints (token scopes `read:repository`/`write:repository`). All endpoints require the caller to be an agent of the desk, except where noted. Responses for non-agents are `404` so desks are not disclosed. Annotated for swagger (`make generate-swagger`).

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/desk` | Desk config (get) | 200 `DeskConfig` |
| PATCH | `/repos/{owner}/{repo}/desk` | Update config (repo admin); `enabled`, `auto_reply_template`, `web_form_enabled`, `download_images` | 200 |
| GET | `/repos/{owner}/{repo}/desk/requests` | List requests; query `filter=unassigned\|mine\|waiting\|escalated`, `state`, `page`, `limit` | 200 `[]DeskRequest` |
| GET | `/repos/{owner}/{repo}/desk/requests/{index}/participants` | List participants | 200 |
| POST | `/repos/{owner}/{repo}/desk/requests/{index}/participants` | Add CC participant `{email,name}` | 201 |
| POST | `/repos/{owner}/{repo}/desk/requests/{index}/escalations` | Escalate `{repository: "owner/repo", summary}` | 201 `DeskEscalation` |

Existing issue/comment endpoints keep working and apply the visibility policy: non-agents get 404 for desk requests and never see internal notes; agents see a `desk_kind` field on comments.

## Schemas

- `DeskConfig`: `enabled`, `auto_reply_template`, `web_form_enabled`, `download_images`, `desk_address` (agents only).
- `DeskRequest`: `index`, `title`, `state`, `source`, `reporter {name,email}`, `waiting_on_customer`, `escalations []`, `assignees`, `labels`, `updated_at`.
- `DeskEscalation`: `repository`, `issue_index`, `title`, `state`, `url` (no content beyond that).

## Errors

`403` non-agent with repo read access to the unit; `404` hidden; `422` escalation to a repository of another owner, archived, or issues disabled (message names the reason, nothing created).
