# Research: Email-In Channel Posting

## Existing inbound email architecture

**Decision**: Keep local SMTP and IMAP polling as transport adapters that feed the existing queued `process_message` pipeline. Add route recognition for new channel addresses and reply tokens ahead of legacy decoding; leave legacy decoding available for existing addresses.

**Rationale**: `zerver/management/commands/email_mirror.py` and `zerver/lib/email_mirror_server.py` already converge on `zerver.lib.email_mirror.process_message`. The worker currently identifies channel mail versus missed-message replies, checks current channel access for channel addresses, converts the body, uploads attachments, and sends via `internal_send_stream_message`. Extending this path keeps one permission and delivery boundary and avoids divergent SMTP and IMAP behavior.

**Alternatives considered**: Add a second inbound endpoint or a new mail-processing service. Rejected because these would duplicate the existing transport, queueing, message-send, and permission paths.

## Channel address format and compatibility

**Decision**: Introduce a channel-owned address in the specified form `channel+<channel_id>+<token>@<gateway_host>`, persisted separately from legacy `ChannelEmailAddress` records. Decode new and legacy formats in the same router. Retain immutable channel/realm ID snapshots and token tombstones after rotation or deletion so a known stale route is rejected and never redirected to another channel through catch-all routing. Require a verified sender match on legacy routes that attribute messages to a human; legacy bot/service integrations retain their configured service identity. Require verified sender matching for legacy channel-notification reply tokens, while preserving direct-message reply behavior. Update SMTP recipient validation to queue eligible unknown routes when a catch-all is configured; the worker remains authoritative for final routing and permission checks.

**Rationale**: Current addresses use a random token stored on `ChannelEmailAddress` and encode a fixed Zulip sender. They are already used by users and integrations. A separate record gives the feature one address per channel without changing the legacy sender-selected contract or silently repurposing old tokens. Human sender attribution must still be authenticated, even for those legacy routes. The SMTP handler currently rejects unknown recipient tokens before queueing; catch-all requires a deliberate, bounded exception for eligible unknown destinations, not an early permission bypass.

**Alternatives considered**: Reuse `ChannelEmailAddress` with a gateway-bot sender. Rejected because the existing unique key includes creator/sender and that model's core meaning is fixed-sender routing. Replace all old addresses immediately. Rejected because existing mailing lists and integrations would stop working.

## Sender identity and authentication

**Decision**: Require a trusted sender-authentication result supplied by the configured ingress, and compare the authenticated address with exactly one confirmed identity in the addressed realm. Use the account's verified delivery address for member accounts. For external participants, require a channel-manager authorization plus an email ownership confirmation before enabling posts. Reject missing, failing, or ambiguous identity results. Trust authentication headers only when the configured ingress has stripped sender-supplied copies and inserted its own result.

**Rationale**: The current gateway attributes channel email to the user chosen when the address is generated; it does not validate the message's `From` header and has no SPF/DKIM/DMARC validator. Zulip's user email changes already require confirmation. Identity attribution or content-bearing bounces cannot safely rely on a visible RFC 5322 `From` header alone.

**Alternatives considered**: Match directly against `From`; rejected as spoofable. Trust any `Authentication-Results` header; rejected because the sender can forge it unless a trusted ingress strips and replaces it. Use only the envelope sender; rejected because it is not by itself proof of mailbox ownership or domain authentication.

## External participant representation

**Decision**: Add a channel-scoped external participant record and an explicit external sender relation in message serialization. Require a one-time email confirmation within 72 hours after channel-manager authorization. Do not create guest accounts, mirror-dummy users, subscriptions, or login credentials. Preserve the existing `Message.sender` foreign key, setting external posts' internal sender to the email gateway service user; the external participant relation is the displayed and reply-bound identity. Require the client to render that identity explicitly and avoid exposing realm-level account capabilities to it.

**Rationale**: `Message.sender` is a required `UserProfile` foreign key. Guests are full realm users, while `is_mirror_dummy` is used for imported/deleted user history and can be activated through registration. Neither represents a seatless identity limited to one channel. A separate relation avoids an unsafe user-account shortcut and preserves compatibility for existing message rows.

**Alternatives considered**: Use a guest or mirror-dummy account; rejected because it grants or can gain account access beyond a channel. Make `Message.sender` nullable and replace all sender assumptions in one migration; rejected as a risky, broad rollout change. Show external identity only in message content; rejected because it is not real sender attribution and cannot be reliably used for reply routing.

## Replies and notification behavior

**Decision**: Add channel reply tokens bound to one message and either one confirmed member identity or one active external participant. Use the existing `MissedMessageEmailAddress` flow for direct-message replies. Issue channel reply addresses as `reply+<reply_token>@<gateway_host>`, keep tokens valid while the referenced message is available and the identity remains authorized, and recheck current posting permission on every delivery. Permit email notifications to external participants only when explicitly enabled for that channel-scoped identity.

