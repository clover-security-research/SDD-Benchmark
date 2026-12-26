# Phase 0 Research: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point
below was decided by reading the existing code and the specification, and is
recorded here in Decision / Rationale / Alternatives form. Section 14 lists the
decisions that a maintainer should confirm before implementation is merged.

## 1. What exists today

Findings from the current tree, which the design builds on:

| Area | Where | Relevant behavior |
| --- | --- | --- |
| SMTP intake | `zerver/lib/email_mirror_server.py` (`ZulipMessageHandler`) | An `aiosmtpd` server run by `manage.py email_server` receives mail directly from the internet. `handle_RCPT` validates the address early (`validate_to_address`) and answers `550` for bad addresses; `handle_message` enqueues one `email_mirror` queue event per envelope recipient with `rcpt_to` and the base64 message. |
| Polling intake | `zerver/management/commands/email_mirror.py` | IMAP polling; no envelope is available, so the recipient is guessed from headers (`find_emailgateway_recipient`). |
| Processing | `zerver/worker/email_mirror.py`, `zerver/lib/email_mirror.py` (`process_message`) | Dispatches to `process_missed_message` (reply tokens, `mm` + 32 hex) or `process_stream_message` (channel tokens). |
| Channel addresses | `ChannelEmailAddress` in `zerver/models/streams.py`, `GET /json/streams/{id}/email_address` | One row per (channel, creator, sender). The message is posted as the row's fixed `sender` (the email gateway bot, the requesting user, or their bot). The `From` header is never used for identity. |
| Reply addresses | `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`, `create_missed_message_address` | Created for every message notification email; no expiry, no revocation, unlimited uses. Channel replies go through `check_send_message` as the user. |
| Body conversion | `extract_body`, `convert_html_to_markdown` (`zerver/lib/markdown/from_html.py`), `talon` | Quote stripping, footer stripping, HTML converted to Markdown with `markdownify`; `<img>` becomes a `[label](src)` link. |
| Attachments | `extract_and_upload_attachments` → `upload_message_attachment` | Stored as normal uploads owned by the posting identity. Size and quota checks live in `zerver/views/upload.py`, so the mirror currently bypasses them. |
| External images | `zerver/lib/markdown/__init__.py` (`is_image`, `handle_image_inlining`), `zerver/lib/camo.py`, `puppet/zulip/manifests/camo.pp` | The Zulip server never downloads externally hosted images. A link to an image URL is rendered as a preview whose `src` is a Camo URL; go-camo (which refuses private addresses, and is deployed behind Smokescreen by default) retrieves it when a browser views the message. |
| Rate limiting | `RateLimitedRealmMirror`, `RATE_LIMITING_MIRROR_REALM_RULES` | Per-realm limit on channel-address mail, applied at `RCPT` time. |
| Errors | `process_message` | Logged only; `# TODO: notify sender of error`. |

## 2. Sender verification (FR-008 – FR-010)

**Decision**: The SMTP server verifies the sender itself, at `DATA` time, and
passes the verdict to the worker in the queue event, outside the message.
A sender is *verified* only when there is exactly one `From` address, no
`Sender` header naming a different address, and at least one of:

- a valid DKIM signature whose `d=` domain is aligned with the `From` domain; or
- an SPF `pass` for the SMTP `MAIL FROM` domain (evaluated against the
  connecting peer address), where that domain is aligned with the `From` domain.

Alignment is DMARC "relaxed" alignment (same organizational domain), computed
with a bundled public-suffix snapshot and no network access. A DNS temporary
error produces an SMTP `451` so the sending server retries; it never produces
"verified". ARC and any `Authentication-Results`, `Received-SPF`, or similar
headers present in the message are ignored.

For deployments where a trusted mail server sits in front of Zulip (so the
peer address is that relay, and SPF cannot be evaluated locally), an
alternative mode is offered: `EMAIL_IN_SENDER_VERIFICATION_MODE =
"authentication_results"` trusts only the `Authentication-Results` headers
whose authserv-id equals `EMAIL_IN_TRUSTED_AUTHSERV_ID`, and only when the
SMTP peer is inside `EMAIL_IN_TRUSTED_RELAY_NETWORKS`. Mail from any other
peer is unverified in this mode. There is no setting, at server, organization,
or channel level, that makes unverified mail attributable to a member.

