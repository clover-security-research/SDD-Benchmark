# Phase 0 Research: Email-In Channel Posting

Findings are from the current checkout. No NEEDS CLARIFICATION items remain;
spec Assumptions 8 (token lifetime) and 13 (old-address migration) are settled here.

## 1. Existing behaviour

- `zerver/lib/email_mirror.py` handles two address kinds: channel addresses
  (`ChannelEmailAddress`, unique per `(channel, creator, sender)`; sender is the
  email-gateway bot or a chosen user/bot) and missed-message addresses
  (`mm` + 32 hex, `MissedMessageEmailAddress`, no expiry, `times_used` counted but unbounded).
- `email_mirror_server.handle_RCPT` calls `validate_to_address` (early reject) then enqueues
  `{rcpt_to, msg_base64}` to the `email_mirror` queue; `MirrorWorker` (5 s limit) calls `process_message`.
- Today the channel address trusts the address owner, never the `From` header. Mail posts as `sender`
  (usually the bot). `process_stream_message` swallows failures silently (`ZulipEmailForwardUserError` only logged).
- `ChannelEmailAddress` is deactivated on channel archive (`zerver/actions/streams.py`).
- Realm rate limit: `RateLimitedRealmMirror` (`RATE_LIMITING_MIRROR_REALM_RULES`), applied only at RCPT time.
- `OutgoingSession` forces requests through Smokescreen (default deny of private ranges when deployed).
- The thumbnail worker only processes stored `ImageAttachment` rows; Markdown never fetches remote images.
- Channel-settings UI already has a "copy email address" modal using `GET /streams/{id}/email_address`.

## 2. Decisions

### D1. New per-channel address model; keep old addresses
- **Decision**: Add `ChannelInboundEmailAddress` (one row per channel, lazily created): `email_token`, `enabled`, `date_regenerated`. Address form: `<channel-slug>.<token>@gateway`, with a distinct fixed prefix on the token (`ci` + 30 hex chars, 32 total) so it cannot collide with `mm…` reply tokens or legacy tokens. Existing `ChannelEmailAddress` addresses keep today's behaviour (bot/creator attribution) when the sender-attribution switch is off (spec Assumption 13). When the switch is on, legacy addresses continue to work unchanged and are **not** migrated; documentation tells admins to share the new address.
- **Rationale**: Legacy addresses are bound to a creator/sender and are used by integrations; changing their semantics could break them. A separate table needs no backfill on `zerver_stream` and satisfies FR-001/003/004.
- **Alternatives**: Columns on `Stream` (backfill cost, unique-with-default migration); reuse `ChannelEmailAddress` with `sender=NULL` (breaks its unique constraint and `sender` non-null assumptions, mixes two trust models).

### D2. Sender authentication evidence
- **Decision**: Trust only an `Authentication-Results` header whose authserv-id equals the new setting `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID` (default `None` → no mail is attributed). Accept when `dmarc=pass` (or `dkim=pass`/`spf=pass` with `header.d`/`smtp.mailfrom` aligned to the `From` domain). `email_mirror_server` strips every `Authentication-Results` header not carrying the trusted authserv-id before queueing, so a sender cannot inject one; the worker parses with `email.headerregistry`. Evaluate against `From` addr-spec only; reject multiple/ambiguous `From`.
- **Rationale**: Spec FR-007 and Assumption 9: evidence comes from the receiving infrastructure; unconfigured deployments stay safe (feature does nothing for senders).
- **Alternatives**: Verify DKIM in-app (adds `dkimpy`, key fetching over DNS from the worker, no SPF/DMARC context); trust `From` (rejected by spec).

### D3. Sender resolution and permission check
- **Decision**: `get_user_by_delivery_email(from_addr, realm)` using the realm of the target address only; require `is_active` and not bot-mirror-dummy; then `access_stream_for_send_message(sender, channel, forwarder_user_profile=None)` at delivery time in the worker. Failures map to typed outcomes (see data-model). Never fall back to the gateway bot.
- **Rationale**: FR-006/008/009/011/012; archived-channel and guest rules come from existing function.

