# Research: Email-In Channel Posting (Inbound Mail Gateway)

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-11-26 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. Nobody was
available to answer questions, so each item records the decision taken, why,
and the alternatives considered. Code references are to symbols in this
checkout (base commit `3ed5a54415`).

## 0. What exists today (baseline)

Inbound mail already flows through these pieces, which this feature extends
instead of replacing:

| Piece | Location | Behavior today |
|---|---|---|
| SMTP receiver | `zerver/lib/email_mirror_server.py` (`ZulipMessageHandler`, aiosmtpd) | `handle_RCPT` calls `validate_to_address` for an early ACL check; `handle_message` publishes `{rcpt_to, msg_base64}` to the `email_mirror` queue, one event per recipient. |
| IMAP poller | `zerver/management/commands/email_mirror.py` (cron every minute) | Fetches mail and calls `process_message` directly. |
| Queue worker | `zerver/worker/email_mirror.py` (`MirrorWorker`, `MAX_CONSUME_SECONDS = 5`) | Parses bytes into `EmailMessage`, calls `process_message`. |
| Core logic | `zerver/lib/email_mirror.py` | `process_message` → `process_missed_message` (reply addresses, `mm` + 32 hex) or `process_stream_message` (channel addresses). Body extraction with talon, HTML → Markdown via `convert_html_to_markdown`, attachments via `upload_message_attachment`, subject cleanup via `strip_from_subject`. |
| Address parsing | `zerver/lib/email_mirror_helpers.py` | `EMAIL_GATEWAY_PATTERN` (`%s@host`), `decode_email_address` (treats `.` and `+` as separators, option tokens such as `show-sender`). |
| Channel address model | `ChannelEmailAddress` (`zerver/models/streams.py`) | One row per (channel, creator, sender); 32-hex `email_token`; posts as `sender` (email gateway bot, the creator, or a bot the creator owns). Permission check runs as `creator` when sender is the gateway bot, otherwise as `sender`. |
| Reply address model | `MissedMessageEmailAddress` (`zerver/models/scheduled_jobs.py`) | `email_token` = `mm` + 32 hex, `timestamp`, `times_used`; no expiry, no `From` check. |
| Address API | `GET /streams/{stream_id}/email_address` (`zerver/views/streams.py:get_stream_email_address`) | Requires access + send permission; `sender_id` picks the posting identity. |
| UI | `web/src/stream_edit.ts` + `web/templates/stream_settings/copy_email_address_modal.hbs` | "Generate email address" modal with sender dropdown and option checkboxes. |
| Rate limit | `RateLimitedRealmMirror` (`RATE_LIMITING_MIRROR_REALM_RULES`) | Per-realm, checked at RCPT time. |
| Outgoing HTTP | `zerver/lib/outgoing_http.py:OutgoingSession` | Routes through Smokescreen in production (`[http_proxy]` in `zulip.conf`, `allow_addresses`/`allow_ranges` operator allowlist in `puppet/zulip/manifests/smokescreen.pp`). In development no proxy is used. |
| Silent re-render | `zerver/actions/message_edit.py:do_update_embedded_data`, used by `zerver/worker/thumbnail.py` | Updates rendered content and sends a `rendering_only` `update_message` event without edit history. |
| Background tasks | `zerver/worker/deferred_work.py` (`MAX_CONSUME_SECONDS = None`) | Dispatches on `event["type"]`. |

The help center article `starlight_help/src/content/docs/message-a-channel-by-email.mdx`
and `using-zulip-via-email.mdx` describe the current behavior.

## 1. Sender authentication source (FR-009)

**Decision**: Trust an `Authentication-Results` header (RFC 8601) only when
all of these hold:

1. It is the **topmost** `Authentication-Results` header in the message (the
   one prepended by the last hop before Zulip).
2. Its `authserv-id` is in the new server setting
   `EMAIL_IN_TRUSTED_AUTHSERV_IDS` (empty by default → nobody is ever
   authenticated → no user attribution).
