# Phase 0 Research: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every item below
is a decision taken by the planner from the spec and from reading the
repository; items marked **Needs human confirmation** touch security,
schema or API design and should be reviewed before implementation merges
(AGENTS.md, "When to Pause and Discuss").

## Findings about the existing code

These facts were read from the repository at commit `3ed5a54415` and shape
every decision below.

- **Intake**: `zerver/lib/email_mirror_server.py` runs an `aiosmtpd` server
  (`ZulipMessageHandler`). `handle_RCPT` calls `validate_to_address` to
  reject early; `handle_message` publishes
  `{"rcpt_to", "msg_base64"}` to the `email_mirror` queue. There is no
  Postfix in front any more (`puppet/zulip/manifests/local_mailserver.pp`).
  A second intake is IMAP polling (`manage.py email_mirror`), which has no
  SMTP envelope at all.
- **Worker**: `zerver/worker/email_mirror.py` (`MirrorWorker`,
  `MAX_CONSUME_SECONDS = 5`) parses the message and calls
  `zerver.lib.email_mirror.process_message`.
- **Legacy channel addresses**: `ChannelEmailAddress`
  (`zerver/models/streams.py`) holds a 32-hex `email_token` per
  `(channel, creator, sender)`. The address is
  `<slug>.<token>[.options]` substituted into `EMAIL_GATEWAY_PATTERN`.
  Posts are made as the address's stored `sender`, after an access check on
  the creator. The `From` header is never used for identity.
- **Reply addresses**: `MissedMessageEmailAddress`
  (`zerver/models/scheduled_jobs.py`) holds `"mm" + token_hex(16)`, one user
  and one message. It has no expiry. `process_missed_message` already sends
  channel replies through `check_send_message` as the user and reads the
  message's current topic and recipient, so replies already follow moved
  messages.
- **Headers added by aiosmtpd**: `aiosmtpd.handlers.Message.prepare_message`
  does `message["X-Peer"] = ...`, `message["X-MailFrom"] = ...`,
  `message["X-RcptTo"] = ...`. `Message.__setitem__` appends, it does not
  replace, so a sender can pre-insert headers of the same names and
  `message["X-Peer"]` returns the sender's value first. These headers are
  therefore not trustworthy as written.
- **Uploads**: `extract_and_upload_attachments` calls
  `upload_message_attachment` directly. The size limit and
  `check_upload_within_quota` live in `zerver/views/upload.py` and
  `zerver/views/tusd.py`, so attachments arriving by email today are not
  checked against either.
- **HTML bodies**: `zerver/lib/markdown/from_html.py`
  (`convert_html_to_markdown`, with a `converter_class` hook) turns `<img>`
  into `[label](src)` links after `sanitize_url`. `cid:` and `data:` sources
  are dropped to alt text.
- **Remote images**: the Django server never fetches images referenced in a
  message. Image links are rewritten to the Camo proxy (`go-camo`), which
  refuses private subnets, and which the operator may additionally route
  through Smokescreen (`docs/production/deployment.md`,
  `system-configuration.md#enable_for_camo`). `OutgoingSession`
  (`zerver/lib/outgoing_http.py`) uses Smokescreen only when
  `not settings.DEVELOPMENT` and only when the operator has not blanked the
  proxy host.
- **Rate limiting**: `RateLimitedObject` in `zerver/lib/rate_limiter.py`;
  the mirror has `RateLimitedRealmMirror` with
  `RATE_LIMITING_MIRROR_REALM_RULES` (50/min, 120/5 min, 600/h), applied at
  `RCPT` time.
- **Sending**: `check_send_message` applies channel access, private-channel
  subscription, posting policy, topic policy, `can_create_topic_group`,
  wildcard and group mention permissions and length limits. Cross-realm
  system bots, including `EMAIL_GATEWAY_BOT`, pass channel access checks
  unconditionally (`is_cross_realm_bot_email` in `zerver/lib/streams.py`).
