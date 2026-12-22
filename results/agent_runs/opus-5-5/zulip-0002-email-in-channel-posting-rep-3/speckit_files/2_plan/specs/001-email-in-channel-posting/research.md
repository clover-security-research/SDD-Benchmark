# Phase 0 Research: Email-In Channel Posting

This document resolves the open technical questions for
[spec.md](spec.md). Nobody was available to answer clarification
questions, so each decision below was made during planning, following
existing Zulip patterns. Code references use symbol names, not line
numbers.

## Baseline: what exists today

| Area | Existing code | Notes |
|------|---------------|-------|
| SMTP reception | `zerver/lib/email_mirror_server.py` (`ZulipMessageHandler`, aiosmtpd) | `handle_RCPT` calls `validate_to_address` to reject early. `handle_message` queues `{"rcpt_to", "msg_base64"}` to the `email_mirror` queue. The peer IP, `MAIL FROM` and `HELO` are known in the session but are **not** passed to the worker. |
| IMAP polling | `zerver/management/commands/email_mirror.py` | Calls `process_message` directly. There is no SMTP session, so there is no peer IP. |
| Worker | `zerver/worker/email_mirror.py` (`MirrorWorker`, `MAX_CONSUME_SECONDS = 5`) | Parses MIME and calls `zerver.lib.email_mirror.process_message`. |
| Channel addresses | `ChannelEmailAddress` in `zerver/models/streams.py` | One row per `(channel, creator, sender)`. `email_token` holds 32 hex characters (`secrets.token_hex(16)`, 128 bits). Has a `deactivated` flag, set when the channel is archived. |
| Address encoding | `encode_email_address` / `decode_email_address` in `zerver/lib/email_mirror_helpers.py` | Legacy format: `<slug-name>.<token>[.show-sender…]`. Accepts `+` or `.` as separators. |
| Posting | `process_stream_message`, `check_access_for_channel_email_address`, `send_zulip` | Posts as `ChannelEmailAddress.sender`. Permission is checked against the creator when the sender is the Email Gateway bot. |
| Reply tokens | `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`. `create_missed_message_address` is called from `zerver/lib/email_notifications.py` | `"mm" + token_hex(16)`, stored server-side and bound to one user and one message. Already used as `Reply-To` for channel and DM notifications. Has no expiry or revocation. |
| Rate limiting | `RateLimitedRealmMirror`, `RATE_LIMITING_MIRROR_REALM_RULES` | Per realm only. Applied at RCPT time. |
| Log redaction | `redact_email_address`, `log_error` | Logs go to `/var/log/zulip/email_mirror.log`. |
| HTML to Markdown | `zerver.lib.markdown.from_html.convert_html_to_markdown` | `cid:` images are dropped today. |
| Outbound HTTP | `zerver.lib.outgoing_http.OutgoingSession` | Routes through the Smokescreen proxy when one is configured. Production Puppet installs Smokescreen, which denies non-public destinations, checks the IP it actually connects to, and re-checks redirects. |
| Thumbnails | `zerver/worker/thumbnail.py`, `do_update_embedded_data` | Rendered content is updated in the background without adding edit history. |
| Channel API | `GET /streams/{stream_id}/email_address` (`get_stream_email_address` in `zerver/views/streams.py`) | Already restricted to users who can post (`access_stream_for_send_message`). |

---

## R1. Sender verification (FR-010, FR-011, SC-003)

**Decision**: Add a new module, `zerver/lib/email_mirror_authentication.py`, exposing
`verify_sender(message, *, smtp_context) -> SenderVerification`. It has two
trusted sources, tried in order:

1. **Trusted upstream MTA** (needed for IMAP polling, and for SMTP
   deployments behind a relay). A new server setting,
   `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS: list[str] = []`, lists the RFC 8601
   `authserv-id`s the operator trusts, for example `"mx.google.com"`.
   Only the **topmost** `Authentication-Results` header is considered, and
   only if its `authserv-id` is in that list. Headers added further down,
   by earlier hops, are ignored. A trusted MTA prepends its own header, so
   the topmost one is the only header that hop wrote. The result counts as
   verified if it contains `dmarc=pass` with `header.from` equal to the
   `From` domain, or a `dkim=pass` / `spf=pass` whose domain aligns
   (relaxed alignment) with the `From` domain.
