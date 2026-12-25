# Contract: Web routes

All routes answer like a missing page when Service Desk is disabled on the instance. "Missing" below means the instance's normal not-found response, identical to the one for an address that never existed.

## Desk repository

| Method and path | Who | Behavior |
|---|---|---|
| `GET /{owner}/{repo}/desk` | Agent | Queue of open requests: reporter, last activity, assignee, labels. Query: `state=open\|closed`, `filter=unassigned\|mine\|waiting\|escalated`, `q`, `labels`, `page`. Missing for non-agents and when the desk is off |
| `GET /{owner}/{repo}/desk/{index}` | Agent | Request view: messages, internal notes, desk events, participants with how each was added, escalations, skipped images, other requests of the same person in desks where the viewer is an agent. Missing for non-agents and for an index that is not a request |
| `POST /{owner}/{repo}/desk/{index}/comments` | Agent | Fields: `content`, `visibility` (`public` or `internal`, required, no default), `files`. Quick actions are applied; failures are shown in a flash message |
| `POST /{owner}/{repo}/desk/{index}/participants` | Agent | Field `email`. Adds a CC participant (added by agent) |
| `POST /{owner}/{repo}/desk/{index}/participants/{id}/remove` | Agent | Removes a CC participant; refused for the reporter |
| `POST /{owner}/{repo}/desk/{index}/reply-address/reset` | Agent | New reply address for the request |
| `POST /{owner}/{repo}/desk/{index}/escalate` | Agent | Fields: `target` (`owner/name`), `title`, `summary`, `confirm_wider_audience` (required when the target is readable by more people than the desk). One error message for every refused target |
| Issue actions under `/{owner}/{repo}/desk/{index}/…` | Agent | Title, labels, milestone, projects, assignees, close/reopen, lock, edit/delete comment, reactions, attachments, watch: the existing issue handlers, mounted in the desk group. Assignee candidates are agents |
| `GET /{owner}/{repo}/issues/{index}` for a request | Agent / other | Agent: redirect to `/desk/{index}`. Others: missing |
| Any other `/{owner}/{repo}/issues/{index}/…` for a request | Anyone | Missing |
| `GET /{owner}/{repo}/desk/new` | Anyone | Web form: name, email, subject, description, attachments, captcha when the instance has one. Missing when the form or the desk is off or the repository has no desk |
| `POST /{owner}/{repo}/desk/new` | Anyone | Creates the request; shows a confirmation with the request number. Rate limited per client and per email address; refused submissions show a generic "try again later" |
| `GET, POST /{owner}/{repo}/settings/desk` | Repository admin | Enable/disable, acknowledgement text, web form, remote images, support addresses; shows the desk address, agent teams and counters |
| `POST /{owner}/{repo}/settings/desk/teams`, `…/teams/{id}/remove` | Repository admin (organization repositories) | Attach or detach a team that has write on the Service Desk unit |
| `POST /{owner}/{repo}/settings/desk/targets`, `…/targets/{id}/remove` | Repository admin | Add or remove an escalation target. Adding requires the same owner and admin rights on the target; any other input gives one generic error |

The compose area shows the selected visibility in its submit button label and frame ("Reply to customer" / "Add internal note"), and an internal note offers no "make public" action.

An escalated issue shows a banner to everyone who can read it: it came from a desk and its comments are shared with that desk's agents.

## Portal and My requests (`/-/desk`)

Identity is the portal session's address, or the verified addresses of the signed-in account.

| Method and path | Behavior |
|---|---|
| `GET /-/desk` | Entry page with one email field. Signed-in or portal-session visitors are redirected to the list |
| `POST /-/desk` | Always shows the same confirmation. Mails a sign-in link only when the address is an active participant of at least one request and the limits allow |
| `GET /-/desk/signin` | Static page with a **Continue** button; a script copies the URL fragment into the form. No server-side effect |
| `POST /-/desk/signin` | Field `token`. Valid, unused, unexpired: marks it used and starts the portal session. Otherwise one generic error |
| `POST /-/desk/signout` | Ends the portal session |
| `GET /-/desk/requests` | The identity's open and closed requests across all desks: desk name, number, title, state, last public activity |
| `GET /-/desk/requests/{id}` | Title, state, original message, public messages with sender and time, their attachments. Never: internal notes, desk events, mirrored comments, assignees, labels, milestone, projects, escalations, other participants' addresses. Missing when the identity is not an active or unsubscribed participant |
| `POST /-/desk/requests/{id}/reply` | Fields `content`, `files`. Appends a public message; rate limited |
| `POST /-/desk/requests/{id}/attachments` | Upload under the instance's attachment limits |
| `GET /-/desk/requests/{id}/attachments/{uuid}` | Serves an attachment of the request body or of a public message of that request. Anything else is missing |
| `GET /-/desk/unsubscribe/{token}` | Confirm page |
| `POST /-/desk/unsubscribe/{token}` | Stops mail about that request to that participant; also accepts the one-click `List-Unsubscribe-Post` form |

The dashboard of a signed-in user links to **My requests** (`/-/desk/requests`).

`/attachments/{uuid}` for a file that belongs to a request is served to agents of its desk only.