- **Constitution**: `.specify/memory/constitution.md` is the unfilled
  template. Gates are taken from `AGENTS.md` instead (see plan.md).

## R1. How an address is parsed and told apart from legacy addresses

**Decision**: The new forms are placed in the `%s` slot of the existing
`EMAIL_GATEWAY_PATTERN`:

- channel: `channel+<channel_id>+<token>` — exactly three `+`-separated
  parts, first literally `channel`, second all digits, third 32 lowercase
  hex characters.
- reply: `reply+<reply_token>` — exactly two parts, first literally
  `reply`, second in the existing `mm` + 32 hex format.

As for legacy addresses, `.` is accepted in place of `+` when parsing
(Google Groups drops `+`). Anything not matching these two shapes falls
through to the legacy parser unchanged. No address options
(`show-sender`, `include-quotes`, ...) are recognised on the new channel
form.

**Rationale**: FR-001 and FR-019 fix the shapes. A legacy address for a
channel named "channel" is `channel.<32 hex>` (two parts) and one for a
channel named "reply" is `reply.<32 hex>` (token without the `mm` prefix),
so both remain unambiguous and FR-006 holds. Reusing the pattern keeps
polling-mode mailboxes (`user+%s@example.com`) working.

**Alternatives considered**: A separate host or pattern setting for the new
forms (more operator setup, no benefit). Carrying legacy options on the new
form (the spec leaves it to planning; the attributed path has no use for
`show-sender`, and fewer parsed fields from an attacker-controlled address
is better).

## R2. Where the routing token lives

**Decision**: A new model `ChannelInboundEmailAddress`, one row per channel,
created lazily the first time email-in is enabled or the address is
requested, holding `token = secrets.token_hex(16)` (128 bits). Resolution
is a single query on `(channel_id, token)` followed by
`secrets.compare_digest`; a row for a different channel, a missing row and
a non-existent channel id all raise the same error. The two per-channel
switches (`email_in_enabled`, `email_in_accept_unverified_senders`) are
plain boolean fields on `Stream`.

**Rationale**: Tokens stay out of `Stream`, which is serialised in many
places and exported; legacy tokens were moved out of `Stream` for the same
kind of reason (migration `0629`). The booleans belong on `Stream` because
clients need them in every channel object and adding a boolean column with
a default is a cheap migration. Lazy creation avoids a backfill over every
channel on Zulip Cloud; FR-001 is met because an address is produced for
any channel on demand and cannot accept mail until enabled anyway.

**Alternatives considered**: Reusing `ChannelEmailAddress` (its identity is
`(channel, creator, sender)` and it stores the posting identity, which is
exactly what the new form must not do). A token column on `Stream`
(leak surface). HMAC-derived tokens from the channel id (FR-002 forbids
derivable tokens, and they cannot be rotated per channel).

## R3. Sender authentication

**Decision**: The server does not verify SPF or DKIM itself. It reads
`Authentication-Results` headers (RFC 8601) and honours one only when both
hold:

1. The mail entered through infrastructure the operator named: for SMTP
   intake, the connecting peer address is inside
   `EMAIL_IN_TRUSTED_RELAY_NETWORKS`; for IMAP polling, the operator has set
   `EMAIL_IN_TRUST_POLLED_MAILBOX = True`.
2. The header's authserv-id is in `EMAIL_IN_TRUSTED_AUTHSERV_IDS`.

Both settings default to empty/false, so by default no mail is ever
authenticated and no post is ever attributed. An email is "authenticated
for `From`" when a trusted header reports `dmarc=pass` with `header.from`
equal to the `From` domain, or `dkim=pass` with `header.d` equal to the
`From` domain (exact, case-insensitive match; no organisational-domain
relaxation). SPF alone is not accepted. The peer address is taken from the
`aiosmtpd` session and carried in the queue event; it is never read from a
message header. The trusted relay is required to remove inbound
`Authentication-Results` headers bearing its own authserv-id, which
RFC 8601 section 5 already demands of a border MTA and which is documented
as an operator requirement.