3. For mail received through the built-in SMTP server, the connecting peer
   IP is in `EMAIL_IN_TRUSTED_RELAY_IPS` (CIDR list). The peer and the envelope
   sender are passed in the queue event from the aiosmtpd `session`/`envelope`
   objects, never read from message headers (an attacker controls headers
   such as `X-Peer`). For mail fetched by the IMAP poller, condition 3 is
   replaced by "the mailbox provider is the only party that can deliver to
   the mailbox", so 1–2 suffice.
4. It contains `dmarc=pass` with `header.from=<domain>` equal
   (case-insensitive) to the domain of the single parsed `From` address.

Parsing is done with a small, strict parser in a new module
`zerver/lib/email_in_auth.py` (method/result tokens only; comments and
unknown properties ignored). Any parse failure → unauthenticated.

**Rationale**: Zulip has no SPF/DKIM/DMARC implementation, and its built-in
aiosmtpd server does not compute these results. Operators who need
attribution already run a front MTA (Postfix + OpenDKIM/OpenDMARC, or a hosted
inbound service such as SES/Mailgun/Gmail via IMAP) that writes
`Authentication-Results`. DMARC pass already implies aligned SPF-or-DKIM pass,
which is exactly FR-009. Taking only the topmost header with a configured
`authserv-id`, from a configured relay, is the RFC 8601 §5 guidance and stops
senders from smuggling a forged header in the message body.

**Alternatives considered**:
- *Verify DKIM/SPF/DMARC in-process (dkimpy + pyspf + a DMARC library)*:
  three new dependencies, DNS lookups in the SMTP path, and duplicating mature
  MTA functionality. Rejected for this feature; can be added later behind the
  same `is_sender_authenticated()` interface.
- *Trust any `Authentication-Results` header*: trivially forgeable. Rejected.
- *Trust the envelope `MAIL FROM`*: forgeable too. Rejected.

## 2. New address formats and coexistence with legacy addresses (FR-003–FR-006, FR-019)

**Decision**: The local part (`%s` in `EMAIL_GATEWAY_PATTERN`) is matched in
this order, on the raw local part (before the legacy `.`→`+` rewrite):

1. `reply+<64 hex>` → new reply address.
2. `channel+<decimal channel id>+<64 hex>` → new channel address.
3. `mm` + 32 hex → legacy reply address (unchanged behavior).
4. Anything else → legacy channel address via `decode_email_address`.

New tokens are `secrets.token_hex(32)` (256 bits; FR-004/FR-019 ask for ≥128).
Regexes are anchored and case-insensitive on the hex (mail systems may
lower-case local parts). New formats are only recognized when
`EMAIL_IN_ENABLED` is on; otherwise they fall through to step 3/4 and fail as
"address not recognized" exactly as today (FR-001).

A legacy address for a channel slugged `channel` looks like
`channel.<32hex>[.show-sender]`; it never matches rule 2, because rule 2
requires a numeric middle part and a 64-hex token and is applied to the raw
local part with `+` separators only.

**Rationale**: Fixed, anchored formats are unambiguous, easy to redact in
logs, and do not collide with legacy addresses, which keep working (FR-003).
The channel id is only a routing hint: lookup is by token and the id must also
match (FR-005), using `secrets.compare_digest` after fetching by id.

**Alternatives considered**:
- *Reuse `ChannelEmailAddress` rows with a new token*: that model is
  per-(creator, sender) and has many rows per channel; FR-004/FR-006 want one
  rotatable address per channel. Rejected (see data-model.md).
- *Use `.` instead of `+` as separator* (the legacy code favors `.` because
  Google Groups drops `+`): the spec fixes the `+` format. We accept both
  `+` and `.` **on input** for the new formats for the same Google Groups
  reason, but always display `+`.

## 3. Where per-channel email-in state lives (FR-002, FR-004, FR-006, FR-014)

**Decision**: New model `ChannelInboundEmailAddress` (one-to-one with
`Stream`), created lazily, holding the token, `enabled`,
`accept_outside_senders`, and timestamps. No new `Stream` columns; the flags
are not part of the stream object sent to clients. Clients read them from
`GET /streams/{stream_id}/email_address` and change them through new
endpoints (see contracts/rest-api.md).

