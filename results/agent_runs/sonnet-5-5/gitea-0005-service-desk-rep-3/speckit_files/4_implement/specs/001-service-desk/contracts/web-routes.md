# Contract: Web routes

## Agent area (login required, agent permission)

| Route | Purpose |
|-------|---------|
| `GET /{owner}/{repo}/service-desk` | Desk tab: queue with filters (unassigned, mine, waiting on customer, escalated) and counters |
| `GET /{owner}/{repo}/service-desk/{index}` | Request page: public history, internal notes, participants, escalations |
| `POST …/{index}/comment` | Public reply or internal note (`internal=1`); quick actions processed on save |
| `POST …/{index}/participants` / `…/participants/{id}/delete` | Add/remove participants |
| `POST …/{index}/escalate` | Escalate with target repo and summary |
| `GET/POST /{owner}/{repo}/settings/service-desk` | Desk admin settings (enable, teams, auto-reply, web form, image download) |
| `GET /user/requests` (dashboard "My requests") | Requests created under the signed-in account |

## Public (no Gitea login)

| Route | Purpose |
|-------|---------|
| `GET/POST /{owner}/{repo}/service-desk/new` | Web form (404 if disabled), captcha applied |
| `GET/POST /service-desk/portal` | Enter email, always the same response |
| `GET /service-desk/portal/login/{token}` | Single-use link, sets portal session |
| `GET /service-desk/portal/requests` | Participant's requests across desks |
| `GET /service-desk/portal/requests/{owner}/{repo}/{index}` | Public history; 404 for non-participants |
| `POST` same path `/comment` | Reply with attachments (public comment) |

Public routes use CSRF protection and their own rate limits and ignore any Gitea session for authorization.
