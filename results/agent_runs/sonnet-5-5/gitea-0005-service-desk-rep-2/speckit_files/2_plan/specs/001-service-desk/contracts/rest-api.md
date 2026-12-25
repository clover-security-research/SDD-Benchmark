# Contract: REST API (`/api/v1`)

Agent endpoints need a token with `read:repository`/`write:repository` scopes plus agent rights on the desk. A non-agent gets 404 (403 for config writes). Swagger is regenerated with `make generate-swagger`.

| Method and path | Who | Purpose |
|---|---|---|
| `GET /repos/{owner}/{repo}/desk/requests` | Agent | List requests. Query: `state`, `filter` (`unassigned`, `mine`, `waiting`, `escalated`), `q`, `page`, `limit` |
| `GET /repos/{owner}/{repo}/desk/requests/{index}/participants` | Agent | List participants |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/participants` | Agent | Add a CC participant `{email, name}`. They receive only future public replies. |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/escalate` | Agent | `{target: "owner/repo", summary}`. 422 if the target is not permitted. |
| `GET /repos/{owner}/{repo}/desk/config` | Repo admin | Read config |
| `PATCH /repos/{owner}/{repo}/desk/config` | Repo admin | Update config. Records audit events. |

## Shapes (summary)

- `DeskRequest`: `index`, `title`, `state`, `source`, `reporter {name, email}`, `assignees`, `labels`, `last_activity`, `waiting_on_customer`, `escalations [{repo, index, title, state}]`.
- `DeskParticipant`: `email`, `name`, `role`, `added_via`.
- `DeskConfig`: `enabled`, `agent_team_ids`, `ack_template`, `web_form_enabled`, `image_download`, `escalation_targets ["owner/repo"]`.

## Visibility rules for existing endpoints

The standard issue and comment endpoints, the issue search and the issue feeds never return desk requests or internal notes to non-agents. Agents see internal notes with `internal: true` on comments.
