# Research: Email-In Channel Posting

Findings come from reading `zerver/lib/email_mirror.py`,
`email_mirror_helpers.py`, `email_mirror_server.py`, `worker/email_mirror.py`,
`models/streams.py` (`ChannelEmailAddress`), `models/scheduled_jobs.py`
(`MissedMessageEmailAddress`), `views/streams.py` (channel email endpoint) and
`worker/thumbnail.py`.

## R1. Address model

- **Decision**: Add `ChannelInboundAddress` (one row per channel: realm, channel, secret token, `enabled`, dates). Keep `ChannelEmailAddress` working unchanged.
- **Rationale**: Today's `ChannelEmailAddress` is unique on (channel, creator, sender) and posts as a fixed `sender`. Reusing it would conflate "post as this fixed user" with "post as whoever emails", and would put token regeneration/disable semantics onto addresses that already exist in the wild. Spec requires existing addresses to keep working.
- **Alternatives**: Add a nullable-sender row to `ChannelEmailAddress` (rejected: breaks `unique_together` and the `check_access_for_channel_email_address` assumptions). Reuse `Stream.email_token` (a legacy field; rejected: no `enabled`, and is a legacy path).
- Token: `secrets.token_hex(16)` (128 bits), same encoding as `encode_email_address`, so `decode_email_address` and slug-prefix handling are reused. Lookup order in `process_message`: missed-message token, `ChannelInboundAddress`, legacy `ChannelEmailAddress`, otherwise unmatched.

## R2. Sender verification (FR-006)

- **Decision**: Trust only an `Authentication-Results` header whose authserv-id equals new setting `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`. Require `dmarc=pass` (or both `spf=pass` aligned and `dkim=pass` aligned) for the `From` domain. Any other copies of the header are ignored. The SMTP receiver strips or ignores upstream `Authentication-Results` headers so a sender cannot inject their own. With no setting configured, channel posting-as-sender is off and only reply-token posting works.
- **Rationale**: The existing code does no sender authentication; `From` is forgeable. Authentication belongs at the MTA that sees the connecting IP and signatures; Zulip must trust only that MTA's header (RFC 8601 §5).
- **Alternatives**: Zulip does DKIM/SPF itself (rejected: needs the connecting IP and a DNS stack; heavy, and fragile behind relays). Trust `From` (rejected by spec).
- Reply tokens: the token is a bearer secret bound to a user, so the mail is verified without header checks, but the `From` address is not used for attribution and the token is rejected unless used for the issued user (FR-005 scenario "used by someone other than the user": enforced by comparing the verified `From` to the token user when auth results are present; if the gateway provides none, the token alone authorises, as today). This ambiguity is resolved: **when the trusted header is present and `From` verifies to a different user, reject**.

## R3. From to user mapping (FR-007/008)

- **Decision**: Realm comes from the address row. Match with `UserProfile.objects.filter(realm=realm, delivery_email__iexact=addr, is_active=True)` (real address, not the visibility-masked `email`). Unmatched verified sender → failure notice "not a member". Bots excluded. Posting goes through `check_send_message` (the same path as in-app and `send_mm_reply_to_stream`), not `internal_send_stream_message`, so permission/topic/archived/waiting-period rules apply. Attribution: client "Internal"→ new client name `Email`? Reuse the existing `email_gateway=True` flag where the message-sending layer supports it, so the UI shows the same "via email" cue as today.
- **Alternatives**: `internal_send_*` (rejected: bypasses permission checks, violating FR-011).

## R4. Reply tokens (FR-004/005)

- **Decision**: Reuse `MissedMessageEmailAddress` (already user+message-bound, `timestamp`, `times_used`). Add `MISSED_MESSAGE_ADDRESS_TTL_DAYS` (default 30). On use: reject if expired, user inactive, or `access_stream_for_send_message` fails (already done in `validate_to_address`, but not in `process_missed_message`; add it). "Any channel message": confirm `create_missed_message_address` is called for every notification trigger including followed-topic/stream-email triggers (audit in tasks; add test per trigger).
- **Rationale**: Existing, battle-tested; avoids a second token system.

## R5. Remote and inline images (FR-017/018/025)

