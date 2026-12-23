# Service Desk Interface Contracts

These contracts describe the user-facing web and API surfaces, inbound mail routing, and integration events. Names and response fields are implementation contracts for the feature; request and response JSON types belong in `modules/structs` and API routes must be documented in Swagger.

## Agent web interface

- `GET /{owner}/{repo}/desk`: queue of open Service Desk requests. Supports pagination and filters for unassigned, assigned to current agent, waiting on customer, and escalated. Each row includes request reference, reporter, last activity, assignee, labels, and state.
- `GET /{owner}/{repo}/desk/{index}`: request conversation and agent controls.
- `POST /{owner}/{repo}/desk/{index}/reply`: creates a public reply, sends it to reporter and participants, and includes prior conversation context in email.
- `POST /{owner}/{repo}/desk/{index}/note`: creates an internal note; never mails customer participants.
- `POST /{owner}/{repo}/desk/{index}/escalations`: creates a linked engineering issue using a target repository owned by the desk owner and an agent-provided summary.
- Repository settings add a Service Desk section for enablement, agent teams, confirmation copy, web form, and image-retention choice. Only repository administrators may change these settings.

All state-changing browser requests use Gitea's normal CSRF protection. Desk access is checked for every handler; repository code permissions remain independent.

## Public web form

- `GET /{owner}/{repo}/support`: returns the form only when that repository's desk and web form are enabled.
- `POST /{owner}/{repo}/support`: accepts `name`, `email`, `subject`, `description`, and optional attachments plus the instance-configured challenge response. Successful submission creates one request and returns a generic acknowledgement with a reference and portal link.

When the form is disabled, both routes return the normal not-found response. Validation uses the instance attachment size/type limits. Challenge verification, CSRF protections where applicable, and request rate limiting run before issue creation.

## Customer portal

- `POST /service-desk/portal/sign-in`: accepts an email address and sends a seven-day link when eligible. The response is the same whether or not requests exist, to avoid address enumeration.
- `GET /service-desk/portal/verify?token=...`: atomically redeems a valid, unused token, sets an HTTP-only secure session cookie scoped to the verified email, and redirects to the portal.
- `GET /service-desk/portal/requests`: paginated requests where the verified address is reporter or participant.
- `GET /service-desk/portal/requests/{id}`: public conversation, state, and participant-authorized attachments for one associated request.
- `POST /service-desk/portal/requests/{id}/replies`: public reply and optional uploads. Sender identity is the verified portal address; posted body text cannot set internal visibility.

Expired, redeemed, malformed, or address-mismatched tokens do not establish a session. Portal responses never include internal notes, internal attachment metadata, unrelated participant addresses, or private engineering updates. Registered reporters see the same request set under dashboard **My requests** only for activated account email addresses associated with those requests.

## REST API v1

Repository-scoped routes under `/repos/{owner}/{repo}/service-desk` expose settings and agent request operations. The user-scoped portal routes expose the verified customer's public request view when the caller presents a valid portal session. Integrations can use the repository routes with an API token only when its user is a selected-team agent or has issue-write access as defined in the spec; repository administrators can manage desk settings.

- `GET /repos/{owner}/{repo}/service-desk`: returns enabled state and configuration visible to an authorized agent; secret routing tokens are never returned.
- `PATCH /repos/{owner}/{repo}/service-desk`: updates enablement, teams, confirmation message, form setting, and image-retention choice.
- `GET /repos/{owner}/{repo}/service-desk/requests`: paginated filtered queue; sets `X-Total-Count`.
- `GET /repos/{owner}/{repo}/service-desk/requests/{index}`: authorized request, participants, public and internal conversation, and escalation summary.
- `POST /repos/{owner}/{repo}/service-desk/requests/{index}/replies`: public reply.
- `POST /repos/{owner}/{repo}/service-desk/requests/{index}/notes`: internal note.
- `POST /repos/{owner}/{repo}/service-desk/requests/{index}/escalations`: create escalation.
- `GET /repos/{owner}/{repo}/service-desk/reporting`: per-desk source counts, median first response, escalation count, and customer reopen count.

These routes use standard API authentication, validation, pagination, and error envelopes. Request/response types are registered with Swagger. Non-agent repository writers do not gain Service Desk access by virtue of generic issue write permissions unless they meet the spec's agent rule. Customer API responses are separate from these agent routes and apply the portal's exact-address scope.

## Incoming email

- New messages addressed to a generated desk address create one issue-backed request when the desk is enabled and the sender is not an automatic responder.
- Public reply messages addressed to a request-specific reply address resolve by its opaque request token. Messages sent to the general desk address resolve only when `In-Reply-To` or `References` identifies an outbound message recorded for that request.
- A reply's From address is the sender. Other addresses in To/Cc become participants except the desk address; duplicates are collapsed by normalized address.
- A recognized sender replying to a request is a public participant reply. A newly introduced sender becomes a participant on that request only.
- Accepted Message-ID values are idempotent. Ambiguous or unrecognized messages are not attached by subject matching.
- HTML-only content is made readable; supported file attachments use normal Gitea limits. Remote image retention follows the setting and the limits in the spec; failures are represented visibly.
- Agent web comments and email replies may include supported quick actions on their own line. Save the reply first, then apply the recognized action. Internal notes are never sent or interpreted as public customer replies.

## Outbound email

- Confirmation goes to the reporter and listed CC participants and contains the request reference and a seven-day portal link.
- Public reply goes to the reporter and all participants, with the prior message included for context and an opaque request-specific reply address in reply headers.
- Internal notes have no customer recipients and are not rendered into mail templates.
- Close and reopen messages go to reporter and participants. New CC participants receive future public replies.
- Mailer delivery failure is logged and retried through existing mailer behavior; request creation is not rolled back after a message has been accepted.

## Webhook events

Deliver Service Desk events through the existing webhook delivery and signature system:

- `service_desk` action `created`
- `service_desk` action `public_reply`
- `service_desk` action `escalated`

The payload identifies the repository, request issue, source, public participants permitted to the integration, and escalation reference where applicable. Internal note bodies, internal engineering updates, portal tokens, and unneeded customer secrets are excluded. Existing issue and comment events remain compatible, but internal notes must not produce a public comment payload.

## Validation responses

Invalid form fields, attachment failures, challenge failures, stale tokens, and unauthorized agents return Gitea's standard validation/authentication errors. Portal requests for an unassociated request return not-found to avoid confirming that another customer's request exists.
