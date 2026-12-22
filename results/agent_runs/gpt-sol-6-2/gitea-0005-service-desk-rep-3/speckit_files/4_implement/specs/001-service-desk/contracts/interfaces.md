# Service Desk interfaces

## Browser and operator controls

| Entry point | Behavior |
|---|---|
| Instance `[service_desk]` | Proposed keys `ENABLED=false`, `PORTAL_LINK_TTL=168h`, `REMOTE_IMAGE_MAX_COUNT=20`, `REMOTE_IMAGE_MAX_BYTES=5242880`, `REMOTE_IMAGE_TIMEOUT=10s`. Reuse existing incoming email, mailer, proxy, attachment and CAPTCHA configuration. |
| Repository settings | Admins enable the desk, grant teams desk-unit write access, edit the acknowledgement template and toggle form and remote images. Surface missing mail prerequisites before enabling the affected channel. |
| `/<owner>/<repo>/desk` | Agent-only queue with open requests by default and unassigned, mine, waiting and escalated filters. Include reporter, last activity, assignee and labels. Request detail supports public replies, internal notes, state changes and approved escalation. |
| `/<owner>/<repo>/desk/new` | Signed-out GET and multipart POST with name, email, subject, description and attachments. Use configured CAPTCHA. On success show a receipt and send the acknowledgement. Disabled forms return 404. Validation errors create no request. |
| `/-/desk/portal` | GET entry and POST address submission with the same response regardless of matching requests. A GET from the sign-in email opens a confirmation page. A POST consumes the link and establishes an address session. Expired or consumed links give a generic failure. |
| Portal request details | Address-scoped public conversation and attachments. Allow public reply and upload with session and CSRF checks. Unknown or outside-scope requests return 404. |
| Dashboard **My requests** | Show request history matching currently verified account addresses. Agent customer history groups verified addresses for one account within the agent's permitted desks. |

## Mail

- Use the `%{token}` position of the configured reply address for `desk-<owner>-<repo>` and `desk-<owner>-<repo>-<index>`. The envelope routing context determines the desk. Reject invalid or ambiguous desk recipients. Do not use the visible To header to gain authority.
- Direct reply address wins. At the plain desk address, use the first known same-desk `In-Reply-To` match, then the newest known same-desk match in `References`. A plain message without a match creates a request. Ignore automatic replies and repeat accepted Message-IDs within a desk. Existing signed personal reply and unsubscribe flows keep their established formats.
- Use the instance sender with the desk display name, request-specific Reply-To and stable Message-ID. Send individual acknowledgements with the reference and portal entry, excluding routing addresses. Public agent replies quote the preceding customer-visible message if available. Send public replies and close/reopen events to eligible participants and normal notifications to authorized watchers. Never include internal notes or engineering content.
- Apply `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` only as standalone lines in an authorized agent comment after save. Strip quoted email history before command recognition. Email escalation requires approval of the proposed customer-safe handoff.

## API v1

Paths below are under `/api/v1/repos/{owner}/{repo}/desk`. Require applicable existing repository token scopes plus desk permissions.

| Operation | Contract |
|---|---|
| GET /requests | 200, paginated agent queue. Accept state and queue filters. Return reference, title, status, reporter, activity, assignees, labels and escalation summary when present. |
| GET /requests/{index}/participants | 200, paginated agent view with role, address, claimed name and verification status. |
| POST /requests/{index}/participants | Accept address and optional name. 201 on add, 200 with existing participant on repeat. Invite the address to verify before sending history. |
| POST /requests/{index}/escalation | Accept target owner/repo, approved title, summary and label names. 201 on create, 200 with existing link on repeat. Return target reference, title and state. Reject unavailable or out-of-owner targets without exposing unrelated repo details. |
| GET /settings | 200 with current repo configuration. Require repo administration. |
| PATCH /settings | 200 with updated configuration. Optional enabled, agent team IDs, acknowledgement template, form, remote images and alias fields. Require repo administration. |

Use `page`, `limit` and `X-Total-Count` for lists. Use existing API error responses for invalid input, absent credentials, forbidden operations and unavailable or out-of-scope objects. Existing issue and comment APIs apply the same read and write checks. A participant never gains ordinary repository permissions by opening a request.

## Integration events

Offer `desk_request_created`, `desk_public_reply` and `desk_escalated` through explicitly desk-authorized subscriptions with existing signing and retry behavior. Include stable event ID, repository and request reference, and event-specific public comment or approved escalation metadata as applicable. Recheck subscription authority before delivery. Applicable existing issue/comment events use desk-aware delivery and visibility checks, including for internal comments. Ordinary hooks never receive restricted payloads. Engineering links resolve through a permission-checked handler and do not embed source details in public engineering content.
