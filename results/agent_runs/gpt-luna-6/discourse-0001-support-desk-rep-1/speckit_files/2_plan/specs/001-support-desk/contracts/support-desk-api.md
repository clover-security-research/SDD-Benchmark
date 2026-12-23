# Support Desk Interface Contract

This contract describes the application interfaces introduced by the feature. Route names are proposed core routes; implementation should preserve the authentication, authorization, and response guarantees even if Discourse route helpers require small naming adjustments.

## Authorization principals

| Principal | Allowed access |
|---|---|
| Site admin | Create a desk and select/change its agent and lead groups; change site-level feature enablement |
| Desk lead | Manage desk settings, tickets, participants, macros, SLA rules, reports, and trusted hosts; view agent exports and per-agent satisfaction results |
| Desk agent | View and manage tickets in their desk, public replies, internal notes, macros, and permitted ticket exports; cannot change desk configuration or see per-agent satisfaction results |
| Requester/active participant | Portal list/detail for associated tickets, public messages and authorized attachments, public reply, mark solved, participant removal where allowed, and their satisfaction response |
| Integration user | Same desk policy as the authenticated agent/lead, limited by separate API-key `support_desk:read` and `support_desk:write` scopes |
| System | Scheduled SLA and lifecycle actions; recorded as the system actor |

API scope grants are necessary but not sufficient: every operation also checks current desk membership or contact relation. A ticket reference is never authorization. Unauthenticated or unauthorized ticket reads return a non-disclosing not-found response.

## Admin and agent interfaces

Base path: `/admin/support-desks` for site-admin creation and group selection; `/support-desk` for agent and lead pages and JSON requests.

| Method and path | Purpose | Authorization |
|---|---|---|
| `POST /admin/support-desks` | Create desk from a group with incoming email and select lead group | Site admin, feature enabled, hosted entitlement confirmed |
| `PATCH /admin/support-desks/:id/groups` | Change agent or lead group | Site admin |
| `PATCH /support-desk/:desk_id/settings` | Change operational desk configuration | Lead |
| `GET /support-desk/:desk_id/tickets` | Filtered ticket queue and ticket search | Agent or lead in desk |
| `GET /support-desk/:desk_id/tickets/:id` | Ticket detail with messages visible to agents/leads | Agent or lead in desk |
| `POST /support-desk/:desk_id/tickets/:id/replies` | Create a public agent reply | Agent or lead in desk |
| `POST /support-desk/:desk_id/tickets/:id/notes` | Create an internal note | Agent or lead in desk |
| `PATCH /support-desk/:desk_id/tickets/:id` | Update status, priority, assignee, tags, or participants | Agent or lead in desk; lead-only actions remain policy checked |
| `POST /support-desk/:desk_id/tickets/:id/macros` | Apply a named macro | Agent or lead in desk |
| `GET /support-desk/:desk_id/macros` | List shared macros | Agent or lead in desk |
| `POST /support-desk/:desk_id/macros` | Create a shared macro with ordered actions | Agent or lead in desk |
| `PATCH /support-desk/:desk_id/macros/:macro_id` | Edit a shared macro and record the latest editor | Agent or lead in desk |
| `DELETE /support-desk/:desk_id/macros/:macro_id` | Delete a shared macro | Agent or lead in desk |
| `DELETE /support-desk/:desk_id/tickets/:id/participants/:contact_id` | Remove a ticket participant | Agent or lead in desk |
| `GET /support-desk/:desk_id/sla-rules` | List SLA rules | Lead |
| `POST /support-desk/:desk_id/sla-rules` | Create an SLA rule | Lead |
| `PATCH /support-desk/:desk_id/sla-rules/:rule_id` | Update an SLA rule | Lead |
| `DELETE /support-desk/:desk_id/sla-rules/:rule_id` | Delete an SLA rule | Lead |
| `POST /support-desk/:desk_id/tickets/:id/transcript` | Queue/download agent PDF transcript | Agent or lead in desk |
| `GET /support-desk/:desk_id/reports` | Counts, SLA breaches, first response, satisfaction | Lead only |
| `POST /support-desk/:desk_id/conversions` | Queue conversion of selected group conversations | Lead |

Desk settings are persisted per desk. The UI uses core admin/agent routing, existing ui-kit primitives and FormKit, translated sentence-case strings, and server policy errors. All changes carry an actor and produce the corresponding domain event; desk creation and agent/lead group changes also enter site administrative history.

## External integration API

Base path: `/support-desk/api/v1`. Authenticate as the user associated with a scoped Discourse user API key. `support_desk:read` authorizes GET requests; `support_desk:write` authorizes state-changing requests. Read and write scopes are independently grantable. Site admins/leads provision the key under Discourse's API-key controls; keys do not bypass ticket-level desk membership.

| Method and path | Purpose | Scope |
|---|---|---|
| `GET /desks/:desk_id/tickets` | List/search tickets in the caller's desk | `support_desk:read` |
| `GET /desks/:desk_id/tickets/:ticket_id` | Read ticket and agent-visible transcript | `support_desk:read` |
| `PATCH /desks/:desk_id/tickets/:ticket_id` | Update status, priority, assignee, or tags | `support_desk:write` |
| `POST /desks/:desk_id/tickets/:ticket_id/replies` | Add a public reply | `support_desk:write` |
| `POST /desks/:desk_id/tickets/:ticket_id/notes` | Add an internal note | `support_desk:write` |
| `POST /desks/:desk_id/tickets/:ticket_id/macros` | Apply a shared macro | `support_desk:write` |

