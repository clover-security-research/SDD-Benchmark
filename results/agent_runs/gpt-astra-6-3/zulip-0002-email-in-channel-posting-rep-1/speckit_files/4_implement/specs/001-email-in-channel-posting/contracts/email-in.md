# Email-in interfaces

## Mail and queue

On the dedicated gateway accept exactly one distinct envelope destination. A trusted adapter supplies a versioned event with stable receipt ID, receipt time, protected envelope/MIME reference and authenticated verification reference bound to the payload. Strip untrusted assertions. Require exactly one From mailbox matching the attestation. Count each distinct attempt across destinations by normalized sender before route-specific rejection. Excess attempts fail until the configured window resets. Never log payloads or recipient secrets.

| Destination | Result |
| --- | --- |
| `channel+<channel_id>+<token>@<gateway_host>` | Require matching realm, stream and token. Trim decoded subject and validate with normal topic policy, including blank topics. |
| `reply+<reply_token>@<gateway_host>` | Match recipient and current verified mailbox, require live original message in original channel, read current topic under lock and ignore subject. |
| Other unmatched alias | Only in one established realm, use enabled authorized review stream once. Prefix the post with escaped attempted alias, omit secrets and send recovery confirmation. Ordinary move permissions apply. |

Reserve malformed channel and reply forms for rejection. Never recover conflicting, invalid, deleted, disabled or denied routes. Legacy domains retain existing processing. For enabled channel notifications only, replace Reply-To per recipient and notification using the last included message. Preserve selection, body, DM and other legacy behavior.

For unknown, denied, invalid, oversized or throttled mail send one actionable error including applicable limit or reset information. Return only to verified From. Suppress automated mail, delivery reports, null reverse paths and unverified returns. Check visibility again before naming any destination. Remove secrets, attachments and inaccessible target details before quoting up to 500 characters of available plain body. Use generic wording when visibility is unknown.

## Proposed authenticated REST API

Paths relative to /api/v1. Use Zulip result/msg envelopes, form parameters, normal authentication, CSRF and translated errors. Require available realm and accessible stream. Return indistinguishable errors for hidden and absent targets. Never cache address responses or broadcast tokens.

| Method and path | Input and successful output |
| --- | --- |
| GET /streams/{stream_id}/email-in | Channel managers or authorized realm admins receive address and enabled boolean. |
| PATCH /streams/{stream_id}/email-in | Realm admin sets enabled boolean and receives updated state. |
| GET or POST /streams/{stream_id}/email-in/grants | Realm admin lists grants or supplies email and display_name to approve a mailbox. Return grant IDs, mailbox and external display name. Approval never replaces per-delivery verification. |
| DELETE /streams/{stream_id}/email-in/grants/{grant_id} | Realm admin revokes scoped grant immediately. Return success. |
| GET or PATCH /realm/email-in | Realm admin reads or sets review_stream_id. Require accessible restricted channel on write. Return nullable ID only if visible. |

Reject inconsistent inputs with HTTP 400 and unauthorized administrative changes with 403 after visibility checks. Render copy and status separately from mirror settings, show save errors and refresh on reopen. Mark external authors visibly across clients via a server-controlled display name suffix. Never expose their mailbox through public profile data.
