# Email transport and channel settings contracts

## Intake and routing

Input from the trusted connector consists of the stable delivery ID, exact original envelope recipient, envelope sender (which may be empty), authenticated sending mailbox with provenance, and MIME bytes. Accept an assertion only from the configured relay on its authenticated transport. Derive envelope fields from the transport and disregard client-supplied authentication and routing headers. Require exactly one matching From mailbox. Plain SMTP and IMAP without these guarantees remain available for legacy routes only. For an ambiguous host, return a generic delivery failure.

| Envelope destination | Resolution |
| --- | --- |
| `channel+<channel_id>+<token>@<gateway_host>` | Match the full structured address, owning host realm, channel ID and token. Require deployment, realm and channel enablement, active channel and ordinary send rights. Use the decoded subject, including the empty string subject to normal topic policy. |
| `reply+<reply_token>@<gateway_host>` | Require the verified recipient account bound to the referenced message. Ignore the subject. Resolve the message using current access, read its current channel and topic, check both original and current gates, then perform the ordinary send. |
| Existing fixed-sender, missed-message and postmaster addresses | Dispatch recognized legacy formats to their existing handlers. Preserve old notifications already issued and direct-message behavior. |
| Other ordinary local address on an enrolled host | Resolve the configured recovery channel in that realm. Require a verified authorized sender, active enabled recovery destination and its normal posting rights. Include the sanitized attempted destination with the post. |
| Malformed or invalid protected route | Fail directly, including invalid legacy credentials. Never use recovery for failed authorization, disabled destinations, deletions or token/ID mismatch. |

When the deployment and realm are enabled, channel-message notifications use a recipient-specific Reply-To referencing their representative message. Preserve notification grouping, eligibility, batching and preferences. A disabled channel can still be represented in a notification, but delivery to its reply address fails. Repeated replies with distinct ingress IDs are distinct mail.

## Content and failure outcomes

Select one usable HTML or plain representation within the MIME structure. Prefer usable HTML to retain image positions. Keep paragraphs and links, resolve Content-ID references within their related parts, and append remaining usable files as Markdown upload links exactly once. Validate decoded bytes, file type for inline rendering, per-file limits and realm quota with normal upload rules. A file link can supply the entire body. Reject a message with no usable content.

Fetch only supported image resources through controlled egress. Validate scheme, normalized origin, port and resolved destination at every connection and redirect, including DNS changes. Public policy excludes private, local and infrastructure addresses. A realm-specific enterprise route authorizes only its explicit origin and approved network destinations. Never forward credentials across origins. Enforce bounded streaming and type verification. Replace a failed image in place with readable text and remove its external image URL before Markdown rendering. Use normal upload links and thumbnails with ordinary reader permissions.

Send actionable feedback only to a verified From address. Include a short bounded, safely escaped excerpt of the sender's own content and the reason. Show a resolved channel only after a visibility check. Otherwise show a sanitized attempted address without credentials. Suppress outgoing feedback for null envelope sender, automatic errors, invalid or unverified return identity and duplicate deliveries. For failures before trusted identity is available (including transport size rejection), use SMTP failure status without generating a separate email. For oversized mail rejected after authenticated intake, retain only bounded diagnostic data for feedback.

## Settings and compatibility

- Proposed `GET /streams/{stream_id}/email_in` returns `email` (canonical address) and `enabled` (channel switch) in the usual Zulip success envelope. Enforce existing channel-settings visibility in the request realm. Keep tokens out of bulk stream events, logs and unauthorized initial state.
- Proposed `PATCH /streams/{stream_id}/email_in` takes boolean `enabled` and returns normal success. Require an organization administrator with access to the channel. Repeated writes are idempotent. Return standard Zulip access/invalid-channel errors without disclosing private destinations. Notify authorized viewers of status changes via a scoped stream update and refresh effective availability after reconnection.
- Expose recovery-channel selection in realm administration using the existing realm-settings update pattern. Enforce same-realm selection and administrator access on the server. Persist channel ID through renames. Display whether delivery is available and provide an accessible Copy button in public and private channel settings. Gate feature controls on effective deployment/realm configuration.
- Keep the legacy `GET /streams/{stream_id}/email_address` response, sender options and copy workflow intact. Document new API parameters, response fields and events in OpenAPI and the API changelog. Publish self-hosted configuration and trusted-relay prerequisites with release 15.0.