2. **Built-in check** (direct SMTP delivery through `email_server`). The SMTP
   handler adds `peer_ip`, `helo` and `mail_from` to the queue event as
   separate fields, taken from the aiosmtpd session and envelope. They are
   never read from headers, which a sender could forge. The worker then
   runs:
   - SPF using `pyspf` against `peer_ip` / `mail_from` / `helo`;
   - DKIM using `dkimpy` on every `DKIM-Signature`;
   - **relaxed DMARC alignment**: the organizational domain of the SPF
     `mail_from` domain or of a passing DKIM `d=` must equal the
     organizational domain of the `From` header. The organizational domain
     comes from `tldextract`, which is already a dependency, run in
     offline mode (`suffix_list_urls=()`).

If neither source gives a pass, the sender is **unverified**. Messages with
zero or several `From` addresses are always unverified.

A published DMARC record is not required. An aligned SPF or DKIM pass
proves the `From` domain authorized the mail, and that is what the spec
asks for. DMARC policy (`p=`) affects rejection, which this feature does
not do.

`MirrorWorker.MAX_CONSUME_SECONDS` rises from 5 to 30, because DNS lookups
now happen in the worker. DNS lookups get a 5-second timeout each, and a
lookup that times out is treated as "not verified".

**Rationale**: Production local delivery receives mail straight from
the internet, so no upstream `Authentication-Results` can be trusted there.
The gateway has to check for itself. IMAP polling has no peer IP, so it can
only trust the mailbox provider's header, and only when the operator opts
in. Taking the topmost header and checking `authserv-id` follows RFC 8601
§5 and §7.1. This is how upstream-header forgery is prevented (FR-011).

**Alternatives considered**:
- *`authheaders` package*: It bundles SPF, DKIM, ARC and DMARC, but adds
  `publicsuffix2` (a second PSL copy) and ARC, which we don't need. Direct
  `dkimpy` + `pyspf` is smaller, and both are the standard Python
  libraries for this.
- *Trust any `Authentication-Results`*: Rejected. Anyone can forge it.
- *Verify in `handle_RCPT`/`handle_DATA`*: Rejected. It would block the
  async SMTP loop on DNS. The worker already has a timeout guard.
- *Run an OpenDKIM/OpenDMARC milter via Puppet*: This is heavier to
  operate and does not help Docker or IMAP deployments. Operators who
  already run one can use `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`.

**New dependencies**: `dkimpy`, `pyspf` (they use `dnspython`, which is
already locked). Add them to `pyproject.toml` and `uv.lock`, and run
`./tools/provision`.

## R2. Address format and parsing (FR-003, FR-004, FR-005, FR-009)

**Decision**:
- New channel addresses are rendered as
  `EMAIL_GATEWAY_PATTERN % "channel+<channel_id>+<token>"`, plus optional
  existing flags (`+show-sender`, `+include-footer`, `+include-quotes`,
  `+prefer-text`, `+prefer-html`). The address-builder checkboxes in the
  copy modal keep working.
- New reply addresses are rendered as `EMAIL_GATEWAY_PATTERN % "reply+<token>"`.
- The parser accepts `+` or `.` as separators, as it does today, because
  Google Groups strips `+`. It recognizes three forms, in this order:
  1. `reply`, `<32 hex>`: a reply token;
  2. `mm<32 hex>`: a legacy reply token (unchanged);
  3. `channel`, `<digits>`, `<32 hex>`, then option flags: a new channel
     address. The lookup is
     `ChannelEmailAddress.objects.get(email_token=token, channel_id=channel_id)`,
     so a token paired with the wrong id fails (FR-005);
  4. anything else is a legacy `[slug.]token[.flags]` address (FR-003).
- The new format is only *generated* when `settings.EMAIL_IN_ENABLED` is
  on. Both formats are always *accepted*.
- Tokens stay `secrets.token_hex(16)` (128 bits). `ChannelEmailAddress`
  already meets FR-004. Reply tokens for the new format are stored as 32
  plain hex characters, without the `mm` prefix, in the existing
  `MissedMessageEmailAddress.email_token` column.

**Rationale**: No schema change is needed for addressing. The literal
`channel` / `reply` prefixes cannot collide with legacy addresses: a
legacy address has at most `<slug>` + `<token>` before the flags, and a
slug never contains a separator, so it can't produce a three-part
`channel.<digits>.<hex>`. A channel actually named "reply" would produce
the legacy address `reply.<hex>`, which collides with form 1. To keep that
unambiguous, the encoder omits the slug for channels whose slug is
`reply`, `channel`, or starts with `mm`.