**Rationale**: FR-009 to FR-011 require authentication "as established by
mail infrastructure the server operator has designated as trusted" and
forbid honouring results an external sender could insert. Mail that reaches
the built-in SMTP server directly from the internet carries only
sender-controlled headers, so the peer check is what makes the header
meaningful. Exact-domain alignment avoids needing a public-suffix list and
errs towards not attributing.

**Alternatives considered**: Verifying DKIM/SPF/DMARC in-process with new
dependencies (`dkimpy`, `pyspf`): adds DNS-dependent cryptographic
verification and new dependencies to the intake path, and duplicates what
every production MTA does; may be revisited later. Trusting any
`Authentication-Results` header: forgeable. Trusting `From` because the
mail reached the gateway (PRD §6.2): rejected by the spec.

**Needs human confirmation**: the exact acceptance rule (DMARC pass or
strictly aligned DKIM pass; SPF-only refused).

## R4. Attribution lookup

**Decision**: Parse `From` with `email.headerregistry`; require exactly one
header instance containing exactly one mailbox. Look up
`UserProfile.objects.filter(realm=channel.realm, delivery_email__iexact=addr,
is_active=True, is_bot=False)` and require exactly one row. The realm comes
only from the resolved channel. Any failure yields "unattributed", which is
then either refused or, if the channel accepts unverified senders, posted
under the gateway identity.

**Rationale**: FR-009, FR-012 and the edge cases on multiple addresses,
bots, deactivated users and multi-organisation matches.

**Alternatives considered**: `get_user_by_delivery_email` (raises rather
than counting; does not exclude bots). Matching on the displayed `email`
field (differs from the real address under email-visibility settings).

## R5. Posting path and permission parity

**Decision**:

- Attributed post: `check_send_message(sender=user, client=get_client("Internal"),
  recipient_type_name="stream", message_to=[channel.id], topic_name=...,
  message_content=...)` with no bypass flags. A `JsonableError` becomes a
  refusal.
- Gateway-identity post (unverified sender on an opted-in channel, or
  catch-all): `internal_send_stream_message` as `EMAIL_GATEWAY_BOT` with
  `email_gateway=True`, after mention syntax in the body has been
  neutralised (R10).
- Topic: `strip_from_subject`, removal of non-printable characters, then
  `truncate_topic`. An empty result is sent as the empty topic, so the
  organisation's own rule applies (general chat, or a refusal when topics
  are mandatory).
- A valid token grants nothing: the only thing the token does is select the
  channel.

**Rationale**: FR-016 asks for exactly the in-app checks; calling the same
function the API view calls is the only way to keep that true as checks are
added later. This is also what the existing reply path does.

**Alternatives considered**: Re-implementing the checks beside the mirror
(would drift). `internal_send_stream_message` as the user (logs and
swallows errors, and is intended for system senders).

## R6. Reply addresses

**Decision**: Keep `MissedMessageEmailAddress` and its token generator.
When `EMAIL_IN_ENABLED` is on and the notified message is a channel
message, the `Reply-To` is rendered as `reply+<token>`; for direct messages
and when the switch is off it is rendered as today. Both renderings resolve
to the same row. Processing is the existing `process_missed_message` path
with these changes for channel replies: failures are reported through the
failure-notice mechanism (R11) in addition to the existing Notification Bot
direct message; a deleted message row means the token no longer resolves
(the foreign key cascades). Revocation deletes rows:
`do_revoke_email_reply_addresses(user, acting_user=...)` is called from a
user endpoint, an administrator endpoint, and `do_deactivate_user`.

**Rationale**: The existing token is already random, opaque, 128 bits and
resolved server-side (FR-020), has no age expiry (FR-023), and the
processing path already re-checks activity and posting rights at use time
(FR-022). Deleting on deactivation means reactivation does not revive old
credentials.