### D4. Replies
- **Decision**: Add `expires_at` (default now+30 days; setting `MISSED_MESSAGE_EMAIL_ADDRESS_LIFETIME_DAYS`) and `max_uses` (default 5) to `MissedMessageEmailAddress`; existing rows get `expires_at = timestamp + 30 days` via migration default, `max_uses` default 5. `increment_times_used` becomes an atomic conditional `UPDATE ... WHERE times_used < max_uses` that returns whether it succeeded (prevents race overshoot). Reply sender must equal `user_profile.delivery_email` **and** pass D2. Channel replies re-run `access_stream_for_send_message` for the bound user (already partly done in `validate_to_address`; moved into the worker too). `create_missed_message_address` is already called per notification; verify it covers all channel notification paths (`email_notifications.py`) and add a test per trigger (FR-017). A cleanup in the existing cron deletes rows expired for >7 days.
- **Rationale**: FR-014/015/016, Assumption 8.
- **Alternatives**: Stateless signed tokens (cannot enforce use limit/revocation without a table anyway).

### D5. Deduplication
- **Decision**: Dedupe key `(realm, channel_id or reply_token, Message-ID)` via a unique constraint on the audit table's `dedupe_key` column for posted outcomes (insert-then-post inside the same transaction; `IntegrityError` ⇒ outcome `duplicate`). Mail without `Message-ID` uses a SHA-256 of sender+subject+date+body-digest.
- **Rationale**: FR-013 survives worker retries and MTA double delivery without a second table.

### D6. Content fidelity
- **Decision**: Keep `extract_html_body` conversion (existing Markdown conversion drops scripts/styles/active content; add tests for `<script>`, `javascript:` and `data:` links, event attributes, `<iframe>`, forms). Attachments keep `upload_message_attachment` (quota/size same as in-app; max size = realm upload limit; oversize ⇒ error category `too_large`). Parts with `Content-ID` referenced by `cid:` are stored as uploads and the reference rewritten to the upload URL (FR-020). Remote `http(s)` image URLs in HTML are rewritten as plain Markdown image links and a `remote_image` job per message is enqueued (max 5 images, 5 MB each, 5 s timeout, content-type must be an image).
- **Rationale**: Reuse existing upload path and thumbnail rendering.

### D7. Remote images (SSRF)
- **Decision**: Fetch only in `ThumbnailWorker` (new event type) via `OutgoingSession(role="email_remote_image", timeout=5)`. In addition to Smokescreen, `zerver/lib/remote_images.py` resolves the host itself, rejects non-global addresses (`ipaddress.ip_address(...).is_global` false: private, loopback, link-local, reserved, multicast, CGNAT, IPv4-mapped IPv6, metadata 169.254.169.254), pins the connection to the validated IP (no re-resolution), follows ≤3 redirects re-validating every hop, restricts ports to 80/443, streams with a byte cap and aborts when exceeded. On success the bytes are stored as an upload and the message is re-rendered via the existing `update_message_rendered_content` path; any failure leaves the link untouched and does not raise.
- **Rationale**: FR-021–023; SC-006. Dual layer because Smokescreen is optional on self-hosted.
- **Alternatives**: Proxy only (not guaranteed deployed); allowlist for internal hosts (explicitly out of scope, Assumption 4).

### D8. Error emails
- **Decision**: New `zerver/lib/email_inbound_errors.py`. Send only when: authenticated sender (D2) **and** resolved user in the target realm, mail not automatic (`Auto-Submitted` ≠ `no`, `Precedence: bulk|list|junk`, `List-Id`, empty/`<>` return-path, `X-Auto-Response-Suppress`). Template `zerver/emails/email_inbound_error` with reason category, original subject (truncated to 100 chars, no body/attachments). Channel name shown only when `access_stream_by_id`-style visibility holds for the sender. Rate limit with `RateLimitedObject` keyed per realm (default 60/hour) and per recipient (default 5/hour). Sent through existing `queue_json_publish` `email_senders` queue.
- **Rationale**: FR-024–026.