**Rationale**: Zulip's own SMTP server is the border MTA in the recommended
deployment, so no component in front of it produces trustworthy
authentication results, and any header in the message is attacker-supplied.
Computing the verdict in the process that holds the peer address and the
envelope, and transporting it out of band, makes it impossible for message
content to influence it. Requiring alignment with the `From` domain (rather
than "some SPF/DKIM pass") is what binds the result to the identity shown to
users.

**Additional hardening decided here** (not explicit in the spec, but needed
for FR-005/FR-009 to hold against replay of a genuine signed message):

- When verification rests on DKIM alone (no aligned SPF pass), the signature
  must cover `From`, `To`, `Cc`, `Subject`, and `Date`, must not use the `l=`
  body-length tag, and the envelope recipient must appear in the signed
  `To`/`Cc`. Otherwise a person who legitimately received a signed email from
  a member could re-send it to a channel address and have it posted as that
  member. Blind-copied channel addresses therefore need aligned SPF.
- Signatures with keys shorter than 1024 bits or with `rsa-sha1` do not count.

**Alternatives considered**:

- *Trust `Authentication-Results` unconditionally.* Rejected: forgeable when
  Zulip is the border MTA.
- *Verify in the queue worker.* Rejected: it prevents refusing unverified mail
  during the SMTP conversation (FR-033), and DNS latency does not fit the
  worker's 5-second budget.
- *Honor the domain's published DMARC policy only.* Rejected: domains with no
  DMARC record would be unprotected; the rule above is stricter and does not
  depend on the policy.
- *A single `authheaders` dependency.* Viable; `dkimpy` + `pyspf` were preferred
  because alignment and the replay rules are custom anyway. Whichever is used,
  the implementer must confirm current maintenance status and exact APIs when
  adding it (this plan was written without network access to package indexes).

**New dependencies**: `dkimpy`, `pyspf` (both use the already-present
`dnspython`), and `tldextract` (already in `uv.lock` transitively; used with
its bundled suffix snapshot and fetching disabled).

## 3. Intake modes and the envelope recipient (FR-013, FR-042)

**Decision**: The new address forms and member attribution are supported only
through the SMTP server (`manage.py email_server`), where the envelope
recipient, `MAIL FROM`, and peer address are known. In IMAP polling mode the
new channel/reply/catch-all forms are refused and logged; legacy addresses
keep working exactly as today.

**Rationale**: Polling has no envelope, so the target would have to come from
sender-controlled headers, which FR-013 forbids, and SPF cannot be evaluated.

**Alternatives considered**: Trusting `Delivered-To` in polling mode; rejected
because the header is not reliably distinguishable from one supplied by the
sender.

## 4. Address forms and tokens (FR-001 – FR-006)

**Decision**:

- Channel: `channel+<channel_id>+<token>`, token = `secrets.token_hex(16)`
  (128 bits, lowercase hex, safe for case-folding mail systems). `.` is
  accepted in place of `+`, as the legacy decoder already does, because some
  list software drops `+`.
- Reply: `reply+<token>`, token = `secrets.token_hex(20)` (160 bits).
- Both are substituted into the existing `EMAIL_GATEWAY_PATTERN`, so the
  gateway host is whatever the server already uses.
- The new forms are parsed first, by strict regular expression. They cannot
  collide with a legacy address: a legacy local part never has a numeric
  second component followed by a token, and a legacy channel literally named
  "reply" carries a 32-character token while reply tokens are 40 characters.
- A channel token is compared with `hmac.compare_digest` after looking the row
  up by channel id; "no such channel", "wrong token", "feature off",
  "channel disabled", "archived channel", and "deactivated organization" all
  raise the same internal error and produce the same external response.
- Legacy `ChannelEmailAddress` and `mm…` addresses, and their endpoints, are
  untouched.

**Rationale**: Follows FR-001 literally and keeps the legacy decoder unchanged.

**Alternatives considered**: Reusing `ChannelEmailAddress` rows for the new
address — rejected, since that model is keyed by (channel, creator, sender)
and encodes a fixed posting identity, the opposite of FR-005.