**Alternatives considered**: A new reply-token model (duplicates a working
one). A `revoked` flag instead of deletion (nothing needs the tombstone;
the audit log records the revocation).

## R7. Body, attachments and inline images

**Decision**:

- Body: existing `extract_body` (talon quote stripping, HTML converted by
  `convert_html_to_markdown`), `prefer_text=True` as today. No HTML reaches
  the message because the only HTML consumer is the converter and the
  result is rendered by Zulip's Markdown.
- Attachments: a new helper in `zerver/lib/upload/__init__.py` that applies
  the size limit and `check_upload_within_quota` and then calls
  `upload_message_attachment`, shared by the upload view and by the new
  email-in paths. Attributed posts upload as the user; gateway-identity
  posts upload as the gateway bot into the channel's realm (existing
  `target_realm` behaviour). Parts over the limit are skipped and named in
  the failure notice / a trailing line in the message; the rest of the
  email still posts. Legacy addresses keep calling
  `extract_and_upload_attachments` unchanged (FR-006, FR-007); see
  "Pre-existing issues" below.
- Inline images: parts with a `Content-ID` referenced as `cid:` in the HTML
  are uploaded through the same helper and the converter (a subclass passed
  through `converter_class`) emits the upload link at the image's position,
  which Zulip already renders as a thumbnail. Unreferenced inline parts are
  treated as attachments.
- Limits per email: at most 20 uploaded parts (attachments plus inline
  images); further parts are skipped and counted in a trailing note.

**Rationale**: FR-026 to FR-028 and the edge case on very many attachments.

**Alternatives considered**: Rendering the HTML body directly (active
content risk; Zulip messages are Markdown). Rejecting the whole email when
one part is too large (US3 scenario 5 asks that the sender be told which
part was not accepted).

## R8. Remote images

**Decision**: The Django server never requests a URL taken from an email.
A remote `<img>` becomes a Markdown link to the original URL (current
converter behaviour). When the message is rendered, Zulip's existing image
preview pipeline rewrites it to Camo, which fetches it for the viewer. For
catch-all posts the message is sent with `no_previews=True` and image
references are emitted as inline code rather than links, so nothing is
fetched (FR-032). At most 20 image references per email are emitted as
links; the remainder become plain text.

**Rationale**: Camo is "the server's existing restricted path for outbound
requests" for images (FR-029): it refuses loopback, private, link-local and
metadata addresses including after redirects and DNS resolution, accepts
only image content types, caps size, forwards no cookies or credentials,
and the only way to reach an internal host is operator configuration
(FR-030). Because the fetch is not on the posting path, a slow host cannot
delay the post and no retrieval error can reach the sender (FR-031). Adding
a fetcher inside Django would create a new outbound-request surface whose
safety would depend on Smokescreen being enabled, which it is not in
development and need not be in production.

**Consequence**: A remote image whose URL Zulip does not recognise as an
image (for example no image file extension) appears as a link, not a
thumbnail. This is the "shown as a link" fallback the spec already allows.

**Alternatives considered**: Fetching through `OutgoingSession` and
re-uploading (PRD §6.5): rejected for the reason above, and it would also
let any outside sender make the server spend storage quota. An
email-supplied or per-realm allowlist of internal hosts: forbidden by
FR-030.

**Needs human confirmation**: that link-plus-Camo satisfies US3 scenario 3
for the design partners.

## R9. Identifying the organisation for catch-all

**Decision**: `Realm.email_in_catch_all_channel` (nullable foreign key) is
both the on/off switch and the target. Unmatched mail is tied to a realm
only by the recipient address's domain:

1. if `EMAIL_IN_REALM_DOMAIN_PATTERN` (for example `"%s.mail.example.com"`)
   is set and the domain matches it, the captured value is the realm
   subdomain;
2. otherwise, if the server hosts exactly one realm other than the system
   bot realm, that realm.

In every other case the mail is refused. The channel id inside a malformed
`channel+<id>+<token>` address is never used to choose a realm.

