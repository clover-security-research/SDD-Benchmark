# Phase 0 Research

All items below were NEEDS CLARIFICATION or design choices; each is
resolved without outside input. Code references are to the current tree.

## R1. Where does the new per-channel address live?

- **Decision**: Add `email_in_enabled` (bool, default False), `email_in_token` (unique, regenerable, 32 hex chars) and `email_in_allow_external_senders` (bool, default False) to `Stream`. Address = existing `EMAIL_GATEWAY_PATTERN % "<channel-name-slug>.<token>"` format via `encode_email_address`.
- **Rationale**: Spec wants one shareable address per channel. The existing `ChannelEmailAddress` is per-(channel, creator, sender) and its `sender` is a fixed user or the gateway bot, i.e. attribution is bound to the address, not the email sender. Token reuse of that table would conflate two security models.
- **Alternatives**: New `ChannelInboundAddress` table (more joins on the SMTP-time lookup, no benefit for one-address-per-channel); reuse `ChannelEmailAddress` with a null sender (nullable FK ripples through `check_access_for_channel_email_address`, export, and the web UI).
- **Legacy addresses**: Continue to work unchanged (spec Assumption). They keep their existing (unauthenticated, fixed-sender) semantics and are documented as deprecated; retirement is a separate follow-up, not in this plan.

## R2. How is sender authentication evidence obtained (FR-006)?

- **Decision**: New `zerver/lib/email_mirror_auth.py` exposes `get_sender_authentication(message) -> SenderAuthResult(authenticated: bool, domain: str | None)`. It parses `Authentication-Results` headers (RFC 8601), accepts only headers whose authserv-id equals the operator-set `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`, and requires `dmarc=pass`, or `dkim=pass` / `spf=pass` with `header.d`/`smtp.mailfrom` domain aligned (relaxed) with the `From` header domain. If the setting is unset, every message is unauthenticated. Only the topmost matching header counts, so an attacker-supplied header lower in the message cannot override the MTA's.
- **Rationale**: Zulip's built-in SMTP server and IMAP poller do not themselves verify SPF/DKIM; production operators typically sit behind an MTA (Postfix + opendkim/opendmarc, or a provider) that stamps `Authentication-Results`. Parsing it is dependency-free and testable. Cloud's upstream MTA is configured to strip inbound `Authentication-Results` and stamp its own.
- **Alternatives**: Verify DKIM in-process with `dkimpy` + `dnspython` (new dependencies and DNS egress that bypasses Smokescreen; deferred as an optional follow-up behind the same function). Trust `From` (explicitly rejected by FR-006).
- **Risk / sign-off**: Security-sensitive; flagged in the Constitution Check. Misconfigured operators who don't strip untrusted headers weaken this; docs must say so, and the default (unset) fails closed.

## R3. Permission checks and attribution (FR-005, FR-007, FR-008)

- **Decision**: In `process_stream_message`, for a new-style address: realm = `stream.realm`; if authenticated, look up the `From` address in that realm with `get_user_by_delivery_email`-style exact match, require `is_active`, not `is_bot`; then call `access_stream_for_send_message(user, stream, forwarder_user_profile=None)` (same function in-app posting and the legacy path use) and post with `check_send_message` as that user so posting policy, guest, and topic policy checks match the app.
- **Rationale**: Reuses the single authorization path, which `validate_to_address` already uses. Using `check_send_message` (as the existing reply path does) rather than `internal_send_stream_message` keeps policy enforcement identical.
- **Alternatives**: Use `internal_send_stream_message` with `email_gateway=True` (skips some checks, intended for the bot).

## R4. Reply addresses (FR-004, FR-010, FR-011)

