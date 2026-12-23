# Service Desk HTTP Contract

This contract covers the user-facing form and portal plus the authenticated Gitea API for integrations. New JSON bodies and responses follow Gitea's API conventions: define structs in `modules/structs`, document routes with Swagger comments, paginate list operations, set `X-Total-Count`, and use the standard error response.

## Authenticated repository API

Base path: `/api/v1/repos/{owner}/{repo}/service-desk`

All API operations require a valid Gitea API credential and repository Service Desk administration/agent permission as appropriate. Issue-write users retain the desk request capabilities allowed by the feature policy. A Service Desk unit grant does not grant code, pull request, or unrelated repository access.

| Method and path | Purpose | Authorization and invariants |
|---|---|---|
| `GET /api/v1/repos/{owner}/{repo}/service-desk` | Read desk settings and enabled state. | Requires desk agent access. Never returns intake secrets or raw token material. |
| `PATCH /api/v1/repos/{owner}/{repo}/service-desk` | Enable/disable the desk, set agent teams, acknowledgement, web-form state, and image-retention state. | Requires repository administrator access. Fields are optional; changes to enablement, team grants, and form state are audited. |
| `GET /api/v1/repos/{owner}/{repo}/service-desk/requests` | List requests with filters for state, source, unassigned, assigned-to-current-agent, waiting-on-customer, and escalated. | Requires desk agent access. Supports standard pagination and total count. Generic issue lists continue to omit desk requests. |
| `GET /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}` | Read request details, participants, public replies, internal notes, and escalation state. | Internal notes and participant email addresses require desk-agent permission. Non-agent integrations receive no internal note content. |
| `POST /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/participants` | Add a customer email participant. | Requires desk agent access. Duplicate normalized addresses are idempotent; added participants receive only subsequent public replies. |
| `DELETE /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/participants/{participant_id}` | Remove a participant from future notification delivery. | Requires desk agent access. The reporter remains represented on the request for attribution. |
| `POST /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/escalations` | Create the linked engineering issue from a summary and eligible target repository. | Requires desk agent access. Target repository must have the same owner as the desk repository. The acting agent gains no target repository access. |

Request listings use `page` and `limit`. List responses include the standard `X-Total-Count` header. API responses never expose portal token digests, email routing keys, or other credentials.

## Public request form

| Method and path | Request | Result |
|---|---|---|
| `GET /{owner}/{repo}/service-desk` | No body. | Render the form only when the desk and web form are enabled. |
| `POST /{owner}/{repo}/service-desk/requests` | `name`, `email`, `subject`, `description`, optional attachments, and the instance-configured CAPTCHA response when required. | Create a request with the same participant and notification rules as email intake, then show a non-sensitive confirmation. Reject invalid/missing fields and inaccessible or disallowed attachments through normal form errors. |

The form does not require a Gitea account. It applies the instance's existing CAPTCHA settings and normal upload validation.

## Customer portal

| Method and path | Purpose | Privacy behavior |
|---|---|---|
| `POST /service-desk/sign-in` | Request an email sign-in link. | Return the same response whether the address has matching requests or not. Send a link only to the submitted address; link is single-use and expires after seven days. |
| `GET /service-desk/sign-in/{token}` | Exchange a valid link for an email-scoped portal session. | Consume the token atomically. The cookie authorizes only portal requests and does not sign the visitor into Gitea. |
| `GET /service-desk/requests` | List requests for the verified portal email across desks. | Return only requests where the email is reporter or participant. |
| `GET /service-desk/requests/{request_id}` | Read one participating request. | Return public replies and attachments only; never return internal notes. |
| `POST /service-desk/requests/{request_id}/replies` | Add a public reply and optional validated attachments. | Require a portal session whose verified email is a current request participant. Clear waiting-on-customer; a reply to a closed request reopens it and increments its customer-reopen count. |

Portal lists and details are scoped by the verified email relationship, not by an opaque request identifier alone. Responses for missing and unauthorized request identifiers do not reveal whether another email address has access.

## Email contract

- A new message to an enabled desk's intake address creates a request unless it is recognized as an automatic reply.
- The original sender is the reporter; non-desk addresses in `To` and `Cc` become idempotent participants.
- A request reply address identifies one request. `In-Reply-To` and `References` may also match known outbound message identifiers. A message that cannot be matched becomes a new request only if it was sent to the desk intake address.
- Acknowledgements and public replies go to the reporter and current CC participants. Internal notes do not generate customer email.
- Public reply mail includes the immediately preceding thread message as quoted context. Existing account-bound reply and unsubscribe addresses retain their current behavior.

## Events and integration views

Emit Service Desk events for request creation, public replies, and escalations through Gitea's webhook/event dispatch conventions. Event references identify the repository and request; the event's actor and action are included. Event consumers without desk-agent access do not receive internal note content or participant email addresses. Agent-authorized integration views apply the same visibility policy as the desk workspace.