**Rationale**: FR-035. Using the channel id would make a wrong token behave
differently from an address that never existed (FR-003) and would let an
outsider aim mail at a chosen organisation's catch-all by guessing ids.

**Alternatives considered**: Realm from the `From` address's accounts
(forgeable, and FR-012 confines lookups to the addressed organisation).
A local-part prefix naming the realm (changes every address form).

## R10. Neutralising mentions and notifications in gateway-identity posts

**Decision**: Before sending under the gateway identity through the new
paths, user, group and wildcard mention syntax in the body is rewritten to
its silent form (`@_**...**`, `@_*...*`). After `check_message` builds the
send request, the path asserts that the rendering result contains no
mentions and refuses the email otherwise. Catch-all posts additionally use
`disable_external_notifications=True` and `no_previews=True`. Legacy
addresses are unchanged.

**Rationale**: FR-017, FR-036 and the mentions edge case. The gateway bot
is a cross-realm system bot that passes most permission checks, so "what
the gateway identity may do" has to be made explicit rather than inherited.

**Alternatives considered**: Wrapping the body in a code block (unreadable
for the ticketing-system persona). Relying on wildcard-mention policy for
the bot (system bots are broadly exempt).

## R11. Refusal at intake versus failure notices

**Decision**:

- At `RCPT` time the server refuses with one generic `550 5.1.1` reply for:
  unparseable address, unknown channel/token combination, channel with
  email-in disabled, archived channel, unknown reply token, and unmatched
  address when catch-all does not apply. These are indistinguishable to the
  sender. Rate-limit refusals keep the existing reply. A channel whose
  switch is off is treated exactly like an unknown address everywhere,
  including falling through to catch-all when catch-all applies.
- Everything that depends on the message content (authentication,
  attribution, posting permission, size) is decided in the worker. On
  refusal there, one failure notice is sent only if the email was
  authenticated for its `From` address (R3).
- The notice is sent with `send_email` from the no-reply address to the
  authenticated `From` address, with `Auto-Submitted: auto-replied` and
  `In-Reply-To` set to the original `Message-ID`. It names the channel and
  the specific reason only when the authenticated sender is a user for whom
  `user_has_content_access`-level visibility of that channel holds;
  otherwise it carries one fixed generic sentence. It quotes the plain-text
  body only, truncated to 10,000 characters, with no attachments.
- No notice when: `Auto-Submitted` is anything other than `no`;
  `Precedence` is `bulk`, `junk` or `list`; a `List-Id` header is present;
  the envelope sender is empty; the content type is `multipart/report`;
  the `From` address matches the gateway pattern or one of the server's own
  sending addresses; or the mail carries Zulip's own notification headers.
  Such mail is also never posted when it originates from the gateway or
  from Zulip itself.

**Rationale**: FR-037 to FR-041, US2 scenario 5, US4 scenario 3.

**Alternatives considered**: SMTP-time rejection after `DATA` for
permission failures (would put authentication and database-heavy checks on
the intake path, against FR-043). Notices to the envelope sender (as
forgeable as `From`).

## R12. Rate limits

**Decision**: New entries in `DEFAULT_RATE_LIMITING_RULES` (so that
operators can override them through `RATE_LIMITING_RULES`), each with a
small `RateLimitedObject` subclass in `zerver/lib/email_mirror.py`:

| Domain | Key | Default rule | Applied |
|---|---|---|---|
| existing `RATE_LIMITING_MIRROR_REALM_RULES` | realm | 50/min, 120/5 min, 600/h | `RCPT` |
| `email_in_by_channel` | channel id | 30/min, 300/h | `RCPT` |
| `email_in_by_sender_address` | lower-cased `From` | 10/min, 100/h | worker |
| `email_in_invalid_address_by_ip` | peer IP (/64 for IPv6) | 10 per 10 min | `RCPT`, counted on each refusal for an unusable address |
| `email_in_catch_all_by_realm` | realm | 30/h | `RCPT` |
| `email_in_failure_notice_by_address` | recipient address | 3/h, 10/day | worker |
| `email_in_failure_notice_by_realm` | realm | 50/h | worker |