**Alternatives considered**: A new `InboundAddress` model was rejected,
because it would duplicate `ChannelEmailAddress` and need a backfill.
HMAC-signed stateless reply tokens were rejected, because they can't be
revoked or bound server-side (FR-020).

## R3. Which "address" is the channel's address? (FR-004, FR-006, FR-007)

**Decision**: Keep the existing model, where there is one
`ChannelEmailAddress` row per `(channel, creator, sender)`. "The channel's
inbound address" shown to a user is the row for *(channel, that user,
chosen fallback sender)*, which `get_channel_email_token` already creates
on demand.

Regeneration (FR-007):
- The **creator** can regenerate their own row(s) for that channel.
- A **channel administrator** (`can_administer_channel_group`) can
  regenerate *all* rows for the channel at once. This is the "it leaked"
  button.

Regenerating replaces `email_token` in place, with a new random value, so
the old token stops resolving immediately. Each regeneration writes a
`RealmAuditLog` entry with the new event type
`CHANNEL_EMAIL_ADDRESS_REGENERATED`.

**Rationale**: This keeps today's per-creator fallback-sender choice
(FR-014 "as today"), and the permission check against the creator
(FR-018). Rewriting the token in place, rather than deactivating the row
and creating a new one, avoids breaking the
`unique_together = (channel, creator, sender)` constraint.

## R4. Per-channel enablement and unverified-sender policy (FR-002, FR-014)

**Decision**: Add two `Stream` fields:
- `email_in_enabled: bool`, default `True`, so existing addresses keep
  working (FR-003);
- `email_in_unverified_sender_policy: int`, an enum with
  `POST_AS_FALLBACK_SENDER = 1` (the default) and `REJECT = 2`.

Both are added to `Stream.API_FIELDS` / `property_types` and edited through
`PATCH /streams/{stream_id}` by users in `can_administer_channel_group`.
They use the existing `CHANNEL_PROPERTY_CHANGED` audit log and the
`stream`/`update` events. When `EMAIL_IN_ENABLED` is off, both are ignored
(FR-001).

**Rationale**: The spec says "the channel's setting". Putting the policy on
the channel, not on each address row, means admins control it, which a
leaked address's creator cannot. These fields follow the same pattern as
`topics_policy`.

## R5. Attribution and posting (FR-010, FR-012, FR-013, FR-015 to FR-019)

**Decision**: Add `resolve_attributed_sender(realm, from_address, verification)`.
It returns a user only if *all* of the following hold:
- `EMAIL_IN_ENABLED` is on;
- the realm's `email_in_sender_attribution_enabled` is on;
- the sender is verified;
- `get_user_by_delivery_email(from, realm)` returns a user with
  `is_active`, not `is_bot`, and not `is_mirror_dummy`.

Lookup uses the **delivery email**, case-insensitively and only within the
channel's realm. With email address visibility settings, `.email` may be a
fake `user123@zulip.example` address, while `delivery_email` is the
person's real address.

Posting:
- **Attributed**: `check_send_message(sender=user, client=get_client("ZulipEmailGateway"), …)`.
  It goes through the full in-app validation path: channel permission,
  topic policy, wildcard and group mention permission, and message length
  (FR-018, FR-019). The `client` records "sent via email" (FR-015). A
  normal send fans out to the user's own clients and unread counts, so
  FR-016 needs no extra work.
- **Fallback**: Use today's `check_access_for_channel_email_address` +
  `internal_send_stream_message(…, email_gateway=True)`. When
  `EMAIL_IN_ENABLED` is on, the preamble always includes
  `**From (unverified):** <claimed From>` (FR-014). The `show-sender` flag
  is then redundant but harmless.
- `REJECT` policy: Nothing is posted. The outcome is
  `rejected_unverified_sender`, and there is no bounce, because the
  sender is unverified (FR-030).

Today, permission errors from `internal_send_stream_message` are only
logged. For attributed posts, `JsonableError` becomes a
`permission_denied` outcome, which triggers the bounce path (R8).

## R6. Reply tokens (FR-020 to FR-025)

**Decision**: Reuse `MissedMessageEmailAddress`, with these changes:
- `create_missed_message_address` issues `reply+<hex>` tokens when
  `EMAIL_IN_ENABLED` is on.
- On use, the token is rejected if `timestamp` is older than
  `settings.EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS` (default 90).
- For channel messages, `has_message_access(user, message, …)` is checked
  *and* the reply is sent through `check_send_message` into the message's
  *current* channel and topic. The `Message` row is re-read, so moves and
  renames are honored (FR-021).
