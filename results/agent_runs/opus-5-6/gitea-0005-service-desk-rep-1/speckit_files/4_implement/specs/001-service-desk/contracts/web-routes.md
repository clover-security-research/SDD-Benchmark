# Contract: Web Routes

"Not found" is always Gitea's ordinary 404 page, identical for "does not exist" and "not allowed". All pages are Go templates with small TypeScript helpers.

## Agents

Not found for anyone who is not an agent of the desk.

| Method and path | Purpose |
|-----------------|---------|
| GET `/{owner}/{repo}/desk` | Queue. `state=open\|closed`, `filter=unassigned\|mine\|waiting\|escalated`, `reporter=<request number>`, `labels`, `q`, `page` |
| GET `/{owner}/{repo}/desk/metrics` | Counters of FR-067 |
| GET `/{owner}/{repo}/issues/{index}` | Request page: the issue page plus sender details and participants |
| POST `/{owner}/{repo}/issues/{index}/comments` | Existing route; new field `internal` |
| POST `/{owner}/{repo}/issues/{index}/desk/participants` | Add `email`, optional `name` |
| POST `/{owner}/{repo}/issues/{index}/desk/participants/{id}/delete` | Remove |
| POST `/{owner}/{repo}/issues/{index}/desk/reply-address` | Replace the reply address, after a confirmation |
| GET `/{owner}/{repo}/issues/{index}/desk/escalation-targets` | Names of approved repositories matching `q`, and whether each is public |
| POST `/{owner}/{repo}/issues/{index}/desk/escalate` | `target`, `title`, `summary`, `confirm_public` |

The **Desk** tab appears only for agents while the desk is enabled. An agent without access to code or issues lands on the queue when opening the repository. `reporter` takes a request number, so no address appears in a URL.

**Request page**

- Each message shows its sender and a verified or unverified mark.
- The editor has two modes, **Reply to customer** and **Internal note**. They differ in label, button text and background. Switching keeps the text.
- Editing cannot change the mode.
- Pin, dependency, time tracking and move controls are absent.

**Escalate dialog**: approved repository, title (prefilled with the request's title), summary (empty), and a reminder not to include customer details. A public target shows a warning and a required checkbox. Server errors keep the entered text.

## Maintainers of an escalated issue

The issue shows: "Comments on this issue are shared with the agents of *owner/desk*."

| Method and path | Purpose |
|-----------------|---------|
| POST `/{owner}/{repo}/issues/{index}/desk/stop-sharing` | Requires write access to issues in that repository |

## Settings

Values and roles: [configuration.md](./configuration.md#desk-settings).

| Method and path | Purpose |
|-----------------|---------|
| GET, POST `/{owner}/{repo}/settings/service_desk` | Desk admin |
| POST `/{owner}/{repo}/settings/service_desk/teams` and `/teams/delete` | Desk admin |
| POST `/{owner}/{repo}/settings/service_desk/escalation` | Owner; not found for others |

The team form of an organization shows the **Service Desk** unit with "No access" and "Write".

## Web form

No sign-in needed, including on private repositories and with `REQUIRE_SIGNIN_VIEW`.

| Method and path | Purpose |
|-----------------|---------|
| GET `/{owner}/{repo}/desk/new` | Form. Not found if the repository, desk or form is missing or off |
| POST `/{owner}/{repo}/desk/new` | `name`, `email`, `subject`, `description`, `files`, captcha fields, submission ID |

Success shows a confirmation that names neither the request number nor whether the address is known. Errors keep the text; files must be chosen again. A signed-in visitor sees their primary address filled in.

The sender is verified only if the address is an activated address of the signed-in account, or the visitor has a portal session for it.

## Portal

No sign-in needed. Not found while the feature is off.

| Method and path | Purpose |
|-----------------|---------|
| GET, POST `/-/desk/portal` | Ask for a link (`email`), or the list of requests with a session |
| GET `/-/desk/portal/signin` | Confirmation page; reads the token from the URL fragment |
| POST `/-/desk/portal/signin` | `token`; starts a session or offers a new link |
| POST `/-/desk/portal/signout` | Ends the session |
| GET `/-/desk/portal/requests/{id}` | Customer view |
| POST `/-/desk/portal/requests/{id}/comments` | `content`, `files` |
| GET `/-/desk/portal/requests/{id}/attachments/{uuid}` | File of a public message |

Asking for a link always answers: "If this address is on a request, we have sent a sign-in link." Pages send `Referrer-Policy: no-referrer` and are not cached or indexed.

## My requests

Requires a Gitea account. Same customer view, for all activated addresses of the account.

| Method and path | Purpose |
|-----------------|---------|
| GET `/-/desk/requests` | List, linked from the dashboard |
| GET `/-/desk/requests/{id}` | Customer view |
| POST `/-/desk/requests/{id}/comments` | `content`, `files` |
| GET `/-/desk/requests/{id}/attachments/{uuid}` | File of a public message |

If several of the account's addresses are on a request, a reply is sent as the reporter's address if it is one of them, otherwise the earliest added.

## Customer view

Exactly the content listed in [data-model.md](../data-model.md#access-rules). Quick actions typed here stay plain text. A locked request shows no reply box. Replying to a closed request says that it will reopen.
