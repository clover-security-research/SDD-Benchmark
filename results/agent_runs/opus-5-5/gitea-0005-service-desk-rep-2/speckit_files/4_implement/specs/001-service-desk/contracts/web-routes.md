# Contract: Web UI routes

Registered in `routers/web/web.go`. Every route returns 404 when `[service_desk] ENABLED = false`.

## Agent and admin (repository context)

| Route | Middleware / role | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/desk` | `RepoAssignment`, desk agent | Queue (FR-019): open requests, filters `?filter=unassigned|assigned_to_me|waiting_on_customer|escalated|customer_replied`, `?state=closed` |
| `GET /{owner}/{repo}/issues/{index}` | existing; for desk requests desk agent instead of Issues reader | Request view: header with reporter, CC, source (FR-026), participant panel, escalation panel, comment form with **Public reply** / **Internal note** |
| `POST /{owner}/{repo}/issues/{index}/comments` | existing, plus `is_internal` form field | Saves reply/note, runs quick actions, flashes failed actions |
| `POST /{owner}/{repo}/desk/requests/{index}/participants` / `…/participants/delete` | desk agent | Add/remove participant |
| `GET /{owner}/{repo}/desk/requests/{index}/reporter` | desk agent | Reporter's other requests on desks the agent works (FR-030) |
| `POST /{owner}/{repo}/desk/requests/{index}/escalate` | desk agent | Escalate modal: target select (configured only), summary, confirm (SC-004: open → pick → confirm) |
| `GET/POST /{owner}/{repo}/settings/service_desk` | repo admin | Enable, address display, ack text, web form, remote images, agent teams |
| `POST /{owner}/{repo}/settings/service_desk/escalation_targets[/delete]` | repo admin; target-admin/org-owner rule | Manage escalation targets |

Repository header gets a **Service Desk** tab (`templates/repo/header.tmpl`) for desk agents when the desk is enabled; the org team editor shows the **Service Desk** unit automatically.

## Public (no repository middleware)

| Route | Auth | Purpose |
|---|---|---|
| `GET/POST /-/service-desk/{owner}/{repo}/new` | none; captcha + `form:ip` limit | Web form (FR-034); 404 when desk or form disabled |
| `GET/POST /-/service-desk/portal` | none; `portal:addr` + `portal:ip` limits | Request sign-in link; identical confirmation for every address |
| `GET /-/service-desk/portal/login/{token}` | token | Consume link, start portal session; expired/used → page offering a new link |
| `POST /-/service-desk/portal/logout` | portal session | End portal session |
| `GET /-/service-desk/portal/requests` | portal session | Requests across the instance for the session address |
| `GET /-/service-desk/portal/requests/{request_id}` | portal session, participant | Public-only view; otherwise 404 |
| `POST /-/service-desk/portal/requests/{request_id}/reply` | portal session, participant | Reply + uploads, treated like an email reply from the address |
| `GET /-/service-desk/portal/attachments/{uuid}` | portal session, participant, public message | Attachment download |

## Signed-in user

| Route | Purpose |
|---|---|
| `GET /user/requests` (dashboard **My requests**) | Same public-only list as the portal for all activated emails of the user; detail pages reuse the portal views with account-based authorisation |
