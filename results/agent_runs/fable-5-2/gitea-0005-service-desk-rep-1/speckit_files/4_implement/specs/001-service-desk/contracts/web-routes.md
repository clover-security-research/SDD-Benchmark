# Contract: Web routes

Routes are declared in `routers/web/web.go`. "Agent" and "desk admin" are defined in [data-model.md](../data-model.md#access-rules). Every route in this file answers "not found" while `[service_desk] ENABLED` is `false`.

State-changing routes are protected by the existing cross-origin check. Pages are Go templates; no route here returns request content to anyone the access rules exclude, and refusals use the same "not found" page as for objects that do not exist.

## Agent workspace — `/{owner}/{repo}/desk`

Group middleware: sign-in, repository context, agent of the repository. The group lists its handlers explicitly; it does not reuse the `/issues` group.

| Method and path | Purpose |
|---|---|
| `GET /desk` | Queue. Query: `state` (`open` default, `closed`), `queue` (`unassigned`, `mine`, `waiting`, `escalated`), `q`, `labels`, `milestone`, `project`, `assignee`, `reporter` (address), `sort`, `page`. Each row: number, title, reporter, last activity, assignee, labels, source. The desk address is shown above the list. |
| `GET /desk/stats` | Counters of FR-053. |
| `GET /desk/{index}` | Request view: body, public messages, internal notes and desk events in one timeline; sidebar with reporter, participants, linked account, labels, milestone, projects, assignees and escalations. |
| `POST /desk/{index}/comments` | New agent comment. Form: `content`, `files[]` (attachment UUIDs), `kind` = `public` or `internal` (required, sent by one of two submit buttons), optional `status` (`close`, `reopen`). Quick actions run after saving. |
| `POST /desk/{index}/title` | Edit title. |
| `POST /desk/{index}/labels`, `/milestone`, `/projects`, `/assignee` | Same forms as the issue sidebar. Assignable users are the agents. |
| `POST /desk/{index}/comments/{id}`, `POST /desk/{index}/comments/{id}/delete` | Edit or delete an own agent comment (repository admins: any agent comment). The kind cannot be changed. Customer messages cannot be edited. |
| `GET /desk/{index}/attachments/{uuid}` | File of the request, a message or a note. |
| `POST /desk/attachments` | Upload for the composer (agents only). |
| `POST /desk/{index}/participants` | Add. Form: `email`, optional `name`. |
| `POST /desk/{index}/participants/{id}/remove` | Remove (not the reporter). |
| `POST /desk/{index}/held/{comment_id}` | Form: `action` = `accept` or `discard`. |
| `GET /desk/{index}/escalate` | Data for the dialog: allowed targets and the proposed title. |
| `POST /desk/{index}/escalate` | Form: `target` (`owner/repo`), `title`, `summary`. On refusal one message: "This request cannot be escalated to that repository." |
| `POST /desk/{index}/delete` | Repository admins only; deletes the request like an issue. |

Existing routes:

- `GET /{owner}/{repo}/issues/{index}` of a request redirects agents to `/desk/{index}`; everybody else gets "not found". All other `/issues/{index}/...` routes answer "not found" for a request unless the doer is an agent, and refuse pinning, dependencies, time tracking and locking for requests.
- `GET /{owner}/{repo}/issues/{index}/desk-request` on an escalated issue (issue readers): agents of the desk are redirected to the request; everybody else sees a page stating that the issue is linked to a desk request they cannot open. For an issue that is not an escalation: "not found".
- The repository header shows the **Desk** tab to agents when the unit exists.
- An escalated issue shows a banner: linked to a desk request, comments are shared with that desk's agents.

## Desk settings — `/{owner}/{repo}/settings/desk`

Group middleware: sign-in, repository context, repository admin. Every change is recorded in the audit log.

| Method and path | Purpose |
|---|---|
| `GET /settings/desk` | Page: enabled state, desk address, web form address, agent teams (read-only), acknowledgment text, web form, remote images, alias addresses, escalation targets. Explains what is missing when incoming mail or the mailer is not configured. |
| `POST /settings/desk` | Form `action`: `enable`, `disable`, `update` (fields `ack_text`, `web_form_enabled`, `fetch_remote_images`, `alias_addresses`). Enabling requires the Issues unit with the built-in tracker. |
| `POST /settings/desk/targets` | Form: `target` (`owner/repo`). The doer must administer the target. One refusal message for every reason. |
| `POST /settings/desk/targets/{id}/delete` | Remove a target. |
| `POST /settings/desk/escalate_all` | Form: `enabled`. Organization owners (or the owning user) only. |

Webhook settings of the desk repository get two checkboxes, "Include Service Desk requests" and "Include internal notes" (see [webhook.md](webhook.md)).

## Portal, web form and My requests — `/-/desk`

No sign-in requirement and not subject to `REQUIRE_SIGNIN_VIEW`. The viewer's addresses are the portal session's address and, for a signed-in user, the proven addresses of the account.

| Method and path | Purpose |
|---|---|
| `GET /-/desk` | Sign-in page with one field, `email`. Viewers who already have addresses are redirected to the list. |
| `POST /-/desk/sign-in` | Always shows the same confirmation page ("If requests exist for this address, a sign-in link is on its way") after the same work, whatever the address. Rate limited per address and per origin; over the limit the same page is shown. |
| `GET /-/desk/sign-in/confirm?token=…` | Shows a "Continue" button. Does not consume the token. Sent with `Referrer-Policy: no-referrer`. |
| `POST /-/desk/sign-in/confirm` | Consumes the token. Purpose sign-in: starts the portal session (new session ID, 24 hours) and redirects to the list. Purpose "prove address": the signed-in user must be the one the token was issued for; records the proof. Used, expired or unknown tokens give one "link is no longer valid" page. |
| `POST /-/desk/sign-out` | Ends the portal session. |
| `GET /-/desk/requests` | Requests where one of the viewer's addresses is an active participant, across all desks: desk name, number, title, state, last public activity. A signed-in user with unproven activated addresses sees a "confirm this address" action per address. Without any address: redirect to `/-/desk`. |
| `POST /-/desk/verify` | Signed-in users. Form: `email` (an activated address of the account). Mails a "prove address" link to it. Rate limited like sign-in links. |
| `GET /-/desk/requests/{id}` | Title, state, request body, public messages with author name ("Name", or the agent's display name) and their files, reply form. Never: notes, desk events, escalations, labels, assignees, agents' addresses, other participants' addresses. |
| `POST /-/desk/requests/{id}/reply` | Multipart: `content`, `files[]`. Same limits as mail attachments plus the instance's maximum number of files. Creates a public message from the viewer's participant; reopens a closed request. |
| `GET /-/desk/requests/{id}/attachments/{uuid}` | File of the body or of a public message of that request. Files that are not PNG, JPEG, GIF or WebP are sent as downloads. |
| `GET /-/desk/form/{address_key}` | Web form of a desk: name, email, subject, description, files, captcha when the instance has one. "Not found" when the key is unknown, the desk is disabled or its form is off. |
| `POST /-/desk/form/{address_key}` | Creates the request with source "web" and shows a confirmation that does not depend on the address. Rate limited per origin, per address and per desk; over the limit: "Please try again later." |

`{id}` is the request's ID in `desk_request`. A request the viewer is not part of and an unknown ID give the same "not found". A portal session grants nothing outside `/-/desk`: it sets no user, and every other route treats the visitor as anonymous.

The navigation bar shows **My requests** (`/-/desk/requests`) to signed-in users.