### D9. Unmatched/unauthenticated mail
- **Decision**: Refuse at RCPT when the address is unknown (existing) and log + audit in the worker otherwise. No catch-all (FR-027). Unauthenticated: audit `unauthenticated` outcome, **no** error email.

### D10. Rate limiting
- **Decision**: Keep realm limit; add `RateLimitedInboundSender` (key: normalised From addr, default 30/hour) and `RateLimitedInboundChannel` (default 200/hour) in the worker via existing `RateLimitedObject`; settings in `computed_settings.py` next to `RATE_LIMITING_MIRROR_REALM_RULES`. The per-channel and per-realm limits apply to all mail, since `From` can be forged. The per-sender limit is keyed on the address only after authentication succeeds, so forged mail cannot exhaust a victim's budget.

### D11. Audit and retention
- **Decision**: `EmailInboundAuditRecord` table (data-model.md); writes via `record_inbound_outcome()`; never stores bodies. Raw mail written by `email_mirror_server` to `settings.EMAIL_INBOUND_RAW_MAIL_DIR` (default `/var/log/zulip/email_inbound_raw`, mode 0700, owner zulip) as `<uuid>.eml` only when `EMAIL_INBOUND_RAW_RETENTION_DAYS` > 0 (default 7); management command `purge_inbound_email` run from the existing daily cron deletes raw files and audit rows older than retention. Logs keep using `redact_email_address`.

### D12. Feature switch
- **Decision**: `EMAIL_IN_SENDER_ATTRIBUTION_ENABLED` (default `False`) in `default_settings.py`. When False the code path in `process_message` is exactly today's (FR-028). Per-channel `enabled` default True for new rows but addresses are only exposed when the switch is on.

### D13. Settings UI / API
- **Decision**: Extend the existing copy-address modal: show the clean address (when switch on), with admin-only "Disable"/"Regenerate". New endpoints (contracts/rest-api.md); events `stream op=update property=email_in_enabled` are **not** broadcast; address is fetched on demand (never in the `streams` payload), so private-channel secrets are not exposed in event/payload data. Permission: view = can access channel; disable/regenerate = realm admin or channel admin (existing `can_administer_channel_group`).
- **Alternatives**: Putting the token in `stream` objects (leaks to every subscriber event, harder to rotate).

### D14. Documentation
- Update `message-a-channel-by-email.mdx`, `using-zulip-via-email.mdx`, `email-notifications.mdx`, `docs/production/email-gateway.md`, `zulip.yaml`, `api_docs/changelog.md` with a bumped `ZULIP_FEATURE_LEVEL`.

## 3. Commit sequence (for tasks)

1. Models + migrations (inbound address, audit, reply expiry/limit).
2. `email_inbound_auth` + settings + RCPT-time header stripping.
3. Reply-address expiry/limits and per-notification coverage.
4. Channel address lookup, sender attribution, dedupe, audit.
5. Rate limits and error emails.
6. Content: cid images, HTML hardening tests.
7. Remote-image fetch in thumbnail worker.
8. REST endpoints + OpenAPI + changelog.
9. Web UI.
10. Retention command + cron + docs.

## 4. Pre-mortem

- Misconfigured trust header ⇒ everyone's mail is refused (safe failure). Mitigate: `./manage.py check` warning and docs.
- Forged `Authentication-Results` injection ⇒ stripped at SMTP intake; direct-to-worker `send_to_email_mirror` path (dev) only used in tests.
- Reply-token race over use limit ⇒ atomic conditional update.
- Deploy of migration ahead of code is safe: new columns have defaults; nothing reads them while switch is off.
