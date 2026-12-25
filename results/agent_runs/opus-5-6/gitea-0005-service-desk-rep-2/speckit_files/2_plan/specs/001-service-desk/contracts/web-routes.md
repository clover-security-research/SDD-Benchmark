# Contract: Web routes

State-changing routes use `POST` and Gitea's existing cross-origin protection. Every route returns 404 when Service Desk is off for the instance.

## Agents

Under `/{owner}/{repo}`, for agents only. Everyone else gets 404.

| Method and path | Purpose |
|---|---|
| `GET /desk` | Queue. `state`, `q`, `labels`, `sort`, `page`, and `filter` = `unassigned`, `mine`, `waiting` or `escalated` |
| `GET /desk/{index}` | Request with details, participants, other requests of the reporter, escalations and composer |
| `POST /desk/{index}/comments` | `kind` = `public` or `note` (required, no default), `content`, `files`, `status` |
| `POST /desk/{index}/participants` | `email`, `name` |
| `POST /desk/{index}/participants/{id}/delete` | Remove a CC participant |
| `GET /desk/{index}/escalate/repos?q=` | Allowed target repositories: name and whether public |
| `POST /desk/{index}/escalate` | `repo`, `title`, `summary`, `confirm_public` |
| `POST /desk/{index}/delete` | Permanent deletion; repository admins only |
| `POST /desk/attachments` | Upload for the composer |
| `GET /desk/metrics` | Figures of FR-077 |

Title, labels, milestone, projects, assignees and due date use the existing issue routes, which check the desk permission for each request. Bulk actions reject the whole selection if one item is not permitted.

The request page marks each unverified sender, on the request and on every message (FR-008). Names and addresses appear only in the details area next to the conversation (FR-029). Only agents are offered as assignees, and others are refused (FR-034).

Composer: the selected kind is visible in the button text ("Reply to customer" or "Add internal note") and in the box's style. For a public reply the recipients are listed next to the button. The kind of an existing message cannot be changed.

Escalation: the dialog is filled with the request's title and an empty summary, both editable. The request's labels are applied to the new issue and created if missing; customer messages, contact details and attachments are not copied. The new issue is written by the bot and names the agent, links back to the request by plain URL, and states that its comments are shared with the agents of the named desk (FR-053 to FR-060).

## Desk settings

`GET` and `POST /{owner}/{repo}/settings/service_desk`, for repository admins. `action` is one of:

| `action` | Fields | Who |
|---|---|---|
| `enable`, `disable` | | admin |
| `update` | `confirmation_text`, `public_addresses`, `form_enabled`, `download_images` | admin |
| `add_team`, `remove_team` | `team_id` | whoever may change the repository's teams today |
| `escalation_scope` | `mode`, `repo_ids` | organization owners or the owning user; 403 for other admins |

The page shows the desk address, the form's address, whether incoming mail and trusted servers are configured, a reminder about forwarding after a rename, and how many messages the limits held back in the last 24 hours.

## Customers

No Gitea sign-in needed, also with `REQUIRE_SIGNIN_VIEW`. All pages send `Referrer-Policy: no-referrer`, `Cache-Control: no-store` and `X-Robots-Tag: noindex`.

| Method and path | Purpose |
|---|---|
| `GET /-/desk` | Enter an email address |
| `POST /-/desk` | `email`, optional `request`. Always answers "If this address has requests, a link has been sent" |
| `GET /-/desk/sign-in#{token}` | Confirmation page. Loading it changes nothing |
| `POST /-/desk/sign-in` | `token`. Starts the session, then shows the linked request or the list |
| `POST /-/desk/sign-out` | Ends the session |
| `GET /-/desk/requests` | Own requests on all desks |
| `GET /-/desk/requests/{public_id}` | Customer view |
| `POST /-/desk/requests/{public_id}/comments` | `content`, `files` as multipart |
| `GET /-/desk/requests/{public_id}/attachments/{uuid}` | Attachment of a public message |
| `GET`, `POST /-/desk/form/{owner}/{repo}` | Web form: `name`, `email`, `subject`, `description`, `files`, captcha fields |

- Participants can reply and upload files. No customer route changes title, labels, assignee or state; a reply to a closed request reopens it (FR-065, FR-076).
- Only a signed-in user entering one of their activated addresses in the form is verified. For any other address the answer is the same whether or not an account has it (FR-069).
- Without a session, request pages show the address entry with status 200 for any ID, existing or not. With a session, a request of another person is 404.
- A used, expired or unknown token gives one message and offers a new link.
- Too many attempts give 429 per client. The limit per address is not shown, because it would reveal that the address was entered before.
- The form answers 404 if the repository is unknown or the form or desk is off, without redirecting renamed repositories.
- A failed captcha or validation leaves the page and its input as they are.
- Form and portal pages name the desk (the repository's name) but not its description, owner's profile or visibility.

## Signed-in customers

| Method and path | Purpose |
|---|---|
| `GET /user/requests` | Requests whose reporter address is one of the user's activated addresses |
| `GET /user/requests/{public_id}` | Customer view |
| `POST /user/requests/{public_id}/comments` | Reply |
| `GET /user/requests/{public_id}/attachments/{uuid}` | Attachment of a public message |
