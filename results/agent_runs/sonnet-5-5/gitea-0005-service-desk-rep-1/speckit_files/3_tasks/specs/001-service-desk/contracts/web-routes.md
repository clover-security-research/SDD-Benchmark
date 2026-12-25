# Web routes contract

## Agent area (signed in, agent of the desk; otherwise 404)

| Route | Purpose |
|---|---|
| `GET /{owner}/{repo}/desk` | Queue with filters `?filter=unassigned\|mine\|waiting\|escalated`, columns reporter, last activity, assignee, labels |
| `GET /{owner}/{repo}/desk/{index}` | Request view (header, public replies, internal notes marked distinctly, escalations) |
| `POST /{owner}/{repo}/desk/{index}/comment` | Body `content`, `kind=public\|internal`; quick-action lines applied after save |
| `POST /{owner}/{repo}/desk/{index}/escalate` | `repository`, `summary` |
| `POST /{owner}/{repo}/desk/{index}/anonymize` | Anonymize reporter details (agent or admin) |
| `GET/POST /{owner}/{repo}/settings/desk` | Enable/disable, agent teams (via unit permission), auto-reply, form toggle, images toggle |

## Account area

| Route | Purpose |
|---|---|
| `GET /user/requests` | **My requests**: requests where a verified address of the viewer is reporter or CC; links go to the portal-style request page, not to the repository |

## Public area (no Gitea sign-in; all 404 when `[service_desk] ENABLED=false`)

| Route | Purpose |
|---|---|
| `GET/POST /portal` | Email form; POST always renders the same confirmation, rate limited |
| `GET /portal/signin/{token}` | Validates link, sets portal session cookie, redirects to `/portal/requests`; expired/revoked shows a re-request offer |
| `GET /portal/requests`, `GET /portal/requests/{desk-id}/{index}` | List and view (public replies, attachments only) |
| `POST /portal/requests/{desk-id}/{index}/reply` | Reply and uploads |
| `GET/POST /{owner}/{repo}/desk/new` | Web form; 404 when the form is disabled; captcha and rate limits apply |

All POSTs carry the CSRF token; the portal session cookie is `SameSite=Lax`, `HttpOnly`, and separate from the Gitea session.