- **Decision**: Keep `MissedMessageEmailAddress` (already one user + one message, hence topic). Add `MISSED_MESSAGE_ADDRESS_LIFETIME_DAYS = 90` and reject when `timestamp` is older; require authenticated sender whose address matches `user_profile` (delivery email); keep the existing active check; extend `validate_to_address` and `process_missed_message` for DM and channel replies; delete addresses of a user in `do_deactivate_user`; drop `Auto-Submitted` (anything other than `no`), `Precedence: bulk|list|junk`, and `List-Id` mail. Expired-address cleanup via a cron-run management command.
- **Rationale**: Existing code never compared the sender to the address owner; the token alone authorized posting. Lifetime and sender binding close that gap without a schema change (the `timestamp` column already exists and is indexed).

## R5. Bounce policy and loop prevention (FR-019–FR-021, US5)

- **Decision**: New `email_mirror_bounce.py`: `maybe_send_bounce(message, reason, auth_result, target_channel_visible_to_user)`; sends only when `auth_result.authenticated` and the From address resolves to an active user in the realm; quotes at most 1000 chars of the sender's own text and names the channel only if `access_stream_by_id`-style visibility passes; otherwise a generic reason. Unauthenticated/unmatched: no bounce (SMTP-time 550 for unmatched). Rate-limited with a `RateLimitedObject` keyed by recipient address (`RATE_LIMITING_BOUNCE_RULES`, default 5 per hour). Sent through the existing `send_email` with a new `zerver/emails/` template from `NOREPLY_EMAIL_ADDRESS`, with `Auto-Submitted: auto-replied`.
- **Rationale**: Only authenticated senders can receive content, so the gateway can't be used for backscatter or channel enumeration. Existing TODO in `process_message` ("notify sender of error") is the hook point.
- **Alternatives**: Notification Bot DM to the user (used today for reply failures); kept for in-realm reply failures, but email is required here since senders may be reading only email.

## R6. Unmatched mail and SMTP-time behavior (FR-022, US6)

- **Decision**: `handle_RCPT` already returns `550 5.1.1` for unknown tokens; add a structured audit log line (sender, peer, outcome, token prefix only). Worker path (IMAP/`send_to_email_mirror`) logs the same line through one helper `log_email_mirror_event`. No `#email` fallback channel. Responses never distinguish "token valid, channel disabled" from "unknown token" (both generic `550 5.1.1 Bad destination mailbox address`).
- **Rationale**: Matches FR-022 and the anti-enumeration rule in US5.3. "Audit record visible to admins only" is satisfied by operator-readable `email_mirror.log` (spec FR-027 requires logging, not a UI).

## R7. Dedupe and rate limits (FR-012, FR-025, edge cases)

- **Decision**: Redis `SET NX EX 86400` keyed by `(stream_id or reply token hash, Message-ID, recipient address)` in the worker before posting; fall back to hash of (From, Date, Subject, body prefix) when Message-ID missing. Reuse `RateLimitedRealmMirror` for realm; add `RateLimitedSenderMirror` keyed by normalized From address (`RATE_LIMITING_MIRROR_SENDER_RULES`). Both enforced at `validate_to_address` (SMTP time) and again in the worker for IMAP-delivered mail. Multiple recipient addresses: each is a separate queue event, so each channel is posted once.
- **Rationale**: Redis is already used for rate limiting; no new table.

## R8. Content fidelity and attachments (FR-013–FR-015)

- **Decision**: Keep `construct_zulip_body`/`extract_body` (HTML→Markdown already exists via `html2text`-style converter). Enforce `MAX_FILE_UPLOAD_SIZE`/realm quota by catching `JsonableError` from `upload_message_attachment` per part and reporting rejected parts to the bounce (US3.6) rather than failing the whole message. Walk MIME with a part-count and depth cap (`EMAIL_MIRROR_MAX_PARTS = 50`). Inline images (`Content-ID` + `cid:` references, or `Content-Disposition: inline`) are uploaded the same way and referenced as Markdown images so the existing thumbnail queue picks them up. Attachment owner is the resolved sender (so access follows the message audience).
- **Rationale**: `upload_message_attachment` creates the `Attachment` row, quota accounting, and enqueues thumbnailing; nothing new is needed.

