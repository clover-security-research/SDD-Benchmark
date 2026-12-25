# Email-in interfaces

## Trusted gateway

Proposed authenticated local relay handoff fields are relay ID, stable delivery ID, envelope recipient list, envelope sender, verified mailbox or null, trusted gateway host and MIME bytes. The relay strips untrusted assertion headers and preserves the same ID on retries. Stamp receipt time server-side. Acknowledge after durable intake. Temporary persistence failures request retry. Send only a versioned delivery ID event to email_mirror. Never log envelope secrets or MIME.

Require one distinct recipient and one unambiguous realm from configured host mapping before account lookup. Require one syntactically valid From mailbox matching the trusted assertion under Zulip email normalization. Never authorize from Reply-To, a display name or the token alone. Reject unverified polling submissions on new routes.

| Recipient local part | Resolution |
| --- | --- |
| channel+&lt;decimal stream ID&gt;+&lt;token&gt; | Match realm and channel, compare token in constant time and require enabled route. Subject after normal cleanup selects topic. |
| reply+&lt;token&gt; | Resolve digest, realm and intended author. Ignore subject. Require readable live reference and enabled current destination. |
| Unknown ordinary alias | Only after excluding reserved, malformed and legacy routes, resolve review policy. Add escaped attempted alias as plain text without routing secrets. Require the same posting checks. |
| Conflicting, invalid, disabled or unauthorized route | Reject without fallback. Never reinterpret a failed route as another kind. |

When EMAIL_IN_ENABLED is false, retain original gateway behavior on legacy hosts. New-format queued deliveries must still check the switch and fail closed. With the feature enabled, leave DM notifications and replies unchanged. For each eligible channel notification set Reply-To to reply+&lt;fresh token&gt;@&lt;gateway_host&gt; using the principal message or last included message. Keep recipients and cadence. Disabled channels use a non-posting reply address.

## Channel settings

Proposed authenticated GET and PATCH `/api/v1/streams/{stream_id}/email_in` with corresponding web JSON routes. Require feature availability, access_stream_by_id and current can_administer_channel_group authorization. PATCH takes a required JSON boolean enabled using Zulip parameter conventions. Repeating a value succeeds without token rotation. Both return standard success fields plus enabled and email, formatted as `channel+<channel_id>+<token>@<gateway_host>`. Use no-store responses. Use standard Zulip errors for invalid parameters and indistinguishable inaccessible or missing targets. Never include an address in errors, bulk events or logs.

Show current state, copy control and toggle in channel settings for eligible managers. Explain that recipients still need posting rights. Refresh on opening and after changes. On denial clear cached details. Preserve legacy UI when off. Document both endpoints and legacy availability in OpenAPI and both API changelogs.

Proposed operator command `./manage.py configure_email_in --realm <slug> --host <host> --review default|off|<stream_id>` validates host uniqueness and realm ownership. Configure sender and feedback budgets, retention and realm-specific approved image origins in server settings. Restrict raw inspection to explicitly authorized troubleshooting staff with matching realm scope. No client raw endpoint.

## Content and errors

Enforce normal upload limits on decoded content before publication. Reject empty submissions without usable files. Resolve remote images only through connection-time address enforcement, validating scheme, origin, port and resolved addresses on every redirect. Deny private or special networks unless explicitly approved for that realm and origin. Send no credentials. Bound redirects, time, bytes and decoded dimensions. Leave a visible unavailable-image marker on failure.

Send one actionable plain-text error to the verified From only. Use a generic destination unless current access is confirmed. Quote at most 500 characters of sanitized submitted text after removing addresses with tokens, private metadata, quoted headers and file content. Omit unsafe excerpts. Suppress unverified or ambiguous senders, null return paths, auto-generated mail, delivery reports and excess feedback. Mark automated responses and record suppression reasons.