**Rationale**: The token is a secret that FR-007 restricts to users who can
post. Stream objects are sent to every user who can see the channel, so the
token cannot go there, and keeping the two flags next to the token avoids a
split model. Lazy creation means no data migration for existing channels.

**Alternatives considered**: `Stream` boolean columns + separate token model
(two places to keep in sync, and stream-object API churn for a feature behind
a server flag); a JSON field on `Stream` (not queryable, poor auditing).

## 4. Designated senders and bots (FR-012, User Story 4.6)

**Decision**: The designated-sender mechanism stays the existing legacy
`ChannelEmailAddress` with `sender` = a bot (the "Who should be the sender"
dropdown). Mail to such an address keeps posting as that bot regardless of
`From` (unchanged, FR-003). New-format addresses never post as a bot:
`From` matching excludes `is_bot` users (FR-012). The UI keeps offering the
legacy generator in a "Post as a bot (integrations)" section below the new
address.

**Rationale**: That is exactly "designated sender set up by a channel
administrator (the existing mirror behavior)". Bot accounts' emails are
`*-bot@<host>` and are not real mailboxes, so `From`-matching bots would never
be correct anyway.

**Alternatives considered**: Adding a `designated_sender` FK to the new model
— duplicates the legacy feature and creates a second way to do the same thing.

## 5. Which identity posts and which checks run (FR-010, FR-013–FR-015, D3)

**Decision**: A single resolver, `resolve_email_in_identity()`, returns one of
`ATTRIBUTED(user)`, `GATEWAY_OUTSIDE_SENDER`, or `REJECT(reason, bounce_to)`:

- Authenticated, `From` has exactly one address, and
  `UserProfile` lookup by `delivery_email__iexact` **within the address's
  realm** returns exactly one user that `is_active`, not `is_mirror_dummy`,
  not `is_bot` → `ATTRIBUTED(user)`. Matching uses `delivery_email`, not
  `email`, because `email` may be a fake `user123@<host>` under the
  organization's email-visibility setting.
- Otherwise, if the channel is public (`not invite_only`), and
  `accept_outside_senders` is on → `GATEWAY_OUTSIDE_SENDER`.
- Otherwise reject; bounce only if a trusted recipient exists (§9).

Posting for `ATTRIBUTED(user)` goes through `check_send_message` (the same
path as in-app sends, as `send_mm_reply_to_stream` already does), with a new
internal client name `ZulipEmailIn`, so channel posting policy, topic policy,
archived status, wildcard-mention permissions and organization restrictions
are identical to the app (FR-015). Posting for `GATEWAY_OUTSIDE_SENDER` goes
through `internal_send_stream_message` as the email gateway bot with
`email_gateway=True`, after `access_stream_for_send_message(email_gateway_bot,
…)` passes.

**Gateway-identity content hardening**: For outside-sender and catch-all
posts, user/group/wildcard mention syntax in the body and in the claimed
display name is rewritten to the silent form (`@**x**` → `@_**x**`,
`@*g*` → `@_*g*`), and the claimed name/address are inserted as escaped
inline code in a fixed preamble: `**From (unverified):** \`Name <addr>\``.

**Rationale**: D3 requires checks to run as the attributed identity, and the
email gateway bot is a system bot that some permission checks treat
generously; without the rewrite, any outside sender could trigger
`@**all**` notifications or impersonate via a crafted display name.

**Alternatives considered**: `internal_send_stream_message` for attributed
users (skips some user-facing checks that `check_send_message` applies —
rejected for D3); sending with `disable_external_notifications` (still
renders mentions; rejected).

## 6. Reply addresses (FR-019–FR-022)

**Decision**: Reuse `MissedMessageEmailAddress`. When `EMAIL_IN_ENABLED` is on
and the message is a channel message, `create_missed_message_address` stores a
64-hex token (column widened from 34 to 64 chars) and `__str__` renders
`reply+<token>`; `mm` tokens keep rendering as today. DM notification emails
keep the legacy `mm` format (DM-by-email behavior is unchanged per spec).