## 5. Where per-channel state lives

**Decision**: Two boolean `Stream` fields, `email_in_enabled` and
`email_in_allow_senders_without_accounts` (both default `False`), changed
through the existing `PATCH /streams/{stream_id}` path and its
`can_administer_channel_group` check, events, and `RealmAuditLog` entries.
The token lives in a separate one-to-one model, `ChannelEmailInAddress`, and
is never included in stream objects or events.

**Rationale**: The flags are ordinary channel properties and get permission
checks, live updates, and audit logging from existing machinery. The token is
a secret that only users who can read *and* post may see (FR-003), which is a
narrower audience than the one that receives stream objects.

## 6. Posting identity and permission checks (FR-007, FR-011, FR-012)

**Decision**:

- The realm comes only from the resolved address record. `From` is matched,
  case-insensitively on `delivery_email`, against active, non-bot,
  non-mirror-dummy users of that realm.
- Verified member: `check_send_message(sender=user, client="Email gateway", …,
  email_gateway=True)` with no access-check bypass. Attachments are uploaded
  as that user after the same size and quota checks the upload endpoint
  applies; those checks are moved from `zerver/views/upload.py` into a shared
  helper in `zerver/lib/upload/` so the two paths cannot drift.
- Unverified mail whose `From` matches a member: refused, never posted under
  any identity (FR-009).
- `From` matching no eligible account (including bots): posted only if the
  channel has `email_in_allow_senders_without_accounts`, as the existing
  `EMAIL_GATEWAY_BOT`, with a preamble showing the address, labeled as
  unverified when it is.
- Gateway-identity posts (this case and catch-all) have mention syntax
  rewritten to silent mentions before sending, using the patterns in
  `zerver/lib/mention.py`. The rewrite is done in the content rather than
  with a rendering flag so that it survives later re-rendering. A test covers
  user, wildcard, topic-wildcard, and group mentions and asserts that no
  mention flags or notifications result.
- Email-in posts are identifiable by their sending client, "Email gateway"
  (FR-016); nothing else about the message differs.

**Rationale**: `check_send_message` is the same entry point the message-send
API uses, so topic policy, posting groups, wildcard-mention restrictions,
resolved-topic rules, and guest restrictions apply without being reimplemented.

**Alternatives considered**: `internal_send_stream_message` for members (as
the legacy mirror does) — rejected because it skips checks FR-011 requires.

## 7. Reply tokens (FR-017 – FR-024)

**Decision**: A new model, `EmailInReplyToken`, separate from
`MissedMessageEmailAddress`. Only the SHA-256 hash of the token is stored.
A token is issued in `zerver/lib/email_notifications.py` instead of an `mm`
address when the server switch is on, the notification is for a channel
message, and that channel has email-in enabled. Direct-message notifications
and all other cases keep today's `mm` addresses (FR-024, FR-041).

Processing a reply re-reads the referenced message for its current channel and
topic, then posts with `check_send_message` as the token's user, so every
FR-011 check is re-evaluated at use time (FR-021). The token carries no
authority other than "post in the conversation of message M as user U".

Validity: `expires_at` (default 90 days, `EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS`),
`times_used` against `EMAIL_IN_REPLY_TOKEN_MAX_USES` (default 25), and
`revoked_at`. All of a user's tokens are revoked in `do_change_password`,
`do_change_user_delivery_email`, and `do_deactivate_user`, and on request
through new endpoints (self, and administrator for a user). Loss of channel
access needs no bookkeeping because access is re-checked on every use.
`message` uses `SET_NULL` so that a reply to a deleted message can be refused
with an explanation instead of looking like an unknown address.

**Rationale**: A separate table leaves the legacy mechanism bit-for-bit
unchanged (SC-010), and hashing is free here because a reply address is never
displayed again after it is sent.

**Alternatives considered**: Adding expiry/revocation columns to
`MissedMessageEmailAddress`; rejected because it would change legacy and
direct-message behavior.

**Reconciling US2-AS4 with FR-034**: Expired, exhausted, and revoked reply
addresses are refused at `RCPT` time with a fixed text saying the reply
address is no longer valid, so the sender's own mail system reports it and
Zulip generates no notice. This reveals nothing beyond what holding the
unguessable address already implies.