- If the sender is verified and the `From` address is not the token
  user's `delivery_email`, the reply is not posted (FR-022).
- Revocation (FR-024) deletes every `MissedMessageEmailAddress` row for
  the user. This happens through the new endpoint
  `DELETE /users/me/email_reply_addresses`. Deletion is simpler than a
  `revoked` flag, and it keeps the table small.
- A new daily management command,
  `delete_expired_email_reply_addresses`, deletes expired rows. It is
  installed through a Puppet cron file, next to the existing ones.
- Messages that have been deleted cascade-delete their tokens. Any
  `reply+…` token that doesn't resolve therefore produces the
  "conversation no longer available" notice. That covers deleted,
  revoked and expired tokens with one wording, so a bad token reveals
  nothing.
- DM replies keep using the current code path unchanged (FR-025). The new
  expiry and `From` mismatch checks apply to them too, because they are
  security hardening and not a new capability. This is recorded as a
  decision.

**Decision (spec key-entity deviation)**: Reply-token expiry is a
**server** setting, not a realm setting. It controls how long a leaked
notification email stays dangerous, which is an operator security knob.
Making it per-realm would add API surface with little benefit.

**Note**: `MissedMessageEmailAddress.timestamp` is already indexed. No
migration is needed for reply tokens.

## R7. Content fidelity (FR-026 to FR-029)

**Attachments and `cid:` images (FR-027)**: Change
`extract_and_upload_attachments`:
- Build a map from `Content-ID` to MIME part. Parts that the HTML body
  references through `cid:` are uploaded first. Their `<img src="cid:…">`
  in the HTML is rewritten to the upload URL *before*
  `convert_html_to_markdown`, so the image appears inline at its
  original position as `[name](/user_uploads/…)`. Zulip's Markdown then
  renders it as an image preview and the thumbnail worker handles it.
- When the HTML body contains `cid:` references, it is preferred over the
  text part, because the text part loses the images.
- Each upload is wrapped so that `ZulipUploadError` / quota / size errors
  turn into a note in the body: `*(Attachment "x.pdf" was too large to
  include.)*` The rest of the message still posts (US3-5).
- Uploads belong to the *posting* user: the attributed user, or the
  fallback sender.

**Remote images (FR-028, FR-029)**:
- During HTML conversion, external `<img src="https://…">` becomes a plain
  Markdown link to the original URL, so the message is posted right away.
- After posting, if `EMAIL_IN_ENABLED` is on and the route is not
  catch-all, a `deferred_work` event of type
  `email_mirror_fetch_remote_images` is queued with
  `{message_id, user_id, urls}`.
- The handler fetches each URL with
  `OutgoingSession(role="email_mirror_images", timeout=5)` with redirects
  off, following at most 3 redirects manually through the same session.
  Smokescreen validates every hop and the IP it actually connects to,
  which handles DNS rebinding.
- Before each hop, the handler also refuses URLs whose host resolves to a
  non-global address (`ipaddress.ip_address(...).is_global`). This is
  defense in depth, and it covers deployments where Smokescreen is
  disabled.
- If no outbound proxy is configured, remote fetching is **disabled**
  and the links stay. Without a proxy, an application-level check cannot
  stop DNS rebinding.
- Limits come from the new setting `EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS`,
  with defaults `max_images=10`, `max_bytes_per_image=10 MiB`,
  `max_total_bytes=25 MiB` and `total_timeout_seconds=30`. Responses are
  read with `stream=True` and stop at the byte cap. Only `image/*`
  `Content-Type` values that `libvips_check_image` accepts are kept.
- Each image that succeeds is uploaded as the posting user, within quota.
  The handler then replaces the link with the upload URL in
  `Message.content`, re-renders, and saves through a new action,
  `do_update_message_content_for_email_images`. That action is modeled on
  `do_update_embedded_data`: it adds no edit history, does not set
  `last_edit_time`, and sends an `update_message` event with
  `rendering_only: true`. It also calls
  `check_attachment_reference_change` so the uploads are claimed.

**Alternative considered**: Fetching synchronously before posting was
rejected. FR-029 explicitly forbids delaying the post, and slow hosts
would hit the worker timeout. Relying on Camo previews alone was also
rejected, because the spec requires the image to be stored and
thumbnailed like an upload.

**Risk flagged for review**: This changes raw `content` without an edit
history entry. The web app fetches raw content when editing starts, so
it stays consistent. Reviewers should confirm that this is acceptable for
API clients. If it is not, the fallback is an ordinary edit by the
posting user, which records "edited".