Processing a `reply+` address checks, in order: token exists; `timestamp`
within `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` (90); `From` is one address that
equals the token user's `delivery_email` (case-insensitive) **and** the mail
is authenticated per §1 — when not authenticated, fall back to the From-match
only if `EMAIL_IN_REPLY_REQUIRE_AUTHENTICATION = False` (default `True`); user
active; message exists; `access_stream_for_send_message` passes for the
message's **current** stream; post with `check_send_message` to the message's
current topic (`message.topic_name()` re-read, so moved topics are followed).

Cleanup: deactivation (`do_deactivate_user`) deletes the user's
`MissedMessageEmailAddress` rows (FR-022). A new management command
`delete_expired_email_in_data`, run daily from a new cron file
`puppet/zulip/files/cron.d/email-in-cleanup`, deletes `reply+` rows past the
window, `InboundEmailRecord` rows past retention, and nothing else.
Legacy `mm` rows are deliberately untouched (FR-003).

**Rationale**: The model already links user and message; widening one column
avoids a new table and keeps the notification code path unchanged.

**Alternatives considered**: A new `ReplyEmailAddress` model (duplicate
logic); expiring `mm` tokens too (violates FR-003 — noted as follow-up for
maintainers).

## 7. Loop and auto-mail filtering (FR-030, FR-039)

**Decision**: `classify_automated_mail()` drops (no post, no bounce, audit
outcome `dropped`) new-format mail that has any of: `Auto-Submitted` other than
`no`; `X-Autoreply`/`X-Autorespond`/`X-Auto-Response-Suppress: All|OOF`;
`Precedence: bulk|list|junk|auto_reply`; a `List-Id` or `List-Unsubscribe`
header; empty envelope sender (`<>`); a `From` equal to any `FromAddress`
Zulip uses (`NOREPLY`, `SUPPORT`, notification addresses) or the header
`X-Zulip-Originated` that Zulip's outgoing `send_email` will start adding.

Legacy channel addresses keep today's behavior (no filtering) so existing
integrations that send `Auto-Submitted: auto-generated` (Story 4 ticketing
systems via a bot designated sender) keep working (FR-003). They never bounce.

## 8. Content fidelity: attachments, `cid:` and remote images (FR-023–FR-028, FR-035)

**Decision**:
- Attachments: existing `extract_and_upload_attachments`, now attributed to the
  posting identity and preceded by `check_upload_within_quota(realm, size)`
  and the `max_file_upload_size_mebibytes` check per part. Oversized parts are
  skipped and listed in a bounce (§9).
- `cid:` images: before HTML→Markdown conversion, walk MIME parts with a
  `Content-ID`, upload them, and rewrite `<img src="cid:…">` to the upload
  URL, so `convert_html_to_markdown` emits `![name](/user_uploads/…)` and the
  existing thumbnailing pipeline (`zerver/worker/thumbnail.py`) renders a
  thumbnail. Parts consumed this way are not repeated as attachment links.
  Images smaller than 2×2 px (tracking pixels) are dropped.
- Remote images: during conversion, each remote `<img src="http(s)://…">` (at
  most `EMAIL_IN_MAX_REMOTE_IMAGES` = 20) becomes a placeholder link
  `[image](url)`. After the message is posted (accepted mail only, never
  catch-all — FR-027/FR-035), a `deferred_work` event
  `email_in_fetch_remote_images` carries message id and URLs. The worker
  fetches each through `OutgoingSession(role="email_in_image", timeout=10)`
  with `stream=True`, follows redirects only through the same session,
  rejects non-`image/*` content types, stops reading past
  `max_file_upload_size_mebibytes`, uploads as the posting identity, then
  replaces the placeholder in `content` and silently re-renders using a new
  `do_update_email_in_message_content()` action (modeled on
  `do_update_embedded_data`, but also updating `content` and claiming the new
  attachments, with a `rendering_only` event). Failures keep the placeholder.