- **Decision**: Inline image parts (`Content-ID`, `cid:` references) are uploaded synchronously through `upload_message_attachment` (already limited by size/quota) and the `cid:` reference rewritten to the upload URL. Remote `<img src=http(s)://…>` are not fetched during `consume`. The message posts first with the link in place, and an `email_in_images` queue worker fetches, uploads, and then updates the message via the edit-message action machinery (`do_update_embedded_data`-style rewrite, same pattern as `thumbnail` worker). Alternatively, if the fetch completes under a short budget it is inlined. Decision: **post immediately, then edit** to meet SC-001 and FR-024.
- Fetcher: `OutgoingSession` (goes via Smokescreen when `PROXY` configured) **plus** an application-level guard that resolves the host, rejects any non-`ip.is_global` address, pins the validated IP for the connection, and re-validates on each redirect (max 3). Caps: 10 MB body streamed, 10 s total, `Content-Type` image/* and pyvips sniff must agree.
- **Rationale**: Defence in depth: Smokescreen is not guaranteed in dev/self-hosted, and DNS rebinding needs IP pinning.
- **Alternatives**: Reuse the Markdown remote-image "thumbnail via camo" path (rejected: it proxies to the viewer and doesn't store attachments).

## R6. Failure notices and unmatched mail (FR-019–023)

- **Decision**: New `send_inbound_failure_notice(realm, to_address, reason_code, original_subject, received_at)` using `queue_event_on_commit("email_senders", ...)` with a new Jinja email template (no body). Reasons are a fixed enum (`channel_unavailable`, `permission_denied`, `too_large`, `malformed`, `rate_limited`, `not_a_member`). "Unavailable" deliberately covers unknown/disabled/no-access to avoid revealing private channels. Rate limit per sender address and per realm via `RateLimitedObject` subclasses (as `RateLimitedRealmMirror`). Unverified: raise `SMTPRejected` during `handle_RCPT`/`DATA` where possible, otherwise silently drop and log. `Auto-Submitted` ≠ `no`, `Precedence: bulk/junk/list`, and empty `Return-Path: <>` are never posted nor answered.
- Unmatched: `UnmatchedInboundEmail` rows (token hash not stored, recipient local-part redacted, sender, subject, received time, raw-MIME path) with `RealmAuditLog`-style logging. **Decision**: because an unmatched address has no realm, records are instance-scoped and viewed via the `list_unmatched_email` management command (server operators) and, when the local part resolves to a regenerated/disabled address's tombstone realm, shown to that realm's admins. For this release, realm-admin visibility is limited to disabled addresses (realm known). Controlled by `EMAIL_IN_RECORD_UNMATCHED` setting. Needs maintainer confirmation.

## R7. Dedup, rate limits, retention (FR-013/026/027)

- **Decision**: `InboundEmailRecord` unique on (channel, `sha256(Message-ID)`) inserted inside the posting transaction; `IntegrityError` → skip. Missing Message-ID: hash the raw body instead. New rules `RATE_LIMITING_MIRROR_SENDER_RULES`. Raw MIME is written to `settings.EMAIL_IN_RAW_STORAGE_PATH` (mode 0600, server user) and removed by a daily `prune_inbound_email` cron after `EMAIL_IN_RAW_RETENTION_DAYS` (default 7).

## R8. Settings UI and API (FR-001–003, SC-009)

- **Decision**: Add to the existing channel "Email address" modal: always show the channel inbound address, an enable toggle and a "Regenerate" button (admin-only). New REST endpoints under `/json/streams/{id}/inbound_address`; private channels use `access_stream_by_id`, so inaccessible users get the standard error. Regeneration and enabling are logged in `RealmAuditLog` (new event types).
- Realm gate: instance setting `EMAIL_IN_ENABLED`; per-channel `enabled` defaults to True for new rows on instances with the setting on. Addresses are created lazily on first view and on channel creation.
- Pause note: UI choices (default enabled, who may regenerate) follow the spec; flagged for design review.

## R9. Commit plan

1. Prep: split `email_mirror.py` helpers; no behaviour change.
2. Models + migration + settings.
3. Sender verification + attribution + dedup + rate limits + tests.
4. Reply token expiry/access + any-message coverage.
5. Failure notices + unmatched record + prune command.
6. Inline attachments; remote-image worker + SSRF guard.
7. REST API + openapi + changelog; 8. Web UI + help center.