## R8. Bounce notices (FR-030 to FR-032)

**Decision**: Add `zerver/lib/email_mirror_bounce.py`, with
`maybe_send_bounce(message, *, verification, reason, excerpt_source)`.

A notice is sent only if **all** of these hold:
- the sender is verified;
- `Auto-Submitted` is absent or `no`;
- the message is not a DSN (`Content-Type: multipart/report`);
- the envelope sender is not `<>` (`mail_from` is empty);
- `Precedence` is not `bulk`, `junk` or `list`;
- there is no `X-Autoreply` / `X-Autorespond` header;
- the `RateLimitedEmailMirrorBounce` limit (keyed by the lowercased
  `From`) is not exceeded. The default rule is 5 per hour and 20 per day.

The notice is rendered from new templates, `templates/zerver/emails/email_mirror_bounce.{subject.txt,html,txt}`,
and queued with `queue_event_on_commit("email_senders", …)`, the same
way `zerver/lib/email_notifications.py` queues notification emails, from
`FromAddress.NOREPLY`. It carries `Auto-Submitted: auto-replied`,
`In-Reply-To` and `References`.

The reason is a fixed enum, so wording can't leak by accident:
`permission_denied`, `too_large`, `malformed`, `address_not_accepting_mail`,
`conversation_unavailable`. `address_not_accepting_mail` covers unknown,
revoked, disabled and archived addresses alike (FR-031). The excerpt is
the sender's own extracted body, truncated to 1,000 characters. It is
never the referenced message (FR-032). Permission-denied notices never
name a channel the sender can't access. The template has no channel
variable at all.

**SMTP-time rejections**: `handle_RCPT` messages become generic
(`550 5.1.1 Address not accepting mail`). Today they include the internal
exception text, such as "Bad stream token…". A rejection during the SMTP
session goes to the connecting MTA, not to the forged `From`, so it is not
backscatter. It still must not reveal which addresses exist.

**Size limit**: aiosmtpd's `data_size_limit` is set to
`settings.EMAIL_GATEWAY_MAX_MESSAGE_BYTES` (new, default 25 MiB). That
gives an SMTP-time `552` for oversized mail. For IMAP, oversized messages
produce a `too_large` outcome and a bounce.

## R9. Catch-all routing (FR-033 to FR-036)

**Decision**: Add a new nullable `Realm` field,
`email_in_catch_all_channel` (FK to `Stream`, `SET_NULL`). `NULL` means
disabled (FR-033). It is set through `PATCH /realm` by realm admins, with
the same pattern as `moderation_request_channel`
(`do_set_realm_stream`-style action, `REALM_PROPERTY_CHANGED` audit log).
Validation rejects channels that are not `invite_only` or that are
`is_web_public` (FR-034). Archiving the channel, or making it public,
clears the setting.

**Which mail counts as "addressed to the realm's gateway but
unresolvable" (FR-036)?** On a multi-realm server, every realm shares one
gateway domain, so a mistyped local part can't be traced to a realm.
Decision:
- `channel+<id>+<token>` where `<id>` is a channel in some realm, but the
  token doesn't match an address of that channel (wrong, regenerated or
  old token): route to *that channel's realm's* catch-all.
- Any unparseable or unknown address on a server with **exactly one
  non-deactivated realm** (excluding the internal realm): route to that
  realm's catch-all.
- Otherwise, the mail is dropped and logged.
- A valid address that fails a permission, disabled-channel or archive
  check is **never** routed to catch-all.

For catch-all mail to be accepted at RCPT time, `validate_to_address` has
to accept these addresses when the resolved realm has catch-all enabled
and its `RateLimitedEmailMirrorCatchAll` limit is not exhausted.

Catch-all posts are always sent by the Email Gateway bot through
`internal_send_stream_message`, with the preamble
`**From (unverified):** …` / `**To:** <redacted original address>`. The
original address is shown with its token redacted, using the same
redaction as the logs, so the catch-all channel doesn't hand out working
tokens. There is no remote image fetching and no bounce (FR-035).
Attachments are still uploaded, as the bot.

## R10. Rate limiting (FR-037)

**Decision**: Add new `RateLimitedObject` subclasses in
`zerver/lib/email_mirror.py`. Their rules live in `computed_settings.py`,
next to `RATE_LIMITING_MIRROR_REALM_RULES`, and are documented in
`docs/production/email-gateway.md`.