**SSRF (FR-025, D6)**: Production fetches go through Smokescreen, whose deny
list already blocks private, loopback and link-local ranges, including after
redirects and DNS rebinding (the proxy resolves and connects). The only way to
widen access is the operator's `[http_proxy] allow_addresses/allow_ranges` in
`/etc/zulip/zulip.conf`. Email content never influences the proxy config.
Because development and some installs run with no proxy, the fetcher refuses
to run when no proxy is configured unless the new setting
`EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY = True` (default `False`; tests and
dev set it with an IP-literal check that still refuses non-global addresses).

**Rationale**: Reuses the established attachment, thumbnail and proxy
infrastructure; keeps the 5-second `MirrorWorker` budget for posting (SC-003)
and moves slow network work to a worker with no timeout.

**Alternatives considered**: Fetch synchronously before posting (20 × 10 s
blows the worker budget and SC-003); a new dedicated queue (more puppet/
supervisor wiring for low volume; `deferred_work` exists for this); camo-only
proxied hot-linking (no stored copy, no thumbnails — fails SC-007); a real
edit via `do_update_message` (shows "EDITED" and edit history for a system
action — rejected).

## 9. Bounces (FR-029–FR-032, D7)

**Decision**: New email template `templates/zerver/emails/email_in_bounce.{subject.txt,txt,html}`
sent with `send_email` via the existing `email_senders` queue, `to_user_ids=[user.id]`
(so the address is always the registered `delivery_email`), from
`FromAddress.NOREPLY`, with header `Auto-Submitted: auto-replied` and
`X-Zulip-Originated: email-in-bounce` (loop safety). The bounce recipient is
computed by the resolver: the authenticated, active, matched user (new channel
addresses), or the token owner (reply addresses). There is no bounce for legacy
addresses, catch-all, dropped/auto mail, or unauthenticated senders. Reasons
are an enum (see data-model.md). The channel name appears only if
`has_metadata_access`/content access holds for the recipient; otherwise the
generic "address not recognized" text. The quote is the extracted plain-text
body truncated to `EMAIL_IN_BOUNCE_QUOTE_MAX_CHARS` = 10 000. The
`RateLimitedEmailInBounce` rate limiter is keyed by recipient user id
(5/hour). Forwarded-reply attempts (FR-021) send a separate "someone replied
from another address" notice using the same template and limiter.

**Rationale**: Never mails an address Zulip has not verified, so it cannot be
a backscatter source.

## 10. Rate limits, size limits, deduplication (FR-018, FR-032, FR-037, FR-038)

**Decision**:
- `RateLimitedEmailInSender(realm, sender_address)` — key uses
  `sha256(lowercased From address)` so logs/redis keys hold no address; rules
  `RATE_LIMITING_EMAIL_IN_SENDER_RULES = [(3600, 30)]`. Checked in the worker
  after parsing (the header `From` is unknown at RCPT time). Over-limit →
  dropped, audit `rate_limited`, at most one bounce per sender per hour via
  the bounce limiter.
- Size: `EMAIL_IN_MAX_MESSAGE_SIZE = 25 * 1024 * 1024`; passed as aiosmtpd
  `data_size_limit` in `run_smtp_server` (SMTP 552 at DATA time) and also
  checked on `len(content)` in `MirrorWorker` and the IMAP poller.
- Dedup: `InboundEmailRecord.message_id_hash` = sha256 of the normalized
  `Message-ID`; skip if a `posted`/`posted_as_gateway` record exists for the
  same channel in the last `EMAIL_IN_DEDUP_WINDOW` (24 h). Indexed on
  `(channel, message_id_hash)`. Mail without `Message-ID` is never deduplicated.

## 11. Catch-all (FR-033–FR-036, D8)