A worker-side sender limit produces a refusal with reason "rate limited",
whose notice is itself subject to the notice limits. IMAP polling has no
peer, so the invalid-address limit does not apply there.

**Rationale**: FR-042, FR-044, US5 scenario 5, US6 scenario 4. Values start
from the existing mirror limits, as the spec asks.

## R13. Duplicate delivery

**Decision**: A dedup key
`sha256(Message-ID || lower(From) || posting identity id || channel id)` is
stored on the log row (R14) under a partial unique constraint for rows whose
result is "posted". The row is inserted in the same transaction as the
send; a unique violation means the email was already posted to that channel
and it is dropped with a "duplicate" log entry. If there is no `Message-ID`,
the SHA-256 of the raw message is used in its place.

**Rationale**: FR-018. Including the posting identity stops an
unauthenticated sender from pre-empting a genuine email by guessing its
`Message-ID`.

**Alternatives considered**: Redis `SET NX` with a TTL (not transactional
with the send; a crash between the two loses or duplicates a message).

## R14. Logging and raw-email retention

**Decision**: Two new tables. `InboundEmailLog` holds one row per processing
outcome with the fields FR-045 lists plus the dedup key and the first six
characters of any token. `InboundRawEmail` holds the raw bytes, one-to-one
with a log row, and is written only when
`EMAIL_IN_RAW_EMAIL_RETENTION_DAYS > 0` (default 7). A management command
`delete_old_inbound_emails`, run daily by a `zulip::cron` entry, deletes raw
emails older than the retention setting and log rows older than
`EMAIL_IN_LOG_RETENTION_DAYS` (default 90). Neither table is exposed by any
API, event or export; both are listed as excluded in `zerver/lib/export.py`.
State changes made by people (enable/disable, accept-unverified, token
regeneration, catch-all channel, reply-address revocation) are written to
`RealmAuditLog` like other settings.

**Rationale**: FR-045 to FR-047. A table gives operators a queryable record
and gives R13 a transactional home. The log retention bound exists because
row volume is driven by outside senders.

**Alternatives considered**: Log file only (no transactional dedup; raw
emails would need separate file storage on multi-host installs).

**Needs human confirmation**: storing raw email in PostgreSQL on Zulip
Cloud, and the 90-day log retention default.

## R15. Server switch and client visibility

**Decision**: `EMAIL_IN_ENABLED = False` in `zproject/default_settings.py`.
When false: new-form addresses are not parsed (they fall to the legacy
parser, which rejects them as today), `Reply-To` keeps today's form, the
new endpoints return an error, and `/register` reports
`server_email_in_enabled: false` so that the web app shows nothing new.
`EMAIL_GATEWAY_PATTERN` must also be set for the feature to be active.

**Rationale**: FR-007, US4 scenario 5.

## R16. Address visibility in the API

**Decision**: The address is returned only by a dedicated endpoint that
requires `access_stream_by_id` and `access_stream_for_send_message` for the
requesting user, the same pair the legacy `email_address` endpoint uses. It
is never included in channel objects, events, `/register`, exports or
error messages. Regeneration and the two switches require the channel
administration check used by `update_stream_backend`.

**Rationale**: FR-004, FR-005, FR-008.

## Pre-existing issues found (not fixed by this feature)

Per AGENTS.md these belong in separate pull requests.

- `ZulipMessageHandler.handle_message` reads `message["X-RcptTo"]`, which a
  sender can pre-empt with a header of the same name. The worker re-checks
  the address, so the effect is limited to choosing among addresses the
  sender could have used anyway, but the recipient list should come from
  the envelope. This feature's intake change (peer and envelope carried in
  the queue event) should be made in a way that fixes it for legacy mail
  too.
- Attachments arriving through legacy mirror addresses are not checked
  against the upload size limit or the organisation's quota.