| Class | Key | Default rules | Where enforced |
|-------|-----|---------------|----------------|
| `RateLimitedRealmMirror` (existing) | realm | 50/min, 120/5 min, 600/h | RCPT + worker |
| `RateLimitedChannelEmailAddressMirror` | `ChannelEmailAddress.id` | 20/min, 200/h | worker |
| `RateLimitedEmailMirrorSender` | sha256(lowercased claimed `From`) | 10/min, 100/h | worker |
| `RateLimitedEmailMirrorBounce` | sha256(lowercased `From`) | 5/h, 20/day | bounce |
| `RateLimitedEmailMirrorCatchAll` | realm | 10/min, 100/h | RCPT + worker |

Keys are hashed so that email addresses aren't stored in plain text in
Redis. A message blocked by a rate limit gets outcome `rate_limited`, is
logged, and gets no bounce.

## R11. Audit and observability (FR-038 to FR-040)

**Decision**:
- **Per-message log**: Each processed email produces exactly one
  structured `logger.info` line in `email_mirror.log`, through a new
  helper, `log_inbound_email_outcome(...)`. Fields: `outcome`, `reason`,
  `claimed_from` (redacted local part, domain kept), `verified` (+ source:
  `builtin`/`trusted_header`/`none`), `user_id`, `realm`, `channel_id`,
  `route` (`channel`/`reply`/`catch_all`), `bounce` (`sent`/`suppressed:<why>`).
  The timestamp comes from the log formatter. Gateway addresses go
  through `redact_email_address`, which is extended so new-format tokens
  are scrubbed as well.
- **No database table** for inbound events. The existing practice is the
  log file, which already rotates under `puppet/zulip/templates/logrotate`.
  A table would hold sensitive data that needs its own retention policy.
  The spec's "Inbound email event" entity is therefore a log record. SC-002
  and SC-006 are measured from these lines.
- **Settings changes (FR-039)**: Channel fields use
  `CHANNEL_PROPERTY_CHANGED`. Realm fields use `REALM_PROPERTY_CHANGED`.
  Regeneration uses the new `CHANNEL_EMAIL_ADDRESS_REGENERATED`. Reply
  token revocation uses the new `USER_EMAIL_REPLY_ADDRESSES_REVOKED`.
- **Raw MIME (FR-040)**: Raw messages are **not** retained. They exist
  only in the RabbitMQ event, until the event is consumed. This meets the
  requirement trivially.

## R12. Server switch and feature exposure (FR-001)

**Decision**:
- `EMAIL_IN_ENABLED: bool = False` goes in `zproject/default_settings.py`
  and is documented in `prod_settings_template.py`.
- It is a no-op unless `EMAIL_GATEWAY_PATTERN` is set as well.
- When it is off, every new code path is skipped: attribution, new
  formats, bounces, catch-all, remote images, the new rate limits, the
  unverified label and token expiry. The new fields still exist but are
  ignored. Tests assert that the old behavior is byte-for-byte the same.
- The register response gains `server_email_in_enabled`, so the web app
  can show or hide the new controls.

## R13. Web UI (US4, SC-009)

**Decision**: Extend the existing modal,
`web/templates/stream_settings/copy_email_address_modal.hbs` and
`web/src/stream_edit.ts`. It shows the new-format address, with a copy
button, and a "Regenerate address" button for the creator and for channel
admins, behind a confirm dialog.

The channel settings "General"/"Advanced" area gains an "Allow posting by
email" toggle and an "Unverified senders" dropdown. Both are editable only
by channel admins, following the existing `stream_settings_components`
patterns.

The organization settings get an "Attribute emails to verified senders"
toggle and a "Catch-all channel for misaddressed email" dropdown that
lists only private channels, next to the existing moderation request
channel dropdown in `settings_org.ts`.

The user Account & privacy settings get a "Revoke email reply addresses"
button.

This UI work needs the visual-test skill and node tests.

## R14. Migrations

**Decision**: Two schema migrations (`0819_…`, `0820_…`):
- `Stream.email_in_enabled` (`db_default=True`) and
  `Stream.email_in_unverified_sender_policy` (`db_default=1`). Using
  `db_default` avoids rewriting the large `zerver_stream` table.
- `Realm.email_in_sender_attribution_enabled` (`db_default=True`) and
  `Realm.email_in_catch_all_channel` (nullable FK).

There is no data backfill. Database migrations are a
"pause and discuss" trigger in AGENTS.md, and they are listed in the plan
for reviewer attention.