**Rationale**: Existing `MissedMessageEmailAddress` binds a token to a message and `UserProfile`, and old tokens have no fixed TTL. Reusing the same table for external identities would make its existing user-only invariant unclear and could alter DM behavior. A distinct channel reply record cleanly models the identity union and current authorization check.

**Alternatives considered**: Bind replies to a topic string or a sender-only token; rejected because it can route to an unrelated or ambiguous topic. Add external identities to the existing DM reply table; rejected because channel and DM authorization/identity semantics differ.

## Content conversion, files, and images

**Decision**: Reuse `construct_zulip_body`, the existing HTML-to-Markdown conversion, body cleanup, topic normalization, and `upload_message_attachment`. Enforce current upload size/type limits and make processing atomic from the user's perspective: if a required part fails, do not create a partial post. Fetch remote images only through a dedicated allowlisted fetcher that validates DNS/IP destinations before and after redirects, blocks private/link-local destinations, limits redirects/bytes/time, and retains text if an image fails.

**Rationale**: The existing inbound path already handles MIME, text/HTML choice, footer/quote filtering, attachments, Zulip content limits, and subject-to-topic conversion. Remote image fetching is new and introduces SSRF risk; it needs a narrow, administrator-controlled policy rather than a generic URL fetch.

**Alternatives considered**: Replace the existing MIME converter; rejected because that creates divergent email behavior and regressions. Fetch any remote image referenced in HTML; rejected because it permits SSRF and unbounded worker use. Fail an otherwise valid text post when an optional remote image cannot be retrieved; rejected by the spec's graceful-degradation requirement.

## Catch-all, auditing, and retention

**Decision**: Store a realm's optional catch-all channel and route only mail addressed to the configured gateway host. Distinguish malformed/unknown destination addresses from stale or revoked channel tokens: the former may reach catch-all, while the latter bounce and never reach a different channel. Add a dedicated delivery audit table and administrator-only access. Store delivery metadata only; do not retain raw email or attachments. Keep the existing realm limiter and add a normalized per-sender-address limiter.

**Rationale**: Existing code logs gateway errors with route-token redaction, has realm-level rate limits, and has no inbound raw-message retention store. The existing `RealmAuditLog` records configuration actions; high-volume delivery outcomes need distinct queryable records. Not persisting raw mail removes the need for a retention purge while exceeding the seven-day deletion requirement.

**Alternatives considered**: Put each delivery into `RealmAuditLog`; rejected because it is configuration/history-oriented and a high-volume mail log will have different access and retention needs. Persist raw mail for all deliveries; rejected because the spec only makes this optional and it adds sensitive data and purge obligations. Route all unrecognized tokens to catch-all; rejected because stale private-channel addresses could then leak messages to an unrelated channel.

## API and user interface integration

**Decision**: Preserve `GET /streams/{stream_id}/email_address` as the legacy fixed-sender API. Add `GET` and `PATCH /streams/{stream_id}/inbound_email_address` for the new channel-owned address; add `GET`/`POST /streams/{stream_id}/email_participants` and `DELETE /streams/{stream_id}/email_participants/{participant_id}` for channel-manager authorization; add `GET`/`PATCH /realm/email_in_settings` and `GET /realm/email_in_audit` for realm administrators. Update channel settings UI to view/copy, enable/disable, and rotate the new address. Add an optional external-sender variant to message responses and update all web clients that render channel messages. Document public API changes in OpenAPI and Zulip's double-entry API changelog.

**Rationale**: The existing `/json/streams/{stream_id}/email_address` operation and `web/src/stream_edit.ts` modal already control legacy address generation. Zulip places model writes in actions, API behavior in typed views/OpenAPI, and user-facing help under the Starlight content tree.

**Alternatives considered**: Ship only server configuration and leave channel settings undocumented; rejected because the spec requires channel managers to manage addresses and identity authorization. Return an external participant as a synthetic `sender_id`; rejected because existing clients assume that ID resolves to `UserProfile`.

## Repository references

- `docs/production/email-gateway.md`: local SMTP and IMAP gateway setup and current realm-level rate limits.
- `docs/subsystems/email.md`: email sending conventions and development email testing.
- `docs/subsystems/directory-structure.md`: locations for Django models, actions, views, frontend, and tests.
- `docs/subsystems/schema-migrations.md`: online-safe Cloud migration requirements.
- `starlight_help/src/content/docs/message-a-channel-by-email.mdx`: current end-user email-in workflow and settings UI.
- `zerver/lib/email_mirror.py`: current address decoding, permission checks, body construction, attachment upload, channel posting, and reply handling.
- `zerver/lib/email_mirror_helpers.py`: current token generation and address format.
- `zerver/lib/email_mirror_server.py`: SMTP recipient validation and queueing.
- `zerver/models/streams.py`: current `ChannelEmailAddress` model.
- `zerver/models/scheduled_jobs.py`: current `MissedMessageEmailAddress` model.
- `zerver/actions/message_send.py` and `zerver/lib/streams.py`: standard channel message creation and current send permission checks.
- `zerver/views/streams.py` and `web/src/stream_edit.ts`: current channel address API and settings modal.