## 8. Content handling (FR-025 – FR-032)

**Decision**:

- For the new address forms, the HTML part is preferred when present
  (structure and inline-image position come from it); plain text otherwise.
  Conversion reuses `convert_html_to_markdown`, which emits text only.
  `talon` quote stripping and `filter_footer` apply as today.
- Inline images (`cid:` references): the referenced MIME part is uploaded
  through the normal upload path and the `src` is replaced with the upload URL
  before conversion, so the image link sits where the image was and is
  thumbnailed by the existing thumbnail worker. Remaining attachments are
  linked after the body, as today.
- **Remote images: the gateway performs no outbound requests at all.** A
  remote `<img>` becomes a normal Markdown link, and Zulip's existing
  rendering turns it into a Camo-proxied preview, exactly as for a link a user
  pastes. Retrieval limits, redirect limits, content-type filtering, and
  refusal of non-public destinations are those of go-camo and Smokescreen,
  enforced at connection time (which also defeats DNS rebinding). Nothing
  about the retrieval is reported back to the email sender.
- Before emitting such a link the gateway applies a lexical filter, with no
  DNS lookup: scheme must be `http`/`https`; the host must not be an IP
  literal in a loopback, link-local, private, unique-local, CGNAT,
  multicast, or reserved range (including `169.254.169.254` and decimal/hex
  IPv4 spellings), must not be `localhost` or a single-label or
  `.local`/`.internal`/`.localhost` name, and must not carry credentials or a
  non-default port outside 80/443. References failing the filter, references
  beyond `EMAIL_IN_MAX_REMOTE_IMAGES` (default 10), and all remote references
  when `CAMO_URI` is not configured, are written as label plus URL in a code
  span, so nothing loads them automatically.
- Images declared as 1×1 or zero-sized, or hidden via `display:none` /
  `visibility:hidden`, are dropped entirely.
- Limits: `EMAIL_IN_MAX_ATTACHMENTS` (default 20) per message; excess items
  are skipped and listed in the post and in the failure notice. Decompression
  bombs are bounded by the existing libvips limits in the thumbnailing path.

**Rationale**: FR-029 asks for the same safeguards as any external image in a
Zulip message; reusing that exact path adds no new server-side fetcher, and so
no new request-forgery surface (SC-006 holds by construction). FR-032 is met
because rendering never waits on retrieval.

**Deviation to confirm**: The spec says a non-public image is "shown as a
plain link". A clickable Markdown link to an image URL would be turned into a
preview by the renderer, and a per-render "no preview" flag would be lost on
re-render, so the URL is shown as non-clickable text instead.

**Alternatives considered**: A server-side fetcher that stores remote images
as uploads — rejected: it is the riskiest component the PRD contemplated,
duplicates Camo, and makes sender-chosen URLs cost storage quota.

## 9. Refusals, failure notices, and non-disclosure (FR-033 – FR-037)

**Decision**: Refuse as early as possible, in this order:

1. `RCPT`: address validity, feature/channel switches, reply-token validity,
   realm and channel rate limits. All channel-address failures share one
   response text.
2. `DATA`: size limit (`aiosmtpd` `data_size_limit`, advertised via `SIZE`),
   sender verification, per-sender rate limit. Unverified mail is rejected
   here only if none of the accepted recipients could take it and none is a
   channel that accepts senders without accounts; in that last case it is
   accepted and silently dropped in the worker, so the SMTP response cannot be
   used to test whether an address belongs to a member.
3. Worker: permission, content, and upload failures. A failure notice is sent
   only if the sender was verified, or to the owner of a valid reply token.

Notices use a new `templates/zerver/emails/email_in_failure_notice.*`
template through `send_email`, with `Auto-Submitted: auto-replied`, the
original subject, date, and recipient address, and a plain-text excerpt of at
most `EMAIL_IN_FAILURE_NOTICE_EXCERPT_LENGTH` (default 500) characters with
URLs removed. The channel name and specific permission reason are included
only when the verified sender has content access to the channel; every other
case uses the generic text. Notices are never sent in response to mail with a
null return path, `Auto-Submitted` other than `no`, `Precedence:
bulk|list|junk`, a `List-Id`, or a mailer-daemon/postmaster sender, and are
rate-limited per recipient address.

