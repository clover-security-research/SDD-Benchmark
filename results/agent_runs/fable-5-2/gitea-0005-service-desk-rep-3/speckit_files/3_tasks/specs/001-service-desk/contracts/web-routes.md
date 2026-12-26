# Contract: Web routes and UI

All routes answer `404` when Service Desk is off for the instance. State-changing routes are `POST` and go through the existing cross-origin protection.

## Agent workspace (repository scope)

| Route | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/desk` | agents | Desk tab: queue of requests with reporter, last activity, assignee, labels; state switch; filters `unassigned`, `mine`, `waiting_on_customer`, `escalated`; label, milestone and keyword filters as on the Issues list (FR-025, FR-026) |
| `GET /{owner}/{repo}/issues/{index}` and existing issue sub-routes | agents, when the issue is a request | Request page: the issue page plus a desk sidebar (reporter, participants with role and source, link to the reporter's other requests in this desk, escalations with reference/title/state) and a comment form whose submit control is a two-way choice **Reply to customer** / **Add internal note** (FR-017, FR-022, US2-5, US2-6, US7-5) |
| `POST /{owner}/{repo}/desk/requests/{index}/participants` | agents | Add a CC participant |
| `POST /{owner}/{repo}/desk/requests/{index}/participants/{id}/remove` | agents | Remove a CC participant |
| `GET /{owner}/{repo}/desk/requests/{index}/escalate` | agents | Escalation dialog data: candidate repositories, prefilled title |
| `POST /{owner}/{repo}/desk/requests/{index}/escalate` | agents | Escalate (FR-029, FR-030) |

- Non-agents get `404` on all of the above and no Desk tab in the repository header (US3-3). A user whose only access is the Service Desk unit lands on the Desk tab when opening the repository.
- The Issues list never shows requests; `/{owner}/{repo}/issues/{index}` for a request answers `404` to non-agents, identical to a missing issue (FR-020).
- The comment form has no default between reply and note until the agent picks one for the session; internal notes render with a distinct background and an "Internal note" label.
- Comments saved through the request page have quick-action lines applied and removed (FR-027).
- An issue that is the target of an escalation shows a banner to all its readers: it was escalated from a desk and comments are shared with that desk's agents (FR-033).

## Settings

| Route | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/settings/desk` | repository admins | Enable switch, desk address, web form link, agent teams, acknowledgement text, web form and image download switches, escalation status, figures (FR-046, FR-049); notes when no captcha is configured and that subscribed webhooks receive request content |
| `POST /{owner}/{repo}/settings/desk` | repository admins | Save the above except escalation |
| `POST /{owner}/{repo}/settings/desk/escalation` | owning user or organization owners | Allow or revoke escalation (FR-029) |

Organization team settings list **Service Desk** among the unit permissions.

## Web form (FR-042)

| Route | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/desk/new` | anyone | Form: name, email, subject, description, attachments, captcha when configured |
| `POST /{owner}/{repo}/desk/new` | anyone | Create the request; show a confirmation page |
| `POST /{owner}/{repo}/desk/new/attachments` | anyone | Upload a form attachment (rate-limited with the form) |

Available only when the desk and its web form are enabled, regardless of the repository's visibility; it is registered outside the repository permission middleware and reveals nothing but the desk's name. `404` otherwise. Exceeding the rate limit shows a "try again later" page with status `429`.

## Portal and My requests (FR-037 – FR-041)

One set of pages serves both identities: a **portal session** (one confirmed address) and a **signed-in account** (all its activated addresses). The dashboard menu links to it as **My requests**.

| Route | Purpose |
|---|---|
| `GET /-/desk/portal` | Without identity: form asking for an email address. With identity: list of requests |
| `POST /-/desk/portal/link` | Send a sign-in link; always shows the same confirmation |
| `GET /-/desk/portal/link/{token}` | Start a portal session for the token's address, then redirect to the list; an invalid or expired token shows the address form with a generic message |
| `GET /-/desk/portal/requests/{id}` | Public conversation of one request with attachments |
| `POST /-/desk/portal/requests/{id}/reply` | Post a public comment |
| `POST /-/desk/portal/requests/{id}/attachments` | Upload an attachment for a reply |
| `GET /-/desk/portal/attachments/{uuid}` | Download an attachment of the public conversation |
| `POST /-/desk/portal/logout` | End the portal session |

- `{id}` is the request's identifier, not `owner/repo#number`. A request or attachment the identity is not an active participant of, an attachment of an internal note, and a non-existent one all answer the same `404` (FR-040).
- The link route responds with `Referrer-Policy: no-referrer` and never renders the token.
- The session id is regenerated when a portal session starts.
- Rendered content links attachments through the portal attachment route; the request page for customers shows no labels, assignees, participants' addresses other than the viewer's own, internal notes or system events other than close and reopen.
- A reply from a portal session is attributed to the session's address; a reply from a signed-in account is authored by that account.
