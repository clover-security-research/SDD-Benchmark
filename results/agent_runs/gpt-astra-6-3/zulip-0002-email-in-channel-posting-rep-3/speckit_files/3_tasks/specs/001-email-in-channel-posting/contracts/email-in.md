# Email-in interface contracts

## Trusted intake

The authenticated adapter supplies one envelope recipient, stable opaque delivery ID per recipient, raw RFC email bytes, verified mailbox or explicit verification failure, and bounce/automation metadata. Never trust To, CC, forwarded headers or an assertion supplied inside MIME. Reject unless exactly one parsed From matches the verified mailbox. Use deployment-configured Redis windows across destinations keyed by canonical verified address. Atomic admission must remember the receipt key through retries.

| Envelope local part | Resolution on an approved gateway host |
| --- | --- |
| `channel+<channel_id>+<token>` | Positive decimal Stream ID, matching realm allowed on this host and matching current route token |
| `reply+<reply_token>` | Persistent binding in an allowed realm, matching account and current reference in original channel |
| Ordinary unmatched alias | Consider recovery only on a host identifying exactly one realm |

Use cryptographically random lowercase hexadecimal tokens with at least 128 bits of entropy and respect SMTP local-part limits. Reserve both prefixes even for malformed addresses. Reject wrong hosts, invalid tokens, revoked bindings, disabled routes and ambiguous realms without fallback. Keep reserved traffic separate while the switch is off.

Resolve a single active human account in the destination realm. Denied, inactive or ambiguous accounts cannot use a grant. Only an unmatched verified mailbox with an active channel grant may post via its designated bot. Prefix escaped external label and verified attribution. Enforce current send, private subscription, archive and topic rules on all authors. Issue a fresh Reply-To per eligible recipient notification for its last displayed channel message only when enabled. Ignore reply subjects. Preserve other notifications.

## Settings API and UI

Proposed authenticated JSON resources under `/api/v1` with corresponding web routes under `/json`. Use Zulip parameter parsing, success envelopes and standard JSON errors. Keep existing `/streams/{stream_id}/email_address` unchanged.

| Method and resource | Input and successful result |
| --- | --- |
| GET /streams/{stream_id}/email-in | Accessible channel manager or authorized administrator receives enabled, address and revision. Unprovisioned channels return false and null address. |
| POST /streams/{stream_id}/email-in/address | Manager with channel access creates or replaces address with expected revision (zero initially). Return fresh settings. |
| PATCH /streams/{stream_id}/email-in | Administrator with channel access sets enabled with expected revision. Provision on first enable. Return settings. |
| GET, POST /streams/{stream_id}/email-in/grants | Authorized administrator lists grants or supplies mailbox, label and bot_id to create one. Return grants or created grant with ID. |
| DELETE /streams/{stream_id}/email-in/grants/{grant_id} | Same administrator scope, revoke matching grant and return success. |
| GET, PATCH /realm/email-in | Realm administrator reads or updates recovery_enabled, recovery_stream_id, recovery_bot_id and approved_image_origins. Validate target access and return effective policy. |

Reject stale revisions and invalid policy with validation errors. Use standard indistinguishable inaccessible-channel errors. Redact addresses in logs and prevent response caching. Show state, copy control and confirmed replacement in channel settings, with administrator-only toggle and grants. Refresh after mutation or stale response. Keep legacy controls independent. Operators can revoke reply bindings by internal ID through a realm-scoped management action.

## Files and failures

Allow public HTTP(S) images through restricted outgoing HTTP. For enterprise exceptions require exact approved scheme, host and port and deployment-authorized destination ranges for that realm. Validate DNS and actual connected address on every hop, including redirects. Deny credentials, metadata endpoints and unrelated private destinations. Bound redirects, time, bytes and decoded dimensions. Validate actual image format. Replace failed remote or missing inline images with visible placeholders. Reject invalid or oversized submitted files atomically. Placeholders alone are insufficient content.

Only otherwise eligible active members with an unknown ordinary alias qualify for recovery. Require an enabled administrator-only private recovery channel with current restricted access and posting permission for the recovery bot. Include a sanitized destination and sender attribution. Never infer an external grant for an unknown channel.

Send one correction or diversion notice to the verified mailbox when safe. Distinguish invalid address, permission, missing subject, malformed or empty mail, size, retry window and processing failure with actionable guidance. Use generic text for inaccessible targets. Include only authorized, bounded, secret-redacted sender text and permitted target names. Never include files. Suppress automated mail, bounces and unverifiable returns. Record posted, diverted, rejected, bounced and suppressed outcomes for authorized operators.