Requests and responses use JSON. Ticket responses include opaque database ID, human-readable reference, status, priority, assignee summary, requester summary with appropriately masked email, participant summaries, SLA timestamps/state, and messages. Agent/API message entries include visibility, author, created timestamp, body, and authorized attachment metadata. Mutations require an explicit action payload; actor identity comes from the key's user, never from a client-supplied `actor_id`. Invalid payloads return `400`; unauthenticated/insufficient scope returns `401`/`403`; unauthorized desk/ticket visibility returns `404`; successful creation returns `201`; successful state changes return `200` with the updated ticket.

## Requester portal

Base path: `/support-portal`. Portal session state is independent of Discourse's forum session.

| Method and path | Purpose | Authorization |
|---|---|---|
| `POST /support-portal/access-links` | Request a sign-in link by email | Public, rate limited; same `202` response whether tickets exist or not |
| `GET /support-portal/access/:token` | Atomically consume a valid token and establish the separate portal session | One-time 30-minute token |
| `DELETE /support-portal/session` | End portal session | Portal session |
| `GET /support-portal/tickets?page=N` | List requester/participant tickets, newest first, 30 per page, including solved and closed tickets | Portal session |
| `GET /support-portal/tickets/:ticket_id` | Read ticket, public replies, and authorized attachments | Requester or active participant |
| `POST /support-portal/tickets/:ticket_id/replies` | Add a public reply as the portal contact | Requester or active participant |
| `POST /support-portal/tickets/:ticket_id/solve` | Mark ticket solved | Requester or active participant |
| `DELETE /support-portal/tickets/:ticket_id/participants/:contact_id` | Remove a participant | Requester |
| `POST /support-portal/tickets/:ticket_id/satisfaction` | Record Good/Bad rating and optional comment | Requester or active participant |

The portal cookie is a random server-backed session token, HttpOnly, Secure on HTTPS, SameSite, and scoped to `/support-portal`; it is never a forum login cookie. Mutations use CSRF protection. Link request responses do not reveal whether an email has tickets; expired, consumed, malformed, and unauthorized resources reveal no ticket details. Portal serializers and transcript generation return public messages only. Attachment downloads reauthorize the portal session and ticket relation on every request.

## Email contract

- Inbound desk mail is handled through `Jobs::ProcessEmail` → `Email::Processor` → `Email::Receiver` and is deduplicated using the existing message-ID receipt behavior.
- For an existing ticket, match message conversation headers first. If no header match exists, parse a valid desk-specific reference from the subject, case-insensitively, allowing the configured prefix adjacent to the number or separated by a hyphen or space. A reference for another desk or a nonexistent ticket does not match. Otherwise create a new ticket and allocate its next number.
- Ticket reference matching bypasses the group's unknown-sender reply setting. Existing sender matching and staged-user limits still apply.
- Add new non-agent addresses found in From/To/CC as participants when eligible, excluding requester, existing participants, agents, desk addresses, and site reply addresses. Each newly added participant receives one catch-up notification with public messages oldest first, attachment links, and their portal link.
- Recognize command lines only when the sender is an agent or lead. Supported forms are `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username|me`, and `#macro <macro name>`. Apply recognized commands through the same domain services as UI/API actions and remove recognized and unknown command lines from the public reply body. Unknown commands are recorded in an agent-only event/note. A non-agent's command-like line remains ordinary text. Automatic replies and bounces are recorded without status changes.
- Outbound email subjects include the desk reference. Public replies go to requester and active participants. Internal notes are never sent to them. Correlation IDs are stored so mailbox replies return to the same ticket.

## File retrieval and PDF contract

- Fetch only HTTPS URLs whose normalized host exactly matches a desk's trusted-host list. Validate each request and redirect with `FinalDestination`, cap redirects/timeouts, stream to storage, and stop at 250 MiB. Do not attach untrusted, oversized, or failed files. Record the URL and reason in an agent-only note; retry only eligible transient failures at 5 and 30 minutes.
- Private on-prem destinations are reachable only through a deployment-approved outbound relay. Direct private-address fetches and validation bypasses are not part of the application contract.
- Customer transcript PDFs contain public replies, authors, timestamps, attachment names, and portal-authorized attachment links. Agent PDFs additionally contain internal notes and agent-authorized attachment links. Attachment binaries are served separately through ticket authorization, not embedded in the PDF. A solved notification includes only the customer transcript and a Good/Bad satisfaction link with optional comment.

## Shared state rules

Macro actions execute in their stored order and use the authenticated user, portal contact, or system actor established by the calling path. SLA evaluation, email processing, ticket conversion, retries, and transcript delivery are idempotent. Public replies can satisfy first-response SLA; internal notes cannot. Scheduled SLA and auto-close actions are attributed to the system and recorded in the ticket event stream.
