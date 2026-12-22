# Contract: Web routes and UI

All routes return 404 when `[service_desk] ENABLED = false`. Templates are Go HTML templates. Interactive bits use vanilla TS in `web_src/js/features/repo-desk.ts`, following `docs/guidelines-frontend.md`.

## Repository (agents and admins)

| Route | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/desk` | agents | Service Desk tab: the queue. It shows reporter, last activity, assignee and labels, with the filters `unassigned`, `assigned_to_me`, `waiting_on_customer` and `escalated`, plus keyword search and open/closed state. |
| `GET /{owner}/{repo}/issues/{index}` | agents (desk requests) | The existing issue page with a desk sidebar and composer. Details below the table. |
| `POST /{owner}/{repo}/issues/{index}/desk/participants` (add / remove) | agents | Manage CC participants |
| `POST /{owner}/{repo}/issues/{index}/desk/escalate` | agents | Escalate (target select + summary). Three clicks: Escalate → choose target → Submit. |
| `GET/POST /{owner}/{repo}/settings/desk` | repo admins | Desk settings. Details below the table. |

The desk request page (`GET /{owner}/{repo}/issues/{index}`) adds:

- a sidebar with the reporter and CC participants (name and address), escalations ("Escalated to halvard/firmware-ota#88 — open") and the linked account;
- a composer with two buttons, "Reply to customer" and "Add internal note";
- an "Internal" badge on internal notes;
- no milestone, project, pin or dependency controls.

Non-agents get 404.

The desk settings page (`/{owner}/{repo}/settings/desk`) covers:

- enable or disable;
- the desk address with a Regenerate button;
- the agent team picker (organisations only);
- the ack text;
- the web form toggle and its URL;
- "Download images referenced in emails";
- the escalation target picker;
- the statistics.

The Service Desk tab is shown in the repo header only to agents, with the label "Service Desk" (open question 4). The unit appears in the team unit editor as "Service Desk". It is absent from the public access settings.

## Public (no account needed, works with `REQUIRE_SIGNIN_VIEW`)

| Route | Purpose |
|---|---|
| `GET/POST /-/desk/{key}/new` | Web form: name, email, subject, description and attachments, with captcha when configured. Returns 404 when the form is disabled. A signed-in user's email is fixed to their primary address and they author the request. |
| `GET/POST /-/desk/portal` | Asks for an email. The response is the same whether the address exists or not. Rate-limited. |
| `GET /-/desk/portal/login/{token}` | Interstitial "Continue" page. Expired or used links show "This link is no longer valid" plus the request form. |
| `POST /-/desk/portal/login/{token}` | Consumes the link and starts a portal session |
| `GET /-/desk/portal/requests` | Requests where the session email is reporter or CC, across all desks |
| `GET /-/desk/portal/requests/{id}` | Public messages and attachments only, with a reply box and upload |
| `POST /-/desk/portal/requests/{id}/reply` | Adds a public comment from the session email and mails the other participants |
| `GET /-/desk/portal/requests/{id}/attachments/{uuid}` | Attachment download for participants only |
| `POST /-/desk/portal/logout` | Ends the portal session |

## Signed-in users

| Route | Purpose |
|---|---|
| `GET /requests` | **My requests** dashboard tab, listing requests whose participant row is linked to the doer. It uses the same view as the portal. |
| `GET /requests/{id}`, `POST /requests/{id}/reply` | Portal view and reply as the authenticated account |

## Quick actions (agents, web UI/API/personal reply token)

These must appear on their own line:

- `/close`
- `/reopen`
- `/label <name>` (an existing repo label)
- `/assign @user` (must be an agent)
- `/escalate <owner>/<repo>` (must be an allowed target)

Recognised lines are removed from the stored comment. Failures are shown as a flash message, or as `quick_action_errors` in the API.