**Decision**: Realm setting `email_in_catch_all_channel` (nullable FK to
`Stream`, `SET_NULL`; null means off). Validated on save and again on every
use by `is_valid_email_in_catch_all_channel(stream)`: channel is
`invite_only`, not archived; every current subscriber is a realm
administrator or owner; `can_send_message_group`, `can_add_subscribers_group`,
`can_subscribe_group`, `can_administer_channel_group` each resolve to a system
group no broader than `role:administrators` (or `role:nobody`). If validation
fails at use time, the setting is set to null with a `RealmAuditLog`
`REALM_PROPERTY_CHANGED` entry (acting user null) and the mail is dropped.
Recognized realm for unrecognized mail: the realm whose `host` matches the
recipient domain via `EMAIL_GATEWAY_PATTERN` subdomain handling; when the
realm cannot be determined (single gateway domain for multiple realms with no
id), the realm of a well-formed `channel+<id>+…` address's channel is used;
otherwise drop. Catch-all posts never fetch remote images or bounce.

**Rationale**: Eager re-validation hooks would be needed in subscription,
role, and group-membership code paths; checking at use time is a single,
reliable choke point and satisfies "turn catch-all off if the channel stops
meeting this condition". The UI also validates on save.

## 12. Outside senders option on privacy change (FR-014)

**Decision**: Eagerly clear `accept_outside_senders` inside
`do_change_stream_permission` when `invite_only` becomes true (audit-logged),
and also re-check `not invite_only` at use time.

## 13. Audit log (FR-040–FR-042, SC-009)

**Decision**: New model `InboundEmailRecord` (see data-model.md) written once
per (email, recipient address) by the worker, for **every** inbound mail when
`EMAIL_IN_ENABLED` is on (including legacy addresses, with
`address_kind=legacy_*`). No tokens, no bodies, no subject. Claimed sender
address is stored (admins need it to investigate). Retention:
`EMAIL_IN_AUDIT_RETENTION_DAYS = 90`, deleted by the daily cleanup command.

Settings changes use `RealmAuditLog` with new
`AuditLogEventType.CHANNEL_EMAIL_IN_SETTINGS_CHANGED = 610` and
`CHANNEL_EMAIL_IN_ADDRESS_REGENERATED = 611`, and the existing
`REALM_PROPERTY_CHANGED` for the catch-all channel.

Admin review (FR-042): new admin-only endpoint `GET /realm/inbound_emails`
(paginated, newest first). A web UI panel is **out of scope for this
plan's first iteration** and listed as follow-up; the API plus the help
center article satisfy "able to review". `redact_email_address` is extended
to scrub `channel+…`/`reply+…` tokens in error logs (SC-009).

## 14. Raw inbound message retention (FR-043)

**Decision**: Not implemented. FR-043 is a MAY; the existing
`EMAIL_MIRROR_LOG_PATH` logging is unchanged and does not contain bodies.
Storing raw mail adds a sensitive data store with its own access-control and
cleanup needs; this is recorded as a deferred follow-up.

## 15. Server switch and client capability (FR-001)

**Decision**: `EMAIL_IN_ENABLED: bool = False` in `zproject/default_settings.py`.
When off: no new-format address recognition, no new endpoints' data (they
return `null`/error), no reply-format change, no audit records, and the UI
shows the existing modal only. Register (`POST /register`) gains
`server_email_in_enabled` under the `realm` event type, so clients can decide
what to show. API changes are documented with a feature-level bump via the
double-entry changelog (`api_docs/unmerged.d/`).

## 16. Testing approach

- Backend: extend `zerver/tests/test_email_mirror.py` and add
  `zerver/tests/test_email_in.py` (auth parsing, address grammar, resolver
  matrix, reply rules, bounces, dedup, rate limits, catch-all validation,
  audit redaction), `zerver/tests/test_email_in_remote_images.py` (mocked
  `responses` for content-type/size/redirect/count/time; proxy-required
  refusal), API tests in `zerver/tests/test_subs.py`/`test_realm.py`, OpenAPI
  validation via `zerver/openapi/zulip.yaml` + `test_openapi`.
- Frontend: node tests for `stream_edit` address section; visual-test skill
  for the settings modal in light/dark themes and narrow widths.
- Migration: `./tools/test-migrations`; backend coverage must stay complete.
