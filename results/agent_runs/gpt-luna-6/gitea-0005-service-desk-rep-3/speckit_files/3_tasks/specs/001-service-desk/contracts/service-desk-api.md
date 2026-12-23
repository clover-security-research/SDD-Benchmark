# Service Desk Interface Contract

This is the planned external contract for the implementation. REST routes must be added to Gitea API v1 and documented in its generated Swagger specification. All list endpoints use Gitea pagination and `X-Total-Count`.

## Authorization and privacy

- Instance administration controls the default-off global Service Desk switch.
- Repository administrators manage repository desk settings and agent teams.
- Desk agents are selected team members plus users with issue-write access. A desk-only grant does not grant repository source or pull-request access.
- A desk request is visible only to authorized agents and its reporter/CC participants, regardless of repository visibility. Normal issue integrations and API routes must apply the same request filter.
- Portal requests require an unexpired verified-address session. That session can access requests only where its normalized address is reporter or participant.
- Public reply endpoints accept participant content and attachments. Internal-note endpoints require agent access. Internal note fields never appear in customer responses or standard public issue/comment webhook payloads.

## REST API v1

Base paths:

- Repository operations: `/api/v1/repos/{owner}/{repo}/service-desk`
- Instance administration: `/api/v1/admin/service-desk`

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET /api/v1/admin/service-desk` | Read global enablement | Instance administrator |
| `PATCH /api/v1/admin/service-desk` | Change global enablement | Instance administrator; audit the change |
| `GET /api/v1/repos/{owner}/{repo}/service-desk` | Read desk configuration and intake availability | Repository administrator or desk agent |
| `PATCH /api/v1/repos/{owner}/{repo}/service-desk` | Update enablement, agent teams, acknowledgement, web form and image-save option | Repository administrator; audit changes |
| `GET /api/v1/repos/{owner}/{repo}/service-desk/requests` | List requests; supports `state`, `unassigned`, `assigned_to_me`, `waiting_on_customer`, `escalated`, `page` and `limit` | Desk agent |
| `GET /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}` | Read request, participants and authorized conversation entries | Desk agent |
| `POST /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/replies` | Add a public reply and deliver it to participants | Desk agent |
| `POST /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/notes` | Add an agent-only internal note | Desk agent |
| `GET /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/participants` | List participants and contact details | Desk agent |
| `POST /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/participants` | Add a deduplicated CC participant | Desk agent |
| `POST /api/v1/repos/{owner}/{repo}/service-desk/requests/{index}/escalations` | Create/link an engineering issue with an agent summary | Desk agent; target must be owned by the desk owner |

Request and reply responses use normal issue identifiers and fields, augmented with `source`, `workflow_status`, `participants`, `escalation`, and public conversation entries. Participant email addresses and internal notes are returned only to agents. Existing issue endpoints may return a request only after the same desk permission check; they must not become an alternate privacy path.

Mutations return the updated object or created resource with Gitea's standard status conventions. Invalid input returns a client error; inaccessible or non-existent private requests return a response that does not disclose request existence. Detailed JSON request/response structs and error codes are finalized in the implementation's Swagger definitions.

Agent-authored comments may include standalone `/close`, `/reopen`, `/label <name>`, `/assign <username>` or `/escalate <owner>/<repo>` lines. Commands are extracted from newly authored content, authorized as agent actions and applied only after the comment has been saved. Customer replies and quoted email history do not execute commands; action lines are not included in customer-facing mail.

## Public web interfaces

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET /{owner}/{repo}/service-desk/new` | Render an enabled repository request form | Anonymous; desk and form must be enabled |
| `POST /{owner}/{repo}/service-desk/new` | Validate captcha/configured attachment policy and create a request | Anonymous; desk and form must be enabled |
| `POST /service-desk/sign-in` | Email a one-time sign-in link to a participant address | Anonymous; response does not reveal whether the address is known |
| `GET /service-desk/sign-in/{token}` | Consume an unexpired single-use link and establish a portal session | Anonymous; token valid for seven days |
| `GET /service-desk/requests` | List the signed-in address's requests across desks | Verified portal session |
| `GET /service-desk/requests/{request_id}` | Read one request's public replies and attachments | Session address is reporter or participant |
| `POST /service-desk/requests/{request_id}/replies` | Add a public reply with attachments | Session address is reporter or participant |
| `POST /service-desk/sign-out` | Clear portal session | Verified portal session |

Portal sessions expire after 12 hours. Sign-in responses and invalid/expired token pages must not expose request existence, participants or content.

## Email interface

- Each enabled desk publishes a unique intake address using the configured incoming-email address template. A message with no recognized request key creates one request; a valid request-specific reply address or recognized message reference adds a public reply to that request.
- Outbound mail includes a request-specific reply address and message-reference headers. Replies from unknown addresses add that address once as a CC participant.
- Automated replies are ignored. Processed message identifiers make repeated IMAP delivery idempotent.
- Public replies, acknowledgements and close/reopen notices go to the reporter and all current CC participants. Internal notes are never emailed to them.

## Webhook events

Desk repositories can subscribe to `service_desk_request`, `service_desk_reply` and `service_desk_escalation` events. Public replies also emit the normal issue/comment events. Internal notes use a separate `service_desk_internal_note` event and are delivered only to an explicitly configured service-desk integration authorized to receive private notes. Standard issue/comment webhook payloads never contain internal-note text or participant email addresses unless the receiving integration has the corresponding desk permission.