## R9. Remote images and SSRF (FR-016–FR-018)

- **Decision**: Do not fetch during posting. Post the message with the image as a plain link, record a `{message_id, url}` event on a new `email_remote_images` queue (`zerver/worker/email_remote_images.py`). The worker fetches with `OutgoingSession` (Smokescreen in production) using `stream=True`, 5s connect/10s read timeout, 10 MB cap, ≤3 redirects followed manually, each hop validated by `is_public_http_url()` (scheme http/https, resolves only to globally routable addresses via `ipaddress` — rejects private, loopback, link-local incl. 169.254.169.254, multicast, reserved, IPv4-mapped IPv6, and non-default ports are allowed only 80/443), `Content-Type: image/*` check, then `upload_message_attachment` as the sender and `do_update_message` of the message body (edit by the gateway) to swap the link for the uploaded image; failure leaves the link.
- **Rationale**: Defense in depth: Smokescreen blocks private ranges in prod, but dev and some self-hosted installs have no proxy, and DNS rebinding means checking only the hostname is insufficient. Resolving in-app and connecting by pinned IP is not possible with `requests` over a proxy, so the guard (a) validates literal IPs and all resolved A/AAAA, (b) relies on Smokescreen at connect time, and (c) refuses to fetch at all if neither a proxy nor the guard can be applied. Redirects are manual so each hop is re-validated (spec edge case).
- **Alternatives**: Inline fetch during posting (blocks the mail worker; `MAX_CONSUME_SECONDS = 5`); reuse `embed_links` worker (designed for URL previews, different limits, no upload).
- **Spec note**: Internal image servers are intentionally unsupported (FR-017).

## R10. Channel settings UI and API (US4)

- **Decision**: Extend the existing "Email address" section in channel settings (`stream_edit.ts`, `web/templates/stream_settings/`) which already has a copy modal: show the new address (when the server setting and channel flag are on), a toggle "Allow posting by email", an admin-only checkbox "Accept email from senders without an account (unverified)", and a "Regenerate address" button with confirmation. Visibility uses the same check as the existing `GET /streams/{id}/email_address` (`access_stream_by_id`, subscribers-only for private channels). Toggle/regenerate require channel admin permission (`can_administer_channel_group`). New fields are sent in `stream` objects and `stream op=update` events.
- **Design flags for a maintainer**: exact copy and placement of the controls (no mockups exist); whether non-admin members see a read-only address (assumed yes, matching spec FR-001/FR-003).

## R11. Logging and retention (FR-027, FR-028)

- **Decision**: One helper emitting `email_mirror: outcome=<posted|rejected|bounced|unmatched|dropped> sender=<addr> user_id=<id|-> channel_id=<id|-> reason=<code>`; the existing `redact_email_address` is applied to free text, tokens are logged as the first 6 characters. The gateway does not persist raw MIME beyond the RabbitMQ message; so FR-028 is satisfied by default, and the docs state that operators who add debug capture must expire it within 7 days. No new retention job is built.
- **Rationale**: Avoids introducing a raw-mail store solely to then expire it.

## R12. Suggested commit/PR sequence

1. Reply-address hardening (lifetime, sender binding, auto-mail drop, deactivation invalidation) — independently useful, separate PR.
2. `email_mirror_auth` + tests.
3. Stream fields, migration, actions, events, API + OpenAPI/changelog.
4. New-address routing and attribution in `email_mirror.py` + SMTP-time checks + dedupe + rate limits.
5. Bounce module and templates.
6. Attachments/inline image hardening.
7. Remote image worker + URL guard.
8. Web UI + node tests + help center + operator docs.

## R13. Server-wide switch (FR-024)

- **Decision**: `EMAIL_GATEWAY_CHANNEL_POSTING_ENABLED = False` in `zproject/default_settings.py`, documented in `prod_settings_template.py`. When false, new-style addresses are rejected at SMTP time and not returned by the API/UI. Legacy addresses are governed by their existing behavior.
