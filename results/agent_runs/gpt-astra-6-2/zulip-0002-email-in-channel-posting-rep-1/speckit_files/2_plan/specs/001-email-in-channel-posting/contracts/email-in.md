# Email-in interface contracts

## Gateway and routing

The proposed relay adapter receives authenticated metadata outside the MIME stream: relay ID, durable original-message key stable across redelivery, actual envelope recipient and return path, verified mailbox or explicit absence, and raw bytes. Bind assertions to this submission over an authenticated operator-configured connection. Strip or ignore sender-supplied lookalike fields. Match exactly one parsed From mailbox to the assertion. Map the envelope host to one active realm before user lookup. Unknown host or untrusted ingress fails closed. A relay unable to attest ordinary mail may record an unverified failure only.

On configured new hosts parse exact local-part grammars:

- `channel+<decimal-stream-id>+<opaque-token>` requires a single matching stream/token in the host realm.
- `reply+<opaque-token>` requires the same realm, intended active account and live referenced message. Recheck access to its original stream, current message visibility and posting permission at its current destination. Require enablement for both original and current channels. Ignore the subject.
- Reserve channel/reply namespaces, including damaged structured forms, before fallback. Keep postmaster and recognized legacy address namespaces in their existing dispatch. Only an otherwise unassigned name on a mapped host selects the configured recovery channel.

For all three new routes require deployment, realm and channel enablement, an active same-realm sender, and ordinary posting rights (including guests and registered service accounts). For direct and fallback use existing reply/forward prefix stripping, printable-character filtering and topic truncation. Honor empty-topic-only channels. For missing subjects supply the normal empty topic where allowed and report a topic-policy failure where a named topic is required.

## Content and feedback

Prefer a supported HTML alternative when it carries formatting or image placement, otherwise use plain text. Respect MIME related scopes and character sets. Convert supported paragraphs, emphasis and links to Zulip Markdown. Resolve each CID in place, including unnamed image parts. Append remaining attachments once. Accept a file-only message and reject empty content after import. Apply normal upload permissions, file size and quota checks, plus aggregate raw and decoded size limits.

For remote images allow bounded HTTPS image downloads through policy-enforcing egress. Validate destination at connection time and every redirect, disallow ambient credentials and enforce byte, image type, timeout and redirect limits. A realm-approved enterprise source requires an operator-provisioned exact origin/path and narrowly scoped network policy. Send source-specific credentials only to the configured origin. Replace unavailable images with readable placeholders beside their captions. Use normal upload links and asynchronous thumbnailing so text can become visible first.

Failures have stable reason categories (routing, verification, disabled, denied, malformed, empty, size/quota, rate or processing). Send feedback only to the verified From mailbox. Include a short plain-text excerpt (proposed maximum 240 characters), scrub token-bearing addresses and links, omit attachments, and disclose the target only after a fresh visibility check. If no safe text is available omit the excerpt. Suppress notices for null return paths, automated mail and delivery reports. Outgoing notices carry Auto-Submitted and a null envelope return path.

## Settings and operational interfaces

- Extend `PATCH /api/v1/streams/{stream_id}` with optional boolean `email_in_enabled`. Apply ordinary channel administration checks, return existing success/error envelopes, and propagate the boolean through initial state and stream update events. Report realm/deployment availability separately.
- Add authenticated `GET /api/v1/streams/{stream_id}/email_in_address` for authorized participants with channel access and posting rights. Return the standard success envelope with `email_address`; require an available, enabled destination. Keep the address out of list responses, events and logs. Preserve the existing `email_address` endpoint and its Generate control.
- Show a labeled toggle to channel administrators and a copy action to eligible participants in channel settings. Display unavailable/disabled state, acknowledge copy, and report server rejection if rights change. Support private channels with the same visibility rules.
- Provide operator-only configuration for host-to-realm mapping, independent pilot enablement, recovery stream, verified relay and enterprise sources. Validate same-realm recovery selection. Provide a restricted receipt query by ID, time, sender or target with explicit unknowns. Raw retrieval is separate, access-controlled and audited.
