# Support Desk Interface Contract

This contract describes the browser-facing portal and agent interface plus the authenticated integration API. All routes are same-origin Discourse routes. JSON bodies use UTF-8 and existing Discourse JSON conventions. Exact route helpers can follow core route naming when implemented, while preserving the authorization and response semantics below.

## Authentication and authorization

- **Portal**: Sign-in requests use an email address and always return the same success response regardless of ticket eligibility. A valid link is checked without consumption on GET; explicit POST redemption consumes it once and establishes a separate secure, HTTP-only portal cookie. Portal requests do not set forum `current_user` or establish a forum login session. Every ticket request authorizes the session email against the current requester or active participant list.
- **Agent browser**: Existing Discourse session plus desk role checks. Site administrators create desks and assign agent/lead groups; leads configure a desk; agents and leads work tickets and macros.
- **Integration API**: Existing user-scoped API key identity with Support Desk read/write scopes. The key's user must be a member of the desk's agent or lead group and becomes the actor for audit events.
- Unauthorized or nonexistent customer ticket references return the same non-disclosing not-found response.

## Customer portal operations

| Method and route | Request | Success response | Access |
|---|---|---|---|
| `POST /support-desk/portal/sign-ins` | `{ "email": "customer@example.com" }` | `202 { "success": true }` for every syntactically valid address | Public; rate limited |
| `GET /support-desk/portal/redeem?token=...` | Opaque link token | Confirmation page; does not consume token | Public |
| `POST /support-desk/portal/sessions` | `{ "token": "..." }` | `204`; sets separate portal cookie | Valid, unexpired, unused token |
| `DELETE /support-desk/portal/sessions` | Portal cookie | `204`; clears portal cookie | Portal session |
| `GET /support-desk/portal/tickets?page=1` | Optional page number | `{ "tickets": [...], "page": 1, "per_page": 30, "total": n }` | Portal session; requester/participant tickets only |
| `GET /support-desk/portal/tickets/:reference` | Desk-scoped reference | Ticket, public posts, public attachment links, and active participants | Current requester or participant |
| `POST /support-desk/portal/tickets/:reference/replies` | `{ "raw": "...", "upload_ids": [] }` | `201 { "post": {...} }` | Current requester or participant |
| `POST /support-desk/portal/tickets/:reference/solve` | Empty or `{}` | `200 { "ticket": {...} }` | Current requester or participant |
| `DELETE /support-desk/portal/tickets/:reference/participants/:email` | Email address | `204` | Requester for own ticket |
| `POST /support-desk/portal/tickets/:reference/satisfaction` | `{ "rating": "good"|"bad", "comment": "..." }` | `201 { "satisfaction": {...} }` | Eligible requester/participant; solved ticket |

Portal list fields: `reference`, `subject`, `status`, `last_updated_at`. Results are newest first, 30 per page. Ticket detail and all portal email omit internal notes.

## Agent and integration operations

The browser UI uses the same service behavior as these JSON operations. API paths use `/support-desk/api/v1` and accept the existing authenticated user API key mechanism.

| Method and route | Purpose | Authorization |
|---|---|---|
| `GET /support-desk/api/v1/desks/:desk_id/tickets` | Filter/paginate tickets | Desk agent or lead |
| `GET /support-desk/api/v1/desks/:desk_id/tickets/:reference` | Ticket detail including internal notes | Desk agent or lead |
| `PATCH /support-desk/api/v1/desks/:desk_id/tickets/:reference` | Update status, priority, assignee, or tags | Desk agent or lead |
| `POST /support-desk/api/v1/desks/:desk_id/tickets/:reference/replies` | Public reply | Desk agent or lead |
| `POST /support-desk/api/v1/desks/:desk_id/tickets/:reference/notes` | Add internal note | Desk agent or lead |
| `DELETE /support-desk/api/v1/desks/:desk_id/tickets/:reference/participants/:email` | Remove participant | Desk agent or lead |
| `POST /support-desk/api/v1/desks/:desk_id/tickets/:reference/macros/:macro_id/apply` | Apply shared response and ordered actions | Desk agent or lead |
| `GET /support-desk/api/v1/desks/:desk_id/tickets/:reference/transcript.pdf` | Download complete staff transcript | Desk agent or lead |
| `GET /support-desk/api/v1/desks/:desk_id/macros` | List shared macros | Desk agent or lead |
| `GET /support-desk/api/v1/desks/:desk_id/reports` | Status, SLA, first response, and satisfaction aggregates | Desk lead or site administrator |

Mutations use normal Discourse CSRF protections for browser sessions and API-key authentication for integrations. Every mutation records the actor and emits the same domain events regardless of channel. API errors use standard Discourse error responses; invalid input is `400`, unauthenticated requests are `401`, authenticated but disallowed users are `403` for staff routes, and missing or unauthorized customer tickets are `404`.

## Desk administration

Site administrators create desks and choose incoming, agent, and lead groups. Desk leads can update portal branding, trusted hosts, SLA targets/rules, and automatic closure settings. Desk creation and group membership selections are auditable. The feature-level site setting controls availability; desk creation is rejected while disabled.

## Email interface behavior

- Inbound message association order: existing message-header match, then supported case-insensitive subject ticket reference for the receiving desk, then create a new ticket.
- References are only resolved inside the desk associated with the destination address. Invalid, foreign-desk, and unknown references never attach to another ticket.
- A recognized agent email command is applied only when the sender belongs to the desk agent/lead group. Customer command-like text remains ordinary content.
- Agent email commands invoke the same status, assignment, macro, and note services as browser and integration operations.
- Every outbound ticket subject contains the stable desk ticket reference. Customer-facing mail contains public replies only; internal notes are never included.

## Response field rules

- Staff ticket representations may include internal notes; customer portal ticket representations must not contain an `internal_notes` field or equivalent content.
- Portal list and detail responses are non-cacheable and should use `Cache-Control: no-store`.
- Public attachment links are included only when the viewer is authorized for the ticket. Signed portal session state is not an authorization substitute for current ticket membership.
- Ticket references are strings and remain stable if the source Topic title or status changes.