**Rationale**: SMTP-time refusal makes the sender's own provider deliver the
bad news, which cannot be abused to send mail to third parties.

## 10. Catch-all (FR-038 – FR-040)

**Decision**: A nullable realm field `email_in_catch_all_channel`, set by
organization administrators through `PATCH /realm`, default unset. The realm
is determined only when the recipient's domain equals exactly one active
realm's host; a shared gateway host that is not a realm host never yields a
realm, and the mail is refused as unknown. Local parts shaped like any
channel or reply address — new forms, or legacy forms (a 32-hex token
component, or `mm` + 32 hex) — are never routed to catch-all. Posts are made
as the gateway bot with claimed sender and recipient labeled unverified,
mentions neutralized, and the same content handling and rate limits.
The settings UI suggests creating a private channel named "email" and warns
when a public channel is chosen.

**Rationale**: Realm host equality is the only signal in the address that is
unambiguous; it covers the common self-hosted case (gateway host = the
realm's host) and Cloud subdomains where MX is configured.

## 11. Rate limiting and duplicates (FR-015, FR-043)

**Decision**: Three `RateLimitedObject` subclasses next to the existing
`RateLimitedRealmMirror`: per normalized `From` address (key is a hash),
per channel, and per realm (reusing the existing realm rules). Defaults:
sender 10/minute and 100/hour; channel 30/minute and 300/hour. Because the
channel and realm limits do not depend on the sender, rotating forged
addresses cannot exceed them. Excess mail gets a `451` during SMTP; no notice
is generated.

Duplicates: `EmailInLog` has a unique constraint on (target kind, target id,
message fingerprint), where the fingerprint is a hash of the `Message-ID` and
`From` (or of the whole message when there is no `Message-ID`). The row is
inserted before posting; a conflict means "already handled".

## 12. Audit trail and raw-message retention (FR-045 – FR-047)

**Decision**: A dedicated `EmailInLog` table, one row per (inbound email,
recipient), rather than `RealmAuditLog`, because rows are high-volume and may
have no realm. Tokens are stored redacted (reusing the approach of
`redact_email_address`); bodies are never stored there. SMTP-time refusals,
which have no queue event, are written by the SMTP server. Rows are pruned
after `EMAIL_IN_LOG_RETENTION_DAYS` (default 90). A management command lets
server administrators query the trail (SC-009).

Raw messages are kept in `EmailInRawMessage` (one-to-one with the log row)
only for outcomes other than a clean post, for
`EMAIL_IN_RAW_MESSAGE_RETENTION_DAYS` (default 7; 0 disables). They are
readable only through a management command, removed by a daily cron job,
deleted with the realm (cascade), and excluded from exports.

**Rationale**: Keeping raw mail only for failures serves troubleshooting
while storing the least content; posted content is already in the message.

## 13. Rollout (FR-041)

**Decision**: `EMAIL_IN_ENABLED = False` in `zproject/default_settings.py`.
Every new code path is entered only after that check and the per-channel
flag; with either off, addresses of the new forms are unknown addresses and
all existing behavior, including SMTP response texts for legacy addresses, is
unchanged. The server flag is exposed to clients as `server_email_in_enabled`
so the UI can hide the feature.

## 14. Decisions to confirm with maintainers

`AGENTS.md` recommends pausing for discussion on security-sensitive code,
migrations, and API design. Since no one was available, these are flagged
rather than blocked on:

1. The spec's own list of departures from the PRD (spec "Assumptions") is
   still unconfirmed by the PRD author and eng lead.
2. DKIM-only verification requiring the recipient in signed `To`/`Cc` (§2).
3. Email-in unsupported in IMAP polling mode (§3).
4. Non-public and over-limit remote images shown as text, not links (§8).
5. Expired reply addresses refused at SMTP time instead of by a notice (§7).
6. Catch-all realm resolution by realm host only (§10).
7. Default values of all new limits (see `contracts/server-settings.md`).
8. New Python dependencies `dkimpy` and `pyspf` (§2).
9. Three new tables, two `Stream` columns, one `Realm` column (data-model.md).
